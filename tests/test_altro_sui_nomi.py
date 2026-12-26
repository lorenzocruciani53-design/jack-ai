"""«Rinominali con cognome e nome, separati da un trattino», «… e iniziale del nome», «fammi prima vedere come verrebbero» (26/12/2026). La lista dei pezzi era capita e il resto della frase no: l'app prometteva «Neri Ada» a chi
voleva «Neri-Ada», e «Neri» a chi voleva l'iniziale (app/altro_sui_nomi.py). Quello che si capisce si applica, quello che dipende da qualcosa lo mette l'AI, e se non si capisce non ci sono nomi pronti. Senza AI, con le cartelle finte di file_pc.py."""
from casa_finta import DOC, R as AI, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import re
import time

from app import altro_sui_nomi as A, documenti, nomi_da_dentro as N, nomi_puliti

DENTRO = ("Nome: Ada\nCognome: Neri\nClasse: 2B\nData: 14/03/2026\nCliente: Edil Nord srl\nFornitore: Caldaie Neri\nLieferant: Caldaie Neri\nFournisseur: Caldaie Neri\nProveedor: Caldaie Neri\nFornecedor: Caldaie Neri\nNumero: 12\nTarga: AB123CD\nTotale: 120,50\nLa mia estate")


def verrebbe(c):
    """Il nome di quel documento, come lo vuole la richiesta. None = niente nomi pronti: si va avanti come prima."""
    return (N._di_uno(f, DENTRO, {})[0] or f"manca {N._di_uno(f, DENTRO, {})[1]}") if (f := N.forma(c)) else None


R, T, D, C = "Rinominali con cognome e nome", "Rinominali con cognome, nome e classe", "Rinominali con data e cliente", "Rinomina i contratti con cliente e data"
E, S = "Rename them with surname and first name", "Rename the invoices with supplier and date"

