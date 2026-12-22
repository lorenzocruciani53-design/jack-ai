"""Traduce static/lingue/_frasi.json (vedi scripts/estrai_frasi.py) in tutte le lingue di Jack, con Gemini Flash-Lite
gratuito (un modello che Jack non usa per rispondere: non consuma la quota degli utenti). Scrive
static/lingue/<codice>.js, che l'app carica al posto dell'italiano (vedi static/lingua.js).

Traduce solo le frasi che mancano: dopo aver cambiato testi nell'app basta rilanciare estrai_frasi.py e questo.
Gira una volta sola, non mentre l'app e' accesa: le traduzioni sono file fissi e non costano niente agli utenti.

Uso:  python scripts/traduci_lingue.py            (tutte le lingue)
      python scripts/traduci_lingue.py en fr      (solo alcune)
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import time
import unicodedata

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from gemini import chiave  # noqa: E402

RADICE = pathlib.Path(__file__).resolve().parent.parent
CARTELLA = RADICE / "static" / "lingue"
MODELLI = ["gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite"]
BLOCCO = 18000  # caratteri per richiesta
BLOCCO_ALTRI = 5000  # per gli alfabeti non latini: nei blocchi lunghi il modello a volte ne mescola due

# Le 50 lingue (codice: nome in inglese per le istruzioni). L'italiano e' l'originale.
LINGUE = {
    "it": "Italian", "en": "English", "es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese (Brazil)",
    "ro": "Romanian", "uk": "Ukrainian", "ar": "Arabic", "zh": "Chinese (Simplified)", "ja": "Japanese",
    "ko": "Korean", "hi": "Hindi", "bn": "Bengali", "ru": "Russian", "tr": "Turkish", "pl": "Polish",
    "nl": "Dutch", "sv": "Swedish", "no": "Norwegian (Bokmål)", "da": "Danish", "fi": "Finnish", "el": "Greek",
    "cs": "Czech", "sk": "Slovak", "hu": "Hungarian", "bg": "Bulgarian", "hr": "Croatian", "sr": "Serbian (Latin)",
    "sl": "Slovenian", "he": "Hebrew", "fa": "Persian", "ur": "Urdu", "id": "Indonesian", "ms": "Malay",
    "th": "Thai", "vi": "Vietnamese", "fil": "Filipino", "sw": "Swahili", "ta": "Tamil", "te": "Telugu",
    "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi (Gurmukhi script)", "ca": "Catalan",
    "lt": "Lithuanian", "lv": "Latvian", "et": "Estonian",
}

ISTRUZIONI = """You translate the user interface of Jack, an AI assistant app (like ChatGPT), from Italian to {lingua}.
You get a JSON object {{id: Italian text}}. Return ONLY a JSON object with the SAME ids and the translations.
Rules:
- Natural, short, friendly app language, as a native speaker would write it in a modern app. Informal "you".
- Keep placeholders like {{0}}, {{1}} exactly (you may move them where the grammar needs them).
- Never translate: Jack, Jack Code, Plus, Pro, Max, Stripe, Google, WhatsApp, Alexa, PIN, email addresses, URLs,
  file names, keyboard keys (Ctrl, Maiusc -> Shift), code. Translate «Gratis» as the word for "Free" plan.
- Keep symbols, emoji, punctuation like «» › · … and leading/trailing spaces as in the original.
- If a text is not Italian or is code, return it unchanged."""


# L'alfabeto di ogni lingua che non usa quello latino.
ALFABETI = {
    "uk": "CYRILLIC", "ru": "CYRILLIC", "bg": "CYRILLIC", "ar": "ARABIC", "fa": "ARABIC", "ur": "ARABIC", "he": "HEBREW",
    "el": "GREEK", "zh": "CJK", "ja": "HIRAGANA KATAKANA KATAKANA-HIRAGANA CJK", "ko": "HANGUL CJK", "hi": "DEVANAGARI",
    "mr": "DEVANAGARI", "bn": "BENGALI", "gu": "GUJARATI", "pa": "GURMUKHI", "ta": "TAMIL", "te": "TELUGU",
    "kn": "KANNADA", "ml": "MALAYALAM", "th": "THAI",
}
_LATINO = {"LATIN", "FEMININE", "MASCULINE", "MODIFIER", "SUPERSCRIPT", "FULLWIDTH", "HALFWIDTH", "IDEOGRAPHIC"}


def lettere_estranee(codice: str, testo: str, originale: str) -> str:
    """Le lettere di un alfabeto che non c'entra con quella lingua: il modello a volte scrive il marathi in greco o infila
    una parola russa in una frase araba (22/12/2026: quasi 2.000 frasi). Una traduzione cosi' si rifa'."""
    giuste = _LATINO | set(ALFABETI.get(codice, "").split())
    return "".join(sorted({c for c in testo if c.isalpha() and c not in originale
                           and unicodedata.name(c, "?").split()[0] not in giuste}))


# «Euro» nelle varie lingue, quando il segno € non c'e'.
_EURO = re.compile(r"(?i)€|eur|evro|eiro|евр|євр|ευρ|يورو|یورو|אירו|欧元|ユーロ|유로|यूरो|युरो|ইউরো|યુરો|ਯੂਰੋ|யூரோ|యూరో|ಯುರೋ|ಯೂರೋ|യൂറോ|ยูโร")


def sbagliata(codice: str, testo: str, originale: str) -> str:
    """Perche' una traduzione non va bene ("" = va bene): lettere di un altro alfabeto, o un prezzo in euro diventato
    un'altra moneta (22/12/2026: «da 49 €» era «fra 49 kr» in norvegese)."""
    if strane := lettere_estranee(codice, testo, originale):
        return f"lettere di un altro alfabeto: {strane}"
    return "un prezzo in euro senza euro" if "€" in originale and not _EURO.search(testo) else ""


