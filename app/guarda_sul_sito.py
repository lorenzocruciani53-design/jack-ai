"""«La zona non me la ricordo, guardala tu sul sito»: la guarda l'app (26/12/2026).

Nel modulo del permesso di sosta «Zona» va scelta fra quattro, e l'utente aveva detto dove trovarla. L'app rispondeva «non scegliere tu, chiedigli quale», l'AI ne ha provata una a caso, e il link «Le zone», in cima alla pagina, non
l'ha aperto nessuno. Qui, appena si vede il modulo ancora vuoto: si apre quella pagina, si cercano le righe con le parole dell'utente (la sua via), si torna al modulo, e se la voce e' una sola si sceglie."""
from __future__ import annotations

import re

from . import dato_rimasto, elenco_visto, ha_risposto, pc_pagina

_COME = r"(?:guarda|cerca|controlla|verifica|vedi|trova|leggi|prendi|ricava|recupera)"
_TU = re.compile(rf"\b{_COME}(?:me)?l[aoei]\b|\b{_COME}\s(?:tu|te|pure)\b|\b(?:look|check|find)\s(?:it|them|that)\s(?:up|out|yourself|on the)\b|\bschau\w{{0,3}}\s(?:es|sie|ihn|das)?\s?(?:selbst|bitte|auf|nach)\b|"
                 r"\bregarde(?:-l[ae]|z-l[ae]| toi)|\bcherche(?:-l[ae]|z-l[ae])|\bm[ií]ral[ao]\b|\bb[uú]scal[ao]\b|\bv[eê] (?:tu|voc[eê]) |\bprocura tu\b")
_SUL_SITO = re.compile(r"\b(?:sul|nel|dal|sulla|nella|dalla|on|from|in|auf|im|von|sur|dans|en|no|do|na|da)\s(?:(?:the|der|dem|la|le|el|loro|suo|their|ihrer)\s)?(?:sito|pagina|site|website|web|page|webseite|seite|internetseite|p[aá]gina)\b")
_NON_SO = r"\bnon\s(?:me\s|ce\s|mi\s)?(?:l['aoei]\s?|ne\s)?(?:ricordo|so\b|ho\b|trovo|conosco|sono sicur\w)|\b(?:don't|do not|can't)\s(?:remember|know|recall)|\bwei[sß]{1,2}\sich\snicht|\bich\swei[sß]{1,2}\snicht|\bje\sne\s(?:sais|me\ssouviens)\b|\bno\s(?:s[eé]|recuerdo|me acuerdo)\b|\bn[aã]o\s(?:sei|me lembro)\b"
_COSA = re.compile(r"(?:\b(?:il|lo|la|i|gli|le|che|quale|the|which|what|der|die|das|den|welche[rs]?|les?|el|los|las|qual|o|a|mio|mia|my|mein[e]?|mon|ma|mi|meu|minha)\s|\bl')([^\W\d_]{4,20})\b")
_ALTROVE = re.compile(r"\s?(?:tu\s|te\s|pure\s)?(?:nell[aeo]|nell'|nel|nei|negli|sull[ae]|sull'|sul|sui|su|in|on|im|auf|dans|en|sur|na|no)\s?\w")   # «guarda tu nella posta»: non e' il sito
_VUOTE = frozenset("password parola chiave codice sito pagina numero volta cosa resto prima dopo tutto tutta altro altra modulo domanda richiesta site page website number thing rest form seite nummer formular numero formulaire formulario".split())


def da_guardare(chiesto) -> list[str]:
    """Le cose che l'utente ha detto di guardare sul sito: ["zona"]. [] = niente."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return []
    frasi = [pc_pagina.piano(f) for f in re.split(r"(?<=[.!?;])\s|\n", chiesto[:4000]) if f.strip()]
    fuori = []
    for k, f in enumerate(frasi):
        m = _TU.search(f)
        if not m or not _SUL_SITO.search(f) and (_ALTROVE.match(f[m.end():]) or not (re.search(_NON_SO, f) or k and re.search(_NON_SO, frasi[k - 1]))):
            continue
        cose = lambda testo: [x[1] for x in _COSA.finditer(re.sub(_NON_SO, " , ", testo)) if x[1] not in _VUOTE]  # noqa: E731
        dopo = [] if re.search(r"l[aoei]\Z|l[ae]?\Z|\b(?:it|them|that|es|sie|ihn|das)\b", m[0]) and not re.search(r"\b(?:tu|te|pure)\Z", m[0]) else cose(f[m.end():])[:1]   # «controlla tu il manuale»; «guardala tu» parla di quello di prima
        fuori += dopo or cose(f[:m.start()])[-1:] or (cose(frasi[k - 1])[-1:] if k and re.search(_NON_SO, frasi[k - 1]) else [])
    return list(dict.fromkeys(fuori))


def _radice(p: str) -> str:
    return p[:-1] if len(p) > 3 else p


def _parla(nome, cosa: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(_radice(cosa))}", pc_pagina.piano(nome)))


def scelta_sua(chiesto, campo) -> bool:
    """In questo campo la scelta l'utente l'ha lasciata a Jack: «guardala tu sul sito»."""
    return any(_parla(campo, c) for c in da_guardare(chiesto))


def _sue_parole(chiesto: str, cosa: str) -> set[str]:
    """Le parole dell'utente che possono stare nella tabella: la sua via, il suo comune, il nome del prodotto. Non quelle della richiesta."""
    return {pc_pagina.piano(p) for d in dato_rimasto.dati(chiesto) for p in re.findall(r"[^\W\d_]{4,}", d)} - {cosa} - {"piazza", "viale", "corso", "largo", "strada", "vicolo", "street", "strasse", "avenue", "calle"}