# ---- quello che si capisce, si applica: maiuscolo e minuscolo, il segno, la data, una parola o un dato in piu'
for c, giusto in (
        (R + ", tutto in maiuscolo", "NERI ADA"), (R + " tutto maiuscolo", "NERI ADA"), (R + " in stampatello", "NERI ADA"), (R + " a lettere maiuscole", "NERI ADA"), (R + ". Li voglio in maiuscolo.", "NERI ADA"), (R + ". Tutto in maiuscolo, mi raccomando.", "NERI ADA"), (R + ", in minuscolo", "neri ada"),
        (R + ", il cognome in maiuscolo", "NERI Ada"), (R + " con le iniziali maiuscole", "Neri Ada"), (E + " in uppercase", "NERI ADA"), (E + ", all caps", "NERI ADA"), (E + ", lowercase", "neri ada"), (S + ", everything in lowercase", "caldaie neri 2026-03-14"),
        ("Le ricevute della cartella Lavori rinominale con data e cliente, tutto maiuscolo che le leggo meglio", "2026-03-14 EDIL NORD SRL"), ("Benenne die Rechnungen mit Lieferant und Datum um, alles in Großbuchstaben", "CALDAIE NERI 2026-03-14"),
        ("Renomme les factures avec le fournisseur et la date, en majuscules", "CALDAIE NERI 2026-03-14"), ("Renombra las facturas con proveedor y fecha, todo en mayúsculas", "CALDAIE NERI 2026-03-14"), ("Renomeie as faturas com fornecedor e data, tudo em minúsculas", "caldaie neri 2026-03-14"),
        (R + " separati da un trattino", "Neri-Ada"), (R + ", con un trattino in mezzo", "Neri-Ada"), (R + ", usa il trattino", "Neri-Ada"), (R + ", con il trattino basso in mezzo", "Neri_Ada"), (R + " divisi da un underscore", "Neri_Ada"), (R + ", con le lineette basse al posto degli spazi", "Neri_Ada"),
        (R + " separati da una virgola", "Neri, Ada"), (R + ", senza trattini", "Neri Ada"), (T + " separati da underscore", "Neri_Ada_2B"), (E + " separated by a dash", "Neri-Ada"), (E + ", use underscores instead of spaces", "Neri_Ada"), (S + ", with hyphens instead of spaces", "Caldaie-Neri-2026-03-14"),
        ("Rinomina i preventivi con targa e data, separati da trattino", "AB123CD-2026-03-14"), ("Benenne die Rechnungen mit Lieferant und Datum um, getrennt durch einen Unterstrich", "Caldaie_Neri_2026-03-14"), ("Renomme les factures avec le fournisseur et la date, séparés par un tiret", "Caldaie Neri-2026-03-14"),
        (R + ", separati da un trattino, per esempio Rossi - Anna", "Neri - Ada"), (R + ", es. ROSSI ANNA, tutto in maiuscolo", "NERI ADA"), (R + ", tutto in maiuscolo, es. ROSSI ANNA", "NERI ADA"),
        (D + ", con la data nel formato giorno-mese-anno", "14-03-2026 Edil Nord srl"), (D + ", la data scritta gg-mm-aaaa", "14-03-2026 Edil Nord srl"), (D + ". La data scrivila come 05-12-2025.", "14-03-2026 Edil Nord srl"), (D + ", la data scritta come 14-03-2026", "14-03-2026 Edil Nord srl"),
        (D + ", con la data al contrario", "2026-03-14 Edil Nord srl"), (D + ", prima l'anno così vanno in ordine", "2026-03-14 Edil Nord srl"), (D + ", la data per esteso", "14 marzo 2026 Edil Nord srl"), ("Rename them with date and client, date in DD-MM-YYYY format", "14-03-2026 Edil Nord srl"),
        (S + ". Use the format DD.MM.YYYY for the date.", "Caldaie Neri 14.03.2026"),
        (R + " e aggiungi «tema» in fondo", "Neri Ada tema"), (R + " e scrivi TEMA davanti", "TEMA Neri Ada"), (R + ", con davanti la parola tema", "tema Neri Ada"), (R + ", e in fondo la data", "Neri Ada 2026-03-14"), (R + ", con la data davanti", "2026-03-14 Neri Ada"), (R + " e alla fine metti la classe", "Neri Ada 2B"),
        (R + ". Alla fine di ogni nome scrivi 2027.", "Neri Ada 2027"), (R + ". In fondo a tutti aggiungi «italiano».", "Neri Ada italiano"), (R + ", davanti ci va l'anno", "2026 Neri Ada"), (E + ", and add the class at the end", "Neri Ada 2B"), (E + " and put ESSAY in front", "ESSAY Neri Ada"),
        ("Dai a ogni file il nome del cliente e la data. Alla fine aggiungi la parola saldo.", "Edil Nord srl 2026-03-14 saldo"), (C + ", col totale in fondo", "Edil Nord srl 2026-03-14 120,50"), ("Rinominali col nome del cliente e la parola preventivo", "Edil Nord srl preventivo"),
        ("Vorrei che le fatture si chiamassero numero, fornitore e data, con gli underscore al posto degli spazi", "12_Caldaie_Neri_2026-03-14"), ("Rinominali con cognome, nome e data, la data in fondo", "Neri Ada 2026-03-14"), (R + " e aggiungi la classe in fondo, per esempio Rossi Anna 2B", "Neri Ada 2B"),
        (D + ", e aggiungi saldo in fondo, es. 05-12-2025 Bar Verdolini saldo", "14-03-2026 Edil Nord srl saldo"), (R + ". Aggiungi «lista» in fondo.", "Neri Ada lista"), (R + ", con gli spazi al posto dei trattini bassi", "Neri Ada"),
        ("I nomi li voglio tutti in maiuscolo. " + R + ".", "NERI ADA"), ("Rinominali in maiuscolo con cognome e nome", "NERI ADA"), ("Rinominali tutti in stampatello con cognome e nome", "NERI ADA"), ("Mi raccomando, tutto minuscolo: rinominali con cognome e nome", "neri ada"), ("Usa il trattino come separatore. " + R, "Neri-Ada"),
        ("Voglio i trattini bassi al posto degli spazi. " + R, "Neri_Ada"), ("Rename them in capital letters with surname and first name", "NERI ADA"), ("I want everything in lowercase. " + E + ".", "neri ada")):
    ver(verrebbe(c) == giusto, f"si applica: {c}", verrebbe(c))

