"""«Dimmi quali danno a Milano», e di cinema a Milano quel sito ne ha quattro: si leggono tutti e quattro, e lo fa l'app (30/12/2026).

Con un'AI vera, su ucicinemas.it: aperto l'elenco dei cinema, all'utente ha detto «apri il film che ti interessa e scegli il cinema di Milano». Cinema, film e negozi sono inventati."""
import richiesta_intera as R
from richiesta_intera import FATTI, Sito, esci, jack, oggi_e, ver, visti

import datetime

from app import cerca_bene, in_che_citta, lo_fa_jack, nella_sua_citta as N, programma_film, tappe

oggi_e(2026, 12, 30, 17)   # un mercoledi', alle cinque del pomeriggio
TRAMA = "Un guardiano del faro scopre che la luce attira qualcosa che non dovrebbe esistere, e per sette notti di fila deve tenerla spenta."


def programma(sede, citta, *film):
    """Una pagina come quelle di ucicinemas.it: titolo, trama, formato, ora, prezzo."""
    righe = ["Cinema", "Film", "Tutti i cinema", f"Verdolini Cinemas {sede} | {citta}", "Viale dei Tigli 12", citta, "SHOWTIMES", "Filtra", "Oggi", "gio 31 dic", "ven 1 gen", "Giorni successivi", "Stai guardando la programmazione di mercoledì 30 dicembre"]
    for titolo, *formati in film:
        righe += [titolo, TRAMA, "Si ricorda che il film inizia circa 25 minuti dopo l’orario di inizio proiezione comunicato", "Vai ai dettagli"]
        for formato, costa, *ore in formati:
            righe += formato.split("/") + [r for o in ore for r in (o, f"Da {costa} €")]
        righe += ["Vuoi vedere gli orari in altri cinema per questo titolo?", "Vai al film"]
    return [*righe, "Privacy", "Lavora con noi"]


FARO = "Il faro spento"
A_MILANO = {"Aurora": programma("Aurora", "Milano", (FARO, ("2D", "7,90", "12:00", "18:30", "21:30"), ("2D/ENG/sottotitoli ITA", "7,90", "20:10")), ("Salsedine!", ("2D", "7,90", "19:20", "22:00"))),
            "Bicocchina": programma("Bicocchina", "Milano", (FARO, ("2D", "8,90", "17:00", "21:20")), ("Mare calmo", ("2D", "8,90", "18:10", "21:40"))),
            "Navigli": programma("Navigli", "Milano", ("Salsedine!", ("2D", "7,50", "20:40"))),
            "Zara": programma("Zara", "Milano", ("Notte a Verdolini", ("2D", "9,90", "19:00", "22:30")))}   # in fondo all'elenco: non si vede
ALTRE = ["Lago | Como", "Mare | Bari", "Porta | Roma", "Centrale | Lecce", "Meridiana | Bologna", "Colle | Perugia", "Ponte | Firenze", "Torre | Pisa", "Castello | Ferrara", "Molo | Trieste", "Vulcano | Catania", "Faro | Genova", "Arena | Verona", "Laguna | Venezia", "Reggia | Caserta",
         "Stretto | Messina", "Conca | Palermo", "Sassi | Matera", "Gran Sasso | Teramo", "Adige | Trento", "Isonzo | Gorizia", "Po | Piacenza", "Ticino | Pavia", "Serio | Bergamo", "Mella | Brescia", "Lambro | Lodi", "Parco | Parma", "Secchia | Modena", "Rubicone | Forlì", "Marecchia | Rimini"]
SEDI = [f"Verdolini Cinemas {s}" for s in ["Aurora | Milano", *ALTRE[:8], "Bicocchina | Milano", *ALTRE[8:16], "Navigli | Milano", *ALTRE[16:], "Zara | Milano"]]


