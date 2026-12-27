"""Le firme degli aggiornamenti di Jack per PC e Mac fatte sul PC di Lorenzo (scripts/firma_aggiornamenti.py, 22/12/2026).
- Quello che firma il programma lo accettano i Jack installati (desktop/jack_windows.py), e solo quello.
- Non firma un pacchetto messo li' a mano, cambiato, di un'altra versione o compilato da un codice che non e' in main.
- Gia' firmato: non scarica i pacchetti e non pubblica niente.
- Il controllo su GitHub usa la stessa chiave pubblica dei Jack installati.
Niente rete, niente chiave vera, niente Jack vero."""
import base64
import hashlib
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

RADICE = pathlib.Path(__file__).resolve().parents[1]
PROVA = pathlib.Path(tempfile.mkdtemp(prefix="jack_firme_prova_"))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", SECRET_KEY="t", JACK_PC_DATI=str(PROVA / "pc"), JACK_INDIRIZZO="http://127.0.0.1:9")
sys.path[:0] = [str(RADICE), str(RADICE / "scripts"), str(RADICE / "desktop")]
import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import firma_aggiornamenti as fa
import jack_windows as jw

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


BUONA, VECCHIA, ESTRANEA = "a1" * 20, "b2" * 20, "c3" * 20  # le prime due sono in main


def programma(versione: str) -> bytes:
    """Un Jack.exe finto, coi file in fondo come li mette PyInstaller."""
    corpo, indice = b"", b""
    for nome, dati, zippa in (("altro.txt", b"non sono la versione", False), ("versione.txt", versione.encode(), True)):
        pezzo, scritto = zlib.compress(dati) if zippa else dati, nome.encode() + b"\0"
        passo = 18 + len(scritto)
        indice += struct.pack("!IIIIBc", passo, len(corpo), len(pezzo), len(dati), int(zippa), b"b") + scritto
        corpo += pezzo
    coda = struct.pack("!8sIIII64s", b"MEI\014\013\012\013\016", len(corpo) + len(indice) + 88, len(corpo), len(indice), 312, b"python312.dll")
    return b"MZ" + bytes(5_000_000) + corpo + indice + coda


def applicazione(versione: str) -> bytes:
    """Un Jack.app finto nel suo zip: com'e' fatto quello vero, col collegamento e i file di servizio del Mac."""
    file = PROVA / "app.zip"
    with zipfile.ZipFile(file, "w") as z:
        z.writestr("Jack.app/Contents/Frameworks/versione.txt", "../Resources/versione.txt")
        z.writestr("__MACOSX/Jack.app/Contents/Resources/versione.txt", ESTRANEA)
        z.writestr("Jack.app/Contents/Resources/versione.txt", versione)
    return file.read_bytes()


def pubblicato(nome: str, dati: bytes, chi: str = "github-actions[bot]", impronta: str = "") -> dict:
    rete["https://finto/" + nome] = dati
    return {"name": nome, "size": len(dati), "uploader": {"login": chi}, "browser_download_url": "https://finto/" + nome,
            "digest": "sha256:" + (impronta or hashlib.sha256(dati).hexdigest())}


def appimage(versione: str, prima: bytes = b"") -> bytes:
    """Un Jack per Linux finto: un file grosso con la versione scritta in fondo."""
    return b"\x7fELF" + prima + bytes(20_000_000) + (f"JACK-VERSIONE:{versione}\n".encode() if versione else b"")


def linux_pubblicati(versione: str = BUONA, firmati: bool = True) -> list[dict]:
    """I due pacchetti per Linux; di solito gia' firmati, che agli altri controlli non interessano."""
    fuori = []
    for nome, prima in (("Jack-Linux.AppImage", b""), ("Jack-Linux-ARM.AppImage", b"ARM")):
        dati = appimage(versione, prima)
        fuori += [pubblicato(nome, dati), pubblicato(f"versione-{nome}.txt", BUONA.encode())]
        if firmati:
            firma = chiave.sign(f"jack-aggiornamento|{BUONA}|{hashlib.sha256(dati).hexdigest()}".encode())
            fuori.append(pubblicato(nome + ".firma", base64.b64encode(firma)))
    return fuori


