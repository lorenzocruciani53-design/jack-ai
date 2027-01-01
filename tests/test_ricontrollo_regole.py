"""I casi trovati dai due ricontrolli dell'1/1/2027: risposte giuste che Jack correggeva, e domande sul prezzo che gli facevano riscrivere il listino.

- le scadenze: 62 frasi vere e giuste (disdetta, rinnovi, giorni lavorativi, fine mese), nessuna va toccata;
- i sottotitoli: 71 modi di dire di quanto sono sfasati, e da che parte vanno spostati;
- «per Bruno niente» e «Bassi: escluso» sono file fatti e negati; «lo sconto non l'ho fatto» no;
- «quanto viene col 10 per cento di sconto?» non cambia niente; «aumentami tutto del 5 per cento» si'."""
import json
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from app import conti_fatti, fatto_e_negato as F, scadenze_contate, scritto_da_me, solo_il_conto, somme, sottotitoli, testo_in_chat, vuole_fare  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    if not ok:
        print("FAIL", nome, "->", str(extra)[:600], flush=True)


# ---- scadenze giuste
for frase in (
        "Il contratto è partito il 1/3/2024 e dura 4 anni, con disdetta da mandare 6 mesi prima: scade il 29/2/2028.",
        "Il contratto è partito il 1/3/2024, dura 4 anni e si rinnova per altri 4: scade il 29/2/2028.",
        "La polizza è del 15 marzo 2026, dura un anno: scade il 15 marzo 2027.",
        "Il contratto è partito il 1/9/2024 e dura 18 mesi, con 3 mesi di preavviso: scade il 28/2/2026.",
        "Hai comprato la lavatrice il 12 maggio 2025: la garanzia di 2 anni vale fino al 12 maggio 2027.",
        "Hai comprato la lavatrice il 12 maggio 2025 e dopo 3 mesi l'hanno riparata; la garanzia di due anni dura fino al 12 maggio 2027.",
        "Il libretto è stato rilasciato il 3 giugno 2019 e vale 10 anni, fino al 3 giugno 2029.",
        "La patente l'hai rinnovata il 10/02/2022 e dura 10 anni, quindi scade il 20/07/2032, il giorno del tuo compleanno.",
        "La carta d'identità è stata rilasciata il 14 aprile 2021 e dura 10 anni: scade il 20 agosto 2031, al compleanno.",
        "Iscrizione il 2 gennaio 2026, prova di 14 giorni, poi un mese gratis: fino al 16 febbraio 2026.",
        "Il 5 gennaio 2026 hai firmato per 12 mesi; il contratto parte dal mese dopo e scade il 31 gennaio 2027.",
        "Assunto il 1 ottobre 2026 con 3 mesi di prova, contratto fino al 30 settembre 2027.",
        "Assunto il 1 ottobre 2026, prova di 30 giorni, contratto a termine fino al 31 marzo 2027.",
        "Ines è nata il 12 marzo 1984, ha 42 anni e l'attestato scade il 10 novembre 2026.",
        "Il pagamento è del 3/2/2026, a 60 giorni fine mese: scade il 30/4/2026.",
        "La fattura è del 15 gennaio 2026, pagamento a 30 giorni: scade il 14 febbraio 2026.",
        "La fattura è del 15 gennaio 2026, pagamento a 30 giorni fine mese: scade il 28 febbraio 2026.",
        "L'abbonamento è partito il 7/9/2025, dura un anno e ci sono stati 2 mesi di sospensione: fino al 7/11/2026.",
        "Il mutuo è partito il 1 gennaio 2020, mancano 13 anni e finisce il 31 dicembre 2039.",
        "Il mutuo è partito il 1 gennaio 2020, dura 20 anni e ne mancano 13: finisce il 31 dicembre 2039.",
        "Il bollo è stato pagato il 31 gennaio 2026 per un anno: scade il 31 gennaio 2027.",
        "La revisione è stata fatta il 20 marzo 2025, vale due anni e scade il 31 marzo 2027, alla fine del mese.",
        "Il vaccino del 10 ottobre 2025 copre 12 mesi: richiamo entro il 10 ottobre 2026.",
        "Il corso è del 30 ottobre 2026 (4 ore), vale 5 anni: fino al 30 ottobre 2031.",
        "Da una parte c'è il contratto di Anna, partito il 1/1/2025 per 2 anni, che scade il 31/12/2026, e dall'altra quello di Bruno, che scade il 30/6/2027.",
        "Anna: dal 1/1/2025, 2 anni, scade il 31/12/2026; Bruno: dal 1/7/2024, 3 anni, scade il 30/6/2027.",
        "| Anna | 01/01/2025 | 2 anni | scade il 31/12/2026 |",
        "Lo yogurt è stato aperto il 20 dicembre 2026 e va mangiato in 3 giorni, anche se scade il 15 gennaio 2027.",
        "Il farmaco aperto il 2 gennaio 2027 dura 28 giorni, ma la confezione scade il 31 marzo 2028.",
        "Il passaporto fatto il 5 maggio 2018 dura 10 anni, ma per gli Stati Uniti serve che valga altri 6 mesi: scade il 5 maggio 2028.",
        "Consegnato l'11 gennaio 2024: in 2 anni l'hanno riparato una volta, e la garanzia vale fino al 10 gennaio 2029.",
        "Il contratto è partito il 1 giugno 2023, ha già fatto 3 anni e si è rinnovato: adesso scade il 31 maggio 2029.",
        "L'affitto è partito il 1 giugno 2023 con formula 3 anni più 2: fino al 31 maggio 2028.",
        "L'affitto è partito il 1 giugno 2022, 4 anni + 4: scade il 31 maggio 2030.",
        "L'affitto è partito il 1 giugno 2022, 4+4 anni: scade il 31 maggio 2030.",
        "L'affitto è partito il 1 giugno 2022, quattro anni rinnovati di altri quattro: scade il 31 maggio 2030.",
        "Il tagliando è del 4 aprile 2026, da rifare ogni 12 mesi o 15.000 km; l'assicurazione scade il 9 settembre 2026.",
        "Il tagliando è del 4 aprile 2026, da rifare ogni 12 mesi, e l'assicurazione scade il 9 settembre 2026.",
        "La tessera l'hai fatta il 3 maggio 2021 e costa 15 euro per 12 mesi, quest'anno vale fino al 2 maggio 2027.",
        "Firmato il 20 dicembre 2026, parte il 1 gennaio 2027 e dura 3 anni: fino al 31 dicembre 2029.",
        "Firmato il 20 dicembre 2026, parte da gennaio e dura 3 anni: fino al 31 dicembre 2029.",
        "Il ritiro era il 5 gennaio 2026; hai 14 giorni di tempo per il reso, cioè fino al 19 gennaio 2026.",
        "Il ritiro era il 5 gennaio 2026; hai 14 giorni per il reso, più 14 giorni per rispedirlo: fino al 2 febbraio 2026.",
        "Ordine del 5 gennaio 2026, arrivato dopo 4 giorni: hai 14 giorni per il reso, fino al 23 gennaio 2026.",
        "Ferie dal 3 agosto 2026 per due settimane: fino al 14 agosto 2026.",
        "Ferie dal 3 agosto 2026, 10 giorni lavorativi: fino al 14 agosto 2026.",
        "Ferie dal 3 agosto 2026, due settimane, fino al 16 agosto 2026 compreso.",
        "Malattia dal 7 gennaio 2026, 5 giorni: fino all'11 gennaio 2026.",
        "Malattia dal 7 gennaio 2026, 10 giorni: fino al 16 gennaio 2026.",
        "Il cantiere è partito il 2 marzo 2026, 90 giorni lavorativi: finisce il 6 luglio 2026.",
        "Il cantiere è partito il 2 marzo 2026, 90 giorni di lavoro: finisce il 6 luglio 2026.",
        "Il piano parte il 15 gennaio 2026 con 12 rate, una ogni mese, quindi finisce il 15 dicembre 2026.",
        "Il prestito parte il 15 gennaio 2026 e dura 12 mesi, l'ultima rata scade il 15 dicembre 2026.",
        "Nuovo attestato del 12 novembre 2026, vale tre anni: fino al 12 novembre 2029. Quello vecchio valeva fino al 10 novembre 2026.",
        "Ho cambiato la scadenza: prima c'era 10 novembre 2026, adesso con i 3 anni del nuovo attestato è valido fino al 12 novembre 2029.",
        "L'attestato scadeva il 10 novembre 2026; con quello nuovo, che dura 3 anni, arrivi fino al 12 novembre 2029.",
        "L'attestato scadeva il 10 novembre 2026, l'hai rifatto due giorni dopo e vale 3 anni: fino al 12 novembre 2029.",
        "L'attestato era valido fino al 10 novembre 2026, adesso con altri 3 anni vale fino al 12 novembre 2029.",
        "L'attestato era valido fino al 10 novembre 2026, e rifatto per altri 3 anni vale fino al 20 dicembre 2029.",
        "Il contratto di Anna scade il 31 marzo 2027 e quello di Bruno, che è di altri 2 anni, scade il 30 giugno 2028.",
        "La garanzia del forno arriva fino al 10 gennaio 2026, quella del frigo, comprato sei mesi dopo, fino al 10 luglio 2026.",
        "Hai lavorato dal 3 marzo 2024 per 8 mesi alla Ferramenta Ponte e poi alla mensa fino al 31 gennaio 2026.",
):
    ver(not scadenze_contate.storte(frase), f"scadenza giusta: {frase}", scadenze_contate.storte(frase))
