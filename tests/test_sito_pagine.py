"""Le pagine del sito (/scopri/...): si aprono tutte, l'anteprima dei link ha l'indirizzo vero del sito, sono nella
mappa per i motori di ricerca, il piè di pagina porta a tutte, e nessuna nomina i fornitori di IA. Ogni frase legata a
qualcosa da accendere (pagamenti, posta, accesso con Google...) si legge solo quando e' accesa davvero, e in nessun caso
resta in pagina un segnaposto o un'etichetta aperta a meta'. Niente servizi veri.
In fondo, sulla PAGINA VERA in un browser senza finestra: le frasi d'esempio finiscono nella casella e restano da parte
per Jack, e su un telefono la pagina Scarica non propone programmi per Windows. Se non c'e' Chrome o Edge quella parte
viene SALTATA e lo dice. Per saltarla apposta: JACK_SENZA_BROWSER=1."""
import html, os, pathlib, re, shutil, subprocess, sys, tempfile
from html.parser import HTMLParser
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="https://jack.esempio", INDIRIZZO_APP_PUBBLICATE="",
                  SUPPORTO_EMAIL="", GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", MICROSOFT_CLIENT_ID="", MICROSOFT_CLIENT_SECRET="",
                  APPLE_CLIENT_ID="", FIREBASE_SERVICE_ACCOUNT="", POLLINATIONS_API_KEY="", MISTRAL_API_KEY="")
from fastapi.testclient import TestClient
from app import accesso_esterno, config, connettori, main, notifiche_app, pagamenti, rotte_scarica
from app.rotte_scarica import PAGINE_SITO

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


c = TestClient(main.app, follow_redirects=False)
mappa = c.get("/sitemap.xml").text
indirizzi = ["/scopri"] + [f"/scopri/{p}" for p in PAGINE_SITO] + ["/scarica"]
for ind in indirizzi:
    r = c.get(ind)
    t = r.text
    ver(r.status_code == 200 and "<title>" in t, f"{ind} si apre", r.status_code)
    ver("{{SITO}}" not in t and 'og:image" content="https://jack.esempio/static/sito-img/anteprima.png"' in t,
        f"{ind}: l'anteprima del link ha l'indirizzo intero del sito")
    ver(f"<loc>https://jack.esempio{ind}</loc>" in mappa, f"{ind} e' nella mappa del sito")
    ver('src="/static/lingua.js"' in t and 'id="lingua-sito"' in t, f"{ind}: si traduce e si sceglie la lingua")
    for link in ("/scopri/sicurezza", "/scopri/aiuto", "/scopri/novita", "/scopri/artigiani", "/scopri/studenti"):
        if link not in t:
            ver(False, f"{ind}: il piè di pagina porta a {link}")
    visibile = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", t, flags=re.S))
    nomi = [n for n in ("Claude", "Anthropic", "Gemini", "OpenAI", "GPT", "Grok", "Mistral", "Groq", "OpenRouter") if re.search(rf"\b{n}\b", visibile)]
    ver(not nomi, f"{ind}: nessun nome di fornitori di IA", nomi)
# Le foto top: il sito le promette solo quando sono accese davvero (chiave e modello).
from app import piani
vera = piani.foto_qualita_attive
for accese in (False, True):
    piani.foto_qualita_attive = lambda: accese
    viste = [p for p in PAGINE_SITO if "foto top" in c.get(f"/scopri/{p}").text.lower() and p != "novita"]
    ver(set(viste) == ({"piani", "aiuto", "attivita"} if accese else set()), f"foto top {'accese' if accese else 'spente'}: il sito dice il vero", viste)
piani.foto_qualita_attive = vera
ver(c.get("/scopri/niente").status_code == 404, "una pagina che non c'e' risponde 404")
ver(c.get("/static/sito-img/anteprima.png").status_code == 200, "l'immagine dell'anteprima c'e'")

# ---------------------------------------------------------------- titoli, indirizzi, testata
pagine = {ind: c.get(ind).text for ind in indirizzi}
titoli = {ind: html.unescape(re.search(r"<title>(.*?)</title>", t)[1]) for ind, t in pagine.items()}
ver(len(set(titoli.values())) == len(titoli) and all("Jack" in x and len(x) <= 70 for x in titoli.values()),
    "ogni pagina ha il suo titolo, con «Jack» e che sta intero nei risultati di ricerca", titoli)
