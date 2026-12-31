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
GIOCA_IL = "quando gioca il Bologna?"
chiede = lambda testo, **a: {"chiesto": testo, "user_message": testo, "messages": [{"role": "tool", "content": "domenica 20 dicembre Fiorentina - Bologna"}], **a}  # noqa: E731
s = chiede(BOLOGNA)
nota = G.manca(s, VECCHIA)
ver("20 dicembre è già passato" in nota and "gennaio 2027" in nota and "lunedì 28 dicembre 2026" in nota, "«la prossima» con una data passata: cerca quella dopo oggi", nota)
ver(G.manca(s, VECCHIA) == "", "…una volta sola")
ver(G.lo_dice(s, VECCHIA).startswith(VECCHIA) and "il 20 dicembre è già passato" in G.lo_dice(s, VECCHIA) and "```scelta" in G.lo_dice(s, VECCHIA + "\n\n```scelta\nVuoi altro?\n- Sì\n- No\n```").split("Attenzione")[1], "se la ridà uguale, l'utente almeno lo sa", G.lo_dice(s, VECCHIA))
# Anche se il controllo non l'aveva vista: la prima risposta era tornata indietro per un'altra cosa («Quale partita?»), e quella dopo non la riguardava nessuno (30/12/2026: prima qui restava com'era).
ver(G.lo_dice(chiede(BOLOGNA), VECCHIA).startswith(VECCHIA) and "il 20 dicembre è già passato" in G.lo_dice(chiede(BOLOGNA), VECCHIA), "…anche quando il controllo non l'aveva vista", G.lo_dice(chiede(BOLOGNA), VECCHIA))
ver(G.lo_dice(chiede("riassumi questa mail"), VECCHIA) == VECCHIA and G.lo_dice(chiede(GIOCA_IL), "Gioca domenica 20 dicembre.") == "Gioca domenica 20 dicembre." and G.lo_dice(s, "Gioca domenica 3 gennaio alle 15.") == "Gioca domenica 3 gennaio alle 15.", "negli altri casi non si aggiunge niente")
for che, chiesto, testo in (("una data che viene", BOLOGNA, "La prossima partita del Bologna è domenica 3 gennaio alle 15:00."), ("oggi", BOLOGNA, "La prossima partita è lunedì 28 dicembre alle 20:45."), ("l'ultima e la prossima", BOLOGNA, "L'ultima è stata il 20 dicembre. La prossima non ha ancora una data."),
                            ("quella dopo", BOLOGNA, "La prossima dopo quella del 20 dicembre non è ancora uscita."), ("un periodo ancora aperto", "quando c'è la prossima mostra?", "La prossima mostra è aperta dal 20 dicembre al 10 gennaio."),
                            ("il riassunto di una mail", "riassumi questa mail", "La prossima riunione è il 20 dicembre alle 10."), ("la data l'ha detta lui", "la prossima partita era il 20 dicembre?", "Sì, la prossima partita era il 20 dicembre."),
                            ("l'anno c'e'", "quando è il prossimo Natale?", "Il prossimo Natale è sabato 25 dicembre 2027."), ("un numero che non e' una data", BOLOGNA, "La prossima partita è alle 20 circa, con 30 mila persone.")):
    ver(G.manca(chiede(chiesto), testo) == "", f"resta com'e': {che}", G.manca(chiede(chiesto), testo))
