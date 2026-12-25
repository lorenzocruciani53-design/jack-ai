"""«Clicca il 6», e il 6 era nell'elenco della pagina di prima; «apri …/vedi-mulo», e quell'indirizzo non esiste (25/12/2026).

Misura sui lavori mai visti, con un'AI vera. In un elenco di scuole ne ha aperta una e poi ha chiesto il 6, il 7, l'8, il 10: i numeri dell'elenco lasciato una pagina fa. Otto giri di «non c'e' il numero», e la tabella non
e' mai nata. Nel sito dei furgoni ha inventato quattro indirizzi («/vedi-mulo», «/vedi-bue»), li ha trovati vuoti, e ha detto all'utente che quei furgoni non esistono.
I link di ogni pagina vista restano a mente, coi loro numeri:
- dove():  il numero, o l'indirizzo, e' quello di un link di una pagina gia' vista: ci si torna e si clicca quello. Lo fa l'app, senza richiederlo all'AI;
- nota():  l'indirizzo non esiste e non l'ha dato nessuno: quali sono i link veri, e dove stanno.
Se nella pagina davanti c'e' un modulo con qualcosa di scritto non la si lascia. Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re
from urllib.parse import unquote, urlsplit

from . import elenco_visto, pc_pagina, per_ognuno
from .quale_riga import liscio

PAGINE = 12   # per ogni mano
_GUARDA = r"(?:vedi|guarda|scopri|apri|leggi|vai a(?:lla|l)?|scheda(?: di)?|dettagli(?: di)?|view|see|show|open|details?(?: of)?|zum?|zur|voir|ouvrir|ver|abrir)"
_NON_C_E = re.compile(r"\b(?:pagina non (?:trovata|esiste\w*|disponibile)|questa pagina non (?:c['’]?[eè]|esiste)|(?:page|site) not found|not found|404|(?:seite|page|pagina|página) (?:nicht gefunden|introuvable|no encontrada|no existe|nao encontrada|não encontrada))\b", re.IGNORECASE)


def _chi(stato: dict, a: dict) -> tuple:
    return elenco_visto._chiave("pc_browser_clicca", str(stato.get("pc_id") or ""), a)


def segna(stato: dict, chi: tuple, pagina: str, titolo: str, testo: str) -> None:
    """L'elenco intero di una pagina, appena arrivato."""
    voci = {v["i"]: v for v in per_ognuno.dell_elenco(testo) if v["t"] in ("link", "pulsante")}
    if not pagina.startswith("http") or not voci:
        return
    pagine = stato.setdefault("pagine_link", {}).setdefault(chi, {})
    pagine.pop(pagina, None)
    pagine[pagina] = {"titolo": titolo[:120], "voci": voci}
    while len(pagine) > PAGINE:
        pagine.pop(next(iter(pagine)))


def _altre(stato: dict, chi: tuple) -> list[tuple[str, dict]]:
    """Le pagine gia' viste da quella mano, dall'ultima; senza quella che ha davanti."""
    qui = (stato.get("dove_pc") or {}).get(chi) or ""
    return [(u, p) for u, p in reversed(((stato.get("pagine_link") or {}).get(chi) or {}).items()) if u != qui]


def _modulo_scritto(stato: dict, chi: tuple) -> bool:
    """Davanti c'e' qualcosa di scritto da Jack: a cambiare pagina si perderebbe."""
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    return any(v[0] in ("campo di testo", "area di testo") and v[2] and any(pc_pagina.corto(v[2])[:40] == pc_pagina.corto(s)[:40] for s in stato.get("scritti_pc") or []) for v in elenco.values())


def _parole(testo: str) -> list[str]:
    return re.findall(r"[^\W_]{2,}", liscio(testo))


def _stesso(detto: list[str], voce: dict) -> int:
    """Quanto l'ultimo pezzo dell'indirizzo e' il nome di quel link: 2 = proprio lui, 1 = le parole ci sono tutte, 0 = un altro."""
    nomi = [_parole(n) for n in (voce["n"], voce["g"], f"{voce['n']} {voce['g']}", re.sub(rf"(?i)^{_GUARDA}\s+", "", voce["n"])) if n]
    corti = ["".join(n) for n in nomi]
    if "".join(detto) in corti:
        return 2
    buone = {p for p in detto if len(p) >= 4}
    return int(len(buone) >= 2 and any(buone <= set(n) for n in nomi))


