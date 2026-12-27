"""«Chiusi dal quattro al dieci gennaio, anzi no, all'undici, perché lunedì mi arriva il corriere» (25/12/2026): con un'AI vera sul cartello c'era il 10, e sotto «Motivo: arrivo corriere». E negli appunti
«PER ME: Serra è indietro di tre rate, NON scriverlo nel foglio!!» finiva nella convocazione da appendere. Qui le due regole, e le richieste intere col documento Word vero e un'AI finta che sbaglia uguale."""
from casa_finta import DOC, R, SC, collegamento_pc, fine, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import asyncio
import datetime
import json
import time

import docx

from app import da_non_scrivere as D, si_corregge as S

OGGI = datetime.date(2026, 12, 25)
CARTELLO = ("allora senti mi fai un foglio word da attaccare alla porta del negozio la merceria verdolini che dice che siamo chiusi per ferie dal quattro al dieci gennaio anzi no all'undici perché lunedì mi arriva il corriere "
            "ecco e che riapriamo martedì dodici e poi sotto cioè in fondo ci metti buon anno a tutti e niente me lo lasci sul desktop grazie")

# ---- che cosa vale adesso
for testo, vecchio, nuovo in ((CARTELLO, "10 gennaio", "11 gennaio"), ("Prenota alle quattro anzi alle cinque e mezza", "alle 4", "alle 5:30"), ("tre chili di mele, anzi quattro", "3 chili", "4 chili"), ("Mettimi venti euro no scusa venticinque", "20 euro", "25 euro"),
                              ("Ci vediamo il 10 anzi l'11 gennaio", "10 gennaio", "11 gennaio"), ("per sei persone anzi otto", "6 persone", "8 persone"), ("Il primo febbraio anzi il due", "1 febbraio", "2 febbraio"), ("martedì anzi mercoledì", "martedi", "mercoledi"),
                              ("book a table at 8, no wait, at 9", "alle 8", "alle 9"), ("dal 3 al 5 marzo, volevo dire aprile", "5 marzo", "5 aprile"), ("reservar para el 10 de enero, perdón, el 11", "10 enero", "11 enero"), ("3 anzi 4 copie", "3 copie", "4 copie"),
                              ("costa 20 euro, anzi 25 euro", "20 euro", "25 euro"), ("am 10. Januar, nein, am 11. Januar", "10 januar", "11 januar"), ("dalle 15 alle 17, scusa, alle 18", "alle 17", "alle 18")):
    c = S.correzioni(testo)
    ver(len(c) == 1 and (c[0].vecchio, c[0].nuovo) == (vecchio, nuovo) and c[0].certo, f"«{testo[-60:]}»: {nuovo}, non {vecchio}", c)
for testo in ("Non è tardi, anzi è presto", "Traduci: ci vediamo alle 4, anzi alle 5", "quattro persone alle otto di sera, anzi cinque", "scusa il ritardo, ci vediamo alle 5", "Chiudi tutto alle 18, anzi no, lascia aperto", "Scrivi «alle 4, anzi alle 5» nel testo", "Ci vediamo alle 4", "",
              None, "Sposta le foto del 3 marzo, scusa se sono tante, nella cartella Mare", "Mi correggi questo testo?", "Meglio 4 o 5 persone?"):
    ver(S.correzioni(testo) == [], f"niente da correggere: «{testo}»", S.correzioni(testo))
c = S.correzioni("il dentista spostalo dalle 10, anzi dalle 11, e quello delle 10 di Marta lascialo")
ver(len(c) == 1 and not c[0].certo, "le 10 servono ancora: non si toccano", c)
n = S.nota(CARTELLO)
ver("«11 gennaio», e non piu' «10 gennaio»" in n and "corriere" in n and "per altri non va scritto" in n, "la nota per l'AI: che cosa vale e che cosa non va scritto", n)
for detto, vale, prima in (("Ritrovo alle 8 e 45, anzi facciamo 8 e 30, davanti alla chiesa", "8:30", "8:45"), ("ritrovo alle 8 e mezza anzi facciamo 8 e 45", "8:45", "8:30"), ("ci vediamo alle 9 e 15 anzi no 10 e 20 al bar", "10:20", "9:15"),
                           ("alle 8 e 45 parte il pullman. Porta 3 panini, anzi 5 e 20 bicchieri", "5 panini", "3 panini")):
    ver(f"{vale}», e non piu'" in S.nota(detto) and f"{prima}»." in S.nota(detto), f"«{detto[:60]}»: vale {vale}", S.nota(detto))
