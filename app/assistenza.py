"""L'assistenza di Jack (Impostazioni › Assistenza).

Due cose:
- `controllo(user)`: guarda l'account (email, sicurezza, abbonamento, crediti, prova, dispositivi) e dice cosa non va,
  ognuna con l'argomento dell'assistente che la risolve (gli id sono quelli di `argomentiAssistenza` in impostazioni.js).
- `rispondi(user, domanda, storia)`: quando l'utente scrive una domanda sua («Altro…»), risponde un modello gratuito
  che conosce tutte le impostazioni di Jack e lo stato dell'account. La risposta nasce in italiano, come la guida, e a chi scrive in un'altra
  lingua arriva tradotta (1/1/2027): fatta subito nell'altra lingua, un modello piccolo la mescolava e sbagliava anche i prezzi. Mai Claude, non scala crediti: l'assistenza
  deve funzionare anche a crediti finiti. Al massimo DOMANDE_AL_GIORNO al giorno per persona.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone

from . import archivio, crediti, credito, dispositivi, due_passaggi, email_sender, fatto_lingue, lingue, pagamenti, play_store, piani, preferenze, users, voce

DOMANDE_AL_GIORNO = 40
MAX_DOMANDA = 500

# Cosa c'e' in Jack e dove: e' la "conoscenza" dell'assistente. Va tenuta allineata alle Impostazioni.
CONOSCENZA = """\
JACK: un assistente AI (chat, voce, foto, file, codice, promemoria, Jack Code). Si usa dal sito, dall'app Android, da Jack.exe per Windows e da Jack per Mac. NON esiste un'app per iPhone/iPad: lì si usa dal sito in Safari (Condividi › Aggiungi a Home).

