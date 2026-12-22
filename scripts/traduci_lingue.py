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
MODELLI = ["gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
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
- «Jack» is the name of the assistant (a he, not an it): always written «Jack», in Latin letters, whatever the alphabet.
- «da 49 €» is a starting price: always keep the word for "from".
- Keep symbols, emoji, punctuation like «» › · … and leading/trailing spaces as in the original.
- If a text is not Italian or is code, return it unchanged."""


# Frasi corte che da sole ingannano (titoli in coppia, mezze frasi, etichette): a chi traduce arriva anche questa nota.
# <<Tu vivi.>> e <<Jack lavora.>> diventano le traduzioni che quella lingua ha gia': tutta la serie parla allo stesso modo.
_SERIE = " The first pair of the series is already translated, «<<Tu vivi.>>» / «<<Jack lavora.>>»: same person, same tone, same kind of verb."
_TITOLO_TU = ("Headline on the site, the first of a pair: «You drive.» above a line, «Jack writes the quote.» below it. Starts with the "
              "pronoun, very short." + _SERIE)
_TITOLO_JACK = ("Headline on the site, the second of a pair: «You drive. / Jack writes the quote.» A full sentence that starts with «Jack», "
                "not a status, very short." + _SERIE + " ")
_MEZZA = ("The second half of a sentence that starts with the word «Jack», already written before it: «Jack» + «plans Saturday's menu». Third "
          "person, no subject, no capital letter, no full stop. ")
NOTE = {
    "Tu vivi.": "First half of the slogan «You live. Jack works.» Plain present tense, with the pronoun.",
    "Jack lavora.": "Second half of the slogan «You live. Jack works.» A full sentence in the plain present tense, never a status like «working…».",
    "Grazie a te.": "Third line of the slogan, for paying users: «You live. Jack works. Thanks to you.» It means «because of you», never «you're welcome»." + _SERIE,
    **dict.fromkeys(("Tu guidi.", "Tu pranzi.", "Tu dormi.", "Tu fai la spesa.", "Tu ceni.", "Tu guardi un film.", "Tu fai colazione."), _TITOLO_TU),
    "Jack fa il preventivo.": _TITOLO_JACK + "«preventivo» = the price quote for a customer.",
    "Jack scrive gli appunti.": _TITOLO_JACK + "«appunti» = study notes.",
    "Jack controlla il volo.": _TITOLO_JACK + "Jack keeps an eye on the price of a flight all night.",
    "Jack ti fa il sito.": _TITOLO_JACK + "Jack makes your website for you.",
    "Tu hai vissuto.": "«You live.» in the past, at the end of the day: «You lived.» With the pronoun." + _SERIE,
    "Jack ha lavorato.": "«Jack works.» in the past, at the end of the day: «Jack worked.»" + _SERIE,
    "Questo era un giorno.": "«That was one day.» Next line: «Jack gets better every day.»",
    "Jack cresce ogni giorno.": "«Jack gets better every day.» Follows «That was one day.» Starts with «Jack».",
    "Tu ti fermi. Jack no.": "«You stop. Jack doesn't.» Two very short sentences." + _SERIE,
    "Eri via. Jack no.": "«You were away. Jack wasn't.» Two very short sentences." + _SERIE,
    "Neanche Jack dorme.": "«Jack isn't sleeping either.» Shown at night to someone who is awake.",
    **dict.fromkeys(("prepara il menù di sabato", "mi chiama domani alle 6:30", "disegna un faro al tramonto", "risponde a un cliente arrabbiato"), _MEZZA),
    "mi interroga sul 1929": _MEZZA + "«interroga» = tests me with questions, like a teacher, on the crash of 1929.",
    "Dallo a Jack": "Button: «Give it to Jack» (hand him this job).",
    "Quanto lo fai lavorare?": "Heading above the plans: «How much will you make him work?»",
    "Tu, da oggi": "Label under a dot on a timeline: «You, from today».",
    **dict.fromkeys(("Tu, dal {}", "Tu, dall'{}"), "Label under a dot on a timeline: «You, since {0}». {0} is a date like «16 December»."),
    **dict.fromkeys(("Con Jack dal {}.", "Con Jack dall'{}.", "Con Jack dal {}"), "«With Jack since {0}». {0} is a date like «16 December 2026»."),
    "Con Jack dal {}, con {} dal {}.": "«With Jack since {0}, on {1} since {2}.» {0} and {2} are dates, {1} is the name of the plan (Plus, Pro, Max).",
    "Con Jack dal {}, con l'abbonamento dal {}.": "«With Jack since {0}, subscribed since {1}.» Both are dates.",
    "Con Gratis resti comunque con Jack, dal {}.": "To someone cancelling: «On Free you're still with Jack, since {0}.» {0} is a date.",
    "Da oggi hai {}.": "«From today you have {0}.» {0} is the name of the plan (Plus, Pro, Max).",
    "da oggi hai {}.": "Comes right after the person's name: «Anna, from today you have {0}.» Lower case. {0} is the name of the plan (Plus, Pro, Max).",
    "Il tuo piano è {}.": "«Your plan is {0}.» {0} is the name of the plan (Plus, Pro, Max).",
    "Jack non ha pubblicità: lo tieni acceso anche tu.": "Thanks to someone who has just subscribed: «Jack has no ads: you help keep him running too.»",
    "Jack resta acceso e senza pubblicità anche grazie a te.": "Thanks to paying users: «Jack keeps running, with no ads, thanks to you too.» No ads = Jack shows no advertising.",
    "Dagli un lavoro": "Button: «Give him a job» (hand Jack something to do, not employment).",
    "Digli cosa manca": "Button: «Tell him what's missing» (suggest something Jack can't do yet).",
    "Avevi iniziato da qui": "Small label above the request the person typed on the site before signing up: «You started from here».",
    "Quando entri lo trovi già scritto:": "On the sign-up page, above the request the person typed on the site: «Once you're in, you'll find it already typed:»",
    "Finisci tu la frase. Quando entri la trovi scritta, pronta da mandare.": "Under a headline to complete («You live. Jack ___»): «Finish the sentence yourself. Once you're in, you'll find it typed, ready to send.»",
    "Adesso": "Time label on a clock and on a phone notification: «Now».",
    "Pronto": "Status label on a finished job: «Ready».",
    "Chiuso bene.": "Headline about the security of your account: «Well locked.» (nobody else gets in).",
}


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


# Cosa aggiungere al nome della lingua nelle istruzioni, quando il modello la scambia con un'altra.
CHIARIMENTI = {"ur": " (the language of Pakistan, never Persian)"}

# Lettere che in quella lingua non esistono: vengono dalla lingua sorella (22/12/2026: 51 frasi in urdu erano in persiano,
# una in russo era in ucraino, due in slovacco avevano una lettera ceca).
VIETATE = {"ur": "\u0647", "fa": "\u06c1\u06d2\u0679\u0688", "ru": "іїєґ", "uk": "ыэёъ", "bg": "ыэёіїєґ", "sk": "řěů", "cs": "ľĺŕ",
           "lt": "āēģķļņ", "lv": "ėęįųą"}


def parola_mista(codice: str, testo: str) -> str:
    """Una parola con due alfabeti dentro («δεltία», «чаtu»): lettere di casa attaccate a minuscole latine. In arabo e in
    ebraico una lettera sola davanti a un nome («وiPad») e' normale."""
    if codice not in ALFABETI or codice in ("ja", "zh", "ko", "th"):  # dove non si mettono spazi, i nomi si attaccano
        return ""
    prima = 2 if codice in ("ar", "he") else 1
    for m in re.finditer(r"([^\W\d_a-zA-Z][\u0300-\u036f\u0900-\u0dff]*){%d}[a-z]+" % prima, testo):
        if ord(m[0][0]) > 0x36F:
            return m[0]
    return ""


# Parole che dicono «questa e' una frase italiana» (non c'e' niente di loro in «Toque no microfone e fale», che resta cosi' ovunque).
_ITALIANO = re.compile(r"(?i)\b(?:il|lo|gli|di|del|della|dei|che|non|è|sono|puoi|tuo|tua|tuoi|questo|questa|quando|cosa|anche|più|qui|ogni|nel|nella"
                       r"|per|con|una|un|da|ti|al|alla|sul|sulla)\b")


def senza_alfabeto(codice: str, testo: str) -> bool:
    """In una lingua che non usa l'alfabeto latino, un testo senza nemmeno una delle sue lettere."""
    di_casa = set(ALFABETI.get(codice, "").split())
    return bool(di_casa) and not any(c.isalpha() and unicodedata.name(c, "?").split()[0] in di_casa for c in testo)


def rimasta_in_italiano(codice: str, testo: str, originale: str) -> bool:
    """Una frase che il modello ha ridato tale e quale invece di tradurla (22/12/2026: 321 in ebraico, 79 in russo), o ha
    scritto con le lettere latine (112 in punjabi). Dove l'alfabeto e' latino dev'essere uguale e lunga, perche' in
    spagnolo «Chat con Jack» si scrive davvero cosi'."""
    parole = len(re.findall(r"[a-zà-ÿ]{2,}", originale))
    if codice in ALFABETI:
        return senza_alfabeto(codice, testo) and parole >= 3 and bool(_ITALIANO.search(originale))
    return parole >= 5 and re.sub(r"\{\d*\}", "{}", testo) == re.sub(r"\{\d*\}", "{}", originale) \
        and bool(_ITALIANO.search(originale))


# «Euro» nelle varie lingue, quando il segno € non c'e'.
_EURO = re.compile(r"(?i)€|eur|evro|eiro|евр|євр|ευρ|يورو|یورو|אירו|欧元|ユーロ|유로|यूरो|युरो|ইউরো|યુરો|ਯੂਰੋ|யூரோ|యూరో|ಯುರೋ|ಯೂರೋ|യൂറോ|ยูโร")


# «Da 49 €» e' il prezzo piu' basso: senza il «da» sembra il prezzo di tutti (22/12/2026, era cosi' in piu' di venti lingue).
_PREZZO_MINIMO = re.compile(r"\b[Dd]a \d[\d.]* €(?= al mese|[,.])")
_DA = dict(v.split(":") for v in (
    "en:from|starting;es:desde|partir;fr:partir;de:ab;pt:partir;ro:de la;uk:від;ar:بدء|ابتداء;zh:起;ja:から;ko:부터|부턴;hi:से;bn:থেকে;"
    "ru:от;tr:başla;pl:od;nl:vanaf;sv:från;no:fra;da:fra;fi:alk;el:από;cs:od;sk:od;hu:-tól|-től;bg:от;hr:od;sr:od;sl:od;he:מ-;"
    "fa:از;ur:سے;id:mulai|dari;ms:bermula|dari;th:เริ่ม;vi:từ;fil:simula|mula;sw:kuanzia|kutoka;ta:முதல்;te:నుండి;mr:पासून;gu:થી;"
    "kn:ಿಂದ;ml:മുതൽ;pa:ਤੋਂ;ca:des de|partir;lt:nuo;lv:no;et:alates").split(";"))


def sbagliata(codice: str, testo: str, originale: str) -> str:
    """Perche' una traduzione non va bene ("" = va bene): rimasta in italiano, lettere di un altro alfabeto o della lingua
    sorella, una parola a meta' tra due alfabeti, un prezzo in euro diventato un'altra moneta (22/12/2026: «da 49 €»
    era «fra 49 kr» in norvegese) o rimasto senza il suo «da»."""
    if rimasta_in_italiano(codice, testo, originale):
        return "e' rimasta in italiano, o scritta con le lettere latine"
    if strane := lettere_estranee(codice, testo, originale):
        return f"lettere di un altro alfabeto: {strane}"
    if altre := set(VIETATE.get(codice, "")) & (set(testo.lower()) - set(originale.lower())):
        return f"lettere di un'altra lingua: {''.join(sorted(altre))}"
    if mista := parola_mista(codice, testo):
        return f"una parola con due alfabeti: {mista}"
    if "€" in originale and not _EURO.search(testo):
        return "un prezzo in euro senza euro"
    if _PREZZO_MINIMO.search(originale) and codice in _DA and not re.search(rf"(?i)(?<![a-zà-ž])(?:{_DA[codice]})", testo):
        return "«da 49 €» e' diventato un prezzo fisso"
    return ""


def _numera(s: str) -> str:
    n = iter(range(100))
    return re.sub(r"\{\}", lambda _: "{%d}" % next(n), s)


def _segnaposti(s: str) -> list[str]:
    return sorted(re.findall(r"\{\d+\}", s))


def _salva_il_salvabile(testo: str) -> dict[str, str]:
    """Le frasi intere di una risposta col JSON rotto (una virgoletta in piu' a meta'): prima si buttava tutto il blocco e,
    alla stessa domanda, tornava lo stesso errore (22/12/2026, telugu e marathi). Quella rotta si rifa' al giro dopo."""
    buone = {}
    for i, valore in re.findall(r'"(\d+)"\s*:\s*("(?:[^"\\\n]|\\.)*")\s*(?=[,}])', testo):
        try:
            buone[i] = json.loads(valore)
        except ValueError:
            pass
    return buone


def _chiedi(lingua: str, pezzo: dict[str, str], note: dict[str, str]) -> dict[str, str]:
    istruzioni = ISTRUZIONI.format(lingua=lingua)
    if note:
        istruzioni += "\nWhat some of the texts mean, by id (never copy these notes into the translation):\n" + "\n".join(f"- {i}: {n}" for i, n in note.items())
    corpo = {
        "systemInstruction": {"parts": [{"text": istruzioni}]},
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
                    if buone := _salva_il_salvabile(testo if isinstance(e, json.JSONDecodeError) else ""):
                        print(f"   {modello}: risposta rotta a meta', tengo {len(buone)} frasi su {len(pezzo)}")
                        return buone
                    print(f"   risposta strana da {modello}: {e}")
                    continue
            print(f"   {modello}: {r.status_code} {r.text[:120]}")
        time.sleep(20 * (tentativo + 1))
    raise SystemExit("Gemini non risponde: riprova piu' tardi (le traduzioni fatte finora sono salvate).")


def _nomi_sullo_schermo(frase: str, fatte: dict[str, str]) -> str:
    """Come si chiamano in quella lingua i pulsanti e i menu nominati nella frase: «Elimina», Impostazioni › Piano. Il
    22/12/2026 in quasi duemila spiegazioni il pulsante aveva un nome diverso da quello che si vede."""
    voce = r"[A-ZÀ-Ù][\wà-ù]+(?: e [a-zà-ù]+)?"
    nomi = re.findall(r"«([^«»]{2,60})»", frase) + re.findall(rf"{voce}(?=»? ›)|(?<=› ){voce}", frase)
    detti = [f"«{n}» is «{fatte[n]}»" for n in dict.fromkeys(nomi) if fatte.get(n) and n != frase]
    return "Names already on screen, write them exactly like this: " + ", ".join(detti) + "." if detti else ""


def _note(frasi: dict[str, str], fatte: dict[str, str]) -> dict[str, str]:
    """Le note per le frasi di una richiesta ({id: frase}): cosa vuol dire (con dentro lo slogan come lo dice gia' quella
    lingua) e i nomi dei pulsanti che la frase cita."""
    slogan = {"Tu vivi.": "You live.", "Jack lavora.": "Jack works."}
    note = {i: " ".join(filter(None, (re.sub(r"<<(.+?)>>", lambda m: fatte.get(m[1], slogan[m[1]]), NOTE.get(f, "")),
                                      _nomi_sullo_schermo(f, fatte)))) for i, f in frasi.items()}
    return {i: n for i, n in note.items() if n}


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
    lingua = LINGUE[codice] + CHIARIMENTI.get(codice, "")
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
        risposta = _chiedi(lingua, pezzo, _note({i: mancano[int(i)] for i in pezzo}, fatte))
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
