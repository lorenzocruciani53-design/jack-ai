"""Dove eravamo rimasti, fra una richiesta e quella dopo della stessa chat (28/12/2026).

Con un'AI vera: «guidami a scaricare VLC», e Jack l'ha scaricato davvero e ha chiesto «Vuoi che lo installi io adesso?». «Sì»: «Non l'ho ancora scaricato, è stato un errore». Nella chat restano solo le parole: i passi fatti
sul PC, la pagina dov'era e il file scaricato no, e l'AI non ci credeva piu'. Qui si tengono per un po', e la richiesta dopo comincia da li'.
- segna():       a risposta finita: i passi riusciti, l'ultima pagina, i file scaricati;
- nota():        quello che l'AI deve sapere nella richiesta dopo, se continua quella;
- primo_passo(): «Vuoi che lo installi?», «sì»: il file scaricato lo apre l'app. Il permesso di avviare un programma lo chiede il PC, come sempre.
Resta nella memoria del server, per chat e per poco."""
from __future__ import annotations

import re
import time
from collections import OrderedDict

from . import da_rifare, dopo_la_domanda, estranei, guida_strade, lavoro_pc, pc_pagina

MASSIMO_CHAT, DURA, PASSI = 500, 3 * 3600, 12
_ULTIME: OrderedDict[tuple, dict] = OrderedDict()
_I = re.IGNORECASE
_PAGINA = re.compile(r"[Mm]ano (\d+): «([^»\n]{0,160})» \((https?://[^)\s]{1,600})\)")
_SCARICATO = re.compile(r"scaricato «([^»\n]{1,160})»: (?:adesso e' in ([^\n;)]{3,300})|e' nella cartella Download)")
_PROGRAMMA = re.compile(r"\.(?:exe|msi|msix|appinstaller|dmg|pkg|deb|rpm|appimage)$", _I)
_INSTALLARE = re.compile(r"\b(?:install\w*|esegu\w*|avvi\w*|apr(?:[aio]|il[oa]|irl[oa])\b|lanci\w*|run\b|open\b|instal\w*|abr\w+|ouvr\w+|offn\w*|starten)\b", _I)
_SEGUE = re.compile(r"\b(?:si|ok|okay|va bene|certo|fallo|falla|procedi|continua|vai|avanti|prosegui|poi|ora|adesso|quell[oaie]|quest[oaie]|il (?:primo|secondo|terzo|quarto|quinto|prossimo|meno caro|piu \w+)|la (?:prima|seconda|terza|quarta|quinta|meno cara|piu \w+)|"
                    r"yes|go on|continue|the (?:first|second|third|cheapest)|sigue|oui|ja|sim)\b", _I)


_FALLO = re.compile(r"\A\W*(?:(?:ok|okay|si|bene|e|poi|allora|adesso|ora|grazie|perfetto|dai)\W+){0,3}\w+[aeiou](?:lo|la|li|le|ne)\b", _I)   # «aprilo», «e poi installalo»; «sulla luna» no


def _chat(stato: dict) -> tuple:
    return str(stato.get("username") or ""), str(stato.get("conv_id") or "")


def _liscio(testo) -> str:
    return " ".join(pc_pagina.senza_accenti(str(testo or "")).replace("’", "'").lower().split())


def scaricato(stato: dict, detto) -> None:
    """Un file e' arrivato: com'e' scritto nella risposta del browser di Jack (pc_browser._detto_scarico)."""
    for m in _SCARICATO.finditer(str(detto or "")):
        stato.setdefault("scaricati", {})[m[1]] = (m[2] or "").strip().rstrip(".")


