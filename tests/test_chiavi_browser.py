"""Le chiavi copiate da un sito (app/pc_browser.py): Jack non le legge mai, nemmeno tagliate, e niente si blocca con testi strani."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import insieme, pc_browser as b  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


FINTA = "zz9" + "Qw7e" * 8
b._COPIATI["A"] = {"testo": FINTA, "da": "a.it", "quando": time.time()}
r = b._senza_copiati(f"prima {FINTA} e tagliata {FINTA[:14]}… fine")
ver("zz9" not in r and r.count("(la chiave copiata)") == 2 and r.endswith("… fine"), "intera o tagliata, non si vede", r)
b._COPIATI["A"] = {"testo": "la chiave copiata", "da": "a.it", "quando": time.time()}
ver(b._senza_copiati("x la chiave copiata y") == "x (la chiave copiata) y", "un testo uguale al segnaposto non gira all'infinito")
b._COPIATI["A"]["quando"] -= b._COPIA_VALE + 1
b._senza_copiati("x")
ver("A" not in b._COPIATI, "dopo un po' si dimentica")
nota = "sk" + "-prova-" + "a1B2" * 8
ver(nota not in b._senza_copiati(f"Chiave: {nota}"), "una chiave che si riconosce non si legge nemmeno prima di copiarla")
ver(b._senza_copiati("https://a.it/pk-guida-completa-2025-per-iniziare") == "https://a.it/pk-guida-completa-2025-per-iniziare", "un indirizzo resta intero")
for nome, si in (("Copia chiave", True), ("Copy", True), ("Kopieren", True), ("コピー", True), ("Invia", False), ("Elimina", False)):
    ver(bool(b._COPIA_NOME.search(nome)) == si, f"«{nome}»: {'si copia' if si else 'non e un pulsante Copia'}")
m = {"vista": {"url": "https://a.it/x"}}
try:
    insieme.ADESSO.set(insieme.Chi(chat="B"))
    b._incolla(m, {"confermato": True, "destinazione": "a.it"})
    ver(False, "un'altra chat non ha niente da incollare")
except b.ErroreBrowser as exc:
    ver("niente di copiato" in str(exc), "un'altra chat non ha niente da incollare", exc)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
