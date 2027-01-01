"""«Mi ci aggiungi la pagina 2027 uguale a quella del 2026, coi conti che si fanno da soli, ma con le caselle vuote?» (1/1/2027).

Un'AI vera ci ha provato trenta volte, riga per riga, e la pagina non c'era. Il PC la sa copiare da solo (foglio_uguale.py): qui si capisce quale pagina, da quale, e che cosa resta scritto.
- quale():   dalle sue parole e dai fogli che ci sono: {foglio, uguale_a, resta}, o None se non e' sicuro;
- pronta():  la chiamata gia' scritta; se l'AI risponde senza farla, la fa l'app;
- sua():     l'AI la pagina la sta facendo a modo suo, con le righe a mano o in un file a parte: si fa quella giusta;
- nota(), dopo(): che cosa dirne all'AI, prima e quando c'e'.
Sta sul server. Vuole un Jack del PC che sappia copiare una pagina (DA_VERSIONE)."""
from __future__ import annotations

import json
import re

from . import foglio, foglio_uguale
from .quale_riga import liscio

DA_VERSIONE = 29   # pc_strumenti.VERSIONE: da qui pc_foglio sa copiare una pagina
_PAROLA = re.compile(r"\d+|[^\W\d_]+")
_PAGINA = r"(?:pagin[ae]|fogli(?:o|etto)?|linguett[ae]|sched[ae]|tab|sheet|worksheet|page|blatt|tabellenblatt|feuille|onglet|hoja|pestana|folha|aba)"
_DI_PAGINA = re.compile(rf"\b{_PAGINA}\b")
_FARE = re.compile(r"\b(?:aggiun\w{1,6}|cre[ai]\w{0,5}|fa(?:i|mmi|mmela|mmene|cci|ccene|re|rmi|rmela|rmene)|prepar\w{1,6}|apri(?:mi)?|mett\w{1,6}|inserisc\w{1,3}|rif\w{2,6}|replic\w{1,5}|ricopi\w{1,5}|copia(?:mi|mela|re)?|duplic\w{1,6}|(?:mi )?serv(?:e|irebbe)|vo(?:glio|rrei)|"
                   r"add|create|make|set up|need|want|copy|duplicate|erstell\w{0,2}|mach\w{0,2}|kopier\w{0,2}|ajoute\w{0,2}|cree\w{0,2}|copie\w{0,2}|anad\w{1,3}|agreg\w{1,3}|haz(?:me)?|adicion\w{1,3}|cri[ae])\b")
_UGUALE = re.compile(r"\b(?:ugual[ei]|identic[ahoe]|tale e quale|pari pari|(?:fatt[ao] )?come (?:quell[ao]|il|la|lo|l'|per|a|nel|nella|gli altri|le altre)\b|(?:con )?l[oae] stess[aoe] (?:voci|schema|struttura|colonne|impostazione|forma|modello|formato|tabella|cose)|sullo stesso (?:schema|modello)|sul modello|"
                     r"sulla falsariga|a partire da|partendo da|cop(?:ia|iat[ao]|iando|iami|iare)|ricopi\w{1,5}|replic\w{1,5}|duplic\w{1,6}|same (?:as|layout|structure|rows|format)|(?:just )?like|identical|based on|copy|duplicate|gleich\w{0,2}|genau wie|kopier\w{0,2}|(?:tout )?comme|identique|copie\w{0,2}|igual(?: que| a| ao)?|como|identic[ao])\b")
