"""«Che film danno stasera a Lecce?», nella chat normale: i cinema li legge il server, e l'elenco lo scrive l'app (app/film_in_chat.py, 31/12/2026).

Con un'AI vera, dai pezzetti di un motore di ricerca, veniva fuori «Storia – 18:45», che e' il genere di un film. Le pagine qui sono finte, fatte come quelle vere di comingsoon.it e di mymovies.it, coi nomi inventati. Senza AI, senza rete."""
from richiesta_intera import CERCATE, FATTI, Sito, in_chat, jack, oggi_e, ver, esci  # noqa: I001 - per primo: svuota le chiavi

import asyncio
import re

from app import ai_router as R, cerca_bene as B, film_in_chat as F, in_che_citta, pagine_dirette, programma_film as P, webpage

oggi_e(2026, 12, 31, 12)   # un giovedi', a mezzogiorno
pagine_dirette.ACCESE = True
CS, MM = "https://www.comingsoon.it/cinema/", "https://www.mymovies.it/cinema/"
FARO, SALE, NOTTE, NONNA = "Il Faro di Verdolini", "Salsedine!", "Notte a Trieste - Parte Due", "NONNA AL VOLANTE"
GENERI = {FARO: ("Azione, Fantascienza", 150), SALE: ("Commedia", 97), NOTTE: ("Giallo", 110), NONNA: ("Animazione, Family", 88)}


def provincia(**cinema):
    """La pagina di una provincia: {paese: [(nome, indirizzo)]}. Gli indirizzi li' stanno senza virgolette."""
    pezzi = ["<html><head><title>Cinema</title></head><body><div class='h3'>Film a Lecce</div>"]
    for paese, sale in cinema.items():
        pezzi.append(f'<div class="h3"> <b>{len(sale)}</b> <a class="c" href="/cinema/x/" title="Cinema a {paese}">Cinema a {paese.replace("_", " ")}</a></div>')
        pezzi += [f'<a class="cs-box" href={va} title="{nome}"><div>{nome}</div></a>' for nome, va in sale]
    pezzi += [f"<a href=/film/{B._trattini(t)}/{n}/scheda/>{t}</a>" for n, t in enumerate(GENERI, 501)]
    return "\n".join([*pezzi, "</body></html>"])


def scheda(titolo, genere, durata, *trama):
    """La pagina di un film: di che cosa parla."""
    return "\n".join([f"{titolo} - Film (2026)", "Film", "Home Film", "Vota", "Regista:", "Ines Verdolini", "Anno:", "2026", "Genere:", *"\n,\n".join(genere.split(", ")).split("\n"), "Durata:", f"{durata} min", "Data di uscita:", "25 dicembre 2026",
                      f"LA TRAMA DI {titolo.upper()}", *trama, f"COMPRA IL BIGLIETTO PER IL CINEMA PER {titolo.upper()}", "Consulta la programmazione e prendi il tuo biglietto, disponibile in 674 sale.", f"LA NOSTRA RECENSIONE DI {titolo.upper()}", "Un duo affiatato e brillante."])


def un_cinema(nome, paese, *film):
    """La pagina di un cinema, come testo. film: (titolo, (la sala, le ore), …). Senza film e' un cinema che oggi non ne ha."""
    righe = [f"Cinema {nome} a {paese} film in programmazione orari sale", "Film", "Home Film", "Cinema", paese, nome, f"Cinema {nome}", f"Via del Faro 7 - {paese}", f"Qui trovi gli orari dei film in programmazione al Cinema {nome}.", "Vota il cinema +", f"Come raggiungere il Cinema {nome}"]
    righe += ["Film in programmazione", f"Cinema {nome}", ":", "scopri gli orari e acquista il biglietto"] if film else []
    for titolo, *sale in film:
        genere, durata = GENERI[titolo]
        righe += [titolo, f"( {titolo} )", "Genere:", genere, "Durata:", f"{durata} Minuti", "Uscita al cinema:", "25/12/2026", "Cast:", "Ines Verdolini, Fulvio Aurora", "Scheda Film", "Trailer", "Orari e prezzi"]
        for sala, ore in sale:
            righe += [*sala.split("\n"), ore]
        righe += ["Acquista biglietto e vedi tutte le date", f"Trova in altri cinema a {paese}"]
    return "\n".join([*righe, f"Informazioni su Cinema {nome}", "Via del Faro 7", f" - {paese}", "Il primo spettacolo disponibile inizia alle 11.00 e l'ultimo alle 23.05."])


def di_mymovies(citta, **film):
    """La pagina di una citta': un film sotto l'altro, ognuno coi suoi cinema. {titolo: [(cinema, (ore), (ore in lingua originale))]}."""
    righe = [f"Cinema {citta}: programmazione nelle sale | MYmovies.it", "Home", "Film al cinema", f"Cinema {citta}", ""]
    for titolo, sale in film.items():
        righe += ["GUARDA IL TRAILER", "", "MYMONETRO", "- GIUDIZIO MEDIO", "2.73", "- CONSIGLIATO SÌ", titolo.upper().replace("_", " "), "Un guardiano scopre che la luce del faro attira qualcosa che non dovrebbe esistere.", "Azione", "-", "Italia", "2026", ".", "Durata 150 Minuti.", "", "MYMOVIES.IT", "2.50",
                  "Un film di", "Fulvio Verdolini", ".", "Uscita", "16", "dicembre 2026", ".", "Oggi tra i", "Film al cinema", "in", "561 sale", ".", "Un guardiano scopre che la luce del faro attira qualcosa.", "Espandi ▽", "Recensione ❯", "OGGI AL CINEMA"]
        for nome, ore, originale in sale:
            righe += ["", "tel: 051000001", "", nome, "", citta, *ore, *(["Versione originale con sottotitoli:", *originale] if originale else [])]
    return "\n".join([*righe, "", "Recensione", "|", "Copyright© 2000 - 2026 MYmovies.it"])


va = lambda dove, n: f"/cinema/{dove}/sala-{n}/{1000 + n}/"  # noqa: E731
LECCE = provincia(Lecce=[("Aurora d&#39;Essai", va("lecce", 1)), ("Multisala Lumiere", va("lecce", 2)), ("Sant&#39;Oronzo", va("lecce", 3))], Gallipoli=[("Teatro Ines", va("lecce", 4))],
                  Maglie=[("Moderno", va("lecce", 5)), ("Verdi", va("lecce", 6)), ("Corso", va("lecce", 7)), ("Nuovo Eden", va("lecce", 8))])
PAGINE = {
    CS + "lecce/": LECCE,
    CS + "lecce/sala-1/1001/": un_cinema("Aurora d'Essai", "Lecce", (SALE, ("Sala 1  | Posti 90", "19.00 / 5,50€ - 21.00 / 5,50€"))),
    CS + "lecce/sala-2/1002/": un_cinema("Multisala Lumiere", "Lecce", (FARO, ("Scorsese  | Posti 145", "16.00 / 7,50€ - 18.30 / 7,50€"), ("Sala Off. / Mastroianni \n | V.O.", "21.15 / 9,00€")), (SALE, ("Sala 2 ", "16.10 / 5,50€ - 20.30 / 5,50€")), (NONNA, ("Sala 3 ", "16.15 / 5,50€"))),
    CS + "lecce/sala-3/1003/": un_cinema("Sant'Oronzo", "Lecce"),
    CS + "lecce/sala-4/1004/": un_cinema("Teatro Ines", "Gallipoli", (NOTTE, ("Sala Unica", "20.45 / 6,00€"))),
    CS + "lecce/sala-5/1005/": un_cinema("Moderno", "Maglie", (FARO, ("Sala 1", "21.00 / 6,00€"))),
}
TANTI = [(n, va("bologna", i)) for i, n in enumerate(("Arlecchino", "Bristol", "Capitol", "Diamante", "Europa", "Fossolo", "Galliera", "Jolly", "Lumiere", "Medica", "Odeon", "UCI Cinemas Meridiana"), 1)]
PAGINE[CS + "bologna/"] = provincia(Bologna=TANTI, Casalecchio_di_Reno=[("UCI Cinemas Reno", va("bologna", 20))])
PAGINE |= {CS + f"bologna/sala-{i}/{1000 + i}/": un_cinema(n, "Bologna", (FARO, ("Sala 1", f"{18 + i % 3}.30 / 8,00€")), *([(SALE, ("Sala 2", "21.00 / 8,00€"))] if i % 2 else []), *([(NOTTE, ("Sala 3", "22.10 / 8,00€"))] if i == 12 else [])) for i, (n, _v) in enumerate(TANTI, 1)}
PAGINE[CS + "bologna/sala-20/1020/"] = un_cinema("UCI Cinemas Reno", "Casalecchio di Reno", (SALE, ("Sala 1", "20.10 / 7,00€")))
PAGINE[MM + "bologna/"] = di_mymovies("Bologna", **{FARO.replace(" ", "_"): [("Arlecchino", ("18:00", "20:30"), ("22:40",)), ("Odeon", ("21:15",), ())], "Salsedine!": [("Odeon", ("19:10",), ())]})
S = "https://www.comingsoon.it/film/"
PAGINE |= {S + "salsedine/502/scheda/": scheda("Salsedine!", "Commedia", 97, "Un bagnino che ha paura del mare.", "Una bagnante che non se ne va mai, nemmeno a dicembre."),
           S + "il-faro-di-verdolini/501/scheda/": scheda(FARO, "Azione, Fantascienza", 150, "Un guardiano scopre che la luce del faro attira qualcosa che non dovrebbe esistere. " * 9),
           S + "nonna-al-volante/504/scheda/": scheda("Un altro film", "Animazione", 88, "Una storia che non c'entra.")}
CHIESTE = []


class Finto:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_a):
        return False

    async def get(self, url, **_k):
        CHIESTE.append(url)
        dentro = PAGINE.get(url)
        return type("R", (), {"status_code": 200 if dentro else 404, "url": url, "content": (dentro or "").encode(), "headers": {"content-type": "text/html; charset=utf-8"}})()


async def leggi_pagina(url, *_a):
    CHIESTE.append(url)
    if not PAGINE.get(url):
        raise webpage.LetturaLinkError("404")
    return PAGINE[url]