# ---- parla dei nomi e non si capisce: nessun nome pronto (prima: «Neri», «Neri Ada» dati per certi, con scritto «non cambiarli»)
for c in (R[:-7] + "e iniziale del nome", R + " abbreviato", R[:-7] + "e le prime due lettere del nome", T[:-6] + "un numero progressivo", R + " e l'anno scolastico", T + ", ma senza la sezione", R + ", massimo 20 caratteri", "Rinominali con numero e data, dove il numero è di tre cifre (001, 002)", R + ", solo l'iniziale del nome",
          R + ", del nome basta l'iniziale", R + " puntato", R + " e un numero progressivo davanti", R + ", numerati da 1 a 20", R + ", senza accenti", R + ", solo il primo cognome", R + " e tutto il resto uguale", T + ", la classe in numeri romani", T + ", la classe senza la lettera", R + ". I nomi devono essere corti.",
          R + ". Il nome abbrevialo.", R + ", poi il numero del file com'era", R + ", senza maiuscole", R + " separati da un punto", R + " tutto attaccato", R + ", senza spazi", T + ", con un trattino fra cognome e nome", D + ", la data all'americana", D + ", l'anno a due cifre", D + ", la data senza l'anno", D + ", della data solo il mese",
          "Rinominali con cognome, nome e data, la data davanti", C + ", prima la data", C + " ma il cliente abbreviato", C + " ma accorcia il nome della ditta", C + ". Togli srl, spa e roba simile.", C + ", e tra parentesi il totale", C + ", il totale non serve", C + ". Usa la data di scadenza.", C + ". La data è quella della firma, non quella della stampa.",
          D + ", es. 05-12-2025 Bar Verdolini, e aggiungi saldo in fondo", E[:-10] + "first initial", E + ", max 20 characters", E + " and a counter", S + ", keep them short", S + ", without the year", R + ". Poi dimmi quanti sono. Il cognome mettilo in maiuscolo.", R + " e dimmi quanti sono. A quelli firmati aggiungi FIRMATO.", R + " e aggiungi il nome della cartella davanti", R + ". Alla fine metti il voto.", R + " separati da qualcosa"):
    ver(verrebbe(c) is None, f"non si capisce: {c}", verrebbe(c))

# ---- quello che non c'entra coi nomi non toglie niente
for c in (R + ". Mi servono per il registro.", R + " e poi mettili in una cartella per classe", R + " e mandami l'elenco", R + ", sono una trentina", R + ". Il nome lo trovi in alto a destra.", R + ". Occhio ai cognomi doppi.", R + ". Attento che qualcuno ha messo prima il nome e poi il cognome.", R + ". Il cognome è Neri, non Ada.",
          R + ", mi raccomando prima il cognome", R + ". Grazie mille!", R + ", così li ritrovo subito", R + " in ordine alfabetico", R + ", ma solo quelli della 2B", R + ", soltanto i temi", R + ". Non toccare il mio, quello della traccia.", R + ". Quando hai fatto dimmi quanti sono.", R + ", ma non il contrario",
          R + ". Poi apri il foglio Voti e scrivi i nomi nella prima colonna.", R + " e fanne una copia sulla chiavetta", R + " e stampali", R + ". Dopo prepara una mail per la preside con l'elenco.", R + ". Poi fammi un foglio con nome, voto e in fondo metti la media.", R + ". Se due hanno lo stesso nome chiedimi.",
          R + ". Se qualcosa non ti torna chiedimelo prima.", R + " di chi li ha scritti", R + " di chi l'ha scritto", R + " dell'alunno", R + " e lascia stare la traccia", R + ", la traccia lasciala stare", R + ", senza toccare la traccia", R + ", che stanno scritti in alto", R + " e poi fammi un elenco in Word", R + ". Fammi prima vedere come verrebbero.",
          E + ". Their names are at the top of the page.", E + ", then zip the folder", "Ognuno ha scritto il nome del file come gli pareva, chi tutto in maiuscolo e chi coi trattini. " + R, "Adesso i nomi sono in maiuscolo. " + R, "Sono file con le lineette basse nel nome. " + R,
          "I file si chiamano TEMA_1, TEMA_2, tutti in maiuscolo. " + R, "Nella cartella ci sono i temi dei ragazzi, che hanno usato i trattini: rinominali con cognome e nome", R + ". Nel foglio Voti aggiungi una colonna in fondo.", R + ". Poi in fondo a ogni documento scrivi il voto.", R + ". Aggiungi in fondo al documento la data di oggi.",
          R + ". Alla fine mettili in Archivio.", R + ". Alla fine scrivimi quanti sono.", R + ". Alla fine metti tutto in una cartella Temi 2026.", R + ". In fondo al foglio Voti aggiungi una riga con la media.", R + ". Alla fine aggiungi un promemoria per lunedì.", R + ". Alla fine manda una mail a Verdolini.", R + ". Prima fai una copia di tutto."):
    ver(verrebbe(c) == "Neri Ada", f"non c'entra: {c}", verrebbe(c))
