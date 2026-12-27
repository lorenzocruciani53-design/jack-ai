"""«echo Vento > "Vento.txt"»: un comando che scrive soltanto delle parole in un file diventa la scrittura normale di quel file (26/12/2026).

Provando Jack con un'AI vera: fermata su pc_file_cambia, ha scritto i cartellini di una mostra dal prompt dei comandi, `cd "…\\Cartellini" && type nul > "Il cortile.txt" && echo Il cortile > "Il cortile.txt" &&
echo Aldo Renzi >> "Il cortile.txt"`. Cosi' passava davanti a tutto: i file dell'utente da lasciare come sono, i dati di un'altra riga, la cartella sbagliata; e «annulla» non sapeva tornare indietro.
- file_da_scrivere(): la stessa cosa detta a pc_file_cambia, o None.
Solo i casi semplici, dove si sa esattamente che cosa ne esce: un file solo, .txt o .md, in una cartella dell'utente scritta per intero (davanti al nome, o nel «cd» che c'e' prima), con dentro parole fisse. Con una
variabile, un filtro, due file o un programma in mezzo resta un comando, e lo guardano le guardie dei comandi. I file di un progetto non si toccano. Sta sul server: vale anche per i PC non ancora aggiornati."""
from __future__ import annotations

import re

from . import strumento_giusto

_I = re.IGNORECASE
MASSIMO = 8000
_DELL_UTENTE = strumento_giusto._POSTO_DEL_PC   # Desktop, Documenti, Download…: non AppData, non Windows
_FILE = r"(?:\"(?P<f>[^\"\n|<>*?]{1,300})\"|(?P<fn>[^\s\"'&|<>^*?()]{1,300}))"
_CD = re.compile(r"(?:cd|chdir|pushd)\s{1,3}(?:/d\s{1,3})?(?:\"(?P<a>[^\"\n]{1,300})\"|'(?P<b>[^'\n]{1,300})'|(?P<c>[^\s\"'&|<>^]{1,300}(?:\s[^\s\"'&|<>^]{1,100}){0,6}))", _I)
_NIENTE = re.compile(r"(?:@?chcp\s{1,3}\d{3,5}(?:\s{0,3}>\s{0,3}nul)?|@?echo\s{1,3}off)", _I)
_VUOTO = re.compile(r"(?:(?:type|copy(?:\s{1,3}/y)?)\s{1,3}nul|break|:)\s{0,3}>\s{0,3}" + _FILE, _I)
_ECHO = r"@?echo(?:\.|\s{1,3}(?P<t>[^\n]*?))?"
_SCRIVE = re.compile(_ECHO + r"\s{0,3}(?P<come>(?<![\d>])>{1,2})\s{0,3}" + _FILE + r"\s{0,3}", _I)
_AL_CONTRARIO = re.compile(r"(?P<come>>{1,2})\s{0,3}" + _FILE + r"\s{0,3}" + _ECHO, _I)
_INSIEME = re.compile(r"\((?P<dentro>[^()\n]{1,6000})\)\s{0,3}(?P<come>>{1,2})\s{0,3}" + _FILE, _I)
_RIGA = re.compile(_ECHO, _I)
_NON_FISSO = re.compile(r"[%$|<>^`]")   # una variabile, un filtro, un'altra uscita: che cosa ne esce qui non si sa
_POWERSHELL = re.compile(r"(?:powershell|pwsh)(?:\.exe)?\s{1,3}(?:-(?:NoProfile|NoLogo|NonInteractive|ExecutionPolicy\s{1,3}\w{1,20})\s{1,3}){0,3}(?:-(?:Command|c)\s{1,3})?(?P<v>\"?)(?P<dentro>[^\"\n]{1,7000})(?P=v)", _I)
_SET = re.compile(r"(?P<che>Set|Add)-Content\s{1,3}(?:-(?:Literal)?Path\s{1,3})?'(?P<f>[^'\n*?]{1,300})'\s{1,3}(?:-Value\s{1,3})?'(?P<t>(?:[^'\n]|''){1,6000})'(?:\s{1,3}-Encoding\s{1,3}\w{1,12}|\s{1,3}-Force){0,2}\s{0,3};?", _I)
_OUT = re.compile(r"'(?P<t>(?:[^'\n]|''){1,6000})'\s{0,3}\|\s{0,3}Out-File\s{1,3}(?:-(?:Literal)?(?:File)?Path\s{1,3})?'(?P<f>[^'\n*?]{1,300})'(?P<poi>(?:\s{1,3}-Encoding\s{1,3}\w{1,12}|\s{1,3}-Append|\s{1,3}-Force){0,3})\s{0,3};?", _I)
_DI_UN_PROGETTO = re.compile(r"(?:requirements[\w.-]*|constraints|robots|humans|cmakelists|runtime|readme[\w.-]*|changelog|contributing|licen[sc]e|claude|agents)\.(?:txt|md)", _I)


