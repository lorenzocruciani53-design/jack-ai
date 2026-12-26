"""Jack trova le app come una persona (app/dove_app.py) e legge la finestra dopo ogni azione (app/elementi.py).
Tutto con un Windows finto: nessuna finestra, clic o programma veri."""
import json
import time
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_dove_app_"))
os.environ.update(JACK_SENZA_CORNICE="1", JACK_PC_DATI=str(PROVA / "dati"), LOCALAPPDATA=str(PROVA / "local"))

from app import dove_app, elementi, pc_schermo as ps  # noqa: E402

ok = True


def chk(nome, condizione, extra=""):
    global ok
    print(("OK   " if condizione else "NO   ") + nome + ("" if condizione else f"  -> {extra}"))
    ok = ok and bool(condizione)


def el(t, n, v="", c=False, x=10, y=10):
    return {"n": n, "t": t, "x": x, "y": y, "p": False, "v": v, "c": c}


try:
    # ------------------------------------------------------------ quale servizio
    s = dove_app.servizio("whatsapp")
    chk("«whatsapp» e' un servizio: prima l'app", s and s["chiave"] == "whatsapp" and not s["sito"] and s["casa"], s)
    chk("«WhatsApp Web» = proprio il sito", dove_app.servizio("WhatsApp Web")["sito"])
    chk("«l'app di WhatsApp» capito", dove_app.servizio("l'app di WhatsApp")["chiave"] == "whatsapp")
    s = dove_app.servizio("web.whatsapp.com")
    chk("l'indirizzo di WhatsApp Web: servizio, pagina principale", s["sito"] and s["casa"], s)
    s = dove_app.servizio("https://mail.google.com/mail/?view=cm&fs=1&to=a@b.it&su=Ciao")
    chk("una mail gia' scritta (link): Gmail, ma non si riusa una scheda", s["chiave"] == "gmail" and not s["casa"], s)
    chk("un sito qualunque e un programma non sono servizi", dove_app.servizio("corriere.it") is None
        and dove_app.servizio("notepad") is None)
    chk("Gmail non ha app: va sul sito", dove_app.servizio("gmail")["sito"])

    wa, gm = dove_app.SERVIZI["whatsapp"], dove_app.SERVIZI["gmail"]
    chk("scheda di WhatsApp riconosciuta", dove_app._titolo_del(wa, "(3) WhatsApp - Google Chrome")
        and dove_app._titolo_del(wa, "WhatsApp"))
    chk("una ricerca su WhatsApp non e' WhatsApp", not dove_app._titolo_del(wa, "come usare whatsapp - Cerca con Google - Google Chrome"))
    chk("Gmail dal titolo della scheda", dove_app._titolo_del(gm, "Posta in arrivo (12) - mario@example.com - Gmail - Google Chrome"))
    chk("Telegram Web dal titolo", dove_app._titolo_del(dove_app.SERVIZI["telegram"], "Telegram Web"))

    # ------------------------------------------------------------ accesso fatto o no
    qr = {"elementi": [el("Text", "Accedi a WhatsApp"), el("Text", "Scansiona il codice QR con il telefono"),
                       el("Hyperlink", "Accedi con il numero di telefono")]}
    chk("schermata col codice QR: accesso non fatto", dove_app.chiede_accesso(qr), dove_app.chiede_accesso(qr))
    chat = {"elementi": [el("ListItem", f"Chat {i} - ho scansionato il codice QR") for i in range(6)]}
    chk("un elenco di chat che parla di QR: l'accesso c'e'", dove_app.chiede_accesso(chat) == "")

    # ------------------------------------------------------------ app del menu Start
    dove_app._APPS.update(t=9e18, v=[{"nome": n, "id": f"id.{n}"} for n in (
        "WhatsApp", "WhatsApp Beta", "Spotify", "Disinstalla Spotify", "Blocco note", "Microsoft Word", "Microsoft Excel")])
    chk("WhatsApp (Store) trovato per nome", dove_app.trova_app(("WhatsApp", "WhatsApp Beta"), esatta=True)["nome"] == "WhatsApp")
    chk("Spotify: l'app, non il suo disinstallatore", dove_app.trova_app("spotify")["nome"] == "Spotify")
    chk("«blocco note» come nel menu Start", dove_app.trova_app("blocco note")["nome"] == "Blocco note")
    chk("nome che non c'e': niente", dove_app.trova_app("photoshop") is None)
    chk("due app simili: si chiede quale", isinstance(dove_app.trova_app("microsoft"), list))

    # ------------------------------------------------------------ profili di Chrome: dove usi il sito
    dati_chrome = PROVA / "local" / "Google" / "Chrome" / "User Data"
    for cartella in ("Default", "Profile 1"):
        (dati_chrome / cartella).mkdir(parents=True)
    (dati_chrome / "Local State").write_text(json.dumps({"profile": {"info_cache": {
        "Default": {"name": "Lorenzo", "user_name": "lorenzo@example.com"},
        "Profile 1": {"name": "Lavoro", "user_name": "info@azienda.example"}}}}), encoding="utf-8")
    uso = lambda host, t: {"profile": {"content_settings": {"exceptions": {"site_engagement": {
        f"https://{host}:443,*": {"last_modified": str(t), "setting": {"lastEngagementTime": t, "rawScore": 9.0}}}}}}}
    (dati_chrome / "Default" / "Preferences").write_text(json.dumps(uso("web.whatsapp.com", 13380000000000000.0)), encoding="utf-8")
    (dati_chrome / "Profile 1" / "Preferences").write_text(json.dumps(uso("mail.google.com", 13380000000000000.0)), encoding="utf-8")
    chk("WhatsApp Web lo usi nel profilo Lorenzo", [p["nome"] for p in dove_app.profili_col_sito("chrome", wa["siti"])] == ["Lorenzo"])
    chk("Gmail nel profilo Lavoro", [p["nome"] for p in dove_app.profili_col_sito("chrome", gm["siti"])] == ["Lavoro"])
    chk("profilo copiato con l'email accorciata: capito", ps._trova_profilo("chrome", "Lavoro (inf…@azienda.example)")["cartella"] == "Profile 1")

    # ------------------------------------------------------------ «la mia mail»: quale?
    veri = dove_app.finestre, dove_app.schede, dove_app.browser_predefinito
    try:
        dove_app.browser_predefinito = lambda: "chrome"
        dove_app.schede = lambda h: []
        dove_app.finestre = lambda: []
        chk("«posta» senza niente di aperto: quella usata nel browser (Gmail)", dove_app.quale_posta() == "gmail")
        dove_app.finestre = lambda: [{"hwnd": 11, "titolo": "Posta in arrivo - Outlook", "exe": "olk.exe"}]
        chk("«posta» con Outlook aperto: Outlook", dove_app.quale_posta() == "outlook")
        dove_app.finestre = lambda: [{"hwnd": 12, "titolo": "Nuova scheda - Google Chrome", "exe": "chrome.exe"}]
        dove_app.schede = lambda h: [el("TabItem", "Posta in arrivo (3) - Gmail")]
        chk("«posta» con Gmail in una scheda dietro: Gmail", dove_app.quale_posta() == "gmail")
    finally:
        dove_app.finestre, dove_app.schede, dove_app.browser_predefinito = veri

    # ------------------------------------------------------------ il Windows finto
    class Finto:
        def __init__(self, app_collegata=False, web_collegato=True):
            self.finestre, self.azioni, self.davanti = [], [], None
            self.app_collegata, self.web_collegato = app_collegata, web_collegato

        def avvia(self, cosa, argomenti=None):
            self.azioni.append(("avvia", cosa, tuple(argomenti or ())))
            if cosa.startswith("shell:AppsFolder"):
                self.finestre.append({"hwnd": 7, "titolo": "WhatsApp", "exe": "whatsapp.root.exe"})
                self.davanti = 7
            else:
                self.finestre.append({"hwnd": 8, "titolo": "WhatsApp - Google Chrome", "exe": "chrome.exe"})
                self.davanti = 8

        def leggi(self, pronto):
            f = next((x for x in self.finestre if x["hwnd"] == self.davanti), None)
            if f and (f["hwnd"] == 7 and not self.app_collegata or f["hwnd"] in (8, 9) and not self.web_collegato):
                return {"finestra": f["titolo"], "elementi": qr["elementi"]}
            return {"finestra": f["titolo"] if f else "", "elementi": [el("Edit", "Cerca o inizia una nuova chat")]
                    + [el("ListItem", n) for n in ("Mamma", "Babbo", "Regali per Babbo", "Calcetto")]}

    def con(finto):
        dove_app.finestre = lambda: list(finto.finestre)
        dove_app.avvia = finto.avvia
        dove_app.leggi = finto.leggi
        dove_app.davanti = lambda h: (finto.azioni.append(("davanti", h)), setattr(finto, "davanti", h))
        dove_app.clicca = lambda x, y: finto.azioni.append(("clicca", x, y))
        dove_app.schede = lambda h: [el("TabItem", "Posta in arrivo - Gmail", x=100, y=10),
                                     el("TabItem", "(2) WhatsApp", x=300, y=10)] if h == 9 else []
        dove_app.browser_predefinito = lambda: "chrome"
        ps._eseguibile_browser = lambda b: r"C:\Programmi\Google\Chrome\chrome.exe" if b == "chrome" else ""

    dove_app.ATTESA_APP = dove_app.ATTESA_SITO = 0.3
    # Il caso di Lorenzo: app installata senza accesso, Chrome chiuso, WhatsApp Web collegato nel profilo Lorenzo.
    f = Finto()
    con(f)
    testo = dove_app.vai("whatsapp")
    lanci = [a for a in f.azioni if a[0] == "avvia"]
    chk("prima prova l'app, poi va su WhatsApp Web", len(lanci) == 2 and lanci[0][1].startswith("shell:AppsFolder")
        and lanci[1][2] == ("--profile-directory=Default", "https://web.whatsapp.com/"), f.azioni)
    chk("racconta perche' (app senza accesso, profilo dove lo usi)", "non ha fatto l'accesso" in testo and "Lorenzo" in testo
        and "e' quello dove usi WhatsApp" in testo, testo)
    chk("e mostra subito le chat, coi numeri", "Adesso, finestra" in testo and "voce di elenco: Babbo" in testo, testo)
    chk("si ricorda la strada", dove_app.ricordo("whatsapp").get("modo") == "sito" and dove_app.ricordo("whatsapp").get("app_senza_accesso"))

    f = Finto()
    con(f)
    dove_app.vai("whatsapp")
    lanci = [a for a in f.azioni if a[0] == "avvia"]
    chk("la volta dopo va dritto su WhatsApp Web (l'app non aveva l'accesso)", len(lanci) == 1 and "web.whatsapp.com" in lanci[0][2][-1], f.azioni)

    # Una scheda di WhatsApp gia' aperta dietro Gmail: si usa quella, niente seconda scheda.
    f = Finto()
    f.finestre = [{"hwnd": 9, "titolo": "Posta in arrivo - Gmail - Google Chrome", "exe": "chrome.exe"}]
    con(f)
    testo = dove_app.vai("web.whatsapp.com")
    chk("scheda gia' aperta: la mette davanti e ci clicca, non apre niente", ("davanti", 9) in f.azioni
        and ("clicca", 300, 10) in f.azioni and not any(a[0] == "avvia" for a in f.azioni), f.azioni)
    chk("e lo dice", "gia' aperto in una scheda di Chrome" in testo, testo)

    # App collegata, sito no (la settimana scorsa l'app non lo era: si riprova lei).
    f = Finto(app_collegata=True, web_collegato=False)
    con(f)
    testo = dove_app.vai("whatsapp")
    chk("sito senza accesso: riprova l'app, che adesso ce l'ha", "l'accesso c'e'" in testo and "voce di elenco: Babbo" in testo, testo)
    chk("e se lo ricorda", dove_app.ricordo("whatsapp").get("modo") == "app")
    try:   # «apri la posta»: cadeva sempre, prima ancora di guardare lo schermo (26/12/2026)
        dove_app.ricorda("posta", chiave="outlook")
        chk("anche quale posta usa", dove_app.ricordo("posta").get("chiave") == "outlook" and dove_app.quale_posta() == "outlook", dove_app.ricordo("posta"))
    except TypeError as exc:
        chk("anche quale posta usa", False, exc)

    # Nessun accesso da nessuna parte: lo dice, e non prova a farlo da solo.
    dove_app.ricorda("whatsapp", app_senza_accesso=0, modo="")
    f = Finto(app_collegata=False, web_collegato=False)
    con(f)
    testo = dove_app.vai("whatsapp")
    chk("niente accesso: chiedi all'utente (codice QR col telefono)", "chiedi all'utente di fare l'accesso" in testo, testo)

    # Profilo chiesto dall'utente, copiato dall'elenco.
    f = Finto()
    con(f)
    dove_app.vai("gmail", profilo="Lavoro (inf…@azienda.example)")
    chk("profilo chiesto: si usa quello", any(a[0] == "avvia" and "--profile-directory=Profile 1" in a[2] for a in f.azioni), f.azioni)

    # WhatsApp usato in due profili: in quello piu' recente l'accesso non c'e', nell'altro si'.
    # Jack prova da solo l'altro profilo e la volta dopo va dritto li'.
    piu = lambda host, t: {"site_engagement": {f"https://{host}:443,*": {"last_modified": str(t), "setting": {
        "lastEngagementTime": t, "rawScore": 9.0}}}}
    (dati_chrome / "Profile 1" / "Preferences").write_text(json.dumps({"profile": {"content_settings": {"exceptions": {
        "site_engagement": {**piu("mail.google.com", 13380000000000000.0)["site_engagement"],
                            **piu("web.whatsapp.com", 13370000000000000.0)["site_engagement"]}}}}}), encoding="utf-8")

    class FintoProfili(Finto):
        def __init__(self, collegati):
            super().__init__(app_collegata=False)
            self.collegati, self.profilo = collegati, ""

        def avvia(self, cosa, argomenti=None):
            super().avvia(cosa, argomenti)
            self.profilo = next((a.split("=", 1)[1] for a in argomenti or () if a.startswith("--profile-directory=")), "")

        def leggi(self, pronto):
            self.web_collegato = self.profilo in self.collegati
            return super().leggi(pronto)
    dove_app.ricorda("whatsapp", app_senza_accesso=time.time(), modo="", profilo="", sito_senza_accesso={})
    f = FintoProfili({"Profile 1"})
    con(f)
    testo = dove_app.vai("whatsapp")
    lanci = [a[2][0] for a in f.azioni if a[0] == "avvia"]
    chk("ricorda che l'app non aveva l'accesso e lo dice", "Ricordo che l'app WhatsApp non aveva l'accesso" in testo, testo)
    chk("Lorenzo chiede il QR: prova da solo il profilo Lavoro, dove l'accesso c'e'", lanci == [
        "--profile-directory=Default", "--profile-directory=Profile 1"] and "nel profilo «Lavoro»" in testo
        and "voce di elenco: Babbo" in testo, (lanci, testo))
    chk("e se lo ricorda: Lavoro funziona, Lorenzo no", dove_app.ricordo("whatsapp").get("profilo") == "Profile 1"
        and "chrome|Default" in dove_app.ricordo("whatsapp").get("sito_senza_accesso", {}))
    f = FintoProfili({"Profile 1"})
    con(f)
    testo = dove_app.vai("whatsapp")
    lanci = [a[2][0] for a in f.azioni if a[0] == "avvia"]
    chk("la volta dopo va dritto nel profilo Lavoro", lanci == ["--profile-directory=Profile 1"]
        and "ha funzionato l'ultima volta" in testo, (lanci, testo))
    # Nessun profilo di Chrome ha l'accesso, Edge si': come una persona prova anche Edge, e se lo ricorda.
    dati_edge = PROVA / "local" / "Microsoft" / "Edge" / "User Data"
    (dati_edge / "Default").mkdir(parents=True)
    (dati_edge / "Local State").write_text(json.dumps({"profile": {"info_cache": {
        "Default": {"name": "Personale", "user_name": ""}}}}), encoding="utf-8")
    (dati_edge / "Default" / "Preferences").write_text(json.dumps(uso("web.whatsapp.com", 13360000000000000.0)), encoding="utf-8")

    class FintoEdge(FintoProfili):
        def avvia(self, cosa, argomenti=None):
            super().avvia(cosa, argomenti)
            if "msedge" in cosa:
                self.finestre[-1] = {"hwnd": 10, "titolo": "WhatsApp - Microsoft Edge", "exe": "msedge.exe"}
                self.davanti, self.profilo = 10, "edge:" + self.profilo

        def leggi(self, pronto):
            self.web_collegato = self.profilo in self.collegati
            if self.davanti == 10:
                self.davanti = 8
                try:
                    return Finto.leggi(self, pronto)
                finally:
                    self.davanti = 10
            return Finto.leggi(self, pronto)
    vero_exe = ps._eseguibile_browser
    ps._eseguibile_browser = lambda b: {"chrome": r"C:\Programmi\Google\Chrome\chrome.exe",
                                        "edge": r"C:\Programmi\Microsoft\Edge\msedge.exe"}.get(b, "")
    dove_app.ricorda("whatsapp", app_senza_accesso=time.time(), modo="", profilo="", browser="", sito_senza_accesso={})
    f = FintoEdge({"edge:Default"})
    con(f)
    ps._eseguibile_browser = lambda b: {"chrome": r"C:\Programmi\Google\Chrome\chrome.exe",
                                        "edge": r"C:\Programmi\Microsoft\Edge\msedge.exe"}.get(b, "")
    testo = dove_app.vai("whatsapp")
    chk("Chrome senza accesso in tutti e due i profili: prova Edge, dove l'accesso c'e'", "l'ho aperto in Edge" in testo
        and "voce di elenco: Babbo" in testo, testo)
    chk("e se lo ricorda: la prossima volta Edge", dove_app.ricordo("whatsapp").get("browser") == "edge", dove_app.ricordo("whatsapp"))
    f = FintoEdge({"edge:Default"})
    con(f)
    ps._eseguibile_browser = lambda b: {"chrome": r"C:\Programmi\Google\Chrome\chrome.exe",
                                        "edge": r"C:\Programmi\Microsoft\Edge\msedge.exe"}.get(b, "")
    dove_app.vai("whatsapp")
    lanci = [a[1] for a in f.azioni if a[0] == "avvia"]
    chk("la volta dopo: dritto su Edge, senza app ne' Chrome", len(lanci) == 1 and "msedge" in lanci[0], f.azioni)
    ps._eseguibile_browser = vero_exe
    shutil.rmtree(dati_edge.parent)
    dove_app.ricorda("whatsapp", app_senza_accesso=0, modo="", profilo="", sito_senza_accesso={})
    chk("in fondo i profili che chiedevano l'accesso", dove_app.ordina_profili(
        "chrome", ["Default", "Profile 1"], ["Default", "Profile 1"], {"sito_senza_accesso": {"chrome|Default": time.time()}})
        == ["Profile 1", "Default"])

    # ------------------------------------------------------------ app del menu Start da pc_apri
    aperte = []
    vero_startfile = os.startfile
    vero_davanti, vero_dopo = ps.finestra_davanti, elementi.dopo_azione
    titoli = iter(["Jack", "Senza nome - Blocco note"] + ["Senza nome - Blocco note"] * 20)
    ps.finestra_davanti = lambda: next(titoli)
    elementi.dopo_azione = lambda pronto=4.0: "\n\nAdesso, finestra «Senza nome - Blocco note»"

    def startfile(cosa):
        aperte.append(cosa)
        if not cosa.startswith("shell:"):
            raise OSError(2, "Impossibile trovare il file specificato")
    os.startfile = startfile
    dove_app.avvia = lambda cosa, argomenti=None: os.startfile(cosa)
    try:
        testo = ps.apri({"cosa": "blocco note"})
        chk("«blocco note» (nome del menu Start) si apre da li'", aperte[-1] == "shell:AppsFolder\\id.Blocco note" and "menu Start" in testo, (aperte, testo))
        chk("e dopo dice cosa c'e'", "Adesso, finestra" in testo, testo)
        chk("nome che non esiste: lo dice", "Non riesco ad aprire" in ps.esegui("schermo_apri", {"cosa": "programmafinto"}).get("errore", ""))
    finally:
        os.startfile = vero_startfile
        ps.finestra_davanti, elementi.dopo_azione = vero_davanti, vero_dopo

    # ------------------------------------------------------------ la finestra letta meglio
    dati = {"finestra": "WhatsApp", "elementi": [
        el("Edit", "Cerca o inizia una nuova chat", v="Zio", c=True), el("ListItem", "Babbo - Ci vediamo stasera?"),
        el("Text", "Babbo"), el("Text", "Nessuna chat trovata per «Zio Peppe»"), el("Text", "Nessuna chat trovata per «Zio Peppe»"),
        el("ProgressBar", "")]}
    testo = elementi.formatta(dati, dopo=True)
    chk("si vede cosa c'e' scritto nel campo e dove sta il cursore", "(contiene «Zio») [cursore qui]" in testo, testo)
    chk("i testi utili ci sono, una volta sola; quelli ripetuti no", testo.count("Nessuna chat trovata") == 1
        and "testo: Babbo" not in testo, testo)
    chk("la barra di caricamento non e' da cliccare", "ProgressBar" not in testo)
    chk("il nome copiato con le note si capisce", elementi._nome_pulito("1. campo di testo: Cerca o inizia una nuova chat (contiene «Zio») [cursore qui]")
        == "Cerca o inizia una nuova chat")
    chk("barra di caricamento = sta caricando", elementi.sta_caricando(dati))
    try:
        elementi.formatta(dati, filtro="Nonna")
        chk("cercare un nome che non c'e': errore", False)
    except elementi.Errore as exc:
        chk("un nome che non c'e': cercalo con la casella di ricerca del programma, non con la foto", "«nome» = «Cerca o inizia una nuova chat»" in str(exc) and "foto" not in str(exc), str(exc))
    chk("la ricerca a vuoto non cancella l'elenco di prima (i numeri valgono ancora)",
        [e["n"] for e in elementi._ultimi][:2] == ["Cerca o inizia una nuova chat", "Babbo - Ci vediamo stasera?"],
        elementi._ultimi)
    novita = {"finestra": "WhatsApp", "elementi": [el("TabItem", "(3) WhatsApp"), el("Text", "Novita': ora ci sono i canali"),
                                                  el("Button", "Continua"), el("Button", "Chiudi")]}
    chk("un avviso davanti: dice di cliccare «Continua»", "clicca «Continua»" in elementi.formatta(novita, dopo=True))
    finestra = {"finestra": "Senza nome - Blocco note", "elementi": [el("Button", "Chiudi"), el("Document", "Editor di testo")]}
    chk("il «Chiudi» della finestra non e' un avviso", "avviso" not in elementi.formatta(finestra, dopo=True))
    pronto = {"elementi": [el("ListItem", f"Chat {i}") for i in range(5)]}
    letture = iter([{"finestra": "W", "elementi": [el("Text", "Caricamento delle chat… 40%")] * 5}, pronto, pronto, pronto])
    vero_interroga = elementi._interroga
    elementi._interroga = lambda *a, **k: {"finestra": "W", **next(letture)}
    try:
        dati = elementi._leggi_dati(3.0)
        chk("aspetta che la pagina abbia caricato", len(dati["elementi"]) == 5 and not dati["caricando"], dati)
        vuoto = {"elementi": [el("Edit", "Cerca o inizia una nuova chat"), *[el("ListItem", f"Chat {i}") for i in range(5)]]}
        elementi._interroga = lambda *a, **k: {"finestra": "WhatsApp", **vuoto}
        chk("testo battuto senza un campo col cursore: lo dice", "non e' finito in un campo" in elementi.dopo_azione(
            0, scritto="Nonna"))
        dentro = {"elementi": [el("Edit", "Cerca o inizia una nuova chat", v="Nonna", c=True), el("ListItem", "Nonna")]}
        elementi._interroga = lambda *a, **k: {"finestra": "WhatsApp", **dentro}
        chk("testo finito nel campo: nessun avviso", "Attenzione" not in elementi.dopo_azione(0, scritto="Nonna"))
    finally:
        elementi._interroga = vero_interroga
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

