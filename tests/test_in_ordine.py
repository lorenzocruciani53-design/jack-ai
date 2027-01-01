"""«Mettimi in ordine la cartella» (app/in_ordine.py, 25/12/2026): le regole dalle parole dell'utente, i file col nome che non dice niente letti dentro, nessuno dimenticato.
Con le cartelle vere (finte) di file_pc.py, senza AI."""
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

from app import ai_router as R, cestino, collegamento_pc, documenti, file_pc as F, fine_lavoro, in_ordine as O, pc_strumenti, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1800]}")


# ---------------------------------------------------------------- le regole
S = ("La cartella Segreteria che ho sul desktop è un macello, me la metti in ordine? I certificati medici in una cartella Certificati, le ricevute in Ricevute, le foto in Foto e i verbali in Verbali. "
     "Però tutto quello che riguarda il torneo di Fondi, di qualsiasi tipo sia, lo voglio insieme in Torneo Fondi. E i file che cominciano con 2027 non spostarli, ci sto lavorando. "
     "Se c'è qualcosa che non è niente di tutto questo lascialo lì dov'è.")
ver([r["in"] for r in O.regole(S)] == ["Certificati", "Ricevute", "Foto", "Verbali", "Torneo Fondi"] and [r["tutto"] for r in O.regole(S)] == [False] * 4 + [True] and O._non_toccare(S) == [("comincia", "2027")] and O.vuole(S), "le regole, l'eccezione e quello che non va toccato", O.regole(S))
for frase, cartelle in (
        ("Sort my Downloads folder: put the invoices in a folder called Invoices, the photos in Pictures 2026 and everything else in Other", ["Invoices", "Pictures 2026", "Other"]),
        ("Räum meinen Desktop auf: die Rechnungen in den Ordner Rechnungen, die Fotos in Fotos", ["Rechnungen", "Fotos"]),
        ("Range le dossier Bureau : les factures dans Factures et les photos dans «Photos de famille»", ["Factures", "Photos de famille"]),
        ("Ordena la carpeta Descargas: las facturas en Facturas y las fotos en una carpeta llamada Fotos", ["Facturas", "Fotos"]),
        ("Metti le bollette in \"Casa\", i referti in Salute e il resto in Vario", ["Casa", "Salute", "Vario"]),
        ("dividi i download: i pdf nella cartella PDF Vari, i programmi in Installatori", ["PDF Vari", "Installatori"])):
    ver([r["in"] for r in O.regole(frase)] == cartelle and O.vuole(frase), f"«{frase[:60]}»", [(r["in"], r["parole"], len(r["tipo"]), r["resto"]) for r in O.regole(frase)])
for frase in ("Apri Paint e disegna una casa in mezzo", "Quanto ho speso in Italia?", "Scrivi a Verdolini che arrivo in Piazza Garibaldi", "Metti il volume al 20", "converti relazione.docx in PDF", "sposta contratto.pdf in Documenti", "", None):
    ver(not O.vuole(frase), f"non e' un riordino: «{frase}»", O.regole(frase))
d = O.dividi("Metti in ordine: le fatture in Fatture, le foto della gita in Gita e il resto in Altro", ["fattura 12.pdf", "IMG_1.jpg", "gita al lago.jpg", "nota.txt", "fatture 2025.xlsx"])
ver(d["piano"] == {"Fatture": ["fattura 12.pdf", "fatture 2025.xlsx"], "Gita": ["gita al lago.jpg"], "Altro": ["IMG_1.jpg", "nota.txt"]}, "«le foto della gita» non sono tutte le foto; il resto in Altro", d)
d = O.dividi("Dividi i file: le fatture in Fatture e le foto in Foto", ["foto fattura Rossetti.jpg", "contratto.pdf"])
ver(d["dubbi"] == {} and d["piano"] == {"Fatture": ["foto fattura Rossetti.jpg"]} and d["fuori"] == ["contratto.pdf"] or d["dubbi"], "il nome conta piu' del tipo", d)
d = O.dividi("Metti in ordine: le ricevute in Ricevute e i verbali in Verbali, tranne «verbale 3.docx»", ["verbale 3.docx", "verbale 4.docx", "ricevuta verbale.pdf"])
ver(d["fermi"] == ["verbale 3.docx"] and d["piano"] == {"Verbali": ["verbale 4.docx"]} and d["dubbi"] == {"ricevuta verbale.pdf": ["Ricevute", "Verbali"]}, "tranne uno, e quello che puo' stare in due posti si dice", d)
ver(O._posto("metti le fatture in una cartella Fatture nei Documenti", "Fatture") == "Documenti" and O._posto("le fatture in Fatture e le foto in Foto", "Fatture") == "", "la cartella nuova dove l'ha detto lui")

