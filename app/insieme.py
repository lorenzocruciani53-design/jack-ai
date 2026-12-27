"""Piu' chat di Jack (e l'utente nell'editor) sugli stessi file, senza cancellarsi il lavoro a vicenda (22/12/2026).

Prima una chat che riscriveva un file intero cancellava cio' che un'altra chat, o l'utente, ci aveva appena messo: ne
restava solo una copia, e nessuno lo diceva. Qui stanno i pezzi comuni ai file dei PC (pc_strumenti.py) e ai progetti
online (codice.py):
- impronta(): riconosce una versione di un file;
- Visti: cosa ha visto ogni chat di ogni file. Per riscriverlo tutto deve averlo letto, e dev'essere rimasto com'era;
- unisci(): mette insieme due modifiche fatte sullo stesso file in punti diversi (l'utente nell'editor e Jack);
- ADESSO: la chat per cui sta lavorando questo filo, cosi' anche lo schermo del PC sa di chi e' ogni gesto
  (turno_schermo.py, posto.py, cornice.py, pc_browser.py).

Solo libreria standard: gira anche dentro Jack.exe. I ricordi di Visti stanno in memoria: dopo un riavvio basta rileggere.
"""
from __future__ import annotations

import difflib
import hashlib
import threading
import time
from collections import OrderedDict
from contextvars import ContextVar
from typing import NamedTuple

EDITOR = "editor:"     # davanti all'id della chat: e' l'utente che salva dall'editor di quella chat
MAX_CHAT = 200         # chat ricordate
MAX_FILE = 500         # file ricordati per chat
MAX_RIGHE_UNISCI = 20_000
MAX_CONFRONTO = 4_000_000  # righe per righe: oltre, il pezzo cambiato conta come uno solo (confrontarlo sarebbe lento)


class Chi(NamedTuple):
    """Chi sta lavorando su un file: la chat (id e titolo) o l'editor. «telefono»: lo chiede da li', e il PC lo vede solo sullo schermo dal vivo."""
    chat: str
    titolo: str = ""
    telefono: bool = False

    @property
    def nome(self) -> str:
        return nome_chat(self.chat, self.titolo)

    @property
    def argomenti(self) -> dict:
        """Da aggiungere agli argomenti di una richiesta a un PC."""
        return {"chat": self.chat, "titolo": self.titolo}


def chi_da(a: dict) -> Chi | None:
    """Dagli argomenti di una richiesta. None = non si sa chi e' (un Jack online di prima): nessun controllo in piu'."""
    chat = str(a.get("chat") or "").strip()[:80]
    return Chi(chat, " ".join(str(a.get("titolo") or "").split())[:60], a.get("telefono") is True) if chat else None


# Sul PC: la chat che ha chiesto il lavoro di questo filo (ogni richiesta ha il suo). La mette pc_strumenti.esegui.
ADESSO: ContextVar[Chi | None] = ContextVar("jack_chat_adesso", default=None)


def chat_adesso() -> str:
    """L'id della chat per cui si sta lavorando; "" se non l'ha detto (un Jack online di prima)."""
    chi = ADESSO.get()
    return chi.chat if chi else ""


def per_jack(altre: list[dict]) -> str:
    """Le istruzioni per Jack quando altre chat lavorano negli stessi file. "" se e' solo."""
    if not altre:
        return ""
    righe = []
    for x in altre[:6]:
        file = [str(f) for f in x.get("file") or []]
        cosa = f"; ha cambiato {', '.join(file[:8])}{' e altri' if len(file) > 8 else ''}" if file else ""
        righe.append(f"- {x.get('nome')}: {'ci sta lavorando ADESSO' if x.get('adesso') else 'ultima modifica ' + str(x.get('quando'))}{cosa}")
    return ("\n\nALTRE CHAT DI JACK LAVORANO IN QUESTI STESSI FILE (per lo stesso utente):\n" + "\n".join(righe) + """
- I file che cambiano loro toccali solo con la modifica di un pezzo e solo sulle righe che servono a te: non riscriverli
  interi, non togliere e non «sistemare» quello che hanno aggiunto loro, anche se non sai a cosa serve.
- git: aggiungi e salva solo i TUOI file, per nome (git add a.txt b.css). Mai «git add .», «commit -a», stash, checkout,
  restore, reset, pull: prenderebbero o cancellerebbero anche il loro lavoro a meta'.
- Se per la richiesta devi cambiare proprio la stessa cosa a cui lavora un'altra chat, fallo solo se non la rompe, e
  dillo all'utente.
""")


def editor_di(chat: str) -> str:
    """Chi salva dall'editor aperto accanto a quella chat."""
    return EDITOR + chat


def e_editor(chat: str) -> bool:
    return chat.startswith(EDITOR)


