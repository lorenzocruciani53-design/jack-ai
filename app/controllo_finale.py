"""Un secondo sguardo a lavoro finito, prima di dire «fatto» (25/12/2026).

Otto lavori mai visti, fatti con un'AI vera: sei sbagliati, e quasi tutti raccontati come riusciti. Le foto di tre anni nella stessa cartella e «le ho divise per anno»; il numero nuovo
attaccato al vecchio e «ho cambiato il numero». I controlli di fine_lavoro conoscono gli errori gia' visti; questi erano nuovi, e nei fatti si leggevano benissimo: bastava rileggere la
richiesta accanto a quello che aveva risposto il computer. E' quello che si chiede qui, a parte e senza la chiacchierata di mezzo: chi ha fatto il lavoro si crede.

Una domanda corta, una volta sola, e solo quando c'era da cambiare qualcosa sul computer. Se manca un pezzo Jack ha un altro giro per finirlo; se il controllo si sbaglia, ripete la
risposta. Se l'AI non risponde si va avanti come prima: non ferma mai niente."""
from __future__ import annotations

import json
import re

from . import azioni_pc, estranei

ISTRUZIONI = """Sei il controllore di un assistente che lavora sul computer di una persona. Ricevi la RICHIESTA della persona, i FATTI (i gesti dell'assistente e che cosa ha risposto davvero il computer: sono sicuri) e la RISPOSTA che l'assistente sta per dare. Devi dire se quello che la persona ha chiesto e' successo davvero, tutto e alla lettera.

1. Dividi la richiesta in pezzi: che cosa, quali (tutti? uno solo? uno per ognuno?), dove, quanto, quando, a chi, con che nome.
2. Per ogni pezzo cerca nei FATTI la riga che lo dimostra. Della RISPOSTA non fidarti: puo' dire cose non successe. Un gesto finito con «Errore», «NON FATTO», «SENZA EFFETTO», «FERMATO» non e' fatto.
3. Confronta i valori lettera per lettera: un numero attaccato a un altro, un'altra citta', un'altra cartella, un nome diverso, una cosa sola al posto di una per ognuno, non vanno bene.
4. Non va bene neanche quello che e' stato cambiato senza che la persona lo chiedesse (un file in piu', uno buttato, uno spostato altrove).

Quello che il computer dice di aver controllato («controllato», «salvato», «adesso dice…») e' fatto, e i conti che ha fatto lui sono giusti: non rifarli. Se una cosa non si puo' fare (il programma o il file non c'e') e la risposta lo dice, va bene. Non cercare il pelo nell'uovo e non pretendere gesti che la richiesta non dice: chiudere finestre, aprire il file, ricontrollare.

Rispondi solo con questo JSON, in italiano:
{"pezzi": [{"chiede": "...", "nei_fatti": "...", "ok": true}], "manca": ""}
«manca» resta vuoto se la richiesta e' soddisfatta; se no una frase sola: che cosa non e' stato fatto, o che cosa e' sbagliato."""

_MASSIMO = 9000   # caratteri di fatti: una domanda corta costa e dura poco
TEMPO, GETTONI = 9, 800   # secondi che si aspettano, e quanto puo' scrivere: di solito risponde in due o tre
# Che cosa vuol dire «fai»: se chiede soltanto di sapere una cosa non c'e' niente di fatto da ricontrollare, e la risposta la guarda fine_lavoro.
_DA_FARE = re.compile(
    r"\b(?:mett|spost|copi[ao]|rinomin|cre[ao]\b|crea(?:mi|re)|scriv|aggiung|cambi|modific|correg|sostitu|salv|stamp|convert|comprim|estra[ei]|scompatt|unis|divid|separ|smist|butt|elimin|cancell|togli|svuot|prenot|iscriv|registr|inseri|rinnov|segna|"
    r"compil|mand|invi|carica|scaric|disegn|color|schiar|ritagli|ridimension|traduci|esport|import|attiv|disattiv|accend|spegn|impost|chiudi|affianc|fa(?:mmi|i|cci)|ordin[ai]|organizz|sistem|riempi|"
    r"put|move|copy|rename|create|make|write|add|change|replace|save|print|convert|zip|extract|merge|split|delete|remove|book|register|sign|enter|fill|send|upload|download|draw|export|turn|set|close|sort|"
    r"leg(?:e|en)?|verschieb|kopier|erstell|schreib|[äa]nder|speicher|druck|l[öo]sch|buch|trag|schick|zeichn|schlie(?:ß|ss)|mets|d[ée]plac|cr[ée]e|[ée]cri|ajout|chang|enregistr|imprim|supprim|r[ée]serv|envoi|dessin|ferm|"
    r"pon|muev|cop|escrib|a[ñn]ad|guard|borr|reserv|env[íi]|dibuj|cierr|coloc|mov|escrev|acrescent|mud|imprima|apag|desenh|fech)\w*", re.I)
