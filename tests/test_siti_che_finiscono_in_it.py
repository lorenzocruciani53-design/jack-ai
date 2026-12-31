"""«Guidami a vedere che film danno stasera su ucicinemas.it» → l'elenco dei film e «In quale città?» → «Milano» → e tornava l'elenco di prima, con la stessa domanda in fondo (AI vera, 30/12/2026).

Tre cause: «.it» letto come l'inglese «it», cioe' una cosa detta prima; i suggerimenti scritti storti, che nascondevano la domanda; e nessuno che si accorgesse di una risposta gia' data.
Le prove di prima usavano siti che finiscono in «.test», e non se ne accorgevano. Cinema, film e siti sono inventati, e non si va mai su internet."""
import contextlib
import datetime
import io
import pathlib

from richiesta_intera import esci   # prima di app: prepara le cartelle finte

from app import (azioni_pc, cerca_bene, cerco_ancora, chi_viene, da_cercare, dopo_la_domanda, elenco_visto, fatto_lingue, fine_sito, formato, gia_concluso, lavoro_pc, mai_cercato, mai_cominciato, manuale,
                 pagina_del_dato, quale_fatto, ridetta, solo_la_cosa, tappe, tempo, testo_interno, voce, vuole_fare)

# La catena di cinema finta, con le sue sedi e i suoi orari, e' quella di test_nella_sua_citta.py: se ne prende solo la prima parte, senza rifarne le prove.
_LA_CATENA = pathlib.Path(__file__).with_name("test_nella_sua_citta.py").read_text(encoding="utf-8").split("# ---- 1. ")[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(_LA_CATENA, "la_catena", "exec"))   # Catena, apri, ai, jack, ver, FATTI, aperte
FINI = "it com org net eu info tv de fr es me".split()

# ---- 1. il nome del sito resta, la sua fine no
for scritto, resta in (("su verdolini.it/orari quanto costa?", "su verdolini quanto costa?"), ("https://www.verdolini.com/a/b?x=1 aprilo", "https://www.verdolini aprilo"), ("vai su verdolini.it.", "vai su verdolini."),
                       ("scrivi a luca@verdolini.it", "scrivi a luca@verdolini"), ("verdolini.it?", "verdolini?"), ("su verdolini.it/orari?", "su verdolini?"), ("verdolini.it: costa", "verdolini: costa"), ("ciao.domani vengo", None), ("il file orari.it.pdf", None), ("3.5 kg di pane.", None), ("", None)):
    ver(fine_sito.senza(scritto) == (scritto if resta is None else resta), f"«{scritto}» → «{resta if resta is not None else 'resta'}»", fine_sito.senza(scritto))
ver(fine_sito.senza(None) == "" and fine_sito.senza(12) == "12", "anche con quello che non e' una frase")

# ---- 2. chi decide dalle parole decide uguale, qualunque sia la fine del sito
FILM, ABBONAMENTO = "guidami a vedere che film danno stasera su {s}", "quanto costa l'abbonamento annuale su {s}?"
for cosa, frase, decide, deve in (
        ("la richiesta di prima si capisce", FILM, lambda t: da_cercare._si_capisce(da_cercare._piatto(t)) if hasattr(da_cercare, "_piatto") else da_cercare._si_capisce(t.lower()), True),
        ("si regge da sola", FILM, lambda t: solo_la_cosa._si_regge(t), True),
        ("e' scritta in italiano", "apri {s}", fatto_lingue.lingua, "it"),
        ("e' scritta in italiano (tappe)", FILM, tappe._italiano, True),
        ("e' scritta in italiano (fatti)", ABBONAMENTO, quale_fatto._in_italiano, True),
        ("la voce e' italiana", "vai su {s} e dimmi gli orari del negozio di Lecce", voce.lingua_del_testo, "it"),
        ("chi cerca scrive in italiano", "cerca su {s} un frigorifero sotto i 400 euro", voce._di_chi_cerca, ""),
        ("un film non si compra in un negozio", FILM, cerca_bene.si_compra, False),
        ("una tabella la vuole in chat", "entra in {s}, trova le offerte e fammi una tabella", vuole_fare.cambiare, ""),
        ("non c'e' niente da cambiare", "entra in {s}, trova le offerte e fammi una tabella", mai_cominciato.vuole, ""),
        ("la pagina l'ha chiesta aperta", "apri {s}", lavoro_pc.la_vuole_vedere, True),
        ("non dice chi viene", FILM, chi_viene.ne_parla, False),
        ("un film al cinema non e' un programma in tv", "su {s} che film danno stasera a Lecce?", lambda x: getattr(da_cercare._tipo(x, x.lower()), "nome", "") == "in tv", False),
        ("e' una domanda, non un comando", "cerca su {s} un frigorifero sotto i 400 euro", manuale.e_un_comando, False)):
    male = {f: v for f in FINI if (v := decide(frase.replace("{s}", f"verdolinicinemas.{f}"))) != deve}
    ver(not male, f"{cosa}, con qualunque fine del sito: «{frase}»", male)
