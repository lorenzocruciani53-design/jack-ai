"""Una chiamata a uno strumento che l'AI scrive nella risposta invece di farla, in qualunque forma (28/12/2026).

Lorenzo ha chiesto «guidami a vedere che film danno stasera su ucicinemas.it», e in chat e' arrivato un riquadro «python» con «funzione: pc_browser_apri / parametri: / cosa: ucicinemas.it», e nient'altro.
testo_interno.py leggeva le forme dei modelli (<tool_call>, [TOOL_CALLS]…), non quelle che un'AI si inventa sul momento: ne capiva 5 su 45. Qui:
- trova():     dove sono nel testo e che cosa chiamano: righe «chiave: valore», JSON con qualunque nome, Python, etichette, tabelle, comandi;
- da_fare():   quelle che partono davvero, e se ce n'era una che non si capisce (allora si rifa');
- togli():     il testo senza: in chat non ne arriva nessuna, nemmeno quando non si riesce a leggerla;
- comincia(), in_forse(): mentre la risposta arriva a pezzi, per non farle nemmeno vedere.
Qui si legge soltanto. Permessi, conferme e controlli arrivano dopo, gli stessi di ogni altra chiamata. Se e' l'utente a parlare di uno strumento per nome, fa parte della risposta e resta com'e'."""
from __future__ import annotations

import ast
import contextvars
import json
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import islice

# Tutti gli strumenti di Jack, anche quelli che a questo passo non gli erano stati dati (tests/test_chiamate_scritte.py controlla che ci siano tutti).
NOMI = frozenset("""app_online archivia_chat attivita_aggiungi attivita_elenco attivita_fatta avvia_lavoro_in_sottofondo calcola calendario_crea calendario_eventi cerca_cosa cerca_file cerca_nel_codice
 cerca_nelle_conversazioni_passate chiamami connettore_strumenti connettore_usa contatti_cerca crea_file crea_presentazione crea_promemoria crea_schede data_ora dimentica_cosa dimentica_informazione documento_crea
 elenca_cartella elenca_file_progetto elenca_informazioni_salvate elenca_promemoria elimina_chat elimina_dal_registro elimina_file elimina_file_progetto elimina_promemoria esegui_comando esito_scheda fai_un_sito
 ferma_lavoro_in_sottofondo file_cerca file_leggi guarda_chat genera_immagine genera_video lavori_in_sottofondo leggi_allegato leggi_diario leggi_file leggi_file_progetto leggi_pagina_web leggi_registro meteo modifica_file
 modifica_file_progetto modifica_immagine mostra_anteprima mostra_nell_editor mostra_sezione musica naviga note_cerca note_crea note_leggi pc_accedi pc_accendi pc_apri pc_browser_apri pc_browser_chiudi pc_browser_clicca
 pc_browser_copia pc_browser_elementi pc_browser_guarda pc_browser_incolla pc_browser_leggi pc_browser_scorri pc_browser_scrivi pc_browser_tasti pc_chiudi pc_clicca pc_clicca_elemento pc_comando pc_disegna_foto
 pc_disegna_testo pc_elementi pc_file_cambia pc_file_leggi pc_finestra_leggi pc_finestra_usa pc_finestre pc_foglio pc_foto_schermo pc_guarda_schermo pc_guardami pc_impostazioni pc_leggi_schermo pc_messaggio
 pc_mostra_dove pc_ognuno pc_passi pc_premi_tasti pc_salva_disegni pc_scorri pc_scrivi_testo pc_trascina posta_a_tanti posta_cerca posta_leggi posta_scrivi prezzo_finanziario programma_acceso programma_ripasso
 pubblica_app registra_nel_registro ricerca_approfondita ricerca_web ricorda_cosa ricorda_informazione ripasso ripristina_file scrivi_alle_chat scrivi_diario scrivi_file scrivi_file_progetto squadra_avvia team_documenti team_scadenze
 team_schede team_scrivi youtube""".split())

# Guardano soltanto, o aprono una pagina: partono anche se sotto c'e' una domanda, e anche due volte (dopo un clic la pagina e' un'altra).
GUARDANO = frozenset("""pc_browser_apri pc_browser_leggi pc_browser_elementi pc_browser_guarda pc_browser_scorri pc_elementi pc_finestre pc_finestra_leggi pc_file_leggi pc_leggi_schermo pc_guarda_schermo pc_scorri pc_mostra_dove
 ricerca_web ricerca_approfondita leggi_pagina_web leggi_file cerca_file cerca_nel_codice elenca_cartella elenca_file_progetto leggi_file_progetto file_cerca file_leggi posta_cerca posta_leggi note_cerca note_leggi contatti_cerca
 calendario_eventi attivita_elenco guarda_chat leggi_allegato data_ora calcola meteo prezzo_finanziario""".split())
_SCHERMO = re.compile(r"pc_(?!file_|comando|foglio)")   # si lavora dentro una pagina o un programma: il passo dopo si decide guardando com'e' andato quello prima
NON_CONTANO = ("spiegazione", "mi_aspetto", "serie")
_DI_TUTTI = (*NON_CONTANO, "pensiero", "pc", "manda_a")
MASSIMO, _LUNGO = 8, 20_000

_CHIAVI_NOME = ("nome della funzione", "nome dello strumento", "nome funzione", "nome strumento", "nome tool", "strumento da usare", "funzione da chiamare", "function name", "function call", "tool name", "tool call", "tool to use",
                "recipient name", "funzione", "function", "strumento", "tool", "chiamata", "chiamo", "azione", "action", "metodo", "method", "operazione", "comando", "command", "invoke", "call", "nome", "name", "uso", "usa", "use")
_CHIAVI_DATI = ("parametri", "parameters", "parameter", "parametro", "argomenti", "arguments", "argument", "argomento", "args", "params", "kwargs", "input", "inputs", "tool input", "action input", "input azione", "azione input", "tool args",
                "tool arguments", "function args", "function arguments", "dati", "data", "payload", "opzioni", "options", "valori", "values", "properties", "con")
_DI_UNA_CHIAMATA = re.compile(r"fun[cz]|strument|tool|call|chiam")
_HA_I_DATI = re.compile(r"(?i)(?:param|argom|argum|args|input|payload|opzioni|options|dati|data|valori|values)\w{0,12}[\"'*`_]{0,4}\s{0,3}[:=]")
_NOME_VALORE = (("nome", "valore"), ("name", "value"), ("key", "value"), ("chiave", "valore"), ("parametro", "valore"), ("parameter", "value"))
_SEGNI = "*_`'\"«»“”"


def _liscia(k) -> str:
    return re.sub(r"[\s_-]+", " ", str(k).strip().strip(_SEGNI + ": ")).lower()


_DAVANTI = re.compile(r"(?i)\A(?:functions?|tools?|default_api|api|strument[oi]|jack)[.:/]{1,2}")


def _nome(x, noti) -> str:
    """Il nome di uno strumento, scritto anche «functions.pc_browser_apri», «PC-Browser-Apri» o «`pc_browser_apri()`». "" = non lo e'."""
    if not isinstance(x, str) or not 3 < len(x) < 80:
        return ""
    t = _DAVANTI.sub("", x.strip().strip(_SEGNI + "<>[] ")).strip()
    t = re.sub(r"[\s.-]+", "_", t[:-2] if t.endswith("()") else t).lower()
    return t if t in noti else ""


@dataclass
class Trovata:
    inizio: int
    fine: int
    chiamate: list = field(default_factory=list)   # [(nome, dati)]; vuota = c'e' una chiamata, ma non si capisce
    in_frase: bool = False   # in mezzo a una frase: «si fa con pc_file_cambia {…}»


# ------------------------------------------------------------------------------------------------ leggere i valori
_VIRGOLETTE = {'"': re.compile(r'"(?:[^"\\]|\\.)*+"', re.S), "'": re.compile(r"'(?:[^'\\\n]|\\.)*+'")}


def _chiusa(testo: str, i: int) -> int:
    """Dove finisce la parentesi aperta in i, senza contare quelle fra virgolette. 0 = non si chiude."""
    pila, n, fine, aperte = 0, i, min(len(testo), i + _LUNGO), 0
    while n < fine:
        c = testo[n]
        if c in "\"'" and aperte < 12 and not (c == "'" and n and testo[n - 1].isalnum()):
            if m := _VIRGOLETTE[c].match(testo, n):
                n = m.end()
                continue
            aperte += 1   # non si chiudono: dopo un po' non le cerca piu', o su un testo fatto apposta non finirebbe
        if c in "([{":
            pila += 1
        elif c in ")]}":
            pila -= 1
            if pila <= 0:
                return n + 1
        n += 1
    return 0


def _oggetto(testo: str):
    """Un oggetto o un elenco scritto in JSON, in Python, o alla buona ({cosa: "x"}). None = non lo e'."""
    t = testo.strip()
    if t[:1] not in ("{", "["):
        return None
    alla_buona = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', re.sub(r'<\|"\|>(.*?)<\|"\|>', lambda m: json.dumps(m[1], ensure_ascii=False), t, flags=re.S))
    for come in (lambda: json.loads(t, strict=False), lambda: json.loads(alla_buona, strict=False), lambda: json.loads(re.sub(r",(\s*[}\]])", r"\1", alla_buona), strict=False), lambda: ast.literal_eval(t)):
        try:
            v = come()
        except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
            continue
        if isinstance(v, (dict, list)):
            return v
    return None


_NUMERO = re.compile(r"-?(?:0|[1-9]\d{0,14})(?:\.\d{1,10})?\Z")