# Un giorno passato detto come passato e' giusto: «ha aperto», «ha chiuso», «aperta da sabato 5 dicembre» (il revisore, 30/12/2026).
APRE, CHIUDE, ESCE, GIOCA = "quando apre la pista di Verdolino?", "quando chiude la mostra di Verdolini?", "quando esce il nuovo telefono Verdolini?", "quando gioca il Bologna?"
for chiesto, testo in ((APRE, "È aperta da sabato 5 dicembre 2026, tutti i giorni dalle 10:00 alle 22:00."), (APRE, "Ha aperto sabato 12 dicembre 2026 e fa orario continuato, dalle 8:00 alle 21:00."), (APRE, "Inaugurata sabato 5 dicembre 2026, è aperta ogni giorno."), (APRE, "È operativa a partire da sabato 5 dicembre 2026."),
                       (CHIUDE, "La mostra ha chiuso domenica 20 dicembre 2026 e non riapre."), (ESCE, "È già in vendita, da martedì 3 novembre 2026."), (ESCE, "È nei negozi da martedì 3 novembre."), (ESCE, "Il telefono c'è già: uscito martedì 3 novembre 2026, costa 499 €."),
                       ("quando esce al cinema Il faro spento?", "È nelle sale da giovedì 17 dicembre 2026, ed è ancora in programmazione."), ("when does the rink open?", "It opened on Saturday, December 5, 2026 and is open every day."), ("when does the rink open?", "It is open since Saturday, December 5, 2026."),
                       ("wann öffnet die Eisbahn?", "Sie ist seit Samstag, dem 5. Dezember 2026 geöffnet."), ("quand ouvre la patinoire ?", "Elle est ouverte depuis samedi 5 décembre 2026."), ("¿cuándo abre la pista?", "Está abierta desde el sábado 5 de diciembre de 2026."), ("quando abre a pista?", "Abriu no sábado, 5 de dezembro de 2026.")):
    ver(G.passata(chiede(chiesto), testo) == "", f"e' passato, e lo dice: «{testo}»", G.passata(chiede(chiesto), testo))
for chiesto, testo in ((APRE, "Apre sabato 5 dicembre 2026 alle 10."), (APRE, "Sarà inaugurata sabato 5 dicembre 2026."), (APRE, "L'apertura è sabato 5 dicembre 2026."), (APRE, "È aperta domenica 20 dicembre 2026 dalle 10."), (APRE, "È aperta da domenica 20 dicembre a martedì 22 dicembre 2026."),
                       (CHIUDE, "È aperta fino a domenica 20 dicembre 2026."), (ESCE, "Uscirà martedì 3 novembre 2026."), (GIOCA, "La partita è domenica 20 dicembre 2026 alle 15."), (GIOCA, "Gioca domenica 20 dicembre e mercoledì 23 dicembre."), ("when does the shop open?", "The shop is closed on Sunday, December 20, 2026.")):
    ver(G.passata(chiede(chiesto), testo) != "", f"ne parla come se dovesse venire: «{testo}»")
ver(G.passata(None or {}, None) == "" and G.lo_dice({}, None) is None, "niente da guardare")

# ---- quattro risposte vere del 30/12/2026, un mercoledì: i giorni del calendario dell'anno prima, un weekend di lunedì e martedì, e «la prossima» con la data una riga piu' giu'
# «Quanto ho speso a novembre?», chiesto a dicembre, è quello appena passato: all'AI si diceva «novembre 2027» (31/12/2026).
D = datetime.date
for frase, mese, giorni in (
        ("quanto ho speso a novembre?", D(2026, 11, 1), ()), ("entra nella mia area clienti su verdolinienergia.it e dimmi quanto ho speso a novembre", D(2026, 11, 1), ()), ("a novembre quanto ho speso?", D(2026, 11, 1), ()),
        ("quanti km ho fatto a ottobre?", D(2026, 10, 1), ()), ("chi ha vinto il derby a novembre?", D(2026, 11, 1), ()), ("cos'è successo a giugno in Italia?", D(2026, 6, 1), ()), ("com'è andata la borsa a novembre?", D(2026, 11, 1), ()),
        ("quanto ha piovuto a novembre a Bologna?", D(2026, 11, 1), ()), ("how much did I spend in November?", D(2026, 11, 1), ()), ("quanto è costata la luce a novembre?", D(2026, 11, 1), ()), ("che film sono usciti a novembre?", D(2026, 11, 1), ()),
        ("quanto ho speso a novembre 2025?", D(2025, 11, 1), ()), ("dimmi cosa ho comprato il 3 novembre", None, (D(2026, 11, 3),)), ("quanto ho incassato dal 3 al 10 novembre?", None, (D(2026, 11, 3), D(2026, 11, 10))),
        ("quando sono aperti i musei a gennaio?", D(2027, 1, 1), ()), ("dove ho messo il file? mi serve a giugno", D(2027, 6, 1), ()), ("un volo per Parigi a febbraio", D(2027, 2, 1), ()), ("quale hotel ho prenotato a giugno?", D(2027, 6, 1), ()),
        ("dove ho visto che a marzo c'è la fiera?", D(2027, 3, 1), ()), ("mi hanno detto che a giugno chiude", D(2027, 6, 1), ()), ("quanto costa un volo a marzo?", D(2027, 3, 1), ()), ("ho speso troppo: trovami un hotel economico a Rimini a giugno", D(2027, 6, 1), ()),
        ("quanto ho speso a dicembre?", D(2026, 12, 1), ()), ("chi ha il compleanno a marzo?", D(2027, 3, 1), ()), ("prenota un tavolo per il 3 gennaio", None, (D(2027, 1, 3),)), ("che cosa ho deciso per giugno?", D(2027, 6, 1), ()),
        ("quanto ho risparmiato e quanto mi serve a marzo?", D(2027, 3, 1), ())):
    v = cerca_bene.capisci(frase)
    ver((v.mese, v.giorni) == (mese, giorni), f"che mese vuole: «{frase}»", (v.mese, v.giorni))
