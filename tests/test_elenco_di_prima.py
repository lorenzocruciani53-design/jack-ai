"""Le schede di un sito lette tutte dall'app, i numeri della pagina di prima e gli indirizzi inventati (app/elenco_di_prima.py, per_ognuno.py, al_posto_suo.py). Siti e dati inventati, AI finta.

    python tests/test_elenco_di_prima.py
"""
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, Sito, esci, jack, ver, visti  # noqa: E402
from app import elenco_di_prima as E, elenco_visto as V  # noqa: E402


class Furgoni(Sito):
    CASA, TIT = "https://trasloca-verdolini.test", "Trasloca con Verdolini - Noleggio furgoni"
    MENU = [("I furgoni", "/", ""), ("Condizioni", "/condizioni", ""), ("Dove siamo", "/dove", "")]
    F = {"Formica": (8, 39, 150, "0,20", 8), "Mulo": (13, 45, 50, "0,30", 10), "Elefantino": (12, 52, 100, "0,25", 9), "Bue": (15, 58, 200, "0,20", 8), "Balena": (20, 79, 200, "0,35", 12)}

    def pagine(self):
        p = {"/": (self.TIT, [*self.MENU, *((f"Vedi {k} (costa {v[1]} euro)", f"/furgoni/{k.lower()}", "") for k, v in self.F.items())],
                   ["Trasloca con Verdolini", "I nostri furgoni", *(x for k, v in self.F.items() for x in (k, f"{v[0]} metri cubi", f"{v[1]} euro al giorno"))]),
             "/condizioni": (self.TIT, self.MENU, ["I chilometri compresi di ogni giorno si sommano: conta il totale alla riconsegna."])}
        for k, v in self.F.items():
            p[f"/furgoni/{k.lower()}"] = (self.TIT, [*self.MENU, (f"Prenota {k}", "/prenota", ""), ("Tutti i furgoni", "/", "")],
                                          [k, f"Spazio per il carico | {v[0]} metri cubi", f"Noleggio | {v[1]} euro al giorno", f"Chilometri compresi | {v[2]} al giorno", f"Ogni chilometro in più | {v[3]} euro",
                                           f"Assicurazione | {v[4]} euro al giorno, obbligatoria"])
        return p


class Scuole(Sito):
    CASA, TIT = "https://dopolamedia-verdolini.test", "Dopo la media - Le scuole superiori della zona"
    MENU = [("Home", "/", ""), ("Le scuole", "/scuole", ""), ("Come ci si iscrive", "/iscriversi", ""), ("Chi siamo", "/chi", "")]
    S = [("Istituto tecnico Ponte Nuovo", "Pontelungo", 32, "sabato 9 gennaio 2027, ore 9:30"), ("Liceo scientifico del Colle", "Borgo Alto", 27, "sabato 16 gennaio 2027, ore 15:00"),
         ("Liceo classico Torre Vecchia", "Castel Fiorito", 28, "domenica 17 gennaio 2027, ore 10:00"), ("Istituto professionale Le Officine", "Pontelungo", 32, "venerdì 15 gennaio 2027, ore 17:00"),
         ("Liceo artistico La Fornace", "San Martino", 34, "sabato 23 gennaio 2027, ore 10:00"), ("Istituto agrario I Tigli", "San Martino", 32, "sabato 9 gennaio 2027, ore 15:00"),
         ("Liceo linguistico Porta Marina", "Borgo Alto", 27, "giovedì 14 gennaio 2027, ore 18:00"), ("Liceo musicale Il Pentagramma", "Pontelungo", 31, "sabato 16 gennaio 2027, ore 9:30")]

    def via(self, n):
        return "/scuole/" + re.sub(r"[^a-z]+", "-", n.lower())

    def pagine(self):
        def lista(ss, n, dopo):
            return (self.TIT, [*self.MENU, *(("Vai alla scheda", self.via(s[0]), f"{s[0]} {s[1]}") for s in ss), *dopo], ["Le scuole della zona", f"Pagina {n} di 2", *(x for s in ss for x in s[:2])])
        p = {"/": (self.TIT, [*self.MENU, ("Guarda l'elenco delle scuole", "/scuole", "")], ["Dopo la media, che scuola faccio?"]),
             "/scuole": lista(self.S[:5], 1, [("Pagina successiva", "/scuole-2", "")]), "/scuole-2": lista(self.S[5:], 2, [("Pagina precedente", "/scuole", "")])}
        for n, dove, ore, aperto in self.S:
            p[self.via(n)] = (self.TIT, [*self.MENU, ("Torna all'elenco", "/scuole", "")], [n, dove, "Le lezioni", f"In prima si fanno {ore} ore alla settimana.", "Open day", f"{aperto}. Non serve prenotare."])
        return p


