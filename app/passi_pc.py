"""Piu' gesti di fila in una chiamata sola: un modulo, un menu e la sua voce, cerca e apri (23/12/2026).

Prima ogni gesto era un giro dell'AI: compilare otto campi voleva dire otto risposte da aspettare (e da pagare), con dentro ogni
volta tutto l'elenco dei pulsanti. Adesso Jack dice i gesti che sa gia' di dover fare e il PC li fa uno dietro l'altro. Non e' un modo
per correre alla cieca: ogni gesto passa dagli stessi permessi e dallo stesso controllo di quando e' da solo, e al primo che non
riesce, che non cambia niente o dove non si vede quello che ci si aspettava ci si ferma, e Jack sa quali ha fatto e quali no.

Quello che manda qualcosa a qualcuno qui dentro non parte mai: li' l'utente conferma, e il controllo prima dell'invio deve poter
leggere la finestra com'e' in quel momento.
"""
from __future__ import annotations

import json
import re
import secrets

from . import apre_e_sceglie, durate, elenco_visto, estranei, fine_lavoro, pc_pagina, ragionamento, strumento_giusto

NOME = "pc_passi"
MASSIMO = 20
FERMO = "FERMO AL GESTO"
_GESTI = {
    # che cosa fa: (nel browser di Jack, sullo schermo)
    "apri": ("pc_browser_apri", "pc_apri"),
    "clicca": ("pc_browser_clicca", "pc_clicca_elemento"),
    "scrivi": ("pc_browser_scrivi", "pc_scrivi_testo"),
    "tasti": ("pc_browser_tasti", "pc_premi_tasti"),
    "scorri": ("pc_browser_scorri", "pc_scorri"),
    "aspetta": ("pc_browser_aspetta", "pc_aspetta"),
    "trascina": ("", "pc_trascina"),
}
_ALTRI_NOMI = {"click": "clicca", "premi": "tasti", "tasto": "tasti", "type": "scrivi", "digita": "scrivi", "riempi": "scrivi",
               "vai": "apri", "naviga": "apri", "attendi": "aspetta", "scroll": "scorri",
               "disegna": "trascina", "drag": "trascina", "draw": "trascina", "linea": "trascina"}
# «cambia_testo» nel campo Note, col testo intero nuovo: e' scrivere al posto di quello che c'e'. Prima si buttava via tutta la fila (25/12/2026, con un'AI vera).
_RISCRIVE = {"cambia_testo", "cambia testo", "modifica_testo", "modifica testo", "modifica", "cambia", "sostituisci", "aggiorna", "correggi", "riscrivi", "edit", "replace", "change", "update", "set", "set_value", "fill", "clear_and_type"}
# «Scegli Sabaudia in Citta'» e' una tendina. «Scegli Azienda», «spunta la newsletter», senza altro, sono un clic su quella voce: prima passavano per campi
# senza niente da scrivere, e la fila andava avanti senza farli e senza dirlo (24/12/2026: un cliente salvato come privato, e Jack diceva «fatti tutti»).
_SCEGLIE = {"scegli", "seleziona", "spunta", "attiva", "marca", "segna", "select", "choose", "tick", "pick", "togli", "togli la spunta", "disattiva", "deseleziona", "untick", "uncheck"}
_SI_CLICCA = re.compile(r"pulsant|botton|button|\blink\b|sched|\btab\b|casell|check|spunt|\bvoce\b|\briga\b|icon|\bmenu\b|scelta|radio|opzion|option|collegament|press|\btap\b")
_TOGLIE = {"togli", "togli la spunta", "disattiva", "deseleziona", "untick", "uncheck"}
# «leggi» in mezzo a una fila: dopo ogni gesto la finestra e' gia' riletta, e in fondo arriva com'e'. Prima una parola cosi' buttava via tutta la fila.
_GIA_LO_FA = {"leggi", "guarda", "controlla", "verifica", "elenca", "elementi", "rileggi", "read", "look", "check", "verify", "see", "list", "screenshot", "foto", "pc_elementi", "pc_leggi_schermo",
             "pc_browser_leggi", "pc_browser_elementi", "leggi_pagina", "leggi pagina"}
_CHIAVI = ("numero", "punti", "nome", "testo", "invio", "sostituisci", "tasti", "direzione", "quantita", "x", "y", "doppio", "tasto", "mi_aspetto", "manda_a",
           "browser", "profilo", "sparisce", "secondi", "file", "spiegazione", "acceso", "voce")
_ALTRE_CHIAVI = {"text": "testo", "valore": "testo", "value": "testo", "contenuto": "testo", "content": "testo", "name": "nome", "campo": "nome", "field": "nome", "label": "nome",
                 "etichetta": "nome", "elemento": "nome", "element": "nome", "number": "numero", "keys": "tasti", "key": "tasti", "action": "fai", "gesto": "fai", "enter": "invio",
                 "submit": "invio"}
_OVUNQUE = ("al_posto_di", "finestra", "salva")   # una parola cambiata in tutto il testo aperto (parole_aperte.py): valgono solo con «al_posto_di»
_NON_IN_UNA_PAGINA = "«al_posto_di» vale solo per un testo aperto in un programma del computer (dove = schermo), non per una pagina"   # lo legge solo l'AI
_NOTE = dict.fromkeys((*_CHIAVI, "fai", "azione", "cosa", "url", "al_posto_di"))
_ASPETTATO = re.compile(r"[ ;.,]{0,3}«[^»\n]{0,200}», che ti aspettavi, NON si vede(?:: guarda cosa c'e' adesso prima del prossimo passo)?(?:, e se sei nel posto sbagliato torna indietro \(esc\) e prova un'altra strada)?")
# «NON si vede» quello che ci si aspettava; la pagina vuole qualcosa dall'utente; un avviso chiede OK o Annulla.
_NON_TORNA = re.compile(r"(?m)che ti aspettavi, NON si vede|TOCCA ALL'UTENTE|ha aperto una finestrella e aspetta una risposta|\(NON ANCORA:|^PAUSA|"
                        r"ATTENZIONE: il campo|forse non e' finito in un campo")
