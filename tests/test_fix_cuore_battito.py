"""Correzioni del 20/12/2026 al «battito» dell'app aperta (app/dispositivi.py), con thread veri e un database finto
(niente servizi veri). Prima ogni battito (uno al minuto per ogni app aperta) riscriveva la riga dell'utente nel
database; ora si conta in memoria e si salva la prima volta, poi ogni 10 minuti, e quando il server si spegne.
- il primo battito di un dispositivo si salva subito (compare nell'elenco), i successivi no;
- non si perde un minuto: ne' tra un salvataggio e l'altro, ne' con tanti battiti insieme, ne' se il database
  non risponde, ne' allo spegnimento, ne' per chi chiude l'app (lo salva il battito di un altro);
- un dispositivo scollegato, o chiuso con «esci ovunque», non torna nell'elenco;
- un account eliminato non viene ricreato da un battito arrivato tardi."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
import copy, threading, time
import supabase
from app import config, dispositivi, preferenze

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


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
    def __init__(self):
        self.righe: dict[str, dict] = {}
        self.scritture: dict[str, int] = {}
        self.ritardo = 0.0
        self.rotto = False
        self.rotti: set = set()   # utenti la cui riga non si riesce a scrivere (gli altri si')
        self.guardia = threading.Lock()

    def table(self, nome):
        assert nome == "preferenze_utente", nome
        return _Query(self)

    def esegui(self, q):
        utente = q.riga["username"] if q.op == "upsert" else q.filtri.get("username")
        if self.ritardo:
            time.sleep(self.ritardo)
        if self.rotto or utente in self.rotti:
            raise ConnectionError("il database non risponde")
        with self.guardia:
            if q.op == "select":
                return _Risposta([{"dati": copy.deepcopy(self.righe[utente])}] if utente in self.righe else [])
            if q.op == "upsert":
                self.righe[utente] = copy.deepcopy(q.riga["dati"])
                self.scritture[utente] = self.scritture.get(utente, 0) + 1
            else:
                self.righe.pop(utente, None)
            return _Risposta([])


db = DatabaseFinto()
supabase.create_client = lambda _url, _chiave: db          # mai il database vero
config.SUPABASE_URL, config.SUPABASE_KEY = "https://finto.invalid", "finta"
preferenze._backend = None
PC, TEL = "Mozilla/5.0 (Windows NT 10.0) Chrome/130", "Mozilla/5.0 (Linux; Android 14) Chrome/130"
oggi = dispositivi._adesso().date().isoformat()


def uso_salvato(utente):
    return sum((db.righe.get(utente, {}).get("_uso") or {}).values())


def passano(utente, secondi):
    """Come se dall'ultimo salvataggio di `utente` fossero passati `secondi`."""
    dispositivi._IN_SOSPESO[utente]["salvato"] -= secondi


# ---------------------------------------------------------------- 1. il primo battito si salva, gli altri si contano
dispositivi.segna("anna", "pc1", PC, 0)
ver(db.scritture.get("anna") == 1 and "pc1" in db.righe["anna"]["_dispositivi"],
    "il primo battito di un dispositivo si salva subito: compare nell'elenco", db.scritture)
ver([d["nome"] for d in dispositivi.elenco("anna", "pc1")] == ["Chrome su Windows"], "elenco dei dispositivi")
for _ in range(9):
    dispositivi.segna("anna", "pc1", PC, 60)
ver(db.scritture["anna"] == 1, "nove battiti dopo (nove minuti): nessuna scrittura nel database", db.scritture)
ver(dispositivi.utilizzo("anna")["oggi"] == 540 and uso_salvato("anna") == 0,
    "ma i 9 minuti si vedono gia' nelle ore di utilizzo (contati in memoria)", dispositivi.utilizzo("anna")["oggi"])
ultimo_in_memoria = dispositivi._IN_SOSPESO["anna"]["dispositivi"]["pc1"][1]
ver(dispositivi.elenco("anna", "pc1")[0]["ultimo"] == ultimo_in_memoria, "e l'elenco mostra l'ultima ora in cui si e' visto")
dispositivi.segna("anna", "tel1", TEL, 0)
ver(db.scritture["anna"] == 2 and uso_salvato("anna") == 540 and len(dispositivi.elenco("anna", "pc1")) == 2,
    "un dispositivo nuovo si salva subito, e con lui i minuti contati fin li'", db.scritture, uso_salvato("anna"))