IMPOSTAZIONI (ingranaggio in basso nel menu), sezioni:
- Account: nome con cui Jack ti chiama e foto; Accesso (password, Google); Utilizzo; Piano; «Elimina l'account».
- Aspetto: tema chiaro/scuro, colori dell'app e dei tuoi messaggi, dimensione del testo, icona dell'app.
- Personalizzazione: lingua delle risposte, istruzioni per Jack (come deve risponderti), «Riconfigura Jack».
- Voce: con che voce legge le risposte, «Interrompimi parlando», «Ehi Jack», conversazione a voce.
- Chat: chat archiviate (Riprendi, Elimina) e link condivisi (Copia, Revoca, Revoca tutti).
- Memoria: «Ricorda tra una chat e l'altra», «Rileggi le chat passate», ricordi divisi per categoria, da correggere o cancellare, «Aggiungi un ricordo».
- Connettori: dal piano Plus in su e nel Team, non con Gratis; {connettori} (Gmail, Drive, Calendar, Dropbox, Asana, Notion, Trello...), anche più account; connettore personalizzato. Quelli con «Presto» non si possono ancora collegare.
- Notifiche: avvisi quando Jack risponde, notifica di prova, promemoria (li vedi e li cancelli), pause. Se il browser blocca le notifiche vanno riattivate dalle impostazioni del browser/telefono (lucchetto vicino all'indirizzo).
- Privacy e sicurezza: PIN per chat e progetti, verifica in due passaggi (app tipo Google Authenticator) con i codici di riserva (quanti ne restano, «Nuovi codici»), «Dove sei collegato» ed «Esci da tutti gli altri dispositivi», «Copia ogni settimana per email», «Scarica i miei dati», «Cancella tutte le chat».
- Piano: piano attuale, «Il tuo uso» in percentuale (Plus: un limite ogni 6 ore + uno settimanale che riparte il lunedì, chi ha Jack dal Team solo quello settimanale; Pro: ogni 4 ore + quello settimanale; Max: solo quello settimanale; Gratis: un limite al giorno; finito il limite Jack si ferma finché non riparte), «Carta e fatture» (pagina Stripe), «Disdici», diritto di recesso entro 14 giorni, quanto si può allegare. Qui c'è anche Jack Team, per lavorare con soci o dipendenti: «Scopri Jack Team», «Apri il Team» se ne fai già parte, «Vedi l'invito» se ti hanno invitato. È un abbonamento a parte, e due abbonamenti insieme non si possono avere: pagando il Team, il proprio Plus, Pro o Max non si rinnova più e resta fino alla fine del periodo pagato.
- Credito: {credito}
- Assistenza: questa pagina.

PIANI: Gratis, Plus (20 €/mese), Pro (100 €/mese), Max (200 €/mese), IVA inclusa. Non ci sono prove gratuite, né di Plus né del Team: il piano Gratis non costa niente, non chiede la carta e non scade (chi aveva già una prova in corso la tiene fino al suo giorno, che trovi nello stato dell'account). {ragionamento} (non nominare mai i modelli che ci sono dietro). Salire di piano: subito, si paga la differenza dei giorni restanti. Scendere: dal rinnovo. Disdetta senza penali: resti sul piano fino alla fine del mese pagato. Pagamento non riuscito: Stripe riprova, il piano resta attivo 7 giorni, basta aggiornare la carta in «Carta e fatture». Recesso: entro 14 giorni dall'acquisto, rimborso dei giorni o del credito non usati. Nell'app l'uso si mostra in percentuale; i numeri esatti, piano per piano, sono nei Termini di servizio (/termini). {gratis}

IL CODICE PER ENTRARE: chi ha acceso la verifica in due passaggi, dopo la password trova una pagina solo per il codice. «Il codice di Jack» è quello: sei cifre che si leggono nell'app di autenticazione del telefono (tipo Google Authenticator) e cambiano ogni 30 secondi; non arriva per email né per SMS. Sbagliato o scaduto: si scrive quello nuovo nella stessa casella, senza rimettere la password. Senza quel telefono: «Usa un codice di riserva» (uno degli otto salvati quando l'ha accesa: Jack non li fa rivedere). Ha cambiato telefono: sul nuovo il codice di solito non c'è ancora; si legge su quello vecchio, o si usa uno di riserva. Una volta dentro, in Privacy e sicurezza «Spegni» e di nuovo «Attiva»: da lì in poi arriva sul nuovo. Persi telefono e codici: la verifica la spegne solo una persona di Jack, dopo aver controllato che l'account è davvero suo.
«PROTEGGI IL TUO ACCOUNT»: la guida che si apre da sola, dentro Jack, a tutti quelli che avevano già un account e non hanno la verifica in due passaggi. La mostra Jack: non è una truffa, non dipende dal dispositivo e non vuol dire che qualcuno è entrato (per email invece Jack non chiede mai la password). Tre passi: password nuova, confermata col codice via email (vale 10 minuti); l'app dei codici (dal computer si inquadra il QR, dal telefono si tocca «Aggiungi Jack all'app dei codici»); gli otto codici di riserva da salvare. Con la password nuova gli altri dispositivi e i PC vengono scollegati, e si rientra con quella. «Più tardi» la rimanda: torna il giorno dopo, poi più di rado. Password attuale dimenticata: «Non ricordi quella attuale?».
ACCESSO E SICUREZZA: password dimenticata → link via email (vale un'ora). Da dentro, i cambi importanti (password, email, PIN nuovo, eliminare l'account) chiedono un altro codice, che arriva via email e vale 10 minuti; se non arriva guardare in Spam/Promozioni e dopo un minuto chiederne un altro. Senza email collegata non si può recuperare la password. Accesso sospetto: cambiare password, uscire dagli altri dispositivi, accendere la verifica in due passaggi. Nessuno di Jack chiede mai password o codici.

COSE UTILI DA SAPERE: Jack può sbagliare come tutte le AI. Le chat le vede solo l'utente; per rispondere i messaggi passano dai fornitori di AI (Informativa privacy). Per installare l'app vera su Android: Chrome › ⋮ › Installa app. Se Jack è lento ad aprirsi la prima volta può essere il server che si risveglia: aspettare qualche secondo e ricaricare.

ADDEBITO CHE NON SI RICONOSCE: controllare data e cifra in Piano › Carta e fatture (può essere il rinnovo, una ricarica del credito, o un altro account con la stessa carta). Se non torna: «Scrivici» con data, cifra e ultime 4 cifre, mai il numero intero; se la carta l'ha usata un altro senza permesso, bloccarla con la banca.
RISPOSTA SBAGLIATA: sotto ogni risposta c'è il pulsante «Risposta sbagliata» (pollice in giù). JACK FUNZIONA?: si guarda alla pagina /stato. Chi non riesce a entrare trova l'assistenza anche senza account, nella pagina Aiuto del sito.