def una_chat(chi: Chi | None) -> bool:
    """E' Jack che lavora in una chat (non l'utente nell'editor, ne' un Jack online di prima che non lo dice)."""
    return bool(chi) and not e_editor(chi.chat)


def nome_chat(chat: str, titolo: str = "") -> str:
    if e_editor(chat):
        return "l'utente, dall'editor"
    titolo = " ".join(str(titolo or "").split())[:60]
    return f"la chat «{titolo}»" if titolo else "un'altra chat di Jack"


def quanto_fa(quando: float, adesso: float | None = None) -> str:
    secondi = max(0.0, (time.time() if adesso is None else adesso) - float(quando or 0))
    if secondi < 45:
        return "pochi secondi fa"
    minuti = round(secondi / 60)
    if minuti < 60:
        return "un minuto fa" if minuti <= 1 else f"{minuti} minuti fa"
    ore = round(secondi / 3600)
    if ore < 24:
        return "un'ora fa" if ore == 1 else f"{ore} ore fa"
    return time.strftime("il %d/%m alle %H:%M", time.localtime(float(quando)))


def impronta(contenuto: bytes | str) -> str:
    dati = contenuto.encode("utf-8", "surrogatepass") if isinstance(contenuto, str) else contenuto
    return hashlib.sha256(dati).hexdigest()[:20]


# ------------------------------------------------------------------ cosa ha visto ogni chat

class Visti:
    """Per ogni chat, l'ultima versione che ha visto di ogni file e quali righe ne ha lette."""

    def __init__(self) -> None:
        self._chat: OrderedDict[str, OrderedDict[str, dict]] = OrderedDict()
        self._chiave = threading.Lock()

    def _voci(self, chat: str) -> OrderedDict[str, dict]:
        voci = self._chat.setdefault(chat, OrderedDict())
        self._chat.move_to_end(chat)
        while len(self._chat) > MAX_CHAT:
            self._chat.popitem(last=False)
        return voci

    def _metti(self, chat: str, file: str, voce: dict) -> None:
        voci = self._voci(chat)
        voci[file] = voce
        voci.move_to_end(file)
        while len(voci) > MAX_FILE:
            voci.popitem(last=False)

    def letto(self, chat: str, file: str, segno: str, da: int = 1, a: int = 0, totale: int = 0) -> None:
        """La chat ha letto le righe da-a (su totale) di questa versione. Le letture a pezzi si sommano."""
        with self._chiave:
            vecchia = self._chat.get(chat, {}).get(file)
            if vecchia and vecchia["segno"] != segno:
                vecchia = None
            if vecchia and not self._mancano(vecchia):  # la conosce gia' tutta: rileggerne un pezzo non toglie niente
                self._metti(chat, file, {**vecchia, "quando": time.time()})
                return
            tratti = _uniti([*(vecchia["tratti"] if vecchia else []), *([(da, a)] if a >= da else [])])
            self._metti(chat, file, {"segno": segno, "tratti": tratti, "totale": totale, "quando": time.time()})

    def scritto(self, chat: str, file: str, segno: str) -> None:
        """La chat ha scritto lei tutto il file: lo conosce per intero."""
        with self._chiave:
            self._metti(chat, file, {"segno": segno, "tratti": [], "totale": 0, "quando": time.time()})

    def modificato(self, chat: str, file: str, prima: str, dopo: str) -> str:
        """La chat ha cambiato un pezzo del file. Se era ancora la versione che conosceva, conosce anche quella nuova;
        se no del resto sa solo che esiste. Ritorna "cambiato" quando intanto il file non era piu' quello che aveva visto."""
        with self._chiave:
            voce = self._chat.get(chat, {}).get(file)
            intera = bool(voce) and voce["segno"] == prima and not self._mancano(voce)
            self._metti(chat, file, {"segno": dopo, "tratti": [], "totale": 0 if intera else 1, "quando": time.time()})
            return "cambiato" if voce and voce["segno"] != prima else ""

    def dimentica(self, chat: str, file: str) -> None:
        with self._chiave:
            self._chat.get(chat, {}).pop(file, None)

    @staticmethod
    def _mancano(voce: dict) -> bool:
        """Ci sono righe che la chat non ha letto?"""
        return bool(voce["totale"]) and _uniti([*voce["tratti"]])[:1] != [(1, voce["totale"])]

    def problema(self, chat: str, file: str, segno: str) -> str:
        """Perche' questa chat non puo' riscrivere tutto il file che adesso ha questa impronta: "mai" (non l'ha letto),
        "cambiato" (dopo che l'ha letto) o "a_pezzi" (ne ha letto solo una parte). "" = puo'."""
        with self._chiave:
            voce = self._chat.get(chat, {}).get(file)
            if not voce:
                return "mai"
            if voce["segno"] != segno:
                return "cambiato"
            return "a_pezzi" if self._mancano(voce) else ""

    def quando(self, chat: str, file: str) -> float:
        """Quando questa chat ha visto il file l'ultima volta (0 = mai)."""
        with self._chiave:
            return float((self._chat.get(chat, {}).get(file) or {}).get("quando") or 0)


