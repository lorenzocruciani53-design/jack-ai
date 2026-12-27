"""La chat quando manca la rete: controlli sul codice della pagina (static/chat-*.js), senza browser e senza server.

Cosa si controlla: api() non va piu' in errore senza rete (risposta finta, ok=false e status 0) e chi la usa guarda
sempre r.ok; il tasto «Conferma» del PIN si riaccende; al posto di «Caricamento…» per sempre c'e' «Riprova»; il cambio
password al primo accesso dice cosa non va; le ricariche chieste dall'invio (Stop, errore, riscrittura non riuscita) si
fanno davvero; le frasi si lasciano raccogliere per la traduzione; «Leggi ad alta voce» fa capire che sta lavorando;
parentesi e apici dei file sono bilanciati.
Le stesse cose, fatte girare sulla pagina vera, sono in tests/test_fix_chat_pagina_vera.py."""
import importlib.util, os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


STATIC = RADICE / "static"
NOMI = ["chat-base.js", "chat-menu.js", "chat-messaggi.js", "chat-invio.js", "chat-avvio.js"]
SRC = {n: (STATIC / n).read_text(encoding="utf-8").replace("\r\n", "\n") for n in NOMI}
SENZA_RETE = "Connessione assente: riprova tra poco."

# --- Un piccolo lettore di JavaScript (qui non c'e' node): riconosce commenti, stringhe, template con ${} annidati ed
# espressioni regolari; controlla parentesi e apici e dice dove si chiude ogni parentesi. ---
PRIMA_DI_REGEX = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do", "else", "yield", "await"}
_ID = re.compile(r"[A-Za-z_$][\w$]*")
_NUM = re.compile(r"\d[\w.]*")


class Rotto(Exception):
    pass


def leggi_js(src, nome):
    """-> (stringhe [(riga, apice, testo)], regex [(riga, testo)], problemi [str], chiusure {posizione aperta: posizione chiusa})."""
    n = len(src)
    stringhe, regex, problemi, chiusure, pila = [], [], [], {}, []

    def stringa(q, i, riga):
        j, buf = i + 1, []
        while j < n:
            c = src[j]
            if c == "\\":
                buf.append(src[j:j + 2]); j += 2; continue
            if c == "\n":
                raise Rotto(f"{nome}:{riga}: stringa {q} non chiusa prima di fine riga")
            if c == q:
                return j + 1, "".join(buf)
            buf.append(c); j += 1
        raise Rotto(f"{nome}:{riga}: stringa {q} non chiusa")

    def espressione_regolare(i, riga):
        j, in_classe = i + 1, False
        while j < n:
            c = src[j]
            if c == "\\":
                j += 2; continue
            if c == "\n":
                raise Rotto(f"{nome}:{riga}: espressione regolare non chiusa prima di fine riga")
            if c == "[":
                in_classe = True
            elif c == "]":
                in_classe = False
            elif c == "/" and not in_classe:
                regex.append((riga, src[i:j + 1]))
                j += 1
                while j < n and src[j].isalpha():
                    j += 1
                return j
            j += 1
        raise Rotto(f"{nome}:{riga}: espressione regolare non chiusa")

    def template(i, riga):
        j, buf, r = i + 1, [], riga
        while j < n:
            c = src[j]
            if c == "\\":
                buf.append(src[j:j + 2]); j += 2; continue
            if c == "`":
                return j + 1, "".join(buf), r
            if c == "$" and src[j + 1:j + 2] == "{":
                j, r = codice(j + 2, r, dentro_template=True)
                buf.append("{}")
                continue
            if c == "\n":
                r += 1
            buf.append(c); j += 1
        raise Rotto(f"{nome}:{riga}: template non chiuso")

    def codice(i, riga, dentro_template=False):
        ultimo, parola, prof = "", "", 1
        while i < n:
            c = src[i]
            if c == "\n":
                riga += 1; i += 1; continue
            if c in " \t\r":
                i += 1; continue
            if src.startswith("//", i):
                k = src.find("\n", i); i = n if k < 0 else k; continue
            if src.startswith("/*", i):
                k = src.find("*/", i + 2)
                if k < 0:
                    raise Rotto(f"{nome}:{riga}: commento non chiuso")
                riga += src.count("\n", i, k); i = k + 2; continue
            if c in "'\"":
                i, s = stringa(c, i, riga); stringhe.append((riga, c, s)); ultimo = "str"; continue
            if c == "`":
                r0 = riga
                i, s, riga = template(i, riga); stringhe.append((r0, "`", s)); ultimo = "str"; continue
            if c == "/" and (ultimo == "" or (ultimo == "id" and parola in PRIMA_DI_REGEX) or ultimo not in ("id", "num", "str", ")", "]", "}")):
                i = espressione_regolare(i, riga); ultimo = "str"; continue
            if dentro_template and c in "{}":
                prof += 1 if c == "{" else -1
                i += 1
                if prof == 0:
                    return i, riga
                ultimo = c; continue
            if not dentro_template and c in "([{":
                pila.append((c, riga, i)); ultimo = c; i += 1; continue
            if not dentro_template and c in ")]}":
                if not pila:
                    problemi.append(f"{nome}:{riga}: «{c}» senza apertura")
                else:
                    a, ra, pa = pila.pop()
                    if a != {")": "(", "]": "[", "}": "{"}[c]:
                        problemi.append(f"{nome}:{riga}: «{c}» chiude «{a}» aperta alla riga {ra}")
                    chiusure[pa] = i
                ultimo = c; i += 1; continue
            m = _ID.match(src, i)
            if m:
                ultimo, parola, i = "id", m.group(0), m.end(); continue
            m = _NUM.match(src, i)
            if m:
                ultimo, i = "num", m.end(); continue
            ultimo = c; i += 1
        if dentro_template:
            raise Rotto(f"{nome}:{riga}: ${{ non chiuso")
        return i, riga

    try:
        codice(0, 1)
    except Rotto as e:
        problemi.append(str(e))
    problemi += [f"{nome}:{ra}: «{a}» mai chiusa" for a, ra, _ in pila]
    return stringhe, regex, problemi, chiusure


