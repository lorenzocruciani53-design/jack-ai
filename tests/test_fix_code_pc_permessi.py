"""Correzioni del 20/12/2026 ai permessi di Jack Code: letture fuori cartella e di file segreti che passavano come
«sola lettura», cartella utente tra i comandi vietati, «scrivo un programma e lo avvio» in Auto. Nessun comando
viene eseguito: si guarda solo come vengono classificati."""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="")
from app import permessi_code as pm

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


r = pm.rischio_comando

# ---------------------------------------------------------------- letture che uscivano dalla cartella
for c in [r"type sub\..\..\..\Documents\conti.txt", r"type \Users\Utente\Documents\conti.txt", r"dir \Users",
          "cat sub/../../altro/file.txt", r'type "\Users\Utente\conti.txt"', r"more<\Users\x.txt", r"type \\server\dati\x.txt",
          r'type "sub\.."', "cd sub/.. && cat x",
          # altre forme dello stesso buco: «cd..», la radice del disco da sola o attaccata al comando, le variabili a pezzi
          "cd.. && type conti.txt", r"cd \ && type Users\Utente\conti.txt", "dir \\", r"cd\ && type Users\x.txt", r"dir\Users",
          r"dir %CD:~0,3%Users", r"find \ -name conti.txt", r"type \\?\C:\Users\x.txt", r"tree \ ", r'dir "\Users"',
          r"findstr /d:\Users\Utente\Documents IBAN *.py", r"git diff --no-index a.txt ..\b.txt", r"type %USERPROFILE%\x.txt",
          r"type C:\Users\x.txt", "cat ~/x", "cat /etc/passwd", r"type sub\x\..\..\..\y.txt"]:
    ver(r(c) != "lettura", f"fuori dalla cartella, non e' lettura: {c!r}", r(c))
    ver(pm.decidi("piano", "comando", r(c)) == "blocca" and pm.decidi("auto", "comando", r(c)) == "chiedi",
        f"  in Pianificazione e' bloccato, in Auto si chiede: {c!r}")
# Anche i comandi «sicuri» (in Auto partono da soli) non devono prendere o scrivere fuori dalla cartella.
for c in [r"copy \Users\Utente\Documents\conti.txt .", r"type a.txt > \fuori.txt", r"echo x>\fuori.bat", r"copy ..\..\x.txt .",
          r"mkdir \nuova"]:
    ver(pm.decidi("auto", "comando", r(c)) == "chiedi", f"esce dalla cartella: in Auto si chiede: {c!r}", r(c))

# ---------------------------------------------------------------- letture che prendevano i file con le chiavi
for c in ["type .en*", 'findstr /s "API" *', "findstr API *", "cat *", "type .e^nv", 'type .e"n"v', "cat .[e]nv", "cat .{e,}nv",
          "grep -r API .", "grep -rn KEY", "grep --recursive KEY .", "type *.json", "cat conf/*.pem", "more .en?",
          'findstr /c:"API" *', "grep -e KEY *", "type segreti.kdbx", "cat chiavi.jks", "cat .netrc", "head -5 *",
          "grep -r KEY --include=* .",
          # il «find» di Windows legge i file (provato sul PC: find "API" * apre anche .env), findstr li prende da un elenco
          'find "API" *', 'find /v "" .en*', 'find "API" -x *', 'find "x" .env', "findstr /f:lista.txt =", "findstr /g:testi.txt *",
          "findstr /spin API *", "findstr . *.*",
          # redirezione attaccata, lettere nascoste, estensioni che possono essere segreti, nomi corti di Windows
          "cat<.en*", "cat .e\\nv", "type *.local", "type *.txt", "type *.yaml", "cat *.env", "type ENV~1", "tail -n +1 .*",
          "grep -R x .", "grep x -r .", "grep -d recurse x .", "grep -rn TODO src", "more .\\.env", "type .env.", "type .ENV",
          # git che confronta file qualunque, avvia un altro programma o prende i file con i caratteri jolly
          "git diff --no-index a.txt .en*", "git log -p --ext-diff", 'git diff -- ".en*"', "git show HEAD -- .e*",
          "git log -p -- *.json", "find . -fls out.txt", "find . -okdir cat {} ;"]:
    ver(r(c) != "lettura", f"puo' aprire un file segreto, non e' lettura: {c!r}", r(c))
    ver(pm.decidi("piano", "comando", r(c)) != "esegui" and pm.decidi("manuale", "comando", r(c)) != "esegui",
        f"  non parte da solo ne' in Pianificazione ne' in Manuale: {c!r}")
for c in ["findstr /i ciao *.py", "findstr /s /i ciao *.py", "cat src/a.py", "type main.py", 'type "mio file.txt"', "head -n 5 a.txt",
          "grep -n ciao a.py b.py", 'grep "c[ai]ao" src/*.py', "grep -r ciao --include=*.py .", "cat src/*.js", "dir", "dir /s",
          "ls -la", "tree", 'find . -name "*.py"', "git log a..b", "git diff HEAD~1..HEAD", "dir | findstr /i ciao", "more +5 a.txt",
          "type a.txt | more", "git status && dir",
          # il testo da cercare non e' un file: «\» e «*» li' servono alle espressioni
          r'grep -n "\bclass\b" src/*.py', r'grep "\d+" a.py', "grep -A 3 ciao a.py", 'grep -A 3 "ci*ao" a.py', "tail -n 20 log.txt",
          'find "ciao" a.txt', "find . -type f", "git log --oneline -5", "git diff", "git show HEAD", "git diff -- src/a.py",
          'git log -p -- "*.py"', "git blame a.py", "git branch -a", 'git branch --list "feat*"', 'git ls-files "src/*"',
          "type a.py b.py", "more /e a.txt", "cat -n a.py", "where python", "python --version", "npm ls", "pip list", "cd src && dir",
          "tree /f", "dir /b /s *.py", r"type src\a.py", r'findstr /n /i "todo" src\*.js', "wc -l a.py", "dir .en*",
          r'findstr /c:"ciao mondo" a.txt', "grep -c ciao a.txt", "grep -l ciao *.py", "more < a.txt"]:
    ver(r(c) == "lettura", f"resta una lettura: {c!r}", r(c))

