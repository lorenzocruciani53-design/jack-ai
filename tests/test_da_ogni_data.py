"""Cinque marmellate, ognuna con la sua data, «durano un anno e mezzo da quando le ho fatte»: due scadenze su cinque erano sbagliate di un mese (1/1/2027).
E le volte che non si sa: allora non si dice niente, e quello che e' giusto resta com'e'."""
import datetime
import random
import time

from casa_finta import fine, ver

from app import da_ogni_data as D

OGGI = datetime.date(2027, 1, 1)
DOC = """MARMELLATE DEL 2026

ALBICOCCHE, fatta il 4 luglio
   zucchero 1 chilo e 2
   succo di limone 80 g

PRUGNE, fatta il 30 agosto
   prugne 4 kg
   zucchero 900 g

FICHI E NOCI, fatta il 12 settembre
   noci 300 g
   fichi 2 kg e mezzo

ZUCCA E ZENZERO, fatta il 18 ottobre
   zucca 2 kg
   succo di limone 0,1 kg

CIPOLLE ROSSE, fatta il 7 novembre
   cipolle rosse un chilo e mezzo

Vasetti: albicocche e prugne in quelli grandi da 340 g, tutte le altre in quelli piccoli da 220 g.
Ne sono venuti 46 in tutto.
Tappi nuovi dalla ferramenta, 333 5550751
"""
CHIEDE = "In marmellate 2026, nei Documenti, ho segnato che cosa ci ho messo e quando le ho fatte. Mi prepari le etichette in un Word, una per tipo? Ci va il nome, gli ingredienti in fila da quello che ce n'è di più a quello che ce n'è di meno, senza scrivere quanto, il peso del vasetto, e da consumare entro: durano un anno e mezzo da quando le ho fatte, basta mese e anno."


def contate(chiede, doc, nome="Documenti/appunti.txt", oggi=OGGI):
    s = {}
    D.nota(s, chiede, {nome: doc}, oggi)
    return {x["cosa"]: x["fine"].isoformat() for x in s.get("date_contate") or []}


s = {}
n = D.nota(s, CHIEDE, {"Documenti/marmellate 2026.txt": DOC}, OGGI)
ver([x["fine"].strftime("%m/%Y") for x in s["date_contate"]] == ["01/2028", "02/2028", "03/2028", "04/2028", "05/2028"] and "ALBICOCCHE: dal 4 luglio 2026, arriva al 4 gennaio 2028 (01/2028)" in n and n in s["letti_pc"], "le cinque marmellate", n)

CUCINA = "Dove | Tipo | Ultimo controllo\nCucina | polvere | 2026-07-31 00:00:00\nGarage | CO2 | 2026-11-03 00:00:00\nOfficina | polvere | 2025-12-15 00:00:00"
for nome, chiede, doc, giuste in (
        ("gli estintori, ogni sei mesi", "quando vanno ricontrollati? il controllo va rifatto ogni sei mesi", CUCINA, {"Cucina": "2027-01-31", "Garage": "2027-05-03", "Officina": "2026-06-15"}),
        ("la durata scritta nel documento", "quando scadono le garanzie?", "Garanzie: 24 mesi dalla consegna\n\n- Forno: consegnato il 3/2/2025\n- Frigo: consegnato il 29/2/2024", {"Forno": "2027-02-03", "Frigo": "2026-02-28"}),
        ("ognuna la sua", "fino a quando vale ogni garanzia?", "Forno, comprato il 3 febbraio 2025, garanzia 2 anni\nFrigo, comprato il 10 maggio 2024, garanzia di 5 anni\nPhon, comprato il 7 giugno 2026, garanzia un anno", {"Forno": "2027-02-03", "Frigo": "2029-05-10", "Phon": "2027-06-07"}),
        ("senza l'anno, l'ultima volta che e' passato", "durano sei mesi da quando le ho aperte, quando scadono?", "Crema viso aperta il 20 novembre\nSmalto aperto il 3 marzo", {"Crema viso": "2027-05-20", "Smalto": "2026-09-03"}),
        ("settimane dopo", "Il richiamo va fatto 3 settimane dopo. Quando?", "Birba: vaccinata il 20/12/2026\nOtto: vaccinato il 28/12/2026", {"Birba": "2027-01-10", "Otto": "2027-01-18"}),
        ("la data davanti", "scadono tre mesi dopo che le ho fatte", "4 ottobre 2026: pesto\n9 novembre 2026: ragu'", {"pesto": "2027-01-04", "ragu'": "2027-02-09"}),
        ("due anni scritti, uno per pezzo", "durano un anno da quando le ho fatte, entro quando vanno consumate?", "2025\n\nPesche, fatte il 5 agosto\n\n2026\n\nMore, fatte il 6 agosto", {"Pesche": "2026-08-05", "More": "2027-08-06"}),
        ("un anno e sei mesi", "scadono un anno e sei mesi dopo la data", "Uno del 4 luglio 2026\nDue dell'8 luglio 2026", {"Uno": "2028-01-04", "Due": "2028-01-08"})):
    ver(contate(chiede, doc) == giuste, nome, contate(chiede, doc))

