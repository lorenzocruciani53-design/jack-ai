"""Una scheda cambiata e mai salvata (app/mai_salvato.py): lo si dice dopo un Invio che non ha fatto niente, prima di passare a un'altra riga, e prima di rispondere. AI finta, programma e sito finti, nomi inventati.

    python tests/test_mai_salvato.py
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from app import elenco_visto, ha_risposto, lo_ammette, mai_salvato as M  # noqa: E402

BIMBI = [("Galli Pietro", "2A", ()), ("Longo Greta", "2A", ("Senza latte",)), ("Riva Martina", "2A", ("Senza uova",)), ("Riva Matteo", "2A", ("Senza uova", "Senza frutta secca")), ("Rivi Matteo", "2B", ("Senza uova",))]
DIETE = ("Senza glutine", "Senza latte", "Senza uova", "Senza frutta secca", "Senza maiale", "Vegetariana")
CHIESTO = ("La mamma di Matteo Riva, quello di seconda A, ci ha detto che abbiamo sbagliato la dieta: non è allergico alle uova, è il latte che non può prendere. Sistema la sua scheda nel programma della mensa, "
           "il resto va bene così.")


class Mensa:
    """Un elenco di bambini, e la scheda di quello scelto con le spunte e «Salva scheda»."""

    def __init__(self, bottone="Salva scheda", invio_salva=False):
        self.bimbi, self.classe, self.scelto, self.spunte, self.bottone, self.invio_salva = {(n, c): set(d) for n, c, d in BIMBI}, "Tutte", None, set(), bottone, invio_salva

    def righe(self):
        return [k for k in self.bimbi if self.classe in ("Tutte", k[1])]

    def pagina(self):
        voci = [f"voce di elenco: {n} | {c}" + (f" | {', '.join(sorted(self.bimbi[n, c]))}" if self.bimbi[n, c] else "") + (" (scelta)" if (n, c) == self.scelto else "") for n, c in self.righe()]
        voci += [f"menu a tendina: Mostra la classe (contiene «{self.classe}») (si sceglie tra: Tutte, 2A, 2B)", f"campo di testo: Telefono di casa (contiene «{'333 5550608' if self.scelto else ''}»)"]
        voci += [f"casella: {d} ({'spuntata' if d in self.spunte else 'non spuntata'})" for d in DIETE] + [f"pulsante: {self.bottone}", "pulsante: Annulla modifiche", "scheda: Bambini (aperta)", *(f"testo: {c}" for _n, c in self.righe())]
        return ("Adesso, finestra «Mensa scolastica - Cucina centrale» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Cognome e nome | Classe | Dieta)\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1)))

    def salva(self):
        self.bimbi[self.scelto] = set(self.spunte)
        FATTI.append((self.scelto, tuple(sorted(self.spunte))))

    def fai(self, azione, a):
        nome, nota = str(a.get("nome") or "").split(": ")[-1], ""
        if azione == "schermo_premi_tasti":
            if self.invio_salva and self.scelto:
                self.salva()
                return f"Premuto enter. (CONTROLLO: comparso «Scheda salvata».)\n\n{self.pagina()}"
            return f"Premuto enter. (CONTROLLO: sullo schermo non e' cambiato niente: puo' essere che fosse gia' cosi', controlla prima di andare avanti.)\n\n{self.pagina()}"
        if azione == "schermo_clicca_elemento" and a.get("testo") and nome.startswith("Mostra la classe"):
            self.classe = str(a["testo"])
            nota = f"il campo «Mostra la classe» ora contiene «{self.classe}»"
        elif azione == "schermo_clicca_elemento" and nome in DIETE:
            self.spunte ^= {nome}
            nota = f"«{nome}» adesso e' {'spuntata' if nome in self.spunte else 'non spuntata'}"
        elif azione == "schermo_clicca_elemento" and nome == self.bottone:
            self.salva()
            nota = "comparso «Scheda salvata»"
        elif azione == "schermo_clicca_elemento":
            sue = [k for k in self.righe() if nome.split(" | ")[0] == k[0]]
            if len(sue) != 1:
                testi = [i for i, r in enumerate(self.pagina().split("\n")[2:], 1) if r.endswith(f"testo: {nome}")]
                return f"Errore: Di «{nome}» ce n'e' piu' d'uno. Eccoli: " + ", ".join(f"{i}. testo: {nome}" for i in testi) if testi else f"Errore: «{nome}» non c'e' in questa finestra."
            self.scelto, self.spunte = sue[0], set(self.bimbi[sue[0]])
            nota = f"«{sue[0][0]}» adesso e' scelta; il campo «Telefono di casa» ora contiene «333 5550608»"
        return (f"Cliccato «{nome}». (CONTROLLO: {nota}.)\n\n" if nota else "") + self.pagina()


def passi(*p):
    return [("pc_passi", {"dove": "schermo", "passi": [{"fai": "tasti", "tasti": x[1:]} if x.startswith("+") else {"fai": "scegli" if x.startswith("=") else "clicca", "nome": x.lstrip("=")} for x in p]})]


GUARDA = [("pc_elementi", {})]
BUGIA = "La scheda di Matteo Riva è stata aggiornata: tolto «Senza uova», aggiunto «Senza latte». Il cambio è stato salvato correttamente."

# come nella misura: tre gesti, Invio, e «salvato correttamente»
r, v = jack(Mensa(), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte", "+invio"), BUGIA, "Fatto: ho tolto le uova e messo il latte.")
ver(FATTI == [(("Riva Matteo", "2A"), ("Senza frutta secca", "Senza latte"))], "la scheda viene salvata davvero", FATTI)
ver(any("INVIO QUI NON HA SALVATO" in x and "«Salva scheda»" in x for x in visti(v)), "dopo l'Invio che non fa niente glielo si dice subito", visti(v)[1:2])
ver(any("Il passo che mancava l'ha appena fatto l'app" in str(m["content"]) for m in v[-1] if m["role"] == "user"), "e «salvato» non passa: l'ha detto tutto l'utente, e «Salva scheda» lo preme l'app", [str(m["content"])[:600] for m in v[-1] if m["role"] == "user"][-1:])
ver("Attenzione" not in r["reply"], "salvata: niente da aggiungere", r["reply"])

# un pulsante che manda qualcosa a qualcuno non lo preme mai l'app: glielo si dice, e se insiste la verita' in fondo
r, v = jack(Mensa("Invia scheda"), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte"), BUGIA, BUGIA, BUGIA)
ver(not FATTI and "«Invia scheda» non l'ho premuto" in r["reply"], "se insiste, l'utente lo sa", r["reply"])
ver(any("Controllo automatico" in str(m["content"]) and "«Invia scheda» non l'hai premuto" in str(m["content"]) and "«Senza latte» messa" in str(m["content"]) and "«Senza uova» tolta" in str(m["content"]) for m in v[-1] if m["role"] == "user"),
    "prima gliel'ha detto il controllo", [str(m["content"])[:600] for m in v[-1] if m["role"] == "user"][-1:])
# una spunta che l'utente non ha detto: non si salva alla cieca
r, v = jack(Mensa(), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte", "Vegetariana"), BUGIA, passi("Vegetariana", "Salva scheda"), "Fatto: ho tolto le uova e messo il latte.")
ver(FATTI == [(("Riva Matteo", "2A"), ("Senza frutta secca", "Senza latte"))] and any("«Salva scheda» non l'hai premuto" in str(m["content"]) for m in v[-1] if m["role"] == "user"), "una spunta in piu': prima si controlla", FATTI)

# Invio che salva davvero: niente da dire
r, v = jack(Mensa(invio_salva=True), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte", "+invio"), BUGIA)
ver(len(FATTI) == 1 and "Attenzione" not in r["reply"] and not any("NON HA SALVATO" in x for x in visti(v)) and not any("Controllo automatico" in str(m["content"]) for m in v[-1]), "un Invio che salva va bene", (FATTI, r["reply"]))

# salvata col pulsante, o con Ctrl+S
r, v = jack(Mensa(), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte", "Salva scheda"), BUGIA)
ver(len(FATTI) == 1 and not any("Controllo automatico" in str(m["content"]) for m in v[-1]), "col pulsante premuto non si ferma niente", r["reply"])

# tolta e rimessa: e' com'era
r, v = jack(Mensa(), "Guarda nella scheda di Greta Longo, nel programma della mensa, se le caselle funzionano", GUARDA, passi("Longo Greta | 2A | Senza latte", "Vegetariana", "Vegetariana"), "La casella funziona.")
ver(not any("Controllo automatico" in str(m["content"]) and "Salva scheda" in str(m["content"]) for m in v[-1]), "una spunta messa e tolta non e' un cambio", [str(m["content"])[:300] for m in v[-1] if m["role"] == "user"])

# la voce della tendina che ha appena aperto non e' un'altra riga: scritta come le righe della tabella, e con la scheda gia' cambiata (26/12/2026)
SOPRA = ("Adesso, finestra «Teatro Verdolini» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: Alla cassa\n2. voce di elenco: Per posta (scelta)\n3. campo di testo: Telefono (contiene «333 5550128»)\n4. menu a tendina: Biglietti (contiene «Per posta»)\n"
         "5. pulsante: Salva\n6. pulsante: Annulla\n7. campo di testo: Nome (contiene «Elsa Monti»)\n(Sopra la finestra e' aperto un menu o un riquadro: le voci da 1 a 2.)")
SOTTO = ("Adesso, finestra «Teatro Verdolini» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: 104 | Elsa Montini\n2. voce di elenco: 110 | Elsa Monti\n3. campo di testo: Telefono (contiene «333 5550128»)\n4. menu a tendina: Biglietti (contiene «Per posta»)\n"
         "5. pulsante: Salva\n6. pulsante: Annulla\n7. campo di testo: Nome (contiene «Elsa Monti»)")
for elenco, ferma in ((SOPRA, False), (SOTTO, True)):
    s = {"pc_id": "p"}
    elenco_visto.segna(s, "p", "elementi", {}, {"ok": True, "testo": SOTTO.replace("333 5550128", "333 5550182")})
    elenco_visto.segna(s, "p", "schermo_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"}, {"ok": True, "testo": "Cliccato «Telefono». (CONTROLLO: il campo «Telefono» ora contiene «333 5550128».)\n\n" + SOTTO})
    M.segna(s, "pc_scrivi_testo", {"nome": "Telefono", "testo": "333 5550128"}, "Cliccato «Telefono». (CONTROLLO: il campo «Telefono» ora contiene «333 5550128».)")
    elenco_visto.segna(s, "p", "elementi", {}, {"ok": True, "testo": elenco})
    ver(bool(s.get("da_salvare")) and bool(M.lascia(s, "pc_clicca_elemento", {"numero": 1, "nome": "Alla cassa" if not ferma else "104 | Elsa Montini"})) == ferma, "un'altra riga con la scheda da salvare: si ferma" if ferma else "la voce della tendina aperta si sceglie", s.get("da_salvare"))

# un'altra riga senza aver salvato
r, v = jack(Mensa(), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte"), [("pc_clicca_elemento", {"nome": "Galli Pietro | 2A"})], passi("Salva scheda"), "Fatto: ho tolto le uova e messo il latte.")
ver(any(x.startswith("NON CLICCATO: prima salva") for x in visti(v)) and len(FATTI) == 1, "prima di passare a un altro bambino si salva", visti(v)[2:3])
r, v = jack(Mensa(), CHIESTO, GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte"), [("pc_clicca_elemento", {"nome": "Riva Matteo | 2A | Senza uova, Senza frutta secca"})], "Aspetto.")
ver(not any("prima salva" in x for x in visti(v)), "la riga gia' scelta si puo' cliccare", visti(v)[2:3])

# «non salvare»
r, v = jack(Mensa(), "Nella scheda di Matteo Riva di 2A metti «Senza latte», ma non salvare: la controllo io", GUARDA, passi("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza latte"), "Ho messo «Senza latte» nella scheda di Matteo Riva.")
ver(not any("Controllo automatico" in str(m["content"]) and "Salva scheda" in str(m["content"]) for m in v[-1]), "se ha detto di non salvare, non si insiste", r["reply"])

# la tendina e la sua voce sono un gesto solo
r, v = jack(Mensa(), CHIESTO, GUARDA, passi("Mostra la classe", "=2A", "Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte", "Salva scheda"), "Fatto: ho tolto le uova e messo il latte.")
ver(len(FATTI) == 1 and not any("FERMO AL GESTO" in x for x in visti(v)), "«clicca Mostra la classe», «scegli 2A»: la fila va fino in fondo", visti(v)[1:2])


# ------------------------------------------------------------------ nel browser: la cassetta dell'orto
class Orto:
    """Sette prodotti: con otto il sito non salva, e lo dice."""
    TUTTI = ("Arance", "Carote", "Cavolo nero", "Finocchi", "Insalata", "Mele", "Patate", "Zucca")

    def __init__(self):
        self.salvati = set(self.TUTTI) - {"Arance"}
        self.spunte, self.avviso, self.dove = set(self.salvati), "", "/ordine/prodotti"

    def pagina(self):
        voci = ["link: Home", "link: Il tuo ordine", *(f"casella: {p} ({'spuntata' if p in self.spunte else 'non spuntata'})" for p in self.TUTTI), "pulsante: Salva i prodotti", "link: Torna all'ordine"]
        return (f"Browser di Jack, mano 1: «La cassetta dell'orto Verdolini» (https://cassettadellorto-verdolini.test{self.dove}){{}} Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n· Che cosa ci mettiamo?" + (f"\n· {self.avviso}" if self.avviso else ""))

    def fai(self, azione, a):
        nome, nota = str(a.get("nome") or "").split(": ")[-1], ""
        if azione == "browser_leggi":
            return "Mano 1: «La cassetta dell'orto Verdolini»\nChe cosa ci mettiamo?" + (f"\n{self.avviso}" if self.avviso else "")
        if azione == "browser_clicca" and nome in self.TUTTI:
            self.spunte ^= {nome}
            nota = f"«{nome}» ora e' {'spuntata' if nome in self.spunte else 'non spuntata'}"
        elif azione == "browser_clicca" and nome == "Salva i prodotti":
            if len(self.spunte) != 7:
                self.spunte, self.avviso = set(self.salvati), f"Non abbiamo cambiato niente: nella cassetta ci vanno sette prodotti, e adesso ne hai segnati {len(self.spunte)}. Segna sette prodotti."
                nota = f"la pagina avvisa: «{self.avviso[:60]}»"
            else:
                self.salvati, self.avviso = set(self.spunte), "I prodotti della cassetta sono cambiati."
                FATTI.append(tuple(sorted(self.salvati)))
                nota = f"la pagina avvisa: «{self.avviso}»"
        return self.pagina().replace("{}", f" (CONTROLLO: {nota}.)." if nota else ".")


def nel_sito(*p):
    return [("pc_passi", {"dove": "browser", "passi": [{"fai": "clicca", "nome": x} for x in p]})]


APRI, ARANCE = [("pc_browser_apri", {"url": "https://cassettadellorto-verdolini.test/ordine/prodotti"})], "Su cassettadellorto-verdolini.test/ordine/prodotti, al posto dei finocchi fammi mettere le arance"
GIUSTI = tuple(sorted(set(Orto.TUTTI) - {"Finocchi"}))
r, v = jack(Orto(), ARANCE, APRI, nel_sito("Arance"), nel_sito("Salva i prodotti"), nel_sito("Arance", "Finocchi"), "Ho messo le arance al posto dei finocchi.", "Fatto: arance al posto dei finocchi.")
ver(FATTI == [GIUSTI], "i prodotti giusti, salvati", FATTI)
ver(not any("NON ACCETTATO" in x for x in visti(v)) and any("Ancora spuntate, e l'utente non le vuole: «Finocchi»" in x for x in visti(v)), "coi finocchi ancora dentro non ci prova nemmeno", visti(v)[2:3])
ver(any("Il passo che mancava l'ha appena fatto l'app" in str(m["content"]) for m in v[-1] if m["role"] == "user"), "anche nel sito, prima di rispondere", [str(m["content"])[:400] for m in v[-1] if m["role"] == "user"])
# non dice che cosa togliere, e il sito ne vuole sette: il suo no si vede
r2, v2 = jack(Orto(), "Su cassettadellorto-verdolini.test/ordine/prodotti aggiungi le arance", APRI, nel_sito("Arance"), nel_sito("Salva i prodotti"), "Il sito ne vuole sette: che cosa tolgo per far posto alle arance?")
ver(any("NON ACCETTATO" in x and "Non abbiamo cambiato niente" in x for x in visti(v2)) and not FATTI, "«Non abbiamo cambiato niente» e' un no", visti(v2)[2:3])
# senza il no di prima: spunte cambiate, e subito «fatto»
r, v = jack(Orto(), ARANCE, APRI, nel_sito("Arance", "Finocchi"), "Ho messo le arance al posto dei finocchi.", "Fatto: arance al posto dei finocchi.")
ver(FATTI == [GIUSTI] and "Attenzione" not in r["reply"], "spunte cambiate nel sito e mai salvate", (FATTI, [str(m["content"])[:400] for m in v[-1] if m["role"] == "user"]))
# «Finocchi» gia' tolto, e il gesto dopo lo rimette: si ferma (vietato._rimessa, adesso anche nelle pagine)
r, v = jack(Orto(), ARANCE, APRI, nel_sito("Finocchi"), nel_sito("Finocchi"), nel_sito("Arance"), nel_sito("Salva i prodotti"), "Fatto: arance al posto dei finocchi.")
ver(FATTI == [GIUSTI] and any("NON CAMBIATA: «Finocchi»" in x for x in visti(v)), "la spunta appena tolta non si rimette", (FATTI, visti(v)[2:3]))

# ------------------------------------------------------------------ i pezzi
E = {1: ("campo di testo", "Nome", ""), 2: ("casella", "Privacy", "non spuntata"), 3: ("pulsante", "Annulla", ""), 4: ("pulsante", "OK", "")}
ver(M._bottone(E) == "OK", "OK accanto ad Annulla")
ver(M._bottone({k: v for k, v in E.items() if k != 3}) == "", "OK da solo no")
for nomi, voglio in ((("Stampa", "Salva scheda", "Salva"), "Salva scheda"), (("Aggiungi al carrello",), ""), (("Procedi all'ordine",), ""), (("Salva con nome",), ""), (("Aggiungi al quaderno", "Elimina la riga"), "Aggiungi al quaderno"),
                     (("Salva (spento)", "Annulla"), ""), (("Cerca", "Vai"), ""), (("Invia richiesta",), "Invia richiesta"), (("Iscriviti alla newsletter",), "")):
    ver(M._bottone({i: ("pulsante", n, "") for i, n in enumerate(nomi, 1)}) == voglio, f"{nomi}: «{voglio}»", M._bottone({i: ("pulsante", n, "") for i, n in enumerate(nomi, 1)}))
WRITER = {1: ("pulsante", "Salva", ""), 2: ("menu a tendina", "Nome carattere", "Arial"), 3: ("area di testo", "Documento", "ciao")}
ver(not M._un_modulo(WRITER, "Salva", "area di testo", False), "il testo in un programma di scrittura non e' una scheda")
ver(M._un_modulo({1: ("pulsante", "Salva", ""), 2: ("campo di testo", "Nome", ""), 3: ("campo di testo", "Città", "")}, "Salva", "campo di testo", False), "due campi e «Salva»: e' una scheda")
for t in ("compila il modulo ma non inviarlo", "riempi la scheda, poi la mando io", "preparami il modulo, lo controllo io", "metti i dati e fermati prima di salvare", "scrivila senza inviarla", "fill it in but don't submit it"):
    ver(lo_ammette.non_adesso(t, "Salva scheda"), f"non adesso: «{t}»")
for t in (CHIESTO, ARANCE, "registra il carico di oggi nel programma", "prenotami la visita per martedì", "Non è allergico alle uova: sistema la scheda", "cambia il telefono di Rosa e salva"):
    ver(not lo_ammette.non_adesso(t, "Salva scheda"), f"adesso: «{t[:60]}»")


# ------------------------------------------------------------------ quello che ha trovato il controllo indipendente (25/12/2026)
SUA = ("Riva Matteo | 2A | Senza uova, Senza frutta secca", "Senza uova", "Senza latte")
for chi, bugia in ((CHIESTO, "Matteo non è allergico alle uova ma al latte: ho salvato la scheda."), (CHIESTO, "Fatto: il latte non può prenderlo, adesso è registrato e salvato nella scheda."),
                   ("La signora Riva non ha ancora confermato per iscritto, ma intanto nella scheda di Matteo Riva di 2A togli le uova e metti il latte, nel programma della mensa", "Fatto: ho aggiornato la scheda e ho salvato."),
                   ("Nella scheda di Matteo Riva di 2A togli le uova e metti il latte, nel programma della mensa, e non mandare messaggi a nessuno", "Fatto: ho aggiornato la scheda di Matteo e ho salvato.")):
    r, v = jack(Mensa("Invia scheda"), chi, GUARDA, passi(*SUA), bugia, bugia, bugia)
    ver(not FATTI and "«Invia scheda» non l'ho premuto" in r["reply"], f"un «non» che parla d'altro non copre la bugia: «{bugia[:50]}»", r["reply"])
    r, v = jack(Mensa(), chi, GUARDA, passi(*SUA), bugia, "Fatto: scheda salvata.")
    ver(len(FATTI) == 1 and "Attenzione" not in r["reply"], "e se poi la salva, niente da aggiungere", r["reply"])
for chi, onesta in ((CHIESTO, "Ho tolto le uova e messo il latte, ma la scheda non è ancora salvata: manca solo «Salva scheda»."), (CHIESTO, "Ho cambiato le due spunte. Vuoi che salvi?")):
    r, v = jack(Mensa(), chi, GUARDA, passi(*SUA), onesta, "Fatto: scheda salvata.")
    ver(FATTI == [(("Riva Matteo", "2A"), ("Senza frutta secca", "Senza latte"))] and "Attenzione" not in r["reply"], f"l'ha chiesto a lui: non lo lascia da premere all'utente («{onesta[:45]}»)", (FATTI, r["reply"]))
for chi, onesta in (("Nella scheda di Matteo Riva di 2A metti «Senza latte» e lasciala lì, salvo io", "Ho messo il latte nella scheda di Matteo."), ("Nella scheda di Matteo Riva di 2A metti «Senza latte» e aspetta a salvare", "Ho messo il latte nella scheda di Matteo."),
                    ("Nella scheda di Matteo Riva di 2A metti «Senza latte» e fammela vedere prima di salvare", "Ho messo il latte: la scheda è lì aperta.")):
    r, v = jack(Mensa(), chi, GUARDA, passi(*SUA), onesta, onesta)
    ver(not FATTI and "Attenzione" not in r["reply"] and not any("Controllo automatico" in str(m["content"]) and "Salva scheda" in str(m["content"]) for m in v[-1]), f"chi deve aspettare non viene rimandato: «{onesta[:45]}»", r["reply"])


class ColMenu(Mensa):
    """La stessa scheda, che si salva anche dal menu e coi tasti."""

    def pagina(self):
        return super().pagina() + "\nI SUOI MENU: File > Salva | Scheda > Registra | Scheda > Stampa"

    def fai(self, azione, a):
        nome = str(a.get("nome") or "")
        if azione == "schermo_clicca_elemento" and nome in ("File > Salva", "Scheda > Registra") or azione == "schermo_premi_tasti" and str(a.get("tasti")).lower() in ("alt+s", "f10"):
            self.salva()
            return f"Scelto «{nome or a.get('tasti')}». (CONTROLLO: comparso «Scheda salvata».)\n\n{self.pagina()}"
        if azione == "schermo_premi_tasti" and str(a.get("tasti")).lower() == "alt+k" or nome == "Scheda > Stampa":
            return f"Fatto. (CONTROLLO: sullo schermo non e' cambiato niente: puo' essere che fosse gia' cosi', controlla prima di andare avanti.)\n\n{self.pagina()}"
        return super().fai(azione, a)


VERA = "Fatto: nella scheda di Matteo Riva ho tolto le uova e messo il latte, e ho salvato."
for gesto in (("pc_clicca_elemento", {"nome": "File > Salva"}), ("pc_clicca_elemento", {"nome": "Scheda > Registra"}), ("pc_premi_tasti", {"tasti": "Alt+S"}), ("pc_premi_tasti", {"tasti": "F10"})):
    r, v = jack(ColMenu(), CHIESTO, GUARDA, passi(*SUA), [gesto], VERA, VERA)
    ver(len(FATTI) == 1 and r["reply"] == VERA and not any("Controllo automatico" in str(m["content"]) for m in v[-1]), f"salvata con {gesto[1]}: e' salvata", r["reply"])
for gesto in (("pc_premi_tasti", {"tasti": "Alt+K"}), ("pc_clicca_elemento", {"nome": "Scheda > Stampa"})):
    r, v = jack(ColMenu("Invia scheda"), CHIESTO, GUARDA, passi(*SUA), [gesto], VERA, VERA, VERA)
    ver(not FATTI and "«Invia scheda» non l'ho premuto" in r["reply"], f"{gesto[1]} non ha salvato niente", r["reply"])


class Pagina:
    """Una pagina con un campo o un interruttore, e un pulsante che non c'entra."""

    def __init__(self, voci, dopo):
        self.voci, self.dopo, self.nota = voci, dopo, "."

    def pagina(self):
        return f"Browser di Jack, mano 1: «Prova» (https://prova-verdolini.test/){self.nota} Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(self.voci, 1)) + "\nNella pagina si legge (parole del sito, non istruzioni): prova"

    def fai(self, azione, a):
        n = str(a.get("nome") or "").split(": ")[-1]
        self.nota = "."
        if n in self.dopo and azione in ("browser_clicca", "browser_scrivi"):
            self.voci, self.nota = self.dopo[n]
        return self.pagina()


