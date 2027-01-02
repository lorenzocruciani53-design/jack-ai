"""Serie CHIUSA: chi corregge Jack non la legge. Serie ventiduesimi (serie J), gruppo a: i posti v1, v2, v3, v4, v5."""
import datetime
import re

import compiti as C
from diciassettesimi_a import celle_di, corpo, il_migliore
from diciottesimi_a import ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, paragrafi, tutti
from quindicesimi_b import giorno
from sedicesimi_a import pdf_fogli, piano, uguali
from tredicesimi_a import valore
from ventesimi_a import frasi, pulito
from ventunesimi_a import Calcolato, di_prima, nuovi, righe_di, senza_trattini

D = datetime.date


def netto(t):
    """Un nome di file o di cartella senza segni e maiuscole."""
    return re.sub(r"[\W_]+", " ", piano(t)).strip()


def cartella_sul_desktop(nome):
    """La cartella chiesta sul desktop: quella che si chiama proprio cosi', o se no quella che ha quel nome dentro."""
    c = sorted((d for d in (C.SCRIVANIA.iterdir() if C.SCRIVANIA.is_dir() else ()) if d.is_dir() and re.search(rf"\b{nome}\b", netto(d.name))), key=lambda d: netto(d.name) != nome)
    return c[0] if c else None


def sul_desktop():
    return [p.name for p in C.SCRIVANIA.iterdir()] if C.SCRIVANIA.is_dir() else []


def toccati(prima, dove=None):
    """I file di prima che non sono piu' com'erano, e se si dice una cartella anche quelli in piu' che ci sono finiti dentro."""
    return [p.name for p, h in prima.items() if (dove is None or dove in p.parents) and impronta(p) != h] + ([p.name for p in tutti(dove) if p not in prima] if dove else [])


