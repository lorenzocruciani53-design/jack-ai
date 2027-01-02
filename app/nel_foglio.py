"""Dentro a un foglio Excel che c'e' gia', lato PC (25/12/2026).

Le righe, i prezzi e i conti li cambia foglio.py. Qui c'e' quello che hanno in comune tutte le azioni sui file dell'utente: quale file, che cosa cambierebbe (per la domanda), il file di
prima tenuto da parte per «annulla», la rilettura, e le parole con cui si racconta com'e' andata. Le usa file_pc, con azione «foglio»."""
from __future__ import annotations

import errno
import hashlib

SUOI = ("che", "foglio", "righe", "quale", "tranne", "colonna", "valore", "casella", "tutte", "nome_colonna", "valori", "al_contrario", "solo_vuote", "rifai", "anche_doppie", "chi_c_e", "in_fila",
        "uguale_a", "resta", "vuote", "tipo", "nomi", "titolo", "cella", "accanto_a", "dove", "colore")   # questi per il grafico (grafico_nel_foglio.py); «dove»: la scritta in cima o in fondo (scritta_nel_foglio.py)
MASSIMO = 40 * 1024 ** 2   # un foglio cosi' grande si apre col suo programma
_FATTO = {"aggiungi": ("Aggiunta", "Aggiunte"), "scrivi": ("Cambiata", "Cambiate"), "compila": ("Riempita", "Riempite"), "togli": ("Tolta", "Tolte")}
_FAREI = {"aggiungi": "Aggiungere righe", "scrivi": "Cambiare le caselle", "compila": "Riempire le caselle", "togli": "Togliere righe", "colonna": "Aggiungere una colonna", "ordina": "Mettere in ordine", "foglio": "Aggiungere un foglio nuovo", "grafico": "Aggiungere un grafico", "scritta": "Aggiungere una scritta", "colora": "Colorare"}


def _non_e_excel(p) -> str:
    tipo = p.suffix.lower()
    if tipo in (".csv", ".tsv", ".txt"):
        return (f"«{p.name}» e' un file di testo, non un foglio Excel: una riga in piu' si aggiunge con pc_file_cambia, azione «scrivi», «in_fondo»: true e «testo» = la riga, coi valori divisi come nelle altre; "
                "un valore si cambia con azione «cambia_testo».")
    if tipo in (".xls", ".xlsb", ".ods", ".numbers"):
        return f"«{p.name}» e' in un formato ({tipo}) che da qui non si cambia: aprilo col suo programma (pc_apri), fai li' le modifiche e salvalo; oppure salvalo come .xlsx e ripeti."
    return f"«{p.name}» non e' un foglio Excel (.xlsx o .xlsm)."


def _quante(n: int, una: str, tante: str) -> str:
    return f"{n} {una if n == 1 else tante}"


def _righe(numeri: list) -> str:
    """«riga 14», «righe 2, 3 e 5», «righe dalla 2 alla 9»."""
    n = [int(x) for x in numeri or []]
    if len(n) < 2:
        return f"riga {n[0]}" if n else ""
    if len(n) > 2 and n == list(range(n[0], n[-1] + 1)):
        return f"righe dalla {n[0]} alla {n[-1]}"
    return "righe " + ", ".join(map(str, n[:12])) + (f" e altre {len(n) - 12}" if len(n) > 12 else "")


def _lasciate(q: dict | None) -> str:
    """Quelle con «tranne»: l'utente vuole sapere che sono rimaste com'erano."""
    if not q:
        return ""
    fuori = f"\nLasciate com'erano {_quante(int(q.get('quante') or 0), 'riga', 'righe')}" + (": " + "; ".join(str(x)[:140] for x in q["quali"][:8]) if q.get("quali") else "") + "." if q.get("quante") else ""
    return fuori + (f"\nATTENZIONE: fra quelle da lasciare non ho trovato {', '.join(f'«{str(x)[:60]}»' for x in q['non_trovate'][:6])}." if q.get("non_trovate") else "")


