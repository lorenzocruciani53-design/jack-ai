"""«Michela Brini», e nei documenti c'e' scritto «Michela Bruni»: un nome copiato male si rimette com'e' scritto (26/12/2026).

Con un'AI vera: sette attestati letti e un foglio da fare. In una riga il cognome aveva una lettera sbagliata, e per quella persona che non esiste e' nata anche una cartella. Qui i nomi che l'AI scrive in un documento,
in un file, in un campo o nella risposta si confrontano con quelli che ha letto e con quelli detti dall'utente: se non ci sono, e fra quelli veri uno solo gli somiglia (lo stesso nome e un cognome con una lettera
diversa, o il contrario), si rimette quello vero. Due che si somigliano davvero («Marco Bruni» e «Marco Bruno») ci sono tutti e due, e non si tocca niente. Lo stesso se la parola l'ha detta l'utente, o se sta scritta da
qualche parte.

Vale anche per le ditte: nel foglio dei preventivi «Vedralba» al posto di «Verdalba», e in un altro giro «Serramenti Acquachiera» (26/12/2026). Li' il nome e' quello in cima a un documento solo, o dopo «Ditta:»; si
rimette nelle caselle di una tabella, nei titoli, nei nomi delle cartelle e dopo «Spett.le», e nel resto del testo solo se la parola accanto e' la stessa. Se cambia solo l'ultima lettera («Falegnameria Ferro» e
«Ferri», «Preventivo» e «Preventivi») non si tocca: puo' essere un'altra parola. Solo codice, sul server."""
from __future__ import annotations

import re

from . import per_intero
from .di_chi_e import _NON_NOMI
from .in_quale_cartella import _NOMI
from .quale_riga import liscio

_PAROLA = r"[A-ZÀ-Þ](?:[\w]|['’](?=\w)){1,24}"
_COPPIA = re.compile(rf"(?<![\w'’])(?=({_PAROLA})[ \t]{{1,3}}({_PAROLA})(?![\w'’]))")   # sovrapposte: «Anna Maria Bruni» da' «Anna Maria» e «Maria Bruni»
_SOLA = re.compile(rf"\A\s{{0,3}}({_PAROLA})\s{{0,3}}\Z")
_SCRIVONO = re.compile(r"\A(?:crea_|modifica_|scrivi_|registra_|pc_(?:file_cambia|foglio|scrivi|browser_scrivi|passi|ognuno|incolla|conversazione)|invia_|bozza_)")
_NON_QUI = {"cerca", "spiegazione", "mi_aspetto", "azione", "dove", "pc", "serie", "fai", "file", "cartella", "vecchio", "numero", "mano"}
_TETTO = 600_000


def _una_lettera(a: str, b: str) -> bool:
    """Fra le due parole cambia una lettera sola: una diversa, una in piu', una in meno, o due vicine scambiate. La prima e' la stessa."""
    if a == b or a[:1] != b[:1] or min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1 or b == a + "s":   # «Peter Müllers Wohnung», «the Rossis»: e' di lui, non e' un errore
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] or a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:]


def _letto(stato: dict) -> tuple[set, dict]:
    """(tutte le parole che ha letto o che gli sono state dette, {(nome, cognome): com'e' scritto})."""
    detti = [m for m in stato.get("messages") or () if isinstance(m, dict)]
    # «Creata la cartella Michela Brini»: li' il nome sbagliato l'ha ripetuto il computer, non l'ha letto da nessuna parte
    suoi = {c.get("id") for m in detti for c in m.get("tool_calls") or () if isinstance(c, dict) and _SCRIVONO.match(str((c.get("function") or {}).get("name") or ""))}
    testi = [per_intero.di(m["content"]) for m in detti if (m.get("role") == "user" or m.get("role") == "tool" and m.get("tool_call_id") not in suoi) and isinstance(m.get("content"), str)]
    testi += [str(t) for t in (stato.get("documenti_letti") or {}).values()] + [str(t) for t in stato.get("letti_pc") or ()] + [str(stato.get("user_message") or "")]
    chiave = (len(testi), sum(map(len, testi)))
    if (tenuto := stato.get("nomi_letti")) and tenuto[0] == chiave:
        return tenuto[1], tenuto[2]
    tutto = "\n".join(testi)[-_TETTO:]
    parole, coppie = set(re.findall(r"[^\W\d_]{2,}", liscio(tutto))), {}
    for m in _COPPIA.finditer(tutto):
        a, b = liscio(m[1]), liscio(m[2])
        if a in _NOMI or b in _NOMI:
            coppie.setdefault((a, b), (m[1], m[2]))
            coppie.setdefault((b, a), (m[2], m[1]))   # «Bruni Michela» nel documento, «Michela Bruni» nel foglio
    stato["nomi_letti"] = (chiave, parole, coppie)
    return parole, coppie


