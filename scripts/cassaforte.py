"""La cassaforte delle chiavi che firmano le app di Jack (cartella Jack-chiavi di questo PC, fuori dal progetto).

Chi le avesse potrebbe spacciare un programma suo per un aggiornamento di Jack, e chi le perde non puo' piu' aggiornare nessuno. Per questo
non restano in chiaro sul disco: le chiude Windows, e si riaprono solo con l'account di Lorenzo su questo PC. Chi porta via il disco, un
altro account o un programma che fruga nelle cartelle trova file che non si aprono. Non ferma un programma che gira gia' come Lorenzo.
Se il PC si rompe c'e' la copia di riserva, chiusa con una password che sa solo Lorenzo: si tiene fuori da qui.

    pythonw scripts/cassaforte.py                      la finestra: si sceglie la password e si chiude tutto
    python scripts/cassaforte.py --stato               che cosa e' chiuso e che cosa no, mai il contenuto
    pythonw scripts/cassaforte.py --recupera COPIA     su un PC nuovo: riprende le chiavi dalla copia di riserva

Nei programmi: from cassaforte import apri; apri("jack-aggiornamenti-firma.pem") sono i byte. Mai stamparli.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import shutil
import sys
import unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CARTELLA = Path(os.environ.get("JACK_CHIAVI") or Path.home() / "Jack-chiavi")
CHIUSA = ".chiusa"
FIRME = ("jack-aggiornamenti-firma.pem", "jack-android-firma.p12", "jack-android-firma.password.txt")
DOPPIONI = ("jack-android-firma.base64.txt",)  # la stessa chiave Android scritta in un altro modo: si rifa' quando serve
RISERVA = "Jack-chiavi-riserva.jack"
MINIMO = 12
_TESTA = b"JACK-RISERVA-1\n"
LEGGIMI = """Le chiavi di Jack. NON cancellare questa cartella e NON metterla su GitHub.

I file che finiscono con .chiusa si aprono solo dal tuo account di Windows, su questo PC. Li usa Jack da solo.
jack-aggiornamenti-firma: firma gli aggiornamenti di Jack per computer. jack-android-firma: firma l'app Android.
jack-aggiornamenti-pubblica.txt non e' un segreto: e' gia' dentro Jack.

Jack-chiavi-riserva.jack e' la copia di riserva: si apre con la password che hai scelto tu, su qualsiasi PC Windows.
Tienila anche fuori da qui (una chiavetta, il tuo Drive). Se il PC si rompe, sul PC nuovo si lancia:
    pythonw scripts/cassaforte.py --recupera Jack-chiavi-riserva.jack
Se dimentichi la password qui continua a funzionare tutto: apri di nuovo la finestra e fai una copia nuova.
"""


class Cassaforte(Exception):
    """Qualcosa non va, detto come si puo' leggere."""


# ------------------------------------------------------------------ Windows, e la password

def _windows(dati: bytes, chiudi: bool) -> bytes:
    sys.path.insert(0, str(RADICE))
    try:
        from app.agente_pc import _dpapi
    finally:
        sys.path.remove(str(RADICE))
    fatto = _dpapi(dati, chiudi)
    if fatto is None:
        raise Cassaforte("Windows non riesce a chiudere le chiavi." if chiudi else "Queste chiavi non si aprono da questo account di Windows: "
                         "si riprendono dalla copia di riserva (scripts/cassaforte.py --recupera).")
    return fatto


def _da_password(password: str, sale: bytes) -> bytes:
    parole = unicodedata.normalize("NFC", password.strip()).encode("utf-8")
    return hashlib.scrypt(parole, salt=sale, n=2 ** 17, r=8, p=1, maxmem=2 ** 28, dklen=32)


def cifra(segreti: dict[str, bytes], password: str) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    sale, numero = os.urandom(16), os.urandom(12)
    chiaro = json.dumps({n: base64.b64encode(d).decode() for n, d in segreti.items()}).encode()
    return _TESTA + base64.b64encode(sale + numero + AESGCM(_da_password(password, sale)).encrypt(numero, chiaro, _TESTA)) + b"\n"


