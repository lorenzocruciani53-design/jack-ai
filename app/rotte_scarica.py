"""Scarica Jack (app native) e versioni dell'app e del sito."""
from __future__ import annotations

import hashlib
import html
import httpx
import re
import time
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from . import argini, play_store, sito_chiuso
from .web_comune import STATIC

router = APIRouter()


def interruttori() -> dict[str, bool]:
    """Cosa e' acceso adesso su questo server. Le pagine del sito promettono solo cose accese: una frase tra
    <!--SE:nome--> e <!--/SE:nome--> resta solo se «nome» e' acceso, una tra <!--NO:nome--> e <!--/NO:nome--> solo se e'
    spento. Quando si accende qualcosa (una chiave su Render) i testi giusti tornano da soli."""
    from . import accesso_esterno, config, connettori, gratis, media, notifiche_app, pagamenti, piani, posti
    return {
        "top": piani.foto_qualita_attive(),  # le foto col modello migliore
        "profondo": piani.ragionamento_profondo_attivo(),  # il ragionamento profondo (e le risposte piu' brave) da Plus
        # Si compra davvero: Stripe acceso, chi vende scritto per intero, e non con la chiave di prova.
        "vendita": pagamenti.attivi() and pagamenti.venditore_pronto() and not pagamenti._solo_prove_per(""),
        "google": accesso_esterno.attivo("google"),  # «Entra con Google»
        "apple": accesso_esterno.attivo("apple"),
        "posta": connettori.attivo("gmail") or connettori.attivo("outlook"),  # mail e calendario si collegano
        "supporto": "@" in config.SUPPORTO_EMAIL,  # c'e' un indirizzo a cui scrivere
        "archivio": media.archivio_attivo(),  # i file grandi e lo spazio di ogni piano: senza, 20 MB a file per tutti
        "gradini": gratis.acceso(),  # il Gratis a gradini: settimana e 6 ore al posto dei messaggi del giorno
        "posti": posti.accesi(),  # la lista d'attesa quando i posti gratis sono finiti
        "chiamata": notifiche_app.disponibile(),  # «Jack ti chiama» squilla davvero (app Android)
    }


_SE = re.compile(r"<!--(SE|NO):(\w+)-->(.*?)<!--/\1:\2-->", re.S)


def _solo_cose_vere(testo: str, accesi: dict[str, bool]) -> str:
    """Tiene le frasi vere adesso e toglie le altre (vedi interruttori). Una frase puo' stare dentro un'altra."""
    def scegli(m: re.Match) -> str:
        resta = accesi.get(m[2], False) == (m[1] == "SE")
        return _SE.sub(scegli, m[3]) if resta else ""
    return _SE.sub(scegli, testo)


def _scrivici(acceso: bool) -> str:
    from .config import SUPPORTO_EMAIL
    email = html.escape(SUPPORTO_EMAIL.strip(), quote=True)
    return f'<a href="mailto:{email}" title="{email}">Scrivici</a>' if acceso else ""


def _pagina_sito(nome: str, **altri: bool) -> HTMLResponse:
    """Una pagina pubblica, col piè di pagina che dice chi gestisce Jack (nome, sede, P.IVA: dalle impostazioni)."""
    from .config import SITE_URL, SITO_SOCIAL
    from .rotte_legale import riga_titolare
    testo = (STATIC / nome).read_text(encoding="utf-8")
    # L'immagine dell'anteprima (WhatsApp, Telegram, social) vuole l'indirizzo intero del sito.
    if SITO_SOCIAL and nome != "scarica.html":  # chi condivide il link vede l'indirizzo pulito, quello dei profili social
        testo = testo.replace('og:url" content="{{SITO}}', f'og:url" content="{SITO_SOCIAL}')
    testo = testo.replace("{{SITO}}", SITE_URL.rstrip("/"))
    accesi = {**interruttori(), **altri}
    testo = testo.replace("<!--TOP-->", "<!--SE:top-->").replace("<!--/TOP-->", "<!--/SE:top-->")  # il nome di prima
    testo = _solo_cose_vere(testo, accesi)
    testo = testo.replace("<!--SCRIVICI--><!--/SCRIVICI-->", _scrivici(accesi["supporto"]))
    testo = re.sub(r"<!--DATI_TITOLARE-->.*?<!--/DATI_TITOLARE-->", lambda _: riga_titolare(), testo, flags=re.S)
    if not sito_chiuso.aperto() and nome != "scarica.html":
        testo = sito_chiuso.chiudi(testo)
    return HTMLResponse(testo, headers={"Cache-Control": "public, max-age=600"})