# ------------------------------------------------------------------ dopo il primo passo le schede le apre l'app
TRASLOCO = ("Sabato e domenica facciamo il trasloco e mi serve un furgone da almeno 12 metri cubi. Faremo sui 300 chilometri in tutto. Guarda su trasloca-verdolini.test e dimmi quale ci viene a costare meno, contando proprio "
            "tutto, e quanto. Non prenotare ancora niente.")
r, v = jack(Furgoni(), TRASLOCO, [("pc_browser_apri", {"cosa": "trasloca-verdolini.test"})], "Ti conviene il Bue: 132,00 € in tutto.")
aperti = {d for _a, d in FATTI if d.startswith("/furgoni/")}
ver(len(aperti) == 5 and not any(d == "/prenota" for _a, d in FATTI), "aperta la prima pagina, i cinque furgoni li apre l'app: nessuno saltato, niente prenotato", (sorted(aperti), r["reply"]))
ver(any("IN TUTTO 132,00 €" in x and "DAL MENO CARO, contando tutto: Bue 132,00 €" in x for x in visti(v)), "e i conti di tutti sono gia' fatti, con chi costa meno", visti(v)[-1][-1500:])
ver(any("NON VA BENE (8 metri cubi, e l'utente ne vuole almeno 12)" in x for x in visti(v)), "quello troppo piccolo e' segnato")
ver("132" in r["reply"], "la risposta arriva", r["reply"])

LICEI = ("Mia figlia l'anno prossimo va alle superiori e vorremmo vedere tutti i licei della zona. Su dopolamedia-verdolini.test c'è una scheda per ogni scuola: dimmi di ogni liceo quante ore si fanno in prima e quando è l'open day.")
r, v = jack(Scuole(), LICEI, [("pc_browser_apri", {"cosa": "dopolamedia-verdolini.test"})], [("pc_browser_clicca", {"mano": 1, "numero": 5})], "Ecco i cinque licei.")
aperte = {d for _a, d in FATTI if d.startswith("/scuole/")}
tutto = "\n".join(visti(v))
ver(len(aperte) == 5 and all("liceo" in d for d in aperte), "«tutti i licei»: cinque su cinque, da due pagine di elenco, e gli istituti no", sorted(aperte))
ver(all(x in tutto for x in ("sabato 16 gennaio 2027, ore 15:00", "domenica 17 gennaio 2027, ore 10:00", "sabato 23 gennaio 2027, ore 10:00", "giovedì 14 gennaio 2027, ore 18:00", "sabato 16 gennaio 2027, ore 9:30")), "con le date di tutti", tutto[-1500:])
ver("NON APERTE perche' l'utente non le ha chieste" in tutto and "Istituto agrario I Tigli" in tutto and "=== Liceo classico Torre Vecchia" in tutto, "le altre scuole sono nominate, e ogni scheda ha il suo nome sopra", tutto[-1500:])
ver("ce ne sono tre" not in tutto and "quale" not in tutto.split("LETTE")[-1][:400], "e nessuno chiede «quale liceo?»")

# «Vai alla scheda (di: Liceo classico…)» dato a pc_browser_apri: finiva su un motore di ricerca, una scheda dopo l'altra, e le aveva gia' lette l'app (26/12/2026)
scheda = lambda n, dove: ("pc_browser_apri", {"cosa": f"Vai alla scheda (di: {n} {dove})"})  # noqa: E731
r, v = jack(Scuole(), LICEI, [("pc_browser_apri", {"cosa": "dopolamedia-verdolini.test"})], [("pc_browser_clicca", {"mano": 1, "numero": 5})], [scheda("Liceo classico Torre Vecchia", "Castel Fiorito")], [scheda("Istituto agrario I Tigli", "San Martino")],
            [scheda("Liceo classico Torre Vecchia", "Castel Fiorito")], "Ecco i cinque licei:\n- Liceo scientifico del Colle: sabato 16 gennaio, ore 15:00\n- Liceo classico Torre Vecchia: domenica 17 gennaio, ore 10:00\n- Liceo artistico La Fornace: sabato 23 gennaio, ore 10:00\n"
            "- Liceo linguistico Porta Marina: giovedì 14 gennaio, ore 18:00\n- Liceo musicale Il Pentagramma: sabato 16 gennaio, ore 9:30")