def decifra(copia: bytes, password: str) -> dict[str, bytes]:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    if not copia.startswith(_TESTA):
        raise Cassaforte("Questa non e' una copia di riserva di Jack.")
    try:
        dentro = base64.b64decode(copia[len(_TESTA):].strip(), validate=True)
    except ValueError:
        dentro = b""
    if len(dentro) < 28 + 16:
        raise Cassaforte("Questa copia è rovinata: ne serve un'altra.")
    chiave = _da_password(password, dentro[:16])  # fuori dal try: se il PC non ha memoria non e' colpa della password
    try:
        chiaro = AESGCM(chiave).decrypt(dentro[16:28], dentro[28:], _TESTA)
    except InvalidTag:
        raise Cassaforte("La password non è quella giusta, oppure la copia è rovinata.") from None
    return {n: base64.b64decode(d) for n, d in json.loads(chiaro).items() if n in FIRME}


def password_ok(password: str, di_nuovo: str) -> None:
    password = password.strip()
    if len(password) < MINIMO or len(set(password.lower())) < 5:
        raise Cassaforte(f"Troppo facile: almeno {MINIMO} caratteri. Quattro parole a caso vanno benissimo.")
    if password != di_nuovo.strip():
        raise Cassaforte("Le due password non sono uguali.")


# ------------------------------------------------------------------ i file

def _scrivi(file: Path, dati: bytes) -> None:
    """Il file di prima resta intero finche' quello nuovo non e' scritto tutto."""
    file.parent.mkdir(parents=True, exist_ok=True)
    nuovo = file.with_name(file.name + ".nuovo")
    with open(os.open(nuovo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600), "wb") as f:
        f.write(dati)
        f.flush()
        os.fsync(f.fileno())
    os.replace(nuovo, file)


def _chiusa(nome: str) -> Path:
    return CARTELLA / (nome + CHIUSA)


def c_e(nome: str) -> bool:
    return _chiusa(nome).is_file() or (CARTELLA / nome).is_file()


def mancano() -> list[str]:
    """Le chiavi che qui non ci sono, ne' chiuse ne' in chiaro: solo i nomi."""
    return [n for n in FIRME if not c_e(n)]


def _riconosci(segreti: dict[str, bytes]) -> None:
    """Sono proprio le chiavi di Jack? Un file vuoto o sbagliato, messo al posto di quello buono, sarebbe una chiave persa per sempre."""
    import firma_aggiornamenti  # le loro meta' pubbliche: quelle dei Jack gia' installati
    import firma_android
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.serialization import pkcs12

    try:
        privata = serialization.load_pem_private_key(segreti[FIRME[0]], None)
        pubblica = privata.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        buona = base64.b64encode(pubblica).decode() == firma_aggiornamenti.chiave_dei_pc()
    except Exception:  # noqa: BLE001 - non e' nemmeno una chiave
        buona = False
    if not buona:
        raise Cassaforte(f"{FIRME[0]} non è la chiave di Jack. Non ho toccato niente.")
    try:
        privata, certificato, _altri = pkcs12.load_key_and_certificates(segreti[FIRME[1]], segreti[FIRME[2]].strip())
        buona = privata is not None and certificato.fingerprint(hashes.SHA256()).hex() == firma_android.IMPRONTA
    except Exception:  # noqa: BLE001 - idem, o non si apre con la sua password
        buona = False
    if not buona:
        raise Cassaforte(f"{FIRME[1]} non è la chiave di Jack, o la sua password non è quella giusta. Non ho toccato niente.")


def apri(nome: str) -> bytes:
    """Una chiave: dalla cassaforte, o dal file com'era se non e' ancora chiusa. Se ci sono tutti e due vale quello in chiaro: e' una
    chiave nuova messa li' a mano, o una chiusura rimasta a meta' (e allora sono uguali)."""
    if not c_e(nome):
        raise Cassaforte(f"Su questo PC manca {nome}: sta nella cartella {CARTELLA.name}, o nella copia di riserva.")
    in_chiaro = CARTELLA / nome
    return in_chiaro.read_bytes() if in_chiaro.is_file() else _windows(_chiusa(nome).read_bytes(), False)


def _qui(nome: str) -> bytes | None:
    """La chiave che c'e' su questo PC; None se non c'e' o se l'ha chiusa un altro account di Windows."""
    try:
        return apri(nome)
    except Cassaforte:
        return None


