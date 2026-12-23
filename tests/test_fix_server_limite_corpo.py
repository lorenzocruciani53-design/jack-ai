"""Grandezza delle richieste (app/main.py, _LimiteCorpo). Prima chiunque, senza account, poteva mandare richieste da
100 MB a /login o a «password dimenticata»: quattro o cinque insieme riempivano la memoria del server. Ora: 64 KB per
chi non e' entrato (Stripe e Amazon a parte), 1 MB per gli altri; di piu' solo dove arrivano davvero dei file (chat, voce, Team).
Niente servizi veri: l'app gira in memoria."""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="")
import asyncio
from fastapi.testclient import TestClient
from itsdangerous import URLSafeTimedSerializer
from app import auth, main, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


MB, KB64 = 1024 * 1024, 64 * 1024
L = main._LimiteCorpo
users.registra("dora", "dora@esempio.it", "password-123", confermata=True)
buono = auth.create_session_token("dora", "dispositivo-1")
falso = URLSafeTimedSerializer("un'altra chiave", salt="jack-auth").dumps({"u": "dora", "s": "x"})
vero_tempo = time.time
time.time = lambda: vero_tempo() - auth.COOKIE_MAX_AGE - 3600  # firmato piu' di un anno fa
scaduto = auth.create_session_token("dora", "dispositivo-1")
time.time = vero_tempo


def massimo(percorso, biscotti="", metodo="POST"):
    intestazioni = [(b"cookie", biscotti.encode())] if biscotti else []
    return L(None)._massimo({"type": "http", "method": metodo, "path": percorso, "headers": intestazioni})


# --- Quanto puo' pesare una richiesta, rotta per rotta
con = f"{auth.COOKIE_NAME}={buono}"
ver(L.MASSIMO_NORMALE == MB and L.MASSIMO == 100 * MB and L.MASSIMO_DA_FUORI == KB64, "1 MB di norma, 100 MB per i file, 64 KB da fuori")
for percorso in ("/login", "/registrati", "/api/password-dimenticata", "/api/reset-password", "/p/abc", "/auth/apple/callback", "/"):
    ver(massimo(percorso) == (KB64, False), f"senza account {percorso}: 64 KB", massimo(percorso))
for percorso in ("/alexa", "/alexa/token", "/api/pagamenti/stripe"):
    ver(massimo(percorso) == (MB, False), f"{percorso}, dove scrivono Amazon e Stripe: 1 MB", massimo(percorso))
ver(massimo("/api/chat", con, "GET") == (KB64, False), "chi chiede e basta (GET) non porta niente, nemmeno con l'accesso")
for percorso in ("/api/chat", "/api/voce/trascrivi", "/api/team/logo", "/api/team/file", "/api/team/storico",
                 "/api/team/importa/clienti/anagrafica"):
    ver(massimo(percorso) == (KB64, True), f"{percorso} senza accesso: 64 KB, e si sa che manca l'accesso", massimo(percorso))
    ver(massimo(percorso, con) == (100 * MB, False), f"{percorso} con l'accesso: 100 MB (i file passano)", massimo(percorso, con))
ver(massimo("/api/code/editor", con) == (10 * MB, False) and massimo("/api/code/editor") == (KB64, True),
    "editor di Jack Code: 10 MB con l'accesso (file fino a 2 milioni di caratteri), 64 KB senza")
ver(massimo("/api/team/righe/lavori/interventi", con) == (16 * MB, False) and massimo("/api/team/righe/lavori/interventi") == (KB64, True),
    "schede del Team (con le foto fatte senza rete): 16 MB con l'accesso, 64 KB senza")
for percorso in ("/api/preferenze", "/api/memoria", "/api/team", "/api/team/chat", "/api/codice/p1/file", "/api/lavagna/modifica",
                 "/api/chat/ferma", "/api/chattanooga"):
    ver(massimo(percorso, con) == (MB, False), f"{percorso} anche con l'accesso: 1 MB (solo testo)", massimo(percorso, con))
