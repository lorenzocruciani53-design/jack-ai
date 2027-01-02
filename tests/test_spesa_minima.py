"""«Da chi compro che cosa per spendere il meno possibile in tutto, spedizioni comprese?» (app/spesa_minima.py), 2/1/2027. Negozi, persone e prezzi inventati.
Il conto si controlla con una forza bruta scritta qui, che non usa niente del modulo."""
import itertools
import random
import time
from decimal import ROUND_HALF_UP, Decimal

from casa_finta import fine, ver

from app import spesa_minima as S

D = Decimal


def bruta(pezzi, negozi, massimo=None):
    """pezzi: [quanti]; negozi: [{"prezzi": {pezzo: Decimal}, "iva", "sped", "gratis"}]. → [(totale, a chi ogni pezzo)] in ordine, tutte le combinazioni."""
    tutte = []
    for a in itertools.product(*[[n for n, x in enumerate(negozi) if i in x["prezzi"]] for i in range(len(pezzi))]):
        if massimo and len(set(a)) > massimo:
            continue
        totale = D(0)
        for n in set(a):
            x = negozi[n]
            merce = sum(((x["prezzi"][i] * (1 + D(x["iva"]) / 100)).quantize(D("0.01"), ROUND_HALF_UP) * pezzi[i] for i in range(len(pezzi)) if a[i] == n), D(0))
            totale += merce + (D(0) if x["gratis"] is not None and merce >= x["gratis"] else x["sped"])
        tutte.append((totale, a))
    return sorted(tutte)


LISTA = """[Foglio: Pezzi]
Vespa 125 del 1966 - pezzi da comprare (uno per tipo)

Pezzo | Nota | Da chi | Prezzo con l'IVA
Guarnizioni del motore | la serie completa | (vuota) | (vuota)
Cavo della frizione | (vuota) | (vuota) | (vuota)
Sella | nera, a due posti | (vuota) | (vuota)
Faro davanti | (vuota) | (vuota) | (vuota)
Marmitta | quella della 125, la 50 ha l'attacco diverso e non monta | (vuota) | (vuota)
Cavalletto | (vuota) | (vuota) | (vuota)

Spedizioni | (vuota) | (vuota) | (vuota)
Totale | (vuota) | (vuota) | (vuota)"""
FONTI = """RICAMBI FONTI
ricambi per moto d'epoca, via Emilia 200, Montalto

Offerta n. 1184 del 29 dicembre 2026

Serie guarnizioni motore 125           euro 23,00
Cavo frizione                          euro  9,00
Sella nera due posti                   euro 78,00
Faro anteriore                         euro 42,00
Marmitta 125                           euro 64,00
Cavalletto centrale                    euro 28,00

I prezzi sono con l'IVA compresa.
Spedizione euro 9,90. Da 150 euro di merce in su la spedizione è gratis."""
SERRA = """[Foglio: Listino]
GARAGE SERRA - listino 2027 per Vespa 125

Codice | Articolo | Prezzo
GS014 | Cavalletto | 20
GS021 | Cavo del freno | 6.8
GS022 | Cavo della frizione | 7.5
GS035 | Faro davanti completo | 30
GS036 | Faro dietro | 18
GS040 | Guarnizioni motore, serie completa | 15
GS051 | Marmitta | 54
GS077 | Sella due posti nera | 66
GS078 | Sella un posto | 49

I prezzi sono senza IVA: va aggiunto il 22%.
Spedizione 7,50 euro in tutta Italia, qui l'IVA è già compresa."""
MORO = """Da: Officina Moro <officina@moro.example>
A: Marta Verdolini <marta@posta.example>
Oggetto: Re: pezzi per la Vespa
Data: 30 dicembre 2026

Buonasera,

ecco i prezzi, tutti finiti, IVA compresa:

- serie di guarnizioni 22 euro
- cavo della frizione 7 euro
- sella nera a due posti 71 euro
- faro davanti 37 euro
- marmitta 48 euro, però ho solo quella della 50
- cavalletto 24 euro

La spedizione è di 12 euro, qualunque cosa prenda.

Saluti,
Ivo Moro"""
TESTI = {"Documenti/pezzi vespa.xlsx": LISTA, "Download/prezzi vespa/offerta 1184.pdf": FONTI, "Download/prezzi vespa/listino_2027.xlsx": SERRA, "Download/prezzi vespa/Re pezzi per la Vespa.eml": MORO}
CHIEDE = ("Mi dici da chi compro che cosa per spendere il meno possibile in tutto, spedizioni comprese? Non mi importa se devo ordinare da più di uno. Scrivimelo nel foglio, pezzo per pezzo, "
          "col prezzo già con l'IVA, e sotto le spedizioni e il totale")
# ---- l'esempio vero
li = S.lista(TESTI)
ver(li and li["dove"] == "Documenti/pezzi vespa.xlsx" and li["foglio"] == "Pezzi" and [c["nome"] for c in li["cose"]] == ["Guarnizioni del motore", "Cavo della frizione", "Sella", "Faro davanti", "Marmitta", "Cavalletto"]
    and li["cose"][2] == {"nome": "Sella", "nota": "nera, a due posti", "quanti": 1} and li["colonne"][0] == "Pezzo", "la lista: sei pezzi, senza «Spedizioni» e «Totale»", li)
fo, se, mo = (S.offerta(d, t) for d, t in list(TESTI.items())[1:])
ver((fo["negozio"], fo["iva"], fo["spedizione"], fo["gratis_da"], len(fo["voci"])) == ("Ricambi Fonti", 0, D("9.90"), 150, 6) and fo["voci"][0] == {"nome": "Serie guarnizioni motore 125", "prezzo": D("23.00"), "avviso": ""}, "il PDF: «125» non è il prezzo", fo)
ver((se["negozio"], se["iva"], se["spedizione"], se["gratis_da"], len(se["voci"])) == ("Garage Serra", 22, D("7.50"), None, 9), "l'Excel senza IVA, con la spedizione che ce l'ha già", se)
ver((mo["negozio"], mo["iva"], mo["spedizione"], mo["gratis_da"], len(mo["voci"])) == ("Officina Moro", 0, 12, None, 6) and mo["voci"][4]["avviso"] == "però ho solo quella della 50", "la mail, con l'avviso sulla marmitta", mo)
VERI = [{"prezzi": dict(enumerate(map(D, (23, 9, 78, 42, 64, 28)))), "iva": 0, "sped": D("9.90"), "gratis": D(150)}, {"prezzi": dict(enumerate(map(D, ("15", "7.5", "66", "30", "54", "20")))), "iva": 22, "sped": D("7.50"), "gratis": None},
        {"prezzi": {0: D(22), 1: D(7), 2: D(71), 3: D(37), 5: D(24)}, "iva": 0, "sped": D(12), "gratis": None}]   # la marmitta di Moro e' quella della 50: non c'e'
CHI = ["Ricambi Fonti", "Garage Serra", "Officina Moro"]
b = bruta([1] * 6, VERI)
m = S.migliore(li, [fo, se, mo])
ver(m["totale"] == b[0][0] == D("237.80") and [x[0] for x in m["scelta"].values()] == [CHI[n] for n in b[0][1]] and m["seconda"] == b[1][0] and m["certo"], "la stessa della forza bruta: 237,80", (b[:2], m))
ver(m["scelta"]["Guarnizioni del motore"] == ("Garage Serra", D("18.30"), 1) and m["scelta"]["Cavo della frizione"] == ("Ricambi Fonti", D("9.00"), 1) and m["spedizioni"] == {"Ricambi Fonti": 0, "Garage Serra": D("7.50")} and m["merce"] == D("230.30"),
    "il cavo da Fonti costa 2 euro in più, e fa arrivare a 150", m)
ver(m["tutto_da_uno"] == {"Ricambi Fonti": D("244.00"), "Garage Serra": D("242.35"), "Officina Moro": None}, "tutto da uno solo", m["tutto_da_uno"])
ver([x[:2] for x in m["esclusi"]] == [("Officina Moro", "Marmitta")] and "solo quella della 50" in m["esclusi"][0][2] and not m["dubbi"] and not m["mancano"], "la marmitta della 50 resta fuori, e si dice perché", (m["esclusi"], m["dubbi"]))
for quanti in (1, 2, 3):
    ver(S.migliore(li, [fo, se, mo], quanti)["totale"] == bruta([1] * 6, VERI, quanti)[0][0], f"al massimo da {quanti}", S.migliore(li, [fo, se, mo], quanti))
n = S.nota(TESTI, CHIEDE)
ver(n.startswith("\n\nDA CHI CONVIENE COMPRARE, gia' contato da un programma provando tutte le combinazioni (IVA e spedizioni comprese): usa questi, non rifare il conto.\n") and "- Guarnizioni del motore: Garage Serra, 18,30 euro (15,00 + IVA 22%)" in n
    and "TOTALE 237,80 euro" in n and "Garage Serra 7,50 euro" in n and "Garage Serra 242,35" in n and "solo quella della 50" in n and "Dubbi" not in n, "la nota", n)
n1 = S.nota(TESTI, "da un fornitore solo, quale costa meno?")
ver("TOTALE 242,35 euro" in n1 and "da un negozio solo" in n1 and "Spedizioni: Garage Serra 7,50 euro." in n1, "da uno solo: Garage Serra", n1)
# ---- la richiesta
for q in (CHIEDE, "dove mi conviene comprare il materiale?", "dove mi conviene comprare il materiale", "da un fornitore solo, quale costa meno?", "al massimo da due negozi", "da chi li prendo per spendere meno", "da chi mi conviene prendere i pezzi",
          "confronta i prezzi dei tre negozi e dimmi dove compro per risparmiare", "voglio spendere il meno possibile coi pezzi della vespa", "quale fornitore mi conviene?", "where should I buy each part to spend the least?", "da chi devo ordinare le piastrelle per spendere di meno spedizioni comprese"):
    ver(S.vuole(q), f"sì: «{q[:70]}»")
