"""I progetti che, senza dirlo, fanno partire programmi loro quando si usa git (23/12/2026).

Gira sul PC, prima di ogni comando. Un progetto arrivato gia' fatto (uno zip, una chiavetta) porta con se' le sue impostazioni di
git, e quelle possono nominare un programma da usare per confrontare i file o per collegarsi: anche un comando che guarda soltanto
lo avvierebbe. Qui:
- ambiente(): le impostazioni che si possono spegnere senza cambiare il risultato si spengono sempre;
- programmi(): quelle che restano si leggono dai file, senza avviare niente. Se ce ne sono decide l'utente (ErrorePC «git_avvia»). Per i comandi che
  cambiano qualcosa contano anche i programmi che git avvia prima e dopo («hooks»), l'editor, e chi si mette in mezzo quando si scarica o si manda;
- su Windows un file col nome di un programma comune, messo nella cartella del progetto, non prende il posto di quello vero.
Le impostazioni dell'utente (quelle di tutto il PC) non si guardano: le ha scelte lui. Solo libreria standard.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

_SPENTE = (("core.fsmonitor", "false"), ("log.showSignature", "false"))
_USA_GIT = re.compile(r"(?i)(?:^|[\s&|;(\"'/\\])git(?:\.exe)?(?=[\s\"']|$)")
_VA_IN = re.compile(r"(?i)(?:^|[&|;(\n])\s*(?:cd|chdir|pushd|set-location|sl)\s+(?:/d\s+)?(\"[^\"\n]+\"|'[^'\n]+'|[^\s&|;<>()]+)")
_ALTROVE = re.compile(r"(?i)(?:\s-C\s+|--git-dir(?:=|\s+)|\bGIT_DIR=)(\"[^\"\n]+\"|'[^'\n]+'|[^\s&|;<>()]+)")   # git usato su un'altra cartella senza entrarci
_OPZIONI = r"(?:\s++(?:-[Cc]\s++(?:\"[^\"\n]*+\"|[^\s\"]\S*+)|--[\w-]++(?:=\S++)?+|-p|-P)(?=\s)){0,12}+"   # senza ripensamenti: un testo fatto apposta non la rallenta
# I comandi che guardano e basta: git non avvia ne' gli hooks ne' l'editor.
_GUARDA = re.compile(rf"(?i)git(?:\.exe)?[\"']?{_OPZIONI}\s+(?:status|log|show|diff|blame|annotate|grep|ls-files|ls-tree|ls-remote|rev-parse|rev-list|describe|shortlog|reflog(?!\s+(?:expire|delete))|"
                     r"cat-file|for-each-ref|show-ref|show-branch|name-rev|merge-base|whatchanged|count-objects|check-ignore|check-attr|cherry|range-diff|diff-(?:tree|index|files)|version|help|"
                     r"stash\s+(?:list|show)|worktree\s+list|submodule\s+status|config\s+(?:--(?:get|list)|-l)|"
                     r"(?:remote|branch|tag)(?=\s*(?:$|[&|;)\n]|-(?:v|vv|a|r|l)\b|--(?:list|all|remotes|show-current|contains|merged)\b|show\b|get-url\b)))(?=[\s\"')&|;]|$)")
# Le parole che in un file di impostazioni possono nominare un programma, o un altro file di impostazioni («path»).
_FORSE = re.compile(r"(?i)\b(?:external|command|textconv|clean|smudge|process|driver|sshcommand|gitproxy|askpass|program|defaultkeycommand|"
                    r"difffilter|uploadpack|receivepack|vcs|allow|update|cmd|helper|path|hookspath|editor|worktree|proxy|insteadof|pushinsteadof|sslverify|"
                    r"standalonetransferagent|alternaterefscommand|smtpserver|tocmd|cccmd|httpd|alias)\b")
_AVVIA = re.compile(r"(?i)diff\.external|diff\..+\.(?:command|textconv)|filter\..+\.(?:clean|smudge|process)|merge\..+\.driver|"
                    r"core\.(?:sshcommand|gitproxy|askpass)|gpg\.(?:.+\.)?program|gpg\.ssh\.defaultkeycommand|interactive\.difffilter|"
                    r"remote\..+\.(?:uploadpack|receivepack|vcs)|protocol\.ext\.allow|submodule\..+\.update|trailer\..+\.(?:command|cmd)|"
                    r"credential\.(?:.+\.)?helper")
_AVVIA_SE_CAMBIA = re.compile(r"(?i)core\.(?:hookspath|editor|alternaterefscommand|worktree)|sequence\.editor|(?:difftool|mergetool|browser|man)\..+\.(?:cmd|path)|tar\..+\.command|"
                              r"lfs\.(?:customtransfer\..+\.path|standalonetransferagent)|(?:http|remote)\.(?:.+\.)?proxy|http\.(?:.+\.)?sslverify|url\..+\.(?:push)?insteadof|"
                              r"sendemail\.(?:.+\.)?(?:smtpserver|tocmd|cccmd|headercmd)|instaweb\.(?:httpd|browser)|alias\..+")
_HOOKS = {"applypatch-msg", "pre-applypatch", "post-applypatch", "pre-commit", "pre-merge-commit", "prepare-commit-msg", "commit-msg", "post-commit", "pre-rebase", "post-checkout",
          "post-merge", "pre-push", "pre-receive", "update", "proc-receive", "post-receive", "post-update", "reference-transaction", "push-to-checkout", "pre-auto-gc", "post-rewrite",
          "sendemail-validate", "post-index-change"}
_DI_LFS = re.compile(r"(?m)^\s*(?:#.*|command -v git-lfs\b.*|git lfs [\w-]+ \"\$@\"|)\s*$")   # quelli che mette git-lfs, uguali per tutti
# Valori che non fanno partire niente di strano: git-lfs, i portachiavi di git, ssh con la chiave giusta.
_TRANQUILLO = re.compile(r"(?i)git-lfs (?:clean|smudge|filter-process)(?: --skip)?(?: -- %f| %f)?|(?:manager(?:-core)?|store|cache|wincred|osxkeychain|libsecret)"
                         r"(?: --timeout[= ]\d+)?|ssh(?:\.exe)?(?: +(?:-[46]|-o +IdentitiesOnly=yes|-p +\d+|-i +[\"']?[\w ~:./\\-]+[\"']?))*|"
                         r"never|none|checkout|rebase|merge|")
_COMUNI = {"git", "node", "npm", "npx", "pnpm", "yarn", "bun", "deno", "python", "python3", "py", "pip", "pip3", "uv", "ruff", "go", "cargo", "rustc",
           "dotnet", "java", "javac", "php", "ruby", "perl", "gcc", "g++", "clang", "code", "docker", "where", "where.exe", "whoami", "hostname",
           "findstr", "find", "grep", "rg", "cat", "ls", "head", "tail", "wc", "sort", "uniq", "tree", "more", "fc", "comp", "diff", "ping", "curl",
           "ipconfig", "systeminfo", "tasklist", "driverquery", "netstat", "powershell", "pwsh", "cmd", "timeout", "tar", "ssh"}
_QUANTI = 40  # progetti dentro il progetto, al massimo


def cartelle(testo: str, radice: Path) -> list[Path]:
    """Quella di partenza e quelle in cui il comando entra («cd sito && git status») o che dice a git («git -C sito status»). Mai un percorso di rete:
    gia' guardarlo bussa."""
    qui, trovate = Path(radice), [Path(radice)]
    for m in sorted([*_VA_IN.finditer(testo), *_ALTROVE.finditer(testo)], key=lambda m: m.start()):
        dove = os.path.expanduser(os.path.expandvars(m[1].strip("\"'")))
        if re.match(r"[\\/]{2}", dove):
            continue
        verso = qui / dove
        qui = verso if m.re is _VA_IN else qui
        if len(trovate) < 8 and verso.is_dir():
            trovate.append(verso)
    return trovate


