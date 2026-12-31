"""L'elenco che Jack ha davanti, e che cosa vuol dire «5» (24/12/2026).

Provando Jack con un'AI vera: per prenotare un tavolo aveva capito tutto al secondo passo, ma nella fila di gesti ha scritto {"fai": "clicca", "nome": "5", "testo": "Mario Verdolini"},
cioe' il numero al posto del nome e «clicca» per dire «scrivi». Jack cercava un pulsante che si chiama «5», non c'era, e lei ha riprovato cinquanta volte. Che cosa c'e' alla riga 5 il
codice lo sa:
- intendi(): il numero messo nel nome torna un numero; «clicca» con un testo, su un campo o su un menu a tendina, vuol dire scriverci;
- gia_li(): il secondo clic di fila nello stesso campo non si fa (il cursore e' gia' li'), e si dice come si scrive;
- nota(): dopo il primo clic in un campo si dice subito qual e' il passo dopo.

Sta sul server: vale per ogni computer, anche con un Jack di prima. I permessi, le conferme e «mai pagare» vengono dopo, sul gesto gia' tradotto."""
from __future__ import annotations

import difflib
import json
import re
from urllib.parse import quote_plus, unquote

from . import chi_paga, lavoro_pc, parole_pc, pc_pagina

SI_SCRIVE = ("campo di testo", "area di testo", "menu a tendina", "cursore")
_CAMPI = ("campo di testo", "area di testo")
_SI_SPUNTA = ("casella", "scelta")
_RIGA = re.compile(r"(?m)^[ \t]*(\d{1,4})\. (pulsante|campo di testo|area di testo|campo file|link|voce di elenco|voce di menu|voce|scheda|casella|scelta|menu a tendina|cursore|riga|testo): (.*)$")
_CONTIENE = re.compile(r" \(contiene «(.*?)»\)")
_COM_E = re.compile(r"\(((?:non )?(?:spuntata|scelta)|a meta')\)")
_APERTA = re.compile(r"\((aperta)\)")
_SERVE = re.compile(r"\((?:[^()]*,\s*)?(?:obbligatorio|da correggere: manca)[^()]*\)")
_SI_SCEGLIE = re.compile(r"\(si sceglie tra: ([^\n]*)\)(?=\s*(?:→|\[|$))")
_SPENTO = re.compile(r"\((?:[^()«»\n]{0,60}, )?spento(?:, [^()«»\n]{0,60})?\)")
_SOPRA = re.compile(r"\(Sopra la finestra e' aperto un menu o un riquadro: (?:la voce (1)\b|le voci da 1 a (\d{1,3}))")
_TITOLO = re.compile(r"(?:Adesso, finestra|Finestra|Browser di Jack, mano \d{1,3}:|Mano \d{1,3}:) «(?P<t>[^»\n]{0,300})»(?: \((?P<u>https?://[^\s)]{1,600})\))?")
_SOLO_NUMERO = re.compile(r"(?i)^\s*(?:n(?:umero|\.|°)?\s*|#\s*)?(\d{1,4})\s*[.):]?\s*$")
_COL_NUMERO = re.compile(r"^\s*(\d{1,4})\.\s+\S")
_CLICCA = {"pc_browser_clicca": "pc_browser_scrivi", "pc_clicca_elemento": "pc_scrivi_testo"}
# I tasti di una calcolatrice: li' «5» e' proprio il cinque, anche se si chiama «Cinque».
_CIFRE = frozenset("0 1 2 3 4 5 6 7 8 9 zero uno due tre quattro cinque sei sette otto nove one two three four five six seven eight nine null eins zwei drei vier funf sechs sieben acht neun "
                   "cero dos cuatro cinco seis siete ocho nueve deux trois quatre cinq sept huit neuf un".split())


def _chiave(azione: str, pc: str, a: dict | None) -> tuple:
    return ("browser", pc, str((a or {}).get("mano") or 1)) if azione.startswith(("browser_", "pc_browser_")) else ("schermo", pc, "")


def _nome(resto: str) -> str:
    return pc_pagina.nome_pulito(re.sub(r"\s*\[=[^\]]*\]", "", _CONTIENE.split(resto)[0]).replace("[password]", "").replace("[cursore qui]", "").strip())


def segna(stato: dict, pc: str, azione: str, a: dict | None, esito: dict) -> None:
    """L'elenco arrivato dal PC, con un gesto o da solo. Un elenco cercato aggiunge le sue righe a quello intero, se i numeri sono gli stessi."""
    if not azione.startswith(("browser_", "schermo_")):
        return
    if azione == "schermo_apri":
        from . import programmi
        stato["blocco_aperto"] = bool(esito.get("ok")) and programmi.genere(str((a or {}).get("cosa") or "")) == "blocco note"
    elif stato.get("blocco_aperto") and (azione == "schermo_scrivi_testo" and esito.get("ok") or azione == "schermo_finestre" and (a or {}).get("porta_davanti") or azione == "schermo_clicca_elemento"
                                         and _di_chi((stato.get("elenchi_pc") or {}).get(_chiave(azione, pc, a)) or {}, a or {}, False)[1] == "scheda"):   # ha gia' scritto, o e' andato lui in un'altra scheda
        stato["blocco_aperto"] = False
    if azione.endswith(("_scrivi", "_scrivi_testo")):   # interrotto a meta', il resto va in coda a quello che ha gia' scritto
        stato["scrittura_a_meta"] = str(esito.get("testo") or "").startswith("PAUSA")
        if esito.get("ok"):
            stato["scritto_nel"] = pc_pagina.corto(_nome(str((a or {}).get("nome") or "")))
    testo, nuovo, scelte, servono, grigi, crude = str(esito.get("testo") or esito.get("errore") or ""), {}, {}, set(), set(), {}
    for m in _RIGA.finditer(testo):
        if m[2] == "menu a tendina" and (tra := _SI_SCEGLIE.search(m[3])):
            scelte[pc_pagina.piano(_nome(m[3]))] = pc_pagina.voci_dette(tra[1])
        dentro = _CONTIENE.search(m[3]) or (_COM_E.search(m[3]) if m[2] in _SI_SPUNTA else _APERTA.search(m[3]) if m[2] == "scheda" else None)
        nuovo.setdefault(int(m[1]), (m[2], _nome(m[3]), dentro[1] if dentro else ""))
        crude.setdefault(int(m[1]), m[3][:500])
        if _SPENTO.search(re.sub(r"«[^»\n]*»", "", m[3])):
            grigi.add(int(m[1]))
        if m[2] in _CAMPI and _SERVE.search(m[3]):
            servono.add(_nome(m[3]))
    if titolo := _TITOLO.match(testo[testo.rfind("\n\nAdesso, finestra «") + 1:].lstrip() if "\n\nAdesso, finestra «" in testo else testo):
        chi = _chiave(azione, pc, a)
        stato["titoli_pc"] = [*(stato.get("titoli_pc") or [])[-5:], (titolo["t"] or "")[:200]]
        stato.setdefault("dove_pc", {})[chi] = titolo["u"] or ""
        stato.setdefault("finestre_pc", {})[chi] = (titolo["t"] or "")[:200]   # di che finestra sono quelle righe: titoli_pc mescola lo schermo e il browser di Jack
    if not nuovo:
        return
    stato.setdefault("schede_viste", set()).update(v[1] for v in nuovo.values() if v[0] == "scheda" and v[2])
    tutti, chi = stato.setdefault("elenchi_pc", {}), _chiave(azione, pc, a)
    stato["elenco_davanti"] = chi
    prima = tutti.get(chi) or {}
    a_meta = bool((a or {}).get("cerca")) or not esito.get("ok")
    insieme = a_meta and all(prima[n][1] == v[1] for n, v in nuovo.items() if n in prima)
    stato["elenco_prima"] = (chi, prima)   # com'era un gesto fa (ha_risposto.py)
    sopra, spenti_qui = stato.setdefault("sopra_pc", {}), stato.setdefault("spenti_pc", {})
    stato["sopra_prima"] = (chi, sopra.get(chi) or 0)
    if (su := _SOPRA.search(testo)) or not a_meta:
        sopra[chi] = int(su[1] or su[2]) if su else 0
    spenti_qui[chi] = (spenti_qui.get(chi) or set()) - set(nuovo) | grigi if insieme else grigi
    tutti[chi] = {**prima, **nuovo} if insieme else nuovo
    if titolo and not a_meta and (tabella := [v[1] for v in nuovo.values() if v[0] in ("voce di elenco", "riga") and "|" in v[1]][:400]):   # si apre «Nuovo gioco» e l'elenco dei giochi, dietro, non si vedeva piu' (27/12/2026)
        viste = stato.setdefault("righe_delle_finestre", {})
        viste.pop(k := (chi, (titolo["t"] or "")[:200]), None)
        viste[k] = tabella
        if colonne := re.search(r"\(Tabella, colonne: ([^\n]{1,600})\)", testo):
            stato.setdefault("colonne_delle_finestre", {})[k] = colonne[1]
        while len(viste) > 6:
            del viste[next(iter(viste))]
    if chi[0] == "schermo" and not a_meta:
        from . import sotto_quale_scheda   # solo qui: si appoggia a questo
        sotto_quale_scheda.segna(stato, nuovo)
    if chi[0] == "browser" and not a_meta:
        from . import per_ognuno   # solo qui: si appoggia a questo
        per_ognuno.segna(stato, chi, nuovo, testo)
        from . import elenco_di_prima
        elenco_di_prima.segna(stato, chi, (stato.get("dove_pc") or {}).get(chi) or "", (stato.get("titoli_pc") or [""])[-1], testo)
    r_pc = stato.setdefault("righe_pc", {})
    r_pc[chi] = {**((r_pc.get(chi) or {}) if insieme else {}), **crude}
    s_pc, v_pc = stato.setdefault("scelte_pc", {}), stato.setdefault("servono_pc", {})   # prima: il primo elenco di tutti puo' arrivare con un gesto non riuscito, e qui si fermava tutto
    s_pc[chi] = {**((s_pc.get(chi) or {}) if insieme else {}), **scelte}
    v_pc[chi] = {*((v_pc.get(chi) or ()) if insieme else ()), *servono}


