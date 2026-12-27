"""«Per ognuno scrivi chi è, che corso è e quando scade», dentro a una lettera (app/elenco_nella_lettera.py, 26/12/2026). Con un'AI vera la seconda lettera sbagliata passava in silenzio, con la data giusta
accanto a una persona che non esiste. Niente AI, niente rete; le richieste intere girano in una casa finta."""
import copy
import re
import time

import casa_finta as C
import carte_finte as CF
import docx
from app import elenco_nella_lettera as E, entro_quando as Q, note_tradotte, una_riga_ognuno as U

ver, OGGI = C.ver, CF.OGGI


def stato(carte, chiesto, cartella="Carte"):
    s = {"documenti_letti": CF.lette(carte, cartella)}
    Q.segna(s, chiesto, list(s["documenti_letti"].items()), OGGI)
    return s


def lettera(elenco, saluto="Spett.le Studio Verdolini,", fine="Grazie.\nCordiali saluti\nNadia Ferri"):
    return {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": f"{saluto}\nvi scrivo per questi:\n{elenco}\n\n{fine}"}]}


testo = lambda a: a["sezioni"][0]["testo"]  # noqa: E731
dentro = lambda a: [r for r in testo(a).split("\n") if re.search(r"\d{4}", r)]  # noqa: E731

# ---- il lavoro vero: gli attestati
VOCE = lambda chi, corso, quando: f"{chi} – corso {corso} – scadenza {quando}"  # noqa: E731
GIUSTE = [VOCE(*CF.SETTE[i]) for i in (0, 1, 2)]
SBAGLIATA = [GIUSTE[0], GIUSTE[2], VOCE("Marco Brini", "antincendio", "14/06/2027"), VOCE(*CF.SETTE[4]), VOCE(*CF.SETTE[5])]
BRINI = [GIUSTE[0], VOCE("Marco Brini", "antincendio", "12/02/2027"), GIUSTE[2]]
for che, foglio in (("senza foglio", None), ("dopo il foglio", {"formato": "excel", "titolo": "x", "fogli": [{"nome": "a", "righe": [CF.TESTA_ACERO, *CF.SETTE]}]}), ("dopo un foglio corretto dall'app", CF.FOGLIO_ACERO)):
    s = stato(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, "Attestati")
    if foglio:
        for _ in range(2):
            U.nel_foglio(s, CF.ATTESTATI_CHIESTO, copy.deepcopy(foglio), OGGI)
    no = Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*SBAGLIATA), OGGI)
    ver(no.startswith("NON CREATO ANCORA") and "\n".join(f"{i}. {v}" for i, v in enumerate(GIUSTE, 1)) in no and "Manca quello di «scan0021.pdf», 12/02/2027 (Marco Bruni – primo soccorso)" in no, f"{che}: si ferma, con l'elenco giusto gia' scritto", no)
    a = CF.lettera_acero(*BRINI)
    prima = testo(a)
    ver(Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a, OGGI) == "" and testo(a) == testo(CF.lettera_acero(*GIUSTE)), f"{che}: la seconda volta la mette a posto l'app, e il resto della lettera resta com'era", (testo(a), prima))
    ver("Marco Bruni – corso primo soccorso" in s.get("nota_della_lettera", "") and U.nel_foglio(s, CF.ATTESTATI_CHIESTO, a, OGGI)[1].startswith(" ATTENZIONE") and "nota_della_lettera" not in s and not U.verita(s, "Fatto."), f"{che}: e l'AI sa che cosa c'e' dentro", s.get("nota_della_lettera"))
    no = Q.nella_lettera({**s, "scadenze_dette": None}, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*BRINI), OGGI)
    ver(no.startswith("NON CREATO ANCORA") and "In «scan0021.pdf» non c'e' scritto «Marco Brini – antincendio» ma «Marco Bruni – primo soccorso»" in no, f"{che}: le date sono giuste, la persona no", no)
    ver(Q.nella_lettera({**s, "scadenze_dette": None}, CF.ATTESTATI_CHIESTO, a := CF.lettera_acero(*GIUSTE), OGGI) == "" and testo(a) == testo(CF.lettera_acero(*GIUSTE)), f"{che}: quella giusta passa, e non si tocca")

# ---- le lettere scritte davvero da un'AI il 27/12/2026: una nota fra parentesi in fondo alla riga, due elenchini coi titoletti, le parti spedite come un testo solo senza la «]» in fondo
CORPO = lambda righe: ("Egregio Centro Formazione Verdolini,\n\nVi scrivo per chiedere di rifare questi corsi, già scaduti o in scadenza entro il 31 marzo 2027:\n\n" + righe  # noqa: E731
                       + "\n\nVi preghiamo di organizzare i nuovi corsi al più presto.\n\nCordiali saluti,\nNadia Ferri\nFalegnameria Ferri")
TRATTINO = lambda chi, corso, quando: f"{chi} - {corso} - scadenza {quando}"  # noqa: E731
NOTE = "\n".join((f"1. {TRATTINO(*CF.SETTE[0])} (già scaduto)", f"2. {TRATTINO(*CF.SETTE[1])}", f"3. {TRATTINO(*CF.SETTE[2])} (scade entro il 31/03/2027)", f"4. {TRATTINO(*CF.SETTE[3])} (non scade entro il 31/03/2027)"))
DUE = ("1. Corso già scaduto:\n   - " + VOCE(*CF.SETTE[3]) + "\n   - " + VOCE(*CF.SETTE[5]) + "\n\n2. Corsi in scadenza entro il 31 marzo 2027:\n   - " + VOCE(*CF.SETTE[5]) + " (oltre il 31/03/2027)\n   - " + VOCE(*CF.SETTE[3])
       + " (oltre il 31/03/2027)")
