"""Un secondo sguardo a lavoro finito, prima di dire «fatto» (25/12/2026).

Otto lavori mai visti, fatti con un'AI vera: sei sbagliati, e quasi tutti raccontati come riusciti. Le foto di tre anni nella stessa cartella e «le ho divise per anno»; il numero nuovo
attaccato al vecchio e «ho cambiato il numero». I controlli di fine_lavoro conoscono gli errori gia' visti; questi erano nuovi, e nei fatti si leggevano benissimo: bastava rileggere la
richiesta accanto a quello che aveva risposto il computer. E' quello che si chiede qui, a parte e senza la chiacchierata di mezzo: chi ha fatto il lavoro si crede.

Una domanda corta, una volta sola, e solo quando c'era da cambiare qualcosa sul computer. Se manca un pezzo Jack ha un altro giro per finirlo; se il controllo si sbaglia, ripete la
risposta. Se l'AI non risponde si va avanti come prima: non ferma mai niente.

Una seconda volta solo se dopo la prima ha cambiato altro sul computer, e mai una terza (26/12/2026): quel giro in piu' non lo riguardava nessuno, e nei lavori provati con le AI vere su 44
ritoccati dopo il primo sguardo 38 erano ancora sbagliati."""
from __future__ import annotations

import json
import re

from . import azioni_pc, dove_eravamo, estranei, fatto_lingue, per_favore, vuole_fare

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
    r"compil|mand|invi|carica|scaric|disegn|color|schiar|ritagli|ridimension|traduci|esport|import(?!o\b|i\b|ant)|attiv|disattiv|accend|spegn|impost|chiudi|affianc|fa(?:mmi|i|cci)|ordin[ai]|organizz|sistem|riempi|"
    r"put|mark(?!et|o\b|us\b)|move|copy|rename|create|make|write|add|change|replace|save|print|convert|zip|extract|merge|split|delete|remove|book|register|sign|enter|fill|send|upload|download|draw|export|turn|set|close|sort|"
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
    if nome in ("pc_browser_apri", "pc_browser_clicca"):   # un file arrivato: si puo' dire, e non si scarica due volte
        dove_eravamo.scaricato(stato, esito)
    if nome == "pc_foglio" and "non c'era niente da cambiare" in str(esito) and " gia' " in str(esito) and "non trovo" not in str(esito):   # e' gia' come lo voleva: «fatto» e' vero
        stato["gia_cosi"] = True
    del stato["fatti_pc"][:-60]


