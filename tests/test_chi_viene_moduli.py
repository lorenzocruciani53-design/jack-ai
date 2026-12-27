"""Chi viene, nel modulo di un sito finto (app/chi_viene.py, modulo_a_posto.py, 26/12/2026): il treno storico, come nel lavoro vero. AI finta: scrive i numeri sbagliati che ha scritto quella vera."""
import re
import time

from richiesta_intera import esci, jack
from richiesta_intera import ver as _ver

from app import fine_lavoro, note_tradotte, pc_pagina, quanti_nel_modulo as Q, tappe


def ver(nome, bene, extra=""):
    _ver(bene, nome, extra)


CHIESTO = ("mi prenoti il treno storico di pasquetta? il sito è trenostorico-verdolini.test. quello della mattina, saliamo a Borgo Nuovo. siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni. "
           "il nome è Dario Lupi, 333 5550142. le novità non mandarmele, per carità")
CORSE = ["lunedì 29 marzo 2027 (Pasquetta), mattina, ore 9:10", "lunedì 29 marzo 2027 (Pasquetta), pomeriggio, ore 14:40"]
ETA = "Età dei ragazzi, separate da una virgola"
BIGLIETTI = ["Biglietti", "Bambini fino a 3 anni: gratis, in braccio, non si prenotano.", "Ragazzi da 4 a 12 anni: 8 euro.", "Dai 13 anni in su: adulti, 16 euro.", "Si paga in stazione."]


class Treno:
    """Il modulo guarda i dati solo quando arrivano, e se qualcosa non va lo rimanda indietro."""
    CASA, TITOLO = "https://trenostorico-verdolini.test", "Treno Storico Verdolini"
    link = {"Home": "/", "Orari e fermate": "/orari", "Biglietti": "/biglietti", "Prenota": "/prenota"}
    campi = [("menu a tendina", "Treno"), ("menu a tendina", "Dove salite"), ("campo di testo", "Adulti"), ("campo di testo", "Ragazzi"), ("campo di testo", ETA), ("campo di testo", "Nome e cognome"), ("campo di testo", "Telefono"),
             ("casella", "Mandatemi le novità del treno storico"), ("pulsante", "Prenota i posti")]
    scelte = {"Treno": ["Scegli", *CORSE], "Dove salite": ["Scegli", "Verdolini Centrale", "Borgo Vecchio", "Borgo Nuovo"]}
    all_inizio: dict = {}
    pagine = {"/biglietti": BIGLIETTI, "/orari": ["Orari e fermate", "Borgo Nuovo | 9:31"], "/": ["In carrozza, come cent'anni fa"]}
    rotti: tuple = ()   # campi dove non si riesce a scrivere piu' di una volta

    def __init__(self):
        self.dove, self.dentro, self.spunta, self.sbagli, self.partite, self.premuto, self.gesti, self.scritti = "/", {}, True, [], [], 0, [], []

    def voci(self):
        fuori = [("link", n, "") for n in self.link]
        if self.dove == "/prenota":
            for t, n in self.campi:
                c = self.dentro.get(n, "Scegli" if t == "menu a tendina" else "")
                fuori.append((t, n, ("(spuntata)" if self.spunta else "(non spuntata)") if t == "casella" else (f"(contiene «{c}»)" if c else "") + (f" (si sceglie tra: {', '.join(f'«{v}»' if ',' in v else v for v in self.scelte[n])})" if t == "menu a tendina" else "")))
        return fuori

    def righe(self):
        if self.dove == "/fatto":
            d = self.partite[-1]
            return ["Posti prenotati", "Prenotazione TS-417", *(f"{n}: {d[n]}" for n in ("Adulti", "Ragazzi", "Persone") if d.get(n))]
        return [*self.sbagli, "Prenota i posti", "I posti si pagano in stazione.", *(n for _t, n in self.campi)] if self.dove == "/prenota" else self.pagine.get(self.dove, ["Pagina non trovata"])

    def pagina(self, nota=""):
        return (f"Browser di Jack, mano 1: «{self.TITOLO}» ({self.CASA}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in self.righe()))

    def controlla(self):
        d, e = self.dentro, []
        eta = [int(x) for x in re.findall(r"\d+", d.get(ETA, ""))]
        if d.get("Treno", "Scegli") == "Scegli":
            e.append("Scegli il treno.")
        if not re.fullmatch(r"[1-9]", d.get("Adulti", "")):
            e.append("Scrivi quanti adulti siete, con una cifra.")
        if any(x > 12 for x in eta):
            e.append("Chi ha 13 anni o più viaggia come adulto: va contato fra gli adulti.")
        elif any(x < 4 for x in eta):
            e.append("I bambini fino a 3 anni viaggiano in braccio: non vanno contati.")
        elif int(d.get("Ragazzi") or 0) != len(eta):
            e.append(f"I ragazzi sono {d.get('Ragazzi') or 0}, ma le età scritte sono {len(eta)}." if eta else "Scrivi l'età di ogni ragazzo.")
        return e and ["I posti non sono ancora prenotati. Correggi quello che è segnato in rosso e manda di nuovo il modulo.", *e]

    def fai(self, azione, a):
        self.gesti.append((azione, str(a.get("nome") or a.get("url") or "")))
        if azione == "browser_apri":
            self.vai("/" + str(a.get("url") or "").split(".test")[-1].strip("/"))
            return self.pagina()
        if azione == "browser_leggi":
            return f"Mano 1: «{self.TITOLO}» ({self.CASA}{self.dove})\n" + "\n".join(self.righe())
        voci, nome = self.voci(), pc_pagina.corto(pc_pagina.nome_pulito(str(a.get("nome") or "").split(": ", 1)[-1]))
        quale = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not nome or pc_pagina.corto(v[1]) == nome)), None) or next((v for v in reversed(voci) if nome and pc_pagina.corto(v[1]) == nome), None)
        if azione in ("browser_scrivi", "browser_clicca") and not quale:
            return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
        if azione == "browser_scrivi":
            if quale[0] == "menu a tendina" and a["testo"] not in self.scelte[quale[1]]:
                return f"Errore: in «{quale[1]}» non c'è «{a['testo']}»."
            if quale[1] in self.rotti and quale[1] in self.dentro:
                return f"Errore: in «{quale[1]}» non sono riuscito a scrivere."
            self.dentro[quale[1]] = a["testo"]
            self.scritti.append((quale[1], a["testo"]))
            return self.pagina(f" (CONTROLLO: il campo «{quale[1]}» ora contiene «{a['testo']}».)")
        if azione == "browser_clicca":
            if quale[0] == "link":
                self.vai(self.link[quale[1]])
                return self.pagina(f" (CONTROLLO: adesso sei su «{self.TITOLO}» ({self.CASA}{self.dove}).)")
            if quale[0] == "casella":
                self.spunta = not self.spunta if a.get("acceso") is None else bool(a["acceso"])
                return self.pagina(f" (CONTROLLO: «{quale[1]}» ora e' {'spuntata' if self.spunta else 'non spuntata'}.)")
            if quale[0] == "pulsante":
                self.premuto += 1
                self.sbagli = self.controlla()
                if self.sbagli:
                    return self.pagina(f" (CONTROLLO: la pagina avvisa: «{self.sbagli[0][:80]}».)")
                self.partite.append(dict(self.dentro))
                self.dove = "/fatto"
                return self.pagina(f" (CONTROLLO: adesso sei su «{self.TITOLO}» ({self.CASA}/fatto).)")
        return self.pagina()

    def vai(self, dove):
        self.dove, self.sbagli = dove, []
        if dove == "/prenota":
            self.dentro, self.spunta = dict(self.all_inizio), True

    def chi(self):
        """Come sono partite le prenotazioni: [(adulti, ragazzi, eta')]."""
        return [(d.get("Adulti"), d.get("Ragazzi"), d.get(ETA, "").replace(" ", "")) for d in self.partite]