class Catena(Sito):
    """Una catena di cinema vera: l'elenco delle sedi e' piu' lungo di quello che si vede, e gli orari sono nella pagina di ognuna."""
    CASA, TIT = "https://www.verdolinicinemas.test", "Verdolini Cinemas"
    MENU = [("Verdolini Cinemas, vai alla home", "/", ""), ("Cinema", "/cinema", ""), ("Film", "/film", ""), ("Offerte", "/offerte", ""), ("Apri la ricerca", "/", "")]
    SI_VEDONO = 30
    SEDI = SEDI
    PROGRAMMI = A_MILANO
    DOMANI = {"Aurora": programma("Aurora", "Milano", (FARO, ("2D", "7,90", "20:15"))), "Bicocchina": programma("Bicocchina", "Milano", ("Mare calmo", ("2D", "8,90", "21:05"))), "Navigli": programma("Navigli", "Milano", ("Salsedine!", ("2D", "7,50", "19:35"))),
              "Zara": programma("Zara", "Milano", ("Notte a Verdolini", ("2D", "9,90", "22:45")))}

    def __init__(self):
        super().__init__()
        self.giorno = "Oggi"

    def giorni(self):
        """Le linguette dei giorni, nella pagina di un cinema."""
        return ["Oggi", "gio 31 dic", "ven 1 gen", "sab 2 gen"] if self.dove.startswith("/cinema/") else []

    def dove_sta(self, sede):
        return "/cinema/" + sede.lower().replace("verdolini cinemas ", "").replace(" | ", "-").replace(" ", "-")

    def pagine(self):
        di = {self.dove_sta(s): (f"{self.TIT} | {s}", [*self.MENU, ("Vai al film", "/film", "")], self.PROGRAMMI.get(s.split(" | ")[0].rsplit(" ", 1)[-1]) or programma(s.split(" | ")[0].rsplit(" ", 1)[-1], s.split(" | ")[1], ("Un film di altrove", ("2D", "6,00", "21:00")))) for s in self.SEDI}
        return {"/": (self.TIT, self.MENU, ["IN EVIDENZA", "SCEGLI IL TUO CINEMA"]), "/film": (f"{self.TIT} | Film", [*self.MENU, ("Film in inglese", "/film", "")], ["TUTTI I FILM", FARO, "Salsedine!"]),
                "/cinema": (f"{self.TIT} | Cinema", [*self.MENU, *[(s, self.dove_sta(s), "") for s in self.SEDI]], ["SCEGLI UN CINEMA"]), **di}

    def elenco(self, cerca=""):
        titolo, voci, righe = self.pagine().get(self.dove) or (self.TIT, self.MENU, ["Pagina non trovata"])
        self.voci = voci
        tutte = [(i, f"link: {n}") for i, (n, _u, _g) in enumerate(voci, 1) if cerca.casefold() in n.casefold()] + [(len(voci) + i, f"scheda: {g}" + (" (aperta)" if g == self.giorno else "")) for i, g in enumerate(self.giorni(), 1) if cerca.casefold() in g.casefold()]
        viste = tutte if cerca else tutte[:self.SI_VEDONO]
        testa = f"Browser di Jack, mano 1: «{titolo}» ({self.CASA}{self.dove}). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n"
        if not viste:
            return f"{testa}Non c'è niente con «{cerca}» in tutta la pagina, né fra i pulsanti né nel testo (i numeri dell'ultimo elenco valgono ancora): prova un'altra parola."
        return (testa + "\n".join(f"{i}. {n}" for i, n in viste) + (f"\n… altri {len(tutte) - len(viste)}: pc_browser_elementi con «cerca» per trovarli." if len(tutte) > len(viste) else "")
                + ("" if cerca else "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe[:12]) + "\n(Tutto il testo: pc_browser_leggi, anche con «cerca».)"))

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.dove, self.giorno = "/" + str(a.get("url") or "").split(".test")[-1].strip("/"), "Oggi"
        elif azione == "browser_clicca" and a.get("nome") in self.giorni():
            self.giorno = a["nome"]
        elif azione == "browser_clicca":
            nome, self.giorno = str(a.get("nome") or ""), "Oggi"
            dove = next((u for n, u, _g in self.voci if n == nome), None)   # come quello vero: il nome si trova in tutta la pagina
            if dove is None:
                return f"Errore: Nella pagina non c'è «{nome}»: rileggi con pc_browser_elementi."
            self.dove = dove
        FATTI.append((azione, str(a.get("cerca") or self.dove) + (f"@{self.giorno}" if self.giorno != "Oggi" else "")))
        if azione == "browser_leggi":
            titolo, _voci, righe = self.pagine().get(self.dove) or (self.TIT, [], ["Pagina non trovata"])
            if self.giorno != "Oggi":
                sede = titolo.split(" | ")[1].rsplit(" ", 1)[-1] if " | " in titolo else ""
                righe = [r.replace("mercoledì 30 dicembre", "giovedì 31 dicembre") for r in (self.DOMANI.get(sede) if self.giorno == "gio 31 dic" else None) or programma(sede, "Milano")]
            return f"Mano 1: «{titolo}» ({self.CASA}{self.dove}):\n" + "\n".join(righe)
        return self.elenco(str(a.get("cerca") or "") if azione == "browser_elementi" else "")


def apri(dove="/", casa="www.verdolinicinemas.test"):
    return [("pc_browser_apri", {"url": f"https://{casa}{dove}", "mano": 1})]


def letto(volte):
    return "\n".join(visti(volte))


def aperte():
    return [x for a, x in FATTI if a in ("browser_apri", "browser_clicca")]


def sedi():
    return [x for x in dict.fromkeys(aperte()) if x.startswith("/cinema/") and "@" not in x]


def lazy(risposta, segno):
    """Risponde quando ha letto «segno»; se no lascia fare all'utente."""
    return lambda messages, tools: risposta if any(segno in str(m["content"]) for m in messages if m.get("role") == "tool") else PIGRA


PIGRA = "Per sapere quali danno a Milano, apri uno di questi film e scegli il cinema di Milano."


def ai(messages, tools):
    """Un'AI che racconta quello che ha letto; se non ha letto niente, lascia fare all'utente."""
    detti = "\n".join(str(m["content"]) for m in messages if m.get("role") == "tool")
    if "LETTE" not in detti:
        return PIGRA
    fuori = ["Ecco che cosa danno stasera a Milano:"]
    for sede, ore in (("Aurora", [(FARO, "18:30, 20:10 (inglese), 21:30"), ("Salsedine!", "19:20, 22:00")]), ("Bicocchina", [(FARO, "21:20"), ("Mare calmo", "18:10, 21:40")]), ("Navigli", [("Salsedine!", "20:40")]), ("Zara", [("Notte a Verdolini", "19:00, 22:30")])):
        if f"Verdolini Cinemas {sede}" in detti:
            fuori += ["", f"**Verdolini Cinemas {sede}**", *(f"- {f}: {o}" for f, o in ore)]
    return "\n".join(fuori)


PASSI, _vero = [], N.adesso   # i passi che fa quest'app, e non quelli degli altri controlli


def spia(stato):
    if fai := _vero(stato):
        PASSI.append(fai)
    return fai


N.adesso = spia


def niente(sito, chiede, *mosse, **altro):
    PASSI.clear()
    return jack(sito, chiede, *mosse, **altro)


# ---- 1. «che film danno a Milano»: tutte e quattro le sedi, anche quella che nell'elenco non si vede
for chiede in ("guidami a vedere che film danno stasera a Milano su verdolinicinemas.test", "che film danno stasera a Milano su verdolinicinemas.test? con gli orari", "vai su verdolinicinemas.test e dimmi i film di stasera nei cinema di Milano",
               "guidami a vedere i film in inglese su verdolinicinemas.test e dimmi quali danno a Milano"):
    r, volte = jack(Catena(), chiede, apri(), ai)
    ver(len([x for x in sedi() if x.endswith("-milano")]) == 4, f"{chiede[:60]}: aperte tutte e quattro quelle di Milano", FATTI)
    ver(not [x for x in aperte() if x.startswith("/cinema/") and not x.endswith("-milano")], f"{chiede[:60]}: e nessun'altra", FATTI)
    ver(all(f"Verdolini Cinemas {s}" in r["reply"] for s in A_MILANO) and ("20:10" if "inglese" in chiede else "22:30") in r["reply"] and "scegli il cinema" not in r["reply"], f"{chiede[:60]}: la risposta le dice tutte", r["reply"])
    ver("inglese" not in chiede or "21:30" not in r["reply"] and "Niente di quello che cerchi" in r["reply"], f"{chiede[:60]}: e in inglese solo quelli", r["reply"])
    ver(not any("LETTE 4 PAGINE" in str(m.get("content")) for v in volte for m in v), f"{chiede[:60]}: l'elenco lo scrive l'app, senza richiederlo all'AI", len(volte))
    print("  ", len(volte), "chiamate all'AI")

r, volte = jack(Catena(), "which movies are on tonight in Milan at verdolinicinemas.test? tell me the times", apri(), ai)
ver(len(sedi()) == 4 and "Zara" in r["reply"], "in inglese: «Milan» e' Milano", FATTI)

# ---- 2. la citta' detta dopo, quando Jack l'ha chiesta
PRIMA = [{"role": "user", "content": "guidami a vedere che film danno stasera su verdolinicinemas.test"}, {"role": "assistant", "content": "Ecco i film in programmazione: Il faro spento, Salsedine!, Mare calmo.\n\nIn quale città vuoi vederli?"}]
for dice in ("Milano", "a milano", "Milano grazie"):
    r, volte = jack(Catena(), dice, apri(), ai, prima=PRIMA)
    ver(len([x for x in dict.fromkeys(aperte()) if x.endswith("-milano")]) == 4 and "Zara" in r["reply"], f"«{dice}», dopo la domanda: le quattro di Milano", (FATTI, r["reply"][:300]))

# ---- 2b. fra i film che gli aveva detto c'e' un titolo che sembra un ordine: conta quello che ha chiesto lui (30/12/2026, con un'AI vera: dopo «Milano» i cinema non li apriva nessuno)
ORDINI = ["Cambiare l'acqua ai fiori", "Prenotami un sogno", "Acquista tre desideri", "Disdire la felicità", "Mandaglielo a dire"]
for coda in (in_che_citta.GLI_ORARI, "Gli orari cambiano da un cinema all'altro: in quale città vuoi andare?", "Per gli orari puoi prenotare online. In quale città vuoi vederli?", "Dimmi la tua città."):
    for titoli in (ORDINI, ORDINI[:1]):
        prima = [PRIMA[0], {"role": "assistant", "content": "Ecco i film in programmazione stasera:\n\n" + "\n".join(f"- **{t}** – XL, 2D" for t in ["Il faro spento", *titoli, "Mare calmo"]) + f"\n\n{coda}"}]
        r, volte = jack(Catena(), "Milano", apri(), ai, prima=prima)
        ver(len([x for x in dict.fromkeys(aperte()) if x.endswith("-milano")]) == 4 and "Zara" in r["reply"], f"«Milano», dopo {len(titoli)} titoli che sembrano ordini e «{coda[:30]}»: le quattro di Milano", (FATTI, r["reply"][:300]))
CHI = lambda dice, jack_diceva: {"user_message": dice, "chiesto": dice, "detti_prima": [("user", "che spettacoli ci sono a teatro a Verdolini?"), ("assistant", jack_diceva)], "messages": []}  # noqa: E731
ELENCO = "Ci sono questi:\n\n- Cambiare l'acqua ai fiori\n- La locandiera\n- Il berretto a sonagli\n\n"
ver(lo_fa_jack._cerca_e_basta(CHI("sì", ELENCO + "Vuoi che guardi gli orari?")), "«sì», e quello che Jack offriva era di guardare gli orari")
ver(not lo_fa_jack._cerca_e_basta(CHI("sì", ELENCO + "Vuoi che ti prenoti due posti per La locandiera?")), "«sì» a «vuoi che te li prenoti?»: e' una prenotazione")
ver(not lo_fa_jack._cerca_e_basta(CHI("la prima", "Posso fare così:\n\n- Prenotare due posti per La locandiera\n- Guardare gli altri teatri\n\nQuale preferisci?")), "«la prima», e la prima era una prenotazione")
ver(not lo_fa_jack._cerca_e_basta(CHI("La locandiera", ELENCO + "Dimmi quale spettacolo e te lo prenoto.")), "«La locandiera», detto a «dimmi quale e te lo prenoto»")
ver(not lo_fa_jack._cerca_e_basta(CHI("prenotala", ELENCO + "Quale ti interessa?")), "«prenotala», detto da lui")

# ---- 3. ne ha detta una: solo quella
for chiede in ("che film danno stasera al Verdolini Bicocchina di Milano?", "guidami su verdolinicinemas.test a vedere gli orari di stasera alla Bicocchina a Milano"):
    r, volte = jack(Catena(), chiede, apri(), lambda m, t: "Ecco: Il faro spento alle 21:20 e Mare calmo alle 18:10 e alle 21:40." if "Mare calmo" in str(m) else PIGRA)
    ver([x for x in dict.fromkeys(aperte()) if x.startswith("/cinema/")] == ["/cinema/bicocchina-milano"], f"{chiede[:60]}: solo quella", FATTI)
r, volte = jack(Catena(), "che film danno stasera al Verdolini di Bologna?", apri(), lambda m, t: "Danno Un film di altrove alle 21:00." if "altrove" in str(m) else PIGRA)
ver([x for x in dict.fromkeys(aperte()) if x.startswith("/cinema/")] == ["/cinema/meridiana-bologna"], "una sede sola in quella citta': si apre quella", FATTI)
ver("alle 21:00" in r["reply"] and ("browser_leggi", "/cinema/meridiana-bologna") in FATTI, "l'orario l'AI l'ha detto senza leggere la pagina: la legge l'app, e la risposta arriva intera", (FATTI, r["reply"]))

# ---- 4. «domani»: le pagine si aprono su oggi, il giorno lo sceglie l'app in ognuna
def di_domani(messages, tools):
    detti = "\n".join(str(m["content"]) for m in messages if m.get("role") == "tool")
    return "\n".join(["Ecco che cosa danno domani a Milano:", "", "**Aurora**", "- Il faro spento: 20:15", "", "**Bicocchina**", "- Mare calmo: 21:05", "", "**Navigli**", "- Salsedine!: 19:35", "", "**Zara**", "- Notte a Verdolini: 22:45"]) if "LETTE" in detti and "20:15" in detti else PIGRA


for chiede in ("che film danno domani sera a Milano su verdolinicinemas.test?", "guidami a vedere che film danno giovedì 31 dicembre nei cinema Verdolini di Milano"):
    r, volte = jack(Catena(), chiede, apri(), di_domani)
    ver(len(sedi()) == 4 and sum(x.endswith("@gio 31 dic") for a, x in FATTI if a == "browser_leggi") == 4, f"{chiede[:60]}: le quattro sedi, ognuna sul giorno giusto", FATTI)
    ver(all(x in r["reply"] for x in ("20:15", "21:05", "19:35", "22:45")) and "18:30" not in r["reply"], f"{chiede[:60]}: e gli orari sono di quel giorno", r["reply"])
r, volte = jack(Catena(), "che film danno domani sera al Verdolini Navigli di Milano?", apri(), lazy("Domani sera al Navigli danno Salsedine! alle 19:35.", "19:35"), lazy("Domani sera al Navigli danno Salsedine! alle 19:35.", "19:35"))
ver(sedi() == ["/cinema/navigli-milano"] and ("browser_clicca", "/cinema/navigli-milano@gio 31 dic") in FATTI, "una sede sola: si apre, e si sceglie domani", FATTI)
# L'AI racconta gli orari di oggi, e lui voleva domani: nelle pagine non ci sono, e l'elenco giusto lo scrive l'app senza richiederlo (30/12/2026).
for chiede in ("guidami a vedere che film danno domani a Milano su verdolinicinemas.test", "che film danno domani a Milano su verdolinicinemas.test?"):
    r, volte = jack(Catena(), chiede, *([] if chiede.startswith("guidami") else [apri()]), ai)
    ver(all(x in r["reply"] for x in ("**Il faro spento** – 20:15", "**Mare calmo** – 21:05", "**Salsedine!** – 19:35", "**Notte a Verdolini** – 22:45")) and "18:30" not in r["reply"] and "19:20" not in r["reply"], f"{chiede[:44]}: gli orari di domani", r["reply"])
r, volte = jack(Catena(), "che film danno sabato e domenica a Milano su verdolinicinemas.test?", apri("/cinema"), "Ecco.", "Ecco.")
ver(not sedi(), "due giorni: li guarda l'AI, uno per uno", FATTI)

# ---- 5. quando non e' il caso
for chiede in ("quali cinema Verdolini ci sono a Milano?", "prenotami due posti per stasera al Verdolini di Milano", "compra due biglietti per Salsedine! a Milano", "che film ci sono in programmazione su verdolinicinemas.test?", "quanto costa la tessera di Verdolini Cinemas?"):
    r, volte = niente(Catena(), chiede, apri("/cinema"), "Va bene.", "Va bene.")
    ver(not PASSI, f"{chiede[:60]}: nessuna sede aperta dall'app", PASSI)


class Treni(Catena):
    CASA, TIT = "https://www.verdolinitreni.test", "Verdolini Treni"
    SEDI = [f"Verdolini Treni {s}" for s in ["Milano | Lecce", "Milano | Roma", "Roma | Bari", "Bologna | Como", "Torino | Milano"]]


r, volte = niente(Treni(), "a che ora parte il treno per Milano stasera?", apri("/cinema", "www.verdolinitreni.test"), "Va bene.", "Va bene.")
ver(not PASSI, "un treno per Milano non e' una sede", PASSI)


class Motore(Catena):
    """Lo stesso elenco, ma fra i risultati di una ricerca."""
    CASA = "https://duckduckgo.com"

    def fai(self, azione, a):
        return super().fai(azione, {**a, "url": "https://x.test/cinema"} if azione == "browser_apri" else a)


r, volte = niente(Motore(), "che film danno stasera a Milano?", [("pc_browser_apri", {"cosa": "film stasera milano verdolini", "mano": 1})], "Va bene.", "Va bene.", "Va bene.")
ver(not PASSI, "i risultati di una ricerca non sono sedi", PASSI)


# ---- 6. i negozi: orari e telefono cambiano, il prezzo di una cosa no
class Negozi(Catena):
    CASA, TIT = "https://www.verdolinicasa.test", "Verdolini Casa"
    MENU = [("Verdolini Casa", "/", ""), ("Offerte", "/offerte", ""), ("I nostri negozi", "/negozi", ""), ("Lavora con noi", "/lavora", "")]
    SEDI = [f"Verdolini Casa {s}" for s in ("Lecce", "Bari", "Milano Est", "Milano Ovest", "Roma", "Torino")]

    def dove_sta(self, sede):
        return "/cinema/" + sede.lower().replace("verdolini casa ", "").replace(" ", "-")

    def giorni(self):
        return []

    def pagine(self):
        di = {self.dove_sta(s): (f"{self.TIT} | {s}", self.MENU, [s, "Via dei Tigli 3", "Orari", "Lunedì - Sabato 9:00 - 20:30", "Domenica 10:00 - 20:00", "Telefono 0832 000000"]) for s in self.SEDI}
        return {"/": (self.TIT, self.MENU, ["OFFERTE DELLA SETTIMANA"]), "/negozi": (f"{self.TIT} | Negozi", [*self.MENU, *[(s, self.dove_sta(s), "") for s in self.SEDI]], ["TROVA IL TUO NEGOZIO"]), **di}


CASA = apri("/", "www.verdolinicasa.test")
for chiede, quali in {"a che ora chiude stasera il negozio Verdolini Casa di Lecce?": ["/cinema/lecce"], "mi dici il telefono del negozio Verdolini Casa di Bari?": ["/cinema/bari"], "che orari fanno domenica i negozi Verdolini Casa di Milano?": ["/cinema/milano-est", "/cinema/milano-ovest"]}.items():
    r, volte = jack(Negozi(), chiede, CASA, lazy("Il negozio è aperto dalle 10:00 alle 20:00; il telefono è 0832 000000.", "0832 000000"), lazy("Il negozio è aperto dalle 10:00 alle 20:00; il telefono è 0832 000000.", "0832 000000"))
    ver(sedi() == quali, f"{chiede[:60]}: aperti {len(quali)}", FATTI)
for chiede in ("quanto costa la lampada Aurora da Verdolini Casa a Lecce?", "cerca un tavolo sotto i 200 euro da Verdolini Casa, sono di Lecce"):
    r, volte = niente(Negozi(), chiede, CASA, "Va bene.", "Va bene.")
    ver(not PASSI, f"{chiede[:60]}: il prezzo non cambia da un negozio all'altro", PASSI)


# ---- 7. un elenco di citta': si entra nella sua, e da li' non si riparte
class PerCitta(Catena):
    CASA, TIT = "https://www.filmverdolini.test", "Film Verdolini"
    SEDI = ["Milano", "Roma", "Torino", "Lecce (3)", "Bari", "Como"]

    def dove_sta(self, sede):
        return "/cinema/" + sede.lower().split(" (")[0]

    def pagine(self):
        di = {self.dove_sta(s): (f"{self.TIT} | Cinema {s}", [*self.MENU, *[(x, self.dove_sta(x), "") for x in self.SEDI]], programma("Odeon", s.split(" (")[0], (FARO, ("2D", "7,90", "21:00")))) for s in self.SEDI}
        return {"/": (self.TIT, self.MENU, []), "/cinema": (f"{self.TIT} | Cinema", [*self.MENU, *[(s, self.dove_sta(s), "") for s in self.SEDI]], []), **di}


r, volte = jack(PerCitta(), "che film danno stasera a Lecce?", apri("/", "www.filmverdolini.test"), lazy("Stasera all'Odeon di Lecce danno Il faro spento alle 21:00.", "21:00"))
ver(sedi() == ["/cinema/lecce"] and aperte().count("/cinema/lecce") == 1, "l'elenco delle citta': si entra in quella, una volta", FATTI)


# ---- 7b. e in quella citta' la catena ne ha uno solo: il programma l'app l'ha capito, e la risposta la scrive lei (cinelandia.it, «Como», 31/12/2026: con un'AI piccola, «Hai già visto tutti i film e gli orari»)
class UnoPerCitta(PerCitta):
    NOME = "Cinema Filmverdolini {} | Cinema, fast food"

    def pagine(self):
        di = {self.dove_sta(s): (self.NOME.format(s.split(" (")[0]), [*self.MENU, ("Prenota biglietto", "/b", "")], programma("Filmverdolini", s.split(" (")[0], (FARO, ("2D", "7,90", "17:00", "21:00")), ("Salsedine!", ("2D", "7,90", "19:20")))) for s in self.SEDI}
        return {**super().pagine(), **di}


class UnPortale(UnoPerCitta):
    NOME = "Programmazione dei cinema a {} - Film Verdolini"   # parla di tutti: li' dentro ce ne possono essere tanti


PIGRO = "Hai già visto tutti i film e gli orari nella risposta precedente."
for chiede, prima in (("che film danno stasera a Lecce?", []), ("Lecce", [{**PRIMA[0], "content": "guidami a vedere che film danno stasera su filmverdolini.test"}, PRIMA[1]])):
    r, volte = jack(UnoPerCitta(), chiede, apri("/", "www.filmverdolini.test"), PIGRO, PIGRO, prima=prima)
    ver(sedi() == ["/cinema/lecce"] and r["reply"].split("\n")[0] == "Ecco che cosa c'è in programma stasera (Cinema Filmverdolini Lecce, 30 dicembre):" and "- **Il faro spento** – 21:00 (7,90 €)" in r["reply"] and "- **Salsedine!** – 19:20 (7,90 €)" in r["reply"] and "17:00" not in r["reply"],
        f"«{chiede}», e nella sua citta' ce n'e' uno solo: la risposta e' gia' pronta", (sedi(), r["reply"]))
r, volte = jack(UnPortale(), "che film danno stasera a Lecce?", apri("/", "www.filmverdolini.test"), *["Stasera a Lecce danno **Il faro spento** alle 21:00 e **Salsedine!** alle 19:20."] * 3)
ver("Ecco che cosa c'è in programma" not in r["reply"] and "21:00" in r["reply"], "la pagina di tutti i cinema di una citta' resta all'AI", r["reply"])


# ---- 8. il sito di un cinema solo: gli orari sono gia' li'
class Uno(Catena):
    CASA, TIT = "https://www.cinemaverdolini.test", "Cinema Verdolini"
    MENU = [("Cinema Verdolini", "/", ""), ("Programmazione", "/programmazione", ""), ("Cinema", "/cinema", ""), ("Contatti", "/contatti", "")]


r, volte = niente(Uno(), "che film danno stasera al Verdolini di Lecce?", apri("/", "www.cinemaverdolini.test"), "Va bene.", "Va bene.")
ver(not PASSI, "«Programmazione» c'e' gia': «Cinema» non si apre", PASSI)


# ---- 8b. ha scritto «Milano» in una ricerca che non risponde: l'indirizzo lo dice, la pagina no
class Muta(Catena):
    def elenco(self, cerca=""):
        return super().elenco(cerca).replace(f"({self.CASA}/)", f"({self.CASA}/?q=Milano)", 1)


r, volte = jack(Muta(), "guidami a vedere che film danno stasera a Milano su verdolinicinemas.test", apri(), ai)
ver(len(sedi()) == 4, "«?q=Milano» nell'indirizzo non vuol dire esserci arrivati", FATTI)

# ---- 8c. e' gia' nella pagina di quella che ha detto lui, e sotto ci sono le altre di Milano
class Vicini(Catena):
    def pagine(self):
        tutte = super().pagine()
        return {d: (t, [*v, *[(s, self.dove_sta(s), "") for s in self.SEDI if s.endswith("| Milano") and self.dove_sta(s) != d]], r) if d.startswith("/cinema/") else (t, v, r) for d, (t, v, r) in tutte.items()}


r, volte = niente(Vicini(), "che film danno stasera al Verdolini Bicocchina di Milano?", apri("/cinema/bicocchina-milano"), lazy("Il faro spento alle 21:20.", "21:20"))
ver(not PASSI, "ha detto Bicocchina, ed e' li': le altre non si aprono", PASSI)
r, volte = niente(Vicini(), "che film danno stasera nei cinema Verdolini di Milano?", apri("/cinema/bicocchina-milano"), lazy("Ecco.", "LETTE"))
ver(len(sedi()) == 4, "ha detto Milano, e l'AI ne ha aperta una: si leggono anche le altre", FATTI)

# ---- 9. la risposta sbagliata la corregge l'app, cinema per cinema
STORTA = "Stasera a Milano:\n\n**Aurora**\n- Il faro spento: 21:20\n- Salsedine!: 19:20, 22:00\n\n**Bicocchina**\n- Il faro spento: 18:30\n- Mare calmo: 18:10, 21:40\n\n**Navigli**\n- Salsedine!: 20:40\n\n**Zara**\n- Notte a Verdolini: 19:00, 22:30"
r, volte = jack(Catena(), "guidami a vedere che film danno stasera a Milano su verdolinicinemas.test", apri(), STORTA)
ver("18:30" in r["reply"].partition("Bicocchina")[0] and "21:20" in r["reply"].partition("Bicocchina")[2] and "18:30" not in r["reply"].partition("Bicocchina")[2], "gli orari scambiati fra due cinema tornano al loro posto", r["reply"])

# ---- 9a. le quattro ci sono, ma sotto a una mancano dei film; e quello che restava dei cinema, sotto all'elenco (30/12/2026, con un'AI vera)
def meta(coda="", salta=("Salsedine!",)):
    """La stessa risposta, senza un film alla prima sede."""
    def risponde(messages, tools):
        intera = ai(messages, tools)
        if intera == PIGRA:
            return intera
        capo, sep, resto = intera.partition("**Verdolini Cinemas Bicocchina**")
        return "\n".join(r for r in capo.split("\n") if not any(t in r for t in salta)) + sep + resto + coda
    return risponde


DA_SOLA, programma_film.gia_pronta = programma_film.gia_pronta, lambda _stato: ""   # quando l'elenco lo scrive lei (gliel'ha chiesto in un modo che l'app non capisce)
r, volte = jack(Catena(), "che film danno stasera a Milano su verdolinicinemas.test? con gli orari", apri(), meta())
aurora = r["reply"].partition("Aurora")[2].partition("Bicocchina")[0]
ver("Salsedine!" in aurora and "19:20" in aurora and "22:00" in aurora and "Zara" in r["reply"] and r["reply"].count("Salsedine!") == 2, "un film saltato sotto a un cinema: lo rimette l'app, coi suoi orari", r["reply"])
AVANZI = ("\n\n- **Verdolini Cinemas Bicocchina | Milano** – 2 film, orari simili.\n- **Verdolini Cinemas Zara | Milano** – 1 film, biglietti a 9,90€ per molti spettacoli.\n- Verdolini Cinemas Navigli: parcheggio gratuito dietro il cinema."
          "\n\nOgni pagina mostra titolo, orari, prezzo e la possibilità di scegliere giorno e orario.\n\nVuoi che ti dica orari precisi per un film in particolare o che confronti due cinema?")
r, volte = jack(Catena(), "che film danno stasera a Milano su verdolinicinemas.test? con gli orari", apri(), meta(AVANZI))
ver("orari simili" not in r["reply"] and "per molti spettacoli" not in r["reply"] and "Ogni pagina" not in r["reply"] and "orari precisi" not in r["reply"], "sotto all'elenco non resta il riassunto dei cinema", r["reply"])
ver("parcheggio gratuito" in r["reply"] and "Salsedine!" in r["reply"].partition("Aurora")[2].partition("Bicocchina")[0], "il parcheggio invece resta", r["reply"])
r, volte = jack(Catena(), "che film danno stasera a Milano su verdolinicinemas.test? con gli orari", apri(), ai)
ver(r["reply"].count("- Salsedine!: ") == 2, "quando li ha detti tutti, l'elenco resta quello suo", r["reply"])
programma_film.gia_pronta = DA_SOLA
for chiede, si, no in (("a che ora danno Il faro spento stasera a Milano su verdolinicinemas.test?", ("Aurora", "18:30", "20:10", "Bicocchina", "21:20", "Niente di quello che cerchi, invece, da **Verdolini Cinemas Navigli, Milano** e **Verdolini Cinemas Zara, Milano**."), ("Mare calmo", "Salsedine")),
                       ("che film danno domani a Milano su verdolinicinemas.test?", ("31 dicembre", "Aurora", "Navigli", "Zara"), ("stasera", "30 dicembre", "22:30"))):
    r, volte = jack(Catena(), chiede, apri(), "I dati ce li hai già.")
    ver(all(x in r["reply"] for x in si) and not any(x in r["reply"] for x in no) and not volte, f"«{chiede[:50]}…»: lo scrive l'app, tutto", (len(volte), r["reply"]))
for chiede in ("qual è il film più bello stasera a Milano su verdolinicinemas.test?", "che film per bambini danno stasera a Milano su verdolinicinemas.test?", "che film danno stasera a Milano su verdolinicinemas.test e quanto costa il parcheggio?",
               "che film danno stasera a Milano su verdolinicinemas.test? scrivimi un messaggio da mandare agli amici"):
    r, volte = jack(Catena(), chiede, apri(), ai)
    ver(volte, f"«{chiede[:70]}…»: vuole altro, e risponde l'AI", r["reply"][:200])
programma_film.gia_pronta = lambda _stato: ""
DUE = [{"titolo": f"Verdolini Cinemas {s} | Milano", "giorno": (30, 12), "piu_cinema": False, "parole": frozenset(("verdolini", "cinemas", s.lower(), "milano")), "film": {FARO: [((21, 30), "2D", "7,90")], "Salsedine!": [((19, 20), "2D", "7,90")]}} for s in ("Aurora", "Navigli")]
SENZA = f"**Verdolini Cinemas Aurora**\n- {FARO}: 21:30\n\n**Verdolini Cinemas Navigli**\n- {FARO}: 21:30\n- Salsedine!: 19:20"
for ora, manca in ((17, True), (22, False)):
    cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 30, ora))
    ver(programma_film._film_saltati(SENZA, DUE, "che film danno stasera a Milano", datetime.date(2026, 12, 30)) is manca, f"alle {ora} un film delle 19:20 che non ha detto {'manca' if manca else 'e` gia` cominciato, e va bene cosi`'}")
