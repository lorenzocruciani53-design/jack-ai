"""Le poesie in rima (app/rime.py): quando servono, se fanno rima, e come si rifanno. Uso: python tests/test_rime.py"""
import json
import asyncio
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
BRUTTA = "Ottanta candeline accese oggi,\nnonna Pina, il cuore ti dice:\n\nottant'anni di mani e di sguardi,\ndi abbracci e di giorni speciali,\ndi storie accanto al caminetto,\ndi dolci fatti con mano sicura.\n\nAuguri, nonna Pina: ogni anno\nti porti ancora pace e salute."
BELLA = "Ottanta candeline sulla torta,\nnonna Pina, è l'amore che importa:\nhai fatto festa per tutti questi anni,\nasciugando pianti e piccoli affanni.\n\nOggi tocca a noi farti una carezza,\nrestituirti un po' di dolcezza:\nresta con noi, col tuo bel sorriso,\nche porta il sole su ogni viso."
chk("una poesia senza rime si vede", rime.quanta(BRUTTA) < 0.3, rime.stonati(BRUTTA))
chk("una con le rime anche", rime.quanta(BELLA) == 1, rime.stonati(BELLA))
chk("anche a rime alternate", rime.quanta("Nel bosco c'è una stella\nche brilla sul giardino,\nè piccola ma bella\ne scalda ogni bambino.") == 1)
CHIEDE = "poesia in rima per la nonna Pina che compie 80 anni"
chk("se le rime mancano si rifa'", rime.da_rifare(CHIEDE, BRUTTA) and rime.da_rifare(CHIEDE, f"```testo\n{BRUTTA}\n```\n\nVuoi che la accorci?"))
chk("se ci sono, o non le voleva, no", not rime.da_rifare(CHIEDE, BELLA) and not rime.da_rifare("scrivi una mail", BRUTTA) and not rime.da_rifare(CHIEDE, None) and not rime.da_rifare("un sonetto per mia moglie", BRUTTA))
chk("se ci ha scritto dentro le prove, si'", rime.da_rifare(CHIEDE, BELLA + "\n\nOggi ti diciamo grazie… no.\nRiprendo con un'altra coppia"))

GREZZE = ["[Rosa / cosa]\nTanti auguri, nonna Rosa,\nsei per noi una bella cosa,\n\n[cuore / grande]\nCucini con amore,\nhai un cuore grande.\n\n3. [festa / testa]\n**oggi in casa è grande festa**\nbalza il cuore e gira la testa",
          "Ecco le coppie:\n\nIl tuo sorriso è come il sole,\nvale più di mille parole.\n\nTra le pentole e i fornelli\nci hai cresciuto forti e belli;\n\nIl sonno è vicino, chiudi gli occhi,\ndentro i tuoi occhi.\n\nQuesta non va bene. Riprovo\ncon un altro bell'uovo"]
AUGURI = "poesia in rima per la nonna Rosa che compie 80 anni"
buone = rime.coppie_buone(AUGURI, GREZZE)
chk("si tengono solo le coppie che fanno rima", [c.split("\n")[1] for c in buone] == ["sei per noi una bella cosa.", "balza il cuore e gira la testa.", "vale più di mille parole.", "ci hai cresciuto forti e belli."], buone)
chk("ogni coppia comincia con la maiuscola e finisce col punto", buone and buone[1].startswith("Oggi in casa") and all(c[-1] in ".!?" for c in buone))
versi = rime.scelte(AUGURI, buone, "1, 4, 3, 2")
chk("si mettono nell'ordine scelto, a strofe di quattro", versi.split("\n\n") == [f"{buone[0]}\n{buone[3]}", f"{buone[2]}\n{buone[1]}"], versi)
chk("se chi sceglie tace, le prime; se il nome manca, si rimette", rime.scelte(AUGURI, buone, "") and "Rosa" in rime.scelte("due versi per nonna Rosa in rima", buone, "3"))
for f, d in (("auguri in rima per i 18 anni di mia nipote Sara che ha preso la patente", "Per mia nipote Sara"), ("poesia in rima per la zia Teresa che va in pensione", "Per la zia Teresa"), ("due versi in rima per le nozze di Giulio e Anna", "Per Giulio e Anna"),
             ("filastrocca di natale per i bimbi dell'asilo", ""), ("scrivi una poesia per i 60 anni di mio padre Aldo, che ama la pesca", "Per mio padre Aldo")):
    chk(f"la dedica: {f}", rime._dedica(f) == d, rime._dedica(f))