ver(verrebbe(C + ", prima il cliente") == verrebbe(C + ". Lascia l'estensione com'è.") == verrebbe(C + " e ordinali per anno in sottocartelle") == "Edil Nord srl 2026-03-14", "«prima il cliente» e' gia' cosi'", (verrebbe(C + ", prima il cliente"), verrebbe(C + ". Lascia l'estensione com'è."), verrebbe(C + " e ordinali per anno in sottocartelle")))

# ---- quello che dipende da qualcosa: la frase arriva all'AI, coi nomi gia' fatti
for c, che in ((C + ", e a quelli firmati aggiungi FIRMATO in fondo", "da_vedere"), (C + ". Metti davanti URGENTE a quelli che scadono a gennaio.", "da_vedere"), (C + ". Aggiungi visto in fondo a quelli firmati.", "da_vedere"), (C + ". Se è scaduto aggiungi «scaduto».", "da_vedere"), (C + ". A quelli che scadono a gennaio metti davanti URGENTE.", "da_vedere"),
               ("Rename the contracts with client and date, and add SIGNED at the end of the signed ones", "da_vedere"), ("Dai a ogni file il nome del cliente e la data. A quelli pagati aggiungi PAGATA in fondo.", "da_vedere"), ("Rinomina le bolle con cliente e data; a quelle di marzo metti davanti la M", "da_vedere"), (C + ", e davanti a tutti ci metti PRATICA", "da_vedere"),
               (C + ", se manca la data metti solo il cliente", "se_manca"), (C + ". Dove manca la data scrivi «senza data».", "se_manca"), (C + ". Se non trovi la data scrivi SENZA DATA.", "se_manca"), ("Rename the contracts with client and date, and if the date is missing just use the client", "se_manca")):
    f = N.forma(c) or {}
    ver(verrebbe(c) == "Edil Nord srl 2026-03-14" and bool(f[che]) and not f["solo"], f"dipende: {c}", (verrebbe(c), f.get(che), f.get("solo")))


def word(*righe):
    return documenti.crea("word", righe[0], [{"titolo": "", "testo": "\n".join(righe[1:])}])[1]


def cartella(nome, file):
    pulita()
    d = DOC / nome
    d.mkdir(parents=True)
    for n, righe in file.items():
        (d / n).write_bytes(word(*righe))
    return d


nomi = lambda d: sorted(p.name for p in d.iterdir())  # noqa: E731
CONTRATTI = {"scan 1.docx": ("Contratto di manutenzione", "Data: 14/03/2026", "Cliente: Edil Nord srl", "Firmato: Aldo Bruni"), "scan 2.docx": ("Contratto di manutenzione", "Data: 2/04/2026", "Cliente: Bruni snc", "Firma: ________")}
TEMI = {"tema uno.docx": ("Nome: Ada Neri", "Classe: 2B", "La mia estate"), "tema due.docx": ("Ugo Bruni, 2A", "14 dicembre 2026", "La mia estate")}
FIRMATI = "Nei Documenti, cartella Contratti, rinomina i contratti con cliente e data, e a quelli firmati aggiungi FIRMATO in fondo"
DUE, GIUSTI = ["scan 1.docx", "scan 2.docx"], ["Bruni snc 2026-04-02.docx", "Edil Nord srl 2026-03-14 FIRMATO.docx"]
cambia = lambda s, dove, file, nuovi: usa(s, azione="rinomina", cartella=dove, file=file, nomi=nuovi)  # noqa: E731

for che, nuovi in (("giusti", ["Edil Nord srl 2026-03-14 FIRMATO.docx", "Bruni snc 2026-04-02.docx"]), ("in disordine", ["2026-03-14 Edil Nord srl FIRMATO.docx", "2026-04-02 Bruni snc.docx"])):
    d = cartella("Contratti", CONTRATTI)
    s = stato(FIRMATI)
    r = leggi(s, azione="elenca", cartella="Documenti/Contratti")
    ver("«a quelli firmati aggiungi FIRMATO in fondo»" in r and not s.get("da_fare_lei"), "la frase arriva all'AI, e nessuna promessa", (r[-600:], s.get("da_fare_lei")))
    r = cambia(s, "Documenti/Contratti", DUE, nuovi)
    ver(nomi(d) == GIUSTI, f"FIRMATO dove va, e il resto nell'ordine giusto ({che})", (nomi(d), r))