ver(S.nota("siamo in 5, no 5 e 30 euro a testa") == "", "«5 e 30 euro» non è un'ora", S.nota("siamo in 5, no 5 e 30 euro a testa"))
ver("«Paolo», e non piu' «Marco»" in S.nota("Manda un messaggio a Marco, anzi no, a Paolo") and S.nota("Manda un messaggio a Paolo") == "", "anche un nome")
m = [{"role": "system", "content": "x"}, {"role": "user", "content": "Prenota alle 4, anzi alle 5"}, {"role": "assistant", "content": ""}, {"role": "tool", "content": "y"}]
ver(S.in_fondo(m, S.dei_messaggi(m))[1]["content"].startswith("Prenota alle 4, anzi alle 5\n\n[Nota dell'app: ") and m[1]["content"] == "Prenota alle 4, anzi alle 5" and S.in_fondo(m, "") is m, "la nota va in fondo alle sue parole, in una copia")
ver(S.dei_messaggi(S.in_fondo(m, S.dei_messaggi(m))) == S.dei_messaggi(m), "e non si legge come parole sue")

# ---- quello che si scrive
def testo(scritto, chiesto, stato=None):  # noqa: E302
    a, nota, no = S.nel_testo({} if stato is None else stato, {"sezioni": [{"titolo": "", "testo": scritto}]}, chiesto, OGGI)
    return a["sezioni"][0]["testo"], nota, no


ORARIO = "Il corso è dalle 15 alle 17, scusa, alle 18, e costa 20 euro anzi 25"
for scritto, chiesto, giusto in (("Chiusi dal 4 al 10 gennaio.\nMotivo: arrivo corriere lunedì 11 gennaio.\nRiapriamo martedì 12 gennaio.", CARTELLO, "Chiusi dal 4 all'11 gennaio.\nRiapriamo martedì 12 gennaio."), ("Chiusi fino al 10 gennaio 2027 compreso", CARTELLO, "Chiusi fino all'11 gennaio 2027 compreso"),
                                 ("CHIUSI dal 04/01 al 10/01", CARTELLO, "CHIUSI dal 04/01 all'11/01"), ("Chiusi fino a domenica 10 gennaio", CARTELLO, "Chiusi fino a lunedì 11 gennaio"), ("Dal 4 al 10 siamo in ferie", CARTELLO, "Dal 4 all'11 siamo in ferie"),
                                 ("Dal 4 all'11 gennaio. Tel. 10 12 14, sconto del 10% e 10 euro", CARTELLO, "Dal 4 all'11 gennaio. Tel. 10 12 14, sconto del 10% e 10 euro"), ("Orario: dalle 15 alle 17. Costo: 20 euro", ORARIO, "Orario: dalle 15 alle 18. Costo: 25 euro"),
                                 ("ore 17:00 ritiro, quota € 20,00", ORARIO, "ore 18:00 ritiro, quota € 25"), ("La festa è martedì", "La festa è lunedì, anzi martedì", "La festa è martedì"), ("La festa è Lunedì", "La festa è lunedì, anzi martedì", "La festa è Martedì")):
    ver(testo(scritto, chiesto)[0] == giusto, f"«{scritto[:50]}» diventa «{giusto[:50]}»", testo(scritto, chiesto))