for frase in (
        "Comprato il 12 maggio 2025, garanzia 2 anni: scade il 12 maggio 2026.",
        "Consegnato l'11 gennaio 2024, due anni di garanzia: valida sino al 10 gennaio 2027.",
        "Il contratto parte il 1° settembre 2026, dura 18 mesi e scade il 28 febbraio 2027.",
        "Comprato il 3 aprile 2025, garanzia di ventiquattro mesi, valida fino al 3 aprile 2026."):
    ver(scadenze_contate.storte(frase), f"scadenza sbagliata: {frase}")

# ---- di quanto spostare i sottotitoli
for frase, quanto in (
        ("ho tagliato i primi 42 secondi del video, me li sistemi?", -42),
        ("ho tagliato 42 secondi all'inizio del video", -42),
        ("ho tagliato via la sigla, che durava 42 secondi", -42),
        ("ho tagliato la sigla iniziale di 42 secondi", -42),
        ("ho tolto i titoli di testa, 1 minuto e 5 secondi", -65),
        ("ho tagliato il primo minuto", -60),
        ("ho tagliato il primo minuto e mezzo", -90),
        ("ho tagliato i primi due minuti e mezzo", -150),
        ("i sottotitoli sono avanti di 3 secondi", 3),
        ("i sottotitoli sono indietro di 3 secondi", -3),
        ("i sottotitoli vanno avanti di 3 secondi rispetto all'audio", 3),
        ("compaiono 2 secondi prima che uno parli", 2),
        ("compaiono 2 secondi dopo che uno ha parlato", -2),
        ("le scritte escono 2 secondi dopo la voce", -2),
        ("le scritte arrivano in ritardo di 1,5 secondi", -1.5),
        ("arrivano tardi di due secondi", -2),
        ("arrivano con 2 secondi di ritardo", -2),
        ("arrivano con due secondi di anticipo", 2),
        ("sono sfasati di 3 secondi", None),
        ("spostali tutti indietro di 3 secondi", -3),
        ("spostameli indietro di 3 secondi", -3),
        ("spostali tutti avanti di 3 secondi", 3),
        ("spostali 3 secondi avanti", 3),
        ("spostali 3 secondi più avanti", 3),
        ("spostali 3 secondi indietro", -3),
        ("spostali 3 secondi prima", -3),
        ("mettili 3 secondi prima", -3),
        ("mettili 3 secondi dopo", 3),
        ("falli partire 3 secondi prima", -3),
        ("falli partire 3 secondi dopo", 3),
        ("falli comparire 2 secondi prima", -2),
        ("devono uscire 2 secondi prima", -2),
        ("devono arrivare due secondi dopo", 2),
        ("vorrei che uscissero mezzo secondo prima", -0.5),
        ("anticipa tutto di 3 secondi", -3),
        ("ritarda tutto di 3 secondi", 3),
        ("arrivano 3 secondi in ritardo, quindi anticipali di 3 secondi", -3),
        ("sono in ritardo di 3 secondi, mettili 3 secondi prima", -3),
        ("ho aggiunto 10 secondi di sigla all'inizio, adesso arrivano in anticipo di 10 secondi", 10),
        ("ho messo una sigla di 10 secondi prima del video", 10),
        ("il secondo sottotitolo arriva 3 secondi prima del primo", None),
        ("dal minuto 5 in poi sono in ritardo di 3 secondi", None),
        ("dopo i primi 10 minuti arrivano in ritardo di 3 secondi", None),
        ("solo l'ultimo sottotitolo arriva 2 secondi in ritardo", None),
        ("il sottotitolo numero 4 arriva 2 secondi in ritardo, gli altri vanno bene", None),
        ("a metà film iniziano ad arrivare 2 secondi in ritardo", None),
        ("ho tagliato 30 secondi a metà del video, al minuto 5", None),
        ("ho tagliato dal minuto 3 al minuto 4", None),
        ("ogni sottotitolo resta un secondo in più", None),
        ("il primo sottotitolo esce dopo 12 secondi, è giusto?", None),
        ("nel video la sigla finisce dopo 30 secondi, traduci i sottotitoli in inglese", None),
        ("cominciano dopo 30 secondi: me li traduci in inglese?", None),
        ("correggi gli errori, il video comincia dopo 5 secondi", None),
        ("ogni riga deve restare almeno due secondi prima di sparire", None),
        ("dividi le righe lunghe: una riga non deve durare più di 4 secondi, prima erano 7", None),
        ("non tagliare i primi 42 secondi", None),
        ("se ho tagliato i primi 42 secondi devo rifare i sottotitoli?", -42),
        ("i primi 42 secondi li ho tagliati", -42),
        ("i primi 42 secondi del video non ci sono più", -42),
        ("dal video ho tolto l'inizio, 42 secondi", -42),
        ("il video adesso parte 42 secondi dopo", -42),
        ("adesso sono in ritardo di quarantadue secondi", -42),
        ("sono in ritardo di 1 minuto e 12", -72),
        ("sono in ritardo di 1 minuto e un secondo", -61),
        ("sono in ritardo di 3s", -3),
        ("sono in ritardo di 3 sec", -3),
        ("i sottotitoli sono in ritardo di 2 secondi, ieri erano in ritardo di 5 secondi", None),
        ("ho tagliato i primi 42 secondi; il video di prima durava 5 minuti e prima ancora 7 minuti", -42),
        ("Ho tagliato i primi 42 secondi. Il titolo «Nonno» prima diceva 5 minuti dopo", -42),
        ("ho tagliato i primi 42 secondi, e la battuta «arrivo fra 5 minuti dopo cena» scrivila «arrivo fra 10 minuti»", -42),
        ("ho tagliato i primi 42 secondi e la frase «torno due minuti prima» correggila in «torno dieci minuti prima»", -42),
):
    ver(sottotitoli.di_quanto(frase) == quanto, f"sottotitoli: {frase}", sottotitoli.di_quanto(frase))


