"""I patti di chi chiede un testo: «in due frasi», «senza scrivere mi dispiace», «rispondi a questa mail» quando la mail non c'e' (24/12/2026).

Un'AI li legge e poi se li dimentica: nell'esame ne ha scritte tre invece di due, e «mi dispiace» in una lettera che doveva farne a meno. Prima il programma glielo
ripete accanto alla domanda (`nota`), poi controlla: le frasi di troppo le unisce da solo (`a_posto`), per le parole vietate fa riscrivere solo le frasi che le hanno
(`richiesta` e `scegli`). Se non si capisce, resta tutto com'era."""
from __future__ import annotations

import re

from . import campi, manuale, misura

TEMPO, GETTONI = 7, 500
_CONTATE = {"una": 1, "un'": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5}
_QUANTE_FRASI = re.compile(r"\b(?:in|con|massimo|max\.?|al massimo|non piu di|non oltre) (?:(?:sole|solo|sola|massimo|non piu di|circa) )?(?P<n>[1-5]|" + "|".join(_CONTATE) + r") (?:sole |sola |solo )?fras[ei]\b(?! fatt[ea])")
_RE_FRASE = re.compile(r"(?<=[.!?…])[ \t]+(?=[A-ZÀ-Þ«\"“(])")
_ABBREVIATA = re.compile(r"(?i)(?:\b(?:sig|sigg|sig\.ra|dott|dr|prof|avv|ing|arch|geom|es|ecc|art|n|nr|tel|pag|s|st|p|v|c|d|a|cfr|ca|min|max|via)|\A\W*\d{1,2})\.$")


def frasi_chieste(domanda: str) -> int:
    """Quante frasi al massimo («in due frasi» → 2), 0 se non l'ha detto. Lo si dice all'inizio o alla fine: in mezzo c'e' il testo."""
    t = campi._piatto((domanda or "")[:160] + " · " + (domanda or "")[160:][-100:])
    m = _QUANTE_FRASI.search(t)
    return (_CONTATE.get(m["n"]) or int(m["n"])) if m else 0


# ------------------------------------------------------------------------------------------------ le parole vietate
_CITATA = r"[«\"“'‘](?P<{0}>[^»\"”’\n]{{2,40}})[»\"”'’]"
_VIETA = re.compile(r"(?i)\b(?:senza (?:mai |piu |più )?(?:scriver\w*|usar\w*|dir\w*|metter\w*|nominar\w*|ripeter\w*|citar\w*)|non (?:usare|scrivere|dire|mettere|nominare|citare|voglio leggere|ci (?:devono|deve) (?:essere|stare)|ci (?:sia|siano)))"
                    r" (?:mai )?(?P<la>(?:la |le |il |i )?(?:parol[ae]|frase|frasi|termin[ei])(?: come)? )?(?:" + _CITATA.format("a") + r"|(?P<b>[^\s,.;:!?\n«\"“]+(?: [^\s,.;:!?\n]+){0,3}))")
_FINE = re.compile(r"(?i)\s(?:e|ed|o|ma|perch[eé]|perche'|n[eé]|quando|se|nel|nella|in|al|alla|per|con|che)\b.*$")
_NON_E_UNA_PAROLA = re.compile(r"(?i)^(?:che|cose?|troppo|troppe|troppi|niente|nulla|tutto|parolacce|parole|termini|frasi|bugie|il|lo|la|i|gli|le|un|una|quanto|quello|dove|come|perch[eé]|chi|se|nomi|numeri|"
                               r"[\w'’]+(?:arl[oaei]|erl[oaei]|irl[oaei]))\b")


_LA_PAROLA = re.compile(r"(?i)\bsenza (?:mai )?(?:la |le )?parol[ae] ")