for q in ("quanto ho speso in tutto?", "qual è il telefono che costa meno?", "da chi ho comprato la sella?", "quanto costa la spedizione?", "scrivi a Moro che la marmitta non va bene", "spendo troppo in benzina, come faccio a spendere meno?", "che cosa devo comprare?", "dove ho messo il listino?", "", None):
    ver(not S.vuole(q) and S.nota(TESTI, q) == "", f"no: «{q}»")
for q, quanti in ((CHIEDE, None), ("da un fornitore solo, quale costa meno?", 1), ("da uno solo", 1), ("al massimo due", 2), ("al massimo da due negozi", 2), ("da non più di 3 fornitori", 3), ("vorrei prendere tutto da uno", 1), ("non voglio ordinare da più di due negozi", 2), ("da due negozi al massimo", 2),
                  ("da chi compro? al massimo 200 euro", None), ("da chi compro, al massimo due giorni di attesa", None), ("non mi importa se ordino da più di uno", None), ("non per forza da uno solo", None), ("tutto nello stesso negozio", 1), ("da chi compro che cosa? e quanto spenderei prendendo tutto da uno solo?", None),
                  ("dimmi da chi compro non mi importa se devo ordinare da più di uno scrivimelo nel foglio", None), ("da chi compro i pezzi", None), ("da chi compro? di solito prendo tutto da un amico", None)):
    ver(S.limite(q) == quanti, f"limite {quanti}: «{q[:60]}»", S.limite(q))
# ---- 200 casi a caso, scritti come testi veri
r, COSE, male, t0 = random.Random(1966), ["Martello", "Pinza", "Sega a mano", "Lima tonda", "Trapano", "Cacciavite", "Metro a nastro", "Livella"], [], time.time()


def scritto(k, x, cose):
    """Un negozio, in tre forme."""
    soldi = lambda p: f"{p:.2f}".replace(".", ",")
    iva = f"I prezzi sono senza IVA: va aggiunto il {x['iva']}%." if x["iva"] else "IVA compresa."
    sped = f"Spedizione {soldi(x['sped'])} euro, IVA compresa." + (f" Da {soldi(x['gratis'])} euro in su la spedizione è gratis." if x["gratis"] is not None else "")
    if k % 3 == 0:
        return f"negozio{k}.pdf", f"FERRAMENTA NUMERO {'ABCD'[k]}\n\n" + "\n".join(f"{cose[i]:<30} euro {soldi(p)}" for i, p in x["prezzi"].items()) + f"\n\n{iva}\n{sped}"
    if k % 3 == 1:
        return f"negozio{k}.xlsx", f"[Foglio: Listino]\nFERRAMENTA NUMERO {'ABCD'[k]}\n\nCodice | Articolo | Prezzo\n" + "\n".join(f"A{i:03d} | {cose[i]} | {p.normalize():f}" for i, p in x["prezzi"].items()) + f"\n\n{iva}\n{sped}"
    return f"negozio{k}.eml", f"Da: Ferramenta Numero {'ABCD'[k]} <a@b.example>\n\nBuongiorno, ecco i prezzi.\n" + "\n".join(f"- {cose[i].lower()} {soldi(p)} euro" for i, p in x["prezzi"].items()) + f"\n{iva}\n{sped}"


for giro in range(200):
    quante, negozi = r.randint(1, 5), []
    cose, quanti = r.sample(COSE, quante), [r.choice((1, 1, 1, 2, 3, 10)) for _ in range(quante)]
    for _ in range(r.randint(2, 4)):
        prezzi = {i: D(r.randint(50, 6000)) / 100 for i in range(quante) if r.random() < 0.85} or {0: D(5)}
        negozi.append({"prezzi": prezzi, "iva": r.choice((0, 0, 22, 10)), "sped": D(r.randint(0, 2500)) / 100, "gratis": r.choice((None, D(r.randint(20, 250))))})
    ci_sono = [i for i in range(quante) if any(i in x["prezzi"] for x in negozi)]
    veri = [{**x, "prezzi": {ci_sono.index(i): p for i, p in x["prezzi"].items()}} for x in negozi]
    massimo = r.choice((None, None, 1, 2))
    tabella = "[Foglio: Lista]\nPezzo | Quantità | Negozio | Prezzo\n" + "\n".join(f"{c} | {q} | (vuota) | (vuota)" for c, q in zip(cose, quanti))
    m = S.migliore(S.lista({"lista.xlsx": tabella}), [S.offerta(*scritto(k, x, cose)) for k, x in enumerate(negozi)], massimo)
    b = bruta([quanti[i] for i in ci_sono], veri, massimo)
    if m["mancano"] != [c for i, c in enumerate(cose) if i not in ci_sono] or not m["certo"] or b and (m["totale"] != b[0][0] or m["restano"] or m["seconda"] != (b[1][0] if len(b) > 1 else None) or sum(p * q for _n, p, q in m["scelta"].values()) + sum(m["spedizioni"].values()) != m["totale"]) or not b and not m["restano"]:
        male.append((giro, massimo, b[:2], m, tabella, negozi))
ver(not male, f"200 casi a caso come la forza bruta ({time.time() - t0:.1f} s)", (len(male), male[:1]))
# ---- soglie, IVA, quantità, limiti
def o(nome, voci, iva=0, sped="0", gratis=None, **altro):
    return {"negozio": nome, "voci": [{"nome": x, "prezzo": D(str(p)), "avviso": ""} for x, p in voci.items()], "iva": None if iva is None else D(iva), "spedizione": None if sped is None else D(sped), "gratis_da": None if gratis is None else D(gratis), **altro}


def cose(*nomi, **quanti):
    return {"cose": [{"nome": x, "nota": "", "quanti": quanti.get(x, 1)} for x in nomi]}


m = S.migliore(cose("Sella", "Faro"), [o("Uno", {"Sella": 90, "Faro": 12}, sped="8", gratis="100"), o("Due", {"Faro": 9}, sped="0")])
ver(m["totale"] == 102 and m["scelta"]["Faro"][0] == "Uno" and m["altrove_meno"] == ["Faro"], "conviene il faro più caro: così la spedizione è gratis", m)
m = S.migliore(cose("Sella", "Faro"), [o("Uno", {"Sella": 90, "Faro": 10}, sped="8", gratis="100", oltre=True)])
ver(m["totale"] == 108, "«oltre 100 euro»: con 100 giusti si paga", m)
ver(S.migliore(cose("Sella", "Faro"), [o("Uno", {"Sella": 90, "Faro": 10}, sped="8", gratis="100")])["totale"] == 100, "«da 100 euro»: con 100 giusti è gratis")
m = S.migliore(cose("Vite", "Dado", Vite=3), [o("Uno", {"Vite": "0.15", "Dado": "0.05"}, iva=22, sped="1")])
ver(m["scelta"]["Vite"] == ("Uno", D("0.18"), 3) and m["totale"] == D("1.60"), "l'IVA si arrotonda al centesimo per pezzo, poi si moltiplica", m)
ver(S.migliore(cose("Pane"), [o("Uno", {"Pane": "2.50"}, iva=4)])["totale"] == D("2.60") and S.migliore(cose("Olio"), [o("Uno", {"Olio": "9.95"}, iva=10)])["totale"] == D("10.95"), "IVA al 4 e al 10")
m = S.migliore(cose("Sella", "Faro", "Clacson"), [o("Uno", {"Sella": 50}, sped="5"), o("Due", {"Faro": 20}, sped="5")])
ver(m["mancano"] == ["Clacson"] and m["totale"] == 80 and m["tutto_da_uno"] == {"Uno": None, "Due": None}, "una cosa che non ha nessuno", m)
m = S.migliore(cose("Sella", "Faro", "Cavo"), [o("Uno", {"Sella": 50, "Cavo": 5}, sped="5"), o("Due", {"Faro": 20}, sped="5")], 1)
ver(m["totale"] == 60 and m["restano"] == ["Faro"] and not m["mancano"], "da uno solo nessuno ha tutto: quello che ha di più, e si dice che cosa resta fuori", m)
m = S.migliore(cose("Sella", "Faro"), [o("Uno", {"Sella": 50, "Faro": 10}, sped="5"), o("Due", {"Faro": 2}, sped="0", minimo=D(20))])
ver(m["totale"] == 65 and m["tutto_da_uno"]["Due"] is None, "sotto all'ordine minimo non si compra", m)
ver(S.migliore(cose("Sella"), [])["scelta"] == {} and S.migliore({"cose": []}, [o("Uno", {"Sella": 1})])["totale"] == 0, "niente da contare")
# ---- i dubbi
m = S.migliore(cose("Sella"), [o("Uno", {"Sella": 50}, iva=None, sped="5"), o("Due", {"Sella": 58}, sped="5")])
ver(m["totale"] == 55 and "Uno non dice se nei prezzi c'e' l'IVA" in m["dubbi"][0] and "CAMBIA IL RISULTATO" in m["dubbi"][0] and "63,00" in m["dubbi"][0] and "Sella da Due" in m["dubbi"][0], "non dice l'IVA: contata compresa, e se cambia lo dice", m["dubbi"])
m = S.migliore(cose("Sella"), [o("Uno", {"Sella": 10}, sped="5"), o("Due", {"Sella": 58}, iva=None, sped="5")])
ver("non cambia il risultato" in m["dubbi"][0], "e se non cambia lo dice", m["dubbi"])
m = S.migliore(cose("Sella"), [o("Uno", {"Sella": 50}, sped=None), o("Due", {"Sella": 51}, sped="5")])
ver(m["totale"] == 50 and "non dice quanto costa la spedizione" in m["dubbi"][0] and "6,00" in m["dubbi"][0], "non dice la spedizione: da quanto in poi cambia", m["dubbi"])
m = S.migliore(cose("Cavo"), [o("Uno", {"Cavo del freno": 5, "Cavo della frizione": 6}), o("Due", {"Cavo": 20})])
ver(m["scelta"]["Cavo"][0] == "Due" and "CAMBIA IL RISULTATO" in m["dubbi"][0] and "Cavo del freno" in m["dubbi"][0], "due che vanno bene uguale: non sceglie", m)
m = S.migliore(cose("Sella"), [o("Uno", {"Sella": 50}, iva=22, sped="5", iva_spedizione=""), o("Due", {"Sella": 67}, sped="0")])
ver(m["totale"] == 66 and "nella spedizione" in m["dubbi"][0] and "67,00" in m["dubbi"][0], "merce senza IVA, e la spedizione non si sa", m["dubbi"])


