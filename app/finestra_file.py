"""Le finestre «Apri» e «Salva con nome» di Windows (24/12/2026).

Provando Jack con un'AI vera, «esporta l'elenco sul Desktop» finiva nei Documenti: nel nome scriveva «Desktop/fatture.csv», che per Windows non vuol dire niente, o cercava la
cartella cliccando in giro. Qui:
- guarda(): e' una di quelle finestre? Si riconosce da come e' fatta, non dal titolo: vale in ogni lingua. Dice anche che cartella mostra e che nome c'e' scritto;
- vero(): «Desktop/fatture.csv» diventa il percorso intero, che in quelle finestre si puo' scrivere al posto del nome;
- al_suo_posto(): l'utente ha detto «sul Desktop» e la finestra mostra Documenti: col solo nome il file finirebbe li' (e' successo esportando e stampando);
- metti(): il nome si mette nel campo tutto insieme: battendolo si apre l'elenco dei suggerimenti, che copre «Salva» e si mangia il clic;
- il_pulsante(): «Salva» su un computer in inglese e' «Save»: quello che conferma e' sempre lo stesso pulsante;
- prima() e dopo(): quando la finestra si chiude, il file c'e' davvero, e proprio dove doveva? Lo si guarda sul disco, e lo si dice.

Sul Mac e su Linux quelle finestre sono fatte in tutt'altro modo: come si riconoscono, si riempiono e si confermano sta in finestra_file_mac.py e finestra_file_linux.py. Quello che si
decide (dove va il file, se c'e' davvero, che cosa dirne) sta qui per tutti."""
from __future__ import annotations

import ctypes
import os
import re
import time
from pathlib import Path

from . import elenchi_grandi
from .strato import mac

_IL_NOME = (1001, 1148, 1152)   # il campo del nome: in «Salva con nome», in «Apri», in «Scegli una cartella» e nelle finestre di una volta
_DENTRO = ("DUIViewWndClassName", "SHELLDLL_DefView")
_DELLA_STAMPA = (1056, 1058)    # «Tutto» e «Pagine»: anche «Stampa» ha un elenco (di stampanti) e un campo 1152 (quali pagine), e sembrava una finestra dei file (24/12/2026)
# Come si dicono «vai avanti» e «lascia stare» in quelle finestre: Jack usa la lingua dell'utente, il pulsante quella del computer.
_PER_SALVARE = (r"salva|registra|save|speichern|sichern|enregistrer|guardar|salvar|desa|gem|spara|lagre|opslaan|bewaar|tallenna|zapisz|uložit|uložiť|shrani|spremi|mentés|salvează|salvare|kaydet|сохранить|"
                r"зберегти|αποθήκευση|保存|저장")
_PER_APRIRE = r"apri|open|öffnen|ouvrir|abrir|obre|åbn|öppna|åpne|openen|avaa|otwórz|otevřít|otvoriť|megnyitás|deschide(?:re)?|aç|открыть|відкрити|άνοιγμα|打开|開く|열기"
SALVA, APRE = re.compile(rf"(?i)^\W*(?:{_PER_SALVARE})\W*$"), re.compile(rf"(?i)^\W*(?:{_PER_APRIRE})\W*$")
AVANTI = re.compile(rf"(?i)^\W*(?:{_PER_SALVARE}|{_PER_APRIRE}|ok|conferma|confirm\w*|seleziona\w*|select\w*|scegli|choose|invio|enter)\W*$")
INDIETRO = re.compile(r"(?i)^\W*(?:annulla|cancel|abbrechen|annuler|cancelar|cancel·la|annuller|avbryt|annuleren|peruuta|anuluj|storno|zrušit|zrušiť|prekliči|odustani|mégse|anulare|iptal|отмена|скасувати|άκυρο|取消|キャンセル|취소)\W*$")
NO = re.compile(r"(?i)^\W*(?:no|non|nein|não|nao|nej|nei|nee|ei|nie|ne|nem|nu|hayır|нет|ні|όχι|否|いいえ|아니(?:요|오)?)\W*$")
_LENTO = 2.0                    # secondi: quanto si aspetta un gesto prima di dire che si e' perso
ATTESA = 2.5                    # secondi: quanto un programma ci mette di solito a scrivere il file