ver("Novembre, nella richiesta, e' quello appena passato: novembre 2026." in G.nota("quanto ho speso a novembre?"), "e all'AI si dice che è quello passato", G.nota("quanto ho speso a novembre?"))
ver("Giugno, nella richiesta, e' giugno 2027." in G.nota("trovami un hotel a Rimini a giugno") and "appena passato" not in G.nota("quanto ho speso a novembre 2025?"), "quello che viene resta quello che viene, e un anno detto è quello", (G.nota("trovami un hotel a Rimini a giugno"), G.nota("quanto ho speso a novembre 2025?")))

cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 30, 10, 0))
detta = lambda testo, pc=False, prima=(): {"chiesto": testo, "user_message": testo, "messages": [], "sul_pc": pc, "detti_prima": [("user", t) for t in prima]}  # noqa: E731
WEEKEND, SABATO, FEBBRAIO, JUVE, NAPOLI, LUNEDI = "che mostre ci sono a Milano questo weekend?", "cosa si fa a Bari sabato?", "a febbraio, un sabato sera", "quando gioca la prossima partita la Juventus?", "guardo la partita del Napoli, su che canale la danno e a che ora?", "la biblioteca è aperta il lunedì?"
FIERE, PARTITE = "che fiere ci sono a febbraio a Bologna?", "che partite ci sono domenica?"
for chiesto, testo, giusto in (
        (WEEKEND, "**Mostre a Milano questo fine settimana (sabato 3 e domenica 4 gennaio 2026):**\n- Il faro", "sabato 2 gennaio 2027 e domenica 3 gennaio 2027"), (WEEKEND, "Questo weekend (3-4 gennaio 2026) trovi Il faro.", "sabato 2 gennaio 2027"), (WEEKEND, "Sabato 3 gennaio 2026: Il faro, a Palazzo Reale.", "sabato 2 gennaio 2027"),
        (WEEKEND, "- **Il faro** – fino al 4 gennaio 2026", "2027"), (WEEKEND, "Questo weekend, cioè il 3 e 4 gennaio, c'è Il faro.", "sabato 2 gennaio 2027"), ("what's on in Milan this weekend?", "**This weekend (January 3-4, 2026):**\n- The lighthouse", "sabato 2 gennaio 2027"), ("che si fa a Milano?", "Questo fine settimana (sabato 3 e domenica 4 gennaio 2026) c'è Il faro.", "sabato 2 gennaio 2027"),
        (SABATO, "Il mercatino è sabato 3 gennaio 2026, dalle 9 alle 13.", "sabato 2 gennaio 2027"), (SABATO, "Sabato 3 gennaio c'è il mercatino in centro.", "il 3 gennaio 2027 è domenica"), ("la biblioteca domani è aperta?", "Domani, 31 dicembre 2025, è aperta dalle 9 alle 13.", "giovedì 31 dicembre 2026"),
        (FEBBRAIO, "Il prossimo sabato sera di febbraio è sabato 14 febbraio 2026 (San Valentino). Anche il sabato 21 e il 28 febbraio sono liberi.", "i sabati di febbraio 2027 sono il 6, il 13, il 20, il 27"), (FEBBRAIO, "Il secondo sabato di febbraio è il 14 febbraio 2026.", "il 13, il 20"), (FIERE, "- **Fiera del faro**: dal 12 al 14 febbraio 2026", "per febbraio 2027"),
        (JUVE, "La 17ª giornata è in programma nel weekend del 4-5 gennaio 2027.", "sabato 2 gennaio 2027-domenica 3 gennaio 2027 e sabato 9 gennaio 2027"), (JUVE, "Gioca nel fine settimana del 3-4 gennaio 2027.", "è domenica"), (JUVE, "Nel weekend dell'11-12 gennaio 2027 c'è Juventus – Verona.", "è lunedì"), (JUVE, "It's on the weekend of January 4-5, 2027.", "è lunedì"),
        (NAPOLI, "La prossima partita di cui ho notizia è: Atalanta – Napoli, domenica 20 dicembre 2026.", "non è la prossima"), (NAPOLI, "La prossima partita di cui ho notizia è:\n\n**Atalanta – Napoli**\n- domenica 20 dicembre 2026\n- su DAZN", "non è la prossima"), (NAPOLI, "**Prossima partita**\nAtalanta – Napoli, domenica 20 dicembre 2026", "non è la prossima"),
        (NAPOLI, "## Prossima partita del Napoli\n\n| Data | Partita |\n|---|---|\n| 20/12/2026 | Atalanta – Napoli |", "non è la prossima"), (NAPOLI, "Prossime partite:\n- domenica 20 dicembre 2026: Atalanta – Napoli\n- mercoledì 23 dicembre 2026: Napoli – Lecce", "non è la prossima"), ("su che canale la danno la partita del Napoli?", "Il Napoli gioca domenica 20 dicembre 2026 su DAZN.", "è già passato")):
    for pc in (False, True):
        ver(giusto in G.manca(s := detta(chiesto, pc), testo), f"torna indietro{' (sul PC)' if pc else ''}: «{testo[:90]}»", G.manca(detta(chiesto, pc), testo))
