"""Correzioni del 20/12/2026 alle frasi che restavano in italiano per chi usa Jack in un'altra lingua, nei file della
pagina della chat:
- i pulsanti dentro i messaggi («Copia», «Lavagna», «Copia link», «Condividi», «Copiato») - static/markdown.js: il
  traduttore della pagina (static/lingua.js) salta apposta tutto cio' che sta dentro una risposta, quindi qui le
  scritte si traducono a mano con traduciTesto();
- lo stato dei lavori in sottofondo («Finito · 3 min») - static/lavori.js;
- le frasi che Jack dice a voce («Il codice te l'ho scritto in chat.», «Ti porto a…», il saluto della chiamata) -
  static/voce.js, static/quotidiano.js;
- il benvenuto dopo la configurazione e l'errore dell'aggiornamento dell'app: due frasi unite in un solo pezzo di
  testo, che il traduttore non riconosceva - static/configurazione.js, static/app-nuova.js.
Ogni frase data al traduttore deve essere nell'elenco delle frasi da tradurre (static/lingue/_frasi.json); quelle di
markdown.js, che scripts/estrai_frasi.py non legge, devono esistere anche in un altro file, se no alla prossima
rigenerazione del dizionario sparirebbero. Niente browser: si leggono gli script."""
import os, pathlib, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe (qui non si importa l'app, ma la regola e' la stessa per tutti).
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
import importlib.util, json, re

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


leggi = lambda nome: (RADICE / "static" / nome).read_text(encoding="utf-8")  # noqa: E731
md, lavori, voce, quot, conf, nuova = (leggi(f) for f in ("markdown.js", "lavori.js", "voce.js", "quotidiano.js", "configurazione.js", "app-nuova.js"))
DIZIONARIO = set(json.loads((RADICE / "static" / "lingue" / "_frasi.json").read_text(encoding="utf-8")))
TR = 'const tr = (frase) => (window.traduciTesto ? window.traduciTesto(frase) : frase);'

# ---------------------------------------------------------------- i pulsanti dentro i messaggi (markdown.js)
ver(TR in md, "markdown.js traduce a mano le sue scritte (in italiano restano come sono)")
frasi_md = set(re.findall(r'\btr\("((?:[^"\\]|\\.)*)"\)', md))
ver({"Copia", "Lavagna", "Copia link", "Copiato ✓", "Condividi", "Apri nella lavagna", "Codice"} <= frasi_md, "le scritte dei pulsanti passano tutte dal traduttore", sorted(frasi_md))
ver(frasi_md <= DIZIONARIO, "e sono tutte nell'elenco delle frasi da tradurre", sorted(frasi_md - DIZIONARIO))
ver(re.findall(r'\.(?:textContent|title|placeholder|ariaLabel) = "([^"]*[A-Za-zÀ-ÿ]{2}[^"]*)"', md) == [],
    "nessuna scritta fissa in italiano messa a mano dentro i messaggi", re.findall(r'\.(?:textContent|title) = "([^"]*)"', md))
for riga in ['copia.textContent = tr("Copia link");', 'copia.textContent = tr("Copiato ✓");', 'condividi.textContent = tr("Condividi");',
             'btn.textContent = tr("Copia");', 'lav.textContent = tr("Lavagna");', 'lingua.textContent = window.nomeBlocco(linguaggio);',
             'window.nomeBlocco = (linguaggio) => (daCopiare(linguaggio) ? tr("Testo") : linguaggio || tr("Codice").toLowerCase());',
             'btn.textContent = (window.LINGUA_APP || "it") === "it" ? "Copiato!" : tr("Copiato ✓");',
             'lav.title = (window.LINGUA_APP || "it") === "it" ? "Apri nella lavagna: modificalo, chiedi a Jack di cambiarne un pezzo, scaricalo" : tr("Apri nella lavagna");']:
    ver(riga in md, "pulsante tradotto: " + riga[:60])
