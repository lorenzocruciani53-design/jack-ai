"""Lavori precisi su un testo o su un elenco scritto nella richiesta: estrarre email e numeri, sostituire una parola, contarla, togliere accenti o «a capo», numerare le
righe, il girone di un torneo, quanto pesa ogni voce di spesa (1/1/2027). Un'AI gratuita ne salta un pezzo o ne cambia un altro; il programma no. "" se non e' sua."""
from __future__ import annotations

import re
import secrets
import unicodedata

from .conti_detti import scritto

_DA = r"(?: (?:da|dal|dai|in|nel|a|al|del|di)(?: (?:questo|questa|questi|queste|seguente|seguenti|mio))?(?: (?:testo|frase|messaggio|elenco|lista|righe|parole))?)?"
_CASO = secrets.SystemRandom()
_COSA = {"email": r"[\w.+-]{1,64}@[\w-]{1,60}(?:\.[\w-]{1,30}){1,4}", "link": r"https?://[^\s<>\"']{1,500}|\bwww\.[^\s<>\"']{1,300}",
         "numeri": r"(?<![\w.,])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\w])|(?<![\w.,])-?\d{1,15}(?:,\d+)?(?!\w)", "telefon": r"(?<![\w.,])(?:\+\d{1,3}[ .]?)?(?:3\d{2}|0\d{1,3})[ ./-]?\d{3,4}[ .-]?\d{2,4}(?:[ .-]?\d{1,3})?(?!\w)"}


def _blocco(testo: str) -> str:
    return f"```testo\n{testo.strip()}\n```" if testo.strip() and "```" not in testo else ""


def _voci(testo: str) -> list[str]:
    a_capo = "\n" in testo.strip()
    return [x for x in (re.sub(r"^\s{0,20}(?:[-•*]|\d{1,3}[.)])\s{1,5}", "", p).strip(" .;") for p in (testo.split("\n") if a_capo else re.split(r",\s|;|,(?=\D)", testo))) if x]


def _euro(v: float) -> str:
    t = scritto(round(v, 2))
    return (t + "0" if "," in t and len(t.split(",")[1]) == 1 else t) + " €"


def _spese(voci: str, percento: bool, soldi: bool) -> str:
    righe = []
    for p in re.split(r"[,;\n]\s*(?=[^\d\s])", voci):
        m = re.fullmatch(r"([^\W\d][^\d:=€]{0,40}) ?[:=]? ?(?:€ ?)?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,9}(?:,\d{1,2})?) ?(?:€|euro)?", " ".join(p.split()).rstrip(" ."))
        if not m:
            return ""
        righe.append((m[1].strip(), float(m[2].replace(".", "").replace(",", "."))))
    totale = sum(v for _, v in righe)
    if not 2 <= len(righe) <= 60 or not totale:
        return ""
    bello = _euro if soldi else scritto
    testa = "| Voce | Importo |" + (" Quota |" if percento else "")
    return (testa + "\n|---|---|" + ("---|" if percento else "") + "\n" + "\n".join(f"| {n[:1].upper() + n[1:]} | {bello(v)} |" + (f" {scritto(v / totale * 100, 1)}% |" if percento else "") for n, v in righe)
            + f"\n| **Totale** | **{bello(totale)}** |" + (" 100% |" if percento else ""))


