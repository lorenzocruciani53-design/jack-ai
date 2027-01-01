// Le abilita' che Jack si costruisce (app/abilita.py): il programma Python che ha scritto per rispondere gira qui, nel browser di chi ha
// mandato il messaggio. Sta in un Worker (la pagina resta fluida e lo si puo' fermare sempre) dentro una cornice isolata le cui regole
// vietano la rete (/code/riquadro/chiuso): quello che l'utente ha scritto non esce. I pezzi di Python, e solo quelli, li prende la pagina.
// Finche' Jack non ne ha bisogno non si carica niente.
(() => {
  const PYTHON = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/"; // lo stesso di code.js
  const CORNICE = "/code/riquadro/chiuso?v=1";
  const CARICA = 75000, GIRA = 25000, RIPOSO = 120000; // millesimi
  let vivo = null, coda = Promise.resolve();

  const SORGENTE = `
    const PYTHON = ${JSON.stringify(PYTHON)}, attesi = [];
    self.fetch = (x) => new Promise((si, no) => postMessage({ t: "porta", d: String(x?.url || x), n: attesi.push({ si, no }) - 1 }));
    const script = async (nome) => importScripts(URL.createObjectURL(await (await fetch(PYTHON + nome)).blob()));
    let py;
    const base64 = (b) => { let s = ""; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); };
    onmessage = async (e) => {
      if ("pezzo" in e.data) {
        const { pezzo, dati, tipo } = e.data;
        return dati ? attesi[pezzo].si(new Response(dati, { headers: { "Content-Type": tipo } })) : attesi[pezzo].no(new TypeError("Failed to fetch"));
      }
      const { codice, prova, dati } = e.data;
      let uscita = "", nellaProva = false;
      try {
        if (!py) { await Promise.all([script("pyodide.js"), script("pyodide.asm.js")]); py = await loadPyodide({ indexURL: PYTHON }); }
        await py.loadPackagesFromImports(codice + "\\n" + prova);
      } catch { return postMessage({ t: "esito", d: { senza_python: true } }); }
      postMessage({ t: "pronto" });
      const scrive = { batched: (s) => { if (uscita.length < 20000) uscita += s + "\\n"; } };
      py.setStdout(scrive); py.setStderr({ batched: () => {} });
      const spazio = py.globals.get("dict")();
      try {
        py.runPython("import os, shutil\\nos.chdir('/')\\nshutil.rmtree('/lavoro', ignore_errors=True)\\nos.makedirs('/lavoro')\\nos.chdir('/lavoro')\\nos.environ['MPLBACKEND'] = 'AGG'");
        spazio.set("__name__", "__main__");
        spazio.set("_testo", dati);
        py.runPython("import json\\ndati = json.loads(_testo)\\ndel _testo, json", { globals: spazio });
        await py.runPythonAsync(codice, { filename: "programma.py", globals: spazio });
        if (!uscita.trim() && spazio.has("risultato")) uscita = String(py.runPython("str(risultato)", { globals: spazio }));
        nellaProva = true;
        if (prova) await py.runPythonAsync(prova, { filename: "prova.py", globals: spazio });
        const file = [];
        let peso = 0;
        for (const nome of py.FS.readdir("/lavoro")) {
          const dove = "/lavoro/" + nome;
          if (nome[0] === "." || !py.FS.isFile(py.FS.stat(dove).mode)) continue;
          const b = py.FS.readFile(dove);
          if (file.length < 4 && (peso += b.length) <= 3145728) file.push({ nome, dati: base64(b) });
        }
        postMessage({ t: "esito", d: { uscita, file } });
      } catch (err) {
        const detto = String(err?.message || err).split("\\n").filter((r) => !/^\\s+File "\\/lib\\/|_pyodide|pyodide\\.asm/.test(r)).join("\\n").trim();
        postMessage({ t: "esito", d: { uscita, errore: detto.slice(-3000) || "errore", nella_prova: nellaProva } });
      } finally { spazio.destroy(); }
    };`;

  // La cornice col Worker dentro. Si usa per piu' programmi di fila e poi se ne va: Python occupa memoria, su un telefono tanta.
  function apri() {
    const cornice = document.createElement("iframe");
    const io = { cornice, pronta: false, daMandare: [], dice: null };
    const verso = (d, passa = []) => cornice.contentWindow?.postMessage(d, "*", passa);
    io.manda = (d) => (io.pronta ? verso(d) : io.daMandare.push(d));
    io.chiudi = () => { clearTimeout(io.riposo); window.removeEventListener("message", ascolta); cornice.remove(); if (vivo === io) vivo = null; };
    async function porta(n, indirizzo) {
      let dati = null, tipo = "";
      try { // solo un file di quella cartella, senza niente in coda: un indirizzo non deve poter portare fuori dei dati
        if (indirizzo.startsWith(PYTHON) && /^[\w.+-]{1,120}$/.test(indirizzo.slice(PYTHON.length))) {
          const r = await fetch(indirizzo, { credentials: "omit", referrerPolicy: "no-referrer" });
          if (r.ok) { tipo = r.headers.get("Content-Type") || ""; dati = await r.arrayBuffer(); }
        }
      } catch { /* niente rete */ }
      verso({ pezzo: n, dati, tipo }, dati ? [dati] : []);
    }
    function ascolta(e) {
      if (e.source !== cornice.contentWindow || !e.data) return;
      const { t, d, n } = e.data;
      if (e.data === "riquadro") {
        verso({ riquadro: `<!DOCTYPE html><script>
          try {
            const w = new Worker(URL.createObjectURL(new Blob([${JSON.stringify(SORGENTE).replace(/</g, "\\u003c")}], { type: "text/javascript" })));
            w.onmessage = (e) => parent.postMessage(e.data, "*");
            w.onerror = () => parent.postMessage({ t: "esito", d: { senza_python: true } }, "*");
            onmessage = (e) => { if (e.source === parent) w.postMessage(e.data, e.data.dati instanceof ArrayBuffer ? [e.data.dati] : []); };
            parent.postMessage({ t: "cornice" }, "*");
          } catch { parent.postMessage({ t: "esito", d: { senza_python: true } }, "*"); }
        <\/script>` });
      } else if (t === "cornice") { io.pronta = true; io.daMandare.splice(0).forEach((x) => verso(x)); }
      else if (t === "porta") porta(n, String(d));
      else io.dice?.(t, d);
    }
    window.addEventListener("message", ascolta);
    cornice.setAttribute("sandbox", "allow-scripts");
    cornice.setAttribute("aria-hidden", "true");
    cornice.style.display = "none";
    cornice.src = CORNICE;
    document.body.appendChild(cornice);
    return io;
  }

  function gira(lavoro) {
    return new Promise((fatto) => {
      const io = vivo ||= apri();
      clearTimeout(io.riposo);
      let orologio;
      const fine = (esito, butta) => {
        clearTimeout(orologio);
        io.dice = null;
        if (butta) io.chiudi(); else io.riposo = setTimeout(io.chiudi, RIPOSO);
        fatto(esito);
      };
      orologio = setTimeout(() => fine({ senza_python: true }, true), CARICA);
      io.dice = (t, d) => {
        if (t === "pronto") {
          clearTimeout(orologio);
          orologio = setTimeout(() => fine({ errore: "Il programma ci mette troppo (più di 25 secondi): serve una strada più veloce." }, true), GIRA);
        } else if (t === "esito") fine(d, d.senza_python);
      };
      io.manda({ codice: lavoro.codice, prova: lavoro.prova || "", dati: lavoro.dati });
    });
  }

  const manda = (id, corpo) => fetch(`/api/programma/${encodeURIComponent(id)}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo),
  });

  window.addEventListener("jack-programma", async (e) => {
    let lavoro;
    try { lavoro = JSON.parse(e.detail); } catch { return; }
    try { if (!(await (await manda(lavoro.id, { preso: true })).json()).ok) return; } catch { return; } // l'ha gia' preso un'altra pagina
    coda = coda.then(() => gira(lavoro)).then((esito) => manda(lavoro.id, esito)).catch(() => {});
  });
})();