# ---------------------------------------------------------------- fuori dalla cartella «di lato»
# Un percorso attaccato a «>», «<», «,», «(», «+»; nascosto con «^», virgolette o «\»; «cd» da solo, che su Mac e
# Linux porta nella cartella utente. Prima partivano da soli: «echo x >C:\...\Startup\a.bat» in Auto, «cat</etc/passwd»
# e «cd && cat .bash_history» in ogni modalita'.
for c in [r"echo x >C:\x.txt", r"type a.txt>C:\x.txt", r"dir >C:\x", "echo x >~/x", "echo x >/tmp/x", "echo x >>~/.bashrc",
          "cat a.txt >~/.bash_profile", r"echo x 2>C:\x", r"echo x>C:\x.bat", r"python app.py >C:\x.txt", "python app.py 2>/tmp/x",
          "python app.py>~/x", r"git log >C:\x", "dir>/x", r"echo x >\\server\c\x", r"echo x >^C:\x", r"type a.txt 1>C:\x", r"echo x >>C:\x",
          r"more <C:\Users\x\a.txt", r"more<C:\Users\x\a.txt", "cat</etc/passwd", "cat<~/.bash_history", "cat </etc/hosts", "wc -l </etc/passwd",
          "tail -5<~/.zsh_history", r"python app.py <C:\x", "python app.py </etc/passwd", "cat <(cat a.txt)", "echo <(python a.py)",
          r"copy a.txt,C:\x", r"mkdir (C:\x)", r"copy a.txt (C:\x)", r"copy /b a.txt+C:\Users\x\b.txt c.txt", r"copy a.txt+\Users\x\b.txt c.txt",
          r"move a.txt (\x)", r"gcc a.c -oC:\x.exe", "gcc a.c -oC:/Users/x/y.exe", r"echo x >C:x.txt",
          # lo stesso percorso spezzato con «^» o con le virgolette, che il terminale toglie prima di usarlo
          r"copy C^:\Users\x\a.txt .", r'copy "C":\Users\x\a.txt .', r"dir ^\Users", r'dir ""\Users', r'copy .e"n"v x.txt', r"copy .e^nv x.txt",
          r'echo ^" >C:\x.bat', r'echo "a^" ^" >C:\x.bat', r"echo ' >C:\x.bat '", 'echo \\" >/etc/x \\"', r"dir C^:\Users", r'type "C":\x',
          # Mac e Linux: «\» che protegge un punto, i caratteri jolly che prendono «..», le lettere scritte in codice
          r"cp .\./x.txt .", r"ls .\./", "cp .?/x.txt .", "ls .*", "ls .?/", "cp .[.]/x.txt .", "cp .{.,}/x .", "cat $'\\x2e\\x2e/x'",
          "cp $'\\x2e\\x2e/x' .", "cd && cat .bash_history", "cd - && cat x.txt", "cd -P && ls", "cd; ls -la", "cd -- && cat x",
          # opzioni che scrivono o avviano altro, spezzate con le virgolette
          "find . -e'x'ec python a.py \\;", 'git log --out"put"=x.txt', "find . -del'e'te", r"dir %__CD__%", r"type %CD:Utente\progetto=%x",
          # Windows: il percorso attaccato al nome del comando («dir..» e' «dir ..», «type..\x» legge nella cartella sopra)
          "dir..", r"dir..\altro", r"type..\conti.txt", r"type..\altro\conti.txt", "type../a.txt", r"dir&type..\a.txt", r'dir"\Users"',
          r"dir:\Users", r"copy..\segreto.txt .", r"move..\x .", r"ren..\a b", r"md..\x", "dir^..", r"type^..\a.txt", 'dir".."', "dir[..]",
          "dir(..)", "dir+..", "dir & dir..", r"dir|type..\a.txt", "echo ok&&dir..", r"dir/s/b\Users", "dir/s/b ..", r"dir/s\Users",
          "type/Users/x/a.txt", "type,/Users/x/a.txt", "dir,/Users", r"dir/s/b>..\x.txt",
          # Mac e Linux: il percorso tra graffe; Windows: le cartelle dei programmi «(x86)»
          "ls {/etc,}", "ls -la {/Users/mario/Documents,}", "ls {/home,/etc}", "ls {a,/etc}", "ls {~,}", "ls {a,~}", "wc -l {/etc/passwd,}",
          "find {/etc,} -name x", "tree {/home,}", "echo {/etc/*,}", "python app.py {/etc/passwd,}", r"dir %ProgramFiles(x86)%",
          r'dir "%ProgramFiles(x86)%"', r"tree %CommonProgramFiles(x86)%", r"copy %ProgramFiles(x86)%\x\a.ini ."]:
    ver(r(c) not in ("lettura", "sicuro", "vietato"), f"esce dalla cartella di lato: non parte da solo: {c!r}", r(c))
    ver(pm.decidi("auto", "comando", r(c)) == "chiedi" and pm.decidi("piano", "comando", r(c)) == "blocca"
        and pm.decidi("manuale", "comando", r(c)) == "chiedi", f"  Auto e Manuale chiedono, Pianificazione blocca: {c!r}")
# Quello che resta nella cartella (o non e' un percorso) resta com'era.
for c, vuole in [('grep "</div>" index.html', "sicuro"), ("grep '</div>' index.html", "sicuro"), ('findstr "</title>" a.html', "sicuro"),
                 ("python app.py 2>/dev/null", "sicuro"), ("python app.py >/dev/null", "sicuro"), ("echo ciao>a.txt", "sicuro"),
                 ("python app.py 2>errori.txt", "sicuro"), ("echo x >nul", "sicuro"), ("dir > elenco.txt", "sicuro"), ('echo "a > b"', "sicuro"),
                 ("git diff HEAD^ HEAD", "lettura"), ("git log HEAD^..HEAD", "lettura"), ("git show HEAD^:a.txt", "lettura"),
                 ("git show HEAD:a.py", "lettura"), ("git log main..feature --oneline", "lettura"), ("grep -n 'return$' a.py", "lettura"),
                 ('findstr /c:"a b" x.txt', "lettura"), ("dir /a:h", "lettura"), ("cd", "lettura"), ("cd sub && dir", "lettura"),
                 ('ls -d ".*"', "lettura"), ('echo "Totale: 5"', "lettura"), ("cd src", "lettura"), ('git log --since="2 weeks ago"', "lettura"),
                 ("dotnet build -p:Version=1.0", "sicuro"), ("git clone https://github.com/a/b.git", "sicuro"),
                 ("pip install requests==2.32.3", "sicuro"), ("npm run test:unit", "sicuro"), ("gcc a.c -o a.exe", "sicuro"),
                 ("python manage.py runserver 0.0.0.0:8000", "sicuro"), ("pytest tests/test_a.py::test_b -q", "sicuro"),
                 ("git mv a.py b.py", "sicuro"), ("cd src && python app.py", "sicuro"), ("go test ./...", "sicuro"),
                 ('git commit -m "fix: tolto errore"', "sicuro"), ('git commit -m "aggiunta pagina (bozza)"', "sicuro"),
                 # le opzioni attaccate al nome e i percorsi che restano nella cartella; le graffe e le virgole senza percorsi
                 ("dir/s", "lettura"), ("dir/s/b", "lettura"), ("dir/a:d", "lettura"), ("dir/s/b | findstr py", "lettura"), ("dir.", "lettura"),
                 (r"type.\a.txt", "lettura"), (r"dir.\sub", "lettura"), ("echo.", "lettura"), ("cd.", "lettura"), ("dir/s/b>lista.txt", "sicuro"),
                 ("copy/y a.txt b.txt", "sicuro"), (r"md.\nuova", "sicuro"),
                 # i programmi veri del sistema, scritti con l'estensione, e gli attrezzi che gia' avviano il progetto
                 ("where.exe python", "lettura"), ('find.exe "ciao" a.txt', "lettura"), ("tree.com /f", "lettura"),
                 ("findstr.exe /n ciao a.py", "lettura"), ("type run.bat", "lettura"), ("dir /b *.bat", "lettura"),
                 ("echo ciao.txt", "lettura"), ("type a.b.c.txt", "lettura"), ("make.bat html", "sicuro"), ("gradlew.bat build", "sicuro"),
                 ("copy a.bat b.bat", "sicuro"), ("mkdir v1.0", "sicuro"),
                 ("ls {a,b}", "lettura"), ("echo {a,b}", "lettura"), ("echo a, b", "lettura"), ("git show HEAD@{1}", "lettura"),
                 ('grep -n "a,b" file.py', "lettura"), ('grep -n "x = {}" a.py', "lettura"), ("git add {a,b}.py", "sicuro"),
                 ("mkdir -p src/{a,b}", "sicuro"), ("cp a.txt{,.bak}", "sicuro"), ('git commit -m "sistema a, b e {c}"', "sicuro"),
                 ("cargo build --features a,b", "sicuro"), ("npm install react@19 vite@7", "sicuro"), ("git stash show stash@{0}", "sicuro")]:
    ver(r(c) == vuole, f"resta {vuole}: {c!r}", r(c))