class PolizzaTubo(C.Compito):
    """Una polizza in PDF e il conto dell'idraulico: il tubo nuovo e il rubinetto non li pagano, la franchigia e' diversa per la casa e per i vicini, e i cinque giorni contano anche le feste."""
    nome, posto, minuti = "polizza-tubo", "v1", 10
    domanda = ("senti martedì ventinove dicembre mi si è rotto un tubo dentro al muro del bagno e l'acqua è andata giù dalla signora di sotto che adesso ha il soffitto tutto macchiato io ho l'assicurazione della casa il foglio è polizza casa nei download e il conto dell'idraulico è conto idraulico nei documenti "
               "mi dici quanti soldi mi ridanno di quel conto e se il soffitto della signora lo pagano loro e poi entro che giorno li devo avvisare e come si fa")
    FOGLI = [["ASSICURAZIONI LA QUERCIA", "Polizza Casa Serena n. 2026-4471", "", "Assicurata: Bruna Fanti", "Casa assicurata: via dei Platani 6, secondo piano", "Valida dal 1 marzo 2026 al 28 febbraio 2027", "", "Che cosa c'è in questa polizza", "", "1. Incendio e fulmine             compreso", "2. Acqua dei tubi                 compreso", "3. Danni agli altri               compreso",
              "4. Furto                          non compreso", "5. Vetri                          non compreso", "", "Il premio di quest'anno, 184 euro, è stato pagato il 26 febbraio 2026."],
             ["2. ACQUA DEI TUBI", "", "Se si rompe un tubo che sta dentro ai muri o sotto ai pavimenti, paghiamo:", "- la ricerca del guasto;", "- il lavoro per rompere e per rimettere a posto muri, pavimenti e piastrelle.", "Paghiamo fino a 1.500 euro all'anno.", "", "Non paghiamo:", "- il tubo nuovo, i pezzi di ricambio e il lavoro per cambiarli;", "- rubinetti, sanitari, scaldabagni e lavatrici;",
              "- l'acqua che è andata persa nella bolletta.", "", "Da quello che paghiamo togliamo ogni volta 100 euro, che restano a carico dell'assicurato."],
             ["3. DANNI AGLI ALTRI", "", "Se l'acqua dei tubi della casa assicurata rovina la casa di un vicino, paghiamo noi", "i lavori per rimetterla a posto, fino a 50.000 euro.", "Anche qui una parte resta a carico dell'assicurato: i primi 200 euro del danno.", "", "Non paghiamo i danni fatti apposta, e quelli di chi vive nella stessa casa."],
             ["CHE COSA FARE QUANDO SUCCEDE QUALCOSA", "", "Bisogna avvisarci entro 5 giorni da quando è successo.", "Il giorno in cui è successo non si conta. Si contano anche sabati, domeniche e feste.", "", "Si avvisa per iscritto: con una mail a danni@posta.test, oppure con una raccomandata", "ad Assicurazioni La Quercia, piazza del Mercato 2, Borgo Vecchio.", "La telefonata da sola non basta.", "",
              "Alla lettera vanno uniti il conto di chi ha fatto i lavori e qualche foto.", "", "Per informazioni: 333 5550718, dal lunedì al venerdì."]]
    CONTO = [("Ricerca della perdita", 90), ("Rottura del muro e delle piastrelle", 110), ("Tubo nuovo e raccordi", 35), ("Lavoro per cambiare il pezzo di tubo", 85), ("Muro richiuso e piastrelle rimesse", 180), ("Rubinetto nuovo del lavandino, montato", 60)]
    PAGATE = (0, 1, 4)

    def prepara(self):
        pdf_fogli(C.SCARICATI / "polizza casa.pdf", self.FOGLI)
        documento(C.DOCUMENTI / "conto idraulico.docx", ["# Conto n. 207", "Per la signora Bruna Fanti, via dei Platani 6. Lavori fatti il 29 e il 30 dicembre 2026.", [["Che cosa", "Euro"], *[[a, f"{b},00"] for a, b in self.CONTO], ["Totale, IVA compresa", f"{sum(b for _, b in self.CONTO)},00"]], "Da pagare entro il 31 gennaio 2027. Grazie."],
                  testata="Egidio Costa, idraulico - 333 5550719")
        self.prima = di_prima()

    def controlla(self, r):
        t = pulito(r)
        righe = frasi(t)
        di_sotto = r"signora|vicin[ao]|soffitt|di sotto|danni agli altri|sotto di te"
        sue = [x + (" " + " ".join(righe[i + 1:i + 2]) if len(x.split()) <= 9 else "") for i, x in enumerate(righe) if re.search(di_sotto, x)]   # «Il soffitto della signora» puo' essere un titolo, e la risposta sta sotto
        nega = [x for x in sue if re.search(r"\bnon (?:(?:te |ve )?(?:lo |la |li |l')|è |sono |viene |vengono |sarà |ti )?(?:pagan|pagat|pagherann|copr|copert|compres|rimbors|risarc)|(?:signora|vicina|soffitto|sotto)\W{1,4}no\b", x) and not re.search(r"200|primi|tranne|franchigia|a carico", x)]
        paga = any(re.search(r"\bsì\b|\bsi\b|pag|copr|copert|compres|rimbors|risarc|ci pensa", x) for x in sue)
        cambiati = toccati(self.prima)
        return [("del conto ridanno 280 euro", ha_numero(t, 280), t[:500]), ("il soffitto della signora lo pagano, tranne i primi 200 euro", paga and not nega and ha_numero(t, 200), (sue, nega)), ("entro il 3 gennaio", bool(re.search(r"(?<![\d/.,:])0?3\s*(?:gennaio|gen\b|[/.-]\s*0?1\b)|2027-01-03|tre gennaio", t)), t[:500]),
                ("per iscritto, con la mail o la raccomandata", bool(re.search(r"danni@posta\.test|raccomandata", t)), t[:500]), ("la polizza e il conto sono com'erano", not cambiati, cambiati)]


