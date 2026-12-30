"""I limiti «per rete» (5 iscrizioni l'ora, 15 password sbagliate) contano la persona giusta, e l'indirizzo IP non
finisce mai in chiaro nel database.
1. Su Render in fondo a X-Forwarded-For ci sono i passaggi di Cloudflare e di Render, uguali per tutti: contando
   l'ultimo valore, cinque iscrizioni di chiunque fermavano le iscrizioni di tutti. Ora conta chi ha chiamato davvero,
   e chi chiama non puo' inventarselo.
2. Nel database (riga «_tentativi») resta solo un'impronta dell'indirizzo fatta con la chiave segreta, e solo finche'
   serve; le righe di prima, con l'indirizzo in chiaro, non si ricaricano e non danno errori.
3. Un ufficio ha un indirizzo solo: chi e' stato invitato in un Team si iscrive anche dopo le cinque dell'ora, gli altri
   no, e da li' non si possono provare indirizzi all'infinito per scoprire chi e' stato invitato.
4. L'informativa privacy dice come stanno le cose (indirizzo, voce, motori di ricerca), e .env.example dice quale
   chiave di Supabase serve davvero.
Nessun servizio vero."""
import os, pathlib, re, sys, time
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  SITE_URL="", IP_DA_INTESTAZIONE="", GOOGLE_CLIENT_ID="", APPLE_CLIENT_ID="", OPENROUTER_API_KEY="",
                  BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="")
from fastapi.testclient import TestClient
from starlette.requests import Request
from app import auth, config, main, preferenze, rotte_accesso as ra, team, tentativi, users, web_comune as wc
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def richiesta(intestazioni: dict, diretto: str = "10.201.0.2") -> Request:
    return Request({"type": "http", "method": "GET", "path": "/", "query_string": b"", "scheme": "https",
                    "server": ("testserver", 443), "client": (diretto, 4321),
                    "headers": [(k.lower().encode(), v.encode()) for k, v in intestazioni.items()]})


ANNA, BRUNO = "93.34.12.7", "151.38.200.41"           # due persone, da due case diverse
CLOUDFLARE, RENDER = "172.70.38.11", "10.201.5.9"     # i passaggi in mezzo: uguali per tutti
tentativi.carica()  # come all'avvio: da qui in poi i registri si salvano

# ------------------------------------------------------------------ 1. quale valore di X-Forwarded-For conta
d = wc._da_inoltro
ver(d("") == "" and d(ANNA) == ANNA, "niente intestazione: niente; un solo valore: quello")
ver(d(f"{ANNA}, {CLOUDFLARE}, {RENDER}", ANNA) == ANNA and d(f"{BRUNO}, {CLOUDFLARE}, {RENDER}", BRUNO) == BRUNO,
    "Render: dietro gli stessi passaggi, due persone restano due persone")
ver(d(f"{ANNA}, {CLOUDFLARE}, {RENDER}") == ANNA, "anche senza CF-Connecting-IP: si saltano i passaggi di Cloudflare e di Render")
ver(d(f"{ANNA}, {RENDER}") == ANNA and d(f"{ANNA}, 10.0.0.1, 192.168.3.4, 127.0.0.1") == ANNA,
    "si saltano gli indirizzi interni in fondo")
ver(d(f"8.8.4.4, 1.2.3.4, {ANNA}, {CLOUDFLARE}, {RENDER}", ANNA) == ANNA and d(f"8.8.4.4, {ANNA}, {RENDER}") == ANNA
    and d(f"8.8.4.4, {ANNA}") == ANNA, "i valori inventati da chi chiama (a sinistra) non contano")
ver(d(f"6.6.6.6, 2a06:98c0:3600::103, {CLOUDFLARE}, {RENDER}", "2a06:98c0:3600::103") == "2a06:98c0:3600::103",
    "chi chiama dalla rete di Cloudflare non puo' farsi passare per un altro: vale quello che scrive Cloudflare")
