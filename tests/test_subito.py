"""Le domande a cui risponde il programma senza AI (app/subito.py, 26/12/2026): giuste, e soprattutto zitte quando la frase chiede altro. Niente rete, niente AI."""
import asyncio, os, pathlib, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo
_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", ANTHROPIC_API_KEY="", OPENROUTER_API_KEY="finta", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  GOOGLE_API_KEY="", MISTRAL_API_KEY="", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, config, promemoria, quotidiano, registro, registro_ai, strumenti, subito, users  # noqa: E402

assert not config.SUPABASE_URL
ok = True
def chk(cosa, vero, extra=""):
    global ok
    if not vero:
        print("FAIL", cosa, repr(extra)[:400])
    ok &= bool(vero)

ADESSO = datetime(2026, 12, 26, 14, 32, tzinfo=ZoneInfo("Europe/Rome"))   # sabato
METEO = "Meteo per Pisa, Toscana, Italia. Adesso: sereno, 9°C (percepiti 7°C), umidità 60%, vento 8 km/h.\n- sabato 26 dicembre: coperto, min 4°C, max 11°C, pioggia 20%\n- domenica 27 dicembre: pioggia, min 5°C, max 10°C, pioggia 80%"
chiesti = []
_meteo_vero = strumenti.meteo
async def meteo(luogo, giorni=3):
    chiesti.append((luogo, giorni))
    return METEO
async def tasso(da, a):
    chiesti.append((da, a))
    return {"USD": 0.85, "EUR": 1.17}.get(da, 2.0), "2026-12-24"
strumenti.meteo, subito._tasso = meteo, tasso
def r(testo, vocale=False, web=True):
    return asyncio.run(subito.risposta(testo, ADESSO, "", vocale, web))

for f, atteso in (
        ("che ore sono?", "Sono le **14:32**."), ("Jack, che ora è adesso?", "Sono le **14:32**."),
        ("Che ore sono a Tokyo?", "A Tokyo sono le **22:32**: 8 ore avanti rispetto a te."), ("che ora è a New York adesso", "A New York sono le **08:32**: 6 ore indietro rispetto a te."),
        ("che ore sono in India?", "In India sono le **19:02**: 4 ore e 30 minuti avanti rispetto a te."), ("che ore sono a Parigi", "A Parigi sono le **14:32**, la stessa ora che c'è da te."),
        ("che ore sono ad Auckland", "Ad Auckland sono le **02:32** di domani, domenica 27 dicembre: 12 ore avanti rispetto a te."), ("che giorno è oggi?", "Oggi è **sabato 26 dicembre 2026**."),
        ("che giorno era ieri", "Ieri era **venerdì 25 dicembre 2026**."), ("quanti ne abbiamo oggi?", "Oggi è **sabato 26 dicembre 2026**."), ("in che anno siamo?", "Siamo nel **2026**."),
        ("quanto manca a Pasqua?", "Mancano **92 giorni** (13 settimane e 1 giorno): è domenica 28 marzo 2027."), ("quanti giorni mancano al 15 agosto?", "Mancano **232 giorni** (33 settimane e 1 giorno): è domenica 15 agosto 2027."),
        ("che giorno cade il 2 giugno 2027?", "È **mercoledì 2 giugno 2027**: tra 158 giorni."), ("quanto manca a capodanno", "Mancano **6 giorni**: è venerdì 1 gennaio 2027."),
        ("5 miglia in km", "5 miglia sono circa **8,05 km**."), ("quanti etti sono 350 grammi?", "350 grammi sono **3,5 etti**."), ("180 gradi fahrenheit in celsius", "180 °F sono circa **82,2 °C**."),
        ("quanto sono due chili in libbre", "2 kg sono circa **4,41 libbre**."), ("converti 1.500 ml in litri", "1.500 ml sono **1,5 litri**."), ("100 dollari in euro", "100 dollari sono **85 euro**."),
        ("quanto sono 50 euro in dollari?", "50 euro sono **58,5 dollari**."), ("a quanto sta il dollaro?", "1 dollaro è **0,85 euro**."),
        ("che tempo fa a Pisa?", "A Pisa (Toscana, Italia) adesso: **sereno, 9°C (percepiti 7°C)**. Per oggi: coperto, tra 4°C e 11°C, probabilità di pioggia 20%."),
        ("meteo Pisa domani", "Domani, domenica 27 dicembre, a Pisa (Toscana, Italia): **pioggia**, tra 5°C e 10°C, probabilità di pioggia 80%."),
        ("che tempo farà domenica a pisa", "Domenica 27 dicembre, a Pisa (Toscana, Italia): **pioggia**, tra 5°C e 10°C, probabilità di pioggia 80%.")):
    chk(f, r(f).split("\n")[0] == atteso, r(f))
