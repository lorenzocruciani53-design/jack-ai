"""Il correttore di bozze: gli errori d'italiano nelle risposte di Jack (24/12/2026).

Nell'esame ne aveva almeno uno una risposta su cinque: «carta d'identiva elettronica», «i obiettivi», «Posrei aiutarti», «parli con il proprio medico» a chi si da' del tu.
Due passi:
- regole(testo): quelli sicuri (articoli, apostrofi, kW) li sistema subito un programma, prima di salvare;
- richiesta(testo) e applica(testo, detto): gli altri li cerca un'AI svelta quando la risposta e' gia' sullo schermo. Lei dice solo quali parole sono sbagliate: a cambiarle e' il
  programma, e solo se il cambio e' piccolo e non tocca numeri, nomi, link, «non» e le parole di chi ha scritto.
La attacca all'app rilettura.py. Chi legge non vede avvisi: cambia solo la parola."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from . import manuale, ortografia

CORTA, LUNGA = 60, 6000     # caratteri: «Prego!» non si rilegge, un'opera intera nemmeno
TEMPO, GETTONI = 15, 450    # secondi e parole per la risposta di chi rilegge
QUANTI = 8                  # correzioni al massimo: chi ne propone di piu' sta riscrivendo

# Quello che resta com'e': codice, indirizzi, parole citate, gli elenchi di correzioni («perche → perché»).
_FERMO = re.compile(r"```(?!(?:testo|suggerimenti|scelta)\b)[^\n]*\n[\s\S]*?(?:\n[ \t]*```|\Z)|`[^`\n]{1,300}`|https?://\S+|[\w.+-]{1,60}@[\w.-]{1,80}|\]\([^)\n]{1,400}\)|«[^»\n]{0,300}»|“[^”\n]{0,300}”|\"[^\"\n]{0,300}\"|(?m:^.*→.*$)")

_PLURALE = {"i": "gli", "quei": "quegli", "ai": "agli", "bei": "begli"}   # dei, nei e sui li fa gia' ortografia.py
_AL_MASCHILE = {"la": "il", "della": "del", "alla": "al", "dalla": "dal", "sulla": "sul", "nella": "nel", "una": "un", "questa": "questo", "quella": "quel"}
_COL_NUMERO = {"il": "l'", "al": "all'", "dal": "dall'", "del": "dell'", "nel": "nell'", "sul": "sull'"}
_RE_PLURALE = re.compile(r"(?<![\w'’*-])([Ii]|[Qq]uei|[Aa]i|bei)( )(?=\*{0,2}(?:[aeouàèéòù][a-zàèéìòù]*|i[b-df-hj-np-tv-z][a-zàèéìòù]*)i\b)")
_RE_TAN = re.compile(r"\b(" + "|".join(sorted(_AL_MASCHILE, key=len, reverse=True)) + r")(?= \*{0,2}TA(?:N|EG)\b)", re.I)
_RE_NUMERO = re.compile(r"\b([Ii]l|[Aa]l|[Dd]al|[Dd]el|[Nn]el|[Ss]ul) (\*{0,2})(?=(?:8\d{0,2}(?:\.\d{3})?|11(?:\.\d{3})?)(?![\d°]|[.,:/]\d))")   # «fino al 11 gennaio», «il 80%»
_RE_QUALE = re.compile(r"(?<!\bil )(?<!\bla )(?<!\bal )(?<!\bdel )(?<!\bnel )(?<!\bdal )(?<!\bsul )(?<!\balla )(?<!\bdella )(?<!\bnella )(?<!\bdalla )(?<!\bsulla )\b([Qq])uale (?=è\b)")
_RE_KW = re.compile(r"\b(?:kw(h?)|Kw(h?)|KW(h?))\b", re.I)


def _come(prima: str, dopo: str) -> str:
    return dopo[:1].upper() + dopo[1:] if prima[:1].isupper() else dopo


def _sistema(pezzo: str) -> str:
    if not re.search(r"[a-z]{2}", pezzo) or ortografia.altra_lingua(pezzo):
        return pezzo
    pezzo = _RE_PLURALE.sub(lambda m: _come(m[1], _PLURALE[m[1].lower()]) + " ", pezzo)
    pezzo = _RE_TAN.sub(lambda m: _come(m[1], _AL_MASCHILE[m[1].lower()]), pezzo)
    pezzo = _RE_NUMERO.sub(lambda m: _come(m[1], _COL_NUMERO[m[1].lower()]) + m[2], pezzo)
    pezzo = _RE_QUALE.sub(r"\1ual ", pezzo)
    pezzo = _RE_KW.sub(lambda m: "kWh" if len(m[0]) == 3 else "kW", pezzo)
    return ortografia.correggi(pezzo)


def regole(testo: str) -> str:
    """Il testo senza gli errori che si vedono dalla forma: «i obiettivi» → «gli obiettivi», «dal inizio» → «dall'inizio», «quale è» → «qual è»."""
    if not testo or len(testo) > 40000:
        return testo
    fuori, da = [], 0
    for m in _FERMO.finditer(testo):
        fuori += [_sistema(testo[da:m.start()]), m[0]]
        da = m.end()
    return "".join(fuori) + _sistema(testo[da:])