def crude(stato: dict, nome: str, a: dict) -> dict:
    """Le righe dell'elenco com'erano scritte, coi segni: {8: "Grassi Elena | 3 (scelta)"}, {3: "Rimuovi (di: Zaino 30 litri)"}."""
    return (stato.get("righe_pc") or {}).get(_chiave(nome, str(stato.get("pc_id") or ""), a)) or {}


SCELTA = re.compile(r"\((?:[^()«»\n]{0,60}, )?scelta(?:, [^()«»\n]{0,60})?\)(?:\s*\[[^\]\n]{1,30}\])?\s*\Z")


def righe_scelte(stato: dict, nome: str, a: dict) -> list[int]:
    """I numeri delle righe che il computer dice scelte adesso: «2. voce di elenco: Conti Paolo | 12/12/2026 (scelta)»."""
    return [n for n, c in crude(stato, nome, a).items() if SCELTA.search(c)]


def obbligatori(stato: dict, nome: str, a: dict) -> set:
    """I campi che la pagina segna come obbligatori, o da correggere perche' mancano."""
    return (stato.get("servono_pc") or {}).get(_chiave(nome, str(stato.get("pc_id") or ""), a)) or set()


def spenti(stato: dict, nome: str, a: dict) -> set:
    """I numeri di quello che nell'elenco che ha davanti e' spento (grigio)."""
    return (stato.get("spenti_pc") or {}).get(_chiave(nome, str(stato.get("pc_id") or ""), a)) or set()


def sta_sopra(stato: dict, nome: str, a: dict, numero: int, prima: bool = False) -> bool:
    """«1. voce di elenco: Alla cassa» e' una voce della tendina aperta sopra la finestra, non un'altra riga della tabella che c'e' sotto (26/12/2026). prima: nell'elenco di un gesto fa."""
    chi = _chiave(nome, str(stato.get("pc_id") or ""), a)
    quante = (stato["sopra_prima"][1] if (stato.get("sopra_prima") or ("",))[0] == chi else 0) if prima else (stato.get("sopra_pc") or {}).get(chi) or 0
    return 0 < numero <= quante


def scelte(stato: dict, nome: str, a: dict) -> dict:
    """Le altre voci di ogni menu a tendina che ha davanti: {il nome del menu: [le voci]}."""
    return (stato.get("scelte_pc") or {}).get(_chiave(nome, str(stato.get("pc_id") or ""), a)) or {}


def si_riempie(stato: dict, nome: str, a: dict, campi: list[str]) -> str:
    """Come si riempiono quei campi, ancora vuoti: la chiamata gia' scritta, e le voci se e' una tendina. L'AI selezionava la riga della tabella e ripremeva «Registra» (25/12/2026)."""
    tutte, pezzi, web = scelte(stato, nome, a), [], nome.startswith("pc_browser_")
    for n, v in _elenco(stato, nome, a).items():
        if v[1] in campi and v[0] in SI_SCRIVE and len(pezzi) < 3:
            voci = [x for x in tutte.get(pc_pagina.piano(v[1])) or [] if x]
            pezzi.append(f"{'pc_browser_scrivi' if web else 'pc_scrivi_testo'} con {json.dumps({'numero': n, 'nome': v[1], 'testo': '…'}, ensure_ascii=False)}"
                         + (f" (si sceglie tra: {', '.join(x[:40] for x in voci[:14])}{', …' if len(voci) > 14 else ''})" if voci else ""))
    return "; ".join(pezzi)


# Le schede in alto di Word o di Excel sono pulsanti, non pagine: dietro «Inserisci» non c'e' niente da leggere.
_NASTRO = re.compile(r"(?i)(?:home|inserisci|insert|disegno|draw|layout(?: di pagina)?|page layout|visualizza|view|revisione|review|formule|formulas|einfügen|ansicht|insertion|affichage|insertar|vista|inserir|exibir)")


def schede_chiuse(stato: dict) -> list[str]:
    """Le schede della finestra che ha davanti e che non ha mai aperto: quello che cerca puo' stare li' («Iscritti», «Corsi», «Cassa»). Quelle di un browser sono altre pagine: no."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    schede = [v[1] for v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).values() if v[0] == "scheda" and 1 < len(v[1]) <= 40] if chi[0] == "schermo" else []
    if not 1 < len(schede) <= 15 or sum(bool(_NASTRO.fullmatch(s)) for s in schede) > 1 or chi_paga._TITOLO_DI_BROWSER.search(str((stato.get("titoli_pc") or [""])[-1])):
        return []
    return [s for s in dict.fromkeys(schede) if s not in (stato.get("schede_viste") or ())]


def _elenco(stato: dict, nome: str, a: dict) -> dict:
    return (stato.get("elenchi_pc") or {}).get(_chiave(nome, str(stato.get("pc_id") or ""), a)) or {}


def _intero(numero) -> int:
    try:
        return int(numero)
    except (TypeError, ValueError):
        return 0


def _e_un_numero(elenco: dict, detto: str, testo: str) -> bool:
    """«5» e' la riga 5, e non qualcosa che si chiama proprio «5» (un giorno del calendario, il tasto di una calcolatrice)."""
    che = elenco[int(detto)][0]
    if testo and che in SI_SCRIVE:
        return True
    nomi = {pc_pagina.piano(v[1]) for v in elenco.values()}
    return detto not in nomi and (che in (*SI_SCRIVE, *_SI_SPUNTA) or not (len(detto) == 1 and len(nomi & _CIFRE) >= 5))


def _di_chi(elenco: dict, a: dict, per_scrivere: bool) -> tuple:
    """(numero, tipo, nome, che cosa contiene) di quello che si vuole toccare; ("", ...) se in quell'elenco non c'e'."""
    numero, voluto = _intero(a.get("numero")), pc_pagina.corto(pc_pagina.nome_pulito(_senza_tipo(a.get("nome"))))
    if numero in elenco and (not voluto or voluto in pc_pagina.piano(elenco[numero][1]) or pc_pagina.corto(elenco[numero][1]) in voluto):
        return (numero, *elenco[numero])
    sue = [(n, *v) for n, v in elenco.items() if voluto and pc_pagina.corto(v[1]) == voluto]
    if per_scrivere:
        sue = [x for x in sue if x[1] in SI_SCRIVE] or sue
    return sue[0] if len(sue) == 1 else (0, "", "", "")


def _senza_tipo(nome) -> str:
    m = _RIGA.match(f"1. {str(nome or '').strip()}") or _RIGA.match(str(nome or "").strip())
    return m[3] if m else str(nome or "")


def _casa(indirizzo: str) -> str:
    return re.sub(r"^www\.", "", re.sub(r"(?i)^https?://", "", str(indirizzo or "")).split("/")[0].lower())


def _un_link_della_pagina(stato: dict, a: dict) -> tuple[str, dict] | None:
    """«apri Corsa», e «Corsa» e' un link del sito che ha davanti: si clicca. Prima lo si cercava su internet, e si usciva dal sito; un'altra volta l'AI ha inventato l'indirizzo
    «…/Corsa», e la pagina non esisteva (24/12/2026)."""
    cosa, elenco = " ".join(str(a.get("url") or a.get("cosa") or "").split()), _elenco(stato, "pc_browser_apri", a)
    if not elenco or not 2 < len(cosa) <= 200:
        return None
    if re.match(r"(?i)https?://|www\.", cosa) or " " not in cosa and re.search(r"\.[a-z]{2,}(?:[:/]|$)", cosa, re.I):
        m = re.fullmatch(r"(?i)(?:https?://)?([^/\s]+)/([^/?#\s]+)/?", cosa)
        if not m or _casa(m[1]) != _casa((stato.get("dove_pc") or {}).get(_chiave("pc_browser_apri", str(stato.get("pc_id") or ""), a))):
            return None
        if any(f"{cosa.rstrip('/')} e' rimasta aperta" in str(t).replace("/ e' rimasta", " e' rimasta") for t in (stato.get("letti_pc") or ())[-20:]):
            return None   # la scheda dove lavorava prima, detta dal PC (pc_browser._riprende): non il link che si chiama uguale nella pagina dell'utente
        cosa = re.sub(r"(?i)\.(?:html?|php|aspx?)$", "", unquote(m[2])).replace("-", " ").replace("_", " ")
    suoi = [(n, v[1]) for n, v in elenco.items() if v[0] == "link" and pc_pagina.corto(v[1]) == pc_pagina.corto(cosa)]
    if not suoi:
        return None
    return "pc_browser_clicca", {**{k: v for k, v in a.items() if k in ("mano", "pc", "spiegazione", "mi_aspetto", "serie")}, "mano": a.get("mano") or 1, "numero": suoi[0][0], "nome": suoi[0][1]}


_SCRIVO = re.compile(r"(?i)\b(?:scriv(?:o|ere|erci|iamo)|digit(?:o|are)|inserisco|inserire|cerc(?:o|are)|typ(?:e|ing)|writ(?:e|ing)|enter(?:ing)?|search(?:ing)? for|escrib(?:o|ir)|busc(?:o|ar)|"
                     r"écrire|j'écris|taper|cherch(?:e|er)|schreiben?|eingeben|suchen?|escrev(?:o|er))\b\s*(?:(?:il |la |lo |l'|the |le |el |das |den |o |a )?"
                     r"(?:parola|testo|nome|termine|indirizzo|frase|citt[aà]|word|text|name|term|mot|texte|nom|palabra|texto|nombre|wort|begriff)\s+)?(.{1,160})")
_FRA_VIRGOLETTE = re.compile(r"[\"“«]([^\"”»\n]{1,120})[\"”»]|'([^'\n]{2,120})'(?!\w)")
_FIN_QUI = re.compile(r"[.,;:()\n]|\s(?:nel|nella|nello|nell'|in|sul|sulla|su|e|poi|per|come|and|into|on|to|for|en|dans|et|pour|y|para|im|und|no|na)\s")