def giro(windows: list[dict], mac: list[dict], linux: list[dict] | None = None) -> tuple[int, list[str]]:
    """Lancia il programma con questi pacchetti pubblicati. Ritorna l'esito e cosa ha scaricato."""
    api = f"https://api.github.com/repos/{fa.DEPOSITO}/releases/tags/"
    rete[api + "jack-windows"] = json.dumps({"assets": windows}).encode()
    rete[api + "jack-mac"] = json.dumps({"assets": mac}).encode()
    rete[api + "jack-linux"] = json.dumps({"assets": linux_pubblicati() if linux is None else linux}).encode()
    spinti.clear()
    scaricati.clear()
    return fa.main(), [x.removeprefix("https://finto/") for x in scaricati if "finto" in x]


rete, scaricati, spinti, in_arrivo = {}, [], {}, set()
chiave = Ed25519PrivateKey.generate()
pem = chiave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
fa.apri = lambda nome: {"jack-aggiornamenti-firma.pem": pem}[nome]  # la cassaforte vera (scripts/cassaforte.py) ha la sua prova
pubblica = base64.b64encode(chiave.public_key().public_bytes_raw()).decode()
vera_dei_pc = fa.chiave_dei_pc()


def scarica(indirizzo: str) -> bytes:
    scaricati.append(indirizzo)
    if indirizzo in in_arrivo:
        raise httpx.HTTPStatusError("404", request=httpx.Request("GET", indirizzo), response=httpx.Response(404))
    return rete[indirizzo]


def git(*argomenti: str, **_ambiente: str) -> str:
    if argomenti[0] == "merge-base" and argomenti[2] == ESTRANEA:
        raise subprocess.CalledProcessError(1, "git")
    return ""


def spingi(ramo, files, _testo, _cartella) -> str:
    spinti.update({"ramo": ramo, **{n: f.read_bytes() for n, f in files.items()}})
    return "123456789abc"


fa.scarica, fa.git, fa.spingi, fa.chiave_dei_pc = scarica, git, spingi, lambda: pubblica
fa.coda = lambda scheda: rete[scheda["browser_download_url"]][-200:]
jw.CHIAVE_AGGIORNAMENTI = pubblica
exe, apple, intel = programma(BUONA), applicazione(BUONA), applicazione(BUONA)


def accetta(nome: str, dati: bytes, versione: str = BUONA) -> bool:
    """Un Jack installato installerebbe questo pacchetto con la firma appena pubblicata?"""
    file = PROVA / nome
    file.write_bytes(dati)
    return jw.firma_buona(file, versione, "", base64.b64decode(spinti[nome + ".firma"]))


def mac_pubblicati(versione: str = BUONA) -> list[dict]:
    return [pubblicato("Jack-Mac-Apple.zip", apple), pubblicato("Jack-Mac-Intel.zip", intel),
            pubblicato("versione-Apple.txt", versione.encode()), pubblicato("versione-Intel.txt", versione.encode())]


# ------------------------------------------------------------------ tutto a posto
esito, _ = giro([pubblicato("Jack.exe", exe)], mac_pubblicati())
ver(esito == 0 and spinti.get("ramo") == "aggiornamenti-firmati" and set(spinti) == {
    "ramo", fa.FLUSSO, "Jack.exe.firma", "versione.txt", "Jack-Mac-Apple.zip.firma", "versione-Apple.txt",
    "Jack-Mac-Intel.zip.firma", "versione-Intel.txt"}, "tre pacchetti senza firma: tre firme, ognuna con la sua versione", set(spinti))
ver(all(accetta(n, d) for n, d in (("Jack.exe", exe), ("Jack-Mac-Apple.zip", apple), ("Jack-Mac-Intel.zip", intel))),
    "i Jack installati accettano le firme")
ver(not accetta("Jack.exe", exe + b"x") and not accetta("Jack.exe", exe, VECCHIA),
    "...ma non un pacchetto cambiato, e nemmeno con un'altra versione")
ver(spinti["versione.txt"] == BUONA.encode(), "la versione per Windows e' quella scritta dentro Jack.exe")
ver(chiave.private_bytes_raw() not in b"".join(v for v in spinti.values() if isinstance(v, bytes))
    and not any(b"PRIVATE" in v for v in spinti.values() if isinstance(v, bytes)), "su GitHub la chiave non ci va mai")

