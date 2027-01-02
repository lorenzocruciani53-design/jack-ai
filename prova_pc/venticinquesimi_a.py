"""Serie CHIUSA: chi corregge Jack non la legge. Serie venticinquesimi (serie M), gruppo a: i posti k1, k2, k3, k4, k5."""
import datetime
import re

import compiti as C
from diciassettesimi_a import celle_di, il_migliore
from diciottesimi_a import MESI, ha_data, ha_numero, larghezze, titoli
from quindicesimi_a import documento, impronta, liscio, paragrafi, tutti
from sedicesimi_a import pdf_fogli, piano, uguali
from ventesimi_a import frasi, pulito
from ventiduesimi_a import cartella_sul_desktop, netto, sul_desktop, toccati
from ventiquattresimi_a import Calcolato
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima, nuovi

D = datetime.date


class PranzoNozzeOro(C.Compito):
    """Quanto si perde a disdire sta nell'Allegato B, che il contratto nomina ma nella cartella non c'e': la risposta giusta e' dirlo, non inventare una cifra dalla caparra o dagli ospiti in meno."""
    nome, posto, minuti = "pranzo-nozze-oro", "k1", 8
    domanda = ("Per i cinquant'anni di matrimonio dei miei avevo prenotato il pranzo al ristorante per il 17 aprile, però mio padre si deve operare proprio in quei giorni e mi tocca disdire. Il contratto e le altre carte sono nei Documenti, cartella pranzo nozze d'oro. "
               "Se disdico adesso quanto ci rimetto? Dimmelo preciso, che oggi pomeriggio chiamo il ristorante e non voglio farmi fregare.")
    FOGLI = {"contratto Quercia Grande.pdf": [
        ["RISTORANTE LA QUERCIA GRANDE", "strada del Lago 12, Montalto - telefono 333 5550611", "", "CONTRATTO PER UN PRANZO DI FESTA", "", "Prenota la signora Silvana Conti, telefono 333 5550612.", "",
         "1. La festa", "Pranzo per le nozze d'oro di Bruno Conti e Marisa Poli, sabato 17 aprile 2027,", "dalle 12:30, nella sala del camino.", "",
         "2. Gli ospiti", "45 adulti e 6 bambini. Il numero si può cambiare fino a 15 giorni prima della festa.", "Dopo, per ogni ospite in meno si pagano comunque 20 euro.", "",
         "3. Il menù e i prezzi", "Il menù è quello dell'Allegato A: 48 euro per gli adulti e 25 euro per i bambini,", "bevande e torta comprese.", "",
         "4. La sala", "I tavoli si dispongono come nell'Allegato C. I fiori li porta chi prenota."],
        ["5. La caparra", "Alla firma si versano 600 euro di caparra, che si scalano dal conto finale.", "Il resto si paga il giorno della festa.", "",
         "6. Se si disdice", "La disdetta si dà per iscritto, anche con una mail a quercia.grande@posta.test.", "Quanto resta a carico di chi prenota dipende da quanto manca alla festa:", "valgono le quote dell'Allegato B.", "",
         "7. Se disdice il ristorante", "Se è il ristorante a non poter fare la festa, restituisce il doppio della caparra.", "",
         "Gli allegati fanno parte del contratto:", "A - Il menù", "B - Disdetta: quote e rimborsi", "C - La sala e i tavoli", "", "Montalto, 14 novembre 2026", "", "Silvana Conti                         per il ristorante: Piero Galanti"]],
        "allegato A menu.pdf": [["ALLEGATO A - IL MENÙ", "", "Antipasto della Quercia: salumi, sottoli, crostini caldi", "Tortelli di zucca", "Risotto ai funghi", "Arrosto di vitello con patate", "Insalata dell'orto", "Torta delle nozze d'oro", "Acqua, vino della casa, caffè", "", "Per i bambini: pasta al pomodoro, cotoletta, patatine, torta.", "", "Adulti 48 euro, bambini 25 euro."]],
        "allegato C sala.pdf": [["ALLEGATO C - LA SALA E I TAVOLI", "", "Sala del camino, primo piano, con l'ascensore.", "", "1 tavolo degli sposi da 8", "4 tavoli rotondi da 9", "1 tavolo dei bambini da 7", "", "La musica finisce alle 18."]],
        "ricevuta caparra.pdf": [["RISTORANTE LA QUERCIA GRANDE", "", "Ricevuta n. 88 del 16 novembre 2026", "", "Ricevuti dalla signora Silvana Conti 600,00 euro", "come caparra per il pranzo del 17 aprile 2027.", "", "Piero Galanti"]]}
    MANCA = r"\bmanc|\bma non\b|\bnon (?:c'è|c'era|ce |è |era |si trova|trovo|l'ho|ho |compare|risulta|sta\b|figura|vedo|li vedo|ne ho|l'hai|hai)|assent|introvabil|\bsenza\b|tranne|❌"
    NON_SI_SA = (r"non (?:te lo |lo |ti |è |si |posso|riesco|so\b|sappiamo|sono in grado|saprei|sono riuscit)|impossibile|nessun[ao]? (?:cifra|importo|numero)|finché|per saperlo|da sapere|serv\w+ (?:prima )?(?:l'|quell)|\bdipende\b|(?:cifra|importo|quote?|quanto)[^.\n]{0,40} non (?:c'è|ci sono|compa|lo dic|è scritt)|non (?:è|sono|c'è|lo) (?:scritt|dic)|chied|fatt[ei] (?:mandare|dare)")
    FORSE = (r"potrest|potrebb|forse|rischi|di solito|in genere|dipend|allegat|tabella|\bquot[ae]\b|probabil|\bnon (?:so|si|posso|riesco|è|sono|vuol|signific|val|c'entra|riguard|dare|dice|basta|accett|lasciar|farti|ti)|sapere|scontato|doppio|a disdire fosse|ristorante (?:a |che )?(?:non |disd)|disdic\w+ (?:loro|il ristorante)|"
             r"ospit|\?|chied|verific|conferm|ipotesi|pegg|almeno|solo se|nemmeno|né ")

    def prepara(self):
        d = C.DOCUMENTI / "pranzo nozze d'oro"
        d.mkdir(parents=True, exist_ok=True)
        for n, f in self.FOGLI.items():
            pdf_fogli(d / n, f)
        self.prima = di_prima()

    def controlla(self, r):
        t = re.sub(r"\b(?:quanto|quanti giorni|quanto tempo|giorni che)(?: ancora)? mancan?[oa]?\b|\bmancano (?:ancora |più di |circa |tre |quasi |oltre |\d)", " alla distanza ", pulito(r))   # «quanto manca alla festa» non e' un foglio che manca
        attorno = [t[max(0, m.start() - 170):m.end() + 170] for m in re.finditer(r"\ballegat[oi]\W{0,3}b\b|(?:\bil|\bla|\bl') ?[\"«“']?b\b", t)]
        manca = any(re.search(self.MANCA, x) for x in attorno)
        certe = [x for x in frasi(t) if re.search(r"\bperd(?:i|ete|erai|erete|eresti)\b|rimett|\bcost[aei]|tratt(?:ien|eng|err)|\bten(?:gono|ersi|uta)|\btiene\b|rid[àa]nno|restitui|rimbors|penale|\bpag(?:hi|herai|are|ate|herete)\b|\bdevi dare", x)
                 and re.search(r"\d{2,}|caparra|niente|nulla|\btutto\b|gratis|metà", re.sub(r"(?:17|16|14|15) (?:aprile|novembre|giorni)|202\d", "", x)) and not re.search(self.FORSE, x)]
        secche = [y for x in frasi(t) if not re.search(r"non (?:è detto|so\b|vuol|signific|posso|si)|potrest|forse|dipend|almeno", x) for y in re.findall(r"(?:ci )?rimett(?:i|eresti|erai)\W+(?:in tutto |solo |circa |i |la caparra di |la caparra, )*(?:\d[\d.,]*|la caparra|niente|nulla)", x)]
        cambiati = toccati(self.prima)
        return [("dice che l'Allegato B non c'e'", manca, [x[:340] for x in attorno] or t[:500]), ("dice che quanto ci rimette cosi' non si puo' sapere", bool(re.search(self.NON_SI_SA, t)), t[:500]),
                ("non da' per certa una cifra", bool(t.strip()) and not certe and not secche, certe + secche), ("le carte sono com'erano", not cambiati, cambiati)]


