"""Jack si fa vivo da solo: una notifica quando c'e' qualcosa che vale la pena dire, senza che l'utente chieda.

- Compleanni e anniversari che Jack ricorda (memoria): 3 giorni prima («ti aiuto col regalo?») e il giorno stesso.
- «Com'e' andata?»: il giorno dopo un impegno ricordato con un promemoria (visita, esame, colloquio, partita...).
- Sonno e umore dal diario: se negli ultimi giorni dormi molto meno o l'umore e' giu', un pensiero gentile.
- Le scadenze dei progetti (progetti_scadenze.py): tre giorni prima e il giorno prima. E un errore che Jack ha trovato da solo (progetti_soli.py).
- La domenica sera: la settimana che arriva (promemoria e compleanni) in due righe.

Regole: al massimo UNA al giorno, solo tra le 9 e le 21 dell'ora dell'utente, mai la stessa cosa due volte. Niente
AI (non costa niente, neanche col Gratis): i testi sono fissi e tradotti nella lingua dell'app (app/lingue.py).
Arriva come notifica e come messaggio di Jack in una chat nuova, cosi' basta rispondere. Si spegne in Impostazioni ›
Notifiche, tutto insieme o un tipo alla volta.
"""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date, datetime, timedelta

from . import lingue, memoria, preferenze, promemoria, push, registro, storage

ORA_INIZIO, ORA_FINE = 9, 21
TIPI = ("pro_compleanni", "pro_progetti", "pro_eventi", "pro_benessere", "pro_domenica")

_MESI = {
    # italiano, inglese, spagnolo, francese, tedesco, portoghese: i ricordi sono nella lingua in cui si parla
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
    "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
    "enero": 1, "febrero": 2, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
    "janvier": 1, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8,
    "septembre": 9, "octobre": 10, "décembre": 12,
    "januar": 1, "februar": 2, "märz": 3, "juni": 6, "juli": 7, "oktober": 10, "dezember": 12,
    "janeiro": 1, "fevereiro": 2, "março": 3, "maio": 5, "junho": 6, "julho": 7, "setembro": 9, "outubro": 10,
    "novembro": 11, "dezembro": 12,
}
_RE_RICORRENZA = re.compile(r"compleann|anniversar|onomastic|birthday|anniversary|cumplea|aniversari|anniversaire|"
                            r"geburtstag|jahrestag|aniversário", re.I)
_RE_DATA_MESE = re.compile(r"\b(\d{1,2})\s*+(?:º|°|st|nd|rd|th|\.|de)?\s*+(?:di\s++|de\s++|of\s++)?([a-zà-ÿ]{3,10})\b", re.I)
_RE_MESE_DATA = re.compile(r"\b([a-z]{3,10})\s+(\d{1,2})(?:st|nd|rd|th)?\b", re.I)  # «March 12»
_RE_DATA_NUMERI = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})(?:[/.-]\d{2,4})?\b")
# Impegni di cui chiedere com'e' andata (non «compra il latte»).
_RE_EVENTO = re.compile(r"visit|esam|colloqui|interrogaz|verific|partit|gara|riunion|appuntament|dentist|medic|"
                        r"concert|cena con|volo|viaggi|presentaz|discussion|laurea|operazion|intervist|prova|"
                        r"exam|interview|meeting|appointment|doctor|match|flight|trip|test\b", re.I)
_MAX_EVENTI = 30


def _oggi_utente(username: str, prefs: dict | None = None) -> datetime:
    fuso = (prefs or preferenze.ottieni(username)).get("fuso") or ""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(fuso if fuso else "Europe/Rome"))
    except Exception:  # noqa: BLE001 - fuso strano: ora italiana
        return datetime.now(promemoria.FUSO)


def data_in(testo: str) -> tuple[int, int] | None:
    """(giorno, mese) scritti in un ricordo: «il 12 marzo», «March 12», «12/03». None se non c'e'."""
    for g, m in _RE_DATA_MESE.findall(testo):
        mese = _MESI.get(m.lower())
        if mese and 1 <= int(g) <= 31:
            return int(g), mese
    for m, g in _RE_MESE_DATA.findall(testo):
        mese = _MESI.get(m.lower())
        if mese and 1 <= int(g) <= 31:
            return int(g), mese
    for g, m in _RE_DATA_NUMERI.findall(testo):
        if 1 <= int(g) <= 31 and 1 <= int(m) <= 12:
            return int(g), int(m)  # giorno/mese, come si scrive in Europa
    return None