ver(md.count('setTimeout(() => (copia.textContent = tr("Copia link")), 1800);') == 1 and md.count('setTimeout(() => (btn.textContent = tr("Copia")), 1800);') == 1,
    "dopo «Copiato» il pulsante torna alla scritta tradotta, non a quella italiana")

# markdown.js non viene letto da chi raccoglie le frasi: quelle scritte devono esistere anche altrove.
estrattore = RADICE / "scripts" / "estrai_frasi.py"
if estrattore.exists():
    spec = importlib.util.spec_from_file_location("estrai_frasi_per_test", estrattore)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)  # definisce solo funzioni: il file delle frasi lo scrive solo se lanciato a mano
    ESTRATTE = set(modulo.frasi())
    ver(frasi_md <= ESTRATTE, "le scritte dei pulsanti esistono anche in un altro file (alla prossima rigenerazione del dizionario restano)",
        sorted(frasi_md - ESTRATTE))
else:
    ESTRATTE = None
    print("OK   (scripts/estrai_frasi.py non c'e': salto il controllo sulla rigenerazione del dizionario)")

# ---------------------------------------------------------------- ogni lingua nel suo alfabeto, e i prezzi in euro (22/12)
# Il traduttore automatico a volte cambiava alfabeto (marathi in greco, bengalese in tamil, una parola russa in una frase
# araba) o moneta («da 49 €» era diventato «fra 49 kr» in norvegese e «R$ 5» in portoghese).
if (RADICE / "scripts" / "traduci_lingue.py").exists():
    sys.path.insert(0, str(RADICE / "scripts"))
    import traduci_lingue
    ver(traduci_lingue.lettere_estranee("mr", "Περισσότερος", "Più tempo") and traduci_lingue.lettere_estranee("ar", "كلمة слово", "x")
        and not traduci_lingue.lettere_estranee("ja", "Jackの再保存ー", "x") and not traduci_lingue.lettere_estranee("de", "größer", "x"),
        "le lettere di un altro alfabeto si riconoscono")
    ver(traduci_lingue.sbagliata("ur", "می‌توانید با Google هم وارد شوید.", "x") and not traduci_lingue.sbagliata("ur", "آپ Google سے بھی داخل ہو سکتے ہیں۔", "x")
        and traduci_lingue.sbagliata("ru", "Бо ніяких кредитів", "x") and traduci_lingue.sbagliata("sk", "PC sa znova nepřipojí", "x") and not traduci_lingue.sbagliata("cs", "PC se znovu nepřipojí", "x"),
        "le frasi finite nella lingua sorella (persiano in urdu, ucraino in russo) si riconoscono")
    ver(traduci_lingue.sbagliata("el", "Μεγάλα δεltία", "x") and traduci_lingue.sbagliata("bn", "কমpiউটার", "x") and not traduci_lingue.sbagliata("ar", "أجهزة Mac وiPad", "x")
        and not traduci_lingue.sbagliata("ja", "Jackはwebで調べます", "x") and not traduci_lingue.sbagliata("el", "Ο Jack στο iPhone", "x"), "e anche le parole con due alfabeti dentro")
    ver(traduci_lingue.sbagliata("pa", "ਾਨੂੰ ਲਿਖੋ", "Scrivici") and traduci_lingue.sbagliata("bn", "কোোটেশন", "Preventivo") and not traduci_lingue.sbagliata("pa", "ਸਾਨੂੰ ਲਿਖੋ", "Scrivici")
        and not traduci_lingue.sbagliata("ml", "{0}-ാമത്തെ ⚠️", "{0}° ⚠️"), "una parola indiana non comincia con un segno vocalico e non lo ha doppio (22/12/2026: 13 frasi)")
    ver(traduci_lingue.sbagliata("de", "7 Tage gratis ohne Karte.", "14 giorni gratis senza carta.") and traduci_lingue.sbagliata("lv", "2022. gada 22. decembris", "22 dicembre 2026")
        and not traduci_lingue.sbagliata("bn", "কার্ড ছাড়াই ১৪ দিন ফ্রি।", "14 giorni gratis senza carta.") and not traduci_lingue.sbagliata("fr", "5\u202f000 caractères au maximum.", "Al massimo 5000 caratteri.")
        and not traduci_lingue.sbagliata("sw", "Tunafungua saa 2 usiku.", "Apriamo alle 20."), "un numero cambiato si riconosce, anche con altre cifre; le ore no (22/12/2026: 22 frasi)")
    frase = "Le tue chat le vedi solo tu, e non le vendiamo."
    ver(traduci_lingue.sbagliata("he", frase, frase) and traduci_lingue.sbagliata("fr", frase, frase) and not traduci_lingue.sbagliata("es", "Chat con Jack", "Chat con Jack")
        and not traduci_lingue.sbagliata("ru", "Toque no microfone e fale", "Toque no microfone e fale") and not traduci_lingue.sbagliata("he", "Jack Team", "Jack Team"),
        "una frase rimasta in italiano si riconosce, i nomi e le frasi gia' in un'altra lingua no")
    frase, inglese = next((f, x) for f, x in traduci_lingue._leggi("en").items() if x != f and len(x.split()) > 6 and x.isascii() and "Jack" not in x and "{" not in f)
    ver("inglese" in traduci_lingue.sbagliata("hu", inglese, frase) and "inglese" not in traduci_lingue.sbagliata("en", inglese, frase),
        "...e nemmeno una rimasta in inglese (24/12/2026: dieci in ungherese)")
    ver(traduci_lingue._salva_il_salvabile('{"0": "uno", "1": "due \\"sì\\"", "2": "tre" rotto", "3": "quattro {0}", "4": "cin') == {"0": "uno", "1": 'due "sì"', "3": "quattro {0}"},
        "di una risposta rotta a meta' si tengono le frasi intere")
    ver(traduci_lingue.sbagliata("no", "Fra 49 kr per måned.", "Da 49 € al mese.") and not traduci_lingue.sbagliata("ja", "月額49ユーロから", "Da 49 € al mese.")
        and traduci_lingue.sbagliata("pl", "Jack Team za 49 € miesięcznie.", "Jack Team, da 49 € al mese.") and traduci_lingue.sbagliata("ja", "月額49ユーロ", "Da 49 € al mese.")
        and not traduci_lingue.sbagliata("pl", "Od 49 € miesięcznie.", "Da 49 € al mese.") and not traduci_lingue.sbagliata("fr", "une maison de 200 000 €", "una casa da 200.000 € e dimmi"),
        "un prezzo in euro finito in un'altra moneta, o rimasto senza il «da», si riconosce")
    ver(traduci_lingue.sbagliata("fa", "جک کار می‌کند", "Jack lavora") and traduci_lingue.sbagliata("he", "שג'ייק עובד", "Jack lavora") and traduci_lingue.sbagliata("ru", "Джека", "di Jack")
        and not traduci_lingue.sbagliata("hi", "प्रोजेक्ट Jack", "Progetto di Jack") and not traduci_lingue.sbagliata("bn", "জ্যাকেট", "Giacca di Jack")
        and traduci_lingue.sbagliata("fr", "Jack Équipe", "Jack Team"), "«Jack» e «Jack Team» si scrivono sempre cosi', con qualunque alfabeto (in persiano «جک» e' una barzelletta)")
    ver(traduci_lingue.sbagliata("vi", "Câu đố:", "x" * 90) and not traduci_lingue.sbagliata("zh", "x" * 20, "x" * 90), "una traduzione tagliata a meta' si riconosce")
    nomi = {"Elimina": "Delete", "Impostazioni": "Settings", "Privacy e sicurezza": "Privacy & Security", "Tu vivi.": "You live."}
    note = traduci_lingue._note({"0": "Tocca «Elimina» in Impostazioni › Privacy e sicurezza.", "1": "Ciao", "2": "Tu guidi."}, nomi)
    ver(all(x in note["0"] for x in ("«Elimina» is «Delete»", "«Impostazioni» is «Settings»", "«Privacy e sicurezza» is «Privacy & Security»"))
        and "1" not in note and "You live." in note["2"], "chi traduce sa come si chiamano sullo schermo i pulsanti nominati nella frase", note)
    ver("The free plan «Gratis» is called «Free»." in traduci_lingue._note({"0": "Torna a Gratis"}, {"Gratis": "Free"})["0"], "e come si chiama li' il piano gratuito")
    ver(traduci_lingue.TONO.keys() <= traduci_lingue.LINGUE.keys() and "«ты», in every sentence" in traduci_lingue.ISTRUZIONI.format(lingua="Russian", tono=": «ты», in every sentence"),
        "chi traduce sa se in quella lingua Jack da' del tu o del Lei")
    ver(traduci_lingue.sbagliata("fr", "Vos conversations restent les vôtres.", "Le tue chat restano tue.") and traduci_lingue.sbagliata("fa", "تو تصمیم می‌گیری", "Decidi tu")
        and traduci_lingue.sbagliata("de", "Das können Sie ändern.", "Puoi cambiarlo.") and not traduci_lingue.sbagliata("de", "Sie bleiben in deinem Konto.", "Restano nel tuo account.")
        and not traduci_lingue.sbagliata("fr", "Vous êtes plusieurs ? Votre Team est prêt.", "Siete in tanti? Il vostro Team è pronto, e lo vedi tu.")
        and not traduci_lingue.sbagliata("fr", "Écris « je vous envoie le devis » et Jack le prépare.", "Scrivi «le mando il preventivo» e Jack lo prepara per te."),
        "il Lei dove Jack da' del tu (o il contrario) si riconosce, il «voi» e le frasi tra virgolette no")
    CONSENSI = [f for f in DIZIONARIO if f.endswith(" i «Termini» e l'«Informativa privacy».")]
    ver(len(CONSENSI) == 2, "ingresso: le due frasi sui termini stanno nell'elenco intere, coi link tra «»", CONSENSI)
    strane, latine, citati, piano, spezzate, slogan, ore = {}, {}, {}, {}, [], [], []
    # I pulsanti di Windows, di macOS e dei telefoni nominati nelle istruzioni: nella pagina di un'altra lingua non restano in italiano
    di_sistema = {"PC protetto", "Ulteriori informazioni", "Esegui comunque", "Installa", "Installa app", "Installa comunque", "Altri dettagli", "Mantieni", "Mostra altro",
                  "Mantieni comunque", "App non installata", "installare app sconosciute", "Impostazioni di Sistema", "Apri comunque", "Aggiungi al Dock", "Abilita", "Sì"}
    for codice in traduci_lingue.LINGUE:
        D = traduci_lingue._leggi(codice) if codice != "it" else {}
        if D:
            spezzate += [f"{codice}: {D.get(f)}" for f in CONSENSI if len(re.split("[«»]", D.get(f, ""))) != 5]
            intero = ("" if codice in ("ja", "zh") else " ").join((D["Tu vivi."], D["Jack lavora."]))
            slogan += [codice] if (D["Tu vivi. Jack lavora."], D["Jack · Tu vivi. Jack lavora."]) != (intero, "Jack · " + intero) else []
            ore += [codice] if D["Stasera"] == D["Stanotte"] else []
        for frase, testo in D.items():
            if traduci_lingue.sbagliata(codice, testo, frase):
                strane.setdefault(codice, []).append(frase[:40])
            if re.search(r"[a-zà-ÿ]{3}", frase) and traduci_lingue.senza_alfabeto(codice, testo):
                latine.setdefault(frase, []).append(codice)
            if re.search(r"\bGratis\b", frase) and not re.match(r"Gratis (?:fino al|per)|Gratis, con 7", frase):
                suo = D["Gratis"]
                piano.setdefault(codice, [suo]).extend(frase[:40] for altro in {"Gratis", "Free"} - {suo} if re.search(rf"(?<![A-Za-z]){altro}(?![a-z])", testo))
            for nome in di_sistema.intersection(re.findall(r"«([^«»]+)»", frase)):
                if re.search(rf"[«„“”「\"]\s*{re.escape(nome)}\s*[»“”」\"]", testo):
                    citati.setdefault(codice, []).append(f"{nome}: {frase[:40]}")
    ver(not spezzate, "ingresso: in ogni lingua la frase sui termini tiene i suoi due link", spezzate)
    ver(not slogan, "lo slogan e' lo stesso dappertutto: in testa, in fondo alla pagina e nel titolo (22/12/2026: due versioni in 16 lingue)", slogan)
    ver(not ore, "«Stasera» e «Stanotte» accanto all'orologio non sono la stessa parola", ore)
    ver(len(piano) == 49 and all(len(v) == 1 for v in piano.values()), "il piano gratuito si chiama in un modo solo in ogni lingua", {c: v for c, v in piano.items() if len(v) > 1})
    ver(not citati, "nessun pulsante di Windows o del telefono e' rimasto in italiano dentro un'istruzione tradotta", citati)
    ver(not strane, "nessuna traduzione in un altro alfabeto, con un'altra moneta, tagliata, con «Jack» scritto diverso o con l'altro tono", {c: (len(f), f[:3]) for c, f in strane.items()})
    # Le frasi corte senza una lettera di casa: i nomi («WhatsApp», «Jack Code») restano cosi' in tante lingue, le altre no.
    corte = [c for lingue in latine.values() if len(lingue) <= 10 for c in lingue]
    troppe = {c: corte.count(c) for c in set(corte) if corte.count(c) > 25}
    ver(not troppe, "nessuna lingua con tante frasi corte rimaste in italiano (22/12/2026: 117 in ebraico)", troppe)
