"""Assistenza dal sito (chi non ha un account), risposta sbagliata, pagina «Jack funziona?»."""
import os; os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", STRIPE_SECRET_KEY="",
                             SUPPORTO_EMAIL="", SEGNALAZIONI_EMAIL="")  # Niente servizi e dati veri
import json, pathlib, re, sys, warnings
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import config, email_sender, main, rotte_gestione, segnalazioni, sentinella

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
B = "/api/assistenza/sito"
buono = {"email": "Bea@Prova.it", "testo": "Non riesco a entrare nel mio account", "conversazione": "Persona: aiuto"}
azzera = rotte_gestione._DAL_SITO.clear

r = c.post(B, json=buono)
ver(r.status_code == 200 and r.json()["ok"], "senza account il messaggio parte", r.text)
righe = segnalazioni.elenco()
ver(len(righe) == 1 and righe[0]["username"] == "sito:bea@prova.it" and righe[0]["tipo"] == "problema", "salvato con l'email di chi scrive", righe)
ver(c.post(B, json={**buono, "email": "non-valida"}).status_code == 400, "email non valida: lo dice")
ver(c.post(B, json={**buono, "testo": "ab"}).status_code == 400, "messaggio vuoto: lo dice")
ver(c.post(B, json={**buono, "testo": "x" * 2001}).status_code == 400, "messaggio troppo lungo: lo dice")
ver(c.post(B, json=buono, headers={"sec-fetch-site": "cross-site"}).status_code == 403, "da un altro sito no")
config.SITO_SOCIAL = "https://social.esempio.it"
r = c.post(B, content=json.dumps({**buono, "email": "no"}), headers={"sec-fetch-site": "cross-site", "origin": "https://social.esempio.it", "content-type": "text/plain"})
ver(r.status_code == 400 and r.headers.get("access-control-allow-origin") == "https://social.esempio.it", "dalla copia del sito dei social si', e legge la risposta", (r.status_code, dict(r.headers)))
r = c.post(B, json=buono, headers={"sec-fetch-site": "cross-site", "origin": "https://altro.esempio.it"})
ver(r.status_code == 403 and "access-control-allow-origin" not in r.headers, "da un altro sito ancora no")
config.SITO_SOCIAL = ""
ver(c.post(B, json={**buono, "sito": "x"}).status_code == 200 and len(segnalazioni.elenco()) == 1, "i programmi che riempiono tutto non scrivono niente")
c.post(B, json=buono); c.post(B, json=buono)
ver(c.post(B, json=buono).status_code == 429 and len(segnalazioni.elenco()) == 3, "tre all'ora dalla stessa rete")
azzera()
prima, segnalazioni.DAL_SITO_AL_GIORNO = segnalazioni.DAL_SITO_AL_GIORNO, 3
ver(c.post(B, json=buono).status_code == 429, "un tetto al giorno per tutti")
segnalazioni.DAL_SITO_AL_GIORNO = prima
vera = segnalazioni._ottieni_backend


def rotto():
    raise RuntimeError("giu'")


segnalazioni._ottieni_backend = rotto
r = c.post(B, json=buono)
ver(r.status_code == 503 and "non è partito" in r.json()["error"], "database fermo: non dice «arrivato»", r.text)
segnalazioni._ottieni_backend = vera
segnalazioni._ottieni_backend()._segnalazioni[0]["creata_at"] = "2020-01-01T00:00:00+00:00"
c.post(B, json=buono)
ver(all(s["creata_at"] > "2021" for s in segnalazioni.elenco()), "dopo 12 mesi si cancellano")

azzera()
mandate = []
vecchie = config.SEGNALAZIONI_EMAIL, email_sender.servizio_configurato, email_sender.invia_email, email_sender.in_sottofondo


async def finta(a, oggetto, corpo, *_, **__):
    mandate.append((a, oggetto, corpo))


def subito(coro):
    import asyncio
    import threading
    t = threading.Thread(target=lambda: asyncio.run(coro)); t.start(); t.join()


config.SEGNALAZIONI_EMAIL, email_sender.servizio_configurato, email_sender.invia_email, email_sender.in_sottofondo = "io@prova.it", lambda: True, finta, subito
c.post(B, json={**buono, "testo": "<b>ciao</b> aiuto"})
ver(len(mandate) == 1 and mandate[0][0] == "io@prova.it" and "mailto:bea@prova.it" in mandate[0][2], "arriva per email, con a chi rispondere", mandate)
ver("<b>ciao</b>" not in mandate[0][2] and "sito:" not in mandate[0][1], "il testo e' reso sicuro")
config.SEGNALAZIONI_EMAIL, email_sender.servizio_configurato, email_sender.invia_email, email_sender.in_sottofondo = vecchie