def _numera(s: str) -> str:
    n = iter(range(100))
    return re.sub(r"\{\}", lambda _: "{%d}" % next(n), s)


def _segnaposti(s: str) -> list[str]:
    return sorted(re.findall(r"\{\d+\}", s))


def _chiedi(lingua: str, pezzo: dict[str, str]) -> dict[str, str]:
    corpo = {
        "systemInstruction": {"parts": [{"text": ISTRUZIONI.format(lingua=lingua)}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(pezzo, ensure_ascii=False)}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    for tentativo in range(6):
        for modello in MODELLI:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{modello}:generateContent"
            try:
                r = httpx.post(url, json=corpo, headers={"x-goog-api-key": chiave()}, timeout=180)
            except httpx.HTTPError as e:
                print(f"   rete: {e}")
                continue
            if r.status_code == 200:
                try:
                    testo = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    risposta = json.loads(testo)
                    if isinstance(risposta, dict):
                        return risposta
                    print(f"   risposta strana da {modello}: non e' un oggetto")
                    continue
                except (KeyError, IndexError, ValueError) as e:
                    print(f"   risposta strana da {modello}: {e}")
                    continue
            print(f"   {modello}: {r.status_code} {r.text[:120]}")
        time.sleep(20 * (tentativo + 1))
    raise SystemExit("Gemini non risponde: riprova piu' tardi (le traduzioni fatte finora sono salvate).")


def _leggi(codice: str) -> dict[str, str]:
    f = CARTELLA / f"{codice}.js"
    if not f.exists():
        return {}
    t = f.read_text(encoding="utf-8")
    return json.loads(t[t.index("{"): t.rindex("}") + 1])


def _scrivi(codice: str, voci: dict[str, str]) -> None:
    testo = json.dumps(dict(sorted(voci.items())), ensure_ascii=False, separators=(",", ":"))
    (CARTELLA / f"{codice}.js").write_text(f"window.JACK_LINGUA={testo};\n", encoding="utf-8")


def traduci(codice: str, frasi: list[str]) -> None:
    lingua = LINGUE[codice]
    fatte = {k: v.strip() for k, v in _leggi(codice).items() if k in frasi and not sbagliata(codice, v, k)}
    mancano = [f for f in frasi if f not in fatte]
    print(f"{codice} ({lingua}): {len(fatte)} gia' fatte, {len(mancano)} da tradurre")
    while mancano:
        pezzo, dim = {}, 0
        for i, f in enumerate(mancano):
            if dim and dim + len(f) > (BLOCCO_ALTRI if codice in ALFABETI else BLOCCO):
                break
            pezzo[str(i)] = _numera(f)
            dim += len(f)
        risposta = _chiedi(lingua, pezzo)
        buone = 0
        for i, orig in pezzo.items():
            tr = risposta.get(i)
            if (isinstance(tr, str) and tr.strip() and _segnaposti(tr) == _segnaposti(orig)
                    and not sbagliata(codice, tr, orig)):
                fatte[mancano[int(i)]] = tr.strip()
                buone += 1
        # Quelle venute male (segnaposti persi) si riprovano al giro dopo; se falliscono di nuovo restano in italiano.
        rifare = [mancano[int(i)] for i in pezzo if mancano[int(i)] not in fatte]
        mancano = mancano[len(pezzo):] + (rifare if buone else [])
        if not buone:
            print("   nessuna traduzione valida in questo blocco: salto")
        _scrivi(codice, fatte)
        print(f"   +{buone} (mancano {len(mancano)})")
        time.sleep(4)  # piano gratuito: poche richieste al minuto


def aggiorna_versione() -> None:
    """La versione dei file delle lingue dentro lingua.js: cambia quando cambiano, cosi' il browser li riscarica."""
    h = hashlib.sha256()
    for f in sorted(CARTELLA.glob("*.js")):
        h.update(f.read_bytes())
    lingua_js = RADICE / "static" / "lingua.js"
    t = lingua_js.read_text(encoding="utf-8")
    t = re.sub(r'const VERSIONE_LINGUE = "[^"]*"', f'const VERSIONE_LINGUE = "{h.hexdigest()[:10]}"', t)
    lingua_js.write_text(t, encoding="utf-8", newline="")


if __name__ == "__main__":
    frasi = json.loads((CARTELLA / "_frasi.json").read_text(encoding="utf-8"))
    for codice in sys.argv[1:] or [c for c in LINGUE if c != "it"]:
        traduci(codice, frasi)
    aggiorna_versione()
