"""Le mail salvate come file: «mia sorella me le ha salvate nei Download ma ci clicco e non si apre niente, mi tiri fuori gli allegati?» (1/1/2027).

Jack vedeva il codice della mail e diceva che gli allegati non li sapeva tirare fuori. Qui si aprono .eml (tutti i programmi di posta), .emlx (Mail del Mac) e .msg (Outlook):
chi, quando, oggetto, il testo, e gli allegati coi loro byte. Una PEC e' una busta: conta la mail che c'e' dentro. Il disegnino della firma non e' un allegato.
Sta sia sul server (per leggerle) sia sul PC (per salvare gli allegati, file_pc.estrai): solo la libreria di Python, niente rete."""
from __future__ import annotations

import email
import html
import mimetypes
import re
import struct
from datetime import datetime, timedelta, timezone
from email.header import decode_header
from email.utils import parsedate_to_datetime

TIPI = (".eml", ".emlx", ".msg")
DISEGNINO = 100 * 1024   # un'immagine dentro al testo piu' leggera di cosi' e' un logo o una firma, non una foto
# I programmi non si tirano fuori: per mail sono quasi sempre virus (Outlook e Gmail li bloccano).
PROGRAMMI = tuple(".exe .scr .com .pif .bat .cmd .js .jse .vbs .vbe .wsf .hta .lnk .msi .ps1 .jar .cpl .reg .iso .img .vhd .appx .scf .url".split())
_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def e_una_mail(nome) -> bool:
    return str(nome).lower().endswith(TIPI)


def apri(dati: bytes, nome: str = "", fondo: int = 0) -> dict:
    """{"da", "a", "cc", "oggetto", "data", "testo", "pec", "allegati": [{"nome", "dati", "disegnino"}]}. ValueError = non e' una mail."""
    if dati[:8] == _OLE:
        return _outlook(dati)
    if nome.lower().endswith(".emlx"):   # Mail del Mac: prima quanti byte e' lunga, poi la mail, poi le sue note
        capo, _, resto = dati.partition(b"\n")
        dati = resto[:int(capo)] if capo.strip().isdigit() else dati
    m = email.message_from_bytes(dati.lstrip(b"\r\n\xef\xbb\xbf"))
    if not m.keys() or not any(m.get(k) for k in ("From", "Subject", "Date", "To", "MIME-Version", "Content-Type")):
        raise ValueError("non e' una mail")
    return _mail(m, fondo)


def _mail(m, fondo: int) -> dict:
    semplice, ricco, allegati = [], [], []
    for p in _parti(m):
        tipo, come, suo = p.get_content_type(), p.get_content_disposition(), _nome_suo(p)
        if tipo == "message/rfc822":
            dentro = p.get_payload()
            dentro = dentro[0] if isinstance(dentro, list) and dentro else None
            if dentro is None or fondo > 3:
                continue
            sua = _mail(dentro, fondo + 1)
            if (suo or "").lower() == "postacert.eml":   # la busta della PEC: la mail vera e' questa
                return {**sua, "pec": True}
            allegati += [{"nome": suo or f"{sua['oggetto'] or 'mail'}.eml", "dati": dentro.as_bytes(), "disegnino": False}, *sua["allegati"]]
        elif tipo in ("text/plain", "text/html") and not suo and come != "attachment":
            (semplice if tipo == "text/plain" else ricco).append(_parole(p))
        elif tipo in ("application/pkcs7-signature", "application/x-pkcs7-signature", "application/pgp-signature") or not suo and tipo in ("text/calendar", "application/pgp-encrypted"):
            continue   # la firma elettronica della mail, e l'invito che e' anche nel testo
        else:
            suo = suo or f"allegato {len(allegati) + 1}{mimetypes.guess_extension(tipo) or ''}"
            allegati.append({"nome": suo, "dati": p.get_payload(decode=True) or b"", "disegnino": False, "cid": str(p.get("Content-ID") or "").strip(" <>\r\n"), "immagine": tipo.startswith("image/")})
    return _insieme({"da": _intestazione(m, "From"), "a": _intestazione(m, "To"), "cc": _intestazione(m, "Cc"), "oggetto": _intestazione(m, "Subject"), "data": _quando(m.get("Date"))}, "\n".join(semplice), "\n".join(ricco), allegati)