def segna(stato: dict) -> None:
    """A risposta finita. Un messaggio che col PC non c'entra non cancella dove si era."""
    chat, quaderno = _chat(stato), stato.get("quaderno")
    if not chat[1] or not quaderno:
        return
    fatti = [f for f in stato.get("fatti_pc") or () if str(f[0]).startswith("pc_")]
    for _n, _a, esito in fatti:
        scaricato(stato, esito)
    passi = [d for d, riuscito, _m in quaderno.passi if riuscito and d.startswith("pc_") and not re.match(r"pc_(?:browser_)?(?:elementi|leggi|guarda|finestre|scorri)", d)]
    pagina = next((m for _n, _a, e in reversed(fatti) if (m := _PAGINA.search(str(e)))), None)
    dove = (pagina[2], pagina[3]) if pagina else stato.get("pagina_della_guida") or ()
    if not passi and not dove and not stato.get("scaricati") and not stato.get("muri") and not stato.get("pesi_sul_pc"):
        return
    suoi = {**documenti(stato), **da_rifare.da_tenere(stato)}
    _ULTIME.pop(chat, None)
    _ULTIME[chat] = {"quando": time.time(), "pc": stato.get("pc_id") or (stato.get("luogo_pc") or {}).get("pc") or "", "chiesto": " ".join(re.sub(r"[«»]", "", estranei.intera(stato) or "").split())[:200],
                     "passi": passi[-PASSI:], "pagina": dove, "mano": int(pagina[1]) if pagina else 1, "aperto": stato.get("dritto_aperto") or "", "muri": list(dict.fromkeys(stato.get("muri") or ()))[:8], "scaricati": dict(list((stato.get("scaricati") or {}).items())[-4:]),
                     "documenti": dict(list(suoi.items())[-6:]), "divisa": _divisa(stato)}
    while len(_ULTIME) > MASSIMO_CHAT:
        _ULTIME.popitem(last=False)


def _divisa(stato: dict) -> dict | None:
    """La cartella divisa fino in fondo: com'e' rimasta, e che cosa c'e' restato perche' l'ha detto lui."""
    o = stato.get("in_ordine") or {}
    va_in, dove = o.get("va_in") or {}, o.get("dove") or {}
    if not o.get("cartella") or not va_in or not set(va_in) <= set(dove):
        return (_prima(stato) or {}).get("divisa")
    return {"cartella": o["cartella"], "restano": [f for f in o.get("file") or () if f not in dove]}


def gia_divisa(stato: dict, cartella: str, file: list[str]) -> str:
    """«Sì, procedi», sotto a un lavoro finito: la divisione non riparte coi pochi file rimasti. La foto scartata, lasciata li' apposta, finiva nella prima cartella che capitava (AI vera, 1/1/2027). "" = c'e' da dividere."""
    d = (_prima(stato) or {}).get("divisa")
    if not d or not file or d["cartella"] != cartella or not set(file) <= set(d["restano"]) or not _continua(stato) or len(_di_adesso(stato)) > 120:
        return ""
    return ("\n\nGIA' DIVISA nella richiesta di prima, dal primo all'ultimo file. Quelli che vedi qui sopra sono rimasti li' apposta: erano scartati, o non andavano in nessuna cartella. Non spostarli e non rifare niente. "
            "Se con questo messaggio l'utente dice di si' a una cosa precisa che gli avevi proposto, fai quella; se no digli in una frase che e' gia' tutto a posto.")


def _prima(stato: dict) -> dict | None:
    r = _ULTIME.get(_chat(stato))
    if not r or time.time() - r["quando"] > DURA or r["pc"] and (qui := (stato.get("luogo_pc") or {}).get("pc")) and qui != r["pc"]:
        return None
    return r


def documenti(stato: dict) -> dict:
    """I documenti che Jack ha messo sul PC in questa chat, e com'erano (da_rifare.py)."""
    return dict((_prima(stato) or {}).get("documenti") or {})


def fatti_prima(stato: dict) -> list[str]:
    """Quello che era riuscito nella richiesta di prima, se questa la continua: «Sì, procedi»."""
    return list(r["passi"]) if (r := _prima(stato)) and _continua(stato) else []


def muri(stato: dict) -> list[str]:
    """I siti che nella richiesta di prima non hanno fatto entrare Jack: due minuti dopo e' uguale."""
    return list((_prima(stato) or {}).get("muri") or ())


