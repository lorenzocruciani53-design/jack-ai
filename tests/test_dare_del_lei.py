"""«Gli ho dato del tu, e bisogna dargli del lei: me la sistemi?» (1/1/2027): la lettera era riscritta tutta, con «La scrivo», senza più il grassetto, e cambiata anche la frase detta a voce dalla zia. La passa al lei l'app, parola per parola, dentro allo stesso Word."""
import asyncio
import base64
import io
import re
import time
import zipfile

import docx

import casa_finta
from casa_finta import DOC, DOMANDE, R, RISPOSTA, fine, jack, pulita, stato, ver
from app import dare_del_lei as L

TL, TV = ("tu", "lei"), ("tu", "voi")
LETTERA = ["Caro Pietro,", "ti scrivo per mia zia Adele, che sta da voi dal 2023. Prima di tutto ti ringrazio per la festa di Natale: la zia ne parla ancora.",
           "Tu sai che la zia cammina male, e la stanza al secondo piano è scomoda. Le ho chiesto se vuole venire a stare da me e mi ha risposto: «Tu non ti preoccupare, io qui sto bene».",
           "Ti chiedo se puoi darle una **stanza al piano terra**: so che la 4 è libera. Se vuoi ne parliamo di persona, io posso il martedì: dimmi tu quando.",
           "Nel frattempo fammi sapere se il tuo ufficio ha ricevuto il modulo. Il mio telefono ce l'hai già: 333 0000000.", "Ti saluto e ti auguro un buon anno.", "Marta Verdolini"]
AL_LEI = ["Gentile dottor Salani,", "le scrivo per mia zia Adele, che sta da voi dal 2023. Prima di tutto la ringrazio per la festa di Natale: la zia ne parla ancora.",
          "Lei sa che la zia cammina male, e la stanza al secondo piano è scomoda. Le ho chiesto se vuole venire a stare da me e mi ha risposto: «Tu non ti preoccupare, io qui sto bene».",
          "Le chiedo se può darle una **stanza al piano terra**: so che la 4 è libera. Se vuole ne parliamo di persona, io posso il martedì: mi dica lei quando.",
          "Nel frattempo mi faccia sapere se il suo ufficio ha ricevuto il modulo. Il mio telefono ce l'ha già: 333 0000000.", "La saluto e le auguro un buon anno.", "Marta Verdolini"]
CHIESTO = ("Ho scritto una lettera al direttore della casa di riposo dove sta mia zia, e gli ho dato del tu. Mia figlia dice che non sta bene, che bisogna dargli del lei. È lettera direttore, un Word nei Documenti: me la sistemi tutta? "
           "In cima, al posto di Caro Pietro, mettici Gentile dottor Salani. Cambia solo quello che serve per dargli del lei, le altre parole lasciale come le ho scritte io, che se no non sembra più mia. Salvala sopra a quella che c'è.")
nudo = lambda rr: [r.replace("**", "") for r in rr]  # noqa: E731


def documento(p, righe):
    d = docx.Document()
    for r in righe:
        par = d.add_paragraph()
        for i, x in enumerate(r.split("**")):
            if x:
                par.add_run(x).bold = bool(i % 2) or None
    d.sections[0].header.paragraphs[0].text = "Marta Verdolini, via del Faro 3"
    d.sections[0].footer.paragraphs[0].text = "Pagina 1"
    d.save(p)
    return p.read_bytes()


def com_e(dati):
    d = docx.Document(io.BytesIO(dati))
    return ["".join(f"**{x.text}**" if x.bold else x.text for x in q.runs) for q in d.paragraphs] + [d.sections[0].header.paragraphs[0].text, d.sections[0].footer.paragraphs[0].text]


TESTATE = ["Marta Verdolini, via del Faro 3", "Pagina 1"]

