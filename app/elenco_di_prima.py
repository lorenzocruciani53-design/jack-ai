"""«Clicca il 6», e il 6 era nell'elenco della pagina di prima; «apri …/vedi-mulo», e quell'indirizzo non esiste (25/12/2026).

Misura sui lavori mai visti, con un'AI vera. In un elenco di scuole ne ha aperta una e poi ha chiesto il 6, il 7, l'8, il 10: i numeri dell'elenco lasciato una pagina fa. Otto giri di «non c'e' il numero», e la tabella non
e' mai nata. Nel sito dei furgoni ha inventato quattro indirizzi («/vedi-mulo», «/vedi-bue»), li ha trovati vuoti, e ha detto all'utente che quei furgoni non esistono.
I link di ogni pagina vista restano a mente, coi loro numeri:
- dove():  il numero, o l'indirizzo, e' quello di un link di una pagina gia' vista: ci si torna e si clicca quello. Lo fa l'app, senza richiederlo all'AI;
- nota():  l'indirizzo non esiste e non l'ha dato nessuno: quali sono i link veri, e dove stanno.
Se nella pagina davanti c'e' un modulo con qualcosa di scritto non la si lascia. Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import difflib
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
    vecchia = pagine.pop(pagina, None) or {}
    pagine[pagina] = {"titolo": titolo[:120], "voci": voci, "da": vecchia.get("da") or ""}
    pagine[pagina]["campi"] = [(v[0], v[1]) for v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).values() if v[0] not in ("link", "pulsante") and v[1]][:120]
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
    if not isinstance(a, dict) or a.get("serie") or nome not in ("pc_browser_clicca", "pc_browser_apri", "pc_browser_scrivi") or not stato.get("pagine_link"):
        return None
    chi = _chi(stato, a)
    if campo := _un_campo(stato, chi, nome, a):
        return campo
    if nome == "pc_browser_scrivi":
        return None
    if nome == "pc_browser_clicca" and (stato.get("moduli_a_meta") or {}).get(str(a.get("mano") or 1)):   # qui c'e' una spunta non ancora salvata
        return None
    trovato = _dal_numero(stato, chi, a) or _dal_nome(stato, chi, a) if nome == "pc_browser_clicca" else _dall_etichetta(stato, chi, a) or _dall_indirizzo(stato, chi, a)
    if not trovato or trovato[0] and _modulo_scritto(stato, chi):
        return None
    pagina, voce, perche = trovato
    if voce["t"] == "scelta":
        return pagina, {**{k: v for k, v in a.items() if k in ("mano", "pc", "spiegazione")}, "mano": a.get("mano") or 1, "nome": f"scelta: {voce['n']}"}, perche
    return pagina, {**{k: v for k, v in a.items() if k in ("mano", "pc", "spiegazione")}, "mano": a.get("mano") or 1, "numero": voce["i"], "nome": voce["n"] + (f" (di: {voce['g']})" if voce["g"] else "")}, perche


def _gia_scritto(stato: dict, a: dict) -> bool:
    """Quello che vuole scrivere l'ha gia' scritto: «4417» in «Numero dell'ordine», e la pagina davanti e' proprio quell'ordine. Rimandarlo indietro lo faceva ricominciare (27/12/2026)."""
    detto = pc_pagina.corto(a.get("testo")) if isinstance(a.get("testo"), str) else ""
    return bool(detto) and any(pc_pagina.corto(s) == detto for s in stato.get("scritti_pc") or [])


_SI_RIEMPIE = ("campo di testo", "area di testo", "menu a tendina")


def _un_campo(stato: dict, chi: tuple, nome: str, a: dict) -> tuple[str, dict, str] | None:
    """«In quanti siete?» voluto mentre davanti ci sono le quote: sta in «Iscriviti», gia' vista. L'app diceva di tornarci, e un'AI ci ha messo due domande ogni volta (27/12/2026). Solo un campo da riempire."""
    if nome == "pc_browser_apri" or a.get("x") or _gia_scritto(stato, a) or (stato.get("moduli_a_meta") or {}).get(str(a.get("mano") or 1)) or not (trovata := _altrove(stato, chi, a)) or trovata[2]["t"] not in _SI_RIEMPIE or _modulo_scritto(stato, chi):
        return None
    pagina, p, voce = trovata
    return pagina, {**{k: v for k, v in a.items() if k != "numero"}, "mano": a.get("mano") or 1, "nome": voce["n"]}, f"«{voce['n'][:60]}» non era in questa pagina: sta in «{p['da'] or p['titolo'] or pagina}», e ci sono tornato io"


