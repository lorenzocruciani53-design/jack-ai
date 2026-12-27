"""Le attivita' in sottofondo di Jack Code e il suo terminale (25/12/2026), sul PC: programmi che restano accesi (un sito in prova,
un server, un controllo che gira) e comandi di cui si leggono le scritte mentre escono.

Un'attivita' e' un programma avviato da Jack o dall'utente in una cartella, per una chat. Si legge un pezzo alla volta («da qui in
poi»), le si scrive (un programma che fa domande), si ferma con tutto quello che ha avviato. Finita, resta in elenco col suo esito.
Le scritte stanno in memoria, le ultime MAX_TESTO: chi legge in ritardo sa che l'inizio non c'e' piu'.

Il permesso lo decide chi chiede (permessi_code, come per esegui_comando); qui valgono gli stessi divieti di pc_strumenti.comando.
Solo libreria standard: finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import atexit
import hashlib
import itertools
import os
import re
import secrets
import subprocess
import threading
import time
from pathlib import Path

from . import insieme, pc_git, pc_strumenti
from .pc_strumenti import ErrorePC

MAX_TESTO = 200_000      # caratteri tenuti per attivita'
MAX_PEZZO = 24_000       # e mandati in una volta
MAX_ACCESE = 12          # per tutto il PC
MAX_FINITE = 12          # ricordate per chat
ATTESA = 8.0             # secondi al massimo ad aspettare scritte nuove
RACCOLTA = 0.12          # appena ne arriva una si aspetta questo: molte righe insieme fanno una risposta sola
SUBITO = 2.0             # secondi ad aspettare «activate» e simili: chi ci mette di piu' si vede e si ferma come ogni programma
MAX_SCHEDE = 60          # schede del Terminale di cui si ricordano le variabili

# Colori e spostamenti del cursore: il pannello mostra testo semplice.
_SEGNI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])")
_MEZZO = re.compile(r"(?:\x1b(?:\[[0-?]*[ -/]*|\][^\x07\x1b]{0,200}\x1b?)?|(?<!\r)\r++)\Z")   # un colore, o l'a capo di Windows, arrivati a meta': aspettano il pezzo dopo
_INDIRIZZO = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\])(?::\d+)?[^\s\"'<>)\]]*", re.I)
# La cartella della scheda, che il Terminale mette davanti a ogni comando (le sue domande, «cd … && cd», le fa la shell).
_CON_CARTELLA = re.compile(r'cd(?: /d)? "(' + (r"[A-Za-z]:\\" if os.name == "nt" else "/") + r'[^"]*)" && (?!(?:cd|pwd)$)')
_ASPETTANO = re.compile(r"(?:\S*[\\/])?(?:python(?:3(?:\.\d+)?)?|py|node)(?:\.exe)?", re.I)   # da soli, senza un terminale vero, leggono tutto e poi eseguono: con «-i» rispondono riga per riga
# «.\.venv\Scripts\Activate.ps1», «source .venv/Scripts/activate»: per cmd.exe sono l'activate.bat che sta li' accanto.
_ATTIVA = re.compile(r'(?:(?:call|source|[.&])\s+)?(?:"([^"]*?\bactivate)(?:\.bat|\.ps1)?"|([^\s"]*?\bactivate)(?:\.bat|\.ps1)?)', re.I)
_DELLA_SHELL = {"PROMPT", "PATHEXT", "PSMODULEPATH", "_", "PWD", "OLDPWD", "SHLVL", "PS1"}   # queste le cambia lei da sola
# In sh sono funzioni di chi le ha caricate, e in un processo nuovo non ci sono.
_IN_SH = ((r"\Asource\s+", ". "),
          (r"\A(?=conda\s+(?:de)?activate\b)", '. "$(conda info --base)/etc/profile.d/conda.sh" && '),
          (r"\Adeactivate\Z", '[ -n "$VIRTUAL_ENV" ] || deactivate && export PATH="${PATH#"$VIRTUAL_ENV/bin:"}" && unset VIRTUAL_ENV VIRTUAL_ENV_PROMPT'))

# Un programma acceso che da' errore: Jack se ne accorge anche se non finisce (veglia.py, 26/12/2026). Si guardano righe intere, dall'inizio:
# «error» in mezzo a una frase o a un indirizzo non e' un guasto.
_ORA_DAVANTI = r"^[\d\[\]():.,TZ/+|\s-]{0,40}"
_NOME_ERRORE = re.compile(_ORA_DAVANTI + r"(?:Uncaught |Unhandled )?[A-Za-z_][\w.$]{0,60}(?:Error|Exception)\b(?: \[\w+\])?:")
_GUASTO = re.compile(_ORA_DAVANTI + r"(?:(?i:Traceback \(most recent|error(?:\[\w+\])?: (?!0\b)|fatal(?: error)?: |panic: |uncaught |unhandled |failed to compile|module not found|build failed|internal server error)|"
                     r"\[?(?:ERROR|CRITICAL|FATAL|SEVERE)\b|[✘✖⨯] )|\" 5\d\d\b|\bEADDRINUSE\b")
_NIENTE_GUASTI = re.compile(r"(?i)\b(?:0|no) (?:errors?|failures?)\b")
_DI_NUOVO_BENE = re.compile(r"(?i)\bcompiled\b(?! with \d+ error)|\bready in\b|startup complete|\bfound 0 errors|\bhmr update\b|\bpage reload\b|\blistening (?:on|at)\b|\brunning (?:on|at) http|\bbuilt in\b|development server at")
_SCHEDE: dict[tuple[str, str], dict] = {}   # (chat, scheda) -> le variabili che l'utente ci ha preparato (None = tolta). Solo qui in memoria: possono essere chiavi
_TUTTE: dict[int, "Attivita"] = {}
_NUMERI = itertools.count(1)
_LOCK = threading.Lock()


def _da_dove(radice: Path, comando: str, di: str) -> tuple[Path, str]:
    """La cartella della scheda diventa quella da cui il programma parte: «Get-ChildItem» si riconosce per quello che e' anche dopo un «cd», e
    nell'elenco si legge «npm run dev» e non «cd /d … && npm run dev»."""
    m = _CON_CARTELLA.match(comando)
    if m and os.path.isdir(m[1]):
        return Path(m[1]), comando[m.end():]
    if m and di == "utente":   # se no anche «cd ..» risponderebbe per sempre che non la trova
        raise ErrorePC(f"La cartella {m[1]} non c'è più: adesso sei in quella della sessione.")
    return radice, comando


