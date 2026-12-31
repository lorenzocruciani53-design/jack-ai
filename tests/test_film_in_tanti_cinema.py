"""Un film solo in tanti cinema: la pagina di una citta' con un film e sotto le sue sale, una dopo l'altra (30/12/2026).

Quella vera (mymovies.it, un film in una provincia) si leggeva come il programma di una multisala: «Bologna» e «Pianoro» diventavano film, i voti dei critici («2.50») orari, e a un cinema andavano le ore di un altro.
Qui la pagina e' fatta allo stesso modo, coi nomi inventati. Senza AI, senza rete, senza browser."""
from richiesta_intera import in_chat, oggi_e, ver, esci  # noqa: I001 - per primo: svuota le chiavi

import asyncio

from app import cerca_bene as B, orari_letti, prezzi_letti, programma_film as F, webpage

oggi_e(2026, 12, 30)   # un mercoledi'
URL = "https://www.mymovies.it/cinema/bologna/provincia/?f=100200"
MENU = "Il Faro di Verdolini a Bologna | MYmovies.it\nChiudi\n✕\nHome\nFilm\nFilm 2026\nFilm al cinema\nSerie TV 2026\nStasera in TV\nCinema Bologna\nAurora 4K\n4\nTeatro Ines\n3\nProvincia di Bologna\nCasalecchio di Reno\n14\nPianoro\n7\nSant'Agata Bolognese\n7\n" \
       "Film\ndi oggi a Bologna:\nSalsedine!\n14\nIl Faro di Verdolini\n8\nZia Verdolini e il fantasma\n4\nCerca un cinema\nBari\nBologna\nRimini\nIl Faro di Verdolini a Bologna\nGuida alla programmazione dei film in uscita nelle sale di provincia di Bologna.\n"
FONDO = "Recensione\n|\nCast\n|\nPubblico\n|\nForum\n|\nCinema Bologna\nAurora 4K\n4\nTeatro Ines\n3\nHome\n|\nBox Office\n|\nCopyright© 2000 - 2026 MYmovies.it"


def scheda(titolo, *cinema, voti=("2.73", "2.50", "2.42", "3.28"), durata=150, trama="Un guardiano scopre che la luce del faro attira qualcosa che non dovrebbe esistere."):
    """La scheda di un film com'e' scritta li': i voti, la trama, e i cinema. cinema: (telefono, nome, paese, come si compra, (ore), (ore in lingua originale))."""
    righe = ["", "GUARDA IL TRAILER", "", "", "MYMONETRO", "- GIUDIZIO MEDIO", voti[0], "- CONSIGLIATO SÌ", titolo.upper(), trama, "Azione", ",", "Fantascienza", "-", "Italia", "2026", ".", f"Durata {durata} Minuti.", "", "MYMOVIES.IT", voti[1], "", "CRITICA", voti[2], "", "PUBBLICO", voti[3],
             "Un film di", "Fulvio Verdolini", ".", "Uscita", "16", "dicembre 2026", ".", "Oggi tra i", "Film al cinema", "in", "561 sale", ".", trama, "Espandi ▽", trama, "Recensione ❯"]
    if cinema:
        righe.append("OGGI AL CINEMA")
    for telefono, nome, paese, compra, ore, originale in cinema:
        righe += ["", *([f"tel: {telefono}", ""] if telefono else []), nome, "", paese, *compra, *(["›"] if compra else []), *ore, *(["Versione originale con sottotitoli:", *originale] if originale else [])]
    return "\n".join(righe) + "\n"


