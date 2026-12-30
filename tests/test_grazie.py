"""«Grazie a te» e i piccoli segni per chi paga (22/12/2026).
1. Il server dice da che giorno dura l'abbonamento (/api/whoami, pagamenti.abbonamento.dal): resta lo stesso con i
   rinnovi, i cambi di piano, la disdetta ripensata e un pagamento in ritardo; riparte solo con un abbonamento nuovo
   dopo un'interruzione. Chi non ha un abbonamento suo (prova, piano regalato) non ha nessun giorno.
2. La pagina: la schermata si carica solo tornando dall'acquisto di un abbonamento, dice le stesse frasi del messaggio
   breve, e il puntino accanto al piano segue la stessa regola della «tessera» per il sito.
Niente browser e niente servizi veri: gli abbonamenti sono scritti come li manda Stripe e passano dalla strada vera."""
import importlib.util
import os
import pathlib
import re
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  MISTRAL_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="",
                  R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="")
from fastapi.testclient import TestClient  # noqa: E402
from app import config, main, pagamenti, preferenze, users  # noqa: E402
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ---------------------------------------------------------------- 1. da che giorno dura l'abbonamento
ORA = datetime.now(timezone.utc).replace(microsecond=0)
GIORNO = timedelta(days=1)
ROMA = ZoneInfo("Europe/Rome")


def entra(nome):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": f"{nome}@esempio.it", "password": "password-123"})
    return c


def avviso(nome, id_, nato, piano="plus", stato="active", fine=None, prova_fino=None, disdetto=False):
    """Un abbonamento come lo manda Stripe, passato dalla stessa strada degli avvisi veri. Ritorna (salvato, doppi)."""
    prezzo = {"plus": 2000, "pro": 10000, "max": 20000}[piano]
    fine = fine or ORA + 20 * GIORNO
    sub = {"id": id_, "status": stato, "created": int(nato.timestamp()), "cancel_at_period_end": disdetto, "cancel_at": None,
           "trial_end": int(prova_fino.timestamp()) if prova_fino else None, "metadata": {"username": nome},
           "items": {"data": [{"id": "si_1", "current_period_start": int((fine - 30 * GIORNO).timestamp()), "current_period_end": int(fine.timestamp()),
                               "price": {"currency": "eur", "unit_amount": prezzo, "recurring": {"interval": "month"}, "lookup_key": f"jack_{piano}_mese_{prezzo}",
                                         "metadata": {"piano": piano}}}]}}
    return pagamenti._applica_abbonamento(nome, pagamenti._riassunto(sub))


def visto(c):
    """L'abbonamento come lo legge la pagina."""
    r = c.get("/api/whoami")
    assert r.status_code == 200, r.text
    return r.json()["pagamenti"]["abbonamento"]


def salva(nome, ab):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_abbonamento", ab))


# Le 23:30 di Londra sono gia' il giorno dopo in Italia: vale il giorno italiano.
nato = (ORA - 40 * GIORNO).replace(hour=23, minute=30, second=0)
primo = (nato + GIORNO).date().isoformat()
c = entra("ada.grazie")
avviso("ada.grazie", "sub_a", nato, fine=ORA - 9 * GIORNO + timedelta(hours=1))
avviso("ada.grazie", "sub_a", nato)
ab = visto(c)
ver(ab["dal"] == primo and ab["piano_cambiato"] is False, "il giorno e' quello in cui l'abbonamento e' partito, ora italiana, e resta dopo il rinnovo", ab)
avviso("ada.grazie", "sub_a", nato, piano="pro")
ab = visto(c)
ver(ab["dal"] == primo and ab["piano_ora"] == "pro" and ab["piano_cambiato"] is True, "passando a Pro il giorno resta, e si sa che il piano e' cambiato", ab)
avviso("ada.grazie", "sub_a", nato, piano="plus")
ver(visto(c)["dal"] == primo and visto(c)["piano_cambiato"] is True, "tornando a Plus resta", visto(c))
avviso("ada.grazie", "sub_a", nato, disdetto=True)
disdetto = visto(c)
avviso("ada.grazie", "sub_a", nato)
ver(disdetto["disdetto"] and disdetto["dal"] == primo and not visto(c)["disdetto"] and visto(c)["dal"] == primo, "disdire e ripensarci non lo cambia", disdetto)
avviso("ada.grazie", "sub_a", nato, stato="past_due")
in_ritardo = visto(c)
avviso("ada.grazie", "sub_a", nato)
ver(in_ritardo["insoluto"] and in_ritardo["dal"] == primo and visto(c)["dal"] == primo, "un rinnovo pagato in ritardo non lo cambia", in_ritardo)