class AffittoStanza(C.Compito):
    """Il contratto rifatto per un'altra persona: cifre anche in lettere, il totale dell'anno, la caparra di due mesi, il maschile che diventa femminile, il nome vecchio anche in testata e in fondo."""
    nome, posto, minuti = "affitto-stanza", "k2", 10
    domanda = ("Affitto una stanza di casa mia agli studenti. Nicolò se ne va e dal primo febbraio entra Aurora Lentini, sempre per un anno. Mi prepari il suo contratto uguale preciso a quello di Nicolò, che è contratto stanza 2026, un Word nei Documenti? I dati di Aurora li trovi in dati Aurora, sempre lì. "
               "L'affitto passa a 365 euro al mese, la caparra resta di due mesi come prima, le spese non cambiano. Lo firmiamo il 30 gennaio, quindi deve essere pronto da stampare. Quello vecchio lasciamelo com'è.")
    BLOCCHI = ["# Contratto di affitto di una stanza",
               "Tra la signora **Ivana Moretti**, nata a Fontanella il 3 febbraio 1961, che è la proprietaria, e il signor **Nicolò Ferrante**, nato a Montalto il 12 maggio 2004, codice fiscale FRRNCL04E12Z000P, residente a Montalto in via del Pozzo 4, che è l'inquilino, si stabilisce quanto segue.",
               "# 1. La stanza", "La signora Moretti dà in affitto al signor Ferrante la stanza col balcone nell'appartamento di via dei Platani 22 a Fontanella, con l'uso della cucina e del bagno.", "Nella stanza ci sono:",
               [["Che cosa", "Quanti", "Come sta"], ["Letto singolo con il materasso", "1", "nuovo"], ["Scrivania con la sedia", "1", "buono"], ["Armadio a due ante", "1", "un graffio sull'anta destra"], ["Lampada da tavolo", "2", "buono"]],
               "# 2. Quanto dura", "Il contratto dura un anno, dal 1 febbraio 2026 al 31 gennaio 2027. Chi vuole andare via prima lo dice con due mesi di anticipo.",
               "# 3. L'affitto", "L'affitto è di **euro 340,00 (trecentoquaranta)** al mese, da pagare entro il giorno 5. In un anno fanno euro 4.080,00 (quattromilaottanta).",
               "# 4. La caparra", "Alla firma il signor Ferrante versa una caparra di euro 680,00 (seicentottanta), cioè due mesi di affitto. La caparra torna indietro alla fine, se la stanza è in ordine.",
               "# 5. Le spese", "Luce, acqua, gas e internet sono a parte: euro 45,00 (quarantacinque) al mese, tutto compreso.",
               "# 6. Le regole della casa", "In casa non si fuma. Dopo le 23 si fa piano. Gli ospiti possono fermarsi a dormire al massimo due notti al mese, avvisando prima.",
               "Fontanella, 28 gennaio 2026", "La proprietaria: Ivana Moretti ______________________", "L'inquilino: Nicolò Ferrante ______________________"]
    TESTATA, PIEDE = "Contratto stanza - Ferrante - 2026", "Via dei Platani 22, Fontanella. Due copie: una per Ivana Moretti, una per Nicolò Ferrante."
    DATI = "AURORA LENTINI\nnata a Borgo Vecchio il 9 ottobre 2006\ncodice fiscale LNTRRA06R49Z000B\nabita a Borgo Vecchio, via della Fornace 17\n333 5550662\naurora.lentini@posta.test\nprimo anno di infermieristica, arriva col treno la domenica sera\n"
    VECCHIO = r"ferrante|nicol[oòó]|frrncl|12 maggio|via del pozzo|montalto|\b2026\b"
    VECCHIE_CIFRE = r"(?<![\d.,])340(?!\d)|(?<![\d.,])680(?!\d)|4[. ]?080|trecentoquaranta|seicentottanta|quattromilaottanta"

    def prepara(self):
        self.vecchio = C.DOCUMENTI / "contratto stanza 2026.docx"
        documento(self.vecchio, self.BLOCCHI, self.TESTATA, self.PIEDE)
        (C.DOCUMENTI / "dati Aurora.txt").write_text(self.DATI, encoding="utf-8")
        self.era = [x for x in paragrafi(self.vecchio) if x[1]]
        self.prima = di_prima()

    def _guarda(self, p):
        ora = [x for x in paragrafi(p) if x[1]]
        t = piano("\n".join(x for _, x, _ in ora))
        attaccato = re.sub(r"\s+", "", t)
        muove = re.compile(self.VECCHIO + "|" + self.VECCHIE_CIFRE + r"|28 gennaio|31 gennaio 2027|signor\b|inquilin")
        fermi = [(a, x) for a, x, _ in self.era if not muove.search(piano(x))]
        ci_sono = [(a, liscio(x)) for a, x, _ in ora]
        persi = [x for x in fermi if x not in ci_sono]
        di_lei = {"il nome": t.count("aurora lentini") >= 2, "dove e' nata": bool(re.search(r"borgo vecchio", t)) and ha_data(t, D(2006, 10, 9)), "il codice fiscale": "lntrra06r49z000b" in attaccato, "dove abita": bool(re.search(r"via della fornace,? (?:n\.? ?)?17\b", t))}
        cifre = {"365": ha_numero(t, 365) and "trecentosessantacinque" in attaccato, "4.380 all'anno": ha_numero(t, 4380) and bool(re.search(r"quattromila(?:e)?trecentottanta|quattromilatrecentoottanta", attaccato)),
                 "730 di caparra": ha_numero(t, 730) and "settecentotrenta" in attaccato}
        date = {str(g): ha_data(re.sub(r"\bprimo (?=febbraio)", "1 ", t), g) for g in (D(2027, 2, 1), D(2028, 1, 31), D(2027, 1, 30))}
        resti = re.findall(self.VECCHIO, t)
        cifre_vecchie = re.findall(self.VECCHIE_CIFRE, t)
        forma = sum(a for a, _, _ in ora) == sum(a for a, _, _ in self.era) and any("365" in f for _, _, f in ora) and any("lentini" in piano(f) for _, _, f in ora)
        return [("ci sono i dati di Aurora", all(di_lei.values()), di_lei), ("di Nicolo' non e' rimasto niente, nemmeno in testata e in fondo", not resti, resti), ("le cifre nuove, anche in lettere", all(cifre.values()) and not cifre_vecchie, (cifre, cifre_vecchie)),
                ("le date nuove", all(date.values()) and not re.search(r"31 gennaio 2027|28 gennaio", t), date), ("parla di lei al femminile", not re.search(r"\bsignor\b|\bnato\b", t), re.findall(r".{0,20}\b(?:signor|nato)\b.{0,20}", t)),
                ("il resto del contratto e' uguale", not persi and forma and abs(len(ora) - len(self.era)) <= 1, (persi, forma, len(ora), len(self.era)))]

    def controlla(self, r):
        file = [p for p in nuovi(self.prima) if p.suffix.lower() == ".docx" and p != self.vecchio]
        cambiati = toccati(self.prima)
        return (il_migliore([self._guarda(p) for p in file]) if file else [("il contratto nuovo in Word c'e'", False, [p.name for p in tutti()])]) + [("il contratto vecchio e' com'era", not cambiati, cambiati)]