_CAMBIANO = {"clicca", "scrivi", "libero", "regola", "spegni", "chiudi", "finestra"}
_NON_RIUSCITO = re.compile(r"(?i)\bnon (?:sono riuscit|ci sono riuscit|ho potuto|ho trovat|è stato possibile|si può|posso|esiste|risulta|c['’]è)|\bnon (?:l['’]ho|le ho|li ho|la ho|lo ho|ho) (?:ancora )?(?:fatt|complet|finit)|"
                           r"\b(?:could(?: not|n['’]t)|can(?:no|['’])t|was(?: not|n['’]t) able|unable to)\b")


def segna(stato: dict, nome: str, argomenti: dict, esito: str) -> None:
    """Un passo del lavoro, con le parole del computer. Si tiene corto: basta per rileggerlo."""
    if not nome.startswith(("pc_", "mostra_", "esegui_", "crea_", "scrivi_", "modifica_")) or nome == "piano":
        return
    detti = {k: v for k, v in (argomenti or {}).items() if k not in ("pc", "spiegazione", "mi_aspetto", "mano") and v not in ("", None, [], False)}
    stato.setdefault("fatti_pc", []).append((nome, _breve(json.dumps(detti, ensure_ascii=False, default=str), 400), _breve(esito, 1300)))
    del stato["fatti_pc"][:-60]


