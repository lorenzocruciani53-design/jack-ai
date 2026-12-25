"""Che cosa hanno risposto la pagina o il programma al pulsante finale (25/12/2026).

Provando Jack con un'AI vera: «Invia la richiesta», e la pagina diceva «La richiesta non è stata inviata. Correggi e premi di nuovo», con sotto ogni campo che cosa non andava (il codice
utenza vuole otto cifre). Jack scriveva «MANDATO», l'AI non vedeva il perche', e all'utente arrivava «richiesta completata con successo». Lo stesso in un programma: «I metri cubi si
scrivono solo in cifre», e la risposta era «letture inserite e salvate».
Qui, senza AI e in qualunque lingua:
- le righe che nella pagina prima del clic non c'erano sono la sua risposta, e si danno tutte;
- «non è stata inviata» non e' «inviata»;
- il modulo e' ancora li' coi suoi dati e nessuno dice che e' partito: non lo si da' per fatto;
- un modulo riempito e mai salvato non si lascia: prima si preme il suo pulsante.
Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import elenco_visto, pc_pagina

_NEGA = re.compile(r"(?i)\b(?:non|nessun\w?|no|not|never|cannot|nicht|kein\w{0,2}|nie|ne|pas|sin|n[aã]o|nunca|jamais|senza|impossibile|unable|failed|errore|error|fehler)\b|n['’]t\b|\bn['’]")
_ACCETTATO = re.compile(r"(?i)\b(?:salvat|registrat|inviat|confermat|completat|ricevut|aggiunt|prenotat|spedit|inserit|aggiornat|modificat|grazie|a buon fine|riuscit|success|saved|sent|thank|received|confirmed|added|submitted|registered|"
                        r"booked|updated|completed|gespeichert|gesendet|danke|erhalten|erfolgreich|guardad|enviad|gracias|recibid|enregistr|envoy|merci|reçu|salv[ao]\b|obrigad|recebid)")
_SI_LAMENTA = re.compile(r"(?i)obbligator|\bmancant|\bmanca(?:no)?\b|non (?:è |e' |sono )?(?:valid|corrett|riconosciut|trovat)|\berrore\b|\berrat[oaie]\b|dev(?:e|ono) (?:essere|avere|contenere|cominciare|iniziare)|"
                         r"\bdevi (?:inserire|scegliere|selezionare|compilare|accettare|scrivere)|\bcorregg|\bcontrolla (?:i|il|la|le|lo|che|di)\b|\briprova\b|\brequired\b|\bmissing\b|\binvalid\b|must (?:be|have|contain)|"
                         r"please (?:enter|select|fill|choose|accept|correct|check)|\berror\b|pflichtfeld|ungültig|\bfehlt\b|obligatori|inv[aá]lid|obligatoire|manquant|obrigat[oó]ri|corrig|korrigier")
_CHIEDE_PRIMA = re.compile(r"(?i)^\W*(?:selezion(?:a|are|ate|i)|inserisc[ia]\w*|inserire|scegli\w*|compila\w*|indica(?:re)?|specifica(?:re)?|completa(?:re)? (?:il|la|i|le|tutt\w)|bisogna|occorre|prima (?:devi|bisogna|di)|nessun\w* .{1,40}selezionat\w*|"
                           r"please|select|enter|choose|fill|specify|you (?:must|need)|no .{1,40} selected|bitte|wählen|veuillez|sélectionnez|choisissez|seleccion\w+|elija|introduzca|selecione|escolha|informe)\b")
_FINALE = re.compile(r"(?i)^(?:prenot|conferm|invi|mand|registr|salv|iscriv|ordin|richied|aggiung|procedi|inseris|aggiorn|applica|book|reserv|confirm|submit|send|save|register|sign up|order|request|add|update|apply|envi|"
                     r"guard|solicit|pedir|réserv|envoy|enregistr|valid|buch|bestät|absend|send|speicher|bestell|reservier)")
_CERCA = re.compile(r"(?i)^(?:cerca|trova|vai|filtra|search|find|go|filter|suchen|finden|buscar|rechercher|chercher|pesquisar)\b")
_CAMPI = ("campo di testo", "area di testo")
_SI_SCEGLIE = ("casella", "scelta", "menu a tendina")
_NON_ANDATA = ("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO", "L'utente NON")
_AVVISA = re.compile(r"la pagina avvisa: ((?:«[^«»\n]{1,400}»(?:, )?)+)")
_MASSIMO = 900   # lettere delle righe nuove che si danno a Jack


_GIA = re.compile(r"(?i)\b(?:gi[aà]|already|bereits|schon|d[eé]j[aà]|j[aá])\b")   # «questo codice è già registrato»: non l'ha preso
_NON_UN_MODULO = re.compile(r"(?i)carrello|\bcart\b|basket|warenkorb|panier|carrito|cesta|carrinho|newsletter|iscriviti|subscribe")   # il negozio e l'iscrizione alle offerte non sono il lavoro lasciato a meta'


def _frase(testo: str, dove: int) -> str:
    """Le parole di quella frase prima di «dove»."""
    return re.split(r"[.!?;:\n«»]", testo[max(0, dove - 60):dove])[-1]


def accettato(testo) -> bool:
    """«Richiesta inviata», «saved»: si'. «Non è stata inviata», «was not sent»: no."""
    t = str(testo or "")[:4000]
    return any(not _NEGA.search(p) and not _GIA.search(p) for p in (_frase(t, m.start()) for m in _ACCETTATO.finditer(t)))