def vietate(domanda: str, solo_dette: bool = False) -> list[str]:
    """Le parole che nel testo non ci devono essere, come le ha scritte: «senza scrivere mi dispiace» → ["mi dispiace"].
    solo_dette: quelle chiamate parole, o tra virgolette («senza usare il forno» in una ricetta non e' una parola da non scrivere)."""
    fuori = []
    for m in _VIETA.finditer(_LA_PAROLA.sub("senza usare la parola ", (domanda or "")[:700])):
        if solo_dette and not (m["la"] or m["a"]):
            continue
        detta = m["a"] or ""
        if not detta:
            detta = _FINE.sub("", " " + m["b"]).strip()
            if not m["la"] and (_NON_E_UNA_PAROLA.match(detta) or len(detta) < 3):   # «senza dire che sono malato», «senza scrivere troppo»: un modo, non una parola
                continue
        detta = detta.strip(" .,'’«»\"")
        if m["la"] and not m["a"] and (altra := re.match(r"(?i)[ ,]*(?:n[eé]|e|o|e neppure|e nemmeno|n[eé] (?:la )?(?:parola)?) +([a-zà-ù]{3,})(?=\s*(?:[.,;:!?]|$))", " " + (domanda or "")[:700].split(detta, 1)[-1])):
            fuori.append(altra[1])   # «che non ci sia la parola dolore ne male»
        if 2 <= len(detta) <= 40 and detta.lower() not in map(str.lower, fuori):
            fuori.append(detta)
    return fuori[:4]


def _c_e(parola: str, testo: str) -> bool:
    """La parola, o una della stessa famiglia: «senza la parola serenità», e nel testo c'e' «un sereno 2027» (24/12/2026)."""
    p = campi._piatto(parola)
    radice = "" if not p.isalpha() or len(p) < 5 else re.escape(p[:-3] if len(p) >= 8 else p[:-1])
    fine = r"(?:[aeio]|ezz\w+|os\w|ari\w?|a?ment\w+)?" if len(p) < 6 else r"\w{0,7}"
    return bool(re.search(r"(?<!\w)" + (radice + fine if radice else re.escape(p)) + r"(?!\w)", campi._piatto(testo)))


# ------------------------------------------------------------------------------------------------ il testo che non c'e'
_QUESTO_TESTO = re.compile(r"\b(?:quest[ao]|sta|sto|la seguente|il seguente|qui sotto|allegat[ao]) (?:\w+ )?(?:e-?mail|mail|messaggio|lettera|testo|articolo|sms|post|commento|recensione|contratto|documento|vocale)\b")
_CI_LAVORA = re.compile(r"\b(?:rispond\w*|risposta|corregg\w*|riassum\w*|traduc\w*|tradur\w*|sistem\w*|riscriv\w*|accorci\w*|migliora\w*|controlla\w*|spieg\w*|legg\w*|analizz\w*)\b")


def manca_il_testo(domanda: str, history=(), allegato: bool = False) -> bool:
    """«Rispondi a questa mail, digli che va bene» e la mail non c'e': ne' qui, ne' in un allegato, ne' nei messaggi di prima."""
    t = campi._piatto(domanda or "")
    if allegato or not 12 <= len(t) <= 220 or "http" in t or not (m := _QUESTO_TESTO.search(t)) or not _CI_LAVORA.search(t):
        return False
    if re.search(r"[«\"“\n]", (domanda or "").strip()) or re.search(r":\s*\S.{25,}", (domanda or "")[max(0, m.end() - 12):], re.S):   # c'e': tra virgolette, a capo, dopo i due punti
        return False
    return not any(isinstance(x.get("content"), str) and (len(x["content"]) > 180 or "![" in x["content"] or "📎" in x["content"]) for x in list(history or ())[-6:])


