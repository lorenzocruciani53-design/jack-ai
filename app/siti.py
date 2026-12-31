"""Il motore che disegna i siti di Jack (23/12/2026): dai contenuti (un dizionario scritto dall'AI) alla pagina.

L'AI scrive solo i testi e sceglie; il disegno e' nostro (static/siti.css): cosi' ogni bozza e' bella, si legge sul telefono e
funziona sempre, e costa pochissimo. Tutto il testo passa da html.escape: nella pagina non entra mai codice scritto da altri.

contenuti = {tipo, lingua, titolo, nome, motto, icona, colore, stili: [3], grande, sezioni: [{t, titolo, ...}], dati: {...}, esempi}
Le parole fisse della pagina («Nome», «Prenota», «Come arrivare») stanno in PAROLE; per le altre lingue le traduce l'AI in «parole».
Le sezioni (t): elenco (menu, listino), carte (servizi, idee), testo, orari, programma, domande, modulo, dove, conto, schermo.
«dati» sono le cose vere che sa solo l'utente (indirizzo, telefono, email, orari): finche' mancano, nella bozza si vede il posto
vuoto col suo nome, e nella pagina pubblica non si vede niente. Mai un indirizzo o un numero inventato.
"""
from __future__ import annotations

import html
import re
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

TIPI = ("sito", "pagina", "app")
# Gli stili: (nome che legge l'utente, a chi sta bene, caratteri). Il disegno e' in static/siti.css, uno per stile.
STILI = {
    "tovaglia": ("Tovaglia", "trattorie, pizzerie, sagre, cucina di casa", "abril-fatface:400"),
    "lavagna": ("Lavagna", "bar, osterie, botteghe, corsi, scuola", "amatic-sc:700"),
    "limoni": ("Limoni", "negozi, cibo fresco, estate, idee giovani", "bricolage-grotesque:400,800"),
    "vetrina": ("Vetrina", "eleganza: moda, gioielli, matrimoni, ristoranti fini", "playfair-display:500,600i"),
    "notte": ("Notte", "musica, locali, tecnologia, videogiochi, eventi di sera", "syne:800"),
    "campo": ("Campo", "sport, tornei, palestre, gare", "anton:400"),
    "bosco": ("Bosco", "natura, benessere, agriturismi, fatto a mano", "fraunces:600"),
    "quaderno": ("Quaderno", "bambini, scuola, ripetizioni, progetti personali", "caveat:700"),
    "mare": ("Mare", "vacanze, case in affitto, viaggi, barche", "josefin-sans:300,600"),
    "poster": ("Poster", "creativi, artisti, eventi, portfolio", "archivo-black:400"),
    "studio": ("Studio", "professionisti, aziende, medici, servizi", ""),
    "festa": ("Festa", "compleanni, inviti, feste, giochi", "fredoka:500,600"),
}
CARATTERI = "https://fonts.bunny.net/css?family={}&display=swap"  # stessi caratteri di Google, senza tracciare chi visita