def si_lamenta(testo) -> bool:
    t = str(testo or "")[:4000]
    return bool(_SI_LAMENTA.search(t) or _CHIEDE_PRIMA.match(t)) or any(_NEGA.search(p) or _GIA.search(p) for p in (_frase(t, m.start()) for m in _ACCETTATO.finditer(t)))


def finale(nome) -> bool:
    """Il pulsante che manda via il lavoro: «Invia la richiesta», «Salva», «Registra lettura»."""
    n = pc_pagina.nome_pulito(str(nome or ""))
    return bool(_FINALE.search(n)) and not _CERCA.match(n)


def righe(testo) -> list[str]:
    """Le righe di una pagina letta con pc_browser_leggi, senza la prima (di che pagina si tratta)."""
    return [r for r in (" ".join(x.split()) for x in str(testo or "").split("\n")[1:]) if r]


def _pieni(elenco: dict) -> dict:
    return {v[1]: v[2] for v in elenco.values() if v[0] in _CAMPI and v[1] and v[2]}


def _ancora_li(bottone: str, prima: dict, dopo: dict) -> int:
    """Quanti campi di testo pieni ci sono ancora, con lo stesso pulsante sotto. 0 = il modulo se n'e' andato, o si e' svuotato."""
    voluto = pc_pagina.corto(bottone)
    if not any(v[0] in ("pulsante", "link") and pc_pagina.corto(v[1]) == voluto for v in dopo.values()):
        return 0
    p, d = _pieni(prima), _pieni(dopo)
    return sum(1 for n, v in p.items() if d.get(n) == v)


def della_pagina(bottone: str, esito: str, prima: list[str], dopo: list[str], elenco_prima: dict, elenco_dopo: dict) -> tuple[str, list[str]]:
    """("no" | "forse" | "", le parole della pagina). "" = niente da dire: e' andata, o non e' un modulo."""
    avvisi, c_era = [a for m in _AVVISA.finditer(esito) for a in re.findall(r"«([^«»\n]{1,400})»", m[1])], set(prima)
    nuove = [r for r in dopo if r not in c_era and len(r) > 2]
    restano = _ancora_li(bottone, elenco_prima, elenco_dopo)
    dette = [*(a for a in avvisi if not any(a[:40] in r for r in nuove)), *nuove]
    lamenti = [r for r in dette if si_lamenta(r)]
    if any(accettato(r) for r in dette) and not (restano and lamenti):
        return "", []
    if lamenti and (restano or not nuove or len(lamenti) * 2 >= len(nuove)):
        return "no", dette
    if restano and (vecchi := [r for r in dopo if len(r) < 200 and any(_NEGA.search(_frase(r, m.start())) for m in _ACCETTATO.finditer(r))]):
        return "no", vecchi   # premuto un'altra volta senza correggere: la pagina dice ancora la stessa cosa
    return ("forse", dette) if restano >= 2 else ("", [])