class Errore(Exception):
    """Quel percorso non va: lo si dice prima di scriverlo."""


def _suo():
    """Come si parla con quelle finestre su questo sistema, che non e' Windows."""
    return mac.le_finestre_dei_file()


def _numero(h: int) -> int:
    return ctypes.windll.user32.GetDlgCtrlID(ctypes.c_void_p(h))


def _si_vede(h) -> bool:
    if mac.altrove():
        return _suo().ancora_li(h)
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
    if mac.altrove():
        return _suo().guarda(finestra)
    if os.name != "nt" or not finestra or elenchi_grandi._classe(finestra) != "#32770":
        return None
    figlie = [(h, elenchi_grandi._classe(h)) for h in elenchi_grandi._figlie(finestra)]
    if not any(c in _DENTRO for _h, c in figlie):
        return None
    campo = next((h for h, c in figlie if c == "Edit" and _numero(h) in _IL_NOME and _si_vede(h)), 0)
    if not campo or any(c == "Button" and _numero(h) in _DELLA_STAMPA for h, c in figlie):
        return None
    barra = next((t for h, c in figlie if c == "ToolbarWindow32" and _numero(h) == 1001 and (t := _testo(h))), "")
    cartella, detta = _dove(barra) if barra else ("", "")
    ok, no = (next((_testo(h) for h, c in figlie if c == "Button" and _numero(h) == n), "").replace("&", "") for n in (1, 2))
    return {"h": finestra, "campo": campo, "z": elenchi_grandi._posto(campo), "nome": _testo(campo), "cartella": cartella, "detta": detta, "ok": ok, "no": no,
            "apre": _numero(campo) == 1148, "salva": _numero(campo) == 1001, "domanda": False}


def il_pulsante(d: dict, nome) -> str:
    """Il nome che ha su questo computer il pulsante che Jack chiama «Salva», «Apri» o «Annulla». "" = parla d'altro."""
    return d.get("ok") or "" if AVANTI.match(str(nome or "")) else d.get("no") or "" if INDIETRO.match(str(nome or "")) else ""


def col_cursore(finestra: int):
    """Il campo del nome, se e' li' che si sta per scrivere (0 = no)."""
    if mac.altrove():
        try:
            return _suo().col_cursore(finestra) or 0
        except Exception:  # noqa: BLE001 - un programma che non si lascia leggere: si scrive dov'e' il cursore, come sempre
            return 0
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


def al_suo_posto(d: dict, testo: str, cartella: str = "") -> tuple[str, str]:
    """(quello che va scritto nel campo del nome, che cosa dirne). «cartella» = dove l'utente ha chiesto di salvare: se la finestra ne mostra un'altra e Jack ha detto solo
    il nome, si scrive il percorso intero. Se Jack e' gia' andato in una sottocartella di quella, resta li'."""
    from . import file_pc
    scritto = vero(testo)
    try:
        giusta = file_pc.cartelle().get(file_pc.nota(cartella)) if cartella and not d["apre"] else None
        if not giusta or not scritto or re.search(r'[\\/:*?"<>|]', scritto):
            return scritto, ""
        adesso = Path(d["cartella"]) if d["cartella"] else None
        if adesso and (adesso == giusta or giusta in adesso.parents):
            return scritto, ""
    except Exception:  # noqa: BLE001 - una cartella che non si lascia guardare: com'era
        return scritto, ""
    return str(giusta / scritto), (f" (La finestra era su «{d['detta']}»" if d["detta"] else " (Ho scritto dove") + f": l'utente lo vuole in «{file_pc.bella(giusta)}», e col percorso intero va li'.)"


