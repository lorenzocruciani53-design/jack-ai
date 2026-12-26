"""«La bici 12 è già in riparazione, non c'è nulla da fare»: ce l'aveva appena messa Jack (26/12/2026, un'AI vera).

Il lavoro era giusto e la risposta no: chi la legge pensa che l'abbia fatto un altro, o che non sia successo niente. Lo stesso quando chiede «Vuoi che clicchi «Segna come pagata»?» dopo averlo gia' fatto.
Qui si guarda che cosa e' cambiato davvero: le righe delle tabelle viste prima e dopo (quello_giusto.py), e le parole cambiate dentro ai file. Se la risposta parla proprio di quello e dice che era gia'
cosi', in fondo si dice chi l'ha cambiato e com'era prima. Nel dubbio non si aggiunge niente. Solo regole, niente AI: vale per ogni computer e per i siti."""
from __future__ import annotations

import re

from . import azioni_pc
from .quale_riga import liscio

# Senza accenti, com'e' in liscio: «è già» diventa «e gia».
_E_GIA = re.compile(r"\b(?:e'?|era|sono|erano|sia|risulta(?:va)?|risultano|c'\s?e'?|c'era) (?:[^\W\d_]{2,14} ){0,2}gia\b|\bgia (?:in|nel|nella|a posto|cosi|come|fatt|indicat|segnat|impostat|aggiornat|corrett|pagat|present|spuntat|inserit|salvat|complet|raggiunt|chius|apert|attiv|spent|acces)|"
                    r"\b(?:nulla|niente) (?:altro )?da (?:fare|cambiare|correggere|modificare|aggiungere)\b|\bnon (?:c'erano|c'era|servono|serviva|servivano|occorr\w{1,5}) (?:altre |altra |nessuna )?(?:modific|cambiament|correzion)|\bnon (?:ho|e stato) (?:dovuto |necessario )?(?:cambiato|modificato|modificare|cambiare)\b|"
                    r"\balready\b|\bnothing (?:else )?to (?:do|change|fix)\b|\bno changes? (?:was|were|is|are)? ?needed\b|\bbereits\b|\bschon\b|\bnichts zu (?:tun|andern)\b|\bdeja\b|\brien a (?:faire|changer|modifier)\b|\bya (?:esta|estaba|estan|es|era|aparece|figura)\b|\bnada que (?:hacer|cambiar)\b|\bja (?:esta|estava|estao|e|era|consta)\b|\bnada a (?:fazer|mudar)\b")
_GUARDA = r"(?:trovat|vist|controllat|verificat|lett|guardat|apert|cercat|notat|confermat|constatat|rilett|ricontrollat|osservat)"
# L'ha detto lui che l'ha fatto: allora va bene cosi'.
_L_HO_FATTO = re.compile(rf"\bho (?:(?:gia|appena|anche|solo|subito|ora|adesso) )?(?!{_GUARDA})[^\W\d_]{{2,16}}(?:at[oaie]|ut[oaie]|it[oaie]|ss[oaie]|st[oaie]|tt[oaie]|rs[oaie]|ns[oaie]|lt[oaie])\b|\be'? passat[oa] da\b|\bprima (?:era|c'era|erano|diceva)\b|\b(?:e stat[oa]|sono stat[ie]) (?!gia|{_GUARDA})[^\W\d_]{{3,16}}t[oaie]\b|"
                         r"\bi(?:'ve| have| just|'ve just| have just)? (?:changed|set|marked|updated|moved|corrected|fixed|added|put|saved|switched|replaced|edited)\b|\b(?:was|were|has been|have been) (?:changed|set|marked|updated|moved|corrected|fixed|added|saved|replaced)\b|\bich habe [^.\n]{0,80}(?:geandert|gesetzt|markiert|eingetragen|gespeichert|korrigiert|ersetzt|verschoben)\b|"
                         r"\bj'ai (?:bien )?(?:change|modifie|mis|marque|corrige|enregistre|remplace|deplace)\b|\bhe (?:cambiado|puesto|marcado|corregido|guardado|modificado|actualizado)\b|\b(?:mudei|alterei|marquei|corrigi|guardei|coloquei|atualizei|pus)\b")
