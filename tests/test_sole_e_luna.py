"""Alba, tramonto e fasi della luna, confrontati con l'osservatorio navale americano (aa.usno.navy.mil, letto l'1/1/2027). Uso: python tests/test_sole_e_luna.py"""
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import comuni, sole_e_luna as L  # noqa: E402

male = 0


def chk(nome: str, vero: bool, visto="") -> None:
    global male
    male += not vero
    print("ok  " if vero else "FAIL", nome, "" if vero else str(visto)[:200])


def minuti(x: datetime, hhmm: str) -> float:
    return abs(x.hour * 60 + x.minute + x.second / 60 - int(hhmm[:2]) * 60 - int(hhmm[3:]))


for g, la, lo, su, giu in ((date(2027, 1, 1), 41.89, 12.48, "07:38", "16:49"), (date(2027, 6, 21), 45.46, 9.19, "05:35", "21:15"), (date(2027, 3, 27), 38.12, 13.36, "06:00", "18:25"), (date(2027, 3, 28), 38.12, 13.36, "06:58", "19:26"),
                           (date(2027, 10, 31), 40.35, 18.17, "06:15", "16:46"), (date(2027, 12, 8), 46.49, 11.35, "07:45", "16:27"), (date(2027, 7, 15), 39.22, 9.12, "06:09", "20:49")):
    a, b = L.sole(g, la, lo)
    chk(f"sole {g} a {la}", minuti(a, su) < 1.5 and minuti(b, giu) < 1.5, (a, b))
chk("al Polo d'inverno il sole non sorge", L.sole(date(2027, 12, 21), 80, 15) is None)
VERE = ((0, "2027-01-07 20:24"), (1, "2027-01-15 20:34"), (2, "2027-01-22 12:17"), (3, "2027-01-29 10:55"))
for (f, quando), (mia, t) in zip(VERE, L.fasi(datetime(2027, 1, 1, tzinfo=timezone.utc), 4)):
    chk(f"fase del {quando}", mia == f and abs(t - datetime.fromisoformat(quando + "+00:00")) < timedelta(minutes=2), (mia, t))

ORA = datetime(2027, 1, 1, 15, 0, tzinfo=L._ROMA)
for domanda, dentro in (("A che ora tramonta il sole a Bari?", "Oggi a Bari il sole tramonta alle **16:34**"), ("alba e tramonto a Genova il 21 giugno", "tramonto alle **21:12**"), ("a che ora fa buio", "a Palermo **16:57**"), ("orario tramonto Palermo", "**16:57**"),
                        ("quante ore di luce ci sono oggi a Milano", "8 ore e 47 minuti"), ("che luna c'è stasera", "calante, una falce"), ("quando è luna piena", "Venerdì 22 gennaio"), ("luna piena di agosto", "17 agosto"), ("fasi lunari di gennaio", "ultimo quarto")):
    chk(domanda, dentro in L.risposta(domanda, ORA), L.risposta(domanda, ORA))
for domanda in ("alba", "tramonto", "a che ora sorge il sole a Parigi", "luna piena significato", "disegna la luna", "alba chiara", "luna di miele", "una poesia sul tramonto", "quando è luna piena mi sento strano", "foto del tramonto", "crema per il sole",
                "a che ora tramonta il sole a Livo", "tramonto dell'impero romano", "luna park", "quando scende il sole si balla", "", "luna\npiena"):
    chk(f"{domanda!r}: tace", not L.risposta(domanda, ORA), L.risposta(domanda, ORA))

for domanda, dentro in (("quanti abitanti ha Torino?", "856.087"), ("sestriere quanti abitanti", "880"), ("abitanti di Reggio Emilia", "Reggio nell'Emilia"), ("CAP di Lecce", "73100"), ("cap Cortina d'Ampezzo", "32043"), ("cap di bologna", "da 40121 a 40141"),
                        ("a che altitudine è Livigno", "1.816 metri"), ("quanto dista Roma da Milano in linea d'aria", "km")):
    chk(domanda, dentro in comuni.risposta(domanda), comuni.risposta(domanda))
for domanda in ("quanti abitanti ha Livo", "quanti abitanti ha Parigi", "quanti abitanti ha la Lombardia", "cap della gamba", "tappo cap", "cap", "quanti km da napoli a bari", "popolazione mondiale", "quanto dista Roma da Milano", "quanti metri è un miglio"):
    chk(f"{domanda}: tace", not comuni.risposta(domanda), comuni.risposta(domanda))
chk("nessun comune è fuori dall'Italia", all(35 < float(r.split(";")[2]) < 47.2 and 6.5 < float(r.split(";")[3]) < 18.6 for v in comuni._righe().values() for r in v))
chk("quante righe", len({r for v in comuni._righe().values() for r in v}) == 7896)

print("tutto ok" if not male else f"{male} non vanno")
sys.exit(bool(male))