def ab(cosa, voci, nota="", contesto="", **avvisi):
    """Il nome della voce presa, «escluso», «dubbio», o «» se non ce l'ha"""
    a = S.abbina([{"nome": cosa, "nota": nota, "quanti": 1}], [{"nome": v, "prezzo": D(10 + i), "avviso": avvisi.get(f"a{i}", "")} for i, v in enumerate(voci)], contesto)
    return "escluso" if a["esclusi"] else ("dubbio: " if a["dubbi"] else "") + (a["presi"][cosa]["nome"] if a["presi"] else "")


for atteso, *resto in (("Sella due posti nera", "Sella", ["Sella un posto", "Sella due posti nera"], "nera, a due posti"), ("escluso", "Sella", ["Sella un posto"], "nera, a due posti"), ("escluso", "Sella", ["Sella rossa 2 posti"], "nera, a due posti"), ("Sella biposto nera", "Sella", ["Sella biposto nera"], "nera, a due posti"),
                       ("Faro anteriore", "Faro davanti", ["Faro posteriore", "Faro anteriore"]), ("", "Faro davanti", ["Faro dietro"]), ("dubbio: ", "Faro davanti", ["Faro"]), ("", "Cavo della frizione", ["Cavo del freno"]), ("cavi frizione", "Cavo della frizione", ["cavi frizione"]),
                       ("Specchio sx", "Specchio sinistro", ["Specchio dx", "Specchio sx"]), ("Kit guarnizioni motore", "Guarnizioni del motore", ["Kit guarnizioni motore"], "la serie completa"),
                       ("Guarnizzioni motore", "Guarnizioni del motore", ["Guarnizzioni motore"]), ("", "Sella", ["Molla per sella"]), ("dubbio: ", "Sella", ["Molla sella"]), ("Sella", "Sella", ["Sella", "Sella nera"]), ("dubbio: ", "Cavalletto", ["Cavalletto centrale", "Cavalletto laterale"]),
                       ("", "Vite 8x40", ["Vite 8x60"]), ("Vite 8x40", "Vite 8x40", ["Vite 8x60", "Vite 8x40"]), ("escluso", "Tubo", ["Tubo rame 12 mm"], "da 15 mm"), ("Tubo rame 15mm", "Tubo", ["Tubo rame 12 mm", "Tubo rame 15mm"], "da 15 mm"), ("dubbio: ", "Marmitta", ["Marmitta 50"], "", "Vespa 125 del 1966"),
                       ("escluso", "Marmitta", ["Marmitta 50"], "non quella della 50"), ("dubbio: Tappo", "Tappo", ["Tappo"], "cromato"), ("Dischi freno ant.", "Disco freno davanti", ["Dischi freno post.", "Dischi freno ant."]),
                       ("Tubo 40 cm", "Tubo", ["Tubo 40 cm"], "lungo 400 mm"), ("escluso", "Tubo", ["Tubo 10 cm"], "da 10 mm"), ("Candela Bosch", "Bosch candela", ["Candela Bosch"]), ("Olio latta da 5 litri", "Olio 5 l", ["Olio latta da 5 litri"])):
    ver(ab(*resto) == atteso, f"{resto[0]} ({', '.join(resto[2:])}) fra {resto[1]}: {atteso or 'nessuna'}", ab(*resto))
for avviso, atteso, nota in (("esaurito", "escluso", ""), ("non disponibile", "escluso", ""), ("fuori produzione", "escluso", ""), ("finiti, tutto compreso", "Marmitta", ""), ("ma l'ho finita", "escluso", ""), ("ma non ne ho più", "escluso", ""), ("però ho solo quella della 50", "escluso", "quella della 125"), ("però ho solo quella della 50", "dubbio: ", ""), ("solo usata", "dubbio: ", ""),
                             ("arriva tra dieci giorni", "dubbio: Marmitta", ""), ("pronta consegna", "Marmitta", ""), ("l'uno", "Marmitta", ""), ("quella della 125", "Marmitta", "quella della 125, non quella della 50"), ("disponibile subito, nuova", "Marmitta", ""),
                             ("non è quella della 50, è quella della 125", "Marmitta", "quella della 125, la 50 non monta"), ("non monta sulla 125", "escluso", "quella della 125")):
    ver(ab("Marmitta", ["Marmitta"], nota, a0=avviso) == atteso, f"«{avviso}» ({nota}): {atteso}", ab("Marmitta", ["Marmitta"], nota, a0=avviso))
a = S.abbina([{"nome": "Cavo della frizione"}, {"nome": "Cavo del freno"}], [{"nome": "Cavo", "prezzo": D(5), "avviso": ""}])
ver(not a["presi"] and len(a["dubbi"]) == 2, "una voce sola per due cose: non si sa di quale sia", a)
a = S.abbina([{"nome": "Faro davanti"}, {"nome": "Faro dietro"}], [{"nome": "Faro post.", "prezzo": D(5), "avviso": ""}, {"nome": "Faro ant.", "prezzo": D(6), "avviso": ""}])
ver(a["presi"]["Faro davanti"]["prezzo"] == 6 and a["presi"]["Faro dietro"]["prezzo"] == 5, "ognuno il suo", a)
m = S.migliore(li, [fo, se, S.offerta("mail.eml", MORO.replace("però ho solo quella della 50", "è di un altro colore"))])
ver(any("Officina Moro, Marmitta" in x for x in m["dubbi"]), "un avviso che non si capisce si dice", m["dubbi"])
# ---- altre forme
x = S.offerta("a.eml", "Da: info@ferramentarossetti.example\n\nCiao, la sella viene 71 euro, il faro davanti 37 euro e la marmitta 48 euro, però ho solo quella della 50. Il cavalletto costa 24 € ma è esaurito.\nPer la spedizione sono 8 euro, gratis sopra i 200 euro.\nPrezzi + IVA.")
ver([(v["nome"], v["prezzo"]) for v in x["voci"]] == [("sella", 71), ("faro davanti", 37), ("marmitta", 48), ("cavalletto", 24)] and "quella della 50" in x["voci"][2]["avviso"] and "esaurito" in x["voci"][3]["avviso"] and (x["iva"], x["spedizione"], x["gratis_da"], x["oltre"]) == (22, 8, 200, True), "una mail di prosa", x)
x = S.offerta("p.pdf", "PREVENTIVO\nIdraulica Bassi\nP.IVA 01234567890 - Tel. 0521 123456\n\nDescrizione            Q.tà   Prezzo    Importo\nTubo rame 15 mm          2     8,50     17,00\nRaccordo 15 mm           4     1,20      4,80\nImponibile                            21,80\nIVA 22%                                4,80\nTotale                                26,60\nSpese di trasporto 6,00")
ver([(v["nome"], v["prezzo"]) for v in x["voci"]] == [("Tubo rame 15 mm", D("8.50")), ("Raccordo 15 mm", D("1.20"))] and (x["negozio"], x["iva"], x["spedizione"]) == ("Idraulica Bassi", 22, 6), "un preventivo con quantità e importo: il prezzo è quello di uno", x)
x = S.offerta("Download/listino_bici_lami.csv", "Articolo;Colore;Prezzo listino;Prezzo scontato;Disponibilità\nSella;nera;80,00;70,00;sì\nSella;marrone;80,00;65,00;no\nFaro;;30;;3\nTrasporto;;;9,50;")
ver([(v["nome"], v["prezzo"], v["avviso"]) for v in x["voci"]] == [("Sella, nera", 70, ""), ("Sella, marrone", 65, "non disponibile"), ("Faro", 30, "")] and x["spedizione"] == D("9.5") and x["negozio"] == "Bici lami" and x["iva"] is None, "un CSV con lo scontato e la disponibilità", x)
x = S.offerta("f.xlsx", "[Foglio: Foglio1]\nCodice | Descrizione | Prezzo netto | Prezzo ivato\nA1 | Sella nera | 50 | 61\nA2 | Faro | 10.125 | 12.35\n(vuota) | Spedizione | 7.5 | 9.15")
ver([v["prezzo"] for v in x["voci"]] == [61, D("12.35")] and x["iva"] == 0 and x["spedizione"] == D("9.15"), "netto e ivato: vale l'ivato", x)
x = S.offerta("s.xlsx", "[Foglio: Spesa]\nProdotto | Prezzo IVA esclusa | IVA\nPane | 3 | 4\nOlio | 10.125 | 10\nSapone | 2.5 | 22")
ver([(v["prezzo"], v["iva"]) for v in x["voci"]] == [(3, 4), (D("10.125"), 10), (D("2.5"), 22)], "un'aliquota per riga, e 10.125 non è diecimila", x)
x = S.offerta("d.pdf", "Ditta Lami\nSella nera\n€ 78,00\nFaro davanti\n€ 1.040,00\nLe spese di spedizione ammontano a € 9,90 e sono gratuite a partire\nda 150 euro.\nIva inclusa.")
ver([(v["nome"], v["prezzo"]) for v in x["voci"]] == [("Sella nera", 78), ("Faro davanti", 1040)] and (x["negozio"], x["spedizione"], x["gratis_da"], x["iva"]) == ("Lami", D("9.90"), 150, 0), "il prezzo sulla riga sotto", x)
x = S.offerta("Fonti.txt", "guarnizioni motore 23, cavo frizione 9, sella nera 2 posti 78, faro davanti 42. Spedizione 9,90")
ver([(v["nome"], v["prezzo"]) for v in x["voci"]] == [("guarnizioni motore", 23), ("cavo frizione", 9), ("sella nera 2 posti", 78), ("faro davanti", 42)] and x["spedizione"] == D("9.90") and "senza «euro»" in x["altro"][0], "prezzi dettati, senza euro", x)
x = S.offerta("q.pdf", "BOTTEGA LAMI\nSella nera  n.1  € 78,00\nFaro  n.2  € 60,00\n1 x Cavo € 5,00\n2 x Specchio € 30,00")
ver(x["voci"][0] == {"nome": "Sella nera", "prezzo": 78, "avviso": ""} and "n. 2" in x["voci"][1]["avviso"] and x["voci"][2] == {"nome": "Cavo", "prezzo": 5, "avviso": ""} and "n. 2" in x["voci"][3]["avviso"], "«n.2»: il prezzo può essere di due", x)
for testo, attesa in (("Spedizione gratuita per ordini superiori a 100 euro, altrimenti 6,90 euro.", (D("6.90"), 100)), ("Spedizione 9,90 euro\nGratis oltre 99 euro di spesa", (D("9.90"), 99)), ("spedizione 9,90 euro fino a 99 euro, poi è gratis. Ritiro in negozio gratuito.", (D("9.90"), 99)), ("consegna gratuita", (0, None)),
                      ("Trasporto: 15", (15, None)), ("Consegna in 3 giorni lavorativi", (None, None)), ("spedizione compresa", (0, None)), ("Spedizione 10 euro + IVA", (D("12.20"), None)), ("Spedizione a parte", (None, None)), ("Spedizioni 5 euro per ordini sotto i 50 euro, sopra è gratis", (5, 50))):
    x = S.offerta("x.txt", "CASA DEL CAVO\nCavo 5,00 euro\n" + testo)
    ver((x["spedizione"], x["gratis_da"]) == attesa and len(x["voci"]) == 1, f"«{testo[:60]}»", x)