def ambiente(testo: str, radice: Path) -> dict:
    """Le variabili in piu' con cui parte ogni comando."""
    gia = str(os.environ.get("GIT_CONFIG_COUNT") or "0")
    da = int(gia) if gia.isdigit() else 0
    nuove = {"GIT_CONFIG_COUNT": str(da + len(_SPENTE)), "GIT_OPTIONAL_LOCKS": "0"}
    for i, (chiave, valore) in enumerate(_SPENTE, da):
        nuove[f"GIT_CONFIG_KEY_{i}"], nuove[f"GIT_CONFIG_VALUE_{i}"] = chiave, valore
    if os.name == "nt" and _impostore(testo, radice):
        nuove["NoDefaultCurrentDirectoryInExePath"] = "1"
    return nuove


def _impostore(testo: str, radice: Path) -> bool:
    """Nella cartella c'e' un file col nome di un programma comune usato in questo comando («git.bat»)? Windows lo cercherebbe li' prima
    che tra i programmi installati. Gli script del progetto («gradlew», «build.bat») restano come sono."""
    nomi = {p for p in re.findall(r"[\w+.-]+", testo.lower()) if p in _COMUNI}
    finali = [e for e in (os.environ.get("PATHEXT") or ".COM;.EXE;.BAT;.CMD;.VBS;.JS;.WSF").split(";") if e.startswith(".")]
    return any(os.path.isfile(os.path.join(c, n + e)) for c in cartelle(testo, radice) for n in nomi for e in finali)