def _scalare(v: str):
    v = v.strip()
    while len(v) > 4 and v[:2] == v[-2:] == "**":
        v = v[2:-2].strip()
    if v[:1] in ("{", "["):
        x = _oggetto(v)
        return v if x is None else x
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'`":
        if v[0] == '"':
            try:
                return json.loads(v, strict=False)
            except ValueError:
                pass
        return v[1:-1]
    if len(v) >= 2 and (v[0], v[-1]) in (("«", "»"), ("“", "”")):
        return v[1:-1]
    if _NUMERO.match(v):
        return float(v) if "." in v else int(v)
    return {"true": True, "false": False, "null": None, "none": None, "~": None}.get(v.lower(), v)


# ------------------------------------------------------------------------------------------------ righe «chiave: valore»
_COPPIA = re.compile(r"(?P<sp>[ \t]*)(?P<tr>(?:[-*•+][ \t]+)?)[*_`\"'«]{0,3}(?P<k>[^\W\d][\w .\-]{0,38}?)[*_`\"'»]{0,3}[ \t]*(?:[:=][*_`]{0,3}(?=[ \t]|$|[\"'{\[\d])|[:=](?=\S))[ \t]*(?P<v>.*)\Z")
_TRATTINO = re.compile(r"(?P<sp>[ \t]*)[-*•+][ \t]+(?P<v>.*)\Z")
_BLOCCO = re.compile(r"[|>][+-]?\d?\Z")


def _rientro(riga: str) -> int:
    return len(riga.expandtabs(4)) - len(riga.expandtabs(4).lstrip())


def _da_tabella(testo: str) -> str:
    """«| cosa | ucicinemas.it |» -> «cosa: ucicinemas.it»."""
    righe = []
    for r in testo.split("\n"):
        if re.fullmatch(r"\s*\|[\s|:\-]+\|?\s*", r):
            continue
        celle = [c.strip() for c in r.strip().strip("|").split("|")] if r.lstrip().startswith("|") else []
        righe.append(f"{celle[0]}: {celle[1]}" if len(celle) >= 2 and celle[0] else r)
    return "\n".join(righe)


def a_righe(testo: str):
    """Un testo a righe «chiave: valore», con i rientri e gli elenchi: come lo YAML, ma senza arrabbiarsi. {} se non ce n'e'."""
    righe = [r for r in _da_tabella(testo[:_LUNGO]).split("\n") if not re.fullmatch(r"\s*(?:-{3,}|\.{3})\s*", r)]
    return _gruppo(righe, 0, len(righe), 0)[0]


def _pieno(righe: list[str], i: int, fine: int) -> int:
    while i < fine and not righe[i].strip():
        i += 1
    return i


def _gruppo(righe: list[str], i: int, fine: int, giu: int):
    """(il valore del gruppo di righe che comincia in i, la riga dopo)."""
    i = _pieno(righe, i, fine)
    if i >= fine or giu > 8:
        return None, fine if giu > 8 else i
    r0 = _rientro(righe[i])
    if (t := _TRATTINO.match(righe[i])) and not righe[i].lstrip().startswith("**"):
        elenco = []
        while (i := _pieno(righe, i, fine)) < fine and _rientro(righe[i]) == r0 and (t := _TRATTINO.match(righe[i])):
            j = i + 1
            while j < fine and (not righe[j].strip() or _rientro(righe[j]) > r0):
                j += 1
            if _COPPIA.match(t["v"]) and t["v"].strip()[:1] not in "{[\"":
                dentro = [" " * (r0 + 2) + t["v"], *righe[i + 1:j]]
                elenco.append(_gruppo(dentro, 0, len(dentro), giu + 1)[0])
            else:
                elenco.append(_scalare(" ".join([t["v"], *(r.strip() for r in righe[i + 1:j] if r.strip())])))
            i = j
        return elenco, i
    dati: dict = {}
    while (i := _pieno(righe, i, fine)) < fine and _rientro(righe[i]) >= r0:
        m = _COPPIA.match(righe[i])
        if not m or _TRATTINO.match(righe[i]) and _rientro(righe[i]) == r0 and dati and not m["tr"]:
            i += 1
            continue
        if m["tr"] and dati and _rientro(righe[i]) == r0:   # un elenco allo stesso rientro della chiave di prima: «parametri:», e sotto «- cosa: …»
            vuota = next((k for k in reversed(dati) if dati[k] is None), None)
            valore, i = _gruppo(righe, i, fine, giu + 1)
            if vuota is not None:
                dati[vuota] = valore
            else:
                for x in valore if isinstance(valore, list) else ():
                    if isinstance(x, dict):
                        dati.update({k: v for k, v in x.items() if k not in dati})
            continue
        qui, k, v, i = _rientro(righe[i]), m["k"].strip(), m["v"].strip(), i + 1
        j = i
        while j < fine and (not righe[j].strip() or _rientro(righe[j]) > qui):
            j += 1
        if _BLOCCO.match(v):
            sotto = righe[i:j]
            while sotto and not sotto[-1].strip():
                sotto.pop()
            taglia = min((_rientro(r) for r in sotto if r.strip()), default=0)
            dati[k] = "\n".join(r.expandtabs(4)[taglia:] for r in sotto) if v[0] == "|" else " ".join(r.strip() for r in sotto)
            i = j
        elif not v:
            dati[k], i = (_gruppo(righe, i, j, giu + 1)[0], j) if _pieno(righe, i, j) < j else (None, i)
        elif v[0] in "{[" and not _chiusa(v, 0):   # un JSON che continua sotto
            resto = "\n".join([v, *righe[i:fine]])
            n = _chiusa(resto, 0)
            dati[k] = _scalare(resto[:n] if n else v)
            i += resto[:n].count("\n") if n else 0
        else:
            resto = [r.strip() for r in righe[i:j] if r.strip()]
            if resto and not any(_COPPIA.match(r) for r in righe[i:j] if r.strip()):   # il valore continua nella riga sotto, rientrata
                v, i = " ".join([v, *resto]), j
            dati[k] = _scalare(v)
    return dati, i


# ------------------------------------------------------------------------------------------------ dall'oggetto alla chiamata
def _dati_di(x) -> dict:
    """I dati di una chiamata, in qualunque scatola stiano. {"": valore} = un valore solo, senza il nome."""
    if isinstance(x, str) and x.strip()[:1] in ("{", "[") and (v := _oggetto(x)) is not None:
        x = v
    if isinstance(x, dict):
        if len(x) == 1 and _liscia(k := next(iter(x))) in _CHIAVI_DATI and isinstance(x[k], dict):
            return _dati_di(x[k])
        return {str(k).strip().strip(_SEGNI): v for k, v in x.items()}
    if isinstance(x, list):
        fuori: dict = {}
        for v in x:
            if not isinstance(v, dict):
                return {"": x[0]} if len(x) == 1 and isinstance(x[0], (str, int, float)) else {}
            chiavi = {_liscia(k): k for k in v}
            coppia = next(((chiavi[a], chiavi[b]) for a, b in _NOME_VALORE if a in chiavi and b in chiavi), None)
            fuori.update({str(v[coppia[0]]): v[coppia[1]]} if coppia else {str(k).strip().strip(_SEGNI): w for k, w in v.items()})
        return fuori
    return {} if x is None or x == "" else {"": x}


def _nell_oggetto(x, noti, fuori: list, giu: int = 0) -> None:
    """Le chiamate dentro un oggetto gia' letto: {"funzione": …, "parametri": {…}}, {"pc_browser_apri": {…}}, {"tool_calls": […]}…"""
    if giu > 6 or len(fuori) >= MASSIMO:
        return
    if isinstance(x, list):
        for v in x:
            _nell_oggetto(v, noti, fuori, giu + 1)
    if not isinstance(x, dict) or {"type", "properties"} <= set(x):   # la descrizione di uno strumento, non una chiamata
        return
    chiavi = {_liscia(k): k for k in x}
    for c in _CHIAVI_NOME:
        if c not in chiavi or not (nome := _nome(x[chiavi[c]], noti)):
            continue
        scatola = next((chiavi[d] for d in _CHIAVI_DATI if d in chiavi and x[chiavi[d]] not in (None, "", {}, [])), None)
        if "_" not in nome and scatola is None and not _DI_UNA_CHIAMATA.search(c):   # «Nome: Musica»: e' una parola come le altre
            continue
        dati = _dati_di(x[scatola]) if scatola is not None else _dati_di({k: v for k, v in x.items() if k != chiavi[c] and _liscia(k) not in (*_CHIAVI_DATI, "id", "type", "thought", "pensiero", "tipo")})
        if "properties" not in dati:
            fuori.append((nome, dati))
        return
    suoi = [(n, v) for k, v in x.items() if (n := _nome(k, noti))]
    if suoi:
        fuori.extend((n, _dati_di(v)) for n, v in suoi[:MASSIMO])
        return
    for v in x.values():
        if isinstance(v, (dict, list)):
            _nell_oggetto(v, noti, fuori, giu + 1)


# ------------------------------------------------------------------------------------------------ cercarle nel testo
_DECORO = r"[ \t>*_`\"'«“{\[(|•·#+-]{0,10}(?:\d{1,2}[.)][ \t]{1,3})?"
_CHIAVE = "(?:" + "|".join(re.escape(k).replace(r"\ ", "[ _-]?") for k in sorted(_CHIAVI_NOME, key=len, reverse=True)) + ")"


