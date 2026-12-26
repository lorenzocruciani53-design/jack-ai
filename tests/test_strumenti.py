import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import asyncio, sys, time
sys.path.insert(0, str(RADICE))
import httpx
from app import strumenti as S
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for e, atteso in [("2+2", "= 4"), ("1200*(1+0.03)**5", "= 1391.12888916"), ("sqrt(16)", "= 4"), ("2^10", "= 1024"), ("20% * 50", "= 10"),
                  ("17 % 5", "= 2"), ("100+20%", "= 120"), ("80-25%", "= 60"), ("100+20%-10%", "= 108"), ("pi*2", "= 6.28318530718"), ("fattoriale(5)", "= 120"), ("10/4", "= 2.5"), ("(3+4)*2,5", "= 17.5"),
                  ("round(2.567, 1)", "= 2.6"), ("max(1,5,3)+min(2,9)", "= 7"), ("-3**2", "= -9"), ("1/3", "= 0.333333333333"),
                  # scritti come li dice una persona
                  ("20% di 135", "= 27"), ("il 22% di 1.250,50", "= 275.11"), ("12 x 13", "= 156"), ("3 x (4+5)", "= 27"), ("1/3 di 90", "= 30"), ("la metà di 45", "= 22.5"), ("doppio di 18", "= 36"),
                  ("1.250,50 € + 30 euro", "= 1280.5"), ("1.250.000 / 4", "= 312500"), ("100 + 20% di 50", "= 110"), ("0x10", "= 16"), ("1.25*4", "= 5")]:
    r = S.calcola(e); chk(f"calcola {e!r}", atteso in r, r)
for e in ["__import__('os').system('id')", "(1).__class__", "open('/etc/passwd')", "lambda: 1", "[x for x in range(9)]",
          "'a'*10**9", "9**9**9", "10**100000", "2**10000000", "fattoriale(100000)", "abs.__name__", "a+1", "True+1",
          "1/0", "sqrt(-1)", "log(0)", "", "x"*500, 
          "1+" * 150 + "1", "print(1)", "exec('1')", "pi=3", "2**0.5**1000000", "1e308*10", "sqrt(2)(3)"]:
    t = time.time(); r = S.calcola(e)
    chk(f"rifiutata/sicura: {e[:30]!r}", ("= " not in r or e in ("1e308*10",)) and time.time() - t < 1.5, r)
chk("overflow float non crasha", "non è un numero finito" in S.calcola("1e308*10") or "non valida" in S.calcola("1e308*10"), S.calcola("1e308*10"))

r = S.data_ora(); chk("data_ora Roma formato", "ore " in r and "Europe/Rome" in r, r)
for detto, conti in (({"espressione": "347 * 28"}, ["347 * 28"]), ({"espressioni": "[\"71.35 + 45 + 38.5\"]"}, ["71.35 + 45 + 38.5"]), ({"espressioni": ["2+2", "3*3"]}, ["2+2", "3*3"]), ({"calcolo": "20% di 135"}, ["20% di 135"])):
    chk(f"il conto scritto in un altro modo: {detto}", S.conti_chiesti(detto) == (conti, ""), S.conti_chiesti(detto))
r = S.conti_chiesti({"numero1": "48", "numero2": "22,5", "numero3": "126"})
chk("i numeri senza dire che farne: si dice che manca il conto, con la somma pronta", r[0] == [] and "Manca il conto" in r[1] and "48 + 22,5 + 126" in r[1], r)
chk("niente di niente: solo che manca", S.conti_chiesti({})[1].endswith("ai numeri.") and S.conti_chiesti(None)[0] == [], S.conti_chiesti({}))
chk("data_ora fuso Tokyo", "Asia/Tokyo" in S.data_ora("Asia/Tokyo"))
chk("data_ora fuso sbagliato: messaggio utile", "sconosciuto" in S.data_ora("Marte/Olympus"))
chk("data_ora fuso malevolo", "sconosciuto" in S.data_ora("../../etc/passwd"))

# meteo con servizio simulato (il vero servizio non e' raggiungibile da questo ambiente)
def finto(handler):
    orig = httpx.AsyncClient
    class C(orig):
        def __init__(self, *a, **k): super().__init__(*a, transport=httpx.MockTransport(handler), **{x: v for x, v in k.items() if x != "transport"})
    S.httpx.AsyncClient = C
    return orig
def h_ok(req):
    if "geocoding" in str(req.url):
        assert "name=Roma" in str(req.url)
        return httpx.Response(200, json={"results": [{"name": "Roma", "admin1": "Lazio", "country": "Italia", "latitude": 41.9, "longitude": 12.5}]})
    return httpx.Response(200, json={"current": {"temperature_2m": 21.4, "apparent_temperature": 20.1, "weather_code": 2, "wind_speed_10m": 9.5, "relative_humidity_2m": 55},
        "daily": {"time": ["2026-12-05", "2026-12-06"], "weather_code": [61, 0], "temperature_2m_max": [15.2, 17.0], "temperature_2m_min": [8.0, 7.1], "precipitation_probability_max": [70, None]}})
o = finto(h_ok); r = asyncio.run(S.meteo("Roma", 2)); S.httpx.AsyncClient = o
chk("meteo: riepilogo", "Roma, Lazio, Italia" in r and "parzialmente nuvoloso" in r and "21°C" in r and "pioggia debole" in r and "pioggia 70%" in r, r)
chk("meteo: giorno in italiano", "sabato 5 dicembre" in r, r)
o = finto(lambda req: httpx.Response(200, json={"results": []})); r = asyncio.run(S.meteo("Zzzzxx")); S.httpx.AsyncClient = o
chk("meteo: luogo sconosciuto", "Non trovo il luogo" in r, r)
o = finto(lambda req: httpx.Response(500)); r = asyncio.run(S.meteo("Roma")); S.httpx.AsyncClient = o
chk("meteo: servizio giu'", "non risponde" in r, r)
o = finto(lambda req: httpx.Response(200, json={"results": [{"name": "X", "latitude": 1, "longitude": 1}], "current": {}})); r = asyncio.run(S.meteo("X")); S.httpx.AsyncClient = o
chk("meteo: formato inatteso non crasha", "formato inatteso" in r, r)
chk("meteo: luogo vuoto", "Dimmi" in asyncio.run(S.meteo("  ")))
sys.exit(0 if ok else 1)