# ---------------------------------------------------------------- sul computer
BASE = pathlib.Path(tempfile.mkdtemp()).resolve()   # su GitHub il percorso arriva scritto corto (RUNNER~1)
CASA = BASE / "Marta"
SC, DOC = CASA / "Desktop", CASA / "Documenti"
for x in (SC, DOC, CASA / "Download"):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and vere(p)
F._VERE.update(desktop=SC, download=CASA / "Download", documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero


def pdf(*righe):
    return documenti.crea("pdf", righe[0], [{"titolo": "", "testo": "\n".join(righe[1:])}])[1]


VOLUTI = {
    "Certificati": {"certificato Bassi.pdf": None, "cert. medico Longo.pdf": None, "idoneità Marini.pdf": pdf("CERTIFICATO MEDICO", "di idoneità sportiva"), "scan0031.pdf": pdf("CERTIFICATO MEDICO", "Atleta: Testa Bruno")},
    "Ricevute": {"ricevuta 114.pdf": None, "ric. 118 Leone.pdf": None, "scan0032.pdf": pdf("ASSOCIAZIONE SPORTIVA VERDOLINI", "Ricevuta n. 112: quota annuale, 60 euro")},
    "Foto": {"IMG_2044.jpg": None, "squadra 2026.png": None, "cena di Natale.jpg": None}, "Verbali": {"verbale 12 ottobre.txt": b"Si decide di rinnovare le maglie."},
    "Torneo Fondi": {"foto torneo Fondi 1.jpg": None, "ricevuta pullman torneo Fondi.pdf": None, "verbale riunione torneo Fondi.txt": b"Si parte alle 7.", "alberghi.txt": "Alberghi per il torneo di Fondi, 10 e 11 aprile".encode()},
    "": {"2027 certificati da rifare.txt": b"Bassi", "2027 foto tessere.jpg": None, "orari custode.txt": "Il custode c'è dalle 15 alle 21.".encode(), "playlist.txt": b"1. qualcosa di allegro"}}


def prepara():
    import shutil
    shutil.rmtree(SC, ignore_errors=True)
    (SC / "Segreteria").mkdir(parents=True)
    for dentro in VOLUTI.values():
        for n, che in dentro.items():
            (SC / "Segreteria" / n).write_bytes(che or b"x" + n.encode())


chiamate = []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    chiamate.append((azione, dict(a or {})))
    return await asyncio.to_thread(F.esegui, dict(a or {})) if azione == "file_pc" else {"ok": True, "testo": ""}


async def niente(*a, **k):
    return None


collegamento_pc.chiedi, collegamento_pc.consenti, R._al_via = chiedi, niente, niente


def stato(chiesto=S):
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True, "ricevute": [],
            "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": "prj1",
            "chieste": frozenset(), "chieste_pc": frozenset(), "nomi_attivi": set(), "schermo_ok": set()}


def usa(s, strumento, **a):
    r = asyncio.run(R._esegui_file(s, strumento, a))
    s["quaderno"].registra(strumento, a, r)
    fine_lavoro.file(s, a, r)
    return r


def pronte(testo):
    return [json.loads(x) for x in re.findall(r"(?m)^pc_file_cambia (\{.*\})$", testo)]


def com_e():
    fuori = {}
    for p in (SC / "Segreteria").rglob("*"):
        if p.is_file():
            q = p.relative_to(SC / "Segreteria").parts
            fuori.setdefault(q[0] if len(q) > 1 else "", set()).add(q[-1])
    return fuori


prepara(); s = stato()
r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
ver("DIVISI DALL'APP" in r and len(pronte(r)) == 5 and "«orari custode.txt» (dentro: «Il custode" in r and "Non si toccano, l'ha detto l'utente: «2027 certificati" in r, "sotto l'elenco ci sono le chiamate gia' pronte", r[-2500:])
for a in pronte(r):
    usa(s, "pc_file_cambia", **a)