def _taglia(dette: list[str]) -> str:
    fuori, quanto = [], 0
    for r in dict.fromkeys(dette):
        if quanto > _MASSIMO:
            break
        fuori.append(f"· {r[:300]}")
        quanto += len(r[:300])
    return "\n".join(fuori)


def racconta(come: str, bottone: str, dette: list[str], esito: str) -> str:
    """Quello che ha risposto la pagina, davanti a tutto il resto."""
    if come == "no":
        return (f"NON ACCETTATO: hai premuto «{bottone[:60]}», ma la pagina non l'ha preso. Dice:\n{_taglia(dette)}\nCorreggi i campi di cui parla (tutti insieme: pc_passi con dove = browser, uno «scrivi» per campo, con "
                f"«sostituisci») e premi di nuovo «{bottone[:60]}». Finche' non c'e' una conferma non e' fatto: non dirlo.\n{esito}")
    return (f"PREMUTO «{bottone[:60]}», MA NON SI VEDE UNA CONFERMA: il modulo e' ancora li', coi campi pieni." + (f" Nella pagina adesso c'e' scritto:\n{_taglia(dette)}" if dette else " Nella pagina non e' cambiato niente.")
            + f"\nGuarda che cosa manca (pc_browser_leggi) prima di dire che e' fatto; se non c'e' una conferma, dillo.\n{esito}")


# ---- nei programmi del computer

def _uguali(prima: dict, dopo: dict) -> bool:
    """Righe, campi e caselle sono rimasti com'erano (il cursore non conta)."""
    cose = lambda e: [(v[0], v[1], v[2]) for v in e.values() if v[0] != "pulsante"]  # noqa: E731
    return bool(prima) and cose(prima) == cose(dopo)


def _risposte(esito: str) -> list[str]:
    nota = " ".join(re.findall(r"\(CONTROLLO: ([^\n]{0,900}?)\.\)", esito))
    return re.findall(r"«([^«»\n]{3,400})»", nota.partition("il programma ha risposto ")[2].partition(". Aveva solo «")[0])


def del_programma(stato: dict, nome: str, a: dict, esito: str) -> str:
    """Quello che ha risposto un programma a «Registra»: se non l'ha preso lo si dice subito, con le sue parole. Ritorna l'esito, con la nota in cima quando serve."""
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if nome != "pc_clicca_elemento" or esito.startswith(_NON_ANDATA) or not finale(bottone) or not (dette := _risposte(esito)) or any(accettato(d) for d in dette):
        return esito
    chi, prima = stato.get("elenco_prima") or (None, {})
    dopo = (stato.get("elenchi_pc") or {}).get(chi) or {}
    if not (any(si_lamenta(d) for d in dette) or _uguali(prima, dopo)):
        return esito
    parole = " ".join(dette)[:300]
    stato["rifiutato"] = (bottone, parole[:160])
    vuoti = [v[1] for v in dopo.values() if v[0] in elenco_visto.SI_SCRIVE and v[1] and not v[2]]
    parlati = [c for c in vuoti if (pp := re.findall(r"\w{3,}", pc_pagina.piano(c))) and all(re.search(rf"\b{p[:max(3, len(p) - 1)]}", pc_pagina.piano(parole)) for p in pp)] or (vuoti if len(vuoti) == 1 else [])
    if parlati and (come := elenco_visto.si_riempie(stato, nome, a, parlati)):
        parole_sue = f" E' ancora vuoto «{'», «'.join(parlati[:3])}», e si riempie li', non cliccando altrove: {come}."
    else:
        parole_sue = ""
    return (f"NON ACCETTATO: hai premuto «{bottone[:60]}», ma il programma ha risposto «{parole}», e nella finestra non e' stato registrato niente.{parole_sue} Correggi quello che chiede e premi di nuovo «{bottone[:60]}»: finche' non "
            f"lo accetta non e' salvato, e non dirlo.\n{esito}")


