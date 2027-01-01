"""Due cartelle messe a confronto, e i file copiati ognuno nella sua sottocartella (1/1/2027). Gira sul PC, da file_pc.

«Guarda che cosa c'e' nella chiavetta che nella cartella Lavoro non ho, e copiamelo al suo posto, nella stessa sottocartella; quelli diversi non sovrascriverli, dimmi solo quali sono». Con un'AI vera: ha letto le
cartelle una per volta, ha copiato tutto nella cartella principale, ha risposto «nelle stesse sottocartelle» e «non ci sono file diversi», e non era vero niente.
- confronta(): che cosa manca, che cosa e' diverso, che cosa e' uguale, che cosa c'e' ma sta in un altro posto. Lo dice il contenuto dei file, non il nome. Non tocca niente.
- al_suo_posto(): «copia» e «sposta» con «stesse_cartelle». Quello che c'e' gia' non si sovrascrive e non diventa «nome (2)»: se e' uguale non serve, se e' diverso lo si dice. Chi sposta una cartella intera non ne lascia una vuota.
Niente collegamenti seguiti, e niente scaricato da OneDrive per guardarci dentro."""
from __future__ import annotations

import json
import os
import sys
import time
import unicodedata
from pathlib import Path

from . import doppioni, file_pc, mani_file

TEMPO_GIRO = 15.0        # secondi per vedere che cosa c'e' in una cartella e in quelle dentro
TEMPO_CONFRONTO = 45.0   # per leggere quelli che pesano uguale
MASSIMO = 50_000
MOSTRATI = 60            # righe di un elenco

Errore = file_pc.Errore


def _chiave(rel: str) -> str:
    """Lo stesso nome scritto in un altro modo: le maiuscole su Windows e sul Mac, gli accenti salvati da un Mac su una chiavetta."""
    rel = unicodedata.normalize("NFC", rel)
    return rel if os.name != "nt" and sys.platform != "darwin" else rel.lower()


class Dentro:
    """Una cartella e quelle dentro: file = {nome per confrontare: (percorso da li', percorso vero, stat)}."""

    def __init__(self, base: Path, fuori: Path | None = None) -> None:
        self.base, self.file, self.cartelle, self.lasciate, self.collegamenti, self.chiuse, self.intero = base, {}, {}, [], 0, [], True
        fine, da_vedere = time.monotonic() + TEMPO_GIRO, [base]
        while da_vedere:
            qui = da_vedere.pop()
            if time.monotonic() > fine or len(self.file) > MASSIMO:
                self.intero = False
                return
            try:
                voci = sorted(os.scandir(qui), key=lambda x: x.name.lower())
            except OSError:
                self.chiuse.append(self._da_li(qui))
                continue
            for x in voci:
                p = Path(x.path)
                try:
                    if file_pc._nascosto(p) or fuori is not None and p == fuori:
                        continue
                    if mani_file.collegamento(p):
                        self.collegamenti += 1
                    elif not x.is_dir(follow_symlinks=False):
                        rel = self._da_li(p)
                        self.file[_chiave(rel)] = (rel, p, x.stat(follow_symlinks=False))
                    elif doppioni._DEI_PROGRAMMI.fullmatch(x.name):
                        self.lasciate.append(self._da_li(p))
                    else:
                        self.cartelle[_chiave(self._da_li(p))] = self._da_li(p)
                        da_vedere.append(p)
                except OSError:
                    self.chiuse.append(self._da_li(p))

    def _da_li(self, p: Path) -> str:
        return p.relative_to(self.base).as_posix()


def _lontano(st) -> bool:
    return bool(getattr(st, "st_file_attributes", 0) & doppioni._LONTANO)


def stesso(p: Path, q: Path, fine: float) -> str:
    """"uguale", "diverso", "forse" (stesso peso, stesso inizio e stessa fine, ma il tempo non e' bastato a leggerli tutti), "boh" (sta solo su OneDrive, o non si lascia leggere)."""
    try:
        sp, sq = os.stat(p), os.stat(q)
    except OSError:
        return "boh"
    if sp.st_size != sq.st_size:
        return "diverso"
    if not sp.st_size:
        return "uguale"
    if _lontano(sp) or _lontano(sq):
        return "boh"
    meta = [doppioni._impronta(x, False, fine) for x in (p, q)]
    if None in meta:
        return "boh"
    if meta[0] != meta[1]:
        return "diverso"
    if sp.st_size <= 131072:   # letto gia' tutto
        return "uguale"
    tutto = [doppioni._impronta(x, True, fine) if time.monotonic() < fine else None for x in (p, q)]
    return "forse" if None in tutto else "uguale" if tutto[0] == tutto[1] else "diverso"