def chiudi(password: str) -> Path:
    """Fa la copia di riserva, chiude ogni chiave e la rilegge. Solo quando tutto torna toglie quelle in chiaro.
    O ci sono tutte, e sono le chiavi di Jack, o non si comincia: una copia incompleta prenderebbe il posto di quella buona."""
    manca = mancano()
    if len(manca) == len(FIRME):
        raise Cassaforte("Qui non ci sono chiavi da chiudere.")
    if manca:
        raise Cassaforte(f"Manca {' e '.join(manca)}: si riprende dalla copia di riserva, poi se ne fa una nuova. Non ho toccato niente.")
    segreti = {n: apri(n) for n in FIRME}
    _riconosci(segreti)
    copia, riserva = cifra(segreti, password), CARTELLA / RISERVA
    if decifra(copia, password) != segreti:
        raise Cassaforte("La copia di riserva non si rilegge: le chiavi sono rimaste com'erano.")
    _scrivi(riserva, copia)
    if riserva.read_bytes() != copia:
        raise Cassaforte("La copia di riserva non si rilegge: le chiavi sono rimaste com'erano.")
    _metti(segreti)
    _spiega()
    for nome in (*FIRME, *DOPPIONI):
        (CARTELLA / nome).unlink(missing_ok=True)
    return riserva


def _spiega() -> None:
    with contextlib.suppress(OSError):  # aperto in un altro programma: resta quello di prima, le chiavi sono a posto lo stesso
        _scrivi(CARTELLA / "LEGGIMI.txt", LEGGIMI.encode("utf-8"))


def _metti(segreti: dict[str, bytes]) -> None:
    chiuse = {n: _windows(d, True) for n, d in segreti.items()}
    for nome, dati in chiuse.items():
        _scrivi(_chiusa(nome), dati)
        if _windows(_chiusa(nome).read_bytes(), False) != segreti[nome]:
            raise Cassaforte("Una chiave chiusa non si rilegge: quelle di prima sono ancora al loro posto.")


def recupera(copia: Path, password: str) -> list[str]:
    """Su un PC nuovo, o se qui ne e' sparita una: dalla copia di riserva alla cassaforte di questo account. Una copia vecchia non prende il
    posto di chiavi piu' nuove: se qui ce n'e' una che si apre ed e' diversa, non si tocca niente."""
    segreti = decifra(Path(copia).read_bytes(), password)
    if set(segreti) != set(FIRME):
        raise Cassaforte("In questa copia non ci sono tutte le chiavi: ne serve un'altra. Non ho toccato niente.")
    _riconosci(segreti)
    if any(_qui(nome) not in (None, dati) for nome, dati in segreti.items()):
        raise Cassaforte("Le chiavi di questo PC sono diverse da quelle della copia, che è più vecchia. Non ho toccato niente.")
    _metti(segreti)
    if Path(copia).resolve() != (CARTELLA / RISERVA).resolve():
        _scrivi(CARTELLA / RISERVA, Path(copia).read_bytes())
    _spiega()
    return sorted(segreti)


def copia_in(dove: Path) -> None:
    """La copia di riserva anche in un altro posto, riletta."""
    riserva = CARTELLA / RISERVA
    if CARTELLA.resolve() in dove.resolve().parents:
        raise Cassaforte("Qui la copia c'è già: scegli un posto fuori da questo PC, come una chiavetta o il tuo Drive.")
    shutil.copyfile(riserva, dove)
    if dove.read_bytes() != riserva.read_bytes():
        raise Cassaforte("La copia non è venuta bene: prova un altro posto.")


def aperte() -> list[str]:
    """Le chiavi ancora in chiaro: solo i nomi."""
    return [n for n in (*FIRME, *DOPPIONI) if (CARTELLA / n).is_file()]


# ------------------------------------------------------------------ la finestra

