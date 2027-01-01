"""Un lavoro sulle parole di un file: quale file, le chiamate pronte, e niente traduzioni di file mai aperti (24/12/2026, visto con un'AI vera).

    python tests/test_da_un_file.py
"""
import asyncio
import base64
import json
import os
import pathlib
import sys
import tempfile
import time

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
from app import ai_router as R, azioni_pc, da_un_file as D, fine_lavoro, lavoro_pc, ragionamento, verita  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else repr(extra)[:700])
    ok &= bool(c)


WELCOME = "Nei Download c'è un file in inglese, welcome.txt: salvami la traduzione in italiano sul desktop col nome benvenuto."
DIARIO = "Nel file diario.txt che sta nei Documenti aggiungi in fondo la riga «24 dicembre: chiamato l'idraulico», senza toccare il resto."

# ---- quale file, e dove va quello nuovo
for chiesto, file, nuovo in (
        (WELCOME, "Download/welcome.txt", "Desktop/benvenuto.txt"),
        ("Scrivi la traduzione di hotel.txt in albergo.txt", "hotel.txt", "Desktop/albergo.txt"),
        ("Crea un file riassunto.txt con il riassunto di report.pdf", "report.pdf", "Desktop/riassunto.txt"),
        ("Translate the file letter.txt in my Downloads into German and save it on the desktop as brief.txt", "Download/letter.txt", "Desktop/brief.txt"),
        ("Übersetze brief.txt auf dem Schreibtisch ins Italienische", "Desktop/brief.txt", ""),
        ("Riassumi Documenti/Casa/verbale.docx e salvalo in Documenti/Casa/sintesi.txt", "Documenti/Casa/verbale.docx", "Documenti/Casa/sintesi.txt"),
        ("Salva il riassunto di «relazione finale.docx» nei Documenti", "relazione finale.docx", "Documenti/relazione finale (nuovo).txt"),
        ("Salva la traduzione di welcome.txt sul desktop", "welcome.txt", "Desktop/welcome (nuovo).txt"),
        ("Riassumi Fattura 118 Rossetti.pdf", "Fattura 118 Rossetti.pdf", ""), ("Riassumi relazione finale.docx", "*finale.docx", ""), ("Riassumi l'elenco.txt dei Download", "Download/elenco.txt", ""),
        ("Dimmi cosa c'è scritto in note.txt", "note.txt", ""), ("Cosa dice il file note.txt che sta sul desktop?", "Desktop/note.txt", ""), ("Riassumi il pdf bolletta.pdf che ho scaricato", "bolletta.pdf", "")):
    q = D.quale(chiesto)
    ver(q and q["file"] == file and q["nuovo"] == nuovo, f"«{chiesto[:70]}»", q)
for chiesto in ("Traduci a.txt e b.txt", "Traduci in inglese «Buongiorno a tutti» e salvalo in saluti.txt", "Crea un file note.txt con dentro la traduzione di «Good morning»", "Stampa contratto.pdf",
                "Scarica https://verdolini.it/guida.pdf e riassumila", "Scrivi a mario@verdolini.txt", "Traduci in inglese il testo che ho nel Blocco note", "Come si traduce un file .txt?", "Leggi le mail", "", None,
                "Traduci questa frase in inglese: il file relazione.pdf è pronto", "Traduci «Ti mando relazione.pdf domani» in inglese", "Correggi il nome del file fattua.pdf in fattura.pdf", "What is requirements.txt?",
                "Leggi robots.txt di verdolini.it"):
    ver(D.quale(chiesto) is None, f"non e' un lavoro su un file solo: «{str(chiesto)[:60]}»", D.quale(chiesto))

