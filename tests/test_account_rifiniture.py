"""L'account dall'inizio alla fine (30/12/2026): i link delle email, l'iscrizione che non riesce, la copia dei dati, quello che resta dopo
l'eliminazione, quello che si cancella da solo. Niente servizi veri, niente rete, niente browser."""
import os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
_nomi = set()
for _f, _re in ((".env.example", r"^#?\s*([A-Z][A-Z_0-9]+)="), ("render.yaml", r"key: ([A-Z_0-9]+)"), (".env", r"^\s*([A-Z][A-Z_0-9]+)\s*=")):
    if (RADICE / _f).exists():
        _nomi |= set(re.findall(_re, (RADICE / _f).read_text(encoding="utf-8", errors="replace"), re.M))
os.environ.update(dict.fromkeys(_nomi, ""))   # prima di importare app: nessuna chiave vera
_numeri = r'(?:int|float)\(os\.environ\.get\("([A-Z_0-9]+)", *"([0-9.]+)"'   # un numero vuoto non si legge: resta quello di serie
os.environ.update({k: v for f in (RADICE / "app").glob("*.py") for k, v in re.findall(_numeri, f.read_text(encoding="utf-8"))})
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SECRET_KEY="k", OPENROUTER_API_KEY="x",
                  SITE_URL="https://jack.prova", EMAIL_MITTENTE="jack@prova.it", POSTI_LIMITATI="0", JACK_SENZA_BROWSER="1")
sys.path.insert(0, str(RADICE))
import asyncio, io, json, time, warnings
from datetime import datetime, timedelta, timezone
warnings.filterwarnings("ignore")
import httpx
from fastapi.testclient import TestClient
from app import (argini, backup, codice, config, conferme, dispositivi, due_passaggi, email_sender, gestione, inviti, main, media, piani, posti,
                 preferenze, rotte_accesso, rotte_account, rotte_chat, segnalazioni, sono_io, storage, temporanee, users)

assert not config.SUPABASE_URL and not config.DATI_LOCALI


async def _niente_rete(self, richiesta, **_):
    raise httpx.ConnectError("niente rete nelle prove", request=richiesta)

httpx.AsyncClient.send = _niente_rete
ok = True


def ver(cond, nome, *extra):
    global ok
    print(("OK   " if cond else "FAIL ") + nome, *([] if cond else extra), flush=True)
    ok &= bool(cond)


def prova(nome):
    """Ogni voce per conto suo: se una si rompe, le altre si vedono lo stesso."""
    def fai(f):
        try:
            f()
        except Exception as exc:  # noqa: BLE001
            ver(False, f"{nome}: la prova si e' fermata", repr(exc)[:300])
    return fai


posta, guasto = [], [None]   # le email partite; l'errore che da' il servizio, se non funziona


async def finta_email(destinatario, oggetto, corpo, allegati=None):
    if guasto[0]:
        raise guasto[0]
    posta.append((destinatario, oggetto, corpo))

email_sender.invia_email = finta_email
email_sender.servizio_configurato = lambda: "prova"
GIU = email_sender.EmailError("il servizio non risponde", 500)
FORSE = email_sender.EmailError("non ha risposto in tempo", forse=True)


def browser():
    rotte_accesso._REGISTRAZIONI.clear()
    return TestClient(main.app, follow_redirects=False, base_url="https://testserver")


def link(i=-1):
    return re.search(r'href="https://jack\.prova([^"]+)"', posta[i][2]).group(1)


def iscrivi(c, email, password="password-123"):
    return c.post("/registrati", data={"email": email, "password": password, "accetto": "1"})


def entra(c, email, password="password-123"):
    return c.post("/login", data={"username": email, "password": password})


def nuovo(email):
    """Un account confermato, e il browser da cui ci si e' entrati."""
    c = browser()
    iscrivi(c, email)
    assert c.get(link()).headers["location"] == "/chat"
    return c, users.trova_da_email(email)["username"]


def tra_un_minuto():
    rotte_accesso._ULTIMO_INVIO.clear()


def elimina(c, nome):
    codice_ = re.compile(r"\b(\d{6})\b")
    r = c.post("/api/elimina-account", json={"conferma": "ELIMINA", "password": "password-123"})
    if r.status_code != 200:   # il codice arriva via email
        r = c.post("/api/elimina-account", json={"conferma": "ELIMINA", "password": "password-123", "codice": codice_.search(posta[-1][1] + posta[-1][2]).group(1)})
    assert r.status_code == 200, r.text
    return r


