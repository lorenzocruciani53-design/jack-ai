"""Copia di sicurezza di tutto il database (app/backup.py, 20/12/2026), con database e archivio finti: niente servizi
veri. Prima non c'era nessuna copia: un errore sul database e chat e abbonamenti di tutti erano persi.
- parte solo con il database vero e l'archivio dei file accesi (usa le chiavi che ci sono gia'), e si puo' spegnere;
- una a notte, la prima subito, una notte saltata si recupera, due server non la fanno insieme;
- tutte le tabelle, tutte le righe (anche se il database ne da' meno di quelle chieste, e mentre altri scrivono),
  rilette uguali dalla copia; di foto e allegati solo l'elenco, mai il contenuto;
- tiene le ultime 7 copie finite e butta le altre, senza toccare nient'altro nell'archivio;
- se il database non risponde la copia non passa per buona e si riprova; una tabella mai creata non ferma le altre;
- se non riesce da piu' di due giorni parte un'email all'assistenza (una copia ferma in silenzio e' come non averla)."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", SUPPORTO_EMAIL="",
                  R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="", R2_ACCOUNT_ID="", R2_ENDPOINT="", COPIA_DATABASE="")
import asyncio, copy, gzip, json, re, time, urllib.parse, warnings
from datetime import datetime, timedelta, timezone
warnings.filterwarnings("ignore")
import httpx
import supabase
from app import archivio, backup, config, email_sender, preferenze

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


# ---------------------------------------------------------------- il database finto
CHIAVI = {t: chiave for t, chiave, _colonne, _pagina in backup.TABELLE_COPIA}
MAX_RIGHE = 300          # come un database che da' meno righe di quelle chieste (qui 300 invece di 1000)


class ErroreFinto(Exception):
    def __init__(self, messaggio, code=""):
        super().__init__(messaggio)
        self.code = code


class _Query:
    def __init__(s, db, tabella):
        s.db, s.tabella, s.op, s.colonne, s.filtri, s.n, s.ordine, s.riga = db, tabella, "select", "*", [], None, None, None
    def select(s, colonne="*", **_k): s.colonne = colonne; return s
    def eq(s, col, v): s.filtri.append(("eq", col, v)); return s
    def gt(s, col, v): s.filtri.append(("gt", col, v)); return s
    def order(s, col, desc=False): s.ordine = col; return s
    def limit(s, n): s.n = n; return s
    def upsert(s, riga): s.op, s.riga = "upsert", riga; return s
    def delete(s): s.op = "delete"; return s
    def execute(s): return s.db.esegui(s)


class DatabaseFinto:
    def __init__(self):
        self.tabelle: dict[str, list[dict]] = {t: [] for t in CHIAVI}
        self.richieste: list[tuple] = []
        self.guasti: dict[str, int] = {}      # tabella -> quante delle prossime letture danno errore
        self.mancanti: set = set()            # tabelle che su questo database non esistono
        self.durante = None                   # funzione(tabella, numero della richiesta): altri che scrivono intanto

    def table(self, nome):
        return _Query(self, nome)

    def esegui(self, q):
        righe = self.tabelle.setdefault(q.tabella, [])
        if q.op == "upsert":
            righe[:] = [r for r in righe if r["username"] != q.riga["username"]] + [copy.deepcopy(q.riga)]
            return type("R", (), {"data": []})()
        if q.op == "delete":
            righe[:] = [r for r in righe if not all(r.get(c) == v for _, c, v in q.filtri)]
            return type("R", (), {"data": []})()
        if q.ordine:  # una lettura della copia (le preferenze leggono una riga sola, senza ordine)
            self.richieste.append((q.tabella, q.colonne, q.n))
            if q.tabella in self.mancanti:
                raise ErroreFinto(f"Could not find the table 'public.{q.tabella}' in the schema cache", code="PGRST205")
            if self.guasti.get(q.tabella, 0) > 0:
                self.guasti[q.tabella] -= 1
                raise ErroreFinto("il database non risponde")
            if self.durante:
                self.durante(q.tabella, sum(1 for r in self.richieste if r[0] == q.tabella))
        trovate = []
        for r in righe:
            if all((r.get(c) == v) if come == "eq" else (r[c] > v) for come, c, v in q.filtri):
                trovate.append(r)
        if q.ordine:
            trovate.sort(key=lambda r: r[q.ordine])
        trovate = trovate[:min(q.n or MAX_RIGHE, MAX_RIGHE)]
        if q.colonne != "*":
            nomi = [c.strip() for c in q.colonne.split(",")]
            trovate = [{c: r.get(c) for c in nomi} for r in trovate]
        return type("R", (), {"data": copy.deepcopy(trovate)})()


PESANTE = "QUESTO-E-IL-CONTENUTO-DI-UNA-FOTO" * 50
db = DatabaseFinto()
t = db.tabelle
t["users"] = [{"username": n, "email": f"{n}@prova.it", "password_hash": "x" * 60, "piano": "gratis"}
              for n in ("anna", "bea.rossi", "carlo_2", "dino-b", "Zoe", "è.accento")]
t["preferenze_utente"] = [{"username": n, "dati": {"tono": "formale", "_crediti": i, "_abbonamento": {"piano": "plus"},
                                                    "foto_profilo": "data:image/png;base64," + "A" * 3000}}
                          for i, n in enumerate(["anna", "bea.rossi", "_archivio_legale", "_nomi_eliminati"] + [f"u{k:03d}" for k in range(130)])]
t["projects"] = [{"id": f"00000000-0000-4000-8000-{i:012d}", "username": "anna", "name": f"Progetto {i}"} for i in range(7)]
t["conversations"] = [{"id": f"10000000-0000-4000-8000-{i:012d}", "username": "anna" if i % 2 else "bea.rossi",
                       "title": f"Chat {i} «con accenti: è, ò» e 😀", "locked": i % 50 == 0} for i in range(1250)]
t["messages"] = [{"id": i + 1, "conversation_id": f"10000000-0000-4000-8000-{i % 1250:012d}", "role": "user",
                  "content": f"messaggio {i}\ncon due righe\r\ne una \u2028 riga strana", "extra": {"n": i}} for i in range(950)]
t["memorie_utente"] = [{"id": f"20000000-0000-4000-8000-{i:012d}", "username": "anna", "testo": f"ricordo {i}"} for i in range(12)]
t["promemoria"] = [{"id": f"30000000-0000-4000-8000-{i:012d}", "username": "anna", "testo": "dentista"} for i in range(3)]
t["condivisioni"] = [{"token": f"tok_{i:03d}-Ab", "username": "anna", "conv_id": f"10000000-0000-4000-8000-{i:012d}"} for i in range(4)]
t["push_sottoscrizioni"] = [{"id": f"40000000-0000-4000-8000-{i:012d}", "username": "anna", "endpoint": f"https://push/{i}"} for i in range(2)]
t["segnalazioni"] = []   # una tabella vuota
t["file_codice"] = [{"id": f"50000000-0000-4000-8000-{i:012d}", "project_id": "p", "percorso": f"src/f{i}.py", "contenuto": "print(1)\n" * 40}
                    for i in range(120)]
t["media"] = [{"id": f"{i:032x}", "username": "anna", "content_type": "image/png", "dati_base64": PESANTE, "created_at": "2026-12-01"}
              for i in range(5)]
supabase.create_client = lambda _url, _chiave: db     # mai il database vero


# ---------------------------------------------------------------- l'archivio finto (al posto di Cloudflare R2)
class FintoR2:
    def __init__(self):
        self.file: dict[str, bytes] = {}
        self.bucket = False   # il contenitore dei file: all'inizio non c'e'

    def __call__(self, req: httpx.Request) -> httpx.Response:
        parti = req.url.path.lstrip("/").split("/", 1)
        chiave = urllib.parse.unquote(parti[1]) if len(parti) > 1 else ""
        q = dict(urllib.parse.parse_qsl(req.url.query.decode(), keep_blank_values=True))
        if not req.headers.get("authorization", "").startswith("AWS4-HMAC-SHA256 "):
            return httpx.Response(403)
        if not chiave:
            if req.method == "HEAD":
                return httpx.Response(200 if self.bucket else 404)
            if req.method == "PUT":
                self.bucket = self.bucket or not q   # senza domanda: crea il contenitore; con: le sue impostazioni
                return httpx.Response(200)
            if req.method == "GET" and q.get("list-type") == "2":
                voci = "".join(f"<Contents><Key>{k}</Key><Size>{len(v)}</Size></Contents>"
                               for k, v in sorted(self.file.items()) if k.startswith(q.get("prefix", "")))
                return httpx.Response(200, content=f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">{voci}<IsTruncated>false</IsTruncated></ListBucketResult>'.encode())
            if req.method == "POST" and "delete" in q:
                for k in re.findall(r"<Key>(.*?)</Key>", req.content.decode()):
                    self.file.pop(k, None)
                return httpx.Response(200, content=b"<DeleteResult/>")
            return httpx.Response(400)
        if req.method == "PUT":
            if not self.bucket:
                return httpx.Response(404)   # come l'archivio vero: senza contenitore non si carica niente
            self.file[chiave] = req.content
            return httpx.Response(200)
        if chiave not in self.file:
            return httpx.Response(404)
        return httpx.Response(200, content=self.file[chiave])


r2 = FintoR2()
archivio._trasporto = httpx.MockTransport(r2)
archivio._pronto["fatto"] = False


def accendi(database=True, archivio_acceso=True):
    config.SUPABASE_URL, config.SUPABASE_KEY = ("https://finto.invalid", "finta") if database else ("", "")
    config.R2_ACCESS_KEY_ID, config.R2_SECRET_ACCESS_KEY = ("id-prova", "segreto-prova") if archivio_acceso else ("", "")
    config.R2_ACCOUNT_ID, config.R2_ENDPOINT = "", ("https://127.0.0.1:9" if archivio_acceso else "")


class _TempoSvelto:
    def __getattr__(self, nome): return getattr(time, nome)
    def sleep(self, _secondi): pass


backup.time = _TempoSvelto()   # niente attese tra una pagina e l'altra, ne' tra un tentativo e l'altro


def stato():
    return preferenze.interni(backup._STATO_COPIA)


def metti_stato(**valori):
    def scrivi(d):
        for k in [k for k in d if k.startswith("_")]:
            del d[k]
        d.update({"_" + k: v for k, v in valori.items()})
    preferenze.aggiorna_interni(backup._STATO_COPIA, scrivi)


def cartelle(nome_file="FATTO.json"):
    return sorted(k[:-len(nome_file)] for k in r2.file if k.endswith("/" + nome_file))


def uguali(cartella, tabella, attese):
    lette = list(backup.leggi_copia(cartella, tabella))
    chiave = CHIAVI[tabella]
    return sorted(lette, key=lambda r: r[chiave]) == sorted(attese, key=lambda r: r[chiave]) and len(lette) == len(attese)


# ---------------------------------------------------------------- 1. quando si puo' fare
accendi(database=True, archivio_acceso=False)
ver(not backup.copia_database_attiva(), "senza l'archivio dei file acceso la copia non parte (non chiede chiavi nuove)")
accendi(database=False, archivio_acceso=True)
ver(not backup.copia_database_attiva(), "senza il database vero non c'e' niente da copiare")
accendi()
preferenze._backend = None
ver(backup.copia_database_attiva(), "con database e archivio accesi la copia e' attiva")
os.environ["COPIA_DATABASE"] = "0"
ver(not backup.copia_database_attiva(), "COPIA_DATABASE=0 la spegne")
os.environ["COPIA_DATABASE"] = ""

NOTTE = datetime(2026, 12, 21, 2, 30, tzinfo=timezone.utc).timestamp()    # le 3 e mezza in Italia
GIORNO = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc).timestamp()
ORA = 3600
ver(backup._tocca_copia_database(GIORNO), "la prima copia parte subito, a qualsiasi ora")
metti_stato(finita=GIORNO - 1 * ORA, peso=1000)
ver(not backup._tocca_copia_database(GIORNO), "fatta un'ora fa: non si rifa'")
metti_stato(finita=NOTTE - 23 * ORA, peso=1000)
ver(backup._tocca_copia_database(NOTTE), "fatta ieri notte: stanotte si rifa'")
metti_stato(finita=GIORNO - 23 * ORA, peso=1000)
ver(not backup._tocca_copia_database(GIORNO), "di giorno si aspetta la notte")
metti_stato(finita=GIORNO - 40 * ORA, peso=1000)
ver(backup._tocca_copia_database(GIORNO), "una notte saltata (server fermo) si recupera appena si puo'")
metti_stato(finita=NOTTE - 23 * ORA, peso=1000, iniziata=NOTTE - 1 * ORA)
ver(not backup._tocca_copia_database(NOTTE), "se un altro server l'ha iniziata da poco non se ne fa una seconda")
metti_stato(finita=NOTTE - 23 * ORA, peso=1000, iniziata=NOTTE - 3 * ORA)
ver(backup._tocca_copia_database(NOTTE), "una copia non riuscita si riprova dopo due ore")
# Ogni tentativo rilegge il database: se non riesce da ore non si riprova giorno e notte (finirebbe il traffico del mese).
metti_stato(finita=NOTTE - 60 * ORA, peso=1000, iniziata=NOTTE - 3 * ORA, fallita_dal=NOTTE - 9 * ORA)
ver(not backup._tocca_copia_database(NOTTE), "se non riesce da piu' di sei ore non si riprova ogni due ore")
metti_stato(finita=NOTTE - 60 * ORA, peso=1000, iniziata=NOTTE - 13 * ORA, fallita_dal=NOTTE - 19 * ORA)
ver(backup._tocca_copia_database(NOTTE), "ma due volte al giorno si'")
metti_stato(finita=NOTTE - 30 * ORA, peso=backup.COPIA_LEGGERA + 1)
ver(not backup._tocca_copia_database(NOTTE), "database grande: una copia ogni tre notti, non ogni notte")
metti_stato(finita=NOTTE - 71 * ORA, peso=backup.COPIA_LEGGERA + 1)
ver(backup._tocca_copia_database(NOTTE), "e alla terza notte si fa")
metti_stato()

# ---------------------------------------------------------------- 2. la copia, dal giro di ogni ora del server
prima_del_giro = copy.deepcopy(db.tabelle)
scritture = {"fatte": False}


def altri_scrivono(tabella, numero):
    """Mentre si copiano i messaggi qualcuno ne cancella uno gia' letto e ne scrive uno nuovo."""
    if tabella == "messages" and numero == 3 and not scritture["fatte"]:
        scritture["fatte"] = True
        t["messages"][:] = [r for r in t["messages"] if r["id"] != 5]
        t["messages"].append({"id": 5000, "conversation_id": "10000000-0000-4000-8000-000000000001", "role": "user",
                              "content": "scritto durante la copia", "extra": None})