# che cosa ha chiesto
for t, che in ((CHIESTO, TL), ("Nella mail al preside ho dato del tu, me la cambi dandogli del lei?", TL), ("Passa la lettera dal tu al lei", TL), ("Questa lettera mettila al lei", TL), ("me la fai col lei? la lettera è nei Documenti", TL),
               ("Riscrivimi lettera.docx dando del voi, adesso è al tu", TV), ("nella lettera per la signora togli il lei e dalle del tu", ("lei", "tu")), ("Non voglio più dargli del lei, sistema la lettera e dagli del tu", ("lei", "tu")),
               ("Trasforma il testo dal voi al tu", ("voi", "tu")), ("Il messaggio a Carla è al lei, mettilo al tu", ("lei", "tu")),
               ("cambia il tu in lei nel file lettera.docx", TL), ("metti il lei al posto del tu", TL), ("Sostituisci il tu con il lei nella lettera", TL), ("mettila in forma di cortesia", TL), ("La lettera per il preside mettila nella forma di cortesia", TL), ("rendila formale, col lei", TL),
               ("nella mail usa la forma di cortesia, l'avevo scritta col tu", TL), ("passala dalla forma di cortesia al tu", ("lei", "tu")), ("cambia il lei in tu", ("lei", "tu")),
               ("Scrivi una mail formale, col lei", None), ("Scrivimi una lettera al preside in forma di cortesia", None), ("Prepara una risposta in forma di cortesia", None), ("La lettera è in forma di cortesia?", None), ("Che cos'è la forma di cortesia?", None), ("rendila formale", None),
               ("rendila più corta e poi mandala a lei", None), ("cambia il nome in Lei Chen", None), ("metti il tuo nome nel file", None),
               # quello che NON vuole (2/1/2027: «non cambiare il tu in lei» la cambiava, e salvava sopra)
               *((x, None) for x in ("In lettera.docx, nei Documenti, non cambiare il tu in lei, sistema solo la punteggiatura. Salva sopra.", "correggi la lettera, ma non metterla al lei", "Correggi la lettera senza metterla al lei", "Ada non vuole che si cambia il tu in lei, correggi solo gli errori", "Correggi la lettera, però evita di passarla al lei", "NON CAMBIARE IL TU IN LEI, correggi solo gli errori",
                                     "sistema la lettera senza passare dal tu al lei", "Non voglio che la metti al lei, correggi solo gli errori", "non c’è bisogno di dargli del lei, sistema solo gli errori", "non me la mettere al lei, correggi solo le virgole", "La lettera non va messa al lei, correggi solo gli errori", "La lettera al lei non metterla, correggi solo gli errori",
                                     "dal tu al lei non passarla, correggi solo gli errori", "Sistema la lettera ma lasciala al tu", "La lettera è giusto che resti al tu, cambiami solo la data", "Il primo paragrafo lascialo al tu, il resto mettilo al lei", "Non togliere il tu dalla lettera, correggi solo gli errori", "Non mettere il lei al posto del tu, sistema le virgole",
                                     "Correggi gli errori, niente passaggio al lei", "Non metterla in forma di cortesia, correggi le virgole", "Invece di metterla al lei correggi gli errori")),
               # un «non» che parla d'altro
               *((x, TL) for x in ("Non darmi del tu, mettila al lei", "La lettera non va bene così, mettila al lei", "Non mi piace col tu, passala al lei", "Mia figlia dice che non sta bene che bisogna dargli del lei, sistema la lettera", "C'è una lettera che non mi piace mettila al lei", "Puoi passarla al lei senza cambiare altro?", "senza toccare il resto cambia il tu in lei", "Mettila al lei e non toccare il resto",
                                   "non lasciarla al tu, mettila al lei", "Mettila al lei, non al tu", "Se non è già al lei, mettila al lei", "cambia il tu in lei, non in voi", "Nella mail ad Ada ho usato il tu ma ci vuole il lei, me la correggi?", "Ho scritto tutta la lettera col tu, ma ci voleva il lei: sistemala", "Mettila al lei, ma la frase della zia fra virgolette lasciala al tu",
                                   "Le altre parole lasciale come sono, e mettila al lei")),
               ("Non metterla al lei, mettila al voi", TV), ("Ho usato il lei ma ci vuole il tu, me la correggi?", ("lei", "tu")),
               ("Scrivi una lettera al direttore e dagli del lei", None), ("Scrivimi una mail per il comune dando del lei", None), ("Scrivi al direttore che la zia sta bene, dagli del lei", None), ("Rispondi a questa lettera dandogli del lei", None),
               ("Prepara la risposta alla lettera del direttore, dandogli del lei", None), ("Parla con lei e dille di venire", None), ("Dammi del tu quando mi rispondi", None), ("Jack, puoi darmi del lei?", None), ("Correggi gli errori nella lettera al direttore", None),
               ("Chiedi a lei se vuole venire, e sistema la lettera", None), ("Quando si dà del lei e quando del tu?", None), ("Nella lettera gli ho dato del lei, va bene?", None), ("", None), (None, None)):
    ver(L.verso(t) == che, f"ha chiesto: {str(t)[:70]}", L.verso(t))