def dove_chiesto(finestra: int, cartella: str) -> tuple[str, str]:
    """Un attimo prima di confermare: il nome nel campo porta dove l'ha chiesto l'utente? Se no lo si completa. (quello che c'e' scritto adesso, che cosa dirne); vuoti = era a posto."""
    d = guarda(finestra) if cartella else None
    if not d or d["apre"] or not d["nome"]:
        return "", ""
    try:
        giusto, detto = al_suo_posto(d, d["nome"], cartella)
    except Errore:
        return "", ""
    return (giusto, detto) if detto and metti(d["campo"], giusto) else ("", "")


def metti(campo, testo: str) -> bool:
    """Il nome al posto di quello che c'e', come se lo si incollasse: cambiandolo in un altro modo si legge quello nuovo, ma certe finestre salvano col nome di prima
    (24/12/2026: «fatture dicembre» nel campo, «elenco.csv» sul disco)."""
    if mac.altrove():
        return _suo().metti(campo, testo)
    t = ctypes.create_unicode_buffer(testo)
    elenchi_grandi._manda(campo, 0x00B1, 0, -1)                      # tutto scelto
    elenchi_grandi._manda(campo, 0x00C2, 1, ctypes.addressof(t))     # e al suo posto questo
    if _testo(campo) != testo.strip():
        elenchi_grandi._manda(campo, 0x000C, 0, ctypes.addressof(t))
        elenchi_grandi._manda(campo, 0x00B9, 1, 0)                   # «l'ha cambiato qualcuno»
        if _testo(campo) != testo.strip():
            return False
    elenchi_grandi._manda(campo, 0x00B1, len(testo), len(testo))   # il cursore in fondo
    return True


def col_suo_nome(dati: dict) -> dict:
    """Mac e Linux: il campo del nome si chiama come la scritta che ha accanto; se non ce l'ha, «Nome file»."""
    for e in dati["elementi"] if dati.get("di_file") else ():
        if e.get("nome_file"):
            if not e["n"].strip():
                e["vero"], e["n"] = e["n"], "Nome file"
            dati["di_file"]["detto"] = e["n"]
    return dati