def _pezzi(comando: str) -> list[str] | None:
    """Diviso dove c'e' «&&» o «&», fuori dalle virgolette e dalle parentesi. None = virgolette o parentesi aperte e mai chiuse."""
    fuori, da, dentro, tonde = [], 0, False, 0
    for i, c in enumerate(comando):
        if c == '"':
            dentro = not dentro
        elif not dentro and c in "()":
            tonde += 1 if c == "(" else -1
        elif not dentro and not tonde and c == "&":
            if comando[da:i].strip():
                fuori.append(comando[da:i].strip())
            da = i + 1
    return None if dentro or tonde else [*fuori, *([comando[da:].strip()] if comando[da:].strip() else [])]


def _parole(t, windows: bool) -> str | None:
    """Che cosa scrive «echo …»: None = non sono parole fisse. Le virgolette intorno a tutto non le vuole nessuno dentro al file, anche se il prompt di Windows ce le mette."""
    t = str(t or "").strip()
    if _NON_FISSO.search(t) or not windows and re.search(r"[\\!*?~]", t):
        return None
    if m := re.fullmatch(r"\"([^\"]*)\"" if windows else r"\"([^\"]*)\"|'([^']*)'", t):
        return next((x for x in m.groups() if x is not None), "").strip()
    return t if windows or not re.search(r"[\"'();&#]", t) else None


def _nome(m) -> str:
    return (m["f"] or m["fn"] or "").strip()


def file_da_scrivere(comando, progetto="", windows: bool = True) -> dict | None:
    """{"azione": "scrivi", "file", "testo"} per pc_file_cambia, con «in_fondo» se aggiunge soltanto. progetto: la cartella aperta in Jack Code, dove i file sono del programma."""
    if not isinstance(comando, str) or not 8 <= len(comando) <= MASSIMO or "\n" in comando.strip():
        return None
    c = comando.strip()
    if m := _POWERSHELL.fullmatch(c):
        c = m["dentro"].strip()
    if m := _SET.fullmatch(c) or _OUT.fullmatch(c):
        gruppi = m.groupdict()
        return None if "`" in m["t"] else _chiamata("", m["f"], [m["t"].replace("''", "'")], bool(re.search(r"(?i)-append", gruppi.get("poi") or "")) or (gruppi.get("che") or "").lower() == "add", progetto)
    if not re.search(r"(?i)\becho\b", c) or ">" not in c or not (pezzi := _pezzi(c)):
        return None
    base, file, righe, in_fondo = "", "", [], None
    for p in pezzi:
        if _NIENTE.fullmatch(p):
            continue
        if (m := _CD.fullmatch(p)) and not file:
            nuova = next(x for x in (m["a"], m["b"], m["c"]) if x).strip()
            base = nuova if _INTERO.match(nuova) or not base else f"{base}/{nuova}"
            continue
        if m := _VUOTO.fullmatch(p):
            nuove, come = [], ">"
        elif m := _INSIEME.fullmatch(p):
            dentro, come = [_RIGA.fullmatch(x.strip()) for x in m["dentro"].split("&") if x.strip()], m["come"]
            nuove = [_parole(x["t"], windows) for x in dentro] if all(dentro) else [None]
        elif m := _SCRIVE.fullmatch(p) or _AL_CONTRARIO.fullmatch(p):
            nuove, come = [_parole(m["t"], windows)], m["come"]
        else:
            return None   # c'e' dell'altro: resta un comando
        if None in nuove or file and _nome(m) != file:
            return None
        file, in_fondo = _nome(m), come == ">>" if in_fondo is None or come == ">" else in_fondo
        righe = nuove if come == ">" else [*righe, *nuove]
    return _chiamata(base, file, righe, bool(in_fondo), progetto) if file and any(righe) else None


_INTERO = re.compile(r"[A-Za-z]:[\\/]|/|~[\\/]|%USERPROFILE%[\\/]", _I)


def _chiamata(base: str, file: str, righe: list[str], in_fondo: bool, progetto) -> dict | None:
    intero = (file if _INTERO.match(file) else f"{base}/{file}" if _INTERO.match(base) else "").replace("\\", "/")
    casa = re.sub(r"(?i)\A%USERPROFILE%(?=/)", "~", intero)
    if not _DELL_UTENTE.match(casa) or not re.search(r"(?i)\.(?:txt|md)\Z", casa) or ".." in casa.split("/") or _DI_UN_PROGETTO.fullmatch(casa.rpartition("/")[2]) or re.search(r"(?i)/jack code/", casa):
        return None
    suo = str(progetto or "").replace("\\", "/").rstrip("/").lower()
    if suo and casa.lower().startswith(suo + "/"):
        return None
    return {"azione": "scrivi", "file": [casa], "testo": "\n".join(righe), **({"in_fondo": True} if in_fondo else {})}
