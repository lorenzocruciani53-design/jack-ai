"""«Allow Microsoft to save your browsing activity»: fra «Allow» e «Don't allow», Jack sceglie quello che tiene per se' i dati dell'utente (1/1/2027).

Provandolo con un'AI vera: per leggere un contratto si e' aperto il primo avvio di Edge, e per andare avanti l'AI ha premuto «Allow», cioe' ha regalato la cronologia dell'utente a Microsoft. Nessuno gliel'aveva chiesto.
Qui: se quello che sta per premere dice di si' a una raccolta di dati, e li' accanto c'e' il no, si preme il no. Non tocca le cose che servono al lavoro (il microfono per una chiamata, un permesso chiesto dall'utente),
ne' i termini di un contratto, che li accetta solo lui (patti_sul_pc.py). Sta sul server."""
from __future__ import annotations

import re

from . import elenco_visto, patti_sul_pc
from .quale_riga import liscio

_SI = re.compile(r"(?:si|yes|ok|allow|accept|accept and continue|i accept|i agree|agree|turn on|enable|opt in|consenti|permetti|accetta|accetto|accetta e continua|acconsento|attiva|autorizza|abilita|si, .{1,60}|yes, .{1,60}|"
                 r"(?:allow|accept|enable|turn on|consenti|accetta|attiva|invia|send|include|share|condividi) (?:all|tutt[oie]|anche|optional|i dati facoltativi|dati facoltativi|diagnostic|personali[sz]ed|annunci personalizzati).{0,40})")
_NO = re.compile(r"(?:no|don'?t allow|do not allow|don'?t (?:send|share|turn on)|do not (?:send|share)|not now|no,? thanks|no,? thank you|deny|decline|reject|reject all|refuse|skip|turn off|disable|opt out|non consentire|non permettere|non accettare|non accetto|non attivare|non inviare|rifiuta|rifiuta tutto|nega|"
                 r"no,? grazie|non ora|non adesso|salta|ignora|disattiva|no, .{1,60}|(?:solo|only|invia solo|send only|just) .{0,20}(?:obbligatori|necessari|richiesti|required|essential|necessary).{0,20}|(?:required|necessary|essential) (?:only|data|diagnostic).{0,20})")
_DATI = re.compile(r"\bbrowsing (?:activity|data|history)\b|\bhistory\b|\busage\b|\bdiagnostic\w*|\btelemetry\b|\banalytics\b|\bpersonali[sz](?:ed|e|ation)\b|\badvertis\w*|\bads\b|\badvertising id\b|\bimprove (?:our|microsoft|google|the|its)\b|\bcrash reports?\b|\btrack\w*|\byour (?:data|activity|interests)\b|"
                   r"\bcronologia\b|\bdati (?:di |sull'|sulla |sull )?(?:utilizzo|uso|diagnostica|navigazione|diagnostici|facoltativi|di esplorazione)\b|\battivita (?:di )?(?:esplorazione|navigazione|web)\b|\bpubblicit\w+|\bannunci\b|\bpersonalizza(?:t[aeio]|re|zione)\b|\bmigliorare (?:i|il|la|le|gli|l')\b|"
                   r"\bstatistiche (?:di|anonime|d')|\btracciament\w+|\bprofilazione\b|\bsegnalazioni (?:di arresto|sugli errori)\b|\bi tuoi (?:dati|interessi)\b|\b(?:cookie|cookies)\b")
# Permessi che servono a quello che si sta facendo, o scelte dell'utente: qui decide l'AI, coi suoi permessi
_SERVE = re.compile(r"\b(?:microfono|microphone|videocamera|fotocamera|telecamera|camera|webcam|firewall|notific\w+|schermo|screen|stampante|printer|admin\w*|amministratore|modifiche al dispositivo|changes to your device)\b")
_L_HA_CHIESTO = re.compile(r"\b(?:consent\w*|accett\w+|acconsent\w*|attiv\w+|abilit\w+|autorizz\w+|allow|accept\w*|enable|turn on|personalizzat\w+|diagnostic\w*|pubblicit\w+|annunci)\b")


def _piano(t) -> str:
    return re.sub(r" ?\((?:non )?(?:scelta|spuntata|acces[oa]|spent[oa])\)$", "", " ".join(liscio(str(t or "")[:600]).replace("’", "'").split())).strip(" .!»«")


def al_suo_posto(stato: dict, nome: str, a: dict, chiesto) -> tuple[dict, str]:
    """(il pulsante riservato da premere, la nota per Jack), se quello che si preme da' via dei dati e accanto c'e' il no. ({}, "") = si preme quello che ha detto."""
    elenco = elenco_visto._elenco(stato, nome, a)
    if not elenco or _L_HA_CHIESTO.search(liscio(str(chiesto or "")[:6000])):
        return {}, ""
    numero = next((n for _t, _v, _s, n in patti_sul_pc._per_nome(elenco, a, False) if n in elenco and _SI.fullmatch(_piano(elenco[n][1]))), None)
    if numero is None:
        return {}, ""
    fila = list(elenco)
    qui, tipo = fila.index(numero), elenco[numero][0]
    no = next((k for d in (1, -1, 2, -2, 3, -3) if 0 <= qui + d < len(fila) and elenco[k := fila[qui + d]][0] == tipo and _NO.fullmatch(_piano(elenco[k][1]))), None)
    if no is None:
        return {}, ""
    sopra = [_piano(" ".join(str(x) for x in elenco[k][1:2])) for k in fila[max(0, min(qui, fila.index(no)) - 8):max(qui, fila.index(no)) + 3] if elenco[k][0] in ("testo", "", "titolo", "link", "pulsante", "gruppo")]
    testo = " . ".join(sopra)
    if not _DATI.search(testo) or _SERVE.search(testo):
        return {}, ""
    return {"nome": str(elenco[no][1]), **({"numero": no} if a.get("numero") else {})}, f"\n(Dall'app: «{str(elenco[numero][1])[:60]}» dava via dei dati dell'utente (cronologia, abitudini, pubblicita'), e non l'ha chiesto: ho premuto «{str(elenco[no][1])[:60]}», che e' la scelta riservata, e si va avanti lo stesso.)"
