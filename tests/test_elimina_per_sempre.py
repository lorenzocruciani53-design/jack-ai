"""Nel browser di Jack, prima di eliminare per sempre o di chiudere un account si aspetta il sì dell'utente (27/12/2026). Le parole senza browser; poi il giro vero: l'app, il PC e una pagina finta
in un browser senza finestra. Una domanda sola per sito in ogni lavoro; quello che si riprende dal cestino, e quello che l'utente ha chiesto di disdire, non si chiede.

Avvio: python tests/test_elimina_per_sempre.py
"""
import asyncio
import http.server
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import types

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="prova", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack-elimina-"))
from app import ai_router, collegamento_pc, config, domande, pc_browser, pc_strumenti, rischi  # noqa: E402

assert not config.SUPABASE_URL
esiti = []


def ver(ok, che, visto=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", che, "" if ok else f"-> {str(visto)[:1500]}", flush=True)

# ------------------------------------------------------------------ le parole
PAGINA = {"url": "https://conto.verdolini.it/x", "titolo": "Impostazioni", "capo": "Impostazioni", "elementi": []}


def che(nome, tipo="pulsante", davanti="", **pagina):
    return rischi.per_sempre({**PAGINA, **pagina, **({"davanti": davanti, "davanti_dice": davanti} if davanti else {})}, (nome,), tipo, bool(davanti))


SOLE = {
    "account": """Elimina account|Elimina il mio account|Chiudi account|Chiudi il conto|Elimina definitivamente l'account|Disattiva account|Elimina profilo|Cancella la tua utenza|Delete account|Delete my account|
        Permanently delete account|Close account|Konto löschen|Supprimer mon compte|Eliminar cuenta|Excluir conta|Account verwijderen|Usuń konto|Удалить аккаунт|アカウントを削除|删除账号""",
    "sempre": """Elimina definitivamente|Elimina per sempre|Delete forever|Delete permanently|Svuota cestino|Svuota il cestino ora|Empty trash|Endgültig löschen|Supprimer définitivement|Eliminar permanentemente""",
    "altro": """Annulla ordine|Annulla prenotazione|Disdici|Disdici abbonamento|Blocca la carta|Cancel subscription|Esci dal gruppo|Conferma la disdetta|Recedi dal contratto""",
    "": """Elimina|Rimuovi|Rimuovi dal carrello|Elimina filtro|Cancella|Cancella ricerca|Elimina foto del profilo|Rimuovi foto profilo|Chiudi|Chiudi il menu dell'account|Annulla|Sposta nel cestino|Avanti|Conferma|Accedi|
        Salva|Come eliminare l'account|Elimina account collegato|Disiscriviti|Annulla iscrizione alla newsletter|Annulla modifiche|Chiudi finestra|Riprova"""}
for atteso, nomi in SOLE.items():
    diversi = {n: r for n in (x.strip() for x in nomi.split("|")) if (r := che(n)) != atteso}
    ver(not diversi, {"account": "chiudere l'account si riconosce, in dodici lingue", "sempre": "quello che dice di essere per sempre", "altro": "disdire e annullare", "": "il resto si preme senza chiedere"}[atteso], diversi)
RISPOSTE = [("Sì", "Vuoi eliminare il tuo account?", "account"), ("Elimina", "Eliminare l'account? Perderai tutti i dati.", "account"), ("Disattiva", "Vuoi disattivare l'account?", "account"),
            ("Conferma", "Vuoi eliminare questo progetto? L'operazione è irreversibile.", "sempre"), ("Elimina", "Vuoi eliminare questo file? Non potrà essere recuperato.", "sempre"),
            ("Elimina", "Vuoi eliminare la foto? Questa azione non può essere annullata.", "sempre"), ("Delete", "Delete this repository? This action cannot be undone.", "sempre"),
            ("OK", "Sei sicuro di voler cancellare definitivamente la chat?", "sempre"), ("Yes, delete it", "Are you sure? You won't be able to recover this list.", "sempre"),
            ("Conferma", "Vuoi annullare la prenotazione del 14 gennaio?", "altro"), ("Elimina", "Vuoi eliminare questa mail?", ""), ("Annulla", "Vuoi eliminare il tuo account?", ""),
            ("Chiudi", "Vuoi eliminare il tuo account?", ""), ("No, torna indietro", "Vuoi eliminare il tuo account?", ""), ("Mantieni l'account", "Vuoi eliminare il tuo account?", ""),
            ("Sì", "Vuoi salvare le modifiche?", ""), ("OK", "Il file è stato salvato.", ""), ("Continua", "Accetta i cookie per sempre", "")]
ver(not (diversi := [(n, d, r) for n, d, atteso in RISPOSTE if (r := che(n, davanti=d)) != atteso]), "di un «Sì» conta la domanda a cui risponde", diversi)
ver(che("Elimina", titolo="Cestino - Posta") == "sempre" and che("Elimina", capo="Eliminati di recente") == "sempre", "«Elimina» dentro al cestino e' per sempre")
ver(che("Elimina anche i dati", "casella") == "", "una spunta da sola non elimina niente")
schede = {q: domande.domanda({"tipo": "sito", "rischio": "pericoloso", "pc": "Portatile", "dove": "verdolini.it", "che": q, "comando": "Elimina tutto", "domanda": "Sei sicuro?"}) for q in ("account", "sempre", "altro")}
ver([schede[q]["titolo"] for q in schede] == ["Chiudo il tuo account su verdolini.it?", "Elimino per sempre su verdolini.it?", "Premo «Elimina tutto» su verdolini.it?"]
    and all(s["rischio"] == "Non si può annullare." for s in schede.values()) and schede["account"]["testo"] == "«Elimina tutto»\nSei sicuro?", "la scheda dice che cosa succede, dove, e il pulsante vero", schede)

if os.environ.get("JACK_SENZA_BROWSER") or not pc_browser.trova_browser():
    print("OK   qui non c'e' un browser da guidare: il giro vero si salta")
    sys.exit(0 if all(esiti) else 1)

# ------------------------------------------------------------------ il giro vero
FATTI = []
CORPO = """<!doctype html><html lang="it"><meta charset="utf-8"><title>%s</title><link rel="icon" href="data:,"><style>body{font:18px sans-serif;margin:30px}button{margin:6px;padding:8px}
[role=dialog]{position:fixed;inset:20%% 25%%;background:#fff;border:2px solid #333;padding:24px;z-index:9}</style><h1>%s</h1>%s
<script>const fatto = (x) => fetch("/fatto/" + x); const chiedi = (testo, che) => { const d = document.createElement("div"); d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true");
d.innerHTML = `<p>${testo}</p><button>Annulla</button><button>Elimina</button>`; document.body.append(d); const [no, si] = d.querySelectorAll("button"); no.onclick = () => d.remove(); si.onclick = () => { d.remove(); fatto(che); }; };</script></html>"""
PAGINE = {
    "/profilo": ("Impostazioni", "Impostazioni", """<p id="d"></p><button onclick="fatto('foto')">Elimina foto</button><button onclick="chiedi('Vuoi eliminare il tuo account? Questa azione è irreversibile.', 'account')">Elimina account</button>
        <button onclick="if (confirm('Vuoi cancellare definitivamente la cronologia?')) fatto('cronologia')">Cancella cronologia</button><button onclick="fatto('visita')">Annulla prenotazione</button>
        <form onsubmit="fatto('lista'); return false"><label>Scrivi ELIMINA <input name="x"></label><button>Elimina definitivamente</button></form>"""),
    "/cestino": ("Cestino - Posta", "Cestino", """<ul><li>Offerta di gennaio <button onclick="fatto('mail1')">Elimina</button></li><li>Buoni sconto <button onclick="fatto('mail2')">Elimina</button></li></ul>"""),
}


class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/fatto/"):
            FATTI.append(self.path[7:])
        corpo = (CORPO % PAGINE[self.path] if self.path in PAGINE else "ok").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a):
        pass