ver(all(f'<link rel="canonical" href="https://jack.esempio{ind}">' in t and f'og:url" content="https://jack.esempio{ind}"' in t and t.count("<h1") == 1
        for ind, t in pagine.items()), "ogni pagina dice ai motori di ricerca il suo indirizzo, e ha un titolo grande solo")
for ind, t in pagine.items():
    testa = t[:t.index("</head>")]
    ver('classList.add("js")' in testa and '"jack-tessera"' in testa and 'class="pieno solo-nuovi" href="/?modo=registrati"' in t
        and 'class="accedi solo-nuovi" href="/?modo=accedi"' in t and 'class="pieno solo-miei" href="/"' in t,
        f"{ind}: chi e' nuovo trova «Prova Jack», chi ha gia' Jack lo apre")
versioni = {}
for t in pagine.values():
    for nome, v in re.findall(r'/static/([\w./-]+\.(?:js|css))\?v=(\d+)', t):
        versioni.setdefault(nome, set()).add(v)
ver("sito.css" in versioni and "sito.js" in versioni and all(len(v) == 1 for v in versioni.values()), "stili e script hanno lo stesso numero in tutte le pagine", versioni)
css = c.get("/static/sito.css").text
ver("html:not(.mio) .solo-miei, .mio .solo-nuovi { display: none !important; }" in css and "text-wrap: balance" in css
    and re.search(r"\.testata-pag \{[^}]*overflow-x: clip", css), "testata: si vede solo la parte giusta, e niente esce di lato")

# ---------------------------------------------------------------- le pagine per mestiere: frasi da toccare, ognuna la sua
segnaposti, sezioni = [], []
for p in ("artigiani", "professionisti", "studenti", "attivita"):
    t = pagine[f"/scopri/{p}"]
    frasi = [html.unescape(f) for f in re.findall(r'<button type="button"[^>]*? data-chiedi="([^"]+)"', t)]
    ver(len(frasi) >= 5 and len(set(frasi)) == len(frasi) and all(f == f.strip() and len(f) <= 200 for f in frasi) and t.count("data-chiedi=") == len(frasi),
        f"/scopri/{p}: le frasi d'esempio sono pulsanti veri", frasi)
    segnaposti.append(html.unescape(re.search(r'id="primo-testo"[^>]*? placeholder="([^"]+)"', t)[1]))
    sezioni += [html.unescape(re.sub(r"<[^>]+>", " ", x)) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", t, re.S)][:2]
ver(len(set(segnaposti)) == 4 and all(re.fullmatch(r"Es\. «.{8,60}»", s) for s in segnaposti), "nella casella un esempio del suo mestiere", segnaposti)
ver(len(set(sezioni)) == 8, "i titoli delle sezioni parlano a quel mestiere, mai due uguali", sezioni)

# ---------------------------------------------------------------- gli interruttori: ogni frase solo quando e' vera
NOMI = ("top", "profondo", "vendita", "google", "apple", "posta", "supporto", "archivio", "gradini", "posti", "chiamata")
veri = rotte_scarica.interruttori
ver(set(veri()) == set(NOMI) and not any(veri().values()), "senza chiavi e' tutto spento", veri())


class Etichette(HTMLParser):
    """Le etichette si chiudono tutte, nell'ordine giusto: una frase tolta a meta' romperebbe la pagina."""
    SOLE = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self, testo):
        super().__init__()
        self.aperte, self.male = [], []
        self.feed(testo)
        self.close()
        self.male += [f"mai chiusa: {x}" for x in self.aperte]

    def handle_starttag(self, nome, _):
        if nome not in self.SOLE:
            self.aperte.append(nome)

    def handle_startendtag(self, nome, _):
        pass

    def handle_endtag(self, nome):
        if self.aperte and self.aperte[-1] == nome:
            self.aperte.pop()
        else:
            self.male.append(f"</{nome}> alla riga {self.getpos()[0]}, aperte {self.aperte[-3:]}")


def con(ind, *accesi):
    rotte_scarica.interruttori = lambda: {n: n in accesi for n in NOMI}
    return c.get(ind).text