@lru_cache(maxsize=16)
def _regole(noti: frozenset) -> tuple[re.Pattern, re.Pattern, re.Pattern]:
    """(una riga che comincia una chiamata, il nome con la parentesi o la graffa in mezzo a una frase, il nome dentro un'etichetta)."""
    nomi = "|".join(re.escape(n).replace("_", "[_-]") for n in sorted(noti, key=len, reverse=True)) or r"(?!)"
    lunghi = "|".join(re.escape(n) for n in sorted((n for n in noti if "_" in n), key=len, reverse=True)) or r"(?!)"
    prima = r"(?:(?:await|return|print\(|>>>|\$|const|let|var)[ \t]{0,3}){0,2}(?:[a-z_]\w{0,30}[ \t]{0,2}=[ \t]{0,2})?(?:(?:await|print\()[ \t]{0,2})?(?:(?:functions?|tools?|default_api|api|jack)\.)?"
    return (re.compile(rf"(?im)^(?P<deco>{_DECORO})(?:(?P<chiave>{_CHIAVE})[*_`\"'»]{{0,4}}[ \t]{{0,3}}(?:[:=|>]|-{{1,2}}>|→){{1,2}}[ \t*_`\"'«<(\[]{{0,6}}(?:(?:functions?|tools?|default_api|api)\.)?(?P<nome1>{nomi})|{prima}(?P<nome2>{nomi}))(?![\w-])"),
            re.compile(rf"(?<![\w./-])(?P<nome>{lunghi})(?P<apre>[ \t]?\((?=[^)])|[`*]{{0,3}}\s{{0,3}}\{{(?=\s{{0,20}}[\"'\w<]))"),
            re.compile(rf"(?i)<(?:(?P<nome1>{lunghi})(?=[\s/>])|[a-z_]{{3,20}}\s[^<>]{{0,60}}?\bname\s{{0,2}}=\s{{0,2}}[\"'](?:functions\.)?(?P<nome2>{nomi})[\"']|(?:{_CHIAVE.replace('[ _-]?', '[_-]?')})>\s{{0,10}}(?P<nome3>{nomi})\s{{0,10}}</)"))


_FOGLIA = re.compile(r"<(?P<k>[\w.-]{1,40})(?P<attr>[^<>]{0,300})>(?P<v>[^<]{0,9000})</(?P=k)\s{0,3}>")
_ATTRIBUTO = re.compile(r"([\w-]{1,40})\s{0,2}=\s{0,2}(?:\"([^\"]{0,4000})\"|'([^']{0,4000})')")
_OPZIONE = re.compile(r"(?:(?<=\s)|\A)(?:--?(?P<k1>[a-z_]\w{0,30})(?:[ \t]{1,3}|=)|(?P<k2>[a-z_]\w{0,30})[ \t]?[=:][ \t]?)(?P<v>\"(?:[^\"\\]|\\.){0,4000}\"|'[^'\n]{0,4000}'|[^\s\"'][^\s]{0,2000})", re.I)
_UNA_PAROLA = re.compile(r"\A(?:\"[^\"\n]{1,400}\"|'[^'\n]{1,400}'|«[^»\n]{1,400}»|`[^`\n]{1,400}`|[^\s\"'«`]{2,300})\Z")


