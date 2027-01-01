"""«La piega la faccio pagare 22 euro e il taglio uomo 19», e l'AI ha scritto 22 sulla riga «Barba» (26/12/2026).

Barba non l'aveva nominata nessuno, Piega e' rimasta a 20, e la risposta era «ho aggiornato il listino». Qui i nomi che ha detto l'utente si cercano nel foglio, e a ognuno si lega il suo numero:

- coppie():  [(riga, numero)], solo quando la frase e' chiara: un nome e un numero, un nome e un numero;
- fermo():   sta per scrivere il numero di uno sulla riga di un altro: si ferma una volta, con la chiamata giusta gia' pronta;
- manca():   di quelli detti uno l'ha scritto e un altro no.
Nel dubbio stanno zitti: «alza del 10%», «piega e taglio uomo a 19», due numeri per un nome, una riga doppia. Solo regole, sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import alle_italiano, casella_di_chi, conti_detti
from .quale_riga import liscio

_NUMERO = re.compile(r"(?<![\w/:.,+-])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?)(?![\w/:]|[.,]\d)")
_NON_UN_VALORE = re.compile(r"(?:\b(?:era|erano|costava|costavano|was|were|alle|ore|dalle|il|dell'|l'|al|dal|del|giorno|rig[ah]e?|row|colonna|column|numero|n\.?|nr\.?|interno|stanza|camera|tavolo|campo|codice|fattura|ordine|anno|dopo|entro|the|on|at|um|am)|[-/+×*])\s{0,2}$")
_DOPO_NON = re.compile(r"\s{0,2}(?:(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december|"
                       r"ore|or[ae]|minut[oi]|giorn[oi]|mes[ei]|ann[oi]|volt[ae]|person[ae]|righe|voci|client[ei]|hours?|days?|months?|years?|times)\b|°|[+x×*]\s{0,2}\d)")
# «alza la piega di 2 euro», «+10%», «il doppio»: il numero non e' quello che deve finire nella casella
_RELATIVO = re.compile(r"\b(?:di|del|dell'|by|um)\s{1,2}(?:altri\s|altre\s)?\d[\d.,]{0,8}\s?(?:€|euro|%|per cento)|\d\s?(?:%|per ?cento\b)|\bin (?:piu|meno)\b|\b(?:doppio|meta|triplo|raddoppi\w*|dimezz\w*|double|half|percent|more|less)\b|\bsomm\w+|\baggiung\w+ \d|\btogli\w* \d")
_DA_A = re.compile(r"\b(?:da|from|von|de)\s{1,2}\d[\d.,]{0,8}(?:\s?(?:€|euro))?\s{1,2}(?=(?:a|to|auf|zu|à)\s{1,2}\d)")
_E_MEZZO = re.compile(r"(?<![\w.,/:])(\d{1,6})(\s{1,2}[^\W\d_]{1,12})?\s{1,2}e\s{1,2}(mezz[oa]|un quarto|tre quarti)(?!\w)")
_FOGLIO = re.compile(r"(?m)^\[Foglio: ([^\]\n]{0,100})\]$")
_VUOTA = ("", "(vuota)", "-", "–")
MASSIME = 12
_RESTANO = re.compile(r"\b(?:tutt[aeio] )?(?:(?:il|lo|la|i|gli|le|the) )?(?:altr[aeio]|resto|others?|rest)\b[^.,;!?\n]{0,40}?\b(?:rest|riman|lasci|non |ugual|com[e'] |cos[iì]|quell|van\w{0,2} ben|a posto|stay|leave|same|unchanged|alone)|\b(?:non|senza|lasci\w{0,3}|don't|leave)\b[^.,;!?\n]{0,30}?\b(?:altr[aeio]|resto|others?|rest)\b")
_ANCHE_ALTRE = re.compile(r"\b(?:tutt[aeio]|ogni|altr[aeio]|rest[oi]|ugual\w{0,3}|stess[aeio]|anche|all|every|others?|rest|same|also|alle[ns]?|andere\w?|tou(?:te?s?|s)|autres?|tod[oa]s?|otr[oa]s?|outr[oa]s?)\b")


def anche_altre(detto: str) -> bool:
    """Parla anche di righe che non nomina: «tutte», «le altre uguali». «Gli altri prezzi restano quelli» no. detto: gia' con liscio."""
    return bool(_ANCHE_ALTRE.search(alle_italiano.senza(_RESTANO.sub(" ", detto))))


