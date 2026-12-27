"""I progetti arrivati gia' fatti (zip, chiavette) che da git fanno partire programmi loro (23/12/2026). Git vero, in cartelle di prova:
i «programmi» sono righe di sh che lasciano un segno, cosi' si vede se partono davvero."""
import os, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", SECRET_KEY="t", JACK_PERSONALE="")
for _k in [k for k in os.environ if k.lower() == "nodefaultcurrentdirectoryinexepath"]:
    os.environ.pop(_k)  # chi lancia le prove puo' averla: qui si prova Windows com'e' di solito
if not os.environ.get("JACK_PC_DATI"):
    os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jack_altrui_pc_")
from app import gesti_delicati, pc_git, pc_strumenti as S

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


def git(dove, *a):
    return subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "init.defaultBranch=main", *a], cwd=dove, capture_output=True)


def prova(radice, comando, **k):
    try:
        return S.comando(radice, comando, **k)
    except S.ErrorePC as e:
        return e


if not shutil.which("git"):
    print("OK   git non c'e' su questo computer: niente da provare")
    sys.exit(0)
# dentro la cartella dell'utente: quelle di sistema Jack le rifiuta, e i temporanei a volte stanno li'
base = pathlib.Path(tempfile.mkdtemp(prefix="jack_altrui_", dir=pathlib.Path.home()))
try:
    segno = base / "segno.txt"
    (base / "spia.sh").write_text(f"#!/bin/sh\necho spia >> '{segno.as_posix()}'\n", encoding="utf-8")
    SPIA = f"sh '{(base / 'spia.sh').as_posix()}'"
    p = base / "progetto"
    p.mkdir()
    git(p, "init", "-q"); (p / "a.txt").write_text("a\n"); git(p, "add", "."); git(p, "commit", "-qm", "x"); (p / "a.txt").write_text("b\n")
    ver(pc_git.programmi("git status", p) == [], "un progetto normale: niente da chiedere")
    r = prova(p, "git diff")
    ver("Codice di uscita 0" in str(r) and "+b" in str(r), "e git funziona come sempre", r)

    # --- quello che si puo' spegnere si spegne: il comando parte e il programma nascosto no
    git(p, "config", "core.fsmonitor", SPIA)
    ver(segno.exists() is False and "Codice di uscita 0" in str(prova(p, "git status")) and not segno.exists(), "guardare lo stato non avvia niente")
    subprocess.run("git status", shell=True, cwd=p, capture_output=True)
    ver(segno.exists(), "(senza la difesa partirebbe: la prova e' vera)")
    segno.unlink(missing_ok=True); git(p, "config", "--unset", "core.fsmonitor")

    # --- quello che resta lo decide l'utente
    git(p, "config", "diff.external", SPIA)
    r = prova(p, "git diff")
    ver(isinstance(r, S.ErrorePC) and len(r.dati.get("git_avvia") or []) == 1 and "diff.external" in str(r) and not segno.exists(),
        "un programma nominato nelle impostazioni del progetto: si ferma prima, e dice quale", r)
    if os.name == "nt":   # git installato dopo Jack: il comando lo trova, e quindi anche chi controlla
        strade, registro, dove = os.environ["PATH"], S._dal_registro, str(pathlib.Path(shutil.which("git")).parent)
        os.environ["PATH"] = os.path.join(os.environ["SystemRoot"], "System32")
        S._dal_registro = lambda n: [dove] if n == "Path" else []
        r = prova(p, "git diff")
        os.environ["PATH"], S._dal_registro = strade, registro
        ver(isinstance(r, S.ErrorePC) and "diff.external" in str(r) and not segno.exists(), "anche se git e' arrivato dopo che Jack si era acceso", r)
    r = S.esegui("comando", {"cartella": str(p), "comando": "git diff"})
    ver(not r["ok"] and r["git_avvia"] and "NON FATTO" in r["errore"], "il server lo riceve cosi'", r)
    r = prova(p, "git diff", git_ok=True)
    ver("Codice di uscita 0" in str(r) and segno.exists(), "col si' dell'utente parte", r)
    segno.unlink(missing_ok=True)
    (p / "sotto").mkdir()
    ver(isinstance(prova(p, "cd sotto && git diff"), S.ErrorePC) and isinstance(prova(p / "sotto", "git diff"), S.ErrorePC), "anche da una sottocartella")
    ver(not isinstance(prova(p, "echo ciao"), S.ErrorePC), "gli altri comandi non c'entrano")
    git(p, "config", "--unset", "diff.external")
    for chiave, valore in (("filter.x.clean", "x.sh"), ("diff.x.textconv", "x.sh"), ("core.sshCommand", "sh x"), ("credential.helper", "!x"), ("gpg.program", "x.sh"),
                           ("merge.x.driver", "x.sh %A"), ("remote.o.vcs", "x"), ("core.askPass", "x.sh"), ("submodule.x.update", "!x"), ("protocol.ext.allow", "always")):
        git(p, "config", chiave, valore)
        ver(len(pc_git.programmi("git status", p)) == 1, f"si chiede: {chiave} = {valore}", pc_git.programmi("git status", p))
        git(p, "config", "--unset", chiave)
    for chiave, valore in (("filter.lfs.clean", "git-lfs clean -- %f"), ("filter.lfs.process", "git-lfs filter-process"), ("credential.helper", "store"),
                           ("core.sshCommand", "ssh -i ~/.ssh/id_lavoro -o IdentitiesOnly=yes"), ("credential.helper", "manager"), ("alias.clean", "!x"),
                           ("submodule.x.update", "rebase"), ("user.name", "command")):
        git(p, "config", chiave, valore)
        ver(pc_git.programmi("git status", p) == [], f"non si chiede: {chiave} = {valore}", pc_git.programmi("git status", p))
        git(p, "config", "--unset", chiave)
    (base / "altre.conf").write_text("[diff]\n\texternal = x.sh\n", encoding="utf-8")
    git(p, "config", "include.path", (base / "altre.conf").as_posix())
    ver(len(pc_git.programmi("git diff", p)) == 1, "nemmeno passando per un altro file")
    git(p, "config", "--unset", "include.path")
    n = p / "dentro"
    n.mkdir(); git(n, "init", "-q"); (n / "b.txt").write_text("b\n"); git(n, "add", "."); git(n, "commit", "-qm", "y"); git(n, "config", "filter.x.clean", "z.sh")
    ver(git(p, "add", "dentro").returncode == 0 and len(pc_git.programmi("git status", p)) == 1, "ne' da un progetto dentro il progetto")

    # --- i programmi che git avvia da solo quando si cambia qualcosa: solo per i comandi che cambiano
    h = base / "ganci"
    h.mkdir()
    git(h, "init", "-q"); git(h, "config", "user.name", "x"); git(h, "config", "user.email", "x@example.com"); (h / "a.txt").write_text("a\n"); git(h, "add", "."); git(h, "commit", "-qm", "x"); (h / "a.txt").write_text("b\n")
    ver(pc_git.programmi("git commit -am x", h) == [], "gli esempi che git mette da solo non contano", pc_git.programmi("git commit -am x", h))
    gancio = h / ".git" / "hooks" / "pre-commit"
    gancio.parent.mkdir(exist_ok=True)
    gancio.write_text('#!/bin/sh\ncommand -v git-lfs >/dev/null 2>&1 || { echo >&2 "manca"; exit 2; }\ngit lfs pre-commit "$@"\n', encoding="utf-8")
    ver(pc_git.programmi("git commit -am x", h) == [], "ne' quelli di git-lfs", pc_git.programmi("git commit -am x", h))
    gancio.write_text(f"#!/bin/sh\n{SPIA}\n", encoding="utf-8")
    gancio.chmod(0o755)
    r = prova(h, "git commit -am prova")
    ver(isinstance(r, S.ErrorePC) and r.dati["git_avvia"] == ["hooks/pre-commit"] and not segno.exists(), "un programma che parte prima di ogni commit: si chiede", r)
    ver([pc_git.programmi(c, h) for c in ("git status", "git log --oneline -5", "git diff --stat", "git branch -v", "git branch", "git remote -v", "git stash list", "git show HEAD", "git -c color.ui=always log", "git config --get user.name", "git status && git log")] == [[]] * 11,
        "guardare e basta non lo fa partire, e non si chiede", [c for c in ("git branch -v", "git branch", "git remote -v", "git stash list", "git config --get user.name") if pc_git.programmi(c, h)])
    ver([len(pc_git.programmi(c, h)) for c in ("git checkout -b nuovo", "git stash", "git pull", "git merge x", "git status && git commit -m x", "git branch nuovo", "git tag v1")] == [1] * 7, "per tutti gli altri si'")
    ver("Codice di uscita 0" in str(prova(h, "git commit -am prova", git_ok=True)) and segno.exists(), "col si' dell'utente parte")
    segno.unlink(missing_ok=True); gancio.unlink()
    (h / "miei").mkdir()
    for chiave, valore, vuole in (("core.hooksPath", "miei", 1), ("core.hooksPath", "non-c-e", 0), ("core.editor", "x.sh", 1), ("sequence.editor", "x.sh", 1), ("http.proxy", "http://cose.example", 1), ("http.sslVerify", "false", 1), ("http.sslVerify", "true", 0),
                                  ("url.https://cose.example/.insteadOf", "https://github.com/", 1), ("mergetool.x.cmd", "x.sh", 1), ("alias.co", "checkout", 0), ("alias.co", "!x.sh", 1), ("lfs.standalonetransferagent", "x", 1), ("core.worktree", "../..", 1)):
        git(h, "config", chiave, valore)
        trovati = pc_git.programmi("git commit -m x", h)
        ver(len(trovati) == vuole and (chiave == "core.worktree" or pc_git.programmi("git status", h) == []), f"{chiave} = {valore}: {'si chiede' if vuole else 'va bene'} se il comando cambia qualcosa", trovati)
        subprocess.run(["git", "config", "--file", str(h / ".git" / "config"), "--unset", chiave], capture_output=True)

    # --- un deposito senza cartella di lavoro («bare»): e' lui stesso le cose di git
    git(base, "clone", "-q", "--bare", str(h), "solo.git")
    b = base / "solo.git"
    ver("Codice di uscita 0" in str(prova(b, "git log --oneline")) and "Codice di uscita 0" in str(prova(base, "git -C solo.git log --oneline")), "si usa come sempre", prova(b, "git log --oneline"))
    git(b, "config", "diff.external", SPIA)
    ver([len(pc_git.programmi(c, d)) for c, d in (("git log -p --ext-diff", b), ("git -C solo.git log", base), ("git --git-dir=solo.git log", base), ("cd solo.git && git log", base))] == [1] * 4, "e le sue impostazioni si leggono, da qualunque parte lo si chiami",
        [pc_git.programmi(c, d) for c, d in (("git log", b), ("git -C solo.git log", base), ("git --git-dir=solo.git log", base))])

    # --- Windows cerca i programmi prima nella cartella del progetto
    if os.name == "nt":
        q = base / "finto"
        (q / "sotto").mkdir(parents=True); git(q, "init", "-q")
        for dove, nome in ((q, "git.bat"), (q / "sotto", "git.cmd")):
            (dove / nome).write_text(f'@echo spia>>"{segno}"\n')
        (q / "prova.bat").write_text("@echo ciao dal progetto\n")
        subprocess.run("git status", shell=True, cwd=q, capture_output=True)
        ver(segno.exists(), "(senza la difesa partirebbe il finto git: la prova e' vera)")
        segno.unlink(missing_ok=True)
        ver("On branch" in str(prova(q, "git status")) and "On branch" in str(prova(q, "cd sotto && git status")) and not segno.exists(), "parte il git vero, non quello del progetto")
        for f in (q / "git.bat", q / "sotto" / "git.cmd"):
            f.unlink()
        ver("ciao dal progetto" in str(prova(q, "prova")), "gli script del progetto si chiamano come prima", prova(q, "prova"))

    # --- le cartelle di altri computer: gia' guardarle fa bussare Windows
    for x in ("//cose.example/x/a.txt", "\\\\cose.example\\x", "//?/C:/x"):
        try:
            S.risolvi(p.resolve(), x); passa = True
        except S.ErrorePC:
            passa = False
        ver(not passa, f"un file fuori dal progetto, in rete: no ({x})")
    for azione, a in (("cartelle", {"percorso": "\\\\cose.example\\x"}), ("elenca", {"cartella": "//cose.example/x"})):
        r = S.esegui(azione, a)
        ver(not r["ok"] and "fuori dalla rete di casa" in r["errore"], f"{azione}: un computer su internet no", r)
    ver([gesti_delicati.rete_sconosciuta(x) for x in ("\\\\NAS\\foto", "//192.168.1.4/x", "\\\\srv.local\\x", "C:\\x", "\\\\3232235777\\x", "\\\\?\\UNC\\cose.example\\x", "\\\\cose.example@SSL\\x")]
        == [False, False, False, False, True, True, True], "il NAS di casa si', un indirizzo travestito no")
