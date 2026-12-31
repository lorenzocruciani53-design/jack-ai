"""MYmovies nelle prime ore dopo mezzanotte non ha ancora i film del giorno, e il sito di un cinema a volte non fa entrare Jack: si va su comingsoon.it. Li' gli orari stanno nella pagina di ogni cinema (31/12/2026).

Con un'AI vera, a Pescara: «la pagina elenca i 12 film in programmazione, ma non li distribuisce per cinema e orario: prova a cercare sul sito del cinema». E a Bologna venticinque domande all'AI per aprire la pagina di un cinema solo.
Qui le pagine sono fatte come quelle vere (righe, pulsanti, «3 Cinema a …»); cinema, film e persone sono inventati."""
from richiesta_intera import FATTI, Sito, esci, jack, oggi_e, ver, visti

from app import nella_sua_citta as N, programma_film as F

oggi_e(2026, 12, 30, 17)   # un mercoledi', alle cinque del pomeriggio
MYM, CS = "https://www.mymovies.it/cinema/lecce/", "https://www.comingsoon.it/cinema/lecce/"
MENU = [("menu", CS, ""), ("ComingSoon.it", "https://www.comingsoon.it/", ""), ("cerca", CS, ""), ("Home", "https://www.comingsoon.it/", ""), ("Cinema", CS, ""), ("Trova Cinema", "https://www.comingsoon.it/cinema/trovacinema/", "")]
VOCI_DI_TESTA = ["Film", "Serie TV", "TV", "Streaming", "Vip", "Trova cinema", "Italia", "Roma", "Milano", "Bologna", "Home", "Cinema", "Trova Cinema"]
FARO, SALE, NONNA = ("Il faro spento", "The Dead Lighthouse", "97 Minuti"), ("Salsedine!", "Salsedine!", "110 Minuti"), ("Nonna al volante", "Nonna al volante", "")


def scheda(film):
    titolo, originale, dura = film
    return [titolo, f"( {originale} )", "Genere: Commedia", *([f"Durata: {dura}"] if dura else []), "Uscita al cinema: 25/12/2026", "Cast: Bianca Verdolini, Fulvio Aurora", "Scheda Film", "Trailer"]


def di_un_cinema(nome, *film, chiuso=False):
    righe = [*VOCI_DI_TESTA, "Lecce", nome, f"Cinema {nome}", "Via del Faro 7 - Lecce , LE - telefono: 0832000000", f"Qui trovi gli orari dei film in programmazione al Cinema {nome}.", "."]
    righe += ["La programmazione delle sale cinematografiche è temporaneamente sospesa.", "-->"] if chiuso else []
    righe += ["Vota il cinema +", f"Come raggiungere il Cinema {nome}"] + ([] if chiuso else [f"Film in programmazione Cinema {nome} :", "scopri gli orari e acquista il biglietto"])
    for f, *sale in film:
        righe += [*scheda(f), "Orari e prezzi", *[r for i, ore in enumerate(sale, 1) for r in (f"Sala {i} | Posti 1{i}0", ore)], "Acquista biglietto e vedi tutte le date", "Trova in altri cinema a Lecce"]
    return (f"Cinema {nome} film in programmazione orari sale", [*MENU, ("Trova in altri cinema a Lecce", CS, "")], [*righe, f"Informazioni su Cinema {nome}", "Il primo spettacolo disponibile inizia alle 11.00 e l'ultimo spettacolo viene proiettato alle 23.05.", "©2001 - 2026"])


