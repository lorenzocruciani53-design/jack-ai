"""Una chiamata scritta in chat invece di farla (chiamate_scritte.py), quando cambia qualcosa: un file, una mail, un comando.

Per aprire una pagina basta capire che cosa voleva. Per scrivere un file no: letto alla buona, un README di 96 lettere ne perdeva 71, un listino restava col solo titolo al posto di quello vecchio, «1.000» diventava «1.0», e
Jack diceva «fatto» (rilettura del 29/12/2026: 39 file su 108). E partiva anche sotto a «non lo elimino, perche'…» e a «aspetto la tua conferma». Qui si e' severi, e con un dubbio non parte niente:
- leggi():   i dati uguali a come sono scritti, lettera per lettera, nelle forme che si leggono senza indovinare; e dove finisce la chiamata;
- attorno(): che cosa dice il testo prima e dopo: lo sta facendo, aspetta un si' (o non lo vuole fare), o non si capisce.
Quella che non parte la rifa' l'AI, chiamando davvero lo strumento: costa un giro in piu', e niente altro."""
from __future__ import annotations

import ast
import io
import json
import re
import tokenize
from functools import lru_cache

from . import chiamate_scritte as C

_I = re.IGNORECASE
# Un gesto nella pagina o nella finestra che ha davanti: si rimedia, e quelli che pagano, eliminano o mandano hanno la loro conferma. Per questi un testo attorno che non si capisce non ferma niente; i dati restano esatti.
LEGGERI = frozenset("""pc_apri pc_browser_chiudi pc_browser_clicca pc_browser_scrivi pc_browser_tasti pc_clicca pc_clicca_elemento pc_finestra_usa pc_passi pc_premi_tasti pc_scrivi_testo pc_trascina pc_accendi pc_foto_schermo
 pc_guardami mostra_anteprima mostra_nell_editor mostra_sezione naviga musica youtube""".split())
# Qui le virgolette e gli asterischi attorno li mette chi scrive: nel nome di un file o di un pulsante non ci sono.
_NOMI_E_POSTI = frozenset("nome cosa url percorso file cartella finestra finestre a pc mano azione numero dove etichetta programma indirizzo".split())


def basta_capirli(dati: dict) -> bool:
    """Di questi dati basta capire quale: il numero e il nome di un pulsante, una finestra. Un testo da scrivere, un comando, un elenco di passi no."""
    return all(isinstance(v, (int, bool)) and not isinstance(v, float) or k in _NOMI_E_POSTI and isinstance(v, str) or k in C._DI_TUTTI for k, v in dati.items())


class Dubbio(ValueError):
    """Non si e' sicuri di aver letto tutto com'e'."""


class _Scritto(float):
    """Un numero con la virgola che si ricorda com'era scritto: «1.10» in una casella resta «1.10»."""
    testo = ""


def _virgola(s: str) -> _Scritto:
    v = _Scritto(s)
    v.testo = s
    return v


_JSON = json.JSONDecoder(strict=False, parse_float=_virgola)


def _oggetto(testo: str, i: int):
    """(l'oggetto che comincia in i, dove finisce): JSON, o scritto come in Python. Niente aggiustamenti: quelli cambiavano anche le parole dentro alle virgolette."""
    try:
        return _JSON.raw_decode(testo, i)
    except (ValueError, RecursionError):
        pass
    n = _fine_parentesi(testo[i:])
    try:
        return ast.literal_eval(testo[i:i + n]), i + n
    except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
        raise Dubbio("oggetto") from None


def _fine_parentesi(t: str) -> int:
    """Dove si chiude la prima parentesi aperta di t, letta come la legge Python: con le virgolette triple, gli apostrofi e i commenti al loro posto."""
    giu, inizi = 0, [0]
    for riga in t.split("\n"):
        inizi.append(inizi[-1] + len(riga) + 1)
    try:
        for p in tokenize.generate_tokens(io.StringIO(t).readline):
            if p.type == tokenize.OP and p.string in "([{":
                giu += 1
            elif p.type == tokenize.OP and p.string in ")]}":
                giu -= 1
                if giu <= 0:
                    return inizi[p.end[0] - 1] + p.end[1]
    except (tokenize.TokenError, SyntaxError, ValueError):
        pass
    raise Dubbio("parentesi")


# ------------------------------------------------------------------------------------------------ JSON
_NON_SONO_DATI = ("id", "type", "tipo", "thought", "pensiero", "status", "role", "index")