def da_scrivere(spiegazione, chiesto) -> str:
    """«Clicco sulla casella di ricerca per scrivere "Sabaudia"»: che cosa ci va lo dice gia' la spiegazione. Un'AI vera ha cliccato sei volte la stessa casella, spiegando ogni volta che
    ci avrebbe scritto Sabaudia (24/12/2026). Senza virgolette vale solo se quelle parole le ha dette l'utente. "" = non lo dice."""
    m = _SCRIVO.search(" ".join(str(spiegazione or "").split())[:400])
    if not m:
        return ""
    if q := _FRA_VIRGOLETTE.match(m[1]):
        return (q[1] or q[2]).strip()
    detto = _FIN_QUI.split(m[1], maxsplit=1)[0].strip()
    if len(detto) > 1 and re.search(r"[A-ZÀ-Þ0-9@]", detto) and re.search(rf"(?<!\w){re.escape(pc_pagina.piano(detto))}(?!\w)", pc_pagina.piano(chiesto)):
        return detto
    # «Scrivere il nome e cognome Giulia Verdolini nel campo obbligatorio»: un solo dato dell'utente, e non «per Giulia» o «di Giulia»
    from . import dato_rimasto   # solo qui: guarda lui l'elenco
    suoi = [d for d in dato_rimasto.dati(chiesto) if re.search(rf"(?i)(?<!\w)(?<!\bdi )(?<!\bper )(?<!\bfor )(?<!\bof )(?<!\bsu )(?<!\bsul ){re.escape(d)}(?!\w)", m[1])]
    return suoi[0] if len(suoi) == 1 else ""


_WIKIPEDIA = re.compile(r"(?i)(?:https?://)?(?:www\.)?wikipedia(?:\.(?:org|com|it))?/?")
_CERCA_LI = re.compile(r"\b[Cc]erca(?:mi|ci)?\s+(?:su wikipedia\s+)?(?:la (?:voce|pagina)\s+(?:di |su )?)?[«\"“]?([A-ZÀ-Þ][\w'’.-]*(?:\s+(?:di|del|della|dei|da|de|d'|[A-ZÀ-Þ][\w'’.-]*)){0,5})")
_ITALIANO = re.compile(r"(?i)\b(?:di|il|lo|la|gli|che|nel|nella|sul|per|con|una|dimmi|cerca|apri|vai|quanti|quante|quanto|qual[ei]?|cos'?e?|perch[eé]|come)\b")


_UN_SITO = re.compile(r"(?i)^(\s*(?:https?://)?(?:www\.)?)([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+)(?=$|[/?#:\s])")
_SITI_DETTI = re.compile(r"(?i)(?<![@\w.-])(?:https?://)?(?:www\.)?((?!\d+\.\d)[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.[a-z]{2,12})(?![\w@-])")
_SITI_NOTI = frozenset("facebook instagram whatsapp telegram google gmail youtube amazon ebay netflix spotify twitter linkedin tiktok pinterest wikipedia outlook microsoft apple paypal booking airbnb trenitalia italotreno "
                       "ryanair easyjet zalando ikea subito idealista immobiliare mediaworld unieuro decathlon repubblica corriere gazzetta ansa meteo ilmeteo poste agenziaentrate inps comune github dropbox".split())


def _come_l_ha_scritto(cosa: str, chiesto) -> str:
    """«corsi-verdolini.test», e l'AI ha aperto «cors-verdolini.test»: non esiste, e a chi l'aveva chiesto ha risposto che il sito non c'e' (24/12/2026). L'indirizzo copiato male torna
    quello scritto dall'utente; se l'utente ha sbagliato un nome famoso («facebok.com») vale quello corretto dall'AI."""
    m = _UN_SITO.match(cosa)
    if not m or not isinstance(chiesto, str):
        return cosa
    suo, detti = m[2].lower(), {x[1].lower() for x in _SITI_DETTI.finditer(chiesto[:4000]) if x[1].rsplit(".", 1)[-1].lower() not in _NON_SITI}
    if not detti or suo.split(".")[-2 if suo.count(".") else 0] in _SITI_NOTI or any(suo == d or suo.endswith("." + d) or d.endswith("." + suo) for d in detti):
        return cosa
    vicini = [d for d in detti if difflib.SequenceMatcher(None, suo, d, autojunk=False).ratio() >= 0.88]
    return cosa[:m.start(2)] + vicini[0] + cosa[m.end(2):] if len(vicini) == 1 else cosa


_NON_SITI = frozenset("txt pdf doc docx xls xlsx ppt pptx csv jpg jpeg png gif zip rar exe msi mp3 mp4 mov html htm md log json xml odt rtf py js".split())


# «https://www.verdolini.it › piscina-3»: i motori di ricerca scrivono cosi' la strada di una pagina, l'AI la ricopia, e il browser rispondeva «indirizzo sbagliato» (30/12/2026, quattro volte con un'AI vera).
_CON_LE_FRECCE = re.compile(r"(?i)\s{0,5}((?:https?://)?(?:[a-z0-9-]{1,63}\.){1,4}[a-z]{2,15})/?((?:\s{0,3}›\s{0,3}[^›\n]{1,120}){1,6})")


def senza_frecce(cosa):
    """La pagina vera, se la strada e' scritta per intero; se no la prima pagina del sito, che c'e' di sicuro."""
    if not isinstance(cosa, str) or "›" not in cosa or not (m := _CON_LE_FRECCE.fullmatch(cosa)):
        return cosa
    pezzi = [p.strip() for p in m[2].split("›") if p.strip()]
    return m[1] + ("/" + "/".join(pezzi) if all(re.fullmatch(r"[\w.~%=&?+-]{1,100}", p) and ".." not in p for p in pezzi) else "")


