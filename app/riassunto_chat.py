"""Riassunto delle chat lunghe (idea di Lorenzo, 17/12/2026).

Prima: a ogni messaggio Jack rileggeva gli ultimi 30 messaggi per intero. Una chat lunga costava sempre di piu'
(con Claude, crediti) e oltre i 30 messaggi l'inizio spariva del tutto.

Adesso, quando una chat diventa lunga:
- gli ultimi messaggi restano parola per parola, come sempre;
- quelli vecchi diventano un riassunto in due parti:
  1. le richieste dell'utente, copiate dal programma con le sue parole esatte (nessuna AI le riscrive);
  2. cosa ha risposto e fatto Jack, riassunto da un modello gratuito: non costa niente ne' a Lorenzo ne' ai
     crediti dell'utente;
- il riassunto si rifa' ogni tanto (non a ogni messaggio), dopo la risposta: nessuno aspetta;
- ha un tetto: ogni volta si riscrive unendo il vecchio al nuovo, quindi non si allunga mai troppo;
- (26/12/2026) le cose che servono sempre (nomi, numeri, date, allergie, decisioni) stanno in una scheda che il programma non lascia riscrivere: un
  riassunto rifatto dieci volte se le perdeva. La scrive la stessa chiamata del riassunto; i numeri che nella chat non ci sono si scartano;
- se i modelli gratuiti non rispondono, resta un riassunto fatto dal programma (le richieste intere e l'inizio
  delle risposte), mai peggio di prima; il riassunto vero si completa piu' tardi.

Il riassunto si salva dentro la chat stessa, nel campo `extra` del messaggio dove finisce (niente tabelle nuove
nel database), con un'impronta dei messaggi che riassume: se l'utente modifica o rigenera un messaggio vecchio,
l'impronta non torna e quel riassunto non si usa piu'.
"""
from __future__ import annotations

import asyncio
import hashlib
import re
import sys
import time
from datetime import datetime, timezone

from . import config, storage

VERSIONE = 1
INTERI = 6                 # dopo ogni riassunto, gli ultimi messaggi che restano parola per parola
SOGLIA_MESSAGGI = 24       # messaggi non ancora riassunti oltre i quali si rifa' il riassunto
SOGLIA_PIENI = 13          # ...oppure questi (dopo ogni riassunto, altre 4 domande), se pesano: messaggi corti costano meno a rileggerli che a riassumerli
PESANO = 6_000             # caratteri
SOGLIA_CARATTERI = 24_000  # ...oppure caratteri (le risposte lunghe pesano piu' del numero)
PEZZO_RICHIESTA = 600      # ogni richiesta dell'utente: intera fino a qui, poi «[…]»
PEZZO_CORTO = 160          # le richieste piu' vecchie, quando sono tante
TETTO_RICHIESTE = 6_000    # tutte le richieste insieme
TETTO_JACK = 2_500         # il riassunto delle risposte di Jack: si riscrive, non si allunga
PEZZO_SOSPESO = 300        # risposte non ancora riassunte (modelli gratuiti fermi): solo l'inizio
TETTO_SOSPESO = 3_000
TETTO_SCHEDA = 2_500       # la scheda fissa
RIGA_SCHEDA = 160
INCOLLATO = 4_000          # l'ultimo testo lungo dell'utente (o l'ultimo codice di Jack) finito nel riassunto: se ne parla ancora, e le prime 600 lettere non bastano
INGRESSO = 20_000          # testo dato al modello gratuito per volta (i piu' piccoli non reggono di piu')
PEZZO_INGRESSO = 4_000     # di ogni risposta molto lunga si da' al modello l'inizio e la fine
GIRI = 3                   # pezzi riassunti al massimo in un colpo (una chat vecchia lunghissima: un po' per volta)
PAUSA_ERRORE = 10 * 60     # modelli gratuiti fermi: si riprova dopo 10 minuti, non a ogni messaggio