LETTO = {n: leggi_js(SRC[n], n) for n in NOMI}
for n in NOMI:
    ver(not LETTO[n][2], f"{n}: parentesi, apici e commenti bilanciati", LETTO[n][2][:3])
ver(all(len(LETTO[n][0]) > 100 for n in NOMI), "(prova) il lettore trova davvero le stringhe dei file")
_rotto = leggi_js("function x() { if (a) { return `ciao ${b}`; }", "rotto.js")
ver(_rotto[2], "(prova) il lettore si accorge di una parentesi mai chiusa")


def blocco(nome, inizio, da=0, tonde=True):
    """Il testo tra le graffe che seguono «inizio» (dopo le sue tonde, se ne ha)."""
    src, chiusure = SRC[nome], LETTO[nome][3]
    i = src.find(inizio, da)
    if i < 0:
        return None
    if tonde:
        aperta = src.find("(", i)
        if aperta not in chiusure:
            return None
        i = chiusure[aperta]
    else:
        i += len(inizio) - 1
    graffa = src.find("{", i)
    return src[graffa + 1:chiusure[graffa]] if graffa in chiusure else None


def ordine(testo, *pezzi):
    """I pezzi ci sono tutti, uno dopo l'altro."""
    p = 0
    for x in pezzi:
        p = testo.find(x, p)
        if p < 0:
            return False
        p += len(x)
    return True


# --- api(): senza rete niente eccezione, ma una risposta «non riuscita» che tutti sanno leggere ---
finta = blocco("chat-base.js", "function rispostaSenzaRete(") or ""
ver(f'"{SENZA_RETE}"' in finta and "ok: false" in finta and "status: 0" in finta and "json: async () => ({ error: errore })" in finta,
    "rispostaSenzaRete(): ok=false, status 0 e una frase leggibile in json()")
api = blocco("chat-base.js", "async function api(") or ""
ver(ordine(api, "try {", "r = await fetch(url, o);", "} catch (e) {", 'if (e?.name === "AbortError") throw e;', "return rispostaSenzaRete();", "r.status === 423"),
    "api(): senza rete torna la risposta finta; se e' stata fermata apposta rilancia")