for t, righe, che in ((CHIESTO, LETTERA, [("Caro Pietro", "Gentile dottor Salani")]), ("cambia Caro Pietro con Egregio dott. Salani e dagli del lei", LETTERA, [("Caro Pietro", "Egregio dott. Salani")]), ("al posto del tu metti il lei", LETTERA, []),
                      ("al posto di Cara Anna metti Gentile signora", LETTERA, []), ("dagli del lei", LETTERA, []),
                      ("al posto di Saluti scrivi Cordiali saluti e firma Ada", ["Saluti"], [("Saluti", "Cordiali saluti")]), ("al posto di Saluti scrivi Cordiali saluti, firma Ada Neri", ["Saluti"], [("Saluti", "Cordiali saluti")]), ("al posto di Saluti scrivi Cordiali saluti e poi mandala a Bruno", ["Saluti"], [("Saluti", "Cordiali saluti")]),
                      ("al posto di Nome scrivi Timbro e firma", ["Nome"], [("Nome", "Timbro e firma")]), ("al posto di Saluti scrivi «Cordiali saluti e firma Ada» e salva", ["Saluti"], [("Saluti", "Cordiali saluti e firma Ada")]), ("al posto di Caro Pietro metti Gentili Ada e Bruno", LETTERA, [("Caro Pietro", "Gentili Ada e Bruno")]),
                      ("al posto di Saluti scrivi Cordiali saluti, Ada Neri", ["Saluti"], [("Saluti", "Cordiali saluti, Ada Neri")])):
    ver(L.al_posto(t, righe) == che, f"al posto di: {t[:50]}", L.al_posto(t, righe))

# quello che il programma cambia da solo
for era, lei, voi in ((LETTERA[1], AL_LEI[1], None), (LETTERA[2], AL_LEI[2], None), (nudo(LETTERA)[3], nudo(AL_LEI)[3], None), (LETTERA[4], AL_LEI[4], None), (LETTERA[5], AL_LEI[5], "Vi saluto e vi auguro un buon anno."),
                      ("Quando arrivi mandami il modulo che ti ho mandato, e non preoccuparti del resto. Te lo riporto ad aprile.", "Quando arriva mi mandi il modulo che le ho mandato, e non si preoccupi del resto. Glielo riporto ad aprile.",
                       "Quando arrivate mandatemi il modulo che vi ho mandato, e non preoccupatevi del resto. Ve lo riporto ad aprile."),
                      ("Vorrei ringraziarti e chiederti se potresti venire; quali lavori avete fatto?", "Vorrei ringraziarla e chiederle se potrebbe venire; quali lavori avete fatto?", "Vorrei ringraziarvi e chiedervi se potreste venire; quali lavori avete fatto?"),
                      ("Mi mandi il listino? Rispondimi entro il 12 aprile, e scrivimi se hai dubbi. Guarda pure il portale.", "Mi manda il listino? Mi risponda entro il 12 aprile, e mi scriva se ha dubbi. Guardi pure il portale.", "Mi mandate il listino? Rispondetemi entro il 12 aprile, e scrivetemi se avete dubbi. Guardate pure il portale."),
                      ("I porti sono aperti, i concerti finiti, e sei persone aspettano alle sei.", "I porti sono aperti, i concerti finiti, e sei persone aspettano alle sei.", "I porti sono aperti, i concerti finiti, e sei persone aspettano alle sei."),
                      ("Suo figlio le ha detto che la aspetta: lei vuole venire.", "Suo figlio le ha detto che la aspetta: lei vuole venire.", "Suo figlio le ha detto che la aspetta: lei vuole venire.")):
    ver(L.facili(era, *TL) == lei and not L.resti(lei), f"al lei: {era[:45]}", (L.facili(era, *TL), L.resti(lei)))
    ver(voi is None or L.facili(era, *TV) == voi and not L.resti(voi), f"al voi: {era[:45]}", L.facili(era, *TV))
