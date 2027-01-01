"""Le cose che si sanno (app/si_sa.py): fatti, opere, persone, animali, bandiere. E soprattutto: con una parola in piu' tace."""
import os, re, sys, time
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import pronte, si_sa as S

male = 0
def chk(nome, va, d=""):
    global male
    if not va:
        male += 1; print("FAIL", nome, str(d)[:220])

for q, c in {"Quanti zeri ha un miliardo?": "**9**", "a quanti gradi bolle l'acqua": "100 °C", "quanto è alto l'Everest": "8.849", "altezza del monte bianco": "4.806", "chi ha scritto I promessi sposi?": "Manzoni", "chi ha scritto il principe": "Machiavelli",
             "chi ha scritto il piccolo principe": "Saint-Exupéry", "di chi è la Gioconda": "Leonardo", "chi ha dipinto il bacio": "Klimt", "chi ha composto la Traviata": "Verdi", "chi ha inventato la radio": "Marconi", "quando è nato Garibaldi?": "4 luglio 1807",
             "in che anno è morto Dante": "1321", "quando è morto Giulio Cesare": "15 marzo 44 a.C.**", "quando è nata Anna Frank": "è nata il **12 giugno 1929**", "a quanti anni è morto Pantani": "34 anni", "che verso fa il cavallo": "nitrisce", "come si chiama il cucciolo della mucca": "vitello",
             "femminile del cinghiale": "scrofa", "bandiera della Francia": "**Blu, bianco e rosso**", "quanto pesa un uovo": "60 grammi", "quando è caduto il muro di Berlino": "9 novembre 1989", "quanti mondiali ha vinto l'Italia": "Quattro", "Jack, mi sai dire quante zampe ha un ragno?": "Otto",
             "quando è nato Tolstoj": "9 settembre 1828", "quando è morto Umberto I": "29 luglio 1900", "quanto dura la gravidanza di un cane": "63 giorni", "quanto dura la gravidanza": "40 settimane", "quanti punti ha la patente": "20 punti", "quanti anni dura medicina": "6 anni", "formula dell'area del cerchio": "π × r²", "limite di velocità in autostrada": "130 km/h", "quante ore deve dormire un bambino di 3 anni": "10-13 ore"}.items():
    r = S.risposta(q); chk(q, c in r, r)
for q in ("l'Everest è più alto del K2?", "quando è nato mio zio Leonardo", "quando è nato Umberto", "quando è nato Cesare", "quando è nato Leonardo", "chi ha scritto questo", "chi ha scritto la canzone la notte", "quanto pesa un uovo di struzzo", "quanto vive un gatto con l'insufficienza renale",
          "quanti punti ho sulla patente", "quanti mondiali ha vinto la Francia", "presidente della repubblica", "chi è il re d'Italia", "la mia pressione è normale?", "quanti giorni di ferie ho fatto", "quando è nato il figlio di Maria", "come si chiama il cucciolo di foca", "bandiera", "che verso fa", "verso casa",
          "quanto è alto", "pressione", "la mela", "chi ha inventato la ruota", "quanti zeri ha un miliardo? e un milione?", "scrivi un testo su Garibaldi", "quando è nato Garibaldi e quando è morto", "parlami della rivoluzione francese", "quanto pesa il mio gatto", "chi ha vinto i mondiali", "perché il gatto fa le fusa"):
    chk("tace: " + q, not S.risposta(q), S.risposta(q))
# Due domande uguali con due risposte diverse sarebbero una a caso
viste = {}
for riga in open(os.path.join(os.path.dirname(S.__file__), "si_sa.txt"), encoding="utf-8"):
    if " => " in riga and not riga.startswith("#"):
        d, r = riga.strip().split(" => ", 1)
        for x in d.split(" | "):
            k = S._radici(x); chk("una sola risposta: " + x, viste.setdefault(k, r) == r, viste[k]); chk("almeno due parole: " + x, len(k) > 1, k)
            chk("la trova: " + x, S.risposta(x) != "" or len(x) < 6, x)
        chk("finisce col punto", r[-1] in ".:)" , r)
chk("tante", len(viste) > 300 and len(S._opere()) > 200 and len(S._persone()) > 300, (len(viste), len(S._opere()), len(S._persone())))
for p in S._persone().values():
    chk("date " + p["nome"], p["nato"] and p["morto"] and not (p.get("anni") and not 15 < p["anni"] < 105), p)
a = time.perf_counter()
for roba in (None, 3, "", "a " * 50, "quando è nato " + "a" * 80, "verso del " + "x" * 80, "bandiera " * 11):
    S.risposta(roba)
chk("svelto", time.perf_counter() - a < .5)
O = datetime(2027, 1, 1, 15)
for q, c in {"dividi 100 euro per 3": "99,99", "mancia 10 per cento su 48": "52,80", "taglia 40 scarpe in cm": "25,2", "che festa è oggi": "Capodanno", "che provincia è Gallipoli": "Lecce", "scorporo iva 122": "**100 €**", "che anno cinese è il 2027": "Capra"}.items():
    r = pronte.risposta(q, O); chk(q, c in r, r)
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