ver(com_e() == {c: set(ff) for c, ff in VOLUTI.items()}, "fatte cosi' come sono, ogni file e' al posto suo", com_e())
ver(not O.manca(s, "Fatto: tutto in ordine.") and not fine_lavoro._in_ordine(s, "Fatto."), "e il controllo finale non dice niente", O.manca(s, "Fatto."))

# l'AI fa di testa sua, come nella prova vera: le cose del torneo nelle altre cartelle, e sei file dimenticati
prepara(); s = stato()
usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
for file, dove in ((["certificato Bassi.pdf", "cert. medico Longo.pdf"], "Certificati"), (["ricevuta 114.pdf", "ricevuta pullman torneo Fondi.pdf"], "Ricevute"), (["IMG_2044.jpg", "squadra 2026.png", "foto torneo Fondi 1.jpg", "2027 foto tessere.jpg"], "Foto"),
                   (["verbale 12 ottobre.txt", "verbale riunione torneo Fondi.txt"], "Verbali")):
    for _volta in range(2):   # la prima volta quelle sbagliate si fermano (in_ordine.prima, 25/12/2026 sera); rifatte uguali passano, e ci pensa il controllo alla fine
        usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Segreteria", file=file, **{"in": f"Desktop/Segreteria/{dove}"})
n = fine_lavoro.manca(s, "Ho messo tutto in ordine. Non c'è altro da spostare.")
ver("Non e' ancora in ordine" in n and "scan0031.pdf" in n and "nella cartella sbagliata" in n and "non li voleva toccati" in n and "in ordine" in s["rimandato"], "«tutto in ordine» non passa: chi resta fuori, chi e' nel posto sbagliato, chi non andava toccato", n[:1500])
for a in pronte(n):
    usa(s, "pc_file_cambia", **a)
ver(com_e() == {c: set(ff) for c, ff in VOLUTI.items()}, "fatte le chiamate del richiamo, e' tutto al posto suo", com_e())
prepara(); s = stato()
usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Segreteria", file=["certificato Bassi.pdf"], **{"in": "Desktop/Segreteria/Certificati"})
ver("Non e' ancora in ordine" in fine_lavoro.manca(s, "Ho spostato i certificati. Vuoi che continui con le ricevute?"), "si ferma a chiedere «vuoi che continui?»: l'ha gia' chiesto")
v = fine_lavoro.la_verita(s, "Tutto in ordine.")
ver("Attenzione: restano da spostare" in v and "«scan0031.pdf»" in v, "se insiste, la verita' la dice il codice", v)

# in Foto c'e' gia' un'altra «IMG_2044.jpg»: quella spostata prende un nome nuovo, ma al suo posto ci e' andata (26/12/2026: «restano da spostare in «Foto»: «IMG_2031.jpg»» in fondo a un lavoro riuscito)
vero_esegui = F.esegui
for quale in ("il programma nuovo", "quello di prima della 21"):
    F.esegui = vero_esegui if quale == "il programma nuovo" else (lambda a: {k: v for k, v in vero_esegui(a).items() if k != "erano"})
    prepara(); s = stato()
    (SC / "Segreteria" / "Foto").mkdir()
    (SC / "Segreteria" / "Foto" / "IMG_2044.jpg").write_bytes(b"un'altra foto")
    r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
    for a in pronte(r):
        usa(s, "pc_file_cambia", **a)
    ver(com_e()["Foto"] == {"IMG_2044.jpg", "IMG_2044 (2).jpg", "squadra 2026.png", "cena di Natale.jpg"}, f"{quale}: due foto con lo stesso nome ci sono tutte e due", com_e())
    ver(not O.manca(s, "Fatto: tutto in ordine.") and fine_lavoro.la_verita(s, "Tutto in ordine.") == "Tutto in ordine.", f"{quale}: e in fondo non dice che ne resta una", (O.manca(s, "Fatto."), fine_lavoro.la_verita(s, "Tutto in ordine.")))
    # e se la mette nel posto sbagliato, per riprenderla serve il nome che ha adesso
    prepara(); s = stato()
    (SC / "Segreteria" / "Verbali").mkdir()
    (SC / "Segreteria" / "Verbali" / "IMG_2044.jpg").write_bytes(b"un'altra foto")
    usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
    for _volta in range(2):
        usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Segreteria", file=["IMG_2044.jpg"], **{"in": "Desktop/Segreteria/Verbali"})
    n = fine_lavoro.manca(s, "Ho messo tutto in ordine.")
    ver("Verbali/IMG_2044 (2).jpg" in n, f"{quale}: nel posto sbagliato, col nome che ha li'", n[:600])
    for a in pronte(n):
        usa(s, "pc_file_cambia", **a)
    ver("IMG_2044 (2).jpg" in com_e()["Foto"] and com_e()["Verbali"] == {"IMG_2044.jpg", "verbale 12 ottobre.txt"} and not O.manca(s, "Fatto."), f"{quale}: rimessa a posto, e quella che c'era non si e' mossa", (com_e(), O.manca(s, "Fatto.")))
