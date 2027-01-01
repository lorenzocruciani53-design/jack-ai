"""Conti di tutti i giorni in una riga: il conto diviso con la mancia, tre per due, lo sconto che e' stato fatto, la rata, l'inflazione, la benzina, la proporzione, i secoli, le ore di lavoro (1/1/2027).

Come formule_svelte: la frase deve essere tutta li'. Un numero o una parola in piu' e risponde l'AI, che ha comunque i conti accanto."""
from __future__ import annotations

import math
import re
from datetime import date

from .conti_detti import cifre, scritto
from .conti_piccoli import romano
from .formule_svelte import _N, _num, _soldi
from .schemi_conti import netto_dipendente

_E = r"(?: ?(?:€|euro))?"
_S = rf"(?:€ ?)?{_N}{_E}"
_QUANTO = r"(?:,? (?:quanto|quant[oie]) (?:pago|paghiamo|spendo|fa|viene|è|a testa|ciascuno|l'uno|sono|costa|resta|ottengo|ho|pago l'uno|viene l'uno|viene a testa|paga ciascuno|paghiamo a testa|a persona))*"


def _diviso(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:divid(?:i|ere|o|imi)? |dividiamo )?(?:il |un )?(?:conto )?(?:di |da )?{_S} (?:in|per|tra|fra) (\d{{1,2}})(?: persone| amici)?(?:,? (?:con|più|e|con il|col|con la)(?: il)?(?: (\d{{1,2}}) ?%)?(?: di)? mancia(?: (?:del |al |di )?(\d{{1,2}}) ?%)?)?{_QUANTO}", t):
        tot, n, p = _num(m[1]), int(m[2]), m[3] or m[4]
        if n < 2 or "mancia" in t.lower() and not p or not p and not re.search(r"(?i)conto", t):
            return ""
        if not p:
            return f"**{_soldi(math.ceil(tot / n * 100 - 1e-6) / 100)} a testa**" + (f", arrotondato in su: in {n} fanno {_soldi(math.ceil(tot / n * 100 - 1e-6) / 100 * n)}." if abs(tot / n * 100 - round(tot / n * 100)) > 1e-6 else ".")
        intero = tot * (1 + int(p) / 100)
        return f"**{_soldi(intero / n)} a testa**: {_soldi(tot)} più il {p}% di mancia ({_soldi(intero - tot)}) fa {_soldi(intero)}, diviso {n}."
    return ""


