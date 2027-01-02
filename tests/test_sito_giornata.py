"""La pagina iniziale del sito (/scopri): «le tue prossime 24 ore» (scripts/sito/giornata.html, static/sito-giornata.js).

Prima parte, senza browser: la pagina e' generata tutta, i puntini sono le novita' vere della pagina Novita', prezzi e
giorni di prova sono quelli dell'app, i testi cambiano da soli quando si aprono i pagamenti. E nessuno script del sito
legge o ferma lo scorrimento: fino al 23/12/2026 la giornata andava avanti girando la rotella, con la pagina bloccata, e
a Lorenzo dava sui nervi. Adesso va avanti da sola e la pagina scorre SEMPRE libera: qui si controlla che resti cosi'.
Seconda parte, sulla PAGINA VERA aperta in un browser senza finestra (come tests/test_fix_chat_pagina_vera.py): la scena
sta tutta in una schermata, va avanti da sola, si ferma e riparte col suo tasto, non lavora quando non si vede; a
qualunque ora i tre momenti vengono dopo adesso, i lavori finiti si aprono al clic (il 22/12 c'era sopra uno strato
invisibile), la frase scritta in fondo resta da parte per Jack, chi paga si riconosce, e con «riduci movimento» c'e' tutto
lo stesso. Se non c'e' Chrome o Edge la seconda parte viene SALTATA e lo dice. Per saltarla apposta: JACK_SENZA_BROWSER=1."""
import base64, html, json, os, pathlib, re, shutil, subprocess, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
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
pagine = {"": casa, **{f"/{x}": c.get(f"/scopri/{x}").text for x in rotte_scarica.PAGINE_SITO}}
rotti = [(nome, dove + "#" + punto) for nome, t in pagine.items() for dove, punto in re.findall(r'href="((?:/scopri(?:/[\w-]+)?)?)#([\w-]+)"', t)
         if f'id="{punto}"' not in (pagine.get(dove.removeprefix("/scopri"), "") if dove else t)]
ver(not rotti, "ogni collegamento a un punto di una pagina ne trova uno che esiste", rotti[:5])
ver(len(re.findall(r'<a class="g-coppia" href="/scopri/', casa)) == 6, "le sei coppie «Tu… / Jack…» portano ognuna alla sua spiegazione")

# La pagina scorre sempre libera: nessuno script ascolta la rotella, il dito che scorre o lo scorrimento, e la scena non resta attaccata
ascolta = {f.name: x for f in sorted(STATIC.glob("sito*.js"))
           if (x := re.findall(r"""["'`](?:wheel|mousewheel|DOMMouseScroll|touchmove|scroll|scrollend)["'`]|\bon(?:wheel|scroll|touchmove)\b|\bscrollY\b|\bpageYOffset\b""", f.read_text(encoding="utf-8")))}
ver(not ascolta, "nessuno script del sito legge o ferma lo scorrimento", ascolta)
stile = (STATIC / "sito-giornata.css").read_text(encoding="utf-8") + (STATIC / "sito.css").read_text(encoding="utf-8")
ver("sticky" not in (STATIC / "sito-giornata.css").read_text(encoding="utf-8") and not re.search(r"scroll-snap-type:\s*(?:y|block|both)", stile) and not re.search(r"(?:^|\})\s*(?:html|body)[^{}]*\{[^}]*overflow(?:-y)?:\s*hidden", stile),
    "gli stili non tengono ferma la pagina")

# Leggera: tre cose che il 23/12 costavano scatti sui telefoni lenti, e che a rileggere gli stili non saltano all'occhio
fogli = {f.name: re.sub(r"/\*.*?\*/", "", f.read_text(encoding="utf-8"), flags=re.S) for f in (STATIC / "sito.css", STATIC / "sito-giornata.css")}
persi = [(nome, x) for nome, t in fogli.items() for x in re.findall(r":(?:is|not|where|has)\([^(){}]*(?:\([^()]*\)[^(){}]*)*::[^{}]*?\)", t)]
ver(not persi, "niente «::before» dentro :is(): il browser scarta la regola senza dirlo (cosi' la sfera di Jack girava sempre, anche lontana)", persi[:3])
larghe = [x.strip()[-90:] for x in re.findall(r"([^{}]+)\{", fogli["sito-giornata.css"])
          if re.search(r"(?:\[data-(?:passo|fase|notte)[^\]]*\]|\.g-ferm(?:a|ata)\b)[^,{}]*[ >](?:\*|::?(?:before|after))\s*(?:,|$)", x.strip())]