tutto, dove = "\n".join(visti(v)), [d for _a, d in FATTI]
ver("NON RIAPERTA: «Liceo classico Torre Vecchia" in tutto and "domenica 17 gennaio 2027, ore 10:00" in tutto.split("NON RIAPERTA")[1][:900], "la scheda che l'app ha gia' letto non si riapre: ecco che cosa c'e' scritto", tutto[-2500:])
ver("/scuole/istituto-agrario-i-tigli" in dove and "e' un link di «" in tutto, "quella non letta si apre dal suo link, tornando all'elenco", dove)
ver(dove[-1] == "/scuole/liceo-classico-torre-vecchia", "chiesta di nuovo, si apre davvero", dove)
ver(not any("duckduckgo" in str(d) or "google" in str(d) for d in dove), "e su un motore di ricerca non ci va", dove)

# ------------------------------------------------------------------ i numeri e gli indirizzi
DUE = "Su dopolamedia-verdolini.test, quando fanno l'open day all'istituto tecnico Ponte Nuovo e al liceo artistico La Fornace?"
r, v = jack(Scuole(), DUE, [("pc_browser_apri", {"cosa": "dopolamedia-verdolini.test/scuole"})], [("pc_browser_clicca", {"mano": 1, "numero": 5})], [("pc_browser_clicca", {"mano": 1, "numero": 9})], "Il 9 e il 23 gennaio.")
ver(FATTI[-1][1] == "/scuole/liceo-artistico-la-fornace" and "la pagina di prima: ci sono tornato" in visti(v)[-1], "il numero era della pagina di prima: ci torna e lo clicca", (FATTI, visti(v)[-1][:300]))
r, v = jack(Scuole(), DUE, [("pc_browser_apri", {"cosa": "dopolamedia-verdolini.test/scuole"})], [("pc_browser_clicca", {"mano": 1, "numero": 5})],
            [("pc_browser_apri", {"url": "https://dopolamedia-verdolini.test/scuole/liceo-artistico-la-fornace-san-martino"})], "Il 9 e il 23 gennaio.")
ver(FATTI[-1][1] == "/scuole/liceo-artistico-la-fornace" and "non l'ha dato nessuno" in visti(v)[-1] and "23 gennaio" in visti(v)[-1], "un indirizzo inventato diventa il link vero", (FATTI, visti(v)[-1][:300]))
r, v = jack(Furgoni(), "Che orari fa trasloca-verdolini.test?", [("pc_browser_apri", {"cosa": "trasloca-verdolini.test"})], [("pc_browser_apri", {"cosa": "https://trasloca-verdolini.test/orari-di-apertura"})], "Gli orari non ci sono.")
detto = next((t for t in reversed(visti(v)) if "Quell'indirizzo non esiste" in t), "")   # dopo «non ci sono» l'app li cerca anche sul web
ver("«Vedi Mulo»" in detto and '"fai": "leggi"' in detto, "se non somiglia a nessun link: dice che non esiste, e quali sono quelli veri", visti(v)[-1][-900:])
r, v = jack(Furgoni(), "Apri trasloca-verdolini.test/offerte e dimmi che cosa c'è", [("pc_browser_apri", {"cosa": "trasloca-verdolini.test/offerte"})], "Quella pagina non c'è.")
ver(FATTI[-1][1] == "/offerte", "un indirizzo detto dall'utente si apre com'e'", FATTI)


# ------------------------------------------------------------------ le regole, una per una
CASA = "https://negozio-verdolini.test"


def vista(*pagine, chiesto="Guarda i prezzi su negozio-verdolini.test", scritti=()):
    s = {"pc_id": "p", "letti_pc": [], "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}], "scritti_pc": list(scritti)}
    for via, voci in pagine:
        t = f"Browser di Jack, mano 1: «Negozio» ({CASA}{via}). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{n}. {x}" for n, x in voci.items())
        s["letti_pc"].append(t)
        V.segna(s, "p", "browser_apri", {"mano": 1}, {"ok": True, "testo": t})
    return s


