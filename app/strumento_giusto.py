"""L'AI chiama uno strumento che non esiste, o gli da' un dato col nome sbagliato: si capisce cosa voleva (24/12/2026).

Provando Jack con un'AI vera: per mettere davanti una finestra ha chiamato «pc_porta_davanti», che non c'e' (e' un dato di pc_finestre). La risposta era
«di' all'utente che da qui non puoi farlo», e il lavoro finiva li'. Adesso il nome si corregge quando ce n'e' uno solo che va bene, se no Jack riceve i nomi
che gli somigliano e riprova. Cambia solo il nome: permessi, conferme e controlli arrivano dopo, sullo strumento vero, come sempre.
"""
from __future__ import annotations

import ast
import difflib
import json
import re

_DI_TUTTI = {"spiegazione", "pensiero", "pc", "mi_aspetto", "manda_a"}   # ci sono ovunque: non dicono cosa vuole
_PREFISSI = re.compile(r"^(?:functions?|tools?|default_api|api|strument[oi])[.:/_-]+", re.I)


def _dati(t: dict) -> dict:
    return (t["function"].get("parameters") or {}).get("properties") or {}


def _obbligatori(t: dict) -> list[str]:
    return list((t["function"].get("parameters") or {}).get("required") or [])


def _pieno(v) -> bool:
    return v not in (None, "", [], {})


_LA_NUOVA = ("testo", "nuovo", "nuova", "con", "sostituisci_con", "sostituisci", "sostituzione", "parola_nuova", "nuova_parola", "nuovo_testo", "diventa", "new", "new_text", "replacement", "replace_with", "with")


def parola_nuova(a: dict) -> str | None:
    """Con «al_posto_di»: la parola che ci va. "" = l'ha lasciata vuota apposta, None = non l'ha detta. «testo»: 0 e' «0», e «sostituisci»: "Russo" e' la parola, non un si' (25/12/2026:
    senza, la parola vecchia spariva da tutto il testo, salvata e detta fatta)."""
    for k in _LA_NUOVA:
        v = a.get(k)
        if v is None or isinstance(v, (bool, list, dict)) or not str(v).strip() or k == "sostituisci" and str(v).strip().lower() in ("true", "si", "sì", "1", "yes", "false", "no", "0"):
            continue
        return str(v)
    return "" if isinstance(a.get("testo"), str) else None


def _ci_sta(dato: dict, valore) -> bool:
    """Quel valore puo' stare in quel posto? Un titolo non e' un elenco, ne' una scelta tra quelle fissate, ne' un numero."""
    vuole = dato.get("type")
    if dato.get("enum"):
        return str(valore) in map(str, dato["enum"])
    if vuole in ("integer", "number"):
        return bool(re.fullmatch(r"-?\d+(?:\.\d+)?", str(valore)))
    return isinstance(valore, list) if vuole == "array" else vuole == "string" and isinstance(valore, (str, int, float)) and not isinstance(valore, bool)


# Lo stesso dato detto con un'altra parola: il testo da scrivere stava in «contenuto», e per quattro volte la risposta e' stata «Manca il testo da scrivere»; i nomi delle cartelle in «nomes», e ne e' nata una sola,
# con dentro i documenti di tutti (26/12/2026). Vale solo se lo strumento quel dato ce l'ha, e se l'AI l'ha lasciato vuoto.
_ALTRI_NOMI = {
    "testo": "contenuto contenuti content contents text body corpo testo_nuovo nuovo_testo new_text testo_file contenuto_file file_content testo_da_scrivere",
    "nomi": "nomes nome_i nuovi_nomi nomi_nuovi nuovo_nome nome_nuovo new_name new_names names nome_cartella nomi_cartelle nome_cartelle folder_name folder_names nomi_file",
    "in": "destinazione destination dest target cartella_destinazione cartella_di_destinazione destination_folder cartella_arrivo cartella_nuova dove_metterli verso to into",
    "file": "files percorso percorsi path paths filename filenames file_name file_path nome_file nome_del_file elenco_file file_da_spostare documento documenti",
    "cartella": "folder dir directory cartella_origine origine source_folder percorso_cartella posizione",
    "cerca": "query search trova da_cercare testo_da_cercare parole_da_cercare old_text testo_vecchio vecchio_testo testo_attuale",
    # «pc_browser_apri» con «cosa»: "ucicinemas.it" e «browser»: "chrome", che sono i dati di pc_apri: mancava l'indirizzo, e il sito non si apriva (28/12/2026)
    "url": "cosa sito indirizzo link pagina website site address web_address indirizzo_web indirizzo_sito sito_web pagina_web url_sito site_url uri href page dove",
    "query": "cerca ricerca parole parole_chiave keywords keyword q search_query testo_ricerca domanda argomento",
    "luogo": "citta città city town place location localita località posto paese",   # «meteo» con «citta»: "Roma" si sentiva rispondere «di quale città?» (31/12/2026)
    "quale": "riga row quale_riga riga_da_cambiare", "valore": "value nuovo_valore valore_nuovo new_value", "colonna": "column nome_della_colonna campo_colonna", "righe": "rows dati_righe nuove_righe",
}
_ALTRI_NOMI = {altro: giusto for giusto, altri in _ALTRI_NOMI.items() for altro in altri.split()}


