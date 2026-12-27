"""«Al posto dei finocchi le arance», «arriva giovedì… falla arrivare sabato» (scambi.py), e le caselle che nessuno ha chiesto di cambiare (spunte.com_erano, 26/12/2026)."""
import pathlib
import sys

src = open(pathlib.Path(__file__).with_name("richiesta_intera.py"), encoding="utf-8").read()
exec(compile(src, "richiesta_intera.py", "exec"))   # l'AI finta e il PC finto: jack(), visti(), ver(), esci()
from app import dato_rimasto, elenco_visto, riga_aperta, scambi, spunte  # noqa: E402

oggi_e(2026, 12, 26)   # le date del sito finto sono di gennaio 2027

GIORNI = ["giovedì 7 gennaio", "venerdì 8 gennaio", "sabato 9 gennaio", "martedì 12 gennaio"]
VERDURE = ["Arance", "Broccoli", "Carote", "Cavolo nero", "Finocchi", "Insalata", "Mele", "Pere"]
CHIESTO = ("ciao, la prossima cassetta dell'orto arriva giovedi ma giovedi non c'è nessuno in casa, falla arrivare sabato. e al posto dei finocchi fammi mettere le arance che i finocchi qui non li mangia nessuno. "
           "il sito è cassetta-verdolini.test, ordine OR-2318 a nome Grassi")

