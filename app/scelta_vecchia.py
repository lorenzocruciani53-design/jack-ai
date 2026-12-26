"""«Il pirata da 8 anni non gli entra più: cambialo con quello da 10». La pagina si apre su «8 anni», e l'AI preme subito «Usa questa taglia» (26/12/2026).

Provando Jack con un'AI vera, nel sito dei costumi a noleggio: «Cambia taglia», «Usa questa taglia», «Cambia giorno», «Usa questo giorno», e «✓ Obiettivo raggiunto». Non aveva scelto niente: la prenotazione era
quella di prima, con la taglia piccola e il giorno sbagliato. Una scelta ha sempre gia' dentro una voce, e il pulsante parte lo stesso, con quella.
- da_mettere(): prima che parta un pulsante che conferma, le voci che l'utente ha chiesto e che non sono quelle scelte: le mette l'app, che poi preme. Solo quando non c'e' dubbio: fra quelle voci l'utente ne vuole
  una sola (scambi.ruoli), si puo' prendere, e quella di adesso non l'ha chiesta e non l'ha toccata nessuno;
- niente_scelto(): la pagina l'ha aperta con «Cambia…», e conferma senza averci toccato niente. Una volta sola.
Solo regole, niente AI; sta sul server e vale nel browser di Jack e nelle finestre dei programmi."""
from __future__ import annotations

import re

from . import dato_rimasto, elenco_visto, ha_risposto, parole_pc, pc_pagina, scambi

_PREMONO = ("pc_browser_clicca", "pc_clicca_elemento")
_CONFERMA = re.compile(r"(?i)^\W*(?:us(?:a|are)|utilizz\w{1,3}|scegli\w{0,3}|selezion\w{1,3}|prend\w{1,4}|conferm\w{1,4}|salv\w{1,3}|applic\w{1,3}|cambi\w{0,3}|aggiorn\w{1,3}|modific\w{1,3}|spost\w{1,3}|impost\w{1,3}|metti|continua|avanti|prosegu\w{1,3}|procedi|ok|"
                       r"va bene|fatto|invia|manda|registra|use|select|choose|pick|take|confirm|save|apply|change|update|set|continue|next|done|submit|verwend\w{1,3}|w[aä]hl\w{1,3}|auswähl\w{1,3}|übernehm\w{1,3}|bestätig\w{1,3}|speicher\w{1,3}|[aä]nder\w{1,3}|weiter|"
                       r"utilis\w{1,3}|choisi\w{1,3}|valid\w{1,3}|enregistr\w{1,3}|changer|modifi\w{1,3}|usar|elegir|escoger|cambiar|guardar|escolher|mudar|trocar|gravar)\b")
_APRE_PER_CAMBIARE = re.compile(r"(?i)^\W*(?:cambi\w{0,3}|modific\w{1,3}|spost\w{1,3}|sostitu\w{1,4}|change|edit|modify|move|reschedule|switch|[aä]nder\w{1,3}|bearbeit\w{1,3}|verschieb\w{1,3}|umbuch\w{1,3}|changer|modifi\w{1,3}|d[ée]placer|cambiar|mover|mudar|alterar|trocar)\b")
_NON_SI_PRENDE = re.compile(r"(?i)\bspent[oa]\b|\b(?:finit|esaurit|complet|pien|occupat|terminat|indisponibil|non disponibil)\w{0,2}\b|\bsold out\b|\bunavailable\b|\bfull\b|\bbooked\b|\bausverkauft\b|\bbelegt\b|\bvoll\b|\bépuis|\bcomplet\b|\bagotad|\bcompleto\b|\besgotad")
NIENTE_SCELTO = "NON PREMUTO:"
MASSIMO = 4


def _gruppi(stato: dict, nome: str, a: dict, elenco: dict) -> list[tuple]:
    """(numero del menu o 0, come si chiama, la voce di adesso, {le altre che si possono prendere: numero o 0})."""
    fuori, voci, fila = [], elenco_visto.scelte(stato, nome, a), []
    for n, v in [*elenco.items(), (0, ("", "", ""))]:
        if v[0] == "scelta":
            fila.append((n, v))
            continue
        prese = [x for _n, x in fila if x[2] == "scelta" or x[2].startswith("scelta,")]
        if len(prese) == 1 and len(fila) > 1:
            fuori.append((0, "", prese[0][1], {x[1]: k for k, x in fila if x[1] and x is not prese[0] and not _NON_SI_PRENDE.search(f"{x[1]} {x[2]}")}))
        fila = []
        if v[0] == "menu a tendina" and v[1] and v[2] and not dato_rimasto._DI_SERVIZIO.search(v[1]) and not dato_rimasto._DELLA_PAGINA.search(v[1]):
            altre = {x: 0 for x in voci.get(pc_pagina.piano(v[1])) or [] if x and x != v[2] and not _NON_SI_PRENDE.search(x)}
            if altre:
                fuori.append((n, v[1], v[2], altre))
    return fuori