# «vecchio» e «nuovo» sono i nomi di modifica_file: qui dicono una cosa diversa per ogni azione (26/12/2026: «Manca «cerca»», e c'era scritto in «vecchio»)
_PER_AZIONE = {
    "cambia_testo": {"cerca": "vecchio vecchia old old_string old_str da_cambiare da_sostituire testo_da_cambiare parola_vecchia prima", "testo": "nuovo nuova new new_string new_str con sostituisci_con sostituto parola_nuova dopo diventa"},
    "rinomina": {"nomi": "nuovo nuova new nome nome_nuovo nuovo_nome titolo diventa"}, "crea_cartella": {"nomi": "nome name titolo"},
}
_PER_AZIONE = {azione: {altro: giusto for giusto, altri in d.items() for altro in altri.split()} for azione, d in _PER_AZIONE.items()}


_FRECCIA = re.compile(r"\A\s*(\S[^\n]{0,250}?)\s{0,3}(?:-{1,2}>|=>|→|➜|➔|⇒)\s{0,3}(\S[^\n]{0,250})\Z")
_RESTA_COSI = re.compile(r"(?i)\W*(?:lasci\w*|rest\w*|tien\w*|invariat\w*|uguale|non (?:rinomin|tocc|cambi)\w*|nessun\w*|keep|unchanged|same|skip|salta\w*|-+)\b[^.]*\Z|\W*\Z")


def _con_le_frecce(a: dict) -> dict:
    """«rinomina», «file»: ["cedolino.pdf -> 2025-10 busta paga.pdf", …]: a sinistra il file, a destra il nome nuovo (26/12/2026)."""
    file = a.get("file") if isinstance(a.get("file"), list) else str(a.get("file") or "").split("\n")
    coppie = [_FRECCIA.match(str(x)) for x in file if str(x).strip()]
    if _pieno(a.get("nomi")) or not coppie or not all(coppie):
        return a
    coppie = [(m[1], m[2].strip()) for m in coppie if not _RESTA_COSI.match(m[2]) and m[1].strip() != m[2].strip()]
    return {**a, "file": [x for x, _y in coppie], "nomi": [re.split(r"[\\/]", y)[-1] for _x, y in coppie]} if coppie else a


# Dati che un'AI aggiunge di suo e che non cambiano niente: se lo strumento non li ha, si lasciano cadere. Il browser lo sceglie Jack, o l'utente che lo nomina.
_DI_TROPPO = frozenset("browser navigatore timeout attesa wait nuova_scheda new_tab tab headless in_background lingua language id tool_call_id".split())


def _per_l_azione(suoi: dict, a: dict) -> dict:
    if "nomi" in suoi and str(a.get("azione") or "").strip().lower() == "rinomina":
        a = _con_le_frecce(a)
    nomi = _PER_AZIONE.get(str(a.get("azione") or "").strip().lower()) if "azione" in suoi and "nomi" in suoi else None
    for k in [k for k, v in a.items() if nomi and k not in suoi and k not in _DI_TUTTI and _pieno(v)]:
        giusto = nomi.get(re.sub(r"[\s-]+", "_", str(k).strip().lower()))
        if giusto and not _pieno(a.get(giusto)) and (v := _al_suo_posto(suoi[giusto], a[k])) is not None:
            a = {**{q: w for q, w in a.items() if q != k}, giusto: v}
    return a


def _al_suo_posto(dato: dict, valore):
    """Il valore nella forma che ci vuole, None se non ci sta: un nome solo dove ne vanno tanti e' un elenco di uno, e «["Bruni", "Galli"]» scritto come testo e' un elenco."""
    if dato.get("type") == "array":
        v = _aperto(dato, valore)
        v = [v] if isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() else v
        return v if isinstance(v, list) else None
    if isinstance(valore, list) and len(valore) == 1:
        valore = valore[0]
    if dato.get("type") == "string" and isinstance(valore, (int, float)) and not isinstance(valore, bool):
        return str(valore)
    return valore if _ci_sta(dato, valore) else None


def _con_l_altro_nome(suoi: dict, a: dict) -> dict:
    for k in [k for k, v in a.items() if k not in suoi and k not in _DI_TUTTI and _pieno(v)]:
        giusto = "numero" if _IL_SUO_NOME.match(str(k)) and "numero" in suoi and re.fullmatch(r"\d{1,4}", str(a[k]).strip()) else _ALTRI_NOMI.get(re.sub(r"[\s-]+", "_", str(k).strip().lower()))   # «elemento»: 12 e' il numero, non il nome
        if giusto in suoi and not _pieno(a.get(giusto)) and (v := _al_suo_posto(suoi[giusto], a[k])) is not None:
            a = {**{q: w for q, w in a.items() if q != k}, giusto: v}
    return a


_IL_SUO_NOME = re.compile(r"(?i)(?:campo|casella|field|elemento|element|pulsante|button)$")
_PAROLE_SUE = {"testo", "tasto", "tasti", "testi", "nome", "nomi", "numero", "numeri", "file", "voce", "voci", "cosa", "cose", "dati", "data", "date", "giu", "su", "da", "a"}   # nomi giusti di altri strumenti: non sono scritti male


