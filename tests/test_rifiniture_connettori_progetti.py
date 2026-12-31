"""Rifiniture prima del lancio (30/12/2026) in promemoria, Connettori, documenti e Progetti:
1) il 31 di ogni mese non diventa il 28 per sempre; 2) le notifiche senza «[ogni giorno]» davanti; 3) un accesso che non scade non si dice
scaduto dopo un'ora; 4) tolto Google Calendar, Gmail resta; 5) «collegato» solo se il permesso c'e'; 6) una mail incerta non e' «non partita»;
7) il calendario nell'ora di chi vive all'estero; 8) fogli Excel coi nomi lunghi uguali; 9) piu' di dieci punti in una diapositiva; 10) tabella
del PDF intera; 11) caratteri invisibili; 12) la pagina di un progetto quando cade la rete.
Niente rete, niente browser, archivio in memoria. La pagina (JavaScript) si prova se c'e' node (o JACK_NODE)."""
import asyncio
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
# Vuote, non tolte: tolte, il file .env le rimetterebbe e la prova scriverebbe nel database vero.
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="t",
                  RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="")
sys.path.insert(0, str(RADICE))
from datetime import datetime, timedelta, timezone  # noqa: E402
from unittest.mock import patch  # noqa: E402
from urllib.parse import parse_qs, urlparse  # noqa: E402
import httpx  # noqa: E402
from app import config, connettori as c, connettori_strumenti as s, documenti, preferenze, presentazioni, proattivo, promemoria as pr, push, strumenti_ai  # noqa: E402
c.compresi = lambda u: True   # qui si provano gli strumenti: chi li ha lo prova test_connettori_dal_plus.py
assert not config.SUPABASE_URL, "la prova non deve mai usare il database vero"
config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "cliente", "segreto"
config.GITHUB_CLIENT_ID, config.GITHUB_CLIENT_SECRET = "cliente", "segreto"
ok = True
def ver(cond, m, *extra):
    global ok
    print(("OK   " if cond else "FAIL ") + m, *([] if cond else extra))
    ok &= bool(cond)
def prova(nome, f):
    """Una voce alla volta: se una si rompe, le altre si provano lo stesso."""
    try:
        f()
    except Exception as exc:  # noqa: BLE001
        ver(False, nome, f"{type(exc).__name__}: {exc}")
class Orologio(datetime):
    adesso = None
    @classmethod
    def now(cls, tz=None):
        return cls.adesso.astimezone(tz)


# ------------------------------------------------------------------ promemoria
def ogni_mese():
    def giorni(inizio, volte):
        with patch.object(pr, "datetime", Orologio):
            Orologio.adesso = Orologio.fromisoformat(inizio + "+00:00") - timedelta(days=1)
            p = pr.crea("mensile", "Paga l'affitto", inizio, "mese")
            fuori = []
            for _ in range(volte):
                Orologio.adesso = Orologio.fromisoformat(p["quando"]) + timedelta(seconds=20)
                p = {**p, "quando": pr.prossima_volta(p)}
                fuori.append(datetime.fromisoformat(p["quando"]).astimezone(pr.FUSO))
        return fuori
    g = giorni("2027-01-31T09:00", 5)
    ver([(d.month, d.day) for d in g] == [(2, 28), (3, 31), (4, 30), (5, 31), (6, 30)], "il 31 di ogni mese: dopo febbraio torna il 31", g)
    ver(all(d.hour == 9 for d in g), "sempre alle 9, anche con l'ora legale")
    ver([(d.month, d.day) for d in giorni("2028-01-30T09:00", 2)] == [(2, 29), (3, 30)], "il 30, con l'anno bisestile")
    ver([(d.month, d.day) for d in giorni("2027-01-28T09:00", 2)] == [(2, 28), (3, 28)], "il 28 resta il 28")
    crea = next(t for t in strumenti_ai.STRUMENTI if t["function"]["name"] == "crea_promemoria") if hasattr(strumenti_ai, "STRUMENTI") else None
    testo = json.dumps(crea) if crea else (RADICE / "app" / "strumenti_ai.py").read_text(encoding="utf-8")
    ver('"lavorativi", "mese"' in testo, "Jack sa di poter ripetere ogni mese")