class FintoDatabase:
    """Segna le scritture che arriverebbero a Supabase."""
    def __init__(self, riga):
        self.riga, self.scritte = riga, []

    def __getattr__(self, _nome):
        return lambda *a, **k: self

    def update(self, campi):
        self.scritte.append(campi)
        self.riga.update(campi)
        return self

    def execute(self):
        return type("R", (), {"data": [dict(self.riga)]})()


# ------------------------------------------------------------------ 1. il link «scegli la password»
@prova("link della password")
def _():
    c, nome = nuovo("uno@prova.it")
    vecchio = users.genera_reset(nome)
    users.imposta_password(nome, "password-456")
    ver(users.consuma_reset(vecchio) is None, "cambiata la password, il link chiesto prima non vale piu'")
    vecchio = users.genera_reset(nome)
    users.imposta_email(nome, "uno-bis@prova.it")
    ver(users.consuma_reset(vecchio) is None, "cambiata l'email, nemmeno")
    vecchio = users.genera_reset(nome)
    users.consuma_conferma(users.nuova_conferma(nome, "uno-ter@prova.it"))
    ver(users.ottieni_utente(nome)["email"] == "uno-ter@prova.it" and users.consuma_reset(vecchio) is None, "e nemmeno cambiandola col link arrivato alla nuova")
    buono = users.genera_reset(nome)
    ver(users.consuma_reset(buono) == nome and users.consuma_reset(buono) is None, "quello nuovo vale, una volta sola")
    for cosa, valore in (("imposta_password", "password-789"), ("imposta_email", "x@prova.it")):
        db = FintoDatabase({"username": "uno", "reset_token": "t", "reset_scade": "s"})
        getattr(users._BackendSupabase(db), cosa)("uno", valore)
        ver(db.riga["reset_token"] is None and db.riga["reset_scade"] is None and len(db.scritte) == 1, f"nel database vero lo stesso, con una scrittura sola ({cosa})")


# ------------------------------------------------------------------ 2. le prove gratuite dopo l'eliminazione
@prova("prove gratuite")
def _():
    c, nome = nuovo("mario.verdolini@prova.it")
    # Quello che era stato scritto quando le prove gratis si davano ancora (fino al 30/12/2026)
    casella = piani._impronta_email("mario.verdolini@prova.it")
    preferenze.aggiorna_interni(piani._PROVA_EMAIL + casella, lambda d: d.__setitem__("_di", nome))
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova_casella", casella))
    preferenze.aggiorna_interni(piani._PROVE_USATE, lambda d: d.__setitem__("team", {f"u:{nome.lower()}": "2026-12-20", f"e:{casella}": "2026-12-20"}))
    di_prima = piani._impronta_email("vecchia@prova.it")
    preferenze.aggiorna_interni(piani._PROVE_USATE, lambda d: d.setdefault("impronte", {}).update({di_prima: nome}))
    users.imposta_email(nome, "un-altra@prova.it")   # l'email di quando e' iniziata la prova non e' piu' quella dell'account
    elimina(c, nome)
    archivio = preferenze._ottieni_backend()._dati
    ver(not rotte_account.preferenze.interni(rotte_account._DA_FINIRE).get("_utenti"), "l'eliminazione e' finita")
    rimasto = {k: v for k, v in archivio.items() if nome in json.dumps([k, v], default=str)}
    ver(not rimasto, "eliminato l'account il nome non resta da nessuna parte", rimasto)
    ver(archivio.get(piani._PROVA_EMAIL + piani._impronta_email("mario.verdolini@prova.it"), {}).get("_di"), "l'impronta della casella resta")
    _c, altro = nuovo("mario.verdolini@prova.it")
    ver(piani.piano_di(altro) == "gratis" and not piani.prova(altro), "e chi rifa' l'account ha Gratis")


@prova("prove gratuite, database fermo")
def _():
    c, nome = nuovo("livia@prova.it")
    piani.piano_di(nome)
    vera = piani.dimentica_nome
    def rotta(_nome):
        raise RuntimeError("il database non risponde")
    piani.dimentica_nome = rotta
    try:
        elimina(c, nome)
    finally:
        piani.dimentica_nome = vera
    ver(users.ottieni_utente(nome), "finche' il nome non e' tolto l'account aspetta: e' li' che si legge la casella")
    ver(rotte_account._elimina_tutto_di(nome, preferenze.interni(rotte_account._DA_FINIRE)["_utenti"][nome]["restano"]) == []
        and not users.ottieni_utente(nome) and nome not in json.dumps(preferenze._ottieni_backend()._dati, default=str), "alla ripresa finisce tutto")