def _variabili(comando: str, radice: Path) -> dict:
    return {**pc_strumenti.ambiente_utente(), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "NO_COLOR": "1", "BROWSER": "none",
            **pc_git.ambiente(comando, radice)}


def _come_parte(comando: str, segno: str = "") -> tuple:
    """Come si lancia: (il comando, con la shell?). segno: se va bene, fra due di questi dice in che cartella e' e le variabili come le ha
    lasciate, una per riga."""
    if _ASPETTANO.fullmatch(comando):
        comando += " -i"
    if os.name != "nt":
        for forma, in_sh in _IN_SH:
            comando = re.sub(forma, lambda _: in_sh, comando)
        coda = " && echo {0} && pwd && {{ /usr/bin/env -0 2>/dev/null || /usr/bin/env; }} && echo {0}"
    elif pc_strumenti._PER_POWERSHELL.match(comando):   # a capo: se sbaglia, nel suo errore si legge solo la riga scritta
        coda = "\nif ($?) {{ '{0}'; (Get-Location).ProviderPath; Get-ChildItem env: | ForEach-Object {{ $_.Name + '=' + $_.Value }}; '{0}' }}"
    else:
        if m := _ATTIVA.fullmatch(comando):
            comando = '"' + (m[1] or m[2]).replace("/", "\\") + '.bat"'
        coda = '&&chcp 65001>nul&&echo {0}&&cd&&"%ComSpec%" /d /c set&&echo {0}'
    return pc_strumenti._per_il_terminale(comando + (coda.format(segno) if segno else ""))