for chiesto, testo in (
        (WEEKEND, "**Mostre questo fine settimana (sabato 2 e domenica 3 gennaio 2027):**\n- Il faro"), (WEEKEND, "- **Il faro**, dal 3 gennaio 2026 al 30 giugno 2027"), (WEEKEND, "- **Il faro**, aperta dal 3 gennaio 2026"), (WEEKEND, "La mostra è stata inaugurata il 3 gennaio 2026 ed è ancora aperta."), (WEEKEND, "Orari aggiornati al 4 gennaio 2026: dalle 10 alle 19."),
        (WEEKEND, "L'anno scorso, sabato 3 gennaio 2026, c'erano due mostre: quest'anno una sola."), (WEEKEND, "Questo weekend 2 mostre, a 10 € l'una."), (LUNEDI, "Con l'orario in vigore dal 5 gennaio 2026 è aperta dalle 9 alle 13."), ("posso chiedere il bonus domani?", "Il bonus vale fino al 31 dicembre 2027 (D.L. 30 dicembre 2025, n. 199)."),
        ("domani scade l'affitto, posso disdire?", "Il contratto firmato il 31 dicembre 2025 dura un anno."), ("domani si rinnova l'abbonamento?", "Sì, si rinnova ogni anno: attivato il 31 dicembre 2025."), ("com'è andato il concerto di sabato?", "Il concerto di sabato 3 gennaio 2026 è andato bene."), ("le partite di sabato 3 gennaio 2026", "Sabato 3 gennaio 2026: Juventus – Verona."), ("gli incassi a gennaio", "- 15 gennaio 2026: 300 €"), ("la spesa del 3 gennaio", "3 gennaio 2026: 45,20 €."),
        ("scrivi una storia che comincia questo weekend", "Sabato 3 gennaio 2026 Aurora guardava il mare."), ("scrivimi una storia per bambini su un sabato di festa", "Domenica 4 gennaio Aurora trovò una stella."), (SABATO, "La rassegna è cominciata sabato 12 dicembre."), (SABATO, "Sabato 2 gennaio c'è il mercatino, domenica 3 gennaio il concerto."),
        (FEBBRAIO, "I sabati di febbraio sono il 6, il 13, il 20 e il 27 febbraio 2027."), (FEBBRAIO, "L'anno scorso la sala era libera sabato 14 febbraio 2026: per il 2027 chiedi."), ("a febbraio dove siamo andati?", "Il 14 febbraio 2026 a Lecce."), (FIERE, "Di solito la Fiera del faro è a metà mese (nel 2026: 12-14 febbraio 2026)."),
        (JUVE, "Gioca nel weekend del 2-3 gennaio 2027."), (JUVE, "Nel weekend del 9-10 gennaio 2027 c'è Juventus – Verona."), (JUVE, "Weekend del 2-4 gennaio 2027."), (JUVE, "Nel weekend di Pasqua (28-29 marzo 2027) non si gioca."), (JUVE, "Il weekend del 1° maggio 2027 si gioca."), (JUVE, "Nei weekend del 16-17 e 23-24 gennaio 2027 gioca in casa."), (JUVE, "Il weekend del 31 dicembre - 1 gennaio 2027 è di riposo."), (JUVE, "Nel weekend 4-5 gol a partita."),
        (NAPOLI, "**Prossima partita**\nNapoli – Verona, sabato 2 gennaio 2027\n\n**Ultima partita**\nAtalanta – Napoli, domenica 20 dicembre 2026"), (NAPOLI, "La prossima partita non ha ancora una data.\n\nL'ultima è stata Atalanta – Napoli, domenica 20 dicembre 2026."), (NAPOLI, "Prossima partita: da definire\nAtalanta – Napoli: 20 dicembre 2026"),
        (NAPOLI, "Nei prossimi tre giorni niente: Atalanta – Napoli era il 20 dicembre 2026."), ("quando è finita la mostra di Verdolini?", "La mostra è finita il 20 dicembre 2026."), ("quando ha giocato il Napoli?", "L'ultima partita è domenica 20 dicembre 2026."), ("quando apre la pista?", "È aperta dal 3 gennaio 2026, tutti i giorni.")):
    for pc in (False, True):
        ver(G.manca(detta(chiesto, pc), testo) == "" and G.lo_dice(detta(chiesto, pc), testo) == testo, f"resta com'e'{' (sul PC)' if pc else ''}: «{testo[:90]}»", G.manca(detta(chiesto, pc), testo) or G.lo_dice(detta(chiesto, pc), testo))
