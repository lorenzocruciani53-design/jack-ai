"""Conversazioni intere, con un'AI finta e una casa finta (25/12/2026): la lettera in Word che finisce nei Documenti, le ricevute che diventano un Excel vero, la ricetta ripresa dal Cestino,
il programma che non parte piu' da solo, la parola cambiata nel testo aperto. Lavori che un'AI vera aveva sbagliato la prima volta che li ha visti.

    python tests/test_nella_cartella.py
"""
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update({k: "" for k in (
    "SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "CEREBRAS_API_KEY", "NVIDIA_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "TAVILY_API_KEY",
    "GITHUB_TOKEN", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "RESEND_API_KEY", "VAPID_PRIVATE_KEY", "VAPID_PUBLIC_KEY", "EMAIL_MITTENTE", "JACK_PERSONALE", "AMMINISTRATORI", "DATI_LOCALI", "JACK_SFONDO")})
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_cartella_"))
BASE = pathlib.Path(tempfile.mkdtemp(prefix="casa_finta_")).resolve()

import asyncio  # noqa: E402
import base64  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from app import (ai_router as R, azioni_pc, cestino, controllo_finale, elementi, collegamento_pc, da_soli as A, documenti, file_pc as F, lavoro_pc as L, nella_cartella as N, pc_strumenti, verita)  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:1500]}"))


CASA = BASE / "Mario"
S, D, DOC = CASA / "Desktop", CASA / "Download", CASA / "Documenti"
for d in (S, D, DOC / "Scontrini", DOC / "Scuola"):
    d.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere_di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != BASE and BASE not in p.parents and vere_di_sistema(p)
F._VERE.update(desktop=S, download=D, documenti=DOC)
BIDONE = BASE / ".Trash"
BIDONE.mkdir()
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI, cestino._RADICE = False, False, [], ""
F._nel_cestino = lambda p: (p.rename(BIDONE / f"{time.time_ns()} {p.name}"), None)[1]   # mai nel Cestino vero di chi fa le prove (25/12/2026: ci finiva una lettera finta ogni volta)


# ------------------------------------------------------------------ una conversazione intera
class PC:
    versione, passi, finestre, risponde = "18", [], [], {}

    @classmethod
    async def chiedi(cls, utente, pc_id, azione, a=None, attesa=0):
        a = dict(a or {})
        cls.passi.append((azione, a))
        if azione == "file_pc":
            return await asyncio.to_thread(F.esegui, a)
        if azione == "sistema":
            try:
                return {"ok": True, **pc_strumenti.sistema(a.get("cosa"), a.get("valore"))}
            except pc_strumenti.ErrorePC as exc:
                return {"ok": False, "errore": str(exc)}
        if azione in cls.risponde:
            return {"ok": True, "testo": cls.risponde[azione]}
        return {"ok": True, "testo": "", "finestre": list(cls.finestre)}


schede, eventi = [], []