# --- Risposta sbagliata
ver(c.post("/api/segnalazioni", json={"tipo": "problema", "testo": "ciao ciao"}).status_code == 401, "dall'app serve l'accesso")
c.post("/registrati", data={"accetto": "1", "email": "ugo@prova.it", "password": "segreta123"})
r = c.post("/api/segnalazioni", json={"tipo": "problema", "testo": "Risposta sbagliata. Dice una cosa falsa.", "allegato": "Domanda: 2+2\n\nRisposta: 5" + "z" * 9000})
testo = segnalazioni.elenco(1)[0]["testo"]
ver(r.status_code == 200 and "Domanda: 2+2" in testo and len(testo) < 4200, "la domanda e la risposta arrivano, con un massimo", r.text)

# --- Jack funziona?
r = c.get("/stato")
ver(r.status_code == 200 and "Jack funziona." in r.text and "Ha un problema" not in r.text, "stato: tutto bene")
vero = sentinella.riepilogo
sentinella.riepilogo = lambda: {"controlli": [{"tipo": "ai", "livello": "rosso", "testo": "SEGRETO interno"}, {"tipo": "quote", "livello": "rosso", "testo": "x"}]}
r = c.get("/stato")
ver("Jack ha un problema." in r.text and r.text.count("Ha un problema") == 1 and "SEGRETO" not in r.text, "stato: dice cosa non va, senza dettagli interni")
sentinella.riepilogo = vero
ver("/static/lingua.js" in r.text, "stato: si legge anche nelle altre lingue")
frasi = set(json.loads((RADICE / "static/lingue/_frasi.json").read_text(encoding="utf-8")))
ver({"Funziona", "Ha un problema", "Jack funziona.", "Jack ha un problema.", "Email e codici", "Ci sei quasi"} <= frasi, "stato e pagine piccole: le frasi sono tra quelle da tradurre")

# --- Gli indirizzi corti e il contatto di chi trova un problema di sicurezza
for corto, pagina in (("/piani", "/scopri/piani"), ("/prezzi", "/scopri/piani"), ("/contatti", "/scopri/aiuto?assistenza=1"), ("/sicurezza", "/scopri/sicurezza")):
    r = c.get(corto, follow_redirects=False)
    ver(r.status_code == 302 and r.headers["location"] == pagina and c.get(pagina).status_code == 200, f"{corto} porta a {pagina}", r.headers.get("location"))
r = c.get("/.well-known/security.txt")
ver(r.status_code == 200 and "Contact: " in r.text and "Expires: 20" in r.text and "assistenza=1" in r.text, "security.txt dice dove scrivere", r.text)
ver("anche senza un account" in c.get("/note-legali").text and "serve un account" not in c.get("/note-legali").text, "note legali: si scrive anche senza account")

# --- La pagina Aiuto e la chat
t = c.get("/scopri/aiuto").text
ver('id="assistenza"' in t and "sito-assistenza.js" in t and 'id="entrare"' in t and "Non riconosco un addebito" in t, "la chat e le domande sono nella pagina Aiuto")
js = (RADICE / "static/sito-assistenza.js").read_text(encoding="utf-8")
domande = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<summary>(.*?)</summary>", (RADICE / "static/sito-aiuto.html").read_text(encoding="utf-8"))]
for schema in re.findall(r"^    \[/(.+?)/i, ", js, re.M):
    ver(any(re.search(schema, d, re.I) for d in domande), f"«{schema}» e' una domanda della pagina")
ver("assistenza=1" in c.get("/password-dimenticata").text, "dalla password dimenticata si arriva all'assistenza")