db.durante = altri_scrivono
vero_pezzo = backup._PEZZO
backup._PEZZO = 40_000       # pezzi piccoli: le tabelle grandi finiscono in piu' file
asyncio.run(backup.giro())   # il giro di ogni ora: la prima copia parte da qui
backup._PEZZO = vero_pezzo
db.durante = None
fatte = cartelle()
ver(len(fatte) == 1 and fatte[0].startswith("copie-database/20"), "il giro di ogni ora fa la copia, in una cartella con data e ora", fatte)
CARTELLA = fatte[0] if fatte else ""
ver(r2.bucket, "il contenitore dei file non c'era ancora: la copia lo crea da se'")
resoconto = json.loads(r2.file.get(CARTELLA + "FATTO.json", b"{}"))
ver(resoconto.get("completa") is True and set(resoconto.get("tabelle", {})) == set(CHIAVI),
    "FATTO.json dice che e' completa e ha tutte e 12 le tabelle", resoconto.get("tabelle", {}).keys())
for tabella in ("users", "preferenze_utente", "projects", "conversations", "memorie_utente", "promemoria", "condivisioni",
                "push_sottoscrizioni", "segnalazioni", "file_codice"):
    attese = prima_del_giro[tabella] if tabella != "preferenze_utente" else None
    if attese is None:  # la riga dello stato della copia cambia durante il giro: si guardano le altre
        lette = {r["username"]: r for r in backup.leggi_copia(CARTELLA, tabella)}
        attese = [r for r in prima_del_giro[tabella] if r["username"] != backup._STATO_COPIA]
        giuste = all(lette.get(r["username"]) == r for r in attese)
        ver(giuste and len(attese) == 134 and backup._STATO_COPIA in lette,
            f"{tabella}: tutte le righe, uguali (piano, crediti, foto del profilo)", len(lette))
    else:
        ver(uguali(CARTELLA, tabella, attese) and resoconto["tabelle"][tabella]["righe"] == len(attese),
            f"{tabella}: {len(attese)} righe, rilette uguali dalla copia", resoconto["tabelle"].get(tabella))
