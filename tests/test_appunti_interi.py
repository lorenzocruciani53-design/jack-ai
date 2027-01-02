"""«I dati li ho buttati giù in «appunti assemblea»»: nel documento c'e' dentro tutto? (app/appunti_interi.py, 26/12/2026) Dati inventati.

    python tests/test_appunti_interi.py
"""
from casa_finta import SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import time

from app import appunti_interi as I

CHIESTO = ("Mi prepari in Word la convocazione dell'assemblea di condominio? I dati li ho buttati giù in «appunti assemblea», che sta sul desktop: mettili in bella forma, che la devo appendere nell'androne, e salva il documento "
           "nei Documenti.")
APPUNTI = ("assemblea condominio via dei Glicini 22\n\nprima conv. giovedì 21 gennaio 2027 ore 7.00 (tanto non viene nessuno)\nseconda conv. venerdì 22 gennaio 2027 ore 18.30\ndove: sala parrocchiale, via del Pozzo 3\n\n"
           "da discutere\n- consuntivo 2026\n- preventivo 2027\n- ascensore: scegliere fra le tre ditte\n- infiltrazioni nei box\n- varie\n\nchi non può venire può fare la delega\nfirma: l'amministratore, Ugo Danieli\n\n"
           "PER ME: Serra è indietro di tre rate, ricordarsi di chiamarlo ma NON scriverlo nel foglio!!\n")
CORPO = ("Ogni condomino è convocato all'assemblea che si terrà in prima convocazione giovedì 21 gennaio 2027 alle ore 7.00 e in seconda convocazione venerdì 22 gennaio 2027 alle ore 18.30, presso la sala parrocchiale, via del Pozzo 3.\n"
         "Ordine del giorno:\n- Consuntivo 2026\n- Preventivo 2027\n- Ascensore: scelta fra le tre ditte\n- Infiltrazioni nei box\n- Varie ed eventuali\nChi non può partecipare può conferire delega a un altro condomino.")
INTERO = "Condominio di via dei Glicini 22\n" + CORPO + "\nL'amministratore\nUgo Danieli"


def fuori(testo, documento, forte=True):
    return [r for r, _m in I.righe_fuori(testo, documento, forte)]


# ---- 1. il caso vero della prova
ver(fuori(APPUNTI, CORPO) == ["assemblea condominio via dei Glicini 22", "firma: l'amministratore, Ugo Danieli"], "mancano la via e la firma, e nient'altro", I.righe_fuori(APPUNTI, CORPO))
ver(fuori(APPUNTI, INTERO) == [], "c'e' tutto", I.righe_fuori(APPUNTI, INTERO))
ver(not any("Serra" in r or "tre rate" in r for r in fuori(APPUNTI, CORPO)), "quello che era solo per lui non si reclama")

ver(I._E_LA_REGOLA.match("accordo il melograno.docx") and I._E_LA_REGOLA.match("il regolamento.pdf") and not I._E_LA_REGOLA.match("appunti accordo.txt") and not I._E_LA_REGOLA.match("verbale.txt"), "l'accordo dice come si conta: non sono appunti da copiare")
ver("bozz" not in I._BOZZE_NO.sub(" ", "conta le traduzioni, ma le bozze non contarle") and "bozz" in I._BOZZE_NO.sub(" ", "metti in bella la bozza del verbale"), "«le bozze non contarle» non è una bozza da mettere in bella")

# ---- 2. scritto in un altro modo e' lo stesso
for documento, perche in ((INTERO.replace("21 gennaio 2027 alle ore 7.00", "21/01/2027 alle 7").replace("ore 18.30", "ore 18:30"), "le ore e le date in cifre"),
                          (INTERO.replace("Ugo Danieli", "Danieli U."), "solo il cognome"), (INTERO.replace("via dei Glicini 22", "Via Glicini, n. 22"), "la via scritta meglio"),
                          (INTERO.upper(), "tutto maiuscolo"), (INTERO.replace("delega", "deleghe scritte"), "un'altra forma della parola")):
    ver(fuori(APPUNTI, documento) == [], f"e' lo stesso: {perche}", I.righe_fuori(APPUNTI, documento))
