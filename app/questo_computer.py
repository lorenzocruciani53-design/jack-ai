"""«Ho il tecnico al telefono: come si chiama questo computer, e che versione di Windows c'e'?» (25/12/2026)

Provando Jack con un'AI vera: ha spiegato all'utente dove andare a leggerlo, e il computer e' quello su cui sta lavorando. Le cose che si chiedono del proprio computer (nome, versione, indirizzo IP, numero di serie) le legge
il computer (impostazioni_pc.computer): qui si riconosce la domanda, e la lettura parte prima ancora di chiedere all'AI.

- chieste():    che cosa vuole sapere;
- chiamata():   la lettura, gia' scritta (al_posto_suo.primo_sguardo la fa subito);
- secca():      «come si chiama questo computer?» e basta: risponde il computer da solo, senza AI;
- manca():      il dato letto non e' nella risposta;
- verita():     se dopo averglielo detto non c'e' ancora, lo aggiunge l'app;
- mai_toccata(): ha chiesto di accendere una cosa del computer, la chiamata e' gia' scritta, e nessuno l'ha fatta: «la cronologia delle copie e' attiva» non e' vero.

Solo regole. Sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_PC = r"(?:computer|pc(?: ?\d{1,2})?|portatile|notebook|laptop|mac(?:book)?|dispositivo|rechner|ordinateur|ordenador|equipo|computador)"
_QUESTO = rf"(?:questo |sto |(?:il )?(?:mio|nostro) (?:nuovo |vecchio )?|this |my |our |dieser |diesem |mein |meinem |cet |mon |este |mi |(?:o )?meu ){_PC}"
# Dopo «il computer» la frase finisce, o parla ancora di quello che ha davanti: «come si chiama il computer che ha battuto Kasparov» no.
_E_BASTA = (r"(?= ?(?:$|[,:()]|(?:e|ed|o|and|und|et|y|in rete|sulla rete|qui|qua|grazie|per favore|please|per (?:il|la|un|una) (?:tecnic|assistenz|garanz|suppor)\w*|su cui|che (?:sto usando|uso|ho|abbiamo|stiamo usando)|dove sei|where|i m|i am|that i)\b))")
_CHE = {
    "nome": re.compile(rf"\b(?:come si chiama|nome(?: di rete)? (?:di|del|dello|d)|che nome ha|name of|what is|what s|wie hei(?:ss|ß)t|nom de|comment s appelle|nombre de|como se (?:ll|ch)ama|nome (?:d|de)) ?{_QUESTO}\b|\bwhat s {_QUESTO} s? ?name\b|"
                       rf"\b(?:come si chiama (?:il |lo )?|nome (?:di rete )?(?:dello |del |di )|name of the |wie hei(?:ss|ß)t der |nom de l |comment s appelle l |nombre del |como se llama el |como se chama o |nome do ){_PC}\b{_E_BASTA}|"
                       rf"\b(?:computer|pc|device|host) ?name\b{_E_BASTA}|\brechnername\b{_E_BASTA}|\bche (?:computer|pc) e questo\b|\bnome(?: ?,| e)\b[^.]{{0,60}}?\b(?:di|del) ?{_QUESTO}\b"),
    "sistema": re.compile(r"\b(?:versione|edizione) (?:di |del |d )?(?:windows|macos|mac os|sistema(?: operativo)?|linux|ubuntu)\b|\b(?:che|quale) (?:windows|macos|sistema operativo)\b|\b(?:windows|macos|os) version\b|"
                          r"\b(?:ho|abbiamo|hai|uso|e|is this|do i have) (?:il )?(?:windows|macos) \w{1,8} (?:o|or|oder|ou) (?:windows |macos )?\w{1,8}$|"
                          r"\b(?:which|what) (?:version of |edition of )?(?:windows|macos|operating system)\b|\bwelche(?:s|n)? (?:version|windows|betriebssystem)\b|\bquelle version de (?:windows|macos)\b|\bque version de (?:windows|macos)\b|\bversao do (?:windows|macos)\b"),
    "ip": re.compile(r"\bindirizzo ip\b|\bip address\b|\bmy ip\b|\b(?:il mio|l|che|mio) ip\b|\bip.?adresse\b|\badresse ip\b|\bdireccion ip\b|\bendereco ip\b"),
    "seriale": re.compile(rf"\b(?:numero (?:di serie|seriale)|seriale|serial number|service tag|seriennummer|numero de serie|num[ée]ro de s[ée]rie)\b(?: (?:di|del|of|de|des|do) (?:questo |mio |this |my |l )?{_PC})?"),
}
# Vuole cambiarli, o parla d'altro: «come cambio il nome del computer», «che versione di Windows serve per…», «il numero di serie della lavatrice».
_ALTRO = re.compile(r"\b(?:cambi\w*|rinomin\w*|modific\w*|aggiorn(?!at[oaie]\b)\w*|install(?!at[oaie]\b|ed\b|iert\b)\w*|scaric\w*|compr\w*|consigli\w*|support\w*|compatibil\w*|serv\w*(?=$| (?:per|a|ad|almeno|come minimo)\b)|minim\w*|change|rename|upgrade|update|download|buy|"
                    r"need\w*(?=$| (?:for|at least)\b)|needed|require\w*|andern|umbenenn\w*|changer|renommer|cambiar|mudar|requis\w*|attiv\w*|activat\w*|"
                    # la spiegazione, la storia, un testo da scrivere
                    r"che cos e|cos e|cosa e|che significa|cosa significa|(?:cosa|che) vuol dire|a cosa serve|a cosa somiglia|come (?:funziona|si dice|si scrive|si trova|si vede|(?:lo |la )?(?:trovo|vedo|leggo|scopro)|faccio)|dove (?:si )?(?:trov|vede|legg)\w*|spieg\w*|definizion\w*|differenz\w*|invent\w*|ultim[aoie]|"
                    r"prossim[aoie]|miglior[ei]|meglio|(?:e|sono|ha) (?:il |la )?piu|quando (?:e|sono) (?:uscit|arrivat|nat)\w*|c era|c erano|nel (?:19|20)\d\d|storia|scriv\w*|colonna|foglio|traduc\w*|in inglese|what is an?|latest|newest|best|explain|how (?:do|to|does)|was ist ein\w*|"
                    r"qu est ce qu\w*|que es un\w*|o que e um\w*)\b")
# «Che sistema operativo ha l'iPad?», «usano gli ospedali»: chi ce l'ha non e' lui, ne' questo computer.
_CE_L_HA = re.compile(rf"\b(?:ha|hanno|usa|usano|monta|montano|gira(?: su)?|has|have|uses?|runs?) (?!{_QUESTO}|(?:il |lo |the )?{_PC}\b{_E_BASTA})(?:il |lo |la |l |i |gli |le |un |una |the |an? )?[a-z]{{3,}}")
_MIO = re.compile(rf"\b(?:ho|abbiamo|c e|uso|usiamo|sto usando|ci gira|gira qui|install(?:at[oaie]|ed|iert|ado|e)|sopra|qui|qua|here|do i|i have|am i|i m|habe ich|ich habe|ai je|j ai|tengo|tenho|tecnic\w*|assistenz\w*)\b|\b(?:ha|monta|gira su|di|del|su|sul|on|of|auf|sur|en|no|do|this|on this) ?{_QUESTO}\b|{_QUESTO}|"
                  rf"\b(?:ha|monta|gira su|del|sul) (?:il |lo )?{_PC}\b{_E_BASTA}")
_DI_ALTRI = re.compile(rf"\b{_PC} (?:di|del|della|dello) (?!questo\b|casa\b)(?:mi[oa] |tu[oa] |su[oa] |un[oa]? )?[a-z]{{3,}}|"
                        r"\b(?:di|del|dello|della|dell|sul|sulla|of|the|my|mi[oa]) (?:mi[oa] |su[oa] |quest[oa] |questa |the |my )?(?:lavatrice|frigo\w*|telefon\w*|cellulare|iphone|stampante|televis\w*|tv|caldaia|bici\w*|auto|macchina|router|modem|telecamera|server|sito|phone|printer)\b")
_SECCA = re.compile(rf"^\W*(?:(?:ciao|ehi|hey|ok|senti|scusa|buongiorno|buonasera|jack)[ ,]{{1,3}}){{0,3}}(?:(?:mi )?(?:dici|dimmi|sai dirmi|puoi dirmi|sapresti dirmi|tell me|can you tell me) )?(?:come si chiama|qual e il nome (?:di|del)|(?:il )?nome (?:di|del)|"
                    rf"what is the name of|what s the name of) (?:(?:questo |mio |il mio |this |my ){_PC}|(?:il )?(?!dispositivo|equipo){_PC})\W*$")
# «Che versione di Windows ho», anche dentro «per installare un programma mi chiedono…».
_CHE_HO = re.compile(r"\b(?:ho|abbiamo|do i have|habe ich|ai je|tengo|tenho)$")
_ETICHETTE = {"nome": "Nome del computer", "sistema": "Sistema", "ip": "Indirizzo IP", "seriale": "Numero di serie"}


def _piatta(chiesto) -> str:
    return " ".join(re.sub(r"['’\-]", " ", liscio(str(chiesto or "")[:2000])).split()) if isinstance(chiesto, str) else ""


def chieste(chiesto) -> list[str]:
    """["nome", "sistema"]: quello che vuole sapere di questo computer. [] = niente, o parla di un altro."""
    fuori = []
    for frase in re.split(r"[.!?;\n]+(?=\s|$)", _piatta(chiesto)):
        frase = frase.strip()
        if (not _ALTRO.search(frase) or _CHE_HO.search(frase)) and not _DI_ALTRI.search(frase):
            fuori += [k for k, come in _CHE.items() if (m := come.search(frase)) and (k in ("nome", "seriale") or _di_questo(frase, m))]
    if "seriale" in fuori and not re.search(rf"\b(?:serie|seriale|number|tag|seriennummer) (?:di |del |of |de |des |do )?(?:(?:il |lo |the |l )?{_PC}|{_QUESTO})\b|{_QUESTO}", _piatta(chiesto)):   # di che cosa non si sa, o e' scritto altrove («sulla fattura del computer»)
        fuori.remove("seriale")
    return list(dict.fromkeys(fuori))


def _di_questo(frase: str, m: re.Match) -> bool:
    """La versione di Windows, o l'indirizzo, di QUESTO computer: lo dice («che ho», «c'e' qui»), o chiede solo quello."""
    if _CE_L_HA.search(frase) and not re.search(rf"\b(?:ha|monta) {_QUESTO}\b", frase):
        return False
    if _MIO.search(frase):
        return True
    dopo = frase[m.end():].strip(" ,:()")
    return not dopo or bool(re.match(r"(?:e|ed|o|and|und|et|y|grazie|per favore|please)\b", dopo)) or dopo == "ha" and bool(re.search(rf"\b{_PC}\b", frase[:m.start()]))   # «che versione di Windows?», e basta