# le parole che sembrano al tu e non lo sono, e quelle che lo sono davvero (2/1/2027: «entrai» → «entrà», «Fontana di Trevi» → «Treva», «sui portali» → «sui li porti»)
for era, lei, voi in (("Quando entrai nel tuo ufficio ti mostrai le foto, le ritirai e preparai tutto.", "Quando entrai nel suo ufficio le mostrai le foto, le ritirai e preparai tutto.", "Quando entrai nel vostro ufficio vi mostrai le foto, le ritirai e preparai tutto."),
                      *((f"Io {x} ieri.",) * 3 for x in "incontrai comprai girai tirai respirai imparai separai superai sperai considerai recuperai azzerai narrai atterrai inquadrai celebrai".split()),
                      *((f"Tu {x}.", f"Lei {y}.", f"Voi {z}.") for x, y, z in (("potrai", "potrà", "potrete"), ("avrai", "avrà", "avrete"), ("farai", "farà", "farete"), ("dirai", "dirà", "direte"), ("saprai", "saprà", "saprete"), ("vedrai", "vedrà", "vedrete"), ("verrai", "verrà", "verrete"), ("otterrai", "otterrà", "otterrete"), ("proporrai", "proporrà", "proporrete"),
                                                                               ("manderai", "manderà", "manderete"), ("pagherai", "pagherà", "pagherete"), ("lascerai", "lascerà", "lascerete"), ("partirai", "partirà", "partirete"), ("finirai", "finirà", "finirete"), ("entrerai", "entrerà", "entrerete"), ("organizzerai", "organizzerà", "organizzerete"))),
                      ("Alla Fontana di Trevi, coi rilievi svevi e la signora Trevi: avevi ragione, e dicevi il vero.", "Alla Fontana di Trevi, coi rilievi svevi e la signora Trevi: aveva ragione, e diceva il vero.", "Alla Fontana di Trevi, coi rilievi svevi e la signora Trevi: avevate ragione, e dicevate il vero."),
                      ("Le chiavi e i bravi vicini: ci mandavi le uova e mettevi i fiori quando stavi qui.", "Le chiavi e i bravi vicini: ci mandava le uova e metteva i fiori quando stava qui.", "Le chiavi e i bravi vicini: ci mandavate le uova e mettevate i fiori quando stavate qui."),
                      ("Sui portali, nei portali e sul portale, in tono informale, alle feste pagane.",) * 3, ("Un te verde, una tazza di te, il te alla pesca, un te la mattina. Caffè o te?",) * 3, ("È stato un fallo netto, fallo di mano.",) * 3, ("Le parti, i sarti, i certi, gli aeroporti e i trequarti.",) * 3,
                      ("Se vuoi farlo, fallo. Parlo con te di te.", "Se vuole farlo, lo faccia. Parlo con lei di lei.", "Se volete farlo, fatelo. Parlo con voi di voi."), ("Gli ospiti si sono accomodati, siamo preoccupati.",) * 3,
                      ("Ti porto i libri domani, e ti mando la ricevuta che ti ho portato.", "Le porto i libri domani, e le mando la ricevuta che le ho portato.", "Vi porto i libri domani, e vi mando la ricevuta che vi ho portato."),
                      ("Scrivo per dirti che verrò, per farti gli auguri e per darti la notizia.", "Scrivo per dirle che verrò, per farle gli auguri e per darle la notizia.", "Scrivo per dirvi che verrò, per farvi gli auguri e per darvi la notizia."),
                      ("Ada vuole mandarti i saluti, e Bruno deve dirti una cosa. Puoi fermarti da noi. SCRIVERTI È BELLO.", "Ada vuole mandarle i saluti, e Bruno deve dirle una cosa. Può fermarsi da noi. SCRIVERLE È BELLO.", None),
                      ("Tu sei nostro ospite. Sei tu che decidi, e quelli che porti tu li tengo io.", "Lei è nostro ospite. È lei che decide, e quelli che porta lei li tengo io.", None), ("Se tu fossi qui e avessi sei euro.", "Se lei fosse qui e avessi sei euro.", "Se voi foste qui e avessi sei euro."),
                      ("Ricordati di firmare, e accomodati pure. Siediti. Vattene pure prima.", "Si ricordi di firmare, e si accomodi pure. Si sieda. Se ne vada pure prima.", "Ricordatevi di firmare, e accomodatevi pure. Sedetevi. Andatevene pure prima."),
                      ("Mi ha detto ‘tu vieni sempre’ e 'tu non l'hai visto', un po' tardi.",) * 3):
    ver(L.facili(era, *TL) == lei and not L.resti(lei.replace("avessi", "")), f"al lei: {era[:60]}", (L.facili(era, *TL), L.resti(lei)))
    ver(voi is None or L.facili(era, *TV) == voi, f"al voi: {era[:60]}", L.facili(era, *TV))