def notifiche_pulite():
    from app import main, rotte_promemoria as rotte
    domani = (datetime.now(pr.FUSO) + timedelta(days=1)).isoformat()
    p = pr.crea("pulito", "Prendi la medicina", domani, "giorno")
    mandate = []
    with patch.object(push, "manda", lambda u, titolo, corpo, **k: mandate.append(corpo) or 1):
        main._manda_promemoria({**p, "quando": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()})
    ver(mandate == ["Prendi la medicina"], "la notifica dice il promemoria, senza «[ogni giorno]»", mandate)
    with patch.object(rotte, "_require_user", lambda r: "pulito"):
        futuri = rotte.api_promemoria_futuri(None)["promemoria"]
        ver([x["testo"] for x in futuri] == ["Prendi la medicina"], "anche nella sveglia del telefono", futuri)
        pr._ottieni_backend()._promemoria[p["id"]]["quando"] = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        class Richiesta:
            query_params = {}
        dovuti = rotte.api_promemoria_dovuti(Richiesta())["promemoria"]
        ver([x["testo"] for x in dovuti] == ["Prendi la medicina"], "e nell'avviso dentro Jack", dovuti)
    domenica = datetime(2027, 1, 3, 18, 0, tzinfo=pr.FUSO)
    with patch.object(pr, "datetime", Orologio):
        Orologio.adesso = Orologio.fromisoformat("2027-01-01T09:00:00+00:00")
        pr.crea("settimana", "le notizie", "2027-01-05T08:00", "giorno", esegui=True)
    m = proattivo.scegli("settimana", domenica)
    ver(m and "le notizie" in m["testo"] and "[" not in m["testo"], "la settimana che arriva, senza parentesi", m)


# ------------------------------------------------------------------ Connettori
RISPOSTA, REVOCHE, CORPI, CHIESTI = {}, [], [], []
def servizi(req):
    host, path = req.url.host, req.url.path
    if path == "/revoke":
        REVOCHE.append(1)
        return httpx.Response(200)
    if path in ("/token", "/login/oauth/access_token"):
        return httpx.Response(200, json=RISPOSTA)
    if host == "openidconnect.googleapis.com":
        return httpx.Response(200, json={"email": "anna@esempio.it"})
    if path.endswith("/messages/send"):
        import base64
        grezzo = base64.urlsafe_b64decode(json.loads(req.content)["raw"]).decode()
        if "lenta@" in grezzo:
            raise httpx.ReadTimeout("lenta")
        return httpx.Response(403) if "vietata@" in grezzo else httpx.Response(200, json={"id": "1"})
    if path.endswith("/calendars/primary/events"):
        if req.method == "POST":
            CORPI.append(json.loads(req.content))
            return httpx.Response(200, json={"id": "e"})
        CHIESTI.append(dict(req.url.params))
        return httpx.Response(200, json={"items": [{"id": "e", "summary": "Riunione", "start": {"dateTime": "2027-02-10T15:00:00Z"},
                                                    "end": {"dateTime": "2027-02-10T16:00:00Z"}}]})
    return httpx.Response(404)
c.TRASPORTO = httpx.MockTransport(servizi)
run = asyncio.run
async def si(*a):
    return True


def collega(chi, servizio, **risposta):
    RISPOSTA.clear()
    RISPOSTA.update(access_token="acc", **risposta)
    async def fai():
        stato = parse_qs(urlparse(await c.inizia(chi, servizio, "https://jack.esempio/connettori/ritorno")).query)["state"][0]
        return await c.completa(chi, stato, "codice", "")
    return run(fai())