SENZA_NOME = ["Ma il sole torna ogni mattino,\ne scalda anche il giardino.", "Nel cielo brilla una stella,\nla tua festa è la più bella."]
chk("se nessun verso dice il nome lo dice la dedica, e non si comincia con «Ma»", rime.scelte("breve poesia in rima per la zia Teresa", SENZA_NOME, "1, 2") == "Per la zia Teresa\n\n" + SENZA_NOME[1] + "\n" + SENZA_NOME[0], rime.scelte("breve poesia in rima per la zia Teresa", SENZA_NOME, "1, 2"))
for f, s in (("poesia in rima per la zia Teresa che va in pensione dopo 38 anni", True), ("scrivi una filastrocca in rima sul gatto Romeo", True), ("poesia in rima per papà e dammi un'idea per il regalo", False), ("fammi una poesia in rima e mandala a Marco", False),
             ("una filastrocca in rima, poi salvala in un pdf", False), ("poesia in rima con un disegno", False), ("un sonetto per Anna", False), ("che differenza c'è tra rima baciata e alternata", False)):
    chk(f"la poesia e basta: {f}", rime.sola(f) == s, rime.sola(f))
chk("la poesia pronta è un testo da copiare", rime.intera("Uno.\nDue.") == "```testo\nUno.\nDue.\n```" and rime.intera("") == "")
chk("con poche coppie la poesia e' piu' corta, con una sola resta quella di prima", rime.scelte(AUGURI, buone[:3], "").count("\n") == 3 and rime.scelte(AUGURI, buone[:1], "") == "" and rime.scelte("due versi in rima per la maestra", buone[:1], "") == buone[0])
chk("chi sceglie vede la richiesta e le coppie", AUGURI in rime.quale(AUGURI, buone)[1]["content"] and "\n4.\n" in rime.quale(AUGURI, buone)[1]["content"] and "4 numeri" in rime.quale(AUGURI, buone)[1]["content"])
chk("dentro il riquadro da copiare si cambia solo il testo", rime.al_posto(f"```testo\n{BRUTTA}\n```\n\nVuoi che la accorci?", versi) == f"```testo\n{versi}\n```\n\nVuoi che la accorci?")
chk("se il riquadro non c'era lo si mette", rime.al_posto(f"{BRUTTA}\n\n```suggerimenti\n- Falla più corta\n```", versi) == f"```testo\n{versi}\n```\n\n```suggerimenti\n- Falla più corta\n```", rime.al_posto(f"{BRUTTA}\n\n```suggerimenti\n- Falla più corta\n```", versi))
chk("senza versi nuovi resta quella di prima", rime.al_posto(BRUTTA, "") == BRUTTA)
for f, n in (("due versi in rima per la maestra", 1), ("poesia in rima di 12 versi per Marco", 6), ("una poesia in rima di tre strofe", 6), ("breve poesia in rima per papà", 2), (AUGURI, 4), ("filastrocca di 40 versi", 20)):
    chk(f"{f}: {n} coppie", rime.quante_coppie(f) == n, rime.quante_coppie(f))
for f in ("un acrostico in rima su LUCA", "un sonetto per mia moglie", "poesia in rima alternata per la nonna", "scrivi una canzone in rima per mia figlia", "scrivi una poesia in rima in inglese per la mia ragazza", "filastrocca in napoletano per mio nipote"):
    chk(f"a coppie non si fa: {f}", rime.chieste(f) and not rime.semplice(f) and "baciata" not in rime.nota(f), (rime.chieste(f), rime.semplice(f)))
