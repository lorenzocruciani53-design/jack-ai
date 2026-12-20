"""Jack Code sul PC: i comandi che cancellerebbero TUTTA la cartella dell'utente non partono nemmeno se il server li
lascia passare (modalita' «Ignora»), e nemmeno quando non la nominano: «rd /s /q ..» dato dalla cartella di un
progetto, «del /s /q *» nella cartella utente. Il PC conosce i percorsi veri e ricontrolla (pc_strumenti._mai_sul_pc).
Qui nessun comando parte davvero: al posto di subprocess.Popen c'e' un finto che segna soltanto che cosa sarebbe
partito, la cartella utente e' una cartella finta dentro il progetto e i comandi dati a «comando» usano solo percorsi
relativi (resterebbero li' dentro comunque)."""
import os, pathlib, shutil, sys, uuid
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="")
# Cartelle di prova dentro il progetto (le cartelle temporanee di Windows stanno in posti vietati).
PROVA = RADICE / "tests" / f"_prova_casa_{uuid.uuid4().hex[:6]}"
os.environ["JACK_PC_DATI"] = str(PROVA / "dati_pc")
from app import pc_strumenti as ps, permessi_code as pm

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


class _Finto:
    """Al posto di subprocess.Popen: non avvia niente, segna il comando che sarebbe partito."""
    partiti: list = []

    def __init__(self, testo, **_):
        _Finto.partiti.append(testo)
        self.returncode, self.pid = 0, 0

    def communicate(self, *_a, **_k):
        return b"fatto per finta", b""

    def kill(self):
        pass


def bloccato(f) -> str:
    """Il messaggio con cui il PC rifiuta ("" se non rifiuta); controlla anche che niente sia partito."""
    prima = len(_Finto.partiti)
    try:
        esito = f()
    except ps.ErrorePC as exc:
        return str(exc) if len(_Finto.partiti) == prima else ""
    if isinstance(esito, dict) and not esito.get("ok") and len(_Finto.partiti) == prima:
        return str(esito.get("errore") or "")
    return ""