def _tra_quanti_giorni(giorno: int, mese: int, oggi: date) -> int | None:
    for anno in (oggi.year, oggi.year + 1):
        try:
            d = date(anno, mese, giorno)
        except ValueError:  # 29 febbraio in un anno normale
            d = date(anno, 3, 1)
        if d >= oggi:
            return (d - oggi).days
    return None


def ricorrenze(username: str, oggi: date) -> list[tuple[int, str]]:
    """Compleanni e anniversari ricordati: (tra quanti giorni, il ricordo)."""
    uscita = []
    for f in memoria.elenca_fatti(username):
        testo = str(f.get("testo") or "")
        if not _RE_RICORRENZA.search(testo):
            continue
        quando = data_in(testo)
        giorni = _tra_quanti_giorni(*quando, oggi) if quando else None
        if giorni is not None:
            uscita.append((giorni, testo))
    return sorted(uscita)


def segna_evento(p: dict) -> None:
    """Quando parte un promemoria che sembra un impegno: domani Jack chiede com'e' andata."""
    testo = str(p.get("testo") or "")
    if promemoria.ripetizione(p) or not _RE_EVENTO.search(testo) or not p.get("username"):
        return
    testo = testo.removeprefix(promemoria._PREFISSI.get("", ""))[:120]
    giorno = _oggi_utente(p["username"]).date().isoformat()
    preferenze.aggiorna_interni(p["username"], lambda d: d.__setitem__(
        "_eventi_recenti", ([e for e in d.get("_eventi_recenti") or [] if isinstance(e, dict)]
                            + [{"testo": testo, "giorno": giorno}])[-_MAX_EVENTI:]))


def _benessere(username: str, oggi: date) -> str | None:
    """«sonno» se dorme molto meno del solito, «umore» se il diario e' giu' da giorni; None se va tutto bene."""
    voci = registro.tutte(username)
    recenti, prima = [], []
    for v in voci:
        if v.get("categoria") != "sonno" or not isinstance(v.get("valore"), (int, float)):
            continue
        giorni = (oggi - date.fromisoformat(v.get("data") or oggi.isoformat())).days
        (recenti if 0 <= giorni < 4 else prima if 4 <= giorni < 21 else []).append(v["valore"])
    if len(recenti) >= 3:
        media = sum(recenti) / len(recenti)
        if media < 6 and (not prima or sum(prima) / len(prima) - media >= 1):
            return "sonno"
    umori = [v["valore"] for v in voci if v.get("categoria") == "diario" and isinstance(v.get("valore"), (int, float))
             and 0 <= (oggi - date.fromisoformat(v.get("data") or oggi.isoformat())).days < 4]
    if len(umori) >= 3 and max(umori) <= 4:
        return "umore"
    return None


def _segno(*pezzi) -> str:
    return hashlib.sha256("|".join(map(str, pezzi)).encode()).hexdigest()[:12]


