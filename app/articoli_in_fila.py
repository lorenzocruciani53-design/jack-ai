"""«Togli dallo statuto l'articolo 5 e rinumera quelli dopo; nel testo ogni tanto c'è "vedi l'articolo tale", devono tornare anche quelli» (1/1/2027).

Statuti, regolamenti, contratti: togliere un articolo e' un lavoro da computer. Un numero sbagliato in mezzo a undici articoli non lo vede nessuno, e l'AI riscriveva tutto il documento a mano. Qui:
- chiesto_via():  quale articolo (o punto, clausola, capitolo) vuole tolto, e se vuole gli altri in fila;
- senza():        le righe nuove: via quell'articolo, un numero in meno a quelli dopo, e i rimandi che tornano. «L'articolo 36 del Codice civile» non e' di questo documento, e resta;
- prepara(), nota(), sua(), fermo():  la chiamata gia' pronta per l'AI, e chi riscrive tutto a mano si ferma una volta.
Se i numeri non sono in fila, o non si capisce dove finisce l'articolo, non si fa niente e decide l'AI. Sta sul server."""
from __future__ import annotations

import json
import re

from . import originale_resta
from .quale_riga import liscio

PRONTO = "PRONTO"
TIPI = (".docx", ".docm", ".odt", ".txt", ".md")
_CHE = r"articol[oi]|artt?\.?|clausol[ae]|punt[oi]|capitol[oi]|paragraf[oi]|§|article|clause|section|chapter"
_NUMERI = {"primo": 1, "secondo": 2, "terzo": 3, "quarto": 4, "quinto": 5, "sesto": 6, "settimo": 7, "ottavo": 8, "nono": 9, "decimo": 10, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12}
_TOGLI = r"(?:togli|tolg|elimin|cancell|lev|rimuov|abol|sopprim|via|remov|delet)\w*"
_QUALE = rf"(?:l'|il |la |lo |the )?(?P<che>{_CHE}) ?(?:numero |n\.? ?)?(?P<n>\d{{1,3}}|{'|'.join(_NUMERI)})\b"
_IN_FILA = re.compile(r"\b(?:ri-?numer\w*|renumber\w*|numerazion\w*|scal(?:a|are|ano|ino|ali)\b|(?:rimett|mett|sistem|aggiust|corregg)\w* (?:\w+ ){0,4}(?:numer\w+|in fila)|(?:i|gli altri|tutti i) numeri (?:\w+ ){0,3}(?:tornino|tornano|devono|giust\w|in fila|a posto))\b")
_PAROLE = {"articolo": r"(?:articol[oi]|artt?\.?|article)", "clausola": r"(?:clausol[ae]|clause)", "punto": r"punt[oi]", "capitolo": r"(?:capitol[oi]|cap\.?|chapter)", "paragrafo": r"(?:paragraf[oi]|par\.?|§§?|section)"}
_TITOLO = {"articolo": r"(?:articolo|art\.?|article)", "clausola": r"(?:clausola|clause)", "punto": r"punto", "capitolo": r"(?:capitolo|cap\.?|chapter)", "paragrafo": r"(?:paragrafo|par\.?|§|section)"}   # uno solo: «artt. 2-3» non e' un titolo
_LEGGE = (r"cod(?:ice|\.)|c\.? ?c\.?\b|c\.? ?p\.?\b|legge\b|l\. ?\d|d\.? ?lgs|d\.? ?l\.|d\.? ?p\.? ?r|decreto|costituzione|gdpr|regolamento (?:ue|europeo|\(ue\)|comunale|edilizio|di polizia)|direttiva|ccnl|contratto collettivo|testo unico|t\.? ?u\.?\b|trattato|"
          r"statuto (?:dei|comunale|della regione)|(?:contratto|accordo|convenzione|capitolato|polizza|bando|atto|regolamento|statuto|verbale) (?:con|di|del|dello|della|dell'|dei|delle|degli|tra|fra|n\.|nazionale|regionale|provinciale)\b")
