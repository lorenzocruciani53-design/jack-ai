"""La risposta che l'AI ha scritto insieme a «ricorda_informazione» (30/12/2026).

«Mi consigli un telefono sotto i 200 euro con una buona batteria»: quattro modelli in una tabella, e nello stesso messaggio la chiamata
per segnarsi che cerca un telefono. Quel testo, stando insieme a uno strumento, diventava un passaggio e spariva; poi l'AI, che la
risposta l'aveva gia' data, scriveva «Ho già risposto sopra con i tre modelli migliori», e in chat restava solo questo.

tieni(stato, messaggio)    da parte la risposta, se con lei ci sono solo strumenti della memoria
ridai(stato, risposta)     quella tenuta da parte, se la nuova rimanda a lei o dice soltanto di essersi segnato qualcosa

Lo stesso con un disegno: venti ristoranti con indirizzo e telefono scritti insieme a genera_immagine, e in chat e' rimasto «Ho elencato una ventina di ristoranti» con sotto la figura (computer vero, 31/12/2026).

solo_il_riquadro(stato, messaggio)    ha scritto la risposta e «chiamato» il riquadro in fondo (```suggerimenti) come se fosse uno strumento: il riquadro va al suo posto, e quella e' la risposta.
solo_chiude(stato, messaggio)         ha scritto la risposta e insieme chiude la finestra del browser: le finestre a lavoro finito le sistema gia' il PC, e quella e' la risposta.
senza_chiusure(stato, risposta)       via «dimmi se posso chiudere tutto» in fondo a una risposta finita."""
from __future__ import annotations

import json
import re

MEMORIA = frozenset(("ricorda_informazione", "dimentica_informazione", "ricorda_cosa", "elenca_informazioni_salvate"))
DISEGNI = frozenset(("genera_immagine", "genera_video", "modifica_immagine"))
RIQUADRI = frozenset(("suggerimenti", "scelta"))
_ALMENO = 160   # «Me lo segno.» non e' una risposta
_LUNGA = 400   # accanto a un disegno: una favola, un elenco. «Ti preparo un'immagine con un drago che…» e' piu' corta

_RIMANDA = re.compile(r"(?i)\b(?:(?:ho|hai|abbiamo|avevo)\s+gi[àa]\s+(?:rispost|scritt|dat|elencat|dett|indicat|trovat|fornit|spiegat)\w*|(?:qui\s+)?sopra\b|(?:risposta|messaggio|elenco|tabella|quello)\s+(?:precedente|di\s+prima|che\s+ho\s+(?:gi[àa]\s+)?scritto)|come\s+(?:detto|scritto|visto)|"
                      r"(?:already|previously)\s+(?:answered|replied|given|provided|listed|shared)|(?:see\s+)?above\b|(?:previous|earlier)\s+(?:answer|message|reply)|ya\s+(?:respond|contest|te\s+(?:di|he))\w*|arriba\b|déjà\s+(?:répondu|donné)|ci-dessus|bereits\s+(?:beantwortet|geantwortet)|oben\b)")
_DICE_DI_AVERLO_FATTO = re.compile(r"(?i)\A\W*(?:ecco\W+|qui\s+)?(?:ti\s+|vi\s+)?ho\s+(?:elencat|riportat|raccolt|indicat|descritt|riassunt|preparat|scritt|mess|dat|fornit)\w*\b|\A\W*i(?:['’]ve|\s+have)\s+(?:listed|gathered|collected|written|provided|included|given)\b")
_UN_ELENCO = re.compile(r"(?m)^\s{0,6}(?:[-*•]|\d{1,2}[.)]|\|)\s*\S")
_SE_LO_SEGNA = re.compile(r"(?i)\A\W*(?:(?:fatto|ok|perfetto|bene|certo|ricevuto)\W+)?(?:(?:me\s+)?l['’]?\s*ho\s+|ho\s+|me\s+(?:lo|la|li)\s+(?:sono\s+)?)?(?:salvat|segnat|memorizzat|ricordat|annotat|appuntat|aggiornat|registrat|segno|ricordo|ricorder[òo])\w*\b|\A\W*(?:memoria\s+aggiornata|saved|noted|got\s+it)\b")


def tieni(stato: dict, messaggio: dict) -> None:
    """Un altro strumento dopo di lei vuol dire che la risposta la sta ancora preparando: quella vecchia non vale piu'."""
    nomi = {str((c.get("function") or {}).get("name") or "") for c in messaggio.get("tool_calls") or () if isinstance(c, dict)}
    testo = messaggio.get("content")
    if nomi and nomi <= MEMORIA | DISEGNI | RIQUADRI:
        if isinstance(testo, str) and len(testo.strip()) >= (_LUNGA if nomi & DISEGNI else _ALMENO):
            stato["gia_scritta"] = testo
    else:
        stato.pop("gia_scritta", None)


