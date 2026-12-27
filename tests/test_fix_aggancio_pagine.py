"""Agganci del 21/12 nelle pagine e nella voce: la chiamata col codice (il testo non viaggia nell'indirizzo),
l'audio troppo grande rifiutato prima di leggerlo, la voce di riserva detta all'utente, le foto rimaste nel telefono
caricate prima della scheda, Jack Code senza rete, la lavagna cancellata all'uscita, l'esempio della chiamata sul sito.
Niente servizi veri."""
import asyncio, os, pathlib, re, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from starlette.datastructures import UploadFile
from app import config, main, promemoria, quotidiano, rotte_voce, users, voce
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def entra(nome):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": f"{nome}@esempio.it", "password": "password-123"})
    return c


leggi = lambda nome: (RADICE / "static" / nome).read_text(encoding="utf-8")  # noqa: E731
tra_poco = lambda ore: (datetime.now(promemoria.FUSO) + timedelta(hours=ore)).strftime("%Y-%m-%dT%H:%M")  # noqa: E731

# --- /api/chiamata/verifica col codice: il testo lo dice il server, solo per le tue chiamate
anna, bruno = entra("anna.codice"), entra("bruno.codice")
rotte_voce._VOCE_USO.clear()
quotidiano.chiamami("anna.codice", "Svegliati, c'è il treno alle 7!", tra_poco(8))
quotidiano.chiamami("anna.codice", "Prendi la medicina", tra_poco(9), "giorno")
promemoria.crea("anna.codice", "Compra il latte", tra_poco(10))
tutti = promemoria.elenca("anna.codice", solo_da_fare=False)
treno = next(p for p in tutti if "treno" in p["testo"])
medicina = next(p for p in tutti if "medicina" in p["testo"])
latte = next(p for p in tutti if "latte" in p["testo"])


def da_codice(cliente, codice):
    r = cliente.post("/api/chiamata/verifica", json={"codice": codice})
    return r.json() if r.status_code == 200 else f"errore {r.status_code}"


ver(da_codice(anna, treno["id"]) == {"vera": True, "testo": "Svegliati, c'è il treno alle 7!"}, "il codice di una sua chiamata: il server dice il testo")
ver(da_codice(anna, treno["id"].upper())["vera"] is True, "anche col codice in maiuscolo")
ver(da_codice(anna, medicina["id"]) == {"vera": True, "testo": "Prendi la medicina"}, "una chiamata che si ripete: il testo senza il segno della ripetizione")
ver(da_codice(anna, latte["id"]) == {"vera": False}, "un promemoria normale non e' una chiamata")
ver(da_codice(bruno, treno["id"]) == {"vera": False}, "il codice di una chiamata di un'altra persona: niente testo")
ver(da_codice(anna, "non-un-codice") == {"vera": False} and da_codice(anna, "00000000-0000-0000-0000-000000000000") == {"vera": False},
    "un codice inventato: niente")
ver(promemoria.completa(treno) and da_codice(anna, treno["id"])["vera"] is True, "anche dopo che ha suonato (Jack era chiuso)")
ver(anna.post("/api/chiamata/verifica", json={"testo": "Prendi la medicina"}).json() == {"vera": True}, "col testo funziona come prima")
ver(TestClient(main.app).post("/api/chiamata/verifica", json={"codice": treno["id"]}).status_code == 401, "senza accesso: niente")

# La lettura dei promemoria non ferma il ciclo principale.
nel_ciclo = []
testo_originale = rotte_voce._testo_chiamata


def testo_osservato(username, codice):
    try:
        asyncio.get_running_loop()
        nel_ciclo.append(True)
    except RuntimeError:
        nel_ciclo.append(False)
    return testo_originale(username, codice)


rotte_voce._testo_chiamata = testo_osservato
try:
    da_codice(anna, medicina["id"])
    da_codice(anna, "x")  # un codice scritto male non legge neanche il database
finally:
    rotte_voce._testo_chiamata = testo_originale
ver(nel_ciclo == [False], "la ricerca gira in un filo a parte, e solo per i codici ben scritti", nel_ciclo)

# --- pagina e service worker
sw, quot = leggi("sw.js"), leggi("quotidiano.js")
ver('"/chat?chiamata=" + encodeURIComponent(dati.codice || dati.corpo || "")' in sw, "la notifica apre /chat?chiamata=<codice> (o il testo, finche' il server non manda il codice)")
ver('body: JSON.stringify({ codice })' in quot and "if (CODICE_CHIAMATA.test(corto)) chiamaJack(\"\", testoDaCodice(corto), risposto, { codice: corto });" in quot,
    "la pagina riconosce il codice e chiede il testo al server")
