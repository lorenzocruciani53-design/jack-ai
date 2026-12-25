"""Un pezzo in piu' dentro a un testo si aggiunge al suo posto, e la riga accanto non sparisce (app/pezzo_che_manca.py, 25/12/2026).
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

from app import ai_router as R, cestino, collegamento_pc, documenti, file_pc as F, lavoro_pc, nel_documento, pc_strumenti, pezzo_che_manca as Z, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1500]}")


BASE = pathlib.Path(tempfile.mkdtemp()).resolve()
CASA = BASE / "Marta"
SC, DOC = CASA / "Desktop", CASA / "Documenti"
for x in (SC, DOC / "Discorso", CASA / "Download"):
    x.mkdir(parents=True)
F.Path.home = staticmethod(lambda: CASA)
pc_strumenti.Path.home = F.Path.home
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: p != BASE and BASE not in p.parents and vere(p)
F._VERE.update(desktop=SC, download=CASA / "Download", documenti=DOC)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []
F._nel_cestino = lambda p: p.unlink()   # mai nel Cestino vero
chieste = []


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    return pc_strumenti.esegui(azione, dict(a or {}))


async def si(stato, *a, **k):
    chieste.append(a)
    return ""


async def niente(*a, **k):
    return None

collegamento_pc.chiedi, R._autorizza, R._conferma_messaggio, R._al_via, collegamento_pc.consenti = chiedi, si, si, niente, niente


def stato(chiesto):
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [{"role": "user", "content": chiesto}], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto,
            "sul_pc": True, "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "19", "sistema": "Windows"}],
            "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "progetto_codice": None, "chieste": frozenset(), "chieste_pc": frozenset({"file"}), "nomi_attivi": "pc_file_cambia", "ricevute": [], "comincia": time.time()}


def usa(s, strumento="pc_file_cambia", **a):
    chieste.clear()
    r = asyncio.run(R._esegui_file(s, strumento, a))
    s["letti_pc"] = [*(s.get("letti_pc") or []), r]
    return r


INIZIO = "Cari sposi, cari parenti, cari amici,\n\nchi mi conosce sa che a parlare in pubblico divento rosso.\n\nTina è la mia sorella piccola. Da bambina apriva tutti i cassetti di casa. È cambiata poco: apre ancora tutto."
PEZZO = "Ugo è arrivato una sera di pioggia. Tina aveva bucato una gomma davanti alla stazione, e lui si è fermato ad aiutarla."
FINE = "Da allora li ho visti litigare per il volume della televisione e fare pace davanti a una pizza.\n\nAlzate i bicchieri: a Tina e Ugo, e a tutte le gomme bucate che verranno."
VERSIONI = {"discorso 1.txt": "Cari sposi,\n\nviva gli sposi!\n", "discorso 3.txt": f"{INIZIO}\n\n{PEZZO}\n\n{FINE}\n", "discorso 4.txt": f"{INIZIO}\n\n{FINE}\n"}
GIUSTO = VERSIONI["discorso 3.txt"]
CHIESTO = ("Sto scrivendo il discorso per il matrimonio di mia sorella, nella cartella Discorso dei Documenti ci sono le varie versioni. Dall'ultima mi è sparito il pezzo su come si sono conosciuti, devo averlo cancellato senza "
           "accorgermene. Recuperalo dall'ultima versione dove c'era ancora e rimettilo al suo posto. Il resto è a posto così.")
f = DOC / "Discorso" / "discorso 4.txt"


def rimetti(tipo="\n"):
    for n, t in VERSIONI.items():
        (DOC / "Discorso" / n).write_bytes(t.replace("\n", tipo).encode())


# ---------------------------------------------------------------- le chiamate vere dell'AI, dalla prova
rimetti()
DA_ALLORA = FINE.split("\n")[0]
SORELLA = INIZIO.split("\n")[-1]
for nome, a in (("senza dire che cosa cambiare, col pezzo e la frase che viene dopo", {"testo": f"{PEZZO}\n\n{DA_ALLORA}"}),
                ("al posto di mezza riga, col pezzo e tutto quello che viene dopo", {"cerca": "È cambiata poco: apre ancora tutto.", "testo": f"{PEZZO}\n\n{FINE}"}),
                ("al posto della riga prima", {"cerca": SORELLA, "testo": f"{PEZZO}\n\n{DA_ALLORA}"}),
                ("dopo la riga prima, ricopiata", {"cerca": "x", "testo": f"{SORELLA}\n\n{PEZZO}"}),
                ("con la riga di dopo ricopiata un po' diversa", {"testo": f"{PEZZO}\n{DA_ALLORA[:-1]}!"}),
                ("il pezzo da solo, al posto della riga che viene dopo: il posto lo dice l'altra versione", {"cerca": DA_ALLORA, "testo": PEZZO}),
                ("il pezzo da solo, al posto della riga che viene prima", {"cerca": SORELLA, "testo": PEZZO}),
                ("il pezzo da solo e basta", {"testo": PEZZO})):
    rimetti()
    s = stato(CHIESTO)
    usa(s, "pc_file_leggi", azione="leggi", file=["discorso 1.txt", "discorso 3.txt", "discorso 4.txt"], cartella="Documenti/Discorso")
    r = usa(s, azione="cambia_testo", file=["discorso 4.txt"], cartella="Documenti/Discorso", **a)
    ver(f.read_text(encoding="utf-8") == GIUSTO and not chieste and "senza togliere niente" in r, nome, (r, f.read_text(encoding="utf-8"), chieste))
r = usa(s, azione="annulla")
ver(f.read_text(encoding="utf-8") == VERSIONI["discorso 4.txt"], "«annulla» rimette il discorso com'era", r)
rimetti("\r\n")
s = stato(CHIESTO)
r = usa(s, azione="cambia_testo", file=["Documenti/Discorso/discorso 4.txt"], testo=f"{PEZZO}\n\n{DA_ALLORA}")
ver(f.read_bytes() == GIUSTO.replace("\n", "\r\n").encode(), "con gli a capo di Windows, e senza averlo letto prima", (r, f.read_bytes()))

# ---------------------------------------------------------------- senza un posto sicuro: la riga accanto non sparisce
rimetti()
s = stato("Nel discorso 4.txt, nei Documenti, aggiungi che la nonna fa gli auguri")
r = usa(s, azione="cambia_testo", file=["Discorso/discorso 4.txt"], cerca=DA_ALLORA, testo="La nonna Ada vi manda un bacio grande da lontano.")
ver(r.startswith("NON CAMBIATO") and "sparirebbe" in r and f.read_text(encoding="utf-8") == VERSIONI["discorso 4.txt"], "un posto non si capisce: non toglie la riga accanto, e dice come si aggiunge", r)
s = stato("In spese.txt, sul desktop, aggiungi in fondo il pane, 3 euro")
(SC / "spese.txt").write_text("latte 2 euro\nuova 4 euro\n", encoding="utf-8")
r = usa(s, azione="cambia_testo", file=["Desktop/spese.txt"], testo="pane 3 euro e mezzo")
ver((SC / "spese.txt").read_text(encoding="utf-8") == "latte 2 euro\nuova 4 euro\npane 3 euro e mezzo\n", "«in fondo», senza dire al posto di che cosa: va in fondo", r)
r = usa(s, azione="cambia_testo", file=["Desktop/spese.txt"], cerca="uova 4 euro", testo="uova 4 euro\ncaffè 5 euro")
ver((SC / "spese.txt").read_text(encoding="utf-8") == "latte 2 euro\nuova 4 euro\ncaffè 5 euro\npane 3 euro e mezzo\n", "la riga cercata ricopiata con la sua sotto: come prima", (r, (SC / "spese.txt").read_text(encoding="utf-8")))

# ---------------------------------------------------------------- quando deve togliere davvero, toglie
for frase, a, dopo in (("Nel discorso 4.txt sostituisci la frase sulla televisione con questa: Adesso litigano solo per il telecomando.", {"cerca": DA_ALLORA, "testo": "Adesso litigano solo per il telecomando, e fanno pace."},
                        VERSIONI["discorso 4.txt"].replace(DA_ALLORA, "Adesso litigano solo per il telecomando, e fanno pace.")),
                       ("Nel discorso 4.txt cambia «rosso» in «viola»", {"cerca": "rosso", "testo": "viola"}, VERSIONI["discorso 4.txt"].replace("rosso", "viola")),
                       ("In discorso 4.txt aggiungi «carissimi» prima di amici", {"cerca": "cari amici", "testo": "carissimi amici"}, VERSIONI["discorso 4.txt"].replace("cari amici", "carissimi amici"))):
    rimetti()
    r = usa(stato(frase), azione="cambia_testo", file=["Documenti/Discorso/discorso 4.txt"], **a)
    ver(f.read_text(encoding="utf-8") == dopo and not chieste, f"«{frase[:60]}»: come prima", (r, chieste))

# ---------------------------------------------------------------- lo stesso dentro a un Word
_t, dati, _c = documenti.crea("word", "Verbale", [{"titolo": "Verbale", "testo": "Alle 17 si apre la seduta con dodici soci presenti.\nSi parla del tetto della palestra.\nLa seduta si chiude alle 19."}])
w = DOC / "verbale.docx"
w.write_bytes(dati)
s = stato("Nel verbale.docx nei Documenti manca che il presidente ha ringraziato i volontari: aggiungilo prima della chiusura")
r = usa(s, azione="cambia_testo", file=["Documenti/verbale.docx"], cerca="La seduta si chiude alle 19.", testo="Il presidente ringrazia i volontari per il lavoro fatto.\nLa seduta si chiude alle 19.")
righe = nel_documento.righe(w.read_bytes(), w.name)
ver([x for x in righe if x][-3:] == ["Si parla del tetto della palestra.", "Il presidente ringrazia i volontari per il lavoro fatto.", "La seduta si chiude alle 19."], "in un Word, prima dell'ultima riga", (r, righe))

ver(all(lavoro_pc.l_ha_chiesto("cambia_testo", t) for t in ("rimettilo al suo posto", "aggiungi una riga", "scrivi che ho pagato", "add a line", "füge eine Zeile hinzu")) and not lavoro_pc.l_ha_chiesto("cambia_testo", "che cosa dice il discorso?"),
    "«rimettilo», «aggiungi», «scrivi» sono gia' il permesso di cambiare il file")
t0 = time.time()
for lungo in ("aggiungi " + "a " * 30000, "«" * 20000, "\n".join(f"riga numero {i} del testo lungo" for i in range(4000)), "rimetti " + "put " * 9000):
    a = {"file": ["x.txt"], "testo": lungo[:60_000], "cerca": lungo[:500]}
    Z.serve("cambia_testo", a, lungo), Z.aggiusta({"letti_pc": [lungo, f"«a/b.txt»\n{lungo}"]}, a, "aggiungi", "x.txt", lungo)
ver(time.time() - t0 < 4, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