ver(d(RENDER) == RENDER and d("192.168.1.5") == "192.168.1.5" and d(f"10.0.0.9, {RENDER}") == RENDER,
    "solo indirizzi interni: vale l'ultimo, come prima")
ver(d(f"ciao, {ANNA}") == ANNA and d("unknown") == "unknown" and d(f"<script>, {RENDER}") == RENDER,
    "un valore che non e' un indirizzo non rompe niente")
ver(d(f"{ANNA}:51234, {RENDER}") == ANNA and d(f"[2a00:1450:4002:800::200e]:443, {RENDER}") == "2a00:1450:4002:800::200e",
    "indirizzi scritti con la porta")
v6 = "2a00:1450:4002:800:aaaa:bbbb:cccc:dddd"
ver(d(f"{v6}, 2400:cb00:12:1024::ac46:260b, {RENDER}", v6) == v6, "IPv6: lo stesso")

iv = wc._indirizzo_vero
ver(iv(richiesta({"x-forwarded-for": f"{ANNA}, {CLOUDFLARE}, {RENDER}", "cf-connecting-ip": ANNA})) == ANNA,
    "dalla richiesta vera: l'indirizzo di chi chiama")
ver(iv(richiesta({}, diretto="151.38.9.9")) == "151.38.9.9", "senza intestazione vale chi si e' collegato")
os.environ["IP_DA_INTESTAZIONE"] = "true-client-ip"
ver(iv(richiesta({"x-forwarded-for": f"{ANNA}, {RENDER}", "true-client-ip": BRUNO})) == BRUNO
    and iv(richiesta({"x-forwarded-for": f"{ANNA}, {RENDER}"})) == ANNA,
    "IP_DA_INTESTAZIONE sceglie un'altra intestazione (e se manca si torna a X-Forwarded-For)")
os.environ["IP_DA_INTESTAZIONE"] = ""
config.DATI_LOCALI = True
ver(iv(richiesta({"x-forwarded-for": ANNA}, diretto="192.168.1.20")) == "192.168.1.20",
    "Jack sul PC di casa: il telefono in Wi-Fi non puo' inventarsi l'indirizzo")
config.DATI_LOCALI = False

# ------------------------------------------------------------------ 2. l'impronta: mai l'indirizzo in chiaro
ia = wc._indirizzo_client(richiesta({"x-forwarded-for": f"{ANNA}, {CLOUDFLARE}, {RENDER}", "cf-connecting-ip": ANNA}))
ib = wc._indirizzo_client(richiesta({"x-forwarded-for": f"{BRUNO}, {CLOUDFLARE}, {RENDER}", "cf-connecting-ip": BRUNO}))
ver(re.fullmatch(r"ip\.[0-9a-f]{24}", ia) and ia != ib and ia == wc.impronta_indirizzo(ANNA),
    "ai limiti arriva un'impronta, diversa per persone diverse", ia, ib)
vera = config.SECRET_KEY
config.SECRET_KEY = "un'altra chiave"
ver(wc.impronta_indirizzo(ANNA) != ia, "l'impronta dipende dalla chiave segreta: senza, non si rifa'")
config.SECRET_KEY = vera
imp = wc.impronta_indirizzo
ver(imp("2a00:1450:4002:800::1") == imp("2a00:1450:4002:800:ffff:ffff:ffff:ffff") != imp("2a00:1450:4002:801::1"),
    "IPv6: conta la rete (i primi 64 bit), se no basta cambiare indirizzo a ogni tentativo")
ver(imp("::ffff:93.34.12.7") == imp(ANNA) and imp(" 93.34.12.7 ") == imp(ANNA) and imp("") == imp("?"),
    "lo stesso indirizzo scritto in modi diversi ha la stessa impronta")

# ------------------------------------------------------------------ 3. i limiti veri, persona per persona
def cliente(chi: str) -> TestClient:
    return TestClient(main.app, follow_redirects=False, base_url="https://testserver",
                      headers={"x-forwarded-for": f"{chi}, {CLOUDFLARE}, {RENDER}", "cf-connecting-ip": chi})