ver('typeof esito === "string") testo = accorcia(esito)' in quot, "e dice il testo che le torna (al massimo 200 simboli)")

# --- /api/voce/trascrivi: il peso si guarda prima di leggere
rotte_voce._VOCE_USO.clear()
letture, trascritti = [], []
read_originale = UploadFile.read


async def read_osservata(self, size=-1):
    letture.append(size)
    return await read_originale(self, size)


async def finta_trascrivi(dati, nome, lingua):
    trascritti.append(len(dati))
    return "ciao"

trascrivi_originale = voce.trascrivi
UploadFile.read, voce.trascrivi = read_osservata, finta_trascrivi
try:
    grosso = b"x" * (rotte_voce.AUDIO_MAX_BYTE + 1)
    r = anna.post("/api/voce/trascrivi", data={"lingua": "it"}, files={"audio": ("voce.webm", grosso, "audio/webm")})
    ver(r.status_code == 400 and not letture and not trascritti, "un audio oltre i 15 MB: rifiutato senza leggerlo", (r.status_code, letture))
    r = anna.post("/api/voce/trascrivi", data={"lingua": "it"}, files={"audio": ("voce.webm", b"x" * 2000, "audio/webm")})
    ver(r.status_code == 200 and r.json() == {"testo": "ciao"} and trascritti == [2000], "un vocale normale passa", (r.status_code, r.text[:120]))
    ver(letture and all(0 < n <= rotte_voce.AUDIO_MAX_BYTE + 1 for n in letture), "e si legge al massimo fino al tetto", letture)
finally:
    UploadFile.read, voce.trascrivi = read_originale, trascrivi_originale
    rotte_voce._VOCE_USO.clear()

# --- la voce di riserva si dice; la voce finita per oggi non si richiede
vo, cm, interp = leggi("voce.js"), leggi("chat-messaggi.js"), leggi("interprete.js")
FRASE = "In questo momento Jack parla con una voce di riserva: la tua voce torna appena possibile."
ver(FRASE in vo and 'r.headers?.get("X-Jack-Voce") === "riserva"' in vo and "if (datiVoci.riserva) avvisaRiserva();" in vo,
    "conversazione a voce: avviso dalla lista delle voci e dall'intestazione")
ver("if (riservaDetta) return;" in vo and "riservaDetta = false;" in vo, "una volta per conversazione")
ver('if (r.status === 429 && dati.limite === "giorno") voceFinita = errore;' in vo and "f.audio = voceFinita ? Promise.resolve(new Error(voceFinita)) : mp3(f.testo)" in vo,
    "voce finita per oggi: non si chiede altro audio in quella conversazione")
ver(FRASE in cm and 'r.headers.get("X-Jack-Voce") === "riserva" && !riservaAvvisata' in cm, "«leggi ad alta voce»: lo stesso avviso, una volta")
ver("if (r.status === 429 && !finitaDetta && !chiuso)" in interp and "window.avviso?.(d.error, 7000)" in interp, "interprete: la voce finita si dice una volta")

# --- uscita: anche la lavagna
ver("window.pulisciDispositivo?.();" in cm.split("window.svuotaCacheJack = () => {", 1)[1].split("};", 1)[0], "«Esci» ripulisce tutto il dispositivo, lavagne comprese (test_pulizia_dispositivo.py)")

# --- Jack Code senza rete
jc = leggi("jackcode.js")
consenso = jc.split('const r = await api("/api/code/consenso"', 1)[1][:600]
ver("if (r.status === 0) {" in consenso and "x.disabled = false" in consenso and consenso.index("r.status === 0") < consenso.index("const valido"),
    "consenso senza rete: i tasti si riaccendono, la scheda non risulta decisa")
togli = jc.split("async function togliPerSempre(p, qui) {", 1)[1].split("\n  }\n", 1)[0]
ver(togli.count("if (!r.ok) { avviso(await erroreDa(r)); return false; }") == 2, "togliere un PC senza rete: lo si dice e non sembra tolto")
ver("else if (!(await togliPerSempre(p, qui))) { await caricaPc(); return false; }" in jc, "e chi lo chiama non prosegue")
ver('if (!r || r.status === 0) { scriviT(t, "errore", "Connessione assente: riprova."); return; }' in leggi("pannello-browser.js")
    and 'r && r.status !== 0 ? await erroreDa(r) : "Connessione persa: riprovo"' in jc, "editor e schermo: «Connessione persa» come prima")