AURORA = ("051000001", "Aurora 4K", "Bologna", ("VAI AL CINEMA Aurora 4K", "Acquista da € 7,29"), ("18:00",), ("14:45", "21:15"))
CENTRALE = ("", "Verdolini Cinema", "Bologna", ("VAI AL VERDOLINI CINEMA A PREZZO SCONTATO", "Acquista da € 6,70"), ("11:35", "16:00", "18:20", "20:50", "22:30"), ())
INES = ("051000002", "Multisala Ines", "Sant'Agata Bolognese", (), ("16:00", "18:45", "21:30"), ())
MERIDIANA = ("892000 (no prefisso)", "Astra Cinemas Meridiana", "Casalecchio di Reno", ("VAI A ASTRA CINEMAS A PREZZO SCONTATO", "Acquista da € 6,99"), ("10:20", "14:40", "17:20", "21:20"), ("15:50",))
FARO = "Il Faro di Verdolini"
PAGINA = MENU + scheda(FARO, AURORA, CENTRALE, INES, MERIDIANA) + FONDO
UNO_SOLO = MENU + scheda(FARO, INES) + FONDO
VUOTA = MENU + scheda(FARO) + FONDO
DUE_FILM = MENU + scheda(FARO, AURORA, INES) + scheda("Salsedine!", AURORA[:4] + (("17:30", "20:10"), ()), MERIDIANA[:4] + (("15:10", "22:10"), ()), durata=97) + FONDO
SALE = {"Aurora 4K, Bologna": ("18:00", "14:45", "21:15"), "Verdolini Cinema, Bologna": CENTRALE[4], "Multisala Ines, Sant'Agata Bolognese": INES[4], "Astra Cinemas Meridiana, Casalecchio di Reno": MERIDIANA[4] + MERIDIANA[5]}
TUTTE = {o for ore in SALE.values() for o in ore}


def per_sala(film):
    """{cinema: (le sue ore, in fila)} di un film letto."""
    fuori = {}
    for ora, come, _costa in film:
        fuori.setdefault(F._del_cinema(come)[0], []).append(F.scritta(ora))
    return {k: tuple(v) for k, v in fuori.items()}


# ---- 1. che cosa c'e' nella pagina
riga = B.film_in_sala(PAGINA)
ver(riga == ("IL FARO DI VERDOLINI (Azione, Fantascienza, 150 minuti): Aurora 4K, Bologna (biglietti da 7,29 €) 18:00 (versione originale con sottotitoli: 14:45 21:15); Verdolini Cinema, Bologna (biglietti scontati da 6,70 €) 11:35 16:00 18:20 20:50 22:30; "
              "Multisala Ines, Sant'Agata Bolognese 16:00 18:45 21:30; Astra Cinemas Meridiana, Casalecchio di Reno (biglietti scontati da 6,99 €) 10:20 14:40 17:20 21:20 (versione originale con sottotitoli: 15:50)"), "una riga sola: ogni cinema col suo paese, il suo prezzo e le sue ore", riga)
for come, legge in (("dei_cinema", F.dei_cinema), ("leggi", F.leggi)):
    film = legge(PAGINA)
    ver(list(film) == [FARO], f"{come}: un film solo. I paesi non sono film", list(film))
    ver(per_sala(film.get(FARO, ())) == SALE, f"{come}: a ogni cinema le sue ore, e solo quelle", per_sala(film.get(FARO, ())))
    ver([F.scritta(o) for o, c, _p in film.get(FARO, ()) if "originale" in c] == ["14:45", "21:15", "15:50"], f"{come}: quali sono in lingua originale", film)
    ver(F.di_piu_cinema(film), f"{come}: sono cinema diversi")
ver(not {(2, 50), (2, 42), (2, 73), (3, 28)} & {o for x in F.leggi(PAGINA).values() for o, _c, _p in x}, "i voti dei critici non sono orari")
for nome, pagina in (("quel giorno non lo danno", VUOTA), ("solo il menu", MENU + FONDO), ("niente", ""), ("la scheda tagliata a meta'", PAGINA[:PAGINA.index("OGGI AL CINEMA")])):
    ver(F.leggi(pagina) == {} and not B.film_in_sala(pagina), f"{nome}: nessun orario, nemmeno dai voti", (F.leggi(pagina), B.film_in_sala(pagina)))