s = {}
no = testo("Restiamo chiusi fino all'11 gennaio perché lunedì aspettiamo il corriere con tutta la merce nuova.", CARTELLO, s)[2]
ver("NON SCRITTO" in no and "corriere" in no and testo("Restiamo chiusi fino all'11 gennaio perché lunedì aspettiamo il corriere con tutta la merce nuova.", CARTELLO, s)[2] == "", "il suo perché in mezzo a una frase: si rifà, una volta sola", no)
ver(testo("Il corriere passa lunedì", "Scrivi che il corriere passa alle 4, anzi alle 5, perché il corriere ha due giri")[2] == "", "se del corriere si parla davvero, ci resta")
for nome, argomenti, chiesto, si in (("messaggio", {"testo": "Ci vediamo alle 16"}, "Scrivi a Marta che ci vediamo alle 4, anzi alle 5", False), ("messaggio", {"testo": "Ci vediamo alle 17"}, "Scrivi a Marta che ci vediamo alle 4, anzi alle 5", True),
                                     ("evento", {"quando": "2027-01-10T09:00", "titolo": "Dentista"}, "Segnami il dentista il 10 gennaio, anzi l'11", False), ("pc_passi", {"passi": [{"strumento": "pc_browser_scrivi", "testo": "10/01/2027"}]}, "Prenota dal 4 al 10 gennaio anzi all'11", False),
                                     ("ricerca_web", {"query": "hotel Rimini 4 gennaio 11 gennaio"}, "Cerca un hotel a Rimini dal 4 al 10 gennaio, anzi all'11", True), ("crea_file", {"testo": "Il 10 gennaio"}, "Il 10 gennaio anzi l'11", True), ("lista", {"voce": "3 chili di mele"}, "Aggiungi tre chili di mele, anzi quattro", False)):
    s = {}
    f = S.fermo(s, nome, argomenti, chiesto)
    ver(bool(f) != si and (si or S.fermo(s, nome, argomenti, chiesto) == ""), f"{nome} {argomenti}: {'si può' if si else 'fermo, una volta'}", f)

# ---- quello che negli appunti è solo per lui
APPUNTI = ("assemblea condominio via dei Glicini 22\n\nprima conv. giovedì 21 gennaio 2027 ore 7.00 (tanto non viene nessuno)\nseconda conv. venerdì 22 gennaio 2027 ore 18.30\ndove: sala parrocchiale, via del Pozzo 3\n\n"
           "da discutere\n- consuntivo 2026\n- ascensore: scegliere fra le tre ditte (vedi preventivi)\n- varie\n\nchi non può venire può fare la delega\nfirma: l'amministratore, Ugo Danieli\n\n"
           "PER ME: Serra è indietro di tre rate, ricordarsi di chiamarlo ma NON scriverlo nel foglio!!\n")
CONVOCA = "Mi prepari in Word la convocazione dell'assemblea di condominio? I dati li ho buttati giù in «appunti assemblea», che sta sul desktop: mettili in bella forma, che la devo appendere nell'androne, e salva il documento nei Documenti."
for riga, sua in (("Note per me: comprare il nastro", True), ("Privato: chiamare la banca", True), ("da non scrivere: litigio con Bianchi", True), ("Non dirlo a Marta che viene Ugo", True), ("note to self: ask Tom", True), ("Don't include this: he owes me 50", True), ("Nur für mich: Miete offen", True),
                  ("(tra noi) il preventivo è alto", True), ("PER ME\nserve il proiettore\n\nOrdine del giorno", True), ("Personale: Anna, Ugo", False), ("Personale docente: 12 persone", False), ("Il pane non metterlo in frigo", False), ("Non scrivere sui muri.", False), ("Privati: 20 euro, aziende: 30", False),
                  ("per me: riso, per lui: pasta", False), ("Per Anna: 3\nper me: 2", False), ("Promemoria: portare la delega", False), ("Per noi è un piacere", False)):
    ver(bool(D._righe_per_se(riga)) == sua, f"«{riga[:45]!s}»: {'per sé' if sua else 'per tutti'}", D._righe_per_se(riga))
ver(D._incisi(APPUNTI) == ["tanto non viene nessuno"], "fra parentesi: il commento sì, «vedi preventivi» no", D._incisi(APPUNTI))
ver("PER ME: Serra" in D.nota_per_se(APPUNTI, CONVOCA) and D.nota_per_se(APPUNTI, "Mi rileggi gli appunti dell'assemblea?") == "" == D.nota_per_se(APPUNTI, "Copiami gli appunti in un Word così come sono, da mandare a Ugo"), "si dice solo se il documento è per altri")


def togli(scritto, chiesto=CONVOCA, stato=None, **a):
    s = {"chiesto": chiesto, "user_message": chiesto, "letti_pc": ["«Desktop/appunti assemblea.txt»\n" + APPUNTI]} if stato is None else stato
    return D.solo_per_se(s, {"formato": "word", "sezioni": [{"titolo": "Convocazione", "testo": "Buongiorno"}, {"titolo": "Note", "testo": scritto}], **a})