ver(not any("&#" in f for f in DIZIONARIO), "nell'elenco le frasi sono come si vedono sulla pagina («l'uso», non «l&#x27;uso»)")


def tradotta(frase: str, dove: str) -> None:
    ver(frase in DIZIONARIO and (ESTRATTE is None or frase in ESTRATTE), f"{dove}: «{frase[:70]}» e' tra le frasi da tradurre")


# ---------------------------------------------------------------- lo stato dei lavori (lavori.js)
m = re.search(r"const NOMI = \{(.*?)\};", lavori)
nomi = dict(re.findall(r'(\w+): "([^"]+)"', m.group(1))) if m else {}
ver(set(nomi) == {"in_corso", "fatto", "fallito", "fermato", "interrotto", "attesa", "pausa"} and set(nomi.values()) <= DIZIONARIO,
    "lavori: i nomi degli stati sono tra le frasi da tradurre", nomi)
ver(TR in lavori and "`${tr(NOMI[l.stato] || l.stato)} · ${durata(l)}`" in lavori and "`${NOMI[l.stato] || l.stato} ·" not in lavori,
    "lavori: lo stato si traduce prima di unirlo alla durata («Finito · 3 min»)")

# ---------------------------------------------------------------- le frasi dette a voce (voce.js, quotidiano.js)
ver(TR in voce and 'nuove.push(tr("Il codice te l\'ho scritto in chat."));' in voce and "mp3(tr(`Ti porto a ${dove}.`))" in voce,
    "voce: le due frasi fisse si dicono nella lingua dell'app")