for che, righe, attese in (("una nota fra parentesi in fondo alle righe", NOTE, [f"1. {TRATTINO(*CF.SETTE[0])} (già scaduto)", f"2. {TRATTINO(*CF.SETTE[1])}", f"3. {TRATTINO(*CF.SETTE[2])} (scade entro il 31/03/2027)"]),
                           ("due elenchini coi loro titoletti", DUE, ["1. Corso già scaduto:", f"   - {VOCE(*CF.SETTE[0])}", "", "2. Corsi in scadenza entro il 31 marzo 2027:", f"   - {VOCE(*CF.SETTE[1])}", f"   - {VOCE(*CF.SETTE[2])}"])):
    for come in ("le parti in un elenco", "le parti in un testo solo, senza la «]» in fondo"):
        parti = [{"titolo": "", "testo": CORPO(righe)}]
        fatta = lambda: {"formato": "word", "titolo": "Lettera", "sezioni": copy.deepcopy(parti) if come.endswith("elenco") else __import__("json").dumps(parti, ensure_ascii=False)[:-1]}  # noqa: E731
        s = stato(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, "Attestati")
        for _ in range(2):   # il foglio e' gia' fatto, come nel lavoro vero
            U.nel_foglio(s, CF.ATTESTATI_CHIESTO, copy.deepcopy(CF.FOGLIO_ACERO), OGGI)
        no = Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, fatta(), OGGI)
        ver(no.startswith("NON CREATO ANCORA: l'elenco non e' quello") and "In tutto sono 3" in no, f"{che}, {come}: si ferma, con l'elenco giusto gia' scritto", no[:300])
        a = fatta()
        ver(Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a, OGGI) == "" and isinstance(a["sezioni"], list) and a["sezioni"][0]["testo"] == CORPO("\n".join(attese)) and not U.verita(s, "Fatto."),
            f"{che}, {come}: la seconda volta la mette a posto l'app, tutta", a["sezioni"] if isinstance(a["sezioni"], str) else a["sezioni"][0]["testo"])
# tre date giuste, e accanto a ognuna la persona e il corso di un altro attestato (AI vera, 27/12/2026: passava)
ALTRI = lambda chi, corso, quando: f"   - {chi}: corso {corso}, scadenza {quando}"  # noqa: E731
MISTA = ("1. Corso già scaduto:\n" + ALTRI("Marco Bruni", "uso del carrello elevatore", "06/11/2026") + "\n\n2. Corsi in scadenza entro il 31/03/2027:\n" + ALTRI("Denis Galli", "antincendio", "18/03/2027") + "\n" + ALTRI("Michela Bruni", "primo soccorso", "12/02/2027"))
s = stato(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, "Attestati")
for _ in range(2):
    U.nel_foglio(s, CF.ATTESTATI_CHIESTO, copy.deepcopy(CF.FOGLIO_ACERO), OGGI)