ver("prima di ogni comando chiede il permesso" not in jc and "la modalità che scegli" in jc, "«I tuoi PC»: i permessi dipendono dalla modalità")
ver("Bloccato: potrebbe distruggere il sistema o cancellare tutti i tuoi file" in jc
    and "distruggerebbero il sistema o cancellerebbero tutta la tua cartella utente." in jc, "i comandi bloccati: anche la cartella utente")

# --- Team: foto rimaste nel telefono caricate prima della scheda; Tavoli vuoti nascosti
ts, tr = leggi("team-schede.js"), leggi("team-resoconto.js")
manda = ts.split("async function manda(corpo, offline) {", 1)[1].split("\n  }\n", 1)[0]
ver("await caricaRimaste(corpo.valori);" in manda and manda.index("caricaRimaste") < manda.index("await api("), "Salva: prima le foto e la firma rimaste come «data:»")
ver("await caricaRimaste(x.corpo.valori);" in ts, "e la coda usa la stessa funzione")
rimasta = re.compile(re.search(r"const RIMASTA = /(.+?)/;", ts).group(1))
ver(rimasta.match("data:image/jpeg;base64,/9j/4AAQ") and rimasta.match("data:application/octet-stream;base64,AAAA")
    and not rimasta.match("data: 21/12, consegna al cantiere") and not rimasta.match("data:21/12"),
    "si caricano solo i veri «data:...;base64,»: un testo che comincia con «data:» resta testo (prima Salva falliva)")
ver("RIMASTA.test(String(f))" in ts and "RIMASTA.test(String(v))" in ts, "e il controllo vale per foto e firma")
ver("(r.tavoli.titoli || []).length ? h(\"ul\"" in tr, "resoconto: niente elenco dei Tavoli vuoto")

# --- sito: prima la notifica, poi la chiamata
sd = leggi("sito-dispositivi.js")
ver('[7400, () => { $(".notifica p").textContent = SCENE[scena].avviso; $(".notifica").classList.add("c"); }]' in sd
    and "chiamata.classList.add(\"c\");" in sd.split("[8700,", 1)[1].split("}],", 1)[0], "esempio della chiamata: notifica, tocco, poi la chiamata")
passi = [int(x) for x in re.findall(r"^\s*\[(\d+), ", sd.split("// ══ Memoria ══", 1)[1].split("// ══ Jack Code", 1)[0], re.M)]
ver(passi and passi[-1] == max(passi), "l'ultimo passo della scena resta l'ultimo (la regia ricomincia da li')", passi)

# --- parentesi e apici bilanciati nei file toccati


def bilanciato(testo):
    pila, i, n, stringa = [], 0, len(testo), None
    coppie = {")": "(", "]": "[", "}": "{"}
    while i < n:
        c = testo[i]
        if stringa:
            if c == "\\":
                i += 2
                continue
            if stringa == "`" and testo.startswith("${", i):
                pila.append("${")
                stringa = None
                i += 2
                continue
            if c == stringa:
                stringa = None
        elif testo.startswith("//", i):
            i = testo.find("\n", i)
            i = n if i < 0 else i
            continue
        elif testo.startswith("/*", i):
            i = testo.index("*/", i) + 2
            continue
        elif c in "\"'`":
            stringa = c
        elif c == "/" and re.search(r"[=(,:!&|?;{}\[]\s*$|(?:return|=>)\s*$", testo[max(0, i - 20):i]):
            j = i + 1
            classe = False
            while j < n and (testo[j] != "/" or classe):
                if testo[j] == "\\":
                    j += 1
                elif testo[j] == "[":
                    classe = True
                elif testo[j] == "]":
                    classe = False
                j += 1
            i = j + 1
            continue
        elif c in "([{":
            pila.append(c)
        elif c in ")]}":
            if not pila:
                return False
            a = pila.pop()
            if a == "${":
                if c != "}":
                    return False
                stringa = "`"
            elif a != coppie[c]:
                return False
        i += 1
    return not pila and not stringa


for nome in ("jackcode.js", "chat-messaggi.js", "voce.js", "interprete.js", "team-schede.js", "team-resoconto.js", "quotidiano.js", "sw.js", "sito-dispositivi.js"):
    ver(bilanciato(leggi(nome)), f"{nome}: parentesi e apici bilanciati")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