def _da_python(testo: str, noti, solo_in_cima: bool = True) -> list:
    """Le chiamate di un pezzo di Python coi loro dati scritti per esteso. Quelle dentro una funzione sono codice, non chiamate."""
    try:
        albero = ast.parse(testo.strip())
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    fuori, detti = [], {}
    for riga in albero.body:
        if isinstance(riga, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(riga, ast.Assign) and len(riga.targets) == 1 and isinstance(riga.targets[0], ast.Name):   # url = "ucicinemas.it", e sotto pc_browser_apri(url)
            try:
                detti[riga.targets[0].id] = ast.literal_eval(riga.value)
            except (ValueError, SyntaxError, TypeError, RecursionError):
                pass
        for n in ast.walk(riga):
            nome = _nome(n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else "", noti) if isinstance(n, ast.Call) else ""
            if not nome:
                continue
            dati, intera = {}, True
            for quale, v in [*enumerate(n.args), *((k.arg, k.value) for k in n.keywords)]:
                try:
                    x = ast.literal_eval(v)
                except (ValueError, SyntaxError, TypeError, RecursionError):
                    x = detti.get(v.id) if isinstance(v, ast.Name) else ast.unparse(v) if isinstance(v, ast.Attribute) and re.fullmatch(r"[\w.]+", ast.unparse(v)) else None
                    if x is None:
                        intera = False
                        continue
                if quale is None or quale == 0 and isinstance(x, dict) and not n.keywords:
                    dati.update(x if isinstance(x, dict) else {})
                else:
                    dati["" if quale == 0 else quale] = x   # «pc_browser_apri("ucicinemas.it")»: il primo e' il dato principale
            if intera:
                fuori.append((nome, {k: v for k, v in dati.items() if not isinstance(k, int)}))
    return fuori


def _senza_virgolette(testo: str) -> dict | None:
    """«(url=https://www.videolan.org)», «(numero=2, nome=Scarica VLC)»: cosi' l'app racconta i passi di prima, e un'AI li ricopia."""
    coppie = [re.fullmatch(r"\s*([a-z_]\w{0,30})\s*[=:]\s*(\S.*?)\s*", x, re.S) for x in re.split(r",\s*(?=[a-z_]\w{0,30}\s*[=:])", testo.strip()[1:-1])]
    if not coppie or not all(coppie) or any(m[2] == m[1] or re.search(r"[(){}]|\s\+\s|\bf[\"']", m[2]) and m[2][:1] not in "\"'" for m in coppie):   # url=url: e' il nome di una variabile
        return None
    return {m[1]: _scalare(m[2]) for m in coppie}


def _con_le_parentesi(nome: str, testo: str, noti) -> list:
    """I dati fra parentesi, scritti in Python, in JSON o alla buona."""
    if fatte := _da_python(f"{nome}{testo}", noti):
        return fatte
    if (x := _oggetto(testo.strip()[1:-1])) is not None:
        return [(nome, _dati_di(x))]
    dati = _senza_virgolette(testo) if len(testo) > 2 else None
    return [(nome, dati)] if dati else []


def _da_etichette(testo: str, m: re.Match, noti) -> tuple[int, str, dict]:
    """<pc_browser_apri><cosa>x</cosa></pc_browser_apri>, <pc_browser_apri cosa="x"/>, <tool name="…">…</tool>, <funzione>…</funzione><parametri>…</parametri>."""
    nome = next(n for n in (m["nome1"], m["nome2"], m["nome3"]) if n)
    apre = testo[m.start():].split(">", 1)[0]
    sua = re.match(r"<([\w.-]+)", apre)
    dati = {k: _scalare(a or b) for k, a, b in _ATTRIBUTO.findall(apre) if k.lower() not in ("name", "id")}
    fine = m.start() + len(apre) + 1
    if not apre.endswith("/"):
        chiude = re.compile(rf"</{re.escape(sua[1])}\s{{0,3}}>", re.I).search(testo, fine) if sua and not m["nome3"] else None
        fino = chiude.start() if chiude else next((x.start() for x in re.finditer(r"\n[ \t]{0,200}\n(?!\s{0,200}<)", testo) if x.start() > fine), len(testo))
        dentro = testo[fine:fino]
        foglie = {f["k"]: _scalare(f["v"]) for f in _FOGLIA.finditer(dentro) if _liscia(f["k"]) not in _CHIAVI_NOME or not _nome(f["v"], noti)}
        for f in _FOGLIA.finditer(dentro):   # <parameter name="cosa">x</parameter>
            if a := re.search(r"\bname\s{0,2}=\s{0,2}[\"']([^\"']{1,60})[\"']", f["attr"]):
                foglie.pop(f["k"], None)
                foglie[a[1]] = _scalare(f["v"])
        scatole = [k for k in foglie if _liscia(k) in _CHIAVI_DATI]
        if len(foglie) == 1 and scatole:
            foglie = _dati_di(foglie[scatole[0]])
        nudo = dentro.strip()
        dati |= foglie or (_dati_di(_oggetto(nudo)) if nudo[:1] == "{" else _dati_di(a_righe(nudo)) if ":" in nudo and "\n" in nudo else {"": nudo} if nudo and "<" not in nudo and _UNA_PAROLA.match(nudo) else {})
        fine = chiude.end() if chiude else fino
    return fine, _nome(nome, noti), dati


_RIGA_SUA = re.compile(r"(?i)\s*+(?:\Z|[|<{}\[\](),]|\d{1,2}[.)]\s|[-*•+][ \t]{1,6}[*_`\"']{0,3}\w[\w .-]{0,37}[*_`\"']{0,3}[ \t]{0,6}[:=]|[*_`\"']{0,3}[a-zà-ú_][\w-]{0,30}(?:[ _-][a-z]\w{0,20}){0,2}[*_`\"']{0,3}[ \t]{0,6}[:=])")


def _righe_sue(testo: str, da: int) -> int:
    """Fin dove arrivano le righe della chiamata cominciata prima di da: rientrate, «chiave: valore», parentesi. Una riga vuota si passa solo se dopo continua."""
    fine = testo.find("\n", da)
    if fine < 0:
        return len(testo)
    i = fine + 1
    while i < len(testo):
        j = testo.find("\n", i)
        j = len(testo) if j < 0 else j
        riga = testo[i:j]
        if riga.strip():
            if riga.lstrip().startswith("```") or not (riga[:1] in " \t" or _RIGA_SUA.match(riga)):
                break
            fine = j
        i = j + 1
    return fine


def _dalla_riga(testo: str, m: re.Match, noti, fino: int, chiuso: bool) -> Trovata | None:
    """La chiamata che comincia su questa riga. chiuso: sta in un riquadro, e li' non c'e' altro. None = e' una frase che ne parla."""
    nome, chiave = _nome(m["nome1"] or m["nome2"], noti), bool(m["chiave"])
    inizio, corto = m.start(), "_" not in nome
    resto = testo[m.end():fino]
    testa = re.match(r"[`*\"'»”\])]{0,4}[ \t]{0,3}", resto).end()
    poi = resto[testa:]
    if poi[:1] == "(":   # Python: con le parentesi
        n = _chiusa(testo, m.end() + testa)
        fatte = _con_le_parentesi(nome, testo[m.end() + testa:n], noti) if n else []
        if corto and not fatte and (chiuso or codice_chiesto() or " " in resto[:testa] or n and testo[n:].split("\n", 1)[0].strip(" \t`*_.;")):   # «calcola(a, b)», «calcola(2+2) dà 4», «Musica (ore 21)»: e' una formula, una scaletta o del codice, non una chiamata
            return None
        fine = _righe_sue(testo[:fino], n) if n and chiuso else n + len(re.match(r"[`*_)\]]{0,4}", testo[n:n + 4]).group()) if n else fino
        return Trovata(inizio, fine, fatte)
    if corto and poi[:1] != "{" and (not chiave or not _DI_UNA_CHIAMATA.search(_liscia(m["chiave"])) and not _HA_I_DATI.search(testo, m.end(), m.end() + 400)):   # «Meteo per Pisa: …», «Nome: Musica»
        return None
    if corto and poi[:1] != "{" and not re.match(r"[ \t`*_\"'»”)\]|,;.:=>-]{0,12}(?:\Z|[\n\[{(]|[^\n]{0,200}\b(?:param|argom|argum|args|input|payload)|\w{1,40}[ \t]?=)", poi, re.I):   # «Nome: Musica in piazza», «Metodo: ripasso attivo»: la riga continua, e' una frase
        return None
    a_capo = resto.split("\n", 1)[0].strip(" \t`*_\"':=>-|,.;”»)]")
    sotto = _righe_sue(testo[:fino], m.end())
    if g := re.match(r"(?:[`*\"'»,:=>|\s]|\b(?:con|with|e|and)\b|(?:[a-z]{2,12}[ _-]?){1,3}[\"'*`]{0,3}\s{0,3}[:=]){0,8}(?=[{\[])", resto, re.I):   # il JSON subito dopo, o dopo «Action Input:»
        n = _chiusa(testo, m.end() + g.end())
        if n and (x := _oggetto(testo[m.end() + g.end():n])) is not None and (dati := _dati_di(x)):
            return Trovata(inizio, n + len(re.match(r"[ \t`*_\"')\]}]{0,4}", testo[n:n + 4]).group()), [(nome, dati)])
    if a_capo[:1] in "{[(<" and a_capo:   # c'era altro, e non si legge
        return Trovata(inizio, sotto) if not corto else None
    if "\n" in testo[m.end():sotto] or chiave or poi[:1] in ":=|":
        fuori: list = []
        dati_sotto = testo[testo.find("\n", m.end()) + 1 or sotto:sotto].split("\n")
        rientro = min((_rientro(r) for r in dati_sotto if r.strip()), default=0)   # il nome puo' stare a sinistra dei suoi dati: «pc_browser_apri:», e sotto, rientrato, «cosa: …»
        in_testa = f"input: {a_capo}\n" if a_capo and (poi[:1] in ":=|" and not chiave) else f"{a_capo}\n" if a_capo else ""
        _nell_oggetto(a_righe(f"{m['chiave'] or 'strumento'}: {nome}\n{in_testa}" + "\n".join(r.expandtabs(4)[rientro:] for r in dati_sotto)), noti, fuori)
        if fuori and (nudo := fuori[0][1].get("")) is not None and not chiuso and not (isinstance(nudo, (int, float)) or _UNA_PAROLA.match(str(nudo))):
            return None if not chiave or corto and not _SCATOLA_SUA.search(testo, m.start(), sotto) else Trovata(inizio, sotto)   # «pc_browser_apri: apre un sito nel browser»: spiega che cos'e'
        if fuori and (fuori[0][1] or chiave or chiuso):
            return Trovata(inizio, sotto, fuori)
        return Trovata(inizio, sotto) if chiave and not corto else None
    riga = resto.split("\n", 1)[0]
    dette = " " + riga[testa:].rstrip("`*_ ")
    opzioni = {(o["k1"] or o["k2"]): _scalare(o["v"].rstrip(",;")) for o in _OPZIONE.finditer(dette)}
    fine = m.end() + len(riga)
    if opzioni and (chiuso or not _OPZIONE.sub("", dette).strip(" ,;.")):   # «data_ora senza fuso: l'ora…» e' una frase
        return Trovata(inizio, fine, [(nome, opzioni)])
    if a_capo and not corto and not _nome(a_capo, noti) and (chiuso or _UNA_PAROLA.match(riga[testa:].strip(" \t`*_]")) and (re.search(r"[\d./\\\"«']", riga[testa:]) or m["deco"].strip())):
        return Trovata(inizio, fine, [(nome, {"": _scalare(riga[testa:].strip(" \t`*_]"))})])
    if not a_capo and not corto and (chiuso or m["deco"].strip(" \t")):
        return Trovata(inizio, fine, [(nome, {})])
    return None


def _capo(m: re.Match) -> tuple[str, int]:
    """Com'e' scritta la riga che comincia una chiamata: (la chiave, il rientro)."""
    return _liscia(m["chiave"] or ""), len(re.match(r"[ \t]*", m["deco"]).group().expandtabs(4))


def _dove_finisce(pezzo: str, capi: list[re.Match], n: int) -> int:
    """«funzione: A / parametri: … / funzione: B / parametri: …», senza niente in mezzo: ognuna coi suoi dati. Leggendole insieme restava solo l'ultima, e partiva quella (28/12/2026)."""
    qui = _capo(capi[n])
    for dopo in capi[n + 1:n + 6]:
        if _capo(dopo) == qui and (qui[0] or "\n" in pezzo[capi[n].end():dopo.start()].rstrip()):   # senza la chiave davanti («pc_browser_apri» e basta) serve almeno una riga di dati in mezzo
            return dopo.start()
    return len(pezzo)


def _in_un_pezzo(testo: str, da: int, a: int, noti, chiuso: bool) -> list[Trovata]:
    """Le chiamate fra da e a: fuori dai riquadri, o dentro uno (chiuso)."""
    pezzo, fuori = testo[da:a], []
    righe, in_mezzo, etichette = _regole(noti)
    if not re.search("|".join(("_", *(n for n in noti if "_" not in n))), pezzo, re.I):
        return []
    presi: list[tuple[int, int]] = []
    libero = lambda i: not any(x <= i < y for x, y in presi)  # noqa: E731

    def metti(t: Trovata) -> None:
        presi.append((t.inizio, t.fine))
        fuori.append(Trovata(da + t.inizio, da + t.fine, t.chiamate, t.in_frase))
    # Gli oggetti JSON che nominano uno strumento, dovunque siano
    prove = 0
    for m in re.finditer(r"(?m)(?:^[ \t>*`-]{0,6}|(?<=[:=\s(]))[\[{](?=[\s\[{\"'\w<])", pezzo):
        i = m.end() - 1
        if prove >= 24 or not libero(i) or not any(n in pezzo[i:i + 900] for n in noti):
            continue
        prove += 1
        n = _chiusa(pezzo, i)
        x = _oggetto(pezzo[i:n] if n else pezzo[i:])
        trovate: list = []
        if x is not None:
            _nell_oggetto(x, noti, trovate)
        if trovate:
            metti(Trovata(m.start(), n or len(pezzo), trovate))
    for m in etichette.finditer(pezzo):
        if libero(m.start()):
            fine, nome, dati = _da_etichette(pezzo, m, noti)
            metti(Trovata(m.start(), fine, [(nome, dati)]))
    if chiuso and not fuori:
        if di_python := _da_python(pezzo, noti):
            return [Trovata(da, a, di_python)]
        tutto: list = []
        _nell_oggetto(a_righe(pezzo), noti, tutto)
        if tutto and "\n---" not in pezzo and len(righe.findall(pezzo)) == 1 and tutto[0][1]:   # anche coi dati scritti prima del nome
            return [Trovata(da, a, tutto)]
    a_vuoto, capi = 0, list(islice(righe.finditer(pezzo), 400))
    for quale, m in enumerate(capi):
        if a_vuoto >= 40:   # «nome: musica» mille volte: e' un elenco, non sono chiamate
            break
        if libero(m.start() + len(m["deco"])) and libero(m.end() - 1):
            if t := _dalla_riga(pezzo, m, noti, _dove_finisce(pezzo, capi, quale), chiuso):
                metti(t)
            else:
                a_vuoto += 1
    for m in in_mezzo.finditer(pezzo):   # «Apro il sito con pc_browser_apri(url="ucicinemas.it")»
        if not libero(m.start()):
            continue
        i = m.end() - 1
        n = _chiusa(pezzo, i)
        if pezzo[i] == "(":
            trovate = _con_le_parentesi(m["nome"], pezzo[i:n], noti) if n else []
        else:
            trovate = [(m["nome"], _dati_di(x))] if n and isinstance(x := _oggetto(pezzo[i:n]), dict) and x else []
        if trovate and any(d for _n, d in trovate):
            metti(Trovata(m.start(), n + len(re.match(r"[`*_]{0,3}", pezzo[n:n + 3]).group()), trovate, True))
    return sorted(fuori, key=lambda t: t.inizio)


_RIQUADRO = re.compile(r"(?m)^[ \t>]{0,8}(?P<segni>`{3,}|~{3,})[^\n`]{0,40}\n(?P<dentro>.*?)(?:^[ \t>]{0,8}(?P=segni)[ \t]*$|\Z)", re.S)
_TITOLO = re.compile(r"[ \t>]{0,8}(?:`{3,}|~{3,})[ \t]{0,3}(?P<n>[\w.:/-]{3,60})[ \t]*\n")   # «```pc_browser_apri», e sotto solo i dati: il nome e' il titolo del riquadro (28/12/2026, con un'AI vera)
_NON_SONO = re.compile(r"(?im)^[ \t>]{0,8}(?:```|~~~)[ \t]*(?:scelta|suggerimenti|mermaid|html|css|sql|diff)\b")


def trova(testo, noti=NOMI) -> list[Trovata]:
    """Le chiamate scritte nel testo, in ordine. Con «chiamate» vuote c'e' una chiamata, ma non si capisce."""
    if not isinstance(testo, str) or not testo:
        return []
    try:
        return _trova(testo[:_LUNGO * 2], frozenset(noti))
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError) as errore:   # passa di qui ogni risposta: un testo che non si legge non deve fermarla
        print(f"[chiamate scritte] un testo che non si legge: {type(errore).__name__}: {errore}", file=sys.stderr)
        return []