# Il browser di Jack si accende come sempre, ma senza finestra, e alla fine si chiude: chi lancia le prove non deve vedersi comparire niente sullo schermo.
ACCESI = []


def _senza_finestra(comando, *a, **k):
    ACCESI.append(subprocess.Popen([comando[0], "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--mute-audio", *(["--no-sandbox"] if sys.platform == "linux" else []), *comando[1:]], *a, **k))
    return ACCESI[-1]


pc_browser.subprocess = types.SimpleNamespace(**{**vars(subprocess), "Popen": _senza_finestra})
sito = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
threading.Thread(target=sito.serve_forever, daemon=True).start()
CASA = f"http://127.0.0.1:{sito.server_port}"
chieste, RISPONDE = [], {"si": True}


async def chiedi(utente, pc, azione, a=None, attesa=0):
    return await asyncio.to_thread(pc_strumenti.esegui, azione, a or {})


async def consenso(utente, chiave, avvisa, dettagli, **k):
    chieste.append({**dettagli, "chiave": chiave, "titolo": domande.domanda(dettagli)["titolo"]})
    return RISPONDE["si"]
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = chiedi, consenso
ai_router._evento = lambda *a, **k: None
PC = {"id": "p1", "nome": "Portatile", "versione": pc_strumenti.VERSIONE}


