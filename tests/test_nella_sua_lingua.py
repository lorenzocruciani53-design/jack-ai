"""«Hoteles baratos en Roma», e la risposta esce in italiano: la traduce un'AI svelta, e vale solo se dentro c'e' tutto quello che c'era (app/nella_sua_lingua.py, 31/12/2026).

Con un'AI vera, dopo una pagina di risultati in italiano, succedeva una volta su quattro. Una traduzione che perde un prezzo o un link, pero', e' peggio di una risposta in italiano. Alberghi, treni e indirizzi inventati.
Senza AI, senza rete."""
from richiesta_intera import esci, in_chat, ver  # noqa: I001 - per primo: svuota le chiavi

import time

from app import ai_router as R, nella_sua_lingua as L

HOTEL = ("Ecco gli hotel più economici che ho trovato a Roma per questi giorni:\n\n- **Hotel Verdolini** – voto 8,1, da 48 € a notte, in Via del Molo 7\n- **Pensione Onda** – voto 7,4, da 52 € a notte\n\n"
         "I prezzi possono cambiare con le date: [guarda le camere libere](https://verdolini.test/roma?da=2027-01-02).\n\n```suggerimenti\n- Solo in centro\n- Con la colazione\n```")
IN_SPAGNOLO = ("Estos son los hoteles más baratos que he encontrado en Roma para estos días:\n\n- **Hotel Verdolini** – nota 8,1, desde 48 € por noche, en Via del Molo 7\n- **Pensione Onda** – nota 7,4, desde 52 € por noche\n\n"
               "Los precios pueden cambiar según las fechas: [mira las habitaciones libres](https://verdolini.test/roma?da=2027-01-02).\n\n```suggerimenti\n- Solo en el centro\n- Con desayuno\n```")
st = lambda chiesto, **k: {"chiesto": chiesto, "user_message": chiesto, "prefs": {}, "normale": True, "detti_prima": [], "messages": [], **k}  # noqa: E731

# ---- 1. quando va tradotta, e in che lingua
for chiesto, lingua in (("hoteles baratos en Roma", "es"), ("busco un hotel barato en Roma para mañana", "es"), ("hôtel pas cher à Rome demain", "fr"), ("ich suche ein günstiges Hotel in Rom", "de"), ("cheap hotels in Rome", "en"), ("hotéis baratos em Roma", "pt"),
                        ("scary movies tonight in Rome", "en"), ("films d'horreur ce soir à Rome", "fr"), ("Kinderfilme heute in Rom", "de"), ("filmes de terror hoje em Roma", "pt"), ("cines en Roma hoy", "es")):
    ver(L.quale(st(chiesto), HOTEL) == lingua, f"«{chiesto}», e la risposta e' in italiano: va in {lingua}", L.quale(st(chiesto), HOTEL))
ver(L.quale(st("and in Milan?", detti_prima=[("user", "cheap hotels in Rome"), ("assistant", "Here are the cheapest hotels in Rome for tomorrow night.")]), HOTEL) == "en", "la lingua la dice la chat di prima")
for chiesto in ("hotel economici a Roma", "alberghi a Roma per domani", "un hotel a Londra", "ristorante sushi a Bari", "Bohemian Rhapsody di chi è?", "e domani?", "Rimini", ""):
    ver(L.quale(st(chiesto), HOTEL) == "", f"«{chiesto}»: ha scritto in italiano, o non si sa", L.quale(st(chiesto), HOTEL))
ver(L.quale(st("cheap hotels in Rome", prefs={"lingua": "it"}), HOTEL) == "", "nelle impostazioni ha scelto l'italiano: vale quello")
for chiesto in ("how do you say good night in Italian?", "translate this message for my landlord", "write me an email in Italian to a hotel in Rome", "cómo se dice buenas noches en italiano"):
    ver(L.quale(st(chiesto), HOTEL) == "", f"«{chiesto}»: quell'italiano l'ha chiesto")
ver(L.quale(st("hoteles baratos en Roma", vocale=True), HOTEL) == "", "a voce no: si sta gia' leggendo")
ver(L.quale(st("hoteles baratos en Roma"), IN_SPAGNOLO) == "", "se e' gia' nella sua lingua non si tocca")
ver(L.quale(st("cheap hotels in Rome"), "Ecco: Hotel Verdolini, 48 €.") == "", "due parole: si capiscono lo stesso")
ver(L.quale(st("how do I print the hotels in Python?"), HOTEL.replace("```suggerimenti", "```python")) == "", "un riquadro di codice non si riscrive")
FILM = "In Rome tonight there are 3 horror films:\n\n- **Il ritorno della casa nella notte**: Cinema della Luna 21:00\n- **La bambola che non dorme mai**: Sala del Molo 22:10\n- **Non è ancora l'ora di dormire**: Sala del Molo 20:30\n\nAll of these are in the original version with subtitles."
ver(L.quale(st("horror films in Rome tonight"), FILM) == "", "una risposta in inglese coi titoli in italiano resta com'e'", L.quale(st("horror films in Rome tonight"), FILM))

# ---- 2. quando la traduzione vale
ver(L.va_bene(HOTEL, IN_SPAGNOLO), "c'e' tutto: vale")
for che, dopo in {"niente": "", "nessuna risposta": None, "un numero cambiato e uno perso": IN_SPAGNOLO.replace("48 €", "45 €").replace("52 €", "un precio"), "un link in meno": IN_SPAGNOLO.replace("https://verdolini.test/roma?da=2027-01-02", "#"), "un link cambiato": IN_SPAGNOLO.replace("roma?", "rome?"),
                  "i pulsanti tradotti anche nel nome": IN_SPAGNOLO.replace("```suggerimenti", "```sugerencias"), "i pulsanti persi": IN_SPAGNOLO.partition("```")[0], "ancora in italiano": HOTEL, "mezza": IN_SPAGNOLO[:200], "con un discorso intorno": IN_SPAGNOLO + "\n\nEsta es la traducción que me has pedido. " * 20}.items():
    ver(not L.va_bene(HOTEL, dopo), f"{che}: resta quella di prima")
