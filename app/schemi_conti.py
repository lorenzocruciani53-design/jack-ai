"""I conti delle decisioni di soldi piu' comuni, per le domande ragionate a fondo (a_fondo.py). 23/12/2026

L'AI sceglie lo schema e mette i dati (della domanda, trovati sul web, o stimati); i conti li fa il codice, sempre allo stesso modo: le due
strade partono dagli stessi soldi di oggi e dalla stessa spesa al mese, quello che una non spende lo mette da parte, e alla fine si guarda
quanto resta in mano con ciascuna. Poi prova il minimo e il massimo dei dati incerti e trova quando la risposta si ribalta.
Provato prima lasciando scrivere le formule ai modelli gratuiti: una volta su due scordavano l'anticipo, le tasse, o dividevano due volte
per dodici, e la risposta a pagamento diceva il contrario del giusto.

Aggiungere uno schema: una voce in SCHEMI (i dati, col valore di solito) e la sua funzione."""
from __future__ import annotations

import math
import re
from typing import Callable, NamedTuple


class Dato(NamedTuple):
    cosa: str
    unita: str                    # "€", "%" (all'anno o quota, si scrive 0.031), "anni", o quello che si conta («giorni», «km»)
    solito: float | None = None   # se l'AI non lo sa; None: senza non si puo' fare il conto
    fra: tuple[float, float] | None = None   # quanto cambia di solito


class Schema(NamedTuple):
    quando: str
    dati: dict[str, Dato]
    conto: Callable[[dict], tuple[list, float, float]]   # (righe da mostrare, in mano con la prima strada, con la seconda)
    strade: tuple[str, str] | None                       # None: un conto solo, niente da confrontare


# ------------------------------------------------------------------ i mattoni

def rata(importo: float, tasso: float, anni: float) -> float:
    r, n = tasso / 12, max(1, round(anni * 12))
    return importo * r / (1 - (1 + r) ** -n) if r else importo / n


def residuo(importo: float, tasso: float, anni: float, dopo: float) -> float:
    """Il debito che resta dopo qualche anno di rate."""
    r, k = tasso / 12, min(round(dopo * 12), max(1, round(anni * 12)))
    pagata = rata(importo, tasso, anni)
    return importo * (1 + r) ** k - pagata * ((1 + r) ** k - 1) / r if r else importo - pagata * k


def da_parte(subito: float, rende: float, anni: float, al_mese=lambda mese: 0.0) -> float:
    """Quanto diventano dei soldi messi da parte: quelli di oggi piu' (o meno) quelli di ogni mese."""
    r, soldi = (1 + rende) ** (1 / 12) - 1, subito
    for mese in range(round(anni * 12)):
        soldi = soldi * (1 + r) + al_mese(mese)
    return soldi


# ------------------------------------------------------------------ gli schemi