def riga(d: dict, campo: str) -> str:
    """Per l'elenco che legge Jack."""
    nome, salva = campo or "Nome file", d.get("salva")
    return (f"(E' la finestra {'«Salva con nome»' if salva else 'per scegliere un file o dove salvarlo'}" + (f": adesso mostra la cartella «{d['detta']}»" if d["detta"] else "")
            + f". {'Le cartelle e gli altri pulsanti non servono' if salva else 'Per un' + chr(39) + 'altra cartella non serve cliccare'}: "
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


def prima(finestra: int, anche_apri: bool = False) -> dict | None:
    """Com'e' la finestra un attimo prima del gesto. Anche quando sopra c'e' «Il file esiste gia': sostituirlo?», che e' una finestra sua. Quella di «Apri» solo se la si vuole."""
    if not finestra or os.name != "nt" and not mac.altrove():
        return None
    try:
        d = guarda(finestra)
        if mac.altrove():
            if not d and (d := _suo().sotto(finestra)):
                d["domanda"] = True
        elif not d and elenchi_grandi._classe(finestra) == "#32770":
            di_chi = ctypes.windll.user32.GetWindow(ctypes.c_void_p(finestra), 4) or 0
            d = guarda(int(di_chi))
            if d:
                d["domanda"] = True
    except Exception:  # noqa: BLE001
        return None
    return {**d, "quando": time.time()} if d and (anche_apri or not d["apre"]) else None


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


_SI = 6   # il pulsante «Si'» nelle domande di Windows, in ogni lingua


def _stesso_nome(p: Path, chiesto: str) -> bool:
    """Il file che si sta per sostituire e' proprio quello che ha nominato l'utente?"""
    piatto = lambda t: re.sub(r"[\W_]+", " ", str(t).casefold()).strip()  # noqa: E731
    voluto = re.split(r"[\\/]", str(chiesto).strip())[-1]
    return bool(piatto(voluto)) and piatto(voluto) in (piatto(p.name), piatto(p.stem))


def rispondi_si(era: dict | None, davanti: int, chiesto: str, scritto: str = "") -> bool:
    """Ha premuto «Salva», e Windows chiede se sostituire il file che c'e' gia'. L'utente l'ha gia' detto nella richiesta («se c'e' gia', sostituiscilo»), e il file e' quello che ha
    nominato lui: si risponde «Si'» senza un altro passaggio. Un'AI piccola qui premeva «No», o la domanda stessa (24/12/2026)."""
    if not era or not chiesto or not davanti or davanti == era["h"]:
        return False
    domanda = prima(davanti)
    # La cartella e' quella di adesso: la finestra di KDE, col percorso intero scritto nel nome, prima ci si sposta dentro e poi chiede.
    p = _il_file({**era, "nome": scritto or (domanda or {}).get("nome") or era["nome"], "cartella": (domanda or {}).get("cartella") or era["cartella"]})
    if not domanda or not domanda.get("domanda") or domanda["h"] != era["h"] or not p or not (_stesso_nome(p, chiesto) or any(_stesso_nome(q, chiesto) for q in _con_l_estensione(p))):
        return False
    if mac.altrove():
        return _suo().rispondi_si(davanti, p)
    u = ctypes.windll.user32
    pulsante = u.GetDlgItem(ctypes.c_void_p(davanti), _SI)
    if pulsante:
        u.PostMessageW(ctypes.c_void_p(davanti), 0x0111, _SI, ctypes.c_void_p(pulsante))   # WM_COMMAND
    else:
        u.PostMessageW(ctypes.c_void_p(davanti), 0x0466, _SI, ctypes.c_void_p(0))   # TDM_CLICK_BUTTON: le domande di oggi non hanno pulsanti veri
    fine = time.time() + 2.0
    while time.time() < fine:
        if not _si_vede(davanti):
            return True
        time.sleep(0.05)
    return False


_DEL_MESSAGGIO = {1, 2, 3, 4, 5, 6, 7, 8, 10, 11}   # OK, Annulla, Interrompi, Riprova, Ignora, Si', No, Chiudi, Riprova, Continua: in un messaggio di Windows ognuno di questi lo chiude


def nel_messaggio(davanti: int, nome: str) -> int:
    """Il pulsante con quel nome in un messaggio di Windows (scritte e i suoi pulsanti, nient'altro), se e' ancora li' e si puo' premere. 0 = no, o non e' un messaggio."""
    if mac.altrove():
        return _suo().nel_messaggio(davanti, nome)
    if os.name != "nt" or not davanti or elenchi_grandi._classe(davanti) != "#32770" or not _si_vede(davanti):
        return 0
    figlie = [(h, elenchi_grandi._classe(h)) for h in elenchi_grandi._figlie(davanti) if _si_vede(h)]
    if any(c not in ("Button", "Static") or c == "Button" and _numero(h) not in _DEL_MESSAGGIO for h, c in figlie):
        return 0
    pulito = lambda t: " ".join(str(t or "").replace("&", "").split()).casefold()
    suoi = [h for h, c in figlie if c == "Button" and pulito(nome) and pulito(_testo(h)) == pulito(nome)]
    return suoi[0] if len(suoi) == 1 and ctypes.windll.user32.IsWindowEnabled(ctypes.c_void_p(suoi[0])) else 0


def premi_nel_messaggio(davanti: int, nome: str) -> bool:
    """Un messaggio di Windows si chiude con qualunque suo pulsante: se dopo il clic e' ancora li', il clic non e' arrivato (su un PC lento succede, 24/12/2026). Si preme da
    dentro, e due volte non puo' succedere: la prima lo chiude. True = adesso non c'e' piu'."""
    if mac.altrove():
        return _suo().premi_nel_messaggio(davanti, nome)
    if not (h := nel_messaggio(davanti, nome)):
        return False
    ctypes.windll.user32.PostMessageW(ctypes.c_void_p(davanti), 0x0111, _numero(h) & 0xFFFF, ctypes.c_void_p(h))   # WM_COMMAND
    fine = time.time() + 2.0
    while time.time() < fine:
        if not _si_vede(davanti):
            return True
        time.sleep(0.05)
    return False


def ripremi(era: dict | None, davanti: int, scritto: str = "") -> bool:
    """Ha premuto «Salva» (o «Apri»), e la finestra e' ancora li' com'era: stesso nome, stessa cartella, nessun messaggio sopra, e il programma risponde. Il clic si e' perso (su un
    Windows lento il file non nasceva e Jack diceva «cambiato», 24/12/2026): si preme da dentro, una volta. Se fosse arrivato si sarebbe chiusa, o avrebbe detto perche' no."""
    if mac.altrove():
        return _ripremi_altrove(era, davanti, (scritto or (era or {}).get("nome") or "").strip())
    if os.name != "nt" or not era or era.get("domanda") or not davanti or davanti != era["h"]:
        return False
    from . import elementi
    u, voluto = ctypes.windll.user32, (scritto or era["nome"]).strip()
    if not voluto or not elementi._ascolta(davanti, 1.0) or not (ora := guarda(davanti)) or (ora["nome"].strip(), ora["cartella"]) != (voluto, era["cartella"]):
        return False
    pulsante = u.GetDlgItem(ctypes.c_void_p(davanti), 1)
    if not pulsante or not u.IsWindowEnabled(ctypes.c_void_p(davanti)) or not u.IsWindowEnabled(ctypes.c_void_p(pulsante)):
        return False
    u.PostMessageW(ctypes.c_void_p(davanti), 0x0111, 1, ctypes.c_void_p(pulsante))   # WM_COMMAND, il pulsante che conferma
    fine = time.time() + 3.0
    while time.time() < fine:
        if not _si_vede(davanti) or not u.IsWindowEnabled(ctypes.c_void_p(davanti)):   # chiusa, o c'e' sopra una domanda («esiste gia': sostituirlo?»)
            return True
        time.sleep(0.05)
    return False


def _ripremi_altrove(era: dict | None, davanti: int, voluto: str) -> bool | str:
    """True = il gesto si era perso, e il pulsante l'ho premuto da dentro. "tardi" = era solo lento, e adesso e' arrivato: prima di rifarlo si aspetta, se no su Linux, dove la finestra
    dei file ci mette anche mezzo secondo ad accettare un Invio, il file veniva salvato e subito dopo «sostituito» (25/12/2026)."""
    from . import mano

    def com_era() -> dict | None:
        d, dove = guarda(davanti), os.path.dirname(voluto)
        # Sul Mac nel campo resta solo il nome, e la cartella la dice il menu «Dove»: puo' essere quella di prima, o quella dove l'ha appena portata Jack.
        li = d and (d["cartella"] == era["cartella"] or bool(dove and d["cartella"]) and Path(d["cartella"]) == Path(dove))
        return d if li and not d["spento"] and d["nome"].strip() in (voluto, re.split(r"[\\/]", voluto)[-1]) else None
    if not era or era.get("domanda") or not voluto or davanti != era["h"]:
        return False
    fine, uguale = time.time() + _LENTO, None
    while time.time() < fine:
        if (mac.finestre() or [{}])[0].get("numero") != davanti:
            return "tardi"
        if mano.toccato() or not (uguale or (uguale := com_era())) and _suo().ancora_li(davanti):
            return False
        time.sleep(0.05)
    return bool((ora := com_era()) and _suo().ripremi(ora))


def dopo(era: dict | None, scritto: str = "", confermato: bool = False) -> str:
    """Se la finestra si e' chiusa: il file e' nato (o cambiato) adesso? «scritto» = il nome messo con quest'ultimo gesto. "" = non c'e' niente da dire."""
    if not era or _si_vede(era["h"]):
        return ""
    from . import file_pc
    p = _il_file({**era, "nome": scritto or era["nome"]})
    if not p or os.path.isdir(p):
        return ""
    inizio, fine = time.time(), time.time() + (ATTESA if confermato or era.get("domanda") else 0.4)
    while True:
        nati = [(q, com_e[1]) for q in (p, *_con_l_estensione(p)) if (com_e := _quando(q)) and com_e[0] >= era["quando"] - 2]
        if pieno := next((n for n in nati if n[1]), None):
            return f"\n(SALVATO: «{pieno[0].name}» c'e', in {file_pc.bella(pieno[0].parent)}, {file_pc._peso(pieno[1])}. Controllato sul disco.)"
        if nati and time.time() >= inizio + 1.5:   # prima lo creano e poi lo riempiono: se resta a zero quello che c'era da salvare non c'e' (25/12/2026)
            return (f"\n(ATTENZIONE: «{nati[0][0].name}» c'e', in {file_pc.bella(nati[0][0].parent)}, ma e' VUOTO, 0 byte. Se doveva esserci del testo guarda la finestra: se manca riscrivilo, poi salva "
                    "di nuovo e controlla.)")
        if not nati and time.time() >= fine:
            break
        time.sleep(0.15)
    if not confermato:   # si e' annullato, o la finestra l'ha chiusa qualcos'altro
        return ""
    if not _si_puo_guardare(p.parent):
        return (f"\n(La finestra si e' chiusa, ma in {file_pc.bella(p.parent)} questo computer non mi lascia guardare: non so se «{p.name}» c'e'. Dillo cosi', e chiedi all'utente di controllare; per vederlo "
                "da solo serve il permesso «File e cartelle», nelle impostazioni della privacy del computer.)")
    if nato := _nato_adesso(era, p):
        return (f"\n(ATTENZIONE: il programma ha salvato «{nato.name}» in {file_pc.bella(nato.parent)}, non «{p.name}» in {file_pc.bella(p.parent)}. Rimettilo a posto con "
                "pc_file_cambia («sposta», «rinomina»), e controlla.)")
    if com_e := _quando(p):
        return (f"\n(ATTENZIONE: la finestra si e' chiusa, ma «{p.name}» in {file_pc.bella(p.parent)} e' ancora quello di prima ({time.strftime('%d/%m/%Y %H:%M', time.localtime(com_e[0]))}): non risulta "
                "salvato adesso. Aspetta un momento, controlla con pc_file_leggi e non dirlo fatto se non e' cambiato.)")
    return (f"\n(ATTENZIONE: la finestra si e' chiusa, ma «{p.name}» in {file_pc.bella(p.parent)} non c'e' ancora. Prima di dire che e' salvato aspetta un momento e controlla con pc_file_leggi.)")


def _si_puo_guardare(cartella: Path) -> bool:
    """Sul Mac l'utente puo' non aver aperto a Jack la Scrivania o i Documenti: li' un file appena salvato c'e', e a Jack sembrerebbe di no."""
    try:
        with os.scandir(cartella):
            return True
    except PermissionError:
        return False
    except OSError:
        return True


def _nato_adesso(era: dict, p: Path) -> Path | None:
    """Non c'e' dove doveva: il file nato in questo momento, se ce n'e' uno solo, in quella cartella o nelle solite (piu' d'uno: quello nella cartella che mostrava la finestra)."""
    from . import file_pc
    posti = dict.fromkeys(str(x) for x in (era.get("cartella"), p.parent, *(file_pc.cartelle().get(k) for k in ("desktop", "documenti", "download"))) if x)
    nati = []
    for posto in posti:
        try:
            nati += [Path(x.path) for x in os.scandir(posto) if x.is_file() and not re.search(r"(?i)^[~.]|\.(?:tmp|crdownload|part|lnk|ini)$", x.name)
                     and (_quando(Path(x.path)) or (0, 0))[0] >= era["quando"] - 0.05]
        except OSError:
            continue
    nella_sua = [x for x in nati if era.get("cartella") and x.parent == Path(era["cartella"])]
    return nati[0] if len(nati) == 1 else nella_sua[0] if len(nella_sua) == 1 else None


def _con_l_estensione(p: Path) -> list[Path]:
    """«fatture» senza «.csv»: l'estensione l'aggiunge il programma."""
    try:
        return [Path(x.path) for x in os.scandir(p.parent) if x.is_file() and x.name.rsplit(".", 1)[0] == p.name][:5]
    except OSError:
        return []