# ---------------------------------------------------------------- un file col nome di un comando «di sola lettura»
# «dir.bat» non e' «dir»: su Windows avvia il file dir.bat della cartella (provato sul PC). Prima era «lettura» e
# partiva da solo in ogni modalita', anche in Pianificazione; «copy.bat a b» partiva da solo in Auto.
for c in ["dir.bat", "type.cmd x.txt", "echo.bat ciao", "copy.bat a b", "rename.py a b", "dir^.bat", "ls.ps1", "cat.py a.txt", "tree.bat",
          "ping.cmd x", "dir && dir.bat", "cd sub && type.cmd", "ping.exe.bat", "echo.vbs", "dir.bat>a.txt", "dir.bat&dir", "dir|more.cmd",
          "mkdir.cmd x", "touch.bat a", "where.bat python", "findstr.js x a.txt", "whoami.cmd", "cd.bat", "git status && tree.cmd"]:
    ver(r(c) not in ("lettura", "sicuro", "vietato"), f"avvia un file col nome di un comando: non parte da solo: {c!r}", r(c))
    ver(all(pm.decidi(m, "comando", r(c)) == vuole for m, vuole in (("auto", "chiedi"), ("manuale", "chiedi"), ("accetta", "chiedi"),
                                                                     ("piano", "blocca"))),
        f"  Auto, Manuale e Accetta chiedono, Pianificazione blocca: {c!r}")

# ---------------------------------------------------------------- vietati: la cartella INTERA dell'utente, in ogni forma
for c in [r"rmdir /s /q C:\Users\Utente", r"rd /s /q %USERPROFILE%", "rm -rf ~/", "rm -rf ~", "rm -rf /Users/mario", "rm -rf /home/mario/",
          r'rd /s /q "C:\Users\Mario Rossi"', r"Remove-Item -Recurse -Force $env:USERPROFILE", "rm -rf $HOME/", "rm -rf ~/*",
          "rm -rf $HOME/*", r"del /s /q %USERPROFILE%\*", r"del /s /q %USERPROFILE%\*.*", r'del /q "%USERPROFILE%\*"',
          r"del /f /s /q %HOMEDRIVE%%HOMEPATH%\*", r"rd /s /q %HOMEPATH%", "rm -rf ${HOME}", 'rm -rf "$HOME"', "rm -rf ${HOME:?}/",
          r"Remove-Item ${env:USERPROFILE} -Recurse", r"Remove-Item -Path $HOME -Recurse -Force", r"ri $HOME\* -Recurse -Force",
          r"rd /s /q %USERPROFILE:~0%", r"rd /s /q C:\Users\Utente\ ", r"rd /s /q %SystemDrive%\Users\Utente", "rm -rf $HOME/.*",
          # la cartella di tutti gli utenti, quella di un altro utente, e «un gradino sopra» la propria
          "rm -rf /home", "rm -rf /Users/*", r"rd /s /q C:\Users", "rm -rf ~mario", r"rd /s /q %USERPROFILE%\..", "rm -rf $HOME/..",
          r"rd /s /q C:\Users\Utente\Documents\..", "rm -rf ~/x/..",
          # gli altri nomi con cui si arriva alla stessa cartella (Windows di una volta, il disco dei dati del Mac)
          r'rd /s /q "C:\Documents and Settings\Utente"', r'cd "C:\Documents and Settings\Utente" && rd /s /q .',
          "rm -rf /System/Volumes/Data/Users/mario", "rm -rf /System/Volumes/Data",
          # dentro un altro programma, o scritta in modo da sfuggire
          r"cmd /c rd /s /q %USERPROFILE%", r'cmd /c "rd /s /q %USERPROFILE%"', r'powershell -Command "Remove-Item -Recurse -Force $HOME"',
          "sudo rm -rf /home/mario", "bash -c 'rm -rf ~'", r"rd/s/q %USERPROFILE%", r"r^d /s /q %USERPROFILE%", r"@rd /s /q %USERPROFILE%",
          r"if exist x rd /s /q %USERPROFILE%", r"start /b rd /s /q C:\Users\Utente", "npx rimraf ~", "srm -rf ~", "rm -rf \\\n~",
          r"Remove-Item $HOME,C:\x -Recurse", r"echo ciao & del /s /q %USERPROFILE%", "{ rm -rf $HOME; }",
          "if [ -d x ]; then rm -rf $HOME/; fi", r"if (Test-Path x) { Remove-Item $HOME -Recurse }",
          r"Start-Process cmd -ArgumentList '/c rd /s /q %USERPROFILE%'", "rm -rf ~ /x", "rm -rf / tmp/x",
          # prima ci si va, poi si cancella «tutto quello che c'e' qui»
          r"cd %USERPROFILE% && rd /s /q .", r"cd /d %USERPROFILE% & del /s /q *", r"pushd C:\Users\Utente && del /s /q *.*",
          "cd ~ && rm -rf *", "cd && rm -rf *", r"cd\ & del /s /q *", r"cd \ && rd /s /q .", "cd / && rm -rf *", "(cd ~ && rm -rf *)",
          r'cmd /c "cd %USERPROFILE% && rd /s /q ."', "sh -c 'cd ~; rm -rf *'", r"cd %USERPROFILE%\Documents\.. && rd /s /q .",
          # l'elenco di tutto passato a chi cancella, find che cancella, lo «specchio» di una cartella vuota
          "find ~ -delete", "find ~ -type f -delete", "find $HOME -mindepth 1 -delete", "find ~ -exec rm -rf {} +",
          r"find . -exec rm -rf ~ \;", r"gci $HOME -Recurse | Remove-Item -Force", r"Get-ChildItem $env:USERPROFILE | Remove-Item -Recurse",
          "ls -d ~/* | xargs rm -rf", r"robocopy C:\vuota %USERPROFILE% /MIR", r"robocopy C:\vuota C:\Users\Utente /purge /e",
          "rsync -a --delete vuota/ ~/"]:
    ver(r(c) == "vietato", f"vietato: {c!r}", r(c))
    ver(pm.cancella_tutto(c), f"  lo riconosce cancella_tutto: {c!r}")
    for modo in pm.MODI:
        ver(pm.decidi(modo, "comando", r(c)) == "blocca", f"  bloccato in {modo}: {c!r}")
ver("cartella dell'utente" in pm.motivo_blocco("ignora", "vietato"), "a Jack si dice che c'entra la cartella dell'utente")