# «meteo», «calcola», «musica» sono anche parole di tutti e nomi buoni per una funzione: in un programma chiesto dall'utente sono suoi, e il codice resta intero (30/12/2026).
_DATI_SUOI = {"chiamami": {"testo", "quando", "ripeti"}, "meteo": {"luogo", "giorni", "citta", "città", "localita", "località", "posto", "location", "city", "place", "days", "query"}, "youtube": {"azione", "cosa", "id", "account", "query"},
              "calcola": {"espressione", "expression", "calcolo", "formula", "query"}, "ripasso": {"mazzo", "azione"}, "musica": {"azione", "cosa", "tipo", "brani", "volume", "account", "query"}, "naviga": {"destinazione", "mezzo", "destination"}}
_SCATOLA_SUA = re.compile(r"(?i)\b(?:param\w*|argom\w*|argum\w*|args|kwargs|\w*input|payload|properties)[\"'*`_]{0,4}\s{0,3}[:=|>]")
_LO_CHIAMA = re.compile(r"(?i)(?:strument\w*|tool\w*|funzion\w*|function\w*|recipient[ _]name|\"name\")[\"'*`_]{0,4}\s{0,3}[:=|>]")
_DEL_CODICE = re.compile(r"(?m)^\s{0,40}(?:(?:export|async|public|private|static)\s{1,3})*(?:def|class|function|const|let|var|import|from\s+\S+\s+import|return|for|while|if|else|try|func|fn|#include|using)\b[^\n]*|=>|\);\s*$")
_SI_CHIAMA = r"(?P<{}>[a-z_]\w{{2,40}})"
_DEFINITO = re.compile(rf"(?im)^[^\n]{{0,80}}?\b(?:def|function\*?|func|fun|fn|class|const|let|var|val|void|int|float|double|string|bool)[ \t]{{1,3}}{_SI_CHIAMA.format('a')}\b"
                       rf"|^[ \t]{{0,20}}{_SI_CHIAMA.format('b')}[ \t]{{0,3}}[:=][ \t]{{0,3}}(?:async\b|function\b|lambda\b|\([^()\n]{{0,200}}\)[ \t]{{0,3}}=>|\w{{1,40}}[ \t]{{0,3}}=>)|^[ \t]{{0,20}}(?P<c>[a-z_]\w{{2,40}})[ \t]{{0,2}}\([^()\n]{{0,200}}\)[ \t]{{0,3}}\{{")
_IMPORTATI = re.compile(r"(?m)^[ \t]{0,20}(?:from[ \t]{1,3}(?!(?:functions?|tools?|default_api|api|strumenti|jack)\b)[\w.]{1,80}[ \t]{1,3})?import[ \t]{1,3}([^\n]{1,300})")
_NOMI_DELL_UTENTE: contextvars.ContextVar[frozenset] = contextvars.ContextVar("nomi_dell_utente", default=frozenset())
_GIA_DETTI: contextvars.ContextVar[frozenset] = contextvars.ContextVar("gia_detti", default=frozenset())   # le funzioni nella parte di questa risposta gia' mostrata
_UN_PROGRAMMA = re.compile(r"(?i)\b(?:scriv|riscriv|fa(?:i|mmi|re|cci)|crea|svilupp|program|costru|aggiung|corregg|modific|sistem)\w*\b[^.!?\n]{0,40}\b(?:programm(?:a|i|ino)|calcolatrice|funzion[ei]|script|bot|gioco|classe)\b(?!\s+(?:di|del|dei|della)\s+(?:cinema|tv|sera|viaggio|allenamento|studio))|"
                           r"\b(?:in|con)\s+(?:java|c\+\+|c#|php|kotlin|swift|typescript|node|react|rust|golang|bash|powershell|arduino|vba)\b")
_CONTINUA = re.compile(r"(?i)\W{0,4}(?:e|ma|ora|adesso|poi|ok|sì|si|no|anche|usa\w*|aggiungi\w*|cambia\w*|modifica\w*|corregg\w*|sistema\w*|rif\w+|riscriv\w*|un\s+altr\w+|spiega\w*|continua|non\s+(?:va|funziona)|mi\s+d[aà])\b")
_E_ALTRO = re.compile(r"(?i)\bche\s+tempo\s+f|\bpiove|\bmett\w+\s+(?:la\s+)?musica|\bquanto\s+fa\b")


def codice_chiesto() -> bool:
    """L'utente, adesso, vuole un programma o parla del suo. Le parole sue, senza gli appunti dell'app; quelle di prima solo se continua il discorso («aggiungi i gradi»)."""
    if not (sapute := PAROLE_SUE.get()):
        return False
    vuole = lambda t: bool(VUOLE_CODICE.search(t) or _UN_PROGRAMMA.search(t))  # noqa: E731
    ultima, tutte = sapute
    return vuole(ultima) or len(ultima) < 120 and bool(_CONTINUA.match(ultima)) and not _E_ALTRO.search(ultima) and vuole(tutte)


def definiti(testo: str) -> set[str]:
    """I nomi di funzione che un testo si e' scritto da solo, o ha preso da una libreria."""
    fuori = {(m["a"] or m["b"] or m["c"]).lower() for m in _DEFINITO.finditer(testo)}
    for m in _IMPORTATI.finditer(testo):
        fuori |= {p.lower() for p in re.findall(r"\w+", m[1])}
    return {n for n in fuori if not n.startswith("pc_")}


def _e_una_chiamata(nome: str, dati: dict, pezzo: str, suoi: set[str]) -> bool:
    """Un nome che e' anche una parola, o una funzione dell'utente: e' una chiamata solo se lo dice, o se i dati sono i suoi."""
    if nome in suoi or nome in _NOMI_DELL_UTENTE.get() and ("_" in nome or codice_chiesto()) or "_" not in nome and (codice_chiesto() or "```" in pezzo and _DEL_CODICE.search(pezzo)):
        return bool(_LO_CHIAMA.search(pezzo) and _SCATOLA_SUA.search(pezzo))
    if "_" in nome:
        return True
    return bool(re.search(rf"(?i)\b{nome}[`*_\"']{{0,3}}\s?\(", pezzo) or _SCATOLA_SUA.search(pezzo) or re.match(rf"(?i)\W*<\w*", pezzo) or {_liscia(k) for k in dati} & _DATI_SUOI.get(nome, set()))


def _trova(t: str, noti: frozenset) -> list[Trovata]:
    suoi, fuori = definiti(t) | _GIA_DETTI.get(), []
    for x in _tutte(t, noti):
        vere = [c for c in x.chiamate if _e_una_chiamata(*c, t[x.inizio:x.fine], suoi)]
        if vere or not x.chiamate:
            fuori.append(Trovata(x.inizio, x.fine, vere, x.in_frase))
    return fuori


def _tutte(t: str, noti: frozenset) -> list[Trovata]:
    fuori, qui = [], 0
    for m in _RIQUADRO.finditer(t):
        fuori += _in_un_pezzo(t, qui, m.start(), noti, False)
        qui = m.end()
        if _NON_SONO.match(m[0]):
            continue
        dentro = _in_un_pezzo(t, m.start("dentro"), m.end("dentro"), noti, True)
        if not dentro and (titolo := _TITOLO.match(m[0])) and "_" in (nome := _nome(titolo["n"], noti) or ""):
            col_nome, solo = f"strumento: {nome}\n{m['dentro']}", m["dentro"].strip()
            dentro = [Trovata(m.start(), m.end(), [(nome, {"": _scalare(solo)})])] if _UNA_PAROLA.match(solo) and solo[0] not in "{[" else _in_un_pezzo(col_nome, 0, len(col_nome), noti, True)
        if dentro:   # il riquadro se ne va intero: attorno alla chiamata non c'e' altro da leggere
            fuori.append(Trovata(m.start(), m.end(), [c for x in dentro for c in x.chiamate]))
    return [*fuori, *_in_un_pezzo(t, qui, len(t), noti, False)]