class DueSiti(Sito):
    """MYmovies senza i film di oggi, e comingsoon coi cinema della citta'."""
    CASA = ""
    VICINI = {"Lecce": ["Aurora", "Multisala Lumiere", "Sant'Oronzo"], "Lequile": ["Verdolini Space"]}
    CINEMA = {"Aurora": di_un_cinema("Aurora", (FARO, "11.35 / 7,90€ - 18.20 / 7,90€ - 21.45 / 7,90€", "22.30 / 7,90€"), (SALE, "20.00 / 8,50€")), "Multisala Lumiere": di_un_cinema("Multisala Lumiere", (FARO, "17.00 / 6,00€ - 21.10 / 6,00€"), (NONNA, "19.15 / 6,00€")),
              "Sant'Oronzo": di_un_cinema("Sant'Oronzo", chiuso=True), "Verdolini Space": di_un_cinema("Verdolini Space", (SALE, "11.00 / 9,90€ - 21.30 / 9,90€"))}

    def pagine(self):
        niente = ["Home", "Cinema", "Programmazione nelle sale cinematografiche di Lecce e provincia: i film, gli orari e i cinema di oggi, i trailer, le recensioni e il voto del pubblico.", "Non sono presenti film in programmazione oggi a Lecce.", "Cambia città", "Provincia", "Tutti i film al cinema", "Prossimamente al cinema", "Film imperdibili stasera in TV"]
        citta = ["Cinema Lecce", "Palinsesto di tutti i film in programmazione attualmente o di prossima uscita nei cinema di Lecce e provincia con informazioni, orari, sale cinematografiche.", "Film a Lecce", "Cinema a Lecce"]
        for dove, nomi in self.VICINI.items():
            citta += [f"{len(nomi)} Cinema a {dove}", *nomi]
        citta += ["   TUTTI I CINEMA   ", "Trova i cinema in altre province", "Scegli città", "Roma", "Milano", f"3 Film a Lecce e provincia", *scheda(FARO), *scheda(SALE), *scheda(NONNA)]
        return {MYM: ("Cinema Lecce: programmazione nelle sale | MYmovies.it", [("Home", MYM, "")], niente), MYM + "provincia/": ("Cinema provincia di Lecce: programmazione nelle sale | MYmovies.it", [("Home", MYM, "")], niente),
                CS: ("Cinema Lecce", [*MENU, ("Film a Lecce", CS, ""), ("Cinema a Lecce", CS, "Film a Lecce"), *[(n, self.di(n), "") for nomi in self.VICINI.values() for n in nomi], ("TUTTI I CINEMA", "https://www.comingsoon.it/cinema/trovacinema/", ""), ("Scheda Film", CS, "Il faro spento")], [*VOCI_DI_TESTA, "Lecce e provincia", *citta]),
                **{self.di(n): p for n, p in self.CINEMA.items()}}

    @staticmethod
    def di(nome):
        return f"{CS}{nome.lower().replace(' ', '-').replace(chr(39), '-')}/1{len(nome)}/"

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.dove = str(a.get("url") or "").rstrip("/") + "/"
        elif azione == "browser_clicca":
            dove = next((u for n, u, _g in self.voci if n == a.get("nome")), None)
            if dove is None:
                return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
            self.dove = dove
        FATTI.append((azione, self.dove))
        titolo, voci, righe = self.pagine().get(self.dove) or ("Pagina non trovata", MENU, ["Pagina non trovata"])
        self.voci = voci
        if azione == "browser_leggi":
            return f"Mano 1: «{titolo}» ({self.dove})\n" + "\n".join(righe)
        testa = f"Browser di Jack, mano 1: «{titolo}» ({self.dove}). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n"
        return testa + "\n".join(f"{i}. link: {n}" + (f" (di: {g})" if g else "") for i, (n, _u, g) in enumerate(voci, 1) if str(a.get("cerca") or "").casefold() in n.casefold()) + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe[:12])


PIGRA = "La pagina elenca i film in programmazione, ma non gli orari: prova a cercare sul sito del cinema che ti interessa."


def aperti():
    return [x for a, x in FATTI if a in ("browser_apri", "browser_clicca")]


def di_comingsoon():
    return [x.removeprefix(CS) for x in aperti() if x.startswith(CS) and x != CS]


# ---- 1. tutti i cinema della citta', e quelli intorno se in tutto sono pochi: li apre, li legge e risponde l'app
r, volte = jack(DueSiti(), "che film danno stasera a Lecce", *[PIGRA] * 6)
ver(not volte, "all'AI non si chiede niente", len(volte))
ver(di_comingsoon() == ["aurora/16/", "multisala-lumiere/117/", "sant-oronzo/111/", "verdolini-space/115/"], "li apre tutti e quattro, una volta ciascuno", di_comingsoon())
ver(r["reply"] == "Ecco che cosa c'è in programma stasera (30 dicembre):\n\n**Aurora**\n- **Il faro spento** – 18:20, 21:45, 22:30 (7,90 €)\n- **Salsedine!** – 20:00 (8,50 €)\n\n**Multisala Lumiere**\n- **Il faro spento** – 21:10 (6,00 €)\n- **Nonna al volante** – 19:15 (6,00 €)"
    "\n\n**Verdolini Space**\n- **Salsedine!** – 21:30 (9,90 €)\n\nNiente di quello che cerchi, invece, da **Sant'Oronzo**.", "ogni cinema coi suoi film, le ore di stasera e i prezzi; e quello che adesso e' chiuso si dice", r["reply"])
