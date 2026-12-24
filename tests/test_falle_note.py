"""Le librerie di Jack con un difetto di sicurezza conosciuto (app/falle_note.py): si guarda una volta al giorno e lo dice la
sentinella. Il registro pubblico qui e' finto: niente rete, niente avvisi veri."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="", RENDER="",
                             SEGNALAZIONI_EMAIL="", SENTINELLA="1", ANTHROPIC_API_KEY="", JACK_TRASLOCO="", JACK_AMBIENTE="")
import json, pathlib, re, sys, time
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
import httpx
from app import falle_note as F, sentinella as S, tentativi

ok = True


def ver(cond, nome, extra=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


# ------------------------------------------------------------------ cosa si chiede
elenco = F.librerie()
nomi = {(r, n) for r, n, _ in elenco}
ver(len(elenco) > 100 and {("PyPI", "fastapi"), ("PyPI", "starlette"), ("PyPI", "pyinstaller"), ("npm", "@capacitor/android")} <= nomi,
    "si guardano il server, le app per PC e l'app Android, anche le librerie che si portano dietro le altre", len(elenco))
ver(("npm", "tar") not in nomi and ("npm", "@capacitor/cli") not in nomi, "...non gli attrezzi che costruiscono l'app Android")
ver({v for _, n, v in elenco if n == "cryptography"} == {"51.0.1", "48.0.1"}, "due versioni della stessa libreria: si guardano tutt'e due")


# ------------------------------------------------------------------ un registro finto
class Registro:
    def __init__(self):
        self.falle, self.schede, self.giu, self.chiesto = {}, {}, None, []

    def __call__(self, richiesta: httpx.Request) -> httpx.Response:
        self.chiesto.append(str(richiesta.url))
        if self.giu == "rete":
            raise httpx.ConnectError("niente rete")
        if self.giu:
            return httpx.Response(self.giu, text="guasto")
        if richiesta.url.path.endswith("/querybatch"):
            self.corpo = json.loads(richiesta.content)
            return httpx.Response(200, json={"results": [
                {"vulns": [{"id": s} for s in self.falle[q["package"]["name"]]]} if q["package"]["name"] in self.falle else {}
                for q in self.corpo["queries"]]})
        return httpx.Response(200, json=self.schede[richiesta.url.path.rsplit("/", 1)[1]])


registro = Registro()
ClientVero = httpx.Client
F.httpx.Client = lambda **k: ClientVero(transport=httpx.MockTransport(registro), **k)


def falla(libreria, sigla, *altre, peso=None, **resto):
    registro.falle.setdefault(libreria, []).append(sigla)
    registro.schede[sigla] = {"id": sigla, "aliases": list(altre), **({"database_specific": {"severity": peso}} if peso else {}), **resto}


def pulito():
    registro.falle.clear(); registro.schede.clear(); registro.giu = None; registro.chiesto.clear()
    F.azzera(); S.azzera()


# ------------------------------------------------------------------ cosa se ne capisce
pulito()
ver(F.cerca() == [] and len(registro.chiesto) == 1, "nessuna falla: una domanda sola")
testo = json.dumps(registro.corpo)
ver(set(registro.corpo) == {"queries"} and all(set(q) == {"package", "version"} and set(q["package"]) == {"name", "ecosystem"} for q in registro.corpo["queries"]),
    "si mandano solo nomi e versioni delle librerie", testo[:200])
falla("pypdf", "GHSA-aaaa", "CVE-2027-1", "PYSEC-2027-9", peso="MODERATE")
falla("pypdf", "PYSEC-2027-9", "CVE-2027-1", "GHSA-aaaa")
versione = next(v for _, n, v in elenco if n == "pypdf")
ver(F.cerca() == [f"pypdf {versione} CVE-2027-1"], "la stessa falla con tre sigle si conta una volta", F.cerca())
falla("fastapi", "GHSA-bbbb", "CVE-2027-2", peso="LOW")
falla("httpx", "GHSA-cccc", withdrawn="2027-01-01T00:00:00Z", peso="CRITICAL")
ver(F.cerca() == [f"pypdf {versione} CVE-2027-1"], "le falle da poco e quelle ritirate non fanno rumore", F.cerca())
falla("starlette", "PYSEC-2027-5")
ver(len(F.cerca()) == 2 and any("starlette" in f and f.endswith("PYSEC-2027-5") for f in F.cerca()), "senza sapere quanto e' grave si dice", F.cerca())

# quelle guardate una per una, e il motivo che resta vero
pulito()
falla("cryptography", "GHSA-g6cj-pr64-35w5", "CVE-2026-69247", peso="HIGH")
ver([f for f in F.cerca()] == ["cryptography 51.0.1 CVE-2026-69247"], "una falla che non ci tocca vale solo per quella versione", F.cerca())
ver(all(len(k.split()) == 3 and len(v) > 20 for k, v in F.NON_CI_TOCCA.items()) and
    {k.rsplit(" ", 1)[0] for k in F.NON_CI_TOCCA} <= {f"{n} {v}" for _, n, v in elenco}, "le eccezioni hanno un perche', e parlano di versioni usate davvero")
usa = [p.name for c in ("app", "desktop", "mobile", "scripts") for p in (RADICE / c).rglob("*.py")
       if p.name != "falle_note.py" and "node_modules" not in p.parts and "ImageMath" in p.read_text(encoding="utf-8", errors="ignore")]
ver(not usa, "Jack non usa ImageMath, come dice l'eccezione", usa)
pc = {p.name: p.read_text(encoding="utf-8") for p in (RADICE / "desktop").glob("*.py")}
ver(any("Ed25519PublicKey" in t for t in pc.values()) and not any(re.search(r"x509|pkcs7|load_der_|Fernet", t) for t in pc.values()),
    "sui PC cryptography serve solo a riconoscere la firma, come dice l'eccezione")

# ------------------------------------------------------------------ quando si guarda
pulito()
T = time.time()
ver(F.a_posto().startswith("Non ancora"), "prima di aver guardato non si dice «tutto a posto»", F.a_posto())
F._stato["prossima"] = T + 600
ver(not F.guarda(T) and not registro.chiesto, "appena acceso il server ha altro da fare")
ver(F.guarda(T + 601) and F.problema() == "" and "nessuna ha difetti" in F.a_posto(), "dopo dieci minuti guarda", F.a_posto())
n = len(registro.chiesto)
ver(not F.guarda(T + 3600) and len(registro.chiesto) == n and F.guarda(T + 601 + 86401), "e poi una volta al giorno")
pulito()
for come in ("rete", 500, 429):
    registro.giu = come; F.azzera(); F._stato["prossima"] = T
    try:
        F.guarda(T); male = True
    except httpx.HTTPError:
        male = False
    ver(not male and F.a_posto().startswith("Non ancora") and not F.guarda(T + 60), f"il registro non risponde ({come}): non si dice che va tutto bene, e si riprova con calma")
registro.giu = None
ver(F.guarda(T + 3601), "dopo un'ora riprova, e stavolta va")

# ------------------------------------------------------------------ la sentinella
pulito()
scheda = lambda: next(c for c in S.riepilogo()["controlli"] if c["tipo"] == "librerie")  # noqa: E731
ver(scheda()["livello"] == "verde" and scheda()["testo"].startswith("Non ancora"), "in Gestione c'e' la riga delle librerie", scheda())
falla("pypdf", "GHSA-aaaa", "CVE-2027-1", peso="HIGH")
S._controlla_librerie()
a = [x for x in S.valuta() if x["tipo"] == "librerie"]
ver(len(a) == 1 and a[0]["push"] and f"pypdf {versione} (CVE-2027-1)" in a[0]["testo"] and "Una libreria usata da Jack" in a[0]["testo"], "una falla: un avviso, anche sul telefono", a)
ver(scheda()["livello"] == "rosso", "in Gestione diventa rossa")
F._stato["prossima"] = 0
S._controlla_librerie()
ver(not [x for x in S.valuta(time.time() + 86400) if x["tipo"] == "librerie"], "il giorno dopo non lo ripete")
# il server si riavvia: la memoria riparte, il registro delle cose gia' dette no (sta nel database)
salvato = json.loads(json.dumps(tentativi._foto()))["falle"]
S.azzera(); F._stato.update(prossima=0.0, vista=0.0, problema="")
S._controlla_librerie()
ver(salvato and scheda()["livello"] == "rosso" and not [x for x in S.valuta() if x["tipo"] == "librerie"], "dopo un riavvio la riga resta rossa ma l'avviso non riparte", salvato)
falla("starlette", "GHSA-dddd", "CVE-2027-7", peso="CRITICAL")
F._stato["prossima"] = 0
S._controlla_librerie()
a = [x for x in S.valuta() if x["tipo"] == "librerie"]
ver(len(a) == 1 and a[0]["testo"].startswith("2 librerie usate da Jack") and "CVE-2027-7" in a[0]["testo"], "un'altra falla: si dice subito", a)
registro.falle.clear(); F._stato["prossima"] = 0
S._controlla_librerie()
a = [x for x in S.valuta() if x["tipo"] == "librerie"]
ver(len(a) == 1 and a[0]["a_posto"] and scheda()["livello"] == "verde", "aggiornate le librerie: tornato a posto", a)
for i in range(7):
    falla(f"lib{i}", f"GHSA-{i}")
ver(F._frase([f"lib{i} 1.0 GHSA-{i}" for i in range(7)]).count("GHSA") == 4 and "e altre 3" in F._frase([f"lib{i} 1.0 GHSA-{i}" for i in range(7)]), "tante: se ne dicono quattro")

pulito()
falla("pypdf", "GHSA-aaaa", peso="HIGH")
os.environ["SENTINELLA"] = ""
S._controlla_librerie()
ver(not registro.chiesto and not F._dette, "un Jack acceso su un PC non chiede niente e non segna niente")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