chk("il cambio dice di che giorno e' e di chi", "Banca Centrale Europea del 24 dicembre 2026" in r("100 dollari in euro"))
for f in ("che ore sono a Tokyo?", "che giorno è oggi?", "5 miglia in km", "100 dollari in euro", "che tempo fa a Pisa?", "meteo Pisa domani", "180 gradi fahrenheit in celsius"):
    chk(f"a voce niente segni: {f}", r(f, True) and not any(s in r(f, True) for s in ("*", "°", " km", "(")), r(f, True))

# La cosa piu' importante: tutto il resto resta all'AI.
for f in ("che ore sono a Verdolini?", "che ore sono in America?", "a che ora chiude il supermercato?", "che ore sono le migliori per correre?", "che ora è meglio per chiamare a Tokyo?", "che giorno è meglio per il matrimonio",
          "che giorno è nato Dante?", "quanto manca al mio compleanno?", "quanto manca alla fine del film", "quanto manca", "5 miglia in quanto tempo si corrono?", "5 kg in un mese", "perdere 5 chili in libbre di grasso",
          "5 ml in grammi", "10 galloni in litri", "un piede in due scarpe", "che tempo verbale è andai?", "che tempo fa in Toscana?", "che tempo fa?", "che tempo fa a Verdolini", "previsioni del tempo per la grigliata a Pisa domenica",
          "meteo Pisa sabato", "mi conviene andare a Pisa domani?", "100 dollari in regalo", "quanto vale il dollaro nel 1980?", "quanto vale un euro d'argento", "che ore sono a Tokyo e a New York?", "che giorno è oggi e cosa si festeggia?",
          "ciao", "", "dove ho messo la testa?", "-300 gradi celsius in fahrenheit", "come si dice che ore sono in inglese?", "traduci: che ore sono?"):
    chk(f"tace: {f}", r(f) == "", r(f))
chk("senza il permesso di guardare su internet niente cambio e niente meteo", r("100 dollari in euro", web=False) == "" and r("che tempo fa a Pisa?", web=False) == "")
async def fermo(*_a, **_k): raise OSError("giu'")
strumenti.meteo, subito._tasso = fermo, fermo
chk("se il servizio e' fermo ci pensa l'AI", r("100 dollari in euro") == "" and r("che tempo fa a Pisa?") == "")
async def omonimo(*_a, **_k): return METEO.replace("Pisa, Toscana, Italia", "Pisa Superiore, Lazio, Italia")
strumenti.meteo = omonimo
chk("un altro posto col nome simile no", r("che tempo fa a Pisa?") == "")

# Promemoria, spese, cose
P = lambda f: (lambda p: p and (p["testo"], p["quando"]))(subito.promemoria(f, ADESSO))
for f, atteso in (("Ricordami domani alle 9 di chiamare il dentista", ("Chiamare il dentista", "2026-12-27T09:00")), ("ricordami di chiamare il dentista domani alle 9", ("Chiamare il dentista", "2026-12-27T09:00")),
                  ("Ricordami alle 18:30 di buttare la pasta", ("Buttare la pasta", "2026-12-26T18:30")), ("ricordami lunedì alle 15 di ritirare il pacco", ("Ritirare il pacco", "2026-12-28T15:00")),
                  ("ricordami stasera alle 8 di prendere la medicina", ("Prendere la medicina", "2026-12-26T20:00")), ("ricordami di pagare la bolletta il 5 gennaio alle 10", ("Pagare la bolletta", "2027-01-05T10:00")),
                  ("mi ricordi domani mattina alle 7 e mezza di portare fuori il cane?", ("Portare fuori il cane", "2026-12-27T07:30"))):
    chk(f, P(f) == atteso, P(f))
for f in ("ricordami domani di chiamare il dentista", "ricordami di chiamare il dentista alle 3", "ricordami domani alle 5 di chiamare Luca", "ricordami sabato alle 10 di pagare", "ricordami alle 9 di uscire", "ricordami ogni giorno alle 9 di bere",
          "ricordami di chiamare Luca se domani alle 9 piove", "ricordami che domani alle 9 ho il dentista", "ricordami di prenotare per domani alle 20", "ricordami domani alle 9 di chiamare Luca e lunedì alle 10 di pagare",
          "ricordami tra due ore di spegnere il forno", "ricordami domani alle 9 e alle 15 di prendere la pillola", "ricordami di prenotare il volo di domani alle 9", "ricordami cosa ti ho detto domani alle 9",
          "ricordami di essere felice domani alle 9", "ricordami il 31 febbraio alle 9 di pagare", "ricordami domani alle 25 di pagare"):
    chk(f"promemoria: decide l'AI: {f}", P(f) is None, P(f))