webpage._cliente, webpage.leggi_pagina = lambda *_a, **_k: Finto(), leggi_pagina


async def _paese(nome):
    return {"Gallipoli": "lecce", "Monopoli": "bari", "Galatina": "lecce", "Casalecchio di Reno": "bologna"}.get(nome, "")
B._provincia = _paese


TV = "- Stasera in tv, 31 dicembre 2026: su Rai 1 «Il Faro di Verdolini» alle 21:25, su Italia 1 «Salsedine!» alle 21:20. (https://tv.verdolini.test/stasera)"


def chat(testo, *mosse, prima=(), ora=12, trovato=""):
    """(la risposta, quante domande all'AI, l'ultima cosa che ha visto). Le pagine lette prima si dimenticano."""
    oggi_e(2026, 12, 31, ora)
    F._LETTE.clear()
    CHIESTE.clear()
    r, volte = in_chat(list(prima), testo, *mosse, trovato=trovato)
    return r["reply"], len(volte), "\n".join(str(m.get("content") or "") for m in volte[-1] if m.get("role") == "tool") if volte else ""


# ---- 1. una citta' piccola: la risposta la scrive l'app, senza chiedere niente all'AI
r, volte, _v = chat("che film danno stasera a Lecce?")
ver(volte == 0, "Lecce: nessuna domanda all'AI", volte)
ver(all(x in r for x in ("Aurora d'Essai", "Multisala Lumiere", "19:00, 21:00 (5,50 €)", "20:30 (5,50 €)")), "ci sono i due cinema, le ore e i prezzi", r)
ver("18:30 (7,50 €)" in r and "in lingua originale: 21:15 (9,00 €)" in r, "una sala col nome proprio e una in lingua originale: tutte e due", r)
ver("16:00" not in r and "16:10" not in r and "Nonna" not in r, "stasera: gli spettacoli del pomeriggio no", r)
ver("Di Sant'Oronzo oggi non ho trovato gli orari." in r, "il cinema che oggi non ha film su nessuno dei due siti: non si dice «chiuso»", r)
ver("Gallipoli" not in r and "Moderno" not in r and not any("sala-5" in u for u in CHIESTE), "i cinema della provincia, quando sono tanti, no", r)
ver(r.index("Aurora") < r.index("Lumiere") and "**Salsedine!**" in r, "in fila, coi titoli scritti normali", r)
for t in ("film a Lecce", "cinema Lecce", "cinema a Lecce oggi"):
    r, volte, _v = chat(t)
    ver(volte == 0 and "Nonna al Volante" in r and "16:15" in r, f"«{t}», senza dire stasera: tutta la giornata", r)

# ---- 2. altri modi di chiedere la stessa cosa, un cinema solo, un film solo
for t in ("cosa danno al cinema stasera a Lecce?", "film stasera Lecce", "stasera che c'è al cinema a Lecce?"):
    r, volte, _v = chat(t)
    ver(volte == 0 and "Multisala Lumiere" in r and "18:30" in r, f"«{t}»", r)
r, volte, _v = chat("orari cinema Lumiere Lecce")
ver(volte == 0 and "Lumiere" in r and "Aurora" not in r and "16:15" in r, "un cinema solo, detto per nome", r)
r, volte, _v = chat("a che ora danno Salsedine stasera a Lecce?")
ver(volte == 0 and "20:30" in r and "19:00" in r and "Faro" not in r, "un film solo: i suoi orari in ogni cinema", r)
r, volte, _v = chat("che film danno stasera a Gallipoli?")
ver(volte == 0 and "Teatro Ines" in r and "20:45 (6,00 €)" in r and "Lecce" not in r, "un paese: sta nella pagina della sua provincia", r)

# ---- 3. qui la risposta la scrive l'AI, ma coi dati veri davanti
r, volte, v = chat("che film mi consigli stasera a Lecce? vogliamo ridere", "Vi consiglio Salsedine!, una commedia: alle 19:00 e alle 21:00 all'Aurora d'Essai.")
ver(volte >= 1 and "Salsedine!: Commedia, 97 minuti." in v and "19:00, 21:00 (5,50 €)" in v, "un consiglio: l'AI ha davanti film, generi e orari", v)
ver("Vi consiglio Salsedine" in r, "e la sua risposta resta", r)
r, volte, v = chat("quanto costa andare al cinema a Lecce stasera?", "All'Aurora d'Essai 5,50 €, al Multisala Lumiere da 5,50 a 9,00 €.")
ver(volte >= 1 and "9,00 €" in v and "5,50" in r, "quanto costa: non l'elenco dei film", r)
r, volte, v = chat("danno il film Zia Verdolini stasera a Lecce?", "Stasera a Lecce Zia Verdolini non lo danno.")
ver(volte >= 1 and "Multisala Lumiere" in v and "Zia" not in v and "non lo danno" in r, "un film che li' non c'e': l'AI vede quelli che ci sono, e lo dice", (v, r))

# ---- 4. una citta' grande: un film per riga, e poi si chiede
r, volte, _v = chat("che film danno stasera a Bologna?", ora=3)   # di notte mymovies.it e' mezzo vuoto: si aprono i cinema uno per uno
ver(volte == 0 and " · e altri 9 cinema" in r and r.count("Il Faro di Verdolini") == 1 and "Niente di quello" not in r, "dodici cinema: ogni film una volta, coi primi tre cinema", r)
ver(r.rstrip().endswith("Dimmi un film o un cinema di Bologna e ti do tutti gli orari."), "in fondo la proposta", r)
ver("**Notte a Trieste - Parte Due** – UCI Cinemas Meridiana 22:10 (8,00 €)" in r, "un film che sta in un cinema solo", r)
prima = [{"role": "user", "content": "che film danno stasera a Bologna?"}, {"role": "assistant", "content": r}]
r, volte, _v = chat("Notte a Trieste", prima=prima, ora=3)
ver(volte == 0 and "UCI Cinemas Meridiana" in r and "22:10" in r and "Faro" not in r, "«Notte a Trieste», sotto all'elenco: i suoi orari", r)
r, volte, _v = chat("e all'Odeon?", prima=prima, ora=3)
ver(volte == 0 and "Odeon" in r and "Arlecchino" not in r and "Salsedine!" in r, "«e all'Odeon?»: tutti i film di quel cinema", r)
r, volte, _v = chat("e all'UCI?", prima=prima, ora=3)
ver(volte == 0 and "UCI Cinemas Meridiana" in r and "Bristol" not in r, "«e all'UCI?»: la catena", r)
r, volte, _v = chat("grazie!", "Buona serata!", prima=prima, ora=3)
ver(volte >= 1 and "Buona serata" in r, "«grazie»: niente cinema", r)
due_soli = PAGINE[MM + "bologna/"]
PAGINE[MM + "bologna/"] = di_mymovies("Bologna", **{FARO.replace(" ", "_"): [("Arlecchino", ("18:00", "20:30"), ("22:40",))] + [(n, ("21:15",), ()) for n, _v in TANTI[1:]]})
r, volte, _v = chat("che film danno stasera a Bologna?")
ver(volte == 0 and "Arlecchino" in r and "18:00, 20:30" in r and MM + "bologna/" in CHIESTE and not any("sala-" in u for u in CHIESTE), "di giorno basta la pagina della citta', una sola", (r, CHIESTE))
PAGINE[MM + "bologna/"] = due_soli
r, volte, _v = chat("film all'UCI di Bologna stasera", ora=3)
ver(volte == 0 and "UCI Cinemas Meridiana" in r and "UCI Cinemas Reno a Casalecchio di Reno" in r and "Odeon" not in r, "la catena: i suoi cinema, anche quello appena fuori", r)

# ---- 5. quando non e' questo, o le pagine non si aprono: si cerca come prima
for t in ("che film danno domani a Lecce?", "dove fanno i pasticciotti a Lecce?", "un film ambientato a Lecce da vedere stasera", "a che ora danno la partita stasera a Lecce?", "film su Napoli da vedere stasera", "a che ora apre il cinema a Lecce?"):
    r, volte, _v = chat(t, "Ecco quello che so.")
    ver(volte >= 1 and not CHIESTE, f"«{t}»: nessuna pagina dei cinema", CHIESTE)
tolte = {u: PAGINE.pop(u) for u in list(PAGINE) if "lecce" in u}
r, volte, _v = chat("che film danno stasera a Lecce?", "Ecco quello che ho trovato.")
ver(volte >= 1 and CERCATE, "il sito dei cinema non risponde: si cerca come sempre", (r, CERCATE))
PAGINE.update(tolte)
via = PAGINE.pop(CS + "lecce/sala-1/1001/")
r, volte, _v = chat("che film danno stasera a Lecce?")
ver(volte == 0 and "Gli orari di Aurora d'Essai adesso non si aprono." in r and "Multisala Lumiere" in r, "un cinema solo che non si apre: gli altri si', e quello lo dice", r)
PAGINE[CS + "lecce/sala-1/1001/"] = via
pagine_dirette.ACCESE = False
r, volte, _v = chat("che film danno stasera a Lecce?", "Ecco quello che ho trovato.")
ver(volte >= 1 and not CHIESTE, "spente con JACK_PAGINE_DIRETTE=0: non si apre niente", CHIESTE)
pagine_dirette.ACCESE = True

