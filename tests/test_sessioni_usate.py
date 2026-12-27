"""Le sessioni di Jack Code cominciate dal pannello, senza scrivere niente a Jack (app/collegamento_pc.py, app/rotte_code.py): chi ci ha salvato un
file o acceso un programma le ritrova nel menu, e quando le elimina i programmi rimasti accesi sul PC si fermano. Il server e' vero, il PC pure
(app/pc_strumenti.py) ma in una cartella finta; i programmi accesi sono solo Python che dormono."""
import asyncio
import os
import pathlib
import shutil
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update({k: "" for k in ("DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY",
                                   "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY", "BREVO_API_KEY", "RESEND_API_KEY", "RENDER_EXTERNAL_URL",
                                   "VAPID_PRIVATE_KEY_PEM", "VAPID_PUBLIC_KEY", "AMMINISTRATORI", "JACK_PERSONALE")})
CASA = pathlib.Path(tempfile.mkdtemp(prefix="jack_usate_")).resolve()
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", PIANI_ASSEGNATI="verdolini:plus", JACK_PC_DATI=str(CASA / "dati"))

from fastapi.testclient import TestClient  # noqa: E402

from app import attivita, collegamento_pc, config, main, pc_strumenti, preferenze, storage, users  # noqa: E402

assert not config.SUPABASE_URL
ok = True