ver(per_sala(F.leggi(PAGINA[:PAGINA.index("20:50")])[FARO])["Verdolini Cinema, Bologna"] == ("11:35", "16:00", "18:20"), "la pagina tagliata in mezzo a un cinema: quello che c'e' resta al suo posto", F.leggi(PAGINA[:PAGINA.index("20:50")]))
film = F.leggi(UNO_SOLO)
ver(list(film) == [FARO] and [F.scritta(o) for o, _c, _p in film[FARO]] == list(INES[4]) and not F.di_piu_cinema(F.dei_cinema(UNO_SOLO)), "in un cinema solo", film)
film = F.leggi(DUE_FILM)
ver(list(film) == [FARO, "Salsedine!"] and per_sala(film["Salsedine!"]) == {"Aurora 4K, Bologna": ("17:30", "20:10"), "Astra Cinemas Meridiana, Casalecchio di Reno": ("15:10", "22:10")}, "due film nella stessa pagina: ognuno coi suoi cinema", film)
ver("€" in riga and "€" not in B.film_in_sala(DUE_FILM), "i prezzi accanto ai cinema solo quando il film e' uno", B.film_in_sala(DUE_FILM))


# ---- 2. che cosa legge l'AI
def letta(chiesto, pagina=PAGINA, prima=(), url=URL):
    s = {"messages": [*({"role": c, "content": x} for c, x in prima), {"role": "user", "content": chiesto}], "user_message": chiesto, "chiesto": chiesto, "programmi": {}, "detti_prima": list(prima)}
    return s, asyncio.run(F.con_la_pagina(s, "leggi_pagina_web", {"url": url}, pagina))


STASERA = "a che ora fanno Il Faro di Verdolini stasera all'Astra Meridiana di Bologna e quanto costa?"
s, esito = letta(STASERA)
ver(esito.startswith(F._BLOCCO) and "(30 dicembre)" in esito[:120] and riga in esito[:1500], "comincia dal programma messo insieme, col giorno", esito[:400])
ver(not any(o in esito[1500:] for o in TUTTE), "le ore sono scritte una volta sola: sparse nella pagina, a quale cinema vanno lo decideva l'AI", [o for o in TUTTE if o in esito[1500:]])
ver(len(esito) <= webpage.MAX_CHARS, "e non e' piu' lungo di una pagina", len(esito))
(uno,) = s["programmi"].values()
ver(uno["piu_cinema"] and uno["giorno"] == (30, 12) and list(uno["film"]) == [FARO], "e l'app se lo ricorda: il giorno, il film, e che i cinema sono tanti", {k: v for k, v in uno.items() if k != "parole"})
s, esito = letta("a che ora fanno Il Faro di Verdolini domani a Bologna?")
ver(esito.startswith("(ATTENZIONE: qui ci sono solo gli orari del 30 dicembre, e l'utente vuole il 31 dicembre.") and riga in esito, "voleva domani, e li' c'e' solo «oggi»: lo deve sapere prima di rispondere", esito[:300])
ver(F._buoni(s, F._sue(s))[0] == [], "e per domani quegli orari non valgono")
s, esito = letta("a che ora fanno Il Faro di Verdolini oggi a Bologna?")
ver("ATTENZIONE" not in esito and F._buoni(s, F._sue(s))[0], "oggi invece sì", esito[:200])
s, esito = letta("dove fanno Il Faro di Verdolini stasera a Bologna?", VUOTA)
ver(F._BLOCCO not in esito and not s["programmi"], "quel giorno non lo danno: nessun programma inventato dai voti", esito[:200])
s, esito = letta("trovami una trattoria a Bologna", PAGINA, url="https://www.verdolini.test/trattorie")
ver(F._BLOCCO not in esito, "se non chiede di film, la pagina resta com'e'", esito[:200])


# ---- 3. che cosa arriva all'utente: a ogni cinema le sue ore
def esce(chiesto, risposta, pagina=PAGINA, prima=()):
    s, _esito = letta(chiesto, pagina, prima)
    return F.aggiusta(s, risposta, alla_fine=True)


