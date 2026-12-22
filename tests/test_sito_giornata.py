"""La pagina iniziale del sito (/scopri): «le tue prossime 24 ore» (scripts/sito/giornata.html, static/sito-giornata.js).

Prima parte, senza browser: la pagina e' generata tutta, i puntini sono le novita' vere della pagina Novita', prezzi e
giorni di prova sono quelli dell'app, i testi cambiano da soli quando si aprono i pagamenti.
Seconda parte, sulla PAGINA VERA aperta in un browser senza finestra (come tests/test_fix_chat_pagina_vera.py): a
qualunque ora i tre momenti vengono dopo adesso, i lavori finiti si aprono al clic (il 22/12 c'era sopra uno strato
invisibile), la frase scritta in fondo resta da parte per Jack, chi paga si riconosce, e con «riduci movimento» c'e' tutto
lo stesso. Se non c'e' Chrome o Edge la seconda parte viene SALTATA e lo dice. Per saltarla apposta: JACK_SENZA_BROWSER=1."""
import html, json, os, pathlib, re, shutil, subprocess, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="https://jack.esempio", INDIRIZZO_APP_PUBBLICATE="")
from fastapi.testclient import TestClient
from app import main, piani, rotte_scarica, team_pagamenti

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


STATIC = RADICE / "static"
giornata_js = (STATIC / "sito-giornata.js").read_text(encoding="utf-8")
c = TestClient(main.app, follow_redirects=False)

# ---------------------------------------------------------------- la pagina com'e' scritta
for p in ("",) + tuple(f"/{x}" for x in rotte_scarica.PAGINE_SITO):
    t = c.get(f"/scopri{p}").text
    if "{{" in t or re.search(r"<!--/?(SE|NO):", t):
        ver(False, f"/scopri{p}: nessun segnaposto rimasto in pagina", re.findall(r"\{\{.{0,20}|<!--/?(?:SE|NO):\w+", t)[:3])
casa = c.get("/scopri").text
ver(casa.count('id="primo-testo"') == 1 and casa.count('id="primo"') == 1, "la casella «finisci tu la frase» c'e' una volta sola")
ver('href="#primo-lavoro"' in casa and 'id="primo-lavoro"' in casa and 'href="#g-via"' in casa and 'id="g-via"' in casa,
    "«Salta la giornata» e «Le tue prossime 24 ore» portano a un punto che esiste")

# I puntini: la stessa storia della pagina Novita', contando solo le cose vere sempre (non quelle legate a un interruttore)
dati = json.loads(re.search(r'<script type="application/json" id="g-dati">(.*?)</script>', casa, re.S)[1])
novita = (STATIC / "sito-novita.html").read_text(encoding="utf-8")
sempre = re.sub(r"<!--(SE|NO):(\w+)-->.*?<!--/\1:\2-->", "", novita, flags=re.S)
ver(len(dati) >= 5 and sum(x[1] for x in dati) == sempre.count('<article class="nov-voce">'),
    "ogni puntino e' una novita' vera della pagina Novita'", sum(x[1] for x in dati), sempre.count('<article class="nov-voce">'))
ver([x[0] for x in dati] == sorted({x[0] for x in dati}) and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x[0]) and x[1] > 0 for x in dati),
    "i giorni sono in ordine e mai vuoti")
titoli = {html.unescape(x) for x in re.findall(r"<h3>(.*?)</h3>", sempre)}
ver(all(set(x[2]) <= titoli for x in dati), "i titoli sotto le colonne sono quelli della pagina Novita'", [x[2] for x in dati if not set(x[2]) <= titoli][:2])

