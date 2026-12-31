# Le pagine nuove del sito (22/12): Sicurezza, Aiuto, Novità e le pagine per mestiere.
# Si esegue dentro genera.py (usa pagina, sezione, scheda, prova, telefono, e se/no/o_se: le frasi vere solo quando una
# cosa e' accesa sul server, con gli interruttori di app/rotte_scarica.py).
import json as _json
import html as _html
import os as _os
import re as _re

def testata(occhiello, titolo, scuro, testo, azioni=True, secondo=None):
    a = ''
    if azioni:
        a = '<div class="azioni">' + prova("Prova Jack gratis")
        if secondo: a += f'<a class="bottone secondo" href="{secondo[1]}">{secondo[0]}</a>'
        a += '</div>\n  <p class="sotto-cta solo-nuovi">Gratis, senza carta.</p>'
    return f'''<section class="testata-pag">
  <span class="occhiello">{occhiello}</span>
  <h1>{titolo} <span>{scuro}</span></h1>
  <p>{testo}</p>
  {a}
</section>

'''


def domanda(d, r): return f'<details><summary>{d}</summary><p>{r}</p></details>'

def domande(*voci):
    """Ogni voce e' (domanda, risposta), oppure un pezzo gia' pronto: se("vendita", domanda(...))."""
    return '<div class="domande">' + ''.join(v if isinstance(v, str) else domanda(*v) for v in voci) + '</div>'

def griglia_se(*voci):
    """Come griglia: ogni voce e' (titolo, testo), oppure una scheda gia' pronta dentro un interruttore."""
    return '<div class="fiducia-g">' + ''.join(v if isinstance(v, str) else scheda(*v) for v in voci) + '</div>'

def chiedi(*frasi):
    """Le frasi da provare: un tocco, e la frase e' nella casella in fondo alla pagina (static/sito.js, data-chiedi)."""
    return '<div class="chiedi-lista">' + ''.join(f'<button type="button" data-chiedi="{_html.escape(f, quote=True)}">«{f}»</button>' for f in frasi) + '</div>'

# ═════════════ SCENE: Jack al lavoro (telefono a sinistra, il lavoro finito a destra) ═════════════
_MIC = '<svg class="i" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg>'
def tu(testo, voce=False):
    v = f'<span class="bn-voce">{_MIC}A voce</span><br>' if voce else ''
    return f'<div class="pd-tu"><span>{v}{testo}</span></div>'
def jk(testo): return f'<p>{testo}</p>'
def file_(nome, tipo="PDF"): return f'<span class="chip-j"><span class="pdf{" doc" if tipo == "DOC" else ""}">{tipo}</span>{nome}</span>'

def banco(battute, foglio, tinta, nota="Esempio dimostrativo: nomi e prezzi sono inventati."):
    chat = ''.join(b.replace('>', f' style="--n:{n}">', 1).replace('class="pd-tu"', 'class="pd-tu pz"').replace('<p style', '<p class="pz" style') for n, b in enumerate(battute))
    tel = telefono('<div class="tel-testa"><svg class="i" viewBox="0 0 24 24"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg><b>Jack</b><svg class="i" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg></div>'
                   f'<div class="tel-chat">{chat}</div><div class="tel-casella"><span>Scrivi a Jack…</span>{_MIC}</div>')
    return (f'<section class="banco entra" aria-label="Jack al lavoro"><div class="banco-palco" style="--tinta:{tinta}">{tel}'
            f'<div class="banco-foglio pz" style="--n:3">{foglio}</div></div><p class="banco-nota">{nota}</p></section>\n\n')

SCENA_ART = banco(
  [tu("Preventivo per il bagno di Rossi: 12 metri di piastrelle, sanitari e macerie", voce=True),
   jk("Fatto: <b>1.808,40 €</b> con IVA al 10%.<br>" + file_("Preventivo_47_Rossi.pdf")),
   tu("Scrivimi anche il messaggio per mandarglielo"), jk("Eccolo, pronto da copiare. Venerdì ti ricordo di richiamarlo.")],
  '<div class="doc-f"><div class="df-testa"><b>Preventivo n. 47</b><span class="chip-x">Pronto</span></div><p class="df-cli">Rifacimento bagno · Mario Rossi</p>'
  '<div class="df-righe"><span>Rimozione del vecchio rivestimento</span><b>380,00 €</b><span>Piastrelle gres 60×60 · 12 m²</span><b>384,00 €</b>'
  '<span>Posa piastrelle · 12 m²</span><b>540,00 €</b><span>Smontaggio e rimontaggio sanitari</span><b>220,00 €</b><span>Smaltimento macerie</span><b>120,00 €</b></div>'
  '<div class="df-tot"><span>Imponibile</span><b>1.644,00 €</b><span>IVA 10%</span><b>164,40 €</b><span class="t">Totale</span><b class="t">1.808,40 €</b></div></div>', "#5a3a24")

SCENA_PRO = banco(
  [tu("Leggi questo contratto e dimmi cosa rischia il mio cliente<br>" + file_("Contratto.pdf")),
   jk("Ho letto tutte le 38 pagine. Due punti da guardare: il rinnovo automatico e la penale."),
   tu("Scrivi una proposta di modifica"), jk("Ecco la bozza, da controllare.<br>" + file_("Proposta_modifiche.docx", "DOC"))],
  '<div class="doc-f"><div class="df-testa"><b>Contratto di fornitura</b></div><p class="df-cli">38 pagine · 2 punti da guardare</p>'
  '<div class="ct-art"><b>Art. 7 · Durata</b><p>Il contratto <mark>si rinnova per 24 mesi</mark> salvo disdetta da inviare almeno <mark>180 giorni prima</mark> della scadenza.</p>'
  '<span class="ct-nota">Preavviso molto lungo. Proposta: rinnovo di 12 mesi, disdetta a 60 giorni.</span></div>'
  '<div class="ct-art"><b>Art. 12 · Penali</b><p>Per ogni giorno di ritardo è dovuta una penale <mark>del 2%, senza limite massimo</mark>.</p>'
  '<span class="ct-nota">Manca un tetto. Proposta: massimo il 10% del valore dell\'ordine.</span></div></div>', "#24345c",
  "Esempio dimostrativo: il contratto è inventato. Jack può sbagliare: controlla sempre.")

SCENA_STU = banco(
  [tu("Interrogami sulla crisi del 1929"),
   jk("Domanda 3 di 10. Cosa successe il 24 ottobre?"),
   tu("Il giovedì nero: crollò la Borsa di Wall Street", voce=True),
   jk("<b>Giusto.</b> Aggiungi perché: speculazione e credito facile. Andiamo avanti?")],
  '<div class="sk-pila"><div class="sk-carta"><small>Storia · Scheda 4 di 10</small><h3>Perché il crollo della Borsa diventò una crisi mondiale?</h3>'
  '<p>Le banche americane richiamarono i prestiti fatti all\'Europa, il commercio si fermò e la crisi passò da un paese all\'altro.</p>'
  '<div class="sk-barra">' + '<i class="si"></i><i class="no"></i><i class="si"></i>' + '<i></i>' * 7 + '</div></div></div>', "#3c2f63", "Esempio dimostrativo. Jack prepara le schede dai tuoi appunti.")