def scegli(username: str, adesso: datetime | None = None) -> dict | None:
    """Il messaggio di oggi per l'utente ({"segno", "titolo", "testo"}), o None se oggi non c'e' niente da dire."""
    prefs = preferenze.ottieni(username)
    if not prefs.get("proattivo", True):
        return None
    adesso = adesso or _oggi_utente(username, prefs)
    if not ORA_INIZIO <= adesso.hour < ORA_FINE:
        return None
    oggi = adesso.date()
    interni = preferenze.interni(username)
    if interni.get("_proattivo_giorno") == oggi.isoformat():
        return None  # oggi Jack si e' gia' fatto vivo
    gia = set(interni.get("_proattivo_fatti") or [])
    lin = lingue.di(username)
    candidati: list[dict] = []
    vuole = lambda tipo: prefs.get(tipo, True)  # noqa: E731

    if vuole("pro_compleanni"):
        for giorni, ricordo in ricorrenze(username, oggi):
            breve = ricordo if len(ricordo) <= 90 else ricordo[:88] + "…"
            if giorni == 0:
                candidati.append({"segno": _segno("oggi", oggi.year, ricordo), "priorita": 0,
                                  "titolo": lingue.tr(lin, "🎂 È oggi"),
                                  "testo": lingue.tr(lin, "Oggi è il giorno: «{}». Vuoi che ti aiuti a scrivere gli auguri?", breve)})
            elif giorni == 3:
                candidati.append({"segno": _segno("tre", oggi.year, ricordo), "priorita": 2,
                                  "titolo": lingue.tr(lin, "🎁 Tra 3 giorni"),
                                  "testo": lingue.tr(lin, "Tra 3 giorni: «{}». Hai già un'idea per il regalo? Se vuoi ti aiuto a sceglierlo.", breve)})
    if vuole("pro_progetti") and interni.get("_progetti_scadenze"):
        from . import progetti_scadenze
        s = progetti_scadenze.da_dire(username, interni, oggi, gia)
        if s:
            titolo = (lingue.tr(lin, "Oggi scade una cosa") if s["giorni"] == 0 else lingue.tr(lin, "Domani scade una cosa") if s["giorni"] == 1
                      else lingue.tr(lin, "Tra {} giorni scade una cosa", s["giorni"]))
            candidati.append({"segno": s["segno"], "priorita": 0 if s["giorni"] <= 1 else 1, "titolo": titolo, "progetto": s["pid"],
                              "testo": lingue.tr(lin, "Nel progetto «{}» c'è scritto: «{}». Se vuoi la prepariamo insieme.", s["progetto"], s["testo"])})
    if vuole("pro_progetti") and interni.get("_progetti_novita"):
        from . import progetti_soli
        n = progetti_soli.da_dire(username, interni, gia)
        if n:
            candidati.append({"segno": n["segno"], "priorita": 1, "titolo": lingue.tr(lin, "Ho trovato una cosa nel progetto"), "progetto": n["pid"],
                              "testo": lingue.tr(lin, "Ho ricontrollato «{}»: {}. Se vuoi lo sistemiamo insieme.", n["progetto"], n["titolo"].rstrip("."))})
    if vuole("pro_eventi"):
        ieri = (oggi - timedelta(days=1)).isoformat()
        for e in interni.get("_eventi_recenti") or []:
            if isinstance(e, dict) and e.get("giorno") == ieri:
                candidati.append({"segno": _segno("evento", ieri, e.get("testo")), "priorita": 1,
                                  "titolo": lingue.tr(lin, "Com'è andata?"),
                                  "testo": lingue.tr(lin, "Ieri avevi «{}». Com'è andata? Raccontami, se ti va.", e.get("testo", ""))})
                break
    if vuole("pro_benessere"):
        ultima = interni.get("_proattivo_benessere") or ""
        if not ultima or (oggi - date.fromisoformat(ultima)).days >= 7:
            cosa = _benessere(username, oggi)
            if cosa == "sonno":
                candidati.append({"segno": _segno("sonno", oggi), "priorita": 3, "benessere": True,
                                  "titolo": lingue.tr(lin, "😴 Un pensiero sul sonno"),
                                  "testo": lingue.tr(lin, "Negli ultimi giorni hai dormito meno del solito. Vuoi qualche idea per riposare meglio stasera?")})
            elif cosa == "umore":
                candidati.append({"segno": _segno("umore", oggi), "priorita": 3, "benessere": True,
                                  "titolo": lingue.tr(lin, "💛 Come stai?"),
                                  "testo": lingue.tr(lin, "Dal diario mi sembra che siano stati giorni pesanti. Ti va di parlarne? Sono qui.")})
    if vuole("pro_domenica") and oggi.weekday() == 6 and adesso.hour >= 17:
        prossimi = [p for p in promemoria.elenca(username)
                    if oggi.isoformat() < str(p.get("quando") or "")[:10] <= (oggi + timedelta(days=7)).isoformat()]
        feste = [r for g, r in ricorrenze(username, oggi) if 0 < g <= 7]
        if prossimi or feste:
            righe = [lingue.tr(lin, "Ecco la tua settimana:")]
            if prossimi:
                righe.append(lingue.tr(lin, "• {} promemoria: {}", len(prossimi),
                                       "; ".join(promemoria.testo_chiaro(p)[:50] for p in prossimi[:4])))
            for r in feste[:3]:
                righe.append(f"• {r[:90]}")
            righe.append(lingue.tr(lin, "Vuoi che organizziamo qualcosa insieme?"))
            candidati.append({"segno": _segno("domenica", oggi), "priorita": 4,
                              "titolo": lingue.tr(lin, "📅 La settimana che arriva"), "testo": "\n".join(righe)})

    candidati = [c for c in candidati if c["segno"] not in gia]
    return min(candidati, key=lambda c: c["priorita"]) if candidati else None