fatta = lambda: {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": CORPO(MISTA)}]}  # noqa: E731
no = Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, fatta(), OGGI)
ver(no.startswith("NON CREATO ANCORA") and "ma «Denis Galli – lavori in quota»" in no and "ma «Marco Bruni – primo soccorso»" in no, "date giuste accanto a persone sbagliate: si ferma", no)
a = fatta()
ver(Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a, OGGI) == "" and testo(a) == CORPO("1. Corso già scaduto:\n" + ALTRI(*CF.SETTE[0]) + "\n\n2. Corsi in scadenza entro il 31/03/2027:\n" + ALTRI(*CF.SETTE[1]) + "\n" + ALTRI(*CF.SETTE[2])), "e la seconda volta la mette a posto l'app", testo(a))
giusta = {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": CORPO("Già scaduti:\n- " + VOCE(*CF.SETTE[0]) + "\n\nIn scadenza entro il 31 marzo 2027:\n- " + VOCE(*CF.SETTE[1]) + "\n- " + VOCE(*CF.SETTE[2]))}]}
ver(Q.nella_lettera(stato(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, "Attestati"), CF.ATTESTATI_CHIESTO, a := copy.deepcopy(giusta), OGGI) == "" and a == giusta, "due elenchini giusti coi loro titoletti: passa, e non si tocca")
ver(E._voce("1. Marco Bruni – primo soccorso (12/02/2027)", OGGI)["giorno"].year == 2027 and E._voce("- Denis Galli – lavori in quota – 06/11/2026 (già scaduto);", OGGI)["fondo"] == ";", "la data fra parentesi resta la data; dopo la nota il punto e virgola resta")
# ---- «rifare entro marzo i corsi già scaduti», «…e quelli che scadono entro il 31/03»: alla lettera giusta l'app non toglie e non chiede righe (27/12/2026)
BASE = ("Nei Documenti c'è la cartella Attestati, con i corsi sulla sicurezza dei miei operai. Bisogna aprirli. {}Scrivimi una lettera in Word per il Centro Formazione Verdolini dove chiedo di rifare {}: "
        "per ognuno scrivi chi è, che corso è e quando scade. La firmo io, Nadia Ferri.")
for quali, voci in (("entro marzo i corsi già scaduti", GIUSTE[:1]), ("al più presto, comunque entro febbraio, i corsi che sono scaduti", GIUSTE[:1]), ("i corsi già scaduti e quelli che scadono entro il 31/03", GIUSTE), ("i corsi scaduti o che scadono entro 100 gg", GIUSTE),
                    ("i corsi già scaduti e quelli che scadono nei prossimi tre mesi", GIUSTE), ("the courses that have expired or expire before the end of March", GIUSTE)):
    for prima in ("", "Dimmi quali corsi sono scaduti. "):
        chiesto = BASE.format(prima, quali)
        s = stato(CF.ATTESTATI, chiesto, "Attestati")
        a = CF.lettera_acero(*voci)
        ver(Q.nella_lettera(s, chiesto, a, OGGI) == "" and Q.nella_lettera(s, chiesto, a, OGGI) == "" and testo(a) == testo(CF.lettera_acero(*voci)), f"«{prima}…{quali}»: la lettera giusta passa, e nemmeno alla seconda l'app le tocca l'elenco", (testo(a), Q.del_documento(chiesto, "lettera", OGGI)))
        in_fondo = U.verita({**s, "creati_qui": {"x Lettera richiesta rifacimento corsi": 1}}, "Ho scritto la lettera.")
        ver(not in_fondo, f"«{prima}…{quali}»: e in fondo alla risposta non si dice che mancano righe", in_fondo)
# chi conta le righe (una_riga_ognuno.py): con un limite che non si sa leggere non dice «li vuole tutti», e nemmeno «solo gli scaduti»
for frase, quali in (("Fammi un foglio Excel con i corsi scaduti o che scadono entro 100 gg.", (False, None)), ("Fammi un foglio Excel con i corsi che scadono entro il 15.", (False, None)),
                     ("Fammi un foglio Excel con i corsi scaduti.", (True, {"scaduti": True, "entro": None, "validi": False})), ("Fammi un foglio Excel con i corsi che scadono entro il mese prossimo.", (True, {"scaduti": False, "entro": CF.G(31, 1, 2027), "validi": False})),
                     ("Fammi un foglio Excel con tutti i corsi.", (True, None))):
    ver(U._tutti_o_quali(frase, OGGI) == quali, f"quali vuole nel foglio: «{frase}»", U._tutti_o_quali(frase, OGGI))

# ---- altri mestieri, altri modi di scrivere l'elenco. (che cosa sono, la richiesta, i documenti: [chi, che cosa, quando], come sono scritti, com'e' fatta una riga, scritta giusta)
D = lambda quando: "/".join(quando.split("/"))  # noqa: E731
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
LUNGA = lambda q: f"{int(q[:2])} {MESI[int(q[3:5]) - 1]} {q[6:]}"  # noqa: E731
MESTIERI = {
    "i furgoni": ("Leggi i libretti dei furgoni e scrivimi una lettera in Word per l'officina: chiedo di rifare le revisioni già scadute e quelle che scadono entro il 31 marzo 2027, per ognuna il furgone, la targa e la data",
                  [("Furgone Rosso", "GA118KL", "03/12/2026"), ("Furgone Blu", "GB231MN", "15/02/2027"), ("Furgone Verde", "GC640PQ", "20/03/2027"), ("Furgone Bianco", "GD057RS", "11/09/2027"), ("Furgone Giallo", "GE305TV", "02/06/2028")],
                  "Veicolo: {0}\nTarga: {1}\nRevisione valida fino al {2}", lambda c, k, q: f"- {c} (targa {k}), scade il {q};"),
    "la palestra": ("Guarda le schede dei soci e scrivi una mail alla segreteria con gli abbonamenti scaduti e quelli che scadono entro marzo: chi è, che abbonamento ha e quando scade",
                    [("Anna Verdi", "nuoto", "30/11/2026"), ("Luca Moretti", "sala pesi", "12/01/2027"), ("Sara Conti", "yoga", "28/02/2027"), ("Piero Fanti", "nuoto", "30/06/2027")],
                    "PALESTRA OLIMPIA\nSocio: {0}\nAbbonamento: {1}\nScadenza: {2}", lambda c, k, q: f"• {c}: {k}, {q}"),
    "le polizze": ("Nella cartella ci sono le polizze di casa. Scrivimi una lettera per l'agenzia dove chiedo il rinnovo di quelle scadute e di quelle in scadenza entro il 31 marzo 2027, con l'intestatario, la polizza e la scadenza",
                   [("Rosa Valli", "incendio e furto", "01/12/2026"), ("Bruno Testa", "infortuni", "15/01/2027"), ("Ada Riva", "vita", "31/03/2027"), ("Carlo Neri", "viaggi", "01/08/2027")],
                   "Contraente: {0}\nTipo di polizza: {1}\nScade il {2}", lambda c, k, q: f"Intestatario: {c}, Polizza: {k}, Scadenza: {q}"),
    "gli estintori": ("Leggi i cartellini degli estintori e prepara una comunicazione in Word per la ditta: elenca quelli già scaduti e quelli che scadono entro fine febbraio 2027, con il posto, il numero e la scadenza",
                      [("Scala B", "matricola 4471", "20/11/2026"), ("Garage", "matricola 4480", "10/01/2027"), ("Portineria", "matricola 4492", "27/02/2027"), ("Cantina", "matricola 4503", "30/05/2027")],
                      "ESTINTORE\nPosizione: {0}\nNumero: {1}\nScadenza: {2}", lambda c, k, q: f"* {c} | {k} | {q}"),
    "i certificati dei ragazzi": ("Leggi i certificati medici e scrivi una lettera alle famiglie, in Word, con quelli scaduti e quelli che scadono entro 60 giorni: il ragazzo, lo sport e la scadenza",
                                  [("Denis Galli", "calcio", "05/12/2026"), ("Marta Neri", "pallavolo", "20/01/2027"), ("Ivo Sala", "nuoto", "10/02/2027"), ("Nora Bassi", "atletica", "01/10/2027")],
                                  "Si certifica che {0}\nè idoneo per lo sport: {1}\nValido fino al {2}", lambda c, k, q: f"#) {c}, {k}: {LUNGA(q)}"),
    "i libri in prestito": ("Guarda i prestiti e scrivi un sollecito in Word al centro sociale coi libri già scaduti e quelli che scadono entro il 15 gennaio 2027: chi ce l'ha, il titolo e la data",
                            [("Elsa Prati", "Il mare di notte", "10/12/2026"), ("Ugo Bellini", "La casa sul fiume", "30/12/2026"), ("Ines Caruso", "Vento di marzo", "14/01/2027"), ("Walter Pozzo", "Le stagioni", "28/02/2027")],
                            "BIBLIOTECA\nPrestato a: {0}\nTitolo: {1}\nDa riconsegnare, scadenza {2}", lambda c, k, q: f"– {c} – «{k}» – {q}"),
    "i contratti d'affitto": ("Leggi i contratti e scrivimi una lettera per l'avvocato con quelli scaduti e quelli che scadono entro la fine di marzo: l'inquilino, l'appartamento e quando scade",
                              [("Teresa Orsini", "interno 4", "30/11/2026"), ("Marco Bruni", "interno 7", "31/01/2027"), ("Livia Sarti", "interno 9", "28/02/2027"), ("Piero Conti", "interno 2", "31/12/2029")],
                              "Conduttore: {0}\nUnità: {1}\nIl contratto scade il {2}", lambda c, k, q: f"{c} - {k} - scade il {q}."),
    "le medicine": ("Ho fotografato le scatole delle medicine. Scrivi una lettera alla farmacia con quelle scadute e quelle che scadono entro il 31 gennaio 2027: il nome, il lotto e la scadenza",
                    [("Sciroppo Belsole", "lotto A118", "01/10/2026"), ("Pastiglie Acquachiara", "lotto B231", "31/12/2026"), ("Crema Verdalba", "lotto C640", "20/01/2027"), ("Gocce Pontelungo", "lotto D057", "30/09/2028")],
                    "Prodotto: {0}\nLotto: {1}\nScadenza: {2}", lambda c, k, q: f"- **{c}** ({k}) – {q}"),
    "the courses, in English": ("Read the certificates and write a letter in Word to the training centre asking to redo the courses that have expired and those that expire by March 31, 2027: who, which course and the date",
                                [("Emma Stone", "first aid", "10/11/2026"), ("Liam Brook", "fire safety", "15/01/2027"), ("Noah Field", "forklift", "20/03/2027"), ("Olivia Marsh", "first aid", "01/12/2028")],
                                "TRAINING CENTRE\nAwarded to: {0}\nCourse: {1}\nValid until: {2}", lambda c, k, q: f"{c} – {k} – {q}"),
    "i patentini": ("Leggi i patentini e fammi una lettera in Word al consorzio coi patentini scaduti e quelli in scadenza entro aprile 2027. Per ognuno nome, patentino, scadenza",
                    [("Gino Prato", "trattore", "02/11/2026"), ("Olga Riva", "fitosanitari", "18/02/2027"), ("Dario Campi", "motosega", "30/04/2027"), ("Silvia Orti", "trattore", "15/07/2029")],
                    "Rilasciato a: {0}\nAbilitazione: {1}\nDa rinnovare entro il {2}", lambda c, k, q: f"Nome: {c}; Patentino: {k}; Scadenza: {q}"),
}
def in_fila(riga, voci):
    return "\n".join(riga(*x).replace("#)", f"{n})") for n, x in enumerate(voci, 1))


for nome, (chiesto, roba, forma, riga) in MESTIERI.items():
    carte = {f"carta {i}.pdf": forma.format(*x) for i, x in enumerate(roba)}
    s = stato(carte, chiesto)
    sue = [x for x in roba[:3]]
    ver([d.split("/")[-1] for d, _g in Q.voluti(s["scadenze_lette"], Q.del_documento(chiesto, "lettera", OGGI)[0], OGGI)] == ["carta 0.pdf", "carta 1.pdf", "carta 2.pdf"], f"{nome}: ci vanno i primi tre", (s.get("scadenze_lette"), Q.del_documento(chiesto, "lettera", OGGI)))
    giusta = lettera(in_fila(riga, sue))
    ver(Q.nella_lettera(dict(s), chiesto, a := copy.deepcopy(giusta), OGGI) == "" and a == giusta, f"{nome}: quella giusta passa", Q.nella_lettera(dict(s), chiesto, copy.deepcopy(giusta), OGGI))
    no = Q.nella_lettera(s, chiesto, lettera(in_fila(riga, (sue[0], sue[2], roba[3]))), OGGI)
    ver(no.startswith("NON CREATO ANCORA") and all(r.replace("**", "").rstrip(";.") in no.replace("**", "") for r in in_fila(riga, sue).split("\n")), f"{nome}: ne manca una e una e' di troppo, e l'elenco giusto e' pronto", no)
    a = lettera(in_fila(riga, (sue[0], ("Marco Brini", sue[2][1], sue[1][2]), sue[2])))   # la data di uno, col nome di uno che non c'e' e la cosa di un altro
    ver(Q.nella_lettera(s, chiesto, a, OGGI) == "" and [x.replace("**", "") for x in dentro(a)] == [x.replace("**", "") for x in dentro(giusta)], f"{nome}: la seconda volta la mette a posto l'app", (dentro(a), dentro(giusta)))

# ---- le parole intorno alla data, i numeri davanti, le righe vuote, l'ordine
s0 = lambda: stato(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, "Attestati")  # noqa: E731


def corretta(elenco, foglio=False):
    s, a = {**s0(), "scadenze_dette": True}, lettera(elenco)
    if foglio:
        U.nel_foglio(s, CF.ATTESTATI_CHIESTO, {"formato": "excel", "titolo": "x", "fogli": [{"nome": "a", "righe": [CF.TESTA_ACERO, *CF.SETTE]}]}, OGGI)
    Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a, OGGI)
    return testo(a).split("vi scrivo per questi:\n")[1].split("\n\nGrazie")[0]