LISTA = {1: "link: Home", 4: "link: Zappa piccola", 5: "link: Zappa grande", 6: "link: Rastrello", 7: "link: Vedi vanga"}
s = vista(("/attrezzi", LISTA), ("/zappa-piccola", {1: "link: Home", 2: "pulsante: Aggiungi al carrello"}))
c = E.dove(s, "pc_browser_clicca", {"mano": 1, "numero": 6})
ver(c and c[0] == CASA + "/attrezzi" and c[1]["numero"] == 6 and c[1]["nome"] == "Rastrello", "numero che qui non c'e', e nell'elenco di prima si'", c)
ver(E.dove(s, "pc_browser_clicca", {"mano": 1, "numero": 2}) is None and E.dove(s, "pc_browser_clicca", {"mano": 1, "numero": 1}) is None, "un numero di questa pagina resta di questa pagina")
ver(E.dove(s, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Rastrello"})[1]["numero"] == 6 and E.dove(s, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Zappa grande"})[1]["numero"] == 5, "se dice anche il nome, conta il nome")
ver(E.dove(s, "pc_browser_clicca", {"mano": 1, "numero": 44}) is None and E.dove(s, "pc_browser_clicca", {"mano": 2, "numero": 6}) is None, "un numero mai visto, o di un'altra mano: niente")
ver(E.dove(s, "pc_browser_scrivi", {"mano": 1, "numero": 6, "testo": "ciao"}) is None, "scrivere non fa tornare indietro")
for via, atteso in (("/vanga", "Vedi vanga"), ("/vedi-vanga", "Vedi vanga"), ("/prodotti/zappa-grande", "Zappa grande"), ("/zappa_grande.html", "Zappa grande"), ("/zappa", None), ("/carriola", None), ("/", None)):
    c = E.dove(s, "pc_browser_apri", {"mano": 1, "url": CASA + via})
    ver((c and c[1]["nome"]) == atteso, f"«{via}» -> {atteso or 'si apre com’e’'}", c)
ver(E.dove(s, "pc_browser_apri", {"mano": 1, "url": CASA + "/attrezzi"}) is None, "un indirizzo gia' visto si apre com'e'")
ver(E.dove(s, "pc_browser_apri", {"mano": 1, "url": "https://altro-negozio.test/zappa-grande"}) is None, "un altro sito non c'entra")
ver(E.dove(vista(("/attrezzi", LISTA), chiesto="Apri negozio-verdolini.test/zappa-grande"), "pc_browser_apri", {"mano": 1, "url": CASA + "/zappa-grande"}) is None, "se l'ha scritto l'utente, si apre com'e'")
ver(E.dove(s, "pc_browser_apri", {"mano": 1, "url": "negozio verdolini zappa"}) is None and E.dove(s, "pc_browser_apri", {}) is None and E.dove({}, "pc_browser_apri", {"url": CASA + "/vanga"}) is None, "una ricerca, niente, o nessuna pagina vista: niente")
m = vista(("/attrezzi", LISTA), ("/ordina", {1: "campo di testo: Nome (contiene «Rita Bassi»)", 2: "pulsante: Invia"}), scritti=["Rita Bassi"])
ver(E.dove(m, "pc_browser_clicca", {"mano": 1, "numero": 6}) is None and E.dove(m, "pc_browser_apri", {"mano": 1, "url": CASA + "/vanga"}) is None, "con un modulo a meta' davanti non si va via")
for frase, si in (("Pagina non trovata", True), ("Questa pagina non c'è. Torna all'inizio", True), ("404 - Page not found", True), ("Seite nicht gefunden", True), ("Page introuvable", True), ("Página no encontrada", True), ("Benvenuti nel negozio", False)):
    ver(bool(E.nota(s, "pc_browser_apri", {"mano": 1, "url": CASA + "/x-y"}, frase)) == si, f"«{frase}»: {'non esiste' if si else 'esiste'}")
ver("Zappa grande" in E.nota(s, "pc_browser_apri", {"mano": 1, "url": CASA + "/x-y"}, "Pagina non trovata"), "e dice i link veri", E.nota(s, "pc_browser_apri", {"mano": 1, "url": CASA + "/x-y"}, "Pagina non trovata"))
for strano in ({"numero": "sei"}, {"numero": -3}, {"numero": 6, "nome": None}, {"mano": "x", "numero": 6}, {"url": 7}, {"url": "https://[rotto/zappa"}, {"url": "https://negozio-verdolini.test/%E0%A4%A"}, {"url": None}):
    for che in ("pc_browser_clicca", "pc_browser_apri"):
        E.dove(s, che, strano)
        E.nota(s, che, strano, "Pagina non trovata")