def indirizzo(cosa, chiesto) -> str:
    """L'indirizzo da aprire. «wikipedia.org» e' la pagina delle lingue: chi scrive in italiano vuole quella italiana, e se ha detto che cosa cercare ci si va diretti."""
    cosa = senza_frecce(_come_l_ha_scritto(str(cosa or ""), chiesto))
    if not _WIKIPEDIA.fullmatch(cosa.strip()) or not isinstance(chiesto, str) or len(_ITALIANO.findall(chiesto)) < min(2, len(chiesto.split()) // 2):
        return cosa
    voce = _CERCA_LI.search(chiesto)
    voce = re.sub(r"(?:\s+(?:di|del|della|dei|da|de|d'))+$", "", voce[1]) if voce else ""
    return "https://it.wikipedia.org/" + (f"w/index.php?search={quote_plus(voce)}" if voce and pc_pagina.piano(voce) != "wikipedia" else "")


_PROGRAMMA = re.compile(r"(?i)gestional|programm|\bexcel\b|\bword\b|blocco note|notepad|calcolatric|\bpaint\b|whatsapp|\bfinestr|\bdesktop\b|cartell|schermo")


def _chiesto(stato: dict) -> str:
    from . import estranei   # solo qui: negozio.py si prova anche coi pochi pezzi che ci sono sul PC

    return estranei.chiesto(stato) or ""


def _guarda_il_sito(stato: dict, a: dict) -> tuple[str, dict] | None:
    """«pc_elementi», e l'ultima cosa toccata e' una pagina nel browser di Jack: vuole rivedere quella. Dalla finestra arrivavano i pulsanti di Chrome, coi numeri di un altro elenco
    (24/12/2026). Se lo richiede subito, o se nella richiesta c'e' anche un programma, si guarda lo schermo."""
    davanti = stato.get("elenco_davanti") or ("",)
    if davanti[0] != "browser" or any(a.get(k) for k in ("cerca", "finestra")) or stato.get("gia_nel_sito") or _PROGRAMMA.search(_chiesto(stato)):
        return None
    stato["gia_nel_sito"] = True
    return "pc_browser_elementi", {**{k: a[k] for k in ("pc", "spiegazione") if a.get(k)}, "mano": _intero(davanti[2]) or 1}


# Dove si va avanti a scrivere, o dove stanno piu' cose insieme: li' quello che c'e' resta.
_SI_CONTINUA = re.compile(r"(?i)\bnot[ae]\b|\bnotes?\b|notiz|descri|beschreib|messag|nachricht|mensaje|mensagem|comment|komment|testo|\btext|editor|appunt|osserv|bemerk|memo|document|\bbody\b|corpo|chat|\bpost\b|"
                          r"^(?:a|to|an|cc|bcc|ccn|para|à)$|destinatar|recipient|empf[äa]nger|\btags?\b|etichett|keyword|parole chiave|hashtag|formula|riga di comando|command")
_UN_VALORE_SOLO = re.compile(r"(?i)^\W*(?:titolo|title|titel|titre|t[íi]tulo|oggetto|subject|betreff|objet|asunto|assunto|nome|name|prezzo|price|preis|prix|precio|preço|data|date|datum|fecha|numero|number)\b")


def _si_continua(campo) -> bool:
    """In questo campo, scrivere di nuovo aggiunge? Nelle note e nei messaggi si'; in «Titolo del post», che ha un titolo solo, no."""
    return bool(_SI_CONTINUA.search(str(campo or ""))) and not _UN_VALORE_SOLO.match(str(campo or ""))


_AGGIUNTA = re.compile(r"^[\s,;.:/\\|+&)\]–-](?!\d)|^\s")
_VUOLE_AGGIUNGERE = re.compile(r"(?i)\b(?:aggiung|aggiunt|accanto a|in coda|dopo il|in piu'|anche il|oltre a|add\b|append|also\b|hinzu|erg[äa]nz|ajout|a[ñn]ad|agreg|acrescent|adicion)")


def _specie(t: str) -> str:
    """Un numero, una mail, una data: due cose della stessa specie nello stesso campo non ci stanno."""
    t = " ".join(str(t).split())
    if re.fullmatch(r"\S+@\S+", t):
        return "mail"
    return "numero" if re.fullmatch(r"[+(€$£]?[\d\s.,:/()€$£%+-]{1,40}", t) and re.search(r"\d", t) else ""


_ANCHE = re.compile(r"\b(?:anche|pure|altr[oaie]|second[oa]|terz[oa]|ulterior[ei]|another|also|second|extra|auch|noch|weitere[nrs]?|zweite[nrs]?|aussi|autre|deuxieme|tambien|otr[oa]|segund[oa]|tambem|outr[oa])\b")
_UNA_COSA_NUOVA = re.compile(r"\b(?:rig[ah]\w*|client\w*|contatt\w*|sched\w*|voc[ei]|articol\w*|prodott\w*|appuntament\w*|event\w*|prenotazion\w*|fattur\w*|record|row|entry|item|contact|customer|product|appointment|kunden?|kontakt|contacto|cliente)\b")
_IL_SUO_NOME = {"mail": ("mail", "email", "indirizz", "address", "correo", "adress"), "numero": ("numer", "telefon", "cellular", "number", "phone", "nummer")}


def _campo_scelto(stato: dict, nome: str, elenco: dict, a: dict) -> tuple[str, str, str]:
    """(tipo, nome, che cosa contiene) del campo dove sta per scrivere."""
    if a.get("numero") or str(a.get("nome") or "").strip():
        return _di_chi(elenco, a, True)[1:]
    qui = next((x[2] for x in [stato.get("clic_nel_campo") or ()] if len(x) > 2 and _CLICCA.get(x[0]) == nome), "")   # senza dire dove: il cursore e' nel campo appena cliccato
    suoi = [v for v in elenco.values() if qui and v[0] == "campo di testo" and pc_pagina.corto(v[1]) == qui]
    return suoi[0] if len(suoi) == 1 else ("", "", "")


def _in_piu(stato: dict, testo: str, campo: str, dentro: str) -> str:
    """«Aggiungi luca@… ai partecipanti della riunione», e nel campo c'e' anna@…: ci vanno tutti e due, e con «scrivi» Anna spariva (25/12/2026). Ritorna tutto quello che il campo deve contenere;
    "" = non e' questo: «aggiungi il contatto Anna, telefono 333…» aggiunge Anna, e li' dentro il numero e' uno solo."""
    che = _specie(testo)
    if not che or len(dentro) >= 60 or {_specie(x) for x in re.split(r"[,;]\s+", dentro.strip(" ,;"))} != {che}:   # piu' lungo di cosi' nell'elenco e' tagliato
        return ""
    chiesto, suo, nomi = pc_pagina.piano(_chiesto(stato)), pc_pagina.piano(testo), pc_pagina.piano(campo).split()
    for m in _VUOLE_AGGIUNGERE.finditer(chiesto):
        if (k := chiesto.find(suo, m.end(), m.end() + 140)) < 0:
            continue
        in_mezzo = re.sub(r"^\w+", "", chiesto[m.end():k])
        if re.search(r"[,;.!?]", in_mezzo) or len(in_mezzo.split()) > 8 or _UNA_COSA_NUOVA.search(in_mezzo):
            continue
        parole = re.findall(r"[^\W\d]{4,}", in_mezzo)
        suo_nome = any(n.startswith(p[:max(4, len(p) - 1)]) for p in parole for n in nomi)
        if suo_nome or not re.fullmatch(r"\d{1,3}", suo) and (not in_mezzo.strip() or _ANCHE.search(in_mezzo) or any(p.startswith(_IL_SUO_NOME[che]) for p in parole)):   # «aggiungi 2 bambini»: quello e' quanti sono
            return dentro if suo in pc_pagina.piano(dentro) else dentro.rstrip(" ,;") + ("; " if ";" in dentro else ", ") + " ".join(testo.split())
    return ""


_CAMBIA = re.compile(r"\b(?:cambi|sostitu|corregg|modific|riscriv|rimpiazz|al posto d|replac|chang|correct|rewrit|ersetz|korrig|uberschreib|remplac|corrig|reemplaz|reescrib|substitu)\w{0,10}"
                     r"((?:[ \t'’\"«]{1,3}(?!(?:nel\w{0,3}|in|a|su|sul|sul[lt][aeo]|sui|al|ai|all[aeo]|agli|to|on|into|im|ins?|dans|en|com|con)\b)\w{1,20}){1,4})")


# «Ha cambiato casa: l'indirizzo di spedizione adesso è via Verdi 3», «il nuovo indirizzo è…»: il valore di prima non vale piu'
_ADESSO_E = re.compile(r"\b((?:\w{1,20}[ '’]{1,2}){1,5})(?:(?:adesso|ora|now|jetzt|maintenant|ahora|agora) (?:e|sono|is|are|ist|sind|est|sont|es|son|sara|diventa)|(?:e|is|ist|est|es) (?:adesso|ora|now|jetzt|maintenant|ahora|agora|diventat[oa]|cambiat[oa]))\b"
                       r"|\b(?:nuov[oaie]|new|neue\w?|nouve\w{1,3}|nuev[oa]s?|nov[oa]s?) ((?:\w{2,20} ?){1,3})")


def _da_cambiare(stato: dict, campo: str, dentro: str, testo: str) -> bool:
    """«Cambia la descrizione in Filtro olio»: quella di prima va via (25/12/2026: ci finiva attaccata). Non «cambia il telefono, e nelle note scrivi…», ne' se ha detto «aggiungi»; e una
    nota lunga non sparisce per due parole: nell'elenco ce n'e' solo l'inizio (60 lettere), il resto nessuno l'ha letto."""
    chiesto, suoi = pc_pagina.piano(_chiesto(stato)), [p[:max(3, min(6, len(p) - 1))] for p in re.findall(r"[^\W\d_]{3,}", pc_pagina.piano(campo))]
    if not suoi or len(dentro) >= 58 or len(dentro) > 3 * len(testo.strip()) or _AGGIUNTA.match(testo) or _VUOLE_AGGIUNGERE.search(chiesto) or pc_pagina.corto(campo) == stato.get("scritto_nel"):
        return False
    return any(p.startswith(tuple(suoi)) for come in (_CAMBIA, _ADESSO_E) for m in come.finditer(chiesto) for p in re.findall(r"\w+", " ".join(x for x in m.groups() if x)))


_INVECE_DI = r"(?:invece (?:di|del|dell[ao']|che)|al posto (?:di|del|dell[ao'])|anziche|e non|non piu|instead of|rather than|not|statt|anstelle(?: von)?|nicht|au lieu d[eu']|plutot que|et non|pas|en (?:lugar|vez) de|y no|em vez de|no lugar de|e nao)"
_DIVENTA = r"(?:con|in|a|diventa|deve (?:diventare|essere)|adesso (?:e|e')|ora (?:e|e')|metti(?:ci)?|with|to|by|into|becomes|mit|durch|zu|par|avec|por|con|->|→|=>)"


def _al_posto_di_quello(stato: dict, dentro: str, testo: str) -> bool:
    """«Nel bigliettino metti Buon compleanno Pina invece di Auguri Pina», e nel campo c'e' «Auguri Pina»: quello va via, l'ha detto lui (25/12/2026: sono partiti tutti e due)."""
    suo, nuovo, chiesto = pc_pagina.piano(dentro), pc_pagina.piano(testo), pc_pagina.piano(_chiesto(stato))[:6000]
    if len(re.sub(r"\W", "", suo)) < 3 or len(dentro) >= 58 or not nuovo or _VUOLE_AGGIUNGERE.search(chiesto):
        return False
    virgolette = "[\\s\"'«»“”‘’:,]{1,4}"
    return bool(re.search(rf"\b{_INVECE_DI}{virgolette}{re.escape(suo)}(?!\w)", chiesto) or re.search(rf"(?<!\w){re.escape(suo)}{virgolette}{_DIVENTA}{virgolette}{re.escape(nuovo[:60])}", chiesto))


def _al_posto(stato: dict, nome: str, elenco: dict, a: dict) -> bool:
    """«cambia il numero di Anna: adesso e' 333 5550142»: nel campo c'era gia' quello vecchio, e con «scrivi» e' diventato «333 5550101333 5550142», salvato e detto fatto (24/12/2026).
    In un campo di una riga che ha gia' un valore, scrivere vuol dire metterci questo al suo posto."""
    testo = str(a.get("testo") or "")
    if a.get("sostituisci") or a.get("file") or not testo.strip() or _AGGIUNTA.match(testo) or stato.get("scrittura_a_meta"):
        return False
    tipo, suo, dentro = _campo_scelto(stato, nome, elenco, a)
    if tipo in _CAMPI and dentro.strip() and (parole_pc.di_ricerca(suo) or _da_cambiare(stato, suo, dentro, testo) or _al_posto_di_quello(stato, dentro, testo)):   # una ricerca nuova non e' il seguito di quella di prima
        return True
    if "\n" in testo or tipo != "campo di testo" or not dentro.strip() or _si_continua(suo):
        return False
    if _specie(dentro) and _specie(dentro) == _specie(testo):
        return True
    if len(dentro.split()) > 4 or len(dentro) > 60 or _VUOLE_AGGIUNGERE.search(_chiesto(stato)):   # «al cognome aggiungi Rossi»: quello che c'e' resta
        return False
    return pc_pagina.corto(suo) != stato.get("scritto_nel") or pc_pagina.piano(testo).startswith(pc_pagina.piano(dentro))


_VIA_QUELLO_DI_PRIMA = re.compile(r"\b(?:cancell\w*|svuot\w*|elimin\w*|via tutto|da capo|da zero|al posto d\w*|invece d\w*|sostitu\w*|rimpiazz\w*|riscriv\w*|delete|clear|erase|replace|instead|overwrite|rewrite|losch\w*|ersetz\w*|statt|efface\w*|"
                                  r"remplac\w*|borra\w*|reemplaz\w*|apag\w*|substitu\w*)\b")


def _si_perderebbe(stato: dict, tipo: str, campo: str, dentro: str, testo: str) -> bool:
    """«Aggiungi uova in fondo alla lista», e l'AI scrive «uova» con «sostituisci»: il resto della lista spariva, e la risposta era «Ho aggiunto uova» (25/12/2026). Se nel testo nuovo c'e'
    anche quello di prima, lo ha riscritto tutto lei, e va bene."""
    if tipo not in _CAMPI or parole_pc.di_ricerca(campo) or tipo != "area di testo" and not _si_continua(campo):
        return False
    di_prima, chiesto = re.findall(r"\w+", pc_pagina.piano(dentro))[:4], pc_pagina.piano(_chiesto(stato))
    if not di_prima or " ".join(di_prima) in " ".join(re.findall(r"\w+", pc_pagina.piano(testo))) or _VIA_QUELLO_DI_PRIMA.search(chiesto):
        return False
    if lavoro_pc.da_aggiungere(chiesto):
        return True
    suoi = [p[:max(3, min(6, len(p) - 1))] for p in re.findall(r"[^\W\d_]{3,}", pc_pagina.piano(campo))]   # «alle note di Anna aggiungi…», e il campo e' «Note»
    return bool(suoi) and bool(re.search(r"\b(?:aggiung|add\b|append|hinzu|ajout|anad|agreg|acrescent|adicion)", chiesto)) and any(p.startswith(tuple(suoi)) for p in re.findall(r"\w+", chiesto))


def _resta(stato: dict, tipo: str, campo: str, dentro: str, testo: str) -> bool:
    """«clicca Note, testo: vuole la fattura», e nelle note c'e' gia' scritto altro: quello non si cancella, il testo nuovo gli va in coda (25/12/2026: un clic con un testo riscriveva
    tutto). Lo stesso se l'utente ha detto «aggiungi». Un numero o una mail nuovi invece vanno al posto di quelli vecchi."""
    if _specie(dentro) and _specie(dentro) == _specie(testo) or parole_pc.di_ricerca(campo) or _da_cambiare(stato, campo, dentro, testo) or _al_posto_di_quello(stato, dentro, testo):
        return False
    return tipo == "area di testo" or bool(_si_continua(campo) or _AGGIUNTA.match(testo) or _VUOLE_AGGIUNGERE.search(_chiesto(stato)))


def _il_testo_nel_nome(stato: dict, elenco: dict, nome) -> str:
    """Il nome non e' di niente che ci sia nell'elenco, ed e' una cosa detta dall'utente: e' quello che voleva scriverci. "" = non e' questo il caso."""
    detto = _senza_tipo(nome).strip()
    corto = pc_pagina.corto(detto)
    if len(detto) < 2 or _SOLO_NUMERO.match(detto) or any(corto in pc_pagina.piano(v[1]) or pc_pagina.corto(v[1]) and pc_pagina.corto(v[1]) in corto for v in elenco.values()):
        return ""
    return detto if re.search(rf"(?<!\w){re.escape(pc_pagina.piano(detto))}(?!\w)", pc_pagina.piano(_chiesto(stato))) else ""


def _voce_di(stato: dict, nome: str, elenco: dict, a: dict) -> dict:
    """«clicca Ceramica», e Ceramica e' una voce del menu a tendina «Corso», ancora chiuso: {"numero", "nome", "testo"} per sceglierla. In una fila di gesti ci si fermava, e l'AI rifaceva la
    stessa fila (25/12/2026). {} = c'e' un pulsante che si chiama cosi', o le tendine con quella voce sono piu' d'una."""
    voce = pc_pagina.piano(_senza_tipo(a.get("nome")))
    suo_n = _intero(a.get("numero"))   # «scegli 3» nella voce 6, che e' «In quanti siete?»: il 3 e' una sua voce (27/12/2026, con un'AI vera: venti domande per una tendina)
    if not voce or len(voce) < 2 and not (suo_n in elenco and elenco[suo_n][0] == "menu a tendina") or any(pc_pagina.piano(v[1]) == voce for v in elenco.values()):
        return {}
    voci = scelte(stato, nome, a)
    tendine = [(n, v[1], next((x for x in [*(voci.get(pc_pagina.piano(v[1])) or []), v[2]] if pc_pagina.piano(x) == voce), "")) for n, v in elenco.items() if v[0] == "menu a tendina"]
    con_lei = [t for t in tendine if t[2]]
    if not con_lei:   # «Interno 6 - Testa Bruno»: il nome della tendina, e poi la voce (25/12/2026: «non c'e' in questa finestra», quattro volte)
        for n, suo, _v in tendine:
            campo = pc_pagina.piano(suo)
            resto = voce[len(campo):].strip(" :=«»\"'-") if campo and voce.startswith(campo) and voce[len(campo):len(campo) + 1] in (" ", ":") else ""
            sue = voci.get(campo) or []
            if resto and (sua := next((x for x in sue if pc_pagina.piano(x) == resto), "") or pc_pagina.voce_detta(sue, resto, suo)):
                con_lei.append((n, suo, sua))
    if len(con_lei) > 1 or len(voce) < 2:
        con_lei = [t for t in con_lei if t[0] == suo_n]
    return {"numero": con_lei[0][0], "nome": con_lei[0][1], "testo": con_lei[0][2]} if len(con_lei) == 1 else {}


_NUMERO_E_CELLE = re.compile(r"\s{0,3}(\d{1,4})\s{0,3}[|.)–-]\s{0,3}(\S.{0,400})$")


def _riga_col_numero(elenco: dict, detto, numero: int = 0) -> int:
    """«18 | Elsa Monti | La locandiera | E5, E6»: il 18 e' il numero che la riga ha nell'elenco, messo al posto della sua prima casella («110»). Per il PC quel nome non c'era, e l'AI ci ha riprovato
    due volte (26/12/2026). 0 = no: o c'e' una riga che comincia proprio con 18."""
    m = _NUMERO_E_CELLE.match(str(detto or ""))
    celle = lambda t: [x for x in (pc_pagina.piano(c) for c in t.split("|")) if x]  # noqa: E731
    if not m or (n := int(m[1])) not in elenco or numero not in (0, n) or elenco[n][0] not in ("riga", "voce di elenco", "voce") or "|" not in elenco[n][1]:
        return 0
    dette, tutte = celle(m[2]), {k: celle(v[1]) for k, v in elenco.items() if v[0] == elenco[n][0] and "|" in v[1]}
    if not dette or len(dette) == 1 and len(dette[0]) < 4 or any(c and c[0].lstrip("0") == str(n) for c in tutte.values()):
        return 0
    return n if len(set(dette) & set(tutte[n])) == len(set(dette)) else 0


_SI_PREME = ("pulsante", "voce di menu", "link", "scheda", "icona")
_CLICCO = re.compile(r"^(?:(?:ora|adesso|poi|quindi)\s)?(?:(?:clicc\w{1,4}|prem\w{1,4}|us\w{1,3}|click|press|tap)\s)?(?:(?:su|sul|sulla|sull|il|la|lo|l|on|the)\s){0,2}")
_COME_SI_CHIAMA = r"(?:pulsante|bottone|tasto|scheda|menu|voce|link|collegamento|comando|button|tab|item)"


def _simili(una: str, altra: str) -> bool:
    """«pagata» e «pagamento», «segno» e «segna»: le prime lettere uguali, almeno quattro e tre quinti della piu' corta."""
    n = next((i for i, (x, y) in enumerate(zip(una, altra)) if x != y), min(len(una), len(altra)))
    return una == altra or n >= 4 and n >= 0.6 * min(len(una), len(altra))


def _lo_nomina(piana: str, detto: list[str], nome: str) -> bool:
    """«Segna la quota di Conti come pagata» nomina «Segna come pagata»: tutte le sue parole, in fila. Un nome di una parola sola vale fra virgolette, dopo «pulsante», o se apre la frase («Salva le modifiche»)."""
    sue = re.findall(r"\w+", pc_pagina.piano(nome[:80]))
    if not sue or len(sue) > 6 or not any(len(p) >= 4 for p in sue):
        return False
    if len(sue) == 1:
        prima = re.findall(r"\w+", _CLICCO.sub("", " ".join(detto)))[:1]
        return bool(prima) and _simili(prima[0], sue[0]) or bool(re.search(rf"[«\"“*'‘]{{1,2}}{re.escape(sue[0])}[.…»\"”*'’]|\b{_COME_SI_CHIAMA} {re.escape(sue[0])}\b", piana))
    dove = 0
    for p in sue:
        i = next((i for i in range(dove, len(detto)) if detto[i] == p or len(p) >= 4 and _simili(detto[i], p)), -1)
        if i < 0:
            return False
        dove = i + 1
    return True


_NON_ADESSO = re.compile(r"\b(?:senza|non|evit\w*|prima|poi|dopo|cosi|invece|without|not|don|before|then|after|avoid|ohne|nicht|bevor|dann|sans|pas|avant|puis|sin|no|antes|luego|sem|nao|depois)\b")


def _il_suo_numero(elenco: dict, a: dict) -> int:
    """Il numero di quello che dice di voler premere, se quello che ha dato e' di un altro: contava una riga in piu', e invece di «Segna come pagata» premeva «Togli il pagamento» (26/12/2026). 0 = va bene il suo."""
    n, spiega = _intero(a.get("numero")), pc_pagina.piano(str(a.get("spiegazione") or "")[:300])
    detto = re.findall(r"\w+", spiega)[:60]
    if n not in elenco or elenco[n][0] not in _SI_PREME or not detto or _NON_ADESSO.search(spiega) or any(a.get(k) for k in ("nome", "testo", "voce", "doppio", "x")) or _lo_nomina(spiega, detto, elenco[n][1]):
        return 0
    prima = next(iter(re.findall(r"\w{4,}", pc_pagina.piano(elenco[n][1]))), "")
    if not prima or any(len(p) >= 4 and _simili(p, prima) for p in detto):
        return 0
    inizi = {p[:2] for p in detto}
    sue = [k for k, v in elenco.items() if k != n and v[0] in _SI_PREME and pc_pagina.piano(v[1][:12]).lstrip(" «\"'“(*")[:2] in inizi and _lo_nomina(spiega, detto, v[1])]
    lungo = max((len(elenco[k][1]) for k in sue), default=0)
    sue = [k for k in sue if len(elenco[k][1]) == lungo]   # «Salva» e «Salva e chiudi»: vale quello detto per intero
    return sue[0] if len(sue) == 1 else 0


def intendi(stato: dict, nome: str, argomenti: dict, dopo: dict | None = None) -> tuple[str, dict]:
    """(lo strumento, i suoi dati) come li intendeva l'AI. «dopo»: i dati del gesto seguente, dentro una fila."""
    if nome == "pc_elementi" and isinstance(argomenti, dict):
        return _guarda_il_sito(stato, argomenti) or (nome, argomenti)
    if nome != "pc_browser_elementi":
        stato.pop("gia_nel_sito", None)
    if nome == "pc_browser_apri" and isinstance(argomenti, dict):
        return _un_link_della_pagina(stato, argomenti) or (nome, argomenti)
    if nome not in _CLICCA and nome not in _CLICCA.values() or not isinstance(argomenti, dict):
        return nome, argomenti
    if nome in _CLICCA and not any(argomenti.get(k) for k in ("testo", "voce", "doppio", "x", "mi_aspetto")) and _di_chi(_elenco(stato, nome, argomenti), argomenti, True)[1] in (*_CAMPI, ""):
        # Se quello che clicca non e' nell'elenco (lo copre un riquadro) il testo va avanti lo stesso: il PC lo usa solo se e' un campo.
        if (detto := da_scrivere(argomenti.get("spiegazione"), _chiesto(stato))) and pc_pagina.corto(detto) != pc_pagina.corto(_senza_tipo(argomenti.get("nome"))):
            argomenti = {**argomenti, "testo": detto}
    elenco, a = _elenco(stato, nome, argomenti), dict(argomenti)
    if not elenco:
        return nome, argomenti
    if suo := _il_suo_numero(elenco, a):
        a.update(numero=suo, nome=elenco[suo][1])
    testo, numero = str(a.get("testo") or "").strip(), _intero(a.get("numero"))
    if m := _SOLO_NUMERO.match(str(a.get("nome") or "")):
        detto = int(m[1])
        if detto in elenco and (numero == detto or not numero and _e_un_numero(elenco, str(detto), testo)):
            a.update(numero=detto, nome=elenco[detto][1])
    elif not numero and (m := _COL_NUMERO.match(str(a.get("nome") or ""))) and int(m[1]) in elenco and pc_pagina.piano(elenco[int(m[1])][1]) == pc_pagina.piano(_nome(_senza_tipo(a["nome"]))):
        a["numero"] = int(m[1])   # «5. campo di testo: Telefono», tutta la riga
    elif sua := _riga_col_numero(elenco, a.get("nome"), numero):
        a.update(numero=sua, nome=elenco[sua][1])
    if nome in _CLICCA.values():
        tipo, suo, dentro = _campo_scelto(stato, nome, elenco, a)
        if tipo in _CAMPI and (insieme := _in_piu(stato, str(a.get("testo") or ""), suo, dentro)):
            a.update(testo=insieme, sostituisci=True)
        elif tipo in _CAMPI and len(dentro) < 58 and pc_pagina.tutto_intero(a.get("testo"), dentro):   # di quello piu' lungo qui c'e' solo l'inizio
            a["sostituisci"] = True
        elif a.get("sostituisci") and _si_perderebbe(stato, tipo, suo, dentro, str(a.get("testo") or "")):
            a.pop("sostituisci")
        elif _al_posto(stato, nome, elenco, a):
            a["sostituisci"] = True
        if tipo == "menu a tendina" and (sua := pc_pagina.voce_detta([*(scelte(stato, nome, a).get(pc_pagina.piano(suo)) or []), dentro], a.get("testo"), suo)):
            a["testo"] = sua   # «6» e' «6 - Testa Bruno»
    if nome in _CLICCA and not testo and not a.get("doppio") and a.get("acceso") is not False and (sua := _voce_di(stato, nome, elenco, a)):
        return _CLICCA[nome], {**{k: v for k, v in a.items() if k not in ("tasto", "acceso", "voce")}, **sua}
    if nome in _CLICCA and not testo and numero in elenco and elenco[numero][0] in SI_SCRIVE and (scritto := _il_testo_nel_nome(stato, elenco, a.get("nome"))):
        testo = scritto   # {"numero": 11, "testo": "333 5550188"}, e l'11 e' «Telefono»: vuole scriverlo li'
        a.update(nome=elenco[numero][1], testo=scritto)
    if numero in elenco and not str(a.get("nome") or "").strip() and elenco[numero][1]:   # solo il numero: che cos'era lo sa questo elenco, anche se intanto il menu si e' richiuso
        a["nome"] = elenco[numero][1]
    if nome in _CLICCA and not a.get("doppio") and str(a.get("tasto") or "").lower()[:5] not in ("destr", "right"):
        _n, tipo, suo, dentro = _di_chi(elenco, a, bool(testo))
        aspetta = str(a.get("mi_aspetto") or "").strip()
        if tipo in ("casella", "scelta") or si_spunta(a.get("nome")):
            a = _una_spunta(a, tipo, suo, aspetta)
            if (tipo or "casella") == "casella" and a.get("acceso") is not False and _mai_quella(stato, suo or _senza_tipo(a.get("nome"))):   # «le novità non mandarmele»: un clic lì puo' solo toglierla
                a = {k: v for k, v in a.items() if k != "mi_aspetto"} | {"acceso": False}
            return nome, a
        testo = testo or str(a.get("voce") or "") if tipo == "menu a tendina" else testo
        if tipo == "menu a tendina" and not testo and aspetta and not (dopo and pc_pagina.piano(dopo.get("nome")) == pc_pagina.piano(aspetta)):
            testo = aspetta   # «clicca Persone, mi aspetto 4»: vuole il 4
            a.pop("mi_aspetto", None)
        if tipo == "menu a tendina" and not testo and dopo and suo:   # «clicca Corso», e subito dopo «clicca Ceramica»: la tendina si apre solo per sceglierla
            testo = next((x for x in scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if pc_pagina.piano(x) == pc_pagina.piano(dopo.get("nome")) != ""), "")
        if tipo == "menu a tendina" and not testo and suo:   # «Sceglie 3 dalla tendina»: la voce l'ha detta spiegando il clic (27/12/2026)
            spiega = f" {pc_pagina.piano(re.sub(r'[^\w]+', ' ', str(a.get('spiegazione') or '')[:200]))} "
            nel_nome = f" {pc_pagina.piano(re.sub(r'[^\w]+', ' ', suo))} "
            dette = [x for x in scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [] if (p := pc_pagina.piano(re.sub(r"[^\w]+", " ", x)).strip()) and f" {p} " in spiega and f" {p} " not in nel_nome]
            if len(dette) == 1 and re.search(r" (?:sceg\w*|selezion\w*|imposto?|mett\w*|choose|select|pick|set|wahl\w*|choisi\w*|elij\w*|escolh\w*) ", spiega):
                testo = dette[0]
        if tipo in SI_SCRIVE and testo and pc_pagina.piano(testo) != pc_pagina.piano(suo):
            a = {k: v for k, v in a.items() if k not in ("doppio", "tasto", "acceso", "voce")}
            a["testo"] = testo if tipo != "menu a tendina" else pc_pagina.voce_detta([*(scelte(stato, nome, a).get(pc_pagina.piano(suo)) or []), dentro], testo, suo) or testo
            if dentro and tipo in _CAMPI and (insieme := _in_piu(stato, testo, suo, dentro)):
                a.update(testo=insieme, sostituisci=True)
            elif dentro and tipo in _CAMPI and a.get("sostituisci") is None and not _resta(stato, tipo, suo, dentro, str(argomenti.get("testo") or testo)):
                a["sostituisci"] = True   # riempire un campo gia' pieno vuol dire metterci questo, non aggiungerlo in fondo
            return _CLICCA[nome], a
    return nome, a


def _mai_quella(stato: dict, casella) -> bool:
    """Una casella che l'utente ha detto di non volere, con parole sue."""
    from . import estranei, spunte   # solo qui: quasi nessun gesto e' una casella
    return bool(str(casella or "").strip()) and spunte.non_la_vuole(casella, estranei.detto_da_lui(stato))


_SPUNTA = re.compile(r"(?i)^\s{0,3}(?:\d{1,3}\.\s{0,2})?(?:casella|scelta)\s?:")


def si_spunta(nome) -> bool:
    """«casella: Mandatemi le novità»: detta cosi' non e' il pulsante che manda, anche se comincia allo stesso modo."""
    return bool(_SPUNTA.match(str(nome or "")))


def _una_spunta(a: dict, tipo: str, suo: str, aspetta: str) -> dict:
    """Un clic su una casella. «Mi aspetto: deselezionata» e' come deve restare lei: lo si chiede cosi' al PC, che se e' gia' a posto non la tocca. E «Mandatemi le novità», «Prenoto anche il pranzo»,
    «Confermo di aver letto» cominciano come il pulsante che chiude: spuntarle valeva come averlo premuto, e il lavoro risultava finito (26/12/2026)."""
    a, casella = dict(a), tipo == "casella" or not tipo and re.match(r"(?i)^\s{0,3}(?:\d{1,3}\.\s{0,2})?casella", str(a.get("nome") or "")) is not None
    if aspetta and (come := pc_pagina.stato_atteso(aspetta, suo or _senza_tipo(a.get("nome")))) is not None and (come or casella) and a.get("acceso") in (None, come):   # una scelta tonda non si toglie: se ne prende un'altra
        a["acceso"] = come
        a.pop("mi_aspetto", None)
    from . import fine_lavoro, ha_risposto   # solo qui: si appoggiano a questo
    if tipo and suo and not si_spunta(a.get("nome")) and (ha_risposto.finale(suo) or fine_lavoro._CHIUDE.search(suo)):
        a["nome"] = f"{tipo}: {suo}"
    return a


def dove_scrivere(stato: dict, nome: str, a: dict) -> dict:
    """«scrivi 333 5550142, nome Telefono», senza il numero: il nome si perdeva, il testo finiva dov'era il cursore («Nome»), e la rubrica l'ha salvato cosi' (25/12/2026). Qui diventa il
    campo dell'elenco che ha davanti."""
    if nome not in _CLICCA.values() or not isinstance(a, dict) or a.get("serie"):
        return a
    elenco = _elenco(stato, nome, a)
    if not _intero(a.get("numero")) and not str(a.get("nome") or "").strip():
        a = _in_coda(stato, elenco, a)
    elif not _intero(a.get("numero")):
        numero, tipo, suo, _dentro = _di_chi(elenco, a, True)
        a = {**a, "numero": numero, "nome": suo} if tipo in SI_SCRIVE else a
    return _in_cima(stato, nome, elenco, a)


# «scrivi qui», «sotto a latte», «in cima»: il posto l'ha scelto lui, o lo cerca l'AI coi tasti.
_UN_POSTO_SUO = re.compile(r"\b(?:qui|qua|dove (?:c'e'|ho|sta|e'|si trova)|cursore|in cima|all'inizio|in alto|per prim[oa]|come prim[oa]|sotto (?:a|il|la|lo|l'|i|gli|le)|sopra|prima d[ei]\w*(?! (?:chiud|salv|stamp|mand|invi)\w*)|dopo(?! (?:salv|chiud|stamp|mand|invi|apri|dimmi|fammi|legg|rilegg|controll|torna)\w*)|accanto|"
                           r"tra |fra |in mezzo|al posto|here|cursor|at the (?:top|beginning|start)|on top|before(?! (?:closing|saving))|after(?! that)|below|above|under|between|next to|dove sto|davanti a|(?:nell'|all')oggetto|(?:alla|nella|sulla) (?:prima|seconda|terza|quarta|quinta|sesta|ultima|penultima|stessa)?\s?riga|(?:to|in|on) the (?:\w+ )?line|hier|oben|anfang|vor|nach|unter|uber|zwischen|ici|debut|"
                           r"avant|apres|sous|dessus|entre|aqui|principio|arriba|antes|despues|debajo|encima|inicio|depois|embaixo|acima)\b")


_VA_IN_CIMA = re.compile(r"\b(?:in cima|all'inizio|in testa|per prim[oa]|come prim[oa]|at the (?:very )?(?:top|beginning|start)|on top|(?:as the )?first line|ganz oben|oben|am anfang|en haut|au debut|en tete|arriba del todo|al principio|"
                          r"al inicio|no topo|no inicio|no comeco)\b|\b(?:un|il|una|la|a|an|the|ein|eine|einen|die|une|le|el|um|o|l')\s?(?:titolo|intestazione|premessa|title|heading|header|uberschrift|titre|en-?tete|titulo|encabezado|cabecalho)\b"
                          r"(?!\s+(?:d[aeio]l?l?[aeio]?|d[aeo]s?|du|of|from|von|vom|der|des)\b)(?!\s+d')")   # «il titolo della canzone» e' una voce come le altre


def _in_cima(stato: dict, nome: str, elenco: dict, a: dict) -> dict:
    """«Aggiungi un titolo alla lettera che ho aperto»: va in cima, e finiva in fondo; con «sostituisci» spariva tutta la lettera (25/12/2026). Il cursore ce lo porta il PC."""
    testo = str(a.get("testo") or "")
    if a.get("file") or a.get("al_posto_di") or not testo.strip() or stato.get("testo_scritto") or stato.get("scrittura_a_meta"):
        return a
    chiesto = pc_pagina.piano(_chiesto(stato))
    if not _VA_IN_CIMA.search(chiesto) or not re.search(r"\b(?:aggiung|mett|inseri|scriv|add\b|put\b|insert|hinzu|ajout|mets|anad|agreg|pon|acrescent|adicion|coloc)", chiesto) or _VIA_QUELLO_DI_PRIMA.search(chiesto):
        return a
    tipo, _suo, dentro = _campo_scelto(stato, nome, elenco, a)
    di_prima = re.findall(r"\w+", pc_pagina.piano(dentro))[:4]
    if tipo != "area di testo" or not di_prima or " ".join(di_prima) in " ".join(re.findall(r"\w+", pc_pagina.piano(testo))):
        return a
    return {**{k: v for k, v in a.items() if k != "sostituisci"}, "in_cima": True}


def _in_coda(stato: dict, elenco: dict, a: dict) -> dict:
    """«Aggiungi uova alla lista che ho aperto nel blocco note», e l'AI scrive senza dire dove: un file appena aperto ha il cursore in cima, e «uova» finiva davanti alla prima riga
    (25/12/2026). Se la finestra ha un testo solo, e ha gia' qualcosa, si scrive li': il PC porta il cursore in fondo."""
    if a.get("file") or a.get("al_posto_di") or not str(a.get("testo") or "").strip() or stato.get("clic_nel_campo") or stato.get("testo_scritto") or stato.get("scrittura_a_meta"):
        return a
    chiesto = pc_pagina.piano(_chiesto(stato))
    suoi = [(n, v) for n, v in elenco.items() if v[0] in SI_SCRIVE]
    cima = bool(_VA_IN_CIMA.search(chiesto))
    if a.get("sostituisci") and not cima:
        if len(suoi) != 1 or not _si_perderebbe(stato, *suoi[0][1][:3], str(a["testo"])):
            return a
        a = {k: v for k, v in a.items() if k != "sostituisci"}
    if len(suoi) != 1 or suoi[0][1][0] not in _CAMPI or not suoi[0][1][2].strip() or not _VUOLE_AGGIUNGERE.search(chiesto) or _UN_POSTO_SUO.search(chiesto) and not cima:
        return a
    return {**a, "numero": suoi[0][0], **({"nome": suoi[0][1][1]} if suoi[0][1][1] and "senza nome" not in suoi[0][1][1] else {})}


def tanti_campi(stato: dict) -> bool:
    """La finestra davanti ha piu' di un campo, e il cursore non ce l'ha appena messo un clic: un nome che nell'elenco non c'e' lo cerca il PC, che non scrive niente se non lo trova. Con un
    campo solo il cursore basta: «Blocco note» detto al posto di «Editor di testo». Con una tabella davanti no: «Telefono» e' una colonna, «B7» la casella di un foglio."""
    chi = stato.get("elenco_davanti") or ("",)
    voci = [v[0] for v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).values()] if chi[0] == "schermo" and not stato.get("clic_nel_campo") else []
    return sum(t in SI_SCRIVE for t in voci) > 1 or "riga" in voci