ver(G.manca(detta(PARTITE), "L'andata si è giocata domenica 4 gennaio.") == "", "in chat, senza l'anno, una data detta al passato resta")
ver("i sabati di febbraio 2027 sono il 6" in G.manca(detta("i sabati di febbraio", prima=("organizzo una festa, trovami una sala",)), "Sabato 14 febbraio 2026 è libera.") and G.manca(detta("i sabati di febbraio"), "Sabato 14 febbraio 2026: 300 €.") == "", "«i sabati di febbraio»: quelli che vengono solo se prima parlava di una cosa da organizzare")
ver(G.lo_dice(detta(WEEKEND), "Questo weekend (3-4 gennaio 2026) c'è Il faro.").endswith("Attenzione: il 3 gennaio 2026 è già passato.") or G.lo_dice(detta(WEEKEND), "Questo weekend (3-4 gennaio 2026) c'è Il faro.").endswith("Attenzione: il 4 gennaio 2026 è già passato."), "se la data di un anno fa resta, l'utente lo sa", G.lo_dice(detta(WEEKEND), "Questo weekend (3-4 gennaio 2026) c'è Il faro."))
for chiesto, giusta in ((FEBBRAIO, "i sabati di febbraio 2027 sono il 6, il 13, il 20, il 27."), ("un venerdì di marzo per la cena", "i venerdì di marzo 2027 sono il 5, il 12, il 19, il 26."), ("a saturday night in february", "i sabati di febbraio 2027"), ("un sabato del mese prossimo", "i sabati di gennaio 2027 sono il 2,"), ("sabato 13 febbraio", "sabato 13 febbraio 2027"), ("domenica vado al mare, a febbraio in montagna", "domenica 3 gennaio 2027")):
    ver(giusta in G.nota(chiesto), f"prima di cominciare lo sa: «{chiesto}»", G.nota(chiesto))