def secca(testo) -> bool:
    """«Come si chiama questo computer?», e basta."""
    return isinstance(testo, str) and len(testo) < 90 and bool(_SECCA.search(_piatta(testo)))


def chiamata(chiesto) -> tuple[str, dict] | None:
    sue = chieste(chiesto)
    return ("pc_impostazioni", {"cosa": "computer", "valore": ", ".join(sue)}) if sue else None


def segna(stato: dict, esito) -> None:
    """Quello che il computer ha detto di se'."""
    if isinstance(esito, dict) and isinstance(esito.get("dati_pc"), dict):
        stato.setdefault("dati_pc", {}).update({k: str(v)[:200] for k, v in esito["dati_pc"].items() if k in _ETICHETTE and v})


def _c_e(che: str, valore: str, testo: str, chiesto: str = "") -> bool:
    if che != "sistema":
        return liscio(valore) in testo or che == "nome" and len(valore) > 3 and re.sub(r"[\W_]+", "", liscio(valore)) in re.sub(r"[\W_]+", "", testo)   # «Casa Grassi» per «CASA-GRASSI»
    # «Windows 11 Home, versione 23H2 (build 22631.4317)»: il numero grande, e uno fra versione, build ed edizione. «Windows 10 Home» non e' questo.
    grande = re.search(r"\b(windows|macos|mac os)\D{0,14}?(\d{1,2})\b", liscio(valore))
    if grande and re.search(rf"\b{grande[1]}\D{{0,14}}?\d{{1,2}}\b", testo) and not re.search(rf"\b{grande[1]}\D{{0,14}}?{grande[2]}\b", testo):
        return False
    if grande and chiesto and re.search(rf"\b{grande[1]}\D{{0,14}}?{grande[2]}\b", testo) and not re.search(r"version|edizion|build", liscio(chiesto)):   # «che Windows ho?»: basta il numero
        return True
    pezzi = [p for p in re.findall(r"\d{2}h\d|\d{5}(?:\.\d+)?|\d+(?:\.\d+)+|\b(?:home|pro|professional|enterprise|education|lts)\b", liscio(valore))]
    return not pezzi or any(p in testo or p.split(".")[0] in testo.split() for p in pezzi)