for testo, attesa in (("Prezzi IVA esclusa", 22), ("prezzi + IVA 10%", 10), ("I prezzi non comprendono l'IVA al 10%", 10), ("Prezzi ivati", 0), ("IVA incl.", 0), ("P. IVA 01234567890", None), ("prezzi comprensivi di IVA", 0), ("Tutti i prezzi si intendono al netto dell'IVA (4%)", 4), ("", None)):
    ver(S.offerta("x.txt", "CASA DEL CAVO\nCavo 5,00 euro\n" + testo)["iva"] == attesa, f"IVA {attesa}: «{testo}»", S.offerta("x.txt", "CASA DEL CAVO\nCavo 5,00 euro\n" + testo))
ver(S.offerta("x.txt", "Cara Ines, ci vediamo alle 18.\nCiao") is None and S.offerta("x.xlsx", LISTA) is None and S.offerta("x.txt", "") is None, "una lettera e la lista non sono un negozio")
# ---- la lista
x = S.lista({"bagno.xlsx": "[Foglio: Bagno]\nMateriale | Misura | Pezzi | Fornitore | Costo\nRubinetto | (vuota) | 2 | (vuota) | (vuota)\nTubo | 15 mm | 1,5 | (vuota) | (vuota)\nPiatto doccia | 80x80 | 0 | (vuota) | (vuota)\nSifone | (vuota) | (vuota) | (vuota) | (vuota)\nTOTALE | (vuota) | (vuota) | (vuota) | (vuota)"})
ver([(c["nome"], c["nota"], c["quanti"]) for c in x["cose"]] == [("Rubinetto", "", 2), ("Tubo", "15 mm", D("1.5")), ("Sifone", "", 1)] and "quanti" in x["cose"][2]["dubbio"], "«Pezzi» coi numeri è la quantità; zero non si compra", x)
x = S.lista({"Documenti/da comprare.txt": "Da comprare per il bagno:\n- 2 rubinetti\n- Sifone (cromato)\n- viti x 10\n"})
ver([(c["nome"], c["nota"], c["quanti"]) for c in x["cose"]] == [("rubinetti", "", 2), ("Sifone", "cromato", 1), ("viti", "", 10)], "un elenco scritto a mano", x)
x = S.lista({"n.txt": "mi servono: sella, faro davanti e marmitta"})
ver(x and [c["nome"] for c in x["cose"]] == ["sella", "faro davanti", "marmitta"], "un elenco su una riga", x)
x = S.lista({"recinto.docx": "Cosa mi serve per il recinto\n\nRete metallica 1,5 m\nPiatto doccia 80x80\nCancelletto"})
ver([(c["nome"], c["quanti"]) for c in x["cose"]] == [("Rete metallica 1,5 m", 1), ("Piatto doccia 80x80", 1), ("Cancelletto", 1)], "«1,5 m» e «80x80» restano nel nome", x)
x = S.lista({"g.xlsx": "[Foglio: A]\nPezzo | Nota | Da chi | Prezzo\nGuarnizione | carter | (vuota) | (vuota)\nGuarnizione | testa | (vuota) | (vuota)"})
ver([c["nome"] for c in x["cose"]] == ["Guarnizione (carter)", "Guarnizione (testa)"], "due righe con lo stesso nome", x)
ver(S.lista({"a.xlsx": SERRA}) is None and S.lista({"a.eml": MORO}) is None and S.lista({}) is None and S.lista({"l.txt": "Cara Ines,\n- ciao\n- come stai"}) is None, "un listino e una lettera non sono la lista")
ver(S.nota({k: v for k, v in TESTI.items() if "pezzi vespa" not in k}, CHIEDE) == "" and S.nota({k: v for k, v in TESTI.items() if "vespa.xlsx" in k or "1184" in k}, CHIEDE) == "" and S.nota({}, CHIEDE) == "", "senza la lista, o con un negozio solo, tace")
ver(S.nota({**TESTI, "Documenti/bolletta.pdf": "LUCE CHIARA\nQuota fissa euro 12,00\nEnergia euro 55,00"}, CHIEDE) == n, "una bolletta lì accanto non è un negozio", S.nota({**TESTI, "Documenti/bolletta.pdf": "LUCE CHIARA\nQuota fissa euro 12,00\nEnergia euro 55,00"}, CHIEDE))
x = S.nota({**TESTI, "Download/quarto.txt": "Da Lami la sella sta sui 60, il cavalletto non ricordo, la marmitta 125 forse 50"}, CHIEDE)
ver("«quarto.txt»" in x and "non li ho saputi leggere" in x and "TOTALE 237,80" in x, "un file che non si sa leggere: lo dice", x)
ver(S.nota({**TESTI, "Download/copia.pdf": FONTI}, CHIEDE) == n, "lo stesso PDF due volte è un negozio solo")
x = S.nota({k: v.replace("\n", "\r\n") for k, v in TESTI.items()}, CHIEDE)
ver(x == n, "gli a capo di Windows", x)
x = S.nota({**TESTI, "Documenti/pezzi vespa.xlsx": LISTA.replace("Cavo della frizione | (vuota)", "Cavo della frizione | (vuota)").replace("Pezzo | Nota |", "Pezzo | Nota | Quantità |").replace("| (vuota) | (vuota)\n", "| 2 | (vuota) | (vuota)\n")}, CHIEDE)
b = bruta([2] * 6, VERI)
ver(f"TOTALE {str(b[0][0]).replace('.', ',')} euro" in x and "Cavo della frizione: Officina Moro, 7,00 euro l'uno, per 2 fa 14,00 euro" in x, "due di tutto: cambia da chi conviene", (b[0], x))
x = S.nota(TESTI, CHIEDE + " Ma non voglio comprare da Serra.")
ver(f"TOTALE {str(bruta([1] * 6, [VERI[0], VERI[2]])[0][0]).replace('.', ',')} euro" in x and "non vuole comprare da Garage Serra" in x and "- Cavalletto: Garage Serra" not in x, "un negozio che non vuole", x)
# ---- i tempi
n_, m_ = 60, 8
grandi = [(r, [{i: r.randint(300, 9000) for i in range(n_)} for _ in range(m_)]) for r in (random.Random(7), random.Random(8))]
lungo = 0
NOMI = [f"{a}{b}" for a in ("gomit", "raccord", "valvol", "pomp", "motor", "filtr", "staff", "cern", "lamp", "fusibil") for b in ("ino", "esco", "ardo", "ulto", "ivro", "oblo")]
for r, pp in grandi:
    offerte = [o(f"Negozio {j}", {NOMI[i]: D(c) / 100 for i, c in p.items()}, iva=r.choice((0, 22)), sped=str(r.randint(5, 15)), gratis=r.choice((None, 50, 100, 150))) for j, p in enumerate(pp)]
    t0 = time.time()
    m = S.migliore(cose(*NOMI), offerte)
    lungo = max(lungo, time.time() - t0)
    ver(len(m["scelta"]) == n_ and m["totale"] == m["merce"] + sum(m["spedizioni"].values()) and m["totale"] <= min(x for x in m["tutto_da_uno"].values() if x), "60 cose e 8 negozi", m["certo"])
ver(lungo < 1.5, "sotto al secondo", lungo)

# ---- gli errori trovati da chi l'ha riletto (2/1/2027): totali falsi dati per sicuri
CH = "Ho due offerte per le cose da comprare: da chi compro che cosa per spendere il meno possibile, spedizioni comprese?"
IVA1 = "Prezzi IVA compresa.\nSpedizione euro 1,00"


def off(testa, corpo, coda=IVA1):
    return f"{testa}\nOfferta\n{corpo}\n{coda}\n"


AG = "FERRAMENTA AGLIETTI"
BI = off("COLORIFICIO BIONDI", "Rullo  euro 9,00\nPennello  euro 7,00\nSecchio  euro 6,00")
TRE = "Da comprare\n- Rullo\n- Pennello\n- Secchio"


def da_due(a, b=BI, li=TRE, ch=CH, na="a.txt", nb="b.txt"):
    return S.conto({"lista.txt": li, na: a, nb: b}, ch)


