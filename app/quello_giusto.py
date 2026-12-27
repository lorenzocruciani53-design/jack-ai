"""La bici 12, non la 1 (25/12/2026).

Provando Jack con un'AI vera: «Bici 12, catena rotta: mettila in riparazione». Nel menu a tendina si leggevano solo le prime dieci bici, e la 12 non c'era: l'AI ha scelto la prima, «1 - City
uomo, grigia», ha risposto «Si'» alla finestra che chiedeva «Mandare in riparazione la bici 1?», e ha detto che la 12 era a posto. Una persona ha due occasioni per accorgersene, e qui
diventano tre, tutte con le regole e senza AI:

- fermo():     sta per scegliere una voce, o una riga, che ha un altro numero (o un altro nome) da quello che ha detto l'utente; oppure sta per dire «Si'» a una finestra che parla di un altro;
- segna():     nella tabella e' cambiata una riga che non c'entra, e quella dell'utente e' rimasta com'era: glielo si dice subito;
- rimasta():   sta per rispondere e la riga sbagliata e' ancora cambiata.

E una quarta: in un campo c'e' gia' quello che ha detto l'utente («mercoledi' 13 gennaio»), la pagina rifiuta per un altro motivo, e l'AI prova a cambiare quello («lunedi' 11»): non si tocca (_gia_giusto).

Se l'AI insiste con lo stesso gesto passa: puo' avere le sue ragioni («dagliene un'altra libera»)."""
from __future__ import annotations

import difflib
import re

from . import elenco_visto, parole_pc, pc_pagina
from .quale_riga import liscio

_NUMERO_SEGNO = r"(?:(?:numero|num\.?|n[.°ºr]\.?|nr\.?|no\.|number|nummer|n[uú]mero|num[eé]ro|#)\s{0,2})?"
_NON_UN_PEZZO = (r"(?![\w%€$]|[.,:/]\d|\s?(?:euro|eur\b|€|\$|%|per\s?cento|giorn|or[ae]\b|minut|second|mes[ei]\b|ann[oi]\b|settiman|nott[ei]\b|volt[ae]\b|person|post[oi]\b|km\b|kg\b|gr?\b|cm\b|mm\b|pezz|copi[ae]\b|"
                 r"days?\b|hours?\b|nights?\b|weeks?\b|months?\b|years?\b|people|tage?\b|stunden|n[aä]chte|jours?\b|heures?\b|nuits?\b|d[ií]as?\b|horas?\b|noches?\b))")
_NOME_E_NUMERO = re.compile(rf"(?<![\w.])(?P<nome>[^\W\d_]{{3,20}})\s{{1,3}}{_NUMERO_SEGNO}(?P<n>\d{{1,7}}){_NON_UN_PEZZO}", re.I)
_E_ANCHE = re.compile(rf"\s{{0,3}}(?:,|\b(?:ed?|o|oppure|and|or|und|oder|et|ou|y)\b)\s{{0,3}}(?P<n>\d{{1,7}}){_NON_UN_PEZZO}", re.I)
# Davanti a un numero non dicono di che cosa e'.
_NON_NOMI = frozenset("""alle dalle delle dopo prima entro verso ore ora per con fra tra sono siamo circa almeno massimo minimo solo soli altri altre altro primi prime ultimi ultime oltre meno piu tutti tutte euro eur totale
                      prezzo costa costano vale numero sul sulla nel nella dal dalla del della anno eta age year versione windows word excel office android ios the for and with from about around only last first next least most
                      total price number version until after before von bis mit nur letzte erste nach vor uhr zirka etwa les des aux avec dans vers apres avant seulement los las con por para sobre desde hasta solo
                      gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre january february march april may june july august september october november december
                      januar februar marz mai juni juli oktober dezember janvier fevrier mars avril juin juillet aout septembre octobre decembre enero febrero abril mayo junio julio septiembre octubre noviembre diciembre""".split())
_UN_NUMERO = re.compile(r"(?<![\w.,:/€$-])(\d{1,7})(?![\w%€$]|[.,:/]\d)")
_SI = re.compile(r"(?i)^\W*(?:s[iì]|yes|ok|okay|ja|oui|s[ií]|sim|conferm\w*|confirm\w*|best[aä]tig\w*|proced\w*|continu\w*|weiter|avanti|next|fatto|done|registra\w*|salva\w*|save|speichern|elimina\w*|delete|cancella\w*|"
                 r"togli\w*|remove|manda\w*|invia\w*|send|senden|prenota\w*|book|applica|apply|accetta|accept)\b")
