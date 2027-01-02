"""Date, orari e cookie nei moduli dei siti (24/12/2026).

Provando Jack con un'AI vera un tavolo per «il 9 gennaio» non si riusciva a prenotare: il campo non capiva «9 gennaio», e «09/01/2026» era gia' passato.
Qui: le parole (senza browser) e la pagina vera (Chrome senza finestra, se c'e'), col codice che Jack ci fa girare dentro."""
import asyncio
import datetime
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.setdefault("JACK_PC_DATI", tempfile.mkdtemp())
from app import avvisi, date_campo as d, passi_pc, pc_pagina

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


OGGI = datetime.date(2026, 12, 24)
DAL, AL = "2026-12-24", "2027-12-31"

# ---- lo stesso giorno, detto in tanti modi e in tante lingue
for t in ("9 gennaio", "il 9 gennaio", "9 di gennaio", "9/1", "9.1.", "09/01/2027", "9-1-2027", "9.1.2027", "9 1 2027", "2027-01-09", "2027/1/9", "9/1/27", "sabato 9 gennaio 2027", "9 gennaio alle 20:30",
          "alle 20.30 del 9/1", "January 9", "Jan 9, 2027", "9th of January", "9. Januar", "9 janvier", "9 de enero de 2027", "9 de janeiro", "9 januari", "9 stycznia", "9. ledna", "9 января", "9 січня",
          "9 ianuarie", "9 Ocak", "9. tammikuuta", "9 Ιανουαρίου", "9 يناير", "9 בינואר", "2027年1月9日", "1月9日", "1월 9일"):
    ver(d.giorno(t, DAL, AL, OGGI)[0] == datetime.date(2027, 1, 9), f"«{t}» e' il 9 gennaio 2027", d.giorno(t, DAL, AL, OGGI))
for t, g in (("1º maggio", (2027, 5, 1)), ("3 luglio", (2027, 7, 3)), ("3 giugno", (2027, 6, 3)), ("5 marzo", (2027, 3, 5)), ("5 maggio", (2027, 5, 5)), ("3 lipca", (2027, 7, 3)), ("3 listopada", (2027, 11, 3)), ("9 août", (2027, 8, 9)),
             ("25 dicembre", (2026, 12, 25)), ("24/12", (2026, 12, 24)), ("12/24/2026", (2026, 12, 24)), ("domani", (2026, 12, 25)), ("dopodomani", (2026, 12, 26)), ("tomorrow", (2026, 12, 25)), ("sabato", (2026, 12, 26))):
    ver(d.giorno(t, DAL, AL, OGGI)[0] == datetime.date(*g), f"«{t}» e' il {g[2]}/{g[1]}/{g[0]}", d.giorno(t, DAL, AL, OGGI))
ver("prossimo: 09/01/2027" in d.giorno("9 gennaio", DAL, "", OGGI)[1], "senza anno dice quale ha preso")
g, nota = d.giorno("09/01/2026", DAL, "", OGGI)
ver(g == datetime.date(2027, 1, 9) and "gia' passato" in nota and "09/01/2027" in nota, "un anno gia' passato che il campo non accetta: quello che viene, e lo dice", (g, nota))
ver(d.giorno("09/01/2026", "", "", OGGI)[0] == datetime.date(2026, 1, 9), "se il campo accetta il passato (una nascita, una fattura) resta com'e' scritto")
ver(d.giorno("12/5/78", "", "2026-12-24", OGGI)[0] == datetime.date(1978, 5, 12), "una nascita con l'anno di due cifre")
g, nota = d.giorno("09/01/2026", DAL, "2026-12-31", OGGI)
ver(g is None and "dal 24/12/2026 al 31/12/2026" in nota and "Non ho scritto niente" in nota, "fuori dai limiti non scrive niente, e dice quali sono", nota)
ver(d.giorno("5 giugno 2030", DAL, AL, OGGI)[0] is None, "un anno detto per il futuro non si cambia")
for t in ("boh", "31/2/2027", "45/99", "", "20 30", "presto"):
    ver(d.giorno(t, DAL, AL, OGGI)[0] is None, f"«{t}» non e' un giorno", d.giorno(t, DAL, AL, OGGI))
