"""Il programma è girato senza errori, e quello che ha scritto è rovinato (2/1/2027).

«Ora escono 30 iscritti»: era vero, ma nell'elenco c'era «Ã‰lodie», perché tre file di tre paesi li leggeva tutti con la stessa codifica, e le note con un punto e virgola dentro spostavano le colonne. Jack aveva
guardato solo il numero stampato. Quello che un programma ha appena scritto lo riapre l'app, e guarda due cose che non hanno bisogno di un'AI:
- gli accenti: «Ã¨», «â€™» o «�» che nei file di partenza non c'erano;
- le tabelle: le righe di un .csv con più (o meno) colonne dell'intestazione.
Se era già così nei file dell'utente si sta zitti."""
from __future__ import annotations

import csv
import re

from . import codifica_sbagliata

DI_TESTO = re.compile(r"\.(?:csv|tsv|txt|md|html?|json|xml|srt|vcf|ics)\Z", re.I)
QUANTI, VOLTE = 4, 3   # file riaperti dopo un comando, e note in una richiesta
_ROTTA = re.compile(rf"[\w'’-]{{0,20}}(?:{codifica_sbagliata._SICURO.pattern}|\ufffd)[\w'’‰€™-]{{0,20}}")


_PORTOGHESE = re.compile(r"(?<![\w])(?:IRM|MANH|AMANH|ALEM|CRIST|MAÇ|ROM|VIL|AN|F|L|CAMPE|CIDAD|ÓRF|ARTES)Ã(?=[…’”“‘»›\u009d])")   # «IRMÃ…», «“IRMÃ”»: è scritto giusto


def _accenti(testo: str, prima: str) -> str:
    """La prima parola con le lettere rotte che prima non c'era."""
    return next((m[0] for _, m in zip(range(200), _ROTTA.finditer(testo)) if m[0] not in prima and not _PORTOGHESE.search(testo, max(0, m.start() - 12), m.end() + 1)), "")


def _prima_tabella(testo: str) -> str:
    """Fino alla riga vuota dopo cui comincia un'altra cosa: una seconda tabellina, «Generato il…»."""
    return re.split(r"(?<=\n)[ \t;,\r]{0,40}\n", testo[:2_000_000], maxsplit=1)[0] if testo.count("\n") < 200_000 else testo


def _colonne(testo: str, segno: str) -> tuple[int, int, int, str] | None:
    """(la riga, quante colonne, quante dovevano essere, la riga com'è) della prima che non torna."""
    righe = [r for r in _prima_tabella(testo).split("\n") if r.strip()][:3000]
    if len(righe) < 3 or segno not in righe[0]:
        return None
    try:
        divise = list(csv.reader(righe, delimiter=segno))
    except csv.Error:
        return None
    if len(divise) != len(righe):   # una casella con un «a capo» dentro: le righe non si contano così
        return None
    capo = len(divise[0])
    storte = [(n, len(c), capo, righe[n - 1]) for n, c in enumerate(divise, 1) if len(c) != capo]
    buona = max((n for n, c in enumerate(divise, 1) if len(c) == capo), default=0)
    if segno == "," and capo > 1 and len(storte) > 0.5 * len(righe) and all(k > capo and re.search(r"(?:^|,)\s?-?\d{1,9},\d{2}(?:,|\s*$)", r) for _n, k, _c, r in storte):   # «Luce,61,20»: la virgola dei centesimi fa una colonna in più, dappertutto
        return storte[0]
    storte = [x for x in storte if x[1] > capo or x[0] < buona and not re.match(r"\W{0,3}(?:sub ?)?total", x[3], re.I)]   # «Totale;154,70» e «Generato il…» in fondo vanno bene così
    return storte[0] if storte and capo > 1 and len(storte) <= 0.5 * len(righe) else None   # più della metà: l'intestazione è un'altra cosa, un titolo


def guarda(stato: dict, scritti: dict[str, str], uscita: str, prima: str) -> str:
    """Da aggiungere al risultato del comando. scritti: {file che ha appena scritto: testo}; prima: quello che si era letto nei file dell'utente, e quello che ha scritto lui."""
    if stato.get("uscita_guasta", 0) >= VOLTE:
        return ""
    cose = []
    for nome, testo in [*scritti.items(), ("", uscita)]:
        dove = f"in «{nome}»" if nome else "in quello che ha stampato"
        if parola := _accenti(testo, prima):
            cose.append(f"{dove} c'è «{parola}»: " + ("una lettera accentata è andata persa" if "\ufffd" in parola else "gli accenti sono rotti") + ". Un file è stato letto con la codifica sbagliata, e non è detto che siano tutti uguali: ognuno va "
                        "provato con «utf-8-sig» e, solo se dà errore, con «cp1252» (mai «latin-1» o «errors=» per far sparire l'errore)")
        if nome.lower().endswith((".csv", ".tsv")):
            segno = "\t" if nome.lower().endswith(".tsv") else max(";,\t", key=(testo.split("\n", 1)[0]).count)
            if (s := _colonne(testo, segno)) and s[3].strip() not in prima:
                cose.append(f"{dove} la riga {s[0]} ha {s[1]} colonne e l'intestazione {s[2]}: «{s[3].strip()[:160]}». " + ("C'è un separatore dentro a un testo: i file .csv si scrivono col modulo csv, che mette le virgolette" if s[1] > s[2] else "Manca qualcosa in quella riga"))
    if not cose:
        return ""
    stato["uscita_guasta"] = stato.get("uscita_guasta", 0) + 1
    return "\n\n(Controllo fatto da Jack riaprendo quello che il programma ha scritto) " + "; e ".join(dict.fromkeys(cose)) + ". Correggi il programma, rilancialo e riguarda: finché resta così non è a posto. I file di partenza dell'utente non cambiarli."


def da_riaprire(cambiati) -> list[str]:
    """I file di testo che il comando ha scritto, da [[percorso, «nato» | «cambiato» | «sparito»]], non quelli dei programmi."""
    fuori = [str(x[0]) for x in (cambiati if isinstance(cambiati, list) else []) if isinstance(x, (list, tuple)) and len(x) > 1 and x[1] in ("nato", "cambiato")]
    return [p for p in fuori if DI_TESTO.search(p) and not re.search(r"(?:^|[\\/])(?:node_modules|\.git|__pycache__|\.venv|venv)(?:[\\/]|$)", p)][:QUANTI]