def tipo(stato: dict, dove: str, mano, a: dict) -> str:
    """Che cos'e' quello di cui parla un passo («scelta», «campo di testo»…), secondo l'elenco che Jack ha davanti. "" = non si sa."""
    nome = "pc_browser_clicca" if dove == "browser" else "pc_clicca_elemento"
    return _di_chi(_elenco(stato, nome, {"mano": mano}), a, False)[1]


# «Aggiungi uova», «continua la lettera», «correggi gli appunti», «nella lista», «scrivi qui»: vuole proprio il testo che c'e' gia'. «Scrivi la spesa e aggiungi il pane» no: e' tutta roba nuova.
# (Qui le parole arrivano senza accenti: «gia», «piu», «c'e».)
_PROPRIO_QUELLO = re.compile(
    r"^(?:(?!\b(?:scriv|write|type|schreib|ecri|escrib|escrev)).)*\b(?:aggiung|aggiunt|accod|continu|prosegu|append|add\b|go on\b|hinzu|erganz|weiter|ajout|anad|agreg|sigue|acrescent|adicion)|"
    r"^(?:(?!\b(?:scriv|segn|mett|inserisc|write)).)*\b(?:scriv|segn|mett|inserisc|write)\w* (?:pure|anche|also)\b|"
    r"\b(?:(?:li sotto|qui|qua|here|hier|ici|aqui)|(?:scriv|mett|inserisc)\w* (?:in fondo|in coda|alla fine|in cima|all['’]inizio)|(?:in fondo|in coda|alla fine|in cima|all['’]inizio),? (?:ci |mi )?(?:scriv|mett|inserisc)\w*|"
    r"(?:write|type|put) (?:at|on) (?:the )?(?:top|bottom|end)|(?:sotto|dopo) (?:a |all['’]|l['’])?(?:quell\w+|ultim\w+)|(?:under|after|below) (?:what|the last|that)|(?:scriv|mett|inserisc|aggiung)\w* (?:un[ao]? |un['’]|altr[ei] |due |tre |qualche |le |la )?(?:altr[ao] )?(?:rig(?:a|he)|voc[ei]|cos[ae]|parol[ae]) in piu|"
    r"(?:blocco note|notepad|fogli[oa]|not[ae]|list[ae]|testo|appunt[oi]|elenco|lettera|file|quell[oa]|programma|finestra) (?:(?:che|e|ho|avevo|li) ){0,3}gia (?:apert|scritt|iniziat|cominciat)\w*|"
    r"(?:notepad|notes?|lists?|text|file|one|window) (?:(?:that|is|i|i['’]ve|have) ){0,3}already (?:open|written|started)|"
    r"(?:corregg|modific|cambi|traduc|complet|finisc|continu|sistem|legg)\w* (?:(?:il|lo|la|l['’]|i|gli|le|quell\w+|quest\w+) ?)?(?:mi[aeo] |miei )?(?:testo|testi|nota|note|lista|liste|appunt[oi]|elenc[oh]\w*|lettera|foglio|scritt\w+)|"
    r"(?:nell[ae'’]|nel|nei|negli|all[ae'’]|al|ai|agli|sull[ae'’]|sul|sui) ?(?:mi[aeo] |miei |stess[aoe] |solit[aoei] |vecchi[aoe]? )?(?:nota|note|lista|appunt[oi]|elenco|lettera|testo|foglio)(?! (?:nuov|bianc|vuot))|"
    r"(?:nota|note|lista|appunt[oi]|elenco|testo|foglio) (?:di (?:ieri|prima)|dell['’]altr[ao]|che (?:ho|avevo|c['’]e|c['’]era|stavo|sto))|quell[oa] (?:di (?:ieri|prima)|che (?:ho|avevo|c['’]e|c['’]era))|"
    r"(?:correct|fix|edit|change|translate|finish|complete|continue) (?:my|the|that|this) (?:text|note|notes|list|letter)|(?:to|in|on) (?:my|the|that) (?:note|notes|list|letter|text)|"
    r"(?:zu|in) (?:meiner|der) (?:notiz|liste)|(?:a|dans) (?:ma|la) (?:note|liste)|(?:a|en) (?:mi|la) (?:nota|lista)|na (?:minha )?(?:nota|lista))\b")