def chk(nome, vero, extra=""):
    global ok
    print("OK  " if vero else "FAIL", nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


# La cartella di prova sta fra quelle temporanee, che per Jack sono di sistema.
pc_strumenti._casa = lambda: CASA
pc_strumenti._di_sistema = lambda p: False
CHIESTE, ACCESO = [], [True]


async def chiedi(utente, pc, azione, a=None, attesa=0, **_):
    CHIESTE.append((azione, dict(a or {})))
    return await asyncio.to_thread(pc_strumenti.esegui, azione, a or {})


collegamento_pc.chiedi = chiedi
collegamento_pc.collegato = lambda *a: ACCESO[0]
collegamento_pc.sa_attivita = lambda *a: True
U = "verdolini"
users.registra(U, "verdolini@example.com", "password-123", confermata=True)
c = TestClient(main.app)
assert c.post("/login", data={"username": U, "password": "password-123"}, follow_redirects=False).status_code == 303
DORME = f'"{sys.executable}" -c "import time; time.sleep(120)"'


def cartella(nome):
    (CASA / nome).mkdir()
    p = storage.crea_progetto(U, nome, "", "codice")["id"]
    collegamento_pc.imposta_luogo(U, p, "pc1", str(CASA / nome), "sessione")
    return p


def nuova(progetto):
    return c.post("/api/conversations", json={"project_id": progetto}).json()["id"]


def ed(progetto, chat, azione, **a):
    return c.post("/api/code/editor", json={"progetto": progetto, "chat": chat, "azione": azione, **a})


def voce(chat):
    return next((x for x in c.get("/api/conversations").json()["conversations"] if x["id"] == chat), None)


def via(chat, vuota=True):
    return c.delete(f"/api/conversations/{chat}" + ("?solo_vuota=1" if vuota else "")).json()["ok"]


def accesa(n, secondi=6):
    fine = time.time() + secondi
    while attivita._TUTTE[n].accesa and time.time() < fine:
        time.sleep(0.05)
    return attivita._TUTTE[n].accesa


try:
    P = cartella("gioco")
    mai = nuova(P)
    chk("aperta e mai usata: nell'elenco non ha nessun segno, e la pulizia la toglie", not voce(mai).get("usata") and via(mai) and not voce(mai))

    # ------------------------------------------------------------ un file salvato
    A = nuova(P)
    r = ed(P, A, "salva", percorso="src/gioco.py", contenuto="", vista="").json()
    chk("«Nuovo file»: la risposta dice il nome della sessione", r.get("ok") and r.get("usata") == "gioco.py", r)
    v = voce(A)
    chk("e' nell'elenco col suo nome, che Jack potra' riscrivere", v["usata"] and v["title"] == "gioco.py" and not v.get("title_locked"), v)
    chk("la pulizia delle chat vuote non la tocca", via(A) is False and voce(A))
    prima = len(CHIESTE)
    r = ed(P, A, "salva", percorso="src/gioco.py", contenuto="print(1)\n", vista=r["impronta"])
    chk("salvando ancora non si ripete niente", r.status_code == 200 and "usata" not in r.json() and len(CHIESTE) == prima + 1, r.text)

    B = nuova(P)
    r = ed(P, B, "salva", percorso="src/gioco.py", contenuto="", vista="")
    chk("un salvataggio non riuscito non conta", r.status_code == 409 and not voce(B).get("usata") and via(B), r.text)
    piena = nuova(P)
    storage.salva_messaggio(piena, "user", "ciao")
    chk("una chat con dei messaggi non ha bisogno del segno", "usata" not in ed(P, piena, "salva", percorso="a.txt", contenuto="x").json()
        and voce(piena)["title"] == "Nuova chat")
    altrove = nuova(cartella("altro"))
    ed(P, altrove, "salva", percorso="b.txt", contenuto="x")
    ed(P, "sessione-" + P, "salva", percorso="c.txt", contenuto="x")
    chk("ne' una di un altro progetto, ne' una che non c'e'", preferenze.interni(U)[collegamento_pc.USATE] == [A], preferenze.interni(U)[collegamento_pc.USATE])

    # ------------------------------------------------------------ un programma acceso dal Terminale
    T = nuova(P)
    r = ed(P, T, "attivita_avvia", comando=f"{DORME} chiave-segreta-123").json()
    n = r["n"]
    chk("il nome non porta mai il comando intero", r["usata"] == voce(T)["title"] == "Terminale", r)
    chk("e la sessione resta", via(T) is False and voce(T))
    altro = ed(P, A, "attivita_avvia", comando=DORME).json()
    chk("in una sessione che ha gia' un nome il nome resta", "usata" not in altro and voce(A)["title"] == "gioco.py", altro)
    chk("i programmi sono accesi", attivita._TUTTE[n].accesa and attivita._TUTTE[altro["n"]].accesa)
    chk("npm run dev diventa «npm run»", ed(P, nuova(P), "attivita_avvia", comando="npm run dev-che-non-esiste").json().get("usata") == "npm run")

    # ------------------------------------------------------------ eliminandola davvero
    chk("eliminata: il suo programma si ferma", via(T, vuota=False) and not accesa(n))
    chk("quello di un'altra sessione nella stessa cartella no", attivita._TUTTE[altro["n"]].accesa)
    chk("e il segno se ne va", T not in preferenze.interni(U)[collegamento_pc.USATE])
    ACCESO[0] = False
    S = nuova(P)
    CHIESTE.clear()
    storage.salva_messaggio(S, "user", "ciao")
    chk("col PC spento non gli si chiede niente", via(S, vuota=False) and not CHIESTE, CHIESTE)
    ACCESO[0] = True
    r = c.delete(f"/api/projects/{P}?chat=sposta")
    chk("eliminato il progetto si fermano i programmi delle sue sessioni, anche se le chat restano", r.json()["ok"] and voce(A) and not accesa(altro["n"]), r.text)

    P2 = cartella("prove")
    x = ed(P2, nuova(P2), "attivita_avvia", comando=DORME).json()["n"]
    r = c.post("/api/cancella-chat", json={"password": "password-123"}).json()
    chk("«Elimina tutte le chat»: anche", r["eliminate"] > 3 and not c.get("/api/conversations").json()["conversations"] and not accesa(x), r)

    # ------------------------------------------------------------ una sessione online, senza PC
    O = storage.crea_progetto(U, "online", "", "codice")["id"]
    chat = nuova(O)
    r = c.put(f"/api/codice/{O}/file", json={"percorso": "index.html", "contenuto": "", "vista": "", "chat": chat}).json()
    chk("anche coi file su Jack online", r.get("usata") == "index.html" and via(chat) is False and voce(chat)["usata"], r)
finally:
    attivita.ferma_tutte()
    time.sleep(0.5)
    shutil.rmtree(CASA, ignore_errors=True)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
