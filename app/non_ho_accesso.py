"""«Mi dispiace, non ho accesso ai file del tuo computer. Puoi incollare qui il contenuto?»: il computer e' li', collegato, e gli strumenti li ha tutti.

Trovato dando a 187 richieste note una risposta pigra (1/1/2027): la scusa che finisce con una domanda passava, anche dopo che l'app aveva gia' aperto la cartella.
- manca():  la si rimanda a guardare;
- verita(): se lo ripete, le frasi false si tolgono e si dice com'e' andata.
- «Non posso agire sul tuo PC da qui: è spento o scollegato», e l'ultimo gesto li' sopra e' riuscito un momento prima (1/1/2027): _spento().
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


_E_SPENTO = re.compile(r"\b(?:[eè]|e['’]|risulta|sembra|resta|is|seems|ist|est|est[aá])\s+(?:ora |adesso |al momento |per ora |attualmente |gi[aà] )?(?:spento|scollegato|disconnesso|offline|irraggiungibile|non (?:[eè] )?(?:collegato|raggiungibile|acceso|connesso)|"
                       r"(?:switched |turned |powered )?off\b|disconnected|not connected|ausgeschaltet|getrennt|[ée]teint|d[ée]connect[ée]|apagado|desconectado|desligado)", _I)
_NON_E = re.compile(r"\b(?:pc|computer|portatile)\b[^.!?\n]{0,40}\bnon (?:[eè]|risulta|sembra) (?:pi[uù] |ancora |ora |adesso |al momento )?(?:collegat|raggiungibil|acces|conness)\w*|\b(?:appena|quando|non appena) (?:il |lo |la )?(?:tuo )?[\w-]{2,30} (?:si (?:ricollega|riaccende|riconnette)|torna (?:acceso|collegato|online))", _I)
_COSA_E = re.compile(r"\b(?:pc|computer|portatile|notebook|laptop|ordinateur|ordenador|computador)\b", _I)
_ALTRO = re.compile(r"\b(?:schermo|monitor|wi-?fi|bluetooth|stampante|scanner|telefono|router|tastiera|mouse|cuffie|audio|microfono|webcam|risparmio|disco|chiavetta)\b", _I)
# «Se il computer è spento la copia non parte», «il portatile di Anna è spento»: e' una spiegazione, o un altro computer
_CASOMAI = re.compile(r"\b(?:se|quando|finch[eé]|qualora|nel caso(?: in cui)?|ogni volta che|a meno che|anche|mentre|if|when|while|unless|wenn|falls|si|quand|lorsque|cuando|quando)\s(?:\w{1,24}(?:['’]\s?|\s)){0,3}(?:pc|computer|portatile|notebook|laptop|ordinateur|ordenador|computador)\b", _I)
_DI_UN_ALTRO = re.compile(r"\b(?:[Pp][Cc]|[Cc]omputer|[Pp]ortatile|[Nn]otebook|[Ll]aptop)\s(?:(?:d(?:i|el(?:l[ao]|l['’])?|ei|egli|elle)|in|al(?:l[ao]|l['’])?|nel(?:l[ao]|l['’])?)\s?[^\W\d_]|n?\.?\s?\d|[A-Z]{1,6}-?\d)")
NOTA_SPENTO = ("Hai scritto che il PC dell'utente e' spento o scollegato: non e' vero. L'ultimo gesto li' sopra e' riuscito adesso. Se manca ancora qualcosa falla tu, subito, coi tuoi strumenti; se e' gia' tutto fatto rispondi "
               "dicendo che cosa hai fatto, senza parlare di PC spento.")


def _spento(stato: dict, risposta) -> str:
    """La frase che dice spento il PC su cui l'ultimo gesto e' appena riuscito. "" se non c'e', o se puo' essere vero."""
    fatti = [(n, str(e)) for n, _a, e in stato.get("fatti_pc") or [] if n.startswith("pc_")]
    if not isinstance(risposta, str) or not fatti or re.match(r"\s*(?:Errore|NON |FERMATO|PAUSA)", fatti[-1][1]) or any(re.search(r"(?i)\bspento\b|scollegat|ricollega", e[:400]) for _n, e in fatti):
        return ""
    nomi = {m[1].strip().lower() for _n, e in fatti if (m := re.match(r"\s{0,9}([\w .-]{2,30}): ", e))}
    if re.search(r"\b(?:spegn\w*|spent\w*|scolleg\w*|altro (?:pc|computer))\b", str(stato.get("chiesto") or ""), _I) or len(nomi) > 1:
        return ""
    for m in _FRASI.finditer(risposta[:8000]):
        frase = m[0].strip()
        senza = re.sub(r"«[^»\n]{0,300}»|\"[^\"\n]{0,300}\"|“[^”\n]{0,300}”", " ", frase)
        if _CASOMAI.search(senza) or _DI_UN_ALTRO.search(senza) or not (_E_SPENTO.search(senza) or _NON_E.search(senza)):
            continue
        if 0 < len(frase) < 700 and not _ALTRO.search(frase) and (_COSA_E.search(frase) or any(n in frase.lower() for n in nomi)) and (_E_SPENTO.search(frase) or _NON_E.search(frase)):
            return frase
    return ""


def manca(stato: dict, risposta) -> str:
    return "" if not stato.get("sul_pc") else NOTA if dice(risposta) else NOTA_SPENTO if _spento(stato, risposta) else ""


def verita(stato: dict, risposta):
    """Lo dice ancora: via la scusa e la richiesta di incollare."""
    for _ in range(4):
        if not stato.get("sul_pc") or not (falsa := _spento(stato, risposta)):
            break
        risposta = re.sub(r"\n{3,}", "\n\n", risposta.replace(falsa, "", 1)).strip() or "Il lavoro sul computer è andato avanti fin qui. Scrivimi «controlla» e guardo che non manchi niente."
    if not stato.get("sul_pc") or not (falsa := dice(risposta)):
        return risposta
    resta = "".join(m[0] for m in _FRASI.finditer(risposta) if not (m[0].strip() == falsa or dice(m[0]) or _INCOLLA.search(m[0]))).strip()
    resta = re.sub(r"^(?:mi dispiace|purtroppo|sorry|i['’]m sorry)[^.!?\n]{0,40}[.,!]?\s*", "", resta, flags=_I).strip()
    vero = "Al tuo computer ci arrivo, ma questa volta non sono andato fino in fondo. Scrivimi «riprova» e ricomincio da lì."
    return f"{resta}\n\n{vero}" if len(re.findall(r"\w+", resta)) > 5 else vero