for t, o in (("20:30", "20:30"), ("20.30", "20:30"), ("8:30 pm", "20:30"), ("8 PM", "20:00"), ("ore 20", "20:00"), ("alle 20", "20:00"), ("20h30", "20:30"), ("20h", "20:00"), ("12 am", "00:00"), ("12:15 am", "00:15"),
             ("alle 8 di sera", "20:00"), ("8 di mattina", "08:00"), ("8 Uhr abends", "20:00"), ("3 del pomeriggio", "15:00"), ("09/01/2027 20:30", "20:30"), ("25:00", None), ("boh", None)):
    ver(d.orario(t) == o, f"«{t}» -> {o}", d.orario(t))
ver(pc_pagina.per_il_campo("datetime-local", "9/1/2027 alle 20:30", "", "") == ("2027-01-09T20:30", ""), "data e ora insieme")
ver(pc_pagina.per_il_campo("time", "18:00", "19:00", "22:30")[0] is None, "un orario fuori dai limiti non si scrive")
ver(pc_pagina.per_il_campo("month", "marzo 2027")[0] == "2027-03" and pc_pagina.per_il_campo("month", "03/2027")[0] == "2027-03", "un mese")
ver(pc_pagina.per_il_campo("range", "3,5")[0] == "3.5" and pc_pagina.per_il_campo("color", "rosso")[0] is None, "cursori e colori come prima")

# ---- piu' gesti di fila: la nota facoltativa vuota non rimanda indietro tutto
fatti = []


async def uno(_stato, nome, a):
    fatti.append((nome, a.get("nome")))
    return "(CONTROLLO: fatto.)"


testo = asyncio.run(passi_pc.esegui({}, {"dove": "browser", "passi": [{"fai": "scrivi", "nome": "Nome", "testo": "Mario Verdolini"}, {"fai": "scrivi", "nome": "Note", "testo": ""},
                                                                      {"fai": "clicca", "nome": "Prenota"}]}, uno))
ver([n for _s, n in fatti] == ["Nome", "Prenota"], "il campo vuoto si salta e gli altri si fanno", (fatti, testo[:300]))
ver(passi_pc._niente_da_scrivere({"fai": "scrivi", "nome": "Note", "testo": ""}) and not passi_pc._niente_da_scrivere({"fai": "scrivi", "nome": "Cerca", "testo": "", "sostituisci": True})
    and not passi_pc._niente_da_scrivere({"fai": "scrivi", "nome": "Cerca", "testo": "", "invio": True}) and not passi_pc._niente_da_scrivere({"fai": "clicca", "nome": "Note"}),
    "svuotare un campo o premere Invio resta un gesto")

# ---- la pagina vera
PAGINA = """<!doctype html><html lang="it"><head><meta charset="utf-8"><title>Prova</title></head><body>
<form onsubmit="return false"><label>Giorno <input type="date" id="g" min="2026-12-24" required></label> <label>Ora <input type="time" id="o" min="19:00" max="22:30"></label>
<label>Persone <input type="number" id="p" min="1" max="8" value="12"></label><label>Mail <input type="email" id="m" value="boh"></label> <label>Nascita <input type="date" id="n" max="2026-12-24"></label><button>Prenota</button></form>
<div id="avviso" style="position:fixed;bottom:0;left:0;right:0;background:#eee;padding:20px">@FRASE@ <button onclick="this.parentElement.remove();window.scelto='si'">@SI@</button> <button onclick="this.parentElement.remove();window.scelto='no'">@NO@</button></div>
<pre id="esito-prove"></pre><script>
(async () => { const r = {}; try {
  r.cookie = @COOKIE@; r.scelto = window.scelto; r.via = @VIA@;
  r.elementi = @ELEMENTI@;
  g.focus(); r.campo = @CAMPO@; r.messo = @IMPOSTA@; r.valido = g.checkValidity();
  g.value = "2026-01-09"; document.querySelector("form").requestSubmit(); r.dopo = @ELEMENTI@;
} catch (e) { r.errore = String(e && e.stack || e); }
document.getElementById("esito-prove").textContent = JSON.stringify(r); })();</script></body></html>"""