def _breve(t, n: int) -> str:
    t = re.sub(r"[ \t]+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n].rstrip() + " […]"


def _ha_cambiato(nome: str, argomenti: str, esito: str) -> bool:
    if re.match(r"\s*(?:(?!FERMO|\d)[^:\n]{1,40}: )?(?:Errore|NON (?!ancora )|Niente di fatto|FERMATO|PAUSA|SENZA EFFETTO|BLOCCAT|L'utente NON)", esito):   # anche «PC1: NON FATTO: …»
        return False
    if nome == "pc_file_cambia" or nome == "pc_impostazioni" or nome == "pc_passi":
        return True
    if nome in ("pc_comando", "esegui_comando"):
        try:
            return not azioni_pc.comando_guarda(json.loads(argomenti).get("comando"))
        except (ValueError, AttributeError):   # piu' lungo di quanto se ne tiene: puo' aver fatto di tutto
            return True
    return bool(azioni_pc.famiglie(f"{nome}({argomenti})") & _CAMBIANO)


_VERBO_DAVANTI = re.compile(r"(?i)^\s*(?:togli|metti|spegni|accendi|disattiva|attiva|rimuovi|aggiungi|apri|chiudi|remove|add|disable|enable)\s+")


def nomi(stato: dict) -> tuple[str, ...]:
    """I nomi propri delle cose su cui ha appena lavorato. «Fatto: Note Verdolini non si apre più da solo»: li' «note» e' il nome di un programma, non sono gli appunti; e la risposta giusta,
    rimandata indietro come inventata, e' diventata «non ho eseguito nessuna azione» (25/12/2026, con un'AI vera). Una parola sola conta quando e' il nome di un file o di un programma."""
    trovati = set()
    for nome, argomenti, _esito in stato.get("fatti_pc") or ():
        try:
            detti = json.loads(argomenti)
        except ValueError:
            continue
        for k in ("cosa", "valore", "nome", "file", "in", "finestra", "percorso", "per") if isinstance(detti, dict) else ():
            for riga in str(detti.get(k) or "").splitlines()[:40]:
                n = _VERBO_DAVANTI.sub("", re.split(r"[\\/]", riga.strip())[-1]).strip(" «»\"'")
                if 3 <= len(n) <= 80 and (" " in n or "." in n or nome == "pc_impostazioni"):
                    trovati.add(n)
    return tuple(sorted(trovati, key=len, reverse=True))


_RINNEGA = re.compile(
    r"(?i)\bnon ho (?:(?:ancora|davvero|mai|in realt[aà]) )?(?:eseguito|fatto|compiuto|usato|chiamato|toccato|cambiato|modificato|svolto|effettuato) (?:niente|nulla|(?:nessun\w*|alcun\w*) (?:azione|strumento|modifica|operazione|cosa|cambiamento))\b(?! (?:altro|d['’]altro|di pi[uù]|altr|oltre|a parte))|"
    r"\bho solo (?:scritto|preparato) (?:la|una) risposta\b|\bnon (?:è|e'|è mai|è ancora) stat[oa] (?:chiamat|usat|eseguit|fatt)[oa] (?:nessun|alcun)\w*|\bnessun(?:a azione|o strumento|a operazione) (?:è|e') stat|"
    r"\b(?:haven['’]t|have not|didn['’]t|did not) (?:actually )?(?:done|do|perform|performed|taken|take|execute|executed|run|change|changed) (?:anything|any (?:action|change|tool))\b(?! else)|\bno actions? (?:was|were|has been|have been) (?:taken|performed|executed)|"
    r"\bno he (?:hecho|cambiado|tocado) nada\b(?! m[aá]s)|\bno he (?:realizado|ejecutado) ninguna\b|\bje n['’]ai (?:rien (?:fait|changé|touché)\b(?! d['’]autre)|(?:effectué|exécuté) aucune)|\bich habe (?:nichts (?:gemacht|getan|geändert)|keine (?:aktion|änderung))|"
    r"\bn[aã]o (?:fiz|mudei|toquei em) nada\b(?! mais)|\bnenhuma a[cç][aã]o foi\b")
_CONFERMATO = re.compile(r"(?i)\b(?:fatto|riletto|mandato|rimess|spostat|copiat|rinominat|creat|scritt|salvat|aggiunt|cambiat|corrett|convertit|unit[eio]\b|estratt|compress|partit|buttat|cestin|tolt|mess[aeio]\b)")


def confermato(stato: dict) -> str:
    """Quello che ha risposto il computer all'ultima cosa cambiata e riletta da lui. "" = nessuna: un clic da solo non prova niente."""
    return next((e for n, a, e in reversed(stato.get("fatti_pc") or ()) if n in ("pc_file_cambia", "pc_impostazioni", "pc_messaggio") and _ha_cambiato("pc_file_cambia", a, e) and _CONFERMATO.search(e[:400])
                 or n == "pc_scrivi_testo" and re.search(r"\bCAMBIATO e riletto\b|\bSALVATO\b", e)), "")


def rinnega(stato: dict, risposta) -> str:
    """Sta per dire «non ho fatto niente» dopo averlo fatto davvero, con la conferma del computer. Una nota sola per richiesta; "" = va bene."""
    if stato.get("rinnegato") or not isinstance(risposta, str) or not _RINNEGA.search(risposta):
        return ""
    if not (fatto := confermato(stato)):
        return ""
    stato["rinnegato"] = True
    return ("(Controllo automatico di Jack, non dell'utente) Non e' vero che non hai fatto niente: l'hai fatto davvero, in questa richiesta, e il computer ha risposto cosi':\n" + _breve(fatto, 600)
            + "\nLa risposta di prima non l'ha vista nessuno. Rispondi da capo all'utente, nella sua lingua, in una o due frasi: racconta questo. Niente scuse, e non nominare questi controlli.")


def serve(stato: dict, risposta) -> bool:
    """C'era da fare qualcosa sul computer, qualcosa e' cambiato, e sta per dire che e' andata bene."""
    if stato.get("controllo_finale") or not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or stato.get("programma_che_manca"):
        return False
    if not isinstance(risposta, str) or not risposta.strip() or azioni_pc.domanda_vera(risposta) or _NON_RIUSCITO.search(re.split(r"(?<=[.!?:])\s|\n", risposta.strip())[0]):
        return False   # lo dice da solo che non ci e' riuscito
    return da_fare(estranei.chiesto(stato)) and any(_ha_cambiato(*f) for f in stato.get("fatti_pc") or ())


def da_fare(chiesto) -> bool:
    """«Metti le foto in una cartella per ogni anno» si'; «quanto ho speso a novembre?» no."""
    if not isinstance(chiesto, str):
        return False
    return any(_DA_FARE.search(f) and not f.rstrip().endswith("?") for f in re.split(r"(?<=[.!?;:])\s+|\n", chiesto[:3000]))


def domanda(chiesto: str, fatti: list, risposta: str) -> list[dict]:
    righe = [f"{k}. {nome} {a}\n   → {esito if k > len(fatti) - 2 else _breve(esito, 420)}" for k, (nome, a, esito) in enumerate(fatti, 1)]
    testo = "\n".join(righe)
    if len(testo) > _MASSIMO:
        testo = testo[:2500] + "\n[…]\n" + testo[-(_MASSIMO - 2700):]
    return [{"role": "system", "content": ISTRUZIONI},
            {"role": "user", "content": f"RICHIESTA:\n{_breve(chiesto, 2500)}\n\nFATTI (che cosa ha fatto, e che cosa ha risposto il computer):\n{testo}\n\nRISPOSTA che sta per dare:\n{_breve(risposta, 1200)}"}]


_VA_BENE = re.compile(r"(?i)\b(?:richiesta|tutto|lavoro)\b[^.]{0,40}\b(?:soddisfatt|complet|fatt[oa]|rispettat|a posto|corrett)|^(?:nulla|niente|nessun\w*|no|ok|-|\.)\W*$|\b(?:va|vanno|tutto) bene\b|\bnon manca (?:nulla|niente)\b")
_NIENTE_MANCA = re.compile(r"(?i)\bnon (?:manca|resta|serve|c['’][eè]) (?:nulla|niente|altro)\b(?: (?:altro|da fare))?|\bnessun\w* (?:problema|errore|pezzo|parte)\b")
_MA_MANCA = re.compile(r"(?i)\bnon\b(?! (?:solo|c['’][eè] (?:nulla|niente)))|\bmanca(?:no)?\b|\bma\b|\bper[oò]\b|\btranne\b|\beccetto\b|\bincomplet|\bin parte\b|\bancora\b|\bnot\b|\bexcept\b|\bbut\b|\bmissing\b")


def _va_bene(detto: str) -> bool:
    """Dice che e' tutto a posto? «La richiesta non e' soddisfatta: le foto del 2023 sono ancora insieme» conteneva «richiesta … soddisfatta», e l'errore appena trovato si buttava via (25/12/2026)."""
    return bool(_VA_BENE.search(detto)) and not _MA_MANCA.search(_NIENTE_MANCA.sub(" ", detto))


def manca(testo) -> str:
    """Che cosa manca secondo il controllo. "" = va bene, o la risposta non si capisce."""
    m = re.search(r"\{.*\}", re.sub(r"(?s)<think>.*?</think>", "", str(testo or "")), re.S)
    try:
        letto = json.loads(m[0]) if m else None
    except ValueError:
        return ""
    if not isinstance(letto, dict):
        return ""
    detto = " ".join(str(letto.get("manca") or "").split())
    pezzi = [p for p in letto.get("pezzi") or [] if isinstance(p, dict)]
    if len(detto) < 8 or _va_bene(detto) or pezzi and all(p.get("ok") is True for p in pezzi):   # tutti i pezzi ci sono, e poi trova da ridire: non si tiene in conto
        return ""
    return detto[:400]


async def guarda(stato: dict, risposta, chiedi) -> str:
    """La nota per l'altro giro. "" = va bene cosi'. «chiedi» fa la domanda all'AI (messaggi → testo)."""
    if not serve(stato, risposta):
        return ""
    stato["controllo_finale"] = True   # una volta sola per richiesta
    try:
        detto = manca(await chiedi(domanda(estranei.chiesto(stato), stato["fatti_pc"], risposta)))
    except Exception as exc:  # noqa: BLE001 - un controllo in piu' non deve mai far cadere un lavoro gia' fatto
        print(f"[controllo finale] saltato: {type(exc).__name__}")
        return ""
    if not detto:
        return ""
    return (f"[Nota automatica, non dell'utente.] Prima di rispondere, un controllo ha riletto la richiesta e quello che ha risposto il computer, e dice: «{detto}» Guarda se e' vero. Se manca davvero qualcosa fallo "
            "adesso coi tuoi strumenti, solo quello: quello che e' gia' riuscito non si rifa'. Se lo sbaglio e' in una cosa gia' partita (una prenotazione, un modulo mandato, un messaggio) non mandarla un'altra volta: dillo "
            "chiaro all'utente. Se invece e' gia' tutto a posto, ripeti la tua risposta all'utente, senza parlare di questo controllo.")