def da_lui(cosa, *righe, coda="Prezzi IVA compresa.\nSpedizione euro 0,00"):
    """Quanto fa quella cosa (o piu' d'una) comprata li', e i dubbi: martello e lampada tolti dal totale."""
    righe_li = [cosa] if isinstance(cosa, str) else cosa
    f_ = da_due(off(AG, "\n".join(righe) + "\nMartello  euro 5,00\nLampada  euro 7,00", coda), off("COLORIFICIO BIONDI", "Martello  euro 50,00\nLampada  euro 70,00", "Prezzi IVA compresa.\nSpedizione euro 90,00"), "Da comprare\n" + "\n".join(f"- {x_}" for x_ in righe_li) + "\n- Martello\n- Lampada")
    return f_["totale"] - 12, " | ".join(f_["dubbi"]), f_


# 13: le confezioni
for cosa, riga, voluto in (("10 viti", "Viti, confezione da 10  euro 4,00", "4"), ("10 viti", "Viti (scatola da 10 pezzi)  euro 4,00", "4"), ("12 bicchieri", "Bicchieri, set da 6  euro 9,00", "18"), ("10 viti", "Confezione 10 viti  euro 4,00", "4"), ("10 viti", "Viti conf. 10 pz  euro 4,00", "4"), ("10 viti", "Viti in confezione da 4  euro 2,00", "6"),
                           ("10 viti", "Viti  euro 4,00 la confezione da 10", "4"), ("10 viti", "Viti  euro 4,00 per 10 pezzi", "4"), ("10 viti", "Scatola di viti da 100  euro 6,00", "6"), ("10 viti", "Viti, pacchetto da dieci  euro 4,00", "4"), ("10 viti 4x40", "Viti 4x40, confezione da 10  euro 4,00", "4"), ("4 pile", "Blister 2 pile  euro 5,00", "10"), ("2 ammortizzatori", "Ammortizzatori  euro 80,00 la coppia", "80"),
                           ("2 confezioni di viti", "Viti, confezione da 10  euro 4,00", "8"), ("Viti, confezione da 20", "Viti, confezione da 10  euro 4,00", "8"), ("Viti, confezione da 10", "Viti  euro 0,40 l'una", "4"),
                           # e questi restano com'erano
                           ("10 viti", "Viti  euro 0,40", "4"), ("10 viti", "Viti  euro 0,40 cad.", "4"), ("10 viti", "Viti (min. 10 pezzi)  euro 0,40", "4"), ("Pennello", "Set da 3 pennelli  euro 6,00", "6"), ("2 secchi", "Secchio da 10 litri  euro 6,00", "12"), ("Guarnizioni del motore", "Serie guarnizioni motore  euro 23,00", "23"), ("Coppia ammortizzatori", "Coppia ammortizzatori  euro 80,00", "80"), ("Viti, confezione da 10", "Viti, confezione da 10  euro 4,00", "4")):
    x = da_lui(cosa, riga)
    ver(x[0] == D(voluto) and not x[1], f"{voluto} euro: «{cosa}» con «{riga}»", x[:2])
for cosa, riga, cosa_dice in (("10 viti", "Viti  euro 4,00 a confezione", "non dice quanti ce ne sono dentro"), ("10 viti", "Viti in scatola  euro 6,00", "non dice quanti ce ne sono dentro"), ("10 viti", "Viti, confezione da 10  euro 0,40 cad.", "non si capisce se e' il prezzo di uno o della confezione da 10"), ("10 viti", "Viti (10 pezzi)  euro 4,00", "scrive «Viti, 10 pezzi» a 4,00, e non dice se"), ("10 viti", "Viti x10  euro 4,00", "scrive «Viti, 10 pezzi» a 4,00, e non dice se"), ("Viti, confezione da 10", "Viti  euro 4,00", "di uno o della confezione da 10")):
    x = da_lui(cosa, riga)
    ver(x[0] == 0 and cosa_dice in x[1], f"un dubbio, e non un totale: «{cosa}» con «{riga}»", x[:2])
VB = off(AG, "Viti, confezione da 10  euro 4,00\nBicchieri, set da 6  euro 9,00\nRullo  euro 3,00")
VB2 = off("COLORIFICIO BIONDI", "Viti  euro 2,00\nBicchieri  euro 2,00\nRullo  euro 5,00")
n = S.nota({"lista.txt": "Da comprare\n- 10 viti\n- 12 bicchieri\n- Rullo", "a.txt": VB, "b.txt": VB2}, CH)
ver("4,00 euro la confezione da 10, e ne basta una" in n and "9,00 euro la confezione da 6, e ne servono 2: fa 18,00 euro" in n and "TOTALE 26,00 euro" in n, "la nota dice quante confezioni", n)
for testa, righe in (("Articolo | Confezione | Prezzo", "Viti | 10 pz | 4,00\nBicchieri | 6 | 9,00\nRullo | 1 | 3,00"), ("Articolo | Pezzi per confezione | Prezzo", "Viti | 10 | 4,00\nBicchieri | 6 | 9,00\nRullo | 1 | 3,00"), ("Articolo | Quantità | Prezzo", "Viti | 10 | 0,40\nBicchieri | 12 | 1,50\nRullo | 1 | 3,00")):
    ver(da_due(off(AG, f"{testa}\n{righe}"), VB2, "Da comprare\n- 10 viti\n- 12 bicchieri\n- Rullo")["totale"] == 26, f"«{testa}»")
FOG = "[Foglio: Spesa]\nArticolo | Quantità | Da chi | Prezzo\nViti | 10 | (vuota) | (vuota)\nBicchieri | 12 | (vuota) | (vuota)\nRullo | 1 | (vuota) | (vuota)"
te = {"lista.xlsx": FOG, "a.txt": VB, "b.txt": VB2}
ver(S.chiamate(te, S.conto(te, CH + " Scrivilo nella lista."), CH + " Scrivilo nella lista.") == [], "sotto «Prezzo», accanto a «Quantità 10», il prezzo della confezione non si scrive")
te["lista.xlsx"] = FOG.replace("Prezzo", "Totale")
x = S.chiamate(te, S.conto(te, CH + " Scrivilo nella lista."), CH + " Scrivilo nella lista.")
ver(x and [r["Totale"] for r in x[0][1]["righe"]] == [4.0, 18.0, 3.0], "sotto «Totale» sì, quanto fanno", x)

# 14: «3 rulli  euro 15,00»: di uno o di tutti e tre?
LI3 = ["3 rulli", "2 pennelli", "1 secchio"]
RI3 = ["3 rulli  euro 15,00", "2 pennelli  euro 8,00", "1 secchio  euro 3,00"]
for coda in ("Totale merce 38,00 euro", "Totale 39,00 euro"):   # coi 12 di martello e lampada
    x = da_lui(LI3, *RI3, coda=IVA1 + "\n" + coda)
    ver(x[0] == 27 and not x[1], f"lo dice il totale: «{coda}»", x[:2])
x = da_lui(LI3, *RI3, coda=IVA1 + "\nTotale merce 76,00 euro")
ver(x[0] == 65 and not x[1], "o dice il contrario: 15 e' di uno", x[:2])
for coda in ("", "\nTotale merce 50,00 euro"):
    x = da_lui(LI3, *RI3, coda=IVA1 + coda)
    ver(x[0] == 4 and "scrive «3 rulli» a 15,00, e non dice se e' il prezzo di uno o di tutti e 3" in x[1] and "se e' di tutti e 3, il totale e' 31,00" in x[1] and "se e' di uno, il totale e' 61,00" in x[1], f"non si puo' dire: un dubbio, coi due conti {coda!r}", x[:2])
for righe, voluto in ((["3 rulli  euro 5,00 l'uno", "2 pennelli  euro 4,00 cad.", "secchio  euro 3,00"], 26), (["3 rulli  euro 15,00 in tutto", "2 pennelli  euro 8,00 tutti e due", "secchio  euro 3,00"], 26), (["3 x rulli  euro 5,00  euro 15,00", "2 x pennelli  euro 4,00  euro 8,00", "secchio  euro 3,00"], 26), (["Articolo | Quantità | Importo", "Rulli | 3 | 15,00", "Pennelli | 2 | 8,00", "Secchio | 1 | 3,00"], 26),
                      (["Articolo | Quantità | Prezzo", "Rulli | 3 | 5,00", "Pennelli | 2 | 4,00", "Secchio | 1 | 3,00"], 26), (["Rulli  euro 5,00", "Pennelli  euro 4,00", "Secchio  euro 3,00"], 26)):
    x = da_lui(LI3, *righe)
    ver(x[0] == voluto and not x[1], f"{voluto}: {righe[:2]}", x[:2])
ver(da_due(off(AG, "1 Rullo  euro 5,00\n2 Pennello  euro 4,00\n3 Secchio  euro 3,00\n4 Nastro  euro 1,00", "Totale 13,00\n" + IVA1))["totale"] == 13, "«1, 2, 3, 4» davanti numerano le righe")
for cosa, riga, voluto in (("Sella a due posti", "Sella 2 posti  euro 78,00", 78), ("Motore 50 cc", "50 cc motore  euro 178,00", 178), ("Tavolo", "Tavolo 6 posti  euro 78,00", 78)):
    ver(da_lui(cosa, riga)[0] == voluto, f"non e' una quantita': «{riga}»", da_lui(cosa, riga)[:2])

# 15: la colonna dello scontato, e il nome del negozio
for testa, righe in (("Articolo | Listino | Scontato", "Rullo | 10,00 | 5,00\nPennello | 8,00 | 4,00\nSecchio | 6,00 | 3,00"), ("Articolo | Listino | Offerta", "Rullo | 10,00 | 5,00\nPennello | 8,00 | 4,00\nSecchio | 6,00 | 3,00"), ("Articolo | Prezzo | Promo", "Rullo | 10,00 | 5,00\nPennello | 8,00 | 4,00\nSecchio | 6,00 | 3,00"), ("Articolo | Saldo | Prima", "Rullo | 5,00 | 10,00\nPennello | 4,00 | 8,00\nSecchio | 3,00 | 6,00"),
                     ("Articolo | Prezzo | Sconto | Netto", "Rullo | 10,00 | 50% | 5,00\nPennello | 8,00 | 50% | 4,00\nSecchio | 6,00 | 50% | 3,00"), ("Articolo | Promo | Prezzo", "Rullo | sì | 5,00\nPennello | no | 4,00\nSecchio | sì | 3,00"), ("Articolo | Listino", "Rullo | 5,00\nPennello | 4,00\nSecchio | 3,00")):
    x = da_due(off(AG, f"{testa}\n{righe}"))
    ver(x["totale"] == 13 and not x["dubbi"], f"13 euro: «{testa}»", (x["totale"], x["dubbi"]))