# ---- 6. «al cinema», e la citta' non l'ha detta: la chiede l'app, e «Lecce» porta l'elenco
r, volte, _v = chat("che film danno stasera al cinema?")
ver(volte == 0 and r == in_che_citta.GLI_ORARI and not CHIESTE, "la domanda, subito, senza AI e senza aprire niente", (volte, r))
prima = [{"role": "user", "content": "che film danno stasera al cinema?"}, {"role": "assistant", "content": r}]
r, volte, _v = chat("Lecce", prima=prima)
ver(volte == 0 and "a Lecce stasera (31 dicembre)" in r and "Multisala Lumiere" in r and "16:10" not in r, "«Lecce»: l'elenco di stasera", (volte, r))
r, volte, _v = chat("sono di Gallipoli, siamo in due", "Al Teatro Ines c'e' Notte a Trieste alle 20:45.", prima=prima)
ver("20:45" in r, "«sono di Gallipoli, siamo in due»: vale lo stesso", (volte, r))
r, volte, _v = chat("what's on at the cinema tonight?")
ver(volte == 0 and "which city" in r, "in inglese la domanda e' in inglese", (volte, r))
prima = [{"role": "user", "content": "che tempo fa domani a Lecce?"}, {"role": "assistant", "content": "Domani a Lecce sole, 14 gradi."}]
r, volte, _v = chat("che film danno stasera al cinema?", prima=prima)
ver(volte == 0 and "a Lecce stasera" in r and "Salsedine!" in r, "parlava di Lecce: e' ancora Lecce, e lo dice", (volte, r))
prima = [{"role": "user", "content": "che tempo fa domani a Lecce e a Bologna?"}, {"role": "assistant", "content": "Sole a Lecce, nebbia a Bologna."}]
r, volte, _v = chat("che film danno stasera al cinema?", prima=prima)
ver(volte == 0 and r == in_che_citta.GLI_ORARI, "parlava di due citta': quale, si chiede", (volte, r))
for t in ("che film ci sono al cinema in questo periodo?", "che film escono al cinema a gennaio?", "che film danno stasera in tv?", "vado al cinema stasera, che mi metto?", "che film danno stasera su verdolini.it?", "quanto costa il biglietto del cinema?"):
    r, volte, _v = chat(t, "Ecco quello che so.")
    ver(in_che_citta.GLI_ORARI not in r and volte >= 1, f"«{t}»: niente domanda sulla citta'", r)
IN_TV = "Stasera in tv: su Rai 1 «Il Faro di Verdolini» alle 21:25, su Italia 1 «Salsedine!» alle 21:20."
r, volte, _v = chat("che film danno stasera?", IN_TV, IN_TV, trovato=TV)   # la prima volta la dice prima che la ricerca sia tornata
ver(r.endswith(F.ANCHE_AL_CINEMA) and "Rai 1" in r, "«che film danno stasera?»: quelli in tv, e per il cinema manca solo la citta'", r)
prima = [{"role": "user", "content": "che film danno stasera?"}, {"role": "assistant", "content": r}]
r, volte, _v = chat("Lecce", prima=prima)
ver(volte == 0 and "Multisala Lumiere" in r, "e «Lecce», sotto, porta l'elenco", (volte, r))
r, volte, _v = chat("che film danno stasera in tv?", IN_TV, IN_TV, trovato=TV)
ver("Rai 1" in r and F.ANCHE_AL_CINEMA not in r, "«in tv»: il cinema non c'entra", r)

pagine_dirette.ACCESE = False
r, volte, _v = chat("che film danno stasera al cinema?", "Al cinema c'e' Salsedine!")
ver(volte >= 1 and r != in_che_citta.GLI_ORARI, "se le pagine non le puo' aprire, la domanda la fa l'AI come prima", (volte, r))
pagine_dirette.ACCESE = True

# ---- 7. quello che vede l'AI, e quello che non puo' offrire
r, volte, v = chat("c'è un film divertente stasera a Lecce?", "Salsedine!, una commedia: alle 20:30 al Multisala Lumiere.")
ver(volte >= 1 and "16:10" not in v and "20:30" in v and "a un'altra ora, ci sono anche: Nonna al Volante." in v, "stasera: all'AI arrivano solo quelli di stasera, e quali non proporre", v)
for coda in ("Vuoi che controlli quanti posti restano per uno degli orari?", "Vuoi che controlli la disponibilità dei biglietti per un film o un orario preciso?", "Vuoi che ti prenoti due posti?", "Se vuoi, controllo se ci sono ancora posti."):
    r, volte, _v = chat("che film mi consigli stasera a Lecce? vogliamo ridere", f"Vi consiglio Salsedine!, una commedia di 97 minuti: alle 19:00 e alle 21:00 all'Aurora d'Essai, oppure alle 20:30 al Multisala Lumiere.\n\n{coda}")
    ver("posti" not in r and "disponibilità" not in r and "Salsedine!" in r, f"«{coda}»: dalla chat non lo puo' fare, e non lo offre", r)
r, volte, _v = chat("che film mi consigli stasera a Lecce? vogliamo ridere", "Vi consiglio Salsedine!, una commedia di 97 minuti: alle 19:00 e alle 21:00 all'Aurora d'Essai. I posti si prenotano alla cassa.\n\nVuoi che ti racconti la trama?")
ver("alla cassa" in r and "trama?" in r, "il resto rimane", r)

# ---- 8. un consiglio: di che cosa parlano si legge, non si va a memoria
r, volte, v = chat("che film mi consigli stasera a Lecce? siamo in due e vogliamo ridere", "Salsedine!: un bagnino che ha paura del mare. Alle 20:30 al Multisala Lumiere.")
ver("Un bagnino che ha paura del mare. Una bagnante che non se ne va mai" in v and "Commedia, 97 minuti" in v and "COMPRA" not in v and "duo affiatato" not in v, "di che cosa parla Salsedine!, e niente altro della pagina", v[-1500:])
ver(0 < v.count("Un guardiano scopre") < 5 and "Una storia che non c'entra" not in v, "una trama lunga si accorcia, e la pagina di un altro film non vale", v[-1500:])
ver(not any("/film/" in u for u in CHIESTE if "nonna" in u), "di un film che stasera non c'e' la trama non si guarda", CHIESTE)
r, volte, v = chat("che film danno stasera a Lecce?")
ver(volte == 0 and not any("/film/" in u for u in CHIESTE), "per l'elenco le trame non servono", CHIESTE)
r, volte, v = chat("quanto costa andare al cinema a Lecce?", "Il biglietto costa da 5,50 € a 9 €.")
ver(not any("/film/" in u for u in CHIESTE), "nemmeno per il prezzo", CHIESTE)

# ---- 9. la citta' detta con altro attorno, dopo la domanda dell'app
prima = [{"role": "user", "content": "cosa fanno al cinema stasera?"}, {"role": "assistant", "content": in_che_citta.GLI_ORARI}]
for poi, dove in (("sono di Lecce, siamo in due", "/cinema/lecce/"), ("vicino a Lecce", "/cinema/lecce/"), ("Lecce, dopo le 20", "/cinema/lecce/"), ("a Bologna grazie", "/cinema/bologna/")):
    r, volte, v = chat(poi, "Al Multisala Lumiere c'e' Salsedine! alle 20:30.", prima=prima)
    ver(any(dove in u for u in CHIESTE), f"«{poi}»: i cinema si leggono", CHIESTE)

# ---- 10. la citta' di casa sua, le altre lingue, chi ha scelto i siti
ver(F.quale_citta("che film danno stasera?", "Lecce") == "Lecce" and not F.quale_citta("un film da vedere stasera", "Lecce") and not F.quale_citta("che film danno stasera?"), "la citta' di casa vale solo se parla del cinema")
r, volte, _v = chat("what movies are playing tonight in Lecce?")
ver(volte == 0 and r.startswith("In Lecce tonight:") and "in the original language" in r, "in inglese, dalla prima riga", r)
ver(asyncio.run(F.leggi("che film danno stasera a Lecce?", ["ansa.it"])) is None, "chi ha scelto i siti: gli altri non si aprono")
ver(all(len(f) == 7 for f in F._FRASI.values()) and set(F._FRASI) == set(P._PAROLE), "le frasi ci sono in tutte e sei le lingue")
ver(all(F._sotto_all_elenco([{"role": "assistant", "content": f"…\n\n{f[4].format('Reggio Emilia')}"}])[0] == "Reggio Emilia" for f in F._FRASI.values()), "e la proposta si riconosce in tutte")
ver(not set(re.findall(r"[^/]+", " ".join(CHIESTE))) & {"ines", "fulvio"}, "fuori esce solo il nome della citta'")
ver(B.di_comingsoon("Pesaro") == "pesaro-urbino" and B.di_comingsoon("L'Aquila") == "l-aquila" and B.di_comingsoon("Reggio Emilia") == "reggio-emilia" and not B.di_comingsoon("Gallipoli"), "le province come le chiama il sito")
ver(R._al_cinema and in_che_citta.casa_sua({"sa_di_lui": "Vive a Lecce."}) == "Lecce", "e la citta' di casa la dice chi la sa")
# ---- 11. rileggendo (31/12/2026): frasi dove l'elenco di oggi, quella citta' o quel cinema erano sbagliati. In ogni gruppo ci sono quelle da prendere e quelle da lasciare alla ricerca di sempre
PAGINE |= {CS + "bari/": provincia(Bari=[("Multisala Massimo", va("bari", 1)), ("Odeon", va("bari", 2)), ("Aurora", va("bari", 3))], Monopoli=[("Teatro Ines", va("bari", 4))]),
           CS + "bari/sala-1/1001/": un_cinema("Multisala Massimo", "Bari", (FARO, ("Sala 1", "18.00 / 8,00€ - 21.30 / 8,00€"))), CS + "bari/sala-2/1002/": un_cinema("Odeon", "Bari", (SALE, ("Sala 1", "20.10 / 7,00€ - 0.10 / 7,00€"))),
           CS + "bari/sala-3/1003/": un_cinema("Aurora", "Bari", (NOTTE, ("Sala 1", "15.00 / 6,00€ - 19.15 / 6,00€"))), CS + "bari/sala-4/1004/": un_cinema("Teatro Ines", "Monopoli", (NONNA, ("Sala 1", "18.45 / 5,00€")))}
FUORI = []


async def _di_che_provincia(nome):
    FUORI.append(nome)
    return await _paese(nome)
B._provincia = _di_che_provincia


def come(testo, **k):
    """("app", la risposta) = l'elenco lo scrive l'app; ("dati", che cosa ha davanti l'AI) = i cinema li ha letti l'app, e scrive l'AI; ("", "") = si cerca come prima."""
    r, volte, v = chat(testo, "Ecco quello che so.", **k)
    return ("app", r) if not volte else ("dati", v) if "Questi sono i cinema" in v else ("", "")


def prove(frasi, vuole, perche, dentro=(), senza=(), **k):
    for t in frasi:
        chi, che = come(t, **k)
        ver(chi in vuole and all(x in che for x in dentro) and not any(x in che for x in senza), f"«{t}»: {perche}", (chi, che[:700]))