_piatti = [("Margherita", "6,00 €", "Tomato, mozzarella, basil", "Tomaten, Mozzarella, Basilikum"),
           ("Diavola", "7,50 €", "Tomato, mozzarella, spicy salami", "Tomaten, Mozzarella, scharfe Salami"),
           ("Ortolana", "8,00 €", "Tomato, mozzarella, grilled vegetables", "Tomaten, Mozzarella, gegrilltes Gemüse"),
           ("Tiramisù", "5,00 €", "Coffee and mascarpone dessert", "Dessert mit Kaffee und Mascarpone")]
SCENA_ATT = banco(
  [tu("Traduci il menu in inglese e tedesco, pronto da stampare"),
   jk("Pronto, con i nomi dei piatti lasciati in italiano.<br>" + file_("Menu_3_lingue.pdf")),
   tu("E ricordami lunedì di ordinare la farina", voce=True), jk("Va bene: lunedì alle 9 ti avviso.")],
  '<div class="mn-foglio"><h3>Da Gino</h3><div class="mn-lingue">Italiano · English · Deutsch</div>'
  + ''.join(f'<div class="mn-piatto"><b>{a}</b><span>{b}</span><small translate="no">{c}<br>{d}</small></div>' for a, b, c, d in _piatti) + '</div>', "#5c2f22")

_BUSSA = '<svg class="cs-orbita" viewBox="0 0 22 22" aria-hidden="true"><ellipse cx="11" cy="11" rx="8.8" ry="3.5" transform="rotate(-76 11 11)"/><circle cx="11" cy="11" r="3.1"/></svg>'  # il segno di quando Jack ha bisogno di te
SCENA_SIC = banco(
  [tu("Metti in ordine la cartella Fatture sul PC"),
   jk("Ci sono 48 file. Li divido per anno e per cliente. Prima ti chiedo il permesso."),
   tu("Ok, vai"), jk("Fatto: 48 file in ordine, nessuno cancellato.")],
  f'<div class="sc-permesso"><div class="code-consenso" aria-hidden="true"><div class="cs-testa">{_BUSSA}<span class="cs-domanda">Posso usare mouse e tastiera di PC1?</span></div>'
  '<div class="cs-perche">Sul PC vedi cosa fa. Lo fermi quando vuoi: con Esc sul PC, oppure con lo Stop qui.</div>'
  '<div class="cs-azioni"><span>No</span><span class="cs-si">Sì</span><span class="cs-sempre">Sempre in questa chat</span></div></div>'
  f'<div class="code-consenso" aria-hidden="true"><div class="cs-testa">{_BUSSA}<span class="cs-domanda">Mando questo a Mario Rossi?</span></div>'
  '<div class="cs-messaggio">Buongiorno, le mando il preventivo del bagno.</div>'
  '<div class="cs-azioni"><span>No</span><span class="cs-si">Manda</span></div></div></div>', "#1f4a3a", "Esempio dimostrativo. Le richieste di permesso sono quelle vere dell\'app.")

# ═════════════ SICUREZZA ═════════════
sic = testata("Sicurezza e privacy", "Jack lavora per te.", "Comandi sempre tu.",
  o_se("posta", "Jack usa il tuo computer, legge la tua posta, prepara le tue fatture. Qui c'è come lo fa, e cosa non fa senza di te.",
       "Jack usa il tuo computer, legge i tuoi file, prepara le tue fatture. Qui c'è come lo fa, e cosa non fa senza di te."), azioni=False)
sic += SCENA_SIC
sic += sezione("Sul tuo computer", "Il PC resta tuo.", "", "Jack Code e «Usa il PC» funzionano solo sui computer che colleghi tu, e solo come decidi tu.", griglia(
  ("Lo colleghi tu, lì davanti", "La prima volta che colleghi un computer, Jack te lo chiede su quel computer: rispondi «Sì» lì davanti. Nessuno si collega al tuo PC senza di te."),
  ("Solo la cartella che scegli", "Con i file lavora solo nella cartella che scegli per la sessione. Per un comando che tocca altro ti chiede il permesso, e i file con chiavi e password non li apre."),
  ("Decidi tu quanto fa da solo", "In Manuale ti chiede ogni modifica. In Auto fa il lavoro da solo e ti chiede per i messaggi, i comandi insoliti e le cose rischiose. «Ignora autorizzazioni» non chiede più niente: la accendi solo tu, con una conferma, e vale per quella sessione."),
  ("Si torna indietro", "Prima di cambiare un file ne tiene una copia sul tuo computer, per rimetterlo com'era. E la tua cartella utente non la cancella mai, in nessuna modalità."),
  ("Lo vedi e lo fermi", "Quando Jack usa mouse e tastiera, su Windows una scheda in alto a destra ti dice cosa sta facendo. Lo fermi quando vuoi: col suo pulsante, con Esc, o dal telefono con Stop."),
  ("Scolleghi con un tocco", "«Scollega questo PC» toglie il collegamento e l'avvio automatico: il computer non si ricollega finché non lo chiedi tu.")), id_="computer")
sic += sezione("Il tuo account", "Chiuso bene.", "Senza complicarti la vita.", None, griglia(
  ("Password mai in chiaro", "La tua password non la conosce nessuno: Jack ne tiene solo un'impronta che non si può decifrare. Lo stesso per il PIN."),
  ("Verifica in due passaggi", "Accendila in Impostazioni › Privacy e sicurezza: per entrare serve anche il codice dell'app di autenticazione."),
  ("Un codice per le cose importanti", "Per cambiare password o email, scegliere un PIN nuovo o eliminare l'account ti arriva un codice per email."),
  ("Accessi nuovi? Lo sai subito", "Se qualcuno entra da un dispositivo nuovo ti arriva un'email. Con «Esci da tutti gli altri dispositivi» stacchi anche i PC collegati."),
  ("Chat col PIN", "Le chat e i progetti protetti si aprono solo col tuo PIN. E Jack non ci guarda quando cerca tra le tue conversazioni."),
  ("Tentativi a vuoto, fermati", "Dopo 5 PIN o codici sbagliati Jack fa aspettare, ogni volta un po' di più. Le comunicazioni sono sempre cifrate.")), id_="account")
sic += sezione("I tuoi dati", "Li vedi, li porti via, li cancelli.", "", None, griglia(
  ("La memoria la decidi tu", "In Impostazioni › Memoria vedi tutto quello che Jack ricorda di te: lo correggi, lo cancelli, o spegni la memoria."),
  ("Scarica tutto", "Da Privacy e sicurezza, «Scarica i miei dati»: in un file hai chat, promemoria, app collegate e piano. Se vuoi, anche una copia ogni settimana per email."),
  ("Cancelli davvero", "Cancelli una chat e spariscono anche i suoi file. Elimini l'account e si cancella subito tutto; nelle copie di sicurezza sparisce da solo entro poche settimane. Resta solo la prova degli acquisti, che la legge chiede di tenere."),
  ("File privati", "Gli allegati stanno in un archivio privato: si aprono solo dal tuo account, con collegamenti che scadono dopo un'ora."),
  ("La carta la vede solo Stripe", "I pagamenti passano dalle pagine sicure di Stripe. Jack non vede mai i dati completi della tua carta."),
  ("Niente indirizzo IP in chiaro", "Nel database di Jack il tuo indirizzo IP non c'è: c'è solo un'impronta da cui non si risale a te.")), id_="dati")
