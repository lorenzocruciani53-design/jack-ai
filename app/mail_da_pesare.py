"""Le mail salvate fra le carte non pesano tutte uguale (2/1/2027).

Provando Jack con due AI vere: nella storia di una cucina arrivata sbagliata, da dare all'associazione dei consumatori, c'era anche «1 dicembre: offerte di Natale, divani al 30 per cento in meno»; e le chiavi trovate in
piscina andavano a chi il giorno dopo aveva riscritto «scusate il disturbo, le ho ritrovate io». Qui, sotto ai documenti letti, si dice:
- pubblicita(): quale mail e' mandata a tutti i clienti, e non parla di lui. Solo se la richiesta e' raccontare dei fatti, e delle offerte non parla;
- ci_ripensa(): chi ha scritto due volte, e la seconda dice che la prima non vale piu'.
Nel dubbio niente. Solo regole, in italiano; sta sul server."""
from __future__ import annotations

import datetime
import re

from .quale_riga import liscio

_TESTATA = re.compile(r"\AMAIL SALVATA\n(?P<testa>(?:[^\n]{1,400}\n){2,8})\n?(?P<corpo>.{0,6000})", re.S)
_CAMPO = re.compile(r"(?m)^(Da|A|Data|Oggetto): ([^\n]{0,300})$")
_PROMO = re.compile(r"\b(?:offert[ae]\b(?! (?:per il|n\.|numero|di lavoro|economica))|scont[oi]\b|saldi\b|promozion\w+|promo\b|black friday|newsletter|coupon|codice sconto|buono sconto|sottocosto|(?:\d{1,2} ?%|per cento) (?:in meno|di sconto))")
_A_TUTTI = re.compile(r"\b(?:disiscriv\w+|annulla(?:re)? l'iscrizione|cancellati dalla lista|non vuoi piu' ricevere|visualizza nel browser|ricevi questa mail perche)\b|\btutti i (?:nostri )?(?:client|divan|prodott|model|negoz)\w+")
_SUO = re.compile(r"\b(?:(?:il |la |del |della |sul |suo |tuo |vostro |n\. ?)?(?:ordine|contratto|fattura|preventivo|pratica|reclamo|bonifico) (?:n\.?|numero|del \d|\d)|(?:suo|sua|tuo|tua|vostro|vostra) (?:ordine|contratto|fattura|preventivo|pratica|reclamo|segnalazione|appuntamento|consegna))\b")
_PARLA_DI_LUI = re.compile(r"\b(?:consegn\w+|ritard\w+|slitt\w+|cancellat[oaie] il|cancellazion\w+|rimbors\w+|disdett\w+|termin[aei]\w*|scad\w+|contratt\w+|abbonament\w+|guast\w+|sospes\w+|variazion\w+|annullat\w+|volo|scusar\w+|ci scusiamo|disagi\w*|le offriamo|ti offriamo|vi offriamo|ordine|fattura|riparazion\w+|sostituzion\w+)\b")
_DEI_FATTI = re.compile(r"\b(?:stori[ae]|cronologia|cronistoria|i fatti|dei fatti|ogni fatto|(?:che )?cos'?a? e' success\w|com'e' andata|ricostru\w+|in fila|dal primo all'ultimo|linea del tempo|reclamo|diffida|memoria|denuncia|esposto|riassunt\w+ (?:della|dei) (?:vicenda|faccenda|fatti))\b")
_ALTRO_CHE_FATTI = re.compile(r"\b(?:offert[ae]|scont[oi]|pubblicit\w+|promozion\w+|newsletter|ogni mail|tutte le mail|elenco delle mail|quante mail)\b")
_NON_VALE_PIU = re.compile(r"\b(?:(?:l'ho|l[eia] ho|li abbiamo|le abbiamo|l'abbiamo|ho|abbiamo) (?:poi |gia' )?(?:ritrovat|risolt|trovat)\w (?:io|noi|da sol\w|a casa|in (?:macchina|borsa|casa)|nell\w+|sotto|dentro|tutto)|(?:l'ho|l[eia] ho|li abbiamo|le abbiamo|l'abbiamo) (?:poi |gia' )?ritrovat\w|non (?:mi |ci |vi )?(?:serve|servono|occorre|interessa) piu'|come non detto|"
                           r"lasci\w{1,3} (?:pure )?(?:stare|perdere)|ho cambiato idea|ci ho ripensato|(?:annull|disdic)\w+ (?:tutto|la richiesta|la prenotazione|l'ordine|l'appuntamento)|non vengo piu'|non veniamo piu'|tutto risolto|falso allarme)\b")


_NON_DEL_TUTTO = re.compile(r"\?|\b(?:ma|pero'|invece|tranne|eccetto|manca\w*|ancora)\b")   # «la cuffia l'ho trovata, ma le chiavi no»