S = lambda nome, testo: ("pc_browser_scrivi", {"mano": 1, "nome": nome, "testo": testo})  # noqa: E731
C = lambda nome: ("pc_browser_clicca", {"mano": 1, "nome": nome})  # noqa: E731
APRE = [("pc_browser_apri", {"mano": 1, "url": "https://trenostorico-verdolini.test/"})]
PRENOTA, PREME = [C("Prenota")], [C("Prenota i posti")]
DATI = [S("Treno", CORSE[0]), S("Dove salite", "Borgo Nuovo"), S("Nome e cognome", "Dario Lupi"), S("Telefono", "+39 333 5550142")]
NOVITA = ("pc_browser_clicca", {"mano": 1, "nome": "Mandatemi le novità del treno storico", "acceso": False})
NUMERI = lambda adulti, ragazzi, eta: [S("Adulti", adulti), S("Ragazzi", ragazzi), S(ETA, eta)]  # noqa: E731
TUTTO = lambda *numeri: [*DATI[:2], *NUMERI(*numeri), *DATI[2:], NOVITA]  # noqa: E731   nell'ordine della macchina w6


def prova(*mosse, chiesto=CHIESTO, sito=None, prima=()):
    s = sito or Treno()
    r, volte = jack(s, chiesto, *mosse, prima=prima)
    if s.chi() == [("3", "1", "9")]:
        ver("partito giusto: niente nota in fondo", "Attenzione: nel modulo" not in str(r), str(r)[-400:])
    # ogni risposta com'era quando l'AI l'ha vista la prima volta: dopo, quelle vecchie si accorciano
    return s, str(r), "\n".join(dict.fromkeys(str(m["content"]) for giro in volte for m in giro if m["role"] == "tool"))


# ---- il lavoro vero: 3 adulti e 2 ragazzi, e poi 4 e 1
for nome, numeri in (("3 e 2, con le eta' 9 e 13", ("3", "2", "9,13")), ("4 e 1", ("4", "1", "9")), ("4 e 2", ("4", "2", "9,13")), ("2 e 2", ("2", "2", "9,13")), ("3 e 1, ma con tutte e due le eta' (cosi' un'AI vera, con la nota davanti)", ("3", "1", "9,13")), ("gia' giusti", ("3", "1", "9"))):
    s, r, detto = prova(APRE, PRENOTA, TUTTO(*numeri), PREME, "Fatto, i posti sono prenotati.")
    ver(f"l'AI scrive {nome}: parte per tre adulti e un ragazzo di 9 anni, al primo colpo", s.chi() == [("3", "1", "9")] and s.premuto == 1, (s.chi(), s.premuto, s.sbagli, detto[-900:]))
    ver(f"   e in fondo non c'e' niente da avvisare ({nome})", "Attenzione" not in r, r[-300:])
s, r, detto = prova(APRE, PRENOTA, TUTTO("3", "2", "9,13"), PREME, "Fatto.")
ver("la pagina coi prezzi l'ha guardata l'app, una volta sola, prima di scrivere", [g for g in s.gesti if g[1] == "Biglietti"] == [("browser_clicca", "Biglietti")] and s.scritti and "Ragazzi da 4 a 12 anni" in detto, (s.gesti, detto[:1500]))
ver("e all'AI dice i numeri gia' contati", re.search(r"«3» in «Adulti», «1» in «Ragazzi», «9» in «Età dei ragazzi", detto), detto[:2500])

# ---- un sito senza la pagina dei prezzi: la regola la dice il rifiuto
class SenzaPrezzi(Treno):
    link = {"Home": "/", "Prenota": "/prenota"}


for numeri in (("3", "2", "9,13"), ("4", "1", "9"), ("4", "2", "9,13")):
    s, r, detto = prova(APRE, PRENOTA, TUTTO(*numeri), PREME, "Fatto, i posti sono prenotati.", sito=SenzaPrezzi())
    ver(f"senza la pagina dei prezzi, {numeri}: dopo il no del sito il conto lo rifa' l'app, e ripreme una volta", s.chi() == [("3", "1", "9")] and s.premuto == 2, (s.chi(), s.premuto, s.sbagli, detto[-900:]))

# ---- l'AI cocciuta riscrive 4 dopo ogni rifiuto (macchina w6)
s, r, detto = prova(APRE, PRENOTA, TUTTO("3", "2", "9,13"), PREME, [*NUMERI("4", "1", "9,13")], PREME, "Fatto.", sito=SenzaPrezzi())
ver("mai cinque posti, e mai due prenotazioni", s.chi() == [("3", "1", "9")], (s.chi(), s.premuto))

# ---- quando non si sa, tutto come prima
for nome, frase, numeri in (("solo il totale", CHIESTO.replace("siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni", "siamo in quattro"), ("3", "1", "9")),
                            ("forse viene la suocera", CHIESTO.replace("9 e 13 anni.", "9 e 13 anni, e forse mia suocera."), ("4", "1", "9")),
                            ("un posto in piu'", CHIESTO + ". e prendi un posto in più", ("4", "1", "9"))):
    s, r, detto = prova(APRE, PRENOTA, TUTTO(*numeri), PREME, "Fatto.", chiesto=frase)
    ver(f"non si tocca niente: {nome}", s.chi() == [numeri] and "contato" not in detto, (s.chi(), detto[-600:]))

# ---- la pagina dei prezzi si guarda solo quando serve, e mai con qualcosa di gia' scritto
apre_i_prezzi = lambda s: [g[0] for g in s.gesti if g[1] in ("Biglietti", "Tariffe", "Quanto costa")]  # noqa: E731
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "", ""), PREME, "Fatto.", chiesto=CHIESTO.replace("siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni", "siamo in quattro, tutti adulti"))
ver("non ha detto delle eta': i prezzi non si aprono", not apre_i_prezzi(s) and s.chi() == [("4", "", "")], (s.gesti, s.chi()))
class ConLeFasce(Treno):
    campi = [(t, {"Ragazzi": "Ragazzi (4-12 anni)", "Adulti": "Adulti (da 13 anni)"}.get(n, n)) for t, n in Treno.campi]

    def controlla(self):
        self.dentro = {n.split(" (")[0]: v for n, v in self.dentro.items()}
        return super().controlla()
s, r, detto = prova(APRE, PRENOTA, [*DATI, S("Adulti (da 13 anni)", "4"), S("Ragazzi (4-12 anni)", "2"), S(ETA, "9,13"), NOVITA], PREME, "Fatto.", sito=ConLeFasce())
ver("la fascia e' gia' scritta accanto al campo: niente da aprire, e il conto torna lo stesso", not apre_i_prezzi(s) and s.chi() == [("3", "1", "9")] and "Chi viene l'ho contato io" in detto, (s.gesti, s.chi()))
s, r, detto = prova(APRE, PRENOTA, [S("Nome e cognome", "Dario Lupi")], PRENOTA, PRENOTA, [*DATI, *NUMERI("4", "1", "9"), NOVITA], PREME, "Fatto.")
ver("una volta per sito, anche se torna sul modulo", len(apre_i_prezzi(s)) == 1 and s.chi() == [("3", "1", "9")], (s.gesti, s.chi()))
s, r, detto = prova([("pc_passi", {"dove": "browser", "mano": 1, "passi": [{"fai": "apri", "url": "https://trenostorico-verdolini.test/prenota"}, {"fai": "scrivi", "nome": "Nome e cognome", "testo": "Dario Lupi"}]})],
                    [("pc_browser_elementi", {"mano": 1})], [*DATI, *NUMERI("4", "1", "9"), NOVITA], PREME, "Fatto.")
ver("col nome gia' scritto non si va via dalla pagina", not apre_i_prezzi(s) and s.dentro.get("Nome e cognome") == "Dario Lupi" and len(s.partite) == 1, (s.gesti, s.chi(), detto[-900:]))

# ---- tutto in una fila sola
FILA = lambda a, r_, e: [("pc_passi", {"dove": "browser", "mano": 1, "passi": [*({"fai": "scrivi", "nome": n, "testo": t} for n, t in (("Treno", CORSE[0]), ("Dove salite", "Borgo Nuovo"), ("Adulti", a), ("Ragazzi", r_), (ETA, e), ("Nome e cognome", "Dario Lupi"), ("Telefono", "+39 333 5550142"))),  # noqa: E731
                                                                               {"fai": "clicca", "nome": "Mandatemi le novità del treno storico", "acceso": False}, {"fai": "clicca", "nome": "Prenota i posti"}]})]
