"""Gli sbagli visti provando Jack con un'AI vera su PC veri (24/12/2026), uno per uno, senza AI e senza computer.

L'AI era piccola e gratuita, e ne faceva di tutti i colori: qui si guarda che il codice la rimetta in strada, o almeno che all'utente non arrivi una bugia."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in riga and not riga.lstrip().startswith("#"):
            os.environ[riga.split("=", 1)[0].strip()] = ""
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY", "DATI_LOCALI"):
    os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
from app import ai_router as R, azioni_pc, estranei, formato, lavoro_pc, passo_dopo, pc_browser, pc_pagina, pc_veloce, programmi, quote_ai, ragionamento, verita, webpage

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else repr(extra)[:600])
    ok &= bool(c)


# ---- «notepad» scritto come comando: 15 secondi persi, e il programma ucciso
for comando, atteso in {"notepad": ("blocco note", ""), "start mspaint": ("paint", ""), 'start "" calc.exe': ("calcolatrice", ""), "C:\\Windows\\System32\\notepad.exe": ("blocco note", ""),
                        "notepad C:\\conti.txt": ("blocco note", "C:\\conti.txt"), '"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" https://a.it': ("Google Chrome", "https://a.it"),
                        "ms-settings:": ("impostazioni", ""), "dir": ("", ""), "python main.py": ("", ""), "excel.py": ("", ""), "taskkill /im notepad.exe": ("", ""), "notepad & dir": ("", ""),
                        "chrome --headless --print-to-pdf x": ("", ""), "firefox --version": ("", ""), "tasklist | findstr notepad": ("", ""), "": ("", "")}.items():
    ver(programmi.da_comando(comando) == atteso, f"il comando «{comando}» apre {atteso[0] or 'niente: e un comando vero'}", programmi.da_comando(comando))

# ---- «Le ho aggiunte al carrello», col carrello vuoto
for f in ("Le ho aggiunte al carrello con successo.", "Ho messo le scarpe nel carrello.", "Le scarpe sono nel carrello ma l'ordine non è stato finalizzato.", "Scarpe aggiunte al carrello.",
          "3. **Aggiunta al carrello**: ho aperto la pagina e cliccato il pulsante", "Fatto! Ho messo le scarpe nel carrello, il totale è 44,90 €."):
    ver(azioni_pc.dice_nel_carrello(f), f"dice che e' nel carrello: {f}")
for f in ("Non le ho aggiunte al carrello.", "Se vuoi le metto nel carrello.", "Posso aggiungerle al carrello?", "Il carrello è vuoto.", "Le ho messe nel carrello?", "Nessuna scarpa aggiunta al carrello.",
          "Ho cliccato «Aggiungi al carrello», ma il sito non ha preso il clic.", "Le scarpe non sono nel carrello."):
    ver(not azioni_pc.dice_nel_carrello(f), f"non lo dice: {f}", azioni_pc.dice_nel_carrello(f))
for t, pieno in {"7. link: Carrello\n8. link: Aiuto": False, "7. link: Carrello (1)": True, "Carrello (0)": False, "Aggiunto al carrello: Passo Leggero, taglia 43.": True, "43 articoli trovati": False,
                 "Il tuo carrello\nIl carrello è vuoto\n4. pulsante: Vai al pagamento": False, "pulsante: Aggiungi al carrello": False, "Added to your cart": True, "In den Warenkorb": False,
                 "Il tuo carrello\nPasso Leggero, taglia 43\nSubtotale 44,90 €": True, "Your cart is empty": False}.items():
    ver(azioni_pc.carrello_pieno([t]) == pieno, f"nel carrello {'c e qualcosa' if pieno else 'non si vede niente'}: {t[:40]!r}")
ver(not azioni_pc.carrello_pieno(["Carrello (1)", "Il carrello è vuoto"]) and azioni_pc.carrello_pieno(["Il carrello è vuoto", "Aggiunto al carrello"]), "conta l'ultima cosa vista")


def stato(chiesto, letti=(), passi=(), **altro):
    """Una richiesta su un PC: gli strumenti usati (nome, argomenti, esito) e quello che hanno fatto leggere."""
    q = ragionamento.Quaderno(chiesto)
    messaggi = [{"role": "user", "content": chiesto}]
    for n, (nome, argomenti, esito) in enumerate(passi):
        q.registra(nome, argomenti, esito)
        messaggi += [{"role": "assistant", "content": None, "tool_calls": [{"id": f"c{n}", "function": {"name": nome, "arguments": json.dumps(argomenti)}}]}, {"role": "tool", "tool_call_id": f"c{n}", "content": esito}]
    return {"username": "anna.prova", "conv_id": "c1", "chiesto": chiesto, "user_message": chiesto, "messages": messaggi, "quaderno": q, "media": [], "luogo_pc": {"pc": "a", "tipo": "sessione"},
            "pc_utente": [{"id": "a", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows 11"}], "modo": "auto", "prefs": {"siti_consentiti": []}, "nomi_attivi": {"pc_apri", "pc_browser_apri"},
            "chieste": verita.cose_chieste(chiesto), "chieste_pc": azioni_pc.chiede(chiesto), "fatte_prima": (), "usate_prima": (), **altro}


SCARPE = "Su scarpe-verdolini.test trova le scarpe da corsa più economiche numero 43 e mettile nel carrello."
CLIC = ("pc_browser_clicca", {"numero": 57, "nome": "Aggiungi al carrello"})
DETTO = "Ho trovato «Passo Leggero» a 44,90 €. Le ho aggiunte al carrello.\n\nDimmi se vuoi un'altra taglia."
vuoto, pieno = stato(SCARPE, passi=[(*CLIC, "Browser di Jack, mano 1: «Passo Leggero»\n1. link: Carrello\n2. link: Aiuto")]), stato(SCARPE, passi=[(*CLIC, "Cliccato.\nCompare: Aggiunto al carrello: Passo Leggero, taglia 43")])
ver("aggiunte al carrello" not in verita._togli_azioni_finte(vuoto, DETTO) and "44,90" in verita._togli_azioni_finte(vuoto, DETTO), "il sito non l'ha fatto vedere: la frase se ne va, il resto resta", verita._togli_azioni_finte(vuoto, DETTO))
ver(verita._togli_azioni_finte(pieno, DETTO) == DETTO, "il sito l'ha fatto vedere: resta", verita._togli_azioni_finte(pieno, DETTO))
ver(verita._azione_inventata(stato(SCARPE, passi=[(*CLIC, "1. link: Carrello")]), DETTO), "e prima l'AI viene rimandata a farlo davvero")

# ---- i pulsanti scritti come codice
SCELTA = '{\n  "scelta": "Cerco un altro ristorante?",\n  "- Sì, cercane un altro",\n  "- No, va bene così"\n}'
ver(formato.scelta_dal_codice(f"Ecco.\n\n```json\n{SCELTA}\n```\n\nFine.") == "Ecco.\n\n```scelta\nCerco un altro ristorante?\n- Sì, cercane un altro\n- No, va bene così\n```\n\nFine.", "i pulsanti scritti come codice tornano pulsanti")
# «la domanda: lo mando per mail?»: il segnaposto delle istruzioni, lasciato li' davanti (2/1/2027)
for era, resta in (("la domanda: lo mando ai Ferretti per mail o via WhatsApp?", "Lo mando ai Ferretti per mail o via WhatsApp?"), ("**La domanda:** quale intendi?", "Quale intendi?"), ("cosa facciamo adesso?", "Cosa facciamo adesso?"), ("è questa?", "È questa?"),
                   ("iPhone o Android?", "iPhone o Android?"), ("La domanda del test la cambio?", "La domanda del test la cambio?"), ("Nella verifica, la domanda: «Chi?» la tolgo?", "Nella verifica, la domanda: «Chi?» la tolgo?")):
    ver((x := formato.scelta_dal_codice(f"Ecco.\n\n```scelta\n{era}\n- Sì\n- No, va bene così\n```")) == f"Ecco.\n\n```scelta\n{resta}\n- Sì\n- No, va bene così\n```", f"la domanda coi pulsanti: «{era[:45]}»", x)
ver(formato.scelta_dal_codice("Se vuoi:\n- ```scelta: Proviamo la versione italiana? - Sì, apriamola - No, va bene così```\n- cercare altrove") ==
    "Se vuoi:\n```scelta\nProviamo la versione italiana?\n- Sì, apriamola\n- No, va bene così\n```\n- cercare altrove", "i pulsanti scritti tutti su una riga",
    formato.scelta_dal_codice("Se vuoi:\n- ```scelta: Proviamo la versione italiana? - Sì, apriamola - No, va bene così```\n- cercare altrove"))
ATTACCATA = "Solo consultato.\n\n```scelta: Vuoi i dettagli (scadenze)?\n- Sì, dimmeli\n- No, va bene così\n```"
ver(formato.scelta_dal_codice(ATTACCATA) == ATTACCATA.replace("scelta: ", "scelta\n"), "la domanda sulla riga dei pulsanti va a capo", formato.scelta_dal_codice(ATTACCATA))
ver(formato.scelta_dal_codice("```scelta: x\nciao\n```") == "```scelta: x\nciao\n```", "senza risposte sotto non si tocca")
ver(formato.scelta_dal_codice("Scrivi ```scelta: x``` nel file") == "Scrivi ```scelta: x``` nel file" and formato.scelta_dal_codice("```scelta\nQuale?\n- Roma\n- Bari\n```") == "```scelta\nQuale?\n- Roma\n- Bari\n```", "quelli gia' giusti restano com'erano")
ver(formato.scelta_dal_codice('```json\n{"scelta": "Quale?", "opzioni": ["Roma", "Bari"]}\n```') == "```scelta\nQuale?\n- Roma\n- Bari\n```", "anche con l'elenco delle opzioni")
for t in ('```json\n{"domanda": "Quale?", "opzioni": ["Roma", "Bari"]}\n```', '```json\n{"scelta": 1, "opzioni": ["a", "b"]}\n```', '```json\n{"scelta": "x", "altro": {"a": "b"}}\n```', '```scelta\nQuale?\n- a\n- b\n```', "", None):
    ver(formato.scelta_dal_codice(t) == t, f"un JSON vero resta com'e': {str(t)[:40]!r}", formato.scelta_dal_codice(t))

# ---- «La metto in un documento?» dopo un lavoro andato a vuoto
q = ragionamento.Quaderno("x")
q.registra("ricerca_approfondita", {"query": "x"}, "Passi presi dalle pagine")
base = {"pulsanti": True, "prefs": {}, "media": [], "quaderno": q, "messages": [], "fonti": [{"url": "https://a.it"}]}
LUNGA = "Il contratto 4+4 dura quattro anni e si rinnova da solo per altri quattro. " * 9
ver("La metto in un documento?" in passo_dopo.aggiungi(base, LUNGA), "dopo una ricerca riuscita la proposta c'e'")
ver(passo_dopo.aggiungi({**base, "sul_pc": True}, LUNGA) == LUNGA, "non se il lavoro era sul computer")
for t in ("Non sono riuscito a trovare il PDF che hai salvato. ", "Non ho trovato il contratto. ", "Nessun risultato utile. ", "Non sono stato in grado di leggere il sito. "):
    ver(passo_dopo.aggiungi(base, t + LUNGA) == t + LUNGA, f"e non dopo «{t.strip()}»")

# ---- i siti: le parole della richiesta, e dove si aprono
ver(lavoro_pc.parole("Quanto costa il tiramisù alla Trattoria Verdolini? Il sito è trattoria-verdolini.test. E di lunedì sono aperti?") == ["tiramisù", "trattoria", "verdolini", "lunedì", "aperti", "€", "eur", "orari", "aperto", "chiuso"],
    "di che cosa parla la richiesta", lavoro_pc.parole("Quanto costa il tiramisù alla Trattoria Verdolini? Il sito è trattoria-verdolini.test. E di lunedì sono aperti?"))
ver(lavoro_pc.parole(None) == [] and "43" in lavoro_pc.parole(SCARPE) and "test" not in lavoro_pc.parole(SCARPE), "i numeri si', l'indirizzo no", lavoro_pc.parole(SCARPE))
for chiesto, cosa, jack in (("Vai su trattoria-verdolini.it e prenota un tavolo per 4", "trattoria-verdolini.it", True), (SCARPE, "https://scarpe-verdolini.test", True), ("Apri il sito trattoria-verdolini.it", "trattoria-verdolini.it", False),
                            ("Apri subito.it in Chrome e cerca una bici", "https://subito.it", False), ("Apri gmail.com e cerca la mail di Conti", "https://mail.google.com", False), ("Apri il blocco note e scrivi latte", "blocco note", False),
                            ("Fammi vedere sullo schermo quanto costa su scarpe-verdolini.it", "scarpe-verdolini.it", True),   # 28/12/2026: «il browser ha usato il mio, non il suo»
                            ("mostrami il sito trattoria-verdolini.it", "trattoria-verdolini.it", True), ("guidami a mettere Wikipedia in inglese", "https://en.wikipedia.org/wiki/Main_Page", True), ("mostrami trattoria-verdolini.it su Chrome", "trattoria-verdolini.it", False),
                            ("Fammi vedere quanto costa un abbonamento a Spotify", "https://www.spotify.com/it/premium/", True), ("metti la mia playlist su Spotify", "https://open.spotify.com", False), ("vai su trattoria-verdolini.it", "trattoria-verdolini.it", False),
                            ("apri il sito della trattoria e dimmi gli orari", "trattoria-verdolini.it", True), ("apri nel mio browser trattoria-verdolini.it e guarda gli orari", "trattoria-verdolini.it", False)):
    ver(lavoro_pc.nel_browser_di_jack(chiesto, cosa) == jack, f"{'nel browser di Jack' if jack else 'davanti all utente'}: {chiesto}")
# quello che cerca in un sito, fra virgolette; non quello che c'e' da scrivere
for detto, vuole in (("Su biblioteca.it prenota «La luna e i falò» a nome Mario Verdolini, tessera 40712", "La luna e i falò"), ('Quanto costa "Falco Pro" su scarpe.it?', "Falco Pro"), ("Find “The Name of the Rose” on library.org", "The Name of the Rose"),
                     ("Su negozio.it c'è «Vento 2» nel 43?", "Vento 2"), ("Su forum.it rispondi «Grazie a tutti»", ""), ("Vai su blog.it e scrivi un commento «Bellissimo»", ""), ("Cerca una ricetta e salvala col nome «torta»", ""),
                     ("Metti le foto in una cartella «Mare»", ""), ("Apri «www.poste.it» e guarda gli orari", ""), ("Prenota un tavolo per due", ""), (None, "")):
    ver(lavoro_pc.cosa_vuole(detto) == vuole, f"vuole {vuole or 'non si sa'}: {str(detto)[:60]}", lavoro_pc.cosa_vuole(detto))
# «Sì, procedi»: la richiesta e' quella di prima, ma le parole di Jack («il sito non mostra…») non sono sue
SITO = "Vai su biblioteca-latina.test e prenota «La luna e i falò» a nome Mario Verdolini"
for detto, prima, jack in (("Sì, procedi.", SITO, True), ("ok", SITO, True), ("Sì, procedi.", SITO + ", e mostramelo", True), ("Sì, fammelo vedere sullo schermo", SITO, True), ("Sì, ma nel mio browser", SITO, False), ("Sì, procedi.", SITO + ", con Chrome", False)):
    st = {"user_message": detto, "detti_prima": [("user", prima), ("assistant", "Il sito non mostra un campo per la tessera, te lo faccio vedere nel tuo browser? Vuoi che proceda?")]}
    ver(lavoro_pc.nel_browser_di_jack(estranei.chiesto(st), "biblioteca-latina.test", estranei.chiesto_da_lui(st)) == jack, f"{'nel browser di Jack' if jack else 'davanti all utente'}: {prima[-24:]} / {detto}",
        (estranei.chiesto_da_lui(st),))
PAGINA = "Trattoria Verdolini\nMenu\nPrenota\nAntipasti\nBruschetta 4,00 €\nDolci\nTiramisù della casa 6,50 €\nOrari\nLunedì chiuso\nMartedì 12-15"


# Il riquadro delle donazioni copriva «Search Wikipedia»: sei clic su una casella che nell'elenco non c'era piu'.
def _box(davanti, *nomi, altro=()):
    return {"davanti": davanti, "elementi": [*({"t": "pulsante", "n": n, "d": 1} for n in nomi), *altro, {"t": "campo di testo", "n": "Cerca", "sotto": 1}]}


for riquadro, parole, atteso in (
        (_box("Donate now | The internet is changing", "Donate now", "minimize"), ("sabaudia", "abitanti"), "minimize"), (_box("Iscriviti alla newsletter", "Iscriviti", "×", "No, grazie"), (), "No, grazie"),
        (_box("Iscriviti alla newsletter", "Iscriviti", "×"), ("iscrivimi", "newsletter"), None), (_box("Scarica la nostra app", "Scarica", "Continua sul sito", "Chiudi"), (), "Chiudi"),
        (_box("Bitte spenden", "Jetzt spenden", "Schließen"), (), "Schließen"), (_box("Faire un don", "Donner", "Fermer"), (), "Fermer"), (_box("Benvenuto! Fai il giro", "Inizia", "Salta"), (), "Salta"),
        # quello che si cercava, o una scelta che non e' di Jack
        (_box("Preventivo Verdolini | Descrizione | Commenti", "Chiudi", "Salva"), (), None), (_box("Offerta di lavoro: cuoco", "Candidati", "Chiudi"), (), None), (_box("Foto di Mario", "Chiudi", "Successiva"), (), None),
        (_box("Caricamento 45%", "×"), (), None), (_box("Hai più di 18 anni?", "Sì", "No"), (), None), (_box("Condizioni", "Accetta e continua"), (), None), (_box("Il tuo sconto", "OK", "Continua"), (), None),
        (_box("Accedi per lo sconto", "Accedi", "Chiudi", altro=({"t": "campo di testo", "n": "Password", "p": 1, "d": 1},)), (), None),
        ({"davanti": "Newsletter", "elementi": [{"t": "pulsante", "n": "Chiudi", "d": 1}, {"t": "campo di testo", "n": "Cerca"}]}, (), None), ({"davanti": "", "elementi": []}, (), None)):
    trovato = (pc_pagina.da_chiudere(riquadro, parole) or {}).get("n")
    ver(trovato == atteso, f"riquadro «{riquadro['davanti']}»: {'si chiude con «' + atteso + '»' if atteso else 'resta'}", trovato)
gia = {pc_pagina.firma({"t": "pulsante", "n": "No, grazie"})}
ver(pc_pagina.da_chiudere(_box("Iscriviti alla newsletter", "×", "No, grazie"), (), gia)["n"] == "×", "se il primo pulsante non e' bastato, prova l'altro")
ver(pc_browser._riquadro({"davanti": "Caricamento 45% di 3 file"}) == pc_browser._riquadro({"davanti": "Caricamento 46% di 3 file"}) != "", "lo stesso riquadro anche se il numero cambia da solo")

# «20613» cercato quattro volte in una pagina che dice «20,613».
CITTA = "Population (31 July 2017)\n Total\n 20,613\n Density\n 143/km2\nCodice 1206135 e telefono 0773 20 613\nTotale 1.250,00 €"
for cerca, quante in (("20613", 1), ("20.613", 1), ("20 613", 1), ("20,613", 1), ("143", 1), ("999999", 0), ("206", 1), ("total density", 0), ("1250", 1), ("1.250", 1), ("06135", 1)):
    ver(len(pc_pagina._righe_con(CITTA.split("\n"), pc_pagina.piano(cerca))) == quante, f"«{cerca}» si trova {quante} volte", pc_pagina._righe_con(CITTA.split("\n"), pc_pagina.piano(cerca)))

righe = pc_pagina.estratto(PAGINA, [{"n": "Menu"}, {"n": "Prenota"}], ["tiramisù", "lunedì"], 90)
ver("Tiramisù della casa 6,50 €" in righe and "Lunedì chiuso" in righe and "Bruschetta" not in righe, "della pagina si leggono prima le righe che servono", righe)
# «Sabaudia in prestito fino al 14/01/2027 | Latina disponibile»: e un'AI vera ha risposto «disponibile a Sabaudia» (24/12/2026)
SEDI = "Il nome della rosa\nSede | Stato\nSabaudia | in prestito fino al 14/01/2027\nLatina | disponibile\nTerracina | in prestito fino al 02/02/2027\nTorna al catalogo"
righe = pc_pagina.estratto(SEDI, [], ["prestito"])
ver("· Sede | Stato\n· Sabaudia | in prestito fino al 14/01/2027\n· Latina | disponibile\n" in righe, "una tabella si legge riga per riga, con le colonne staccate", righe)
LISTINO = "Squadra | Punti | Partite\n" + "\n".join(f"{'Ajax' if n == 150 else f'Club{n}'} | {n * 3} | {n}" for n in range(200)) + "\nFine"
righe = pc_pagina.estratto(LISTINO, [], ["ajax"], 90)
ver(righe.startswith("· Squadra | Punti | Partite\n· … ") and "Ajax | 450 | 150" in righe, "della riga che serve si dice anche che cosa sono le colonne", righe)
# «Autofertile» sotto a ogni albero, lo stesso prezzo sotto a due scarpe: ogni voce tiene tutte le sue righe (31/12/2026: si dicevano solo la prima volta, e due alberi giusti restavano fuori)
ALBERI = "Meli\nMelo Cotogno\n22,00 €\nAutofertile\nDisponibile subito\nPero Coscia\n24,00 €\nServe un altro albero\nEsaurito\nFico Dottato\n22,00 €\nAutofertile\nDisponibile subito\nMeli\nMelo Cotogno\n22,00 €\nPero Coscia\n24,00 €\nAutofertile\nEsaurito\nMeli"
righe = pc_pagina.estratto(ALBERI, []).split("\n")
fico = righe.index("· Fico Dottato")
ver(righe[fico + 1:fico + 4] == ["· 22,00 €", "· Autofertile", "· Disponibile subito"], "le righe uguali a quelle di un'altra voce si dicono anche qui", righe)
ver(len(righe) <= 18 and righe[-1] != "· Meli", "quello che si ripete a lungo (il menu in fondo) no", righe)
ver(pc_pagina.estratto("Ciao\nCiao\nCiao\nMondo\nMondo", []) == "· Ciao\n· Mondo", "la stessa riga due volte di fila e' una", pc_pagina.estratto("Ciao\nCiao\nCiao\nMondo\nMondo", []))
r = pc_pagina.pezzo(LISTINO, "Testa", "Ajax 450")
ver("Squadra | Punti | Partite\n…" in r and "Ajax | 450 | 150" in r and "una volta" in r, "anche cercando nel testo, e la frase vale pure a cavallo di due colonne", r)
ver(pc_pagina.si_trova("Totale 79,00 €", {}, "Carrello\nTotale | 79,00 €") and not pc_pagina.si_trova("Totale 80,00 €", {}, "Carrello\nTotale | 79,00 €"), "«mi aspetto Totale 79,00 €» vale anche se sono due celle")
ver(pc_pagina._intestazioni(["a", "| Lun | Mar", "9 | x", "10 | y", "b", "c | d"]) == [0, 1, 1, 1, 4, 5], "l'intestazione con la prima cella vuota", pc_pagina._intestazioni(["a", "| Lun | Mar", "9 | x", "10 | y", "b", "c | d"]))

# ---- «metti il tema scuro su PC1»: subito, senza AI
for t, v in {"metti il tema scuro su PC1": "scuro", "Metti Windows in modalità scura": "scuro", "metti il computer in tema chiaro": "chiaro"}.items():
    r = azioni_pc.veloce(t) or {}
    ver(r.get("fa") == "sistema" and r.get("cosa") == "tema" and r.get("valore") == v, f"capito al volo: {t}", r)
for t in ("metti il tema scuro", "metti il tema scuro al sito", "metti il tema scuro su PC1 e chiudi Word", "come metto il tema scuro sul pc?", "perché il pc ha il tema scuro?"):
    ver((azioni_pc.veloce(t) or {}).get("cosa") != "tema", f"questo lo decide l'AI: {t}", azioni_pc.veloce(t))

# ---- detto e fatto: tema, sfondo, spegnimento dello schermo, finestre affiancate
for chiesto, detto, fam in (("Metti Windows in modalità scura", "Ora Windows è in modalità scura.", "regola"), ("Metti il blocco note a sinistra e la calcolatrice a destra", "Ho messo il blocco note a sinistra e la calcolatrice a destra.", "finestra"),
                            ("Fai in modo che lo schermo del PC non si spenga mai", "Lo schermo ora non si spegne più.", "regola")):
    ver(fam in azioni_pc.chiede(chiesto), f"chiede: {chiesto}", azioni_pc.chiede(chiesto))
    ver(azioni_pc.frase_falsa(detto, frozenset({fam}), frozenset()) and not azioni_pc.frase_falsa(detto, frozenset({fam}), frozenset({fam})), f"«{detto}» vale solo se l'ha fatto", azioni_pc.frase_falsa(detto, frozenset({fam}), frozenset()))

# ---- una foto che l'AI non riesce a guardare non la ferma per le parole
FOTO = [{"role": "user", "content": [{"type": "text", "text": "x"}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,AA"}}]}]
ver(quote_ai.ha_foto(FOTO) and not quote_ai.ha_foto([{"role": "user", "content": "x"}]) and not quote_ai.ha_foto(None), "si sa se nella richiesta c'era una foto")
ver(quote_ai.da_errore("nvidia_nim", "prova/a", 504, "Gateway Timeout", foto=True) == "foto" and quote_ai.disponibile("nvidia_nim", "prova/a"), "504 con una foto: col testo si riprova subito")
ver(quote_ai.da_errore("nvidia_nim", "prova/b", 504, "Gateway Timeout") == "server" and not quote_ai.disponibile("nvidia_nim", "prova/b"), "504 col solo testo: riposa")
ver(quote_ai.da_errore("nvidia_nim", "prova/c", 429, "Too Many Requests", foto=True) == "minuto" and not quote_ai.disponibile("nvidia_nim", "prova/c"), "troppe richieste: riposa anche con la foto")

# ---- nel server, con un PC finto
fatti: list = []


async def pc_finto(utente, pc, azione, a=None, attesa=0):
    fatti.append((azione, dict(a or {})))
    if azione == "browser_apri":
        return {"ok": True, "testo": "Browser di Jack, mano 1: «Trattoria Verdolini» (https://trattoria-verdolini.test).\nNella pagina si legge: Tiramisù 6,50 €"}
    if azione == "comando_pc":
        return {"ok": True, "testo": "Codice di uscita 0 (0.1 s).\n(nessuna uscita)"}
    return {"ok": True, "testo": "Aperto.", "finestre": []}


async def niente_da_qui(url):
    raise webpage.LetturaLinkError("questo link punta a un indirizzo di rete privato")


async def prova():
    vere = R.collegamento_pc.chiedi, R.webpage.leggi_pagina, R._autorizza
    R.collegamento_pc.chiedi, R.webpage.leggi_pagina = pc_finto, niente_da_qui

    async def va_bene(*_a, **_k):
        return ""
    R._autorizza = va_bene
    try:
        s = stato("Apri il blocco note")
        r = await R._esegui_sistema(s, "pc_comando", {"comando": "notepad"})
        ver([a for a, _ in fatti if a != "schermo_nuova"] == ["schermo_apri"] and fatti[-1][1]["cosa"] == "blocco note" and "Aperto" in r, "«notepad» come comando apre il Blocco note", (fatti, r))
        fatti.clear()
        await R._esegui_sistema(s, "pc_comando", {"comando": "notepad C:\\conti.txt"})
        ver(fatti[-1][0] == "comando_pc" and fatti[-1][1]["comando"] == 'start "" notepad C:\\conti.txt', "con un file si apre e non si aspetta", fatti)
        fatti.clear()
        await R._esegui_sistema(s, "pc_comando", {"comando": "dir"})
        ver(fatti[-1][1]["comando"] == "dir", "un comando vero resta com'e'", fatti)
        fatti.clear()
        r = await R._esegui_schermo(stato("Apri la calcolatrice e fai 347 per 28"), "pc_apri", {"cosa": "calcolatrice"})
        ver("pc_scrivi_testo" in r and "20" in r, "aperta la calcolatrice, si dice come si usa", r)
        ver("pc_scrivi_testo" not in await R._esegui_schermo(stato("Apri Word"), "pc_apri", {"cosa": "Word"}), "per gli altri programmi no")
        fatti.clear()

        async def leggi(chiesto, url):
            s = stato(chiesto, nomi_attivi={"leggi_pagina_web", "pc_browser_apri"})
            await R._esegui_chiamata(s, {"id": "z", "function": {"name": "leggi_pagina_web", "arguments": json.dumps({"url": url})}})
            return s["messages"][-1]["content"]
        r = await leggi("Quanto costa il tiramisù? Il sito è trattoria-verdolini.test", "https://www.trattoria-verdolini.test/")
        ver("6,50" in r and any(a == "browser_apri" for a, _ in fatti), "un sito che dal server non si apre si legge dal computer dell'utente", (r, fatti))
        fatti.clear()
        r = await leggi("Quanto costa il tiramisù?", "https://192.168.1.1/")
        ver("Non sono riuscito a leggere il link" in r and not fatti, "ma solo se il sito l'ha nominato lui", (r, fatti))
    finally:
        R.collegamento_pc.chiedi, R.webpage.leggi_pagina, R._autorizza = vere


asyncio.run(prova())
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