def _da_oggetto(x, noti, giu: int = 0) -> list[tuple[str, dict]]:
    if isinstance(x, list):
        return [c for v in x for c in _da_oggetto(v, noti, giu + 1)]
    if not isinstance(x, dict) or giu > 5:
        return []
    chiavi = {C._liscia(k): k for k in x}
    for c in C._CHIAVI_NOME:
        if c not in chiavi or not (nome := C._nome(x[chiavi[c]], noti)):
            continue
        scatola = next((chiavi[d] for d in C._CHIAVI_DATI if d in chiavi), None)
        dati = x[scatola] if scatola is not None else {k: v for k, v in x.items() if k != chiavi[c] and C._liscia(k) not in _NON_SONO_DATI}
        if isinstance(dati, str) and dati.strip()[:1] == "{":   # «"arguments": "{\"percorso\": …}"»
            dentro = dati.strip()
            dati, n = _oggetto(dentro, 0)
            if dentro[n:].strip():
                raise Dubbio("argomenti")
        if not isinstance(dati, dict):
            raise Dubbio("argomenti")
        return [(nome, dati)]
    if suoi := [(n, v) for k, v in x.items() if (n := C._nome(k, noti))]:
        if len(suoi) != len(x) or not all(isinstance(v, dict) for _n, v in suoi):
            raise Dubbio("oggetto")
        return suoi
    return [c for v in x.values() if isinstance(v, (dict, list)) for c in _da_oggetto(v, noti, giu + 1)]


def _json(testo: str, i: int, noti) -> tuple[list, int] | None:
    i = re.compile(r"[ \t>*`\-\n]{0,40}").match(testo, i).end()
    if testo[i:i + 1] not in ("{", "["):
        return None
    x, fine = _oggetto(testo, i)
    return _da_oggetto(x, noti), fine


# ------------------------------------------------------------------------------------------------ Python
@lru_cache(maxsize=16)
def _testa(noti: frozenset) -> tuple[re.Pattern, re.Pattern]:
    nomi = "|".join(re.escape(n).replace("_", "(?:_|-|\\\\_)") for n in sorted(noti, key=len, reverse=True)) or r"(?!)"
    davanti = r"(?:(?:functions?|tools?|default_api|api|jack)\.)?"
    segni = r"[^\w\n<{\[(]{0,12}(?:\d{1,2}[.)][ \t]{1,3})?[*_`\"'«“]{0,3}"
    return (re.compile(rf"{segni}(?:(?:await|print\()[ \t]{{0,2}})?{davanti}(?P<nome>{nomi})[ \t]{{0,2}}(?=\()", _I),
            re.compile(rf"{segni}(?:(?P<chiave>{C._CHIAVE})[*_`\"'»]{{0,4}}[ \t]{{0,3}}(?:[:=|>]|-{{1,2}}>|→){{1,2}}[ \t*_`\"'«<(\[]{{0,6}})?{davanti}(?P<nome>{nomi})(?![\w-])(?P<poi>[*_`\"'»>)\]\t ]{{0,6}}[:=]{{0,2}}[*_`\t ]{{0,4}})", _I))


def _costante(n: ast.AST, sorgente: str):
    v = ast.literal_eval(n)
    if isinstance(v, float):
        return _virgola(s) if re.fullmatch(r"\d+\.\d+", s := ast.get_source_segment(sorgente, n) or "") else v
    return v


def _python(testo: str, i: int, noti) -> tuple[list, int] | None:
    fatte, regola = [], _testa(noti)[0]
    while m := regola.match(testo, re.compile(r"(?:\s|#[^\n]{0,300}(?:\n|\Z)){0,40}").match(testo, i).end()):
        inizio = m.start("nome")
        n = _fine_parentesi(testo[inizio:])
        nome, sorgente = C._nome(m["nome"].replace("\\", ""), noti), "x" + testo[m.end("nome"):inizio + n]
        try:
            corpo = ast.parse(sorgente).body
            chi = corpo[0].value
            if len(corpo) != 1 or not isinstance(chi, ast.Call) or len(chi.args) > 1 or any(k.arg is None for k in chi.keywords):
                raise Dubbio("python")
            dati = {k.arg: _costante(k.value, sorgente) for k in chi.keywords}
            if chi.args:
                primo = _costante(chi.args[0], sorgente)
                dati = {**primo, **dati} if isinstance(primo, dict) else {"": primo, **dati}
        except (ValueError, SyntaxError, TypeError, AttributeError, RecursionError, MemoryError):
            raise Dubbio("python") from None
        fatte.append((nome, dati))
        i = inizio + n
        i += len(re.match(r"[)`*_;]{0,4}", testo[i:i + 4]).group())
    return (fatte, i) if fatte else None