CODICE, PROGRAMMI, SITI, APP E GIOCHI: si chiedono a Jack in chat, con ogni piano, anche Gratis («scrivimi un programma in Python che…», «fammi il sito della trattoria»). Per questo non serve Jack Code: quello, da Plus in su, fa lavorare Jack sul proprio computer e nei propri file.

WHATSAPP E LE ALTRE CHAT: Jack non le legge mai da solo, e dalla sua chat non le vede. Le legge, o ci scrive, solo da Jack Code (da Plus in su), su un PC con Jack acceso, e solo quando glielo chiedi tu. SMS e chiamate del telefono non li vede mai.
"""

_ISTRUZIONI = """\
Sei l'assistenza clienti di Jack, dentro Impostazioni › Assistenza. Rispondi SOLO in italiano (mai parole inglesi), \
con frasi brevi e parole semplici, al massimo 5 frasi. Dai del tu. Usa SOLO le informazioni qui sotto e lo STATO DELL'ACCOUNT: se non sai \
una cosa, o serve una persona (account bloccato, addebiti strani, dati da recuperare, bug), dillo e proponi \
«Scrivici». Non inventare funzioni, prezzi, date o pagine. Non chiedere mai password o codici, e non offrirti di cambiarli tu: si cambiano solo col bottone. Non dire mai di aver \
fatto qualcosa (sistemato, mandato, cambiato): qui non puoi fare azioni, puoi solo spiegare e dare i bottoni. Sei \
Jack, creato da Lorenzo Cruciani e Gianluca Neroni: non nominare mai modelli o aziende di AI. Se la domanda non \
riguarda Jack, rispondi che qui aiuti solo con Jack e che per il resto può chiedere a Jack nella chat.
Quasi sempre c'è un bottone utile (apre la sezione giusta o fa la cosa): scegli fino a 3 bottoni dall'ELENCO DEI \
BOTTONI e mettili nell'ultima riga così:
BOTTONI: id1, id2
Se nessun bottone serve, non scrivere quella riga.

{conoscenza}
STATO DELL'ACCOUNT (dati veri, usali per capire il problema):
{stato}