ver(resoconto["tabelle"]["conversations"]["righe"] == 1250 and sum(1 for r in db.richieste if r[0] == "conversations") >= 5,
    "1250 chat anche se il database ne da' 300 per volta (non ci si ferma alla prima pagina corta)")
messaggi = list(backup.leggi_copia(CARTELLA, "messages"))
numeri = [m["id"] for m in messaggi]
sempre_stati = {r["id"] for r in prima_del_giro["messages"]} - {5}
ver(sempre_stati <= set(numeri) and len(numeri) == len(set(numeri)),
    "messaggi: mentre altri scrivono e cancellano, nessuna riga saltata e nessuna doppia", len(numeri))
ver(any(m["content"].endswith("riga strana") and "\n" in m["content"] and "\u2028" in m["content"] for m in messaggi),
    "gli a capo e i caratteri strani dentro i messaggi tornano uguali")
ver(resoconto["tabelle"]["messages"]["file"] > 1 and resoconto["tabelle"]["segnalazioni"] == {"righe": 0, "file": 0, "peso": 0, "tutta": True},
    "le tabelle grandi vanno in piu' file, quelle vuote in nessuno", resoconto["tabelle"]["messages"])
media = list(backup.leggi_copia(CARTELLA, "media"))
ver(len(media) == 5 and all(set(m) == {"id", "username", "content_type", "created_at"} for m in media),
    "di foto e allegati c'e' solo l'elenco")