ver('nuove.push("Il codice te l\'ho scritto in chat.")' not in voce and "mp3(`Ti porto a ${dove}.`)" not in voce, "voce: non restano le versioni solo in italiano")
tradotta("Il codice te l'ho scritto in chat.", "voce")
tradotta("Ti porto a {}.", "voce")
ver('const tr = (s) => (window.traduciTesto ? window.traduciTesto(s) : s);' in quot
    and 'if (!testo) return tr("Ciao, sono Jack. Dimmi pure.");' in quot and 'return `${tr("Ciao, sono Jack.")} ${testo}`;' in quot,
    "chiamata: il saluto si dice nella lingua dell'app (il messaggio resta com'e')")
tradotta("Ciao, sono Jack.", "chiamata")
tradotta("Ciao, sono Jack. Dimmi pure.", "chiamata")

# ---------------------------------------------------------------- due frasi, due pezzi di testo
ver('"Ecco qualche idea per cominciare. Oppure scrivigli quello che vuoi."]),' in conf and '+ "Ecco qualche idea per cominciare.' not in conf
    and "[provaInCorso && (account.vendita_aperta ? `Ti abbiamo regalato Plus per ${giorniProva} giorni, Jack Code compreso: l'ultimo giorno scegli se restare su Plus o tornare a Gratis. `" in conf and "poi torni a Gratis, senza pagare niente. `)," in conf,
    "benvenuto: la frase della prova e quella delle idee sono due pezzi di testo separati, non una frase unita")
