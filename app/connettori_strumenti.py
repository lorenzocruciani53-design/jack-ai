"""Gli strumenti con cui Jack lavora sulle app collegate (Impostazioni > Connettori).

Pochi strumenti per tipo di cosa, non per servizio: «posta_cerca» guarda in tutte le caselle
collegate (Gmail e Outlook, anche piu' account), «file_cerca» in Google Drive e OneDrive, e cosi'
via. A Jack arrivano solo quelli dei tipi che l'utente ha collegato: niente collegamenti, niente
strumenti in piu' (e istruzioni piu' corte, quindi risposte piu' veloci).

Mandare una mail, aggiungere un evento, creare un file o una playlist, o usare uno strumento MCP che cambia
qualcosa chiede sempre il permesso in chat (pulsante «Manda»/«Consenti»): Jack non agisce da solo sulle app
della persona.
"""
from __future__ import annotations

import asyncio
import base64
import contextlib
import contextvars
import csv
import io
import json
import re
from datetime import datetime, timedelta
from html import escape
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import formataddr, getaddresses, parsedate_to_datetime
from urllib.parse import quote

import httpx

from . import argini, attachments, connettori, email_sender, mcp_client, posta_pronta, sono_io, webpage
from .connettori import ErroreConnettore
from .promemoria import FUSO, fuso_di

# Le ore di mail e impegni sono quelle di dove vive l'utente (esegui lo mette): a Londra «alle 15» finiva in calendario alle 14.
_FUSO_SUO: contextvars.ContextVar = contextvars.ContextVar("fuso_suo", default=FUSO)
MAX_LETTURA = 12000
MAX_RISPOSTA = 25_000_000  # byte: un file da 15 MB, anche scritto in base64 dentro una mail
_GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me"
_DRIVE = "https://www.googleapis.com/drive/v3"
_DRIVE_SU = "https://www.googleapis.com/upload/drive/v3/files"
_CAL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
_GRAPH = "https://graph.microsoft.com/v1.0/me"
_SPOTIFY = "https://api.spotify.com/v1"
_TASKS = "https://tasks.googleapis.com/tasks/v1"
_PEOPLE = "https://people.googleapis.com/v1"
_YT = "https://www.googleapis.com/youtube/v3"


def _s(nome: str, descr: str, proprieta: dict, richiesti: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": nome, "description": descr, "parameters": {
        "type": "object", "properties": proprieta, "required": richiesti or []}}}


_ACCOUNT = {"type": "string", "description": "Quale account (email o nome dato dall'utente). Vuoto = tutti / l'unico."}
STRUMENTI = {
    "posta": [
        _s("posta_cerca", "Cerca nelle mail dell'utente (Gmail/Outlook collegati, tutti gli account se non dici quale). "
           "Vuoto = le ultime arrivate. Sintassi di ricerca: parole, from:nome, is:unread, after:2026/01/31.",
           {"cerca": {"type": "string"}, "account": _ACCOUNT, "quante": {"type": "integer", "description": "max 20"}}),
        _s("posta_leggi", "Legge una mail intera dato l'id avuto da posta_cerca, compreso il testo degli allegati (PDF, "
           "Word, Excel, PowerPoint, file di testo; fino a 3 per mail).", {"id": {"type": "string"}}, ["id"]),
        _s("posta_scrivi", "Manda una mail (o una risposta) dall'account dell'utente: l'utente conferma col pulsante "
           "prima dell'invio. Con solo_bozza=true la lascia nelle bozze senza mandarla. " + posta_pronta.TONO,
           {"a": {"type": "string", "description": "indirizzi separati da virgola"}, "oggetto": {"type": "string"},
            "testo": {"type": "string"}, "cc": {"type": "string"}, "account": _ACCOUNT,
            "rispondi_a": {"type": "string", "description": "id della mail a cui rispondere"},
            "solo_bozza": {"type": "boolean"}}, ["testo"]),
        _s("posta_a_tanti", "Manda la STESSA mail a piu' persone, una mail separata a testa (nessuno vede gli altri "
           "indirizzi): es. «scrivi a tutti i genitori della classe». Nel testo {nome} diventa il nome di ognuno. "
           "L'utente vede l'elenco e conferma una volta sola. Massimo 50 persone.",
           {"destinatari": {"type": "string", "description": "uno per riga o separati da virgola, es. "
                                                              "«Anna Rossi <anna@x.it>, luca@y.it»"},
            "oggetto": {"type": "string"}, "testo": {"type": "string"}, "account": _ACCOUNT},
           ["destinatari", "testo"]),
    ],
    "file": [
        _s("file_cerca", "Cerca nei file dell'utente (Google Drive, OneDrive). Vuoto = i piu' recenti.",
           {"cerca": {"type": "string"}, "account": _ACCOUNT}),
        _s("file_leggi", "Legge il contenuto di un file (documenti, fogli, PDF, Word, Excel) dato l'id di file_cerca.",
           {"id": {"type": "string"}}, ["id"]),
        _s("documento_crea", "Crea un documento nuovo (o un foglio di calcolo da testo CSV) nel Drive/OneDrive "
           "dell'utente e ne da' il link (l'utente conferma col pulsante).",
           {"titolo": {"type": "string"}, "testo": {"type": "string", "description": "contenuto (Markdown o CSV)"},
            "tipo": {"type": "string", "enum": ["documento", "foglio"]}, "account": _ACCOUNT}, ["titolo", "testo"]),
    ],
    "calendario": [
        _s("calendario_eventi", "Gli impegni nel calendario dell'utente (Google/Outlook). Senza date: i prossimi 7 giorni.",
           {"da": {"type": "string", "description": "AAAA-MM-GG o AAAA-MM-GGTHH:MM, nell'ora dell'utente"},
            "a": {"type": "string"}, "cerca": {"type": "string"}, "account": _ACCOUNT}),
        _s("calendario_crea", "Aggiunge un evento al calendario dell'utente (conferma col pulsante). Orari nell'ora "
           "dell'utente, senza fuso, AAAA-MM-GGTHH:MM; solo la data = tutto il giorno.",
           {"titolo": {"type": "string"}, "inizio": {"type": "string"}, "fine": {"type": "string"},
            "luogo": {"type": "string"}, "note": {"type": "string"}, "account": _ACCOUNT}, ["titolo", "inizio"]),
    ],
    "musica": [
        _s("musica", "Spotify dell'utente: in_ascolto, cerca, riproduci (cosa + tipo), pausa, riprendi, avanti, "
           "indietro, in_coda, volume (0-100), le_mie_playlist, crea_playlist (nome + brani uno per riga "
           "«artista - titolo»; l'utente conferma col pulsante). Far partire la musica richiede Spotify Premium e un "
           "dispositivo acceso.",
           {"azione": {"type": "string", "enum": ["in_ascolto", "cerca", "riproduci", "pausa", "riprendi", "avanti",
                                                  "indietro", "in_coda", "volume", "le_mie_playlist", "crea_playlist"]},
            "cosa": {"type": "string"}, "tipo": {"type": "string", "enum": ["brano", "album", "artista", "playlist"]},
            "nome": {"type": "string", "description": "nome della playlist da creare"},
            "brani": {"type": "string"}, "volume": {"type": "integer"}, "account": _ACCOUNT}, ["azione"]),
    ],
    "attivita": [
        _s("attivita_elenco", "Le cose da fare dell'utente (Google Attività, Microsoft To Do), lista per lista. "
           "Senza lista: tutte. con_fatte=true per vedere anche quelle spuntate.",
           {"lista": {"type": "string"}, "cerca": {"type": "string"}, "con_fatte": {"type": "boolean"}, "account": _ACCOUNT}),
        _s("attivita_aggiungi", "Aggiunge una cosa da fare (l'utente conferma col pulsante). scadenza AAAA-MM-GG; "
           "senza lista va in quella principale.",
           {"titolo": {"type": "string"}, "note": {"type": "string"}, "scadenza": {"type": "string"},
            "lista": {"type": "string"}, "account": _ACCOUNT}, ["titolo"]),
        _s("attivita_fatta", "Spunta come fatta una cosa da fare, dato l'id avuto da attivita_elenco (l'utente conferma).",
           {"id": {"type": "string"}}, ["id"]),
    ],
    "contatti": [
        _s("contatti_cerca", "Cerca nei contatti dell'utente (Google Contatti, Outlook) per nome, email o numero: per "
           "sapere a che indirizzo o numero scrivere.", {"cerca": {"type": "string"}, "account": _ACCOUNT}, ["cerca"]),
    ],
    "video": [
        _s("youtube", "YouTube dell'utente: cerca (video, con cosa), le_mie_playlist, playlist (i video di una playlist: "
           "id), piaciuti, iscrizioni. Da' i link ai video.",
           {"azione": {"type": "string", "enum": ["cerca", "le_mie_playlist", "playlist", "piaciuti", "iscrizioni"]},
            "cosa": {"type": "string"}, "id": {"type": "string"}, "account": _ACCOUNT}, ["azione"]),
    ],
    "note": [
        _s("note_cerca", "Cerca tra le pagine di OneNote dell'utente (per titolo). Vuoto = le ultime modificate.",
           {"cerca": {"type": "string"}, "account": _ACCOUNT}),
        _s("note_leggi", "Legge una pagina di OneNote dato l'id avuto da note_cerca.", {"id": {"type": "string"}}, ["id"]),
        _s("note_crea", "Scrive una pagina nuova in OneNote, nella sezione predefinita (l'utente conferma col pulsante).",
           {"titolo": {"type": "string"}, "testo": {"type": "string"}, "account": _ACCOUNT}, ["titolo", "testo"]),
    ],
    "mcp": [
        _s("connettore_strumenti", "Elenca gli strumenti di un'app collegata via connettore (Notion, Trello, PayPal...) "
           "con i loro parametri. Usalo prima di connettore_usa se non sai i parametri.",
           {"connettore": {"type": "string", "description": "id del connettore o nome dell'app"},
            "cerca": {"type": "string", "description": "una parola del nome, per le app con molti strumenti (facoltativo)"}}, ["connettore"]),
        _s("connettore_usa", "Usa uno strumento di un'app collegata via connettore. Se cambia qualcosa l'utente conferma "
           "col pulsante.",
           {"connettore": {"type": "string"}, "strumento": {"type": "string"},
            "argomenti": {"type": "object", "description": "parametri dello strumento"}}, ["connettore", "strumento"]),
    ],
}
NOMI = {t["function"]["name"] for gruppo in STRUMENTI.values() for t in gruppo}
_ETICHETTE = {
    "posta_cerca": "Cerco nelle mail", "posta_leggi": "Leggo la mail", "posta_scrivi": "Preparo la mail", "posta_a_tanti": "Preparo le mail",
    "file_cerca": "Cerco nei file", "file_leggi": "Leggo il file", "documento_crea": "Creo il documento",
    "calendario_eventi": "Guardo il calendario", "calendario_crea": "Aggiungo l'evento", "musica": "Spotify",
    "connettore_strumenti": "Guardo cosa sa fare l'app", "connettore_usa": "Uso l'app collegata",
    "attivita_elenco": "Guardo le cose da fare", "attivita_aggiungi": "Aggiungo una cosa da fare",
    "attivita_fatta": "Spunto la cosa fatta", "contatti_cerca": "Cerco nei contatti", "youtube": "YouTube",
    "note_cerca": "Cerco negli appunti", "note_leggi": "Leggo la pagina", "note_crea": "Scrivo la pagina",
}
GRUPPI = ("posta", "calendario", "contatti", "attivita", "file", "note", "musica", "video", "mcp")


def strumenti_per(username: str) -> list[dict]:
    """Gli strumenti dei tipi di app che l'utente ha collegato."""
    gruppi: set[str] = set()
    for v in connettori.collegati(username):
        info = connettori.CATALOGO.get(v["servizio"], {"tipo": "mcp"})
        gruppi.update(["mcp"] if info["tipo"] == "mcp" else info.get("gruppi", []))
    return [t for g in GRUPPI if g in gruppi for t in STRUMENTI[g]]