nota = formato.nota(CHIEDE, campi.TESTO)
chk("prima di scrivere sa come si fa", "rima baciata" in nota and "rima" not in formato.nota("scrivi una mail al capo", campi.TESTO) and "rima" not in formato.nota(CHIEDE, campi.TRADUZIONE))
sorgente = Path("app/ai_router.py").read_text("utf-8")
chk("collegato alla risposta", 'stato["versi"] = asyncio.create_task(_coppie_di_versi(' in sorgente and "rime.da_rifare(chiesto, content)" in sorgente and "versi_e_basta and (poesia := await _poesia(stato))" in sorgente)


async def _giro(proposte, detto, scritta=""):
    from app import ai_router
    chiamate = []
    async def finta(messaggi, *a, **k):
        chiamate.append(messaggi[1]["content"][:60]); return detto
    async def gia_pronte():
        return proposte
    vera, ai_router._una_riga = ai_router._una_riga, finta
    try:
        return await ai_router._poesia({"chiesto": AUGURI, "versi": asyncio.create_task(gia_pronte())}, scritta), len(chiamate)
    finally:
        ai_router._una_riga = vera


TANTE = "\n\n".join(buone)
fatta, volte = asyncio.run(_giro([TANTE], "2, 1, 3, 4"))
chk("con abbastanza coppie la poesia e' pronta, con una domanda sola", fatta.startswith("```testo\n") and rime.quanta(fatta) == 1 and volte == (1 if len(buone) > rime.quante_coppie(AUGURI) else 0), (fatta, volte))
chk("con poche la scrive l'AI", asyncio.run(_giro([buone[0]], ""))[0] == "" and asyncio.run(_giro([""], ""))[0] == "")
chk("e se la sua non fa rima, i versi buoni vanno al posto dei suoi", rime.quanta(asyncio.run(_giro([TANTE], "", f"Ecco:\n\n```testo\n{BRUTTA}\n```"))[0]) == 1)

da = time.perf_counter()
for x in ("a" * 9000, "in rima " * 1000, "poesia per " * 900, "scrivi " * 1300 + "poesia", "a\n" * 4000, "io ia " * 1500 + "\n" + "ia " * 2000):
    rime.chieste(x), rime.quanta(x), rime.da_rifare("poesia in rima", x), rime.coppie_buone(x, [x]), rime.quante_coppie(x)
chk("veloce anche coi testi strani", time.perf_counter() - da < 1.5, round(time.perf_counter() - da, 2))

# Domande sulle poesie prese per poesie da scrivere (24/12/2026)
for f in ("vorrei regalare un libro di poesie per il compleanno di mia madre, quale prendo?", "come si scrive una poesia per bambini?", "vorrei un quartino di vino rosso, quanto costa di solito?", "vorrei leggere una poesia al funerale di mio nonno, quale scelgo?", "mi consigli un libro di poesie d'amore?",
          "quale poesia posso mettere sul biglietto di matrimonio?", "la maestra ha dato una poesia da imparare, come faccio?", "ho scritto una poesia, me la correggi?", "come finisce la filastrocca Ambarabà ciccì coccò?"):
    chk(f"non e' una poesia da scrivere: {f}", not rime.sola(f))
for f in ("Mi scrivi una poesia per il compleanno di mia mamma che si chiama Rosa?", "voglio una poesia in rima per San Valentino", "poesia per mio marito che compie 50 anni", "inventa una filastrocca con i nomi Leo e Gaia", "vorrei dedicare una poesia a mia moglie: me la scrivi?",
          "scrivi una poesia per una bimba che perde il primo dentino", "una poesia per quando arriva la primavera", "scrivi una poesia per il nonno, che era un falegname", "una filastrocca per il mio bambino che ha paura del buio", "scrivi una poesia di 20 versi per il compleanno di mia madre"):
    chk(f"una poesia da scrivere: {f}", rime.semplice(f))
for f in ("scrivi una poesia per il funerale di mia nonna", "una poesia per ricordare mio padre che è morto un mese fa", "scrivi una poesia per il mio cane che non c'è più"):
    chk(f"per un lutto niente filastrocche: {f}", not rime.chieste(f) and not rime.semplice(f))