def chiavi(a: dict, note) -> dict:
    """«testro» e' «testo»: il nome di un dato scritto male torna quello giusto, se quel posto e' vuoto. Una scheda cliente e' rimasta senza niente dentro per una lettera di troppo, e il
    programma ha risposto che mancavano nome e telefono (24/12/2026). Ma «testo» in un clic non e' «tasto» scritto male: quello che c'era da scrivere si perdeva, e la risposta era «Ho
    cambiato» (25/12/2026)."""
    fuori = dict(a)
    for k in [k for k in a if k not in note]:
        liberi = [n for n in note if not _pieno(fuori.get(n))]
        chiave = str(k).strip().lower()
        if giusta := chiave if chiave in liberi else "" if chiave in _PAROLE_SUE else next(iter(difflib.get_close_matches(chiave, liberi, 1, 0.8)), ""):
            fuori[giusta] = fuori.pop(k)
    return fuori


_DISCO = re.compile(r"(?<![A-Za-z])[A-Za-z]:\\(?!\\)")
_VIRGOLETTE = re.compile(r'"(?:[^"\\]|\\.)*+"', re.S)


def _rimesso(testo: str) -> str:
    """Una parentesi dimenticata in un elenco scritto come testo («…"nome": "Prenota"]») torna al suo posto. "" = non si capisce, o e' tagliato dentro a una parola (26/12/2026: la serie dei gesti
    era giusta, e per tre volte la risposta e' stata «serve l'elenco dei gesti»)."""
    fuori, pila, i = [], [], 0
    while i < len(testo):
        c = testo[i]
        if c == '"':
            m = _VIRGOLETTE.match(testo, i)
            if not m:
                return ""
            i = m.end()
            if pila[-1:] == ["["] and testo[i:i + 8].lstrip()[:1] == ":":   # una chiave dentro a un elenco: manca la graffa aperta
                pila.append("{")
                fuori.append("{")
            fuori.append(m.group())
            continue
        if c == "{" and pila[-1:] == ["{"] and next((x for x in reversed(fuori) if x.strip()), "") == ",":   # «…"Prenota", {"fai": …»: manca quella chiusa
            while not fuori[-1].strip():
                fuori.pop()
            fuori[-1] = "},"
            pila.pop()
        if c in "[{":
            pila.append(c)
        elif c in "]}":
            apre = "[" if c == "]" else "{"
            if apre not in pila:   # una di troppo in fondo
                i += 1
                continue
            while pila[-1] != apre:
                fuori.append("}" if pila.pop() == "{" else "]")
            pila.pop()
        fuori.append(c)
        i += 1
    return "".join(fuori) + "".join("}" if x == "{" else "]" for x in reversed(pila))


_VIRGOLETTA_IN_PIU = re.compile(r'(?P<via>[{,]\s{0,6}"[^"\\\n]{1,80}")\\?"(?=\s{0,3}:)')   # «{"N."": "1", …}»: sette alberi giusti, e la tabella «non aveva nessun valore» (AI vera, 27/12/2026)


def _attaccati(t: str) -> str:
    """«[["Ditta", "Prezzo"]] + [["Sarti", "1.650"]]», due elenchi sommati come in un programma: uno solo (1/1/2027: la tabella dei preventivi era andata persa). Dentro alle virgolette non si tocca niente."""
    pezzi = re.split(r'("(?:[^"\\]|\\.)*")', t[:200_000])
    return "".join(p if n % 2 else re.sub(r"\]\s{0,20}\+\s{0,20}\[", ",", re.sub(r"\]\s{0,20}\]\s{0,20}\+\s{0,20}\[\s{0,20}\[", "], [", p)) for n, p in enumerate(pezzi))


def _scritto(testo: str):
    """L'elenco, o l'oggetto, che c'e' in un testo. None = non si capisce."""
    t = testo.strip()
    if _DISCO.search(t) and "\\\\" not in t:   # «["C:\\Users\\Marta\\x.pdf"]», con le barre scritte una volta sola
        t = re.sub(r'\\(?!")', r"\\\\", t)
    for come in (lambda: json.loads(t, strict=False), lambda: json.loads(_VIRGOLETTA_IN_PIU.sub(r"\g<via>", t), strict=False), lambda: json.loads(_rimesso(t), strict=False), lambda: json.loads(_attaccati(t), strict=False) if "+" in t else None, lambda: json.loads(json.dumps(ast.literal_eval(t))) if len(t) < 20_000 else None):
        try:
            v = come()
        except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
            continue
        if isinstance(v, (list, dict)):
            return v
    return None


# Dove va il nome di una cosa sola. «testo» no: una pagina che comincia con una parentesi quadra resta com'e'.
_NOMI_DI_COSE = frozenset("azione cartella casella colonna cosa dove fai file finestra foglio formato in nome pc percorso porta_davanti profilo pulsante stampante titolo url".split())


def _un_nome(k: str, valore):
    """«["Cartellini"]» dove va una cartella sola e' Cartellini, e «"Downloads"» e' Downloads. Senza, la cartella che aveva davanti «non c'era»: cento volte su cento, nei lavori di prova (26/12/2026)."""
    v = valore
    if k in _NOMI_DI_COSE and isinstance(v, str) and re.match(r"\s*\[\s*[\"']", v) and v.rstrip()[-1:] == "]":
        v = _scritto(v)
    if isinstance(v, list) and len(v) == 1 and isinstance(v[0], (str, int, float)) and not isinstance(v[0], bool):
        return str(v[0])
    if k in _NOMI_DI_COSE and isinstance(valore, str) and (m := re.fullmatch(r"""\s*(["'])([^"'\n]+)\1\s*""", valore)):
        return m[2]
    return valore


