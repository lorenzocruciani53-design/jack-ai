"""Promemoria e ora dell'utente: chi vive fuori dall'Italia ha i promemoria che si ripetono alla SUA ora (anche
quando da lui cambia l'ora legale) e nei SUOI giorni dal lunedi' al venerdi'; un'ora scritta senza fuso resta
italiana se chi chiama non dice altro (cosi' i lavori in sottofondo e i resoconti non si spostano), e diventa
quella dell'utente quando chi chiama passa il suo fuso. A voce Jack puo' sapere che ore sono da lui.
Le date sono calcolate sull'anno prossimo: il test non scade."""
import asyncio, contextlib, io, os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from app import config, paesi, preferenze, promemoria, voce_veloce
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


ROMA, NY, TOKYO = ZoneInfo("Europe/Rome"), ZoneInfo("America/New_York"), ZoneInfo("Asia/Tokyo")
UTC = timezone.utc
ANNO = datetime.now().year + 1  # sempre nel futuro


def in_utc(giorno: date, ora: int, minuti: int, fuso) -> str:
    return datetime(giorno.year, giorno.month, giorno.day, ora, minuti, tzinfo=fuso).astimezone(UTC).isoformat()


def letto(iso: str, fuso) -> datetime:
    return datetime.fromisoformat(iso).astimezone(fuso)


# --- il fuso dalle preferenze (senza leggere niente): lo stesso che Jack dice all'utente nelle istruzioni
f = promemoria.fuso_da_preferenze
ver(f(None).key == "Europe/Rome" and f({}).key == "Europe/Rome", "senza preferenze: ora italiana")
ver(f({"paese": "IT", "fuso": "Europe/Rome"}).key == "Europe/Rome", "chi vive in Italia: ora italiana")
ver(f({"paese": "US"}).key == "America/New_York", "paese senza fuso: quello principale del paese", f({"paese": "US"}).key)
ver(f({"paese": "US", "fuso": "America/Los_Angeles"}).key == "America/Los_Angeles", "il fuso del suo dispositivo vale di piu'")
ver(f({"paese": "us", "fuso": "America/Chicago"}).key == "America/Chicago", "codice del paese in minuscolo")
ver(f({"paese": "US", "fuso": "Marte/Olimpo"}).key == "America/New_York", "fuso che non esiste: quello del paese")
ver(f({"paese": "JP", "fuso": "Asia/Tokyo"}).key == "Asia/Tokyo", "un paese senza scheda, col fuso del dispositivo")
ver(f({"paese": "JP"}).key == "Europe/Rome", "paese senza scheda e senza fuso: ora italiana")
ver(f({"fuso": "Asia/Tokyo"}).key == "Europe/Rome" and f({"paese": "Giappone", "fuso": "Asia/Tokyo"}).key == "Europe/Rome",
    "senza un paese valido: ora italiana (Jack non gli parla della sua ora)")
for prefs in ({"paese": "US", "fuso": "America/Chicago"}, {"paese": "GB"}, {"paese": "IT"}, {"fuso": "Asia/Tokyo"}, {"paese": "JP", "fuso": "Asia/Tokyo"}):
    detto = paesi.prompt_per(prefs)
    fuso = f(prefs).key
    ver((f"Il suo fuso orario e' {fuso}" in detto) == (fuso != "Europe/Rome"), f"stessa regola delle istruzioni di Jack: {prefs}", fuso, detto[:200])

# --- il fuso di un utente: una lettura ogni tanto, non una a promemoria
for nome, scelte in (("anna.ny", {"paese": "US", "fuso": "America/New_York"}), ("ken.tokyo", {"paese": "JP", "fuso": "Asia/Tokyo"}),
                     ("rita.roma", {"paese": "IT", "fuso": "Europe/Rome"})):
    _, errore = preferenze.imposta(nome, scelte)
    ver(errore is None, f"preferenze di {nome} salvate", errore)
letture = {"n": 0}
ottieni_vero = preferenze.ottieni


def ottieni_contato(username):
    letture["n"] += 1
    return ottieni_vero(username)