# ------------------------------------------------------------------------------------------------ etichette
def _etichette(testo: str, i: int, noti, schemi) -> tuple[list, int] | None:
    m = re.compile(r"\s{0,20}<(?P<t>[\w.-]{2,60})(?P<resto>[^<>\n]{0,200})>").match(testo, i)
    if not m:
        return None
    suo = re.search(r"\bname\s{0,2}=\s{0,2}[\"'](?:functions\.)?([\w-]{3,60})[\"']", m["resto"])
    nome = C._nome(suo[1] if suo else m["t"], noti)
    if not nome or m["resto"].strip() and not suo:   # i dati negli attributi, o un'altra forma
        raise Dubbio("etichette")
    suoi, qui, dati = schemi.get(nome, {}).get("properties") or {}, m.end(), {}
    while True:
        qui = re.compile(r"\s{0,200}").match(testo, qui).end()
        if chiude := re.compile(rf"</{re.escape(m['t'])}\s{{0,3}}>").match(testo, qui):
            return [(nome, dati)], chiude.end()
        d = re.compile(r"<(?:param(?:eter|etro)?\s{1,3}(?:name|nome)\s{0,2}=\s{0,2}[\"'](?P<a>[\w-]{1,40})[\"']|(?P<b>[\w-]{1,40}))\s{0,2}>").match(testo, qui)
        k = d and (d["a"] or d["b"])
        if not d or k in dati or k not in suoi and k not in C._DI_TUTTI:
            raise Dubbio("etichette")
        fine = "</" + (re.match(r"<(\w+)", d[0])[1]) + ">"
        n = testo.find(fine, d.end())
        valore = testo[d.end():n]
        # Fin dove arriva si sa solo se quell'etichetta li' dentro non c'e' un'altra volta; e «&lt;» puo' voler dire «<» o proprio «&lt;».
        if n < 0 or d[0] in valore or re.search(r"&(?:lt|gt|amp|quot|#\d+);", valore):
            raise Dubbio("etichette")
        dati[k] = re.sub(r"\A[ \t]*\n|\n[ \t]*\Z", "", valore) if "\n" in valore else valore.strip()
        qui = n + len(fine)
        if (poi := testo.find(fine, qui)) >= 0 and not testo[:poi].rstrip().endswith(">") and d["b"]:   # «</contenuto>» c'e' due volte: era nel testo
            raise Dubbio("etichette")


# ------------------------------------------------------------------------------------------------ righe «chiave: valore»
_CAPO = re.compile(r"(?P<sp>[ \t]*)(?P<tr>[-*•+][ \t]{1,4})?[*_`\"']{0,3}(?P<k>[^\W\d][\w \-]{0,38}?)[*_`\"']{0,3}[ \t]{0,3}[:=][*_`]{0,3}(?P<v>(?:[ \t].*)?|[^ \t=].*)\Z")
_BLOCCO = re.compile(r"\|[+-]?\Z")
_VESTITO = (("«", "»"), ("“", "”"), ("`", "`"), ("**", "**"), ("*", "*"), ("_", "_"))


def _largo(riga: str) -> int:
    return len(riga) - len(riga.lstrip(" \t"))


def _blocco(righe: list[str], i: int, chiave: int) -> tuple[str, int]:
    """Il testo rientrato sotto a una chiave, com'e': si toglie solo il rientro, uguale per tutte le righe."""
    j = i
    while j < len(righe) and (not righe[j].strip() or _largo(righe[j]) > chiave):
        j += 1
    while j > i and not righe[j - 1].strip():
        j -= 1
    dentro = righe[i:j]
    if not dentro:
        raise Dubbio("vuoto")
    davanti = dentro[next(n for n, r in enumerate(dentro) if r.strip())]
    davanti = davanti[:_largo(davanti)]
    if any(r.strip() and not r.startswith(davanti) for r in dentro):
        raise Dubbio("rientro")
    return "\n".join(r[len(davanti):] if r.strip() else "" for r in dentro), j


def _senza_vestito(v: str) -> str:
    for apre, chiude in _VESTITO:
        if len(v) > len(apre) + len(chiude) and v.startswith(apre) and v.endswith(chiude):
            return v[len(apre):-len(chiude)].strip()
    return v