chk("quanti versi vuole lui", rime.quante_coppie("scrivi una poesia di 20 versi per la mamma") == 10 and not rime.semplice("scrivi una poesia di 60 versi per la mamma") and not rime.semplice("scrivi una poesia di 8 strofe per la nonna"))
for a, b, si in (("tavola", "favola", True), ("tavola", "parola", False), ("bellissimo", "primo", False), ("sabato", "prato", False), ("albero", "vero", False), ("cantano", "lontano", False), ("musica", "amica", False), ("Angela", "candela", False), ("mattino", "vicino", True),
                 ("magia", "allegria", True), ("Rosa", "preziosa", True), ("città", "felicità", True), ("piccolo", "volo", False)):
    chk(f"{a} / {b}: {'rima' if si else 'non rima'}", rime._rima(rime._coda(a), rime._coda(b)) == si)
chk("la poesia sa di chi si parla", "nonna Ada" in rime.richiesta("scrivi una poesia per lei", "Mia nonna Ada compie 80 anni e ha tre gatti.")[1]["content"] and "nonna Ada" not in rime.richiesta("scrivi una poesia per la zia", "Mia nonna Ada compie 80 anni e ha tre gatti.")[1]["content"])
COL_CONSIGLIO = "Ecco la poesia:\n\nCara nonna Rosa, oggi è la tua festa\nti porto un fiore giallo sul tavolo\n\nTi voglio bene ogni giorno di più\nsei la luce della nostra casa\n\nCome regalo ti consiglio una cornice con le foto dei nipoti, che le scalda il cuore ogni volta che la guarda."
rifatta = rime.al_posto(COL_CONSIGLIO, "Nonna Rosa, che bella festa,\ncon un fiore sulla testa.")
chk("rifacendo i versi il consiglio chiesto insieme resta", "cornice con le foto" in rifatta and "tavolo" not in rifatta and "sulla testa" in rifatta, rifatta)

# Le filastrocche per imparare un elenco: ci sono tutti i nomi, in ordine, e quelle piu' chieste le sa il programma (24/12/2026)
for f in ("filastrocca per imparare i giorni della settimana", "mi scrivi una filastrocca sui mesi dell'anno per i bambini?", "filastrocca sui numeri da 1 a 10", "inventa una filastrocca con le vocali per mia figlia", "una filastrocca sulle quattro stagioni"):
    r = rime.pronta(f)
    trovato = rime._elenco(f)
    chk(f"pronta e completa: {f}", r.startswith("```testo\n") and rime.ci_sono_tutti(trovato[1], r) and rime.stonati(trovato[2])[0] == [] and not rime.semplice(f), r)
    chk(f"a voce senza riquadro: {f}", rime.pronta(f, vocale=True) and "`" not in rime.pronta(f, vocale=True) and "\n\n" not in rime.pronta(f, vocale=True))
    chk(f"la seconda volta ne scrive un'altra: {f}", rime.pronta(f, [{"role": "assistant", "content": r}]) == "")
for f in ("filastrocca sui giorni della settimana con i nomi degli animali", "filastrocca dei mesi per la recita con 12 bambini", "scrivi una filastrocca sui giorni della settimana e mandala a Marta", "filastrocca sui pianeti"):
    chk(f"la scrive l'AI, con l'elenco accanto: {f}", rime.pronta(f) == "" and "senza saltarne nessuno" in rime.nota(f) and not rime.semplice(f), rime.nota(f))
for f in ("che giorni della settimana ci sono?", "una filastrocca per i 7 giorni di vacanza al mare", "filastrocca sui numeri romani", "poesia in rima per i mesi passati insieme a Marta", "come si imparano i mesi dell'anno?"):
    chk(f"non e' un elenco da imparare: {f}", rime._elenco(f) is None and rime.pronta(f) == "")
