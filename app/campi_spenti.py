"""La scheda coi campi grigi: prima la riga dell'elenco, poi «Modifica», poi si scrive.

Provando con un'AI vera (26/12/2026), nelle prenotazioni di un teatro: a sinistra l'elenco, a destra la scheda coi campi spenti, che si accendono solo dopo «Modifica» e si rispengono dopo «Salva». L'AI ha
provato quattro volte a scrivere in un campo grigio, il PC le rispondeva «di solito manca qualcosa: sono vuoti Nome, Telefono…», e lei riempiva il nome. Un'altra volta le ha chiuso la finestra.
- sblocca():    voleva scrivere in un campo spento, e nella finestra c'e' un solo «Modifica» acceso: la riga di cui parla l'utente la sceglie l'app, preme «Modifica» e rifa' il gesto dell'AI. Nessuno di questi
                gesti cambia un dato. Se la riga non si capisce qual e', dice quali possono essere e non tocca niente;
- gia_aperta(): «clicca Modifica», spento perche' la scheda si puo' gia' cambiare: non e' un errore, e la fila di gesti va avanti;
- segna():      la riga che ha scelto l'AI: se quella e' aperta, vale la sua.
Solo regole, in sei lingue. Sta sul server: vale per i programmi e per i siti, con qualunque versione del programma sul PC."""
from __future__ import annotations

import re

from . import elenco_visto, ha_risposto, la_sua_riga, pc_pagina, quello_giusto
from .quale_riga import liscio

_SCRIVONO, _CLICCANO = ("pc_scrivi_testo", "pc_browser_scrivi"), ("pc_clicca_elemento", "pc_browser_clicca")
_NON_ANDATO = ("NON ", "Errore", "FERMATO", "PAUSA", "L'utente NON")
_SI_CAMBIANO, _RIGHE = (*elenco_visto.SI_SCRIVE, "casella", "scelta"), ("riga", "voce di elenco", "voce")
_SPENTO = re.compile(r"«([^«»\n]{1,90})» (?:adesso )?(?:e'|è) spento \(grigio\)")
_VERBO = (r"(?:modific(?:a|are|o)|cambia|sblocca|abilita(?: la)? modifica|edit|modify|change|unlock|enable editing|bearbeiten|[äa]ndern|entsperren|modifier|[ée]diter|d[ée]verrouiller|editar|modificar|"
          r"cambiar|desbloquear|alterar)")
_SBLOCCA = re.compile(rf"(?i)^{_VERBO}(?: (?:(?:la|il|i|le|lo|questa|questo|the|this|cette|esta|este|den|die|das) )?[^\W\d_]{{3,20}})?[ .…]*$|^[^\W\d_]{{3,20}} (?:bearbeiten|[äa]ndern|entsperren)[ .…]*$")
# «Modifica password», «Modifica colonne», «Cambia tutti i prezzi»: fanno un'altra cosa.
_ALTRO = re.compile(r"(?i)passwor|passwort|contrase|senha|mot de|\bpin\b|colonn|column|spalte|coluna|layout|vist[ae]|view|ansicht|tema|theme|lingua|language|sprache|langue|idioma|tutt|\ball\b|alle\b|tous|todos|immagin|image|"
                    r"foto|photo|bild|prezz|price|preis|prix|precio|utente|user|account|profil|impostaz|setting|valuta|currency|anno|year|mese|month|data\b|date\b")


def segna(stato: dict, nome: str, a: dict, esito) -> None:
    """Dopo ogni gesto: la riga che ha scelto lei."""
    if nome not in _CLICCANO or not isinstance(a, dict) or str(esito or "").startswith(_NON_ANDATO):
        return
    chi, prima = elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), stato.get("elenco_prima") or ("", {})
    if prima[0] != chi:
        return
    numero, tipo, suo, _d = elenco_visto._di_chi(prima[1] or {}, a, False)
    if tipo in _RIGHE and not elenco_visto.sta_sopra(stato, nome, a, numero, prima=True):
        stato["riga_scelta"] = (chi, pc_pagina.corto(suo))