def _in_forma(k: str, dato: dict, valore):
    if dato.get("type") == "string":
        return _un_nome(k, valore)
    if dato.get("type") in ("integer", "number") and isinstance(valore, list) and len(valore) == 1:
        return valore[0]
    return _aperto(dato, valore)


def _aperto(dato: dict, valore):
    """Un elenco scritto come testo («"[{\\"titolo\\": …}]"») torna un elenco, e un testo solo dove ci vogliono le parti di un documento e' una parte. Un'AI piccola lo fa spesso, e la lettera
    risultava vuota (25/12/2026)."""
    vuole = dato.get("type")
    if vuole not in ("array", "object") or not isinstance(valore, str) or not valore.strip():
        return valore
    di_nomi = vuole == "array" and (dato.get("items") or {}).get("type") in (None, "string")
    if valore.strip()[0] in "[{":
        if (v := _scritto(valore)) is None and di_nomi and (m := re.fullmatch(r"\s*\[([^\[\]{}\"]+)\]\s*", valore)):   # «[gatto.jpg]»
            v = [x.strip().strip("'") for x in m[1].split(",") if x.strip()]
        return v if isinstance(v, list if vuole == "array" else dict) else [v] if vuole == "array" and isinstance(v, dict) else valore
    if di_nomi and valore.strip()[0] == '"' and valore.strip()[-1] == '"' and isinstance(v := _scritto(f"[{valore}]"), list) and v and all(isinstance(x, str) for x in v):   # «"*.jpg", "*.png"»
        return v
    return [{"testo": valore}] if vuole == "array" and "testo" in ((dato.get("items") or {}).get("properties") or {}) else valore


def argomenti(t: dict, a: dict) -> dict:
    """Gli stessi dati, con i nomi che lo strumento conosce: «nome» invece di «cosa» in pc_apri, «finestra» invece di «porta_davanti». Si tocca solo quando
    c'e' un dato solo che lo strumento non conosce e un posto solo dove puo' andare."""
    suoi = _dati(t)
    if not isinstance(a, dict) or not suoi:
        return a
    a = _con_l_altro_nome(suoi, _per_l_azione(suoi, {k: _in_forma(k, suoi[k], v) if k in suoi else v for k, v in a.items() if k in suoi or str(k).lower() not in _DI_TROPPO or len(a) == 1}))
    if any(k not in suoi and k not in _DI_TUTTI for k in a):
        a = chiavi(a, {**suoi, **dict.fromkeys(_DI_TUTTI)})
    estranei = [k for k, v in a.items() if k not in suoi and k not in _DI_TUTTI and _pieno(v)]
    if len(estranei) != 1:
        return a
    mancano = [k for k in _obbligatori(t) if not _pieno(a.get(k))]
    valore = a[estranei[0]]
    # Un dato che non e' obbligatorio si indovina solo se la sua spiegazione parla di quello: «campo» e' «nome» («il nome del campo»), «finestra» li' no.
    c_entra = lambda k: estranei[0].lower()[:7] in f"{k} {suoi[k].get('description') or ''}".lower()  # noqa: E731
    posti = [k for k in mancano or [k for k in suoi if k not in _DI_TUTTI and not _pieno(a.get(k)) and c_entra(k)] if _ci_sta(suoi[k], valore)]
    if len(posti) > 1 and _IL_SUO_NOME.match(estranei[0]) and "nome" in posti:   # di «campo» parlano anche le spiegazioni degli altri dati
        posti = ["nome"]
    if len(posti) != 1:
        return a
    return {**{k: v for k, v in a.items() if k != estranei[0]}, posti[0]: str(valore) if suoi[posti[0]].get("type") == "string" else valore}


def con_i_nomi_giusti(nome: str, a: dict, tools: list[dict]) -> dict:
    t = next((t for t in tools if t["function"]["name"] == nome), None)
    return argomenti(t, a) if t else a


# «Scrivo la ricerca nella barra degli indirizzi»: nella pagina la barra non c'e', e un'AI vera ci ha riprovato cinque volte in tre minuti (Vodafone, 28/12/2026). Scriverci dentro e' aprire un sito, o cercare.
_BARRA = re.compile(r"(?i)\b(?:barra degli indirizzi|barra dell['’ ]?indirizzo|address bar|url bar|omnibox|barra de direcciones|barre d['’ ]?adresses?|adressleiste|adresszeile|barra de endere[cç]os?)\b")
_UN_SITO = re.compile(r"(?i)(?:https?://\S+|(?:www\.)?[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.[a-z]{2,12}(?:/\S*)?)")


def _nella_barra(a: dict) -> bool:
    if not isinstance(a.get("testo"), str) or not a["testo"].strip() or a.get("file"):
        return False
    if _pieno(a.get("nome")):
        return bool(_BARRA.search(str(a["nome"])))
    return not _pieno(a.get("numero")) and (bool(_BARRA.search(str(a.get("spiegazione") or ""))) or bool(a.get("invio")) and bool(_UN_SITO.fullmatch(a["testo"].strip())))


