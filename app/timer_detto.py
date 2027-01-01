"""«Mettimi un timer di 10 minuti»: parte subito, senza un'AI che sbaglia l'ora (31/12/2026).

E' un promemoria come gli altri, che suona al secondo giusto invece che al giro del minuto (promemoria.PRECISI)."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from . import conti_detti, maniere

_N = r"(\d{1,3}(?:[.,]\d)?)"
_DURATA = re.compile(rf"(?:{_N} ?(?:ore|ora|h)\b)?(?: ?e (mezza|mezzo|un quarto|tre quarti)\b)?(?: ?e? ?{_N} ?(?:minut[oi]|min|m)\b)?(?: ?e (mezzo)\b)?")
_CHIEDE = re.compile(r"\A(?:(?:ciao|ehi|jack|ok|per favore|puoi|mi puoi|riesci a|mi) )*(?:(?:metti|mettimi|mettere|mettermi|imposta|impostami|impostare|avvia|avviami|fai partire|fammi partire|fai|fammi|fa|crea|creami|attiva|attivami|setta|settami|dammi|voglio|vorrei|mi serve) )?(?:un |il |nuovo )*(?:timer|conto alla rovescia)\b(.*)\Z")
_FINE = re.compile(r"\A(?:,? ?(?:per favore|grazie|adesso|ora|subito))*\Z")


def chiesto(testo) -> tuple[int, str] | None:
    return _chiesto(testo) or (_chiesto(liscia) if (liscia := maniere.liscia(testo)) else None)


def _chiesto(testo) -> tuple[int, str] | None:
    """(minuti, per che cosa). None = non e' un timer, o non si capisce di quanto."""
    if not isinstance(testo, str) or not 5 <= len(testo) <= 160 or "\n" in testo.strip():
        return None
    t = re.sub(r"\s+", " ", testo.lower()).strip(" .!?")
    t = re.sub(r"\bmezz['’ ]?or(?:a|etta)\b", "30 minuti", re.sub(r"\btre quarti d['’ ]?ora\b", "45 minuti", re.sub(r"\bun quarto d['’ ]?ora\b", "15 minuti", t)))
    t = re.sub(r"\bun['’ ]?\s?ora\b", "1 ora", re.sub(r"\bun minuto\b", "1 minuto", t))
    if not (m := _CHIEDE.match(conti_detti.cifre(t))):
        return None
    resto = re.sub(r"\A ?:? ?(?:da|di|per|tra|fra|a)? ?", "", m[1])
    d = _DURATA.match(resto)
    if not d or not d[0]:
        return None
    num = lambda x: float((x or "0").replace(",", "."))   # noqa: E731
    minuti = num(d[1]) * 60 + num(d[3])
    minuti += {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45}.get(d[2] or "", 0) if d[1] else 0
    minuti += 0.5 if d[4] and d[3] else 0
    dopo = resto[d.end():].strip(" ,")
    if minuti != int(minuti) or not 1 <= minuti <= 24 * 60:   # mezzi minuti e giorni: li tratta l'AI col promemoria
        return None
    cosa = re.match(r"(?:per|che dice|con scritto) (?!favore)([^,.]{2,60})\Z", dopo)
    return (int(minuti), cosa[1].strip() if cosa else "") if cosa or _FINE.match(dopo) else None


def durata(minuti: int) -> str:
    ore, m = divmod(minuti, 60)
    return " e ".join(([f"{ore} or{'a' if ore == 1 else 'e'}"] if ore else []) + ([f"{m} minut{'o' if m == 1 else 'i'}"] if m else []))


def metti(username: str, minuti: int, cosa: str) -> str:
    """Lo mette davvero, lo rilegge e dice a che ora suona. ValueError se non si puo'."""
    from . import promemoria, push
    quando = datetime.now(timezone.utc) + timedelta(minutes=minuti)
    p = promemoria.crea(username, f"Timer finito: {cosa or durata(minuti)}", quando.isoformat())
    if not any(str(x.get("id")) == str(p["id"]) for x in promemoria.elenca(username)):
        raise ValueError("il timer non risulta salvato: riprova.")
    promemoria.al_secondo(quando.timestamp())
    fuso = promemoria.fuso_di(username)
    detto = f"Timer partito{' per ' + cosa if cosa else ''}: {durata(minuti)}, suona alle **{quando.astimezone(fuso):%H:%M}**."
    if not (push.qualche_via() and push.sottoscrizioni_di(username)):
        detto += " Le notifiche sono spente: l'avviso lo vedi quando apri Jack. Per riceverlo anche con Jack chiuso, accendile in Impostazioni > Notifiche."
    return detto