_ISTRUZIONI = """Sei un correttore di bozze di madrelingua italiana. Ricevi la risposta che un assistente ha scritto a una persona, a cui dà del tu.
Trova solo gli errori di italiano che un insegnante segnerebbe in rosso: parole che non esistono o scritte male, una parola al posto di un'altra, parole che mancano o di troppo, articoli e
preposizioni sbagliati, accordi (maschile e femminile, singolare e plurale), verbi, apostrofi e accenti, parole straniere dove c'è quella italiana, un «Lei» in mezzo a un testo che dà del tu.
Non toccare lo stile, i fatti, i numeri, i nomi, la punteggiatura, gli elenchi, il codice e le parole inglesi che si usano (email, link, file, app).
Per ogni errore scrivi due righe:
SBAGLIATO: da 2 a 8 parole copiate uguali dal testo
GIUSTO: le stesse parole corrette
Se non ce ne sono scrivi solo: OK"""


def richiesta(testo: str) -> list[dict] | None:
    """Quello che si chiede a chi rilegge. None se non c'e' niente da rileggere."""
    parole = re.findall(r"[a-zàèéìòù]{2,}", _FERMO.sub(" ", testo or "").lower())
    if not CORTA <= len(testo or "") <= LUNGA or len(parole) < 8:
        return None
    return [{"role": "system", "content": _ISTRUZIONI}, {"role": "user", "content": testo}]


_COPPIA = re.compile(r"^[ \t*_-]*SBAGLIATO[ \t*_]*:[ \t*_]*(\S[^\n]*)\n\s{0,20}[*_-]{0,3}[ \t]*GIUSTO[ \t*_]*:[ \t*_]*(\S[^\n]*)", re.M)
_NEGA = re.compile(r"\b(?:non|né|ne'|mai|senza|nessun\w*|niente|nulla|no|sì|si')(?!\w)", re.I)
_SEGNI = re.compile(r"[*_`\[\]<>|#/\\=@{}€$%°()]")   # le parentesi: «obbligato (corretto) a rispondere»
_DUE_VOLTE = re.compile(r"\b(\w+(?: \w+)?)[ ,]+(?:[oe] )?\1\b", re.I)   # «in negozio in negozio», «sfogarti o sfogarti»
_TROPPE_POCHE = re.compile(r"\b(?:tropp|molt|tant)[ie] poch[ie]\b", re.I)
_A_TE = re.compile(r"\b(?:te|ti|tu|tuo|tua|tuoi|tue)\b", re.I)
_DI_ALTRI = re.compile(r"\b(?:loro|suo|sua|suoi|sue)\b", re.I)
_LA_PERSONA = re.compile(r"\b(?:sent\w+|sei|sono|stat[oa]|essere|resta\w*|rimas\w+|stare|stai|sto)\b", re.I)
# Le parole piccole che si possono aggiungere: una parola piena in piu' («un qualcosa lasciato acceso») cambia la frase, non la corregge.
_PICCOLE = frozenset("""a ad al allo alla ai agli alle da dal dallo dalla dai dagli dalle di del dello della dei degli delle in nel nello nella nei negli nelle su sul sullo sulla sui sugli sulle
con per tra fra il lo la i gli le l un uno una e ed o od che chi cui se si ci ne mi ti vi lo ti me te lei lui noi voi loro io tu ho hai ha abbiamo avete hanno è sono sei siamo siete era sia siano
essere avere fare andare dimmi fammi dammi cosa cose quando come dove più anche non""".split())
# In inglese in mezzo a un nome italiano: «Uffizi Gallery» puo' diventare «Galleria degli Uffizi».
_NOMI_INGLESI = frozenset("gallery gardens garden museum street square tower bridge church station park airport beach island palace castle market hill lake river mountain valley old new and the of".split())