def _casa(v: dict):
    mutuo, subito = v["prezzo"] * (1 - v["anticipo"]), v["prezzo"] * (v["anticipo"] + v["spese"])
    al_mese, tenerla = rata(mutuo, v["tasso"], v["durata"]), v["prezzo"] * v["mantenere"] / 12
    vale, debito = v["prezzo"] * (1 + v["crescita"]) ** v["anni"], residuo(mutuo, v["tasso"], v["durata"], v["anni"])
    compra = vale * (1 - v["vendere"]) - debito
    affitta = da_parte(subito, v["rende"], v["anni"], lambda m: (al_mese if m < v["durata"] * 12 else 0) + tenerla - v["affitto"] * (1 + v["sale"]) ** (m // 12))
    return [("servono subito, tra anticipo e spese per comprare", subito, "€"), ("rata del mutuo al mese", al_mese, "€"), ("rata più spese di casa, al mese", al_mese + tenerla, "€"),
            ("quanto vale la casa alla fine", vale, "€"), ("mutuo ancora da pagare alla fine", debito, "€")], compra, affitta


def _debito(v: dict):
    soldi, netto = min(v["soldi"], v["debito"]), v["rende"] * (1 - v["tasse"])
    prima, dopo = rata(v["debito"], v["tasso"], v["anni"]), rata(v["debito"] - soldi, v["tasso"], v["anni"])
    return [("rata al mese adesso", prima, "€"), ("rata al mese usando i soldi per il debito", dopo, "€"), ("interessi che non si pagano più, in tutto", (prima - dopo) * 12 * v["anni"] - soldi, "€"),
            ("rendimento dell'investimento tolte le tasse", netto, "%")], da_parte(-v["penale"], netto, v["anni"], lambda m: prima - dopo), da_parte(soldi, netto, v["anni"])


def _risparmio(v: dict):
    mesi_bonus = max(1, round(v["bonus_in"] * 12))

    def torna(m: int) -> float:
        return v["risparmio"] * (1 + v["sale"]) ** (m // 12) - v["mantenere"] / 12 + (v["bonus"] / mesi_bonus if m < mesi_bonus else 0)
    tornati, mesi = 0.0, 0
    while tornati < v["spesa"] and mesi < 600:
        tornati += torna(mesi)
        mesi += 1
    righe = [("la spesa torna in", mesi / 12, "anni")] if tornati >= v["spesa"] else []
    righe += [("risparmio del primo anno, tolta la manutenzione", v["risparmio"] * 12 - v["mantenere"], "€"), ("bonus in tutto", v["bonus"], "€")]
    return righe, da_parte(0, v["rende"], v["anni"], torna) + v["vale"], da_parte(v["spesa"], v["rende"], v["anni"])


def _auto(v: dict):
    mesi = v["anni"] * 12
    return [("costo vero al mese comprando (quanto perde di valore più le spese)", (v["prezzo"] - v["vale"]) / mesi + v["spese"] / 12, "€"),
            ("costo vero al mese noleggiando (canone più anticipo)", v["canone"] + v["anticipo"] / mesi, "€")], v["vale"], da_parte(v["prezzo"] - v["anticipo"], v["rende"], v["anni"], lambda m: v["spese"] / 12 - v["canone"])


def _tassi(v: dict):
    prima, seconda = rata(v["debito"], v["primo"], v["anni"]), rata(v["debito"], v["secondo"], v["anni"])
    mesi = v["anni"] * 12
    return [("rata al mese col primo", prima, "€"), ("rata al mese col secondo", seconda, "€"), ("interessi in tutto col primo", prima * mesi - v["debito"], "€"),
            ("interessi in tutto col secondo", seconda * mesi - v["debito"], "€")], -(prima * mesi) - v["costo_primo"], -(seconda * mesi) - v["costo_secondo"]


def _accumulo(v: dict):
    versati, lordo = v["subito"] + v["al_mese"] * 12 * v["anni"], da_parte(v["subito"], v["rende"], v["anni"], lambda m: v["al_mese"])
    netto = lordo - max(0.0, lordo - versati) * v["tasse"]
    return [("versati in tutto", versati, "€"), ("alla fine, tolte le tasse", netto, "€"), ("guadagno, tolte le tasse", netto - versati, "€"),
            ("quanto varranno con i prezzi di oggi", netto / (1 + v["inflazione"]) ** v["anni"], "€")], netto, 0.0


def netto_dipendente(lordo: float) -> float:
    """Quanto resta in un anno a un dipendente in Italia, senza figli a carico: regole del 2027 (il 33% fino a 55.000 vale solo quest'anno: nel 2028 torna 50.000), addizionali di regione e comune al 2%."""
    contributi = lordo * 0.0919 + max(0.0, lordo - 56224) * 0.01
    r = lordo - contributi
    irpef = min(r, 28000) * 0.23 + max(0.0, min(r, 55000) - 28000) * 0.33 + max(0.0, r - 55000) * 0.43
    detrazione = (1955 if r <= 15000 else 1910 + 1190 * (28000 - r) / 13000 if r <= 28000 else max(0.0, 1910 * (50000 - r) / 22000)) + (65 if 25000 < r <= 35000 else 0)
    in_piu = r * (0.071 if r <= 8500 else 0.053 if r <= 15000 else 0.048) if r <= 20000 else 0.0   # il taglio del cuneo: una somma fino a 20.000
    detrazione += 1000 if 20000 < r <= 32000 else max(0.0, 1000 * (40000 - r) / 8000) if r > 32000 else 0   # poi una detrazione
    if r <= 15000 and irpef > detrazione - 75:
        in_piu += 1200
    imposta = max(0.0, irpef - detrazione)
    return r - imposta - (r * 0.02 if imposta else 0) + in_piu


def _piva(v: dict):
    """Regime forfettario: contributi e imposta si pagano sul reddito, che e' una quota fissa del fatturato."""
    fatturato = v["al_giorno"] * v["giorni"]
    reddito = fatturato * v["coefficiente"]
    contributi = max(reddito * v["contributi"], v["minimi"])
    imposta = max(0.0, reddito - contributi) * v["imposta"]
    dipendente = netto_dipendente(v["stipendio"]) if v["lordo"] else v["stipendio"]
    return [("fatturato in un anno", fatturato, "€"), ("contributi", contributi, "€"), ("imposta", imposta, "€"), ("spese", v["spese"], "€")], fatturato - contributi - imposta - v["spese"], dipendente


def _lontano(v: dict):
    viaggio, ore = v["km"] * v["a_km"] * v["giorni"], v["ore"] * v["giorni"]
    vero = v["aumento"] - viaggio
    return [("costo del viaggio in più al mese", viaggio, "€"), ("aumento vero al mese, tolto il viaggio", vero, "€"), ("aumento vero in un anno", vero * 12, "€"), ("ore di viaggio in più al mese", ore, "ore"),
            *([("quanto è pagata ogni ora di viaggio in più", vero / ore, "€")] if ore else [])], vero, 0.0


_RENDE = Dato("quanto rendono i risparmi all'anno, tolte le tasse", "%", 0.02, (0.01, 0.04))
SCHEMI: dict[str, Schema] = {
    "casa": Schema("comprare o affittare la casa dove si vive", {
        "prezzo": Dato("prezzo di una casa come quella che serve", "€"), "affitto": Dato("affitto al mese della stessa casa", "€"), "anni": Dato("quanto ci si resta", "anni"),
        "anticipo": Dato("anticipo, come quota del prezzo", "%", 0.2, (0.1, 0.4)), "tasso": Dato("tasso del mutuo", "%", 0.034, (0.028, 0.042)), "durata": Dato("durata del mutuo", "anni", 25, (20, 30)),
        "spese": Dato("spese per comprare (tasse, notaio, agenzia), come quota del prezzo", "%", 0.07, (0.04, 0.1)), "vendere": Dato("spese per rivenderla, come quota del prezzo", "%", 0.04, (0.02, 0.05)),
        "mantenere": Dato("manutenzione e spese da proprietario all'anno, come quota del prezzo", "%", 0.01, (0.005, 0.015)), "crescita": Dato("quanto cresce il valore della casa all'anno", "%", 0.015, (0.0, 0.03)),
        "sale": Dato("quanto sale l'affitto all'anno", "%", 0.015, (0.0, 0.03)), "rende": _RENDE}, _casa, ("comprando", "affittando")),
    "debito": Schema("usare dei soldi per chiudere o ridurre un debito o un mutuo, oppure investirli", {
        "soldi": Dato("soldi da usare", "€"), "debito": Dato("debito che resta", "€"), "tasso": Dato("tasso del debito", "%"), "anni": Dato("anni che mancano", "anni"),
        "rende": Dato("rendimento dell'investimento all'anno, prima delle tasse", "%", 0.04, (0.02, 0.06)), "tasse": Dato("tasse sul guadagno", "%", 0.26), "penale": Dato("penale per chiudere prima", "€", 0)},
        _debito, ("riducendo il debito", "investendo")),
    "risparmio": Schema("spendere oggi per spendere meno ogni mese (pannelli solari, caldaia, pompa di calore, cappotto, elettrodomestico, auto che consuma meno)", {
        "spesa": Dato("spesa di oggi, o quanto si spende in più rispetto all'altra scelta", "€"), "risparmio": Dato("quanto si risparmia al mese", "€"), "bonus": Dato("bonus e detrazioni in tutto", "€", 0),
        "bonus_in": Dato("in quanti anni torna il bonus", "anni", 10), "anni": Dato("per quanti anni si guarda", "anni", 15, (10, 20)), "mantenere": Dato("manutenzione in più all'anno", "€", 0),
        "sale": Dato("quanto sale all'anno il costo che si risparmia", "%", 0.02, (0.0, 0.05)), "vale": Dato("quanto vale ancora alla fine", "€", 0), "rende": _RENDE}, _risparmio, ("spendendoli", "tenendo i soldi")),
    "auto": Schema("comprare un'auto o prenderla a noleggio", {
        "prezzo": Dato("prezzo dell'auto", "€"), "anni": Dato("quanto la si tiene", "anni", 4), "vale": Dato("quanto vale alla fine", "€"), "spese": Dato("assicurazione, bollo e manutenzione all'anno se la si compra", "€", 1300, (1000, 1800)),
        "canone": Dato("canone del noleggio al mese", "€"), "anticipo": Dato("anticipo del noleggio", "€", 0), "rende": _RENDE}, _auto, ("comprando", "noleggiando")),
    "tassi": Schema("scegliere tra due mutui o due prestiti (fisso o variabile, tenere il proprio o cambiare banca)", {
        "debito": Dato("somma del mutuo o debito che resta", "€"), "anni": Dato("anni di rate", "anni"), "primo": Dato("tasso del primo", "%"), "secondo": Dato("tasso medio del secondo in tutti gli anni", "%"),
        "costo_primo": Dato("costi per avere il primo", "€", 0), "costo_secondo": Dato("costi per avere il secondo", "€", 0)}, _tassi, ("col primo", "col secondo")),
    "partita_iva": Schema("in Italia, lavorare con la partita IVA in regime forfettario o fare il dipendente", {
        "stipendio": Dato("stipendio di un anno da dipendente", "€"), "lordo": Dato("quello stipendio è lordo (1 se è lordo, 0 se è già netto)", "sì/no", 1), "al_giorno": Dato("quanto si fattura per ogni giorno lavorato", "€"),
        "giorni": Dato("giorni lavorati e pagati in un anno, tolti ferie, malattia e giorni senza clienti", "giorni", 180, (130, 215)), "coefficiente": Dato("coefficiente di redditività (0.78 per grafici, consulenti, programmatori e altri professionisti, 0.67 per artigiani e servizi, 0.4 per negozi, bar e ristoranti)", "%", 0.78),
        "contributi": Dato("contributi, come quota del reddito (0.2607 per i professionisti, 0.24 per artigiani e commercianti)", "%", 0.2607),
        "minimi": Dato("contributi minimi all'anno (0 per i professionisti, circa 4500 per artigiani e commercianti)", "€", 0), "imposta": Dato("imposta sostitutiva (0.05 per chi apre adesso, nei primi cinque anni; poi 0.15)", "%", 0.05, (0.05, 0.15)),
        "spese": Dato("spese all'anno (commercialista, programmi, assicurazione)", "€", 1500, (800, 3500))}, _piva, ("con la partita IVA", "da dipendente")),
    "lavoro_lontano": Schema("un lavoro pagato di più ma più lontano", {
        "aumento": Dato("quanto si prende in più al mese, netto", "€"), "km": Dato("chilometri in più al giorno, andata e ritorno", "km"), "a_km": Dato("costo per chilometro (0.2 di sola benzina, 0.35 con usura e gomme)", "€", 0.3, (0.2, 0.45)),
        "ore": Dato("ore in più al giorno in viaggio", "ore", 1, (0.5, 2)), "giorni": Dato("giorni al mese in cui si va", "giorni", 21, (12, 22))}, _lontano, ("cambiando lavoro", "tenendo quello di adesso")),
    "accumulo": Schema("quanto si ha alla fine mettendo da parte o investendo", {
        "subito": Dato("soldi messi subito", "€", 0), "al_mese": Dato("soldi messi ogni mese", "€", 0), "anni": Dato("per quanti anni", "anni"), "rende": Dato("rendimento all'anno, prima delle tasse", "%", 0.03, (0.01, 0.06)),
        "tasse": Dato("tasse sul guadagno", "%", 0.26), "inflazione": Dato("quanto salgono i prezzi all'anno", "%", 0.02, (0.01, 0.03))}, _accumulo, None),
}
_MASSIMO = {"€": 1e8, "anni": 60.0, "%": 0.95, "giorni": 366.0, "ore": 24.0, "km": 2000.0, "sì/no": 1.0}
_UNITA = {"€": "euro", "%": "in decimali", "sì/no": "1 o 0"}


def elenco() -> str:
    """Gli schemi come li legge l'AI, coi nomi dei dati e in che unita' vanno scritti."""
    return "\n".join(f"  «{nome}» {s.quando}. Dati: " + "; ".join(f"{n} ({d.cosa}, {_UNITA.get(d.unita, d.unita)}" + (f", di solito {d.solito:g}" if d.solito else "") + ")" for n, d in s.dati.items())
                     for nome, s in SCHEMI.items())


# ------------------------------------------------------------------ fare i conti

def _scritto(v: float, unita: str, valuta: str = "€") -> str:
    """«1.250 €», «3,4%», «6 anni»: come va scritto nella risposta."""
    if unita == "%":
        return f"{v * 100:.2f}".rstrip("0").rstrip(".").replace(".", ",") + "%"
    if unita == "sì/no":
        return "sì" if v else "no"
    if unita != "€":
        return f"{v:.1f}".removesuffix(".0").replace(".", ",") + f" {unita}"
    return (f"{v:.2f}".replace(".", ",") if 0 < abs(v) < 10 else f"{round(v):,}".replace(",", ".")) + f" {valuta}"


def _numero(v, unita: str) -> float | None:
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, str):
        v = re.sub(r"[^\d.,-]", "", v)
        if "," in v or re.fullmatch(r"-?[1-9]\d{0,2}(?:\.\d{3})+", v):  # «1.360» e «1.360,50», come si scrive in italiano
            v = v.replace(".", "").replace(",", ".")
        try:
            v = float(v)
        except ValueError:
            return None
    if not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    if unita == "%" and abs(v) >= 0.95:
        v /= 100  # 3.4 al posto di 0.034
    return float(v) if (-0.2 if unita == "%" else 0) <= v <= _MASSIMO[unita] else None


def _leggi(schema: Schema, dati: dict) -> tuple[dict, dict, dict, list[str]]:
    """(valori, minimo e massimo, da dove vengono, quelli che mancano)."""
    valori, incerti, origine, mancano = {}, {}, {}, []
    for nome, d in schema.dati.items():
        x = dati.get(nome)
        x = x if isinstance(x, list) else [x]
        v = _numero(x[0], d.unita)
        if v is None or (d.solito is None and v <= 0):
            if d.solito is None:
                mancano.append(f"{nome} ({d.cosa})")
                continue
            valori[nome], origine[nome] = float(d.solito), "stima di massima"
            if d.fra:
                incerti[nome] = d.fra
            continue
        valori[nome], origine[nome] = v, " ".join(str(x[1]).split())[:160] if len(x) > 1 and x[1] else ""
        fra = [_numero(y, d.unita) for y in x[2:4]]
        if len(fra) == 2 and None not in fra and fra[0] <= v <= fra[1] and fra[0] < fra[1]:
            incerti[nome] = (fra[0], fra[1])
    return valori, incerti, origine, mancano


def fai(d: dict) -> tuple[str, str]:
    """(i conti, pronti per chi scrive la risposta; che cosa manca per farli). Due testi vuoti: non e' una domanda di questi schemi."""
    schema = SCHEMI.get(str(d.get("schema") or "").strip().lower())
    if not schema or not isinstance(d.get("dati"), dict):
        return "", ""
    valori, incerti, origine, mancano = _leggi(schema, {str(k).strip().lower(): v for k, v in d["dati"].items()})
    if mancano:
        return "", "; ".join(mancano)
    valuta = str(d.get("valuta") or "€").strip()[:4] or "€"
    try:
        righe, prima, seconda = schema.conto(valori)
    except (ZeroDivisionError, OverflowError, ValueError) as exc:
        return "", f"con questi dati il conto non torna ({type(exc).__name__})"
    testo = [f"I CONTI, già fatti ({schema.quando}).", "I dati usati:"]
    for nome, dato in schema.dati.items():
        testo.append(f"- {_corto(dato)}: {_scritto(valori[nome], dato.unita, valuta)}" + (f" ({origine[nome]})" if origine[nome] else ""))
    testo += ["I risultati:", *(f"- {cosa}: {_scritto(v, unita, valuta)}" for cosa, v, unita in righe)]
    if not schema.strade:
        return "\n".join(testo), ""
    a, b, fine = *schema.strade, f"dopo {_scritto(valori['anni'], 'anni')}" if "anni" in valori else "in un anno" if schema.conto is _piva else "al mese"
    if schema.conto is _tassi:
        testo += [f"- costa in tutto {a}: {_scritto(-prima, '€', valuta)}", f"- costa in tutto {b}: {_scritto(-seconda, '€', valuta)}"]
    else:
        testo += [f"- in mano {fine} {a}: {_scritto(prima, '€', valuta)}", f"- in mano {fine} {b}: {_scritto(seconda, '€', valuta)}"]
    testo.append(f"- LA DIFFERENZA: {_a_favore(prima - seconda, a, b, valuta)}" + (
        ". È poca cosa: in pratica è pari, decidono gli altri motivi (rischio, libertà, tranquillità)" if abs(prima - seconda) < 0.03 * max(abs(prima), abs(seconda)) else "") + ".")
    prove = _prove(schema, valori, incerti, a, b, valuta)
    if prove:
        testo += ["Se un dato cambia e gli altri no, dal più importante:", *prove]
    return "\n".join(testo), ""


def _corto(dato: Dato) -> str:
    return re.sub(r" \([^)]*\)", "", dato.cosa)  # le spiegazioni servono a chi mette i dati, non a chi scrive la risposta


def _a_favore(differenza: float, a: str, b: str, valuta: str) -> str:
    return f"{a if differenza >= 0 else b} restano {_scritto(abs(differenza), '€', valuta)} in più"


def _prove(schema: Schema, valori: dict, incerti: dict, a: str, b: str, valuta: str) -> list[str]:
    """Il minimo e il massimo dei dati incerti, e il punto in cui conviene l'altra strada (cercato anche un po' oltre)."""
    def differenza(nome: str, v: float) -> float:
        _, x, y = schema.conto({**valori, nome: v})
        return x - y
    fuori = []
    for nome, (basso, alto) in incerti.items():
        dato = schema.dati[nome]
        try:
            sotto, sopra = differenza(nome, basso), differenza(nome, alto)
            if abs(sopra - sotto) < 1:
                continue  # non cambia niente
            riga = f"- {_corto(dato)}: con {_scritto(basso, dato.unita, valuta)} {_a_favore(sotto, a, b, valuta)}, con {_scritto(alto, dato.unita, valuta)} {_a_favore(sopra, a, b, valuta)}"
            largo = (max(-0.05, basso - 0.03), alto + 0.05) if dato.unita == "%" else (basso * 0.5, alto * 1.8)
            for (da, fino), come in (((basso, alto), "LA RISPOSTA SI RIBALTA a"), (largo, "si ribalterebbe solo a")):
                if differenza(nome, da) * differenza(nome, fino) < 0:
                    riga += f"; {come} {_scritto(_dove_cambia(lambda v, n=nome: differenza(n, v), da, fino), dato.unita, valuta)}"
                    break
            fuori.append((abs(sopra - sotto), riga))
        except (ZeroDivisionError, OverflowError, ValueError):
            continue
    return [riga for _, riga in sorted(fuori, reverse=True)[:5]]


def _dove_cambia(f: Callable[[float], float], da: float, fino: float) -> float:
    segno = f(da)
    for _ in range(40):
        meta = (da + fino) / 2
        da, fino = (meta, fino) if f(meta) * segno > 0 else (da, meta)
    return da