def _come(vero: str, scritto: str) -> str:
    return vero.upper() if scritto.isupper() else vero.capitalize() if vero.isupper() or vero.islower() else vero


def _giusta(a: str, b: str, parole: set, coppie: dict) -> tuple[str, str] | None:
    """La coppia vera al posto di «a b», o None se e' gia' vera, se non si sa, o se a somigliarle sono in due."""
    x, y = liscio(a), liscio(b)
    if (x, y) in coppie or x not in _NOMI and y not in _NOMI:
        return None
    buone = {}
    for (n, c), veri in coppie.items():
        if n == x and _una_lettera(c, y) and y not in parole and not (y in _NOMI and x not in _NOMI):
            buone[(n, c)] = (a, _come(veri[1], b))
        elif c == y and _una_lettera(n, x) and x not in parole and x not in _NOMI:
            buone[(n, c)] = (_come(veri[0], a), b)
    return next(iter(buone.values())) if len(buone) == 1 else None


def _nel_testo(testo: str, parole: set, coppie: dict) -> str:
    cambi = []
    for m in _COPPIA.finditer(testo):
        if g := _giusta(m[1], m[2], parole, coppie):
            cambi += [(m.start(k), m.end(k), g[k - 1]) for k in (1, 2) if g[k - 1] != m[k]]
    for da, a, vero in sorted(set(cambi), reverse=True):
        testo = testo[:da] + vero + testo[a:]
    return testo


# ---- le ditte

_HA_NOME = re.compile(r"(?i)^[ \t]{0,6}(?:ditta|cliente|fornitore|azienda|societ[aà]['’]?|ragione sociale|negozio|spett(?:\.\s?le|abile)?|intestat\w{1,3}(?: a)?|company|supplier|customer|client|vendor|shop|firma|kunde|entreprise|empresa|proveedor)\b[ \t]{0,3}[:.]?[ \t]{0,3}(\S.{1,80})$")
_AL_SIGNOR = re.compile(rf"\b(?:[Ss]pett(?:\.\s?le|abile)|[Gg]entil[ei]|[Aa]lla ditta|[Dd]itta|[Dd]ear)[ \t]{{1,3}}({_PAROLA})(?![\w'’])")
_UNA = re.compile(rf"(?<![\w'’])({_PAROLA})(?![\w'’])")
_QUI = {"titolo", "in", "nomi", "nome"}
# Parole da insegna, che da sole non sono il nome di nessuno: «Fornitore» in una casella non e' «FORNITURE» scritto male
_DA_INSEGNA = frozenset("""serramenti infissi falegnameria officina officine ferramenta fornitura forniture fornitore impianti impianto servizi servizio centro studio ambulatorio trattoria ristorante pizzeria panificio
    farmacia cartoleria tipografia agenzia impresa edilizia costruzioni costruzione trasporti autotrasporti assicurazioni assicurazione condominio comune scuola istituto associazione cooperativa laboratorio magazzino
    negozio vivaio colorificio misure offerta calendario portoncini portoncino prenotazione attestato bolletta scontrino certificato verbale modulo domanda richiesta elenco services service company office group""".split())