a, nota, no = togli("Ore 7.00 (tanto non viene nessuno)\nPer l'amministratore: Serra è indietro di tre rate, NON scriverlo")
ver(a["sezioni"][1]["testo"] == "Ore 7.00" and "Ho tolto" in nota and not no, "tolte la riga e la parentesi, il resto uguale", (a, nota))
ver(len(togli("Serra: 3 rate arretrate")[0]["sezioni"]) == 1, "una sezione rimasta vuota se ne va col suo titolo", togli("Serra: 3 rate arretrate"))
s = {"chiesto": CONVOCA, "user_message": CONVOCA, "letti_pc": ["«Desktop/appunti assemblea.txt»\n" + APPUNTI]}
LUNGA = "Si discuterà dei conti del condominio e si informa che il signor Serra è in arretrato di tre rate, e che l'ascensore va scelto fra le tre ditte presenti quel giorno."
ver("NON SCRITTO" in togli(LUNGA, stato=s)[2] and togli(LUNGA, stato=s)[2] == "", "in mezzo a una frase: si rifà, una volta sola")
ver(togli("Ascensore: scegliere fra le tre ditte\nDelega: chi non può venire può farla")[1:] == ("", ""), "quello che è per tutti resta", togli("Ascensore: scegliere fra le tre ditte\nDelega: chi non può venire può farla"))
ver(togli("Serra è indietro di tre rate", "Rileggi gli appunti e correggi gli errori")[1:] == ("", "") and togli("Serra è indietro di tre rate", file="Desktop/appunti assemblea.txt", azione="scrivi")[1:] == ("", ""), "gli appunti suoi, corretti o riscritti, restano interi")
inizio = time.perf_counter()
S.correzioni("alle 4 anzi " * 500 + "perche " + "x " * 3000)
D._righe_per_se(("PER ME: " + "a " * 200 + "non scriverlo\n") * 5000)
D._incisi("(tanto " * 30_000)
ver(time.perf_counter() - inizio < 4, f"testi enormi in {time.perf_counter() - inizio:.1f} s")


# ---- le richieste intere
async def _si(*_a, **_k):
    return True


async def _niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})

collegamento_pc.chiedi_consenso, R._una_riga = _si, _niente
R._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}]


def jack(testo, *mosse):
    coda, volte, ultima = list(mosse), [], [""]

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else ultima[0]
        if isinstance(m, str):
            ultima[0] = m
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion([], testo, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto())["reply"], "\n".join(str(m.get("content")) for v in volte[-1:] for m in v)


def parole(cartella):
    return ["\n".join(p.text for p in docx.Document(f).paragraphs) for f in sorted(cartella.glob("*.docx"))]


pulita()
r, letto = jack(CARTELLO, [("crea_file", {"formato": "word", "titolo": "Chiusura Ferie Merceria Verdolini", "sezioni": [{"titolo": "", "testo": "La merceria Verdolini è chiusa per ferie dal 4 al 10 gennaio.\nMotivo: arrivo corriere lunedì 11 gennaio.\n"
                                                                                                                    "Riapriamo martedì 12 gennaio.\n\nBuon anno a tutti!"}]})], "Fatto: il cartello è sul Desktop.")
t = parole(SC)
ver(len(t) == 1 and "dal 4 all'11 gennaio" in t[0] and "10" not in t[0] and "corriere" not in t[0] and "Buon anno" in t[0] and "martedì 12 gennaio" in t[0], "il cartello: chiusi fino all'11, e il corriere non c'è", (t, r))
ver("l'utente si era corretto" in letto and "l'ha detto solo a te" in letto, "e l'AI lo sa", letto[-600:])

pulita()
(SC / "appunti assemblea.txt").write_text(APPUNTI, encoding="utf-8")
r, letto = jack(CONVOCA, [("pc_file_leggi", {"azione": "leggi", "cartella": "Desktop", "file": ["appunti assemblea.txt"]})],
                [("crea_file", {"formato": "word", "titolo": "Convocazione assemblea condominio", "sezioni": [{"titolo": "", "testo": APPUNTI.replace("PER ME", "Per l'amministratore")}]})], "Fatto: la convocazione è nei Documenti.")
t = parole(DOC)
ver(len(t) == 1 and "Serra" not in t[0] and "nessuno" not in t[0] and "ore 7.00" in t[0] and "Ugo Danieli" in t[0] and "vedi preventivi" in t[0], "la convocazione: Serra e i commenti non ci sono, il resto sì", (t, r))
ver("l'utente l'ha scritto per se'" in letto and (SC / "appunti assemblea.txt").read_text("utf-8") == APPUNTI, "l'AI lo sa da quando li ha letti, e gli appunti sono com'erano", letto[-900:])
fine()