sic += sezione("App collegate e Team", "Quello che colleghi non diventa allenamento.", "", None, griglia(
  ("Un permesso, non la password", "Quando colleghi un'app approvi i permessi sulla pagina del servizio. Jack riceve un'autorizzazione, la tiene cifrata, e «Scollega» la cancella."),
  ("Mai per addestrare", "Quello che Jack legge dalle app collegate e i dati del Team vanno solo a servizi di IA che non li usano per addestrare modelli."),
  ("Meglio fermarsi", "Se in quel momento nessuno di quei servizi risponde, Jack non risponde, piuttosto che usarne un altro.")), id_="app")
sic += sezione("Domande", "Domande sulla sicurezza", "", None, domande(
  ("Le mie chat servono ad addestrare l'IA?", "Quello che Jack legge dalle app collegate, gli allegati, le chat col PIN, quelle temporanee e tutto il Team, no: mai. Per le altre chat, e per trascrivere gli audio, Jack usa diversi servizi di intelligenza artificiale; alcuni, nei loro livelli gratuiti, possono usare le richieste per migliorare i loro modelli. <a href=\"/privacy\">Informativa privacy</a>"),
  ("Dove sono i miei dati?", "Il server di Jack è in Europa, a Francoforte. I fornitori che usa e i paesi dove hanno sede sono tutti elencati, con le garanzie del GDPR. <a href=\"/privacy\">Informativa privacy</a>"),
  ("Jack può fare cose sul mio PC quando non ci sono?", "Solo se glielo chiedi tu, solo sui PC che hai collegato tu, e solo come permette la modalità che hai scelto. Quando qualcuno guarda lo schermo del PC da un altro dispositivo, l'icona di Jack vicino all'orologio ha un punto rosso."),
  ("Jack può mandare messaggi a nome mio?", "<span>Prepara il messaggio e te lo fa vedere: parte solo col tuo OK.</span> <span>Se vuoi puoi toccare «Sempre a…» per una persona, e in quella chat non te lo chiede più.</span> <span>Solo in «Ignora autorizzazioni», che accendi tu, lo manda senza chiedere.</span>"
    + se("posta", " <span>Per le mail a più persone vedi l'elenco e confermi una volta sola.</span>")),
  ("Jack può sbagliare?", "Sì: è un'intelligenza artificiale. Sotto ogni risposta vedi cosa ha fatto davvero, e per le cose importanti (soldi, salute, legge) controlla sempre.")))

# ═════════════ AIUTO ═════════════
aiu = testata("Aiuto", "Come si fa?", "Le risposte veloci.", "Le cose da sapere, passo per passo. Chiedi qui sotto: la risposta arriva subito, anche se non hai un account.", azioni=False)
# La chat dell'assistenza (static/sito-assistenza.js): risponde con le domande di questa pagina, senza AI. Senza script resta nascosta.
aiu += '''<section class="assist entra" id="assistenza" aria-label="Assistenza" hidden>
  <div class="assist-testa"><img src="/static/icons/jack-logo.webp" alt=""><span><b>Assistenza</b><small>Risposte pronte, e una persona se serve</small></span></div>
  <div class="assist-chat" role="log" aria-live="polite"></div>
  <form class="assist-scrivi"><input maxlength="300" autocomplete="off" enterkeyhint="send" placeholder="Scrivi la tua domanda" aria-label="Scrivi la tua domanda">
    <button aria-label="Manda"><svg class="i" viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg></button></form>
</section>
'''
aiu += '<nav class="indice-aiuto entra" aria-label="Argomenti"><a href="#entrare">Non riesco a entrare</a><a href="#inizia">Iniziare</a><a href="#serve">Cosa serve</a><a href="#pc">Il tuo computer</a><a href="#ogni-giorno">Ogni giorno</a><a href="#app">App collegate</a><a href="#piano">Piano e pagamenti</a><a href="#account">Account e privacy</a><a href="#team">Jack Team</a></nav>\n'
aiu += sezione("", "Non riesco a entrare", "", None, domande(
  ("Ho dimenticato la password", "<a href=\"/password-dimenticata\">Chiedi una password nuova</a>: scrivi la tua email e ti arriva un link. Vale un'ora."),
  ("Non mi arriva l'email o il codice", "Guarda nello spam e nella Posta promozioni, e controlla di aver scritto bene l'indirizzo. Aspetta un minuto e chiedila di nuovo: vale sempre l'ultima arrivata. Se non arriva ancora niente, scrivici."),
  ("Dice che l'email o la password sono sbagliate", "Controlla le maiuscole e gli spazi, e prova con l'altra tua email se ne hai due. Se non va, <a href=\"/password-dimenticata\">scegli una password nuova</a>."),
  ("Ho perso il telefono con i codici", "Quando ti chiede il codice, tocca «Usa un codice di riserva» e scrivi uno di quelli che hai salvato quando hai acceso la verifica in due passaggi. Se non li hai più, scrivici dall'email del tuo account."),
  ("Dice che ci sono troppi tentativi", "È una protezione contro chi prova a indovinare le password. Aspetta il tempo che vedi scritto e riprova: il tuo account è al sicuro."),
  ("Qualcuno è entrato nel mio account", "<a href=\"/password-dimenticata\">Cambia subito la password</a>: chi era dentro viene fatto uscire. Poi accendi la verifica in due passaggi in Impostazioni › Privacy e sicurezza. Se non riesci più a entrare, scrivici."),
  ("Jack non si apre o è lento", "<a href=\"/stato\">Guarda se Jack funziona</a>. Se è tutto a posto, prova a ricaricare la pagina o a cambiare rete.")), id_="entrare")
aiu += sezione("", "Iniziare", "", None, domande(
  ("In cosa è diverso da una normale chat AI?", "Una chat ti risponde e basta. Jack fa anche il lavoro: prepara i file, si ricorda di te, ti avvisa all'ora giusta e, da Plus in su, lavora sul tuo computer mentre sei fuori."),
  ("Come comincio?", "<span>Crea l'account con la tua email: è gratis, e non serve la carta.</span>"
    + se("google", " <span>Puoi entrare anche con Google.</span>") + se("apple", " <span>Puoi entrare anche con Apple.</span>")
    + se("posti", ' <span>Se i posti sono finiti ti mettiamo in lista, e ti scriviamo appena se ne libera uno.</span>')
    + ' <a class="solo-nuovi" href="/?modo=registrati">Prova Jack</a>'),
  ("Come installo Jack come app?", "<a href=\"/scarica\">Vai su Scarica</a>: la pagina riconosce il tuo dispositivo. Ci sono le app per Windows, Mac, Linux e Android. Su iPhone apri Jack in Safari, tocca Condividi e poi «Aggiungi alla schermata Home». Le app si aggiornano da sole."),
  ("Come parlo con Jack a voce?", "Tocca il microfono nella casella per dettare, oppure il tasto della voce per una conversazione vera. Le 8 voci le provi e le scegli in Impostazioni › Voce, oppure toccando il nome in alto mentre parlate."),
  ("In che lingua parla?", "In 50 lingue. Cambi la lingua dell'app in Impostazioni › Personalizzazione › «Lingua dell'app»; Jack risponde nella lingua in cui gli scrivi.")), id_="inizia")
