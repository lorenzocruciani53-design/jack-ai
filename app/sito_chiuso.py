"""Finche' Jack non e' aperto a tutti, il sito lo dice in grande e non porta dentro Jack da nessuna parte (Lorenzo, 31/12/2026:
«ancora Jack non è disponibile», nessun collegamento all'app, nessuna data di lancio, neanche «a breve»).

Le pagine in static/ restano quelle di sempre: qui si cambiano mentre partono. Per aprire: JACK_APERTO=1 sul server, e tornano
i pulsanti, la pagina Scarica e le frasi di prima. Chi ha gia' un account entra come sempre da «/»."""
from __future__ import annotations

import os
import re

NON_ANCORA = "Jack non è ancora disponibile."
AVVISAMI = ("Avvisami quando apre", "Per cosa lo useresti? (se vuoi)", "Un'email sola, il giorno che apre.")
INTANTO = "Qui vedi cosa farà e quanto costerà. Per ora non si può ancora usare né comprare."

# I collegamenti che portano dentro Jack, o a scaricarlo.
_DENTRO = r'href="/(?:\?[^"]*|scarica(?:/[^"]*)?|team|code|chat(?:\?[^"]*)?|password-dimenticata)?"'
_LINK = re.compile(rf"<a\b([^>]*\b{_DENTRO}[^>]*)>(.*?)</a>", re.S)
_DOMANDA = re.compile(r"<details>(?:(?!</details>).)*</details>", re.S)
_FINALE = re.compile(r'<section class="finale entra">.*?</section>', re.S)
_CASELLA = re.compile(r'<section class="g-tocca" id="primo-lavoro">.*?</section>', re.S)
_SENZA_CARTA = re.compile(r'\s*<(small|p) class="(?:sotto-cta )?solo-nuovi">Gratis, senza carta\.</\1>')
_PRESTO = re.compile(r'<span class="bottone (?:primo|secondo) presto">In arrivo</span>')  # anche «in arrivo» e' una promessa
_AZIONI_CASA = re.compile(r'<div class="azioni"><a class="bottone primo solo-nuovi" href="/\?modo=registrati">[^<]*</a><a class="bottone primo solo-miei" href="/">[^<]*</a></div>')

_CARTELLO = f'<p class="non-ancora">{NON_ANCORA}</p><p class="avvisami-su"><a href="#avvisami">{AVVISAMI[0]}</a></p>'
# Chi arriva dai video lascia l'email (static/sito-avvisami.js -> /api/avvisami/sito): senza, il giorno che Jack apre non lo saprebbe.
_AVVISAMI = (f'<form id="avvisami-modulo" class="assist-modulo"><input type="email" name="email" required maxlength="200" autocomplete="email" placeholder="La tua email" aria-label="La tua email">'
             f'<input type="text" name="testo" maxlength="300" placeholder="{AVVISAMI[1]}" aria-label="{AVVISAMI[1]}">'
             f'<input class="assist-trappola" name="sito" tabindex="-1" autocomplete="off" aria-hidden="true"><button class="bottone primo">{AVVISAMI[0]}</button>'
             f'<small role="status"></small><small>{AVVISAMI[2]} <a href="/privacy">Come usiamo questi dati</a></small></form>'
             '<script src="/static/sito-avvisami.js?v=1"></script>')
_FONDO = f'<section class="finale entra" id="avvisami"><h2>{NON_ANCORA}</h2><p class="non-ancora-sotto">{INTANTO}</p>{_AVVISAMI}</section>'

# Le frasi che invitano a cominciare, o che promettono un «a breve».
_FRASI = {
    "Gli abbonamenti aprono a breve: intanto inizi gratis, senza carta.": INTANTO,
    "Inizi gratis, senza carta.": INTANTO,
    "Inizia gratis, senza carta. Poi scegli tu, e cambi quando vuoi.": INTANTO,
    "Gli abbonamenti aprono a breve. Intanto usi Jack gratis, senza carta.": INTANTO,
    "Gli abbonamenti aprono a breve.": NON_ANCORA,
    "Servono Plus, che apre a breve, e il computer acceso.": "Servono Plus e il computer acceso.",
    " Si comincia gratis, senza carta.": "",
    " <span>Per ora sono gratis per tutti, anche finiti.</span>": "",
    "<span>Gratis per ora</span>": "<span>A prezzo fisso</span>",
}


def aperto() -> bool:
    return os.environ.get("JACK_APERTO", "").strip() == "1"


def chiudi(testo: str) -> str:
    """La pagina del sito come si vede finche' Jack non e' aperto."""
    # Le domande su come entrare, scaricare o iniziare gratis, per adesso, non servono a nessuno.
    def domanda(m: re.Match) -> str:
        d = m[0]
        if "Quando si può prendere un piano?" in d:
            return f"<details><summary>Quando si può prendere un piano?</summary><p>{NON_ANCORA}</p></details>"
        via = _LINK.search(d) or "a breve" in d or "Serve la carta per usare Jack?" in d
        return "" if via else d
    testo = _DOMANDA.sub(domanda, testo)
    testo = _FINALE.sub(_FONDO, testo)
    testo = _CASELLA.sub(f'<section class="finale" id="avvisami"><h2>{NON_ANCORA}</h2>{_AVVISAMI}</section>', testo)  # la frase la dicono gia' i piani, subito sotto
    testo = _SENZA_CARTA.sub("", testo)
    testo = _AZIONI_CASA.sub(_CARTELLO, testo)
    testo = re.sub(r'(<section class="testata-pag[^"]*"[^>]*>)', lambda m: m[1] + "\n  " + _CARTELLO, testo, count=1)
    for prima, dopo in _FRASI.items():
        testo = testo.replace(prima, dopo)
    testo = _PRESTO.sub("", testo)
    return _LINK.sub("", testo)


def senza_apri(testo: str) -> str:
    """Le pagine legali e «pagina non trovata», che si aprono anche dal sito: senza «Apri Jack» finche' non e' aperto."""
    return testo if aperto() else re.sub(r'(?: · )?<a(?: class="primo")? href="/">Apri Jack</a>', "", testo)