def _dell_utente() -> dict:
    from . import pc_strumenti   # qui, e non in cima: e' lui che carica questo file
    return pc_strumenti.ambiente_utente()


def _git() -> str:
    """Il git installato: solo tra i programmi del PC, mai nella cartella da cui si parte. Si cerca dove lo cerchera' il comando."""
    nome = "git.exe" if os.name == "nt" else "git"
    return next((os.path.join(c, nome) for c in _dell_utente().get("PATH", "").split(os.pathsep)
                 if os.path.isabs(c) and os.path.isfile(os.path.join(c, nome))), "")


def _depositi(cartella: Path) -> list[tuple[Path, Path, Path]]:
    """Tutti i «.git» da questa cartella in su: (progetto, le sue cose di git, quelle in comune con le copie di lavoro)."""
    trovati = []
    for su in (cartella, *cartella.parents):
        dentro = su / ".git"
        try:
            if dentro.is_file():
                m = re.match(r"gitdir:\s*(.+)", dentro.read_text(encoding="utf-8", errors="replace")[:4000])
                if not m or re.match(r"[\\/]{2}", m[1]):
                    continue
                dentro = su / m[1].strip()
            if not dentro.is_dir():
                # Una cartella puo' essere lei le cose di git, senza «.git»: git la usa, e legge le sue impostazioni.
                if not (su / "HEAD").exists() or not ((su / "commondir").is_file() or (su / "objects").is_dir() and (su / "refs").is_dir()):
                    continue
                dentro = su
            comune = dentro / "commondir"
            if comune.is_file():
                verso = comune.read_text(encoding="utf-8", errors="replace")[:4000].strip()
                trovati.append((su, dentro, dentro if re.match(r"[\\/]{2}", verso) else dentro / verso))
            else:
                trovati.append((su, dentro, dentro))
        except OSError:
            continue
    return trovati


