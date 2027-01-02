"""«Ho corretto l'Excel: ora Bea e' in lista», e l'Excel era quello di prima (2/1/2027).

Provando Jack con un'AI vera, in due lavori su due: aveva fatto il file, un controllo gli ha detto che un dato era sbagliato, e ha risposto «l'ho corretto nell'Excel» senza toccarlo. L'utente apre il file e ci trova l'errore.
- manca():  prima di rispondere, se racconta una correzione nuova a un file e dopo l'ultima volta che l'ha scritto non ha scritto piu' niente. Due volte al massimo.
Solo regole. Nel dubbio sta zitto: «Ho aggiunto Bea al foglio», detto anche prima del controllo, parla di quello che ha fatto davvero. Sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_SCRIVE = re.compile(r"^(?:crea_|modifica_|scrivi_|pc_file_cambia|pc_foglio|pc_scrivi|pc_passi|pc_ognuno|pc_comando|pc_codice|esegui_|pc_browser_scrivi|pc_clicca|pc_browser_clicca|pc_premi|pc_trascina|abilita_|pc_annulla)")
_GUARDA = re.compile(r"^(?:leggi|cerca|elenca|guarda|conta|controlla|mostra|trova|anteprima)")
_UN_FILE = r"(?:excel|foglio|fogli|file|documento|documenti|word|pdf|elenco|tabella|lista|presentazione|calendario|volantino|riepilogo|[\w-]{1,40}\.(?:xlsx|docx|pdf|pptx|csv|txt|ics))"
_CAMBIATO = (r"(?:corrett[oaie]|aggiornat[oaie]|sistemat[oaie]|rifatt[oaie]|rimess[oaie]|tolt[oaie]|aggiunt[oaie]|spostat[oaie]|cambiat[oaie]|modificat[oaie]|rimoss[oaie]|eliminat[oaie]|inserit[oaie]|riscritt[oaie]|risalvat[oaie]|ricreat[oaie]|rigenerat[oaie]|"
             r"(?:salvat|creat|mess)[oaie] (?:di nuovo|nuovamente|da capo))")
_HO = re.compile(rf"\b(?P<non>non )?(?:l['’ ]|li |le )?(?:ho|abbiamo)\b(?: \w{{1,12}}){{0,2}}? (?P<cosa>{_CAMBIATO})\b")
_E_STATO = re.compile(rf"\b(?P<non>non )?(?:e|e['’]|sono) stat[oaie] (?P<cosa>{_CAMBIATO})\b")
_FILE = re.compile(rf"\b{_UN_FILE}\b")
# «Ho corretto la risposta», «ho tolto il dubbio»: non e' il file
_ALTRO = re.compile(r"\b(?:risposta|messaggio qui|conto qui|riassunto qui|qui sopra|qui sotto)\b")


_RIFATTO = re.compile(r"corrett|rifatt|sistema|rimess|riscrit|risalva|ricreat|rigener|(?:salvat|creat|mess)[oaie]\b")


_TOGLIE = re.compile(r"tolt|rimoss|elimina")
_UN_NOME = re.compile(r"(?<![\w'’])[A-ZÀ-Ý][a-zà-ÿ]{2,}\s[A-ZÀ-Ý][a-zà-ÿ]{2,}|(?<![.!?:\n]\s)(?<!\A)(?<![\w'’])[A-ZÀ-Ý][a-zà-ÿ]{2,}|[«\"“][^«»\"“”\n]{2,60}[»\"”]")
_UN_NUMERO = re.compile(r"(?<![\d.,])\d+(?:\.\d{3})*(?:,\d+)?(?![\d.,]*\d)")
_NON_E_UN_NOME = re.compile(r"\b(?:excel|word|pdf|foglio|documenti|desktop|download|file|scrivania|jack)\b|\.\w{2,4}\W*\Z|\A\W*(?:il|la|lo|i|gli|le|ora|adesso|ho|mancava|una?)\W*\Z", re.IGNORECASE)


def _gia_fatto(frasi: list[tuple[str, str]], scritto: str, crea: bool) -> list[str]:
    """Le correzioni raccontate che nel file non ci sono. Un nome o una cifra che stanno gia' in quello che ha scritto dicono il vero: «era 20, adesso e' 30», e il 30 l'ha scritto lui (2/1/2027). Senza niente da confrontare crede a chi dice «corretto», e solo per un file creato da Jack."""
    dentro, restano = liscio(scritto), []
    file = " ".join(liscio(x) for x in re.findall(r'"(?:titolo|file|nome|nome_file|cartella|documento)": ?\[?"([^"]{1,200})"', scritto))   # il nome del file non dice niente di quello che c'e' dentro
    numeri = {x.replace(".", "").removesuffix(",00").removesuffix(",0") for x in _UN_NUMERO.findall(scritto)} | {x.replace(".", ",").removesuffix(",0").removesuffix(",00") for x in re.findall(r"\d+\.\d{1,2}\b", scritto)}
    for verbo, frase in frasi:
        nomi = [liscio(n.strip("«»\"“” ")) for n in _UN_NOME.findall(re.sub(r"[*_`]", "", frase)) if not _NON_E_UN_NOME.search(n) and liscio(n.strip("«»\"“” ")) not in file]
        cifre = [n.replace(".", "").removesuffix(",00") for n in _UN_NUMERO.findall(frase)]
        corregge = bool(_RIFATTO.match(verbo))
        if _TOGLIE.match(verbo):
            if crea and nomi and all(n in dentro for n in nomi):   # dice di averla tolta, e c'e' ancora
                restano.append(frase)
        elif nomi or cifre and corregge:
            if not any(n in dentro for n in nomi) and not (corregge and any(x in numeri for x in cifre)):
                restano.append(frase)
        elif crea and corregge:
            restano.append(frase)
    return restano