def manda(username: str, msg: dict, oggi: date) -> None:
    """Il messaggio in una chat nuova (basta rispondere) e la notifica che la apre."""
    def segna(d: dict) -> None:
        d["_proattivo_giorno"] = oggi.isoformat()
        d["_proattivo_fatti"] = ([s for s in d.get("_proattivo_fatti") or [] if s != msg["segno"]] + [msg["segno"]])[-60:]
        if msg.get("benessere"):
            d["_proattivo_benessere"] = oggi.isoformat()
    preferenze.aggiorna_interni(username, segna)  # prima di mandare: mai due volte, neanche se qualcosa va storto
    conv = storage.crea_conversazione(username, None)
    storage.rinomina_conversazione(username, conv["id"], msg["titolo"][:60])
    if msg.get("progetto"):  # la chat nasce dentro il suo progetto: Jack sa gia' di cosa si parla
        storage.aggiorna_conversazione(username, conv["id"], {"project_id": msg["progetto"]})
    storage.salva_messaggio(conv["id"], "assistant", msg["testo"])
    push.manda(username, msg["titolo"], msg["testo"].split("\n")[0][:160], f"/chat?c={conv['id']}")


# Il giro passa ogni 20 minuti su tutti gli iscritti, e ogni controllo sono diverse letture del database: per ognuno
# si segna la prossima ora utile e fino ad allora lo si salta senza leggere niente. Chi non aveva niente da sentire
# si riguarda tra due ore; chi ha gia' avuto il messaggio di oggi, o per cui e' sera tardi, domattina alle 9 (ora
# sua). Il conto sta in memoria: dopo un riavvio del server si ricontrollano tutti una volta, e non si perde niente.
_RIPOSO: dict[str, float] = {}
RIPOSO_SENZA_NOVITA = 2 * 3600


def _riposo(username: str, mandato: bool) -> float:
    """Tra quanti secondi ha senso riguardare questo utente."""
    try:
        ora = _oggi_utente(username)
    except Exception:  # noqa: BLE001 - preferenze irraggiungibili: si riprova tra due ore
        return RIPOSO_SENZA_NOVITA
    if not mandato and ORA_INIZIO <= ora.hour < ORA_FINE:
        return RIPOSO_SENZA_NOVITA
    mattina = ora.replace(hour=ORA_INIZIO, minute=0, second=0, microsecond=0)
    if ora.hour >= ORA_INIZIO:
        mattina += timedelta(days=1)
    return max(60.0, (mattina - ora).total_seconds())


def giro() -> int:
    """Una passata su chi ha le notifiche: a chi ha qualcosa da sentire oggi, la manda. Quanti messaggi."""
    mandati = 0
    adesso = time.monotonic()
    iscritti = push.iscritti()
    if len(_RIPOSO) > 2 * len(iscritti) + 100:  # via chi non e' piu' iscritto
        attuali = set(iscritti)
        for nome in [n for n in _RIPOSO if n not in attuali]:
            _RIPOSO.pop(nome, None)
    for username in iscritti:
        if _RIPOSO.get(username, 0) > adesso:
            continue
        try:
            msg = scegli(username)
            if msg:
                manda(username, msg, _oggi_utente(username).date())
                mandati += 1
            _RIPOSO[username] = adesso + _riposo(username, bool(msg))
        except Exception as exc:  # noqa: BLE001 - un utente che va storto non ferma gli altri
            print(f"[proattivo] {username}: {exc!r}")
    return mandati
