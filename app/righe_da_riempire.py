"""La tabella vuota di un modello: «Descrizione | Quantità | Prezzo | Importo», e sotto sei righe bianche (1/1/2027).

Provando Jack con un'AI vera: il preventivo per le tende aveva il nome, il totale e lo sconto giusti, e in mezzo la tabella era rimasta bianca. I posti da riempire erano le righe di trattini: una casella vuota non
la vedeva nessuno. Le voci le scriveva in chat, e nel documento da consegnare non c'erano.
- trova():   le tabelle con una riga di titoli e almeno due righe bianche sotto;
- pulite():  le righe date dal programma, messe in fila con le colonne;
- metti():   le scrive nelle righe bianche, con l'aspetto che hanno; se non bastano ne aggiunge, quelle che avanzano restano bianche.
Usa i pezzi di nel_documento. Sta sul server, insieme a da_modello."""
from __future__ import annotations

import io
import re
import zipfile

from . import cambia_parole, nel_documento
from .quale_riga import liscio

Errore = cambia_parole.Errore
QUANTE = 200   # righe in un documento
_PEZZO = {"word": "word/document.xml", "libre": "content.xml"}


def _blocchi(z: zipfile.ZipFile, famiglia: str) -> tuple[str, str, list]:
    x, come = cambia_parole._leggi_xml(z.read(_PEZZO[famiglia]))
    if famiglia == "libre":
        return x, come, nel_documento._blocchi_libre(x)
    return x, come, nel_documento._blocchi_word(x, cambia_parole._leggi_xml(z.read("word/styles.xml"))[0] if "word/styles.xml" in z.namelist() else "")


def _nelle(blocchi: list) -> list[dict]:
    """[{"colonne", "vuote": le righe bianche}], nell'ordine in cui stanno nel documento."""
    fuori, quali = [], sorted({b.tabella for b in blocchi if b.che == "riga"})
    for n in quali:
        sue = [b for b in blocchi if b.che == "riga" and b.tabella == n]
        testa = next((i for i, b in enumerate(sue) if len(b.caselle) > 1 and sum(bool(c.strip()) for c in b.caselle) >= max(2, len(b.caselle) - 1)), None)
        if testa is None:
            continue
        colonne = [" ".join(c.split())[:60] for c in sue[testa].caselle]
        vuote = []
        for b in sue[testa + 1:]:
            numerata = re.fullmatch(r"\s*\d{1,3}[.)]?\s*", b.caselle[0]) if b.caselle else None
            if len(b.caselle) == len(colonne) and not any(c.strip() for c in b.caselle[1 if numerata else 0:]):
                vuote.append(b)
            elif vuote:   # «Totale», e quello che viene dopo
                break
        if len(vuote) > 1 and len(set(map(str.lower, filter(None, colonne)))) == len([c for c in colonne if c]):
            fuori.append({"colonne": [c or f"colonna {i}" for i, c in enumerate(colonne, 1)], "vuote": vuote})
    return fuori[:3]


def trova(dati: bytes, famiglia: str) -> list[dict]:
    """[{"nome": «righe» (o «righe 1», «righe 2»), "colonne", "vuote": quante}]. [] = nessuna, o non si legge."""
    if famiglia not in _PEZZO:
        return []
    try:
        tt = _nelle(cambia_parole._apri_documento(dati, lambda z: _blocchi(z, famiglia))[2])
    except (Errore, KeyError, ValueError):
        return []
    return [{"nome": "righe" if len(tt) == 1 else f"righe {i}", "colonne": t["colonne"], "vuote": len(t["vuote"]), "numerate": bool(t["vuote"][0].caselle[0].strip())} for i, t in enumerate(tt, 1)]


def spiega(tt: list[dict]) -> str:
    """Per chi scrive il programma."""
    return "".join(f"\nNel modello c'e' una tabella da riempire, {t['nome']!r}: colonne {', '.join(map(repr, t['colonne']))}, {t['vuote']} righe bianche (se ne servono di piu' si aggiungono)." for t in tt)


def chiede(tt: list[dict]) -> str:
    t = tt[0]
    return (f"{{\"file\": …, {t['nome']!r}: [{{{', '.join(f'{c!r}: …' for c in t['colonne'])}}}, …]}}: una riga per ogni voce che l'utente ha chiesto (o che nei dati e' di quel documento), con tutte le colonne. Quantita', prezzo e importo "
            "sono numeri calcolati dal programma; se una voce si conta per piu' pezzi («a telo», «a finestra») la quantita' e' quanti sono in tutto. Le voci del listino che non ha chiesto non ci vanno. None se quella tabella si riempie a mano")