PAGINA = """<!doctype html><html lang="it"><meta charset="utf-8"><title>Le chiavi di Jack</title><style>
:root { --bg: #fdfdfc; --testo: #1c1b19; --muto: #6d6a64; --bordo: #d6d3cc; --campo: #fff; --pieno: #1c1b19; --su-pieno: #fff; --rosso: #b42318; --verde: #067647; }
@media (prefers-color-scheme: dark) { :root { --bg: #1b1b1b; --testo: #ececec; --muto: #a3a3a0; --bordo: #3d3d3d; --campo: #242424; --pieno: #ececec; --su-pieno: #1b1b1b; --rosso: #f97066; --verde: #4ade80; } }
* { box-sizing: border-box; } html, body { height: 100%; margin: 0; }
body { display: grid; place-items: center; padding: 28px; background: var(--bg); color: var(--testo); font: 15px/1.55 "Segoe UI", system-ui, sans-serif; user-select: none; }
main { width: 100%; max-width: 380px; } img { width: 52px; height: 52px; display: block; margin-bottom: 18px; }
h1 { margin: 0 0 10px; font-size: 24px; font-weight: 600; letter-spacing: -.01em; } p { margin: 0 0 12px; color: var(--muto); }
label { display: block; margin: 16px 0 6px; font-size: 13.5px; font-weight: 600; }
input { width: 100%; height: 44px; padding: 0 14px; border: 1px solid var(--bordo); border-radius: 12px; background: var(--campo); color: var(--testo); font: inherit; outline: none; }
input:focus { border-color: var(--testo); }
button { width: 100%; height: 46px; margin-top: 20px; border: 0; border-radius: 999px; background: var(--pieno); color: var(--su-pieno); font: inherit; font-weight: 600; cursor: pointer; transition: opacity .15s, transform .15s; }
button:hover { opacity: .88; } button:active { transform: scale(.985); } button:disabled { opacity: .45; cursor: default; } button.piano { margin-top: 8px; background: none; color: var(--muto); }
.dice { min-height: 22px; margin: 12px 0 0; font-size: 14px; } #dice { min-height: 44px; } .no { color: var(--rosso); } .si { color: var(--verde); } [hidden] { display: none !important; }
section { animation: su .25s ease-out; } @keyframes su { from { opacity: 0; transform: translateY(6px); } } @media (prefers-reduced-motion: reduce) { section { animation: none; } }
</style><main><img src="@LOGO@" alt="">
<section id="prima"><h1 id="titolo">Le chiavi di Jack</h1><p id="cosa">Firmano le app di Jack: chi le ha può spacciare un programma suo per un aggiornamento. Adesso su questo PC sono file come gli altri.</p>
<p id="come">Scegli una password: Jack le chiude qui dentro e prepara una copia di riserva, che si apre solo con quella.</p>
<form id="modulo"><label for="p1">Password</label><input id="p1" type="password" autocomplete="new-password" autofocus>
<div id="ancora"><label for="p2">Scrivila di nuovo</label><input id="p2" type="password" autocomplete="new-password"></div>
<p class="dice" id="dice">Almeno 12 caratteri. Quattro parole a caso vanno benissimo: segnale su un foglio.</p><button id="vai">Chiudi le chiavi</button></form></section>
<section id="dopo" hidden><h1>Fatto</h1><p id="fatto">Jack funziona come prima, e queste chiavi si aprono solo dal tuo account su questo PC.</p>
<div id="riserva"><p>Manca una cosa: tieni la copia di riserva anche fuori da qui, su una chiavetta o nel tuo Drive. Se il PC si rompe, è l'unico modo per riaverle.</p>
<p class="dice" id="dove"></p><button id="salva">Salva la copia di riserva</button></div><button class="piano" id="fine">Chiudi la finestra</button></section></main><script>
const $ = (id) => document.getElementById(id), api = () => window.pywebview.api;
const dice = (chi, testo, come) => { $(chi).textContent = testo; $(chi).className = "dice " + (come || ""); };
let recupera = false;
window.addEventListener("pywebviewready", async () => {
  const s = await api().stato(); recupera = s.recupera;
  if (recupera) { $("cosa").textContent = (s.manca ? "Su questo PC manca una delle chiavi. " : "") + "Riprendi le chiavi dalla copia di riserva."; $("come").textContent = "Scrivi la password che avevi scelto."; $("ancora").hidden = true; $("vai").textContent = "Riprendi le chiavi"; dice("dice", ""); }
  else if (s.manca) { $("cosa").textContent = "Su questo PC manca una delle chiavi, e qui non c'è la copia di riserva."; $("come").textContent = "Cercala su una chiavetta o nel tuo Drive e mettila nella cartella " + s.cartella + ": poi riapri questa finestra."; $("modulo").hidden = true; }
  else if (s.chiuse) { $("cosa").textContent = "Su questo PC sono già chiuse: si aprono solo dal tuo account."; $("come").textContent = "Se hai perso la password o la copia di riserva, scegline una nuova: Jack prepara un'altra copia."; $("vai").textContent = "Fai una copia nuova"; }
});
$("modulo").addEventListener("submit", async (e) => {
  e.preventDefault(); $("vai").disabled = true;
  const r = await api()[recupera ? "riprendi" : "chiudi"]($("p1").value, $("p2").value).catch(() => ({ no: "Non ci riesco: riprova." })); $("vai").disabled = false;
  if (r.no) { dice("dice", r.no, "no"); return; }
  $("p1").value = $("p2").value = ""; $("prima").hidden = true; $("dopo").hidden = false; $("riserva").hidden = recupera;
});
$("salva").addEventListener("click", async () => { const r = await api().salva(); if (r.no) dice("dove", r.no, "no"); else if (r.dove) { dice("dove", "Copia salvata in " + r.dove + (r.qui ? ". È ancora su questo PC: portala su una chiavetta o nel tuo Drive." : ""), "si"); $("salva").textContent = "Salvane un'altra"; } });
$("fine").addEventListener("click", () => api().fine());
</script></html>"""