def _com_e(st) -> str:
    return f"{file_pc._peso(st.st_size)} del {file_pc._data(st.st_mtime)}"


def _quale_nuovo(st_a, st_b, a: str, b: str) -> str:
    """Una chiavetta segna l'ora di due secondi in due secondi."""
    return "hanno la stessa data" if abs(st_a.st_mtime - st_b.st_mtime) <= 2 else f"il piu' recente e' quello in {a if st_a.st_mtime > st_b.st_mtime else b}"


def _righe(voci: list[str]) -> str:
    return "\n".join(f"- {v}" for v in voci[:MOSTRATI]) + (f"\n- … e altri {len(voci) - MOSTRATI}" if len(voci) > MOSTRATI else "")


def _le_due(a: dict) -> tuple[Path, Path]:
    """Le due cartelle: «cartella» e «con», o tutte e due in «file»."""
    detti = [x for x in (a.get("cartella"), a.get("con") or a.get("in")) if str(x or "").strip()]
    if len(detti) < 2:
        detti += [x for x in file_pc._elenco_di(a.get("file")) if x not in detti]
    if len(detti) != 2:
        raise Errore("Per confrontare servono due cartelle: «cartella» = quella da guardare, «con» = l'altra. Per esempio {\"azione\": \"confronta\", \"cartella\": \"…\", \"con\": \"…\"}.")
    prima, seconda = (file_pc.cartella(x) for x in detti)
    if prima == seconda:
        raise Errore(f"«{detti[0]}» e «{detti[1]}» sono la stessa cartella ({file_pc.bella(prima)}): di' quali sono le due da confrontare.")
    return prima, seconda


def confronta(a: dict) -> dict:
    """Che cosa c'e' in una cartella e non nell'altra, sottocartelle comprese. Non tocca niente."""
    prima, seconda = _le_due(a)
    A, B = Dentro(prima, seconda if prima in seconda.parents else None), Dentro(seconda, prima if seconda in prima.parents else None)
    da, di = file_pc.bella(prima), file_pc.bella(seconda)
    fine = time.monotonic() + TEMPO_CONFRONTO
    uguali, forse, diversi, non_so = [], [], [], []
    for k in sorted(A.file.keys() & B.file.keys()):
        (rel, p, sp), (_r, q, sq) = A.file[k], B.file[k]
        com_e = stesso(p, q, fine)
        if com_e == "diverso":
            diversi.append(f"{rel} — in {da}: {_com_e(sp)}; in {di}: {_com_e(sq)}; {_quale_nuovo(sp, sq, da, di)}")
        else:
            {"uguale": uguali, "forse": forse, "boh": non_so}[com_e].append(rel)
    solo_b = {k for k in B.file if k not in A.file}
    accoppiati = {_chiave(r) for r in (*uguali, *forse)}   # il modulo di Rossi ha gia' il suo compagno: non dice che c'e' anche quello di Verdi, che e' identico
    per_peso: dict[int, list[str]] = {}
    for k in sorted(B.file.keys() - accoppiati, key=lambda k: (k not in solo_b, k)):   # prima quelli che di la' non hanno un file al loro posto
        per_peso.setdefault(B.file[k][2].st_size, []).append(k)
    mancano, altrove, lasciati = [], [], set()
    for k in sorted(k for k in A.file if k not in B.file):
        rel, p, st = A.file[k]
        gemello = next((g for g in per_peso.get(st.st_size, ())[:40] if st.st_size and stesso(p, B.file[g][1], fine) in ("uguale", "forse")), None)
        if gemello is None:
            mancano.append((rel, f"{rel} — {_com_e(st)}"))
        else:
            altrove.append(f"{rel} → in {di} e' {B.file[gemello][0]}")
            lasciati.add(gemello)
    solo_b -= lasciati
    vuote = [v for k, v in A.cartelle.items() if k not in B.cartelle and not any(f.startswith(k + "/") for f in A.file)]
    parti = [f"Confrontate, sottocartelle comprese, guardando che cosa c'e' dentro ai file: {da} ({len(A.file)} file) e {di} ({len(B.file)} file). Non ho toccato niente."]
    parti.append(f"MANCANO in {di} (ci sono solo in {da}): {len(mancano)}" + (":\n" + _righe([v for _r, v in mancano]) if mancano else "."))
    parti.append(f"DIVERSI (stesso nome e stesso posto, ma dentro non sono uguali): {len(diversi)}" + (":\n" + _righe(diversi) if diversi else "."))
    if altrove:
        parti.append(f"CI SONO GIA', ma con un altro nome o in un'altra sottocartella: {len(altrove)}:\n" + _righe(altrove))
    parti.append(f"UGUALI: {len(uguali)}" + (f" ({', '.join(uguali[:12])}{'…' if len(uguali) > 12 else ''})." if uguali else "."))
    if forse:
        parti.append(f"Quasi di certo uguali (stesso peso, stesso inizio e stessa fine: sono grandi, e non li ho letti tutti): {len(forse)}:\n" + _righe(forse))
    if non_so:
        parti.append(f"Se sono uguali NON LO SO (stanno solo su OneDrive e andrebbero scaricati, o non si lasciano leggere): {len(non_so)}:\n" + _righe(non_so))
    parti.append(f"Solo in {di}: {len(solo_b)}" + (":\n" + _righe(sorted(B.file[k][0] for k in solo_b)) if solo_b else "."))
    if vuote:
        parti.append(f"Cartelle vuote che in {di} non ci sono: {file_pc._elenco(vuote)}.")
    for quale, d in ((da, A), (di, B)):
        if not d.intero:
            parti.append(f"ATTENZIONE: {quale} e' molto grande e non l'ho guardata tutta: qualcosa puo' essere sfuggito. Dillo, o confronta una sottocartella per volta.")
        if d.lasciate or d.chiuse or d.collegamenti:
            parti.append(f"In {quale} non ho guardato: " + "; ".join(x for x in (f"cartelle di programmi {file_pc._elenco(d.lasciate, 4)}" if d.lasciate else "", f"{file_pc._elenco(d.chiuse, 4)}, che non si apre" if d.chiuse else "",
                                                                                     f"{file_pc._quanti(d.collegamenti, 'collegamento', 'collegamenti')}" if d.collegamenti else "") if x) + ".")
    if mancano:
        chiama = {"azione": "copia", "cartella": da, "file": [r for r, _v in mancano] if len(mancano) <= (200 if altrove else 25) else ["*"], "in": di, "stesse_cartelle": True}
        parti.append("Se l'utente vuole anche copiare quelli che mancano, ognuno nella sua sottocartella, basta UNA chiamata: pc_file_cambia con " + json.dumps(chiama, ensure_ascii=False)
                     + (" (quelli che ci sono gia' non li tocca)." if chiama["file"] == ["*"] else "."))
    if diversi:
        parti.append("I DIVERSI vanno detti all'utente uno per uno, col nome: non si copiano e non si sovrascrivono, se non lo chiede.")
    return {"testo": "\n".join(parti), "quanti": 0, "mancano": [r for r, _v in mancano], "diversi": [d.split(" — ")[0] for d in diversi], "da": da, "di": di}