def pulite(valore, t: dict, detto) -> list[list[str]] | None:
    """Le righe come testi, in fila con le colonne. None = resta bianca. «detto»: (valore, colonna) → testo. ValueError = non va, col perche'."""
    if valore is None:
        return None
    if not isinstance(valore, (list, tuple)) or not all(isinstance(r, (dict, list, tuple)) for r in valore):
        raise ValueError(f"{t['nome']!r} dev'essere una lista di dizionari, uno per riga, con le colonne {', '.join(map(repr, t['colonne']))}")
    if len(valore) > QUANTE:
        raise ValueError(f"{t['nome']!r} ha {len(valore)} righe: al massimo {QUANTE}")
    fuori, come = [], {liscio(c): i for i, c in enumerate(t["colonne"])}
    for r in valore:
        if isinstance(r, dict):
            riga = [None] * len(t["colonne"])
            for k, v in r.items():
                if (i := come.get(liscio(str(k)))) is None:
                    raise ValueError(f"in {t['nome']!r} la colonna {str(k)[:40]!r} non c'e'. Le colonne sono: {', '.join(map(repr, t['colonne']))}")
                riga[i] = v
        else:
            if len(r) != len(t["colonne"]):
                raise ValueError(f"in {t['nome']!r} una riga ha {len(r)} valori e le colonne sono {len(t['colonne'])}")
            riga = list(r)
        testi = ["" if v is None else " ".join(detto(v, t["colonne"][i]).split()) for i, v in enumerate(riga)]
        if any(testi):
            fuori.append(testi)
    return fuori


def _al_suo_numero(righe: list[list[str]], caselle: list[str]) -> list[list[str] | None] | None:
    """Un foglio presenze coi giorni gia' stampati (1, 2, 3…): chi ha lavorato il 2 e il 5 va nella riga del 2 e in quella del 5, non nelle prime due (1/1/2027). None = si riempie dall'alto, come sempre."""
    numero = lambda t: m[0].lstrip("0") if (m := re.search(r"\d{1,3}", str(t or ""))) else ""  # noqa: E731
    posti, suoi = [numero(c) for c in caselle], [numero(r[0]) for r in righe]
    if not all(posti) or len(set(posti)) != len(posti) or not all(suoi) or len(set(suoi)) != len(suoi) or not set(suoi) <= set(posti):
        return None
    fuori: list[list[str] | None] = [None] * len(caselle)
    for r, n in zip(righe, suoi):
        k = posti.index(n)
        fuori[k] = [caselle[k].strip(), *r[1:]]
    return fuori


def metti(dati: bytes, famiglia: str, tutte: dict[str, list[list[str]]], intero: bytes | None = None) -> bytes:
    """Il documento con quelle righe nelle sue tabelle. «intero»: «dati» ha dentro solo le parti cambiate, le altre stanno li'."""
    if not any(tutte.values()):
        return dati
    pezzo, componi = _PEZZO[famiglia], nel_documento._riga_libre if famiglia == "libre" else nel_documento._riga_word

    def fai(z):
        c_e = pezzo in z.namelist()
        if c_e and (famiglia == "libre" or "word/styles.xml" in z.namelist()) or intero is None:
            x, come, blocchi = _blocchi(z, famiglia)
        else:
            with zipfile.ZipFile(io.BytesIO(intero)) as tutto:
                x, come = cambia_parole._leggi_xml((z if c_e else tutto).read(pezzo))
                blocchi = nel_documento._blocchi_libre(x) if famiglia == "libre" else nel_documento._blocchi_word(x, cambia_parole._leggi_xml(tutto.read("word/styles.xml"))[0] if "word/styles.xml" in tutto.namelist() else "")
        tt = _nelle(blocchi)
        for n, t in sorted(enumerate(tt, 1), reverse=True):
            righe = tutte.get("righe" if len(tt) == 1 else f"righe {n}") or []
            pezzi = []
            if righe and (al_posto := _al_suo_numero(righe, [b.caselle[0] for b in t["vuote"]])):
                for k in range(len(al_posto) - 1, -1, -1):
                    if al_posto[k]:
                        b = t["vuote"][k]
                        x = x[:b.da] + componi(x[b.da:b.a], al_posto[k]) + x[b.a:]
                continue
            for k, r in enumerate(righe):
                b = t["vuote"][min(k, len(t["vuote"]) - 1)]
                if not r[0] and b.caselle[0].strip():   # «1.», «2.»: il numero c'e' gia'
                    r = [b.caselle[0].strip() if k < len(t["vuote"]) else re.sub(r"\d+", str(k + 1), b.caselle[0].strip()), *r[1:]]
                pezzi.append(componi(x[b.da:b.a], r))
            for k in range(min(len(righe), len(t["vuote"])) - 1, -1, -1):   # dal fondo, che i posti di sopra non si spostano
                b = t["vuote"][k]
                di_piu = "".join(pezzi[len(t["vuote"]):]) if k == len(t["vuote"]) - 1 else ""
                x = x[:b.da] + pezzi[k] + di_piu + x[b.a:]
        fuori = io.BytesIO()
        with zipfile.ZipFile(fuori, "w") as w:
            for v in z.infolist():
                w.writestr(v, x.encode(come) if v.filename == pezzo else z.read(v), compress_type=v.compress_type)
            if not c_e:
                w.writestr(pezzo, x.encode(come), compress_type=zipfile.ZIP_DEFLATED)
        return fuori.getvalue()
    return cambia_parole._apri_documento(dati, fai)