def _inventato(stato: dict, url: str) -> bool:
    """Quell'indirizzo non l'ha scritto l'utente, e non si e' visto in nessuna pagina."""
    nudo = re.sub(r"(?i)^https?://(?:www\.)?", "", url).rstrip("/").lower()
    detti = [stato.get("richiesta_intera"), stato.get("chiesto"), stato.get("user_message"), *(m.get("content") for m in (stato.get("messages") or [])[-12:] if isinstance(m, dict) and m.get("role") == "user")]
    dopo = re.compile(re.escape(nudo) + r"(?![\w/-])")
    viste = (u for pagine in (stato.get("pagine_link") or {}).values() for u in pagine)
    if any(nudo == re.sub(r"(?i)^https?://(?:www\.)?", "", u).rstrip("/").lower() for u in viste):
        return False
    return not any(dopo.search(str(t).lower()[:60_000]) for t in [*detti, *(stato.get("letti_pc") or [])[-30:]] if isinstance(t, str))


def dove(stato: dict, nome: str, a: dict) -> tuple[str, dict, str] | None:
    """(la pagina dove tornare, "" se e' gia' davanti; il link da cliccare; che cosa dire all'AI). None = si fa quello che ha chiesto."""
    if not isinstance(a, dict) or a.get("serie") or nome not in ("pc_browser_clicca", "pc_browser_apri") or not stato.get("pagine_link"):
        return None
    chi = _chi(stato, a)
    trovato = _dal_numero(stato, chi, a) if nome == "pc_browser_clicca" else _dall_etichetta(stato, chi, a) or _dall_indirizzo(stato, chi, a)
    if not trovato or trovato[0] and _modulo_scritto(stato, chi):
        return None
    pagina, voce, perche = trovato
    return pagina, {**{k: v for k, v in a.items() if k in ("mano", "pc", "spiegazione")}, "mano": a.get("mano") or 1, "numero": voce["i"], "nome": voce["n"] + (f" (di: {voce['g']})" if voce["g"] else "")}, perche


def _dal_numero(stato: dict, chi: tuple, a: dict) -> tuple[str, dict, str] | None:
    numero, elenco = elenco_visto._intero(a.get("numero")), (stato.get("elenchi_pc") or {}).get(chi) or {}
    if not numero or numero in elenco or any(a.get(k) for k in ("testo", "voce", "x")):
        return None
    detto = pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))))
    if detto and any(pc_pagina.corto(v[1]) == detto for v in elenco.values()):   # il nome e' di qui: ha sbagliato solo il numero
        return None
    for pagina, p in _altre(stato, chi):
        if (voce := p["voci"].get(numero)) and (not detto or detto in (pc_pagina.corto(voce["n"]), pc_pagina.corto(voce["g"]), pc_pagina.corto(f"{voce['n']} {voce['g']}"))):
            return pagina, voce, f"il numero {numero} era nell'elenco di «{p['titolo'] or pagina}», la pagina di prima: ci sono tornato"
    return None


_ETICHETTA = re.compile(r"(?P<n>.{1,160}?)\s?\(di: (?P<g>.{1,160})\)\s?")


def _dall_etichetta(stato: dict, chi: tuple, a: dict) -> tuple[str, dict, str] | None:
    """Apri «Vai alla scheda (di: Liceo del Colle)»: e' il nome di un link com'e' scritto nell'elenco, non una cosa da cercare su internet. Cercate cinque schede, una per una (26/12/2026)."""
    m = _ETICHETTA.fullmatch(" ".join(str(a.get("cosa") or a.get("url") or "").split()))
    if not m:
        return None
    n, g, qui = pc_pagina.corto(m["n"]), pc_pagina.corto(m["g"]), (stato.get("dove_pc") or {}).get(chi) or ""
    pagine = (((stato.get("pagine_link") or {}).get(chi)) or {}).items()
    for pagina, p in [*((u, p) for u, p in pagine if u == qui), *_altre(stato, chi)]:
        if suoi := [v for v in p["voci"].values() if pc_pagina.corto(v["n"]) == n and v["g"] and pc_pagina.corto(v["g"]) == g]:
            return ("" if pagina == qui else pagina), suoi[0], f"«{m['g'][:80]}» e' un link di «{p['titolo'] or pagina}»: ho cliccato quello"
    return None


def gia_letta(stato: dict, nome: str, a: dict) -> str:
    """Quella pagina l'ha letta l'app un attimo fa, nel giro di tutte: ecco che cosa c'e' scritto, senza riaprirla. "" = non l'aveva letta, o la vuole proprio aprire (la seconda volta passa)."""
    lette = stato.get("ognuno_pagine") or {}
    if not lette or nome != "pc_browser_apri" or not isinstance(a, dict) or a.get("serie"):
        return ""
    cosa = " ".join(str(a.get("cosa") or a.get("url") or "").split())
    nudo = lambda u: re.sub(r"(?i)^https?://(?:www\.)?", "", u).rstrip("/").lower()  # noqa: E731
    m = _ETICHETTA.fullmatch(cosa)
    nomi = {liscio(x) for x in ((m["g"], m["n"], f"{m['n']} {m['g']}") if m else (cosa,))}
    url = next((u for u, (n, _t) in lette.items() if nudo(u) == nudo(cosa) or liscio(n) in nomi), "")
    dette = stato.setdefault("ognuno_ridette", set())
    if not url or url in dette:
        return ""
    dette.add(url)
    altre = [n for u, (n, _t) in lette.items() if u != url][:12]
    return (f"NON RIAPERTA: «{lette[url][0]}» l'ho gia' letta un attimo fa, nel giro di tutte. C'e' scritto:\n{lette[url][1]}"
            + (f"\n(Ho gia' letto anche {', '.join(f'«{n}»' for n in altre)}: quello che c'e' scritto l'hai sopra.)" if altre else "")
            + "\nVai avanti col lavoro con questi dati. Se li' devi premere o compilare qualcosa, rifai la stessa chiamata e la apro.")