def _valore(k: str, v: str, vuole: str, righe: list[str], i: int, chiave: int):
    """(il valore della chiave, la riga dopo). v: quello che c'e' sulla sua riga; i: la riga sotto."""
    if _BLOCCO.match(v) or not v and vuole in ("string", ""):
        testo, i = _blocco(righe, i, chiave)
        return testo, i
    if not v:   # un elenco, scritto sotto
        voci = []
        while i < len(righe) and (t := re.match(r"([ \t]*)[-*•+][ \t]+(\S.*)\Z", righe[i])) and len(t[1]) >= chiave:
            if t[2][:1] in "|>{[":
                raise Dubbio("elenco")
            if vuole != "string" and _CAPO.match(t[2]):   # «- fai: clicca», e sotto «nome: Film»
                voce, sotto, rientro = {}, t[2], None
                while True:
                    c = _CAPO.match(sotto)
                    w = c and _senza_vestito(c["v"].strip())
                    if not c or not w or w[0] in "|>{[" or c["k"].strip() in voce:
                        raise Dubbio("elenco")
                    voce[c["k"].strip()] = json.loads(w) if re.fullmatch(r'"(?:[^"\\]|\\.){0,4000}"', w) else _nudo(w)
                    i += 1
                    if i >= len(righe) or not righe[i].strip() or _largo(righe[i]) <= len(t[1]):
                        break
                    if rientro is not None and _largo(righe[i]) != rientro:
                        raise Dubbio("elenco")
                    sotto, rientro = righe[i].strip(), _largo(righe[i])
                voci.append(voce)
                continue
            voci.append(_nudo(t[2].strip()))
            i += 1
        if not voci:
            raise Dubbio("vuoto")
        return voci, i
    if v[0] in "{[" and vuole not in ("string",):
        resto = "\n".join([v, *righe[i:]])
        x, n = _oggetto(resto, 0)
        if resto[n:].split("\n", 1)[0].strip(" \t,"):
            raise Dubbio("oggetto")
        return x, i + resto[:n].count("\n")
    if v[0] == '"':
        resto = "\n".join([v, *righe[i:]])
        try:
            x, n = _JSON.raw_decode(resto)
        except ValueError:
            if v.count('"') == 1 or v[-1:] != '"':   # «"ciao" ha detto»: e' il testo com'e'
                return _una_riga(k, v, righe, i, chiave), i
            raise Dubbio("virgolette") from None
        a_capo = resto[:n].count("\n")
        if resto[n:].split("\n", 1)[0].strip(" \t,"):
            if a_capo:
                raise Dubbio("virgolette")
            return _una_riga(k, v, righe, i, chiave), i
        if a_capo and not (chiave and any(r.strip() and not _largo(r) for r in righe[i:i + a_capo])):   # piu' righe: se sono rientrate non si sa se il rientro e' del testo
            raise Dubbio("rientro")
        return x, i + a_capo
    if v[0] == "'" and len(v) > 1 and v[-1] == "'" and "'" not in v[1:-1]:
        return v[1:-1], i
    return _una_riga(k, v, righe, i, chiave), i


def _nudo(v: str) -> str:
    return v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" and v[0] not in v[1:-1] else v


def _una_riga(k: str, v: str, righe: list[str], i: int, chiave: int) -> str:
    """Un valore scritto sulla riga e basta. Se il testo continua sotto non si sa dove finisce."""
    if i < len(righe) and righe[i].strip() and _largo(righe[i]) > chiave:
        raise Dubbio("continua sotto")
    if v[:1] == ">" or (vestito := _senza_vestito(v)) != v and k not in _NOMI_E_POSTI:   # «**Anna**»: non si sa se gli asterischi vanno scritti
        raise Dubbio("vestito")
    return vestito


def _righe(testo: str, i: int, noti, schemi, nome: str = "") -> tuple[list, int, bool] | None:
    """«funzione: scrivi_file / parametri: / percorso: a.txt / contenuto: | …». nome: quello scritto sulla riga del riquadro («```scrivi_file»). Alla fine: si sa di sicuro dove finisce l'ultimo valore."""
    fatte, chiusa = [], True
    while True:
        qui, testa = re.compile(r"(?:[ \t]*\n){0,20}").match(testo, i).end(), None
        if not nome:
            if not (testa := _testa(noti)[1].match(testo, qui)):
                break
            nome = C._nome(testa["nome"].replace("\\", ""), noti)
            if not testa["chiave"] and "_" not in nome:   # «Musica: 200 €»
                break
            qui = testa.end()
        largo = _largo(testo[testo.rfind("\n", 0, testa.start("nome")) + 1:]) if testa else 0
        suoi, dati = schemi.get(nome, {}).get("properties") or {}, {}
        if testo[qui:qui + 1] in ("{", "["):   # «scrivi_file{"percorso": …}»
            x, qui = _oggetto(testo, qui)
            fatte.append((nome, x))
            i, nome, chiusa = qui, "", True
            continue
        fine_riga = testo.find("\n", qui)
        if testa and testo[qui:fine_riga if fine_riga >= 0 else len(testo)].strip():
            raise Dubbio("dopo il nome")
        righe = testo[fine_riga + 1:].split("\n") if fine_riga >= 0 and testa else testo[qui:].split("\n") if not testa else []
        inizio, n, scatola, chiave, rientri = (fine_riga + 1 if testa else qui), 0, False, None, set()
        while n < len(righe):
            r = righe[n]
            if not r.strip():
                n += 1
                continue
            m = _CAPO.match(r)
            k = C._liscia(m["k"]) if m else ""
            suo = next((p for p in (*suoi, *C._DI_TUTTI) if C._liscia(p) == k), "") if m else ""
            if m and not suo and chiusa and re.fullmatch(r"[a-z]\w{1,20}(?:[ _][a-z]\w{0,15}){0,2}", k) and k not in C._CHIAVI_DATI and k not in C._CHIAVI_NOME and (scatola or _largo(r) > largo or not dati):
                suo = m["k"].strip()   # «elemento: 12» invece di «numero: 12»: lo capisce strumento_giusto; e se il dato prima e' un testo aperto non si sa di chi e'
            if m and not dati and not scatola and k in C._CHIAVI_DATI and k not in {C._liscia(p) for p in suoi}:   # «parametri:»
                scatola, v = True, m["v"].strip()
                if v[:1] == "{":
                    x, a = _oggetto(testo, inizio + sum(len(x) + 1 for x in righe[:n]) + r.index("{"))
                    fatte.append((nome, x))
                    i, nome, n, chiusa = a, "", -1, True
                    break
                if v:
                    raise Dubbio("parametri")
                n += 1
                continue
            if not suo or suo in dati or chiave is not None and _largo(r) != chiave:
                break
            chiave = _largo(r)
            v, da = m["v"].strip(), n + 1
            dati[suo], n = _valore(suo, v, str((suoi.get(suo) or {}).get("type") or ""), righe, da, chiave + (len(m["tr"]) if m["tr"] else 0))
            chiusa = bool(v) and (v[0] in "\"'{[" or suo in _NOMI_E_POSTI or not isinstance(dati[suo], str))
            if suo in ("vecchio", "nuovo") and (not v or _BLOCCO.match(v)):   # di un pezzo di codice conta anche il rientro: se i due non partono dallo stesso punto, quello tolto non era uguale
                rientri.add(next((_largo(x) for x in righe[da:] if x.strip()), 0))
                if len(rientri) > 1:
                    raise Dubbio("rientro")
        if n < 0:   # i dati erano un oggetto, gia' preso
            continue
        fatte.append((nome, dati))
        i, nome = inizio + sum(len(x) + 1 for x in righe[:n]), ""
        i = min(i, len(testo))
        if not dati and largo is None:
            break
    return (fatte, i, chiusa) if fatte else None