avviso("ada.grazie", "sub_a", nato, stato="canceled")
ver(visto(c) is None, "finito l'abbonamento non c'e' piu' nessun giorno", visto(c))
tornata = ORA - 3 * GIORNO
avviso("ada.grazie", "sub_b", tornata)
ab = visto(c)
ver(ab["dal"] == tornata.astimezone(ROMA).date().isoformat() and ab["piano_cambiato"] is False, "abbonandosi di nuovo dopo un'interruzione si riparte da quel giorno", ab)

c = entra("due.schede")
avviso("due.schede", "sub_1", ORA - 25 * GIORNO)
_, doppi = avviso("due.schede", "sub_2", ORA - GIORNO, piano="pro")
ab = visto(c)
ver(doppi == ["sub_1"] and ab["dal"] == (ORA - 25 * GIORNO).astimezone(ROMA).date().isoformat() and ab["piano_cambiato"] is True,
    "un secondo abbonamento preso mentre il primo vale ancora: nessuna interruzione, resta il primo giorno", ab, doppi)

c = entra("avviso.perso")
avviso("avviso.perso", "sub_v", ORA - 200 * GIORNO, fine=ORA - 100 * GIORNO)  # la fine non e' mai arrivata a Jack
avviso("avviso.perso", "sub_n", ORA - 2 * GIORNO)
ver(visto(c)["dal"] == (ORA - 2 * GIORNO).astimezone(ROMA).date().isoformat(), "se quello vecchio era scaduto da mesi conta il nuovo", visto(c))

# Chi era abbonato prima che Jack segnasse il giorno.
c = entra("vecchio.cliente")
di_prima = {"id": "sub_x", "piano": "plus", "stato": "active", "inizio": (ORA - 5 * GIORNO).isoformat(), "fine": (ORA + 25 * GIORNO).isoformat(), "creato": int((ORA - 65 * GIORNO).timestamp())}
salva("vecchio.cliente", dict(di_prima))
ver(visto(c)["dal"] == (ORA - 65 * GIORNO).astimezone(ROMA).date().isoformat(), "chi era gia' abbonato: il giorno in cui l'abbonamento e' nato su Stripe", visto(c))
salva("vecchio.cliente", {**di_prima, "creato": 0})
ver(visto(c)["dal"] == (ORA - 5 * GIORNO).astimezone(ROMA).date().isoformat(), "se non si sa, l'inizio del periodo in corso", visto(c))
salva("vecchio.cliente", {**di_prima, "creato": 0, "inizio": ""})
ver(visto(c)["dal"] == "", "se non si sa nemmeno quello, niente (mai un giorno inventato)", visto(c))
salva("vecchio.cliente", dict(di_prima))
avviso("vecchio.cliente", "sub_x", ORA - 65 * GIORNO)
ver(preferenze.interni("vecchio.cliente")["_abbonamento"]["dal"] == (ORA - 65 * GIORNO).astimezone(ROMA).date().isoformat(), "al primo avviso di Stripe il giorno si salva")