# ------------------------------------------------------------------ 3. quello che si cancella da solo
@prova("pulizie di ogni ora")
def _():
    adesso = time.time()
    preferenze.aggiorna_interni("_posti", lambda d: d.__setitem__("_lista", [
        {"email": "vecchio@prova.it", "da": adesso - 200 * 86400}, {"email": "chiamato@prova.it", "da": adesso - 9 * 86400, "chiamato": adesso - 5 * 86400},
        {"email": "aspetta@prova.it", "da": adesso - 86400}]))
    fa = lambda giorni: (datetime.now(timezone.utc) - timedelta(days=giorni)).isoformat()   # noqa: E731
    for quale, chi, giorni in (("a", "sito:tizia@prova.it", 400), ("b", "sito:caio@prova.it", 20), ("c", "sempronio", 400)):
        segnalazioni._ottieni_backend().salva({"id": quale, "username": chi, "tipo": "problema", "testo": "testo", "dove": "", "creata_at": fa(giorni)})
    asyncio.run(backup.giro())
    ver([v["email"] for v in preferenze.interni("_posti")["_lista"]] == ["aspetta@prova.it"], "lista d'attesa: resta solo chi non e' scaduto")
    ver({s["id"] for s in segnalazioni.elenco(100)} >= {"b", "c"} and "a" not in {s["id"] for s in segnalazioni.elenco(100)},
        "messaggi dal sito: via dopo un anno; quelli degli account no")


# ------------------------------------------------------------------ 4. l'email che non parte
@prova("email che non parte")
def _():
    c = browser()
    iscrivi(c, "dora@prova.it")
    primo = link()
    tra_un_minuto()
    guasto[0] = GIU
    r = entra(c, "dora@prova.it")
    ver(r.status_code == 403 and 'data-modo="confermare"' in r.text and "non riusciamo a mandarti un link nuovo" in r.text, "si dice che il link nuovo non e' partito")
    c.post("/conferma/rimanda", data={"email": "dora@prova.it"})
    guasto[0] = None
    ver(c.get(primo).headers["location"] == "/chat", "e il link che la persona ha gia' vale ancora")

    c = browser()
    iscrivi(c, "elio@prova.it")
    primo = link()
    tra_un_minuto()
    guasto[0] = FORSE
    entra(c, "elio@prova.it")
    guasto[0] = None
    ver("errore=link-scaduto" in c.get(primo).headers["location"], "se l'email forse e' arrivata vale quella nuova")

    c, nome = nuovo("fosca@prova.it")
    c.post("/password-dimenticata", data={"email": "fosca@prova.it"})
    primo = link()
    tra_un_minuto()
    guasto[0] = GIU
    c.post("/password-dimenticata", data={"email": "fosca@prova.it"})
    guasto[0] = None
    ver(users.consuma_reset(primo.rsplit("/", 1)[1]) == nome, "lo stesso per il link della password")

    prima, token = users.link_di(nome, *users.LINK_PASSWORD), users.genera_reset(nome)
    users.imposta_password(nome, "password-456")
    users.rimetti_link(nome, {"reset_token": "x", "reset_scade": "y"}, token)
    ver(users.ottieni_utente(nome)["reset_token"] is None, "un link annullato intanto non torna")


# ------------------------------------------------------------------ 5. iscriversi di nuovo senza aver confermato
@prova("iscriversi di nuovo")
def _():
    iscrivi(browser(), "gino@prova.it")
    tra_un_minuto()
    c = browser()
    r = iscrivi(c, "gino@prova.it", "password-nuova")
    _a, oggetto, corpo = posta[-1]
    ver("Conferma la tua email" in oggetto and "eimposta" not in oggetto + corpo and "un'ora" in corpo, "l'email parla di confermare, non di una password da reimpostare", oggetto)
    ver(sono_io._COL_LINK.search(oggetto), "e Jack la riconosce ancora come un'email da non leggere ad alta voce")
    ver('data-modo="inviata-password"' in r.text and re.search(r'data-per="inviata-password"[^>]*>[^\n]*vale un\'ora', r.text), "la pagina dice quanto vale davvero il link")
    ver(c.post(link(), data={"password": "password-scelta"}).headers["location"] == "/chat" and users.email_confermata(users.trova_da_email("gino@prova.it")),
        "col link si sceglie la password, si conferma e si entra")
    tra_un_minuto()
    c.post("/password-dimenticata", data={"email": "gino@prova.it"})
    ver("Reimposta la tua password" in posta[-1][1], "chi ha gia' confermato riceve l'email di sempre")