for _ in range(3):
    dispositivi.segna("anna", "pc1", PC, 60)
passano("anna", dispositivi.SALVA_OGNI + 1)
dispositivi.segna("anna", "pc1", PC, 60)
ver(db.scritture["anna"] == 3 and uso_salvato("anna") == 780 and dispositivi.utilizzo("anna")["oggi"] == 780,
    "dopo 10 minuti un salvataggio solo, con tutti i minuti: 13 minuti, 3 scritture invece di 15", db.scritture, uso_salvato("anna"))

# ---------------------------------------------------------------- 2. tanti battiti insieme: non si perde niente
dispositivi.segna("bea", "b0", PC, 0)
vera_durata = dispositivi.SALVA_OGNI
dispositivi.SALVA_OGNI = 0.02  # salvataggi continui, in mezzo ai battiti
db.ritardo = 0.002


def raffica(n):
    for i in range(40):
        dispositivi.segna("bea", f"b{n % 3}", PC if n % 2 else TEL, 60)


fili = [threading.Thread(target=raffica, args=(n,), daemon=True) for n in range(8)]
for t in fili:
    t.start()
for t in fili:
    t.join(60)
dispositivi.SALVA_OGNI = vera_durata
db.ritardo = 0.0
ver(not any(t.is_alive() for t in fili), "8 thread, 320 battiti insieme: finiscono tutti (nessun blocco)")
ver(dispositivi.utilizzo("bea")["oggi"] == 320 * 60, "320 minuti mandati, 320 contati", dispositivi.utilizzo("bea")["oggi"])
salvati = dispositivi.salva_in_sospeso()
ver(uso_salvato("bea") == 320 * 60 and salvati <= 1, "e dopo il salvataggio finale sono tutti nel database", uso_salvato("bea"))
ver(sorted(db.righe["bea"]["_dispositivi"]) == ["b0", "b1", "b2"], "con i suoi tre dispositivi", sorted(db.righe["bea"]["_dispositivi"]))
ver(db.scritture["bea"] < 320, "senza una scrittura per battito", db.scritture["bea"])

# ---------------------------------------------------------------- 3. il database non risponde: si riprova, niente perso
dispositivi.segna("carla", "c1", PC, 0)
for _ in range(4):
    dispositivi.segna("carla", "c1", PC, 60)
passano("carla", dispositivi.SALVA_OGNI + 1)
db.rotto = True
try:
    dispositivi.segna("carla", "c1", PC, 60)
    errore = False
except ConnectionError:
    errore = True
ver(errore and uso_salvato("carla") == 0, "il salvataggio non riesce (il database non risponde)")
ver(sum(dispositivi._IN_SOSPESO["carla"]["uso"].values()) == 300, "i 5 minuti tornano in memoria",
    dispositivi._IN_SOSPESO["carla"]["uso"])
db.rotto = False
dispositivi.segna("carla", "c1", PC, 60)
ver(uso_salvato("carla") == 360, "al battito dopo si salvano tutti e 6, una volta sola", uso_salvato("carla"))

# ---------------------------------------------------------------- 4. un dispositivo scollegato non torna
dispositivi.segna("dino", "d1", PC, 0)
dispositivi.segna("dino", "d2", TEL, 0)
dispositivi.segna("dino", "d2", TEL, 60)  # in memoria, non ancora salvato
dispositivi.rimuovi("dino", "d2")
ver(dispositivi.revocato("dino", "d2") and not dispositivi.revocato("dino", "d1"), "scollegato: la sua sessione non vale piu'")
dispositivi.salva_in_sospeso()
ver(sorted(db.righe["dino"]["_dispositivi"]) == ["d1"] and [d["id"] for d in dispositivi.elenco("dino", "d1")] == ["d1"],
    "il battito che aveva in memoria non lo rimette nell'elenco", sorted(db.righe["dino"]["_dispositivi"]))