def foglio_nuovo(stato: dict, nome: str, a: dict) -> bool:
    """Ha appena aperto il blocco note e ci sta per scrivere una cosa nuova. Quello di Windows 11 riapre da solo gli appunti dell'altra volta: se ci sono, il PC scrive in un foglio nuovo invece
    di attaccarsi a quelli (pc_schermo._foglio_nuovo, 25/12/2026)."""
    testo = str(a.get("testo") or "")
    if nome != "pc_scrivi_testo" or not stato.get("blocco_aperto") or not testo.strip() or any(a.get(k) for k in ("file", "al_posto_di", "in_cima")) or stato.get("testo_scritto") or stato.get("scrittura_a_meta"):
        return False
    chiesto = pc_pagina.piano(_chiesto(stato))
    for riga in sorted({pc_pagina.piano(r) for r in (testo, *testo.splitlines()[:200])}, key=len, reverse=True):   # le parole da scrivere non sono ordini
        chiesto = chiesto.replace(riga, " ") if len(riga) > 2 else chiesto
    return bool(chiesto.strip()) and not _VIA_QUELLO_DI_PRIMA.search(chiesto) and not _PROPRIO_QUELLO.search(chiesto)


_CURSORE_LI = re.compile(r"il cursore e' in «")   # lo dice pc_browser dopo il clic in un campo