aiu += sezione("", "Cosa serve, in breve", "", None, griglia_se(
  ("Basta il telefono", "Chat e voce, ricerche, PDF, Word ed Excel, foto, promemoria e messaggi pronti da copiare. Anche con Gratis."),
  ("Serve il computer acceso", "WhatsApp, i tuoi file, i tuoi programmi e Paint. Da Plus in su, con Jack installato sul computer."),
  ("Non lo fa", "Non telefona ad altre persone, non paga al posto tuo e non manda le fatture allo SDI. E può sbagliare: quello che conta, controllalo prima di mandarlo.")), id_="serve")
aiu += sezione("", "Il tuo computer", "", None, domande(
  ("Come collego il PC?", "Da Plus in su. <a href=\"/scarica\">Installa Jack per Windows, Mac o Linux</a> ed entra col tuo account: il computer si collega da solo. La prima volta Jack ti chiede conferma su quel computer: rispondi «Sì». Poi basta lasciarlo acceso, e Jack ci lavora anche quando sei fuori."),
  ("Come fermo Jack mentre usa il PC?", "Sul PC premi Esc, o il pulsante nella scheda in alto a destra. Dal telefono tocca Stop."),
  ("Come scollego un computer?", "Sul computer collegato usa «Scollega questo PC»: toglie il collegamento e l'avvio automatico, e il PC non si ricollega finché non lo chiedi tu."),
  ("Posso accendere il PC da lontano?", "Sì, se è un computer fisso collegato col cavo di rete e in casa c'è un altro tuo PC acceso: scrivi «accendi il PC»."),
  ("Cosa scelgo tra Manuale e Auto?", "In Manuale Jack ti chiede ogni modifica e quasi ogni comando. In Auto fa da solo il lavoro che gli hai dato, e ti chiede per i messaggi, i comandi insoliti e le cose rischiose. I comandi pericolosi li vedi sempre in rosso. Al computer cambi modalità anche con Maiusc+Tab.")), id_="pc")
aiu += sezione("", "Ogni giorno", "", None, domande(
  ("Come mi faccio chiamare da Jack?", "<span>Scrivi o di' «chiamami domani alle 7». Servono le notifiche accese.</span> " + o_se("chiamata",
    "Con l'app Android il telefono squilla come per una chiamata vera, anche bloccato: rispondi, e Jack te lo dice a voce. Sugli altri dispositivi ti arriva una notifica da toccare.",
    "All'ora giusta ti arriva una notifica come una chiamata: la tocchi, e Jack te lo dice a voce.")),
  ("Come faccio un PDF, un Word o un Excel?", "Chiedilo: «fammi un PDF con la lettera per il condominio» o «un Excel delle spese del mese». Sotto la risposta trovi il pulsante per scaricarlo."),
  ("Come faccio fare un sito a Jack?", "Scrivi in chat cosa ti serve, per esempio «fammi il sito della trattoria». Jack ti mostra tre bozze, che non costano niente: ne scegli una, lui la finisce, e la cambi a parole quando vuoi. Poi mandi il link a chi vuoi tu. Funziona anche con le app e i giochi."),
  ("Come registro una riunione o una lezione?", "Registra col telefono e manda l'audio a Jack col «+»: ti dà riassunto, decisioni e cose da fare. Fino a 10 minuti con Gratis, 1 ora da Plus in su."),
  ("Come cancello quello che Jack ricorda?", "In Impostazioni › Memoria vedi i ricordi divisi per argomento: li correggi, li cancelli uno a uno, o spegni la memoria."),
  ("Come faccio le foto?", "Scrivi «fammi una foto di…»: Jack la crea, gratis, fino al numero al giorno del tuo piano.<!--TOP--><span> Da Plus in su, le foto top col modello migliore consumano l'uso del piano.</span><!--/TOP-->")), id_="ogni-giorno")
aiu += sezione("", "App collegate", "", None, domande(
  se("posta", domanda("Come collego posta, Drive o calendario?", "<span>Le app collegate sono comprese dal piano Plus in su.</span> <span>In Impostazioni › Connettori scegli l'app e approvi i permessi sulla sua pagina. Puoi collegare anche più account.</span>")),
  no("posta", domanda("Come collego le mie app?", "<span>Le app collegate sono comprese dal piano Plus in su.</span> <span>In Impostazioni › Connettori scegli l'app, per esempio Notion, Todoist, pCloud o Trello, e approvi i permessi sulla sua pagina. Puoi collegare anche più account.</span>")),
  ("Jack cambia cose nelle mie app da solo?", "No: prima di cambiare, mandare o cancellare qualcosa ti chiede l'OK, con un pulsante in chat."),
  ("Come scollego un'app?", "In Impostazioni › Connettori tocca «Scollega»: l'autorizzazione si cancella. Puoi ritirarla anche dalle impostazioni del servizio.")), id_="app")
aiu += sezione("", "Piano e pagamenti", "", None, domande(
  se("vendita", domanda("Come cambio o disdico il piano?", "In Impostazioni › Piano. Se sali, il nuovo piano parte subito e paghi solo la differenza; se scendi, cambia dal rinnovo. Se disdici, il piano resta fino alla fine del periodo pagato.")
    + domanda("Cos'è il credito?", "Sono euro che carichi quando vuoi, come la ricarica del telefono, e non scadono. Servono per i lavori grossi, come un sito o un'app, quando il piano non li comprende: vedi il prezzo prima, e se il lavoro non ti piace non lo paghi. Lo trovi in Impostazioni › Credito.")
    + domanda("Posso avere un rimborso?", "Entro 14 giorni dall'acquisto puoi recedere e avere indietro la parte non usata. <a href=\"/vendita\">Condizioni di vendita</a>")),
  no("vendita", domanda("Quando si può prendere un piano?", "Gli abbonamenti aprono a breve. Intanto usi Jack gratis, senza carta.")),
  se("vendita", domanda("Non riconosco un addebito", "Guarda la data e la cifra: può essere il rinnovo del piano, una ricarica del credito o l'acquisto di chi usa la tua stessa carta. In Impostazioni › Piano, «Carta e fatture», trovi tutte le ricevute. Se non torna, scrivici data, cifra e ultime 4 cifre della carta, mai il numero intero. Se la carta l'ha usata qualcuno senza permesso, bloccala subito con la tua banca.")),
  no("vendita", domanda("Non riconosco un addebito", "Per ora Jack non fa pagare niente, quindi l'addebito non è nostro. Chiedi alla tua banca chi l'ha fatto e, se non lo riconosci, blocca subito la carta.")),
  ("Dove vedo quanto uso mi resta?", o_se("gradini", "In Impostazioni › Piano. Con Gratis, Plus e Pro c'è il limite di poche ore e quello della settimana, che riparte lunedì. Con Max solo quello della settimana.",
    "In Impostazioni › Piano. Con Gratis contano i messaggi del giorno. Con Plus e Pro c'è il limite di poche ore e quello della settimana, che riparte lunedì. Con Max solo quello della settimana."))), id_="piano")