_IN_CORSO: set[str] = set()
_FERMO: dict[str, float] = {}
_COMPITI: set[asyncio.Task] = set()


def _impronta(messaggi: list[dict]) -> str:
    """Impronta dei messaggi riassunti: cambia se ne cambia anche uno solo."""
    h = hashlib.sha256()
    for m in messaggi:
        h.update(str(m.get("role")).encode())
        h.update(b"\x00")
        h.update(str(m.get("content") or "").encode("utf-8", "replace"))
        h.update(b"\x01")
    return h.hexdigest()[:20]


def _valido(r, messaggi: list[dict], posizione: int) -> bool:
    if not isinstance(r, dict) or r.get("v") != VERSIONE:
        return False
    copre, ai_fino = r.get("copre"), r.get("ai_fino")
    if not isinstance(copre, int) or not isinstance(ai_fino, int) or isinstance(copre, bool):
        return False
    # Sta sul messaggio dove finisce: se i messaggi prima fossero cambiati, l'impronta non torna.
    return (copre == posizione + 1 and 0 <= ai_fino <= copre <= len(messaggi)
            and isinstance(r.get("testo"), str) and r.get("impronta") == _impronta(messaggi[:copre]))


def ultimo(messaggi: list[dict]) -> dict | None:
    """Il riassunto piu' recente ancora valido per questi messaggi (dal primo), o None."""
    for i in range(len(messaggi) - 1, -1, -1):
        r = messaggi[i].get("riassunto")
        if r is not None and _valido(r, messaggi, i):
            return r
    return None


def riservata(messaggi: list[dict]) -> bool:
    """La chat contiene dati di posta, Drive, altre app collegate o del Team (anche in un messaggio ormai riassunto)?"""
    return any(m.get("riservato") for m in messaggi)


_SUO_ALLEGATO = re.compile(r"!\[(?!Vocale \d)[^\]\n]{0,300}\]\(/media/")


def con_allegati(messaggi: list[dict]) -> bool:
    """L'utente ha messo in questa chat documenti, foto, audio o video? (Le immagini fatte da Jack non contano.) Va chiesto su tutta la chat: il
    messaggio con l'allegato puo' essere gia' finito nel riassunto. Un vocale («Vocale 7s.weba», chat-invio.js) e' un messaggio detto invece che scritto."""
    return any(m.get("role") == "user" and isinstance(m.get("content"), str) and _SUO_ALLEGATO.search(m["content"]) for m in messaggi)


def solo_a_chi_non_addestra(messaggi: list[dict], protetta: bool = False) -> bool:
    """Titoli, riassunti e schede di questa chat: solo ai servizi che non usano i testi per addestrare?"""
    return protetta or riservata(messaggi) or con_allegati(messaggi)


def prepara(messaggi: list[dict]) -> tuple[list[dict], str, str]:
    """Da tutti i messaggi della chat (dal primo): (storia da rileggere parola per parola, riassunto da mettere
    nelle istruzioni, riassunto corto per la voce). Senza riassunto: gli ultimi messaggi, come prima."""
    r = ultimo(messaggi)
    inizio = r["copre"] if r else 0
    # Il segno «riservato» (risposte con dati di posta, Drive, Team) resta sui messaggi: prima si perdeva qui, e dal
    # messaggio dopo quei dati potevano andare a servizi che li conservano.
    storia = [{"role": m["role"], "content": m["content"], **({"riservato": True} if m.get("riservato") else {}),
               **({"azioni": m["azioni"]} if isinstance(m.get("azioni"), list) else {}),  # cosa ha fatto davvero Jack
               **({"ricevute": m["ricevute"]} if isinstance(m.get("ricevute"), list) else {}),
               **({"tappe": m["tappe"]} if isinstance(m.get("tappe"), dict) else {})}   # un lavoro lungo fermato a meta' (tappe.py)
              for m in messaggi[inizio:]][-config.HISTORY_LIMIT:]
    if storia and riservata(messaggi) and not any(m.get("riservato") for m in storia):
        # Il messaggio riservato e' finito nel riassunto (o oltre il limite): il segno passa all'ultimo che resta.
        storia[-1]["riservato"] = True
    if not r:
        return storia, "", ""
    return storia, testo(messaggi, r), testo(messaggi, r, breve=True)