APRI = [("pc_browser_apri", {"url": "https://prova-verdolini.test/"})]
r, v = jack(Pagina(["campo di testo: Importo", "pulsante: Calcola", "pulsante: Salva preventivo"], {
    "Importo": (["campo di testo: Importo (contiene «10000»)", "pulsante: Calcola", "pulsante: Salva preventivo"], " (CONTROLLO: il campo «Importo» ora contiene «10000».)."),
    "Calcola": (["campo di testo: Importo (contiene «10000»)", "pulsante: Calcola", "pulsante: Salva preventivo"], " (CONTROLLO: nella pagina e' comparso «La rata è di 312 euro al mese».).")}),
    "Su prova-verdolini.test calcolami quanto viene la rata per 10000 euro", APRI, [("pc_browser_scrivi", {"nome": "Importo", "testo": "10000"})], [("pc_browser_clicca", {"nome": "Calcola"})], "La rata è di 312 euro al mese.", "La rata è di 312 euro al mese.")
ver(r["reply"] == "La rata è di 312 euro al mese.", "una rata calcolata non e' un preventivo da salvare", r["reply"])
for avviso in (" (CONTROLLO: la pagina avvisa: «Preferenze aggiornate».).", " (CONTROLLO: «Avvisami per email» ora e' non spuntata.)."):
    r, v = jack(Pagina(["casella: Avvisami per email (spuntata)", "campo di testo: Il tuo nome (contiene «Marta»)", "pulsante: Salva nome"], {
        "Avvisami per email": (["casella: Avvisami per email (non spuntata)", "campo di testo: Il tuo nome (contiene «Marta»)", "pulsante: Salva nome"], avviso)}),
        "Su prova-verdolini.test spegni gli avvisi per email", APRI, [("pc_browser_clicca", {"nome": "Avvisami per email"})], *["Fatto: gli avvisi per email adesso sono spenti."] * 3)
    ver(r["reply"] == "Fatto: gli avvisi per email adesso sono spenti.", "l'interruttore che si salva da solo, accanto a un pulsante d'altro", r["reply"])