# ---- fatto e negato
def crea(nome, dove="Documenti", che="Documento Word"):
    return ("crea_file", json.dumps({"titolo": nome}), f"{che} creato: il pulsante per scaricarlo compare sotto la tua risposta. È già salvato anche sul computer: «{nome}» in {dove}, controllato. Digli dov'e'; non rifarlo e non spostarlo.")


def sposta(dove, *f):
    return ("pc_file_cambia", json.dumps({"azione": "sposta", "file": [f"Documenti/{x}" for x in f], "in": dove}),
            f"PC1: Spostati in {dove}: {len(f)}, controllato che ci siano. " + ", ".join(f"«{x}»" for x in f[:12]) + (f" e altri {len(f) - 12}" if len(f) > 12 else "") + ".")


def lavoro(chiesto, *fatti):
    return {"fatti_pc": list(fatti), "richiesta_intera": chiesto, "chiesto": chiesto}


for nome, file, risposta in [("un preventivo, sconto non fatto",["Preventivo Rossi.docx"],"Ho preparato il preventivo Rossi. Nel preventivo Rossi non ho fatto lo sconto, perché non me l'hai detto."),
("prezzi non toccati",["Preventivo Rossi.docx"],"Preventivo Rossi: pronto nei Documenti, non ho fatto modifiche ai prezzi."),
("iva lasciata fuori",["Preventivo Rossi.docx"],"Il preventivo Rossi è nei Documenti; ho lasciato fuori l'IVA."),
("turno non si fa",["Turni gennaio.xlsx"],"Turni di gennaio pronti: il 6 il turno non viene fatto perché è festa."),
("il pdf no",["Volantino festa.docx"],"Il volantino della festa è in Word; il PDF non l'ho fatto."),
("la copia no",["Lettera condominio.docx"],"La lettera per il condominio è nei Documenti, una copia non l'ho fatta."),
("l'email no",["Lettera condominio.docx"],"Ho scritto la lettera per il condominio, ma non l'ho spedita."),
("uno in più",["Attestato Anna.docx","Attestato Bruno.docx"],"Ho fatto gli attestati di Anna e Bruno; quello di Carla non l'ho fatto perché manca il cognome."),
("due persone una riga",["Attestato Anna.docx","Attestato Bruno.docx"],"Anna: fatto, a differenza di Carla che non l'ho fatto."),
("totale saltato",["Ordine Moro.xlsx","Ordine Bassi.xlsx"],"- Moro: fatto, ho saltato perché doppia una riga di mele\n- Bassi: fatto"),
("lasciato perche",["Ordine Moro.xlsx","Ordine Bassi.xlsx"],"- Moro: fatto; il prezzo del miele l'ho lasciato perché non c'era nel listino\n- Bassi: fatto"),
("escluso perche",["Ordine Moro.xlsx","Ordine Bassi.xlsx"],"- Moro: fatto, 4 righe (il miele escluso perché finito)\n- Bassi: fatto"),
("tabella",["Ordine Moro.xlsx","Ordine Bassi.xlsx"],"| Moro | 4 righe | non fatto lo sconto |\n| Bassi | 3 righe | sconto fatto |"),
("storia",["Lettera Comune.docx"],"La lettera al Comune spiega che il lavoro non è fatto e chiede quando finisce."),
("non va fatto",["Modulo ferie.docx"],"Il modulo ferie è pronto: non va fatto a mano, basta stamparlo."),
("inglese",["Invoice Smith.docx"],"Invoice Smith is ready; I skipped the discount."),
("il vecchio",["Contratto Verdi.docx"],"Il contratto Verdi è pronto. Il contratto Verdi dell'anno scorso l'ho lasciato fuori."),
]:
    ver(not F.negati(lavoro("fammeli", *[crea(x) for x in file]), risposta), f"non nega il file: {nome}", risposta)