LASCIA, APP, DATI = ("",), ("app",), ("dati",)
# il giorno
prove(("domani sera sono a Bari, che film danno al cinema?", "sabato andiamo a Bari. che film danno?", "il 6 gennaio sono a Bari, che film danno?", "nel weekend siamo a Bari, che danno al cinema?", "che film danno stasera a Bari? E sabato?", "che film danno a Bari a febbraio?", "cinema Bari ieri",
       "film a Bari la settimana prossima", "che film danno a Bari 6/1", "che film danno a Bari il 3?", "cinema Bari estate", "che film danno a Bari dopo le feste?", "fino a quando danno Salsedine a Bari?", "che film danno a Bari, non stasera ma domani?"), LASCIA, "un altro giorno, e l'elenco di oggi non c'entra")
prove(("che film danno a Bari?", "che film danno oggi a Bari?", "che film danno il 31 dicembre a Bari?"), APP, "oggi, o nessun giorno", ("Multisala Massimo", "Odeon"))
prove(("ieri ho visto Salsedine, che film danno stasera a Bari?", "sono a Bari fino a domenica, che film danno stasera?"), DATI, "la domanda e' di stasera", ("Multisala Massimo", "Odeon"))
# la citta' detta prima
_memoria, detto = R._prompt_memoria, lambda *sue: [m for t in sue for m in ({"role": "user", "content": t}, {"role": "assistant", "content": "Va bene."})]
DI_PASSAGGIO = ("mia sorella Ines abita a Bari", "ieri sono tornato da Bari", "quanto dista Bari da qui?", "scrivi una mail al mio capo di Bari", "mi racconti la storia di Bari?", "Fulvio vive a Bari, che cosa gli porto?", "domani sono a Bari", "sabato andiamo a Bari con Fulvio")
for prima in DI_PASSAGGIO:
    prove(("che film danno stasera al cinema?",), APP, f"dopo «{prima}» quale citta' si chiede", (in_che_citta.GLI_ORARI,), prima=detto(prima))
R._prompt_memoria = lambda *_a, **_k: "Vive a Lecce."
for prima in DI_PASSAGGIO:
    prove(("che film danno stasera al cinema?",), APP, f"dopo «{prima}» vale casa sua", ("a Lecce stasera",), prima=detto(prima))
for prima in ("che tempo fa domani a Bari?", "cosa si può fare a Bari stasera?", "dove mangio bene a Bari?", "sono a Bari", "stasera andiamo a Bari con Ines", "sono a Bari fino a domenica", "che film danno oggi a Bari?"):
    prove(("che film danno stasera al cinema?",), APP, f"dopo «{prima}» e' ancora Bari", ("a Bari stasera",), prima=detto(prima))
prove(("e i film?", "e al cinema che danno?", "lì che film danno stasera?"), APP + DATI, "continua quello che chiedeva di Bari", ("a Bari",), prima=detto("che tempo fa stasera a Bari?"))
prove(("e i film?", "e al cinema che danno?"), LASCIA, "sotto a «domani» e' domani anche questa", prima=detto("che tempo fa domani a Bari?"))
R._prompt_memoria = _memoria
# che cosa vuole sapere
prove(("cinema Bari rapina", "cinema Bari assunzioni", "cinema Bari proprietario", "cinema Bari multa", "cinema porno Bari", "i cinema a Bari sono cari", "dove si trova il cinema Massimo a Bari?", "il cinema Massimo a Bari è accessibile in carrozzina?", "hanno chiuso il cinema Massimo a Bari?", "com'è il cinema Massimo di Bari?",
       "la storia del cinema Massimo di Bari", "dove mangio vicino al cinema a Bari stasera?", "che ristorante c'è vicino al cinema Massimo a Bari?", "dove vendono dvd di film a Bari?", "dove studiare cinema a Bari?", "quando esce Salsedine al cinema a Bari?", "dove girano il film a Bari?", "orari museo del cinema Bari",
       "consigliami un film da vedere stasera a casa a Bari"), LASCIA, "non vuole il programma")
prove(("cinema Bari", "cinema Bari stasera", "orari cinema Bari", "programmazione cinema Bari", "cinema Bari biglietti", "cinema Massimo Bari orari", "a che ora inizia il film al cinema Massimo di Bari?", "dove fanno i film a Bari?"), APP, "vuole il programma", ("Multisala Massimo",))
prove(("stasera vorrei andare al cinema a Bari, che mi consigli?", "stasera primo appuntamento al cinema a Bari, consigli?", "cinema Bari bambini", "dove posso vedere il film Salsedine a Bari?", "a che ora è il prossimo spettacolo al cinema Odeon di Bari?"), DATI, "lo scrive l'AI, coi cinema davanti", ("Odeon",))
# quale cinema
prove(("che film danno stasera a Bari tranne al Massimo?", "che film danno stasera a Bari ma non al Massimo?", "che film danno stasera a Bari a parte il Massimo?", "che film danno stasera a Bari? il Massimo è chiuso", "che film danno stasera a Bari? al Massimo ci sono già stato", "escluso il Massimo, che film danno stasera a Bari?"),
      APP, "tutti gli altri", ("## Odeon", "## Aurora"), ("Massimo",))
prove(("che film danno stasera a Bari, non al Massimo che è scomodo",), DATI, "tutti gli altri, e l'AI lo sa", ("**Odeon**", "Senza Multisala Massimo:"), ("**Multisala Massimo**",))
prove(("che film danno stasera a Bari al massimo alle 20?", "che film danno stasera a Bari? al massimo spendo 6 euro", "che film danno stasera a Bari? 10 euro al massimo", "stasera a Bari che film danno? usciamo in quattro al massimo"), DATI, "«al massimo» non e' un cinema", ("**Odeon**", "**Aurora**", "**Multisala Massimo**"))
prove(("stasera che film danno a Bari? ci vado con Massimo", "che film danno stasera a Bari per me e Aurora?", "che film danno stasera a Bari da Aurora?", "io e Massimo andiamo al cinema a Bari stasera, che film danno?", "vado da Ines, che film danno stasera a Bari?"), APP, "e' una persona", ("## Odeon", "## Aurora", "## Multisala Massimo"))
prove(("che film danno stasera al Massimo di Bari?", "che film danno stasera al cinema Massimo di Bari?"), APP, "quello si' che e' un cinema", ("(Multisala Massimo",), ("Odeon",))
# a che ora
r = come("che film danno stasera a Bari dopo mezzanotte?")
ver(r[0] == "app" and "0:10" in r[1] and "20:10" not in r[1] and "dopo mezzanotte" in r[1], "dopo mezzanotte: lo spettacolo delle 0:10 e' di stasera", r)
prove(("che film danno stasera a Bari prima di mezzanotte?",), APP, "quello delle 0:10 no", ("20:10",), (", 0:10",))
prove(("che film danno adesso a Bari?", "che film danno ora a Bari?", "che film danno in questo momento a Bari?"), APP, "alle 21: quelli gia' cominciati no, e lo dice", ("21:30", "0:10", "Gli spettacoli già cominciati non ci sono."), ("18:00", "20:10", "19:15", "15:00"), ora=21)
prove(("che film danno adesso a Lecce?",), APP, "alle 23 sono cominciati tutti, e lo dice", ("A Lecce gli spettacoli di oggi sono già cominciati tutti: l'ultimo era alle 21:15.",), ora=23)
prove(("a che ora danno Salsedine a Bari?", "che film danno stasera a Bari?"), APP, "alle 21, senza «adesso»: tutti", ("20:10",), ora=21)
# sotto all'elenco di una citta' grande
prima = [{"role": "user", "content": "che film danno stasera a Bologna?"}, {"role": "assistant", "content": chat("che film danno stasera a Bologna?", ora=3)[0]}]
prove(("chi c'è in Salsedine?", "com'è Salsedine?", "L'Odeon com'è?", "Salsedine domani sera", "all'Odeon domani?", "e sabato all'Odeon?", "in Europa quanti stati ci sono?", "cos'è la salsedine?", "hai un jolly?", "la capitale d'Europa", "Europa League stasera", "di che parla Notte a Trieste?"), LASCIA, "non vuole gli orari di oggi", prima=prima, ora=3)
prove(("e Salsedine?", "Salsedine all'Odeon", "allora l'Odeon, grazie", "all'Europa che danno?"), APP, "gli orari", ("Salsedine!", "21:00"), prima=prima, ora=3)
prove(("di che parla Salsedine?", "la trama di Salsedine"), DATI, "di che cosa parla si legge nella sua scheda", ("Un bagnino che ha paura del mare.",), ("Il Faro",), prima=prima, ora=3)
# le pagine che non si aprono, e quelle che parlano d'altro
NOMI = "Ariston Bios Corallo Dorico Eliseo Fiamma Gaumont Helios Iris Lux Mignon Nuovo Orfeo Palladio Quirino Rialto Splendor Tiffany Universal Vittoria".split()
PAGINE[CS + "genova/"] = provincia(Genova=[(n, va("genova", i)) for i, n in enumerate(NOMI, 1)])
PAGINE |= {CS + f"genova/sala-{i}/{1000 + i}/": un_cinema(n, "Genova", (FARO, ("Sala 1", "18.30 / 8,00€"))) for i, n in enumerate(NOMI, 1) if i > 8}
prove(("che film danno stasera a Genova?",), APP, "otto pagine su venti non si aprono, e lo dice", ("Di altri 8 cinema la pagina non si è aperta.",), ora=3)
PAGINE |= {CS + f"genova/sala-{i}/{1000 + i}/": un_cinema(NOMI[i - 1], "Genova", (FARO, ("Sala 1", "18.30 / 8,00€"))) for i in range(4, 9)}
prove(("che film danno stasera a Genova?",), APP, "tre: coi nomi", ("Gli orari di Ariston, Bios e Corallo adesso non si aprono.",), ("la pagina non si è aperta",), ora=3)
prove(("che film danno stasera a Bologna?",), APP, "mymovies.it ha due cinema su dodici: di mattina si aprono tutti", ("e altri 9 cinema",), ("i cinema sono",), ora=9)
prove(("che film danno stasera a Bologna?",), APP, "e anche di pomeriggio: non si chiede a lui di dirli uno per uno", ("e altri 9 cinema",), ("i cinema sono",), ora=16)
le_loro = {k: PAGINE.pop(k) for k in list(PAGINE) if k.startswith(CS + "bologna/sala-") and "Capitol" not in PAGINE[k]}
prove(("che film danno stasera a Bologna?",), APP, "se le loro pagine non si aprono, dice quanti ne mancano", ("Capitol", "Di altri 9 cinema la pagina non si è aperta."), ora=16)
davvero = getattr(F, "_anche_di_qua", None)