def nella_pagina(frase: str, si: str, no: str) -> dict | None:
    from pagina_vera import trova_browser
    browser = trova_browser()
    if not browser:
        return None
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-date-"))
    p = PAGINA
    for k, v in {"@COOKIE@": pc_pagina.chiama("cookie"), "@VIA@": pc_pagina.chiama("cookieVia"), "@ELEMENTI@": pc_pagina.chiama("elementi", {"cerca": ""}), "@CAMPO@": pc_pagina.chiama("campo"),
                 "@IMPOSTA@": pc_pagina.chiama("imposta", "2027-01-09"), "@FRASE@": frase, "@SI@": si, "@NO@": no}.items():
        p = p.replace(k, v)
    try:
        (cartella / "p.html").write_text(p, encoding="utf-8")
        r = subprocess.run([browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking", "--disable-component-update",
                            "--lang=en-US", "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={cartella / 'profilo'}", "--window-size=1280,900", "--virtual-time-budget=4000", "--dump-dom",
                            (cartella / "p.html").as_uri()], capture_output=True, timeout=90)
        trovato = re.search(r'<pre id="esito-prove">(.*?)</pre>', r.stdout.decode("utf-8", "replace"), re.S)
        return json.loads(html.unescape(trovato[1])) if trovato and trovato[1] else {}
    except (subprocess.TimeoutExpired, OSError):
        return None
    finally:
        shutil.rmtree(cartella, ignore_errors=True)


r = nella_pagina("Usiamo i cookie per le statistiche.", "Accetta tutti", "Solo i necessari")
if r is None:
    print("SALTATA la pagina vera: qui non c'e' un browser")
else:
    voci = {e["n"].split(" ")[0]: e for e in (r.get("elementi") or {}).get("elementi") or []} if isinstance(r.get("elementi"), dict) else {e["n"].split(" ")[0]: e for e in r.get("elementi") or []}
    dopo = {e["n"].split(" ")[0]: e for e in ((r.get("dopo") or {}).get("elementi") if isinstance(r.get("dopo"), dict) else r.get("dopo")) or []}
    ver("errore" not in r and voci, "il codice nella pagina gira", str(r)[:600])
    ver(r.get("cookie") == "Solo i necessari" and r.get("scelto") == "no" and r.get("via"), "ai cookie risponde di no", str(r)[:200])
    ver("una data dal 24/12/2026" in voci.get("Giorno", {}).get("s", "") and "obbligatorio" in voci["Giorno"]["s"], "l'elenco dice che ci va una data, e da quando", voci.get("Giorno"))
    ver("un orario dalle 19:00 alle 22:30" in voci.get("Ora", {}).get("s", ""), "e l'orario coi suoi limiti", voci.get("Ora"))
    ver((r.get("campo") or {}).get("tipo") == "date" and r["campo"].get("dal") == "2026-12-24", "il campo dice i suoi limiti", r.get("campo"))
    ver(r.get("messo") == "2027-01-09" and r.get("valido"), "la data messa e' quella buona", (r.get("messo"), r.get("valido")))
    ver("da correggere: dev'essere dal 24/12/2026 in poi" in dopo.get("Giorno", {}).get("s", ""), "una data sbagliata si dice in italiano, non «Value must be 12/24/2026 or later»", dopo.get("Giorno"))
    ver("al massimo 8" in dopo.get("Persone", {}).get("s", ""), "e un numero troppo grande", dopo.get("Persone"))
    ver(pc_pagina.nome_pulito(f"Giorno ({voci['Giorno']['s']})") == "Giorno", "il nome si ritrova anche copiato con lo stato accanto", pc_pagina.nome_pulito(f"Giorno ({voci['Giorno']['s']})"))
    if os.environ.get("JACK_TUTTE") or os.environ.get("CI"):
        for frase, si, no in (("Wir verwenden Cookies.", "Alle akzeptieren", "Alle ablehnen"), ("Nous utilisons des cookies.", "Tout accepter", "Tout refuser"), ("Мы используем файлы cookie.", "Принять все", "Отклонить все"),
                              ("当サイトはクッキーを使用します。", "すべて許可", "すべて拒否"), ("نستخدم ملفات تعريف الارتباط.", "قبول الكل", "رفض الكل")):
            r = nella_pagina(frase, si, no) or {}
            ver(r.get("cookie") == no and r.get("scelto") == "no", f"cookie: «{no}»", str(r)[:160])
    r = nella_pagina("Usiamo i cookie per le statistiche.", "Accetta tutti", "Preferenze") or {}
    ver(r.get("cookie") == "" and not r.get("scelto"), "se un «no» non c'e' non tocca niente, e mai «Accetta»", str(r)[:160])