def _righe(stato: dict, nome: str, a: dict, elenco: dict) -> dict[int, list[str]]:
    """Le righe della tabella, o dell'elenco: non le voci di una tendina aperta sopra la finestra."""
    righe = {n: quello_giusto._celle(v[1]) for n, v in elenco.items() if v[0] in _RIGHE and v[1] and not elenco_visto.sta_sopra(stato, nome, a, n)}
    tabella = {n: c for n, c in righe.items() if len(c) > 1}
    return tabella if len(tabella) >= 2 else righe


def _aperta(elenco: dict, celle: list[str]) -> bool:
    """Nella scheda c'e' gia' quella riga: le sue caselle stanno nei campi."""
    valori = {liscio(v[2]) for v in elenco.values() if v[0] in elenco_visto.SI_SCRIVE and v[2]}
    sue = [x for x in map(liscio, celle) if len(x) > 1]
    return bool(sue) and sum(x in valori for x in sue) >= min(2, len(sue))


def _tutta_spenta(elenco: dict, spenti: set) -> bool:
    campi = [n for n, v in elenco.items() if v[0] in _SI_CAMBIANO]
    return bool(campi) and sum(n in spenti for n in campi) >= max(1, len(campi) * 0.6)


def _che_sblocca(elenco: dict, spenti: set) -> tuple[int, str]:
    """(numero, nome) dell'unico pulsante acceso che apre la scheda alle modifiche. (0, "") = non c'e', o non si sa quale."""
    suoi = [(n, v[1]) for n, v in elenco.items() if v[0] in ("pulsante", "link") and n not in spenti and _SBLOCCA.match(v[1].strip()) and not _ALTRO.search(v[1])]
    return suoi[0] if len(suoi) == 1 else (0, "")


def gia_aperta(stato: dict, nome: str, a: dict, esito: str) -> str:
    """«Modifica» e' spento perche' la scheda si puo' gia' cambiare. "" = no."""
    m = _SPENTO.search(esito[:700]) if nome in _CLICCANO and isinstance(a, dict) and not a.get("testo") else None
    if not m or not _SBLOCCA.match(m[1].strip()) or _ALTRO.search(m[1]):
        return ""
    elenco, spenti = elenco_visto._elenco(stato, nome, a), elenco_visto.spenti(stato, nome, a)
    campi = [n for n, v in elenco.items() if v[0] in _SI_CAMBIANO]
    if not campi or sum(n not in spenti for n in campi) < max(1, len(campi) * 0.6):
        return ""
    return f"Gia' fatto: «{m[1]}» e' gia' premuto, e i campi della scheda si possono cambiare adesso. Vai avanti: scrivi quello che serve, poi premi il pulsante che salva."


