"""«Manca la conferma finale: clicca il pulsante Conferma»: era li' davanti, e l'utente l'aveva chiesto a Jack.

Provando con un'AI vera (26/12/2026): lo spazzacamino da spostare e' sulla pagina di riepilogo, col giorno e i lavori giusti, e la risposta dice all'utente di premere «Conferma». Nel browser di Jack l'utente
non ci mette le mani, e l'appuntamento restava il 14. Lo stesso se dopo «Avanti» si ferma al riepilogo e dice «fatto».
Si guarda quello che ha davanti: il pulsante che ha lasciato all'utente c'e', e non paga e non butta niente. Prima glielo si dice; se riscrive la stessa cosa lo preme l'app, che passa da tutti i controlli di
chi preme e, dove qualcosa parte, dal «si'» dell'utente."""
from __future__ import annotations

import re

from . import azioni_pc, controllo_finale, elenco_visto, ha_risposto, lo_ammette, mai_salvato, parole_pc, pc_pagina

_PREMI = re.compile(r"(?i)\b(?:clicc(?:a|hi|are|aci)|prem(?:i|a|ere|ilo)|schiaccia(?:re)?|tocca(?:re)?|seleziona(?:re)?|(?<!la )conferm(?:a|i|are)|click|press|hit|tap|confirm|select|klicke?n?|drücke?n?|tippe?n?|bestätigen?|cliqu(?:e|ez|er)|"
                    r"appu(?:ie|yez|yer)|confirm(?:e|ez|er|a|ar)|puls(?:a|e|ar)|ha(?:z|ga|cer) clic|presion(?:a|e|ar)|clicar?|carreg(?:a|ue|ar)|pression(?:e|ar))\b[^.!?\n§]{0,60}§")
_MANCA = re.compile(r"(?i)\b(?:manca|resta|rimane|basta|devi|dovrai|puoi|potrai|non resta che|you (?:need|have|can|only need|just need)|nur noch|(?:il )?reste|falta|queda|s[oó] falta)\b[^.!?\n§]{0,60}§")
# «Per mandarne un'altra premi «Invia»», «la prossima volta clicca…»: parla di un altro giorno, non di questo lavoro.
_UN_ALTRA_VOLTA = re.compile(r"(?i)\b(?:in futuro|(?:la )?prossima volta|un['’ ]altr[oa]|altr[ei]|d['’]ora in poi|per (?:annullar|disdir|cambiar|modificar|rifar|cancellar)\w*|next time|another|in future|später|nächstes mal|une? autre|la prochaine fois|otr[oa]|la pr[oó]xima|outr[oa])\b")
_PASSWORD = re.compile(r"(?i)password|passwort|mot de passe|contraseña|senha|\bpin\b|captcha|\botp\b|codice di (?:verifica|sicurezza)")
_CLICCANO = ("pc_browser_clicca", "pc_clicca_elemento", "pc_clicca")
_CAMBIATA = re.compile(r"adesso sei su «")
_GESTO = re.compile(r"clicca «([^«»\n]{1,120})»")


def _davanti(stato: dict) -> tuple[tuple, dict]:
    chi = stato.get("elenco_davanti") or ()
    return (chi, (stato.get("elenchi_pc") or {}).get(chi) or {}) if len(chi) == 3 else ((), {})


def _pulsanti(stato: dict, chi: tuple, elenco: dict) -> list[str]:
    """Quelli che portano avanti il lavoro, uno solo per nome: niente che paga, che butta, o che e' spento."""
    from . import modulo_a_posto   # solo qui: si appoggia a tante altre
    spenti = (stato.get("spenti_pc") or {}).get(chi) or ()
    nomi = [v[1] for n, v in elenco.items() if v[0] == "pulsante" and v[1] and n not in spenti and not v[1].rstrip().endswith("(spento)")]
    return [n for n in dict.fromkeys(nomi) if nomi.count(n) == 1 and (ha_risposto.finale(n) or modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(n))) and not ha_risposto._BUTTA.match(pc_pagina.nome_pulito(n))
            and not parole_pc.PAGA.search(n) and not ha_risposto._NON_UN_MODULO.search(n)]