async def non_in_tempo(*_a):
    return None


F._anche_di_qua = non_in_tempo
prove(("che film danno stasera a Bologna?",), APP, "se non fanno in tempo ad aprirsi, dice quanti sono", ("A Bologna i cinema sono 12: qui ci sono solo gli orari di 2.",), ora=16)
elenco = chat("che film danno stasera a Bologna?", ora=16)[0]
prove(("il Capitol", "e al Capitol?"), APP, "«se mi dici un altro cinema, lo guardo»: e lo guarda", ("(Capitol, 31 dicembre)", "Il Faro di Verdolini", "18:30"), ("Odeon",), prima=[{"role": "user", "content": "che film danno stasera a Bologna?"}, {"role": "assistant", "content": elenco}], ora=16)
PAGINE |= le_loro
F._anche_di_qua = davvero
PAGINE[MM + "genova/"] = di_mymovies("Bologna", **{"Salsedine!": [("Odeon", ("19:10",), ("21:15",))], "Notte_a_Trieste": [("Odeon", ("21:15",), ())]})
prove(("che film danno stasera a Genova?",), APP, "la pagina di un'altra citta' vale come non letta", ("Il Faro di Verdolini",), ("Odeon",), ora=16)
PAGINE[CS + "pisa/"] = provincia(Pistoia=[("Lux", va("pisa", 1))])
PAGINE[CS + "pisa/sala-1/1001/"] = un_cinema("Lux", "Pistoia", (SALE, ("Sala 1", "20.10 / 7,00€")))
prove(("che film danno stasera a Pisa?",), LASCIA, "la pagina e' di un'altra provincia")
vera = PAGINE[CS + "bari/sala-2/1002/"]
PAGINE[CS + "bari/sala-2/1002/"] = un_cinema("Odeon", "Taranto", (SALE, ("Sala 1", "20.10 / 7,00€"))).replace("Bari", "Taranto")
prove(("che film danno stasera a Bari?",), APP, "un cinema che dice di stare altrove: non letto", ("## Multisala Massimo", "Gli orari di Odeon adesso non si aprono."), ("20:10",))
PAGINE[CS + "bari/sala-2/1002/"] = vera.replace(f"( {SALE} )\n", "").replace("Sala 1\n", "Sala 1\n | Posti 90\n | Dolby Atmos\nPoltrone reclinabili\nAria condizionata\nParcheggio\nBar\n")
prove(("che film danno stasera a Bari?",), APP, "la scheda senza la riga fra parentesi, e sette righe prima delle ore", ("**Salsedine!** – 20:10, 0:10 (7,00 €)",))
due = un_cinema("Odeon", "Bari", (FARO, ("Sala 1", "18.30 / 8,00€")), (SALE, ("Sala 2", "20.10 / 7,00€")))
for che, rotta in (("un film senza titolo", due.replace(f"{SALE}\n( {SALE} )\nGenere:\nCommedia\nDurata:\n97 Minuti\nUscita al cinema:\n25/12/2026\nCast:\nInes Verdolini, Fulvio Aurora\nScheda Film\nTrailer\n", "")), ("le ore scritte in un altro modo", due.replace("20.10 / 7,00€", "20.10 (3D) / 7,00€"))):
    PAGINE[CS + "bari/sala-2/1002/"] = rotta
    prove(("che film danno stasera a Bari?",), APP, f"{che}: il cinema va fra quelli non letti, e le ore non finiscono sotto a un altro film", ("Gli orari di Odeon adesso non si aprono.",), ("20:10", "18:30"))
PAGINE[CS + "bari/sala-2/1002/"] = vera
PAGINE[CS + "foggia/"] = provincia(Foggia=[("Citta del Cinema", va("foggia", 1))], Cerignola=[("Astra", va("foggia", 2))], **{f"Paese_{n}": [(f"Sala {n}", va("foggia", 10 + i))] for i, n in enumerate(("Uno", "Due", "Tre", "Quattro", "Cinque"))})
PAGINE |= {CS + "foggia/sala-1/1001/": un_cinema("Citta del Cinema", "Foggia", (FARO, ("Sala 1", "18.30 / 8,00€"))), CS + "foggia/sala-2/1002/": un_cinema("Astra", "Cerignola", (SALE, ("Sala 1", "20.10 / 7,00€")))}
prove(("che film danno stasera all'Astra di Foggia?", "che film danno stasera al cinema Astra di Foggia?"), APP, "l'Astra sta in un altro paese, e lo dice", ("Astra è a Cerignola.\n", "a Cerignola", "20:10"), ("a Foggia", "18:30"))
PAGINE[CS + "foggia/"] = PAGINE[CS + "foggia/"].replace("Citta del Cinema", "Astra Foggia")
prove(("che film danno stasera all'Astra di Foggia?",), APP, "se in citta' ce n'e' uno solo e si chiama cosi', e' quello", ("18:30",), ("Cerignola", "20:10"))
prove(("che film danno stasera al Lumiere di Gallipoli?",), APP, "a Gallipoli c'e' un altro cinema, e il Lumiere e' a Lecce", ("Multisala Lumiere è a Lecce.\n", "(Multisala Lumiere a Lecce, 31 dicembre)", "20:30"), ("a Gallipoli", "20:45"))
prove(("che film danno stasera a Gallipoli tranne al Teatro Ines?",), LASCIA, "a Gallipoli c'e' solo quello: «li' non ci sono cinema» sarebbe falso")
# a chi sa in che provincia sta un paese (open-meteo) non arriva mai un nome di persona
FUORI.clear()
for t in ("che film danno stasera al cinema a Ines?", "che film danno stasera al cinema in Fulvio?", "che film danno stasera a Marina?", "che film danno stasera a Fulvio Verdolini?", "che film danno stasera al cinema vicino a Ines?", "che film danno stasera vicino a casa di Fulvio?", "Ines è di Bari, che film danno lì stasera?", "sono con Giulia Verdolini, che film danno stasera al cinema?", "che film danno stasera al cinema da Nunzia Verdolini?", "Ines abita a Bari, che film danno stasera al cinema?", "Fulvio è a Bari, che film danno stasera al cinema?"):
    chi, che = come(t)
    ver("Bari" not in t or "Cinema a Bari" in che or "a Bari" in che, f"«{t}»: se il posto c'e', e' quello", (chi, che[:300]))
QUALE = [{"role": "user", "content": "che film danno stasera al cinema?"}, {"role": "assistant", "content": in_che_citta.GLI_ORARI}]
prove(("Ines abita a Bari", "Fulvio sta a Bari", "Ines è di Bari"), APP + DATI, "a «in quale città vuoi andare?» risponde Bari, e non un nome", ("a Bari",), prima=QUALE)
prove(("Ines", "da Fulvio", "Fulvio Verdolini"), LASCIA, "un nome non e' una citta'", prima=QUALE)
ver(not FUORI, "nessun nome di persona va a chiedere in che provincia sta", FUORI)
for t in ("Gallipoli", "Casalecchio di Reno", "San Severo", "Francavilla Fontana"):
    come(f"che film danno stasera a {t}?")
ver(set(FUORI) == {"Gallipoli", "Casalecchio di Reno", "San Severo", "Francavilla Fontana"}, "un paese sì, anche se si chiama come una persona", FUORI)
ver(all(len(f) == 5 for f in getattr(F, "_IN_FONDO", {"": ()}).values()) and set(getattr(F, "_IN_FONDO", ())) == set(F._FRASI), "le frasi in fondo ci sono in tutte e sei le lingue")

# ---- la sera di San Silvestro i cinema chiudono presto (31/12/2026): si dice, e si danno quelli di oggi. Prima c'era l'elenco della giornata senza una parola, o l'AI che cercava altrove
UNO_E_DUE = lambda a, b: {CS + "trieste/": provincia(Trieste=[("Aurora", va("trieste", 1)), ("Moderno", va("trieste", 2))]), CS + "trieste/sala-1/1001/": un_cinema("Aurora", "Trieste", (FARO, ("Sala 1", a))), CS + "trieste/sala-2/1002/": un_cinema("Moderno", "Trieste", (SALE, ("Sala 1", b)))}  # noqa: E731
PAGINE |= UNO_E_DUE("15.00 / 6,00€ - 17.00 / 6,00€", "16.10 / 5,50€")
r, volte, _v = chat("che film danno stasera a Trieste?")
ver(volte == 0 and r.startswith("Stasera a Trieste non risultano spettacoli: oggi l'ultimo è alle 17:00.") and all(x in r for x in ("Aurora", "Moderno", "15:00, 17:00 (6,00 €)", "16:10 (5,50 €)")), "stasera non c'e' niente: lo dice, e da' quelli di oggi", (volte, r))
r, volte, _v = chat("che film danno stasera a Trieste?", ora=16)
ver(volte == 0 and "17:00" in r and "15:00" not in r, "alle quattro del pomeriggio: solo quelli che devono ancora cominciare", (volte, r))
r, volte, _v = chat("che film danno stasera a Trieste?", ora=20)
ver(volte == 0 and "Stasera a Trieste non risultano spettacoli" in r and "l'ultimo era alle 17:00" in r and "15:00" not in r and "Aurora" not in r, "alle otto di sera: sono gia' cominciati tutti, e non si elencano", (volte, r))
r, volte, _v = chat("what movies are playing tonight in Trieste?")
ver(volte == 0 and "17:00" in r and "Stasera" not in r and "spettacoli" not in r and "Aurora" in r, "in inglese risponde in inglese", (volte, r))
ver(set(getattr(F, "_STASERA_NIENTE", ())) == set(F._FRASI) and all(len(f) == 3 for f in getattr(F, "_STASERA_NIENTE", {"": ()}).values()), "la frase c'e' in tutte e sei le lingue")
prove(("che film danno oggi a Trieste?", "film a Trieste", "cinema Trieste"), APP, "chi chiede di oggi ha la giornata, senza parlare della sera", ("15:00", "16:10"), ("non risultano spettacoli",))
prove(("che film danno stasera a Trieste vicino alla stazione?",), APP, "«vicino a»: gli indirizzi non ci sono, e lo dice l'app", ("Stasera a Trieste non risultano spettacoli", "Non so quali cinema sono vicino alla stazione", "Questi sono tutti quelli di Trieste."))
prove(("che film danno stasera a Trieste dopo le 21?",), DATI, "a quell'ora non c'e' niente: all'AI si dice quando e' l'ultimo", ("non c'e' nessuno spettacolo", "alle 17:00"))
PAGINE |= UNO_E_DUE("17.30 / 6,00€ - 20.30 / 6,00€", "16.10 / 5,50€")
r, volte, _v = chat("che film danno stasera a Trieste?")
ver(volte == 0 and "20:30 (6,00 €)" in r and "non risultano spettacoli" not in r and "17:30" not in r, "uno spettacolo la sera c'e': la risposta di sempre", (volte, r))
prove(("che film danno stasera a Trieste dopo le 21?",), DATI, "dopo le 21 no, e lo dice", ("non c'e' nessuno spettacolo", "alle 20:30"))
del PAGINE[CS + "trieste/sala-2/1002/"]
PAGINE[CS + "trieste/sala-1/1001/"] = un_cinema("Aurora", "Trieste", (FARO, ("Sala 1", "15.00 / 6,00€ - 17.00 / 6,00€")))
chi, che = come("che film danno stasera a Trieste?")
ver(not (chi == "app" and "non risultano spettacoli" in che), "un cinema non si e' aperto: che stasera non ci sia niente non si puo' dire", (chi, che))