# «L'articolo 36 del Codice civile», «l'art. 7, comma 2, della legge 383»: fra il numero e la legge ci stanno solo il comma, la lettera e gli altri numeri. «L'articolo 5 e, per il resto, la legge» parla di questo
_DI_FUORI = re.compile(rf"^(?:(?:\s?,)?\s?(?:e seguenti|e ss\.?|ss\.?|comm[ai]|co\.|lett(?:era|\.)|n\.|primo|secondo|terzo|quarto|ultimo|\d{{1,3}}|[a-z]\)|«?[a-z]»?(?=\s?,)|e|ed|o|bis|ter|quater)(?![\w])){{0,20}}(?:\s?,)?\s?\(?(?:(?:del|dello|della|dell'|dei|degli|delle|di|from the|of the)\s?(?:\w+ ){{0,2}}?)?(?:{_LEGGE})", re.I)
_LEGGE_PRIMA = re.compile(rf"(?:{_LEGGE})(?: (?!(?:e|ed|o|ma|come|secondo|si|vale|valgono|prevede|non|il|lo|la|i|gli|le)\b)[\w.'/-]{{1,20}}){{0,4}}\s?[,(:]\s?(?:all'|dall'|nell'|l'|agli |dagli |gli |al |il )?$", re.I)
_TRA = r"(?:\s{0,2}(?:,|;|e|ed|o|od|oppure|-|–|al|a|fino all?'?|and|or|to)\s{0,2}(?:l'|il |la |all'|dell'|the )?)"
_DOPO = r"(?=\s{0,2}(?:$|[.,;:)\]»\"]|-|–|(?:e|ed|o|od|oppure|a|al|and|or|to|del|dello|della|dell'|dei|di|si|non|è|sono|che|per|in|vale|valgono|dice|dicono|hanno|ha|prevede|prevedono|resta|restano)\b))"   # «l'articolo 4, 5 giorni prima»: i giorni non sono un articolo
_ORDINALI = {"primo": 1, "secondo": 2, "terzo": 3, "quarto": 4, "quinto": 5, "sesto": 6, "settimo": 7, "ottavo": 8, "nono": 9, "decimo": 10, "undicesimo": 11, "dodicesimo": 12, "tredicesimo": 13, "quattordicesimo": 14, "quindicesimo": 15, "sedicesimo": 16, "diciassettesimo": 17, "diciottesimo": 18, "diciannovesimo": 19, "ventesimo": 20}


def chiesto_via(chiesto) -> tuple[str, int] | None:
    """(«articolo», 5). None = non l'ha chiesto, ne vuole togliere piu' d'uno, o vuole togliere un pezzo dell'articolo e non l'articolo."""
    piano = liscio(str(chiesto or "")[:5000]).replace("’", "'")
    trovati = {(next(k for k, v in _PAROLE.items() if re.fullmatch(v, m["che"])), int(n) if (n := m["n"]).isdigit() else _NUMERI[n]) for m in _trova(piano)}
    if len(trovati) != 1 or any(_E_UN_ALTRO.match(piano[m.end("n"):]) for m in _trova(piano)) or _NON_IN_FILA.search(piano):
        return None   # «gli articoli 5 e 6», «l'articolo 5 bis», «senza rinumerare»
    che, n = trovati.pop()
    for m in re.finditer(rf"(?:\be |, ?)(?:anche |pure |poi )?(?:l'|il |la |lo )?{_PAROLE[che]} ?(\d{{1,3}})\b(?! (?:\w+ )?(?:divent|passa|sara|deve|va a))", piano):
        if int(m[1]) != n:
            return None   # «l'articolo 2, che e' doppio, e l'articolo 4»
    return (che, n) if _IN_FILA.search(piano) else None