preferenze.ottieni = ottieni_contato
try:
    promemoria._FUSI_UTENTI.clear()
    ver(promemoria.fuso_di("anna.ny").key == NY.key and promemoria.fuso_di("ken.tokyo").key == TOKYO.key
        and promemoria.fuso_di("rita.roma").key == ROMA.key, "ognuno il suo fuso")
    ver(promemoria.fuso_di("mai.visto").key == ROMA.key and promemoria.fuso_di("").key == ROMA.key, "chi non ha detto dove vive: ora italiana")
    prima = letture["n"]
    for _ in range(200):
        promemoria.fuso_di("anna.ny")
        promemoria.fuso_di("ken.tokyo")
    ver(prima == 4 and letture["n"] == prima, "le preferenze si leggono una volta, poi per dieci minuti basta la memoria", prima, letture["n"])
    quando, _ = promemoria._FUSI_UTENTI["anna.ny"]
    promemoria._FUSI_UTENTI["anna.ny"] = (quando - promemoria._FUSO_VALE - 1, NY)
    preferenze.imposta("anna.ny", {"fuso": "America/Los_Angeles"})
    prima = letture["n"]
    ver(promemoria.fuso_di("anna.ny").key == "America/Los_Angeles" and letture["n"] == prima + 1, "dopo dieci minuti si rilegge (si e' trasferita)",
        promemoria.fuso_di("anna.ny").key, letture["n"] - prima)
    preferenze.imposta("anna.ny", {"fuso": "America/New_York"})
    promemoria._FUSI_UTENTI.clear()

    def rotto(username):
        raise RuntimeError("database irraggiungibile")

    preferenze.ottieni = rotto
    ver(promemoria.fuso_di("anna.ny").key == ROMA.key and "anna.ny" not in promemoria._FUSI_UTENTI,
        "preferenze irraggiungibili: ora italiana per stavolta, e si riprova")
finally:
    preferenze.ottieni = ottieni_vero
ver(promemoria.fuso_di("anna.ny").key == NY.key, "tornato il database, torna il suo fuso")

# --- «ogni giorno alle 8» per chi vive a New York: alle 8 anche quando la' cambia l'ora (seconda domenica di marzo)
primo = date(ANNO, 3, 1)
cambio_usa = primo + timedelta(days=(6 - primo.weekday()) % 7 + 7)
vigilia = cambio_usa - timedelta(days=1)
iso = in_utc(vigilia, 8, 0, NY)
dopo = letto(promemoria._prossima(iso, "giorno", NY), NY)
ver((dopo.date(), dopo.hour, dopo.minute) == (cambio_usa, 8, 0), "ogni giorno alle 8 di New York: alle 8 anche il giorno del cambio dell'ora", dopo)
come_prima = letto(promemoria._prossima(iso, "giorno"), NY)
ver((come_prima.date(), come_prima.hour) == (cambio_usa, 9), "(contando con l'ora italiana suonava alle 9: e' quello che succedeva)", come_prima)

# --- per chi vive in Italia non cambia niente (ultima domenica di marzo)
fine = date(ANNO, 3, 31)
cambio_it = fine - timedelta(days=(fine.weekday() + 1) % 7)
iso = in_utc(cambio_it - timedelta(days=1), 9, 0, ROMA)
dopo = letto(promemoria._prossima(iso, "giorno"), ROMA)
ver((dopo.date(), dopo.hour, dopo.minute) == (cambio_it, 9, 0), "in Italia: alle 9 anche il giorno del cambio dell'ora, come prima", dopo)
dopo = letto(promemoria._prossima(iso, "settimana", ROMA), ROMA)
ver((dopo.date(), dopo.hour) == (cambio_it + timedelta(days=6), 9), "ogni settimana: stesso giorno e stessa ora", dopo)

# --- «dal lunedi' al venerdi'» per chi vive a Tokyo: il venerdi' mattina di Tokyo in Italia e' giovedi' sera
venerdi = date(ANNO, 2, 1)
while venerdi.weekday() != 4:
    venerdi += timedelta(days=1)
iso = in_utc(venerdi, 7, 0, TOKYO)
ver(letto(iso, ROMA).weekday() == 3, "(le 7 di venerdi' a Tokyo sono ancora giovedi' in Italia)")
dopo = letto(promemoria._prossima(iso, "lavorativi", TOKYO), TOKYO)
ver((dopo.date(), dopo.hour, dopo.minute) == (venerdi + timedelta(days=3), 7, 0), "dopo il venerdi' di Tokyo viene il lunedi' di Tokyo", dopo)
come_prima = letto(promemoria._prossima(iso, "lavorativi"), TOKYO)
ver(come_prima.weekday() == 5, "(contando con l'ora italiana suonava il sabato mattina)", come_prima)
gennaio = in_utc(date(ANNO, 1, 31), 10, 0, NY)
dopo = letto(promemoria._prossima(gennaio, "mese", NY), NY)
ver((dopo.month, dopo.hour) == (2, 10) and dopo.day in (28, 29), "ogni mese: l'ultimo di febbraio, alla stessa ora sua", dopo)
dopo = letto(promemoria._prossima(gennaio, "ore", NY), NY)
ver((dopo.date(), dopo.hour) == (date(ANNO, 1, 31), 13), "ogni tre ore: tre ore dopo", dopo)