errore_da = blocco("chat-base.js", "async function erroreDa(") or ""
ver("(await r.json()).error || generico" in errore_da, "erroreDa(): legge la frase dalla risposta (anche da quella finta)")
usi, non_guardate = 0, []
for n in NOMI:
    righe = SRC[n].split("\n")
    for i, riga in enumerate(righe):
        if "await api(" not in riga or riga.lstrip().startswith("//"):
            continue
        usi += 1
        m = re.search(r"\b(?:const|let)\s+(\w+)\s*=\s*await api\(", riga)
        # o «const r = await api(...)» con r.ok guardato subito sotto, o «(await api(...)).ok» sulla stessa riga
        guardata = any(f"{m.group(1)}.ok" in r for r in righe[i + 1:i + 3]) if m else ").ok" in riga
        if not guardata:
            non_guardate.append(f"{n}:{i + 1}: {riga.strip()[:90]}")
ver(not non_guardate, "dopo ogni api() si guarda subito r.ok: nessuno legge i campi di una risposta non riuscita", non_guardate)
ver(usi >= 12, "(prova) trovati gli usi di api() nei file della chat", usi)

# --- PIN: «Conferma» non resta spento ---
pin = blocco("chat-menu.js", "function modalePin(") or ""
ver(ordine(pin, "pinErrore.hidden = true;", "btnPinOk.disabled = false;", "overlayPin.hidden = false;"), "PIN: all'apertura «Conferma» e' sempre attivo")
ver(ordine(pin, "btnPinOk.disabled = true;", "try {", "err = await azione(valori);", "} catch {", "} finally {", "if (!chiusa) btnPinOk.disabled = false;", "if (chiusa) return;", "if (err) {"),
    "PIN: dopo un errore di rete il tasto si riaccende e l'errore si vede; una risposta arrivata a finestra chiusa non tocca niente")
ver(ordine(pin, "let chiusa = false;", "const chiudi = (esito) => {", "chiusa = true;"), "PIN: la chiusura viene ricordata")

# --- «Caricamento…» per sempre -> messaggio e «Riprova» ---
riprova = blocco("chat-messaggi.js", "function mostraRiprovaCaricamento(") or ""
ver('"Non riesco a caricare questa chat: controlla la connessione."' in riprova and '"Riprova"' in riprova and 'classList.add("non-riuscito")' in riprova
    and "riprova();" in riprova, "c'e' il riquadro «Non riesco a caricare questa chat» col tasto «Riprova»")
ver(".caricamento-conversazione.non-riuscito" in (STATIC / "stile-chat.css").read_text(encoding="utf-8"), "il riquadro ha il suo stile")
apri = blocco("chat-messaggi.js", "async function apriConversazione(") or ""
i_apri = SRC["chat-messaggi.js"].find("async function apriConversazione(")
senza = blocco("chat-messaggi.js", "if (r.status === 0) {", i_apri) or ""
ver("mostraRiprovaCaricamento(caricamento, () => apriConversazione(convId));" in senza and "innerHTML" not in senza and "renderizzaConversazioni();" in senza,
    "aprire una chat senza rete: «Riprova» se non era salvata, e quella salvata resta a schermo (niente svuotato)")
ver("async function apriConversazione(convId, dallInvio = false) {" in SRC["chat-messaggi.js"], "apriConversazione sa quando la ricarica la chiede l'invio")
ver("if (inviandoOra && conversazioneAttivaId === convId && !dallInvio && !attesaDiUnAltra) return;" in apri
    and "const attesaDiUnAltra = chatInAttesa !== null && chatInAttesa !== convId;" in apri,
    "la chat non si ridisegna sopra il messaggio appena mandato, ma le ricariche dell'invio e le altre chat passano")
ver("if (inviandoOra && conversazioneAttivaId === convId) return;" not in SRC["chat-messaggi.js"], "sparita la riga che fermava anche le ricariche dell'invio")
ver("if (!inviandoOra) seguiRispostaInCorso(convId);" in apri, "durante un invio la risposta non viene seguita due volte")
elenco = blocco("chat-messaggi.js", "async function caricaElencoConversazioni(") or ""
ver(ordine(elenco, "try {", 'r = await fetch("/api/conversations");', "} catch {", "return;"), "elenco delle chat senza rete: resta quello di prima, nessun errore")
avvio = SRC["chat-avvio.js"]
i_avvio = avvio.find("(async function avvio()")
ver(ordine(avvio[i_avvio:], "const r = await api(`/api/conversations/${ancora.id}/messages`);", "if (r.status === 0) {", "renderizzaConversazioni();", "return;", "conversazioneAttivaId = null;"),
    "avvio senza rete: la chat salvata sul dispositivo resta a schermo")

