import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import os, sys, shutil
os.environ["DATI_LOCALI_DIR"] = str(TEMP / "jacklan/dati")
sys.path.insert(0, str(RADICE))
import httpx
from app import telefono
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

ip = telefono.ip_locale()
chk("IP locale trovato", bool(ip), str(ip))
LAN = f"http://{ip}:8132"; LOC = "http://127.0.0.1:8132"

def login(base, user="lorenzo.cruciani", pw="testpass"):
    c = httpx.Client(base_url=base, timeout=15)
    r = c.post("/login", data={"username": user, "password": pw})
    return c, r

# 1) dalla rete di casa (come il telefono): login e chat ok, controllo PC e impostazione telefono NO
c, r = login(LAN)
chk("telefono: login via LAN ok", r.status_code in (200, 303) and c.cookies, str(r.status_code))
chk("telefono: chat ok", c.post("/api/chat", data={"message": "ciao"}).json().get("reply") == "ok dal telefono")
chk("telefono: controllo PC non disponibile", c.get("/api/pc/stato").json()["disponibile"] is False)
t = c.get("/api/telefono/stato").json()
chk("telefono: non puo' cambiare l'impostazione", t["disponibile"] is False, str(t))
chk("telefono: POST imposta rifiutato", c.post("/api/telefono/imposta", json={"attivo": True}).status_code == 403)

# 2) dal PC stesso
c2, r = login(LOC)
chk("PC: controllo PC disponibile", c2.get("/api/pc/stato").json()["disponibile"] is True)
chk("PC: host strano (tunnel) -> NON disponibile", httpx.Client(base_url=LOC, cookies=c2.cookies, headers={"Host": "abc.trycloudflare.com"}).get("/api/pc/stato").json()["disponibile"] is False)
chk("PC: con X-Forwarded-For -> NON disponibile", httpx.Client(base_url=LOC, cookies=c2.cookies, headers={"X-Forwarded-For": "1.2.3.4"}).get("/api/pc/stato").json()["disponibile"] is False)
chk("PC: con CF-Connecting-IP -> NON disponibile", httpx.Client(base_url=LOC, cookies=c2.cookies, headers={"CF-Connecting-IP": "1.2.3.4"}).get("/api/pc/stato").json()["disponibile"] is False)
chk("PC: Host 'localhost' ok", httpx.Client(base_url=LOC, cookies=c2.cookies, headers={"Host": "localhost:8132"}).get("/api/pc/stato").json()["disponibile"] is True)
chk("PC: Host con IP LAN -> NON disponibile", httpx.Client(base_url=LOC, cookies=c2.cookies, headers={"Host": f"{ip}:8132"}).get("/api/pc/stato").json()["disponibile"] is False)

t = c2.get("/api/telefono/stato").json()
chk("PC: stato telefono, ascolto in rete (server avviato 0.0.0.0)", t["disponibile"] and t["richiesto"] is False, str(t)[:200])
r = c2.post("/api/telefono/imposta", json={"attivo": True}).json()
chk("PC: attivazione scrive il flag", r["richiesto"] is True and os.path.exists(str(TEMP / "jacklan/dati/rete_locale.flag")))
os.environ["JACK_ASCOLTO"] = "0.0.0.0"
t = c2.get("/api/telefono/stato").json()
chk("PC: attivo ora + indirizzo + QR svg", t["attivo"] and t["url"] == f"http://{ip}:8132" and t["qr"].lstrip().startswith("<svg"), str(t)[:160])
chk("la pagina chat si apre dalla LAN", c.get("/chat").status_code == 200)
chk("PWA manifest raggiungibile dalla LAN", c.get("/static/manifest.json").status_code == 200)
r = c2.post("/api/telefono/imposta", json={"attivo": False}).json()
chk("PC: spegnimento toglie il flag", r["richiesto"] is False and not os.path.exists(str(TEMP / "jacklan/dati/rete_locale.flag")))

# 3) blocco dopo tentativi sbagliati
cx = httpx.Client(base_url=LAN, timeout=15)
codici = [cx.post("/login", data={"username": "lorenzo.cruciani", "password": "sbagliata"}).status_code for _ in range(6)]
chk("5 errori poi 429", codici == [401] * 5 + [429], str(codici))
r = cx.post("/login", data={"username": "lorenzo.cruciani", "password": "testpass"})
chk("anche la password giusta e' bloccata durante il blocco", r.status_code == 429 and "Troppi tentativi" in r.text)
r = cx.post("/login", data={"username": "gianluca.neroni", "password": "boh"})
chk("un altro utente non e' bloccato (solo 401)", r.status_code == 401)
chk("da un altro indirizzo (loopback) il login giusto funziona", login(LOC)[1].status_code in (200, 303))

# 4) il blocco non si aggira inventando X-Forwarded-For dalla rete (peer non locale: l'intestazione si ignora)
cy = httpx.Client(base_url=LAN, timeout=15, headers={})
codici = []
for i in range(7):
    codici.append(cy.post("/login", data={"username": "gianluca.neroni", "password": "no"}, headers={"X-Forwarded-For": f"9.9.9.{i}"}).status_code)
chk("XFF inventato non aggira il blocco", 429 in codici, str(codici))
r = cy.get("/chat")
chk("intestazioni di sicurezza presenti", r.headers.get("x-content-type-options") == "nosniff" and r.headers.get("x-frame-options") == "SAMEORIGIN" and r.headers.get("referrer-policy") == "same-origin", str(dict(r.headers)))

r = httpx.post(LOC + "/login", data={"username": "lorenzo.cruciani", "password": "testpass"}, headers={"X-Forwarded-Proto": "https"}, follow_redirects=False)
chk("su https il cookie e' Secure", "secure" in r.headers.get("set-cookie", "").lower(), r.headers.get("set-cookie", ""))
r = httpx.post(LOC + "/login", data={"username": "lorenzo.cruciani", "password": "testpass"}, follow_redirects=False)
chk("su http il cookie NON e' Secure (altrimenti non funzionerebbe)", r.status_code in (303,) and "secure" not in r.headers.get("set-cookie", "").lower(), r.headers.get("set-cookie", ""))
sys.exit(0 if ok else 1)