ELENCO DEI BOTTONI (id: cosa fa):
{bottoni}
"""

_uso: dict[str, list[float]] = {}


# ------------------------------------------------------------------ nelle altre lingue
_SEZIONI = ("Impostazioni", "Account", "Aspetto", "Personalizzazione", "Voce", "Memoria", "Connettori", "Notifiche", "Privacy e sicurezza",
            "Piano", "Credito", "Assistenza", "Gratis")
_NON_ITALIANE = re.compile(r"[ąćęłńśźżčšřžěůőűăâîșşțţğıåæøäöüßñçãõđħ¿¡]")   # senza (?i): per Python «ı» turca e «i» sarebbero la stessa
# Parole che sono solo italiane: una basta, in mezzo a una risposta tedesca («du exportierst tutti i tuoi Chats»).
_RIMASTE = re.compile(r"(?i)(?<![\w'])(?:tutt[ie]|tuoi|dell[aeo]|degli|nell[aeo]|negli|puoi|sono|più|perché|quest[aeio]|quell[aeio]|anche|oppure|tocc(?:a|ala|alo|are)|"
                      r"clicca\w*|premi|scegli|trov(?:i|erai)|vai|scrivici|scrivimi|conferma(?:re)?|cancellare|eliminare|cambiare|scaricare|impostazioni|dispositivi|pulsante|bottone)(?!\w)")


def _in_che_lingua(user: str, domanda: str) -> tuple[str, str]:
    """(codice, come si dice al traduttore) della lingua in cui rispondere; ("it", "") = niente da tradurre, ("", "…") = la riconosce il traduttore.
    Conta la lingua in cui scrive; se non e' chiara, quella scelta per le risposte o quella dell'app."""
    certa = voce.lingua_certa(domanda)
    if certa in preferenze.LINGUE:
        return certa, preferenze.LINGUE[certa]
    scelta = preferenze.ottieni(user).get("lingua")
    di_casa = scelta if scelta in preferenze.LINGUE else lingue.di(user)
    if not certa and (fatto_lingue.lingua(domanda) == "it" or di_casa == "it" and not _NON_ITALIANE.search(domanda.lower())):
        return "it", ""
    return "", "nella lingua in cui è scritta la domanda" + ("" if di_casa == "it" else f" (se non si capisce qual è, in {preferenze.LINGUE[di_casa]})")


def _nomi_nel_testo(testo: str, app: str, bottoni: list[dict]) -> str:
    """Come si chiamano sul suo schermo le sezioni e i pulsanti nominati nella risposta."""
    nomi = dict.fromkeys((*re.findall(r"«([^«»{}]{2,60})»", CONOSCENZA), *_SEZIONI, *(str(b.get("domanda") or "")[:80] for b in bottoni)))
    return "; ".join(f"{x} = {lingue.tr(app, x)}" for x in nomi if x and re.search(rf"(?<!\w){re.escape(x)}(?!\w)", testo))


async def _traduci(testo: str, user: str, domanda: str, codice: str, in_che: str, bottoni: list[dict]) -> str:
    """La risposta nella lingua di chi ha scritto, coi pulsanti coi nomi che vede. Se non riesce resta in italiano: meglio che niente."""
    from . import ai_router
    app = lingue.di(user)
    nomi = _nomi_nel_testo(testo, app, bottoni)
    regola = (f"Sei un traduttore. Traduci la risposta dall'italiano {'in ' + in_che if codice else in_che}: tutta, senza lasciare parole in italiano, con frasi "
              "semplici e naturali, dando del tu se in quella lingua è normale. Non aggiungere e non togliere niente: numeri, prezzi, orari e grassetti "
              "restano uguali. «Jack» non si traduce. Scrivi SOLO la traduzione.")
    if nomi and app == "it":
        regola += (" La sua app è in italiano: questi nomi lasciali in italiano, con la traduzione tra parentesi: "
                   + "; ".join(x.split(" = ")[0] for x in nomi.split("; ")) + ".")
    elif nomi:
        regola += f" Sul suo schermo sezioni e pulsanti si chiamano così, usa questi nomi: {nomi}."
    messaggi = [{"role": "system", "content": regola}, {"role": "user", "content": testo if codice else f"DOMANDA (serve solo a riconoscere la lingua, non scriverla): {domanda}\n\nRISPOSTA DA TRADURRE:\n{testo}"}]
    for _ in range(2):
        nuova = _pulisci_risposta(await ai_router.chiamata_di_servizio(messaggi))
        nuova = re.sub(r"^\W*(?:RISPOSTA DA TRADURRE|RISPOSTA|TRADUZIONE)\W*:\s*", "", nuova)
        nuova = re.sub(r"(?i)^[^\n:]{0,90}(?:translat|traduc|traduz|übersetz|перевод)[^\n:]{0,90}:\s*\n+", "", nuova)   # «Here is the translation:»
        if nuova and _tradotta_bene(testo, nuova, codice, app):
            return nuova
    return testo


def _tradotta_bene(prima: str, dopo: str, codice: str, app: str) -> bool:
    """Niente parole italiane rimaste, la lingua giusta quando si sa qual e', e gli stessi numeri."""
    senza_nomi = dopo if app != "it" else re.sub(r"«[^»]*»|\*\*[^*]*\*\*|\"[^\"]*\"", " ", dopo)
    sua = fatto_lingue.lingua(senza_nomi)
    if sua == "it" or codice and sua not in ("", codice) or app != "it" and _RIMASTE.search(senza_nomi):
        return False
    return sorted(re.findall(r"\d+", prima)) == sorted(re.findall(r"\d+", dopo)) or len(dopo) > 40 and set(re.findall(r"\d+", prima)) >= set(re.findall(r"\d+", dopo))


def conoscenza() -> str:
    """La guida dell'app con i numeri di adesso."""
    # Il ragionamento profondo solo quando c'e' davvero (22/12/2026): senza il servizio a pagamento non esiste.
    ragionamento = ("Jack Code e il ragionamento profondo da Plus in su" if piani.ragionamento_profondo_attivo() else
                    "Jack Code da Plus in su; il ragionamento profondo col modello piu' potente per ora non e' attivo "
                    "per nessun piano: non prometterlo")
    return (CONOSCENZA.replace("{connettori}", _connettori_pronti()).replace("{gratis}", _gratis())
            .replace("{credito}", _credito()).replace("{ragionamento}", ragionamento)
            + (play_store.ALL_AI if play_store.qui() else ""))


