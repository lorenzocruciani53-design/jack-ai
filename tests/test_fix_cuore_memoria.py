"""Correzioni del 20/12/2026 al cuore dei dati (app/cache_breve.py, app/preferenze.py), provate con thread veri e un
database finto e lento (niente servizi veri):
- una lettura lenta partita PRIMA di una scrittura non resta nella memoria di 5 secondi (prima ci rimetteva il dato
  vecchio e la scrittura dopo cancellava quella di mezzo: 3 crediti scalati tornavano indietro);
- due utenti diversi che scrivono insieme non si aspettano (prima c'era una serratura sola per tutto il server);
- due scritture dello stesso utente nello stesso istante non si perdono;
- nessun blocco: azzera() finisce, una scrittura dentro un'altra dello stesso utente da' un errore chiaro invece di
  restare ferma per sempre, e dopo un errore la serratura torna libera;
- la memoria non cresce: le letture scadute si buttano da sole."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
import copy, threading, time
import supabase
from app import cache_breve, config, preferenze
from app.cache_breve import Cache

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


def insieme(*funzioni, attesa=10):
    """Fa partire le funzioni ognuna nel suo thread e le aspetta. Ritorna (tutte finite?, errori)."""
    errori = []

    def avvolta(f):
        try:
            f()
        except Exception as exc:  # noqa: BLE001
            errori.append(exc)

    fili = [threading.Thread(target=avvolta, args=(f,), daemon=True) for f in funzioni]
    for t in fili:
        t.start()
    for t in fili:
        t.join(attesa)
    return not any(t.is_alive() for t in fili), errori


# ---------------------------------------------------------------- il database finto (la tabella preferenze_utente)
class _Risposta:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, db):
        self.db, self.op, self.filtri, self.riga = db, "select", {}, None

    def select(self, *_a, **_k): return self
    def limit(self, _n): return self
    def upsert(self, riga): self.op, self.riga = "upsert", riga; return self
    def delete(self): self.op = "delete"; return self
    def eq(self, col, v): self.filtri[col] = v; return self
    def execute(self): return self.db.esegui(self)


class DatabaseFinto:
    """Ogni chiamata e' un «viaggio»: prima il database fa il suo lavoro, poi la risposta torna dopo `ritardo` secondi
    (o quando lo dice `al_ritorno`). Restituisce sempre copie, come il database vero."""
    def __init__(self):
        self.righe: dict[str, dict] = {}
        self.conta = {"leggi": 0, "scrivi": 0, "elimina": 0}
        self.ritardo = 0.0
        self.al_ritorno = None   # funzione(op, utente) chiamata prima che la risposta torni
        self.prima = None        # funzione(op, utente) chiamata prima che il database faccia il lavoro
        self.guardia = threading.Lock()

    def table(self, nome):
        assert nome == "preferenze_utente", nome
        return _Query(self)

    def esegui(self, q):
        op = {"select": "leggi", "upsert": "scrivi", "delete": "elimina"}[q.op]
        utente = q.riga["username"] if q.op == "upsert" else q.filtri.get("username")
        if self.prima:
            self.prima(op, utente)
        with self.guardia:
            self.conta[op] += 1
            if op == "leggi":
                if utente is None:  # con_attivo: gli utenti con una funzione accesa
                    (col, _v), = q.filtri.items()
                    chiave = col.split("->>")[1]
                    esito = [{"username": u} for u, d in self.righe.items() if d.get(chiave) is True]
                else:
                    esito = [{"dati": copy.deepcopy(self.righe[utente])}] if utente in self.righe else []
            elif op == "scrivi":
                self.righe[utente] = copy.deepcopy(q.riga["dati"])
                esito = []
            else:
                self.righe.pop(utente, None)
                esito = []
        if self.al_ritorno:
            self.al_ritorno(op, utente)
        if self.ritardo:
            time.sleep(self.ritardo)
        return _Risposta(esito)


db = DatabaseFinto()
supabase.create_client = lambda _url, _chiave: db          # mai il database vero
config.SUPABASE_URL, config.SUPABASE_KEY = "https://finto.invalid", "finta"
preferenze._backend = None
backend = preferenze._ottieni_backend()                     # com'e' fatto davvero sul server: memoria + database
ver(isinstance(backend, Cache), "con il database acceso le preferenze passano dalla memoria di pochi secondi")

# ---------------------------------------------------------------- 1. la lettura lenta non rimette il dato vecchio
db.righe["anna"] = {"tono": "formale", "_crediti": 10}
dentro, via = threading.Event(), threading.Event()
lente = {"valore": None}


def ritorno_lento(op, utente):  # la risposta della prima lettura resta «in viaggio» finche' non lo diciamo noi
    if op == "leggi" and utente == "anna" and not dentro.is_set():
        dentro.set()
        via.wait(10)


db.al_ritorno = ritorno_lento
lettore = threading.Thread(target=lambda: lente.__setitem__("valore", preferenze.interni("anna")), daemon=True)
lettore.start()
ver(dentro.wait(5), "una lettura e' partita (il controllo della sessione, per esempio)")
preferenze.aggiorna_interni("anna", lambda d: d.__setitem__("_crediti", d["_crediti"] - 3))  # 3 crediti scalati
ver(db.righe["anna"]["_crediti"] == 7, "intanto si scalano 3 crediti: nel database sono 7")
via.set()
lettore.join(5)
db.al_ritorno = None
ver(lente["valore"] == {"_crediti": 10}, "la lettura lenta arriva dopo, col dato di prima (10)", lente["valore"])
ver(preferenze.interni("anna")["_crediti"] == 7, "ma non resta in memoria: chi legge adesso vede 7")
preferenze.aggiorna_interni("anna", lambda d: d.__setitem__("_uso", {"oggi": 60}))  # il «battito», entro 5 secondi
ver(db.righe["anna"]["_crediti"] == 7 and db.righe["anna"]["_uso"] == {"oggi": 60},
    "la scrittura dopo NON cancella quella di mezzo: i crediti restano 7 (prima tornavano 10)", db.righe["anna"])

# Lo stesso con una scrittura «di tutti» (i metodi che non dicono di chi e' la riga buttano tutta la memoria).
class Semplice:
    def __init__(self):
        self.valore, self.letture = {"anna": 1}, 0
        self.dentro, self.via = threading.Event(), threading.Event()

    def ottieni(self, u):
        self.letture += 1
        v = self.valore.get(u)
        if not self.dentro.is_set():
            self.dentro.set()
            self.via.wait(10)
        return v

    def cambia_tutto(self, n):
        self.valore = {u: n for u in self.valore}


s = Semplice()
c = Cache(s, {"ottieni"})
t = threading.Thread(target=lambda: c.ottieni("anna"), daemon=True)
t.start()
s.dentro.wait(5)
c.cambia_tutto(2)
s.via.set()
t.join(5)
ver(c.ottieni("anna") == 2, "anche con una scrittura «di tutti» la lettura lenta non lascia il dato vecchio")

# ---------------------------------------------------------------- 2. la memoria si butta solo per chi ha scritto
db.righe["bea"] = {"tono": "amichevole", "_crediti": 5}
preferenze.interni("anna"), preferenze.interni("bea")
prima = db.conta["leggi"]
preferenze.interni("anna"), preferenze.interni("bea"), preferenze.ottieni("bea")
ver(db.conta["leggi"] == prima, "letture ripetute entro pochi secondi: nessun viaggio in piu'")
preferenze.aggiorna_interni("anna", lambda d: d.__setitem__("_x", 1))
prima = db.conta["leggi"]
preferenze.interni("bea")
ver(db.conta["leggi"] == prima, "la scrittura di anna non butta la memoria di bea")
ver(preferenze.interni("anna").get("_x") == 1 and db.conta["leggi"] == prima + 1, "quella di anna si' (si rilegge il dato nuovo)")
copia = preferenze.interni("anna")
copia["_crediti"] = 999
ver(preferenze.interni("anna")["_crediti"] == 7, "chi modifica il risultato non sporca la memoria")
preferenze.imposta("bea", {"backup_settimanale": True})
ver(preferenze.utenti_con("backup_settimanale") == ["bea"], "utenti_con legge dal database senza toccare la memoria")
preferenze.imposta("bea", {"backup_settimanale": False})

# ---------------------------------------------------------------- 3. due utenti diversi non si aspettano
insieme_dentro = threading.Barrier(2, timeout=5)
passati = []


def due_insieme(op, utente):  # le due scritture devono trovarsi nel database NELLO STESSO momento
    if op == "scrivi" and utente in ("anna", "bea"):
        insieme_dentro.wait()
        passati.append(utente)


db.prima = due_insieme
finite, errori = insieme(lambda: preferenze.aggiorna_interni("anna", lambda d: d.__setitem__("_y", 1)),
                         lambda: preferenze.aggiorna_interni("bea", lambda d: d.__setitem__("_y", 1)))
db.prima = None
ver(finite and not errori and sorted(passati) == ["anna", "bea"],
    "due utenti diversi scrivono insieme (con la serratura unica uno aspettava l'altro)", errori)
db.ritardo = 0.25
inizio = time.monotonic()
finite, errori = insieme(*[(lambda u=u: preferenze.aggiorna_interni(u, lambda d: d.__setitem__("_z", 1)))
                           for u in ("u1", "u2", "u3", "u4", "u5", "u6")])
durata = time.monotonic() - inizio
db.ritardo = 0.0
ver(finite and not errori and durata < 1.6, "sei utenti, due viaggi lenti a testa: mezzo secondo in tutto, non tre",
    f"{durata:.2f}s", errori)

# ---------------------------------------------------------------- 4. lo stesso utente: niente scritture perse
db.ritardo = 0.01
fermo = threading.Event()


def curiosi():  # letture continue mentre si scrive: provano a rimettere in memoria un dato vecchio
    while not fermo.is_set():
        preferenze.interni("carla")
        preferenze.ottieni("carla")


db.righe["carla"] = {"_n": 0}
lettori = [threading.Thread(target=curiosi, daemon=True) for _ in range(3)]
for x in lettori:
    x.start()
finite, errori = insieme(*([lambda: preferenze.aggiorna_interni("carla", lambda d: d.__setitem__("_n", d.get("_n", 0) + 1))] * 12
                           + [lambda: preferenze.imposta("carla", {"tono": "formale"})]
                           + [lambda: preferenze.aggiorna_interni("carla", lambda d: d.__setitem__("_altro", "si"))]), attesa=30)
fermo.set()
for x in lettori:
    x.join(5)
db.ritardo = 0.0
ver(finite and not errori and db.righe["carla"] == {"_n": 12, "tono": "formale", "_altro": "si"},
    "14 scritture dello stesso utente nello stesso istante, con letture in mezzo: non se ne perde nessuna",
    db.righe["carla"], errori)
ver(preferenze.interni("carla")["_n"] == 12, "e la memoria ha il dato giusto")

# ---------------------------------------------------------------- 5. nessun blocco
db.righe["dino"] = {"tono": "formale", "stile_risposte": "breve", "_crediti": 4, "_dispositivi": {"a": {"nome": "PC"}}}
finite, errori = insieme(lambda: preferenze.azzera("dino"), attesa=5)
ver(finite and not errori, "azzera() finisce (tiene la serratura e legge i dati interni: non si blocca)", errori)
ver(db.righe["dino"] == {"_crediti": 4, "_dispositivi": {"a": {"nome": "PC"}}},
    "azzera(): preferenze tornate come nuove, piano/crediti/dispositivi restano", db.righe["dino"])
prima_eliminate = db.conta["elimina"]
preferenze.aggiorna_interni("dino", lambda d: d.__setitem__("tono", "formale"))
preferenze.azzera("dino")
ver(db.conta["elimina"] == prima_eliminate and db.righe["dino"].get("_crediti") == 4,
    "azzera() con dati interni: una scrittura sola, la riga non viene mai cancellata (prima per un attimo spariva)")
db.righe["eva"] = {"tono": "formale"}
preferenze.azzera("eva")
ver("eva" not in db.righe, "azzera() senza dati interni: la riga va via")

annidata = {}


def scrittura_annidata():
    def fuori(d):
        try:
            preferenze.aggiorna_interni("dino", lambda x: x.__setitem__("_dentro", 1))
        except RuntimeError as exc:
            annidata["errore"] = str(exc)
        d["_fuori"] = 1
    preferenze.aggiorna_interni("dino", fuori)


finite, errori = insieme(scrittura_annidata, attesa=5)
ver(finite and "stesso utente" in annidata.get("errore", ""),
    "una scrittura dentro un'altra dello stesso utente: errore chiaro, non un blocco per sempre", annidata, errori)
ver(db.righe["dino"].get("_fuori") == 1 and "_dentro" not in db.righe["dino"], "la scrittura di fuori va a buon fine")
finite, errori = insieme(lambda: preferenze.aggiorna_interni("dino", lambda d: preferenze.aggiorna_interni(
    "eva", lambda x: x.__setitem__("_da_dino", 1))), attesa=5)
ver(finite and not errori and db.righe["eva"] == {"_da_dino": 1}, "dentro la scrittura di uno si puo' scrivere a un ALTRO utente", errori)


def che_sbaglia(d):
    raise ValueError("prova")


try:
    preferenze.aggiorna_interni("dino", che_sbaglia)
except ValueError:
    pass
finite, errori = insieme(lambda: preferenze.aggiorna_interni("dino", lambda d: d.__setitem__("_dopo", 1)), attesa=5)
ver(finite and not errori and db.righe["dino"].get("_dopo") == 1, "dopo un errore nella funzione la serratura torna libera")
ver(preferenze._serrature == {}, "le serrature non restano in memoria quando non servono piu'", preferenze._serrature)
finite, errori = insieme(lambda: preferenze.elimina_tutto("dino"), attesa=5)
ver(finite and not errori and "dino" not in db.righe and preferenze.interni("dino") == {}, "elimina_tutto: via la riga")

# ---------------------------------------------------------------- 6. la memoria non cresce
vera = cache_breve.SECONDI
cache_breve.SECONDI = 0.2
for i in range(300):
    preferenze.interni(f"tanti{i}")
ver(len(backend._dati) >= 300, "300 utenti letti: 300 righe in memoria per pochi secondi")
time.sleep(1.2)
preferenze.interni("anna")
ver(len(backend._dati) <= 2, "passato il tempo le letture scadute si buttano da sole", len(backend._dati))
cache_breve.SECONDI = vera
vero_massimo = cache_breve._MAX_GENERAZIONI
cache_breve._MAX_GENERAZIONI = 5
for i in range(12):
    preferenze.aggiorna_interni(f"molti{i}", lambda d: d.__setitem__("_k", 1))
cache_breve._MAX_GENERAZIONI = vero_massimo
ver(len(backend._generazioni) <= 6 and preferenze.interni("molti11") == {"_k": 1} and preferenze.interni("anna")["_crediti"] == 7,
    "anche i numeri di generazione hanno un tetto, e dopo il giro i dati sono quelli giusti", len(backend._generazioni))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