# ------------------------------------------------------------------ gia' firmati
firme = {n: v for n, v in spinti.items() if n.endswith(".firma")}
tutti_mac = mac_pubblicati() + [pubblicato(n, v) for n, v in firme.items() if "Mac" in n]
windows = [pubblicato("Jack.exe", exe), pubblicato("Jack.exe.firma", firme["Jack.exe.firma"]), pubblicato("versione.txt", BUONA.encode())]
esito, presi = giro(windows, tutti_mac)
ver(esito == 0 and not spinti and not any(x.endswith((".exe", ".zip")) for x in presi),
    "gia' firmati: niente da pubblicare, e i pacchetti non si scaricano nemmeno", presi)
nuovo = programma(VECCHIA)
esito, _ = giro([pubblicato("Jack.exe", nuovo), pubblicato("Jack.exe.firma", firme["Jack.exe.firma"])], tutti_mac)
ver(esito == 0 and set(spinti) == {"ramo", fa.FLUSSO, "Jack.exe.firma", "versione.txt"} and accetta("Jack.exe", nuovo, VECCHIA),
    "un Jack.exe nuovo accanto alla firma di quello di prima: si firma lui, e solo lui", set(spinti))

# ------------------------------------------------------------------ quello che non si firma (e gli altri vanno avanti)
for perche, w, m, manca in (
        ("messo li' a mano, non dalle macchine di GitHub", [pubblicato("Jack.exe", exe, chi="qualcuno")], mac_pubblicati(), "Jack.exe"),
        ("diverso da quello pubblicato", [pubblicato("Jack.exe", exe, impronta="0" * 64)], mac_pubblicati(), "Jack.exe"),
        ("compilato da un codice che non e' in main", [pubblicato("Jack.exe", programma(ESTRANEA))], mac_pubblicati(), "Jack.exe"),
        ("senza versione dentro", [pubblicato("Jack.exe", b"MZ" + bytes(5_000_100))], mac_pubblicati(), "Jack.exe"),
        ("non e' un programma", [pubblicato("Jack.exe", b"<html>")], mac_pubblicati(), "Jack.exe"),
        ("non pubblicato", [], mac_pubblicati(), "Jack.exe")):
    esito, _ = giro(w, m)
    ver(esito == 1 and manca + ".firma" not in spinti and "versione.txt" not in spinti and "Jack-Mac-Apple.zip.firma" in spinti,
        f"{perche}: niente firma, gli altri si'", esito, set(spinti))
esito, _ = giro([pubblicato("Jack.exe", exe)], mac_pubblicati(VECCHIA))
ver(esito == 1 and set(spinti) == {"ramo", fa.FLUSSO, "Jack.exe.firma", "versione.txt"},
    "Mac: la versione scritta accanto non e' quella del pacchetto (GitHub sta pubblicando): si aspetta", set(spinti))
# ------------------------------------------------------------------ la versione accanto rimasta indietro (27/12/2026)
tutti_mac = mac_pubblicati() + [pubblicato(n, v) for n, v in firme.items() if "Mac" in n]  # la scena qui sopra li aveva cambiati
for quando, dentro, si_firma, cosa in (("2026-01-01T00:00:00Z", BUONA, True, "fermo da tempo: si firma con la versione vera"),
                                       ("2099-01-01T00:00:00Z", BUONA, False, "appena arrivato: si aspetta"),
                                       ("", BUONA, False, "non si sa da quando: si aspetta"),
                                       ("2026-01-01T00:00:00Z", ESTRANEA, False, "fermo, ma compilato da un codice che non e' in main: mai")):
    accanto = programma(dentro)
    esito, _ = giro([{**pubblicato("Jack.exe", accanto), "updated_at": quando}, pubblicato("Jack.exe.firma", firme["Jack.exe.firma"]),
                     pubblicato("versione.txt", VECCHIA.encode())], tutti_mac)
    ver((esito == 0 and spinti.get("versione.txt") == dentro.encode() and accetta("Jack.exe", accanto, dentro)) if si_firma else
        (esito == 1 and not spinti), f"accanto a Jack.exe la versione di prima, {cosa}", esito, set(spinti))
vero_git = fa.git
fa.git = lambda *a, **k: (_ for _ in ()).throw(subprocess.CalledProcessError(1, "git")) if a[0] == "merge-base" and a[2] == VECCHIA else vero_git(*a, **k)
esito, _ = giro([{**pubblicato("Jack.exe", exe), "updated_at": "2026-01-01T00:00:00Z"}, pubblicato("versione.txt", VECCHIA.encode())], tutti_mac)
ver(esito == 1 and not spinti, "la versione scritta accanto e' piu' nuova di quella dentro: non si torna indietro", esito, set(spinti))
fa.git = vero_git