class Comandi:
    """Quello che la finestra puo' chiedere. La password non si scrive da nessuna parte."""

    def __init__(self, copia: Path | None = None) -> None:
        if not copia and mancano() and (CARTELLA / RISERVA).is_file():
            copia = CARTELLA / RISERVA  # ne e' sparita una: si riprende da li'
        self._copia, self._finestra = copia, None

    def stato(self) -> dict:
        return {"recupera": bool(self._copia), "manca": 0 < len(mancano()) < len(FIRME), "chiuse": not mancano() and not aperte(), "cartella": CARTELLA.name}

    def chiudi(self, password: str, di_nuovo: str) -> dict:
        return self._prova(lambda: (password_ok(password, di_nuovo), chiudi(password)))

    def riprendi(self, password: str, _di_nuovo: str = "") -> dict:
        return self._prova(lambda: recupera(self._copia, password), "")

    def salva(self) -> dict:
        import webview

        scelta = self._finestra.create_file_dialog(webview.FileDialog.SAVE, save_filename=RISERVA)
        dove = Path(scelta if isinstance(scelta, str) else scelta[0]) if scelta else None
        if not dove:
            return {}
        return {"dove": str(dove.parent), "qui": dove.drive.lower() == CARTELLA.drive.lower()} | self._prova(lambda: copia_in(dove), "")

    def fine(self) -> None:
        self._finestra.destroy()

    @staticmethod
    def _prova(cosa, resta: str = " Le chiavi sono ancora al loro posto.") -> dict:
        try:
            cosa()
            return {}
        except Cassaforte as exc:
            return {"no": str(exc)}
        except Exception as exc:  # noqa: BLE001 - un disco pieno, la memoria finita: le chiavi in chiaro si tolgono solo alla fine
            return {"no": f"Non ci riesco: {getattr(exc, 'strerror', None) or 'il PC non risponde come deve'}.{resta}"}


def pagina() -> str:
    logo = base64.b64encode((RADICE / "static" / "icons" / "jack-logo.webp").read_bytes()).decode()
    return PAGINA.replace("@LOGO@", "data:image/webp;base64," + logo)


def finestra(copia: Path | None = None) -> int:
    import webview

    comandi = Comandi(copia)
    comandi._finestra = webview.create_window("Le chiavi di Jack", html=pagina(), js_api=comandi, width=500, height=640, resizable=False)
    webview.start(icon=str(RADICE / "static" / "icons" / "jack.ico"))
    return 0


def main(argomenti: list[str]) -> int:
    if argomenti[:1] == ["--stato"]:
        for nome in FIRME:
            print(f"{nome}: {'in chiaro' if (CARTELLA / nome).is_file() else 'chiusa' if c_e(nome) else 'manca'}")
        print("ancora in chiaro:", ", ".join(aperte()) or "niente", "| copia di riserva:", "c'e'" if (CARTELLA / RISERVA).is_file() else "manca")
        return 0
    if argomenti[:1] == ["--recupera"] and len(argomenti) == 2:
        return finestra(Path(argomenti[1]).resolve())
    if argomenti:
        print(__doc__)
        return 1
    return finestra()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
