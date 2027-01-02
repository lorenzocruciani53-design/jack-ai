"""«Gli indirizzi per le buste: una sola per quelli che abitano insieme, e solo per chi c'è scritto posta» (1/1/2027).

Provando Jack con un'AI vera: di sedici invitati da spedire ha fatto una busta a testa, ci ha messo anche quelli «a mano», e ha detto «raggruppando quelli che abitano insieme». Chi sta con chi lo dice l'indirizzo, e a metterli
insieme ci arriva un programma:
- buste():   dalla tabella con nomi e indirizzi, una voce per casa: i nomi, la via col civico e l'interno, il cap e la città; solo chi vuole l'utente, e l'indirizzo nuovo se sta scritto nelle note;
- nota():    sotto al foglio appena letto, le buste già pronte;
- metti():   il documento che sta per scrivere si corregge SOLO dove e' dimostrato sbagliato (due buste per la stessa casa, l'indirizzo vecchio, una busta per chi resta fuori, un indirizzo che manca del tutto), e quello che c'era
             in piu' resta: il mittente, i telefoni, i titoli.
Ricontrollato lo stesso giorno: rifaceva anche documenti giusti («Famiglia Verdi», i telefoni), univa due interni e rimetteva «i Conti saltali». Nel dubbio non si tocca niente; una colonna che non si capisce, e non si dice niente.
Solo regole. Sta sul server."""
from __future__ import annotations

import json
import re
import unicodedata

from . import conti_a_programma, nessuno_fuori
from .quale_riga import liscio

_COSA = r"(?:bust\w|letter\w|partecipazion\w|invit\w|etichett\w|cartolin\w|copi\w|pacc\w|bombonier\w|circolar\w|bollettin\w|fogli\w?|avvis\w|volantin\w|rig\w|biglietto|biglietti|indirizz\w|envelopes?|labels?|letters?|invitations?|cards?)"
_CASA = (r"(?:famigli\w|cas[ae]|nucle\w|indirizz\w|abitazion\w|coppi\w|appartament\w|household|address|family|(?:quell[ie]|chi|le persone|quanti|tutti quelli) (?:che )?(?:abit|sta|viv|convivono)\w*(?: insieme| nella stessa casa| allo stesso indirizzo)|"
         r"chi ha lo stesso indirizzo|(?:those|people) (?:who )?(?:live|living) together)")
_UNA_PER_CASA = rf"\b(?:un[ao]?|1|one|single) (?:sol[ao] |single )?{_COSA}(?: sol[ao])?\b[^.;!?\n]{{0,40}}?\b(?:per|a|ad|for|to) (?:ogni |ciascun\w |tutta la |each |every )?{_CASA}\b"
_SERVE = re.compile(_UNA_PER_CASA + rf"|\b{_COSA}[^.;!?\n]{{0,40}}?[,:] (?:un[ao]?|1) (?:sol[ao] )?(?:per|a) (?:ogni |ciascun\w )?{_CASA}\b" + r"|\b(?:abit|viv|stann|sta|live)\w* (?:insieme|nella stessa casa|allo stesso indirizzo|together)\b|\bstesso indirizzo\b|\braggrupp\w+ (?!(?:le |i |gli |tutt\w )*(?:foto|file|document|negoz|client))(?:[\w']{1,15} ){0,3}?per (?:famigli\w|indirizz\w|cas[ae])\b")
# «una riga per persona, anche se abitano insieme»: le vuole divise. «Una per invitato, ma una sola per chi abita insieme»: no
_A_TESTA = re.compile(r"(?<!\bnon )\b(?:un[ao]?|1) (?:\w+ ){0,2}(?:a testa|(?:per|a) (?:ogni )?(?:person[ae]|nome|invitat\w|soci\w|client\w|nominativ\w|(?:ciascun\w|ognun\w)(?! (?:famigli|cas|nucle|copp|indirizz|abitaz))))\b|\b(?:anche|pure) (?:se|quando) (?:\w+ ){0,3}(?:abit|viv|stann|convivono)"
                      r"|\bnon (?:\w+ )?(?:raggrupp|unir|unisc|accorp|mett\w+ insieme)")
_MA_INSIEME = re.compile(r"\b(?:ma|pero|tranne|salvo|invece|mentre)\b[^.;!?\n]{0,60}\b(?:insieme|stess[oa]|famigli\w|sol[ao])\b")
# ha chiesto lui come va scritto: com'e' il foglio lo sa l'AI, e qui non si tocca
_FORMA = re.compile(r"telefon|cellular|\b(?:tel|cell|phone|mobile|sender|surname|last name|table|columns?|rows?)\b|\be-?mail\b|mittent|cognom|\bsenza (?:i |il |la |le |gli |l')?(?:nom\w+|cap|citta|via|indirizz\w|titol\w|provinci\w)\b|famiglia (?:e (?:poi )?(?:il|i)|davanti)\b"
                    r"|\b(?:scriv|mett|aggiung|intest|stamp)\w*[^.;!?\n]{0,40}(?:[«\"“]|(?<!per )(?<!ogni )(?<!a )(?<!la )\bfamiglia\b|\b(?:sopra|sotto|davanti|accanto)\b|\b(?:anche|pure) (?!i |gli |ai |agli |quell))|\bsopra (?:scriv|mett|ci)|\btabell|\bcolonn|\brig(?:a|he)\b"
                    r"|\bin (?:cima|alto|fondo|basso|testa|ordine)\b|\bintesta|attenzione di\b|\bspett|\begregi|\bgentil(?!mente)"
                    r"|\bc/o\b|\bpresso\b|maiuscol|grassett|numerat|\b(?:due|tre|2|3|doppi\w) (?:copi|bust|etichett)|\bcopie\b|\b(?:per|ogni) (?:pagina|foglio)\b|\bun (?:file|documento|foglio|word|pdf) (?:per|a) (?:ogni|ciascun|testa|famiglia)|\bsol[oi] (?:il |la |i |le |gli |l')?(?:nom[ei]|via|citta)\b"
                    r"|compleann|nascita|\bcodic|\bquot[ae]\b|import[oi]\b|\bun saluto\b|\bfirma|\bsignore? e (?:la )?signor")
_CAP, _CITTA, _PROV = re.compile(r"\bcap\b|c a p\b|\bzip|postal|postcode"), re.compile(r"citta|comune|\bcity|\btown|\bpaese\b"), re.compile(r"prov(?:incia)?|pr|sigla prov\w*")
_VIA, _FRAZIONE = re.compile(r"indirizz|\bvia\b|address|street|domicili|residenz"), re.compile(r"(?:frazion[ei]|fraz|localita|loc|borgata|contrada|quartiere)")
_CIVICO, _NUMERO = re.compile(r"(?:(?:n|nr|num|numero) )?civic[oi](?: (?:n|numero))?|n civ|civ|(?:house|street) (?:number|no)"), re.compile(r"n|nr|num|numero|no|number")
_COGNOME, _NOME = re.compile(r"cognom|surname|last name|famiglia"), re.compile(r"\bnom[ei]\b|nominativ|invitat|client|\bsoci[oa]?\b|destinatari|condomin|persona|\bname")
_NOME_E_BASTA = re.compile(r"nom[ei]|nominativ[oi]|(?:first |full )?name|(?:nome|cognome) (?:e )?(?:cognome|nome)")
# «N. socio», «Codice cliente», «Tipo cliente»: parlano di lui, ma non e' come si chiama (1/1/2027: sulle buste c'era «12 e 15 Conti»)
_CODICE = re.compile(r"\b(?:n|nr|num|numero|nro|no|cod|codice|code|id|tessera|matricola|progressivo|partita|iva|data|dal|tipo|categoria|stato|anno|anni|quota|importo|tel\w*|cell\w*|\w*mail|pec|web|sito|componenti|quanti)\b")
_NOTE = re.compile(r"\bnot[ae]\b|annotaz|osservaz|notes?\b|commenti")
_ALTRO_IN_CASA = re.compile(r"partner|coniug|accompagnat|\bmoglie|\bmarito|convivent|\bcompagn")
# dentro al palazzo: come si chiama la colonna, e come si scrive sulla busta
_DENTRO = {"interno": "int.", "interni": "int.", "int": "int.", "scala": "scala", "sc": "scala", "piano": "piano", "palazzina": "palazzina", "edificio": "edificio", "appartamento": "app.", "app": "app.", "lotto": "lotto", "presso": "c/o", "c o": "c/o", "apartment": "apt", "apt": "apt", "flat": "flat"}
_E_UN_PIANO = re.compile(r"(?:piano )?(?:-?\d{1,2}\W?|t|pt|terra|rialzato|ammezzato|attico|primo|secondo|terzo|quarto|quinto|sesto|settimo|ottavo|nono|decimo|ultimo)(?: piano)?")
_GIA_DETTO = re.compile(r"(?:int|interno|sc|scala|piano|pal|palazzina|edificio|ed|app|appartamento|lotto|c/o|presso|fraz|frazione|loc|localita|borgata|contrada)\b")
_STRADA = r"(?:via|viale|v\.le|piazza|p\.za|piazzale|corso|c\.so|largo|vicolo|strada|contrada|localita|borgo|lungomare|salita|calle|traversa)"
_UNA_STRADA = re.compile(rf"(?<!\w)(?:{_STRADA}|v\.|p\.zza|vle|cso|frazione|cascina)\s?[^\n\d]{{0,60}}(?:\d|\bsnc\b)")
_TRASLOCO = re.compile(r"\b(?:cambiat\w|trasferit\w|traslocat\w|nuov\w|adesso|ora|moved|new)\b")
_PRIMA_STAVA = re.compile(r"\b(?:prima|vecchi\w|ex|precedent\w*|stava\w*|abitava\w*|viveva\w*|era|fino|old|used)\b")
_NON_CASA = re.compile(r"\b(?:studio|ufficio|negozio|lavor\w*|azienda|ditta|magazzino|laborator\w*|genitor\w*|mamma|madre|padre|papa|figli\w*|sorell\w*|fratell\w*|nonn\w|suocer\w|mare|montagna|vacanz\w*|estat\w|estiv\w|fattur\w*|office|work)\b")
_DA_QUANDO = re.compile(r"\b(?:da|dal|dall'|from) (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|\d{1,2}[ /])|\b(?:cambiera|trasferira|andra|traslochera|forse)\b")
_INDIRIZZO = re.compile(rf"\b({_STRADA}\s[^,;\n\d]{{2,40}}?,?\s?(?:n\.?\s?)?\d{{1,4}}(?:\s?/\s?\w{{1,3}}|[a-zA-Z](?!\w))?)(?:[\s,;-]+(\d{{5}}))?(?:[\s,;-]+([A-ZÀ-Ý][\w'’ ]{{2,30}}?))?(?=\s*(?:\(|[,;.]|$))", re.I)
_TIPI = ("word", "docx", "pdf", "testo", "txt", "odt", "documento", "")
_SI, _NO = ("si", "x", "1", "vero"), ("no", "0", "falso")