def _ditte(stato: dict) -> tuple[dict, dict]:
    """({la parola che distingue una ditta: com'e' scritta}, {parola: [(quella accanto, com'e' scritta, viene dopo)]}), dai documenti letti."""
    letti = [str(t)[:40_000] for t in {str(t): 1 for t in (stato.get("documenti_letti") or {}).values() if t}][-80:]
    chiave = (len(letti), sum(map(len, letti)))
    if (tenuto := stato.get("ditte_lette")) and tenuto[0] == chiave:
        return tenuto[1], tenuto[2]
    piccole = {liscio(p) for t in letti for p in re.findall(r"(?<![^\W\d_])[a-zà-ÿ]{5,}(?![^\W\d_])", t)}
    in_cima: dict[str, list] = {}
    accanto: dict[str, dict] = {}
    for t in letti:
        righe = [r[:200] for r in t.splitlines() if r.strip()][:200]
        titolo = bool(righe) and all(p in _NON_NOMI or p.isdigit() or len(p) < 3 for p in re.findall(r"[^\W_]+", liscio(righe[0])))   # «PREVENTIVO N. 12», e la ditta sotto
        col_nome = [*righe[:2 if titolo else 1], *(m[1] for m in map(_HA_NOME.match, righe) if m)]
        for parola in {m[1] for r in col_nome for m in _UNA.finditer(r)}:
            in_cima.setdefault(liscio(parola), []).append(parola)
        for m in _COPPIA.finditer(t):
            a, b = liscio(m[1]), liscio(m[2])
            accanto.setdefault(a, {})[b, True] = m[2]
            accanto.setdefault(b, {})[a, False] = m[1]
    sole = {p: modi[0] for p, modi in in_cima.items() if len(p) >= 6 and len(modi) == 1 and p not in piccole and p not in _NON_NOMI and p not in _DA_INSEGNA and p not in _NOMI}
    stato["ditte_lette"] = (chiave, sole, accanto)
    return sole, accanto


def _sbagliata(vera: str, scritta: str) -> bool:
    """Una lettera sola di differenza, e non l'ultima."""
    corta = min(len(vera), len(scritta))
    return _una_lettera(vera, scritta) and vera[:corta] != scritta[:corta] and (vera[:-1] != scritta[:-1] or len(vera) != len(scritta))


def _la_ditta(parola: str, parole: set, sole: dict) -> str:
    """«Vedralba» -> «Verdalba»; "" = va bene com'e', o non si sa."""
    p = liscio(parola)
    if len(p) < 6 or p in parole or p in _NOMI:
        return ""
    vere = [v for v in sole if _sbagliata(v, p)]
    return _come(sole[vere[0]], parola) if len(vere) == 1 else ""


def _nella_casella(testo: str, parole: set, sole: dict) -> str:
    """Una casella, un titolo, un nome di cartella: poche parole, e in mezzo il nome della ditta."""
    if not sole or len(testo) > 90:
        return testo
    return _UNA.sub(lambda m: _la_ditta(m[1], parole, sole) or m[0], testo)


def _con_chi_ha_accanto(testo: str, parole: set, accanto: dict) -> str:
    """«Serramenti Acquachiera», e nel documento c'e' «SERRAMENTI ACQUACHIARA»."""
    cambi = []
    for m in _COPPIA.finditer(testo) if accanto else ():
        x, y = liscio(m[1]), liscio(m[2])
        for k, sua, altra, dopo in ((2, x, y, True), (1, y, x, False)):
            if len(altra) < 5 or altra in parole or altra in _NOMI:
                continue
            vere = {v: come for (v, d), come in accanto.get(sua, {}).items() if d is dopo and _sbagliata(v, altra)}
            if len(vere) == 1:
                cambi.append((m.start(k), m.end(k), _come(next(iter(vere.values())), m[k])))
    for da, a, vero in sorted(set(cambi), reverse=True):
        testo = testo[:da] + vero + testo[a:]
    return testo


_COL_NOME = re.compile(r"(?:nome|cognome|nominativo|name|surname|first ?name|last ?name|family ?name|vorname|nachname|nom|prenom|nombre|apellidos?|sobrenome)(?: (?:e|del|dell'|della|di|and|of|et|y)\b.*)?")


