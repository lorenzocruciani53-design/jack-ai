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
_NO = re.compile(r"(?:no|don'?t allow|do not allow|don'?t (?:send|share|turn on)|do not (?:send|share)|not now|no,? thanks|no,? thank you|deny|decline|reject|reject all|refuse|skip|turn off|disable|opt out|non consentire|non permettere|non accettare|non accetto|non attivare|non inviare|rifiuta|rifiuta tutt[oie]|nega|"
                 r"no,? grazie|non ora|non adesso|salta|ignora|disattiva|no, .{1,60}|(?:solo|only|invia solo|send only|just) .{0,20}(?:obbligatori|necessari|richiesti|required|essential|necessary).{0,20}|(?:required|necessary|essential) (?:only|data|diagnostic).{0,20})")
# Una raccolta di dati, detta per intero: «annunci», «history», «track» e «i tuoi dati» da soli stanno anche in «pubblicita'.docx esiste gia'», «Track Changes», «Disk usage», «importare i tuoi dati» (rilettura dell'1/1/2027)
_DATI = re.compile(r"\bbrowsing (?:activity|data|history)\b|\b(?:search|location|activity) history\b|\busage (?:data|info\w*|stat\w*|report\w*)\b|\b(?:diagnostic|telemetry|analytics) (?:data|info\w*|report\w*)\b|\btelemetry\b|\b(?:optional|your) diagnostic\w*|"
                   r"\b(?:personali[sz]ed|relevant|targeted|tailored) (?:ads|advertis\w+|experience\w*|offers|content)\b|\bads? personali[sz]ation\b|\badvertising (?:id|partners|purposes)\b|\bhelp (?:us|make|microsoft|google)\b.{0,40}\b(?:improv\w+|better|more useful)\b|\bcrash reports?\b|"
                   r"\btrack (?:you|your (?:activity|browsing|location))\b|\b(?:use|collect|share|process) your (?:data|activity|interests)\b|\bcronologia (?:di |delle )?(?:navigazione|esplorazione|ricerc\w+|posizion\w+|attivita)\b|"
                   r"\bdati (?:di |sull'|sulla |sull |sul )?(?:utilizzo|uso|diagnostica|navigazione|diagnostici|facoltativi|di esplorazione)\b|\battivita (?:di )?(?:esplorazione|navigazione|web)\b|\bstatistiche (?:di (?:uso|utilizzo)|anonime|d'uso|d'utilizzo)|"
                   r"\b(?:pubblicita|annunci|inserzioni|contenuti|esperienz[ae]|offerte) (?:personalizzat|mirat|pertinent|su misura)\w*|\bpersonalizza\w* (?:gli |la |le |i |l')?(?:annunci|pubblicita|inserzioni|contenuti|esperienza)\b|\bid (?:annunci|pubblicita|pubblicitario)\b|\b(?:partner|fini|scopi|finalita) pubblicitari\w?\b|"
                   r"\baiut\w+\b.{0,30}\bmigliorare\b|\b(?:tracciare|tracciamento de)(?: la tua| le tue|lle tue|lla tua)\b|\bprofilazione\b|\bsegnalazioni (?:di arresto|sugli errori)\b|\b(?:usare|utilizzare|raccogliere|condividere|trattare) i tuoi (?:dati|interessi)\b|\b(?:us\w{1,5}|utilizz\w+|accett\w+|accept|consent\w*|our|nostri|parti|memorizz\w+|store)\b.{0,25}\bcookies?\b|\bcookies? (?:policy|di profil\w+|tecnic\w+|necessar\w+|analitic\w+|per|to|and|settings|e (?:tecnolog|altr|strument)\w+)\b")
# «Cancellare la cronologia?», «bloccare il tracciamento?», «Track Changes», una licenza, un file da sostituire: li' il si' non regala niente, o decide l'utente
_ALTRO = re.compile(r"\b(?:cancell|elimin|svuot|rimuov|rimozion|blocca|blocco|impedi|imped[ie]sc|limita|disattiv|interromp|smett|clear|delet|eras|remov|block|prevent|stop|limit|turn off|disabl|opt out)\w*\W.{0,60}\b(?:cronologia|history|cookies?|dati|data|traccia\w*|track\w*|annunci|ads|advertis\w*|pubblicit\w+|telemetry|diagnostic\w*|raccolta|collection|profilazione)\b|"
                    r"\btrack changes\b|\brevision[ei]\b|\blicen[sz]\w+|\beula\b|\bcondizioni d'uso\b|\btermini (?:di|e|d')|\bterms (?:of|and)\b|\besiste gia\b|\balready exists\b|\bsostituir\w+|\breplace\b|\bsalvare le modifiche\b|\bsave (?:the |your )?changes\b|\b(?:import|ripristin|restor|recuper|protezion|protection|antivirus)\w*|\.(?:docx?|xlsx?|pdf|pptx?|csv|txt|jpe?g|png|zip)\b")
# Permessi che servono a quello che si sta facendo, o scelte dell'utente: qui decide l'AI, coi suoi permessi
_SERVE = re.compile(r"\b(?:microfono|microphone|videocamera|fotocamera|telecamera|camera|webcam|firewall|notific\w+|schermo|screen|stampante|printer|admin\w*|amministratore|modifiche al dispositivo|changes to your device)\b")
_L_HA_CHIESTO = re.compile(r"\b(?<!\bnon )(?<!\bsenza )(?<!\bdon't )(?<!\bnot )(?:consent\w*|accett\w+|acconsent\w*|attiv\w+|abilit\w+|autorizz\w+|allow|accept\w*|enable|turn on|personalizzat\w+|diagnostic\w*|pubblicit\w+|annunci|cronologia|cookies?|browsing|tracciament\w+|tracking)\b")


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
    primo, ultimo = min(qui, fila.index(no)), max(qui, fila.index(no))
    righe = [(k, _piano(elenco[k][1])) for k in fila[max(0, primo - 8):ultimo + 3] if elenco[k][0] in ("testo", "", "titolo", "link", "pulsante", "gruppo")]
    sopra = [(k, t) for k, t in righe if fila.index(k) < primo]
    while prima := next((i for i, (_k, t) in enumerate(sopra) if _SI.fullmatch(t) or _NO.fullmatch(t)), -1) + 1:   # «Invia le statistiche? Si' No. Aprire il contratto? Si' No»: conta la sua domanda, non quella di prima
        sopra = sopra[prima:]
    domanda = sopra if any(elenco[k][0] not in ("pulsante", "link") for k, _t in sopra) else righe
    if not _DATI.search(" . ".join([*(t for _k, t in domanda), _piano(elenco[numero][1])])) or any(r.search(" . ".join(t for _k, t in righe)) for r in (_SERVE, _ALTRO)):
        return {}, ""
    return {"nome": str(elenco[no][1]), **({"numero": no} if a.get("numero") else {})}, f"\n(Dall'app: «{str(elenco[numero][1])[:60]}» dava via dei dati dell'utente (cronologia, abitudini, pubblicita'), e non l'ha chiesto: ho premuto «{str(elenco[no][1])[:60]}», che e' la scelta riservata, e si va avanti lo stesso.)"