def _scritto(mm: list) -> str:
    """Tutto quello che ha messo nei file in questa richiesta."""
    return "\n".join(str(((c or {}).get("function") or {}).get("arguments") or "") for m in mm if isinstance(m, dict) for c in m.get("tool_calls") or [] if _SCRIVE.match(str(((c or {}).get("function") or {}).get("name") or "")))[:200_000]


def _scritture(mm: list) -> tuple[int, str]:
    """(dove sta l'ultima scrittura riuscita, con che strumento)"""
    from .ragionamento import fallito
    chi = {}
    for m in mm:
        for c in (m.get("tool_calls") or []) if isinstance(m, dict) else []:
            f = (c or {}).get("function") or {}
            chi[c.get("id")] = (str(f.get("name") or ""), str(f.get("arguments") or ""))
    for i in range(len(mm) - 1, -1, -1):
        m = mm[i]
        if not isinstance(m, dict) or m.get("role") != "tool":
            continue
        nome, a = chi.get(m.get("tool_call_id"), ("", ""))
        esito = str(m.get("content") or "")
        if not _SCRIVE.match(nome) or fallito(nome, esito) or esito.startswith(("NON ", "Errore", "FERMATO")):
            continue
        try:
            a = json.loads(a or "{}", strict=False)
        except ValueError:
            a = {}
        if isinstance(a, dict) and nome in ("pc_foglio", "pc_file_cambia") and _GUARDA.match(str(a.get("che") or a.get("azione") or "")):
            continue
        return i, nome
    return -1, ""


def dette(testo) -> list[tuple[str, str]]:
    """[(il verbo, la frase)]: le correzioni a un file che racconta."""
    fuori, righe = [], re.split(r"\n+|(?<=[.!?;])\s+", str(testo or "")[:12_000])
    for k, riga in enumerate(righe):
        r = re.sub(r"[*_`«»\"]", "", liscio(riga))[:900]
        for m in [*_HO.finditer(r), *_E_STATO.finditer(r)]:
            vicino = r + " " + re.sub(r"[*_`«»\"]", "", liscio(righe[k + 1]))[:200] if k + 1 < len(righe) else r
            if not m["non"] and _FILE.search(vicino) and not _ALTRO.search(r[m.end():m.end() + 40]):
                fuori.append((m["cosa"][:7], riga.strip()[:160]))
    return fuori


def manca(stato: dict, risposta) -> str:
    mm = stato.get("messages") or []
    if not isinstance(risposta, str) or stato.get("corretto_davvero", 0) >= 2 or not (racconta := dette(risposta)):
        return ""
    dove, nome = _scritture(mm)
    if dove < 0:
        return ""
    dopo = [m for m in mm[dove + 1:] if isinstance(m, dict)]
    bozze = [str(m.get("content") or "") for m in dopo if m.get("role") == "assistant" and str(m.get("content") or "").strip()]
    if bozze and bozze[-1].strip() == risposta.strip():
        bozze.pop()
    if not bozze or not any(m.get("role") == "user" and str(m.get("content") or "").startswith("(") for m in dopo):   # nessuno gli ha detto che c'era un errore
        return ""
    if not nome.startswith("crea_"):   # «ho aggiunto il latte» racconta il pc_foglio di prima: non dice di averlo rifatto (2/1/2027: il latte finiva due volte nel foglio)
        racconta = [(v, f) for v, f in racconta if _RIFATTO.match(v)]
    gia = {v for b in bozze[:1] for v, _f in dette(b)}   # quello che diceva gia' subito dopo averlo scritto e' vero
    nuove = _gia_fatto([(v, f) for v, f in racconta if v not in gia], _scritto(mm), nome.startswith("crea_"))
    if not nuove:
        return ""
    stato["corretto_davvero"] = stato.get("corretto_davvero", 0) + 1
    come = ("rifallo adesso con lo stesso strumento e lo stesso titolo, tutto intero e con le cose giuste: prende il posto di quello sbagliato" if nome.startswith("crea_") else "correggilo adesso, con una chiamata vera")
    return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto «{nuove[0]}», ma il file non l'hai piu' toccato dopo averlo fatto: dentro c'e' ancora quello di prima, con l'errore. Se va corretto, {come}; poi rispondi. "
            "Se invece era gia' giusto, non dire di averlo corretto. All'utente non parlare di correzioni: la versione sbagliata non l'ha vista. L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.")