# ------------------------------------------------------------------ 6. la copia dei dati
@prova("copia dei dati")
def _():
    c, nome = nuovo("ines@prova.it")
    users.genera_reset(nome)
    libero, chiuso = storage.crea_progetto(nome, "Sito"), storage.crea_progetto(nome, "Diario")
    codice.scrivi(nome, libero["id"], "src/app.js", "console.log('ciao')")
    codice.scrivi(nome, chiuso["id"], "segreto.txt", "solo mio")
    segnalazioni.invia(nome, "problema", "Il pulsante non si vede")
    preferenze.aggiorna_interni(nome, lambda d: d.update(
        _acquisti=[{"id": "cs_numero", "pi": "pi_numero", "centesimi": 300, "crediti": 1200, "quando": "2026-12-01T10:00:00+00:00"}],
        _consensi=[{"cosa": "plus", "quando": "2026-12-01T10:00:00+00:00", "condizioni": "v1", "maggiorenne": True}],
        _recessi=[{"quando": "2026-12-02T10:00:00+00:00", "contratto": "credito", "nome": "Ines", "email": "ines@prova.it", "dichiarazione": "d",
                   "rimborso": 300, "rimborsato": 300}]))
    veri = storage.elenca_progetti
    storage.elenca_progetti = lambda u: [{**p, "locked": p["id"] == chiuso["id"]} for p in veri(u)]
    letto = codice.tutti
    try:
        def scarica(tutto):
            f = io.BytesIO()
            backup.scrivi_dati(nome, tutto, f)
            return f.getvalue().decode("utf-8")
        testo = scarica(False)
        d = json.loads(testo)
        ver([p["file"] for p in d["file_dei_progetti"]] == [{"src/app.js": "console.log('ciao')"}], "i file di Jack Code, e quelli dei progetti col PIN restano fuori")
        ver([p["nome"] for p in json.loads(scarica(True))["file_dei_progetti"]].__len__() == 2, "col PIN ci sono tutti")
        ver([m["testo"] for m in d["messaggi_all_assistenza"]] == ["Il pulsante non si vede"], "i messaggi mandati all'assistenza")
        ver(d["pagamenti"]["acquisti"][0]["centesimi"] == 300 and d["pagamenti"]["consensi"][0]["cosa"] == "plus" and d["pagamenti"]["recessi"][0]["rimborso"] == 300,
            "acquisti, consensi e recessi")
        u, dentro = users.ottieni_utente(nome), json.dumps(d)
        ver(not any(s and str(s) in dentro for s in (u["password_hash"], u["reset_token"], "cs_numero", "pi_numero")), "nessuna impronta, nessun link, nessun numero interno")
        def rotto(*_):
            raise codice.ErroreCodice("non si legge")
        codice.tutti = rotto
        ver(len(json.loads(scarica(True))["file_dei_progetti"]) == 2, "se i file non si leggono, il resto della copia arriva lo stesso")
    finally:
        storage.elenca_progetti, codice.tutti = veri, letto


# ------------------------------------------------------------------ 7 e 8. eliminare mentre Jack lavora
@prova("chat temporanee e file dopo l'eliminazione")
def _():
    ver("chat temporanee" in rotte_account._PASSI, "le chat temporanee sono tra i passi dell'eliminazione")
    c, nome = nuovo("lea@prova.it")
    fatte, vera = [], temporanee.dimentica_tutte
    temporanee.dimentica_tutte = lambda u: (fatte.append(u), vera(u))
    try:
        elimina(c, nome)
    finally:
        temporanee.dimentica_tutte = vera
    ver(fatte == [nome], "e si dimenticano davvero")
    try:
        media.salva_media(nome, "image/png", b"arrivata tardi")
    except argini.TroppoGrande:
        pass
    media.salva_testo(nome, "/media/" + "a" * 32 + ".png", "testo arrivato tardi")
    ver(not [m for m in media._ottieni_backend()._media.values() if m["username"] == nome], "un file che arriva dopo non si conserva")
    vera, dispositivi.nome_eliminato = dispositivi.nome_eliminato, lambda _u: 1 / 0
    try:
        ver(media.salva_media("altra", "image/png", b"foto").startswith("/media/"), "se il database non dice chi e' eliminato si salva come sempre")
    finally:
        dispositivi.nome_eliminato = vera