_NUOVO_PERIODO = re.compile(r"\b(?:ann[oi] (?:nuov[oi]|prossim[oi]|che viene|dopo)|nuovo anno|prossimo anno|mese (?:nuovo|prossimo|che viene|dopo)|(?:nuovo|prossimo) mese|settimana (?:nuova|prossima|che viene|dopo)|(?:nuova|prossima) settimana|next (?:year|month|week)|new (?:year|month)|nachste[sn]? (?:jahr|monat)|annee prochaine|mois prochain|proximo (?:ano|mes))\b")
_DI_PRIMA = re.compile(r"\b(?:ann[oi] (?:scors[oi]|passat[oi]|prima|precedente)|mese (?:scorso|passato|prima|precedente)|settimana (?:scorsa|passata|prima|precedente)|quest'anno|questo mese|(?:alle?|agli?|come (?:le|gli)) altr[ei]|all'ultim[ao]|(?:al|a quell[ao])(?: di)? prima|last (?:year|month|week|one)|previous|the others)\b")
_VUOTE = re.compile(r"\b(?:vuot\w{1,2}|svuot\w{1,6}|in bianco|da riempire|(?:riemp|compil)\w{1,4} (?:io|poi|dopo|man mano)|(?:poi|dopo) (?:\w+ ){0,3}(?:riemp|compil)\w{1,4}|senza (?:i |gli |le |nessun |tutti i )?(?:numer\w|import\w|dat[io]|valor\w|cifr\w|spes\w)|azzer\w{1,4}|da zero|pulit[ao]|empty|blank|cleared?|leer\w{0,2}|vides?|vaci[ao]s?|vazi[ao]s?)\b")
_COPIA = re.compile(r"\b(?:copia (?:esatta|identica|intera|di sicurezza)|duplic\w{1,6}|ricopi\w{1,5}|copiami|(?:con|co[in]|compres[ei]) (?:tutti |anche )?(?:i |gli |le )?(?:stessi )?(?:numeri|dati|importi|valori)|tale e quale|pari pari|exact copy|duplicate)\b")
_SOLO_COLONNE = re.compile(r"\b(?:sol(?:o|tanto) (?:\w+ )?(?:le |i |gli )?(?:colonne|intestazion\w|titoli|nomi delle colonne)|senza (?:le )?(?:righe|voci)|only (?:the )?(?:headers?|columns?)|nur die spalten)\b")
_IN_UN_ALTRO = re.compile(r"\b(?:(?:file|excel) (?:nuovo|a parte|separato|diverso)|(?:nuovo|altro) (?:file|excel)|new (?:file|workbook)|separate (?:file|workbook)|neue datei|nouveau fichier|archivo nuevo|arquivo novo|word|pdf)\b")
_SI_CHIAMA = re.compile(r"(?:si chiam\w{1,4}|chiamal[ao]|chiamat[ao]|di nome|col nome|con il nome|intitolat[ao]|called|named|name it)\s{1,3}(?:[«\"“']([^»\"”'\n]{1,31})[»\"”']|((?:19|20)\d\d\b|[A-ZÀ-Ý][\w'-]{0,30}(?: (?:[A-ZÀ-Ý0-9][\w'-]{0,20}))?))")

_DOPO_PAGINA = re.compile(r"\b(?i:pagina|foglio|linguetta|scheda|sheet|tab) (?:(?:di|del|della|per|for) )?([A-ZÀ-Ý][\w'-]{1,30}(?: [A-ZÀ-Ý][\w'-]{1,20})?)")


def _forti(nome: str) -> set[str]:
    """Le parole che distinguono una pagina dall'altra: l'anno, il mese, il numero della settimana."""
    return {p.lower() for p in _PAROLA.findall(nome) if p.isdigit() or any(p.lower() in f for f in foglio_uguale._MESI)}


def _anni(x: set[str]) -> set[str]:
    return {p for p in x if foglio_uguale._ANNO.fullmatch(p)}


def _nominata(nome: str, t: str, parole: set[str]) -> bool:
    """Questa pagina la nomina? «quella del 2026», «gennaio», «Spese». Di «Gennaio 2026» l'anno puo' non dirlo."""
    forti = _forti(nome)
    if not forti:
        return bool(n := liscio(nome).strip()) and bool(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", t))
    senza_anno = forti - _anni(forti)
    return forti <= parole or bool(senza_anno) and senza_anno <= parole and not _anni(parole)


def _frasi(chiesto) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?;])\s+|\n", str(chiesto or "")[:6000]) if f.strip()]


def _la_frase(chiesto) -> str:
    """La frase dove chiede una pagina come un'altra; o due, se la pagina l'ha nominata in quella prima: «c'e' il foglio Dicembre. Fammene uno per gennaio, uguale ma vuoto». "" = non la chiede."""
    di_prima = ""
    for f in _frasi(chiesto):
        t = liscio(f).replace("’", "'")
        if _FARE.search(t) and _UGUALE.search(t) and not _IN_UN_ALTRO.search(t):
            if _DI_PAGINA.search(t):
                return f
            if re.search(r"\b\w{2,12}(?:me|te|ce)ne\b|\bun(?:o|a|'altr[ao]| altro)\b|\b(?:one|another)\b", t) and _DI_PAGINA.search(liscio(di_prima)):
                return f"{di_prima.strip()} {f}"
        di_prima = f
    return ""