def _uniti(tratti: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Le righe lette in piu' volte, unite dove si toccano: [(1, 50), (51, 90)] -> [(1, 90)]."""
    fuori: list[tuple[int, int]] = []
    for da, a in sorted(tratti):
        if fuori and da <= fuori[-1][1] + 1:
            fuori[-1] = (fuori[-1][0], max(fuori[-1][1], a))
        else:
            fuori.append((da, a))
    return fuori


# ------------------------------------------------------------------ due modifiche insieme

def _cambi(base: list[str], altro: list[str]) -> set[tuple]:
    """(prima riga, ultima riga esclusa, righe nuove) di ogni punto cambiato, contate sulla versione di partenza."""
    inizio = fine = 0
    corto = min(len(base), len(altro))
    while inizio < corto and base[inizio] == altro[inizio]:
        inizio += 1
    while fine < corto - inizio and base[-1 - fine] == altro[-1 - fine]:
        fine += 1
    prima, dopo = base[inizio:len(base) - fine], altro[inizio:len(altro) - fine]
    if len(prima) * len(dopo) > MAX_CONFRONTO:
        return {(inizio, inizio + len(prima), tuple(dopo))}
    confronto = difflib.SequenceMatcher(None, prima, dopo, autojunk=False)
    return {(inizio + i1, inizio + i2, tuple(dopo[j1:j2]))
            for tipo, i1, i2, j1, j2 in confronto.get_opcodes() if tipo != "equal"}


def _si_scontrano(uno: tuple, altro: tuple) -> bool:
    """Le stesse righe cambiate in due modi, o due aggiunte nello stesso punto (quale va prima?). Righe vicine no."""
    (da, a, _), (da2, a2, _) = uno, altro
    return uno != altro and ((da < a2 and da2 < a) or da == a == da2 == a2)


def _due_versioni(base: str, mio: str, loro: str) -> tuple[list[str], set[tuple], set[tuple]] | None:
    righe, a_mano, altre = base.split("\n"), mio.split("\n"), loro.split("\n")
    if max(len(righe), len(a_mano), len(altre)) > MAX_RIGHE_UNISCI:
        return None
    return righe, _cambi(righe, a_mano), _cambi(righe, altre)


def _metti(righe: list[str], cambi, da: int = 0) -> str:
    """Le righe (dalla numero «da») con dentro quei cambi."""
    righe = list(righe)
    for inizio, fine, nuove in sorted(cambi, reverse=True):
        righe[inizio - da:fine - da] = nuove
    return "\n".join(righe)


def unisci(base: str, mio: str, loro: str, tieni: str = "") -> str | None:
    """Le due versioni nate da «base», messe insieme. Dove hanno cambiato le stesse righe decide una persona: tieni
    («mie» o «altre») dice quali restano, solo li'; senza, None."""
    if mio == loro or base == loro:
        return mio
    if base == mio:
        return loro
    versioni = _due_versioni(base, mio, loro)
    if not versioni:
        return None
    righe, miei, altri = versioni
    if any(_si_scontrano(x, y) for x in miei for y in altri):
        if tieni not in ("mie", "altre"):
            return None
        vince, cede = (miei, altri) if tieni == "mie" else (altri, miei)
        miei, altri = vince, {x for x in cede if not any(_si_scontrano(x, y) for y in vince)}
    return _metti(righe, miei | altri)


def scontri(base: str, mio: str, loro: str) -> list[dict]:
    """I primi punti in cui le due versioni hanno cambiato le stesse righe, come sono in ognuna: per chi deve scegliere."""
    versioni = _due_versioni(base, mio, loro)
    if not versioni:
        return []
    righe, miei, altri = versioni
    di_chi = [(x, "mie") for x in miei if any(_si_scontrano(x, y) for y in altri)]
    di_chi += [(y, "altre") for y in altri if any(_si_scontrano(x, y) for x in miei)]
    gruppi: list[dict] = []
    for cambio, chi in sorted(di_chi):
        da, a, _ = cambio
        g = gruppi[-1] if gruppi else None
        if not g or not (da < g["a"] or da == a == g["da"] == g["a"]):
            g = {"da": da, "a": a, "mie": [], "altre": []}
            gruppi.append(g)
        g["a"] = max(g["a"], a)
        g[chi].append(cambio)
    return [{"riga": g["da"] + 1, **{chi: _metti(righe[g["da"]:g["a"]], g[chi], g["da"])[:600] for chi in ("mie", "altre")}}
            for g in gruppi[:4]]
