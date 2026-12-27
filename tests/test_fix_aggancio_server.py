"""Agganci del controllo completo (parte server):
1. Il controllo della sessione si fa in un thread prima di ogni rotta (scalda_sessione collegata all'app).
2. PIN: «in pausa? -> prova -> conta l'errore» in un passo solo; con tante richieste insieme non passano tutte.
3. Password controllata in un thread (eliminare l'account, cancellare memoria e chat, PIN dimenticato).
4. File del Team: chi manda troppo si ferma prima di leggere tutto in memoria.
5. Jack Code, editor: un comando che cancella il disco non parte.
6. Lavori: «Ferma» scrive in chat da un thread e ferma il task in modo sicuro anche da un'altra rotta.
7. Testi: ripresa «da dove ero rimasto», commento senza nomi di altre AI, avviso sul Team senza chi decide.
Nessun servizio vero: database finto in memoria."""
import asyncio, os, pathlib, re, sys, threading, time
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  SITE_URL="", IP_DA_INTESTAZIONE="", GOOGLE_CLIENT_ID="", APPLE_CLIENT_ID="", OPENROUTER_API_KEY="",
                  BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="")
import httpx
from app import auth, collegamento_pc, config, lavori, main, memoria, piani, rotte_accesso as ra, rotte_code, storage, users

assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


CICLO = threading.main_thread()
for nome in ("pia", "rino", "teo", "ada"):
    users.registra(nome, f"{nome}@esempio.it", f"password-{nome}", confermata=True)


def dentro(utente: str) -> dict:
    return {"cookie": f"{auth.COOKIE_NAME}={auth.create_session_token(utente)}"}


def cliente() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="https://testserver")


# ------------------------------------------------------------------ 1. sessione controllata in un thread
from app.web_comune import scalda_sessione
ver(any(getattr(d, "dependency", None) is scalda_sessione for d in main.app.router.dependencies),
    "scalda_sessione e' una dipendenza di tutta l'app")
letture: list[bool] = []
vera_lettura = auth.read_session


def lettura_spia(gettone):
    letture.append(threading.current_thread() is CICLO)
    return vera_lettura(gettone)


auth.read_session = lettura_spia


async def una(metodo, percorso, **opzioni):
    async with cliente() as c:
        return await c.request(metodo, percorso, **opzioni)


r = asyncio.run(una("POST", "/api/pin/blocca", headers=dentro("pia")))
ver(r.status_code == 200 and letture and letture[0] is False, "la prima lettura della sessione avviene fuori dal ciclo di tutti",
    r.status_code, letture)
auth.read_session = vera_lettura

# ------------------------------------------------------------------ 2. PIN: tante richieste sbagliate insieme
users.imposta_pin("rino", "1234")
vero_verifica_pin = users.verifica_pin
fili_pin: list[bool] = []


def verifica_lenta(user, pin):
    fili_pin.append(threading.current_thread() is CICLO)
    time.sleep(0.05)
    return vero_verifica_pin(user, pin)


users.verifica_pin = verifica_lenta


async def tante(percorso, corpo, n=12):
    async with cliente() as c:
        return await asyncio.gather(*[c.post(percorso, json=corpo, headers=dentro("rino")) for _ in range(n)])


ra._TENTATIVI_PIN.pop("rino", None)
risposte = asyncio.run(tante("/api/pin/sblocca", {"pin": "9999"}))
errati = sum(1 for x in risposte if x.status_code == 401)
pause = sum(1 for x in risposte if x.status_code == 429)
ver(errati == ra._MAX_TENTATIVI_PIN and pause == len(risposte) - errati,
    "sblocca: con 12 PIN sbagliati insieme ne vengono provati solo 5, gli altri trovano la pausa", errati, pause)
ver(fili_pin and not any(fili_pin), "il PIN si controlla sempre in un thread")
r = asyncio.run(una("POST", "/api/pin/sblocca", json={"pin": "1234"}, headers=dentro("rino")))
ver(r.status_code == 429, "in pausa anche il PIN giusto aspetta", r.status_code)

ra._TENTATIVI_PIN.pop("rino", None)
risposte = asyncio.run(tante("/api/pin/imposta", {"pin": "5678", "attuale": "0000"}))
errati = sum(1 for x in risposte if x.status_code == 401)
ver(errati == ra._MAX_TENTATIVI_PIN and all(x.status_code in (401, 429) for x in risposte),
    "imposta: lo stesso limite col PIN attuale sbagliato", errati)