def vuole(chiesto) -> bool:
    return bool(_la_frase(chiesto))


def quale(chiesto, nomi) -> dict | None:
    """{foglio, uguale_a, resta}: quale pagina, uguale a quale, e che cosa resta scritto. None = non la chiede, o non e' sicuro."""
    frase, nomi = _la_frase(chiesto), [str(n) for n in nomi or [] if str(n).strip()]
    if not frase or not nomi:
        return None
    t = liscio(frase).replace("’", "'")
    parole, da = {p for p in _PAROLA.findall(t)}, _UGUALE.search(t).end()
    ci_sono = {n.lower() for n in nomi}
    dette = [n for n in nomi if _nominata(n, t, parole)]
    prima = [n for n in dette if _nominata(n, t[da:], set(_PAROLA.findall(t[da:])))]   # «uguale a quella del 2026»: quella detta dopo
    m = _SI_CHIAMA.search(frase)
    col_nome = next((x.strip() for x in m.groups() if x), "") if m else ""
    if not col_nome and dette and not any(_forti(n) for n in dette) and (m := _DOPO_PAGINA.search(frase)) and not _nominata(m[1], liscio(" ".join(nomi)), set()):   # «una pagina Spagna uguale a Francia»
        col_nome = m[1]
    sicure = []
    for come in prima or dette or ([n for n in nomi if foglio_uguale.dopo(n)] if _DI_PRIMA.search(t) or _NUOVO_PERIODO.search(t) else []):
        nuova = col_nome or _che_viene(come, t, parole, bool(prima or dette))
        if nuova and nuova.lower() not in ci_sono and liscio(nuova) != liscio(come):
            sicure.append((come, nuova))
    if not sicure or not (prima or dette) and len({n for _c, n in sicure}) > 1:
        sicure = [x for x in sicure if foglio_uguale.dopo(x[0]).lower() == x[1].lower()][-1:]   # «come quella dell'anno scorso»: l'ultima
    if not sicure or len({liscio(c) for c, _n in sicure}) > 1 and not all(_forti(c) for c, _n in sicure):
        return None
    come, nuova = sicure[-1]
    tutto = liscio(" ".join(_frasi(chiesto))).replace("’", "'")
    resta = "nomi" if _SOLO_COLONNE.search(t) else "voci" if _VUOTE.search(tutto) else "tutto" if _COPIA.search(t) or foglio_uguale.dopo(come).lower() != nuova.lower() and not _forti(nuova) else "voci"
    return {"foglio": nuova[:31], "uguale_a": come, "resta": resta}


def _che_viene(come: str, t: str, parole: set[str], detta: bool) -> str:
    """Il nome della pagina nuova: quella dopo, se la nomina o dice «l'anno nuovo»; o con l'anno e il mese che dice lui. "" = non si sa."""
    poi = foglio_uguale.dopo(come)
    if poi and ((_forti(poi) - _forti(come)) & parole or _NUOVO_PERIODO.search(t)):
        return poi
    if not detta:
        return ""
    cambi = {}
    for p in _forti(come):   # «aprile uguale a gennaio»
        fila = next((f for f in foglio_uguale._MESI if p in f), None)
        altre = [x for x in (parole & set(fila) if fila else _anni(parole) if foglio_uguale._ANNO.fullmatch(p) else ()) if x not in _forti(come)]
        if len(altre) > 1:
            return ""
        if altre:
            cambi[p] = altre[0]
    return foglio_uguale._detto_con(come, cambi) if cambi else ""


def pronta(doc: str, q: dict) -> tuple[str, dict]:
    return "pc_foglio", {"file": doc, "che": "foglio", **q}


def _solo(x) -> str:
    x = x if isinstance(x, str) else next(iter(x or []), "") if isinstance(x, (list, tuple)) else ""
    return liscio(re.split(r"[\\/]", str(x))[-1]).strip()


