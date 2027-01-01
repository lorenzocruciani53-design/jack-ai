"""«Giochiamo a tris», «all'impiccato», «indovina il numero», «sasso carta forbici»: li tiene il programma, e non bara (1/1/2027).

Un'AI cambia il numero a meta' partita, dimentica le lettere e a tris perde il conto delle caselle. Qui non si salva niente: quello che si vede (la griglia, le lettere, il numero della partita) sta nell'ultima
risposta di Jack e si rilegge da li'; quello che non si vede (il numero, la parola, la mossa) esce dal numero della partita con la chiave del server, quindi e' deciso prima e non cambia piu'."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from . import config
from .conti_detti import cifre

_PAROLE = """albero ancora anguria arancia armadio asciugamano astronave autobus autunno avventura balcone bambola banana bandiera barattolo batteria bicchiere bicicletta biscotto bottiglia bussola calendario camicia campana candela cappello cappuccino carota carrozza cartolina cascata cassetto castello cavallo
cerniera chitarra ciabatta ciliegia cinema cioccolato cipolla coccodrillo colazione collana coltello compleanno coniglio coperta corona cortile cravatta cucchiaio cuscino delfino deserto diamante dinosauro divano domenica elefante elicottero estate fagiolo falegname farfalla farina finestra fiocco fiume foresta
formica fotografia fragola francobollo fulmine fungo galleria gallina gelato gennaio ghiaccio ghirlanda giardino ginocchio giornale giraffa girasole gomitolo grattacielo guanto imbuto incendio inverno isola labirinto lampada lampone lavagna leone lettera libreria limone lucertola lumaca luna maglione maniglia
margherita martello matita medaglia melanzana mercato merenda messaggio microfono minestra montagna mulino musica nebbia negozio nuvola occhiali ombrello orchestra orologio orso ospedale palazzo pallone panchina pantofola pappagallo paracadute passeggiata pastello patata pattini pecora pellicano pennello
pentola peperone pescatore petalo piazza pinguino pioggia pirata pizza pollo pomodoro ponte portafoglio prosciutto quaderno quadrifoglio racchetta ragnatela ragno regalo ristorante robot rubinetto ruota sabbia salvagente sandalo scarpone scatola sciarpa scimmia scoiattolo scopa semaforo serpente settimana
sirena soffitto spaghetti specchio spiaggia squalo stazione stella stivale strada tamburo tappeto tartaruga tavolo teatro telefono temporale tenda tesoro tigre topo torta traghetto treno tromba tulipano valigia vaniglia vaso vento ventaglio violino volpe vulcano zaino zanzara zattera zucca zucchero""".split()
_VIA = r"(?i)\A(?:(?:ciao|ehi|jack|ok|allora|dai|senti)[, ]+)*(?:(?:ti va di |vuoi |possiamo |mi fai |voglio |vorrei |puoi )?(?:giochiamo|giocare|gioca|facciamo una partita|fare una partita|una partita|partita|sfidami|sfidiamoci)(?: con me)? (?:a |ad |all'|al |alla )?)?(?:il |l')?"
_FINE = r"(?: con me| insieme| per favore| dai)?[ ?!.]*\Z"
_COMINCIA = {
    "numero": re.compile(_VIA + r"(?:indovina(?:re)? il numero|indovinello del numero|indovina il mio numero|pensa un numero(?: e (?:io )?(?:lo indovino|provo a indovinarlo))?)(?: (?:da|tra|fra) (?:1|uno) (?:a|e) (\d{2,6}))?" + _FINE),
    "tuo": re.compile(_VIA + r"(?:indovina (?:tu )?il numero (?:che (?:ho pensato|penso|sto pensando)(?: io)?)|(?:ho pensato|penso) (?:a )?un numero,? (?:indovinalo|indovina|prova a indovinarlo))(?: (?:da|tra|fra) (?:1|uno) (?:a|e) (\d{2,6}))?" + _FINE),
    "morra": re.compile(_VIA + r"(?:sasso,? (?:carta,? (?:e |o )?forbic[ei]|forbic[ei],? (?:e |o )?carta)|carta,? forbic[ei],? (?:e |o )?sasso|morra cinese)()" + _FINE),
    "impiccato": re.compile(_VIA + r"impiccato()" + _FINE),
    "tris": re.compile(_VIA + r"tris()" + _FINE),
}
_ANCORA = re.compile(r"(?i)\A(?:s[iì]|ok|ancora|ancora una|un'altra|un altro|altra partita|un'altra partita|rivincita|di nuovo|rifacciamo|dai|ne facciamo un'altra|rigiochiamo)[ ?!.]*\Z")
_BASTA = re.compile(r"(?i)\A(?:mi arrendo|basta|stop|esci|smett\w+|qual era|dimmelo|dimmi (?:il numero|la parola)|fine|non gioco più)[ ?!.]*\Z")
_ALTRA = "Un'altra?"


def _segreto(gioco: str, partita: str, quanti: int) -> int:
    chiave = (config.SECRET_KEY or "jack").encode()
    return int.from_bytes(hmac.new(chiave, f"gioco:{gioco}:{partita}".encode(), hashlib.sha256).digest()[:8], "big") % quanti


def _nuova() -> str:
    return str(1000 + secrets.randbelow(9000))


# ---- Indovina il numero
def _numero(massimo: int) -> str:
    return f"Ho pensato un numero **da 1 a {massimo}**, e non lo cambio. Prova a indovinarlo.\n\nPartita {_nuova()}, tentativo 1"


def _prova_numero(t: str, prima: str) -> str:
    m = re.search(r"da 1 a (\d+)[\s\S]*Partita (\d{4}), tentativo (\d+)\Z", prima)
    if not m:
        return ""
    massimo, partita, k = int(m[1]), m[2], int(m[3])
    giusto = 1 + _segreto("numero", partita, massimo)
    if _BASTA.match(t):
        return f"Era **{giusto}**. {_ALTRA} (indovina il numero)"
    n = re.fullmatch(r"(?:(?:è|e'|e|il|provo|provo con|dico|forse|allora|sarà|direi) )*(\d{1,6})[ ?!.]*", cifre(t))
    if not n:
        return ""
    n = int(n[1])
    if n == giusto:
        return f"Esatto, era **{giusto}**! Ci hai messo {k} tentativ{'o' if k == 1 else 'i'}. {_ALTRA} (indovina il numero)"
    if not 1 <= n <= massimo:
        return f"È un numero **da 1 a {massimo}**.\n\nPartita {partita}, tentativo {k}"
    return f"{'Più alto' if n < giusto else 'Più basso'} di {n}. È sempre **da 1 a {massimo}**.\n\nPartita {partita}, tentativo {k + 1}"


# ---- Lo pensa l'utente
def _chiede(a: int, b: int, k: int) -> str:
    return f"È **{(a + b) // 2}**? Dimmi sì, più alto o più basso.\n\nTentativo {k}, so che sta fra {a} e {b}"


def _prova_tuo(t: str, prima: str) -> str:
    m = re.search(r"È (\d+)\?[\s\S]*Tentativo (\d+), so che sta fra (\d+) e (\d+)\Z", prima)
    if not m:
        return ""
    n, k, a, b = (int(x) for x in m.groups())
    p = t.lower().strip(" .!?")
    if re.fullmatch(r"(?:s[iì]|esatto|giusto|bravo|indovinato|è lui|proprio quello)(?: .{0,20})?", p):
        return f"Indovinato in {k} tentativ{'o' if k == 1 else 'i'}: era **{n}**. {_ALTRA} (pensa tu un numero)"
    if re.fullmatch(r"(?:no,? )?(?:è )?(?:più|piu) (?:alto|grande|su)|(?:sali|di più|maggiore|alto)", p):
        a = n + 1
    elif re.fullmatch(r"(?:no,? )?(?:è )?(?:più|piu) (?:basso|piccolo|giù)|(?:scendi|di meno|minore|basso)", p):
        b = n - 1
    else:
        return ""
    return _chiede(a, b, k + 1) if a <= b else f"Non torna: con quello che mi hai detto non resta nessun numero. {_ALTRA} (pensa tu un numero)"


# ---- Sasso, carta, forbici
_MANI = ("sasso", "carta", "forbici")


def _mano(tu: int = 0, io: int = 0, testa: str = "") -> str:
    return f"{testa}La mia mossa l'ho già scelta: **sasso, carta o forbici?**\n\nPartita {_nuova()}, tu {tu} - Jack {io}"


def _prova_mano(t: str, prima: str) -> str:
    m = re.search(r"sasso, carta o forbici\?\s+Partita (\d{4}), tu (\d+) - Jack (\d+)\Z", prima)
    if not m:
        return ""
    tu, io = int(m[2]), int(m[3])
    if _BASTA.match(t):
        return f"Finisce **{tu} a {io}** {'per te' if tu > io else 'per me' if io > tu else 'pari'}."
    p = re.fullmatch(r"(?i)(?:(?:scelgo|gioco|dico|butto) )?(sasso|pietra|carta|forbic[ei])[ !.?]*", t)
    if not p:
        return ""
    sua = {"s": 0, "p": 0, "c": 1, "f": 2}[p[1][0].lower()]
    mia = _segreto("morra", m[1], 3)
    esito = (sua - mia) % 3   # 0 pari, 1 vince chi gioca, 2 vince Jack
    return _mano(tu + (esito == 1), io + (esito == 2), f"Tu {_MANI[sua]}, io {_MANI[mia]}: **{('pari', 'hai vinto', 'ho vinto io')[esito]}**. ")


# ---- Impiccato
_VITE = 7


def _forca(partita: str, parola: str, trovate: set[str], sbagliate: list[str], testa: str) -> str:
    righe = " ".join(x.upper() if x in trovate else "＿" for x in parola)
    return f"{testa}\n\n**{righe}**\n\nSbagliate: {', '.join(sbagliate).upper() or 'nessuna'} (ne restano {_VITE - len(sbagliate)})\nImpiccato, partita {partita}"


def _impiccato() -> str:
    partita = _nuova()
    parola = _PAROLE[_segreto("impiccato", partita, len(_PAROLE))]
    return _forca(partita, parola, set(), [], f"Ho pensato una parola di {len(parola)} lettere. Dimmi una lettera, o la parola intera se la sai.")


def _prova_lettera(t: str, prima: str) -> str:
    m = re.search(r"(?m)^([A-Z＿ ]+)\n+Sbagliate: ([^(]*) \(ne restano \d\)\s+Impiccato, partita (\d{4})\Z", prima)
    if not m:
        return ""
    parola = _PAROLE[_segreto("impiccato", m[3], len(_PAROLE))]
    trovate, sbagliate = {x.lower() for x in m[1] if x.isalpha() and x != "＿"}, [] if m[2].startswith("nessuna") else [x.strip().lower() for x in m[2].split(",")]
    if _BASTA.match(t):
        return f"Era **{parola}**. {_ALTRA} (impiccato)"
    p = re.fullmatch(r"(?i)(?:(?:la|lettera|provo|provo con|provo la|la lettera|dico|dico la|è|la parola è|forse) )?([a-z]|[a-z]{4,14})[ !.?]*", t.strip())
    if not p:
        return ""
    x = p[1].lower()
    if len(x) > 1:
        if x == parola:
            return f"Esatto, era **{parola}**! {_ALTRA} (impiccato)"
        if len(x) != len(parola):   # forse sta parlando d'altro
            return ""
        sbagliate.append(x)
        testa = f"No, non è «{x}»."
    elif x in trovate or x in sbagliate:
        return _forca(m[3], parola, trovate, sbagliate, f"La {x.upper()} l'hai già detta.")
    elif x in parola:
        trovate.add(x)
        if set(parola) <= trovate:
            return f"Trovata tutta: **{parola}**! {_ALTRA} (impiccato)"
        n = parola.count(x)
        testa = f"Sì, la {x.upper()} c'è" + (f" {n} volte." if n > 1 else ".")
    else:
        sbagliate.append(x)
        testa = f"La {x.upper()} non c'è."
    if len(sbagliate) >= _VITE:
        return f"{testa} Hai finito i tentativi: era **{parola}**. {_ALTRA} (impiccato)"
    return _forca(m[3], parola, trovate, sbagliate, testa)


# ---- Tris
_RIGHE = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))
_TU, _IO = "❌", "⭕"


def _vince(g: list[str]) -> str:
    return next((g[a] for a, b, c in _RIGHE if g[a] and g[a] == g[b] == g[c]), "")


def _valore(g: list[str], chi: str) -> int:
    """Quanto vale per Jack, se tocca a chi: 10 meno le mosse, cosi' vince prima e perde tardi."""
    if v := _vince(g):
        return (1 + g.count("")) * (1 if v == _IO else -1)
    if all(g):
        return 0
    esiti = []
    for i in range(9):
        if not g[i]:
            g[i] = chi
            esiti.append(_valore(g, _TU if chi == _IO else _IO))
            g[i] = ""
    return max(esiti) if chi == _IO else min(esiti)