def gia_dentro(stato: dict, mano, passo: dict) -> str:
    """Il primo gesto della fila e' il link che ha portato proprio qui: «Cambia l'ordine», e la pagina davanti e' quella che ha aperto. Un'AI l'ha ricliccato otto volte, e la fila non partiva mai (27/12/2026). "" = no."""
    a = {"mano": mano or 1, "nome": passo.get("nome")}
    if passo.get("fai") != "clicca" or not isinstance(a["nome"], str) or passo.get("testo") or not stato.get("pagine_link"):
        return ""
    chi, detto = _chi(stato, a), pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a["nome"])))
    qui = ((stato.get("pagine_link") or {}).get(chi) or {}).get((stato.get("dove_pc") or {}).get(chi) or "") or {}
    c_e = any(pc_pagina.corto(v[1]) == detto for v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).values())
    return str(qui["da"]) if len(detto) >= 3 and not c_e and qui.get("da") and pc_pagina.corto(qui["da"]) == detto else ""


def di_passaggio(stato: dict, mano, nome: str, a: dict, esito: str) -> None:
    """In una fila, «clicca Cambia l'ordine» e subito dopo «clicca Consegne»: della pagina di mezzo l'AI non ha visto niente."""
    if nome == "pc_browser_clicca" and (m := re.search(r"adesso sei su «[^»\n]{0,200}» \((https?://[^\s)]{1,500})\)", esito[:1500])):
        stato.setdefault("passate_di_fila", {})[str(mano or 1)] = (m[1], pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))[:60])


def mai_guardata(stato: dict, mano, passo: dict) -> tuple[str, str] | None:
    """(indirizzo, che cosa dire): vuole un campo, qui non ce n'e' nessuno, e un attimo prima e' passato per una pagina senza guardarla. Un'AI ha cercato «cemento» per dieci giri nella pagina delle consegne (27/12/2026).
    Una volta sola."""
    mano = str(mano or 1)
    m = _TIPO_DETTO.match(str(passo.get("nome") or ""))
    if not (passata := (stato.get("passate_di_fila") or {}).get(mano)) or not (m or passo.get("fai") == "scrivi" or passo.get("cerca")):
        return None
    chi = _chi(stato, {"mano": int(mano) if mano.isdigit() else 1})
    url, nome = passata
    qui, elenco = (stato.get("dove_pc") or {}).get(chi) or "", (stato.get("elenchi_pc") or {}).get(chi) or {}
    if url == qui or url in ((stato.get("pagine_link") or {}).get(chi) or {}) or not elenco or any(v[0] in (*_SI_RIEMPIE, "casella", "scelta") for v in elenco.values()):
        return None
    stato["passate_di_fila"].pop(mano, None)
    return url, f"qui di campi non ce n'e'. Sei passato da «{nome}» senza guardarla, e ci sono tornato io: i campi veri sono questi, rifai la fila coi loro nomi"


def torna(stato: dict, mano, passo: dict) -> tuple[str, str] | None:
    """(la pagina, che cosa dire) quando il primo gesto di una fila parla di una cosa che sta in una pagina gia' vista. Si torna li' e basta: a premere ci pensa la fila, coi suoi controlli."""
    a = {"mano": mano or 1, "nome": passo.get("nome")}
    if not isinstance(passo.get("nome"), str) or not stato.get("pagine_link") or _gia_scritto(stato, passo):
        return None
    chi = _chi(stato, a)
    if (stato.get("moduli_a_meta") or {}).get(str(a["mano"])) or not (trovata := _altrove(stato, chi, a)) or _modulo_scritto(stato, chi):
        return None
    pagina, p, voce = trovata
    return pagina, f"«{voce['n'][:60]}» non era in questa pagina: sta in «{p['da'] or p['titolo'] or pagina}», e ci sono tornato io"