class Attivita:
    """prepara: «activate», «set PORT=4000», «export X=…», «source installa.sh», «cd sito»: preparano la scheda per i comandi dopo. Ogni comando del
    Terminale e' un processo nuovo: si guarda come questo lascia cartella e variabili, e si tengono per la sua scheda.
    passi: il resto della riga («npm install && cd sito && npm start»), [(comando, prepara)]. Lo porta in fondo lui: intanto la pagina si puo' chiudere."""

    def __init__(self, radice: Path, comando: str, chat: str, di: str, segno: str = "", scheda: str = "", prepara: bool = False, passi: list | tuple = ()) -> None:
        self.n, self.radice, self.chat, self.di, self.passi = next(_NUMERI), radice, chat, di, list(passi)   # di: "jack" o "utente"
        righe = [(_da_dove(radice, comando, di)[1], prepara), *passi]
        self.comando = " && ".join(re.sub(r"=.*", "=…", c, flags=re.S) if p else c for c, p in righe)   # il valore puo' essere una chiave
        self.qui = ""                           # dove si e' spostata la scheda, se si e' spostata
        self.inizio, self.fine, self.codice, self.fermata = time.time(), 0.0, None, False
        self.sparisce = False                   # la sua cartella se ne sta andando (ferma_in): dei suoi file non si segna niente
        self.testo, self.tolti, self.mezzo = "", 0, ""   # «tolti»: caratteri dell'inizio gia' buttati
        self.indirizzo = ""                     # http://localhost:3000, se lo dice: il browser del pannello ci va da solo
        self.guasti, self.rotto, self.guasto_t, self.guasto_riga, self.meta_riga = 0, False, 0.0, "", ""
        self.cambia = pc_strumenti.DaUnComando(radice, " && ".join([comando, *(c for c, _ in passi)]), insieme.Chi(insieme.editor_di(chat)) if di == "utente" else insieme.ADESSO.get() or insieme.Chi(chat))
        self.novita = threading.Condition()
        self.sua = {"scheda": scheda, "ambiente": None} if scheda else {}
        self.suo, nostro = os.pipe()            # il capo da cui legge lui resta anche qui: alla fine si sa che cosa non ha letto
        self.entrata, self.penna, self.lunghe, self.non_lette = open(nostro, "wb", buffering=0), threading.Lock(), [], 0
        try:
            self._parte(comando, prepara, segno)
        except ErrorePC:
            self.cambia.fine(False)
            self.entrata.close()
            os.close(self.suo)
            raise
        threading.Thread(target=self._lavora, daemon=True, name=f"jack-attivita-{self.n}").start()

    def _parte(self, comando: str, prepara: bool, segno: str = "") -> None:
        dove, self.passo = _da_dove(self.radice, comando, self.di)
        self.cartella = "" if dove == self.radice else str(dove)
        self.segno, self.dopo = "jack" + secrets.token_hex(8) + ("\r\n" if os.name == "nt" else "\n") if prepara else "", ""
        preparate = _SCHEDE.get((self.chat, self.sua.get("scheda")))
        if self.sua:
            self.sua["ambiente"] = None if preparate is None else _nome(preparate)
        self.base = _variabili(comando, self.radice)
        ambiente = {n: v for n, v in {**self.base, **(preparate or {})}.items() if v is not None}
        opzioni: dict = {}
        if os.name == "nt":
            opzioni["creationflags"] = (getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
                                        | pc_strumenti._PARTE_FERMO)
        else:
            opzioni["start_new_session"] = True
        da_lanciare, nella_shell = _come_parte(self.passo, self.segno.strip())
        try:
            self.p = subprocess.Popen(da_lanciare, shell=nella_shell, cwd=str(dove), env=ambiente, stdin=self.suo, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, bufsize=0, **opzioni)
        except (OSError, ValueError) as exc:
            raise ErrorePC(f"Il comando non parte: {exc}") from None
        # Nel suo gruppo, come pc_strumenti.comando: fermandola si chiude anche quello che ha avviato.
        pc_strumenti._PROCESSI[self.p] = (pc_strumenti._in_gruppo(self.p) if os.name == "nt" else 0, segno or f"attivita-{self.n}")

    def _lavora(self) -> None:
        """Un passo dopo l'altro, finche' vanno bene."""
        codice = self._leggi()
        while self.passi and not codice and not self.fermata:
            (comando, prepara), dove = self.passi.pop(0), self.qui or self.cartella
            if dove:
                comando = f'{"cd /d" if os.name == "nt" else "cd"} "{dove}" && {comando}'
            try:
                pc_strumenti._mai_sul_pc(comando, self.radice)   # adesso si sa da quale cartella parte
                self._parte(comando, prepara)
            except ErrorePC as exc:
                self._aggiungi(f"{exc}\n", True)
                codice = 1
                break
            if not prepara:
                with self.novita:
                    _TUTTE[self.n] = self
                    self.novita.notify_all()
            if self.fermata:   # «Ferma» arrivato proprio mentre partiva
                pc_strumenti._uccidi_albero(self.p)
            codice = self._leggi()
        self._avanzo()
        self.cambia.fine(not self.sparisce)   # prima di dire che ha finito: File e Modifiche si rileggono subito dopo
        with self.novita:
            self.codice, self.fine = codice, time.time()
            self.novita.notify_all()

    def _leggi(self) -> int:
        """Le scritte di un passo, finche' va; poi com'e' finito."""
        # Un programma vecchio di Windows scrive nella pagina di codici del PC, non in utf-8: le sue lettere si leggono lo stesso, e un carattere sbagliato non ferma niente.
        a_testo = pc_strumenti.ManMano()
        try:
            while pezzo := self.p.stdout.read(65536):
                self._aggiungi(self._fin_qui(a_testo.decode(pezzo)))
        except (OSError, ValueError):
            pass
        self._aggiungi(self._fin_qui(a_testo.decode(b"", True), True), True)
        codice = self.p.wait()
        if codice:
            self._aggiungi(pc_strumenti._come_si_dice_qui(self.passo, self.testo[-2000:])[1:], True)
        if gruppo := pc_strumenti._PROCESSI.pop(self.p, (0, ""))[0]:
            import ctypes
            ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(gruppo))
        return codice

    def _fin_qui(self, pezzo: str, ultimo: bool = False) -> str:
        """Quello che si puo' leggere: di chi prepara la scheda non quello che sta fra i due segni, dove ci possono essere chiavi."""
        if not self.segno:
            return pezzo
        prima, *altri = (self.dopo + pezzo).split(self.segno, 2)
        if len(altri) == 2:
            self.segno = self.dopo = ""
            self._tieni(altri[0])
            return prima + altri[1]
        if altri:
            self.dopo = self.segno + altri[0]
            return prima
        # Il segno arrivato a meta' aspetta il pezzo dopo.
        meta = 0 if ultimo else next(n for n in range(min(len(prima), len(self.segno)), -1, -1) if self.segno.startswith(prima[len(prima) - n:]))
        self.dopo = prima[len(prima) - meta:]
        return prima[:len(prima) - meta]

    def _tieni(self, stato: str) -> None:
        """Come resta la scheda: la cartella, e le variabili diverse da quelle di un terminale nuovo (None = tolta)."""
        dove, _, resto = stato.replace("\r\n", "\n").partition("\n")
        if os.path.isdir(dove) and Path(dove) != Path(self.cartella or self.radice):
            self.qui = dove
        nomi = str.upper if os.name == "nt" else str
        adesso = {nomi(n): v for n, c_e, v in (r.partition("=") for r in resto.split("\0" if "\0" in resto else "\n")) if n and c_e}
        prima, chiave = {nomi(n): v for n, v in self.base.items()}, (self.chat, self.sua["scheda"])
        diverse = {n: adesso.get(n) for n in prima.keys() | adesso.keys()
                   if n not in _DELLA_SHELL and adesso.get(n) != prima.get(n) and "\n" not in prima.get(n, "")}
        _SCHEDE.pop(chiave, None)
        if diverse:
            _SCHEDE[chiave] = diverse
        for vecchia in list(_SCHEDE)[:-MAX_SCHEDE]:
            del _SCHEDE[vecchia]
        self.sua["ambiente"] = _nome(diverse) if diverse else None

    def _avanzo(self) -> None:
        """Quante delle ultime righe scritte nessuno ha letto: in un terminale vero sono i comandi dopo («npm run dev» scritto mentre
        «npm install» lavora)."""
        threading.Thread(target=self.entrata.close, daemon=True).start()   # in un filo: aspetta chi sta ancora scrivendo, che aspetta chi legge qui sotto
        resto = sum(map(len, iter(lambda: os.read(self.suo, 65536), b"")))
        os.close(self.suo)
        with self.penna:
            while self.lunghe and resto >= self.lunghe[-1]:
                resto -= self.lunghe.pop()
                self.non_lette += 1

    def _aggiungi(self, pezzo: str, ultimo: bool = False) -> None:
        pezzo = self.mezzo + pezzo
        self.mezzo = "" if ultimo or not (m := _MEZZO.search(pezzo)) else m[0]
        # «100%\r\r\n»: chi alla fine della barra va a capo non la riscrive piu'. Le altre volte si': della riga basta com'e' adesso.
        pezzo = re.sub(r"(?<!\r)\r++\n", "\n", _SEGNI.sub("", pezzo[:len(pezzo) - len(self.mezzo)]))
        pezzo = re.sub(r"\r[^\r\n]*(?=\r)", "", pezzo)
        if not pezzo:
            return
        with self.novita:
            self.testo += pezzo
            if (troppi := len(self.testo) - MAX_TESTO) > 0:
                self.testo, self.tolti = self.testo[troppi:], self.tolti + troppi
            if not self.indirizzo and (m := _INDIRIZZO.search(self.testo[-4000:])):
                self.indirizzo = re.sub(r"0\.0\.0\.0|\[::1?\]", "localhost", m[0]).rstrip(".,;")
            self._come_va(pezzo)
            self.novita.notify_all()

    def _come_va(self, pezzo: str) -> None:
        """Righe d'errore e segni che va di nuovo bene. Gli errori usciti insieme sono un guasto solo."""
        *righe, resto = (self.meta_riga + pezzo).split("\n")
        self.meta_riga = resto[-500:]
        for riga in righe[-400:]:
            riga = riga[:500]
            if _DI_NUOVO_BENE.search(riga):
                self.rotto = False
            elif (preciso := _NOME_ERRORE.match(riga)) or _GUASTO.search(riga) and not _NIENTE_GUASTI.search(riga):
                adesso = time.time()
                nuovo = not self.rotto or adesso - self.guasto_t > 2
                if nuovo:
                    self.guasti += 1
                if nuovo or preciso or not _NOME_ERRORE.match(self.guasto_riga):   # «ValueError: ...» dice piu' di «Traceback»
                    self.guasto_riga = riga
                self.rotto, self.guasto_t = True, adesso

    def _guasto(self) -> dict:
        if not (self.rotto and self.accesa):
            return {}
        segno = hashlib.sha1(re.sub(r"\d+", "", self.guasto_riga).encode()).hexdigest()[:10]
        return {"guasto": self.guasti, "guasto_da": round(time.time() - self.guasto_t), "guasto_segno": segno}

    @property
    def accesa(self) -> bool:
        return self.codice is None

    def leggi(self, da: int, attesa: float, coda: bool = False) -> dict:
        """Le scritte da qui in poi, un pezzo alla volta («resta»: quante ce ne sono ancora). coda: chi arriva adesso vuole le ultime, non tutte."""
        fine = time.monotonic() + max(0.0, min(attesa, ATTESA))
        with self.novita:
            while self.tolti + len(self.testo) == da and self.accesa and (resta := fine - time.monotonic()) > 0:   # chi ne ha gia' di piu' guardava un altro, di prima che Jack ripartisse: lo sa subito
                self.novita.wait(resta)
        if attesa and self.accesa and self.tolti + len(self.testo) - da < MAX_PEZZO:
            time.sleep(RACCOLTA)
        with self.novita:
            tutto = self.tolti + len(self.testo)
            da = max(self.tolti, min(max(0, da), tutto), tutto - MAX_PEZZO if coda else 0)
            testo = self.testo[da - self.tolti:][:MAX_PEZZO]
            a = da + len(testo)
            return {**self.scheda(), "testo": testo, "da": da, "a": a, "resta": tutto - a, "non_lette": self.non_lette}

    def scheda(self) -> dict:
        ultima = next((r.strip() for r in reversed(self.testo[-2000:].splitlines()) if r.strip()), "")
        return {"n": self.n, "comando": self.comando[:300], "cartella": self.cartella, "di": self.di, "accesa": self.accesa, "codice": self.codice, "fermata": self.fermata,
                "secondi": round((self.fine or time.time()) - self.inizio), "ultima": ultima[:200], "indirizzo": self.indirizzo, "qui": self.qui, "passi": len(self.passi), **self.sua, **self._guasto()}

    def da_sola(self) -> None:
        """Partita: da adesso «Stop» in chat non la tocca piu', si ferma dal pannello."""
        if (suo := pc_strumenti._PROCESSI.get(self.p)) and suo[1] in pc_strumenti._FERMATI:   # «Stop» arrivato proprio adesso
            self.ferma()
        elif suo:
            pc_strumenti._PROCESSI[self.p] = (suo[0], f"attivita-{self.n}")

    def scrivi(self, testo: str) -> None:
        pc_strumenti._mai_sul_pc(testo, self.radice)   # dentro un terminale acceso una riga e' un comando
        if not self.accesa:
            raise ErrorePC("Quel programma è già finito.")
        dati = (testo[:4000] + "\n").encode("utf-8")
        with self.penna:
            try:
                self.entrata.write(dati)
            except (OSError, ValueError):   # finito proprio adesso
                raise ErrorePC("Quel programma è già finito.") from None
            self.lunghe.append(len(dati))

    def ferma(self) -> None:
        if self.accesa:
            self.fermata = True
            pc_strumenti._uccidi_albero(self.p)