def correggi(nome: str, a: dict, tools: list[dict]) -> tuple[str, dict] | None:
    """(strumento vero, i suoi dati) se si capisce con certezza, se no None."""
    per_nome = {t["function"]["name"]: t for t in tools}
    if nome in per_nome and nome.startswith("pc_file") and "pc_apri" in per_nome and _APRE.match(str(a.get("azione") or "").strip()):
        return _da_aprire(a)
    if nome == "pc_browser_scrivi" and {nome, "pc_browser_leggi"} <= per_nome.keys() and _pieno(a.get("cerca")) and not any(_pieno(a.get(k)) for k in ("nome", "numero", "file")) and str(a.get("testo") or a["cerca"]) == str(a["cerca"]):
        return "pc_browser_leggi", {k: v for k, v in a.items() if k == "cerca" or k == "mano" or k in _DI_TUTTI}   # «scrivi» con «cerca»: voleva trovare una parola nella pagina (28/12/2026)
    if nome == "pc_browser_scrivi" and {nome, "pc_browser_apri"} <= per_nome.keys() and _nella_barra(a):
        return "pc_browser_apri", {"url": a["testo"].strip(), **{k: v for k, v in a.items() if k in ("mano", "pc", "spiegazione")}}
    altro = str(a.get("azione") or "").strip()
    if nome in per_nome and altro != nome and altro in per_nome and altro not in map(str, _dati(per_nome[nome]).get("azione", {}).get("enum") or []):   # «pc_file_cambia» con azione «crea_file» (26/12/2026)
        dati = argomenti(per_nome[altro], {k: v for k, v in a.items() if k != "azione" and _pieno(v)})
        if all(_pieno(dati.get(k)) for k in _obbligatori(per_nome[altro])):
            return altro, {k: v for k, v in dati.items() if k in _dati(per_nome[altro]) or k in _DI_TUTTI}
    if nome in per_nome:   # «pc_elementi» con «direzione»: vuole vedere piu' giu', e rileggeva sempre le stesse righe
        scorre = _SCORRE.get(nome)
        if scorre in per_nome and str(a.get("direzione") or "").strip() and "direzione" not in _dati(per_nome[nome]) and not _pieno(a.get("cerca")) and not _pieno(a.get("indietro")):
            suoi = _dati(per_nome[scorre])
            return scorre, {k: v for k, v in a.items() if k in suoi or k in _DI_TUTTI}
        return None
    pulito = _PREFISSI.sub("", str(nome or "").strip()).replace("-", "_").replace(" ", "_").lower()
    if pulito in per_nome:
        return pulito, argomenti(per_nome[pulito], a)
    if (m := _SCROLLA.fullmatch(pulito)) and (scorre := m["testa"] + "scorri") in per_nome:   # «pc_browser_scrolla»: si sentiva proporre copia e incolla (31/12/2026)
        dati = argomenti(per_nome[scorre], a)
        dove = str(dati.get("direzione") or m["dove"] or "giu").lower()
        return scorre, {**{k: v for k, v in dati.items() if k in _dati(per_nome[scorre]) or k in _DI_TUTTI}, "direzione": {"down": "giu", "up": "su", "bottom": "fondo", "end": "fondo", "top": "cima"}.get(dove, dove)}
    if detto := _detto_fra_i_dati(a, per_nome):
        quale, suoi = detto
        return (quale, suoi) if suoi or quale in _GUARDANO_E_BASTA else None
    testa, _, resto = pulito.partition("_")
    famiglia = {n: t for n, t in per_nome.items() if n.startswith(testa + "_")}
    # Il nome di un dato usato come se fosse uno strumento: «pc_porta_davanti» e' pc_finestre con porta_davanti.
    con_quel_dato = [n for n, t in famiglia.items() if resto and resto in _dati(t) and resto not in _DI_TUTTI]
    if len(con_quel_dato) > 1 and "browser" not in pulito:  # «pc_tasti»: i tasti dello schermo, non quelli della finestra di Jack
        con_quel_dato = [n for n in con_quel_dato if "browser" not in n]
    if len(con_quel_dato) == 1:
        t = famiglia[con_quel_dato[0]]
        valori = [v for k, v in a.items() if k not in _DI_TUTTI and isinstance(v, (str, int, float)) and _pieno(v)]
        if _pieno(a.get(resto)) or len(valori) == 1:
            comuni = {k: v for k, v in a.items() if k in _DI_TUTTI and k in _dati(t) or k in _dati(t)}
            return con_quel_dato[0], {**comuni, resto: a.get(resto) or valori[0]}
    if detta := _con_una_scelta(pulito, a, famiglia):
        return detta
    vicini = _vicini(pulito, famiglia) if famiglia else []
    if detta := _azione(pulito, famiglia, solo=not vicini):
        t = per_nome[detta[0]]
        cercato = next((a[k] for k in ("nome", "testo", "query", "parole", "termine", "name", "file") if isinstance(a.get(k), str) and a[k].strip()), "") if detta[1] == "cerca" and not _pieno(a.get("cerca")) else ""
        dati = argomenti(t, {**({"cerca": cercato} if cercato else {}), **{k: v for k, v in a.items() if not (cercato and v == cercato)}, "azione": detta[1]})   # «pc_file_cerc» con «nome»: "mancanti.txt"
        if all(k in _dati(t) or k in _DI_TUTTI for k in dati) and any(_pieno(v) for k, v in dati.items() if k != "azione" and k not in _DI_TUTTI):
            return detta[0], dati
    senza_testa = re.sub(r"\A(?:pc|jack|browser|app)_", "", pulito)   # «pc_crea_file»: e' crea_file
    vicini = [senza_testa] if senza_testa != pulito and senza_testa in per_nome else vicini or _vicini(pulito, per_nome)   # «cerca_web» e' «ricerca_web»: un'altra famiglia, quasi lo stesso nome
    somiglia = lambda n: difflib.SequenceMatcher(None, pulito, n).ratio()  # noqa: E731
    if len(vicini) == 2 and somiglia(vicini[0]) >= .9 and somiglia(vicini[0]) - somiglia(vicini[1]) >= .06:
        vicini = vicini[:1]
    if len(vicini) == 1:
        t = per_nome[vicini[0]]
        dati = argomenti(t, a)
        if somiglia(vicini[0]) >= .9:   # «pc_ogniuno» e' pc_ognuno, una lettera di troppo: un dato in piu' non fa pensare a un altro strumento (26/12/2026)
            dati = {k: v for k, v in dati.items() if k in _dati(t) or k in _DI_TUTTI}
        if all(_pieno(dati.get(k)) for k in _obbligatori(t)) and all(k in _dati(t) or k in _DI_TUTTI for k in dati):
            return vicini[0], dati
    return None