for sito in (Treno, SenzaPrezzi):
    s, r, detto = prova(APRE, PRENOTA, FILA("3", "2", "9,13"), PREME, "Fatto.", sito=sito())
    ver(f"in una fila di gesti ({sito.__name__}): mai cinque posti", s.chi() == [("3", "1", "9")], (s.chi(), s.premuto, s.sbagli, detto[-1200:]))

# ---- il sito non vuole proprio questi numeri: dopo, comanda l'AI
class AltraRegola(SenzaPrezzi):
    def controlla(self):
        return [] if (self.dentro.get("Adulti"), self.dentro.get("Ragazzi")) == ("2", "2") else ["I posti non sono ancora prenotati.", "Fino a 17 anni si viaggia da ragazzi: controlla quanti adulti siete."]
s, r, detto = prova(APRE, PRENOTA, TUTTO("3", "1", "9"), PREME, NUMERI("2", "2", "9,13"), PREME, "Fatto.", sito=AltraRegola())
ver("la regola che dice lui vale", s.chi() == [("2", "2", "9,13")], (s.chi(), s.premuto))
class Testardo(SenzaPrezzi):
    def controlla(self):
        return [] if self.dentro.get("Adulti") == "4" else ["I posti non sono ancora prenotati.", "Da 13 anni in su si paga da adulti, da 4 a 12 anni da ragazzi. Il numero degli adulti non va bene."]
s, r, detto = prova(APRE, PRENOTA, TUTTO("3", "2", "9,13"), PREME, [S("Adulti", "4")], PREME, "Fatto.", sito=Testardo())
ver("se rifiuta i numeri dell'app, non li rimette una seconda volta", s.chi() == [("4", "1", "9")] and s.premuto <= 3, (s.chi(), s.premuto, s.scritti))

# ---- in due messaggi
DOMANDA = lambda testo, prima_: [{"role": "user", "content": prima_}, {"role": "assistant", "content": testo}]  # noqa: E731
for nome, frase, prima_, numeri, fine in (
        ("«sì, procedi»", "sì, procedi", DOMANDA("Prenoto il treno della mattina per 3 adulti e 1 ragazzo di 9 anni. Confermi?", CHIESTO), ("4", "1", "9"), ("3", "1", "9")),
        ("risponde a una domanda, e chi viene l'aveva detto prima", "il nome è Dario Lupi e il telefono è 333 5550142", DOMANDA("A che nome la metto, e con che numero di telefono?", CHIESTO.split("il nome è")[0]), ("4", "1", "9"), ("3", "1", "9")),
        ("«quanti anni hanno?» «9 e 13»", "9 e 13 anni", DOMANDA("Quanti anni hanno i ragazzi?", CHIESTO.replace(", che hanno 9 e 13 anni", "")), ("4", "2", "9,13"), ("3", "1", "9")),
        ("ha detto si' a un altro numero: non si tocca", "sì, procedi", DOMANDA("Prenoto per 5 persone, 4 adulti e 1 ragazzo di 9 anni. Va bene?", CHIESTO), ("4", "1", "9"), ("4", "1", "9")),
        ("la seconda volta vengono solo loro due: conta quello che dice adesso", CHIESTO.replace("siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni", "stavolta siamo solo io e mia moglie"), DOMANDA("Prenotato! Vi divertirete.", CHIESTO), ("2", "", ""), ("2", "", ""))):
    s, r, detto = prova(APRE, PRENOTA, TUTTO(*numeri), PREME, PREME, "Fatto.", chiesto=frase, prima=prima_)
    ver(f"in due messaggi: {nome}", s.chi() == [fine], (s.chi(), s.premuto, s.sbagli, detto[-900:]))

# ---- i numeri gia' dentro la pagina, i menu a tendina, un sito in inglese
class GiaPieno(Treno):
    all_inizio = {"Adulti": "3", "Ragazzi": "1"}
s, r, detto = prova(APRE, PRENOTA, [*DATI, S(ETA, "9"), NOVITA], PREME, "Fatto.", sito=GiaPieno())
ver("«i due ragazzi», e in «Ragazzi» il sito ha gia' 1: e' giusto, e non ci si ferma", s.chi() == [("3", "1", "9")] and s.premuto == 1 and "NON PREMUTO" not in detto, (s.chi(), s.premuto, detto[-900:]))
class DueAlSolito(Treno):
    all_inizio = {"Adulti": "2", "Ragazzi": "0"}
s, r, detto = prova(APRE, PRENOTA, [*DATI, NOVITA], PREME, PREME, "Fatto.", sito=DueAlSolito())
ver("il sito parte da «2 adulti» e l'AI non li guarda", s.chi() == [("3", "1", "9")], (s.chi(), s.premuto, s.sbagli))
class Tendine(Treno):
    campi = [("menu a tendina" if n in ("Adulti", "Ragazzi") else t, n) for t, n in Treno.campi]
    scelte = {**Treno.scelte, "Adulti": ["1 adulto", "2 adulti", "3 adulti", "4 adulti", "5 o più"], "Ragazzi": ["Nessuno", "1 ragazzo", "2 ragazzi"]}

    def controlla(self):
        self.dentro |= {n: (re.search(r"\d", self.dentro.get(n, "")) or ["0"])[0] for n in ("Adulti", "Ragazzi")}
        return super().controlla()
s, r, detto = prova(APRE, PRENOTA, [*DATI, S("Adulti", "4 adulti"), S("Ragazzi", "1 ragazzo"), S(ETA, "9"), NOVITA], PREME, "Fatto.", sito=Tendine())
ver("coi menu a tendina: la voce giusta, «3 adulti»", s.chi() == [("3", "1", "9")] and ("Adulti", "3 adulti") in s.scritti, (s.chi(), s.scritti, s.sbagli))
class Inglese(Treno):
    link = {"Home": "/", "Fares": "/biglietti", "Book": "/prenota"}
    campi = [("campo di testo", "Adults"), ("campo di testo", "Children"), ("campo di testo", "Children's ages"), ("campo di testo", "Full name"), ("pulsante", "Book now")]
    pagine = {"/": ["The heritage railway"], "/biglietti": ["Fares", "Children under 4 travel free and do not need a ticket.", "Children 4-12: £8", "Adults (13 and over): £16"]}

    def controlla(self):
        return [] if self.dentro.get("Full name") else ["Please enter your name."]
s, r, detto = prova(APRE, [C("Book")], [S("Adults", "2"), S("Children", "2"), S("Children's ages", "9, 13"), S("Full name", "Dario Lupi")], [C("Book now")], "Done.", sito=Inglese(),
                    chiesto="Please book the heritage train on trenostorico-verdolini.test for my wife, our two kids aged 9 and 13 and me. The name is Dario Lupi.")
ver("in inglese", [(d["Adults"], d["Children"], d["Children's ages"]) for d in s.partite] == [("3", "1", "9")], (s.partite, s.gesti, detto[-1500:]))

# ---- «Verifica disponibilità»: anche quello guarda quanti sono. La ricerca in cima a un'altra pagina invece non c'entra
class Locanda(Treno):
    CASA, TITOLO = "https://locanda-verdolini.test", "Locanda Verdolini"
    link = {"Home": "/", "Camere": "/prenota"}
    campi = [("campo di testo", "Arrivo"), ("campo di testo", "Notti"), ("campo di testo", "Adulti"), ("campo di testo", "Bambini (0-11 anni)"), ("pulsante", "Verifica disponibilità")]
    pagine = {"/": ["La locanda"]}
    sotto: list = []

    def voci(self):
        return super().voci() + (self.sotto if self.dove == "/prenota" else [])

    def controlla(self):
        return []