vero_popen, vera_casa, vero_tutto = ps.subprocess.Popen, ps._casa, pm.cancella_tutto
try:
    # Un percorso scritto a meta' («.») si accetta e non fa scattare niente (lo usano altre prove).
    ps.subprocess.Popen = _Finto
    ver("fatto per finta" in ps.comando(pathlib.Path("."), "echo ciao"), "una cartella scritta «.» va bene: il comando normale parte")

    casa = PROVA / "utenti" / "mario"
    for c in (casa / "sito", casa / "progetti" / "sito", casa / "Documents"):
        c.mkdir(parents=True)
    casa = casa.resolve()
    ps._casa = lambda: casa
    figlia = ps.radice_valida(str(casa / "sito"))               # un progetto subito dentro la cartella utente
    nipote = ps.radice_valida(str(casa / "progetti" / "sito"))  # un progetto due cartelle piu' giu'
    su, win = (lambda *p: os.sep.join(p)), os.name == "nt"

    # ---------------------------------------------------------------- non partono: cancellerebbero tutta la cartella utente
    casi = [(figlia, f"rm -rf {su('..')}"), (figlia, "cd .. && rm -rf ."), (figlia, "cd .. && rm -rf *"),
            (nipote, f"rm -rf {su('..', '..')}"), (nipote, f"cd {su('..', '..')} && rm -rf *"),
            (nipote, f"rm -rf {su('..', '..', '..')}"), (figlia, "find .. -delete")]
    if win:
        casi += [(figlia, r"rd /s /q .."), (figlia, r"cd .. && rd /s /q ."), (nipote, r"rd /s /q ..\.."),
                 (nipote, r"cd ..\.. && del /s /q *"), (figlia, r"pushd .. & rd /s /q . & popd"), (nipote, r"rd /s /q %CD%\..\.."),
                 (figlia, r"cmd /c rd /s /q .."), (figlia, r"rd/s/q .."), (figlia, r"r^d /s /q ..")]
    for da, c in casi:
        m = bloccato(lambda: ps.comando(da, c))
        ver("Bloccato sul PC" in m and "cartella dell'utente" in m, f"dal progetto {da.name!r} non parte: {c!r}", m)
    m = bloccato(lambda: ps.avvia(figlia, f"rm -rf {su('..')}"))
    ver("Bloccato sul PC" in m, "nemmeno avviato in una finestra a parte", m)
    m = bloccato(lambda: ps.esegui("comando", {"cartella": str(figlia), "comando": f"rm -rf {su('..')}"}))
    ver("Bloccato sul PC" in m, "nemmeno passando dall'ingresso unico (azione «comando»)", m)
    # pc_comando: parte dalla cartella utente, li' «tutto quello che c'e' qui» e' tutto.
    for c in ["rm -rf *", "rm -rf .", "rm -rf ./*", "find . -delete", "ls | xargs rm -rf"] + (
            [r"del /s /q *", r"rd /s /q .", r"del /q *.*", r"rd /s /q %CD%"] if win else []):
        m = bloccato(lambda: ps.esegui("comando_pc", {"comando": c}))
        ver("Bloccato sul PC" in m, f"dalla cartella utente non parte: {c!r}", m)
    # La cartella utente scritta per intero: dal testo non si capisce che e' quella, il PC lo sa. (Solo il controllo:
    # questi comandi non si passano a «comando».)
    def controllo(testo, da=nipote):
        try:
            ps._mai_sul_pc(testo, da)
        except ps.ErrorePC as exc:
            return str(exc)
        return ""
    for c in [f'rm -rf "{casa}"', f'rm -rf "{casa}{os.sep}"', f'rm -rf "{casa}{os.sep}*"', f'rm -rf "{casa.parent}"',
              f'rm -rf "{casa.parent.parent}"', f'cd "{casa}" && rm -rf *', f'find "{casa}" -delete'] + (
            [f'rd /s /q "{casa}"', f'del /s /q "{casa}\\*"', f'rd /s /q "{str(casa).upper()}"', f'rd /s /q "{casa}\\Documents\\.."',
             f'robocopy C:\\vuota "{casa}" /MIR'] if win else []):
        ver("Bloccato sul PC" in controllo(c), f"la cartella utente vera, scritta per intero: {c[:28]!r}...", controllo(c))
    ver(pm.rischio_comando(f'rm -rf "{casa}"') != "vietato", "(dal solo testo il server non poteva saperlo: per questo ricontrolla il PC)")
    for c in ["rm -rf ~", "rm -rf $HOME/*"] + ([r"rd /s /q %USERPROFILE%", r"del /s /q %USERPROFILE%\*", r"rd /s /q C:\Users\Mario"] if win else []):
        ver("Bloccato sul PC" in controllo(c) and "Bloccato sul PC" in controllo(c, None), f"vietato gia' dal testo: {c!r}")

    # ---------------------------------------------------------------- partono: una sottocartella o un comando normale
    prima = len(_Finto.partiti)
    lasciati = [(nipote, "rm -rf build"), (nipote, f"rm -rf {su('..')}"), (nipote, "echo ciao"), (nipote, "python app.py"),
                (figlia, "rm -rf node_modules"), (figlia, f"rm -rf {su('..', 'Documents', 'vecchi')}"), (nipote, "rm -rf *"),
                (nipote, "rm -rf ."), (figlia, "find . -delete"), (nipote, f"find .. -name x -delete")]
    for da, c in lasciati:
        try:
            esito = ps.comando(da, c)
        except ps.ErrorePC as exc:
            esito = f"ERRORE {exc}"
        ver("fatto per finta" in esito, f"dal progetto {da.name!r} parte (per finta): {c!r}", esito)
    for c in ["rm -rf Documents/vecchi", "echo ciao", "rm -f *.tmp", "cd Documents && rm -rf *"]:
        esito = ps.esegui("comando_pc", {"comando": c})
        ver(esito.get("ok") and "fatto per finta" in esito.get("testo", ""), f"dalla cartella utente parte (per finta): {c!r}", esito)
    ver(len(_Finto.partiti) == prima + len(lasciati) + 4, "sono partiti (per finta) tutti e soli quelli permessi")
    for c in [f'rm -rf "{casa}{os.sep}Documents"', f'rm -rf "{casa}{os.sep}progetti"', f'rm -rf "{PROVA}{os.sep}altro"', "echo ciao"]:
        ver(not controllo(c), f"una sottocartella scritta per intero non e' «tutto»: {c[:12]!r}...", controllo(c))
    ver(not controllo("echo ciao", None), "senza cartella (app di prima) il controllo in piu' non scatta")

    # ---------------------------------------------------------------- il controllo in piu' non rompe mai i comandi normali
    def rotto(comando, in_casa=False, cartella="", casa=""):
        if cartella:
            raise RuntimeError("guasto di prova")
        return vero_tutto(comando, in_casa)
    pm.cancella_tutto = rotto
    ver(not controllo("echo ciao") and "Bloccato sul PC" in controllo("rm -rf ~"),
        "se il controllo coi percorsi veri si guasta, i comandi normali partono e i vietati restano bloccati")
    pm.cancella_tutto = vero_tutto
finally:
    ps.subprocess.Popen, ps._casa, pm.cancella_tutto = vero_popen, vera_casa, vero_tutto
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