S = lambda f: (lambda v: v and (v["descrizione"], v["valore"], v["data"]))(subito.spesa(subito._domanda(f)))
chk("spese", S("Segna 30 euro di benzina") == ("benzina", 30, "oggi") and S("segna una spesa di 12,50 euro per la pizza ieri") == ("ristorante (pizza)", 12.5, "ieri") and S("registra 8€ di parcheggio") == ("trasporti (parcheggio)", 8, "oggi"),
    [S(f) for f in ("Segna 30 euro di benzina", "segna una spesa di 12,50 euro per la pizza ieri", "registra 8€ di parcheggio")])
chk("non sono spese da segnare", not any(S(f) for f in ("ho speso 30 euro di benzina, è tanto?", "segna 30 euro di Marco", "segna 30 euro di benzina e 10 di caffè", "segna 0 euro di benzina", "segna 5 km di corsa")))
M = lambda f: (lambda c: c and (c["cosa"], c["dove"]))(subito.messa(f))
chk("dove stanno le cose", M("Ricordati che il passaporto è nel secondo cassetto") == ("passaporto", "nel secondo cassetto") and M("segnati che ho messo le chiavi di scorta dietro il vaso") == ("chiavi di scorta", "dietro il vaso"),
    [M(f) for f in ("Ricordati che il passaporto è nel secondo cassetto", "segnati che ho messo le chiavi di scorta dietro il vaso")])
chk("non sono posti", not any(M(f) for f in ("ricordati che il passaporto scade a marzo", "ricordati che la patente è in scadenza", "ricordati che Marco è in ufficio", "ricordati che le chiavi sono in mano a Luca", "ho messo il passaporto nel cassetto?",
                                            "ricordati che il contratto è in ritardo", "ricordati che la garanzia è in vendita")))

# Al singolare, «circa» solo se e' arrotondato, e le ore dette a voce (26/12/2026)
C = lambda f, v=False: subito.conversione(subito._domanda(f), v)  # noqa: E731
for f, atteso in (("un miglio in km", "1 miglio corrisponde a circa **1,61 km**."), ("100 cm in metri", "100 cm sono **1 metro**."), ("un litro in ml", "1 litro corrisponde a **1.000 ml**."), ("3 grammi in kg", "3 grammi sono **0,003 kg**."),
                  ("1000001 metri in km", "1.000.001 metri sono circa **1.000 km**."), ("5 miglia in km", "5 miglia sono circa **8,05 km**."), ("2 kg in grammi", "2 kg sono **2.000 grammi**.")):
    chk(f, C(f) == atteso, C(f))
chk("un chilo a voce", C("1000 grammi in kg", True) == "1.000 grammi sono 1 chilo.", C("1000 grammi in kg", True))
for h, m, atteso in ((0, 0, "È mezzanotte in punto."), (0, 5, "È mezzanotte e 5."), (1, 7, "È l'una e 7."), (2, 0, "Sono le 2 in punto.")):
    detto = subito.orologio("che ore sono", ADESSO.replace(hour=h, minute=m), True)
    chk(f"a voce, {h}:{m:02}", detto == atteso, detto)
chk("scritta resta coi numeri", subito.orologio("che ore sono", ADESSO.replace(hour=1, minute=7)) == "È l'**01:07**.")

# Poco sotto lo zero: «0°C», non «-0°C» (26/12/2026). Il servizio e' finto, il testo lo scrive la funzione vera.
class _Rete:
    def __init__(self, *_a, **_k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *_a): return None
    async def get(self, url, params=None):
        corpo = {"results": [{"name": "Milano", "latitude": 45, "longitude": 9}]} if "geocoding" in url else {
            "current": {"temperature_2m": -0.3, "apparent_temperature": -3.6, "weather_code": 45, "wind_speed_10m": 3.2, "relative_humidity_2m": 90},
            "daily": {"time": ["2026-12-27"], "weather_code": [45], "temperature_2m_max": [6.4], "temperature_2m_min": [-0.4], "precipitation_probability_max": [0]}}
        return type("R", (), {"raise_for_status": lambda self: None, "json": lambda self: corpo})()
