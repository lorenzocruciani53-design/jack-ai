"""Le finestre «Apri» e «Salva con nome» di Windows (24/12/2026).

Provando Jack con un'AI vera, «esporta l'elenco sul Desktop» finiva nei Documenti: nel nome scriveva «Desktop/fatture.csv», che per Windows non vuol dire niente, o cercava la
cartella cliccando in giro. Qui:
- guarda(): e' una di quelle finestre? Si riconosce da come e' fatta, non dal titolo: vale in ogni lingua. Dice anche che cartella mostra e che nome c'e' scritto;
- vero(): «Desktop/fatture.csv» diventa il percorso intero, che in quelle finestre si puo' scrivere al posto del nome;
- metti(): il nome si mette nel campo tutto insieme: battendolo si apre l'elenco dei suggerimenti, che copre «Salva» e si mangia il clic;
- prima() e dopo(): quando la finestra si chiude, il file c'e' davvero? Lo si guarda sul disco, e lo si dice."""
from __future__ import annotations

import ctypes
import os
import re
import time
from pathlib import Path

from . import elenchi_grandi

_IL_NOME = (1001, 1148, 1152)   # il campo del nome: in «Salva con nome», in «Apri», in «Scegli una cartella» e nelle finestre di una volta
_DENTRO = ("DUIViewWndClassName", "SHELLDLL_DefView")
ATTESA = 2.5                    # secondi: quanto un programma ci mette di solito a scrivere il file


class Errore(Exception):
    """Quel percorso non va: lo si dice prima di scriverlo."""


def _numero(h: int) -> int:
    return ctypes.windll.user32.GetDlgCtrlID(ctypes.c_void_p(h))


def _si_vede(h: int) -> bool:
    return bool(ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(h)))


def _testo(h: int) -> str:
    t = ctypes.create_unicode_buffer(1100)
    elenchi_grandi._manda(h, 0x000D, 1100, ctypes.addressof(t))
    return t.value.strip()


def _dove(barra: str) -> tuple[str, str]:
    """«Indirizzo: C:\\Users\\io\\Desktop» -> (il percorso, come lo direbbe una persona). Certe cartelle le dice solo per nome («Indirizzo: Documenti»)."""
    from . import file_pc
    detta = barra.split(": ", 1)[-1].strip()
    try:
        if re.match(r"[A-Za-z]:\\", detta):
            return detta, file_pc.bella(Path(detta))
        k, vere = file_pc.nota(detta), file_pc.cartelle()
        if k in vere:
            return str(vere[k]), file_pc.COME[k]
    except Exception:  # noqa: BLE001 - una cartella che non e' sul disco (rete, «Questo PC»)
        pass
    return "", detta


def guarda(finestra: int) -> dict | None:
    """{"h", "campo": il campo del nome, "z": dov'e', "nome": che cosa c'e' scritto, "cartella", "detta", "ok": il pulsante che conferma}. None = non e' una di quelle."""
    if os.name != "nt" or not finestra or elenchi_grandi._classe(finestra) != "#32770":
        return None
    figlie = [(h, elenchi_grandi._classe(h)) for h in elenchi_grandi._figlie(finestra)]
    if not any(c in _DENTRO for _h, c in figlie):
        return None
    campo = next((h for h, c in figlie if c == "Edit" and _numero(h) in _IL_NOME and _si_vede(h)), 0)
    if not campo:
        return None
    barra = next((t for h, c in figlie if c == "ToolbarWindow32" and _numero(h) == 1001 and (t := _testo(h))), "")
    cartella, detta = _dove(barra) if barra else ("", "")
    ok = next((_testo(h) for h, c in figlie if c == "Button" and _numero(h) == 1), "")
    return {"h": finestra, "campo": campo, "z": elenchi_grandi._posto(campo), "nome": _testo(campo), "cartella": cartella, "detta": detta, "ok": ok.replace("&", ""),
            "apre": _numero(campo) == 1148, "domanda": False}


def col_cursore(finestra: int) -> int:
    """Il campo del nome, se e' li' che si sta per scrivere (0 = no)."""
    d = guarda(finestra)
    if not d:
        return 0
    from . import campi_data
    return d["campo"] if campi_data.Campo(d["campo"]).davvero_scelto() else 0


def vero(testo: str) -> str:
    """Quello che va scritto nel campo del nome: il percorso intero se Jack ha detto anche la cartella, se no il nome com'e'."""
    from . import file_pc
    t = str(testo or "").strip().strip("\"«»").strip()
    try:
        p = file_pc._percorso(t)
    except Exception:  # noqa: BLE001 - una cartella di rete o un percorso strano: com'e', ci pensa Windows
        return t
    if p is None:
        return t
    if not p.is_dir() and not p.parent.is_dir():
        raise Errore(f"la cartella {file_pc.bella(p.parent)} non c'e'. Creala prima con pc_file_cambia (azione «crea_cartella»), poi riscrivi qui il nome.")
    return str(p)


def metti(campo: int, testo: str) -> bool:
    t = ctypes.create_unicode_buffer(testo)
    elenchi_grandi._manda(campo, 0x000C, 0, ctypes.addressof(t))
    if _testo(campo) != testo.strip():
        return False
    elenchi_grandi._manda(campo, 0x00B1, len(testo), len(testo))   # il cursore in fondo
    return True