ver(not larghe, "le regole legate al momento nominano i pezzi, mai «tutto»: sennò a ogni cambio il browser ricontrolla la scena intera", larghe[:3])
saltate = re.search(r"([^{}]+)\{ content-visibility: auto; \}", fogli["sito.css"])[1].strip()
ver(f'querySelectorAll("{saltate}")' in (STATIC / "sito.js").read_text(encoding="utf-8"), "le scene che il browser salta sono le stesse che static/sito.js prepara a pagina ferma", saltate)
pezzi_carta = re.search(r"\.g-carta > \* > (:is\([^)]*\))", fogli["sito-giornata.css"])[1]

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
ver(not re.search(r"(?:primi|per) \d+ giorni", casa), "nessuna prova gratis promessa")
vere = rotte_scarica.interruttori
for aperti in (False, True):
    rotte_scarica.interruttori = lambda: {**vere(), "vendita": aperti}
    t = c.get("/scopri").text
    ver(("Gli abbonamenti aprono a breve" in t) != aperti and ("<span>Inizi gratis, senza carta.</span>" in t) == aperti,
        f"pagamenti {'aperti' if aperti else 'chiusi'}: la frase sopra i prezzi dice il vero")
rotte_scarica.interruttori = vere

# Le frasi e i lavori che lo script va a cercare esistono tutti nella pagina
momenti = re.search(r"  function momenti\(n\) \{\n.*?\n  \}\n", giornata_js, re.S)[0]
usati = re.findall(r'\["(\w+)", [^\]]*?"(\w+)"\]', momenti)
ver(len(usati) == 21 and all(f'data-vita="{v}"' in casa and f'data-lavoro="{l}"' in casa for v, l in usati), "ogni momento ha la sua frase e il suo lavoro", usati)
for pezzo in ('getElementById("giornata")', '$("g-dialogo")', '$("g-dati")', '$("g-mie")', '$("g-tu-dal")', '$("g-da")', '$("g-tuo-piano")', '$("primo-testo")'):
    nome = re.search(r'"([\w-]+)"', pezzo)[1]
    ver(pezzo in giornata_js and f'id="{nome}"' in casa, f"lo script trova «{nome}»")