config.SUPPORTO_EMAIL = "aiuto@jack.esempio"
for accesi in ((), NOMI, *((n,) for n in NOMI)):
    male = {}
    for ind in indirizzi:
        t = con(ind, *accesi)
        resti = re.findall(r"\{\{.{0,20}|<!--/?(?:SE|NO|TOP|SCRIVICI|DATI_TITOLARE)\b[^>]*>", t) + Etichette(t).male
        if resti or ("mailto:aiuto@jack.esempio" in t) != ("supporto" in accesi):
            male[ind] = resti[:3] or "mailto"
    ver(not male, f"accesi {', '.join(accesi) or 'nessuno'}: nessun segnaposto in pagina, tutto chiuso bene", male)

# (interruttore, pagina, cosa si legge quando e' acceso, cosa si legge al suo posto)
FRASI = [("vendita", "piani", "Scegli Pro", "Gli abbonamenti aprono a breve: intanto inizi gratis, senza carta."),
         ("vendita", "piani", "Con le pagine sicure di Stripe: carta e gli altri metodi che Stripe ti propone.", "Per ora non si paga niente: gli abbonamenti aprono a breve."),
         ("vendita", "aiuto", "Come cambio o disdico il piano?", "Quando si può prendere un piano?"),
         ("google", "aiuto", "Puoi entrare anche con Google.", ""), ("apple", "aiuto", "Puoi entrare anche con Apple.", ""),
         ("posta", "aiuto", "Come collego posta, Drive o calendario?", "Come collego le mie app?"),
         ("posta", "professionisti", "Posta e calendario", ""), ("profondo", "professionisti", "Ragionamento profondo", ""),
         ("profondo", "piani", "Ragionamento profondo", ""), ("profondo", "piani", "Risposte di tutti i giorni più brave di Gratis", ""),
         ("gradini", "piani", "Circa 75 messaggi semplici a settimana", "Fino a 50 messaggi al giorno, i primi 20 al meglio"),
         ("supporto", "aiuto", "Non hai trovato la risposta?", ""),
         ("chiamata", "aiuto", "il telefono squilla come per una chiamata vera", "All'ora giusta ti arriva una notifica come una chiamata")]
for nome, p, si, no in FRASI:
    acceso, spento = html.unescape(con(f"/scopri/{p}", nome)), html.unescape(con(f"/scopri/{p}"))
    ver(si in acceso and si not in spento and (not no or no in spento and no not in acceso), f"{p}: «{si[:46]}» solo con «{nome}»", si in acceso, si in spento, no in spento)
# Con tutto spento, da nessuna parte si promette qualcosa che non c'e'
for ind in indirizzi:
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", con(ind), flags=re.S)))
    promesse = [x for x in ("Scegli Pro", "Scegli Max", "entrare anche con Google", "entrare anche con Apple", "agionamento profondo", "ragiona a fondo", "più brave di Gratis",
                            "foto top", "Foto top", "Collega la posta", "collega la posta") if x in t]
    ver(not promesse, f"{ind}: con tutto spento non promette niente di piu'", promesse)
rotte_scarica.interruttori = veri
config.SUPPORTO_EMAIL = ""

# E gli interruttori seguono l'app vera
salvi = pagamenti.attivi, pagamenti.venditore_pronto, pagamenti._solo_prove_per
for attivi, pronto, prove, atteso, m in ((True, True, False, True, "pagamenti veri e venditore scritto per intero: si vende"), (True, False, False, False, "senza i dati di chi vende: no"),
                                         (True, True, True, False, "con la chiave di prova: no"), (False, True, False, False, "senza pagamenti: no")):
    pagamenti.attivi, pagamenti.venditore_pronto, pagamenti._solo_prove_per = (lambda: attivi), (lambda: pronto), (lambda _: prove)
    ver(veri()["vendita"] is atteso, m, veri())
pagamenti.attivi, pagamenti.venditore_pronto, pagamenti._solo_prove_per = salvi
salvi = accesso_esterno.attivo, connettori.attivo, notifiche_app.disponibile
accesso_esterno.attivo, connettori.attivo, notifiche_app.disponibile = (lambda f: f == "google"), (lambda s: s == "outlook"), (lambda: True)
config.SUPPORTO_EMAIL = "aiuto@jack.esempio"
ver({n for n, v in veri().items() if v} == {"google", "posta", "chiamata", "supporto"}, "accesso, posta, chiamate e assistenza seguono le chiavi", veri())
accesso_esterno.attivo, connettori.attivo, notifiche_app.disponibile = salvi
config.SUPPORTO_EMAIL = ""