def _di(chat: str) -> list[Attivita]:
    return [x for x in list(_TUTTE.values()) if x.chat == chat]


def _quale(a: dict, chat: str) -> Attivita:
    x = _TUTTE.get(int(a.get("numero") or 0))
    if not x or x.chat != chat:
        raise ErrorePC("Quell'attività non c'è più.")
    return x


def _nome(variabili: dict) -> str:
    """«.venv», o l'ambiente di conda: quello che un terminale scrive davanti a ogni riga."""
    return re.split(r"[\\/]", (variabili.get("VIRTUAL_ENV") or "").rstrip("\\/"))[-1] or variabili.get("CONDA_DEFAULT_ENV") or ""


def _controllato(radice: Path, comando: str, git_ok: bool) -> str:
    comando = (comando or "").strip()
    if not comando:
        raise ErrorePC("Comando vuoto.")
    pc_strumenti._mai_sul_pc(comando, radice)
    if not git_ok:
        pc_strumenti._programmi_di_git(radice, comando)
    return comando


def avvia(radice: Path, comando: str, chat: str, di: str = "jack", git_ok: bool = False, segno: str = "", scheda: str = "", prepara: bool = False,
          passi: list | tuple = ()) -> Attivita:
    comando = _controllato(radice, comando, git_ok)
    if passi:   # la riga intera, prima di cominciarla
        _controllato(radice, " && ".join([comando, *(c for c, _ in passi)]), git_ok)
    with _LOCK:
        if not (prepara and all(p for _, p in passi)) and sum(x.accesa for x in _TUTTE.values()) >= MAX_ACCESE:
            raise ErrorePC(f"Su questo PC ci sono già {MAX_ACCESE} programmi accesi in sottofondo: fermane qualcuno.")
        x = Attivita(radice, comando, chat, di, segno, scheda, prepara, passi)
        if not prepara:
            _TUTTE[x.n] = x
        for vecchia in [y for y in _di(chat) if not y.accesa][:-MAX_FINITE]:
            _TUTTE.pop(vecchia.n, None)
    if prepara:   # «activate» fra le attivita' non compare. «source installa.sh» si': lavora per minuti, e intanto lo si legge e lo si ferma
        with x.novita:
            x.novita.wait_for(lambda: not x.accesa or x.n in _TUTTE, SUBITO)
        if x.accesa or len(x.testo) > MAX_PEZZO:
            _TUTTE[x.n] = x
    return x