for che, elenco, giusto in (
        ("«scaduto il» non si dice di uno che deve ancora scadere", "1. Denis Galli – lavori in quota – scaduto il 06/11/2026\n2. Michela Bruni – primo soccorso – scade il 18/03/2027", "1. Denis Galli – lavori in quota – scaduto il 06/11/2026\n2. Marco Bruni – primo soccorso – scade il 12/02/2027\n3. Michela Bruni – primo soccorso – scade il 18/03/2027"),
        ("con una riga vuota in mezzo", "- Denis Galli – lavori in quota – 06/11/2026\n\n- Michela Bruni – primo soccorso – 18/03/2027", "- Denis Galli – lavori in quota – 06/11/2026\n\n- Marco Bruni – primo soccorso – 12/02/2027\n\n- Michela Bruni – primo soccorso – 18/03/2027"),
        ("i segni in fondo alle righe", "- Denis Galli, lavori in quota, 06/11/2026;\n- Michela Bruni, primo soccorso, 18/03/2027.", "- Denis Galli, lavori in quota, 06/11/2026;\n- Marco Bruni, primo soccorso, 12/02/2027;\n- Michela Bruni, primo soccorso, 18/03/2027."),
        ("in un ordine suo: quella nuova va in fondo", "- Michela Bruni – primo soccorso – 18/03/2027\n- Denis Galli – lavori in quota – 06/11/2026", "- Michela Bruni – primo soccorso – 18/03/2027\n- Denis Galli – lavori in quota – 06/11/2026\n- Marco Bruni – primo soccorso – 12/02/2027"),
        ("una scritta due volte", "- Denis Galli – lavori in quota – 06/11/2026\n- Denis Galli – lavori in quota – 06/11/2026\n- Michela Bruni – primo soccorso – 18/03/2027", "- Denis Galli – lavori in quota – 06/11/2026\n- Marco Bruni – primo soccorso – 12/02/2027\n- Michela Bruni – primo soccorso – 18/03/2027"),
        ("le date scritte a parole", "- Denis Galli: lavori in quota (scaduto il 6 novembre 2026)\n- Michela Bruni: primo soccorso (scade il 18 marzo 2027)", "- Denis Galli: lavori in quota (scaduto il 6 novembre 2026)\n- Marco Bruni: primo soccorso (scade il 12 febbraio 2027)\n- Michela Bruni: primo soccorso (scade il 18 marzo 2027)"),
        ("un nome accorciato va bene, se il foglio dice chi e'", "- D. Galli – lavori in quota – 06/11/2026\n- Michela Bruni – primo soccorso – 18/03/2027\n- Marco Bruni – primo soccorso – 14/06/2027", "- D. Galli – lavori in quota – 06/11/2026\n- Marco Bruni – primo soccorso – 12/02/2027\n- Michela Bruni – primo soccorso – 18/03/2027")):
    ver(corretta(elenco, "foglio" in che) == giusto, che, corretta(elenco, "foglio" in che))

