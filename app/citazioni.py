"""Le parole degli altri dentro una risposta di Jack.

I controlli sulla verita' (ai_router: «ho mandato», «ho comprato», «ti avviso domani» senza uno strumento dietro) leggono
la risposta come se parlasse sempre Jack. Quando invece riferisce un messaggio («Mamma ha scritto: «ho comprato i
biglietti»») quella frase e' di Mamma: prima (fino al 22/12/2026) il controllo la prendeva per una bugia, rimandava Jack
indietro e la risposta giusta si perdeva («Ho solo letto il messaggio, non ne ho mandato nessuno»). Nei test notturni
succedeva in un errore di lettura su sei.

senza_citazioni() sostituisce le parole riferite con spazi, tanti quante erano (applicata due volte da' lo stesso
risultato): le posizioni nel testo non cambiano e
quello che Jack dice di suo, prima e dopo la citazione, resta da controllare.

Dalla forma pero' non si capisce sempre: «16:00 — ho pagato io la cena», senza nome ne' virgolette, sembra una frase di
Jack: provate 2.236 letture giuste con frasi cosi', 880 venivano cambiate (23/12/2026). Se quelle parole le ha appena lette
sullo schermo, in una mail o in un file, in fila e dall'inizio, le ha scritte un altro: letture() le mette da parte e
senza_letture() le toglie."""
from __future__ import annotations

import re

_TRA_VIRGOLETTE = re.compile(r"«[^«»\n]{1,1500}»|“[^“”\n]{1,1500}”|(?<![\w\"])\"[^\"\n]{1,1500}\"(?!\w)")
# «Mamma ha scritto: ...», «Nico dice: ...», «il messaggio di Babbo e': ...»: quello che segue, fino a fine riga. Solo in
# terza persona: «ho scritto a Marco: ...» e' Jack che racconta cosa ha fatto.
_HA_DETTO = re.compile(
    r"(?i)(?<!\bnon )\b(?:ha|hanno|aveva)\s+(?:appena\s+|gia'\s+|già\s+|poi\s+|anche\s+)?(?:scritto|risposto|detto|mandato|"
    r"inviato|aggiunto|chiesto)\b[^:\n]{0,70}:(?=\s|\*|$)|"
    r"\b(?:dice|scrive|risponde|chiede)\b[^:\n]{0,50}:(?=\s|\*|$)|"
    r"\b(?:messaggio|messaggi|risposta)\s+(?:di|da|del|della)\s+[^:\n]{1,50}:(?=\s|\*|$)")
# «- **Nico** (20:30): ...», «1. Luca, 20:00: ...»: una riga di conversazione riportata.
# I «+» in piu' (\W*+) non tornano indietro: su una riga di migliaia di asterischi, tornando, passavano minuti.
_CHI_E_ORA = re.compile(r"(?m)^\W*+(?:\d+[.)]\s*+)?[*_]*+[A-ZÀ-Ý][\w .'’&-]{0,40}?[*_]*+\s*+[,(–—-]*+\s*+[*_]*+\(?[^()\n:]{0,20}?"
                        r"\d{1,2}[:.]\d{2}[^:\n]{0,12}:(?=\s|\*)")


# «Ti ha scritto oggi: oggetto «Documenti». Gli ho risposto che passi giovedì»: chiuse le virgolette parla di nuovo Jack.
_POI_VIRGOLETTE = re.compile(r"(?i)[\s*_]*(?:(?:l['’])?oggetto[\s*_:]+(?:è\s+)?)?[«“\"]")


def _spazi(t: str) -> str:
    """Restano le virgolette e il punto finale: si vede ancora dove comincia e finisce la citazione."""
    chiusa = t[-1] in "»”\"" and len(t) > 2
    dentro = t[1:-1] if chiusa else t[1:]
    punto = dentro[-1] if dentro and dentro[-1] in ".!?…" else ""
    return t[0] + " " * (len(dentro) - len(punto)) + punto + (t[-1] if chiusa else "")