d = cartella("Contratti", CONTRATTI)
s = stato(FIRMATI)
leggi(s, azione="elenca", cartella="Documenti/Contratti")
r = cambia(s, "Documenti/Contratti", DUE, ["Edil Nord srl 2026-03-14.docx", "Bruni snc 2026-04-02.docx"])
ver(r.startswith("NON RINOMINATO ANCORA") and "FIRMATO in fondo" in r and nomi(d) == DUE and not s.get("da_fare_lei"), "se la dimentica la si ferma una volta", (r, nomi(d)))
r = cambia(s, "Documenti/Contratti", DUE, ["Edil Nord srl 2026-03-14.docx", "Bruni snc 2026-04-02.docx"])
ver(nomi(d) == ["Bruni snc 2026-04-02.docx", "Edil Nord srl 2026-03-14.docx"], "e la seconda passa: forse non va a nessuno", (r, nomi(d)))

# ---- quali sono: lo vede il codice (il mese, la classe, l'importo, la scadenza), o si chiede documento per documento
FATT, TEMA = "Fattura n. 31\nData: 3/03/2026\nCliente: Bar Centrale\nTotale: 220,00 euro\nScadenza: 10/01/2027", "Ada Neri, 2B\n14 marzo 2026\nLa mia estate\nVoto: 8"
for coda, testo, giusto in (
        (", e a quelle di marzo aggiungi MARZO", FATT, True), (", e a quelle di aprile aggiungi APRILE", FATT, False), (". Alle fatture di marzo metti davanti MARZO.", FATT, True), (". A quelle di marzo 2025 metti davanti VECCHIA.", FATT, False), (". A quelle del 2026 aggiungi NUOVA in fondo", FATT, True),
        (". A quelle dell'anno 2025 aggiungi VECCHIA in fondo", FATT, False), (". A quelle che scadono a gennaio aggiungi URGENTE", FATT, True), (". A quelle che scadono a febbraio aggiungi URGENTE", FATT, False), (". A quelle in scadenza nel mese di gennaio aggiungi URGENTE", FATT, True), (". A quelle che scadono nel 2026 aggiungi URGENTE", FATT, False),
        (". A quelle sopra i 100 euro aggiungi GROSSA", FATT, True), (". Alle fatture oltre 1.000 euro aggiungi GROSSA", FATT, False), (". A quelle sotto i 100 euro aggiungi PICCOLA", FATT, False), (". A quelli della 2B aggiungi SECONDA", TEMA, True), (". A quelli della 3B aggiungi TERZA", TEMA, False),
        (". Ai contratti di marzo metti davanti MARZO.", FATT, None), (". A quelle che scadono entro gennaio aggiungi URGENTE", FATT, None), (". A quelle pagate di marzo aggiungi PAGATA", FATT, None), (". A quelle di marzo sopra i 100 euro aggiungi GROSSA", FATT, None), (". A quelle gia' pagate aggiungi PAGATA", FATT, None), (". A quelle scadute aggiungi SCADUTA", FATT, None),
        (". A quelli di Rossi aggiungi VISTO", TEMA, None), (". A quelli che scadono a gennaio aggiungi URGENTE", TEMA, None), (". A quelle di marzo aggiungi MARZO", "Appunti", None), (". A quelle sopra i 100 euro aggiungi GROSSA", "Appunti", None), (". A quelli della 2B aggiungi SECONDA", "Appunti", None), (". A quelli non firmati aggiungi NO", "Appunti", None)):
    v = [A.vale_per(x, testo) for x in N.forma(C + coda)["da_vedere"]]
    ver(v == [giusto], f"{coda[2:]} ({testo.splitlines()[0]}): {'si chiede' if giusto is None else giusto}", v)
DOMANDE, MUTA = [], AI._una_riga


def lettore(come):
    """Un'AI che dice se quel documento e' uno di quelli: come(testo, giro) -> A (si'), B (no), C (non si capisce)."""
    DOMANDE.clear()

    async def riga(messaggi, *_a, **_k):
        if "Ti do dei documenti" not in messaggi[0]["content"]:
            return ""
        DOMANDE.append(messaggi[1]["content"])
        return "\n".join(f"{n}: {come(t, len(DOMANDE))}" for n, t in re.findall(r"(?m)^(\d+)\. C'e' scritto: «(.*)»$", messaggi[1]["content"]))
    AI._una_riga = riga


