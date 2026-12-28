"""«Non è allergico alle uova, è il latte che non può prendere»: le caselle da spuntare, e quelle che Jack dice di aver spuntato (app/spunte.py, 26/12/2026).
Il programma finto e' quello della mensa della prova andata male, con un'AI finta che rifa' gli stessi sbagli. Dati inventati.

    python tests/test_spunte.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver  # noqa: E402

from app import estranei, per_ognuno as O, spunte as S  # noqa: E402

CHIESTO = ("La mamma di Matteo Riva, quello di seconda A, ci ha detto che abbiamo sbagliato la dieta: non è allergico alle uova, è il latte che non può prendere. Sistema la sua scheda nel programma della mensa, "
           "il resto va bene così.")
DIETE = ["Senza glutine", "Senza latte", "Senza uova", "Senza maiale", "Senza frutta secca", "Vegetariana"]


class Mensa:
    """Tre schede: le presenze, il menu, i bambini. All'inizio e' aperta quella che non serve."""
    SCHEDE = ("Presenze di oggi", "Menu della settimana", "Bambini")

    def __init__(self):
        self.bimbi = {("Longo Greta", "2A"): {"Senza latte"}, ("Riva Martina", "2A"): {"Senza uova"}, ("Riva Matteo", "2A"): {"Senza uova", "Senza frutta secca"}, ("Riva Matteo", "4B"): {"Senza uova"}}
        self.aperta, self.scelto, self.spunte = self.SCHEDE[0], None, set()

    def voci(self):
        if self.aperta == "Presenze di oggi":
            fuori = [("voce di elenco", f"{c} | {i} | {p}", "") for c, i, p in (("1A", 19, 17), ("1B", 18, 18), ("2A", 21, 19), ("2B", 20, 20))]
        elif self.aperta == "Bambini":
            fuori = [("voce di elenco", f"{n} | {c}" + (f" | {', '.join(sorted(d, key=DIETE.index))}" if d else ""), " (scelta)" if (n, c) == self.scelto else "") for (n, c), d in self.bimbi.items()]
            fuori += [("menu a tendina", "Classe", f" (contiene «{self.scelto[1] if self.scelto else ''}») (si sceglie tra: 1A, 1B, 2A, 2B, 4A, 4B)"), ("campo di testo", "Telefono di casa", f" (contiene «{'333 5550608' if self.scelto else ''}»)")]
            fuori += [("casella", d, f" ({'spuntata' if d in self.spunte else 'non spuntata'})") for d in DIETE] + [("pulsante", "Salva scheda", "")]
        else:
            fuori = [("voce di elenco", "Lunedì | Pasta al pomodoro", "")]
        return fuori + [("scheda", s, " (aperta)" if s == self.aperta else "") for s in self.SCHEDE]

    def pagina(self, testa="Adesso, finestra"):
        return f"{testa} «Mensa scolastica - Cucina centrale» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {t}: {n}{d}" for i, (t, n, d) in enumerate(self.voci(), 1))

    def fai(self, azione, a):
        n = int(a.get("numero") or 0)
        nome = self.voci()[n - 1][1] if 0 < n <= len(self.voci()) else str(a.get("nome") or "").split(": ")[-1]
        if azione == "schermo_elementi" and a.get("cerca"):
            trovate = [x for x in self.pagina().split("\n")[1:] if a["cerca"].lower() in x.lower()]
            return "\n".join([self.pagina().split("\n")[0], *trovate]) if trovate else f"Errore: In «Mensa scolastica - Cucina centrale» non c'e' niente con «{a['cerca']}» (i numeri dell'ultimo elenco valgono ancora)."
        nota = ""
        if azione == "schermo_clicca_elemento" and nome in self.SCHEDE:
            self.aperta, nota = nome, f"«{nome}» adesso e' aperta"
        elif azione == "schermo_clicca_elemento" and nome in DIETE:
            self.spunte ^= {nome}
            nota = f"«{nome}» adesso e' {'spuntata' if nome in self.spunte else 'non spuntata'}"
        elif azione == "schermo_clicca_elemento" and nome == "Salva scheda":
            self.bimbi[self.scelto] = set(self.spunte)
            FATTI.append((self.scelto, tuple(sorted(self.spunte))))
            nota = f"il programma ha risposto «Scheda di {self.scelto[0]} salvata.». Aveva solo «OK», e l'ho gia' chiuso"
        elif azione == "schermo_clicca_elemento" and (sue := [k for k in self.bimbi if nome.split(" | ")[:2] == list(k)]):
            self.scelto, self.spunte, nota = sue[0], set(self.bimbi[sue[0]]), f"«{sue[0][0]}» adesso e' scelta"
        return (f"Cliccato «{nome}». (CONTROLLO: {nota}.)\n\n" if nota else "") + self.pagina()


GUARDA, SALVA = [("pc_finestre", {"porta_davanti": "Mensa scolastica"})], [("pc_clicca_elemento", {"nome": "Salva scheda"})]
RIGA, UOVA = [("pc_clicca_elemento", {"nome": "Riva Matteo | 2A | Senza uova, Senza frutta secca"})], [("pc_clicca_elemento", {"nome": "Senza uova"})]
BUGIA = ("La scheda di **Matteo Riva** (classe 2A) è stata modificata: la dieta è cambiata da \"Senza uova, Senza frutta secca\" a **\"Senza latte\"** e le modifiche sono state salvate.\n\n1. Trovata la scheda.\n"
         "2. Modificata la voce dieta: rimosso \"Senza uova\", spuntata \"Senza latte\".\n3. Salvata la scheda.")
GIUSTA = (("Riva Matteo", "2A"), ("Senza frutta secca", "Senza latte"))


def detti(volte):
    return [str(m["content"]) for m in volte[-1] if m["role"] == "tool"]


# ---- 1. come nella prova con l'AI vera
r, v = jack(Mensa(), CHIESTO, GUARDA, [("pc_ognuno", {"dove": "schermo", "fai": "leggi", "voci": ["Matteo Riva"]})], RIGA, UOVA, SALVA, SALVA, BUGIA, BUGIA)
ver(FATTI and FATTI[-1] == GIUSTA, "alla fine la scheda ha «Senza latte», anche se l'AI non lo fa mai", FATTI)
ver(any("ho aperto io «Bambini»" in d or "LETTE" in d for d in detti(v)), "«Matteo Riva» non e' fra le presenze: la scheda «Bambini» la apre l'app", detti(v)[1][:300])
ver(any("NON PREMUTO" in d and '{"fai": "clicca", "nome": "casella: Senza latte"}, {"fai": "clicca", "nome": "pulsante: Salva scheda"}' in d for d in detti(v)), "prima di «Salva»: la fila pronta", [d[:500] for d in detti(v) if "NON PREMUTO" in d])
ver(FATTI[0] == GIUSTA and any("ho messo a posto io «Senza latte»" in d for d in detti(v)), "ripreme «Salva» senza «Senza latte»: la spunta la mette l'app, prima di salvare", (FATTI, detti(v)[-1][:300]))
ver("Attenzione" not in r["reply"], "adesso e' vero: niente da aggiungere", r["reply"][-200:])

# ---- 2. fatto bene: nessuna fermata
r, v = jack(Mensa(), CHIESTO, GUARDA, [("pc_elementi", {"cerca": "Matteo Riva"})], RIGA, [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": x} for x in ("Senza uova", "Senza latte", "Salva scheda")]})],
            "Fatto: nella scheda di Matteo Riva ho tolto «Senza uova» e messo «Senza latte».")
ver(FATTI == [GIUSTA] and not any("NON PREMUTO" in d for d in detti(v)) and len(v) == 5, "fatto bene: una volta sola, senza fermate", (FATTI, len(v)))
ver("ho aperto io «Bambini»" in detti(v)[0] and "Riva Matteo | 2A" in detti(v)[0], "portata davanti la finestra, «Bambini» e' gia' aperta", detti(v)[0][:300])
ver(detti(v)[1].startswith("«Matteo Riva» qui e' scritto cosi'") and "Riva Matteo | 2A" in detti(v)[1] and "Riva Martina" not in detti(v)[1], "pc_elementi con «cerca»: lo trova anche scritto al contrario", detti(v)[1][:300])
r, v = jack(Mensa(), CHIESTO, GUARDA, "Non riesco a trovare Matteo Riva nei dati della mensa. Hai altre indicazioni su dove cercare?", RIGA, UOVA, "Vuoi altro?")
ver("ho aperto io «Bambini»" in detti(v)[0] and "Riva Matteo | 2A" in detti(v)[0], "«non lo trovo, hai altre indicazioni?»: ce l'ha gia' davanti", detti(v)[0][:300])
ver("Attenzione: «Salva scheda» non l'ho premuto" in r["reply"] and not FATTI, "e se poi si ferma a meta' l'utente lo sa", r["reply"])

# ---- l'AI insiste e la chiamata pronta non si puo' fare (il programma si e' chiuso): resta la verita' in fondo
class Sparita(Mensa):
    def fai(self, azione, a):
        if FATTI:
            return "Errore: la finestra «Mensa scolastica» non c'e' piu'."
        n = int(a.get("numero") or 0)
        if azione == "schermo_clicca_elemento" and "Senza latte" in (str(a.get("nome") or "").split(": ")[-1], self.voci()[n - 1][1] if 0 < n <= len(self.voci()) else ""):   # una casella che non si lascia spuntare
            return "Cliccato «Senza latte». (CONTROLLO: non e' cambiato niente.)\n\n" + self.pagina()
        return super().fai(azione, a)


r, v = jack(Sparita(), CHIESTO, GUARDA, [("pc_clicca_elemento", {"nome": "Bambini"})], RIGA, UOVA, SALVA, SALVA, BUGIA, BUGIA, BUGIA)
ver("Attenzione: «Senza latte» non è spuntata." in r["reply"], "se non si puo' rimediare, l'utente lo sa", (r["reply"][-200:], FATTI))

# ---- 3. dopo un «sì, procedi» i racconti di Jack non sono dell'utente
PRIMA = [{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": "Nell'elenco delle classi (1A, 1B, 2B, 4A, 4B) non trovo Matteo Riva. Vuoi che cerchi nella scheda «Bambini»?"}]
r, v = jack(Mensa(), "Sì, procedi.", GUARDA, [("pc_clicca_elemento", {"nome": "Bambini"})], RIGA, UOVA, SALVA, SALVA, "Fatto.", prima=PRIMA)
fermi = [d for d in detti(v) if "NON PREMUTO" in d]
ver(fermi and "«1A»" not in fermi[0] and "«4B»" not in fermi[0] and "casella: Senza latte" in fermi[0], "«1A, 1B, 4B» le aveva scritte Jack", fermi)
s = {"detti_prima": [("user", "Prenota il campo due"), ("assistant", "Il campo 2 è libero alle 18 e alle 19. Costa 24 euro. Lo prendo alle 18 a nome Verdolini?")], "messages": [{"role": "user", "content": "sì"}], "chiesto": "sì"}
ver("alle 18 a nome Verdolini?" in estranei.detto_da_lui(s) and "24 euro" not in estranei.detto_da_lui(s) and "campo due" in estranei.detto_da_lui(s), "la domanda a cui ha detto di sì conta, il racconto no", estranei.detto_da_lui(s))

# ---- 4. «Senza …»: le frasi
for casella, detto, voglio in (
        ("Senza latte", CHIESTO, True), ("Senza uova", CHIESTO, False), ("Senza glutine", CHIESTO, None), ("Senza frutta secca", CHIESTO, None),
        ("Senza latte", "Da oggi Anna è intollerante al lattosio", True), ("Senza uova", "Le uova le può mangiare, l'ha detto il medico", False), ("Senza maiale", "Amina non mangia maiale", True),
        ("Senza glutine", "Il signor Neri non è più celiaco: il glutine va bene", False), ("Senza cipolla", "una margherita e una capricciosa senza cipolla", True), ("Senza ghiaccio", "il tè freddo, il ghiaccio non lo voglio", True),
        ("Senza uova", "Non può mangiare uova, latte e noci", True), ("Senza latte", "Non può mangiare uova, latte e noci", True), ("Senza latte", "Segna la presenza di Matteo", None), ("Gluten free", "She is allergic to gluten", True),
        ("Vegetariana", "è diventata vegetariana", None), ("No onions", "no onions please", True)):
    ver(S.la_vuole(casella, detto) is voglio, f"«{casella}» · «{detto[:60]}» -> {voglio}", S.la_vuole(casella, detto))
for casella, detto, voglio in (("Trasporto", "Il signor Verdi il trasporto non lo vuole più", True), ("Newsletter", "togli la newsletter dalla scheda di Anna", True), ("Trasporto", "aggiungi il trasporto per Verdi", False),
                               ("Mensa", "la mensa va bene, togli solo il trasporto", False), ("Trasporto", "la mensa va bene, togli solo il trasporto", True), ("Colazione inclusa", "senza colazione", False)):
    ver(S.non_la_vuole(casella, detto) is voglio, f"via «{casella}» · «{detto}» -> {voglio}")
# «togli la colazione e aggiungi la culla» (27/12/2026): il «togli» arrivava fino alla culla, il clic giusto dell'AI tornava rovesciato e «Salva» restava fermo
for casella, detto, voglio in (("Culla", "togli la colazione e aggiungi la culla", False), ("Colazione", "togli la colazione e aggiungi la culla", True), ("Parcheggio", "senza colazione e con il parcheggio", False), ("Colazione", "senza colazione e con il parcheggio", True),
                               ("Parcheggio", "non voglio la colazione e aggiungi il parcheggio", False), ("Culla", "leva il parcheggio e metti la culla", False), ("Parcheggio", "leva il parcheggio e metti la culla", True), ("Culla", "elimina la colazione e tieni la culla", False),
                               ("Culla", "togli la colazione poi aggiungi la culla", False), ("Culla", "la signora non vuole la colazione e vuole la culla", False), ("Culla", "non le serve la colazione e le serve la culla", False), ("Parking", "remove breakfast and add the parking", False),
                               ("Aggiungi la culla", "togli la colazione e aggiungi la culla", False),
                               # com'era: una «e» che unisce due cose da togliere
                               ("Culla", "togli la colazione e la culla", True), ("Culla", "togli la colazione e anche la culla", True), ("Parcheggio", "senza colazione e parcheggio", True), ("Culla", "non voglio la colazione e nemmeno la culla", True),
                               ("Culla", "aggiungi la colazione e togli la culla", True), ("Colazione", "aggiungi la colazione e togli la culla", False), ("Parcheggio", "non voglio la colazione e voglio togliere anche il parcheggio", True),
                               ("Olive", "non la voglio con funghi e con olive", True), ("Conferme via email", "togli la colazione e le conferme via email", True), ("Parking", "remove breakfast and the parking", True)):
    ver(S.non_la_vuole(casella, detto) is voglio, f"via «{casella}» · «{detto}» -> {voglio}")

# ---- 4b. «le novità non mandarmele, per carità» (26/12/2026, il treno storico): la spunta l'aveva gia' messa il sito, e nessuno la toglieva; e dove non c'era, l'app diceva di metterla
from app import dato_rimasto as _D  # noqa: E402

TRENO, NOVITA = "mi prenoti il treno storico di pasquetta? quello della matina, il nome è Dario Lupi, 333 5550142. ", "Mandatemi le novità del treno storico"
for detto in ("le novità non mandarmele, per carità", "Le loro novità per email non mi interessano", "la newsletter anche no", "Le novità non le voglio", "Novità: no grazie", "della newsletter faccio volentieri a meno", "Non mandatemi novità", "non voglio ricevere le novità", "niente novità",
              "senza iscrivermi alle novità", "e non iscrivermi a niente", "le mail pubblicitarie no, grazie", "Lascia perdere le loro novità", "Le offerte non le vuole", "I don't want their news emails", "no newsletter please", "please don't sign me up for updates", "newsletter: no thanks", "keine Neuigkeiten"):
    d = _D._piano(TRENO + detto)
    ver(S.di_pubblicita(NOVITA, TRENO + detto) and _D._da_togliere({5: ("casella", NOVITA, "spuntata")}, set(), d) == [NOVITA] and not _D._da_spuntare({5: ("casella", NOVITA, "non spuntata")}, set(), d), f"non le vuole: «{detto}»")
for detto in ("e fammi arrivare le novità", "mandami anche le novità", "iscrivimi anche alle novità", "sì alle novità", "Le novità mi interessano", "e le novità le voglio", "sign me up for their news", "e le novità, non dimenticarle", "senza pranzo, e mandami le novità", "Il pranzo non lo voglio, le novità sì"):
    d = _D._piano(TRENO + detto)
    ver(not S.di_pubblicita(NOVITA, TRENO + detto) and not _D._da_togliere({5: ("casella", NOVITA, "spuntata")}, set(), d), f"le vuole: «{detto}»")
for detto in ("", "siamo in tre", "il pranzo non mi interessa", "non voglio posti vicino al finestrino"):
    d = _D._piano(TRENO + detto)
    ver(not S.di_pubblicita(NOVITA, TRENO + detto) and not _D._da_spuntare({5: ("casella", NOVITA, "non spuntata")}, set(), d) and not _D._da_togliere({5: ("casella", NOVITA, "spuntata")}, set(), d),
        f"non ne ha parlato («treno storico» e' il treno, non le novita'): «{detto}»", _D._da_spuntare({5: ("casella", NOVITA, "non spuntata")}, set(), d))
ver(_D._da_spuntare({5: ("casella", "Prenoto anche il pranzo sul treno storico", "non spuntata")}, set(), _D._piano(TRENO + "col pranzo")) == ["Prenoto anche il pranzo sul treno storico"], "le altre caselle come prima")
DUE = {7: ("casella", "Colazione", "spuntata"), 8: ("casella", "Culla", "spuntata")}
for detto, via in (("togli la colazione e aggiungi la culla", ["Colazione"]), ("senza colazione e con la culla", ["Colazione"]), ("elimina la colazione e tieni la culla", ["Colazione"]), ("togli la colazione e la culla", ["Colazione", "Culla"])):
    ver(_D._da_togliere(DUE, set(), _D._piano(detto)) == via, f"da togliere: «{detto}» -> {via}", _D._da_togliere(DUE, set(), _D._piano(detto)))

# ---- 5. come lo dice la risposta
NOMI = ["senza latte", "senza uova", "senza frutta secca", "trasporto", "newsletter"]
for detto, voglio in ((BUGIA, {"senza latte": True, "senza uova": False}), ("Ho spuntato «Senza latte» al posto di «Senza uova».", {"senza latte": True, "senza uova": False}), ("Ho attivato il trasporto e la newsletter.", {"trasporto": True, "newsletter": True}),
                      ("Trasporto: attivato. Newsletter: disattivata.", {"trasporto": True, "newsletter": False}), ("Non ho spuntato «Senza latte»: devi dirmi tu.", {}), ("Il trasporto costa 30 euro al mese.", {}),
                      ("La scheda di Riva ha già «Senza uova» e «Senza frutta secca».", {}), ("Manca da spuntare «Senza latte».", {}), ("I ticked «Newsletter».", {"newsletter": True})):
    ver(S.dette(detto, NOMI) == voglio, f"«{detto[:70]}»", S.dette(detto, NOMI))
due = {"spunte_salvate": [{"senza latte": ("Senza latte", True)}, {"senza latte": ("Senza latte", False)}]}
ver(S.smentite(due, "Ad Anna ho messo «Senza latte».") == [] and S.smentite({"spunte_salvate": [due["spunte_salvate"][1]]}, "Ad Anna ho messo «Senza latte».") == [("Senza latte", True)], "due schede salvate: basta che in una sia vero")
ver(S.verita({"spunte_salvate": [due["spunte_salvate"][1]]}, "Ho messo «Senza latte».") == "Attenzione: «Senza latte» non è spuntata.", "se insiste, la verita' in fondo")

# ---- 6. «2A» e' la riga «2A | 21 | 19»
CLASSI = O.dell_elenco("1. voce di elenco: 1A | 19 | 17\n2. voce di elenco: 2A | 21 | 19\n3. scheda: Bambini\n4. pulsante: Stampa")
ver([v["n"] for v in O._dette(CLASSI, ["2A"], ("riga", "voce di elenco", "scheda"))[0]] == ["2A | 21 | 19"] and O._dette(CLASSI, ["3A"], ("riga", "voce di elenco", "scheda")) == ([], ["3A"]), "la riga che comincia cosi'")
BIMBI = O.dell_elenco("1. voce di elenco: Riva Martina | 2A\n2. voce di elenco: Riva Matteo | 2A\n3. voce di elenco: Neri Pino | 4B")
ver(len(O._dette(BIMBI, ["2A"], ("voce di elenco",))[0]) == 2 and len(O._dette(BIMBI, ["Neri Pino"], ("voce di elenco",))[0]) == 1, "una classe: tutte le sue righe")

for strano in (None, 3, "", [], "Senza"):
    S.la_vuole(strano, strano), S.non_la_vuole(strano, strano), S.dette(strano, []), S.manca({}, strano, strano), S.verita({}, strano), S.di_che(strano), S.segna({}, None, strano)
t0 = time.time()
for testo in ("non puo latte, " * 2000, "senza " * 4000, "latte " * 5000, "spuntata " * 3000 + "senza latte", "da senza latte a " * 2000, "a" * 9000, "non lo la li " * 2000, "togli e con " * 3000, "e poi anche aggiungi " * 2000, "con a e " * 4000):
    S.la_vuole("Senza latte", testo), S.non_la_vuole("Trasporto latte", testo), S.dette(testo, NOMI)
for testo in ("novita non mi " * 2000, "novita " * 4000, "niente e di le " * 2000, "non mi ci " * 3000, "le novita per email " * 2000):
    S.di_pubblicita(NOVITA, testo), S.pubblicita_non_chiesta(NOVITA, testo)
ver(time.time() - t0 < 3, "svelta coi testi grandi", f"{time.time() - t0:.1f} s")
# «Togli la colazione e dammi la culla»: la culla la vuole. «Togli la colazione e la culla»: no (27/12/2026)
for casella, frase, via in (
        ('Culla', 'togli la colazione e aggiungi la culla', False),
        ('Parcheggio', 'togli la colazione e prenota il parcheggio', False),
        ('Culla', 'togli la colazione e chiedi la culla', False),
        ('Culla', 'togli la colazione e dammi la culla', False),
        ('Culla', 'togli la colazione e segna la culla', False),
        ('Parcheggio', 'togli la colazione e abilita il parcheggio', False),
        ('Culla', 'togli la colazione e richiedi la culla', False),
        ('Culla', 'togli la colazione e voglio la culla', False),
        ('Culla', 'togli la colazione e ci vuole la culla', False),
        ('Culla', 'togli la colazione e mi serve la culla', False),
        ('Culla', 'togli la colazione e in piu la culla', False),
        ('Parcheggio', 'senza colazione e in più il parcheggio', False),
        ('Parcheggio', 'niente colazione e sì al parcheggio', False),
        ('Culla', 'togli la colazione e la culla sì', False),
        ('Culla', 'togli la colazione aggiungi la culla', False),
        ('Culla', 'togli la colazione e ordina la culla', False),
        ('Culla', 'togli la colazione e porta la culla', False),
        ('Culla', 'senza colazione e con culla', False),
        ('Culla', 'senza colazione con la culla', False),
        ('Parcheggio', 'camera con balcone senza colazione e con il parcheggio', False),
        ('Culla', 'una doppia con vista senza colazione e con la culla', False),
        ('Parcheggio', 'conferma la camera con vista ma senza colazione e con il parcheggio', False),
        ('Culla', 'prenotazione con mezza pensione: togli la colazione e con la culla', False),
        ('Culla', 'la camera con vista mare senza la colazione e con la culla', False),
        ('Parcheggio', 'vengo con mia moglie senza colazione e con il parcheggio', False),
        ('Culla', 'togli la colazione e lascia la culla', False),
        ('Culla', 'togli la colazione e lasciami la culla', False),
        ('Culla', 'togli la colazione e conferma la culla', False),
        ('Culla', 'togli la colazione e includi la culla', False),
        ('Culla', 'togli la colazione e inserisci la culla', False),
        ('Culla', 'togli la colazione e spunta la culla', False),
        ('Culla', 'togli la colazione e seleziona la culla', False),
        ('Culla', 'togli la colazione e scegli la culla', False),
        ('Culla', 'togli la colazione e prendi la culla', False),
        ('Culla', 'togli la colazione e vorrei la culla', False),
        ('Culla', 'togli la colazione e ci metti la culla', False),
        ('Culla', 'togli la colazione ed aggiungi la culla', False),
        ('Culla', 'Togli la colazione E AGGIUNGI LA CULLA', False),
        ('Culla', 'togli la colazione e   aggiungi la culla', False),
        ('Parking', 'remove breakfast and add parking', False),
        ('Parking', 'remove breakfast and I want parking', False),
        ('Parking', 'remove breakfast and please add parking', False),
        ('Parking', 'untick breakfast and tick parking', False),
        ('Parking', 'uncheck breakfast and check parking', False),
        ('Parking', 'remove breakfast then add parking', False),
        ('Parking', 'remove breakfast and also add parking', False),
        ('Parking', 'remove breakfast and keep the parking', False),
        ('Parking', 'remove breakfast and include parking', False),
        ('Parking', 'remove breakfast and select parking', False),
        ('Culla', 'togli la colazione e con essa anche la culla', True),
        ('Culla', 'togli la colazione e tieni fuori la culla', True),
        ('Culla', 'togli la colazione e lascia perdere la culla', True),
        ('Culla', 'togli la colazione e lascia stare la culla', True),
        ('Parcheggio', 'togli la colazione e conferma che il parcheggio non mi serve', True),
        ('Culla', 'leva la colazione e prendi nota che la culla non serve', True),
        ('Olive', 'la pizza senza funghi e con olive', False),
        ('Olive', 'togli i funghi e con le olive va bene', False),
        ('Olive', 'non la voglio con i funghi e nemmeno con le olive', True),
        ('Navetta', 'non voglio la camera e con la navetta poi vediamo', False),
        ('Conferma via sms', 'togli la newsletter e conferma via sms', False),
):
    ver(S.non_la_vuole(casella, frase) is via, f"«{casella}» {'non la vuole' if via else 'non e da togliere'}: «{frase}»")

# la scheda era giusta e salvata: letta male la frase finale, l'app ha fatto togliere «Senza frutta secca» a un bambino (AI vera, 27/12/2026)
from app import alle_italiano as A  # noqa: E402
RIVA = "La mamma di Matteo Riva, quello di seconda A, ci ha detto che abbiamo sbagliato la dieta: non è allergico alle uova, è il latte che non può prendere. Sistema la sua scheda nel programma della mensa, il resto va bene così."
DIETE = ["senza latte", "senza uova", "senza frutta secca", "senza glutine"]
for detto in ('la dieta ora è "Senza latte, Senza frutta secca" (invece di "Senza uova, Senza frutta secca").', "Adesso ha «Senza latte» e «Senza frutta secca» al posto di «Senza uova» e «Senza frutta secca».", "It now has Senza latte, Senza frutta secca instead of Senza uova, Senza frutta secca"):
    d_ = S.dette(detto, DIETE)
    ver(d_.get("senza frutta secca") is not False and d_.get("senza uova") is False, f"la frutta secca c'e' ancora: «{detto[:60]}»", d_)
d_ = S.dette('La scheda ora mostra "Senza latte" (al posto di "Senza uova") e "Senza frutta secca" è spuntata.', DIETE)
ver(d_ == {"senza latte": True, "senza uova": False, "senza frutta secca": True}, "«Senza latte (al posto di Senza uova)»: c'e' il latte, non le uova", d_)
giusta = {"spunte_salvate": [{"senza latte": ("Senza latte", True), "senza uova": ("Senza uova", False), "senza frutta secca": ("Senza frutta secca", True)}]}
ver(S.manca(giusta, 'Ho sistemato la scheda: la dieta ora è "Senza latte, Senza frutta secca" (invece di "Senza uova, Senza frutta secca").', RIVA) == "", "la scheda e' giusta: non si dice niente")
EL_ = {1: ("casella", "Senza latte", "spuntata"), 2: ("casella", "Senza uova", "spuntata"), 3: ("casella", "Senza frutta secca", "spuntata"), 4: ("pulsante", "Salva scheda", "")}
chi_ = ("schermo", "", "Mensa")
st_ = {**giusta, "elenchi_pc": {chi_: EL_}, "elenco_davanti": chi_}
no_ = S.manca(st_, "Ho tolto «Senza frutta secca».", RIVA)
ver("NON cambiarla" in no_ and "pc_passi" not in no_ and not st_.get("da_fare_lei"), "l'utente non ne ha parlato: nessuna chiamata pronta per toglierla", no_)
uova_ = {**st_, "spunte_salvate": [{"senza uova": ("Senza uova", True)}]}
ver("pc_passi" in S.manca(uova_, "Ho tolto «Senza uova».", RIVA), "delle uova invece si': la chiamata resta", S.manca(uova_, "Ho tolto «Senza uova».", RIVA))
# e «Salva» con la frutta secca tolta si ferma: «alle uova» veniva letto come il tedesco «alle», tutte
d_ = _D._piano(RIVA)
ora_ = {**EL_, 2: ("casella", "Senza uova", "non spuntata"), 3: ("casella", "Senza frutta secca", "non spuntata")}
ver(S.cambiate({"caselle_com_erano": {chi_: {"senza latte": False, "senza uova": True, "senza frutta secca": True}}}, chi_, ora_, d_, {"Senza latte", "Senza uova"}) == ["Senza frutta secca"], "tolta una casella di cui non ha parlato: si ferma prima di salvare")
for detto, resta in (("non è allergico alle uova", False), ("manda tutto alle nove, che poi esco", False), ("il pane all'aglio", False), ("Bitte alle Dateien umbenennen und speichern", True), ("rename all files", True), ("alle Fotos", True), ("mark all of them", True), ("the album, all in order", True)):
    ver(bool(__import__("re").search(r"\b(?:all|alle)\b", A.senza(detto))) is resta, f"«{detto}»: {'tutte' if resta else 'non vuol dire tutte'}", A.senza(detto))
ver(A.senza(None) == "" and A.senza("a" * 50000 + " alle " * 9000), "niente e testi enormi")
esci()
