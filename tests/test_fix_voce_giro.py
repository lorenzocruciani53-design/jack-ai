"""Jack si fa vivo da solo (app/proattivo.py) senza rileggere tutti gli iscritti a ogni giro: per ognuno si segna
la prossima ora utile e fino ad allora lo si salta senza leggere niente. L'elenco di chi ha le notifiche
(app/push.py) e i promemoria scaduti (app/promemoria.py) non si fermano alle prime 1000 righe del database.
Niente servizi veri: il database e' finto e l'orologio pure."""
import os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
from collections import Counter
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo
from app import config, preferenze, proattivo, promemoria, push
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


ROMA, TOKYO = ZoneInfo("Europe/Rome"), ZoneInfo("Asia/Tokyo")
VENTI_MINUTI = 20 * 60


# ------------------------------------------------------------------ il giro: orologio e scelte finti
class Orologio:
    t = 5000.0

    @staticmethod
    def monotonic():
        return Orologio.t


PARTENZA = 5000.0
inizio: dict[str, datetime] = {}     # che ora era per ognuno alla partenza
chiamate: Counter = Counter()        # quante volte si e' andati a leggere i dati di ognuno
quando_chiamato: dict[str, list[float]] = {}
messaggi: dict[str, dict] = {}       # chi ha qualcosa da sentire al prossimo controllo
rotti: set[str] = set()
mandati: list[tuple] = []


def ora_di(username, prefs=None):
    return inizio[username] + timedelta(seconds=Orologio.t - PARTENZA)


def scegli_finto(username, adesso=None):
    chiamate[username] += 1
    quando_chiamato.setdefault(username, []).append(Orologio.t)
    if username in rotti:
        raise RuntimeError("dati rovinati")
    ora = ora_di(username)
    if not proattivo.ORA_INIZIO <= ora.hour < proattivo.ORA_FINE:
        return None
    return messaggi.pop(username, None)


def manda_finto(username, msg, oggi):
    mandati.append((username, msg["segno"], oggi))


veri = (proattivo.scegli, proattivo.manda, proattivo._oggi_utente, proattivo.time, push.iscritti)
proattivo.scegli, proattivo.manda, proattivo._oggi_utente, proattivo.time = scegli_finto, manda_finto, ora_di, Orologio
iscritti = ["ada", "bruno", "carla"]
push.iscritti = lambda: list(iscritti)


def riparti(**ore):
    Orologio.t = PARTENZA
    inizio.clear()
    inizio.update(ore)
    chiamate.clear()
    quando_chiamato.clear()
    messaggi.clear()
    rotti.clear()
    mandati.clear()
    proattivo._RIPOSO.clear()


def passa(minuti=20):
    Orologio.t += minuti * 60
    return proattivo.giro()