ver(programma_film._film_saltati(SENZA, DUE, "che film danno domani a Milano", datetime.date(2026, 12, 31)) and not programma_film._film_saltati(SENZA, DUE, "dimmi un film bello da vedere stasera a Milano", datetime.date(2026, 12, 30)), "domani si', a qualunque ora; se voleva un consiglio no")
cerca_bene.ADESSO.set(None)

programma_film.gia_pronta = DA_SOLA

# ---- 9b. riletto il 30/12/2026: i giorni scritti in altri modi, l'elenco delle sedi con altre parole, e «Lecce Centro» quando le sedi sono due
import datetime  # noqa: E402
DOM, CAPO = datetime.date.fromordinal(N.cerca_bene.oggi_da_lui().toordinal() + 1), datetime.date.fromordinal(N.cerca_bene.oggi_da_lui().toordinal() + 2)
NOMI, MESI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(), "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
for nome, giorno, voluto in ((NOMI[DOM.weekday()], DOM, True), (NOMI[DOM.weekday()].capitalize(), CAPO, False), (NOMI[CAPO.weekday()][:3], CAPO, True), (f"{NOMI[DOM.weekday()][:3]}, {DOM.day} {MESI[DOM.month - 1][:3]}", DOM, True), (f"{DOM.day:02}.{DOM.month:02}", DOM, True), (f"{DOM.day}-{DOM.month}-{DOM.year}", DOM, True),
                             (f"{DOM.day} {MESI[DOM.month - 1][:3]} (12 film)", DOM, True), (f"{DOM:%A}, {DOM:%B} {DOM.day}", DOM, True), ("Mare calmo", DOM, None), ("Acquista", DOM, None), ("21.30", DOM, False if DOM.day != 21 else None)):
    ver(N._e_del_giorno(nome, giorno) is voluto or nome == "21.30" and not N._e_del_giorno(nome, giorno), f"un giorno: «{nome}» → {voluto}", N._e_del_giorno(nome, giorno))