# Le icone: tratti semplici su 24x24, colorate dallo stile.
ICONE = {
    "posate": "M7 3v7a2 2 0 0 0 4 0V3M9 12v9M17 3c-2 1.500-3 4-3 7 0 1.500 1 2.500 3 2.500V21",
    "piatto": "M3 11h18a9 9 0 0 1-6 8.500V21H9v-1.500A9 9 0 0 1 3 11zM8 7.500c0-1.500 1.500-1.500 1.500-3M12 7.500c0-1.500 1.500-1.500 1.500-3M16 7.500c0-1.500 1.500-1.500 1.500-3",
    "pizza": "M12 21 3.500 6.500C8.500 3.200 15.500 3.200 20.500 6.500L12 21zM9 9.500h.01M14.500 9h.01M12 13.500h.01",
    "caffe": "M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9zM17 10.500h1.500a2.500 2.500 0 0 1 0 5H17M8 6c0-1.200 1-1.200 1-2.500M12 6c0-1.200 1-1.200 1-2.500",
    "vino": "M7 3h10l-.7 6a4.400 4.400 0 0 1-8.600 0L7 3zM12 13v7M8.500 20.500h7",
    "torta": "M4 20h16v-7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7zM4 15.500c1.300 1.200 2.700 1.200 4 0s2.700-1.200 4 0 2.700 1.200 4 0 2.700-1.200 4 0M12 11V8M12 5.500c-1-1 0-2 0-2.500 0 .5 1 1.500 0 2.500z",
    "gelato": "M8 11 12 21l4-10M7 11h10a4 4 0 0 0-2-6.800 3.500 3.500 0 0 0-6 0A4 4 0 0 0 7 11z",
    "frutta": "M12 8c-2-2-7-1.500-7 4 0 4.500 3 9 5 9 .8 0 1.200-.5 2-.5s1.200.5 2 .5c2 0 5-4.500 5-9 0-5.500-5-6-7-4zM12 8c0-2 1-4 3-5",
    "pane": "M5 11a3.500 3.500 0 0 1 1-6.500h12a3.500 3.500 0 0 1 1 6.500v8a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-8zM9 9l1.500 3M13.500 9l1.500 3",
    "forbici": "M6.500 9.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5zM6.500 19.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5zM8.600 8.400 20 17M8.600 15.600 20 7",
    "pallone": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 8l3.800 2.800-1.500 4.400H9.700l-1.500-4.400L12 8zM12 8V3.200M15.800 10.800l4.700-1.500M14.300 15.200l2.800 3.900M9.700 15.200l-2.800 3.900M8.200 10.800 3.500 9.300",
    "trofeo": "M8 4h8v6a4 4 0 0 1-8 0V4zM8 5.500H4.500c0 3 1.200 4.800 3.700 5M16 5.500h3.500c0 3-1.200 4.800-3.700 5M12 14v4M10 18h4M8.500 20.500h7",
    "palestra": "M7 8v8M4 10v4M17 8v8M20 10v4M7 12h10",
    "bici": "M6 18a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM18 18a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM6 14.500 9.500 8h5L18 14.500M9.500 8l3.500 6.500H6M14.500 8 14 5.500h2",
    "musica": "M9 18V6l11-2v12M9 18a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0zM20 16a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0z",
    "microfono": "M12 15a3.500 3.500 0 0 0 3.500-3.500v-5a3.500 3.500 0 0 0-7 0v5A3.500 3.500 0 0 0 12 15zM5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3M8.500 21h7",
    "foto": "M4 8h3.500L9 5.500h6L16.500 8H20a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1zM12 16.500a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7z",
    "libro": "M12 6.500C10 5 7 4.500 3.500 4.500V18c3.500 0 6.500.5 8.500 2 2-1.500 5-2 8.500-2V4.500C17 4.500 14 5 12 6.500zM12 6.500V20",
    "matita": "M4 20l1-4.500L16.500 4a2 2 0 0 1 2.800 0l.7.7a2 2 0 0 1 0 2.800L8.500 19 4 20zM14.500 6l3.500 3.500",
    "laurea": "M2.500 9.500 12 5l9.500 4.500L12 14 2.500 9.500zM6.500 11.500V16c1.500 1.500 3.500 2 5.500 2s4-.5 5.500-2v-4.500M21.500 9.500V15",
    "cuore": "M12 20S3.500 15 3.500 9A4.500 4.500 0 0 1 12 7a4.500 4.500 0 0 1 8.500 2c0 6-8.500 11-8.500 11z",
    "anelli": "M9 20a5.500 5.500 0 1 0 0-11 5.500 5.500 0 0 0 0 11zM15 20a5.500 5.500 0 1 0 0-11 5.500 5.500 0 0 0 0 11zM7 6l2-2.500L11 6 9 9 7 6z",
    "fiore": "M12 14a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5zM12 9c-3-2-2-6 0-6s3 4 0 6zM14.400 10.700c1-3.500 5-3.800 5.600-1.900s-2.700 4-5.600 1.900zM13.500 13.500c3.600.2 4.900 4 3.300 5.200s-4.600-1.700-3.300-5.200zM10.500 13.500c1.300 3.500-1.700 6.400-3.300 5.200s-.3-5 3.300-5.200zM9.600 10.700c-2.900 2.100-6.200 0-5.600-1.900s4.600-1.600 5.600 1.900z",
    "foglia": "M5 19C4 11 9 4 20 4c0 11-7 16-15 15zM5 19 14 10",
    "albero": "M12 3 6.500 10H9l-4 5.500h5.500V21h3v-5.500H19L15 10h2.500L12 3z",
    "sole": "M12 16.500a4.500 4.500 0 1 0 0-9 4.500 4.500 0 0 0 0 9zM12 2.500v2M12 19.500v2M2.500 12h2M19.500 12h2M5.300 5.300l1.400 1.400M17.300 17.300l1.400 1.400M18.700 5.300l-1.400 1.400M6.700 17.300l-1.400 1.400",
    "onda": "M2.500 9c2-2.500 4-2.500 6 0s4 2.500 6 0 4-2.500 7 0M2.500 14c2-2.500 4-2.500 6 0s4 2.500 6 0 4-2.500 7 0M2.500 19c2-2.500 4-2.500 6 0s4 2.500 6 0 4-2.500 7 0",
    "barca": "M3.500 16h17L18 20.500H6L3.500 16zM12 13V3c4 2.500 6.500 6 7 10h-7zM10 13V7C7.500 8.500 6 10.500 5.500 13H10z",
    "montagna": "M2.500 19 9 7l4 7 2.500-4 6 9h-19zM7 11l2 1.500 2-1.500",
    "aereo": "M10.500 13.500 3 11l1.500-1.500 7 .5L16 5.500c1-1 3-1.500 3.500-1s0 2.500-1 3.500L14 12.500l.5 7L13 21l-2.500-7.500zM10.500 13.500 7 17M4 16.500l3 .5.5 3",
    "casa": "M4 11 12 4l8 7v9h-5.500v-5.500h-5V20H4v-9z",
    "letto": "M3 19V6M3 15.500h18V19M21 15.500V13a3 3 0 0 0-3-3h-7v5.500M7 12.500a1.800 1.800 0 1 0 0-3.600 1.800 1.800 0 0 0 0 3.600z",
    "auto": "M4 16v-3.500l2-5A2 2 0 0 1 8 6h8a2 2 0 0 1 2 1.500l2 5V16M3 16h18v2.500H3V16zM5 12h14M7.500 14h.01M16.500 14h.01",
    "attrezzi": "M14.500 6.500a4.500 4.500 0 0 1 5.500-3l-2.800 2.800.5 2 2 .5L22 6.500a4.500 4.500 0 0 1-5.500 5L7 21a2.100 2.100 0 0 1-3-3l9.500-9.500c.2-.7.5-1.400 1-2z",
    "computer": "M4 5h16v10H4V5zM2.500 19h19M9.500 15l-.5 4M14.500 15l.5 4",
    "telefono": "M8 3h8a1.500 1.500 0 0 1 1.500 1.500v15A1.500 1.500 0 0 1 16 21H8a1.500 1.500 0 0 1-1.500-1.500v-15A1.500 1.500 0 0 1 8 3zM11 18h2",
    "gioco": "M7.500 7h9a5 5 0 0 1 4.900 6l-.7 3.500a2.300 2.300 0 0 1-4 1L15 15.500H9l-1.700 2a2.300 2.300 0 0 1-4-1L2.600 13a5 5 0 0 1 4.900-6zM8.500 9.500v3M7 11h3M15.500 10h.01M17.500 12.500h.01",
    "dado": "M5 5h14v14H5V5zM9 9h.01M15 9h.01M12 12h.01M9 15h.01M15 15h.01",
    "razzo": "M12 3c3.500 2.500 5 6 5 10l-2.500 3h-5L7 13c0-4 1.500-7.500 5-10zM12 10.500h.01M7 13l-3 3.500 4 .5M17 13l3 3.500-4 .5M10.500 19l1.500 2.500 1.500-2.500",
    "stella": "M12 3.500l2.600 5.400 5.900.8-4.300 4.100 1 5.900L12 16.900l-5.200 2.800 1-5.900L3.500 9.700l5.900-.8L12 3.500z",
    "zampa": "M12 12.500c-2.500 0-5.500 3-5.500 5.500 0 3 3 2 5.500 2s5.500 1 5.500-2c0-2.500-3-5.500-5.500-5.500zM6 11.500v-2M9.500 8V5.500M14.500 8V5.500M18 11.500v-2",
    "salute": "M9.500 4h5v5.500H20v5h-5.500V20h-5v-5.500H4v-5h5.500V4z",
    "bilancia": "M12 4v16M7.500 20h9M5 7h14M5 7l-2.500 6.500a2.700 2.700 0 0 0 5 0L5 7zM19 7l-2.500 6.500a2.700 2.700 0 0 0 5 0L19 7z",
    "lavoro": "M4 8h16v11H4V8zM9 8V5.500h6V8M4 13h16M12 12v2",
    "negozio": "M4 11v9h16v-9M3 10l2-6h14l2 6a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0zM9.500 20v-5h5v5",
    "regalo": "M4 11h16v9.500H4V11zM3 7.500h18V11H3V7.500zM12 7.500v13M12 7.500C10 7.500 7 7 7 5s3.500-2.500 5 2.500C13.500 2.500 17 3 17 5s-3 2.500-5 2.500z",
    "palloncino": "M12 15c3.500 0 5.500-3 5.500-6.500a5.500 5.500 0 0 0-11 0C6.500 12 8.500 15 12 15zM11 17h2l-1-2-1 2zM12 17c0 2-2 2-1 4.500",
    "persone": "M9 11a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM2.500 20c0-4 3-6 6.500-6s6.500 2 6.500 6M16 4.500a3.500 3.500 0 0 1 0 6.500M18 14.500c2.300.7 3.500 2.600 3.500 5.500",
    "calendario": "M5 6h14v14H5V6zM5 10h14M9 3.500V7M15 3.500V7",
    "luogo": "M12 21s7-6.500 7-11.500a7 7 0 0 0-14 0C5 14.500 12 21 12 21zM12 12a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5z",
    "soldi": "M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM14.500 9.500a3.500 3.500 0 1 0 0 5M8 11h4.500M8 13h4",
    "lista": "M9 6h11M9 12h11M9 18h11M4.500 6h.01M4.500 12h.01M4.500 18h.01",
    "orologio": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3.500 2",
}
# Per chi cucina i tre disegni della prova che Lorenzo ha approvato, uno per stile.
_CIBO = {"posate", "piatto", "pizza", "caffe", "vino", "torta", "gelato", "frutta", "pane"}
_ARTE = {
    "tovaglia": '<svg viewBox="0 0 200 200" aria-hidden="true"><circle cx="100" cy="100" r="92" fill="#fff"/><circle cx="100" cy="100" r="66" fill="#f1ede7"/><g fill="none" stroke-width="8" stroke-linecap="round"><path stroke="#eeb03c" d="M58 108c-4-30 20-52 48-48s42 30 32 52-36 30-54 18-18-34-2-42 34 0 32 16-18 16-22 6"/><path stroke="#f6c866" d="M66 128c14 18 48 22 66 2M64 84c10-18 34-26 54-18"/></g><circle cx="101" cy="99" r="17" fill="#cf3a23"/><path fill="#3f9560" d="M100 98c-2-16 8-26 24-26 0 16-8 26-24 26zM97 97c-13 0-20-8-20-19 12 0 20 7 20 19z"/></svg>',
    "lavagna": '<svg viewBox="0 0 200 142" aria-hidden="true"><g fill="none" stroke="#f4f0e6" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"><path d="M50 80c0 38 12 54 50 54s50-16 50-54M40 80h120M50 92c-17-3-24 3-22 12s13 12 27 8M150 92c17-3 24 3 22 12s-13 12-27 8M62 68c12-11 64-11 76 0M100 59v-5"/><path stroke="#ffd76a" d="M78 42c-7-9 7-14 0-24M100 38c-7-9 7-14 0-24M122 42c-7-9 7-14 0-24"/></g></svg>',
    "limoni": '<svg viewBox="0 0 220 168" aria-hidden="true"><g stroke="#14372a" stroke-width="5" stroke-linejoin="round"><path d="M22 96c-2-40 34-68 78-62 15 2 24 9 36 9 11 0 13 9 9 18 6 42-22 74-66 76-13 0-21 8-32 6-8-2-6-11-11-17-9-8-14-17-14-30z" fill="#fff3a6"/><path d="M92 33c4-24 32-32 54-22-5 20-30 32-54 22z" fill="#3f9560"/><circle cx="158" cy="112" r="47" fill="#fff"/></g><circle cx="158" cy="112" r="37" fill="#ffb91d"/><path stroke="#fff" stroke-width="5" d="M158 75v74M121 112h74M132 86l52 52M184 86l-52 52"/></svg>',
}
_MAPPA = ('<svg class="mappa" viewBox="0 0 264 92" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path fill="currentColor" opacity=".1" d="M0 0h264v92H0z"/>'
          '<path fill="none" stroke="currentColor" stroke-width="9" opacity=".17" d="M-5 66 270 30M66-5 96 97M196-5 172 97"/><circle cx="133" cy="48" r="10" fill="var(--a)"/></svg>')