for nome, chiede, doc in (
        ("non chiede fino a quando", "Mi riassumi gli appunti?", DOC),
        ("due durate diverse", "quelle con la frutta durano un anno, le cipolle durano sei mesi: entro quando?", DOC),
        ("nessuna durata", "entro quando vanno consumate?", DOC),
        ("la scadenza c'e' gia'", "la garanzia dura due anni, quando scade?", "Forno: scade il 3/2/2027\nFrigo: scade il 5/6/2028"),
        ("due date per riga", "la garanzia dura due anni da quando l'ho comprato, quando scade?", "Forno | 03/02/2025 | 10/02/2025\nFrigo | 04/02/2025 | 12/02/2025"),
        ("i compleanni", "l'iscrizione vale un anno dalla data, quando scade?", "Nome | Nato il\nInes | 03/02/2015\nFulvio | 04/05/2014"),
        ("lo stesso nome due volte", "il controllo va rifatto ogni anno, quando?", "Caldaia: fatto il 3/2/2025\nCaldaia: fatto il 5/2/2026"),
        ("una cosa sola", "dura due anni dall'acquisto, quando scade?", "Ricevuta del 3 febbraio 2025"),
        ("da oggi", "scade un anno da oggi, entro quando la pago?", "Forno, comprato il 3 febbraio 2025\nFrigo, comprato il 10 maggio 2024"),
        ("due anni fa", "la ditta che ho chiamato due anni fa, entro quando mi aveva consegnato?", "Forno, comprato il 3 febbraio 2025\nFrigo, comprato il 10 maggio 2024"),
        ("ogni mese si paga", "ogni mese pago l'affitto: entro quando ho pagato?", "Gennaio: pagato il 3/1/2026\nFebbraio: pagato il 4/2/2026"),
        ("un futuro senza anno", "l'acconto scade 10 giorni dopo la consegna", "Divano: 15 marzo\nTavolo: 20 aprile"),
        ("un mese e mezzo", "durano un mese e mezzo da quando le ho fatte, entro quando?", DOC),
        ("numeri che non sono date", "durano un anno da quando le ho fatte, entro quando?", "Pesche 3.5 kg\nMore 1/2 kg\nFichi 12-15 pezzi")):
    ver(contate(chiede, doc) == {}, f"niente: {nome}", contate(chiede, doc))

MISTE = "Conserva di pomodoro, fatta il 3 agosto 2026\nConserva di melanzane, fatta il 10 agosto 2026\nMarmellata di more, fatta il 12 settembre 2026"
OGNUNA = {"Conserva di pomodoro": "2027-08-03", "Conserva di melanzane": "2027-08-10", "Marmellata di more": "2028-03-12"}
for chiede in ("le conserve durano 12 mesi, le marmellate 18 mesi: quando scadono?", "le conserve 12 mesi e le marmellate 18 mesi, scrivi la scadenza", "Le conserve durano un anno, le marmellate un anno e mezzo: entro quando?", "scadono dopo 12 mesi le conserve, 18 mesi le marmellate",
               "le conserve durano 12 mesi, le marmellate 18: quando scadono?", "Le conserve durano 12 mesi. Le marmellate durano 18 mesi. Mi scrivi le scadenze?",
               "le marmellate 18, le conserve 12 mesi: quando scadono?", "le conserve durano un anno, le marmellate invece diciotto mesi: la scadenza?"):
    ver(contate(chiede, MISTE) == OGNUNA, f"a ognuna la sua: {chiede}", contate(chiede, MISTE))