# Fra «togli» e l'articolo ci sta da dove («dallo statuto del circolo»), non un'altra cosa: «togli il comma 3 dell'articolo 3», «togli i rimandi all'articolo 5» (1/1/2027)
_UN_PEZZO = r"(?:parol\w*|fras[ei]|rig[ah]\w*|comm[ai]|rimand\w*|riferiment\w*|titol[oi]|dat[ae]|nom[ei]|numer[oi]|letter[ae]|capovers[oi]|period[oi]|quell[oaie]|cos[ae]|parte|parti|pezz[oi]|test[oi]|virgol\w|paragraf[oi]|punt[oi]|articol[oi]|che|e|ed|ma|poi|word|words|line|lines|sentence|reference|references)"
_FRA = rf"(?:(?:me|mi|ce|ci|gli|lo|la|li|pure|anche|proprio|via|allora|adesso|ora|subito|please|out|tutto|tutta|intero|intera|completamente|del tutto|(?:da|dal|dallo|dalla|dall'|dai|dagli|dalle|nel|nello|nella|nell'|in|from|of) ?(?:(?!{_UN_PEZZO}\b)[\w.'-]+ ){{1,8}}?),? ?)*"
_MIO = r"(?<!['’])(?<!\bdel )(?<!\bdal )(?<!\bal )(?<!\bnel )(?<!\bsul )(?<!\bcol )(?<!della )(?<!dalla )(?<!alla )(?<!nella )(?<!sulla )(?<!\bdi )"
_VIA_1 = re.compile(rf"\b{_TOGLI}\b,? ?{_FRA}{_MIO}{_QUALE}")
_VIA_2 = re.compile(rf"\b{_MIO}{_QUALE}(?:(?! {_UN_PEZZO}\b)[^.;!?\n]){{0,60}}?\b(?:va |da |deve essere |e da )?(?:togliere|tolto|tolta|eliminar\w|eliminat\w|cancellar\w|cancellat\w|levat\w|levar\w|abolit\w|removed|deleted)\b(?! (?:il|lo|la|i|gli|le|un|uno|una|the|a) |\s?l')")
_E_UN_ALTRO = re.compile(r" ?(?:(?:,|e|ed|and|o|od|or|-|–|/|a|al|fino a|fino al|fino all'|to) ?(?:all'|l'|il |la |anche |pure )*(?:" + _CHE + r")? ?(?:\d{1,3}\b|(?:" + "|".join(_NUMERI) + r")\b)|-? ?(?:bis|ter|quater)\b|[.,]\d| (?:del|dello|della|dell'|dei) ?(?:" + _CHE + r")\b)")
_NON_IN_FILA = re.compile(r"\b(?:non|senza|not|without|don'?t) (?:\w{2,5} ){0,2}(?:ri-?numer|renumber|(?:cambi|tocc|modific|sistem|aggiust|touch|chang)\w* (?:\w+ ){0,2}numer)|\b(?:la numerazione|i numeri|gli altri numeri) (?:\w+ ){0,2}(?:lasci\w*|rest\w*|rimang\w*|non (?:cambi|tocc)\w*)")


def _trova(piano: str):
    return [*_VIA_1.finditer(piano)] or [*_VIA_2.finditer(piano)]


def _titoli(righe: list[str], parola: str) -> list[tuple[int, int]]:
    """[(riga, numero)] dei titoli: «Articolo 5 - La quota», «Art. 5», e per i punti anche «5. La quota»."""
    come = re.compile(rf"\s{{0,6}}(?:#{{1,4}}\s+)?(?:\*\*)?{_TITOLO[parola]}\s{{0,3}}(?:n\.?\s?)?(\d{{1,3}})(?!\d)(?![\w-]*\s?(?:bis|ter|quater))\s{{0,3}}(?=$|[-–—](?!\s?\d)|[:.)*(]|(?-i:[A-ZÀ-Ý\"«]))", re.I)
    fuori = [(i, int(m[1])) for i, r in enumerate(righe) if len(r) < 200 and (m := come.match(r))]
    if not fuori and parola != "articolo":
        nudo = re.compile(r"\s{0,6}(?:#{1,4}\s+)?(?:\*\*)?(\d{1,3})\s?[.)]\s+\S")
        fuori = [(i, int(m[1])) for i, r in enumerate(righe) if (m := nudo.match(r))]
    return fuori


