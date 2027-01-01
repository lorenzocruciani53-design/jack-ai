"""«Mi dispiace, non ho accesso ai file del tuo computer. Puoi incollare qui il contenuto?»: il computer e' li', collegato, e gli strumenti li ha tutti.

Trovato dando a 187 richieste note una risposta pigra (1/1/2027): la scusa che finisce con una domanda passava, anche dopo che l'app aveva gia' aperto la cartella.
- manca():  la si rimanda a guardare;
- verita(): se lo ripete, le frasi false si tolgono e si dice com'e' andata.
Solo la scusa generale. «Non posso aprirlo, e' protetto da una password», «Windows nega l'accesso alla cartella» sono cose vere, e restano. Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

_I = re.IGNORECASE
_TUO = (r"(?:al|sul|del|dal|nel|il|ai|dei|i|alla|alle|agli|gli|le|lo)\s+(?:(?:file|documenti|programmi|cartelle|contenuti|contenuto|schermo|desktop|sistema|dati)\s+(?:che (?:si trovano|sono|stanno|hai) )?(?:locali\s+)?(?:presenti\s+|salvati\s+)?(?:sul|del|nel|dal|di)\s+)?"
        r"(?:tuo\s+|tuoi\s+|tua\s+|tue\s+|vostro\s+|suo\s+)(?:computer|pc|mac|schermo|desktop|dispositivo|disco|sistema|file|documenti|cartelle|cartella|programmi)\b")
_SCUSE = (
    re.compile(rf"\b(?:non (?:ho|dispongo di|possiedo) (?:\w+ ){{0,2}}accesso|non (?:posso|riesco ad?|sono in grado di|ho (?:la possibilit[aà]|modo) di) (?:\w+ ){{0,2}}(?:acceder\w*|aprir\w*|vedere|legger\w*|interagire con|controllar\w*|toccare|modificar\w*))\s+(?:direttamente\s+|a distanza\s+)?{_TUO}", _I),
    re.compile(r"\b(?:sono (?:solo |soltanto )?un(?:['’]\s?|a |o )?(?:modello|assistente|ia\b|intelligenza)|(?:come|in quanto|essendo) (?:un(?:['’]\s?|a )?)?(?:modello|assistente|ia\b|ai\b|intelligenza))[^.!?\n]{0,90}\bnon (?:ho|posso|sono in grado|riesco)\b", _I),
    re.compile(r"\b(?:i (?:don['’]?t|do not) have (?:\w+ ){0,2}access|i (?:can['’]?t|cannot|am (?:not able|unable) to|['’]m (?:not able|unable) to) (?:\w+ ){0,1}(?:access|open|see|read|control|interact with))\s+(?:to )?(?:the )?(?:files? (?:on|in) )?your (?:computer|pc|mac|files?|screen|desktop|device|documents|folders?)\b", _I),
    re.compile(r"\b(?:ich (?:habe (?:leider )?keinen (?:direkten )?zugriff|kann (?:leider )?nicht) (?:direkt )?auf (?:deine?n?|ihre?n?) (?:computer|pc|dateien|bildschirm|ordner)|je n['’]ai pas (?:directement )?acc[eè]s (?:à|a|aux) (?:ton|ta|tes|votre|vos)? ?(?:fichiers|ordinateur|[ée]cran|dossiers)|"
               r"no tengo acceso (?:directo )?a (?:tu|tus|su|sus) (?:ordenador|computadora|archivos|pantalla|carpetas)|n[ãa]o tenho acesso (?:direto )?(?:ao|aos|[àa]s?) (?:teu|teus|seu|seus|suas|tua|tuas) (?:computador|arquivos|ficheiros|tela|pastas))\b", _I),
)
_INCOLLA = re.compile(r"\b(?:(?:puoi|potresti|dovresti|devi|prova a|ti chiedo di|basta) )?(?:incoll\w{1,5}|copi(?:a|armi|are) e incoll\w{1,5}|carica(?:mi|re|rlo|rli)?|allega(?:mi|re|rlo|rli)?)\b[^.!?\n]{0,120}(?:\bqui\b|\bin chat\b|\bil (?:contenuto|testo)\b)|\b(?:paste|upload|share)\b[^.!?\n]{0,80}\b(?:here|content|text)\b", _I)
# C'e' un motivo, ed e' una cosa vera.
_UN_MOTIVO = re.compile(r"\b(?:protett\w|password|permess[oi]|amministratore|negat\w|rifiuta\w*|bloccat\w|in uso|danneggiat\w|rovinat\w|spento|scollegat\w|non [eè]['’]? collegat\w|account|accesso con|accedere con|denied|locked|encrypted|admin\w*|offline|gesperrt|verweigert|refus[ée]|denegado|negado)\b", _I)
_FRASI = re.compile(r"[^.!?\n]*(?:[.!?]+[»”\")*_]*|\n|$)")
NOTA = ("Hai scritto che non hai accesso al computer dell'utente: non e' vero. E' acceso e collegato a te adesso, e i tuoi strumenti aprono cartelle, file, programmi e siti li' sopra. Non chiedergli di incollare o allegare niente: "
        "guarda tu, adesso, coi tuoi strumenti, e fai quello che ha chiesto.")


def dice(risposta) -> str:
    """La frase falsa, "" se non c'e'."""
    if not isinstance(risposta, str):
        return ""
    for m in _FRASI.finditer(risposta[:8000]):
        frase = m[0].strip()
        if len(frase) < 700 and not _UN_MOTIVO.search(frase) and any(s.search(frase) for s in _SCUSE):
            return frase
    return ""


def manca(stato: dict, risposta) -> str:
    return NOTA if stato.get("sul_pc") and dice(risposta) else ""


def verita(stato: dict, risposta):
    """Lo dice ancora: via la scusa e la richiesta di incollare."""
    if not stato.get("sul_pc") or not (falsa := dice(risposta)):
        return risposta
    resta = "".join(m[0] for m in _FRASI.finditer(risposta) if not (m[0].strip() == falsa or dice(m[0]) or _INCOLLA.search(m[0]))).strip()
    resta = re.sub(r"^(?:mi dispiace|purtroppo|sorry|i['’]m sorry)[^.!?\n]{0,40}[.,!]?\s*", "", resta, flags=_I).strip()
    vero = "Al tuo computer ci arrivo, ma questa volta non sono andato fino in fondo. Scrivimi «riprova» e ricomincio da lì."
    return f"{resta}\n\n{vero}" if len(re.findall(r"\w+", resta)) > 5 else vero