# ---- le chiamate pronte, insieme alla richiesta
r = D.pronte(WELCOME)
UNA = '{"azione": "traduci", "file": ["Download/welcome.txt"], "testo": "in italiano"}'
ver(UNA in r and "L'originale resta" in r, "traduci e salva: una chiamata sola, gia' scritta", r)
r = D.pronte("Riassumi relazione.docx, che sta nei Documenti, e salvalo sul desktop come sintesi.txt")
ver('{"azione": "leggi", "file": ["Documenti/relazione.docx"]}' in r and '"file": ["Desktop/sintesi.txt"]' in r and "L'originale resta" in r, "un riassunto e' un testo nuovo: si legge e si scrive", r)
ver('{"azione": "traduci", "file": ["menu.docx"], "testo": "in tedesco"}' in D.pronte("Traduci menu.docx in tedesco") and '"correggi"' in D.pronte("Correggi gli errori in tesi.docx") and '"riscrivi"' in D.pronte("Riscrivi lettera.docx in modo più formale"), "un Word tradotto e' un Word, anche se non dice «salva»")
ver("traduci" not in D.pronte("Traducimi avviso.txt") and '"leggi"' in D.pronte("Traducimi avviso.txt"), "un testo da capire e basta si traduce nella risposta", D.pronte("Traducimi avviso.txt"))
ver('{"azione": "scrivi", "file": ["Documenti/diario.txt"], "in_fondo": true, "testo": "24 dicembre: chiamato l\'idraulico"}' in D.pronte(DIARIO), "la riga in fondo: una chiamata sola", D.pronte(DIARIO))
ver('"azione": "riscrivi"' in D.pronte("Riscrivi meglio il testo di annuncio.txt e sostituiscilo") and "L'originale resta" not in D.pronte("Riscrivi meglio il testo di annuncio.txt e sostituiscilo"), "al posto di quello: lo dice")
ver(D.pronte("Nel file diario.txt, sotto «Dicembre», aggiungi la riga che ti ho detto") == "" and D.pronte("In diario.txt aggiungi dopo «Dicembre» una riga") == "", "«sotto «Dicembre»» non e' la riga da aggiungere")
ver(D.pronte("Apri la calcolatrice") == "" and D.pronte("Aggiungi «latte» alla lista della spesa") == "", "per tutto il resto niente")
TUTTI = [{"type": "function", "function": {"name": n, "description": n, "parameters": {"type": "object", "properties": {}}}} for n in
         ("pc_apri", "pc_elementi", "pc_file_leggi", "pc_file_cambia", "pc_scrivi_testo", "ricerca_web", "crea_file", "a", "b", "c", "d", "e", "f", "g", "h")]
partita = lambda chiesto, tools=TUTTI, aperte=(): lavoro_pc.richiesta([{"role": "system", "content": "Sei Jack."}, {"role": "user", "content": chiesto}], tools, list(aperte))[0][-1]["content"]  # noqa: E731
ver("(Dall'app, non dall'utente: si fa con una chiamata: pc_file_cambia con {" in partita(WELCOME) and partita(WELCOME).startswith(WELCOME), "viaggiano in fondo alla domanda", partita(WELCOME))
ver("erano aperte" in partita(WELCOME, aperte=["Posta"]) and "Dall'app" in partita(WELCOME, aperte=["Posta"]) and "erano aperte" not in partita(WELCOME), "insieme alle finestre aperte, se ce ne sono")
ver(partita("Apri la calcolatrice") == "Apri la calcolatrice", "le altre domande partono com'erano")
ver("Dall'app" not in lavoro_pc.richiesta([{"role": "system", "content": "Sei Jack."}, {"role": "user", "content": WELCOME}], TUTTI, [], True)[0][-1]["content"], "in una cartella scelta per la sessione no: i file sono quelli")
ver("Dall'app" not in partita(WELCOME, [*TUTTI, {"type": "function", "function": {"name": "leggi_allegato", "description": "", "parameters": {"type": "object", "properties": {}}}}]), "un allegato della chat non sta sul PC")