def senza(righe: list[str], parola: str, n: int) -> tuple[list[str], list[str], int] | None:
    """(le righe nuove, le righe dove si nominava proprio quello tolto, quanti rimandi sono cambiati). None = non si capisce."""
    titoli = _titoli(righe, parola)
    numeri = [k for _i, k in titoli]
    if len(numeri) < 2 or numeri != list(range(numeri[0], numeri[0] + len(numeri))) or numeri[0] not in (0, 1) or n not in numeri or n == numeri[-1]:
        return None   # l'ultimo: dove finisce non si sa, sotto possono esserci le firme
    if any(re.search(rf"\b{_PAROLE[parola]}\s?\d+\s?-?\s?(?:bis|ter|quater)\b", r, re.I) for r in righe):
        return None
    k, ultimo = numeri.index(n), numeri[-1]
    da, a = titoli[k][0], titoli[k + 1][0]
    if sotto := next((i for i in range(da + 1, a) if re.match(r"\s{0,6}(?:#{1,4}\s+)?(?:\*\*)?(?:titolo|capo|sezione|parte|allegat\w)\s+(?:[IVXLC]+|\d+|[A-Z])\b", righe[i], re.I)), None):
        a = sotto   # «CAPO III», fra un articolo e l'altro: resta
    capi, rotti, quanti = {i for i, _n in titoli}, [], 0
    rimando = re.compile(rf"(?<![\w.]){_PAROLE[parola]}\s{{0,3}}(?:n\.?\s?|(?:da|dal|dall'|dallo|from)\s?(?=\d{{1,3}}\s(?:a|al|all'|fino|to)\b))?\d{{1,3}}(?![\d])(?:{_TRA}\d{{1,3}}(?![\d]){_DOPO})*", re.I)
    a_parole = re.compile(rf"(?<![\w.])(?:({_PAROLE[parola]}\s{{1,3}})({'|'.join(_ORDINALI)})|({'|'.join(_ORDINALI)})(\s{{1,3}}{_PAROLE[parola]}))(?!\w)", re.I)
    in_cima = " ".join(liscio(r) for r in righe[:titoli[0][0] + 1])[:600]
    suo_nome = re.compile(r"^\s?,?\s?(?:del|dello|della|dell')\s?(?:presente |nostro |nostra )?(contratto|accordo|convenzione|capitolato|polizza|bando|atto|regolamento|statuto|verbale)\b", re.I)

    def di_un_altro(r: str, da_: int, a_: int) -> bool:
        """Il rimando e' alla legge, o a un altro documento («l'articolo 4 del regolamento interno», in uno statuto)."""
        dopo = r[a_:a_ + 90]
        q = suo_nome.match(dopo)
        if q and ("present" in q[0].lower() or "nostr" in q[0].lower()):
            return False
        return bool(_DI_FUORI.match(dopo) or _LEGGE_PRIMA.search(r[max(0, da_ - 90):da_]) or q and q[1].lower() not in in_cima)

    un_numero = re.compile(r"\d{1,3}")
    nudi = not any(re.match(rf"\s{{0,6}}(?:#{{1,4}}\s+)?(?:\*\*)?{_PAROLE[parola]}", righe[i], re.I) for i, _n in titoli)

    def meno(m) -> str:
        return str(int(m[0]) - 1) if n < int(m[0]) <= ultimo else m[0]

    fuori = []
    for i, r in enumerate(righe):
        if da <= i < a:
            continue
        pezzi, dove, mio = [], 0, False
        if i in capi:   # il titolo: solo il suo numero
            t = un_numero.search(r)
            pezzi, dove = [r[:t.start()], meno(t)], t.end()
        for m in rimando.finditer(r, dove):
            if di_un_altro(r, m.start(), m.end()) or nudi and parola != "punto":
                continue
            suoi = [int(x) for x in un_numero.findall(m[0])]
            mio = mio or n in suoi
            nuovo = un_numero.sub(meno, m[0])
            quanti += nuovo != m[0]
            pezzi += [r[dove:m.start()], nuovo]
            dove = m.end()
        intera = "".join(pezzi) + r[dove:]
        if i not in capi and not (nudi and parola != "punto"):   # «l'articolo quarto», «il quinto articolo»
            pezzi, dove = [], 0
            for m in a_parole.finditer(intera):
                k_ = _ORDINALI[(m[2] or m[3]).lower()]
                mio = mio or k_ == n and not di_un_altro(intera, m.start(), m.end())
                if not n < k_ <= ultimo or di_un_altro(intera, m.start(), m.end()):
                    continue
                era = m[2] or m[3]
                parola_nuova = next(x for x, v in _ORDINALI.items() if v == k_ - 1)
                parola_nuova = parola_nuova.upper() if era.isupper() else parola_nuova.capitalize() if era[0].isupper() else parola_nuova
                da_ = m.start(2) if m[2] else m.start(3)
                pezzi += [intera[dove:da_], parola_nuova]
                dove, quanti = da_ + len(era), quanti + 1
            intera = "".join(pezzi) + intera[dove:]
        if not nudi and not mio and i < titoli[0][0] and re.match(rf"\s{{0,6}}{n}\s?[.)]\s+\S", intera):
            mio = True   # «2. Gita a Lucca» nell'elenco in cima: la voce c'e' ancora
        fuori.append(intera)
        if mio:
            rotti.append(intera)
    return fuori, rotti, quanti