def esegui(azione: str, a: dict, radice: Path) -> dict:
    """Azioni «attivita_*» (vedi pc_strumenti.esegui)."""
    chat = insieme.chat_adesso() or str(a.get("chat") or "")
    if not chat:
        raise ErrorePC(str("Manca la chat."))
    nome = azione.removeprefix("attivita_")
    if nome == "avvia":
        comando, git_ok, scheda = str(a.get("comando") or ""), bool(a.get("git_ok")), str(a.get("scheda") or "")[:40] if a.get("di") == "utente" else ""
        if a.get("pronta") and scheda and (chat, scheda) not in _SCHEDE:   # senza dirlo, «pip install» finirebbe nel Python sbagliato
            raise ErrorePC("Jack sul PC è ripartito e ha perso quello che avevi attivato in questa scheda: attivalo di nuovo, poi ripeti il comando.")
        passi = [(str(p["comando"]).strip(), bool(p.get("prepara"))) for p in a.get("passi") or []] if scheda else []
        x = avvia(radice, comando, chat, "utente" if a.get("di") == "utente" else "jack", git_ok, str(a.get("segno") or ""), scheda, bool(a.get("prepara") and scheda), passi)
        # Chi ha chiesto vede subito com'e' partito: un server dice il suo indirizzo, uno script sbagliato il suo errore.
        fine = time.monotonic() + max(0.0, min(float(a.get("attesa") or 0), 20))
        while time.monotonic() < fine and x.accesa and not x.indirizzo:
            time.sleep(0.1)
        x.da_sola()
        return {"ok": True, **x.leggi(0, 0, x.di == "jack"), "n": x.n if x.n in _TUTTE else 0}
    if nome == "elenco":
        return {"ok": True, "attivita": [x.scheda() for x in _di(chat)]}
    x = _quale(a, chat)
    if nome == "leggi":
        return {"ok": True, **x.leggi(int(a.get("da") or 0), float(a.get("attesa") or 0), a.get("di") == "jack" or bool(a.get("coda")))}
    if a.get("di") == "jack" and x.di == "utente" and nome in ("scrivi", "ferma"):
        raise ErrorePC(str("Quel programma l'ha acceso l'utente nel suo Terminale: non è tuo. Se serve, chiedigli di farlo lui."))
    if nome == "scrivi":
        x.scrivi(str(a.get("testo") or ""))
        return {"ok": True}
    if nome == "ferma":
        x.ferma()
        return {"ok": True, **x.scheda()}
    return {"ok": False, "errore": "Azione sconosciuta: aggiorna Jack su questo PC."}


def accese() -> int:
    return sum(x.accesa for x in list(_TUTTE.values()))


def ferma_in(cartella: Path) -> None:
    """Quello che gira in questa cartella: sta per sparire (copia_pc.py)."""
    for x in list(_TUTTE.values()):
        if x.radice == cartella and x.accesa:
            x.sparisce = True
            x.ferma()


def ferma_tutte() -> None:
    """Jack si chiude, o il PC si scollega: niente programmi orfani."""
    _SCHEDE.clear()
    for x in list(_TUTTE.values()):
        x.ferma()


atexit.register(ferma_tutte)