F.esegui = vero_esegui

# senza regole le cartelle le decide lei: basta che dica che cosa resta fuori
prepara(); s = stato("Mettimi in ordine la cartella Segreteria che ho sul desktop")
r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
ver("DIVISI" not in r, "senza regole l'app non divide niente", r[-300:])
usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Segreteria", file=["IMG_2044.jpg", "squadra 2026.png", "cena di Natale.jpg", "foto torneo Fondi 1.jpg"], **{"in": "Desktop/Segreteria/Foto"})
ver("restano fuori" in O.manca(s, "Ho messo in ordine la cartella.") and not O.manca(s, "Ho messo le foto in Foto; gli altri sono rimasti dov'erano."), "quello che resta fuori va detto", O.manca(s, "Ho messo in ordine la cartella."))
s = stato("Dimmi che cosa c'è nella cartella Segreteria sul desktop")
n = len(chiamate)
r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
ver("in_ordine" not in s and len(chiamate) == n + 1, "un elenco e basta resta un elenco", r[:200])

# «fai un file dentro la cartella Cartellini»: e' una cosa da scrivere, non file da spostare. L'app proponeva di metterci l'elenco delle opere (26/12/2026)
MOSTRA = ("Per la mostra mi servono i cartellini da mettere sotto i quadri. L'elenco delle opere è opere.xlsx, nella cartella Mostra dei Documenti. Per ogni opera fai un file di testo dentro la cartella Cartellini, che è già lì, "
          "con il titolo come nome del file. Se manca qualcosa scrivi il titolo in un file mancanti.txt, nella cartella Mostra.")
ver(not O.regole(MOSTRA) and not O.vuole(MOSTRA), "«fai un file dentro la cartella X» non vuol dire dividere", O.regole(MOSTRA))
for detto in ("Scrivimi un riassunto e mettilo nella cartella Viaggi, poi crea un elenco.txt nella cartella Lavoro", "Make a list and write it in a file in the Reports folder; create a summary.docx in the folder Archive", "Il listino è prezzi.xlsx, nella cartella Negozio: dimmi quanto costa il pane"):
    ver(len(O.regole(detto)) < 2, f"non divide: «{detto[:60]}»", O.regole(detto))
ver([r["in"] for r in O.regole("Dividi i file: i verbali in Verbali, le ricevute in Ricevute e crea una cartella Foto con le immagini")] == ["Verbali", "Ricevute", "Foto"], "e le regole vere restano", O.regole("Dividi i file: i verbali in Verbali, le ricevute in Ricevute e crea una cartella Foto con le immagini"))

t0 = time.time()
for lungo in ("in Aaa " * 4000, "in una cartella " * 4000, "A" * 60000, "metti " * 9000, "«" * 9000, "non " * 9000 + "spostare", "le foto in Foto " * 2000, "ha a che fare con " * 3000):
    O.regole(lungo), O._non_toccare(lungo), O.vuole(lungo), O._posto(lungo, "Foto")