def _insieme(capo: dict, semplice: str, ricco: str, allegati: list[dict]) -> dict:
    for x in allegati:
        cid, immagine = x.pop("cid", ""), x.pop("immagine", False)
        x["disegnino"] = x["disegnino"] or bool(immagine and cid and len(x["dati"]) < DISEGNINO and f"cid:{cid}".lower() in ricco.lower())
    testo = semplice if semplice.strip() else senza_codice(ricco)
    return {**capo, "testo": re.sub(r"\n{3,}", "\n\n", testo.replace("\r\n", "\n").replace("\r", "\n")).strip(), "pec": False, "allegati": allegati}


def _parti(m):
    """Le foglie, in ordine. Una mail dentro alla mail resta intera."""
    da_fare, viste = [m], 0
    while da_fare and viste < 5000:
        p, viste = da_fare.pop(), viste + 1
        if p.is_multipart() and p.get_content_type() != "message/rfc822":
            da_fare += reversed([x for x in p.get_payload() if hasattr(x, "walk")])
        else:
            yield p


def _sciolta(t) -> str:
    """«=?utf-8?q?Novit=C3=A0?=» -> «Novità»."""
    try:
        pezzi = [(p if isinstance(p, str) else _in_lettere(p, c)) for p, c in decode_header(str(t))]
    except Exception:  # noqa: BLE001 - un'intestazione rotta resta com'e'
        pezzi = [str(t)]
    return " ".join("".join(pezzi).split())


def _in_lettere(b: bytes, come=None) -> str:
    for c in (come, "utf-8", "cp1252"):
        try:
            return b.decode(c) if c else b.decode("ascii")
        except (UnicodeDecodeError, LookupError):
            continue
    return b.decode("latin-1")


def _intestazione(m, nome: str) -> str:
    v = m.get(nome)
    return _sciolta(v)[:1000] if v is not None else ""


def _nome_suo(p) -> str:
    try:
        n = p.get_filename()
    except Exception:  # noqa: BLE001
        n = None
    return re.split(r"[\\/]", _sciolta(n))[-1].strip() if n else ""


def _parole(p) -> str:
    return _in_lettere(p.get_payload(decode=True) or b"", p.get_content_charset())


def _quando(t) -> str:
    try:
        return parsedate_to_datetime(str(t)).strftime("%d/%m/%Y, %H:%M") if t else ""
    except (TypeError, ValueError, IndexError):
        return str(t)[:60]


def senza_codice(t: str) -> str:
    """Le parole di una pagina web, con gli a capo al loro posto."""
    for via in ("style", "script", "head", "title"):
        pezzi, piano, da = [], t.lower(), 0
        while (i := piano.find(f"<{via}", da)) >= 0:
            j = piano.find(f"</{via}", i)
            if piano[i + len(via) + 1:i + len(via) + 2] not in (">", " ", "\n", "\r", "\t", "/"):   # «<header>» non e' «<head>»
                pezzi.append(t[da:i + 1])
                da = i + 1
                continue
            pezzi.append(t[da:i])
            da = len(t) if j < 0 else (piano.find(">", j) + 1 or len(t))
        t = "".join(pezzi) + t[da:]
    t = re.sub(r"[ \t\r\n]++", " ", t)
    t = re.sub(r"(?i)<br\b[^<>]{0,200}>|</(?:p|div|tr|li|h[1-6]|table|blockquote|header|section|footer|article|center)\s{0,5}>", "\n", t)
    t = re.sub(r"(?i)</t[dh]\s{0,5}>", "  ", t)
    t = html.unescape(re.sub(r"<[^<>]{0,20000}>", "", t)).replace("\xa0", " ")
    return "\n".join(r.strip() for r in t.split("\n"))


