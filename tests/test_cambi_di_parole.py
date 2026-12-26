"""Un cambio di parole sbagliato si rimette com'era, non al contrario; e un prezzo non si aumenta cambiando le parole accanto (app/cambi_di_parole.py, 25/12/2026).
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

from app import ai_router as R, cambi_di_parole as C, cestino, collegamento_pc, elenco_visto as V, file_pc as F, pc_strumenti, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1200]}")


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


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    return pc_strumenti.esegui(azione, dict(a or {}))


async def si(*a, **k):
    return ""


async def niente(*a, **k):
    return None

collegamento_pc.chiedi, R._autorizza, R._conferma_messaggio, R._al_via, collegamento_pc.consenti = chiedi, si, si, niente, niente


def stato(chiesto):
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [{"role": "user", "content": chiesto}], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto,
            "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}],
            "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset({"file"}), "nomi_attivi": "pc_file_cambia", "ricevute": [], "comincia": time.time()}


def usa(s, **a):
    return asyncio.run(R._esegui_file(s, "pc_file_cambia", a))


LISTA = "Torte intere: torta di mele\nTorte intere: torta caprese (senza glutine)\nTorte intere: millefoglie\nPane senza glutine\nPane di segale\n"
p = SC / "listino.txt"
p.write_text(LISTA, encoding="utf-8")
s = stato("Nel file listino.txt sul desktop sostituisci «Torte intere» con «Torte grandi»")
r = usa(s, azione="cambia_testo", file=["Desktop/listino.txt"], cerca="Torte intere", testo="senza glutine")
ver(p.read_text(encoding="utf-8").count("senza glutine") == 5, "un cambio sbagliato fatto dall'AI", r)
r = usa(s, azione="cambia_testo", file=["listino.txt"], cerca="senza glutine", testo="Torte intere")
ver(p.read_text(encoding="utf-8") == LISTA and "contrario" in r, "il cambio opposto rimette il file com'era: le due «senza glutine» che c'erano restano", (r, p.read_text(encoding="utf-8")))
r = usa(s, azione="cambia_testo", file=["Desktop/listino.txt"], cerca="Torte intere", testo="Torte grandi")
ver(p.read_text(encoding="utf-8") == LISTA.replace("Torte intere", "Torte grandi") and r.startswith("PC1:"), "e poi quello giusto si fa", r)
r = usa(s, azione="cambia_testo", file=["Desktop/listino.txt"], cerca="Pane di segale", testo="Pane nero")
r = usa(s, azione="cambia_testo", file=["Desktop/listino.txt"], cerca="Torte grandi", testo="Torte intere")
ver("contrario" not in r and "Pane nero" in p.read_text(encoding="utf-8"), "con un altro cambio in mezzo non si torna indietro da soli", r)

# ---- i numeri
p.write_text(LISTA, encoding="utf-8")
T = "listino.xlsx, sul desktop. Le torte intere costano 2 euro in più, tranne quelle senza glutine. Aggiorna i prezzi, il resto non cambia."
r = usa(stato(T), azione="cambia_testo", file=["Desktop/listino.xlsx"], cerca="Torte intere", testo="senza glutine")
ver(r.startswith("NON CAMBIATO") and "pc_foglio" in r and "2 euro in più" in r, "«2 euro in piu'»: le parole non si toccano, e si dice come si fa in un foglio", r)
r = usa(stato("In listino.txt aumenta tutti i prezzi del 10%"), azione="cambia_testo", file=["Desktop/listino.txt"], cerca="Torte intere", testo="Torte intere +")
ver(r.startswith("NON CAMBIATO") and "uno per uno" in r and p.read_text(encoding="utf-8") == LISTA, "in un file di testo: i numeri uno per uno", r)
for detta, cerca, testo, va in (
        ("Le torte costano 2 euro in più", "12 €", "14 €", True), ("aumenta i prezzi del 10% e cambia «Listino estivo» in «Listino invernale»", "Listino estivo", "Listino invernale", True),
        ("cambia estate in inverno e alza i prezzi di 2 euro", "estate", "inverno", True), ("sostituisci Rossi con Verdi, e poi abbassa la quota di 5 euro", "Rossi", "Verdi", True),
        ("Raise all prices by 5%", "Cakes", "Cakes new", False), ("Erhöhe alle Preise um 5 Prozent", "Kuchen", "Torte", False), ("Baisse les prix de 3 euros", "gâteau", "tarte", False),
        ("Sconta tutto del 20 per cento", "Listino", "Listino scontato", False), ("Cambia il nome del cliente nella lettera", "Rossi", "Verdi", True), ("il punto 3 della lettera è sbagliato, correggilo", "domani", "ieri", True),
        ("Il treno parte alle 10: correggi la lettera", "domani", "ieri", True), (None, "a", "b", True)):
    no = C.numeri(detta, {"cerca": cerca, "testo": testo, "file": ["x.txt"]})
    ver((no == "") == va, f"«{str(detta)[:60]}»: {'si cambia' if va else 'non sono parole'}", no)
# ---- «metti X invece di Y», in un campo che si vede
for detta, coppia in (
        ("devono arrivare venerdì 22 e non mercoledì 20, e nel bigliettino metti Buon compleanno Pina invece di Auguri Pina. il resto lascialo così", ("Auguri Pina", "Buon compleanno Pina")),
        ("al posto di Rossi scrivi Bianchi", ("Rossi", "Bianchi")), ("Invece di «Ciao» metti «Salve»", ("Ciao", "Salve")), ("cambia «rosso» in «viola» nel file", ("rosso", "viola")), ("sostituisci \"pranzo\" con \"cena\".", ("pranzo", "cena")),
        ("write Good evening instead of Good morning", ("Good morning", "Good evening")), ("schreib Guten Abend statt Guten Morgen.", ("Guten Morgen", "Guten Abend")), ("mets Bonsoir au lieu de Bonjour", ("Bonjour", "Bonsoir")),
        ("pon Buenas noches en lugar de Buenos días", ("Buenos días", "Buenas noches")), ("ersetze „Montag“ durch Dienstag", ("Montag", "Dienstag")), ("nel telefono metti 333 5550142 invece di 333 5550101 e salva", ("333 5550101", "333 5550142")),
        ("metti le foto nella cartella Mare", None), ("cambia il telefono in 333 5550142", None), ("vorrei il 43 invece del 42", None), ("", None), (None, None)):
    ver(C.coppie(detta) == ([coppia] if coppia else []), f"«{str(detta)[-60:]}»: {coppia or 'niente da cambiare'}", C.coppie(detta))


def davanti(*campi, dove="browser"):
    s = {"pc_id": "p1", "sul_pc": True}
    V.segna(s, "p1", "browser_apri" if dove == "browser" else "schermo_elementi", {"mano": 1} if dove == "browser" else {},
            {"ok": True, "testo": ("Browser di Jack, mano 1: «Ordine» (https://petali.test/):\n" if dove == "browser" else "Adesso, finestra «Rubrica» (usa questi numeri con pc_clicca_elemento):\n") + "\n".join(f"{i}. {c}" for i, c in enumerate(campi, 1))})
    return s


BIGLIETTO = "metti Buon compleanno Pina invece di Auguri Pina"
s = davanti("campo di testo: Destinatario (contiene «Pina»)", "area di testo: Testo del biglietto (contiene «Auguri Pina, da tutti noi»)", "pulsante: Salva")
r = C.nel_campo(s, "pc_browser_apri", {"mano": 1}, BIGLIETTO)
ver(r.count("pc_browser_scrivi {") == 1 and '"nome": "Testo del biglietto"' in r and "Buon compleanno Pina, da tutti noi" in r and '"sostituisci": true' in r and "Destinatario" not in r, "nel campo giusto, col resto del testo com'era", r)
ver(C.nel_campo(s, "pc_browser_leggi", {"mano": 1}, BIGLIETTO) == "", "una volta sola per campo")
ver(C.nel_campo(davanti("area di testo: Biglietto (contiene «Tanti auguri Pinaccia»)"), "pc_browser_apri", {"mano": 1}, BIGLIETTO) == "", "«Auguri Pinaccia» non e' «Auguri Pina»")
ver(C.nel_campo(davanti("area di testo: Biglietto (contiene «Auguri Pina»)"), "pc_browser_scrivi", {"mano": 1}, BIGLIETTO) == "" and C.nel_campo(davanti("link: Auguri Pina"), "pc_browser_apri", {"mano": 1}, BIGLIETTO) == "", "mentre scrive, o se non e' un campo: zitto")
r = C.nel_campo(davanti("campo di testo: Telefono (contiene «333 5550101»)", dove="schermo"), "pc_elementi", {}, "metti 333 5550142 invece di 333 5550101 e salva")
ver("pc_scrivi_testo {" in r and '"testo": "333 5550142"' in r, "in un programma: con lo strumento dei programmi", r)

inizio = time.time()
for x in ("metti a invece di b " * 4000, "invece di " * 9000, "cambia «" * 9000, "metti " * 15000, "a invece di " * 9000):
    C.coppie(x), C.nel_campo(davanti("campo di testo: Nota (contiene «b»)"), "pc_browser_apri", {"mano": 1}, x)
ver(time.time() - inizio < 1.5, "richieste enormi: in un attimo", round(time.time() - inizio, 2))
inizio = time.time()
for x in ("2 euro " * 20000, "aumenta " * 20000, "piu " * 40000, "a" * 100000, "cambia «" * 20000):
    C.numeri(x, {"cerca": "a" * 5000, "testo": "b" * 5000, "file": ["x.xlsx"]})
C.al_contrario({"ultimo_cambio": ("x", "a", "b")}, "cambia_testo", {"file": None, "cerca": 3, "testo": ["b"]})
ver(time.time() - inizio < 1.0, "testi enormi: in un attimo", round(time.time() - inizio, 2))

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
