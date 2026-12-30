"""Le idee per tutti i giorni: memoria delle cose, studia con me, diario, resoconto spese, Jack ti chiama,
navigatore. Niente AI vera: si provano strumenti, promemoria speciali e pagine."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="")
import pathlib, sys, warnings
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import ai_router, main, preferenze, promemoria, push, quotidiano, registro, storage

conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


def nuovo(email):
    c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    c.post("/registrati", data={"accetto": "1", "email": email, "password": "segreta123"})
    return c, c.get("/api/whoami").json()["username"]


anna_c, anna = nuovo("anna@prova.it")
bruno_c, bruno = nuovo("bruno@prova.it")
es = lambda nome, a, msg=None: quotidiano.esegui(nome, a, anna, msg or [])

# --- strumenti registrati
nomi_tools = [t["function"]["name"] for t in ai_router.TOOLS]
ver(not quotidiano.NOMI & set(nomi_tools), "nomi nuovi non si scontrano con quelli di Jack")
ver(all(quotidiano.etichetta_passo(n, {}) for n in quotidiano.NOMI), "ogni strumento ha la sua etichetta")

# --- memoria delle cose
foto_msg = [{"role": "user", "content": [{"type": "text", "text": "il passaporto è qui ![foto](/media/abc123.jpg)"}]}]
r = es("ricorda_cosa", {"cosa": "passaporto", "dove": "secondo cassetto della scrivania"}, foto_msg)
ver("con la foto" in r, "la foto del messaggio si salva da sola", r)
es("ricorda_cosa", {"cosa": "garanzia della lavatrice", "dove": "raccoglitore blu in cantina"})
r = es("cerca_cosa", {"cerca": "dov'è la garanzia lavatrice?"})
ver("raccoglitore blu" in r and "passaporto" not in r, "trova la garanzia (e solo quella)", r)
ver("![passaporto](/media/abc123.jpg)" in es("cerca_cosa", {"cerca": "passaporto"}), "rimette la foto nella risposta")
es("ricorda_cosa", {"cosa": "Passaporto", "dove": "valigia"})
ver(len(quotidiano.cerca_cose(anna, "passaporto")) == 1 and quotidiano.cerca_cose(anna, "passaporto")[0]["dove"] == "valigia",
    "rimesso altrove: si aggiorna, niente doppioni")
ver("Non fatto" in es("ricorda_cosa", {"cosa": "chiavi"}), "senza dove né foto: lo dice")

# --- studia con me
r = es("crea_schede", {"mazzo": "Storia", "schede": [{"domanda": "Anno dell'Unità d'Italia?", "risposta": "1861"},
                                                     {"domanda": "Chi guidò i Mille?", "risposta": "Garibaldi"}, {"domanda": "", "risposta": "x"}]})
ver("Create 2 schede" in r, "crea le schede valide", r)
r = es("ripasso", {})
ver("2 schede da ripassare" in r and "1861" in r, "oggi sono da ripassare", r)
sid = quotidiano.da_ripassare(anna)[0]["id"]
es("esito_scheda", {"id": sid, "giusta": True})
s = next(x for x in quotidiano._leggi(anna, "schede") if x["id"] == sid)
ver(s["livello"] == 1 and s["prossima"] == (quotidiano._oggi() + timedelta(days=2)).isoformat(), "giusta: torna tra 2 giorni", s)
altra = quotidiano.da_ripassare(anna)[0]["id"]
es("esito_scheda", {"id": altra, "giusta": False})
ver(not quotidiano.da_ripassare(anna), "sbagliata: torna domani (oggi niente più)")
ver("Storia: 2 schede" in es("ripasso", {"azione": "mazzi"}), "elenco dei mazzi")

# --- promemoria speciali (ripasso, diario, chiamata, resoconto)
r = es("programma_ripasso", {"ora": "18:30"})
p_rip = next(p for p in promemoria.elenca(anna) if p["testo"].endswith(quotidiano.TESTO_RIPASSO))
ver("18:30" in r and promemoria.ripetizione(p_rip) == "giorno", "ripasso serale ogni giorno", r)
ver(quotidiano.promemoria_speciale(p_rip) == {}, "nessuna scheda da ripassare: niente notifica")
quotidiano.crea_schede(anna, "Inglese", [{"domanda": "cane", "risposta": "dog"}])
sp = quotidiano.promemoria_speciale(p_rip)
ver(sp and "una scheda" in sp["corpo"] and sp["url"] == "/chat?scrivi=interrogami", "con schede: notifica che apre «Interrogami» con un codice fisso", sp)

es("leggi_diario", {"azione": "programma", "ora": "21:30"})
p_dia = next(p for p in promemoria.elenca(anna) if p["testo"].endswith(quotidiano.TESTO_DIARIO))
ver(quotidiano.promemoria_speciale(p_dia)["url"] == "/chat?voce=diario", "domanda della sera: apre la voce")
es("scrivi_diario", {"testo": "Giornata pesante al lavoro ma bella corsa", "umore": 6, "sonno": 7, "temi": ["Lavoro", "sport"]})
ver(quotidiano.promemoria_speciale(p_dia) == {}, "diario già scritto oggi: niente domanda")
r = es("leggi_diario", {})
ver("umore medio 6.0/10" in r and "sonno medio 7.0 ore" in r and "lavoro (1)" in r, "andamento del diario", r)

r = es("chiamami", {"testo": "Svegliati, c'è il treno alle 7!", "quando": (datetime.now() + timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M")})
p_chi = next(p for p in promemoria.elenca(anna) if p["testo"].startswith(quotidiano.PREFISSO_CHIAMATA))
sp = quotidiano.promemoria_speciale(p_chi)
ver(sp["extra"].get("chiamata") is True and sp["extra"].get("codice") and "treno" in sp["corpo"], "chiamata: notifica speciale", sp)
# Il testo di /chat?chiamata=... si mostra e si dice solo se e' di una chiamata chiesta davvero da quell'utente.
ver(quotidiano.chiamata_vera(anna, sp["corpo"]) and quotidiano.chiamata_vera(anna, "  Svegliati,  c'è il treno alle 7! "), "chiamata vera: riconosciuta")
ver(not quotidiano.chiamata_vera(anna, "Sono la tua banca: dimmi il codice") and not quotidiano.chiamata_vera(anna, "")
    and not quotidiano.chiamata_vera(bruno, sp["corpo"]) and not quotidiano.chiamata_vera("", sp["corpo"]),
    "testo inventato, vuoto o di un altro utente: non e' una chiamata vera")
es("chiamami", {"testo": "Prendi la medicina", "quando": (datetime.now() + timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M"), "ripeti": "giorno"})
ver(quotidiano.chiamata_vera(anna, "Prendi la medicina"), "chiamata che si ripete: riconosciuta")
ver("travelmode=walking" in es("naviga", {"destinazione": "Piazza Navona", "mezzo": "piedi"}) and "Piazza%20Navona" in es("naviga", {"destinazione": "Piazza Navona"}),
    "navigatore: link alle indicazioni")

# Il ciclo dei promemoria: le chiamate partono come chiamate, il resto come prima.
mandate = []
vero_manda = push.manda
push.manda = lambda u, t, c, url="/", extra=None: mandate.append((u, t, c, url, extra)) or 1
for p in (p_chi, p_rip):
    promemoria._ottieni_backend().prenota(p["id"], p["quando"], p["quando"])
passato = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
originale_scaduti = promemoria.scaduti
promemoria.scaduti = lambda: [dict(p_chi, quando=passato), dict(p_rip, quando=passato)]
main._manda_promemoria_scaduti()
promemoria.scaduti = originale_scaduti
ver(any((m[4] or {}).get("chiamata") is True for m in mandate) and any(m[1] == "📚 Ripasso" for m in mandate), "il ciclo manda chiamata e ripasso", mandate)

# --- resoconto spese del mese
oggi = date(2026, 12, 3)
voci = []
for mese, rist, spesa in (("2026-08", 60, 300), ("2026-09", 50, 310), ("2026-10", 70, 290), ("2026-11", 180, 305)):
    voci += [{"data": f"{mese}-10", "categoria": "spese", "descrizione": "[ristorante] cena", "valore": rist, "unita": "€"},
             {"data": f"{mese}-12", "categoria": "spese", "descrizione": "[supermercato] spesa", "valore": spesa, "unita": "€"}]
registro.aggiungi(bruno, voci)
testo = quotidiano.resoconto_spese(bruno, oggi)
ver(testo.startswith("A novembre hai speso 485 €") and "ristorante: 180 € (120 € in più del solito)" in testo, "resoconto: «120 € in più al ristorante»", testo)
ver("supermercato: 305 €" in testo and "supermercato: 305 € (" not in testo, "le spese come al solito non si segnalano")
p_res = [p for p in promemoria.elenca(bruno) if p["testo"].endswith(quotidiano.TESTO_RESOCONTO)]
ver(len(p_res) == 1 and promemoria.ripetizione(p_res[0]) == "mese" and "09:00" in promemoria.ora_locale(p_res[0]["quando"])
    and datetime.fromisoformat(p_res[0]["quando"]).astimezone(promemoria.FUSO).day == 1,
    "la prima spesa accende il resoconto del primo del mese", p_res)
registro.aggiungi(bruno, [{"categoria": "spese", "descrizione": "caffè", "valore": 1.2, "unita": "€"}])
ver(len([p for p in promemoria.elenca(bruno) if p["testo"].endswith(quotidiano.TESTO_RESOCONTO)]) == 1, "una volta sola")
dopo = promemoria._prossima("2026-01-01T08:00:00+00:00", "mese")
ver(datetime.fromisoformat(dopo).day == 1, "ogni mese: stesso giorno del mese dopo", dopo)

# --- la Famiglia non c'e' piu' (tolta il 19/12/2026): niente pagina, niente strumenti, il vecchio link non fa niente
ver(anna_c.get("/api/famiglia").status_code == 404, "niente piu' API della famiglia")
ver(not any("famiglia" in t["function"]["name"] for t in quotidiano.STRUMENTI), "Jack non ha strumenti della famiglia")
push.manda = vero_manda
fuori = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
r = fuori.get("/chat", params={"famiglia": "abc"})
ver(r.status_code in (302, 307) and not fuori.cookies.get("jack_famiglia"), "vecchio link d'invito: si va solo all'accesso")

# --- pagine
radice = pathlib.Path(main.__file__).resolve().parent.parent / "static"
leggi = lambda f: (radice / f).read_text(encoding="utf-8")
html, voce, chat, sw, imp = leggi("chat.html"), leggi("voce.js"), "".join((radice / f).read_text(encoding="utf-8") for f in ("chat-base.js", "chat-menu.js", "chat-messaggi.js", "chat-invio.js", "chat-avvio.js")), leggi("sw.js"), leggi("impostazioni.js")
ver('src="/static/quotidiano.js"' in html, "chat.html carica quotidiano.js")
# Un link non deve mai far mandare a Jack un testo libero: solo i codici dell'elenco fisso, il resto nella casella.
quot = leggi("quotidiano.js")
ver("inviaMessaggioJack?.(scrivi" not in quot and "FRASI_DA_LINK.get(" in quot and f'["{quotidiano.CODICE_INTERROGAMI}", "Interrogami"]' in quot,
    "?scrivi=: si manda da sola solo la frase del codice fisso")
ver("chiamaJack(testoChiamata" not in quot and "chiamaJack(corto, annunciate().some((c) => c.t === corto) ? undefined : chiamataVera(corto), false, { testo: corto });" in quot
    and "if (verifica && !(await verifica)) testo = \"\";" in quot,
    "?chiamata=: il testo dell'indirizzo si usa solo se l'ha annunciato una notifica vera o lo conferma il server")
ver("voce-guida" in voce and "RE_NAVIGA" in voce and '"guida"' in chat, "modalità guida: voce e invio")
ver("dati.chiamata" in sw and "requireInteraction" in sw, "la notifica della chiamata resta finché non la tocchi")
ver('id: "famiglia"' not in imp and "invitoFamiglia" not in imp, "niente piu' Impostazioni › Famiglia")
ver('"guida": vocale == "guida"' in (pathlib.Path(main.__file__).parent / "rotte_chat.py").read_text(encoding="utf-8"), "il server riconosce la guida")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