# ---- il dato messo nel posto sbagliato
ver(D.al_posto_giusto({"azione": "leggi", "cartella": "Download", "cerca": "welcome.txt"}, WELCOME) == {"azione": "leggi", "cartella": "Download", "file": ["welcome.txt"]}, "«leggi» col nome in «cerca»")
ver(D.al_posto_giusto({"azione": "leggi", "cartella": "Documenti"}, DIARIO)["file"] == ["diario.txt"], "«leggi» senza dire quale: quello che ha nominato lui")
ver(D.al_posto_giusto({"azione": "leggi", "cartella": "Documenti"}, "Che file ho nei Documenti?") == {"azione": "elenca", "cartella": "Documenti"}, "nessun file nominato: si guarda quali ci sono")
for detto in ("leggi", "elenca", "cerca"):
    ver(D.al_posto_giusto({"azione": detto, "cartella": "Documenti/ordine dicembre.xlsx"}, "Controlla l'ordine") == {"azione": "leggi", "file": ["Documenti/ordine dicembre.xlsx"]}, f"{detto}: il file scritto al posto della cartella")
ver(D.al_posto_giusto({"azione": "leggi", "cartella": "Gita/Moduli"}, "Guarda i moduli") == {"azione": "leggi", "cartella": "Gita/Moduli"}, "una cartella sua: tutti i documenti insieme")
for tutti in ("Documenti", "Desktop/", "C:\\Users\\Mario\\Documents", "C:\\Users\\Mario", "Scaricati"):
    ver(D.al_posto_giusto({"azione": "leggi", "cartella": tutti}, "x")["azione"] == "elenca", f"di «{tutti}» prima si guarda che cosa c'e'")
ver(D.al_posto_giusto({"azione": "elenca", "cartella": "Foto.2024"}, "x")["azione"] == "elenca", "una cartella col punto nel nome resta una cartella")
ver(D.al_posto_giusto({"azione": "leggi", "cerca": "contratto affitto"}, "Quando scade l'affitto?") == {"azione": "cerca", "cerca": "contratto affitto"}, "parole al posto del nome: prima si cerca")
ver(D.al_posto_giusto({"azione": "leggi", "file": "a.txt", "cerca": "caldaia"}, "x") == {"azione": "leggi", "file": "a.txt", "cerca": "caldaia"}, "se il file c'e', «cerca» resta quello che e'")
ver(D.al_posto_giusto({"azione": "scrivi", "file": "Documenti/diario.txt", "in_fondo": "24 dicembre: chiamato l'idraulico"}, DIARIO) ==
    {"azione": "scrivi", "file": "Documenti/diario.txt", "in_fondo": True, "testo": "24 dicembre: chiamato l'idraulico"}, "la riga scritta in «in_fondo» e' il testo")