def _continua(stato: dict) -> bool:
    """Continua quella di prima? «Sì», «prenota il secondo», «e per domani?»: non nomina un altro sito, ed e' corta."""
    chiesto = str(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message") or "")
    if dopo_la_domanda.aspettava(stato):
        return True
    return 0 < len(chiesto.split()) <= 18 and not lavoro_pc._INDIRIZZO.search(chiesto) and not guida_strade.sito(chiesto) and bool(_SEGUE.search(_liscio(chiesto)) or _FALLO.search(_liscio(chiesto)))


_ASPETTA_LUI = re.compile(r"\?|```scelta|\b(?:scrivimi|dimmi|mi serv\w+|ho bisogno di|fammi sapere|let me know|tell me|dime|dis-moi|sag mir)\b", _I)
_PARLA_D_ALTRO = re.compile(r"\b(?:grazie|ciao|scriv\w+ (?:una|un|il|la)|disegn\w+|traduc\w+|riassum\w+|spiegami|raccont\w+|calcol\w+|ricordami|che (?:ora|ore|giorno|tempo)|chi (?:sei|e|era)|cos'e|cosa e|che cos)\b", _I)


def nel_browser(stato: dict) -> bool:
    """La richiesta di prima si faceva nel browser di Jack, e questa la continua o risponde a quello che lui ha chiesto: «non ho lo SPID», «la mattina, due adulti» (28/12/2026)."""
    r, chiesto = _prima(stato), _liscio(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message"))
    if not r or not r["pagina"] or not str(r["pagina"][1]).startswith("http") or not chiesto or lavoro_pc._INDIRIZZO.search(chiesto) or lavoro_pc._CODICE.search(chiesto) or _PARLA_D_ALTRO.search(chiesto):
        return False
    if _continua(stato):
        return True
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    return len(chiesto.split()) <= 25 and "?" not in chiesto and bool(_ASPETTA_LUI.search(_liscio(ultima[-1500:])))


# «E che orari fa?», «a che ora chiude la domenica?», «c'è il parcheggio?», due righe sotto a quello che ha letto in un sito: chiede ancora di quel posto, e la pagina e' li' aperta. L'app cercava sul web «che orari fa? quanto
# costa il biglietto per due adulti», senza dire di chi (30/12/2026). Basta una parola fuori da questi due elenchi («quanto costa un caffè a Roma?», «che orari fa l'egizio?») e resta tutto com'era: e' un altro argomento.
_DEL_POSTO = re.compile(r"(?:orari|apr(?:e|i|ono|ite|ire)$|apert|chiu[ds]|cost[aoi]|prezz|tariff|scont|promozion|offert|ridott|inter[oi]$|gratis|gratuit|bambin|bimb|ragazz|figli|adult|anzian|pensionat|student|famigli|grupp|disabil|carrozzin|can[ei]$|animal|parchegg|"
                        r"indirizz|arriv|trova$|telefon|contatt|prenot|bigliett|abbonament|paga|bancomat|contant|satispay|consegn|spedi|rimbors|res[oi]$|garanzi|disponib|tagli[ae]$|color[ei]$|misur|menu|vegetarian|vegan|celiac|glutine|colazion|pranz|cen[ae]$|bagn|guida|guidat|"
                        r"audioguid|visit|mostr[ae]$|event|dura|inizi|comincia|finisc|ingress|entra|festiv|ferial|"
                        r"hours|open|clos|price|cost|discount|kid|child|parking|address|phone|book|ticket|refund|deliver|shipping|free$|offen|geoffnet|offnung|preis|kinder|parkplatz|adresse|horair|ouvert|ferme|prix|coute|enfant|horario|abiert|abre|cierra|precio|cuesta|nino|aparcamiento|direccion|fecha|preco|custa|crianca)")
_QUANDO = re.compile(r"\d{1,2}|(?:oggi|domani|domattina|dopodomani|stasera|stamattina|mattina|pomeriggio|sera|notte|weekend|natale|vigilia|capodanno|epifania|pasqua|pasquetta|ferragosto|estate|inverno|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|"
                     r"gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|due|tre|quattro|cinque|sei|today|tomorrow|tonight|sunday|monday|saturday|christmas)")
_PAROLINE = frozenset("e ed ma o a ad ai al alla alle agli all di del della dei delle dell da dal dalla dalle in nel nella nei con col su sul sulla per tra fra il lo la l i gli le un una uno che cosa quale quali quanto quanta quanti quante quando come dove dov c ce ci cie "
                      "sono si puo posso possiamo possono devo fa fanno fare ha hanno era anche pure invece solo li poi allora senti scusa ok jack grazie favore mi ti vi sai dirmi dimmi dici sapere sai volevo vorrei serve servono necessario obbligatorio vicino ora ore fino prima dopo "
                      "sempre ancora tutti tutto tutte ogni giorno giorni settimana mese anno euro persona persone ultimo ultima mezzo numero via carta carte qual trova trovano portare under over "
                      "and or the is are it there what which when where how much many do does they have for on in at of to can i you und die der das den ist sind es was wann wo wie viel fur am im et est sont il y quel quelle quand ou combien pour les des y es hay cuando donde como para los las el e tem quando onde quanto".split())
_VUOLE_DATI = re.compile(r"\b(?:scrivimel\w|scrivimi|mi serv\w+|ho bisogno d\w+|i tuoi dati|compil\w+)\b", _I)


def domanda_dopo(stato: dict) -> dict | None:
    """La domanda di adesso e' ancora sul posto di cui parla la pagina aperta nella richiesta appena finita: quella richiesta (_prima), se no None."""
    if not (r := _prima(stato)) or not r["pagina"] or not str(r["pagina"][1]).startswith("http"):
        return None
    sue = [t for chi, t in stato.get("detti_prima") or [] if chi == "user" and isinstance(t, str) and not solo_grazie(t) and not _VA_BENE.fullmatch(_liscio(t))]
    chiesta = " ".join(re.sub(r"[«»]", "", sue[-1]).split()) if sue else ""
    if not chiesta or r["chiesto"] not in chiesta and chiesta[:200] not in r["chiesto"]:   # in mezzo ha parlato d'altro: «e per i bambini?» e' di quello
        return None
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    parole = re.findall(r"[a-z0-9]+", _liscio(_di_adesso(stato)))
    if not 2 <= len(parole) <= 14 or _VUOLE_DATI.search(_liscio(ultima[-1500:])):
        return None
    del_posto = [p for p in parole if _DEL_POSTO.match(p)]
    if not del_posto and not (parole[0] in ("e", "ed", "ma", "and", "und", "et", "y") and any(_QUANDO.fullmatch(p) for p in parole)):
        return None
    detto = {p[:5] for p in re.findall(r"[a-z]{4,}", _liscio(f"{chiesta} {r['pagina'][0]}"))}   # «il museo», «il corso»: ne parlava gia'
    return r if all(p in _PAROLINE or p in del_posto or _QUANDO.fullmatch(p) or p[:5] in detto for p in parole) else None


_GRAZIE = re.compile(r"\W{0,6}(?:(?:ok|okay|va bene|perfetto|ottimo|bene|grande|bravo|si|no)\W{1,6}){0,3}(?:(?:grazie|ti ringrazio|ciao|a posto|basta|va bene cosi|thanks|thank you|thank|gracias|merci|danke|obrigad[oa]|buona(?:notte|sera|serata|giornata))\b"
                     r"(?:\W{1,4}(?:mille|tante|jack|ciao|cosi|lo stesso|di tutto|di cuore|per l'aiuto|per tutto|you|so much|very much|a lot|a te|anche a te|sei|stato|stata|un|molto|davvero|proprio|bravissim[oa]|brav[oa]|gentil\w{1,8}|grande|mito|"
                     r"util\w{1,8}|precis\w{1,8}|velocissim[oa]))*\W{0,9}){1,3}", _I)
_VA_BENE = re.compile(r"\W{0,6}(?:(?:ok|okay|va bene|perfetto|ottimo|bene|grande|bravo|capito|chiaro|great|good|perfect|fine)\b\W{0,6}){1,3}", _I)
_COMINCIA_COL_SI = re.compile(r"\W{0,6}(?:si|ok|okay|va bene|certo|perfetto|yes|sure|ja|oui|claro|sim)\b", _I)


def solo_grazie(testo) -> bool:
    """«Grazie», «grazie mille jack», «thanks a lot», senza un «sì» davanti: non chiede niente, e non risponde a niente."""
    t = _liscio(testo)
    return bool(_GRAZIE.fullmatch(t)) and not _COMINCIA_COL_SI.match(t)


def ha_finito(stato: dict) -> bool:
    """«Grazie», «no, lascia stare», o un «perfetto» sotto a una risposta che non gli chiedeva niente: non c'e' altro da fare, e nemmeno da guardare. «Sì, grazie», sotto a «Lo invio?», e' un sì."""
    adesso = _liscio(_di_adesso(stato))
    if dopo_la_domanda._SOLO_NO.fullmatch(adesso) or dopo_la_domanda._LASCIA.search(adesso):
        return True
    ultima = next((str(t) for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    if _GRAZIE.fullmatch(adesso):
        return not (_COMINCIA_COL_SI.match(adesso) and dopo_la_domanda._chiedeva(ultima))
    return bool(_VA_BENE.fullmatch(adesso)) and not _ASPETTA_LUI.search(_liscio(ultima[-1500:]))


def _di_adesso(stato: dict) -> str:
    return str(estranei._richiesta(stato) or "").split("\n\n[Nota automatica")[0]


def _casa(url) -> str:
    return re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", str(url or "")).split("/")[0].split(":")[0].lower()


def ancora_li(stato: dict, url, se_no: tuple[str, dict]) -> tuple[str, dict] | None:
    """La pagina di quel sito, dov'era arrivato nella richiesta di prima: si guarda com'e', e non si riapre da capo. «Sì, invialo», sotto a un modulo compilato e fatto rileggere: l'app riapriva il sito, il modulo si svuotava e
    non partiva niente (rilettura del 30/12/2026). None = prima non c'era andato. se_no: il passo da fare se quella pagina non c'e' piu' (non_c_e_piu)."""
    r, sito = _prima(stato), _casa(url)
    if r and not (r["pagina"] and (_casa(r["pagina"][1]) == sito or sito and sito in r["chiesto"].lower())):
        return None
    if not r and "pc_browser_apri" not in (stato.get("usate_prima") or ()):   # il server puo' essere ripartito: allora lo dice la chat che il browser l'aveva usato
        return None
    stato["se_non_c_e_piu"] = se_no
    return "pc_browser_elementi", {"mano": (r or {}).get("mano") or 1}


def non_c_e_piu(stato: dict) -> tuple[str, dict] | None:
    """L'app e' andata a guardare la pagina della richiesta di prima, e l'utente l'aveva chiusa: allora il sito si apre."""
    se_no, fatti = stato.pop("se_non_c_e_piu", None), stato.get("fatti_pc") or ()
    return se_no if se_no and fatti and fatti[-1][0] == "pc_browser_elementi" and re.match(r"\s*(?:Errore|NON )", str(fatti[-1][2])) else None


def nota(stato: dict) -> str:
    """Per l'AI, in fondo alla domanda. "" = non c'era niente, o parla d'altro."""
    if not (r := _prima(stato)) or not (_continua(stato) or nel_browser(stato) or domanda_dopo(stato)):
        return ""
    fatto = f" Passi riusciti: {'; '.join(r['passi'])}." if r["passi"] else ""
    file = " ".join(f"Hai scaricato «{nome}»" + (f", che adesso e' in {dove} (per aprirlo: pc_apri con quel percorso)." if dove else ", nella cartella Download.") for nome, dove in r["scaricati"].items())
    titolo, url = r["pagina"] or ("", "")
    pagina = (f" L'ultima pagina del tuo browser era «{re.sub(r'[«»]', '', titolo)}», ed e' ancora aperta com'era nella mano {r.get('mano') or 1}: guardala con pc_browser_elementi. Riaprila con pc_browser_apri, url {r['aperto'] or url}, "
              "solo se non c'e' piu' o ti serve da capo: quello che c'era scritto nei moduli si perde.") if url else ""
    return (f"\n\n(Dall'app, non dall'utente: nella richiesta di prima, «{r['chiesto']}», sul PC hai lavorato davvero.{fatto} {file}{pagina} Se adesso continua quella riparti da qui: non rifare quello che e' fatto, e non dire che non l'hai fatto.)")


_DI_NUOVO = re.compile(r"\b(?:ri)?(?:controll|guard|cerc|verific|legg|aggiorn|ved)\w*|\bdi nuovo\b|\bancora\b|\bagain\b|\bcheck\w*", _I)


def gia_detto(stato: dict, testo) -> bool:
    """«Ho cercato un cinema vicino…», scritto sotto alla risposta in cui l'aveva cercato davvero: non e' una bugia, se non ci aggiunge numeri nuovi e nessuno gli ha chiesto di guardare un'altra volta (28/12/2026)."""
    if not isinstance(testo, str) or not _prima(stato) or _DI_NUOVO.search(_liscio(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message"))):
        return False
    numeri = lambda t: set(re.findall(r"\d+(?:[.,:]\d+)*", t))  # noqa: E731
    return numeri(testo[:12_000]) <= numeri(" ".join(str(t) for _chi, t in (stato.get("detti_prima") or [])[-4:]))


# Un si', e nient'altro; oppure «installalo», «apri il programma», «installa VLC». «Grazie», «cancellalo», «piu' tardi», «apri la mail» aprivano il programma scaricato (rilettura del 29/12/2026).
_UN_SI = re.compile(r"\W{0,6}(?:(?:si|certo|certamente|ok(?:ay)?|va bene|vai|procedi|fallo|falla|fai|fai pure|continua|dai|volentieri|perfetto|d['’]accordo|esatto|assolutamente|yes|yep|sure|please|do it|go ahead|ja|oui|claro|sim|gerne)\b\W{0,6}){1,4}(?:(?:grazie|pure|jack|per favore|per piacere|adesso|ora|subito|tu|thanks?|gracias|merci|danke)\b\W{0,6}){0,4}", _I)
_VERBO = re.compile(r"\W{0,6}(?:(?:si|ok|okay|certo|va bene|dai|allora|e|poi|adesso|ora|puoi|potresti|me|jack|per favore|vorrei che|voglio che|please|can you|could you)\b\W{0,6}){0,5}"
                    r"(?:install(?:a|alo|ala|amelo|amela|arlo|armelo|i|are)?|apri(?:lo|melo|rlo|re)?|avvia(?:lo|melo|rlo|re)?|lancia(?:lo|melo|rlo|re)?|esegui(?:lo|melo|rlo|re)?|run|open|instala\w*|abre\w*|ouvre\w*|installe\w*|installier\w*|offne\w*|starte\w*)\b", _I)
_IL_PROGRAMMA = frozenset("il lo la l i un quel quello questo quella questa file programma programmino app applicazione installer setup installazione pacchetto scaricato scaricata appena hai che tu adesso ora subito pure grazie jack per favore piacere me mi it the program installer now please this that es das den ce le el".split())


def _lo_installa(chiesto: str, nome: str) -> bool:
    if not (m := _VERBO.match(chiesto)):
        return False
    suo = set(re.findall(r"[a-z]{2,}|\d+", _liscio(re.sub(r"\.\w+$", "", nome))))
    resto = re.findall(r"[a-z0-9]+", chiesto[m.end():])
    return len(resto) <= 8 and all(p in _IL_PROGRAMMA or p in suo or len(p) > 3 and any(p.startswith(x) or x.startswith(p) for x in suo if len(x) > 3) for p in resto)


def primo_passo(stato: dict) -> tuple[str, dict] | None:
    """«Vuoi che lo installi io adesso?», «sì»: si apre il file appena scaricato."""
    r = _prima(stato)
    if not r or not stato.get("sul_pc") or "pc_apri" not in (stato.get("nomi_attivi") or ()) or stato.get("modo") == "piano":
        return None
    programmi = [(nome, dove) for nome, dove in r["scaricati"].items() if dove and _PROGRAMMA.search(nome)]
    if len(programmi) != 1:
        return None
    chiesto = _liscio(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message"))
    ultima = next((t for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    domanda = next((f for f in reversed(re.split(r"(?<=[.!?\n])\s+", _liscio(ultima)[-1500:])) if f.strip().endswith("?")), "")
    adesso = _liscio(stato.get("user_message") if stato.get("user_message") is not None else chiesto).split("\n\n[nota automatica")[0].strip()   # le parole di adesso: «chiesto» mette insieme anche la domanda di prima
    lo_vuole = _lo_installa(adesso, programmi[0][0]) or _INSTALLARE.search(domanda) and _UN_SI.fullmatch(adesso)
    return ("pc_apri", {"cosa": programmi[0][1], "spiegazione": "Apro il programma scaricato"}) if lo_vuole and not re.search(r"\bnon\b|\bno\b|\baspetta\b", adesso) else None