def lasciato(risposta: str, bottone: str) -> bool:
    """La risposta dice all'utente di premere proprio quello."""
    voluto = pc_pagina.nome_pulito(bottone)
    if len(voluto) < 2:
        return False
    testo = re.sub(rf"(?i)(?<!\w){re.escape(voluto)}(?!\w)", "§", re.sub(r"[*_`]{1,3}", "", risposta[:6000]))
    for frase in re.split(r"(?<=[.!?])\s+|\n", testo):
        if "§" in frase and (_PREMI.search(frase) or _MANCA.search(frase)) and not _UN_ALTRA_VOLTA.search(frase):
            return True
    return False


def _al_riepilogo(stato: dict, elenco: dict, pulsanti: list[str]) -> str:
    """Il pulsante finale della pagina dove l'ha portato «Avanti», se li' non c'e' piu' niente da riempire: il lavoro finisce con quello. "" = non e' cosi'."""
    from . import modulo_a_posto
    finali = [n for n in pulsanti if ha_risposto.finale(n) and not modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(n))]
    if len(finali) != 1 or any(v[0] in ("campo di testo", "area di testo", "menu a tendina", "scelta", "casella") for v in elenco.values()):
        return ""
    for nome, a, esito in reversed([f for f in stato.get("fatti_pc") or () if isinstance(f, (list, tuple)) and len(f) == 3]):
        a, esito = str(a), str(esito)
        if nome not in (*_CLICCANO, "pc_passi"):
            if nome == "pc_browser_apri":
                return ""
            continue
        dove = _CAMBIATA.search(esito[:4000])
        if not dove or re.match(r"\s*(?:Errore|NON )", esito):
            continue
        premuti = _GESTO.findall(esito[:dove.start()]) if nome == "pc_passi" else re.findall(r'"nome": "((?:[^"\\]|\\.){1,120})"', a)
        return finali[0] if premuti and modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(elenco_visto._senza_tipo(premuti[-1]))) else ""
    return ""


def _fatti(stato: dict) -> list[tuple[str, str, str]]:
    return [(str(f[0]), str(f[1]), str(f[2])) for f in stato.get("fatti_pc") or () if isinstance(f, (list, tuple)) and len(f) == 3 and not re.match(r"\s*(?:Errore|NON |FERMATO|PAUSA)", str(f[2]))]


def _ci_ha_lavorato(stato: dict) -> bool:
    """In questa richiesta ha scritto, spuntato o e' andato avanti: «Salva il foglio…», in una finestra solo rimessa sullo schermo, non c'entra (visto nelle prove del 24/12)."""
    return any(n in ("pc_scrivi_testo", "pc_browser_scrivi", "pc_passi", "pc_ognuno") or n in _CLICCANO and re.search(r"ora e' (?:non )?spuntata|adesso sei su «|ho scelto «|ho (?:tolto|messo) la spunta", e[:1500]) for n, _a, e in _fatti(stato))


def _gia_premuto(stato: dict, bottone: str) -> bool:
    """L'ha gia' premuto, e non si sa com'e' andata: premerlo di nuovo sarebbe un doppione."""
    voluto = pc_pagina.piano(pc_pagina.nome_pulito(bottone))
    nome = lambda n: pc_pagina.piano(pc_pagina.nome_pulito(elenco_visto._senza_tipo(n)))  # noqa: E731
    return any(voluto in (map(nome, _GESTO.findall(e)) if n == "pc_passi" else map(nome, re.findall(r'"nome": "((?:[^"\\]|\\.){1,120})"', a))) for n, a, e in _fatti(stato) if n in (*_CLICCANO, "pc_passi"))