# venti ristoranti: le vie restano in italiano in ogni lingua, e facevano sembrare italiano anche il francese (AI vera, 31/12/2026)
VIE = ("Via della Riva 21", "Vicolo del Molo 6/7", "Piazza della Lanterna 80", "Via dei Pescatori di Verdolia 12", "Salita della Torre 31", "Via delle Reti 5", "Largo dei Marinai 3", "Via del Faro della Punta 14", "Corso della Vittoria 9", "Via di Porta al Mare 43")
TAVOLE = "Ecco una selezione di ristoranti a Verdolia, divisi per tipo, basata sulle guide più recenti:\n\n## Trattorie della tradizione\n" + "\n".join(f"- **Trattoria {n}** – {v} – €€" for n, v in enumerate(VIE, 1)) + "\n\nHai qualche preferenza sulla zona o sul prezzo?"
IN_FRANCESE = "Voici une sélection de restaurants à Verdolia, classés par type, basée sur les guides les plus récents :\n\n## Trattorias traditionnelles\n" + "\n".join(f"- **Trattoria {n}** – {v} – €€" for n, v in enumerate(VIE, 1)) + "\n\nAvez-vous une préférence pour le quartier ou pour le prix ?"
ver(L.quale(st("restaurants à Rome"), TAVOLE) == "fr" and L.va_bene(TAVOLE, IN_FRANCESE), "con dieci vie italiane il francese si riconosce lo stesso", L.va_bene(TAVOLE, IN_FRANCESE))
ver(not L.va_bene(TAVOLE, TAVOLE) and not L.va_bene(TAVOLE, IN_FRANCESE.partition("\n\n")[0] + "\n\n" + TAVOLE.partition("\n\n")[2]), "tradotta solo la prima riga: no")
ver(L.quale(st("restaurants à Rome"), IN_FRANCESE) == "", "gia' in francese: non si traduce di nuovo", L.quale(st("restaurants à Rome"), IN_FRANCESE))
chiesta = L.richiesta(HOTEL, "es")
ver(len(chiesta) == 2 and "spagnolo" in chiesta[0]["content"] and chiesta[1]["content"] == HOTEL, "all'AI va la risposta com'e', e in che lingua", chiesta[0])

# ---- 3. dentro alla chat
DETTE = []


def traduttore(*risposte):
    """L'AI svelta: ogni volta la prossima. Tiene quello che le si chiede."""
    coda = list(risposte)
    DETTE.clear()

    async def una_riga(messaggi, *_a, **_k):   # le chiedono anche altro (il titolo della chat): risponde solo a chi vuole una traduzione
        if "Traduci in" not in str(messaggi):
            return ""
        DETTE.append(messaggi)
        return coda.pop(0) if coda else ""
    R._una_riga = una_riga


prima = R._una_riga
TROVATO = "- Hotel a Roma: Hotel Verdolini, voto 8,1, da 48 €, Via del Molo 7; Pensione Onda, voto 7,4, da 52 € (https://verdolini.test/roma?da=2027-01-02)"
CERCA = [("ricerca_web", {"query": "hoteles baratos Roma"})]
traduttore(IN_SPAGNOLO)
r, volte = in_chat([], "hoteles baratos en Roma", CERCA, HOTEL, trovato=TROVATO)
ver("nota 8,1, desde 48 €" in r["reply"] and "voto 8,1" not in r["reply"] and len(DETTE) == 1 and "```suggerimenti" in r["reply"], "la risposta arriva in spagnolo, coi prezzi e i pulsanti", (r["reply"], len(DETTE)))
traduttore(IN_SPAGNOLO.replace("48 €", "").replace("52 €", ""))
r, volte = in_chat([], "hoteles baratos en Roma", CERCA, HOTEL, trovato=TROVATO)
ver("voto 8,1, da 48 €" in r["reply"] and len(DETTE) == 1, "se la traduzione perde i prezzi resta quella di prima", r["reply"])
traduttore()
inizio = time.monotonic()
r, volte = in_chat([], "hoteles baratos en Roma", CERCA, HOTEL, trovato=TROVATO)
ver("voto 8,1, da 48 €" in r["reply"] and len(DETTE) == 1 and time.monotonic() - inizio < 20, "se non risponde nessuno arriva lo stesso, in italiano", r["reply"])
traduttore(IN_SPAGNOLO)
r, volte = in_chat([], "trovami un hotel economico a Roma", HOTEL, trovato=TROVATO)
ver(not DETTE and "voto 8,1, da 48 €" in r["reply"], "in italiano nessuno traduce niente", (DETTE, r["reply"][:200]))
R._una_riga = prima

# ---- 4. testi enormi
for che, testo in {"spazi": " " * 60_000, "virgolette": "```" * 20_000, "cifre": "1" * 60_000, "link": "https://a.test/" * 4_000, "righe": "\n" * 60_000}.items():
    inizio = time.process_time()
    L.quale(st("cheap hotels in Rome"), testo[:9_000]), L.quale(st(testo), HOTEL), L.va_bene(testo, testo)
    ver(time.process_time() - inizio < 1, f"sessantamila {che}: subito", time.process_time() - inizio)
for storto in (None, 3, [], {}):
    ver(L.quale(st(storto), HOTEL) == "" and L.quale(st("cheap hotels in Rome"), storto) == "", f"{storto!r} al posto di un testo: niente")

esci()