def prepara(stato: dict, chiesto, testi: dict[str, str]) -> dict | None:
    """{"dove", "in", "parola", "n", "rotti"}: il documento, e dove va quello nuovo. None = non serve."""
    if stato.get("articoli") or not stato.get("sul_pc") or not (via := chiesto_via(chiesto)):
        return None
    buoni = [(d, fatto) for d, t in list(testi.items())[:8] if str(d).lower().endswith(TIPI) and (fatto := senza(str(t or "").split("\n")[:4000], *via))]
    if len(buoni) != 1:
        return None
    dove, (_righe, rotti, quanti) = buoni[0]
    nuovo = originale_resta.nuovo(dove) if (resta := originale_resta.vuole(chiesto)) else dove
    stato["articoli"] = {"dove": dove, "in": nuovo, "resta": resta, "parola": via[0], "n": via[1], "rotti": [" ".join(r.split())[:160] for r in rotti], "rimandi": quanti, "fatto": ""}
    return stato["articoli"]


def chiamata(c: dict) -> tuple[str, dict]:
    return "pc_file_cambia", {"azione": "scrivi", "file": [c["in"]], "testo": PRONTO, **({} if c["resta"] else {"sostituisci": True})}


def nota(stato: dict) -> str:
    if not (c := stato.get("articoli")):
        return ""
    return (f"\n\n(Dall'app, non dall'utente) Il documento senza {c['parola']} {c['n']} e' gia' pronto: quelli dopo sono rinumerati, {c['rimandi']} rimandi nel testo sono corretti, e titoli, grassetti e intestazione restano com'erano. Non riscriverlo a mano: pc_file_cambia {json.dumps(chiamata(c)[1], ensure_ascii=False)}"
            + (f". Il file di adesso («{originale_resta.solo(c['dove'])}») resta com'e', come vuole l'utente. Se ha detto lui come chiamare quello nuovo, cambia solo il nome in «file»" if c["resta"] else "") + "."
            + (f" ATTENZIONE, dillo all'utente: l'{c['parola']} {c['n']} era nominato anche qui, e ora non c'e' piu': «" + "»; «".join(c["rotti"][:4]) + "». Quelle parole le decide lui." if c["rotti"] else ""))


def sua(stato: dict, azione: str, a: dict) -> bool:
    return bool(stato.get("articoli")) and azione == "scrivi" and "dati" not in a and bool(re.fullmatch(rf"\W*{PRONTO}\W*", str(a.get("testo") or "").strip()))


def ritira(stato: dict) -> None:
    """E' fatto: la promessa, che ha il nome scelto dall'app, non vale piu'."""
    for k in ("da_fare_lei", "manca_di_sicuro", "date_pronte"):
        if stato.get(k):
            stato[k] = [c for c in stato[k] if c[1].get("testo") != PRONTO]


def fermo(stato: dict, azione: str, a: dict) -> str:
    """Riscrive tutto lo statuto a mano, o cambia un numero alla volta: una volta si ferma. "" = si puo'."""
    c = stato.get("articoli")
    if not c or c["fatto"] or c.get("detto") or azione not in ("scrivi", "cambia_testo", "crea_file"):
        return ""
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    lungo = len(re.findall(rf"(?im)^\W{{0,6}}{_PAROLE[c['parola']]}\s?\d", str(a.get("testo") or ""))) >= 3
    if not lungo and not (azione == "cambia_testo" and file and liscio(originale_resta.solo(file[0])) == liscio(originale_resta.solo(c["dove"]))):
        return ""
    c["detto"] = True
    return f"NON SCRITTO ANCORA: il documento nuovo e' gia' pronto, con i numeri giusti e l'aspetto di prima. Mettilo con pc_file_cambia {json.dumps(chiamata(c)[1], ensure_ascii=False)}. Le altre modifiche falle dopo, su quel file. Se invece serve proprio questa, ripeti la stessa chiamata."