DOVE, QUI = "dove fanno Il Faro di Verdolini stasera a Bologna?", "Stasera **Il Faro di Verdolini** lo trovi qui:\n\n"
for chiesto, risposta, deve, non_deve in (   # che cosa ha chiesto, che cosa ha scritto l'AI, che cosa deve esserci, che cosa deve sparire
    (STASERA, "All'Astra Cinemas Meridiana stasera **Il Faro di Verdolini** è in programma:\n\n- **18:00** – in lingua originale con sottotitoli\n- **21:15** – in italiano\n\nIl prezzo parte da **6,99 €**.", "Meridiana, Casalecchio di Reno: 21:20|6,99 €", "18:00|21:15"),
    (STASERA, "Stasera all'Astra Cinemas Meridiana:\n\n- **Il Faro di Verdolini**: 18:20, 20:50, 22:30", "Meridiana, Casalecchio di Reno: 21:20", "18:20|20:50|22:30"),
    (STASERA, "Stasera all'Astra Cinemas Meridiana:\n\n- **Il Faro di Verdolini**: 21:30", "Meridiana, Casalecchio di Reno: 21:20", "21:30"),
    (STASERA, "Stasera **Il Faro di Verdolini** all'Astra Cinemas Meridiana:\n\n- 18:20\n- 21:15", "Meridiana, Casalecchio di Reno: 21:20", "18:20|21:15"),
    ("a che ora fanno Il Faro di Verdolini stasera alla Multisala Ines?", "Alla Multisala Ines stasera **Il Faro di Verdolini** è alle **17:20** e alle **21:20**.", "Ines, Sant'Agata Bolognese: 18:45, 21:30", "17:20|21:20"),
    (DOVE, f"{QUI}- **Aurora 4K, Bologna**: 18:20, 21:20\n- **Verdolini Cinema, Bologna**: 18:20, 20:50, 22:30", "Aurora 4K, Bologna: 18:00|sottotitoli): 21:15|Verdolini Cinema, Bologna: 18:20, 20:50, 22:30", ""),
    (DOVE, f"{QUI}- **Aurora 4K**: 18:20, 21:20\n- **Verdolini Cinema**: 18:20, 20:50, 22:30", "Aurora 4K, Bologna: 18:00|sottotitoli): 21:15|Verdolini Cinema, Bologna: 18:20, 20:50, 22:30", ""),
    (DOVE, f"{QUI}- **Multisala Ines**: 18:45, 21:20\n- **Astra Cinemas Meridiana**: 21:30", "Ines, Sant'Agata Bolognese: 18:45, 21:30|Meridiana, Casalecchio di Reno: 21:20", ""),
):
    e = esce(chiesto, risposta)
    ver(all(x in e for x in deve.split("|")) and not any(x in e for x in non_deve.split("|") if x), f"le ore di un altro cinema: {risposta[-70:]!r}", e)
for chiesto, risposta in (   # queste sono giuste: non si toccano
    (STASERA, "Stasera all'Astra Cinemas Meridiana **Il Faro di Verdolini** è alle **21:20**. I biglietti partono da 6,99 €."),
    (DOVE, "Stasera **Il Faro di Verdolini** è all'Aurora 4K di Bologna alle 18:00, e in lingua originale coi sottotitoli alle 21:15."),
    ("quanto costa Il Faro di Verdolini all'Aurora di Bologna?", "All'Aurora 4K i biglietti partono da 7,29 €."),
    (STASERA, "Per vedere i posti rimasti bisogna aprire il sito del cinema: vuoi che lo faccia?"),
    ("a che ora fanno Il Faro di Verdolini stasera alla Multisala Ines?", "Alla Multisala Ines stasera **Il Faro di Verdolini** è alle **18:45** e alle **21:30**."),
    (DOVE, "Lo danno in quattro cinema:\n\n1. **Aurora 4K, Bologna**: 18:00 (in lingua originale 14:45 e 21:15)\n2. **Verdolini Cinema, Bologna**: 18:20, 20:50 e 22:30\n3. **Multisala Ines, Sant'Agata Bolognese**: 18:45 e 21:30\n4. **Astra Cinemas Meridiana, Casalecchio di Reno**: 21:20"),
):
    ver(esce(chiesto, risposta) == risposta, f"giusta, e resta com'e': {risposta[:70]!r}", esce(chiesto, risposta))
ver(esce("a che ora fanno Il Faro di Verdolini domani a Bologna?", "Per domani il programma non c'è ancora: posso guardare sul sito del cinema.") == "Per domani il programma non c'è ancora: posso guardare sul sito del cinema.", "per domani non mette gli orari di oggi")