# parole che cominciano come un mese, e date dette contando da oggi
O = datetime.date(2026, 12, 25)
for testo, giusto in (("settimana 3", None), ("3 settimane", None), ("il prossimo 3", None), ("studio 3", None), ("tema 3", None), ("marca 5", None), ("maglia 10", None), ("genere 2", None), ("sala 3", None), ("prosa 4", None),
                      ("tra 3 settimane", "2027-01-15"), ("fra una settimana", "2027-01-01"), ("in two weeks", "2027-01-08"), ("dans 10 jours", "2027-01-04"), ("tra due mesi", "2027-02-25"), ("in 6 Monaten", "2027-06-25"),
                      ("martedì 5", "2027-01-05"), ("Tuesday 5th", "2027-01-05"), ("mardi 5", "2027-01-05"), ("martes 5", "2027-01-05"), ("lunedì 5", None), ("martedì", "2026-12-29"), ("venerdì 18:30", "2027-01-01"),
                      ("sabato alle 20", "2026-12-26"), ("martedì 5 gennaio", "2027-01-05"), ("martedì 5/1", "2027-01-05"),
                      ("3 sett", "2027-09-03"), ("sept 3", "2027-09-03"), ("3 setembre", "2027-09-03"), ("2 genaio", "2027-01-02"), ("4 febraio", "2027-02-04"), ("7 novenbre", "2027-11-07"), ("5 marca", "2027-03-05"),
                      ("5 de março", "2027-03-05"), ("5 sty", "2027-01-05"), ("5 cze", "2027-06-05"), ("5 sie", "2027-08-05"), ("5. Mrz", "2027-03-05"), ("5 mrt", "2027-03-05"), ("12 września", "2027-09-12"), ("3 października", "2027-10-03"),
                      ("5 août", "2027-08-05"), ("5 márciusa", "2027-03-05"), ("5 μαρτίου", "2027-03-05"), ("5 марта", "2027-03-05"), ("5 setembre", "2027-09-05"), ("5 desember", "2027-12-05"), ("May 5", "2027-05-05"), ("5 ağustos", "2027-08-05")):
    g, detto = d.giorno(testo, "", "", O)
    ver((g.isoformat() if g else None) == giusto, f"«{testo}» → {giusto or 'non e una data'}", (g, detto))
ver(d.giorno("tra un mese", "", "", datetime.date(2027, 1, 31))[0] == datetime.date(2027, 2, 28), "un mese dopo il 31 gennaio e' il 28 febbraio")
ver(all(d._che_mese(n) == i for i, nomi in enumerate(d._INTERI, 1) for n in nomi), "ogni nome intero e' il suo mese", [(n, i, d._che_mese(n)) for i, nomi in enumerate(d._INTERI, 1) for n in nomi if d._che_mese(n) != i])
ver(d._giorni("3 settimane 12", None) == [], "senza sapere che giorno e' oggi non si rompe")
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