def _dal_numero(stato: dict, chi: tuple, a: dict) -> tuple[str, dict, str] | None:
    numero, elenco = elenco_visto._intero(a.get("numero")), (stato.get("elenchi_pc") or {}).get(chi) or {}
    if not numero or numero in elenco or any(a.get(k) for k in ("testo", "voce", "x")):
        return None
    detto = pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))))
    if detto and any(pc_pagina.corto(v[1]) == detto for v in elenco.values()):   # il nome e' di qui: ha sbagliato solo il numero
        return None
    from . import ha_risposto   # solo qui: si appoggia a tante altre
    for pagina, p in _altre(stato, chi):
        if (voce := p["voci"].get(numero)) and not (voce["t"] == "pulsante" and ha_risposto.finale(voce["n"])) and (not detto or detto in (pc_pagina.corto(voce["n"]), pc_pagina.corto(voce["g"]), pc_pagina.corto(f"{voce['n']} {voce['g']}"))):
            return pagina, voce, f"il numero {numero} era nell'elenco di «{p['titolo'] or pagina}», la pagina di prima: ci sono tornato"
    return None


def _altrove(stato: dict, chi: tuple, a: dict) -> tuple[str, dict, dict] | None:
    """(pagina, quella pagina, la voce) di una cosa detta per nome che qui non c'e', e in un'altra pagina gia' vista si'. Una sola: se no non si sa."""
    detto = pc_pagina.corto(pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))))
    elenco = (stato.get("elenchi_pc") or {}).get(chi) or {}
    if len(detto) < 3 or not elenco or any(detto in pc_pagina.corto(v[1]) or pc_pagina.corto(v[1]) == detto for v in elenco.values()):
        return None
    trovate = {}
    for pagina, p in _altre(stato, chi):
        voce = next((v for v in p["voci"].values() if detto in (pc_pagina.corto(v["n"]), pc_pagina.corto(f"{v['n']} {v['g']}"))), None) or next(({"t": t, "n": n, "g": "", "i": 0} for t, n in p.get("campi") or () if pc_pagina.corto(n) == detto), None)
        if voce:
            trovate.setdefault(pagina.split("?")[0].split("#")[0], (pagina, p, voce))   # la stessa pagina, con e senza codice nell'indirizzo: quella vista per ultima
    return next(iter(trovate.values())) if len(trovate) == 1 else None if trovate else _quasi(stato, chi, a, detto, elenco)


_TIPO_DETTO = re.compile(r"(?i)\s*(?:\d{1,3}\.\s*)?(menu a tendina|campo di testo|area di testo|casella|scelta)\s*:")


def _quasi(stato: dict, chi: tuple, a: dict, detto: str, elenco: dict) -> tuple[str, dict, dict] | None:
    """«menu a tendina: In quanti sono?», e nella pagina di prima c'e' «In quanti siete?»: e' quello, detto a memoria. Rifiutato, l'AI ci ha riprovato e si e' persa (AI vera, 27/12/2026).
    Solo se dice che campo e', ed e' l'unico di quel tipo che gli somiglia fra le pagine viste."""
    m = _TIPO_DETTO.match(str(a.get("nome") or ""))
    if not m or len(detto) < 8:
        return None
    tipo = m[1].lower()
    simile = lambda n: len(n) >= 8 and n[:4] == detto[:4] and difflib.SequenceMatcher(None, n, detto).ratio() >= (0.7 if n[:8] == detto[:8] else 0.78)  # noqa: E731
    if any(v[0] == tipo and simile(pc_pagina.corto(v[1])) for v in elenco.values()):
        return None
    trovati = {pagina.split("?")[0].split("#")[0] + "|" + pc_pagina.corto(n): (pagina, p, {"t": t, "n": n, "g": "", "i": 0}) for pagina, p in reversed(_altre(stato, chi)) for t, n in p.get("campi") or () if t == tipo and simile(pc_pagina.corto(n))}
    return next(iter(trovati.values())) if len(trovati) == 1 else None