r, volte = jack(DueSiti(), "what movies are playing tonight in Lecce?", *[PIGRA] * 6)
ver(not volte and "**Il faro spento** – 18:20, 21:45, 22:30" in r["reply"] and "Nothing like that at **Sant'Oronzo**" in r["reply"], "anche in inglese, nella sua lingua", (len(volte), r["reply"]))
for detto in ("cosa danno al cinema stasera a Lecce?", "stasera al cinema a Lecce cosa c'è?", "film stasera Lecce", "cinema Lecce stasera", "orari cinema Lecce stasera", "what's on at the cinema in Lecce tonight"):   # la stessa domanda, detta in un altro modo (31/12/2026)
    r, volte = jack(DueSiti(), detto, *[PIGRA] * 6)
    ver(not volte and "**Il faro spento**" in r["reply"] and "18:20" in r["reply"] and PIGRA not in r["reply"], f"«{detto}»: la stessa risposta, senza chiedere niente all'AI", (len(volte), r["reply"][:160]))
r, volte = jack(DueSiti(), "che film danno oggi a Lecce?", *[PIGRA] * 6)
ver(not volte and "11:35" in r["reply"] and "17:00" in r["reply"], "«oggi»: anche quelli del pomeriggio che devono ancora cominciare, o tutti quelli del giorno", r["reply"])

# ---- 2. ne vuole uno: si apre solo quello
r, volte = jack(DueSiti(), "che film danno stasera al cinema Aurora di Lecce", *[PIGRA] * 6)
ver(di_comingsoon() == ["aurora/16/"] and not volte and "**Il faro spento** – 18:20, 21:45, 22:30 (7,90 €)" in r["reply"] and "Lumiere" not in r["reply"], "quello che ha detto lui, e basta", (di_comingsoon(), len(volte), r["reply"]))


class NonFaEntrare(DueSiti):
    """Il sito di una catena che non fa entrare Jack: la stessa cosa si guarda altrove, e si apre solo il suo cinema."""
    VICINI = {"Lecce": ["Aurora", "Multisala Lumiere", "Sant'Oronzo", "The Space Cinema Lecce", *[f"Sala {x}" for x in ("Faro", "Molo", "Porto", "Torre")]], "Lequile": ["Verdolini Space"]}
    CINEMA = {**DueSiti.CINEMA, "The Space Cinema Lecce": di_un_cinema("The Space Cinema Lecce", (FARO, "18.20 / 10,90€ - 21.45 / 10,90€"), (SALE, "20.00 / 10,90€"))}

    def pagine(self):
        return {**super().pagine(), "https://www.thespacecinema.it/": ("Just a moment...", [], ["Verify you are human by completing the action below.", "www.thespacecinema.it needs to review the security of your connection before proceeding."])}


r, volte = jack(NonFaEntrare(), "guarda che film danno stasera su thespacecinema.it a Lecce", *[PIGRA] * 8)
ver(di_comingsoon() == ["the-space-cinema-lecce/122/"] and "**Il faro spento** – 18:20, 21:45 (10,90 €)" in r["reply"] and "**Salsedine!** – 20:00 (10,90 €)" in r["reply"] and PIGRA not in r["reply"], "il suo cinema si apre da solo, fra nove", (di_comingsoon(), len(volte), r["reply"]))

# ---- 3. quando non si fa: sono troppi, vuole un altro giorno (li' ci sono solo quelli di oggi), c'e' un riquadro davanti
r, volte = jack(NonFaEntrare(), "che film danno stasera a Lecce", *[PIGRA] * 8)
ver(not di_comingsoon() and volte, "otto cinema non si aprono in fila", (di_comingsoon(), len(volte)))
r, volte = jack(DueSiti(), "che film danno domani sera a Lecce", *[PIGRA] * 8)
ver(not di_comingsoon() and volte and "18:20" not in r["reply"], "domani li' non c'e': non si danno gli orari di oggi", (di_comingsoon(), len(volte), r["reply"]))