def _piano(t) -> str:
    return " ".join(liscio(str(t or "")[:6000]).replace("’", "'").split())


def _a_testa(piano: str) -> bool:
    """«Una riga per persona, anche se abitano insieme»: le ha chieste divise."""
    return bool((m := _A_TESTA.search(piano)) and not _MA_INSIEME.search(piano, m.start()))


def serve(chiesto) -> bool:
    return bool(_SERVE.search(piano := _piano(chiesto))) and not _a_testa(piano)


def _vale(v) -> str:
    return "" if v is None else str(int(v)) if isinstance(v, float) and v == int(v) else " ".join(str(v).split())


# ---- una via scritta in due modi e' la stessa via
_CORTE = {("v", "le"): "viale", ("p", "za"): "piazza", ("p", "zza"): "piazza", ("p", "le"): "piazzale", ("c", "so"): "corso", ("l", "go"): "largo", ("v", "lo"): "vicolo", ("s", "n", "c"): "snc"}
_UGUALI = {"vle": "viale", "pza": "piazza", "pzza": "piazza", "ple": "piazzale", "cso": "corso", "lgo": "largo", "interno": "int", "scala": "sc", "appartamento": "app", "palazzina": "pal", "frazione": "fraz", "localita": "loc", "edificio": "ed"}
_DATE = frozenset("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre martiri giornate caduti santi".split())


def _parole(testo) -> list[tuple[str, int, int]]:
    """Le parole come si confrontano, e dove stanno nel testo: «V.le Italia, n° 31/A» → viale, italia, 31a."""
    t = str(testo or "").replace("º", "°").replace("ª", "°")
    p = liscio(t)
    if len(p) != len(t):
        p = "".join((unicodedata.normalize("NFD", c)[0].lower() or " ")[0] for c in t)
    crude, fuori, k = [(m[0], m.start(), m.end()) for m in re.finditer(r"[^\W_]+", p)], [], 0
    while k < len(crude):
        q, da, a = crude[k]
        corta = next((n for n in (3, 2) if tuple(x[0] for x in crude[k:k + n]) in _CORTE and all(p[x[2]:y[1]] == "." for x, y in zip(crude[k:k + n], crude[k + 1:k + n]))), 0)
        if corta:
            fuori.append((_CORTE[tuple(x[0] for x in crude[k:k + corta])], da, crude[k + corta - 1][2]))
            k += corta
            continue
        k, q = k + 1, "via" if q == "v" and p[a:a + 1] == "." else _UGUALI.get(q, q)
        dopo = crude[k] if k < len(crude) else ("", a, a)
        if q in ("n", "nr", "num", "numero", "civico") and dopo[0][:1].isdigit():
            continue
        tra = p[a:dopo[1]]
        if q.isdigit() and (dopo[0] in ("bis", "ter", "quater") and len(tra) <= 2 or len(dopo[0]) == 1 and dopo[0].isalpha() and (tra in ("/", "-") or tra == " " and (t[dopo[1]].isupper() and t[dopo[2]:dopo[2] + 1] not in ("'", "’", ".") or t[dopo[2]:dopo[2] + 1] in ("", "\n", ",")))):
            q, a, k = q + dopo[0], dopo[2], k + 1
        fuori.append((q, da, a))
    return fuori


def _segno(testo) -> str:
    return " ".join(q for q, _da, _a in _parole(testo))


def _fino_al_numero(parole: list[str]) -> int:
    """Quante parole sono la via col suo civico; 0 = il civico non c'e' («via 25 Aprile», «via Roma snc»)."""
    return next((i + 1 for i in range(1, len(parole)) if re.fullmatch(r"\d{1,4}(?:[a-z]|bis|ter|quater)?", parole[i]) and not _DATE & set(parole[i + 1:i + 2])), 0)


# ---- le colonne
def _sono_nomi(valori: list[str], anche_uguali: bool) -> bool:
    """Nomi di persone, e non numeri, codici, sì e no, «privato» e «azienda»."""
    buoni = [v for v in valori if re.fullmatch(r"[^\W\d_][^\d@|]{1,60}", v) and _piano(v) not in (*_SI, *_NO)]
    return bool(valori) and len(buoni) * 10 >= len(valori) * 8 and (anche_uguali or len(set(buoni)) * 3 >= len(buoni))


def _che_colonna(h: str) -> str:
    if _NOTE.search(h):
        return "note"
    if _CIVICO.fullmatch(h):
        return "civico"
    for quale, regola in (("cap", _CAP), ("citta", _CITTA)):
        if regola.search(h):
            return "" if "nascita" in h else quale
    if _PROV.fullmatch(h):
        return "prov"
    if h in _DENTRO or set(h.split()) & set(_DENTRO) and not re.search(r"\btel|\bcell|mail", h):
        return "dentro"
    if _FRAZIONE.fullmatch(h):
        return "frazione"
    if _VIA.search(h):
        return "" if re.search(r"mail|web|sito|\bip\b", h) else "via"
    return "" if _CODICE.search(h) else "cognome" if _COGNOME.search(h) and not re.search(r"\be nome\b|cognome nome|nome e cognome|nome cognome", h) else "nome" if _NOME.search(h) else ""


def _colonne(righe: list[dict]) -> dict | None | bool:
    """{che cos'e': la colonna}, e in «dentro» scala, interno e frazione. None = non e' una tabella di indirizzi; False = lo e', ma una colonna non si capisce."""
    c, nomi, pezzi, di_che, doppie = {"note": []}, [], [], {}, False
    teste = {k: re.sub(r"^(?:n|nr|num|numero) (?=(?:int|sc|app|pal)\w*$)", "", re.sub(r"\W+", " ", _piano(str(k).replace("º", "°"))).strip()) for k in righe[0]}
    valori = {k: [x for r in righe if (x := _vale(r.get(k)))] for k in teste}
    for k, h in teste.items():
        if not (quale := _che_colonna(h)) or not valori[k]:
            continue
        di_che[k] = quale
        if quale in ("nome", "dentro", "frazione", "note"):
            (nomi if quale == "nome" else c["note"] if quale == "note" else pezzi).append(k)
        elif quale == "cognome" and not _sono_nomi(valori[k], True) or quale == "citta" and "citta" in c and {_piano(v) for v in valori[k]} <= {"italia", "it", "ita", "italy"}:
            continue
        else:
            doppie = doppie or quale in c
            c[quale] = k
    if "via" not in c:
        return None
    if doppie:   # due indirizzi a testa: quale, non si sa
        return False
    if "citta" not in c and (solo := [k for k in pezzi if _FRAZIONE.fullmatch(teste[k])]):   # «Località» e basta: e' la citta'
        c["citta"] = solo[0]
        pezzi.remove(solo[0])
    nomi = [k for k in nomi if _sono_nomi(valori[k], bool(_NOME_E_BASTA.fullmatch(teste[k])))]
    giusti = [k for k in nomi if _NOME_E_BASTA.fullmatch(teste[k])] or [k for k in nomi if teste[k].startswith("nom")] or nomi
    if len(giusti) > 1 or not giusti and "cognome" not in c or any(_ALTRO_IN_CASA.search(teste[k]) and _sono_nomi(valori[k], True) for k in teste if k not in giusti):
        return False
    c |= {"nome": giusti[0]} if giusti else {}
    senza = [v for v in valori[c["via"]] if not _fino_al_numero(_segno(v).split())]
    if "civico" not in c and len(senza) * 2 > len(valori[c["via"]]):   # le vie sono senza numero: sta in una colonna «N.» subito dopo, o non si sa dove
        vicina = dict(zip(list(teste), list(teste)[1:])).get(c["via"])
        if not vicina or not _NUMERO.fullmatch(teste[vicina]):
            return False
        c["civico"] = vicina
    buoni = []
    for k in pezzi:
        h = teste[k]
        if {_piano(v) for v in valori[k]} <= {*_SI, *_NO} - {"1"} or h.startswith("piano") and not all(_E_UN_PIANO.fullmatch(_piano(v)) for v in valori[k]):   # «Interno: sì», «Piano: base»: e' un'altra cosa
            continue
        if h not in _DENTRO and not _FRAZIONE.fullmatch(h) and not all(_GIA_DETTO.match(_piano(v)) for v in valori[k]):   # «Scala/Interno: B/3»
            return False
        buoni.append((k, _DENTRO.get(h) or ("fraz." if h.startswith("fraz") else "loc." if h.startswith("loc") else h)))
    if any(re.match(r"(?:int|interno|scala|sc|fraz|frazione|localita|loc|presso)\b|c/o", _piano(v)) for k in teste if k not in di_che for v in valori[k]):
        return False
    return {**c, "dentro": buoni}


