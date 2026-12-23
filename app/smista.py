"""Prima di rispondere, conviene guardare sul web? O il manuale lo sa gia'? (23/12/2026)

Le regole scritte a mano (da_cercare.py, regole.py) prendono le domande piu' comuni, ma le persone chiedono in mille modi: «mi trasferisco in Belgio, a chi
lo devo dire?» non ha nessuna delle parole giuste. Nell'esame grande (scripts/qualita) le risposte con le pagine davanti erano giuste 9 volte su 11, quelle
a memoria 130 su 179. Qui lo decide un'AI svelta, mentre l'app prepara il resto; se non fa in tempo si va avanti come prima. Le si fanno vedere anche i
titoli delle voci del manuale (manuale.py) che forse c'entrano: «ho trovato delle palline nere dietro la cucina» sono i topi.

Al motore di ricerca vanno parole scelte dall'AI sull'argomento, mai la frase di chi scrive: e quello che somiglia a un nome, a un codice o a un indirizzo
si toglie qui, senza fidarsi di lei."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from . import campi, conoscenti, da_cercare, regole

LUNGA = 600          # una domanda vera e' corta: piu' lunga di cosi' e' quasi sempre un testo da lavorare
TEMPO = 2.5          # secondi, poi si risponde senza
PAROLE = 10
ACCESO = True        # le prove che contano le chiamate all'AI lo spengono

_SENZA_WEB = (campi.CHIACCHIERA, campi.TESTO, campi.TRADUZIONE, campi.RIASSUNTO, campi.CODICE)   # se l'app e' sicura che e' uno di questi, le pagine non servono

_ISTRUZIONI = """Una persona in Italia scrive a un assistente. Prima di risponderle, conviene controllare sul web? Rispondi con una riga sola, senza spiegare:
CERCA: <da 4 a 9 parole per un motore di ricerca>
   se la risposta giusta dipende da una regola, una legge, un ufficio, una scadenza, un importo, un prezzo, i passi per fare una cosa su un telefono, un
   programma o un sito, una dose, un rischio per la salute o la sicurezza, una compatibilita', un periodo o un posto, un fatto preciso che a memoria si sbaglia
NO
   se e' un saluto, uno sfogo, un testo da scrivere, correggere, riassumere o tradurre, un conto con i numeri gia' dati, un esercizio, un indovinello, un
   parere, un'idea, codice da scrivere, una spiegazione che si trova in ogni libro di scuola, o una cosa che sa solo chi scrive
Nelle parole da cercare solo l'argomento: mai nomi di persone o di ditte, indirizzi, numeri di telefono, fatti privati. Per leggi, tasse, uffici e lavoro
aggiungi «Italia {anno}»; per telefoni e programmi il nome del modello o del programma, se c'e'."""
_CON_LE_SCHEDE = """

Ma prima guarda queste schede, gia' pronte e controllate:
{schede}
Se una risponde proprio a quello che chiede, scrivi solo «SCHEDA: numero» (o due numeri, se servono tutte e due) invece di CERCA o NO. Se parlano d'altro, anche
con le stesse parole, fai come se non ci fossero."""


_CONTO = re.compile(r"\d\s*(?:[-+*/:x×÷^]|per|diviso|piu|meno)\s*\d")
_PAROLE_DI_UN_CONTO = re.compile(r"\b(?:quanto|quant|fa|fanno|calcola\w*|risultato|con|usa|usando|dimmi|dire|sai|per|diviso|piu|meno|della?|una?)\b")


def _solo_un_conto(testo: str) -> bool:
    """«Quanto fa 12 x 7? usa la calcolatrice»: sul web non c'e' niente da guardare."""
    return bool(_CONTO.search(testo)) and not re.search(r"[a-z]{3}", _PAROLE_DI_UN_CONTO.sub(" ", testo))


def _senza_accenti(testo: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", testo.lower().replace("’", "'")) if unicodedata.category(c) != "Mn")


def da_chiedere(chiesto, history=()) -> bool:
    """Vale la pena di chiederlo? Solo per una domanda corta, che non sia un saluto, un testo incollato ne' una cosa fra lui e chi conosce."""
    if not ACCESO or not isinstance(chiesto, str) or not 12 <= len(chiesto) <= LUNGA or len(chiesto.split()) < 3 or campi.e_un_saluto(chiesto):
        return False
    prima = [m["content"] for m in list(history or ()) if m.get("role") == "user" and isinstance(m.get("content"), str)][-6:]
    campo, sicuro = campi.campo(chiesto, prima)
    if campo in _SENZA_WEB and sicuro >= 2:
        return False
    if len(chiesto.strip().partition("\n")[2].strip()) > 120 or "```" in chiesto or "http" in chiesto:
        return False
    piano = _senza_accenti(chiesto)
    return not _solo_un_conto(piano) and not da_cercare.privata(chiesto, history) and not conoscenti.chiede_di_loro(piano)