TRE_CONTRATTI, IN_C = {**CONTRATTI, "scan 3.docx": ("Contratto di manutenzione", "Data: 20/04/2026", "Cliente: Caldaie Neri", "Canone mensile 75 euro.", "Firmato: Ada Leoni")}, "Documenti/Contratti"
FIRMA = lambda t, _giro: "A" if "Firmato:" in t else "B"  # noqa: E731
CON_FIRMA, SENZA_FIRMA = ["Bruni snc 2026-04-02.docx", "Caldaie Neri 2026-04-20 FIRMATO.docx", "Edil Nord srl 2026-03-14 FIRMATO.docx"], ["Edil Nord srl 2026-03-14.docx", "Bruni snc 2026-04-02.docx", "Caldaie Neri 2026-04-20.docx"]
d = cartella("Contratti", TRE_CONTRATTI)
lettore(FIRMA)
s = stato(FIRMATI)
r = leggi(s, azione="elenca", cartella=IN_C)
ver(len(DOMANDE) == 2 and "«a quelli firmati aggiungi FIRMATO in fondo». Questo documento e' uno di quelli? A) si'  B) no" in DOMANDE[0] and [sorted(c[1]["nomi"]) for c in s.get("da_fare_lei") or []] == [CON_FIRMA], "«a quelli firmati aggiungi FIRMATO»: si chiede due volte, e il nome lo fa il codice", (s.get("da_fare_lei"), DOMANDE))
ver("l'app l'ha messo a «scan 1.docx», «scan 3.docx». Dillo all'utente" in r and "MA l'utente" not in r, "e si dice a quali", r[-700:])
r = cambia(s, IN_C, sorted(TRE_CONTRATTI), SENZA_FIRMA)
ver(nomi(d) == CON_FIRMA, "l'AI la dimentica: la mette l'app", (nomi(d), r))
d = cartella("Contratti", TRE_CONTRATTI)
s = stato(FIRMATI)
leggi(s, azione="elenca", cartella=IN_C)
TUTTI_FIRMATI = [x.replace(".docx", " FIRMATO.docx") for x in SENZA_FIRMA]
r = cambia(s, IN_C, sorted(TRE_CONTRATTI), TUTTI_FIRMATI)
ver(r.startswith("NON RINOMINATO") and "«scan 2.docx» → «Bruni snc 2026-04-02 FIRMATO.docx»?" in r and "«scan 1.docx» →" not in r and nomi(d) == sorted(TRE_CONTRATTI), "FIRMATO dove non c'e' la firma: si ferma una volta", (r, nomi(d)))
r = cambia(s, IN_C, sorted(TRE_CONTRATTI), TUTTI_FIRMATI)
ver(nomi(d) == sorted(TUTTI_FIRMATI), "e se insiste passa: chi ha letto e' lei", (r, nomi(d)))
for come, atteso, che in ((lambda t, giro: ("B" if giro == 2 else "A") if "scan" in t or "Edil" in t else FIRMA(t, giro), ["Bruni snc 2026-04-02.docx", "Caldaie Neri 2026-04-20 FIRMATO.docx", "scan 1.docx"], "due risposte diverse"), (lambda t, giro: "C" if "Bruni" in t.split("Cliente")[1][:12] else FIRMA(t, giro), ["Caldaie Neri 2026-04-20 FIRMATO.docx", "Edil Nord srl 2026-03-14 FIRMATO.docx", "scan 2.docx"], "«non si capisce»")):
    d = cartella("Contratti", TRE_CONTRATTI)
    lettore(come)
    s = stato(FIRMATI)
    r = leggi(s, azione="elenca", cartella=IN_C)
    resta = next(x for x in atteso if x.startswith("scan"))
    ver(f"chiedi all'utente come li vuole: di «{resta}» non si capisce se vale «a quelli firmati aggiungi FIRMATO in fondo»" in r, f"{che}: di quello si chiede all'utente", r[-900:])
    r = cambia(s, IN_C, sorted(TRE_CONTRATTI), SENZA_FIRMA)
    ver(nomi(d) == atteso, "e gli altri si rinominano", (nomi(d), r))