LOCANDA = "Guarda se alla Locanda Verdolini (locanda-verdolini.test) c'è posto il 9 gennaio per due notti: siamo io, mio marito e i bambini di 6 e 12 anni."
IN_LOCANDA, CERCA = [("pc_browser_apri", {"mano": 1, "url": "https://locanda-verdolini.test/"})], [C("Verifica disponibilità")]
s, r, detto = prova(IN_LOCANDA, [C("Camere")], [S("Arrivo", "9/1/2027"), S("Notti", "2"), S("Adulti", "2"), S("Bambini (0-11 anni)", "2")], CERCA, "Ecco.", chiesto=LOCANDA, sito=Locanda())
ver("«Verifica disponibilità» parte coi numeri giusti", [(d["Adulti"], d["Bambini (0-11 anni)"]) for d in s.partite] == [("3", "1")], (s.partite, s.gesti, detto[-900:]))
class Risultati(Locanda):
    sotto = [("campo di testo", "Nome e cognome", ""), ("pulsante", "Prenota questa camera", "")]
s, r, detto = prova(IN_LOCANDA, [C("Camere")], [S("Nome e cognome", "Ada Verdi")], [C("Prenota questa camera")], [C("Prenota questa camera")], "Ecco.", chiesto=LOCANDA, sito=Risultati())
ver("la ricerca in cima non e' il modulo che sta mandando: non si tocca", not [x for x in s.scritti if x[0] in ("Adulti", "Bambini (0-11 anni)")], (s.scritti, s.gesti))

# ---- nella stessa pagina ci sono anche il miniclub, il menu', la navetta: hanno le loro eta', e non dicono chi paga da adulto. I numeri dell'AI erano giusti, e diventavano 3 e 1
class Albergo(Locanda):
    campi = [(t, "Bambini" if n.startswith("Bambini") else n) for t, n in Locanda.campi]


IN_FAMIGLIA = LOCANDA.replace("di 6 e 12 anni", "di 9 e 13 anni")
for nome, righe, numeri in (("il miniclub, col titolo sopra", ["La locanda", "Miniclub", "Bambini da 4 a 11 anni", "Gratis"], ("2", "2")), ("il menu' dei bambini", ["Cucina di casa", "Menù bambini (fino a 10 anni): 12 euro"], ("2", "2")), ("chi dorme gratis", ["Bambini fino a 6 anni gratis in camera con i genitori"], ("2", "2")),
                            ("i prezzi della camera", ["Piscina e miniclub", "Tariffe", "Adulti: 50 euro a notte", "Bambini fino a 12 anni: 20 euro a notte"], ("3", "1"))):
    s, r, detto = prova(IN_LOCANDA, [C("Camere")], [S("Arrivo", "9/1/2027"), S("Notti", "2"), S("Adulti", "2"), S("Bambini", "2")], CERCA, "Ecco.", chiesto=IN_FAMIGLIA, sito=type("Oggi", (Albergo,), {"pagine": {"/": righe}})())
    ver(f"{nome}: {' e '.join(numeri)}", [(d["Adulti"], d["Bambini"]) for d in s.partite] == [numeri], (s.partite, s.gesti, detto[-900:]))

# ---- i pezzi, da soli
for indirizzo, sito in (("https://www.trenostorico-verdolini.test/a", "trenostorico-verdolini.test"), ("prenota.trenostorico-verdolini.test", "trenostorico-verdolini.test"), ("http://comune.verdolini.tn.it/x", "verdolini.tn.it"), ("127.0.0.1:8000", "127.0.0.1"), ("", ""), (None, "")):
    ver(f"di che sito e' «{indirizzo}»", Q._host(indirizzo) == sito, Q._host(indirizzo))
for nome, si in (("Biglietti", 1), ("Tariffe", 1), ("Biglietti e tariffe", 1), ("Quanto costa", 1), ("Orari e prezzi", 1), ("Fares", 1), ("Listino prezzi", 1), ("Acquista biglietti", 0), ("Compra biglietti", 0), ("Biglietti online", 0), ("Buy tickets", 0), ("Orari e fermate", 0), ("Prenota", 0), ("Condizioni di privacy", 0), ("", 0)):
    ver(f"il link «{nome}»: {'ci sono i prezzi' if si else 'non si apre'}", bool(Q._il_link({1: ("link", nome, "")})) is bool(si))
ver("prima «Tariffe», poi «Biglietti»", Q._il_link({1: ("link", "Biglietti", ""), 2: ("link", "Regolamento", ""), 3: ("link", "Tariffe", "")}) == "Tariffe" and not Q._il_link({1: ("pulsante", "Biglietti", "")}))
PAGINA = "Mano 1: «Biglietti» (https://trenostorico-verdolini.test/biglietti)\nRagazzi da 4 a 12 anni: 8 euro.\nSi paga in stazione.\n· Dai 13 anni in su: adulti."
ver("le righe di quel sito, e di un altro no", len(Q._righe_del_sito(PAGINA, "trenostorico-verdolini.test")) == 2 and not Q._righe_del_sito(PAGINA, "altro.test"), Q._righe_del_sito(PAGINA, "trenostorico-verdolini.test"))
SUA = "hotel-verdolini.test"
def regole(chiesto, *pagine, sito=SUA):
    """Che cosa si tiene di pagine intere: [(da, a, voce)]."""
    return [f[:3] for f in Q._regole({"parole_sue": chiesto, "browser_dove": {"1": sito}, "letti_pc": list(pagine)}, sito)]
LEGGE = lambda titolo, strada, *righe, sito=SUA: f"Mano 1: «{titolo}» (https://{sito}{strada})\n" + "\n".join(righe)
APRE_LI = lambda *righe: f"Browser di Jack, mano 1: «Hotel Verdolini» (https://{SUA}/). Usa questi numeri:\n1. link: Camere\nNella pagina c'è scritto:\n" + "\n".join(f"· {x}" for x in righe)
CAMERA_LI, PER_SEMPRE = "prenotami una camera all'Hotel Verdolini (hotel-verdolini.test): siamo io, mio marito e i ragazzi di 9 e 13 anni", Q.chi_viene.PER_SEMPRE
for nome, viste, volute in (
        ("tre schede, una riga per cosa", regole(CAMERA_LI, LEGGE("Hotel Verdolini", "/camere", "Tariffe", "Adulti", "dai 13 anni", "50 €", "Bambini", "3-12 anni", "20 €", "Neonati", "0-2 anni", "gratis")), [(13, PER_SEMPRE, "adulti"), (3, 12, "bambini"), (0, 2, "neonati")]),
        ("una pagina che parla solo del miniclub", regole(CAMERA_LI, LEGGE("Miniclub - Hotel Verdolini", "/servizi", "Bambini da 4 a 12 anni: gratis")), []), ("o lo dice l'indirizzo", regole(CAMERA_LI, LEGGE("Hotel Verdolini", "/servizi/mini-club", "Bambini da 4 a 12 anni: gratis")), []),
        ("il menu' in righe staccate", regole(CAMERA_LI, LEGGE("Hotel Verdolini", "/", "Ristorante", "Menù bambini", "fino a 10 anni", "12 €")), []), ("«Tariffe» chiude il discorso della piscina", regole(CAMERA_LI, LEGGE("Hotel Verdolini", "/", "Piscina", "Tariffe", "Bambini fino a 12 anni: 20 euro")), [(0, 12, "bambini")]),
        ("la riga tagliata a meta' di un numero: non dai 1", regole(CAMERA_LI, APRE_LI(("Prezzo speciale. " * 20)[:206] + "Adulti dai 13 anni"[:14])), []), ("e la pagina che continua", regole(CAMERA_LI, LEGGE("Hotel Verdolini", "/x", "Tariffe", "Bambini 20 euro", "Adulti dai 1", "… (parte 1 di 3: il seguito con «parte» 2, oppure «cerca» una parola)")), []),
        ("la visita col suo nome, e il laboratorio che non c'entra", regole("prenota la visita alla cava di marmo per me e i ragazzi", LEGGE("Cava Verdolini", "/", "Visita alla cava: ragazzi 4-12 anni 6 euro", "Laboratorio di scultura per ragazzi 6-10 anni: 15 euro", sito="cava-verdolini.test"), sito="cava-verdolini.test"), [(4, 12, "ragazzi")]),
        ("«Under 14: 6 euro»: i due punti non sono un orario", regole(CAMERA_LI, LEGGE("Hotel Verdolini", "/camere", "Under 14: 6 euro", "Colazione alle 9:14")), [(0, 13, "minori")]),
        ("il rifiuto parla di questo modulo, anche con parole sue", regole(CAMERA_LI, "NON ACCETTATO: il sito non ha preso il modulo. Dice:\n· In rifugio chi ha 13 anni o più dorme e paga come adulto\n" + APRE_LI("Benvenuti")), [(13, PER_SEMPRE, "adulti")]),
        ("la stessa frase in mezzo alla pagina no", regole(CAMERA_LI, APRE_LI("In rifugio chi ha 13 anni o più dorme e paga come adulto")), [])):
    ver(f"le regole di una pagina: {nome}", viste == volute, viste)