def _come(nome: str, a: dict, numero: int, suo: str = "") -> str:
    chi = f"numero {numero} e «testo»" if numero else f"nome «{suo[:60]}» e «testo»"
    return (f"pc_browser_scrivi con mano {a.get('mano') or 1}, {chi}" if nome == "pc_browser_clicca" else f"pc_scrivi_testo con {chi}") + "; piu' campi insieme: pc_passi, uno «scrivi» per campo"


_VICINO_A = re.compile(r"\b(?:dopo|sotto|sopra|prima|davanti|accanto|before|after|below|above|under|next to|nach|vor|unter|uber|apres|avant|sous|sur|despues|antes|debajo|encima|depois|embaixo|acima) "
                       r"(?:(?:a|al|alla|allo|ad|il|la|lo|i|gli|le|di|del|della|dello|dei|degli|delle|the|to|der|die|das|dem|den|les|de|du|des|el|los|las|o|os|as|do|da|riga|line|parola|word|voce) |(?:all|dell|l)['’]){0,3}[«\"“']?(\w{2,30})")
_ALLA_RIGA = re.compile(r"\b(?:alla|nella|sulla|dalla) (?:prima|seconda|terza|quarta|quinta|sesta|ultima|penultima|stessa) riga\b|\b(?:alla|nella) riga (?:\d|d[ei])|\b(?:to|in|on) the (?:first|second|third|fourth|last|same) line\b")