def senza_scadenza():
    meta = {"url": "https://github.test/mcp", "token_endpoint": "https://github.test/token", "client_id": "x", "client_secret": "y", "resource": ""}
    def flusso(risposta):
        RISPOSTA.clear()
        RISPOSTA.update(risposta)
        g = run(c._gettoni({"servizio": "github", "ritorno": "r", "verifier": "v", "mcp": meta}, "cod"))
        voce = {"id": "gh", "servizio": "github", "account": "anna", "nome": "", "rotto": False,
                "segreto": c._cifra({"access": g["access"], "refresh": g["refresh"], "scade": g["scade"], "mcp": meta})}
        c._modifica("octo", lambda e: e.__setitem__(slice(None), [voce]))
        return voce
    voce = flusso({"access_token": "gh-acc"})
    import time as t
    vero = t.time
    with patch.object(c.time, "time", lambda: vero() + 2 * 3600):
        try:
            dopo = run(c.gettone("octo", voce))
        except c.ErroreConnettore as exc:
            dopo = str(exc)
    ver(dopo == "gh-acc" and not c.elenco("octo")[0]["rotto"], "un accesso senza scadenza vale anche dopo due ore", dopo)
    try:
        run(c.gettone("octo", voce, forza=True))
        ver(False, "rifiutato dal servizio: va ricollegato")
    except c.ErroreConnettore:
        ver(c.elenco("octo")[0]["rotto"], "rifiutato dal servizio: va ricollegato")
    voce = flusso({"access_token": "gh-acc", "expires_in": 600})
    ver(c.segreto_di(voce)["scade"] < vero() + 700, "se il servizio dice quando scade, vale quello")


def google_insieme():
    for servizio in ("gmail", "google_calendar"):
        ver(collega("anna", servizio, refresh_token="ref", expires_in=3600)["esito"] == "fatto", f"collegato {servizio}")
    ids = {v["servizio"]: v["id"] for v in c.elenco("anna")}
    REVOCHE.clear()
    run(c.scollega("anna", ids["google_calendar"]))
    ver(not REVOCHE and [v["servizio"] for v in c.elenco("anna")] == ["gmail"], "tolto il Calendario, il permesso di Gmail non si ritira", REVOCHE)
    run(c.scollega("anna", ids["gmail"]))
    ver(len(REVOCHE) == 1 and not c.elenco("anna"), "tolta l'ultima app di quell'account, il permesso si ritira")


def permesso_mancante():
    r = collega("bea", "gmail", refresh_token="ref", expires_in=3600, scope="openid https://www.googleapis.com/auth/userinfo.email")
    ver(r["esito"] == "errore" and "Gmail" in r["messaggio"] and not c.elenco("bea"), "caselle di Google vuote: non si dice «collegato»", r)
    r = collega("bea", "gmail", refresh_token="ref", expires_in=3600, scope="openid https://www.googleapis.com/auth/gmail.readonly")
    ver(r["esito"] == "fatto", "con il permesso di leggere si collega", r)


def mail_incerta():
    collega("carla", "gmail", refresh_token="ref", expires_in=3600)
    r = run(s.esegui({"username": "carla"}, "posta_a_tanti", {"destinatari": "uno@esempio.it, lenta@esempio.it, vietata@esempio.it", "oggetto": "Ciao", "testo": "Ciao"}, si))
    non_partite = r.split("Non partite:")[1].split(". ")[0] if "Non partite:" in r else ""
    ver("Mandate 1 mail su 3" in r and "vietata@esempio.it" in non_partite, "quella rifiutata e' tra le non partite", r)
    ver("lenta@esempio.it" not in non_partite and "non so se sono partite: lenta@esempio.it" in r and "Non rimandarle" in r, "quella senza risposta no: potrebbe essere arrivata", r)