_PARI, _DISPARI = re.compile(r"\b(?:pari|even|gerade[rn]?|pairs?|pares|par)\b"), re.compile(r"\b(?:dispari|odd|ungerade[rn]?|impairs?|impar(?:es)?)\b")


def _con_i_titoli(righe: list[str], k: int, chiesto: str) -> tuple[str, str]:
    """(«Via: Via dei Glicini | Numeri pari: Zona B | Numeri dispari: Zona D», la casella del suo lato della strada). ("", "") = non e' una tabella, o i titoli non ci sono.

    La riga da sola non diceva quale delle due zone fosse la sua, e l'AI ha preso quella dei numeri pari per il 31 (26/12/2026)."""
    celle = [c.strip() for c in righe[k].split(" | ")]
    prima = k
    while prima and len(righe[prima - 1].split(" | ")) == len(celle):
        prima -= 1
    titoli = [t.strip() for t in righe[prima].split(" | ")]
    if len(celle) < 2 or prima == k or any(re.search(r"\d", t) for t in titoli):
        return "", ""
    riga = " | ".join(f"{t}: {c}" if t else c for t, c in zip(titoli, celle))
    lati = [(c, bool(_PARI.search(pc_pagina.piano(t))), bool(_DISPARI.search(pc_pagina.piano(t)))) for t, c in zip(titoli, celle)]
    sua = next((m for p in re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(celle[0])) if (m := re.search(rf"(?<!\w){re.escape(p)}\W{{1,4}}(?:n\W{{0,2}}|numero |no\W{{0,2}}|nr\W{{0,2}})?(\d{{1,4}})\b", pc_pagina.piano(chiesto)))), None)
    if not sua or sum(p for _c, p, _d in lati) != 1 or sum(d for _c, _p, d in lati) != 1:
        return riga, ""
    return riga, next(c for c, p, d in lati if (p if int(sua[1]) % 2 == 0 else d))


def righe_sue(testo: str, chiesto: str, cosa: str, voci: list[str]) -> tuple[list[str], str]:
    """(le righe della pagina che parlano dell'utente, la voce del menu che dicono). "" = non si capisce quale."""
    righe = [" ".join(r.split()).lstrip("· ") for r in str(testo or "").split("\n")]
    sue, voci_piane = _sue_parole(chiesto, cosa), {v: pc_pagina.piano(v) for v in voci if v}
    dice = lambda r: [v for v, p in voci_piane.items() if re.search(rf"(?<!\w){re.escape(p)}(?!\w)", pc_pagina.piano(r))]  # noqa: E731
    trovate, quali = [], set()
    for k, r in enumerate(righe):
        parole = set(re.findall(r"[^\W\d_]{4,}", pc_pagina.piano(r)))
        if not (parole & sue):
            continue
        su = r
        if not dice(r):   # il nome della zona e' il titoletto sopra
            j = next((j for j in range(k - 1, max(-1, k - 25), -1) if dice(righe[j])), None)
            su = f"{righe[j]} — {r}" if j is not None and len(dice(righe[j])) == 1 else r
        titoli, lato = _con_i_titoli(righe, k, chiesto) if su == r else ("", "")
        trovate.append((titoli or su)[:300])
        quali.update(dice(lato or su))
    return list(dict.fromkeys(trovate))[:6], quali.pop() if len(quali) == 1 else ""


