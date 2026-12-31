"""Eventi per il calendario (.ics), contatti per la rubrica (.vcf), CSV e il nome vero dei file da scaricare. Senza AI e senza dati veri."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app import ai_router, documenti, file_per_app as F, media, nella_cartella, rotte_media

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def steso(dati: bytes) -> str:
    return dati.decode("utf-8").replace("\r\n ", "")


def no(righe, che=F.calendario) -> str:
    try:
        che(righe)
        return ""
    except ValueError as e:
        return str(e)


T = ["Titolo", "Data", "Inizio", "Fine", "Luogo", "Note", "Ripeti", "Avviso"]
# --- calendario
c = steso(F.calendario([T, ["Chitarra", "12/01/2027", "18:30", "19:30", "Via Roma 4, Terni", "Plettro; spartito", "ogni martedì e giovedì fino al 30/06/2027", "1 ora prima"]], "Impegni"))
chk("evento con ora, luogo e note", "DTSTART:20270112T183000" in c and "DTEND:20270112T193000" in c and "LOCATION:Via Roma 4\\, Terni" in c and "DESCRIPTION:Plettro\\; spartito" in c, c)
chk("si ripete fino a un giorno, con l'avviso", "RRULE:FREQ=WEEKLY;BYDAY=TU,TH;UNTIL=20270630T235959" in c and "TRIGGER:-PT1H" in c, c)
c = steso(F.calendario([T, ["Notte", "2027-01-15", "22.00", "06.00"]]))
chk("un turno di notte finisce il giorno dopo", "DTSTART:20270115T220000" in c and "DTEND:20270116T060000" in c, c)
c = steso(F.calendario([["Cosa", "Quando"], ["Ferie", "1 agosto 2027"]]))
chk("senza ora vale tutto il giorno", "DTSTART;VALUE=DATE:20270801" in c and "DTEND;VALUE=DATE:20270802" in c, c)
c = steso(F.calendario([["Evento", "Data", "Orario"], ["Partita", "10/01/2027", "15:00-16:45"], ["Cena", "10/01/2027", "dalle 20 alle 23"]]))
chk("«15:00-16:45» e «dalle 20 alle 23»", all(x in c for x in ("T150000", "T164500", "T200000", "T230000")), c)
c = steso(F.calendario([T, ["Corso", "12/01/2027", "18:00", "", "", "", "ogni lunedì"]]))
chk("«ogni lunedì» che parte di martedì comincia dal lunedì dopo", "DTSTART:20270118T180000" in c and "DTEND:20270118T190000" in c, c)
for detto, regola in (("ogni settimana", "FREQ=WEEKLY"), ("ogni 2 settimane", "FREQ=WEEKLY;INTERVAL=2"), ("ogni mese per 10 volte", "FREQ=MONTHLY;COUNT=10"), ("ogni anno", "FREQ=YEARLY"), ("ogni giorno", "FREQ=DAILY"),
                      ("dal lunedì al venerdì", "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR")):
    c = steso(F.calendario([T, ["X", "11/01/2027", "9:00", "", "", "", detto]]))
    chk(f"«{detto}»", f"RRULE:{regola}\r\n" in c, c)
chk("«no» non si ripete", "RRULE" not in steso(F.calendario([T, ["X", "11/01/2027", "9:00", "", "", "", "no"]])))
chk("una data che non si capisce si dice, non si inventa", "domani" in no([T, ["X", "domani"]]) and "31/02/2027" in no([T, ["X", "31/02/2027"]]))
chk("un'ora sbagliata si dice", "dopo cena" in no([T, ["X", "11/01/2027", "dopo cena"]]))
chk("manca la colonna della data", "«Data»" in no([["Titolo", "Ora"], ["X", "9"]]))
chk("finisce prima di cominciare", "prima di cominciare" in no([["Titolo", "Data", "Data fine"], ["X", "11/01/2027", "10/01/2027"]]))
lungo = F.calendario([T, ["È così " * 30, "11/01/2027"]])
chk("righe corte, e mai a meta' di una lettera", all(len(r) <= 75 for r in lungo.split(b"\r\n")) and "È così " * 29 in steso(lungo))

# --- contatti
v = steso(F.contatti([["Nome e cognome", "Cellulare", "Email", "Compleanno"], ["Anna Verdolini", "+39 333 123 4567", "anna@esempio.it", "3 marzo 1980"], ["Bruno Prova", "0744 123456 / 333 1111111", "", "-"]]))
chk("contatti: due schede", v.count("BEGIN:VCARD") == 2 and "FN:Anna Verdolini" in v and "TEL;TYPE=CELL:+393331234567" in v and "BDAY:1980-03-03" in v, v)
chk("due numeri nella stessa casella", "0744123456" in v and "3331111111" in v, v)
chk("nome e cognome separati", "N:Verdolini;Anna;;;" in steso(F.contatti([["Nome", "Cognome", "Telefono"], ["Anna", "Verdolini", "333 1234567"]])))
chk("un numero finto non entra in rubrica", "non è un numero" in no([["Nome", "Telefono"], ["Anna", "333 XXXXXXX"]], F.contatti) and "non è un indirizzo" in no([["Nome", "Email"], ["Anna", "anna at esempio"]], F.contatti))
chk("«[numero]» resta vuoto", "TEL" not in steso(F.contatti([["Nome", "Telefono"], ["Anna", "[numero]"]])))


# --- come arriva dall'AI
def chiama(argomenti: dict, detto: str) -> tuple[dict, str]:
    stato = {"messages": [], "username": "prova.app", "prefs": {}, "user_message": detto, "chiesto": detto, "media": [], "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps(argomenti)}}))
    return stato, stato["messages"][-1]["content"]


def file_di(stato: dict) -> tuple[str, bytes]:
    return media.ottieni_media(stato["media"][0].rsplit("/", 1)[-1])


for formato in ("calendario", "ics"):
    s, e = chiama({"formato": formato, "titolo": "Allenamenti", "tabella": [["Titolo", "Data", "Inizio"], ["Allenamento", "11/01/2027", "18:00"], ["Allenamento", "13/01/2027", "18:00"]]}, "fammi un file per il calendario con gli allenamenti")
    chk(f"«{formato}» dall'AI", s["media"] and s["media"][0].endswith(".ics") and file_di(s)[1].count(b"BEGIN:VEVENT") == 2, e)
chk("il pulsante ha il nome del file", "[📎 Allenamenti.ics](" in ai_router._chiudi(s, "Ecco.")["reply"], ai_router._chiudi(s, "Ecco.")["reply"])
s, e = chiama({"formato": "contatti", "titolo": "Squadra", "fogli": [{"nome": "Squadra", "righe": [["Nome", "Telefono"], ["Anna Verdolini", "333 1234567"]]}]}, "mettimi questi contatti in un file per la rubrica")
chk("contatti scritti come «fogli»", s["media"] and s["media"][0].endswith(".vcf"), e)
s, e = chiama({"formato": "calendario", "titolo": "Turni", "tabella": [["Titolo", "Data"], ["Turno", "lunedì"]]}, "fammi un file per il calendario coi turni")
chk("una data senza giorno torna indietro all'AI", not s["media"] and "12/01/2027" in e, e)
PREZZI = [{"nome": "Prezzi", "righe": [["Nome", "Prezzo"], ["Pane; integrale", 1.5], ["Latte", 2]]}]
s, e = chiama({"formato": "excel", "titolo": "Prezzi", "fogli": PREZZI}, "fammi un csv con pane integrale 1,50 e latte 2")
chk("chiede un CSV e l'AI sceglie Excel: nasce un CSV", s["media"] and s["media"][0].endswith(".csv") and file_di(s)[1].decode("utf-8-sig").startswith("Nome;Prezzo\r\n\"Pane; integrale\""), e)
s, e = chiama({"formato": "excel", "titolo": "Prezzi", "fogli": PREZZI}, "leggi il csv dei prezzi e fammi un excel")
chk("dal CSV a Excel resta Excel", s["media"] and s["media"][0].endswith(".xlsx"), e)
chk("i decimali all'italiana: «3.5» in Excel diventa una data", F.csv([["pane", 3.5], ["x", 40], ["y", "v1.2"]]).decode("utf-8-sig") == "pane;3,5\r\nx;40\r\ny;v1.2\r\n" and "3.5" in F.csv([["pane", 3.5]], ",").decode())
chk("e lo dice", "doppio clic" in e or "doppio clic" in chiama({"formato": "csv", "titolo": "Prezzi", "fogli": PREZZI}, "fammi un csv con pane integrale 1,50 e latte 2")[1])
chk("la virgola se la chiede", documenti.separatore("un csv separato da virgole") == "," and documenti.separatore("un csv col punto e virgola") == ";" and documenti.separatore("un csv") == ";")

# --- i nomi
N = nella_cartella.da_scaricare
chk("il file si scarica col suo nome", N("fammi il contratto", "Contratto di affitto", "docx") == "Contratto di affitto.docx" and N("", "Preventivo [bozza] (v2)", "pdf") == "Preventivo bozza v2.pdf", N("", "Preventivo [bozza] (v2)", "pdf"))
chk("senza titolo resta l'etichetta di prima", N("fammi un pdf", "", "pdf") == "" and N("", None, "docx") == "" and N("", ["x"], "docx") == "")
C = rotte_media._col_nome
chk("il server accetta solo l'estensione vera", C("abc.docx", "Contratto.docx") == "Contratto.docx" and C("abc.docx", "virus.exe") == "" and C("abc.pdf", 'a"\r\nX: y.pdf') == "aX y.pdf" and C("abc.pdf", ".pdf") == "" and C("abc.pdf", "") == "")
chk("calendario e rubrica si scaricano, non si aprono in pagina", media.tipo_sicuro("text/calendar") == ("text/calendar; charset=utf-8", False) and media.tipo_sicuro("text/html")[0] == "application/octet-stream")

prima = time.process_time()
for t in ("ogni " * 4000, "1" * 20000, "lun" * 7000, "dalle " * 4000, "12/" * 7000):
    no([T, [t, t, t, t, t, t, t, t]]); no([T, ["x", "11/01/2027", t]]); no([T, ["x", "11/01/2027", "9:00", "", "", "", t, t]]); no([["Nome", "Telefono", "Email"], ["x", t, t]], F.contatti); N(t, t, "pdf"); documenti.separatore(t)
chk("i testi enormi non rallentano", time.process_time() - prima < 5, time.process_time() - prima)

print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