ver(True, "dati strani: non cade")
molte = vista(*((f"/p{i}", {1: f"link: Cosa {i}"}) for i in range(40)))
ver(len(next(iter(molte["pagine_link"].values()))) == E.PAGINE, "si ricorda solo delle ultime pagine")
# ---- un campo che sta in una pagina gia' vista: ci torna l'app (AI vera, 27/12/2026)
QUOTE = {1: "link: I percorsi", 2: "link: Iscriviti"}
MODULO = {1: "link: I percorsi", 2: "link: Iscriviti", 6: "menu a tendina: In quanti siete? (contiene «1») (si sceglie tra: 2, 3, 4)", 7: "campo di testo: Cognome", 8: "casella: Novità per email", 9: "pulsante: Invia l'iscrizione"}
q = vista(("/iscriviti", MODULO), ("/quote", QUOTE))
c = E.dove(q, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "menu a tendina: In quanti siete? (contiene «1») (si sceglie tra: 2, 3, 4)", "voce": "3"})
ver(c and c[0] == CASA + "/iscriviti" and c[1] == {"mano": 1, "nome": "In quanti siete?", "voce": "3"}, "la tendina, con la voce da scegliere", c)
c = E.dove(q, "pc_browser_scrivi", {"mano": 1, "nome": "campo di testo: Cognome", "testo": "Bassi"})
ver(c and c[0] == CASA + "/iscriviti" and c[1]["testo"] == "Bassi" and "numero" not in c[1], "il campo, col testo da scrivere", c)
ver(E.dove(q, "pc_browser_clicca", {"mano": 1, "nome": "Novità per email"}) is None and E.dove(q, "pc_browser_clicca", {"mano": 1, "nome": "Invia l'iscrizione"}) is None, "una casella o l'invio da soli: no")
# detto a memoria, quasi giusto (AI vera, 27/12/2026)
c = E.dove(q, "pc_browser_clicca", {"mano": 1, "nome": "menu a tendina: In quanti sono? (contiene «1») (si sceglie tra: 2, 3, 4)", "voce": "3"})
ver(c and c[0] == CASA + "/iscriviti" and c[1]["nome"] == "In quanti siete?", "«In quanti sono?» e' «In quanti siete?»", c)
ver(E.dove(q, "pc_browser_clicca", {"mano": 1, "nome": "In quanti sono?"}) is None and E.dove(q, "pc_browser_clicca", {"mano": 1, "nome": "menu a tendina: In che giorno venite?"}) is None, "senza dire che campo e', o se non gli somiglia: no")
# «Avanti» del modulo lasciato per guardare le quote: ci torna il server, cosi' «In quanti siete?» viene controllato prima (AI vera, 27/12/2026)
AVANTI = {**{k: v for k, v in MODULO.items() if k < 8}, 7: "pulsante: Avanti"}
w = vista(("/iscriviti", AVANTI), ("/quote", QUOTE))
c = E.dove(w, "pc_browser_clicca", {"mano": 1, "nome": "Avanti"})
ver(c and c[0] == CASA + "/iscriviti" and c[1]["nome"] == "Avanti", "«Avanti» torna al suo modulo", c)
w["premuti"] = {E.pc_pagina.corto("Avanti")}
ver(E.dove(w, "pc_browser_clicca", {"mano": 1, "nome": "Avanti"}) is None, "gia' premuto: non si ricomincia")
ver(E.dove(vista(("/risultati", {1: "link: Cosa", 2: "pulsante: Avanti"}), ("/quote", QUOTE)), "pc_browser_clicca", {"mano": 1, "nome": "Avanti"}) is None, "«Avanti» di un elenco, senza campi: no")
ver(E.torna(q, None, {"fai": "scrivi", "nome": "Cognome", "testo": "Bassi"})[0] == CASA + "/iscriviti" and E.torna(q, 1, {"nome": "Iscriviti"}) is None and E.torna(q, 1, {"nome": "Boh"}) is None, "una fila torna alla pagina del suo primo gesto")
pieno = vista(("/iscriviti", MODULO), ("/ordina", {1: "campo di testo: Nome (contiene «Rita Bassi»)", 2: "pulsante: Invia"}), scritti=["Rita Bassi"])
ver(E.torna(pieno, 1, {"nome": "Cognome"}) is None and E.dove(pieno, "pc_browser_scrivi", {"mano": 1, "nome": "Cognome", "testo": "x"}) is None, "con un modulo a meta' davanti no")
for strano in (None, 7, "", [], {}):
    E.torna(q, strano, {"nome": strano})