# ---------------------------------------------------------------- il server: mail gia' scritte, editor da solo
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY="", BREVO_API_KEY="", JACK_PERSONALE="1")
import asyncio  # noqa: E402
from app import ai_router, collegamento_pc  # noqa: E402

link = "https://mail.google.com/mail/?view=cm&fs=1&to=mario.rossi@example.com&cc=ufficio@example.com&su=Riunione&body=ci%20vediamo%20domani"
chk("mail aperta da un link: a chi (anche in copia), oggetto e testo", ai_router._bozza_mail(link) == {
    "a": "mario.rossi@example.com", "cc": "ufficio@example.com", "ccn": "", "oggetto": "Riunione", "testo": "ci vediamo domani"})
chk("un link normale non e' una mail", ai_router._bozza_mail("https://mail.google.com/") is None)
vero_chiedi = collegamento_pc.chiedi


async def titolo_gmail(utente, pc, azione, dati, attesa=0):
    return {"ok": True, "titolo": "Nuovo messaggio - Gmail - Google Chrome"}
collegamento_pc.chiedi = titolo_gmail
try:
    invio = asyncio.run(ai_router._invio_a_qualcuno({"username": "u", "bozza_mail": ai_router._bozza_mail(link)},
                                                    {"id": "pc"}, "pc_clicca_elemento", {"numero": 9, "nome": "Invia"}))
    chk("la conferma mostra destinatario, copia, oggetto e testo", invio and invio["a"] == "mario.rossi@example.com"
        and invio["testo"] == "A: mario.rossi@example.com\nCc: ufficio@example.com\nOggetto: Riunione\n\nci vediamo domani", invio)