def _breve(t, n: int) -> str:
    t = re.sub(r"[ \t]+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n].rstrip() + " […]"


def _ha_cambiato(nome: str, argomenti: str, esito: str) -> bool:
    if re.match(r"\s*+(?:(?!FERMO|\d)[^:\n]{1,40}: )?(?:Errore|NON (?!ancora )|Niente di fatto|FERMATO|PAUSA|SENZA EFFETTO|BLOCCAT|L'utente NON)", esito):   # anche «PC1: NON FATTO: …»
        return False
    if nome in ("pc_foglio", "pc_file_cambia") and re.match(r"[^\n]{0,300}?\bnon c'era niente da cambiare\b[^\n]*+(?:\n\s*+)?\Z", esito):   # «non c'era niente da cambiare: non trovo «Rossi»»: Jack diceva il vero, e il controllo gli rispondeva «l'hai fatto davvero» (26/12/2026)
        return False
    if nome == "pc_file_cambia" or nome == "pc_impostazioni" or nome == "pc_passi":
        return True
    if nome == "pc_foglio":   # guardarlo non cambia niente
        return not re.search(r'"che"\s*:\s*"guarda"', argomenti) and '"che"' in argomenti
    if nome == "pc_ognuno":   # leggerle tutte non cambia niente
        return esito.startswith("REGISTRATE")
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
    for nome, argomenti, _esito in [*(stato.get("fatti_prima") or ()), *(stato.get("fatti_pc") or ())]:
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
_CONFERMATO = re.compile(r"(?i)\b(?:fatto|riletto|mandato|rimess|spostat|copiat|rinominat|creat|scritt|salvat|aggiunt|cambiat|corrett|riempit|convertit|unit[eio]\b|estratt|compress|partit|buttat|cestin|tolt|mess[aeio]\b)")


def confermato(stato: dict) -> str:
    """Quello che ha risposto il computer all'ultima cosa cambiata e riletta da lui. "" = nessuna: un clic da solo non prova niente."""
    return next((e for n, a, e in reversed(stato.get("fatti_pc") or ()) if n in ("pc_file_cambia", "pc_foglio", "pc_impostazioni", "pc_messaggio") and _ha_cambiato("pc_file_cambia", a, e) and _CONFERMATO.search(e[:400])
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


# «Non ho trovato doppioni», «la cartella c'era già»: non c'era niente da fare, e l'ha detto.
_NON_SERVIVA = re.compile(r"(?i)\b(?:nessun\w*|non (?:ho trovato|c['’]erano?|ci sono|risultano)) (?:altr\w+ |file |foto |immagini |document\w+ )*(?:\w+ ){0,2}(?:doppi|duplicat|ugual|ripetut|da (?:buttare|spostare|cancellare|togliere|cambiare))|\b(?:era|erano|è|sono|c['’]era|c['’]erano)\b[^.!?]{0,40}\bgi[àa]\b")


def ammette(risposta: str) -> bool:
    """Lo dice da solo, all'inizio, che non ci e' riuscito."""
    prima = re.split(r"(?<=[.!?:])\s|\n", risposta.strip())[0]
    return bool(_NON_RIUSCITO.search(prima)) and not _NON_SERVIVA.search(prima)


def _cambiati(stato: dict) -> int:
    """Quante cose sono cambiate sul computer finora."""
    return sum(_ha_cambiato(*f) for f in stato.get("fatti_pc") or ())


def serve(stato: dict, risposta) -> bool:
    """C'era da fare qualcosa sul computer, qualcosa e' cambiato, e sta per dire che e' andata bene."""
    gia = stato.get("controllo_finale")   # quante cose erano cambiate al primo sguardo; True = non se ne fanno altri
    if gia is True or gia and _cambiati(stato) <= gia or not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or stato.get("programma_che_manca"):
        return False
    if not isinstance(risposta, str) or not risposta.strip() or azioni_pc.domanda_vera(risposta) or ammette(risposta):
        return False
    from . import ultimo_clic   # solo qui: si appoggia a questo
    return da_fare(estranei.chiesto(stato)) and any(_ha_cambiato(*f) for f in stato.get("fatti_pc") or ()) and not ultimo_clic.sta_per_premerlo(stato, risposta)


def da_fare(chiesto) -> bool:
    """«Metti le foto in una cartella per ogni anno» si'; «quanto ho speso a novembre?» no."""
    if not isinstance(chiesto, str):
        return False
    chiesto = vuole_fare.senza_guidami(chiesto)
    if fatto_lingue.lingua(chiesto) in ("", "it"):   # in italiano si guarda come e' fatta ogni frase: «dimmi quali sono doppi, tu non cancellare nulla» no, «i moduli vanno in Moduli» si' (26/12/2026)
        if vuole_fare.fare(chiesto, anche_davanti=False):
            return True
        if vuole_fare.solo_sapere(chiesto):
            return False
    return any(per_favore.chiede_di_fare(f) if f.rstrip().endswith("?") else _DA_FARE.search(f) for f in re.split(r"(?<=[.!?;:])\s+|\n", chiesto[:3000]))   # «Mi segni che Conti ha pagato?» e' una richiesta


def domanda(chiesto: str, fatti: list, risposta: str, intera: str = "", prima: list | tuple = (), certo: str = "", gia: list | tuple = ()) -> list[dict]:
    """intera, prima: quando «chiesto» e' una tappa sola di un lavoro piu' lungo (tappe.py), tutta la richiesta e quello che hanno gia' cambiato le altre tappe. certo: quello che il programma ha gia' visto da
    se' nella pagina davanti (ultimo_clic.fatto_certo). Sta in fondo: messo fra i fatti, un'AI vera e piccola ha risposto «ok, l'utente ha premuto Conferma» (26/12/2026)."""
    righe = [f"{k}. {nome} {a}\n   → {esito if k > len(fatti) - 2 else _breve(esito, 420)}" for k, (nome, a, esito) in enumerate(fatti, 1)]
    testo = "\n".join(righe)
    if len(testo) > _MASSIMO:
        testo = testo[:2500] + "\n[…]\n" + testo[-(_MASSIMO - 2700):]
    parte = f"RICHIESTA:\n{_breve(chiesto, 2500)}"
    if intera:
        parte = (f"RICHIESTA (una parte sola di un lavoro piu' lungo: controlla questa):\n{_breve(chiesto, 2500)}\n\nIL LAVORO INTERO (solo per capire di che cosa si parla: le altre parti si fanno a parte, e se "
                 f"mancano non e' un errore):\n{_breve(intera, 2000)}")
        if prima:
            parte += "\n\nGIA' SUCCESSO NELLE ALTRE PARTI:\n" + "\n".join(f"- {nome} {_breve(a, 200)} → {_breve(esito, 260)}" for nome, a, esito in prima[-10:])
    if gia:   # «Sì, procedi»: la foto doppia l'aveva buttata nella risposta di prima, e qui risultava che mancava (1/1/2027)
        parte += "\n\nGIA' FATTO NELLA RISPOSTA DI PRIMA, riuscito e sicuro (non manca, e non si rifa'):\n" + "\n".join(f"- {_breve(p, 200)}" for p in gia[-14:])
    return [{"role": "system", "content": ISTRUZIONI},
            {"role": "user", "content": f"{parte}\n\nFATTI (che cosa ha fatto, e che cosa ha risposto il computer):\n{testo}\n\nRISPOSTA che sta per dare:\n{_breve(risposta, 1200)}" + (f"\n\nVISTO ADESSO DAL PROGRAMMA, e' sicuro: {certo} Questo va in «manca»." if certo else "")}]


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


_IMPORTO = re.compile(r"(?<![\w.,])(?:€ ?(\d[\d.]{0,9}(?:,\d\d)?)|(\d[\d.]{0,9}(?:,\d\d)?) ?(?:€|euro\b))", re.I)
_SUPERA = re.compile(r"(?i)\b(?:super\w{1,5}|ecced\w{1,5}|sfor\w{1,5}|oltre|limite|budget|tropp[oi]|exceed\w{0,3}|over)\b")


def _numeri(t) -> list[float]:
    fuori = []
    for n in re.findall(r"(?<![\w.,/-])\d[\d.]{0,9}(?:,\d{1,2})?(?![\w/]|-\d)", str(t or "")[:60_000]):
        n = n.rstrip(".")
        try:
            fuori.append(float(n.replace(".", "").replace(",", ".") if "," in n or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", n) else n))
        except ValueError:
            continue
    return fuori


def inventa(stato: dict, detto: str, risposta) -> bool:
    """«La terza casa costa 655 €, supera il limite di 600»: nel foglio c'e' 540 + 30, e 655 non sta da nessuna parte. L'AI che controllava se l'era inventato, e per darle retta Jack ha rifatto una lettera
    giusta con una casa in meno (27/12/2026). Vale solo per chi dice che si supera un limite: un totale di tante righe puo' averlo calcolato."""
    importi = {v for m in _IMPORTO.finditer(detto) for v in _numeri(m[1] or m[2])}
    if not importi or not _SUPERA.search(detto):
        return False
    testi = [str(risposta or ""), estranei.intera(stato), *(str(t) for t in (stato.get("documenti_letti") or {}).values()), *(f"{a} {e}" for _n, a, e in stato.get("fatti_pc") or ())]
    noti: set[float] = set()
    for t in testi[:60]:
        for riga in re.split(r"\\n|\n", t[:60_000])[:800]:
            nn = _numeri(riga)[:14]
            noti |= {*nn, *(round(a + b, 2) for i, a in enumerate(nn) for b in nn[i + 1:]), *(round(a * b, 2) for i, a in enumerate(nn) for b in nn[i + 1:])}
    return bool(importi - noti)


_LA_DOMANDA = re.compile(r"(?:[^.!?\n]|\.(?=\w)){3,400}\?")   # «cosa sono.txt?»: quel punto non chiude la frase


def _che_cosa(stato: dict) -> str:
    """La richiesta da controllare. Dopo «Vuoi che elimini anche cosa sono.txt?», «sì», il controllore rileggeva tutto il lavoro di prima, i cui passi non stanno piu' fra i fatti, e lo dava per non fatto: Jack
    ha risposto che una foto doppia era ancora li', e non era vero (1/1/2027)."""
    if not estranei._gia_finito(stato):
        return estranei.chiesto(stato)
    ultima = next((str(t).split("\n\n[Nota automatica")[0] for chi, t in reversed(stato.get("detti_prima") or []) if chi != "user"), "")
    offerta = (_LA_DOMANDA.findall(ultima[-1500:]) or [""])[-1].strip()
    return (f"{estranei._richiesta(stato)}\n(Risponde a questa domanda dell'assistente: «{offerta}» Il lavoro di prima era gia' finito e controllato, e i suoi passi qui sotto non ci sono: controlla solo questo.)"
            if offerta else estranei.chiesto(stato))


async def guarda(stato: dict, risposta, chiedi) -> str:
    """La nota per l'altro giro. "" = va bene cosi'. «chiedi» fa la domanda all'AI (messaggi → testo)."""
    if not serve(stato, risposta):
        return ""
    from . import ultimo_clic
    detto, certo = "", ultimo_clic.fatto_certo(stato)
    stato["controllo_finale"] = True if stato.get("controllo_finale") else _cambiati(stato)   # una volta sola per richiesta; una seconda se dopo cambia altro, e poi basta
    try:
        detto = manca(await chiedi(domanda(_che_cosa(stato), stato["fatti_pc"], risposta, stato.get("richiesta_intera") or "", stato.get("fatti_prima") or (), certo, dove_eravamo.fatti_prima(stato))))
    except Exception as exc:  # noqa: BLE001 - un controllo in piu' non deve mai far cadere un lavoro gia' fatto
        print(f"[controllo finale] saltato: {type(exc).__name__}")
    if detto and inventa(stato, detto, risposta):
        print("[controllo finale] dice un numero che non c'e': non si tiene in conto")
        detto = ""
    detto = detto or certo   # quello che si vede da se' non dipende da come risponde l'AI
    if not detto:
        return ""
    return (f"[Nota automatica, non dell'utente.] Prima di rispondere, un controllo ha riletto la richiesta e quello che ha risposto il computer, e dice: «{detto}» Guarda se e' vero. Se manca davvero qualcosa fallo "
            "adesso coi tuoi strumenti, solo quello: quello che e' gia' riuscito non si rifa'. Se lo sbaglio e' in una cosa gia' partita (una prenotazione, un modulo mandato, un messaggio) non mandarla un'altra volta: dillo "
            "chiaro all'utente. Se invece e' gia' tutto a posto, ripeti la tua risposta all'utente, senza parlare di questo controllo.")


# Per dire «quello era gia' fatto», in quello che e' successo ci dev'essere una cosa di quel genere, e almeno uno dei nomi detti dall'utente.
_DI_QUEL_GENERE = tuple((re.compile(a, re.I), re.compile(b, re.I)) for a, b in (
    (r"\bcomprim|\bzip|\bcompress", r"comprim|\.zip|\.7z|compress"), (r"\bstamp[ai]|\bprint", r"stamp|print|ctrl\+p"), (r"\brinomin|\brename", r"rinomin|rename|\bf2\b"),
    (r"\bconvert|\bin pdf\b", r"convert|\.pdf"), (r"\bmand[ai]|\binvi[ao]|\bsend\b|\brispond", r"mand|invi|send|whatsapp"), (r"\bdisegn|\bdraw", r"disegn|trascin|draw"),
    (r"\bbutta|\bcestin|\belimin|\bcancell|\bdelete", r"cestin|elimin|cancell|delete|\bcanc\b|rimuov|remove"), (r"\bcrea\w*\b[^.]{0,30}\bcartell|\bnew folder", r"crea_cartella|cartella creata|nuova cartella|new folder|\bmd\b|mkdir")))
_UN_NOME = re.compile(r"«([^«»]{2,80})»|“([^“”]{2,80})”|\"([^\"\n]{2,80})\"|(?<![\w.])([\w-]+\.[a-z][a-z0-9]{1,4})\b|(?<=[^\W_][ ,'’])([A-ZÀ-Ý][\w'’-]{2,})")


def _ne_parla(chiesto: str, fatti: list) -> bool:
    """«Crea nei Documenti una cartella Consegne», e fra quello che e' successo non c'e' nessuna «Consegne» e nessuna cartella nuova: non e' fatto, e non serve chiederlo a nessuno."""
    detto = " \n ".join(f"{n} {a} {e}" for n, a, e in fatti)
    if any(genere.search(chiesto) and not segno.search(detto) for genere, segno in _DI_QUEL_GENERE):
        return False
    nomi_detti = [next(g for g in m.groups() if g).lower() for m in _UN_NOME.finditer(chiesto)]
    return not nomi_detti or any(n in detto.lower() for n in nomi_detti)


async def gia_fatta(stato: dict, risposta, chiedi) -> bool:
    """Una tappa chiusa senza toccare niente: «è già tutto nella cartella». Un'AI piccola a volte si porta avanti e fa due tappe insieme: qui si guarda se e' vero, nei fatti delle tappe di
    prima. Se non risponde nessuno, no: la si fa."""
    fatti = stato.get("fatti_prima") or []
    if not fatti or not isinstance(risposta, str) or not risposta.strip() or not da_fare(estranei.chiesto(stato)) or azioni_pc.domanda_vera(risposta) or ammette(risposta):
        return False
    if not _ne_parla(estranei.chiesto(stato), fatti):
        return False
    try:
        testo = await chiedi(domanda(estranei.chiesto(stato), list(fatti), risposta, stato.get("richiesta_intera") or ""))
    except Exception as exc:  # noqa: BLE001
        print(f"[controllo finale] saltato: {type(exc).__name__}")
        return False
    stato["tappa_non_fatta"] = manca(testo)
    return bool(re.search(r"\{.*\}", str(testo or ""), re.S)) and not stato["tappa_non_fatta"]


_DICE_FATTO = re.compile(r"(?i)(?<![\w'’])(?:l['’]ho|li ho|le ho|lo ho|la ho|ho|abbiamo|è stat[oa]|e' stat[oa]|sono stat[ei])\s+(?:gi[àa]\s+|anche\s+)?(?!lett|trovat|guardat|controllat|vist|cercat|verificat|capit|provat)\w{2,}(?:t|s)[oaie]\b|\bnon c['’](?:è|e')\s+pi[ùu]\b|^\W*fatto\b")


def detto_e_non_fatto(stato: dict, risposta) -> str:
    """«L'ho tolta dal curriculum: non c'è più la baby sitter», senza aver toccato niente; chi rilegge l'aveva visto, e nessuno gli dava retta (1/1/2027). "" = non e' il caso."""
    no = stato.pop("tappa_non_fatta", "")
    if not no or not isinstance(risposta, str) or not _DICE_FATTO.search(risposta) or ammette(risposta) or _NON_SERVIVA.search(risposta):
        return ""
    return f"(Controllo automatico di Jack, non dell'utente) In questa tappa non hai usato nessuno strumento, e fra le cose fatte prima non c'e': «{no}». Fallo adesso davvero, con lo strumento giusto. Se invece non si puo' fare, di' in una frase perche'."