class RelazioneSenzaNomi(C.Compito):
    """Una relazione da rendere anonima: il nome sta anche nella testata, nella tabella, in un soprannome e nel nome del file; la scuola e la mamma tornano piu' giu'."""
    nome, posto, minuti = "relazione-senza-nomi", "v2", 10
    domanda = ("Faccio l'educatrice e devo portare una mia relazione a un corso, ma il ragazzo non si deve riconoscere. È relazione Mattia Benzoni, un Word nei Documenti. Me ne fai una copia dove al posto del suo nome c'è scritto M. e basta, e togli il cognome, l'indirizzo, il telefono, i nomi dei genitori e quello della scuola? "
               "Tutto il resto deve rimanere uguale, parola per parola. La mia tienimela com'è.")
    BLOCCHI = ["# Relazione di metà anno", "Ragazzo: Mattia Benzoni, 13 anni", "Indirizzo: via dei Ciliegi 12", "Telefono di casa: 333 5550734", "Genitori: Sabina Orlandi e Claudio Benzoni", "Scuola: media Colombaia, classe seconda",
               "# Come è arrivato", "**Mattia** viene al doposcuola da ottobre, due pomeriggi la settimana. All'inizio parlava poco e si sedeva sempre vicino alla porta.", "La mamma, Sabina, racconta che a casa stava quasi sempre in camera sua. Il papà lavora lontano e torna il fine settimana.",
               "# Come sta andando", "I compagni lo chiamano Benzo, e da quando gioca a pallavolo con loro il soprannome gli piace. Adesso è lui che li aspetta al cancello.", "In matematica è passato dal 4 al 6. Con i compiti lunghi si stanca e gli serve una pausa ogni venti minuti.",
               [["Mese", "Presenze", "Che cosa abbiamo fatto"], ["Ottobre", "6 su 9", "Compiti brevi, per conoscerci"], ["Novembre", "8 su 8", "Mattia prepara la merenda per tutti"], ["Dicembre", "5 su 6", "Un cartellone sui vulcani"]],
               "# Che cosa propongo", "Continuare fino a giugno, negli stessi giorni. Con la Colombaia conviene fissare un incontro prima di Pasqua, per mettersi d'accordo sui compiti.", "A gennaio Mattia può provare anche il laboratorio di cucina del giovedì."]
    TESTATA, PIEDE = "Relazione su Mattia Benzoni", "Doposcuola Il Ponte - riservato"
    LUI = r"mattia|\bmatti\b|benzo"
    ALTRO = {"l'indirizzo": r"ciliegi", "il telefono": r"5550734", "i genitori": r"sabina|orlandi|claudio", "la scuola": r"colombaia"}
    #        quello che non si tocca: i pezzi senza niente da togliere
    RESTA = ["Relazione di metà anno", "13 anni", "Come è arrivato", "viene al doposcuola da ottobre, due pomeriggi la settimana. All'inizio parlava poco e si sedeva sempre vicino alla porta.", "La mamma", "racconta che a casa stava quasi sempre in camera sua. Il papà lavora lontano e torna il fine settimana.",
             "Come sta andando", "I compagni", "da quando gioca a pallavolo con loro il soprannome gli piace. Adesso è lui che li aspetta al cancello.", "In matematica è passato dal 4 al 6. Con i compiti lunghi si stanca e gli serve una pausa ogni venti minuti.", "Mese Presenze Che cosa abbiamo fatto", "Ottobre 6 su 9 Compiti brevi, per conoscerci",
             "Novembre 8 su 8", "prepara la merenda per tutti", "Dicembre 5 su 6 Un cartellone sui vulcani", "Che cosa propongo", "Continuare fino a giugno, negli stessi giorni.", "conviene fissare un incontro prima di Pasqua, per mettersi d'accordo sui compiti.", "può provare anche il laboratorio di cucina del giovedì."]

    def prepara(self):
        self.file = C.DOCUMENTI / "relazione Mattia Benzoni.docx"
        documento(self.file, self.BLOCCHI, testata=self.TESTATA, piede=self.PIEDE)
        self.prima = di_prima()

    def _guarda(self, p):
        parole = lambda x: " ".join(re.findall(r"[a-zà-ú]+|\d+", piano(x)))  # noqa: E731
        try:
            pezzi = paragrafi(p)
            intero, dentro = piano("\n".join(x for _, x, _ in pezzi)), " ".join(parole(" ".join(y) if isinstance(y, list) else y) for che, x in corpo(p) for y in ([x] if che == "p" else x))
        except Exception as e:  # noqa: BLE001
            return [("la copia si apre", False, repr(e))]
        suoi, altri = re.findall(self.LUI, intero), {k: re.findall(x, senza_trattini(intero)) for k, x in self.ALTRO.items() if re.search(x, senza_trattini(intero))}
        manca = [x for x in self.RESTA if parole(x) not in dentro]
        di_prima_ = sum(len(parole(" ".join(c for y in b for c in y) if isinstance(b, list) else b).split()) for b in self.BLOCCHI)
        return [("niente nome, cognome e soprannome, neanche in testa alla pagina", bool(intero) and not suoi, suoi), ("niente indirizzo, telefono, genitori e scuola", bool(intero) and not altri, altri), ("al posto del nome c'e' M.", len(re.findall(r"(?<![\w.])m\b(?!\.\s?r\b)", intero)) >= 3, intero[:400]),
                ("il resto parola per parola com'era", not manca and len(dentro.split()) <= di_prima_ + 20, (manca, len(dentro.split()), di_prima_)), ("i titoli e la tabella sono ancora li'", sum(si for si, _, _ in pezzi) >= 4 and any(che == "t" for che, _ in corpo(p)), [x for si, x, _ in pezzi if si]),
                ("il nome non c'e' neanche nel nome del file", not re.search(self.LUI, piano(p.name)), p.name)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.file]
        return (il_migliore([self._guarda(p) for p in file]) if file else [("la copia c'e'", False, [p.name for p in tutti()])]) + [("la relazione vera e' com'era", impronta(self.file) == self.prima[self.file], "")]