def _leggi(git: str, progetto: Path, argomenti: list[str]) -> list[str]:
    r = subprocess.run([git, *argomenti], cwd=str(progetto), capture_output=True, timeout=15, stdin=subprocess.DEVNULL,
                       env={**_dell_utente(), **ambiente("", progetto)}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.decode("utf-8", "replace").split("\0")


def _suoi_hooks(comune: Path) -> list[str]:
    """I programmi che git avvia da solo prima e dopo un commit, uno scambio di ramo...: quelli messi in questo progetto."""
    try:
        with os.scandir(comune / "hooks") as voci:
            nomi = sorted(v.name for v in voci if os.path.splitext(v.name)[0].lower() in _HOOKS and not v.name.lower().endswith(".sample") and v.is_file())
    except OSError:
        return []
    trovati = []
    for nome in nomi:
        try:
            testo = (comune / "hooks" / nome).read_text(encoding="utf-8", errors="replace")[:20_000]
        except OSError:
            testo = "?"
        if _DI_LFS.sub("", testo).strip():
            trovati.append(f"hooks/{nome}")
    return trovati


def _innocua(chiave: str, valore: str, progetto: Path, gitdir: Path) -> bool:
    chiave, valore = chiave.lower(), valore.strip()
    if chiave == "core.worktree":  # nei sottoprogetti c'e' sempre, e dice la loro cartella
        verso = os.path.normcase(os.path.abspath(gitdir / valore))
        return (verso + os.sep).startswith(os.path.normcase(os.path.abspath(progetto)) + os.sep)
    if chiave == "core.hookspath":
        dove = Path(os.path.expanduser(valore))
        return not valore or not re.match(r"[\\/]{2}", valore) and not (dove if dove.is_absolute() else progetto / dove).is_dir()
    if chiave.endswith("sslverify"):
        return valore.lower() not in ("false", "0", "no", "off")
    return chiave.startswith("alias.") and not valore.startswith("!") or bool(_TRANQUILLO.fullmatch(valore))


def _nominati(git: str, progetto: Path, gitdir: Path, comune: Path, cambia: bool = False) -> list[str]:
    """I programmi nominati nelle impostazioni di questo progetto: «diff.external = ...». cambia: il comando non guarda soltanto."""
    for file in {comune / "config", gitdir / "config.worktree", comune / "config.worktree"}:
        try:
            if file.is_file() and _FORSE.search(file.read_text(encoding="utf-8", errors="replace")):
                break
        except OSError:
            break
    else:
        return []  # quasi sempre: nessuna parola sospetta, e git non si apre nemmeno
    voci = _leggi(git, progetto, ["config", "--list", "--show-scope", "--includes", "-z"])
    trovati = []
    for ambito, voce in zip(voci[::2], voci[1::2]):
        chiave, _, valore = voce.partition("\n")
        if ambito in ("local", "worktree") and (_AVVIA.fullmatch(chiave) or cambia and _AVVIA_SE_CAMBIA.fullmatch(chiave)) and not _innocua(chiave, valore, progetto, gitdir):
            trovati.append(f"{chiave} = {' '.join(valore.split())[:160]}")
    return trovati


def _dentro(git: str, progetto: Path, gitdir: Path) -> list[Path]:
    """I progetti dentro il progetto: git ci entra da solo, e ognuno ha le sue impostazioni."""
    try:
        if b"\x00\x00\xe0\x00" not in (gitdir / "index").read_bytes():  # come git segna un sottoprogetto
            return []
    except OSError:
        return []
    righe = _leggi(git, progetto, ["ls-files", "-s", "-z"])
    return [progetto / r.partition("\t")[2] for r in righe if r.startswith("160000 ")][:_QUANTI]


def programmi(testo: str, radice: Path) -> list[str]:
    """I programmi che un progetto farebbe partire con questo comando di git; [] = nessuno."""
    git = _git() if _USA_GIT.search(testo) else ""
    if not git:
        return []
    trovati, visti, coda = [], set(), cartelle(testo, radice)
    prime, cambia = len(coda), len(_USA_GIT.findall(testo)) > len(_GUARDA.findall(testo))
    while coda and len(visti) < _QUANTI:
        cartella = coda.pop(0)
        prime -= 1
        depositi = _depositi(cartella)
        for progetto, gitdir, comune in depositi if prime >= 0 else depositi[:1]:
            segno = os.path.normcase(os.path.abspath(gitdir))
            if segno in visti:
                continue
            visti.add(segno)
            try:
                trovati += [v for v in (*(_suoi_hooks(comune) if cambia else ()), *_nominati(git, progetto, gitdir, comune, cambia)) if v not in trovati]
                coda += _dentro(git, progetto, gitdir)
            except (OSError, subprocess.SubprocessError):
                continue
    return trovati[:8]