# ---- due corsi che scadono lo stesso giorno, e nella lettera uno solo: le date tornano, le persone no
STESSO = {**CF.ATTESTATI, "scan0030.pdf": CF.ATTESTATI["scan0021.pdf"].replace("MARCO BRUNI", "TERESA ORSINI").replace("PRIMO SOCCORSO", "ANTINCENDIO")}
assert STESSO["scan0030.pdf"].count("TERESA ORSINI") == 1 and "12/02/2027" in STESSO["scan0030.pdf"]
s = stato(STESSO, CF.ATTESTATI_CHIESTO, "Attestati")
no = Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*GIUSTE), OGGI)
ver(no.startswith("NON CREATO ANCORA") and "Manca quello di «scan0030.pdf», 12/02/2027 (Teresa Orsini – antincendio)" in no and "In tutto sono 4" in no, "due con la stessa scadenza, e uno solo nell'elenco", no)
Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a := CF.lettera_acero(*GIUSTE), OGGI)
ver([r[3:] for r in dentro(a) if r[:1].isdigit()] == [GIUSTE[0], GIUSTE[1], VOCE("Teresa Orsini", "antincendio", "12/02/2027"), GIUSTE[2]], "e la seconda volta ci sono tutti e quattro", dentro(a))
ver(Q.nella_lettera(stato(STESSO, CF.ATTESTATI_CHIESTO, "Attestati"), CF.ATTESTATI_CHIESTO, CF.lettera_acero(*GIUSTE, VOCE("Teresa Orsini", "antincendio", "12/02/2027")), OGGI) == "", "con tutti e due passa")