finally:
    collegamento_pc.chiedi = vero_chiedi
vero_modello = ai_router._chiama_con_riserve
domande = []


async def parere(messages, model, tools):
    domande.append(messages[-1]["content"])
    return {"choices": [{"message": {"content": "CHI: Calcetto per Marco -> no\nCONDIZIONI: nessuna\nTESTO: giusto\n"
                                                "NO: e' il gruppo Calcetto, non Marco: chiedi all'utente quale Marco"
                                                if "Calcetto" in messages[-1]["content"] else
                                                "CHI: Mamma per Mamma -> giusto\nCONDIZIONI: nessuna\nTESTO: giusto\nOK"}}]}
ai_router._chiama_con_riserve = parere
try:
    st_c = {"user_message": "scrivi a Marco che arrivo tardi", "messages": [
        {"role": "user", "content": "scrivi a Marco che arrivo tardi"},
        {"role": "tool", "content": "Adesso, finestra «WhatsApp»:\n11. pulsante: Calcetto - Luca, Marco, Tu"}]}
    inv = {"a": "Marco su WhatsApp", "testo": "arrivo tardi", "app": "WhatsApp"}
    dubbio = asyncio.run(ai_router._controlla_invio(st_c, inv, {"nome": "Invia"}))
    chk("prima di mandare un secondo parere: il gruppo non e' Marco", "Calcetto" in dubbio and "finestra «WhatsApp»"
        in domande[-1] and "scrivi a Marco" in domande[-1], dubbio)
    chk("rifatta la stessa azione dopo il dubbio: decide Jack", asyncio.run(ai_router._controlla_invio(
        st_c, inv, {"nome": "Invia"})) == "" and len(domande) == 1)
    st_c["messages"][-1]["content"] = "Adesso, finestra «WhatsApp»:\n11. pulsante: Mamma - info contatto"
    n = len(domande)
    st_c["messages"][-1]["content"] = "Adesso, finestra «WhatsApp»:\n11. pulsante: Mamma - info contatto\n12. testo: Tu: Arrivo alle 8!"
    chk("lo stesso messaggio e' gia' nella chat: si ferma subito, senza chiedere all'AI", "gia'" in asyncio.run(
        ai_router._controlla_invio(st_c, {"a": "Mamma", "testo": "arrivo alle 8", "app": "WhatsApp"}, {})) and len(domande) == n)
    st_c["messages"][-1]["content"] = ("Adesso, finestra «WhatsApp»:\n6. voce di elenco: Nonna - Tu: vi aspetto domenica\n"
                                       "11. pulsante: Zio Carlo - info contatto")
    chk("lo stesso messaggio a due persone: l'altra chat nell'elenco non conta", asyncio.run(ai_router._controlla_invio(
        st_c, {"a": "Zio Carlo", "testo": "vi aspetto domenica", "app": "WhatsApp"}, {})) == "")
    chk("se va bene, niente dubbio", asyncio.run(ai_router._controlla_invio(
        st_c, {"a": "Mamma", "testo": "ciao", "app": "WhatsApp"}, {})) == "")