def solo_il_riquadro(stato: dict, messaggio: dict) -> bool:
    """Dieci alberghi di Napoli coi prezzi, e insieme suggerimenti({"query": "- Filtra per zona…"}). Quello strumento non c'e': l'AI rispondeva «Nessun problema: i suggerimenti li scrivo direttamente qui», e i dieci alberghi sparivano (AI vera, 31/12/2026)."""
    chiamate, testo = [c.get("function") or {} for c in messaggio.get("tool_calls") or () if isinstance(c, dict)], messaggio.get("content")
    if not chiamate or not isinstance(testo, str) or len(testo.strip()) < _ALMENO or not all(c.get("name") in RIQUADRI for c in chiamate):
        return False
    try:
        dati = json.loads(chiamate[0].get("arguments") or "{}")
    except (TypeError, ValueError):
        dati = {}
    dentro = next((v.strip() for v in dati.values() if isinstance(v, str) and re.match(r"(?:[^\n]{1,200}\n)?- \S", v.strip())), "") if isinstance(dati, dict) else ""
    if dentro and len(dentro) <= 600 and "```" not in testo + dentro and not stato.get("vocale"):
        messaggio["content"] = f"{testo.rstrip()}\n\n```{chiamate[0]['name']}\n{dentro}\n```"
    return True


_CHIUDE = re.compile(r"(?i)\b(?:ri)?chiu(?:d|s|do\b)\w*|\bclos(?:e|ing)\b|\bcierr\w+|\bferm(?:e|er|é)\b|\bschlie(?:ß|ss)\w*")
_UNA_FRASE = re.compile(r"[^\n.!?…]+(?:\.(?=\S)[^\n.!?…]*)*[.!?…]*")
_ANCORA_DA_FARE = re.compile(r"(?i)\A\W*(?:e\s+)?(?:ora|adesso|poi|quindi|infine|intanto|procedo|passo|apro|cerco|vado|guardo|controllo|leggo|provo|faccio|now|next|then|let me|i['’]?ll)\b")
_FINESTRE = r"(?:(?:l[ae]|il?|gli|quest[aeo]|quell[aeo]|tutt[eoi]|ogni)\s+){0,2}(?:finestr\w+|sched[ae]\b|browser|pagin[ae]\b|tab\b)"
_POSSO_CHIUDERE = re.compile(rf"(?i)(?:\A|(?<=[.!?:\n])|(?<=[.!?:] ))[^\S\n]*(?:[^\w\s*]+[^\S\n]*)?(?:[^.!?\n]{{0,80}}\b)?(?:dimmi|fammi\s+sapere|posso|vuoi\s+che|se\s+vuoi|confermami)\b[^.!?\n]{{0,40}}\bchiud\w*\s+(?:tutto\b|{_FINESTRE})[^.!?\n]{{0,60}}[.!?]?\s*\Z")


def _vuole_chiudere(stato: dict) -> bool:
    from . import estranei   # solo qui: questo file lo usano in tanti
    return bool(_CHIUDE.search(estranei.intera(stato)))


def solo_chiude(stato: dict, messaggio: dict) -> bool:
    """«Fatto. Ho creato la chiave e l'ho messa…», e insieme pc_browser_chiudi: la risposta spariva, diventava un passaggio, e per riaverla ci voleva un'altra domanda all'AI (computer vero, 31/12/2026).
    Alla fine le schede vuote le chiude il PC da solo, e quella di cui parla resta davanti (pc_browser.via_le_vuote, chiudi_tutto)."""
    nomi, testo = {str((c.get("function") or {}).get("name") or "") for c in messaggio.get("tool_calls") or () if isinstance(c, dict)}, messaggio.get("content")
    if nomi != {"pc_browser_chiudi"} or not isinstance(testo, str) or _vuole_chiudere(stato):
        return False
    resta = re.sub(r"[^\S\n]{2,}", " ", _UNA_FRASE.sub(lambda m: "" if len(m[0]) < 120 and _CHIUDE.search(m[0]) else m[0], testo)).strip()
    frasi = [f for f in _UNA_FRASE.findall(resta) if re.search(r"\w", f)]
    if not frasi or _ANCORA_DA_FARE.match(frasi[-1]) or len(resta) < (40 if re.match(r"(?i)\W*fatto\b", resta) else 120):
        return False
    messaggio["content"] = resta
    return True


def senza_chiusure(stato: dict, risposta):
    """«Riordina i passi già fatti e dimmi se posso chiudere tutto»: il browser e' di Jack, e di chiuderlo non chiede il permesso a nessuno."""
    if not isinstance(risposta, str) or not (stato.get("browser_dove") or stato.get("sul_pc")) or not (m := _POSSO_CHIUDERE.search(risposta[-400:])) or _vuole_chiudere(stato):
        return risposta
    resta = risposta[:len(risposta) - len(risposta[-400:]) + m.start()].rstrip()
    return resta if len(resta) >= 20 else risposta


def ridai(stato: dict, risposta):
    prima = stato.get("gia_scritta")
    if not prima or risposta is not None and not isinstance(risposta, str):
        return risposta
    nuova = (risposta or "").strip()
    if len(nuova) >= 0.6 * len(prima) or nuova and not _RIMANDA.search(nuova[:600]) and not _SE_LO_SEGNA.match(nuova) and not (_DICE_DI_AVERLO_FATTO.match(nuova) and _UN_ELENCO.search(prima) and not _UN_ELENCO.search(nuova)):
        return risposta
    return prima