_AVANTI = re.compile(r"\W*(?:avanti|continua|prosegui|next|continue|weiter|suivant|continuer|siguiente|continuar|proximo|avancar)\W*")


def _solo_avanti(stato: dict, p: dict, nome: str) -> bool:
    """«Avanti» del modulo lasciato un attimo per guardare le quote. Il PC ci tornava da solo e lo premeva, senza passare dai controlli: «In quanti siete?» era ancora 1, e l'iscrizione usciva per una persona su tre
    (AI vera, 27/12/2026). Solo se quella pagina ha qualcosa da riempire, e se non l'ha gia' premuto: il passo dopo si perderebbe."""
    if not _AVANTI.fullmatch(liscio(nome)) or not any(t in _SI_RIEMPIE for t, _n in p.get("campi") or ()):
        return False
    return pc_pagina.corto(nome) not in (stato.get("premuti") or ())


def _dal_nome(stato: dict, chi: tuple, a: dict) -> tuple[str, dict, str] | None:
    """«sabato 9 gennaio» cliccato mentre davanti c'e' il riepilogo: sta nella pagina del giorno, vista due gesti fa (26/12/2026). Si torna li' da soli solo per un link o una scelta: un pulsante che
    salva, o una casella che col secondo clic si toglie, no."""
    if any(a.get(k) for k in ("testo", "voce", "x")) or not (trovata := _altrove(stato, chi, a)):
        return None
    pagina, p, voce = trovata
    if voce["t"] not in ("link", "scelta") and not (voce["t"] == "pulsante" and _solo_avanti(stato, p, voce["n"])):
        return None
    return pagina, voce, f"«{voce['n'][:60]}» non era in questa pagina: sta in «{p['da'] or p['titolo'] or pagina}», e ci sono tornato io"


def dov_e(stato: dict, nome: str, a: dict, esito: str) -> str:
    """Il pulsante, la casella o il campo che ha chiesto sta in un'altra pagina gia' vista: quale, e come ci si torna. "" = non si sa."""
    if nome not in ("pc_browser_clicca", "pc_browser_scrivi") or not isinstance(a, dict) or not str(esito).startswith("Errore") or "l'hai gia' premuto" in str(esito)[:600]:   # «Conferma le modifiche», gia' fatto: tornando lo rifarebbe
        return ""
    chi = _chi(stato, a)
    if not (trovata := _altrove(stato, chi, a)):
        return ""
    pagina, p, voce = trovata
    if voce["t"] in _SI_RIEMPIE and _gia_scritto(stato, a):
        return f"\n(«{voce['n'][:60]}» l'hai gia' riempito, nella pagina di prima, e ti ha portato qui: sei gia' oltre. Non tornare indietro, vai avanti con quello che c'e' in questa pagina.)"
    link = next((f"«{v[1]}» (numero {n})" for n, v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).items() if v[0] == "link" and p.get("da") and pc_pagina.corto(v[1]) == pc_pagina.corto(p["da"])), "")
    come = f"clicca {link}" if link else "pc_browser_apri " + json.dumps({"url": pagina, "mano": int(chi[2]) if str(chi[2]).isdigit() else 1}, ensure_ascii=False)
    return f"\n(«{voce['n'][:60]}» non e' in questa pagina: e' {'una' if voce['t'] in ('casella', 'scelta', 'area di testo') else 'un'} {voce['t']} di «{(p['da'] or p['titolo'] or pagina)[:80]}», che hai gia' visto. Se quello che volevi fare li' non e' ancora fatto, tornaci: {come}.)"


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


_NON_TROVATO = re.compile(r"Nessun pulsante, link o campo con «|Non c'è niente con «")
IN_TUTTO = 60   # voci: oltre, l'elenco intero costa piu' di una domanda
A_VUOTO, BASTA = 3, 5   # parole cercate nella stessa pagina e mai trovate fra i pulsanti: alla terza il testo lo legge tutto l'app, dalla quinta non si cerca piu'
_ALTRE_PAROLE = "Altre parole qui non servono: se quello che ti serve c'e', rispondi adesso; se no apri un'altra pagina di quel sito, o cerca altrove"


