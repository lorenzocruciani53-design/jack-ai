"""«Seleziona prima una riga dell'elenco.»: il comando non e' partito, e scegliere la riga dopo non lo fa partire da solo (26/12/2026).

Provando Jack con un'AI vera: «Riconsegna gomme…», e il programma vuole una riga scelta. L'AI l'ha scelta, ha premuto Invio, non e' cambiato niente, e ha scritto «Fatto: la riconsegna e' segnata».
Il comando, dopo la scelta, non l'aveva piu' premuto. E prima l'aveva cercato quattro volte: stava in un menu chiuso, e la strada gliel'aveva detta l'app.

- strada(): «Riconsegna gomme...» sta nel menu «Deposito», che adesso e' chiuso: si va li' subito;
- vuole():  «Seleziona prima un condomino.»: comunque si chiami, quello che si sceglie e' una riga; «scegli prima una data» no, quella e' una casella (26/12/2026);
- segna():  il comando rifiutato resta a mente; appena la riga e' scelta, la chiamata pronta per ripremerlo;
- manca():  «fatto», e quel comando da allora non l'ha premuto nessuno (fine_lavoro.py).

Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import elenco_visto, menu, pc_pagina

VOLTE = 3   # quante volte si ripete «adesso premi»
_S = re.IGNORECASE
_NOTA = re.compile(r"\((?:CONTROLLO: |[^()\n]{0,40}la pagina avvisa: )[^\n]{0,900}")
_TRA_VIRGOLETTE = re.compile(r"«([^«»\n]{6,300})»")
_SCEGLIERE = r"(?:selezion|scegl|evidenzi|select|choose|pick\b|highlight|w[äa]hl|ausw[äa]hl|markier|s[ée]lectionn|choisi|seleccion|elij|escoj|selecion|escolh)"
_UNA = (r"(?:prima|almeno|un[ao]?\b|un'|la\b|il\b|first|at least|an?\b|one\b|the\b|zuerst|zun[äa]chst|mindestens|eine?n?\b|d'abord|au moins|une?\b|primero|al menos|una?\b|primeiro|pelo menos|uma?\b)")
_COSA = (r"(?:rig[ah]|voc[ei]|element|record|client|articol|prodott|document|fattur|ordin|soci|contatt|event|appuntament|pratic|nom[ei]\b|persona|allievo|scheda|file|elenco|lista|tabella|griglia|"
         r"rows?\b|items?\b|lines?\b|entr(?:y|ies)|customers?|records?|contacts?|from the list|list\b|zeile|eintrag|datensatz|kunde|liste|ligne|[ée]l[ée]ment|enregistrement|fila|elemento|registro|linha|item\b)")
_VUOLE = re.compile(rf"\b{_SCEGLIERE}\w{{0,12}}\b[^.!?\n]{{0,30}}?\b{_UNA}[^.!?\n]{{0,40}}?\b{_COSA}|\b(?:prima|first|zuerst|d'abord|primero|primeiro)\b[^.!?\n]{{0,30}}?\b{_SCEGLIERE}|"
                    rf"\b(?:ness?un\w{{0,2}}|non (?:hai|è stat\w|e' stat\w|c'è|c'e')|no\b|nothing|none|kein\w{{0,2}}|aucun\w{{0,2}}|ning[úu]n\w{{0,2}}|nenhum\w{{0,2}}|nada)[^.!?\n]{{0,40}}?\b(?:selezionat|scelt|evidenziat|selected|chosen|ausgew[äa]hlt|markiert|s[ée]lectionn[ée]|"
                    r"choisi|seleccionad|elegid|selecionad|escolhid)", _S)
_PRIMA = r"(?:prima|first|zuerst|zun[äa]chst|d['’]abord|primero|primeiro|antes)"
_ARTICOLO = r"(?:almeno |at least |un[oa]?\b|un['’]|il\b|la\b|lo\b|l['’]|an?\b|the\b|one\b|eine?n?\b|de[nrsm]\b|das\b|die\b|une?\b|le\b|el\b|uma?\b|o\b|a\b)"
_SCEGLI_PRIMA = re.compile(rf"\b{_SCEGLIERE}\w{{0,12}}(?: (?:sie|vous|usted))? {_PRIMA} (?P<che>{_ARTICOLO}[^.!?\n]{{2,50}})|\b{_PRIMA}(?: [^\W\d_]{{2,12}}){{0,3}} {_SCEGLIERE}\w{{0,12}} (?P<che2>{_ARTICOLO}[^.!?\n]{{2,50}})|"
                           rf"\b{_SCEGLIERE}\w{{0,12}} (?P<che3>{_ARTICOLO}[^.!?\n]{{2,40}}?) {_PRIMA}\b", _S)
# Quello che si sceglie in una casella, in un menu a tendina o in una finestra dei file: non e' una riga.
_NON_UNA_RIGA = re.compile(r"\b(?:dat[ae]|giorn\w+|mes[ei]|ann[oi]|or[ae]|orari\w?|period[oi]|file|cartell[ae]|percors[oi]|destinazion[ei]|stampant[ei]|color[ei]|format[oi]|tip[oi]|categori[ae]|opzion[ei]|motiv[oi]|causal[ei]|metod[oi]|modalit\w+|lingu[ae]|paes[ei]|"
                           r"quantit\w+|tagli[ae]|misur[ae]|immagin[ei]|foto|programm[ai]|unit\w+|dispositiv[oi]|test[oi]|parol[ae]|cell[ae]|pagin[ae]|area|date|day|month|year|time|folder|path|printer|colou?r|type|category|option|reason|method|language|country|"
                           r"image|photo|text|cell|device|datum|tag|monat|jahr|uhrzeit|ordner|pfad|drucker|farbe|jour|mois|ann[ée]e|heure|dossier|imprimante|couleur|fecha|d[ií]a|hora|carpeta|impresora|pasta|impressora|data)\b", _S)
_CASELLE = re.compile(r"(?m)^\d{1,4}\. (?:campo di testo|area di testo|menu a tendina|casella|scelta|cursore): ([^\n(«]{2,60})")
_SCELTA = re.compile(r"» (?:adesso|ora) e' (?:scelt|spuntat|selezionat)[ao]")
_CLIC = ("pc_clicca_elemento", "pc_browser_clicca")
_NON_ANDATO = ("NON ", "Errore", "FERMATO", "PAUSA", "L'utente NON")


def vuole(detto, elenco="") -> bool:
    """Il programma vuole che prima si scelga una riga dell'elenco. elenco: che cosa c'e' nella finestra; «scegli prima un mese», col menu a tendina «Mese», non parla di una riga."""
    detto = " ".join(str(detto or "").split())[:400]
    if m := _SCEGLI_PRIMA.search(detto):
        che = m["che"] or m["che2"] or m["che3"] or ""
        nomi = {p[:5] for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(che))[:2]}
        return not _NON_UNA_RIGA.search(che) and not any(nomi & {p[:5] for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(c))} for c in _CASELLE.findall(str(elenco or "")[-60_000:]))
    return bool(_VUOLE.search(detto))