x = da_due(off(AG, "Articolo | Listino | Scontato\nRullo | 10,00 | 5,00\nPennello | 8,00 | \nSecchio | 6,00 | 3,00"))
ver(x["scelta"]["Rullo"][1] == 5 and x["totale"] == 17 - (8 - 8), "dove lo scontato e' vuoto vale il listino", x["scelta"])
x = " ".join(da_due(off(AG, "Articolo | Prezzo | Sconto\nRullo | 10,00 | 50%\nPennello | 8,00 | 0%\nSecchio | 6,00 | "))["dubbi"])
ver("sconto 50%, ma non si sa se gia' tolto" in x and "se vale 5,00, il totale e'" in x, "lo sconto che non si sa se e' tolto: i due conti", x)
TAB = "Articolo | Prezzo\nRullo | 5,00\nPennello | 4,00\nSecchio | 3,00\n" + IVA1 + "\n"
for file, testo, voluto in (("listino.xlsx", TAB, "il negozio di «listino.xlsx»"), ("offerta.xlsx", "Prezzi IVA compresa\n" + TAB, "il negozio di «offerta.xlsx»"), ("prezzi.pdf", "Offerta valida fino al 31/01\n" + TAB, "il negozio di «prezzi.pdf»"), ("aglietti.xlsx", TAB, "Aglietti"), ("listino aglietti 2027.xlsx", TAB, "Aglietti"), ("listino.xlsx", "Ivano Ferri\n" + TAB, "Ivano Ferri")):
    ver(S.offerta(file, testo)["negozio"] == voluto, f"il negozio: {voluto}", S.offerta(file, testo)["negozio"])
x = da_due(TAB, TAB.replace("4,00", "2,00"), na="C:\\x\\Aglietti\\listino.xlsx", nb="C:\\x\\Biondi\\listino.xlsx")
ver(x and x["totale"] == 11 and set(x["tutto_da_uno"]) == {"il negozio di «Aglietti/listino.xlsx»", "il negozio di «Biondi/listino.xlsx»"}, "due «listino.xlsx» in due cartelle sono due negozi", x and x["tutto_da_uno"])

# 16: un negozio solo, e quello che non vuole
for q in ("Solo da un negozio", "Un negozio solo però", "Un negozio solo", "Solo da uno però", "Soltanto un negozio", "Un solo fornitore", "Voglio pagare una spedizione sola", "Vorrei andare in un solo negozio", "Un fornitore solo, che non ho tempo"):
    ver(S.limite(CH + f" {q}.") == 1, f"uno solo: «{q}»", S.limite(CH + f" {q}."))
for q in ("Non voglio ordinare da un solo negozio", "Non solo da un negozio", "Non per forza da un negozio solo", "C'è un solo negozio che ha la sella?", "Se un negozio solo ha la sella dimmelo", "Solo un negozio fa la spedizione gratis", "Conosco un solo negozio in zona", "Dimmi anche quanto costa da un negozio solo", "Quanto spenderei invece da un negozio solo?", "Vanno bene due negozi, non uno solo", "Anche da più negozi"):
    ver(S.limite(CH + f" {q}.") is None, f"non e' un limite: «{q}»", S.limite(CH + f" {q}."))
NEG = ["Ferramenta Aglietti", "Colorificio Biondi", "Fratelli Costa"]
for q in ("Da Aglietti però no, non ci vado più", "Da Aglietti no", "Aglietti lo escludo", "Aglietti escluso", "Escludo Aglietti", "Aglietti lascialo stare", "Da Aglietti non ci compro più", "Non ci vado più da Aglietti", "Non voglio dare soldi ad Aglietti", "Non voglio più andare da Aglietti", "Con Aglietti ho chiuso", "Mai più da Aglietti", "Niente Aglietti", "Non considerare Aglietti", "Da Aglietti non compro", "Ferramenta Aglietti no", "Da Aglietti no, da Biondi sì"):
    ver([x for x in NEG if S._non_lo_vuole(x, NEG, f"{CH} {q}.")] == NEG[:1], f"Aglietti fuori: «{q}»")
for q in ("Da Aglietti no?", "Da Aglietti ci vado volentieri", "Non dimenticare Aglietti", "Non escludere Aglietti", "Aglietti non costa meno?", "Da Aglietti non so se conviene", "Da Aglietti non ci vado spesso ma va bene", "Non voglio comprare tutto da Aglietti", "Non voglio spendere troppo da Aglietti", "Aglietti non ha la sella", "Da Aglietti non c'è problema", "Da Aglietti non ho mai comprato, va bene lo stesso", "Se Aglietti non conviene dimmelo"):
    ver(not [x for x in NEG if S._non_lo_vuole(x, NEG, f"{CH} {q}.")], f"Aglietti resta: «{q}»")
x = da_due(off(AG, "Rullo  euro 5,00\nPennello  euro 4,00\nSecchio  euro 3,00"), ch=CH + " Da Aglietti però no, non ci vado più.")
ver(x["totale"] == 23 and x["no"] == {"Ferramenta Aglietti"}, "e il conto lo rispetta", (x["totale"], x["no"]))

# 17: il prezzo al litro, al kg, al metro
for cosa, riga, voluto in (("Vernice 5 litri", "Vernice  euro 5,50 al litro", "27.50"), ("5 litri di vernice", "Vernice  euro 5,50 al litro", "27.50"), ("Vernice (5 litri)", "Vernice  euro 5,50 al litro", "27.50"), ("Vernice 5 litri", "Vernice  5,50 €/l", "27.50"), ("Cemento 25 kg", "Cemento  euro 0,40 al kg", "10"), ("25 kg di cemento", "Cemento  euro 0,40 al kg", "10"), ("Cemento 25 kg", "Cemento  euro 40,00 al quintale", "10"), ("Prosciutto 300 g", "Prosciutto  euro 20,00 al kg", "6"),
                           ("Prosciutto 3 etti", "Prosciutto  euro 2,00 l'etto", "6"), ("Tubo 15 mm 3 m", "Tubo 15 mm  euro 2,00 al metro", "6"), ("Piastrelle 12 mq", "Piastrelle  euro 15,00 al mq", "180"), ("Vernice 5 litri", "Vernice 5 litri  euro 27,00", "27"), ("Cemento 25 kg", "Cemento sacco da 25 kg  euro 8,00", "8"), ("Lampada 100 w", "Lampada 100 w  euro 3,00", "3")):
    x = da_lui(cosa, riga)
    ver(x[0] == D(voluto) and not x[1], f"{voluto}: «{cosa}» con «{riga}»", x[:2])
ver(da_lui("Cemento 25 kg", "Articolo | U.M. | Prezzo", "Cemento | kg | 0,40")[0] == 10 and da_lui("Vernice 5 litri", "Articolo | Prezzo al litro", "Vernice | 5,50")[0] == D("27.50"), "anche scritto in testa alla colonna")
for cosa, riga in (("Vernice", "Vernice  euro 5,50 al litro"), ("Cemento 25 kg", "Cemento  euro 8,00"), ("Telo 3x4 m", "Telo  euro 2,00 al mq")):
    x = da_lui(cosa, riga)
    ver(x[0] == 0 and "finche' non si sa, il totale puo' cambiare. Chiedilo" in x[1] and "CAMBIA" not in x[1], f"nessun totale: «{cosa}» con «{riga}»", x[:2])
n = S.nota({"lista.txt": "Da comprare\n- Vernice bianca 5 litri\n- Rullo\n- Pennello largo\n- Nastro di carta", "a.txt": off(AG, "Vernice bianca  euro 5,50 al litro\nRullo  euro 8,00\nPennello largo  euro 6,00\nNastro di carta  euro 3,00", "Prezzi IVA compresa.\nSpedizione euro 5,00"),
            "b.txt": off("COLORIFICIO BIONDI", "Vernice bianca 5 litri  euro 25,00\nRullo  euro 9,00\nPennello largo  euro 7,00\nNastro di carta  euro 2,00", "Prezzi IVA compresa.\nSpedizione euro 9,00")}, CH)
ver("TOTALE 49,50 euro" in n and "27,50 euro (5,50 al litro, per 5 l)" in n, "49,50, e non «se va bene 27,50»", n)

# 18: a pari costo, meno negozi
PA = off(AG, "Rullo  euro 10,00\nPennello  euro 6,00\nSecchio  euro 7,00")
for p, voluto, quanti in (("7,00", "23", 1), ("7,01", "23", 2), ("6,99", "22.99", 1)):
    x = da_due(PA, BI.replace("7,00", p))
    ver(x["totale"] == D(voluto) and len(x["spedizioni"]) == quanti, f"pennello a {p}: {voluto}, da {quanti}", (x["totale"], x["spedizioni"]))
r, male = random.Random(18), []
for _ in range(80):   # prezzi tondi: i pari sono tanti
    nn = [{"prezzi": {i: D(r.randint(3, 6)) for i in range(5) if r.random() < 0.9}, "iva": 0, "sped": D(r.randint(0, 2)), "gratis": r.choice((None, D(12)))} for _ in range(3)]
    b = bruta([1] * 5, nn)
    if b:
        x = S.migliore([{"nome": COSE[i]} for i in range(5)], [{"negozio": f"Negozio {'ABC'[j]}", "voci": [{"nome": COSE[i], "prezzo": p} for i, p in x_["prezzi"].items()], "iva": D(0), "spedizione": x_["sped"], "gratis_da": x_["gratis"]} for j, x_ in enumerate(nn) if x_["prezzi"]])
        if (x["totale"], len(x["spedizioni"])) != (b[0][0], min(len(set(a)) for c, a in b if c == b[0][0])):
            male.append((x["totale"], x["spedizioni"], b[0]))