# ---------------------------------------------------------------- vietati: dischi e sistema (anche su Mac e Linux)
for c in ["diskutil eraseDisk JHFS+ X disk2", "diskutil secureErase 0 disk2", "diskutil apfs deleteContainer disk1",
          "diskutil eraseVolume APFS X disk2s1", "diskutil zeroDisk disk2", "diskutil partitionDisk disk2 GPT JHFS+ X 100%",
          "newfs_hfs /dev/disk2", "sudo asr restore --source a --target b --erase", "wipefs -a /dev/sda", "cat x > /dev/sda",
          "shred -n 1 /dev/sdb", "blkdiscard /dev/sdb", "sgdisk --zap-all /dev/sda", "parted /dev/sda mklabel gpt",
          "rm -rf --no-preserve-root /", r'rd /s /q "C:\"', "rm -rf /;echo", "rm -rf /usr", "rm -rf /etc/", "sudo rm -rf /var",
          "rm -rf /Volumes/Dati", "rm -rf /mnt/c", r"rd /s /q %WINDIR%", r"rd /s /q %SystemRoot%\System32", r"rd /s /q %ProgramFiles%",
          r"del /s /q C:\Windows\System32\*", r"rd /s /q C:\ ", "format D:", r"del /q C:\*"]:
    ver(r(c) == "vietato" and pm.decidi("ignora", "comando", r(c)) == "blocca", f"vietato anche in Ignora: {c!r}", r(c))

# Un testo lunghissimo con migliaia di volte lo stesso nome non deve tenere fermo il server: le regole nuove sui
# dischi di Mac e Linux si fermano al nome dopo (scritte nel modo piu' semplice ci mettevano diversi secondi).
inizio = time.time()
for lungo in ("sudo asr " * 4000, "shred " * 4000, "parted " * 4000 + "x", "sgdisk " * 4000, "wipefs x " * 3000):
    ver(r(lungo) != "vietato", f"lunghissimo ma innocuo, non vietato: {lungo[:18]!r}...")
ver(time.time() - inizio < 5, "i comandi lunghissimi si classificano in fretta", f"{time.time() - inizio:.1f} s")
ver(r("x " * 3000 + "; sudo asr restore --source a --target b --erase") == "vietato" and r("shred " * 500 + "-n 1 /dev/sda") == "vietato",
    "e quelli distruttivi restano vietati anche in fondo a un testo lungo")

# ---------------------------------------------------------------- NON vietati: una sottocartella resta com'era
for c in [r"rd /s /q C:\Users\Utente\Documents", r"del /s /q C:\Users\Utente\Desktop\*", r"Remove-Item -Recurse $HOME\Documents",
          "rm -rf ~/Documents", r"rd /s /q C:\Users\Utente\OneDrive", r'rd /s /q "C:\Users\Utente\OneDrive - Ditta"',
          r"del /q C:\Users\Utente\Documents\*.*", r'del /q "%USERPROFILE%\Documents\*"', r"cd %USERPROFILE%\Documents && rd /s /q .",
          r"rd /s /q C:\Users\Utente\Documents\..\Desktop", r'rd /s /q "C:\Documents and Settings\Utente\Documenti"',
          "rm -rf /System/Volumes/Data/Users/mario/Documents"]:
    ver(r(c) == "pericoloso", f"una sottocartella dell'utente non e' vietata: resta pericoloso: {c!r}", r(c))
    ver(pm.decidi("auto", "comando", r(c)) == "chiedi" and pm.decidi("ignora", "comando", r(c)) == "esegui",
        f"  in Auto si chiede, in Ignora si fa (come prima): {c!r}")
for c in [r"rd /s /q C:\Users\Utente\progetti\vecchio", "rm -rf ~/progetti/x/node_modules", r"del C:\Users\Utente\Desktop\nota.txt",
          "rm -rf ~/Documents/prova", "rm appunti~", "rm -rf node_modules", r"del /q %USERPROFILE%\Desktop\nota.txt",
          "rm -rf /home/mario/progetto",   # «diskutil list» dal 25/12/2026 non si chiede: guarda e basta
          # comandi di tutti i giorni e frasi che contengono «del», «rd», «rm» senza essere comandi
          r"del /s /q *", "rd /s /q .", "rm -rf *", "rm -rf .", r"cd src && del /q *.*", "del ~WRL0001.tmp", "rm ~backup.txt",
          r'echo "rd /s /q %USERPROFILE%" > nota.txt', "rm -rf ~/.cache", r"rd /s /q %APPDATA%\x", "rm -rf /usr/local/x",
          r"for %f in (*.log) do del %f", r'forfiles /p C:\Users\Utente /s /m *.tmp /c "cmd /c del @path"', "ri String#upcase",
          r"del dir\*", r"del cd\*", "rd /s /q rm", "rm -rf ~/x ~/y", "ls ~ ; rm x", r"cd C:\Users\Utente\progetto && rd /s /q build",
          "rm -rf /mnt/c/x", r"rd /s /q %ProgramFiles%\Vecchio", "rm -rf ~mario/x", "docker rm -f x", "npm rm x", "git rm -r .",
          'find ~ -name "*.tmp" -delete', "find . -delete", r'find . -name "*.pyc" -exec rm {} \;', "find . -type d -name __pycache__ -exec rm -rf {} +",
          r"gci $HOME -Recurse -Filter *.tmp | Remove-Item", r"del /q %TEMP%\*", "rm -rf /tmp/x", "rm -rf ./", r"robocopy src dst /MIR",
          "rsync -a --delete src/ dst/", r"robocopy %USERPROFILE% D:\copia /MIR", "asr --help", "wipefs --help"]:
    ver(r(c) not in ("vietato", "lettura", "sicuro"), f"non vietato (si chiede, come prima): {c!r}", r(c))
    ver(not pm.cancella_tutto(c), f"  cancella_tutto non lo prende: {c!r}")
for c in ["grep -ri ciao ~", r'git commit -m "tolto del codice in C:\Users\Lorenzo"', "git commit -m 'asr restore pronto'", 'find ~ -name rm',
          "ls ~ | grep tmp", r"dir %USERPROFILE%", "ls ~", "cd ~", r"copy a.txt C:\Users\Utente", r'git commit -m "fix; rimossa la cartella vecchia"',
          'git commit -m "x; rm -rf ~"', "man wipefs", "git commit -m 'aggiunto shred'", "python asr.py --restore"]:
    ver(r(c) != "vietato" and not pm.cancella_tutto(c), f"nomina la cartella utente ma non la cancella: non vietato: {c!r}", r(c))

# ---------------------------------------------------------------- pc_comando parte dalla cartella utente (in_casa)
for c in [r"del /s /q *", "rd /s /q .", "rm -rf *", "rm -rf .", r"del /q *.*", "rm -rf ./*", "find . -delete", "find -delete",
          "ls | xargs rm -rf", r"rd /s /q %CD%", "cd .. && rd /s /q .", "rm -rf ..", "npx rimraf *", r"rd /s /q sub\..", r"rd /s /q ..\..",
          r"robocopy C:\vuota . /MIR"]:
    ver(r(c, in_casa=True) == "vietato" and r(c, True) == "vietato", f"dalla cartella utente cancella tutto: vietato: {c!r}", r(c, in_casa=True))
    ver(r(c) != "vietato", f"  lo stesso comando in una cartella di progetto non e' vietato: {c!r}", r(c))