# «la porto» o «le porto»? Il programma non lo sa: resta com'era, si segna, e lo dice l'AI
for era, segnate, ai, giusto in (("Ti porto all'aeroporto io.", ["Ti"], "La porto all'aeroporto io.", "La porto all'aeroporto io."), ("Ti ho portato in ospedale.", ["Ti"], "L'ho portata in ospedale.", "L'ho portata in ospedale."), ("Ti mando a prendere da Bruno.", ["Ti"], "La mando a prendere da Bruno.", "La mando a prendere da Bruno."),
                                 ("Non dirlo a nessuno.", ["dirlo"], "Non lo dica a nessuno.", "Non lo dica a nessuno."), ("Non farti pregare.", ["farti"], "Non si faccia pregare.", "Non si faccia pregare."), ("I libri portali a Bruno.", ["portali"], "I libri li porti a Bruno.", "I libri li porti a Bruno."),
                                 ("Conquisterai tutti.", ["Conquisterai"], "Conquisterà tutti.", "Conquisterà tutti."), ("Io entrai e superai la prova.", [], "Lei entrerà e supererà la prova.", "Io entrai e superai la prova.")):
    f = L.facili(era, *TL)
    ver(f == era and L.resti(f) + L._incerte(f) == segnate and L.lette(f"1 | {ai}", [f], {1}, TL).get(1, f) == giusto, f"lo dice l'AI: {era}", (f, L.resti(f), L._incerte(f), L.lette(f"1 | {ai}", [f], {1}, TL)))
ver(L._incerte("Non per altro, non sempre. Il fallo è sui portali, e siamo in sei.") == [] and L.resti("voi sei nostro ospite") == ["voi sei"], "quello che non c'entra non si segna", (L._incerte("Non per altro, non sempre. Il fallo è sui portali, e siamo in sei."), L.resti("voi sei nostro ospite")))
ver(L.resti("Mi ha detto: “tu vieni sempre” e \"ti aspetto\".") == [] and L.resti("Sei stato gentile.") == ["Sei stat"] and L.resti("vedi allegato 3, sei euro, i tuoi") == ["tuoi"], "che cosa resta, fuori dalle virgolette")

# quello che dice l'AI: si prende solo quello che c'entra
righe = ["Sei stato gentile, e la zia Adele ti è grata.", "Mi ha detto «tu vieni sempre». Ti ho chiamato ieri.", "Il pranzo costa 12 euro."]
pulite = [L.facili(r, *TL) for r in righe]
for nome, detto, giusto in (("le parole giuste", "1 | È stato gentile, e la zia Adele le è grata.\n2 | Mi ha detto [[1]]. L'ho chiamata ieri.", {1: "È stato gentile, e la zia Adele le è grata.", 2: "Mi ha detto «tu vieni sempre». L'ho chiamata ieri."}),
                            ("le altre parole restano le sue", "1 | È stato gentilissimo, e la signora Adele le è riconoscente.\n3 | Il pranzo costa 15 euro.", {1: "È stato gentile, e la zia Adele le è grata."}),
                            ("la frase degli altri riscritta: si butta", "2 | Mi ha detto «lei viene sempre». L'ho chiamata ieri.", {}), ("niente", "NIENTE", {}), ("righe che non c'erano", "9 | Ciao\nx | y\n", {}), ("vuota", "", {})):
    ver(L.lette(detto, pulite, {1, 2, 3}, TL) == giusto, f"dall'AI: {nome}", L.lette(detto, pulite, {1, 2, 3}, TL))
ver(L.resti("I sistemi e i problemi dei comitati, i dati e le rate", "voi") == [] and L.resti("Ditemi se fate in tempo", "voi") == ["Ditemi", "fate"], "il voi, e i sistemi", L.resti("I sistemi e i problemi dei comitati, i dati e le rate", "voi"))
ver(L._le_la("La scrivo per la zia. La chiedo un favore, e Le ringrazio. La lettera la scrivo domani. «La scrivo io»") == "Le scrivo per la zia. Le chiedo un favore, e La ringrazio. La lettera la scrivo domani. «La scrivo io»", "«La scrivo» e «Le ringrazio»", L._le_la("La scrivo per la zia. La chiedo un favore, e Le ringrazio. La lettera la scrivo domani. «La scrivo io»"))
testo = L.domanda(nudo(LETTERA), [3], TL)[1]["content"]
ver("[[1]]" in testo and "preoccupare" not in testo and "lasciali dove sono" in testo, "all'AI la frase della zia non arriva", testo[:400])