import asyncio  # noqa: E402

from app import passi_pc as PP  # noqa: E402
gesti = []


async def uno(stato, nome, a):
    gesti.append((nome, a.get("url") or a.get("nome")))
    return "Browser di Jack, mano 1: «Negozio» (" + CASA + "/iscriviti). Scritto."
esito = asyncio.run(PP.esegui(q, {"dove": "browser", "mano": 1, "passi": [{"fai": "scrivi", "nome": "Cognome", "testo": "Bassi"}]}, uno))
ver([g[0] for g in gesti] == ["pc_browser_apri", "pc_browser_scrivi"] and gesti[0][1] == CASA + "/iscriviti" and "ci sono tornato io" in esito, "la fila: prima la pagina, poi il gesto", (gesti, esito[:300]))
# ---- il link che ha portato qui, cliccato ancora: ci siamo gia' (AI vera, 27/12/2026)
o = vista(("/ordine/1", {1: "link: Home", 2: "link: Cambia l'ordine"}), ("/ordine/1/modifica", {1: "link: Home", 3: "campo di testo: Cemento grigio", 4: "pulsante: Salva"}))
E.nota(o, "pc_browser_clicca", {"mano": 1, "nome": "link: Cambia l'ordine"}, "adesso sei su")
CAMBIA = {"fai": "clicca", "nome": "link: Cambia l'ordine"}
ver(E.gia_dentro(o, 1, CAMBIA) == "Cambia l'ordine" and not E.gia_dentro(o, 1, {"fai": "clicca", "nome": "Home"}) and not E.gia_dentro(o, 1, {**CAMBIA, "fai": "scrivi"}), "il link che ha portato qui e' gia' aperto")
gesti.clear()
esito = asyncio.run(PP.esegui(o, {"dove": "browser", "mano": 1, "passi": [CAMBIA, {"fai": "scrivi", "nome": "Cemento grigio", "testo": "12"}]}, uno))
ver([g[0] for g in gesti] == ["pc_browser_scrivi"] and "l'avevi gia' aperto" in esito, "la fila va avanti col resto", (gesti, esito[:300]))
# ---- cercato e non trovato: l'elenco intero, una volta per pagina (27/12/2026)
def cerca(s, esito, elenco, a=None):
    chiamate = []

    async def gesto(n, aa):
        chiamate.append(aa)
        return elenco
    return asyncio.run(E.tutto_l_elenco(s, "pc_browser_elementi", a or {"mano": 1, "cerca": "data"}, esito, gesto)), chiamate
VUOTA, ELENCO = "Browser di Jack\nNon c'è niente con «data» in tutta la pagina", "Usa questi numeri:\n1. link: Home\n2. menu a tendina: Giorno"
detto, chiamate = cerca(o, VUOTA, ELENCO)
ver("2. menu a tendina: Giorno" in detto and chiamate == [{"mano": 1, "tutta": True}], "l'elenco intero arriva da solo", (detto, chiamate))
ver(cerca(o, VUOTA, ELENCO) == ("", []), "una volta sola per pagina")
ver(cerca(vista(("/a", QUOTE)), "3. link: Data", ELENCO) == ("", []) and cerca(vista(("/a", QUOTE)), VUOTA, "\n".join(f"{n}. link: x" for n in range(1, 90)))[0] == "", "trovato, o troppo lungo: niente")
# ---- cerca parole sempre nella stessa pagina: alla terza che non c'e' la legge l'app, e dalla quinta non si cerca piu' (cinelandia.it con un'AI piccola: sedici di fila, cinque minuti, 30/12/2026)
def a_vuoto(testo, quante, *pagine):
    s, chiamate, uscite = vista(*(pagine or (("/a", QUOTE),))), [], []

    async def gesto(n, aa):
        chiamate.append(n)
        return testo if n == "pc_browser_leggi" else ELENCO
    for i in range(quante):
        a = {"mano": 1, "cerca": f"parola {i}"}
        uscite.append(E.non_piu(s, "pc_browser_elementi", a) or asyncio.run(E.tutto_l_elenco(s, "pc_browser_elementi", a, VUOTA, gesto)))
    return uscite, chiamate