ver(contate("quando scadono?", "Le conserve durano 12 mesi, le marmellate 18 mesi.\n\n" + MISTE) == OGNUNA, "anche scritto nel documento", contate("quando scadono?", "Le conserve durano 12 mesi, le marmellate 18 mesi.\n\n" + MISTE))
CASA = "Forno, comprato il 3 febbraio 2025\nLavatrice, comprata il 10 maggio 2024"
for chiede, doc in (("le conserve durano 12 mesi, le marmellate 18 mesi: quando scadono?", MISTE + "\nPesto, fatto il 9 settembre 2026"), ("scadono dopo 12 mesi, quelle di more dopo 18", MISTE), ("scadono dopo 12 mesi, quelle di more 18", MISTE), ("la garanzia è di 2 anni, 3 per la lavatrice: quando scade?", CASA),
                    ("la garanzia dura 2 anni, tre per la lavatrice: quando scade?", CASA), ("durano 12 mesi, le marmellate 18 mesi: quando scadono?", MISTE), ("le conserve durano 12 mesi, le marmellate 18 mesi: quando scadono?", DOC), ("quando scadono?", "Durano 12 mesi, quelle di more 18 mesi.\n\n" + MISTE),
                    ("le conserve e le marmellate 12 mesi, le marmellate di more 18 mesi: la scadenza?", MISTE), ("durano un mese e mezzo, le marmellate 18 mesi: quando scadono?", MISTE), ("durano 12 mesi, ma quelle di more invece 18 da quando le ho fatte: quando scadono?", MISTE), ("quelle di more 18, tutte le altre 12 mesi: quando scadono?", MISTE), ("la garanzia dura due anni, per la lavatrice tre se non sbaglio: quando scade?", CASA), ("durano 12 mesi, in frigo 3 settimane dopo aperte: quando scadono?", MISTE),
                    ("le conserve 6 mesi, scrivi la scadenza", "Durano 12 mesi.\n\n" + MISTE)):
    ver(contate(chiede, doc) == {}, f"due durate, e non si sa di chi: {chiede}", contate(chiede, doc))
TABELLA = "Cosa | Tipo | Fatta il\nPomodoro | conserva | 3/8/2026\nMelanzane | conserva | 10/8/2026\nMore | marmellata | 12/9/2026\nFichi | marmellata | 13/9/2026"
SEZIONI = "LA DISPENSA\n\nCONSERVE\nPomodoro, fatto il 3 agosto 2026\nMelanzane, fatte il 10 agosto 2026\n\nMARMELLATE\n\nMore, fatte il 12 settembre 2026\n\nFichi, fatti il 13 settembre 2026"
for nome, doc in (("in una colonna", TABELLA), ("nel titolo sopra", SEZIONI)):
    ver(contate("le conserve durano 12 mesi, le marmellate 18 mesi: quando scadono?", doc) == {"Pomodoro": "2027-08-03", "Melanzane": "2027-08-10", "More": "2028-03-12", "Fichi": "2028-03-13"}, f"di che tipo e', sta scritto {nome}", contate("le conserve durano 12 mesi, le marmellate 18 mesi: quando scadono?", doc))
    ver(set(contate("le conserve durano 12 mesi: quando scadono?", doc)) == {"Pomodoro", "Melanzane"}, f"solo le conserve, {nome}", contate("le conserve durano 12 mesi: quando scadono?", doc))
    for chiede in ("durano un anno, le marmellate il doppio: quando scadono?", "durano un anno, tranne le marmellate: quando scadono?", "durano un anno, le marmellate di più: quando scadono?", "durano un anno, quelle di more un po' di più: quando scadono?", "durano un anno, le marmellate no: quando scadono?", "durano un anno, le marmellate durano di più: quando scadono?", "durano un anno, a parte i fichi: quando scadono?", "scadono dopo 12 mesi, tranne le more che arrivano a 18"):
        ver(contate(chiede, doc) == {}, f"qualcuna fa eccezione, {nome}: {chiede}", contate(chiede, doc))
    ver(len(contate("durano un anno, scrivilo in grande se no non si legge: quando scadono?", doc)) == 4, f"«se no» non e' un'eccezione, {nome}")