def _nome(x) -> str:
    return re.sub(r"[ .…]+$", "", pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(x))))


def _menu_chiusi(stato: dict) -> dict[str, str]:
    """«riconsegna gomme» -> «Deposito > Riconsegna gomme...», dall'elenco dei menu che l'app ha dato la prima volta che ha guardato questo programma."""
    qui = str((stato.get("titoli_pc") or [""])[-1])
    for testo in reversed(stato.get("letti_pc") or []):
        if not isinstance(testo, str) or (i := testo.rfind(menu.I_SUOI_MENU)) < 0:
            continue
        titolo = re.findall(r"inestra «([^»\n]{1,200})»", testo[:i][-200_000:])
        if qui and titolo and pc_pagina.piano(titolo[-1]) != pc_pagina.piano(qui):
            continue
        voci: dict[str, str] = {}
        for riga in testo[i:i + 4000].splitlines()[1:]:
            dove, due, nomi = riga.partition(": ")
            if not riga.startswith("- ") or not due:
                break
            for v in nomi.split(", "):
                v = v.removesuffix(" (adesso spento)")
                voci[_nome(v)] = "" if _nome(v) in voci else f"{dove[2:]} > {v}"   # in due menu: quale dei due lo sa solo lei
        return voci
    return {}


def strada(stato: dict, nome: str, a: dict) -> dict:
    """Il comando di un menu chiuso, detto senza il suo menu: con tutta la strada si preme subito."""
    if nome != "pc_clicca_elemento" or not isinstance(a, dict) or any(a.get(k) for k in ("numero", "testo", "voce", "x", "doppio")) or isinstance(a.get("acceso"), bool):
        return a
    voluto, elenco = _nome(a.get("nome")), elenco_visto._elenco(stato, nome, a)
    if len(voluto) < 4 or not elenco or menu.strada(a.get("nome")) or any(_nome(v[1]) == voluto for v in elenco.values()):
        return a
    via = _menu_chiusi(stato).get(voluto)
    return {**a, "nome": via} if via else a