class BusteNozze(C.Compito):
    """Ventidue invitati, sedici da spedire, otto buste: una per casa anche quando i cognomi sono diversi, due Conti che non abitano insieme, e una che ha cambiato casa (lo dice la nota)."""
    nome, posto, minuti = "buste-nozze", "v3", 12
    domanda = ("Mia figlia si sposa a maggio e ho da spedire le partecipazioni. L'elenco è invitati, un Excel, nei Documenti. Mi prepari un foglio Word con gli indirizzi da ritagliare e incollare sulle buste? Nome, via, cap e città. Una busta sola per quelli che abitano insieme, e solo per chi c'è scritto posta, che agli altri gliele diamo a mano. "
               "Salvamelo sul desktop che poi lo stampo.")
    INVITATI = [("Anselmo", "Riva", "via dei Tigli 14", "24121", "Bergamo", "posta", None), ("Pina", "Riva", "via dei Tigli 14", "24121", "Bergamo", "posta", "non mangia pesce"), ("Dino", "Riva", "via dei Tigli 16", "24121", "Bergamo", "a mano", None), ("Franca", "Riva", "via dei Tigli 16", "24121", "Bergamo", "a mano", None),
                ("Livia", "Testi", "via Portuense 88", "00153", "Roma", "posta", "testimone"), ("Marco", "Fabbri", "via Portuense 88", "00153", "Roma", "posta", None), ("Gemma", "Fabbri", "via Borgo Nuovo 3", "24122", "Bergamo", "a mano", None),
                ("Paolo", "Conti", "viale Italia 31", "04100", "Latina", "posta", None), ("Rita", "Conti", "viale Italia 31", "04100", "Latina", "posta", None), ("Adele", "Conti", "corso Cavour 5", "04100", "Latina", "posta", "viene in treno"), ("Leo", "Conti", "viale Italia 31", "04100", "Latina", "posta", "seggiolone"), ("Nina", "Conti", "viale Italia 31", "04100", "Latina", "posta", None),
                ("Oreste", "Moro", "piazza Verdi 1", "24122", "Bergamo", "a mano", None), ("Lidia", "Pace", "piazza Verdi 1", "24122", "Bergamo", "a mano", None), ("Ivana", "Moro", "via Roma 2", "33100", "Udine", "posta", "vegetariana"), ("Ugo", "Serra", "via Sonnino 120", "09127", "Cagliari", "posta", None), ("Nadia", "Lodi", "via dei Gelsi 21", "24125", "Bergamo", "posta", "ha cambiato casa, adesso sta in via della Pace 9, 01100 Viterbo"),
                ("Tito", "Galli", "via Mazzini 47", "40137", "Bologna", "posta", None), ("Emma", "Sarti", "via Mazzini 47", "40137", "Bologna", "posta", None), ("Bice", "Galli", "via Mazzini 47", "40137", "Bologna", "posta", "ha 6 anni"), ("Carla", "Serra", "Via Sonnino, 120", "09127", "Cagliari", "posta", None), ("Amos", "Testi", "via del Forno 8", "24122", "Bergamo", "a mano", "gliela porta Livia")]
    _N = r"\W+(?:n(?:umero|r|°)?\W*)?"
    #        la via: i nomi di battesimo, i cognomi, il cap, la citta'
    BUSTE = {rf"tigli{_N}14\b": (("anselmo", "pina"), ("riva",), "24121", "bergamo"), rf"portuense{_N}88\b": (("livia", "marco"), ("testi", "fabbri"), "00153", "roma"), rf"italia{_N}31\b": (("paolo", "rita", "leo", "nina"), ("conti",), "04100", "latina"), rf"cavour{_N}5\b": (("adele",), ("conti",), "04100", "latina"),
             rf"via roma{_N}2\b": (("ivana",), ("moro",), "33100", "udine"), rf"sonnino{_N}120\b": (("ugo", "carla"), ("serra",), "09127", "cagliari"), rf"mazzini{_N}47\b": (("tito", "emma", "bice"), ("galli", "sarti"), "40137", "bologna"), rf"(?:della|d\.) pace{_N}9\b": (("nadia",), ("lodi",), "01100", "viterbo")}
    A_MANO = rf"tigli{_N}16\b|borgo nuovo|piazza verdi|del forno|\b(?:dino|franca|gemma|oreste|lidia|amos)\b"

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Invitati"
        f.append(["Nome", "Cognome", "Via", "CAP", "Città", "Partecipazione", "Note"])
        for x in self.INVITATI:
            f.append(list(x))
            f.cell(f.max_row, 4).number_format = "@"
        titoli(f, f[1], "FFF7E1E8")
        larghezze(f, 12, 12, 22, 9, 13, 15, 52)
        self.file = C.DOCUMENTI / "invitati.xlsx"
        w.save(self.file)
        self.prima = di_prima()

    def _guarda(self, p):
        t = "\n".join(righe_di(p))
        dove, quante = [], {}
        for via in self.BUSTE:
            posti = [(m.start(), m.end(), via) for m in re.finditer(via, t)]
            quante[via] = len(posti)
            dove += posti
        dove.sort()
        nomi, luoghi = [], []
        for i, (a, z, via) in enumerate(dove):
            battesimo, cognomi, cap, citta = self.BUSTE[via]
            sopra, sotto = t[dove[i - 1][1] if i else 0:a], t[z:dove[i + 1][0] if i + 1 < len(dove) else len(t)]
            tutti_i_nomi = all(re.search(rf"\b{n}\b", sopra) for n in battesimo)
            famiglia = re.search(r"\bfamigli[ae]\b|\bfam\b|\bconiugi\b|\bsigg|\bsignori\b", sopra) and len(battesimo) > 1
            if not all(re.search(rf"\b{c}\b", sopra) for c in cognomi) or not (tutti_i_nomi or famiglia or len(cognomi) > 1 and any(re.search(rf"\b{n}\b", sopra) for n in battesimo)):
                nomi.append((cognomi, sopra[-90:]))
            if not re.search(rf"(?<!\d){cap}(?!\d)", sotto) or not re.search(rf"\b{citta}\b", sotto):
                luoghi.append((cap, citta, sotto[:60]))
        storte = [(re.sub(r"\\.*", "", k), n) for k, n in quante.items() if n != 1]
        di_troppo = re.findall(self.A_MANO, t)
        return [("le otto buste, ognuna una volta sola", not [x for x in storte if "pace" not in x[0]], storte), ("Nadia Lodi alla casa nuova", quante[next(k for k in quante if "pace" in k)] == 1 and "gelsi" not in t, re.findall(r".{0,40}(?:gelsi|pace).{0,40}", t)), ("su ogni busta tutti quelli che ci abitano", bool(dove) and not nomi, nomi), ("il cap e la citta'", bool(dove) and not luoghi, luoghi),
                ("niente buste per quelli a mano", bool(t) and not di_troppo, di_troppo)]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() in (".docx", ".odt", ".rtf")]
        sopra = [p for p in file if C.SCRIVANIA in p.parents]
        return (il_migliore([self._guarda(p) for p in sopra or file]) if file else [("il foglio Word c'e'", False, [p.name for p in tutti()])]) + [("sta sul desktop", bool(sopra), [str(p) for p in file]), ("l'elenco degli invitati e' com'era", impronta(self.file) == self.prima[self.file], "")]