def _da_mettere(a: dict, copia: bool) -> tuple[Path, list[Path], list[str]]:
    """(da quale cartella partono, i file, quelli che non si trovano). Una cartella detta vale per tutto quello che c'e' dentro."""
    detta, detti = str(a.get("cartella") or "").strip(), file_pc._elenco_di(a.get("file"))
    if not detta and not detti:
        raise Errore("Di' da quale cartella partono: «cartella».")
    base = file_pc.cartella(detta) if detta else None
    if base is not None and (not detti or detti == ["*"]) and not a.get("come_prova"):
        dentro = Dentro(base)
        if not dentro.intero:
            raise Errore(f"{file_pc.bella(base)} e' troppo grande per farla tutta in una volta: una sottocartella per volta.")
        quali, mancano = [p for _r, p, _s in dentro.file.values()], []
    else:
        quali, mancano = file_pc._quali_ci_sono(a, cambiare=not copia)
        quali = [f for p in quali for f in ([x for _r, x, _s in Dentro(p).file.values()] if p.is_dir() and not mani_file.collegamento(p) else [p])]
    if base is None:
        su = {p.parent for p in quali}
        if len(su) < 2:
            raise Errore("Con «stesse_cartelle» di' anche da quale cartella partono, in «cartella»: la sottocartella si conta da li'.")
        try:
            base = Path(os.path.commonpath(su))
        except ValueError as exc:   # due dischi diversi
            raise Errore("Partono da dischi diversi: una cartella per volta, detta in «cartella».") from exc
    if fuori := [p for p in quali if base not in p.parents]:
        raise Errore(f"{file_pc._elenco([file_pc.bella(p) for p in fuori], 5)} non sta{'nno' if len(fuori) > 1 else ''} in {file_pc.bella(base)}: in «cartella» va quella che li contiene tutti.")
    return base, list(dict.fromkeys(quali)), mancano


