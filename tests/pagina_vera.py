"""La pagina della chat aperta in un browser senza finestra, senza rete e senza server: serve alle prove che guardano
quello che succede davvero a schermo (per ora test_attese_pagina.py; test_fix_chat_pagina_vera.py ha la sua copia).

La pagina e' static/chat.html coi suoi file veri; prima di tutti gira FINTO (il finto server, che prende il posto di fetch) e
dopo tutti SCENARI, che scrive gli esiti con ver(). Serve Chrome o Edge: se non c'e' torna None (e la prova si salta)."""
import html
import os
import pathlib
import re
import shutil
import subprocess
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
FINTO = r'''
(() => {
  window.__errori = [];
  window.addEventListener("error", (e) => window.__errori.push(`${e.message} @${String(e.filename || "").split("/").pop()}:${e.lineno}`));
  window.addEventListener("unhandledrejection", (e) => window.__errori.push(`promessa: ${String((e.reason && (e.reason.stack || e.reason.message)) || e.reason).split("\n").slice(0, 3).join(" ")}`));
  const adesso = () => new Date().toISOString();
  const msg = (role, content) => ({ role, content, created_at: adesso() });
  const S = window.SERVER = {
    online: true, mandate: [], inCorso: {}, su: {}, fonte: null,
    elenco: ["A", "B", "C"].map((id) => ({ id, title: `Chat ${id}`, updated_at: adesso() })),
    chat: Object.fromEntries(["A", "B", "C"].map((id) => [id, [msg("user", `domanda ${id}`), msg("assistant", `risposta ${id}`)]])),
    // Un evento della diretta (static/diretta.js), come lo manderebbe il server.
    arriva: (e) => S.fonte.onmessage({ data: JSON.stringify(e) }),
    dette: (percorso) => S.mandate.filter((m) => m.dove === percorso).map((m) => m.corpo),
  };
  try { localStorage.clear(); localStorage.setItem("jack-lingua-app", "it"); } catch { /* senza memoria */ }
  window.EventSource = class { static CLOSED = 2; constructor() { S.fonte = this; this.readyState = 1; } close() { this.readyState = 2; } };
  const json = (dati, status = 200) => new Response(JSON.stringify(dati), { status, headers: { "Content-Type": "application/json" } });
  window.fetch = async (input, init = {}) => {
    const metodo = (init.method || "GET").toUpperCase();
    const url = String(typeof input === "string" ? input : input.url).replace(/^file:\/\/\/[A-Za-z]:/, "");
    const percorso = url.split("?")[0], q = new URLSearchParams(url.split("?")[1] || "");
    if (!S.online) throw new TypeError("Failed to fetch");
    if (metodo === "POST" && typeof init.body === "string") S.mandate.push({ dove: percorso, corpo: JSON.parse(init.body) });
    if (S.su[percorso]) return S.su[percorso](init, q);
    const m = percorso.match(/^\/api\/conversations\/([^/]+)\/messages$/);
    if (m) return json({ messages: S.chat[m[1]] || [] });
    if (percorso === "/api/conversations") return json({ conversations: S.elenco, projects: [], pin_impostato: false, sbloccato: false });
    if (percorso === "/api/chat/in-corso") return json(S.inCorso[q.get("conv")] || { in_corso: false, testo: "" });
    if (percorso === "/api/whoami") return json({ username: "prova", email: "prova@esempio.it" });
    if (percorso === "/api/preferenze") return json({ preferenze: { nome_preferito: "Prova" } });
    if (percorso.startsWith("/api/conversations/") || percorso.startsWith("/api/attesa/")) return json({ ok: true });
    return json({ error: "non c'e'" }, 404);
  };
  // La risposta a un messaggio: gli eventi partono quando lo decide la prova (S.manda), l'ultimo e' «fine».
  S.su["/api/chat"] = (init) => {
    const conv = init.body.get("conversation_id"), testo = init.body.get("message"), enc = new TextEncoder();
    let c;
    const corpo = new ReadableStream({ start(x) { c = x; } });
    S.manda = (e) => c.enqueue(enc.encode("data:" + JSON.stringify(e) + "\n\n"));
    S.finisci = (reply) => {
      S.chat[conv] = [...(S.chat[conv] || []), msg("user", testo), msg("assistant", reply)];
      S.manda({ t: "fine", d: { status: 200, corpo: { reply, conversation_id: conv } } });
      c.close();
    };
    S.manda({ t: "conv", d: conv });
    return new Response(corpo, { status: 200, headers: { "Content-Type": "text/event-stream" } });
  };
})();
'''
AIUTI = r'''
const __esiti = [];
const ver = (c, m, extra) => __esiti.push((c ? "OK   " : "FAIL ") + m + (c || extra === undefined ? "" : "  [" + (typeof extra === "string" ? extra : JSON.stringify(extra)) + "]"));
const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
const finche = async (cond, ms = 8000) => { const fine = Date.now() + ms; while (!cond() && Date.now() < fine) await pausa(20); return !!cond(); };
const uno = (s) => document.querySelector(s), tutti = (s) => [...document.querySelectorAll(s)];
const S = window.SERVER;
'''


