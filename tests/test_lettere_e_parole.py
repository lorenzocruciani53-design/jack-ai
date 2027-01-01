"""Lavori lettera per lettera senza AI: sillabe, morse, sigle, ordine, tabelle, colori (app/lettere_e_parole.py, 1/1/2027). Nomi di fantasia."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import lettere_e_parole as L, ragionamento  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


for divisa in ("a-qui-lo-ne a-iuo-la ca-sa a-stro pa-sta gat-to ac-qua om-bra cam-po fi-ne-stra ma-e-stra pa-u-ra scuo-la chia-ve ghiac-cio ba-gno fo-glia pe-sce no-ia qua-der-no le-o-ne a-e-re-o uo-vo sta-zio-ne e-le-fan-te "
               "psi-co-lo-go at-mo-sfe-ra cioc-co-la-to caf-fè cit-tà soq-qua-dro cuo-re fio-re au-to-mo-bi-le com-pu-ter tec-ni-ca e-nig-ma rit-mo ar-ri-ve-der-ci in-chio-stro fa-mi-glia co-ni-glio gra-zie ba-cio più eu-ro-pa buoi a-iu-to "
               "gior-na-le al-le-gri-a per-ché co-stru-zio-ne far-ma-ci-a i-ta-lia").split():
    chk(f"sillabe: {divisa}", L.sillabe(divisa.replace("-", "")) == divisa, L.sillabe(divisa.replace("-", "")))
chk("dove decide l'accento, tace", not L.sillabe("malattia") and not L.sillabe("xylofono") and not L.sillabe("brr"), (L.sillabe("malattia"), L.sillabe("brr")))

for chiesto, atteso in (("dividi in sillabe: aquilone", "**a-qui-lo-ne**"), ("quante sillabe ha la parola aiuola?", "**3 sillabe**: a-iuo-la."), ("traduci dal morse ... --- ...", "C'è scritto **SOS**."), ("cosa vuol dire in morse -.-. .. .- --- / .- / - ..- - - ..", "C'è scritto **CIAO A TUTTI**."),
                        ("scrivi in codice morse: aiuto", "```testo\n.- .. ..- - ---\n```"), ("scrivi con l'alfabeto farfallino ciao", "**cifiafaofo**"), ("fammi l'acronimo di Associazione Sportiva Verdolini", "**ASV**"), ("fammi la sigla di Società dei Pescatori di Rocca", "**SPR**"),
                        ("trasforma in elenco puntato: latte, uova, pane", "- Latte\n- Uova\n- Pane"), ("trasforma in elenco numerato: latte, uova", "1. Latte\n2. Uova"), ("metti la prima lettera maiuscola: mario verdolini", "```testo\nMario Verdolini\n```"),
                        ('conta quante volte c\'è "e" nella frase: io e te e lui', "La «e» c'è **3 volte**: e (1), te (1), e (1)."), ("ordina dal più grande: 12, 5, 40, 7", "```testo\n40, 12, 7, 5\n```"), ("ordina dal più piccolo: 1,5; 1,25; 10", "```testo\n1,25, 1,5, 10\n```"),
                        ("ordina dal più piccolo: Ada 20, Leo 5, Ugo 33", "1. Leo 5\n2. Ada 20\n3. Ugo 33"), ("qual è il più grande tra 3/4 e 5/7?", "**3/4** è più grande: con lo stesso denominatore sono 21/28 e 20/28."), ("qual è la più piccola tra 2/3 e 3/5", "**3/5** è più piccola: con lo stesso denominatore sono 9/15 e 10/15."),
                        ("confronta 2/4 e 1/2", "Sono **uguali**: 2/4 = 1/2."), ("converti #ff8800 in rgb", "**rgb(255, 136, 0)**"), ("converti rgb 255, 136, 0 in hex", "**#FF8800**"), ("qual è il codice del colore rosso?", "**#FF0000**, cioè rgb(255, 0, 0).")):
    chk(chiesto, L.risposta(chiesto) == atteso, repr(L.risposta(chiesto)))
r = L.risposta("fammi una tabella con: Ada 20, Leo 30, Ugo 25,50")
chk("la tabella con il totale", "| Leo | 30 |" in r and "**75,5**" in r, r)
for chiesto in ("fammi una tabella con: 3 righe, 5 colonne", "fammi una tabella con le calorie della pasta", "ordina dal più grande: i laghi italiani", "che cosa vuol dire ...?", "trasforma in elenco puntato: Ieri sono andato al mare. Poi ho mangiato. Poi ho dormito, e basta", "scrivi in morse una frase romantica",
                "fammi l'acronimo di qualcosa", "converti 255 in hex e spiegami", "ordina su Amazon: una lampada, due viti", "sillabe", "come si divide in sillabe una parola?", "qual è il codice del condizionatore?", "fammi una tabella con: Ada 20 euro, Leo 30 kg", "a - b - c", "--- ---", "qual è più grande tra 3/0 e 1/2?",
                "scrivi in codice: ciao", "ordina dal più grande: 12, 5, mela", "x" * 2500, "", None):
    chk(f"tace: {str(chiesto)[:60]}", L.risposta(chiesto) == "", L.risposta(chiesto))
nota = ragionamento.fatti_certi('conta quante volte c\'è "e" nella frase: io e te')
chk("non conta dentro la parola «frase»", "«frase»" not in nota, nota)
chk("«quante a in parola?» resta", "compare 2 volte" in ragionamento.fatti_certi("quante a in parola?"))
t0 = time.perf_counter()
for brutto in ("." * 2900, ". - " * 700, "ordina dal più grande: " + "1, " * 900, "fammi una tabella con: " + "a 1, " * 590, "trasforma in elenco puntato: " + "a, " * 900, "scrivi in morse " + "a " * 1400, "a" * 2900):
    L.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .6, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