for cerca, chiesto, giusta in (("mostre Milano 3-4 gennaio 2026", WEEKEND, "mostre Milano 2-3 gennaio 2027"), ("mostre Milano sabato 3 e domenica 4 gennaio 2026", WEEKEND, "mostre Milano sabato 2 e domenica 3 gennaio 2027"), ("Milan exhibitions January 3-4, 2026", "what's on in Milan this weekend?", "Milan exhibitions January 2-3, 2027"), ("sala feste sabato 14 febbraio 2026", FEBBRAIO, "sala feste sabato 13 febbraio 2027"),
                               ("concerti Bari 30 dicembre 2025", "che concerti ci sono stasera a Bari?", "concerti Bari 30 dicembre 2026"), ("mostre Milano 2-3 gennaio 2027", WEEKEND, ""), ("mostre Milano 17-18 gennaio 2026", WEEKEND, ""), ("Napoli Verona 3 gennaio 2026 risultato", "com'è finita Napoli - Verona sabato?", ""), ("partite 20 dicembre 2026", NAPOLI, "")):
    ver(G.anno_giusto(cerca, chiesto) == (giusta or cerca), f"si cerca coi giorni giusti: «{cerca}»", G.anno_giusto(cerca, chiesto))

# La nota diceva tutti e due i fine settimana vicini, e l'AI dava le mostre di tutti e due (AI vera, 30/12/2026)
for storto in ("Questo weekend (3-4 gennaio 2026) trovi Il faro.", "**Mostre a Milano questo fine settimana (sabato 3 e domenica 4 gennaio 2026):**\n- Il faro"):
    nota = G.manca(detta(WEEKEND), storto)
    ver("sabato 2 gennaio 2027" in nota and "domenica 3 gennaio 2027" in nota and "9 gennaio" not in nota and "26 dicembre" not in nota, f"la nota dice solo il fine settimana che vuole: «{storto[:50]}»", nota)
# «Ultimo suona a Roma sabato 4 luglio 2026», detto il 30 dicembre: «ultimo» era preso per «l'ultimo», e la data passata restava come se dovesse venire (AI vera, 30/12/2026)
PASSATO = "Ultimo suona a Roma **sabato 4 luglio 2026** al quartiere Tor Vergata. Biglietti da circa 59 a circa 100 euro."
for chiesto in ("quando suona Ultimo a Roma e quanto costano i biglietti?", "quanto costano i biglietti per Ultimo a Roma?", "quando c'è il concerto di Ultimo a Roma?", "dove canta Ultimo quest'estate?"):
    s = detta(chiesto)
    nota = G.manca(s, PASSATO)
    ver("4 luglio 2026" in nota and "4 luglio 2026" in G.lo_dice(s, PASSATO)[len(PASSATO):], f"Ultimo e' un cantante, e la data e' passata: «{chiesto}»", (nota, G.lo_dice(s, PASSATO)))
    ver(G.manca(detta(chiesto), "Ultimo suona a Roma sabato 3 luglio 2027, biglietti da 59 euro.") == "", f"una data che deve venire resta: «{chiesto}»")