# ---- chi vuole l'utente, e chi no
_LEGAMI = frozenset(", e ed o od oppure ne and or i gli le la il lo l l' un una a ad ai agli alle alla al allo all' per di dei degli della delle del dell' da dai dagli dalle dall' con in quelli quelle quello quella chi famiglia famiglie signor signora signori signore sig sigra ra c'e' c'e ha hanno e' sono che".split())
_ANCORA = frozenset(", e ed o od oppure ne and or".split())
_SOLO = re.compile(r"\b(?:solo|soltanto|solamente|only|just)\b")
_TRANNE = re.compile(r"\b(?:tranne|esclus\w+|eccetto|except|a parte|salvo(?! error)|meno (?:che|chi|i|gli|le|quell\w))\b")
_QUI_NO = re.compile(r"[ ,:]{0,3}(?:(?:invece|pero|ormai|anche|pure) )?(?:no(?= ?(?:[,.;:!?)]|$|(?:perche|che|grazie|visto|tanto|siccome)\b))|non (?:(?:l[iaeo]|ci|gliel[ao]|gli) )?(?:serv|va\b|vanno|mett|mand|includ|far|fa\b|sped|contar|consider|inser|dev|scriv|dar|prepar)\w*"
                     r"|salta(?:l[iaeo]|teli)?\b|lascia\w* (?:fuori|perdere|stare|da parte)|togli(?:l[iaeo]|teli)?\b|escludi(?:l[iaeo]|teli)?\b|leva(?:l[iaeo])\b|fuori\b|esclus\w)")
_QUI_SI = re.compile(r"[ ,:]{0,3}(?:(?:invece|pero|anche|pure) )?(?:si(?= ?(?:[,.;:!?)]|$))|mettil\w|mettic\w+|aggiungil\w|includil\w|ci (?:va|vanno|devono|deve)\b|compres\w|inclus\w)")
# «i Conti li vedo domenica»: forse vuol dire di no, ma non l'ha detto
_CHISSA = re.compile(r"[ ,:]{0,3}(?:(?:invece|pero|ormai) )?(?:(?:che )?(?:l[iaeo]|gliel\w*|glie\w*) |gliel'|l'|ci (?:penso|pensa|pensiamo|vado|vediamo)\b|(?:ce )?l'hanno|(?:hanno|ha) gia|vengono|viene|passano|passa\b|non\b)")
_SALTATI = re.compile(r"\b(?:saltal[iaeo]|lascial[iaeo] (?:fuori|perdere|stare|da parte)|lascia\w* fuori|toglil[iaeo]|escludil[iaeo])\b|(?<=[\w'] )no(?= ?(?:[,.;:!?)]|$))")
_CI_RIPENSA = re.compile(r"\b(?:anzi|ripensandoci|ci ho ripensato|come non detto|cambiato idea|aspetta|scherzo)\b")
_FUORI = re.compile(r"tranne|esclus\w+|eccetto|except|salvo|meno|senza|togli\w*|toglier\w*|escludi\w*|escluder\w*|salta|saltare|leva|levare|scarta\w*|neanche|nemmeno|neppure|mai")
_VERBO_NO = re.compile(r"(?:mand|sped|dar|dai|fa|prepar|mett|scriv|includ|consider|cont(?:a|are|arl\w)$|inser|serv|port)")
_SOLO_ALTRO = re.compile(rf" ?(?:(?:con|nel|nella|sul|in|per|a) )?(?:un[ao]? |1 |il |la |i |le |gli |l')?(?:{_COSA}|word|excel|pdf|file|document\w|elenc\w|list\w|desktop|nom[ei]|cognom\w|via|vie|citta|cap|italiano)\b| ?(?:per|a|ad) (?:quell[ie]|chi|le persone|quanti) (?:che )?(?:abit|sta|viv|conviv)")
_ARTICOLI_PIU = re.compile(r"\b(?:i|gli|ai|agli|dei|degli|dai|dagli|coi|tutti) (?:\w{1,12} )?$")


def _un_nome(detto: str, piano: str, da: int, a: int) -> bool:
    """«i Conti» e' una famiglia, «fammi due conti» e «via Conti» no."""
    prima = piano[max(0, da - 20):da]
    if re.search(rf"(?:{_STRADA}|san|santa) $", prima) or re.match(r"\.(?:xlsx?|docx?|pdf|csv|txt|ods|odt)\b", piano[a:a + 6]):
        return False
    return detto[da].isupper() or " " in piano[da:a] or not any(x.isupper() for x in detto[1:]) or bool(re.search(r"\b(?:i|gli|ai|agli|dei|degli|dai|dagli|coi|famiglia|signor\w?|sig|tranne|solo|eccetto|esclus\w) $", prima))


def _da_cercare(righe: list[dict], gente: list[dict], c: dict) -> dict[tuple, set]:
    """{(la parola, che cos'e'): le righe}: i nomi, e quello che c'e' scritto nelle colonne con poche cose diverse."""
    fuori: dict[tuple, set] = {}
    for g in gente:
        nome, cognome = map(_piano, g["chi"])
        sole = [cognome, nome] if "cognome" in c and cognome else [p for p in g["intero_piano"].split() if len(p) > 2 and p not in _LEGAMI]
        for f in {g["intero_piano"], f"{cognome} {nome}".strip(), *sole} - {""}:
            fuori.setdefault((f, "chi"), set()).add(g["riga"])
    salta = {c.get(x) for x in ("nome", "cognome", "via", "civico", "cap")} | {*c["note"]} | {k for k, _e in c["dentro"]}
    for k in righe[0]:
        h, valori = _piano(k), {_piano(_vale(r.get(k))) for r in righe} - {""}
        luogo = "citta" if k in (c.get("citta"), c.get("prov")) else k
        if k in salta or not valori or luogo == k and (len(valori) > 12 or _CODICE.search(re.sub(r"\W+", " ", h)) or any(len(v) > 40 for v in valori)):
            continue
        if valori <= {*_SI, *_NO}:
            fuori[(h[:max(4, len(h) - 2)], "si:" + k)] = {i for i, r in enumerate(righe) if _piano(_vale(r.get(k))) in _SI}
            continue
        for v in valori:
            if len(v) > 1 and v not in ("si", "no") and not v.isdigit():
                fuori[(v, luogo)] = {i for i, r in enumerate(righe) if _piano(_vale(r.get(k))) == v}
    return fuori


def _nominati(detto: str, piano: str, cercare: dict[tuple, set]) -> list[dict]:
    """Dove l'utente nomina qualcuno della tabella, o un gruppo: la parola piu' lunga vince."""
    ci_sono, fuori = set(re.findall(r"\w+", piano)), []
    per_casa = [m.span() for m in re.finditer(_UNA_PER_CASA + r"|\b(?:per|ogni) (?:ogni )?(?:famiglia|casa|nucleo|coppia)\b", piano)]
    for (f, che), righe in sorted(cercare.items(), key=lambda x: -len(x[0][0])):
        if not che.startswith("si:") and not set(re.findall(r"\w+", f)) <= ci_sono or len(f) < 2:
            continue
        for m in re.finditer(rf"(?<!\w){re.escape(f)}{r'[^\W_]{0,6}' if che.startswith('si:') else ''}(?!\w)", piano):
            da, a = m.span()
            if any(da < x["a"] and x["da"] < a for x in fuori):
                continue
            if che == "chi" and not _un_nome(detto, piano, da, a) or che != "chi" and (len(f) <= 3 and not detto[da:a].isupper() or re.match(r"\.\w{2,4}\b", piano[a:a + 5]) or any(da < y and x < a for x, y in per_casa)):
                continue
            fuori.append({"da": da, "a": a, "che": che, "righe": righe, "quale": detto[da:a]})
    return sorted(fuori, key=lambda x: x["da"])