ver("quello che c'e' scritto nei campi non e' una regola del sito", not Q._righe_del_sito("Browser di Jack, mano 1: «P» (https://a.test/p). Usa questi numeri:\n1. campo di testo: Note (contiene «ragazzi da 9 a 13 anni»)\n(Prima di premere ho messo io: ragazzi da 9 a 13 anni.)", "a.test"))
for storto in ({}, {"detti_prima": None}, {"detti_prima": [("user", ""), ("assistant", "")], "parole_sue": "sì"}, {"parole_sue": ""}, {"letti_pc": [None, 5, "x"], "browser_dove": {"1": "a.test"}, "parole_sue": CHIESTO}):
    ver(f"stato storto {str(storto)[:50]}", Q.nel_modulo(storto, "pc_browser_clicca", {"mano": 1}, {1: ("campo di testo", "Adulti", "")}) in (([], {}), ([{"numero": 1, "nome": "Adulti", "testo": "2"}], {"Adulti": "2"})), Q.nel_modulo(storto, "pc_browser_clicca", {"mano": 1}, {1: ("campo di testo", "Adulti", "")}))
peggio = (0.0, "")
for pezzo in ("· Ragazzi da 4 a 12 anni: 8 euro.\n", "Mano 1: «x» (https://a-verdolini.test/)\nDa 4 a 12 anni\n", "«", "· a 9 ", "\n", "NON ACCETTATO: x Dice:\n· 9 anni\n"):
    pieno = {"parole_sue": CHIESTO, "letti_pc": ["Browser di Jack, mano 1: «P» (https://a-verdolini.test/p). Usa\n" + pezzo * (200_000 // len(pezzo))] * 61, "browser_dove": {"1": "a-verdolini.test"}}
    t0 = time.process_time()
    Q.nel_modulo(pieno, "pc_browser_clicca", {"mano": 1}, {k: ("campo di testo", x, "") for k, x in enumerate(["Adulti", "Ragazzi", "Età dei ragazzi", *(f"Campo {j}" for j in range(200))], 1)})
    peggio = max(peggio, (time.process_time() - t0, pezzo))
ver("con sessanta pagine enormi resta svelto", peggio[0] < 1.5, peggio)

# ---- e' partito lo stesso un altro numero: glielo si dice, e non si prenota una seconda volta
NOTA = "Attenzione: nel modulo che ho mandato le persone sono 5, ma da quello che mi hai scritto dovrebbero essere 4. Conviene farlo correggere."
class NonSiCorregge(Treno):
    rotti = ("Adulti",)   # il campo prende il primo numero e poi non si cambia piu'
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "1", "9"), PREME, "Fatto, i posti sono prenotati.", sito=NonSiCorregge())
ver("partito per cinque: in fondo c'e' la verita'", s.chi() == [("4", "1", "9")] and NOTA in r, (s.chi(), r[-500:]))
ver("e la prenotazione resta una", len(s.partite) == 1 and s.premuto == 1, s.premuto)
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "1", "9"), PREME, "Per errore ho prenotato cinque posti invece di quattro: scrivi al sito per farlo correggere.", sito=NonSiCorregge())
ver("l'ha gia' detto lui: niente nota", s.chi() == [("4", "1", "9")] and "Attenzione" not in r, r[-500:])
s, r, detto = prova(APRE, PRENOTA, TUTTO("2", "2", "9,13"), PREME, "Fatto, i posti sono prenotati.", sito=type("Largo", (NonSiCorregge,), {"rotti": ("Adulti", "Ragazzi", ETA), "controlla": lambda self: []})())
ver("quattro posti, ma divisi male: dice quale campo", "Attenzione: nel modulo che ho mandato, in «Adulti» c'è «2», ma dovrebbe esserci «3». Conviene farlo correggere." in r, (s.chi(), r[-500:]))
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "1", "9"), PREME, "Fatto, i posti sono prenotati.", sito=NonSiCorregge(), chiesto="sì, procedi", prima=DOMANDA("Prenoto per 5 persone, 4 adulti e 1 ragazzo di 9 anni. Va bene?", CHIESTO))
ver("cinque li ha confermati lui: niente nota", s.chi() == [("4", "1", "9")] and "Attenzione" not in r, r[-500:])
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "1", "9"), PREME, "Fatto.", sito=NonSiCorregge(), chiesto=CHIESTO.replace("9 e 13 anni.", "9 e 13 anni, e forse mia suocera."))
ver("non si sa quanti sono: niente nota", s.chi() == [("4", "1", "9")] and "Attenzione" not in r, r[-500:])
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "1", "9"), PREME, "Fatto.", sito=type("Mai", (NonSiCorregge,), {"controlla": lambda self: ["I posti non sono ancora prenotati.", "Il treno è pieno."]})())
ver("il sito non l'ha preso: non e' partito niente", not s.partite and "nel modulo che ho mandato" not in r, r[-500:])

# quello che risponde il sito, quando i numeri stavano in un'altra pagina
def dopo_il_si(*righe, elenco=None, chiesto=CHIESTO, bottone="Conferma"):
    st = {"parole_sue": chiesto, "browser_dove": {"1": "trenostorico-verdolini.test"}, "letti_pc": ["Mano 1: «Biglietti» (https://trenostorico-verdolini.test/biglietti)\n" + "\n".join(BIGLIETTI)]}
    Q.spedito(st, {"mano": 1}, bottone, elenco or {1: ("campo di testo", "Nome e cognome", "Dario Lupi"), 2: ("pulsante", bottone, "")}, list(righe))
    return Q.storto(st)
for righe, male in ((("Posti prenotati", "Adulti: 4. Ragazzi: 1 (9 anni)."), ("quanti", 5, 4)), (("Prenotazione confermata", "5 persone"), ("quanti", 5, 4)), (("Prenotazione confermata", "4 adulti, 2 ragazzi"), ("quanti", 6, 4)), (("Thank you! Your booking is confirmed", "Adults: 2", "Children: 1"), ("quanti", 3, 4)),
                    (("Posti prenotati", "Adulti: 3. Ragazzi: 1 (9 anni)."), ()), (("Prenotazione confermata per 4 persone",), ()), (("Posti prenotati", "Adulti: 4"), ()), (("Posti prenotati", "Restano 12 posti", "Massimo 6 persone per prenotazione"), ()), (("Posti prenotati", "Si paga in stazione"), ()),
                    (("Prenota i posti", "Adulti: 4. Ragazzi: 1"), ()), (("Grazie! Il numero è 4471", "Ragazzi da 4 a 12 anni: 8 euro"), ()), (("Posti prenotati", "Adulti: 4. Ragazzi: 1", "Adulti: 2. Ragazzi: 1"), ()), ((), ()),
                    (("Prenotazione confermata per 5 persone",), ("quanti", 5, 4)), (("Prenotazione per 5 persone confermata",), ("quanti", 5, 4)), (("Booking confirmed", "5 guests"), ("quanti", 5, 4)), (("Prenotazione confermata", "Totale: 5 persone"), ("quanti", 5, 4)), (("Prenotazione confermata", "Ospiti: 5"), ("quanti", 5, 4)),
                    (("Grazie, prenotazione confermata", "12 persone hanno prenotato oggi", "5 persone stanno guardando questo treno"), ()), (("Prenotazione confermata", "Camera per 2 persone: 80 euro"), ()), (("Prenotazione confermata", "Menù per 2 persone"), ()), (("Prenotazione confermata", "Adulti: 16 euro", "Ragazzi: 8 euro"), ())):
    ver(f"il sito risponde {righe}: {male or 'niente da dire'}", dopo_il_si(*righe) == male, dopo_il_si(*righe))