def _bottone(stato: dict, nome: str, a: dict, elenco: dict) -> str:
    """Il pulsante che conferma, se e' quello che sta per premere."""
    if nome not in _PREMONO:
        return ""
    _n, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, False)
    pulito = pc_pagina.nome_pulito(suo or "")
    if tipo != "pulsante" or not _CONFERMA.match(pulito) or _APRE_PER_CAMBIARE.match(pulito) or dato_rimasto._NON_UN_MODULO.search(pulito) or parole_pc.PAGA.search(pulito) or parole_pc.di_ricerca(pulito):
        return ""
    return pulito


def da_mettere(stato: dict, nome: str, a: dict, chiesto) -> list[tuple[str, dict, str, str]]:
    """[(strumento, argomenti, la voce giusta, quella che c'era)] da fare prima di premere. [] = si preme com'e'."""
    if nome not in _PREMONO or not isinstance(chiesto, str) or not chiesto.strip():
        return []
    elenco = elenco_visto._elenco(stato, nome, a)
    if not _bottone(stato, nome, a, elenco):
        return []
    toccati, dove, fuori = stato.get("toccati_pc") or set(), {k: a[k] for k in ("pc", "mano") if a.get(k)}, []
    intatta = nome == "pc_browser_clicca" and (stato.get("pagine_intatte") or {}).get(str(a.get("mano") or 1))
    for n, campo, adesso, altre in _gruppi(stato, nome, a, elenco)[:12]:
        voluti, via = scambi.ruoli(chiesto, [adesso, *altre])
        if len(voluti) != 1 or voluti[0] == adesso or not dato_rimasto._all_ora_giusta(voluti[0], dato_rimasto._piano(chiesto)):
            continue
        # Se quella di adesso l'ha messa Jack in questa pagina, avra' i suoi motivi: si tocca solo se l'utente ha detto che non la vuole.
        if not intatta and adesso not in via and (dato_rimasto._piano(campo) in toccati if campo else dato_rimasto._piano(adesso) in toccati):
            continue
        # Ha detto com'e' adesso («quella da 6»), e qui c'e' 8: non e' la pagina di quella cosa.
        if adesso not in (dette := scambi.nominate(chiesto, [adesso, *altre])) and len(dette) > 1:
            continue
        giusta = voluti[0]
        # «Il corso di Luca da lunedì a mercoledì, e quello di Sara da mercoledì a venerdì»: per uno «mercoledì» e' giusto, e di chi e' questa pagina non si sa
        if len(re.findall(rf"(?<!\w)(?:da|dal|dalla|dalle|from|von|vom|de|du) ?{re.escape(dato_rimasto._piano(adesso))}(?!\w)", dato_rimasto._piano(chiesto))) and re.search(
                rf"(?<!\w)(?:a|al|alla|alle|to|auf|au|para) ?{re.escape(dato_rimasto._piano(adesso))}(?!\w)", dato_rimasto._piano(chiesto)):
            continue
        if campo:
            fuori.append(("pc_browser_scrivi" if nome == "pc_browser_clicca" else "pc_scrivi_testo", {**dove, "numero": n, "nome": campo, "testo": giusta, "sostituisci": True}, giusta, adesso))
        else:
            fuori.append((nome, {**dove, "numero": altre[giusta], "nome": f"scelta: {giusta}"}, giusta, adesso))
    return fuori[:MASSIMO]


def segna(stato: dict, nome: str, a: dict, esito: str) -> None:
    """Dopo un clic nel browser di Jack: la pagina nuova l'ha aperta con «Cambia taglia»?"""
    if nome == "pc_browser_clicca" and "adesso sei su «" in str(esito)[:1200]:
        chi = pc_pagina.nome_pulito(re.sub(r"\s\(di: .*", "", elenco_visto._senza_tipo(a.get("nome"))))
        stato.setdefault("aperta_per_cambiare", {})[str(a.get("mano") or 1)] = chi if _APRE_PER_CAMBIARE.match(chi) else ""


def niente_scelto(stato: dict, nome: str, a: dict) -> str:
    """«Usa questa taglia» in una pagina aperta con «Cambia taglia», e ancora com'era. "" = si preme. Una volta sola per pagina."""
    mano = str(a.get("mano") or 1)
    aperta = (stato.get("aperta_per_cambiare") or {}).get(mano)
    if nome != "pc_browser_clicca" or not aperta or not (stato.get("pagine_intatte") or {}).get(mano):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a)
    bottone, gruppi = _bottone(stato, nome, a, elenco), _gruppi(stato, nome, a, elenco)
    if not bottone or not gruppi or any(v[0] in ha_risposto._CAMPI for v in elenco.values()):   # con dei campi di testo ci pensa ha_risposto.salva_senza_cambiare
        return ""
    stato["aperta_per_cambiare"][mano] = ""
    com_e = "; ".join((f"in «{campo[:40]}» " if campo else "") + f"c'e' ancora «{adesso[:60]}», e si puo' scegliere {dato_rimasto.fila(list(altre)[:8])}" for _n, campo, adesso, altre in gruppi[:3])
    return (f"{NIENTE_SCELTO} questa pagina l'hai aperta con «{aperta[:40]}», e non ci hai ancora scelto niente: «{bottone[:40]}» lascerebbe tutto com'era. {com_e}. Scegli prima quello che ha chiesto l'utente, poi premi «{bottone[:40]}». "
            "Se deve davvero restare cosi', rifai questa stessa chiamata: questa volta parte.")