def ora_sua():
    preferenze.imposta("dana", {"paese": "US", "fuso": "America/New_York"})
    for chi in ("dana", "enza"):
        collega(chi, "google_calendar", refresh_token="ref", expires_in=3600)
    visti = []
    async def consenso(d, sempre):
        visti.append(d["comando"])
        return True
    def crea(chi):
        run(s.esegui({"username": chi}, "calendario_crea", {"titolo": "Riunione", "inizio": "2027-02-10T15:00"}, consenso))
        return CORPI[-1]["start"]
    ver(crea("dana") == {"dateTime": "2027-02-10T15:00:00-05:00", "timeZone": "America/New_York"} and "15:00–16:00" in visti[-1], "a New York le 15 sono le 15 di New York", CORPI)
    ver(crea("enza") == {"dateTime": "2027-02-10T15:00:00+01:00", "timeZone": "Europe/Rome"}, "in Italia resta l'ora italiana", CORPI)
    leggi = lambda chi: run(s.esegui({"username": chi}, "calendario_eventi", {"da": "2027-02-10", "a": "2027-02-10"}, consenso))  # noqa: E731
    r = leggi("dana")
    ver("10:00–11:00" in r and CHIESTI[-1]["timeMin"] == "2027-02-10T00:00:00-05:00", "e gli impegni si leggono nella sua ora", r, CHIESTI)
    ver("16:00–17:00" in leggi("enza"), "in Italia come prima")


# ------------------------------------------------------------------ documenti
def fogli_lunghi():
    import openpyxl
    nomi = ["Spese straordinarie condominio 2025", "Spese straordinarie condominio 2026", "SPESE straordinarie condominio 2027"]
    dati = documenti.crea("excel", "Spese", fogli=[{"nome": n, "righe": [["Voce", "Euro"], ["Tetto", str(i)]]} for i, n in enumerate(nomi)])[1]
    libro = openpyxl.load_workbook(io.BytesIO(dati))
    ver(len(libro.sheetnames) == 3 and len({n.lower() for n in libro.sheetnames}) == 3 and all(len(n) <= 31 for n in libro.sheetnames), "nomi dei fogli diversi e mai oltre 31 caratteri", libro.sheetnames)
    ver([libro[n]["B2"].value for n in libro.sheetnames] == [0, 1, 2], "ognuno coi suoi dati")


def punti_tutti():
    from pptx import Presentation
    def scritti(dati):
        p = Presentation(io.BytesIO(dati))
        return [[x.text for f in d.shapes if f.has_text_frame for x in f.text_frame.paragraphs if x.text] for d in p.slides]
    d = scritti(presentazioni.crea("Italia", [{"titolo": "Le regioni", "punti": [f"Regione {i}" for i in range(20)]}, {"titolo": "Fine", "punti": []}]))
    ver(sum("Regione" in t for x in d for t in x) == 20 and len(d) == 4 and all(sum("Regione" in t for t in x) <= 10 for x in d), "venti punti: ci sono tutti, dieci per diapositiva", d)
    try:
        presentazioni.crea("Tante", [{"titolo": f"N {i}", "punti": ["x"]} for i in range(31)])
        ver(False, "piu' di trenta: si dice, non se ne perde una in silenzio")
    except ValueError as exc:
        ver("31" in str(exc) and "30" in str(exc), "piu' di trenta: si dice, non se ne perde una in silenzio", exc)


def tabella_pdf():
    from pypdf import PdfReader
    def testo(quante, altre=0):
        lungo = " ".join(f"parola{i}." for i in range(quante))
        dati = documenti.crea("pdf", "Preventivo", tabella=[["Voce", "Descrizione"] + ["x"] * altre, ["Bagno", lungo], ["Fine", "ultima"]])[1]
        pagine = [p.extract_text() for p in PdfReader(io.BytesIO(dati)).pages]
        return "\n".join(pagine), len(pagine)
    t, _n = testo(60)
    ver(all(f"parola{i}." in t for i in range(60)) and "ultima" in t, "il testo di una casella del PDF c'e' tutto")
    t, n = testo(150, 6)
    ver(all(f"parola{i}." in t for i in range(150)) and "ultima" in t and n > 1, "anche se una casella e' piu' lunga di una pagina", n)