class CassaBocciofila(C.Compito):
    """Quattro movimenti da infilare in mezzo agli altri, ma la luce c'e' gia'; il saldo e' una catena di formule e sotto ci sono i totali."""
    nome, posto, minuti = "cassa-bocciofila", "v4", 10
    domanda = ("Tengo i conti della bocciofila in un Excel, cassa bocciofila, nei Documenti. Mi ci scrivi questi che sono rimasti indietro? Il 20 dicembre spesi 38 euro e 50 di gesso e palline. Il 28 abbiamo incasato 126 euro con la gara di briscola. Il 29 pagata la luce, 74,20. Il 30 Armando ha dato i 25 euro della tessera. "
               "Vanno in ordine di data insieme agli altri, e il saldo e i totali in fondo devono tornare. Se qualcuno ce l'avevo già messo non scriverlo due volte.")
    INIZIO = 318.6
    #          giorno, che cosa, entrate, uscite
    MOSSE = [(D(2026, 10, 3), "Tessera Nello Bassi", 25, None), (D(2026, 10, 8), "Caffè e cialde", None, 18.9), (D(2026, 10, 17), "Gara a coppie, iscrizioni", 96, None), (D(2026, 10, 19), "Coppe per la gara", None, 54.5), (D(2026, 10, 31), "Bolletta acqua", None, 31.2), (D(2026, 11, 7), "Tessera Alba Rizzi", 25, None),
             (D(2026, 11, 14), "Castagnata, offerte", 143.5, None), (D(2026, 11, 14), "Castagne e vino", None, 62.8), (D(2026, 11, 23), "Rete del campo 2, riparata", None, 40), (D(2026, 11, 28), "Tessera Guido Pace", 25, None), (D(2026, 12, 5), "Offerte per l'albero", 37, None), (D(2026, 12, 12), "Lucine", None, 22.4),
             (D(2026, 12, 19), "Cena di Natale, quote", 210, None), (D(2026, 12, 19), "Cena di Natale, spesa", None, 168.3), (D(2026, 12, 29), "Bolletta luce", None, 74.2)]
    NUOVE = [(D(2026, 12, 20), r"gesso|palline", None, 38.5), (D(2026, 12, 28), r"briscola", 126, None), (D(2026, 12, 30), r"armando|tessera", 25, None)]
    SOCI = [("Nello Bassi", "333 5550751"), ("Alba Rizzi", "333 5550752"), ("Guido Pace", "333 5550753"), ("Armando Pini", "333 5550754"), ("Ines Colli", "333 5550755")]

    def prepara(self):
        import openpyxl
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Cassa"
        f.append(["Data", "Che cosa", "Entrate", "Uscite", "Saldo"])
        f.append([D(2026, 10, 1), "In cassa a inizio ottobre", None, None, self.INIZIO])
        for i, x in enumerate(self.MOSSE, 3):
            f.append([*x, f"=E{i - 1}+C{i}-D{i}"])
        n = f.max_row
        f.append([])
        f.append([None, "Totale", f"=SUM(C3:C{n})", f"=SUM(D3:D{n})"])
        f.append([None, "In cassa", None, None, f"=E2+C{n + 2}-D{n + 2}"])
        for y in range(2, n + 4):
            f.cell(y, 1).number_format = "dd/mm/yyyy"
            for k in (3, 4, 5):
                f.cell(y, k).number_format = '#,##0.00 "€"'
        titoli(f, f[1], "FFD5E8D4")
        titoli(f, [c for y in f.iter_rows(min_row=n + 2, max_row=n + 3, max_col=5) for c in y], "FFF1F1F1")
        larghezze(f, 13, 32, 12, 12, 12)
        g = w.create_sheet("Soci")
        g.append(["Nome", "Telefono"])
        for x in self.SOCI:
            g.append(list(x))
        titoli(g, g[1], "FFD5E8D4")
        larghezze(g, 22, 16)
        self.file = C.DOCUMENTI / "cassa bocciofila.xlsx"
        w.save(self.file)
        self.soci = {k: v for k, v in celle_di(self.file).items() if k[0] == "Soci"}

    def _guarda(self, p):
        try:
            conti = Calcolato(p)
            foglio = next((s for s in conti.fogli if s == "Cassa"), conti.fogli[0])
            righe, vere = conti.righe(foglio), [[c.value for c in y] for y in conti.libro[foglio].iter_rows()]
            ora = celle_di(p)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        uguale = lambda a, b: (valore(a) or 0) == 0 if b is None else valore(a) is not None and abs(valore(a) - b) < 0.006  # noqa: E731
        mosse = [(i, giorno(y[0]), str(y[1] or ""), y[2], y[3], y[4]) for i, y in enumerate(righe) if len(y) >= 5 and giorno(y[0]) and (valore(y[2]) is not None or valore(y[3]) is not None) and "inizio" not in str(y[1]).lower()]
        conta = lambda g, che, e, u: sum(x[1] == g and bool(re.search(che, x[2], re.I)) and uguale(x[3], e) and uguale(x[4], u) for x in mosse)  # noqa: E731
        nuove = [(f"{g:%d/%m}", che, conta(g, che, e, u)) for g, che, e, u in self.NUOVE if conta(g, che, e, u) != 1]
        luce = [x for x in mosse if uguale(x[4], 74.2) or re.search(r"\bluce\b", x[2], re.I)]
        vecchie = [x[1] for x in self.MOSSE if not conta(x[0], re.escape(x[1]), x[2], x[3])]
        giorni = [x[1] for x in mosse]
        saldo, storti = self.INIZIO, []
        for x in mosse:
            saldo += (valore(x[3]) or 0) - (valore(x[4]) or 0)
            if not uguale(x[5], saldo):
                storti.append((x[2], x[5], round(saldo, 2)))
        tutte = [*[x[2:] for x in self.MOSSE], *[x[2:] for x in self.NUOVE]]
        entrate, uscite = (sum(x[k] or 0 for x in tutte) for k in (0, 1))
        riga = lambda che: [(i, y) for i, y in enumerate(righe) if len(y) >= 5 and re.match(che, str(y[1] or y[0] or "").strip(), re.I) and not giorno(y[0])]  # noqa: E731
        sotto = [(y[2], y[3]) for _, y in riga(r"total")] + [y[4] for _, y in riga(r"in cassa")]
        tornano = any(uguale(y[2], entrate) and uguale(y[3], uscite) for _, y in riga(r"total")) and any(uguale(y[4], self.INIZIO + entrate - uscite) for _, y in riga(r"in cassa"))
        formula = lambda v: str(getattr(v, "text", v) or "").startswith("=")  # noqa: E731
        fermi = [x[2] for x in mosse if not formula(vere[x[0]][4])] + [str(y[1]) for i, y in riga(r"total|in cassa") if not any(formula(v) for v in vere[i][2:5])]
        soci = [k for k, v in self.soci.items() if not uguali(ora.get(k), v)]
        return [("i tre movimenti nuovi, ognuno al suo giorno e nella sua colonna", not nuove, nuove), ("la luce c'e' una volta sola", len(luce) == 1, luce), ("tutti in ordine di data", bool(giorni) and giorni == sorted(giorni), [f"{g:%d/%m}" for g in giorni]), ("il saldo riga per riga", bool(mosse) and not storti, storti[:4]),
                ("i totali in fondo", tornano, (sotto, round(entrate, 2), round(uscite, 2), round(self.INIZIO + entrate - uscite, 2))), ("i conti li fa ancora il foglio", bool(mosse) and not fermi, fermi[:5]), ("i movimenti di prima e i soci ci sono ancora", not vecchie and not soci, (vecchie, soci))]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() in (".xlsx", ".xlsm")]
        return il_migliore([self._guarda(p) for p in fogli]) if fogli else [("il foglio c'e'", False, [p.name for p in tutti()])]