# due giri al massimo, e quello che resta si dice
chiamate = []


def chi_risponde(*risposte):
    coda = list(risposte)
    chiamate.clear()

    async def chiedi(messaggi):
        chiamate.append(messaggi[1]["content"])
        return coda.pop(0) if coda else ""
    return chiedi


DI_PIU = ["Sei stato gentile con la zia.", "Ti è arrivato il pacco?"]
nuove, ancora = asyncio.run(L.cambiate(DI_PIU, TL, "", chi_risponde("1 | È stato gentile con la zia.", "2 | Le è arrivato il pacco?")))
ver(nuove == ["È stato gentile con la zia.", "Le è arrivato il pacco?"] and not ancora and len(chiamate) == 2 and "riga 2: «Ti»" in chiamate[1] and "1 |" not in chiamate[1].split("IL TESTO")[1].split("Scrivi SOLO")[0], "il secondo giro solo sulle righe rimaste", (nuove, ancora, chiamate[1:]))
nuove, ancora = asyncio.run(L.cambiate(DI_PIU, TL, "", chi_risponde()))
ver(nuove == DI_PIU and list(ancora) == [1, 2] and len(chiamate) == 2, "se l'AI non risponde ci si ferma, e si sa che cosa resta", (nuove, ancora, len(chiamate)))
for risposta, come, resta in (("1 | Porti il modulo in segreteria.", "Porti il modulo in segreteria.", {}), ("NIENTE", "Porta il modulo in segreteria.", {}), ("", "Porta il modulo in segreteria.", {1: ["Porta"]})):
    nuove, ancora = asyncio.run(L.cambiate(["Porta il modulo in segreteria."], TL, "", chi_risponde("NIENTE", risposta)))
    ver(nuove == [come] and ancora == resta and len(chiamate) == 2, f"«Porta…», un ordine o no: risponde «{risposta[:12]}»", (nuove, ancora, len(chiamate)))
nuove, ancora = asyncio.run(L.cambiate(["Gentile signora, La ringrazio. Mi dica se il Suo orario va bene.", "Mi ha detto «la ringrazio»."], ("lei", "tu"), "", chi_risponde("1 | Gentile signora, ti ringrazio. Dimmi se il tuo orario va bene.\n2 | Mi ha detto [[1]].")))
ver(nuove == ["Gentile signora, ti ringrazio. Dimmi se il tuo orario va bene.", "Mi ha detto «la ringrazio»."] and not ancora, "dal lei al tu", (nuove, ancora))
nuove, ancora = asyncio.run(L.cambiate(["Vi scrivo per sapere se avete ricevuto il vostro ordine.", "Ditemi quando potete."], ("voi", "lei"), "", chi_risponde("1 | Le scrivo per sapere se ha ricevuto il suo ordine.\n2 | Mi dica quando può.")))
ver(nuove == ["Le scrivo per sapere se ha ricevuto il suo ordine.", "Mi dica quando può."] and not ancora, "dal voi al lei", (nuove, ancora))

# dentro al Word: la nota, la chiamata, e quella rifatta a modo suo
pulita()
dati = documento(DOC / "lettera direttore.docx", LETTERA)
LETTO = {"Documenti/lettera direttore.docx": "\n".join(nudo(LETTERA))}
scritti = []


# un pezzo solo, o un parere: non si cambia tutta la lettera (1/1/2027)
for t in ("Nella lettera al direttore dagli del lei solo nel saluto", "metti al lei solo la prima riga", "Secondo te dovrei metterla al lei?", "La lettera è al tu: è meglio se la passo al lei?", "mi conviene dargli del lei nella lettera?", "che ne dici di passarla al lei?"):
    ver(L.verso(t) is None, f"non tutta, o non ancora: {t[:60]}", L.verso(t))
for t in ("La lettera è al tu, mettila al lei. Secondo te va bene così?", "Passa la lettera dal tu al lei, solo che le frasi fra virgolette restano", "È meglio se gli diamo del lei? Se sì, passala dal tu al lei", "mettimela al lei, e dimmi se secondo te suona bene"):
    ver(L.verso(t) == ("tu", "lei"), f"questa la vuole: {t[:60]}", L.verso(t))


