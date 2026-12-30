"""Il PDF di preventivi e fatture del Team (team_fatture.crea_pdf) scrive i segni comuni con il piu' vicino
(→ diventa ->, ✓ diventa v, Ł diventa L, ř diventa r) invece di «?», e si accorge delle lettere di un altro
alfabeto che non sa scrivere (le conta nel log, senza scriverle)."""
import contextlib
import io
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))

from app import team, team_fatture as F, team_schede as S, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


users.registra("capo", "capo@esempio.it", "password123", confermata=True)
AZIENDA = {"ragione_sociale": "Rossi Impianti srl", "piva": "01234567897", "regime": "ordinario",
           "indirizzo": "Via Roma 1", "cap": "00100", "comune": "Roma", "provincia": "RM",
           "iban": "IT60X0542811101000000123456", "email": "info@rossi.it"}
team.crea("capo", "Rossi Impianti", "azienda", "caldaie", AZIENDA)
cliente = S.aggiungi("capo", "clienti", "clienti", {"nome": "Łukasz Dvořák", "tipo": "Azienda", "piva": "12345678903",
                                                     "indirizzo": "Via Verdi 5, 20100 Milano (MI)", "sdi": "ABC1234"})
p = F.crea("capo", "preventivo", {"cliente_id": cliente["id"], "oggetto": "Caldaia → nuova",
                                   "righe": [{"descrizione": "Tubo ✓ già montato", "quantita": 1, "prezzo": 10, "iva": 22},
                                             {"descrizione": "Ricambio Иван", "quantita": 1, "prezzo": 5, "iva": 22}]})
log = io.StringIO()
with contextlib.redirect_stdout(log):
    _, pdf = F.pdf("capo", p["id"])
testo = pdf.decode("latin-1")
ver(pdf.startswith(b"%PDF"), "il PDF esce")
ver("(Lukasz Dvor\xe1k)" in testo, "nome del cliente con Ł e ř scritto con le lettere vicine, non «?»")
ver("Caldaia -> nuova" in testo, "la freccia diventa ->")
ver("Tubo v gi\xe0 montato" in testo, "spunta diventa v e l'accento italiano resta")
ver("Ricambio ????" in testo, "un altro alfabeto resta «?»")
ver("4 lettere di un altro alfabeto" in log.getvalue(), "e il log se ne accorge", log.getvalue())
ver("Иван" not in log.getvalue(), "senza scrivere nel log le lettere (sono pezzi di nomi)")

# Il caso di sempre non cambia: niente righe nel log
log = io.StringIO()
p2 = F.crea("capo", "preventivo", {"righe": [{"descrizione": "Manodopera più trasferta", "quantita": 1, "prezzo": 40, "iva": 22}]})
with contextlib.redirect_stdout(log):
    _, pdf2 = F.pdf("capo", p2["id"])
ver("Manodopera pi\xf9 trasferta" in pdf2.decode("latin-1") and "altro alfabeto" not in log.getvalue(),
    "testo italiano: uguale a prima, niente avvisi")

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