# ------------------------------------------------------------------ Outlook (.msg)

def _scatola(d: bytes) -> dict[str, bytes]:
    """{percorso: byte} di un file fatto a scatole (il formato di Outlook)."""
    grande, piccolo = 1 << struct.unpack_from("<H", d, 30)[0], 1 << struct.unpack_from("<H", d, 32)[0]
    if grande not in (512, 4096) or piccolo != 64:
        raise ValueError("non e' una mail")
    inizio_voci, _a, soglia, inizio_mini, _b, altre, _c = struct.unpack_from("<7I", d, 48)
    pezzo = lambda n: d[(n + 1) * grande:(n + 2) * grande]  # noqa: E731
    tavole = [x for x in struct.unpack_from("<109I", d, 76) if x < 0xFFFFFFFA]
    visti = set()
    while altre < 0xFFFFFFFA and altre not in visti and (p := pezzo(altre)) and len(p) == grande:
        visti.add(altre)
        *qui, altre = struct.unpack(f"<{grande // 4}I", p)
        tavole += [x for x in qui if x < 0xFFFFFFFA]
    fat = [x for n in tavole if len(p := pezzo(n)) == grande for x in struct.unpack(f"<{grande // 4}I", p)]

    def fila(n: int, tavola: list[int]) -> list[int]:
        fuori, gia = [], set()
        while n < len(tavola) and n not in gia:
            gia.add(n)
            fuori.append(n)
            n = tavola[n]
        return fuori
    tutto = lambda n: b"".join(pezzo(x) for x in fila(n, fat))  # noqa: E731
    elenco = tutto(inizio_voci)
    voci = []
    for i in range(0, len(elenco) - 127, 128):
        v = elenco[i:i + 128]
        lungo = struct.unpack_from("<H", v, 64)[0]
        voci.append((v[:max(0, min(lungo, 64) - 2)].decode("utf-16-le", "replace"), v[66], *struct.unpack_from("<3I", v, 68), *struct.unpack_from("<2I", v, 116)))
    if not voci:
        raise ValueError("non e' una mail")
    mini, minifat = tutto(voci[0][5]), [x for (x,) in struct.iter_unpack("<I", tutto(inizio_mini))] if inizio_mini < 0xFFFFFFFA else []
    fuori, da_fare, gia = {}, [(voci[0][4], "")], set()
    while da_fare:
        n, sopra = da_fare.pop()
        if n >= len(voci) or n in gia:
            continue
        gia.add(n)
        nome, tipo, prima, dopo, figlio, inizio, peso = voci[n]
        da_fare += [(prima, sopra), (dopo, sopra)]
        if tipo == 1:
            da_fare.append((figlio, f"{sopra}{nome}/"))
        elif tipo == 2:
            fuori[sopra + nome] = (b"".join(mini[x * 64:x * 64 + 64] for x in fila(inizio, minifat)) if peso < soglia else tutto(inizio))[:peso]
    return fuori