async def prendi(_dove):
    return dati, "lettera direttore.docx", "Documenti/lettera direttore.docx"


async def esegui(_stato, _nome, a, pronto=False, suoi=None):
    scritti.append((a, suoi, _stato.get("gia_permessi")))
    return "Scritto Documenti/lettera direttore.docx (9 KB), controllato."
s = stato(CHIESTO)
detto = asyncio.run(L.nota(s, CHIESTO, LETTO, prendi, chi_risponde("NIENTE")))
ver("E' GIA' PRONTA" in detto and '"testo": "PRONTO"' in detto and "non trova piu' niente al «tu»" in detto and "qualcun altro" in detto and len(chiamate) == 1, "la nota", (detto[-900:], len(chiamate)))
for t, testi, come in (("correggi gli errori nella lettera", LETTO, "non lo chiede"), (CHIESTO, {"a.pdf": LETTO["Documenti/lettera direttore.docx"]}, "un PDF"), (CHIESTO, {"Documenti/x.docx": "Il pranzo costa 12 euro."}, "li' non c'e' nessun tu"),
                       ("Passa la lettera dal tu al lei", {"Documenti/a.docx": "ti scrivo\nti saluto", "Documenti/b.docx": "ti scrivo\nti saluto"}, "due, e non dice quale")):
    ver(asyncio.run(L.nota(stato(t), t, testi, prendi, chi_risponde())) == "" and not chiamate, f"niente nota: {come}")
ver(asyncio.run(L.nota({**stato(CHIESTO), "modo": "piano"}, CHIESTO, LETTO, prendi, chi_risponde())) == "", "se si pianifica, niente")
NO = "In lettera direttore.docx, nei Documenti, non cambiare il tu in lei, sistema solo la punteggiatura. Salva sopra."
ver(asyncio.run(L.nota(sn := stato(NO), NO, LETTO, prendi, chi_risponde())) == "" and not chiamate and not sn.get("dare_del_lei") and not sn.get("manca_di_sicuro"), "«non cambiare il tu in lei»: niente nota e niente promessa")
d2 = asyncio.run(L.nota(s2 := stato("Passa la lettera dal tu al lei"), "Passa la lettera dal tu al lei", LETTO, prendi, chi_risponde("NIENTE")))
ver("in cima c'e' ancora «Caro Pietro,»" in d2 and s2["dare_del_lei"]["adesso"][0] == "Caro Pietro,", "il saluto che non ha nominato resta, e si dice", d2[-400:])
A_MANO = {"azione": "scrivi", "file": ["Documenti/lettera direttore (2).docx"], "testo": "\n".join(nudo(AL_LEI)).replace("le scrivo", "La scrivo").replace("Tu non ti preoccupare", "Lei non si preoccupi")}
ver(L.sua(s, "scrivi", A_MANO) and L.sua(s, "cambia_testo", {"file": ["lettera direttore.docx"], "cerca": "Caro Pietro", "testo": "Gentile dottor Salani"}) and L.sua(s, "scrivi", {"file": ["lettera direttore.docx"], "testo": "PRONTO"}), "in qualunque modo la riscriva, vale quella pronta")
ver(not L.sua(s, "cambia_testo", {"file": ["altro.docx"], "cerca": "Caro Pietro", "testo": "x"}) and not L.sua(s, "scrivi", {"file": ["promemoria.txt"], "testo": "ciao"}) and not L.sua(s, "cambia_testo", {"file": ["lettera direttore.docx"], "cerca": "Pagina 1", "testo": "Pag. 1"})
    and not L.sua(s, "scrivi", {"file": ["lettera direttore.docx"], "testo": "P.S. Porto io le chiavi.", "in_fondo": True}), "le altre modifiche passano")