# ---- due siti insieme (31/12/2026): a Taranto comingsoon.it oggi aveva gli orari di un cinema su tre, e gli altri due, venti spettacoli, stavano su mymovies.it; a Catania al contrario. «Non risultano» si dice solo se non ce ne sono da nessuna delle due parti
def come_la_vera(citta, **film):
    """La pagina di una citta' di mymovies.it, riga per riga come la legge il server: tre cinema per film, e gli altri sotto al pulsante «ALTRI CINEMA». {titolo: [(cinema, righe)]}."""
    righe = [f"Cinema {citta}: programmazione nelle sale | MYmovies.it", "Home", "Film al cinema", f"Cinema {citta}"]
    for titolo, sale in film.items():
        righe += ["GUARDA IL TRAILER", "MYMONETRO", "- GIUDIZIO MEDIO", "2.73", "- CONSIGLIATO SÌ", titolo.upper().replace("_", " "), "Un guardiano scopre che la luce del faro attira qualcosa.", "Commedia", "-", "Italia", "2026", ".", "Durata 97 Minuti.", "Un film di", "Fulvio Verdolini", ".", "Uscita", "25", "dicembre 2026", ".", "Espandi ▽", "Recensione ❯", f"OGGI  A {citta.upper()}"]
        for n, (nome, *dentro) in enumerate(sale):
            righe += [*(["ALTRI CINEMA", "keyboard_arrow_down"] if n == 3 else []), "\ue325", "tel: 099111111", "\ue55f", nome, "\ue409", *dentro]
        righe += [*(["CHIUDI", "keyboard_arrow_up"] if len(sale) > 3 else []), "In", f"provincia di {citta}", "anche a:", "Martina", "Recensione"]
    return "\n".join([*righe, "Copyright© 2000 - 2026 MYmovies.it"])


PAGINE |= {CS + "taranto/": provincia(Taranto=[("Aurora", va("taranto", 1)), ("Multisala Stella", va("taranto", 2)), ("Eden", va("taranto", 3))]),
           CS + "taranto/sala-1/1001/": un_cinema("Aurora", "Taranto", (FARO, ("Sala 1", "18.30 / 6,00€"))), CS + "taranto/sala-2/1002/": un_cinema("Multisala Stella", "Taranto"), CS + "taranto/sala-3/1003/": un_cinema("Eden", "Taranto"),
           MM + "taranto/": come_la_vera("Taranto", **{"Salsedine!": [("CINEMA Stella Multisala", "16:10", "20:45")], "IL_FARO_DI_VERDOLINI": [("CINEMA Stella Multisala", "VAI AL CINEMA STELLA", "Acquista a € 7,20", "›", "21:50"), ("CINEMA Aurora", "18:30"), ("CINEMA Nuovo Verdolini", "19:00")]})}
r, volte, _v = chat("che film danno stasera a Taranto?")
ver(volte == 0 and all(x in r for x in ("## Aurora", "18:30 (6,00 €)", "## Multisala Stella", "20:45", "21:50", "Nuovo Verdolini", "19:00")) and "16:10" not in r, "due cinema su quattro li ha solo l'altro sito: ci sono tutti, coi loro orari", (volte, r))
ver(r.count("Stella") == 1 and r.count("Aurora") == 1 and r.count("**Il Faro di Verdolini**") == 3 and "IL FARO" not in r, "lo stesso cinema, che di la' si chiama in un altro modo, una volta sola; e i film scritti in un modo solo", r)
ver("Di Eden oggi non ho trovato gli orari." in r and "Niente di quello" not in r, "quello che non ha orari da nessuna parte: non li ha trovati, e non «è chiuso»", r)
con_le_fonti = in_chat([], "che film danno stasera a Taranto?", "")[0]
ver({MM + "taranto/", CS + "taranto/"} <= {f.get("url") for f in con_le_fonti.get("fonti") or ()}, "fra le fonti ci sono tutti e due i siti", con_le_fonti.get("fonti"))

# «Stasera niente»: un sito solo non basta per dirlo
PAGINE |= UNO_E_DUE("15.00 / 6,00€ - 17.00 / 6,00€", "16.10 / 5,50€")
PAGINE[MM + "trieste/"] = come_la_vera("Trieste", **{"Salsedine!": [("CINEMA Verdolini", "16:10", "21:15")]})
r, volte, _v = chat("che film danno stasera a Trieste?")
ver(volte == 0 and "21:15" in r and "Verdolini" in r and "non risultano spettacoli" not in r and "17:00" not in r, "su un sito la sera e' vuota, sull'altro c'e' uno spettacolo alle 21:15: non dice che stasera non c'e' niente", (volte, r))
PAGINE[MM + "trieste/"] = come_la_vera("Trieste", **{"Salsedine!": [("CINEMA Verdolini", "16:10", "17:20")]})
r, volte, _v = chat("che film danno stasera a Trieste?")
ver(volte == 0 and r.startswith("Stasera a Trieste non risultano spettacoli: oggi l'ultimo è alle 17:20.") and "Verdolini" in r, "vuota su tutti e due: lo dice, e l'ultimo di oggi e' quello piu' tardi dei due siti", (volte, r))
PAGINE[CS + "trieste/sala-2/1002/"] = un_cinema("Moderno", "Trieste")
del PAGINE[MM + "trieste/"]
chi, che = come("che film danno stasera a Trieste?")
ver(not (chi == "app" and "non risultano spettacoli" in che), "un cinema senza orari, e l'altro sito che non risponde: non si puo' dire", (chi, che))
PAGINE[MM + "trieste/"] = come_la_vera("Trieste", **{"Salsedine!": [("CINEMA Aurora", "15:00")]})
chi, che = come("che film danno stasera a Trieste?")
ver(chi == "app" and "Stasera a Trieste non risultano spettacoli" in che and "Moderno" in che, "un cinema senza orari da nessuna delle due parti: lo dice, e nomina anche quello", (chi, che))

# «vicino a Termini»: con l'elenco davanti un'AI vera ha inventato vie e chilometri, due volte su due
prove(("che film danno stasera a Taranto vicino al porto?", "che film danno stasera vicino al porto a Taranto?", "che film danno stasera a Taranto, vicino al porto?"), APP, "quanto distano non lo sa: lo dice, e li da' tutti", ("Non so quali cinema sono vicino al porto, perché qui gli indirizzi non ci sono. Questi sono tutti quelli di Taranto.", "## Aurora", "Nuovo Verdolini"))
prove(("che film danno stasera a Taranto qui vicino?", "che film danno a Taranto vicino a casa mia?"), APP, "vicino a lui", ("Non so quali cinema sono i più vicini a te", "## Aurora"))
prove(("what movies are playing tonight in Taranto near the harbour?",), APP, "in inglese", ("I can't tell which cinemas are near the harbour", "all the ones in Taranto"), ("Non so",))
prove(("che film danno stasera a Bari e vicino a Lecce?",), LASCIA, "sono due citta': non se ne sceglie una")
prove(("che film danno stasera a Taranto vicino al porto con parcheggio?", "che film danno stasera a Taranto vicino al porto dove si mangia bene?"), LASCIA + DATI, "con un'altra condizione l'elenco non basta")

# un paese che su comingsoon.it non ha cinema, e su mymovies.it ha la sua pagina
PAGINE[MM + "lecce/galatina/"] = come_la_vera("Galatina", **{"Salsedine!": [("CINEMA Verdolini", "18:10", "20:30")]})
r, volte, _v = chat("che film danno stasera a Galatina?")
ver(volte == 0 and "Verdolini" in r and "20:30" in r and "Aurora" not in r and "non risultano cinema" not in r and MM + "lecce/galatina/" in CHIESTE, "Galatina: il suo cinema, e non quelli della provincia", (volte, r, CHIESTE))

# l'altro sito e' lento, o non risponde: bastano gli orari che ci sono
veloce, attesa = webpage.leggi_pagina, F.IN_PIU


async def lenta(url, *a):
    if url.startswith(MM):
        await asyncio.sleep(3)
    return await veloce(url, *a)