for nome, giorno, voluto in (("martedì 5 gennaio", (2027, 1, 5), True), ("mar 5", (2027, 1, 5), True), ("Martedì 8 dicembre 2026", (2026, 12, 31), False), ("mar 5", (2027, 3, 5), False), ("March 5", (2027, 3, 5), True), ("Tue, Mar 2", (2027, 3, 2), True), ("Dec 31", (2026, 12, 31), True), ("Novità 5", (2026, 11, 5), None), ("Vento 2 (costa 39,90 €)", (2027, 4, 2), None)):   # «martedì 8» non e' «March 8»
    ver(N._e_del_giorno(nome, datetime.date(*giorno)) is voluto, f"un giorno: «{nome}» per il {giorno} → {voluto}", N._e_del_giorno(nome, datetime.date(*giorno)))
for voce, film, voluto in (("Cinema e orari", True, True), ("Seleziona cinema", True, True), ("Negozi e orari", False, True), ("Cambia negozio", False, True), ("Sedi e contatti", False, True), ("Le nostre farmacie", False, True), ("Film al cinema", True, False), ("Regala il cinema", True, False), ("Negozio online", False, False), ("Ritira in negozio", False, False), ("Le nostre offerte", False, False)):
    ver(N._porta_alle_sedi(voce, "x", film) is voluto, f"porta alle sedi: «{voce}» → {voluto}")