finally:
    ai_router._chiama_con_riserve = vero_modello
st_pc = {"pc_utente": [{"acceso": True}], "nomi_attivi": {"pc_apri"}}
chk("dice «ho letto il gruppo» senza aver usato strumenti: si riprova", ai_router._fatto_a_parole(
    st_pc, "Fatto: ho letto l'ultimo messaggio nel gruppo Calcetto") and ai_router._fatto_a_parole(
    st_pc, "Non posso controllare i messaggi perche' non mi hai chiesto di aprire l'app"))
chk("«ho gia' pensato a tutto» senza strumenti: si riprova", ai_router._fatto_a_parole(
    st_pc, "Mi occupo io del pallone. Ho già pensato a tutto."))
chk("chat, gruppi e risposte vanno al modello forte col PC", all(ai_router._vuole_il_pc(x) for x in (
    "chi c'è nel gruppo Regali per Babbo?", "rispondigli in privato che lo porto io", "dille che arrivo",
    "manda dal mio account di lavoro una mail")) and not ai_router._vuole_il_pc("che tempo fa domani?"))
chk("«dal mio account di lavoro» e' un account nominato", all(ai_router._ACCOUNT_NOMINATO.search(x) for x in (
    "manda dal mio account di lavoro una mail a mario.rossi@example.com", "controlla la mail del lavoro",
    "scrivi dalla posta personale")) and not any(ai_router._ACCOUNT_NOMINATO.search(x) for x in (
    "manda una mail a mario.rossi@example.com", "scrivi a Giulia che domani lavoro da casa")))