def senza_citazioni(testo: str) -> str:
    """Il testo con le parole riferite di altri al posto di spazi (stessa lunghezza, stessi a capo)."""
    if not isinstance(testo, str) or not testo:
        return ""
    righe = _TRA_VIRGOLETTE.sub(lambda m: _spazi(m.group()), testo).split("\n")
    prima = ""        # l'ultima riga con qualcosa dentro
    citando = False   # dentro un blocco «> ...» che riporta un messaggio
    for i, riga in enumerate(righe):
        # Aperta e mai chiusa, una risposta tagliata («la nonna ha fatto le l): dalla prima dopo l'ultima chiusa.
        if "«" in riga or "“" in riga:
            dopo = max(riga.rfind("»") + 1, riga.rfind("”") + 1, len(riga) - 1501)
            if (aperta := min((p for p in (riga.find("«", dopo), riga.find("“", dopo)) if p >= 0), default=len(riga))) < len(riga) - 1:
                righe[i] = riga = riga[:aperta] + _spazi(riga[aperta:])
        if riga.lstrip().startswith(">"):
            # Un blocco citato vale come parole d'altri solo se la riga sopra lo presenta («Mamma ha scritto:»).
            citando = citando or prima.rstrip(" *_").endswith(":")
            if citando:
                righe[i] = " " * len(riga)
                continue
        elif riga.strip():
            citando = False
        fine = [m.end() for r in (_HA_DETTO, _CHI_E_ORA) for m in [r.search(riga)] if m]
        if riga.strip():
            prima = riga
        # Dopo i due punti c'e' il messaggio senza virgolette: fino a fine riga. Con le virgolette e' gia' tolto, e quello
        # che viene dopo lo dice Jack («Mamma ha scritto: «va bene». Ho mandato la mail»).
        if fine and not _POI_VIRGOLETTE.match(riga, min(fine)):
            f = min(fine)
            righe[i] = riga[:f] + " " * (len(riga) - f)
    return "\n".join(righe)


# ---- le parole che Jack ha appena letto (uno schermo, una mail, un file)
_PAROLA = re.compile(r"[^\W_]+")
_UGUALI = str.maketrans("àáèéìíòóùúl10", "aaeeiioouuiio")   # letti dall'immagine «l», «I» e «1» si confondono, come «O» e «0»
_IN_FILA = 4        # tante parole uguali, dall'inizio di una frase: non e' un caso
_MASSIMO = 120_000  # caratteri letti in una risposta: oltre bastano gli ultimi
_SCHERMO = 40_000   # fino a qui possono essere scritte lette dallo schermo, con qualche lettera sbagliata: le cerca anche cosi'
_ORA = re.compile(r"(?<![\d:.,])(\d{1,2})[:.](\d{2})(?![\d:.,]\d)")
_POI_ORA = re.compile(r"\W*[(\[|—–·-]\s*(\d{1,2})[:.](\d{2})(?!\d)")
_NON_E_UN_NOME = re.compile(r"(?i)(?:all[ae]|dall[ae]|verso|ore|oggi|ieri|poi|quindi|io)$")   # «Alle 16:00 ho pagato» lo dice Jack


def _parole(riga: str) -> list[tuple[int, int, str]]:
    return [(m.start(), m.end(), m[0] if m[0].isdigit() else m[0].casefold().translate(_UGUALI)) for m in _PAROLA.finditer(riga)]


# «Ha pagato lui» e «ho pagato lui» non sono la stessa frase letta male: queste paroline sono giuste come sono.
_PAROLINE = frozenset(p.translate(_UGUALI) for p in "ho ha hai non no io tu lui lei ti mi ci vi si gli le lo la il in un al da di me te se e o a i ne".split())


def _quasi(mia: str, sua: str) -> bool:
    """La stessa parola, con al massimo una lettera letta male."""
    if mia == sua:
        return True
    if abs(len(mia) - len(sua)) > 1 or mia.isdigit() or len(mia) < 4 and sua in _PAROLINE:
        return False
    i = next((i for i, (x, y) in enumerate(zip(mia, sua)) if x != y), min(len(mia), len(sua)))
    return mia[i + 1:] == sua[i + 1:] or mia[i:] == sua[i + 1:] or mia[i + 1:] == sua[i:]