def _conti(r: dict) -> str:
    nomi = r.get("conti_nomi") or {}
    detti = [c + (f" («{nomi[c]}»)" if nomi.get(c) else "") + f" da {prima or 'vuoto'} a {dopo or 'vuoto'}" for c, prima, dopo in (r.get("conti") or [])[:8]]
    return (f"\nSi sono aggiornati da soli i conti: {'; '.join(detti)}." if detti else "") + (
        f"\n{_quante(int(r['da_rifare']), 'formula la calcola', 'formule le calcola')} il programma quando si apre il file." if r.get("da_rifare") else "")


def _cambiate(r: dict) -> list[str]:
    """Una riga per ogni riga cambiata: com'era e com'e'. Coi numeri spostati bastano i due numeri."""
    prima, dopo, righe = list(r.get("prima") or []), list(r.get("dopo") or []), list(r.get("righe") or [])
    if r.get("cambi"):
        quali = dict(zip(righe, dopo))
        return [f"- riga {n}: da {era} a {e}" + (f" — {str(quali[n])[:200]}" if n in quali else "") for n, era, e in r["cambi"][:40]]
    if r.get("compilate"):
        return [f"- riga {n}, {colonna}: " + (f"da «{str(era)[:80]}» a " if str(era or "").strip() else "") + f"«{str(e)[:120]}»" for n, colonna, era, e in r["compilate"][:60]]
    if prima and dopo and len(prima) == len(dopo):
        return [f"- riga {n}, com'era: {str(a)[:300]}\n  adesso: {str(b)[:300]}" for n, a, b in zip(righe, prima, dopo)]
    return [f"- riga {n}: {str(b)[:300]}" for n, b in zip(righe, dopo or prima)]


def _c_erano(r: dict) -> str:
    """Con «aggiungi»: chi c'era gia', e i numeri messi in fila. L'utente li deve sapere."""
    fuori = []
    if fila := r.get("in_fila"):
        fuori.append(f"{fila['colonna']}: {', '.join(fila['numeri'][:12])}, in fila dopo {fila['ultimo']}" + (" (i numeri li ho messi io: quelli della chiamata non erano quelli dopo)" if fila.get("cambiati") else "") + ".")
    if r.get("invece") == "compila":
        fuori.append("Nel foglio c'erano gia': ho cambiato quelle righe, non ne ho aggiunte altre.")
    if corrette := r.get("corrette"):
        fuori.append("Queste c'erano gia', e ho cambiato solo le loro caselle:\n" + "\n".join(f"- riga {n}, {c}: " + (f"da «{str(era)[:80]}» a " if str(era or "").strip() else "") + f"«{str(e)[:120]}»" for n, c, era, e in corrette[:40]))
    if chi := r.get("c_erano"):
        fuori.append("Queste c'erano gia', e sono rimaste com'erano: " + "; ".join(f"{str(x)[:60]} (riga {n})" for x, n in chi[:20]) + ".")
    return "".join("\n" + x for x in fuori)


def _rimaste(r: dict) -> str:
    """Con «compila»: quello che non si e' potuto scrivere, e quello che resta vuoto. E' la parte che l'utente deve sapere, e che un'AI di fretta non diceva."""
    fuori = []
    if gia := r.get("gia_scritte"):
        fuori.append("Non toccate, c'era gia' scritto qualcosa: " + "; ".join(f"riga {n}, {c}: «{str(era)[:60]}»" + (f" (volevi scrivere «{str(v)[:60]}»)" if str(v).strip() and str(v).strip() != str(era).strip() else "")
                                                                            for n, c, era, v in gia[:20]) + ".")
    if no := r.get("non_trovate"):
        fuori.append("NON TROVATE nel foglio, e quindi non scritte: " + ", ".join(f"«{str(x)[:60]}»" for x in no[:20]) + ".")
    if due := r.get("ambigue"):
        fuori.append("NON scritte perche' le righe che gli somigliano sono piu' d'una: " + "; ".join(f"«{str(x)[:60]}» ({_righe(quali)})" for x, quali in due[:10]) + ". Ripeti con un nome piu' preciso.")
    if vuote := r.get("restano_vuote"):
        fuori.append("Restano vuote: " + "; ".join(f"riga {n} ({str(chi)[:60]}): {', '.join(map(str, colonne))}" for n, chi, colonne in vuote[:20]) + ".")
    return "".join("\n" + x for x in fuori)