def quale(stato: dict, risposta, chiesto) -> str:
    """Il pulsante che sta lasciando all'utente, o che si e' dimenticato in fondo. "" = va bene cosi'."""
    if not stato.get("sul_pc") or stato.get("rifiutato") or stato.get("senza_conferma") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano":
        return ""
    if not isinstance(risposta, str) or not isinstance(chiesto, str) or not mai_salvato._da_salvare(chiesto) or azioni_pc.domanda_vera(risposta):
        return ""
    chi, elenco = _davanti(stato)
    if not elenco or not _ci_ha_lavorato(stato) or any(v[0] in ("campo di testo", "area di testo") and _PASSWORD.search(v[1]) for v in elenco.values()):
        return ""
    pulsanti = _pulsanti(stato, chi, elenco)
    voluto = next((n for n in sorted(pulsanti, key=len, reverse=True) if lasciato(risposta, n)), "")
    if not voluto and (voluto := _al_riepilogo(stato, elenco, pulsanti)) and lo_ammette.ammette(risposta, voluto):
        return ""
    return "" if not voluto or lo_ammette.non_adesso(chiesto, voluto) or mai_salvato._fermato(stato, voluto) or _gia_premuto(stato, voluto) else voluto


def nota(stato: dict, risposta, chiesto) -> str:
    """Prima di rispondere, detto a Jack. "" = va bene."""
    if not (voluto := quale(stato, risposta, chiesto)):
        return ""
    stato["ultimo_clic"] = voluto
    (dove, _pc, mano), corto = _davanti(stato)[0], voluto[:60]
    come = f"pc_browser_clicca con mano = {mano or 1} e nome = «{corto}»" if dove == "browser" else f"pc_clicca_elemento con nome = «{corto}»"
    return (f"«{corto}» e' qui davanti a te e non l'ha premuto nessuno: finche' non lo premi il lavoro non e' fatto, e l'utente non lo puo' premere, perche' l'ha chiesto a te. Premilo adesso ({come}) e rispondi "
            f"con quello che compare. Se manca un dato che sa solo l'utente, chiedigli quello.")


def premilo(stato: dict, risposta, chiesto, gia_detto: bool) -> tuple[str, dict] | None:
    """Gliel'hanno detto e ha risposto lo stesso senza premerlo: lo preme l'app. Quello che prenota o manda solo dove poi il «si'» lo da' l'utente."""
    if not gia_detto or not (voluto := quale(stato, risposta, chiesto) or _ancora_li(stato, chiesto)):
        return None
    if mai_salvato._PARTE.match(voluto) and not parole_pc.MANDA.search(voluto):
        return None
    dove, _pc, mano = _davanti(stato)[0]
    if dove == "browser":
        return "pc_browser_clicca", {"mano": int(mano) if str(mano).isdigit() else 1, "nome": voluto, "spiegazione": "Premo l'ultimo pulsante"}
    return "pc_clicca_elemento", {"nome": voluto, "spiegazione": "Premo l'ultimo pulsante"}


def _ancora_li(stato: dict, chiesto) -> str:
    """Quello di cui si e' gia' parlato, se e' ancora davanti e la risposta adesso non lo nomina piu'."""
    voluto, (chi, elenco) = stato.get("ultimo_clic") or "", _davanti(stato)
    return voluto if voluto and voluto in _pulsanti(stato, chi, elenco) and not mai_salvato._fermato(stato, voluto) and not _gia_premuto(stato, voluto) and not lo_ammette.non_adesso(str(chiesto or ""), voluto) else ""


def verita(stato: dict, risposta, chiesto) -> str:
    """Gliel'hanno detto, e la risposta non dice che manca."""
    voluto = quale(stato, risposta, chiesto)
    return f"Attenzione: «{voluto[:60]}» non l'ho premuto, quindi quello che ho cambiato non è ancora salvato." if voluto and not lasciato(risposta, voluto) else ""