webpage.leggi_pagina, F.IN_PIU = lenta, 0.1
r, volte, _v = chat("che film danno stasera a Taranto?")
ver(volte == 0 and "18:30 (6,00 €)" in r and "Di Multisala Stella ed Eden oggi non ho trovato gli orari." in r.replace("Stella e Eden", "Stella ed Eden"), "mymovies.it non risponde in tempo: gli orari dell'altro ci sono lo stesso, e di quelli che mancano lo dice", (volte, r))
webpage.leggi_pagina, F.IN_PIU = veloce, attesa

# una citta' grande: prima mymovies.it, tutta, anche sotto al pulsante «ALTRI CINEMA»; e quelli che ha solo comingsoon.it li apre uno per uno
prima_era = PAGINE[MM + "bologna/"]
PAGINE[MM + "bologna/"] = come_la_vera("Bologna", IL_FARO_DI_VERDOLINI=[(f"CINEMA {n}" if "UCI" not in n else n, "18:40", "21:15") for n, _v in TANTI])
r, volte, _v = chat("che film danno stasera a Bologna?")
ver(volte == 0 and "e altri 9 cinema" in r and not any("sala-" in u for u in CHIESTE), "dodici cinema, nove sotto al pulsante: li legge tutti, e non apre altro", (volte, r, CHIESTE))
tutti = F._dalla_citta(MM + "bologna/", PAGINE[MM + "bologna/"].replace("\nCINEMA Medica\n", "\n\n051111111\n\nCINEMA Medica\nVersione 3D:Versione originale con sottotitoli:\n").replace("\nCINEMA Jolly\n", "\nCINEMA Jolly\nATMOS\n")) or {}
ver(sorted(tutti) == sorted("UCI Cinemas Meridiana" if "UCI" in n else f"Cinema {n}" for n, _v in TANTI), "ognuno col suo nome: il telefono su una riga sua, «ATMOS» e «Versione 3D» non sono nomi di cinema", sorted(tutti))
ver([x[1] for x in tutti.get("Cinema Medica", {}).get("Il Faro di Verdolini", [])] == ["in lingua originale, coi sottotitoli"] * 2 or all("originale" in x[1] for x in tutti.get("Cinema Medica", {}).get("Il Faro di Verdolini", [("", "")])), "di due scritte attaccate conta l'ultima", tutti.get("Cinema Medica"))
PAGINE[MM + "bologna/"] = come_la_vera("Bologna", IL_FARO_DI_VERDOLINI=[(f"CINEMA {n}", "18:40", "21:15") for n, _v in TANTI[:8]])
r, volte, _v = chat("che film danno stasera a Bologna?")
ver(volte == 0 and {u.rpartition("/sala-")[2] for u in CHIESTE if "sala-" in u} == {"9/1009/", "10/1010/", "11/1011/", "12/1012/"} and "UCI Cinemas Meridiana 22:10" in r and "i cinema sono" not in r, "quattro li ha solo comingsoon.it: apre quei quattro, e ci sono anche loro", (volte, r, CHIESTE))
PAGINE[MM + "bologna/"] = prima_era

# lo stesso cinema con due nomi, e due cinema che si somigliano
for uno, altro, paese, lui in (("Multisala Stella", "Cinema Stella Multisala", "Taranto", True), ("UCI Cinemas Taranto", "Uci Cinemas Verdolini", "Taranto", True), ("Altrocinema", "Laltrocinema Verdolini", "Matera", True), ("Casa Cinema", "Cinema CasaCinema", "Napoli", True), ("Cinema Roma", "Cinema Romano", "Trieste", False),
                               ("Aurora", "Eden", "Taranto", False), ("Cineteatro Aurora d'Essai", "Aurora", "Lecce", True), ("Sala Verdi", "Sala Rossini", "Lecce", False)):
    ver(bool(F._quanto_e_lui(uno, altro, paese)) == lui, f"«{uno}» e «{altro}»: {'lo stesso' if lui else 'due cinema'}", F._quanto_e_lui(uno, altro, paese))
quali = [("Eplanet Catania", "u1", "Catania"), ("Eplanet Stella Catania", "u2", "Catania")]
ver(F._a_coppie(quali, {"Eplanet Stella": {}, "Eplanet Verdolini": {}}, "Catania", {}) == {"Eplanet Stella Catania": "Eplanet Stella"}, "due multisale della stessa catena: ognuna la sua, e nel dubbio nessuna", F._a_coppie(quali, {"Eplanet Stella": {}, "Eplanet Verdolini": {}}, "Catania", {}))
ore = {"Salsedine!": [("16:10", "", ""), ("18:20", "", "")], "Il Faro": [("21:00", "", "")]}
ver(F._a_coppie([("Museo Verdolini", "u1", "Milano")], {"Cineteca Milano MIC": ore}, "Milano", {"Museo Verdolini": F.Cinema("Museo Verdolini", "u1", ore)}) == {"Museo Verdolini": "Cineteca Milano MIC"}, "due nomi diversi, gli stessi film alle stesse ore: e' lui")

# la pagina e' proprio di quella citta'
for posto, testa, sua in (("reggiocalabria", "Cinema Reggio Calabria", True), ("reggiocalabria", "Cinema Reggio Emilia", False), ("forlicesena", "Cinema Forlì Cesena", True), ("lecce", "Cinema Lecco", False), ("santa-maria", "Cinema Santa Marinella", False)):
    ver(F._parla_di(posto, testa) == sua, f"«{testa}», per {posto}: {'è la sua' if sua else 'di un altro posto'}")
ver(in_che_citta._posti("che film danno stasera a Reggio Calabria?") == {"reggio di calabria"} or len(in_che_citta._posti("che film danno stasera a Reggio Calabria?")) == 1, "«Reggio Calabria» e' una citta' sola, non una citta' e una regione", in_che_citta._posti("che film danno stasera a Reggio Calabria?"))


# ---- in Jack Code, col PC acceso: la stessa domanda la legge il server in due secondi, senza aprire il browser. Se vuole vedere il sito, o farci qualcosa, si apre come prima
class Vuoto(Sito):
    CASA, TIT, MENU = "https://sitovero.test", "Sito", []

    def pagine(self):
        return {"/": ("Cinema", [("Aurora", "/aurora", "")], ["Il programma di oggi"])}


def in_code(testo, prima=(), ora=12):
    """(la risposta, quante domande all'AI, quante volte ha toccato il browser)."""
    oggi_e(2026, 12, 31, ora)
    F._LETTE.clear()
    FATTI.clear()
    r, volte = jack(Vuoto(), testo, *["Guardo il sito."] * 3, prima=list(prima))
    return r["reply"], len(volte), sum(str(che).startswith("browser") for che, _d in FATTI)


for detto in ("che film danno stasera a Lecce?", "cosa danno al cinema stasera a Lecce?", "film stasera Lecce", "che film mettono stasera a Lecce?"):
    r, volte, aperti = in_code(detto)
    ver(not volte and not aperti and "Multisala Lumiere" in r and "19:00, 21:00 (5,50 €)" in r, f"in Jack Code, «{detto}»: subito, senza aprire niente", (volte, aperti, r[:300]))
r, volte, aperti = in_code("Lecce", prima=[{"role": "user", "content": "che film danno stasera al cinema?"}, {"role": "assistant", "content": in_che_citta.GLI_ORARI}])
ver(not volte and not aperti and "Multisala Lumiere" in r, "«Lecce», sotto a «in quale città?»: lo stesso", (volte, aperti, r[:300]))
r, volte, aperti = in_code("what movies are playing tonight in Lecce?")
ver(not volte and not aperti and "Multisala Lumiere" in r and "stasera" not in r, "in inglese risponde in inglese", (volte, aperti, r[:300]))
for detto in ("guidami a vedere che film danno stasera a Lecce", "apri il sito e dimmi che film danno stasera a Lecce", "che film danno stasera a Lecce su verdolinicinemas.it?", "che film danno stasera a Lecce? Salvali in un file", "prenota due biglietti al cinema stasera a Lecce", "che film danno stasera a Lecce? Mandali su WhatsApp a Ines"):
    ver(not getattr(F, "in_code", lambda *_a: "x")(detto), f"«{detto}»: vuole il sito, o altro: si lavora sul PC", detto)
ver(not getattr(F, "in_code", lambda *_a: "x")("consigliami un ristorante a Lecce") and not getattr(F, "in_code", lambda *_a: "x")("che film danno domani a Lecce?"), "un'altra domanda, o un altro giorno: come prima")
pagine_dirette.ACCESE = False
r, volte, aperti = in_code("che film danno stasera a Lecce?")
ver(bool(volte or aperti), "spente con JACK_PAGINE_DIRETTE=0: si apre il browser, come prima", (volte, aperti, r[:200]))
pagine_dirette.ACCESE = True

# «C'è un film per bambini stasera?», «un horror», «una commedia»: quali sono, dove e a che ora lo dice l'app all'AI. Prima elencava tutto senza rispondere alla domanda (AI vera, 31/12/2026)
def davanti(testo, **k):
    """Quello che l'app mette davanti all'AI. "" = non sono domande per queste pagine."""
    _r, volte, visto = chat(testo, "Ecco.", **k)
    return visto if volte and "i film e gli orari veri di oggi" in visto else ""


v = davanti("c'è un film per bambini stasera a Lecce?")
ver("L'utente vuole un film per bambini, e all'ora che chiede" in v and "non ce n'e' nessuno: dillo per prima cosa." in v and "Nonna al Volante: Multisala Lumiere 16:15" in v, "per bambini, stasera: non ce n'e', e quello delle 16:15 lo propone", v)
v = davanti("c'è un film per bambini oggi a Lecce?")
ver("All'ora che chiede, di animazione o per famiglie, ci sono: Nonna al Volante (Animazione, Family): Multisala Lumiere 16:15. Comincia da questi." in v, "per bambini, oggi: c'e', con cinema e ora", v)
for t in ("che film danno oggi a Lecce? sono con i miei figli", "un cartone per mia figlia oggi al cinema a Lecce", "film d'animazione oggi a Lecce", "danno qualche cartone animato oggi a Lecce?", "movies for kids today in Lecce", "cinema per bambini oggi a Lecce"):
    v = davanti(t)
    ver("ci sono: Nonna al Volante" in v, f"«{t}»: lo stesso", v[-600:])
