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

from . import dopo_la_domanda, estranei, guida_strade, lavoro_pc, pc_pagina

MASSIMO_CHAT, DURA, PASSI = 500, 3 * 3600, 12
_ULTIME: OrderedDict[tuple, dict] = OrderedDict()
_I = re.IGNORECASE
_PAGINA = re.compile(r"[Mm]ano \d+: «([^»\n]{0,160})» \((https?://[^)\s]{1,600})\)")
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
    dove = (pagina[1], pagina[2]) if pagina else stato.get("pagina_della_guida") or ()
    if not passi and not dove and not stato.get("scaricati") and not stato.get("muri"):
        return
    _ULTIME.pop(chat, None)
    _ULTIME[chat] = {"quando": time.time(), "pc": stato.get("pc_id") or (stato.get("luogo_pc") or {}).get("pc") or "", "chiesto": " ".join(re.sub(r"[«»]", "", estranei.intera(stato) or "").split())[:200],
                     "passi": passi[-PASSI:], "pagina": dove, "aperto": stato.get("dritto_aperto") or "", "muri": list(dict.fromkeys(stato.get("muri") or ()))[:8], "scaricati": dict(list((stato.get("scaricati") or {}).items())[-4:])}
    while len(_ULTIME) > MASSIMO_CHAT:
        _ULTIME.popitem(last=False)


def _prima(stato: dict) -> dict | None:
    r = _ULTIME.get(_chat(stato))
    if not r or time.time() - r["quando"] > DURA or r["pc"] and (qui := (stato.get("luogo_pc") or {}).get("pc")) and qui != r["pc"]:
        return None
    return r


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


def nota(stato: dict) -> str:
    """Per l'AI, in fondo alla domanda. "" = non c'era niente, o parla d'altro."""
    if not (r := _prima(stato)) or not (_continua(stato) or nel_browser(stato)):
        return ""
    fatto = f" Passi riusciti: {'; '.join(r['passi'])}." if r["passi"] else ""
    file = " ".join(f"Hai scaricato «{nome}»" + (f", che adesso e' in {dove} (per aprirlo: pc_apri con quel percorso)." if dove else ", nella cartella Download.") for nome, dove in r["scaricati"].items())
    titolo, url = r["pagina"] or ("", "")
    pagina = f" L'ultima pagina del tuo browser era «{re.sub(r'[«»]', '', titolo)}»: se ti serve ancora riaprila con pc_browser_apri, url {r['aperto'] or url}." if url else ""
    return (f"\n\n(Dall'app, non dall'utente: nella richiesta di prima, «{r['chiesto']}», sul PC hai lavorato davvero.{fatto} {file}{pagina} Se adesso continua quella riparti da qui: non rifare quello che e' fatto, e non dire che non l'hai fatto.)")


_DI_NUOVO = re.compile(r"\b(?:ri)?(?:controll|guard|cerc|verific|legg|aggiorn|ved)\w*|\bdi nuovo\b|\bancora\b|\bagain\b|\bcheck\w*", _I)


def gia_detto(stato: dict, testo) -> bool:
    """«Ho cercato un cinema vicino…», scritto sotto alla risposta in cui l'aveva cercato davvero: non e' una bugia, se non ci aggiunge numeri nuovi e nessuno gli ha chiesto di guardare un'altra volta (28/12/2026)."""
    if not isinstance(testo, str) or not _prima(stato) or _DI_NUOVO.search(_liscio(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message"))):
        return False
    numeri = lambda t: set(re.findall(r"\d+(?:[.,:]\d+)*", t))  # noqa: E731
    return numeri(testo[:12_000]) <= numeri(" ".join(str(t) for _chi, t in (stato.get("detti_prima") or [])[-4:]))


def primo_passo(stato: dict) -> tuple[str, dict] | None:
    """«Vuoi che lo installi io adesso?», «sì»: si apre il file appena scaricato."""
    r = _prima(stato)
    if not r or not stato.get("sul_pc") or "pc_apri" not in (stato.get("nomi_attivi") or ()) or stato.get("modo") == "piano":
        return None
    programmi = [dove for nome, dove in r["scaricati"].items() if dove and _PROGRAMMA.search(nome)]
    chiesto = _liscio(stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message"))
    ultima = next((t for chi, t in reversed(stato.get("detti_prima") or []) if chi == "assistant"), "")
    domanda = next((f for f in reversed(re.split(r"(?<=[.!?\n])\s+", _liscio(ultima)[-1500:])) if f.strip().endswith("?")), "")
    lo_vuole = _INSTALLARE.search(chiesto) and len(chiesto.split()) <= 12 or _INSTALLARE.search(domanda) and dopo_la_domanda.aspettava(stato)
    return ("pc_apri", {"cosa": programmi[-1], "spiegazione": "Apro il programma scaricato"}) if len(programmi) == 1 and lo_vuole and not re.search(r"\bnon\b|\bno\b|\baspetta\b", chiesto) else None