aiu += sezione("", "Account e privacy", "", None, domande(
  ("Come accendo la verifica in due passaggi?", "In Impostazioni › Privacy e sicurezza. Ti serve un'app di autenticazione sul telefono."),
  ("Come proteggo una chat col PIN?", "In Impostazioni › Privacy e sicurezza scegli il PIN per chat e progetti. Le chat protette si aprono solo col PIN."),
  ("Come scarico i miei dati?", "In Impostazioni › Privacy e sicurezza tocca «Scarica i miei dati»: chat, promemoria, app collegate e piano in un file."),
  ("Come elimino l'account?", "In Impostazioni › Account, «Elimina l'account». Ti arriva un codice per email per conferma, e poi si cancella subito tutto. Nelle copie di sicurezza sparisce da solo entro poche settimane.")), id_="account")
aiu += sezione("", "Jack Team", "", None, domande(
  ("Come creo un Team?", o_se("vendita", "Da Impostazioni › Piano tocca «Scopri Jack Team» e di' a Jack che lavoro fate: prepara le schede giuste per il vostro settore. Il Team parte quando pagate la fascia.",
    "Per ora non si può creare un Team nuovo: Jack Team apre insieme agli abbonamenti.")),
  ("Come invito le persone?", "Da Team › Persone scrivi la loro email. L'invito lo vede solo chi entra con quell'indirizzo, e lo accetta con un tocco. Niente link da girare."),
  ("Chi entra nel Team deve pagare?", "No. Si fa un account Jack gratis e accetta l'invito: finché è nel Team ha Jack con le funzioni di Plus. Jack Code si accende tra i moduli del Team."),
  ("Cosa succede se disdico il Team?", "Funziona fino alla fine del periodo pagato. Poi avete 30 giorni per esportare tutto; dopo resta solo in lettura. <a href=\"/scopri/team\">Apri la pagina del Team</a>")), id_="team")
aiu += se("supporto", '<p class="nota-fondo"><span>Non hai trovato la risposta?</span> <!--SCRIVICI--><!--/SCRIVICI--></p>\n\n')

# ═════════════ NOVITÀ ═════════════
# L'elenco nasce da solo dalla storia di static/novita.js (storico_novita.py): anche passi ritirati da tempo. Qui si
# decide cosa va sul sito. Un passo nuovo compare da solo la volta dopo; se la cosa sparisce dall'app, il suo id va in
# _VIA_ID. Rifiniture e pagine interne vanno via dal titolo (_VIA).
_VIA = ("Gestione", "più solid", "Più solid", "Piccole cose", "Più fluido", "Più veloce", "più pulit", "Più pulit", "rifinit", "Rifinit",
        "Torna", "(in arrivo)", "si prepara", "Interfaccia", "Menu", "Icone", "icone", "logo", "Logo", "faccia nuova", "grafica nuova",
        "Novità una volta", "più precis", "più ordinat", "Più comodo", "più comoda", "più chiaro", "Messaggi", "più leggibile", "Più pulita",
        "rifatt", "Rifatt", "Il cielo", "Un cielo", "tutto nuovo", "pagina pulita", "Impostazioni", "in ordine", "a schede", "si muove",
        "senza intoppi", "e finisce", "Ricerche più", "Il «+»", "sigla", "Progetti", "Controlla il suo lavoro", "Editor", "editor", "pannello",
        "Chat più", "Risposte più", "senza giri", "Account più", "più affidabile", "Jack, più", "Jack sul PC: più", "anche nelle ore",
        "Abbonati senza", "Fatture del Team più", "Il Piano", "piano con le spunte", "Cosa c'è in più", "Foto per ogni piano", "Foto e video per ogni piano",
        "Il tuo uso", "I crediti", "Crediti extra", "Jack Team tra gli", "Prezzi nella", "Jack Code è un'app", "Jack Code, dal", "Il pagamento del Team")
_VIA_ID = {
    # non ci sono piu' (tolte dal 19/12), o si fanno in un altro modo
    "riunione-e-modalita-guida", "interprete-a-tavola", "jack-guarda-dal-vivo", "tutte-le-ai-confronta", "famiglia-liste-in-comune",
    "niente-trabocchetti", "browser-vero",
    # dicono il contrario di com'e' adesso: messaggi «senza permessi», voci coi nomi vecchi, «Impostazioni → Dispositivi»
    "whatsapp-lampo", "voce-veloce", "mac-e-iphone", "pc-per-tutti",
    # la stessa cosa raccontata meglio in un'altra voce
    "otto-voci-nuove", "chat-in-finestre", "piani-e-prova", "pc-collegato-da-solo", "pc-pronto", "pulsanti-veri", "schermo-diretta",
    "schermo-diretta-2", "siti-aperti", "cornice-blu", "cornice-animata", "pannello-pc", "app-vera-android", "assistenza-che-risponde", "dettatura-casella", "voce-italiano", "invio-piu-comodo-touch",
    "gratis-tetto-giorno",
    # dal 30/12/2026 non ci sono piu' prove gratuite
    "plus-gratis-7-giorni",
}
# Queste ci sono solo quando la cosa e' accesa sul server (gli interruttori di app/rotte_scarica.py).
_NOV_SE = {"mail-e-documenti": "posta", "pro-max-ragiona-di-piu": "profondo", "piani-anno-e-sconti": "vendita", "abbonamenti-e-ricarica": "vendita",
           "recesso-14-giorni": "vendita", "team-posto-potenziato": "vendita", "pagina-credito": "vendita"}