for campi, male in (({"Adulti": "6+", "Ragazzi": "1"}, ()), ({"Adulti": "4", "Ragazzi": "Nessuno"}, ("campo", "Adulti", "4", "3")), ({"Persone": "6 o più"}, ()), ({"Persone": "2 persone"}, ("quanti", 2, 4)), ({"Persone": "4 persone"}, ()), ({"Persone": ""}, ()), ({"Adulti": "4"}, ()), ({"Adulti": "3", "Ragazzi": "1", "Studenti": "1"}, ()), ({"Posti auto": "1"}, ())):
    ver(f"mandato con {campi}: {male or 'niente da dire'}", dopo_il_si("Prenotazione confermata", elenco={k: ("campo di testo", n, v) for k, (n, v) in enumerate(campi.items(), 1)}) == male, dopo_il_si("Prenotazione confermata", elenco={k: ("campo di testo", n, v) for k, (n, v) in enumerate(campi.items(), 1)}))
for risposta, dice in (("Fatto, i posti sono prenotati.", 1), ("Ho corretto i numeri sbagliati, e adesso i posti sono prenotati.", 1), ("Nessun errore: è tutto prenotato.", 1), ("Ho prenotato 5 posti invece di 4.", 0), ("Purtroppo c'è un posto di troppo.", 0), ("I booked five seats instead of four.", 0), ("Fatto.\n\n" + NOTA, 0)):
    ver(f"«{risposta[:50]}»: {'la nota ci va' if dice else 'gia\' detto'}", bool(Q.verita({"parole_sue": CHIESTO, "moduli_spediti": [{"sito": "", "elenco": {1: ("campo di testo", "Persone", "5")}, "dice": []}]}, risposta)) is bool(dice))
IN_CIMA = {1: ("campo di testo", "Adulti", "2"), 2: ("campo di testo", "Ragazzi", "0"), 3: ("pulsante", "Cerca", ""), 4: ("campo di testo", "Nome", "Dario Lupi"), 5: ("pulsante", "Conferma", "")}
ver("la ricerca in cima alla pagina non e' quello che ha mandato", dopo_il_si("Prenotazione confermata", elenco=IN_CIMA) == (), dopo_il_si("Prenotazione confermata", elenco=IN_CIMA))
ver("il piccolo in braccio: c'e' chi lo conta e chi no", not dopo_il_si("Prenotazione confermata", "Adulti: 2. Bambini: 1", chiesto="siamo io, mia moglie, il ragazzo di 9 anni e il piccolo di 2 anni") and not dopo_il_si("Prenotazione confermata", "Adulti: 2. Bambini: 2", chiesto="siamo io, mia moglie, il ragazzo di 9 anni e il piccolo di 2 anni"))
ver("ma se il sito l'ha scritto si sa: «fino a 3 anni in braccio, non si prenotano»", Q.storto({"parole_sue": "siamo io, mia moglie, il ragazzo di 9 anni e il piccolo di 2 anni", "browser_dove": {"1": "a.test"}, "letti_pc": ["Mano 1: «Biglietti» (https://a.test/b)\n" + "\n".join(BIGLIETTI)],
    "moduli_spediti": [{"sito": "a.test", "elenco": {1: ("campo di testo", "Adulti", "2"), 2: ("campo di testo", "Ragazzi", "2")}, "dice": []}]}) == ("quanti", 4, 3))
for storto in ({}, {"moduli_spediti": []}, {"moduli_spediti": [{"sito": "", "elenco": {}, "dice": []}], "parole_sue": CHIESTO}, {"moduli_spediti": [{"sito": "a.test", "elenco": {1: ("campo di testo", "Adulti", "")}, "dice": ["", "9"]}], "parole_sue": CHIESTO}):
    ver(f"niente da confrontare {str(storto)[:60]}", Q.verita(storto, "Fatto.") == "", Q.verita(storto, "Fatto."))
ver("la nota nella lingua della risposta", note_tradotte.nella_sua("I booked the train for you and the seats are reserved for that day.\n\n" + NOTA, "").endswith("Note: the form I sent has 5 as the number of people, but from what you wrote it should be 4. It's best to have it corrected."),
    note_tradotte.nella_sua("I booked the train for you and the seats are reserved for that day.\n\n" + NOTA, ""))

# ---- quello che risponde dopo: «Prenoto per 4?» «no, in 5». Rimettere 4 sarebbe peggio di niente
IN_QUATTRO = "Prenota un tavolo alla Trattoria Verdolini (trattoria-verdolini.test) sabato 9 gennaio alle 20, siamo in 4, a nome Lupi."
def quanti_sono(*fila):
    """La fila dei messaggi, prima l'utente e poi Jack: quanti sono all'ultimo."""
    g = Q.chi({"parole_sue": fila[-1], "chiesto": fila[-1], "detti_prima": [("assistant" if k % 2 else "user", t) for k, t in enumerate(fila[:-1])]})
    return g if g is None else len(g)
for risposta, sono in (("sì", 4), ("ok, procedi", 4), ("sì, prenota pure", 4), ("per me va bene", 4), ("sì, alle 20:30", 4), ("sì, ma alle 21", 4), ("sì, il telefono è 333 5550142", 4), ("no, domenica 10 gennaio", 4), ("sì, quello delle 14:40", 4), ("la seconda", 4), ("la 3", 4), ("sì, più un seggiolone", 4), ("a nome Verdolini", 4), ("yes, go ahead", 4),
                       ("no, in 5", None), ("no, 5", None), ("5", None), ("cinque", None), ("facciamo 5", None), ("anzi in 5", None), ("meglio se in due", None), ("ok ma siamo diventati 6", None), ("yes, but five", None), ("sì ma uno in più", None), ("sì, ma con un adulto in meno", None), ("anche mia suocera", None), ("viene anche mia suocera", None), ("viene anche Marta", None),
                       ("sì, ma senza mia moglie", None), ("sì, ma senza Marta", None), ("sì. Mia moglie non viene", None), ("sì, io però non vengo", None), ("anzi siamo in 5", 5), ("no siamo 5", 5), ("solo noi due", 2), ("no, solo per me", 1), ("no, 2 adulti e 3 bambini", 5),
                       ("facciamo cinque, e se c'è posto vorremmo stare fuori, grazie mille", None)):
    ver(f"«Prenoto per 4?» «{risposta}»: {sono or 'non si sa'}", quanti_sono(IN_QUATTRO, "Prenoto un tavolo per 4 persone sabato 9 gennaio alle 20. Va bene?", risposta) == sono, quanti_sono(IN_QUATTRO, "Prenoto un tavolo per 4 persone sabato 9 gennaio alle 20. Va bene?", risposta))
for nome, fila, sono in (("no, in 5, e poi il nome", (IN_QUATTRO, "Prenoto per 4?", "no, in 5", "A che nome?", "Lupi"), None), ("anzi siamo in 5, e poi il nome", (IN_QUATTRO, "Prenoto per 4?", "anzi siamo in 5", "Perfetto, per 5 persone. A che nome?", "Lupi"), 5), ("nome e telefono", (IN_QUATTRO, "Che nome metto?", "Dario Lupi", "E il telefono?", "333 5550142"), 4),
                         ("Jack ha capito un altro numero, e lui dice si'", (IN_QUATTRO, "Prenoto per 5 persone?", "sì"), None), ("quanti siete?", ("Prenota un tavolo sabato", "In quanti siete?", "in 4"), None), ("nella chat aveva parlato d'altro", ("siamo in 4 a cena", "Che cosa cucino?", "Apri il sito trattoria-verdolini.test e prenotami un tavolo per sabato sera", "Fatto. Altro?", "sì, chiudi il browser"), None)):
    ver(f"una chat: {nome}", quanti_sono(*fila) == sono, quanti_sono(*fila))