# --- un promemoria vero che si ripete: fatto oggi, si sposta a domani alla stessa ora di casa sua
p = promemoria.crea("anna.ny", "Vitamine", f"{vigilia.isoformat()}T08:00", ripeti="giorno", fuso=promemoria.fuso_di("anna.ny"))
ver(p["quando"] == in_utc(vigilia, 8, 0, NY), "creato col fuso dell'utente: le 8 di New York, salvate in UTC", p["quando"])
ver(promemoria.completa(p) is True, "si sposta alla volta dopo")
spostato = next(x for x in promemoria.elenca("anna.ny") if x["id"] == p["id"])
dopo = letto(spostato["quando"], NY)
ver((dopo.date(), dopo.hour, dopo.minute) == (cambio_usa, 8, 0), "la volta dopo e' alle 8 di New York (non un'ora dopo)", dopo)
ver(promemoria.completa(p) is False, "lo stesso giro due volte non lo sposta due volte")

# --- un'ora scritta senza fuso: italiana se chi chiama non dice altro, anche per chi vive lontano
giorno = (datetime.now(ROMA) + timedelta(days=40)).date()
p = promemoria.crea("ken.tokyo", "Chiamare casa", f"{giorno.isoformat()}T19:05")
ver(p["quando"] == in_utc(giorno, 19, 5, ROMA), "senza indicazioni: ora italiana, come prima", p["quando"])
p = promemoria.crea("ken.tokyo", "Palestra", f"{giorno.isoformat()}T19:05", fuso=promemoria.fuso_di("ken.tokyo"))
ver(p["quando"] == in_utc(giorno, 19, 5, TOKYO), "col fuso dell'utente: le 19:05 di casa sua", p["quando"])
p = promemoria.crea("ken.tokyo", "Volo", f"{giorno.isoformat()}T19:05:00-05:00", fuso=promemoria.fuso_di("ken.tokyo"))
ver(letto(p["quando"], UTC).hour == 0 and letto(p["quando"], UTC).minute == 5, "un'ora che dice gia' il suo fuso resta quella", p["quando"])
p = promemoria.crea("rita.roma", "Dentista", f"{giorno.isoformat()}T09:30", fuso=promemoria.fuso_di("rita.roma"))
ver(p["quando"] == in_utc(giorno, 9, 30, ROMA), "chi vive in Italia: uguale in tutti e due i modi")

# I lavori in sottofondo ripartono «tra un minuto» calcolato sull'ora italiana e scritto senza fuso
# (app/lavori.py, _tra_poco): deve valere per tutti, ovunque vivano.
for nome in ("ken.tokyo", "anna.ny", "rita.roma"):
    tra_poco = (datetime.now(promemoria.FUSO) + timedelta(minutes=1)).replace(tzinfo=None).isoformat(timespec="seconds")
    try:
        p = promemoria.crea(nome, "riprendi il lavoro", tra_poco, esegui=True)
        mancano = (datetime.fromisoformat(p["quando"]) - datetime.now(UTC)).total_seconds()
    except ValueError as exc:
        p, mancano = None, str(exc)
    ver(p is not None and 0 < mancano <= 61, f"il lavoro di {nome} riparte tra un minuto (non tra ore, e non «nel passato»)", mancano)
try:
    promemoria.crea("ken.tokyo", "ieri", (datetime.now(ROMA) - timedelta(hours=2)).replace(tzinfo=None).isoformat(timespec="minutes"))
    ver(False, "un'ora gia' passata si rifiuta")
except ValueError as exc:
    ver("futuro" in str(exc), "un'ora gia' passata si rifiuta", exc)