ver(uso_salvato("dino") == 60, "ma il minuto usato resta contato")
dispositivi.segna("dino", "d2", TEL, 60)  # un battito gia' partito, arrivato dopo
passano("dino", dispositivi.SALVA_OGNI + 1)
dispositivi.segna("dino", "d1", PC, 60)
ver(sorted(db.righe["dino"]["_dispositivi"]) == ["d1"], "nemmeno un battito arrivato dopo lo scollegamento")

# «Esci ovunque» / password cambiata: restano solo il dispositivo che l'ha fatto e i minuti.
dispositivi.segna("eva", "e1", PC, 0)
dispositivi.segna("eva", "e2", TEL, 0)
dispositivi.segna("eva", "e2", TEL, 60)
dispositivi.segna("eva", "e1", PC, 60)
vecchio_battito = dict(dispositivi._IN_SOSPESO["eva"]["dispositivi"])
time.sleep(0.02)
dispositivi.chiudi_tutte("eva", "e1")
dispositivi.salva_in_sospeso()
ver(sorted(db.righe["eva"]["_dispositivi"]) == ["e1"] and uso_salvato("eva") == 120,
    "sessioni chiuse tranne una: gli altri dispositivi non tornano, i minuti restano", db.righe["eva"])
# Un altro server (il PC di casa e quello online lavorano sullo stesso database) ha ancora in memoria il battito
# di prima della chiusura: quando lo salva, il dispositivo chiuso non deve ricomparire.
dispositivi._salva_battiti("eva", vecchio_battito, {})
ver(sorted(db.righe["eva"]["_dispositivi"]) == ["e1"], "un battito piu' vecchio della chiusura delle sessioni non rimette il dispositivo")
time.sleep(0.05)  # (l'orologio di Windows scatta ogni 16 millesimi: nessuno rientra cosi' in fretta)
dispositivi.segna("eva", "e3", TEL, 0)  # entrato DOPO la chiusura: e' una sessione nuova
ver(sorted(db.righe["eva"]["_dispositivi"]) == ["e1", "e3"], "chi entra dopo compare normalmente")

# ---------------------------------------------------------------- 5. account eliminato: nessuna riga ricreata
dispositivi.segna("fabio", "f1", PC, 0)
dispositivi.segna("fabio", "f1", PC, 60)
dispositivi.segna_eliminato("fabio")
preferenze.elimina_tutto("fabio")
ver("fabio" not in dispositivi._IN_SOSPESO, "account eliminato: i suoi battiti in memoria si buttano")
dispositivi.segna("fabio", "f1", PC, 60)  # un battito gia' partito, arrivato dopo
dispositivi.salva_in_sospeso()
ver("fabio" not in db.righe, "e un battito arrivato tardi non ricrea la sua riga nel database", db.righe.get("fabio"))

# ---------------------------------------------------------------- 6. chi chiude l'app: lo salva il battito di un altro
dispositivi.segna("gino", "g1", PC, 0)
for _ in range(4):
    dispositivi.segna("gino", "g1", PC, 60)
ver(uso_salvato("gino") == 0, "gino usa Jack 4 minuti e chiude l'app: i minuti sono solo in memoria")
dispositivi._prossimo_giro[0] = 0.0
dispositivi.segna("anna", "pc1", PC, 60)
ver(uso_salvato("gino") == 0, "finche' si fa vivo da poco non lo tocca nessuno")
dispositivi._IN_SOSPESO["gino"]["visto"] -= dispositivi.FERMO_DOPO + 1
dispositivi._prossimo_giro[0] = 0.0
prima_anna = db.scritture["anna"]
dispositivi.segna("anna", "pc1", PC, 60)
ver(uso_salvato("gino") == 240, "dopo tre minuti senza battiti li salva il battito di anna", uso_salvato("gino"))
ver(db.scritture["anna"] == prima_anna, "senza scritture in piu' per anna")
dispositivi._IN_SOSPESO["gino"]["visto"] -= dispositivi.SALVA_OGNI
dispositivi._prossimo_giro[0] = 0.0
dispositivi.segna("anna", "pc1", PC, 60)
ver("gino" not in dispositivi._IN_SOSPESO, "e chi non torna esce dalla memoria (non cresce all'infinito)")
dispositivi.segna("gino", "g1", PC, 60)
ver(uso_salvato("gino") == 300, "se torna, si riparte: il primo battito si salva subito")
# Il database non risponde durante il giro: non fallisce il battito di chi lo fa, e si riprova dopo.
for nome in ("h1", "h2", "h3"):
    dispositivi.segna(nome, "x", PC, 0)
    dispositivi.segna(nome, "x", PC, 60)
    dispositivi._IN_SOSPESO[nome]["visto"] -= dispositivi.FERMO_DOPO + 1