def etichetta_passo(nome: str, argomenti: dict) -> str:
    cerca = " ".join(str(argomenti.get("cerca") or "").split())[:40]
    if nome == "posta_cerca" and cerca:
        return f"Cerco nelle mail «{cerca}»"
    if nome == "file_cerca" and cerca:
        return f"Cerco nei file «{cerca}»"
    if nome == "contatti_cerca" and cerca:
        return f"Cerco «{cerca}» nei contatti"
    if nome == "youtube" and argomenti.get("azione") == "cerca" and argomenti.get("cosa"):
        return f"Cerco su YouTube «{' '.join(str(argomenti['cosa']).split())[:40]}»"
    if nome == "musica":
        azione = str(argomenti.get("azione") or "")
        cosa = " ".join(str(argomenti.get("cosa") or "").split())[:40]
        return {"riproduci": f"Faccio partire {cosa}" if cosa else "Faccio partire la musica", "pausa": "Metto in pausa",
                "cerca": f"Cerco su Spotify «{cosa}»", "crea_playlist": "Creo la playlist",
                "in_ascolto": "Guardo cosa stai ascoltando"}.get(azione, "Spotify")
    if nome in ("connettore_usa", "connettore_strumenti"):
        chi = str(argomenti.get("connettore") or "").lower()
        app = next((info["nome"] for s, info in connettori.CATALOGO.items() if chi in (s, info["nome"].lower())), "")
        if app:
            return f"Uso {app}" if nome == "connettore_usa" else f"Guardo cosa sa fare {app}"
    return _ETICHETTE.get(nome, "Uso le app collegate")


# ------------------------------------------------------------------ richieste ai servizi

# Una scrittura (mandare, creare, eliminare) senza risposta puo' essere andata a buon fine lo stesso: «riprova» faceva
# partire la stessa mail due volte (21/12/2026).
_FORSE_FATTO = ("non so se e' andata. Prima di riprovare controlla (per una mail tra le inviate, per un evento nel "
                "calendario), per non farlo due volte, e di' all'utente che non e' sicuro.")


async def _chiama(stato: dict, voce: dict, metodo: str, url: str, **kw) -> httpx.Response:
    """Richiesta col gettone dell'account; se il servizio lo rifiuta si rinnova una volta."""
    username = stato["username"]
    for tentativo in range(2):
        gettone = await connettori.gettone(username, voce, forza=bool(tentativo))
        intestazioni = {**kw.pop("headers", {}), "Authorization": f"Bearer {gettone}"}
        try:
            # Google, Microsoft e Spotify: le loro risposte possono essere file interi.
            r = await connettori.http().request(metodo, url, headers=intestazioni, extensions={"massimo": MAX_RISPOSTA}, **kw)
        except httpx.TimeoutException:
            raise ErroreConnettore(f"{connettori.etichetta(voce)} ci mette troppo a rispondere: "
                                   + ("riprova." if metodo.upper() == "GET" else _FORSE_FATTO))
        except httpx.HTTPError:
            raise ErroreConnettore(f"{connettori.etichetta(voce)} non risponde: "
                                   + ("riprova tra poco." if metodo.upper() == "GET" else _FORSE_FATTO))
        if r.status_code != 401:
            kw["headers"] = {k: v for k, v in intestazioni.items() if k != "Authorization"}
            return r
        kw["headers"] = {k: v for k, v in intestazioni.items() if k != "Authorization"}
    raise ErroreConnettore(f"{connettori.etichetta(voce)} non da' piu' l'accesso: va ricollegato in Impostazioni > Connettori.")


def _controlla(r: httpx.Response, voce: dict, cosa: str) -> dict:
    if r.status_code == 403:
        raise ErroreConnettore(f"{connettori.etichetta(voce)} non permette di {cosa}: forse manca un permesso, "
                               "ricollegalo in Impostazioni > Connettori.")
    if r.status_code == 404:
        raise ErroreConnettore("Non l'ho trovato: forse e' stato cancellato o l'id e' sbagliato.")
    if r.status_code == 429:
        raise ErroreConnettore(f"{connettori.etichetta(voce)} chiede di rallentare: riprova tra un minuto.")
    if r.status_code >= 400:
        raise ErroreConnettore(f"{connettori.etichetta(voce)} ha dato un errore ({r.status_code}) mentre provavo a {cosa}.")
    if r.status_code == 204 or not r.content:
        return {}
    try:
        return r.json()
    except ValueError:
        return {}


def _tipo(voce: dict) -> str:
    return connettori.CATALOGO.get(voce["servizio"], {"tipo": "mcp"})["tipo"]


def _scegli(stato: dict, gruppo: str, account: str, per_agire: bool) -> list[dict]:
    """Gli account su cui lavorare. Per agire (mandare, creare) ne serve uno solo."""
    voci = connettori.trova(stato["username"], gruppo=gruppo, account=account)
    if not voci:
        tutti = connettori.trova(stato["username"], gruppo=gruppo)
        if not tutti:
            raise ErroreConnettore("L'utente non ha collegato nessuna app per questo: digli che puo' farlo in "
                                   "Impostazioni > Connettori.")
        raise ErroreConnettore("Non trovo l'account «" + account + "». Quelli collegati: " +
                               "; ".join(connettori.etichetta(v) for v in tutti))
    if per_agire and len(voci) > 1:
        raise ErroreConnettore("Ci sono piu' account: chiedi all'utente quale usare, poi richiama con account. Account: " +
                               "; ".join(connettori.etichetta(v) for v in voci))
    return voci


def _di_id(stato: dict, id_: str) -> tuple[dict, str]:
    """Gli id che Jack vede sono «collegamento:id del servizio»."""
    cid, _, interno = str(id_ or "").partition(":")
    voce = next((v for v in connettori.collegati(stato["username"]) if v["id"] == cid), None)
    if not voce or not interno or re.search(r"[\s?#%\\]|\.\.", interno):  # finisce in un indirizzo del servizio
        raise ErroreConnettore("Id non valido: usa quello dato da una ricerca (forma «c123abc:...»).")
    return voce, interno


def _quando(testo: str) -> str:
    try:
        d = parsedate_to_datetime(testo).astimezone(_FUSO_SUO.get())
        return d.strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError, IndexError):
        return testo or ""


def _taglia(testo: str, n: int = MAX_LETTURA) -> str:
    testo = (testo or "").strip()
    return testo if len(testo) <= n else testo[:n] + "\n[...il resto e' tagliato]"


# Caratteri che non si vedono, o che fanno leggere le parole al contrario: in un indirizzo o in un nome servono solo a farlo
# sembrare un altro.
_INVISIBILI = re.compile("[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180e\u200b-\u200f\u2028-\u202e\u2060-\u206f\u3164\ufe00-\ufe0f"
                         "\ufeff\uffa0\ufff0-\ufffb\U000e0000-\U000e0fff]")


def _mostra(testo: str, massimo: int = 20000) -> str:
    """Quello che si fa vedere prima del «si'»: tutto. Se non ci sta, si dice quanto manca: una parte tagliata in silenzio e' il posto
    giusto per nasconderci qualcosa."""
    testo = (testo or "").strip()
    return testo if len(testo) <= massimo else f"{testo[:massimo]}\n\n[… e altri {len(testo) - massimo} caratteri che qui non ci stanno]"


async def _in_parallelo(lavori: list, voci: list[dict]) -> list[str]:
    """Esegue una ricerca su piu' account insieme; un account che non risponde non blocca gli altri."""
    risultati = await asyncio.gather(*lavori, return_exceptions=True)
    testi = []
    for voce, esito in zip(voci, risultati):
        testo = esito if isinstance(esito, str) else (str(esito) if isinstance(esito, ErroreConnettore) else
                                                      "non ha risposto, riprova.")
        testi.append(f"## {connettori.etichetta(voce)}\n{testo}")
    return testi


# ------------------------------------------------------------------ posta

def _b64(dati: str) -> bytes:
    return base64.urlsafe_b64decode(dati + "=" * (-len(dati) % 4))


def _testo_html(html: str) -> str:
    return webpage.testo_html(html, MAX_LETTURA + 1)  # un carattere in piu': _taglia deve sapere se continua


_DATE_E_PESI = re.compile(r"(?i)\b(?:newer|older|newer_than|older_than|after|before|received|sent|larger|smaller|size)\s*[:<>=]+\s*\"?[\d/.:-]+[a-z]?\"?")


def _prova_cifre(cerca: str) -> bool:
    """Una ricerca con delle cifre («oggetto:48*»): sapere se trova una mail di Jack vuol dire indovinarne il codice un pezzo alla volta.
    Quelle mail allora non si elencano (sono_io)."""
    return bool(re.search(r"[\d*]", _DATE_E_PESI.sub("", cerca)))


async def _gmail_cerca(stato, voce, cerca: str, quante: int) -> str:
    r = await _chiama(stato, voce, "GET", f"{_GMAIL}/messages", params={"q": cerca or "in:inbox", "maxResults": quante})
    ids = [m["id"] for m in _controlla(r, voce, "cercare le mail").get("messages") or []]
    if not ids:
        return "Nessuna mail trovata."

    async def una(mid: str) -> str:
        x = await _chiama(stato, voce, "GET", f"{_GMAIL}/messages/{mid}",
                          params=[("format", "metadata"), ("metadataHeaders", "From"), ("metadataHeaders", "Subject"),
                                  ("metadataHeaders", "Date")])
        m = _controlla(x, voce, "leggere la mail")
        h = {i["name"].lower(): i["value"] for i in (m.get("payload") or {}).get("headers") or []}
        nuova = " · DA LEGGERE" if "UNREAD" in (m.get("labelIds") or []) else ""
        if cifre and sono_io.di_sicurezza(h.get("subject", "")):
            return ""
        return (f"- [{voce['id']}:{mid}] {_quando(h.get('date', ''))} · {h.get('from', '')} · "
                f"«{h.get('subject', '(senza oggetto)')}»{nuova}\n  {(m.get('snippet') or '')[:160]}")

    cifre = _prova_cifre(cerca)
    return "\n".join(r for r in await asyncio.gather(*(una(i) for i in ids)) if r) or "Nessuna mail trovata."


# Allegati delle mail: Jack ne legge il testo (PDF, Word, Excel, PowerPoint, testo), pochi e non enormi,
# cosi' leggere una mail resta veloce. Degli altri resta il nome.
MAX_ALLEGATI_LETTI = 3
MAX_PESO_ALLEGATO = 10_000_000
MAX_PESO_INSIEME = 15_000_000  # in tutto per una mail, come un file del Drive: la memoria del server e' poca
MAX_TESTO_ALLEGATO = 4000  # caratteri di ognuno quando sono tre; se e' uno solo ne ha MAX_LETTURA
_ESTENSIONI_LEGGIBILI = ("pdf", "docx", "xlsx", "pptx", "txt", "md", "csv", "json", "xml", "html")


def _allegato_leggibile(nome: str, tipo: str) -> bool:
    estensione = nome.lower().rsplit(".", 1)[-1] if "." in nome else ""
    return estensione in _ESTENSIONI_LEGGIBILI or tipo in _TIPI_LEGGIBILI or tipo.startswith("text/")


def _peso(valore) -> int:
    try:
        return int(valore or 0)
    except (TypeError, ValueError):
        return 0


def _da_leggere(nome: str, tipo: str, peso, altro: dict) -> dict | None:
    """La voce di un allegato che Jack puo' leggere ({nome, tipo, peso, ...}; «grande» se pesa troppo), o None."""
    if not _allegato_leggibile(nome, tipo):
        return None
    return {"nome": nome, "tipo": tipo, "peso": _peso(peso), "grande": _peso(peso) > MAX_PESO_ALLEGATO, **altro}


def _testo_allegato(dati: bytes, tipo: str, nome: str, quanti: int = MAX_TESTO_ALLEGATO) -> str:
    """Il testo di un allegato per Jack; un file rovinato o senza testo non fa fallire la lettura della mail."""
    return f"--- Allegato «{nome}» ---\n{_testo_file(dati, tipo, nome, quanti)}"