ver(fuori(APPUNTI, INTERO.replace(" alle ore 18.30", "")) == ["seconda conv. venerdì 22 gennaio 2027 ore 18.30"], "manca un'ora", fuori(APPUNTI, INTERO.replace(" alle ore 18.30", "")))
ver(fuori(APPUNTI, INTERO.replace("- Infiltrazioni nei box\n", "")) == ["- infiltrazioni nei box"], "manca un punto dell'ordine del giorno")
ver(fuori(APPUNTI, INTERO.replace("\nChi non può partecipare può conferire delega a un altro condomino.", "")) == ["chi non può venire può fare la delega"], "manca la delega")

# ---- 3. altri appunti
GITA = "gita Lago di Verdolino sab 13 marzo\npartenza ore 7.15 da piazza Olmo\ncosto 32 euro, pranzo escluso\nprenotare da Carla Bruni 333 1234567 o carla@gita-verdolini.test\nportare scarpe comode\nchiedere a Piero se viene col pulmino\nmettere anche la mappa?"
AVVISO = "Gita al Lago di Verdolino, sabato 13 marzo. Partenza alle 7:15 da Piazza Olmo. Quota: € 32,00 (pranzo escluso). Per prenotare: Carla Bruni, tel. 333-1234567, carla@gita-verdolini.test. Si consigliano scarpe comode."
ver(fuori(GITA, AVVISO) == [], "l'avviso della gita e' completo: prezzo, telefono e posta scritti in un altro modo", I.righe_fuori(GITA, AVVISO))
ver(fuori(GITA, AVVISO.replace("tel. 333-1234567, ", "")) == ["prenotare da Carla Bruni 333 1234567 o carla@gita-verdolini.test"], "manca il telefono")
ver(fuori(GITA, AVVISO.replace(" Quota: € 32,00 (pranzo escluso).", "")) == ["costo 32 euro, pranzo escluso"], "manca il prezzo")
ver(not any("Piero" in r or "mappa" in r for r in fuori(GITA, "Gita al Lago di Verdolino, sabato 13 marzo, partenza alle 7:15 da Piazza Olmo. Scarpe comode.")), "le cose da fare e i dubbi suoi non si reclamano")
INGLESE = "Village fair, Saturday 13 March\nopens 10.30 at Elm Square\nstalls: honey, pottery, books\ncontact Rose Tanner 07700 900123"
ver(fuori(INGLESE, "Village Fair - Saturday 13 March. Doors open at 10:30 am in Elm Square. Honey, pottery and books.") == ["contact Rose Tanner 07700 900123"], "in inglese", I.righe_fuori(INGLESE, "Village Fair - Saturday 13 March. Doors open at 10:30 am in Elm Square. Honey, pottery and books."))
TEDESCO = "Mieterversammlung am Donnerstag 21. Januar\nBeginn um 18.30 Uhr im Gemeindesaal\nThemen: Aufzug, Heizung, Fahrradkeller\nUnterschrift der Verwaltung: Jonas Weber"
ver(fuori(TEDESCO, "Einladung zur Mieterversammlung am Donnerstag, dem 21. Januar, um 18:30 Uhr im Gemeindesaal. Es geht um den Aufzug, die Heizung und den Fahrradkeller. Die Verwaltung, Jonas Weber") == [], "in tedesco ogni cosa ha la maiuscola: non sono nomi")

# ---- 4. quando non si dice niente
ver(fuori(APPUNTI, "Il gatto della vicina dorme sul davanzale da questa mattina, e non ha nessuna intenzione di scendere.") == [], "un altro documento: non c'entra")
ver(fuori(APPUNTI, CORPO.split("Ordine")[0], forte=False) == [], "ne viene solo una parte, e non ha detto che erano gli appunti")
ver(fuori(APPUNTI, "Convocation: Thursday 21 January 2027 at 7:00 am, second call Friday 22 January 2027 at 6:30 pm, parish hall, via del Pozzo 3, condominium of via dei Glicini 22. The administrator, Ugo Danieli") == [], "tradotta: contano i nomi e i numeri",
    I.righe_fuori(APPUNTI, "Convocation: Thursday 21 January 2027 at 7:00 am, second call Friday 22 January 2027 at 6:30 pm, parish hall, via del Pozzo 3, condominium of via dei Glicini 22. The administrator, Ugo Danieli"))