def _valore(x) -> float | None:
    """«22,00 €», «22.0», 22 → 22.0. «1.200» e' milleduecento. None = non e' un numero e basta."""
    t = re.sub(r"(?i)\s|€|euro?s?\b|\$|£", "", str(x if x is not None else ""))
    if not re.fullmatch(r"-?\d{1,9}(?:[.,]\d{1,4})?|\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?", t):
        return None
    if re.fullmatch(r"\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*(?:[.,]\d{1,2})?", t) and not t.startswith("0"):
        t = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", t)
    return round(float(t.replace(",", ".")), 4)


def fogli(testo) -> list[tuple[str, list[str], list[list[str]]]]:
    """[(foglio, colonne, righe)] di un Excel com'e' stato letto: «[Foglio: Servizi]», «Servizio | Prezzo», «Piega | 20»."""
    testo = str(testo or "")[:200_000]
    teste, fuori = list(_FOGLIO.finditer(testo)), []
    for i, m in enumerate(teste):
        righe = [[c.strip() for c in r.split(" | ")] for r in testo[m.end():teste[i + 1].start() if i + 1 < len(teste) else len(testo)].split("\n(")[0].split("\n") if " | " in r]
        t = next((j for j, r in enumerate(righe[:12]) if sum(c not in _VUOTA and bool(re.search(r"[^\W\d_]{2}", c)) for c in r) >= 2 and all(_valore(c) is None for c in r)), None)
        if t is not None and len(righe) > t + 1:
            fuori.append((m[1], righe[t], [r for r in righe[t + 1:][:3000] if len(r) == len(righe[t])]))
    return fuori


# «Mohamed Conti», «Conti Ivo», «Ivo De Conti», «ditta Conti»: c'e' un'altra parola attaccata al cognome, e la riga di Ada Conti non e' la sua (31/12/2026, controllo del codice)
_PRIMA_DEL_COGNOME = re.compile(r"([^\W\d_][\w'’]{0,20})\s{1,3}(?:(?:[Dd][eio]|[Dd]el|[Dd]ella|[Ll][ao]|[Vv]an|[Ee]l|[Bb]en)\s{1,3})?$")
_DOPO_IL_COGNOME = re.compile(r"\s{1,3}([A-ZÀ-Ý][^\W\d_]{1,20})(?!\w)")
_TITOLI = frozenset("sig sigra sigr signor signora signorina sigg dott dottor dottoressa dr ing avv geom arch prof professor professoressa maestro maestra don suor zio zia nonno nonna mr mrs ms herr frau monsieur madame señor señora".split())
_NOMI_DI_DITTE = frozenset("ditta ditte fratelli fratello sorelle studio impresa azienda bar famiglia eredi officina negozio salone farmacia figli figlio figlia moglie marito societa".split())
_NON_UN_NOME = re.compile(r"(?:il|lo|la|l|i|gli|le|un|una|uno|per|a|ad|al|alla|e|ed|o|poi|anche|invece|da|di|del|della|oggi|ora|adesso|allora|ciao|jack|quindi|infine|inoltre|se|che|con|su|riga|quota|cliente|socio|signori|for|to|and|the|domani|ieri|stamattina|stasera|stamani|dopo|prima|s[iì]|no|ok|okay|bene|"
                          r"lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)", re.IGNORECASE)
_NUOVO = re.compile(r"(?:aggiung\w*|inserisc\w*|inserir\w*|nuov[oa]|add)\s{1,3}(?:(?:anche|il|la|un|una|cliente|soci[oa]|signor\w?)\s{1,3}){0,2}$", re.IGNORECASE)


