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

from app import ai_router as R, cambi_di_parole as C, cestino, collegamento_pc, file_pc as F, pc_strumenti, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1200]}")


BASE = pathlib.Path(tempfile.mkdtemp())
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
            "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "19", "sistema": "Windows"}],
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
inizio = time.time()
for x in ("2 euro " * 20000, "aumenta " * 20000, "piu " * 40000, "a" * 100000, "cambia «" * 20000):
    C.numeri(x, {"cerca": "a" * 5000, "testo": "b" * 5000, "file": ["x.xlsx"]})
C.al_contrario({"ultimo_cambio": ("x", "a", "b")}, "cambia_testo", {"file": None, "cerca": 3, "testo": ["b"]})
ver(time.time() - inizio < 1.0, "testi enormi: in un attimo", round(time.time() - inizio, 2))

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