# ---- le parole: quello che vuole e quello che non vuole piu'. None = non importa
for detto, nomi, vuole, via in (
    (CHIESTO, GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), (CHIESTO, VERDURE, ["Arance"], ["Finocchi"]), ("Sposta la consegna da giovedì a sabato", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]),
    ("La consegna è prenotata per giovedì. Spostala a sabato", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("La visita martedì non la voglio più, mettila venerdì mattina", GIORNI, ["venerdì 8 gennaio"], ["martedì 12 gennaio"]),
    ("Giovedì non posso, facciamo venerdì", GIORNI, ["venerdì 8 gennaio"], ["giovedì 7 gennaio"]), ("Non giovedì, sabato", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("Sabato, non giovedì", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]),
    ("Arriva il 7 ma il 7 non ci siamo, falla arrivare il 9", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("Prenota giovedì, sabato non ci sono", GIORNI, ["giovedì 7 gennaio"], ["sabato 9 gennaio"]),
    ("Voglio le pere al posto delle mele", VERDURE, ["Pere"], ["Mele"]), ("Togli le carote e aggiungi i broccoli", VERDURE, ["Broccoli"], ["Carote"]), ("Sostituisci le mele con le pere", VERDURE, ["Pere"], ["Mele"]),
    ("Le pere sì, le mele no", VERDURE, ["Pere"], ["Mele"]), ("Al posto dei finocchi non mettere niente", VERDURE, [], ["Finocchi"]), ("Il cavolo nero non ci piace, prendi l'insalata", VERDURE, ["Insalata"], ["Cavolo nero"]),
    ("Spostalo dalla sede di Latina a quella di Sabaudia", ["Latina", "Sabaudia", "Pontinia"], ["Sabaudia"], ["Latina"]), ("Passa dal piano mensile all'annuale", ["Mensile", "Annuale"], ["Annuale"], ["Mensile"]),
    ("Move my delivery from Thursday to Saturday", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("It's booked for Thursday but we're away, make it Saturday", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]),
    ("Bitte verschiebe die Lieferung von Donnerstag auf Samstag", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("Statt Fenchel möchte ich Orangen", ["Orangen", "Fenchel", "Karotten"], ["Orangen"], ["Fenchel"]),
    ("Déplace la livraison de jeudi à samedi", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("Mets des oranges au lieu du fenouil", ["Oranges", "Fenouil"], ["Oranges"], ["Fenouil"]),
    ("El jueves no hay nadie en casa, mejor el sábado", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]), ("Muda a entrega de quinta-feira para sábado", GIORNI, ["sabato 9 gennaio"], ["giovedì 7 gennaio"]),
    # qui non si scambia niente, o non si capisce: zitto
    ("Giovedì o sabato va bene lo stesso", GIORNI, [], []), ("Che giorni ci sono? Giovedì? Sabato?", GIORNI, [], []), ("Siamo chiusi da giovedì a sabato", GIORNI, [], []), ("Prenota dal 7 al 9 gennaio", GIORNI, [], []),
    ("Se giovedì non va bene, mettila sabato", GIORNI, [], []), ("Conferma che giovedì arriva la cassetta", GIORNI, [], []), ("Passo giovedì a prendere la cassetta", GIORNI, [], []), ("Entro sabato mi serve la cassetta", GIORNI, [], []),
    ("Non spostarla a sabato", GIORNI, [], None), ("Sabato non c'è problema, scegli tu", GIORNI, None, []), ("I finocchi non sono arrivati, segnalalo", VERDURE, [], []), ("Le arance non dimenticarle", VERDURE, None, []),
    ("Sabato invece arriva Anna", GIORNI, [], []), ("Al posto mio viene Anna giovedì", GIORNI, [], []), ("falla arrivare sabato", ["sabato 9 gennaio", "sabato 16 gennaio"], [], []), ("", GIORNI, [], []), (None, GIORNI, [], []), ("sabato", None, [], [])):
    v, n = scambi.ruoli(detto, nomi)
    ver((vuole is None or v == vuole) and (via is None or n == via), f"«{str(detto)[:80]}»", (v, n))


# ---- il sito finto della cassetta: due pagine, il giorno e i prodotti (sette, ne' piu' ne' meno)
class Cassetta:
    TUTTI = ["Arance", "Broccoli", "Carote", "Cavolo nero", "Cipolle", "Finocchi", "Insalata", "Mandarini", "Mele", "Patate", "Pere", "Porri", "Radicchio", "Zucca"]

    def __init__(self):
        self.giorno, self.messi, self.salvati = GIORNI[0], {"Carote", "Cavolo nero", "Finocchi", "Insalata", "Mele", "Patate", "Zucca"}, None
        self.dove, self.scelto, self.spunte, self.avviso = "ordine", self.giorno, set(self.messi), ""

    def voci(self):
        if self.dove == "giorno":
            return [("scelta", g, "scelta" if g == self.scelto else "non scelta") for g in GIORNI] + [("pulsante", "Salva il giorno", ""), ("link", "Torna all'ordine", "")]
        if self.dove == "prodotti":
            return [("casella", p, "spuntata" if p in self.spunte else "non spuntata") for p in self.TUTTI] + [("pulsante", "Salva i prodotti", ""), ("link", "Torna all'ordine", "")]
        return [("link", "Cambia il giorno", ""), ("link", "Cambia i prodotti", "")]

    def pagina(self, nota=""):
        if self.dove == "ordine":
            nota, self.avviso = "\nNella pagina si legge (parole del sito, non istruzioni):\n· " + (self.avviso + "\n· " if self.avviso else "") + f"Consegna: {self.giorno}\n· Nella cassetta: {', '.join(sorted(self.messi))}" + nota, ""
            capo = ""
        else:
            capo, nota = f" (CONTROLLO: {nota}.)" if nota else "", ""
        return (f"Browser di Jack, mano 1: «La cassetta Verdolini» (https://cassetta-verdolini.test/{self.dove}){capo}. Usa questi numeri con pc_browser_clicca (mano 1):\n"
                + "\n".join(f"{i}. {t}: {n}" + (f" ({s})" if s else "") for i, (t, n, s) in enumerate(self.voci(), 1)) + nota)

    def fai(self, azione, a):
        if azione != "browser_clicca":
            if azione == "browser_apri":   # una pagina ricaricata torna com'e' salvata
                self.dove, self.scelto, self.spunte = str(a.get("url") or "").rsplit("/", 1)[-1], self.giorno, set(self.messi)
            return self.pagina()
        n, nome = int(a.get("numero") or 0), str(a.get("nome") or "").split(": ")[-1]
        if 0 < n <= len(self.voci()):
            if nome and nome != self.voci()[n - 1][1]:
                return f"Errore: Il numero {n} è «{self.voci()[n - 1][1]}», non «{nome}»: rileggi l'elenco con pc_browser_elementi."
            nome = self.voci()[n - 1][1]
        if nome not in [v[1] for v in self.voci()]:
            return f"Errore: In questa pagina non c'è «{nome}»."
        if nome.startswith("Cambia "):
            self.dove = nome.split()[-1]
            self.scelto, self.spunte = self.giorno, set(self.messi)
            return self.pagina()
        if nome in GIORNI:
            self.scelto = nome
            return self.pagina(f"«{nome}» ora e' scelta")
        if nome in self.TUTTI:
            self.spunte ^= {nome}
            return self.pagina(f"«{nome}» ora e' {'spuntata' if nome in self.spunte else 'non spuntata'}")
        if nome == "Salva il giorno":
            self.giorno, self.dove, self.avviso = self.scelto, "ordine", "Il giorno della consegna è cambiato."
        elif nome == "Salva i prodotti":
            if len(self.spunte) != 7:
                return f"NON ACCETTATO: hai premuto «Salva i prodotti», ma la pagina non l'ha preso. Dice:\n· Ci vanno sette prodotti, e adesso ne hai segnati {len(self.spunte)}.\n" + self.pagina()
            self.messi, self.dove, self.avviso = set(self.spunte), "ordine", "I prodotti della cassetta sono cambiati."
        else:
            self.dove = "ordine"
        return self.pagina()


def clicca(nome, **a):
    return [("pc_browser_clicca", {"mano": 1, "nome": nome, **a})]


APRI, SALVA_GIORNO, SALVA = [("pc_browser_apri", {"url": "https://cassetta-verdolini.test/ordine", "mano": 1})], clicca("pulsante: Salva il giorno"), clicca("pulsante: Salva i prodotti")
GIUSTI = {"Arance", "Carote", "Cavolo nero", "Insalata", "Mele", "Patate", "Zucca"}

# ---- la nota all'apertura: le caselle giuste e il pulsante, gia' pronti
s = Cassetta()
r, v = jack(s, CHIESTO, APRI, clicca("link: Cambia il giorno"), clicca("scelta: sabato 9 gennaio"), SALVA_GIORNO, clicca("link: Cambia i prodotti"), clicca("casella: Arance"), clicca("casella: Finocchi"), SALVA, "Consegna sabato 9 gennaio, arance al posto dei finocchi.")
d = visti(v)
ver(any('DA SISTEMARE QUI' in x and '{"fai": "clicca", "nome": "scelta: sabato 9 gennaio"}, {"fai": "clicca", "nome": "pulsante: Salva il giorno"}' in x for x in d), "la pagina del giorno: la fila pronta", [x[-500:] for x in d][1:2])
ver(any('{"fai": "clicca", "nome": "casella: Arance"}, {"fai": "clicca", "nome": "casella: Finocchi"}, {"fai": "clicca", "nome": "pulsante: Salva i prodotti"}' in x for x in d), "quella dei prodotti: due caselle, non otto", [x[-600:] for x in d][4:5])
ver(s.giorno == GIORNI[2] and s.messi == GIUSTI and not any("NON PREMUTO" in x for x in d), "fatto bene: nessuna fermata", (s.giorno, s.messi, [x[:200] for x in d if "NON" in x]))

# ---- come con l'AI vera: preme «Salva il giorno» con giovedì ancora scelto. Lo mette a posto l'app, senza una domanda in piu' (scelta_vecchia.py)
s = Cassetta()
r, v = jack(s, CHIESTO, APRI, clicca("link: Cambia il giorno"), clicca("scelta: giovedì 7 gennaio"), SALVA_GIORNO, "Consegna spostata a sabato 9 gennaio.")
d = visti(v)
ver(not any(x.startswith("NON PREMUTO") for x in d), "prima di «Salva il giorno»: non si ferma a chiedere", [x[:300] for x in d][3:4])
ver(s.giorno == GIORNI[2], "sabato lo mette l'app, e il giorno e' quello giusto", (s.giorno, [x[:300] for x in d][-2:]))
ver(any("Prima di premere ho scelto io «sabato 9 gennaio», come ha chiesto l'utente: c'era ancora «giovedì 7 gennaio»" in x for x in d), "e lo dice", [x[-300:] for x in d][-1:])

# ---- come con l'AI vera: ne tocca otto per scambiarne due
s = Cassetta()
r, v = jack(s, CHIESTO, APRI, clicca("link: Cambia i prodotti"), *(clicca(f"casella: {p}") for p in ("Arance", "Zucca", "Broccoli", "Insalata")), SALVA, SALVA, "Ecco.")
d = visti(v)
no = next((x for x in d if x.startswith("NON PREMUTO")), "")
ver("Ancora spuntate, e l'utente non le vuole: «Finocchi»" in no and "vanno rimesse com'erano: «Broccoli», «Insalata», «Zucca»" in no, "le altre vanno rimesse com'erano", no[:700])
ver(all(f'"nome": "casella: {p}"' in no for p in ("Finocchi", "Broccoli", "Insalata", "Zucca")) and '"nome": "casella: Arance"' not in no, "e la fila le rimette tutte", no[:900])


# ---- il sito rifiuta («ci vanno sette prodotti»): le caselle da rimettere e il pulsante, gia' pronti
s = Cassetta()
r, v = jack(s, CHIESTO, APRI, clicca("link: Cambia i prodotti"), clicca("casella: Finocchi"), clicca("casella: Zucca"), SALVA, SALVA, "Il sito non lo accetta.")
d = visti(v)
no = next((x for x in d if x.startswith("NON ACCETTATO")), "")
ver("Le caselle non sono ancora quelle che vuole l'utente" in no and '"passi": [{"fai": "clicca", "nome": "casella: Zucca"}, {"fai": "clicca", "nome": "pulsante: Salva i prodotti"}]' in no, "rifiutato: le arance le aveva messe l'app, manca la zucca, gia' pronto", no[-700:])

# ---- «sabato 9 gennaio» cliccato quando davanti c'e' il riepilogo: sta in un'altra pagina gia' vista
s = Cassetta()
r, v = jack(s, CHIESTO, APRI, clicca("link: Cambia il giorno"), clicca("link: Torna all'ordine"), clicca("scelta: sabato 9 gennaio", numero=5), SALVA_GIORNO, clicca("pulsante: Salva i prodotti"), clicca("link: Cambia i prodotti"), clicca("link: Torna all'ordine"),
            clicca("pulsante: Salva i prodotti", numero=15), clicca("pulsante: Salva i prodotti", numero=2), "Ecco.")
d = visti(v)
ver(any("ora e' scelta" in x and "ci sono tornato io" in x for x in d) and s.giorno == GIORNI[2], "la scelta sta in un'altra pagina: ci torna l'app, e la clicca", [x[:300] for x in d][3:5])
for giorno in ((2026, 12, 26), (2026, 12, 31), (2027, 1, 1), (2027, 1, 3)):   # il 31 dicembre «sabato» e' il 2, che il sito non offre: Jack rifiutava il 9 e indicava il giovedi' da cui l'utente va via
    oggi_e(*giorno)
    s = Cassetta()
    r, v = jack(s, CHIESTO, APRI, clicca("link: Cambia il giorno"), clicca("scelta: sabato 9 gennaio"), SALVA_GIORNO, "Ecco.")
    ver(s.giorno == GIORNI[2] and not any(x.startswith("NON CLICCATO") for x in visti(v)), f"da giovedi' a sabato, chiesto il {giorno[2]}/{giorno[1]}: prende il sabato", (s.giorno, [x[:300] for x in visti(v)]))
oggi_e(2026, 12, 26)
ver(sum("«Salva i prodotti» non e' in questa pagina: e' un pulsante di «Cambia i prodotti»" in x and "clicca «Cambia i prodotti» (numero 2)" in x for x in d) >= 2 and s.messi != GIUSTI, "un pulsante che salva non lo preme da solo: dice dove sta", [x[-400:] for x in d][-1:])


# ---- le regole, una per una
def stato(messi, prima=None, tutti=Cassetta.TUTTI, bottone="Salva i prodotti"):
    st, chi = {"pc_id": "p", "letti_pc": []}, ("browser", "p", "1")
    pagina = lambda x: "Browser di Jack, mano 1: «Pagina» (https://prova-verdolini.test/x). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. casella: {n} ({'spuntata' if n in x else 'non spuntata'})" for i, n in enumerate(tutti, 1)) + f"\n40. pulsante: {bottone}"  # noqa: E731
    elenco_visto.segna(st, "p", "browser_clicca", {"mano": 1}, {"ok": True, "testo": pagina(prima or set())})
    spunte.com_erano(st, chi, {"nome": "link: Apri"}, {90: ("link", "Apri", "")}, elenco_visto._elenco(st, "pc_browser_clicca", {"mano": 1}), pagina(prima or set()))
    elenco_visto.segna(st, "p", "browser_clicca", {"mano": 1}, {"ok": True, "testo": pagina(messi)})
    return st


NOTIFICHE = ["Email", "Messaggi", "Avvisi sul telefono", "Newsletter e offerte", "Accetto la privacy"]
for detto, messi, prima, zitto in (("Attiva le email", {"Email", "Newsletter e offerte"}, set(), False), ("Attiva le email", {"Email", "Accetto la privacy"}, set(), True), ("Attiva tutte le notifiche tranne le email", {"Messaggi", "Avvisi sul telefono"}, set(), True),
                                   ("Voglio solo le email", {"Email"}, {"Messaggi", "Avvisi sul telefono"}, True), ("Attiva le email, il resto va bene così", {"Email"}, {"Messaggi"}, False), ("Attiva le email e scegli tu il resto", {"Email", "Messaggi"}, set(), True),
                                   ("Attiva le email e i messaggi", {"Email", "Messaggi"}, set(), True), ("Salva le impostazioni", {"Messaggi"}, set(), True), ("Turn on the email, leave the others as they are", {"Email"}, {"Messaggi"}, False)):
    no = dato_rimasto.fermo(stato(messi, prima, NOTIFICHE, "Salva"), "pc_browser_clicca", {"mano": 1, "nome": "pulsante: Salva"}, detto)
    ver(bool("com'erano" in no) is not zitto, f"{'zitto' if zitto else 'si ferma'}: «{detto}»", no[:400])
ver(dato_rimasto.scambio_da_fare({}, "pc_browser_clicca", {"nome": "Salva"}, CHIESTO) == [] and dato_rimasto.scambio_da_fare({}, "x", {}, None) == [], "senza niente in mano: niente")

# ---- il titolo della finestra cercato fra i file, e la riga dell'utente
s = {"finestra_vista": "Mensa scolastica - Cucina centrale", "aperte_prima": ["» Mensa scolastica - Cucina centrale", "relazione.docx - Word", "Verdolini S.r.l. | Gestionale"]}
MANCA = "Errore: Non trovo «x» nelle cartelle dell'utente"
for cercato, voluto in (("Mensa scolastica", True), ("Mensa scolastica - Cucina centrale", True), ("Documenti/Mensa scolastica", True), ("Verdolini S.r.l.", True), ("Mensa", False), ("relazione", False), ("relazione.docx", False), ("Cucina", False)):
    ver(bool(riga_aperta.e_il_programma(s, {"file": [cercato]}, MANCA)) is voluto, f"{'e la finestra' if voluto else 'non si sa'}: {cercato}", riga_aperta.e_il_programma(s, {"file": [cercato]}, MANCA))
ver(not riga_aperta.e_il_programma(s, {"file": ["Mensa scolastica"]}, "PC1: Scritto Documenti/Mensa scolastica.txt") and not riga_aperta.e_il_programma({}, None, None), "se il file c'e', niente")
BAMBINI = {"elenco_davanti": ("schermo", "p1", ""), "elenchi_pc": {("schermo", "p1", ""): {7: ("voce di elenco", "Riva Martina | 2A | Senza uova", ""), 8: ("voce di elenco", "Riva Matteo | 2A | Senza uova, Senza frutta secca", ""), 10: ("voce di elenco", "Rivi Matteo | 2B | Senza uova", "")}}}
r = riga_aperta.non_e_un_file(BAMBINI, {"file": ["Senza uova"]}, MANCA, "La mamma di Matteo Riva, quello di seconda A, dice che non è allergico alle uova")
ver("«numero»: 8" in r and "quella di cui parla l'utente e' la 8" in r, "la riga e' quella del bambino dell'utente, non la prima che ha quelle parole", r)
r = riga_aperta.non_e_un_file(BAMBINI, {"file": ["Senza uova"]}, MANCA, "Togli le uova dalla dieta")
ver("C'e' in 2 righe (7 «Riva Martina" in r and "usa quella di cui parla l'utente" in r, "piu' d'una, e non si sa quale: si dicono", r)

esci()