def _un_altro(chiesto: str, m: re.Match, nome: str) -> bool:
    """In quel punto della frase il cognome e' di un'altra persona, o di una ditta."""
    suo, davanti = set(re.findall(r"\w+", liscio(nome))), chiesto[max(0, m.start() - 48):m.start()]
    if (dopo := _DOPO_IL_COGNOME.match(chiesto, m.end())) and liscio(dopo[1]) not in suo:
        return True
    if _NUOVO.search(davanti):
        return True
    if not (p := _PRIMA_DEL_COGNOME.search(davanti)) or (prima := liscio(p[1])) in suo or prima in _TITOLI:
        return False
    if prima in _NOMI_DI_DITTE or prima in casella_di_chi._DI_PERSONA and (p[1][:1].isupper() or m[0][:1].islower()):
        return True
    if not p[1][:1].isupper() or _NON_UN_NOME.fullmatch(prima):
        return False
    from . import tappe   # solo qui
    in_cima = not (x := davanti[:p.start()].rstrip()) or x[-1] in ".!?:;\n"   # «Aggiorna Conti»: comincia la frase, ed e' un ordine
    return not in_cima or not (tappe._COMANDO.fullmatch(prima) or re.search(r"(?:mi|lo|la|gli|le|ci)$", prima) or prima.endswith(("a", "i")) and prima not in casella_di_chi._DI_PERSONA and re.match(r"(?:metti|segna|cambia|porta|aggiorna|correggi|sposta|scrivi|modifica|togli)", prima))




def _chiave(riga: list[str]) -> int:
    """La casella che dice di chi e' la riga: la prima con delle parole."""
    return next((i for i, c in enumerate(riga) if c not in _VUOTA and re.search(r"[^\W\d_]{2}", c)), -1)