# Il testo per chi legge dal sito: quello dell'app dice «qui», e' troppo lungo per un elenco, o promette una cosa in piu'.
_NOV_TESTI = {
    "jack-team-tra-i-piani": "Jack Team fa preventivi e fatture, tiene clienti e scadenze e ti consiglia sui numeri veri. È un abbonamento a parte: lo trovi in Impostazioni › Piano, sotto gli altri piani.",
    "piani-anno-e-sconti": "Con Plus, Pro o Max puoi pagare una volta l'anno e hai un mese in regalo.",
    "jack-team": "Per chi lavora con soci o dipendenti: chat, clienti, preventivi che il cliente accetta da un link, fatture e scadenze, coi moduli del vostro mestiere.",
    "dipinge-in-paint": "Sui PC Windows: manda una foto e scrivi «disegnala in Paint», oppure descrivi cosa vuoi vedere. Jack la dipinge col mouse, colore per colore, in una decina di minuti.",
    "jack-nella-vita-di-tutti-i-giorni": "Digli «il passaporto è nel secondo cassetto», e mesi dopo chiedigli dov'è. «Fammi le schede di questi appunti», e poi «interrogami». «Chiamami alle 7», e all'ora giusta te lo dice a voce.",
    "prenota-e-scrivi-a-tutti": "Scrivi «prenotami un tavolo da Mario per sabato alle 20»: Jack trova il contatto e prepara il messaggio. Da Plus in su, col PC acceso, su WhatsApp lo manda lui, dopo il tuo OK.",
    "invita-un-amico": "In Impostazioni › Piano trovi il tuo link: mandalo a un amico. Quando si abbona, tu ricevi 7 giorni di Plus in più.",
    "jack-si-fa-vivo": "Ogni tanto Jack ti scrive per primo: per un compleanno che si avvicina, per chiederti com'è andata una visita, e la domenica sera con la settimana che arriva. Al massimo una volta al giorno, mai di notte. Lo regoli in Impostazioni › Notifiche.",
    "avvisami-se-e-buongiorno": "Scrivi «avvisami se il volo per Londra scende sotto 80 €»: Jack controlla da solo ogni tanto, anche di notte, e ti scrive solo quando succede. Oppure «fammi il buongiorno ogni mattina alle 7»: tempo, impegni e notizie.",
    "pensa-prima-di-rispondere": "Alle domande vere Jack ora ci pensa un attimo prima di rispondere: cade molto meno nei trabocchetti e nei conti. Ai saluti risponde subito, come prima.",
    "code-modalita-permessi": "In Jack Code scegli la modalità: Auto, Manuale, Accetta modifiche, Pianificazione o Ignora autorizzazioni. I comandi pericolosi li vedi sempre in rosso. Al computer la cambi anche con Maiusc+Tab.",
    "pagina-credito": "Sono euro che carichi quando vuoi, come la ricarica del telefono, e non scadono. Servono per i lavori grossi, come un sito o un'app, quando il piano non li comprende: vedi il prezzo prima, e se il lavoro non ti piace non lo paghi. Lo trovi in Impostazioni › Credito.",
    "recesso-14-giorni": "Dopo un acquisto, in Impostazioni › Piano compare «Recedi dal contratto qui»: entro 14 giorni chiudi e ti rimborsiamo quello che non hai usato.",
    "collega-scollega-i-pc": "Apri Jack su un computer nuovo e ti chiede «Avviare la connessione?», lì e sul telefono. Lo scolleghi per ora o per sempre, e lo ricolleghi con un tocco da dove vuoi.",
    "jack-usa-il-pc": "Chiedigli cose da fare sullo schermo («apri Excel e…»): guarda, clicca e scrive. Una scheda in alto a destra ti dice cosa sta facendo, e lo fermi quando vuoi: col suo pulsante o con Esc.",
    "lavori-in-sottofondo": "Chiedi qualcosa di grosso, per esempio una ricerca completa sulle auto elettriche: Jack ci lavora da solo, e intanto puoi scrivergli d'altro. Quando finisce ti arriva una notifica.",
    "voce-mani-libere": "In Impostazioni › Voce puoi accendere «Interrompimi parlando» e, sul computer, «Ehi Jack». Sono spenti finché non li accendi.",
    "connettori-app-collegate": "In Impostazioni › Connettori colleghi Notion, Todoist, pCloud, Trello e tante altre app, anche con più account. Poi chiedi «cosa ho da fare oggi?» o «cerca il contratto su pCloud». Prima di cambiare qualcosa Jack ti chiede l'OK.",
    "scarica-app": "Dal menu del tuo account, «Scarica l'app»: per Windows, Mac e Linux c'è un programma vero, per Android l'app da installare, per iPhone e iPad i passi per averlo come app. La pagina capisce da sola che dispositivo usi.",
}

def _accenti(t):
    """In qualche voce vecchia l'accento era un apostrofo: «piu'» -> «più»."""
    for senza, con in {"piu'": "più", "perche'": "perché", "cosi'": "così", "puo'": "può", "gia'": "già", "finche'": "finché"}.items():
        for a, b in ((senza, con), (senza.capitalize(), con.capitalize())): t = _re.sub(rf"\b{a}(?!\w)", b, t)
    return t

def novita_pulite():
    """Le novita' da mostrare sul sito, dalla piu' recente: [{"id", "data", "titolo", "testo", "se"}]. «se» e' l'interruttore
    che le accende («» = vere sempre). Le usa la pagina Novita', e la pagina iniziale attraverso _per_giorno."""
    pulite, visti = [], set()
    for v in _json.load(open(D + 'storico.json', encoding='utf-8')):
        testo = _NOV_TESTI.get(v["id"], v["testo"])
        scelta = v["id"] in _NOV_TESTI  # il testo l'abbiamo riscritto apposta: resta anche se il titolo somiglia a una rifinitura
        if v["id"] in _VIA_ID or v["titolo"] in visti or len(testo) > 280: continue
        if not scelta and any(p in v["titolo"] for p in _VIA): continue
        if any(n in v["titolo"] + testo for n in ("Claude", "Gemini", "GPT", "Grok", "Mistral", "OpenRouter")): continue
        visti.add(v["titolo"])
        pulite.append({"id": v["id"], "data": v["data"], "titolo": _accenti(v["titolo"]), "testo": _accenti(testo), "se": _NOV_SE.get(v["id"], "")})
    return pulite

_MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
def _giorno(d):
    a, m, g = d.split("-"); return f"{int(g)} {_MESI[int(m) - 1]} {a}"
_nov = novita_pulite()
_per_giorno = {}  # giorno -> le sue novita' vere sempre: i puntini della pagina iniziale (genera.py)
for v in _nov:
    if not v["se"]: _per_giorno.setdefault(v["data"], []).append(v)
nov = testata("Novità", "Jack cresce ogni giorno.", "Ecco cosa c'è di nuovo.",
  "Le cose nuove che puoi usare, dalla più recente. Nell'app te le mostra Jack stesso, una volta sola, con un piccolo giro.", azioni=False)
_lista = ''
for data in dict.fromkeys(v["data"] for v in _nov):
    voci = [(v["se"], f'<article class="nov-voce"><h3>{_html.escape(v["titolo"])}</h3><p>{_html.escape(v["testo"])}</p></article>') for v in _nov if v["data"] == data]
    assert any(not quando for quando, _ in voci), f"{data}: solo novita' spente, il giorno resterebbe vuoto"
    _lista += f'<div class="nov-giorno entra"><time datetime="{data}">{_giorno(data)}</time><div class="nov-voci">'
    _lista += ''.join(se(quando, x) if quando else x for quando, x in voci)
    _lista += '</div></div>'
nov += f'<section class="sezione novita-lista">{_lista}</section>\n\n'

# ═════════════ PER MESTIERE ═════════════
def per(occhiello, titolo, scuro, testo, esempi, schede, team, domande_=(), scena="", titoli=()):
    """titoli: quello delle frasi da provare e quello delle schede, diversi per ogni mestiere."""
    s = testata(occhiello, titolo, scuro, testo, secondo=("Vedi i piani", "/scopri/piani"))
    s += scena
    s += sezione("Prova a chiedergli", titoli[0], "", "Tocca una frase: la trovi pronta nella casella in fondo.", chiedi(*esempi))
    s += sezione("Cosa fa per te", titoli[1], "", None, griglia_se(*schede))
    if team:
        s += sezione("Con Jack Team", team[0], "", team[1], '<div class="chip-griglia">' + ''.join(f'<span>{c}</span>' for c in team[2]) + '</div>',
                     seguito=("Scopri Jack Team", "/scopri/team"))
    if domande_: s += sezione("Domande", "Domande frequenti", "", None, domande(*domande_))
    return s