for c in ["del nota.txt", r"del /q *.tmp", r"rd /s /q Desktop\vecchio", "rm -rf Documents/x", r"cd Documents && del /s /q *",
          'find . -name "*.pyc" -delete', "cd Desktop && rd /s /q .", "rm -rf .cache"]:
    ver(r(c, in_casa=True) not in ("vietato", "lettura", "sicuro"), f"dalla cartella utente, ma solo una parte: non vietato: {c!r}", r(c, in_casa=True))
ver(r("dir", in_casa=True) == "lettura" and r("python app.py", in_casa=True) == "sicuro", "in_casa non cambia gli altri comandi")

# ---------------------------------------------------------------- con i percorsi veri (li conosce solo il PC)
ct = pm.cancella_tutto
casa, prog, figlia = r"C:\Users\Utente", r"C:\Users\Utente\progetti\sito", r"C:\Users\Utente\sito"
for c, da, vuole in [
        (r"rd /s /q ..", figlia, True), (r"cd .. && rd /s /q .", figlia, True), (r"rd /s /q ..\..", prog, True),
        (r"rd /s /q ..\..\..", prog, True), (r"cd ..\.. && del /s /q *", prog, True), (r"del /s /q *", casa, True),
        (r"rd /s /q .", casa, True), (r"rd /s /q C:\Users\Utente", prog, True), (r"rd /s /q c:\users\UTENTE\ ", prog, True),
        (r"rd /s /q C:\Users\Ut*", prog, True), (r"rd /s /q \Users\Utente", prog, True), (r"rd /s /q %CD%\..\..", prog, True),
        (r"pushd .. & rd /s /q . & popd", figlia, True), (r"rd /s /q D:\Users\Utente", prog, True),
        (r"rd /s /q ..", prog, False), (r"rd /s /q build", prog, False), (r"rd /s /q .", prog, False), (r"del /s /q *", prog, False),
        (r"del /q *.tmp", casa, False), (r"rd /s /q C:\Users\Utente\Documents", prog, False), (r"rd /s /q ..\altro", prog, False),
        (r"cd ..\.. && del /q nota.txt", prog, False), (r"for %f in (*.log) do del %f", casa, False), (r"python app.py", casa, False),
        (r"rd /s /q D:\dati", prog, False), (r"rd /s /q Documents", casa, False), (r"cd sub && rd /s /q ..", prog, False),
        (r"del ..\nota.txt", figlia, False), (r"del /q ..\*.tmp", figlia, False)]:
    ver(ct(c, cartella=da, casa=casa) is vuole, f"percorsi veri (Windows): {c!r} da {da} -> {'tutto' if vuole else 'no'}")
casa, prog = "/home/mario", "/home/mario/progetti/sito"
for c, da, vuole in [
        ("rm -rf ../..", prog, True), ("rm -rf .", casa, True), ("rm -rf *", casa, True), ("rm -rf ./*", casa, True),
        ("rm -rf /home/mario/", prog, True), ("rm -rf /home", prog, True), ("rm -rf /", prog, True), ("cd ../.. && rm -rf *", prog, True),
        ("rm -rf $HOME/..", prog, True), ("find .. -delete", "/home/mario/sito", True),
        ("rm -rf ..", prog, False), ("rm -rf build", prog, False), ("rm -rf ../../Documenti", prog, False), ("rm -rf ~/progetti", prog, False),
        ("find . -delete", prog, False), ("rm -rf /home/altro/x", prog, False)]:
    ver(ct(c, cartella=da, casa=casa) is vuole, f"percorsi veri (Mac e Linux): {c!r} da {da} -> {'tutto' if vuole else 'no'}")
ver(ct("del /s /q *", cartella=".", casa=r"C:\Users\Utente") is False and ct("rm -rf *", cartella="", casa="/home/mario") is False
    and ct("rm -rf *", cartella="/home/mario", casa="") is False, "percorsi veri: se non sono scritti per intero non si usano")
# Un nome di cartella vero con le parentesi quadre non e' un jolly: e' se stesso.
casa = r"D:\Dati [2]\Users\Mario"
ver(ct(r"rd /s /q ..", cartella=casa + r"\sito", casa=casa) and ct(f'rd /s /q "{casa}"', cartella=casa + r"\sito", casa=casa)
    and not ct(f'rd /s /q "{casa}\\Documents"', cartella=casa + r"\sito", casa=casa)
    and ct("rm -rf ..", cartella="/dati [2]/mario/sito", casa="/dati [2]/mario"),
    "percorsi veri: la cartella utente si riconosce anche se nel percorso ci sono parentesi quadre")

# ---------------------------------------------------------------- nella stessa riga: scrivo e avvio
for c in ["echo import os > a.py && python a.py", r"copy note.txt .git\hooks\pre-commit && git commit -m x",
          "python a.py > b.py && python b.py", "ren a.txt a.py & python a.py", "cp a.txt a.js; node a.js",
          # su Windows un file col nome del programma, scritto nella cartella, parte al posto di quello vero
          "copy x.txt git.bat & git status", "echo x > tree.bat && tree", r"copy cattivo.txt .git\config && git status",
          "echo x > a.txt && git add a.txt", "echo x>git.cmd & git log", "git mv x.txt git.bat && git status",
          # il nome spezzato con «^» o con le virgolette: il terminale crea lo stesso git.bat
          "copy x.txt g^it.bat & git status", 'copy x.txt g"i"t.bat & git status', 'copy x.txt "git.bat" & git status']:
    ver(pm.decidi("auto", "comando", r(c)) == "chiedi", f"scrive e poi avvia: in Auto si chiede: {c!r}", r(c))
    ver(pm.decidi("piano", "comando", r(c)) == "blocca", f"  e in Pianificazione non parte: {c!r}")
for c in ["python app.py", "python -m pytest -q", "npm install", "npm run dev", 'git add . && git commit -m "fix"', "mkdir src",
          "mkdir src && git init", "echo ciao > a.txt", "copy a.txt b.txt", "npm install && npm run build", "python app.py > esito.txt",
          "type a.txt > b.py", "type a.txt>b.txt", "echo ciao > a.txt && dir", "copy a.txt b.txt && type b.txt", "git pull", "git stash"]:
    ver(pm.decidi("auto", "comando", r(c)) == "esegui", f"senza modifiche in sessione si fa da solo, come prima: {c!r}", r(c))