_HA_RISPOSTO = re.compile(r"\(CONTROLLO: il programma ha risposto «")   # un messaggio che il PC ha letto e chiuso (pc_schermo): che cosa vuol dire lo decide l'AI, prima dei gesti dopo
_NO_DELL_UTENTE = re.compile(r"^\s*L'utente NON\b")
_NOTA = re.compile(r"\((?:CONTROLLO|SENZA EFFETTO): (.*?)\.\)(?:\s|$|\.)", re.S)

_RICORDO = re.compile(r"\n\nRICORDO: [\s\S]*$")   # lo mette ricordo.racconta, in fondo

DA_SOLO = ("NON MANDATO: questo gesto manda qualcosa a qualcuno (o gli da' un file) e in una fila di gesti non si fa. Rifallo da solo, col suo strumento "
           "e con «manda_a»: l'app chiede la conferma all'utente. Per un messaggio WhatsApp usa pc_messaggio.")
ATTESA_MASSIMA = 600   # secondi: un'installazione, uno scaricamento, un video da esportare


def secondi(a: dict) -> int:
    """Quanto si aspetta al massimo che una scritta compaia o se ne vada."""
    try:
        return max(1, min(ATTESA_MASSIMA, int(float(a.get("secondi") or 60))))
    except (TypeError, ValueError):
        return 60


GESTI = {"type": "array", "minItems": 1, "maxItems": MASSIMO, "items": {"type": "object", "properties": {
    "fai": {"type": "string", "enum": list(_GESTI)},
    "nome": {"type": "string", "description": "clicca e scrivi: il nome del pulsante o del campo, come si legge (anche se compare solo dopo il gesto prima); nei "
                                               "menu di un programma tutta la strada: «File > Salva con nome»"},
    "numero": {"type": "integer", "description": "facoltativo: il suo numero nell'ultimo elenco"},
    "testo": {"type": "string", "description": "scrivi: che cosa (nei menu a tendina la voce da scegliere, nei cursori il numero). apri: il sito o l'app. aspetta: la scritta da aspettare"},
    "invio": {"type": "boolean"}, "sostituisci": {"type": "boolean", "description": "scrivi: cancella prima quello che c'e' nel campo"},
    "tasti": {"type": "string", "description": "tasti: es. invio, tab, ctrl+s"},
    "direzione": {"type": "string"}, "x": {"type": "integer"}, "y": {"type": "integer"}, "doppio": {"type": "boolean"},
    "punti": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}, "description": "trascina, anche per disegnare: per dove passa il mouse, [[x, y], [x, y]]"},
    "sparisce": {"type": "boolean", "description": "aspetta: che la scritta se ne vada (es. «Caricamento»)"},
    "secondi": {"type": "integer", "description": "aspetta: al massimo quanto (600)"},
    "mi_aspetto": {"type": "string", "description": "la scritta che deve comparire: se non c'e' ci si ferma li'"}}, "required": ["fai"]}}


_AVANTI = re.compile(r"(?i)(?:avanti|continua|prosegui|next|continue|weiter|siguiente|continuar|suivant|continuer|seguinte|avançar)\W{0,3}")


def _dove(argomenti: dict) -> str:
    dove = str(argomenti.get("dove") or "").lower()
    if dove.startswith(("b", "si", "w", "pag")):  # browser, sito, web, pagina
        return "browser"
    if dove or not argomenti.get("mano"):
        return "schermo"
    return "browser"


def _che_fa(passo: dict) -> tuple[str, dict]:
    """(il gesto con la parola giusta, il passo). «Scegli» e «spunta» diventano un clic o una tendina, a seconda di quello che dicono."""
    fai = str(passo.get("fai") or passo.get("azione") or "").strip().lower()
    if fai in _RISCRIVE and passo.get("testo") not in (None, ""):
        return "scrivi", passo if passo.get("al_posto_di") else {**passo, "sostituisci": True}
    testo, nome = str(passo.get("testo") or "").strip(), str(passo.get("nome") or "").strip()
    detto = pc_pagina.si_o_no(testo)
    if fai not in _SCEGLIE:
        gesto = _ALTRI_NOMI.get(fai, fai)
        if not fai or gesto in _GESTI or gesto in _GIA_LO_FA or not (nome or passo.get("numero")):
            return gesto, passo
        # Al posto del gesto ha messo che cos'e': «menu a tendina», «campo di testo», «pulsante». Si capisce lo stesso; prima si buttava via tutta la fila, e l'AI ripartiva a tentoni (25/12/2026).
        if testo and detto is None:
            return "scrivi", passo
        if not testo:
            return ("clicca", passo) if _SI_CLICCA.search(fai) else (gesto, passo)
    acceso = fai not in _TOGLIE and detto is not False
    if testo and (nome or passo.get("numero")) and detto is None:
        return "scrivi", passo
    quale = nome or passo.get("numero")
    # «voce»: se «Consenso privacy» non e' una casella ma una tendina con dentro Si' e No, va scelta quella voce. Prima si apriva la tendina e si diceva fatto (24/12/2026).
    return "clicca", {**{k: v for k, v in passo.items() if k != "testo"}, **({} if quale else {"nome": testo}), "acceso": acceso, **({"voce": testo} if quale and testo else {})}