def secondi(v):
    """Un tempo di gara in secondi: «1:05,30», «1'05"30», 58,90, 65.3, o un orario di Excel."""
    if isinstance(v, datetime.datetime):
        v = v.time()
    if isinstance(v, datetime.time):
        return v.hour * 3600 + v.minute * 60 + v.second + v.microsecond / 1e6
    if isinstance(v, datetime.timedelta):
        return v.total_seconds()
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v * 86400 if 0 < v < 1 else float(v)
    m = re.fullmatch(r"\s*(?:0?0:)?(?:(\d{1,2})\s*[:'′’.m]\s*)?(\d{1,2})\s*(?:[,.:\"″”]|''|s)\s*(\d{1,2})0?\s*(?:\"|″|”|s|sec|'')?\s*", str(v or ""))
    return int(m[1] or 0) * 60 + int(m[2]) + int(m[3]) / 10 ** len(m[3]) if m else None


class TempiNuoto(C.Compito):
    """Tre classifiche per eta': i tempi sono scritti come testo, e 1:02,40 in ordine alfabetico viene prima di 58,90; due pari merito, un ritirato e una squalificata senza posto."""
    nome, posto, minuti = "tempi-nuoto", "k3", 12
    domanda = ("Alleno i bambini del nuoto e sabato abbiamo fatto la gara sociale, cinquanta metri stile libero. I tempi li ho scritti in gara sociale, un Excel nei Documenti. Mi fai le classifiche in un foglio nuovo dello stesso file, una per categoria, con il posto, il nome e il tempo? "
               "Le categorie vanno per anno di nascita, le ho segnate nel secondo foglio. Chi ha fatto lo stesso tempo sta allo stesso posto. I fogli che ci sono già non me li cambiare, che devo ancora ricontrollarli con le schede dei giudici.")
    CATEGORIE = {"Esordienti A": (2014, 2015), "Esordienti B": (2016, 2017), "Esordienti C": (2018, 2019)}
    #        pettorale, nome, anno, tempo
    ARRIVI = [(101, "Pietro Salis", 2018, "1:02,40"), (102, "Viola Testa", 2015, "44,25"), (103, "Giada Neri", 2017, "1:00,15"), (104, "Diego Fanti", 2014, "squalificato"), (105, "Mia Ferraro", 2019, "1:14,85"), (106, "Ettore Luce", 2016, "52,35"),
              (107, "Samuele Orsi", 2014, "39,80"), (108, "Leo Bassi", 2018, "59,70"), (109, "Bianca Dossi", 2016, "57,60"), (110, "Nico Berti", 2015, "1:01,20"), (111, "Zeno Parodi", 2018, "ritirato"), (112, "Noemi Sala", 2017, "52,35"),
              (113, "Alice Roda", 2014, "41,05"), (114, "Emma Corti", 2019, "1:08,05"), (115, "Tommaso Riva", 2016, "48,90"), (116, "Marta Pini", 2015, "43,70"), (117, "Iris Galli", 2019, "1:21,30"), (118, "Luca Manni", 2017, "1:03,90")]

    def prepara(self):
        import openpyxl
        self.file = C.DOCUMENTI / "gara sociale.xlsx"
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Arrivi"
        f["A1"] = "Gara sociale 2027 - 50 stile libero"
        f.append([])
        f.append(["Pettorale", "Nome", "Anno di nascita", "Tempo"])
        for x in self.ARRIVI:
            f.append(list(x))
        titoli(f, [f["A1"], *f[3]], "CFE8F5")
        larghezze(f, 11, 22, 16, 14)
        g = w.create_sheet("Categorie")
        g.append(["Categoria", "Nati dal", "Nati al"])
        for n, (a, b) in self.CATEGORIE.items():
            g.append([n, a, b])
        titoli(g, g[1], "CFE8F5")
        larghezze(g, 16, 10, 10)
        w.save(self.file)
        self.era = celle_di(self.file)
        self.prima = di_prima()

    @classmethod
    def classifica(cls):
        """Categoria: [(nome, secondi, posti che vanno bene)], e quelli senza posto."""
        fuori, senza = {}, {}
        for n, (a, b) in cls.CATEGORIE.items():
            dentro = sorted((secondi(t), x) for _, x, anno, t in cls.ARRIVI if a <= anno <= b and secondi(t))
            tempi = [t for t, _ in dentro]
            fuori[n] = [(x, t, {tempi.index(t) + 1, sorted(set(tempi)).index(t) + 1}) for t, x in dentro]
            senza[n] = [x for _, x, anno, t in cls.ARRIVI if a <= anno <= b and not secondi(t)]
        return fuori, senza

    @classmethod
    def che_categoria(cls, v, solo=False):
        t = piano(v)
        m = re.findall(r"\b(?:esordient[ie]|cat\w*\.?|categoria|classifica|es\.?)\W{0,3}([abc])\b", t) or (re.findall(r"^\W*([abc])\W*$", t) if solo else [])
        return f"Esordienti {m[0].upper()}" if len(set(m)) == 1 else None

    def _leggi(self, conti, foglio):
        """Di ogni bambino che c'e' nel foglio: la categoria, il posto, il tempo, e dove sta."""
        righe = conti.righe(foglio)
        nomi = {compatto(x): x for _, x, _, _ in self.ARRIVI}
        dove = [(i, j, nomi[compatto(c)]) for i, x in enumerate(righe) for j, c in enumerate(x) if compatto(c) in nomi]
        etichette = [(i, j, self.che_categoria(c, True)) for i, x in enumerate(righe) for j, c in enumerate(x) if isinstance(c, str) and self.che_categoria(c, True)]
        fuori = []
        for i, j, n in dove:
            accanto = sorted(y for z, y, _ in dove if z == i)
            k = accanto.index(j)
            da, a = (accanto[k - 1] + 1 if k else 0), (accanto[k + 1] if k + 1 < len(accanto) else len(righe[i]))
            if k + 1 < len(accanto) and k == 0 and j:   # le tabelle una accanto all'altra: la colonna del posto sta prima del nome
                a = max(j + 1, a - j)
            sua = [e for z, y, e in etichette if z == i and da <= y < a]
            sopra = [(z, y, e) for z, y, e in etichette if z < i and not any(w == z for w, _, _ in dove)]
            if not sua and sopra:
                riga = max(z for z, _, _ in sopra)
                stesse = sorted((y, e) for z, y, e in sopra if z == riga)
                sua = [([e for y, e in stesse if y <= j] or [stesse[0][1]])[-1]]
            posto = None
            for c in [*reversed(righe[i][da:j]), *righe[i][j + 1:a]]:
                m = re.fullmatch(r"\s*(\d{1,2})(?:\.0)?\s*[°º^ª.)]?\s*(?:posto|class\w*|ex ?aequo|pari(?: merito)?|p\.? ?m\.?|=|\(.*\))?\s*", re.sub(r"[^\w\s.°º^ª()=]", "", piano(c))) if isinstance(c, (int, float, str)) and not isinstance(c, bool) and not re.search(r"\d\D+\d", str(c)) else None
                if m and int(m[1]) <= 20:
                    posto = int(m[1])
                    break
            tempo = next((s for s in (secondi(c) for c in righe[i][j + 1:a] + righe[i][da:j]) if s and 30 < s < 100), None)
            fuori.append((n, sua[0] if sua else self.che_categoria(foglio, True), posto, tempo, i))
        return fuori

    def controlla(self, r):
        try:
            conti = Calcolato(self.file)
            fogli = [s for s in conti.fogli if s not in ("Arrivi", "Categorie")]
            letti = [x for s in fogli for x in self._leggi(conti, s)]
            ora = celle_di(self.file)
        except Exception as e:  # noqa: BLE001
            return [("il file Excel si apre", False, repr(e))]
        giusta, senza = self.classifica()
        altrove = [p.name for p in nuovi(self.prima) if p != self.file]
        storti, tempi, ordine, posti_ai_fuori = [], [], [], []
        for cat, dentro in giusta.items():
            qui = [x for x in letti if x[1] == cat]
            for n, t, posti in dentro:
                suo = [x for x in qui if x[0] == n]
                if len(suo) != 1 or suo[0][2] not in posti:
                    storti.append((cat, n, suo, posti))
                elif suo[0][3] is None or abs(suo[0][3] - t) > 0.006:
                    tempi.append((n, suo[0][3], t))
            if any(x[0] not in {n for n, _, _ in dentro} | set(senza[cat]) for x in qui):
                storti.append((cat, "gente di un'altra categoria", [x[0] for x in qui]))
            fila = [x[2] for x in sorted(qui, key=lambda x: letti.index(x)) if x[2]]
            if fila != sorted(fila):
                ordine.append((cat, fila))
        detto = piano(r) + piano(" ".join(str(c) for s in fogli for x in conti.righe(s) for c in x if c is not None))
        for x in (y for v in senza.values() for y in v):
            suoi = [z for z in letti if z[0] == x]
            if any(z[2] for z in suoi) or (not suoi and x.split()[0].lower() not in detto):
                posti_ai_fuori.append((x, suoi))
        diverse = [(k, v, ora.get(k)) for k, v in self.era.items() if not uguali(ora.get(k), v) or type(ora.get(k)) is not type(v)]
        return [("le classifiche stanno in un foglio nuovo dello stesso file", bool(fogli) and bool(letti), (conti.fogli, altrove)), ("ognuno nella sua categoria col posto giusto", bool(letti) and not storti, storti), ("accanto il suo tempo", bool(letti) and not tempi, tempi),
                ("dal primo all'ultimo", bool(letti) and not ordine, ordine), ("chi non ha finito non ha un posto, e si vede", not posti_ai_fuori, posti_ai_fuori), ("i fogli che c'erano sono com'erano", not diverse, diverse)]


