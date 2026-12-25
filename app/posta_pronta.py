"""«Manda una mail a…» da chi non ha la posta collegata (25/12/2026).

Jack diceva «non posso» e basta, o ritoccava il testo dettato. Adesso la mail arriva pronta in un riquadro col tasto «Apri nella posta»
(static/markdown.js), gia' compilata: la manda l'utente. Oggetto e testo dettati per intero non passano da nessuna AI: restano identici."""
import re

from . import smista

_POSTA = r"\b(?:e-?mail|mail|pec|posta elettronica)\b"
_INDIRIZZO = re.compile(r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,4}")
_MANDA = re.compile(r"^(?:(?:ciao|senti|scusa|jack|per favore|ora|adesso|poi|ok|puoi|potresti|riesci a|vorrei|voglio|devi|mi)[ ,]+){0,5}"
                    r"(?:(?:manda|invia|spedisci|inoltra)(?:gli|le|lo|la|li|ci|re|rgli|rle)?\b|(?:mandar|inviar|spedir)\w*|scrivi(?:gli|le)?\b(?= (?:una? |a|al|alla|per|via)\b))")
_DETTATA = re.compile(r"""(?is)\boggetto\s*:?\s*[«"“](?P<oggetto>[^»"”\n]{1,200})[»"”].{0,40}?\b(?:testo|messaggio|corpo)\s*:?\s*[«"“](?P<testo>.{1,4000}?)[»"”]\s*[.!]?\s*\Z""")
CHIUSA = ("La tua posta non è collegata a Jack, quindi non posso spedirla io: con «Apri nella posta» la trovi già scritta, devi solo premere Invia.")


def chiede(chiesto) -> bool:
    """Vuole che una mail parta adesso, non solo un testo da avere."""
    if not isinstance(chiesto, str) or not 8 <= len(chiesto) <= 5000:
        return False
    piana = " ".join(smista._senza_accenti(chiesto[:400]).split())
    return bool(_MANDA.match(piana) and (re.search(_POSTA, piana) or _INDIRIZZO.search(chiesto[:400])) and not re.search(r"\b(?:whatsapp|telegram|sms|promemoria)\b", piana))


_ANCHE_SCHEDE = re.compile(r"\b(?:segna|aggiung|registr|fissa|prenot|modific|cambia|metti|annota|fattur|preventiv)\w*")


def solo_mail(chiesto) -> bool:
    """La mail e basta: niente da scrivere nelle schede del Team, e non una fattura o un preventivo (si mandano dalla loro pagina)."""
    return chiede(chiesto) and ("sollecit" in chiesto.lower() or not _ANCHE_SCHEDE.search(" ".join(smista._senza_accenti(chiesto).split())))


def dettata(chiesto: str) -> str:
    """La risposta intera, se ha gia' detto a chi, l'oggetto e il testo ('' = la scrive Jack)."""
    m = _DETTATA.search(chiesto)
    a = list(dict.fromkeys(_INDIRIZZO.findall(chiesto[:m.start()]))) if m else []
    if not a or "```" in m["testo"]:
        return ""
    return f"```testo\nA: {', '.join(a)}\nOggetto: {' '.join(m['oggetto'].split())}\n\n{m['testo'].strip()}\n```\n{CHIUSA}"


_FIRMA_JACK = re.compile(r"\n[ \t]*(?:[-–—]+[ \t]*)?Jack[ \t]*[.!]?(?:[ \t]*\n[ \t]*(?:il tuo |l'|la tua )?assistente[^\n]{0,40})?\s*\Z")


def fedele(argomenti: dict, chiesto, nome: str = "") -> dict:
    """La mail come l'ha dettata, anche se l'AI l'ha ritoccata (il 25/12/2026 ci aggiungeva il totale con l'IVA), e firmata da chi la manda: non da Jack."""
    m = _DETTATA.search(chiesto) if chiede(chiesto) else None
    if m:
        return {**argomenti, "oggetto": " ".join(m["oggetto"].split()), "testo": m["testo"].strip()}
    testo = argomenti.get("testo")
    if isinstance(testo, str) and nome.strip().lower() != "jack" and _FIRMA_JACK.search(testo[-200:]):
        testo = testo[:-200] + _FIRMA_JACK.sub(f"\n{nome.strip()}" if nome.strip() else "", testo[-200:])
        return {**argomenti, "testo": testo.rstrip()}
    return argomenti


def forma() -> str:
    return ("\n\n[COME SCRIVERE LA RISPOSTA (nota dell'app: seguila senza citarla). Subito la mail, in un blocco che comincia con ```testo e finisce con ```: prima riga «A: » e l'indirizzo che conosci (se non lo sai "
            "salta questa riga, non inventarlo), poi «Oggetto: …», una riga vuota, il testo. Se il testo te l'ha dettato resta identico, parola per parola, senza conti o frasi in più; se no scrivilo tu coi soli fatti che ti ha "
            f"dato. Sotto il blocco solo questa frase: «{CHIUSA}» Non dire mai di averla mandata.]")