def chiamata(passo: dict, dove: str, mano, pc: str = "") -> tuple[str, dict]:
    """(lo strumento vero, i suoi argomenti) di un gesto. ValueError se non si capisce che cosa fare."""
    fai, passo = _che_fa(passo)
    if fai not in _GESTI:
        raise ValueError(f"non capisco «{fai or passo}»: in «fai» va una di queste parole: {', '.join(_GESTI)}")
    nome = _GESTI[fai][0 if dove == "browser" else 1]
    a = {k: passo[k] for k in _CHIAVI if passo.get(k) not in (None, "", [])}
    if fai == "trascina":
        if not nome:
            raise ValueError("«trascina» si fa sullo schermo (dove = schermo), non nel browser di Jack")
        if not isinstance(a.get("punti"), list) or len(a["punti"]) < 2:
            raise ValueError("per trascinare o disegnare servono «punti»: almeno due, [[x, y], [x, y]]")
    if fai == "apri":
        cosa = str(passo.get("testo") or passo.get("cosa") or passo.get("url") or passo.get("nome") or "")
        if not cosa:
            raise ValueError("per aprire serve in «testo» il sito o l'app")
        a = {k: v for k, v in a.items() if k not in ("testo", "nome", "numero")}
        a["url" if dove == "browser" else "cosa"] = cosa
    elif fai == "scrivi" and str(passo.get("al_posto_di") or "").strip():   # senza, scriverebbe la parola nuova dov'e' il cursore (25/12/2026)
        if dove == "browser":
            raise ValueError(_NON_IN_UNA_PAGINA)
        nuova = strumento_giusto.parola_nuova(passo)
        a = {**({"testo": nuova} if nuova is not None else {}), **{k: v for k, v in a.items() if k == "spiegazione"}, **{k: passo[k] for k in _OVUNQUE if passo.get(k)}}
    elif fai == "scrivi":
        a.setdefault("testo", "")
        if not (a["testo"] or a.get("invio") or a.get("sostituisci") or a.get("file")):
            raise ValueError("per scrivere serve «testo»")
    elif fai == "clicca":
        if dove != "browser" and a.get("x") is not None and a.get("y") is not None and not a.get("nome"):
            nome = "pc_clicca"
        elif not (a.get("nome") or a.get("numero") or a.get("x") is not None):
            raise ValueError("per cliccare serve «nome» (come si legge sul pulsante)")
    elif fai == "tasti" and not a.get("tasti"):
        a["tasti"] = str(a.pop("testo", "") or a.pop("nome", ""))
    elif fai == "scorri":
        a.setdefault("direzione", "giu")
    elif fai == "aspetta":
        a.setdefault("testo", str(a.pop("mi_aspetto", "") or a.pop("nome", "")))
    if dove == "browser":
        a["mano"] = mano or 1
    if pc:
        a["pc"] = pc
    return nome, a


def _chiavi(passo: dict) -> dict:
    """I dati di un gesto coi nomi di Jack: «text» e «testro» sono «testo»."""
    passo = {(_ALTRE_CHIAVI[k] if k in _ALTRE_CHIAVI and passo.get(_ALTRE_CHIAVI[k]) in (None, "", []) else k): v for k, v in passo.items()}
    return passo if all(k in _NOTE for k in passo) else strumento_giusto.chiavi(passo, _NOTE)


def _campo_e_poi_dato(stato: dict, dove: str, mano, passi: list[dict]) -> list[dict]:
    """«clicca «Nome e cognome»» e poi {"fai": "testo", "testo": "Renzo Baldi"}, o «clicca «Renzo Baldi»» che nella pagina non c'e': sono un gesto solo, scrivere Renzo Baldi in quel campo (AI vera, 27/12/2026)."""
    fuori: list[dict] = []
    for p in passi:
        prima, che = fuori[-1] if fuori else {}, str(p.get("fai") or "").strip().lower()
        se_campo = prima.get("fai") == "clicca" and not prima.get("testo") and str(prima.get("nome") or "").strip() and elenco_visto.tipo(stato, dove, mano, prima) in ("campo di testo", "area di testo")
        dato = str(p.get("testo") or "") if che in ("testo", "text", "type", "inserisci") and not p.get("nome") and not p.get("numero") else ""
        if not dato and se_campo and che == "clicca" and not p.get("numero") and not p.get("testo") and (nome := str(p.get("nome") or "").strip()) and not re.match(r"[a-z' ]{3,24}: ", nome) and not elenco_visto.tipo(stato, dove, mano, p) \
                and pc_pagina.piano(nome) in pc_pagina.piano(str(estranei.intera(stato) or "")[:6000]):
            dato = nome
        if se_campo and dato:
            fuori[-1] = {**prima, "fai": "scrivi", "testo": dato}
        else:
            fuori.append(p)
    return fuori