dispositivi._prossimo_giro[0] = 0.0
db.rotto = True
try:
    fatti = dispositivi._salva_i_fermi()
except Exception as exc:  # noqa: BLE001
    fatti = exc
db.rotto = False
ver(fatti == 0 and all(sum(dispositivi._IN_SOSPESO[n]["uso"].values()) == 60 for n in ("h1", "h2", "h3")),
    "giro col database che non risponde: nessun errore, i minuti restano in memoria", fatti)
dispositivi._prossimo_giro[0] = 0.0
ver(dispositivi._salva_i_fermi() == 3 and all(uso_salvato(n) == 60 for n in ("h1", "h2", "h3")), "al giro dopo si salvano")
ver(dispositivi._salva_i_fermi() == 0, "il giro si fa al piu' una volta al minuto")
# Un utente solo che non si riesce a salvare non deve bloccare la fila degli altri.
dispositivi.segna("guasto", "x", PC, 0)
dispositivi.segna("guasto", "x", PC, 60)
for nome in ("k1", "k2", "k3"):
    dispositivi.segna(nome, "x", PC, 0)
    dispositivi.segna(nome, "x", PC, 60)
for nome in ("guasto", "k1", "k2", "k3"):
    dispositivi._IN_SOSPESO[nome]["visto"] -= dispositivi.FERMO_DOPO + 1
db.rotti = {"guasto"}
dispositivi._prossimo_giro[0] = 0.0
primo_giro = dispositivi._salva_i_fermi()
dispositivi._prossimo_giro[0] = 0.0
secondo_giro = dispositivi._salva_i_fermi()
ver(primo_giro == 0 and secondo_giro == 3 and all(uso_salvato(n) == 60 for n in ("k1", "k2", "k3")),
    "uno che non si salva va in fondo alla fila: al giro dopo gli altri si salvano", primo_giro, secondo_giro)
ver(sum(dispositivi._IN_SOSPESO["guasto"]["uso"].values()) == 60, "e i suoi minuti restano in memoria, da riprovare")
db.rotti = set()
dispositivi._prossimo_giro[0] = 0.0
ver(dispositivi._salva_i_fermi() == 1 and uso_salvato("guasto") == 60, "quando si puo' si salva anche lui")

# ---------------------------------------------------------------- 7. allo spegnimento: tutti, e in fretta
for i in range(40):
    dispositivi.segna(f"sp{i}", "s", PC, 0)
    dispositivi.segna(f"sp{i}", "s", PC, 60)
db.ritardo = 0.1  # ogni viaggio 0,1 secondi: uno alla volta sarebbero 8 secondi
inizio = time.monotonic()
quanti = dispositivi.salva_in_sospeso()
durata = time.monotonic() - inizio
db.ritardo = 0.0
ver(quanti >= 40 and all(uso_salvato(f"sp{i}") == 60 for i in range(40)), "spegnimento: i minuti di 40 utenti salvati tutti", quanti)
ver(durata < 4, "e insieme, non uno alla volta", f"{durata:.2f}s")
ver(dispositivi.salva_in_sospeso() == 0, "poi non resta niente da salvare")
dispositivi.segna("sp0", "s", PC, 60)
db.ritardo = 0.3
ver(dispositivi.salva_in_sospeso(tempo_massimo=-1) == 0 and uso_salvato("sp0") == 60, "se il tempo e' finito non ci si ferma ad aspettare")
db.ritardo = 0.0
ver(dispositivi.salva_in_sospeso() == 1 and uso_salvato("sp0") == 120, "e quello che non si e' salvato resta da salvare")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