ver(fatto_lingue.lingua("open verdolini.it and tell me the price") == "en" and voce.lingua_del_testo("how much is a ticket on verdolini.it for two people") == "en", "chi scrive in inglese resta inglese, anche con un sito italiano")
ver(cerca_bene.si_compra("una tv da 50 pollici") and cerca_bene.si_compra("televisore samsung"), "una tv vera si compra ancora")
ver(vuole_fare.cambiare("pubblica l'annuncio su verdolini.it") != "", "«pubblica l'annuncio su verdolini.it» cambia ancora qualcosa")

# ---- 3. le due richieste: «Milano» si porta dietro quella di prima, comunque l'AI abbia scritto i suoi riquadri
ELENCO = "Sul sito di Verdolini Cinemas sono elencati questi film, ma senza città non posso mostrarti gli orari delle sale di stasera:\n\n- Il faro spento\n- Salsedine!\n- Mare calmo\n\n"
SCELTA = "```scelta\nIn quale città vuoi cercare gli orari?\n- Milano\n- Roma\n- Un'altra città\n```"
STORTI, DRITTI = "\n\n```\nsuggerimenti\n- Cerca solo i film in inglese\n- Cerca gli orari a Milano\n```", "\n\n```suggerimenti\n- Cerca solo i film in inglese\n- Cerca gli orari a Milano\n```"
VUOLE = "guidami a vedere che film danno stasera su verdolinicinemas.it"
for nome, risposta in (("solo la domanda", ELENCO + "In quale città vuoi vederli?"), ("coi pulsanti", ELENCO + SCELTA), ("coi pulsanti e i suggerimenti", ELENCO + SCELTA + DRITTI),
                       ("coi suggerimenti scritti storti", ELENCO + SCELTA + STORTI), ("coi pulsanti scritti storti", ELENCO + SCELTA.replace("```scelta", "```\nscelta") + STORTI), ("coi suggerimenti a meta'", ELENCO + SCELTA + STORTI[:-3])):
    stato = {"user_message": "Milano", "detti_prima": [("user", VUOLE), ("assistant", risposta)], "messages": []}
    ver(mai_cercato._richieste(stato)[1] == VUOLE, f"«Milano» risponde alla domanda di prima, {nome}", mai_cercato._richieste(stato))
    ver(dopo_la_domanda.coi_pulsanti(risposta).endswith("?"), f"e Jack aveva chiuso con una domanda, {nome}", dopo_la_domanda.coi_pulsanti(risposta)[-120:])
ver(not gia_concluso._ultima_domanda(ELENCO + DRITTI), "le cose da chiedere dopo non sono una domanda di Jack", gia_concluso._ultima_domanda(ELENCO + DRITTI))


class Italiana(Catena):
    """La stessa catena, con un sito che finisce in «.it» come quello vero."""
    CASA = "https://www.verdolinicinemas.it"


for nome, risposta in (("scritta come l'AI vera", ELENCO + SCELTA + STORTI), ("scritta bene", ELENCO + SCELTA + DRITTI), ("senza pulsanti", ELENCO + "In quale città vuoi vederli?")):
    for dice in ("Milano", "a Milano"):
        r, volte = jack(Italiana(), dice, apri(), ai, prima=[{"role": "user", "content": VUOLE}, {"role": "assistant", "content": risposta}])
        ver(len([x for x in dict.fromkeys(aperte()) if x.endswith("-milano")]) == 4 and "Zara" in r["reply"], f"«{dice}», dopo la domanda {nome}: Jack legge i quattro cinema di Milano", (FATTI, r["reply"][:300]))
        ver("In quale città" not in r["reply"], f"e la citta' non la richiede ({nome})", r["reply"][-200:])

# ---- 4. l'AI insiste con la risposta di prima: non parte, e si va avanti con quello che lui ha detto
def stato_di(dice, chiesto, risposta):
    return {"user_message": dice, "detti_prima": [("user", chiesto), ("assistant", risposta)], "messages": [], "nomi_attivi": set()}


