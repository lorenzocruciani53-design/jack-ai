"""Quello che entra in Jack da fuori (librerie, attrezzi di GitHub, pezzi dell'app Android) e' proprio quello scelto da noi.
- ogni libreria con la versione esatta e l'impronta, anche quelle che si portano dietro le altre (scripts/blocca_librerie.py);
- gli attrezzi di GitHub fissati al codice esatto, non a un nome che si puo' spostare;
- chi costruisce Jack puo' solo leggere il progetto; chi pubblica puo' scrivere, ma li' di altri non gira niente.

Se fallisce dopo aver cambiato una libreria: si cambia il file .in (non il .txt) e si lancia scripts/blocca_librerie.py."""
import fnmatch, json, os, pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "scripts"))
import blocca_librerie  # noqa: E402

ok = True


def ver(cond, nome, extra=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


def leggi(nome):
    return (RADICE / nome).read_text(encoding="utf-8")


def pari(nome):
    """I nomi delle librerie si scrivono in tanti modi: PyQt6_sip e pyqt6-sip sono la stessa."""
    return re.sub(r"[-_.]+", "-", nome).lower()


# ================================================================== le librerie
RIGA = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*(==|>=)?\s*([^\s;\\]*)\s*(?:;\s*([^\\\n]*?))?\s*\\?$", re.M)


def elenco(nome):
    """{libreria: {versioni}} di un file, e le righe che non si capiscono."""
    trovate, strane = {}, []
    for riga in leggi(nome).splitlines():
        if not riga.strip() or riga.lstrip().startswith(("#", "--hash=", "-c ")):
            continue
        m = RIGA.match(riga)
        if not m:
            strane.append(riga)
            continue
        trovate.setdefault(pari(m.group(1)), set()).add((m.group(2) or "", m.group(3)))
    return trovate, strane


bloccati = {}
for scelte in blocca_librerie.ELENCHI:
    tutte = scelte.removesuffix(".in") + ".txt"
    voglio, strane1 = elenco(scelte)
    bloccate, strane2 = elenco(tutte)
    bloccati[tutte] = bloccate
    ver(not strane1 and not strane2, f"{tutte}: solo nomi e versioni, niente indirizzi", strane1 + strane2)
    ver(all(s == "==" and v for x in bloccate.values() for s, v in x), f"{tutte}: ogni versione e' esatta",
        [n for n, x in bloccate.items() if any(s != "==" for s, _ in x)])
    blocchi = re.split(r"(?m)^(?=[A-Za-z0-9])", leggi(tutte))[1:]
    ver(len(blocchi) == sum(len(x) for x in bloccate.values()) and all(re.search(r"--hash=sha256:[0-9a-f]{64}\b", b) for b in blocchi),
        f"{tutte}: ogni libreria ha la sua impronta", [b.split()[0] for b in blocchi if "--hash=sha256:" not in b])
    manca = [n for n, x in voglio.items() if n not in bloccate or any(s == "==" and ("==", v) not in bloccate[n] for s, v in x)]
    ver(voglio and not manca, f"{tutte} e' quello di {scelte}: dopo un cambio si lancia scripts/blocca_librerie.py", manca)
    ver(f"da {scelte}" in leggi(tutte).splitlines()[0], f"{tutte} dice che non si cambia a mano")
comuni = set(bloccati["requirements.txt"]) & set(bloccati["requirements_finestra.txt"])
ver(comuni and all(bloccati["requirements.txt"][n] == bloccati["requirements_finestra.txt"][n] for n in comuni),
    "il server e la finestra non si litigano le versioni", [n for n in comuni if bloccati["requirements.txt"][n] != bloccati["requirements_finestra.txt"][n]])
ver(blocca_librerie.scelte("a==1\nB.c[x]==2; sys_platform == \"linux\"\nd>=3\n# e==4\nf\n") == ["B.c", "a"], "quelle con la versione scelta da noi si prendono anche appena uscite")
ver(blocca_librerie.GIORNI >= 7, "le altre solo se in giro da almeno una settimana")

scelti = json.loads(leggi("mobile/package.json"))
lock = json.loads(leggi("mobile/package-lock.json"))
pezzi = {k: v for k, v in lock["packages"].items() if k}
ver(all(re.fullmatch(r"\d+\.\d+\.\d+", v) for g in ("dependencies", "devDependencies") for v in scelti[g].values())
    and all(lock["packages"][""][g] == scelti[g] for g in ("dependencies", "devDependencies"))
    and all(pezzi["node_modules/" + n]["version"] == v for g in ("dependencies", "devDependencies") for n, v in scelti[g].items()),
    "app Android: i pezzi scelti hanno la versione esatta, e l'elenco bloccato e' il loro")
ver(len(pezzi) > 50 and all(str(p.get("integrity")).startswith("sha512-") and str(p.get("resolved")).startswith("https://registry.npmjs.org/") for p in pezzi.values()),
    "app Android: ogni pezzo ha la sua impronta e viene dal registro ufficiale", [k for k, p in pezzi.items() if not p.get("integrity")][:5])
ver(not [k for k, p in pezzi.items() if p.get("hasInstallScript")], "app Android: nessun pezzo chiede di far partire un programma installandosi")

# ================================================================== le ricette di GitHub
RICETTE = {f.name: f.read_text(encoding="utf-8") for f in sorted((RADICE / ".github" / "workflows").glob("*.yml"))}
NOSTRI = {"actions/checkout", "actions/setup-python", "actions/setup-java", "actions/setup-node", "actions/upload-artifact", "actions/download-artifact",
          "azure/artifact-signing-action"}
codici: dict[str, set] = {}
for nome, testo in RICETTE.items():
    usi = re.findall(r"(?m)^\s*(?:- )?uses:\s*(.+?)\s*$", testo)
    male = [u for u in usi if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}  # v\d+(\.\d+)*", u)]
    ver(not male, f"{nome}: attrezzi fissati al codice esatto, con la versione scritta accanto", male)
    for u in usi:
        chi, _, codice = u.partition("@")
        codici.setdefault(chi, set()).add(codice)
    ver(testo.count("persist-credentials: false") == len([u for u in usi if u.startswith("actions/checkout@")]),
        f"{nome}: chi prende il codice non si lascia dietro le chiavi del progetto")
    ver(not re.search(r"(?m)^\s*(pull_request_target|workflow_run|issue_comment|issues|discussion)\b\s*:", testo), f"{nome}: non parte per mano di chi passa di qui")
    # Quello che finisce dentro un comando non lo puo' scrivere un estraneo (il titolo di una richiesta, il testo di un commit...).
    dentro = {e.strip() for blocco in re.findall(r"(?ms)^\s*(?:- )?run:(.*?)(?=^\s*(?:- )?(?:name|uses|env|if|id|with|shell|working-directory|timeout-minutes|[\w-]+):|\Z)", testo)
              for e in re.findall(r"\$\{\{(.*?)\}\}", blocco)}
    strane = [e for e in dentro if not re.fullmatch(r"github\.(sha|token|repository|ref)|matrix\.\w+|runner\.temp|endsWith\(matrix\.\w+, '-intel'\) && '[\d.]+' \|\| '[\d.]+'", e)]
    ver(not strane, f"{nome}: nei comandi solo parole nostre", strane)
ver(set(codici) <= NOSTRI, "attrezzi di GitHub, e nessun altro (la firma Microsoft e' di Microsoft)", set(codici) - NOSTRI)
ver(all(len(c) == 1 for c in codici.values()), "lo stesso attrezzo ha lo stesso codice dappertutto", {k: v for k, v in codici.items() if len(v) > 1})

# --- quello che si installa
versioni = {n: {v for _, v in x} for n, x in bloccati["desktop/librerie.txt"].items()}
for nome, testo in RICETTE.items():
    comandi = re.findall(r"pip install ([^\n]*(?:\n {10,}[a-z][^\n]*==[^\n]*)*)", testo)
    for c in comandi:
        c = c.strip().rstrip('"')
        if nome == "pc-finti.yml":   # il banco di prova: nessuna chiave e niente da pubblicare, ma le stesse versioni dei Jack veri
            c = re.sub(r"cryptography==\$\{\{[^}]*'([\d.]+)' \|\| '([\d.]+)' \}\}", r"cryptography==\1 cryptography==\2", c)
            messi = [x for x in c.split() if not x.startswith("-")]
            male = [x for x in messi if "==" not in x or x.split("==")[1] not in versioni.get(pari(x.split("==")[0]), ())]
            ver(messi and not male, f"{nome}: le stesse versioni dei Jack veri ({len(messi)} librerie)", male)
        else:
            m = re.search(r"-r (\S+)$", c)
            ver(m and m.group(1) in bloccati and "--require-hashes" in c, f"{nome}: si installa solo da un elenco bloccato ({m and m.group(1)})", c)
android = RICETTE["build-android.yml"]
ver("npm ci --ignore-scripts" in android and "npm install" not in android and len(re.findall(r"\bnpx\b", android)) == len(re.findall(r"\bnpx --no -- cap ", android)) == 2,
    "app Android: solo i pezzi dell'elenco, e nessuno preso al volo")
for nome, testo in RICETTE.items():
    for passo in re.split(r"(?m)^      - ", testo)[1:]:
        if re.search(r"curl [^\n]*-o |Invoke-WebRequest", passo):
            ver(re.search(r"sha256sum -c|Get-FileHash", passo), f"{nome}: quello che si scarica si controlla prima di usarlo", passo[:80])

# --- chi puo' scrivere
try:
    import yaml
except ImportError:
    yaml = None
ver(yaml or os.environ.get("CI") is None, "le ricette si leggono (su GitHub sempre)")
if yaml:
    DI_ALTRI = re.compile(r"pip3? install|npm |npx |gradlew|apt-get|choco |PyInstaller|pwsh|python(?!3 desktop/firma_aggiornamento\.py)")
    scrivono = []
    for nome, testo in RICETTE.items():
        ricetta = yaml.safe_load(testo)
        ver(isinstance(ricetta.get("permissions"), dict), f"{nome}: dice che cosa puo' fare", ricetta.get("permissions"))
        for lavoro, d in ricetta["jobs"].items():
            permessi = d.get("permissions", ricetta["permissions"])
            if "write" not in str(permessi):
                continue
            scrivono.append(f"{nome}/{lavoro}")
            ver(permessi == {"contents": "write"}, f"{nome}/{lavoro}: scrive solo nel progetto", permessi)
            attrezzi = {p["uses"].split("@")[0] for p in d["steps"] if p.get("uses")}
            girano = [p["run"] for p in d["steps"] if p.get("run") and DI_ALTRI.search(p["run"])]
            ver(attrezzi <= {"actions/checkout", "actions/download-artifact"} and not girano,
                f"{nome}/{lavoro}: puo' scrivere, e li' di altri non gira niente", (attrezzi, girano))
            if nome.startswith("build-"):
                ver("github.ref == 'refs/heads/main'" in d["if"], f"{nome}/{lavoro}: si pubblica solo da main")
            # Quello che arriva da chi costruisce non si mette sopra al codice: potrebbe portare un altro dei programmi che girano qui, col permesso di scrivere.
            arrivi = [(p.get("with") or {}).get("path", "") for p in d["steps"] if str(p.get("uses")).startswith("actions/download-artifact@")]
            ver(all(re.fullmatch(r"arrivo|esiti", x) for x in arrivi) and (not nome.startswith("build-") or len(arrivi) == 1), f"{nome}/{lavoro}: quello che arriva sta in una cartella sua", arrivi)
            ver(not any(re.search(r"(?:bash|python3?|sh|\.) +\"?(?:arrivo|esiti)/", p.get("run", "")) for p in d["steps"]), f"{nome}/{lavoro}: e da li' non parte niente")
            if "esiti" in arrivi:
                gira = next(p["run"] for p in d["steps"] if "git init" in p.get("run", ""))
                ver(0 <= gira.find("find esiti -iname '.git*' -prune -exec rm -rf") < gira.index("git init"), f"{nome}/{lavoro}: nessuno porta le sue impostazioni di git", gira)
    ver(set(scrivono) == {"build-windows.yml/pubblica", "build-linux.yml/pubblica", "build-mac.yml/pubblica-intel", "build-mac.yml/pubblica-apple", "build-android.yml/pubblica",
                          "pubblica-aggiornamenti-firmati.yml/pubblica", "pubblica-android-firmata.yml/pubblica", "pc-finti.yml/esiti"},
        "scrivono solo quelli che pubblicano", scrivono)

# ================================================================== chi pubblica (scripts/pubblica_rilascio.sh)
bash = shutil.which("bash")
if sys.platform == "win32":  # quello di Git: quello di Windows e' un altro (WSL)
    git = shutil.which("git")
    vicino = [p / "bin" / "bash.exe" for p in pathlib.Path(git).resolve().parents] if git else []
    bash = next((str(p) for p in vicino if p.is_file()), None)
if bash:
    # Un GitHub finto che si ricorda i file del rilascio: ognuno ha il suo numero, e due con lo stesso nome non ci stanno.
    FINTO = r'''#!/bin/bash
echo "$*" >> "$DIARIO"
case "$1 $2" in
  "release view")
    if [ -n "$NUOVO" ] && [ ! -e creato ]; then exit 1; fi
    if [ "$4" = --json ]; then
      nome=$(sed -n 's/.*[.]name == "\([^"]*\)".*/\1/p' <<< "$7")
      if [ -e "rilascio/$nome" ]; then echo "https://api.github.com/repos/x/releases/assets/$(head -1 "rilascio/$nome") $(tail -n +2 "rilascio/$nome" | wc -c | tr -d ' ')"; fi
    fi;;
  "release create") : > creato;;
  "release upload")
    nome=$(basename "$4")
    n=$(grep -c "release upload .*/$nome --clobber" "$DIARIO")
    if [ "$nome" = "$MUORE" ]; then kill -9 $PPID; fi
    if [ "$n" -le "${CADE:-0}" ]; then exit 1; fi
    { echo "$RANDOM$RANDOM$RANDOM"; if [ -n "$MOZZO" ]; then head -c 3 "$4"; else cat "$4"; fi; } > "rilascio/$nome";;
  "api -X")
    quale=$(grep -lx -- "${4##*/}" rilascio/* | head -1)
    if [ "$3" = DELETE ]; then rm "$quale"; if [ -n "$FERMA" ]; then kill -TERM $PPID; fi
    else [ ! -e "rilascio/${6#name=}" ] || exit 1; mv "$quale" "rilascio/${6#name=}"; if [ -n "$PERSA" ] && [ ! -e gia ]; then : > gia; exit 1; fi; fi;;
esac
'''
    TRE = ("Jack.exe", "Jack.exe.firma", "versione.txt")
    PRIMA, DOPO = {n: "vecchio " + n for n in TRE}, {n: "nuovo " + n for n in TRE}

    def pubblica(*file, **ambiente):
        """(com'e' finita, che cosa ha chiesto a GitHub, che cosa ha detto, che cosa c'e' adesso nel rilascio)"""
        with tempfile.TemporaryDirectory(prefix="jack_rilascio_") as t:
            t = pathlib.Path(t)
            (t / "gh").write_text(FINTO, encoding="utf-8", newline="\n")
            (t / "gh").chmod(0o755)
            (t / "arrivo").mkdir()
            (t / "rilascio").mkdir()
            for i, n in enumerate(TRE):
                (t / "arrivo" / n).write_text(DOPO[n], encoding="utf-8")
                if not ambiente.get("NUOVO"):
                    (t / "rilascio" / n).write_text(f"90{i}\n{PRIMA[n]}", encoding="utf-8", newline="\n")
            (t / "arrivo" / "vuoto").write_bytes(b"")
            (t / "s.sh").write_bytes((RADICE / "scripts" / "pubblica_rilascio.sh").read_bytes().replace(b"\r\n", b"\n"))
            r = subprocess.run([bash, "-c", 'PATH="$PWD:$PATH"; exec bash s.sh jack-prova "Jack di prova" "$@"', "x", "Un testo, con «virgolette» e $HOME", "false", *(f"arrivo/{f}" for f in file)],
                               cwd=t, capture_output=True, text=True, encoding="utf-8", timeout=90,
                               env={**os.environ, "DIARIO": "diario.txt", "ATTESA": "0", "GITHUB_SHA": "a" * 40, "TMPDIR": str(t).replace("\\", "/"), **ambiente})
            diario = (t / "diario.txt").read_text(encoding="utf-8").splitlines() if (t / "diario.txt").is_file() else []
            c_e = {f.name: f.read_text(encoding="utf-8").split("\n", 1)[1] for f in (t / "rilascio").iterdir()}
            return r.returncode, diario, r.stdout + r.stderr, c_e

    GIRI = {"bene": (TRE, {}), "manca": (("Jack.exe", "non-c-e"), {}), "vuoto": (("Jack.exe", "vuoto"), {}), "nessuno": ((), {}), "nuovo": (TRE, {"NUOVO": "1"}),
            "riprova": (TRE, {"CADE": "2"}), "cade": (TRE, {"CADE": "9"}), "mozzo": (TRE, {"MOZZO": "1"}), "fermato": (TRE, {"MUORE": "arrivo-versione.txt"}),
            "scambio": (TRE, {"FERMA": "1"}), "persa": (TRE, {"PERSA": "1"})}
    with ThreadPoolExecutor(4) as insieme:
        giri = dict(zip(GIRI, insieme.map(lambda g: pubblica(*g[0], **g[1]), GIRI.values())))
    esito, fatto, detto, c_e = giri["bene"]
    ver(esito == 0 and c_e == DOPO, "i file nuovi prendono il posto di quelli di prima, e non resta niente di provvisorio", giri["bene"])
    primi = [i for i, x in enumerate(fatto) if x.startswith("api -X DELETE")]
    ver(len(primi) == 3 and max(i for i, x in enumerate(fatto) if "release upload" in x) < min(primi)
        and [x.split("name=")[1] for x in fatto if x.startswith("api -X PATCH")] == list(TRE), "si toglie qualcosa solo quando sono arrivati tutti, e la versione va per ultima", fatto)
    ver(any(x.startswith("release edit jack-prova") and "«virgolette» e $HOME" in x and "--latest=false" in x for x in fatto) and not any("create" in x for x in fatto),
        "titolo e testo arrivano come sono scritti", fatto)
    for nome in ("manca", "vuoto", "nessuno"):
        esito, fatto, detto, c_e = giri[nome]
        ver(esito == 1 and not fatto and c_e == PRIMA and (nome == "nessuno" or "non si pubblica niente" in detto), f"un file che non c'e' ({nome}): non si tocca niente", giri[nome])
    esito, fatto, _, c_e = giri["nuovo"]
    ver(esito == 0 and c_e == DOPO and any(x.startswith("release create jack-prova") and "--target " + "a" * 40 in x for x in fatto), "un rilascio che non c'e' ancora si crea", giri["nuovo"])
    esito, fatto, _, c_e = giri["riprova"]
    ver(esito == 0 and c_e == DOPO and sum("release upload" in x for x in fatto) == 9, "GitHub non risponde: si riprova", giri["riprova"])
    for nome, perche in (("cade", "non arriva"), ("mozzo", "arriva a meta'"), ("fermato", "e' fermato mentre arriva")):
        esito, _, _, c_e = giri[nome]
        ver(esito != 0 and {n: c_e.get(n) for n in TRE} == PRIMA, f"se un file {perche} resta in giro il Jack di prima, intero", giri[nome])
    for nome, perche in (("scambio", "chi ferma il lavoro proprio mentre si scambiano"), ("persa", "una risposta persa")):
        ver(giri[nome][0] == 0 and giri[nome][3] == DOPO, f"{perche} non lascia un buco", giri[nome])
else:
    print("--  bash non c'e': pubblica_rilascio.sh si prova altrove")

# ================================================================== un pezzo che cambia arriva ai PC
# app/pc_vivo.py stava dentro i programmi ma non fra i file che li fanno ricostruire: una correzione solo li' sarebbe rimasta su GitHub (24/12/2026).
for w in ("windows", "mac", "linux"):
    testo = leggi(f".github/workflows/build-{w}.yml")
    percorsi = re.findall(r'(?m)^      - "([^"]+)"', testo.split("workflow_dispatch")[0])
    dentro = re.findall(r"--hidden-import app\.(\w+)", testo)
    soli = [m for m in dentro if not any(fnmatch.fnmatch(f"app/{m}.py", p) for p in percorsi)]
    ver(len(dentro) > 20 and not soli, f"{w}: chi cambia un pezzo del programma lo fa ricostruire", soli)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