_DOVE_LO_DICE = ("nomi", "nome", "strumento", "strumenti", "tool", "tools", "name", "names", "funzione", "function", "tool_name")
_GUARDANO_E_BASTA = frozenset({"pc_elementi", "pc_finestre", "pc_leggi_schermo", "pc_browser_elementi", "pc_browser_leggi"})
_NIENTE = re.compile(r"(?i)^(?:ignor\w*|nient\w*|nessun\w*|nothing|none|skip|noop|no_op|salta\w*|stop|fine|finito|basta|done)$")


def _detto_fra_i_dati(a: dict, per_nome: dict) -> tuple[str, dict] | None:
    """«pc_gncli» con «nomi»: ["pc_premi_tasti"] e «tasti»: "ctrl+v": il nome giusto l'ha messo fra i dati (26/12/2026: diciannove volte in un lavoro, e la risposta era «nessuno strumento si chiama cosi'»)."""
    for k in _DOVE_LO_DICE:
        v = a.get(k)
        if isinstance(v, str) and v.strip()[:1] == "[":
            try:
                v = json.loads(v)
            except ValueError:
                v = re.findall(r"[\w.-]+", v)
        detti = [str(x).strip() for x in (v if isinstance(v, list) else [v]) if x]
        veri = [x if x in per_nome else y[0] for x in detti if x in per_nome or re.match(r"(?:pc|crea|leggi|ricerca)_\w+$", x) and len(y := _vicini(x.lower(), per_nome)) == 1]
        if len(veri) != 1 or len(detti) != 1:
            continue
        t = per_nome[veri[0]]
        dati = {x: y for x, y in a.items() if x != k and _pieno(y)}
        bene = any(x not in _DI_TUTTI for x in dati) and all(_pieno(dati.get(x)) for x in _obbligatori(t)) and all(x in _dati(t) or x in _DI_TUTTI for x in dati)   # solo coi nomi veri: «secondi»: 5 non e' un tasto da premere
        return veri[0], {x: y for x, y in dati.items() if x in _dati(t)} if bene else {}
    return None


_NON_QUI = re.compile(r"Errore: [^\n]{1,300}? non esiste\.")
_CODICE = re.compile(r"\.(?:py|js|mjs|ts|tsx|jsx|html?|css|scss|json|ya?ml|toml|sh|bat|ps1|java|kt|c|h|cpp|cs|go|rs|rb|php|sql|vue|svelte|lock|gitignore|env)\Z", re.I)


def fra_i_suoi(nome: str, a: dict, esito, attivi) -> tuple[str, dict] | None:
    """leggi_file, modifica_file ed elenca_cartella guardano solo la cartella di Jack Code: se li' quel file non c'e', si cerca fra quelli dell'utente. Provando con un'AI vera, un cartellino sul desktop
    «non esiste» due volte di seguito (26/12/2026). Per i file di un programma no: li' manca davvero."""
    p = str(a.get("percorso") or "").strip() if isinstance(a, dict) else ""
    if not p or p in (".", "./", "/") or _CODICE.search(p) or not _NON_QUI.match(str(esito or "")):
        return None
    if nome == "modifica_file":
        return ("pc_file_cambia", {"azione": "cambia_testo", "file": p, "cerca": str(a["vecchio"]), "testo": str(a["nuovo"])}) if "pc_file_cambia" in attivi and a.get("vecchio") and a.get("nuovo") is not None else None
    if "pc_file_leggi" not in attivi:
        return None
    return {"leggi_file": ("pc_file_leggi", {"azione": "leggi", "file": p}), "elenca_cartella": ("pc_file_leggi", {"azione": "elenca", "cartella": p})}.get(nome)