c = entra("solo.prova")
io = c.get("/api/whoami").json()
ver(io["piano"] == "plus" and io["pagamenti"]["abbonamento"] is None, "la prova gratuita non e' un abbonamento: nessun giorno", io["piano"], io["pagamenti"]["abbonamento"])
ver(datetime.fromisoformat(io["creato"]).tzinfo is not None, "la pagina sa da che giorno usi Jack", io.get("creato"))
preferenze.aggiorna_interni("solo.prova", lambda d: d.__setitem__("_piano_regalato", {"piano": "pro", "fino": (ORA + 30 * GIORNO).isoformat()}))
io = c.get("/api/whoami").json()
ver(io["piano"] == "pro" and io["pagamenti"]["abbonamento"] is None, "un piano regalato nemmeno", io["piano"], io["pagamenti"]["abbonamento"])
c = entra("abbonata.in.prova")
avviso("abbonata.in.prova", "sub_p", ORA - GIORNO, stato="trialing", fine=ORA + 4 * GIORNO, prova_fino=ORA + 4 * GIORNO)
ver(visto(c)["in_prova"] is True and visto(c)["dal"] == (ORA - GIORNO).astimezone(ROMA).date().isoformat(),
    "chi si abbona durante la prova ha il giorno, e si sa che non ha ancora pagato", visto(c))


# ---------------------------------------------------------------- 2. la pagina
def leggi(*p):
    return RADICE.joinpath(*p).read_text(encoding="utf-8")


grazie, imp, menu = leggi("static", "grazie.js"), leggi("static", "impostazioni.js"), leggi("static", "chat-menu.js")
peso = len(grazie.encode())
ver(peso <= 6500, "grazie.js resta leggero (circa 6 KB, stile compreso)", peso)
caricano = [f.name for f in (RADICE / "static").iterdir() if f.suffix in (".html", ".js") and "/static/grazie.js" in f.read_text(encoding="utf-8")]
ver(caricano == ["impostazioni.js"] and imp.count("caricaGrazie()") == 1, "si carica solo da impostazioni.js, in un punto solo: mai all'avvio", caricano, imp.count("caricaGrazie()"))

ritorno = imp[imp.index("async function ritornoPagamento() {"):]
ritorno = ritorno[:ritorno.index("\n  }\n")]
PASSI = ["history.replaceState(", 'if (tipo === "pagamenti")', 'if (esito !== "ok")', 'appenaAbbonato = tipo === "abbonamento";',
         "appenaAbbonato ? caricaGrazie() : null", "/api/pagamenti/conferma", 'if (d.tipo === "crediti") { window.JackCredito?.tornato(lavoro, stile);',
         'if (d.tipo === "abbonamento" && await ringrazia(grazie, d, ogni)) return;', 'avviso(d.tipo === "abbonamento" && ogni === "anno" ?',
         'return apri(d.ricarica ? "credito" : "abbonamento");\n      }']
posti = [ritorno.find(p) for p in PASSI]
ver(all(p >= 0 for p in posti) and posti == sorted(posti) and ritorno.count("ringrazia(") == 1,
    "prima si pulisce l'indirizzo (ricaricando non si ripete); la schermata c'e' solo per un abbonamento pagato, se no resta il messaggio di sempre",
    [p for p, q in zip(PASSI, posti) if q < 0] or posti)
aspetta = imp[imp.index("async function ringrazia("):]
aspetta = aspetta[:aspetta.index("\n  }\n")]
ver("setTimeout(ok, 1500)" in aspetta and "if (!mostraGrazie) return false;" in aspetta and "onerror: () => ok(null)" in imp,
    "se grazie.js non arriva entro un secondo e mezzo si usa il messaggio di sempre")

# Le sei frasi sul rinnovo sono le stesse del messaggio breve.
def pulita(f):
    return re.sub(r"\$\{[^}]*\}", "{}", f)