for _n, file, risposta in [("a", ["Attestato Anna.docx", "Attestato Bruno.docx"], "Ho fatto quello di Anna. Per Bruno niente, manca il cognome."),
    ("b", ["Attestato Anna.docx", "Attestato Bruno.docx"], "Ho fatto quello di Anna, quello di Bruno no."),
    ("c", ["Ordine Moro.xlsx", "Ordine Bassi.xlsx"], "- Moro: ordine fatto\n- Bassi: sotto il minimo, quindi nessun file"),
    ("d", ["Ordine Moro.xlsx", "Ordine Bassi.xlsx"], "Bassi è sotto il minimo: non ho creato il file."),
    ("e", ["Ordine Moro.xlsx", "Ordine Bassi.xlsx"], "Bassi è sotto il minimo e l'ho saltato."),
    ("g", ["Ordine Moro.xlsx", "Ordine Bassi.xlsx"], "Bassi non raggiunge i 40 euro, quindi il file non l'ho preparato."),
    ("h", ["Ordine Moro.xlsx", "Ordine Bassi.xlsx"], "Per Bassi non ho preparato niente."),
    ("i", ["Ordine Moro.xlsx", "Ordine Bassi.xlsx"], "Bassi: escluso, sotto il minimo.")]:
    ver(F.negati(lavoro("fammeli", *[crea(x) for x in file]), risposta), f"il file c'e' e dice di no: {risposta}")