def riga(d: dict, campo: str) -> str:
    """Per l'elenco che legge Jack."""
    nome = campo or "Nome file"
    return (f"(E' la finestra per scegliere un file o dove salvarlo" + (f": adesso mostra la cartella «{d['detta']}»" if d["detta"] else "") + f". Per un'altra cartella non serve cliccare: "
            f"scrivi in «{nome}» anche dove, es. «Desktop/nome del file.csv», poi clicca «{d['ok'] or 'Salva'}».)")


def _nel_nome(d: dict) -> str:
    return f"pc_scrivi_testo con «nome» = «{d.get('detto') or 'Nome file'}»"


def ci_sono(d: dict, cercato: str) -> str:
    """La parola cercata e' il nome di un file di questa cartella, solo che adesso non si vede. "" = qui non c'e'."""
    nomi = cerca(d, cercato)
    if not nomi:
        return ""
    return (f"In «{d['detta']}», piu' giu' nell'elenco, c'e': " + ", ".join(f"«{n}»" for n in nomi) + f".\nPer usarne uno non serve cercarlo a mano: {_nel_nome(d)} e «testo» = il suo nome, "
            f"poi clicca «{d['ok'] or 'Apri'}».")


def non_c_e(d: dict, cercato: str) -> str:
    if qui := ci_sono(d, cercato):
        return qui
    return (f"in questa finestra non vedo «{cercato[:60]}»" + (f", e nella cartella «{d['detta']}» non c'e'" if d["cartella"] else "")
            + f". Se e' un file o una cartella: {_nel_nome(d)} e «testo» = il percorso («Desktop/{cercato[:40]}»); se non sai dove sta, cercalo con pc_file_leggi.")


def cerca(d: dict, cercato: str, quante: int = 8) -> list[str]:
    """I file di quella cartella con quelle parole nel nome: la finestra ne mostra solo qualcuno."""
    from . import file_pc
    try:
        return [x.name for x in sorted(os.scandir(d["cartella"]), key=lambda x: x.name.lower()) if file_pc._va_bene(x.name, cercato) and not file_pc._nascosto(Path(x.path))][:quante]
    except Exception:  # noqa: BLE001 - non e' una cartella del disco
        return []


# ------------------------------------------------------------------ il file c'e' davvero?

def _quando(p: Path) -> tuple | None:
    """(quando e' nato o cambiato, quanto pesa). Anche la nascita: un file copiato si porta dietro la data dell'originale."""
    try:
        st = p.stat()
        return max(st.st_mtime, st.st_ctime), st.st_size
    except OSError:
        return None


def prima(finestra: int) -> dict | None:
    """Com'e' la finestra un attimo prima del gesto. Anche quando sopra c'e' «Il file esiste gia': sostituirlo?», che e' una finestra sua."""
    if os.name != "nt" or not finestra:
        return None
    try:
        d = guarda(finestra)
        if not d and elenchi_grandi._classe(finestra) == "#32770":
            di_chi = ctypes.windll.user32.GetWindow(ctypes.c_void_p(finestra), 4) or 0
            d = guarda(int(di_chi))
            if d:
                d["domanda"] = True
    except Exception:  # noqa: BLE001
        return None
    return {**d, "quando": time.time()} if d and not d["apre"] else None


def _il_file(d: dict) -> Path | None:
    nome = d["nome"].strip().strip('"')
    if not nome or re.search(r'[*?"<>|]', nome):
        return None
    p = Path(os.path.expandvars(nome))
    if not p.is_absolute():
        if not d["cartella"]:
            return None
        p = Path(d["cartella"]) / nome
    return p


def dopo(era: dict | None, scritto: str = "", confermato: bool = False) -> str:
    """Se la finestra si e' chiusa: il file e' nato (o cambiato) adesso? «scritto» = il nome messo con quest'ultimo gesto. "" = non c'e' niente da dire."""
    if not era or _si_vede(era["h"]):
        return ""
    from . import file_pc
    p = _il_file({**era, "nome": scritto or era["nome"]})
    if not p or p.is_dir():
        return ""
    fine = time.time() + (ATTESA if confermato or era.get("domanda") else 0.4)
    while True:
        for q in (p, *_con_l_estensione(p)):
            com_e = _quando(q)
            if com_e and com_e[0] >= era["quando"] - 2:
                return f"\n(SALVATO: «{q.name}» c'e', in {file_pc.bella(q.parent)}, {file_pc._peso(com_e[1])}. Controllato sul disco.)"
        if time.time() >= fine:
            break
        time.sleep(0.15)
    if _quando(p) or not confermato:   # c'era gia' e non e' cambiato, o si e' annullato
        return ""
    return (f"\n(ATTENZIONE: la finestra si e' chiusa, ma «{p.name}» in {file_pc.bella(p.parent)} non c'e' ancora. Prima di dire che e' salvato aspetta un momento e controlla con pc_file_leggi.)")


def _con_l_estensione(p: Path) -> list[Path]:
    """«fatture» senza «.csv»: l'estensione l'aggiunge il programma."""
    try:
        return [Path(x.path) for x in os.scandir(p.parent) if x.is_file() and x.name.rsplit(".", 1)[0] == p.name][:5]
    except OSError:
        return []
