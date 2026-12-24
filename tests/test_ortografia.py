"""Gli errori sicuri di un testo da correggere (app/ortografia.py): trovati tutti, e nessuno dove non c'e'. Uso: python tests/test_ortografia.py"""
import json
import os
import re
import sys
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
os.chdir(RADICE)
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="k")
sys.stdout.reconfigure(encoding="utf-8")

from app import campi, formato, ortografia as o  # noqa: E402

ok = True


def chk(nome, va, extra=""):
    global ok
    ok = ok and bool(va)
    print("ok  " if va else "FAIL", nome, "" if va else extra)


for sbagliata, giusta in (
        ("Buongiorno, volevo sapere se c'è l'ho fatta a superare l'esame e quando si può venire ha ritirare il certificato", "Buongiorno, volevo sapere se ce l'ho fatta a superare l'esame e quando si può venire a ritirare il certificato"),
        ("Qual'è il tuo numero? Non o capito", "Qual è il tuo numero? Non ho capito"), ("Dammi un pò di pane", "Dammi un po' di pane"), ("mi a detto che non centra niente", "mi ha detto che non c'entra niente"),
        ("gli anno rubato la bici, l'anno presa ieri", "gli hanno rubato la bici, l'hanno presa ieri"), ("Se avrei tempo verrei volentieri", "Se avessi tempo verrei volentieri"), ("te lo detto mille volte", "te l'ho detto mille volte"),
        ("Sono andato ha casa perchè stà male", "Sono andato a casa perché sta male"), ("E' un'amico di mia sorella, un altra persona", "È un amico di mia sorella, un'altra persona"),
        ("Non ce nessuno e non c'è ne sono altri", "Non c'è nessuno e non ce ne sono altri"), ("pultroppo il propietario non è daccordo", "purtroppo il proprietario non è d'accordo"), ("tutto apposto?", "tutto a posto?"),
        ("avvolte mi sento solo", "a volte mi sento solo"), ("dov'e la macchina", "dov'è la macchina"), ("ho mangiato troppo pero sto bene", "ho mangiato troppo però sto bene"), ("glielo detto ieri", "gliel'ho detto ieri"),
        ("non c'è la faccio piu", "non ce la faccio più"), ("speravo che mi dasse una mano", "speravo che mi desse una mano"), ("l'a visto ieri", "l'ha visto ieri"), ("Il corso inizia lunedi", "Il corso inizia lunedì")):
    chk(f"si corregge: {sbagliata[:60]}", o.correggi(sbagliata) == giusta, o.correggi(sbagliata))
    chk("  e il testo giusto resta com'è", o.correggi(giusta) == giusta, o.correggi(giusta))
for giusta in ("non so se potrei venire domani, vorrei chiedere", "mi chiedo se sarebbe meglio aspettare, verrei dopo", "l'anno passato", "l'anno scorso ho cambiato casa", "10 ore l'anno pagate per le visite", "confronta i kWh l'anno scritti sull'etichetta", "SELECT * FROM clienti WHERE citta = 'Pisa'", "costa 1.200 € l'anno pagato in anticipo", "c'è la possibilità", "c'è lo sconto", "un pero in fiore",
               "le foglie avvolte nella stagnola", "ha piacere di vederti", "ha potere", "non a caso", "centra il bersaglio", "non centra mai il canestro", "a dire il vero", "chi va piano va sano", "ce ne sono tre", "ce lo dice lui", "o fatto o disfatto",
               "un'altra volta", "un altro giorno", "il loro anno preferito", "da' una mano", "di' la verità", "se avrei ragione non lo so", "scrivi a info@piu.it", "è tardi", "How can I have an idea?"):
    chk(f"non si tocca: {giusta}", o.correggi(giusta) == giusta, o.correggi(giusta))

# nel capitolo della scuola gli errori ci sono apposta, fra virgolette: «Se avrei» è sbagliato
schede = [re.sub("«[^«»]*»", "…", x) if f.stem == "scuola" else x for f in Path("app/manuale_dati").glob("*.json") for v in json.loads(f.read_text("utf-8")) for x in (v["nome"], v["sapere"], v.get("mai") or "")]
trovati = [(t[max(0, a - 30):b + 20], g) for t in schede for a, b, g in o._cambi(t)]
chk(f"in {len(schede)} pezzi del manuale, scritti giusti, non trova niente", not trovati, trovati[:5])

nota = o.nota("correggi: volevo sapere se c'è l'ho fatta, mi a detto che non centra. E' tardi")
chk("la nota dice prima e dopo, con parole intere", all(x in nota for x in ("«c'è l'ho» → «ce l'ho»", "«mi a detto» → «mi ha detto»", "«non centra» → «non c'entra»", "«E' tardi» → «È tardi»")), nota)
for f, giusta in (("gli o già detto che non vengo", "gli ho già detto che non vengo"), ("io o fatto la spesa e o preso il pane", "io ho fatto la spesa e ho preso il pane"), ("il pacco che mi ai spedito", "il pacco che mi hai spedito"),
                  ("non a mai detto niente, non anno ancora risposto", "non ha mai detto niente, non hanno ancora risposto"), ("l'orario del ufficio e del hotel", "l'orario dell'ufficio e dell'hotel"), ("al ospedale nel ultimo mese", "all'ospedale nell'ultimo mese"),
                  ("il amico di quel uomo", "l'amico di quell'uomo"), ("dei amici nei ultimi giorni", "degli amici negli ultimi giorni"), ("i miei collegi, una altra volta", "i miei colleghi, un'altra volta")):
    chk(f"si corregge: {f}", o.correggi(f) == giusta, o.correggi(f))