def _verso(base: Path, quali: list[Path], dove: Path) -> dict[Path, Path]:
    """Dove va ognuno. «in» che finisce gia' con la sottocartella («Lavoro/Clienti», e i file stanno in Clienti e in Clienti/Rossi) non diventa «Lavoro/Clienti/Clienti»."""
    comune: list[str] = []   # il pezzo di strada che fanno tutti
    for pezzi in zip(*({p.parent.relative_to(base).parts for p in quali})):
        if len({_chiave(x) for x in pezzi}) > 1:
            break
        comune.append(_chiave(pezzi[0]))
    fine = [_chiave(x) for x in dove.parts]
    ce_l_ha = next((n for n in range(len(comune), 0, -1) if fine[-n:] == comune[:n]), 0)
    if ce_l_ha and dove.joinpath(next(iter(quali)).relative_to(base).parts[0]).is_dir():   # «Lavoro/Lavoro» c'e' davvero: e' quella
        ce_l_ha = 0
    return {p: dove.joinpath(*p.relative_to(base).parts[ce_l_ha:]) for p in quali}


def _intere(a: dict, base: Path) -> list[Path]:
    """Le cartelle che ha chiesto di spostare intere, guardate prima di toccarle. Un file detto per nome non svuota la cartella dell'utente, nemmeno se era l'ultimo."""
    detti = file_pc._elenco_di(a.get("file"))
    if not detti or detti == ["*"]:   # tutto quello che c'e' dentro: lei resta
        return [x for x in base.iterdir() if x.is_dir() and not mani_file.collegamento(x)]
    try:
        return [p for p in file_pc._quali({**a, "come_prova": ""}, True) if p.is_dir() and not mani_file.collegamento(p)]
    except (Errore, OSError):
        return []


def _svuotate(spostati: list[Path], intere: list[Path]) -> list[Path]:
    """Via le cartelle rimaste vuote perche' i loro file se ne sono andati. Mai una che era gia' vuota, una dov'e' rimasto qualcosa (anche nascosto), una delle principali. «Annulla» le rifa' coi file."""
    vuote = set()
    for d in {d for p in spostati for d in p.parents if any(d == i or i in d.parents for i in intere)}:
        try:
            vuote.add(file_pc._si_puo(d, cambiare=True))
        except (Errore, OSError):
            continue
    file_pc._togli_vuote(vuote)
    return sorted(d for d in vuote if not os.path.lexists(d))


def _veri_nomi(dove: Path, q: Path, viste: dict) -> Path:
    """«clienti», e la' c'e' «Clienti»: e' quella (anche su Linux, e con l'accento scritto come sul Mac)."""
    qui = dove
    for pezzo in q.relative_to(dove).parts:
        if qui not in viste:
            try:
                viste[qui] = {unicodedata.normalize("NFC", x).lower(): x for x in sorted(os.listdir(qui), reverse=True)}
            except OSError:
                viste[qui] = {}
        qui = qui / pezzo if os.path.lexists(qui / pezzo) else qui / viste[qui].get(unicodedata.normalize("NFC", pezzo).lower(), pezzo)
    return qui