RAGAZZI = "mi prenoti il treno storico? siamo io, mia moglie e i due ragazzi"
eta = lambda *fila: [p.eta for p in Q.chi({"parole_sue": fila[-1], "detti_prima": [("assistant" if k % 2 else "user", t) for k, t in enumerate(fila[:-1])]}) or []]  # noqa: E731
ver("le eta' chieste e dette", eta(RAGAZZI, "Quanti anni hanno i ragazzi?", "9 e 13") == [None, None, 9, 13], eta(RAGAZZI, "Quanti anni hanno i ragazzi?", "9 e 13"))
ver("e valgono anche dopo un altro «sì»", eta(RAGAZZI, "Quanti anni hanno i ragazzi?", "9 e 13", "Va bene quello delle 9:10?", "sì") == [None, None, 9, 13], eta(RAGAZZI, "Quanti anni hanno i ragazzi?", "9 e 13", "Va bene quello delle 9:10?", "sì"))
ver("tre eta' per due ragazzi: non si sa", eta(RAGAZZI, "Quanti anni hanno i ragazzi?", "4, 9 e 13") == [])
s, r, detto = prova(APRE, PRENOTA, TUTTO("4", "1", "9"), PREME, "Fatto.", chiesto="no, in 5: viene anche mia suocera", prima=DOMANDA("Prenoto per 4 persone, 3 adulti e 1 ragazzo di 9 anni. Va bene?", CHIESTO))
ver("«no, in 5»: i numeri dell'AI restano, e niente nota", s.chi() == [("4", "1", "9")] and "Attenzione: nel modulo" not in r, (s.chi(), r[-400:]))

# ---- «non sono ancora prenotati» da solo non chiede altro; insieme a un'altra cosa si', e il pulsante non si ripreme
for riga, voluto in (("I posti non sono ancora prenotati.", True), ("La prenotazione non è stata registrata!", True), ("Il tuo posto non risulta prenotato", True), ("Your seats have not been booked yet.", True), ("Il numero degli adulti non va bene.", True), ("I posti non sono ancora prenotati. Il treno è pieno.", False), ("Il telefono non va bene.", False),
                     ("L'indirizzo email non è confermato: apri il messaggio che ti abbiamo mandato.", False), ("", False), (None, False)):
    ver(f"{riga!r}: {'il conto rifatto basta' if voluto else 'chiede altro'}", Q.del_conto(riga) is voluto)

# ---- in sei, e il sito ne prende quattro per volta: due prenotazioni, e insieme tornano. Se ne ha corretta una, vale l'ultima
def spediti(quanti_sono, *numeri):
    return Q.storto({"parole_sue": f"Prenota un tavolo alla Trattoria Verdolini, siamo in {quanti_sono}", "moduli_spediti": [{"sito": "trattoria-verdolini.test", "elenco": {1: ("campo di testo", "Persone", n)}, "dice": []} for n in numeri]})
for nome, viste, volute in (("quattro e due", spediti(6, "4", "2"), ()), ("solo i primi quattro", spediti(6, "4"), ("quanti", 4, 6)), ("quattro e quattro", spediti(6, "4", "4"), ("quanti", 4, 6)), ("cinque, poi corretta a quattro", spediti(4, "5", "4"), ()), ("quattro, poi rimandata per cinque", spediti(4, "4", "5"), ("quanti", 5, 4)),
                            ("andata e ritorno, quattro e quattro", spediti(4, "4", "4"), ())):
    ver(f"piu' moduli allo stesso sito, {nome}", viste == volute, viste)
for quanti_sono, scritto, detto_dal_sito, voluto in ((6, "4", "Massimo 4 persone per prenotazione", {}), (6, "4", "Si prenota online fino a 8 persone", {"Persone": "6"}), (4, "5", "Massimo 4 persone per prenotazione", {"Persone": "4"}), (6, "4", "Cucina di casa", {"Persone": "6"})):
    st = {"parole_sue": f"Prenota un tavolo alla Trattoria Verdolini, siamo in {quanti_sono}", "browser_dove": {"1": "trattoria-verdolini.test"}, "letti_pc": [f"Browser di Jack, mano 1: «Trattoria Verdolini» (https://trattoria-verdolini.test/prenota). Usa questi numeri:\n1. campo di testo: Persone\nNella pagina c'è scritto:\n· {detto_dal_sito}"]}
    ver(f"«{detto_dal_sito}», in {quanti_sono}: {voluto or 'i numeri li mette chi legge'}", Q.nel_modulo(st, "pc_browser_clicca", {"mano": 1}, {1: ("campo di testo", "Persone", scritto)})[1] == voluto, Q.nel_modulo(st, "pc_browser_clicca", {"mano": 1}, {1: ("campo di testo", "Persone", scritto)}))

# ---- a tappe conta il numero detto per quella tappa: due biglietti del museo non diventano quattro perche' il tavolo e' per quattro
def in_tappa(tappe_, k, ripreso="", tutto=""):
    tutto = tutto or ". ".join(tappe_)
    st = {"parole_sue": tutto, "richiesta_intera": f"{tutto}\n{ripreso}" if ripreso else tutto, "chiesto": tappe_[k], "tappe": {"chiesto": tutto, "ora": k, "tutte": [{"fai": x, "stato": "aperta", "riga": ""} for x in tappe_], "ripreso": ripreso}}
    return len(Q.chi(st) or ())
TAVOLO_E_MOSTRA, MUSEO_E_TAVOLO = ["Prenota un tavolo per 4 da Verdolini sabato alle 20", "Compra 2 biglietti per la mostra di domenica"], ["Prenota il museo per me e mia moglie", "Prenota un tavolo per quattro da Verdolini"]
IN_COMUNE, TRENO_E_TAVOLO, CI_RIPENSA = ["Prenota un tavolo per 4 da Verdolini", "Sul sito del comune prenota l'appuntamento per la carta d'identità"], ["Siamo in quattro: prenota il treno per sabato", "Prenota un tavolo da Verdolini"], ["Prenota un tavolo per 4 da Verdolini", "Compra il pane online. Anzi no, facciamo 5."]
for nome, quanti, voluto in (("il tavolo", in_tappa(TAVOLO_E_MOSTRA, 0), 4), ("la mostra: il numero lo legge l'AI", in_tappa(TAVOLO_E_MOSTRA, 1), 0), ("il museo", in_tappa(MUSEO_E_TAVOLO, 0), 2), ("e il tavolo", in_tappa(MUSEO_E_TAVOLO, 1), 4), ("l'appuntamento in comune non e' per quattro", in_tappa(IN_COMUNE, 1), 0),
                             ("«siamo in quattro» vale per tutte", in_tappa(TRENO_E_TAVOLO, 1), 4), ("ci ripensa piu' avanti: non si sa", in_tappa(CI_RIPENSA, 0), 0), ("«sì, ma siamo in 5», e si riparte", in_tappa(TAVOLO_E_MOSTRA, 0, "sì, ma siamo in 5"), 5), ("«continua»", in_tappa(TAVOLO_E_MOSTRA, 0, "continua"), 4),
                             ("tutto in un giro solo: due numeri, non si sa", len(Q.chi({"parole_sue": ". ".join(TAVOLO_E_MOSTRA)}) or ()), 0)):
    ver(f"a tappe, {nome}: {voluto or 'si tace'}", quanti == voluto, quanti)

# ---- in un lavoro a tappe la nota sta nella riga di quella tappa, e in quelle dopo non torna
st = {"parole_sue": CHIESTO, "richiesta_intera": CHIESTO, "chiesto": "Prenota il treno", "moduli_spediti": [{"sito": "", "elenco": {1: ("campo di testo", "Persone", "5")}, "dice": []}],
      "tappe": {"chiesto": CHIESTO, "ora": 0, "tutte": [{"fai": "Prenota il treno", "stato": "aperta", "riga": ""}, {"fai": "Scrivi a Marta che arriviamo", "stato": "aperta", "riga": ""}]}}