SEZIONI = ("elenco", "carte", "testo", "orari", "programma", "domande", "modulo", "dove", "conto", "schermo")
DATI = {"indirizzo": "Indirizzo", "telefono": "Telefono", "email": "Email", "orari": "Orari"}  # le cose che sa solo l'utente
MODULI = ("prenota", "iscriviti", "partecipa", "scrivi")
# Le parole fisse che legge chi visita la pagina.
PAROLE = {
    "nome": "Nome", "contatto": "Telefono o email", "giorno": "Giorno", "ora": "Ora", "persone": "Persone", "quanti": "In quanti venite?",
    "altro": "Vuoi aggiungere qualcosa?", "messaggio": "Messaggio", "privacy": "I tuoi dati vanno solo a {}, per risponderti.",
    "prenota": "Prenota", "iscriviti": "Iscriviti", "partecipa": "Ci sarò", "scrivi": "Manda il messaggio",
    "ok_prenota": "Richiesta mandata: ti rispondono per confermare.", "ok_iscriviti": "Iscrizione mandata.",
    "ok_partecipa": "Risposta mandata. A presto!", "ok_scrivi": "Messaggio mandato.",
    "chiama": "Chiama", "email": "Scrivi una email", "dove": "Dove siamo", "arriva": "Come arrivare",
    "indirizzo": "Indirizzo", "telefono": "Telefono", "orari": "Orari", "giorni": "giorni", "ore": "ore", "minuti": "minuti",
    "errore": "Non è partito: controlla la connessione e riprova.", "prova": "È solo una prova: quando il sito è online, arriva sul tuo telefono.", "leggi": "Come usiamo i tuoi dati", "fatto": "Fatto con Jack", "segnala": "Segnala",
    "serve": "Scrivi il nome e un telefono o una email, così ti possono rispondere.", "troppe": "Sono arrivate troppe richieste: riprova più tardi.",
}
DA_DESTRA = ("ar", "he", "fa", "ur")