@prova("risposte in corso")
def _():
    async def scena():
        async def lavoro():
            await asyncio.sleep(30)
        sua, altra = asyncio.create_task(lavoro()), asyncio.create_task(lavoro())
        coda = asyncio.Queue()
        ctx = {"conv_id": "c1", "coda": coda}
        rotte_chat._INVII.update(a=("nina", sua, ctx), b=("olga", altra, {}))
        await asyncio.sleep(0)
        await rotte_account._ferma_risposte("nina")
        esito = sua.cancelled(), altra.done(), ctx.get("salvato"), coda.get_nowait()[0]
        altra.cancel()
        rotte_chat._INVII.clear()
        return esito
    ver(asyncio.run(scena()) == (True, False, True, "fine"), "eliminando l'account si fermano le sue risposte, non quelle degli altri, e la pagina lo sa")
    c, nome = nuovo("piera@prova.it")
    fermate, vera = [], rotte_account._ferma_risposte

    async def segna(u):
        fermate.append((u, bool(users.ottieni_utente(u))))
        await vera(u)
    rotte_account._ferma_risposte = segna
    try:
        elimina(c, nome)
    finally:
        rotte_account._ferma_risposte = vera
    ver(fermate == [(nome, True)], "e succede prima di cancellare")


# ------------------------------------------------------------------ 9. l'iscrizione che non riesce
@prova("iscrizione non riuscita")
def _():
    _c, amica = nuovo("rita@prova.it")
    c = browser()
    c.cookies.set(inviti.COOKIE, inviti.codice(amica))
    prima, guasto[0] = set(preferenze._ottieni_backend()._dati), GIU
    ver(iscrivi(c, "sara@prova.it").status_code == 503 and iscrivi(c, "sara@prova.it").status_code == 503, "l'email non parte: si dice di riprovare")
    guasto[0] = None
    rimaste = set(preferenze._ottieni_backend()._dati) - prima
    ver(not users.trova_da_email("sara@prova.it") and not rimaste, "e dell'account non resta niente", rimaste)
    ver(not preferenze.interni(amica).get("_invitati"), "chi l'ha invitata non la vede contata")
    ver(iscrivi(c, "sara@prova.it").status_code == 200 and preferenze.interni(amica).get("_invitati") == 1, "riuscita l'iscrizione si conta, una volta")
    ver(preferenze.interni(users.trova_da_email("sara@prova.it")["username"]).get("_invitato_da") == amica, "e si sa chi l'ha invitata")


# ------------------------------------------------------------------ 10. «Rimanda l'email»
@prova("rimanda")
def _():
    c = browser()
    iscrivi(c, "teo@prova.it")
    partite = len(posta)
    avviso = lambda r: re.search(r'<p class="a-avviso ok"[^>]*>(.*?)</p>', r.text).group(1)   # noqa: E731
    subito = avviso(c.post("/conferma/rimanda", data={"email": "teo@prova.it"}))
    ver(len(posta) == partite and "mandato un link nuovo" not in subito and "tra un minuto" in subito, "entro un minuto non ne parte un altro, e non si dice il contrario")
    tra_un_minuto()
    dopo = avviso(c.post("/conferma/rimanda", data={"email": "teo@prova.it"}))
    nessuno = avviso(c.post("/conferma/rimanda", data={"email": "nessuno@prova.it"}))
    tra_un_minuto()
    guasto[0] = GIU
    rotto = avviso(c.post("/conferma/rimanda", data={"email": "teo@prova.it"}))
    guasto[0] = None
    ver(len(posta) == partite + 1 and subito == dopo == nessuno == rotto, "dopo parte; la risposta e' sempre la stessa, anche per chi non ha un account")


# ------------------------------------------------------------------ 11. i due passaggi tolti dall'assistenza
@prova("due passaggi tolti dalla Gestione")
def _():
    _c, nome = nuovo("ugo@prova.it")
    due_passaggi.conferma(nome, due_passaggi._codice(due_passaggi.inizia(nome)[0], int(time.time() // 30)))
    assert due_passaggi.attivo(nome)

    async def togli():
        await gestione.agisci("capo", nome, "togli-due-passaggi", "https://jack.prova")
        await asyncio.sleep(0.2)
    partite = len(posta)
    asyncio.run(togli())
    ver(not due_passaggi.attivo(nome) and len(posta) == partite + 1 and posta[-1][0] == "ugo@prova.it" and "assistenza" in posta[-1][2] and "due passaggi" in posta[-1][1],
        "chi li aveva accesi riceve un'email che lo dice")


print("\nTUTTO OK" if ok else "\nCI SONO FAIL")
sys.exit(0 if ok else 1)