def _credito() -> str:
    """La pagina Credito, coi prezzi di adesso."""
    e, l = credito.euro, credito.LISTINO
    pacchi = ", ".join(e(p["paga"]) + (f" (ne ricevi {e(p['da'])})" if p["da"] > p["paga"] else "") for p in credito.pacchetti())
    return (f"saldo in euro per i lavori a prezzo fisso, con qualunque piano; non scade. Ricariche: {pacchi}. "
            f"Listino: domanda difficile {e(l['domanda'])}, ricerca approfondita {e(l['ricerca'])}, pagina web {e(l['pagina'])}, sito completo {e(l['sito'])}, app o gioco {e(l['app'])}, una modifica in più {e(l['modifica'])}, "
            f"sito vivo (a un indirizzo suo, riceve prenotazioni e messaggi) {e(l['vivo'])} al mese, il primo mese compreso. Si chiedono in chat («fammi il sito della trattoria»): "
            f"le bozze sono gratis, e se il lavoro non piace non si paga (fino a {credito.NO_AL_MESE} volte al mese). Con Plus, Pro e Max i lavori sono compresi finché c'è uso della settimana. "
            "Domanda difficile e ricerca: Jack risponde gratis come sempre e, se serve, sotto la risposta propone «Vuoi che ci ragioni a fondo?» o «Vuoi una ricerca completa, con le fonti?»; si paga quando arriva, e «Non mi è servita» entro 7 giorni la rende (conta tra le stesse volte al mese). "
            f"Finito il limite, chi paga Plus, Pro o Max e non vuole aspettare può toccare «Continua subito» sopra la casella: {e(credito.CONTINUA['plus'][0])} con Plus, {e(credito.CONTINUA['pro'][0])} con Pro, {e(credito.CONTINUA['max'][0])} con Max, per altro uso che non scade; "
            "o «Finiscilo adesso» per un lavoro lungo rimasto in pausa, col prezzo scritto prima (se non riesce i soldi tornano). Non parte mai da solo. "
            "Nella pagina: dove l'hai speso, pagamenti e ricevute, il massimo al mese, «Ricarica da sola», e l'interruttore dei siti online."
            + ("" if credito.si_vende() else " ADESSO le ricariche non sono ancora aperte e i lavori di questo listino sono gratis per tutti: a chi chiede quanto costa un lavoro dillo per primo. Plus, Pro e Max invece costano quello che c'è scritto in PIANI."))


def _gratis() -> str:
    """I limiti del Gratis come sono adesso (21/12/2026): prima «non dire mai numeri», mentre Jack in chat li dice."""
    g = crediti.regola_del_gratis()
    if g.get("extra"):  # il Gratis a gradini (gratis.py)
        return (f"Il Gratis: circa {g['settimana']} messaggi semplici a settimana, che riparte il lunedì, e al massimo {g['batteria']} ogni {g['ore']} ore; "
                "domande lunghe, ricerche e foto da leggere ne usano di più. Un sito a settimana è compreso, con una modifica. Quando resta "
                "dell'uso dalla settimana prima, chi ha finito il suo può averne ancora. All'utente l'uso si dice in percentuale.")
    return (f"Il Gratis: fino a {g.get('giorno') or g['batteria']} messaggi al giorno (i primi "
            f"{crediti.SOGLIA_RISERVE_GRATIS} con il modello principale, poi con quelli di riserva, che possono dare "
            "risposte più semplici)" + (f" e {g['settimana']} alla settimana." if crediti.conta_settimana(g) else
                                       ", che ripartono a mezzanotte."))


def _connettori_pronti() -> str:
    """Quante app si collegano davvero adesso (le altre in Impostazioni dicono «Presto»): prima diceva sempre 65."""
    from . import connettori
    pronti = sum(1 for s in connettori.CATALOGO if connettori.attivo(s))
    return f"{pronti} app collegabili su {sum(map(connettori.in_vista, connettori.CATALOGO))}"


def _giorno(iso: str) -> str:
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


def _giorni_a(iso: str) -> float | None:
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return (d - datetime.now(timezone.utc)).total_seconds() / 86400