brevi = {pulita(f)[len("Fatto: ora hai {}. "):] for f in re.findall(r"`(Fatto: ora hai [^`]*)`", ritorno)}
blocco = grazie[grazie.index("const rinnovo ="):grazie.index('document.createElement("dialog")')]
mie = {pulita(f) for f in re.findall(r"[`\"]((?:Fino al|Si rinnova)[^`\"]*)[`\"]", blocco)}
ver(len(brevi) == 6 and mie == brevi, "la schermata e il messaggio breve dicono le stesse sei frasi sul rinnovo", sorted(mie ^ brevi))
ver('pezzo("[data-no-traduci]").textContent = nome + ", ";' in grazie and re.findall(r"\$\{([^}]*)\}", grazie[grazie.index("dlg.innerHTML ="):grazie.index("const pezzo =")]) == ["STILE"],
    "il nome della persona entra come testo, mai dentro l'HTML, e non si traduce (Rosa resta Rosa)")
ver("prefers-reduced-motion" in grazie and "dataset.animazioni" in grazie and "showModal()" in grazie, "con le animazioni ridotte si vede subito la fine; e' una finestra vera")
ver(not re.search(r"claude|gemini|gpt|grok|mistral|openrouter", grazie, re.I), "nessun nome di AI")

# Il puntino e la tessera per il sito (chat-messaggi.js): la stessa regola, tutta.
REGOLA = ["ab?.dal", "!ab.insoluto", "!ab.in_prova", "!a.amministratore", "!a.team"]
puntino = re.search(r'classList\.toggle\("paga", ([^\n]*)\);', menu)
tessera = re.search(r"const paga = ([^\n]*);", leggi("static", "chat-messaggi.js"))
ver(puntino and puntino[1].lstrip("!") == " && ".join(REGOLA), "il puntino: solo un abbonamento proprio, pagato (non prova, regali, Team, amministratori, rinnovi non pagati)", puntino and puntino[1])
ver(tessera and all(r in tessera[1] for r in REGOLA), "la tessera per il sito segue la stessa regola", tessera and tessera[1])
stile = leggi("static", "stile-base.css")
ver(re.search(r"\n\.piano-utente\.paga::before \{[^}]*#a8572a", stile) and 'html[data-tema="scuro"] .piano-utente.paga::before { background: #e39a6b; }' in stile,
    "il puntino ha il colore di chi paga, nei due temi")

# Chi si e' appena abbonato non deve leggere «Vuoi restare su Plus?», ne' trovarsi il giro delle Novita' sotto la schermata.
prova = imp[imp.index("const resta = new Date(a.prova.fino)") - 900:imp.index('foglio("Ultimo giorno di Plus gratis"')]
ver("if (a.pagamenti?.abbonamento || appenaAbbonato) return;" in prova, "niente «Ultimo giorno di Plus gratis» a chi si e' abbonato")
ver("ora sei su Gratis" not in imp, "finita la prova non si annuncia niente: si va avanti con Gratis")
ver("dialog.grazie" in leggi("static", "novita.js"), "il giro delle Novita' aspetta che la schermata sia chiusa")

# Le frasi nuove sono intere: chi raccoglie le frasi da tradurre le trova tutte.
estrattore = RADICE / "scripts" / "estrai_frasi.py"
if estrattore.exists():
    spec = importlib.util.spec_from_file_location("estrai_frasi_per_test", estrattore)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)  # definisce solo funzioni: il file delle frasi lo scrive solo se lanciato a mano
    attese = mie | {"Tu vivi.", "Jack lavora.", "Grazie a te.", "Tu, dal {}", "da oggi hai {}.", "Da oggi hai {}.", "Jack non ha pubblicità: lo tieni acceso anche tu.",
                    "Dagli un lavoro", "Digli cosa manca", "Con Jack dal {}", "Con Jack dal {}, con {} dal {}.", "Con Jack dal {}, con l'abbonamento dal {}.",
                    "Con Gratis resti comunque con Jack, dal {}."}
    mancano = attese - set(modulo.frasi())
    ver(not mancano, "le frasi nuove finiscono tutte tra quelle da tradurre", sorted(mancano))
else:
    print("OK   (scripts/estrai_frasi.py non c'e': salto il controllo sulle frasi da tradurre)")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