TUTTA, LETTERA = ELENCO + SCELTA + STORTI, "Oggetto: ritardo\n\nCiao Fulvio, arrivo alle dieci.\n\nVuoi che la mandi?"
for nome, dice, chiesto, prima_era, adesso_e, torna in (
        ("la stessa risposta, con una virgola diversa", "Milano", VUOLE, TUTTA, TUTTA.replace(", ma senza", ". Senza"), True),
        ("la citta' richiesta con altre parole", "Milano", VUOLE, "In quale città vuoi vederli?", "Dimmi in quale città cerchi il cinema e ti do gli orari.", True),
        ("la stessa domanda secca", "due", "prenotami un tavolo al Verdolini", "Per quante persone?", "Per quante persone?", True),
        ("un'altra domanda, sul cinema di Milano", "Milano", VUOLE, "In quale città vuoi vederli?", "Quale cinema di Milano preferisci?", False),
        ("ha chiesto lui di ripetere", "ripetimi l'elenco", VUOLE, TUTTA, TUTTA, False),
        ("ha chiesto una modifica", "metti Ines al posto di Fulvio", "scrivi una mail", LETTERA, LETTERA.replace("Fulvio", "Ines"), False),
        ("la lettera col nome che ha appena detto", "Ines", "scrivi una lettera", "Gentile Comune. Firma: [nome]. Come ti chiami?", "Gentile Comune. Firma: Ines. Come ti chiami?", False),
        ("un permesso si puo' richiedere", "sì", "elimina i doppioni", "Ho trovato 4 doppioni. Vuoi che li elimini?", "Ho trovato 4 doppioni. Vuoi che li elimini?", False),
        ("ha detto di no", "no", VUOLE, TUTTA, TUTTA, False),
        ("una domanda nuova", "che tempo fa domani?", VUOLE, TUTTA, "Domani piove.", False),
        ("due barzellette", "sì", "dimmi una barzelletta", "Un pesce entra in un bar e chiede da bere. Ne vuoi un'altra?", "Due gatti parlano sul tetto della luna piena. Ne vuoi un'altra?", False),
        ("la domanda di cortesia non e' un via libera", "sì", "prendi una chiave nuova e mettila sul server", "Fatto: la chiave è sul server. C'è qualcos'altro che ti serve?", "La chiave è già sul server. C'è qualcos'altro che ti serve?", False),
        ("la risposta vera", "Milano", VUOLE, TUTTA, "A Milano danno Il faro spento alle 21:30.", False)):
    nota = ridetta.manca(stato_di(dice, chiesto, prima_era), adesso_e)
    ver(bool(nota) is torna, f"{nome}: {'torna indietro' if torna else 'va bene cosi'}", nota)
    if torna:
        ver(f"«{dice}»" in nota and nota.startswith(testo_interno.CONTROLLO), "e alla nota c'e' quello che ha detto lui", nota)
due_volte = stato_di("Milano", VUOLE, TUTTA)
ver(ridetta.manca(due_volte, TUTTA) and not ridetta.manca(due_volte, TUTTA), "una volta sola: poi non insiste")
ver(not ridetta.manca({"user_message": "Milano"}, TUTTA) and not ridetta.manca(stato_di("Milano", VUOLE, TUTTA), None), "senza una risposta di prima non c'e' niente da confrontare")


class Muta(Italiana):
    """Un sito senza l'elenco delle citta': qui l'app da sola non puo' andare avanti, e tocca all'AI."""
    SEDI, SI_VEDONO = [], 5


visto = []


def insiste(messages, tools):
    """Un'AI che riscrive la risposta di prima finche' qualcuno non glielo dice."""
    visto.append(str(messages[-1].get("content") or ""))
    return "A Milano danno Il faro spento alle 21:30." if any("Questa domanda gliel'hai gia' fatta" in str(m.get("content") or "") for m in messages) else TUTTA


r, volte = jack(Muta(), "Milano", insiste, prima=[{"role": "user", "content": VUOLE}, {"role": "assistant", "content": TUTTA}])
ver("In quale città vuoi cercare" not in r["reply"], "l'elenco di prima, con la domanda in fondo, all'utente non torna", (r["reply"][:300], [v[:120] for v in visto]))

# ---- 5. i riquadri scritti storti tornano dritti prima di essere salvati
for nome, storto, dritto in (("il nome a capo", "Ciao.\n\n```\nsuggerimenti\n- Uno\n- Due\n```", "Ciao.\n\n```suggerimenti\n- Uno\n- Due\n```"),
                             ("dopo una scelta", "```scelta\nQuale?\n- Uno\n```\n```\nsuggerimenti\n- Tre\n```", "```scelta\nQuale?\n- Uno\n```\n```suggerimenti\n- Tre\n```"),
                             ("la chiusura di un programma", "```python\nprint(1)\n```\nsuggerimenti\n- Uno", None), ("un riquadro qualsiasi", "```\nciao\n- uno\n```", None), ("codice che si chiama scelta", "```\nscelta = 3\n- uno\n```", None), ("niente riquadri", "Ciao.", None)):
    ver(formato.nomi_accanto(storto) == (storto if dritto is None else dritto), f"{nome}: {'resta' if dritto is None else 'torna dritto'}", formato.nomi_accanto(storto))