def al_suo_posto(a: dict, copia: bool) -> dict:
    """«copia» e «sposta» con «stesse_cartelle»: true. Un solo «annulla» rimette tutto com'era."""
    if not str(a.get("in") or "").strip():
        raise Errore("Manca «in»: la cartella dove metterli, quella principale (la sottocartella di ognuno la trovo io).")
    base, quali, mancano = _da_mettere(a, copia)
    dove = file_pc.cartella(a["in"], creare=True, vicino=base)
    if dove == base:
        raise Errore(f"Sono gia' in {file_pc.bella(dove)}: «in» e' la stessa cartella da cui partono.")
    quali = [p for p in quali if dove not in p.parents]
    viste: dict = {}
    mete, no = {p: _veri_nomi(dove, q, viste) for p, q in _verso(base, quali, dove).items()}, list(mancano)
    fine, da_fare, uguali, diversi, presi = time.monotonic() + TEMPO_CONFRONTO, [], [], [], set()
    for p, q in mete.items():
        rel = p.relative_to(base).as_posix()
        try:
            file_pc._si_puo(q)
            file_pc._si_puo(p, cambiare=not copia)
        except Errore as exc:
            no.append(str(exc))
            continue
        if os.path.lexists(q) or str(q) in presi:
            (uguali if stesso(p, q, fine) in ("uguale", "forse") else diversi).append(rel)
        else:
            presi.add(str(q))
            da_fare.append(p)
    fatto, di, da = "copiati" if copia else "spostati", file_pc.bella(dove), file_pc.bella(base)
    note = []
    if diversi:
        note.append(f"NON {fatto} {len(diversi)}, perche' li' c'e' gia' un file con lo stesso nome e dentro NON e' uguale. Non ho toccato ne' l'uno ne' l'altro; all'utente dilli uno per uno:\n" + _righe(diversi))
    if uguali:
        note.append(f"Gia' li', identici ({len(uguali)}), lasciati stare: {file_pc._elenco(uguali, 20)}.")
    if not da_fare:
        testa = f"Niente di {'copiato' if copia else 'spostato'}: quello che c'e' in {da} c'e' gia' tutto in {di}." if not diversi and not no and quali else f"Niente di {'copiato' if copia else 'spostato'}."
        return {"testo": "\n".join([testa, *note, *(["NON riusciti: " + " ".join(no[:8])] if no else [])]), "quanti": 0, "gia": not diversi and not no and bool(quali), "file": [], "in": di, "no": len(no), "diversi": diversi}
    if a.get("prova"):
        return {**file_pc._anteprima("Copiare" if copia else "Spostare", da_fare, dove, not dove.is_dir(), "ognuno nella sua sottocartella: " + ", ".join(f"«{mete[p].relative_to(dove).as_posix()}»" for p in da_fare[:20])
                                     + (f" e altri {len(da_fare) - 20}" if len(da_fare) > 20 else ""), mancano=no)}
    nuove, fatti, da_sapere, intere = [], [], [], [] if copia else _intere(a, base)
    for p in da_fare:
        q = mete[p]
        try:
            nuove += file_pc._crea(q.parent)
            if copia:
                vero, mancati = mani_file.copia(p, q)
                no += [file_pc._spiega(m, Path(str(m.filename or p))) for m in mancati[:3]]
            else:
                vero, altro = mani_file.sposta(p, q)
                da_sapere += [f"«{p.name}»: {altro}"] if altro else []
            fatti.append((p, vero))
        except OSError as exc:
            no.append(file_pc._spiega(exc, p))
    veri = [(p, q) for p, q in fatti if os.path.lexists(q) and (copia or da_sapere or not os.path.lexists(p))]
    if not veri:
        file_pc._togli_vuote(nuove)
        return {"testo": "\n".join(["Niente di fatto.", *note, "NON riusciti: " + " ".join(no[:8])]), "quanti": 0, "file": [], "in": di, "no": len(no)}
    file_pc._segna({"che": "copia" if copia else "sposta", "coppie": [(str(p), str(q)) for p, q in veri], "nuove": [str(x) for x in nuove], "detto": f"{len(veri)} file {fatto} in {di}, ognuno nella sua sottocartella"})
    if tolte := _svuotate([p for p, _q in veri], intere):
        note.append(f"Tolte da {da} le cartelle rimaste vuote: {file_pc._elenco([d.relative_to(base).as_posix() if d != base else d.name for d in tolte if d.parent not in tolte])}.")
    if restate := [d for d in intere if d.is_dir() and any(d in p.parents for p, _q in veri)]:
        note.append(f"Da dove partivano {'restano' if len(restate) > 1 else 'resta'} {file_pc._elenco([file_pc.bella(d) for d in restate])}: dentro c'e' ancora qualcosa che non ho spostato (un file detto qui sopra, uno nascosto, una cartella che era gia' vuota).")
    per_posto: dict[Path, list[str]] = {}
    for _p, q in veri:
        per_posto.setdefault(q.parent, []).append(q.name)
    create = set(nuove)
    righe = [f"in {file_pc.bella(d)}{' (cartella creata adesso)' if d in create else ''}: {file_pc._elenco(nomi, 40)}" for d, nomi in per_posto.items()]
    testo = [f"{fatto.capitalize()} in {di}, ognuno nella sua sottocartella: {len(veri)}, controllato che ci siano. Adesso stanno:\n{_righe(righe)}", *note]
    if da_sapere:
        testo.append("Da sapere: " + "; ".join(da_sapere[:6]) + ".")
    if no:
        testo.append(f"NON riusciti {len(no)}: " + " ".join(no[:8]))
    return {"testo": "\n".join(testo) + "\nPer tornare com'era: azione «annulla».", "quanti": len(veri), "in": di, "file": [q.relative_to(dove).as_posix() for _p, q in veri], "erano": [p.name for p, _q in veri], "no": len(no), "stesse_cartelle": True, "diversi": diversi}