SOLO = {k: v for k, v in OGNUNA.items() if "Conserva" in k}
ver(contate("le conserve durano 12 mesi: quando scadono?", MISTE) == SOLO and contate("quando scadono?", "Le conserve durano 12 mesi.\n\n" + MISTE) == SOLO, "parla solo delle conserve: delle marmellate non si dice niente", contate("le conserve durano 12 mesi: quando scadono?", MISTE))
ver(contate("le conserve durano 12 mesi e le marmellate 18 da quando le ho fatte: la scadenza?", MISTE) == OGNUNA, "«da quando le ho fatte» non e' il nome di una cosa")
for chiede, doc, quante in (("durano un anno da quando le ho fatte, una etichetta per tipo, 2 colonne per foglio: quando scadono?", MISTE, 3), ("quali garanzie scadono nei prossimi 6 mesi?", "Garanzia di 2 anni\n\n" + CASA, 2), ("la caldaia l'ho cambiata due anni fa; la garanzia dura 2 anni, quando scade?", CASA, 2),
                            ("durano 12 mesi, le conserve e le marmellate: tutte 12 mesi, quando scadono?", MISTE, 3), ("ne ho fatti 46, durano 12 mesi da quando le ho fatte: il 18 passa Ines alle 18, quando scadono? Sei il migliore, e mettile tutte e tre in fila", MISTE, 3)):
    ver(len(contate(chiede, doc)) == quante, f"una durata sola, e il resto non c'entra: {chiede}", contate(chiede, doc))

# ---- i casi del ricontrollo (1/1/2027): la data che vuole e' un'altra, o nel foglio c'e' gia' l'arrivo
FIRME = "Palestra: firmato il 4 luglio 2026\nTelefono: firmato il 12 agosto 2026"
FATTURE = "Fattura Tigli: 10/12/2026\nFattura Verdolini: 15/11/2026"
for chiede, doc in (("La disdetta va mandata 30 giorni prima della scadenza, e i contratti durano un anno dalla firma: entro quando la mando?", FIRME), ("I contratti durano un anno dalla firma e vanno disdetti prima del rinnovo: entro quando?", FIRME), ("durano un anno dalla firma, col preavviso di un mese: entro quando scrivo?", FIRME),
                    ("pagamento a 60 giorni dalla data della fattura, fine mese: quando scadono?", FATTURE), ("60 giorni dalla fattura, entro l'ultimo giorno del mese: quando scadono?", FATTURE), ("la tessera vale un anno dall'iscrizione e scade sempre a fine mese: quando scadono?", "Ada: iscritta il 10/03/2026\nBruno: iscritto il 5/06/2026"),
                    ("si pagano 30 giorni dopo la fattura: quando scadono?", "Le fatture si pagano fine mese.\n\n" + FATTURE), ("il rimborso arriva 10 giorni lavorativi dopo la consegna: entro quando?", "Maglia: consegnata il 10/12/2026\nScarpe: consegnate il 12/12/2026"),
                    ("I prodotti durano 12 mesi da quando li compro: quali scadono prima?", "DATE DI SCADENZA\nLatte in polvere: 4 luglio 2027\nFarina: 12 agosto 2027"), ("durano un anno, quali scadono prima?", "Da consumare entro:\n- Latte in polvere 4/07/2026\n- Farina 12/08/2026"),
                    ("durano un anno, quali scadono prima?", "LA DISPENSA\n\nDa consumare entro\n\nLatte in polvere 4/07/2026\n\nFarina 12/08/2026"), ("Le polizze durano un anno: quando scadono?", "Polizza | Rinnovo\nAuto | 04/07/2027\nCasa | 12/08/2027"), ("Le polizze durano un anno: quando scadono?", "Polizza | Rinnovo\nAuto | 04/07/2027\nCasa | 12/08/2026\nMoto | 13/08/2026"),
                    ("la revisione è ogni due anni: quando tocca?", "Auto | Revisione\nPanda | 10/03/2027\nFurgone | 05/06/2027"), ("il controllo va fatto ogni anno, quando tocca?", "Ada: controllo il 10/03/2027\nBruno: controllo il 5/06/2027"), ("i prodotti durano 12 mesi da quando li compro: quali scadono?", "Latte in polvere: 4 luglio 2027\nFarina: 12 agosto 2027"),
                    ("durano 6 mesi dopo l'apertura, quando li butto?", "Crema viso: comprata il 10/12/2026\nSmalto: comprato il 28/12/2026"), ("ho 14 giorni dalla consegna per restituire: entro quando?", "Maglia: ordinata il 10/12/2026\nScarpe: ordinate il 28/12/2026")):
    ver(contate(chiede, doc) == {}, f"niente, la data e' un'altra: {chiede[:60]} / {doc[:40]!r}", contate(chiede, doc))