ver(not male, "80 casi con tanti pari: il totale piu' basso, e fra quelli i negozi di meno", male[:2])
ver(not [x for x in da_due(off(AG, "Rullo  euro 5,00\nPennello  euro 8,00  euro 4,00\nSecchio  euro 3,00"))["dubbi"] if "17,00 euro invece di 17,00" in x], "«17,00 invece di 17,00» non e' un risultato che cambia")

# ---- il secondo giro di chi l'ha riletto (2/1/2027): spedizione e IVA scritte sulla stessa riga, la preferenza presa per un obbligo, il confronto fermato
ALBA = "COLORIFICIO ALBA\nPittura bianca 14 litri   euro 48,00\nRullo   euro 6,00\n"
for coda, sped, iva in (("Prezzi IVA compresa. Consegna 10 euro.", "10", "0"), ("Prezzi IVA inclusa, spedizione 7,50 euro", "7.50", "0"), ("Tutto IVA compresa - spedizione euro 9", "9", "0"), ("I prezzi sono IVA compresa e la spedizione costa 10 euro.", "10", "0"), ("prezzi iva compresa, consegna 10 euro", "10", "0"), ("Prezzi + IVA 22%. Trasporto 15 euro.", "15", "22"),
                        ("Pagamento anticipato. Spedizione 8 euro", "8", None), ("Validità 30 giorni. Trasporto 15 euro.", "15", None), ("Grazie, a presto. Spedizione: 9,90", "9.90", None), ("Merce pronta in 3 giorni. Spese di spedizione euro 9,90", "9.90", None), ("Siamo aperti anche il sabato. Consegna 10 euro.", "10", None), ("Vi spedisco tutto con 10 euro", "10", None),
                        ("Costo del corriere 12 euro IVA esclusa", "14.64", None), ("Consegna in 3 giorni, 10 euro.", "10", None), ("Tel. 0521 123456 - consegna 10 euro", "10", None), ("Il prezzo è IVA compresa, la consegna no: 10 euro", "10", "0")):
    x = S.offerta("alba.txt", ALBA + coda)
    ver(len(x["voci"]) == 2 and x["spedizione"] == D(sped) and x["iva"] == (iva and D(iva)), f"spedizione {sped}, IVA {iva}: «{coda}»", (x["spedizione"], x["iva"], x["voci"]))
for coda, voce, sped in (("Pennello, consegna gratis, 7 euro", ("Pennello, consegna gratis", "7"), None), ("Pennello 7 euro, spedizione 8 euro", ("Pennello", "7"), "8"), ("Pennello 7,00 euro - IVA compresa - consegna 10 euro", ("Pennello", "7.00"), "10"), ("Nastro carta 3,50 - consegna 10 euro", ("Nastro carta", "3.50"), "10"), ("Scatola da trasporto 12 euro", ("Scatola da trasporto", "12"), None),
                         ("Borsa da consegna pizza 25 euro", ("Borsa da consegna pizza", "25"), None), ("Cassetta attrezzi, trasporto facile 30 euro", ("Cassetta attrezzi, trasporto facile", "30"), None), ("Consegna 10 euro. Pennello 7 euro", ("Pennello", "7"), "10"), ("Merce pronta. Consegna in 3 giorni. Pennello 7 euro", ("Pennello", "7"), None),
                         ("Pennello da 9,00 euro a 7,00 euro", ("Pennello", "7.00"), None), ("Pennello 7,00 euro anziché 9,00 euro", ("Pennello", "7.00"), None)):
    x = S.offerta("alba.txt", ALBA + coda)
    ver([(v["nome"], v["prezzo"]) for v in x["voci"][2:]] == [(voce[0], D(voce[1]))] and not x["voci"][2].get("oppure") and x["spedizione"] == (sped and D(sped)), f"l'articolo resta, a {voce[1]}: «{coda}»", (x["spedizione"], x["voci"]))
ver(S.offerta("alba.txt", ALBA + "Pennelli da 7,00 euro a 9,00 euro")["voci"][2].get("oppure") == 9, "«da 7 a 9 euro» non si sa quale")
x = S.offerta("alba.txt", ALBA + "Ritiro in negozio gratis, consegna a domicilio 15 euro.")
ver(x["spedizione"] == 15 and "se passa lui a ritirare" in str(x["altro"]), "il ritiro gratis, e la consegna a 15", x)
IMB = "Lista della spesa per imbiancare\n- pittura bianca 14 litri\n- 2 rulli\n- nastro carta\n- telo"
COLORI = "COLORIFICIO ALBA\nPittura bianca 14 litri   euro 48,00\nRullo   euro 6,00\nNastro carta   euro 3,50\nTelo   euro 4,00\nPrezzi IVA compresa. Consegna 10 euro."
FERRO = "Ferramenta Bosco\nPittura bianca 14 litri   euro 52,00\nRullo   euro 4,00\nNastro carta   euro 2,50\nTelo   euro 3,00\nPrezzi IVA inclusa. Consegna gratis."
SPENDE = "Da chi compro che cosa per spendere il meno possibile in tutto, spedizioni comprese?"


def imb(a=COLORI, b=FERRO, q=SPENDE):
    return S.conto({"lista.txt": IMB, "alba.txt": a, "bosco.txt": b}, q)


for nome, x, voluto in (("tutto da Bosco, che consegna gratis", imb(), ("65.50", 1)), ("gratuita sopra i 60 euro", imb(COLORI.replace("10 euro.", "10 euro, gratuita sopra i 60 euro."), FERRO.replace("Consegna gratis", "Consegna 12 euro")), ("67.50", 1)), ("«da 60 a 52»", imb(b=FERRO.replace("euro 52,00", "da 60,00 euro a 52,00 euro")), ("65.50", 1)), ("i giorni non sono il prezzo", imb(COLORI.replace("Consegna 10", "Consegna in 3 giorni, 10"), FERRO.replace("Consegna gratis", "Consegna in 5 giorni lavorativi, 2 euro")), ("67.50", 1)),
                        ("la pittura ce l'ha solo Alba", imb(b=FERRO.replace("14 litri   euro 52", "5 litri   euro 22")), ("71.50", 2))):
    ver(x["totale"] == D(voluto[0]) and len({v[0] for v in x["scelta"].values()}) == voluto[1], f"{voluto[0]}: {nome}", (x["totale"], x["scelta"]))
x = imb(COLORI.replace(" Consegna 10 euro.", ""), FERRO.replace("14 litri   euro 52", "5 litri   euro 22"))
ver("piu' di -" not in str(x["dubbi"]) and "non dice quanto costa la spedizione" in str(x["dubbi"]), "«se costa piu' di -48 euro» non si scrive: la pittura ce l'ha solo lui", x["dubbi"])
for q, voluto in (("preferirei un negozio solo ma se con due spendo meno va bene due", None), ("meglio se da uno solo, ma non è obbligatorio", None), ("se possibile da un solo negozio", None), ("tutto da un negozio solo, se possibile", None), ("tutto da un negozio solo quanto mi costa? e dividendo?", None), ("solo da un fornitore serio però", None), ("un negozio solo però deve fare fattura", None),
                  ("Da uno solo non riesco, quindi dividi", None), ("magari da uno solo", None), ("voglio un pacco solo di viti", None), ("consegna in due o tre giorni", None), ("da uno o due negozi", 2), ("da due o tre negozi", 3), ("non voglio girare più di due negozi", 2), ("voglio un pacco solo", 1), ("prendo tutto dallo stesso", 1),
                  ("da un negozio solo, anche se costa di più", 1), ("da un solo fornitore, è obbligatorio", 1), ("Se possibile dimmelo subito. Da un negozio solo.", 1)):
    ver(S.limite(SPENDE + " " + q) == voluto, f"limite {voluto}: «{q}»", S.limite(SPENDE + " " + q))
GRATIS = COLORI.replace("Consegna 10 euro", "Consegna 2 euro")
x = imb(GRATIS, q=SPENDE + " Se possibile da un solo negozio.")
n_ = S.nota({"lista.txt": IMB, "alba.txt": GRATIS, "bosco.txt": FERRO}, SPENDE + " Se possibile da un solo negozio.", x)
ver(x["totale"] == D("63.50") and "preferirebbe un negozio solo, ma non e' un obbligo" in n_ and "Ferramenta Bosco 65,50" in n_, "una preferenza: la spesa più bassa, e quanto costa da uno solo", n_)
for q, voluto in (("in quale sito conviene prenotare l'albergo?", False), ("Ordina il foglio per negozio e metti prima chi costa meno", False), ("Ordina i negozi per prezzo e dimmi da chi compro", True), ("quale sito è più conveniente per i pezzi?", True)):
    ver(S.vuole(q) is voluto, f"vuole {voluto}: «{q}»")
TRE_N = ["Ricambi Fonti", "Garage Serra", "Officina Moro"]
for q, voluto in (("Moro non mi ispira", True), ("Moro è quello che non risponde mai, lascialo stare", True), ("da Moro non voglio niente", True), ("Moro lo terrei fuori", True), ("Moro non fa fattura, quindi no", True), ("Moro non ha la sella, quindi prendila da Serra", False), ("da Moro non voglio niente di usato", False), ("di Moro non mi convince la marmitta", False), ("Moro non risponde, quindi no?", False), ("Moro lo terrei", False)):
    ver(S._non_lo_vuole("Officina Moro", TRE_N, q) is voluto, f"{'fuori' if voluto else 'dentro'}: «{q}»")