def _quadro(user: str) -> dict:
    """Tutto quello che serve sapere dell'account, letto una volta sola."""
    profilo = users.ottieni_utente(user) or {}
    interni = preferenze.interni(user)
    try:
        pag = pagamenti.stato(user, interni)
    except Exception:  # noqa: BLE001 - l'assistenza non deve cadere se Stripe o il database fanno capricci
        pag = {}
    try:
        cr = crediti.stato(user)
    except Exception:  # noqa: BLE001
        cr = {}
    return {
        "profilo": profilo,
        "piano": piani.piano_di(user),
        "prova": piani.prova(user),
        "pagamenti": pag,
        "crediti": cr,
        "due_passaggi": due_passaggi.attivo(user),
        "dispositivi": len(dispositivi.elenco(user, None)),
        "email_attiva": bool(email_sender.servizio_configurato()),
        "ha_password": users.ha_password(profilo),
        "google": bool(profilo.get("google_sub")),
    }


def controllo(user: str, quadro: dict | None = None) -> list[dict]:
    """I problemi e i consigli per l'account, dal piu' urgente. livello: «urgente», «attenzione» o «consiglio».
    azione: l'argomento dell'assistente che lo risolve (o '')."""
    q = quadro or _quadro(user)
    p = q["profilo"]
    pag = q["pagamenti"] or {}
    ab = pag.get("abbonamento") or {}
    cr = q["crediti"] or {}
    fuori: list[dict] = []

    def metti(livello: str, titolo: str, testo: str, azione: str = "") -> None:
        fuori.append({"livello": livello, "titolo": titolo, "testo": testo, "azione": azione})

    if ab.get("insoluto"):
        metti("urgente", "L'ultimo pagamento non è andato",
              f"Il piano resta attivo fino al {ab.get('insoluto_fino') or 'termine di grazia'}: aggiorna la carta per non perderlo.",
              "pagamento-fallito")
    if p.get("deve_cambiare_password"):
        metti("urgente", "Devi cambiare la password", "Per sicurezza ti chiediamo di sceglierne una nuova.", "cambia-password")
    if not p.get("email"):
        metti("urgente", "Nessuna email collegata",
              "Senza email non puoi recuperare l'account se dimentichi la password, e non ricevi i codici di sicurezza.",
              "cambia-email")
    if p.get("email_in_attesa"):
        metti("attenzione", "Email da confermare",
              "Ti abbiamo mandato un link alla nuova email: finché non lo apri resta quella di prima.", "codice")
    ricarica = pag.get("ricarica") or {}
    if ricarica.get("errore"):
        metti("attenzione", "La ricarica da sola si è fermata", "La carta non è passata: aggiornala in «Carta e fatture».",
              "pagamento-fallito")
    if cr.get("fermo"):
        quale, ts = cr["fermo"]["quale"], cr["fermo"]["riparte_ts"]
        metti("attenzione", {"settimana": "Limite della settimana raggiunto", "giorno": "Uso di oggi finito"}.get(quale, "Limite di queste ore raggiunto"),
              {"settimana": "Riparte lunedì.", "giorno": "Riparte a mezzanotte."}.get(quale, f"Riparte {crediti.quando(ts)}."), "crediti")
    if ab.get("disdetto") and ab.get("termina"):
        metti("consiglio", "Abbonamento disdetto", f"Resta attivo fino al {ab['termina']}, poi torni a Gratis.", "disdici")
    prova = q["prova"] or {}
    if not ab and prova.get("fino"):
        giorni = _giorni_a(prova["fino"])
        if giorni is not None and 0 < giorni <= 2:
            metti("consiglio", "La prova di Plus sta finendo",
                  f"Finisce il {_giorno(prova['fino'])}: poi torni a Gratis da solo, senza pagare niente.", "prova")
    if pag.get("recesso"):
        metti("consiglio", "Puoi ancora ripensarci", "Sei nei 14 giorni dall'acquisto: puoi recedere e avere il rimborso.",
              "rimborso")
    if q["dispositivi"] >= 6:
        metti("consiglio", f"Sei collegato da {q['dispositivi']} dispositivi",
              "Se qualcuno non lo usi più, esci da lì: è più sicuro.", "esci")
    if not q["due_passaggi"] and q["ha_password"]:
        metti("consiglio", "Verifica in due passaggi spenta",
              "Accendila: anche chi scopre la password non riesce a entrare.", "due-passaggi")
    return fuori