async def sblocca(stato: dict, nome: str, a: dict, esito: str, chiesto, gesto) -> tuple[str, dict | None]:
    """(l'esito da dare all'AI, com'era l'elenco subito prima del gesto rifatto o None). gesto(strumento, dati) = lo stesso gesto di sempre, con gli stessi permessi."""
    if nome not in (*_SCRIVONO, *_CLICCANO) or not isinstance(esito, str) or not isinstance(a, dict) or not esito.startswith(("Errore", "NON ")) or not (m := _SPENTO.search(esito[:700])):
        return esito, None
    if gia := gia_aperta(stato, nome, a, esito):
        return gia, None
    clicca, detto = "pc_browser_clicca" if nome.startswith("pc_browser_") else "pc_clicca_elemento", pc_pagina.corto(m[1])
    elenco, spenti = elenco_visto._elenco(stato, nome, a), elenco_visto.spenti(stato, nome, a)
    if not _tutta_spenta(elenco, spenti):
        return esito, None
    pulsante = _che_sblocca(elenco, spenti)   # (0, "") = nessun «Modifica»: in tanti programmi la scheda si accende scegliendo la riga. Qui si fermava, e la dieta di Matteo Riva non l'ha cambiata nessuno (AI vera, 27/12/2026)
    suoi = [v[1] for v in elenco.values() if v[0] in _SI_CAMBIANO and pc_pagina.corto(v[1]) == detto]
    if not suoi:
        if pulsante[0] and ha_risposto._SALVA.match(m[1].strip()):
            esito += f"\n(Dall'app: «{m[1]}» si accende solo dopo «{pulsante[1]}» e dopo aver cambiato qualcosa: adesso qui non c'e' niente da salvare.)"
        return esito, None
    righe, base = _righe(stato, nome, a, elenco), {k: v for k, v in a.items() if k in ("mano", "pc")}
    chi, scelta, riga = elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), stato.get("riga_scelta") or ("", ""), 0
    if len(righe) >= 2 and not (scelta[0] == chi and any(pc_pagina.corto(elenco[n][1]) == scelta[1] and (_aperta(elenco, c) or len(c) < 2) for n, c in righe.items())):
        sue = (la_sua_riga.quali(righe, chiesto) or [n for n in (la_sua_riga.dalla_descrizione(righe, chiesto),) if n]) if isinstance(chiesto, str) else []
        if len(sue) != 1:
            quali = " Puo' essere: " + "; ".join(f"«{la_sua_riga._bella(righe[n])}»" for n in sue[:6]) + "." if sue else ""
            poi = f"poi «{pulsante[1]}», " if pulsante[0] else ""
            return esito + (f"\n(Dall'app: questa scheda si cambia cosi': prima clicca nell'elenco la riga di cui parla l'utente, {poi}poi scrivi.{quali})" if pulsante[0] or quali else ""), None
        riga = 0 if _aperta(elenco, righe[sue[0]]) else sue[0]
    in_fila, fatto = {"serie": a["serie"]} if a.get("serie") else {}, ""
    if riga:
        sua = la_sua_riga._bella(righe[riga])
        vista = await gesto(clicca, {**base, **in_fila, **({} if in_fila else {"numero": riga}), "nome": elenco[riga][1], "spiegazione": "Scelgo la riga giusta"})
        if vista.startswith(_NON_ANDATO) or la_sua_riga._chiede_una_riga(vista):
            return esito + f"\n(Dall'app: prima clicca «{sua}» nell'elenco, " + (f"poi «{pulsante[1]}», " if pulsante[0] else "") + "poi scrivi.)", None
        stato["riga_scelta"], fatto = (chi, pc_pagina.corto(elenco[riga][1])), f"ho scelto io «{sua}» nell'elenco e "
        elenco, spenti = elenco_visto._elenco(stato, nome, a), elenco_visto.spenti(stato, nome, a)
        pulsante = _che_sblocca(elenco, spenti)
        if not _tutta_spenta(elenco, spenti):   # e' bastata la riga
            pulsante, fatto = (0, ""), f"ho scelto io «{sua}» nell'elenco"
        elif not pulsante[0]:
            return f"{esito}\n(Dall'app: ho scelto «{sua}» nell'elenco, ma i campi sono ancora spenti.)\n\n{vista}", None
    if not pulsante[0] and not fatto:   # la riga e' gia' scelta, e un pulsante che apre la scheda non c'e'
        return esito, None
    if pulsante[0]:
        vista = await gesto(clicca, {**base, **in_fila, **({} if in_fila else {"numero": pulsante[0]}), "nome": pulsante[1], "spiegazione": "Apro la scheda per cambiarla"})
        if vista.startswith(_NON_ANDATO) or la_sua_riga._chiede_una_riga(vista):
            return (vista if vista.startswith(("FERMATO", "PAUSA", "L'utente NON")) else f"{esito}\n(Dall'app: per scrivere qui serve «{pulsante[1]}», ma non e' andato: {vista[:600]})"), None
        fatto += f"ho premuto «{pulsante[1]}»"
    elenco, spenti = dict(elenco_visto._elenco(stato, nome, a)), elenco_visto.spenti(stato, nome, a)
    numero = next((n for n, v in elenco.items() if v[0] in _SI_CAMBIANO and pc_pagina.corto(v[1]) == detto), 0)
    if not numero or numero in spenti:
        return f"{esito}\n(Dall'app: «{suoi[0]}» era spento, quindi {fatto}; {'e' + chr(39) + ' ancora spento' if numero else 'adesso non lo vedo piu' + chr(39)}. Guarda com'e' adesso.)\n\n{vista}", None
    rifatto = await gesto(nome, {**{k: v for k, v in a.items() if k != "numero"}, "nome": elenco[numero][1], **({} if in_fila else {"numero": numero})})
    if rifatto.startswith(("FERMATO", "PAUSA", "L'utente NON")):
        return rifatto, elenco
    return f"{rifatto}\n(Dall'app: «{elenco[numero][1]}» era spento, quindi {fatto}, e ho rifatto il tuo gesto. Adesso i campi si possono cambiare: fai anche gli altri cambi, poi premi il pulsante che salva.)", elenco