# --- il testo che Jack legge ---------------------------------------------------------------------------------

_ALLEGATO = re.compile(r"!\[([^\]]*)\]\([^)]*\)")


def _pulito(testo: str) -> str:
    """Gli allegati salvati come ![nome](indirizzo) diventano [allegato: nome]; spazi in fila: uno."""
    testo = _ALLEGATO.sub(lambda m: f"[allegato: {m.group(1) or 'file'}]", str(testo or ""))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", testo)).strip()


def _taglia(testo: str, quanto: int) -> str:
    """Intero se ci sta; altrimenti fino all'ultima parola intera, con «[…]»."""
    if len(testo) <= quanto:
        return testo
    pezzo = testo[:quanto]
    spazio = pezzo.rfind(" ")
    return (pezzo[:spazio] if spazio > quanto * 0.6 else pezzo).rstrip(" ,.;:") + " […]"


def _richieste(messaggi: list[dict]) -> list[str]:
    """Le richieste dell'utente, parola per parola, dalla piu' vecchia. Se sono tante, le piu' vecchie si
    accorciano e poi si lasciano al riassunto: le piu' recenti restano sempre intere."""
    tutte = [_pulito(m["content"]) for m in messaggi if m.get("role") == "user" and _pulito(m.get("content"))]
    tenute: list[str] = []
    spazio, saltate = TETTO_RICHIESTE, 0
    for i, t in enumerate(reversed(tutte)):
        riga = _taglia(t, PEZZO_RICHIESTA)
        if len(riga) > spazio or (i >= 12 and len(riga) > PEZZO_CORTO):
            riga = _taglia(t, PEZZO_CORTO)
        if len(riga) > spazio:
            saltate = len(tutte) - i
            break
        spazio -= len(riga) + 4
        tenute.append(riga)
    tenute.reverse()
    righe = [f"- «{t}»" for t in tenute]
    if saltate:
        righe.insert(0, f"- (le prime {saltate} richieste non ci stanno qui: sono nel riassunto delle tue risposte)")
    return righe


def _sospese(messaggi: list[dict]) -> list[str]:
    """Risposte di Jack non ancora riassunte (modelli gratuiti fermi): l'inizio, le piu' recenti per prime."""
    righe: list[str] = []
    spazio = TETTO_SOSPESO
    for m in reversed(messaggi):
        if m.get("role") != "assistant":
            continue
        riga = f"- «{_taglia(_pulito(m.get('content')), PEZZO_SOSPESO)}»"
        if len(riga) > spazio:
            break
        spazio -= len(riga)
        righe.append(riga)
    righe.reverse()
    return righe


def _scheda(r: dict) -> list[str]:
    """Le righe della scheda fissa (i riassunti salvati prima del 26/12/2026 non l'hanno)."""
    return [x for x in r.get("scheda") or [] if isinstance(x, str)] if isinstance(r.get("scheda"), list) else []


def _ancora_sul_tavolo(messaggi: list[dict], copre: int) -> list[str]:
    """L'ultimo testo lungo dell'utente e l'ultimo codice di Jack, se sono finiti nel riassunto e dopo non ce n'e' stato un altro."""
    fuori = []
    for ruolo, va, nome in (("user", lambda c: len(_pulito(c)) > PEZZO_RICHIESTA, "L'ultimo testo lungo che ti ha dato l'utente"), ("assistant", lambda c: "```" in c, "L'ultima tua risposta con del codice")):
        i = next((i for i in range(len(messaggi) - 1, -1, -1) if messaggi[i].get("role") == ruolo and va(str(messaggi[i].get("content") or ""))), -1)
        if 0 <= i < copre:
            fuori += ["", f"{nome}:", _taglia(_pulito(messaggi[i]["content"]), INCOLLATO)]
    return fuori