# ---------------------------------------------------------------- la pagina vera, in un browser senza finestra
PRIMA = r'''
// L'orologio della prova: sempre il 22 dicembre, all'ora scelta. E chi guarda: nessuno, o uno di casa.
(() => {
  const q = new URLSearchParams(location.search), [h, m] = q.get("ora").split(":").map(Number), Vera = Date;
  const scarto = new Vera(2026, 11, 22, h, m).getTime() - Vera.now();
  window.Date = class extends Vera { constructor(...a) { if (a.length) super(...a); else super(Vera.now() + scarto); } static now() { return Vera.now() + scarto; } };
  // Sul telefono i fogli della prova hanno tre righe in piu', come nelle lingue che vanno a capo: devono starci lo stesso
  if (q.get("prova") === "telefono") addEventListener("DOMContentLoaded", () => document.querySelectorAll(".g-corpo .g-carta > *").forEach((f) => { const p = document.createElement("p"); p.className = "g-ds"; p.innerHTML = "Una riga<br>in piu'<br>per prova"; f.append(p); }));
  window.__errori = []; addEventListener("error", (e) => window.__errori.push(e.message)); const err = console.error; console.error = (...a) => { window.__errori.push(a.join(" ")); err(...a); };
  try { localStorage.clear(); localStorage.setItem("jack-lingua-app", "it"); if (q.get("chi")) localStorage.setItem("jack-tessera", q.get("chi")); } catch { /* niente */ }
})();
'''
DOPO = r'''
(async () => {
  const righe = [], ver = (c, m, extra) => righe.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : " " + JSON.stringify(extra)));
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)], aspetta = (ms) => new Promise((f) => setTimeout(f, ms));
  const prova = new URLSearchParams(location.search).get("prova"), radice = document.documentElement, S = $("#giornata");
  const siVede = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }); };
  const punto = () => S.dataset.fase + " " + S.dataset.passo, su = (y) => scrollTo({ top: y, behavior: "instant" });
  // Il tempo finto corre piu' in fretta di quanto il browser disegni: qui gli si lascia il tempo (vero) di farlo e di dire cosa si vede
  const disegna = async () => { for (let k = 0; k < 12; k++) { let x = 0; for (let i = 0; i < 6e6; i++) x += i % 7; window.__x = x; await aspetta(1); } };
  // Il sole: sta sull'arco disegnato, e sul telefono in nessun momento del giorno passa sopra le lettere del titolo
  const arco = () => { const a = $(".g-arco").getBoundingClientRect(); return { x: a.x + a.width / 2, y: a.y + a.height / 2, rx: a.width / 2, ry: a.height / 2 }; };
  const fuoriArco = () => { const a = arco(), s = $(".g-sole").getBoundingClientRect(); return Math.abs(Math.hypot((s.x + s.width / 2 - a.x) / a.rx, (s.y + s.height / 2 - a.y) / a.ry) - 1); };
  const coperti = () => $$(".g-tu b").filter((b) => {
    const prima = b.style.transform; b.style.transform = "none"; const g = document.createRange(); g.selectNodeContents(b); const righe = [...g.getClientRects()], a = arco(), raggio = $(".g-sole").offsetWidth / 2; b.style.transform = prima;
    return righe.some((r) => Array.from({ length: 121 }, (_, k) => [a.x - a.rx * Math.cos(k * Math.PI / 120), a.y - a.ry * Math.sin(k * Math.PI / 120)]).some(([x, y]) => Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom + 2)) < raggio));
  }).map((b) => b.textContent);
  const lavoro = async (ms) => { const [f, t] = [window.__fotogrammi, window.__timer]; await aspetta(ms); return [window.__fotogrammi - f, window.__timer - t - 1]; }; // quanto lavora lo script in quel tempo (tolto il mio)
  try {
    // Le misure della scena arrivano col primo fotogramma, che col tempo finto e una macchina lenta puo' tardare: lo si aspetta davvero, a orologio finto fermo
    let disegnato = false; new ResizeObserver(() => { disegnato = true; }).observe($(".g-arco"));
    for (let k = 0, x = 0; k < 20000 && !disegnato; k++) { for (let i = 0; i < 2e5; i++) x += i % 7; window.__x = x; await new Promise((f) => { const c = new MessageChannel(); c.port1.onmessage = f; c.port2.postMessage(0); }); }
    await aspetta(60); const salita = window.__salita; // segnata quando parte: su una macchina lenta il sole era gia' arrivato prima che lo si guardasse
    // Lo slogan resta 2,9 secondi: si guarda piu' volte, perche' su una macchina lenta un solo sguardo arrivava a scena gia' avanti
    const slogan = () => radice.classList.contains("viva") && $(".g-orologio time").textContent === "10:30" && $("h1").classList.contains("g-ora") && siVede($("h1 .g-tu")) && siVede($("h1 .g-jack")) && S.dataset.fase === "0";
    let aperta = false; for (let k = 0; k < 20; k++) { await aspetta(107); aperta = aperta || slogan(); }
    ver([...document.fonts].some((f) => f.status === "loaded"), "il carattere e' quello del sito", [...document.fonts].map((f) => f.family + " " + f.status));
    ver(radice.scrollWidth <= innerWidth, "niente esce di lato", [radice.scrollWidth, innerWidth]);
    ver($$(".g-carta > * > *").length > 9 && $$(".g-carta > * > *").every((e) => e.matches(window.__pezzi)), "ogni pezzo dell'anteprima ha il suo nome negli stili", $$(".g-carta > * > *").filter((e) => !e.matches(window.__pezzi)).map((e) => e.outerHTML.slice(0, 60)));
    if (prova !== "ferma") {
      ver(fuoriArco() < .02, "il sole sta sull'arco disegnato", fuoriArco());
      const a = arco(), v = $(".g-volta").getBoundingClientRect(), fuori = salita?.effect.getKeyframes().map((t) => { const [x, y] = t.transform.match(/-?[\d.]+(?=px)/g).map(Number); return Math.hypot((v.x + x - a.x) / a.rx, (v.y + y - a.y) / a.ry) - 1; }).filter((x) => Math.abs(x) > .02);
      ver(fuori && !fuori.length, "e ci sta anche mentre sale, dall'alba alla tua ora", fuori || "nessun viaggio");
    }
    if (innerWidth <= 900) ver($$(".g-tu b").length === 5 && !coperti().length, "a nessuna ora il sole passa sopra il titolo", coperti());
    if (prova === "finestra") { // una finestra a meta' schermo, o un tablet girato
      const primo = $(".g-fisso .bottone.primo.solo-nuovi").getBoundingClientRect(), ore = $(".g-ore").getBoundingClientRect();
      ver(innerWidth > 700 && innerWidth <= 900 && innerHeight < 720 && primo.bottom < innerHeight && ore.bottom <= innerHeight, "il pulsante e le ore si vedono senza scorrere", [innerWidth, innerHeight, primo.bottom, ore.bottom]);
    } else if (prova === "computer" || prova === "telefono") {
      ver((aperta || slogan()), "si apre con lo slogan, all'ora di chi guarda", [punto(), $(".g-orologio time").textContent]);
      const nota = prova === "telefono" ? S.getBoundingClientRect().bottom - $(".g-ore").getBoundingClientRect().bottom : 0; // sul telefono la nota piccola resta appena sotto
      ver(S.offsetHeight - nota <= innerHeight && S.offsetHeight >= innerHeight - 1 && nota < 70, "la scena sta tutta in una schermata", [S.offsetHeight, innerHeight, nota]);
      const primo = $(".g-fisso .bottone.primo.solo-nuovi").getBoundingClientRect(), ore = $(".g-ore").getBoundingClientRect();
      ver(primo.bottom < innerHeight && ore.bottom <= innerHeight, "il pulsante e le ore si vedono senza scorrere", [primo.bottom, ore.bottom]);
      ver(getComputedStyle(S).touchAction === "pan-y pinch-zoom", "col dito di lato cambia il momento, senza che il browser torni alla pagina prima", getComputedStyle(S).touchAction);
      // La pagina scorre libera, un punto alla volta, anche mentre la giornata va avanti
      const libera = [];
      for (const y of [40, 160, 320, 480, 700, 1100, 0]) { su(y); await aspetta(20); if (Math.abs(S.getBoundingClientRect().top + y) > 1 || Math.abs(scrollY - y) > 1) libera.push([y, scrollY, S.getBoundingClientRect().top]); }
      ver(!libera.length, "la pagina scorre libera: la scena sale insieme al resto, dal primo punto", libera);
      // Va avanti da sola, un momento dopo l'altro
      const visti = new Set([punto()]); for (let k = 0; k < 125; k++) { await aspetta(300); visti.add(punto()); }
      const attesi = ["0 chiede", "1 lavora", "1 pronto", "2 chiede", "2 lavora", "2 pronto", "3 chiede", "3 lavora", "3 pronto", "4 pronto"];
      ver(attesi.every((x) => visti.has(x)), "la giornata va avanti da sola: slogan, tre lavori, la sera", [...visti]);
      ver($$(".g-banco > .g-foglio").length === 3 && $$(".g-banco > .g-foglio").every((f) => f.offsetHeight <= $(".g-banco").clientHeight + 4), "i fogli stanno fra il titolo e la linea, anche quando il testo e' lungo", $$(".g-banco > .g-foglio").map((f) => [f.offsetHeight, $(".g-banco").clientHeight]));
      const tacche = $$(".g-tacca"), pausa = $(".g-pausa");
      tacche[0].click(); await aspetta(1000); ver(punto() === "1 chiede" && tacche[0].getAttribute("aria-current") !== null, "tocchi un'ora e parti da li'", punto());
      await aspetta(5200); ver(punto() === "1 pronto" && siVede($(".g-detto.g-ora .g-jack")), "Jack finisce il lavoro da solo", punto());
      if (prova === "computer") ver(siVede($(".g-corpo.g-ora .g-dida")) && $$(".g-corpo.g-ora .g-conv > ul > li").length === 4 && $$(".g-corpo.g-ora .g-conv > ul > li").every(siVede) && siVede($(".g-foglio.g-ora")), "si legge com'e' andata, con tutti i passi fatti, e il foglio e' pronto");
      pausa.click(); await aspetta(1800); const prima = punto(), fatica = await lavoro(12000);
      ver(punto() === prima && pausa.getAttribute("aria-label") === "Riprendi" && S.classList.contains("g-ferma"), "«Pausa» ferma tutto", [prima, punto()]);
      ver(fatica[0] <= 1 && fatica[1] <= 1, "e da ferma la pagina non lavora: niente fotogrammi, niente timer", fatica);
      pausa.click(); await aspetta(4500); ver(punto() !== prima && pausa.getAttribute("aria-label") === "Pausa", "«Riprendi» la fa ripartire dal punto giusto", punto());
      // Quando non si vede non lavora
      su(document.documentElement.scrollHeight); await disegna(); await aspetta(2500); const giu = punto(), sotto = await lavoro(10000);
      ver(punto() === giu && sotto[0] <= 1 && sotto[1] <= 1, "se scorri piu' giu' la scena si ferma e non pesa", [giu, punto(), sotto]);
      su(0); await disegna(); await aspetta(9000); ver(punto() !== giu, "e quando torni su riprende", punto());
      // La sera: i tre lavori in fila, che si aprono davvero
      tacche[3].click(); await aspetta(1800); const fogli = $$(".g-fila .g-foglio");
      ver(punto() === "4 pronto" && fogli.length === 3 && fogli.every(siVede), "la sera i tre lavori sono in fila", [punto(), fogli.length]);
      for (const f of fogli) {
        const r = f.getBoundingClientRect(), sopra = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        ver(sopra?.closest(".g-foglio") === f && f.tabIndex === 0, `«${f.getAttribute("aria-label")}» si tocca davvero (niente davanti)`, String(sopra?.className));
        f.click();
        const righeDentro = [...$("#g-dialogo").querySelectorAll(".g-r, .g-prezzi > *, .g-doc li")];
        ver($("#g-dialogo").open && $("#g-dialogo > div").textContent.trim().length > 40 && righeDentro.length > 1 && righeDentro.every(siVede), "e si apre grande, tutto leggibile", righeDentro.length);
        await aspetta(9000); ver(punto() === "4 pronto", "mentre leggi la scena ti aspetta", punto());
        $(".g-chiudi").click(); ver(!$("#g-dialogo").open, "e si chiude con la ×");
      }
      const fatti = $$(".g-fatti li").map((x) => x.textContent);
      ver(fatti.length === 3 && fatti[0].startsWith("10:48") && fatti.every((x) => /^\d\d:\d\dTu .+\.Jack .+\.$/.test(x)) && siVede($(".g-fatti")) === (prova === "computer"), "sotto ogni foglio: l'ora, cosa facevi tu, cosa faceva Jack", fatti);
    }
    if (prova === "computer") {
      // A ogni minuto del giorno: tre momenti in ordine, il primo dopo adesso, l'ultimo entro domani a cena, tre lavori diversi
      const ore = (h, m = 0) => h * 60 + m, momenti = new Function("ore", "NOTTE", "DOMANI", window.__momenti + "\nreturn momenti;")(ore, ore(24, 5), ore(24)), male = [];
      for (let n = 0; n < 1440; n++) {
        const g = momenti(n), t = g.map((x) => x[1]);
        if (g.length !== 3 || t[0] <= n && !(n < 5) || t[0] < n || t[1] <= t[0] || t[2] <= t[1] || t[2] > n + 1440 || new Set(g.map((x) => x[2])).size !== 3 || new Set(g.map((x) => x[0])).size !== 3) male.push([n, g]);
        const volo = g.find((x) => x[2] === "volo"); if (!volo || volo[0] !== "dormi") male.push([n, "volo"]);
      }
      ver(!male.length, "a ogni ora del giorno i tre momenti vengono dopo adesso, in ordine e tutti diversi", male.slice(0, 2));
      const colonne = $$(".g-colonne button"), prima = $(".g-giorno b").textContent, altra = colonne.find((b) => !b.disabled && b.getAttribute("aria-pressed") !== "true");
      ver(colonne.length === 10 && $$(".g-giorno li").length > 0, "la storia: dieci giorni, e di uno si legge gia' cos'e' arrivato", colonne.length);
      altra.click(); ver($(".g-giorno b").textContent !== prima && altra.getAttribute("aria-pressed") === "true" && $$(".g-giorno li").length > 0, "tocchi un giorno e leggi cos'e' arrivato", $(".g-giorno b").textContent);
      // La casella in fondo
      const casella = $("#primo-testo"), modulo = $("#primo"), manda = () => { modulo.addEventListener("submit", (e) => e.preventDefault(), { once: true }); modulo.requestSubmit(); return JSON.parse(localStorage.getItem("jack_primo_lavoro") || "null"); };
      $$(".g-idee button")[1].click(); const visto = casella.value, tenuto = manda();
      ver(visto === "mi interroga sul 1929" && tenuto?.t === "Interrogami sulla crisi del 1929" && Math.abs(Date.now() - tenuto.q) < 5000, "un esempio riempie la frase, e a Jack arriva scritta bene", [visto, tenuto]);
      casella.value = "  prepara la   lista della spesa "; delete casella.dataset.manda; const mio = manda();
      ver(mio?.t === "Prepara la lista della spesa", "quello che scrivi tu resta com'e', con la maiuscola e senza spazi doppi", mio);
      ver(modulo.querySelector("[name=modo]").value === "registrati", "chi e' nuovo finisce sulla registrazione");
    } else if (prova === "giri") {
      // Tre giornate e poi basta: chi lascia la pagina aperta non consuma batteria
      for (let k = 0; k < 130 && $(".g-pausa").getAttribute("aria-label") !== "Rivedi"; k++) await aspetta(1000);
      ver($(".g-pausa").getAttribute("aria-label") === "Rivedi" && punto() === "4 pronto", "dopo tre giornate la scena si ferma sulla sera, e propone di rivederla", [$(".g-pausa").getAttribute("aria-label"), punto()]);
      const fatica = await lavoro(10000); ver(fatica[0] <= 1 && fatica[1] <= 1, "e da li' in poi non lavora piu'", fatica);
      $(".g-pausa").click(); await aspetta(4000); ver(punto() === "1 lavora", "«Rivedi» la fa ripartire dall'inizio", punto());
    } else if (prova === "chi-paga") {
      ver(radice.matches(".mio.paga"), "chi paga si riconosce");
      ver(siVede($(".g-grazie")) && $("#g-da").textContent === "Con Jack dal 16 dicembre 2026.", "«Grazie a te.» e da quando c'e'", $("#g-da").textContent);
      ver($$(".solo-nuovi, .non-paga").every((e) => !e.getClientRects().length), "niente «Prova Jack gratis» ne' prezzi a chi ha gia' un piano");
      ver($("#g-tuo-piano").textContent === "Il tuo piano è Pro." && $("#primo [name=modo]").value === "accedi", "il suo piano, e la casella lo porta dentro Jack");
      const da = JSON.parse($("#g-dati").textContent).filter((x) => x[0] >= "2026-12-16").reduce((s, x) => s + x[1], 0);
      ver($("#g-mie").textContent === `Da quando ci sei sono arrivate ${da} cose nuove.`, "conta le cose arrivate da quando c'e' lui", $("#g-mie").textContent);
    } else if (prova === "ferma") {
      const fermo = punto(); ver(!radice.classList.contains("viva") && fermo === "0 pronto" && !siVede($(".g-pausa")), "con «riduci movimento» la scena e' ferma, col lavoro gia' finito", fermo);
      const dentro = $$("h1 .g-tu, h1 .g-jack, .g-tel .g-chat.g-ora .g-bolla, .g-tel .g-chat.g-ora .g-esito, .g-corpo.g-ora .g-conv > ul > li, .g-corpo.g-ora .g-dida, .g-corpo.g-ora .g-r, .g-dice.solo-nuovi, .g-nota, .g-coppia, .g-storia .g-colonne button");
      ver(dentro.length > 24 && dentro.every(siVede), "si legge tutto", [dentro.length, dentro.filter((e) => !siVede(e)).map((e) => e.className + e.textContent).slice(0, 3)]);
      const fatica = await lavoro(12000); ver(punto() === fermo && fatica[0] <= 1 && fatica[1] <= 1, "e resta ferma", [punto(), fatica]);
      $$(".g-tacca")[1].click(); await aspetta(300); ver(punto() === "2 pronto" && siVede($(".g-detto.g-ora .g-jack")), "le ore si toccano lo stesso, una alla volta", punto());
      $$(".g-tacca")[3].click(); await aspetta(300); ver(punto() === "4 pronto" && $$(".g-fila .g-foglio").length === 3 && $$(".g-fila .g-foglio").every(siVede), "fino ai tre lavori della sera", punto());
    }
    ver(!window.__errori.length, "nessun errore nella pagina", window.__errori.slice(0, 3));
  } catch (e) { righe.push("FAIL la prova si e' fermata: " + (e.stack || e)); }
  const pre = document.createElement("pre"); pre.id = "esito-prove"; pre.textContent = righe.concat("FINE-PROVE").join("\n"); document.body.append(pre);
})();
'''
TESSERA = json.dumps({"g": "2026-12-16", "p": "pro", "dal": "2026-12-19"})
# (prova, ora, chi guarda, misura della finestra, opzioni in piu', quanti controlli almeno)
PROVE = [("computer", "10:30", "", "1440,900", [], 41), ("telefono", "10:30", "", "520,900", [], 35), ("finestra", "12:00", "", "860,780", [], 8), ("giri", "10:30", "", "1280,800", [], 9),
         ("chi-paga", "22:00", TESSERA, "520,900", [], 12), ("ferma", "13:00", "", "1280,900", ["--force-prefers-reduced-motion"], 9)]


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
    conta = ("<script>window.__fotogrammi = 0; window.__timer = 0; { const dopo = window.setTimeout.bind(window); window.setTimeout = (...a) => { window.__timer++; return dopo(...a); };"
             "window.requestAnimationFrame = (f) => dopo(() => { window.__fotogrammi++; f(performance.now()); }, 16); } window.cancelAnimationFrame = clearTimeout;"
             " { const muovi = Element.prototype.animate; Element.prototype.animate = function (...a) { const x = muovi.apply(this, a); if (this.matches('.g-sole') && !window.__salita && x.effect.getKeyframes()[0]?.transform) window.__salita = x; return x; }; }</script>")
    # Il carattere vero del sito, scritto dentro la pagina: da un file il browser non lo carica, e con un altro le righe vanno a capo altrove
    facce = re.findall(r"@font-face \{.*?\}", (STATIC / "font" / "inter.css").read_text(encoding="utf-8"), re.S)
    carattere = "".join(re.sub(r'url\("/static/([^"?]+)[^"]*"\)', lambda m: 'url("data:font/woff2;base64,' + base64.b64encode((STATIC / m[1]).read_bytes()).decode() + '")', f)
                        for f in facce if "/inter-latin" in f)
    ver("base64," in carattere, "il carattere del sito c'e'")
    pagina = pagina.replace("</head>", "<style>" + carattere + "*, *::before, *::after { transition: none !important; animation: none !important; }</style></head>", 1)
    pagina = re.sub(r"<head[^>]*>", lambda m: m[0] + '<meta charset="utf-8"><script src="prima.js"></script>' + conta, pagina, count=1)
    pagina = pagina.replace("</body>", '<script src="dopo.js"></script></body>')
    (cartella / "pagina.html").write_text(pagina, encoding="utf-8")
    (cartella / "prima.js").write_text(PRIMA, encoding="utf-8")
    (cartella / "dopo.js").write_text("window.__momenti = " + json.dumps(momenti) + ";\n" + "window.__pezzi = " + json.dumps(pezzi_carta) + ";\n" + DOPO, encoding="utf-8")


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
                       f"--user-data-dir={cartella / 'profilo'}", f"--window-size={misura}", "--virtual-time-budget=160000", "--dump-dom", *(opzioni or ["--force-prefers-no-reduced-motion"]),   # i Windows di GitHub hanno le animazioni spente: li' la scena sta ferma apposta (2/1/2027)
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