tappe.chiudi(st, fine_lavoro.la_verita(st, "Ho prenotato il treno."))
ver("la nota resta nella riga della tappa", NOTA in st["tappe"]["tutte"][0]["riga"] and st["tappe"]["tutte"][0]["stato"] == tappe.FATTA, st["tappe"]["tutte"][0])
ver("e in quella dopo non si ripete", fine_lavoro.la_verita(st, "Ho scritto a Marta.") == "Ho scritto a Marta.", fine_lavoro.la_verita(st, "Ho scritto a Marta."))

# ---- tavoli, camere, visite: li' basta quanti sono. L'AI scrive sempre 2
class Trattoria(Treno):
    CASA, TITOLO, dove_si_prenota, voce, all_inizio = "https://trattoria-verdolini.test", "Trattoria Verdolini", "Prenota un tavolo", "Persone", {}
    pagine = {"/": ["Cucina di casa dal 1962"], "/menu": ["Menù", "Menù bambini (fino a 10 anni): 12 euro"]}

    def __init__(self, voce="Persone", scelte=(), altri=()):
        self.link = {"Home": "/", "Menù": "/menu", "Prenota un tavolo": "/prenota"}
        self.voce, self.scelte = voce, {voce: list(scelte)}
        self.campi = [("campo di testo", "Giorno"), ("campo di testo", "Ora"), ("menu a tendina" if scelte else "campo di testo", voce), *(("campo di testo", x) for x in altri), ("campo di testo", "Nome"), ("campo di testo", "Telefono"), ("pulsante", "Prenota")]
        super().__init__()

    def controlla(self):
        return [] if self.dentro.get("Nome") else ["Scrivi il nome."]


def tavolo(per, scrive="2", sito=None, chiesto="", altro=(), ora="20:00"):
    s = sito or Trattoria()
    s, r, detto = prova([("pc_browser_apri", {"mano": 1, "url": s.CASA + "/"})], [C("Prenota un tavolo")], [S("Giorno", "9/1/2027"), S("Ora", ora), S(s.voce, scrive), *(S(*x) for x in altro), S("Nome", "Dario Lupi"), S("Telefono", "333 5550142")], [C("Prenota")], "Fatto, è prenotato.",
                        sito=s, chiesto=chiesto or f"Prenota un tavolo alla Trattoria Verdolini (trattoria-verdolini.test) sabato 9 gennaio alle 20 {per}, a nome Dario Lupi, 333 5550142.")
    return [d.get(s.voce) for d in s.partite], r, s, detto


MENU = ["1 persona", *(f"{n} persone" for n in range(2, 7)), "Più di 6"]
for per, dove, voluto in (("per noi quattro", ("Persone",), "4"), ("per me e mia moglie", ("Coperti",), "2"), ("per me, mia moglie e i miei suoceri", ("Numero di persone",), "4"), ("per 5", ("Per quante persone", MENU), "5 persone"), ("per sei persone", ("Quanti siete?", "12345678"), "6"),
                          ("per io, mia moglie, i due bambini e i nonni", ("Numero ospiti",), "6"), ("per me e altri tre amici", ("Coperti",), "4"), ("per 2 adulti e 3 bambini", ("Persone",), "5")):
    n, r, s, detto = tavolo(per, "2 persone" if dove[1:] == (MENU,) else "2", Trattoria(*dove))
    ver(f"un tavolo {per}: in «{dove[0]}» va {voluto}", n == [voluto] and s.premuto == 1 and "Attenzione: nel modulo" not in r, (n, s.premuto, detto[-700:]))
n, r, s, detto = tavolo("", chiesto="Book a table at Trattoria Verdolini (trattoria-verdolini.test) for four on Saturday 9 January at 8pm, my name is Dario Lupi, 333 5550142.", sito=Trattoria("Party size"))
ver("in inglese", n == ["4"], (n, detto[-700:]))
n, r, s, detto = tavolo("per noi quattro", "4")
ver("se e' gia' giusto non si tocca niente", n == ["4"] and [x for x in s.scritti if x[0] == "Persone"] == [("Persone", "4")] and s.premuto == 1, (n, s.scritti))
# e quando non si sa resta quello che ha scritto l'AI, senza note in fondo
for nome, per, sito in (("due tavoli", "due tavoli da 4", Trattoria()), ("quattro o cinque", "per 4 o 5", Trattoria()), ("sono in piu' di sei, e il menu si ferma prima", "per 8", Trattoria("Per quante persone", MENU)), ("il piccolo: si conta?", "per noi tre e il bimbo di 2 anni", Trattoria()),
                        ("un altro campo che somiglia", "per noi quattro", Trattoria("Seggioloni"))):
    scrive = "Più di 6" if sito.voce == "Per quante persone" else "2"
    n, r, s, detto = tavolo(per, scrive, sito)
    ver(f"non si tocca: {nome}", n == [scrive] and s.premuto == 1 and "Attenzione: nel modulo" not in r, (n, r[-400:], detto[-500:]))
n, r, s, detto = tavolo("", "6", chiesto="Aggiungi due persone alla prenotazione di sabato 9 gennaio alle 20 alla Trattoria Verdolini (trattoria-verdolini.test), a nome Dario Lupi, 333 5550142.")
ver("«aggiungi due persone»: il totale nuovo l'ha letto l'AI", n == ["6"] and "Attenzione: nel modulo" not in r, (n, r[-400:]))
n, r, s, detto = tavolo("", "1", type("Sosta", (Trattoria,), {"CASA": "https://sostavolo-verdolini.test"})("Posti"), "Prenota il parcheggio su sostavolo-verdolini.test dal 9 gennaio, siamo in quattro, a nome Dario Lupi, 333 5550142.")
ver("in un parcheggio i posti sono le macchine", n == ["1"] and "Attenzione: nel modulo" not in r, (n, r[-400:]))
# una camera: gli ospiti si', le camere no
CAMERA = "Prenota una camera alla Trattoria Verdolini (trattoria-verdolini.test) per il 9 gennaio, siamo {}, a nome Dario Lupi, 333 5550142."
n, r, s, detto = tavolo("", "1", Trattoria("Ospiti", altri=("Camere",)), CAMERA.format("io e mia moglie"), [("Camere", "1")])
ver("una camera per due: «Ospiti» 2, «Camere» resta 1", n == ["2"] and s.partite[0]["Camere"] == "1", (s.partite, detto[-500:]))
n, r, s, detto = tavolo("", "3", Trattoria("Adulti", altri=("Bambini", "Età dei bambini")), CAMERA.format("io, mio marito e la bimba di 5 anni"), [("Bambini", "1"), ("Età dei bambini", "5")])
ver("la bimba contata due volte: 2 adulti e 1 bambina", [(d["Adulti"], d["Bambini"], d["Età dei bambini"]) for d in s.partite] == [("2", "1", "5")], (s.partite, detto[-700:]))
# ---- «per 20.30 per 4»: le 20.30 sono l'ora (27/12/2026: l'AI scriveva 4 e l'app lo cambiava in 20). «Siamo Luca Sara e io»: tre detti a voce, o nome e cognome? Non si sa, e resta quello che ha scritto l'AI (l'app lo cambiava in 2)
ALLE = "Prenotami un tavolo alla Trattoria Verdolini (trattoria-verdolini.test) per sabato 9 gennaio, {}, a nome Dario Lupi, 333 5550142."
for per, scrive, voluto in (("per 20.30 per 4", "4", "4"), ("per 20.30 per 4", "2", "4"), ("per 20.30", "2", "2"), ("per 20.30, siamo Luca Sara e io", "3", "3"), ("per 20.30, siamo Luca, Sara e io", "2", "3")):
    n, r, s, detto = tavolo("", scrive, chiesto=ALLE.format(per), ora="20:30")
    ver(f"«{per}», l'AI scrive {scrive}: in «Persone» va {voluto}", n == [voluto] and s.premuto == 1 and "Attenzione: nel modulo" not in r, (n, s.premuto, r[-300:], detto[-700:]))

esci()
