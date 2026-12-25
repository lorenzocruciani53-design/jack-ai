"""Il consigliere dell'attivita' (25/12/2026): solo per chi ne e' il padrone (soci e titolare), mai per i dipendenti.

- IDEE: «come faccio a guadagnare di più?». Il programma guarda fatture, preventivi, entrate, uscite, listino e trattative e segna
  dove si perdono soldi; sul web si cercano i concorrenti e di che cosa si lamentano i loro clienti.
- ACQUISTI: «vorrei un'auto da 25.000 euro, anticipo 5.000, 48 rate al 6%». Rata, interessi, quanto pesa ogni mese sull'attivita',
  tasse: i conti li fa il programma, l'AI li spiega e da' il parere.
- DA PAGARE: multe, tasse, bollette. Quanto, entro quando, lo sconto che scade. Jack prepara e ricorda; pagare lo fa la persona.

Sul web non escono mai nomi di clienti ne' cifre dell'azienda: le ricerche le scrive il programma, col solo mestiere e il comune."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import team, team_catalogo, team_conti, team_fatture, team_schede

_ACQUISTO = re.compile(r"\b(?:vorrei|voglio|vogliamo|vorremmo|pensavo di|pensiamo di|penso di|stavo pensando di|sto pensando di|devo|dobbiamo|mi conviene|ci conviene|conviene|posso permettermi(?: di)?|possiamo permetterci(?: di)?|ha senso|valutiamo|"
                       r"posso|possiamo|e il momento di|meglio)\b.{0,25}\b(?:comprar\w*|prender\w*|acquistar\w*|cambiar\w*|noleggiar\w*|finanziar\w*|investir\w*|permetter\w*|assum\w*|aprir\w*)\b|\bpermetterci (?:un|una|altr\w+)\b|\bvale la pena (?:comprar|prender|aprir|assum|cambiar)\w*|\b(?:sto|stiamo) valutando (?:un|una|di)\b|\bposso permettermi\b|\bpossiamo permetterci\b|\b(?:mi|ci) posso permettere\b")
_BENI = re.compile(r"\b(?:auto|automobile|autovettura|macchina|macchinari\w*|furgon\w+|camion\w*|moto|scooter|mezzo|veicol\w+|attrezzatur\w+|capannon\w+|local[ei]|negozio|forno|frigo\w*|computer|gestionale|insegna|arred\w+|tornio|muletto|"
                   r"escavator\w+|trattor\w+|stampante|vetrin\w+|mutuo|prestito|finanziamento|leasing|pannelli|fotovoltaico|bancone|impianto nuovo|dipendent[ei]|ragazz[oa]|operai[oa]|apprendist[ae]|commess[oa]|camerier[ei]|collaborator[ei]|second[oa] (?:sede|punto vendita|negozio|locale))\b")
_ARRIVATA = re.compile(r"\barrivat\w+|\bpres[oa]\b|\bricevut\w+|\bdevo\b|\bdobbiamo\b|\babbiamo\b|\bho\b|\bsegna\w*|\baggiung\w+|\bc'e\b|\bhanno (?:fatto|mandato|dato)|\bnostr\w+|\bmi[ae]\b|\bmio\b|\bcosa c'e da pagare")
_PAGARE = re.compile(r"\bmult[ae]\b|\bverbal[ei]\b|\bf24\b|\bcartell[ae] (?:esattorial\w+|di pagamento|dell'agenzia)|\bbollett[ae]\b|\bavvis[oi] (?:di pagamento|bonari\w+|pagopa)|\bpagopa\b|\bimu\b|\btari\b|\bcontributi\b|\binps\b|\binail\b|\bacconto (?:irpef|ires|iva|irap)|"
                     r"\brata (?:del|della) (?:mutuo|leasing|finanziamento)|\bda pagare\b|\bdobbiamo pagare\b|\bdevo pagare\b|\bcosa (?:c'e|abbiamo|ho) da pagare\b")
_IDEE = re.compile(r"\bide[ae]\b|\b(?:aument|migliorar|far crescere|cresc|alzar)\w*\b.{0,40}\b(?:fatturat\w*|incass\w*|guadagn\w*|vendite|clienti|clientela|attivit\w*|aziend\w*|negozi\w*|ristorant\w*|margin\w*|affari)\b|\b(?:guadagnare|fatturare|incassare|vendere) di piu\b|\b(?:alzare|aumentare|abbassare|ritoccare) (?:i|gli|le) (?:prezzi|tariffe)\b(?!.*\d)|\bpiu (?:clienti|lavoro|incassi|vendite|soldi)\b|"
                   r"\bconsigli\w*\b.{0,40}\b(?:attivit|aziend|ditt|negozi|local|lavor|fatturat|spes|cost|clienti)\w*|\bcome (?:posso|possiamo|faccio a|facciamo a) (?:migliorar|cresc|risparmi)\w*|\bdove (?:posso risparmiare|possiamo risparmiare|perdo|perdiamo|sto perdendo|stiamo perdendo|posso tagliare|possiamo tagliare|spendo|spendiamo)\b|"
                   r"\bcosa (?:posso|possiamo|potrei|potremmo) (?:migliorar|tagliar|far\w* di piu|offrir|vendere)\w*|\bnuovi servizi\b|\btagliare (?:i costi|le spese)\b")
_CONCORRENTI = re.compile(r"\bconcorren\w+|\bcompetitor\w*|\b(?:gli altri|le altre) (?:\w+ )?(?:della zona|in zona|del settore|fanno|offrono|non hanno|hanno)|\bcosa (?:manca|non c'e) (?:in zona|sul mercato|agli altri|qui in giro)|\bmi distinguo\b|\b(?:fanno|offrono|hanno) gli altri che (?:io|noi)\b|\bdistinguer(?:ci|mi)\b")
_ANDAMENTO = re.compile(r"\b(?:i )?(?:nostri |miei )?conti (?:sono|tornano|vanno) (?:giusti|bene|a posto|precisi|corretti|sbagliati)\b|\b(?:i )?conti tornano\b|\bcontrolla(?:mi)? i (?:nostri |miei )?conti\b|\bmanca qualcosa nei conti\b|\bfidar\w* (?:di|dei) (?:questi |nostri |miei )?conti\b|"
                        r"\bcome (?:va|vanno|sta andando|stanno andando|procede)\b.{0,20}\b(?:attivita|azienda|ditta|negozio|locale|ristorante|bar|officina|studio|societa|affari|conti|vendite|lavoro|incassi)\b|\bcome (?:stiamo andando|siamo messi|andiamo)\b|\b(?:sto|stiamo) (?:guadagnando|perdendo)\b|"
                        r"\bquanto (?:mi|ci) (?:resta|rimane|avanza)\b|\banalisi\b.{0,20}\b(?:attivita|azienda|ditta|conti|spese)\b|\bentrate e (?:le )?uscite\b|\bbilancio\b(?!.{0,20}\b(?:stato|italia\w*|comune|europe\w*|regione)\b)|\bquanto (?:ho|abbiamo) (?:guadagnat|fatturat|incassat|spes)\w*|\bquanto (?:guadagno|guadagniamo|spendo|spendiamo|incasso|incassiamo|fatturo|fatturiamo)\b|\butile\b|\bin perdita\b|\bspend(?:iamo|o|endo) (?:troppo|di piu|tanto)\b|\bdove (?:\w+ )?(?:spend|van|finisc)\w+\b.{0,20}(?:sold|troppo|di piu)\w*|\bspese (?:piu alte|troppo alte|maggiori)|\bassumer\w*")
_GIUSTI = re.compile(r"^(?!.*\bquanto\b).*(?:\bconti (?:sono|tornano|vanno) (?:giusti|bene|a posto|precisi|corretti|sbagliati)\b|\bconti tornano\b|\bcontrolla(?:mi)? i\b|\bmanca qualcosa nei conti\b|\bfidar\w* )")
# Non parla dell'attivita': il regalo per la moglie, l'idea per una poesia.
_ALTRO = re.compile(r"\bregal\w+|\bcompleann\w+|\bpoesi\w+|\bracconto\b|\bcena\b|\bviaggi\w*|\bvacanz\w+|\btatuaggi\w*|\bricett\w+|\bcompit[oi]\b|\bper (?:mia|mio) (?:moglie|marito|figli\w|madre|padre|mamma|papa|nipot\w|fidanzat\w)|\bdi casa mia\b|\bcasa nuova\b|\bazioni\b|\bbitcoin\b|\bcripto\w*|\betf\b")


def puo(t: dict | None, username: str) -> bool:
    """Soci e titolare. Gli amministratori mandano avanti il lavoro ma non sono i padroni; i dipendenti mai."""
    return bool(t) and team.attivo(t) and team.ruolo(t, username) in ("socio", "titolare")


@dataclass
class Consiglio:
    testo: str = ""
    cerca: list[str] = field(default_factory=list)   # ricerche da fare sul web, senza niente di privato
    che: set[str] = field(default_factory=set)


def _n(x) -> str:
    """12345.6 -> 12.345,60"""
    s = f"{float(x):,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return s[:-3] if s.endswith(",00") else s


def che_chiede(piatta: str) -> set[str]:
    if _ALTRO.search(piatta):
        return set()
    che = {nome for nome, r in (("pagare", _PAGARE), ("idee", _IDEE), ("concorrenti", _CONCORRENTI), ("andamento", _ANDAMENTO)) if r.search(piatta)}
    if _ACQUISTO.search(piatta) and (_BENI.search(piatta) or any(x >= 300 for x, _ in euro_detti(piatta))):
        che.add("acquisto")
    if "pagare" in che and not _ARRIVATA.search(piatta):   # «quanto costa una multa per divieto di sosta?» e' una curiosita'
        che.discard("pagare")
    return che


# ------------------------------------------------------------------------------------------ i numeri scritti nella domanda
_EURO = re.compile(r"(?:€|euro)?\s*(\d{1,3}(?:[.\s]\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s*(mila|k\b|milion[ei])?\s*(€|euro|eur\b)?")


def _numero(cifra: str, mila: str | None) -> float:
    c = re.sub(r"[.\s](?=\d{3}(?:\D|$))", "", cifra).replace(",", ".")
    return float(c) * (1_000_000 if mila and mila.startswith("mil") and mila != "mila" else 1000 if mila else 1)


def euro_detti(piatta: str) -> list[tuple[float, int]]:
    """Gli importi in euro con la posizione: servono «euro», «€» o «mila» (se no 48 rate e 2026 sembrano soldi)."""
    uscita = []
    for m in _EURO.finditer(piatta):
        prima = piatta[max(0, m.start() - 2):m.start(1)]
        if m[2] or m[3] or "€" in prima or re.fullmatch(r"\d{1,3}(?:[.\s]\d{3})+", m[1]):
            uscita.append((_numero(m[1], m[2]), m.start(1)))
    return uscita


def leggi_acquisto(piatta: str) -> dict:
    """prezzo, anticipo, mesi, tasso, rata, permuta, spese al mese: quello che c'e' scritto nella domanda."""
    a: dict = {}
    for valore, dove in euro_detti(piatta):
        prima, dopo = piatta[max(0, dove - 32):dove], piatta[dove:dove + 45]
        vicino = re.split(r"[,;.]\s|\be\b", prima)[-1]
        if re.search(r"anticip|accont|subito", vicino) or re.match(r"[\d.,\s]*+(?:mila|k)?\s*+(?:€|euro)?\s*+(?:di |d'|in )?(?:anticip|accont|subito)", dopo):
            a["anticipo"] = valore
        elif re.search(r"permut|ritir|valutat|valutano", vicino):
            a["permuta"] = valore
        elif re.search(r"maxi ?rata|riscatt|finale", vicino):
            a["finale"] = valore
        elif re.search(r"rat[ae]|canone|al mese", vicino) or re.match(r"[\d.,\s]*+(?:mila|k)?\s*+(?:€|euro)?\s*+(?:al mese|mensil|di rata|di canone)", dopo):
            a["rata"] = valore
        elif re.search(r"in cassa|in banca|sul conto", vicino + dopo[:30]):
            a["cassa"] = valore
        elif "prezzo" not in a:
            a["prezzo"] = valore
    if m := re.search(r"\b(\d{1,3})\s*(?:rate|mesi|mensilita)\b", piatta):
        a["mesi"] = int(m[1])
    elif m := re.search(r"\bin (\d{1,2}) anni\b|\bper (\d{1,2}) anni\b", piatta):
        a["mesi"] = 12 * int(m[1] or m[2])
    if m := re.search(r"(?:tasso|tan|taeg|interess\w*|al)\s*(?:del|al|di|fisso|e)?\s*(\d{1,2}(?:[.,]\d{1,2})?)\s*(?:%|per ?cento)", piatta):
        a["tasso"] = float(m[1].replace(",", "."))
    a["iva_esclusa"] = bool(re.search(r"\+ ?iva|piu iva|iva esclusa|senza iva", piatta))
    return a


def rata(capitale: float, tasso_annuo: float, mesi: int, finale: float = 0) -> float:
    """La rata di un prestito a rate uguali (con un'eventuale maxirata finale)."""
    i = tasso_annuo / 1200
    if not i:
        return (capitale - finale) / mesi
    return (capitale - finale / (1 + i) ** mesi) * i / (1 - (1 + i) ** -mesi)


# ------------------------------------------------------------------------------------------ come va l'attivita'
def _mese(d: date, indietro: int) -> date:
    m = d.year * 12 + d.month - 1 - indietro
    return date(m // 12, m % 12 + 1, 1)


def entrato(m: dict) -> float:
    """Quello che e' entrato nel mese: le entrate scritte, o fatture incassate piu' chiusure di cassa. Il maggiore dei due: sommarli conterebbe due volte gli stessi soldi."""
    return max(m["entrate"], m["incassato"] + m.get("cassa", 0))


def chiusure(t: dict) -> list[dict]:
    if "incassi" not in t["moduli"]:
        return []
    return [{"data": str(v.get("data") or "")[:10], "tutto": sum(v.get(k) or 0 for k in ("contanti", "carte", "altro"))} for r in team_schede._leggi(t["id"], "incassi", "giorni")["righe"] if (v := r["valori"])]


def numeri(t: dict, username: str, oggi: date) -> dict:
    """I numeri dell'attivita', solo quelli misurati. «margine»: entrate meno uscite al mese, None se le uscite non sono segnate."""
    regime = t.get("azienda", {}).get("regime", "ordinario")
    n: dict = {"regime": regime, "mesi": [], "margine": None}
    documenti = team_fatture._leggi(t["id"])["documenti"]
    mov = []
    if "conti" in t["moduli"]:
        mov = [r["valori"] for r in team_schede.elenca(username, "conti", "movimenti", limite=team_schede.MAX_RIGHE, tetto=team_schede.MAX_RIGHE)["righe"] if r["valori"].get("importo")]
    cassa = chiusure(t)
    for k in range(6):
        dal, al = _mese(oggi, k), _mese(oggi, k - 1) - timedelta(days=1)
        p = team_fatture.numeri_del_periodo(t, dal, min(al, oggi))
        suoi = [v for v in mov if dal.isoformat() <= str(v.get("data") or "")[:10] <= al.isoformat()]
        entrate, uscite = (sum(v["importo"] for v in suoi if v.get("verso") == x) for x in ("Entrata", "Uscita"))
        n["mesi"].append({"mese": dal, "fatturato": p["fatturato"], "incassato": p["incassato"], "entrate": entrate, "uscite": uscite, "ci_sono": bool(suoi),
                          "cassa": round(sum(x["tutto"] for x in cassa if dal.isoformat() <= x["data"] <= al.isoformat()), 2)})
    # il mese in corso e' a meta': la media si fa su quelli interi, se ci sono
    interi = [m for m in n["mesi"][1:] if m["ci_sono"]] or [m for m in n["mesi"][:1] if m["ci_sono"]]
    interi = [m for m in interi if m["uscite"]] or interi   # un mese senza nessuna spesa scritta alzerebbe la media: non e' un mese buono, e' un mese a meta'
    if interi and any(m["uscite"] for m in interi):
        n["margine"] = sum(entrato(m) - m["uscite"] for m in interi) / len(interi)
        n["su_mesi"] = len(interi)
        n["uscite_mese"] = sum(m["uscite"] for m in interi) / len(interi)
    # Spese fisse e persone si sanno: se le uscite scritte sono meno, manca qualcosa e vale il conto piu' prudente.
    n["previste"] = attese = team_conti.previste(t, oggi)
    con_soldi = [m for m in n["mesi"][1:] if m["entrate"] or m["incassato"] or m["cassa"]]
    if attese["tutto"] and (interi or con_soldi) and attese["tutto"] > n.get("uscite_mese", 0) * 1.05:
        su = interi if n["margine"] is not None else con_soldi or interi
        n["margine"], n["su_mesi"], n["prudente"] = sum(entrato(m) for m in su) / len(su) - attese["tutto"], len(su), True
    n["precisione"] = team_conti.controlla(t, n["mesi"], oggi)
    # Al mese, sugli stessi mesi della media: col totale di tre mesi un'AI faceva «il 10% in meno, 1.530 € al mese» (erano 510, 25/12/2026).
    voci: dict[str, float] = {}
    mesi_buoni = {m["mese"].isoformat()[:7] for m in interi}
    for v in mov:
        if v.get("verso") == "Uscita" and str(v.get("data") or "")[:7] in mesi_buoni:
            c = str(v.get("categoria") or v.get("descrizione") or "altro").strip().lower()
            voci[c] = voci.get(c, 0) + v["importo"]
    n["voci"] = [(k, round(x / len(interi), 2)) for k, x in sorted(voci.items(), key=lambda x: -x[1])[:6]]
    per_cliente: dict[str, float] = {}
    scadute, resta, aperti, vecchi = 0.0, 0.0, [], []
    for d in documenti:
        s, tot = team_fatture.stato_attuale(d, regime), team_fatture.totali(d, regime)
        if d["tipo"] == "fattura" and s not in ("bozza", "storico", "stornata", "scartata"):
            c = d.get("cliente", {}).get("nome", "")
            per_cliente[c] = per_cliente.get(c, 0) + tot["imponibile"]
            resta += tot["resta"]
            scadute += tot["resta"] if s == "scaduta" else 0
        if d["tipo"] == "preventivo" and s not in ("accettato", "fatturato", "rifiutato"):
            aperti.append(tot["totale"])
            if (oggi - date.fromisoformat((d.get("data") or oggi.isoformat())[:10])).days >= 14:
                vecchi.append(f"{d.get('cliente', {}).get('nome', '')} {_n(tot['totale'])} €")
    preventivi = [d for d in documenti if d["tipo"] == "preventivo"]
    n |= {"resta": resta, "scadute": scadute, "clienti": sorted(per_cliente.items(), key=lambda x: -x[1]), "aperti": aperti, "vecchi": vecchi,
          "preventivi": len(preventivi), "accettati": len([d for d in preventivi if d["stato"] in ("accettato", "fatturato")])}
    n["da_pagare"] = da_pagare(t, username)
    return n


def da_pagare(t: dict, username: str) -> list[dict]:
    if "da_pagare" not in t["moduli"]:
        return []
    righe = team_schede.elenca(username, "da_pagare", "voci", limite=500, tetto=500)["righe"]
    return sorted((r["valori"] for r in righe if not r["valori"].get("pagato")), key=lambda v: v.get("scadenza") or "9999")


def andamento(n: dict, oggi: date) -> str:
    from .team_accanto import _MESI
    righe = []
    for m in n["mesi"]:
        if m["fatturato"] or m["incassato"] or m["ci_sono"] or m.get("cassa"):
            pezzi = []
            if m.get("cassa"):
                pezzi.append(f"chiusure di cassa {_n(m['cassa'])} €")
            if m["ci_sono"]:
                dentro = entrato(m) if m.get("cassa") else m["entrate"]
                resta = dentro - m["uscite"]
                pezzi.append(f"entrate {_n(dentro)} €, uscite {_n(m['uscite'])} €, {'sono rimasti' if resta >= 0 else 'sono mancati'} {_n(abs(resta))} €")
            # senza i Conti lo zero delle fatture e' un dato; coi Conti confonde («incassi zero» quando ne sono entrati 9.000)
            if m["fatturato"] or m["incassato"] or not m["ci_sono"] and not m.get("cassa"):
                pezzi.append(f"fatture emesse {_n(m['fatturato'])} € senza IVA, incassato da quelle fatture {_n(m['incassato'])} €")
            righe.append(f"- {_MESI[m['mese'].month - 1]} {m['mese'].year}" + (" (fin qui)" if m["mese"] == _mese(oggi, 0) else "") + ": " + "; ".join(pezzi))
    testo = "COME VA L'ATTIVITÀ, numeri misurati negli ultimi sei mesi:\n" + "\n".join(righe or ["- ancora nessuna fattura e nessun movimento"])
    if n["margine"] is not None:
        testo += f"\n- quello che resta in media ogni mese (entrate meno uscite, su {n['su_mesi']} mesi): {_n(n['margine'])} €"
    else:
        testo += "\n- le USCITE non sono segnate (Team › Conti): non si sa quanto resta ogni mese. Dillo, e chiedi quanto esce di solito al mese."
    if n.get("prudente"):
        testo += f". Le uscite scritte sono meno delle spese fisse e delle persone ({_n(n['previste']['tutto'])} € al mese): qui si sono contate quelle, e mancano comunque le altre spese"
    if n["previste"]["tutto"]:
        testo += f"\n- ogni mese escono di sicuro {_n(n['previste']['tutto'])} €: spese fisse {_n(n['previste']['fissi'])} €, persone {_n(n['previste']['persone'])} €"
    if n["margine"] is not None and n["regime"] != "forfettario":
        testo += "\n- attenzione: sono soldi entrati e usciti, con l'IVA dentro. NON è l'utile: una parte andrà in IVA e tasse"
    if n["voci"]:
        testo += "\n- dove vanno i soldi (se chiede dove si spende troppo si parte da qui, dalla voce più grossa), in media OGNI MESE: " + ", ".join(f"{c} {_n(x)} € al mese" for c, x in n["voci"])
    testo += f"\n- ancora da incassare {_n(n['resta'])} €, di cui già scaduti {_n(n['scadute'])} €"
    if n["da_pagare"]:
        testo += f"\n- da pagare {_n(sum(v.get('importo') or 0 for v in n['da_pagare']))} € in {len(n['da_pagare'])} voci"
    return testo


def bilanci(t: dict) -> str:
    righe = sorted((r["valori"] for r in team_conti._righe(t, "bilanci")), key=lambda v: -(v.get("anno") or 0))[:3]
    if not righe:
        return ""
    nomi = {c["id"]: c["nome"] for c in team_schede.definizione("conti", "bilanci")["campi"]}
    return "BILANCI SCRITTI NEI CONTI:\n" + "\n".join(f"- {int(v.get('anno') or 0)}: " + ", ".join(f"{nomi[k]} {_n(x)} €" for k, x in v.items() if isinstance(x, (int, float)) and k != "anno")
                                                      + (f"; utile {_n(100 * v['utile'] / v['ricavi'])}% dei ricavi" if v.get("ricavi") and v.get("utile") is not None else "") for v in righe)


def segnali(t: dict, username: str, n: dict) -> list[str]:
    """Dove si perdono o si possono fare soldi, visto dal programma nei dati: le idee partono da qui."""
    s = []
    if n["scadute"]:
        s.append(f"soldi già guadagnati e non arrivati: {_n(n['scadute'])} € di fatture scadute. È la cosa più svelta: un sollecito")
    if n["vecchi"]:
        s.append(f"{len(n['vecchi'])} preventivi senza risposta da più di due settimane, da richiamare: " + ", ".join(n["vecchi"][:5]))
    if n["preventivi"] >= 5:
        s.append(f"preventivi accettati: {n['accettati']} su {n['preventivi']} ({round(100 * n['accettati'] / n['preventivi'])}%)")
    totale = sum(x for _, x in n["clienti"])
    if totale and len(n["clienti"]) > 1 and n["clienti"][0][1] / totale >= 0.4:
        s.append(f"un cliente solo ({n['clienti'][0][0]}) fa il {round(100 * n['clienti'][0][1] / totale)}% del fatturato: se se ne va è un problema, servono altri clienti")
    if n["margine"] is not None and n["margine"] < 0:
        s.append(f"esce più di quello che entra: {_n(-n['margine'])} € al mese")
    if n["voci"] and (tot := n.get("uscite_mese")) and n["voci"][0][1] / tot >= 0.35 and len(n["voci"]) > 1:
        s.append(f"la spesa più grossa è «{n['voci'][0][0]}», {round(100 * n['voci'][0][1] / tot)}% delle uscite ({_n(n['voci'][0][1])} € al mese): è la prima da ricontrattare. Pagarla il 10% in meno vuol dire {_n(n['voci'][0][1] * 0.1)} € al mese, {_n(n['voci'][0][1] * 1.2)} € in un anno")
    leggi = lambda m, sch: team_schede.elenca(username, m, sch, limite=2000, tetto=2000)["righe"] if m in t["moduli"] else []  # noqa: E731
    bassi = [v for r in leggi("listino", "prezzi") if (v := r["valori"]).get("vendita") and v.get("acquisto") is not None and (v["vendita"] - v["acquisto"]) / v["vendita"] < 0.2]
    if bassi:
        s.append(f"{len(bassi)} articoli con meno del 20% di guadagno: " + ", ".join(f"{v.get('descrizione')} (compri a {_n(v['acquisto'])}, vendi a {_n(v['vendita'])} €)" for v in bassi[:5]))
    piatti = [v for r in leggi("food_cost", next(iter(team_catalogo.MODULI["food_cost"]["schede"]))) if (v := r["valori"]).get("prezzo") and v.get("costo")]
    if cari := [v for v in piatti if v["costo"] / v["prezzo"] > 0.35]:
        s.append("piatti dove gli ingredienti costano più del 35% del prezzo: " + ", ".join(f"{v.get('piatto') or v.get('nome') or v.get('descrizione')} ({round(100 * v['costo'] / v['prezzo'])}%)" for v in cari[:5]))
    aperte = [r["valori"] for r in leggi("vendite", next(iter(team_catalogo.MODULI["vendite"]["schede"]))) if str(r["valori"].get("fase") or "").lower() not in ("vinta", "persa")]
    if aperte:
        s.append(f"{len(aperte)} trattative ancora aperte per {_n(sum(v.get('valore') or 0 for v in aperte))} €")
    da_fatturare = [r["valori"] for r in leggi("rapportini", "rapportini") if r["valori"].get("da_fatturare")]
    if da_fatturare:
        s.append(f"{len(da_fatturare)} interventi già fatti e non ancora fatturati ({_n(sum(v.get('ore') or 0 for v in da_fatturare))} ore)")
    return s


# ------------------------------------------------------------------------------------------ comprare qualcosa
_AUTO = re.compile(r"\bauto(?:mobile|vettura)?\b|\bmacchina\b(?! (?:da|per|del) )|\bsuv\b|\bberlina\b|\butilitaria\b")
_TASSO_DI_PROVA = 7.0


def acquisto(a: dict, piatta: str, n: dict) -> str:
    if not a.get("prezzo") and not a.get("rata"):
        return ("ACQUISTO: non ha detto il prezzo. Chiedi prezzo, anticipo, numero di rate e tasso (o il canone, se è un noleggio; o quanto costa al mese, se è una persona da assumere), in una domanda sola; intanto di' quanto può spendere al mese"
                + (f": con {_n(n['margine'])} € che restano in media ogni mese, una rata tranquilla sta sotto i {_n(max(0, n['margine']) * 0.2)} €." if n["margine"] is not None and n["margine"] > 0 else "."))
    righe, prezzo = [], a.get("prezzo") or 0
    lordo = prezzo * 1.22 if a["iva_esclusa"] else prezzo
    rate = []   # (mesi, tasso, rata, ipotesi)
    if prezzo:
        righe.append(f"- prezzo {_n(prezzo)} €" + (f" più IVA = {_n(lordo)} € da pagare" if a["iva_esclusa"] else " (preso come IVA compresa: se è più IVA cambia)"))
        capitale = lordo - (a.get("anticipo") or 0) - (a.get("permuta") or 0)
        if a.get("anticipo") or a.get("permuta"):
            righe.append(f"- anticipo {_n(a.get('anticipo') or 0)} €" + (f", permuta {_n(a['permuta'])} €" if a.get("permuta") else "") + f": restano da finanziare {_n(capitale)} €")
        if a.get("rata") and a.get("mesi"):
            tutto = a["rata"] * a["mesi"] + (a.get("finale") or 0)
            righe.append(f"- {a['mesi']} rate da {_n(a['rata'])} € = {_n(tutto)} €" + (f" con la maxirata finale di {_n(a['finale'])} €" if a.get("finale") else "") + f": {_n(tutto - capitale)} € in più del prezzo, sono gli interessi e le spese")
            rate.append((a["mesi"], None, a["rata"], False))
        elif capitale > 0:
            ipotesi = a.get("tasso") is None
            tasso = _TASSO_DI_PROVA if ipotesi else a["tasso"]
            for mesi in [a["mesi"]] if a.get("mesi") else (36, 48, 60):
                r = rata(capitale, tasso, mesi, a.get("finale") or 0)
                righe.append(f"- a rate, {mesi} mesi al {_n(tasso)}%" + (" (tasso di prova: serve quello vero del preventivo)" if ipotesi else "") + f": rata {_n(round(r, 2))} €, interessi {_n(round(r * mesi + (a.get('finale') or 0) - capitale, 2))} € in tutto")
                rate.append((mesi, tasso, r, ipotesi))
    else:
        righe.append(f"- canone o rata di {_n(a['rata'])} € al mese" + (f" per {a['mesi']} mesi = {_n(a['rata'] * a['mesi'])} € in tutto" if a.get("mesi") else ""))
        rate.append((a.get("mesi"), None, a["rata"], False))
    m = n["margine"]
    if m is not None and rate:
        _, _, r, _ = rate[len(rate) // 2]
        if m <= 0:
            righe.append(f"- PARERE DEI NUMERI: adesso ogni mese escono {_n(-m)} € più di quelli che entrano. Una spesa nuova così non si regge: prima va sistemato quello")
        else:
            peso = 100 * r / m
            giudizio = "ci sta" if peso <= 20 else "è al limite: ci sta solo se i mesi restano così" if peso <= 35 else "è pesante: un mese storto basta a mettere in difficoltà"
            righe.append(f"- PARERE DEI NUMERI: restano in media {_n(m)} € al mese; una rata di {_n(round(r, 2))} € si prende il {round(peso)}% di quello che resta → {giudizio}. Dopo la rata resterebbero {_n(round(m - r, 2))} € al mese")
            if prezzo:
                righe.append(f"- pagata tutta subito si mangia {_n(round(lordo / m, 1))} mesi di quello che resta")
    elif rate:
        righe.append("- le uscite dell'attività non sono segnate: NON si può dire se se la può permettere. Chiedi quanto resta di solito ogni mese, tolte le spese, e quanto c'è sul conto")
    if re.search(r"\bassum\w*|\bdipendent[ei]\b", piatta):
        righe.append("- una persona assunta costa ben più dello stipendio che prende: ci sono contributi, INAIL, tredicesima e TFR. Il costo vero lo dà il consulente del lavoro: chiederlo prima di decidere, il conto qui sopra è il minimo")
    if a.get("cassa"):
        subito = lordo if not rate or not a.get("mesi") else a.get("anticipo") or 0
        righe.append(f"- sul conto ha {_n(a['cassa'])} €: dopo {'averla pagata tutta' if subito == lordo else 'l’anticipo'} ne restano {_n(a['cassa'] - subito)}")
    if n["scadute"]:
        righe.append(f"- ha {_n(n['scadute'])} € di fatture scadute da incassare: recuperarle prima" + (" coprirebbe l'anticipo" if a.get("anticipo") and n["scadute"] >= a["anticipo"] else " abbassa quanto finanziare"))
    if n["da_pagare"]:
        righe.append(f"- ha già {_n(sum(v.get('importo') or 0 for v in n['da_pagare']))} € di altre cose da pagare")
    if n["regime"] == "forfettario":
        righe.append("- tasse: in regime forfettario né il costo né l'IVA si scaricano, quindi il costo vero è quello pieno")
    elif _AUTO.search(piatta) and prezzo:
        netto = lordo / 1.22
        righe.append(f"- tasse, auto non usata solo per lavoro: di solito si recupera il 40% dell'IVA ({_n(round((lordo - netto) * 0.4, 2))} €) e si scarica il 20% del costo, contato al massimo su 18.075,99 € "
                     f"(qui {_n(round(min(netto, 18075.99) * 0.2, 2))} € in tutto, in più anni). Agenti di commercio: 80%. Un furgone o un mezzo usato solo per lavoro si scarica molto di più. Da confermare col commercialista")
    elif prezzo:
        righe.append("- tasse: un bene usato solo per l'attività di solito si scarica in più anni e l'IVA si recupera; possono esserci agevolazioni. Da confermare col commercialista")
    if _AUTO.search(piatta) or re.search(r"\bfurgon|\bcamion|\bmoto\b|\bmezzo\b", piatta):
        righe.append("- non sono contati assicurazione, bollo, carburante, gomme e manutenzione: chiedi un preventivo dell'assicurazione prima di firmare")
    return ("ACQUISTO, conti già fatti dal programma:\n" + "\n".join(righe) + "\nDai un parere chiaro (conviene, conviene se, meglio aspettare) e il perché coi numeri qui sopra; confronta la strada più prudente (usato, noleggio, rata più bassa, "
            "aspettare gli incassi) e chiudi con la prima cosa da fare. Decide lui: non compri e non firmi niente.")


# ------------------------------------------------------------------------------------------ multe, tasse, bollette
def multa(piatta: str, oggi: date) -> str:
    """Le date di una multa, dalla notifica: le conta il programma."""
    giorno, nota = oggi, "contando da oggi: se è arrivata un altro giorno le date cambiano, chiedi quando"
    if re.search(r"\bieri\b", piatta):
        giorno, nota = oggi - timedelta(days=1), "arrivata ieri"
    elif m := re.search(r"\b(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?\b", piatta):
        try:
            anno = int(m[3]) + (2000 if m[3] and len(m[3]) == 2 else 0) if m[3] else oggi.year
            letta = date(anno, int(m[2]), int(m[1]))
            letta = letta if m[3] or letta <= oggi else letta.replace(year=anno - 1)
            if timedelta(0) <= oggi - letta <= timedelta(days=400):
                giorno, nota = letta, f"arrivata il {letta.strftime('%d/%m/%Y')}"
        except ValueError:
            pass
    elif re.search(r"\boggi\b", piatta):
        nota = "arrivata oggi"
    importi = euro_detti(piatta)
    cinque, sessanta, trenta = (giorno + timedelta(days=g) for g in (5, 60, 30))
    d = lambda x: f"{x.strftime('%d/%m/%Y')} (codice {x.isoformat()})" + (" GIÀ PASSATO" if x < oggi else "")  # noqa: E731
    ridotta = f": {_n(round(importi[0][0] * 0.7, 2))} € invece di {_n(importi[0][0])} € (più le spese di notifica, che non si scontano)" if importi else ""
    return (f"MULTA del codice della strada, {nota}:\n- entro il {d(cinque)}: 30% in meno{ridotta}. Non vale se è prevista la sospensione della patente o la confisca\n- entro il {d(sessanta)}: si paga l'importo normale; dopo aumenta\n"
            f"- ricorso: al giudice di pace entro il {d(trenta)}, al prefetto entro il {d(sessanta)}; chi paga rinuncia al ricorso\n- se chi guidava non è segnato nel verbale e ci sono punti da togliere, un'azienda deve comunicarlo entro 60 giorni\n"
            f"- quando la segni: scadenza {sessanta.isoformat()}, sconto_entro {cinque.isoformat()}, importo quello pieno" + (f", importo_ridotto {round(importi[0][0] * 0.7, 2)}" if importi else "") + "\n"
            "Le date giuste sono quelle scritte sul verbale: chiedi di controllarle. Se non è una multa stradale queste date non valgono.")


def pagamenti(voci: list[dict], oggi: date) -> str:
    from .team_accanto import _giorno
    if not voci:
        return "DA PAGARE: non c'è niente segnato."
    return f"DA PAGARE, in tutto {_n(sum(v.get('importo') or 0 for v in voci))} €:\n" + "\n".join(
        f"- {v.get('cosa')}: {_n(v['importo']) + ' €' if v.get('importo') else 'importo da scrivere'}, " + (f"scadenza {_giorno(v['scadenza'], oggi, True)}" if v.get("scadenza") else "senza scadenza")
        + (f", con lo sconto {_n(v['importo_ridotto'])} € entro {_giorno(v['sconto_entro'], oggi, True)}" if v.get("importo_ridotto") and v.get("sconto_entro") and v["sconto_entro"] >= oggi.isoformat() else "") for v in voci[:15])


# ------------------------------------------------------------------------------------------ tutto insieme
_COME_IDEE = ("Dai 3-5 idee concrete per QUESTA attività, in ordine di quanto rendono e di quanto costa provarle. Prima quelle che nascono dai suoi numeri qui sopra, poi quelle nate dal web: cosa ai concorrenti manca, o fanno male (le lamentele nelle "
              "recensioni), e che lui potrebbe offrire. Per ognuna: cosa fare, perché (il numero o la fonte), il primo passo da fare questa settimana. Una stima di guadagno solo se il conto parte dai suoi numeri, e dillo. Niente consigli buoni per tutti come "
              "«sii presente sui social». Una lamentela dei clienti degli altri si dice solo se è scritta nelle pagine lette, con la fonte: mai a intuito. Se nelle pagine lette non c'è niente della sua zona dillo. Chiudi offrendoti di preparare la prima (per esempio la mail da mandare).")


_COME_CONCORRENTI = ("Ha chiesto dei CONCORRENTI: rispondi di loro, non delle sue fatture. Dalle pagine trovate sul web: chi c'è (i nomi, i servizi, gli orari, i prezzi e i voti che si leggono, anche solo nelle anteprime), che cosa manca o che cosa fanno male (le lamentele dei clienti), con la fonte. Poi 3 idee concrete che lui può offrire e gli altri no, "
                     "ognuna col primo passo da fare questa settimana. Quello che è vero per il settore in generale e non per la sua zona dillo così; se della zona non si è trovato niente dillo in una frase. Se nelle pagine le lamentele non si leggono dillo e chiedi di incollare qui le recensioni di due o tre concorrenti: poi le confronti tu. Niente nomi o lamentele inventati.")


def ricerche(t: dict, che: set[str], piatta: str = "") -> list[str]:
    """Le ricerche sul web: solo mestiere e comune. Mai nomi di clienti, cifre o parole della domanda."""
    mestiere = {"altro": "piccola impresa"}.get(t["settore"]) or team_catalogo.SETTORI.get(t["settore"], {}).get("nome", "piccola impresa").lower()
    comune = " ".join(re.findall(r"[^\W\d_]+", str(t.get("azienda", {}).get("comune") or "")))[:40]
    uscita = []
    if "concorrenti" in che or "idee" in che:
        uscita.append(f"{mestiere} {comune} recensioni".replace("  ", " "))
    if "concorrenti" in che:
        uscita.append(f"{mestiere} {comune} servizi orari prezzi".replace("  ", " "))
    elif "idee" in che:
        uscita.append(f"{mestiere} idee nuovi servizi per aumentare clienti e fatturato")
    return uscita


def consiglia(t: dict | None, username: str, piatta: str, oggi: date) -> Consiglio:
    """La nota per il padrone dell'attivita', o niente."""
    if not puo(t, username) or not (che := che_chiede(piatta)):
        return Consiglio()
    pezzi, n = [], numeri(t, username, oggi)
    if che == {"andamento"} and _GIUSTI.search(piatta):   # vuole sapere solo se tornano: coi numeri dell'attivita' intorno parlava d'altro
        return Consiglio(team_conti.a_parole(n["precisione"]) + "\nHa chiesto se i conti sono giusti: la prima frase dice sì o no, poi una riga per ogni cosa trovata qui sopra, con quello che deve fare per sistemarla. "
                         "Nient'altro: niente consigli sull'attività. La pagina Team › Conti mostra le righe da sistemare.", [], che)
    if "acquisto" in che:
        pezzi.append(acquisto(leggi_acquisto(piatta), piatta, n))
    if "pagare" in che:
        if re.search(r"\bmult[ae]\b|\bverbal[ei]\b", piatta) and not re.search(r"\bche mult|\bquali mult|\bquante mult", piatta):
            pezzi.append(multa(piatta, oggi))
        pezzi.append(pagamenti(n["da_pagare"], oggi))
        pezzi.append("DA PAGARE (scheda da_pagare.voci: c'è, si può scrivere subito). Una cosa nuova da pagare si segna SUBITO lì e non nei conti, dove va solo quando è pagata: strumento team_schede con azione aggiungi, modulo da_pagare, scheda voci, "
                     "valori {cosa, tipo (Multa, Tassa, Bolletta, Fornitore, Rata, Altro), importo, scadenza, sconto_entro, importo_ridotto, a_chi, codice}: solo quelli che si sanno (bastano cosa e importo: gli altri non si chiedono prima di scrivere), le date in forma 2026-12-31. Così l'app avvisa in tempo. "
                     "Poi di' che cosa serve per pagarla (codice avviso, IBAN, dove si paga). Il pagamento lo fa lui: non dire mai di aver pagato.")
    altri = che == {"concorrenti"} or che == {"concorrenti", "idee"} and not re.search(r"\bfatturat|\bguadagn|\bincass", piatta)   # vuole sapere degli altri, non dei suoi conti
    if che & {"idee", "concorrenti", "andamento", "acquisto"} and not altri:
        pezzi.append(andamento(n, oggi))
        if b := bilanci(t):
            pezzi.append(b)
        pezzi.append(team_conti.a_parole(n["precisione"]))
    if che & {"idee", "concorrenti", "andamento"} and not altri:
        if s := segnali(t, username, n):
            pezzi.append("QUELLO CHE SI VEDE NEI SUOI NUMERI:\n" + "\n".join(f"- {x}" for x in s))
    if che & {"idee", "concorrenti"}:
        a = t.get("azienda", {})
        chi = f"L'ATTIVITÀ: {team_catalogo.SETTORI.get(t['settore'], {}).get('nome', '')}" + (f", {a['comune']}" if a.get("comune") else "") + f", {len(t['membri'])} persone. {t.get('descrizione') or ''}"
        chi = chi.strip() + ("" if a.get("comune") else "\nIl comune non è scritto nel Team: chiedilo, così cerchi nella sua zona (si salva in Impostazioni › Dati dell'azienda).")
        pezzi = [chi, *pezzi, _COME_CONCORRENTI if altri else _COME_IDEE]
    if {"andamento", "idee"} <= che and n["margine"] is not None:   # «come va e dove posso guadagnare?»: partiva con le idee e non diceva come va
        pezzi.append(f"Ha chiesto anche come va: la prima frase è quella, con quanto resta in media al mese ({_n(n['margine'])} €). Poi le idee.")
    return Consiglio("\n".join(pezzi), ricerche(t, che), che)