MONCA = "```testo\nIl lunedì si va a scuola,\nil martedì la palla vola.\n\nMercoledì e giovedì,\npoi arriva venerdì.\n```\n\nVuoi che la colori?"
giorni = "filastrocca sui giorni della settimana con la palla"
chk("se ne manca uno arriva quella completa, e il resto resta", rime.ci_sono_tutti("lunedì, sabato, domenica", rime.completa(giorni, MONCA)) and rime.completa(giorni, MONCA).endswith("Vuoi che la colori?"), rime.completa(giorni, MONCA))
INTERA = MONCA.replace("poi arriva venerdì.", "e poi venerdì.\n\nSabato gioco in cortile,\ndomenica dormo nel fienile.")
chk("se ci sono tutti non si tocca", rime.completa(giorni, INTERA) == INTERA and rime.completa("filastrocca sul gatto", MONCA) == MONCA and rime.completa(giorni, "Come la vuoi, lunga o corta?") == "Come la vuoi, lunga o corta?")

# Una poesia e' fatta di versi anche senza rime: per «i nostri vent'anni insieme» era arrivato un biglietto in prosa (24/12/2026).
SENZA = "una poesia per mio marito Dario per i 20 anni di matrimonio. ci siamo conosciuti in campeggio. non voglio rime sole amore"
PROSA = "```testo\nCaro Dario,\n\nVent'anni insieme, iniziati in un campeggio con la tua tenda bucata e noi già vicini. Quella notte è diventata il giorno in cui tutto è iniziato.\n\nBuon anniversario, amore mio.\n```\n\n```suggerimenti\n- Falla più breve\n```"
VERSI = "Vent'anni fa la tenda era bucata\ne tu ridevi sotto l'acqua.\n\nIo ti ho prestato un telo,\ntu mi hai prestato la vita."
for f in (SENZA, "scrivimi una poesia per la nonna che compie 80 anni, senza rime", "scrivi una poesia per il funerale di mio zio Franco", "scrivi una poesia sul mare d'inverno", "fammi un haiku sulla neve", "niente rime, scrivi una poesia per mamma"):
    chk(f"a versi, senza rime: {f}", rime.in_versi(f) and not rime.chieste(f) and "non una lettera" in rime.nota(f) and "baciata" not in rime.nota(f), rime.nota(f))
for f in ("mi spieghi la poesia san martino di carducci", "parafrasi della poesia l'infinito", "come si scrive una poesia?", "correggi la mia poesia", "scrivi una mail al capo", "poesia su Napoleone", "accorcia la poesia che mi hai scritto", "dammi una poesia di neruda sull'amore"):
    chk(f"niente versi nuovi: {f}", not rime.in_versi(f) and rime.nota(f) == "", rime.nota(f))
chk("la prosa si riconosce, i versi no", rime.in_prosa(SENZA, PROSA) and not rime.in_prosa(SENZA, f"```testo\n{VERSI}\n```") and not rime.in_prosa("scrivi una mail al capo", PROSA) and rime.da_rifare(CHIEDE, PROSA))
chk("la poesia prende il posto della prosa", VERSI in rime.messa_in_versi(SENZA, PROSA, VERSI) and "suggerimenti" in rime.messa_in_versi(SENZA, PROSA, VERSI) and "Caro Dario" not in rime.messa_in_versi(SENZA, PROSA, VERSI))
chk("se non sono versi nemmeno quelli, resta com'era", rime.messa_in_versi(SENZA, PROSA, "Caro Dario, che bello.") == PROSA and rime.messa_in_versi(SENZA, PROSA, "") == PROSA)
chk("collegata alla risposta", "rime.in_prosa(chiesto, giusta)" in sorgente and "rime.messa_in_versi(chiesto, giusta" in sorgente)


# Una poesia per i quarant'anni di matrimonio non diceva «quarant'anni», e chiudeva tre volte con «amore» (24/12/2026).
NOZZE = "scrivi una poesia per i 40 anni di matrimonio dei miei, si sono conosciuti a una sagra"
COPPIE = ["Feste di nozze con il cuore,\nche batte forte con amore.", "Il cuore batte con amore,\nin questo giorno di splendore.", "Alla sagra vi siete incontrati,\nalla sagra vi siete amati.", "Quarant'anni di vita insieme,\ncome la terra tiene il seme.",
          "La vostra vita non è finita,\nè una lunga strada fiorita.", "Oggi si brinda in allegria,\ncon tutta quanta la compagnia."]