v = davanti("c'è una commedia al cinema stasera a Lecce?")
ver("L'utente vuole una commedia." in v and "ci sono: Salsedine! (Commedia): Aurora d'Essai 19:00, 21:00; Multisala Lumiere 20:30. Comincia da questi." in v, "una commedia: quali, dove e quando", v)
for t, che in (("c'è un horror stasera a Lecce?", "un horror"), ("voglio vedere un thriller stasera a Lecce", "un thriller"), ("scary movies tonight in Lecce", "un horror"), ("c'è un giallo al cinema stasera a Lecce?", "un thriller")):
    v = davanti(t)
    ver(f"L'utente vuole {che}, e all'ora che chiede, di quel genere, non ce n'e' nessuno: dillo per prima cosa." in v, f"«{t}»: stasera non ce n'e'", v[-600:])
for t in ("un film stasera a Lecce, ma non una commedia", "un film al cinema stasera a Lecce ma non horror"):
    v = davanti(t)
    ver(v and "L'utente vuole" not in v, f"«{t}»: i dati ci sono, e quello che non vuole non glielo cerca", v[-600:])
for t in ("una commedia stasera a Lecce", "horror night stasera a Lecce", "un horror su netflix stasera", "festa horror stasera a Lecce"):
    ver(not davanti(t), f"«{t}»: puo' essere un teatro, una festa, la tv: si cerca come prima")
r, volte, _v = chat("che film danno stasera a Lecce?")
ver(volte == 0 and "L'utente vuole" not in r, "chi non chiede un genere ha l'elenco, come prima", (volte, r))

# il genere sta gia' nella pagina della citta', sotto al titolo: quello dei film di cui non si apre la scheda viene da li'
F._GENERI.clear()
F._dalla_citta(MM + "taranto/", come_la_vera("Taranto", **{"Salsedine!": [("CINEMA Verdolini", "18:10")], "NONNA_AL_VOLANTE_(ANTEPRIMA)": [("CINEMA Verdolini", "16:00")]}).replace("NONNA AL VOLANTE (ANTEPRIMA)", "NONNA AL VOLANTE\n(ANTEPRIMA)", 1).replace("Commedia\n-\nItalia", "Animazione\n,\nAvventura\n-\nItalia", 2).replace("Animazione\n,\nAvventura\n-\nItalia", "Commedia\n-\nItalia", 1))
ver(F._GENERI == {"salsedine": "Commedia", "nonna-al-volante": "Animazione, Avventura"}, "«SALUTE!», una frase, «Commedia»: il genere di ogni film", F._GENERI)

# «in Florence» e «a Firenze» sono gli stessi cinema: col nome inglese alcuni uscivano due volte
QUANTI = ("Arlecchino", "Bristol", "Capitol", "Diamante", "Europa", "Fossolo", "Galliera", "Jolly", "Lumiere", "Medica", "Odeon", "Stella Firenze")
PAGINE |= {CS + "firenze/": provincia(Firenze=[(n, va("firenze", i)) for i, n in enumerate(QUANTI, 1)]), **{CS + f"firenze/sala-{i}/{1000 + i}/": un_cinema(n, "Firenze", (FARO, ("Sala 1", "18.30 / 8,00€"))) for i, n in enumerate(QUANTI, 1)},
           MM + "firenze/": come_la_vera("Firenze", **{"Salsedine!": [(f"CINEMA {n.removesuffix(' Firenze')}", "19:10") for n in QUANTI if n != "Medica"], "IL_FARO_DI_VERDOLINI": [("CINEMA Welcome to Florence", "20:00"), ("CINEMA Stella", "21:00")]})}


def quali(testo):
    F._LETTE.clear()
    letti = asyncio.run(F.leggi(testo))
    return letti and (letti.citta, sorted(c.nome for c in letti.cinema))


it, en = quali("che film danno stasera a Firenze?"), quali("what movies are playing tonight in Florence?")
ver(it and en and it[1] == en[1] and len(it[1]) == len(set(it[1])) == 13 and en[0] == "Florence", "gli stessi cinema, una volta sola, e la citta' com'e' scritta nella domanda", (it, en))

# i due siti si mettono insieme una volta sola: rifatto per ognuno dei quaranta cinema di Roma erano sette secondi di conti, e con altre richieste insieme non si faceva in tempo (AI vera, 31/12/2026)
quante, vera = [], F._a_coppie
F._a_coppie = lambda *a: quante.append(1) or vera(*a)
ver(quali("che film danno stasera a Firenze?") == it and len(quante) <= 2, "una citta' grande: i cinema dei due siti si accoppiano una volta sola", len(quante))
F._a_coppie = vera

# l'ultimo dell'anno tanti cinema chiudono presto: i film ci sono, ma prima delle 18, e «niente di quello che cerchi» faceva pensare ad altro (31/12/2026)
PAGINE |= {CS + "udine/": provincia(Udine=[("Aurora", va("udine", 1)), ("Moderno", va("udine", 2)), ("Verdi", va("udine", 3))]), CS + "udine/sala-1/1001/": un_cinema("Aurora", "Udine", (FARO, ("Sala 1", "16.00 / 6,00€ - 21.00 / 6,00€"))),
           CS + "udine/sala-2/1002/": un_cinema("Moderno", "Udine", (SALE, ("Sala 1", "15.00 / 6,00€ - 17.00 / 6,00€"))), CS + "udine/sala-3/1003/": un_cinema("Verdi", "Udine", (SALE, ("Sala 1", "15.00 / 6,00€ - 19.00 / 6,00€")))}
r, volte, _v = chat("che film danno stasera a Udine?")
ver(volte == 0 and "21:00" in r and "19:00" in r and "Stasera niente, invece, da Moderno: gli spettacoli di oggi sono prima." in r and "quello che cerchi" not in r and "17:00" not in r, "un cinema che stasera e' chiuso, ma oggi no: lo dice cosi'", (volte, r))
r, volte, _v = chat("what movies are playing tonight in Udine?")
ver(volte == 0 and "Nothing tonight at Moderno: today's shows are earlier." in r, "e in inglese", (volte, r))
r, volte, _v = chat("a che ora danno Il Faro di Verdolini stasera a Udine?")
ver(volte == 0 and "21:00" in r and "Stasera niente, invece, da Moderno" in r and "Niente di quello che cerchi, invece, da Verdi." in r, "un film solo: chi stasera e' aperto ma non lo da', e chi e' chiuso, sono due cose", (volte, r))

# la risposta dell'AI era giusta, e la rovinavano i controlli dopo: «dopo le 18:30» preso per l'ora di un film (e al suo posto usciva l'elenco di tutta Roma), «per bambini non c'e' niente» mandato a cercare ancora (AI vera, 31/12/2026)
for detto, giusta in (("voglio portare mio figlio al cinema a Lecce stasera, cosa danno?", "Stasera a Lecce non ci sono film per bambini **dopo le 18:00**: l'unico per famiglie è finito nel pomeriggio (*Nonna al Volante* alle 16:15).\n\nI film di stasera sono per un pubblico più grande:\n\n"
                       "- **Salsedine!** – commedia: Aurora d'Essai 19:00, 21:00; Multisala Lumiere 20:30\n- **Il Faro di Verdolini** – azione: Multisala Lumiere 18:30, 21:15"),
                      ("c'è un film per bambini stasera a Lecce?", "No, stasera a Lecce non c'è nessun film per bambini.\n\nOggi pomeriggio però c'è **Nonna al Volante**, alle 16:15 al Multisala Lumiere."),
                      ("c'è un horror stasera a Lecce?", "No, stasera a Lecce non ci sono film horror. Se vuoi, posso controllare anche la programmazione di domani."),
                      ("c'è una commedia al cinema stasera a Lecce?", "Sì: **Salsedine!** è una commedia, e stasera la danno all'Aurora d'Essai alle 19:00 e alle 21:00, e al Multisala Lumiere alle 20:30. Altre commedie stasera non ce ne sono.")):
    CERCATE.clear()
    r, volte, _visto = chat(detto, giusta, "UN'ALTRA RISPOSTA.")
    ver(volte == 1 and len(CERCATE) <= 1 and all(x in r for x in re.findall(r"[^\n]{20,}", giusta)), f"«{detto}»: la risposta giusta resta com'e', senza cercare altro", (volte, CERCATE, r))
r, volte, _visto = chat("voglio portare mio figlio al cinema a Lecce stasera, cosa danno?", *["Stasera a Lecce non ci sono film per bambini.\n\n- **Salsedine!** – Aurora d'Essai 19:00, 22:45\n- **Il Faro di Verdolini** – Multisala Lumiere 18:30, 21:15"] * 4)
ver("22:45" not in r and "19:00" in r and "non ci sono film per bambini" in r, "un'ora inventata si corregge ancora, e quello che ha chiesto resta scritto sopra", r)
for riga, sono in (("Dopo le 21:15 c'è solo Salsedine", []), ("Salsedine: dopo le **19:00** niente", []), ("prima delle 19:00, entro le 20:00, fino alle 21:00, oltre le 22:00", []), ("after 19:00 and before 21:00", []), ("Salsedine alle 19:00, e dopo alle 21:00", [(19, 0), (21, 0)]),
                   ("Salsedine dalle 19:00", [(19, 0)]), ("Dopo le feste: Salsedine 19:00", [(19, 0)])):
    ore = [o for _n, segni in P._segni(riga, {"Salsedine": []}) for _p, che, o in segni if che == "o"]
    ver(ore == sono, f"«{riga}»: {len(sono)} orari di film", ore)

# una pagina fatta in un modo mai visto fa inciampare chi scrive l'elenco: si risponde come sempre
intanto, F.risposta = F.risposta, lambda *_a: 1 / 0
r, volte, _visto = chat("che film danno stasera a Lecce?", "Stasera a Lecce c'è Salsedine alle 21:00.", trovato="Lecce, stasera al cinema Salsedine alle 21:00")
ver(volte and "Salsedine" in r, "nella chat risponde l'AI, con quello che trova cercando", (volte, r[:300]))
r, volte, aperti = in_code("che film danno stasera a Lecce?")
ver(bool(volte or aperti), "in Jack Code si apre il browser", (volte, aperti, r[:200]))
F.risposta = intanto

esci()