def _ripensa(frase: str) -> bool:
    f = _piano(frase)
    return any(not re.search(r"\bnon (?:\w+ ){0,2}$", f[:m.start()]) for m in _NON_VALE_PIU.finditer(f))


def _piano(t) -> str:
    return " ".join(liscio(str(t or "")).replace("’", "'").split())


def mail(testo) -> dict | None:
    """{"da", "a", "data", "oggetto", "corpo"} di una mail salvata; None = non lo e'."""
    m = _TESTATA.match(str(testo or "").replace("\r", "").lstrip())
    if not m:
        return None
    x = {k.lower(): v.strip() for k, v in _CAMPO.findall(m["testa"])}
    corpo = re.split(r"(?m)^(?:>|Non ha allegati\.|Il \d[^\n]{0,80} ha scritto:)", m["corpo"])[0].strip()   # quello che cita sotto l'ha scritto un altro
    g = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:, (\d{1,2}):(\d\d))?", x.get("data", ""))
    try:
        quando = datetime.datetime(int(g[3]), int(g[2]), int(g[1]), int(g[4] or 0), int(g[5] or 0)) if g else None
    except ValueError:
        quando = None
    return {"da": x.get("da", ""), "a": x.get("a", ""), "quando": quando, "oggetto": x.get("oggetto", ""), "corpo": corpo}


def _corto(d) -> str:
    return re.split(r"[\\/]", str(d))[-1]


def pubblicita(testi: dict) -> list[str]:
    fuori = []
    for d, t in list((testi or {}).items())[:60]:
        if not (x := mail(t)) or len(x["corpo"]) > 3000:
            continue
        oggetto, corpo = _piano(x["oggetto"]), _piano(x["corpo"])
        suoi = [p for p in re.findall(r"[a-z]{3,}", _piano(re.sub(r"<[^>]*>", "", x["a"])))]
        if oggetto.startswith(("re:", "r:", "fwd:", "i:")) or any(re.search(rf"\b{p}\b", corpo) for p in suoi) or _SUO.search(f"{oggetto} {corpo}") or _PARLA_DI_LUI.search(f"{oggetto} {corpo}"):
            continue
        if _PROMO.search(oggetto) and (_A_TUTTI.search(corpo) or _PROMO.search(corpo)) or _PROMO.search(corpo) and _A_TUTTI.search(corpo):
            fuori.append(_corto(d))
    return fuori


def ci_ripensa(testi: dict) -> list[tuple[str, str, list[str], str]]:
    """[(chi, il file dell'ultima, i file di prima, la frase)]: l'ultima dice che la richiesta di prima non vale piu'."""
    di_chi: dict[str, list] = {}
    for d, t in list((testi or {}).items())[:60]:
        if (x := mail(t)) and x["quando"] and x["da"]:
            di_chi.setdefault(_piano(x["da"]), []).append((x["quando"], _corto(d), x))
    fuori = []
    for sue in di_chi.values():
        sue.sort(key=lambda q: q[0])
        _q, file, x = sue[-1]
        senza_re = lambda o: re.sub(r"\A(?:(?:re|r|fwd|i)\s?:\s?)+", "", _piano(o))  # noqa: E731
        prima = [f for q, f, y in sue[:-1] if q < x["quando"] and senza_re(y["oggetto"]) == senza_re(x["oggetto"])]
        frase = next((f.strip() for f in re.split(r"(?<=[.!?])\s+|\n+", x["corpo"]) if _ripensa(f)), "") if not _NON_DEL_TUTTO.search(_piano(x["corpo"])) else ""
        if prima and frase:
            fuori.append((re.sub(r"\s*<[^>]*>", "", x["da"]), file, prima, frase[:200]))
    return fuori


def nota(stato: dict, chiesto, testi: dict) -> str:
    c, fuori = _piano(str(chiesto or "")[:6000]), []
    if _DEI_FATTI.search(c) and not _ALTRO_CHE_FATTI.search(c) and (pp := pubblicita(testi)) and len(pp) < len(testi):
        fuori.append(f"- {', '.join(f'«{p}»' for p in pp[:6])}: {'sono' if len(pp) > 1 else "e'"} pubblicita' mandata a tutti i clienti, non un fatto di questa vicenda: nel documento non va.")
    for chi, file, prima, frase in ci_ripensa(testi)[:6]:
        fuori.append(f"- {chi} ha riscritto dopo, in «{file}»: «{frase}». Quello che chiedeva in {', '.join(f'«{p}»' for p in prima[:3])} non vale piu'.")
    dette = stato.setdefault("mail_pesate", [])
    fuori = [f for f in fuori if f not in dette]
    dette += fuori
    return "\n\nLE MAIL, guardate una per una da Jack:\n" + "\n".join(fuori) if fuori else ""