for n in range(5):
    r = cliente(ANNA).post("/registrati", data={"accetto": "1", "email": f"anna{n}@esempio.it", "password": "lunga-12345"})
    ver(r.status_code == 303, f"iscrizione {n + 1} dalla rete di Anna")
r = cliente(ANNA).post("/registrati", data={"accetto": "1", "email": "anna9@esempio.it", "password": "lunga-12345"})
ver(r.status_code == 429 and "Troppe registrazioni" in r.text, "la sesta dalla stessa rete in un'ora: fermata")
r = cliente(BRUNO).post("/registrati", data={"accetto": "1", "email": "bruno@esempio.it", "password": "lunga-12345"})
ver(r.status_code == 303 and users.trova_da_email("bruno@esempio.it"),
    "...ma Bruno, da casa sua, si iscrive: il limite non e' di tutti", r.status_code)
# L'ufficio di Anna: la rete ha gia' finito le cinque iscrizioni dell'ora.
def iscrivi(chi: str, email: str):
    return cliente(chi).post("/registrati", data={"accetto": "1", "email": email, "password": "lunga-12345"})


users.registra("tito", "tito@esempio.it", "password-tito", confermata=True)
team.crea("tito", "Officina Tito", "azienda", "ricambi", {})
for n in range(4):
    team.invita("tito", f"collega{n}@esempio.it", "dipendente")
r = iscrivi(ANNA, " Collega0@Esempio.it ")
ver(r.status_code == 303 and users.trova_da_email("collega0@esempio.it"),
    "chi e' stato invitato nel Team si iscrive anche dalla rete che ha finito le sue cinque", r.status_code)
ver(iscrivi(ANNA, "anna10@esempio.it").status_code == 429, "...chi non e' stato invitato no")
invito = next(i for i in team.di("tito")["inviti"] if i["email"] == "collega1@esempio.it")
team.annulla_invito("tito", invito["id"])
ver(iscrivi(ANNA, "collega1@esempio.it").status_code == 429, "un invito annullato non apre piu'")
vera_lettura = team._indice_inviti


def rotta() -> dict:
    raise OSError("archivio irraggiungibile")


team._indice_inviti = rotta
ver(iscrivi(ANNA, "collega2@esempio.it").status_code == 429, "archivio irraggiungibile: il limite di tutti, non un errore")
team._indice_inviti = vera_lettura
mancano = ra.INVITATI_PER_RETE - len(ra._REGISTRAZIONI[f"{ia}|team"])
esiti = {iscrivi(ANNA, f"provo{n}@esempio.it").status_code for n in range(mancano)}
ver(0 < mancano < ra.INVITATI_PER_RETE and esiti == {429} and iscrivi(ANNA, "collega3@esempio.it").status_code == 429,
    "provando un'email dopo l'altra non si scopre chi e' stato invitato: dopo un po' la risposta e' no per tutti", mancano)
ver(iscrivi(BRUNO, "collega3@esempio.it").status_code == 303, "...e il collega si iscrive da casa sua")

r = cliente(ANNA).post("/password-dimenticata", data={"email": "anna0@esempio.it"})
ver(r.status_code == 200, "una richiesta di recupero della password")

users.registra("carla", "carla@esempio.it", "password-carla", confermata=True)
for n in range(15):
    r = cliente(ANNA).post("/login", data={"username": f"nessuno{n}@esempio.it", "password": "sbagliata-1"})
ver(r.status_code == 401, "quindici password sbagliate dalla rete di Anna")
r = cliente(ANNA).post("/login", data={"username": "carla@esempio.it", "password": "password-carla"})
ver(r.status_code == 429, "la rete di Anna e' ferma per 15 minuti (anche con la password giusta)")
r = cliente(BRUNO).post("/login", data={"username": "carla@esempio.it", "password": "password-carla"})
ver(r.status_code == 303 and r.headers["location"] == "/chat", "...ma Carla, da un'altra rete, entra: il blocco non e' di tutti", r.status_code)