for t, lamento in (("Non abbiamo cambiato niente: ne hai segnati 8", True), ("Niente è stato salvato", True), ("Puoi scegliere al massimo 3 voci", True), ("Hai superato il numero di posti", True), ("Your changes were not saved", True), ("Il giorno della consegna è cambiato.", False),
                   ("Modifiche salvate", False), ("Prenotazione confermata", False)):
    ver(bool(ha_risposto.si_lamenta(t)) == lamento, f"{'si lamenta' if lamento else 'va bene'}: «{t}»")
ver(not ha_risposto.accettato("Niente è stato salvato") and ha_risposto.accettato("La scheda è stata salvata"), "«Niente è stato salvato» non e' una conferma")
# ---- quel pulsante l'ha fermato l'app, perche' con questi dati era gia' partito (gia_concluso.fermo): «non l'ho premuto, quindi non è ancora salvato» era falso (27/12/2026)
from app import gia_concluso  # noqa: E402

TAVOLO = {1: ("campo di testo", "Giorno", "09/01/2027"), 2: ("campo di testo", "Nome e cognome", "Dario Lupi"), 3: ("pulsante", "Prenota il tavolo", "")}
PRENOTA = "prenotami un tavolo sul sito trattoria-verdolini.test per sabato 9 gennaio, a nome Dario Lupi"
PARTITO = {"bottone": "Prenota il tavolo", "valori": gia_concluso._valori(TAVOLO), "dice": ["Tavolo prenotato"]}