x, H_ = imb(), ["Cosa", "Da chi", "Prezzo"]
VA = [[c, "Ferramenta Bosco", p] for c, p in (("Pittura bianca 14 litri", 52), ("Rulli", 4), ("Nastro carta", 2.5), ("Telo", 3))]
DI_ALBA = [[c, "Colorificio Alba", p] for c, p in (("Pittura bianca 14 litri", 48), ("Rulli", 6), ("Nastro carta", 3.5), ("Telo", 4))]
for nome, a, si in (("il confronto: una riga per ogni negozio", [("Confronto prezzi", [*VA, *DI_ALBA])], False), ("lo stesso, senza titolo", [("Foglio1", [*VA, *DI_ALBA])], False), ("«Prezzi Alba», e quello giusto", [("Prezzi Alba", DI_ALBA), ("Da comprare", VA)], False), ("un foglio per negozio", [("Alba", DI_ALBA), ("Bosco", VA)], False), ("«Se tutto da Alba», accanto", [("Da comprare", VA), ("Se tutto da Alba", DI_ALBA)], False), ("solo i prezzi di Alba", [("Prezzi Alba", DI_ALBA)], False),
                    ("la scelta sbagliata", [("Da comprare", [DI_ALBA[0], *VA[1:]])], True), ("sbagliata, col confronto accanto", [("Da comprare", [DI_ALBA[0], *VA[1:]]), ("Confronto", [*VA, *DI_ALBA])], True), ("gli ordini, uno per negozio", [("Ordine Alba", DI_ALBA[:1]), ("Ordine Bosco", VA[1:])], True), ("«Migliori prezzi»", [("Migliori prezzi", [DI_ALBA[0], *VA[1:]])], True)):
    no = S.fermo({"spesa_contata": x}, {"fogli": [{"nome": n_, "righe": [H_, *r_]} for n_, r_ in a]})
    ver(bool(no) is si, f"{'ferma' if si else 'passa'}: {nome}", no)
s_, a = {"spesa_contata": x}, {"nome": "Spesa", "fogli": [{"nome": "Da comprare", "righe": [H_, DI_ALBA[0], *VA[1:]]}]}
no = S.fermo(s_, a)
ver("Se invece l'utente ha chiesto proprio cosi'" in no and "ripeti la chiamata com'era" in no and S.fermo(s_, a) == "" and S.fermo(s_, {**a, "fogli": [{"nome": "Altro", "righe": [H_, DI_ALBA[0]]}]}) == "", "una volta sola per documento, e ripetuta passa", no)
x = imb(GRATIS, q=SPENDE + " Se possibile da un solo negozio.")
ver(S.fermo({"spesa_contata": x}, {"fogli": [{"righe": [H_, *VA]}]}) == "" and S.fermo({"spesa_contata": x}, {"fogli": [{"righe": [H_, VA[0], *DI_ALBA[1:]]}]}) != "", "preferiva un negozio solo, e l'elenco è tutto da uno: passa")

t0 = time.time()
for pezzo in ("euro ", "€ 9 ", "1,", "9.9 ", "iva ", "spedizione ", "gratis da ", "| ", "a | 1 | ", "- ", "(", ".", " ", "sella 5 euro, ", "non ", "x;", "a.", "da chi ", "al massimo ", "di ", "iva compresa. consegna ", "se possibile da un solo negozio ", ", trasporto "):
    lungo_ = pezzo * (200_000 // len(pezzo))
    spezzato = (pezzo * 12 + "\n") * (200_000 // (len(pezzo) * 12 + 1))
    for t in (lungo_, spezzato):
        t1 = time.time()
        S.vuole(t), S.limite(t), S.lista({"lista da comprare.txt": t}), S.offerta("a.txt", t), S.nota({**TESTI, "z.txt": t}, CHIEDE), S.nota({**TESTI, "Documenti/pezzi vespa.xlsx": t}, CHIEDE)
        if time.time() - t1 > 3:
            print("   lento:", repr(pezzo), t is lungo_, round(time.time() - t1, 1))
ver(time.time() - t0 < 30, "testi enormi", time.time() - t0)

# ---- il foglio dell'utente, e la richiesta intera: l'AI prende tutto dove costa meno, e non scrive niente (2/1/2027)
from datetime import datetime as _ora  # noqa: E402,F401
import openpyxl as _xl  # noqa: E402
from casa_finta import DOC, DOWN, jack, pulita  # noqa: E402
from app import spesa_minima as SM  # noqa: E402

pulita()
SCRIVILO = ("Sto rimettendo a posto il motorino di mio zio, quello che mi serve l'ho scritto in pezzi motorino, un Excel nei Documenti. Ho chiesto i prezzi a tre negozi, le risposte sono nei Download nella cartella prezzi. Mi dici da chi compro che cosa per spendere il meno possibile in tutto, spedizioni comprese? "
            "Scrivimelo nel foglio, pezzo per pezzo, col prezzo già con l'IVA, e sotto le spedizioni e il totale.")
w_ = _xl.Workbook()
w_.active.title = "Pezzi"
for r_ in (["Motorino del 1971 - pezzi da comprare"], [], ["Pezzo", "Nota", "Da chi", "Prezzo con l'IVA"], ["Guarnizioni del motore", "la serie completa"], ["Cavo della frizione"], ["Sella", "nera, a due posti"], ["Faro davanti"], ["Marmitta", "quella della 125, la 50 ha l'attacco diverso e non monta"], ["Cavalletto"], [], ["Spedizioni"], ["Totale"]):
    w_.active.append(r_)
w_.save(DOC / "pezzi motorino.xlsx")
d_ = DOWN / "prezzi"
d_.mkdir(parents=True, exist_ok=True)
(d_ / "offerta Fonti.txt").write_text("RICAMBI FONTI\nOfferta n. 1184\nSerie guarnizioni motore 125  euro 23,00\nCavo frizione  euro 9,00\nSella nera due posti  euro 78,00\nFaro anteriore  euro 42,00\nMarmitta 125  euro 64,00\nCavalletto centrale  euro 28,00\nI prezzi sono con l'IVA compresa.\nSpedizione euro 9,90. Da 150 euro di merce in su la spedizione è gratis.\n", encoding="utf-8")
(d_ / "listino Serra.csv").write_text("Codice;Articolo;Prezzo\nGS014;Cavalletto;20\nGS022;Cavo della frizione;7,5\nGS035;Faro davanti completo;30\nGS040;Guarnizioni motore, serie completa;15\nGS051;Marmitta;54\nGS077;Sella due posti nera;66\nI prezzi sono senza IVA: va aggiunto il 22%.;;\nSpedizione 7,50 euro in tutta Italia, qui l'IVA è già compresa.;;\n", encoding="utf-8")
(d_ / "risposta Moro.txt").write_text("Da: Officina Moro <officina.moro@posta.test>\nOggetto: Re: pezzi\n\nBuonasera,\necco i prezzi, tutti finiti, IVA compresa:\n\n- serie di guarnizioni 22 euro\n- cavo della frizione 7 euro\n- sella nera a due posti 71 euro\n- faro davanti 37 euro\n- marmitta 48 euro, però ho solo quella della 50\n- cavalletto 24 euro\n\nLa spedizione è di 12 euro, qualunque cosa prenda.\n\nRita Moro\n", encoding="utf-8")
r, volte = jack(SCRIVILO, [("pc_file_leggi", {"azione": "leggi", "cartella": "Download/prezzi", "file": "*"})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": "pezzi motorino.xlsx"})],
                [("pc_foglio", {"file": "Documenti/pezzi motorino.xlsx", "foglio": "Pezzi", "che": "compila", "righe": [{"Pezzo": "Sella", "Da chi": "Officina Moro", "Prezzo con l'IVA": 71}]})],
                *["Ho guardato i tre preventivi: in tutto spendi 237,80 euro, comprese le spedizioni."] * 5)
s_ = str(volte)
g_ = _xl.load_workbook(DOC / "pezzi motorino.xlsx").active
fatte = {x[0]: x[2:4] for x in g_.iter_rows(min_row=4, max_row=12, values_only=True) if x[0]}
ver("NON SCRITTO ANCORA: il conto piu" in s_, "la sella dal negozio sbagliato: fermata", s_[-1500:])
ver({k: v[1] for k, v in fatte.items()} == {"Guarnizioni del motore": 18.3, "Cavo della frizione": 9, "Sella": 78, "Faro davanti": 36.6, "Marmitta": 64, "Cavalletto": 24.4, "Spedizioni": 7.5, "Totale": 237.8}, "il foglio è pieno, coi prezzi giusti e il totale", fatte)
ver(all("Serra" in str(fatte[k][0]) for k in ("Guarnizioni del motore", "Faro davanti", "Cavalletto")) and all("Fonti" in str(fatte[k][0]) for k in ("Cavo della frizione", "Sella", "Marmitta")), "e i negozi giusti", fatte)
ver("237,80" in r["reply"], "la risposta c'è", r["reply"])
fatto_ = {"scelta": {"Sella": ("Ricambi Fonti", SM.Decimal(78), 1)}, "offerte": [{"negozio": "Ricambi Fonti"}, {"negozio": "Ricambi Moro"}], "totale": SM.Decimal(78)}
ver(SM.fermo({"spesa_contata": fatto_}, {"righe": [["Sella", "Ricambi Fonti", 78]]}) == "" and SM.fermo({}, {"righe": [["Sella", "Moro", 71]]}) == "" and "da Ricambi Fonti" in SM.fermo({"spesa_contata": fatto_}, {"fogli": [{"righe": [["Sella", "Moro", 71]]}]})
    and SM.fermo({"spesa_contata": fatto_}, {"tabella": [["Pezzo", "Ricambi Fonti", "Ricambi Moro"], ["Sella", 78, 71]]}) == "", "quella giusta passa, e la tabella coi prezzi di tutti anche")
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('come divido la spesa fra i due supermercati per risparmiare?', 1), ('dividi gli acquisti tra i tre negozi così spendo meno', 1), ('dividi la spesa fra i tre coinquilini', 0), ('come risparmio sulla bolletta?', 0), ('dividi le cose fra i due armadi', 0)):
    ver(bool(S.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