def invisibili():
    for formato in ("word", "excel", "pdf", "testo"):
        try:
            dati = documenti.crea(formato, "Formule\x0c", sezioni=[{"titolo": "\x08Parte", "testo": "riga uno \x0crac\nriga due"}], tabella=[["A", "B"], ["\x07x", "2"]])[1]
            ver(len(dati) > 50, f"caratteri invisibili: il file {formato} nasce lo stesso")
        except Exception as exc:  # noqa: BLE001
            ver(False, f"caratteri invisibili: il file {formato} nasce lo stesso", f"{type(exc).__name__}: {exc}")


# ------------------------------------------------------------------ la pagina di un progetto
FINTA = r"""
const fs = require("fs");
class El {
  constructor(tag, cl, testo) { this.tag = tag; this.className = cl || ""; this.textContent = testo || ""; this.dataset = {}; this.children = []; this.ev = {}; this.style = {}; this.isConnected = true;
    this.classList = { add() {}, remove() {} }; }
  append(...x) { this.children.push(...x); } replaceChildren(...x) { this.children = x; }
  addEventListener(n, f) { this.ev[n] = f; } setAttribute() {} insertAdjacentHTML() {} focus() {} contains() { return false; }
  insertBefore(x) { this.children.push(x); } querySelector() { return null; }
  get lastElementChild() { return this.children.at(-1); }
}
const cerca = (e, f) => { if (!(e instanceof El)) return null; if (f(e)) return e; for (const x of e.children) { const y = cerca(x, f); if (y) return y; } return null; };
const attese = []; let rete = true, chieste = [];
const dati = (altro) => ({ nome: "Bagno", al_lavoro: true, file: [], trovati: [], memoria: [], scadenze: [], servono: [], in_parte: [], rientro: [], controllato: 0, separato: false, scheda: { cosa: "Rifare il bagno", tappe: [], prossimo: "" }, ...altro });
const globali = {
  window: {}, document: { hidden: false, activeElement: null, addEventListener() {}, getElementById: () => null, createTextNode: (t) => t }, setTimeout: (f, ms) => { attese.push(f); return attese.length; }, clearTimeout: () => { attese.length = 0; },
  svg: (x) => x, elemento: (...a) => new El(...a), IC: {}, traduciFrase: (x) => x, avviso() {}, erroreDa: async () => "senza rete", paginaProgettiEl: { hidden: false }, ricaricaElenco() {},
  bottoneVoce: () => new El("button"), chatDelProgetto: () => [], gruppoData: () => "Oggi", quandoAggiornato: () => "oggi", indietroProgetti() {}, requestAnimationFrame() {},
  api: async (url, o) => { chieste.push([url, o]); return rete ? { ok: true, json: async () => dati() } : { ok: false, status: 503 }; },
};
new Function(...Object.keys(globali), fs.readFileSync(process.argv[2], "utf8"))(...Object.values(globali));
const respira = async () => { for (let i = 0; i < 30; i++) await null; };
(async () => {
  const box = new El("div");
  globali.window.JackProgetti.mostra({ id: "p1", name: "Bagno" }, box); await respira();
  rete = false; attese.shift()(); await respira();
  console.log(attese.length ? "si" : "no");                       // la rete e' caduta: c'e' un'altra domanda in programma?
  rete = true; if (attese.length) { const prima = chieste.length; attese.shift()(); await respira(); console.log(chieste.length > prima && attese.length ? "si" : "no"); } else console.log("no");
  const radice = box.children[0], pezzo = cerca(radice, (e) => e.className === "pj-pezzo pj-scheda");
  cerca(pezzo, (e) => e.className === "pj-cosa-riga").children[1].ev.click();
  const f = cerca(pezzo, (e) => e.tag === "form"), t = cerca(f, (e) => e.tag === "textarea");
  t.value = "Rifare il bagno entro marzo"; rete = false; f.ev.submit({ preventDefault() {} }); await respira();
  console.log(cerca(pezzo, (e) => e === t) && t.value === "Rifare il bagno entro marzo" ? "si" : "no");
  rete = true; f.ev.submit({ preventDefault() {} }); await respira();
  console.log(!cerca(pezzo, (e) => e === t) && JSON.stringify(chieste.at(-1)).includes("entro marzo") ? "si" : "no");
})().catch((e) => { console.log("rotto", e.stack); });
"""
def pagina_progetto():
    node = os.environ.get("JACK_NODE") or shutil.which("node")
    if not node:
        print("(senza node: la pagina dei progetti non si prova qui)")
        return
    with tempfile.TemporaryDirectory() as dove:
        file = pathlib.Path(dove) / "prova.js"
        file.write_text(FINTA, encoding="utf-8")
        r = subprocess.run([node, str(file), str(RADICE / "static" / "progetti.js")], capture_output=True, text=True, encoding="utf-8", timeout=50,
                           env={**os.environ, "ELECTRON_RUN_AS_NODE": "1"})
    detti = r.stdout.split("\n")
    for i, che in enumerate(("rete caduta durante il controllo: la pagina richiede da sola", "e quando torna riprende a seguirlo",
                             "«di cosa si tratta» non salvato: quello che ha scritto resta li'", "salvato: il modulo si chiude")):
        ver(len(detti) > i and detti[i] == "si", che, r.stdout[:600], r.stderr[:600])