def _migliore(g: list[str]) -> int:
    def vale(i: int) -> int:
        g[i] = _IO
        v = _valore(g, _TU)
        g[i] = ""
        return v
    return max((i for i in (4, 0, 2, 6, 8, 1, 3, 5, 7) if not g[i]), key=vale)


def _griglia(g: list[str]) -> str:
    c = [x or str(i + 1) for i, x in enumerate(g)]
    return f"| {c[0]} | {c[1]} | {c[2]} |\n|:-:|:-:|:-:|\n| {c[3]} | {c[4]} | {c[5]} |\n| {c[6]} | {c[7]} | {c[8]} |"


def _tris() -> str:
    return f"Tu sei {_TU}, io {_IO}. Cominci tu.\n\n{_griglia([''] * 9)}\n\nTris: in che casella giochi?"


def _prova_casella(t: str, prima: str) -> str:
    if not prima.endswith("Tris: in che casella giochi?"):
        return ""
    celle = [x.strip() for r in re.findall(r"(?m)^\| (.+) \|$", prima) for x in r.split("|")]
    if len(celle) != 9:
        return ""
    if _BASTA.match(t):
        return f"Va bene, finiamo qui. {_ALTRA} (tris)"
    m = re.fullmatch(r"(?:(?:la|il|nella|nel|casella|metto|gioco|in|numero|metti|al) )*([1-9])[ !.?]*", cifre(t))
    if not m:
        return ""
    g = [x if x in (_TU, _IO) else "" for x in celle]
    i = int(m[1]) - 1
    if g[i]:
        return f"La {i + 1} è già presa.\n\n{_griglia(g)}\n\nTris: in che casella giochi?"
    g[i] = _TU
    if _vince(g):
        return f"Hai vinto tu!\n\n{_griglia(g)}\n\n{_ALTRA} (tris)"
    if all(g):
        return f"Pari: nessuno dei due ha sbagliato.\n\n{_griglia(g)}\n\n{_ALTRA} (tris)"
    j = _migliore(g)
    g[j] = _IO
    if _vince(g):
        return f"Io nella {j + 1}: tris, ho vinto io.\n\n{_griglia(g)}\n\n{_ALTRA} (tris)"
    if all(g):
        return f"Io nella {j + 1}: pari.\n\n{_griglia(g)}\n\n{_ALTRA} (tris)"
    return f"Io nella {j + 1}.\n\n{_griglia(g)}\n\nTris: in che casella giochi?"


