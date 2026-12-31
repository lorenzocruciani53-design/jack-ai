"""Ristoranti, mostre e film di un altro giorno: come si leggono le schede (app/dove_andare.py, app/film_altri_giorni.py, 31/12/2026).

Una scheda letta male manda qualcuno in un locale chiuso, o al cinema all'ora sbagliata. Le pagine sono finte, fatte come quelle vere, coi nomi inventati. Senza AI, senza rete."""
from richiesta_intera import esci, oggi_e, ver  # noqa: I001 - per primo: svuota le chiavi

import asyncio
import datetime
import json
import time

from app import dove_andare as D, film_altri_giorni as F, film_in_chat, pagine_dirette as P

oggi_e(2026, 12, 31, 12)   # un giovedi'
P.ACCESE = True
P.DETTO.set("")
PAGINE, CHIESTE = {}, []


async def scarica(url, *_a):
    CHIESTE.append(url)
    x = PAGINE.get(url, "")
    if isinstance(x, Exception):
        raise x
    if isinstance(x, tuple):
        await asyncio.sleep(x[0])
        return x[1]
    return x
D.scarica = scarica
VENERDI, DOMENICA = datetime.date(2027, 1, 1), datetime.date(2027, 1, 3)

# ---- 1. i telefoni, come si fanno da qui
for scritto, giusto in (("393287762408", "328 776 2408"), ("+39 (0)832 493085", "0832 493085"), ("0039 02 314492", "02 314492"), ("+390805232240", "080 5232240"), ("39-3313460403", "331 346 0403"), ("3933334444", "393 333 4444"), ("0805484792", "080 5484792"), ("06 48911987", "06 48911987"), ("", ""), (None, ""), ("chiama!", ""), ("12", "")):
    ver(D._tel(scritto) == giusto, f"telefono {scritto!r}", D._tel(scritto))


# ---- 2. i ristoranti
def scheda(nome, voto=4.0, voti=100, costa="€€", orari=("Fr 19:30–00:00",), **altro):
    return f'<script type="application/ld+json">{json.dumps({"@type": "Restaurant", "name": nome, "address": {"streetAddress": "Via Aurora 1"}, "telephone": "0832111111", "aggregateRating": {"ratingValue": voto, "ratingCount": voti}, "priceRange": costa, "openingHours": list(orari)} | altro)}</script>'


def paese(citta, pagina, *schede):
    chi = citta.lower()
    for n, s in enumerate(schede):
        PAGINE[f"{D.RISTORANTI}{chi}/ristorante/{n}/posto-{n}"] = s
    PAGINE[f"{D.RISTORANTI}{chi}/{pagina}"] = f"<head><title>{len(schede)} Locali a {citta}</title></head>" + "".join(f'<a href="/{chi}/ristorante/{n}/posto-{n}">' for n in range(len(schede))) + '<a href="/altrove/ristorante/9/posto-9">'


def righe(che, domanda="", giorno=VENERDI, citta="Lecce"):
    CHIESTE.clear()
    r = asyncio.run(D.ristoranti(citta, che, domanda, giorno))
    return r["elenco"].split("\n    ") if r else []


paese("Lecce", "ristoranti", scheda("Tre Amici", 5, 3), scheda("Onda", 4.5, 4000, "€€€"), scheda("Nebbia", 4.8, 5000, orari=("Fr Chiuso", "Su 12:30–15:00")), scheda("Molo", 4.1, 900, "10-15 €"), "<html>rotta</html>", scheda("Vela | Sushi", 4, 200, "gratis a tutti", orari=()))
nomi = lambda *a, **k: [r.split(" | ")[0] for r in righe(*a, **k)]  # noqa: E731
ver(nomi("ristorante") == ["Onda", "Molo", "Vela / Sushi", "Tre Amici", "Nebbia"], "prima chi ha tante recensioni buone, in fondo chi quel giorno e' chiuso", nomi("ristorante"))
ver(nomi("ristorante", giorno=DOMENICA)[0] == "Nebbia", "di domenica quello e' aperto, e gli altri no", nomi("ristorante", giorno=DOMENICA))
ver(nomi("ristorante", "senza spendere poco? no: economico")[0] == "Molo" and nomi("ristorante", "un posto elegante")[0] == "Onda", "economico, elegante")
r = righe("ristorante")
ver("il venerdì 19:30-24" in r[0] and "il venerdì di solito chiuso" in r[-1] and "gratis" not in r[3] and "altrove" not in str(CHIESTE), "gli orari di quel giorno, e un prezzo che non e' un prezzo non si dice", r)
ver(D._ore(["Mo 00:00–15:00, 19:00–23:00", "Tu 10–00", "We Chiuso", "boh", 3]) == {0: "12:00-15:00 e 19:00-23:00", 1: "10-24", 2: ""} and D._ore(None) == {}, "mezzogiorno scritto 00:00, e la mezzanotte", D._ore(["Mo 00:00–15:00, 19:00–23:00", "Tu 10–00", "We Chiuso"]))
ver(righe("ristorante cinese") == [] and righe("astronave") == [], "una cucina che li' non c'e': niente")
PAGINE[D.RISTORANTI + "lecce/pizzerie"] = PAGINE[D.RISTORANTI + "lecce/ristoranti"].replace("a Lecce<", "a Milano<")
ver(righe("pizzeria") == [], "il titolo parla di un'altra citta': niente")
PAGINE[D.RISTORANTI + "lecce/pizzerie"] = "<title>0 Locali a Lecce</title>"
ver(righe("pizzeria") == [], "zero locali: niente")
PAGINE[D.RISTORANTI + "lecce/pub"] = ConnectionError("giu'")
ver(righe("pub") == [], "il sito cade: niente, e la risposta resta")


