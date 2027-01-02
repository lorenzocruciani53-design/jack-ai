"""«Tolta la voce baby sitter dal curriculum», e nel curriculum c'era ancora (2/1/2027, con un'AI vera).

L'utente aveva chiesto cinque cose in una frase: quattro fatte, questa solo raccontata. Chi legge «✓ tolta» non ricontrolla, e manda il curriculum cosi'.
- da_togliere(): che cosa ha chiesto di togliere da un documento: «la baby sitter toglila», «togli il prezzo del vino»;
- rimasto():     di quelle, quella che la risposta da' per tolta, che nessuno strumento ha toccato, e che nel documento letto c'e' ancora, con le righe dove sta;
- manca():       prima di rispondere: rimandata a farlo, due volte al massimo;
- verita():      se resta li', lo dice.
Nel dubbio sta zitto: se uno strumento ha scritto qualcosa con quelle parole, o ha tolto, rifatto o scritto un file intero, vale. Solo regole, in italiano. Sta sul server."""
from __future__ import annotations

import json
import re

from . import controllo_finale, estranei
from .quale_riga import liscio

_VERBO = r"(?:togli|leva|cancella|elimina|rimuovi|tira via|butta via)"
_COL_PRONOME = r"(?:(?:me |ce )?(?:togli|leva|cancella|elimina|rimuovi)(?:me|ce)?l[aoei]\b|(?:la|lo|li|le|l') ?(?:togli|levi|cancelli|elimini|rimuovi|puoi togliere|devi togliere)\b|(?:va|vanno) (?:tolt|levat|cancellat|eliminat)[aoei]\b|(?:e' )?da togliere\b)"
_ART = r"(?:il|lo|la|i|gli|le|un|una|uno|quell[aoei]|quel|quei|l'|quell'|dell[aoe]|del|dei|dell')"
_DOPO = re.compile(rf"\b{_VERBO}(?:mi|ci)? (?:via |pure |anche |proprio )?(?:{_ART} ?)?(?P<che>[a-z0-9' ]{{3,70}})")
_PRIMA = re.compile(rf"(?:^|[,.;:!?]|\be|\bpoi|\bmentre|\binvece) ?{_ART} ?(?P<che>[a-z0-9' ]{{3,60}}?),? {_COL_PRONOME}")
_FINISCE = re.compile(r"[,.;:!?]| (?:e|ma|poi|che|perche'?|visto|tanto|dato|siccome|cosi'?|se|quando|dal|dalla|dallo|dall'|dai|dagli|dalle|nel|nella|nell'|in fondo|in cima|e poi|ormai|per favore|grazie)\b")
_VUOTE = set("voce voci riga righe parte parti frase frasi paragrafo punto punti parola parole colonna colonne capitolo sezione pezzo pezzi testo foglio pagina pagine lavoro lavori esperienza esperienze tutto tutta tutti tutte anche dalla dallo dalle dagli della dello delle degli "
             "nella nello nelle negli quella quello quelle quelli questo questa vecchio vecchia vecchi vecchie prima primo ultimo ultima sopra sotto altro altra altri altre sono stata stato come dove nome nomi file documento".split())
_TOLTO = re.compile(r"\b(?P<non>non (?:l'ho |ho |e' stat[aoie] |sono stat[aoie] )?|da )?(?:tolt|levat|eliminat|cancellat|rimoss)[aoie]\b")
_TOCCA = re.compile(r"^(?:crea_|modifica_|scrivi_|pc_)")
_NON_TOGLIE = {"pc_file_cambia": ("cambia_testo",), "pc_foglio": ("scrivi", "compila", "aggiungi", "colonna", "ordina", "grafico", "scritta", "colora", "foglio", "guarda")}
_GUARDANO = re.compile(r"^pc_(?:file_leggi|finestre|elementi|schermo|guarda\w*|apri|stato|browser_(?:apri|leggi|guarda|scorri|cerca)\w*|info\w*|aspetta)$")


def _piano(t) -> str:
    return " ".join(liscio(str(t or "")).replace("’", "'").split())


def _parole(che: str) -> list[str]:
    return [p for p in re.findall(r"[a-z0-9]{3,}", che) if p not in _VUOTE and (len(p) > 3 or p.isdigit())]