ra._TENTATIVI_PIN.pop("rino", None)
r = asyncio.run(una("POST", "/api/pin/imposta", json={"pin": "5678", "attuale": "1234"}, headers=dentro("rino")))
ver(r.status_code == 200 and vero_verifica_pin("rino", "5678"), "col PIN attuale giusto si cambia", r.status_code, r.text)
r = asyncio.run(una("POST", "/api/pin/sblocca", json={"pin": "5678"}, headers=dentro("rino")))
ver(r.status_code == 200 and "rino" not in ra._TENTATIVI_PIN, "PIN giusto: si sblocca e gli errori si azzerano", r.status_code)
users.verifica_pin = vero_verifica_pin

# ------------------------------------------------------------------ 3. password controllata in un thread
vera_password = users.verifica_password
fili_password: list[bool] = []


def password_spia(user, pw):
    fili_password.append(threading.current_thread() is CICLO)
    return vera_password(user, pw)


users.verifica_password = password_spia
for percorso, corpo in (("/api/elimina-account", {"conferma": "ELIMINA", "password": "sbagliata"}),
                        ("/api/memoria/cancella-tutto", {"password": "sbagliata"}),
                        ("/api/cancella-chat", {"password": "sbagliata"}),
                        ("/api/pin/dimenticato", {"pin": "4321", "password": "sbagliata"})):
    fili_password.clear()
    ra._TENTATIVI_PIN.pop("pw:teo", None)
    users.imposta_pin("teo", "1111")
    r = asyncio.run(una("POST", percorso, json=corpo, headers=dentro("teo")))
    ver(r.status_code == 401 and fili_password and not any(fili_password),
        f"{percorso}: password sbagliata controllata in un thread", r.status_code, fili_password)

# Con la password giusta: la memoria e le chat si cancellano davvero (ora da un thread).
ra._TENTATIVI_PIN.pop("pw:teo", None)
c1 = storage.crea_conversazione("teo")["id"]
storage.salva_messaggio(c1, "user", "ciao")
r = asyncio.run(una("POST", "/api/cancella-chat", json={"password": "password-teo"}, headers=dentro("teo")))
ver(r.status_code == 200 and r.json().get("eliminate", 0) >= 1 and not storage.elenca_conversazioni("teo"),
    "cancella-chat con la password giusta elimina le chat", r.status_code, r.text)
r = asyncio.run(una("POST", "/api/memoria/cancella-tutto", json={"password": "password-teo"}, headers=dentro("teo")))
ver(r.status_code == 200 and "eliminate" in r.json(), "cancella-tutto con la password giusta risponde", r.status_code, r.text)
users.verifica_password = vera_password

# ------------------------------------------------------------------ 4. file del Team troppo grandi
r = asyncio.run(una("POST", "/api/team/logo", content=b"x" * (8 * 1024 * 1024 + 10), headers=dentro("ada")))
ver(r.status_code == 400 and "8 MB" in r.json().get("error", ""), "logo oltre 8 MB: rifiutato", r.status_code, r.text)

prodotti = [0]


async def pezzi(quanti, grandezza=1024 * 1024):
    for _ in range(quanti):
        prodotti[0] += 1
        yield b"y" * grandezza


for percorso, massimo in (("/api/team/file", 15), ("/api/team/importa/m/s", 20), ("/api/team/storico", 50)):
    prodotti[0] = 0
    r = asyncio.run(una("POST", percorso, content=pezzi(massimo + 20), headers=dentro("ada")))
    ver(r.status_code == 400 and f"{massimo} MB" in r.json().get("error", "") and prodotti[0] <= massimo + 2,
        f"{percorso} senza lunghezza dichiarata: si ferma appena supera {massimo} MB", r.status_code, r.text[:80], prodotti[0])

# ------------------------------------------------------------------ 5. Jack Code: comandi che cancellano il disco
mandati: list = []


visti: list = []


async def chiedi_finto(user, pc, azione, a, attesa=0):
    visti.append(a)
    mandati.append(a.get("comando"))
    return {"ok": True, "uscita": ""}