chk("una risposta normale va bene", not ai_router._fatto_a_parole(st_pc, "Ciao! Come posso aiutarti?")
    and not ai_router._fatto_a_parole({"pc_utente": [], "nomi_attivi": set()}, "Ho letto il libro"))
chk("cliccare la casella del messaggio non e' mandarlo", asyncio.run(ai_router._invio_a_qualcuno(
    {"username": "u", "testo_scritto": "ciao"}, {"id": "pc"}, "pc_clicca_elemento",
    {"numero": 14, "nome": "Scrivi un messaggio [cursore qui]", "manda_a": "Babbo"})) is None)
chk("i Jack di prima: un nome non trovato si cerca con «Cerca»", "casella «Cerca»" in ai_router._senza_foto(
    "In «WhatsApp» non trovo niente con «Nonna» nel nome: usa pc_guarda_schermo."))
chk("i Jack di prima non spingono piu' verso la foto lenta", "pc_elementi" in ai_router._senza_foto(
    "Aperto notepad. Guarda lo schermo per controllare che sia comparso.") and "schermo" not in ai_router._senza_foto(
    "Cliccato «Invia». Se serve controllare il risultato, guarda lo schermo."))
chk("in una sessione su una cartella «fammi una pagina web» e' lavoro (modello grande)",
    ai_router._vuole_lavoro("fammi una pagina web con un timer") and not ai_router._vuole_lavoro("ciao, come stai?"))