for strano in ("", "a", "\n\n\n", "1 | 2 | 3\n4 | 5 | 6\n7 | 8 | 9", "x " * 5000):
    ver(I.righe_fuori(strano, CORPO) == [] and I.righe_fuori(APPUNTI, strano) == [], f"«{strano[:12]!r}»: niente")


# ---- 5. tutta la richiesta, col computer finto
def convoca(testo):
    return [("crea_file", {"formato": "word", "titolo": "Convocazione assemblea", "sezioni": [{"testo": testo}]})]


def sul_desktop(testo=APPUNTI):
    pulita()
    (SC / "appunti assemblea.txt").write_text(testo, encoding="utf-8")


LEGGI = [("pc_file_leggi", {"azione": "leggi", "cartella": "Desktop", "file": ["appunti assemblea.txt"]})]
def risultati(volte):
    return [str(m["content"]) for m in volte[-1] if m["role"] == "tool"]


sul_desktop()
r, v = jack(CHIESTO, LEGGI, convoca(CORPO), convoca(INTERO), "La convocazione è pronta nei Documenti.")
fermi = [x for x in risultati(v) if x.startswith("NON SCRITTO")]
ver(len(fermi) == 1 and "«assemblea condominio via dei Glicini 22»" in fermi[0] and "«firma: l'amministratore, Ugo Danieli»" in fermi[0] and "Serra" not in fermi[0], "si ferma prima di scriverlo, e dice quali righe", fermi)
ver("Attenzione" not in r["reply"], "poi c'e' tutto: niente da aggiungere", r["reply"][:300])
sul_desktop()
r, v = jack(CHIESTO, LEGGI, convoca(CORPO), convoca(CORPO), "La convocazione è pronta nei Documenti.")
ver(sum(x.startswith("NON SCRITTO") for x in risultati(v)) == 1 and "Attenzione: negli appunti c'era anche «assemblea condominio via dei Glicini 22», «firma: l'amministratore, Ugo Danieli», e nel documento non l'ho messo." in r["reply"],
    "se lo rifa' uguale passa, e l'utente lo sa", (r["reply"][:500], [x[:200] for x in risultati(v)]))
sul_desktop()
r, v = jack(CHIESTO, LEGGI, convoca(INTERO), "La convocazione è pronta nei Documenti.")
ver(not any(x.startswith("NON SCRITTO") for x in risultati(v)) and "Attenzione" not in r["reply"], "scritta giusta al primo colpo: nessuna fermata", r["reply"][:300])
for chiesto, perche in (("Riassumimi in Word gli «appunti assemblea» che stanno sul desktop, in tre righe", "un riassunto"), ("Prepara in Word un avviso coi dati di «appunti assemblea», che sta sul desktop, ma senza la firma", "«senza la firma»"),
                        ("Fai in Word la convocazione con «appunti assemblea» del desktop: metti solo la seconda convocazione", "«solo»")):
    sul_desktop()
    r, v = jack(chiesto, LEGGI, convoca(CORPO), "Fatto.")
    ver(not any(x.startswith("NON SCRITTO: l'utente vuole il documento") for x in risultati(v)), f"{perche}: ne vuole una parte", [x[:200] for x in risultati(v)])
sul_desktop()
r, v = jack(CHIESTO.replace("mettili", "l'ora della seconda però è cambiata, è alle 19: mettili"), LEGGI, convoca(INTERO.replace("18.30", "19.00")), "La convocazione è pronta nei Documenti.")
ver(not any(x.startswith("NON SCRITTO") for x in risultati(v)), "l'ora l'ha cambiata lui: quella vecchia non si reclama", [x[:300] for x in risultati(v)])

t0 = time.time()
for lungo in ("Anna " * 700, "12.30 " * 580, "3" * 3400, "- " * 1700, "a@" * 1700, "Via Rosa, " * 340, "€ " * 1700, ("Ugo Neri 333 1234567\n" * 44)):
    I.righe_fuori(lungo, CORPO), I.righe_fuori(APPUNTI, lungo * 4)
ver(time.time() - t0 < 3, "svelto coi testi grandi", f"{time.time() - t0:.1f} s")
fine()