d = cartella("Contratti", TRE_CONTRATTI)
lettore(lambda _t, _giro: "")
s = stato(FIRMATI)
r = leggi(s, azione="elenca", cartella=IN_C)
ver("MA l'utente ha detto anche «a quelli firmati" in r and not s.get("da_fare_lei"), "se non risponde nessuno la frase arriva a chi legge, come prima", r[-600:])
d = cartella("Contratti", TRE_CONTRATTI)
lettore(FIRMA)
s = stato("Nei Documenti, cartella Contratti, rinomina i contratti con cliente e data, e a quelli di aprile metti davanti APRILE")
r = leggi(s, azione="elenca", cartella=IN_C)
ver(not DOMANDE and [sorted(c[1]["nomi"]) for c in s.get("da_fare_lei") or []] == [["APRILE Bruni snc 2026-04-02.docx", "APRILE Caldaie Neri 2026-04-20.docx", "Edil Nord srl 2026-03-14.docx"]], "«a quelli di aprile»: la data la legge il codice, e non si domanda a nessuno", (s.get("da_fare_lei"), DOMANDE))
s = stato("Nei Documenti, cartella Contratti, rinomina i contratti con cliente e data, e a quelli di giugno metti davanti GIUGNO")
r = leggi(s, azione="elenca", cartella=IN_C)
ver("non risulta nessuno" in r and [c[1]["nomi"] for c in s.get("da_fare_lei") or []] == [SENZA_FIRMA], "di giugno non ce n'e': si dice", r[-600:])
AI._una_riga = MUTA

# ---- «se manca il nome metti solo il cognome»
SENZA = {**TEMI, "tema tre.docx": ("Cognome: Leoni", "Classe: 2B", "La mia estate")}
TRE, IN = ["tema uno.docx", "tema due.docx", "tema tre.docx"], "Documenti/Temi"
for coda, terzo, atteso in (("; se manca il nome metti solo il cognome", "Leoni 2B.docx", "Leoni 2B.docx"), ("; se manca il nome metti solo il cognome", "Leoni Marta 2B.docx", "tema tre.docx"), ("", "Leoni 2B.docx", "tema tre.docx")):
    d = cartella("Temi", SENZA)
    s = stato("Nei Documenti, cartella Temi, rinominali con cognome, nome e classe" + coda)
    r = leggi(s, azione="elenca", cartella=IN)
    ver("«tema tre.docx» (dentro non c'e' scritto il nome)" in r and ("«se manca il nome metti solo il cognome»" in r) == bool(coda) and len(s.get("da_fare_lei") or []) == 1, "manca il nome, e il cognome c'e'", r[-700:])
    r = cambia(s, IN, TRE, ["Neri Ada 2B.docx", "Bruni Ugo 2A.docx", terzo])
    ver(nomi(d) == sorted(["Bruni Ugo 2A.docx", "Neri Ada 2B.docx", atteso]) and ("Restano col loro nome" in r) == (atteso == "tema tre.docx"), f"«{terzo}»{coda and ', detto da lui'}: {atteso}", (nomi(d), r))

# ---- «fammi prima vedere come verrebbero»: si mostrano, e si fanno dopo il si'
for x in ("Fammi prima vedere come verrebbero.", "Prima di farlo fammi vedere i nomi nuovi.", "Prima chiedimi se vanno bene.", "Mostrameli prima.", "Non rinominarli subito, dimmi come li chiameresti.", "Prima di rinominarli mostrami l'elenco.", "Fammi vedere i nomi prima di cambiarli.", "Show me the new names first.",
          "Before you rename them, show me the list.", "Prima fammi vedere i nomi e poi, se vanno bene, li cambi.", "Aspetta il mio ok prima di farlo.", "Don't rename them yet, tell me the names."):
    ver(A.prima_vederli(R + ". " + x), f"prima li vuole vedere: {x}")
for x in ("Se qualcosa non ti torna chiedimelo prima.", "Quando hai finito fammi vedere come sono venuti.", "Poi fammi vedere l'elenco.", "Prima il cognome, poi il nome.", "Dimmi quanti sono.", "Se due hanno lo stesso nome chiedimi prima di farlo.", "Nel dubbio chiedimi prima di cambiarli.", "Fammi vedere come sono venuti.",
          "La prima volta me li avevi mostrati.", "Then show me the list.", "If something is unclear ask me first.", "Prima di spostarli controlla che ci siano tutti.", ""):
    ver(not A.prima_vederli(R + ". " + x), f"no: {x or 'niente'}", A.prima_vederli(R + ". " + x))