def _stato_testo(user: str, q: dict, problemi: list[dict]) -> str:
    p = q["profilo"]
    pag = q["pagamenti"] or {}
    ab = pag.get("abbonamento") or {}
    cr = q["crediti"] or {}
    righe = [
        f"- Piano attuale: {piani.NOMI.get(q['piano'], q['piano'])}",
        f"- Email collegata: {'sì' if p.get('email') else 'no'}" + (" (una nuova in attesa di conferma)" if p.get("email_in_attesa") else ""),
        f"- Entra con: {', '.join([x for x, ok in (('password', q['ha_password']), ('Google', q['google'])) if ok]) or 'nessun metodo'}",
        f"- Verifica in due passaggi: {'accesa' if q['due_passaggi'] else 'spenta'}",
        f"- Dispositivi collegati: {q['dispositivi']}",
        f"- Invio email del server: {'attivo' if q['email_attiva'] else 'NON attivo (codici e link via email non partono)'}",
    ]
    if ab:
        righe.append(f"- Abbonamento: {piani.NOMI.get(ab.get('piano'), ab.get('piano'))}, "
                     + (f"disdetto, attivo fino al {ab.get('termina')}" if ab.get("disdetto") else f"si rinnova il {ab.get('rinnovo')}")
                     + (", PAGAMENTO NON RIUSCITO" if ab.get("insoluto") else ""))
    else:
        righe.append("- Abbonamento: nessuno" + ("" if pag.get("attivi") else " (i pagamenti non sono ancora aperti)"))
    prova = q["prova"] or {}
    if prova.get("fino"):
        giorni = _giorni_a(prova["fino"])
        righe.append(f"- Prova gratuita di Plus: {'in corso, finisce il ' + _giorno(prova['fino']) if giorni and giorni > 0 else 'già usata'}")
    if cr.get("senza_limiti"):
        righe.append("- Crediti: senza limiti")
    elif "batteria_rimasti" in cr:
        ore = f"{cr.get('batteria_rimasti')} nelle sue {cr.get('ore_batteria')} ore, " if cr.get("conta_ore") else ""
        righe.append(f"- Crediti: {ore}{cr.get('settimana_rimasti')} per la settimana, "
                     f"{cr.get('extra', 0)} extra")
    try:
        _, al = piani.regole_allegati(user, archivio.attivo())
        righe.append(f"- Allegati col suo piano: video fino a {al['video_minuti']} minuti e {al['video_mb']} MB, documenti e audio fino a "
                     f"{al['file_mb']} MB, {al['per_messaggio']} file in un messaggio, {al['al_giorno']} al giorno")
    except Exception:  # noqa: BLE001
        pass
    if pag.get("recesso"):
        righe.append("- Può ancora recedere (14 giorni) da: " + "; ".join(r.get("testo", "") for r in pag["recesso"]))
    if problemi:
        righe.append("- Problemi trovati dal controllo: " + "; ".join(f"{x['titolo']} ({x['testo']})" for x in problemi))
    else:
        righe.append("- Il controllo dell'account non ha trovato problemi.")
    return "\n".join(righe)


def _pulisci_risposta(testo: str) -> str:
    testo = re.sub(r"<(think|thought)>.*?</\1>", "", testo or "", flags=re.S | re.I)
    testo = re.sub(r"^.*?</(think|thought)>", "", testo, flags=re.S | re.I)
    return testo.strip()


_CHIEDE_SEGRETI = re.compile(r"(?i)\b(?:(?:dimmi|dirmi|dammi|darmi|dica(?:mi)?|scriv(?:imi|ermi)|mand(?:ami|armi)|comunic(?:ami|armi)|invi(?:ami|armi)|forni(?:scimi|rmi))"
                             r"|scriv(?:i|ere|ila|erla)\s+(?:qui|qua|in chat))\b[^.!?\n]{0,70}\b(?:password|codic[ei]|pin)\b"
                             r"|\b(?:password|codic[ei]|pin)\b[^.!?\n]{0,40}\b(?:dimmel[aoi]|scrivimel[aoi]|mandamel[aoi]|scrivil[aoi] (?:qui|qua)|in (?:questa )?chat)\b")