# --- come lo si dice all'utente
estate = datetime(ANNO, 6, 1, 13, 0, tzinfo=UTC).isoformat()
ver(promemoria.ora_locale(estate) == f"01/06/{ANNO} alle 15:00 (ora italiana)", "senza sapere chi e': ora italiana", promemoria.ora_locale(estate))
ver(promemoria.ora_locale(estate, "rita.roma") == f"01/06/{ANNO} alle 15:00 (ora italiana)", "chi vive in Italia: ora italiana")
ver(promemoria.ora_locale(estate, "anna.ny") == f"01/06/{ANNO} alle 09:00 (ora di New York)", "chi vive a New York: la sua ora, detta chiara",
    promemoria.ora_locale(estate, "anna.ny"))
ver(promemoria.ora_locale(estate, "ken.tokyo") == f"01/06/{ANNO} alle 22:00 (ora di Tokyo)", "chi vive a Tokyo: la sua", promemoria.ora_locale(estate, "ken.tokyo"))

# --- a voce: che ore sono da lui
def ore_di(fuso):
    riferimento = fuso or ROMA
    prima = datetime.now(riferimento)  # prima e dopo: se intanto scatta il minuto vale l'una o l'altra
    testo = voce_veloce.adesso(fuso) if fuso is not None else voce_veloce.adesso()
    dopo = datetime.now(riferimento)
    return testo, any(f"ore {t:%H:%M}" in testo and f"{t:%d/%m/%Y}" in testo for t in (prima, dopo))


testo, giusta = ore_di(None)
ver(giusta and "(Italia)" in testo, "a voce, senza altre indicazioni: l'ora italiana", testo)
testo, giusta = ore_di(NY)
ver(giusta and "ora di New York" in testo and "Italia" not in testo, "a voce, per chi vive a New York: la sua ora", testo)
testo, giusta = ore_di(ROMA)
ver(giusta and "(Italia)" in testo, "a voce, col fuso italiano: uguale a prima", testo)

mandati = []


class Flusso:
    status_code = 200

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def aiter_lines(self):
        yield 'data: {"choices": [{"delta": {"content": "Sono le nove."}}]}'


class Rete:
    def stream(self, metodo, url, json=None, headers=None):
        mandati.append(json)
        return Flusso()


rete_vera, chiave_vera = voce_veloce._rete, config.GROQ_API_KEY
voce_veloce._rete, config.GROQ_API_KEY = (lambda: Rete()), "chiave-finta"
try:
    detti = []
    risposta = asyncio.run(voce_veloce.rispondi([], "Che ore sono?", "", detti.append, fuso=NY))
    sistema = mandati[-1]["messages"][0]["content"]
    ver(risposta == "Sono le nove." and "".join(detti) == "Sono le nove.", "la risposta veloce a voce arriva")
    ver("ora di New York" in sistema and "(Italia)" not in sistema, "e il modello sa che ore sono dall'utente", sistema[-200:])
    asyncio.run(voce_veloce.rispondi([], "Che ore sono?", "", detti.append))
    ver("(Italia)" in mandati[-1]["messages"][0]["content"], "senza fuso: l'ora italiana, come prima")

    # Un modello che risponde con un errore (nome sbagliato, chiave scaduta): risponde l'altro, e resta nei log.
    class FlussoRotto(Flusso):
        status_code = 404
        headers = {}

        async def aread(self):  # il motivo del rifiuto, che voce_veloce passa a quote_ai
            return b'{"error": {"message": "The model does not exist", "code": "model_not_found"}}'

    class ReteMezzaRotta(Rete):
        def stream(self, metodo, url, json=None, headers=None):
            mandati.append(json)
            return FlussoRotto() if json["model"] == voce_veloce.MODELLI[0] else Flusso()

    voce_veloce._rete = lambda: ReteMezzaRotta()
    voce_veloce._SEGNALATI.clear()
    scritto = io.StringIO()
    with contextlib.redirect_stdout(scritto):
        prima_volta = asyncio.run(voce_veloce.rispondi([], "Come stai?", "", detti.append))
        seconda_volta = asyncio.run(voce_veloce.rispondi([], "Come stai?", "", detti.append))
    righe = [riga for riga in scritto.getvalue().splitlines() if riga.startswith("[voce veloce]")]
    ver(prima_volta == seconda_volta == "Sono le nove.", "se il primo modello non risponde, risponde il secondo", prima_volta, seconda_volta)
    ver(len(righe) == 1 and voce_veloce.MODELLI[0] in righe[0] and "404" in righe[0], "e resta scritto nei log, una volta sola (non a ogni frase)", righe)
finally:
    voce_veloce._rete, config.GROQ_API_KEY = rete_vera, chiave_vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