chk("in una cartella le domande sui file vanno al modello grande (il veloce rispondeva a memoria)", all(
    ai_router._vuole_lavoro(x) for x in ("quante righe ha dati.txt?", "dimmi qual è la conclusione della relazione",
                                         "sì, procedi", "ok")) and not ai_router._vuole_lavoro("grazie mille!"))
chk("disco, memoria, IP e calcolatrice sono cose del PC", all(ai_router._vuole_il_pc(x) for x in (
    "quanto spazio libero ho sul disco C?", "quale programma usa più memoria?", "qual è il mio indirizzo IP?",
    "usa la calcolatrice")))
st = {"luogo_pc": {"cartella": "x"}, "nomi_attivi": "leggi_file elenca_cartella"}
chk("descrive un file mai aperto: lo deve leggere", ai_router._file_a_memoria(
    st, "Il file leggimi.txt contiene una spiegazione sull'orto.") and not ai_router._file_a_memoria(st, "Ho creato ciao.txt."))
chk("«Provo con python -m pip.» e si ferma: lo deve fare", "«Provo con python -m pip»" in ai_router._annuncia_e_si_ferma(
    st, "pip non è nel PATH. Provo con python -m pip."))
chk("la chiamata scritta come testo, con un errore inventato, non e' partita: la rifa'", "non e' partita" in
    ai_router._annuncia_e_si_ferma(st, 'Ora sposto i file.\n\n{"error": {"code": "E_ARG", "message": "Invalid"}}'))