def _catene(piano: str, nominati: list[dict]) -> list[list[dict]]:
    """«i Verdi, i Neri e i Bassi» sono una cosa sola."""
    fuori: list[list[dict]] = []
    for n in nominati:
        tra = re.findall(r"[\w']+|[^\w\s]", piano[fuori[-1][-1]["a"]:n["da"]]) if fuori else ["."]
        n["lega"] = tra if len(tra) <= 7 and all(x in _LEGAMI for x in tra) else []
        if n["lega"] and not ("," in tra and n["che"] != fuori[-1][-1]["che"]):   # «solo chi ha posta, e i Conti no»: dopo la virgola parla d'altro
            fuori[-1].append(n)
        else:
            fuori.append([n])
    return fuori


def _detto_prima(piano: str, da: int, non_oltre: int) -> tuple[str, bool, tuple]:
    """Che cosa dice la frase subito prima: ("solo" | "fuori" | "anche" | "non" | "?" | "", c'e' un «non», dove)."""
    inizio, nega, esclude, verbo = max(non_oltre, da - 110), False, False, False
    for lontano, m in enumerate(list(re.finditer(r"[\w']+|[^\w\s]", piano[inizio:da]))[::-1][:11]):
        p, qui = m[0], (inizio + m.start(), inizio + m.end())
        sotto = piano[:qui[0]].rstrip().rpartition(" ")[2]
        if re.fullmatch(r"[^\w']", p):
            break
        if _SOLO.fullmatch(p):
            return ("?" if sotto == "non" or re.match(r" ?(?:un[ao]?|1)\b", piano[qui[1]:qui[1] + 5]) else "solo"), nega, qui
        if _FUORI.fullmatch(p) or p == "parte" and sotto == "a" or p == "fuori" and sotto.startswith("lasci") or p == "no" and lontano < 3:
            return ("?" if sotto == "non" else "fuori"), nega, qui
        if re.fullmatch(r"anche|pure|piu|compres\w|inclus\w|aggiung\w+|mettic\w*", p):
            return ("?" if nega or sotto == "non" else "anche"), False, qui
        verbo = verbo or bool(_VERBO_NO.match(p))
        if p == "non":   # «ai Conti non mandarla», e non «non vorrei sbagliare coi Conti»
            nega, esclude = True, esclude or verbo or lontano < 2
    return ("non" if esclude else "?" if nega else ""), nega, (da, da)


def _insieme_di(catena: list[dict]) -> set | None:
    """«Amici di Bergamo» sono gli amici che stanno a Bergamo; «i Conti e i Neri» tutti e due."""
    chi = set(catena[0]["righe"])
    for prima, n in zip(catena, catena[1:]):
        if set(n["lega"]) & _ANCORA:
            chi |= n["righe"]
        elif prima["che"] != n["che"]:
            chi &= n["righe"]
        else:
            return None
    return chi


def _di_chi_parla(piano: str, catena: list[dict], gente: list[dict]) -> bool:
    """«Ugo no», e di Ugo ce ne sono due: quale, lo sa solo l'utente. «I Conti» invece sono tutti i Conti."""
    case = {g["riga"]: g["via"] for g in gente}
    return all(n["che"] != "chi" or len({case.get(i) for i in n["righe"]}) < 2 or _ARTICOLI_PIU.search(piano[max(0, n["da"] - 30):n["da"]]) for n in catena)


def _chi_vuole(chiesto, righe: list[dict], gente: list[dict], c: dict) -> dict | None:
    """{"dentro": le righe, "perche": [...], "nominati": [...]}. None = ne vuole solo alcuni, e non si capisce quali."""
    detto = " ".join(str(chiesto or "")[:6000].replace("’", "'").split())
    piano, tutti = liscio(detto), set(range(len(righe)))
    detto = detto if len(piano) == len(detto) else piano
    solo, via, anche, usate, resto, perche, chissa = {}, set(), set(), [], [], [], set()
    catene = _catene(piano, _nominati(detto, piano, _da_cercare(righe, gente, c)))
    for prima, catena in zip([None, *catene], catene):
        oltre = prima[-1]["a"] if prima else 0
        (v, nega, dove), fine, chi = _detto_prima(piano, catena[0]["da"], oltre), catena[-1]["a"], _insieme_di(catena)
        if not v and prima and prima[-1]["che"] != catena[0]["che"] and not re.search(r"[.,;:!?()]", piano[oltre:catena[0]["da"]]):   # «gli amici che stanno a Bergamo»: quali, non si sa
            return None
        si, dopo = catena[0]["che"].startswith("si:"), piano[fine:fine + 80]
        if si and v == "non" or si and v == "?" and nega:   # «quelli che non hanno confermato lasciali fuori»
            v, nega = "", True
        if m := _QUI_NO.match(dopo) or _QUI_SI.match(dopo):
            v, nega, dove = "fuori" if m.re is _QUI_NO else "anche", nega and si, (fine, fine + m.end())
        elif v == "?" or _CHISSA.match(dopo) and len(catena) > 1 and "," in catena[-1]["lega"]:   # «tranne i Conti, i Neri li metti per ultimi»
            return None
        elif v not in ("fuori", "non") and _CHISSA.match(dopo):
            chissa |= {n["che"] for n in catena}
        if not v and catena[0]["lega"]:   # «tranne i Conti, i colleghi e quelli di Udine»: continua l'elenco, o no?
            return None
        if not v:
            resto.append(catena)
            continue
        colonne = frozenset(n["che"] for n in catena)
        if chi is None or not _di_chi_parla(piano, catena, gente) or v == "solo" and len(colonne) > 1 and any(set(n["lega"]) & _ANCORA for n in catena[1:]):
            return None
        chi = tutti - chi if nega and v != "non" else chi
        usate.append(dove)
        if v == "solo":
            solo[colonne] = solo.get(colonne, set()) | chi
        elif v == "anche":
            anche |= chi
        else:
            via |= chi
        perche.append(f"{'solo' if v == 'solo' else 'anche' if v == 'anche' else 'non'} «{', '.join(n['quale'] for n in catena)}»" + (" (al contrario)" if nega and v != "non" else ""))
    if via & anche or perche and _CI_RIPENSA.search(piano) or not _tutto_capito(piano, usate):
        return None
    dentro = set.intersection(tutti, *solo.values()) - via | anche
    colonne = {x for k in solo for x in k if x != "chi"}
    if chissa - colonne:   # «i Conti li vedo domenica»: la busta la vuole, o no?
        return None
    strani = [n["quale"] for catena in resto for n in catena if n["che"] not in ("citta", *colonne)]
    return {"dentro": dentro, "perche": perche, "nominati": list(dict.fromkeys(strani))}


def _tutto_capito(piano: str, usate: list[tuple]) -> bool:
    """Un «solo», un «tranne» o un «saltalo» di cui non si e' capito a chi si riferisce: False."""
    usato = lambda m: any(m.start() < a and da < m.end() for da, a in usate)  # noqa: E731
    for m in _SOLO.finditer(piano):
        prima, dopo = piano[max(0, m.start() - 30):m.start()], piano[m.end():m.end() + 80]
        foglio = re.search(rf"\b(?:un[ao]?|1) (?:{_COSA} )?$", prima) and re.match(rf" ?(?:$|[.,;:!?]|(?:per|a|ad) (?:ogni )?{_CASA}\b|{_COSA}\b)", dopo)   # «un foglio solo per famiglia», «un solo avviso per casa»
        if not usato(m) and not foglio and not _SOLO_ALTRO.match(dopo):
            return False
    perche_no = re.compile(r"(?:^|[.,;:!?] ?|\b(?:o|perche|se|ma|dico|di|come|che|e|oppure|magari|direi) )$")
    return all(usato(m) for m in _TRANNE.finditer(piano)) and all(usato(m) or m[0] == "no" and perche_no.search(piano[max(0, m.start() - 12):m.start()]) for m in _SALTATI.finditer(piano))


# ---- le case
def _insieme(chi: list[tuple[str, str]]) -> str:
    """[(Paolo, Conti), (Rita, Conti), (Emma, Sarti)] → «Paolo e Rita Conti, Emma Sarti»."""
    lista = lambda x: " e ".join(filter(None, [", ".join(x[:-1]), x[-1]]))  # noqa: E731
    per: dict[str, list[str]] = {}
    for nome, cognome in dict.fromkeys(chi):
        per.setdefault(cognome, []).append(nome)
    pezzi = [f"{lista([n for n in nomi if n])} {cognome}".strip() if any(nomi) else cognome for cognome, nomi in per.items()] if any(c for _n, c in chi) else [n for n, _c in dict.fromkeys(chi)]
    return lista(pezzi) if all(" e " not in p for p in pezzi) else ", ".join(pezzi)