DUE_SEDI = ["Verdolini Lecce Centro", "Verdolini Lecce Surbo"]
for chiesto, voluto in (("orari del verdolini di lecce centro", DUE_SEDI[:1]), ("orari del verdolini di surbo a lecce", DUE_SEDI[1:]), ("orari dei verdolini di lecce", [])):
    ver(N._di_quale(DUE_SEDI, N._parole(chiesto), {"lecce"}) == voluto, f"quale delle due: «{chiesto}»", N._di_quale(DUE_SEDI, N._parole(chiesto), {"lecce"}))

# ---- 10. in tappe: ogni tappa ha la sua citta'
ver("della_citta" in tappe._DELLA_TAPPA, "alla tappa dopo si ricomincia")

# ---- 11. il posto l'ha gia' detto: non glielo si ridà da scegliere
# Li ha letti tutti e quattro, e l'AI ne racconta due; o sbaglia una cifra: «21:45» per «21:30». L'elenco giusto lo scrive l'app, subito (30/12/2026).
MILANO = "guidami a vedere che film danno stasera a Milano su verdolinicinemas.test"
DUE = "Stasera a Milano:\n\n**Aurora**\n- Il faro spento: 18:30, 20:10, 21:30\n- Salsedine!: 19:20, 22:00\n\n**Bicocchina**\n- Il faro spento: 21:20\n- Mare calmo: 18:10, 21:40\n\nVuoi vedere anche gli altri cinema?"
programma_film.gia_pronta = lambda _stato: ""
r, volte = jack(Catena(), MILANO, apri(), DUE)
ver(all(x in r["reply"] for x in ("Navigli", "20:40", "Zara", "19:00, 22:30", "Aurora", "18:10, 21:40")) and "altri cinema" not in r["reply"], "ne ha saltati due: ci sono tutti e quattro", r["reply"])
QUATTRO = DUE.split("\n\nVuoi")[0] + "\n\n**Navigli**\n- Salsedine!: 20:40\n\n**Zara**\n- Notte a Verdolini: 19:00, 22:30"
r, volte = jack(Catena(), MILANO, apri(), QUATTRO)
ver(r["reply"] == QUATTRO, "se ci sono tutti e sono giusti, la risposta non si tocca", r["reply"])
r, volte = jack(Catena(), MILANO, apri(), QUATTRO.replace("20:10, 21:30", "20:10, 21:45"))
ver("21:45" not in r["reply"] and "21:30" in r["reply"] and "20:40" in r["reply"], "una cifra sbagliata in mezzo a tante giuste: corretta", r["reply"])
r, volte = jack(Catena(), "a che ora danno Il faro spento stasera a Milano su verdolinicinemas.test?", apri(), "Il faro spento:\n\n- **Aurora**: 18:30, 20:10, 21:30")
ver("Bicocchina" in r["reply"] and "21:20" in r["reply"] and "Mare calmo" not in r["reply"] and "Zara" not in r["reply"], "un film solo: tutti i cinema dove c'e', e nessun altro film", r["reply"])