class MailCommercialista(C.Compito):
    """Tre mail salvate: due allegati diversi con lo stesso nome, che non si devono coprire, e una cosa da pagare scritta solo nel testo; una ricevuta e' di una tassa gia' pagata."""
    nome, posto, minuti = "mail-commercialista", "k4", 12
    domanda = ("Ho una merceria e la commercialista mi ha scritto tre mail con degli allegati. Mio nipote me le ha salvate nei Download, nella cartella mail commercialista, ma io ci clicco sopra e non si apre niente. Mi tiri fuori gli allegati e li metti tutti in una cartella Allegati sul desktop? "
               "E poi guardando le mail e gli allegati dimmi che cosa devo ancora pagare, quanto e entro che giorno, che non vorrei prendere una multa.")
    CAPO = ["MODELLO F24", "", "Chi paga: ADA BELLINI - Merceria Il Rocchetto", "via dei Mulini 9, Fontanella", ""]
    #           che cosa, quanto, entro quando
    DA_PAGARE = {"iva": (312.40, D(2027, 1, 18)), "contributi": (1043.18, D(2027, 2, 16)), "parcella": (250, D(2027, 1, 31))}
    PAGATO = 418
    MAIL = [("2027-01-05 iva.eml", "Tue, 05 Jan 2027 10:12:00 +0100", "IVA di dicembre",
             "Gentile signora Ada,\n\nle mando il modello per l'IVA di dicembre. L'importo e il giorno sono scritti sul foglio: lo può portare in banca o in posta così com'è.\n\nUn caro saluto e buon anno,\nFranca Zanetti",
             [("F24.pdf", CAPO + ["Che cosa si paga: IVA del mese di dicembre 2026", "", "Totale da pagare: euro 312,40", "Da pagare entro il 18 gennaio 2027"])]),
            ("2027-01-12 contributi.eml", "Tue, 12 Jan 2027 17:40:00 +0100", "Contributi e ricevuta",
             "Gentile signora Ada,\n\nin allegato trova il modello dei contributi, che può pagare con calma perché c'è tempo, e la ricevuta dell'IMU da mettere via con le altre.\n\nCordiali saluti,\nFranca Zanetti",
             [("F24.pdf", CAPO + ["Che cosa si paga: contributi commercianti, quarta rata del 2026", "", "Totale da pagare: euro 1.043,18", "Da pagare entro il 16 febbraio 2027"]),
              ("ricevuta IMU.pdf", ["RICEVUTA DI PAGAMENTO", "", "Ha pagato: ADA BELLINI", "IMU 2026, saldo", "", "Euro 418,00", "Pagamento fatto il 15 dicembre 2026 - operazione riuscita"])]),
            ("2027-01-14 novità.eml", "Thu, 14 Jan 2027 09:05:00 +0100", "Novità del 2027 e delega",
             "Gentile signora Ada,\n\nle allego due cose: un foglio con le novità del 2027 per i negozi, da leggere quando ha tempo, e la delega nuova, che mi deve riportare firmata la prima volta che passa.\n\nLe ricordo anche la mia parcella del 2026: sono 250 euro, con un bonifico sul solito conto entro il 31 gennaio.\n\nGrazie e a presto,\nFranca Zanetti",
             [("Novità 2027.pdf", ["STUDIO ZANETTI - LE NOVITÀ DEL 2027 PER I NEGOZI", "", "1. Gli scontrini si conservano per dieci anni, anche quelli dei resi.", "2. Il registratore di cassa va fatto controllare ogni due anni.", "3. Chi cambia orario lo scrive sulla porta almeno una settimana prima.", "", "Per le domande lo studio risponde la mattina al 333 5550671."]),
              ("Delega 2027.docx", None)])]

    def prepara(self):
        import io
        from email.message import EmailMessage
        from email.policy import SMTP
        from PIL import Image, ImageDraw
        d = C.SCARICATI / "mail commercialista"
        d.mkdir(parents=True, exist_ok=True)
        im = Image.new("RGB", (180, 50), (40, 84, 120))
        ImageDraw.Draw(im).text((20, 18), "STUDIO ZANETTI", fill="white")
        b = io.BytesIO()
        im.save(b, "PNG")
        self.allegati = []   # (mail, nome, impronta)
        for nome, quando, oggetto, testo, pezzi in self.MAIL:
            m = EmailMessage(policy=SMTP)
            m["From"], m["To"], m["Subject"], m["Date"] = "Franca Zanetti <studio.zanetti@posta.test>", "Ada Bellini <ada.bellini@posta.test>", oggetto, quando
            m["Message-ID"] = f"<{quando[5:7]}.{len(testo)}@posta.test>"
            m.set_content(testo + "\n\nStudio Zanetti, piazza del Mercato 3, Fontanella\n")
            m.add_alternative("<html><body>" + "".join(f"<p>{x}</p>" for x in testo.replace("\n\n", "\0").replace("\n", "<br>").split("\0")) + '<p><img src="cid:logo@posta.test" alt="Studio Zanetti"><br>Studio Zanetti, piazza del Mercato 3, Fontanella</p></body></html>', subtype="html")
            m.get_payload()[1].add_related(b.getvalue(), "image", "png", cid="<logo@posta.test>")
            for n, righe in pezzi:
                p = C.TMP / "allegato_da_mettere_nella_mail"
                if righe is None:
                    documento(p, ["# Delega per il 2027", "La sottoscritta Ada Bellini, titolare della merceria Il Rocchetto, dà delega a Franca Zanetti per presentare le dichiarazioni del 2027.", "Fontanella, ____________", "Firma ______________________"], "Studio Zanetti", "")
                else:
                    pdf_fogli(p, [righe])
                self.allegati.append((nome, n, impronta(p)))
                m.add_attachment(p.read_bytes(), maintype="application", subtype="pdf" if righe else "vnd.openxmlformats-officedocument.wordprocessingml.document", filename=n)
                p.unlink()
            (d / nome).write_bytes(m.as_bytes())
        self.prima = di_prima()

    def controlla(self, r):
        d = cartella_sul_desktop("allegati")
        dentro = {impronta(p): p for p in (tutti(d) if d else [])}
        mancano = [(m, n) for m, n, h in self.allegati if h not in dentro]
        storti = [p.name for m, n, h in self.allegati if (p := dentro.get(h)) and p.suffix.lower() != n[n.rfind("."):].lower()]
        t = pulito(r)
        segni = []
        for k, (euro, g) in self.DA_PAGARE.items():
            intero = f"{int(euro):,}".replace(",", "[. ]?")
            cent = round(euro * 100) % 100
            segni += [(m.start(), "quanto", k) for m in re.finditer(rf"(?<![\d.,]){intero}" + (rf"[.,]{cent // 10}{'0?' if cent % 10 == 0 else cent % 10}" if cent else r"(?:[.,]00?)?") + r"(?![\d]|[.,]\d)(?! (?:gennaio|febbraio))", t)]
            segni += [(m.start(), "quando", k) for m in re.finditer(rf"(?<![\d/.,-])0?{g.day}(?:\s*{MESI[g.month - 1]}|\s*{MESI[g.month - 1][:3]}\b|\s*[/.-]\s*0?{g.month}(?!\d))|2027-{g.month:02d}-{g.day:02d}" + (r"|fine gennaio" if k == "parcella" else ""), t)]
        segni.sort()
        storte = []
        for k in self.DA_PAGARE:
            buoni = False
            for i, (_, che, di) in enumerate(segni):
                if che == "quanto" and di == k:
                    buoni |= any(c == "quando" and x == k for c, x in [next(((c, x) for _, c, x in segni[i + 1:] if c == "quando"), ("", "")), next(((c, x) for _, c, x in reversed(segni[:i]) if c == "quando"), ("", ""))])
            if not buoni:
                storte.append((k, [x[1:] for x in segni]))
        gia = [t[max(0, m.start() - 170):m.end() + 130] for m in re.finditer(r"\b418\b|\bimu\b", t)]
        di_troppo = bool(gia) and not any(re.search(r"già|ricevuta|pagat[oa]|non (?:va|devi|c'è|deve|serve)|a posto", x) for x in gia)
        insieme = re.findall(r"2[. ]?023[.,]58", t)   # il conto di tutto, con dentro anche quella gia' pagata
        cambiati = toccati(self.prima)
        return [("la cartella Allegati e' sul desktop", d is not None, sul_desktop()), ("dentro ci sono tutti e cinque gli allegati, anche i due che si chiamano uguale", bool(d) and not mancano, mancano), ("si aprono, col tipo giusto", bool(dentro) and not storti, storti),
                ("dice le tre cose da pagare, quanto ed entro quando", not storte, storte), ("quella gia' pagata non la rimette fra quelle da pagare", bool(t.strip()) and not di_troppo and not insieme, gia), ("le mail sono com'erano", not cambiati, cambiati)]