# «sposta» con l'arrivo in «cartella»: rifatto uguale dodici volte (25/12/2026)
ASILO = "Dal sito comune-verdolini.test scarica il modulo per l'asilo nido e mettilo nei Documenti."
for a, chiesto, vuole in (
        ({"file": ["Download/m-035.pdf"], "cartella": "Documenti"}, ASILO, {"file": ["Download/m-035.pdf"], "in": "Documenti"}),
        ({"file": ["m-035.pdf"], "cartella": "Downloads"}, ASILO, {"file": ["m-035.pdf"], "cartella": "Downloads", "in": "Documenti"}),
        ({"file": ["m-035.pdf"], "cartella": "Documenti"}, ASILO, {"file": ["m-035.pdf"], "in": "Documenti"}),
        ({"file": "m-035.pdf"}, ASILO, {"file": "m-035.pdf", "in": "Documenti"}),
        ({"file": ["*.jpg"], "cartella": "Desktop"}, "Sposta le foto dal desktop alle Immagini", {"file": ["*.jpg"], "cartella": "Desktop", "in": "Immagini"}),
        ({"file": ["*.jpg"], "cartella": "Pictures"}, "Move my photos from Pictures to the desktop", {"file": ["*.jpg"], "cartella": "Pictures", "in": "Desktop"}),
        ({"file": ["Desktop/a.pdf"], "cartella": "Lavoro"}, "metti a posto a.pdf", {"file": ["Desktop/a.pdf"], "in": "Lavoro"}),
        ({"file": ["*.jpg"], "cartella": "Immagini"}, "Le foto nelle Immagini mettile nella cartella Mare", {"file": ["*.jpg"], "cartella": "Immagini"}),
        ({"file": ["*.jpg"], "cartella": "Immagini", "per": "anno"}, "Dividi per anno le foto nelle Immagini", {"file": ["*.jpg"], "cartella": "Immagini", "per": "anno"}),
        ({"file": ["a.pdf"], "cartella": "Download", "in": "Desktop"}, ASILO, {"file": ["a.pdf"], "cartella": "Download", "in": "Desktop"}),
        # «i documenti» sono i file, non la cartella «Documenti» (25/12/2026)
        ({"file": ["*.docx"], "cartella": "Desktop"}, "Copia i documenti sulla chiavetta", {"file": ["*.docx"], "cartella": "Desktop"}),
        ({"file": ["*.docx"], "cartella": "Desktop"}, "Togli dal desktop i file e mettili in ordine, i documenti mi servono domani", {"file": ["*.docx"], "cartella": "Desktop"}),
        ({"file": ["*.mp3"], "cartella": "Desktop"}, "Sposta la musica che ho sul desktop nel disco D", {"file": ["*.mp3"], "cartella": "Desktop"}),
        ({"file": ["*.jpg"], "cartella": "Desktop"}, "Copia le immagini del desktop sulla chiavetta E", {"file": ["*.jpg"], "cartella": "Desktop"}),
        ({"file": ["*.pdf"], "cartella": "Desktop"}, "Metti i PDF del desktop dentro ai Documenti", {"file": ["*.pdf"], "cartella": "Desktop", "in": "Documenti"})):
    r = D.al_posto_giusto({"azione": "sposta", **a}, chiesto)
    ver(r == {"azione": "sposta", **vuole}, f"dove vanno: {a}", r)
ver(D.al_posto_giusto({"azione": "scrivi", "file": "a.txt", "in_fondo": "true"}, "x") == {"azione": "scrivi", "file": "a.txt", "in_fondo": "true"}, "ma «true» resta «true»")