for chiede, doc, giuste in (("la revisione è ogni due anni: quando tocca?", "Auto | Revisione\nPanda | 10/03/2026\nFurgone | 05/06/2025", {"Panda": "2028-03-10", "Furgone": "2027-06-05"}), ("il saldo si paga 10 giorni dopo la consegna: entro quando?", "Divano: consegna il 15/3/2027\nTavolo: consegna il 20/4/2027", {"Divano": "2027-03-25", "Tavolo": "2027-04-30"}),
                            ("l'abbonamento vale 12 mesi, quando scade?", "Ada: valido dal 4/07/2027\nBruno: valido dal 12/08/2026", {"Ada": "2028-07-04", "Bruno": "2027-08-12"}), ("la garanzia dura due anni: quali scadono entro fine mese?", CASA, {"Forno": "2027-02-03", "Lavatrice": "2026-05-10"}),
                            ("durano un anno: quando scadono?", "SCADENZE DELLA DISPENSA\n\nLatte in polvere, comprato il 4/07/2026\nFarina, comprata il 12/08/2026", {"Latte in polvere": "2027-07-04", "Farina": "2027-08-12"}), ("durano 6 mesi dopo l'apertura, quando li butto?", "Crema viso: aperta il 10/12/2026\nSmalto: aperto il 28/12/2026", {"Crema viso": "2027-06-10", "Smalto": "2027-06-28"})):
    ver(contate(chiede, doc) == giuste, f"queste si contano ancora: {chiede[:60]}", contate(chiede, doc))
for chiede, doc in (("la garanzia dura due anni dall'acquisto: quando scade? E mettimi un promemoria un mese prima", CASA), ("la garanzia dura due anni dall'acquisto: quando scade?", "La disdetta dell'assistenza va mandata un mese prima.\n\n" + CASA)):
    st = {}
    n = D.nota(st, chiede, {"Documenti/casa.txt": doc}, OGGI)
    ver("Forno: dal 3 febbraio 2025" in n and D.manca(st, "- Forno: entro il 3 gennaio 2027\n- Lavatrice: entro il 10 aprile 2026") == "" and D.fermo(st, {"testo": "- Forno: entro il 3 gennaio 2027"}) == "", "accanto ci va un'altra data: le mie le dice, e le sue non le giudica", n)

# ------------------------------------------------------------------ nel documento e nella risposta
def nuovo():
    st = {}
    D.nota(st, CHIEDE, {"Documenti/marmellate 2026.txt": DOC}, OGGI)
    return st


def scheda(nome, dentro, entro):
    return f"{nome.upper()}\n\nIngredienti: {dentro}\n\nPeso vasetto: 340 g\n\nDa consumare entro: {entro}"


QUALI = [("Albicocche", "albicocche, zucchero, succo di limone", "01/2028"), ("Prugne", "prugne, zucchero, cannella", "02/2028"), ("Fichi e noci", "fichi, zucchero, noci", "03/2028"), ("Zucca e zenzero", "zucca, zucchero, mele", "04/2028"), ("Cipolle rosse", "cipolle rosse, zucchero", "05/2028")]