_client, strumenti.httpx.AsyncClient = strumenti.httpx.AsyncClient, _Rete
freddo = asyncio.run(_meteo_vero("Milano", 1))
strumenti.httpx.AsyncClient = _client
chk("niente -0°C", "-0°C" not in freddo and ": nebbia, 0°C (percepiti -4°C)" in freddo and "min 0°C, max 6°C" in freddo, freddo)

# La strada vera: chat_completion con nessuna AI che risponde
async def nessuna(*_a, **_k): raise AssertionError("chiamata un'AI")
ai_router._chiama_con_riserve = nessuna
users.registra("lia", "lia@prova.it", "segreta123", confermata=True)
def chat(testo, **k):
    return asyncio.run(ai_router.chat_completion([], testo, username="lia", **k))
chk("ora: nessuna AI", chat("che ore sono a Tokyo?")["reply"].startswith(("A Tokyo sono le **", "A Tokyo è l’**", "A Tokyo è l'**")))   # l’una di notte là: dalle 17 alle 18 da noi
e = chat("Ricordami domani alle 9 di chiamare il dentista")
chk("il promemoria c'e' davvero, con la ricevuta", "ti ricordo di chiamare il dentista" in e["reply"] and e["azioni"] == ["crea_promemoria"] and e["ricevute"] and [p["testo"] for p in promemoria.elenca("lia")] == ["Chiamare il dentista"], e)
e = chat("Ricordami domani alle 9 di chiamare il dentista")
chk("chiesto due volte: uno solo, e lo dice", "c'era già" in e["reply"] and len(promemoria.elenca("lia")) == 1, e)
e = chat("segna 30 euro di benzina")
chk("la spesa e' nel registro", "30 € di benzina" in e["reply"] and [(v["valore"], v["categoria"]) for v in registro.tutte("lia")] == [(30, "spese")], e)
e = chat("ricordati che il passaporto è nel secondo cassetto")
chk("la cosa e' salvata", "nel secondo cassetto" in e["reply"] and quotidiano.cerca_cose("lia", "passaporto")[0]["dove"] == "nel secondo cassetto", e)
chk("e la ritrova", chat("dove ho messo il passaporto?")["reply"].startswith("Nel secondo cassetto."), chat("dove ho messo il passaporto?"))
chk("quella mai detta no", subito.dov_e("dove ho messo gli occhiali?", "lia") == "")
def rotto(*_a, **_k): raise ValueError("pieno")
vera, promemoria.crea = promemoria.crea, rotto
chk("se non si salva non lo dice fatto", asyncio.run(ai_router._senza_ai("Ricordami domani alle 10 di pagare il bollo", ADESSO.now(ADESSO.tzinfo), "lia", "", {}, False)) is None)
promemoria.crea = vera

# Il contatore: solo numeri
registro_ai.azzera()
m = registro_ai.apri("altro")
registro_ai.tipo("conti")
registro_ai.segna("groq", "qwen", time.monotonic(), uso={"prompt_tokens": 100, "completion_tokens": 20})
registro_ai.segna("anthropic", "claude-opus-5-6", time.monotonic(), uso={"prompt_tokens": 1000, "completion_tokens": 50, "dalla_memoria": 800})
registro_ai.segna("groq", "qwen", time.monotonic(), RuntimeError("giu'"))
registro_ai.chiudi(m); registro_ai.chiudi(m)
registro_ai.segna("groq", "piccola", time.monotonic(), uso={"prompt_tokens": 10, "completion_tokens": 1})
registro_ai.chiudi(registro_ai.apri("senza AI"))
t = {x["tipo"]: x for x in registro_ai.riepilogo()["messaggi"]}
chk("il contatore", t["conti"] == {"tipo": "conti", "messaggi": 1, "senza_ai": 0, "chiamate": 2, "chiamate_dopo": 1, "errori": 1, "forte": 1, "entrati": 1110, "dalla_memoria": 800, "usciti": 71} and t["senza AI"]["senza_ai"] == 1, t)

da = time.perf_counter()
for x in ("ricordami domani alle 9 di " + "a" * 130, "quanto manca a " * 10, "5 miglia in " * 13, "ricordati che il passaporto di " + "b c " * 30, "meteo " + "a " * 70, "che ore sono a " + "x" * 140, " " * 5000, "ok jack " * 20):
    r(x); subito.da_segnare(x, ADESSO)
chk("veloce anche con queste", time.perf_counter() - da < 1.5, time.perf_counter() - da)
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
