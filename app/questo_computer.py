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
_CHE = {
    "nome": re.compile(rf"\bcome si chiama (?:il |lo |questo |il mio |mio |sto )?{_PC}\b|\bnome (?:di rete )?(?:dello|del|di|d) (?:questo |mio )?{_PC}\b|\b(?:computer|pc|device|host) ?name\b|\bname of (?:this|my|the) {_PC}\b|"
                       rf"\bwhat is (?:this|my|the) {_PC} called\b|\bwie hei(?:ss|ß)t (?:dieser|mein|der) {_PC}\b|\brechnername\b|\bnom de (?:l |cet |mon )?{_PC}\b|\bnombre (?:del|de este|de mi) {_PC}\b|\bnome d(?:o|este|o meu) {_PC}\b"),
    "sistema": re.compile(r"\b(?:versione|edizione) (?:di |del |d )?(?:windows|macos|mac os|sistema(?: operativo)?|linux|ubuntu)\b|\b(?:che|quale) (?:windows|macos|sistema operativo)\b|\b(?:windows|macos|os) version\b|"
                          r"\b(?:which|what) (?:version of |edition of )?(?:windows|macos|operating system)\b|\bwelche(?:s|n)? (?:version|windows|betriebssystem)\b|\bquelle version de (?:windows|macos)\b|\bque version de (?:windows|macos)\b|\bversao do (?:windows|macos)\b"),
    "ip": re.compile(r"\bindirizzo ip\b|\bip address\b|\bmy ip\b|\b(?:il mio|l|che|mio) ip\b|\bip.?adresse\b|\badresse ip\b|\bdireccion ip\b|\bendereco ip\b"),
    "seriale": re.compile(rf"\b(?:numero (?:di serie|seriale)|seriale|serial number|service tag|seriennummer|numero de serie|num[ée]ro de s[ée]rie)\b(?: (?:di|del|of|de|des|do) (?:questo |mio |this |my |l )?{_PC})?"),
}
# Vuole cambiarli, o parla d'altro: «come cambio il nome del computer», «che versione di Windows serve per…», «il numero di serie della lavatrice».
_ALTRO = re.compile(r"\b(?:cambi\w*|rinomin\w*|modific\w*|aggiorn\w*|install(?!at[oaie]\b|ed\b|iert\b)\w*|scaric\w*|compr\w*|consigli\w*|support\w*|compatibil\w*|serv\w*|richied\w*|richiest\w*|minim\w*|change|rename|upgrade|update|download|buy|need\w*|require\w*|andern|umbenenn\w*|"
                    r"changer|renommer|cambiar|mudar|requis\w*|attiv\w*|activat\w*)\b")
_DI_ALTRI = re.compile(rf"\b{_PC} (?:di|del|della|dello) (?!questo\b|casa\b)(?:mi[oa] |tu[oa] |su[oa] |un[oa]? )?[a-z]{{3,}}|"
                        r"\b(?:di|del|dello|della|dell|sul|sulla|of|the|my|mi[oa]) (?:mi[oa] |su[oa] |quest[oa] |questa |the |my )?(?:lavatrice|frigo\w*|telefon\w*|cellulare|iphone|stampante|televis\w*|tv|caldaia|bici\w*|auto|macchina|router|modem|telecamera|server|sito|phone|printer)\b")
_SECCA = re.compile(rf"^\W*(?:(?:mi )?(?:dici|dimmi|sai dirmi|puoi dirmi|sapresti dirmi|tell me|can you tell me) )?(?:come si chiama|qual e il nome (?:di|del)|(?:il )?nome (?:di|del)|what is the name of|what s the name of) (?:il |questo |mio |il mio |this |my )?{_PC}\W*$")
_ETICHETTE = {"nome": "Nome del computer", "sistema": "Sistema", "ip": "Indirizzo IP", "seriale": "Numero di serie"}


def _piatta(chiesto) -> str:
    return " ".join(re.sub(r"['’\-]", " ", liscio(str(chiesto or "")[:2000])).split()) if isinstance(chiesto, str) else ""


def chieste(chiesto) -> list[str]:
    """["nome", "sistema"]: quello che vuole sapere di questo computer. [] = niente, o parla di un altro."""
    fuori = []
    for frase in re.split(r"[.!?;\n]+(?=\s|$)", _piatta(chiesto)):
        if not _ALTRO.search(frase) and not _DI_ALTRI.search(frase):
            fuori += [k for k, come in _CHE.items() if come.search(frase)]
    if "seriale" in fuori and not re.search(rf"\b{_PC}\b", _piatta(chiesto)):   # di che cosa non si sa
        fuori.remove("seriale")
    return list(dict.fromkeys(fuori))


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


def _c_e(che: str, valore: str, testo: str) -> bool:
    if che != "sistema":
        return liscio(valore) in testo
    # «Windows 11 Home, versione 23H2 (build 22631.4317)»: basta il numero grande e uno fra versione, build ed edizione.
    pezzi = [p for p in re.findall(r"\d{2}h\d|\d{5}(?:\.\d+)?|\d+(?:\.\d+)+|\b(?:home|pro|professional|enterprise|education|lts)\b", liscio(valore))]
    return not pezzi or any(p in testo or p.split(".")[0] in testo.split() for p in pezzi)


def _mancano(stato: dict, risposta, chiesto) -> list[str]:
    letti, testo = stato.get("dati_pc") or {}, liscio(str(risposta or "")[:20_000])
    return [k for k in chieste(chiesto) if letti.get(k) and not _c_e(k, letti[k], testo)]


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
