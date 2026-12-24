"""Le poesie in rima (app/rime.py): quando servono, se fanno rima, e come si rifanno. Uso: python tests/test_rime.py"""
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

from app import campi, formato, rime  # noqa: E402

ok = True


def chk(nome, va, extra=""):
    global ok
    ok = ok and bool(va)
    print("ok  " if va else "FAIL", nome, "" if va else extra)


for f in ("poesia in rima per la nonna Pina che compie 80 anni", "scrivi una filastrocca sul gatto", "fammi una poesia per il compleanno di mamma", "mi scrivi due versi in rima per la maestra?", "auguri in rima per i 50 anni di zio Marco",
          "inventa una ninna nanna per mia figlia", "un biglietto con le rime per il pensionamento di un collega", "una poesia per la festa del papà", "puoi mettere in rima questo testo?"):
    chk(f"in rima: {f}", rime.chieste(f))
for f in ("parafrasi della poesia San Martino", "cosa fa rima con cuore", "una poesia senza rime sul mare", "spiegami la poesia L'infinito", "haiku sull'autunno", "che rima usa Dante nella Commedia", "analisi della poesia Soldati", "traduci questa filastrocca in inglese",
          "scrivi un messaggio di auguri per mio padre", "scrivi una poesia in versi liberi per mia moglie", "come si impara una poesia a memoria", "correggi la mia poesia per la nonna", "chi ha scritto la poesia per la madre", "", None):
    chk(f"no: {f}", not rime.chieste(f))
schede = [f for a in Path("app/manuale_dati").glob("*.json") for v in json.loads(a.read_text("utf-8")) for f in (*v["chiede"], *(v.get("anche") or []), v["nome"])]
chk(f"su {len(schede)} frasi di tutti i giorni non scatta mai", not [f for f in schede if rime.chieste(f)])

for a, b, s in (("cuore", "amore", 1), ("anni", "affanni", 1), ("felicità", "papà", 1), ("allegria", "poesia", 1), ("gloria", "storia", 1), ("sguardi", "speciali", 0), ("caminetto", "sicura", 0), ("salute", "accanto", 0), ("te", "perché", 1), ("mio", "zio", 1),
                ("mia", "allegria", 1), ("bene", "insieme", 0), ("sei", "miei", 1), ("cuor", "amor", 1), ("più", "tu", 1), ("lei", "vorrei", 1), ("neve", "lieve", 1), ("casa", "casa", 0)):
    chk(f"{a}/{b}: {'rima' if s else 'niente rima'}", rime._rima(rime._coda(a), rime._coda(b)) == bool(s), (rime._coda(a), rime._coda(b)))
chk("le coppie suggerite fanno rima davvero", all(rime._rima(*map(rime._coda, c.split("/"))) for c in rime.COPPIE.split(", ")), [c for c in rime.COPPIE.split(", ") if not rime._rima(*map(rime._coda, c.split("/")))])

BRUTTA = "Ottanta candeline accese oggi,\nnonna Pina, il cuore ti dice:\n\nottant'anni di mani e di sguardi,\ndi abbracci e di giorni speciali,\ndi storie accanto al caminetto,\ndi dolci fatti con mano sicura.\n\nAuguri, nonna Pina: ogni anno\nti porti ancora pace e salute."
BELLA = "Ottanta candeline sulla torta,\nnonna Pina, è l'amore che importa:\nhai fatto festa per tutti questi anni,\nasciugando pianti e piccoli affanni.\n\nOggi tocca a noi farti una carezza,\nrestituirti un po' di dolcezza:\nresta con noi, col tuo bel sorriso,\nche porta il sole su ogni viso."
chk("una poesia senza rime si vede", rime.quanta(BRUTTA) < 0.3, rime.stonati(BRUTTA))
chk("una con le rime anche", rime.quanta(BELLA) == 1, rime.stonati(BELLA))
chk("anche a rime alternate", rime.quanta("Nel bosco c'è una stella\nche brilla sul giardino,\nè piccola ma bella\ne scalda ogni bambino.") == 1)
CHIEDE = "poesia in rima per la nonna Pina che compie 80 anni"
r = rime.da_rifare(CHIEDE, BRUTTA)
chk("se le rime mancano si chiede di rifarla, dicendo quali versi", r and "caminetto" in r[1]["content"] and "Pina" in r[1]["content"] and "strofe di 4 versi" in r[1]["content"])
chk("se ci sono, no", rime.da_rifare(CHIEDE, BELLA) == [] and rime.da_rifare("scrivi una mail", BRUTTA) == [] and rime.da_rifare(CHIEDE, None) == [])
chk("dentro il riquadro da copiare si cambia solo il testo", rime.scegli(CHIEDE, f"```testo\n{BRUTTA}\n```\n\nVuoi che la accorci?", BELLA) == f"```testo\n{BELLA}\n```\n\nVuoi che la accorci?")
chk("se la nuova perde la nonna Pina resta quella di prima", rime.scegli(CHIEDE, BRUTTA, BELLA.replace("nonna Pina", "cara nonna")) == BRUTTA)
chk("e se non fa rima meglio, pure", rime.scegli(CHIEDE, BRUTTA, BRUTTA.replace("salute", "gioia")) == BRUTTA and rime.scegli(CHIEDE, BRUTTA, "") == BRUTTA)
nota = formato.nota(CHIEDE, campi.TESTO)
chk("prima di scrivere sa come si fa", "a due a due" in nota and "cuore/amore" in nota and "a due a due" not in formato.nota("scrivi una mail al capo", campi.TESTO) and "a due a due" not in formato.nota(CHIEDE, campi.TRADUZIONE))
sorgente = Path("app/ai_router.py").read_text("utf-8")
chk("collegato alla risposta", re.search(r"rime\.da_rifare\(chiesto, content\)", sorgente) and "rime.scegli(chiesto, content," in sorgente)

da = time.perf_counter()
for x in ("a" * 9000, "in rima " * 1000, "poesia per " * 900, "scrivi " * 1300 + "poesia", "a\n" * 4000, "io ia " * 1500 + "\n" + "ia " * 2000):
    rime.chieste(x), rime.quanta(x), rime.da_rifare("poesia in rima", x)
chk("veloce anche coi testi strani", time.perf_counter() - da < 1.5, round(time.perf_counter() - da, 2))

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