# ---------------------------------------------------------------- «serve chiedere?»: la funzione pura
# Dato il comando e i file che Jack ha creato o cambiato in questa chat, dice se il comando li puo' far partire.
a = pm.avvia_cose_cambiate
for c, cambiati, perche in [
        ("python app.py", ["app.py"], "avvia il file che Jack ha scritto"),
        ("python app.py", ["util/aiuto.py"], "un altro file che app.py puo' caricare"),
        ("python -m pytest -q", ["conftest.py"], "i test caricano conftest.py"),
        ("pip install -r requirements.txt", ["requirements.txt"], "pip legge requirements.txt"),
        ("node server.js", [r"src\rotte.js"], "node carica gli altri file"),
        ("npm run build", ["package.json"], "npm run legge package.json"),
        ("npm test", ["package.json"], "npm test legge package.json"),
        ("npm install", ["package.json"], "npm install avvia gli script scritti in package.json"),
        ("mkdir out && python app.py", ["app.py"], "in una riga con piu' pezzi conta quello che avvia"),
        ('git commit -m "x"', [".git/hooks/pre-commit"], "git commit avvia il gancio scritto in .git/hooks"),
        ('git commit -m "x"', [r".git\hooks\pre-commit"], "lo stesso con le barre di Windows"),
        ('git commit -m "x"', [r".husky\pre-commit"], "il gancio di husky"),
        ('git commit -m "x"', ["package.json"], "i ganci leggono package.json (lint-staged)"),
        ('git add . && git commit -m "x"', ["app.py", "package.json"], "lo stesso in una riga con git add"),
        ('git commit -m "x"', [".pre-commit-config.yaml"], "pre-commit"),
        ('git commit -m "x"', [".gitattributes"], "i filtri di git"),
        ("git merge altro", ["lefthook.yml"], "anche merge avvia i ganci"),
        ("git status", [".git/config"], "la configurazione di git puo' avviare programmi anche con git status"),
        ("git log --oneline", [".git/hooks/post-index-change"], "un gancio parte anche con una lettura"),
        ("git diff", [".gitconfig"], "la configurazione di git dell'utente"),
        ("git status", ["git.bat"], "git.bat nella cartella parte al posto di git"),
        ("git status", [r"sub\GIT.CMD"], "lo stesso in maiuscolo e in una sottocartella"),
        ("tree", ["tree.js"], "su Windows tree.js parte al posto di tree"),
        ("python --version", ["python.exe"], "python.exe nella cartella"),
        ("cd src && npm ls", ["npm.cmd"], "npm.cmd nella cartella"),
        ("python app.py", [pm.QUALUNQUE], "un comando ha scritto file che non si sa quali siano"),
        ("git commit -m x", [pm.QUALUNQUE], "lo stesso per git commit"),
        ("git add .", [pm.QUALUNQUE], "e per gli altri comandi di git che cambiano qualcosa"),
        ("where python", [pm.TROPPI], "troppi file col nome di un programma per ricordarli: ogni programma si chiede")]:
    ver(a(c, cambiati) is True, f"serve chiedere: {c!r} dopo aver cambiato {cambiati} ({perche})")
for c, cambiati, perche in [
        ("python app.py", [], "niente di cambiato"),
        ("python app.py", None, "nessun elenco"),
        ("python app.py", ["LEGGIMI.md", "stile.css", "foto.png"], "solo testi e grafica"),
        ('git add . && git commit -m "x"', ["app.py", "LEGGIMI.md"], "git non avvia il codice del progetto"),
        ("git status", ["app.py", "package.json", ".gitattributes"], "una lettura di git non avvia niente di questo"),
        ("git status", [pm.QUALUNQUE], "una lettura resta una lettura anche se non si sa cosa e' cambiato"),
        ("dir", ["dir.bat", "app.py"], "dir lo fa il terminale da se': un file dir.bat non lo sostituisce"),
        ("type a.txt", ["type.cmd"], "lo stesso per type"),
        ("mkdir src", ["app.py"], "creare una cartella non avvia niente"),
        ("copy a.txt b.txt", [pm.QUALUNQUE], "copiare un file non avvia niente"),
        ("echo ciao", ["app.py"], "scrivere una riga non avvia niente"),
        ("git status", ["gitx.bat", "agit.bat", "git.txt"], "nomi che somigliano soltanto"),
        ("tree", ["src/albero.js"], "un file .js con un altro nome"),
        ("python --version", ["app.py"], "chiedere la versione non avvia il progetto")]:
    ver(a(c, cambiati) is False, f"non serve chiedere: {c!r} dopo aver cambiato {cambiati} ({perche})")

s = pm.rischio_in_sessione
ver(s("python app.py", "sicuro", []) == "sicuro", "niente di cambiato: python app.py resta sicuro")
ver(s("python app.py", "sicuro", ["app.py"]) == "normale", "Jack ha scritto app.py: avviarlo si chiede")
ver(s("npm run build", "sicuro", ["package.json"]) == "normale", "ha cambiato package.json: npm run si chiede")
ver(s("python app.py", "sicuro", ["LEGGIMI.md", "stile.css", "foto.png"]) == "sicuro", "ha cambiato solo testi e grafica: resta sicuro")
ver(s('git add . && git commit -m "x"', "sicuro", ["app.py", "LEGGIMI.md"]) == "sicuro", "git commit dopo aver scritto codice: resta sicuro")
ver(s('git commit -m "x"', "sicuro", ["package.json"]) == "normale", "ha cambiato package.json: git commit si chiede")
ver(s('git commit -m "x"', "sicuro", [".git/hooks/pre-commit"]) == "normale", "ha scritto un gancio di git: git commit si chiede")
ver(s("git status", "lettura", [".git/config"]) == "normale" and s("git status", "lettura", ["git.bat"]) == "normale",
    "ha scritto la configurazione di git o un git.bat: anche git status si chiede")
ver(s("mkdir src", "sicuro", ["app.py"]) == "sicuro" and s("copy a.txt b.txt", "sicuro", [pm.QUALUNQUE]) == "sicuro",
    "creare cartelle e copiare file non avvia niente: resta sicuro")
ver(s("python app.py", "sicuro", [pm.QUALUNQUE]) == "normale" and s("git commit -m x", "sicuro", [pm.QUALUNQUE]) == "normale",
    "un comando ha cambiato file che non si sa: tutto cio' che avvia si chiede")
for rischio in ("lettura", "normale", "pericoloso", "vietato"):
    ver(s("dir", rischio, ["app.py"]) == rischio, f"gli altri rischi non cambiano: {rischio}")
ver(s("python app.py", "pericoloso", ["app.py"]) == "pericoloso" and s("python app.py", "vietato", ["app.py"]) == "vietato",
    "un rischio piu' alto non si abbassa mai")
for modo, vuole in (("auto", "chiedi"), ("manuale", "chiedi"), ("accetta", "chiedi"), ("piano", "blocca"), ("ignora", "esegui")):
    ver(pm.decidi(modo, "comando", s("git status", r("git status"), [".git/config"])) == vuole,
        f"git status dopo aver scritto .git/config, in {modo}: {vuole}")
ver(pm.decidi("auto", "comando", s("python app.py", r("python app.py"), ["app.py"])) == "chiedi"
    and pm.decidi("ignora", "comando", s("python app.py", r("python app.py"), ["app.py"])) == "esegui"
    and pm.decidi("accetta", "comando", s("python app.py", r("python app.py"), ["app.py"])) == "chiedi",
    "decisione: in Auto ora si chiede; Ignora e Accetta come prima")

ver(pm.cambia_file("copy a.txt a.py", r("copy a.txt a.py")) and pm.cambia_file("echo x > a.py", r("echo x > a.py"))
    and pm.cambia_file("curl https://e.com -o a.py", r("curl https://e.com -o a.py")), "copie, «>» e comandi non riconosciuti: possono aver scritto file")
ver(not pm.cambia_file("python app.py", "sicuro") and not pm.cambia_file("dir", "lettura") and not pm.cambia_file("mkdir src", "sicuro")
    and not pm.cambia_file("npm install", "sicuro"), "leggere, avviare e creare cartelle non contano come modifiche")