programma_film.gia_pronta = DA_SOLA
CHIESTO = "guidami a vedere i film in inglese su verdolinicinemas.test e dimmi quali danno a Milano"


def stato(chiesto=CHIESTO, prima=(), **altro):
    chi = ("browser", "PC1", "1")
    return {"chiesto": chiesto, "user_message": chiesto, "detti_prima": list(prima), "messages": [{"role": "user", "content": chiesto}], "sul_pc": True, "luogo_pc": "PC1", "modo": "auto",
            "nomi_attivi": ["pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi", "pc_browser_scrivi", "ricerca_web"], "browser_dove": {"1": "verdolinicinemas.test"}, "elenco_davanti": chi, "dove_pc": {chi: "https://www.verdolinicinemas.test/film-in-inglese"},
            "elenchi_pc": {chi: {2: ("link", "Cinema", ""), 3: ("pulsante", "Film", ""), 12: ("link", "Il faro spento in XL, 2D", ""), 13: ("link", "Mare calmo in 2D", "")}},
            "letti_pc": ["Mano 1: «Verdolini Cinemas | Film in inglese» (https://www.verdolinicinemas.test/film-in-inglese)\nCinema\nFilm\nIl faro spento"], "premuti": {"film"}, **altro}


INIZIO = "I film in lingua originale di oggi sono:\n\n- **Il faro spento** – XL, 2D\n- **Mare calmo** – 2D\n- **Salsedine!** – 2D\n\n"
# le due risposte vere del 30/12, coi nomi cambiati, e altre fatte allo stesso modo
for coda in ("Per sapere in quali sale di Milano danno questi film e a che orari, apri uno di questi link e poi scegli il cinema di Milano. Vuoi che apro uno di questi film per vedere i cinema e gli orari a Milano?",
             "Per sapere dove e a che ora danno questi film a Milano devi aprire il film che ti interessa e scegliere il cinema di Milano. Quale film ti interessa?",
             "Per vedere gli orari a Milano, clicca sul film e scegli una sala di Milano.", "Vuoi che apra uno di questi film per vedere gli orari dei cinema di Milano?", "To see the showtimes in Milan, open one of these films and choose a Milan cinema."):
    ver(lo_fa_jack.lasciate(stato(), INIZIO + coda), f"torna indietro: «{coda[:80]}…»")