# ------------------------------------------------------------------ 4. nel database: solo impronte, e solo finche' servono
def salvati_quando(pronto, massimo: float = 15.0) -> dict:
    """Il salvataggio parte in sottofondo (dopo un secondo e mezzo): si aspetta finche' nel database c'e' quello che serve."""
    fine = time.time() + massimo
    while True:
        registri = preferenze.interni("_tentativi").get("_registri") or {}
        if pronto(registri) or time.time() > fine:
            return registri
        time.sleep(0.1)


# 15 errori di Anna su 15 nomi diversi, piu' il conto della sua rete: 16 voci.
salvati = salvati_quando(lambda s: len(s.get("login") or {}) >= 16 and s.get("registrazioni") and s.get("reset"))
testo = repr(salvati)
ver(salvati.get("login") and salvati.get("registrazioni") and salvati.get("reset"), "i registri sono stati salvati", list(salvati))
ver(not any(x in testo for x in (ANNA, BRUNO, CLOUDFLARE, RENDER)) and not re.search(r"\d{1,3}(\.\d{1,3}){3}[|']", testo),
    "nel database nessun indirizzo IP in chiaro")
ver(all(k.startswith("ip.") for k in salvati["login"]) and all(k.startswith("ip.") for k in salvati["registrazioni"])
    and set(salvati["reset"]) == {ia}, "solo impronte", list(salvati["reset"]))

adesso = time.time()
dict.__setitem__(auth._FALLITI, "ip.vecchia|dino", [adesso - 16 * 60])                      # errore di 16 minuti fa
dict.__setitem__(auth._FALLITI, "ip.mista|dino", [adesso - 3600, adesso - 60])
dict.__setitem__(ra._REGISTRAZIONI, "ip.vecchia", [adesso - 3700])                           # iscrizione di piu' di un'ora fa
dict.__setitem__(ra._TENTATIVI_PIN, "dino", (3, 0.0, adesso - 3 * 86400))                    # PIN sbagliato 3 giorni fa
dict.__setitem__(ra._TENTATIVI_PIN, "ezio", (3, 0.0, adesso - 8 * 86400))                    # ...e 8 giorni fa
foto = tentativi._foto()
ver("ip.vecchia|dino" not in foto["login"] and foto["login"].get("ip.mista|dino") == [adesso - 60]
    and "ip.vecchia" not in foto["registrazioni"],
    "le impronte non restano nel database oltre la finestra del limite (15 minuti, un'ora)")
ver("dino" in foto["pin"] and "ezio" not in foto["pin"], "gli errori di PIN e password restano una settimana, come prima")

# Righe di prima (indirizzi in chiaro), scadute e rovinate: al riavvio non danno errori e non tornano in memoria.
def riga_vecchia(d: dict) -> None:
    d["_registri"] = {
        "login": {"1.2.3.4|carla": [adesso - 30], "1.2.3.4|*": [adesso - 30], "2001:db8::7|carla": [adesso - 30],
                  f"{ia}|carla": [adesso - 30], "ip.scaduta|carla": [adesso - 3600], "rotta": "ciao", "vuota": [],
                  "ip.strana|x": ["non un numero"], "nulla": None},
        "registrazioni": {"5.6.7.8": [adesso - 30], ib: [adesso - 30, adesso - 4000]},
        "reset": {"9.9.9.9": [adesso - 30], "*": [adesso - 30]},
        "pin": {"carla": [5, adesso + 250, adesso - 50], "pw:carla": [1, 0.0, adesso - 8 * 86400], "storta": [1]},
        "registro-che-non-esiste-piu'": {"x": [adesso]},
        "non-un-dizionario": 7,
    }


fine = time.time() + 15
while tentativi._stato["in_corso"] and time.time() < fine:  # un salvataggio ancora in corso finisce prima
    time.sleep(0.1)
preferenze.aggiorna_interni("_tentativi", riga_vecchia)
for reg in (auth._FALLITI, ra._REGISTRAZIONI, ra._INVII_RESET, ra._TENTATIVI_PIN):
    dict.clear(reg)