# --- L'invio: le ricariche che chiede lui si fanno, e una riscrittura mai partita rimette tutto a posto ---
invio = blocco("chat-invio.js", "async function inviaMessaggio(") or ""
ver("async function inviaMessaggio(testo, files, troncaDa, testoOriginale, righeTolte, dallaFila = false) {" in SRC["chat-invio.js"], "inviaMessaggio riceve le righe tolte dalla riscrittura")
ricariche = re.findall(r"apriConversazione\(conversazioneAttivaId([^)]*)\)", invio)
ver(len(ricariche) >= 4 and all(x == ", true" for x in ricariche), "ogni ricarica chiesta dall'invio dice che e' sua (prima non veniva fatta)", ricariche)
torna = blocco("chat-invio.js", "const tornaComEra = async (") or ""
ver(ordine(torna, "await apriConversazione(conversazioneAttivaId, true);", "if (!rigaUtente?.isConnected || !righeTolte?.length) return;", "rigaUtente.remove();",
           "messaggiEl.append(...righeTolte);", "aggiornaPulsantiRigenera();"), "riscrittura non partita: si ricarica dal server, e se manca la rete tornano le righe di prima")
ver(invio.count("await tornaComEra();") == 4, "la chat torna com'era in tutti e quattro i casi (rifiuto del server, allegati non partiti, rete assente, Stop da un altro dispositivo)", invio.count("await tornaComEra();"))
ver(ordine(invio, "} else if (riscrittura) {", "await tornaComEra();", f'avviso("{SENZA_RETE}", 8000);', "} else {", "rimettiNellaCasella(false, testo, lista);",
           'avviso("Niente rete: il messaggio non è partito ed è di nuovo nella casella.", 8000);'),
    "riscrittura mai partita: avviso giusto; messaggio nuovo mai partito: torna nella casella")
ver(ordine(invio, 'window.dispatchEvent(new CustomEvent("jack-risposta", { detail: dati.reply }));', "riuscito = true;", "} catch (e) {", "} finally {", "inviandoOra = false;",
           'if (riuscito && conversazioneAttivaId && messaggiEl.querySelector(".caricamento-conversazione")) {', "apriConversazione(idChat)"),
    "messaggio mandato mentre la chat si apriva: a risposta finita la chat si carica per intero")
ver('if (!conversazioneAttivaId) messaggiEl.querySelector(".caricamento-conversazione")?.remove();' in invio, "una chat nuova non si porta dietro l'avviso di quella non aperta")
segui = blocco("chat-invio.js", "async function seguiRispostaInCorso(") or ""
ver("let chatInAttesa = null;" in SRC["chat-invio.js"] and ordine(segui, "inviandoOra = true;", "chatInAttesa = convId;", "inviandoOra = false;", "chatInAttesa = null;"),
    "mentre si aspetta una risposta si sa di quale chat (cosi' un'altra chat si apre lo stesso)")
togli = blocco("chat-messaggi.js", "function rimuoviRigheDa(") or ""
ver(ordine(togli, "const tolte = [];", "r.remove();", "tolte.push(r);", "return tolte;"), "le righe tolte da una riscrittura vengono tenute da parte")
rimanda = blocco("chat-messaggi.js", "async function rimandaMessaggio(") or ""
ver(ordine(rimanda, "if (navigator.onLine === false) {", f'avviso("{SENZA_RETE}");', "return;", "files = await fileDegliAllegati(allegati);", "if (inviandoOra || !riga.isConnected) return;",
           "const tolte = rimuoviRigheDa(riga);", "return inviaMessaggio(testo.trim(), files, indice, comEra.trim(), tolte);"),
    "Reinvia/Modifica/Rigenera senza rete: non si toglie niente dallo schermo")
ver("e.message" not in rimanda, "l'avviso sugli allegati e' una frase intera (niente testo dell'errore del browser in coda)")
modifica = blocco("chat-messaggi.js", "function avviaModificaMessaggio(") or ""
ver(ordine(modifica, "await rimandaMessaggio(riga, testo, lista);", "if (riga.isConnected) { inCorso(invia, false); aggiornaStatoInvia(); }", "else anteprime.forEach((u) => URL.revokeObjectURL(u));"),
    "Modifica non partita: la casella resta com'era, con le anteprime e il tasto «Invia» attivo")

