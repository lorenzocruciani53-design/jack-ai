"""Mette online la copia del sito dei profili social (copia_social.py) su Firebase Hosting, senza programmi da installare.

    python scripts/sito/pubblica_social.py CARTELLA CHIAVE.json     # la chiave del progetto sta solo sul PC di Lorenzo, mai qui
"""
import concurrent.futures as cf
import gzip
import hashlib
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt

SITO, API = "sites/jackspace-app", "https://firebasehosting.googleapis.com/v1beta1/"
INTESTAZIONI = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "strict-origin-when-cross-origin"}


def chiama(url: str, dati: bytes | None, metodo: str = "POST", **altre: str) -> dict:
    r = urllib.request.Request(url, data=dati, method=metodo, headers={k.replace("_", "-"): v for k, v in altre.items()})
    try:
        with urllib.request.urlopen(r, timeout=60) as risposta:
            return json.loads(risposta.read() or b"{}")
    except urllib.error.HTTPError as errore:
        raise SystemExit(f"Google risponde {errore.code}: {errore.read().decode('utf-8', 'replace')[:600]}") from None


def entra(chiave: dict) -> str:
    ora = int(time.time())
    firmato = jwt.encode({"iss": chiave["client_email"], "scope": "https://www.googleapis.com/auth/firebase.hosting", "aud": "https://oauth2.googleapis.com/token",
                          "iat": ora, "exp": ora + 900}, chiave["private_key"], algorithm="RS256")
    corpo = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": firmato}).encode()
    return chiama("https://oauth2.googleapis.com/token", corpo, Content_Type="application/x-www-form-urlencoded")["access_token"]


def main() -> None:
    pubblica = pathlib.Path(sys.argv[1]) / "public"
    assert (pubblica / "index.html").is_file(), "prima copia_social.py"
    permesso = "Bearer " + entra(json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")))

    def api(dove: str, dati: dict, metodo: str = "POST") -> dict:
        return chiama(API + dove, json.dumps(dati).encode(), metodo, Authorization=permesso, Content_Type="application/json")

    pezzi, elenco = {}, {}
    for f in sorted(p for p in pubblica.rglob("*") if p.is_file()):
        dati = gzip.compress(f.read_bytes(), 9, mtime=0)
        impronta = hashlib.sha256(dati).hexdigest()
        pezzi[impronta] = dati
        elenco["/" + f.relative_to(pubblica).as_posix()] = impronta
    versione = api(SITO + "/versions", {"config": {"cleanUrls": True, "trailingSlashBehavior": "REMOVE", "headers": [
        {"glob": "**", "headers": INTESTAZIONI}, {"glob": "/static/**", "headers": {"Cache-Control": "public, max-age=3600"}}]}})["name"]
    r = api(versione + ":populateFiles", {"files": elenco})
    mancano = r.get("uploadRequiredHashes", [])
    with cf.ThreadPoolExecutor(8) as insieme:
        list(insieme.map(lambda h: chiama(f"{r['uploadUrl']}/{h}", pezzi[h], Authorization=permesso, Content_Type="application/octet-stream"), mancano))
    api(versione + "?updateMask=status", {"status": "FINALIZED"}, "PATCH")
    api(f"{SITO}/releases?versionName={versione}", {})
    print(f"online: {len(elenco)} file, {len(mancano)} caricati adesso")


if __name__ == "__main__":
    main()
