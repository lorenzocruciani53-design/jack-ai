"""«Quanti grammi è una tazza di farina?», «pasta per 4 persone», «200 statico quanto è in ventilato?»: le misure di cucina e di casa (1/1/2027).

I numeri sono quelli delle schede del manuale (manuale_dati/cucina.json e casa.json), controllate sulle fonti: se cambiano li', cambiano anche qui (tests/test_cucina.py li confronta).
Ogni domanda va capita per intero: con una parola in piu' («di riso venere», «per un celiaco») si tace e risponde l'AI."""
from __future__ import annotations

import re

from .conti_detti import scritto

# grammi: cucchiaio raso, colmo, cucchiaino raso, colmo
_A_CUCCHIAI = {"farina": (7, 15, 4, 7), "zucchero": (9, 16, 5, 10), "riso": (10, 17, 0, 0), "parmigiano": (7, 10, 0, 0), "cacao": (5, 9, 0, 0), "miele": (14, 22, 0, 0), "olio": (9, 0, 0, 0), "sale fino": (14, 0, 7, 0), "sale grosso": (13, 0, 0, 0)}
_A_CUP = {"farina": 120, "zucchero": 200, "zucchero a velo": 113, "zucchero di canna": 213, "burro": 226, "riso": 200, "cacao": 84, "gocce di cioccolato": 170}
_LITRO = {"acqua": 1000, "latte": 1030, "olio": 915, "olio d'oliva": 915, "olio di oliva": 915, "olio di semi": 920, "miele": 1420, "benzina": 745, "gasolio": 835, "vino": 990}   # grammi per litro
_ALTRI_NOMI = {"farina 00": "farina", "farina bianca": "farina", "zucchero semolato": "zucchero", "zucchero bianco": "zucchero", "sale": "sale fino", "parmigiano grattugiato": "parmigiano", "cacao amaro": "cacao", "cacao in polvere": "cacao", "olio d'oliva": "olio", "olio di oliva": "olio", "olio di semi": "olio", "olio extravergine": "olio", "diesel": "gasolio"}
_N = r"(\d{1,4}(?:[.,]\d{1,2})?|una?|mezz[oa]|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici)"
_PAROLE = {"un": 1, "una": 1, "mezzo": .5, "mezza": .5, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "dodici": 12}
_PERSONE = r"(?:per|in) " + _N + r"(?: (?:persone|ospiti|adulti|porzioni))?|(?:a testa|a persona|per persona|a porzione|per una persona|per uno|a cranio|ciascuno)"
_PESA = r"quant[oi]? (?:grammi )?(?:sono|è|e'|pesa|pesano|ci sono in|c'è in|ci stanno in|in|fa|fanno|corrispondono a|corrisponde a|contiene|contengono)"


def _num(x: str) -> float:
    return _PAROLE.get(x.lower()) or float(x.replace(",", "."))


def _peso(g: float) -> str:
    return f"{scritto(round(g / 1000, 2))} kg" if g >= 1000 else f"{round(g)} g"


def _cosa(x: str) -> str:
    x = x.lower().strip()
    return _ALTRI_NOMI.get(x, x)


def _di(cosa: str) -> str:
    return ("d'" if cosa[0] in "aeiou" else "di ") + cosa


