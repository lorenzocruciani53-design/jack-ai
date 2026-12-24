"""Chi arriva in Jack dal sito: la pagina per gli indirizzi che non esistono (le API e i file tengono la risposta tecnica),
l'anteprima della pagina d'accesso nei messaggi e sui social, i 7 giorni di Plus promessi li', cosa trova l'app in
/api/whoami per la «tessera» con cui il sito saluta chi usa Jack, e i testi legali quando non c'e' un'email pubblica."""
import os, pathlib, re, struct, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  MISTRAL_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="",
                  SMTP_HOST="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", AMMINISTRATORI="", PIANI_ASSEGNATI="",
                  INDIRIZZO_APP_PUBBLICATE="", SUPPORTO_EMAIL="", SITE_URL="https://jack.esempio/")
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app import config, main, piani, preferenze, rotte_legale, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


c = TestClient(main.app, follow_redirects=False)
PERSONA = {"accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
JSON_404 = {"detail": "Not Found"}

# --- Un indirizzo che non esiste, aperto da una persona
for indirizzo in ("/scopri/niente", "/qualcosa", "/qualcosa/altro/ancora"):
    r = c.get(indirizzo, headers=PERSONA)
    ver(r.status_code == 404 and r.headers["content-type"].startswith("text/html") and "Questa pagina non c'è." in r.text,
        f"{indirizzo}: 404 con una pagina che si capisce", r.status_code, r.text[:80])
ver({"/", "/scopri", "/scopri/funzioni", "/scopri/piani"} <= set(re.findall(r'href="([^"]+)"', r.text)), "porta in Jack, sul sito, alle funzioni e ai piani")
ver("noindex" in r.text and r.headers.get("x-robots-tag") == "noindex", "i motori di ricerca non la tengono", r.headers.get("x-robots-tag"))
ver(c.get("/scopri/piani", headers=PERSONA).status_code == 200, "le pagine vere restano al loro posto")

# --- Le API, i file e i programmi tengono la risposta di sempre
for indirizzo in ("/api/niente", "/api", "/static/niente.js", "/static/niente", "/favicon.ico"):
    r = c.get(indirizzo, headers=PERSONA, follow_redirects=True)
    ver(r.status_code == 404 and r.json() == JSON_404, f"{indirizzo}: resta la risposta tecnica", r.status_code, r.text[:80])
for nome, r in (("un programma (Accept: */*)", c.get("/qualcosa")), ("chi chiede JSON", c.get("/qualcosa", headers={"accept": "application/json"})),
                ("un POST", c.post("/qualcosa", headers=PERSONA))):
    ver(r.status_code == 404 and r.json() == JSON_404, f"{nome}: resta la risposta tecnica", r.status_code, r.text[:80])

# --- Le pagine che hanno gia' il loro «non trovato»
ver("Link non valido" in c.get("/condivisi/niente", headers=PERSONA).text, "chat condivisa che non c'e': il suo messaggio")
ver("non è più online" in c.get("/app/niente", headers=PERSONA).text, "app pubblicata che non c'e': il suo messaggio")
r = c.get("/p/niente", headers=PERSONA)
ver(r.status_code == 404 and "Questo link non è valido" in r.text and r.headers.get("x-frame-options") == "DENY", "preventivo che non c'e': il suo messaggio", r.status_code, r.text[-400:])
for indirizzo in ("/s/niente", "/s/niente/privacy"):
    r = c.get(indirizzo, headers=PERSONA)
    ver(r.status_code == 404 and "Questo sito adesso è spento." in r.text and "Forse" not in r.text and r.headers.get("cache-control") == "no-store",
        f"{indirizzo}: un sito spento lo dice, e non si tiene in memoria", r.status_code, r.text[-400:])

# --- Le pagine di passaggio, aperte in Chrome e non nell'app: lo stile di quelle di accesso, e niente codice di chi scrive da fuori
from app.rotte_accesso import _pagina_torna_app
from app.rotte_connettori import _pagina_codice_connettore
pagine = {"torna nell'app": _pagina_torna_app("abc"), "codice di un collegamento": _pagina_codice_connettore({"esito": "codice", "codice": "482913", "nome": "<b>Finta", "account": "a@b.it"}, True),
          "collegamento non riuscito": _pagina_codice_connettore({"esito": "errore", "messaggio": "<img src=x>"}, False)}
for nome, pagina in pagine.items():
    testo = pagina.body.decode()
    ver("/static/accesso.css?v=" in testo and 'class="a-scheda"' in testo and pagina.headers["cache-control"] == "no-store" and "<b>Finta" not in testo and "<img src=x>" not in testo,
        f"{nome}: lo stile di Jack", testo[:900])
ver("482 913" in pagine["codice di un collegamento"].body.decode() and "intent://connettori?codice=482913" in pagine["codice di un collegamento"].body.decode(), "il codice si legge bene, e il pulsante torna in Jack")
config.HOST_APP = "app.esempio"
r = c.get("http://app.esempio/app/uno/due/tre", headers=PERSONA)
ver(r.status_code == 404 and "Questa pagina" not in r.text, "sul dominio delle app pubblicate niente pagine di Jack", r.text[:80])
config.HOST_APP = ""

# --- /login e /registrati restano nella barra dopo una password sbagliata: riaprirli non e' un errore
for indirizzo, dove in (("/login", "/"), ("/registrati", "/?modo=registrati")):
    r = c.get(indirizzo, headers=PERSONA)
    ver(r.status_code == 303 and r.headers["location"] == dove, f"{indirizzo} riaperto: si torna all'accesso", r.status_code, r.headers.get("location"))
ver(c.get("/login").status_code == 405, "un programma riceve ancora 405")

# --- La pagina d'accesso: l'anteprima nei messaggi e l'invito a guardare il sito
for indirizzo in ("/", "/?modo=registrati"):
    pagina = c.get(indirizzo, headers=PERSONA).text
    meta = dict(re.findall(r'<meta (?:name|property)="([^"]+)" content="([^"]*)"', pagina))
    ver(all(meta.get(k) for k in ("description", "og:title", "og:description", "twitter:card")), f"{indirizzo}: titolo e descrizione per l'anteprima", meta)
    ver(meta.get("og:image") == "https://jack.esempio/static/sito-img/anteprima.png", f"{indirizzo}: l'immagine ha l'indirizzo intero", meta.get("og:image"))
    ver("{{" not in pagina, f"{indirizzo}: nessun segnaposto rimasto", re.findall(r"\{\{\w+", pagina))
    ver('href="/scopri"' in pagina, f"{indirizzo}: chi non conosce Jack puo' andare a vedere cosa fa")
testa = (RADICE / "static/sito-img/anteprima.png").read_bytes()[:24]
ver(struct.unpack(">II", testa[16:24]) == (int(meta["og:image:width"]), int(meta["og:image:height"])), "l'immagine e' grande quanto dice")
r = c.post("/login", data={"username": 'x"><b>{{SITO}}', "password": "sbagliata"}, headers=PERSONA)
ver("<b>" not in r.text and "https://jack.esempio</b>" not in r.text, "quello che scrive la persona non diventa pagina")

# --- «7 giorni di Plus in regalo, senza carta»: vero per ogni account nuovo, da solo
giorni = re.findall(r"(\d+) giorni di (\w+) in regalo, senza carta", pagina)
ver(giorni == [(str(piani.GIORNI_PROVA), piani.NOMI[piani.PIANO_PROVA])], "la promessa della registrazione e' la prova vera", giorni)
r = c.post("/registrati", data={"email": "nuovo@example.com", "password": "password-123", "accetto": "1"})
ver(r.status_code == 303, "ci si registra", r.status_code)
chi = c.get("/api/whoami").json()
fino = datetime.fromisoformat(chi["prova"]["fino"])
ver(chi["piano"] == "plus" and timedelta(days=6) < fino - datetime.now(timezone.utc) <= timedelta(days=piani.GIORNI_PROVA),
    "l'account nuovo ha gia' la prova, senza chiedere niente", chi["piano"], chi["prova"])

# --- Quello che la tessera legge da whoami (static/chat-messaggi.js, evento jack-account)
ver(re.fullmatch(r"\d{4}-\d{2}-\d{2}T.+", str(chi["creato"])) and chi["amministratore"] is False and chi["team"] is False
    and chi["pagamenti"]["abbonamento"] is None, "in prova: c'e' il giorno dell'account e nessun abbonamento", chi["creato"], chi["pagamenti"]["abbonamento"])
adesso = datetime.now(timezone.utc)
abbonamento = {"id": "sub_1", "piano": "pro", "stato": "active", "inizio": (adesso - timedelta(days=5)).isoformat(),
               "fine": (adesso + timedelta(days=25)).isoformat(), "dal": "2026-11-03", "creato": 1793700000}


def con(**cambi):
    preferenze.aggiorna_interni(chi["username"], lambda d: d.__setitem__("_abbonamento", {**abbonamento, **cambi}))
    return c.get("/api/whoami").json()["pagamenti"]["abbonamento"]


ab = con()
ver((ab["dal"], ab["piano_ora"], ab["insoluto"], ab["in_prova"]) == ("2026-11-03", "pro", False, False), "chi paga: da quando, quale piano, niente da sistemare", ab)
ver(con(stato="trialing")["in_prova"] is True, "abbonato ma ancora in prova: si distingue")
ver(con(stato="past_due", insoluto_dal=adesso.isoformat())["insoluto"] is True, "pagamento non riuscito: si distingue")
ver(con(stato="canceled") is None, "abbonamento finito: non c'e' piu'")

# --- I due appunti nel browser hanno lo stesso nome dappertutto: chi li scrive e chi li legge. A toglierli uscendo ci pensa
# static/pulizia.js, che lascia solo le preferenze del dispositivo (test_pulizia_dispositivo.py)
testi = {f: (RADICE / f).read_text(encoding="utf-8") for f in ("static/sito.js", "static/login.html", "static/configurazione.js",
                                                               "static/chat-messaggi.js", "scripts/sito/genera.py")}
ver(all("jack_primo_lavoro" in testi[f] for f in ("static/sito.js", "static/login.html", "static/configurazione.js")),
    "la prima richiesta: sito, accesso e app parlano della stessa cosa")
ver(all("jack-tessera" in testi[f] for f in ("static/chat-messaggi.js", "scripts/sito/genera.py")), "la tessera: anche")

# --- I testi legali: cosa resta nel browser, detto giusto
for nome in ("note", "privacy"):
    testo = c.get(f"/{'note-legali' if nome == 'note' else nome}").text
    ver("sessionStorage" not in testo and "per 7 giorni al massimo" in testo and "senza nome né email" in testo, f"{nome}: la richiesta e la tessera sono spiegate")
# ...e come ci si scrive quando non c'e' un'email pubblica: da dentro Jack, in frasi intere
LINK = '<a href="mailto:{{EMAIL}}">{{EMAIL}}</a>'
for nome in rotte_legale._PAGINE_LEGALI:
    scritto = (RADICE / "static/legale" / f"{nome}.html").read_text(encoding="utf-8")
    config.SUPPORTO_EMAIL = ""
    senza = rotte_legale._pagina_legale(nome).body.decode()
    ver("mailto:" not in senza and "{{EMAIL" not in senza and "Impostazioni › Assistenza" in senza, f"{nome}: senza email si scrive da dentro Jack")
    ver(not re.search(r"\b(?:a|email|dedicato|indirizzo|in) da dentro Jack|\ba assistenza|: da dentro|, da dentro|via email da|indirizzo qui sopra", senza),
        f"{nome}: nessuna frase spezzata", re.findall(r".{50}(?:da|assistenza) dentro Jack.{30}", senza))
    resto = scritto
    for frase, nuova in rotte_legale._SENZA_EMAIL[:-1]:
        resto = frase.sub(nuova, resto)
    if nome != "vendita":  # li' il modulo di recesso tiene l'indirizzo in un elenco: vale la voce generica
        ver(LINK not in resto, f"{nome}: ogni «scrivi a» ha la sua frase", re.findall(r".{40}" + re.escape(LINK), resto))
    config.SUPPORTO_EMAIL = "aiuto@example.com"
    con_email = rotte_legale._pagina_legale(nome).body.decode()
    ver(con_email.count('href="mailto:aiuto@example.com"') >= scritto.count(LINK) > 0 and "{{" not in con_email,
        f"{nome}: con un'email torna l'indirizzo", con_email.count("mailto:"), scritto.count(LINK))

sys.exit(0 if ok else 1)