ver(not any("dati_base64" in str(r[1]) for r in db.richieste) and
    not any(PESANTE[:40].encode() in gzip.decompress(v) for k, v in r2.file.items() if k.endswith(".gz")),
    "il contenuto dei file non viene mai letto ne' copiato (peserebbe troppo)")
ver(all(k.startswith("copie-database/") for k in r2.file), "tutto sta sotto copie-database/, lontano dai file degli utenti")
s = stato()
ver(s.get("_cartella") == CARTELLA and s.get("_righe") == resoconto["righe"] and time.time() - s.get("_finita", 0) < 60,
    "resta scritto quando e' stata fatta l'ultima copia", s)
ver(backup.copie_database() == [CARTELLA], "l'elenco delle copie finite")
quanti = len(r2.file)
asyncio.run(backup.giro())
ver(len(r2.file) == quanti and cartelle() == [CARTELLA], "il giro dell'ora dopo non ne fa un'altra")

# ---------------------------------------------------------------- 3. le copie vecchie
def finta_copia(giorni_fa, finita=True, ore_fa=0):
    quando = datetime.now(timezone.utc) - timedelta(days=giorni_fa, hours=ore_fa)
    nome = f"copie-database/{quando.strftime('%Y-%m-%dT%H-%M-%SZ')}-abcdef/"
    r2.file[nome + "users-0001.jsonl.gz"] = gzip.compress(b"{}\n")
    if finita:
        r2.file[nome + "FATTO.json"] = b"{}"
    return nome