def _dall_indirizzo(stato: dict, chi: tuple, a: dict) -> tuple[str, dict, str] | None:
    url = " ".join(str(a.get("url") or a.get("cosa") or "").split())
    if " " in url or not re.search(r"\.[a-z]{2,}(?::\d+)?/[^\s]", url, re.IGNORECASE):
        return None
    intero = url if re.match(r"(?i)https?://", url) else "https://" + url
    try:
        pezzi = urlsplit(intero)
        casa, ultimo = elenco_visto._casa(pezzi.netloc), unquote(pezzi.path.rstrip("/").rsplit("/", 1)[-1])
    except ValueError:
        return None
    detto = _parole(re.sub(r"(?i)\.(?:html?|php|aspx?)$", "", ultimo).replace("-", " ").replace("_", " "))
    if not detto or pezzi.query or not _inventato(stato, url):
        return None
    qui = (stato.get("dove_pc") or {}).get(chi) or ""
    pagine = ((stato.get("pagine_link") or {}).get(chi) or {}).items()
    for pagina, p in [*((u, p) for u, p in pagine if u == qui), *_altre(stato, chi)]:
        if elenco_visto._casa(urlsplit(pagina).netloc) != casa:
            continue
        voti = [(_stesso(detto, v), v) for v in p["voci"].values() if v["t"] == "link"]
        migliore = max((n for n, _v in voti), default=0)
        giusti = [v for n, v in voti if n == migliore]
        if migliore and len({(v["n"], v["g"]) for v in giusti}) == 1:
            return ("" if pagina == qui else pagina), giusti[0], f"l'indirizzo «{ultimo[:60]}» non l'ha dato nessuno: in «{p['titolo'] or pagina}» c'e' il link «{giusti[0]['g'] or giusti[0]['n']}», e ho cliccato quello"
    return None


def nota(stato: dict, nome: str, a: dict, esito: str) -> str:
    """La pagina non c'e', e l'indirizzo se l'era inventato: dove sono i link veri di quel sito."""
    if nome != "pc_browser_apri" or not isinstance(a, dict) or not _NON_C_E.search(esito[:3000]):
        return ""
    chi, url = _chi(stato, a), str(a.get("url") or a.get("cosa") or "")
    try:
        casa = elenco_visto._casa(urlsplit(url if re.match(r"(?i)https?://", url) else "https://" + url).netloc)
        pagine = [(u, p) for u, p in _altre(stato, chi) if elenco_visto._casa(urlsplit(u).netloc) == casa]
    except ValueError:
        return ""
    ricche = [(u, p, per_ognuno.gruppo(list(p["voci"].values()))) for u, p in pagine]
    u, p, g = max(ricche, key=lambda x: len(x[2]), default=("", {}, []))
    if len(g) < 3 and pagine and (link := [v for v in pagine[0][1]["voci"].values() if v["t"] == "link"]):   # non e' un elenco di schede: i link dell'ultima pagina
        return (f"\n(Quell'indirizzo non esiste: l'hai inventato tu. I link veri di «{pagine[0][1]['titolo'] or pagine[0][0]}» ({pagine[0][0]}) sono: " + ", ".join(f"«{(v['g'] or v['n'])[:60]}»" for v in link[:14])
                + ". Si parte da quelli, con pc_browser_clicca.)")
    if len(g) < 3:
        return "\n(Quell'indirizzo non esiste. Non inventare gli indirizzi: si parte dai link che si vedono, con pc_browser_clicca.)"
    nomi = [v["g"] or v["n"] for v in g]
    return (f"\n(Quell'indirizzo non esiste, e non vuol dire che la cosa non ci sia: l'indirizzo l'hai inventato tu. I link veri sono in «{p['titolo'] or u}» ({u}): {', '.join(f'«{n[:60]}»' for n in nomi[:12])}. "
            f"Per leggerne piu' d'una: {per_ognuno.NOME} " + json.dumps({"dove": "browser", "mano": int(chi[2]) if str(chi[2]).isdigit() else 1, "fai": "leggi", "voci": nomi[:12]}, ensure_ascii=False) + ": all'elenco ci torna da solo.)")
