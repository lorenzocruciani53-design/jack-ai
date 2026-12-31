"""I pulsanti sotto la risposta sono parole dell'utente: «Vuoi che stampi l'avviso?» diventa «Stampa l'avviso» (static/interattivi.js, 1/1/2027)."""
import json, os, pathlib, shutil, subprocess, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
node = shutil.which("node") or next((str(p) for p in [pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe"] if p.is_file()), None)
if not node:
    print("saltata: qui non c'è niente che esegua JavaScript")
    sys.exit(0)
CASI = {
    "Vuoi che stampi l'avviso per il cancello?": "Stampa l'avviso per il cancello",
    "Vuoi che ti prepari la tua lista della spesa?": "Preparami la mia lista della spesa",
    "Vuoi che cerchi un altro albergo?": "Cerca un altro albergo", "Vuoi che ti spieghi il secondo punto?": "Spiegami il secondo punto",
    "Vuoi che lo traduca in inglese?": "Traducilo in inglese", "Vuoi che te lo traduca in inglese?": "Traducimelo in inglese",
    "Vuoi che ti faccia un esempio?": "Fammi un esempio", "Vuoi che lo faccia più corto?": "Fallo più corto", "Vuoi che faccia il conto?": "Fai il conto",
    "Vuoi che ti dica i prezzi?": "Dimmi i prezzi", "Vuoi che io scriva la mail?": "Scrivi la mail", "Vuoi che invii il file?": "Invia il file",
    "Vuoi che cominci dal primo?": "Comincia dal primo", "Vuoi che mangi?": "Mangia", "Vuoi che consigli un vino?": "Consiglia un vino", "Vuoi che copi il testo?": "Copia il testo", "Vuoi che lasci lo spazio?": "Lascia lo spazio",
    "Vuoi una versione più corta?": "Vorrei una versione più corta", "Vuoi sapere quanto costa?": "Vorrei sapere quanto costa",
    # queste restano come sono
    "Quanto costa in tutto?": None, "Fammi un esempio": None, "Vuoi che sia più corto?": None, "Vuoi che ti ricordi di quando ti chiama?": None, "E se piove?": None,
    "Vuoi aiutarti con un esempio?": None, "Vuoi che vada bene?": None, "Vuoi che Luigi venga con noi?": None, "Vuoi che tutti vedano il file?": None, "Vuoi che sposti i file e cancelli i doppioni?": None, "Do you want more?": None, "Vuoi che abbia un titolo?": None, "Vuoi che gli dia una data?": None, "Vuoi che gli mandi una mail?": None,
}
prog = ("global.window=globalThis;global.document={documentElement:{dataset:{}},getElementById:()=>null,addEventListener(){},querySelector:()=>null};"
        "new Function(require('fs').readFileSync(process.argv[1],'utf8'))();"
        "const c=JSON.parse(process.argv[2]);console.log(JSON.stringify(c.map(x=>window.proposteDi('Ecco.\\n\\n```suggerimenti\\n- '+x+'\\n```'))))")
r = subprocess.run([node, "-e", prog, str(RADICE / "static/interattivi.js"), json.dumps(list(CASI))], capture_output=True, encoding="utf-8", timeout=60, env={**os.environ, "ELECTRON_RUN_AS_NODE": "1"})
if r.returncode or not r.stdout.strip():
    print("FAIL la pagina non parte", r.stderr[-800:])
    sys.exit(1)
ok = True
for (domanda, attesa), avuta in zip(CASI.items(), json.loads(r.stdout)):
    bene = avuta == [attesa or domanda]
    ok = ok and bene
    print("OK  " if bene else "FAIL", domanda, "->", avuta)
print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