def testo(messaggi: list[dict], r: dict, breve: bool = False) -> str:
    """Il blocco aggiunto alle istruzioni di Jack. breve: per la voce, dove le istruzioni devono restare corte."""
    copre = r["copre"]
    parti = [
        "\n\nRIASSUNTO DELL'INIZIO DI QUESTA CHAT",
        f"I primi {copre} messaggi di questa chat non li vedi piu' per intero: per non rileggerli ogni volta, qui "
        "sotto c'e' cosa contenevano. I messaggi dopo li vedi come sempre. Le richieste dell'utente sono copiate "
        "con le sue parole esatte; le tue risposte sono riassunte. Usalo per ricordare e restare coerente con "
        "quello che avete gia' detto e deciso; se ti serve un dettaglio che qui non c'e', chiedilo invece di "
        "inventarlo.",
    ]
    scheda = _scheda(r)
    if scheda:
        parti += ["", "SCHEDA DI QUESTA CHAT (cose dette o decise qui: valgono finche' l'utente non le cambia):", *(f"- {x}" for x in scheda)]
    jack = r["testo"].strip()
    if jack:
        parti += ["", "Cosa hai risposto e fatto tu (riassunto):", jack]
    if breve:  # a voce: solo il riassunto (o, se non e' ancora pronto, le ultime richieste)
        if not jack:
            parti += ["", "Le ultime richieste dell'utente prima dei messaggi che vedi:", *_richieste(messaggi[:copre])[-5:]]
        return "\n".join(parti)
    sospese = _sospese(messaggi[r["ai_fino"]:copre])
    if sospese:
        parti += ["", "Altre tue risposte, non ancora riassunte (solo l'inizio):", *sospese]
    richieste = _richieste(messaggi[:copre])
    if richieste:
        parti += ["", "Cosa ha chiesto l'utente, con le sue parole (dalla richiesta piu' vecchia):", *richieste]
    parti += _ancora_sul_tavolo(messaggi, copre)
    return "\n".join(parti)


# --- quando e come si rifa' -----------------------------------------------------------------------------------

def _lungo(messaggi: list[dict]) -> int:
    return sum(len(m.get("content") or "") for m in messaggi)


def serve(messaggi: list[dict]) -> bool:
    """Va rifatto (o completato) il riassunto? Solo dopo una risposta, guardando tutta la chat."""
    r = ultimo(messaggi)
    resto = messaggi[r["copre"] if r else 0:]
    if len(resto) > INTERI and (len(resto) > SOGLIA_MESSAGGI or _lungo(resto) > SOGLIA_CARATTERI
                                or len(resto) > SOGLIA_PIENI and _lungo(resto) > PESANO):
        return True
    return bool(r) and r["ai_fino"] < r["copre"]  # resta da riassumere una parte (modelli gratuiti fermi prima)


def _confine(messaggi: list[dict], minimo: int) -> int:
    """Fin dove riassumere: tutto tranne gli ultimi INTERI messaggi, e la parte intera comincia con una
    richiesta dell'utente (cosi' la chat che Jack rilegge parte da una domanda, non a meta' di uno scambio)."""
    fine = len(messaggi) - INTERI
    while fine > minimo and messaggi[fine].get("role") != "user":
        fine -= 1
    return max(fine, minimo)