# ------------------------------------------------------------------------------------------------ tutte
_RIQUADRO = re.compile(r"[ \t>]{0,8}(?P<segni>`{3,}+|~{3,}+)[ \t]{0,3}(?P<che>[\w.:/+-]{0,60})[^\n`]{0,40}\n")


def leggi(testo: str, inizio: int, noti, schemi: dict[str, dict]) -> tuple[list[tuple[str, dict]], int, bool] | None:
    """Le chiamate che cominciano in inizio, coi dati lettera per lettera; dove finiscono; e se si sa di sicuro che finiscono li'. None = non si e' sicuri di aver letto tutto com'e'."""
    try:
        noti, i, nome = frozenset(noti), inizio, ""
        if r := _RIQUADRO.match(testo, i):
            i = r.end()
            nome = titolo if "_" in (titolo := C._nome(r["che"], noti)) else ""
        letto = _righe(testo, i, noti, schemi, nome) if nome else _json(testo, i, noti) or _python(testo, i, noti) or _etichette(testo, i, noti, schemi) or _righe(testo, i, noti, schemi)
        if not letto or not letto[0] or not all(isinstance(d, dict) for _n, d in letto[0]):
            return None
        fatte, fine, chiusa = (*letto, True)[:3]
        if "\\_" in testo[inizio:inizio + 200] or "\\_" in "".join(n for n, _d in fatte):   # «scrivi\_file»: nei dati non si sa quali barre sono sue
            return None
        if r:
            chiude = re.compile(rf"\s{{0,400}}?^[ \t>]{{0,8}}{re.escape(r['segni'])}[ \t]*$", re.M).match(testo, fine) or (re.compile(rf"[ \t>]{{0,8}}{re.escape(r['segni'])}[ \t]*$", re.M).match(testo, fine) if testo[fine - 1:fine] == "\n" else None)
            if not chiude:   # nel riquadro, dopo la chiamata, c'e' altro
                return None
            fine, chiusa = chiude.end(), True
        return [(n, _come_scritti(d, schemi.get(n) or {})) for n, d in fatte], fine, chiusa
    except (Dubbio, ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError, StopIteration):
        return None


def _come_scritti(dati: dict, schema: dict) -> dict:
    suoi = schema.get("properties") or {}

    def pulisci(v, vuole: dict):
        if isinstance(v, _Scritto):
            return float(v) if vuole.get("type") in ("number", "integer") else v.testo
        if isinstance(v, list):
            return [pulisci(x, vuole.get("items") or {}) for x in v]
        if isinstance(v, dict):
            return {k: pulisci(x, (vuole.get("properties") or {}).get(k) or {}) for k, x in v.items()}
        return v
    principale = [k for k in schema.get("required") or () if k in suoi]
    return {k: pulisci(v, suoi.get(k) or (suoi.get(principale[0]) if not k and len(principale) == 1 else None) or {}) for k, v in dati.items()}


# ------------------------------------------------------------------------------------------------ il testo attorno
_VERBI = (r"(?:cre|scriv|salv|modific|cambi|elimin|cancell|proced|esegu|lanc[i]|avvi|clicc|prem|invi|mand|spedisc|aggiung|aggiorn|spost|mett|inserisc|compil|cerc|sistem|corregg|sostituisc|rinomin|tolg|rimuov|control|controll|pass|us|chiam|"
          r"prepar|impost|selezion|scelg|digit|copi|incoll|scaric|stamp|chiud|spen?g|accend|install|ripar|ripristin|svuot|sovrascriv|gener|disegn|registr|segn|ricord|programm|continu|prosegu|cominci|inizi|riprov|prov|facci|legg|apr|rifacc|riscriv|port|archivi|prenot|carich|caric|sincronizz|unisc|divid|"
          r"complet|finisc|butt|togl|spegn|riprend|costruisc|realizz|produc|rispond|condivid|pubblic|assegn|attiv|disattiv|abilit|disabilit|formatt|ordin|raccolg|trasferisc|trascriv|annot|memorizz|not)o")