# --- La chat vera, in un browser senza finestra (su GitHub; con JACK_SENZA_BROWSER si salta)
COPIONE = r"""
window.addEventListener("load", async () => {
  const righe = [], ver = (c, n) => righe.push((c ? "OK   " : "FAIL ") + n), dorme = (ms) => new Promise((r) => setTimeout(r, ms));
  const chat = document.querySelector(".assist-chat"), modulo = document.querySelector(".assist-scrivi"), casella = modulo.querySelector("input");
  const chiedi = async (t) => { casella.value = t; modulo.requestSubmit(); await dorme(50); return [...chat.querySelectorAll(".assist-jack")].pop().textContent; };
  const tasto = (t) => [...chat.querySelectorAll(".assist-scelte button")].find((b) => b.textContent === t);
  try {
    await dorme(300);
    ver(!document.getElementById("assistenza").hidden && !!tasto("Non riesco a entrare") && !!tasto("Scrivi a una persona"), "si apre con gli argomenti");
    ver(document.querySelector(".assist-trappola") === null, "il modulo non c'e' finche' non serve");
    const attese = [["ho dimenticato la password", "Chiedi una password nuova"], ["non mi arriva il codice", "spam"], ["non riconosco un addebito", "ADDEBITO"],
      ["mi avete addebitato dei soldi", "ADDEBITO"], ["ho perso il telefono", "codice di riserva"], ["come elimino il mio account?", "Elimina l'account"], ["come collego il pc", "Installa Jack"]];
    for (const [d, r] of attese) {
      const detto = await chiedi(d), scelte = [...chat.querySelectorAll(".assist-scelte button")].map((b) => b.textContent).join("|");
      const cerca = r === "ADDEBITO" ? /addebito non è nostro|Guarda la data e la cifra/ : new RegExp(r);
      ver(cerca.test(detto) || (r === "ADDEBITO" && scelte.includes("Non riconosco un addebito")), "«" + d + "» -> " + detto.slice(0, 80) + " [" + scelte.slice(0, 120) + "]");
    }
    ver(/non ho una risposta pronta/.test(await chiedi("zxcvb qwerty")), "quello che non sa lo dice");
    ver(await chiedi("<img src=x onerror=alert(1)>") && !chat.querySelector(".assist-tu img"), "quello che scrive la persona resta testo");
    tasto("Scrivi a una persona").click(); await dorme(50);
    const f = chat.querySelector(".assist-modulo"), manda = async () => { f.requestSubmit(); await dorme(100); };
    f.querySelector("input[type=email]").value = "bea@prova.it"; f.querySelector("textarea").value = "Non riesco a entrare";
    window.fetch = async () => { throw new TypeError("rete"); };
    await manda();
    ver(f.isConnected && /non è partito/.test(f.textContent) && f.querySelector("textarea").value, "senza rete: lo dice e il testo resta");
    let corpo;
    window.fetch = async (u, o) => { corpo = [u, JSON.parse(o.body)]; return new Response('{"ok":true}', { status: 200 }); };
    await manda();
    ver(corpo[0] === "/api/assistenza/sito" && corpo[1].email === "bea@prova.it" && corpo[1].conversazione.includes("password") && !f.isConnected && /è arrivato/.test(chat.textContent), "il messaggio parte con la conversazione");
    ver(document.documentElement.scrollWidth <= innerWidth, "niente sporge dalla pagina");
  } catch (e) { righe.push("FAIL eccezione " + e); }
  const p = document.createElement("pre"); p.id = "esito-prove"; p.textContent = righe.join("\n") + "\nFINE-PROVE"; document.body.append(p);
});
"""


def browser():
    import shutil
    if os.environ.get("JACK_SENZA_BROWSER"):
        return None
    return os.environ.get("JACK_BROWSER_PROVA") or next((p for n in ("google-chrome", "google-chrome-stable", "chromium") if (p := shutil.which(n))), None)


if not browser():
    print("SALTATA  nessun browser: la chat vera non e' stata provata")
else:
    import html, subprocess, tempfile
    with tempfile.TemporaryDirectory(prefix="jack-assist-", ignore_cleanup_errors=True) as d:
        cartella = pathlib.Path(d)
        (cartella / "prova.js").write_text(COPIONE, encoding="utf-8")
        pagina = t.replace('="/static/', f'="{(RADICE / "static").as_uri()}/').replace("</head>", '<meta charset="utf-8"><script src="prova.js"></script></head>', 1)
        (cartella / "p.html").write_text(pagina, encoding="utf-8")
        for misura in ("1280,900", "520,900"):
            base = [browser(), "--headless=new", "--force-prefers-no-reduced-motion", "--no-sandbox", "--disable-gpu", "--no-first-run", "--lang=it-IT", "--accept-lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND",
                    f"--user-data-dir={cartella / 'profilo'}", f"--window-size={misura}", "--virtual-time-budget=20000"]
            if os.environ.get("JACK_FOTO"):
                subprocess.run([*base, f"--screenshot={os.environ['JACK_FOTO']}/assist-{misura.split(',')[0]}.png", (cartella / "p.html").as_uri() + "?assistenza=1"], capture_output=True, timeout=120)
            dom = subprocess.run([*base, "--dump-dom", (cartella / "p.html").as_uri()], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
            m = re.search(r'<pre id="esito-prove">(.*?)</pre>', dom, re.S)
            righe = html.unescape(m[1]).split("\n") if m else []
            for riga in righe:
                if riga[:5] in ("OK   ", "FAIL "):
                    ver(riga.startswith("OK"), f"{misura}: {riga[5:]}")
            ver("FINE-PROVE" in righe, f"{misura}: la prova e' arrivata in fondo", dom[:200])
print("TUTTO OK" if not falliti else f"{falliti} FALLITI"); sys.exit(bool(falliti))