def _posto(via: str, dentro: str, cap: str, citta: str, prov: str) -> dict:
    """Un indirizzo: come si scrive, e come si confronta (la via col numero, quello che c'e' dentro al palazzo, il cap, la città)."""
    cap = cap.zfill(5) if cap.isdigit() and 3 <= len(cap) < 5 else cap
    parole = _segno(via).split()
    fino = _fino_al_numero(parole)
    resto = parole[fino:] if fino else []
    k = next((i for i, p in enumerate(resto) if re.fullmatch(r"\d{5}", p)), len(resto))   # «via dei Tigli 14, 24121 Bergamo» in una casella sola
    return {"via": ", ".join(filter(None, (via, dentro))), "luogo": " ".join(filter(None, (cap, citta, f"({prov})" if prov and prov not in citta else ""))), "numero": bool(fino), "base": " ".join(parole[:fino] if fino else parole),
            "dett": " ".join([*resto[:k], *_segno(dentro).split()]), "cap": _piano(cap) or "".join(resto[k:k + 1]), "citta": _segno(re.sub(r"\([^)]{0,30}\)", " ", citta)) or " ".join(resto[k + 1:]), "prov": _piano(prov)}


def _stessa(a: dict, b: dict) -> bool | str:
    """La stessa casa? Una frase = non si sa, e perche'."""
    cap, citta = (a[x] == b[x] if a[x] and b[x] else None for x in ("cap", "citta"))
    if a["base"] != b["base"] or cap is False and citta is not True or citta is False and not (cap and {p for p in a["citta"].split() if len(p) > 3} & set(b["citta"].split())):
        return False
    if cap is False or citta is False:
        return "il cap o la citta' sono scritti in due modi"
    if cap is None and citta is None and any(x[y] for x in (a, b) for y in ("cap", "citta")):
        return "a uno manca la citta'"
    if a["dett"] != b["dett"]:
        return False if a["dett"] and b["dett"] else "a uno manca l'interno"
    return a["numero"] or "manca il numero civico"


def _nuovo_indirizzo(nota: str, ora: dict) -> dict | str:
    """L'indirizzo nuovo scritto nelle note; una frase = c'e' un indirizzo, ma non si sa se ci abita adesso; "" = niente."""
    m = _INDIRIZZO.search(nota)
    if not m or _segno(m[1]) == ora["base"]:
        return ""
    piano = _piano(nota)
    prima = re.split(r"[.;]", _piano(nota[:m.start()] + "|")[:-1])[-1]
    passato, adesso = ([x.end() for x in r.finditer(prima)][-1:] or [-1] for r in (_PRIMA_STAVA, _TRASLOCO))
    if passato > adesso:   # «prima stava in via Po 9, ora qui»: quello giusto e' nella tabella
        return ""
    citta = (m[3] or "").strip()
    if not _TRASLOCO.search(piano) or _DA_QUANDO.search(piano) or _NON_CASA.search(piano) or not citta and m[2] != ora["cap"]:
        return f"nelle note c'e' scritto «{nota[:120]}»"
    return _posto(m[1].strip(" ,"), "", m[2] or "", citta or ora["citta_scritta"], "")


def _dentro_casa(r: dict, c: dict) -> str:
    """«int. 3, scala B»: le colonne che dicono dove, dentro allo stesso numero."""
    return ", ".join(x if _GIA_DETTO.match(_piano(x)) else f"{etichetta} {x}" for k, etichetta in c["dentro"] if (x := _vale(r.get(k))))


def _di_tabella(chiesto, righe: list[dict]) -> dict | None | bool:
    """Le buste di una tabella. None = non c'entra; False = c'entra, ma qualcosa non si capisce."""
    if len(righe) < 3 or not (c := _colonne(righe)):
        return None if len(righe) < 3 or c is None else False
    v = lambda r, x: _vale(r.get(c[x])) if x in c else ""  # noqa: E731
    gente = []
    for i, r in enumerate(righe):
        chi = (v(r, "nome"), v(r, "cognome"))
        if not any(chi):
            continue
        via, civico = v(r, "via"), v(r, "civico")
        if via and civico and (fino := _fino_al_numero(_segno(via).split())):
            if _segno(via).split()[fino - 1] != _segno(civico):   # «via Roma 12», e nel civico 40
                return False
            civico = ""
        ora = {**_posto(" ".join(filter(None, (via, civico))), _dentro_casa(r, c), v(r, "cap"), v(r, "citta"), v(r, "prov")), "citta_scritta": v(r, "citta")} if via else None
        gente.append({"chi": chi, "intero": " ".join(filter(None, chi)), "intero_piano": _piano(" ".join(chi)), "riga": i, "via": f"{ora['base']} {ora['cap']}" if ora else "", "posto": ora, "nota": "; ".join(x for k in c["note"] if (x := _vale(r.get(k))))})
    vuole = _chi_vuole(chiesto, righe, gente, c)
    return _per_casa(gente, vuole) if vuole else False


def _per_casa(gente: list[dict], vuole: dict) -> dict | None:
    posti, per_via, nuovi, guarda, forse, fuori = [], {}, [], [], [], []
    for n, g in enumerate(gente):
        g |= {"dentro": g["riga"] in vuole["dentro"], "casa": None, "vecchio": None, "parole": _segno(g["intero"]).split()}
        if not g["dentro"]:
            fuori.append((g["intero"], g["posto"]["via"] if g["posto"] else ""))
        if not g["posto"]:
            guarda += [f"{g['intero']}: non c'e' l'indirizzo"] if g["dentro"] else []
            continue
        nuovo = _nuovo_indirizzo(g["nota"], g["posto"])
        if isinstance(nuovo, dict):
            g["vecchio"] = _metti_in(posti, per_via, g["posto"], n, "vecchi", [])
            nuovi += [f"{g['intero']}: {nuovo['via']}, {nuovo['luogo']}"] if g["dentro"] else []
        elif nuovo and g["dentro"]:
            guarda.append(f"{g['intero']}: {nuovo}")
        g["casa"] = _metti_in(posti, per_via, nuovo if isinstance(nuovo, dict) else g["posto"], n, "gente" if g["dentro"] else "fuori", forse, gente)
    case = [{**p, "posto": k, "chi": [gente[n]["chi"] for n in p["gente"]], "nomi": _insieme([gente[n]["chi"] for n in p["gente"]])} for k, p in enumerate(posti) if p["gente"]]
    if len(case) < 2:
        return None
    return {"case": case, "fuori": fuori, "nuovi": nuovi, "guarda": guarda + forse, "filtro": "; ".join(vuole["perche"]), "nominati": vuole["nominati"], "quanti": sum(len(x["chi"]) for x in case), "posti": posti, "gente": gente}


def _metti_in(posti: list[dict], per_via: dict, p: dict, n: int, come: str, forse: list[str], gente=()) -> int:
    """Il posto di quell'indirizzo fra quelli gia' visti (o uno nuovo), con dentro quella persona."""
    for k in per_via.setdefault(p["base"], []):
        if (uguale := _stessa(posti[k], p)) is True:
            posti[k][come].append(n)
            return k
        if uguale and come == "gente" and posti[k]["gente"]:
            forse.append(f"{gente[posti[k]['gente'][0]]['intero']} e {gente[n]['intero']}: stessa via, ma {uguale}, e non si sa se e' la stessa casa")
    posti.append({**p, "gente": [], "fuori": [], "vecchi": []})
    posti[-1][come].append(n)
    per_via[p["base"]].append(len(posti) - 1)
    return len(posti) - 1


def buste(chiesto, testo) -> dict | None:
    """{"case": [{"chi", "nomi", "via", "luogo"}], "fuori": [(nome, via)], "nuovi": [...], "guarda": [...], "forma": l'ha detta lui}. None = non c'e' un elenco di indirizzi, o non si capisce."""
    if _a_testa(piano := _piano(chiesto)):
        return None
    fuori = [b for righe in conti_a_programma.tabelle(testo).values() if (b := _di_tabella(chiesto, righe)) is not None]
    if not fuori or not all(fuori) or any(_uguali(fuori[0]) != _uguali(b) for b in fuori):   # due elenchi diversi: quale, lo sa l'utente
        return None
    return {**fuori[0], "forma": bool(_FORMA.search(re.sub(r"\bnome e cognome\b|\bcognome e nome\b|\bnomi e cognomi\b", "nome", piano)))}


def _uguali(b: dict) -> list[str]:
    return [_blocco(x) for x in b["case"]]