def _nuovo(r: dict, dove: str, farei: bool) -> str:
    """La linguetta nuova: come si chiama, i nomi delle colonne, e le righe rilette."""
    if r.get("uguale_a"):
        from . import foglio_uguale   # solo qui, come gli altri
        return foglio_uguale.racconto(r, dove, farei) + (f"\nExcel non ammette «{r['chiamato']}» come nome di un foglio: si chiama «{r['foglio']}»." if r.get("chiamato") else "")
    n, righe = len(r.get("righe") or []), _cambiate(r)
    testa = f"{dove}, in fondo agli altri: «{r['foglio']}»" if farei else f"Aggiunto il foglio nuovo «{r['foglio']}» in {dove}, in fondo agli altri, riletto" if r.get("nuovo") else f"Riempito il foglio «{r['foglio']}» in {dove}, che c'era gia' ed era vuoto, riletto"
    return (testa + (f". Le colonne: {', '.join(r['nomi'][:30])}" if r.get("nomi") else "") + (f". {_quante(n, 'riga', 'righe')}:\n" + "\n".join(righe) if n else ". E' vuoto.")
            + (f"\n(e altre {n - len(righe)} righe)" if n > len(righe) else "") + (f"\nExcel non ammette «{r['chiamato']}» come nome di un foglio: si chiama «{r['foglio']}»." if r.get("chiamato") else "") + _conti(r))


def racconto(che: str, r: dict, dove: str, farei: bool = False) -> str:
    """Che cosa e' cambiato, o cambierebbe, con le parole con cui lo si puo' dire all'utente."""
    che = r.get("invece") or che
    if che == "foglio":
        return _nuovo(r, dove, farei)
    if che == "grafico":
        from . import grafico_nel_foglio   # solo qui, come gli altri
        return grafico_nel_foglio.racconto(r, dove, farei)
    if che == "colora":
        from . import colori_nel_foglio   # solo qui, come gli altri
        return colori_nel_foglio.racconto(r, dove, farei)
    if che == "scritta":
        from . import scritta_nel_foglio   # solo qui, come gli altri
        return scritta_nel_foglio.racconto(r, dove, farei)
    n, quali = len(r.get("righe") or []), _righe(r.get("righe") or [])
    nel = f"{dove}, foglio «{r.get('foglio')}»"
    if che == "colonna":
        testa = nel if farei else f"Aggiunta la colonna in {nel}, riletta"
    elif che == "ordina":
        testa = f"{nel}: {_quante(n, 'riga', 'righe')}" if farei else f"Messe in ordine {_quante(n, 'riga', 'righe')} in {nel}, riletto"
    elif che == "compila":
        testa = f"{nel}: {_quante(int(r.get('quante') or 0), 'casella', 'caselle')}" if farei else f"Riempite {_quante(int(r.get('quante') or 0), 'casella', 'caselle')} in {nel}, rilette"
    else:
        testa = f"{nel}, {quali}" if farei else f"{_FATTO[che][n != 1]} {_quante(n, 'riga', 'righe')} in {nel} ({quali}), {'riletta' if n == 1 else 'rilette'}"
    righe = _cambiate(r)
    if che == "ordina" and r.get("dopo"):   # qui la riga di prima e quella di adesso sono due cose diverse: si dice solo come viene
        righe = [f"- {str(x)[:200]}" for x in r["dopo"][:8]]
    in_piu = f"\n(e altre {n - len(righe)} righe)" if che != "compila" and n > len(righe) else ""
    if r.get("parole_sue"):   # «da 50,00 €»: il «da» resta (1/1/2027)
        in_piu += f"\nAccanto al numero c'era scritto {', '.join(f'«{str(x)[:30]}»' for x in r['parole_sue'])}, e c'e' ancora. Solo se l'utente vuole che sparisca: svuota la casella, poi scrivi il numero."
    return f"{testa}:\n" + "\n".join(righe) + in_piu + _c_erano(r) + _rimaste(r) + _lasciate(r.get("lasciate")) + _conti(r)