ver('sotto && h("p", { class: "conf-sotto" }, sotto)' in conf
    and "for (const f of figli.flat()) if (f !== null && f !== undefined && f !== false) el.append(f);" in conf,
    "benvenuto: il sottotitolo accetta piu' pezzi di testo (e salta quello della prova quando non c'e')")
tradotta("Ecco qualche idea per cominciare. Oppure scrivigli quello che vuoi.", "benvenuto")
tradotta("Ti abbiamo regalato Plus per {} giorni, Jack Code compreso: l'ultimo giorno scegli se restare su Plus o tornare a Gratis.", "benvenuto")
ver('testo.textContent = e?.message || "Non sono riuscito a scaricarlo.";\n        testo.append(" ", "Riprova tra poco.");' in nuova
    and '+ " Riprova tra poco."' not in nuova,
    "aggiornamento dell'app: l'errore e «Riprova tra poco.» sono due pezzi di testo separati")
tradotta("Non sono riuscito a scaricarlo.", "aggiornamento dell'app")
tradotta("Riprova tra poco.", "aggiornamento dell'app")

# ---------------------------------------------------------------- senza rete: la frase di Jack, non quella del browser
ascolto, lavagna = leggi("ascolto.js"), leggi("lavagna.js")
ver(voce.count('throw new Error("Connessione assente: riprova tra poco.");') == 1 and "if (r.ok) return await r.blob();" in voce,
    "voce: senza rete (anche a meta' audio) si dice «Connessione assente», non «Failed to fetch»")
