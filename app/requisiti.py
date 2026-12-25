"""«Un programma vuole almeno 16 GB di RAM e 10 GB liberi sul disco: questo computer ce li ha?» (24/12/2026)

Provando Jack con un'AI vera: aveva letto «16 GB, 12,4 GB liberi adesso», e ha risposto «No, non ce l'hai»: ai programmi serve la memoria in tutto, non quella libera in quel momento.
Il confronto fra due numeri lo fa un programma, non un'AI:
- serve(): quanta RAM e quanto disco dice l'utente, con le sue parole;
- di_questo_pc(), nient_altro(): parla di questo computer (non «bastano 8 GB per giocare?»), e di RAM e disco soltanto;
- domanda_secca(): allora risponde il computer da solo, senza AI;
- confronto(): bastano o no, con la frase gia' pronta;
- dritta(): se l'AI dice il contrario di quel confronto, vale il confronto.
Solo regole, niente AI. Sta sul server: le misure le da' il computer (impostazioni_pc.py)."""
from __future__ import annotations

import re

_I = re.IGNORECASE
_GIGA = re.compile(r"(?<![\w.,])(\d{1,6}(?:[.,]\d{1,3})?) ?((?-i:[TGM]o)|(?:t|g|m)i?b|tera(?:bytes?)?|giga(?:bytes?)?|mega(?:bytes?)?)\b", _I)
_QUANTO = {"t": 1024.0, "g": 1.0, "m": 1 / 1024}   # in GB
_RAM = r"\bram\b|\bmemori[ae]\b(?! (?:interna|di massa|di archiviazione))|\bmemory\b|\barbeitsspeicher\b|\bm[ée]moire\b|\bmem[oó]ria\b"
_DISCO = r"\bdisch?[oi]\b|\bdisk\b|\bdrive\b|\bssd\b|\bhard\b|\bspazio\b|\bliber[oi]\b|\bspace\b|\bfree\b|\bstorage\b|\barchiviazione\b|\bfestplatte\w*|\bspeicherplatz\b|\bfrei\w*|\bdisque\b|\bespace\b|\blibres?\b|\bdiscos?\b|\bespacio\b|\bespaço\b"
_QUALE = re.compile(rf"(?P<ram>{_RAM})|(?P<disco>{_DISCO})", _I)
_ETICHETTA = re.compile(rf"(?:(?P<ram>{_RAM})|(?P<disco>{_DISCO}))(?: (?:liber[oi]|minim[oa]|su disco|space))?[ :=≥>(-]{{1,4}}(?:da |di |of |von |de |almeno |minimo |at least |min\.? ?){{0,2}}$", _I)
_SERVE = re.compile(r"\balmeno\b|\bminim[oai]\b|\bserv(?:e|ono|irebbero)\b|\bvuole\b|\brichied\w+|\brichiest[aoie]\b|\brequisit\w+|\bbast(?:a|ano|erebbe|eranno|erà)\b|\bci (?:st(?:a|anno)|entra(?:no)?)\b|\babbastanza\b|"
                    r"\bce (?:l[iae] h[ao]|l['’]? ?h[ao])\b|\bsufficient\w*|\bat least\b|\bminimum\b|\bneeds?\b|\brequire\w*|\benough\b|\bmindestens\b|\bbrauch\w+|\breicht\w*|\bau moins\b|\bbesoin\b|\bsuffi\w+|\bm[ií]nimo\b|"
                    r"\bnecesita\w*|\bal menos\b|\bpelo menos\b|\bprecisa\w*", _I)
_CI_STA = re.compile(r"\bci (?:st(?:a|anno)|entra(?:no)?)\b|\bspazio\b|\bposto\b|\bdoes it fit\b|\broom\b", _I)
_ALTROVE = re.compile(r"\bchiavett\w+|\busb\b|\besterno\b|\btelefon\w+|\bcellulare\b|\biphone\b|\bipad\b|\bandroid\b|\btablet\b|\bcloud\b|\bicloud\b|\bdropbox\b|\bonedrive\b|\bgoogle\b|\bnas\b|\bscheda (?:sd|di memoria)\b|"
                      r"\bphone\b|\bstick\b|\bhandy\b", _I)