def da_togliere(chiesto) -> list[list[str]]:
    """Le parole di ogni cosa da togliere: [["baby", "sitter"]]."""
    c, fuori = _piano(str(chiesto or "")[:4000]), []
    for come in (_DOPO, _PRIMA):
        for m in come.finditer(c):
            if re.search(r"\b(?:non|senza|mai|chi|cosa|come) $", c[max(0, m.start() - 8):m.start()]):
                continue
            che = _FINISCE.split(m["che"])[0] if come is _DOPO else re.split(rf"[,.;:!?]| (?:e|ma|poi|mentre|invece) (?={_ART}\b)", m["che"])[-1]   # «il telefono e' 333, e la baby sitter toglila»: l'ultima
            if 0 < len(pp := _parole(che)) <= 6 and pp not in fuori:
                fuori.append(pp)
    return fuori


def _passi(stato: dict) -> list[tuple[str, str, str]]:
    """(strumento, argomenti, esito) di tutta la richiesta, anche delle tappe di prima."""
    chi, fuori = {}, [(str(n), str(a), str(e)) for n, a, e in stato.get("fatti_prima") or []]
    for m in stato.get("messages") or ():
        if not isinstance(m, dict):
            continue
        for k in m.get("tool_calls") or ():
            f = (k or {}).get("function") or {}
            chi[(k or {}).get("id")] = str(f.get("name") or ""), str(f.get("arguments") or "")
        if m.get("role") == "tool" and m.get("tool_call_id") in chi:
            fuori.append((*chi[m["tool_call_id"]], str(m.get("content") or "")))
    return fuori


def _l_ha_toccata(passi, parole: list[str]) -> bool:
    for nome, a, esito in passi:
        if not _TOCCA.match(nome) or _GUARDANO.match(nome) or re.match(r"\s*(?:Errore|NON |FERMATO|PAUSA|L'utente NON)", esito):
            continue
        try:
            d = json.loads(a or "{}", strict=False)
        except ValueError:
            return True
        che = str(d.get("azione") or d.get("che") or "").lower() if isinstance(d, dict) else ""
        if che not in _NON_TOGLIE.get(nome, ()) or any(p in _piano(a) for p in parole):
            return True
    return False


def rimasto(stato: dict, risposta) -> tuple[str, str, list[str], str] | None:
    """(che cosa, in quale documento, le righe li' intorno, la sua)."""
    if not isinstance(risposta, str) or not _TOLTO.search(detto := _piano(risposta[:12_000])) or not (cose := da_togliere(estranei.chiesto(stato))):
        return None
    frasi = [f for f in re.split(r"(?<=[.!?;:])\s|(?<=[a-z]),? e (?=ho |l'ho )", detto) if any(not m["non"] for m in _TOLTO.finditer(f))]
    passi = None
    for parole in cose:
        if not any(all(p in f for p in parole) for f in frasi):
            continue
        for dove, t in list((stato.get("documenti_letti") or {}).items())[:40]:
            if not re.search(r"(?i)\.(?:docx?|odt|rtf|txt|md|xlsx?|xlsm|ods|csv|pptx)$", str(dove)):
                continue
            righe = [r for r in str(t or "")[:300_000].split("\n") if r.strip()]
            li = [i for i, r in enumerate(righe) if all(p in _piano(r) for p in parole)]
            if not 0 < len(li) <= 3:   # dieci righe che ne parlano: non e' una cosa sola
                continue
            passi = _passi(stato) if passi is None else passi
            if _l_ha_toccata(passi, parole):
                break
            return " ".join(parole), re.split(r"[\\/]", str(dove))[-1], [r.strip()[:160] for r in righe[max(0, li[0] - 1):li[0] + 2]], righe[li[0]].strip()[:160]
    return None


def manca(stato: dict, risposta) -> str:
    if stato.get("tolto_davvero", 0) >= 2 or stato.get("modo") == "piano" or not (c := rimasto(stato, risposta)):
        return ""
    stato["tolto_davvero"] = stato.get("tolto_davvero", 0) + 1
    cosa, dove, righe, _sua = c
    return (f"(Controllo automatico di Jack, non dell'utente) Hai scritto di aver tolto «{cosa}», ma nessuno strumento l'ha tolto: in «{dove}» c'e' ancora. Li' intorno c'e' scritto: {' / '.join(f'«{r}»' for r in righe)}. "
            "Toglilo adesso: in un documento con pc_file_cambia, «azione»: «cambia_testo», «togli»: true, e in «cerca» tutte le sue righe copiate com'erano (anche la data sopra e la riga sotto, se sono della stessa voce); in un foglio con pc_foglio, «che»: «togli». "
            "Poi rispondi.")


def verita(stato: dict, risposta) -> str:
    c = rimasto(stato, risposta)
    return f"Attenzione: in «{c[1]}» c'è ancora «{c[3]}»: questo non è stato tolto." if c and not controllo_finale.ammette(risposta) else ""