def _tutta_la_frase(testo: str, t: Trovata) -> tuple[int, int]:
    """«Apro il sito con pc_browser_apri(…).»: senza la chiamata resterebbe «Apro il sito con»."""
    prima = max((m.end() for m in re.finditer(r"[.!?…:][*_»\")]{0,3}[ \t]+|\n", testo[:t.inizio])), default=0)
    dopo = re.search(r"[.!?…](?=\s|\Z)|\n|\Z", testo[t.fine:])
    return prima, t.fine + (dopo.end() if dopo[0] != "\n" else dopo.start())


# «Thought: devo aprire il sito / Action: pc_browser_apri / Action Input: … / Observation: …»: anche il pensiero e il risultato inventato fanno parte della chiamata, e da soli non sono una risposta (28/12/2026).
_PENSA = re.compile(rf"(?im)^{_DECORO}(?:thoughts?|pensiero|observation)[*_`\"']{{0,3}}[ \t]{{0,3}}:")
_FINALE = re.compile(rf"(?im)^{_DECORO}(?:final[ _]answer|risposta finale)[*_`\"']{{0,3}}[ \t]{{0,3}}:[ \t*_]{{0,4}}")
PENSA_IN_TESTA = re.compile(rf"(?i)\s{{0,6}}{_DECORO}(?:thoughts?|pensiero)[*_`\"']{{0,3}}[ \t]{{0,3}}:")
_PENSA_E_BASTA = re.compile(rf"(?i)\s{{0,6}}{_DECORO}(?:thoughts?[*_`\"']{{0,3}}[ \t]{{0,3}}:|pensiero[*_`\"']{{0,3}}[ \t]{{0,3}}:[ \t*_]{{0,4}}(?:devo|dovrei|ora|adesso|prima|per prima|apro|cerco|l['’]utente|bisogna|serve)\b)[^\n]{{0,1500}}\s{{0,6}}")


def _senza_pensieri(t: str) -> str:
    if not (m := _PENSA.search(t)):
        return t
    finale = _FINALE.search(t, m.end())
    return t[:m.start()] + (t[finale.end():] if finale else "")


def togli_dopo(prima: str, resto: str, noti=NOMI):
    """togli(), per la coda di una risposta di cui «prima» si e' gia' visto: le funzioni scritte la' valgono anche qui."""
    segno = _GIA_DETTI.set(frozenset(definiti(prima)))
    try:
        return togli(resto, noti)
    finally:
        _GIA_DETTI.reset(segno)


def togli(testo, noti=NOMI):
    """Il testo senza le chiamate. Se non ce n'e', com'era."""
    if not (trovate := trova(testo, noti)):
        return testo
    fuori, qui = [], 0
    for t in trovate:
        inizio, fine = _tutta_la_frase(testo, t) if t.in_frase else (t.inizio, t.fine)
        if fine > qui:
            fuori.append(_senza_pensieri(testo[qui:max(inizio, qui)]))
            qui = fine
    return re.sub(r"\n{3,}", "\n\n", "".join([*fuori, _senza_pensieri(testo[qui:])])).strip()


def si_immagina(testo, noti=NOMI) -> bool:
    """«Apri, leggi, clicca «Cardinale», leggi, clicca «Acquista ora»…»: tre passi di fila nella stessa pagina, senza averne visto uno. Parte solo il primo, e il resto non serve aspettarlo: una volta ne ha scritti venti in
    44 secondi, e in fondo all'utente restava «il passaggio era troppo lungo: scrivi «continua»» (28/12/2026, con un'AI vera)."""
    volte: dict = {}
    for t in trova(testo, noti):
        for nome, dati in t.chiamate:
            if _SCHERMO.match(nome):
                mano = (nome.startswith("pc_browser"), str(dati.get("mano") or 1))
                volte[mano] = volte.get(mano, 0) + 1
    return max(volte.values(), default=0) >= 3


VUOLE_CODICE = re.compile(r"(?i)\b(?:ya?ml|json|xml|html|css|sql|python|javascript|regex|codic[ei]\b(?! (?:fiscale|postale|sconto|promo|di|del|a|che|per))|code|script|funzion[ei]|function|api|schema|config\w*|workflow|docker\w*)\b")
_FORTI = tuple(k for k in _CHIAVI_NOME if _DI_UNA_CHIAMATA.search(k))


def sconosciuta(testo, messages=()) -> tuple[str, dict] | None:
    """Tutta la risposta e' una chiamata a uno strumento che non esiste («{"name": "open_url", "arguments": {…}}»): (nome, dati). None = no, o l'utente parla di codice."""
    if not isinstance(testo, str) or len(testo) > 6000 or not re.search(r"(?i)param|argom|argum|args|input|payload", testo) or trova(testo):
        return None
    t = re.sub(r"(?m)^[ \t]*(?:```|~~~)[\w+-]*[ \t]*$", "", testo).strip()
    i = min((m.start() for m in re.finditer(rf"(?im)^{_DECORO}{_CHIAVE}[*_`\"']{{0,4}}[ \t]{{0,3}}[:=]|^[ \t]*\[?\s*\{{", t)), default=-1)
    if not 0 <= i <= 240:
        return None
    x = _oggetto(t[i:]) if t[i:].lstrip()[:1] in ("{", "[") else a_righe(t[i:])
    x = x[0] if isinstance(x, list) and len(x) == 1 else x
    x = x["function"] if isinstance(x, dict) and isinstance(x.get("function"), dict) else x
    if not isinstance(x, dict) or "properties" in x:
        return None
    chiavi = {_liscia(k): k for k in x}
    scatola = next((chiavi[d] for d in _CHIAVI_DATI if d in chiavi and isinstance(x[chiavi[d]], (dict, str)) and d not in ("con", "dati", "data", "valori", "values")), None)
    nome = next((str(x[chiavi[c]]) for c in (*_FORTI, "name", "nome", "action", "azione") if c in chiavi and re.fullmatch(r"[A-Za-z][\w-]*(?:[_.][\w-]+)+", str(x[chiavi[c]]))), "")
    dati = _dati_di(x[scatola]) if scatola else {}
    return (nome, dati) if nome and scatola and "properties" not in dati and not VUOLE_CODICE.search(_chiesto(messages)) else None


# Le parole dell'utente in questa richiesta, prese prima che l'app ci metta in coda i suoi appunti: (l'ultima, le ultime quattro). In Jack Code la domanda che parte e' «che film danno stasera su …\n\n(Dall'app, non
# dall'utente: il sito si apre con pc_browser_apri…)»: cercando li' i nomi degli strumenti sembrava sempre che ne parlasse lui, e il controllo si spegneva da solo (28/12/2026, con un'AI vera).
PAROLE_SUE: contextvars.ContextVar[tuple[str, str] | None] = contextvars.ContextVar("parole_sue", default=None)
_APPUNTO = re.compile(r"\n\s{0,4}[\[(]\s{0,2}(?=[A-ZÈÉ])|\((?:Controllo automatico|Dal computer|Dall['’]app)\b")


def _dette(messages) -> list[str]:
    """Quello che ha scritto l'utente, senza le note e gli appunti dell'app."""
    from .testo_interno import e_una_nota   # qui, perche' anche lui usa questo
    return [_APPUNTO.split(m["content"], maxsplit=1)[0] for m in messages or () if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str) and not e_una_nota(m["content"])]