def _in_mezzo(chiesto: str, dentro: str, testo: str) -> str:
    """«dopo latte», «alla seconda riga»: il punto che ha detto, se vicino c'e' una parola di quel testo. Non «ha pagato dopo la fattura», che e' quello da scrivere."""
    sue, scrive = set(re.findall(r"\w+", pc_pagina.piano(dentro))), pc_pagina.piano(testo)
    m = next((m for m in _VICINO_A.finditer(chiesto) if m[1] in sue and m[0] not in scrive), None) or _ALLA_RIGA.search(chiesto)
    return m[0].strip(" «\"“'") if m else ""


def si_perde(stato: dict, nome: str, a: dict) -> str:
    """«Aggiungi uova in cima alla lista», e l'AI scrive «uova» con «sostituisci»: spariva tutto il resto, detto aggiunto. «Aggiungi burro dopo latte»: finiva in fondo (25/12/2026). In cima e in
    fondo ci pensa il PC; in un altro punto si riscrive la riga vicina. "" = si scrive."""
    testo = str(a.get("testo") or "")
    if nome not in _CLICCA.values() or a.get("in_cima") or a.get("file") or not testo.strip() or stato.get("scrittura_a_meta"):
        return ""
    elenco, chiesto, col_nome = _elenco(stato, nome, a), pc_pagina.piano(_chiesto(stato)), bool(a.get("numero") or str(a.get("nome") or "").strip())
    if not a.get("sostituisci") and not col_nome or _VIA_QUELLO_DI_PRIMA.search(chiesto):   # senza dire dove, si scrive al cursore: ce l'ha portato lui coi tasti
        return ""
    if not re.search(r"\b(?:aggiung|inseri|add\b|insert|append|hinzu|ajout|anad|agreg|acrescent|adicion|(?:mett|scriv|put\b|write)(?=.{0,80}\b(?:dopo|sotto|sopra|prima|riga|after|before|under|above|below|line)\b))", chiesto):
        return ""
    if col_nome:
        tipo, suo, dentro = _campo_scelto(stato, nome, elenco, a)
    else:
        suoi = [v for v in elenco.values() if v[0] in SI_SCRIVE]
        tipo, suo, dentro = suoi[0][:3] if len(suoi) == 1 else ("", "", "")
    di_prima = re.findall(r"\w+", pc_pagina.piano(dentro))[:4]
    if tipo not in _CAMPI or tipo != "area di testo" and not _si_continua(suo) or parole_pc.di_ricerca(suo) or not di_prima or " ".join(di_prima) in " ".join(re.findall(r"\w+", pc_pagina.piano(a["testo"]))):
        return ""
    dove = _in_mezzo(chiesto, dentro, testo)
    if not dove and not (a.get("sostituisci") and _UN_POSTO_SUO.search(chiesto)):
        return ""
    come = (f"NON SCRITTO: con «sostituisci» spariva quello che c'e' («{dentro[:50]}»), e l'utente vuole solo aggiungere" + (f" «{dove}»" if dove else "") if a.get("sostituisci") else
            f"NON SCRITTO: cosi' finiva in fondo, e l'utente lo vuole «{dove}»")
    return come + (". Riscrivi tutto con «sostituisci»: quello che c'era (leggilo con pc_browser_leggi), con la parte nuova al suo posto." if nome == "pc_browser_scrivi" else
                   ". Usa pc_scrivi_testo con «al_posto_di» = la riga vicina, intera, com'e' adesso, e «testo» = quella riga e la parte nuova al suo posto (un a capo si scrive \\n): il resto non si tocca.")


_APRE_LA_SCHEDA = re.compile(r"(?i)^\W{0,3}(?:nuov[oaie]|aggiungi|apri|modifica|new|add|open|edit)\b[^\n]{0,40}$")


def su_una_riga(stato: dict, nome: str, a: dict) -> str:
    """«Scrivi 2» in «4 | Pirati in Cantina | 2 - 4»: una riga di una tabella che si guarda non e' un campo. Le lettere sceglievano un'altra riga, e la fila tornava «FATTI 7 GESTI SU 7» per venti giri
    (27/12/2026, con un'AI vera). "" = si scrive."""
    if nome != "pc_scrivi_testo" or not str(a.get("testo") or "").strip():
        return ""
    elenco = _elenco(stato, nome, a)
    detto = _intero(a.get("numero")) or _intero(a.get("nome"))
    tipo, suo = _di_chi(elenco, a, True)[1:3]
    if not tipo and detto in elenco and str(a.get("nome") or "").strip() in ("", str(detto)):
        tipo, suo = elenco[detto][:2]
    if tipo != "voce di elenco" or suo.count(" | ") < 2:
        return ""
    apre = list(dict.fromkeys(v[1] for v in elenco.values() if v[0] in ("pulsante", "voce di menu") and _APRE_LA_SCHEDA.search(str(v[1] or "").strip())))[:3]
    return f"NON SCRITTO: «{suo[:60]}» e' una riga dell'elenco, non un campo: li' non si scrive." + (f" I campi stanno nella scheda, e si apre con {' o '.join(f'«{x[:40]}»' for x in apre)}." if apre else " Per cambiarla apri la sua scheda (doppio clic), poi leggi i campi con pc_elementi.")


def gia_li(stato: dict, nome: str, a: dict) -> str:
    """Il secondo clic di fila nello stesso campo, o un clic su una tendina di una pagina che ha gia' la sua voce: quello che si risponde al posto di farlo. "" = si clicca."""
    if nome not in _CLICCA or a.get("doppio") or a.get("serie") or str(a.get("tasto") or "").lower()[:5] in ("destr", "right"):
        return ""
    numero, tipo, suo, dentro = _di_chi(_elenco(stato, nome, a), a, True)
    if nome == "pc_browser_clicca" and tipo == "menu a tendina" and dentro and not a.get("testo") and not a.get("voce") and (voci := scelte(stato, nome, a).get(pc_pagina.piano(suo))):
        from . import modulo_a_posto   # solo qui: si appoggia a questo
        if modulo_a_posto._SEGNAPOSTO.fullmatch(dentro):
            return ""
        pronta = json.dumps({"mano": _intero(a.get("mano")) or 1, "numero": numero, "nome": suo, "testo": "…"}, ensure_ascii=False)   # «si sceglie con pc_browser_scrivi», e basta: cambiava quella giusta (26/12/2026)
        return f"NON CLICCATO: in «{suo[:60]}» c'e' gia' «{dentro[:60]}», e il clic non apre il menu. Se va bene cosi' vai avanti col campo dopo; se l'utente ne vuole un'altra: pc_browser_scrivi con {pronta}{pc_pagina.si_sceglie(voci)}."
    suo = suo or " ".join(str(a.get("nome") or "").split())
    if tipo not in (*_CAMPI, "") or not suo or stato.get("clic_nel_campo") != (nome, str(a.get("mano") or 1), pc_pagina.corto(suo)) or a.get("testo"):
        return ""
    return f"NON RIFATTO: il cursore e' gia' in «{suo[:60]}», un altro clic non cambia niente. Adesso scrivici: {_come(nome, a, numero, suo)}."


def nota(stato: dict, nome: str, a: dict, testo: str) -> str:
    """Dopo un gesto: se era il clic in un campo, che cosa viene dopo."""
    stato.pop("clic_nel_campo", None)
    if nome not in _CLICCA or testo.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO")):
        return ""
    numero, tipo, suo, _dentro = _di_chi(_elenco(stato, nome, a), a, True)
    if not tipo and a.get("nome") and _CURSORE_LI.search(testo[:1500]):   # sta sotto un riquadro: nell'elenco non c'e', ma il PC dice che e' un campo
        numero, tipo, suo = 0, _CAMPI[0], " ".join(str(a["nome"]).split())
    if tipo not in _CAMPI or a.get("doppio") or a.get("testo"):
        return ""
    stato["clic_nel_campo"] = (nome, str(a.get("mano") or 1), pc_pagina.corto(suo))
    return "" if a.get("serie") else f"\n(Il cursore e' in «{suo[:60]}». Per scriverci: {_come(nome, a, numero, suo)}. Il clic prima non serve.)"