_POSTO_DEL_PC = re.compile(r"^(?:[A-Za-z]:[\\/]+Users[\\/]+[^\\/]+[\\/]+|/(?:Users|home)/[^/]+/|~[\\/])?(?:OneDrive[^\\/]{0,40}[\\/]+)?(?P<x>(?:desktop|scrivania|documenti|documents|downloads?|scaricati|immagini|pictures|musica|music|video|videos)[\\/][^\\/].*)$", re.I)


def scritto_fuori(nome: str, a: dict, attivi) -> tuple[str, dict] | None:
    """scrivi_file con «Documenti/Presepi/incompleti.txt»: finiva in «Documenti/Jack Code/…/Documenti/Presepi», e nella cartella dell'utente non c'era niente (26/12/2026, con un'AI vera)."""
    m = _POSTO_DEL_PC.match(str(a.get("percorso") or "").strip().strip("\"'«»")) if isinstance(a, dict) else None
    if nome != "scrivi_file" or not m or "pc_file_cambia" not in attivi or _CODICE.search(m["x"]) or not str(a.get("contenuto") or "").strip() or re.search(r"(?i)[\\/]jack code[\\/]", m["x"]):
        return None   # la cartella di Jack Code col percorso intero e' ancora la sua
    return "pc_file_cambia", {"azione": "scrivi", "file": [m["x"].replace("\\", "/")], "testo": str(a["contenuto"])}


_HA_FINITO = re.compile(r"(?i)\b(?:fatto|completat[oa]|non manca (?:nulla|niente|altro)|(?:è|e'|sono) stat[oaie] \w{4,}|ho (?:aggiornato|salvato|mandato|inviato|messo|scritto|creato|spostato|cambiato|corretto|tolto|sistemato)|done|completed|(?:has|have) been \w{4,}|erledigt|terminé|hecho|feito)\b")
_ANCORA_DA_FARE = re.compile(r"(?i)\b(?:adesso|ora) (?:\w+ )?(?:\w{2,}o|devo|serve)\b|\b(?:provo|procedo|riprovo|continuo|proseguo|controllo|verifico|devo|manca ancora|mancano|resta da|non (?:sono riuscit|ho potuto|riesco)|now i|i will|let me|next)\b")


def a_vuoto(msg: dict, tools: list[dict]) -> bool:
    """Ha gia' scritto com'e' andata, e insieme chiama uno strumento che non esiste e senza dati: quella e' la risposta. Ogni volta costava una domanda, anche due di fila (27/12/2026). I controlli prima di rispondere si fanno lo stesso."""
    chiamate, testo, nomi = msg.get("tool_calls") or [], str(msg.get("content") or "").strip(), {t["function"]["name"] for t in tools or ()}
    if not chiamate or len(testo) < 60 or not _HA_FINITO.search(testo[:6000]) or _ANCORA_DA_FARE.search(testo[-600:]):
        return False
    for c in chiamate:
        nome = str((c.get("function") or {}).get("name") or "")
        try:
            a = json.loads((c.get("function") or {}).get("arguments") or "{}")
        except (TypeError, ValueError):
            return False
        if nome in nomi or not isinstance(a, dict) or set(a) - {"nomi", "nome", "azione", "action"}:
            return False
    return True


def invece(nome: str, a: dict, tools: list[dict]) -> str:
    """Uno strumento che non c'e', chiamato per dire «niente», o per accenderne un altro che ha gia': la risposta che serve. "" = quella di sempre."""
    per_nome = {t["function"]["name"]: t for t in tools}
    if nome in per_nome:
        return ""
    if _NIENTE.match(nome) or any(_NIENTE.match(str(a.get(k) or "").strip()) for k in ("azione", "action", "cosa", "fai")):
        return "Va bene, non e' successo niente. Se il lavoro e' finito rispondi ADESSO all'utente, con parole tue e senza altri strumenti; se manca ancora qualcosa, chiama lo strumento che lo fa."
    if detto := _detto_fra_i_dati(a, per_nome):
        t = per_nome[detto[0]]
        vuole = [k for k in _dati(t) if k not in _DI_TUTTI][:8]
        return f"«{detto[0]}» ce l'hai gia': non va acceso. Chiamalo direttamente col suo nome" + (f", con i suoi dati ({', '.join(vuole)})" if vuole else "") + ". Non e' successo niente."
    return ""


_APRE = re.compile(r"(?:apri|aprire|mostra|visualizza|avvia|open|show|view)(?:_file|_cartella)?$", re.I)


def _da_aprire(a: dict) -> tuple[str, dict] | None:
    """«pc_file_cambia» con azione «apri»: i file si aprono con pc_apri. Con piu' file non si sceglie, si dice."""
    file = a.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    dove = str(a.get("cartella") or "").strip().rstrip("/\\")
    if len(file) > 1 or not (file or dove):
        return None
    cosa = dove if not file else file[0] if not dove or re.search(r"[\\/]", file[0]) else f"{dove}/{file[0]}"
    return "pc_apri", {"cosa": cosa, **{k: a[k] for k in ("pc", "spiegazione") if _pieno(a.get(k))}}