# «Elimino il file.», «Adesso lo salvo:», «Sto scrivendo…», «Vado a crearlo»: lo sta facendo.
_LO_FA = re.compile(rf"\b{_VERBI}\b|\b(?:sto|stiamo) \w+[ae]ndo\w{{0,4}}\b|\b(?:vado|andiamo|provo|passo|procediamo|facciamo|creiamo|scriviamo|salviamo|modifichiamo|aggiorniamo|eliminiamo|eseguiamo|lanciamo)\b|\bdevo (?!sapere|chied)\w+[aei]r\w+|"
                    r"\b(?:i['’]?ll|i will|i am going to|i['’]m going to|let me|let['’]s|creating|writing|saving|deleting|updating|running|opening|clicking|sending|adding|editing)\b|\b(?:voy a|vamos a|creo|escribo|guardo|elimino|ejecuto|abro)\b|\b(?:je vais|je cr[eé]e|j['’][eé]cris|j['’]enregistre|je supprime|je lance)\b|"
                    r"\bich (?:erstelle|schreibe|speichere|l[oö]sche|f[uü]hre|[oö]ffne|sende|werde|mache|[aä]ndere)\b|\b(?:vou|crio|escrevo|salvo|elimino|excluo|executo|envio)\b", _I)
_UN_TITOLO = re.compile(r"\W{0,30}(?:(?:passo|step|azione|chiamata|strumento|tool|action|call|output|risposta|ok|okay|certo|certamente|va bene|subito|perfetto|bene|sure|ecco|ecco fatto|d['’]accordo|eccolo|eccola|bien|claro|gerne|bien s[uû]r)\b\W{0,12}(?:\d{1,2}\W{0,12})?){1,4}\W{0,30}", _I)
_FATTO = re.compile(r"\W{0,30}(?:(?:ecco )?fatto|done|hecho|c['’]est fait|erledigt|feito|(?:ho|abbiamo|è stato|è stata|e['’] stato|e['’] stata|sono stat[ie]|i['’]ve|i have|has been|he|j['’]ai|ich habe)\b[^?\n]{0,300}|(?:il|la|lo) [^\s?][^?\n]{1,119} (?:è|e['’]) (?:pront[oa]|stat[oa]|salvat[oa]|creat[oa]|aggiornat[oa]|modificat[oa]))[^?]{0,300}", _I)
_ORA = re.compile(r"\b(?:ora|adesso|now|ahora|maintenant|jetzt|agora)\b", _I)   # «Il file ora contiene tutti e dieci i capitoli.»
# Nega, chiede, o aspetta un si': la risposta e' per l'utente, e decide lui.
_ASPETTA = re.compile(
    r"\?(?:\s|[*_»”\")]|\Z)|\b(?:dimmi|fammi sapere|fammelo sapere|scrivimi|conferm(?:a(?:mi)?|i|ate|are|ando)|aspett(?:o|iamo)|attend(?:o|iamo)|in attesa|decidi tu|scegli tu|la scelta|a te la|quando (?:vuoi|sei pront\w|mi)|appena (?:mi|me|vuoi|conferm|sei)|una volta (?:confermat|che (?:mi|conferm))\w*|"
    r"(?:solo )?(?:se|quando) (?:sei d['’]accordo|vuoi|ti va|ti sta|mi (?:dici|dai|confermi|autorizzi)|me lo (?:dici|confermi)|confermi|preferisci|per te|lo desideri|lo vuoi|(?:l[oa] )?approvi|ok)|te l[oa] (?:faccio vedere|mostro) prima|prima (?:di|dell['’]invio|però|vorrei|dimmi|serve|devo (?:sapere|avere|chied\w+))|(?:con il|col|il) tuo (?:ok|permesso|consenso|via libera|s[iì])|(?:mi )?(?:serve|occorre|manca) (?:il|la|un|una) (?:tu[oa]|conferm\w*|permesso|ok)|"
    r"vorrei (?:prima )?(?:sapere|chied\w+|la tua|il tuo)|let me know|tell me|if you(?:['’]d like| want| agree| confirm)|please confirm|confirm|before (?:sending|it goes|it['’]s sent)|waiting for|once you|would you|do you want|shall i|dime|si quieres|confirma|dis-moi|si tu veux|confirme|sag mir|wenn du|best[aä]tig\w*|me diga|se quiser|confirme)\b", _I)