LETTA = f"Mano 1: «Negozio» ({CASA}/a)\nSiamo aperti dal 1954"
uscite, chiamate = a_vuoto(LETTA, 6)
ver("Siamo aperti dal 1954" in uscite[2] and "rispondi adesso" in uscite[2] and chiamate.count("pc_browser_leggi") == 1, "alla terza parola che non c'e' la pagina la legge l'app, una volta", (uscite[2], chiamate))
ver(not uscite[3] and uscite[4].startswith("NON CERCATO") and uscite[5].startswith("NON CERCATO"), "la quarta si cerca, dalla quinta basta", uscite[3:])
uscite, chiamate = a_vuoto(f"{LETTA}\n… (parte 1 di 4: con parte=2 il resto)", 7)
ver(not any(u.startswith("NON CERCATO") for u in uscite), "una pagina lunga, letta solo in parte: si puo' cercare ancora", uscite)
uscite, chiamate = a_vuoto("Errore: la pagina non risponde", 7)
ver(not any(u.startswith("NON CERCATO") or "Errore" in u for u in uscite), "se non si legge, resta tutto com'era", uscite)
s = vista(("/a", QUOTE))
s["a_vuoto_qui"] = {CASA + "/a": (9, True)}
ver(E.non_piu(s, "pc_browser_elementi", {"mano": 1, "cerca": "x"}) and not E.non_piu(s, "pc_browser_elementi", {"mano": 1}) and not E.non_piu(s, "pc_browser_clicca", {"mano": 1, "nome": "x"}) and not E.non_piu(s, "pc_browser_leggi", {"mano": 1, "cerca": "x"}),
    "vale solo per le parole cercate: l'elenco, i clic e la lettura restano")
s["dove_pc"] = {k: CASA + "/b" for k in s["dove_pc"]}
ver(not E.non_piu(s, "pc_browser_elementi", {"mano": 1, "cerca": "x"}), "in un'altra pagina si ricomincia da capo")


class Vivai(Sito):
    CASA, TIT, RIGHE = "https://vivai-verdolini.test", "Vivai Verdolini", ["Vivai Verdolini", "Le nostre rose fioriscono a maggio", "ROSE", "TULIPANI"]

    def pagine(self):
        return {"/": (self.TIT, [("Home", "/", ""), ("Le piante", "/piante", "")], self.RIGHE)}

    def fai(self, azione, a):
        if azione == "browser_leggi":
            FATTI.append((azione, self.dove))
            return f"Mano 1: «{self.TIT}» ({self.CASA}/)\n" + "\n".join(self.RIGHE)
        if azione == "browser_elementi" and a.get("cerca"):
            FATTI.append(("cerca", a["cerca"]))
            return f"Browser di Jack, mano 1: «{self.TIT}» ({self.CASA}/)\nNon c'è niente con «{a['cerca']}» in tutta la pagina, né fra i pulsanti né nel testo (i numeri dell'ultimo elenco valgono ancora): prova un'altra parola."
        return super().fai(azione, a)


FATTI.clear()
r, v = jack(Vivai(), "vai su vivai-verdolini.test e dimmi quando fioriscono le rose", [("pc_browser_apri", {"cosa": "vivai-verdolini.test"})], *([("pc_browser_elementi", {"mano": 1, "cerca": f"fioritura {i}"})] for i in range(8)), "Le rose fioriscono a maggio.")
ver(sum(che == "cerca" for che, _d in FATTI) <= 4 and any("Le nostre rose fioriscono a maggio" in x and "rispondi adesso" in x for x in visti(v)) and any(x.startswith("NON CERCATO") for x in visti(v)), "la richiesta intera: quattro ricerche e non otto, e la pagina ce l'ha davanti", (FATTI, [x[:90] for x in visti(v)]))
ver("maggio" in r["reply"], "e la risposta arriva", r["reply"])
# ---- il numero dell'ordine l'ha gia' scritto e mandato: non si torna indietro; e della pagina nuova si vede l'elenco (27/12/2026)
f = vista(("/ordine", {1: "link: Home", 5: "campo di testo: Numero dell'ordine", 7: "pulsante: Mostra l'ordine"}), ("/ordine/4417", {1: "link: Home", 6: "link: Cambia l'ordine"}), scritti=["4417"])
NUM = {"mano": 1, "nome": "Numero dell'ordine", "testo": "4417"}
ver(E.dove(f, "pc_browser_scrivi", NUM) is None and E.torna(f, 1, {"fai": "scrivi", **NUM}) is None, "gia' scritto: non si torna indietro")
ver("sei gia' oltre" in E.dov_e(f, "pc_browser_scrivi", NUM, "Errore: Nella pagina non c'è"), "e si dice", E.dov_e(f, "pc_browser_scrivi", NUM, "Errore: Nella pagina non c'è"))
ver(E.torna(f, 1, {"fai": "scrivi", **NUM, "testo": "5520"})[0] == CASA + "/ordine", "un altro ordine si': si torna")