def _per_il_modello(messaggi: list[dict]) -> str:
    righe = []
    for m in messaggi:
        t = _pulito(m.get("content"))
        if len(t) > PEZZO_INGRESSO:  # di una risposta enorme: inizio e fine (spesso la conclusione)
            t = t[: PEZZO_INGRESSO * 3 // 4] + " […] " + t[-PEZZO_INGRESSO // 4:]
        if m.get("role") != "user" and isinstance(m.get("azioni"), list):
            # Cosa ha fatto davvero Jack, scritto dall'app (21/12/2026): un «ho mandato la mail» senza azione dietro
            # non deve diventare un fatto nel riassunto, che Jack rilegge per tutta la chat.
            fatte = [a for a in m["azioni"] if isinstance(a, str) and a and not a.startswith("!")]
            fallite = [a[1:] for a in m["azioni"] if isinstance(a, str) and a.startswith("!")]
            t += (" [registro dell'app: " + (", ".join(fatte) if fatte else "nessuno strumento usato")
                  + (f"; non riusciti: {', '.join(fallite)}" if fallite else "") + "]")
        righe.append(("Utente: " if m.get("role") == "user" else "Jack: ") + t)
    return "\n\n".join(righe)


def _pezzo(messaggi: list[dict], da: int, a: int) -> int:
    """Fin dove arriva un pezzo da dare al modello in una volta (almeno un messaggio)."""
    fine, totale = da, 0
    while fine < a:
        totale += min(len(messaggi[fine].get("content") or ""), PEZZO_INGRESSO) + 10
        if totale > INGRESSO and fine > da:
            break
        fine += 1
    return fine


ISTRUZIONI = (
    "Riassumi la parte vecchia di una chat tra un utente e Jack (un assistente AI), cosi' Jack la ricorda senza "
    "rileggerla tutta.\n"
    "Le richieste dell'utente Jack le ha gia' parola per parola: tu riassumi soprattutto cosa ha risposto e fatto "
    "Jack. Tieni: risposte date e conclusioni, decisioni prese insieme, cose fatte (file, codice, ricerche, "
    "promemoria), numeri, nomi, date, indirizzi, link, cose promesse o ancora da fare, preferenze e correzioni "
    "dell'utente.\n"
    "Le note [registro dell'app: ...] dopo le risposte di Jack le scrive l'app: dicono quali strumenti hanno lavorato "
    "davvero. Se Jack dice di aver fatto qualcosa (mandato, salvato, creato, prenotato...) che li' non risulta, "
    "scrivi che l'ha detto ma non risulta fatto. Non copiare le note ne' i nomi degli strumenti.\n"
    "Regole: in italiano; elenco puntato con frasi brevi; niente saluti, niente commenti, niente consigli nuovi; "
    "non inventare niente; al massimo {tetto} caratteri. Se c'e' un riassunto precedente, uniscilo alla parte nuova "
    "in un solo riassunto: non ripetere, togli quello che e' stato superato o corretto dopo.\n"
    "Prima del riassunto scrivi la scheda: i fatti della parte nuova che serviranno anche tra cento messaggi. Solo nomi con chi sono, numeri e misure, date e ore, "
    "allergie, malattie e divieti, budget, gusti e decisioni prese. Una riga corta per fatto, con di chi o di che cosa si parla («Il figlio Leo e' allergico alle "
    "arachidi»). Solo fatti detti nella chat; niente spiegazioni, consigli o domande aperte (quelle vanno nel riassunto). Se un fatto della scheda di prima e' cambiato, copia la riga vecchia sotto SUPERATO "
    "e scrivi quella nuova sotto SCHEDA. Se non c'e' niente di nuovo, lascia vuoto.\n"
    "Rispondi con questi tre titoli, in quest'ordine:\nSCHEDA:\n- ...\nSUPERATO:\n- ...\nRIASSUNTO:\n- ..."
)

_TITOLO = re.compile(r"(?im)^[#*\s]{0,6}(SCHEDA|SUPERATO|RIASSUNTO)\b[^\n:]{0,40}:?[*\s]*$|^[#*\s]{0,6}(SCHEDA|SUPERATO|RIASSUNTO)[* ]*:[* ]*")
_NON_SI_PERDE = re.compile(r"(?i)allerg|intolleran|celiac|diabet|malatt|farmac|incinta|non (?:puo|può|mangia|beve|vuole)|vietat|divieto")


def _in_parti(risposta: str) -> tuple[str, list[str], list[str]]:
    """(riassunto, righe nuove della scheda, righe superate). Senza i titoli e' tutto riassunto."""
    risposta = re.sub(r"<think>.*?</think>", "", str(risposta or ""), flags=re.S)
    trovati = list(_TITOLO.finditer(risposta))
    if not any((m[1] or m[2]).upper() == "RIASSUNTO" for m in trovati):
        return ("" if trovati else risposta), [], []
    pezzi: dict[str, str] = {}
    for m, dopo in zip(trovati, [*trovati[1:], None]):
        pezzi.setdefault((m[1] or m[2]).upper(), risposta[m.end():dopo.start() if dopo else len(risposta)].strip())

    def righe(nome: str) -> list[str]:
        pulite = (re.sub(r"^[-*•\s]+", "", x).replace("**", "").strip() for x in pezzi.get(nome, "").splitlines())
        return [_taglia(x, RIGA_SCHEDA) for x in pulite if len(x) > 5 and not (len(x) < 40 and re.match(r"(?i)\W*(?:nessun|niente|nulla|vuot|\.\.\.)", x)) and not re.match(r"(?i)domand\w* apert", x)][:25]
    return pezzi["RIASSUNTO"], righe("SCHEDA"), righe("SUPERATO")


def _le_parole(riga: str) -> set[str]:
    return set(re.findall(r"[a-zà-ù]{3,}|\d+", riga.lower()))


def _somiglia(a: str, b: str) -> float:
    x, y = _le_parole(a), _le_parole(b)
    return len(x & y) / max(1, len(x | y))


def _unisci(scheda: list[str], nuove: list[str], superate: list[str], fonte: str) -> list[str]:
    """La scheda aggiornata. La cambia il programma: una riga va via solo se l'AI dice quale, o se non c'e' piu' posto (mai allergie e divieti)."""
    scheda = list(scheda)
    detti = set(re.findall(r"\d+", fonte))
    nuove = [x for x in nuove if set(re.findall(r"\d+", x)) <= detti]   # un numero che nella chat non c'e' l'ha inventato
    for via in superate:
        simile = max(scheda, key=lambda x: _somiglia(x, via), default="")
        if simile and _somiglia(simile, via) >= 0.7:
            scheda.remove(simile)
    for x in nuove:
        if not any(_somiglia(x, y) >= 0.85 for y in scheda):
            scheda.append(x)
    while sum(len(x) + 3 for x in scheda) > TETTO_SCHEDA:
        scheda.pop(next((i for i, x in enumerate(scheda) if not _NON_SI_PERDE.search(x)), 0))
    return scheda


def _risposta_buona(testo: str) -> str:
    """Pulisce la risposta del modello gratuito; '' se non e' un riassunto usabile."""
    testo = re.sub(r"<think>.*?</think>", "", str(testo or ""), flags=re.S).strip()
    testo = re.sub(r"^#*\s*(\*\*)?(riassunto( aggiornato)?|summary)[^\S\n]*+:?[^\S\n]*+(\*\*)?[^\S\n]*+\n", "", testo, flags=re.I).strip()
    if len(testo) < 30:
        return ""
    parole = re.findall(r"[a-zà-ù']+", testo.lower())
    inglese = sum(p in {"the", "and", "of", "to", "user", "with", "was"} for p in parole)
    italiano = sum(p in {"il", "la", "di", "che", "e", "per", "con", "un", "una", "l'utente"} for p in parole)
    if inglese > italiano:
        return ""
    if len(testo) > TETTO_JACK:  # troppo lungo: si taglia alla fine di una riga o di una frase
        pezzo = testo[:TETTO_JACK]
        taglio = max(pezzo.rfind("\n"), pezzo.rfind(". "))
        testo = pezzo[: taglio + 1] if taglio > TETTO_JACK // 2 else pezzo.rstrip() + " […]"
    return testo.strip()


async def _riassumi(vecchio: str, parte: list[dict], riservata: bool = False, scheda: list[str] | None = None) -> tuple[str, list[str]]:
    """(il riassunto aggiornato delle risposte di Jack, la scheda aggiornata), da un modello gratuito. Il riassunto e' '' se non riesce."""
    from . import ai_router  # qui: ai_router importa gia' mezza app

    scheda, nuova_parte = scheda or [], _per_il_modello(parte)
    prima = "\n".join(f"- {x}" for x in scheda) or "(vuota)"
    domanda = (f"Scheda di prima (non ripeterla):\n{prima}\n\nRiassunto precedente:\n{vecchio.strip() or '(nessuno)'}\n\n"
               f"Parte nuova della chat:\n{nuova_parte}\n\n"
               "Ora scrivi SCHEDA, SUPERATO e RIASSUNTO, in italiano.")
    risposta = await ai_router.chiamata_di_servizio([
        {"role": "system", "content": ISTRUZIONI.format(tetto=TETTO_JACK)},
        {"role": "user", "content": domanda},
    ], riservata=riservata)  # chat con posta, Drive o dati del Team: solo servizi che non addestrano
    detto, nuove, superate = _in_parti(risposta)
    detto = _risposta_buona(detto)
    return detto, _unisci(scheda, nuove, superate, nuova_parte + vecchio + prima) if detto else scheda


async def aggiorna(conv_id: str, protetta: bool = False) -> None:
    """Dopo una risposta: se la chat e' diventata lunga, rifa' il riassunto. Mai due insieme per la stessa chat;
    con i modelli gratuiti fermi si riprova dopo PAUSA_ERRORE."""
    if not conv_id or conv_id in _IN_CORSO:
        return
    _IN_CORSO.add(conv_id)
    try:
        messaggi = await asyncio.to_thread(storage.messaggi_per_ai, conv_id)
        if not serve(messaggi):
            return
        r = ultimo(messaggi)
        copre = _confine(messaggi, r["copre"] if r else 0)
        ai_fino, scritto = (r["ai_fino"], r["testo"]) if r else (0, "")
        scheda = _scheda(r) if r else []
        if time.monotonic() >= _FERMO.get(conv_id, 0):
            for _ in range(GIRI):
                if ai_fino >= copre:
                    break
                fine = _pezzo(messaggi, ai_fino, copre)
                nuovo, scheda = await _riassumi(scritto, messaggi[ai_fino:fine], solo_a_chi_non_addestra(messaggi, protetta), scheda)
                if not nuovo:
                    _FERMO[conv_id] = time.monotonic() + PAUSA_ERRORE
                    break
                ai_fino, scritto = fine, nuovo
        if r and copre == r["copre"] and ai_fino == r["ai_fino"]:
            return  # niente di nuovo da salvare
        riassunto = {"v": VERSIONE, "copre": copre, "ai_fino": ai_fino, "testo": scritto, "scheda": scheda,
                     "impronta": _impronta(messaggi[:copre]), "quando": datetime.now(timezone.utc).isoformat()}
        await asyncio.to_thread(storage.metti_riassunto, conv_id, copre - 1, riassunto)
    except Exception as exc:  # noqa: BLE001 - un riassunto mancato non deve mai rovinare la chat
        print(f"[riassunto] chat {conv_id}: {exc!r}", file=sys.stderr)
    finally:
        _IN_CORSO.discard(conv_id)


def programma(conv_id: str, protetta: bool = False) -> None:
    """Fa partire il riassunto senza far aspettare nessuno (il compito resta vivo fino alla fine)."""
    try:
        compito = asyncio.get_running_loop().create_task(aggiorna(conv_id, protetta))
    except RuntimeError:
        return
    _COMPITI.add(compito)
    compito.add_done_callback(_COMPITI.discard)