async def _leggi_allegati(scelti: list[dict], scarica) -> str:
    """scelti = [{nome, tipo, peso, grande, ...}]; scarica(allegato) -> bytes | None. Il testo dei primi allegati
    leggibili, scaricati insieme: una mail con tre allegati non costa tre attese di fila."""
    grandi = [a for a in scelti if a.get("grande")]
    letti, saltati, spazio = [], 0, MAX_PESO_INSIEME
    for a in scelti:
        if a.get("grande"):
            continue
        if len(letti) < MAX_ALLEGATI_LETTI and a.get("peso", 0) <= spazio:
            letti.append(a)
            spazio -= a.get("peso", 0)
        else:
            saltati += 1
    quanti = max(MAX_TESTO_ALLEGATO, MAX_LETTURA // max(1, len(letti)))

    async def uno(a: dict) -> str:
        try:
            dati = await scarica(a)
        except Exception:  # noqa: BLE001 - un allegato che non arriva non fa fallire la lettura della mail
            dati = None
        if not dati:
            return f"--- Allegato «{a['nome']}» ---\n(non sono riuscito a scaricarlo)"
        return await argini.in_corsia("documenti", _testo_allegato, dati, a.get("tipo", ""), a["nome"], quanti)

    pezzi = list(await asyncio.gather(*(uno(a) for a in letti)))
    pezzi += [f"--- Allegato «{a['nome']}» ---\n(pesa piu' di {MAX_PESO_ALLEGATO // 1_000_000} MB: da qui non lo leggo)"
              for a in grandi[:MAX_ALLEGATI_LETTI]]
    if saltati:
        quali = "Un altro allegato non l'ho letto" if saltati == 1 else f"Altri {saltati} allegati non letti"
        pezzi.append(f"({quali}: ne leggo al massimo {MAX_ALLEGATI_LETTI} per mail, "
                     f"{MAX_PESO_INSIEME // 1_000_000} MB in tutto.)")
    return ("\n\n" + "\n\n".join(pezzi)) if pezzi else ""


def _parti_gmail(parte: dict, testi: list, html: list, allegati: list, da_leggere: list | None = None) -> None:
    tipo = parte.get("mimeType", "")
    corpo = parte.get("body") or {}
    if parte.get("filename"):
        allegati.append(parte["filename"])
        if da_leggere is not None and (corpo.get("attachmentId") or corpo.get("data")):
            voce_allegato = _da_leggere(parte["filename"], tipo, corpo.get("size"),
                                        {"id": corpo.get("attachmentId", ""), "dati": corpo.get("data", "")})
            if voce_allegato:
                da_leggere.append(voce_allegato)
    elif tipo == "text/plain" and corpo.get("data"):
        testi.append(_b64(corpo["data"]).decode("utf-8", "replace"))
    elif tipo == "text/html" and corpo.get("data"):
        html.append(_b64(corpo["data"]).decode("utf-8", "replace"))
    for sotto in parte.get("parts") or []:
        _parti_gmail(sotto, testi, html, allegati, da_leggere)


async def _gmail_leggi(stato, voce, mid: str) -> str:
    m = _controlla(await _chiama(stato, voce, "GET", f"{_GMAIL}/messages/{mid}", params={"format": "full"}),
                   voce, "leggere la mail")
    h = {i["name"].lower(): i["value"] for i in (m.get("payload") or {}).get("headers") or []}
    testi, html, allegati, da_leggere = [], [], [], []
    _parti_gmail(m.get("payload") or {}, testi, html, allegati, da_leggere)
    corpo = "\n".join(testi) or await asyncio.to_thread(_testo_html, "\n".join(html))

    async def scarica(a: dict) -> bytes | None:
        if a["dati"]:
            return _b64(a["dati"])
        r = await _chiama(stato, voce, "GET", f"{_GMAIL}/messages/{mid}/attachments/{quote(str(a['id']), safe='')}")
        if r.status_code >= 400:
            return None
        return _b64(str((_controlla(r, voce, "scaricare l'allegato")).get("data") or ""))

    return (f"Da: {h.get('from', '')}\nA: {h.get('to', '')}\n" + (f"Cc: {h['cc']}\n" if h.get("cc") else "") +
            f"Data: {_quando(h.get('date', ''))}\nOggetto: {h.get('subject', '')}\n" +
            (f"Allegati: {', '.join(allegati)}\n" if allegati else "") + "\n" + _taglia(corpo) +
            await _leggi_allegati(da_leggere, scarica))


def _persone(testo) -> list[tuple[str, str]]:
    """(nome, indirizzo) di ogni destinatario scritto in testo, una volta sola. La conferma e l'invio partono tutti e due da
    qui: quello che si vede e' quello a cui si manda, e nessun indirizzo resta nascosto. Un dominio con lettere di un altro
    alfabeto (che sembrano le nostre) si legge com'e' davvero, «xn--...»."""
    pezzi = re.sub(r"[;\r\n]", ",", _INVISIBILI.sub("", str(testo or "")))
    return _valide(getaddresses([re.sub(r",(?:\s*,)+", ",", pezzi).strip(", \t")]))


def _valide(coppie) -> list[tuple[str, str]]:
    persone: dict[str, tuple[str, str]] = {}
    for nome, email in coppie:
        with contextlib.suppress(Exception):  # «=?utf-8?q?Nicol=C3=B2?=» -> «Nicolò»
            nome = str(make_header(decode_header(nome)))
        nome = _INVISIBILI.sub("", nome)
        locale, chiocciola, dominio = email.strip().rpartition("@")
        with contextlib.suppress(UnicodeError):
            email = f"{locale.encode('ascii').decode()}@{dominio.encode('idna').decode()}"
            if chiocciola and locale and dominio and not re.search(r"[\s<>,;]", email):
                persone.setdefault(email.lower(), (" ".join(nome.split()), email))
    return list(persone.values())


def _scritte(persone: list[tuple[str, str]]) -> str:
    return ", ".join(f"{nome} <{email}>" if nome else email for nome, email in persone)


async def _gmail_originale(stato, voce, mid: str) -> dict:
    """La mail a cui si risponde: chi l'ha scritta, a chi va la risposta, l'oggetto e la conversazione."""
    orig = _controlla(await _chiama(stato, voce, "GET", f"{_GMAIL}/messages/{mid}",
                                    params=[("format", "metadata"), ("metadataHeaders", "Message-ID"),
                                            ("metadataHeaders", "References"), ("metadataHeaders", "Subject"),
                                            ("metadataHeaders", "From"), ("metadataHeaders", "Reply-To")]),
                      voce, "rispondere")
    h = {i["name"].lower(): i["value"] for i in (orig.get("payload") or {}).get("headers") or []}
    oggetto, di = sono_io.coperto(h.get("subject", ""), di_posta=True), _persone(h.get("from"))  # si legge nella conferma, e parte
    return {"id": mid, "di": di, "a": _persone(h.get("reply-to")) or di, "conversazione": orig.get("threadId", ""),
            "oggetto": oggetto if oggetto.lower().startswith("re:") else f"Re: {oggetto}",
            "message_id": h.get("message-id", ""), "precedenti": h.get("references", "")}


async def _gmail_manda(stato, voce, a, oggetto, testo, cc, orig, bozza) -> str:
    msg = EmailMessage()
    if orig.get("message_id"):
        msg["In-Reply-To"] = orig["message_id"]
        msg["References"] = f"{orig['precedenti']} {orig['message_id']}".strip()
    msg["To"] = ", ".join(map(formataddr, a))
    if cc:
        msg["Cc"] = ", ".join(map(formataddr, cc))
    msg["Subject"] = oggetto
    msg.set_content(testo)
    grezzo = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    corpo = {"raw": grezzo, **({"threadId": orig["conversazione"]} if orig.get("conversazione") else {})}
    if bozza:
        _controlla(await _chiama(stato, voce, "POST", f"{_GMAIL}/drafts", json={"message": corpo}), voce, "salvare la bozza")
        return f"Bozza salvata in {connettori.etichetta(voce)} (non mandata)."
    _controlla(await _chiama(stato, voce, "POST", f"{_GMAIL}/messages/send", json=corpo), voce, "mandare la mail")
    return f"Mail mandata da {connettori.etichetta(voce)} a {_scritte(a)}" + (f", in copia a {_scritte(cc)}" if cc else "") + "."


def _indirizzi(persone: list[tuple[str, str]]) -> list[dict]:
    return [{"emailAddress": {"address": email, **({"name": nome} if nome else {})}} for nome, email in persone]


async def _outlook_cerca(stato, voce, cerca: str, quante: int) -> str:
    campi = "id,subject,from,receivedDateTime,bodyPreview,isRead"
    if cerca:
        r = await _chiama(stato, voce, "GET", f"{_GRAPH}/messages",
                          params={"$search": f'"{cerca.replace(chr(34), "")}"', "$top": quante, "$select": campi})
    else:
        r = await _chiama(stato, voce, "GET", f"{_GRAPH}/mailFolders/inbox/messages",
                          params={"$top": quante, "$select": campi, "$orderby": "receivedDateTime desc"})
    righe = []
    for m in _controlla(r, voce, "cercare le mail").get("value") or []:
        da = ((m.get("from") or {}).get("emailAddress") or {})
        quando = (m.get("receivedDateTime") or "")[:16].replace("T", " ")
        nuova = "" if m.get("isRead", True) else " · DA LEGGERE"
        if sono_io.di_sicurezza(m.get("subject") or "") and _prova_cifre(cerca):
            continue
        righe.append(f"- [{voce['id']}:{m['id']}] {quando} · {da.get('name', '')} <{da.get('address', '')}> · "
                     f"«{m.get('subject') or '(senza oggetto)'}»{nuova}\n  {(m.get('bodyPreview') or '')[:160]}")
    return "\n".join(righe) or "Nessuna mail trovata."


async def _outlook_leggi(stato, voce, mid: str) -> str:
    m = _controlla(await _chiama(stato, voce, "GET", f"{_GRAPH}/messages/{mid}",
                                 params={"$select": "subject,from,toRecipients,ccRecipients,receivedDateTime,body,hasAttachments"},
                                 headers={"Prefer": 'outlook.body-content-type="text"'}), voce, "leggere la mail")
    def chi(lista):
        return ", ".join((x.get("emailAddress") or {}).get("address", "") for x in lista or [])
    da = (m.get("from") or {}).get("emailAddress") or {}
    nomi, da_leggere = [], []
    if m.get("hasAttachments"):
        # Un elenco che non arriva (o arriva strano) non deve far fallire la lettura della mail: resta «Ha allegati».
        try:
            r = await _chiama(stato, voce, "GET", f"{_GRAPH}/messages/{mid}/attachments",
                              params={"$select": "id,name,contentType,size,isInline", "$top": 20})
            elenco = r.json().get("value") if r.status_code < 400 and r.content else []
        except (ErroreConnettore, ValueError, AttributeError):
            elenco = []
        for a in elenco if isinstance(elenco, list) else []:
            if not isinstance(a, dict) or a.get("isInline") or not a.get("name"):
                continue
            nomi.append(str(a["name"]))
            # Solo i file veri (non le mail o i link allegati) e leggibili.
            if str(a.get("@odata.type") or "").endswith("fileAttachment") and a.get("id"):
                voce_allegato = _da_leggere(str(a["name"]), str(a.get("contentType") or ""), a.get("size"), {"id": a["id"]})
                if voce_allegato:
                    da_leggere.append(voce_allegato)

    async def scarica(a: dict) -> bytes | None:
        r = await _chiama(stato, voce, "GET", f"{_GRAPH}/messages/{mid}/attachments/{quote(str(a['id']), safe='')}/$value")
        return r.content if r.status_code < 400 else None

    allegati = f"Allegati: {', '.join(nomi)}\n" if nomi else ("Ha allegati.\n" if m.get("hasAttachments") else "")
    return (f"Da: {da.get('name', '')} <{da.get('address', '')}>\nA: {chi(m.get('toRecipients'))}\n" +
            (f"Cc: {chi(m.get('ccRecipients'))}\n" if m.get("ccRecipients") else "") +
            f"Data: {(m.get('receivedDateTime') or '')[:16].replace('T', ' ')}\nOggetto: {m.get('subject', '')}\n" +
            allegati + "\n" + _taglia((m.get("body") or {}).get("content", "")) +
            await _leggi_allegati(da_leggere, scarica))


async def _outlook_originale(stato, voce, mid: str) -> dict:
    """Come _gmail_originale."""
    m = _controlla(await _chiama(stato, voce, "GET", f"{_GRAPH}/messages/{mid}", params={"$select": "subject,from,replyTo"}),
                   voce, "rispondere")
    chi = lambda voci: _valide((x.get("name") or "", x.get("address") or "")  # noqa: E731
                               for x in ((v or {}).get("emailAddress") or {} for v in voci or []))
    di, oggetto = chi([m.get("from")]), m.get("subject") or ""
    di_jack = email_sender.mittente() in [e.lower() for _, e in di] or sono_io.di_sicurezza(oggetto)
    oggetto = sono_io.coperto(oggetto, di_posta=True)
    return {"id": mid, "di": di, "a": chi(m.get("replyTo")) or di, "di_jack": di_jack,
            "oggetto": oggetto if oggetto.lower().startswith("re:") else f"Re: {oggetto}"}


async def _outlook_manda(stato, voce, a, oggetto, testo, cc, orig, bozza) -> str:
    # Outlook mette nella risposta anche il testo di prima: di un'email di Jack no, puo' avere dentro un codice (sono_io.coperto).
    if orig and not orig.get("di_jack"):
        # Una risposta vera (resta nella stessa conversazione) a chi si e' visto nella conferma e a nessun altro: si prepara,
        # si scrivono destinatari, copia e oggetto al posto di quelli messi da Outlook, e si manda quella.
        pronta = _controlla(await _chiama(stato, voce, "POST", f"{_GRAPH}/messages/{orig['id']}/createReply", json={"comment": testo}),
                            voce, "salvare la bozza" if bozza else "rispondere")
        messaggio = f"{_GRAPH}/messages/{pronta.get('id')}"
        try:
            if not pronta.get("id"):
                raise ErroreConnettore(f"{connettori.etichetta(voce)} non ha preparato la risposta: non e' partito niente.")
            _controlla(await _chiama(stato, voce, "PATCH", messaggio, json={
                "toRecipients": _indirizzi(a), "ccRecipients": _indirizzi(cc), "subject": oggetto}), voce, "rispondere")
        except ErroreConnettore:
            with contextlib.suppress(ErroreConnettore):  # niente mezze risposte tra le bozze
                await _chiama(stato, voce, "DELETE", messaggio)
            raise
        if bozza:
            return f"Bozza di risposta salvata in {connettori.etichetta(voce)} (non mandata)."
        _controlla(await _chiama(stato, voce, "POST", f"{messaggio}/send", content=b""), voce, "rispondere")
        return f"Risposta mandata da {connettori.etichetta(voce)} a {_scritte(a)}" + (f", in copia a {_scritte(cc)}" if cc else "") + "."
    messaggio = {"subject": oggetto, "body": {"contentType": "Text", "content": testo},
                 "toRecipients": _indirizzi(a), "ccRecipients": _indirizzi(cc)}
    if bozza:
        _controlla(await _chiama(stato, voce, "POST", f"{_GRAPH}/messages", json=messaggio), voce, "salvare la bozza")
        return f"Bozza salvata in {connettori.etichetta(voce)} (non mandata)."
    _controlla(await _chiama(stato, voce, "POST", f"{_GRAPH}/sendMail", json={"message": messaggio, "saveToSentItems": True}),
               voce, "mandare la mail")
    return f"Mail mandata da {connettori.etichetta(voce)} a {_scritte(a)}" + (f", in copia a {_scritte(cc)}" if cc else "") + "."


async def posta_cerca(stato, argomenti) -> str:
    voci = _scegli(stato, "posta", str(argomenti.get("account") or ""), per_agire=False)
    quante = max(1, min(20, int(argomenti.get("quante") or 8)))
    cerca = str(argomenti.get("cerca") or "").strip()
    lavori = [(_gmail_cerca if _tipo(v) == "google" else _outlook_cerca)(stato, v, cerca, quante) for v in voci]
    return "\n\n".join(await _in_parallelo(lavori, voci))


async def posta_leggi(stato, argomenti) -> str:
    voce, mid = _di_id(stato, argomenti.get("id"))
    return await (_gmail_leggi if _tipo(voce) == "google" else _outlook_leggi)(stato, voce, mid)


_ALTROVE = "Attenzione: la mail è di {}, ma la risposta va a un altro indirizzo."


def _conferma_mail(voce: dict, titolo: str, a, cc, oggetto: str, testo: str, orig: dict | None = None) -> dict:
    """La scheda «Mando questo a...?»: tutti gli indirizzi, l'oggetto e il testo intero. L'avviso (perche') lo
    scrive il codice, mai il modello: chi risponde a una mail puo' finire a scrivere a un altro."""
    di = {e.lower() for _, e in (orig or {}).get("di") or []}
    altrove = bool(orig) and not di & {e.lower() for _, e in a}
    return {"tipo": "messaggio", "a": titolo, "pc": connettori.etichetta(voce), "app": "", "via": "app",
            "icona": connettori.icona(voce["servizio"]),
            "comando": (f"A: {_scritte(a)}\n" if len(a) > 1 or cc else "") + (f"Cc: {_scritte(cc)}\n" if cc else "")
                       + (f"Oggetto: {oggetto}\n" if oggetto else "") + f"\n{_mostra(testo)}",
            "perche": _ALTROVE.format(_scritte(orig["di"]) or "un indirizzo che non si legge") if altrove else ""}


async def posta_scrivi(stato, argomenti, consenso) -> str:
    rispondi = str(argomenti.get("rispondi_a") or "")
    if rispondi:
        voce, rispondi = _di_id(stato, rispondi)
    else:
        voce = _scegli(stato, "posta", str(argomenti.get("account") or ""), per_agire=True)[0]
    google = _tipo(voce) == "google"
    testo = str(argomenti.get("testo") or "").strip()
    bozza = argomenti.get("solo_bozza") in (True, "true")
    if not testo:
        return "Manca il testo della mail."
    a, cc = _persone(argomenti.get("a")), _persone(argomenti.get("cc"))
    orig = await (_gmail_originale if google else _outlook_originale)(stato, voce, rispondi) if rispondi else {}
    a = a or orig.get("a") or []
    if not a:
        return "Manca un indirizzo email valido a cui mandarla: chiedilo all'utente."
    cc = [x for x in cc if x[1].lower() not in {e.lower() for _, e in a}]
    if len(a) + len(cc) > MAX_DESTINATARI:
        return f"Sono {len(a) + len(cc)} persone: il massimo e' {MAX_DESTINATARI} alla volta."
    oggetto = " ".join(_INVISIBILI.sub("", str(argomenti.get("oggetto") or orig.get("oggetto") or "")).split())
    titolo = _scritte(a) if len(a) == 1 else f"{len(a)} persone"
    if cc:
        titolo += f" (e {len(cc)} in copia)"
    if not bozza and not await consenso(_conferma_mail(voce, titolo, a, cc, oggetto, testo, orig), False):
        return ("L'utente NON ha confermato: la mail non e' stata mandata. Non riprovare; chiedi se vuole cambiare "
                "qualcosa o salvarla come bozza.")
    return await (_gmail_manda if google else _outlook_manda)(stato, voce, a, oggetto, testo, cc, orig, bozza)


MAX_DESTINATARI = 50


async def posta_a_tanti(stato, argomenti, consenso) -> str:
    """Una mail a testa, con una sola conferma che mostra a chi va e il testo."""
    voce = _scegli(stato, "posta", str(argomenti.get("account") or ""), per_agire=True)[0]
    testo = str(argomenti.get("testo") or "").strip()
    oggetto = " ".join(_INVISIBILI.sub("", str(argomenti.get("oggetto") or "")).split())
    persone = _persone(argomenti.get("destinatari"))
    if not testo:
        return "Manca il testo della mail."
    if not persone:
        return "Mancano gli indirizzi email: chiedili all'utente (o cercali nei contatti con contatti_cerca)."
    if len(persone) > MAX_DESTINATARI:
        return f"Sono {len(persone)} persone: il massimo e' {MAX_DESTINATARI} alla volta. Dividile in piu' invii."
    titolo = f"{len(persone)} persone, una mail a testa" if len(persone) > 1 else _scritte(persone)
    if not await consenso(_conferma_mail(voce, titolo, persone, [], oggetto, testo), False):
        return ("L'utente NON ha confermato: nessuna mail e' stata mandata. Non riprovare; chiedi se vuole cambiare "
                "qualcosa.")
    funzione = _gmail_manda if _tipo(voce) == "google" else _outlook_manda
    mandate, sbagliate, forse = [], [], []
    for nome, email in persone:
        personale = testo.replace("{nome}", nome.split()[0] if nome else "").replace(" ,", ",")
        try:
            await funzione(stato, voce, [(nome, email)], oggetto, personale, [], {}, False)
            mandate.append(email)
        except Exception as exc:  # noqa: BLE001 - si dice quali non sono partite, le altre si mandano
            if _FORSE_FATTO in str(exc):  # puo' essere arrivata: messa tra le «non partite» veniva mandata due volte
                forse.append(email)
            else:
                sbagliate.append(f"{email} ({str(exc)[:80]})")
    esito = f"Mandate {len(mandate)} mail su {len(persone)} da {connettori.etichetta(voce)}."
    if sbagliate:
        esito += " Non partite: " + "; ".join(sbagliate) + "."
    if forse:
        esito += (" Per queste il servizio non ha risposto e non so se sono partite: " + ", ".join(forse)
                  + ". Non rimandarle: di' all'utente di guardare prima nella posta inviata.")
    return esito


# ------------------------------------------------------------------ file

_GOOGLE_ESPORTA = {"application/vnd.google-apps.document": "text/plain",
                   "application/vnd.google-apps.spreadsheet": "text/csv",
                   "application/vnd.google-apps.presentation": "text/plain"}
_TIPI_LEGGIBILI = {"application/pdf": attachments.extract_pdf_text,
                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document": attachments.extract_docx_text,
                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": attachments.extract_xlsx_text,
                   "application/vnd.openxmlformats-officedocument.presentationml.presentation": attachments.extract_pptx_text}
_NOMI_TIPI = {"application/vnd.google-apps.document": "documento Google", "application/vnd.google-apps.spreadsheet":
              "foglio Google", "application/vnd.google-apps.presentation": "presentazione Google",
              "application/vnd.google-apps.folder": "cartella", "application/pdf": "PDF"}


def _da_byte(dati: bytes, tipo: str, nome: str, quanti: int = MAX_LETTURA) -> str:
    estensione = nome.lower().rsplit(".", 1)[-1] if "." in nome else ""
    per_estensione = {"pdf": "application/pdf",
                      "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                      "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                      "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation"}
    estrai = _TIPI_LEGGIBILI.get(tipo) or _TIPI_LEGGIBILI.get(per_estensione.get(estensione, ""))
    if estrai:
        testo = estrai(dati, quanti + 1)  # un carattere in piu': se il file continua, Jack lo deve sapere
        return _taglia(testo[:quanti], quanti) + ("\n[...il resto e' tagliato]" if len(testo) > quanti else "")
    if tipo.startswith("text/") or tipo in ("application/json", "application/xml") or estensione in (
            "txt", "md", "csv", "json", "xml", "html", "py", "js", "css"):
        # anche i CSV di Excel (Windows-1252) e i testi UTF-16; di un file lunghissimo si apre solo la parte che serve
        return _taglia(attachments.decodifica_testo(dati[:4 * quanti + 8]), quanti)
    return f"Questo tipo di file ({tipo or estensione or 'sconosciuto'}) non lo so leggere: c'e' solo il nome."


def _testo_file(dati: bytes, tipo: str, nome: str, quanti: int = MAX_LETTURA) -> str:
    """Come _da_byte, ma un file senza testo (un PDF scansionato) o rovinato diventa una frase chiara per Jack,
    non un errore che fa cadere lo strumento."""
    try:
        return _da_byte(dati, tipo, nome, quanti)
    except attachments.PdfSenzaTesto:
        return ("(Questo PDF e' una scansione: le pagine sono immagini, senza testo da leggere da qui. Dillo "
                "all'utente: se lo allega in chat, ne guardi le prime pagine come foto.)")
    except attachments.AttachmentError as exc:
        return f"(Non letto: {exc}.)"
    except Exception:  # noqa: BLE001 - file rovinato
        return "(Non letto: il file sembra rovinato.)"


async def _drive_cerca(stato, voce, cerca: str) -> str:
    parametri = {"pageSize": 10, "fields": "files(id,name,mimeType,modifiedTime,webViewLink)",
                 "q": "trashed=false", "orderBy": "modifiedTime desc"}
    if cerca:
        pulito = cerca.replace("\\", "\\\\").replace("'", "\\'")
        parametri["q"] = f"trashed=false and (name contains '{pulito}' or fullText contains '{pulito}')"
        parametri.pop("orderBy")
    r = await _chiama(stato, voce, "GET", f"{_DRIVE}/files", params=parametri)
    righe = [f"- [{voce['id']}:{f['id']}] {f['name']} ({_NOMI_TIPI.get(f.get('mimeType'), f.get('mimeType', '').split('/')[-1])}"
             f", modificato {(f.get('modifiedTime') or '')[:10]}) {f.get('webViewLink', '')}"
             for f in _controlla(r, voce, "cercare i file").get("files") or []]
    return "\n".join(righe) or "Nessun file trovato."


async def _drive_leggi(stato, voce, fid: str) -> str:
    info = _controlla(await _chiama(stato, voce, "GET", f"{_DRIVE}/files/{fid}",
                                    params={"fields": "name,mimeType,size,webViewLink"}), voce, "leggere il file")
    tipo, nome = info.get("mimeType", ""), info.get("name", "")
    testa = f"File: {nome}\nLink: {info.get('webViewLink', '')}\n\n"
    if tipo in _GOOGLE_ESPORTA:
        r = await _chiama(stato, voce, "GET", f"{_DRIVE}/files/{fid}/export", params={"mimeType": _GOOGLE_ESPORTA[tipo]})
        if r.status_code >= 400:
            _controlla(r, voce, "leggere il file")
        return testa + _taglia(r.content.decode("utf-8", "replace"))
    if tipo.startswith("application/vnd.google-apps"):
        return testa + "Questo tipo di file Google non si puo' leggere come testo."
    if int(info.get("size") or 0) > 15_000_000:
        return testa + "Il file e' troppo grande da leggere (oltre 15 MB)."
    r = await _chiama(stato, voce, "GET", f"{_DRIVE}/files/{fid}", params={"alt": "media"})
    if r.status_code >= 400:
        _controlla(r, voce, "scaricare il file")
    return testa + await argini.in_corsia("documenti", _testo_file, r.content, tipo, nome)


async def _onedrive_cerca(stato, voce, cerca: str) -> str:
    campi = {"$top": 10, "$select": "id,name,size,lastModifiedDateTime,webUrl,file,folder"}
    if cerca:
        url = f"{_GRAPH}/drive/root/search(q='{quote(cerca.replace(chr(39), chr(39) * 2))}')"
    else:
        url, campi = f"{_GRAPH}/drive/recent", {"$top": 10}
    r = await _chiama(stato, voce, "GET", url, params=campi)
    righe = []
    for f in _controlla(r, voce, "cercare i file").get("value") or []:
        tipo = "cartella" if f.get("folder") else ((f.get("file") or {}).get("mimeType") or "file").split("/")[-1]
        righe.append(f"- [{voce['id']}:{f['id']}] {f.get('name')} ({tipo}, modificato "
                     f"{(f.get('lastModifiedDateTime') or '')[:10]}) {f.get('webUrl', '')}")
    return "\n".join(righe) or "Nessun file trovato."


async def _onedrive_leggi(stato, voce, fid: str) -> str:
    info = _controlla(await _chiama(stato, voce, "GET", f"{_GRAPH}/drive/items/{fid}"), voce, "leggere il file")
    nome, tipo = info.get("name", ""), (info.get("file") or {}).get("mimeType", "")
    testa = f"File: {nome}\nLink: {info.get('webUrl', '')}\n\n"
    if info.get("folder"):
        return testa + "E' una cartella."
    if int(info.get("size") or 0) > 15_000_000:
        return testa + "Il file e' troppo grande da leggere (oltre 15 MB)."
    r = await _chiama(stato, voce, "GET", f"{_GRAPH}/drive/items/{fid}/content", follow_redirects=True)
    if r.status_code >= 400:
        _controlla(r, voce, "scaricare il file")
    return testa + await argini.in_corsia("documenti", _testo_file, r.content, tipo, nome)


def _docx(titolo: str, testo: str) -> bytes:
    from docx import Document
    doc = Document()
    doc.add_heading(titolo, 0)
    for riga in testo.splitlines():
        intestazione = re.match(r"^(#{1,3})\s+(.*)", riga)
        if intestazione:
            doc.add_heading(intestazione.group(2), len(intestazione.group(1)))
        elif re.match(r"^\s*[-*]\s+", riga):
            doc.add_paragraph(re.sub(r"^\s*[-*]\s+", "", riga), style="List Bullet")
        elif riga.strip():
            doc.add_paragraph(riga.replace("**", ""))
    uscita = io.BytesIO()
    doc.save(uscita)
    return uscita.getvalue()


def _xlsx(testo: str) -> bytes:
    from openpyxl import Workbook
    libro = Workbook()
    foglio = libro.active
    separatore = ";" if testo.count(";") > testo.count(",") else ","
    for riga in csv.reader(io.StringIO(testo), delimiter=separatore):
        foglio.append(riga)
    uscita = io.BytesIO()
    libro.save(uscita)
    return uscita.getvalue()


def _multipart(metadati: dict, dati: bytes, tipo: str) -> tuple[bytes, str]:
    confine = "jack" + base64.b16encode(__import__("os").urandom(8)).decode()
    corpo = (f"--{confine}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(metadati)}\r\n"
             f"--{confine}\r\nContent-Type: {tipo}\r\n\r\n").encode() + dati + f"\r\n--{confine}--".encode()
    return corpo, f"multipart/related; boundary={confine}"


async def documento_crea(stato, argomenti, consenso) -> str:
    voce = _scegli(stato, "file", str(argomenti.get("account") or ""), per_agire=True)[0]
    titolo = " ".join(str(argomenti.get("titolo") or "Documento di Jack").split())[:120]
    testo = str(argomenti.get("testo") or "")
    foglio = argomenti.get("tipo") == "foglio"
    # Anche un file nuovo cambia qualcosa nello spazio della persona: prima il pulsante, come per mail ed eventi.
    if consenso is None or not await consenso(
            {"tipo": "connettore", "azione": "creare un foglio" if foglio else "creare un documento",
             "dove": connettori.etichetta(voce), "icona": connettori.icona(voce["servizio"]),
             "rischio": "normale", "comando": f"{titolo}\n\n{_mostra(testo, 4000)}"}, True):
        return "L'utente NON ha confermato: il documento non e' stato creato. Non riprovare senza chiederglielo."
    if _tipo(voce) == "google":
        destinazione = "application/vnd.google-apps.spreadsheet" if foglio else "application/vnd.google-apps.document"
        for origine in (["text/csv"] if foglio else ["text/markdown", "text/plain"]):
            corpo, tipo = _multipart({"name": titolo, "mimeType": destinazione}, testo.encode(), origine)
            r = await _chiama(stato, voce, "POST", _DRIVE_SU, params={"uploadType": "multipart", "fields": "id,webViewLink"},
                              content=corpo, headers={"Content-Type": tipo})
            if r.status_code < 400:
                break
        f = _controlla(r, voce, "creare il documento")
        return f"Creato in {connettori.etichetta(voce)}: «{titolo}» {f.get('webViewLink', '')}"
    dati = await asyncio.to_thread(_xlsx if foglio else _docx, *((testo,) if foglio else (titolo, testo)))
    nome = re.sub(r'[\\/:*?"<>|#%]', "", titolo) or "Documento"
    percorso = quote(f"Jack/{nome}.{'xlsx' if foglio else 'docx'}")
    r = await _chiama(stato, voce, "PUT", f"{_GRAPH}/drive/root:/{percorso}:/content",
                      params={"@microsoft.graph.conflictBehavior": "rename"}, content=dati,
                      headers={"Content-Type": "application/octet-stream"})
    f = _controlla(r, voce, "creare il documento")
    return f"Creato in {connettori.etichetta(voce)}, cartella Jack: «{f.get('name', nome)}» {f.get('webUrl', '')}"


async def file_cerca(stato, argomenti) -> str:
    voci = _scegli(stato, "file", str(argomenti.get("account") or ""), per_agire=False)
    cerca = str(argomenti.get("cerca") or "").strip()
    lavori = [(_drive_cerca if _tipo(v) == "google" else _onedrive_cerca)(stato, v, cerca) for v in voci]
    return "\n\n".join(await _in_parallelo(lavori, voci))


async def file_leggi(stato, argomenti) -> str:
    voce, fid = _di_id(stato, argomenti.get("id"))
    return await (_drive_leggi if _tipo(voce) == "google" else _onedrive_leggi)(stato, voce, fid)


# ------------------------------------------------------------------ calendario

def _data(testo: str, fine_giornata: bool = False) -> tuple[datetime, bool]:
    """(momento nell'ora dell'utente, solo data?) da «2026-12-20», «2026-12-20T15:30», con o senza fuso."""
    fuso, testo = _FUSO_SUO.get(), str(testo or "").strip().replace(" ", "T")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", testo):
        giorno = datetime.fromisoformat(testo).replace(tzinfo=fuso)
        return (giorno + timedelta(days=1) if fine_giornata else giorno), True
    try:
        momento = datetime.fromisoformat(testo.replace("Z", "+00:00"))
    except ValueError:
        raise ErroreConnettore(f"Data non valida: «{testo}». Usa AAAA-MM-GG oppure AAAA-MM-GGTHH:MM.")
    return (momento.replace(tzinfo=fuso) if momento.tzinfo is None else momento.astimezone(fuso)), False


_GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


def _riga_evento(voce, eid, titolo, inizio: str, fine: str, luogo: str, tutto_giorno: bool) -> str:
    try:
        a = datetime.fromisoformat(inizio.replace("Z", "+00:00"))
        a = a.astimezone(_FUSO_SUO.get()) if a.tzinfo else a
        quando = f"{_GIORNI[a.weekday()]} {a:%d/%m}" + ("" if tutto_giorno else f" {a:%H:%M}")
        if fine and not tutto_giorno:
            b = datetime.fromisoformat(fine.replace("Z", "+00:00"))
            quando += f"–{(b.astimezone(_FUSO_SUO.get()) if b.tzinfo else b):%H:%M}"
    except ValueError:
        quando = inizio
    return f"- [{voce['id']}:{eid}] {quando}{' (tutto il giorno)' if tutto_giorno else ''} · {titolo or '(senza titolo)'}" + (
        f" @ {luogo}" if luogo else "")


# Senza, l'elenco sembrava completo e Jack diceva «sei libero» di un giorno che non aveva letto.
_ALTRI_IMPEGNI = "\n(Ce ne sono altri dopo questi: per vederli chiedi un periodo piu' corto. Non dire che dopo l'ultimo non c'e' niente.)"


async def _google_eventi(stato, voce, da: datetime, a: datetime, cerca: str) -> str:
    parametri = {"timeMin": da.isoformat(), "timeMax": a.isoformat(), "singleEvents": "true", "orderBy": "startTime",
                 "maxResults": 30, "timeZone": _FUSO_SUO.get().key}
    if cerca:
        parametri["q"] = cerca
    r = await _chiama(stato, voce, "GET", _CAL, params=parametri)
    righe, dati = [], _controlla(r, voce, "leggere il calendario")
    for e in dati.get("items") or []:
        inizio, fine = e.get("start") or {}, e.get("end") or {}
        righe.append(_riga_evento(voce, e.get("id"), e.get("summary"), inizio.get("dateTime") or inizio.get("date", ""),
                                  fine.get("dateTime") or "", e.get("location", ""), "date" in inizio))
    return "\n".join(righe) + (_ALTRI_IMPEGNI if dati.get("nextPageToken") else "") or "Nessun impegno in questo periodo."


async def _outlook_eventi(stato, voce, da: datetime, a: datetime, cerca: str) -> str:
    r = await _chiama(stato, voce, "GET", f"{_GRAPH}/calendarView",
                      params={"startDateTime": da.isoformat(), "endDateTime": a.isoformat(), "$top": 50,
                              "$orderby": "start/dateTime", "$select": "id,subject,start,end,location,isAllDay"},
                      headers={"Prefer": f'outlook.timezone="{_FUSO_SUO.get().key}"'})
    righe, dati = [], _controlla(r, voce, "leggere il calendario")
    for e in dati.get("value") or []:
        if cerca and cerca.lower() not in (e.get("subject") or "").lower():
            continue
        righe.append(_riga_evento(voce, e.get("id"), e.get("subject"), (e.get("start") or {}).get("dateTime", ""),
                                  (e.get("end") or {}).get("dateTime", ""),
                                  (e.get("location") or {}).get("displayName", ""), bool(e.get("isAllDay"))))
    return "\n".join(righe) + (_ALTRI_IMPEGNI if dati.get("@odata.nextLink") else "") or "Nessun impegno in questo periodo."


async def calendario_eventi(stato, argomenti) -> str:
    voci = _scegli(stato, "calendario", str(argomenti.get("account") or ""), per_agire=False)
    da = _data(argomenti["da"])[0] if argomenti.get("da") else datetime.now(_FUSO_SUO.get())
    a = _data(argomenti["a"], fine_giornata=True)[0] if argomenti.get("a") else da + timedelta(days=7)
    if a <= da:
        a = da + timedelta(days=1)
    cerca = str(argomenti.get("cerca") or "").strip()
    lavori = [(_google_eventi if _tipo(v) == "google" else _outlook_eventi)(stato, v, da, a, cerca) for v in voci]
    intestazione = f"Dal {da:%d/%m/%Y %H:%M} al {a:%d/%m/%Y %H:%M}\n\n"
    return intestazione + "\n\n".join(await _in_parallelo(lavori, voci))


async def calendario_crea(stato, argomenti, consenso) -> str:
    voce = _scegli(stato, "calendario", str(argomenti.get("account") or ""), per_agire=True)[0]
    titolo = " ".join(str(argomenti.get("titolo") or "").split())[:200] or "Impegno"
    inizio, giornata = _data(argomenti.get("inizio"))
    if argomenti.get("fine"):
        fine, _ = _data(argomenti["fine"], fine_giornata=giornata)
    else:
        fine = inizio + (timedelta(days=1) if giornata else timedelta(hours=1))
    if fine <= inizio:
        fine = inizio + (timedelta(days=1) if giornata else timedelta(hours=1))
    luogo, note = str(argomenti.get("luogo") or ""), str(argomenti.get("note") or "")
    ultimo = fine - timedelta(days=1) if giornata else fine
    giorno = lambda d: f"{_GIORNI[d.weekday()]} {d:%d/%m/%Y}"  # noqa: E731
    if ultimo.date() > inizio.date():  # piu' giorni: nella conferma si legge anche quando finisce
        quando = f"{giorno(inizio)} – {giorno(ultimo)}" if giornata else f"{giorno(inizio)}, {inizio:%H:%M} – {giorno(fine)}, {fine:%H:%M}"
    else:
        quando = giorno(inizio) + ("" if giornata else f", {inizio:%H:%M}–{fine:%H:%M}")
    if not await consenso({"tipo": "connettore", "azione": "aggiungere un evento al calendario",
                           "dove": connettori.etichetta(voce), "icona": connettori.icona(voce["servizio"]),
                           "comando": f"{titolo}\n{quando}" + (f"\n{luogo}" if luogo else "")
                           + (f"\n\n{_mostra(note, 4000)}" if note.strip() else ""), "rischio": "normale"}, True):
        return "L'utente NON ha confermato: l'evento non e' stato aggiunto. Non riprovare senza chiederglielo."
    if _tipo(voce) == "google":
        orario = (lambda d: {"date": d.date().isoformat()}) if giornata else (
            lambda d: {"dateTime": d.isoformat(), "timeZone": _FUSO_SUO.get().key})
        r = await _chiama(stato, voce, "POST", _CAL, json={"summary": titolo, "location": luogo, "description": note,
                                                         "start": orario(inizio), "end": orario(fine)})
        e = _controlla(r, voce, "aggiungere l'evento")
        return f"Evento aggiunto in {connettori.etichetta(voce)}: «{titolo}», {quando}. {e.get('htmlLink', '')}"
    corpo = {"subject": titolo, "body": {"contentType": "Text", "content": note}, "location": {"displayName": luogo},
             "isAllDay": giornata,
             "start": {"dateTime": inizio.strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": _FUSO_SUO.get().key},
             "end": {"dateTime": fine.strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": _FUSO_SUO.get().key}}
    e = _controlla(await _chiama(stato, voce, "POST", f"{_GRAPH}/events", json=corpo), voce, "aggiungere l'evento")
    return f"Evento aggiunto in {connettori.etichetta(voce)}: «{titolo}», {quando}. {e.get('webLink', '')}"


# ------------------------------------------------------------------ musica (Spotify)

_TIPI_SPOTIFY = {"brano": "track", "album": "album", "artista": "artist", "playlist": "playlist"}


def _artisti(x: dict) -> str:
    return ", ".join(a.get("name", "") for a in x.get("artists") or [])


async def _spotify_cerca(stato, voce, cosa: str, tipo: str = "track", quanti: int = 5) -> list[dict]:
    r = await _chiama(stato, voce, "GET", f"{_SPOTIFY}/search", params={"q": cosa, "type": tipo, "limit": quanti})
    return [x for x in (_controlla(r, voce, "cercare").get(tipo + "s") or {}).get("items") or [] if x]


async def _spotify_suona(stato, voce, corpo: dict | None, metodo="PUT", percorso="play") -> str:
    url = f"{_SPOTIFY}/me/player/{percorso}"
    # Senza corpo si manda comunque «Content-Length: 0»: Spotify rifiuta i PUT/POST senza lunghezza.
    contenuto = {"json": corpo} if corpo is not None else {"content": b""}
    r = await _chiama(stato, voce, metodo, url, **contenuto)
    if r.status_code == 404:  # nessun dispositivo attivo: si prova sul primo acceso
        dispositivi = _controlla(await _chiama(stato, voce, "GET", f"{_SPOTIFY}/me/player/devices"), voce,
                                 "trovare i dispositivi").get("devices") or []
        if not dispositivi:
            raise ErroreConnettore("Spotify non e' aperto su nessun dispositivo: di' all'utente di aprire Spotify sul "
                                   "telefono o sul PC e poi riprova.")
        primo = dispositivi[0]
        r = await _chiama(stato, voce, metodo, url, params={"device_id": primo["id"]}, **contenuto)
    if r.status_code == 403:
        raise ErroreConnettore("Spotify non lo permette: per comandare la musica da Jack serve Spotify Premium.")
    _controlla(r, voce, "comandare la musica")
    return ""


async def musica(stato, argomenti, consenso=None) -> str:
    voce = _scegli(stato, "musica", str(argomenti.get("account") or ""), per_agire=True)[0]
    azione = str(argomenti.get("azione") or "in_ascolto")
    cosa = " ".join(str(argomenti.get("cosa") or "").split())
    tipo = _TIPI_SPOTIFY.get(str(argomenti.get("tipo") or "brano"), "track")
    if azione == "in_ascolto":
        r = await _chiama(stato, voce, "GET", f"{_SPOTIFY}/me/player")
        if r.status_code == 204 or not r.content:
            return "In questo momento non sta suonando niente su Spotify."
        j = _controlla(r, voce, "vedere cosa suona")
        item = j.get("item") or {}
        stato_play = "in riproduzione" if j.get("is_playing") else "in pausa"
        dove = (j.get("device") or {}).get("name", "")
        return f"{item.get('name', '?')} di {_artisti(item)} ({stato_play}{' su ' + dove if dove else ''})."
    if azione == "cerca":
        if not cosa:
            return "Dimmi cosa cercare."
        trovati = await _spotify_cerca(stato, voce, cosa, tipo)
        return "\n".join(f"- {x.get('name')}" + (f" · {_artisti(x)}" if x.get("artists") else "") +
                         f" ({x.get('uri')}) {(x.get('external_urls') or {}).get('spotify', '')}" for x in trovati) or "Niente."
    if azione == "riproduci":
        if not cosa:
            await _spotify_suona(stato, voce, None)
            return "Musica ripartita."
        if cosa.startswith("spotify:"):
            uri, nome = cosa, cosa
        else:
            trovati = await _spotify_cerca(stato, voce, cosa, tipo, 1)
            if not trovati:
                return f"Su Spotify non trovo «{cosa}»."
            uri = trovati[0]["uri"]
            nome = trovati[0].get("name", cosa) + (f" di {_artisti(trovati[0])}" if trovati[0].get("artists") else "")
        corpo = {"uris": [uri]} if uri.startswith("spotify:track:") else {"context_uri": uri}
        await _spotify_suona(stato, voce, corpo)
        return f"Sta suonando: {nome}."
    if azione in ("pausa", "riprendi", "avanti", "indietro"):
        metodo, percorso = {"pausa": ("PUT", "pause"), "riprendi": ("PUT", "play"), "avanti": ("POST", "next"),
                            "indietro": ("POST", "previous")}[azione]
        await _spotify_suona(stato, voce, None, metodo, percorso)
        return {"pausa": "In pausa.", "riprendi": "Ripartita.", "avanti": "Brano successivo.", "indietro": "Brano precedente."}[azione]
    if azione == "volume":
        chiesto = argomenti.get("volume")  # 0 = muto: non e' «non detto»
        livello = max(0, min(100, int(50 if chiesto in (None, "") else chiesto)))
        r = await _chiama(stato, voce, "PUT", f"{_SPOTIFY}/me/player/volume", params={"volume_percent": livello},
                          content=b"")
        if r.status_code == 403:
            return "Su questo dispositivo Spotify non permette di cambiare il volume (o serve Premium)."
        _controlla(r, voce, "cambiare il volume")
        return f"Volume al {livello}%."
    if azione == "in_coda":
        trovati = [{"uri": cosa, "name": cosa}] if cosa.startswith("spotify:track:") else await _spotify_cerca(stato, voce, cosa, "track", 1)
        if not trovati:
            return f"Su Spotify non trovo «{cosa}»."
        r = await _chiama(stato, voce, "POST", f"{_SPOTIFY}/me/player/queue", params={"uri": trovati[0]["uri"]},
                          content=b"")
        if r.status_code == 404:
            return "Spotify non e' aperto su nessun dispositivo: apri Spotify e riprova."
        if r.status_code == 403:
            return "Per mettere brani in coda da Jack serve Spotify Premium."
        _controlla(r, voce, "mettere in coda")
        return f"In coda: {trovati[0].get('name')}."
    if azione == "le_mie_playlist":
        j = _controlla(await _chiama(stato, voce, "GET", f"{_SPOTIFY}/me/playlists", params={"limit": 30}), voce,
                       "leggere le playlist")
        return "\n".join(f"- {p.get('name')} ({(p.get('tracks') or {}).get('total', '?')} brani, {p.get('uri')})"
                         for p in j.get("items") or [] if p) or "Nessuna playlist."
    if azione == "crea_playlist":
        nome = " ".join(str(argomenti.get("nome") or cosa or "Playlist di Jack").split())[:100]
        richiesti = [r.strip(" -•*0123456789.").strip() for r in re.split(r"[\n;]", str(argomenti.get("brani") or "")) if r.strip()]
        richiesti = richiesti[:50]
        # Una playlist nuova nel profilo della persona: prima il pulsante di conferma.
        if consenso is None or not await consenso(
                {"tipo": "connettore", "azione": "creare una playlist", "dove": connettori.etichetta(voce),
                 "icona": connettori.icona(voce["servizio"]), "rischio": "normale",
                 "comando": nome + ("\n\n" + "\n".join(richiesti) if richiesti else "")}, True):
            return "L'utente NON ha confermato: la playlist non e' stata creata. Non riprovare senza chiederglielo."
        trovati = await asyncio.gather(*(_spotify_cerca(stato, voce, b, "track", 1) for b in richiesti))
        uris = [t[0]["uri"] for t in trovati if t]
        mancanti = [b for b, t in zip(richiesti, trovati) if not t]
        io_ = _controlla(await _chiama(stato, voce, "GET", f"{_SPOTIFY}/me"), voce, "leggere il profilo")
        lista = _controlla(await _chiama(stato, voce, "POST", f"{_SPOTIFY}/users/{io_['id']}/playlists",
                                         json={"name": nome, "public": False, "description": "Creata da Jack"}),
                           voce, "creare la playlist")
        if uris:
            _controlla(await _chiama(stato, voce, "POST", f"{_SPOTIFY}/playlists/{lista['id']}/tracks", json={"uris": uris}),
                       voce, "aggiungere i brani")
        link = (lista.get("external_urls") or {}).get("spotify", "")
        return (f"Playlist «{nome}» creata con {len(uris)} brani: {link}" +
                (f"\nNon trovati: {', '.join(mancanti)}" if mancanti else ""))
    return "Azione non riconosciuta."


# ------------------------------------------------------------------ connettori MCP

def _connettore(stato: dict, chi: str) -> dict:
    chi = str(chi or "").strip()
    voci = [v for v in connettori.collegati(stato["username"])
            if connettori.CATALOGO.get(v["servizio"], {"tipo": "mcp"})["tipo"] == "mcp"]
    for v in voci:
        if v["id"] == chi:
            return v
    servizio = next((s for s, info in connettori.CATALOGO.items() if chi.lower() in (s, info["nome"].lower())), "")
    adatti = [v for v in voci if (servizio and v["servizio"] == servizio) or chi.lower() in connettori.etichetta(v).lower()]
    if len(adatti) == 1:
        return adatti[0]
    if not adatti:
        raise ErroreConnettore("Connettore non trovato. Quelli collegati: " +
                               ("; ".join(f"{connettori.etichetta(v)} = «{v['id']}»" for v in voci) or "nessuno"))
    raise ErroreConnettore("Ce n'e' piu' d'uno: usa l'id. " + "; ".join(f"{connettori.etichetta(v)} = «{v['id']}»" for v in adatti))


def _url_mcp(voce: dict) -> str:
    return voce.get("url") or connettori.CATALOGO.get(voce["servizio"], {}).get("url", "")


async def _mcp(stato: dict, voce: dict, funzione, *argomenti):
    """Chiama il server MCP; se il gettone e' scaduto lo rinnova e riprova una volta."""
    for tentativo in range(2):
        gettone = await connettori.gettone(stato["username"], voce, forza=bool(tentativo))
        try:
            return await funzione(_url_mcp(voce), gettone, voce["id"], *argomenti)
        except mcp_client.NonAutorizzato:
            mcp_client.dimentica(voce["id"])
            if tentativo:
                raise ErroreConnettore(f"{connettori.etichetta(voce)} non da' piu' l'accesso: va ricollegato in "
                                       "Impostazioni > Connettori.")
        except mcp_client.ErroreMCP as exc:
            raise ErroreConnettore(f"{connettori.etichetta(voce)}: {exc}") from exc


def _schema_corto(schema: dict) -> str:
    prop = (schema or {}).get("properties") or {}
    richiesti = set((schema or {}).get("required") or [])
    pezzi = []
    for nome, p in list(prop.items())[:15]:
        tipo = p.get("type", "") if isinstance(p, dict) else ""
        descr = (p.get("description", "") if isinstance(p, dict) else "")[:80]
        pezzi.append(f"{nome}{'*' if nome in richiesti else ''} ({tipo}){': ' + descr if descr else ''}")
    return "; ".join(pezzi) or "nessuno"


_TETTO_STRUMENTI = 7000   # caratteri: oltre, solo i nomi. Un elenco enorme non entra nelle AI gratuite e la domanda restava in coda (HubSpot, 25/12/2026)


def _riga_strumento(t: dict) -> str:
    return f"- {t['name']}: {(t.get('description') or '').strip()[:220]}\n  parametri (* = obbligatorio): {_schema_corto(t.get('inputSchema'))}"


def _simili(elenco: list[dict], nome: str) -> list[dict]:
    """Gli strumenti che somigliano di piu' a un nome sbagliato."""
    parole = {p[:6] for p in re.split(r"[^a-z0-9]+", nome.lower()) if len(p) > 2}
    punti = [(len(parole & {p[:6] for p in re.split(r"[^a-z0-9]+", t["name"].lower())}), t) for t in elenco]
    return [t for n, t in sorted(punti, key=lambda x: -x[0])[:3] if n]


async def connettore_strumenti(stato, argomenti) -> str:
    voce = _connettore(stato, argomenti.get("connettore"))
    elenco = await _mcp(stato, voce, mcp_client.strumenti)
    cerca = str(argomenti.get("cerca") or "").strip().lower()
    scelti = [t for t in elenco if cerca in (t["name"] + " " + (t.get("description") or "")).lower()] or elenco
    righe, spazio = [], _TETTO_STRUMENTI
    for t in scelti[:40]:
        riga = _riga_strumento(t)
        if righe and len(riga) > spazio:
            break
        righe.append(riga)
        spazio -= len(riga)
    if altri := scelti[len(righe):]:
        righe.append("Altri (per i parametri richiama con `cerca`): " + ", ".join(t["name"] for t in altri))
    return f"Strumenti di {connettori.etichetta(voce)}:\n" + ("\n".join(righe) or "nessuno")


async def connettore_usa(stato, argomenti, consenso) -> str:
    voce = _connettore(stato, argomenti.get("connettore"))
    nome = str(argomenti.get("strumento") or "").strip()
    dati = argomenti.get("argomenti") or {}
    if isinstance(dati, str):
        try:
            dati = json.loads(dati) if dati.strip() else {}
        except ValueError:
            return "argomenti deve essere un oggetto JSON."
    elenco = await _mcp(stato, voce, mcp_client.strumenti)
    strumento = next((t for t in elenco if t["name"] == nome), None)
    if not strumento:
        simili = _simili(elenco, nome)
        return (f"{connettori.etichetta(voce)} non ha lo strumento «{nome}». Disponibili: " + ", ".join(t["name"] for t in elenco[:150])
                + ("\nI piu' vicini:\n" + "\n".join(map(_riga_strumento, simili)) if simili else ""))
    # «Sola lettura» lo dichiara il servizio stesso: ci si fida solo di quelli del catalogo di Jack. Per un server
    # aggiunto a mano dall'utente il pulsante compare sempre (puo' scegliere «Sempre in questa chat»).
    del_catalogo = voce["servizio"] != connettori.PERSONALIZZATO and voce["servizio"] in connettori.CATALOGO
    guarda = del_catalogo and mcp_client.solo_lettura(strumento)
    if not guarda:
        pericoloso = mcp_client.distruttivo(strumento)
        soldi = bool(connettori.CATALOGO.get(voce["servizio"], {}).get("soldi"))  # conti e pagamenti: mai «Sempre»
        # Quello che non si vede si scrive col suo codice, e «Sempre» non vale per cio' che arriva ad altre persone.
        visto = _INVISIBILI.sub(lambda m: f"\\u{ord(m.group()):04x}", json.dumps(dati, ensure_ascii=False, indent=1))
        if not await consenso({"tipo": "connettore", "azione": f"usare «{nome}»", "dove": connettori.etichetta(voce), "icona": connettori.icona(voce["servizio"]),
                               "comando": _mostra(visto),
                               "rischio": "pericoloso" if pericoloso else "normale"},
                              not pericoloso and not mcp_client.verso_altri(strumento) and not soldi):
            return "L'utente NON ha dato il permesso: non e' stato fatto. Non riprovare senza chiederglielo."
    come = f"\nParametri di {nome} (* = obbligatorio): {_schema_corto(strumento.get('inputSchema'))}"   # cosi' l'AI si corregge subito, senza un altro giro
    try:
        esito = await _mcp(stato, voce, mcp_client.usa, nome, dati)
    except ErroreConnettore as exc:
        if "Il servizio dice:" in str(exc):
            raise ErroreConnettore(str(exc) + come) from exc
        raise
    if not esito.startswith("ERRORE dallo strumento"):
        stato["connettore_guardato" if guarda else "connettore_cambiato"] = True   # verita.py: chi ha solo letto non ha «fatto» niente
    return esito + come if esito.startswith("ERRORE dallo strumento") else esito


# ------------------------------------------------------------------ cose da fare (Google Attività, Microsoft To Do)

def _scadenza(testo: str) -> str:
    """«2026-12-20T00:00:00.000Z» -> «20/12/2026»."""
    try:
        return datetime.fromisoformat(str(testo)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return ""


async def _liste(stato, voce) -> list[dict]:
    """[{id, nome, principale}] delle liste di un account."""
    if _tipo(voce) == "google":
        r = await _chiama(stato, voce, "GET", f"{_TASKS}/users/@me/lists", params={"maxResults": 100})
        liste = _controlla(r, voce, "leggere le liste").get("items") or []
        return [{"id": x["id"], "nome": x.get("title") or "Le mie attività", "principale": i == 0} for i, x in enumerate(liste)]
    r = await _chiama(stato, voce, "GET", f"{_GRAPH}/todo/lists")
    liste = _controlla(r, voce, "leggere le liste").get("value") or []
    return [{"id": x["id"], "nome": x.get("displayName") or "Attività",
             "principale": x.get("wellknownListName") == "defaultList"} for x in liste]


def _lista(liste: list[dict], nome: str) -> list[dict]:
    nome = (nome or "").strip().lower()
    if not nome:
        return liste
    scelte = [x for x in liste if nome == x["nome"].lower()] or [x for x in liste if nome in x["nome"].lower()]
    if not scelte:
        raise ErroreConnettore(f"Non c'e' una lista «{nome}». Liste: " + ", ".join(x["nome"] for x in liste))
    return scelte


async def _attivita_lista(stato, voce, lista: dict, cerca: str, con_fatte: bool) -> list[str]:
    if _tipo(voce) == "google":
        r = await _chiama(stato, voce, "GET", f"{_TASKS}/lists/{quote(lista['id'], safe='')}/tasks",
                          params={"maxResults": 100, "showCompleted": str(con_fatte).lower(),
                                  "showHidden": str(con_fatte).lower()})
        voci = [(x["id"], x.get("title") or "", x.get("status") == "completed", x.get("due", ""), x.get("notes", ""))
                for x in _controlla(r, voce, "leggere le cose da fare").get("items") or []]
    else:
        parametri = {"$top": 100} if con_fatte else {"$top": 100, "$filter": "status ne 'completed'"}
        r = await _chiama(stato, voce, "GET", f"{_GRAPH}/todo/lists/{quote(lista['id'], safe='')}/tasks", params=parametri)
        voci = [(x["id"], x.get("title") or "", x.get("status") == "completed",
                 (x.get("dueDateTime") or {}).get("dateTime", ""), (x.get("body") or {}).get("content", ""))
                for x in _controlla(r, voce, "leggere le cose da fare").get("value") or []]
    righe = []
    for tid, titolo, fatta, scade, note in voci:
        if not titolo.strip() or (cerca and cerca not in (titolo + " " + note).lower()):
            continue
        riga = f"- [{'x' if fatta else ' '}] {titolo}"
        if scade and _scadenza(scade):
            riga += f" (scade {_scadenza(scade)})"
        if note.strip():
            riga += " — " + " ".join(note.split())[:120]
        righe.append(riga + f" · id {voce['id']}:{lista['id']}|{tid}")
    return righe


async def _attivita_account(stato, voce, nome_lista: str, cerca: str, con_fatte: bool) -> str:
    liste = _lista(await _liste(stato, voce), nome_lista)[:12]
    blocchi = await asyncio.gather(*(_attivita_lista(stato, voce, x, cerca, con_fatte) for x in liste))
    testo = [f"### {x['nome']}\n" + ("\n".join(b) or "(niente)") for x, b in zip(liste, blocchi) if b or not cerca]
    return "\n\n".join(testo) or "Niente da fare qui."


async def attivita_elenco(stato, argomenti) -> str:
    voci = _scegli(stato, "attivita", str(argomenti.get("account") or ""), per_agire=False)
    cerca = str(argomenti.get("cerca") or "").strip().lower()
    lavori = [_attivita_account(stato, v, str(argomenti.get("lista") or ""), cerca, bool(argomenti.get("con_fatte")))
              for v in voci]
    return "\n\n".join(await _in_parallelo(lavori, voci))


async def attivita_aggiungi(stato, argomenti, consenso) -> str:
    voce = _scegli(stato, "attivita", str(argomenti.get("account") or ""), per_agire=True)[0]
    titolo = " ".join(str(argomenti.get("titolo") or "").split())[:250]
    if not titolo:
        return "Manca cosa c'e' da fare."
    note = str(argomenti.get("note") or "")[:4000]
    liste = await _liste(stato, voce)
    if not liste:
        raise ErroreConnettore(f"{connettori.etichetta(voce)} non ha nessuna lista.")
    lista = _lista(liste, str(argomenti.get("lista") or ""))[0] if argomenti.get("lista") else \
        next((x for x in liste if x["principale"]), liste[0])
    giorno = _data(str(argomenti["scadenza"]))[0].date() if argomenti.get("scadenza") else None
    if not await consenso({"tipo": "connettore", "azione": "aggiungere una cosa da fare", "dove": connettori.etichetta(voce),
                           "icona": connettori.icona(voce["servizio"]), "rischio": "normale",
                           "comando": titolo + (f"\nentro {_GIORNI[giorno.weekday()]} {giorno:%d/%m/%Y}" if giorno else "")
                           + f"\nlista: {lista['nome']}" + (f"\n\n{note.strip()}" if note.strip() else "")}, True):
        return "L'utente NON ha confermato: non e' stata aggiunta. Non riprovare senza chiederglielo."
    if _tipo(voce) == "google":
        corpo = {"title": titolo, "notes": note}
        if giorno:
            corpo["due"] = f"{giorno.isoformat()}T00:00:00.000Z"
        r = await _chiama(stato, voce, "POST", f"{_TASKS}/lists/{quote(lista['id'], safe='')}/tasks", json=corpo)
    else:
        corpo = {"title": titolo, "body": {"content": note, "contentType": "text"}}
        if giorno:
            corpo["dueDateTime"] = {"dateTime": f"{giorno.isoformat()}T00:00:00", "timeZone": _FUSO_SUO.get().key}
        r = await _chiama(stato, voce, "POST", f"{_GRAPH}/todo/lists/{quote(lista['id'], safe='')}/tasks", json=corpo)
    _controlla(r, voce, "aggiungere la cosa da fare")
    return f"Aggiunta in {connettori.etichetta(voce)}, lista «{lista['nome']}»: «{titolo}»."


async def attivita_fatta(stato, argomenti, consenso) -> str:
    voce, interno = _di_id(stato, str(argomenti.get("id") or ""))
    lid, _, tid = interno.partition("|")
    if not tid:
        raise ErroreConnettore("Id non valido: usa quello dato da attivita_elenco.")
    if _tipo(voce) == "google":
        url = f"{_TASKS}/lists/{quote(lid, safe='')}/tasks/{quote(tid, safe='')}"
    else:
        url = f"{_GRAPH}/todo/lists/{quote(lid, safe='')}/tasks/{quote(tid, safe='')}"
    titolo = _controlla(await _chiama(stato, voce, "GET", url), voce, "leggere la cosa da fare").get("title") or "?"
    if not await consenso({"tipo": "connettore", "azione": "spuntare una cosa da fare", "dove": connettori.etichetta(voce),
                           "icona": connettori.icona(voce["servizio"]), "comando": f"✓ {titolo}", "rischio": "normale"},
                          True):
        return "L'utente NON ha confermato: non e' stata spuntata."
    _controlla(await _chiama(stato, voce, "PATCH", url, json={"status": "completed"}), voce, "spuntarla")
    return f"Fatto: «{titolo}» spuntata in {connettori.etichetta(voce)}."


# ------------------------------------------------------------------ contatti

_CALDI: set[str] = set()  # account Google gia' «scaldati» (la ricerca nei contatti lo chiede una volta)


def _riga_contatto(nome: str, email: list[str], telefoni: list[str], azienda: str = "") -> str:
    pezzi = [nome or "(senza nome)"]
    if azienda:
        pezzi[0] += f" ({azienda})"
    if email:
        pezzi.append(", ".join(email[:3]))
    if telefoni:
        pezzi.append("tel " + ", ".join(telefoni[:3]))
    return "- " + " · ".join(pezzi)


async def _google_contatti(stato, voce, cerca: str) -> str:
    maschera = "names,emailAddresses,phoneNumbers,organizations"
    if voce["id"] not in _CALDI:
        await _chiama(stato, voce, "GET", f"{_PEOPLE}/people:searchContacts", params={"query": "", "readMask": maschera})
        _CALDI.add(voce["id"])
    salvati, altri = await asyncio.gather(
        _chiama(stato, voce, "GET", f"{_PEOPLE}/people:searchContacts",
                params={"query": cerca, "readMask": maschera, "pageSize": 15}),
        _chiama(stato, voce, "GET", f"{_PEOPLE}/otherContacts:search",
                params={"query": cerca, "readMask": "names,emailAddresses,phoneNumbers", "pageSize": 10}))
    righe, visti = [], set()
    for r in (salvati, altri):
        if r.status_code == 403 and r is altri:
            continue  # «altri contatti» non permessi: bastano quelli salvati
        for x in _controlla(r, voce, "cercare nei contatti").get("results") or []:
            p = x.get("person") or {}
            nome = ((p.get("names") or [{}])[0]).get("displayName", "")
            email = [e.get("value", "") for e in p.get("emailAddresses") or [] if e.get("value")]
            tel = [e.get("value", "") for e in p.get("phoneNumbers") or [] if e.get("value")]
            chiave = (nome, tuple(email))
            if chiave in visti or not (email or tel):
                continue
            visti.add(chiave)
            righe.append(_riga_contatto(nome, email, tel, ((p.get("organizations") or [{}])[0]).get("name", "")))
    return "\n".join(righe[:20]) or "Nessun contatto trovato."


async def _outlook_contatti(stato, voce, cerca: str) -> str:
    r = await _chiama(stato, voce, "GET", f"{_GRAPH}/contacts",
                      params={"$top": 500, "$select": "displayName,emailAddresses,mobilePhone,businessPhones,homePhones,"
                                                      "companyName"})
    righe = []
    for c in _controlla(r, voce, "cercare nei contatti").get("value") or []:
        email = [e.get("address", "") for e in c.get("emailAddresses") or [] if e.get("address")]
        tel = [x for x in [c.get("mobilePhone"), *(c.get("businessPhones") or []), *(c.get("homePhones") or [])] if x]
        if cerca not in " ".join([c.get("displayName") or "", *email, *tel, c.get("companyName") or ""]).lower():
            continue
        righe.append(_riga_contatto(c.get("displayName") or "", email, tel, c.get("companyName") or ""))
    return "\n".join(righe[:20]) or "Nessun contatto trovato."


async def contatti_cerca(stato, argomenti) -> str:
    voci = _scegli(stato, "contatti", str(argomenti.get("account") or ""), per_agire=False)
    cerca = " ".join(str(argomenti.get("cerca") or "").split())[:80]
    if not cerca:
        return "Dimmi chi cercare (nome, email o numero)."
    lavori = [(_google_contatti if _tipo(v) == "google" else _outlook_contatti)(stato, v, cerca if _tipo(v) == "google"
                                                                                 else cerca.lower()) for v in voci]
    return "\n\n".join(await _in_parallelo(lavori, voci))


# ------------------------------------------------------------------ YouTube

def _video(id_: str) -> str:
    return f"https://www.youtube.com/watch?v={id_}"


async def _youtube_account(stato, voce, azione: str, cosa: str, interno: str) -> str:
    if azione == "le_mie_playlist":
        r = await _chiama(stato, voce, "GET", f"{_YT}/playlists",
                          params={"part": "snippet,contentDetails", "mine": "true", "maxResults": 25})
        return "\n".join(f"- {x['snippet'].get('title')} ({x.get('contentDetails', {}).get('itemCount', '?')} video) · "
                         f"id {voce['id']}:{x['id']} · https://www.youtube.com/playlist?list={x['id']}"
                         for x in _controlla(r, voce, "leggere le playlist").get("items") or []) or "Nessuna playlist."
    if azione == "playlist":
        r = await _chiama(stato, voce, "GET", f"{_YT}/playlistItems",
                          params={"part": "snippet", "playlistId": interno, "maxResults": 30})
        return "\n".join(f"- {x['snippet'].get('title')} — {x['snippet'].get('videoOwnerChannelTitle', '')} "
                         f"{_video(x['snippet'].get('resourceId', {}).get('videoId', ''))}"
                         for x in _controlla(r, voce, "leggere la playlist").get("items") or []) or "Playlist vuota."
    if azione == "piaciuti":
        r = await _chiama(stato, voce, "GET", f"{_YT}/videos", params={"part": "snippet", "myRating": "like", "maxResults": 15})
        return "\n".join(f"- {x['snippet'].get('title')} — {x['snippet'].get('channelTitle', '')} {_video(x['id'])}"
                         for x in _controlla(r, voce, "leggere i video piaciuti").get("items") or []) or "Nessun video."
    if azione == "iscrizioni":
        r = await _chiama(stato, voce, "GET", f"{_YT}/subscriptions",
                          params={"part": "snippet", "mine": "true", "maxResults": 50, "order": "alphabetical"})
        return "\n".join(f"- {x['snippet'].get('title')} https://www.youtube.com/channel/"
                         f"{x['snippet'].get('resourceId', {}).get('channelId', '')}"
                         for x in _controlla(r, voce, "leggere le iscrizioni").get("items") or []) or "Nessuna iscrizione."
    r = await _chiama(stato, voce, "GET", f"{_YT}/search",
                      params={"part": "snippet", "q": cosa, "type": "video", "maxResults": 8, "relevanceLanguage": "it",
                              "regionCode": "IT", "safeSearch": "moderate"})
    righe = []
    for x in _controlla(r, voce, "cercare su YouTube").get("items") or []:
        s = x.get("snippet") or {}
        righe.append(f"- {s.get('title')} — {s.get('channelTitle', '')} ({_scadenza(s.get('publishedAt', ''))}) "
                     f"{_video((x.get('id') or {}).get('videoId', ''))}")
    return "\n".join(righe) or "Nessun video trovato."


async def youtube(stato, argomenti) -> str:
    azione = str(argomenti.get("azione") or "cerca")
    cosa = " ".join(str(argomenti.get("cosa") or "").split())[:150]
    if azione == "cerca" and not cosa:
        return "Dimmi cosa cercare."
    if azione == "playlist":
        voce, interno = _di_id(stato, str(argomenti.get("id") or ""))
        return await _youtube_account(stato, voce, azione, cosa, interno)
    voci = _scegli(stato, "video", str(argomenti.get("account") or ""), per_agire=False)
    if azione == "cerca":
        return await _youtube_account(stato, voci[0], azione, cosa, "")
    return "\n\n".join(await _in_parallelo([_youtube_account(stato, v, azione, cosa, "") for v in voci], voci))


# ------------------------------------------------------------------ appunti (OneNote)

async def _note_account(stato, voce, cerca: str) -> str:
    r = await _chiama(stato, voce, "GET", f"{_GRAPH}/onenote/pages",
                      params={"$top": 100 if cerca else 15, "$select": "id,title,lastModifiedDateTime",
                              "$orderby": "lastModifiedDateTime desc"})
    righe = []
    for x in _controlla(r, voce, "leggere gli appunti").get("value") or []:
        titolo = x.get("title") or "(senza titolo)"
        if cerca and cerca not in titolo.lower():
            continue
        righe.append(f"- {titolo} (modificata {_scadenza(x.get('lastModifiedDateTime', ''))}) · id {voce['id']}:{x['id']}")
    return "\n".join(righe[:20]) or "Nessuna pagina trovata."


async def note_cerca(stato, argomenti) -> str:
    voci = _scegli(stato, "note", str(argomenti.get("account") or ""), per_agire=False)
    cerca = str(argomenti.get("cerca") or "").strip().lower()
    return "\n\n".join(await _in_parallelo([_note_account(stato, v, cerca) for v in voci], voci))


async def note_leggi(stato, argomenti) -> str:
    voce, pid = _di_id(stato, str(argomenti.get("id") or ""))
    r = await _chiama(stato, voce, "GET", f"{_GRAPH}/onenote/pages/{quote(pid, safe='')}/content")
    if r.status_code >= 400:
        _controlla(r, voce, "leggere la pagina")
    return _taglia(await asyncio.to_thread(_testo_html, r.text))


async def note_crea(stato, argomenti, consenso) -> str:
    voce = _scegli(stato, "note", str(argomenti.get("account") or ""), per_agire=True)[0]
    titolo = " ".join(str(argomenti.get("titolo") or "").split())[:200] or "Appunti"
    testo = str(argomenti.get("testo") or "")[:20000]
    if not await consenso({"tipo": "connettore", "azione": "scrivere una pagina", "dove": connettori.etichetta(voce),
                           "icona": connettori.icona(voce["servizio"]), "rischio": "normale",
                           "comando": f"{titolo}\n\n{_mostra(testo, 4000)}"}, True):
        return "L'utente NON ha confermato: la pagina non e' stata scritta."
    corpo = "".join(f"<p>{escape(riga)}</p>" if riga.strip() else "<br/>" for riga in testo.splitlines())
    html = (f"<!DOCTYPE html><html><head><title>{escape(titolo)}</title>"
            f"<meta name=\"created\" content=\"{datetime.now(FUSO).isoformat(timespec='seconds')}\"/></head>"
            f"<body>{corpo}</body></html>")
    r = await _chiama(stato, voce, "POST", f"{_GRAPH}/onenote/pages", content=html.encode("utf-8"),
                      headers={"Content-Type": "text/html"})
    p = _controlla(r, voce, "scrivere la pagina")
    link = ((p.get("links") or {}).get("oneNoteWebUrl") or {}).get("href", "")
    return f"Pagina «{titolo}» scritta in {connettori.etichetta(voce)}. {link}".strip()


# ------------------------------------------------------------------ smistamento

async def esegui(stato: dict, nome: str, argomenti: dict, consenso) -> str:
    """consenso(dettagli, sempre_permesso) -> bool: mostra in chat il pulsante e aspetta la scelta."""
    prima = _FUSO_SUO.set(await asyncio.to_thread(fuso_di, stato.get("username") or ""))
    try:
        with argini.scaricando():
            return await _esegui(stato, nome, argomenti, consenso)
    finally:
        _FUSO_SUO.reset(prima)


async def _esegui(stato: dict, nome: str, argomenti: dict, consenso) -> str:
    try:
        if nome == "posta_cerca":
            return await posta_cerca(stato, argomenti)
        if nome == "posta_leggi":
            return await posta_leggi(stato, argomenti)
        if nome == "posta_scrivi":
            return await posta_scrivi(stato, argomenti, consenso)
        if nome == "posta_a_tanti":
            return await posta_a_tanti(stato, argomenti, consenso)
        if nome == "file_cerca":
            return await file_cerca(stato, argomenti)
        if nome == "file_leggi":
            return await file_leggi(stato, argomenti)
        if nome == "documento_crea":
            return await documento_crea(stato, argomenti, consenso)
        if nome == "calendario_eventi":
            return await calendario_eventi(stato, argomenti)
        if nome == "calendario_crea":
            return await calendario_crea(stato, argomenti, consenso)
        if nome == "musica":
            return await musica(stato, argomenti, consenso)
        if nome == "attivita_elenco":
            return await attivita_elenco(stato, argomenti)
        if nome == "attivita_aggiungi":
            return await attivita_aggiungi(stato, argomenti, consenso)
        if nome == "attivita_fatta":
            return await attivita_fatta(stato, argomenti, consenso)
        if nome == "contatti_cerca":
            return await contatti_cerca(stato, argomenti)
        if nome == "youtube":
            return await youtube(stato, argomenti)
        if nome == "note_cerca":
            return await note_cerca(stato, argomenti)
        if nome == "note_leggi":
            return await note_leggi(stato, argomenti)
        if nome == "note_crea":
            return await note_crea(stato, argomenti, consenso)
        if nome == "connettore_strumenti":
            return await connettore_strumenti(stato, argomenti)
        if nome == "connettore_usa":
            return await connettore_usa(stato, argomenti, consenso)
    except ErroreConnettore as exc:
        # «Errore: …» in testa: prima «Gmail ha dato un errore (500)…» contava come riuscito e copriva «ho mandato la
        # mail» (21/12/2026).
        return f"Errore: {exc}"
    except attachments.AttachmentError as exc:  # un file che non si riesce a leggere non fa cadere lo strumento
        return f"Non sono riuscito a leggere il file: {exc}."
    except (ValueError, TypeError, KeyError) as exc:
        return f"Parametri non validi ({type(exc).__name__}): ricontrolla e riprova."
    return "Strumento non disponibile."