def _misure(t: str) -> str:
    """Cucchiai, cucchiaini, tazze e bicchieri in grammi, e i grammi in cucchiai."""
    if m := re.fullmatch(rf"(?i)({_N} (?:cucchiai(?:o|ni|no)?|tazz[ae]|bicchier[ei])(?: (?:ras[oi]|colm[oi]))? (?:di |d')[a-zà-ù' 0]{{3,24}}?),? quant[oi](?: grammi)? (?:sono|è|pesa|pesano|fa|fanno)", t):   # «un cucchiaio di zucchero quanti grammi sono»
        t = f"quanti grammi sono {m[1]}"
    if m := re.fullmatch(rf"(?i)(?:(?:convert\w+|trasform\w+|quanto (?:sono|fanno)) )?({_N} (?:cucchiai(?:o|ni|no)?|tazz[ae]|bicchier[ei])(?: (?:ras[oi]|colm[oi]))? (?:di |d')[a-zà-ù' 0]{{3,24}}?) in grammi", t):   # «converti 3 cucchiai di farina in grammi»
        t = f"quanti grammi sono {m[1]}"
    if m := re.fullmatch(rf"(?i)(?:{_PESA}|(?:a )?quanti grammi (?:sono|è|in|pesa|ci sono in)) {_N} (cucchiai(?:o|ni|no)?|tazz[ae]|cups?|bicchier[ei])(?: (ras[oi]|colm[oi]))? (?:di |d')([a-zà-ù' 0]{{3,24}})", t):
        n, quale, come, cosa = _num(m[1]), m[2].lower(), (m[3] or "").lower(), _cosa(m[4])
        if quale.startswith("cucchiai"):
            raso, colmo = _A_CUCCHIAI.get(cosa, (0, 0, 0, 0))[2 if "n" in quale else 0:][:2]
            if not raso or come.startswith("colm") and not colmo:
                return ""
            uno = quale if n != 1 else {"cucchiai": "cucchiaio", "cucchiaini": "cucchiaino"}.get(quale, quale)
            pl = "i" if n > 1 else "o"
            if come:
                return f"Circa **{_peso(n * (colmo if come.startswith('colm') else raso))}**: {scritto(n)} {uno} {come} {_di(cosa)}."
            if not colmo:
                return f"Circa **{_peso(n * raso)}** se ras{pl}: {scritto(n)} {uno} {_di(cosa)}."
            return f"Circa **{_peso(n * raso)}** se ras{pl}, **{_peso(n * colmo)}** se colm{pl}: {scritto(n)} {uno} {_di(cosa)}."
        if quale.startswith("bicch"):   # 200 ml
            g = _LITRO.get(cosa, 0) / 5 or _A_CUP.get(cosa, 0) / 240 * 200
            return f"Circa **{_peso(round(g * n / 5) * 5)}**: un bicchiere da acqua tiene 200 ml." if g else _bicchieri(t)
        g = _A_CUP.get(cosa) or _LITRO.get(cosa, 0) * .24
        return f"Circa **{_peso(n * g)}**: una tazza delle ricette (una «cup», 240 ml) {_di(cosa)} pesa {_peso(g)}." if g else ""
    if m := re.fullmatch(r"(?i)(?:a )?quanti (cucchiai|cucchiaini)(?: di ([a-zà-ù' ]{3,24}?))? (?:sono|servono per|ci vogliono per|corrispondono(?: a)?|per|fanno) (\d{1,4}) ?(?:g|gr|grammi)(?: (?:di |d')([a-zà-ù' 0]{3,24}))?", t):
        cosa = _cosa(m[2] or m[4] or "")
        raso, colmo = _A_CUCCHIAI.get(cosa, (0, 0, 0, 0))[2 if m[1].lower() == "cucchiaini" else 0:][:2]
        g = int(m[3])
        if not raso or m[2] and m[4] or g < raso:
            return ""
        return f"Circa **{round(g / raso)} {m[1].lower()} rasi**" + (f", o **{max(round(g / colmo), 1)} colmi**" if colmo else "") + f": {g} g {_di(cosa)}."
    if re.fullmatch(r"(?i)quanti cucchiaini (?:ci sono |ci stanno |sono |fanno |ci vogliono per fare )?(?:in )?(?:un|1) cucchiaio", t):
        return "**2** con le posate italiane (10 ml il cucchiaio, 5 il cucchiaino). Nelle ricette straniere e coi misurini sono **3**: lì il cucchiaio è da 15 ml."
    return _bicchieri(t)


def _bicchieri(t: str) -> str:
    if m := re.fullmatch(rf"(?i)quant[oi] (?:ml |millilitri )?(?:è|e'|sono|tiene|contiene|ha|ci sono in) (?:un|1) bicchiere(?: (?:di |d')(?:acqua|latte|vino))?(?: in (?:ml|millilitri))?", t):
        return "Un bicchiere da acqua tiene circa **200 ml**: cinque fanno un litro."
    if m := re.fullmatch(rf"(?i)quanti bicchieri(?: (?:di |d')(?:acqua|latte|vino))? (?:sono|ci sono in|ci stanno in|fanno|in|servono per(?: fare)?|escono da|vengono da|ci vogliono per(?: fare)?) {_N} ?(?:l|litri|litro)(?: (?:di |d')(?:acqua|latte|vino))?", t):
        n = _num(m[1]) * 5
        return f"**{scritto(n)} bicchieri** da 200 ml." if n == int(n) else f"Circa **{scritto(round(n, 1))} bicchieri** da 200 ml."
    return ""