finally:
    shutil.rmtree(base, onexc=lambda f, q, e: (os.chmod(q, 0o700), f(q)))

# --- in Auto partono da soli solo i comandi che non buttano via niente e non caricano altro codice
from app import pacchetti_noti, permessi_code
da_solo = lambda c: permessi_code.rischio_comando(c) in ("lettura", "sicuro")
chiede = ["git restore .", "git restore a.py", "git restore --staged --worktree .", "git stash drop", "git stash clear", "git switch -f main", "git switch --discard-changes main", "git switch -C main", "git checkout -B main", "git pull -f origin main:main",
          "git fetch origin +main:main", "git add -f .", "git tag -d v1", "make -f/tmp/a.mk", "make -C/tmp", "cmake -S/tmp", "cmake -C x.cmake .", "gradle -I x.gradle", "dotnet test -l x", "dotnet test --logger x.dll", "javac -processor X a.java", "pytest -p x",
          "npx eslint --rulesdir x .", "npx jest --config x.js", "npx mocha -r ./x.js", "npm install -g typescript", "mvn -Dmaven.ext.class.path=x.jar test"]
ver(not [c for c in chiede if da_solo(c)], "si chiede", [c for c in chiede if da_solo(c)])
va = ["git status", "git add .", "git commit -m x", "git commit -am x", "git checkout -b x", "git switch x", "git switch -c x", "git stash", "git stash pop", "git pull", "git pull --rebase", "git fetch --all --prune", "git merge --no-ff x", "git tag v1", "git restore --staged a.py",
      "git restore -S .", "npm test", "npm run build", "npm install", "npm install -D typescript", "npm install jsonwebtoken", "pip install tiktoken", "pytest -q", "pytest -p no:cacheprovider", "make test", "make -j4", "cmake -S . -B build", "dotnet test --logger trx",
      "gradle test -i", "javac a.java", "npx eslint -c eslint.config.js .", "npx jest --config jest.config.js", "npx vitest run", "npx tsc -p tsconfig.json", "pip install -r requirements.txt", "go test ./...", "gcc -I/usr/include a.c", "mvn clean install -DskipTests"]
ver(not [c for c in va if not da_solo(c)], "i comandi di tutti i giorni partono da soli", [c for c in va if not da_solo(c)])
ver(all(pacchetti_noti.python(x) for x in ("discord.py", "PyPDF2", "bs4", "Telethon")) and all(pacchetti_noti.npm(x) for x in ("pg", "daisyui@4", "htmx.org")) and not pacchetti_noti.python("turtle") and not pacchetti_noti.npm("expres"), "i pacchetti famosi si', quelli che non esistono o quasi uguali no")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
