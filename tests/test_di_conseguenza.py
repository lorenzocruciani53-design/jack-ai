"""«Il portone costa 2.340 e non 2.430, sistema anche quello che cambia di conseguenza»: la quota, l'acconto, e niente detto fatto che non sta scritto (1/1/2027)."""
from casa_finta import DOC, fine, jack, pulita, ver
import docx
from app import di_conseguenza as D

pulita()
TESTO = ["La ditta Ferrobello chiede 2.430 euro, la ditta Porte Lunari chiede 2.790 euro.", "Favorevoli 6, contrari 2, astenuti 1. La proposta è approvata.",
         "La spesa di 2.430 euro si divide in parti uguali fra le dodici famiglie: sono 202,50 euro a famiglia, da versare entro il 31 gennaio 2027. Alla ditta si paga subito un acconto del 30 per cento, cioè 729 euro, coi soldi che ci sono in cassa.",
         "Le lampadine costano 243 euro e li anticipa Ugo Bruni."]
tutto = "\n".join(TESTO)
d = {(x[1], x[2]) for x in D.dipendono(tutto, "2.430", "2.340")}
ver(d == {("202,50", "195"), ("729", "702")}, "la quota e l'acconto, e non le lampadine né i voti", d)
ver(D.dipendono(tutto, "2.790", "2.800") == [], "da quell'altro prezzo non dipende niente", D.dipendono(tutto, "2.790", "2.800"))
ver(D._scritto(1234.5, "2.430") == "1.234,50" and D._scritto(1234, "2430") == "1234" and D._scritto(1234, "2.430,00") == "1.234,00" and D._scritto(702, "729") == "702", "scritti come quelli di prima",
    [D._scritto(1234.5, "2.430"), D._scritto(1234, "2430"), D._scritto(1234, "2.430,00"), D._scritto(702, "729")])
ver({(x[1], x[2]) for x in D.dipendono("In tre settimane da 120 euro l'una sono 360 euro.", "120", "130")} == {("360", "390")}, "anche le moltiplicazioni", D.dipendono("In tre settimane da 120 euro l'una sono 360 euro.", "120", "130"))
ver(D.coppie("- **Acconto del 30%**: era 729 euro, ora 702 euro (30% di 2.340)") == [("729", "702")], "«era 729, ora 702»", D.coppie("- **Acconto del 30%**: era 729 euro, ora 702 euro (30% di 2.340)"))
ver(D.coppie("Preventivo: 2.430 → 2.340 euro. L'acconto passa da 729 a 702 euro. La quota è 195 euro (era 202,50).") == [("2.430", "2.340"), ("729", "702"), ("202,50", "195")], "le altre forme",
    D.coppie("Preventivo: 2.430 → 2.340 euro. L'acconto passa da 729 a 702 euro. La quota è 195 euro (era 202,50)."))
ver(not D.coppie("6 favorevoli, 1 contrario, 2 astenuti (era 6, 2, 1). Dalle 20.30 alle 22.15, il 10/12/2026."), "i voti e gli orari no", D.coppie("6 favorevoli, 1 contrario, 2 astenuti (era 6, 2, 1). Dalle 20.30 alle 22.15, il 10/12/2026."))


def word():
    w = docx.Document()
    for t in TESTO:
        w.add_paragraph(t)
    w.save(DOC / "verbale assemblea.docx")


dentro = lambda: "\n".join(p.text for p in docx.Document(DOC / "verbale assemblea.docx").paragraphs)
F = "Documenti/verbale assemblea.docx"
leggi, spesa = [("pc_file_leggi", {"azione": "leggi", "file": [F]})], [("pc_file_cambia", {"azione": "cambia_testo", "file": [F], "cerca": "2.430", "testo": "2.340"})]
quota = [("pc_file_cambia", {"azione": "cambia_testo", "file": [F], "cerca": "202,50", "testo": "195"})]
RISPOSTA = "Fatto. Ho corretto il Word:\n- Preventivo Ferrobello: 2.430 → 2.340 euro\n- Quota a famiglia: 202,50 → 195 euro\n- Acconto del 30%: era 729 euro, ora 702 euro"
CHIESTO = "Nel Word verbale assemblea, nei Documenti, il portone costa 2.340 euro e non 2.430. Me lo correggi? Sistema anche quello che cambia di conseguenza, il resto non toccarlo"

word()
r, volte = jack(CHIESTO, leggi, spesa, quota, RISPOSTA, RISPOSTA, RISPOSTA)
ver("VIENE DA QUEL NUMERO" in str(volte) and "702" in dentro() and "729" not in dentro(), "l'acconto detto e non scritto lo scrive l'app", dentro()[-260:])
ver(dentro().count("2.340") == 2 and "195 euro" in dentro() and "243 euro" in dentro() and "2.790" in dentro(), "e il resto è rimasto com'era", dentro())

word()
r, volte = jack("Nel Word verbale assemblea, nei Documenti, il portone costa 2.340 euro e non 2.430, correggilo", leggi, spesa, "Fatto: ho corretto il prezzo del portone in 2.340 euro. Da quel prezzo vengono anche la quota (195 euro) e l'acconto (702 euro), che nel verbale sono ancora quelli di prima.",
                "Fatto: ho corretto il prezzo del portone in 2.340 euro. La quota e l'acconto sono ancora quelli di prima.")
ver("non toccarli" in str(volte) and "729" in dentro() and "202,50" in dentro(), "se non l'ha chiesto si dice soltanto", dentro()[-260:])

word()
tre = [("pc_file_cambia", {"azione": "cambia_testo", "file": [F], "cerca": "729", "testo": "702"})]
r, volte = jack(CHIESTO, leggi, spesa, quota, tre, RISPOSTA)
ver("702" in dentro() and "l'ha appena scritto l'app" not in str(volte) and "702" in r["reply"], "se l'ha fatto davvero non si aggiunge niente", r["reply"][:200])
fine()