def _a_testa(t: str) -> str:
    """Pasta, riso e legumi: quanti grammi, pesati crudi."""
    m = re.fullmatch(rf"(?i)quant[aoie](?: (?:grammi|etti))?(?: di)? (pasta fresca|pasta all'uovo|pasta|spaghetti|penne|fusilli|rigatoni|riso|legumi secchi|lenticchie secche|ceci secchi|fagioli secchi|ravioli|tortellini)(?: (?:ci vuole|ci vogliono|serve|servono|devo (?:fare|cuocere|mettere|buttare)|butto|metto|faccio|cuocio|preparo|calcolo))? (?:{_PERSONE})", t)
    if not m:
        return ""
    cosa, n = m[1].lower(), _num(m[2]) if m[2] else 1
    if n != int(n) or not 1 <= n <= 200:
        return ""
    fresca, ripiena, secchi = cosa in ("pasta fresca", "pasta all'uovo"), cosa in ("ravioli", "tortellini"), cosa == "legumi secchi" or "secc" in cosa
    uno = 100 if fresca else 125 if ripiena else 50 if secchi else 80
    crudo = "secchi" if secchi else "pesato crudo" if cosa == "riso" else "pesati crudi" if cosa in ("spaghetti", "fusilli", "rigatoni") or ripiena else "pesate crude" if cosa == "penne" else "pesata cruda"
    fame = cosa not in ("riso",) and not (fresca or ripiena or secchi)
    if n == 1:
        return f"**{uno} g** a testa, {crudo}." + (" Chi ha fame arriva a 100." if fame else " Come contorno ne bastano 50-60." if cosa == "riso" else "")
    return f"Circa **{_peso(uno * n)}** per {int(n)}: {uno} g a testa, {crudo}." + (f" Se avete fame, 100 a testa: {_peso(100 * n)}." if fame else "")


def _pentola(t: str) -> str:
    if m := re.fullmatch(rf"(?i)quant[ao] (acqua|sale|acqua e sale|acqua e quanto sale)(?: (?:ci vuole|serve|metto|devo mettere|va messo|va messa|va))?(?: nella pasta| nell'acqua| per la pasta)? per (?:{_N} persone|{_N} ?(g|gr|grammi|etti|kg|chil[oi]|l|litri|litro)(?: (?:di |d')(pasta|spaghetti|penne|acqua|acqua della pasta|acqua per la pasta))?)", t):
        u, cosa = (m[4] or "").lower(), (m[5] or "").lower()
        if u in ("l", "litri", "litro"):
            l = _num(m[3])
            return f"**{scritto(round(7 * l))}-{scritto(round(10 * l))} g** di sale grosso per {scritto(l)} litr{'o' if l == 1 else 'i'} d'acqua della pasta: 7-10 g a litro." if m[1].lower() == "sale" and l >= 1 else ""
        if "acqua" in cosa or not m[2] and not cosa:
            return ""
        g = _num(m[2]) * 80 if m[2] else _num(m[3]) * {"g": 1, "gr": 1, "grammi": 1, "etti": 100}.get(u, 1000)
        if m[2] and "nella pasta" not in t.lower() and "per la pasta" not in t.lower() or not 50 <= g <= 20000:
            return ""
        return f"**{scritto(round(g / 100, 1))} litri** d'acqua e **{round(g * .07)}-{round(g * .1)} g** di sale grosso per {_peso(g)} di pasta: un litro e 7-10 g ogni 100."
    return ""


def _forno(t: str) -> str:
    if m := re.fullmatch(r"(?i)(?:a )?(?:quant[oi] (?:sono|è|fanno|gradi sono) )?(\d{2,3}) ?(?:°|gradi|° ?c)? ?(?:di |in |al |nel )?(?:forno )?(statico|ventilato)(?: (?:a )?quant[oi](?: gradi)?(?: sono| è| diventano| fanno| corrispondono)?)?,? (?:in |nel |al |a |con il |col )?(?:forno )?(statico|ventilato)(?: quant[oi](?: gradi)?(?: sono| è| diventano)?)?", t):
        g, da, a = int(m[1]), m[2].lower(), m[3].lower()
        if da == a or not 100 <= g <= 280:
            return ""
        return f"Circa **{g - 20} °C** in ventilato: si tolgono 20 gradi, e si controlla qualche minuto prima." if a == "ventilato" else f"Circa **{g + 20} °C** in statico: se ne aggiungono 20."
    if m := re.fullmatch(r"(?i)(?:quant[oi] (?:tempo |minuti )?(?:cuoce|cuociono|bolle|bollono|deve (?:cuocere|bollire)|devono (?:cuocere|bollire)|ci (?:mette|vuole|vogliono)(?: per)?)|(?:quanti )?minuti(?: di cottura)?(?: per)?|tempo di cottura(?: di| per)?|cottura) (?:un |l'|le |un')?(?:uov[oa]) (?:(sod[oe])|(barzott[oe])|(alla coque|à la coque))", t):
        return "**9 minuti** da quando l'acqua ribolle; oltre i 10 il tuorlo diventa asciutto e verdognolo. Poi subito in acqua fredda, così il guscio viene via meglio." if m[1] else "**5-6 minuti** da quando l'acqua ribolle, poi in acqua fredda." if m[2] else "**3-4 minuti** da quando l'acqua ribolle."
    if m := re.fullmatch(r"(?i)(?:quant[oi] (?:tempo |minuti )?(?:cuoce|deve cuocere|ci mette a cuocere)|tempo di cottura(?: del)?) (?:il )?riso(?: (bianco|integrale|venere|semintegrale))?", t):
        return "Circa **" + {"integrale": "45", "venere": "40-45", "semintegrale": "30"}.get((m[1] or "").lower(), "15") + " minuti**; vale prima di tutto il tempo scritto sul pacco."
    return ""