def fogli(dati: bytes) -> list[str]:
    return [f.nome for f in foglio._Libro(dati).fogli]


def riga(dati: bytes, come: str) -> dict:
    """Una riga di quella pagina, coi nomi veri delle colonne da riempire: «{"Voce": "<la voce>", "Gennaio": "…"}». {} = non ha una tabella sola."""
    f = foglio._Libro(dati).per_nome.get(come.lower())
    if not f or len(f.tabelle) != 1:
        return {}
    t = f.tabelle[0]
    voci = foglio_uguale._le_voci(t)
    vuote = {c for _r, c in foglio_uguale._da_vuotare(f, "voci", [])}
    return {n: "<com'e' scritta li'>" if c in voci else "…" for c, n in sorted(t.nomi.items()) if c in voci or c in vuote} if voci and vuote else {}


def promessa(stato: dict) -> None:
    """Se l'AI risponde senza averla fatta, la fa l'app: anche se in quel file ha gia' scritto dell'altro."""
    from . import al_posto_suo   # solo qui: si appoggia a tante altre
    c = stato["pagina_uguale"]
    al_posto_suo.promessa(stato, [sua_chiamata := pronta(c["doc"], c["q"])])
    stato["manca_di_sicuro"] = [*(stato.get("manca_di_sicuro") or ()), sua_chiamata]


def sua(c: dict | None, a: dict) -> dict | None:
    """La pagina nuova, con la chiamata pronta o a modo suo: gli argomenti giusti. None = e' un'altra cosa."""
    if not c or c.get("fatta") or a.get("che") not in ("foglio", "aggiungi", "compila", "scrivi") or _solo(a.get("file")) != _solo(c["doc"]):
        return None
    q = c["q"]
    if liscio(str(a.get("foglio") or "")) != liscio(q["foglio"]) and not (a["che"] == "foglio" and (a.get("uguale_a") or _forti(str(a.get("foglio") or "")) & _forti(q["foglio"]) - _forti(q["uguale_a"]))):
        return None
    return {**{k: v for k, v in a.items() if k in ("pc", "cartella", "spiegazione", "azione", "vuote")}, "file": [c["doc"]], "che": "foglio", **q}


def nota(c: dict) -> str:
    q = c["q"]
    come = {"voci": "stesse voci, colonne, colori e formule, con le caselle da riempire vuote", "nomi": "stesse colonne, colori e formule, senza le righe", "tutto": "una copia intera"}[q["resta"]]
    return (f"\n\nLA PAGINA «{q['foglio']}» SI FA CON UNA CHIAMATA SOLA: pc_foglio {json.dumps(pronta(c['doc'], q)[1], ensure_ascii=False)}. La copia Jack da «{q['uguale_a']}»: {come}; le formule passano da sole alla pagina nuova e «{q['uguale_a']}» non si tocca. "
            "Non riscriverla riga per riga. Dopo, quello che l'utente ha gia' detto di scriverci (un importo, un nome) si mette nella pagina nuova con che=\"compila\", tutto in una chiamata.\n")


def dopo(stato: dict, a: dict) -> str:
    """In fondo all'esito: che cosa resta da fare. a: la chiamata dell'AI."""
    c = stato["pagina_uguale"]
    c["fatta"] = True
    for k in ("da_fare_lei", "manca_di_sicuro", "date_pronte"):
        if stato.get(k):
            stato[k] = [x for x in stato[k] if x != pronta(c["doc"], c["q"])]
    come = json.dumps({"file": c["doc"], "che": "compila", "foglio": c["q"]["foglio"], "righe": [c["riga"]]}, ensure_ascii=False) if c.get("riga") else f"che=\"compila\", «foglio»: «{c['q']['foglio']}»"
    return ("\nLe righe che avevi scritto tu non le ho messe: le voci ci sono gia', copiate." if a.get("righe") else "") + (f"\nAdesso in «{c['q']['foglio']}» scrivi solo quello che l'utente ha detto lui, tutto in una chiamata ({come}: una riga per ogni voce, e dentro solo le colonne che ha detto); se non ha detto niente, hai finito: non riempire le altre caselle."
                                                                                                         if c["q"]["resta"] != "tutto" else "")