try:
    # --- di giorno, niente da dire: si riguarda dopo due ore, non a ogni giro
    undici = datetime(2030, 5, 15, 11, 0, tzinfo=ROMA)
    riparti(ada=undici, bruno=undici, carla=undici)
    ver(proattivo.giro() == 0 and all(chiamate[u] == 1 for u in iscritti), "primo giro: si guardano tutti", dict(chiamate))
    ver(all(proattivo._RIPOSO[u] - Orologio.t == proattivo.RIPOSO_SENZA_NOVITA for u in iscritti), "niente da dire: se ne riparla tra due ore")
    for _ in range(5):
        passa()
    ver(all(chiamate[u] == 1 for u in iscritti), "per un'ora e quaranta nessuno viene riletto (prima: 5 giri, 5 letture a testa)", dict(chiamate))
    passa()
    ver(all(chiamate[u] == 2 for u in iscritti), "dopo due ore si riguardano", dict(chiamate))

    # --- chi riceve il messaggio di oggi non si riguarda fino a domattina alle 9 (ora sua)
    messaggi["bruno"] = {"segno": "regalo", "titolo": "Tra 3 giorni", "testo": "Hai gia' un'idea?"}
    for _ in range(6):
        fatti = passa()
    ver(fatti == 1 and mandati == [("bruno", "regalo", ora_di("bruno").date())], "a chi ha qualcosa da sentire, arriva", fatti, mandati)
    ora_bruno = ora_di("bruno")
    domattina = (ora_bruno + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    ver(proattivo._RIPOSO["bruno"] - Orologio.t == (domattina - ora_bruno).total_seconds(), "e poi riposa fino a domattina alle 9",
        proattivo._RIPOSO["bruno"] - Orologio.t)
    prima = chiamate["bruno"]
    giri = 0
    while ora_di("bruno") + timedelta(seconds=VENTI_MINUTI) < domattina:
        passa()
        giri += 1
    ver(giri > 50 and chiamate["bruno"] == prima and len(mandati) == 1, "fino a domattina i suoi dati non si rileggono piu' (una volta al giorno)", giri, chiamate["bruno"] - prima)
    passa()
    ver(chiamate["bruno"] == prima + 1, "alle 9 del giorno dopo si riguarda")

    # --- di notte: fino alle 9 di mattina, non ogni due ore
    riparti(ada=datetime(2030, 5, 15, 23, 10, tzinfo=ROMA), bruno=datetime(2030, 5, 15, 6, 30, tzinfo=ROMA),
            carla=datetime(2030, 5, 15, 23, 10, tzinfo=TOKYO))
    proattivo.giro()
    ver(proattivo._RIPOSO["ada"] - Orologio.t == 9 * 3600 + 50 * 60, "alle 23:10: se ne riparla alle 9", proattivo._RIPOSO["ada"] - Orologio.t)
    ver(proattivo._RIPOSO["bruno"] - Orologio.t == 2 * 3600 + 30 * 60, "alle 6:30: alle 9 di stamattina", proattivo._RIPOSO["bruno"] - Orologio.t)
    ver(proattivo._RIPOSO["carla"] - Orologio.t == 9 * 3600 + 50 * 60, "vale l'ora di dove vive (Tokyo)", proattivo._RIPOSO["carla"] - Orologio.t)

    # --- un giorno intero, un giro ogni 20 minuti (72 giri): quante letture a testa
    riparti(ada=datetime(2030, 5, 15, 0, 0, tzinfo=ROMA), bruno=datetime(2030, 5, 15, 0, 0, tzinfo=ROMA),
            carla=datetime(2030, 5, 15, 7, 0, tzinfo=TOKYO))
    proattivo.giro()
    for giro_n in range(1, 72):
        if giro_n == 34:  # a meta' mattina (le 11:20) per Bruno c'e' qualcosa
            messaggi["bruno"] = {"segno": "auguri", "titolo": "E' oggi", "testo": "Auguri!"}
        passa()
    ver(chiamate["ada"] == 8, "niente da dire tutto il giorno: 8 controlli invece di 72", chiamate["ada"])
    ver(chiamate["carla"] == 8, "lo stesso per chi vive a Tokyo", chiamate["carla"])
    ver(chiamate["bruno"] <= 6 and mandati == [("bruno", "auguri", datetime(2030, 5, 15).date())], "chi ha avuto il suo messaggio: ancora meno", chiamate["bruno"], mandati)
    ritardo = [t for t in quando_chiamato["bruno"] if t >= PARTENZA + 34 * VENTI_MINUTI][0] - (PARTENZA + 34 * VENTI_MINUTI)
    ver(ritardo <= proattivo.RIPOSO_SENZA_NOVITA, "una cosa nuova arriva al massimo due ore dopo", ritardo)
    di_giorno = [t for t in quando_chiamato["ada"] if 9 <= (inizio["ada"] + timedelta(seconds=t - PARTENZA)).hour < 21]
    ver(len(di_giorno) == 6 and all(b - a == proattivo.RIPOSO_SENZA_NOVITA for a, b in zip(di_giorno, di_giorno[1:])),
        "di giorno un controllo ogni due ore, senza buchi", [(t - PARTENZA) / 3600 for t in di_giorno])

    # --- la domenica sera (dalle 17 alle 21) il riepilogo non si perde: almeno un controllo cade li' dentro
    for partenza_minuti in range(0, 121, 20):
        riparti(ada=datetime(2030, 5, 19, 14, 0, tzinfo=ROMA) + timedelta(minutes=partenza_minuti))
        iscritti[:] = ["ada"]
        proattivo.giro()
        for _ in range(30):
            passa()
        nella_sera = [t for t in quando_chiamato["ada"] if 17 <= (inizio["ada"] + timedelta(seconds=t - PARTENZA)).hour < 21]
        if not nella_sera:
            break
    ver(bool(nella_sera), "la domenica tra le 17 e le 21 si controlla sempre almeno una volta", partenza_minuti)
    iscritti[:] = ["ada", "bruno", "carla"]

    # --- uno che va storto non ferma gli altri, e si riprova al giro dopo
    riparti(ada=undici, bruno=undici, carla=undici)
    rotti.add("ada")
    ver(proattivo.giro() == 0 and chiamate["bruno"] == 1 and chiamate["carla"] == 1, "un utente che va storto non ferma gli altri")
    ver("ada" not in proattivo._RIPOSO, "e non viene messo a riposo")
    passa()
    ver(chiamate["ada"] == 2 and chiamate["bruno"] == 1, "al giro dopo si riprova solo lui", dict(chiamate))

    # --- chi non e' piu' iscritto esce dal registro
    for i in range(500):
        proattivo._RIPOSO[f"andato.via{i}"] = Orologio.t + 99999
    passa()
    ver(len(proattivo._RIPOSO) <= len(iscritti) and "andato.via7" not in proattivo._RIPOSO, "il registro non cresce: via chi non ha piu' le notifiche", len(proattivo._RIPOSO))

    # --- preferenze irraggiungibili mentre si calcola il riposo: due ore, nessun errore
    def ora_rotta(username, prefs=None):
        raise RuntimeError("database irraggiungibile")

    proattivo._oggi_utente = ora_rotta
    ver(proattivo._riposo("ada", False) == proattivo.RIPOSO_SENZA_NOVITA and proattivo._riposo("ada", True) == proattivo.RIPOSO_SENZA_NOVITA,
        "se non si riesce a sapere che ore sono per lui: tra due ore")
finally:
    proattivo.scegli, proattivo.manda, proattivo._oggi_utente, proattivo.time, push.iscritti = veri

# --- con le funzioni vere: al secondo giro, per chi riposa, nessuna lettura
letture = Counter()
ottieni_vero, interni_veri = preferenze.ottieni, preferenze.interni


def ottieni_contato(username):
    letture["preferenze"] += 1
    return ottieni_vero(username)


def interni_contati(username):
    letture["interni"] += 1
    return interni_veri(username)


preferenze.imposta("vera.persona", {"paese": "IT", "fuso": "Europe/Rome"})
iscritti_veri = push.iscritti
push.iscritti = lambda: ["vera.persona"]
preferenze.ottieni, preferenze.interni = ottieni_contato, interni_contati
try:
    proattivo._RIPOSO.clear()
    proattivo.giro()
    primo = sum(letture.values())
    proattivo.giro()
    proattivo.giro()
    ver(primo >= 1 and sum(letture.values()) == primo, "funzioni vere: al primo giro si legge, ai giri dopo niente", primo, dict(letture))
    ver(proattivo._RIPOSO.get("vera.persona", 0) > time.monotonic(), "e l'utente ha la sua prossima ora utile")
finally:
    preferenze.ottieni, preferenze.interni = ottieni_vero, interni_veri
    push.iscritti = iscritti_veri
    proattivo._RIPOSO.clear()


# ------------------------------------------------------------------ il database finto: mai piu' di 1000 righe per richiesta
class Domanda:
    def __init__(self, tabella, righe, viste):
        self.righe, self.viste = list(righe), viste
        self.passi = [("table", tabella)]
        self.da, self.a = 0, None

    def select(self, campi):
        self.passi.append(("select", campi))
        return self

    def eq(self, campo, valore):
        self.passi.append(("eq", campo, valore))
        self.righe = [r for r in self.righe if r.get(campo) == valore]
        return self

    def lte(self, campo, valore):
        self.passi.append(("lte", campo))
        self.righe = [r for r in self.righe if r.get(campo) <= valore]
        return self

    def order(self, campo, desc=False):
        self.passi.append(("order", campo, desc))
        self.righe.sort(key=lambda r: r[campo], reverse=desc)
        return self

    def range(self, da, a):
        self.passi.append(("range", da, a))
        self.da, self.a = da, a
        return self

    def limit(self, n):
        self.passi.append(("limit", n))
        self.a = self.da + n - 1
        return self

    def execute(self):
        self.viste.append(self.passi)
        fine = self.da + 1000 if self.a is None else min(self.a + 1, self.da + 1000)
        return SimpleNamespace(data=[dict(r) for r in self.righe[self.da:fine]])


class Cliente:
    def __init__(self, **tabelle):
        self.tabelle, self.viste = tabelle, []

    def table(self, nome):
        return Domanda(nome, self.tabelle[nome], self.viste)


# --- chi ha le notifiche: 1200 persone, 2350 dispositivi
dispositivi = []
for i in range(1200):
    for d in range(2 if i < 1150 else 1):
        # l'ordine per id non segue quello dei nomi, come nel database vero
        dispositivi.append({"id": f"{(i * 7919 + d * 104729) % 100003:06d}-{i}-{d}", "username": f"persona{i:04d}"})
dispositivi.append({"id": "zzz-senza-nome", "username": None})
cliente = Cliente(push_sottoscrizioni=dispositivi)
come_prima = {r["username"] for r in cliente.table("push_sottoscrizioni").select("username").limit(20000).execute().data}
ver(len(come_prima) < 1200, "(con una richiesta sola, anche chiedendo 20000 righe, il database ne da' 1000: qualcuno restava fuori)", len(come_prima))
cliente.viste.clear()
nomi = push._BackendSupabase(cliente).iscritti()
ver(nomi == [f"persona{i:04d}" for i in range(1200)], "letti a pezzi: ci sono tutti e 1200, una volta sola e in ordine", len(nomi))
ver(len(cliente.viste) == 3, "tre richieste per 2351 dispositivi", len(cliente.viste))
ver(all(("order", "id", False) in v for v in cliente.viste), "sempre nello stesso ordine (se no tra un pezzo e l'altro qualcuno si perde)")
ver([next(p for p in v if p[0] == "range")[1:] for v in cliente.viste] == [(0, 999), (1000, 1999), (2000, 2999)], "un pezzo dopo l'altro",
    [next(p for p in v if p[0] == "range")[1:] for v in cliente.viste])
ver(all(("select", "username") in v for v in cliente.viste), "si chiede solo il nome (richieste leggere)")
pieno = Cliente(push_sottoscrizioni=[{"id": f"{i:05d}", "username": f"p{i:05d}"} for i in range(2000)])
ver(len(push._BackendSupabase(pieno).iscritti()) == 2000 and len(pieno.viste) == 3, "numero tondo (2000): ci sono tutti, e ci si ferma al pezzo vuoto", len(pieno.viste))
vuoto = Cliente(push_sottoscrizioni=[])
ver(push._BackendSupabase(vuoto).iscritti() == [] and len(vuoto.viste) == 1, "nessun iscritto: una richiesta, elenco vuoto")
pochi = Cliente(push_sottoscrizioni=[{"id": "b", "username": "zoe"}, {"id": "a", "username": "aldo"}, {"id": "c", "username": "zoe"}])
ver(push._BackendSupabase(pochi).iscritti() == ["aldo", "zoe"] and len(pochi.viste) == 1, "pochi iscritti: una richiesta sola, come prima")


class SempreMille(Cliente):
    """Un database che risponde sempre con un pezzo pieno: non si deve girare all'infinito."""

    def table(self, nome):
        domanda = super().table(nome)
        domanda.range = lambda da, a: domanda  # ignora da dove partire
        return domanda


matto = SempreMille(push_sottoscrizioni=[{"id": f"{i:05d}", "username": f"p{i:05d}"} for i in range(1000)])
lettore = push._BackendSupabase(matto)
lettore.MAX_PAGINE = 4
ver(len(lettore.iscritti()) == 1000 and len(matto.viste) == 4, "un database che risponde male non fa girare all'infinito", len(matto.viste))

# --- i promemoria scaduti: quelli di adesso non restano dietro a 1000 vecchi rimasti in attesa
adesso = datetime.now(timezone.utc)
righe = [{"id": f"vecchio{i}", "username": "senza.notifiche", "testo": "vecchio", "notificato": False,
          "quando": (adesso - timedelta(days=30, minutes=i)).isoformat()} for i in range(1200)]
righe += [{"id": f"adesso{i}", "username": f"persona{i}", "testo": "adesso", "notificato": False,
           "quando": (adesso - timedelta(seconds=30 + i)).isoformat()} for i in range(300)]
righe += [{"id": f"futuro{i}", "username": "x", "testo": "futuro", "notificato": False,
           "quando": (adesso + timedelta(hours=1 + i)).isoformat()} for i in range(5)]
righe += [{"id": f"fatto{i}", "username": "x", "testo": "fatto", "notificato": True,
           "quando": (adesso - timedelta(minutes=5 + i)).isoformat()} for i in range(3)]
cliente = Cliente(promemoria=righe)
scaduti = promemoria._BackendSupabase(cliente).scaduti()
testi = Counter(p["testo"] for p in scaduti)
ver(testi["adesso"] == 300, "tutti e 300 i promemoria di adesso ci sono, anche con 1200 vecchi in attesa", dict(testi))
ver(testi["futuro"] == 0 and testi["fatto"] == 0, "non quelli futuri ne' quelli gia' consegnati", dict(testi))
ver(len(cliente.viste) == 1 and ("order", "quando", True) in cliente.viste[0], "una richiesta sola, dai piu' recenti")
ver([p["quando"] for p in scaduti] == sorted((p["quando"] for p in scaduti), reverse=True) and scaduti[0]["testo"] == "adesso", "il primo e' quello scaduto da meno")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