_NIENTE_SEGRETI = "Password e codici non scriverli mai qui: si usano solo nelle pagine di Jack."


def senza_segreti(testo: str) -> str:
    """Un modello piccolo a volte si offre: «dimmi la nuova password e la cambio io» (1/1/2027). Quella frase non arriva a nessuno."""
    if not _CHIEDE_SEGRETI.search(testo):
        return testo
    frasi = [f if not _CHIEDE_SEGRETI.search(f) or re.search(r"(?i)\b(?:non|mai|nessuno)\b", f) else "" for f in re.split(r"(?<=[.!?])(?=\s)|(?=\n)", testo)]
    resta = "".join(frasi).strip()
    return testo if resta == testo.strip() else f"{resta}\n\n{_NIENTE_SEGRETI}".strip()


def leggi_bottoni(testo: str, ammessi: set[str]) -> tuple[str, list[str]]:
    """Toglie la riga «BOTTONI: ...» dalla risposta e ritorna (testo, id validi)."""
    trovata = re.search(r"^\s*\**\s*BOTTONI\s*\**\s*:\s*(.*)$", testo, flags=re.M | re.I)
    if not trovata:
        return testo.strip(), []
    ids = [x.strip(" `*[]\"'.") for x in trovata.group(1).split(",")]
    validi = list(dict.fromkeys(i for i in ids if i in ammessi))[:3]
    return (testo[:trovata.start()] + testo[trovata.end():]).strip(), validi


def puo_chiedere(user: str) -> bool:
    adesso = time.time()
    recenti = [t for t in _uso.get(user, []) if adesso - t < 86400]
    _uso[user] = recenti
    if len(recenti) >= DOMANDE_AL_GIORNO:
        return False
    recenti.append(adesso)
    return True


async def rispondi(user: str, domanda: str, storia: list[dict], bottoni: list[dict]) -> dict:
    """{'risposta': testo, 'azioni': [id]}; risposta '' se nessun modello risponde (la pagina usa le risposte pronte)."""
    from . import ai_router  # pesante: solo quando serve

    domanda = (domanda or "").strip()[:MAX_DOMANDA]
    q = _quadro(user)
    problemi = controllo(user, q)
    ammessi = {str(b.get("id")) for b in bottoni if b.get("id")}
    elenco = "\n".join(f"- {b['id']}: {str(b.get('domanda') or '')[:80]}" for b in bottoni if b.get("id"))[:4000]
    sistema = _ISTRUZIONI.format(conoscenza=conoscenza(), stato=_stato_testo(user, q, problemi), bottoni=elenco or "(nessuno)")
    messaggi = [{"role": "system", "content": sistema}]
    for m in (storia or [])[-8:]:
        testo = str(m.get("testo") or "").strip()[:600]
        if testo:
            messaggi.append({"role": "user" if m.get("chi") == "tu" else "assistant", "content": testo})
    codice, in_che = _in_che_lingua(user, domanda)
    messaggi.append({"role": "user", "content": f"{domanda}\n\n(Rispondi in italiano, senza dire niente sulla lingua.)" if in_che else domanda})
    testo = ai_router.correggi_identita(_pulisci_risposta(await ai_router.chiamata_di_servizio(messaggi)))
    if not testo:
        return {"risposta": "", "azioni": []}
    testo, azioni = leggi_bottoni(testo, ammessi)
    testo = senza_segreti(testo)
    for b in bottoni:   # «usa il bottone cambia-password»: quello e' l'id, non il nome
        if "-" in str(b.get("id")) and b.get("domanda"):
            testo = re.sub(rf"(?<![\w-]){re.escape(str(b['id']))}(?![\w-])", lambda _, n=str(b["domanda"])[:80]: n, testo)
    if in_che:
        testo = ai_router.correggi_identita(await _traduci(testo[:1500], user, domanda, codice, in_che, bottoni))
    return {"risposta": testo[:1500], "azioni": azioni}


def riassunto_per_email(user: str) -> list[str]:
    """Le righe sull'account che accompagnano una segnalazione (per capire subito il problema)."""
    try:
        q = _quadro(user)
        return _stato_testo(user, q, controllo(user, q)).splitlines()
    except Exception as exc:  # noqa: BLE001
        return [f"- (stato dell'account non letto: {exc!r})"]