# «(il Raduno degli Ultimi)»: quell'«ultimi» era preso per una cosa gia' stata, e del concerto di sei mesi fa non se ne accorgeva nessuno (AI vera su un computer vero, 31/12/2026)
for chiesto, passato in (("quando suona Ultimo a Roma e quanto costano i biglietti?", 'Ultimo suona a Roma sabato 4 luglio 2026, alla Vela di Calatrava a Tor Vergata ("il Raduno degli Ultimi").\n\nBiglietti da 49 a 99 €.\n\n(Fonte: 15 luglio 2025)'),
                         ("quando suona Ultimo a Roma?", "Ultimo suona a Roma sabato 4 luglio 2026, per il Raduno degli Ultimi."), ("quando c'è L'ultimo ballo a Lecce?", "«L'ultimo ballo» si tiene sabato 12 dicembre 2026 al teatro Verdolini."), ("quando c'è L'ultimo ballo a Lecce?", '"L\'ultimo ballo" è sabato 12 dicembre 2026.')):
    ver("è già passato" in G.manca(detta(chiesto), passato), f"fra virgolette e' un nome, e la data e' passata: «{passato[:60]}»", G.manca(detta(chiesto), passato))
for chiesto, giusto in (("quando c'è L'ultimo ballo a Lecce?", "«L'ultimo ballo» è stato sabato 12 dicembre 2026."), ("quando c'è L'ultimo ballo a Lecce?", "«L'ultimo ballo» si tiene sabato 16 gennaio 2027."), ("quando suona Ultimo a Roma?", "Ultimo ha già suonato al Raduno degli Ultimi, sabato 4 luglio 2026."),
                        ("quando suonano i Verdolini?", "Gli ultimi concerti sono sabato 12 dicembre 2026: altre date non ce ne sono.")):
    ver(G.manca(detta(chiesto), giusto) == "", f"detta al passato, o ancora da venire, resta: «{giusto[:60]}»", G.manca(detta(chiesto), giusto))
for chiesto, testo in (("quanto costano i biglietti del museo?", "Il biglietto costa 12 €: è il prezzo in vigore dal 4 luglio 2026."), ("quanto costano i biglietti per l'acquario?", "Il biglietto è di 25 € (listino del 4 luglio 2026)."), ("quanto costavano i biglietti per i Verdolini?", "I Verdolini hanno suonato il 4 luglio 2026, a 30 €."),
                       ("quando ha suonato Ultimo a Roma?", "Ultimo ha suonato a Roma sabato 4 luglio 2026."), ("quando è stato l'ultimo concerto dei Verdolini?", "L'ultimo concerto dei Verdolini è stato sabato 4 luglio 2026."), ("quando suonano i Verdolini?", "L'ultimo concerto era sabato 4 luglio 2026: per ora non ci sono altre date.")):
    ver(G.manca(detta(chiesto), testo) == "" and G.lo_dice(detta(chiesto), testo) == testo, f"l'ultimo concerto di qualcuno resta l'ultimo: «{testo[:60]}»", G.manca(detta(chiesto), testo) or G.lo_dice(detta(chiesto), testo))

# «il saldo il 4 dicembre (ieri)», scritto il 31
cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 31, 10, 0))
for testo, giusto in (("L'acconto il 10 luglio e il saldo il 4 dicembre (ieri).", "L'acconto il 10 luglio e il saldo il 4 dicembre."), ("Il 30 dicembre (ieri) e il 1 gennaio 2027 (domani).", "Il 30 dicembre (ieri) e il 1 gennaio 2027 (domani)."), ("Il 5 gennaio 2027 (oggi) apre.", "Il 5 gennaio 2027 apre."),
                      ("Il 40 gennaio (ieri).", "Il 40 gennaio."), ("Il 4 dicembre (venerdì).", "Il 4 dicembre (venerdì)."), ("", ""), (None, None)):
    ver(G.senza_ieri(testo) == giusto, f"ieri, oggi, domani fra parentesi: {testo}", G.senza_ieri(testo))
ver(G.lo_dice(detta("quando scade la tari?"), "Il saldo era il 4 dicembre (ieri), mi risulta.").startswith("Il saldo era il 4 dicembre, mi"), "e nella risposta che parte")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