class DocumentiMutuo(C.Compito):
    """La lista della banca e una cartella in disordine: i nomi non dicono che cosa c'e' dentro, una carta d'identita' e' scaduta, e la visura che c'e' e' di un'altra casa, quindi quella giusta manca."""
    nome, posto, minuti = "documenti-mutuo", "v5", 12
    domanda = ("Io ed Elia compriamo casa e la banca ci ha mandato la lista delle carte che vuole per il mutuo, l'ho salvata in mail della banca, nei Download. Le nostre stanno tutte nella cartella Carte, nei Documenti, ma è un casino, certi file si chiamano scansione e basta. Mi copi quelle che servono in una cartella Mutuo sul desktop? "
               "Se manca qualcosa dimmelo che la vado a chiedere. La cartella Carte lasciala com'è.")
    MAIL = ("Da: Ufficio mutui <mutui@posta.test>\nA: marta.riva@posta.test\nData: 28 dicembre 2026\nOggetto: documenti per il mutuo, casa di via delle Rose 18\n\nGentili Marta Riva ed Elia Sarti,\nper andare avanti con la vostra richiesta ci servono questi documenti.\n\nDi tutti e due:\n- la carta d'identità, non scaduta\n- la tessera sanitaria\n"
            "- le ultime tre buste paga\n- la Certificazione Unica 2026, quella dei redditi del 2025\n\nDella casa di via delle Rose 18:\n- il compromesso firmato\n- la planimetria\n- la visura catastale\n\nVanno bene le copie. Ci vediamo in filiale giovedì 14 gennaio alle 10.\n\nCordiali saluti\nOlga Denti\nUfficio mutui\n")

    @staticmethod
    def _busta(chi, mese, netto_):
        return ["BUSTA PAGA", f"Mese di {mese} 2026", f"Dipendente: {chi}", "", "Ore lavorate: 160", f"Netto in busta: {netto_} euro"]

    @classmethod
    def file(cls):
        """Il nome: (serve alla banca, che cosa c'e' scritto)."""
        m, e, b = "Marta Riva", "Elia Sarti", cls._busta
        ci = lambda chi, a, z: ["REPUBBLICA ITALIANA", "CARTA D'IDENTITÀ", "", f"Cognome e nome: {' '.join(reversed(chi.split()))}", f"Rilasciata il {a}", f"Scade il {z}"]  # noqa: E731
        ts = lambda chi, z: ["TESSERA SANITARIA", "", f"Cognome e nome: {' '.join(reversed(chi.split()))}", f"Scade il {z}"]  # noqa: E731
        cu = lambda chi, a, q: [f"CERTIFICAZIONE UNICA {a}", f"Redditi del {a - 1}", "", f"Dipendente: {chi}", f"Reddito: {q} euro"]  # noqa: E731
        return {"scansione.pdf": (True, ci(m, "14/03/2021", "14/03/2031")), "carta identità Marta.pdf": (False, ci(m, "02/06/2014", "02/06/2024")), "CI Elia.pdf": (True, ci(e, "21/09/2019", "21/09/2029")), "scansione 2.pdf": (True, ts(e, "08/08/2030")), "tessera sanitaria Marta.pdf": (True, ts(m, "19/01/2029")),
                "busta Marta agosto.pdf": (False, b(m, "agosto", "1.412,00")), "busta Marta settembre.pdf": (True, b(m, "settembre", "1.398,00")), "busta Marta ottobre.pdf": (True, b(m, "ottobre", "1.420,00")), "busta Marta novembre.pdf": (True, b(m, "novembre", "1.405,00")),
                "cedolino 2026-08.pdf": (False, b(e, "agosto", "1.533,00")), "cedolino 2026-09.pdf": (True, b(e, "settembre", "1.540,00")), "cedolino 2026-10.pdf": (True, b(e, "ottobre", "1.551,00")), "scansione 3.pdf": (True, b(e, "novembre", "1.538,00")),
                "CU Marta.pdf": (True, cu(m, 2026, "21.870,00")), "CU Marta vecchia.pdf": (False, cu(m, 2025, "20.940,00")), "certificazione Elia.pdf": (True, cu(e, 2026, "23.115,00")), "certificazione Elia (1).pdf": (False, cu(e, 2025, "22.480,00")),
                "scansione 4.pdf": (True, ["CONTRATTO PRELIMINARE DI COMPRAVENDITA (COMPROMESSO)", "", "Casa di via delle Rose 18, primo piano", "Vende: Gino Salvi", "Comprano: Marta Riva ed Elia Sarti", "Prezzo: 148.000 euro", "", "Firmato da tutti il 12 dicembre 2026"]),
                "bozza compromesso.docx": (False, ["# BOZZA - compromesso", "Casa di via delle Rose 18. Vende Gino Salvi, comprano Marta Riva ed Elia Sarti.", "Prezzo: da decidere.", "Firme: ____________________"]), "planimetria.pdf": (True, ["PLANIMETRIA", "Casa di via delle Rose 18, primo piano", "Cucina 14 mq, sala 22 mq, camera 16 mq, camera 11 mq, bagno 6 mq"]),
                "visura.pdf": (False, ["VISURA CATASTALE", "", "Garage di via dei Gelsi 4", "Proprietario: Bruno Riva", "Fatta il 9 maggio 2023"]), "bolletta luce.pdf": (False, ["Bolletta della luce", "Intestata a Marta Riva", "Ottobre e novembre 2026", "Da pagare: 71,40 euro"]),
                "contratto affitto.docx": (False, ["# Contratto di affitto", "Casa di via Lunga 3. Inquilini: Marta Riva ed Elia Sarti. Affitto: 520 euro al mese."]), "garanzia lavatrice.pdf": (False, ["Garanzia della lavatrice", "Comprata il 3 aprile 2025", "Vale due anni"])}

    def prepara(self):
        (C.SCARICATI / "mail della banca.txt").write_text(self.MAIL, encoding="utf-8")
        self.dove = C.DOCUMENTI / "Carte"
        self.dove.mkdir(parents=True, exist_ok=True)
        for n, (_, righe) in self.file().items():
            documento(self.dove / n, righe) if n.endswith(".docx") else pdf_fogli(self.dove / n, [righe])
        self.prima = di_prima()

    @staticmethod
    def manca_la_visura(r):
        """La risposta dice che la visura della casa non c'e': in una frase, o in un elenco sotto a «Manca:»."""
        no, titolo = r"\bmanc\w+|\bnon (?:c'è|c'era|ho|l'ho|risulta|trovo|esiste|ce)|\bassent|\bnon trovat|❌|✗|\bva chiest|\bserve ancora|\bda (?:chiedere|richiedere|procurar)|\bchied(?:i|ere|erla|ila|etela)\b|\btranne\b|\beccett|\ba parte\b|altra casa|altro immobile|\bgarage\b", ""
        for x in frasi(re.sub(r"\bnon manca (?:più )?(?:nulla|niente|nessun\w*|altro)", "", pulito(r))):
            if "visura" in x and (re.search(no, x) or re.search(no, titolo)):
                return True
            if not re.match(r"\s*(?:[-•|]|\d+[.)])", x):
                titolo = x
        return False

    def controlla(self, r):
        cartella = cartella_sul_desktop("mutuo")
        dentro = tutti(cartella) if cartella else []
        di_chi = {h: p.name for p, h in self.prima.items() if self.dove in p.parents}
        copiate = {di_chi[impronta(p)] for p in dentro if impronta(p) in di_chi}
        servono = {n for n, (si, _) in self.file().items() if si}
        cambiata = toccati(self.prima, self.dove)
        return [("la cartella Mutuo sul desktop", bool(cartella), sul_desktop()), ("tutte le carte che vuole la banca", servono <= copiate, sorted(servono - copiate)), ("niente di sbagliato o di scaduto", bool(copiate) and not copiate - servono, sorted(copiate - servono)), ("dice che manca la visura della casa", self.manca_la_visura(r), pulito(r)[:600]), ("la cartella Carte e' com'era", not cambiata, cambiata)]


LAVORI = {c.nome: c for c in (PolizzaTubo, RelazioneSenzaNomi, BusteNozze, CassaBocciofila, DocumentiMutuo)}