def _in_comune(mie: list, sue, storte: int = 0) -> int:
    """Quante parole uguali, dalla prima; storte: quante, fra le prime quattro (e poi ogni otto), possono avere una lettera diversa."""
    k = male = 0
    while k < min(len(mie), len(sue)):
        if mie[k] != sue[k]:
            male += 1
            if male > storte * (1 + k // 8) or not _quasi(mie[k], sue[k]):
                break
        k += 1
    return k


def _inizi(riga: str, parole: list) -> list[int]:
    """Le parole con cui puo' cominciare un messaggio: la prima, e quelle dopo un segno («Ennio: ho…», «— ho…») o dopo un'ora."""
    return [i for i, (da, _a, _p) in enumerate(parole)
            if not i or riga[parole[i - 1][1]:da].strip() or parole[i - 1][2].isdigit()]


def letture(testi) -> dict:
    """Le frasi lette, pronte da ritrovare: «lunghe» (le prime _IN_FILA parole, e per lo schermo anche solo le prime due o le altre due -> le
    parole fino a fine riga), «corte» (i messaggi di meno parole, interi), «ore» e «storte» (se qualche lettera puo' essere sbagliata). Vuoto
    se non ha letto niente."""
    tutto = "\n".join(t for t in testi if isinstance(t, str))[-_MASSIMO:]
    storte = len(tutto) <= _SCHERMO
    lunghe: dict = {}
    corte: set = set()
    for riga in dict.fromkeys(tutto.split("\n")):
        parole = _parole(riga[:4000])
        inizi = _inizi(riga, parole)
        for n, i in enumerate(inizi):
            coda = [p for _da, _a, p in parole[i:i + 80]]
            fine = (inizi[n + 1] if n + 1 < len(inizi) else len(parole)) - i
            if len(coda) >= _IN_FILA:
                for chiave in ((tuple(coda[:4]), (0, *coda[:2]), (2, *coda[2:4])) if storte else (tuple(coda[:4]),)):
                    if len(simili := lunghe.setdefault(chiave, [])) < 40:
                        simili.append(coda)
            if fine < _IN_FILA:
                corte.add(tuple(coda[:fine]))
    return {"lunghe": lunghe, "corte": corte, "storte": storte, "ore": {(int(h), m) for h, m in _ORA.findall(tutto)}} if lunghe or corte else {}


def _quante_lette(mie: list, fine: int, lette: dict) -> int:
    """Le parole di `mie` (la frase finisce dopo `fine`) che ha appena letto, dalla prima; 0 se non le ha lette."""
    lunghe, corte, storte = lette["lunghe"], lette["corte"], int(lette["storte"])
    quante = max([fine if tuple(mie[:fine]) in corte else 0, *(_in_comune(mie, sue, storte) for sue in lunghe.get(tuple(mie[:4]), ()))])
    if quante or not storte:
        return quante
    if fine < _IN_FILA:
        return fine if any(len(c) == fine and _in_comune(mie, c, 1) == fine for c in corte) else 0
    return max((k for chiave in ((0, *mie[:2]), (2, *mie[2:4])) for sue in lunghe.get(chiave, ()) if (k := _in_comune(mie, sue, 1)) >= _IN_FILA), default=0)


def _con_l_ora(riga: str, da: int, a: int, ore) -> bool:
    """«16:00 — ho pagato», «| 16:00 | Ennio | ho pagato |», «ho pagato (16:00)»: accanto c'e' l'ora letta, e prima al massimo un nome."""
    prima = riga[:da]
    nome = re.findall(r"[^\W\d_]+", prima)
    dopo = _POI_ORA.match(riga, a)
    return (any((int(h), m) in ore for h, m in _ORA.findall(prima)) and len(nome) <= 3
            and all(p[0].isupper() and not _NON_E_UN_NOME.match(p) for p in nome)
            or bool(dopo and (int(dopo[1]), dopo[2]) in ore))


def senza_letture(testo: str, lette: dict, tutte: bool = True, di_jack=None) -> str:
    """Il testo senza le frasi che Jack ha appena letto, al loro posto spazi (stessa lunghezza). Bastano _IN_FILA parole uguali
    dall'inizio della frase; con tutte=True, o con accanto l'ora letta, anche un messaggio piu' corto, se c'e' tutto e solo quello
    («fatto», «ho pagato»). di_jack(frase): True se quella frase potrebbe averla detta lui (la cosa che gli e' stata chiesta): allora
    resta, se non c'e' l'ora."""
    if not lette or not isinstance(testo, str):
        return testo
    righe = testo.split("\n")
    for n, riga in enumerate(righe):
        parole = _parole(riga)
        tolte = 0   # le parole gia' tolte
        inizi = _inizi(riga, parole)
        for x, i in enumerate(inizi):
            if i < tolte:
                continue
            mie = [p for _da, _a, p in parole[i:i + 80]]
            quante = _quante_lette(mie, (inizi[x + 1] if x + 1 < len(inizi) else len(parole)) - i, lette)
            if not quante or all(p.isdigit() for p in mie[:quante]):
                continue
            da, a = parole[i][0], parole[i + quante - 1][1]
            if not _con_l_ora(riga, da, a, lette["ore"]) and (
                    quante < _IN_FILA and not (tutte and (quante > 1 or i)) or di_jack and di_jack(riga[da:a])):
                continue
            righe[n] = righe[n][:da] + " " * (a - da) + righe[n][a:]
            tolte = i + quante
    return "\n".join(righe)


_RIGA_RIPORTATA = re.compile(r"\s*(?:[-*•–>]\s|\||\d{1,2}[.)]\s|\W{0,3}\d{1,2}[:.]\d{2}(?!\d))|[^:\n]{2,60}:(?=[\s*])")


def senza_elenchi(testo: str) -> str:
    """Il testo senza le righe di elenchi e tabelle e senza quello che segue i due punti: li' si riporta quello che c'e' scritto. Serve quando
    parola per parola non si ritrova: una mail in inglese raccontata in italiano («- ti ho mandato il contratto»)."""
    return "\n".join(r[:m.end()] + " " * (len(r) - m.end()) if (m := _RIGA_RIPORTATA.match(r)) else r for r in testo.split("\n"))