def risposta(testo, history=None, vocale: bool = False) -> str:
    """La mossa di Jack, o "" se non si sta giocando. A voce solo i giochi che non si guardano."""
    if not isinstance(testo, str) or not 1 <= len(testo.strip()) <= 90 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split())
    prima = next((x.get("content") for x in reversed(list(history or ())) if x.get("role") == "assistant"), "")
    prima = prima.replace("**", "").strip() if isinstance(prima, str) and len(prima) <= 700 else ""   # a voce gli asterischi non ci sono
    if prima:
        for prova in (_prova_numero, _prova_tuo, _prova_mano, _prova_lettera, _prova_casella):
            if detto := prova(t, prima):
                return detto
    if prima and _ANCORA.match(t) and (m := re.search(re.escape(_ALTRA) + r" \((indovina il numero|pensa tu un numero|impiccato|tris)\)\Z", prima)):
        quale, fino = {"indovina il numero": "numero", "pensa tu un numero": "tuo"}.get(m[1], m[1]), None
    else:
        quale, fino = next(((k, m[1]) for k, r in _COMINCIA.items() if (m := r.match(t))), ("", None))
    if not quale or vocale and quale in ("impiccato", "tris"):
        return ""
    massimo = int(fino) if fino else 100
    if quale in ("numero", "tuo") and not 10 <= massimo <= 1_000_000:
        return ""
    return {"numero": lambda: _numero(massimo), "tuo": lambda: _chiede(1, massimo, 1), "morra": _mano, "impiccato": _impiccato, "tris": _tris}[quale]()