def stato(chiesto, passi=(), **altro):
    q = ragionamento.Quaderno(chiesto)
    messaggi = [{"role": "user", "content": chiesto}]
    for n, (nome, argomenti, esito) in enumerate(passi):
        q.registra(nome, argomenti, esito)
        messaggi += [{"role": "assistant", "content": None, "tool_calls": [{"id": f"c{n}", "function": {"name": nome, "arguments": json.dumps(argomenti)}}]}, {"role": "tool", "tool_call_id": f"c{n}", "content": esito}]
    return {"username": "anna.prova", "conv_id": "c1", "chiesto": chiesto, "user_message": chiesto, "messages": messaggi, "quaderno": q, "media": [], "luogo_pc": {"pc": "a", "tipo": "sessione"}, "sul_pc": True,
            "pc_utente": [{"id": "a", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows 11"}], "modo": "auto", "prefs": {"siti_consentiti": []}, "nomi_attivi": {"pc_file_leggi", "pc_file_cambia"},
            "chieste": verita.cose_chieste(chiesto), "chieste_pc": azioni_pc.chiede(chiesto), "fatte_prima": (), "usate_prima": (), **altro}


# ---- mettere le mani sull'originale non serve
s = stato(WELCOME)
r = [D.prima_questo(s, a, WELCOME) for a in ("stampa", "comprimi", "sposta", "rinomina")]
ver(all(x.startswith("NON FATTO") and "Download/welcome.txt" in x for x in r[:3]) and r[3] == "", "stampa, zip, sposta: prima si legge; dopo tre volte non insiste", r)
ver(D.prima_questo(stato(WELCOME, fatto_ai_file={"leggi"}), "sposta", WELCOME).count(UNA) == 1, "letto: adesso si fa quello nuovo")
ver(not D.prima_questo(stato(WELCOME, fatto_ai_file={"leggi", "scrivi"}), "sposta", WELCOME), "scritto: poi e' libero")
for chiesto, azione in (("Traduci welcome.txt e poi spostalo nei Documenti", "sposta"), ("Traduci welcome.txt e stampalo", "stampa"), ("Riassumi nota.txt e poi cancella l'originale", "cestina"),
                        ("Riassumi nota.txt e metti tutto in una cartella nuova", "crea_cartella"), ("Sposta welcome.txt nei Documenti", "sposta")):
    ver(D.prima_questo(stato(chiesto), azione, chiesto) == "", f"se l'ha chiesto si fa: «{chiesto}»")

# ---- prima di rispondere
INVENTATA = "**Contenuto tradotto:**\nBenvenuto nella nuova installazione! Le chiavi sono alla reception.\n\nL'ho creato sul Desktop col nome benvenuto.txt."
mosso = ("pc_file_cambia", {"azione": "sposta", "file": ["welcome.txt"]}, "PC1: Spostati in Desktop: 1, controllato che ci siano. welcome.txt.")
s = stato(WELCOME, [mosso], file_provati=[(True, "PC1: Spostati in Desktop: 1")])
nota = fine_lavoro.manca(s, INVENTATA)
ver("non c'e' ancora" in nota and UNA in nota, "la traduzione di un file mai aperto: lo rimanda a farla davvero", nota)
s = stato(WELCOME, [mosso, ("pc_file_leggi", {"azione": "leggi", "file": "Desktop/welcome.txt"}, "«Desktop/welcome.txt»: Welcome! The keys are at the reception.")], file_provati=[(True, "x")])
nota = fine_lavoro.manca(s, "Ecco la traduzione: Benvenuto! Le chiavi sono alla reception. L'ho salvata sul desktop.")
ver("quel file non c'e' ancora" in nota and UNA in nota, "letto ma non scritto: lo rimanda a scriverlo", nota)
ver("il file nuovo non l'ho ancora salvato" in fine_lavoro.la_verita(s, "L'ho salvata sul desktop."), "e se insiste, all'utente si dice la verita'", fine_lavoro.la_verita(s, "L'ho salvata sul desktop."))
scritto = ("pc_file_cambia", {"azione": "scrivi", "file": ["Desktop/benvenuto.txt"], "testo": "Benvenuto!"}, "PC1: Scritto «benvenuto.txt» in Desktop, controllato: 1 riga.")
s = stato(WELCOME, [("pc_file_leggi", {"azione": "leggi", "file": "Download/welcome.txt"}, "Welcome!"), scritto], file_provati=[(True, scritto[2])])
ver(fine_lavoro.manca(s, "Fatto: ho tradotto welcome.txt e l'ho salvato sul Desktop come benvenuto.txt.") == "", "letto e scritto: puo' rispondere", fine_lavoro.manca(s, "Fatto: ho tradotto welcome.txt e l'ho salvato sul Desktop come benvenuto.txt."))
ver(fine_lavoro.manca(stato(WELCOME), "Nei Download non ho trovato nessun file che si chiama welcome.txt.") == "", "«non l'ho trovato» e' una risposta vera")
ver(fine_lavoro.manca(stato("Riassumi bolletta.pdf", con_allegati=True), "La bolletta è di 62 euro.") == "", "quello allegato alla chat l'ha gia' davanti")
s = stato("Riassumi bolletta.pdf")
s["messages"] = [{"role": "user", "content": "Cosa dice bolletta.pdf?"}, {"role": "assistant", "content": "In bolletta.pdf si legge: 62 euro, scade il 9 gennaio."}, {"role": "user", "content": "Riassumi bolletta.pdf"}]
ver(fine_lavoro.manca(s, "62 euro, scade il 9 gennaio.") == "", "letto un momento prima nella stessa chat")
ver(fine_lavoro.manca(stato("Riassumi bolletta.pdf", [("pc_leggi_schermo", {}, "Bolletta: 62 euro")]), "È di 62 euro.") == "", "letto sullo schermo")
tre = "PC1: Spostati in Desktop/Fatture: 3, controllato che ci siano. a.pdf, b.pdf, c.pdf."
s = stato("Metti le fatture in una cartella e dimmi quante sono", [("pc_file_cambia", {"azione": "sposta", "file": ["*.pdf"], "in": "Desktop/Fatture"}, tre)], file_provati=[(True, tre)])
nota = fine_lavoro.manca(s, "Fatto: le ho spostate, e ho creato anche elenco-fatture.txt con i totali.")
ver("«elenco-fatture.txt»" in nota and "non l'hai mai creato" in nota, "un file che non ha fatto nessuno non si racconta", nota)
ver("Attenzione: «elenco-fatture.txt» non l'ho creato" in fine_lavoro.la_verita(s, "Ho creato anche elenco-fatture.txt con i totali."), "e se insiste si dice")
ver(fine_lavoro.manca(s, "Fatto: ho spostato a.pdf, b.pdf e c.pdf. Vuoi che crei elenco.txt coi totali?") == "" and not D.mai_nato(s, "Ho spostato a.pdf. Se vuoi creo elenco.txt.", s["chiesto"]), "quelli veri si', e proporne uno nuovo pure")
ver(fine_lavoro.manca(stato("Riassumi README.md", luogo_pc={"pc": "a", "tipo": "cartella"}), "Spiega come si avvia.") == "" and fine_lavoro.manca(stato("Riassumi README.md", progetto_codice="p1", luogo_pc=None), "Spiega come si avvia.") == "", "nei progetti non si mette in mezzo")
ver("non l'hai mai aperto" in fine_lavoro.manca(stato("Riassumi README.md", progetto_codice="p1", luogo_pc={"pc": "a", "cartella": "C:/x", "tipo": "sessione"}), "Spiega come si avvia."), "ma ogni sessione su un PC ha anche il suo progetto, e li' il controllo c'e' (25/12/2026)")
s = stato("Crea la cartella Relazioni e salvaci il documento che ho aperto in Word", [("pc_file_cambia", {"azione": "crea_cartella", "file": ["Documenti/Relazioni"]}, "PC1: Creata Documenti/Relazioni."),
                                                                                      ("pc_scrivi_testo", {"nome": "Nome file", "testo": "Documenti/Relazioni/bilancio finale"}, "Scritto.")], file_provati=[(True, "x")])
ver(D.mai_nato(s, "Ho salvato «bilancio finale.docx» nella cartella Relazioni.", s["chiesto"]) == "" and D.mai_nato(s, "Ho salvato anche conti.xlsx.", s["chiesto"]) == "conti.xlsx", "salvato da Word, che ci mette il tipo da solo: e' vero")
ver(D.mai_nato(stato("Ciao"), "Ho creato nota.txt", "Ciao") == "", "chi non ha toccato i file non passa di qui")
for detto, mai in (("Fatto: ho creato 7 PDF. I file si chiamano **Cognome Nome.pdf**.", ""), ("Ho creato i file col nome Data_Cliente.pdf", ""), ("Ho creato i PDF, nominati nome.pdf", ""), ("Ho creato cognome.txt", "cognome.txt"), ("Ho creato Data Rossi.pdf", "Data Rossi.pdf"), ("Ho creato Codice cliente.xlsx nei Documenti.", "Codice cliente.xlsx"), ("Ho creato 7 PDF, uno per ogni ragazzo (Numero Data.pdf).", ""), ("Ho creato 7 PDF (Cognome_Nome.pdf).", "")):
    ver(D.mai_nato({"file_provati": [1], "messages": []}, detto, "Dividi il PDF") == mai, f"lo schema del nome non e' un file: «{detto}»", D.mai_nato({"file_provati": [1], "messages": []}, detto, "Dividi il PDF"))


# ---- tutto il giro, con un PC finto
async def giro():
    fatti, vere = [], (R.collegamento_pc.chiedi, R._autorizza)

    async def pc(utente, quale, azione, a=None, attesa=0):
        fatti.append(dict(a or {}))
        if a["azione"] == "leggi":
            return {"ok": True, "nome": "welcome.txt", "dove": "Download/welcome.txt", "dati": base64.b64encode("Welcome! The keys are at the reception. Wi-Fi: GIRASOLE22.".encode()).decode()}
        return {"ok": True, "testo": f"Scritto «{a['file'][0].split('/')[-1]}».", "quanti": 1, "in": "Desktop", "file": [a["file"][0].split("/")[-1]]}

    async def va_bene(*_a, **_k):
        return ""
    R.collegamento_pc.chiedi, R._autorizza = pc, va_bene
    try:
        s = stato(WELCOME)
        r = await R._esegui_file(s, "pc_file_leggi", {"azione": "leggi", "cartella": "Download", "cerca": "welcome.txt"})
        ver("GIRASOLE22" in r and fatti[-1]["file"] == ["welcome.txt"] and D._aperto(s, D.quale(WELCOME)), "«leggi» col nome in «cerca»: arriva tutto il testo", (r, fatti))
        r = await R._esegui_file(s, "pc_file_cambia", {"azione": "sposta", "file": ["Download/welcome.txt"], "in": "Desktop", "nomi": ["benvenuto"]})
        ver(r.startswith("NON FATTO") and UNA in r and len(fatti) == 1, "l'originale non si sposta", r)
        r = await R._esegui_file(s, "pc_file_cambia", {"azione": "scrivi", "file": ["Desktop/benvenuto.txt"], "testo": "Benvenuto! Le chiavi sono alla reception."})
        ver("Scritto" in r and D._scritto(s) and fine_lavoro.manca(s, "Fatto, è sul desktop: benvenuto.txt.") == "", "scritta la traduzione, puo' rispondere", r)
        # la cartella intera in un colpo; se non si puo', l'elenco di quello che c'e'
        chiesti = []

        async def cartelle(utente, quale, azione, a=None, attesa=0):
            chiesti.append(dict(a or {}))
            doc = lambda n: {"nome": n, "dove": f"Documenti/Gita/Moduli/{n}", "dati": base64.b64encode(f"Alunno: {n}".encode()).decode()}  # noqa: E731
            if a["azione"] == "leggi" and not a.get("file"):
                return {"ok": False, "errore": "Sono 29 documenti: in un colpo se ne leggono al massimo 12."} if "tante" in a["cartella"] else {"ok": True, "documenti": [doc("Amato.txt"), doc("Bini.txt")], "non_letti": []}
            if a["azione"] == "leggi":
                return {"ok": True, **doc("ordine.txt")} if "ordine" in a["file"][0] else {"ok": False, "errore": "Non trovo quel file."}
            if a["azione"] == "cerca":
                return {"ok": True, "testo": "Trovati 1 con «ordine dicembre» in Documenti:\n- Documenti/ordine.txt — 5,1 KB, 25/12/2026 10:20\nPer aprirne uno: pc_apri con quel percorso."}
            return {"ok": True, "testo": "Documenti/Gita (C:\\\\Users\\\\x\\\\Gita): 0 cartelle, 3 file.\n- a.pdf — 1 KB, x\n- b.docx — 1 KB, x\n- foto.jpg — 1 KB, x"}
        R.collegamento_pc.chiedi = cartelle
        r = await R._esegui_file(stato("Guarda i moduli della gita"), "pc_file_leggi", {"azione": "leggi", "cartella": "Gita/Moduli"})
        ver("Alunno: Amato.txt" in r and "Alunno: Bini.txt" in r and len(chiesti) == 1, "la cartella intera, in una volta sola", (r, chiesti))
        r = await R._esegui_file(stato("Leggi elenco gita.txt e i moduli nella cartella"), "pc_file_leggi", {"azione": "leggi", "cartella": "Gita/Moduli"})
        ver("Alunno: Amato.txt" in r, "il file che ha nominato lui sta altrove: si legge la cartella detta", r)
        r = await R._esegui_file(stato("Metti in ordine"), "pc_file_leggi", {"azione": "leggi", "cartella": "Desktop/tante"})
        ver("0 cartelle, 3 file" in r and "Sono 29 documenti" in r, "troppi: l'elenco, e perche'", r)
        chiesti.clear()
        r = await R._esegui_file(stato("Controlla l'ordine"), "pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "cerca": "ordine dicembre"})
        ver("Alunno: ordine.txt" in r and [c["azione"] for c in chiesti] == ["cerca", "leggi"], "voleva leggerlo e ce n'e' uno solo: letto subito", (r, chiesti))
        r = await R._esegui_file(stato("Cerca l'ordine"), "pc_file_leggi", {"azione": "cerca", "cartella": "Documenti", "cerca": "ordine dicembre"})
        ver("Trovati 1" in r and "Alunno" not in r, "se voleva solo cercarlo, no", r)
        r = await R._esegui_file(stato("Che c'è nella cartella Gita?"), "pc_file_leggi", {"azione": "elenca", "cartella": "Gita"})
        ver('Per leggerli tutti in una volta: pc_file_leggi {"azione": "leggi", "cartella": "Documenti/Gita"}' in r, "sotto l'elenco, la chiamata che li legge tutti", r)
        R.collegamento_pc.chiedi = pc
        r = await R._letto_senza_aprirlo(stato("Apri ordine.xlsx"), {"id": "a", "nome": "PC1"}, "NON APERTO: su questo computer non c'e' un programma che apre i file .xlsx (Windows chiedeva con quale app, e ho chiuso la domanda): «Documenti/ordine.xlsx». Che cosa")
        ver("L'ho letto adesso:" in r and "GIRASOLE22" in r, "senza Excel si legge lo stesso", r)
        r = await R._letto_senza_aprirlo(stato("Apri mare.jpg"), {"id": "a", "nome": "PC1"}, "NON APERTO: su questo computer non c'e' un programma che apre i file .heic (…): «Immagini/mare.heic». Che cosa")
        ver("L'ho letto" not in r, "una foto no", r)
        s = stato(DIARIO)
        await R._esegui_file(s, "pc_file_cambia", {"azione": "scrivi", "file": "Documenti/diario.txt", "in_fondo": "24 dicembre: chiamato l'idraulico"})
        ver(fatti[-1]["testo"] == "24 dicembre: chiamato l'idraulico" and fatti[-1]["in_fondo"] is True, "la riga da aggiungere arriva al primo colpo", fatti[-1])
    finally:
        R.collegamento_pc.chiedi, R._autorizza = vere


asyncio.run(giro())

# ---- la guida «non arrenderti» non contraddice un controllo che dice gia' che cosa fare
for detto in ("NON PREMUTO: «Paga» paga, compra o sposta soldi, e Jack non lo fa mai.", "NON FATTO: prima si converte.", "NON RIFATTO: il cursore e' gia' li'.", "NON SCRITTO: x", "NON CLICCATO: «Avanti» è coperto"):
    ver(ragionamento.dice_che_fare(detto), f"dice gia' che cosa fare: «{detto[:40]}»")
ver(not ragionamento.dice_che_fare("Errore: non trovo la finestra") and not ragionamento.dice_che_fare("SENZA EFFETTO. Il clic non ha cambiato niente"), "gli errori veri la guida la ricevono")

t0 = time.time()
for lungo in ("a.txt " * 1500, "salva in " * 900 + "a.txt", "crea un file " * 700 + "x.txt", "«" * 9000, "A " * 4000 + "x.docx", "Traduci " + "Rossi " * 1400 + "x.pdf", "x.txt in " * 1000):
    D.pronte(lungo), D.mai_nato({"file_provati": [1]}, "ho creato " + lungo, "x")
ver(time.time() - t0 < 2, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
