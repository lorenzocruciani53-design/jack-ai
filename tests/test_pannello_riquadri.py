"""Jack Code in un Chrome vero, col server vero e la parte sul PC vera (app/pc_strumenti.py) su una cartella finta: le sessioni affiancate
(static/finestre.js) e quelle cominciate dal pannello, senza scrivere niente a Jack."""
import asyncio
import os
import pathlib
import sys
import tempfile

for _n in ("SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN",
           "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "BREVO_API_KEY", "RENDER_EXTERNAL_URL"):
    os.environ[_n] = ""
_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _r in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _r and not _r.lstrip().startswith("#"):
            os.environ[_r.split("=", 1)[0].strip()] = ""
CASA = pathlib.Path(tempfile.mkdtemp(prefix="jack-riquadri-")).resolve()
os.environ.update(DATI_LOCALI="", JACK_SENZA_CORNICE="1", SECRET_KEY="t", JACK_PERSONALE="", JACK_PC_DATI=str(CASA / "dati"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import json  # noqa: E402
import shutil  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import pilota  # noqa: E402

if not pilota.si_puo():
    print("SALTATA: qui non c'e' un browser")
    sys.exit(0)
import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import auth, collegamento_pc, config, diretta, pc_strumenti, piani, rotte_conversazioni, storage, users, web_comune  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL
ok = True


def chk(nome, vero, extra=""):
    global ok
    print(("OK   " if vero else "FAIL ") + nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


# Il PC: le funzioni vere, in una casa finta. La cartella di prova sta fra quelle temporanee, che per Jack sono di sistema.
pc_strumenti._casa = lambda: CASA
pc_strumenti._documenti = lambda: CASA / "Documenti"
pc_strumenti._di_sistema = lambda p: False
CHIESTE = []


async def chiedi(utente, pc, azione, argomenti=None, attesa=0, **_):
    CHIESTE.append((azione, dict(argomenti or {})))
    return await asyncio.to_thread(pc_strumenti.esegui, azione, argomenti or {})


collegamento_pc.chiedi = chiedi
collegamento_pc.collegato = lambda *a: True
collegamento_pc.elenco = lambda *a, **k: [{"id": "p1", "nome": "PC", "acceso": True, "in_linea": True, "versione": pc_strumenti.VERSIONE, "copia": True}]
piani.ammette = lambda *a, **k: True
U = "prova_riquadri"
users.registra(U, "prova_riquadri@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)


def sessione(nome, **file):
    """Una cartella con dentro dei file, il suo progetto di Code e una chat gia' cominciata."""
    dove = CASA / nome
    dove.mkdir()
    for n, t in file.items():
        (dove / n.replace("_", ".")).write_text(t, encoding="utf-8")
    p = storage.crea_progetto(U, nome, "", "codice")["id"]
    rotte_conversazioni._segna_codice(U, p)
    collegamento_pc.imposta_luogo(U, p, "p1", str(dove), "progetto")
    return p, chat(nome, p)


def chat(nome, progetto=None):
    c = storage.crea_conversazione(U, progetto)["id"]
    storage.salva_messaggio(c, "user", f"Ciao, {nome}")
    storage.salva_messaggio(c, "assistant", "Eccomi")
    storage.aggiorna_titolo_automatico(c, f"Chat {nome}")
    return c


with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
threading.Thread(target=uvicorn.Server(uvicorn.Config(sito, host="127.0.0.1", port=PORTA, log_level="error", access_log=False)).run, daemon=True).start()
B = f"http://127.0.0.1:{PORTA}"
for _ in range(200):
    try:
        if httpx.get(B + "/salute", timeout=1).status_code < 500:
            break
    except httpx.HTTPError:
        time.sleep(0.05)
FOTO = os.environ.get("FOTO_RIQUADRI")
PRONTA = "typeof statoAccount !== 'undefined' && statoAccount.username && window.JackCode"
P1, UNO = sessione("uno", app_js="uno\n")
P2, DUE = sessione("due", main_py="print(1)\n")
NORMALE = chat("normale")
# f(): la finestra del riquadro accanto (o questa, se non ce n'e'); il pannello, i file e le finestre di dialogo di una pagina.
AIUTI = """
window.f = () => document.querySelector('.rq-telaio')?.contentWindow || window;
window.menuDi = async (w, voce) => { w.document.getElementById('btn-pannello-pc').click(); for (let i = 0; i < 100; i++) { const b = [...w.document.querySelectorAll('#menu-contestuale .voce-menu')].find((x) => x.textContent.trim() === voce); if (b) { b.click(); return true; } await new Promise((ok) => setTimeout(ok, 30)); } return false; };
window.testo = (w) => w.document.querySelector('#pannello-pc .ed textarea');
window.schedeDi = (w) => [...w.document.querySelectorAll('#pannello-pc .ec-scheda')].map((s) => s.title + (s.classList.contains('sporca') ? '*' : '')).join(' ');
window.apriDi = (w, p) => [...w.document.querySelectorAll('#pannello-pc .ec-voce')].find((b) => b.title === p)?.click();
window.scriviDi = (w, t) => { const a = testo(w); a.setRangeText(t, a.value.length, a.value.length, 'end'); a.dispatchEvent(new w.Event('input')); };
window.domanda = (w) => [...w.document.querySelectorAll('.finestra-app:not(.esce)')].at(-1);
window.rispondi = (w, si) => domanda(w).querySelector(si ? '.btn-confermo' : '.btn-annulla').click();
window.chiudiDi = (w) => w.document.querySelector('.rq-tasti [title="Chiudi"]').click();
document.querySelectorAll('.novita,#novita,.overlay-conferma').forEach((x) => x.remove()); 1
"""


async def main():
    async with pilota.Browser() as b:
        s = await b.scheda()
        dialoghi, manda_vero = [], s.manda

        async def manda(metodo, **p):  # le finestre di sistema («Uscire dal sito?»), che Jack non deve far comparire
            if metodo == "Page.handleJavaScriptDialog":
                dialoghi.append(p)
            return await manda_vero(metodo, **p)
        s.manda = manda

        async def apri(dove):
            await s.apri(B + dove, {auth.COOKIE_NAME: auth.create_session_token(U)}, 1.0, PRONTA)
            await s.valuta(AIUTI)

        async def foto(nome):
            if FOTO:
                import base64
                await asyncio.sleep(0.4)
                pathlib.Path(FOTO, nome + ".png").write_bytes(base64.b64decode((await s.manda("Page.captureScreenshot", format="png"))["data"]))

        async def accanto(quale, titolo):
            """Una sessione in un riquadro, con un file aperto e una riga non salvata."""
            await s.valuta(f"JackFinestre.accanto(conversazioni.find((c) => c.id === {json.dumps(quale)})); 1")
            pronto = await s.finche(f"f() !== window && f().JackCode?.stato().sessione && f().document.title && JackFinestre.altrove({json.dumps(quale)})", 25)
            await asyncio.sleep(0.8)
            chk(f"{titolo}: il riquadro accanto si apre", pronto and await s.valuta("menuDi(f(), 'File')"))
            await s.finche("[...f().document.querySelectorAll('#pannello-pc .ec-voce')].some((b) => b.title === 'main.py')")
            await s.valuta("apriDi(f(), 'main.py'); 1")
            await s.finche("testo(f()).value === 'print(1)\\n'")
            await s.valuta("scriviDi(f(), '# mia\\n'); 1")
            chk(f"{titolo}: una riga non salvata", await s.finche("schedeDi(f()) === 'main.py*'"), await s.valuta("schedeDi(f())"))

        # ---- «Chiudi» su un riquadro con qualcosa di non salvato
        await apri(f"/code?c={UNO}")
        await accanto(DUE, "chiudere")
        chk("la pagina non si ricarica da sola", await s.valuta("JackFinestre.liberi() === false"))
        await s.valuta("chiudiDi(f()); 1")
        chk("chiudendolo si chiede", await s.finche("domanda(f())?.textContent.includes('Chiudere questa sessione?')"))
        await foto("riquadri-1-chiudi")
        await s.valuta("rispondi(f(), false); 1")
        await asyncio.sleep(0.4)
        chk("con Annulla resta com'era", await s.valuta("f() !== window && schedeDi(f()) === 'main.py*'"))
        await s.valuta("chiudiDi(f()); 1")
        await s.finche("domanda(f())")
        await s.valuta("rispondi(f(), true); 1")
        chk("con «Chiudi senza salvare» se ne va", await s.finche("f() === window"))

        # ---- Chiusa la pagina principale, la sessione del riquadro diventa la pagina: con quello che non avevi salvato
        await accanto(DUE, "resta solo")
        await s.valuta("chiudiDi(window); 1")
        chk("chiudere la pagina principale non chiede niente", await s.finche(f"f() === window && conversazioneAttivaId === {json.dumps(DUE)}", 15) and not await s.valuta("!!domanda(window)"))
        await s.valuta("(JackCode.stato().pannello && JackCode.stato().vista === 'codice') || menuDi(window, 'File')")
        chk("la riga non salvata e' passata nella pagina", await s.finche("schedeDi(window) === 'main.py*' && testo(window).value === 'print(1)\\n# mia\\n'"),
            await s.valuta("[schedeDi(window), testo(window).value]"))
        await foto("riquadri-2-solo")

        # ---- E anche se la pagina era la chat normale: diventa Jack Code, senza la domanda del browser
        await s.valuta("testo(window).dispatchEvent(new KeyboardEvent('keydown', { key: 's', ctrlKey: true, bubbles: true, cancelable: true })); 1")
        await s.finche("schedeDi(window) === 'main.py'")
        (CASA / "due" / "main.py").write_text("print(1)\n", encoding="utf-8")
        await s.apri(B + f"/chat?c={NORMALE}", None, 1.0, "typeof statoAccount !== 'undefined' && statoAccount.username && window.JackFinestre")
        await s.valuta(AIUTI)
        await accanto(DUE, "cambia app")
        dialoghi.clear()
        await s.valuta("chiudiDi(window); 1")
        chk("la pagina diventa la sessione", await s.finche(f"location.pathname === '/code' && window.JackCode?.stato?.().sessione && conversazioneAttivaId === {json.dumps(DUE)}", 25), await s.valuta("location.href"))
        await asyncio.sleep(1)
        await s.valuta(AIUTI)
        await s.valuta("(JackCode.stato().pannello && JackCode.stato().vista === 'codice') || menuDi(window, 'File')")
        chk("con la riga non salvata", await s.finche("schedeDi(window) === 'main.py*' && testo(window).value.includes('# mia')"), await s.valuta("[schedeDi(window), testo(window).value]"))
        chk("e senza finestre del browser", not dialoghi, dialoghi)

        # ---- Una sessione usata solo dal pannello, in un riquadro: chiudendolo resta nel menu, una mai usata no
        usata, mai, scritta = (storage.crea_conversazione(U, P2)["id"] for _ in range(3))
        await apri(f"/code?c={UNO}")
        nelMenu = "[...document.querySelectorAll('.voce-conversazione')].map((v) => v.dataset.id + ' ' + v.querySelector('.titolo-conv').textContent)"
        for quale in (usata, mai, scritta):
            await s.valuta(f"JackFinestre.accanto(conversazioni.find((c) => c.id === {json.dumps(quale)})); 1")
            await s.finche("f() !== window && f().JackCode?.stato().sessione", 25)
            await asyncio.sleep(0.8)
            if quale == usata:
                await s.valuta("menuDi(f(), 'File')")
                await s.finche("[...f().document.querySelectorAll('#pannello-pc .ec-voce')].some((b) => b.title === 'main.py')")
                await s.valuta("apriDi(f(), 'main.py'); 1")
                await s.finche("testo(f()).value.startsWith('print(1)')")
                await s.valuta("scriviDi(f(), '# due\\n'); testo(f()).dispatchEvent(new (f().KeyboardEvent)('keydown', { key: 's', ctrlKey: true, bubbles: true, cancelable: true })); 1")
                await s.finche("schedeDi(f()) === 'main.py'")
            if quale == scritta:
                await s.valuta("menuDi(f(), 'File')")
                await s.finche("[...f().document.querySelectorAll('#pannello-pc .ec-voce')].some((b) => b.title === 'main.py')")
                await s.valuta("apriDi(f(), 'main.py'); 1")
                await s.finche("testo(f()).value.startsWith('print(1)')")
                await s.valuta("scriviDi(f(), '# tre\\n'); 1")
                chk("in un riquadro una sessione con qualcosa di non salvato e' nel menu", await s.finche(nelMenu + f".some((x) => x.startsWith({json.dumps(scritta)}))"), await s.valuta(nelMenu))
            await s.valuta("chiudiDi(f()); 1")
            if quale == scritta:
                await s.finche("domanda(f())")
                await s.valuta("rispondi(f(), true); 1")
            await s.finche("f() === window")
        await asyncio.sleep(1)
        chk("un riquadro dove hai salvato un file: la sessione resta nel menu, col suo nome", f"{usata} main.py" in await s.valuta(nelMenu), await s.valuta(nelMenu))
        chk("una mai usata sparisce", not storage.ottieni_conversazione(U, mai) and storage.ottieni_conversazione(U, usata))
        chk("anche quella chiusa senza salvare", not storage.ottieni_conversazione(U, scritta) and scritta not in str(await s.valuta(nelMenu)), await s.valuta(nelMenu))

        # ---- In un riquadro si passa a un'altra chat della stessa cartella: il numero delle modifiche e' il suo
        con, senza = chat("con", P2), chat("senza", P2)
        pc_strumenti.esegui("scrivi", {"cartella": str(CASA / "due"), "chat": con, "titolo": "con", "percorso": "nuovo.py", "contenuto": "print(2)\n"})
        await apri(f"/code?c={UNO}")
        await s.valuta(f"JackFinestre.accanto(conversazioni.find((c) => c.id === {json.dumps(con)})); 1")
        await s.finche("f() !== window && f().JackCode?.stato().sessione", 25)
        await asyncio.sleep(0.8)
        await s.valuta("menuDi(f(), 'Terminale')")
        conto = "(f().document.querySelector('#pannello-pc [data-vista=modifiche] .pp-conta')?.textContent || '')"
        chk("un riquadro sa quante modifiche ha la sua chat", await s.finche(conto + " === '1'"), await s.valuta(conto))
        for quale, voluto in ((senza, ""), (con, "1")):
            await s.valuta(f"f().apriConversazione({json.dumps(quale)}).then(() => 1)")
            chk(f"cambiando chat li' dentro il numero cambia («{voluto}»)", await s.finche(conto + f" === '{voluto}'"), await s.valuta(conto))

        # ---- Una risposta chiesta dal telefono: la connessione e' della pagina principale, e al riquadro gli avvisi li passa lei
        # (la pagina chiede ancora al server se qui Jack sta rispondendo, e la risposta tarda: l'inizio arrivato intanto non si perde)
        await s.valuta("{ const w = f(); const v = w.fetch; w.__fetch = v; w.fetch = async (u, ...a) => { const r = await v.call(w, u, ...a); if (String(u).includes('/api/chat/in-corso')) await new Promise((ok) => setTimeout(ok, 1500)); return r; }; } 1")
        await s.valuta(f"f().apriConversazione({json.dumps(con)}).then(() => 1)")
        in_corso = web_comune._IN_CORSO.setdefault(U, {})
        in_corso[con] = time.time()
        storage.salva_messaggio(con, "user", "aggiungi il menu")
        diretta.inizio(U, con, "aggiungi il menu")
        diretta.pezzo(U, con, "testo", "Ci sto lavorando")
        in_chat = "f().document.getElementById('messaggi').textContent"
        chk("il riquadro la vede arrivare", await s.finche(in_chat + ".includes('Ci sto lavorando')"), await s.valuta(in_chat))
        diretta.pezzo(U, con, "testo", " da un po'")
        await s.valuta("f().fetch = f().__fetch; 1")
        chk("un pezzo dopo l'altro", await s.finche(in_chat + ".includes('lavorando da un po')"), await s.valuta(in_chat))
        pc_strumenti.esegui("scrivi", {"cartella": str(CASA / "due"), "chat": con, "titolo": "con", "percorso": "menu.py", "contenuto": "print(3)\n"})
        diretta.pezzo(U, con, "file-pc", json.dumps({"azione": "scrivi_file", "percorso": "menu.py", "nuovo": True}))
        chk("e il suo pannello segue i file", await s.finche(conto + " === '2'"), await s.valuta(conto))
        storage.salva_messaggio(con, "assistant", "Ecco il menu.")
        in_corso.pop(con)
        diretta.fine(U, con)
        chk("alla fine c'e' la risposta", await s.finche(in_chat + ".includes('Ecco il menu.')") and await s.valuta(conto + " === '2'"), await s.valuta(in_chat))

        # ---- Lo stesso con una sessione temporanea: qui insieme alla chat se ne andrebbe anche la copia dei file
        for usarla in (True, False):
            await s.valuta(f"apriConversazione({json.dumps(DUE)}).then(() => 1)")
            await s.finche("JackCode.stato().sessione?.nome === 'due'")
            await s.valuta("JackCode.temporanea().then(() => 1)")
            chk("la copia nasce", await s.finche("conversazioneAttivaId?.startsWith('tmp-') && JackCode.stato().sessione?.luogo.tipo === 'temporanea'", 25))
            tmp, copia = await s.valuta("[conversazioneAttivaId, JackCode.stato().sessione.luogo.cartella]")
            copia = pathlib.Path(copia)
            if usarla:
                await s.valuta("(JackCode.stato().pannello && JackCode.stato().vista === 'codice') || menuDi(window, 'File')")
                await s.finche("[...document.querySelectorAll('#pannello-pc .ec-voce')].some((b) => b.title === 'main.py')")
                await s.valuta("apriDi(window, 'main.py'); 1")
                await s.finche("testo(window).value.startsWith('print(1)')")
                await s.valuta("scriviDi(window, '# nella copia\\n'); testo(window).dispatchEvent(new KeyboardEvent('keydown', { key: 's', ctrlKey: true, bubbles: true, cancelable: true })); 1")
                await s.finche("schedeDi(window) === 'main.py'")
            await s.valuta(f"apriConversazione({json.dumps(UNO)}).then(() => 1)")
            await asyncio.sleep(1.5)
            resta = await s.valuta(f"[...document.querySelectorAll('.temporanee .voce-conversazione')].some((v) => v.dataset.id === {json.dumps(tmp)})")
            if usarla:
                chk("una copia dove hai cambiato un file resta, nel menu e sul PC", resta and "# nella copia" in (copia / "main.py").read_text(encoding="utf-8"), [resta, copia.exists()])
            else:
                chk("una mai usata se ne va con la sua chat", not resta and not copia.exists(), [resta, copia.exists()])

        chk("nessun errore nella pagina", not s.errori and not await s.fermati(), [s.errori, await s.fermati()])


try:
    asyncio.run(main())
finally:
    shutil.rmtree(CASA, ignore_errors=True)
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
os._exit(0 if ok else 1)
