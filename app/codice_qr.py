"""«Mi fai un QR code che apre il mio sito?»: il codice vero lo fa il programma, non il generatore di immagini (31/12/2026).

Prima lo disegnava l'AI delle foto: sembrava un QR, e il telefono non lo leggeva. Qui si capisce che cosa ci va dentro (un link, il Wi-Fi di casa, un
numero, una mail, un testo) e il disegno e' esatto. Se non si capisce, si chiede. Solo regole, niente AI."""
from __future__ import annotations

import io
import re

from . import campi, maniere

_QR = r"(?:qr ?-?(?: ?code)?|codice qr|codici qr)"
_LO_VUOLE = re.compile(rf"\b(?:fa(?:mmi|i|cci|re|rmi)|crea(?:mi|re|rmi)?|gener(?:a|ami|are|armi)|mi serv(?:e|irebbe)|vorrei|voglio|dammi|manda(?:mi)?|prepara(?:mi)?|ho bisogno di|puoi farmi|mi fai|mi crei) (?:\w+ ){{0,3}}?{_QR}\b|^\W*(?:un )?{_QR} (?:per|con|che|del|di) ")
# «Come faccio a leggere un QR?», «il QR di WhatsApp»: non e' da fare.
_ALTRO = re.compile(r"\b(?:a (?:cosa|che) serv\w+|come (?:si|faccio|funziona|leggo)|legger\w*|leggi|scansion\w+|inquadr\w+ (?:il|un) qr (?:di|del)|whatsapp web|green pass|cos'e|che cos|truff\w+|sicur\w+|excel|tabella|python|script|app (?:che|per)|programma|pagina web|\d+ (?:qr|codici))\b")
_LINK = re.compile(r"https?://[^\s<>\"'«»)]+|(?<![@\w.])(?:www\.)?(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:it|com|net|org|eu|space|app|shop|store|online|info|io|me|site|dev|page|biz|tv|link)(?:/[^\s<>\"'«»)]*)?(?![\w@])", re.I)
_MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_NUMERO = re.compile(r"(?<![\w./])(?:\+|00)?\d(?:[ .-]?\d){7,13}(?![\w/])")
_WIFI = re.compile(r"\bwi-? ?fi\b|\brete (?:di casa|del (?:locale|bar|negozio))\b", re.I)
_RETE = re.compile(r"\b(?:rete|nome|ssid|si chiama|chiamata)(?: (?:e'|è|della rete|rete|si chiama|del wi-?fi))*\s*[:=]?\s*(?:[«\"“']([^»\"”']{1,32})[»\"”']|([^\s,;]{1,32}(?: (?!(?:e |con |la |è ){0,3}(?:password|pass|chiave|psw|pw|con|e|per|grazie)\b)[^\s,;]{1,32}){0,4}))", re.I)
_CHIAVE = re.compile(r"\b(?:password|pass|chiave|psw|pw)(?: (?:e'|è|del wi-?fi))*\s*[:=]?\s*(?:[«\"“']([^»\"”']{8,63})[»\"”']|(\S{8,63}))", re.I)
_VIRGOLETTE = re.compile(r"[«\"“]([^»\"”]{1,300})[»\"”]")
_DI_PRIMA = re.compile(r"\b(?:sito|app|gioco|pagina|link|quello)\b(?: (?:\w+ ){0,3}?(?:hai fatto|abbiamo fatto|di prima|di sopra|appena))?|\bquest[oa]\b")
_NOMI_VUOTI = frozenset("wifi wi-fi rete password casa e con la il del della di mia mio e' è si chiama".split())

CHE_COSA = "Che cosa deve aprire il codice QR? Scrivimi il link, un numero di telefono, una mail o un testo. Per il Wi-Fi mi servono il nome della rete e la password."


def _pulito(link: str) -> str:
    link = link.rstrip(".,;:!?")
    return link if re.match(r"(?i)https?://", link) else "https://" + link


def _protetto(s: str) -> str:
    return re.sub(r'([\\;,:"])', r"\\\1", s)