def parola(c: dict, quale: str) -> str:
    return (c.get("parole") or {}).get(quale) or PAROLE[quale]


def _testo(x, massimo: int) -> str:
    t = " ".join(str(x if x is not None else "").replace("**", "").split())
    return t if len(t) <= massimo else t[:massimo - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def _voci(x, quanti: int, *massimi: int) -> list[list[str]]:
    """Righe di una sezione: liste, dizionari o «Tagliatelle: 11 €», tutto diventa [testo, testo...]."""
    fuori = []
    for v in x if isinstance(x, list) else []:
        if isinstance(v, dict):
            v = list(v.values())
        elif not isinstance(v, (list, tuple)):
            v = re.split(r"\s*[:|]\s+|\s+[-–—]\s+", str(v), maxsplit=1)
        pezzi = [_testo(p, m) for p, m in zip(list(v) + [""] * len(massimi), massimi)]
        if pezzi[0]:
            fuori.append(pezzi)
    return fuori[:quanti]


_COLORE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _data(x) -> str:
    try:
        return datetime.fromisoformat(str(x or "")[:16]).isoformat(timespec="minutes")
    except ValueError:
        return ""


def pulisci_sezione(s) -> dict | None:
    """Una sezione scritta dall'AI, messa in regola: niente campi strani, niente testi infiniti. None se non dice niente."""
    if not isinstance(s, dict):
        return None
    t = str(s.get("t") or s.get("tipo") or "").lower()
    t = {"menu": "elenco", "listino": "elenco", "prezzi": "elenco", "servizi": "carte", "faq": "domande", "contatti": "dove", "form": "modulo",
         "chi_siamo": "testo", "eventi": "programma", "countdown": "conto"}.get(t, t)
    if t not in SEZIONI:
        return None
    fuori = {"t": t, "titolo": _testo(s.get("titolo"), 60)}
    voci = s.get("voci") or s.get("elementi") or s.get("righe")
    if t == "elenco":
        # Un listino senza prezzi: «Tagliando | controllo e revisione completa» finiva nel posto del prezzo, tagliato a meta' (31/12/2026).
        fuori["voci"] = [v if len(v[1]) <= 24 else [v[0], "", f"{v[1]}. {v[2]}" if v[2] else v[1]] for v in _voci(voci, 24, 70, 110, 110)]
    elif t == "carte":
        fuori["voci"] = _voci(voci, 9, 50, 170)
    elif t == "orari":
        fuori["voci"] = _voci(voci, 9, 32, 50)
    elif t == "programma":
        fuori["voci"] = _voci(voci, 16, 24, 70, 140)
    elif t == "domande":
        fuori["voci"] = [v for v in _voci(voci, 8, 110, 320) if v[1]]
    elif t == "testo":
        grezzo = s.get("testo") or ""
        paragrafi = grezzo if isinstance(grezzo, list) else re.split(r"\n\s*\n|\n", str(grezzo))
        fuori["testo"] = [_testo(p, 600) for p in paragrafi if _testo(p, 600)][:5]
    elif t == "modulo":
        che = str(s.get("che") or s.get("azione") or "scrivi").lower()
        fuori.update(che=che if che in MODULI else "scrivi", bottone=_testo(s.get("bottone"), 34), testo=_testo(s.get("testo"), 180))
    elif t == "conto":
        fuori["quando"] = _data(s.get("quando"))
        fuori["testo"] = _testo(s.get("testo"), 120)
    elif t == "schermo":
        fuori["voci"] = _voci(voci, 8, 34, 14)
        fuori["griglia"] = bool(s.get("griglia"))
    elif t == "dove":
        fuori["testo"] = _testo(s.get("testo"), 200)
    piena = fuori.get("voci") or fuori.get("testo") or fuori.get("quando") or t in ("modulo", "dove") or fuori.get("griglia")
    return fuori if piena else None


def pulisci(d, tipo: str = "", prima: dict | None = None) -> dict:
    """I contenuti messi in regola. prima: quelli di prima (una modifica che dimentica un campo non lo cancella)."""
    d = d if isinstance(d, dict) else {}
    prima = prima or {}
    tipo = tipo or str(d.get("tipo") or prima.get("tipo") or "sito").lower()
    tipo = tipo if tipo in TIPI else "sito"
    prendi = lambda k, m: _testo(d.get(k), m) or prima.get(k, "")
    stili = [s for s in dict.fromkeys(str(x).lower() for x in (d.get("stili") if isinstance(d.get("stili"), list) else [])) if s in STILI]
    stili = (stili or prima.get("stili") or [])[:3]
    icona = str(d.get("icona") or "").lower()
    icona = icona if icona in ICONE else prima.get("icona") or "stella"
    if len(stili) < 3:
        base = ("tovaglia", "lavagna", "limoni") if icona in _CIBO else ("festa", "poster", "notte") if tipo == "app" else ("limoni", "studio", "vetrina")
        stili = list(dict.fromkeys([*stili, *base, "poster", "bosco"]))[:3]
    colore = str(d.get("colore") or "")
    sezioni = [x for x in map(pulisci_sezione, d.get("sezioni") if isinstance(d.get("sezioni"), list) else []) if x][:10]
    # Un modulo solo, e in fondo «dove»: cosi' si trovano sempre allo stesso posto.
    moduli = [x for x in sezioni if x["t"] == "modulo"][:1]
    dove = [x for x in sezioni if x["t"] == "dove"][:1]
    sezioni = [x for x in sezioni if x["t"] not in ("modulo", "dove")] + moduli + dove
    dati = {**(prima.get("dati") or {})}
    for k in DATI:
        v = _testo((d.get("dati") or {}).get(k) if isinstance(d.get("dati"), dict) else "", 160)
        if v:
            dati[k] = v
    lingua = str(d.get("lingua") or prima.get("lingua") or "it").lower()[:2]
    parole = {k: _testo(v, 90) for k, v in d["parole"].items() if k in PAROLE and _testo(v, 90)} if isinstance(d.get("parole"), dict) else {}
    if "{}" not in parole.get("privacy", "{}"):
        parole.pop("privacy")
    return {"tipo": tipo, "lingua": lingua if re.fullmatch(r"[a-z]{2}", lingua) else "it", "parole": parole if lingua != "it" and parole else prima.get("parole") or {},
            "esempi": _testo(d["esempi"], 140) if "esempi" in d else prima.get("esempi", ""), "titolo": prendi("titolo", 60) or prendi("nome", 60) or "Il tuo sito", "nome": prendi("nome", 60) or prendi("titolo", 60) or "Il tuo sito",
            "motto": prendi("motto", 140), "icona": icona, "colore": colore if _COLORE.match(colore) else prima.get("colore", ""), "stili": stili,
            "grande": bool(d["grande"]) if "grande" in d else bool(prima.get("grande")), "sezioni": sezioni or prima.get("sezioni") or [], "dati": dati}


def mancano(c: dict) -> list[str]:
    """Le cose vere che servono a questa pagina e che solo l'utente sa (si chiedono sotto il lavoro finito)."""
    if c["tipo"] == "app":
        return []
    dati, tipi = c.get("dati") or {}, {s["t"] for s in c["sezioni"]}
    servono = [k for k in ("indirizzo", "telefono") if "dove" in tipi] + (["orari"] if "dove" in tipi and "orari" not in tipi and c["tipo"] == "sito" else [])
    return [k for k in servono if not dati.get(k)]


# ------------------------------------------------------------------ il disegno
_e = html.escape


def _icona(nome: str) -> str:
    return (f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONE.get(nome, ICONE["stella"])}" fill="none" stroke="currentColor" '
            'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def _arte(c: dict, stile: str) -> str:
    dentro = _ARTE.get(stile) if c["icona"] in _CIBO else None
    return f'<div class="arte{" cibo" if dentro else ""}">{dentro or _icona(c["icona"])}</div>'


def _campo(nome: str, etichetta: str, altro: str = "") -> str:
    tipo = "" if altro.startswith("<") else f'<input name="{nome}" {altro}>'
    return f'<label>{etichetta}{tipo or altro}</label>'


def _modulo(s: dict, c: dict, bozza: bool, vivo: str) -> str:
    """vivo: l'indirizzo dove mandare (sito vivo). Senza, al posto del modulo i bottoni per chiamare o scrivere a chi ha il sito."""
    che, p = s["che"], lambda k: _e(parola(c, k))
    if vivo or bozza:
        campi = _campo("nome", p("nome"), 'required maxlength="80" autocomplete="name"') + _campo("contatto", p("contatto"), 'required maxlength="120"')
        if che == "prenota":
            campi += ('<div class="due">' + _campo("giorno", p("giorno"), 'type="date" required') + _campo("ora", p("ora"), 'type="time" required') + "</div>"
                      + _campo("persone", p("persone"), 'type="number" min="1" max="99" value="2" inputmode="numeric"'))
        elif che == "partecipa":
            campi += _campo("persone", p("quanti"), 'type="number" min="1" max="99" value="1" inputmode="numeric"')
        campi += _campo("testo", p("altro" if che != "scrivi" else "messaggio"),
                        f'<textarea name="testo" rows="{2 if che != "scrivi" else 4}" maxlength="800"{" required" if che == "scrivi" else ""}></textarea>')
        campi += '<input class="esca" name="sito" tabindex="-1" autocomplete="off" aria-hidden="true">'
        nota = f'<small>{p("privacy").replace("{}", _e(c["nome"]))} <a href="{_e(vivo)}/privacy">{p("leggi")}</a></small>' if vivo else ""
        dentro = f'<form method="post" action="{_e(vivo)}" data-errore="{p("errore")}">{"" if vivo else f'<input type="hidden" name="prova" value="{p("prova")}">'}{campi}<button>{_e(s["bottone"]) or p(che)}</button>{nota}</form>'
    else:
        dati = c.get("dati") or {}
        numero, posta = re.sub(r"[^\d+]", "", dati.get("telefono", "")), dati.get("email", "")
        dentro = "".join(x for x in (
            numero and f'<a class="tasto" href="tel:{_e(numero)}">{p("chiama")}</a>',
            posta and f'<a class="tasto" href="mailto:{_e(posta)}">{p("email")}</a>') if x)
        if not dentro:
            return ""
        dentro = f'<div class="tasti">{dentro}</div>'
    testo = f"<p>{_e(s['testo'])}</p>" if s["testo"] else ""
    return f'<section class="modulo" id="modulo"><h2>{_e(s["titolo"]) or p(che)}</h2>{testo}{dentro}</section>'


def _dove(s: dict, c: dict, bozza: bool) -> str:
    d = c.get("dati") or {}
    vuoto = lambda k: f'<span class="manca">{_e(parola(c, k))}</span>' if bozza else ""
    pezzi = [f'<p>{_e(d["indirizzo"])}</p>' if d.get("indirizzo") else vuoto("indirizzo")]
    if d.get("orari"):
        pezzi.append(f'<p>{_e(d["orari"])}</p>')
    elif bozza and not any(x["t"] == "orari" for x in c["sezioni"]) and c["tipo"] == "sito":
        pezzi.append(vuoto("orari"))
    numero = d.get("telefono", "")
    pezzi.append(f'<p><a href="tel:{_e(re.sub(r"[^0-9+]", "", numero))}">{_e(numero)}</a></p>' if numero else vuoto("telefono"))
    if d.get("email"):
        pezzi.append(f'<p><a href="mailto:{_e(d["email"])}">{_e(d["email"])}</a></p>')
    if s["testo"]:
        pezzi.append(f"<p>{_e(s['testo'])}</p>")
    if d.get("indirizzo"):
        cerca = "https://www.openstreetmap.org/search?query=" + quote(d["indirizzo"])
        pezzi.append(f'<a class="tasto" href="{_e(cerca)}" target="_blank" rel="noopener">{_e(parola(c, "arriva"))}</a>')
    pezzi = [p for p in pezzi if p]
    if not pezzi:
        return ""
    return f'<section class="dove" id="dove"><h2>{_e(s["titolo"] or parola(c, "dove"))}</h2>{_MAPPA if d.get("indirizzo") or bozza else ""}<div>{"".join(pezzi)}</div></section>'


def _sezione(s: dict, c: dict, bozza: bool, vivo: str) -> str:
    t, titolo = s["t"], f'<h2>{_e(s["titolo"])}</h2>' if s["titolo"] else ""
    if t == "modulo":
        return _modulo(s, c, bozza, vivo)
    if t == "dove":
        return _dove(s, c, bozza)
    if t in ("elenco", "orari"):
        righe = "".join(f'<div><dt>{_e(v[0])}{f"<small>{_e(v[2])}</small>" if len(v) > 2 and v[2] else ""}</dt><dd>{_e(v[1])}</dd></div>' for v in s["voci"])
        dentro = f"<dl>{righe}</dl>"
    elif t == "carte":
        dentro = "<ul>" + "".join(f"<li><h3>{_e(a)}</h3>{f'<p>{_e(b)}</p>' if b else ''}</li>" for a, b in s["voci"]) + "</ul>"
    elif t == "programma":
        dentro = "<ol>" + "".join(f"<li><b>{_e(a)}</b><div>{_e(b)}{f'<small>{_e(n)}</small>' if n else ''}</div></li>" for a, b, n in s["voci"]) + "</ol>"
    elif t == "domande":
        dentro = "".join(f"<details><summary>{_e(a)}</summary><p>{_e(b)}</p></details>" for a, b in s["voci"])
    elif t == "conto":
        dentro = f'<div class="mancano" data-quando="{_e(s["quando"])}" data-parole="{_e("|".join(parola(c, k) for k in ("giorni", "ore", "minuti")))}"></div>' + (f"<p>{_e(s['testo'])}</p>" if s["testo"] else "")
    elif t == "schermo":
        dentro = ('<div class="griglia">' + "<i></i>" * 16 + "</div>" if s["griglia"] else "") + (
            "<dl>" + "".join(f"<div><dt>{_e(a)}</dt><dd>{_e(b)}</dd></div>" for a, b in s["voci"]) + "</dl>" if s["voci"] else "")
    else:
        dentro = "".join(f"<p>{_e(p)}</p>" for p in s["testo"])
    return f'<section class="{t}">{titolo}{dentro}</section>'


def testa(c: dict, stile: str, modulo: bool = True) -> str:
    """modulo: nella pagina il modulo c'e' davvero (senza sito vivo e senza telefono non si disegna): se no, niente bottone."""
    m = next((s for s in c["sezioni"] if s["t"] == "modulo"), None) if modulo and c["tipo"] != "app" else None
    invito = f'<a class="tasto" href="#modulo">{_e(m["bottone"] or parola(c, m["che"]))}</a>' if m else ""
    return f'<header>{_arte(c, stile)}<div><h1>{_e(c["nome"])}</h1>{f"<p>{_e(c['motto'])}</p>" if c["motto"] else ""}{invito}</div></header>'


def pezzi(c: dict, stile: str, bozza: bool = False, vivo: str = "") -> list[str]:
    """La pagina a pezzi, uno per sezione: la scheda in chat li fa comparire uno alla volta."""
    dentro = [p for p in (_sezione(s, c, bozza, vivo) for s in c["sezioni"]) if p]
    return [testa(c, stile, any('id="modulo"' in p for p in dentro)), *dentro]


def _classi(c: dict, stile: str) -> str:
    return f'sito {stile}{" grande" if c.get("grande") else ""} {c["tipo"]}'


def _luce(colore: str) -> float:
    r, g, b = (int(colore[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return sum(p * ((x / 12.92) if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for p, x in ((.2126, r), (.7152, g), (.0722, b)))


def _verso(colore: str, meta: int, basta) -> str:
    """Il colore portato verso il nero (0) o il bianco (255) quanto serve perche' ci si legga."""
    for passo in range(0, 21):
        nuovo = "#" + "".join(f"{round(int(colore[i:i + 2], 16) * (1 - passo / 20) + meta * passo / 20):02x}" for i in (1, 3, 5))
        if basta(_luce(nuovo)):
            return nuovo
    return nuovo


_SFONDI_CHIARI = ("limoni", "quaderno", "mare", "poster", "festa")  # il colore riempie la testata, sotto scritte scure
_SUL_BUIO = ("lavagna", "notte")


def tinta(c: dict, stile: str) -> str:
    colore = c.get("colore")
    if not colore or stile == "semplice":
        return ""
    if stile in _SFONDI_CHIARI:
        return f"--c:{_verso(colore, 255, lambda x: x > .38)}"
    if stile in _SUL_BUIO:
        return f"--a:{_verso(colore, 255, lambda x: x > .42)}"
    scuro = _verso(colore, 0, lambda x: x < .15)
    return f"--a:{scuro};--c:{scuro}"


def corpo(c: dict, stile: str, bozza: bool = False, vivo: str = "", piede: str = "") -> str:
    return f'<div class="{_classi(c, stile)}" style="{tinta(c, stile)}">{"".join(pezzi(c, stile, bozza, vivo))}{piede}</div>'


def caratteri(stile: str) -> str:
    famiglia = STILI.get(stile, ("", "", ""))[2]
    return CARATTERI.format(famiglia) if famiglia else ""


_CSS = Path(__file__).resolve().parent.parent / "static" / "siti.css"


@lru_cache(maxsize=32)
def css(stile: str) -> str:
    """La parte comune del foglio di stile piu' quella di questo stile (nel file ogni stile comincia con «/* @nome»)."""
    parti = re.split(r"/\* @(\w+)[^*]*\*/", _CSS.read_text(encoding="utf-8"))
    di = dict(zip(parti[1::2], parti[2::2]))
    pulito = re.sub(r"/\*.*?\*/", "", parti[0] + di.get(stile, ""), flags=re.S)
    return re.sub(r"\n\s*", "\n", pulito).strip()


# Il poco che si muove: il conto alla rovescia e il modulo che si manda senza cambiare pagina.
SCRIPT = """for(const e of document.querySelectorAll('input[type=date]'))e.min=new Date().toLocaleDateString('sv');
for(const e of document.querySelectorAll('[data-quando]')){const f=()=>{const s=Math.max(0,new Date(e.dataset.quando)-Date.now())/1000,w=e.dataset.parole.split('|'),p=[[s/86400,w[0]],[s/3600%24,w[1]],[s/60%60,w[2]]];
e.replaceChildren(...p.map(([n,t])=>{const d=document.createElement('div'),b=document.createElement('b');b.textContent=Math.floor(n);d.append(b,t);return d}))};f();setInterval(f,30000)}
for(const m of document.querySelectorAll('form[action]'))m.addEventListener('submit',async e=>{e.preventDefault();const b=m.querySelector('button');b.disabled=true;let r=m.elements.prova?{ok:1,testo:m.elements.prova.value}:null;
if(!r)try{r=await(await fetch(m.action,{method:'POST',body:new URLSearchParams(new FormData(m))})).json()}catch{}
if(r&&r.ok){const p=document.createElement('p');p.className='fatto';p.setAttribute('role','status');p.textContent=r.testo;m.replaceChildren(p)}
else{b.disabled=false;let p=m.querySelector('.errore');if(!p){p=document.createElement('p');p.className='errore';p.setAttribute('role','alert');b.before(p)}p.textContent=(r&&r.error)||m.dataset.errore}})"""


def _colore(stile: str, nome: str, se_no: str) -> str:
    """Un colore dello stile (a, fondo…) come sta scritto nel foglio."""
    trovato = re.search(rf"--{nome}:\s*(#[0-9a-f]{{3,6}})", css(stile).split(f".{stile} {{", 1)[-1].split("}", 1)[0])
    return trovato.group(1) if trovato else se_no


def _icona_scheda(c: dict, stile: str) -> str:
    """L'icona della scheda del browser: il disegno del sito, col suo colore."""
    suo = re.search(r"--a:\s*(#[0-9a-f]{3,6})", tinta(c, stile))
    disegno = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-3 -3 30 30"><path d="{ICONE.get(c.get("icona"), ICONE["stella"])}" fill="none" stroke="{suo.group(1) if suo else _colore(stile, "a", "#1f4fd8")}" '
               'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return f'<link rel="icon" href="data:image/svg+xml,{quote(disegno)}">'


def pagina(c: dict, stile: str, *, bozza: bool = False, vivo: str = "", indirizzo: str = "", piede: str = "", indicizza: bool = False) -> str:
    """La pagina intera, in un file solo. bozza: come la vede chi l'ha chiesta, col modulo di prova e il posto dei dati che mancano."""
    link = caratteri(stile)
    descr = _e(c["motto"] or c["titolo"])
    altro = f'<link rel="canonical" href="{_e(indirizzo)}"><meta property="og:url" content="{_e(indirizzo)}">' if indirizzo else ""
    verso = ' dir="rtl"' if c.get("lingua") in DA_DESTRA else ""
    return (f'<!DOCTYPE html>\n<html lang="{_e(c.get("lingua") or "it")}"{verso}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{_e(c["nome"])}</title><meta name="description" content="{descr}"><meta property="og:title" content="{_e(c["nome"])}">'
            f'<meta property="og:description" content="{descr}">{altro}{"" if indicizza else "<meta name=robots content=noindex>"}{_icona_scheda(c, stile)}'
            + (f'<link rel="preconnect" href="https://fonts.bunny.net"><link rel="stylesheet" href="{_e(link)}">' if link else "")
            + f'<style>html{{scroll-behavior:smooth}}body{{margin:0}}\n{css(stile)}</style></head>\n<body>{corpo(c, stile, bozza, vivo, piede)}\n<script>{SCRIPT}</script></body></html>')


# Le app e i giochi: lo scheletro (colonna per il telefono, punteggi, schermo di gioco, frecce, cartello di fine, memoria) lo mette il
# programma, gia' bello e provato, con lo stile scelto; l'AI scrive solo contenuto e regole. Provato il 23/12/2026: a lasciarle scrivere
# tutta la pagina, i modelli gratuiti mettevano le frecce sopra le istruzioni o dimenticavano il telefono.
_STATICI = _CSS.parent


@lru_cache(maxsize=2)
def _app_fatte(che: str) -> str:
    testo = (_STATICI / f"app-fatte.{che}").read_text(encoding="utf-8")
    return re.sub(r"/\*.*?\*/\s*", "", testo, flags=re.S) if che == "css" else testo


def pagina_app(c: dict, stile: str, pezzi_suoi: dict) -> str:
    """La pagina di un'app. pezzi_suoi: {"nome", "motto", "css", "corpo", "js"}, quello che ha scritto l'AI (vedi pezzi_app)."""
    link, nome, motto = caratteri(stile), pezzi_suoi.get("nome") or c["nome"], pezzi_suoi.get("motto") or c["motto"]
    return (f'<!DOCTYPE html>\n<html lang="{_e(c.get("lingua") or "it")}"{" dir=" + chr(34) + "rtl" + chr(34) if c.get("lingua") in DA_DESTRA else ""}><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_e(nome)}</title><meta name="description" content="{_e(motto or nome)}">{_icona_scheda(c, stile)}'
            + (f'<link rel="preconnect" href="https://fonts.bunny.net"><link rel="stylesheet" href="{_e(link)}">' if link else "")
            + f'<style>body{{margin:0}}\n{css(stile)}\n{_app_fatte("css")}</style>\n<style id="suo">{pezzi_suoi["css"]}</style></head>\n'
            f'<body><div class="{_classi(c, stile)}" style="--sotto:{_colore(stile, "fondo", "#fff")};{tinta(c, stile)}"><header><h1>{_e(nome)}</h1>{f"<p>{_e(motto)}</p>" if motto else ""}</header>\n'
            f'<main id="app">{pezzi_suoi["corpo"]}</main></div>\n<script>{_app_fatte("js")}</script>\n<script id="regole">\n{pezzi_suoi["js"]}\n</script></body></html>')


def pezzi_app(testo: str) -> dict | None:
    """Le parti di un'app: da quello che ha scritto l'AI, o da una pagina gia' fatta. None se manca il codice."""
    testo = testo or ""
    if any(testo.lower().count(tag) > 40 for tag in ("<style", "<script", "<main", "<body", "<header")):
        return None  # non e' un'app: e cercare la chiusura di migliaia di tag terrebbe fermo Jack per tutti
    fatta = '<style id="suo">' in testo
    if fatta:
        css_suo, js = re.search(r'<style id="suo">(.*?)</style>', testo, re.S), re.search(r'<script id="regole">(.*)</script>', testo, re.S)
        css_suo, js = css_suo.group(1), js.group(1) if js else ""
    else:
        css_suo = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", testo, re.S | re.I))
        js = "\n".join(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", testo, re.S | re.I))
    corpo_suo = re.search(r"<main[^>]*>(.*)</main>", testo, re.S | re.I) or re.search(r"<body[^>]*>(.*)</body>", testo, re.S | re.I)
    corpo_suo = re.sub(r"<(style|script)\b.*?</\1>", "", corpo_suo.group(1), flags=re.S | re.I).strip() if corpo_suo else ""
    if not js.strip():
        return None
    testata = re.search(r"<header[^>]*>(.*?)</header>", testo, re.S | re.I)
    leggi = lambda tag: _testo(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))), 140) if testata and (m := re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", testata.group(1)[:3000], re.S | re.I)) else ""
    return {"nome": leggi("h1"), "motto": leggi("p"), "css": css_suo.strip(), "corpo": corpo_suo, "js": js.strip()}


def volantino(c: dict, titolo: str) -> dict:
    """Una pagina da stampare o mandare, con lo stile e le parole del sito: niente AI, quindi pronta subito."""
    scelte = [dict(s) for s in c["sezioni"] if s["t"] in ("elenco", "carte", "programma", "orari", "conto")][:2]
    for s in scelte:
        if s.get("voci"):
            s["voci"] = s["voci"][:6]
    return pulisci({**c, "titolo": titolo, "sezioni": [*scelte, {"t": "dove"}], "grande": True}, "pagina")