# ------------------------------------------------------------------------------------------------ chi ha perso una persona
_PER_UN_FUNERALE = re.compile(r"\b(?:discorso|elogio|parole|testo|lettera|ricordo|frase|pensiero|qualcosa|due righe|saluto|addio)\b[^.!?]{0,60}\b(?:funeral\w+|esequie|funebre|in chiesa per l'addio)\b|\bfuneral\w+ (?:di|del|della|dello|di mi[oa]) ")
_E_SUO = re.compile(r"\b(?:mi[oa]|nostr[oa]|miei|mie|babbo|papa|mamma)\b")

_NOTA_LUTTO = ("\n\n[Nota dell'app, da seguire senza citarla: chi scrive ha appena perso una persona cara. Prima del testo, anche se la forma qui sopra dice niente prima, una frase sola, "
               "breve e sincera, di vicinanza a chi scrive (per esempio «Mi dispiace tanto per tuo nonno.»). Nel testo solo quello che ha raccontato.]")
_NOTA_MANCA = ("\n\n[Nota dell'app, da seguire senza citarla: il testo di cui parla NON c'è, né qui né prima: l'ha dimenticato. Diglielo subito in una frase e chiedi di incollarlo qui o di mandarne "
               "la foto. Se quello che vuole dire è già chiaro («digli che va bene») aggiungi una bozza di una o due righe che vada bene comunque, dicendo di controllarla quando il testo c'è. "
               "Non inventare che cosa c'era scritto.]")


def nota(domanda: str, campo: str = "", history=(), allegato: bool = False) -> str:
    """Quello che ha chiesto e che un'AI si dimentica, ripetuto accanto alla domanda."""
    if not isinstance(domanda, str) or not domanda.strip():
        return ""
    if manca_il_testo(domanda, history, allegato):
        return _NOTA_MANCA
    detti = []
    if n := frasi_chieste(domanda):
        detti.append("una frase sola, con un punto solo" if n == 1 else f"{n} frasi, cioè {n} punti in tutto: se servono altre cose uniscile con la virgola")
    if campo != campi.CODICE and (no := vietate(domanda, campo != campi.TESTO)):
        detti.append("non deve comparire mai " + ", ".join(f"«{p}»" for p in no) + ", nemmeno in un'altra forma o per dire che non lo scrivi")
    fuori = f"\n\n[Nota dell'app, da seguire senza citarla: nel testo {'; '.join(detti)}.]" if detti else ""
    piana = campi._piatto(domanda[:400])
    return fuori + (_NOTA_LUTTO if campo == campi.TESTO and _PER_UN_FUNERALE.search(piana) and _E_SUO.search(piana) else "")


# ------------------------------------------------------------------------------------------------ dopo: si controlla
def _divise(testo: str) -> list[str]:
    pezzi = []
    for p in _RE_FRASE.split(testo.strip()):
        if pezzi and _ABBREVIATA.search(pezzi[-1]):
            pezzi[-1] += " " + p
        else:
            pezzi.append(p)
    return pezzi


def _minuscola(frase: str, domanda: str) -> str:
    """La prima lettera minuscola, se non e' un nome: «Rinnovo telefonico» si', «Roma» e «DVD» no."""
    parola = re.match(r"[\wÀ-ÿ'’]+", frase)
    if not parola or not frase[0].isupper() or frase[1:2].isupper() or parola[0].lower() not in manuale.vocabolario() or re.search(r"(?<=[\w,] )" + re.escape(parola[0]) + r"\b", domanda):
        return frase
    return frase[0].lower() + frase[1:]


def a_posto(domanda: str, risposta: str) -> str:
    """Chieste due frasi e scritte tre: le ultime diventano una sola, col punto e virgola. Solo in un testo di un paragrafo: in una mail non si sa quali contano."""
    n = frasi_chieste(domanda)
    dove = misura.dov_e(risposta) if n else None
    if not dove:
        return risposta
    testo = risposta[dove[0]:dove[1]]
    corpo = testo.strip()
    frasi = _divise(corpo)
    if "\n" in corpo or not n < len(frasi) <= n + 3 or any(not f.endswith(".") for f in frasi[n - 1:-1]):
        return risposta
    ultima = "; ".join([frasi[n - 1][:-1], *(_minuscola(f if i == len(frasi) - 1 else f[:-1], domanda) for i, f in enumerate(frasi) if i >= n)])
    nuovo = " ".join([*frasi[:n - 1], ultima])
    return risposta[:dove[0]] + testo.replace(corpo, nuovo, 1) + risposta[dove[1]:]