def _riga(v: dict | list, parole: set, coppie: dict, testa: list | None = None):
    """Il nome in una colonna e il cognome in quella accanto. «Anna | Corso», nome e reparto, sono due cose diverse: serve sapere come si chiamano le colonne."""
    voci = list(v.items()) if isinstance(v, dict) else list(enumerate(v))
    if isinstance(v, dict) or testa:
        voci = [(k, x) for k, x in voci if _COL_NOME.fullmatch(liscio(str(k if isinstance(v, dict) else testa[k] if k < len(testa) else "")).strip(" :.*"))]
    sole = [(k, m[1]) for k, x in voci[:30] if isinstance(x, str) and (m := _SOLA.match(x))]
    fuori = dict(v) if isinstance(v, dict) else dict(enumerate(v))
    for (k, a), (j, b) in zip(sole, sole[1:]):
        if g := _giusta(a, b, parole, coppie):
            fuori[k], fuori[j] = g
    return fuori if isinstance(v, dict) else [fuori[k] for k in range(len(v))]


def rimetti(stato: dict, nome: str, argomenti: dict) -> dict:
    """Gli argomenti di uno strumento che scrive, coi nomi di persona come sono scritti in quello che ha letto."""
    if not _SCRIVONO.match(str(nome or "")) or not isinstance(argomenti, dict) or not re.search(r"[A-ZÀ-Þ]\w", str(argomenti)):
        return argomenti
    (parole, coppie), (sole, accanto) = _letto(stato), _ditte(stato)
    if not coppie and not accanto and not sole:
        return argomenti
    casella = lambda x: _nella_casella(x, parole, sole) if isinstance(x, str) else x  # noqa: E731

    def testo_pulito(v):
        v = _con_chi_ha_accanto(_nel_testo(v, parole, coppie), parole, accanto)
        if sole:
            v = _AL_SIGNOR.sub(lambda m: m[0][:m.start(1) - m.start()] + (_la_ditta(m[1], parole, sole) or m[1]), v)
            if v.count("\n") and re.search(r"\A[^\n;|\t]{1,60}[;|\t]", v):   # una tabella scritta come testo: «Vedralba;1.780,00;28/02/2027»
                testa, _, resto = v.partition("\n")
                v = testa + "\n" + re.sub(r"[^\n;|\t]{1,90}", lambda m: casella(m[0]), resto)
        return v

    def pulito(v, livello=0):
        if isinstance(v, str):
            return testo_pulito(v) if len(v) < 200_000 else v
        if livello > 8 or not isinstance(v, (dict, list)):
            return v
        if isinstance(v, dict):
            una_riga = livello > 1 and not any(isinstance(x, (dict, list)) for x in v.values()) and not {"testo", "titolo"} & set(v)   # scritta coi nomi delle colonne: {"Ditta": "Vedralba", "Prezzo": 1780}
            fuori = {}
            for k, x in v.items():
                x = x if k in _NON_QUI else pulito(x, livello + 1)
                fuori[k] = x if k in _NON_QUI or k not in _QUI and not una_riga else [casella(y) for y in x] if isinstance(x, list) else casella(x)
            return _riga(fuori, parole, coppie)
        testa = v[0] if len(v) > 1 and all(isinstance(r, list) for r in v) and v[0] and all(isinstance(x, str) for x in v[0]) else None
        if testa:   # una tabella: la prima riga dice che cosa c'e' nelle colonne
            return [testa, *(_riga([casella(pulito(x, livello + 2)) for x in r], parole, coppie, testa) for r in v[1:])]
        return [pulito(x, livello + 1) for x in v]
    return pulito(argomenti)


def nella_risposta(stato: dict, testo: str) -> str:
    if not isinstance(testo, str) or len(testo) > 60_000 or not _COPPIA.search(testo):
        return testo
    parole, coppie = _letto(stato)
    return _con_chi_ha_accanto(_nel_testo(testo, parole, coppie) if coppie else testo, parole, _ditte(stato)[1])