def _mancano(stato: dict, risposta, chiesto) -> list[str]:
    letti, testo = stato.get("dati_pc") or {}, liscio(str(risposta or "")[:20_000])
    return [k for k in chieste(chiesto) if isinstance(letti, dict) and letti.get(k) and not _c_e(k, letti[k], testo, chiesto)]


def _detti(stato: dict, quali: list[str]) -> str:
    return ". ".join(f"{_ETICHETTE[k]}: {stato['dati_pc'][k]}" for k in quali)


def manca(stato: dict, risposta, chiesto) -> str:
    """Il dato c'e', e nella risposta no."""
    quali = _mancano(stato, risposta, chiesto)
    return f"L'utente te l'ha chiesto, e il computer l'ha appena detto: {_detti(stato, quali)}. Rispondi con questo, cosi' com'e': non spiegargli dove andare a leggerlo." if quali else ""


def verita(stato: dict, risposta, chiesto) -> str:
    quali = _mancano(stato, risposta, chiesto)
    return _detti(stato, quali) + "." if quali else ""


# ---- le impostazioni chieste e mai toccate

_CHIAMATA = re.compile(r"\bpc_impostazioni con (\{[^{}]{1,400}\})")


def vista(stato: dict, cosa: str) -> None:
    """Quell'impostazione Jack l'ha letta o cambiata davvero, o ci ha provato."""
    stato.setdefault("impostazioni_viste", set()).add(cosa)


def mai_toccata(stato: dict, chiesto) -> str:
    """«La cronologia delle copie e' attiva», e nessuno l'ha accesa (25/12/2026, con un'AI vera). "" = l'ha fatto, o non ha chiesto niente del genere."""
    from . import da_soli, mouse_tastiera, verita as onesta
    if not isinstance(chiesto, str) or "pc_impostazioni" not in str(stato.get("nomi_attivi") or "") or onesta._cambiano(stato):
        return ""
    for pronta in (mouse_tastiera.pronta(chiesto), da_soli.pronta(chiesto)):
        m = _CHIAMATA.search(pronta)
        if m and json.loads(m[1]).get("cosa") not in (stato.get("impostazioni_viste") or ()):
            return f"L'utente l'ha chiesto, e sul computer non e' ancora cambiato niente: {pronta} Fallo adesso, poi rispondi con quello che ti dice il computer."
    return ""