async def apre(stato, nome, a):
    if nome == "pc_browser_clicca":
        return f"Browser di Jack, mano 1: «Negozio» ({CASA}/x) (CONTROLLO: adesso sei su «Negozio» ({CASA}/x).)\n1. link: Home\n5. campo di testo: Cemento grigio"
    return "Errore: Nella pagina non c'è «Boh»"
esito = asyncio.run(PP.esegui(f, {"dove": "browser", "mano": 1, "passi": [{"fai": "clicca", "nome": "Cambia l'ordine"}, {"fai": "scrivi", "nome": "Boh", "testo": "x"}]}, apre))
ver(esito.startswith("FERMO AL GESTO 2") and "5. campo di testo: Cemento grigio" in esito, "la fila si ferma sulla pagina nuova: l'elenco c'e'", esito[:600])
# in una fila e' passato da «Cambia l'ordine» senza vederla, e poi cerca i suoi campi nella pagina delle consegne (AI vera, 27/12/2026)
CAMBIA = CASA + "/ordine/4417/modifica"
def passata(**k):
    s = vista(("/ordine/4417", {1: "link: Consegne", 6: "link: Cambia l'ordine"}), ("/consegne", {1: "link: Home", 3: "link: Consegne"}))
    E.di_passaggio(s, 1, "pc_browser_clicca", {"nome": "link: Cambia l'ordine"}, f"Cliccato. (CONTROLLO: adesso sei su «Negozio» ({CAMBIA}).)")
    return s
aperte = []
async def riapre(stato, nome, a):
    aperte.append((nome, a.get("url")))
    return "Browser di Jack, mano 1: «Negozio»\n5. campo di testo: Cemento grigio"
s_ = passata()
esito = asyncio.run(PP.esegui(s_, {"dove": "browser", "mano": 1, "passi": [{"fai": "scrivi", "nome": "campo di testo: Nuova quantità (cemento grigio)", "testo": "12"}]}, riapre))
ver(aperte == [("pc_browser_apri", CAMBIA)] and "«Cambia l'ordine»" in esito and "Cemento grigio" in esito, "ci torna l'app, e mostra i campi veri", (aperte, esito))
ver(E.mai_guardata(s_, 1, {"fai": "scrivi", "nome": "Boh"}) is None, "una volta sola")
ver(E.mai_guardata(passata(), 1, {"fai": "clicca", "nome": "Home"}) is None, "un clic su un link non c'entra")
s_ = passata()
esito = asyncio.run(E.tutto_l_elenco(s_, "pc_browser_elementi", {"mano": 1, "cerca": "cemento"}, "Non c'è niente con «cemento»", lambda n, a: riapre(s_, n, a)))
ver("Cemento grigio" in esito and aperte[-1] == ("pc_browser_apri", CAMBIA), "anche quando lo cerca", esito)
t0 = time.process_time()
grande = vista(("/tutto", {n: f"link: Attrezzo da giardino numero {n}" for n in range(1, 1500)}), ("/altra", {1: "link: Home"}))
for _ in range(5):
    E.dove(grande, "pc_browser_clicca", {"mano": 1, "numero": 1400})
    E.dove(grande, "pc_browser_apri", {"mano": 1, "url": CASA + "/" + "attrezzo-da-" * 200})
    E.nota(grande, "pc_browser_apri", {"mano": 1, "url": CASA + "/boh-boh"}, "Pagina non trovata " * 2000)
ver(time.process_time() - t0 < 3, "un elenco enorme: resta veloce", time.process_time() - t0)

esci()