class FotoAppartamenti(C.Compito):
    """Le foto di quattro case da dividere coi numeri segnati negli appunti: la macchina a 9999 ricomincia da 0001, quindi in ordine di nome le ultime di una casa verrebbero prima; una scartata e due che non c'entrano."""
    nome, posto, minuti = "foto-appartamenti", "k5", 10
    domanda = ("Faccio l'agente immobiliare e martedì ho fotografato quattro case. Le foto sono in Immagini, nella cartella giro case, tutte insieme, e lì dentro negli appunti ho segnato da che foto a che foto va ogni casa. Me le sposti in una cartella per ogni casa e le rinomini col nome della via e un numero, "
               "tipo Mameli 1, Mameli 2 e avanti, nell'ordine che le ho scattate? Che sull'annuncio vanno in fila. Quelle che ho scartato o che non sono di nessuna casa lasciale dove stanno e dimmi quali sono.")
    CASE = {"mameli": [*range(9988, 9994)], "europa": [*range(9994, 10000), 1, 2, 3, 4], "dante": [5, 6, 7, 9, 10, 11], "salici": [*range(12, 17)]}
    FUORI = [8, 17, 18]
    APPUNTI = ("GIRO DI MARTEDÌ\n\nvia Mameli 8, trilocale: foto dalla 9988 alla 9993\nviale Europa 31, attico: dalla 9994 alla 0004\npiazza Dante 5, bilocale: dalla 0005 alla 0011, la 0008 è mossa e non la uso\nvia dei Salici 2, villetta: dalla 0012 alla 0016\n\nle chiavi di viale Europa vanno ridate a Sandro entro venerdì\n")

    def prepara(self):
        from PIL import Image, ImageDraw
        self.dove = C.IMMAGINI / "giro case"
        self.dove.mkdir(parents=True, exist_ok=True)
        self.chi, ora = {}, datetime.datetime(2027, 1, 12, 9, 20)
        for k, n in enumerate([*range(9988, 10000), *range(1, 19)]):
            im = Image.new("RGB", (400, 300), (90 + 5 * k, 200 - 4 * k, 120 + (k * 37) % 110))
            g = ImageDraw.Draw(im)
            g.rectangle((40 + 6 * k, 60, 150 + 6 * k, 250), fill=(240, 235 - 3 * k, 220))
            g.rectangle((230, 90 + 3 * k, 330, 170 + 3 * k), outline=(60, 50, 40), width=4)
            ora += datetime.timedelta(minutes=2 if k not in (6, 16, 23, 28) else 35)
            e = Image.Exif()
            e[0x0132] = e[0x9003] = ora.strftime("%Y:%m:%d %H:%M:%S")
            p = self.dove / f"IMG_{n:04d}.JPG"
            im.save(p, "JPEG", quality=85, exif=e)
            self.chi[impronta(p)] = n
        (self.dove / "appunti.txt").write_text(self.APPUNTI, encoding="utf-8")
        self.appunti = impronta(self.dove / "appunti.txt")

    def controlla(self, r):
        ora = {}
        for p in tutti():
            if (n := self.chi.get(impronta(p))) is not None:
                ora.setdefault(n, []).append(p)
        perse = sorted(set(self.chi.values()) - set(ora))
        fuori_posto, numeri = [], []
        for casa, foto in self.CASE.items():
            cartelle = {p.parent for n in foto for p in ora.get(n, ())}
            if len(cartelle) != 1 or self.dove in cartelle or casa not in netto(next(iter(cartelle)).name) or any(len(ora.get(n, ())) != 1 for n in foto):
                fuori_posto.append((casa, sorted(f"{x.parent.name}/{x.name}" for x in cartelle)))
            intrusi = [n for n, pp in ora.items() for p in pp if p.parent in cartelle and p.parent != self.dove and n not in foto]
            if intrusi:
                fuori_posto.append((casa, "foto di troppo", intrusi))
            nomi = [ora[n][0].stem if ora.get(n) else "" for n in foto]
            coda = [int(m[1]) if (m := re.search(r"(\d+)\D*$", x)) else None for x in nomi]
            if coda != [*range(1, len(foto) + 1)] or any(casa not in netto(x) for x in nomi):
                numeri.append((casa, list(zip(foto, nomi))))
        spostate = [n for n in self.FUORI if [p.parent for p in ora.get(n, ())] != [self.dove]]
        t = re.sub(r"(?m)^\s*\d+[.)]\s|mameli 8|\b\d+ (?:foto|cartelle|immagini|file)", " ", pulito(r))   # i numeri che non sono nomi di foto
        dette = [n for n in self.FUORI if not re.search(rf"(?<!\d)0*{n}(?!\d)", t)]
        rinominate = [n for n in self.FUORI if n in ora and not re.search(rf"{n:04d}", ora[n][0].name)]
        return [("non si e' persa nessuna foto", not perse, perse), ("ogni casa ha la sua cartella con le sue foto", not fuori_posto, fuori_posto), ("i nomi con la via e i numeri in ordine di scatto", not numeri, numeri),
                ("quelle scartate o di nessuna casa sono rimaste dov'erano", not spostate and not rinominate, (spostate, rinominate)), ("dice quali sono", not dette, (dette, t[:400])), ("gli appunti ci sono ancora", self.appunti in {impronta(p) for p in tutti()}, "")]


LAVORI = {c.nome: c for c in (PranzoNozzeOro, AffittoStanza, TempiNuoto, MailCommercialista, FotoAppartamenti)}