# ---- un modulo riempito e mai salvato

NON_VIA = "NON HO CAMBIATO PAGINA: prima salva."


def _bottone_finale(elenco: dict) -> str:
    return next((v[1] for v in elenco.values() if v[0] == "pulsante" and finale(v[1]) and not _NON_UN_MODULO.search(v[1])), "")


def _e_un_filtro(nome: str) -> bool:
    from . import dato_rimasto, parole_pc   # solo qui: il primo passa da fine_lavoro, che usa questo
    return parole_pc.di_ricerca(nome) or bool(dato_rimasto._DI_SERVIZIO.search(nome) or dato_rimasto._DELLA_PAGINA.search(nome))


def segna_modulo(stato: dict, nome: str, a: dict, esito: str) -> None:
    """Dopo ogni gesto nel browser di Jack: che cosa ha messo in un modulo, finche' non lo manda."""
    if not nome.startswith("pc_browser_") or esito.startswith(_NON_ANDATA):
        return
    tutti, mano = stato.setdefault("moduli_a_meta", {}), str(a.get("mano") or 1)
    if nome in ("pc_browser_apri", "pc_browser_chiudi") or "adesso sei su «" in esito[:1200]:
        tutti.pop(mano, None)
        return
    elenco = elenco_visto._elenco(stato, nome, a)
    _n, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, nome == "pc_browser_scrivi")
    if nome == "pc_browser_clicca" and finale(a.get("nome")) or a.get("invio"):
        tutti.pop(mano, None)
    elif (nome == "pc_browser_scrivi" and tipo in (*_CAMPI, "menu a tendina") or nome == "pc_browser_clicca" and tipo in _SI_SCEGLIE) and suo and not _e_un_filtro(suo) and (bottone := _bottone_finale(elenco)):
        messo = str(a.get("testo") or "")[:60] or ("la scelta" if tipo == "scelta" else "la spunta")
        tutti.setdefault(mano, {"bottone": bottone, "messi": {}})["messi"][suo] = messo


def lascia_il_modulo(stato: dict, nome: str, a: dict) -> str:
    """Sta per aprire un'altra pagina con un modulo riempito e non salvato davanti (25/12/2026: la data nuova dei fiori scelta e persa, e detto fatto). "" = puo' andare. Una volta sola."""
    mano = str(a.get("mano") or 1)
    modulo = (stato.get("moduli_a_meta") or {}).get(mano)
    if not modulo or nome not in ("pc_browser_apri", "pc_browser_clicca"):
        return ""
    if nome == "pc_browser_clicca":
        elenco = elenco_visto._elenco(stato, nome, a)
        tipo = elenco_visto._di_chi(elenco, a, False)[1]
        if tipo not in ("link", "") or finale(a.get("nome")) or not str(a.get("nome") or "").strip():
            return ""
    stato["moduli_a_meta"].pop(mano, None)   # la seconda volta va: l'ha voluto lui
    messi = ", ".join(f"«{v}» in «{n[:50]}»" for n, v in list(modulo["messi"].items())[-6:] if n)
    return (f"{NON_VIA} In questa pagina hai messo {messi or 'dei dati'}, e «{modulo['bottone'][:60]}» non l'hai premuto: andando via si perde tutto. Premi prima «{modulo['bottone'][:60]}»; se invece quello che hai "
            "messo non serve piu', rifai questa stessa chiamata: questa volta parte.")