def modi(quali):
    """Lo stesso foglio scritto in cinque modi."""
    return {"una riga per uno": {"tabella": [["Etichetta", "Testo"], *([n, scheda(n, d, e)] for n, d, e in quali)]},
            "a sezioni": {"sezioni": [{"titolo": n, "testo": f"Ingredienti: {d}\nVasetto da 340 g\nDa consumare entro {e}"} for n, d, e in quali]},
            "una accanto all'altra": {"tabella": [[scheda(n, d, e) for n, d, e in quali[:3]], [scheda(n, d, e) for n, d, e in quali[3:]] + [""]]},
            "per colonne": {"tabella": [[n for n, _d, _e in quali], [d for _n, d, _e in quali], [f"entro {e}" for _n, _d, e in quali]]},
            "con le colonne": {"fogli": [{"nome": "Foglio", "righe": [["Marmellata", "Fatta il", "Da consumare entro"], *([n, "04/07/2026" if n == "Albicocche" else "", e] for n, _d, e in quali)]}]},
            "tutto un testo": {"testo": "\n\n".join(scheda(n, d, e) for n, d, e in quali)}}


STORTI = [(n, d, "12/2027" if n in ("Albicocche", "Prugne") else e) for n, d, e in QUALI]
for modo, a in modi(QUALI).items():
    ver(D.fermo(nuovo(), a) == "", f"giusto, e parte: {modo}", D.fermo(nuovo(), a))
for modo, a in modi(STORTI).items():
    st = nuovo()
    no = D.fermo(st, a)
    ver(no.startswith("NON CREATO") and "ALBICOCCHE: hai scritto «12/2027»" in no and "(02/2028)" in no and "FICHI" not in no and "ZUCCA" not in no and D.fermo(st, a) == "", f"sbagliato, e torna indietro una volta: {modo}", no)
for come in ("gennaio 2028", "gen. 2028", "4 gennaio 2028", "04/01/2028", "1/2028", "01-2028", "3 gennaio 2028", "01/28"):
    ver(D.fermo(nuovo(), {"testo": scheda("Albicocche", "albicocche", come)}) == "", f"va bene anche scritta cosi': {come}", D.fermo(nuovo(), {"testo": scheda("Albicocche", "albicocche", come)}))
for come in ("dicembre 2027", "4 dicembre 2027", "04/01/2027", "1/2029", "12/27", "20 gennaio 2028"):
    ver(D.fermo(nuovo(), {"testo": scheda("Albicocche", "albicocche", come)}) != "", f"si vede anche scritta cosi': {come}")
GIUSTA = "Ecco fatto:\n\n" + "\n".join(f"- **{n}** – {d} – entro **{e}**" for n, d, e in QUALI) + "\n\nDurano un anno e mezzo."
st = nuovo()
ver(D.manca(nuovo(), GIUSTA) == "", "la risposta giusta passa")
ver("PRUGNE: hai scritto «01/2028»" in D.manca(st, GIUSTA.replace("02/2028", "01/2028")) and D.manca(st, GIUSTA.replace("02/2028", "01/2028")) == "", "quella sbagliata torna indietro una volta")
ver(D.manca(nuovo(), "| Marmellata | Scadenza |\n|---|---|\n| Albicocche | 12/2027 |\n| Prugne | 02/2028 |") != "", "anche in una tabella della risposta")
for nome, r in (("parla d'altro", "Le albicocche si raccolgono da giugno 2027. Le prugne le trovi a settembre 2027."), ("senza date", "Ho fatto le etichette di albicocche, prugne, fichi e noci."), ("la data di quando l'ha fatta", "- Albicocche, fatta a luglio 2026: durano un anno e mezzo"),
                ("la mostra", "Il banco della pro loco è a marzo 2027: porta le albicocche e le prugne."), ("due cose nella stessa riga", "Albicocche e prugne vanno consumate entro 02/2028."), ("giusta, e una raccolta", "- Albicocche: entro 01/2028, la prossima la fai a luglio 2027"), ("niente", ""), ("non e' un testo", None)):
    ver(D.manca(nuovo(), r) == "", f"non c'entra: {nome}", D.manca(nuovo(), r))
ver(D.manca(nuovo(), "- Albicocche: per sicurezza meglio finirle entro novembre 2027") == "" and D.manca(nuovo(), "- Albicocche: promemoria entro il 4 dicembre 2027") == "", "un consiglio e un promemoria non sono la scadenza")
ver(D.fermo({}, modi(STORTI)["a sezioni"]) == "" and D.manca({}, GIUSTA) == "", "senza date contate non dice mai niente")