# Le app da scaricare le compila GitHub (vedi .github/workflows): qui solo un indirizzo stabile.
_RILASCI = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download"
_APP_SCARICABILI = {
    "windows": f"{_RILASCI}/jack-windows/Jack.exe",
    "android": f"{_RILASCI}/jack-android/Jack.apk",
    # Due Mac: quelli con chip Apple (dal 2020) e quelli con Intel.
    "mac": f"{_RILASCI}/jack-mac/Jack-Mac-Apple.zip",
    "mac-intel": f"{_RILASCI}/jack-mac/Jack-Mac-Intel.zip",
    # Linux: un file solo per i PC, uno per quelli con processore ARM (Raspberry Pi).
    "linux": f"{_RILASCI}/jack-linux/Jack-Linux.AppImage",
    "linux-arm": f"{_RILASCI}/jack-linux/Jack-Linux-ARM.AppImage",
}


_LINUX: dict = {"c_e": True, "quando": 0.0}


def _linux_pubblicato() -> bool:
    """Il programma per Linux arriva su GitHub un quarto d'ora dopo la pagina che lo offre, e solo se passa le sue prove: finche' non c'e' si spiega come
    installare Jack dal browser, invece di mandare su una pagina d'errore. Trovato una volta, non si chiede piu'."""
    if _LINUX["quando"] and (_LINUX["c_e"] or time.time() - _LINUX["quando"] < 120):
        return _LINUX["c_e"]
    try:
        _LINUX.update(c_e=httpx.head(_APP_SCARICABILI["linux"], timeout=3).status_code != 404, quando=time.time())
    except httpx.HTTPError:  # GitHub non risponde adesso: si offre lo stesso, e si richiede alla prossima
        _LINUX.update(c_e=True, quando=0.0)
    return _LINUX["c_e"]


@router.get("/scarica", response_class=HTMLResponse)
def pagina_scarica():
    """Pagina pubblica «Scarica l'app»: riconosce il dispositivo e spiega come avere Jack come app. Finche' Jack non e' aperto
    (sito_chiuso.py) la vede solo chi e' gia' dentro; gli altri tornano al sito."""
    if not sito_chiuso.aperto():
        from .rotte_accesso import _dentro
        if not _dentro():
            return RedirectResponse("/scopri", status_code=302, headers={"Cache-Control": "no-store"})
        pagina = _pagina_sito("scarica.html", linux=_linux_pubblicato())
        pagina.headers["Cache-Control"] = "private, no-store"  # e' solo per chi e' dentro
        return pagina
    return _pagina_sito("scarica.html", linux=_linux_pubblicato())


@router.get("/scopri", response_class=HTMLResponse)
def pagina_sito():
    """Pagina pubblica che presenta Jack (in prova qui; poi andra' su «/» al posto del solo login)."""
    if play_store.qui():  # dall'app del Play Store niente prezzi (play_store.py)
        return RedirectResponse("/", status_code=302, headers={"Cache-Control": "no-store"})
    return _pagina_sito("sito.html")


# Le pagine /scopri/<nome> (static/sito-<nome>.html). Le stesse sono in /sitemap.xml (app/main.py).
PAGINE_SITO = ("funzioni", "team", "piani", "sicurezza", "aiuto", "novita", "artigiani", "professionisti", "studenti", "attivita")


@router.get("/scopri/{pagina}", response_class=HTMLResponse)
def pagina_sito_interna(pagina: str):
    """Le pagine del sito con i dettagli: funzioni, Jack Team, piani, sicurezza, aiuto, novita' e le pagine per mestiere."""
    if pagina not in PAGINE_SITO:
        raise HTTPException(404)
    if play_store.qui() and pagina != "aiuto":  # l'assistenza serve anche a chi non riesce a entrare
        return RedirectResponse("/", status_code=302, headers={"Cache-Control": "no-store"})
    return _pagina_sito(f"sito-{pagina}.html")


_NOMI_FILE = {"windows": "Jack.exe", "android": "Jack.apk", "mac": "Jack-Mac-Apple.zip", "mac-intel": "Jack-Mac-Intel.zip"}
# Jack per Linux qui non c'e': pesa sei volte tanto e si prende direttamente da GitHub (/scarica/linux).


@router.get("/scarica/{sistema}/file")
async def scarica_app_file(sistema: str):
    """Lo stesso file, passato da qui: GitHub non lascia leggere i suoi file a un'altra pagina, e la pagina
    «Scarica» deve poterlo leggere per mostrare l'orbita con la percentuale mentre arriva. Ma pesa 30 MB, e il traffico di Jack
    e' contato: dopo i primi della giornata si dice di no, e la pagina lo prende direttamente da GitHub."""
    indirizzo = _APP_SCARICABILI.get(sistema)
    if not indirizzo or sistema not in _NOMI_FILE:
        raise HTTPException(404)
    chi = argini.CHI.get()
    if argini.INSTALLATORI.pieno(chi, 30 * 2**20):
        raise HTTPException(503)
    client = httpx.AsyncClient(timeout=httpx.Timeout(30, read=60), follow_redirects=True)
    try:
        r = await client.send(client.build_request("GET", indirizzo), stream=True)
    except httpx.HTTPError:
        await client.aclose()
        raise HTTPException(502)
    if r.status_code != 200:
        await r.aclose(); await client.aclose()
        raise HTTPException(502)

    async def pezzi():
        try:
            async for pezzo in r.aiter_bytes(256 * 1024):
                yield pezzo
        finally:
            await r.aclose(); await client.aclose()

    intestazioni = {"Content-Disposition": f'attachment; filename="{_NOMI_FILE[sistema]}"', "Cache-Control": "no-store"}
    argini.INSTALLATORI.somma(30 * 2**20, chi)
    if r.headers.get("content-length"):
        intestazioni["Content-Length"] = r.headers["content-length"]
    return StreamingResponse(pezzi(), media_type="application/octet-stream", headers=intestazioni)