chk("...al massimo due volte per richiesta", ai_router._annuncia_e_si_ferma(st, "Ora lancio i test.") == "")
st.pop("spinta_annuncio")
chk("«se vuoi, provo...» o «fatto» non sono passi lasciati a meta'", not ai_router._annuncia_e_si_ferma(
    st, "Fatto. Se vuoi, provo con un altro metodo.") and not ai_router._annuncia_e_si_ferma(st, "Fatto: i test passano."))
st_calc = {"messages": [], "username": "u", "prefs": {}, "luogo_pc": {"cartella": "x"}, "pc_utente": [],
           "user_message": "usa la calcolatrice per fare 1234 per 5678", "nomi_attivi": {"pc_apri", "calcola"}}
conto = {"id": "c1", "function": {"name": "calcola", "arguments": '{"espressione": "1234 * 5678"}'}}
asyncio.run(ai_router._esegui_chiamata(st_calc, conto))
asyncio.run(ai_router._esegui_chiamata(st_calc, {**conto, "id": "c2"}))
chk("«usa la calcolatrice»: il risultato arriva solo dalla Calcolatrice del PC (poi, per controllare, si')",
    "pc_apri «calcolatrice»" in st_calc["messages"][0]["content"] and "7006652" not in st_calc["messages"][0]["content"]
    and "7006652" in st_calc["messages"][1]["content"], st_calc["messages"])
from app import pc_strumenti  # noqa: E402
RIGHE = pathlib.Path(tempfile.mkdtemp(prefix="jack_righe_")).resolve()   # sui PC di GitHub la cartella temporanea ha il nome corto («RUNNER~1»)
(RIGHE / "dati.txt").write_text("".join(f"riga {i}\n" for i in range(1, 38)), encoding="utf-8")
chk("un file di 37 righe (con l'a capo finale) ha 37 righe, non 38", "(37 righe;" in pc_strumenti.leggi(RIGHE, "dati.txt"))
shutil.rmtree(RIGHE, ignore_errors=True)
foto_fatte = []


async def pc_con_foto(utente, pc, azione, dati, attesa=0):
    foto_fatte.append(azione)
    return {"ok": True, "testo": "SCHERMO", "finestre": []}