vero_ammette, vero_luogo, vero_chiedi = piani.ammette, collegamento_pc.luogo, collegamento_pc.chiedi
piani.ammette = lambda user, cosa: True
collegamento_pc.luogo = lambda user, pid: {"cartella": "C:\\progetti\\sito", "pc": "pc1"}
collegamento_pc.chiedi = chiedi_finto
r = asyncio.run(una("POST", "/api/code/editor", json={"progetto": "p1", "azione": "comando", "comando": "format c: /q"},
                    headers=dentro("ada")))
ver(r.status_code == 400 and not mandati, "editor: «format c:» non arriva al PC", r.status_code, mandati)
r = asyncio.run(una("POST", "/api/code/editor", json={"progetto": "p1", "azione": "avvia", "comando": "rm -rf /"},
                    headers=dentro("ada")))
ver(r.status_code == 400 and not mandati, "editor: «rm -rf /» non arriva al PC", r.status_code, mandati)
r = asyncio.run(una("POST", "/api/code/editor", json={"progetto": "p1", "azione": "comando", "comando": "npm test"},
                    headers=dentro("ada")))
ver(r.status_code == 200 and mandati == ["npm test"], "editor: un comando normale parte come prima", r.status_code, mandati)
# Un comando lungo: intero o niente (prima ne partivano i primi 2.000 caratteri), e i divieti guardano anche il fondo
vero_sa, collegamento_pc.sa_attivita = collegamento_pc.sa_attivita, lambda user, pc: True
lungo = "echo " + "x" * 5000
for azione in ("comando", "attivita_avvia"):
    corpo = {"progetto": "p1", "chat": "a", "azione": azione}
    mandati.clear()
    r = asyncio.run(una("POST", "/api/code/editor", json={**corpo, "comando": lungo}, headers=dentro("ada")))
    ver(r.status_code == 200 and mandati == [lungo], f"{azione}: un comando lungo parte intero", r.status_code, [len(x) for x in mandati])
    mandati.clear()
    r = asyncio.run(una("POST", "/api/code/editor", json={**corpo, "comando": "echo " + "x" * 8000}, headers=dentro("ada")))
    ver(r.status_code == 400 and not mandati and "troppo lungo" in r.json()["error"], f"{azione}: troppo lungo si dice, non si taglia", r.text[:120])
    r = asyncio.run(una("POST", "/api/code/editor", json={**corpo, "comando": lungo + " && format c: /q"}, headers=dentro("ada")))
    ver(r.status_code == 400 and not mandati and "cancellerebbe" in r.json()["error"], f"{azione}: il divieto vale anche in fondo a un comando lungo", r.text[:120])
r = asyncio.run(una("POST", "/api/code/editor", json={"progetto": "p1", "chat": "a", "azione": "attivita_scrivi", "numero": 1, "testo": "x" * 4001},
                    headers=dentro("ada")))
ver(r.status_code == 400 and not mandati and "troppo lungo" in r.json()["error"], "e nemmeno quello scritto a un programma arriva a pezzi", r.text[:120])
collegamento_pc.sa_attivita = vero_sa
r = asyncio.run(una("POST", "/api/code/editor", json={"progetto": "p1", "chat": "a", "azione": "attivita_leggi", "numero": 3, "da": 5, "coda": True}, headers=dentro("ada")))
ver(r.status_code == 200 and visti[-1]["coda"] is True and visti[-1]["da"] == 5, "chi apre le scritte di un programma acceso da tempo chiede le ultime", visti[-1])
corpo = {"progetto": "p1", "chat": "a", "azione": "attivita_avvia", "comando": "set PORT=4000"}
asyncio.run(una("POST", "/api/code/editor", json={**corpo, "scheda": "s" * 50, "prepara": True, "pronta": True}, headers=dentro("ada")))
con = visti[-1]
asyncio.run(una("POST", "/api/code/editor", json={**corpo, "prepara": "si"}, headers=dentro("ada")))
ver((con["scheda"], con["prepara"], con["pronta"]) == ("s" * 40, True, True) and (visti[-1]["scheda"], visti[-1]["prepara"], visti[-1]["pronta"]) == ("", False, False),
    "«set PORT=4000» arriva al PC con la sua scheda; da una pagina di prima e' un comando come gli altri", (con, visti[-1]))