# ---- 3. le mostre
def mostra(n, titolo, dove, da, a, citta="Milano", orari="", costa=""):
    PAGINE[f"https://www.arte.it/calendario-arte/milano/mostra-{n}"] = (f'<p><span class="lato">Orari:</span> {orari}</p>' if orari else "") + (f'<p><span class="lato">Costo del biglietto:</span> {costa}</p>' if costa else "")
    return f'<a href="/calendario-arte/milano/mostra-{n}" class="link_mostre_list"><span class="data">Dal {da} al {a}</span><span class="occhiello">{citta} | {dove}<span class="title"><h2>{titolo}</h2></span></a>'


PAGINE["https://www.arte.it/calendario-arte/milano"] = "".join((
    mostra(1, "Salsedine", "Palazzo Aurora", "1 ottobre 2026", "10 gennaio 2027", orari="da martedì a domenica 10-19", costa="intero 15 €"), mostra(2, "Finita", "Palazzo Aurora", "1 ottobre 2026", "30 dicembre 2026", orari="10-19"),
    mostra(3, "Futura", "Museo Cometa", "1 febbraio 2027", "3 marzo 2027"), mostra(4, "Altrove", "Museo Cometa", "1 ottobre 2026", "3 marzo 2027", citta="Pavia"), mostra(5, "Nebbia", "Galleria Verdolini", "1 ottobre 2026", "3 marzo 2027"),
    mostra(6, "Storta", "Museo Cometa", "31 febbraio 2026", "3 marzo 2027"), *(mostra(10 + n, f"Onda {n}", "Museo Cometa", "1 ottobre 2026", "3 marzo 2027") for n in range(12))))


def trova(domanda, consentiti=None):
    CHIESTE.clear()
    return asyncio.run(P.trova(domanda, consentiti))


r = trova("che mostre ci sono a Milano questo weekend? dimmi orari e prezzi")
tutto = r[0]["elenco"] if r else ""
ver(len(r) == 1 and tutto.startswith("Salsedine | Palazzo Aurora | fino al 10 gennaio 2027 | orari: da martedì a domenica 10-19 | biglietto: intero 15 €"), "la mostra, con le date, gli orari e il biglietto", r)
ver(not any(x in tutto for x in ("Finita", "Futura", "Altrove", "Storta")) and tutto.count("fino al") == D.RIGHE and "in tutto sono 14" in tutto and "orari: non scritti lì" in tutto, "finite, non ancora aperte e di altre citta': no; e quello che manca si dice", tutto)
r = trova("a che ora apre la mostra Nebbia a Milano?")
ver(not r or r[0]["elenco"].startswith("Nebbia"), "quella che ha nominato lui viene prima", r)
ver(trova("che mostre ci sono a Milano?", ["verdolini.test"]) == [] and not CHIESTE, "ha scelto lui i siti da usare: gli altri no")
for t in ("mostrami le foto di Milano", "mostra canina a Milano", "devo allestire una mostra a Milano", "che mostre ci sono?", "scrivi il testo per una mostra a Milano", "mostre" * 60, ""):
    ver(trova(t) == [] and not CHIESTE, f"«{t[:50]}»: non si apre niente", CHIESTE)
trova("che mostre ci sono a Milano per Ines Verdolini, che è in ospedale?")
ver(not any(x in str(CHIESTE).lower() for x in ("ines", "verdolini", "ospedale")), "negli indirizzi non arriva niente di suo", CHIESTE)