art = per("Per artigiani", "Tu in cantiere.", "Jack in ufficio.",
  "Idraulici, elettricisti, muratori, imbianchini: preventivi dal furgone, clienti e scadenze in ordine, promemoria all'ora giusta. Basta parlargli.",
  ["Fammi il preventivo per il bagno di Rossi: demolizione, impianto e sanitari", "Preparami il messaggio per il signor Bianchi: arrivo alle 15", "Ricordami venerdì alle 8 di passare dal fornitore",
   "Leggi la foto della targhetta della caldaia e dimmi il modello", "Trova il prezzo più basso per un miscelatore da doccia", "Chiamami domani alle 6:30"],
  [("Preventivi a voce", "Glielo detti dal furgone e Jack lo prepara in PDF o Word, pronto da mandare. Con il tuo PC collegato usa anche i tuoi modelli."),
   ("Legge le foto", "Targhette, contatori, schemi elettrici, scontrini: fai una foto e Jack la legge per te."),
   ("Messaggi ai clienti", "<span>Dal telefono ti prepara il messaggio, pronto da copiare. Su WhatsApp lo manda lui, da Plus in su, col tuo PC acceso e dopo il tuo OK.</span>"
     + se("posta", " <span>Con la posta collegata manda anche le email.</span>")),
   ("Promemoria che ti chiamano", "«Chiamami alle 6:30»: all'ora giusta ti arriva la chiamata di Jack, e ti dice a voce cosa c'è da fare."),
   ("Tra un cantiere e l'altro", "Gli parli e ti risponde a voce. Se gli chiedi «portami in via Garibaldi» ti dà il link per il navigatore."),
   ("Cerca per te", "Prezzi, schede tecniche, normative: Jack cerca sul web e ti dà la risposta con le fonti.")],
  ("Per la tua ditta, tutto in un posto.", "Con Jack Team preventivi e fatture escono dai tuoi listini, e i tuoi ragazzi scrivono a Jack dal cantiere.",
   ["Fattura elettronica", "Preventivi accettati online", "Rapportini con firma", "Cantieri", "SAL e computo", "Magazzino", "Listino", "Agenda", "Solleciti"]),
  [("Funziona anche senza computer?", "<span>Sì: preventivi, PDF, promemoria e messaggi da copiare li fa dal telefono. Il computer acceso serve per WhatsApp, per i tuoi file e per i tuoi programmi, da Plus in su.</span> <a href=\"/scopri/aiuto#serve\">Cosa serve, in breve</a>"),
   ("Mi fa anche la fattura elettronica?", "Con Jack Team sì: prepara il file XML pronto da caricare nel tuo programma o da girare al commercialista. Controlla sempre prima di mandare.")], scena=SCENA_ART,
  titoli=("Glielo dici dal furgone, come a un collega.", "Le carte della sera le fa Jack."))

pro_ = per("Per professionisti", "Meno carte.", "Più tempo per i clienti.",
  "Avvocati, commercialisti, geometri, consulenti: Jack legge i documenti lunghi, prepara le bozze, tiene d'occhio le scadenze. Tu controlli e decidi.",
  ["Riassumi questo contratto e dimmi le clausole a rischio", "Confronta queste due versioni e dimmi cosa è cambiato", "Prepara la lettera di sollecito per il cliente Verdi",
   "Ogni lunedì alle 8 ricordami le scadenze della settimana", "Avvisami se cambia qualcosa nel regime forfettario", "Fammi un Excel con le ore lavorate per cliente"],
  [("Documenti lunghi, in un colpo", "PDF di decine di pagine, contratti, perizie: Jack li legge tutti e ti dice cosa conta. Con Pro e Max ancora più lunghi."),
   se("profondo", scheda("Ragionamento profondo", "Per le domande difficili Jack pensa a fondo prima di rispondere, col modello più potente. Da Plus in su.")),
   no("profondo", scheda("Due versioni a confronto", "Due contratti, due preventivi, due perizie: Jack ti dice cosa è cambiato, punto per punto.")),
   se("posta", scheda("Posta e calendario", "Collega la posta e il calendario: Jack cerca, riassume e prepara le risposte. Manda solo dopo il tuo OK.")),
   no("posta", scheda("Scadenze in vista", "Udienze, termini, rinnovi: gliele dici una volta, e Jack te le ricorda in tempo. Le più importanti te le dice a voce, con una chiamata.")),
   ("Riunioni senza appunti", "Registra col telefono e manda l'audio a Jack: ti dà riassunto, decisioni e cose da fare. Fino a 10 minuti con Gratis, 1 ora da Plus in su."),
   ("Lavori a orario", "«Ogni mattina alle 8 preparami…»: lo trovi pronto, senza chiederlo ogni volta."),
   ("Sul tuo PC", "Con Jack Code, da Plus in su, lavora nei tuoi file: rinomina, ordina, compila, confronta. Solo nella cartella che scegli tu.")],
  ("Per lo studio, tutto in un posto.", "Con Jack Team fatture con le casse previdenziali, clienti, scadenze e una chat per tutto lo studio.",
   ["Inarcassa", "Cassa forense", "Cassa geometri", "Ritenuta d'acconto", "Regime forfettario", "Clienti", "Scadenze", "Agenda", "Resoconto del mese"]),
  [("I dati dei miei clienti sono al sicuro?", "<span>I documenti e le foto che alleghi, quello che Jack legge dalle app collegate e i dati del Team vanno solo a servizi che non li usano per addestrare.</span> <span>Per i messaggi normali e per gli audio, alcuni servizi possono usare le richieste per migliorare i loro modelli: togli nomi e dati riservati.</span> <a href=\"/scopri/sicurezza\">Sicurezza e privacy</a>"),
   ("Jack sostituisce il mio lavoro?", "No. Prepara bozze e conti, ma può sbagliare: controlla sempre, e le scelte restano tue.")], scena=SCENA_PRO,
  titoli=("Chiedi come a un assistente di studio.", "Jack prepara. Tu controlli e firmi."))