def parla(testo, risposte, modo="auto", scelta="si", storia=(), luogo=None, progetto="prj1"):   # ogni sessione di Jack Code su un PC ha anche il suo progetto (rotte_chat._dove_lavora)
    """-> (la risposta all'utente, le ricevute, quello che ha letto l'AI a ogni giro)"""
    coda, letto, offerti = list(risposte), [], []

    async def modello(messages, model, tools=None, **k):
        if str(messages[-1].get("content")).startswith("Sei il controllo di Jack") or not tools and "controllo" in str(messages[0].get("content"))[:400].lower():
            return {"choices": [{"message": {"role": "assistant", "content": "OK"}}]}
        lavoro = R._LAVORO_PC.get()   # come fa _chiama_con_riserve, che qui e' finto
        dati, sue = L.richiesta(messages, tools, lavoro["finestre"], lavoro["cartella_sua"]) if lavoro else (messages, tools)
        letto.append("\n".join(str(m.get("content")) for m in dati[-4:]))
        offerti.append({t["function"]["name"] for t in sue or []})
        r = coda.pop(0) if coda else "Fatto."
        if isinstance(r, str):
            return {"choices": [{"message": {"role": "assistant", "content": r}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
            {"id": f"t{len(letto)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a, ensure_ascii=False)}} for i, (n, a) in enumerate(r)]}}]}

    async def consenso(utente, chat, avvisa, dettagli, sempre_in=""):
        if collegamento_pc.sempre(utente, chat) or sempre_in and collegamento_pc.sempre(utente, sempre_in):
            return True
        schede.append(dettagli)
        return scelta != "no"

    async def niente(*a, **k):
        return ""
    collegamento_pc._SEMPRE.clear(), collegamento_pc._SEMPRE_LETTI.clear(), schede.clear(), PC.passi.clear(), eventi.clear()
    veri = (R._chiama_con_riserve, R._pc_dell_utente, R._prompt_pc, collegamento_pc.chiedi, collegamento_pc.chiedi_consenso)
    R._chiama_con_riserve, R._pc_dell_utente, R._prompt_pc = modello, lambda u: [{"id": "p", "nome": "PC1", "acceso": True, "versione": PC.versione, "sistema": "Windows 11"}], niente
    collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = PC.chiedi, consenso
    R._EVENTI.set(lambda t, d="": eventi.append((t, d)))
    luogo = luogo or {"pc": "p", "pc_nome": "PC1", "cartella": str(BASE / "sessione"), "tipo": "sessione"}
    try:
        esito = asyncio.run(R.chat_completion(list(storia), testo, username="mario", conv_id_corrente="c1", luogo_pc=luogo, modo_code=modo, progetto_codice=progetto))
    finally:
        R._chiama_con_riserve, R._pc_dell_utente, R._prompt_pc, collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = veri
    parla.offerti = offerti
    return esito["reply"], [r["testo"] for r in esito.get("ricevute") or []], letto


def parole(p):
    import docx
    return "\n".join(x.text for x in docx.Document(io.BytesIO(p.read_bytes())).paragraphs)


# ------------------------------------------------------------------ la lettera in Word
LETTERA = ("Scrivimi in Word la lettera di disdetta per la palestra Fit Verdolini, via Roma 12 a Sabaudia: ho la tessera 4471 e voglio smettere dal 31 gennaio. Mi chiamo Piero Serra. "
           "Mettila nei Documenti.")
TESTO = "Spett.le Fit Verdolini\nvia Roma 12, Sabaudia\n\nOggetto: disdetta della tessera n. 4471\n\nIo sottoscritto Piero Serra comunico la disdetta dal 31 gennaio.\n\nCordiali saluti\nPiero Serra"
r, ricevute, letto = parla(LETTERA, [[("crea_file", {"formato": "word", "titolo": "Disdetta palestra Fit Verdolini", "sezioni": [{"titolo": "", "testo": TESTO}]})], "Ecco la lettera: è nei Documenti."])
p = DOC / "Disdetta palestra Fit Verdolini.docx"
ver("crea_file" in parla.offerti[0], "per la lettera in Word lo strumento giusto c'e' dal primo passo", parla.offerti[0])
ver(p.is_file() and "tessera n. 4471" in parole(p) and "Piero Serra" in parole(p), "la lettera e' un Word vero, nei Documenti", (list(DOC.iterdir()), letto[-1][-900:]))
ver(p.is_file() and not parole(p).startswith("Disdetta palestra"), "e in cima non c'e' il titolo del file: e' una lettera", parole(p)[:80] if p.is_file() else "")
ver(not schede and any("Scritto «Disdetta palestra Fit Verdolini.docx» in Documenti (PC1)" in x for x in ricevute), "senza chiedere niente, con la ricevuta", (schede, ricevute))
ver("È già salvato anche sul computer" in letto[-1] and "pulsante per scaricarlo" in letto[-1], "l'AI sa dov'e', e che resta anche il pulsante", letto[-1][-600:])
ver(r.startswith("Ecco la lettera: è nei Documenti.") and "Attenzione" not in r, "e la risposta resta com'e'", r)

r, ricevute, letto = parla(LETTERA, [[("crea_file", {"formato": "word", "titolo": "Disdetta palestra Fit Verdolini", "sezioni": [{"titolo": "", "testo": TESTO}]})],
                                     [("crea_file", {"formato": "word", "titolo": "Disdetta palestra Fit Verdolini", "sezioni": [{"titolo": "", "testo": TESTO.replace("comunico", "vi comunico")}]})], "Fatto."])
nuovi = sorted(x.name for x in DOC.glob("*.docx"))
ver(nuovi == ["Disdetta palestra Fit Verdolini (2).docx", "Disdetta palestra Fit Verdolini.docx"], "quella di prima non si tocca; rifatta nella stessa risposta prende il posto della sua, non ne nasce una terza", nuovi)
ver("vi comunico" in parole(DOC / "Disdetta palestra Fit Verdolini (2).docx") and "vi comunico" not in parole(p), "ed e' la versione nuova")
for x in DOC.glob("*.docx"):
    x.unlink()

# chi scrive il testo dentro a un .docx: il documento vero lo fa l'app
r, ricevute, letto = parla(LETTERA, [[("pc_file_cambia", {"azione": "scrivi", "file": ["Disdetta Fit Verdolini.docx"], "cartella": "Documenti", "testo": "# Disdetta\n" + TESTO})], "Fatto: è nei Documenti."])
p = DOC / "Disdetta Fit Verdolini.docx"
ver(p.is_file() and p.read_bytes()[:2] == b"PK" and "tessera n. 4471" in parole(p), "un testo mandato in un .docx diventa un Word che si apre", (list(DOC.iterdir()), letto[-1][-500:]))
r, ricevute, letto = parla(LETTERA, [[("scrivi_file", {"percorso": "Disdetta.docx", "contenuto": TESTO})], "Non ci riesco."])
ver("NON SCRITTO" in letto[1] and "Usa crea_file con" in letto[1] and "crea_file" in parla.offerti[1] and not any(a == "scrivi" for a, _ in PC.passi), "nella cartella della sessione: rifiutato, con la chiamata giusta", letto[1][-500:])
p.unlink(missing_ok=True)

# in modo «chiedi» si chiede, e se dice di no resta da scaricare
r, ricevute, letto = parla(LETTERA, [[("crea_file", {"formato": "word", "titolo": "Disdetta", "sezioni": [{"titolo": "", "testo": TESTO}]})], "Ecco."], modo="manuale")
ver(len(schede) == 1 and "«Disdetta.docx» in Documenti" in schede[0]["comando"] and (DOC / "Disdetta.docx").is_file(), "se vuole decidere lui, si chiede una volta, col nome e il posto", schede)
(DOC / "Disdetta.docx").unlink(missing_ok=True)
r, ricevute, letto = parla(LETTERA, [[("crea_file", {"formato": "word", "titolo": "Disdetta", "sezioni": [{"titolo": "", "testo": TESTO}]})], "Ecco."], modo="manuale", scelta="no")
ver(not list(DOC.glob("*.docx")) and "resta da scaricare" in letto[-1] and "creato" in letto[-1], "dice di no: niente nei Documenti, e il pulsante resta", letto[-1][-500:])
r, ricevute, letto = parla(LETTERA, [[("crea_file", {"formato": "word", "titolo": "Disdetta", "sezioni": [{"titolo": "", "testo": TESTO}]})], "Ecco."], modo="piano")
ver(not list(DOC.glob("*.docx")) and not [x for x in PC.passi if x[0] == "file_pc"], "mentre si pianifica non si scrive niente", PC.passi[-3:])
PC.versione = "17"
r, ricevute, letto = parla(LETTERA, [[("crea_file", {"formato": "word", "titolo": "Disdetta", "sezioni": [{"titolo": "", "testo": TESTO}]})], "Ecco."])
ver(not list(DOC.glob("*.docx")) and "anche sul computer" not in letto[-1] and "pulsante" in letto[-1], "con un Jack vecchio sul PC si scarica, come prima", letto[-1][-300:])
PC.versione = "18"

# ------------------------------------------------------------------ dove va, e come si chiama
for detto, stato, voglio in (
        ("Fammi un PDF con le spese e mettilo sul desktop", {}, "Desktop"), ("Preparami una presentazione sui vulcani e salvala nella cartella Scuola", {}, "Scuola"), ("Fammi un foglio Excel con i miei clienti", {}, "Documenti"),
        ("Nella cartella Scontrini, nei Documenti, ci sono cinque ricevute in PDF: fammi un foglio Excel", {"letti_dove": {"a.pdf": "Documenti/Scontrini/a.pdf", "b.pdf": "Documenti/Scontrini/b.pdf"}}, "Documenti/Scontrini"),
        ("fammi un Excel con questi dati", {"letti_dove": {"a.pdf": "Desktop/a.pdf", "b.pdf": "Documenti/b.pdf"}}, "Documenti"),
        ("fammi un Word con il riassunto", {"luogo_pc": {"pc": "p", "tipo": "cartella", "cartella": "C:/Lavori/Verdolini"}}, "C:/Lavori/Verdolini")):
    dove = N.dove({"pc_utente": [{"id": "p"}], **stato}, detto)
    ver(dove[0] == voglio and dove[-1] == "Documenti", f"va in {voglio}: «{detto[:60]}»", dove)
ver(N.dove({}, "mettila nei Documenti", "Documenti/Lettere")[0] == "Documenti/Lettere" and N.dove({}, "mettila nei Documenti", "Desktop")[0] == "Documenti", "l'AI puo' essere piu' precisa dell'utente, non dire un altro posto")
for detto, titolo, est, voglio in (("salvala come «Disdetta 2026» sul desktop", "Lettera", ".docx", "Disdetta 2026.docx"), ("fammi un Excel", "Spese: dicembre 2026/2", ".xlsx", "Spese dicembre 2026 2.xlsx"), ("fammi un pdf", "", ".pdf", "Documento.pdf"),
                                   ("fammi un pdf", "Ricetta.pdf", ".pdf", "Ricetta.pdf")):
    ver(N.nome(detto, titolo, est) == voglio, f"si chiama «{voglio}»", N.nome(detto, titolo, est))
# il posto scritto dentro al titolo (AI vera, 31/12/2026: il file si chiamava «Desktop Rimborsi_Dicembre_2026.xlsx»)
for titolo, voglio in (("Desktop/Rimborsi_Dicembre_2026.xlsx", ("Desktop", "Rimborsi_Dicembre_2026.xlsx")), ("Documenti/Scuola/Verifiche", ("Documenti/Scuola", "Verifiche")), ("C:\\Users\\Ines\\Desktop\\Conti.xlsx", ("Desktop", "Conti.xlsx")),
                       ("Entrate/Uscite 2026", ("", "Entrate/Uscite 2026")), ("Download/Upload a confronto", ("", "Download/Upload a confronto")), ("Documenti/spese e ricavi", ("", "Documenti/spese e ricavi")), ("Musica/Balli", ("", "Musica/Balli")), ("Ricetta", ("", "Ricetta")), ("", ("", "")), (None, ("", ""))):
    ver(N.nel_titolo(titolo) == voglio, f"titolo col posto dentro: {titolo!r}", N.nel_titolo(titolo))
for t, voglio in (("Nella cartella Rimborsi, nei Documenti, ci sono i foglietti.", "Documenti/Rimborsi"), ("Nei Documenti ho la cartella Analisi miele con le schede", "Documenti/Analisi miele"), ("Crea la cartella Voli sul desktop", ""),
                  ("Comprimi la cartella Foto vacanze che ho sul desktop", ""), ("Fammi una torta", ""),
                  # il lavoro finito va messo li', e quella cartella puo' non esserci ancora (31/12/2026)
                  ("Fai una schermata e salvala nella cartella Assistenza sul desktop", ""), ("Metti le bollette vecchie nella cartella Archivio, nei Documenti", ""), ("Save it in the folder Reports on the desktop", ""),
                  ("Guarda nella cartella Rimborsi, nei Documenti, e fammi la somma", "Documenti/Rimborsi"), ("Sposta i file che stanno nella cartella Foto, nei Documenti, sul desktop", "Documenti/Foto"),
                  ("Leggi le ricevute nella cartella Rimborsi, nei Documenti, e salvami un foglio", "Documenti/Rimborsi"), (None, "")):
    ver(N.da_guardare(t) == voglio, f"da guardare per prima: {voglio or 'niente'} — {t}", N.da_guardare(t))
r, ricevute, letto = parla("Preparami una presentazione sui vulcani e salvala nella cartella Scuola", [[("crea_presentazione", {"titolo": "I vulcani", "diapositive": [{"titolo": "Cosa sono", "punti": ["magma", "lava"]}]})], "Pronta."])
ver((DOC / "Scuola" / "I vulcani.pptx").is_file() and (DOC / "Scuola" / "I vulcani.pptx").read_bytes()[:2] == b"PK", "la presentazione va nella cartella che ha detto, trovata per nome", (list((DOC / "Scuola").iterdir()), letto[-1][-400:]))
r, ricevute, letto = parla("Preparami una presentazione sui vulcani e salvala nella cartella Geografia", [[("crea_presentazione", {"titolo": "I vulcani", "diapositive": [{"titolo": "Cosa sono", "punti": ["magma", "lava"]}]})], "Pronta."])
ver((DOC / "I vulcani.pptx").is_file() and "Geografia" in letto[-1], "se quella cartella non c'e' va nei Documenti, e Jack lo dice", letto[-1][-500:])
r, ricevute, letto = parla("Fammi un PDF con la ricetta della carbonara", [[("crea_file", {"formato": "pdf", "titolo": "Carbonara", "sezioni": [{"titolo": "", "testo": "Uova e guanciale."}]})], "Ecco."])
ver(not list(CASA.rglob("Carbonara*")) and "pulsante" in letto[-1], "«fammi un PDF con la ricetta», senza parlare del computer: si scarica dalla chat, come sempre", (list(CASA.rglob("*.pdf")), letto[-1][-300:]))

# ------------------------------------------------------------------ le ricevute in Excel
RICEVUTE = {"ferramenta.pdf": ("Ferramenta Bassi", "12/12/2026", "18,40"), "farmacia.pdf": ("Farmacia del Lago", "14/12/2026", "23,15")}
for n, (negozio, data, quanto) in RICEVUTE.items():
    (DOC / "Scontrini" / n).write_bytes(documenti.crea("pdf", negozio, [{"titolo": "", "testo": f"Data {data}\nTotale {quanto} euro"}])[1])
RIGHE = [["Data", "Negozio", "Importo"], *[[d, n, float(q.replace(",", "."))] for n, d, q in RICEVUTE.values()]]
CHIEDE = "Nella cartella Scontrini, nei Documenti, ci sono due ricevute in PDF: fammi un foglio Excel con la data, il negozio e l'importo di ognuna."
r, ricevute, letto = parla(CHIEDE, [[("pc_file_leggi", {"azione": "leggi", "file": f"Documenti/Scontrini/{n}"}) for n in RICEVUTE],
                                    [("pc_file_cambia", {"azione": "scrivi", "file": ["Scontrini.xlsx"], "cartella": "Documenti", "testo": "Data\tNegozio\tImporto\n12/12/2026\tFerramenta Bassi\t18,40"})],
                                    [("crea_file", {"formato": "excel", "titolo": "Scontrini", "fogli": [{"nome": "Scontrini", "righe": RIGHE}]})], "Fatto: due ricevute."])
ver("Excel creato" in letto[2] and "Documenti/Scontrini" in letto[2], "una tabella scritta come testo dentro a un .xlsx: l'Excel vero lo fa subito l'app, con le ricevute (26/12/2026: prima gli si dava la chiamata da rifare)", letto[2][-700:])
ver('"righe": [["Data", "Negozio", "Importo"], ["12/12/2026", "Ferramenta Bassi", "18,40"]]' in N.non_e_un_testo("Scontrini.xlsx", "Data\tNegozio\tImporto\n12/12/2026\tFerramenta Bassi\t18,40"), "e dove non si puo', la chiamata pronta ha gia' tutte le righe")
fogli = list(CASA.rglob("*.xlsx"))
import openpyxl  # noqa: E402
righe = [[c.value for c in x] for x in openpyxl.load_workbook(io.BytesIO(fogli[0].read_bytes())).worksheets[0].iter_rows()] if fogli else []
ver([str(x.relative_to(DOC)).replace("\\", "/") for x in fogli] == ["Scontrini/Scontrini.xlsx"] and righe[1][1:] == ["Ferramenta Bassi", 18.4], "l'Excel vero sta con le ricevute, coi numeri veri", (fogli, righe))
ver(sorted(x.name for x in (DOC / "Scontrini").glob("*.pdf")) == sorted(RICEVUTE), "e le ricevute sono ancora li'")

# tutte in un colpo, e la tabella scritta come testo: con un'AI vera erano nove domande in piu' (25/12/2026)
for x in CASA.rglob("*.xlsx"):
    x.unlink()
r, ricevute, letto = parla(CHIEDE, [[("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Scontrini", "file": "*.pdf"})],
                                    [("crea_file", {"formato": "excel", "titolo": "Scontrini", "sezioni": [{"titolo": "Scontrini", "testo": "\n".join(",".join(str(c) for c in x) for x in RIGHE)}]})],
                                    "Documento Excel creato. Non scrivere link. È già salvato anche sul computer: «Scontrini.xlsx» in Documenti/Scontrini, controllato. Digli dov'e'; non rifarlo e non spostarlo."])
ver("2 documenti" in letto[1] and all(x in letto[1] for x in ("Ferramenta Bassi", "Farmacia del Lago", "18,40", "23,15", "«Documenti/Scontrini/farmacia.pdf»")), "le ricevute si leggono tutte in un colpo", letto[1][-900:])
fogli = list(CASA.rglob("*.xlsx"))
righe = [[c.value for c in x] for x in openpyxl.load_workbook(io.BytesIO(fogli[0].read_bytes())).worksheets[0].iter_rows()] if fogli else []
ver([str(x.relative_to(DOC)).replace("\\", "/") for x in fogli] == ["Scontrini/Scontrini.xlsx"] and str(righe[1][0])[:10] == "2026-12-12" and righe[1][1:] == ["Ferramenta Bassi", 18.4], "e l'Excel viene al primo colpo, anche con la tabella scritta come testo", (fogli, righe, letto[-1][-400:]))
ver("Non scrivere" not in r and "Digli" not in r and "rifarlo" not in r and "«Scontrini.xlsx» in Documenti/Scontrini" in r, "e le note dell'app per Jack all'utente non arrivano", r)

# lo zip aperto dove vuole l'utente, e il posto detto giusto
import zipfile  # noqa: E402
with zipfile.ZipFile(D / "foto-nonna.zip", "w") as z:
    z.writestr("giardino.jpg", "g"), z.writestr("natale.jpg", "n")
ESTRAI = "Nei Download c'è foto-nonna.zip: estrailo in una cartella Nonna sul desktop"
r, ricevute, letto = parla(ESTRAI, [[("pc_file_cambia", {"azione": "estrai", "file": ["Download/foto-nonna.zip"], "cartella": "Desktop/Nonna"})], "Fatto: le due foto sono in Nonna, sul desktop."])
ver(sorted(x.name for x in (S / "Nonna").glob("*")) == ["giardino.jpg", "natale.jpg"] and r.startswith("Fatto") and "Attenzione" not in r, "estratto in Desktop/Nonna con una chiamata sola", (letto[-1][-500:], r))
r, ricevute, letto = parla(ESTRAI, [[("pc_file_cambia", {"azione": "estrai", "file": ["foto-nonna.zip"], "cartella": "Download"})], "Fatto: ho estratto le foto sul desktop.", "Fatto: le foto sono in Download/foto-nonna."])
ver("il PC li ha messi in «Download/foto-nonna»" in letto[-1] and r.startswith("Fatto: le foto sono in Download/foto-nonna"), "dice un posto, e sono in un altro: glielo si dice prima che risponda", (letto[-1][-500:], r))
for x in (S / "Nonna", D / "foto-nonna"):
    for y in x.glob("*"):
        y.unlink()
    x.is_dir() and x.rmdir()
r, ricevute, letto = parla(ESTRAI, [[("pc_file_cambia", {"azione": "estrai", "file": ["photo-nonna.zip"], "cartella": "Download", "in": "Desktop/Nonna"})], "Fatto: le due foto sono in Nonna, sul desktop."])
ver(sorted(x.name for x in (S / "Nonna").glob("*")) == ["giardino.jpg", "natale.jpg"] and "«photo-nonna.zip»" not in letto[-1] and "Estratti 2 file in Desktop/Nonna" in letto[-1], "il nome dello zip tradotto dall'AI: si apre quello che ha scritto l'utente", letto[-1][-400:])
for x in (S / "Nonna", D / "foto-nonna"):   # tutto finto, dentro a BASE: le prove dopo guardano che cosa c'e' sul desktop
    for y in x.glob("*"):
        y.unlink()
    x.is_dir() and x.rmdir()
(D / "foto-nonna.zip").unlink()

# ------------------------------------------------------------------ un testo dentro a un documento: che cosa si fa
for percorso, testo, che in (("a.txt", "x", ""), ("Documenti/Scontrini.xlsx", "a;b\n1;2", "excel"), ("tema.docx", "Un testo", "compone"), ("tema.docx", "", "word"), ("tema.pdf", "Un testo", "compone"), ("tema.pdf", "<!doctype html><p>x", "pdf"),
                             ("lezione.pptx", "a", "crea_presentazione"), ("server.key", "abc", ""), ("pagina.html", "<p>", ""), ("dati.csv", "a;b", "")):
    no = N.non_e_un_testo(percorso, testo)
    ver(not no or "/" not in percorso or f'"cartella": "{percorso.rpartition("/")[0]}"' in no or "«cartella»" in no, f"e il posto che aveva scelto resta: {percorso}", no)
    ver((che == "" and not no and not N.si_compone(percorso, testo)) or che == "compone" and not no and N.si_compone(percorso, testo) or che not in ("", "compone") and che in no and no.startswith("NON SCRITTO"),
        f"{percorso}: {che or 'si scrive com e'}", no)
ver(N.sezioni("# Uno\nciao\n\n## Due\n- a\n- b\n") == [{"titolo": "Uno", "testo": "ciao"}, {"titolo": "Due", "testo": "- a\n- b"}], "i titoli segnati con # diventano le parti", N.sezioni("# Uno\nciao\n\n## Due\n- a\n- b\n"))
for detto, si in (("fammi un foglio Excel con la data e l'importo", True), ("Scrivi una lettera al condominio e mettila sul desktop", True), ("Apri Word e scrivi una lettera", False), ("Mi prepari la fattura per i lavori di dicembre? In Word, uguale a quelle di prima", True), ("Mi fai il listino nuovo? in Excel, come quello vecchio", True), ("Mi leggi la lettera? In Word è scritta male", False), ("Quello che mi serve l'ho scritto in pezzi vespa, un Excel nei Documenti. Scrivimelo nel foglio, pezzo per pezzo.", False), ("Quali vanno bene è spiegato in istruzioni caf, un Word nei Documenti. Mi dici quali?", False), ("Quali vanno bene è spiegato in istruzioni caf, un Word nei Documenti. Mi prepari l'elenco in Excel?", True), ("Mi serve tutto in ordine, un Excel nei Documenti", True), ("Esporta i clienti in Excel", False), ("Fammi un PDF con le foto del mare", False),
                  ("Make me a Word document with the agreement", True), ("Erstell mir ein Word-Dokument mit dem Vertrag", True), ("Crea una presentación sobre volcanes", True), ("Nel foglio Excel che ho aperto scrivi 30 in B7", False), ("Unisci i due PDF in uno", False),
                  ("Mettimi tutto in un foglio Excel nei Documenti", True), ("Metti in un Excel le spese che ho fatto a dicembre", True), ("Metti questi due in un Excel dei soci che ho sul desktop", False),   # 27/12/2026: «che ho» piu' in la'
                  ("Segna le ore di oggi in un file Excel, quello dei turni", False), ("Inseriscili in un foglio Excel che si chiama soci.xlsx, è sul desktop", False),
                  ("Mettimi tutto in un foglio Excel, che ho fretta", True), ("Mettimi tutto in un Excel, quello che ho scritto qui sopra", True), ("Metti i nomi in un Excel dei file che ho sul desktop", True)):
    ver(N.da_creare(detto) is si, f"{'un documento nuovo' if si else 'non e un documento da creare'}: «{detto}»")
testo_ai = L.istruzioni("JACK CODE SUL PC. Lavori sul computer «PC1» (Windows 11).", "fammi un foglio Excel con la data")
ver("crea_file" in testo_ai and "DENTRO quel programma" not in testo_ai and "DENTRO quel programma" in L.istruzioni("JACK CODE SUL PC. Lavori sul computer «PC1» (Windows 11).", "apri Excel e scrivi 30"), "le istruzioni dicono la cosa giusta per ognuno")

# ------------------------------------------------------------------ la ricetta nel Cestino
Bidone = BIDONE


def butta(p, quando=None):
    (Bidone / "files").mkdir(exist_ok=True), (Bidone / "info").mkdir(exist_ok=True)
    os.rename(p, Bidone / "files" / p.name)
    (Bidone / "info" / f"{p.name}.trashinfo").write_text(f"[Trash Info]\nPath={str(p).replace(chr(92), '/')}\nDeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(quando or time.time()))}\n", encoding="utf-8")


cestino._CESTINI = [(Bidone, pathlib.Path(BASE.anchor))]
F._nel_cestino = butta
for n in ("ricetta lasagne.txt", "ricetta tiramisù.txt", "lista vecchia.txt"):
    (S / n).write_text(n, encoding="utf-8")
    butta(S / n)
RICETTA = "Ho buttato per sbaglio la ricetta delle lasagne, stava sul desktop: rimettila al suo posto."
r, ricevute, letto = parla(RICETTA, [[("pc_file_cambia", {"azione": "ripristina", "file": ["ricetta delle lasagne"]})], "La ricetta delle lasagne è di nuovo sul desktop."])
ver('"azione": "ripristina", "file": ["ricetta delle lasagne"]' in letto[0], "la chiamata pronta e' gia' nella domanda", letto[0][-500:])
ver([x.name for x in S.iterdir()] == ["ricetta lasagne.txt"] and not schede, "torna sul desktop, le altre due restano nel Cestino, e non si chiede niente", (list(S.iterdir()), schede))
ver(any("«ricetta lasagne.txt» spostato in Desktop" in x for x in ricevute) and r.startswith("La ricetta delle lasagne"), "con la ricevuta", (ricevute, r))
butta(S / "ricetta lasagne.txt")
r, ricevute, letto = parla(RICETTA, [[("pc_file_leggi", {"azione": "cerca", "cerca": "ricetta lasagne"})], [("pc_file_cambia", {"azione": "sposta", "file": ["ricetta lasagne.txt"], "cartella": "Cestino", "in": "Desktop"})], "Fatto, è sul desktop."])
ver("NEL CESTINO" in letto[1] and [x.name for x in S.iterdir()] == ["ricetta lasagne.txt"], "la cerca nelle cartelle: sa che e' nel Cestino, e «sposta dal Cestino» la riprende", (letto[1][-500:], list(S.iterdir())))
(S / "appunti.txt").write_text("x")
r, ricevute, letto = parla("riordina il desktop", [[("pc_file_cambia", {"azione": "ripristina", "file": ["lista vecchia"]})], "Fatto."], scelta="no")
ver(len(schede) == 1 and not (S / "lista vecchia.txt").exists(), "se dal Cestino non ha chiesto niente, prima si chiede", schede)
r, ricevute, letto = parla("butta gli appunti che ho sul desktop", [[("pc_file_cambia", {"azione": "sposta", "file": ["appunti.txt"], "cartella": "Desktop", "in": "Cestino"})], "Fatto, è nel cestino."])
ver(len(schede) == 1 and not (S / "appunti.txt").exists() and (Bidone / "files" / "appunti.txt").exists(), "«sposta nel Cestino» e' buttare: si chiede, e va nel Cestino vero", (schede, letto[-1][-300:]))

# ------------------------------------------------------------------ chi parte da solo
FINTE = [{"nome": "Note Verdolini", "comando": "C:/x/NoteVerdolini.exe", "accesa": True, "tutti": False}, {"nome": "Copie di sicurezza", "comando": "copie.exe", "accesa": True, "tutti": False},
         {"nome": "SecurityHealth", "comando": "SecurityHealthSystray.exe", "accesa": True, "tutti": True}, {"nome": "Spotify", "comando": "spotify.exe", "accesa": False, "tutti": False}]
A.voci = lambda: [dict(v) for v in FINTE]


def cambia(v, accesa):
    if v["tutti"]:
        raise PermissionError(5, "Accesso negato")
    next(x for x in FINTE if x["nome"] == v["nome"])["accesa"] = accesa


A._cambia = cambia
AVVIO = "Quando accendo il computer si apre sempre da solo Note Verdolini. Non voglio più che lo faccia."
r, ricevute, letto = parla(AVVIO, [[("pc_impostazioni", {"cosa": "avvio", "valore": "togli Note Verdolini"})], "Fatto: Note Verdolini non parte più da solo, e il programma c'è ancora."])
ver('{"cosa": "avvio", "valore": "togli Note Verdolini"}' in letto[0], "la chiamata pronta e' gia' nella domanda", letto[0][-600:])
ver([v["accesa"] for v in FINTE] == [False, True, True, False] and not schede, "spento quello, e solo quello, senza chiedere", (FINTE, schede))
ver("da adesso non parte da solo" in letto[1] and "Copie di sicurezza" in letto[1] and r.startswith("Fatto"), "riletto dopo, con chi parte ancora", letto[1][-500:])
for valore, dentro in (("", "partono da soli: «Copie di sicurezza», «SecurityHealth». Spenti: «Note Verdolini», «Spotify»"), ("togli Note Verdolini", "Era gia' cosi'"), ("metti note verdolini", "«Note Verdolini» parte da solo"), ("togli Skype", "non c'e' «Skype»"),
                       ("togli SecurityHealth", "NON FATTO: «SecurityHealth» parte ancora"), ("Spotify", "«Spotify» non parte da solo"), ("Spotify: si", "«Spotify» parte da solo"), ("disattiva copie sicurezza dall'avvio", "«Copie di sicurezza» da adesso non parte da solo")):
    t = pc_strumenti.sistema("avvio", valore)["testo"]
    ver(dentro in t, f"avvio, «{valore}»: {dentro[:60]}", t)
r, ricevute, letto = parla("riordina il desktop", [[("pc_impostazioni", {"cosa": "avvio", "valore": "togli Copie di sicurezza"})], "Fatto."])
ver(any("NON FATTO" in x and "si aprono da soli" in x for x in letto), "chi parte da solo non si tocca, se l'utente non ne ha parlato", letto[-1][-300:])
FINTE += [{"nome": "Note Rapide", "comando": "noterapide.exe", "accesa": True, "tutti": False}]
ver("puo' essere" in pc_strumenti.sistema("avvio", "togli note")["testo"], "due che si somigliano: chiede quale")
for detto, voglio in ((AVVIO, "togli Note Verdolini"), ("Non voglio più che Skype parta all'avvio", "togli Skype"), ("Disattiva Teams all'avvio di Windows", "togli Teams"), ("Fai partire Spotify quando accendo il computer", "metti Spotify"),
                      ("Skype opens every time I turn on my computer, stop it", "togli Skype"), ("remove Dropbox from startup", "togli Dropbox"), ("Quali programmi si aprono da soli all'avvio?", '{"cosa": "avvio"}'),
                      ("Quando accendo il computer è lento, che faccio?", ""), ("quando accendo il pc apri Spotify?", None), ("che tempo fa?", "")):
    t = A.pronta(detto)
    ver(voglio is None or (voglio in t if voglio else not t), f"la chiamata pronta: «{detto[:70]}» → {voglio or 'niente'}", t)

# proprio quel programma: per spegnere Teams aveva spento Steam (25/12/2026)
FINTE[:] = [{"nome": n, "comando": f"{n}.exe", "accesa": True, "tutti": False} for n in ("Steam", "OneDrive", "1Password")]
for valore in ("togli Teams", "togli Word", "togli Google Drive"):
    t = pc_strumenti.sistema("avvio", valore)["testo"]
    ver(all(v["accesa"] for v in FINTE) and "Fatto" not in t, f"«{valore}»: non c'e', e non ne spegne un altro", t)

# ------------------------------------------------------------------ due documenti in una richiesta restano due
DUE = "Scrivimi in Word una lettera di sollecito per Mario Rossi e una per Anna Bianchi, mettile nei Documenti"
prima = {x.name for x in DOC.glob("*.docx")}
r, ricevute, letto = parla(DUE, [[("crea_file", {"formato": "word", "titolo": f"Sollecito {chi}", "sezioni": [{"titolo": "", "testo": f"Gentile {chi},\nle ricordo la fattura."}]}) for chi in ("Mario Rossi", "Anna Bianchi")], "Ho messo le due lettere nei Documenti."])
nuovi = {x.name for x in DOC.glob("*.docx")} - prima
ver(len(nuovi) == 2, "due lettere, due file: la seconda prendeva il posto della prima", (nuovi, ricevute, r))
for n in nuovi:
    (DOC / n).unlink()

# ------------------------------------------------------------------ rifiutato non e' fatto
PC.risponde = {"schermo_scrivi_testo": "NON CAMBIATO: nel testo non c'e' «Rossi». Non ho toccato niente."}
PC.finestre = ["invitati.txt - Notepad"]
r, ricevute, letto = parla("Nel blocco note aperto metti Russo al posto di Rossi", [[("pc_scrivi_testo", {"finestra": "invitati.txt - Notepad", "al_posto_di": "Rossi", "testo": "Russo"})], "Fatto: adesso è Russo dappertutto.", "Fatto: adesso è Russo dappertutto."])
ver(not r.startswith("Fatto") and not ricevute, "la parola non c'era: «Fatto» non passa", (r, ricevute))
PC.finestre, PC.risponde = [], {}

# ------------------------------------------------------------------ una parola cambiata nel testo aperto
INVITATI = "Nel blocco note ho aperto la lista degli invitati: metti Russo al posto di Rossi dappertutto e salva."
PC.finestre = ["» Registry Editor", "invitati.txt - Notepad", "Gestionale Verdolini"]
PC.risponde = {"schermo_scrivi_testo": "CAMBIATO e riletto in «invitati.txt - Notepad»: «Rossi» adesso e' «Russo», 3 volte: «Mario Rossi» → «Mario Russo». SALVATO: accanto al nome il segno di «da salvare» non c'e' piu'."}
PRONTA = '{"finestra": "invitati.txt - Notepad", "al_posto_di": "Rossi", "testo": "Russo", "salva": true}'
r, ricevute, letto = parla(INVITATI, [[("pc_scrivi_testo", json.loads(PRONTA))], "Fatto: Rossi adesso è Russo in tutta la lista, e l'ho salvata."])
ver(PRONTA in letto[0], "la chiamata pronta e' gia' nella domanda, con la finestra giusta anche se davanti ce n'e' un'altra", letto[0][-600:])
fatto = [a for n, a in PC.passi if n == "schermo_scrivi_testo"]
ver(len(fatto) == 1 and {k: fatto[0].get(k) for k in ("finestra", "al_posto_di", "testo", "salva")} == json.loads(PRONTA) and not schede, "arriva al PC intera, senza chiedere", (fatto, schede))
ver(r.startswith("Fatto: Rossi adesso è Russo") and "Attenzione" not in r and any("Cambiato «invitati.txt - Notepad», in PC1" in x for x in ricevute), "la risposta resta, con la ricevuta", (r, ricevute))
r, ricevute, letto = parla(INVITATI, [[("pc_scrivi_testo", {"finestra": "invitati.txt - Notepad", "al_posto_di": "Rossi", "testo": "Russo"})], "Fatto."])
ver([a.get("salva") for n, a in PC.passi if n == "schermo_scrivi_testo"] == [True], "aveva detto «e salva»: lo sa il codice anche se l'AI se lo dimentica", PC.passi[-2:])
r, ricevute, letto = parla(INVITATI, ["Ho sostituito Rossi con Russo e salvato.", [("pc_scrivi_testo", json.loads(PRONTA))], "Fatto: adesso è Russo dappertutto."])
ver(PRONTA in letto[1] and r.startswith("Fatto: adesso è Russo"), "detto e non fatto: torna indietro con la chiamata pronta, e la seconda volta lo fa", (letto[1][-500:], r))
PC.versione = "17"
r, ricevute, letto = parla(INVITATI, [[("pc_scrivi_testo", json.loads(PRONTA))], "Non ci riesco."])
ver(not [n for n, _a in PC.passi if n == "schermo_scrivi_testo"] and "ctrl+h" in letto[1], "un Jack vecchio scriverebbe «Russo» in mezzo al testo: li' non parte", (PC.passi[-3:], letto[1][-400:]))
PC.versione = "18"
PC.finestre, PC.risponde = [], {}

# ------------------------------------------------------------------ guardare non e' cambiare
for comando, guarda in (('reg query "HKCU\\Software\\X" /s', True), ("Get-CimInstance Win32_StartupCommand | Select-Object Name, Command", True), ("dir C:\\Users", True), ("tasklist", True), ("cat /etc/hosts | grep x", True), ("systemctl status ssh", True),
                        ('powershell -NoProfile -Command "Get-Process | Where-Object {$_.Name -like \'note*\'}"', True), ('cmd /c "reg query HKCU"', True),
                        ('reg delete "HKCU\\Software\\X" /v Y /f', False), ("Get-Process note | Stop-Process", False), ("dir > elenco.txt", False), ("del a.txt", False), ("Get-Content a.txt | Set-Content b.txt", False), ("systemctl disable ssh", False),
                        ("schtasks /change /tn x /disable", False), ("dir & del a.txt", False)):
    ver(azioni_pc.comando_guarda(comando) is guarda, f"{'guarda soltanto' if guarda else 'cambia qualcosa'}: {comando[:70]}")
LEGGE = [("pc_comando", {"comando": 'reg query "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /s', "perche": "cerca"})]
PC.risponde = {"comando_pc": "Codice di uscita 0 (0.1 s).\n    Note Verdolini    REG_SZ    C:\\x.exe /avvio"}
FINTE[0]["accesa"] = True
for detto in ("Eliminata la voce Note Verdolini: non si aprirà più all'avvio.", "Ho disattivato Note Verdolini dall'avvio automatico."):
    r, ricevute, letto = parla(AVVIO, [LEGGE, detto, detto])
    ver("togli Note Verdolini" in letto[-1] and len(letto) == 3 and "ho solo guardato. Sul computer non ho cambiato niente" in r, f"ha solo letto e dice «{detto[:32]}…»: rimandato una volta, poi l'utente lo sa", (r, letto[-1][-400:]))
ver("Note Verdolini    REG_SZ" in letto[1], "quello che risponde un comando che guarda arriva all'AI (il 25/12/2026 si perdeva per strada)", letto[1][-600:])
r, ricevute, letto = parla(AVVIO, [LEGGE, "Note Verdolini parte dal registro di sistema. Vuoi che lo tolga?", "Note Verdolini parte dal registro di sistema. Vuoi che lo tolga?"])
ver("Attenzione" not in r, "chi racconta che cosa ha visto non ha detto una bugia", r)
r, ricevute, letto = parla(AVVIO, [[("pc_comando", {"comando": 'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v "Note Verdolini" /f', "perche": "toglie"})], "Ho tolto Note Verdolini dall'avvio."])
ver(r.startswith("Ho tolto Note Verdolini") and "Attenzione" not in r, "chi l'ha tolta davvero lo puo' dire", r)
PC.risponde = {}

# ------------------------------------------------------------------ quando l'AI risponde a parole: il primo passo e' gia' scritto
APERTE = ["» Registry Editor", "invitati.txt - Notepad", "Gestionale Verdolini", "Posta - Outlook"]
for detto, aperte, nominato, dentro in ((INVITATI, APERTE, "", '"al_posto_di": "Rossi"'), (AVVIO, APERTE, "", "togli Note Verdolini"), ("Nel gestionale Verdolini segna pagata la fattura 118", APERTE, "", '"porta_davanti": "Gestionale Verdolini"'),
                                        ("Su trattoria-verdolini.it disdici la mia prenotazione: il codice è TV-4790", APERTE, "", "trattoria-verdolini.it"), ("In Magazzino Verdolini aggiungi 12 viti", ["» Desktop"], "Magazzino Verdolini", "Magazzino Verdolini")):
    t = L.primo_passo(detto, aperte, nominato)
    ver(dentro in t, f"primo passo: «{detto[:56]}» → {dentro}", t)

# ------------------------------------------------------------------ un pulsante spento accanto a un elenco
def voce(t, n, **k):
    return {"t": t, "n": n, "p": False, "v": "", "s": "", **k}


GESTIONE = [voce("Edit", "Digita un nome da cercare"), voce("ListItem", "App di avvio", s="scelta"), voce("ListItem", "Processi"), voce("TreeItem", "NoteVerdolini", riga="NoteVerdolini | Verdolini Software | Enabled"),
            voce("TreeItem", "CopieSicurezza", riga="CopieSicurezza | Verdolini | Enabled"), voce("Button", "Disable", s="spento")]


def spento(quale, tutte):
    try:
        elementi._acceso(quale, {"elementi": tutte})
        return ""
    except elementi.Spento as exc:
        return str(exc)


t = spento(GESTIONE[-1], GESTIONE)
ver("Prima clicca la riga giusta" in t and "«NoteVerdolini»" in t and "Digita un nome" not in t and "App di avvio" not in t, "«Disable» spento: prima si sceglie la riga, e gli si dice quali ci sono", t)
t = spento(GESTIONE[-1], [{**x, "s": "scelta"} if x["n"] == "NoteVerdolini" else x for x in GESTIONE])
ver("Prima clicca la riga giusta" not in t and "spento" in t, "con la riga gia' scelta aspetta altro", t)
ALBERO = [voce("TreeItem", "Fornitori", s="scelta"), voce("TreeItem", "Clienti"), voce("DataItem", "118", riga="118 | Bar Verdolini | 40,00"), voce("Button", "Elimina", s="spento")]
ver("«118»" in spento(ALBERO[-1], ALBERO), "la sezione scelta nell'albero di fianco non e' la riga", spento(ALBERO[-1], ALBERO))
ver("Prima clicca la riga giusta" not in spento(voce("Button", "Salva", s="spento"), [*ALBERO, voce("Edit", "Cognome")]) and "«Cognome»" in spento(voce("Button", "Salva", s="spento"), [*ALBERO, voce("Edit", "Cognome")]), "«Salva» aspetta i campi, non una riga")

# ------------------------------------------------------------------ una lettera sola, e la sua cartella
ATTESTATI = ("Dentro Attestati fammi una cartella per ogni persona. Poi, sempre dentro Attestati, fammi un foglio Excel con la persona, il corso e la scadenza, e una lettera in Word per il Centro Verdolini dove chiedo "
             "di rifare i corsi scaduti. La lettera la firmo io, Nadia Ferri.")
for detto, est, si in ((ATTESTATI, ".docx", True), (ATTESTATI, ".xlsx", True), ("Fammi la lettera per il condominio e la lettera per l'amministratore, in Word", ".docx", False),
                       ("Fammi una lettera in Word per Rossi. Poi fammi una lettera in Word per Bianchi", ".docx", False), ("Scrivi una lettera per la banca e un foglio Excel con le rate. Quella lettera deve essere corta", ".docx", True)):
    ver(N.uno_di_questi(detto, est) is si, f"{'ne vuole uno' if si else 'ne vuole più di uno'} ({est}): «{detto[:70]}»")
S = {"richiesta_intera": "Nei Documenti c'è la cartella Attestati, coi corsi. " + ATTESTATI, "pc_utente": True}
ver(N.dove(S, "Fammi un foglio Excel con la persona e la scadenza")[0].endswith("Attestati"), "la cartella detta in un'altra tappa vale anche qui", N.dove(S, "Fammi un foglio Excel con la persona e la scadenza"))
ver(N.dove(S, "Fammi un foglio Excel nella cartella Corsi")[0].endswith("Corsi") and N.dove({}, "Fammi un foglio Excel") == ["Documenti"], "se ne dice un'altra vale quella; se non ne dice, i Documenti")

# ------------------------------------------------------------------ «il codice è TV-4790» non e' programmazione
for detto, si in (("Su trattoria-verdolini.it disdici la mia prenotazione: il codice è TV-4790, il telefono 333 5550164.", True), ("Dov'è il mio pacco? Il codice è VR482913, il sito corriere-verdolini.it.", True),
                  ("Apri il gestionale e metti il codice fiscale nella scheda di Rossi", True), ("Il codice non funziona, correggi il bug in main.py", False), ("Scrivi il codice in Python per ordinare una lista", False), ("apri index.html, il codice è rotto", False)):
    ver(L.e_uso(detto) is si, f"{'un lavoro sul computer' if si else 'programmazione'}: «{detto[:80]}»")
# ---- chi ha riletto, 2/1/2027: «Mi scrivi il prezzo nuovo? In Excel, nel file spese» non ne vuole uno nuovo
for detto, si in (("Mi scrivi il prezzo nuovo del pane, 4 euro? In Excel, nel file spese.", False), ("Fammi una cortesia: nel contratto al posto di Ada ci va Ugo. In Word, nei Documenti.", False), ("Mi fai un favore? In Excel, nel foglio turni, segna Ugo.", False),
                  ("Mi prepari la fattura per i lavori di dicembre? In Word, uguale a quelle di prima", True), ("Mi fai la lista degli invitati? In Excel, nei Documenti.", True), ("Mi scrivi una bella lettera di disdetta? In Word.", True), ("Mi prepari il verbale della riunione? In Word, è quello che c'è nei Documenti.", False)):
    ver(N.da_creare(detto) is si, f"{'un documento nuovo' if si else 'quello che ha già'}: «{detto}»")
ver("quell'" not in N.gli_esistenti("Ho messo le spese in casa, un Excel nei Documenti mi farebbe comodo") and "quell'Excel nei Documenti, c'è" in N.gli_esistenti("Le foto sono in ordine. Sta in elenco murales, un Excel nei Documenti, c'è tutto"), "«mi farebbe comodo» non è un file che c'è")

for t_ in ("I nomi sono scritti in questa foto, un Word sul desktop con l'elenco grazie", "Ho tutto in testa, un file sul desktop con la lista mi basta", "Le ricevute sono in Download, un foglio nei Documenti con i totali"):
    ver(N.gli_esistenti(t_) == t_, f"lo vuole nuovo: {t_}")

# ---- il secondo che ha riletto, 2/1/2027: «sono in ritardo, un Excel nei Documenti» lo vuole nuovo; «In Excel ci sono tutte» parla di quello che c'e'
for t_ in ("Fammi un favore che sono in ritardo, un Excel nei Documenti con le spese di dicembre", "Vorrei una mano, sono in cinque a cena, un Word nei Documenti con il menù e i nomi", "Mi serve per domani che sono in riunione, un Word nei Documenti con il discorso",
           "È tutto in disordine qui, un Word nei Documenti con l'elenco delle cose da fare", "Ho messo i soldi in cassa, un Excel nei Documenti che dica quanto c'è"):
    ver(N.gli_esistenti(t_) == t_, f"ne vuole uno nuovo: {t_[:60]}", N.gli_esistenti(t_))
for t_, si in (("Fammi il conto delle ore. In Excel ci sono tutte", False), ("Mi fai il riepilogo delle spese? In Excel trovi tutto", False), ("mi fai un elenco dei clienti? in Excel ho i nomi", False), ("Fammi un riassunto della relazione. In pdf è troppo lunga da leggere", False), ("Fammi vedere un documento Word che ho sul desktop", False),
               ("Mi fai la fattura per Ugo? In Word", True), ("mi prepari la lista della spesa? In PDF che la stampo", True), ("Mi fai la fattura per Ugo? In Word, uguale a quelle di prima", True), ("Mi scrivi la lettera per il comune? In Word nei Documenti", True), ("Mi fai un elenco dei soci? In Excel con i telefoni", True)):
    ver(N.da_creare(t_) == si, f"{'nuovo' if si else 'parla di uno che c\'e\''}: {t_[:60]}")
ver(L.cartella_chiesta("Crea una presentazione sul desktop publishing") == "" and L.cartella_chiesta("Crea una presentazione sul desktop") == "Desktop", "«desktop publishing» non è la scrivania")

# ---- «mi servono le diapositive, me le prepari tu?»: si fanno con crea_presentazione (2/1/2027: lo strumento non c'era, e l'AI cercava PowerPoint)
from app import lavoro_pc as _LP, nella_cartella as _NC
for t, si in (("Lunedì presento la ricerca e mi servono le diapositive, da far vedere con PowerPoint. Me le prepari tu? Mettile sul desktop.", True), ("Fammi delle diapositive sui vulcani", True), ("mi prepari 6 slide sul bilancio?", True), ("prepara le slide per lunedì", True),
              ("vorrei due diapositive sulla gita", True), ("Create a few slides about bees", True), ("mi servono diapositive per la lezione di domani", True), ("Le diapositive della lezione: riesci a farmele tu?", True),
              ("Fammi un riassunto delle diapositive del corso", False), ("Mi servono le diapositive di biologia, dove le ho messe?", False), ("Stampa le slide", False), ("Dimmi quante diapositive ci sono", False), ("Togli la terza diapositiva", False),
              ("Nelle diapositive c'è un errore, correggilo", False), ("Fammi vedere le diapositive", False), ("Traduci le slide in inglese", False)):
    ver(_NC.le_diapositive(t) is si, f"{'le fa Jack' if si else 'ci sono già'}: {t[:60]}")
_tutti = [{"type": "function", "function": {"name": n, "description": "", "parameters": {}}} for n in ("crea_file", "crea_presentazione", "pc_apri", "pc_file_leggi", "pc_file_cambia", "genera_immagine", "musica", "posta_scrivi", "crea_promemoria", "calendario_crea", "pc_accendi", "pc_guardami", "ricorda_informazione")]
_dati = {x["function"]["name"] for x in _LP.scegli("Mi servono le diapositive per lunedì, me le prepari tu? La ricerca è un Word nei Documenti", _tutti, set())}
ver("crea_presentazione" in _dati, f"lo strumento per le diapositive c'è dalla prima domanda {sorted(_dati)}")

# «…nella cartella fatture: mettila lì anche lei» (2/1/2027)
from app import nella_cartella as _NC
_letti = {"documenti_letti": {"Documenti/fatture/fattura 1-2026.docx": "x", "Documenti/traduzioni dicembre/capitolo 4.docx": "x", "Documenti/accordo.pdf": "x"}}
for _chiede, _dove in (("Mi prepari la fattura? Uguale a quelle di prima, che sono nei Documenti nella cartella fatture: mettila lì anche lei. I testi sono in traduzioni dicembre", "Documenti/fatture"),
                       ("Fammi la fattura di Ines e mettila insieme alle altre, nella cartella fatture", "Documenti/fatture"), ("Fammi la fattura di Ines. Le altre sono nella cartella fatture: salvala con le altre", "Documenti/fatture"),
                       ("Fammi la fattura di Ines. Le vecchie sono nella cartella fatture. Mettila sul desktop", "Desktop"), ("Fammi la fattura di Ines, e mettila lì con le altre", "Documenti")):
    ver(_NC.dove(_letti, _chiede, "")[0] == _dove, f"dove va: «{_chiede[-50:]}»", str(_NC.dove(_letti, _chiede, "")))
ver(_NC.dall_ai({"in": "Documenti/fatture/fattura 17-2026.docx"}) == "Documenti/fatture" and _NC.dall_ai({"in": "Documenti/Casa"}) == "Documenti/Casa" and _NC.dall_ai({"cartella": "Desktop", "in": "x.docx"}) == "Desktop" and _NC.dall_ai({"in": "x.docx"}) == "", "la cartella scritta dall'AI in «in»")

print("TUTTO OK" if all(esiti) else f"CI SONO ERRORI: {esiti.count(False)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