def _e_una_scelta(passo: dict, chiesto) -> bool:
    """«scrivi, nome: Azienda», senza testo: se di «azienda» ha parlato l'utente e' un pallino da scegliere, non un campo da lasciare vuoto. Saltandolo, un cliente e' stato salvato
    come privato (24/12/2026). Se invece e' proprio un campo di testo, un clic non cambia niente."""
    nome = pc_pagina.piano(passo.get("nome"))
    return _niente_da_scrivere(passo) and len(nome) >= 3 and isinstance(chiesto, str) and bool(re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", pc_pagina.piano(chiesto)))


def _apre_una_tendina(stato: dict, dove: str, mano, passo: dict) -> bool:
    """«apri, nome: Città, testo: Sabaudia», e Città e' un campo della finestra che ha davanti: vuole Sabaudia li' dentro. Prima cercava un programma chiamato Sabaudia (24/12/2026)."""
    return bool(_che_fa(passo)[0] == "apri" and passo.get("testo") and (passo.get("nome") or passo.get("numero")) and elenco_visto.tipo(stato, dove, mano, passo) in elenco_visto.SI_SCRIVE)


def _niente_da_scrivere(passo: dict) -> bool:
    return _che_fa(passo)[0] == "scrivi" and not any(passo.get(k) for k in ("testo", "invio", "sostituisci", "file", "al_posto_di"))


def _gia_lo_fa(passo: dict) -> bool:
    if _che_fa(passo)[0] == "apri" and not any(str(passo.get(k) or "").strip() for k in ("testo", "cosa", "url", "nome", "numero")):
        return True   # «apri» senza dire che cosa, in cima alla fila: la pagina ce l'ha gia' davanti, e per quello saltavano tutti gli altri gesti (26/12/2026)
    return str(passo.get("fai") or passo.get("azione") or "").strip().lower() in _GIA_LO_FA


def _nota(testo: str) -> str:
    m = _NOTA.search(testo)
    return " ".join(m[1].split())[:200] if m else ""


def _breve(nome: str, a: dict) -> str:
    """Il gesto in poche parole, per l'elenco di quello che e' stato fatto."""
    if nome.endswith("_apri"):
        return f"apri {str(a.get('url') or a.get('cosa'))[:60]}"
    if a.get("al_posto_di"):
        return f"metti «{str(a.get('testo') or '')[:40]}» al posto di «{str(a['al_posto_di'])[:40]}» dappertutto"
    if nome in ("pc_browser_scrivi", "pc_scrivi_testo"):
        return (f"scrivi «{str(a.get('testo') or '')[:40]}»" + (f" in «{str(a['nome'])[:40]}»" if a.get("nome") else "")
                + (" e Invio" if a.get("invio") else ""))
    if nome in ("pc_browser_tasti", "pc_premi_tasti"):
        return f"tasti {str(a.get('tasti'))[:30]}"
    if nome == "pc_trascina":
        return f"trascina da {a['punti'][0]} a {a['punti'][-1]}"
    if nome.endswith("scorri"):
        return f"scorri {a.get('direzione')}"
    if nome.endswith("aspetta"):
        return f"aspetta che {'sparisca' if a.get('sparisce') else 'compaia'} «{str(a.get('testo') or '')[:40]}»"
    return ("togli la spunta a " if a.get("acceso") is False else "clicca ") + (f"«{str(a['nome'])[:50]}»" if a.get("nome") else f"il numero {a['numero']}" if a.get("numero") else f"il punto {a.get('x')}, {a.get('y')}")


def _intese(stato: dict, chiamate: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """Ogni gesto come lo intendeva l'AI. «clicca Mostra la classe» e poi «scegli 2A» sono una scelta sola, e la fa tutta il primo: il secondo trovava quattro «2A» nella tabella, e la fila si fermava li' (25/12/2026)."""
    fuori, gia = [], False
    for i, (nome, a) in enumerate(chiamate):
        if gia:
            gia = False
            continue
        dopo = chiamate[i + 1] if i + 1 < len(chiamate) else ("", {})
        fuori.append(elenco_visto.intendi(stato, nome, a, dopo[1] or None))
        nuovo, dati = fuori[-1]
        gia = (nome in elenco_visto._CLICCA and nuovo in elenco_visto._CLICCA.values() and dopo[0] in elenco_visto._CLICCA and not a.get("testo") and not a.get("mi_aspetto") and not dopo[1].get("testo")
               and bool(dati.get("testo")) and pc_pagina.piano(dati["testo"]) == pc_pagina.piano(dopo[1].get("nome")))
    return fuori


def _gia_letto(stato: dict, chiamata_: tuple[str, dict], dopo: tuple[str, dict]) -> bool:
    """«apri capi di stamattina», e poi «clicca Cliente»: il documento l'ha gia' letto, e aprirlo mette un'altra finestra davanti proprio prima dei gesti. La fila si fermava al secondo (26/12/2026)."""
    if chiamata_[0] != "pc_apri" or dopo[0] not in elenco_visto._CLICCA and dopo[0] not in elenco_visto._CLICCA.values() or _VUOLE_VEDERLO.search(str(estranei.intera(stato) or "")):
        return False
    corto = lambda d: pc_pagina.piano(re.split(r"[\\/]", str(d))[-1])  # noqa: E731
    cosa, chi = corto(chiamata_[1].get("cosa") or ""), pc_pagina.piano(elenco_visto._senza_tipo(str(dopo[1].get("nome") or "")))
    return bool(cosa and chi) and any(cosa in (corto(d), corto(d).rpartition(".")[0]) for d in stato.get("documenti_letti") or {}) and any(pc_pagina.piano(v[1]) == chi for v in elenco_visto._elenco(stato, *dopo).values())


_VUOLE_VEDERLO = re.compile(r"(?i)\b(?:apri(?:mi|re|mela|melo)?|fammi vedere|mostra(?:mi)?|open|show me|[oö]ffne|zeig|ouvre|montre|abre|mu[eé]stra|mostra)\b")
_TENDINA = "è un menu a tendina: non si apre col clic"
_VUOTI = re.compile(r"\ANON PREMUTO: prima controlla\.[^\n]{0,400}?Campi ancora vuoti: ((?:«[^«»\n]{1,80}»(?:, | e )?){1,20})")


def _lo_fa_dopo(testo: str, a: dict, restano: list[tuple[str, dict]]) -> str:
    """Un clic che non serviva: «clicca Zona» e subito dopo «scegli Zona B» in Zona; o «Prenota» messo prima dei campi che si riempiono dopo (26/12/2026). Che cosa scrivere al suo posto, "" = era un inciampo vero."""
    scritti = [pc_pagina.piano(elenco_visto._senza_tipo(str(b.get("nome") or ""))) for n, b in restano if n in ("pc_scrivi_testo", "pc_browser_scrivi")]
    nome = pc_pagina.piano(elenco_visto._senza_tipo(str(a.get("nome") or "")))
    if _TENDINA in testo and nome and scritti[:1] == [nome] and restano[0][0] == "pc_browser_scrivi":
        return "non serviva, la voce si sceglie col gesto dopo"
    vuoti = [pc_pagina.piano(x) for x in re.findall(r"«([^«»\n]+)»", m[1])] if (m := _VUOTI.match(testo)) else []
    return "prima vanno riempiti i campi" if vuoti and all(v in scritti for v in vuoti) else ""


_COM_ERA = re.compile(r"\s{0,3}\((?:contiene|contains|con|=)\s{0,2}[«\"'“‘]?(?P<v>[^«»\"“”()\n]{1,80}?)[»\"'”’]?\)\s{0,3}$", re.I)   # «Durata (contiene '6 mesi')», e in «Durata» c'e' «Scegli»: e' quella che vuole


def _su_una_tendina(stato: dict, nome: str, a: dict, restano: list[tuple[str, dict]], di_partenza: dict, e_lei: str = "") -> tuple[str, object]:
    """{"fai": "clicca", "nome": "menu a tendina: Treno"}, e «Treno» e' gia' sul treno giusto: quel clic non fa niente, ma la fila si fermava li', coi sette gesti dopo ancora da fare; e dalla seconda volta era
    «hai gia' provato esattamente questa azione». Sei file di seguito, e la prenotazione e' rimasta li' (26/12/2026, con un'AI vera).
    ("salta", perche'), ("scegli", la chiamata da fare al suo posto), ("prova", "") = la voce non si sa, e lo dice l'errore del PC con le voci; ("", "") = e' un clic come gli altri. di_partenza: le tendine
    saltate con una voce che non ha scelto nessuno. e_lei: come si chiama, quando il PC ha appena detto che e' una tendina vera."""
    if nome != "pc_browser_clicca" or any(a.get(k) for k in ("testo", "voce", "doppio", "x", "tasto")) or apre_e_sceglie.strada(stato, nome, a)[0] != nome:   # la voce la dice nella spiegazione
        return "", ""
    elenco, detto, nel_nome = elenco_visto._elenco(stato, nome, a), str(a.get("nome") or "").strip(), ""
    if (m := _COM_ERA.search(detto)) and detto[:m.start()].strip():
        detto, nel_nome = detto[:m.start()], m["v"].strip()
    if detto and not e_lei and not nel_nome and (sua := elenco_visto._voce_di(stato, nome, elenco, {"nome": detto, "numero": a.get("numero")})):   # la pagina e' cambiata a meta' della fila: «Iscriviti», e poi «scegli 3» nel menu che c'e' li'
        return "scegli", ("pc_browser_scrivi", {**{k: a[k] for k in ("mano", "pc", "spiegazione") if a.get(k)}, **sua})
    numero, tipo, suo, dentro = elenco_visto._di_chi(elenco, {"nome": e_lei} if e_lei else {"nome": detto} if detto and (a.get("serie") or nel_nome) else a, False)
    voci = [v for v in elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if v] if tipo == "menu a tendina" else []
    if tipo != "menu a tendina" or not suo or not (voci or e_lei):   # senza voci nell'elenco puo' essere un menu fatto coi pulsanti: li' il clic lo apre davvero
        return "", ""
    for n, b in restano:
        if n == "pc_browser_scrivi" and pc_pagina.piano(elenco_visto._senza_tipo(str(b.get("nome") or ""))) == pc_pagina.piano(suo):
            return "salta", "non serviva, la voce si sceglie col gesto dopo"
        if n == nome and _manda_avanti(b):
            break
    from . import dato_rimasto, modulo_a_posto   # solo qui: si appoggiano a tante altre
    chiesto, gia = str(estranei.detto_da_lui(stato) or "")[:4000], ("salta", f"non serviva, c'e' gia' «{dentro[:60]}»")
    scegli = lambda voce: ("scegli", ("pc_browser_scrivi", {**{k: a[k] for k in ("mano", "pc", "spiegazione") if a.get(k)}, "numero": numero, "nome": suo, "testo": voce}))  # noqa: E731
    if sua := next((v for v in voci if nel_nome and pc_pagina.piano(v) == pc_pagina.piano(nel_nome)), ""):
        return scegli(sua)
    segnaposto = modulo_a_posto._SEGNAPOSTO.fullmatch(dentro)
    if not segnaposto and dato_rimasto._piano(suo) in (stato.get("toccati_pc") or ()):   # l'ha scelta lui, o l'app
        return gia
    detto = dato_rimasto._ora_uguale(dato_rimasto._piano(chiesto))
    dette = [v for v in dict.fromkeys([dentro, *voci[:200]]) if not modulo_a_posto._SEGNAPOSTO.fullmatch(v) and dato_rimasto._ha_detto(v, detto)]
    if not segnaposto and (dette == [dentro] or not dette and len(voci) <= 200 and apre_e_sceglie._la_piu_detta(chiesto, [*voci, dentro]) == dentro):
        return gia
    if len(dette) < 2 and (sua := modulo_a_posto.voci_dette(stato, nome, a, {numero: (tipo, suo, "")}, chiesto)):   # «Persone» su 1 e «Ora» sulle 19: l'AI le cliccava senza dire che voce, e l'utente aveva detto quattro, alle 20:30
        return scegli(sua[0]["testo"])
    if segnaposto:
        return "prova", ""
    if not dette and any(modulo_a_posto._SEGNAPOSTO.fullmatch(v) for v in voci):   # fra le voci c'e' «Scegli»: era partita da li', e questa l'ha scelta qualcuno
        return gia
    di_partenza[suo] = dentro
    return "salta", f"col clic non cambia, c'e' «{dentro[:60]}». Se l'utente ne vuole un'altra: {_come_si_sceglie(suo, voci)}"


def _come_si_sceglie(suo: str, voci: list[str]) -> str:
    return json.dumps({"fai": "scrivi", "nome": suo, "testo": "…"}, ensure_ascii=False) + pc_pagina.si_sceglie(voci)


def _manda_avanti(a: dict) -> bool:
    """«Prenota», «Avanti», «Usa questa taglia»: da li' in poi quello che c'e' nella pagina vale."""
    from . import modulo_a_posto, scelta_vecchia   # solo qui: si appoggiano a tante altre
    bottone = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    return bool(bottone and (fine_lavoro._CHIUDE.search(bottone) or modulo_a_posto._AVANTI.search(bottone) or scelta_vecchia._CONFERMA.match(bottone)))


def _ancora_di_partenza(stato: dict, nome: str, a: dict, di_partenza: dict) -> str:
    """Ha cliccato «Taglia», che e' rimasta su «8 anni», e adesso preme «Prenota»: i campi sono scritti, ma prima di premere glielo si dice, una volta. "" = si preme."""
    if not di_partenza or nome != "pc_browser_clicca" or not _manda_avanti(a):
        return ""
    adesso, gia = {v[1]: v[2] for v in elenco_visto._elenco(stato, nome, a).values() if v[0] == "menu a tendina"}, stato.setdefault("tendine_dette", set())
    sue = [(s, d) for s, d in di_partenza.items() if adesso.get(s) == d and (s, d) not in gia][:4]
    if not sue:
        return ""
    gia.update(sue)
    voci = elenco_visto.scelte(stato, nome, a)
    return (f"NON PREMUTO: col clic un menu a tendina non cambia, e c'e' ancora {', '.join(f'«{d[:60]}» in «{s[:40]}»' for s, d in sue)}. Se va bene cosi' premi «{pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get('nome')))[:40]}»; "
            f"se l'utente vuole altro, prima sceglilo: {'; '.join(_come_si_sceglie(s, voci.get(pc_pagina.piano(s)) or []) for s, _d in sue)}")


_VOCE = re.compile(r"(?m)^\d{1,3}\. [a-z]")


async def esegui(stato: dict, argomenti: dict, uno, etichetta=None) -> str:
    """Fa i gesti in ordine. uno(stato, strumento, argomenti) = ai_router._esegui_schermo, con i permessi e i controlli di sempre;
    etichetta(strumento, argomenti) dice all'utente che cosa sta facendo adesso. Ogni gesto finisce nel quaderno col suo nome."""
    passi = argomenti.get("passi")
    if isinstance(passi, str):  # certi modelli mettono l'elenco dentro un testo
        try:
            passi = json.loads(passi)
        except ValueError:
            pass
    if isinstance(passi, dict):
        passi = [passi]
    if not isinstance(passi, list) or not passi or not all(isinstance(p, dict) for p in passi):
        return "Errore: in «passi» serve l'elenco dei gesti, es. [{\"fai\": \"scrivi\", \"nome\": \"Nome\", \"testo\": \"Mario\"}, {\"fai\": \"clicca\", \"nome\": \"Avanti\"}]."
    if len(passi) > MASSIMO:
        return f"Errore: al massimo {MASSIMO} gesti alla volta. Non ho fatto niente: dammi i primi {MASSIMO}."
    dove, quaderno, passi = _dove(argomenti), stato.get("quaderno"), [_chiavi(p) for p in passi]
    gesto, tornato = "pc_browser_scrivi" if dove == "browser" else "pc_scrivi_testo", ""
    from . import elenco_di_prima   # solo qui: si appoggia a per_ognuno, che usa questo
    if dove == "browser" and len(passi) > 1 and (da := elenco_di_prima.gia_dentro(stato, argomenti.get("mano"), passi[0])):
        passi, tornato = passi[1:], f"\n(«{da[:60]}» l'avevi gia' aperto: la pagina davanti e' quella, e ho fatto il resto.)"
    elif dove == "browser" and (indietro := elenco_di_prima.torna(stato, argomenti.get("mano"), passi[0])):
        vista = await uno(stato, "pc_browser_apri", {"url": indietro[0], "mano": argomenti.get("mano") or 1, **({"pc": argomenti["pc"]} if argomenti.get("pc") else {})})
        if vista.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
            return vista
        passi[0].pop("numero", None)   # era il numero di un'altra pagina
        tornato = f"\n({indietro[1]}.)"
    elif dove == "browser" and (passata := elenco_di_prima.mai_guardata(stato, argomenti.get("mano"), passi[0])):
        vista = await uno(stato, "pc_browser_apri", {"url": passata[0], "mano": argomenti.get("mano") or 1, **({"pc": argomenti["pc"]} if argomenti.get("pc") else {})})
        return vista if vista.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")) else f"FERMO PRIMA DEL GESTO 1: {passata[1]}.\n\n{vista}"
    passi = _campo_e_poi_dato(stato, dove, argomenti.get("mano"), passi)
    from . import piu_persone   # solo qui: si appoggia a questo
    for prima, p in zip(passi, passi[1:]):   # «clicca 13, Cerca un titolo» e poi «scrivi, 13»: e' lo stesso campo. Senza il nome, quando i numeri cambiavano non si riconosceva piu', e i titoli cercati finivano uno attaccato all'altro (27/12/2026)
        if p.get("fai") == "scrivi" and prima.get("fai") == "clicca" and p.get("numero") and p.get("numero") == prima.get("numero") and str(prima.get("nome") or "").strip() and not str(p.get("nome") or "").strip():
            p["nome"] = prima["nome"]
    minuti_fasce = piu_persone.fasce_giuste(stato, gesto, argomenti, passi)
    for p in passi:
        if vero := piu_persone.genitore_giusto(p.get("nome"), p.get("testo"), estranei.intera(stato)):
            minuti_fasce.append(f"«{vero}» in «{str(p.get('nome'))[:50]}» al posto di «{str(p['testo'])[:40]}»: l'ha detto l'utente")
            p["testo"] = vero
    minuti = minuti_fasce + durate.nei_passi(passi, stato.get("documenti_letti") or {}, estranei.intera(stato))   # «tre quarti d'ora», e in «Durata (minuti)» 15
    minuti += durate.mancanti(elenco_visto._elenco(stato, gesto, argomenti), passi, stato.get("documenti_letti") or {})
    passi = [{**p, "fai": "scrivi"} if _apre_una_tendina(stato, dove, argomenti.get("mano"), p) else p for p in passi]
    passi = [{"fai": "spunta", "nome": p["nome"]} if _e_una_scelta(p, estranei.chiesto(stato)) and elenco_visto.tipo(stato, dove, argomenti.get("mano"), p) not in elenco_visto.SI_SCRIVE else p
             for p in passi]
    if not any(p.get("fai") == "spunta" for p in passi):
        scelte = [str(p.get("nome") or p.get("numero"))[:40] for p in passi if _niente_da_scrivere(p) and elenco_visto.tipo(stato, dove, argomenti.get("mano"), p) == "scelta"]
        if scelte:   # saltandola, il cliente finiva salvato col tipo sbagliato
            return (f"Errore: {', '.join(f'«{s}»' for s in scelte)} non e' un campo da riempire, e' una scelta. Non ho fatto niente: rifai la fila con "
                    "{\"fai\": \"spunta\", \"nome\": …} per quella giusta (e niente per le altre); se l'utente non l'ha detta, lascia com'e' e diglielo.")
    from . import resta_cosi   # solo qui: serve soltanto adesso
    lasciati = [x for p in passi if p.get("fai") == "scrivi" and (x := resta_cosi.no(stato, gesto, {**p, "mano": argomenti.get("mano") or 1}))]
    if lasciati:   # nella fila si salta quel gesto e si fa il resto
        passi = [p for p in passi if not (p.get("fai") == "scrivi" and resta_cosi.no(stato, gesto, {**p, "mano": argomenti.get("mano") or 1}))]
        tornato += "".join(f"\n({x}. Non l'ho cambiato.)" for x in lasciati)
        if not passi:
            return f"Non ho cambiato niente.{tornato}\nVai avanti col resto."
    # «Note: "" »: un campo che resta vuoto non e' un gesto. Prima rimandava indietro tutta la fila, coi campi giusti dentro.
    vuoti = list(dict.fromkeys(str(p.get("nome") or f"il numero {p.get('numero')}")[:40] for p in passi if _niente_da_scrivere(p)))
    salto = f"\n(Lasciati com'erano, perche' in «testo» non c'era niente da scriverci: {', '.join(f'«{v}»' for v in vuoti)}.)" if vuoti else ""
    salto += tornato + "".join(f"\n(Ho messo io {x}.)" for x in minuti)
    passi = [p for p in passi if not _niente_da_scrivere(p) and not _gia_lo_fa(p)] or passi
    chiamate = []
    try:
        for p in passi:
            chiamate.append(chiamata(p, dove, argomenti.get("mano"), str(argomenti.get("pc") or "")))
    except ValueError as exc:
        if not (len(chiamate) == 1 and chiamate[0][0] == "pc_browser_clicca" and _AVANTI.fullmatch(str(chiamate[0][1].get("nome") or "").strip())):
            return f"Errore: {exc}. Non ho fatto niente: correggi e rifai."
        # «Avanti», e poi un gesto che non esiste: il primo era giusto, e i campi veri si vedono solo dopo. Buttata via tutta la fila, un'AI si e' messa a raccontare che cosa avrebbe premuto (27/12/2026).
        salto += f"\n(Ho premuto solo «{chiamate[0][1]['nome']}». Il resto della fila non l'ho fatto: {exc}. I campi veri sono quelli che vedi adesso: rifai la fila coi loro nomi, «scrivi» per ognuno.)"
    # «clicca, nome: 5, testo: Mario»: e' la riga 5 dell'elenco che ha davanti adesso, e vuole scriverci (elenco_visto.py).
    chiamate = _intese(stato, chiamate)
    if letti := [i for i, c in enumerate(chiamate[:-1]) if _gia_letto(stato, c, chiamate[i + 1])]:
        salto += f"\n(Non ho aperto {', '.join(f'«{str(chiamate[i][1].get('cosa'))[:60]}»' for i in letti)}: quello che c'e' scritto l'hai gia' letto, e davanti serve la finestra dove si lavora.)"
        chiamate = [c for i, c in enumerate(chiamate) if i not in letti]
    chiamate[0] = (chiamate[0][0], elenco_visto.dove_scrivere(stato, *chiamate[0]))   # il primo gesto trova proprio l'elenco che l'AI ha davanti: «aggiungi un titolo» va in cima anche da qui
    serie, fatti, ultimo, perche, ricordi = secrets.token_hex(4), [], "", "", []
    fine_lavoro.comincia_fila(stato, chiamate)
    di_partenza: dict = {}
    cambiata, vista_ora = False, ""   # in questa fila si e' aperta un'altra pagina: l'AI non l'ha mai vista
    for i, (nome, a) in enumerate(chiamate, 1):
        if perche := _ancora_di_partenza(stato, nome, a, di_partenza):   # non e' un tentativo andato male: nel quaderno non ci va, e la seconda volta passa
            break
        tendina, invece = _su_una_tendina(stato, nome, {**a, "serie": serie} if fatti else a, chiamate[i:], di_partenza)
        if tendina == "salta":
            fatti.append(f"{i}. {_breve(nome, a)}: {invece}")
            continue
        if tendina == "scegli":
            nome, a = chiamate[i - 1] = invece
        if quaderno and tendina != "prova" and quaderno.gia_fallito(nome, a):
            perche = ragionamento.NON_RIPETERE
            break
        if etichetta:
            etichetta(nome, a)
        # «serie»: i numeri sono quelli dell'elenco che Jack aveva davanti quando ha deciso, anche se dopo il primo gesto e' cambiato.
        testo = await uno(stato, nome, {**a, "serie": serie})
        aspetta = testo.startswith(DA_SOLO)   # in fondo puo' esserci quello che l'app ha messo a posto prima di premere: «31» in «Numero civico» (26/12/2026)
        da_solo = aspetta and i == len(chiamate) and nome == "pc_browser_clicca" and bool(str(a.get("nome") or "").strip())
        if da_solo:   # l'ultimo della fila, «Invia la richiesta»: si preme come da solo, con la conferma dell'utente e tutti i controlli. Rimandarlo indietro costava una domanda all'AI ogni volta, anche sei (25/12/2026)
            testo = await uno(stato, nome, {k: v for k, v in a.items() if k != "numero" or not fatti}) + testo[len(DA_SOLO):]
        elif aspetta:  # non e' un tentativo andato male: da solo, con la conferma, e' proprio quello giusto
            perche = testo
            break
        dopo = _lo_fa_dopo(testo, a, chiamate[i:])
        if not dopo and _TENDINA in testo and (chi := re.search(r"«([^»\n]{1,80})» " + _TENDINA, testo)) and (sua := _su_una_tendina(stato, nome, a, chiamate[i:], di_partenza, chi[1]))[0] == "salta":
            dopo = sua[1]   # una voce sola: nell'elenco le altre non ci sono, ma il PC dice che e' lei
        if dopo:
            fatti.append(f"{i}. {_breve(nome, a)}: {dopo}")
            if _TENDINA not in testo and not any(n == nome and pc_pagina.piano(b.get("nome")) == pc_pagina.piano(a.get("nome")) for n, b in chiamate[i:]):
                chiamate.append((nome, {k: v for k, v in a.items() if k != "numero"}))   # si preme in fondo, coi campi pieni
            continue
        if a.get("mi_aspetto") and str(a.get("testo") or "").strip() and f"contiene «{str(a['testo']).strip()}»" in testo:   # «12» nel campo c'e': si aspettava «Quantità: 12», parole che la pagina non usa, e la fila si fermava al primo gesto (27/12/2026)
            testo = _ASPETTATO.sub("", testo)
        motivo = quaderno.registra(nome, a, testo, "") if quaderno else ragionamento.fallito(nome, testo)
        tenuti = stato.setdefault("gesti_di_fila", [])   # com'e' andato ogni gesto, con le sue parole: di una fila intera resta solo il riassunto (quale_dei_due._gesti)
        tenuti.append((nome, json.dumps({k: v for k, v in a.items() if k not in ("serie", "pc", "mano", "spiegazione")}, ensure_ascii=False, default=str)[:400], str(testo)[:1300]))
        del tenuti[:-60]
        if stato.get("schermo_fermato"):
            return testo
        if i < len(chiamate) and dove == "browser":
            elenco_di_prima.di_passaggio(stato, argomenti.get("mano"), nome, a, testo)
        if i < len(chiamate):  # quello che il PC si ricorda del programma arriva una volta sola: non va perso con gli elenchi di mezzo
            ricordi += _RICORDO.findall(testo)
        ultimo = testo
        if motivo or _NO_DELL_UTENTE.match(testo) or ((_NON_TORNA.search(testo) or _HA_RISPOSTO.search(testo)) and i < len(chiamate)):
            perche = testo
            break
        fatti.append(f"{i}. ✓ {_breve(nome, a)}" + (f": {n}" if (n := _nota(testo)) else ""))
        cambiata, vista_ora = cambiata or "adesso sei su «" in testo[:1200] or "adesso c'e' un'altra finestra" in testo[:1200], testo
        if not da_solo:
            fine_lavoro.gesto(stato, nome, a, testo)
    elenco = "\n".join(fatti)
    coda = "".join(r for r in ricordi if r not in (perche or ultimo))
    if perche:
        i = len(fatti) + 1
        restano = len(chiamate) - i
        testa = (f"{FERMO} {i} DI {len(chiamate)} ({_breve(*chiamate[i - 1])})" + (f": i {restano} dopo NON li ho fatti" if restano > 1 else
                 ": quello dopo NON l'ho fatto" if restano else "") + ". Riparti da qui, non rifare quelli gia' fatti.")
        # «Cambia l'ordine», poi un campo che li' non c'e': la fila si fermava, e della pagina nuova non arrivava niente. Un'AI e' tornata indietro tre volte (27/12/2026)
        # Lo stesso con «Nuovo gioco...»: la finestra nuova era aperta, e serviva un'altra domanda per vederla
        davanti = f"\n\n{'La pagina' if 'adesso sei su «' in vista_ora[:1200] else 'La finestra'} che c'e' adesso: {vista_ora[:9000]}" if cambiata and _VOCE.search(vista_ora) and not _VOCE.search(perche) else ""
        return testa + (f"\nFatti:\n{elenco}" if elenco else "") + f"{salto}\nCom'e' andato il gesto {i}: {perche}{coda}{davanti}"
    if not ultimo:   # solo tendine gia' a posto
        ultimo = f"nella pagina non e' cambiato niente{f' ({invece})' if len(chiamate) < 2 else ''}. Vai avanti col prossimo passo."
    if len(chiamate) < 2:
        return ultimo + salto
    testa = f"FATTI {len(chiamate)} GESTI SU {len(chiamate)}" + (
        ", MA DOPO L'ULTIMO QUALCOSA NON TORNA: guarda qui sotto prima di dirlo fatto." if _NON_TORNA.search(ultimo) else ".")
    return f"{testa}\n{elenco}{salto}\n\nAdesso: {ultimo}{coda}"


# ------------------------------------------------ piu' chiamate nello stesso messaggio dell'AI
# «Clicca Conti Sara» e subito dopo «Segna come pagata»: il primo clic veniva fermato per chiedere quale Conti, il secondo partiva lo stesso, sulla riga che era gia' scelta, e risultava pagata Bassi Carla
# mentre Jack scriveva «per ora non ho toccato niente» (25/12/2026). Come in una fila: se un gesto non riesce, quelli dopo che partivano da li' non si fanno.
_APRONO = ("pc_apri", "pc_finestre", "pc_finestra_usa", "pc_browser_apri")
_SCRIVONO = ("pc_scrivi_testo", "pc_browser_scrivi")
_TOCCANO = ("pc_clicca", "pc_clicca_elemento", "pc_premi_tasti", "pc_trascina", "pc_browser_clicca", "pc_browser_tasti", NOME)
ASPETTA_LUI = "NON FATTO: prima serve la risposta dell'utente, che sta per leggere la domanda."


def _posto(nome: str, a: dict) -> str:
    return f"mano {a.get('mano') or 1}" if nome.startswith("pc_browser_") or nome == NOME and _dove(a) == "browser" else "schermo"


def saltato(stato: dict, nome: str, a) -> str:
    """Perche' questa chiamata non si fa, o "". Leggere e cercare si puo' sempre, e anche scrivere in un altro campo quando non e' riuscito solo quello prima."""
    if stato.get("domanda_pronta") or stato.get("domanda_scritta"):
        return ASPETTA_LUI
    if stato.get("consegna_sospesa"):
        return "NON FATTO: adesso si aspetta l'utente, su quella pagina (tocca_a_te.py)."
    if nome not in (*_TOCCANO, *_SCRIVONO) or not isinstance(a, dict):
        return ""
    prima = (stato.get("fermi_di_fila") or {}).get(_posto(nome, a))
    if not prima or prima[0] == "campo" and nome in _SCRIVONO and (a.get("nome") or a.get("numero")) and not a.get("invio"):
        return ""
    return f"NON FATTO: il gesto prima di questo ({prima[1]}) non e' andato come doveva, e questo partiva da li'. Guarda com'e' adesso, sistema quello, poi rifai questo."


def segna_fila(stato: dict, nome: str, a, esito) -> None:
    """Com'e' andata una chiamata, per quelle dopo dello stesso messaggio (saltato). La lista si svuota a ogni messaggio (fine_fila)."""
    if nome not in (*_TOCCANO, *_SCRIVONO, *_APRONO) or not isinstance(a, dict):
        return
    fermi, posto, esito = stato.setdefault("fermi_di_fila", {}), _posto(nome, a), str(esito or "")
    if not (ragionamento.fallito(nome, esito) or _NO_DELL_UTENTE.match(esito) or _NON_TORNA.search(esito) or _HA_RISPOSTO.search(esito)):
        if nome in _APRONO:   # «apri Word», riuscito: quello che viene dopo parla di Word
            fermi.pop(posto, None)
        return
    try:
        quale = "la fila di gesti" if nome == NOME else _breve(nome, a)
    except (KeyError, IndexError, TypeError):
        quale = nome
    solo_il_campo = nome in _SCRIVONO and bool(a.get("nome") or a.get("numero")) and not _NO_DELL_UTENTE.match(esito)
    if not (solo_il_campo and posto in fermi):
        fermi[posto] = ("campo" if solo_il_campo else "tutto", quale)


def fine_fila(stato: dict) -> None:
    stato.pop("fermi_di_fila", None)