r, volte = jack(Catena(), CHIESTO, apri("/film"), INIZIO + "Per sapere dove danno questi film a Milano devi aprire il film che ti interessa e scegliere il cinema di Milano. Quale film ti interessa?", ai)
ver("scegliere il cinema" not in r["reply"] and "Zara" in r["reply"], "una richiesta intera: va avanti lui, fino agli orari", r["reply"])
for chiesto, coda in (("guidami a vedere che film danno stasera su verdolinicinemas.test", "Per vedere gli orari devi scegliere un cinema (Aosta, Como, Milano…): dimmi quale."), ("guidami a vedere che film danno stasera su verdolinicinemas.test", "In quale città vuoi vederli? Per esempio Milano, Lecce o Bari."),
                      (CHIESTO, "Quale cinema di Milano ti interessa?"), (CHIESTO, "A Milano li danno all'Aurora: Il faro spento alle 20:10."), ("prenotami due biglietti per Il faro spento a Milano", "Per prenotare a Milano devi confermare tu il pagamento: apri la pagina e premi «Paga».")):
    ver(not [x for x in lo_fa_jack.lasciate(stato(chiesto), INIZIO + coda) if lo_fa_jack._il_posto_l_ha_detto(stato(chiesto), x, lo_fa_jack._liscio(x))], f"questa resta: «{coda[:80]}»", lo_fa_jack.lasciate(stato(chiesto), INIZIO + coda))


# ---- a Roma quel sito ne ha quattro, e gli ultimi due non si vedono nell'elenco (ucicinemas.it, 30/12/2026: ne ha letti due, e RomaEst non compariva)
class ARoma(Catena):
    SEDI = [f"Verdolini Cinemas {x}" for x in ["Parco Aurorina | Roma", *[a for a in ALTRE if "Roma" not in a][:28], "Porta di Roma | Roma", "Luxe Maximo | Roma", "Roma Est | Roma"]]
    PROGRAMMI = {"Aurorina": programma("Parco Aurorina", "Roma", (FARO, ("2D", "7,90", "18:30", "21:30"))), "Roma": programma("Porta di Roma", "Roma", ("Salsedine!", ("2D", "8,90", "19:10", "21:10"))),
                 "Maximo": programma("Luxe Maximo", "Roma", ("Mare calmo", ("2D", "9,90", "20:15", "22:05"))), "Est": programma("Roma Est", "Roma", ("Notte a Verdolini", ("2D", "7,50", "20:50", "23:20")))}


DUE = "Ecco che cosa danno stasera a Roma:\n\n**Verdolini Cinemas Parco Aurorina**\n- Il faro spento: 21:30\n\n**Verdolini Cinemas Porta di Roma**\n- Salsedine!: 21:10"
for chiede in ("che film danno stasera a Roma su verdolinicinemas.test? solo quelli dopo le 21", "guidami a vedere che film danno stasera a Roma su verdolinicinemas.test dopo le 21"):
    r, volte = jack(ARoma(), chiede, apri(), lambda m, t: DUE if "LETTE" in str(m) else PIGRA)
    ver(sedi() == ["/cinema/parco-aurorina-roma", "/cinema/porta-di-roma-roma", "/cinema/luxe-maximo-roma", "/cinema/roma-est-roma"], f"{chiede[:60]}: le legge tutte e quattro", FATTI)
    ver("Roma Est" in r["reply"] and "23:20" in r["reply"] and "22:05" in r["reply"] and "20:50" not in r["reply"] and "18:30" not in r["reply"], f"{chiede[:60]}: e quelli saltati dall'AI ci sono, dalle 21 in poi", r["reply"])