# ---- scritti con altre parole, ma sono loro: non si ferma
for che, voci in (("coi titoli davanti", [VOCE("sig. Denis Galli", "lavori in quota", "06/11/2026"), VOCE("dott. Marco Bruni", "primo soccorso", "12/02/2027"), VOCE("dott.ssa Michela Bruni", "primo soccorso", "18/03/2027")]),
                  ("prima il cognome", [VOCE("Galli Denis", "lavori in quota", "06/11/2026"), VOCE("Bruni Marco", "primo soccorso", "12/02/2027"), VOCE("Bruni Michela", "primo soccorso", "18/03/2027")]),
                  ("con le maiuscole", [VOCE("DENIS GALLI", "LAVORI IN QUOTA", "06/11/2026"), VOCE("MARCO BRUNI", "PRIMO SOCCORSO", "12/02/2027"), VOCE("MICHELA BRUNI", "PRIMO SOCCORSO", "18/03/2027")]),
                  ("il corso detto in un altro modo", [VOCE("Denis Galli", "quota", "06/11/2026"), VOCE("Marco Bruni", "primo soccorso", "12/02/2027"), VOCE("Michela Bruni", "primo soccorso", "18/03/2027")]),
                  ("con una parola in piu' in fondo", [f"{v}, da rifare" for v in GIUSTE])):
    for foglio in (False, True):
        s = s0()
        if foglio:
            U.nel_foglio(s, CF.ATTESTATI_CHIESTO, {"formato": "excel", "titolo": "x", "fogli": [{"nome": "a", "righe": [CF.TESTA_ACERO, *CF.SETTE]}]}, OGGI)
        ver(Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*voci), OGGI) == "", f"va bene: {che}{', dopo il foglio' if foglio else ''}", Q.nella_lettera({**s, "scadenze_dette": None}, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*voci), OGGI))

# ---- quando non si capisce: la lettera nasce, e in fondo si dice
PROSA = "Vi chiedo di rifare il corso di Denis Galli, scaduto il 06/11/2026.\nPiù avanti toccherà a Teresa Orsini: il suo attestato scade il 21/01/2028."
s = {**s0(), "creati_qui": {"application/word Lettera": ""}}
no = Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, lettera(PROSA), OGGI)
ver(no.startswith("NON CREATO ANCORA") and "Manca quello di «scan0021.pdf», 12/02/2027, quello di «doc-4471.pdf», 18/03/2027" in no and "Non ci va quello di «scan0022.pdf», 21/01/2028" in no, "senza un elenco: si ferma, e dice quali", no)
ver(Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a := lettera(PROSA), OGGI) == "" and PROSA in testo(a), "la seconda volta passa com'e'")
nota = U.verita(s, "Ho scritto la lettera per il centro.")
ver(nota == "Attenzione: in «Lettera» queste righe non ci sono: «scan0021.pdf», «doc-4471.pdf».\n\nAttenzione: in «Lettera» queste righe sono di troppo: «scan0022.pdf»." or "scan0021.pdf" in nota and "di troppo: " in nota, "e in fondo si dice chi manca, e chi e' di troppo", nota)
ver(note_tradotte.nella_sua("I wrote the letter for the training centre, as you asked me to do.\n\n" + nota, "").count("Note: ") == 2, "anche in un'altra lingua", note_tradotte.nella_sua("I wrote the letter for the training centre, as you asked me to do.\n\n" + nota, ""))
s["righe_dei_documenti"] = {"Documenti/Attestati/scan0021.pdf": (["Marco Bruni", "primo soccorso", "12/02/2027"], CF.G(12, 2, 2027))}
Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, lettera(PROSA), OGGI)
ver("«Marco Bruni – primo soccorso (scan0021.pdf)»" in U.verita(s, "Ho scritto la lettera.") and "Marco Bruni" not in U.verita(s, "Nella lettera manca Marco Bruni, il primo soccorso."), "col nome, se il foglio lo dice; e se la risposta lo dice gia' non si ripete", U.verita(s, "Ho scritto la lettera."))
ver(Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*GIUSTE, titolo="Lettera"), OGGI) == "" and not U.verita(s, "Fatto."), "rifatta giusta: non c'e' piu' niente da dire", U.verita(s, "Fatto."))