def non_piu(stato: dict, nome: str, a: dict) -> str:
    """La stessa pagina, gia' letta tutta, e ci cerca ancora parole. Un'AI piccola, sul sito di un cinema: sedici ricerche di fila, cinque minuti (30/12/2026). "" = si puo' cercare."""
    if nome != "pc_browser_elementi" or not isinstance(a, dict) or not a.get("cerca") or a.get("serie"):
        return ""
    quante, tutta = (stato.get("a_vuoto_qui") or {}).get((stato.get("dove_pc") or {}).get(_chi(stato, a)) or "", (0, False))
    return f"NON CERCATO: in questa pagina hai gia' cercato {quante} parole che non sono di nessun pulsante, e quello che c'e' scritto l'hai gia' tutto qui sopra. {_ALTRE_PAROLE}." if tutta and quante >= BASTA - 1 else ""


async def tutto_l_elenco(stato: dict, nome: str, a: dict, esito: str, gesto) -> str:
    """Ha cercato «data consegna» in un modulo che non ha mai letto intero, e non c'e': l'elenco glielo da' l'app, una volta per pagina. Un'AI ci ha fatto sei ricerche di fila (27/12/2026)."""
    if nome != "pc_browser_elementi" or not isinstance(a, dict) or not a.get("cerca") or a.get("serie") or not _NON_TROVATO.search(esito[:1500]):
        return ""
    if passata := mai_guardata(stato, a.get("mano"), {"cerca": a["cerca"]}):
        vista = await gesto("pc_browser_apri", {k: v for k, v in a.items() if k in ("mano", "pc")} | {"url": passata[0]})
        if not vista.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
            return f"\n\n({passata[1][0].upper()}{passata[1][1:]}.)\n{vista[:9000]}"
    pagina = (stato.get("dove_pc") or {}).get(_chi(stato, a)) or ""
    viste, cercate = stato.setdefault("viste_intere", set()), stato.setdefault("a_vuoto_qui", {})
    quante, tutta = cercate.get(pagina, (0, False))
    cercate[pagina] = (quante + 1, tutta)
    if pagina and quante + 1 == A_VUOTO:
        letto = await gesto("pc_browser_leggi", {k: v for k, v in a.items() if k in ("mano", "pc")})
        if not letto.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
            cercate[pagina] = (quante + 1, "… (parte 1 di " not in letto)
            return f"\n\n(Qui hai gia' cercato {A_VUOTO} parole che non sono di nessun pulsante: questo e' il testo della pagina. {_ALTRE_PAROLE}.)\n{letto}"
    if not pagina or pagina in viste:
        return ""
    viste.add(pagina)
    intero = await gesto(nome, {k: v for k, v in a.items() if k in ("mano", "pc")} | {"tutta": True})
    if intero.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")) or not 1 <= len(re.findall(r"(?m)^\d{1,3}\. ", intero)) <= IN_TUTTO:
        return ""
    return f"\n\nQuello che c'e' in questa pagina, tutto: scegli da qui.\n{intero[:9000]}"


def nota(stato: dict, nome: str, a: dict, esito: str) -> str:
    """La pagina non c'e', e l'indirizzo se l'era inventato: dove sono i link veri di quel sito."""
    if isinstance(a, dict) and nome in ("pc_browser_clicca", "pc_browser_scrivi"):
        if nome == "pc_browser_clicca" and not esito.startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):   # quale link ha portato qui
            suoi = (stato.get("pagine_link") or {}).get(_chi(stato, a)) or {}
            qui, detto = (stato.get("dove_pc") or {}).get(_chi(stato, a)) or "", pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
            if qui in suoi and detto and any(v["t"] == "link" and pc_pagina.corto(v["n"]) == pc_pagina.corto(detto) for u, p in suoi.items() if u != qui for v in p["voci"].values()):
                suoi[qui]["da"] = suoi[qui].get("da") or detto[:80]
        return dov_e(stato, nome, a, esito)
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