C, SP, st = crea, sposta, lavoro
for nome, chiesto, fatti in [("due lettere, una sola da spostare","Fammi la lettera per la scuola e mettila nella cartella Scuola, e una lettera per il condominio che mi lasci nei Documenti",[C("Lettera per la scuola.docx"),C("Lettera per il condominio.docx"),SP("Documenti/Scuola","Lettera per la scuola.docx")]),
("spese e turni","Fammi un foglio coi turni di gennaio e mettilo nella cartella Lavoro, e uno con le spese di gennaio",[C("Turni gennaio.xlsx"),C("Spese gennaio.xlsx"),SP("Desktop/Lavoro","Turni gennaio.xlsx")]),
("la bolla e il preventivo Rossi","Il preventivo per Rossi mettilo nella cartella Rossi; fammi anche un elenco delle cose che devo chiedere a Rossi",[C("Preventivo Rossi.docx"),C("Domande per Rossi.docx"),SP("Desktop/Rossi","Preventivo Rossi.docx")]),
("quindici spostati","Un attestato per ognuno, nella cartella Attestati",[*[C(f"Attestato {n}.docx") for n in "Anna Bruno Carla Dino Elio Fabio Gina Hugo Ines Lia Mara Nino Olga Pino Rita".split()],SP("Desktop/Attestati",*[f"Attestato {n}.docx" for n in "Anna Bruno Carla Dino Elio Fabio Gina Hugo Ines Lia Mara Nino Olga Pino Rita".split()])]),
("uno già di là","Un attestato per Anna e uno per Bruno nella cartella Attestati sul desktop",[C("Attestato Anna.docx","Desktop/Attestati"),C("Attestato Bruno.docx"),SP("Desktop/Attestati","Attestato Bruno.docx")]),
("rinominati","Un attestato per Anna e uno per Bruno nella cartella Attestati sul desktop",[C("Attestato Anna.docx"),C("Attestato Bruno.docx"),("pc_file_cambia",json.dumps({"azione":"rinomina","file":["Documenti/Attestato Anna.docx"],"nomi":["Anna attestato.docx"]}),"PC1: Rinominati in Documenti: 1, controllato. «Attestato Anna.docx» → «Anna attestato.docx». Per tornare com'era: azione «annulla»."),SP("Desktop/Attestati","Anna attestato.docx","Attestato Bruno.docx")]),
("tutta la cartella","Un attestato per Anna e uno per Bruno nella cartella Attestati sul desktop",[C("Attestato Anna.docx","Documenti/Jack"),C("Attestato Bruno.docx","Documenti/Jack"),("pc_file_cambia",json.dumps({"azione":"sposta","file":["Documenti/Jack/Attestato Anna.docx"],"in":"Desktop/Attestati"}),"PC1: Spostati in Desktop/Attestati: 1, controllato che ci siano. «Attestato Anna.docx»."),("pc_file_cambia",json.dumps({"azione":"copia","file":["Documenti/Jack/Attestato Bruno.docx"],"in":"Desktop/Attestati"}),"PC1: Copiati in Desktop/Attestati: 1, controllato che ci siano. «Attestato Bruno.docx».")]),
("sposta con note","Un attestato per Anna e uno per Bruno nella cartella Attestati sul desktop",[C("Attestato Anna.docx"),C("Attestato Bruno.docx"),("pc_file_cambia",json.dumps({"azione":"sposta","cartella":"Documenti","cerca":"Attestato","in":"Desktop/Attestati"}),"PC1: Spostati in Desktop/Attestati: 2, controllato che ci siano (cartella creata adesso). «Attestato Anna.docx», «Attestato Bruno.docx».")]),
("nati da","fai la fattura a Rossi, mettila in Fatture, e la ricevuta di Rossi lasciala sul desktop",[C("Fattura Rossi.pdf"),C("Ricevuta Rossi.pdf","Desktop"),SP("Documenti/Fatture","Fattura Rossi.pdf")]),
("annullata la spostata","Un attestato per Anna e uno per Bruno nella cartella Attestati sul desktop",[C("Attestato Anna.docx"),C("Attestato Bruno.docx"),SP("Desktop/Attestati","Attestato Anna.docx","Attestato Bruno.docx")]),
]:
    ver(not F.lasciati(st(chiesto, *fatti))[0], f"non e' rimasto indietro: {nome}", F.lasciati(st(chiesto, *fatti)))