ver(massimo("/api/chat", f"{auth.COOKIE_NAME}=inventato") == (KB64, True), "accesso inventato: 64 KB")
ver(massimo("/api/chat", f"{auth.COOKIE_NAME}={falso}") == (KB64, True), "accesso firmato con un'altra chiave: 64 KB")
ver(massimo("/api/chat", f"{auth.COOKIE_NAME}={scaduto}") == (KB64, True), "accesso firmato piu' di un anno fa: 64 KB")
ver(massimo("/api/chat", f"altro=1; path=x; {con}; rotto") == (100 * MB, False),
    "altri cookie scritti male accanto a quello di Jack: l'accesso si riconosce lo stesso (come fanno le rotte)")
ver(main._accesso_firmato({"type": "http"}) is False, "richiesta senza intestazioni: nessun errore, limite piccolo")


# --- Il rifiuto arriva prima di leggere, anche per chi non dice la lunghezza
async def prova(percorso, lunghezza, pezzi, biscotti=""):
    inviati, letti = [], [0]

    async def app_finta(scope, receive, send):
        while True:
            m = await receive()
            letti[0] += len(m.get("body") or b"")
            if not m.get("more_body"):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    coda = [{"type": "http.request", "body": p, "more_body": i < len(pezzi) - 1} for i, p in enumerate(pezzi)]

    async def receive():
        return coda.pop(0)

    async def send(m):
        inviati.append(m)

    intestazioni = ([(b"content-length", str(lunghezza).encode())] if lunghezza else []) + (
        [(b"cookie", biscotti.encode())] if biscotti else [])
    await L(app_finta)({"type": "http", "path": percorso, "headers": intestazioni}, receive, send)
    return inviati[0]["status"], inviati[1]["body"].decode(), letti[0]


stato, corpo, letti = asyncio.run(prova("/login", 2 * MB, [b"x"]))
ver(stato == 413 and "troppo grande" in corpo and letti == 0, "/login da 2 MB: rifiutata senza leggere niente", (stato, corpo, letti))
stato, corpo, letti = asyncio.run(prova("/api/password-dimenticata", 0, [b"x" * (40 * 1024)] * 3))
ver(stato == 413 and letti <= 2 * 40 * 1024, "senza lunghezza dichiarata: si ferma appena supera 64 KB", (stato, letti))
stato, corpo, letti = asyncio.run(prova("/login", 60 * 1024, [b"x" * (60 * 1024)]))
ver(stato == 200 and letti == 60 * 1024, "sotto 64 KB passa", (stato, letti))
stato, corpo, letti = asyncio.run(prova("/api/pagamenti/stripe", 900 * 1024, [b"x" * (900 * 1024)]))
ver(stato == 200 and letti == 900 * 1024, "un avviso di Stripe da 900 KB passa", (stato, letti))
stato, corpo, letti = asyncio.run(prova("/api/chat", 5 * MB, [b"x"]))
ver(stato == 401 and "non autenticato" in corpo and letti == 0,
    "un file alla chat senza accesso: «non autenticato» come direbbe la rotta, senza leggerlo", (stato, corpo, letti))
stato, corpo, letti = asyncio.run(prova("/api/chat", 0, [b"x" * MB] * 5, con))
ver(stato == 200 and letti == 5 * MB, "un file da 5 MB alla chat con l'accesso: passa", (stato, letti))
stato, corpo, letti = asyncio.run(prova("/api/chat", 101 * MB, [b"x"], con))
ver(stato == 413 and "100 MB" in corpo and letti == 0, "oltre 100 MB anche con l'accesso: rifiutata", (stato, corpo))
stato, corpo, letti = asyncio.run(prova("/api/code/editor", 11 * MB, [b"x"], con))
ver(stato == 413 and "100 MB" not in corpo, "editor oltre 10 MB: rifiutata (senza parlare di 100 MB)", (stato, corpo))

# --- Con l'app vera: le stesse cose passando da tutte le rotte
anonimo = TestClient(main.app, follow_redirects=False)
grande = "x" * (2 * MB)
r = anonimo.post("/api/password-dimenticata", json={"email": grande})
ver(r.status_code == 413 and r.json().get("error") == "Richiesta troppo grande.", "«password dimenticata» da 2 MB senza account: 413", (r.status_code, r.text[:120]))
r = anonimo.post("/login", data={"username": "dora@esempio.it", "password": grande})
ver(r.status_code == 413, "/login da 2 MB: 413", r.status_code)
r = anonimo.post("/registrati", data={"email": "nuova@esempio.it", "password": grande})
ver(r.status_code == 413, "/registrati da 2 MB: 413", r.status_code)