vecchie = [finta_copia(g) for g in range(1, 10)]                      # nove copie finite, da ieri a nove giorni fa
a_meta_vecchia = finta_copia(5, finita=False, ore_fa=3)                # rimasta a meta' cinque giorni fa
a_meta_adesso = finta_copia(0, finita=False, ore_fa=1)                 # forse un altro server la sta facendo ora
r2.file["copie-database/appunti/leggimi.txt"] = b"non e' una copia"    # qualcosa messo li' a mano
r2.file["u/0123456789abcdef/foto.jpg"] = b"la foto di un utente"
tolti = backup._butta_copie_vecchie()
rimaste = cartelle()
ver(rimaste == sorted(vecchie[:6] + [CARTELLA]), "restano le 7 copie finite piu' recenti", rimaste)
ver(not any(k.startswith(v) for v in vecchie[6:] for k in r2.file) and not any(k.startswith(a_meta_vecchia) for k in r2.file),
    "le piu' vecchie e quella rimasta a meta' da giorni vanno via, con tutti i loro file", tolti)
ver(any(k.startswith(a_meta_adesso) for k in r2.file), "una copia a meta' di poco fa non si tocca (forse e' in corso)")
ver("copie-database/appunti/leggimi.txt" in r2.file and "u/0123456789abcdef/foto.jpg" in r2.file,
    "non si tocca nient'altro: ne' altre cose in quella cartella, ne' i file degli utenti")
ver(uguali(CARTELLA, "users", prima_del_giro["users"]), "e la copia di oggi e' ancora tutta li'")

# ---------------------------------------------------------------- 4. quando qualcosa va storto
metti_stato(finita=time.time() - 40 * ORA, peso=1000)
db.guasti["conversations"] = 1
resoconto = backup.copia_database_se_tocca()
ver(resoconto and resoconto["completa"] and resoconto["cartella"] in cartelle() and db.guasti["conversations"] == 0,
    "un errore passeggero del database: si riprova e la copia si fa", resoconto)