def _da_rifare(domanda: str, risposta: str) -> tuple[list[str], list[str]]:
    no = vietate(domanda, "```testo" not in risposta)
    dove = misura.dov_e(risposta) if no else None
    if not dove:
        return [], []
    frasi = [f.strip() for riga in risposta[dove[0]:dove[1]].split("\n") for f in _divise(riga)]
    return no, [f for f in dict.fromkeys(frasi) if f and any(_c_e(p, f) for p in no)][:5]


def richiesta(domanda: str, risposta: str) -> list[dict]:
    """La domanda all'AI svelta: solo le frasi che hanno una parola vietata, da dire in un altro modo. [] se non ce ne sono."""
    no, frasi = _da_rifare(domanda, risposta)
    if not frasi:
        return []
    return [{"role": "system", "content": f"Riscrivi ogni frase dicendo la stessa cosa SENZA usare {' né '.join(f'«{p}»' for p in no)}, né parole della stessa famiglia, né dicendo che non lo scrivi. Stessa lingua, stesso tono, "
                                          "stessa persona, più o meno la stessa lunghezza, nessun fatto in più. Rispondi solo con le frasi nuove, una per riga, nello stesso ordine, col numero davanti."},
            {"role": "user", "content": "\n".join(f"{i}. {f}" for i, f in enumerate(frasi, 1))}]


def scegli(domanda: str, risposta: str, detto: str) -> str:
    """La risposta con le frasi nuove al posto di quelle con la parola vietata. Quelle che non vanno bene restano com'erano."""
    no, frasi = _da_rifare(domanda, risposta)
    nuove = {int(m[1]): m[2].strip().strip("«»\"") for m in re.finditer(r"(?m)^[^\S\n]*(\d)[.)]\s*(\S.*)$", detto or "")}
    for i, vecchia in enumerate(frasi, 1):
        nuova = nuove.get(i, "")
        if nuova and not any(_c_e(p, nuova) for p in no) and 0.4 * len(vecchia) <= len(nuova) <= 1.8 * len(vecchia) + 20 and set(re.findall(r"\d+", nuova)) <= set(re.findall(r"\d+", vecchia)):
            risposta = risposta.replace(vecchia, nuova)
    return risposta


# ------------------------------------------------------------------------------------------------ lo stesso testo due volte
_RIQUADRO = re.compile(r"(?ms)^```(?:testo|text)[ \t]*\n(.*?)^[ \t]*```[ \t]*$")
_APRE = re.compile(r"(?m)^```te(?:sto|xt)\b")
_liscia = lambda t: re.sub(r"\W+", "", t.lower())  # noqa: E731


def una_volta_sola(risposta: str) -> str:
    """La lettera scritta e poi ripetuta uguale nel riquadro da copiare: resta quella nel riquadro."""
    blocchi = list(_RIQUADRO.finditer(risposta)) if len(_APRE.findall(risposta or "")) == 1 else []
    if len(blocchi) != 1 or len(blocchi[0][1]) < 120:
        return risposta
    b = blocchi[0]
    prima, dentro = _liscia(risposta[:b.start()]), _liscia(b[1])
    if len(prima) >= 100 and (dentro.startswith(prima) and len(prima) > 0.7 * len(dentro) or prima.endswith(dentro)):
        davanti = "" if dentro.startswith(prima) else risposta[:b.start()].split("\n", 1)[0].strip()
        return (davanti + "\n\n" if davanti.endswith(":") and len(davanti) < 160 else "") + risposta[b.start():]
    return risposta