# --- Cambio password al primo accesso ---
i_pw = SRC["chat-invio.js"].find('btnNuovaPasswordOk.addEventListener("click", async () => {')
pw = (blocco("chat-invio.js", "async () => {", i_pw) if i_pw >= 0 else None) or ""
aiuto = (blocco("chat-invio.js", "const invia = async (url, corpo, generico) =>", i_pw) if i_pw >= 0 else None) or ""
ver(ordine(aiuto, "try {", "const r = await fetch(url,", "if (r.ok) return null;", "} catch {", 'return "Connessione assente: riprova.";'),
    "cambio password: senza rete torna una frase da mostrare (prima non diceva niente)")
ver(ordine(pw, "btnNuovaPasswordOk.disabled = true;", "try {", "if (emailGiaSalvata !== email) {", "emailGiaSalvata = email;", "} finally {", "btnNuovaPasswordOk.disabled = false;",
           "overlayNuovaPassword.hidden = true;"), "cambio password: il tasto si riaccende sempre e l'email gia' salvata non si rimanda")

# --- Quello che sparisce subito torna, se la richiesta non parte ---
progetto = blocco("chat-menu.js", "async function eliminaProgetto(") or ""
ver(ordine(progetto, "const prima = { progetti, conversazioni: conversazioni.map((c) => ({ ...c })) };", "if (!r.ok) {", "progetti = prima.progetti;", "conversazioni = prima.conversazioni;",
           "avviso(await erroreDa(r));"), "elimina progetto non riuscito: progetto e chat tornano com'erano")
archivia = blocco("chat-menu.js", "async function archiviaConversazione(") or ""
ver(ordine(archivia, "const eraFissata = conv.pinned;", "if (!r.ok) {", "conv.archived = !archivia;", "conv.pinned = eraFissata;", "avviso(await erroreDa(r));", "return false;"),
    "archivia non riuscito: la chat torna dov'era (anche fissata in cima)")
rinomina = blocco("chat-menu.js", "async function salvaNuovoTitolo(") or ""
ver(ordine(rinomina, "const titoloPrima = attuale.title;", "attuale.title = nuovoTitolo;", "if (!r.ok) {", "if (rimasta.title === nuovoTitolo) rimasta.title = titoloPrima;", "avviso(await erroreDa(r));"),
    "rinomina non riuscita: a schermo torna il nome di prima")
elimina = blocco("chat-menu.js", "async function eliminaConversazione(") or ""
ver(ordine(elimina, "const precedenti = conversazioni;", "if (!r.ok) {", "conversazioni = precedenti;", "avviso(await erroreDa(r));"), "elimina chat non riuscito: la chat ricompare e lo dice")

# --- Le frasi si lasciano raccogliere per la traduzione, e dove lo schermo non traduce da solo passano dalla funzione ---
for n in NOMI:
    col_rovescio = [f"{r}: {t[:50]}" for r, t in LETTO[n][1] if "`" in t]
    ver(not col_rovescio, f"{n}: nessun apice rovescio dentro le espressioni regolari (confondeva la raccolta delle frasi)", col_rovescio[:3])
    finto_commento = [f"{r}: {t[:50]}" for r, _, t in LETTO[n][0] if "/*" in t]
    ver(not finto_commento, f"{n}: nessuna stringa che sembra l'inizio di un commento (faceva saltare le frasi delle righe dopo)", finto_commento[:3])
ver("\\u201c" not in SRC["chat-menu.js"] and '"Ancora niente qui. Premi “Nuova chat” per iniziarne una protetta."' in SRC["chat-menu.js"],
    "area protetta vuota: la frase e' scritta con le virgolette vere (si puo' tradurre)")
ver('foto: "image/\\x2a",' in SRC["chat-invio.js"] and 'galleria: "image/\\x2a,video/\\x2a",' in SRC["chat-invio.js"], "tipi di file del menu «+» scritti senza la stella")
try:
    sys.dont_write_bytecode = True  # nella cartella scripts/ questa prova non lascia niente
    spec = importlib.util.spec_from_file_location("estrai_frasi_prova", str(RADICE / "scripts" / "estrai_frasi.py"))
    estrai = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(estrai)
    raccolte = set(estrai.frasi())  # legge soltanto: il file delle frasi lo scrive solo lo script lanciato a mano