_SCORRE = {"pc_elementi": "pc_scorri", "pc_leggi_schermo": "pc_scorri", "pc_guarda_schermo": "pc_scorri", "pc_browser_elementi": "pc_browser_scorri",
           "pc_browser_leggi": "pc_browser_scorri", "pc_browser_guarda": "pc_browser_scorri"}
_SCROLLA = re.compile(r"(?P<testa>pc_(?:browser_)?)(?:scroll(?:a|are)?|scorre(?:re)?)(?:_(?P<dove>giu|su|down|up|cima|fondo|bottom|top|end))?(?:_(?:pagina|page))?")
_DI_FILE = {"file", "files", "cartella", "cartelle", "documento", "documenti", "zip"}


def _con_una_scelta(nome: str, a: dict, famiglia: dict) -> tuple[str, dict] | None:
    """«pc_browser_passi» e' pc_passi con dove = browser: il nome vero c'e' tutto, e la parola in piu' e' una scelta di uno dei suoi dati (26/12/2026: richiamato dieci volte di fila, e la cassetta
    della spesa e' rimasta com'era)."""
    pezzi, trovati = nome.split("_")[1:], []
    for n, t in famiglia.items():
        suoi = n.split("_")[1:]
        resto = [p for p in pezzi if p not in suoi]
        scelte = {k: p for p in resto for k, d in _dati(t).items() if k != "azione" and p in map(str, d.get("enum") or [])}
        if suoi and resto and set(suoi) <= set(pezzi) and len(scelte) == len(resto):
            trovati.append((len(suoi), n, scelte))
    trovati.sort(key=lambda x: x[0], reverse=True)
    if not trovati or len(trovati) > 1 and trovati[0][0] == trovati[1][0]:
        return None
    _quanti, n, scelte = trovati[0]
    dati = argomenti(famiglia[n], {**scelte, **{k: v for k, v in a.items() if _pieno(v)}})
    return (n, dati) if all(_pieno(dati.get(k)) for k in _obbligatori(famiglia[n])) and all(k in _dati(famiglia[n]) or k in _DI_TUTTI for k in dati) else None


def _azione(nome: str, famiglia: dict, solo: bool) -> tuple[str, str] | None:
    """Il nome dice l'azione di uno strumento: «pc_sposta_file» e' pc_file_cambia con azione «sposta». Con l'azione da sola («pc_comprimi») vale se niente ha un nome vicino («solo»)."""
    pezzi = set(nome.split("_")[1:])
    trovati = []
    for n, t in famiglia.items():
        for v in _dati(t).get("azione", {}).get("enum") or []:
            suoi = set(str(v).split("_"))
            if len(suoi) == 1 and not suoi <= pezzi and (quasi := [p for p in pezzi if len(p) >= 4 and (v.startswith(p) and len(v) - len(p) <= 3 or p.startswith(v) and len(p) - len(v) <= 2)]):   # «pc_file_cerc», «pc_file_cercai»
                suoi = {quasi[0]}
            if suoi <= pezzi:
                resto, del_nome = pezzi - suoi, set(n.split("_"))
                if len(suoi) > 1 or resto & (del_nome | _DI_FILE) or solo and not resto:
                    trovati.append((len(suoi) * 2 + len(resto & del_nome) + bool(resto & _DI_FILE and "file" in del_nome), n, v))
    trovati.sort(reverse=True)
    return trovati[0][1:] if trovati and (len(trovati) == 1 or trovati[0][0] > trovati[1][0]) else None


def _vicini(nome: str, tra) -> list[str]:
    """Quelli che si chiamano quasi cosi': «pc_scrivi» -> pc_scrivi_testo, «pc_apri_app» -> pc_apri."""
    dentro = [n for n in tra if n.startswith(nome + "_") or nome.startswith(n + "_")]
    if dentro:
        return dentro if len(dentro) == 1 else [max(dentro, key=len)] if all(nome.startswith(n + "_") for n in dentro) else dentro
    return difflib.get_close_matches(nome, list(tra), n=2, cutoff=0.82)


def simili(nome: str, tools: list[dict], quanti: int = 3) -> str:
    """Per la risposta quando non si capisce: gli strumenti che gli somigliano, con cosa fanno."""
    per_nome = {t["function"]["name"]: t for t in tools}
    pulito = _PREFISSI.sub("", str(nome or "")).replace("-", "_").lower()
    testa, _, resto = pulito.partition("_")
    famiglia = [n for n in per_nome if n.startswith(testa + "_") or n == resto] or list(per_nome)
    pezzi = {p[:5] for p in resto.split("_") if len(p) > 3}
    voti = []
    for i, n in enumerate(famiglia):
        t = per_nome[n]
        testo = " ".join([n, *_dati(t), str(t["function"].get("description") or "")]).lower()
        voti.append((9 * (n == resto) + sum(p in n for p in pezzi) * 3 + sum(p in testo for p in pezzi) + difflib.SequenceMatcher(None, pulito, n).ratio(), -i, n))
    scelti = [n for v, _i, n in sorted(voti, reverse=True)[:quanti] if v >= 0.6]
    return "; ".join(f"{n} ({' '.join(str(per_nome[n]['function'].get('description') or '').split())[:150]})" for n in scelti)