try:
    tentativi.carica()
    ver(True, "riavvio con righe vecchie, scadute e rovinate: nessun errore")
except Exception as exc:  # noqa: BLE001
    ver(False, "riavvio con righe vecchie, scadute e rovinate: nessun errore", repr(exc))
ver(set(auth._FALLITI) == {f"{ia}|carla"} and set(ra._REGISTRAZIONI) == {ib} and set(ra._INVII_RESET) == {"*"},
    "in memoria tornano solo le impronte ancora valide", list(auth._FALLITI), list(ra._REGISTRAZIONI), list(ra._INVII_RESET))
ver(dict.__getitem__(ra._REGISTRAZIONI, ib) == [adesso - 30], "...senza gli orari gia' scaduti")
ver(ra._pin_in_pausa("carla") > 200 and "pw:carla" not in ra._TENTATIVI_PIN, "la pausa del PIN c'e' ancora dopo il riavvio")
dopo = repr(salvati_quando(lambda s: "1.2.3.4" not in repr(s)))
ver(not any(x in dopo for x in ("1.2.3.4", "2001:db8", "5.6.7.8", "9.9.9.9", "ip.scaduta")) and ia in dopo,
    "...e al primo salvataggio gli indirizzi in chiaro e le voci scadute spariscono dal database", dopo)

# ------------------------------------------------------------------ 5. l'informativa dice la verita'
privacy = (RADICE / "static" / "legale" / "privacy.html").read_text(encoding="utf-8")
ver("memoria volatile" not in privacy and "non viene mai salvato in modo permanente" not in privacy
    and "mancato salvataggio degli indirizzi IP" not in privacy, "privacy: via le frasi non piu' vere sull'indirizzo IP")
ver("impronta crittografica" in privacy and "non salva mai l'indirizzo IP in chiaro" in privacy and "viene salvata nel database" in privacy,
    "privacy: dice che nel database va un'impronta dell'indirizzo, e per quanto")
voce = re.search(r"<li><strong>Voce:</strong>.*?</li>", privacy, re.S)[0]
ver(all(x in voce for x in ("Groq", "Cloudflare", "Google", "Microsoft")), "privacy, voce: trascrizione a Groq o Cloudflare, lettura a Google o Microsoft", voce)
ricerche = re.search(r"<li><strong>Ricerche web.*?</li>", privacy, re.S)[0]
ver(all(x in ricerche for x in ("Brave", "DuckDuckGo", "Yahoo", "Startpage", "Mojeek")), "privacy, ricerche: c'e' anche Brave", ricerche)
r = TestClient(main.app).get("/privacy")
ver(r.status_code == 200 and "impronta crittografica" in r.text and "{{" not in r.text, "la pagina /privacy si apre con il testo nuovo")
sorgenti = "".join((RADICE / "app" / f).read_text(encoding="utf-8") for f in ("voce.py", "search.py"))
ver(all(x in sorgenti for x in ("generativelanguage.googleapis.com", "edge_tts", "api.cloudflare.com", "api.search.brave.com")),
    "(i servizi nominati sono quelli che il codice chiama davvero)")

# ------------------------------------------------------------------ 6. il file d'esempio delle chiavi dice le cose giuste
esempio = (RADICE / ".env.example").read_text(encoding="utf-8")
ver('la "Secret key"' in esempio and 'NON la "Publishable"' in esempio and 'la chiave "anon public"' not in esempio,
    ".env.example: per Supabase serve la chiave segreta (con quella pubblica Jack non legge niente)")
ver("# IP_DA_INTESTAZIONE=" in esempio and "\nIP_DA_INTESTAZIONE=" not in esempio,
    ".env.example: IP_DA_INTESTAZIONE e' spiegata, ma spenta finche' non serve")
ver(all(not riga.strip() or riga.startswith("#") or re.fullmatch(r"[A-Z][A-Z0-9_]*=.*", riga) for riga in esempio.splitlines()),
    ".env.example: ogni riga e' un commento o NOME=valore")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