ver('throw new Error("Connessione assente: riprova tra poco.");' in ascolto, "microfono: senza rete si dice «Connessione assente»")
ver('}).catch(() => { throw new Error("Connessione assente: riprova."); });' in lavagna, "lavagna: senza rete si dice «Connessione assente»")
tradotta("Connessione assente: riprova tra poco.", "senza rete")
tradotta("Connessione assente: riprova.", "senza rete")
ver('.catch(() => window.avviso?.("Connessione assente: riprova tra poco.", 6000));' in voce,
    "voce: scegliere una voce senza rete non lascia un errore non gestito, e lo si dice")

# ---------------------------------------------------------------- le scritte degli script dentro le pagine (22/12)
# Fino al 22/12/2026 la raccolta saltava gli script scritti dentro le pagine e ogni frase che comincia con «WhatsApp»: le
# istruzioni della pagina Scarica e la forza della password erano in italiano in tutte le lingue.
scarica, dispositivi = leggi("scarica.html"), leggi("sito-dispositivi.js")
for frase in ("Apri il file «Jack.exe» che hai scaricato.", "Apri «{}» in Safari (con gli altri browser non funziona).", "Sul computer apri «{}/scarica» e tocca «{}»."):
    tradotta(frase, "Scarica")
for frase in ("Debole", "Ottima", "Ancora {} caratteri"):
    tradotta(frase, "ingresso")