_NEGA = re.compile(
    r"\b(?:non|nemmeno|neanche|mai|senza) (?:(?:lo|la|li|le|l['’]|gli|ne|si|mi|ti|ci|l[oa] ho|ho|abbiamo|ancora|voglio|vorrei|posso|possiamo|devo|intendo|sono|sarebbe|è|e['’]|c['’]è|serve|conviene|consiglio|bisogna|dovresti|dovrei|va|vanno|viene|vengono|verr[aà]|verranno) ){0,3}"
    r"(?:esegu|elimin|cancell|facc|fatt|far|proced|lanc|mand|invi|modific|tocc|toccher|scriv|scritt|salv|cre|apr|clicc|prem|compr|pag|spost|rinomin|us|avvi|cambi|consigl|sovrascriv|sicur|necessari|opportun|prudent|permess|autorizzat|svuot|install|aggiung|rispond|sped|condivid|ripristin|chius|chiud|toglie|tolgo|riesc|il caso)\w*|"
    r"\b(?:sconsigli\w*|eviter\w+|evito|evita|meglio (?:non|evitar\w*)|pericolos\w+|rischi(?:a|oso|osa|erebbe)|cancellerebbe|eliminerebbe|perderesti|perderebbe|mi rifiuto|non posso|won['’]t|will not|can(?:['’]t|not)|don['’]t|do not|did not|didn['’]t|dangerous|no lo|no voy|no puedo|je ne|nicht|n[aã]o vou|n[aã]o posso)\b", _I)
_ASPETTA_DAVVERO = re.compile(r"\b(?:conferm(?:ami|i|ate)|aspett(?:o|iamo)|attend(?:o|iamo)|in attesa|decidi tu|appena (?:mi dici|confermi)|il tuo (?:ok|permesso|consenso|via libera|s[iì])|waiting for you|please confirm)\b", _I)
# «Se…», «potrei…», «per esempio», «questa riga cancella…»: ne parla, e non si capisce se lo sta facendo.
_FORSE = re.compile(r"\b(?:se|potrei|potresti|potremmo|puoi|potrai|potete|possiamo|si pu[oò]|si potrebbe|dovresti|basta|bast[ae]rebbe|bisogna|occorre|oppure|in alternativa|eventual\w+|ad esempio|per esempio|esempio|come (?:si|segue|questo)|cos[iì] (?:si|puoi)|far[oò]|farei|sarebbe|servirebbe|"
                    r"(?:quest[oaie]|quell[oaie]) (?:righ[ae]|comand[oi]|codice|funzion[ei]|script|istruzion[ei]|chiamat[ae])|la riga|il comando|la funzione|il codice|lo script|serve (?:a|per)|significa|vuol dire|il piano|i passaggi|i passi|ecco (?:il|la|i|le|come|cosa)|if|could|would|you can|might|example|this (?:line|command|code)|"
                    r"puedes|podr[ií]a|ejemplo|tu peux|vous pouvez|exemple|du kannst|k[oö]nnte|beispiel|voc[eê] pode|poderia|exemplo)\b", _I)


# «Elimino vecchio.py, che non è usato da nessuno»: quel «non» dice com'e' la cosa, non che non lo fa. Ma «ti dico che non lo elimino» nega davvero.
_MOTIVO = re.compile(r"[,;(]?\s*\b(?:che|perch[eé]['’]?|poich[eé]['’]?|siccome|in quanto|because|since|which|that|as)\s+(?:[\w.'’/-]{1,40}\s+){0,3}\Z", _I)
_COM_E = re.compile(r"non (?:è|e['’]|sono) (?:ancora )?us(?:at|abil)\w*", _I)
_DICE_CHE = re.compile(r"\b(?:dir|dic|ricord|spieg|avvis|avvert|pens|segnal|not|cred|sap|so|ved|sper|precis|ribad|conferm|tem|riten|suppon|immagin|valut|decis|decid|think|say|tell|know)\w{0,8}\W*\Z", _I)   # «Sto pensando che non…», «vado a dirti che non…»
_IO = re.compile(r"\b(?:ho|abbiamo|voglio|vorrei|posso|possiamo|devo|intendo|sarebbe|conviene|bisogna|dovresti|dovrei|va|vanno)\b|prudent|opportun|necessari|sicur|permess|autorizzat|il caso|consigl|"   # parla di se', o dice se conviene farlo
                 r"(?:iamo|[aeiou]r(?:e|lo|la|li|le|ne|mi|ti|ci|si|gli)|\buso|(?<![aiu]t)(?<!tt)(?<!s)o)\Z", _I)


def _nega(t: str) -> bool:
    for m in _NEGA.finditer(t):
        if _COM_E.fullmatch(m[0]):
            continue
        prima = re.split(r"[.!?;:]\s", t[max(m.start() - 300, 0):m.start()])[-1]
        if not (motivo := _MOTIVO.search(prima)) or not _LO_FA.search(prima[:motivo.start()]) or _DICE_CHE.search(prima[:motivo.start()]) or _IO.search(m[0]):
            return True
    return False