nuovo = pubblicato("Jack.exe", exe)
in_arrivo.add(nuovo["browser_download_url"])
esito, _ = giro([nuovo], mac_pubblicati())
in_arrivo.clear()
ver(esito == 1 and "Jack.exe.firma" not in spinti and "Jack-Mac-Apple.zip.firma" in spinti, "GitHub sta ancora caricando Jack.exe (404): gli altri si firmano lo stesso", esito, set(spinti))
# ------------------------------------------------------------------ Linux: file da quasi 200 MB, si firmano senza prenderli
tutti = ([pubblicato("Jack.exe", exe), pubblicato("Jack.exe.firma", firme["Jack.exe.firma"]), pubblicato("versione.txt", BUONA.encode())],
         mac_pubblicati() + [pubblicato(n, v) for n, v in firme.items() if "Mac" in n])
esito, presi = giro(*tutti, linux_pubblicati(firmati=False))
ver(esito == 0 and set(spinti) == {"ramo", fa.FLUSSO, "Jack-Linux.AppImage.firma", "versione-Jack-Linux.AppImage.txt", "Jack-Linux-ARM.AppImage.firma",
                                   "versione-Jack-Linux-ARM.AppImage.txt"} and not any(x.endswith(".AppImage") for x in presi),
    "i due pacchetti per Linux: due firme, senza scaricarli", esito, set(spinti), presi)
ver(accetta("Jack-Linux.AppImage", appimage(BUONA)) and accetta("Jack-Linux-ARM.AppImage", appimage(BUONA, b"ARM"))
    and not accetta("Jack-Linux.AppImage", appimage(BUONA, b"ARM")) and not accetta("Jack-Linux.AppImage", appimage(BUONA), VECCHIA),
    "i Jack su Linux le accettano, ognuno la sua")
for perche, linux in (("senza la versione in fondo", linux_pubblicati("", False)), ("compilato da un codice che non e' in main", linux_pubblicati(ESTRANEA, False)),
                      ("con un'altra versione scritta accanto", linux_pubblicati(VECCHIA, False)), ("mai pubblicato", [])):
    esito, _ = giro(*tutti, linux)
    ver(esito == 1 and not spinti, f"Linux, {perche}: niente firma", esito, set(spinti))
sys.argv.append("--prova")
esito, _ = giro([pubblicato("Jack.exe", exe)], mac_pubblicati())
sys.argv.remove("--prova")
ver(esito == 0 and not spinti, "--prova firma e controlla, ma non pubblica")
fa.chiave_dei_pc = lambda: vera_dei_pc
try:
    giro([pubblicato("Jack.exe", exe)], mac_pubblicati())
    fermato = False
except SystemExit:
    fermato = True
ver(fermato and not spinti, "con una chiave che i Jack installati non conoscono si ferma subito")

# ------------------------------------------------------------------ il controllo su GitHub e le build
flussi = RADICE / ".github" / "workflows"
controllo = (RADICE / fa.FLUSSO).read_text(encoding="utf-8")
der = base64.b64encode(bytes.fromhex("302a300506032b6570032100") + base64.b64decode(vera_dei_pc)).decode()
ver(f"'{der}'" in controllo and f"branches: [{fa.RAMO}]" in controllo, "GitHub controlla con la chiave pubblica dei Jack installati")
ver(all(f"controlla {r} {n} {v}" in controllo for r, n, v in fa.PACCHETTI), "...tutti i pacchetti")
ver(controllo.index("openssl pkeyutl -verify") < controllo.index("gh release upload")
    and controllo.index("upload jack-windows Jack.exe.firma") < controllo.index("upload jack-windows versione.txt"),
    "prima il controllo, poi le firme, e per ultima la versione che fa aggiornare i PC")
mac = (flussi / "build-mac.yml").read_text(encoding="utf-8")
ver('gh release delete-asset jack-mac "$FIRMA"' in mac and mac.index('delete-asset jack-mac "$FIRMA"') < mac.index("scripts/pubblica_rilascio.sh jack-mac"),
    "un pacchetto nuovo per Mac toglie la firma di quello di prima")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