_LETTERA = re.compile(r"\b(?:disco|disk|drive|unit[aà]|laufwerk|disque) ([a-z])\b:?", _I)


def serve(chiesto) -> list[tuple[str, float, str, str]]:
    """[("ram" | "disco", quanti GB, la lettera del disco, come l'ha scritto lui)] che secondo l'utente servono. [] = non chiede quello, o c'e' un numero che non si capisce di che cosa e'."""
    testo = " ".join(str(chiesto or "")[:2000].split())
    trovati = list(_GIGA.finditer(testo))
    if not trovati or len(trovati) > 4 or not _SERVE.search(testo) or _ALTROVE.search(testo):
        return []
    fuori: dict = {}
    for i, m in enumerate(trovati):
        prima = testo[trovati[i - 1].end() if i else 0:m.start()][-60:]
        dopo = testo[m.end():trovati[i + 1].start() if i + 1 < len(trovati) else len(testo)][:60]
        q = _ETICHETTA.search(prima) or _QUALE.search(dopo)
        che = q.lastgroup if q else "disco" if len(trovati) == 1 and _CI_STA.search(testo) else ""
        if not che or che in fuori:
            return []
        lettera = _LETTERA.search(dopo) if che == "disco" else None
        misura = m[2][0].lower()
        fuori[che] = (che, float(m[1].replace(",", ".")) * _QUANTO[misura], lettera[1].upper() if lettera else "",
                      ("ne serve " if m[1] == "1" else "ne servono ") + m[1].replace(".", ",") + ("" if misura == "g" else f" {misura.upper()}B"))
    return list(fuori.values())


_QUESTO_PC = re.compile(r"\b(?:quest[oa]|(?:il |sul |nel |al |del )?mio|sul|nel|al|sto|this|my|dieser?|mein|mon|cet|mi|este|meu) (?:computer|pc|portatile|mac|notebook|fisso|laptop|machine|rechner|ordinateur|ordenador|computador)\b|"
                        r"\bce l(?:[iae] |['’] ?| )h[ao]\b|\bho abbastanza\b|\bdo i have\b", _I)
_SI_INSTALLA = re.compile(r"\binstall\w+|\bscaric\w+|\bdownload\w*", _I)
_ALTRI_REQUISITI = re.compile(r"\bprocess\w+|\bcpu\b|\bcores?\b|\bi[3579]\b|\bryzen\b|\bsched[ae]\b|\bgpu\b|\bvideo\b|\bgrafic\w*|\bgraphic\w*|\bwindows\b|\bmacos\b|\blinux\b|\bversion\w*|\b(?:32|64)[ -]?bit\b|"
                              r"\bdirectx\b|\brisoluzion\w*|\bschermo\b|\bmonitor\b|\bscreen\b|\bghz\b|\brtx\b|\bgtx\b", _I)
_DI_PIU = re.compile(r"\bconsigl\w*|\bcompr\w+|\bnuov[oa]\b|\bdeve\b|\bdovr\w+|\bmigli\w+|\bperch[eé]['’]?|\bcome\b|\baggiung\w*|\baument\w*|\bespand\w*|\bliber(?:are|arlo|arne|a (?:spazio|un|qualche|il|lo))\b|\bapri\w*|\bscarica(?:mi|lo|la)\b|\binstalla(?:mi|lo|la)\b|\bpoi\b|"
                     r"\bse (?:s[iì]|no|non|ce|ci|basta)\b|\bquant[oa]\b|\bcerc\w+|\bmand\w+|\bscriv\w+|\bprezz\w+|\bcost\w+|\bveloc\w*|\blent\w*", _I)


def di_questo_pc(chiesto) -> bool:
    """«Questo computer ce li ha?», «ci sta un gioco da 90 GB? Devo installarlo». Non «bastano 8 GB di RAM per giocare?»: quella non e' una domanda su questo computer."""
    t = str(chiesto or "")[:2000]
    return bool(_QUESTO_PC.search(t) or _CI_STA.search(t) and _SI_INSTALLA.search(t))