_CAMBIATO = re.compile(r"Cambiato «([^»\n]{1,160})» → «([^»\n]{1,160})» in ([^\n,:]{1,200})")


_SEGNO = re.compile(r"\s*(?:\((?:scelt[ao]|selezionat[ao]|spuntat[ao]|apert[ao])\)|\[cursore qui\])\s*\Z")   # lo aggiunge l'elenco: non e' scritto nella riga


def _celle(r) -> list[str]:
    return [_SEGNO.sub("", _SEGNO.sub("", " ".join(str(c or "").split())[:400])) for c in r]


def _c_e(testo: str, parole) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(p[:max(5, len(p) - 2)] if len(p) > 5 else p)}", testo) for p in parole)


def righe(stato: dict) -> list[tuple[str, str, str]]:
    """[(che riga e', com'era, com'e' adesso)]: solo quelle in cui e' cambiata una casella sola, cosi' si sa dire che cosa."""
    fuori = []
    for t in (stato.get("tabelle_viste") or {}).values():
        if t.get("altra_vista"):   # ha scelto un altro mese, un'altra scheda: la riga non e' cambiata, si guarda un'altra cosa
            continue
        for k, dopo in (t.get("adesso") or {}).items():
            prima = (t.get("prima") or {}).get(k)
            if not prima or len(prima) != len(dopo):
                continue
            p, d = _celle(prima), _celle(dopo)
            diverse = [i for i in range(len(p)) if p[i] != d[i]]
            if len(diverse) == 1 and p[diverse[0]] and d[diverse[0]]:
                fuori.append((", ".join(c for i, c in enumerate(d) if c and i != diverse[0])[:90], p[diverse[0]][:80], d[diverse[0]][:80]))
    return fuori[:40]


def _parole_cambiate(stato: dict) -> list[tuple[str, str, str]]:
    """[(il file, com'era, com'e' adesso)] dei cambi riusciti dentro ai file."""
    return [(m[3].strip()[:120], m[1], m[2]) for n, _a, e in stato.get("fatti_pc") or () if n == "pc_file_cambia" for m in _CAMBIATO.finditer(str(e)[:1300])][-8:]


def _parla_di(detto: str, chi: str, prima: str, adesso: str) -> bool:
    """La risposta parla di quella riga, e la dice com'e' adesso."""
    nuove = [p for p in re.findall(r"\w+", liscio(adesso)) if p not in re.findall(r"\w+", liscio(prima)) and (len(p) > 2 or p.isdigit())]
    sue = [p for p in re.findall(r"\w+", liscio(chi)) if len(p) > 3 and not p.isdigit()]
    codice = re.match(r"\W*(\w+)", liscio(chi))
    return bool(nuove) and _c_e(detto, nuove) and (_c_e(detto, sue) or bool(codice and codice[1].isdigit() and re.search(rf"\b{codice[1]}\b", detto)))


def verita(stato: dict, risposta) -> str:
    """La risposta, con in fondo chi l'ha cambiato; o «Fatto: …» al posto della domanda, se chiede il permesso di una cosa gia' fatta. Se non c'e' niente da dire, com'era."""
    if not isinstance(risposta, str) or not risposta.strip() or len(risposta) > 6000 or not (stato.get("tabelle_viste") or stato.get("fatti_pc")):
        return risposta
    detto = " ".join(liscio(risposta).split())
    chiede = azioni_pc.chiede_permesso(risposta)
    if not (chiede or _E_GIA.search(detto)) or _L_HO_FATTO.search(detto):
        return risposta
    for chi, prima, adesso in reversed(righe(stato)):
        if _parla_di(detto, chi, prima, adesso):
            return f"Fatto: «{chi}» adesso è «{adesso}», prima era «{prima}»." if chiede else f"{risposta.rstrip()}\n\nL'ho appena cambiato io: prima era «{prima}», adesso è «{adesso}»."
    for dove, prima, adesso in () if chiede else reversed(_parole_cambiate(stato)):
        if _parla_di(detto, dove, prima, adesso):
            return f"{risposta.rstrip()}\n\nL'ho appena cambiato io: prima era «{prima}», adesso è «{adesso}»."
    return risposta