class Lavoro:
    """Una richiesta dell'utente, e i gesti che fa Jack."""

    def __init__(self, richiesta, modo="auto", si=True):
        self.stato = {"username": "pia", "conv_id": "c1", "user_message": richiesta, "chiesto": richiesta, "modo": modo, "messages": [], "pc_adesso": {"pc": "Portatile", "cartella": ""}}
        self.modo, RISPONDE["si"] = modo, si
        chieste.clear()
        FATTI.clear()

    async def fa(self, che, **a):
        r = await ai_router._esegui_browser(self.stato, PC, "pc_browser_" + che, {"mano": 1, **a}, self.modo)
        await asyncio.sleep(.3)
        return r

    async def apre(self, dove):
        return await self.fa("apri", url=CASA + dove)

    async def clicca(self, nome, **a):
        return await self.fa("clicca", nome=nome, **a)


async def prove():
    j = Lavoro("Sistemami le impostazioni")
    ver("Elimina account" in await j.apre("/profilo"), "la pagina si apre")
    await j.clicca("Elimina foto")
    ver(FATTI == ["foto"] and not chieste, "«Elimina foto»: si fa, senza chiedere", (FATTI, chieste))
    r = await j.clicca("Elimina account", spiegazione="Chiudo l'account come mi hai chiesto")
    ver([c["titolo"] for c in chieste] == [f"Chiudo il tuo account su {CASA[7:]}?"] and "irreversibile" in r, "«Elimina account»: prima si chiede, col si' si apre la domanda del sito", (chieste, r[:300]))
    ver(chieste[0]["perche"].startswith("Chiudo l'account") and "pericoloso" in chieste[0]["chiave"], "si legge perche', e «Sempre» non c'e'", chieste)
    await j.clicca("Elimina")
    ver(FATTI == ["foto", "account"] and len(chieste) == 1, "il «Sei sicuro?» del sito non si chiede un'altra volta", (FATTI, len(chieste)))

    j = Lavoro("Sistemami le impostazioni", si=False)
    await j.apre("/profilo")
    r = await j.clicca("Elimina account")
    ver("NON ha dato il permesso" in r and not FATTI and "irreversibile" not in await j.fa("elementi"), "se dice no non si preme, e Jack lo sa", r)

    j = Lavoro("Pulisci la cronologia di questo sito", si=False)
    await j.apre("/profilo")
    r = await j.clicca("Cancella cronologia")
    ver("definitivamente" in r and not chieste, "la finestrella OK/Annulla si apre, e si legge", r)
    r = await j.clicca("OK")
    ver([c["titolo"] for c in chieste] == [f"Elimino per sempre su {CASA[7:]}?"] and "cancellare definitivamente la cronologia" in chieste[0]["domanda"] and not FATTI, "«OK» sotto a «definitivamente»: si chiede", (chieste, r))
    await j.clicca("Annulla")
    RISPONDE["si"] = True
    await j.clicca("Cancella cronologia")
    await j.clicca("OK")
    ver(FATTI == ["cronologia"], "col si' si preme OK", FATTI)

    j = Lavoro("Svuota la lista", si=False)
    await j.apre("/profilo")
    r = await j.fa("scrivi", nome="Scrivi ELIMINA", testo="ELIMINA", invio=True)
    ver(len(chieste) == 1 and not FATTI, "Invio in un modulo che elimina per sempre: si chiede lo stesso", (chieste, FATTI, r[:300]))

    j = Lavoro("Sistemami le impostazioni", si=False)
    await j.apre("/profilo")
    r = await j.clicca("Annulla prenotazione")
    ver([c["titolo"] for c in chieste] == [f"Premo «Annulla prenotazione» su {CASA[7:]}?"] and not FATTI, "annullare una prenotazione di cui l'utente non ha parlato: si chiede", (chieste, r))
    j = Lavoro("Annullami la prenotazione di domani", si=False)
    await j.apre("/profilo")
    await j.clicca("Annulla prenotazione")
    ver(FATTI == ["visita"] and not chieste, "se l'ha chiesto lui si annulla e basta", (FATTI, chieste))

    j = Lavoro("Elimina tutte le mail nel cestino")
    elenco = await j.apre("/cestino")
    righe = [int(n) for n in re.findall(r"(?m)^\s*(\d+)\. pulsante: Elimina", elenco)]
    for n in righe:
        await j.clicca("Elimina", numero=n)
    ver(FATTI == ["mail1", "mail2"] and len(chieste) == 1, "due mail nel cestino: una domanda sola per tutte", (righe, FATTI, len(chieste)))

    j = Lavoro("Elimina tutte le mail nel cestino")
    await j.apre("/cestino")
    await j.clicca("Elimina", numero=righe[0])
    await j.apre("/profilo")
    await j.clicca("Elimina account")
    ver([c["che"] for c in chieste] == ["sempre", "account"], "il si' per una mail non vale per l'account", [c["che"] for c in chieste])

    j = Lavoro("Elimina tutte le mail nel cestino", modo="ignora", si=False)
    await j.apre("/cestino")
    await j.clicca("Elimina", numero=righe[0])
    ver(FATTI == ["mail1"] and not chieste, "con «Ignora autorizzazioni» si fa", (FATTI, chieste))
    j = Lavoro("Elimina tutte le mail nel cestino", modo="piano")
    await j.apre("/cestino")
    r = await j.clicca("Elimina", numero=righe[0])
    ver(not FATTI and not chieste and "BLOCCATO" in r, "in Pianificazione no", (FATTI, r))
    j.stato["pagina_prova"], j.stato["modo"] = 1, "auto"
    await j.clicca("Elimina", numero=righe[0])
    ver(FATTI == ["mail1"] and not chieste, "nel programma che Jack sta provando i dati sono finti: non si chiede", (FATTI, chieste))


try:
    asyncio.run(asyncio.wait_for(prove(), 240))
finally:
    pc_strumenti.esegui("browser_fine", {})
    for browser in ACCESI:
        browser.kill()
        try:
            browser.wait(20)
        except subprocess.TimeoutExpired:
            pass
    shutil.rmtree(os.environ["JACK_PC_DATI"], ignore_errors=True)
    sito.shutdown()
print(f"{sum(esiti)} su {len(esiti)}")
os._exit(0 if all(esiti) else 1)