def _blocco(x: dict) -> str:
    return "\n".join(filter(None, (x["nomi"], x["via"], x["luogo"])))


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    if "stessa_casa" in stato or not serve(chiesto):
        return ""
    trovate = [b for t in testi.values() if (b := buste(chiesto, t))]
    if not trovate or any(_uguali(trovate[0]) != _uguali(b) for b in trovate):
        return ""
    stato["stessa_casa"] = b = trovate[0]
    come = ("Chi sta con chi, e dove, e' questo; come scriverlo (i nomi, le colonne, quello che va in piu') l'ha detto l'utente: fai come ha detto lui." if b["forma"] else "Nel documento vanno queste, cosi' come sono, ognuna una volta sola.")
    fuori = (f"\n\nUNA PER CASA, GIA' PRONTE: {len(b['case'])} indirizzi per {b['quanti']} persone (l'ha fatto l'app dalla tabella, chi ha lo stesso indirizzo sta insieme):\n\n" + "\n\n".join(_uguali(b)) + "\n\n" + come
             + (f"\nFUORI, perche' l'ha detto l'utente ({b['filtro']}): " + ", ".join(n for n, _v in b["fuori"][:40]) + "." if b["fuori"] else "")
             + (f"\nL'utente ha nominato anche {', '.join(f'«{x}»' for x in b['nominati'][:6])}: guarda che cosa ne ha detto, vale quello." if b["nominati"] else "")
             + ("\nINDIRIZZO NUOVO, preso dalle note (dillo all'utente): " + "; ".join(b["nuovi"][:8]) + "." if b["nuovi"] else "") + ("\nDA DIRE ALL'UTENTE, lo decide lui: " + "; ".join(b["guarda"][:8]) + "." if b["guarda"] else ""))
    stato.setdefault("letti_pc", []).append(fuori)
    return fuori


# ---- il documento dell'AI, una busta per pezzo
_CARTELLINO = re.compile(r"\W{0,4}(?:busta|etichetta|lettera|famiglia|casa|destinatario)\s?(?:n\W{0,2})?\d{1,3}\W{0,3}")
_PRIMA_DEL_NOME = re.compile(r"\s{0,8}(?:(?:busta|etichetta|lettera)\s(?:n\W{0,2})?\d{1,3}\s?[:.)–-]?\s{0,3}|destinatari\w\s?:\s?|[-•*–—]\s{1,3}|\d{1,3}\s?[.)]\s{0,3})?[*_]{0,3}", re.I)
_TITOLI = frozenset("famiglia famiglie fam sig sigg sigra signor signora signori gentile gentili gent gentmo gentma mo ma ra egr egregio spett dott dottssa dr avv ing prof e ed la alla il i gli ai al per de di".split())
_NON_E_UNA_BUSTA = re.compile(r"\bmittent|\bsender\b|\bmitt\b")
_A_PARTE = re.compile(r"\b(?:a mano|esclus\w+|di persona|non (?:\w+ )?sped\w+|da consegnare|rest\w+ fuori)\b")
_LETTERA = re.compile(r"\b(?:caro|cara|cari|gentil\w|vi aspettiamo|siamo lieti|abbiamo il piacere)\b")


def _inizi(righe: list[str]) -> list[int]:
    """Da quale riga comincia ogni busta, quando fra l'una e l'altra non c'e' una riga vuota."""
    vie = [(i, m.start()) for i, r in enumerate(righe) if (m := _UNA_STRADA.search(liscio(r)))]
    if len(vie) < 2:
        return [0]
    fuori, prima = {0}, -1
    for i, dove in vie:
        da = i if re.search(r"[^\W\d_]{2}", righe[i][:dove]) else max(i - 1, prima + 1)
        fuori.add(da - 1 if da - 1 > prima and _CARTELLINO.fullmatch(liscio(righe[da - 1])) else da)
        prima = i
    return sorted(fuori)


def _unita(testo: str) -> list[dict]:
    fuori, pezzi = [], re.split(r"(\n[ \t\r]*\n\s*)", testo)
    for k in range(0, len(pezzi), 2):
        righe, sep = pezzi[k].split("\n"), pezzi[k + 1] if k + 1 < len(pezzi) else ""
        inizi = [*_inizi(righe), len(righe)]
        fuori += [{"t": "\n".join(righe[da:a]), "sep": "\n" if a < len(righe) else sep} for da, a in zip(inizi, inizi[1:])]
    return fuori


def _nome_prima(t: str, via: int, noti: set) -> tuple[int, int] | None:
    """Dove sta il nome, subito prima della via: una riga, o piu' d'una. None = li' c'e' un'altra cosa."""
    fine = ls = len(t[:via].rstrip(" \t\r\n,;:|–—-•*_→"))
    da = None
    while ls > 0:
        ls = t.rfind("\n", 0, ls - 1 if da is not None else ls) + 1
        riga = t[ls:fine if da is None else t.find("\n", ls)]
        salta = _PRIMA_DEL_NOME.match(riga).end()
        parole = [q for q, _da, _a in _parole(riga[salta:])]
        ignote = [q for q in parole if q not in noti and q not in _TITOLI]
        if not any(q in noti for q in parole) or len(ignote) > 1 or any(re.fullmatch(_COSA, q) for q in ignote):
            break
        da = ls + salta
    return None if da is None else (da, fine)


def _indice(b: dict) -> dict:
    """Le parole dei nomi, di chi sono, e le vie: per non ripassare tutto l'elenco a ogni busta."""
    di_chi, vie = {}, {}
    for n, g in enumerate(b["gente"]):
        for q in set(g["parole"]):
            di_chi.setdefault(q, []).append(n)
    for k, p in enumerate(b["posti"]):
        vie.setdefault(p["base"], []).append(k)
    return {"noti": {q for q in di_chi if len(q) > 1}, "di_chi": di_chi, "vie": vie, "lunghe": sorted({len(v.split()) for v in vie}, reverse=True)}


def _leggi(u: dict, b: dict, ind: dict) -> None:
    """Di quale casa e' quella busta, a chi, e che cosa c'e' in piu'. u["posto"] None = non e' una busta (un titolo, il mittente, una nota); u["dubbio"] = non si capisce."""
    u |= {"posto": None, "dubbio": False, "chi": set(), "extra": ""}
    parole = _parole(u["t"])
    fila = f" {' '.join(q for q, _da, _a in parole)} "
    c_e = lambda x: bool(x) and f" {x} " in fila  # noqa: E731
    sole = [q for q, _da, _a in parole]
    trovate = {v: i for n in ind["lunghe"] for i in range(len(sole) - n, -1, -1) if (v := " ".join(sole[i:i + n])) in ind["vie"]}
    trovate = [v for v in trovate if not any(v != w and f" {v} " in f" {w} " for w in trovate)]   # «via Roma 12 int 3» c'e' anche in «via Roma 12»: vale la piu' lunga
    if not trovate or _NON_E_UNA_BUSTA.search(liscio(u["t"])):
        return
    base, posti = trovate[0].split(), [k for v in trovate for k in ind["vie"][v]]
    i = next(i for i in range(len(sole)) if sole[i:i + len(base)] == base)
    u["via"] = (parole[i][1], parole[i + len(base) - 1][2])
    if not (nome := _nome_prima(u["t"], u["via"][0], ind["noti"])):   # «Nota: il nuovo indirizzo di Ugo Conti è via…»
        return
    nel_nome = [q for q, da, _a in parole if nome[0] <= da < nome[1]]
    u["chi"] = {n for q in nel_nome for n in ind["di_chi"].get(q, ()) if set(b["gente"][n]["parole"]) <= set(nel_nome)}
    cap = {q for q, _da, _a in parole if re.fullmatch(r"\d{5}", q)}
    posti = [k for k in posti if not (b["posti"][k]["cap"] and cap and b["posti"][k]["cap"] not in cap)]
    for prova in (lambda p: c_e(p["cap"]) or c_e(p["citta"]), lambda p: c_e(p["dett"]), lambda p: u["chi"] & {*p["gente"], *p["fuori"], *p["vecchi"]}):
        posti = [k for k in posti if prova(b["posti"][k])] or posti
    if len(posti) != 1:
        u["dubbio"] = bool(posti)
        return
    p = b["posti"][posti[0]]
    suoi, fine = {*p["dett"].split(), p["cap"], p["cap"].lstrip("0"), *p["citta"].split(), p["prov"], "italia"}, u["via"][1]
    u["luogo"] = None
    for q, da, a in parole[i + len(base):]:
        if q not in suoi:
            break
        u["luogo"], fine = da if u["luogo"] is None and q not in p["dett"].split() else u["luogo"], a
    fine += len(re.match(r"\)?[*_]{0,3}", u["t"][fine:])[0])
    extra = u["t"][fine:].strip(" \t\r\n,;:|–—-")
    if (p["cap"] or p["citta"]) and not any(map(c_e, (p["cap"], p["cap"].lstrip("0"), p["citta"]))) and extra and not re.match(r"(?i)\W{0,3}(?:tel|cell?|mob|e-?mail|\+?\d)", extra):   # stessa via e stesso numero, ma in un'altra citta': e' un altro posto
        return
    if len(extra) > 160 or _UNA_STRADA.search(liscio(extra)):
        u["dubbio"] = True
        return
    u |= {"posto": posti[0], "nome": nome, "fine": fine, "extra": extra}