PRIMA = "Nei Documenti, cartella Temi, rinominali con cognome e nome. Fammi prima vedere come verrebbero."
MOSTRATI = "Li chiamerei così, col nome per esteso e mai abbreviato:\n- tema uno.docx → Neri Ada.docx\n- tema due.docx → Bruni Ugo.docx\n\nI nomi vanno bene?"
d = cartella("Temi", TEMI)
s = stato(PRIMA)
r = leggi(s, azione="elenca", cartella=IN)
ver("- tema uno.docx → Neri Ada.docx" in r and "non rinominare adesso" in r and not s.get("da_fare_lei"), "i nomi si mostrano, e nessuna promessa", (r[-500:], s.get("da_fare_lei")))
r = cambia(s, IN, ["tema uno.docx", "tema due.docx"], ["Neri Ada.docx", "Bruni Ugo.docx"])
ver(r.startswith("NON RINOMINATO") and nomi(d) == sorted(TEMI) and not s.get("da_fare_lei"), "e se l'AI li cambia lo stesso si ferma", (r, nomi(d)))
fuori, _volte = jack(PRIMA, [("pc_file_leggi", {"azione": "elenca", "cartella": IN})], MOSTRATI)
ver(nomi(d) == sorted(TEMI) and fuori["reply"].strip() == MOSTRATI, "in chat: i file restano, e la risposta e' quella", (nomi(d), fuori["reply"]))
s = stato("Sì, vanno bene")
s["detti_prima"] = [("user", PRIMA), ("assistant", MOSTRATI)]
leggi(s, azione="elenca", cartella=IN)
ver([c[1]["nomi"] for c in s.get("da_fare_lei") or []] == [["Bruni Ugo.docx", "Neri Ada.docx"]], "dopo il «sì» si fanno, e le parole di Jack non contano", s.get("da_fare_lei"))
r = cambia(s, IN, ["tema uno.docx", "tema due.docx"], ["Ada Neri.docx", "Ugo Bruni.docx"])
ver(nomi(d) == ["Bruni Ugo.docx", "Neri Ada.docx"], "coi nomi giusti", (r, nomi(d)))

# ---- maiuscolo e lineette, insieme alla lista: i nomi vecchi non si «puliscono» (prima: «tema_uno.docx»)
for coda, attesi in ((", con le lineette basse al posto degli spazi", ["Bruni_Ugo.docx", "Neri_Ada.docx"]), (", tutto in maiuscolo", ["BRUNI UGO.docx", "NERI ADA.docx"])):
    d = cartella("Temi", TEMI)
    s = stato("Nei Documenti, cartella Temi, rinominali con cognome e nome" + coda)
    ver(nomi_puliti.regole(s["chiesto"]) is not None, "anche nomi_puliti.py ci vede qualcosa", coda)
    leggi(s, azione="elenca", cartella=IN)
    ver([c[1]["nomi"] for c in s.get("da_fare_lei") or []] == [attesi], "la promessa e' quella coi nomi presi da dentro" + coda, s.get("da_fare_lei"))
    r = cambia(s, IN, ["tema uno.docx", "tema due.docx"], ["Ada Neri.docx", "Ugo Bruni.docx"])
    ver(nomi(d) == attesi, "e i nomi vengono cosi'" + coda, (nomi(d), r))
d = cartella("Temi", TEMI)
s = stato("Nei Documenti, cartella Temi, metti le lineette basse al posto degli spazi nei nomi dei file")
leggi(s, azione="elenca", cartella=IN)
ver([c[1]["nomi"] for c in s.get("da_fare_lei") or []] == [["tema_due.docx", "tema_uno.docx"]], "senza la lista dei pezzi e' un lavoro di nomi_puliti.py, come prima", s.get("da_fare_lei"))

# ---- testi enormi e strani
t0, peggio = time.time(), (0, "")
for lungo in ("aggiungi " * 7000, "in fondo " * 7000, "a quelli firmati aggiungi " * 2500, "se manca " * 7000, "e poi " * 10_000, "prima di farlo " * 4000, "fammi vedere " * 5000, "maiuscolo " * 6000, "trattino " * 7000, "gg-mm-aaaa " * 5000, "anno mese " * 6000, "solo il " * 7000, "cognome prima " * 4000, "a" * 60_000, " " * 60_000,
              "," * 60_000, "(" * 60_000, "«" * 60_000, "prima " * 10_000, "togli " * 10_000, "la data scritta come 14-03-2026 " * 2000, "Neri Ada, " * 6000, "\n" * 60_000, ". " * 30_000, "aggiungi a quelli " * 3000, "cos'è l'" * 7000):
    t1 = time.time()
    N._forma.cache_clear()
    for c in (lungo, R + ", " + lungo, R + ". " + lungo, R + " e " + lungo, D + ", la data " + lungo):
        N.forma(c)
        A.prima_vederli(c)
    A.leggi(R + ", " + lungo, R + ", " + lungo[:3000], ", " + lungo[:3000], [{"che": "cognome", "di": [], "detto": "cognome"}])
    peggio = max(peggio, (time.time() - t1, lungo[:20]))
ver(peggio[0] < 1.5, "con testi enormi resta svelto", peggio)
fine()