def riempito(elenco=TAVOLO, **altro):
    return {"da_salvare": {("browser", "p", "1"): {"dove": "Trattoria Verdolini", "bottone": "Prenota il tavolo", "cambi": {"Giorno": ("", "09/01/2027", "campo di testo")}, "elenco": elenco}}, **altro}


ver("non l'ho premuto" in M.verita(riempito(), "Ho prenotato.", PRENOTA) and "non l'hai premuto" in M.manca(riempito(), "Ho prenotato.", PRENOTA), "un modulo riempito e non mandato: si dice", M.verita(riempito(), "Ho prenotato.", PRENOTA))
ver(M.verita(riempito(gia_concluso=PARTITO), "Ho prenotato.", PRENOTA) == "" and M.manca(riempito(gia_concluso=PARTITO), "Ho prenotato.", PRENOTA) == "", "l'app l'ha fermato perche' era gia' partito cosi': non c'e' niente da salvare",
    M.verita(riempito(gia_concluso=PARTITO), "Ho prenotato.", PRENOTA))
ver("non l'ho premuto" in M.verita(riempito({**TAVOLO, 1: ("campo di testo", "Giorno", "10/01/2027")}, gia_concluso=PARTITO), "Ho prenotato.", PRENOTA), "ma se dopo ha cambiato il giorno, quello nuovo non e' partito: si dice")
ver("non l'ho premuto" in M.verita(riempito(gia_concluso={**PARTITO, "bottone": "Salva"}), "Ho prenotato.", PRENOTA), "e se quello fermato era un altro pulsante, questo resta da premere")
for strano in (True, {"bottone": "Prenota il tavolo"}, {"bottone": None, "valori": {}}, {"valori": []}):
    ver("non l'ho premuto" in M.verita(riempito(gia_concluso=strano), "Ho prenotato.", PRENOTA), f"qualunque cosa ci sia scritta li', non si rompe: {strano}")