except Exception as e:  # noqa: BLE001 - lo script non e' di questa prova: se cambia, lo si dice senza fallire per forza
    raccolte = None
    print("NOTA  scripts/estrai_frasi.py non si e' potuto usare:", repr(e)[:200])
if raccolte is not None:
    attese = ["Niente rete: il messaggio non è partito ed è di nuovo nella casella.", "Il messaggio non è arrivato a Jack: è di nuovo nella casella, rimandalo.",
              "Quello del computer", "Annulla (Esc)", "Ho finito: invia", "Ho finito: lascia il testo nella casella", "Non ti ho sentito: controlla il microfono e riprova.",
              "Ancora niente qui. Premi “Nuova chat” per iniziarne una protetta.", "Non riesco a caricare questa chat: controlla la connessione.", "Riprova",
              SENZA_RETE, "Connessione assente: riprova.", "Non riesco a caricare gli allegati: riprova.", "Togli {}",
              "Il testo è molto lungo: leggo solo la prima parte."]
    mancanti = [a for a in attese if a not in raccolte]
    ver(not mancanti, "la raccolta delle frasi trova quelle della chat (rete, dettatura, area protetta)", mancanti)
    # «Caricamento» da solo resta: lo sente chi usa il lettore di schermo, sulle righe chiare che si muovono.
    brutte = [f for f in raccolte - {"Caricamento"} if f.startswith(("Errore", "Caricament", "Un istante", "Sto svegliando", "Invio…"))]
    ver(not brutte, "niente «Errore», «Caricamento» e «Sto svegliando Jack» fra le frasi di Jack", brutte)
ver(ordine(SRC["chat-base.js"], "function traduciFrase(frase) {", 'return typeof window.traduciTesto === "function" ? window.traduciTesto(frase) : frase;'),
    "traduciFrase(): la frase nella lingua dell'app (in italiano resta com'e')")
messaggio = blocco("chat-messaggi.js", "function aggiungiMessaggio(") or ""
ver(ordine(messaggio, 'const tipo = ruolo === "user" ? "utente" : "jack";', 'const nonRiuscita = ruolo === "assistant" && window.JackLimite.nonRiuscita(testo);', "if (nonRiuscita) {", "return div;"),
    "una risposta non riuscita e' una scheda di Jack, non un messaggio d'errore")
ver('inviaMessaggio(traduciFrase("Continua la tua risposta precedente esattamente da dove ti sei interrotto, senza ripetere quello che hai già scritto."), null);'
    in SRC["chat-messaggi.js"], "«riprendi» manda la frase nella lingua dell'app")
ver("traduciFrase(g).toLowerCase()" in SRC["chat-menu.js"], "«oggi» e «ieri» nella pagina dei progetti passano dalla traduzione")
esporta = blocco("chat-menu.js", "async function esportaConversazione(") or ""
ver('traduciFrase("Chat con Jack")' in esporta and 'traduciFrase("## Tu")' in esporta and "traduciFrase(`_Esportata da Jack il ${" in esporta,
    "il file esportato ha le scritte nella lingua dell'app")
ver("togli.setAttribute(\"aria-label\", `Togli ${a.nome}`);" in SRC["chat-messaggi.js"] and '"Togli " + a.nome' not in SRC["chat-messaggi.js"], "«Togli …» e' una frase intera")

# --- «Leggi ad alta voce»: il tasto fa capire che sta lavorando, e di un testo molto lungo dice che ne legge una parte ---
parla = blocco("chat-messaggi.js", "async function parlaTesto(") or ""
ferma_lettura = blocco("chat-messaggi.js", "function fermaLettura(") or ""
ver("async function parlaTesto(testo, tasto) {" in SRC["chat-messaggi.js"] and "(e) => parlaTesto(testoMostrato, e.currentTarget)" in SRC["chat-messaggi.js"]
    and ordine(parla, "window.JackAudio?.sblocca?.();", "const stesso = !!prima && prima.tasto === tasto;", "fermaLettura();", "if (stesso) return;",
               'if (pulito.length > 6000) avviso("Il testo è molto lungo: leggo solo la prima parte.");', "letturaInCorso = l;",
               'tasto?.classList.add("in-lettura", "in-carico");', "const finita = leggiPezzi(l);", 'if (letturaInCorso === l) tasto?.classList.remove("in-carico");')
    and 'l.tasto?.classList.remove("in-lettura", "in-carico");' in ferma_lettura,
    "leggi ad alta voce: il tasto toccato si accende mentre l'audio si prepara e si spegne quando la lettura finisce o si ferma")