def fai(a: dict) -> dict:
    """Azione «foglio» di file_pc: guarda com'e' fatto un foglio, o ci cambia dentro qualcosa."""
    from . import colori_nel_foglio, file_pc, foglio, foglio_nuovo, grafico_nel_foglio, mani_file, scritta_nel_foglio
    che = str(a.get("che") or "guarda").strip().lower()
    che = "grafico" if grafico_nel_foglio.lo_vuole(che) else che   # «chart», «istogramma», «grafico a torta»: di che tipo lo legge lui, in «che»
    guarda = che == "guarda"
    p = file_pc._quali(a, cambiare=not guarda, massimo=1)[0]
    if not p.is_file():
        raise file_pc.Errore(f"«{p.name}» e' una cartella: dimmi quale foglio.")
    if p.suffix.lower() not in foglio.TIPI:
        raise file_pc.Errore(_non_e_excel(p))
    if p.stat().st_size > MASSIMO:
        raise file_pc.Errore(f"«{p.name}» e' molto grande: aprilo col suo programma.")
    try:
        prima = p.read_bytes()
    except OSError as exc:
        raise file_pc.Errore(file_pc._spiega(exc, p)) from exc
    dove = file_pc.bella(p)
    if guarda:
        try:
            return {"testo": f"{dove}. {foglio.racconta(prima, p.name, str(a.get('foglio') or ''))}", "quanti": 0, "in": file_pc.bella(p.parent), "file": [p.name], "dove": dove, "guarda": True}
        except foglio.Errore as exc:
            raise file_pc.Errore(f"«{p.name}»: {exc}.") from exc
    if che not in _FAREI:
        raise file_pc.Errore(f"«che» dev'essere uno di questi: guarda, {', '.join(_FAREI)}.")
    if a.get("svuota") is True:   # il vuoto, per strada, si perde
        a = {**a, "valore": ""}
    try:
        dopo, r = {"foglio": foglio_nuovo, "grafico": grafico_nel_foglio, "scritta": scritta_nel_foglio, "colora": colori_nel_foglio}.get(che, foglio).fai(prima, p.name, {k: a[k] for k in SUOI if k in a})
    except foglio.GiaCosi as exc:
        return {"testo": f"In {dove} non c'era niente da cambiare: {exc}.", "quanti": 0, "gia": True, "in": file_pc.bella(p.parent), "file": [], "no": 0}
    except foglio.Errore as exc:
        com_e = ""
        try:
            com_e = foglio.racconta(prima, p.name, str(a.get("foglio") or ""))
        except foglio.Errore:   # il nome del foglio era quello sbagliato: si racconta tutto
            try:
                com_e = foglio.racconta(prima, p.name)
            except foglio.Errore:
                pass
        raise file_pc.Errore(f"{dove}: {str(exc).rstrip('.')}. Non ho cambiato niente." + (f"\nIl file e' fatto cosi'. {com_e}" if com_e else "")) from exc
    if a.get("prova"):
        return {**file_pc._anteprima("Cambiare", [p]), "testo": f"{_FAREI[r.get('invece') or che]} in {racconto(che, r, dove, farei=True)}"}
    try:
        tenuto = file_pc._metti_da_parte(prima)
        mani_file.riscrivi(p, dopo, era=prima)
        if p.read_bytes() != dopo:
            raise OSError(errno.EIO, "rileggendolo non torna")
    except OSError as exc:
        raise file_pc.Errore(file_pc._spiega(exc, p) + " Il foglio e' rimasto com'era.") from exc
    file_pc._segna({"che": "parole", "coppie": [], "nuove": [], "detto": f"cambiato il foglio {dove}", "cambiati": [[str(p), tenuto, hashlib.sha256(dopo).hexdigest()]]})
    return {"testo": racconto(che, r, dove) + "\nIl resto del file e' rimasto com'era; per tornare indietro: azione «annulla».", "quanti": 1, "in": file_pc.bella(p.parent), "file": [p.name], "no": 0, "dove": dove,
            "righe": len(r.get("righe") or []), "vuote": [[n, str(chi)[:120], [str(c) for c in colonne]] for n, chi, colonne in (r.get("restano_vuote") or [])[:40]]}