# ---- dove l'app non ci mette mano
VALIDE = "- Denis Galli – lavori in quota – 06/11/2026"
for che, chiesto, elenco in (
        ("solo quelli di uno", CF.ATTESTATI_CHIESTO.replace("per ognuno scrivi", "ma solo i due più urgenti. Scrivi"), VALIDE),
        ("un elenco senza condizioni", "Leggi gli attestati e scrivi una lettera in Word al centro coi corsi dei miei operai", VALIDE),
        ("la condizione e' dello spostamento", "Sposta gli attestati scaduti in Vecchi. Poi scrivi una lettera in Word a Teresa Orsini per dirle che il suo è a posto", "- Teresa Orsini – primo soccorso – 21/01/2028"),
        ("una lettera a ognuno", "Leggi gli attestati e scrivi in Word una lettera a ognuno coi suoi corsi scaduti o che scadono entro il 31 marzo 2027", VALIDE + "\n- Denis Galli – antincendio – 14/06/2027"),
        ("a ogni operaio la sua mail", "Leggi gli attestati e prepara per ogni operaio una mail coi corsi scaduti o che scadono entro marzo 2027", VALIDE),
        ("la lettera e' per uno di loro", "Leggi gli attestati e scrivi una lettera a Denis Galli per il corso scaduto o che scade entro marzo 2027", VALIDE),
        ("entro marzo, e quello gia' scaduto non si sa", "Leggi gli attestati e scrivi una lettera al centro per i corsi che scadono entro il 31 marzo 2027", VALIDE + "\n- Michela Bruni – primo soccorso – 18/03/2027"),
        ("le date non sono scadenze lette", CF.ATTESTATI_CHIESTO, "- Denis Galli – prima lezione – 09/02/2027\n- Marco Bruni – prima lezione – 11/05/2027"),
        ("nessuna data", CF.ATTESTATI_CHIESTO, "- Denis Galli – lavori in quota\n- Marco Bruni – primo soccorso")):
    s, a = {**stato(CF.ATTESTATI, chiesto, "Attestati"), "scadenze_dette": True}, lettera(elenco, "Gentile Denis Galli," if "a Denis" in chiesto else "Spett.le Studio Verdolini,")
    com_era = copy.deepcopy(a)
    ver(Q.nella_lettera(s, chiesto, a, OGGI) == "" and a == com_era and "Marco Bruni – primo soccorso – 12" not in testo(a), f"non si tocca: {che}", testo(a))
a = {"formato": "excel", "titolo": "x", "sezioni": [{"testo": BRINI[1]}]}
ver(Q.nella_lettera({**s0(), "scadenze_dette": True}, CF.ATTESTATI_CHIESTO, a, OGGI) == "" and a["sezioni"][0]["testo"] == BRINI[1], "un foglio no: ci pensa una_riga_ognuno")
due = "Già scaduti:\n- Denis Galli – lavori in quota – 06/11/2026\n\nIn scadenza:\n- Michela Bruni – primo soccorso – 18/03/2027"
s = {**s0(), "scadenze_dette": True, "creati_qui": {"application/word Lettera": ""}}
Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a := lettera(due), OGGI)
ver(not U.verita({**s, "creati_qui": {}}, "Fatto."), "la lettera non e' mai nata: non si dice che cosa le manca")
ver("Già scaduti:\n- Denis Galli – lavori in quota – 06/11/2026\n\nIn scadenza:\n- Marco Bruni – primo soccorso – 12/02/2027\n- Michela Bruni – primo soccorso – 18/03/2027" in testo(a) and not U.verita(s, "Fatto."),
    "due elenchi, uno per gli scaduti e uno per gli altri: quello che manca va sotto il suo titoletto", (testo(a), U.verita(s, "Fatto.")))
persone = "Marco Bruni:\n- primo soccorso – 12/02/2027\n\nDenis Galli:\n- lavori in quota – 06/11/2026\n- antincendio – 14/06/2027"
s = {**s0(), "scadenze_dette": True, "creati_qui": {"application/word Lettera": ""}}
Q.nella_lettera(s, CF.ATTESTATI_CHIESTO, a := lettera(persone), OGGI)
ver(persone in testo(a) and "doc-4471.pdf" in U.verita(s, "Fatto."), "due elenchi, uno per persona: non si sposta niente, e si dice chi manca", (testo(a), U.verita(s, "Fatto.")))

# ---- niente si rompe, e niente rallenta
for storto in ("", None, 7, [], {"a": 1}, "- a – b – 12/02/2027\n" * 4000, "– " * 20_000, "12/02/2027 " * 5000, "1. " * 20_000, "(" * 40_000, "a, " * 20_000 + "12/02/2027", " \t" * 30_000, "- " + "corso di " * 5000 + "12/02/2027"):
    prima = time.time()
    for a in ({"formato": "word", "sezioni": storto}, {"formato": "word", "sezioni": [{"testo": storto}, storto]}, {"testo": storto}):
        Q.nella_lettera({**s0(), "scadenze_dette": True}, CF.ATTESTATI_CHIESTO, a, OGGI), E.guarda(s0(), str(storto), a, [("a", OGGI)], {"scaduti": True}, OGGI)
    ver(time.time() - prima < 6, f"testo storto o enorme: {str(storto)[:14]!r}", time.time() - prima)

