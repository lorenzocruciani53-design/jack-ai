"""«Domani, lunedì 29 dicembre 2026» era un martedì (28/12/2026): il giorno della settimana si controlla, e l'AI lo sa prima di rispondere. Solo regole."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import datetime  # noqa: E402

from app import cerca_bene, giorno_giusto as G  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 28, 10, 0))
OGGI = datetime.date(2026, 12, 28)
for testo, sbagliati in (("Domani, lunedì 29 dicembre 2026, apre alle 10.", ["lunedi 29 dicembre 2026"]), ("Domani, martedì 29 dicembre 2026, apre alle 10.", []), ("Il museo è chiuso lunedì 12 gennaio 2027.", ["lunedi 12 gennaio 2027"]), ("martedì 12 gennaio 2027", []), ("Venerdì 1 gennaio è festa.", []), ("Giovedì 1 gennaio è festa.", ["giovedi 1 gennaio"]),
                         ("Domani (mercoledì) è chiuso.", ["domani (mercoledi"]), ("Oggi lunedì, domani martedì.", []), ("Monday, December 29, 2026", ["monday, december 29, 2026"]), ("Aperto dal lunedì al venerdì.", []), ("Domenica 4 dicembre di tanti anni fa", []), ("lunedì 31 febbraio 2027", []), ("", []), (None, [])):
    visti = [c for c, _g in G.sbagliati(testo, OGGI, sicuri="tanti anni fa" in str(testo))]
    ver(len(visti) == len(sbagliati) and all(s[:12] in v for s, v in zip(sbagliati, visti)), f"{testo!r}", visti)
nota = G.nota("guidami a prenotare due biglietti per gli Uffizi il 12 gennaio")
ver("lunedì 28 dicembre 2026" in nota and "martedì 12 gennaio 2027" in nota, "il 12 gennaio e' un martedì, e lo sa prima di cominciare", nota)
ver("venerdì 1 gennaio 2027" in G.nota("trovami un treno da Bologna a Roma per venerdì mattina"), "«venerdì»: con la data", G.nota("trovami un treno da Bologna a Roma per venerdì mattina"))
for testo in ("cercami la fattura del 3 marzo", "che ore sono?", "", None, "x" * 700):
    ver(G.nota(testo) == "", f"niente date per {str(testo)[:30]!r}", G.nota(testo))
stato = {"sul_pc": True, "chiesto": "che orari fa domani la biblioteca?", "user_message": "che orari fa domani la biblioteca?", "messages": []}
nota = G.manca(stato, "Domani, lunedì 29 dicembre 2026, è aperta dalle 14:30 alle 20.")
ver("martedì" in nota and "Riguarda" in nota and stato.get("giorno_giusto"), "torna indietro col giorno giusto", nota)
ver(G.manca(stato, "Domani, lunedì 29 dicembre 2026, è aperta.") == "", "una volta sola")
ver(G.manca({"sul_pc": True, "chiesto": "che c'e' lunedì 29 dicembre 2026?", "user_message": "", "messages": []}, "Lunedì 29 dicembre 2026 non c'è niente.") == "", "se l'ha scritto cosi' l'utente resta com'e'")

# ---- «weekend al mare giugno 2026», cercato a dicembre del 2026 (28/12/2026)
for cerca, chiesto, giusta in (("weekend al mare Italia giugno 2026 offerte", "trovami un weekend al mare a giugno", "weekend al mare Italia giugno 2027 offerte"), ("concerti June 2026", "what concerts are there in june?", "concerti June 2027"), ("offerte gennaio 2026", "un hotel a gennaio", "offerte gennaio 2027"),
                               ("meteo giugno 2026 Rimini", "che tempo ha fatto a giugno a Rimini?", ""), ("elezioni giugno 2026", "chi ha vinto le elezioni di giugno? come è andata, che era un anno strano", ""), ("offerte giugno 2026", "offerte di giugno 2026", ""), ("bollette giugno 2026", "la bolletta di giugno", ""),
                               ("bando dicembre 2026", "bando di dicembre", ""), ("Verdolini maggio 2026", "un hotel a giugno", ""), ("Verdolini giugno 2019", "un hotel a giugno", ""), ("", "a giugno", ""), ("hotel giugno 2026", "", "")):
    ver(G.anno_giusto(cerca, chiesto, OGGI) == (giusta or cerca), f"«{cerca}» per «{chiesto}»", G.anno_giusto(cerca, chiesto, OGGI))
ver(G.anno_giusto(None, "a giugno", OGGI) is None, "niente da cercare")
ver("giugno 2027" in G.nota("trovami un hotel a Rimini a giugno") and G.nota("trovami un hotel a Rimini a dicembre") == "", "«a giugno», detto a dicembre, e' quello che viene", G.nota("trovami un hotel a Rimini a giugno"))

# ---- «la prossima partita è domenica 20 dicembre», detto il 28 dicembre: la pagina era vecchia (28/12/2026, con un'AI vera)
BOLOGNA = "a che ora gioca il Bologna la prossima partita e dove la fanno vedere?"
VECCHIA = "La prossima partita del Bologna è **domenica 20 dicembre alle 12:30**, contro la Fiorentina allo stadio Artemio Franchi di Firenze. Sarà visibile su **DAZN**."
chiede = lambda testo, **a: {"chiesto": testo, "user_message": testo, "messages": [{"role": "tool", "content": "domenica 20 dicembre Fiorentina - Bologna"}], **a}  # noqa: E731
s = chiede(BOLOGNA)
nota = G.manca(s, VECCHIA)
ver("20 dicembre è già passato" in nota and "gennaio 2027" in nota and "lunedì 28 dicembre 2026" in nota, "«la prossima» con una data passata: cerca quella dopo oggi", nota)
ver(G.manca(s, VECCHIA) == "", "…una volta sola")
ver(G.lo_dice(s, VECCHIA).startswith(VECCHIA) and "il 20 dicembre è già passato" in G.lo_dice(s, VECCHIA) and "```scelta" in G.lo_dice(s, VECCHIA + "\n\n```scelta\nVuoi altro?\n- Sì\n- No\n```").split("Attenzione")[1], "se la ridà uguale, l'utente almeno lo sa", G.lo_dice(s, VECCHIA))
ver(G.lo_dice(chiede(BOLOGNA), VECCHIA) == VECCHIA and G.lo_dice(s, "Gioca domenica 3 gennaio alle 15.") == "Gioca domenica 3 gennaio alle 15.", "negli altri casi non si aggiunge niente")
for che, chiesto, testo in (("una data che viene", BOLOGNA, "La prossima partita del Bologna è domenica 3 gennaio alle 15:00."), ("oggi", BOLOGNA, "La prossima partita è lunedì 28 dicembre alle 20:45."), ("l'ultima e la prossima", BOLOGNA, "L'ultima è stata il 20 dicembre. La prossima non ha ancora una data."),
                            ("quella dopo", BOLOGNA, "La prossima dopo quella del 20 dicembre non è ancora uscita."), ("un periodo ancora aperto", "quando c'è la prossima mostra?", "La prossima mostra è aperta dal 20 dicembre al 10 gennaio."),
                            ("il riassunto di una mail", "riassumi questa mail", "La prossima riunione è il 20 dicembre alle 10."), ("la data l'ha detta lui", "la prossima partita era il 20 dicembre?", "Sì, la prossima partita era il 20 dicembre."),
                            ("l'anno c'e'", "quando è il prossimo Natale?", "Il prossimo Natale è sabato 25 dicembre 2027."), ("un numero che non e' una data", BOLOGNA, "La prossima partita è alle 20 circa, con 30 mila persone.")):
    ver(G.manca(chiede(chiesto), testo) == "", f"resta com'e': {che}", G.manca(chiede(chiesto), testo))
ver(G.passata(None or {}, None) == "" and G.lo_dice({}, None) is None, "niente da guardare")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