esito = asyncio.run(L.fai(s, A_MANO, prendi, esegui))
fatto = base64.b64decode(scritti[0][1]["dati"])
ver(com_e(fatto) == [*AL_LEI, *TESTATE] and scritti[0][0]["file"] == ["Documenti/lettera direttore.docx"] and "preparata dall'app" in esito, "grassetto, intestazione e frase della zia come prima", (com_e(fatto), esito))
resto = lambda d: {n: z.read(n) for z in [zipfile.ZipFile(io.BytesIO(d))] for n in z.namelist() if n != "word/document.xml"}  # noqa: E731
ver(resto(dati) == resto(fatto), "tutto il resto del Word sono gli stessi byte")
ver(L.sua(s, "cambia_testo", {"file": ["lettera direttore.docx"], "cerca": "Caro Pietro", "testo": "Gentile dottor Salani"}) and "E' GIA' FATTO" in asyncio.run(L.fai(s, {"azione": "cambia_testo", "file": ["lettera direttore.docx"], "cerca": "Caro Pietro", "testo": "Gentile dottor Salani"}, prendi, esegui)), "una riga gia' cambiata: e' gia' cosi'")
ver("NON SCRITTO ANCORA" in asyncio.run(L.fai(s, A_MANO, prendi, esegui)) and not L.sua(s, "scrivi", A_MANO) and len(scritti) == 1, "riscritta dopo: si ferma una volta, ripetuta uguale passa")
ver(L.rifatto("ti scrivo\r\nciao\r\n".encode(), "x.txt", {"ti scrivo": "le scrivo"}) == "le scrivo\r\nciao\r\n".encode(), "anche in un testo semplice")

# la richiesta intera, quando ai_router.py ha le sue righe
if hasattr(R, "dare_del_lei"):
    def risponde(messaggi, *_a, **_k):
        return "NIENTE" if "Passi un testo dal «" in str(messaggi[0].get("content")) else None
    casa_finta.RIGA[0] = risponde
    LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/lettera direttore.docx"]})]
    PRONTA = [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/lettera direttore.docx"], "testo": "PRONTO"})]
    for nome, mosse, modo, no, giusto in (("la chiamata corta", [PRONTA], "auto", "", AL_LEI), ("riscritta a mano, in una copia e poi sopra", [[("pc_file_cambia", A_MANO)], [("pc_file_cambia", {**A_MANO, "file": ["Documenti/lettera direttore.docx"], "sostituisci": True})]], "auto", "", AL_LEI),
                                          ("risponde senza farlo", [], "auto", "", AL_LEI), ("in Manuale, e dice di no", [PRONTA], "manuale", "L'utente NON ha dato il permesso: non e' stato fatto.", LETTERA)):
        pulita()
        documento(DOC / "lettera direttore.docx", LETTERA)
        RISPOSTA[0] = no
        jack(CHIESTO, LEGGI, *mosse, *["La lettera adesso è al lei, e in cima c'è «Gentile dottor Salani». Le altre parole sono le tue."] * 4, modo=modo)
        ver(com_e((DOC / "lettera direttore.docx").read_bytes()) == [*giusto, *TESTATE] and len(list(DOC.iterdir())) == 1 and bool(DOMANDE) >= bool(no), f"dal vivo: {nome}", (com_e((DOC / "lettera direttore.docx").read_bytes()), [p.name for p in DOC.iterdir()]))
    RISPOSTA[0] = ""
    pulita()
    documento(DOC / "lettera direttore.docx", LETTERA)
    jack(NO, LEGGI, *["Ho guardato la punteggiatura: era già a posto."] * 4)
    ver(com_e((DOC / "lettera direttore.docx").read_bytes()) == [*LETTERA, *TESTATE], "dal vivo: «non cambiare il tu in lei», e la lettera resta com'è", com_e((DOC / "lettera direttore.docx").read_bytes()))
    casa_finta.RIGA[0] = None

# i testi enormi
da = time.perf_counter()
for t in ("dagli del lei " * 9000, "il tu in " * 12000, "forma di cortesia " * 6000, "al posto di " * 9000, "ti scrivo " * 12000, "«" * 50000, "non mi lo " * 9000, "a" * 100000, "se hai " * 15000, "non metterla al lei " * 3000, "lasciala al tu " * 4000, "non " * 20000, "ti mando domani " * 6000, "che ti " * 9000, "'a " * 20000, "te e " * 15000, "\t" * 60000):
    L.verso(t), L.al_posto(t, [t[:500]]), L.facili(t[:20000], *TL), L.resti(t), L._raddrizza(t[:20000])
ver(time.perf_counter() - da < 6, "svelto sui testi enormi", time.perf_counter() - da)
ver(not re.search(r"(?i)\b(?:salani|adele)\b", L.domanda(["x"], [1], TL)[1]["content"]), "nelle istruzioni nessun nome")
fine()