vero_descrivi = ai_router._descrivi_schermo
collegamento_pc.chiedi = pc_con_foto
ai_router._descrivi_schermo = lambda *_, **__: asyncio.sleep(0, "descritto")
try:
    st = {"username": "u", "luogo_pc": {"pc": "pc", "pc_nome": "PC1"}, "schermo_usato": True, "schermo_ok": {"pc"},
          "modo": "auto"}
    collegamento_pc.elenco = lambda utente: [{"id": "pc", "nome": "PC1", "acceso": True, "alias": "PC1"}]
    for _ in range(3):
        ultimo = asyncio.run(asyncio.wait_for(ai_router._esegui_schermo(st, "pc_guarda_schermo", {}), 20))
    chk("tre foto di fila senza fare niente: la terza non si fa", foto_fatte.count("schermo_guarda") == 2
        and "uguale" in ultimo, (foto_fatte, ultimo))
    foto_fatte.clear()
    ultimo = asyncio.run(asyncio.wait_for(ai_router._esegui_schermo(st, "pc_scrivi_testo", {
        "testo": "Nonna", "numero": 5, "nome": "campo di testo: Cerca o inizia una nuova chat"}), 20))
    chk("scrivere in un campo dato: prima il clic, poi il testo, in un passaggio solo",
        foto_fatte == ["schermo_clicca_elemento", "schermo_scrivi_testo"], foto_fatte)
    foto_fatte.clear(); visti = []
    async def registra(utente, pc_id, azione, a=None, attesa=0):
        visti.append((azione, dict(a or {})))
        return await pc_con_foto(utente, pc_id, azione, a, attesa)
    collegamento_pc.chiedi = registra
    asyncio.run(asyncio.wait_for(ai_router._esegui_schermo(st, "pc_scrivi_testo", {
        "testo": "Arrivo alle 8", "numero": 13, "nome": "Scrivi un messaggio (contiene «ciao Mamm»)"}), 20))
    collegamento_pc.chiedi = pc_con_foto
    chk("nella casella del messaggio si scrive al posto della bozza lasciata li'",
        any(az == "schermo_scrivi_testo" and x.get("sostituisci") for az, x in visti), visti)
    chk("Invio nella ricerca non e' un messaggio da confermare", asyncio.run(ai_router._invio_a_qualcuno(
        st, {"id": "pc"}, "pc_scrivi_testo", {"testo": "Nonna", "invio": True, "numero": 5,
                                              "nome": "Cerca o inizia una nuova chat"})) is None)
except Exception as exc:  # noqa: BLE001
    chk("foto di fila", False, repr(exc))
finally:
    collegamento_pc.chiedi = vero_chiedi
    ai_router._descrivi_schermo = vero_descrivi
eventi = []
ai_router._EVENTI.set(lambda tipo, dato: eventi.append((tipo, json.loads(dato))))
ai_router._mostra_da_solo({"luogo_pc": {"pc": "x"}, "programmi_nuovi": ["utils.py", "gioco/main.py"]})
chk("programma nuovo dimenticato: si apre da solo nell'editor (il file principale)", eventi == [("editor", {"percorso": "gioco/main.py"})], eventi)
eventi.clear()
ai_router._mostra_da_solo({"luogo_pc": {"pc": "x"}, "programmi_nuovi": ["a.py"], "editor_aperto": True, "pagine_nuove": ["index.html"]})
chk("gia' aperto: non si riapre; la pagina nuova va nell'anteprima", eventi == [("anteprima", {"percorso": "index.html"})], eventi)
eventi.clear()
ai_router._mostra_da_solo({"luogo_pc": {"pc": "x", "telefono": True}, "programmi_nuovi": ["a.py"]})
chk("dal telefono niente editor", eventi == [], eventi)
ai_router._EVENTI.set(None)

# «Nella Rubrica Facile segna che…»: e' un programma di questo PC?
import time as _time  # noqa: E402
_veri = dove_app.finestre, dict(dove_app._APPS)
dove_app.finestre = lambda ridotte=False: [{"hwnd": 1, "titolo": "Rubrica Facile", "exe": "rubrica.exe"}, {"hwnd": 2, "titolo": "Registro ore - Palestra", "exe": "palestra.exe"},
                                           {"hwnd": 3, "titolo": "Marte - Wikipedia - Google Chrome", "exe": "chrome.exe"}]
dove_app._APPS.update(t=_time.time(), v=[{"nome": "Danea Easyfatt", "id": "x"}, {"nome": "Registro di sistema", "id": "y"}])
chk("una finestra aperta", dove_app.suoi(["Rubrica Facile"]) == ["Rubrica Facile"], dove_app.suoi(["Rubrica Facile"]))
chk("con la minuscola, se e' aperta", dove_app.suoi(["registro"]) == ["registro"])
chk("installato e chiuso, col nome giusto", dove_app.suoi(["Danea Easyfatt"]) == ["Danea Easyfatt"])
chk("una parola comune non e' un programma installato", dove_app.suoi(["sistema"]) == [] and dove_app.suoi(["Registro"]) == ["Registro"])
chk("la scheda di un browser no, e nemmeno un nome che non c'e'", dove_app.suoi(["Marte"]) == [] and dove_app.suoi(["Divina Commedia"]) == [] and dove_app.suoi([None, "", 3]) == [])
dove_app.finestre = _veri[0]
dove_app._APPS.update(_veri[1])

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
