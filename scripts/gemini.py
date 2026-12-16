"""Chiedi a Gemini: secondo parere di Google su codice, interfaccia (screenshot) e testi legali.

Uso:
    python scripts/gemini.py "domanda" [file ...]
    python scripts/gemini.py --modello gemini-3.1-pro-preview "domanda" static/style.css foto.png

I file di testo vengono allegati col loro nome; le immagini (.png .jpg .webp) come foto da guardare.
La chiave e' GEMINI_API_KEY o GOOGLE_API_KEY nel file .env (aistudio.google.com, gratis).
Non allega mai .env ne' file di chiavi. Prova i modelli dal piu' bravo al piu' veloce: se uno e'
esaurito per oggi (piano gratuito) passa al successivo.
"""
from __future__ import annotations

import base64
import mimetypes
import os
import pathlib
import sys
import time

import httpx

RADICE = pathlib.Path(__file__).resolve().parent.parent
MODELLI = ["gemini-pro-latest", "gemini-3.1-pro-preview", "gemini-2.5-pro", "gemini-3.8-flash", "gemini-flash-latest"]
IMMAGINI = {".png", ".jpg", ".jpeg", ".webp"}
VIETATI = {".env", ".pem", ".key"}
ISTRUZIONI = (
    "Sei Gemini e lavori in coppia con Claude (un altro assistente di programmazione) su Jack, un'app di "
    "chat AI italiana (FastAPI + JavaScript senza framework). Claude ti chiede un secondo parere: rispondi "
    "in italiano, concreto e diretto, con proposte precise (file, righe, codice da cambiare) in ordine di "
    "importanza. Se qualcosa ti sembra gia' fatto bene dillo in una riga; se non sei sicuro dillo."
)


def chiave() -> str:
    for nome in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(nome):
            return os.environ[nome]
    env = RADICE / ".env"
    if env.exists():
        for riga in env.read_text(encoding="utf-8", errors="ignore").splitlines():
            nome, _, valore = riga.partition("=")
            if nome.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and valore.strip():
                return valore.strip().strip('"').strip("'")
    sys.exit("Manca la chiave: metti GEMINI_API_KEY (o GOOGLE_API_KEY) nel file .env.")


def parti(domanda: str, file: list[str]) -> list[dict]:
    pezzi: list[dict] = []
    for f in file:
        p = pathlib.Path(f)
        if p.name.lower() in VIETATI or p.suffix.lower() in VIETATI or p.name.lower().startswith(".env"):
            sys.exit(f"Non mando {p.name} a Gemini: contiene segreti.")
        if p.suffix.lower() in IMMAGINI:
            tipo = mimetypes.guess_type(p.name)[0] or "image/png"
            pezzi.append({"text": f"Immagine: {p.name}"})
            pezzi.append({"inline_data": {"mime_type": tipo, "data": base64.b64encode(p.read_bytes()).decode()}})
        else:
            pezzi.append({"text": f"--- File: {f} ---\n{p.read_text(encoding='utf-8', errors='replace')}"})
    pezzi.append({"text": domanda})
    return pezzi


def chiedi(domanda: str, file: list[str], modelli: list[str]) -> tuple[str, str]:
    corpo = {"system_instruction": {"parts": [{"text": ISTRUZIONI}]},
             "contents": [{"role": "user", "parts": parti(domanda, file)}]}
    ultimo = ""
    for modello in modelli:
        for tentativo in range(2):
            try:
                r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{modello}:generateContent",
                               headers={"x-goog-api-key": chiave()}, json=corpo, timeout=300)
            except httpx.HTTPError as exc:
                ultimo = f"{modello}: rete ({exc})"
                continue
            if r.status_code == 200:
                dati = r.json()
                testo = "".join(p.get("text", "") for c in dati.get("candidates", [])[:1]
                                for p in c.get("content", {}).get("parts", []))
                if testo.strip():
                    return modello, testo
                ultimo = f"{modello}: risposta vuota"
                break
            ultimo = f"{modello}: {r.status_code} {r.text[:200]}"
            if r.status_code in (500, 503) and tentativo == 0:
                time.sleep(4)
                continue
            break  # 429 (esaurito oggi), 404 (non disponibile): si passa al prossimo modello
    sys.exit("Gemini non ha risposto. Ultimo errore: " + ultimo)


def main() -> None:
    argomenti = sys.argv[1:]
    modelli = MODELLI
    if argomenti[:1] == ["--modello"] and len(argomenti) > 1:
        modelli = [argomenti[1]]
        argomenti = argomenti[2:]
    if not argomenti:
        sys.exit(__doc__)
    modello, testo = chiedi(argomenti[0], argomenti[1:], modelli)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"[{modello}]\n{testo}")


if __name__ == "__main__":
    main()