# ---------------------------------------------------------------- la pagina vera, in un browser senza finestra
PRIMA = r'''
(() => { // chi guarda: nessuno, o uno di casa (?chi=la sua tessera). Il cambio di pagina si ferma: qui si guarda cosa resta scritto.
  const q = new URLSearchParams(location.search);
  window.__errori = []; addEventListener("error", (e) => window.__errori.push(e.message));
  addEventListener("submit", (e) => e.preventDefault());
  window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 16); window.cancelAnimationFrame = clearTimeout; // col tempo finto i fotogrammi avrebbero un'altra ora
  navigator.share = undefined; Object.defineProperty(navigator, "clipboard", { value: { writeText: async (t) => { window.__copiato = t; } } });
  try { localStorage.clear(); localStorage.setItem("jack-lingua-app", "it"); if (q.get("chi")) localStorage.setItem("jack-tessera", q.get("chi")); } catch { /* niente */ }
})();
'''
DOPO = r'''
(async () => {
  const righe = [], ver = (c, m, extra) => righe.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : " " + JSON.stringify(extra)));
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)], aspetta = (ms) => new Promise((f) => setTimeout(f, ms));
  const siVede = (e) => !!e && e.getClientRects().length > 0 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const prova = new URLSearchParams(location.search).get("prova"), lavoro = () => JSON.parse(localStorage.getItem("jack_primo_lavoro") || "null");
  try {
    await aspetta(1500);
    const nuovi = $$(".solo-nuovi"), miei = $$(".solo-miei"), mio = prova === "mio";
    ver(document.documentElement.scrollWidth <= innerWidth, "niente esce di lato", [document.documentElement.scrollWidth, innerWidth]);
    ver(nuovi.length && miei.length && !(mio ? nuovi : miei).some(siVede) && (mio ? miei : nuovi).some(siVede), mio ? "chi ha gia' Jack trova «Apri Jack», non «Prova Jack»" : "chi e' nuovo trova «Prova Jack», non «Apri Jack»");
    if (prova === "frasi" || mio) {
      const modulo = $("#primo"), casella = $("#primo-testo"), manda = () => { modulo.requestSubmit(); return lavoro(); };
      ver(manda() === null, "a casella vuota non resta scritto niente");
      const b = $$("[data-chiedi]")[1]; b.click();
      ver(casella.value === b.dataset.chiedi && b.textContent.includes(b.dataset.chiedi), "tocchi una frase d'esempio e la trovi nella casella", casella.value);
      casella.value = "  prepara   la lista della spesa " + "e poi ".repeat(60); const l = manda();
      ver(l && Object.keys(l).join() === "t,q" && l.t.startsWith("Prepara la lista della spesa e poi") && l.t.length <= 200 && Math.abs(Date.now() - l.q) < 5000, "quello che scrivi resta da parte per Jack: testo pulito e quando", l);
      ver(sessionStorage.length === 0 && modulo.querySelector("[name=modo]").value === (mio ? "accedi" : "registrati"), "niente copie altrove, e si finisce dalla parte giusta", modulo.querySelector("[name=modo]").value);
    } else {
      const scegli = async (n) => { $$("#scelte button").find((x) => x.textContent.trim() === n).click(); await aspetta(400); return $("#carta"); };
      const telefono = prova === "android", primo = $("#prendi .bottone");
      ver(primo.getAttribute("href") === (telefono ? "/scarica/android" : "/scarica/windows"), "in alto l'app per il dispositivo che hai in mano", primo.outerHTML.slice(0, 120));
      ver(telefono === siVede($("#prendi [data-manda]")) && siVede($('.conto a[href="/?modo=registrati"]')), telefono ? "«Mandalo al tuo PC», e chi e' nuovo crea l'account" : "sul computer niente «Mandalo al tuo PC»");
      const r = $(".negozio .icona-app").getBoundingClientRect(); ver(r.width > 80 && Math.abs(r.width - r.height) < 1, "l'icona e' quadrata", [r.width, r.height]);
      const w = await scegli("Windows");
      if (telefono) {
        ver(!w.querySelector('a[href^="/scarica/"]') && w.querySelector(".azioni [data-manda]") && w.textContent.includes("/scarica"), "dal telefono Windows non si scarica: il link si manda al computer", w.innerText.slice(0, 160));
        w.querySelector("[data-manda]").click(); await aspetta(200);
        ver(/\/scarica$/.test(window.__copiato || "") && w.innerText.includes("Link copiato"), "senza «Condividi» il link si copia, e lo dice", window.__copiato);
        ver((await scegli("Android")).querySelector('a[href="/scarica/android"]') && !$("#carta [data-manda]"), "Android ha sempre il suo scarico e i suoi passi");
      } else {
        ver(w.querySelector('a[href="/scarica/windows"]') && !w.querySelector("[data-manda]"), "sul computer si scarica subito");
        const m = await scegli("Mac"); ver(["mac", "mac-intel"].every((x) => m.querySelector(`a[href="/scarica/${x}"]`)), "per il Mac ci sono tutti e due i chip");
      }
    }
    ver(!window.__errori.length, "nessun errore nella pagina", window.__errori.slice(0, 3));
  } catch (e) { righe.push("FAIL la prova si e' fermata: " + (e.stack || e)); }
  const pre = document.createElement("pre"); pre.id = "esito-prove"; pre.textContent = righe.concat("FINE-PROVE").join("\n"); document.body.append(pre);
})();
'''
ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36"
WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
# (prova, pagina, chi guarda, misura della finestra, che dispositivo dice di essere, quanti controlli almeno)
PROVE = [("frasi", "/scopri/studenti", "", "520,900", ANDROID, 7), ("mio", "/scopri/artigiani", '{"g":"2026-12-16"}', "1280,900", WINDOWS, 7),
         ("android", "/scarica", "", "520,900", ANDROID, 8), ("computer", "/scarica", "", "1280,900", WINDOWS, 7)]