def _chiamata(resta: dict) -> str:
    if resta["pagina"]:
        return "pc_browser_clicca " + json.dumps({"mano": resta["mano"], "nome": resta["comando"]}, ensure_ascii=False)
    return "pc_clicca_elemento " + json.dumps({"nome": resta["comando"]}, ensure_ascii=False)


def segna(stato: dict, nome: str, a: dict, esito: str) -> str:
    """Dopo ogni gesto. Ritorna quello che c'e' da dire all'AI, "" = niente."""
    if not isinstance(a, dict) or not isinstance(esito, str) or esito.startswith(_NON_ANDATO):
        return ""
    resta, note = stato.get("prima_la_riga"), " ".join(_NOTA.findall(esito[:6000]))
    comando = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))) if nome in _CLIC and not a.get("testo") else ""
    pezzi = menu.strada(comando) or [comando]
    if comando and (detto := next((d for d in _TRA_VIRGOLETTE.findall(note) if vuole(d, esito) and _nome(d) != _nome(pezzi[-1])), "")):
        intera = comando if len(pezzi) > 1 else _menu_chiusi(stato).get(_nome(comando)) or (f"{stato['menu_aperto']} > {comando}" if stato.get("menu_aperto") and _era_nel_menu(stato, a) else comando)
        resta = stato["prima_la_riga"] = {"comando": intera, "nome": _nome(pezzi[-1]), "detto": " ".join(detto.split())[:160], "pagina": nome == "pc_browser_clicca", "mano": a.get("mano") or 1, "volte": 0}
        return (f"\n(«{pezzi[-1]}» NON E' PARTITO: prima vuole la riga scelta. Scegli quella di cui parla l'utente, poi premilo di nuovo: {_chiamata(resta)}. Scegliere la riga, da solo, non registra niente.)")
    if comando:
        stato["menu_aperto"] = comando if "voce di menu:" in esito and not _era_nel_menu(stato, a) else ""
    if not resta:
        return ""
    if comando and _nome(pezzi[-1]) == resta["nome"]:   # ripremuto, e stavolta non si e' lamentato
        stato.pop("prima_la_riga", None)
        return ""
    if (_SCELTA.search(note) or resta.get("scelta") and "non e' cambiato niente" in note) and resta["volte"] < VOLTE:
        resta.update(volte=resta["volte"] + 1, scelta=True)
        return f"\nADESSO PREMI DI NUOVO «{resta['comando']}»: {_chiamata(resta)}. Prima aveva risposto «{resta['detto']}», e finche' non lo premi non e' registrato niente."
    return ""


def _era_nel_menu(stato: dict, a: dict) -> bool:
    """Quello che ha appena cliccato era una voce di un menu aperto."""
    prima = (stato.get("elenco_prima") or (None, {}))[1]
    return isinstance(prima, dict) and elenco_visto._di_chi(prima, a, False)[1] == "voce di menu"


def rimasto(stato: dict) -> tuple[str, str] | None:
    """(il comando mai partito, che cosa ha risposto il programma)."""
    resta = stato.get("prima_la_riga")
    return (resta["comando"], resta["detto"]) if resta else None


def manca(stato: dict) -> str:
    """Quello che si dice a Jack quando sta per rispondere, e il comando non e' mai partito."""
    if not (resta := stato.get("prima_la_riga")):
        return ""
    return (f"«{resta['comando']}» l'hai premuto, ma il programma ha risposto «{resta['detto']}», e da allora non l'hai piu' premuto: non e' registrato NIENTE. "
            + ("La riga adesso e' scelta. " if resta.get("scelta") else "Scegli la riga di cui parla l'utente. ") + f"Premilo di nuovo ({_chiamata(resta)}), leggi che cosa chiede e finisci il lavoro.")