ver(time.time() - t0 < 6, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
for detto, voluti in (("Cartella Traduzioni: separa i consegnati da quelli in corso. Quelli in corso lasciali tutti insieme in In corso.", ["In corso"]), ("metti le fatture in In arrivo e le foto in Foto", ["In arrivo", "Foto"]),
                      ("metti le bozze in Da rivedere", ["Da rivedere"]), ("sposta le ricevute in Da pagare e i contratti in Firmati", ["Da pagare", "Firmati"]), ("Metti le foto in In famiglia sul desktop", ["In famiglia"]),
                      ("metti i verbali nella cartella Non ancora letti", ["Non ancora letti"]), ("metti le foto in Foto", ["Foto"])):
    ver([r["in"] for r in O.regole(detto)] == voluti, f"il nome della cartella e' intero: «{detto[-46:]}»", O.regole(detto))
for detto in ("metti i lavori a metà in Cose da finire e le foto in Foto", "le ricevute in Spese di casa, le foto in Foto", "put the trips in Photos of trips and the rest in Other"):
    ver(not O.capite(detto), f"il nome e' piu' lungo, e non si sa quanto: «{detto}»", O.regole(detto))
for detto in ("metti le foto in Foto e i pdf in Carte per favore", "metti le foto in Foto in ordine di data e i pdf in Carte", "metti le ricevute in Ricevute e le foto in Foto da adesso"):
    ver(O.capite(detto), f"questi nomi sono finiti: «{detto}»", O.regole(detto))
t0 = time.time()
O.dividi(S, [f"documento {i} torneo.pdf" for i in range(3000)], {})
ver(time.time() - t0 < 3, "tremila file si dividono in un attimo", f"{time.time() - t0:.1f} s")

# ---------------------------------------------------------------- quello che non si capisce fino in fondo: l'app non fa niente da sola (27/12/2026)
ROBA = "Nella cartella Roba, sul desktop, metti "
DUE = ROBA + "i PDF in Carte e le foto in Foto"
CARTE = ["fattura luce.pdf", "fattura gas.pdf", "contratto affitto.pdf", "mare.jpg"]
# una cosa da lasciare, detta in un modo che qui non si sa leggere: le fatture finivano in Carte con gli altri PDF
for coda in (". Le fatture però no.", ", ma senza le fatture.", ". Le fatture lasciamole lì.", ", ma non le fatture.", ". Escludi le fatture.", ". Le fatture per ora no.", ". Le fatture mi servono lì.", ". Le fatture tienile fuori.", ". Le fatture devono rimanere sul desktop."):
    ver(not O.capite(DUE + coda), f"un'eccezione che non si sa leggere: «{coda}»", O.regole(DUE + coda))
for coda in (", tranne le fatture.", ". Le fatture lasciale dove sono.", ". Non mi toccare le fatture."):
    d = O.dividi(DUE + coda, CARTE, {}, "Desktop/Roba")
    ver(O.capite(DUE + coda) and d["fermi"] == CARTE[:2] and d["piano"] == {"Carte": ["contratto affitto.pdf"], "Foto": ["mare.jpg"]}, f"quelle che si leggono restano come prima: «{coda}»", d)
for coda in (".", " per favore.", ", ma non le rinominare.", ", ma non le ho ancora guardate.", ", senza fretta.", ". Se un file non sai dove va lascialo lì.", ". Le fatture però no: quelle mettile in Fatture.", ". Lasciamo perdere i video.", ", sempre dentro Falegnameria."):
    ver(O.capite(DUE + coda), f"qui non c'e' niente da lasciare: «{coda}»", O.regole(DUE + coda))
for detto in ("Metti le foto in Foto, i PDF in Carte e i fogli Excel in Conti.", "Metti la fattura Bellini in Pagate.", "Le fatture in Fatture, ma solo quelle del 2025."):
    ver(O.capite(detto) and O.regole(detto), f"le richieste semplici si capiscono: «{detto}»", O.regole(detto))

# «anzi no, in Immagini»: si corregge. «In Giappone in Viaggi»: due posti di fila, e il primo e' quello di cui parla. «Quelli da rifare per conto loro»: non dice in che cartella
for detto in ("le foto in Foto, anzi no, in Immagini, e i PDF in Carte.", "le foto in Foto, no aspetta, in Immagini, e i PDF in Carte.", "le foto in Foto, volevo dire in Immagini, e i PDF in Carte.",
              "le foto del viaggio in Giappone in Viaggi e i PDF in Carte.", "i preventivi che ho mandato in Comune in Pratiche e le foto in Foto.", "le foto della gita in Toscana in Gite e i PDF in Carte.",
              "i preventivi in Preventivi e le foto in Foto, quelli da rifare per conto loro.", "i preventivi in Preventivi e le foto in Foto, quelli da rifare a parte.", "i preventivi in Preventivi e le foto in Foto, quelli da rifare separati.",
              "i preventivi in Preventivi e le foto in Foto. Quelli da rifare tienili per conto loro.", "le fatture del 2024 in 2024 e le foto in Foto.", "le immagini di WhatsApp in WhatsApp e i PDF in Carte.", "le foto di marzo in Marzo e i PDF in Carte."):
    ver(not O.capite(ROBA + detto), f"non si e' capita fino in fondo: «{detto}»", O.regole(ROBA + detto))
ver(not O.capite("Le foto che ho fatto in Grecia mettile in Vacanze e i PDF in Carte."), "«fatte in Grecia mettile in Vacanze»: la cartella e' una sola", O.regole("Le foto che ho fatto in Grecia mettile in Vacanze e i PDF in Carte."))
for detto in ("le foto in Foto e i PDF in Carte, anzitutto.", "le foto in Foto, i PDF in Carte e i fogli Excel in Conti, sempre dentro Falegnameria.", "le foto in Foto e i PDF in Carte, nella cartella Clienti sul desktop.", "le foto in Foto in ordine di data e i pdf in Carte",
              "i preventivi in Preventivi e le foto in Foto. Quelli da rifare li voglio per conto loro in Da rifare.", "i preventivi in Preventivi, quelli da rifare in Da rifare, per conto loro.", "le foto in Foto separate, i video in Video.",
              "i preventivi in Preventivi e le foto in Foto, a parte le foto del cantiere.", "i preventivi in Preventivi e le foto in Foto. Quelli da rifare lasciali lì."):
    ver(O.capite(ROBA + detto), f"questa si capisce, come prima: «{detto}»", O.regole(ROBA + detto))
ver(O.capite("Le foto che sono in Download mettile in Foto e i PDF in Carte.") and O.capite("Le foto che ho fatto nel 2024 mettile in Vacanze e i PDF in Carte."), "«che sono in Download», «fatte nel 2024»: non sono cartelle da fare")

# «Puoi mettere le foto in Foto e tutto il resto in Varie?»: si cercavano le foto con scritto «puoi», e finivano tutte nel resto
VARI = ["bolletta.pdf", "contratto.pdf", "mare.jpg", "montagna.jpg", "note.txt"]
for davanti in ("Puoi mettere", "Potresti mettere", "Devi mettere", "Riesci a mettere", "Adesso metti", "Ciao, metti", "Jack, metti", "Senti, mi metti", "Buongiorno, mettimi", "Vorrei che mettessi", "Mi metteresti", "Quando hai un minuto sposta", "Se riesci sposta",
                "Can you put", "Metti", "Per favore metti"):
    d = O.dividi(f"{davanti} le foto in Foto e tutto il resto in Varie. La cartella è Roba, sul desktop.", VARI, {}, "Desktop/Roba")
    ver(d["piano"] == {"Foto": ["mare.jpg", "montagna.jpg"], "Varie": ["bolletta.pdf", "contratto.pdf", "note.txt"]}, f"«{davanti} le foto in Foto e tutto il resto in Varie»", d["piano"])
for detto, voluta in (("Le foto le puoi mettere in Foto e i PDF in Carte.", []), ("Le foto di Jack in Jack e i PDF in Carte.", ["jack"]), ("Le foto del mare puoi metterle in Mare, i PDF in Carte.", ["mare"]), ("Fatture e contratti metti tutto in Carte e le foto in Foto.", ["fattur", "contratt"])):
    ver(O.regole(detto)[0]["parole"] == voluta, f"quello che sta prima del verbo, se e' la cosa, resta: «{detto}»", O.regole(detto))
ver(O.regole("Se trovi dei doppioni sposta le foto in Foto e i PDF in Carte.")[0]["parole"], "una condizione non si butta via: non sono tutte le foto", O.regole("Se trovi dei doppioni sposta le foto in Foto e i PDF in Carte."))

# «Metti i PDF in PDF e le foto in Foto»: i PDF finivano in Foto con le foto
MISTI = ["bolletta.pdf", "mare.jpg", "conti.xlsx", "archivio.zip", "lettera.docx"]
for detto, voluto in (("i PDF in PDF e le foto in Foto.", {"PDF": ["bolletta.pdf"], "Foto": ["mare.jpg"]}), ("i documenti Word in Word, le foto in Foto e tutto il resto in Varie.", {"Word": ["lettera.docx"], "Foto": ["mare.jpg"], "Varie": ["bolletta.pdf", "conti.xlsx", "archivio.zip"]}),
                      ("i file Excel in Excel e i PDF in Carte.", {"Excel": ["conti.xlsx"], "Carte": ["bolletta.pdf"]}), ("gli zip in Zip e le foto in Foto.", {"Zip": ["archivio.zip"], "Foto": ["mare.jpg"]}),
                      ("le foto in Foto e i PDF in PDF, nella cartella Clienti sul desktop.", {"Foto": ["mare.jpg"], "PDF": ["bolletta.pdf"]})):
    d = O.dividi(ROBA + detto, MISTI, {}, "Desktop/Roba")
    ver(d["piano"] == voluto and O.capite(ROBA + detto), f"una cartella col nome del tipo: «{detto}»", d["piano"])
for detto, voluti in (("converti relazione.docx in PDF", []), ("Converti i documenti Word in PDF e mettili in Carte.", ["Carte"]), ("Salva i PDF in PDF e le foto in Foto.", ["Foto"]), ("Le scansioni in PDF mettile in Scansioni e le foto in Foto.", ["Scansioni", "Foto"]),
                      ("Le foto in JPG vanno in Foto e quelle in PNG in Grafica.", ["Foto", "Grafica"]), ("Metti le ricevute in Ricevute, anche quelle vecchie, e le bolle in Bolle, anche quelle in PDF.", ["Ricevute", "Bolle"]), ("Fammi una lettera in Word e mettila in Lettere.", []),
                      ("Le foto in PNG che ho ritoccato mettile in Grafica e i PDF in Carte.", ["Grafica", "Carte"])):
    ver([r["in"] for r in O.regole(detto)] == voluti and O.capite(detto), f"un formato non e' una cartella: «{detto}»", O.regole(detto))
ver("png" in O.regole("Le foto in PNG che ho ritoccato mettile in Grafica e i PDF in Carte.")[0]["tipo"], "e quelle in PNG restano immagini: non «tutto quello che ha ritoccato»", O.regole("Le foto in PNG che ho ritoccato mettile in Grafica e i PDF in Carte."))

# «i file di testo in Carte»: sono i txt. Si cercava «testo» nei nomi, e restavano dov'erano
TESTI = ["appunti.txt", "lista spesa.txt", "mare.jpg", "relazione.docx"]
for detto in ("Metti i file di testo in Carte e le foto in Foto.", "Metti i documenti di testo in Carte e le foto in Foto.", "Le foto in Foto e i file di testo in Carte.", "Metti i txt in Carte e le foto in Foto."):
    ver(O.dividi(detto, TESTI, {}, "Desktop/Roba")["piano"] == {"Carte": ["appunti.txt", "lista spesa.txt"], "Foto": ["mare.jpg"]}, f"i file di testo sono i txt: «{detto}»", O.dividi(detto, TESTI, {}, "Desktop/Roba")["piano"])
ver(O.regole("Metti i testi delle canzoni in Testi e le foto in Foto.")[0]["parole"] == ["test"], "«i testi delle canzoni» non sono i txt", O.regole("Metti i testi delle canzoni in Testi e le foto in Foto."))

# dall'inizio alla fine: con un'eccezione che non si legge niente chiamate pronte, l'AI non viene fermata e quelli rimasti fuori non li sposta l'app
from app import divisa_dall_app  # noqa: E402

for coda, capita in (("Le ricevute però no.", False), ("Le ricevute lasciale dove sono.", True)):
    prepara(); s = stato("Nella cartella Segreteria, sul desktop, metti i PDF in Carte e le foto in Foto. " + coda)
    s["nomi_attivi"] = {"pc_file_leggi", "pc_file_cambia"}
    r = usa(s, "pc_file_leggi", azione="elenca", cartella="Desktop/Segreteria")
    o = s.get("in_ordine") or {}
    ver(("DIVISI DALL'APP" in r) == capita == bool(pronte(r)) == bool(o.get("con_regole")) == bool(o.get("sicuri")), f"«{coda}»: le chiamate pronte ci sono solo se si e' capita", (r[-900:], {k: o.get(k) for k in ("con_regole", "sicuri", "fermi")}))
    if capita:
        ver("ricevuta 114.pdf" in o["fermi"] and "ricevuta 114.pdf" not in o["sicuri"], f"«{coda}»: le ricevute non si toccano", o["fermi"])
        continue
    ver(not divisa_dall_app.adesso(s), f"«{coda}»: l'app non sposta niente da sola", divisa_dall_app.adesso(s))
    r = usa(s, "pc_file_cambia", azione="sposta", cartella="Desktop/Segreteria", file=["IMG_2044.jpg", "squadra 2026.png"], **{"in": "Desktop/Segreteria/Immagini"})
    ver("NON SPOSTATO" not in r and (SC / "Segreteria" / "Immagini" / "IMG_2044.jpg").exists(), f"«{coda}»: l'AI che fa in un altro modo non viene fermata", r[:600])
    ver(not O.da_rimettere(s) and (SC / "Segreteria" / "ricevuta 114.pdf").exists(), f"«{coda}»: e quelli rimasti fuori non li sposta l'app", O.da_rimettere(s))

# ---- nel dubbio non sposta l'app, e le richieste chiare restano chiare (27/12/2026)
from app import la_vuole_adesso as _LA  # noqa: E402
def _da_sola(t):  # noqa: E302
    return bool(O.regole(t)) and bool(O.capite(t)) and _LA.la_ordina(t) and not _LA.vuole_vederla_prima(t) and _LA.divide(t)
_K = "Nella cartella Magazzino, sul desktop, metti le foto in Foto e i PDF in Carte"
for coda, si in ((".", True), (". Il foglio Excel lascialo li'.", True), (", tranne le bollette.", True), (", che da solo non ci riesco.", True), (". Non serve che mi chiedi niente.", True),
                 (", le bollette no.", False), (". Ah no, lascia perdere.", False), (", ma aspetta che finisco la chiamata.", False), (". Le bollette sono da tenere fuori.", False), (". Le bollette pero' mi servono dove stanno.", False)):
    ver(_da_sola(_K + coda) == si, f"{'la fa l app' if si else 'non la fa l app'}: «…{coda}»")
_730 = ("Nei Documenti ho la cartella Carte 730, e le ricevute andrebbero divise, sempre li' dentro. Le spese mediche in una cartella Salute, il mutuo in Casa. Pero' quelle intestate a mio marito tienimele da parte, "
        "tutte in una cartella Tommaso, che lui il 730 se lo fa per conto suo.")
ver(O.capite(_730) and O.capite("Nella cartella Maglia metti gli schemi in Schemi e le foto in Foto. Le cose da neonato le voglio per conto loro, perche' le devo far vedere: quelle mettile tutte in una cartella Neonato."),
    "«da parte, tutte in una cartella Tommaso», «per conto suo»: dove vanno l'ha detto")

for chiede, dove in (("I temi sono nella cartella Temi, nei Download. Rinominali con cognome e nome. Il vecchio spostalo nella cartella Temi/Vecchi.", ["Temi/Vecchi"]), ("Le bollette di casa stanno tutte nella cartella Bollette. Metti i pdf del gas in Gas", ["Gas"]), ("Le foto del mare le ho nella cartella Mare", []),
                     ("I verbali vanno nella cartella Verbali", ["Verbali"]), ("Metti le foto nella cartella Mare", ["Mare"]), ("Sposta i verbali che sono nei Download nella cartella Verbali", ["Verbali"])):
    ver([r["in"] for r in O.regole(chiede)] == dove, "dove stanno non e' dove vanno", (chiede, O.regole(chiede)))
for chiede, da, dove in (("Il vecchio spostalo nella cartella Temi/Vecchi.", "Download/Temi", "Download/Temi/Vecchi"), ("Sposta i contratti in Documenti/Contratti", "Download", "Documenti/Contratti"), ("Metti i PDF in Lavoro/Fatture 2026", "Desktop", "Desktop/Lavoro/Fatture 2026"),
                         ("Metti i PDF nella cartella Fatture", "Download", "Download/Fatture")):
    suoi = [O._arrivo(chiede, da, r["in"]) for r in O.regole(chiede)]
    ver(suoi == [dove], "una cartella dentro a un'altra", (chiede, suoi))
print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
