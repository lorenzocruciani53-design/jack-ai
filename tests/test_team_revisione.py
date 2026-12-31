"""Jack Team, gli errori trovati nella revisione del 19/12/2026 (che non devono tornare): file del Team letti solo
se sono foto o firme, chat a due che non si confondono, anteprima di un messaggio cancellato, limite alle chiamate
di Jack, Tavolo d'azienda sempre col titolare, compiti inesistenti, «Chiudi» durante la sintesi, numeri impossibili
nelle schede, turni di un altro, firma CMYK, input sbagliati che davano errore 500. Modelli finti: nessuna quota."""
import asyncio
import io
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))

from app import ai_router, push, team, team_chat as C, team_schede as S, team_tavoli as V, users  # noqa: E402
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


def errore(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as exc:
        return str(exc)
    return ""


push.manda = lambda u, ti, co, url="/", extra=None: 1


async def finto_servizio(messaggi, riservata=False):
    return "Jack: va bene."


ai_router.chiamata_di_servizio = finto_servizio
C.in_orario = lambda t, quando=None: True

for u in ("capo", "luca", "anna", "abc", "def_ghi", "abc_def", "ghi"):
    users.registra(u, f"{u.replace('_', '')}@esempio.it", "password123", confermata=True)
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie")
tid = t["id"]
for u in ("luca", "anna", "abc", "def_ghi", "abc_def", "ghi"):
    team._aggiungi_membro(tid, u, "dipendente")

# --- 1. i file del Team: solo foto, firme e logo; mai le chat private o le schede, anche indovinandone il nome
privata = C.apri_a_due("capo", "anna")
C.manda("capo", privata["id"], "segreto stipendio")
from app import media  # noqa: E402
mesi = C._indice(tid)["conversazioni"][privata["id"]]["mesi"]
for nome in [f"tchi{tid}", f"tchm{tid}_{privata['id']}_{mesi[0]}", f"ttav{tid}", f"team{tid}", f"tsch{tid}_clienti_clienti"]:
    ver(S.leggi_file("luca", nome) is None, f"il dipendente non legge «{nome[:4]}…» dai file", nome)
from PIL import Image  # noqa: E402
buf = io.BytesIO()
Image.new("CMYK", (300, 120), (0, 0, 0, 255)).save(buf, "JPEG")
fid = S.salva_file("luca", buf.getvalue(), "firma")
ver(S.leggi_file("anna", fid) is not None, "una firma caricata si legge (anche da un'immagine CMYK)")
ver("aprire" in errore(S.salva_file, "luca", b"non sono un'immagine", "foto"), "file rotto: messaggio chiaro")

# --- 2. chat a due che davano lo stesso nome
a = C.apri_a_due("abc", "def_ghi")
C.manda("abc", a["id"], "privato tra abc e def_ghi")
b = C.apri_a_due("abc_def", "ghi")
ver(a["id"] != b["id"], "«abc»+«def_ghi» e «abc_def»+«ghi»: due chat diverse", (a["id"], b["id"]))
ver(not any("privato" in ((c.get("ultimo") or {}).get("testo") or "") for c in C.elenco("abc_def")["conversazioni"]),
    "e nessuno vede l'anteprima degli altri")
ver(C.apri_a_due("def_ghi", "abc")["id"] == a["id"], "la stessa coppia ritrova la sua chat")

# --- 3. anteprima di un messaggio cancellato
m = C.manda("luca", "tutti", "oops password 1234")
C.modifica("luca", "tutti", m["id"], None)
ultimo = next(c for c in C.elenco("capo")["conversazioni"] if c["id"] == "tutti").get("ultimo") or {}
ver("password" not in (ultimo.get("testo") or ""), "il messaggio cancellato sparisce anche dall'anteprima", ultimo)

# --- 4. limite alle chiamate di Jack
C.PER_PERSONA_ORA = 2
for _ in range(3):
    asyncio.run(C.risposta_di_jack("anna", "tutti"))
ultimi = C.leggi("anna", "tutti")["messaggi"][-1]
ver("tante volte" in ultimi["testo"], "oltre il limite Jack lo dice senza chiamare il modello", ultimi["testo"])
C.PER_PERSONA_ORA = 20

# --- 5. Tavolo d'azienda aperto senza il titolare: il titolare c'è comunque, e può decidere
team.imposta("capo", {"dipendenti_aprono_tavoli": True})
v = V.apri("luca", "Come organizziamo le ferie di agosto?", ["anna"], giri=1)
ver("capo" in v.get("partecipanti", []) or any(p.get("id") == "capo" for p in v.get("persone", []) if isinstance(p, dict))
    or "capo" in json.dumps(v), "il titolare è al Tavolo anche se non l'hanno invitato")
asyncio.run(V.esegui_giri(tid, v["id"]))
v = V.leggi("capo", v["id"])
ver(v["stato"] == "sintesi", "si arriva alla sintesi", v["stato"])
ver("non trovato" not in errore(V.decidi, "capo", v["id"], 0 if v["sintesi"]["proposte"] else None),
    "il titolare può decidere")
ver("non c'è più" in errore(V.compito, "capo", v["id"], 99, "Fare il calendario"), "compito che non esiste: messaggio, non errore 500")

# --- 6. «Chiudi» mentre si prepara la sintesi non viene annullato
w = V.apri("capo", "Cambiamo fornitore di caldaie?", ["anna"], giri=1)
asyncio.run(V.esegui_giri(tid, w["id"]))  # un giro e sintesi
w2 = V.apri("capo", "Apriamo il sabato mattina?", ["anna"], giri=1)


async def chiudi_durante():
    vero = V._sintesi

    async def lenta(t, v):
        V.chiudi("capo", w2["id"])  # qualcuno chiude proprio adesso
        return await vero(t, v)
    V._sintesi = lenta
    try:
        await V.esegui_giri(tid, w2["id"])
    finally:
        V._sintesi = vero
asyncio.run(chiudi_durante())
ver(V.leggi("capo", w2["id"])["stato"] == "chiuso", "chiuso durante la sintesi: resta chiuso")

# --- 7. numeri impossibili e turni degli altri nelle schede
ver("numero" in errore(S._numero, "nan") and "numero" in errore(S._numero, "inf") and "numero" in errore(S._numero, "1e400"),
    "NaN e infinito non entrano nelle schede")
team.cambia_moduli("capo", accendi=["turni"])
if "turni" in team.leggi(tid)["moduli"]:
    campi = {c["id"]: c for c in S.definizione("turni", "turni")["campi"]}
    valori = {k: "2027-01-10" if c["tipo"] == "data" else ("x" if c["tipo"] in ("testo", "testo_lungo") else None)
              for k, c in campi.items() if c.get("obbligatorio") and k != "persona"}
    valori = {k: x for k, x in valori.items() if x is not None}
    try:
        riga = S.aggiungi("luca", "turni", "turni", valori)
        ver(riga["valori"].get("persona") == "luca", "un dipendente aggiunge un turno senza scegliere la persona")
        S.modifica("luca", "turni", "turni", riga["id"], {"persona": "anna"})
        ver(S.leggi_riga("capo", "turni", "turni", riga["id"])["valori"]["persona"] == "luca", "e non lo passa a un altro")
    except ValueError as exc:
        ver(False, "turni del dipendente", str(exc))
ver("sconosciuta" in errore(S.scelte_rif, "capo", "clienti.inventata"), "schede inventate: rifiutate (niente memoria sprecata)")

# --- 8. input sbagliati: messaggi, non errori 500
ver("non valid" in errore(team.imposta, "capo", {"orario": {"dalle": None}}), "orario sbagliato")
ver("non valid" in errore(team.imposta, "capo", ["lista"]), "impostazioni che non sono un elenco di scelte")
team.cambia_moduli("capo", accendi=[{}, "turni"])
ver(True, "moduli con valori strani: ignorati")
ver("colonna" in errore(S.importa, "capo", "clienti", "clienti", b"nome\nBianchi\n", [1], "x.csv"), "abbinamento sbagliato")

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