class ColRiquadro(DueSiti):
    """Un riquadro davanti: finche' c'e', dietro non si tocca niente."""
    chiuso = False

    def fai(self, azione, a):
        if azione == "browser_clicca" and a.get("nome") == "Close":
            self.chiuso = True
            return super().fai("browser_elementi", {})
        testo = super().fai(azione, a)
        if self.chiuso or not self.dove.startswith(CS) or azione == "browser_leggi":
            return testo
        self.voci = [("Close", CS, "")]
        return testo.partition("\n")[0] + "\n(Davanti c'e' «Your privacy choices»: qui sotto c'e' quello che si puo' toccare adesso.)\n1. pulsante: Close"


r, volte = jack(ColRiquadro(), "che film danno stasera a Lecce", [("pc_browser_clicca", {"mano": 1, "numero": 1, "nome": "Close"})], *[PIGRA] * 8)
ver(len(volte) == 1 and di_comingsoon() == ["aurora/16/", "multisala-lumiere/117/", "sant-oronzo/111/", "verdolini-space/115/"] and "**Salsedine!** – 21:30 (9,90 €)" in r["reply"], "chiuso il riquadro, va avanti l'app", (len(volte), di_comingsoon(), r["reply"]))

# ---- 4. un consiglio resta all'AI, che pero' ha gia' davanti tutti gli orari
r, volte = jack(DueSiti(), "consigliami un film per bambini da vedere stasera al cinema a Lecce", *["Per i bambini va bene **Nonna al volante**, alle 19:15 alla Multisala Lumiere (6,00 €)."] * 6)
ver(volte and "Nonna al volante" in r["reply"] and "19:15" in r["reply"] and "Ecco che cosa c'è in programma" not in r["reply"], "un consiglio non diventa un elenco", (len(volte), r["reply"]))

# ---- 5. i pezzi, uno per uno
LETTA = f"Mano 1: «Cinema Lecce» ({CS})\n" + "\n".join(DueSiti().pagine()[CS][2])
ver(N._su_comingsoon(LETTA, {"lecce"}, "che film danno stasera a lecce") == ["Aurora", "Multisala Lumiere", "Sant'Oronzo", "Verdolini Space"], "la citta', e intorno", N._su_comingsoon(LETTA, {"lecce"}, "che film danno stasera a lecce"))
ver(N._su_comingsoon(LETTA, {"lecce"}, "che film danno stasera alla multisala lumiere di lecce") == ["Multisala Lumiere"], "per nome", N._su_comingsoon(LETTA, {"lecce"}, "che film danno stasera alla multisala lumiere di lecce"))
for testo in ("", "Mano 1: «Cinema Lecce»", LETTA.replace("3 Cinema a Lecce", "Cinema")):
    ver(not N._su_comingsoon(testo, {"lecce"}, "che film danno stasera a lecce"), f"senza l'elenco non si apre niente: {testo[:30]!r}", N._su_comingsoon(testo, {"lecce"}, "che film danno stasera a lecce"))
for dove, si in ((CS, True), (CS + "aurora/16/", False), ("https://www.comingsoon.it/cinema/trovacinema/", True), ("https://www.comingsoon.it/film/x/1/scheda/", False), ("https://www.verdolinifilm.test/cinema/lecce/", False)):
    ver(bool(N._CITTA_LI.search(dove)) == si, f"la pagina di una citta': {dove}")
ORONZO = "Sant'Oronzo"
CHIUSO = f"Mano 1: «{DueSiti.CINEMA[ORONZO][0]}» ({DueSiti.di(ORONZO)})\n" + "\n".join(DueSiti.CINEMA[ORONZO][2])
stato = {}
ver(F._non_danno_niente(stato, CHIUSO) and [(p["titolo"], p["film"], p["giorno"]) for p in stato["programmi"].values()] == [("Sant'Oronzo", {}, (30, 12))] and F._non_danno_niente(stato, CHIUSO) and len(stato["programmi"]) == 1, "un cinema chiuso si segna una volta sola", stato)
ver(not F._non_danno_niente({}, CHIUSO.replace("comingsoon.it", "verdolinifilm.test")) and not F._non_danno_niente({}, LETTA), "altrove no")
esci()