def nient_altro(chiesto) -> bool:
    """RAM e disco soltanto: niente processore, scheda video, versione di Windows."""
    return not _ALTRI_REQUISITI.search(str(chiesto or "")[:2000])


def domanda_secca(testo) -> bool:
    """Vuole sapere solo se bastano, e lo chiede in italiano: lo dice il computer, senza AI."""
    from . import voce
    t = " ".join(str(testo or "").split())
    return len(t) <= 220 and di_questo_pc(t) and nient_altro(t) and not _DI_PIU.search(t) and bool(serve(t)) and not voce.lingua_certa(t)


def _gb(n: float) -> str:
    if n >= 1024:
        return f"{n / 1024:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " TB"
    return (f"{n:.0f}" if n >= 100 else f"{n:.1f}".removesuffix(".0")).replace(".", ",") + " GB"


def confronto(chiesto, misure: dict) -> tuple[bool, str] | None:
    """(bastano?, la frase da dire). None = non lo chiede, o manca una misura. misure: quelle date dal computer (impostazioni_pc.computer): ram e dischi, in GB."""
    voluti, si, no = serve(chiesto), [], []
    for che, quanti, lettera, servono in voluti:
        if che == "ram":
            if not (ha := misure.get("ram")):
                return None
            (si if ha >= quanti * 0.97 else no).append(f"{_gb(ha)} di RAM ({servono})")
            continue
        dischi = [d for d in misure.get("dischi") or [] if not lettera or re.match(rf"Disco {lettera}\b", d["nome"])]
        if not dischi:
            return None
        d = dischi[0] if dischi[0]["gb"] >= quanti else max(dischi, key=lambda x: x["gb"])
        dove = re.sub(r"^Disco", "disco", d["nome"].split(" (")[0])
        frase = f"{_gb(d['gb'])} liberi sul {dove} ({servono})"
        if d is not dischi[0] and d["gb"] >= quanti:
            frase += f", mentre sul {re.sub(r'^Disco', 'disco', dischi[0]['nome'].split(' (')[0])} ce ne sono solo {_gb(dischi[0]['gb'])}"
        (si if d["gb"] >= quanti else no).append(frase)
    if not voluti:
        return None
    if not no:
        return True, f"Sì: ha {' e '.join(si)}."
    return False, f"No: ha solo {' e '.join(no)}." + (f" Il resto invece va bene: {' e '.join(si)}." if si else "")


_NO = re.compile(r"^\W*(?:no\b|purtroppo\b|non (?:ce l|ne ha|ha\b|basta|è\b|e'|raggiung|soddisf)|not?\b|nein\b|non\b|leider\b)|\binsufficien\w+|\bnon (?:(?:è|e'|sono|sarebbe) (?:abbastanza|sufficient\w*)|basta(?:no)?\b|soddisfa\w*|ce l[iao]? ?h)|"
                 r"\bnot (?:enough|sufficient)\b|\bdoes(?:n'?t| not) (?:have|meet)\b|\bnicht (?:genug|genügend|ausreich\w*)\b", _I)
_SI = re.compile(r"^\W*(?:s[iì]['’]?(?!\w)|certo\b|yes\b|ja\b|oui\b|sim\b|perfetto\b)|\b(?:li|le|tutti|entrambi) (?:ha|soddisfa)\b|\bsoddisfa (?:tutti|entrambi|i requisiti)\b", _I)


def al_contrario(stato: dict, risposta: str) -> str:
    """Il confronto gia' fatto, se la risposta dice il contrario. "" = va bene."""
    bastano, frase = stato.get("bastano") or (None, "")
    if bastano is None:
        return ""
    return frase if bastano and _NO.search(risposta) or not bastano and _SI.search(risposta) and not _NO.search(risposta) else ""


def dritta(stato: dict, risposta: str) -> str:
    """Dice «no», e i numeri dicono di si': in italiano la risposta la da' il confronto."""
    from . import voce
    return frase if (frase := al_contrario(stato, risposta)) and voce.lingua_del_testo(risposta) == "it" else risposta