def _girone(nomi: list[str]) -> str:
    """Tutti contro tutti: ogni giornata ognuno gioca una volta; coi nomi dispari uno riposa."""
    giro = [*nomi] + ([None] if len(nomi) % 2 else [])
    fuori = []
    for g in range(len(giro) - 1):
        coppie = [(giro[k], giro[-1 - k]) for k in range(len(giro) // 2)]
        riposa = next((a or b for a, b in coppie if not a or not b), "")
        fuori.append(f"**Giornata {g + 1}**" + (f" (riposa {riposa})" if riposa else "") + "\n" + "\n".join(f"- {a} – {b}" for a, b in coppie if a and b))
        giro = [giro[0], giro[-1], *giro[1:-1]]
    return "\n\n".join(fuori) + f"\n\nSono {len(nomi) * (len(nomi) - 1) // 2} partite. Per il ritorno si rifanno le stesse a campi invertiti."


def _nomi(t: str) -> list[str]:
    n = [x.strip(" .«»\"'") for x in re.split(r",|;|\n|\s+(?:e|ed)\s+", t)]
    return n if all(n) and len({x.lower() for x in n}) == len(n) and all(len(x) <= 40 and len(x.split()) <= 4 for x in n) else []


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 8 <= len(testo) <= 6000 or "```" in testo:
        return ""
    t = re.sub(r"(?i)\A(?:(?:jack|per favore|ok|ciao|puoi|mi puoi|potresti)[ ,]{1,3}){0,3}", "", testo.replace("’", "'").strip())
    if m := re.fullmatch(r"(?is)(?:sostituisci|cambia|rimpiazza) (?:la parola |tutte le parole |ogni )?[«\"“']?([^\s«»\"“”':]{1,40})[»\"”']? con (?:la parola )?[«\"“']?([^\s«»\"“”':]{1,40})[»\"”']?" + _DA + r" ?:\s*(.{2,5000})", t):
        nuovo, volte = re.subn(rf"(?i)(?<!\w){re.escape(m[1])}(?!\w)", lambda x: m[2][:1].upper() + m[2][1:] if x[0][:1].isupper() and not m[1][:1].isupper() else m[2], m[3])
        return _blocco(nuovo) + f"\nL'ho cambiata {volte} {'volta' if volte == 1 else 'volte'}." if volte and _blocco(nuovo) else ""
    if m := re.fullmatch(r"(?is)quante volte (?:c'è|compare|appare|si ripete|trovi|è scritta|è scritto)(?: la parola| il nome| scritto)? [«\"“']?([^\s«»\"“”':]{1,40})[»\"”']?" + _DA + r" ?:\s*(.{2,5000})", t):
        n = len(re.findall(rf"(?i)(?<!\w){re.escape(m[1])}(?!\w)", m[2]))
        dentro = len(re.findall(re.escape(m[1]), m[2], re.I)) - n
        return f"**{n}** {'volta' if n == 1 else 'volte'}" + (f", e altre {dentro} dentro parole più lunghe." if dentro else ".")
    if m := re.fullmatch(r"(?is)(?:estrai(?:mi)?|trova(?:mi)?|tira(?:mi)? fuori|prendi|elenca(?:mi)?) (?:solo )?(?:tutt[ie] )?(?:gli |le |i |l')?(?:indirizzi )?(e-?mail|mail|link|numeri di telefono|telefoni|cellulari|numeri)" + _DA + r" ?:\s*(.{3,5500})", t):
        cosa = "email" if "mail" in m[1].lower() else "link" if m[1].lower() == "link" else "numeri" if m[1].lower() == "numeri" else "telefon"
        trovati = list(dict.fromkeys(x.rstrip(".,;)") for x in re.findall(_COSA[cosa], m[2]))) if cosa != "numeri" else re.findall(_COSA[cosa], m[2])
        return _blocco("\n".join(trovati)) if trovati else "Lì dentro non ce ne sono."
    if m := re.fullmatch(r"(?is)(?:togli|elimina|leva|rimuovi) (?:tutti )?(?:gli |i |la |le |l')?(accenti|a capo|numeri|punteggiatura|righe vuote|emoji)" + _DA + r" ?:\s*(.{2,5500})", t):
        cosa, x = m[1].lower(), m[2]
        x = {"accenti": lambda: "".join(c for c in unicodedata.normalize("NFD", x) if not unicodedata.combining(c)), "a capo": lambda: re.sub(r" {2,}", " ", re.sub(r"[ \t]{0,50}\n[ \t\n]{0,50}", " ", x)),
             "numeri": lambda: re.sub(r" {2,}", " ", re.sub(r"\d+", "", x)), "punteggiatura": lambda: re.sub(r" {2,}", " ", re.sub(r"[.,;:!?«»\"“”()\[\]…]", "", x)),
             "righe vuote": lambda: "\n".join(r for r in x.split("\n") if r.strip()), "emoji": lambda: re.sub(r" {2,}", " ", "".join(c for c in x if unicodedata.category(c) != "So" and c not in "\ufe0f\u200d"))}[cosa]()
        return _blocco(x)
    if m := re.fullmatch(r"(?is)(?:metti (?:la |l')?)?(?:maiuscola|iniziale maiuscola|iniziali maiuscole|le iniziali maiuscole) (?:a|di|in) (?:ogni parola|tutte le parole) ?:\s*(.{2,3000})", t):
        return _blocco(re.sub(r"(?<![\w'])\w|(?<=')\w(?=\w\w)", lambda x: x[0].upper(), m[1]))
    if m := re.fullmatch(r"(?i)(?:inverti|gira|rovescia) (?:l'ordine delle|le) parole" + _DA + r" ?:\s*([^\n]{3,1500})", t):
        return _blocco(" ".join(reversed(m[1].split())))
    if m := re.fullmatch(r"(?is)numera(?:mi)? (?:queste |questo |le |l')?(?:righe|elenco|lista|voci) ?:\s*(.{3,5000})", t):
        voci = _voci(m[1])
        return _blocco("\n".join(f"{k}. {v}" for k, v in enumerate(voci, 1))) if 2 <= len(voci) <= 300 else ""
    if m := re.fullmatch(r"(?is)(?:mescola(?:mi)?|metti in ordine casuale|metti a caso)(?: l'ordine di)?(?: (?:questi|queste|i|le))?(?: (?:nomi|voci|parole|righe|domande))? ?:\s*(.{3,3000})", t):
        voci = _voci(m[1])
        if not 2 <= len(voci) <= 300:
            return ""
        _CASO.shuffle(voci)
        return _blocco("\n".join(voci))
    if m := re.fullmatch(r"(?is)(?:fai |fammi |crea(?:mi)? |prepara(?:mi)? )?(?:gli |il |un |le )?(?:abbinamenti|accoppiamenti|calendario|girone|partite|torneo)(?: (?:(?:per|di|del) (?:un |il )?)?(?:torneo|girone|campionato))?(?: all'italiana| tutti contro tutti)? (?:tra|fra|con|per)(?: queste squadre| questi giocatori)? ?:?\s*(.{5,1200}?)(,? (?:all'italiana|tutti contro tutti))?[ .!]{0,3}", t):
        nomi = _nomi(m[1])
        return _girone(nomi) if 3 <= len(nomi) <= 20 and re.search(r"(?i)all'italiana|tutti contro tutti", t) else ""
    if m := re.fullmatch(r"(?is)(?:(qual è la percentuale|che percentuale è|calcola la percentuale|in percentuale|quanto pesa|quanto incide)(?: di)? (?:ogni|ciascuna|ciascun|per ogni) (?:voce|spesa)|(?:fammi|fai|crea(?:mi)?) (?:una |la )?tabella (?:con|delle|di) (?:le |queste |mie |le mie )?(spese|voci|entrate)( (?:e|con) (?:le |la )?(?:percentual[ei]|quot[ae]))?) ?:\s*(.{5,3000})", t):
        return _spese(m[4].strip().rstrip("."), bool(m[1] or m[3]), bool(re.search(r"(?i)€|euro|spes[ae]|affitto|bollett\w+|entrate|stipendio", t)))
    return ""