def _pulito(pezzo: str) -> str:
    pezzo = pezzo.strip()
    for apre, chiude in ("«»", "“”", '""', "''"):
        if len(pezzo) > 2 and pezzo[0] == apre and pezzo[-1] == chiude:
            pezzo = pezzo[1:-1].strip()
    return pezzo


_ARTICOLO_E_VOCALE = re.compile(r"\b(?:il|del|al|dal|nel|sul|dello|allo|dallo|nello|sullo|della|alla|dalla|nella|sulla) \*{0,2}[aeouàèéòù]", re.I)


def _sicuro(a: str, b: str, davanti: str = "", testo: str = "") -> bool:
    """Il cambio e' piccolo, non tocca quello che la risposta dice e non porta errori nuovi. davanti: le parole prima, testo: la risposta intera."""
    pa, pb = re.findall(r"\w+", a), re.findall(r"\w+", b)
    if not pa or not pb or a == b or len(a) > 160 or len(pa) > 16 or not -3 <= len(pb) - len(pa) <= 3:
        return False
    if re.findall(r"\d+", a) != re.findall(r"\d+", b) or len(_NEGA.findall(a)) != len(_NEGA.findall(b)) or sorted(_SEGNI.findall(a)) != sorted(_SEGNI.findall(b)):
        return False
    if pa == pb or _DUE_VOLTE.search(b) and not _DUE_VOLTE.search(a) or _TROPPE_POCHE.search(b) or regole(b) != b or (
            _ARTICOLO_E_VOCALE.search(b) and not _ARTICOLO_E_VOCALE.search(a)):   # solo la punteggiatura, o un errore suo: «del Andaman»
        return False
    vecchie, nuove = {p.lower() for p in pa}, {p.lower() for p in pb}
    mai_viste = {p for p in nuove - vecchie if not p.isdigit() and p not in _PICCOLE} - manuale.vocabolario()
    # «caparra confirmativa»: la parola nuova dev'essere una che si conosce, o la stessa in un'altra forma («solleciti» → «sollecita»).
    if any(not any(v.startswith(p[:-2]) and len(p) <= len(v) for v in vecchie) for p in mai_viste - set(re.findall(r"\w+", testo.lower()))):
        return False
    if len(_A_TE.findall(b)) < len(_A_TE.findall(a)) or {x.lower() for x in _DI_ALTRI.findall(a)} != {x.lower() for x in _DI_ALTRI.findall(b)} and _DI_ALTRI.search(a):   # di chi si parla
        return False
    if len(pb) > len(pa) and sum(p.lower() not in vecchie and p.lower() not in _PICCOLE for p in pb) > sum(p.lower() not in nuove for p in pa):   # una parola piena in piu'
        return False
    if _LA_PERSONA.search(davanti + a) and [p[:-1] for p in pa] == [p[:-1] for p in pb]:   # «ti senti confusa»: se chi scrive e' uomo o donna lo sa la risposta
        return False
    if any(p[0].isupper() and p.lower() not in nuove and p.lower() not in _NOMI_INGLESI for p in pa[1:]):   # un nome cambiato o sparito
        return False
    in_fila = lambda p: " ".join(sorted(x.lower() for x in p))   # «Uffizi Gallery» e «Galleria degli Uffizi»: le stesse parole in un altro ordine
    return max(SequenceMatcher(None, x, y, autojunk=False).ratio() for x, y in ((a.lower(), b.lower()), (in_fila(pa), in_fila(pb)))) >= 0.5


def applica(testo: str, detto: str, domanda: str = "") -> str:
    """La risposta con le parole corrette da chi l'ha riletta. Quello che non e' sicuro resta com'era."""
    coppie = [(_pulito(a), _pulito(b)) for a, b in _COPPIA.findall((detto or "")[:6000])]
    if len(coppie) > QUANTI:
        return testo
    sue = " ".join((domanda or "").lower().split())
    for a, b in coppie:
        if len(a) < 4 or " ".join(a.lower().split()) in sue:
            continue
        dove = [m.start() for m in re.finditer((r"(?<!\w)" if a[0].isalnum() else "") + re.escape(a) + (r"(?!\w)" if a[-1].isalnum() else ""), testo)]
        if not dove or len(dove) > 1 and len(a.split()) < 3 or not _sicuro(a, b, testo[max(0, dove[0] - 25):dove[0]], testo):   # non c'e', o non si sa quale
            continue
        fermi = [m.span() for m in _FERMO.finditer(testo)]
        for i in reversed(dove):
            if not any(x < i + len(a) and i < y for x, y in fermi):
                testo = testo[:i] + b + testo[i + len(a):]
    return testo