def _liscio(t: str) -> str:
    return " ".join(re.sub(r"[*_`#>«»“”]+", " ", t).split())


# «Ora provo a scrivere a Eugenio su WhatsApp. Prima di partire, l'app ti mostrerà destinatario e testo per la tua conferma.»: e' vero, la scheda la mostra l'app prima di ogni messaggio, e non e' lui che aspetta un si'.
# Per questa frase il messaggio all'idraulico non e' mai partito, e all'utente e' rimasta la promessa (30/12/2026, con un'AI vera).
LO_CHIEDE_L_APP = frozenset({"pc_messaggio", "posta_scrivi", "posta_a_tanti"})
_CHIEDE_L_APP = re.compile(r"\b(?:l['’]app(?:licazione)?|il\s+sistema|il\s+programma|jack)\s+(?:prima\s+)?(?:(?:ti|te\s+l[oaie])\s+)?(?:mostr|fa(?:r[aà])?\s+vedere|chied|domand)\w*|\bti\s+(?:verr[aà]|sar[aà]|viene|vengono|verranno)\s+(?:chiest|mostrat)\w+|"
                           r"\b(?:vedrai|comparir[aà]|compare|apparir[aà]|uscir[aà]|ti\s+arriver[aà])\b[^.!?\n]{0,60}\b(?:conferma|scheda|riquadro|richiesta|pulsante|testo|messaggio)\b|\b(?:parte|partir[aà])\b[^.!?\n]{0,30}\b(?:approvi|confermi|tuo)\b|\bte\s+l[oa]\s+(?:faccio\s+vedere|mostro)\s+prima\b|"
                           r"\bthe\s+app\s+(?:will\s+)?(?:show|ask)\w*|\byou(?:['’]ll|\s+will)\s+(?:be\s+asked|see)\b[^.!?\n]{0,60}\b(?:confirm|text|message)\w*", _I)
_MA_ASPETTA = re.compile(r"\?|\b(?:finch[eé]|fino\s+a\s+quando|appena|non|dimmi|fammi\s+sapere|aspett\w+|attend\w+|se\s+(?:mi|vuoi|sei|ti|per\s+te|va)|until|unless|let\s+me\s+know|don['’]t|not)\b", _I)


def senza_la_scheda(testo: str, tieni: bool = False) -> str:
    """Il testo senza le frasi che raccontano la conferma che chiede gia' l'app. «Potrei scrivergli, l'app ti chiederà conferma»: la prima parte resta, che non lo sta facendo; con «tieni» resta anche «Lo scrivo a Fulvio»."""
    if not _CHIEDE_L_APP.search(testo):
        return testo

    def resta(m) -> str:
        if not (l_app := _CHIEDE_L_APP.search(m[0])) or _MA_ASPETTA.search(m[0]):
            return m[0]
        prima = re.split(r"[,;:(]", m[0][:l_app.start()])[:-1]
        while prima and re.match(r"\W*(?:e\s+)?prima\b", prima[-1], _I):   # «…: prima di inviare, l'app ti chiederà un ok»
            prima.pop()
        prima = m[0][:len(",".join(prima))]
        return prima if _FORSE.search(prima) or tieni and _LO_FA.search(prima) else ""
    return re.sub(r"[^.!?\n]+[.!?…]*", resta, testo)


def attorno(prima: str, dopo: str, tutto: str = "", leggero: bool = False) -> str:
    """Che cosa dice il testo attorno alla chiamata: "" = lo sta facendo; "aspetta" = nega, chiede o aspetta un si'; "dubbio" = non si capisce. tutto: la risposta senza le chiamate; leggero: un clic in una pagina."""
    tutto = tutto or f"{prima}\n{dopo}"
    if re.search(r"(?m)^[ \t>]{0,8}(?:```|~~~)[ \t]*scelta\b", tutto):
        return "aspetta"
    a, b, t = _liscio(prima)[-1500:], _liscio(dopo)[:1500], _liscio(tutto)[-6000:]
    if leggero:   # «Se vuoi vedere gli orari clicco su Como»: per un clic non basta a fermarsi
        return "aspetta" if re.search(r"\?\W{0,6}\Z", t) or _nega(t[-400:]) or _ASPETTA_DAVVERO.search(t) else ""
    if _ASPETTA.search(t) or _nega(t):
        return "aspetta"
    if re.search(r"\w{2}", b) and not _FATTO.fullmatch(b) and (not _ORA.search(b) or _FORSE.search(b)) or _FORSE.search(a):
        return "dubbio"
    if not re.search(r"\w{2}", a) or _UN_TITOLO.fullmatch(a):
        return ""
    ultima = next((f for f in reversed(re.split(r"(?<=[.!;])\s+", a)) if re.search(r"\w{2}", f)), a)
    return "" if _LO_FA.search(ultima) or _LO_FA.search(a) and _UN_TITOLO.fullmatch(ultima) else "dubbio"