def _nominate(chiesto: str, testo: str, righe: list[list[str]]) -> dict[str, tuple[int, int]]:
    """{come lo dice nella frase: (riga, casella)}: il nome intero, o il cognome se nel foglio ce n'e' uno solo."""
    volte: dict[str, list[tuple[int, int]]] = {}
    pezzi: dict[str, set[tuple[int, int]]] = {}
    for n, r in enumerate(righe):
        if (k := _chiave(r)) >= 0 and len(r[k]) <= 80:
            nome = " ".join(re.findall(r"\w+", liscio(r[k])))
            volte.setdefault(nome, []).append((n, k))
            for p in set(nome.split()):
                pezzi.setdefault(p, set()).add((n, k))
    fuori = {nome: dove[0] for nome, dove in volte.items() if len(dove) == 1 and len(nome) >= 3 and re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", testo)}
    detti = [(liscio(m[0]), m) for m in re.finditer(r"(?<!\w)[A-ZÀ-Ý][^\W\d_]{2,30}(?!\w)", chiesto)]
    altri = {p for p, m in detti if any(_un_altro(chiesto, m, righe[r][k]) for r, k in pezzi.get(p) or ())}
    for p in {p for p, _m in detti} - altri:   # «Rossi 50 e Bianchi 30»
        if len(pezzi.get(p) or ()) == 1 and p not in fuori:
            fuori[p] = next(iter(pezzi[p]))
    return fuori


def _una_persona(nome) -> bool:
    """«Ada Conti», «Pace Piero»: e' una riga di qualcuno, e dopo il suo nome viene quello che fa («prende», «vuole»)."""
    return bool(set(re.findall(r"\w+", liscio(nome))) & casella_di_chi._DI_PERSONA)


def coppie(chiesto, righe: list[list[str]]) -> list[tuple[int, int, float]]:
    """[(riga, la casella col nome, il numero detto)]. [] = non si capisce di sicuro."""
    chiesto = str(chiesto or "")[:4000]
    testo = re.sub(r"[ \t]+", " ", liscio(conti_detti.cifre(chiesto)).replace("’", "'"))
    testo = _E_MEZZO.sub(lambda m: m[0] if m[3] == "mezza" and (m[2] or "").strip()[-1:] in ("i", "o") and (m[2] or "").strip() else f"{m[1]},{'25' if m[3].startswith('un') else '75' if m[3].startswith('tre') else '5'}{m[2] or ''}", testo)   # «5 metri e mezzo»: 5,5
    if not re.search(r"\d", testo) or not righe:
        return []
    nomi, fuori = _nominate(chiesto, testo, righe), {}
    if not nomi:
        return []
    trova = re.compile("|".join(rf"(?<!\w){re.escape(n)}(?!\w)" for n in sorted(nomi, key=len, reverse=True)[:60]))
    for frase in re.split(r"[;!?\n]|\.(?!\d)", testo):
        if _RELATIVO.search(frase) or any(not _una_persona(righe[nomi[m[0]][0]][nomi[m[0]][1]]) and (d := re.match(r"\s{1,2}([^\W\d_]{4,})", frase[m.end():])) and not _DOPO_LA_VOCE.match(d[1]) and not trova.match(frase, m.end() + d.start(1)) for m in trova.finditer(frase)):   # «taglio donna 25», e nel foglio c'e' «Taglio»: non e' lui
            continue
        frase = _DA_A.sub("", frase)
        pezzi = [(m.start(), "n", nomi[m[0]]) for m in trova.finditer(frase) if set(m[0].split()) & casella_di_chi._DI_PERSONA or not casella_di_chi._DICE_DOVE.search(frase[max(0, m.start() - 40):m.start()]) and not casella_di_chi.voce_di_un_altra(frase[:m.start()])]   # «70 euro di benzina tornando a casa»: la riga «Casa» non c'entra (1/1/2027)
        for m in _NUMERO.finditer(frase):
            v = _valore(m[1])
            if v is None or _NON_UN_VALORE.search(frase[max(0, m.start() - 12):m.start()]) or _DOPO_NON.match(frase, m.end()) or 1990 <= v <= 2100 and not re.match(r"\s?(?:€|euro)", frase[m.end():m.end() + 6]):
                continue
            pezzi.append((m.start(), "#", v))
        pezzi.sort(key=lambda p: p[0])
        come = "".join(p[1] for p in pezzi)
        if come and len(come) <= 2 * MASSIME and come in ("n#" * (len(come) // 2), "#n" * (len(come) // 2)):
            for a, b in zip(pezzi[::2], pezzi[1::2]):
                riga = righe[(a if a[1] == "n" else b)[2][0]][(a if a[1] == "n" else b)[2][1]]
                mezzo = frase[a[0]:b[0]]
                if _RESTA_COM_E.search(mezzo) or a[1] == "#" and re.search(r"[^\W\d_]{3,}\s?,", re.sub(r"\b(?:euro?s?|kg|metri|pezzi)\b", " ", mezzo)) or not _una_persona(riga) and any(m[1] not in casella_di_chi._NON_E_UNA_VOCE for m in _UN_ALTRA_VOCE.finditer(mezzo, 1)):
                    return []   # «il cappuccino resta com'è, la brioche va a 1,70», e la brioche nel foglio si chiama «Cornetto vuoto»: l'1,70 finiva al cappuccino (1/1/2027)
                (n, k), v = (a[2], b[2]) if a[1] == "n" else (b[2], a[2])
                if n in fuori and fuori[n][2] != v:   # detto due volte in due modi
                    return []
                fuori[n] = (n, k, v)
    return list(fuori.values())


_RESTA_COM_E = re.compile(r"\bcom'\s?(?:e|era)\b|\bcos[iì] com|\binvariat|\bnon (?:si |lo |la |li |le )?tocc|\b(?:rest\w{1,3}|riman\w{1,3}|lascial?[oaie]?) ?(?:,|ugual|quell|stare|perdere|cos[iì]\b|fiss|ferm)|\bno\b|\b(?:stays?|leave|unchanged)\b")
# «…, la brioche», «e il cornetto»: un'altra voce. «La piega, la porti a 22» e «la piega, il prezzo va a 22» no.
_UN_ALTRA_VOCE = re.compile(r"(?:[,:]\s{0,2}(?:(?:e|ed|ma|invece|mentre|poi)\s)?|\s(?:e|ed|ma|mentre|invece|poi)\s)(?:il|i|(?:la|lo|le|gli|l')(?!\s?(?:port|mett|fa[ic]|facc|segn|camb|pass|vend|vogl|vorre|pag|alz|abbass|scriv|aggiorn|corregg|tien|lasc|dev|compr|prend|d[oaà]\b|dai|hai|ho\b)))\s?([^\W\d_]{3,})")


# «la piega passa a 22», «il taglio adesso lo faccio 16»: dopo il nome della voce viene un verbo, o una parola che non le cambia nome
_DOPO_LA_VOCE = re.compile(r"(?:pass|cost|divent|sal|scend|vien|port|mett|segn|sar|dev|dovr|aument|camb|facc|vend|paga|chied|adess|invec|anch|solo|sono|quest|euro|vorre|vogli|bisogn|scriv|aggiorn|corregg|cambi|torn|rest|riman|arriv|costerà|alla|allo|dalla|della|dello|delle|degli|"
                           r"nella|nello|sulla|insieme|mentre|oggi|domani|dopo|prima|entro|circa|sempre|ancora|quindi|cioe|from|cost|goes|will|should|becomes|kostet|wird|coute|cuesta)\w*")


def _corto(f) -> str:
    return re.split(r"[\\/]", str(f or ""))[-1].strip().lower()


def _del_file(stato: dict, a: dict) -> str:
    """Il foglio di cui parla la chiamata, com'e' stato letto l'ultima volta."""
    f = a.get("file")
    nome = _corto(f if isinstance(f, str) else f[0] if isinstance(f, (list, tuple)) and f else "")
    return next((t for t in reversed([str(x) for x in (stato.get("letti_pc") or [])[-40:]]) if t.startswith("«") and _corto(t[1:].split("»", 1)[0]) == nome and _FOGLIO.search(t)), "") if nome else ""


def letto(stato: dict, a: dict) -> bool:
    return bool(_del_file(stato, a))


def serve(stato: dict, a: dict, chiesto) -> bool:
    """Vale la pena di guardare: si scrivono caselle di un foglio, e l'utente ha detto dei numeri."""
    return a.get("azione") == "foglio" and a.get("che") in ("scrivi", "compila") and isinstance(chiesto, str) and bool(_NUMERO.search(conti_detti.cifre(chiesto[:4000])))


def _pronta(a: dict, foglio: str, colonne: list[str], righe: list[list[str]], quali: list[tuple[int, int, float]], colonna: str) -> str:
    """La chiamata che mette i numeri dove li vuole l'utente. "" = non si sa in che colonna."""
    if not colonna or not quali or len({k for _n, k, _v in quali}) != 1 or not (chi := colonne[quali[0][1]]) or chi in _VUOTA or liscio(chi) == liscio(colonna):
        return ""
    f = a.get("file")
    return "\n- pc_foglio con " + json.dumps({"file": [f] if isinstance(f, str) else list(f), "foglio": foglio, "che": "compila", "righe": [{chi: righe[n][k], colonna: int(v) if v == int(v) else v} for n, k, v in quali]}, ensure_ascii=False)


def _scritte(a: dict, colonne: list[str], righe: list[list[str]], prova: str) -> list[tuple[int, str, float]]:
    """[(riga, colonna, numero)] di quello che sta per scrivere. La riga di uno «scrivi» la dice il PC («prova»)."""
    fuori = []
    if a.get("che") == "scrivi":
        v = _valore(a.get("valore"))
        for m in re.finditer(r"(?m)^- riga \d{1,7}, com'era: (.*)$", prova):
            celle = dict((x.partition(": ")[0].strip(), x.partition(": ")[2].strip()) for x in m[1].split(" | "))
            sue = [n for n, r in enumerate(righe) if (k := _chiave(r)) >= 0 and celle.get(colonne[k]) == r[k]]
            dopo = re.match(r"\n\s+adesso: (.*)", prova[m.end():])
            nuove = dict((x.partition(": ")[0].strip(), x.partition(": ")[2].strip()) for x in dopo[1].split(" | ")) if dopo else {}
            cambiate = [c for c in nuove if nuove[c] != celle.get(c)]
            colonna = next((c for c in cambiate if _valore(nuove[c]) == v), str(a.get("colonna") or ""))
            if v is not None and len(sue) == 1:
                fuori.append((sue[0], colonna, v))
        return fuori
    dati = a.get("righe")
    if isinstance(dati, str):
        try:
            dati = json.loads(dati)
        except (ValueError, RecursionError):
            return []
    for d in dati[:200] if isinstance(dati, list) else []:
        if not isinstance(d, dict):
            continue
        testi = {liscio(str(v)) for v in d.values() if _valore(v) is None and v}
        sue = [n for n, r in enumerate(righe) if (k := _chiave(r)) >= 0 and liscio(r[k]) in testi]
        for c, v in d.items():
            if (x := _valore(v)) is not None and len(sue) == 1:
                fuori.append((sue[0], str(c), x))
    return fuori


def numeri(stato: dict, a: dict, chiesto) -> bool:
    """Sta scrivendo proprio uno dei numeri che l'utente ha legato a un nome: allora si guarda su quale riga finisce."""
    return any(coppie(chiesto, righe) for _f, _c, righe in fogli(_del_file(stato, a)))


def fermo(stato: dict, a: dict, chiesto, prova: str = "") -> str:
    """Il motivo per non scrivere, con la chiamata giusta. "" = va bene, o non si sa."""
    for foglio, colonne, righe in fogli(_del_file(stato, a)):
        if a.get("foglio") and liscio(a["foglio"]) != liscio(foglio) or not (cc := coppie(chiesto, righe)):
            continue
        sue, detto = {n: v for n, _k, v in cc}, liscio(str(chiesto)[:6000])
        for n, colonna, v in _scritte(a, colonne, righe, prova):
            padroni = [c for c in cc if c[2] == v]
            if not padroni or n in {c[0] for c in padroni}:
                continue
            nome = righe[n][_chiave(righe[n])]
            if n not in sue and (casella_di_chi.la_dice(nome, detto, [righe[c[0]][c[1]] for c in cc]) or any(len(p) >= 4 and re.search(rf"(?<!\w){re.escape(p)}(?!\w)", detto) for p in re.findall(r"\w+", liscio(nome)))):   # l'ha nominata senza dire quanto: puo' volere lo stesso numero
                continue
            gia, mai = stato.setdefault("numero_detto", set()), n not in sue and not anche_altre(detto)   # «Barba» non l'ha nominata nessuno, e non ha detto «tutte»: insistere non basta
            if (foglio, n, v) in gia and not (mai and stato.get("numero_fermato", 0) < 3):
                return ""
            gia.add((foglio, n, v))
            stato["numero_fermato"] = stato.get("numero_fermato", 0) + 1
            suo = righe[padroni[0][0]][padroni[0][1]]
            quanto = f"{v:g}".replace(".", ",")
            pronta = _pronta(a, foglio, colonne, righe, cc, colonna)
            return (f"NON CAMBIATO: {quanto} l'utente l'ha detto di «{suo}», e questa chiamata lo scrive in «{nome}»" + (f", dove vuole {sue[n]:g}".replace(".", ",") if n in sue else ", che non ha nominato") + "."
                    + (f" Quella giusta, coi numeri che ha detto lui:{pronta}" if pronta else f" Scrivilo nella riga di «{suo}».") + ("" if mai else f"\n(Se voleva proprio «{nome}», rifai questa stessa chiamata: passa.)"))
    return ""


def segna(stato: dict, a: dict, esito: dict, testo_di_adesso: str) -> None:
    """Il foglio riletto dopo averci scritto: serve per vedere se dei numeri detti ne manca uno."""
    if testo_di_adesso:
        stato.setdefault("foglio_adesso", {})[_corto((esito or {}).get("dove"))] = (dict(a), testo_di_adesso)


def _lo_dice(risposta, nome: str) -> bool:
    """«La piega non l'ho cambiata»: lo sa, e lo dice."""
    t, n = liscio(risposta), re.escape(liscio(nome))
    no = r"\b(?:non|manca|mancano|resta|restano|rimane|senza|not|still|unchanged|couldn't|nicht|pas|sin)\b"
    return bool(re.search(rf"{no}[^.\n]{{0,60}}(?<!\w){n}(?!\w)|(?<!\w){n}(?!\w)[^.\n]{{0,60}}{no}", t[:8000]))


def manca(stato: dict, risposta, chiesto) -> str:
    """Un numero detto e' nel foglio, e un altro no: «ho aggiornato il listino» non e' vero. "" = ci sono tutti, o non si sa."""
    for a, testo in (stato.get("foglio_adesso") or {}).values():
        for foglio, colonne, righe in fogli(testo):
            cc = coppie(chiesto, righe)
            if len(cc) < 2:
                continue
            dove = {n: next((i for i, c in enumerate(righe[n]) if i != k and _valore(c) == v), None) for n, k, v in cc}
            colonna = next((i for i in dove.values() if i is not None), None)
            restano = [c for c in cc if dove[c[0]] is None]
            if colonna is None or not restano or all(_lo_dice(risposta, righe[n][k]) for n, k, _v in restano):
                continue
            pronta = _pronta(a, foglio, colonne, righe, restano, colonne[colonna])
            chi = ", ".join(f"«{righe[n][k]}» doveva avere {v:g}, e nel foglio c'e' «{righe[n][colonna]}»".replace(".", ",") for n, k, v in restano[:5])
            return f"il lavoro non e' finito: {chi}." + (f" La chiamata pronta:{pronta}" if pronta else "")
    return ""