_NO = re.compile(r"(?i)^\W*(?:no|nein|non|n[aã]o|annulla\w*|cancel|abbrechen|annuler|cancelar|indietro|back|zur[uü]ck|retour|volver|voltar|chiudi|close)\b")
# «Dagliene un'altra libera»: qui un numero diverso e' proprio quello che vuole.
_UN_ALTRO = re.compile(r"(?i)\bun[ao]?['’ ]?\s?altr[ao]\b|\baltr[aoie] (?:liber|disponibil|ugual)\w*|\bal posto (?:suo|della?|del)\b|\bscambi\w*|\bsostitu\w*|\banother\b|\binstead\b|\bswap\b|\breplace\w*|\bandere[snrm]?\b|\btausch\w*|\bun autre\b|\bune autre\b|"
                       r"\b[eé]chang\w*|\botr[oa]\b|\bcambia(?:la|lo|re)? con\b|\boutr[oa]\b")
_CHI_CLICCA = ("pc_clicca_elemento", "pc_scrivi_testo", "pc_browser_clicca", "pc_browser_scrivi")
_RIGHE = ("riga", "voce di elenco", "voce", "scelta", "link")


def numeri_detti(testo) -> list[tuple[str, str]]:
    """«Bici 12 e 7, camera n. 3» -> [("bici", "12"), ("bici", "7"), ("camera", "3")]. Le ore, i giorni, i soldi e le quantita' no."""
    fuori, testo = [], str(testo or "")[:6000]
    for m in _NOME_E_NUMERO.finditer(testo):
        nome = liscio(m["nome"])
        if nome in _NON_NOMI:
            continue
        fuori.append((nome, str(int(m["n"]))))
        dopo = m.end()
        while len(fuori) < 60 and (altro := _E_ANCHE.match(testo, dopo)):
            fuori.append((nome, str(int(altro["n"]))))
            dopo = altro.end()
        if len(fuori) >= 60:
            break
    return list(dict.fromkeys(fuori))


def stessa_cosa(a: str, b: str) -> bool:
    """«bici» e «bicicletta», «camera» e «camere»."""
    if a == b:
        return True
    corta, lunga = sorted((a, b), key=len)
    insieme = next((i for i, (x, y) in enumerate(zip(corta, lunga)) if x != y), len(corta))
    return insieme >= 4 and len(corta) - insieme <= 1


def _numeri(testo) -> set[str]:
    return {str(int(n)) for n in _UN_NUMERO.findall(str(testo or "")[:3000])}


def _numero_della_voce(voce: str) -> str:
    """«12 - City donna», «Bici 12», «n. 12»: il numero che la distingue. "" = non ne ha uno solo."""
    voce = " ".join(str(voce or "").split())
    if m := re.match(r"(?i)(?:[^\W\d_]{1,20}\s{1,2})?(?:n[.°ºr]\.?\s?|#)?(\d{1,7})(?![\w%€$]|[.,:/]\d)", voce):
        return str(int(m[1]))
    trovati = _numeri(voce)
    return trovati.pop() if len(trovati) == 1 else ""


def _nomi_propri(chiesto: str) -> list[str]:
    """«la prenotazione della signora Grassi» -> ["grassi"]: le parole con la maiuscola che non aprono la frase."""
    return list(dict.fromkeys(liscio(m[1]) for m in re.finditer(r"(?<=[^\W_][ ,'’])([A-ZÀ-Ý][^\W\d_]{2,30})\b", str(chiesto or "")[:4000])))[:40]


def _chi_e(stato: dict, nome: str, a: dict) -> tuple[dict, int, str, str]:
    """(l'elenco che ha davanti, il numero, il tipo, il nome) di quello che sta per toccare."""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    numero, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, bool(a.get("testo"))) if elenco else (0, "", "", "")
    return elenco, numero, tipo, suo


def _celle(riga: str) -> list[str]:
    return [c.strip() for c in riga.replace("[cursore qui]", "").split("|")]