ver(len(cartelle()) == 7 and vecchie[5] not in cartelle(), "e la piu' vecchia delle sette lascia il posto a quella nuova", cartelle())
metti_stato(finita=time.time() - 40 * ORA, peso=1000)
db.guasti["messages"] = 99
finite_prima = cartelle()
try:
    backup.copia_database_se_tocca()
    errore = ""
except Exception as exc:  # noqa: BLE001
    errore = repr(exc)
ver("non risponde" in errore and cartelle() == finite_prima, "il database non risponde: la copia NON passa per fatta", errore)
s = stato()
ver("non risponde" in s.get("_errore", "") and time.time() - s["_finita"] > 39 * ORA, "resta scritto l'errore, e l'ultima buona e' quella di prima", s)
ver(not backup._tocca_copia_database(), "si riprova tra due ore, non subito")
metti_stato(finita=time.time() - 40 * ORA, peso=1000)
try:
    asyncio.run(backup.giro())
    errore = ""
except Exception as exc:  # noqa: BLE001
    errore = repr(exc)
ver(not errore, "e il giro di ogni ora non si rompe per questo", errore)
db.guasti.clear()
metti_stato(finita=time.time() - 40 * ORA, peso=1000)
db.mancanti = {"file_codice", "segnalazioni"}
resoconto = backup.copia_database_se_tocca()
db.mancanti = set()
ver(resoconto and resoconto["completa"] and resoconto["tabelle"]["file_codice"].get("manca") is True
    and resoconto["tabelle"]["messages"]["righe"] == len(t["messages"]) and resoconto["cartella"] in cartelle(),
    "una tabella mai creata su questo database non ferma la copia delle altre", resoconto and resoconto["tabelle"])
ver("_errore" not in stato(), "dopo una copia riuscita l'errore di prima non c'e' piu'")
metti_stato(finita=time.time() - 40 * ORA, peso=1000)
vero_massimo = backup.MAX_COPIA
backup.MAX_COPIA = 200_000
finite_prima = cartelle()
resoconto = backup.copia_database_se_tocca()
backup.MAX_COPIA = vero_massimo
ver(resoconto and resoconto["completa"] is False and cartelle() == finite_prima and len(cartelle("INCOMPLETA.json")) == 1,
    "database troppo grande per questo modo: la copia si ferma, e' segnata INCOMPLETA e non conta tra quelle buone")

# ---------------------------------------------------------------- 5. la copia non riesce da giorni: avviso
inviate = []


async def finta_email(destinatario, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    inviate.append({"a": destinatario, "oggetto": oggetto, "righe": righe})


def si_puo_riprovare(giorni_di_errori=None):
    def scrivi(d):
        d["_iniziata"] = 0   # come se l'ultimo tentativo fosse di piu' di due ore fa
        if giorni_di_errori:
            d["_fallita_dal"] = int(time.time()) - giorni_di_errori * 86400
    preferenze.aggiorna_interni(backup._STATO_COPIA, scrivi)


vero_avviso, vero_servizio = email_sender.invia_avviso, email_sender.servizio_configurato
email_sender.invia_avviso = finta_email
email_sender.servizio_configurato = lambda: "brevo"
config.SUPPORTO_EMAIL = "aiuto@prova.it"
metti_stato(finita=time.time() - 40 * ORA, peso=1000)
db.guasti["messages"] = 999
asyncio.run(backup.giro())
ver(not inviate and stato().get("_fallita_dal"), "la copia non riesce: resta scritto da quando, ancora nessun avviso", stato())
si_puo_riprovare(giorni_di_errori=3)
asyncio.run(backup.giro())
ver(len(inviate) == 1 and inviate[0]["a"] == "aiuto@prova.it" and "non risponde" in (inviate[0]["righe"] or [""])[0],
    "non riesce da tre giorni: l'assistenza riceve un'email con l'errore", inviate)
si_puo_riprovare()
asyncio.run(backup.giro())
ver(len(inviate) == 1, "un avviso solo, non uno a ogni tentativo")
db.guasti.clear()
si_puo_riprovare()
asyncio.run(backup.giro())
s = stato()
ver(not any(k in s for k in ("_errore", "_fallita_dal", "_avvisato")) and time.time() - s.get("_finita", 0) < 60,
    "quando la copia torna a riuscire si riparte puliti", s)
email_sender.invia_avviso, email_sender.servizio_configurato = vero_avviso, vero_servizio
config.SUPPORTO_EMAIL = ""

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