def _sbagli(unita: list[dict], b: dict) -> tuple[list[str], list[int]] | None:
    """(che cosa e' dimostrato sbagliato, le case che mancano del tutto). None = non si capisce, e non si tocca. In ogni busta «va»: la casa dove va davvero (None = non ci va)."""
    buste_, gente, male = [u for u in unita if u["posto"] is not None], b["gente"], []
    if any(u["dubbio"] for u in unita) or len({u["posto"] for u in buste_}) * 2 < len(b["case"]) or _altro_foglio(unita, b):
        return None
    for u in buste_:
        p, chi = b["posti"][u["posto"]], [gente[n] for n in u["chi"]]
        u["va"] = u["posto"] if p["gente"] else None
        if chi and not any(g["dentro"] for g in chi) or not chi and not p["gente"] and p["fuori"] and not p["vecchi"]:
            male.append("c'era una busta per chi resta fuori")
            u["rifai"] = True
        elif p["vecchi"] and (chi and all(g["vecchio"] == u["posto"] for g in chi) or not chi and not p["gente"] and not p["fuori"]):
            nuove = {g["casa"] for g in (chi or [gente[n] for n in p["vecchi"]]) if g["dentro"]}
            if len(nuove) != 1:
                return None
            male.append("c'era un indirizzo vecchio")
            u |= {"va": nuove.pop(), "rifai": True}
        elif u["va"] is None:
            return None
    sane, visti = [u["va"] for u in buste_ if u["va"] is not None and not u.get("rifai")], {u["va"] for u in buste_} - {None}
    male += ["c'erano due buste per la stessa casa"] * (len(set(sane)) < len(sane))
    doc = f" {' '.join(_segno(u['t']) for u in unita)} "
    nominati = _altrove(buste_, visti, doc, b) if len(visti) < len(b["case"]) else set()
    mancano = [x["posto"] for x in b["case"] if x["posto"] not in visti and f" {x['base']} " not in doc and not any(n in nominati for n in x["gente"])] if len(visti) * 2 > len(b["case"]) else []
    return male + ["mancava un indirizzo"] * bool(mancano), mancano


def _altro_foglio(unita: list[dict], b: dict) -> bool:
    """Le lettere intere (fra un indirizzo e l'altro c'e' scritto dell'altro), o le buste e sotto il riepilogo: chi c'e' due volte ci deve stare."""
    dove = [i for i, u in enumerate(unita) if u["posto"] is not None]
    in_mezzo = sum(u["posto"] is None and bool(re.search(r"[^\W\d_]{2}", u["t"])) for u in unita[dove[0]:dove[-1]]) if dove else 0
    per: dict[int, list[set]] = {}
    for i in dove:
        per.setdefault(unita[i]["posto"], []).append(unita[i]["chi"])
    ripetute = sum(any(x == y or {*b["posti"][k]["gente"]} in (x, y) for i, x in enumerate(chi) for y in chi[i + 1:]) for k, chi in per.items())
    return in_mezzo * 3 > len(dove) or ripetute > 1 and ripetute * 2 >= len(per)


def _altrove(buste_: list[dict], visti: set, doc: str, b: dict) -> set:
    """Chi nel documento c'e', ma non in una busta capita: il suo indirizzo puo' essere scritto in un altro modo, e non si dice che manca."""
    parole, detti = [g["parole"] for g in b["gente"]], {n for u in buste_ for n in u["chi"]}
    spiegate = {q for n in detti | {n for k in visti for n in b["posti"][k]["gente"]} for q in parole[n]}
    strane = set(doc.split()) - spiegate
    return {n for n, q in enumerate(parole) if n not in detti and ({*q[:1], *q[-1:]} & strane or f" {' '.join(q)} " in doc)}


def _rifatta(u: dict, x: dict, nomi: str, posto: bool, altre: list[str]) -> dict:
    """La stessa busta coi nomi giusti (e, se serve, l'indirizzo nuovo); quello che c'era in piu' resta, anche quello delle buste unite a questa."""
    t, (da, a), (via, fine_via) = u["t"], u["nome"], u["via"]
    capo = "\n" if "\n" in t[da:u["fine"]] else ", "
    fra = re.search(r"[^\w()]*$", t[fine_via:u["luogo"] or fine_via])[0] or capo   # fra la via e la citta', senza l'interno di quella di prima
    dove = t[via:u["fine"]] if not posto else x["via"] + (fra + x["luogo"] if x["luogo"] else "")
    nuovo = t[:da] + nomi + t[a:via] + dove + t[u["fine"]:].rstrip()
    for e in altre:
        if e and f" {_segno(e)} " not in f" {_segno(nuovo)} ":
            nuovo += capo + e
    return {**u, "t": nuovo}


def _nomi_giusti(tutte: list[dict], suoi: set) -> str:
    """Come li ha scritti l'AI, se sono quelli: «Gent.ma Ada Verdi e Ivo Verdi», o «Famiglia Verdi» su tutte. "" = li scrive l'app."""
    scritti = [u["t"][slice(*u["nome"])] for u in tutte]
    return next((s for s, u in zip(scritti, tutte) if u["chi"] == suoi), "") or ("" if len({_segno(s) for s in scritti}) > 1 or any(u["chi"] for u in tutte) else scritti[0])


def _corrette(unita: list[dict], b: dict, mancano: list[int]) -> list[dict]:
    """Gli stessi pezzi, con le buste giuste: cambiano solo quelle sbagliate."""
    casa, gruppi, fuori, ultima = {x["posto"]: x for x in b["case"]}, {}, [], None
    for u in unita:
        if u["posto"] is not None:
            gruppi.setdefault(u["va"], []).append(u)
    for u in unita:
        if u["posto"] is None:
            fuori.append(u)
            continue
        tutte = gruppi[u["va"]]
        if u["va"] is None or u is not next((y for y in tutte if not y.get("rifai")), tutte[0]):
            if fuori and fuori[-1]["posto"] is not None and fuori[-1]["dove"] == u["dove"] and len(u["sep"]) > len(fuori[-1]["sep"]):   # la riga vuota che c'era dopo resta
                fuori[-1] = {**fuori[-1], "sep": u["sep"]}
            continue
        x = casa[u["va"]]
        suoi = {*x["gente"]}
        if len(tutte) > 1 or u.get("rifai"):
            u = _rifatta(u, x, _nomi_giusti(tutte, suoi) or x["nomi"], u["posto"] != u["va"], [y["extra"] for y in tutte if y is not u and (not y["chi"] or y["chi"] & suoi)])
        elif u["chi"] - suoi and any(b["gente"][n]["casa"] in mancano for n in u["chi"]):   # «Ada, Ivo e Pio», e Pio sta in un'altra casa
            u = _rifatta(u, x, x["nomi"], False, [])
        fuori.append(u)
        ultima = len(fuori) - 1
    fra = next((x["sep"] for x, y in zip(unita, unita[1:]) if x["posto"] is not None and y["posto"] is not None and x["sep"]), "\n\n")
    for k in mancano if ultima is not None else []:
        u = fuori[ultima]
        da = 0 if u.get("intera") else _sopra(u)
        vuota = {**u, "t": u["t"][da:u["fine"]], **{y: tuple(z - da for z in u[y]) for y in ("nome", "via")}, "luogo": u["luogo"] and u["luogo"] - da, "fine": u["fine"] - da}
        fuori[ultima:ultima + 1] = [{**u, "sep": fra}, _rifatta(vuota, casa[k], casa[k]["nomi"], True, [])]
        ultima += 1
    return _in_ordine(unita, [_zeri(u, b) for u in fuori])


def _zeri(u: dict, b: dict) -> dict:
    """«153 Roma» e' 00153: un Excel gli zeri davanti li perde."""
    cap = "" if u["posto"] is None else b["posti"][u["posto"]]["cap"]
    return u if not cap.startswith("0") else {**u, "t": re.sub(rf"(?m)(^|[,;–-] ?){cap.lstrip('0')}(?= [^\W\d_])", lambda m: m[1] + cap, u["t"])}


def _in_ordine(prima: list[dict], dopo: list[dict]) -> list[dict]:
    """«1.», «Busta 2», «Totale: 8 buste»: i numeri tornano anche dopo."""
    conta = re.compile(r"(?i)^(\W{0,4}(?:(?:busta|etichetta|lettera)\s(?:n\W{0,2})?)?)(\d{1,3})(?=\s?[.):–-]|\s?$|\s?\n)")
    numeri = [m[2] for u in prima if u["posto"] is not None and (m := conta.match(u["t"]))]
    quante, adesso = sum(u["posto"] is not None for u in prima), sum(u["posto"] is not None for u in dopo)
    in_fila, n, fuori = numeri == [str(i + 1) for i in range(quante)], 0, []
    for u in dopo:
        if u["posto"] is not None and in_fila:
            n += 1
            u = {**u, "t": conta.sub(lambda m, n=n: f"{m[1]}{n}", u["t"], count=1)}
        elif u["posto"] is None and len(u["t"]) < 200:
            u = {**u, "t": re.sub(rf"(?i)(?<!\d)(?:(?<=totale )|(?<=totale: )|(?<=buste: )|(?=\d+ (?:bust|famigli|indirizz|etichett|letter))){quante}(?!\d)", str(adesso), u["t"])}
        fuori.append(u)
    return fuori