# ---- il conto, o l'ordine
for frase, e_conto in (
        ("quanto viene ogni articolo con lo sconto del 10%?", True), ("calcolami il prezzo scontato del 10%", True), ("il file non lo toccare, calcolami i prezzi aumentati", True),
        ("aumentami del 5% ma fammi solo vedere", True), ("fammi vedere come verrebbero i prezzi scontati del 10%, arrotondati", True), ("aumenta tutto del 10%", False),
        ("aumenta i prezzi del 5% e dimmi quanto costa la suola", False), ("aggiungi una colonna col prezzo scontato del 10%", False), ("calcola i totali e scrivili nel foglio", False),
        ("raise all prices by 5%", False), ("sconto del 10% su tutto in listino.xlsx", False), ("nel listino i prezzi vanno aumentati del 3%", False)):
    ver(solo_il_conto.e_un_conto(frase) == e_conto, f"conto o ordine: {frase}")
for frase, qui in (
        ("scrivimi un messaggio per chi non ha pagato, guarda soci.xlsx nei documenti", True), ("scrivimi un messaggio per i soci col prezzo di ogni articolo di listino.xlsx", True),
        ("scrivi un messaggio in soci.xlsx accanto a Ugo", False), ("scrivimi una mail per Ugo e segna in soci.xlsx che l'ho avvisato", False), ("aggiungi Ivo a soci.xlsx", False)):
    ver(solo_il_conto.un_messaggio(frase) == qui, f"il messaggio lo vuole qui: {frase}")