def ogni_anno():
    q = pr._col_giorno(datetime(2028, 2, 29, 9, 0, tzinfo=pr.FUSO).astimezone(timezone.utc), pr.FUSO).isoformat()
    vero, date_ = pr.datetime, []
    for anno in (2028, 2029, 2030, 2031):
        class Finto(datetime):
            @classmethod
            def now(cls, tz=None, _a=anno):
                return datetime(_a, 3, 1, tzinfo=tz)
        pr.datetime = Finto
        try:
            q = pr._prossima(q, "anno", pr.FUSO)
        finally:
            pr.datetime = vero
        date_.append(q[:10])
    ver(date_ == ["2029-02-28", "2030-02-28", "2031-02-28", "2032-02-29"], "un compleanno torna ogni anno, anche il 29 febbraio", date_)
    try:
        pr.crea("anno", "x", (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(), ripeti="quando capita")
        ver(False, "una ripetizione che non esiste si dice")
    except ValueError:
        ver(True, "una ripetizione che non esiste si dice")


def memoria_piena():
    from app import progetti_vivi as vivi
    vivi.ricorda("pieno", ["detto in chat"], "chat")
    vivi.ricorda("pieno", [f"cosa numero {i}" for i in range(vivi.RICORDI)], "tu")
    prima = [m["testo"] for m in vivi.leggi("pieno")["_memoria"]]
    try:
        vivi.ricorda("pieno", ["una di troppo"], "tu")
        detto = False
    except vivi.MemoriaPiena:
        detto = True
    ver(detto and "detto in chat" not in prima and [m["testo"] for m in vivi.leggi("pieno")["_memoria"]] == prima, "memoria di un progetto piena: si dice, e non sparisce niente")


for nome_prova, f in (("ogni anno", ogni_anno), ("memoria piena", memoria_piena), ("ogni mese", ogni_mese), ("notifiche", notifiche_pulite), ("senza scadenza", senza_scadenza), ("google insieme", google_insieme),
                      ("permesso", permesso_mancante), ("mail incerta", mail_incerta), ("ora sua", ora_sua), ("fogli", fogli_lunghi), ("punti", punti_tutti),
                      ("tabella pdf", tabella_pdf), ("invisibili", invisibili), ("pagina progetto", pagina_progetto)):
    prova(nome_prova, f)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