tradotta("WhatsApp, i tuoi file, i tuoi programmi e Paint. Da Plus in su, con Jack installato sul computer.", "Aiuto")
tradotta("{}% usato questa settimana", "pagina Piano del Team")
sistemi = (re.search(r"const SISTEMI = \{.*?\n  \};", scarica, re.S) or [""])[0]
ver(sistemi.count("«") > 30 and "<b>" not in sistemi and "<kbd>" not in sistemi, "Scarica: ogni istruzione e' una frase intera, non pezzetti divisi dal grassetto")
ver('<ol class="passi" data-no-traduci>${passi.map((p) => `<li><span>${frase(p)}</span></li>`)' in scarica and "window.traduciTesto || String" in scarica,
    "Scarica: l'istruzione si traduce intera, e solo dopo i nomi vanno in grassetto")
ver("frase = T(testo)" in dispositivi and 'T(s.detto).split(" ")' in dispositivi and dispositivi.count('"Scrivi a Jack…"') == 1,
    "Funzioni: gli esempi che compaiono una lettera alla volta si traducono prima, interi")
IN_FONDO = "Jack è un'intelligenza artificiale e può sbagliare. Prezzi in euro, IVA inclusa."
tradotta(IN_FONDO, "in fondo alle pagine")
# Una frase tagliata a pezzi dai link («… e l'») non e' nell'elenco e resta in italiano in tutte le lingue: il 22/12/2026
# succedeva nel modulo di iscrizione. Qui si leggono le scritte di ogni pagina, come fa lingua.js.
from html.parser import HTMLParser  # noqa: E402
MODELLI = [re.compile("(.+?)".join(map(re.escape, f.split("{}")))) for f in DIZIONARIO if "{}" in f]


class Scritte(HTMLParser):
    VUOTI = set("br img input meta link hr source path circle rect line ellipse polyline polygon use".split())

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pila, self.ignote = [], set()

    def handle_starttag(self, tag, attributi):
        if tag not in self.VUOTI:
            self.pila.append((tag, tag in ("script", "style", "pre", "code", "textarea") or "data-no-traduci" in dict(attributi)))

    def handle_endtag(self, tag):
        for i in range(len(self.pila) - 1, -1, -1):
            if self.pila[i][0] == tag:
                del self.pila[i:]
                break

    def handle_data(self, testo):
        t = " ".join(testo.split())
        nome = re.fullmatch(r"© \d{4} Jack|@?Jack|\{\{\w+\}\}|[\w-]+\.(?:pdf|docx)|[A-Z0-9]{1,5}|[^A-Za-zÀ-ÖØ-öø-ÿ]*", t)
        if not nome and not any(salta for _, salta in self.pila) and t not in DIZIONARIO and not any(m.fullmatch(t) for m in MODELLI):
            self.ignote.add(t)


ignote = {}
for f in sorted((RADICE / "static").glob("*.html")):
    if f.name not in ("privacy.html", "termini.html", "cookie.html", "vendita.html", "note-legali.html"):  # le pagine legali restano in italiano
        lettore = Scritte()
        lettore.feed(f.read_text(encoding="utf-8"))
        ignote.update({f.name: sorted(lettore.ignote)} if lettore.ignote else {})
ver(not ignote, "ogni scritta di ogni pagina e' nell'elenco delle frasi: nessuna resta in italiano nelle altre lingue", ignote)
ingresso = leggi("login.html")
ver(ingresso.count("data-no-traduci data-frase>") == 2 and "window.traduciTesto?.(intera)" in ingresso, "ingresso: le frasi coi link si traducono intere")
unite = [f.name for f in [*(RADICE / "static").glob("sito*.html"), RADICE / "static" / "scarica.html"] if f"<!--/DATI_TITOLARE--> · <span>{IN_FONDO}</span>" not in f.read_text(encoding="utf-8")]
ver(not unite, "in fondo alle pagine l'avviso sta per conto suo: attaccato all'anno o al nome del titolare non si riconosceva piu'", unite)

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