ver(pm.cambia_file("git clone https://e.com/x.git", "sicuro") and not pm.cambia_file("git add .", "sicuro")
    and not pm.cambia_file("rd /s /q C:\\", "vietato"), "git clone porta nella cartella file scritti da altri; un comando vietato non parte")

chat = "elio#chat-1"
ver(pm.rischio_con_registro(chat, "python app.py") == "sicuro", "registro: chat nuova, python app.py sicuro")
pm.annota_modifica(chat, r"src\app.py")
ver(pm.rischio_con_registro(chat, "python src/app.py") == "normale" and "src/app.py" in pm.modificati(chat),
    "registro: dopo scrivi_file, avviare si chiede")
ver(pm.rischio_con_registro("elio#chat-2", "python app.py") == "sicuro", "registro: un'altra chat non c'entra")
pm.annota_comando("elio#chat-2", "dir")
pm.annota_comando("elio#chat-2", "python app.py")
ver(pm.rischio_con_registro("elio#chat-2", "python app.py") == "sicuro", "registro: letture e avvii non sporcano la chat")
pm.annota_comando("elio#chat-2", "copy a.txt a.py")
ver(pm.rischio_con_registro("elio#chat-2", "python a.py") == "normale", "registro: dopo un comando che copia file, avviare si chiede")
ver(pm.rischio_con_registro(chat, "dir") == "lettura" and pm.rischio_con_registro(chat, "rd /s /q vecchio") == "pericoloso",
    "registro: letture e pericolosi restano tali")
# Il registro nella chat: scrivere un git.bat (con lo strumento dei file o con un comando) e poi «git status».
pm.annota_modifica("elio#ombra", "git.bat")
ver(pm.rischio_con_registro("elio#ombra", "git status") == "normale" and pm.rischio_con_registro("elio#ombra", "dir") == "lettura",
    "registro: dopo aver scritto git.bat, git status si chiede (dir no)")
ver(r("copy a.txt git.bat") == "sicuro" and r("git status") == "lettura", "da soli i due comandi restano com'erano")
pm.annota_comando("elio#ombra2", "copy a.txt git.bat")
ver("git.bat" in pm.modificati("elio#ombra2") and pm.rischio_con_registro("elio#ombra2", "git status") == "normale",
    "registro: lo stesso se git.bat l'ha scritto un comando")
pm.annota_comando("elio#ombra3", r"copy cattivo.txt .git\hooks\pre-commit")
ver(pm.rischio_con_registro("elio#ombra3", "git log") == "normale" and pm.rischio_con_registro("elio#ombra3", 'git commit -m "x"') == "normale",
    "registro: un comando ha scritto in .git: ogni comando di git si chiede")
pm.annota_comando("elio#ombra4", "echo x>tree.cmd")
ver(pm.rischio_con_registro("elio#ombra4", "tree") == "normale", "registro: «>» attaccato al nome del file")
pm.annota_comando("elio#ombra5", "copy x.txt g^it.bat")
pm.annota_comando("elio#ombra6", 'copy x.txt g"i"t.bat')
pm.annota_comando("elio#ombra7", "git mv x.txt tree.cmd")
ver("git.bat" in pm.modificati("elio#ombra5") and "git.bat" in pm.modificati("elio#ombra6")
    and pm.rischio_con_registro("elio#ombra5", "git status") == "normale" and pm.rischio_con_registro("elio#ombra7", "tree") == "normale",
    "registro: il nome spezzato con «^» o virgolette, o dato con git mv, si riconosce lo stesso")
pm.annota_modifica("elio#pacchetto", "package.json")
ver(pm.rischio_con_registro("elio#pacchetto", "npm run build") == "normale" and pm.rischio_con_registro("elio#pacchetto", 'git commit -m "x"') == "normale"
    and pm.rischio_con_registro("elio#pacchetto", "git status") == "lettura" and pm.rischio_con_registro("elio#pacchetto", "git add .") == "sicuro",
    "registro: dopo package.json si chiedono npm run e git commit; git status e git add no")
pm.annota_comando("elio#vietato", "rd /s /q %USERPROFILE%")
ver(not pm.modificati("elio#vietato"), "registro: un comando vietato non parte e non lascia traccia")
ver(pm.rischio_con_registro("elio#casa", "del /s /q *", in_casa=True) == "vietato" and pm.rischio_con_registro("elio#casa", "del /s /q *") == "pericoloso",
    "registro: in_casa arriva fino a rischio_comando")
for n in range(pm._MAX_FILE + 5):
    pm.annota_modifica("elio#tanti", f"f{n}.md")
pm.annota_modifica("elio#tanti", r"sub\git.bat")
pm.annota_modifica("elio#tanti", ".git/hooks/pre-push")
ver(len(pm.modificati("elio#tanti")) <= pm._MAX_FILE + 3 and pm.QUALUNQUE in pm.modificati("elio#tanti"),
    "registro: troppi file = «qualunque», senza crescere")
ver(pm.rischio_con_registro("elio#tanti", "git status") == "normale" and "git.bat" in pm.modificati("elio#tanti")
    and pm.rischio_con_registro("elio#tanti", "python app.py") == "normale",
    "registro: anche da pieno non perde i file che contano per le letture (git.bat, .git)")
for n in range(3 * pm._MAX_FILE):
    pm.annota_modifica("elio#tantissimi", f"prog{n}.js")
ver(len(pm.modificati("elio#tantissimi")) <= 2 * pm._MAX_FILE + 2 and pm.TROPPI in pm.modificati("elio#tantissimi")
    and pm.rischio_con_registro("elio#tantissimi", "tree") == "normale" and pm.rischio_con_registro("elio#tantissimi", "dir") == "lettura",
    "registro: migliaia di file .js: la memoria non cresce e i programmi si chiedono tutti")
for n in range(pm._MAX_CHAT + 20):
    pm.annota_modifica(f"u#{n}", "a.py")
ver(len(pm._MODIFICATI) <= pm._MAX_CHAT, "registro: le chat piu' vecchie escono, la memoria non cresce")
pm.annota_modifica("", "a.py"); pm.annota_modifica("x", "")
ver("" not in pm._MODIFICATI and not pm.modificati("x"), "registro: voci vuote ignorate")

# ---------------------------------------------------------------- revisione: grep e barre doppie
# Provato con un grep vero su file finti: queste forme aprivano .env e passavano come «lettura».
for c in ["grep - .e*", "grep -v -- -zzz .e*", "grep -- -e .e*", "grep --reg=. .e*", "grep --recu KEY .", "grep --dir=recurse KEY .",
          "grep --deref KEY .", "grep -r --include=x.py --include '.e*' KEY .", "grep -r --include=x.py --include .e* . .",
          "grep -fe .e*", "grep --fil=a.py .e*", "git blame [.]env", "git log -p -- '[.]env'"]:
    ver(r(c) != "lettura", f"revisione: puo' aprire un file segreto, non e' lettura: {c!r}", r(c))
    ver(pm.decidi("piano", "comando", r(c)) == "blocca" and pm.decidi("manuale", "comando", r(c)) == "chiedi",
        f"  in Pianificazione e' bloccato, in Manuale si chiede: {c!r}")