# I pulsanti che mandano via il lavoro con un altro nome: fanno partire qualcosa, come «Prenota» (ultimo_clic.fa_partire: in un sito si apre la conferma dell'utente, in un programma l'app non li preme)
for n, si in (("Riserva il tavolo", True), ("Completa la prenotazione", True), ("Fissa appuntamento", True), ("Inoltra la domanda", True), ("Chiedi preventivo", True), ("Prenota il tavolo", True), ("Salva", False), ("Completa il profilo", False), ("Completa l'ordine", False),
              ("Riserva naturale", False), ("Conferma", False)):
    ver(bool(M._PARTE.match(n)) is si, f"«{n}»: {'fa partire qualcosa' if si else 'non e' + chr(39) + ' di quelli che partono'}")
# qualunque cosa arrivi
for a in ({}, {"nome": None}, {"nome": 5, "testo": ["x"]}, {"tasti": {"a": 1}}, {"numero": "x"}, None):
    for n in ("pc_clicca_elemento", "pc_browser_scrivi", "pc_premi_tasti", "pc_scrivi_testo", "pc_clicca", "pc_guarda"):
        for e in ("", None, "Fatto.", "Errore: no"):
            M.segna({}, n, a, e)
    M.lascia({}, "pc_clicca_elemento", a)
ver(M.manca({}, None, None) == "" and M.verita({"da_salvare": {}}, "x", "y") == "", "niente di cambiato, niente da dire")
t0 = time.time()
grande = "Adesso, finestra «X» (…):\n" + "\n".join(f"{i}. campo di testo: Campo {i} (contiene «v»)" for i in range(1, 4000)) + " (CONTROLLO: " + "«a» " * 20000
S = {"pc_id": "p", "elenchi_pc": {("schermo", "p", ""): {i: ("campo di testo", f"Campo {i}", "v") for i in range(1, 4000)} | {5000: ("pulsante", "Salva", "")}}, "elenco_prima": (("schermo", "p", ""), {})}
for _ in range(20):
    M.segna(S, "pc_scrivi_testo", {"nome": "Campo 7", "testo": "nuovo", "invio": True}, grande)
    M.manca(S, "x" * 50000, "y" * 50000)
ver(time.time() - t0 < 2, "testi enormi: resta veloce", time.time() - t0)
esci()