def _offerte(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:se (?:compro|prendo) |offerta |promozione |con (?:il |l'offerta )?|prendi |compri )?(\d|tre|due|quattro) ?(?:x|per|paghi|e (?:ne )?pag[hi]+i?|pago) ?(\d)(?: (?:a|con|da|su))?(?: (?:prezzo|pezzi|un prezzo))?(?: (?:a|da|di))? {_S}(?: l'uno| ciascuno| al pezzo| cadauno)?{_QUANTO}", t):
        a, b, p = int({"tre": 3, "due": 2, "quattro": 4}.get(m[1].lower(), m[1])), int(m[2]), _num(m[3])
        if not (1 <= b < a <= 6) or not re.search(r"(?i)paghi|pago|offerta|promozione|\dx\d", t):
            return ""
        return f"**{_soldi(p * b / a)} l'uno**: per {a} paghi {_soldi(p * b)} invece di {_soldi(p * a)}, uno sconto del {scritto(round((1 - b / a) * 100, 1))}%."
    if m := re.fullmatch(rf"(?i)(?:lo )?scont[oi] (?:del(?:l')? ?)?{_N} ?% (?:e|più|\+) (?:poi )?(?:un altro |un ulteriore |del(?:l')? ?|il |l')?{_N} ?% (?:su|di|a) {_S}{_QUANTO}", t):
        a, b, p = _num(m[1]), _num(m[2]), _num(m[3])
        fine = p * (1 - a / 100) * (1 - b / 100)
        return f"**{_soldi(fine)}**: prima {_soldi(p * (1 - a / 100))}, poi il {scritto(b)}% su questo. In tutto è uno sconto del **{scritto(round((1 - (1 - a / 100) * (1 - b / 100)) * 100, 2))}%**, non del {scritto(a + b)}%." if a < 100 and b < 100 and p else ""
    che = r"(?:,? (?:che|quanto è (?:lo|il|di)?|di quanto è|quant'è (?:lo|il)?) ?(?:sconto|percentuale|ribasso|aumento|rincaro)(?: (?:è|c'è|ho avuto|hanno fatto|in percentuale))*| in percentuale| quant[oi] (?:per cento|%)(?: (?:è|sono))?)?"
    if m := re.fullmatch(rf"(?i)(?:prezzo scontato |scontat[oa] |pagat[oa] |costa |costava )?(?:a )?{_S} (?:da|invece di|anziché) {_S}{che}|(?:sconto|ribasso|rincaro|aumento|passa|passat[oa]|salit[oa]|sces[oa]|aumentat[oa])(?: (?:il prezzo|di prezzo))? da {_S} a {_S}{che}", t):
        if not re.search(r"(?i)scont|ribass|rincar|aument|passa|salit|sces|percent|%", t):
            return ""
        dopo, prima = (_num(m[1]), _num(m[2])) if m[1] else (_num(m[4]), _num(m[3]))
        if not prima or dopo == prima or re.search(r"(?i)scont|ribass|sces", t) and dopo > prima or re.search(r"(?i)rincar|aument|salit", t) and dopo < prima:
            return ""
        v = (dopo - prima) / prima * 100
        return f"{'Aumento' if v > 0 else 'Sconto'} del **{scritto(round(abs(v), 1))}%**: {_soldi(abs(dopo - prima))} su {_soldi(prima)}."
    return ""


def _nel_tempo(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:rata )?(?:(?:di un |del |un )?(?:mutuo|prestito|finanziamento) )(?:di |da )?{_S}(?: (?:in|per|a|di|su))? (\d{{1,2}}) anni(?: (?:al|a|con|tasso|con tasso(?: del)?|tasso del))? {_N} ?%(?: fisso)?(?:,? (?:che |quanto è la |qual è la |quant'è la )?rata(?: (?:pago|viene|è|mensile|al mese))*)?", t):
        c, n, i = _num(m[1]), int(m[2]) * 12, _num(m[3]) / 1200
        if not (500 <= c <= 5_000_000 and 0 < n <= 480 and 0 < i < .025):
            return ""
        r = c * i / (1 - (1 + i) ** -n)
        return f"Circa **{_soldi(round(r))} al mese** per {m[2]} anni, a tasso fisso. In tutto restituisci circa {_soldi(round(r * n / 100) * 100)}: {_soldi(round((r * n - c) / 100) * 100)} sono interessi. Le spese della banca sono a parte."
    if m := re.fullmatch(rf"(?i)(?:in )?(?:quant[oi] (?:anni|tempo) )?(?:(?:ci metto a |ci vogliono per |per )?raddoppi(?:o|are|ano) (?:i soldi|il capitale|i risparmi|un capitale|i miei soldi))(?: (?:al|con (?:il|un)|a)(?: tasso (?:del)?)?)? {_N} ?%(?: (?:in )?quant[oi] (?:anni|tempo)(?: ci (?:vogliono|metto))?)?", t):
        p = _num(m[1])
        return f"In circa **{scritto(round(math.log(2) / math.log(1 + p / 100), 1))} anni**, lasciando dentro gli interessi. A mente: 72 diviso {scritto(p)}." if 0 < p <= 100 else ""
    if m := re.fullmatch(rf"(?i)(?:(?:quanto (?:varranno|valgono) |con )?(?:l')?inflazione (?:al |del )?{_N} ?%,? (?:quanto (?:varranno|valgono) )?{_S} (?:tra|fra|in|dopo) (\d{{1,2}}) anni)(?: (?:quanto (?:varranno|valgono)))?", t):
        p, c, n = _num(m[1]), _num(m[2]), int(m[3])
        return f"Fra {n} anni {_soldi(c)} compreranno quello che oggi compri con **{_soldi(round(c / (1 + p / 100) ** n))}**, se l'inflazione resta al {scritto(p)}% ogni anno."
    if m := re.fullmatch(rf"(?i)(?:stipendio |ral )?(?:di )?{_S} (?:lordi|lordo|netti|netto)(?: (?:all'anno|annui|l'anno))? (?:quanto (?:fa|è|sono|fanno|prendo) )?(?:al mese )?(?:(?:lordi?|netti?) )?(?:al mese )?(?:in|su|con|per) (\d\d) mensilità(?:,? quanto (?:è|fa|sono|prendo)(?: al mese)?)?", t):
        n = int(m[2])
        return f"**{_soldi(_num(m[1]) / n)} {'lordi' if 'lord' in t.lower() else 'netti'} al mese**: {_soldi(_num(m[1]))} diviso {n} mensilità." if 12 <= n <= 16 and _num(m[1]) >= 3000 else ""
    if m := re.fullmatch(rf"(?i)(?:affitto |abbonamento |rata |spendo |pago )?(?:di |da )?{_S} (?:al mese|mensili),? (?:quanto (?:è|fa|fanno|sono|spendo|pago) )?(?:quanto )?(?:in|per) (\d{{1,2}}) (anni|mesi)(?: quanto (?:è|fa|fanno|sono))?", t):
        n = int(m[2]) * (12 if m[3].lower() == "anni" else 1)
        return f"**{_soldi(_num(m[1]) * n)}**: {_soldi(_num(m[1]))} per {n} mesi." if re.search(r"(?i)quant|affitto|abbonamento|rata|spendo|pago", t) else ""
    return ""


def _strada(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:(?:con )?(?:benzina |diesel |gasolio |gpl |metano )?(?:€ ?)?{_N} ?(?:€|euro)(?: di (?:benzina|diesel|gasolio|gpl))? a (?:€ ?)?{_N}(?: ?(?:€|euro))?(?: al litro)?,? quanti litri (?:sono|faccio|metto|prendo)?|quanti litri (?:sono|faccio|metto|prendo|ci faccio) con (?:€ ?)?{_N} ?(?:€|euro)(?: di (?:benzina|diesel|gasolio|gpl))? a (?:€ ?)?{_N}(?: ?(?:€|euro))?(?: al litro)?)", t + (" " if t.lower().endswith("litri") else "")):
        s, p = (_num(m[1]), _num(m[2])) if m[1] else (_num(m[3]), _num(m[4]))
        return f"Circa **{scritto(round(s / p, 1))} litri**: {_soldi(s)} diviso {scritto(p, 3)} € al litro." if .3 <= p <= 4 else ""
    if m := re.fullmatch(rf"(?i)(?:(?:(?:quanti )?litri (?:al|per|ogni|ai) (?:100|cento)(?: km)? (?:con|se (?:faccio|ho fatto|consumo))|consumo (?:medio )?(?:con|di)) {_N} litri (?:per|ogni|in|e|ho fatto) {_N} (?:km|chilometri)|(?:con )?{_N} litri (?:per|e|ho fatto|faccio) {_N} (?:km|chilometri),? (?:(?:quanti )?litri (?:al|per|ogni|ai) (?:100|cento)(?: km)?|(?:che|quanto è il) consumo|quanto consum[oa]))", t):
        x, km = (_num(m[1]), _num(m[2])) if m[1] else (_num(m[3]), _num(m[4]))
        return f"**{scritto(round(x / km * 100, 1))} litri ogni 100 km**, cioè {scritto(round(km / x, 1))} km con un litro." if 0 < x / km < 1 else ""
    if m := re.fullmatch(rf"(?i)(?:quant[iao] (?:strada |km |chilometri |autonomia )(?:faccio |ho )?(?:con )?|autonomia (?:con )?|(?:con )(?=.*quanti km)){_N} litri (?:a|se (?:faccio|consumo|fa)|con|,)? ?{_N} (?:litri )?(?:per|ogni|ai|al|ogni) (?:100|cento)(?: km)?(?: quanti km (?:faccio)?)?", t):
        x, c = _num(m[1]), _num(m[2])
        return f"Circa **{scritto(round(x / c * 100))} km**: {scritto(x)} litri diviso {scritto(c)}, per 100." if 1 < c < 60 else ""
    return ""


def _proporzioni(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:(?:regola del (?:3|tre)|proporzione|risolvi(?: la proporzione)?|trova (?:la )?x):? )?{_N} ?(?:sta a|:) ?{_N} ?(?:come|=|::) ?{_N} ?(?:sta a|:) ?(?:x|\?|quanto)", t):
        a, b, c = _num(m[1]), _num(m[2]), _num(m[3])
        x = b * c / a
        return f"x = {'circa ' if abs(x - round(x, 4)) > 1e-9 else ''}**{scritto(round(x, 4))}**: {scritto(b)} per {scritto(c)}, diviso {scritto(a)}."
    if m := re.fullmatch(r"(?i)(?:se )?(\d{1,3}) (operai|persone|muratori|imbianchini|rubinetti|macchine|operaie|lavoratori) (?:(?:ci mettono|impiegano|finiscono(?: il lavoro)? in|in|fanno (?:un|il) lavoro in) )?(\d{1,4}) (giorni|ore|minuti),? (?:e )?(\d{1,3})(?: \2)? (?:in )?quant[iae] \4(?: (?:ci mettono|impiegano|servono|ci vogliono))?", t):
        a, g, b = int(m[1]), int(m[3]), int(m[5])
        x = a * g / b if b else 0
        return f"{'Circa ' if abs(x - round(x, 1)) > 1e-9 else ''}**{scritto(round(x, 1))} {m[4].lower()}**: il lavoro è {a} × {g} = {a * g}, diviso {b}. Meno sono e più ci mettono, se lavorano tutti allo stesso ritmo." if b else ""
    return ""


def _secoli(t: str, oggi: date) -> str:
    if re.fullmatch(r"(?i)(?:in )?che secolo (?:siamo|è(?: questo)?)(?: adesso| ora)?", t):
        return "Siamo nel **XXI secolo**, cominciato il 1° gennaio 2001."
    cento = "duecento trecento quattrocento cinquecento seicento settecento ottocento novecento".split()
    if m := re.fullmatch(rf"(?i)(?:(?:il |'|l')?({'|'.join(cento)}) (?:di |in )?che secolo è|(?:in )?che secolo è (?:il |l')?({'|'.join(cento)}))", t):
        k = cento.index((m[1] or m[2]).lower())
        return f"È il **{romano(13 + k)} secolo**, dal {1201 + 100 * k} al {1300 + 100 * k}."
    if m := re.fullmatch(r"(?i)(?:(?:di |in |a )?che secolo (?:è|sta|appartiene|cade) (?:il |l'anno )?|secolo (?:del |dell'anno )(?:il )?|(?:il |nel )?(?=\d+ (?:di |in |a )?che secolo))(\d{3,4})(?: (?:di |in |a )?che secolo (?:è|sta|appartiene))?", t):
        a = int(m[1])
        n = (a + 99) // 100
        return f"Il {a} è nel **{romano(n)} secolo**" + (", il Novecento." if n == 20 else ", l'Ottocento." if n == 19 else f", il {('Duecento', 'Trecento', 'Quattrocento', 'Cinquecento', 'Seicento', 'Settecento')[n - 13]}." if 13 <= n <= 18 else ".") + (f" È il suo ultimo anno: il secolo dopo comincia dal {a + 1}." if a % 100 == 0 else "") if a < 2101 else ""
    if m := re.fullmatch(r"(?i)(?:(?:che anni (?:sono|comprende)|quando (?:è|inizia)) )?(?:il )?([xvi]{1,5})°? secolo(?: (?:che anni (?:sono|comprende)|da che anno a che anno|anni|quando (?:è|inizia)))?", t):
        n, prec = 0, 0
        for c in reversed(m[1].upper()):
            v = {"I": 1, "V": 5, "X": 10}[c]
            n, prec = n - v if v < prec else n + v, max(prec, v)
        return f"Dal **{(n - 1) * 100 + 1} al {n * 100}**." if re.search(r"(?i)ann[io]|quando", t) and 1 <= n <= 21 and romano(n) == m[1].upper() else ""
    if m := re.fullmatch(r"(?i)(?:quanti anni (?:sono passati|sono trascorsi|passano) dal |quanti anni fa (?:era|è stato) (?:il )?)(\d{4})(?: a oggi| ad oggi)?", t):
        return f"**{oggi.year - int(m[1])} anni**, contando da un anno all'altro." if 0 < oggi.year - int(m[1]) < 2000 else ""
    return ""


_ORA = r"(?:le |l'|la )?(\d{1,2}|una|mezzogiorno|mezzanotte)(?:[:.](\d{2})| e (mezz[ao]|un quarto|tre quarti|\d{1,2}))?"


def _min(h: str, m: str | None, e: str | None) -> int | None:
    o = {"una": 1, "mezzogiorno": 12, "mezzanotte": 0}.get(h.lower())
    o = int(h) if o is None else o
    x = int(m) if m else {"": 0, "mezzo": 30, "mezza": 30, "un quarto": 15, "tre quarti": 45}.get((e or "").lower())
    x = int(e) if x is None else x
    return o * 60 + x if o <= 24 and x < 60 else None


def _detto(n: int) -> str:
    h, m = divmod(n, 60)
    return " e ".join(x for x in (f"{h} or{'a' if h == 1 else 'e'}" if h else "", f"{m} minut{'o' if m == 1 else 'i'}" if m else "") if x) or "0 minuti"


def _orari(t: str) -> str:
    da = r"(?:dalle |dall'|da |parto alle |parto all'|partenza (?:alle |ore )?|entro alle |inizio alle |comincio alle )"
    a = r",? ?(?:e )?(?:alle |all'|a |arrivo alle |arrivo all'|arrivo (?:ore )?|esco alle |finisco alle |fino alle |stacco alle )"
    if m := re.fullmatch(rf"(?i)(?:(?:un )?turno |orario |lavoro |viaggio )?{da}{_ORA}{a}{_ORA}(?:,? (?:con|meno|e|senza) (?:(mezz'ora|un'ora|un quarto d'ora|\d{{1,2}} minuti|\d ore|un'ora e mezza) (?:di |per la |per il )?(?:pausa|pranzo)(?: pranzo)?))?(?:,? (?:quant[oe] (?:ci ho messo|ci metto|tempo|ore(?: (?:sono|lavoro|faccio|di lavoro|ho lavorato))?|è durato|dura|è)|durata))?", t):
        uno, due = _min(m[1], m[2], m[3]), _min(m[4], m[5], m[6])
        if uno is None or due is None or uno == due or not re.search(r"(?i)quant|durata|turno|pausa", t):
            return ""
        x = (m[7] or "").lower()
        pausa = {"": 0, "mezz'ora": 30, "un'ora": 60, "un quarto d'ora": 15, "un'ora e mezza": 90}.get(x)
        pausa = int(x.split()[0]) * (60 if "ore" in x else 1) if pausa is None else pausa
        n = (due - uno) % 1440
        if pausa >= n:
            return ""
        return f"**{_detto(n - pausa)}**" + (f", tolta la pausa: dall'inizio alla fine sono {_detto(n)}." if pausa else (": finisce il giorno dopo." if due < uno else "."))
    if m := re.fullmatch(rf"(?i)(?:se )?(?:mi (?:sveglio|alzo)|devo (?:svegliarmi|alzarmi)|sveglia) (?:alle |all'){_ORA},? (?:a che ora (?:devo |vado a |dovrei )?(?:dormire|andare a (?:dormire|letto)|addormentarmi|letto))(?: per (?:dormire |fare )?(\d{{1,2}})(?: e (mezz[ao]))? ore(?: di sonno)?)?", t):
        alza = _min(m[1], m[2], m[3])
        if alza is None:
            return ""
        ore = int(m[4]) * 60 + (30 if m[5] else 0) if m[4] else 480
        q = (alza - ore) % 1440
        return f"Alle **{q // 60:02d}:{q % 60:02d}** devi dormire, per fare {_detto(ore)} di sonno. Mettiti a letto un quarto d'ora prima."
    if m := re.fullmatch(r"(?i)(?:quanto (?:fa|fanno) )?(\d{1,2}) or[ae](?: e (mezz[ao]|un quarto|\d{1,2})(?: minuti)?)? (?:per|al giorno per|x) (\d{1,3}) (giorni|volte|settimane|persone)", t):
        uno = _min(m[1], None, m[2]) if int(m[1]) <= 24 else None
        if uno is None:
            return ""
        n = uno * int(m[3])
        return f"**{_detto(n)}**" + (f", cioè {scritto(round(n / 60, 2))} ore." if n % 60 else ".")
    return ""


_BUSTA = frozenset("se guadagno prendo ho uno una stipendio di da lordo lorda lordi lorde netto netta netti ral quanto quanti quanta sono fanno fa è al allo alla il lo la a in mese mensile mensili anno annuo annui annua annuale all l per con su euro € viene vengono resta restano mi calcola calcolo calcolare qual quale quant che serve ci vuole devo avere chiedere prendere guadagnare busta paga corrisponde corrispondono equivale equivalgono passare dipendente".split())


def _al_mese(quando: str | None, v: float) -> bool:
    return v < 6000 and not (quando or "").startswith("ann")


def _busta(t: str, oggi: date) -> str:
    """«30.000 lordi quanti netti?», «che RAL per 1.800 netti al mese?»: un dipendente privato senza figli a carico. Le regole sono dell'anno: dopo il 2027 si rifanno."""
    if oggi.year != 2027:
        return ""
    come = "È per un dipendente privato senza figli a carico, con circa il 2% di addizionali di Regione e Comune: da un Comune all'altro cambia di qualche decina di euro."
    numeri = re.findall(_N, t)
    resto = re.findall(r"[a-zà-ù€]+", re.sub(_N, " ", t.lower()))
    if len(numeri) != 1 or set(resto) - _BUSTA or re.search(r"[%:;/]", t) or not re.search(r"(?i)\bnett[oaie]\b", t) or not re.search(r"(?i)\b(?:lord[oaie]|ral)\b", t):
        return ""
    v, q = _num(numeri[0]), next((x for x in resto if x in ("mese", "mensile", "mensili", "anno", "annuo", "annui", "annua", "annuale")), None)
    dopo = re.search(rf"{_N}{_E}((?: [a-zà-ù']+){{0,4}})", t)[2].lower()
    dal_netto = re.match(r" (?:(?:euro|al|mese|di|stipendio) )*nett[oaie]\b", dopo) and not re.search(rf"(?i)\b(?:ral|lord[oaie])(?: (?:di|da))? (?:€ ?)?{_N}", t)
    if dal_netto:
        anno = v * 13 if _al_mese(q, v) else v
        if not 7000 <= anno <= 90000:
            return ""
        giu, su = 5000.0, 250000.0
        for _ in range(60):
            mezzo = (giu + su) / 2
            giu, su = (mezzo, su) if netto_dipendente(mezzo) < anno else (giu, mezzo)
        ral = round(su, -2)
        return f"Circa **{_soldi(ral)} lordi all'anno**, in 13 mensilità: il netto viene {_soldi(round(netto_dipendente(ral) / 13))} al mese. {come}"
    mese = _al_mese(q, v) and not (re.search(r"(?i)\bral\b", t) and v >= 6000)   # «28000 ral, netto mensile»
    ral = v * 13 if mese else v
    if not 8000 <= ral <= 200000:
        return ""
    n = netto_dipendente(ral)
    return f"Circa **{_soldi(round(n / 13))} netti al mese** per 13 mensilità, {_soldi(round(n))} in un anno" + (f" (con 14 sarebbero {_soldi(round(n / 14))} al mese)." if not mese else f": ho contato {_soldi(ral)} lordi all'anno.") + f" {come}"


def risposta(testo, oggi: date) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 150 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    try:
        if detto := _secoli(t, oggi):   # mai sulla frase coi numeri in cifre: «il Quattrocento» non e' l'anno 400
            return detto
        if detto := _busta(t, oggi) or _busta(cifre(t), oggi):
            return detto
        for frase in dict.fromkeys((t, cifre(t))):
            for prova in (_diviso, _offerte, _nel_tempo, _strada, _proporzioni, _orari):
                if detto := prova(frase):
                    return detto
    except (ValueError, OverflowError, ZeroDivisionError, KeyError):
        pass
    return ""