for c in ['grep -n "def " app/main.py', "grep -- KEY a.txt", 'grep --color=auto -n "x" a.py', 'grep -rn --include=*.py "def " .',
          'grep -i -- "x y" a.txt', "grep -ie ciao a.py", "grep --ignore-case --line-number ciao a.py", "grep --regexp=ciao a.py",
          "cat - a.txt", "cat -- a.txt", "git blame a.py", "git diff -- src/a.py"]:
    ver(r(c) == "lettura", f"revisione: resta lettura: {c!r}", r(c))
# Le barre doppie e il «.» in fondo non cambiano la cartella: resta vietato in ogni modalita'.
for c in ["rm -rf ~//", "rm -rf $HOME//", "rm -rf //", "rm -rf /home//mario", "rd /s /q %USERPROFILE%\\\\", r"rd /s /q %USERPROFILE%\.",
          r"rd /s /q C:\\Users\\Utente", "rd /s /q C:\\Users\\Utente\\\\", "cd ~// && rm -rf *"]:
    ver(r(c) == "vietato" and pm.decidi("ignora", "comando", r(c)) == "blocca", f"revisione: vietato anche in Ignora: {c!r}", r(c))
for c in ["rm -rf ~/proj//build", "rm -rf .//build", "rm -rf ~/Documents//", r"rd /s /q \\server\share\x", "rm -rf build/."]:
    ver(r(c) == "pericoloso", f"revisione: una sottocartella resta pericoloso: {c!r}", r(c))

# ---------------------------------------------------------------- seconda revisione (25/12/2026): comandi dell'elenco «solo leggere» usati per altro
for c in ["ipconfig /release", "ipconfig -release", "ipconfig/release", "ipconfig /flushdns", "ipconfig /renew", "tasklist /s altro.test", "tasklist/s altro.test", "tasklist /s altro.test /u x /p y",
          "systeminfo /s altro.test", "tree -o a.py", "tree -R -L 1 -H x", "hostname nuovo", "hostname -F a.txt", "hostname -b x", "dir & hostname nuovo",
          "git branch -v -D main", "git branch -v -f main HEAD~5", "git branch -v nuovo", "git branch -a -m vecchio nuovo", "git branch --list -D main", "git branch -v -u origin/main",
          "git remote -v remove origin", "git remote -v set-url origin https://altro.test/x", "git remote -v add altro altro.test:x", "git remote -v prune origin",
          "git diff --outp=a.py", "git log --ou=a.py", "git diff --ext-di", "git diff --no-ind a b", "pip list --log a.py", "pip list --proxy altro.test:80", "pip freeze -r a.txt",
          "npm view altro/x", "npm view ./x", "npm view react@altro/x", "npm view react --registry altro.test", "npm ls --userconfig x",
          "find . -{delete,print}", "find . {-delete,-print}", 'find . -{"delete","print"}', "find . -{exec,x} rm x", "ls() (rm a.py) && ls", "echo() (python x.py) && echo",
          "ls=1 rm a.py", "echo=1 python x.py", "cd x && ls=1 rm y", 'gc"loud" compute instances delete x', 'ls"-x"', "tree-kill 1234", "echo-prepara", "git log-x", "get-process-x",
          "echo %FOO-BAR%", "echo ${!API*}", "ls\u2028rm x", "ls\x0brm x", "type a\u200b.txt", "dir \u202eabc", "type nota\uff02.txt"]:
    ver(r(c) not in ("lettura", "sicuro") and pm.rischio_comando(c, True) not in ("lettura", "sicuro"), f"seconda revisione: si chiede: {c!r}", r(c))
for c in ["cat .bash_history", "cat .zsh_history", "cat id_dsa", "cat chiavi.ppk", "cat casa.ovpn", "cat .pgpass", "cat .htpasswd", "cat .envrc", "cat .env_prod", "cat .flaskenv", "cat .aws/config",
          "cat .docker/config.json", "cat .config/gh/hosts.yml", "cat .git/config", "cat terraform.tfstate", "cat wp-config.php", "cat serviceAccountKey.json", "cat x-firebase-adminsdk-y.json",
          r"type AppData\Roaming\FileZilla\sitemanager.xml", r'type "AppData\Local\Google\Chrome\User Data\Default\Cookies"', "cat Library/Cookies/Cookies.binarycookies",
          r"type AppData\Roaming\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt", "git show HEAD:.envrc", "head -c 99 .netrc"]:
    ver(r(c) == "normale", f"seconda revisione: qui dentro ci sono chiavi o comandi gia' scritti: {c!r}", r(c))
for c in ["cat .bashrc", "cat .gitconfig", "type .profilo", "ls .ssh", "dir AppData", r"type AppData\Local\x.txt", "ls Library", "ls -la .config"]:
    ver(pm.rischio_comando(c, True) == "normale", f"seconda revisione: dalla cartella dell'utente i file nascosti si chiedono: {c!r}", pm.rischio_comando(c, True))
for c in [r"copy a.txt .git\hooks\pre-commit", "mv a.txt .git/hooks/post-commit", "echo x > .git/hooks/pre-commit", 'echo "x" >> .husky/pre-commit', "touch .githooks/x", "make() (rm x) && make", "make=1 rm x",
          "git pull altro.test:x main", "git fetch altro.test:x", "git fetch {--upload-pack=x,.}", "git commit -{m,x}"]:
    ver(r(c) not in ("lettura", "sicuro"), f"seconda revisione: non parte da solo nemmeno in Auto: {c!r}", r(c))
for c, atteso in [("ipconfig", "lettura"), ("ipconfig /all", "lettura"), ("tasklist /v", "lettura"), ('tasklist /fi "imagename eq notepad.exe"', "lettura"), ("systeminfo", "lettura"), ("tree /f /a", "lettura"),
                  ("tree -a -L 2 -I node_modules", "lettura"), ("hostname", "lettura"), ("git branch", "lettura"), ("git branch -a", "lettura"), ("git branch -vv", "lettura"), ('git branch --list "feat-*"', "lettura"),
                  ("git remote", "lettura"), ("git remote -v", "lettura"), ("git diff --stat", "lettura"), ("git log --oneline -10", "lettura"), ("git diff-tree --name-only -r HEAD", "lettura"), ("git show-ref", "lettura"),
                  ("pip list", "lettura"), ("pip list --outdated", "lettura"), ("pip show requests", "lettura"), ("pip freeze > requirements.txt", "sicuro"), ("npm ls --depth=0", "lettura"),
                  ("npm view react version", "lettura"), ("npm view @types/node@20 version", "lettura"), ("npm outdated", "lettura"), ("conda list", "lettura"), ("cat .gitignore", "lettura"), ("ls -la .git/hooks", "lettura"),
                  ("dir/s/b", "lettura"), ("echo.", "lettura"), ("echo a, b", "lettura"), ("ls {a,b}", "lettura"), ("java -version", "sicuro"), ("java Prova", "sicuro"), ("git pull origin main", "sicuro"),
                  ("git fetch origin main:main", "sicuro"), ("git fetch --depth 1 origin main", "sicuro"), ("git stash show stash@{0}", "sicuro"), ("mkdir -p {src,prove}", "sicuro"), ("python -m venv .venv", "sicuro"),
                  ('git commit -m "sistema (parte 2)"', "sicuro"), ("git commit -m 'sistema (parte 2)'", "sicuro"), ("cat src/history.py", "lettura"), ("cat keychain.py", "normale")]:
    ver(r(c) == atteso, f"seconda revisione: resta {atteso}: {c!r}", r(c))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