for f in ("io o Renato veniamo sabato", "ieri o sabato, non ricordo", "bisogna pensare che ai dati ci tengo", "ai amici", "dai andiamo", "la batteria del iPhone", "i collegi universitari", "manda una email a Marta",
          "Hola, el libro del amor que compré para las niñas, pero bueno", "Il avait froid et je vous dis que les amis sont là", "the cat is in the garden and it is for you, nn"):
    chk(f"non si tocca: {f}", o.correggi(f) == f, o.correggi(f))
for f, giusta in (("l'ufficio chiude a mezzo giorno e riapre a mezza notte", "l'ufficio chiude a mezzogiorno e riapre a mezzanotte"), ("ce nè ancora? cè tempo", "ce n'è ancora? c'è tempo"), ("fin'ora tutto bene, sta sera vengo", "finora tutto bene, stasera vengo"),
                  ("mi servono al meno due posti", "mi servono almeno due posti"), ("cera una volta un re e cera gente", "c'era una volta un re e c'era gente"), ("due chiacchere e una chiaccherata", "due chiacchiere e una chiacchierata"),
                  ("la situazzione è probbabile, anzi possibbile", "la situazione è probbabile, anzi possibile"), ("domani mangierò e lascierò tutto", "domani mangerò e lascerò tutto"), ("ho aquistato una bottiglia d'aqua", "ho acquistato una bottiglia d'acqua"),
                  ("una prenotazzione eccezzionale", "una prenotazione eccezionale"), ("vabbene, ogniuno porta qualcosa", "va bene, ognuno porta qualcosa")):
    chk(f"si corregge: {f}", o.correggi(f) == giusta, o.correggi(f))
for f in ("ho preso mezzo giorno di ferie", "è a mezzo giorno di cammino", "punta al meno peggio", "la cera una volta sciolta", "sto con la cera anche oggi", "domani scierò a Folgaria e tu scierai", "l'infermiere e il cancelliere", "l'aquila e l'aquilone", "Aqua Granda",
          "la spazzatura", "una pizza e due pizze", "il pozzo", "Babbo Natale", "la bibbia", "sta notando", "il braciere", "i mezzi pubblici a mezza strada", "gli infermieri", "una bella fibbia", "le stazioni e le lezioni", "il ragionevole dubbio", "un appartamento a Mezzana"):
    chk(f"non si tocca: {f}", o.correggi(f) == f, o.correggi(f))
chk("senza errori niente nota", o.nota("correggi: ci vediamo domani") == "" == o.nota("") == o.nota(None))

CHIEDE = "correggi: volevo sapere se c'è l'ho fatta a superare l'esame"
chk("la nota arriva solo a chi vuole il testo corretto", "ce l'ho" in formato.nota(CHIEDE, campi.TESTO) and "Errori sicuri" not in formato.nota("scrivi un messaggio: c'è l'ho fatta", campi.TESTO)
    and "Errori sicuri" not in formato.nota("qual'è la capitale della Francia?", campi.DOMANDA))
r = "```testo\nVolevo sapere se c'è l'ho fatta a superare l'esame.\n```\n\nNessun altro errore."
chk("se l'AI ne lascia uno lo toglie il programma", "se ce l'ho fatta a superare" in formato.applica_correzioni(r, CHIEDE), formato.applica_correzioni(r, CHIEDE))

da = time.process_time()   # il lavoro del processore, non l'orologio: su un computer di GitHub lento cadeva da sola (24/12/2026)
for x in ("a " * 4000, "se " * 3000 + "avrei", "non a " * 1500, "c'è " * 2000, "un " * 3000, "se avrei " * 900, "a" * 8000, "abbi" * 2000, "zzion" * 1600, "cier" * 2000, "cera " * 1600, "'" * 8000, "e' " * 2600):
    o.correggi(x), o.nota(x)
chk("veloce anche coi testi strani", time.process_time() - da < 3, round(time.process_time() - da, 2))

# Frasi giuste che venivano rovinate (24/12/2026)
for t in ("Mio fratello ha diversi amici a Roma", "Vorrei recuperare l'anno perso per malattia", "Vendiamo solo ad aziende, non a privati", "Mi dica se potrebbe andare bene giovedì, altrimenti dovrei spostare", "Mio figlio sta notte e giorno attaccato al telefono", "Hai proprio una bella cera anche oggi",
          "Io abbino sempre le scarpe alla borsa", "Andra viene a cena", "Mi perro es blanco pero grande", "Lavoro a mezzo giorno alla settimana", "Fammi sapere se potresti passare, mi farebbe piacere", "la scadenza è il 30 giu 2026", "Lo studio ha esperti in ogni settore"):
    chk(f"giusta, non si tocca: {t}", o.correggi(t) == t, o.correggi(t))
for a, b in (("vado ha prenderlo", "vado a prenderlo"), ("mi a detto di no", "mi ha detto di no"), ("gli anno rubato la bici", "gli hanno rubato la bici"), ("me l'anno detto loro", "me l'hanno detto loro"), ("se avrei tempo verrei", "se avessi tempo verrei"), ("qual'e il problema?", "qual è il problema?"),
             ("sta sera usciamo", "stasera usciamo"), ("ieri cera tanta gente", "ieri c'era tanta gente"), ("ci vediamo a mezzo giorno", "ci vediamo a mezzogiorno"), ("vorrei venire pero non posso", "vorrei venire però non posso")):
    chk(f"sbagliata, si corregge: {a}", o.correggi(a) == b, o.correggi(a))

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