for frase, chiede in (("la benzina era 45, dimmi anche quanto viene il totale", True), ("quanto ho speso?", True), ("metti il totale in fondo", False), ("aggiungi Ivo", False)):
    ver(somme.chiede_quanto(frase) == chiede, f"vuole sentirselo dire: {frase}")

# ---- dove sta il file, e dove va il risultato
for frase in ("nei documenti c'è spese casa.xlsx: fammi il totale", "dal verbale nei documenti fammi la lista delle cose da fare", "traduci in inglese il verbale nei documenti", "raddoppiami le dosi della ricetta torta che ho nei documenti",
              "traducimi la lettera che ho sul desktop", "sul desktop ho tre scontrini, fammi il totale", "fammi un riassunto del contratto che sta nei documenti", "nei documenti ci sono le bollette: calcolami la media",
              "dalla lettera sul desktop tirami fuori le date", "dimezza le dosi della torta"):
    ver(not vuole_fare.cambiare(frase), f"basta la risposta: {frase}", vuole_fare.cambiare(frase))
for frase in ("raddoppia le quote in soci.xlsx", "traduci il file verbale.docx e salvalo", "dal verbale nei documenti fammi la lista e salvala sul desktop", "dal verbale nei documenti fammi la lista in un file word", "nei documenti c'è spese.xlsx: aggiungi il totale",
              "scrivi il verbale nei documenti", "sul desktop ho le foto: mettile in una cartella Foto", "nei documenti c'è la ricetta, raddoppia le dosi nel file", "traduci la lettera che ho sul desktop e salvala nei documenti",
              "crea una cartella Bollette nei documenti", "prepara una lettera sul desktop", "dai documenti sposta le bollette sul desktop", "fammi una copia del contratto sul desktop"):
    ver(vuole_fare.cambiare(frase), f"va fatto sul computer: {frase}")