# Sul telefono la voce suona solo se il lettore unico (audio.js) si sblocca dentro il tocco, prima di qualunque attesa.
ver(0 <= parla.find("window.JackAudio?.sblocca?.();") < parla.find("await "), "leggi ad alta voce: il lettore si sblocca nel tocco, prima di qualunque attesa")
# A pezzi: il primo corto (la voce parte subito), gli altri fino a 800 caratteri; il pezzo dopo si chiede quando parte
# quello prima. Prima si mandava tutto il testo in una volta e oltre i 4000 caratteri il server smetteva di leggere.
pezzi_lettura = blocco("chat-messaggi.js", "function pezziDaLeggere(") or ""
parte_pezzo = blocco("chat-messaggi.js", "function partePezzo(") or ""
ver("const PRIMO_PEZZO = 200, ALTRI_PEZZI = 800" in SRC["chat-messaggi.js"] and "pezzi.length ? ALTRI_PEZZI : PRIMO_PEZZO" in pezzi_lettura
    and "chiediPezzo(l, l.indice + 1);" in parte_pezzo and "testo: l.pezzi[i]" in SRC["chat-messaggi.js"],
    "leggi ad alta voce: il testo va a pezzi (il primo al massimo 200 caratteri, gli altri 800) e il pezzo dopo si chiede mentre suona quello prima")
css = (STATIC / "stile-chat.css").read_text(encoding="utf-8")
ver(".btn-azione-msg.in-lettura {" in css and ".btn-azione-msg.in-carico {" in css and "@keyframes lettura-in-arrivo" in css, "leggi ad alta voce: il tasto acceso ha il suo stile")

# --- Niente nomi di marche di AI nei file della chat (nemmeno nei commenti: i file si leggono dal browser) ---
marche = re.compile(r"claude|chatgpt|\bgpt\b|gpt-|gemini|grok|openai|anthropic|llama|mistral|copilot|deepseek", re.I)
# Anche i file della voce che la chat carica: l'altoparlante, il microfono, la Sfera, la voce, la chiamata.
for n in [*NOMI, "chat.html", "stile-chat.css", "audio.js", "ascolto.js", "puntini-voce.js", "voce.js", "quotidiano.js"]:
    testo = SRC[n] if n in SRC else (STATIC / n).read_text(encoding="utf-8")
    trovate = [f"{i + 1}: {r.strip()[:70]}" for i, r in enumerate(testo.split("\n")) if marche.search(r)]
    ver(not trovate, f"{n}: nessun nome di marche di AI", trovate[:3])

# --- /chat?...: nessun parametro dell'indirizzo fa partire un messaggio da solo ---
parametri = sorted(set(re.findall(r'\.get\("(\w+)"\)', "\n".join(SRC[n] for n in NOMI if n != "chat-invio.js"))) & {"c", "testo", "scrivi", "chiamata", "account", "messaggio", "q"})
ver(set(parametri) <= {"c", "testo", "account"}, "dall'indirizzo si leggono solo ?c=, ?testo= e ?account=", parametri)
i_testo = avvio.find('.get("testo")')
pezzo = avvio[i_testo:avvio.find("if (salvato) {", i_testo)]
ver(i_testo > 0 and "casella.value = daScrivere.slice(0, 500);" in pezzo and "inviaMessaggio" not in pezzo and "history.replaceState" in pezzo,
    "?testo=: al massimo 500 caratteri, solo nella casella, mai mandato da solo")
pagina = (STATIC / "chat.html").read_text(encoding="utf-8")
ver("Jack è un'IA e può sbagliare. Controlla le informazioni importanti." in pagina, "la riga sotto la casella («Jack è un'IA e può sbagliare») c'e' ancora")
ordine_file = [pagina.find(f'src="/static/{n}"') for n in NOMI]
ver(all(p > 0 for p in ordine_file) and ordine_file == sorted(ordine_file), "chat.html carica i cinque file della chat nell'ordine giusto (base, menu, messaggi, invio, avvio)")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