def _impasto(t: str) -> str:
    if m := re.fullmatch(rf"(?i)quanto lievito(?: di birra)?(?: (?:fresco|secco))?(?: (?:ci vuole|serve|metto|devo mettere|va))? (?:per|in|con|ogni) {_N} ?(g|gr|grammi|kg|chil[oi]|etti)(?: di farina)?", t):
        g = _num(m[1]) * {"g": 1, "gr": 1, "grammi": 1, "etti": 100}.get(m[2].lower(), 1000)
        if not 200 <= g <= 5000:
            return ""
        k = g / 500
        return f"Di lievito di birra per {_peso(g)} di farina: **{scritto(round(25 * k))} g fresco** (o {scritto(round(7 * k, 1))} secco) se hai circa 2 ore, **{scritto(round(7 * k, 1))} g** fresco per 3-4 ore, **{scritto(round(4 * k, 1))} g** fresco per una notte."
    return ""


def _litri(t: str) -> str:
    """«Quanto pesa un litro di olio?», «quanti litri sono 10 kg di olio?»."""
    if m := re.fullmatch(rf"(?i)quanto pes(?:a|ano) {_N} (?:litri|litro|l) (?:di |d')([a-zà-ù' ]{{3,20}})", t):
        g = _LITRO.get(m[2].lower()) or _LITRO.get(_cosa(m[2]))
        n = _num(m[1])
        return ("" if not g else f"**{scritto(n)} kg**: l'acqua pesa un chilo al litro." if g == 1000 else f"Circa **{scritto(round(n * g / 1000, 2))} kg**" + (f": un litro {_di(m[2].lower())} pesa circa {_peso(g)}." if n != 1 else "."))
    if m := re.fullmatch(rf"(?i)(?:a )?quanti litri (?:sono|fanno|corrispondono) {_N} (?:kg|chil[oi]) (?:di |d')([a-zà-ù' ]{{3,20}})", t):
        g = _LITRO.get(m[2].lower()) or _LITRO.get(_cosa(m[2]))
        return ("" if not g else f"**{scritto(_num(m[1]))} litri**: l'acqua pesa un chilo al litro." if g == 1000 else f"Circa **{scritto(round(_num(m[1]) * 1000 / g, 1))} litri**: un litro {_di(m[2].lower())} pesa circa {_peso(g)}.")
    return ""


def _pittura(t: str) -> str:
    m = re.fullmatch(r"(?i)quant[aie](?: (?:litri|latte) di)? (?:vernice|pittura|tempera|idropittura)(?: (?:ci vuole|serve|servono|mi serve|devo comprare|compro|ci vogliono))? (?:per|su) (?:dipingere |imbiancare |pitturare |tinteggiare )?(\d{1,4}) ?(?:mq|m2|m²|metri quadri|metri quadrati|metri)(?: di (?:pareti|parete|muro|muri))?", t)
    if not m or not 4 <= int(m[1]) <= 2000:
        return ""
    mq = int(m[1])
    return f"Da **{round(mq * 2 * 1.1 / 12)} a {round(mq * 2 * 1.1 / 7)} litri** per {mq} metri quadri di parete: due mani, 10% in più, e un litro che copre 7-12 metri quadri (la resa giusta è sul barattolo, meno se il muro è ruvido)."


def _corrente(t: str) -> str:
    m = re.fullmatch(rf"(?i)quant[oa] (?:corrente |energia |elettricità )?consum(?:a|ano) (?:un |una |un'|il |la |lo |l')([a-zà-ù' ]{{3,30}}?) da (\d{{2,5}}) ?(?:w|watt) (?:in|per|ogni) (?:{_N} )?(or[ae]|minuti)", t)
    if not m or not 10 <= int(m[2]) <= 20000:
        return ""
    n = _num(m[3]) if m[3] else 1
    ore = n / (60 if m[4].lower() == "minuti" else 1)
    return f"Al massimo **{scritto(round(int(m[2]) * ore / 1000, 3))} kWh**: {m[2]} watt per {scritto(n)} {m[4].lower()}. Se ha un termostato si accende e si spegne, e consuma meno."


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 8 <= len(testo) <= 140:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    for regola in (_misure, _a_testa, _pentola, _forno, _impasto, _litri, _pittura, _corrente):
        if detto := regola(t):
            return detto
    return ""