def _una_voce(stato: dict, nome: str, a: dict, chiesto: str, tutto: str) -> str:
    """Una voce di un menu a tendina, o una riga, con un altro numero o un altro nome da quello detto. "" = va bene."""
    elenco, numero, tipo, suo = _chi_e(stato, nome, a)
    detti = numeri_detti(chiesto)
    if tipo == "menu a tendina":
        voce = str(a.get("testo") or "").strip()
        qui = [n for cosa, n in detti if any(stessa_cosa(cosa, p) for p in re.findall(r"[^\W\d_]{3,}", liscio(suo)))]
        altre = [v for v in (elenco_visto.scelte(stato, nome, a).get(pc_pagina.piano(suo)) or [])]
        if not voce or not qui or sum(bool(_numero_della_voce(v)) for v in altre) < max(2, len(altre) * 0.6) or not (scelto := _numero_della_voce(voce)) or scelto in qui or scelto in _numeri(tutto):
            return ""
        giusta = next((v for v in altre if _numero_della_voce(v) == qui[0]), "")
        attrezzo = "pc_browser_scrivi" if nome.startswith("pc_browser") else "pc_scrivi_testo"
        return (f"NON SCELTO: «{voce[:60]}» e' la {scelto}, e l'utente ha detto {qui[0]}. " + (f"Quella giusta e' «{giusta}»: scegli quella in «{suo}»." if giusta else
                f"In «{suo}» ci sono altre voci che nell'elenco non si leggono, perche' sono tante: per averla usa {attrezzo} con numero = {numero}, nome = «{suo}», testo = «{qui[0]}»{_dove_l_ha_vista(stato, qui[0])}."))
    righe = {n: v[1] for n, v in elenco.items() if v[0] in _RIGHE and "|" in v[1]}
    if tipo not in _RIGHE or numero not in righe or len(righe) < 3 or a.get("testo"):
        return ""
    sua, voluti = righe[numero], [n for _c, n in detti]
    primo = {n: str(int(c[0])) for n, r in righe.items() if (c := _celle(r)) and re.fullmatch(r"\d{1,7}", c[0])}
    if numero in primo and primo[numero] not in _numeri(tutto):
        if giuste := [n for n, k in primo.items() if k in voluti]:
            return f"NON CLICCATO: quella e' la {primo[numero]}, «{sua[:80]}», e l'utente ha detto {primo[giuste[0]]}: e' la riga {giuste[0]}, «{righe[giuste[0]][:80]}»."
    nomi = [p for p in _nomi_propri(chiesto) if 0 < sum(bool(re.search(rf"\b{re.escape(p)}\b", liscio(r))) for r in righe.values()) <= max(1, len(righe) // 3)]
    if nomi and not any(re.search(rf"\b{re.escape(p)}\b", liscio(sua)) for p in {*nomi, *_nomi_propri(tutto)}) and not (_numeri(sua) & _numeri(tutto)):
        n, r = next((n, r) for n, r in righe.items() if re.search(rf"\b{re.escape(nomi[0])}\b", liscio(r)))
        return f"NON CLICCATO: la riga {numero} e' «{sua[:80]}», e l'utente parla di «{nomi[0].capitalize()}»: e' la riga {n}, «{r[:80]}»."
    return ""


def _dove_l_ha_vista(stato: dict, quale: str) -> str:
    for t in (stato.get("tabelle_viste") or {}).values():
        if riga := t["adesso"].get(quale):
            return f" (nell'elenco e' «{' | '.join(c for c in riga if c)[:80]}»)"
    return ""


def _una_conferma(stato: dict, nome: str, a: dict, chiesto: str, tutto: str) -> str:
    """«Mandare in riparazione la bici 1?», e l'utente ha detto la 12. "" = parla di quello giusto, o non si sa."""
    elenco, _numero, tipo, suo = _chi_e(stato, nome, a)
    if a.get("testo") or tipo not in ("pulsante", "link", "") or not _SI.match(suo or elenco_visto._senza_tipo(str(a.get("nome") or ""))):
        return ""
    scritte = [v[1] for v in elenco.values() if v[0] == "testo"]
    if nome.startswith("pc_browser"):
        scritte += [r.strip(" ·") for r in str((stato.get("letti_pc") or [""])[-1]).splitlines() if r.strip().startswith("·")]
    if not scritte or len(scritte) > 60:
        return ""
    davanti, suoi = "\n".join(scritte), numeri_detti(chiesto)
    qui, tutti = numeri_detti(davanti), _numeri(tutto)
    for cosa, n in suoi:
        trovati = {m for c, m in qui if stessa_cosa(c, cosa)}
        if len(trovati) == 1 and not trovati & {x for c, x in suoi if stessa_cosa(c, cosa)} and not trovati & tutti:
            riga = next((r for r in scritte if any(stessa_cosa(c, cosa) for c, _m in numeri_detti(r))), "")
            indietro = next((v[1] for v in elenco.values() if v[0] in ("pulsante", "link") and _NO.match(v[1])), "")
            return (f"NON PREMUTO: qui c'e' scritto «{riga[:140]}», e l'utente ha detto {cosa} {n}. " + (f"Premi «{indietro}»" if indietro else "Torna indietro")
                    + f", scegli {cosa} {n} e rifai: cosi' cambieresti quella sbagliata.")
    return ""


_SE_NO = re.compile(r"\b(?:se (?:non|no)\b|altrimenti|in alternativa|oppure|piuttosto|al limite|va bene anche|if (?:not|it|there)\b|otherwise|alternatively|or else|sonst|falls nicht|sinon|si no\b|si (?:non|pas)\b|caso contrario|de lo contrario|senao|se nao)")


def _parole_e_numeri(t: str) -> list[str]:
    return [str(int(p)) if p.isdigit() and len(p) < 16 else p for p in re.findall(r"[^\W\d_]{2,}|\d+", liscio(t))]


def _tutto_detto(valore: str, detto: set, cifre: str) -> bool:
    """Ogni parola e ogni numero di quel valore l'ha detto l'utente."""
    pp = _parole_e_numeri(valore)
    return bool(pp) and (all(p in detto for p in pp) or len(c := re.sub(r"\D", "", valore)) >= 5 and not re.search(r"[^\W\d_]", valore) and c.lstrip("0") in cifre)


def _gia_giusto(stato: dict, nome: str, a: dict, chiesto: str, tutto: str) -> str:
    """La pagina ha rifiutato, in quel campo c'e' gia' quello che ha detto lui, e il valore nuovo non l'ha detto nessuno. "" = va bene."""
    nuovo = " ".join(str(a.get("testo") or "").split())
    if not (stato.get("rifiutato") or (stato.get("lamenti_pagina") or {}).get(str(a.get("mano") or 1))):   # senza un rifiuto puo' essere la riga dopo, o il dato di un altro
        return ""
    if nome not in ("pc_browser_scrivi", "pc_scrivi_testo") or not nuovo or a.get("file") or _SE_NO.search(liscio(tutto[:6000])):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    _n, tipo, suo, dentro = elenco_visto._di_chi(elenco, a, True) if elenco else (0, "", "", "")
    if tipo not in ("campo di testo", "menu a tendina") or not dentro or len(dentro) >= 58 or parole_pc.di_ricerca(suo) or (tipo == "campo di testo" and not a.get("sostituisci")):
        return ""
    detto, cifre = set(_parole_e_numeri(tutto[:8000])), re.sub(r"\D", "", tutto[:8000])
    if not _tutto_detto(dentro, detto, cifre) or _tutto_detto(nuovo, detto, cifre):
        return ""
    if re.sub(r"\D", "", dentro).lstrip("0") == re.sub(r"\D", "", nuovo).lstrip("0") and re.search(r"\d", dentro) or difflib.SequenceMatcher(None, liscio(dentro), liscio(nuovo)).ratio() >= 0.8:
        return ""   # lo stesso dato scritto in un altro modo, o una lettera corretta
    return (f"NON CAMBIATO: in «{suo[:60]}» c'e' gia' «{dentro[:60]}», che e' quello che ha detto l'utente, e «{nuovo[:60]}» non l'ha detto. Se la pagina o il programma non accettano, il motivo e' un altro: rileggi che cosa dicono e correggi "
            "solo quello; se e' proprio questo che non va, non scegliere tu: dillo all'utente.")


def fermo(stato: dict, nome: str, a: dict, chiesto, tutto=None) -> str:
    """Il motivo per non fare questo gesto, o "". La seconda volta che l'AI chiede lo stesso gesto passa."""
    if nome not in _CHI_CLICCA or not isinstance(a, dict) or not isinstance(chiesto, str) or not chiesto.strip() or _UN_ALTRO.search(chiesto[:4000]):
        return ""
    tutto = tutto if isinstance(tutto, str) and tutto.strip() else chiesto
    no = _una_voce(stato, nome, a, chiesto, tutto) or _una_conferma(stato, nome, a, chiesto, tutto) or _gia_giusto(stato, nome, a, chiesto, tutto)
    if not no:
        return ""
    gia = stato.setdefault("quello_giusto", set())
    if no in gia:
        return ""
    gia.add(no)
    return no


# ---- la riga che e' cambiata

_TABELLA = re.compile(r"(?m)^\s*\(Tabella, colonne: ([^\n]{1,600})\)\s*$")
_UNA_RIGA = re.compile(r"(?m)^\s*\d+\. (?:riga|voce di elenco|voce): ([^\n]{1,500})$")
_FINESTRA = re.compile(r"(?:Adesso, finestra|Finestra|[Mm]ano \d{1,3}:) «([^»\n]{1,200})»")
MASSIMO = 400


def _tabella(esito: str) -> tuple[str, dict[str, tuple]]:
    """(il titolo della finestra, {il primo numero o nome della riga: la riga}). Le righe con lo stesso inizio non si sanno distinguere, e non si contano."""
    m = _TABELLA.search(esito)
    if not m:
        return "", {}
    titoli = _FINESTRA.findall(esito[:m.start()])
    righe, doppie = {}, set()
    for r in list(_UNA_RIGA.finditer(esito, m.end()))[:MASSIMO]:
        celle = tuple(_celle(r[1]))
        if len(celle) < 2 or not celle[0]:
            continue
        (doppie.add if celle[0] in righe else lambda _x: None)(celle[0])
        righe[celle[0]] = celle
    return (titoli[-1] if titoli else ""), {k: v for k, v in righe.items() if k not in doppie}


def _diversa(prima: tuple, dopo: tuple) -> bool:
    lungo = max(len(prima), len(dopo))
    return prima + ("",) * (lungo - len(prima)) != dopo + ("",) * (lungo - len(dopo))


def _cambiate(t: dict) -> list[str]:
    return [k for k, v in t["adesso"].items() if k in t["prima"] and _diversa(t["prima"][k], v)]


def _sbagliata(t: dict, chiesto: str, tutto: str) -> tuple[str, str]:
    """(la riga cambiata che non c'entra, quella dell'utente rimasta com'era)."""
    cambiate = [] if _UN_ALTRO.search(chiesto[:4000]) else _cambiate(t)
    voluti = [n for _c, n in numeri_detti(chiesto) if n in t["adesso"]]
    if not cambiate or not voluti or any(v in cambiate for v in voluti):
        return "", ""
    altre = [k for k in cambiate if k not in _numeri(tutto) and not any(re.search(rf"\b{re.escape(p)}\b", liscio(" ".join(t["adesso"][k]))) for p in _nomi_propri(tutto))]
    return (altre[0], voluti[0]) if altre else ("", "")


def _racconta(t: dict, k: str, v: str) -> str:
    bella = lambda r: " | ".join(c for c in r if c)[:120]  # noqa: E731
    return f"e' cambiata la riga «{bella(t['prima'][k])}», che adesso e' «{bella(t['adesso'][k])}», e quella che ha detto l'utente, la {v}, e' ancora «{bella(t['adesso'][v])}»"


_TENDINA = re.compile(r"(?m)^\s*(\d+)\. menu a tendina: ([^\n(]{2,60}?)(?: \(contiene «[^»\n]*»\))? \(si sceglie tra: ([^\n]{1,1500}) e altre \d+\)")


def nascosta(esito, chiesto) -> str:
    """Il menu e' lungo e la voce dell'utente non si legge: si dice subito come averla, senza provarne un'altra. "" = si vede, o non c'entra."""
    if not isinstance(esito, str) or " e altre " not in esito or not isinstance(chiesto, str):
        return ""
    detti, note = numeri_detti(chiesto), []
    for m in list(_TENDINA.finditer(esito[:60_000]))[:12] if detti else ():
        qui = [n for cosa, n in detti if any(stessa_cosa(cosa, p) for p in re.findall(r"[^\W\d_]{3,}", liscio(m[2])))]
        voci = pc_pagina.voci_dette(m[3])
        if qui and sum(bool(_numero_della_voce(v)) for v in voci) >= max(2, len(voci) * 0.6) and not any(_numero_della_voce(v) == qui[0] for v in voci) and f"«{qui[0]}" not in m[0]:
            attrezzo = "pc_browser_scrivi" if "Browser di Jack" in esito[:200] else "pc_scrivi_testo"
            note.append(f"in «{m[2].strip()}» la {qui[0]} non si legge, perche' le voci sono tante: si sceglie con {attrezzo}, numero = {m[1]}, nome = «{m[2].strip()}», testo = «{qui[0]}»")
    return f"\n(Dall'app: {'; '.join(note)}.)" if note else ""


def segna(stato: dict, esito, chiesto, tutto=None) -> str:
    """Da chiamare dopo ogni gesto: tiene a mente le tabelle, e se e' cambiata la riga sbagliata lo dice subito. "" = tutto bene."""
    menu = nascosta(esito, chiesto)
    if not isinstance(esito, str) or "(Tabella, colonne:" not in esito or not isinstance(chiesto, str):
        return menu
    titolo, righe = _tabella(esito)
    if not righe:
        return menu
    viste = stato.setdefault("tabelle_viste", {})
    t = viste.setdefault(titolo, {"prima": dict(righe), "adesso": {}})
    vista = re.findall(r"(?m)^\s*\d+\. (?:menu a tendina: [^\n]{0,80}?\(contiene «[^»\n]*»\)|scheda: [^\n]{0,80}\(aperta\))", esito[:60_000])
    t["altra_vista"] = t.get("altra_vista") or t.setdefault("vista", vista) != vista
    if len(viste) > 12:
        viste.pop(next(iter(viste)))
    from . import quello_che_ha_gia   # solo qui: si appoggia a questo
    if nata := quello_che_ha_gia._nate(t.get("ultima") or {}, righe):
        t["nata"] = nata[0]
    t["ultima"] = righe
    for k, v in righe.items():
        t["prima"].setdefault(k, v)
    t["adesso"] = {**t["adesso"], **righe}
    k, v = _sbagliata(t, chiesto, tutto if isinstance(tutto, str) and tutto.strip() else chiesto)
    if not k or t.get("detta") == k:
        return menu
    t["detta"] = k
    return f"\n(ATTENZIONE, dall'app: {_racconta(t, k, v)}. Se l'hai presa per sbaglio, rimetti la {k} com'era e fai la {v}, prima di rispondere.)"


def verita(stato: dict, chiesto, tutto=None) -> str:
    """Da aggiungere alla risposta, se dopo averglielo detto e' ancora cosi'."""
    for t in (stato.get("tabelle_viste") or {}).values():
        k, v = _sbagliata(t, str(chiesto or ""), tutto if isinstance(tutto, str) and tutto.strip() else str(chiesto or ""))
        if k:
            bella = lambda r: " | ".join(c for c in r if c)[:120]  # noqa: E731
            return f"Attenzione: ho cambiato la riga sbagliata, «{bella(t['adesso'][k])}», e prima era «{bella(t['prima'][k])}». Quella che volevi è ancora «{bella(t['adesso'][v])}»."
    return ""


def rimasta(stato: dict, chiesto, tutto=None) -> str:
    """Prima della risposta: la riga sbagliata e' ancora cambiata. "" = a posto."""
    if not isinstance(chiesto, str):
        return ""
    for t in (stato.get("tabelle_viste") or {}).values():
        k, v = _sbagliata(t, chiesto, tutto if isinstance(tutto, str) and tutto.strip() else chiesto)
        if k:
            return (f"Hai cambiato la riga sbagliata: {_racconta(t, k, v)}. Rimetti la {k} com'era prima (il programma ha di sicuro il modo per farlo, spesso nello stesso menu), poi fai quello che ha chiesto l'utente sulla {v}, "
                    "e guarda che nella tabella sia cambiata quella. Se rimettere a posto la prima non si puo', dillo chiaro all'utente.")
    return ""