# Una riga in piu' passi: li prende tutti il PC, e i divieti la guardano intera
corpo["comando"] = "npm install"
asyncio.run(una("POST", "/api/code/editor", json={**corpo, "passi": [{"comando": 'cd /d "sito"', "prepara": True}, {"comando": "npm start"}, "x"]}, headers=dentro("ada")))
con = visti[-1]
asyncio.run(una("POST", "/api/code/editor", json={**corpo, "passi": 7}, headers=dentro("ada")))
ver(con["comando"] == "npm install" and con["passi"] == [{"comando": 'cd /d "sito"', "prepara": True}, {"comando": "npm start", "prepara": False}] and visti[-1]["passi"] == [],
    "il resto della riga arriva al PC insieme al primo comando", (con, visti[-1]))
mandati.clear()
r = asyncio.run(una("POST", "/api/code/editor", json={**corpo, "passi": [{"comando": 'cd /d "C:\\"', "prepara": True}, {"comando": "format c: /q"}]}, headers=dentro("ada")))
ver(r.status_code == 400 and not mandati and "cancellerebbe" in r.json()["error"], "e un passo vietato ferma tutta la riga prima che parta", r.text[:120])
piani.ammette, collegamento_pc.luogo, collegamento_pc.chiedi = vero_ammette, vero_luogo, vero_chiedi

# ------------------------------------------------------------------ 6. lavori: «Ferma»
fili_salva: list[bool] = []
vero_salva = storage.salva_messaggio


def salva_spia(*a, **k):
    fili_salva.append(threading.current_thread() is CICLO)
    return vero_salva(*a, **k)


async def lavoro_lungo(lav):
    await asyncio.sleep(30)


async def prova_ferma():
    storage.salva_messaggio = salva_spia
    vero_esegui = lavori._esegui
    lavori._esegui = lavoro_lungo
    try:
        conv = storage.crea_conversazione("pia")["id"]
        # dal ciclo (lo strumento di Jack): il task si ferma, la scrittura va in un thread
        lav = lavori.avvia("pia", "Ricerca lunga", conv)
        await asyncio.sleep(0.05)
        task = lavori._TASK.get(lav["id"])
        fili_salva.clear()
        ver(lavori.ferma("pia", lav["id"]), "ferma dal ciclo: riuscito")
        await asyncio.sleep(0.3)
        ver(task is not None and task.cancelled(), "ferma dal ciclo: il task e' fermato")
        ver(fili_salva and not any(fili_salva), "ferma dal ciclo: il messaggio in chat si scrive in un thread", fili_salva)
        ver(any("Ho fermato il lavoro" in (m.get("content") or "") for m in storage.messaggi(conv, limit=50)),
            "ferma dal ciclo: in chat resta scritto")
        # da una rotta normale (un thread senza ciclo): il task si ferma passando dal suo ciclo
        lav2 = lavori.avvia("pia", "Altra ricerca", conv)
        await asyncio.sleep(0.05)
        task2 = lavori._TASK.get(lav2["id"])
        esito = await asyncio.to_thread(lavori.ferma, "pia", lav2["id"])
        await asyncio.sleep(0.2)
        ver(esito and task2 is not None and task2.cancelled(), "ferma da un thread: il task e' fermato in modo sicuro")
    finally:
        lavori._esegui = vero_esegui
        storage.salva_messaggio = vero_salva


asyncio.run(prova_ferma())

# ------------------------------------------------------------------ 7. testi
sorgente_lavori = (RADICE / "app" / "lavori.py").read_text(encoding="utf-8")
ver("lo riprendo da dove ero rimasto" in sorgente_lavori and "lo riprendo da capo" not in sorgente_lavori,
    "ripresa dopo un riavvio: «da dove ero rimasto»")
ver("_ciclo_sveglia" not in (RADICE / "app" / "lavori.py").read_text(encoding="utf-8"), "lavori.py: commento col ciclo giusto")
js = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver("come in Claude" not in js, "impostazioni.js: niente nome di un'altra AI nel commento della ricarica")
ver("async function avvisoTeamSenzaCapo" in js and "await avvisoTeamSenzaCapo()" in js
    and re.search(r"Prima nomina un amministratore nella pagina del Team", js),
    "elimina account: avviso se il Team resta senza chi decide")
# L'avviso e' un paragrafo suo, non attaccato alla nota: se no il testo intero non si troverebbe tra le traduzioni.
ver('h("p", { class: "imp-nota" }, avvisoTeam)' in js and "avvisoTeam + " not in js,
    "elimina account: l'avviso del Team e' un testo a se', che si traduce")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