# Prezzi e giorni di prova: quelli veri
listino = re.search(r'<div class="g-listino.*?</div>', casa, re.S)[0]
ver([int(x) for x in re.findall(r"<strong>(\d+) €", listino)] == [piani.PREZZI[p] // 100 for p in piani.ORDINE], "i prezzi sono quelli dell'app")
piu_basso = min(team_pagamenti.TEAM_FASCE.values()) // 100
ver(f"da {piu_basso} € al mese" in casa, "il prezzo del Team parte dalla fascia piu' bassa", piu_basso)
giorni = {int(x) for x in re.findall(r"(?:primi|per) (\d+) giorni", casa)}
ver(giorni == {piani.GIORNI_PROVA}, "i giorni di Plus gratis sono quelli veri", giorni)
vere = rotte_scarica.interruttori
for aperti in (False, True):
    rotte_scarica.interruttori = lambda: {**vere(), "vendita": aperti}
    t = c.get("/scopri").text
    ver(("Gli abbonamenti aprono a breve" in t) != aperti and ("hai Plus in regalo" in t) == aperti,
        f"pagamenti {'aperti' if aperti else 'chiusi'}: la frase sopra i prezzi dice il vero")
rotte_scarica.interruttori = vere

# Le frasi e i lavori che lo script va a cercare esistono tutti nella pagina
momenti = re.search(r"  function momenti\(n\) \{\n.*?\n  \}\n", giornata_js, re.S)[0]
usati = re.findall(r'\["(\w+)", [^\]]*?"(\w+)"\]', momenti)
ver(len(usati) == 21 and all(f'data-vita="{v}"' in casa and f'data-lavoro="{l}"' in casa for v, l in usati), "ogni momento ha la sua frase e il suo lavoro", usati)
for pezzo in ('getElementById("giornata")', '$("g-dati")', '$("g-mie")', '$("g-tu-dal")', '$("g-da")', '$("g-tuo-piano")', '$("primo-testo")'):
    nome = re.search(r'"([\w-]+)"', pezzo)[1]
    ver(pezzo in giornata_js and f'id="{nome}"' in casa, f"lo script trova «{nome}»")

# ---------------------------------------------------------------- la pagina vera, in un browser senza finestra
PRIMA = r'''
// L'orologio della prova: sempre il 22 dicembre, all'ora scelta. E chi guarda: nessuno, o uno di casa.
(() => {
  const q = new URLSearchParams(location.search), [h, m] = q.get("ora").split(":").map(Number), Vera = Date;
  const scarto = new Vera(2026, 11, 22, h, m).getTime() - Vera.now();
  window.Date = class extends Vera { constructor(...a) { if (a.length) super(...a); else super(Vera.now() + scarto); } static now() { return Vera.now() + scarto; } };
  window.__errori = []; addEventListener("error", (e) => window.__errori.push(e.message)); const err = console.error; console.error = (...a) => { window.__errori.push(a.join(" ")); err(...a); };
  try { localStorage.clear(); localStorage.setItem("jack-lingua-app", "it"); if (q.get("chi")) localStorage.setItem("jack-tessera", q.get("chi")); } catch { /* niente */ }
})();
'''
DOPO = r'''
(async () => {
  const righe = [], ver = (c, m, extra) => righe.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : " " + JSON.stringify(extra)));
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)], aspetta = (ms) => new Promise((f) => setTimeout(f, ms));
  const prova = new URLSearchParams(location.search).get("prova"), radice = document.documentElement;
  const vai = async (p, ms = 1500) => { const s = $("#giornata"); scrollTo({ top: s.offsetTop + p * (s.offsetHeight - innerHeight), behavior: "instant" }); await aspetta(ms); };
  const siVede = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }); };
  try {
    await aspetta(2500);
    ver(radice.scrollWidth <= innerWidth, "niente esce di lato", [radice.scrollWidth, innerWidth]);
    if (prova === "computer") {
      // A ogni minuto del giorno: tre momenti in ordine, il primo dopo adesso, l'ultimo entro domani a cena, tre lavori diversi
      const ore = (h, m = 0) => h * 60 + m, momenti = new Function("ore", "NOTTE", "DOMANI", window.__momenti + "\nreturn momenti;")(ore, ore(24, 5), ore(24)), male = [];
      for (let n = 0; n < 1440; n++) {
        const g = momenti(n), t = g.map((x) => x[1]);
        if (g.length !== 3 || t[0] <= n && !(n < 5) || t[0] < n || t[1] <= t[0] || t[2] <= t[1] || t[2] > n + 1440 || new Set(g.map((x) => x[2])).size !== 3 || new Set(g.map((x) => x[0])).size !== 3) male.push([n, g]);
        const volo = g.find((x) => x[2] === "volo"); if (!volo || volo[0] !== "dormi") male.push([n, "volo"]);
      }
      ver(!male.length, "a ogni ora del giorno i tre momenti vengono dopo adesso, in ordine e tutti diversi", male.slice(0, 2));
      ver(radice.classList.contains("viva") && $(".g-orologio time").textContent === "10:30", "la scena parte dall'ora di chi guarda", $(".g-orologio time").textContent);
      await vai(.17, 4200);
      ver($("#g-scena").dataset.fase === "1" && $("#g-scena").dataset.passo === "pronto", "ti fermi, e Jack finisce il lavoro da solo", { ...$("#g-scena").dataset });
      ver(siVede($(".g-ora-si .g-dida")) && $$(".g-ora-si .g-conv > ul > li").every((x) => x.classList.contains("g-si")), "si legge com'e' andata, con tutti i passi fatti");
      await vai(.79, 1800);
      const fogli = $$(".g-foglio");
      ver(fogli.length === 3 && fogli.every(siVede), "la sera i tre lavori sono in fila", fogli.length);
      for (const f of fogli) {
        const r = f.getBoundingClientRect(), sotto = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        ver(sotto?.closest(".g-foglio") === f && f.tabIndex === 0, `«${f.getAttribute("aria-label")}» si tocca davvero (niente davanti)`, String(sotto?.className));
        f.click();
        const righeDentro = [...$("#g-dialogo").querySelectorAll(".g-r, .g-prezzi p, li")];
        ver($("#g-dialogo").open && $("#g-dialogo > div").textContent.trim().length > 40 && righeDentro.length > 1 && righeDentro.every(siVede), "e si apre grande, tutto leggibile", righeDentro.length);
        $(".g-chiudi").click(); ver(!$("#g-dialogo").open, "e si chiude con la ×");
      }
      await vai(.97, 1800);
      const colonne = $$(".g-colonne button"), prima = $(".g-giorno b").textContent, altra = colonne.find((b) => !b.disabled && b.getAttribute("aria-pressed") !== "true");
      altra.click(); ver($(".g-giorno b").textContent !== prima && altra.getAttribute("aria-pressed") === "true" && $$(".g-giorno li").length > 0, "tocchi un giorno e leggi cos'e' arrivato", $(".g-giorno b").textContent);
      await aspetta(1500); const fermo = window.__fotogrammi; await aspetta(1000);
      ver(window.__fotogrammi - fermo <= 1, "quando niente si muove la pagina non lavora (zero fotogrammi)", window.__fotogrammi - fermo);
      // La casella in fondo
      const casella = $("#primo-testo"), modulo = $("#primo"), manda = () => { modulo.addEventListener("submit", (e) => e.preventDefault(), { once: true }); modulo.requestSubmit(); return JSON.parse(localStorage.getItem("jack_primo_lavoro") || "null"); };
      $$(".g-idee button")[1].click(); const visto = casella.value, tenuto = manda();
      ver(visto === "mi interroga sul 1929" && tenuto?.t === "Interrogami sulla crisi del 1929" && Math.abs(Date.now() - tenuto.q) < 5000, "un esempio riempie la frase, e a Jack arriva scritta bene", [visto, tenuto]);
      casella.value = "  prepara la   lista della spesa "; delete casella.dataset.manda; const mio = manda();
      ver(mio?.t === "Prepara la lista della spesa", "quello che scrivi tu resta com'e', con la maiuscola e senza spazi doppi", mio);
      ver(modulo.querySelector("[name=modo]").value === "registrati", "chi e' nuovo finisce sulla registrazione");
    } else if (prova === "chi-paga") {
      ver(radice.matches(".mio.paga"), "chi paga si riconosce");
      ver(siVede($(".g-grazie")) && $("#g-da").textContent === "Con Jack dal 16 dicembre 2026.", "«Grazie a te.» e da quando c'e'", $("#g-da").textContent);
      ver($$(".solo-nuovi, .non-paga").every((e) => !e.getClientRects().length), "niente «Prova Jack gratis» ne' prezzi a chi ha gia' un piano");
      ver($("#g-tuo-piano").textContent === "Il tuo piano è Pro." && $("#primo [name=modo]").value === "accedi", "il suo piano, e la casella lo porta dentro Jack");
      const da = JSON.parse($("#g-dati").textContent).filter((x) => x[0] >= "2026-12-16").reduce((s, x) => s + x[1], 0);
      ver($("#g-mie").textContent === `Da quando ci sei sono arrivate ${da} cose nuove.`, "conta le cose arrivate da quando c'e' lui", $("#g-mie").textContent);
    } else {
      ver(!radice.classList.contains("viva") && $$(".g-atto").filter((a) => !a.hidden).length === 3, "con «riduci movimento» la pagina e' ferma, coi tre momenti");
      const dentro = $$(".g-atto:not([hidden]) .g-frase, .g-atto:not([hidden]) .g-dida, .g-atto:not([hidden]) .g-conv > ul > li, .g-storia .g-frase");
      ver(dentro.length > 12 && dentro.every(siVede), "si legge tutto", dentro.filter((e) => !siVede(e)).map((e) => e.className + e.textContent).slice(0, 3));
      ver(!siVede($(".g-fogli")) && $$(".g-foglio").every((b) => b.tabIndex === -1), "i fogli della scena non intralciano la tastiera");
    }
    ver(!window.__errori.length, "nessun errore nella pagina", window.__errori.slice(0, 3));
  } catch (e) { righe.push("FAIL la prova si e' fermata: " + (e.stack || e)); }
  const pre = document.createElement("pre"); pre.id = "esito-prove"; pre.textContent = righe.concat("FINE-PROVE").join("\n"); document.body.append(pre);
})();
'''
TESSERA = json.dumps({"g": "2026-12-16", "p": "pro", "dal": "2026-12-19"})
# (prova, ora, chi guarda, misura della finestra, opzioni in piu', quanti controlli almeno)
PROVE = [("computer", "10:30", "", "1440,900", [], 20), ("chi-paga", "22:00", TESSERA, "520,900", [], 6),
         ("ferma", "13:00", "", "1280,900", ["--force-prefers-reduced-motion"], 4)]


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


def prepara(cartella):
    """La pagina come la manda il server, coi file presi da static/, l'orologio finto e i controlli."""
    statici = STATIC.as_uri() + "/"
    pagina = casa.replace("/static/", statici)
    # Senza finestra e col tempo finto i fotogrammi non arrivano da soli: li scandisce un orologio, e le dissolvenze sono gia' finite.
    conta = ("<script>window.__fotogrammi = 0; window.requestAnimationFrame = (f) => setTimeout(() => { window.__fotogrammi++; f(performance.now()); }, 16);"
             "window.cancelAnimationFrame = clearTimeout;</script>")
    pagina = pagina.replace("</head>", "<style>*, *::before, *::after { transition: none !important; animation: none !important; }</style></head>", 1)
    pagina = re.sub(r"<head[^>]*>", lambda m: m[0] + '<meta charset="utf-8"><script src="prima.js"></script>' + conta, pagina, count=1)
    pagina = pagina.replace("</body>", '<script src="dopo.js"></script></body>')
    (cartella / "pagina.html").write_text(pagina, encoding="utf-8")
    (cartella / "prima.js").write_text(PRIMA, encoding="utf-8")
    (cartella / "dopo.js").write_text("window.__momenti = " + json.dumps(momenti) + ";\n" + DOPO, encoding="utf-8")


browser = None if os.environ.get("JACK_SENZA_BROWSER") else trova_browser()
if not browser:
    print("SALTATA  nessun browser (Chrome o Edge) trovato: la prova sulla pagina vera non e' stata fatta")
else:
    from urllib.parse import urlencode
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-prova-giornata-"))
    try:
        prepara(cartella)
        for prova, ora, chi, misura, opzioni, almeno in PROVE:
            comando = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking",
                       "--disable-component-update", "--disable-default-apps", "--mute-audio", "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND",
                       f"--user-data-dir={cartella / 'profilo'}", f"--window-size={misura}", "--virtual-time-budget=60000", "--dump-dom", *opzioni,
                       (cartella / "pagina.html").as_uri() + "?" + urlencode({"prova": prova, "ora": ora, "chi": chi})]
            try:
                esito = subprocess.run(comando, capture_output=True, timeout=180)
                dom = esito.stdout.decode("utf-8", "replace")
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