def richiesta(chiesto: str, history, adesso: datetime, schede: list[str] | None = None) -> list[dict]:
    """La domanda con quello che si diceva prima («e per mio figlio?» da sola non dice niente). schede: i titoli delle voci del manuale in forse."""
    prima = [(m["role"], " ".join(m["content"].split())[:300]) for m in list(history or ())[-4:] if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
    filo = "".join(f"{'PERSONA' if chi == 'user' else 'ASSISTENTE'}: {testo}\n" for chi, testo in prima)
    pronte = _CON_LE_SCHEDE.format(schede="\n".join(f"{n}. {s}" for n, s in enumerate(schede, 1))) if schede else ""
    return [{"role": "system", "content": _ISTRUZIONI.format(anno=adesso.year) + pronte},
            {"role": "user", "content": (f"PRIMA SI DICEVANO:\n{filo}\nADESSO " if filo else "") + f"LA PERSONA SCRIVE:\n{chiesto.strip()}"}]


def schede_scelte(detto: str, quante: int) -> list[int]:
    """«SCHEDA: 2» -> [1]. Al massimo due; i numeri che non esistono non contano."""
    m = re.match(r"^\W*SCHED[AE]\b\W*(\d[\d ,e]*)", (detto or "").strip())
    return list(dict.fromkeys(int(n) - 1 for n in re.findall(r"\d+", m[1]) if 1 <= int(n) <= quante))[:2] if m else []


_CODICI = re.compile(r"\S*@\S*|\b(?=\w*\d)(?=\w*[a-z])\w{9,}\b|\b\d{5,}\b|\b(?:via|viale|corso|piazza|vicolo|largo)\s+[a-z]\w+(?:\s+\d+)?", re.I)
_MAIUSCOLA_DENTRO = re.compile(r"(?<![.!?:\n«\"(])\s([A-ZÀ-Þ][a-zà-ÿ']{2,})")
# Le maiuscole che servono a cercare: posti, marche, programmi. Tutte le altre che ha scritto l'utente possono essere persone o ditte.
_SI_PUO = frozenset("""italia italiano roma milano torino napoli europa ue inps inail asl caf aci pra isee spid cie iphone ipad android samsung xiaomi huawei motorola oppo pixel
google apple microsoft windows mac macbook excel word powerpoint outlook gmail whatsapp telegram instagram facebook tiktok youtube netflix spotify amazon ebay vinted subito paypal postepay
satispay chrome safari firefox edge drive foto maps meet zoom teams canva photoshop wordpress python javascript java linux ubuntu github docker trenitalia italo ryanair easyjet
airbnb booking ikea bosch whirlpool samsung lg sony hp epson canon brother fiat ford toyota volkswagen renault peugeot natale pasqua capodanno ferragosto epifania stato comune regione ministero
agenzia entrate poste polizia carabinieri prefettura questura tribunale tachipirina moment oki aspirina brufen voltaren augmentin zitromax gaviscon
svizzera turchia egitto londra inghilterra america parigi barcellona madrid berlino vienna praga budapest lisbona atene amsterdam bruxelles new york dublino""".split()) | frozenset(regole.PAESI.split())


def pulisci(detto: str, chiesto: str) -> str:
    """Le parole da cercare, o "" se non serve cercare. Quello che puo' essere di una persona non esce."""
    m = re.match(r"^\W*CERCA\b\W*(.+)", (detto or "").strip())
    if not m:
        return ""
    parole = re.sub(r"\bNO\b\W*$", "", m[1]).strip(" «»\"'*.;:<>")
    parole = " ".join(re.sub(r"[«»\"*<>|]", " ", _CODICI.sub(" ", parole)).split())
    sue = {_senza_accenti(p) for p in _MAIUSCOLA_DENTRO.findall(chiesto)} - _SI_PUO
    tenute = [p for p in parole.split() if (n := _senza_accenti(p).strip(".,;:?!'")) not in conoscenti.NOMI and n not in sue]
    parole = " ".join(tenute[:PAROLE])
    return parole if len(tenute) >= 2 and len(parole) >= 8 and not da_cercare._DATI_PERSONALI.search(parole) else ""