# ---- tutta la richiesta, con l'AI di copione


def metti(carte, cartella):
    C.pulita()
    (C.DOC / cartella).mkdir(parents=True, exist_ok=True)
    for n, t in carte.items():
        (C.DOC / cartella / re.sub(r"\.\w+$", ".txt", n)).write_text(t, encoding="utf-8")
    return [("pc_file_leggi", {"azione": "leggi", "cartella": f"Documenti/{cartella}", "file": ", ".join(re.sub(r"\.\w+$", ".txt", n) for n in carte)})]


word = lambda: {p.name: [x.text for x in docx.Document(p).paragraphs if re.search(r"\d{4}", x.text) and "entro il" not in x.text] for p in C.DOC.rglob("*.docx")}  # noqa: E731
SOLO_LETTERA = CF.ATTESTATI_CHIESTO.replace("Dentro Attestati fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi. Poi, sempre dentro Attestati, fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia alla più lontana, e una lettera", "Scrivimi una lettera")
assert SOLO_LETTERA != CF.ATTESTATI_CHIESTO
r, volte = C.jack(SOLO_LETTERA, metti(CF.ATTESTATI, "Attestati"), [("crea_file", CF.lettera_acero(*SBAGLIATA))], [("crea_file", CF.lettera_acero(*BRINI))], "Ecco la lettera per il centro.")
ver([[re.sub(r"^\d\. ", "", x) for x in v] for v in word().values()] == [GIUSTE] and "Attenzione" not in r["reply"], "tutta la richiesta: sbagliata due volte, e la lettera ha i tre giusti", (word(), r["reply"][:300]))
ver(any("L'ho corretto io" in str(m.get("content")) for m in volte[-1]), "e l'AI lo sa", str(volte[-1][-3:])[:900])
r, volte = C.jack(SOLO_LETTERA, metti(CF.ATTESTATI, "Attestati"), [("crea_file", CF.lettera_acero(*GIUSTE))], "Ecco la lettera per il centro.")
ver([[re.sub(r"^\d\. ", "", x) for x in v] for v in word().values()] == [GIUSTE] and not any("NON CREATO" in str(m.get("content")) for v in volte for m in v), "giusta subito: nasce subito", word())
prosa = lettera(PROSA)
r, volte = C.jack(SOLO_LETTERA, metti(CF.ATTESTATI, "Attestati"), [("crea_file", copy.deepcopy(prosa))], [("crea_file", copy.deepcopy(prosa))], "Ecco la lettera per il centro.")
ver(len(word()) == 1 and "Attenzione: in «Lettera» queste righe non ci sono: " in r["reply"], "se non la sa mettere a posto lo dice in fondo", r["reply"][-500:])
# la stessa lettera, scritta come file di testo con «scrivi»
scrivi = lambda t: [("pc_file_cambia", {"azione": "scrivi", "file": ["lettera.txt"], "cartella": "Documenti/Attestati", "testo": t})]  # noqa: E731
TESTO = SOLO_LETTERA.replace("in Word", "in un file di testo")
scritta = lambda: [p.read_text(encoding="utf-8") for p in C.DOC.rglob("lettera*.txt")]  # noqa: E731
r, volte = C.jack(TESTO, metti(CF.ATTESTATI, "Attestati"), scrivi(testo(lettera("\n".join(f"- {v}" for v in SBAGLIATA)))), scrivi(testo(lettera("\n".join(f"- {v}" for v in BRINI)))), "Ho scritto la lettera.")
ver(scritta() == [testo(lettera("\n".join(f"- {v}" for v in GIUSTE)))] and "Attenzione" not in r["reply"] and any("L'ho corretto io" in str(m.get("content")) for m in volte[-1]), "un file di testo: la mette a posto l'app", (scritta(), r["reply"][:300]))
r, volte = C.jack(TESTO, metti(CF.ATTESTATI, "Attestati"), scrivi(testo(prosa)), scrivi(testo(prosa)), "Ho scritto la lettera.")
ver(len(scritta()) == 1 and "Attenzione: in «lettera.txt» queste righe non ci sono: " in r["reply"], "un file di testo, in prosa: si dice in fondo, col nome del file", r["reply"][-500:])

# ---- la lettera giusta c'e' gia': rifatta sbagliata una tappa dopo, nasceva accanto col «(2)» (27/12/2026, con un'AI vera)
_s = stato(CF.ATTESTATI, CF.ATTESTATI_CHIESTO, "Attestati")
_t = str(CF.lettera_acero(*GIUSTE).get("titolo") or "la lettera")
ver(Q.nella_lettera(_s, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*GIUSTE), OGGI) == "", "la prima e' giusta")
ver("gia' scritta" not in Q.nella_lettera({**_s, "lettere_giuste": {_t}}, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*BRINI), OGGI), "se poi non e' nata, non si dice che c'e' gia'")
_s["messi_sul_pc"] = {_t.lower() + ".docx": "Documenti/Attestati/x.docx"}
_no = Q.nella_lettera(_s, CF.ATTESTATI_CHIESTO, CF.lettera_acero(*BRINI), OGGI)
ver("NON CREATO" in _no and "gia' scritta" in _no, "la seconda, sbagliata, non nasce", _no)

C.fine()