def trova_browser() -> str | None:
    if os.environ.get("JACK_SENZA_BROWSER"):
        return None
    scelto = os.environ.get("JACK_BROWSER_PROVA")
    if scelto:
        return scelto if pathlib.Path(scelto).exists() else None
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        for pezzi in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe")):
            if base and pathlib.Path(base, *pezzi).exists():
                return str(pathlib.Path(base, *pezzi))
    for nome in ("Google Chrome", "Microsoft Edge"):
        if pathlib.Path(f"/Applications/{nome}.app/Contents/MacOS/{nome}").exists():
            return f"/Applications/{nome}.app/Contents/MacOS/{nome}"
    return next((t for t in map(shutil.which, ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge")) if t), None)


# Un telefono: lo si capisce dal nome del browser e dal dito al posto del mouse (static/aspetto.js, JACK_COMPUTER).
TELEFONO = ("--user-agent=Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36",
            "--blink-settings=primaryPointerType=2,availablePointerTypes=2,primaryHoverType=1,availableHoverTypes=1")
# Un computer: col mouse, anche dove non c'e' attaccato niente (le macchine di prova di GitHub).
COMPUTER = ("--blink-settings=primaryPointerType=4,availablePointerTypes=4,primaryHoverType=2,availableHoverTypes=2",)


def prova(scenari: str, coda: str = "", secondi: int = 120, miei: tuple = (), telefono: bool = False, code: bool = False) -> list[str] | None:
    """Apre la pagina, fa girare gli scenari e ritorna le righe «OK   …» / «FAIL …». None: qui un browser non parte.
    miei: i file in cui un errore non preso e' un difetto (gli altri si segnalano e basta).
    code: la pagina di Jack Code, coi suoi script davanti agli altri come fa rotte_accesso.py."""
    browser = trova_browser()
    if not browser:
        return None
    cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-pagina-"))
    statici = (RADICE / "static").as_uri() + "/"

    def dentro(m):  # i file caricati subito vanno DENTRO la pagina: se no gli errori diventano «Script error.»
        file = RADICE / "static" / m.group(1)
        if not file.is_file():
            return m.group(0)
        sorgente = file.read_text(encoding="utf-8")
        if "<!--" in sorgente:
            return m.group(0)
        testo = "<script>\n" + sorgente.replace("</script", "<\\/script") + f"\n//# sourceURL={m.group(1)}\n</script>"
        if "defer" in m.group(2):
            rimandati.append(testo)
            return ""
        return testo
    rimandati: list[str] = []
    try:
        pagina = (RADICE / "static" / "chat.html").read_text(encoding="utf-8")
        if code:
            suoi = r'<script src="/static/(?:editor|code|pannello-browser|jackcode)\.js"[^>]*></script>'
            davanti = "\n".join(x.replace(" defer", "") for x in re.findall(suoi, pagina))
            pagina = re.sub(suoi, "", pagina).replace("<body>", '<body class="app-code">', 1)
            pagina = pagina.replace('<i id="prima-vista"', davanti + '<i id="prima-vista"', 1)
        pagina = re.sub(r'<script src="/static/([^"?]+)"([^>]*)></script>', dentro, pagina)
        pagina = re.sub(r'(src|href)="/static/([^"]+)"', lambda m: f'{m.group(1)}="{statici}{m.group(2)}"', pagina)
        pagina = re.sub(r'<link rel="manifest"[^>]*>', "", pagina)
        pagina = re.sub(r"<head[^>]*>", lambda m: m.group(0) + '\n<meta charset="utf-8" />\n<script>' + FINTO + "</script>", pagina, count=1)
        prima, corpo, dopo = pagina.rpartition("</body>")
        fine = ("<script>(async () => {" + AIUTI + "\ntry {\n" + scenari + '\nver(true, "arrivato in fondo");\n} catch (e) { ver(false, "scenari interrotti", String(e && e.stack || e)); }\n'
                'for (const e of window.__errori) __esiti.push("ERRORE-PAGINA " + e);\n'
                'const p = document.createElement("pre"); p.id = "esito-prove"; p.textContent = __esiti.join("\\n"); document.body.append(p);\n})();</script>')
        (cartella / "p.html").write_text(prima + "\n".join(rimandati) + fine + corpo + dopo, encoding="utf-8")
        r = subprocess.run([browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync",
                            "--disable-background-networking", "--disable-component-update", "--disable-default-apps", "--mute-audio",
                            "--lang=it-IT", "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={cartella / 'profilo'}",
                            "--window-size=" + ("500,900" if telefono else "1280,900"), *(TELEFONO if telefono else COMPUTER),
                            f"--virtual-time-budget={secondi * 1000}", "--dump-dom",
                            (cartella / "p.html").as_uri() + coda], capture_output=True, timeout=180)
        dom = r.stdout.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, OSError):
        return None
    finally:
        shutil.rmtree(cartella, ignore_errors=True)
    if "<html" not in dom:
        return None
    trovato = re.search(r'<pre id="esito-prove">(.*?)</pre>', dom, re.S)
    if not trovato:
        return ["FAIL la pagina non ha finito le prove (un file non si carica?)"]
    righe = []
    for riga in html.unescape(trovato.group(1)).split("\n"):
        if riga.startswith("ERRORE-PAGINA "):
            suo = any(n in riga for n in miei)
            riga = ("FAIL errore non gestito: " if suo else "NOTA errore in un altro file: ") + riga[14:300]
        righe.append(riga)
    return righe