# ---- 4. i film di un altro giorno
CINEMA = [("Multisala Aurora", "Lecce"), ("Cinema Onda", "Lecce")]


async def elenco(_url):
    return [(n, p, f"{film_in_chat._CASA}/cinema/lecce/{n.lower().replace(' ', '-')}/") for n, p in CINEMA]
film_in_chat._elenco = elenco


def biglietti(titolo, *giorni):
    return f"<title>Acquisto biglietti - {titolo}</title>" + "".join(f'<span class="day"> {g} </span> <span class="month">{m}</span>' + "".join(f"<button type='button'>{o}</button>" for o in ore) for g, m, *ore in giorni)


CASA = film_in_chat._CASA
AURORA, ONDA = CASA + "/cinema/lecce/multisala-aurora/", CASA + "/cinema/lecce/cinema-onda/"
PAGINE |= {AURORA: '<a href="/cinema/lecce/multisala-aurora/ticket/?idf=1"><a href="/cinema/lecce/multisala-aurora/ticket/?idf=2"><a href="/cinema/lecce/multisala-aurora/ticket/?idf=1">', ONDA: "<html>solo oggi</html>",
           AURORA + "ticket/?idf=1": biglietti("Salsedine", ("31", "Dic", "17:00"), ("1", "Gen", "21:30", "16:00", "00:10"), ("2", "Gen", "15:00")), AURORA + "ticket/?idf=2": biglietti("Cometa &amp; Vela", ("31", "Dic", "18:00"))}
r = trova("che film danno domani a Lecce?")
ver(len(r) == 1 and "venerdì 1 gennaio 2027" in r[0]["titolo"] and r[0]["elenco"].split("\n    ")[0] == "Multisala Aurora | Salsedine | 16:00, 21:30, 00:10", "gli orari di domani, e la mezzanotte in fondo", r)
ver(r and "Cometa" not in r[0]["elenco"] and "Cinema Onda" in r[0]["elenco"].split("(")[-1], "un film che domani non c'e' no; e del cinema senza orari si dice", r)
r = trova("che film danno domani sera a Lecce?")
ver(r and "| 21:30" in r[0]["elenco"] and "16:00" not in r[0]["elenco"], "domani sera: solo la sera", r)
P.DETTO.set("e domani sera?")
r = trova("che film danno 1 gennaio 2027 a Lecce")
P.DETTO.set("")
ver(r and "| 21:30" in r[0]["elenco"] and "16:00" not in r[0]["elenco"], "«e domani sera?», cercato senza «sera»: resta la sera", r)
r = trova("film al cinema a Lecce sabato")
ver(r and "| Salsedine | 15:00" in r[0]["elenco"], "sabato: gli orari di sabato", r)
for t in ("che film danno stasera a Lecce?", "che film danno domani?", "che film danno domani in tv a Lecce?", "film da vedere", "che film danno a Lecce il 20 marzo?", "concerti domani a Lecce", None):
    ver(trova(t) == [] and not CHIESTE, f"«{t}»: non e' questo", CHIESTE)
ver(trova("che film danno domenica a Lecce?") == [], "di quel giorno gli orari non ci sono: niente, resta la ricerca")
trova("che film danno domani a Lecce? ci porto Ines Verdolini")
ver(CHIESTE and not any(x in str(CHIESTE).lower() for x in ("ines", "verdolini")), "negli indirizzi niente di suo", CHIESTE)

# ---- 5. pagine enormi o rotte: niente cade, e non ci si ferma sopra
for nome, leggi in (("ristorante", D._scheda), ("elenco dei posti", lambda p: D._posti(p, "Lecce")), ("mostre", lambda p: D._elenco_mostre(p, "Milano")), ("scheda di una mostra", D._scheda_mostra), ("biglietti", lambda p: F._del_film(p, VENERDI)), ("film", F._i_biglietti)):
    peggio, quale = 0, ""
    for pezzo in ("<", "<title>", '<script type="application/ld+json">', '<a href="/calendario-arte/a" class="link_mostre_list">', '<span class="lato">Orari:</span>', 'class="data">', "/lecce/ristorante/1/", '<button', 'class="day"> 1 </span>', "Acquisto biglietti - ", 'href="/cinema/a/', " "):
        prima = time.process_time()
        leggi(pezzo * (1_500_000 // len(pezzo)))
        if (ci_mette := time.process_time() - prima) > peggio:
            peggio, quale = ci_mette, pezzo
    ver(peggio < 3, f"{nome}: un milione e mezzo di caratteri senza fermarsi", (round(peggio, 2), quale))

esci()