def _apri(a: dict, ind: dict) -> tuple[list[dict], list | None] | None:
    """(i pezzi, le sezioni) del documento. None = fatto in un modo che qui non si sa rimettere insieme."""
    sezioni, unita = a.get("sezioni"), []
    if isinstance(a.get("testo"), str):
        unita += [{**u, "dove": None} for u in _unita(a["testo"])]
    if isinstance(sezioni, str) and sezioni[:1] == "[":
        try:
            sezioni = json.loads(sezioni)
        except (ValueError, RecursionError):
            return None
    for i, s in enumerate(sezioni if isinstance(sezioni, list) else []):
        titolo, testo = (str(s.get("titolo") or ""), s.get("testo") or "") if isinstance(s, dict) else ("", s)
        if not isinstance(testo, str):
            return None
        pezzi = _unita(testo)
        sola = sum(bool(_UNA_STRADA.search(liscio(u["t"]))) for u in pezzi) == 1 and titolo and "\n" not in titolo
        if sola and (_CARTELLINO.fullmatch(liscio(titolo)) or _nome_prima(titolo + "\n", len(titolo) + 1, ind["noti"])):   # il nome e' il titolo della sezione: la busta e' tutta la sezione
            unita.append({"t": f"{titolo}\n{testo}", "sep": "", "dove": i, "intera": True})
        else:
            unita += [{**u, "dove": i} for u in pezzi]
    return unita, sezioni if isinstance(sezioni, list) else None


def _richiudi(a: dict, sezioni: list | None, prima: list[dict], dopo: list[dict]) -> dict:
    nuovo = dict(a)
    insieme = lambda dove: "".join(u["t"] + u["sep"] for u in dopo if u["dove"] == dove).rstrip()  # noqa: E731
    if isinstance(a.get("testo"), str):
        nuovo["testo"] = insieme(None)
    if sezioni is None:
        return nuovo
    fuori = []
    for i, s in enumerate(sezioni):
        s = s if isinstance(s, dict) else {"titolo": "", "testo": s}
        if any(u["dove"] == i and u.get("intera") for u in prima):
            fuori += [{**s, "titolo": (x := u["t"].partition("\n"))[0], "testo": x[2]} for u in dopo if u["dove"] == i]
        elif (testo := insieme(i)) or not str(s.get("testo") or "").strip():
            fuori.append({**s, "testo": testo})
    return nuovo | {"sezioni": fuori}


def _letta(unita: list[dict], b: dict, ind: dict) -> tuple[list[dict], list[str], list[int]] | None:
    """(i pezzi letti, che cosa e' sbagliato, le case che mancano). None = non si capisce."""
    fuori: list[dict] = []
    for u in unita:
        _leggi(u, b, ind)
        if u["posto"] is not None and (da := _sopra(u)) and not u.get("intera"):   # un titolo attaccato alla prima busta non e' suo
            fuori.append({**u, "t": u["t"][:da - 1], "sep": "\n", "posto": None, "dubbio": False})
            _leggi(u := {**u, "t": u["t"][da:]}, b, ind)
        if u["posto"] is not None and fuori and fuori[-1]["posto"] is None and _NON_E_UNA_BUSTA.search(sopra := liscio(fuori[-1]["t"])) and not _UNA_STRADA.search(sopra):   # «Mittente:», e sotto chi spedisce
            u["posto"] = None
        fuori.append(u)
    return (fuori, *esito) if (esito := _sbagli(fuori, b)) else None


def _sopra(u: dict) -> int:
    """Da dove comincia la busta: la riga del nome, o il «Busta 4» che le sta sopra."""
    riga = u["t"].rfind("\n", 0, u["nome"][0]) + 1
    su = u["t"].rfind("\n", 0, max(riga - 1, 0)) + 1
    return su if riga and _CARTELLINO.fullmatch(liscio(u["t"][su:riga - 1])) else riga


def _tabella(tab, b: dict, ind: dict) -> tuple[list, list[str], bool] | None:
    """Una riga per busta: quelle della stessa casa diventano una, quelle di chi resta fuori se ne vanno. None = non si tocca."""
    if not isinstance(tab, list) or not all(isinstance(r, list) for r in tab):
        return None
    celle = [["" if c is None else " ".join(str(c).split()) for c in r] for r in tab]
    unita = [{"t": "\n".join(r), "sep": "", "riga": i} for i, r in enumerate(celle)]
    if not (esito := _letta(unita, b, ind)) or not esito[1] or esito[2] or any("vecchio" in x for x in esito[1]):
        return None
    unita = esito[0]
    fuori, per = [], {}
    for u in unita:
        if u["posto"] is None:
            fuori.append(tab[u["riga"]])
        elif u["va"] is not None and not u.get("rifai"):
            per.setdefault(u["va"], []).append(u)
            fuori += [u] if len(per[u["va"]]) == 1 else []
    unite = {k: _righe_unite([celle[u["riga"]] for u in us], next(x for x in b["case"] if x["posto"] == k)) for k, us in per.items() if len(us) > 1}
    return None if None in unite.values() or len(per) < len({u["va"] for u in unita if u["posto"] is not None} - {None}) else ([r if isinstance(r, list) else unite.get(r["va"]) or tab[r["riga"]] for r in fuori], esito[1], len(per) == len(b["case"]))


def _righe_unite(righe: list[list[str]], x: dict) -> list[str] | None:
    """Casella per casella: uguali, una volta; i nomi insieme; il resto uno dopo l'altro. None = non si sa come."""
    nomi, cognomi, fuori = {_segno(n) for n, _c in x["chi"]}, {_segno(c) for _n, c in x["chi"] if c}, []
    interi = {_segno(" ".join(filter(None, y))) for c in x["chi"] for y in (c, c[::-1])}
    for colonna in zip(*righe):
        diversi = list({_segno(v): v for v in colonna[::-1] if v}.values())[::-1]
        segni = {_segno(v) for v in diversi}
        if len(diversi) < 2 or len({_segno(v.replace(",", "")) for v in diversi}) == 1:
            fuori.append(diversi[0] if diversi else "")
        elif segni <= interi:
            fuori.append(x["nomi"])
        elif segni <= nomi and len(cognomi) < 2:
            fuori.append(" e ".join(filter(None, [", ".join(diversi[:-1]), diversi[-1]])))
        elif segni & (nomi | cognomi) or all(re.fullmatch(r"\d{1,3}\.?", v) for v in diversi):   # due cognomi in una colonna a parte, o le righe numerate
            return None
        else:
            fuori.append(", ".join(diversi))
    return fuori


def metti(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Il documento con gli indirizzi: dove e' dimostrato sbagliato lo corregge l'app, e il resto resta com'e'. (gli argomenti, la nota, "")."""
    b = stato.get("stessa_casa")
    if not b or b["forma"] or b["nominati"] or _piano(a.get("formato")) not in _TIPI or a.get("azione") not in (None, "", "scrivi", "crea_file") or any(a.get(k) for k in ("in_fondo", "in_cima", "diapositive", "fogli")):
        return a, "", ""
    intero = liscio(nessuno_fuori._tutto(a)[:60_001])
    if len(intero) > 60_000 or _LETTERA.search(intero) or b["fuori"] and _A_PARTE.search(" ".join(intero.split())):   # non e' il foglio degli indirizzi: e' la lettera, o un'altra cosa
        return a, "", ""
    nuovo, male, tutte = _corretto(a, b, _indice(b))
    if not male:
        return a, "", ""
    return nuovo, (f"\nGLI INDIRIZZI LI HA MESSI L'APP, perche' {', '.join(dict.fromkeys(male))}: " + (f"adesso ce n'e' una per casa, {len(b['case'])} per {b['quanti']} persone" if tutte else "quello e' corretto, il resto e' come l'avevi scritto")
                   + (f"; fuori restano {', '.join(n for n, _v in b['fuori'][:30])}" if b["fuori"] else "") + ". Racconta questo, e non quello che avevi scritto tu."
                   + (" L'indirizzo nuovo, dalle note: " + "; ".join(b["nuovi"][:5]) + "." if b["nuovi"] else "") + (" Da dire: " + "; ".join(b["guarda"][:5]) + "." if b["guarda"] else "")), ""


def _corretto(a: dict, b: dict, ind: dict) -> tuple[dict, list[str], bool]:
    """(il documento corretto, che cosa c'era di sbagliato, adesso ci sono tutte); niente di sbagliato = va bene, o non si capisce. Quello corretto si rilegge: se non torna, resta quello dell'AI."""
    if not (aperto := _apri(a, ind)):
        return a, [], False
    unita, sezioni = aperto
    if a.get("tabella"):
        fatta = None if any(_UNA_STRADA.search(liscio(u["t"])) for u in unita) else _tabella(a["tabella"], b, ind)
        return ({**a, "tabella": fatta[0]}, fatta[1], fatta[2]) if fatta else (a, [], False)
    if not (esito := _letta(unita, b, ind)) or not esito[1]:
        return a, [], False
    unita, male, mancano = esito
    nuovo = _richiudi(a, sezioni, unita, _corrette(unita, b, mancano))
    if not (ora := _apri(nuovo, ind)) or not (riletto := _letta(ora[0], b, ind)) or riletto[1]:
        return a, [], False
    return nuovo, male, len({u["posto"] for u in riletto[0]} - {None}) == len(b["case"])