def _outlook(d: bytes, tutti: dict | None = None, sotto: str = "") -> dict:
    try:
        tutti = tutti if tutti is not None else _scatola(d)
    except (struct.error, IndexError, MemoryError) as exc:
        raise ValueError("non e' una mail") from exc

    def detto(numero: str, qui: str = sotto) -> str:
        b = tutti.get(f"{qui}__substg1.0_{numero}001F")
        return b.decode("utf-16-le", "replace").strip("\0") if b is not None else _in_lettere(tutti.get(f"{qui}__substg1.0_{numero}001E", b"")).strip("\0")
    if not any(k.startswith(f"{sotto}__substg1.0_") for k in tutti):
        raise ValueError("non e' una mail")
    quando, note = "", tutti.get(f"{sotto}__properties_version1.0", b"")
    for i in range(24 if sotto else 32, len(note) - 15, 16):
        tipo, _segni, valore = struct.unpack_from("<IIQ", note, i)
        if tipo in (0x00390040, 0x0E060040) and valore and not quando:
            try:
                quando = (datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=valore // 10)).astimezone().strftime("%d/%m/%Y, %H:%M")
            except (OverflowError, ValueError, OSError):
                pass
    ricco = detto("1013") or _in_lettere(tutti.get(f"{sotto}__substg1.0_10130102", b""))
    allegati = []
    for qui in sorted({m[0] for k in tutti if (m := re.match(re.escape(sotto) + r"__attach_version1\.0_#[0-9A-Fa-f]{8}/", k))}):
        nome, dati = detto("3707", qui) or detto("3704", qui) or detto("3001", qui), tutti.get(f"{qui}__substg1.0_37010102")
        if dati is None:
            if any(k.startswith(f"{qui}__substg1.0_3701000D/") for k in tutti) and qui.count("3701000D") < 3:   # una mail attaccata alla mail: quello che ha dentro
                try:
                    allegati += _outlook(b"", tutti, f"{qui}__substg1.0_3701000D/")["allegati"]
                except ValueError:
                    pass
            continue
        allegati.append({"nome": re.split(r"[\\/]", nome)[-1].strip() or f"allegato {len(allegati) + 1}", "dati": dati, "disegnino": False, "cid": detto("3712", qui),
                         "immagine": detto("370E", qui).startswith("image/") or nome.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".bmp"))})
    chi, suo = detto("0C1A"), detto("5D01") or detto("0C1F")
    return _insieme({"da": f"{chi} <{suo}>" if chi and "@" in suo and suo != chi else chi or suo, "a": detto("0E04"), "cc": detto("0E03"), "oggetto": detto("0037"), "data": quando}, detto("1000"), ricco, allegati)


# ------------------------------------------------------------------ i nomi degli allegati

def nomi(mail: list[tuple[str, str, list[tuple[str, str]]]]) -> tuple[list[tuple[int, int, str]], list[str], list[str]]:
    """Di ogni mail (file, oggetto, [(nome, impronta)]): (quali salvare e con che nome, i ripetuti identici, i programmi lasciati dentro).
    Due «F24.pdf» diversi prendono l'oggetto della loro mail: «F24 (IVA di dicembre).pdf»."""
    buono = lambda t: re.sub(r"\s{2,}", " ", re.sub(r'[\x00-\x1f<>:"/\\|?*]+', " ", str(t))).strip(" .")  # noqa: E731
    diversi: dict[str, set] = {}
    for _f, _o, suoi in mail:
        for n, h in suoi:
            diversi.setdefault(buono(n).lower(), set()).add(h)
    salva, uguali, programmi, gia, presi = [], [], [], set(), set()
    for i, (f, oggetto, suoi) in enumerate(mail):
        for j, (n, h) in enumerate(suoi):
            n = buono(n) or f"allegato {j + 1}"
            if n.lower().endswith(PROGRAMMI):
                programmi.append(n)
                continue
            if (n.lower(), h) in gia:
                uguali.append(n)
                continue
            gia.add((n.lower(), h))
            capo, punto, fine = n.rpartition(".") if re.search(r"\.[^\W_]{1,8}$", n) else (n, "", "")
            capo = capo[:120].strip(" .") or "allegato"
            if len(diversi[n.lower()]) > 1:
                capo += f" ({buono(oggetto)[:60].strip(' .') or buono(re.sub(r'[.][^.]{1,5}$', '', f))[:60]})"
            base, k = capo, 2
            while f"{capo}{punto}{fine}".lower() in presi:
                capo, k = f"{base} {k}", k + 1
            presi.add(f"{capo}{punto}{fine}".lower())
            salva.append((i, j, f"{capo}{punto}{fine}"))
    return salva, uguali, programmi