def a_pezzi():
    for _ in range(3):
        yield b"x" * (600 * 1024)


r = anonimo.post("/api/password-dimenticata", content=a_pezzi(), headers={"content-type": "application/json"})
ver(r.status_code == 413, "a pezzi, senza dire la lunghezza: 413 anche passando dall'app vera", (r.status_code, r.text[:120]))
r = anonimo.post("/api/chat", data={"message": "ciao"}, files={"file": ("foto.jpg", b"x" * (2 * MB), "image/jpeg")})
ver(r.status_code == 401 and r.json().get("error") == "non autenticato", "foto da 2 MB alla chat senza account: 401", (r.status_code, r.text[:120]))
r = anonimo.post("/api/team/file?tipo=foto", content=b"x" * (2 * MB), headers={"content-type": "image/jpeg"})
ver(r.status_code == 401, "foto da 2 MB al Team senza account: 401", r.status_code)
r = anonimo.post("/api/preferenze", json={"nome": "x" * 100_000})
ver(r.status_code == 401, "100 KB a una rotta che vuole l'accesso: 401", r.status_code)
r = anonimo.post("/api/password-dimenticata", json={"email": "nessuno@esempio.it"})
ver(r.status_code not in (401, 413), "una richiesta normale senza account passa", r.status_code)

dentro = TestClient(main.app, follow_redirects=False)
r = dentro.post("/login", data={"username": "dora@esempio.it", "password": "password-123"})
ver(dentro.get("/api/whoami").status_code == 200, "accesso normale: funziona", r.status_code)
foto = "data:image/jpeg;base64," + "A" * 290_000
r = dentro.patch("/api/preferenze", json={"foto_profilo": foto})
ver(r.status_code == 200, "la foto del profilo (il JSON piu' grande dell'app, ~300 KB) passa", (r.status_code, r.text[:160]))
r = dentro.patch("/api/preferenze", json={"foto_profilo": "data:image/jpeg;base64," + grande})
ver(r.status_code == 413 and r.json().get("error") == "Richiesta troppo grande.", "un JSON da 2 MB dove non servono file: 413 anche con l'accesso", r.status_code)
# I file veri arrivano alle rotte (che poi rispondono a modo loro: qui dora non ha un Team, quindi un errore della rotta).
for percorso in ("/api/team/file?tipo=foto", "/api/team/logo", "/api/team/storico?nome=fatture.zip", "/api/team/importa/clienti/anagrafica?nome=clienti.csv"):
    r = dentro.post(percorso, content=b"x" * (3 * MB), headers={"content-type": "application/octet-stream"})
    ver(r.status_code not in (401, 413), f"file da 3 MB a {percorso.split('?')[0]} con l'accesso: arriva alla rotta", (r.status_code, r.text[:120]))
r = dentro.post("/api/team/righe/lavori/interventi", json={"azione": "aggiungi", "valori": {"foto": ["data:image/jpeg;base64," + grande]}})
ver(r.status_code not in (401, 413), "scheda del Team con una foto fatta senza rete (2 MB): arriva alla rotta", (r.status_code, r.text[:120]))
# Un vocale vuoto: lo rifiuta la rotta (prima di trascrivere qualcosa), non il limite. I file grandi mandati alla chat
# da chi e' dentro li provano gia' tests/test_allegati.py (21 MB) e tests/test_foto.py.
r = dentro.post("/api/voce/trascrivi", data={"lingua": "it"}, files={"audio": ("voce.webm", b"", "audio/webm")})
ver(r.status_code not in (401, 413), "un vocale con l'accesso: arriva alla rotta", (r.status_code, r.text[:120]))
r = anonimo.post("/api/voce/trascrivi", data={"lingua": "it"}, files={"audio": ("voce.webm", b"x" * (2 * MB), "audio/webm")})
ver(r.status_code == 401, "un vocale da 2 MB senza account: 401", r.status_code)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
