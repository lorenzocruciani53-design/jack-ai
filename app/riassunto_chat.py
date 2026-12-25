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
INTERI = 8                 # dopo ogni riassunto, gli ultimi messaggi che restano parola per parola
SOGLIA_MESSAGGI = 24       # messaggi non ancora riassunti oltre i quali si rifa' il riassunto
SOGLIA_CARATTERI = 24_000  # ...oppure caratteri (le risposte lunghe pesano piu' del numero)
PEZZO_RICHIESTA = 600      # ogni richiesta dell'utente: intera fino a qui, poi «[…]»
PEZZO_CORTO = 160          # le richieste piu' vecchie, quando sono tante
TETTO_RICHIESTE = 6_000    # tutte le richieste insieme
TETTO_JACK = 2_500         # il riassunto delle risposte di Jack: si riscrive, non si allunga
PEZZO_SOSPESO = 300        # risposte non ancora riassunte (modelli gratuiti fermi): solo l'inizio
TETTO_SOSPESO = 3_000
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
    return "\n".join(parti)


# --- quando e come si rifa' -----------------------------------------------------------------------------------

def _lungo(messaggi: list[dict]) -> int:
    return sum(len(m.get("content") or "") for m in messaggi)


def serve(messaggi: list[dict]) -> bool:
    """Va rifatto (o completato) il riassunto? Solo dopo una risposta, guardando tutta la chat."""
    r = ultimo(messaggi)
    resto = messaggi[r["copre"] if r else 0:]
    if len(resto) > INTERI and (len(resto) > SOGLIA_MESSAGGI or _lungo(resto) > SOGLIA_CARATTERI):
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
    "in un solo riassunto: non ripetere, togli quello che e' stato superato o corretto dopo."
)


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


async def _riassumi(vecchio: str, parte: list[dict], riservata: bool = False) -> str:
    """Il riassunto aggiornato delle risposte di Jack, da un modello gratuito. '' se non riesce."""
    from . import ai_router  # qui: ai_router importa gia' mezza app

    domanda = (f"Riassunto precedente:\n{vecchio.strip() or '(nessuno)'}\n\n"
               f"Parte nuova della chat:\n{_per_il_modello(parte)}\n\n"
               "Ora scrivi solo il riassunto aggiornato, in italiano.")
    risposta = await ai_router.chiamata_di_servizio([
        {"role": "system", "content": ISTRUZIONI.format(tetto=TETTO_JACK)},
        {"role": "user", "content": domanda},
    ], riservata=riservata)  # chat con posta, Drive o dati del Team: solo servizi che non addestrano
    return _risposta_buona(risposta)


async def aggiorna(conv_id: str) -> None:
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
        if time.monotonic() >= _FERMO.get(conv_id, 0):
            for _ in range(GIRI):
                if ai_fino >= copre:
                    break
                fine = _pezzo(messaggi, ai_fino, copre)
                nuovo = await _riassumi(scritto, messaggi[ai_fino:fine], any(m.get("riservato") for m in messaggi))
                if not nuovo:
                    _FERMO[conv_id] = time.monotonic() + PAUSA_ERRORE
                    break
                ai_fino, scritto = fine, nuovo
        if r and copre == r["copre"] and ai_fino == r["ai_fino"]:
            return  # niente di nuovo da salvare
        riassunto = {"v": VERSIONE, "copre": copre, "ai_fino": ai_fino, "testo": scritto,
                     "impronta": _impronta(messaggi[:copre]), "quando": datetime.now(timezone.utc).isoformat()}
        await asyncio.to_thread(storage.metti_riassunto, conv_id, copre - 1, riassunto)
    except Exception as exc:  # noqa: BLE001 - un riassunto mancato non deve mai rovinare la chat
        print(f"[riassunto] chat {conv_id}: {exc!r}", file=sys.stderr)
    finally:
        _IN_CORSO.discard(conv_id)


def programma(conv_id: str) -> None:
    """Fa partire il riassunto senza far aspettare nessuno (il compito resta vivo fino alla fine)."""
    try:
        compito = asyncio.get_running_loop().create_task(aggiorna(conv_id))
    except RuntimeError:
        return
    _COMPITI.add(compito)
    compito.add_done_callback(_COMPITI.discard)