async def accanto(stato: dict, nome: str, a: dict, esito: str, chiesto, fai) -> str:
    """E' appena comparso il modulo, ancora vuoto, con un campo di cui l'utente ha detto «guardala tu»: l'esito, con quello che dice il sito. Una volta sola per cosa."""
    if nome not in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_elementi", "pc_browser_leggi") or a.get("serie") or esito.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")) or stato.get("modo") == "piano":
        return esito
    if not (cose := da_guardare(chiesto)):
        return esito
    mano, gia = str(a.get("mano") or 1), stato.setdefault("guardati_sul_sito", {})
    if (stato.get("moduli_a_meta") or {}).get(mano):   # c'e' gia' scritto qualcosa: andando via si perderebbe
        return esito
    elenco = elenco_visto._elenco(stato, "pc_browser_clicca", a)
    m = re.search(r"Browser di Jack, mano \d+: «[^»\n]*» \((https?://[^\s)]{1,400})\)", esito)
    for cosa in cose:
        campo = next((v for v in elenco.values() if v[0] in ("campo di testo", "menu a tendina") and _parla(v[1], cosa)), None)
        if cosa in gia or not campo or not m:
            continue
        gia[cosa] = {"righe": [], "voce": "", "campo": campo[1]}
        link = [v[1] for v in elenco.values() if v[0] == "link" and v[1] and _parla(v[1], cosa)]
        if not link:
            continue
        voci = [v for v in elenco_visto.scelte(stato, "pc_browser_clicca", a).get(pc_pagina.piano(campo[1])) or [] if v and re.search(r"\w", v)] if campo[0] == "menu a tendina" else []
        base = {k: a[k] for k in ("mano", "pc") if a.get(k)}
        davanti = stato.get("elenco_davanti")
        andata = await fai("pc_browser_clicca", {**base, "nome": link[0]})
        letta = "" if andata.startswith(("Errore", "NON ", "FERMATO", "PAUSA")) else await fai("pc_browser_leggi", dict(base))
        tornata = await fai("pc_browser_apri", {**base, "url": m[1]})
        if tornata.startswith(("Errore", "FERMATO", "PAUSA")):
            return esito
        if davanti is not None:
            stato["elenco_davanti"] = davanti
        righe, voce = righe_sue(letta, chiesto, cosa, voci)
        gia[cosa].update(righe=righe, voce=voce, tra=[v for v in voci if any(re.search(rf"(?<!\w){re.escape(pc_pagina.piano(v))}(?!\w)", pc_pagina.piano(r)) for r in righe)])
        if voce:
            messa = await fai("pc_browser_scrivi", {**base, "nome": campo[1], "testo": voce})
            if not messa.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "SENZA EFFETTO")):
                dato_rimasto.segna(stato, "pc_browser_scrivi", {**base, "nome": campo[1], "testo": voce}, messa)
                ha_risposto.segna_modulo(stato, "pc_browser_scrivi", {**base, "nome": campo[1], "testo": voce}, messa)
                return messa + f"\n(L'utente ha detto di guardare «{cosa}» sul sito: ho aperto io «{link[0][:60]}», e c'e' scritto «{righe[0]}». In «{campo[1][:50]}» ho gia' scelto «{voce}»: non cambiarla. Adesso metti gli altri dati.)"
        dice = "; ".join(f"«{r}»" for r in righe) if righe else " ".join(letta.split("\n", 1)[-1].split())[:1500]
        if dice:
            return tornata + f"\n(L'utente ha detto di guardare «{cosa}» sul sito: ho aperto io «{link[0][:60]}», e c'e' scritto: {dice}. Da qui scegli tu che cosa va in «{campo[1][:50]}».)"
        return tornata
    return esito


def fermo(stato: dict, nome: str, a: dict) -> str:
    """Sta per scegliere «Zona B», e sul sito c'e' scritto che la sua e' la C. "" = va bene. Una volta sola."""
    if nome not in ("pc_browser_scrivi", "pc_browser_clicca"):
        return ""
    voluto, campo = pc_pagina.piano(a.get("testo") or ""), pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))))
    for cosa, v in (stato.get("guardati_sul_sito") or {}).items():
        if v["voce"] and voluto and campo == pc_pagina.corto(v["campo"]) and voluto != pc_pagina.piano(v["voce"]) and not v.get("detto"):
            v["detto"] = True
            return f"NON SCRITTO: per «{cosa}» il sito dice «{v['righe'][0]}»: in «{v['campo'][:50]}» va «{v['voce']}», e c'e' gia'."
        if not v["voce"] and voluto and v.get("tra") and campo == pc_pagina.corto(v["campo"]) and voluto not in map(pc_pagina.piano, v["tra"]) and v.get("fuori", 0) < 3:   # provava anche la A e la C, che per la sua via il sito non le dice
            v["fuori"] = v.get("fuori", 0) + 1
            return f"NON SCRITTO: per «{cosa}» il sito dice «{v['righe'][0]}». In «{v['campo'][:50]}» puo' andare solo {' o '.join(f'«{t}»' for t in v['tra'][:4])}: guarda la riga e scegli quella giusta, non provarne altre."
    return ""