def trova_browser():
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if pathlib.Path(scelto).exists() else None
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        for pezzi in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe")):
            if base and pathlib.Path(base, *pezzi).exists():
                return str(pathlib.Path(base, *pezzi))
    for nome in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "msedge"):
        if shutil.which(nome):
            return shutil.which(nome)
    for app in ("Google Chrome", "Microsoft Edge"):
        if pathlib.Path(f"/Applications/{app}.app/Contents/MacOS/{app}").exists():
            return f"/Applications/{app}.app/Contents/MacOS/{app}"
    return None


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: la prova sulla pagina vera non e' stata fatta")
else:
    from urllib.parse import urlencode
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-prova-sito-"))
    try:
        (cartella / "prima.js").write_text(PRIMA, encoding="utf-8")
        (cartella / "dopo.js").write_text(DOPO, encoding="utf-8")
        for prova, ind, chi, misura, dispositivo, almeno in PROVE:
            # La pagina come la manda il server, coi file presi da static/. Col tempo finto le dissolvenze sono gia' finite.
            t = pagine[ind].replace('="/static/', f'="{(RADICE / "static").as_uri()}/')
            t = t.replace("</head>", "<style>*, *::before, *::after { transition: none !important; animation: none !important; }</style></head>", 1)
            t = re.sub(r"<head[^>]*>", lambda m: m[0] + '<meta charset="utf-8"><script src="prima.js"></script>', t, count=1)
            (cartella / f"{prova}.html").write_text(t.replace("</body>", '<script src="dopo.js"></script></body>'), encoding="utf-8")
            comando = [browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking",
                       "--disable-component-update", "--disable-default-apps", "--mute-audio", "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND",
                       f"--user-data-dir={cartella / 'profilo'}", f"--window-size={misura}", f"--user-agent={dispositivo}", "--virtual-time-budget=30000", "--dump-dom",
                       (cartella / f"{prova}.html").as_uri() + "?" + urlencode({"prova": prova, "chi": chi})]
            try:
                dom = subprocess.run(comando, capture_output=True, timeout=180).stdout.decode("utf-8", "replace")
            except (subprocess.TimeoutExpired, OSError) as e:
                dom = ""; print("NOTA ", repr(e)[:160])
            if "<html" not in dom:
                print(f"SALTATA  {prova}: il browser non ha aperto la pagina")
                continue
            trovato = re.search(r'<pre id="esito-prove">(.*?)</pre>', dom, re.S)
            righe = html.unescape(trovato[1]).split("\n") if trovato else []
            buone = 0
            for riga in righe:
                if riga[:5] in ("OK   ", "FAIL "):
                    buone += riga.startswith("OK"); ver(riga.startswith("OK"), f"{prova}: {riga[5:]}")
            ver("FINE-PROVE" in righe and buone >= almeno, f"{prova}: prove arrivate in fondo ({buone} controlli)", f"attesi almeno {almeno}")
    finally:
        shutil.rmtree(cartella, ignore_errors=True)

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