chk("cosa deve dire la poesia", {"quarant'anni", "sagra"} == set(rime._fatti(NOZZE)) and all(f"(con «{x}»)" in rime.richiesta(NOZZE)[1]["content"] for x in ("quarant'anni", "sagra")), list(rime._fatti(NOZZE)))
chk("ogni paio di parole fa rima, e in tre giri non ce n'è due uguali", all(rime._rima(*map(rime._coda, x.split("/"))) for x in rime._PAIA + rime._PAIA_DA_BAMBINI) and len({x for n in range(3) for x in rime._paia(NOZZE, n)}) == 30
    and all(f"(con «{x}»)" in rime.richiesta("filastrocca per i 6 anni di Marta che ama i dinosauri", "", 1)[1]["content"] for x in ("sei anni", "Marta", "dinosauri")))
anni = rime._fatti("filastrocca per i 6 anni di Marta che ama i dinosauri")
chk("«sei una stella» non sono i sei anni, e «treno» non è in «trent'anni»", list(anni) == ["sei anni", "Marta", "dinosauri"] and not anni["sei anni"].search("sei una stella, sempre serena") and anni["sei anni"].search("oggi fai sei anni")
    and not rime._fatti("poesia per i 30 anni di nozze, conosciuti in treno")["treno"].search("trent'anni insieme") and rime._gli_anni(21)[0] == "ventun anni" and rime._gli_anni(18)[0] == "diciotto anni" and rime._gli_anni(20)[0] == "vent'anni", list(anni))
for si, coppie in ((True, "allegria/compagnia ferrovia/allegria poesia/fantasia via/ferrovia zia/magia mio/addio storia/memoria viaggio/coraggio armonia/simpatia pizzeria/allegria malinconia/compagnia follia/magia grazie/spazie zio/mio sinfonia/melodia"),
                   (False, "coraggio/matrimonio storia/allegria grazia/magia bacio/addio pioggia/allegria famiglia/compagnia vecchio/addio silenzio/mio italia/poesia amicizia/allegria gioia/allegria matrimonio/esempio studio/mio")):
    for x in coppie.split():
        chk(f"«{x}»: {'fa' if si else 'non fa'} rima", rime._rima(*map(rime._coda, x.split("/"))) is si)
COPPIE_DI_MARTA = ["Marta corre in giardino,\nda questo bel mattino.", "Marta ha un gran cappello,\ned è proprio bello.", "Marta sorride alla festa,\ncon la corona in testa.", "Marta balla nel vento,\nche bel momento.", "I dinosauri vogliono giocare,\ne con lei saltare.",
                   "Sei anni e una torta,\ngli amici alla porta."]
tutta = rime.scelte("filastrocca per i 6 anni di Marta che ama i dinosauri", COPPIE_DI_MARTA, "1, 2, 3, 4")
chk("se quattro strofe dicono Marta e nessuna i dinosauri, una cambia", all(x in tutta for x in ("Marta", "dinosauri", "Sei anni")), tutta)
chk("davanti ce n'è una per ogni cosa raccontata", {"Marta", "dinosauri", "Sei anni"} <= {x for s in rime.coppie_buone("filastrocca per i 6 anni di Marta che ama i dinosauri", ["\n\n".join(COPPIE_DI_MARTA)])[:3] for x in ("Marta", "dinosauri", "Sei anni") if x in s})
senza_nome = rime.scelte("filastrocca per i 6 anni di Marta che ama i dinosauri", ["È una grande festa,\ncon la torta in testa.", "Sono arrivati i regali,\ntutti molto speciali."], "")
chk("se nessun verso dice Marta, lo dice la dedica", senza_nome.startswith("Per Marta\n\n"), senza_nome)
poesia = rime.scelte(NOZZE, COPPIE, "1, 2, 5, 6")
chk("i quarant'anni e la sagra ci sono anche se chi sceglie se li dimentica", "Quarant'anni" in poesia and "sagra" in poesia, poesia)
chk("due coppie non finiscono con la stessa parola", len(rime.re.findall(r"\bamore[.,]?$", poesia, rime.re.M)) <= 1, poesia)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