# «Vai su astracinemas.it»: il sito non si apre, e la pagina trovata al suo posto ha tutti i cinema di Bologna. A lui interessano quelli (con un'AI vera, 30/12/2026: «THE SPACE BOLOGNA stasera offre», e sotto c'erano sei cinema)
TUTTI = ("ASTRA CINEMAS stasera offre questi film:\n\n- **Il Faro di Verdolini** – Aurora 4K: 18:00; Multisala Ines: 18:45, 21:30; Astra Cinemas Meridiana: 21:20\n- **Salsedine!** – Aurora 4K: 20:10; Astra Cinemas Meridiana: 22:10")
TRE_FILM = MENU + scheda(FARO, AURORA, CENTRALE, INES, MERIDIANA) + scheda("Salsedine!", AURORA[:4] + (("17:30", "20:10"), ()), MERIDIANA[:4] + (("15:10", "22:10"), ()), durata=97) + FONDO
for sito in ("astracinemas.it", "www.astra-cinemas.it", "https://www.astracinemas.it/bologna"):
    e = esce(f"vai su {sito} e dimmi che film danno stasera a Bologna", TUTTI, TRE_FILM)
    ver(all(x in e for x in ("21:20", "22:10", "Salsedine!", FARO)) and not any(x in e for x in ("Aurora", "Ines", "18:45", "20:10")), f"«vai su {sito}»: solo i suoi cinema", e)
for sito, perche in (("mymovies.it", "non e' di un cinema"), ("rexcinemas.it", "a Bologna non ne ha"), ("verdolini.test", "non e' di nessuno")):
    ver(esce(f"vai su {sito} e dimmi che film danno stasera a Bologna", TUTTI.replace("ASTRA CINEMAS stasera offre", "Stasera a Bologna ci sono"), TRE_FILM).count("Aurora") == 2, f"«vai su {sito}»: {perche}, e restano tutti")

# ---- 4. gli altri controlli su ore e prezzi, dopo quella pagina
s, _ = letta(STASERA)
s["letti_pc"] = [PAGINA]
for risposta, quanti in (("I biglietti partono da 6,99 €.", 0), ("All'Aurora partono da 7,29 €, al Verdolini Cinema da 6,70 €.", 0), ("Due biglietti all'Astra Meridiana costano 13,98 €.", 0), ("Il biglietto costa 9,50 €.", 1), ("All'Aurora 4K costa 8,40 €.", 1)):
    ver(len(prezzi_letti.inventati(s, risposta)) == quanti, f"{quanti} prezzi inventati: {risposta}", prezzi_letti.inventati(s, risposta))


# ---- 5. la chat intera: l'AI legge la pagina e sbaglia cinema, l'utente riceve quello giusto
async def finta(url, massimo=12_000, **_k):
    return PAGINA[:massimo]


webpage.leggi_pagina, vera = finta, webpage.leggi_pagina
r, volte = in_chat([], STASERA, [("leggi_pagina_web", {"url": URL})], "All'Astra Cinemas Meridiana stasera **Il Faro di Verdolini** è in programma:\n\n- **18:00** – in lingua originale\n- **21:15** – in italiano\n\nIl prezzo parte da **6,99 €**.")
webpage.leggi_pagina = vera
ver("21:20" in r["reply"] and "18:00" not in r["reply"] and "21:15" not in r["reply"] and "6,99" in r["reply"], "chi ha chiesto riceve l'orario del suo cinema", r["reply"])
ver(any(F._BLOCCO in str(m.get("content")) for m in volte[-1]), "e all'AI la pagina e' arrivata gia' messa insieme")

# ---- 6. pagine enormi: in fretta
import time  # noqa: E402
da = time.process_time()
for lunga in (MENU + scheda(FARO, *[AURORA, CENTRALE, INES, MERIDIANA] * 300) + FONDO, "GUARDA IL TRAILER\n" * 9000, PAGINA * 12, "\n".join(["tel: 1", "Aurora", "Bologna", "18:00"] * 9000)):
    F.leggi(lunga), B.film_in_sala(lunga)
ver(time.process_time() - da < 8, "le pagine enormi si leggono in fretta", time.process_time() - da)
esci()