ver(formato.nomi_accanto(None) is None, "anche senza testo")

# ---- 6. «sabato **3 gennaio 2027»: il giorno sbagliato si corregge anche se il grassetto comincia dalla data
ORA = datetime.datetime(2026, 12, 30, 20, 5)
for scritto, giusto in (("La danno sabato **3 gennaio 2027 alle 17:00**.", "La danno domenica **3 gennaio 2027 alle 17:00**."), ("**sabato** 3 gennaio 2027", "**domenica** 3 gennaio 2027"), ("Sabato, **3 gennaio**", "Domenica, **3 gennaio**"),
                        ("domenica **3 gennaio 2027**", None), ("sabato 2 gennaio 2027", None), ("sabato: 3 gennaio e altri", None)):
    ver(tempo.giorni_giusti(scritto, "su che canale danno la partita?", ORA) == (giusto or scritto), f"«{scritto}» → «{giusto or 'resta'}»", tempo.giorni_giusti(scritto, "su che canale danno la partita?", ORA))

# ---- 7. «https://www.verdolini.it › piscina-3»: la strada scritta dai motori di ricerca si apre
for scritto, apre in (("https://www.verdolini.it › piscina-3", "https://www.verdolini.it/piscina-3"), ("verdolini.it › bambini › corsi", "verdolini.it/bambini/corsi"), ("https://www.verdolini.it › ... › corsi", "https://www.verdolini.it"),
                      ("https://www.verdolini.it › Corsi di nuoto", "https://www.verdolini.it"), ("corsi di nuoto › Lecce", None), ("Impostazioni › Piano", None), ("verdolini.it", None)):
    ver(elenco_visto.indirizzo(scritto, "cerca") == (apre or scritto), f"«{scritto}» → «{apre or 'resta'}»", elenco_visto.indirizzo(scritto, "cerca"))
ver(elenco_visto.senza_frecce(None) is None, "anche senza un indirizzo")

# ---- 8. quello che l'AI risponde al controllo non arriva all'utente
NOTA = [{"role": "user", "content": "quanto si paga di pedaggio?"}, {"role": "assistant", "content": "In che giorno?"}, {"role": "user", "content": testo_interno.CONTROLLO + ", non dell'utente) Rispondi adesso."}]
PAGA = "Da Bologna a Milano paghi **16,80 €**."
ver(testo_interno._non_a_chi_controlla(NOTA, PAGA + "\n\nHai detto che quelle informazioni le hai già date, quindi non aggiungo altro.") == PAGA, "«quelle informazioni le hai già date» era per il controllo",
    testo_interno._non_a_chi_controlla(NOTA, PAGA + "\n\nHai detto che quelle informazioni le hai già date, quindi non aggiungo altro."))
MODULO = "Le informazioni sul permesso le hai già date al Comune, quindi non serve rifare la domanda. Porta solo il documento."
ver(testo_interno._non_a_chi_controlla(NOTA, MODULO) == MODULO and testo_interno._non_a_chi_controlla([], PAGA) == PAGA, "una frase vera sulle sue informazioni resta")
ver(azioni_pc.chiede_permesso("Vuoi che li elimini?"), "il permesso si riconosce ancora")

# ---- 9. «trovami tre idraulici col numero di telefono»: la partita IVA scritta in fondo al sito non e' un telefono
TELEFONO = [d for d in cerco_ancora._DATI if d.parola == "telefono"]
for riga, si in (("ProntoVerdolini - P.IVA IT02345678901 | Copyright © 2025", False), ("Codice fiscale: 02345678901", False), ("C.F. e P.IVA 01234567890", False),
                 ("© Stazioni Verdolini Spa - Cap. Soc. versato Euro 4.000.000,00 - Cod. Fisc. e P. Iva 12345678901 | R.E.A. 1234567", False), ("Tel. 051 555 0142 - P.IVA 02345678901", True), ("Chiama il 051 5550142", True)):
    ver(bool(pagina_del_dato.col_dato([riga], TELEFONO)) is si, f"«{riga}»: {'e un telefono' if si else 'non e un telefono'}", pagina_del_dato.col_dato([riga], TELEFONO))
ver(pagina_del_dato.col_dato(["Villa a 1.250.000 €", "Tel. 051 5550142"], [d for d in cerco_ancora._DATI if d.parola == "prezzo"]) == ["Villa a 1.250.000 €"], "un prezzo grande resta un prezzo")
esci()