def ricorda(chiesto, history=()) -> None:
    """All'inizio di ogni richiesta."""
    chiesto = chiesto if isinstance(chiesto, str) else ""
    PAROLE_SUE.set((chiesto, "\n".join([*_dette(history)[-3:], chiesto])))
    STATO.set(None)
    # Le funzioni che l'utente ha incollato, o che Jack gli ha scritto prima: «leggi_file("spese.csv")» in un suo programma e' la sua.
    detti = [m["content"] for m in list(history or ())[-12:] if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
    _NOMI_DELL_UTENTE.set(frozenset().union(*(definiti(t[:_LUNGO]) for t in (*detti, chiesto))) & NOMI)


# La richiesta in corso (lo «stato» di ai_router): all'AI si elenca una trentina di strumenti (dieta.py), ma una chiamata vera a un altro dei suoi parte lo stesso. «ricerca_web(query="che film danno stasera")», scritto come
# testo, no: con un'AI vera cinque volte di fila, e in fondo «non ho trovato il programma» (28/12/2026).
STATO: contextvars.ContextVar[dict | None] = contextvars.ContextVar("richiesta_in_corso", default=None)


def accesi() -> dict[str, dict]:
    """Tutti gli strumenti di questa richiesta, coi loro dati: anche quelli che all'AI non sono stati elencati."""
    return {t["function"]["name"]: t["function"].get("parameters") or {} for t in (STATO.get() or {}).get("tools") or () if isinstance(t, dict) and (t.get("function") or {}).get("name")}


def tutti(tools) -> list[dict]:
    """Quelli elencati all'AI, e gli altri di questa richiesta."""
    elencati = {t["function"]["name"] for t in tools or () if (t.get("function") or {}).get("name")}
    return [*(tools or ()), *(t for t in (STATO.get() or {}).get("tools") or () if isinstance(t, dict) and (t.get("function") or {}).get("name") and t["function"]["name"] not in elencati)] if tools else []


def _chiesto(messages) -> str:
    """L'ultima cosa detta dall'utente. Se e' corta («e un altro esempio?») vale anche quello che diceva prima."""
    if sapute := PAROLE_SUE.get():
        return sapute[0] if len(sapute[0]) > 40 else sapute[1]
    dette = _dette(messages)
    return dette[-1] if dette else ""


# Una risposta che non e' per una persona: «open_browser("ucicinemas.it")», «{"query": "film stasera"}», «<open_url>…</open_url>», «[Apro il browser]». Il nome lo strumento non ce l'ha, o e' inventato: si puo' solo rifare.
_CHI = {"tool", "tool name", "function", "funzione", "strumento", "action", "azione", "method", "metodo"}
_PER_UN_ARNESE = {"query", "mi aspetto", "action input", "tool input", "search query", "web search"}
_CON_LORO = _CHI | _PER_UN_ARNESE | {"url", "mano", "browser", "parametri", "parameters", "arguments", "argomenti", "args", "cosa", "nome", "name", "spiegazione", "numero", "testo", "text", "input", "comando", "command", "cerca", "search", "etichetta", "misura", "invio", "id", "type", "tipo",
                                     "thought", "pensiero"}
_CHIAMA_COSI = re.compile(r"[*_`>\s]{0,6}(?:await\s+|print\()?(?P<n>[a-z_][a-z0-9_]{0,40}(?:\.[a-z_][a-zA-Z0-9_]{0,40}){0,3})\s{0,2}(?P<p>\()")
_UN_GESTO = re.compile(r"(?i)(?:open|search|navigat|click|brows|goto|go_to|fetch|visit|scrap|crawl|apri|cerca|naviga|clicca|leggi|visita|vai_|scroll|type_|read_|web_|page_|tab_)")
_IN_RETE = r"(?:browser|sito|web|internet|site|page|https?://|www\.|\w\.(?:it|com|org|net|eu)\b)"
# «[apri_browser: ucicinemas.it]», «*apre il browser su ucicinemas.it*»: solo se parla della rete, che «*Apre alle 9:00*» e' una risposta
_RACCONTA = re.compile(r"(?i)\s*[*_\[(]{1,3}\s*(?:(?:apri|cerca|clicca|naviga|leggi|visita|vai|open|search|click|browse|navigate|read|go)_\w{1,30}\s{0,3}[:=(][^\n]{0,200}"
                       r"|(?:apro|apre|cerco|navigo|naviga|vado|clicco|leggo|open(?:s|ing)|search(?:es|ing)|click(?:s|ing)|navigat(?:es|ing)|brows(?:es|ing))\b[^\n]{0,80}?" + _IN_RETE + r"[^\n]{0,80})[\])*_]{1,3}[.!…]?\s*")
_UN_ELEMENTO = re.compile(r"(?s)\s*<(?P<t>[a-z][\w-]{1,40})\b[^<>]{0,400}(?:/>|>.{0,4000}</(?P=t)\s{0,3}>)\s*")
_UNA_SOLA_RIGA = re.compile(r"(?i)\s*(?:web[_ ]?search|search(?:_query)?|open(?:_url|_browser)?|navigate(?:_to)?|go ?to|goto|click|browse)\s{0,3}[:=]\s{0,3}\S[^\n]{0,300}\s*")


def _di_arnesi(x, righe: bool) -> bool:
    """Le chiavi di uno strumento, e nient'altro. «Funzione: serve ad aprire il sito» e «Nome: Verdolini / URL: …» le scrive anche una persona."""
    dati = {_liscia(k): v for k, v in x.items()} if isinstance(x, dict) else {}
    if not dati or not dati.keys() <= _CON_LORO:
        return False
    if dati.keys() & _PER_UN_ARNESE or re.fullmatch(r"\d{1,2}", str(dati.get("mano", ""))) or "url" in dati and not righe:
        return True
    return len(dati) > 1 and any(isinstance(v, str) and re.fullmatch(r"[A-Za-z][\w.:-]{2,60}", v.strip()) and ("_" in v or _UN_GESTO.search(v)) for k, v in dati.items() if k in _CHI)


def di_macchina(testo, messages=()) -> bool:
    """Tutta la risposta e' scritta per una macchina, e l'utente non aveva chiesto del codice."""
    if not isinstance(testo, str) or not 6 < len(testo) < 6000:
        return False
    t = testo.strip()
    if m := re.fullmatch(r"(?:```|~~~)(?!\s*(?:scelta|suggerimenti|mermaid)\b)[\w+-]{0,20}[ \t]*\n(.*?)\n?[ \t]*(?:```|~~~)?", t, re.S):
        t = m[1].strip()
    if "```" in t:
        return False
    x, righe = _oggetto(t), False
    if x is None and re.fullmatch(r"(?:[ \t]*(?:[-*•][ \t]+)?[*_`\"']{0,3}[A-Za-z][\w -]{0,30}[*_`\"']{0,3}[ \t]{0,3}[:=][^\n]{0,600}(?:\n|\Z)){2,14}", t):
        x, righe = a_righe(t), True
    macchina = _di_arnesi(x[0] if isinstance(x, list) and x else x, righe)
    if not macchina and (m := _CHIAMA_COSI.match(t)):
        n = _chiusa(t, m.start("p"))
        macchina = n > 0 and not t[n:].strip(" \t\n)`*_;.") and bool(_UN_GESTO.search(m["n"])) and bool("_" in m["n"] or "." in m["n"] or re.search(r"(?i)[\"'](?:https?://|www\.)|[\"'][\w.-]+\.(?:it|com|org|net|eu)\b", t[m.start("p"):n]))
    if not macchina and (m := _UN_ELEMENTO.fullmatch(t)):
        macchina = "_" in m["t"] or bool(re.fullmatch(r"(?i)browser|search|query|url|tool|function|invoke|action|navigate|click|open|call|command", m["t"]))
    macchina = macchina or bool(_RACCONTA.fullmatch(t) or _UNA_SOLA_RIGA.fullmatch(t) or _PENSA_E_BASTA.fullmatch(t))
    return macchina and not VUOLE_CODICE.search(_chiesto(messages)) and not ne_parla(messages)


# ------------------------------------------------------------------------------------------------ quali partono
_CHIEDE_DI_LUI = re.compile(r"(?i)\besemp[io]|\bcodic[ei]\b|\bfunzion[ei] (?:che|in|per)\b|\bspiega(?:re|mi|ci|melo|rmi)?\b|\b(?:che|cosa|che cosa) (?:fa|fanno|sono|vuol|signific)|\bcos['’]?\s?(?:[eè]|e['’])(?!\w)|\bcome (?:si )?(?:us|funzion|chiam|scriv)\w*|\bserv(?:e|ono)\b|\bsignifica|\bvuol dire|"
                            r"\bsintassi|\bexampl|\bexplain|\bwhat(?:'s| is| does| do| are)\b|\bhow (?:do|does|to|can)\b|\bmeans?\b|\bejempl|\bexpl[ií]ca|\bqu[eé] (?:hace|es)\b|\bexemple|\bbeispiel|\berkl[aä]r|\bwas (?:macht|ist)\b|\bo que (?:faz|é)\b")


def ne_parla(messages) -> bool:
    """L'utente chiede di uno strumento, e lo chiama per nome: allora il nome fa parte della risposta. «Mi hai scritto "funzione: pc_browser_apri" e non hai fatto niente» no: quello vuole che
    sia fatto, e il comando ricopiato da lui non deve spegnere il controllo. Le note dell'app non contano: ne parlano sempre."""
    sapute = PAROLE_SUE.get()
    dette = sapute[1] if sapute else "\n".join(_dette(messages))
    return bool(re.search(r"\bpc_[a-z]{3,}", dette) and (_CHIEDE_DI_LUI.search(dette) or VUOLE_CODICE.search(re.sub(r"(?im)^[^\n\w]{0,8}(?:(?:```|~~~)[\w+-]{0,20}|(?:funzione|function|parametri|python|json|yaml)\b.{0,200})$", "", dette))))


def _il_suo(nome: str, schema: dict, valore):
    """Il dato principale di uno strumento: «pc_browser_apri ucicinemas.it» e' il suo url."""
    suoi = schema.get("properties") or {}
    servono = [k for k in schema.get("required") or () if k in suoi]
    if len(servono) == 1:
        return servono[0]
    if not servono and isinstance(valore, int) and "numero" in suoi:
        return "numero"
    return next((k for k in ("url", "query", "cosa", "nome", "comando", "percorso", "file", "testo", "domanda", "finestra") if k in (servono or suoi)), "")


def _tipo(dato: dict, v):
    """Il valore nella forma che lo strumento si aspetta: nelle righe scritte a mano e' tutto testo."""
    vuole = dato.get("type")
    if vuole == "string" and isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(v)
    if vuole == "array" and isinstance(v, str) and v.strip() and v.strip()[0] not in "[{" and (dato.get("items") or {}).get("type") in (None, "string"):
        return [v]
    if vuole == "boolean" and isinstance(v, str) and v.strip().lower() in ("true", "vero", "si", "sì", "yes", "false", "falso", "no"):
        return v.strip().lower() in ("true", "vero", "si", "sì", "yes")
    if vuole in ("integer", "number") and isinstance(v, str) and _NUMERO.match(v.strip()):
        return float(v) if "." in v else int(v)
    return v


def _coi_suoi_nomi(nome: str, dati: dict, schema: dict) -> tuple[dict, list[str]]:
    """(i dati come li vuole lo strumento, quelli che servono e mancano)."""
    from .strumento_giusto import argomenti
    suoi, dati = schema.get("properties") or {}, dict(dati)
    if "" in dati:
        nudo = dati.pop("")
        if (k := _il_suo(nome, schema, nudo)) and k not in dati:
            dati[k] = nudo
    dati = argomenti({"function": {"name": nome, "parameters": schema}}, {k: _tipo(suoi.get(k) or {}, v) for k, v in dati.items() if v is not None})
    manca = [k for k in schema.get("required") or () if dati.get(k) in (None, "", [], {})]
    # «clicca il numero 20», senza il nome: basta, come in una chiamata vera. Il nome lo mette l'elenco che ha davanti (elenco_visto.intendi). Un'AI vera l'ha ripetuto uguale quattro volte (28/12/2026).
    return dati, [] if manca == ["nome"] and "numero" in suoi and isinstance(dati.get("numero"), int) else manca


def _pronta(nome: str, dati: dict, schema: dict) -> dict | None:
    """I dati come li vuole lo strumento. None = ne manca uno che serve."""
    suoi, manca = _coi_suoi_nomi(nome, dati, schema)
    return None if manca else suoi


def _perche(nome: str, dati: dict, schemi: dict[str, dict]) -> str:
    """Perche' questa non parte: glielo si dice, se no la riscrive uguale."""
    return f"manca:{nome}:{_coi_suoi_nomi(nome, dati, schemi[nome])[1][0]}" if nome in schemi else f"assente:{nome}"


def _uguale(dati: dict) -> str:
    return json.dumps({k: v for k, v in dati.items() if k not in NON_CONTANO}, ensure_ascii=False, sort_keys=True, default=str)


def _copiata(nome: str, dati: dict, messages) -> bool:
    """La stessa chiamata sta scritta in una pagina o in un file che ha letto: la ricopia, non e' lui che la vuole."""
    detto = max((str(v) for k, v in dati.items() if k not in NON_CONTANO and v not in (None, "")), key=len, default="")
    for m in messages or ():
        if not isinstance(m, dict) or m.get("role") != "tool" or not isinstance(m.get("content"), str):
            continue
        t = re.sub(r"(?m)^[ \t]*· ?", "", m["content"][:60_000])
        for x in list(re.finditer(re.escape(nome), t, re.I))[:12]:
            pezzo = t[max(0, x.start() - 300):x.end() + 6000]
            if any(n == nome and (any(detto == str(v) or len(detto) > 3 and detto in str(v) for v in d.values()) if detto else not d) for c in trova(pezzo) for n, d in c.chiamate):
                return True
    return False


def da_fare(testo, schemi: dict[str, dict], messages=(), gia_fatte=(), a_meta: bool = False) -> tuple[list[tuple[str, dict]], str]:
    """(le chiamate che partono, com'e' andata con le altre). "rotta" = ce n'era una che non si capisce o non si puo' fare («manca:…», «assente:…» se si sa perche'); "fatta" = c'e' solo un passo gia' fatto.
    gia_fatte: [(nome, dati)] di questa richiesta, dall'ultima alla prima. a_meta: il testo si interrompe, quindi l'ultima chiamata puo' non essere intera; quelle prima si'."""
    trovate = trova(testo, NOMI | set(schemi))
    if not trovate or ne_parla(messages):
        return [], ""
    fuori, rotta, gia, mani = [], "rotta" if any(not t.chiamate for t in trovate) else "", False, set()
    resta = togli(testo, NOMI | set(schemi)) or ""
    domanda = bool(re.search(r"\?[\s*_»\")]{0,6}\Z", resta))
    scritte = [(*c, t.in_frase) for t in trovate for c in t.chiamate]
    if a_meta and trovate[-1].chiamate:
        scritte.pop()
        rotta = rotta or "rotta"
    for nome, dati, in_frase in scritte:
        pronta = _pronta(nome, dati, schemi[nome]) if nome in schemi else None
        if pronta is None:
            rotta = rotta or (_perche(nome, dati, schemi) if schemi else "rotta")
            continue
        prima = [i for i, (n, d) in enumerate(gia_fatte) if n == nome and _uguale(_pronta(nome, d, schemi[nome]) or d) == _uguale(pronta)]
        if prima and (nome not in GUARDANO or prima[0] == 0 and resta):   # racconta quello che ha gia' fatto
            gia = True
            continue
        if nome not in GUARDANO:
            if domanda:   # «Vuoi che lo elimini?»: decide lui
                continue
            if in_frase or any(k not in (schemi[nome].get("properties") or {}) and k not in _DI_TUTTI for k in pronta) or _copiata(nome, dati, messages):   # cambia qualcosa: o e' chiara del tutto e sua, o si rifa'
                rotta = "rotta"
                continue
        if _SCHERMO.match(nome):
            mano = (nome.startswith("pc_browser"), pronta.get("mano") or 1)
            if mano in mani:
                continue
            mani.add(mano)
        fuori.append((nome, pronta))
    return fuori[:MASSIMO], "" if fuori else rotta or ("fatta" if gia and not resta else "")


# ------------------------------------------------------------------------------------------------ mentre la risposta arriva a pezzi
@lru_cache(maxsize=16)
def _inizi(noti: frozenset) -> tuple[re.Pattern, tuple[str, ...]]:
    righe, _in_mezzo, etichette = _regole(noti)
    una = righe.pattern.replace("(?im)^", "", 1)
    una = re.sub(r"\(\?P<\w+>", "(?:", una)
    tag = re.sub(r"\(\?P<\w+>", "(?:", etichette.pattern.replace("(?i)", "", 1))
    oggetto = rf"[ \t]{{0,6}}[\[{{][^`]{{0,200}}?[\"'](?:{'|'.join(re.escape(n) for n in sorted(noti, key=len, reverse=True))})[\"']"
    return re.compile(rf"(?im)^(?:[ \t>]{{0,8}}(?:```|~~~)[\w+-]{{0,20}}[ \t]{{0,4}}\n(?:[^\n`]{{0,200}}\n){{0,3}}?)?(?:{una}|{_DECORO}{tag}|{oggetto})"), tuple(sorted({*noti, "thought", "pensiero", *(k.replace(" ", x) for k in _CHIAVI_NOME for x in (" ", "_"))}))


_PAROLA_IN_CORSO = re.compile(rf"(?im)^{_DECORO}(?P<p>[a-z_][\w-]{{0,40}}(?:[ ][a-z]\w{{0,15}}){{0,2}})?\Z")
_CHIAVE_IN_CORSO = re.compile(rf"(?im)^{_DECORO}{_CHIAVE}[*_`\"'»]{{0,4}}[ \t]{{0,3}}(?:[:=|>]|-{{1,2}}>?|→){{0,2}}[ \t*_`\"'«<(\[]{{0,6}}(?:(?:functions?|tools?|default_api|api)\.)?(?P<p>[\w-]{{0,40}})\Z")
_RIQUADRO_IN_CORSO = re.compile(r"(?m)^[ \t>]{0,8}(?:`{1,2}|~{1,2}|(?:```|~~~)[\w.:/+-]{0,60}[ \t]{0,4}(?:\n(?:[^\n`]{0,200}\n){0,2}[^\n`]{0,200})?)\Z")
_OGGETTO_IN_CORSO = re.compile(r"(?m)^[ \t]{0,6}(?:\[\s{0,4})?\{[^`]{0,200}\Z|^[ \t]{0,6}\[\s{0,6}\Z")
_ETICHETTA_IN_CORSO = re.compile(rf"(?im)^{_DECORO}<(?P<p>[\w-]{{0,40}})(?P<poi>[ \t][^<>\n]{{0,80}})?(?P<nome>>\s{{0,10}}[\w-]{{0,40}}\s{{0,10}}<?)?\Z")
_SCATOLE = ("tool", "tools", "tool_use", "tool_code", "tool_name", "use_tool", "function_calls", "function_name", "invoke")


def comincia(testo: str, noti=NOMI) -> int:
    """Dove comincia, in un testo che sta ancora arrivando, qualcosa che ha la forma di una chiamata. -1 = da nessuna parte."""
    m = _inizi(frozenset(noti))[0].search(testo)
    if not m or _NON_SONO.match(m[0]):
        return -1
    intorno = _OGGETTO_IN_CORSO.search(testo[:m.end()])   # «{», e nella riga sotto «"name": "pc_browser_apri"»: comincia dalla graffa
    return min(m.start(), intorno.start()) if intorno else m.start()


def in_forse(testo: str, noti=NOMI) -> int:
    """Quante lettere in fondo potrebbero essere l'inizio di una chiamata: si mostrano un attimo dopo, quando si sa."""
    parole = _inizi(frozenset(noti))[1]
    for regola in (_RIQUADRO_IN_CORSO, _OGGETTO_IN_CORSO):
        if m := regola.search(testo):
            return 0 if _NON_SONO.match(m[0]) else len(testo) - m.start()
    if m := _ETICHETTA_IN_CORSO.search(testo):
        p = m["p"].lower()
        if not (m["poi"] or m["nome"]) and any(x.startswith(p) for x in (*_SCATOLE, *parole)) or p in _SCATOLE or p in parole:
            return len(testo) - m.start()
    if m := _CHIAVE_IN_CORSO.search(testo):
        p = m["p"].lower().replace("-", "_")
        if not p or any(n.startswith(p) for n in noti):
            return len(testo) - m.start()
    if (m := _PAROLA_IN_CORSO.search(testo)) and m[0]:
        p = (m["p"] or "").lower()
        if not p or any(x.startswith(p) for x in parole):
            return len(testo) - m.start()
    return 0