@router.get("/scarica/{sistema}")
def scarica_app(sistema: str):
    indirizzo = _APP_SCARICABILI.get(sistema)
    if not indirizzo or sistema.startswith("linux") and not _linux_pubblicato():
        return RedirectResponse("/scarica", status_code=302)
    return RedirectResponse(indirizzo, status_code=302)


_ICONE_ANDROID: tuple[float, str] | None = None


def _versione_icone_android() -> str:
    """La stessa impronta che mobile/prepara_android.py mette dentro l'APK: se quella dell'app sul
    telefono e' diversa, il logo sulla schermata Home e' vecchio e c'e' un'app nuova da installare."""
    global _ICONE_ANDROID
    file = sorted((STATIC / "icons" / "app").glob("*-512.png"))
    ultima = max((f.stat().st_mtime for f in file), default=0.0)
    if _ICONE_ANDROID is None or _ICONE_ANDROID[0] != ultima:
        impronta = hashlib.sha256()
        for f in file:
            impronta.update(f.read_bytes())
        _ICONE_ANDROID = (ultima, impronta.hexdigest()[:8])
    return _ICONE_ANDROID[1]


# L'app Android pubblicata adesso (la scrive la CI accanto all'APK): con quale commit e' compilata e se
# ha la firma fissa di Jack (allora si aggiorna sopra quella di prima, senza disinstallare).
_ANDROID_PUBBLICATA: dict = {"quando": 0.0, "dati": {}}


async def _android_pubblicata() -> dict:
    if time.time() - _ANDROID_PUBBLICATA["quando"] < 600:
        return _ANDROID_PUBBLICATA["dati"]
    _ANDROID_PUBBLICATA["quando"] = time.time()
    try:
        async with httpx.AsyncClient(timeout=6, follow_redirects=True) as client:
            r = await client.get(f"{_RILASCI}/jack-android/versione-android.json")
        dati = r.json() if r.status_code == 200 else {}
        if isinstance(dati, dict) and re.fullmatch(r"[0-9a-f]{7,40}", str(dati.get("versione", ""))):
            _ANDROID_PUBBLICATA["dati"] = {"versione": dati["versione"], "firma": str(dati.get("firma") or "")[:10]}
    except (httpx.HTTPError, ValueError):
        _ANDROID_PUBBLICATA["quando"] = time.time() - 480  # rete giu': si riprova fra un paio di minuti
    return _ANDROID_PUBBLICATA["dati"]


@router.get("/api/versione-app")
async def versione_app():
    """Per l'avviso «c'e' l'app nuova» (static/app-nuova.js): pubblico, non dice niente di nessuno."""
    pubblicata = await _android_pubblicata()
    return JSONResponse({"android": _versione_icone_android(), "android_versione": pubblicata.get("versione", ""),
                         "android_firma": pubblicata.get("firma", ""), "scarica_android": _APP_SCARICABILI["android"],
                         "scarica_windows": _APP_SCARICABILI["windows"], "scarica_mac": "/scarica/mac"},
                        headers={"Cache-Control": "public, max-age=600"})


_VERSIONE_SITO: list[str] = []


def versione_sito() -> str:
    """Cambia quando cambia qualcosa che si vede (pagine, script, stili): le pagine aperte da tempo (l'app
    sul telefono resta aperta per giorni) se ne accorgono e si ricaricano da sole al momento giusto."""
    if not _VERSIONE_SITO:
        impronta = hashlib.sha1()
        for f in sorted(STATIC.rglob("*")):
            if f.is_file() and f.suffix in (".js", ".css", ".html", ".svg", ".png", ".webp", ".json"):
                impronta.update(f.relative_to(STATIC).as_posix().encode() + b"\0" + f.read_bytes())
        _VERSIONE_SITO.append(impronta.hexdigest()[:12])
    return _VERSIONE_SITO[0]


@router.get("/api/versione-sito")
def api_versione_sito():
    return JSONResponse({"v": versione_sito()}, headers={"Cache-Control": "no-store"})