stu = per("Per studenti", "Ti spiega finché non capisci.", "Poi ti interroga.",
  "Appunti dalla lezione, schede per ripassare, interrogazioni prima dell'esame. Jack ti aiuta a capire, non a copiare.",
  ["Fammi le schede di questi appunti e poi interrogami", "Spiegami gli integrali come se avessi 12 anni", "Fammi il riassunto di questa lezione registrata",
   "Fammi 10 domande sulla Rivoluzione francese", "Correggi il mio tema e spiegami gli errori", "Traduci questo articolo e fammene un riassunto"],
  [("Appunti dalla lezione", "Registra la lezione col telefono e manda l'audio, o fai una foto alla lavagna: Jack ti dà appunti in ordine e un riassunto. Audio fino a 10 minuti con Gratis, 1 ora da Plus in su."),
   ("Schede e interrogazioni", "«Fammi le schede di questi appunti», poi «interrogami»: ti fa le domande, ti dice dove sbagli, e alla fine ripassi solo gli errori."),
   ("Spiega come vuoi tu", "Più semplice, con un esempio, passo per passo: chiedi finché non è chiaro."),
   ("Lingue", "Jack parla 50 lingue: traduce, corregge, e ti fa fare conversazione a voce."),
   ("Presentazioni", "«Fammi un PowerPoint su…»: te lo prepara e lo scarichi."),
   ("Gratis per iniziare", o_se("gradini", "Circa 75 messaggi semplici a settimana, senza pagare e senza carta.", "Fino a 50 messaggi al giorno, senza pagare e senza carta."))],
  None,
  [("Da che età si può usare?", "Da 14 anni. Per comprare un piano servono 18 anni, oppure il permesso di un genitore."),
   ("Jack fa i compiti al posto mio?", "Può, ma non ti conviene: all'esame ci sei tu. Usalo per capire, ripassare e farti interrogare.")], scena=SCENA_STU,
  titoli=("Chiedi come a un amico che ha già dato l'esame.", "Tu studi. Jack prepara il materiale."))

att = per("Per negozi e ristoranti", "Il locale gira.", "Tu respiri.",
  "Pizzerie, bar, ristoranti, negozi: post per i social con le foto, risposte alle recensioni, turni, menu tradotti. Mentre tu stai coi clienti.",
  ["Scrivi il post per la pizza del giorno e fammi la foto", "Rispondi gentilmente a questa recensione", "Fai i turni della settimana per 5 persone",
   "Traduci il menu in inglese e tedesco", "Fammi il sito della pizzeria col menu", "Ricordami lunedì di ordinare la farina"],
  [("Social senza fatica", "Testi per i post, e le foto per accompagnarli.<!--TOP--><span> Da Plus in su, le foto top col modello migliore.</span><!--/TOP-->"),
   ("Recensioni e clienti", "Jack prepara risposte gentili alle recensioni e ai messaggi, tu le controlli e le mandi."),
   ("Il sito del locale", "«Fammi il sito col menu e gli orari»: scegli fra tre bozze, Jack la finisce e ti dà il link. Le prenotazioni ti arrivano sul telefono, e lo cambi quando vuoi, a parole."),
   ("Turisti? Nessun problema", "Il menu nelle lingue che ti servono. E se un cliente non parla italiano chiedi la frase a Jack: te la dice a voce nella sua lingua."),
   ("Conti e ordini", "Un Excel delle spese del mese, la lista degli ordini, il confronto tra fornitori."),
   ("Ti avvisa lui", "Promemoria e chiamate all'ora giusta: ordini, scadenze, pagamenti.")],
  ("Per tutto lo staff.", "Con Jack Team turni, prenotazioni, menu e HACCP stanno in un posto, e ognuno scrive a Jack dal suo telefono.",
   ["Turni", "Prenotazioni", "Menu", "HACCP", "Magazzino", "Fornitori", "Scadenze", "Fatture", "Resoconto del mese"]),
  [("Le foto per i social sono vere foto del mio locale?", "No: sono immagini create dall'IA, belle per i post. Per mostrare il tuo locale usa le tue foto: Jack le può anche ritoccare.")], scena=SCENA_ATT,
  titoli=("Glielo chiedi tra un cliente e l'altro.", "Post, turni e menu: ci pensa Jack."))

# Il video vero: compare sulla pagina iniziale, sotto le scene ricostruite, solo quando c'e' il file
# static/sito-img/jack-dal-vero.mp4 (con la copertina jack-dal-vero.webp). Poi si rigenera il sito.
if _os.path.exists('static/sito-img/jack-dal-vero.mp4'):
    _copertina = ' poster="/static/sito-img/jack-dal-vero.webp"' if _os.path.exists('static/sito-img/jack-dal-vero.webp') else ''
    _video = sezione("Dal vero", "Niente scene ricostruite.", "Jack, al lavoro davvero.", "Registrato così com'è: una richiesta dal telefono, e il computer che la fa.",
      f'<div class="video-vero"><video src="/static/sito-img/jack-dal-vero.mp4" controls playsinline preload="none"{_copertina}></video></div>', id_="dal-vero")
    _i = home.find('<!-- ══ B.')  # subito prima di «Finisci tu la frase» (giornata.html)
    home = home[:_i] + _video + home[_i:] if _i >= 0 else home + _video

NUOVE = {
  'sito-sicurezza.html': pagina("Sicurezza e privacy · Jack", "Come Jack protegge il tuo computer, il tuo account e i tuoi dati. E cosa non fa mai senza di te.", "sicurezza", sic,
                                percorso="/scopri/sicurezza", titolo_web="Sicurezza e privacy · Jack, assistente AI"),
  'sito-aiuto.html': pagina("Aiuto · Jack", "Le risposte veloci su Jack: iniziare, collegare il PC, promemoria, piani, privacy e Jack Team.", "aiuto", aiu,
                            percorso="/scopri/aiuto", titolo_web="Aiuto: come si usa Jack, assistente AI"),
  'sito-novita.html': pagina("Novità · Jack", "Tutte le cose nuove di Jack, dalla più recente.", "novita", nov,
                             percorso="/scopri/novita", titolo_web="Novità di Jack, assistente AI"),
  'sito-artigiani.html': pagina("Jack per artigiani", "Preventivi dal furgone, clienti e scadenze in ordine, fatture elettroniche col Team. Jack per idraulici, elettricisti e artigiani.", "per", art,
                                percorso="/scopri/artigiani", titolo_web="Assistente AI per artigiani: preventivi, clienti e scadenze · Jack",
                                segnaposto="Es. «Fammi il preventivo per il bagno di Rossi»"),
  'sito-professionisti.html': pagina("Jack per professionisti", "Documenti lunghi, bozze e scadenze. Jack per avvocati, commercialisti, geometri e consulenti.", "per", pro_,
                                     percorso="/scopri/professionisti", titolo_web="Assistente AI per professionisti: documenti, bozze e scadenze · Jack",
                                     segnaposto="Es. «Riassumi questo contratto»"),
  'sito-studenti.html': pagina("Jack per studenti", "Appunti dalla lezione, schede, interrogazioni e lingue. Jack ti spiega finché non capisci.", "per", stu,
                               percorso="/scopri/studenti", titolo_web="Assistente AI per studenti: appunti, schede e interrogazioni · Jack",
                               segnaposto="Es. «Interrogami sulla crisi del 1929»"),
  'sito-attivita.html': pagina("Jack per negozi e ristoranti", "Post e foto per i social, recensioni, turni, menu tradotti e il sito del locale. Jack per negozi e ristoranti.", "per", att,
                               percorso="/scopri/attivita", titolo_web="Assistente AI per negozi e ristoranti: social, menu e turni · Jack",
                               segnaposto="Es. «Traduci il menu in inglese e tedesco»"),
}