for chiede, dove, ora in (("che film danno stasera al Verdolini Roma Est?", "roma-est-roma", "20:50"), ("guidami a vedere che film danno stasera al Verdolini RomaEst", "roma-est-roma", "20:50"), ("che film danno stasera al verdolini roma est", "roma-est-roma", "20:50"), ("guidami a vedere che film danno stasera al verdolini romaest", "roma-est-roma", "20:50"),
                          ("che film danno stasera al verdolini porta di roma", "porta-di-roma-roma", "19:10"), ("orari di stasera al Verdolini Maximo di Roma", "luxe-maximo-roma", "20:15"), ("che film danno stasera al Parco Aurorina di Roma?", "parco-aurorina-roma", "18:30")):
    r, volte = jack(ARoma(), chiede, apri(), lambda m, t: f"Stasera il primo film è alle {ora}." if f"{ora}" in str(m) else [("pc_browser_leggi", {"mano": 1})] if sedi() else PIGRA)
    ver(sedi() == [f"/cinema/{dove}"], f"«{chiede}»: solo quella", FATTI)
    ver(ora in r["reply"] and not [x for x in ("Porta di Roma", "Parco Aurorina", "Luxe Maximo", "Roma Est") if x in r["reply"] and x.lower().replace(" ", "-") not in dove], f"«{chiede}»: e gli altri cinema nella risposta non ci sono", r["reply"])
r, volte = jack(ARoma(), "che film danno a Roma e stasera a che ora?", apri(), lambda m, t: DUE if "LETTE" in str(m) else PIGRA)
ver(len(sedi()) == 4, "«a Roma e stasera» non e' «Roma Est»", FATTI)

# Le pagine gia' lette si ridanno una volta, senza riaprirle: con un'AI vera, letti i quattro cinema di Roma, li ha richiesti altre cinque volte, e l'app rispondeva «in questa pagina non c'e'…» (30/12/2026)
programma_film.gia_pronta = lambda _stato: ""
DI_NUOVO = [("pc_ognuno", {"dove": "browser", "mano": 1, "fai": "leggi", "voci": ["Parco Aurorina Roma", "Porta di Roma Roma", "Verdolini Cinemas Roma Est | Roma"]})]
for insiste in (1, 2):   # la seconda volta basta dirglielo
    QUANTE = []

    def cocciuta(m, t):
        QUANTE.append(len(FATTI))
        return DI_NUOVO if str(m).count("QUESTE PAGINE LE HAI GIA' LETTE") < insiste else DUE
    r, volte = jack(ARoma(), "che film danno stasera a Roma su verdolinicinemas.test? solo quelli dopo le 21", apri(), cocciuta)
    ridate = [m["content"] for m in volte[-1] if m["role"] == "tool" and str(m["content"]).startswith("QUESTE PAGINE LE HAI GIA' LETTE")]
    ver(len(ridate) == insiste and all(x in ridate[0] for x in ("Il faro spento", "Salsedine!", "Notte a Verdolini", "23:20")) and (insiste == 1 or len(ridate[1]) < 400), f"chieste di nuovo {insiste} volte: eccole tutte, una volta sola", (len(ridate), [str(m["content"])[:200] for m in volte[-1] if m["role"] == "tool"][-2:]))
    ver(len(set(QUANTE)) == 1, "  e nel browser non si e' riaperto niente", QUANTE)
ver("23:20" in r["reply"] and "22:05" in r["reply"], "  e la risposta e' completa", r["reply"])
INVENTATO = [("pc_gnz", {"nomi": "[]"})]   # uno strumento che non esiste, e poi di nuovo le stesse pagine: con un'AI vera otto errori di fila e due minuti (30/12/2026)
r, volte = jack(ARoma(), "che film danno stasera a Roma su verdolinicinemas.test?", apri(), lambda m, t: DUE if "QUESTE PAGINE LE HAI GIA' LETTE" in str(m) else DI_NUOVO if "Nessuno strumento si chiama" in str(m) else INVENTATO if "LETTE" in str(m) else PIGRA)
ver("QUESTE PAGINE LE HAI GIA' LETTE" in str(volte[-1]) and "in questa pagina non c'e'" not in str(volte[-1]) and len(sedi()) == 4, "chiamato uno strumento che non esiste, le pagine gia' lette si ridanno lo stesso", [str(m["content"])[:120] for m in volte[-1] if m["role"] == "tool"][-3:])
programma_film.gia_pronta = DA_SOLA
r, volte = jack(ARoma(), "che film danno stasera a Roma su verdolinicinemas.test? solo quelli dopo le 21", apri(), "Non manca nulla: tutti i dati sui film di Roma sono già in memoria.")
ver("23:20" in r["reply"] and "22:05" in r["reply"] and "dalle 21:00 in poi" in r["reply"] and not volte, "«solo quelli dopo le 21»: li scrive l'app, e l'AI non c'entra piu' niente", (len(volte), r["reply"]))
from app import per_ognuno  # noqa: E402
LETTE_2 = ("pc_ognuno", '{"fai": "leggi"}', "LETTE 2 PAGINE, una per una")
for poi, vale in (((), True), ((("pc_browser_elementi", "{}", "Browser di Jack"),), True), ((("pc_ognuno", "{}", "Errore: in questa pagina non c'e'"),), True), ((("pc_browser_clicca", '{"nome": "Salva"}', "Cliccato"),), False), ((("pc_ognuno", '{"fai": "compila"}', "REGISTRATE 3 RIGHE"),), False)):
    gia = {"ognuno_gia": {"nomi": ["Verdolini Cinemas Parco Aurorina | Roma", "Verdolini Cinemas Roma Est | Roma"], "testo": "LETTE 2 PAGINE", "cerca": ""}, "fatti_pc": [LETTE_2, *poi]}
    ver(per_ognuno._gia_lette(gia, ["Porta di Roma"]) == "" and per_ognuno._gia_lette(gia, []) == "" and per_ognuno._gia_lette(gia, ["Roma Est"], "prezzo") == "", "una pagina mai letta, o una parola nuova da cercare: si apre come sempre")
    ver(("LETTE 2 PAGINE" in per_ognuno._gia_lette(gia, ["Roma Est", "parco aurorina"])) == vale, f"dopo {poi[0][0] if poi else 'niente'}: {'vale quello che ha letto' if vale else 'si rileggono davvero'}")
ver(per_ognuno._gia_lette({"ognuno_gia": {"nomi": ["Roma Est"], "testo": "LETTE 1", "cerca": ""}, "fatti_pc": []}, ["Roma Est"]) == "", "se non si sa che cosa ha fatto dopo, si rilegge")
esci()