st = nuovo()
D.nota(st, CHIEDE, {"Documenti/marmellate 2026.txt": DOC}, OGGI)
ver(len(st["date_contate"]) == 5, "letto due volte: una data sola per ognuna", len(st["date_contate"]))
D.nota(st, CHIEDE, {"Documenti/altre 2026.txt": "PRUGNE, fatta il 2 febbraio\n\nMORE, fatta il 3 agosto"}, OGGI)
ver({x["cosa"] for x in st["date_contate"]} == {"ALBICOCCHE", "FICHI E NOCI", "ZUCCA E ZENZERO", "CIPOLLE ROSSE", "MORE"}, "due documenti con due date per le prugne: di quelle non si dice niente", st["date_contate"])

# duecento elenchi a caso: i conti rifatti qui col calendario, e i documenti giusti non si fermano mai
random.seed(7)
bene = fermi = visti = 0
for _ in range(200):
    nomi = random.sample(["forno", "frigo", "caldaia", "stufa", "phon", "trapano", "lavatrice", "tosaerba"], random.randint(2, 6))
    nate = {x: datetime.date(2023, 1, 1) + datetime.timedelta(random.randint(0, 1400)) for x in nomi}
    mesi = random.choice([3, 6, 12, 18, 24, 36])
    detta = {3: "3 mesi", 6: "sei mesi", 12: "un anno", 18: "un anno e mezzo", 24: "due anni", 36: "36 mesi"}[mesi]
    st = {}
    D.nota(st, f"la garanzia dura {detta} dall'acquisto: fammi un foglio con le scadenze", {"Documenti/acquisti.txt": "\n".join(f"{x}: comprato il {d.day}/{d.month}/{d.year}" for x, d in nate.items())}, OGGI)
    arrivi = {x: ((d.year * 12 + d.month - 1 + mesi) // 12, (d.year * 12 + d.month - 1 + mesi) % 12 + 1) for x, d in nate.items()}
    bene += {x["cosa"]: (x["fine"].year, x["fine"].month) for x in st["date_contate"]} == arrivi
    foglio = [["Cosa", "Comprato il", "Scade"], *([x, f"{nate[x]:%d/%m/%Y}", f"{m:02d}/{a}"] for x, (a, m) in arrivi.items())]
    fermi += D.fermo(dict(st), {"fogli": [{"righe": foglio}]}) != "" or D.manca(dict(st), "\n".join(f"- {r[0]}, comprato il {r[1]}: scade a {D._NOMI[int(r[2][:2]) - 1]} {r[2][3:]}" for r in foglio[1:])) != ""
    a, m = arrivi[nomi[0]]
    foglio[1 + list(nate).index(nomi[0])][2] = f"{m % 12 + 1:02d}/{a + (m == 12)}"
    visti += D.fermo(dict(st), {"fogli": [{"righe": foglio}]}) != ""
for pezzo in (" ", "\t", "a", "1", "1.", "prima ", "fine ", "dal ", "l'", "giorni ", "consumare ", "entro "):
    t0 = time.thread_time()
    for x in (D._DISDETTA, D._FINE_MESE, D._AVVISO, D._ALTRA_DATA, D._TITOLO_FINE, D._COMINCIA, *D._EVENTI.values()):
        x.search((pezzo * 60_000)[:60_000] + "§")
    ver(time.thread_time() - t0 < 1, f"sessantamila volte {pezzo!r}", round(time.thread_time() - t0, 2))
ver(bene == 200, "duecento conti giusti", bene)
ver(fermi == 0, "duecento documenti giusti, mai fermati", fermi)
CURRICULUM = "Ivana Conti\nnata a Latina il 4 giugno 1995\n\nCommessa, negozio di scarpe\ndal 12 marzo 2024, contratto di un anno\n\nBabysitter\ndal 3 maggio 2025, contratto di un anno"
ver("1995" not in (n := D.nota({}, "aggiorna il curriculum, scrivi quando scadono i contratti", {"Documenti/curriculum.docx": CURRICULUM}, OGGI)) and "giugno" not in n, "la data di nascita non è l'inizio di niente", n)
ver(D._date("il 4 giugno 1995") == [] and len(D._date("il 4 giugno 2025")) == 1 and len(D._date("il 4 giugno, 1200 euro")) == 1, "un anno del novecento non si perde per strada", D._date("il 4 giugno 1995"))
ver(visti >= 190, "e quelli sbagliati di un mese si vedono", visti)
fine()
