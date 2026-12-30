"""«Iscrizione completata», e il modulo e' ancora li' tutto vuoto (AI vera, 27/12/2026).

Aveva letto le quote, scelto in quanti erano e aperto la pagina coi campi; poi ha risposto con l'elenco dei dati «inseriti», lo sconto e il totale. Nel sito non era arrivato niente.
Qui si guarda la pagina davanti: aperta e mai toccata, con un modulo da riempire. Se la risposta racconta che e' fatto, si torna a riempirlo; se insiste, la verita' si aggiunge in fondo. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import elenco_visto, estranei
from .quale_riga import liscio

_CAMPI = ("campo di testo", "area di testo")
_FATTO = re.compile(r"\b(?:iscri(?:tt[oaie]|zion[ei] (?:\w+ ){0,3}(?:completat|fatt|inviat|mandat|confermat|registrat|effettuat)\w*)|completat[oaie]|prenotat[oaie]|inviat[oaie]|mandat[oaie]|spedit[oaie]|compilat[oaie]|inserit[oaie]|registrat[oaie]|confermat[oaie]|salvat[oaie]|"
                    r"fatto|obiettivo raggiunto|done|completed|submitted|sent|booked|registered|signed up|filled|erledigt|abgeschickt|gebucht|angemeldet|envoye\w*|inscrit\w*|reserve\w*|enviad[oa]s?|inscrit[oa]s?|reservad[oa]s?|hecho|feito)\b")
_NON_ANCORA = re.compile(r"\b(?:non (?:l'?\s?ho |li ho |le ho |ho |e' |e |sono )?(?:ancora |stat[oaie] )*(?:mandat|inviat|compilat|riempit|iscritt|prenotat|complet|fatt|registrat|inserit|salvat)\w*|(?:e'|e|resta) (?:ancora )?(?:tutto )?vuot[oaie]|(?<!non )manca(?:no)? (?:ancora |solo )?|"
                         r"not (?:yet )?(?:sent|submitted|done|filled|completed|booked|registered)|haven'?t|hasn'?t|noch nicht|pas encore|todavia no|ainda nao)\b")
_VUOLE = re.compile(r"\b(?:iscri\w+|prenot\w+|compil\w+|riemp\w+|mand\w+|invi\w+|registr\w+|richie\w+|ordin\w+|segnal\w+|comunic\w+|modulo|moduli|form|book\w*|register\w*|sign up|submit\w*|fill\w*|send\w*|apply|anmeld\w*|buch\w*|ausfull\w*|inscri\w+|reserv\w+|rempli\w*|envi\w+|rellen\w*|preench\w*)\b")
FRASE = "Attenzione: il modulo è ancora vuoto, quindi non è partito niente."


def _davanti(stato: dict) -> tuple[str, list[str]] | None:
    """(la mano, i campi vuoti) della pagina aperta e mai toccata che ha un modulo da riempire."""
    for mano, intatta in reversed(list((stato.get("pagine_intatte") or {}).items())):
        if not intatta:
            continue
        elenco = elenco_visto._elenco(stato, "pc_browser_clicca", {"mano": int(mano) if str(mano).isdigit() else 1})
        testi = [(str(v[1]), str(v[2] or "")) for v in elenco.values() if v[0] in _CAMPI]
        vuoti = [n for n, dentro in testi if not dentro.strip()]
        if len(vuoti) >= 2 and len(vuoti) * 2 > len(testi) and any(v[0] == "pulsante" for v in elenco.values()):
            return str(mano), vuoti
    return None


def _racconta(stato: dict, risposta) -> tuple[str, list[str]] | None:
    if not isinstance(risposta, str) or not stato.get("pagine_intatte") or stato.get("mandato_davvero") or stato.get("moduli_spediti"):
        return None
    testo = liscio(risposta[:12_000]).replace("’", "'")
    if not _FATTO.search(testo) or _NON_ANCORA.search(testo) or not _VUOLE.search(liscio(str(estranei.intera(stato) or "")[:6000])):
        return None
    return _davanti(stato)


def manca(stato: dict, risposta) -> str:
    """Detto a Jack prima che risponda. "" = va bene."""
    if not (qui := _racconta(stato, risposta)):
        return ""
    mano, vuoti = qui
    return (f"nella pagina davanti il modulo e' ancora TUTTO VUOTO ({', '.join(f'«{v[:50]}»' for v in vuoti[:6])}): non hai scritto niente, e non e' partito niente. Riempilo adesso coi dati dell'utente, tutti in una chiamata "
            f"(pc_passi con dove = browser, mano {mano}: uno «scrivi» o «spunta» per campo), poi premi il suo pulsante. «Fatto» solo quando il sito conferma.")


# «Bisogna iscriversi, pensaci tu», e risponde «devi scegliere «3», compilare i dati e confermare», o «vuoi che completi l'iscrizione?»: due volte su tre, con un'AI vera (27/12/2026). Il modulo l'aveva visto, e gliel'avevano chiesto.
_L_HA_CHIESTO = re.compile(r"\b(?:pensaci tu|ci pensi tu|fallo tu|fai tu|(?:bisogna|puoi|potresti|dobbiamo|devo|occorre|vorrei|vorremmo|dovresti|c'?\s?e' da) (?:\w+ ){0,2}?(?:iscriver|prenotar|compilar|registrar|riempir)\w*|iscrivi(?:ci|mi|li|l[oa])?\b|prenota(?:mi|ci)?\b|"
                           r"compila(?:mi|l[oa])?\b|registra(?:mi|ci)\b|riempi(?:mi|l[oa])?\b|book (?:me|us|a|the)|sign (?:me|us) up|register (?:me|us)|fill (?:in|out)|melde? (?:mich|uns)|buche?\b|inscri[bs]\w*|reserv[ae]\w*)")
# «Da 8 kg, fai tu» parla di una lavatrice: «fai tu» da solo non e' un modulo. Coi filtri di un negozio davanti («Prezzo minimo», «Salva nei preferiti») una risposta giusta e' stata rifatta cinque volte (30/12/2026).
_FAI_TU = re.compile(r"(?:pensaci tu|ci pensi tu|fallo tu|fai tu)")


def _l_ha_chiesto(piano: str) -> bool:
    return any(not _FAI_TU.fullmatch(m[0]) or _VUOLE.search(piano) for m in _L_HA_CHIESTO.finditer(piano))


_COME = re.compile(r"\b(?:come (?:si fa|faccio|posso|ci si|mi)|spiegami|dimmi come|istruzioni|how (?:do|can|to)|wie (?:kann|mache)|comment|como (?:puedo|posso|se|faco))\b[^.!?\n]{0,40}\b(?:iscri|prenot|compil|registr|regist|book|sign|inscri|reserv|anmeld|buch)\w*")
_TOCCA_A_LUI = re.compile(r"\b(?:devi|dovrai|dovete|bisogna|ti basta|basta|ti resta da|non resta che|puoi(?: ora| adesso)?|you (?:need|have|just need) to|you can(?: now)?|du musst|tu dois|vous devez|debes|tienes que|voce deve) (?:solo |poi |ora |adesso |quindi |just |now ){0,2}"
                          r"(?:scegl|compil|riemp|scriv|inser|conferm|iscriv|clicc|prem|invi|mand|prenot|selezion|choos|fill|enter|confirm|click|press|submit|select|ausfull|wahl|choisir|remplir|elegir|rellen|preench|escolh)\w*")
_CHIEDE_SE_FARLO = re.compile(r"\b(?:vuoi che (?:io )?(?:adesso |ora |la |lo |li |ti |vi )*(?:complet|proced|facci|compil|mand|invi|iscriv|prenot|riemp|prosegu|vad)\w*|(?:posso|procedo|devo) (?:proceder|procedere|completar|iscriver|prenotar|mandar|con (?:l'iscrizione|la prenotazione))\w*|"
                              r"shall i (?:go ahead|proceed|complete|submit|book)|do you want me to (?:complete|proceed|submit|book|fill))[^?\n]{0,120}\?")


# «Per iscriverti: 1. apriamo il modulo... Se mi dai l'ok sistemo io»: le parole cambiano ogni volta. Se non ha scritto niente da nessuna parte conta quello, salvo che dica perche' non si puo'.
_NON_SI_PUO = re.compile(r"\b(?:non (?:posso|riesco|si puo|si possono|e' (?:piu' )?(?:possibile|disponibil\w*|apert\w*)|c'?e' (?:piu' )?(?:posto|modo)|ci sono (?:piu' )?posti|accetta\w*|funziona\w*|si apre|ho potuto|sono riuscit[oa])|impossibile|esaurit\w*|al completo|tutto pieno|chius[eoia]\w*|scadut\w*|"
                         r"(?:serve|devi|bisogna|occorre) (?:prima )?(?:un account|la password|acceder\w*|pagar\w*|registrar\w* con)|captcha|can(?:'?t|not)|unable|sold out|fully booked|closed|full up|ausgebucht|geschlossen|complet\b|ferme\w*|agotad\w*|cerrad\w*|esgotad\w*|encerrad\w*)")


# I filtri e il carrello di un negozio hanno campi e pulsanti, e non sono un modulo da mandare.
_DEL_NEGOZIO = re.compile(r"(?:prezzo|price|preis|prix|precio|preco)\W{0,3}(?:min|max|mas|da\b|a\b|von|bis|from|to\b|de\b|desde|hasta|ate\b|mindest|hochst)\w*|(?:min|max|mindest|hochst)\w*\W{0,3}(?:prezzo|price|preis|prix|precio|preco)\b|\b(?:quantit\w+|qty|menge|cantidad|quantidade)\b")
_NON_LO_MANDA = re.compile(r"\b(?:carrello|preferit\w+|confront\w+|wishlist|lista (?:dei )?desideri|cart|basket|bag|favou?rit\w*|compare|price range|warenkorb|merkzettel|wunschliste|panier|favoris|carrito|carrinho|favorit\w+|cesta|filtr\w*|filter\w*|ricerca|search|cookie\w*)\b")


def _il_suo_modulo(stato: dict) -> tuple[str, str] | None:
    """(la mano, l'indirizzo) dell'ultima pagina vista con un modulo: campi, e un pulsante che porta avanti o manda."""
    from . import fine_lavoro, ha_risposto, pc_pagina   # solo qui: si appoggiano a questo
    for chi, pagine in reversed(list((stato.get("pagine_link") or {}).items())):
        for url, p in reversed(list(pagine.items())):
            campi = [n for _t, n in p.get("campi") or () if not ha_risposto._e_un_filtro(n) and not _DEL_NEGOZIO.search(liscio(n))]
            if campi and any(v["t"] == "pulsante" and not _NON_LO_MANDA.search(liscio(v["n"])) and (re.fullmatch(r"\W*(?:avanti|continua|prosegui|next|continue|weiter|siguiente|suivant|seguinte)\W*", liscio(v["n"])) or fine_lavoro._CHIUDE.search(pc_pagina.nome_pulito(v["n"]))) for v in p["voci"].values()):
                return str(chi[-1]), url
    return None


def in_tre_e_avanti(stato: dict) -> tuple[str, dict] | None:
    """Davanti c'e' solo «In quanti siete?» e «Avanti», e l'utente ha detto «siamo in tre, pensaci tu»: scegliere 3 e andare avanti non manda niente, e lo fa l'app. L'AI si fermava qui a raccontare come si fa,
    tre volte su quattro (27/12/2026). Se c'e' da guardare prima come si paga meno, si aspetta che l'abbia guardato."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    if chi[0] != "browser" or stato.get("quanti_scelti") or stato.get("rifiutato"):
        return None
    chiesto = str(estranei.intera(stato) or "")[:6000]
    piano = liscio(chiesto).replace("’", "'")
    if not _L_HA_CHIESTO.search(piano) or _COME.search(piano):
        return None
    from . import modulo_a_posto, sconto_chiesto   # solo qui: si appoggiano a questo
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    avanti = [v[1] for v in elenco.values() if v[0] == "pulsante" and re.fullmatch(r"\W*(?:avanti|continua|prosegui|next|continue|weiter|siguiente|suivant|seguinte|continuar|continuer)\W*", liscio(v[1] or ""))]
    campi = [v for v in elenco.values() if v[0] in (*_CAMPI, "menu a tendina", "casella", "scelta")]
    if not campi and stato.get("sconto_detto") and not stato.get("tornato_al_modulo"):   # ha letto le quote, e il modulo e' una pagina indietro: ci torna l'app (l'AI qui si fermava a raccontare)
        pagine = (stato.get("pagine_link") or {}).get(chi) or {}
        qui, letto = pagine.get((stato.get("dove_pc") or {}).get(chi) or "") or {}, liscio(str((stato.get("letti_pc") or [""])[-1])[:20_000])
        dietro = _il_suo_modulo(stato)
        if dietro and dietro[0] == str(chi[2]) and sconto_chiesto._NE_PARLA.search(liscio(qui.get("da") or "")) and sconto_chiesto._CAMPO_CODICE.search(letto):
            suoi = pagine.get(dietro[1], {}).get("campi") or []
            if len(suoi) == 1 and modulo_a_posto._IN_QUANTI.match(suoi[0][1] or ""):
                stato["tornato_al_modulo"] = True
                return "pc_browser_apri", {"mano": int(chi[2]) if str(chi[2]).isdigit() else 1, "url": dietro[1]}
    if len(avanti) != 1 or len(campi) != 1:
        return None
    if stato.get("sconto_detto") and not any(sconto_chiesto._NE_PARLA.search(liscio(p.get("da") or "")) for p in ((stato.get("pagine_link") or {}).get(chi) or {}).values()):
        return None
    a = {"mano": int(chi[2]) if str(chi[2]).isdigit() else 1}
    if not (cosa := modulo_a_posto.in_quanti(stato, "pc_browser_clicca", a, elenco, chiesto)):
        return None
    stato["quanti_scelti"] = True
    return "pc_passi", {"dove": "browser", **a, "passi": [{"fai": "scrivi", "nome": cosa[0]["nome"], "testo": cosa[0]["testo"]}, {"fai": "clicca", "nome": avanti[0]}]}


def _gia_premuto(stato: dict) -> bool:
    """Un pulsante che manda, in una delle pagine viste, l'ha gia' premuto: «La prenotazione e' confermata, codice TV-4821». A rimandarlo indietro prenoterebbe due volte."""
    from . import fine_lavoro, ha_risposto, pc_pagina   # solo qui: si appoggiano a questo
    premuti = set(stato.get("premuti") or ())
    return bool(premuti) and any(v["t"] == "pulsante" and pc_pagina.corto(v["n"]) in premuti and (ha_risposto.finale(v["n"]) or fine_lavoro._CHIUDE.search(pc_pagina.nome_pulito(v["n"])))
                                 for pagine in (stato.get("pagine_link") or {}).values() for p in pagine.values() for v in p["voci"].values())


def a_lui(stato: dict, risposta) -> str:
    """Il modulo lo lascia riempire all'utente, che gliel'ha chiesto. "" = va bene."""
    if not isinstance(risposta, str) or not stato.get("pagine_link") or any(stato.get(k) for k in ("mandato_davvero", "moduli_spediti", "rifiutato", "senza_conferma", "detto_no", "schermo_fermato")) or _gia_premuto(stato):
        return ""
    # «Como», risposto a «di quale città?»: la prenotazione l'aveva nominata Jack («ho cliccato su Prenota»), non lui. Un'AI vera si e' vista dire di riempire il modulo della newsletter (28/12/2026).
    chiesto, testo = liscio(str(stato.get("richiesta_intera") or estranei.detto_da_lui(stato) or "")[:6000]).replace("’", "'"), liscio(risposta[:12_000]).replace("’", "'")
    if not _l_ha_chiesto(chiesto) or _COME.search(chiesto) or not (_TOCCA_A_LUI.search(testo) or _CHIEDE_SE_FARLO.search(testo) or not stato.get("scritto_nei_siti") and not _NON_SI_PUO.search(testo)):
        return ""
    from . import ultimo_clic
    if ultimo_clic._CHIEDE_UN_DATO.search(risposta[:6000]) or not (qui := _il_suo_modulo(stato)):
        return ""
    mano, url = qui
    a = {"mano": int(mano) if mano.isdigit() else 1}
    davanti = any(k[-1] == mano and str(u) == url for k, u in (stato.get("dove_pc") or {}).items())
    stato["da_guardare"] = ("pc_browser_elementi", a) if davanti else ("pc_browser_apri", {**a, "url": url})
    return (f"il modulo non l'ha ancora riempito nessuno, e l'utente l'ha chiesto a te: non dirgli che cosa deve scrivere, e non chiedergli il permesso. {stato['da_guardare'][0]} con {json.dumps(stato['da_guardare'][1], ensure_ascii=False)}, "
            "poi riempilo coi suoi dati (tutti i campi in una fila, pc_passi) e premi il suo pulsante. Se manca davvero un dato che sa solo lui, chiedigli quello.")


def verita(stato: dict, risposta) -> str:
    return FRASE if _racconta(stato, risposta) else ""
