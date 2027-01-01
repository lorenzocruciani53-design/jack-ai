"""Un file di testo passato da un programma all'altro con la codifica sbagliata: «perchÃ©», «cittÃ », «lâ€™acqua». Che lettera era si sa con esattezza, e' un conto: l'AI andava a occhio e cambiava le parole
(«el fiö el dorma giamò» diventava «giamâ», AI vera, 2/1/2027). Si aggiusta quello che si legge; il file resta com'e'.

- a_posto(testo): il testo con le lettere giuste, o lo stesso testo se non c'e' niente di rotto. Un testo che spiega il difetto («Ã¨» sta per «è») resta com'e'."""
import re

_CP = {bytes([b]).decode("cp1252"): b for b in range(0x80, 0x100) if b not in (0x81, 0x8d, 0x8f, 0x90, 0x9d)}
_BYTE = {**{chr(b): b for b in range(0x80, 0x100)}, **_CP}
_CODA = "[" + "".join(re.escape(c) for c, b in _BYTE.items() if 0x80 <= b <= 0xBF) + "]"
_PEZZO = re.compile(rf"[ÂÃÄÅÆË]{_CODA}|[âï]{_CODA}{{2}}|ð{_CODA}{{3}}")
_SICURO = re.compile(rf"Ã{_CODA}|â€{_CODA}|Â[°«»·€£§©®\xa0]")
_BUONE = re.compile(r"[\x81\x8d\x8f\x90\x9dˆ˜‚ƒ†‡‰‹›À-ÖØ-öø-ÿŒœŠšŽž€–—‘’“”„•…™\u00a0°«»·£§©®¡¿ªº¹²³¼½¾´¨¸\u0100-\u017f\ufeff\u00ad¬¢¤¥¦±µ¶×÷\u2190-\u2bff\U0001f000-\U0001faff\ufe0f\u200d]")
_GIA_GIUSTE = re.compile(r"[àèéìíòóùúäëïöüçñâêîôû’“”«»](?![€\x80-\xbf])")
_A_SPAZIO = re.compile(rf"(?<=[a-zà-ÿ])Ã(?![^\W\d_]|(?!\xa0){_CODA})" + r"(?:\xa0| (?= )|(?=[ \t]*(?:[,.;:!?)»\"'\n]|\Z))| ?)")   # la «à» e' «Ã» piu' uno spazio che non va a capo: spesso diventa uno spazio qualunque, o sparisce
_VIRGOLETTE = re.compile("â€(?=[\\s.,;:!?)]|\\Z)")   # «â€» e un byte che in Windows non c'e': le virgolette chiuse


def _lettera(m: re.Match) -> str:
    try:
        vera = bytes(_BYTE[c] for c in m[0]).decode("utf-8")
    except (UnicodeDecodeError, KeyError):
        return m[0]
    return vera if _BUONE.fullmatch(vera) and (m[0][0] not in "ÆË" or vera in "ƒˆ˜") else m[0]


def _una_volta(testo: str) -> str:
    sicuri = len(_SICURO.findall(testo))
    if not sicuri or len(_GIA_GIUSTE.findall(_PEZZO.sub(" ", testo))) * 2 > sicuri:   # le lettere giuste ci sono gia': parla del difetto, o e' di un'altra lingua
        return testo
    prima = testo
    testo = _PEZZO.sub(_lettera, testo)
    if testo == prima:
        return testo
    if _SICURO.search(testo.replace("Ã\xa0", "")):   # rotto due volte: prima si finisce
        return testo
    testo = _VIRGOLETTE.sub("”", testo)
    return _A_SPAZIO.sub(lambda m: "à" + (" " if m[0] == "Ã " and re.match(r"\w", testo[m.end():m.end() + 1]) else ""), testo)


def a_posto(testo: str) -> str:
    if not isinstance(testo, str) or "Ã" not in testo and "â€" not in testo and "Â" not in testo:
        return testo
    nuovo = _una_volta(_una_volta(testo))   # rotto due volte: «perchÃƒÂ©»
    return testo if _SICURO.search(nuovo) else nuovo


NOTA = ("gli accenti di questo file erano rotti («Ã¨» al posto di «è»): qui sono gia' giusti: copiali cosi' come sono, lettera per lettera, anche nel dialetto. Nel file invece sono ancora rotti: se li vuole a posto anche li', "
        "riscrivilo intero con questo testo")