# «un QR con scritto ciao»: senza virgolette il testo e' quello che viene dopo, fino in fondo (1/1/2027)
_CON_SCRITTO = re.compile(r"(?i)\b(?:con (?:su |dentro )?(?:scritto|la scritta|il testo)|che dic[ae]|con scritto dentro)\s?:?\s(?!(?:il|lo|la|i|gli|le|un|una|mio|mia)\s(?:mio |mia |nostro |nostra )?(?:link|sito|numero|indirizzo|nome|menu|menù|contatto)\b)([^\n]{2,300}?)(?: (?:da stampare|per favore|grazie))?[.!?]?$")


def contenuto(testo: str) -> tuple[str, str]:
    """(quello che va nel codice, che cosa succede quando si inquadra), ("", "") se non c'e'."""
    if _WIFI.search(testo):
        rete = next((x for m in _RETE.finditer(testo) if (x := (m[1] or m[2]).strip()) and len(x) <= 32 and (x.lower() not in _NOMI_VUOTI or x == "Casa")), "")
        chiave = _CHIAVE.search(testo)
        if rete and chiave:
            return f"WIFI:T:WPA;S:{_protetto(rete)};P:{_protetto(chiave[1] or chiave[2])};;", f"si collega al Wi-Fi «{rete}» senza scrivere la password"
        if not _LINK.search(testo):
            return "", ""
    if m := _MAIL.search(testo):
        return f"mailto:{m[0]}", f"prepara una mail a {m[0]}"
    if m := _LINK.search(testo):
        return _pulito(m[0]), f"apre {_pulito(m[0])}"
    if m := _NUMERO.search(testo):
        numero = re.sub(r"[^\d+]", "", m[0])
        if re.search(r"\bwhats ?app\b", testo, re.I):
            numero = re.sub(r"^(?:\+|00)", "", numero)
            numero = numero if len(numero) > 10 else "39" + numero
            return f"https://wa.me/{numero}", f"apre una chat WhatsApp con {m[0].strip()}"
        return f"tel:{numero}", f"chiama {m[0].strip()}"
    if m := _VIRGOLETTE.search(testo) or _CON_SCRITTO.search(" ".join(testo.split())):
        return m[1].strip(), f"mostra il testo «{m[1].strip()[:80]}»"
    return "", ""


def _ultimo_link(history) -> str:
    for m in reversed(list(history or ())[-12:]):
        if m.get("role") == "assistant" and isinstance(m.get("content"), str) and (trovati := re.findall(r"https?://[^\s<>\"'«»)*\]]+", m["content"])):
            return _pulito(trovati[-1])
    return ""


def chiede(chiesto) -> bool:
    if not isinstance(chiesto, str) or len(chiesto) > 600:
        return False
    piano = campi._piatto(re.sub(r"https?://\S+", " ", chiesto))
    return bool(_LO_VUOLE.search(piano)) and not _ALTRO.search(piano)


def cosa_metterci(chiesto, history=()) -> tuple[str, str] | None:
    """Che cosa mettere nel codice: ("", "") = lo chiede ma non dice che cosa, None = non chiede un QR."""
    ultima = next((m for m in reversed(list(history or ())) if m.get("role") == "assistant"), {})
    risponde = isinstance(chiesto, str) and len(chiesto) <= 400 and str(ultima.get("content") or "").startswith(CHE_COSA[:40])
    if not chiede(chiesto) and not risponde:
        if not isinstance(chiesto, str) or len(chiesto) > 600 or not (liscia := maniere.liscia(chiesto)) or not chiede(liscia):
            return None
        chiesto = liscia   # «mi potresti fare un QR per…»
    dentro = contenuto(chiesto)
    if dentro[0] or _WIFI.search(chiesto):
        return dentro
    if _DI_PRIMA.search(campi._piatto(chiesto)) and (link := _ultimo_link(history)):
        return link, f"apre {link}"
    return None if risponde else ("", "")


def disegna(dentro: str) -> bytes:
    """Il PNG, nero su bianco, col bordo che serve ai telefoni e grande abbastanza da stampare."""
    import segno  # solo quando serve
    codice = segno.make(dentro, error="m", micro=False)
    fuori = io.BytesIO()
    codice.save(fuori, kind="png", scale=max(6, 1000 // (codice.symbol_size()[0] + 8)), border=4)
    return fuori.getvalue()


def detto(succede: str) -> str:
    return f"Ecco il codice QR: chi lo inquadra col telefono {succede}. Se lo stampi, fallo largo almeno 2 centimetri e lascia il bordo bianco intorno."