# ---- la frase dell'utente riscritta
for chiesto, risposta, si in (
        ("metti al passato: parto domani e scrivo a ugo", "Sono partito ieri e ho scritto a Ugo.", True), ("togli le ripetizioni: vado a casa, a casa mangio", "Vado a casa e mangio.", True),
        ("traduci in inglese: ho spedito il pacco", "I have sent the parcel.", True), ("traduci in italiano: I sent the letter to Ugo", "Ho mandato la lettera a Ugo.", True),
        ("traduci in inglese: ci vediamo domani", "Fatto! Gliel'ho mandato, gli è arrivato subito.", False), ("metti al passato: parto domani", "Fatto, ho prenotato il treno per domani.", False),
        ("sposta le foto", "Ho spostato le foto.", False)):
    ver(testo_in_chat.tutta_riscritta(chiesto, risposta) == si, f"e' la sua frase rifatta: {risposta}")

# ---- parole chieste a Jack dentro a un curriculum
CV = {"curriculum.docx": "Ines Verdolini\nCommessa, Ferramenta Ponte, Cori\nCassa e ordini dei clienti."}
for chiesto, testo in (("traducimi il curriculum in inglese, la riga della ferramenta", "Shop assistant at Ponte hardware store, cash desk and customer orders"),
                       ("nel curriculum riscrivi meglio la parte sulla ferramenta", "Gestione della cassa, accoglienza della clientela e preparazione degli ordini in negozio."),
                       ("nel curriculum aggiungi la frase per la privacy", "Autorizzo il trattamento dei miei dati personali ai sensi del Regolamento UE 2016/679."),
                       ("nella lettera di presentazione aggiungi una frase finale gentile", "Resto a disposizione per un colloquio e porgo cordiali saluti.")):
    fatto = [("pc_file_cambia", json.dumps({"azione": "cambia_testo", "file": "curriculum.docx", "testo": testo}, ensure_ascii=False), "PC1: Cambiato")]
    ver(scritto_da_me.righe({**lavoro(chiesto, *fatto), "documenti_letti": CV}) == [], f"le parole le ha chieste a Jack: {chiesto}")

# ---- la seconda lettura serve solo se c'e' un numero da ricontrollare
LETTO = [{"role": "tool", "content": "«spese.xlsx»\nPane | 12.5\n\nCONTI GIA' FATTI da Jack su tutto il file, esatti:\n- [Spese] «Euro» in tutto = 76,4\n"}]
ver(conti_fatti.coperta({"messages": LETTO}, "Corretta: la benzina è 45 €. Il totale viene 76,40 €.", "la benzina era 45 euro"), "conto del programma e numero detto da lui: non si rilegge")
ver(not conti_fatti.coperta({"messages": LETTO}, "Il totale viene 79,40 €.", "quanto viene?"), "un numero che non c'e': si rilegge")
ver(not conti_fatti.coperta({"messages": []}, "Il totale viene 76,40 €.", "quanto viene?"), "nessun conto del programma: si rilegge")

print(f"\n{sum(esiti)}/{len(esiti)} prove passate")
sys.exit(0 if all(esiti) else 1)
