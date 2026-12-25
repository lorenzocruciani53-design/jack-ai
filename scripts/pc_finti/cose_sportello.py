"""Date, finestre dei file, messaggi e lavoro senza mouse su Mac e Linux, dal vero (25/12/2026).

Lo «sportello» (sportello_*.py) e' un programma di prova coi campi e le finestre del sistema. Il giudice e' il suo registro: ci scrive che cosa gli e' arrivato davvero. Si passa dagli
stessi comandi del Jack online. La lancia prova.py con PARTE=sportello; con CHE=date,file,messaggi,dietro solo quelle parti."""
import os
import re
import time
from pathlib import Path


def _testo(r):
    return str(r.get("testo") or r.get("errore") or "")


def _ultimo(f, cosa, voluto=None, secondi=4.0):
    """L'ultima cosa arrivata allo sportello con quel nome: aspetta che sia quella voluta, e se non arriva da' quella che c'e'."""
    fine = time.time() + secondi
    while True:
        e = [x["v"] for x in f.eventi(cosa) if "v" in x]
        if e and (voluto is None or e[-1] == voluto) or time.time() > fine:
            return e[-1] if e else None
        time.sleep(0.1)


def _davanti(P, f):
    P.J("nuova")
    return P.J("finestre", porta_davanti=f.titolo)


def _mouse():
    from app.strato import mac
    return tuple(round(v) for v in mac.posizione())


def _cartella(quale):
    from app import file_pc
    if os.name != "nt":   # Linux e i Mac Intel qui sono dei server: le cartelle di una persona non le hanno
        for n in ("Desktop", "Downloads", "Documents"):
            (Path.home() / n).mkdir(exist_ok=True)
        file_pc._VERE.clear()
    return file_pc.cartelle()[quale]


# ------------------------------------------------------------------ 1. date e ore
#: (campo, che cosa gli si scrive, chi lo dice nel registro, come deve diventare)
def _prove_date(P, f):
    if P.SU_MAC:
        return [("Giorno", "12 gennaio 2027", "Giorno", "2027-01-12 09:05"), ("Giorno", "03/11/2026", "Giorno", "2026-11-03 09:05"), ("Ora", "14:30", "Ora", "2026-12-24 14:30"),
                ("Promemoria", "alle 18:45", "Promemoria", "2026-12-24 18:45"), ("Promemoria", "31/01/2027", "Promemoria", "2027-01-31 18:45"),
                ("Promemoria", "5 febbraio 2027 alle 7:05", "Promemoria", "2027-02-05 07:05"), ("Festa", "15 agosto 2027", "Festa", "2027-08-15 09:05")]
    if "Qt" in f.titolo:
        return [("Giorno", "12 gennaio 2027", "Giorno", "2027-01-12"), ("Giorno", "03/11/2026", "Giorno", "2026-11-03"), ("Ora", "14:30", "Ora", "14:30"),
                ("Promemoria", "alle 18:45", "Promemoria", "2026-12-24 18:45"), ("Promemoria", "31/01/2027", "Promemoria", "2027-01-31 18:45"),
                ("Promemoria", "5 febbraio 2027 alle 7:05", "Promemoria", "2027-02-05 07:05"), ("Festa", "15 agosto 2027", "Festa", "2027-08-15")]
    return [("Scadenza", "12 gennaio 2027", "Scadenza", "12/01/2027"), ("Ore", "14", "Ora", "14:05"), ("Minuti", "30", "Ora", "14:30"), ("Giorno", "12 gennaio 2027", "Giorno", "2027-01-12"),
            ("Giorno", "31/03/2026", "Giorno", "2026-03-31")]


def date(P, f):
    J, ver = P.J, P.ver
    _davanti(P, f)
    r = J("elementi")
    print("     ", _testo(r).replace("\n", "\n      ")[:2500], flush=True)
    for nome, detto, chi, voluto in _prove_date(P, f):
        r = J("scrivi_testo", nome=nome, testo=detto)
        ora = _ultimo(f, chi, voluto)
        ver(r["ok"] and ora == voluto, f"{f.titolo}: «{nome}» con «{detto}» diventa {voluto}", (ora, _testo(r)[:600]))
        ver(re.search(r"Messo «[^»]*\d[^»]*» in «" + nome, _testo(r)) or chi == "Scadenza", "  e Jack dice che cosa c'e' scritto adesso", _testo(r)[:300])
    r = J("scrivi_testo", nome="Nome", testo="Verdolini")
    ver(r["ok"] and _ultimo(f, "Nome", "Verdolini") == "Verdolini", f"{f.titolo}: il campo normale accanto si scrive come sempre", _testo(r)[:400])


def data_impossibile(P, f):
    if not (P.SU_MAC or "Qt" in f.titolo):
        return
    J, ver, prima = P.J, P.ver, _ultimo(f, "Giorno")
    r = J("scrivi_testo", nome="Giorno", testo="quando vuoi")
    ver(not r["ok"] and "25/12/2026" in _testo(r) and _ultimo(f, "Giorno") == prima, f"{f.titolo}: una data che non si capisce non si scrive, e lo dice", (_testo(r)[:300], _ultimo(f, "Giorno")))


PAGINA = """<!doctype html><meta charset=utf-8><title>Modulo</title><p><label>Nome <input oninput="document.title='N '+this.value"></label><p><label>Arrivo <input type=date value=2026-12-24 oninput="document.title='G '+this.value"></label>
<p><label>Alle <input type=time value=09:05 oninput="document.title='O '+this.value"></label><p><label>Quando <input type=datetime-local value=2026-12-24T09:05 oninput="document.title='Q '+this.value"></label>
<p><label>Partenza <input type=date oninput="document.title='P '+this.value"></label><p><label>Ritorno <input type=datetime-local oninput="document.title='R '+this.value"></label>
<p><label><input type=checkbox onchange="document.title='C '+this.checked">Newsletter</label><p><label>Reparto <select onchange="document.title='S '+this.value"><option>Sala pesi<option>Nuoto</select></label>
<p><button onclick="document.title='B '+(window.quanti=(window.quanti||0)+1)">Conferma</button>"""


def sito(P):
    """Le date dei siti in Safari: il giudice e' la pagina, che scrive nel titolo quello che le e' arrivato."""
    import subprocess
    from app.strato import mac
    J, ver, qui = P.J, P.ver, Path.home() / "modulo.html"
    qui.write_text(PAGINA, encoding="utf-8")
    subprocess.run(["open", "-a", "Safari", str(qui)], timeout=30)
    fine, t = time.time() + 90, ""
    while "Arrivo" not in t and time.time() < fine:   # la prima volta Safari ci mette venti secondi
        time.sleep(2)
        t = _testo(J("elementi")) if any("Safari" in w["app"] for w in mac.finestre()) else ""
    ver("Arrivo" in t, "Safari: la pagina si apre", t[:600])
    print("     ", t.replace("\n", "\n      ")[:1800], flush=True)

    def titolo(voluto=""):
        fine = time.time() + (3 if voluto else 0)
        while (ora := next((w["titolo"] for w in mac.finestre() if "Safari" in w["app"]), "")) != voluto and time.time() < fine:
            time.sleep(0.1)
        return ora
    for nome, detto, voluto in (("Arrivo", "12 gennaio 2027", "G 2027-01-12"), ("Arrivo", "31/03/2028", "G 2028-03-31"), ("Alle", "14:30", "O 14:30"), ("Alle", "8:05", "O 08:05"),
                                ("Quando", "alle 18:45", "Q 2026-12-24T18:45"), ("Quando", "5 febbraio 2027", "Q 2027-02-05T18:45"), ("Partenza", "7 marzo 2027", "P 2027-03-07"),
                                ("Ritorno", "8 aprile 2027 alle 0:15", "R 2027-04-08T00:15"), ("Quando", "9 maggio 2027 alle 12:20", "Q 2027-05-09T12:20")):
        r = J("scrivi_testo", nome=nome, testo=detto)
        ora = titolo(voluto)
        ver(r["ok"] and ora == voluto and "Messo «" in _testo(r), f"Safari: «{nome}» con «{detto}», e la pagina riceve {voluto[2:]}", (ora, _testo(r)[:500]))
    r = J("scrivi_testo", nome="Nome", testo="Verdolini")
    ver(r["ok"] and titolo("N Verdolini") == "N Verdolini", "Safari: il campo normale accanto si scrive come sempre", (titolo(), _testo(r)[:400]))
    if "dietro" in (os.environ.get("CHE") or "dietro"):
        _sito_dietro(P, titolo)
    subprocess.run(["pkill", "-x", "Safari"], capture_output=True)


def _sito_dietro(P, titolo):
    """La pagina sta dietro: o le arriva quello che Jack ha scritto, o Jack dice che cosi' non si puo'."""
    from app.strato import mac
    J, ver, altra = P.J, P.ver, P.Finestra("Prova Davanti", 760, 120, P.VIOLA)
    try:
        J("nuova"); J("finestre", porta_davanti=altra.titolo)
        c_era, mouse = mac.finestra_davanti(), _mouse()
        ver(c_era.startswith(altra.titolo), "Safari: davanti c'e' un altro programma", c_era)
        t = _testo(J("finestra_leggi", finestra=titolo()))
        print("     ", t.replace("\n", "\n      ")[:1800], flush=True)
        for nome, detto, voluto in (("Nome", "Marta", "N Marta"), ("Newsletter", None, "C true"), ("Conferma", None, "B 1"), ("Reparto", "nuoto", "S Nuoto"), ("Arrivo", "12 giugno 2027", "G 2027-06-12")):
            for _ in range(20):
                r = J("finestra_usa", finestra=titolo(), nome=nome, **({"testo": detto, "sostituisci": True} if detto else {}))
                if r["ok"] or "aspetta qualche secondo" not in _testo(r):
                    break
                time.sleep(0.5)
            ora = titolo(voluto)
            ver((ora == voluto) == r["ok"], f"Safari da dietro: «{nome}» {'arriva alla pagina' if r['ok'] else 'non si puo, e Jack lo dice'}", (ora, _testo(r)[:700]))
            ver(mac.finestra_davanti() == c_era and _mouse() == mouse, "  e davanti c'e' ancora l'altro programma", (mac.finestra_davanti(), _mouse()))
    finally:
        altra.chiudi()


# ------------------------------------------------------------------ 2. «Salva con nome» e «Apri»
def _apre(P, f, pulsante, evento):
    """Preme il pulsante che apre la finestra dei file; il testo che ne racconta Jack."""
    _davanti(P, f)
    n = len(f.eventi(evento))
    r = P.J("clicca_elemento", nome=pulsante)
    f.aspetta(evento, n + 1, 8)
    P.ver(r["ok"] and len(f.eventi(evento)) == n + 1, f"{f.titolo}: «{pulsante}» apre la finestra dei file", _testo(r)[:400])
    if "E' la finestra" not in _testo(r):   # ci mette un attimo a disegnarsi
        time.sleep(1.5)
        r = P.J("elementi")
    t = _testo(r)
    nota = re.search(r"\(E' la finestra[^\n]*", t)
    P.ver(nota, "  e Jack la riconosce", t[:1500])
    print("     ", nota[0][:400] if nota else t[:1500], flush=True)
    campo = re.search(r"scrivi in «([^»]*)»", t)
    return t, campo[1] if campo else "Nome"


def _salvataggi(f):
    return [q for q in ("Salva con nome", "Salva una copia") if q != "Salva una copia" or "Qt" not in f.titolo and "GTK4" not in f.titolo]


def salva(P, f):
    J, ver, desktop, documenti = P.J, P.ver, _cartella("desktop"), _cartella("documenti")
    for i, pulsante in enumerate(_salvataggi(f)):
        breve = f"{f.titolo.split()[-1]} {i}"
        # il percorso scritto nel nome, e Invio
        _t, campo = _apre(P, f, pulsante, "salva")
        p = desktop / f"fatture {breve}.csv"
        p.unlink(missing_ok=True)
        r = J("scrivi_testo", nome=campo, testo=f"Desktop/{p.name}", invio=True)
        ora = _ultimo(f, "salvato", str(p), 6)
        ver(ora == str(p) and p.exists(), f"{f.titolo}, «{pulsante}»: «Desktop/{p.name}» e Invio lo salva sul Desktop", (ora, _testo(r)[:900]))
        ver("SALVATO" in _testo(r) and p.name in _testo(r), "  e Jack ha controllato sul disco", _testo(r)[:900])
        # col pulsante, che Jack chiama «Salva» in ogni lingua, e con la cartella detta a parte
        _t, campo = _apre(P, f, pulsante, "salva")
        p = documenti / f"iscritti {breve}.csv"
        p.unlink(missing_ok=True)
        r = J("scrivi_testo", nome=campo, testo=p.name)
        ver(r["ok"], f"{f.titolo}, «{pulsante}»: scrive solo il nome", _testo(r)[:500])
        r = J("clicca_elemento", nome="Salva", cartella="documenti")
        ora = _ultimo(f, "salvato", str(p), 6)
        ver(ora == str(p) and p.exists(), f"{f.titolo}, «{pulsante}»: «Salva» lo mette nei Documenti, dove ha chiesto l'utente", (ora, _testo(r)[:900]))
        ver("SALVATO" in _testo(r), "  e Jack ha controllato sul disco", _testo(r)[:900])


def sostituisce(P, f):
    """C'e' gia' un file con quel nome: se l'utente l'ha detto lo si sostituisce, se no si chiede."""
    J, ver, desktop = P.J, P.ver, _cartella("desktop")
    p = desktop / f"gia fatto {f.titolo.split()[-1]}.csv"
    for detto in (True, False):
        p.write_text("vecchio")
        os.utime(p, (1e9, 1e9))
        n = len(f.eventi("salvato"))
        _t, campo = _apre(P, f, "Salva con nome", "salva")
        r = J("scrivi_testo", nome=campo, testo=f"Desktop/{p.name}", invio=True, **({"sostituiscilo": p.name} if detto else {}))
        time.sleep(1)
        fatti, dentro = len(f.eventi("salvato")) - n, p.read_text()
        if detto:
            ver(fatti == 1 and dentro != "vecchio" and "sostituito" in _testo(r), f"{f.titolo}: il file c'e' gia' e l'utente l'ha detto: lo sostituisce", (fatti, dentro, _testo(r)[:900]))
        else:
            ver(fatti == 0 and dentro == "vecchio" and "SALVATO" not in _testo(r), f"{f.titolo}: il file c'e' gia' e nessuno l'ha detto: resta la domanda, e il file com'era", (fatti, dentro, _testo(r)[:900]))
            print("     ", _testo(r).replace("\n", "\n      ")[:1200], flush=True)
        for _ in range(4):
            if f.eventi("salva") and len(f.eventi("salvato")) + len(f.eventi("annullato")) >= len(f.eventi("salva")):
                break
            J("premi_tasti", tasti="esc"); time.sleep(0.8)


def annulla(P, f):
    _t, _campo = _apre(P, f, "Salva con nome", "salva")
    n = len(f.eventi("annullato"))
    r = P.J("clicca_elemento", nome="Annulla")
    f.aspetta("annullato", n + 1, 5)
    P.ver(len(f.eventi("annullato")) == n + 1 and "SALVATO" not in _testo(r), f"{f.titolo}: «Annulla» la chiude, e Jack non dice salvato", _testo(r)[:600])


def apri(P, f):
    J, ver, documenti = P.J, P.ver, _cartella("documenti")
    p = documenti / f"da aprire {f.titolo.split()[-1]}.txt"
    p.write_text("ciao")
    for pulsante in ("Apri un elenco", *(("Allega un file",) if len(_salvataggi(f)) > 1 else ())):
        _t, campo = _apre(P, f, pulsante, "apri")
        r = J("scrivi_testo", nome=campo, testo=f"Documenti/{p.name}", invio=True)
        ora = _ultimo(f, "aperto", str(p), 6)
        ver(ora == str(p), f"{f.titolo}, «{pulsante}»: apre il file detto col percorso", (ora, _testo(r)[:900]))
        if ora != str(p):
            for _ in range(3):
                J("premi_tasti", tasti="esc"); time.sleep(0.6)


# ------------------------------------------------------------------ 3. i messaggi con un pulsante solo
def messaggi(P, f):
    J, ver = P.J, P.ver
    for pulsante, dice in (("Controlla", "Seleziona prima un iscritto"), ("Verifica", "Il codice non va bene")):
        if pulsante == "Verifica" and not (P.SU_MAC or "GTK3" in f.titolo):
            continue
        _davanti(P, f)
        n = len(f.eventi("messaggio"))
        r = J("clicca_elemento", nome=pulsante)
        e = [x["v"] for x in f.aspetta("messaggio", n + 2, 6)[n:]]
        ver(e == ["aperto", "OK"], f"{f.titolo}: il messaggio di «{pulsante}» si legge e si chiude da solo", (e, _testo(r)[:900]))
        ver(f"ha risposto «{dice}" in _testo(r) and "Aveva solo «OK»" in _testo(r), "  e Jack racconta che cosa diceva", _testo(r)[:900])
        ver("Conferma" in _testo(r), "  e rilegge la finestra che c'e' sotto", _testo(r)[:900])
    _davanti(P, f)
    n = len(f.eventi("domanda"))
    r = J("clicca_elemento", nome="Elimina")
    time.sleep(1.5)
    e = [x["v"] for x in f.eventi("domanda")[n:]]
    ver(e == ["aperto"] and "Vuoi eliminare" in _testo(r), f"{f.titolo}: a una domanda con due pulsanti non risponde da solo", (e, _testo(r)[:900]))
    r = J("clicca_elemento", nome="Annulla")
    e = [x["v"] for x in f.aspetta("domanda", n + 2, 5)[n:]]
    ver(e == ["aperto", "Annulla"], f"{f.titolo}: «Annulla» arriva alla domanda", (e, _testo(r)[:600]))


# ------------------------------------------------------------------ 4. senza mouse
def _numero(testo, nome):
    m = re.search(r"(?m)^\D{0,3}(\d+)\W[^\n]*«" + re.escape(nome) + "»", testo) or re.search(r"(?m)^\W*(\d+)[^\n]*\b" + re.escape(nome) + r"\b", testo)
    return int(m[1]) if m else None


def dietro(P, f):
    """L'utente lavora in un'altra finestra: lo sportello sta dietro, e il mouse non si muove."""
    J, ver = P.J, P.ver
    altra = P.Finestra("Prova Davanti", 760 if not P.SU_WAYLAND else 60, 120, P.VIOLA)
    try:
        J("nuova"); r = J("finestre", porta_davanti=altra.titolo)
        ver("Ora e' davanti" in _testo(r), f"{f.titolo}: davanti c'e' un altro programma", _testo(r)[:400])
        from app.strato import mac
        c_era, mouse, sempre = mac.finestra_davanti(), _mouse(), {}
        guarda = lambda dopo: sempre.setdefault(dopo, mac.finestra_davanti())  # noqa: E731
        r = J("finestra_leggi", finestra=f.titolo)
        t = _testo(r)
        ver(r["ok"] and "Conferma" in t and "Nome" in t, f"{f.titolo}: si legge da dietro", t[:900])
        print("     ", t.replace("\n", "\n      ")[:1800], flush=True)
        n = len(f.eventi("confermato"))
        r = J("finestra_usa", finestra=f.titolo, numero=_numero(t, "Conferma"), nome="Conferma")
        time.sleep(1.2)
        ver(r["ok"] and len(f.eventi("confermato")) == n + 1, f"{f.titolo}: «Conferma» si preme da dietro, una volta sola", (len(f.eventi("confermato")) - n, _testo(r)[:900]))
        r = J("finestra_usa", finestra=f.titolo, nome="Nome", testo="Verdolini Marta", sostituisci=True)
        ver(r["ok"] and _ultimo(f, "Nome", "Verdolini Marta") == "Verdolini Marta", f"{f.titolo}: si scrive in un campo da dietro", (_ultimo(f, "Nome"), _testo(r)[:900]))
        guarda("Conferma e Nome")
        nome, detto, chi, voluto = _prove_date(P, f)[0]
        r = J("finestra_usa", finestra=f.titolo, nome=nome, testo=detto, sostituisci=True)
        if P.SU_MAC or "Qt" in f.titolo:
            ora = _ultimo(f, chi, voluto)
            ver(r["ok"] and ora == voluto, f"{f.titolo}: anche una data si mette da dietro", (ora, _testo(r)[:900]))
        guarda("la data")
        if "Qt" in f.titolo:   # le tendine di Qt si cambiano solo a mano: lo si dice
            r = J("finestra_usa", finestra=f.titolo, nome="Reparto" if "Reparto (contiene «Sala pesi»)" in t else "Sala pesi", testo="nuoto")   # il suo nome lo dice solo Qt nuovo
            ver(not r["ok"] and "solo con la finestra davanti" in _testo(r) and _ultimo(f, "Reparto") == "Sala pesi", f"{f.titolo}: la tendina da dietro non si cambia, e Jack lo dice", (_ultimo(f, "Reparto"), _testo(r)[:900]))
        elif "GTK4" not in f.titolo:
            for _ in range(20):   # sul Mac il menu si apre solo se nessuno tocca il PC da qualche secondo
                r = J("finestra_usa", finestra=f.titolo, nome="Reparto", testo="nuoto")
                if r["ok"] or "aspetta qualche secondo" not in _testo(r):
                    break
                time.sleep(0.5)
            ver(r["ok"] and _ultimo(f, "Reparto", "Nuoto") == "Nuoto", f"{f.titolo}: una tendina si sceglie da dietro", (_ultimo(f, "Reparto"), _testo(r)[:900]))
        guarda("la tendina")
        r = J("finestra_usa", finestra=f.titolo, nome="Newsletter")
        if "GTK4" in f.titolo and not r["ok"]:   # fino a GTK 4.14 una casella non si lascia premere da dentro
            ver("si preme solo col mouse" in _testo(r) and _ultimo(f, "Newsletter") is False, f"{f.titolo}: una casella no, e Jack lo dice", (_ultimo(f, "Newsletter"), _testo(r)[:900]))
        else:
            ver(r["ok"] and _ultimo(f, "Newsletter", True) is True and "Acceso: «Newsletter»" in _testo(r), f"{f.titolo}: una casella anche, e Jack dice com'e' rimasta", (_ultimo(f, "Newsletter"), _testo(r)[:900]))
        guarda("la casella")
        era = _ultimo(f, "Tessere")
        r = J("finestra_usa", finestra=f.titolo, nome="Tessera 119")
        ora = _ultimo(f, "Tessere", "Tessera 119" if r["ok"] else era)
        ver(r["ok"] and ora == "Tessera 119" and "Scelto: «Tessera 119" in _testo(r) or not r["ok"] and ora == era and "solo col mouse" in _testo(r),
            f"{f.titolo}: una riga {'si sceglie da dietro, e resta scelta solo lei' if r['ok'] else 'non si puo scegliere, e Jack lo dice'}", (era, ora, _testo(r)[:900]))
        guarda("la riga")
        r = J("finestra_usa", finestra=f.titolo, nome="Altro")
        time.sleep(0.6)
        ver(not r["ok"] and "apre un menu" in _testo(r) and not f.eventi("menu"), f"{f.titolo}: un pulsante che apre un menu da dietro no, e Jack lo dice", (f.eventi("menu"), _testo(r)[:900]))
        guarda("il menu")
        ver(set(sempre.values()) == {c_era} and _mouse() == mouse, f"{f.titolo}: davanti c'e' sempre l'altro programma, e il mouse e' dov'era", (c_era, sempre, mouse, _mouse()))
        for pulsante in ("Verifica", "Controlla") if P.SU_MAC else ("Controlla",):   # sul Mac il primo e' attaccato alla finestra, il secondo ferma tutto il programma
            col_messaggio = _risponde_da_dietro(P, f, pulsante)
            ver((col_messaggio, mac.finestra_davanti()) == (c_era, c_era) and _mouse() == mouse, f"{f.titolo}: e davanti c'e' sempre l'altro programma", (c_era, col_messaggio, mac.finestra_davanti(), mouse, _mouse()))
        if "GTK3" in f.titolo:   # come sono fatti quasi tutti i programmi con GTK 3: col messaggio aperto non rispondono piu' a chi li legge
            n = len(f.eventi("messaggio"))
            J("finestra_leggi", finestra=f.titolo)
            t = _testo(J("finestra_usa", finestra=f.titolo, nome="Verifica"))
            f.aspetta("messaggio", n + 1, 4); time.sleep(0.5)
            ver([x["v"] for x in f.eventi("messaggio")[n:]] == ["aperto"] and "da qui non si legge" in t, f"{f.titolo}: un messaggio che ammutolisce il programma: premuto una volta, e Jack lo dice",
                ([x["v"] for x in f.eventi("messaggio")[n:]], t[:900]))
            _davanti(P, f)
            J("premi_tasti", tasti="invio")
            e = [x["v"] for x in f.aspetta("messaggio", n + 2, 5)[n:]]
            ver(e == ["aperto", "OK"], f"{f.titolo}: portato davanti si chiude con Invio", e)
    finally:
        altra.chiudi()


def _risponde_da_dietro(P, f, pulsante):
    """Preme da dietro un pulsante che apre un messaggio, e poi il suo «OK». Ritorna chi c'era davanti col messaggio aperto."""
    from app.strato import mac
    J, ver = P.J, P.ver
    J("finestra_leggi", finestra=f.titolo)
    n, c = len(f.eventi("messaggio")), len(f.eventi("confermato"))
    r = J("finestra_usa", finestra=f.titolo, nome=pulsante)
    f.aspetta("messaggio", n + 1, 4); time.sleep(0.5)
    ver([x["v"] for x in f.eventi("messaggio")[n:]] == ["aperto"], f"{f.titolo}: «{pulsante}», che apre un messaggio, si preme una volta sola", ([x["v"] for x in f.eventi("messaggio")[n:]], _testo(r)[:900]))
    print("     ", _testo(r).replace("\n", "\n      ")[:1200], flush=True)
    davanti = mac.finestra_davanti()
    J("premi_tasti", tasti="invio"); time.sleep(0.6)   # quello dell'utente, che intanto scrive nell'altro programma
    ver([x["v"] for x in f.eventi("messaggio")[n:]] == ["aperto"], f"{f.titolo}: l'«invio» dell'utente non lo conferma", [x["v"] for x in f.eventi("messaggio")[n:]])
    r = J("finestra_leggi", finestra=f.titolo)
    r = J("finestra_usa", finestra=f.titolo, nome="OK", numero=_numero(_testo(r), "OK"))
    e = [x["v"] for x in f.aspetta("messaggio", n + 2, 4)[n:]]
    ver(e == ["aperto", "OK"] and len(f.eventi("confermato")) == c, f"{f.titolo}: e il suo «OK» da dietro lo chiude", (e, _testo(r)[:900]))
    return davanti


def davanti_senza_mouse(P, f):
    """Sul Mac anche i clic normali: il pulsante si preme da dentro, e il mouse resta all'utente."""
    if not P.SU_MAC:
        return
    from app.strato import mac
    _davanti(P, f)
    mac.sposta(900, 700); time.sleep(0.3)
    from app import mano
    mano.mio()
    n, mouse = len(f.eventi("confermato")), _mouse()
    for _ in range(3):
        r = P.J("clicca_elemento", nome="Conferma")
        time.sleep(0.4)
    P.ver(len(f.eventi("confermato")) == n + 3 and _mouse() == mouse, f"{f.titolo}: tre clic normali su «Conferma» arrivano, e il mouse non si muove",
          (len(f.eventi("confermato")) - n, mouse, _mouse(), _testo(r)[:600]))


def un_menu(P, f):
    """Con la finestra davanti un pulsante che apre un menu si usa come sempre."""
    _davanti(P, f)
    P.J("elementi")
    n = len(f.eventi("menu"))
    r = P.J("clicca_elemento", nome="Altro")
    e = [x["v"] for x in f.aspetta("menu", n + 1, 4)[n:]]
    P.ver(e == ["aperto"] and "Stampa la tessera" in _testo(r), f"{f.titolo}: con la finestra davanti «Altro» apre il suo menu, e Jack lo legge", (e, _testo(r)[:900]))
    r = P.J("clicca_elemento", nome="Stampa la tessera")
    if "ce n'e' piu' d'uno" in _testo(r):   # GTK 4: quella letta sullo schermo e' al suo posto, quella che dice il programma no
        r = P.J("clicca_elemento", nome="Stampa la tessera", numero=_numero(_testo(r), "Stampa la tessera"))
    e = [x["v"] for x in f.aspetta("voce", 1, 4)]
    P.ver(e == ["Stampa la tessera"], f"{f.titolo}: e la sua voce si preme, una volta sola", (e, _testo(r)[:900]))


# ------------------------------------------------------------------ tutto
def programmi(P):
    """(titolo, quale programma, le sue variabili, senza le date)"""
    if P.SU_MAC:
        return [("Prova Sportello", "sportello", {"LINGUA": "it"}, False), ("Prova Inglese", "sportello", {"LINGUA": "en"}, False)]
    qt = {} if P.SU_WAYLAND else {"QT5": "1"}
    return [("Prova GTK3", "sportello", {}, False), ("Prova GTK4", "sportello_gtk4", {}, False), ("Prova Qt", "sportello_qt", {**qt, "DI_QT": "1"}, False),
            ("Prova Qt scrivania", "sportello_qt", qt, True), ("Prova Portale", "sportello", {"GTK_USE_PORTAL": "1", "GDK_DEBUG": "portals"}, True)]


PARTI = {"date": (date, data_impossibile), "file": (salva, sostituisce, annulla, apri), "messaggi": (messaggi,), "dietro": (dietro, davanti_senza_mouse, un_menu)}


def _scalda(P):
    inizio = time.time()
    try:
        f = P.Finestra("Prova Fredda", 60, 60, P.VERDE, "sportello", LINGUA="it", SCALDA="1")
        print("le finestre dei file partono in", round(time.time() - inizio, 1), "secondi", f.eventi("guasto"), flush=True)
        f.chiudi()
    except SystemExit as e:
        print("le finestre dei file non partono:", e, flush=True)


def prova(P):
    che = [c for c in (os.environ.get("CHE") or ",".join(PARTI)).split(",") if c in PARTI]
    solo = os.environ.get("SOLO") or ""
    if P.SU_MAC and "date" in che and (not solo or solo in "Safari"):
        P.parte("Safari")
        try:
            sito(P)
        except Exception:  # noqa: BLE001 - una parte che si rompe non ferma le altre
            import traceback
            P.ver(False, "Safari: arriva in fondo", traceback.format_exc()[-900:])
    if P.SU_MAC and "file" in che:
        _scalda(P)
    for titolo, quale, ambiente, solo_file in programmi(P):
        if solo and solo not in titolo or solo_file and "file" not in che:
            continue
        P.parte(f"{titolo} {ambiente}")
        try:
            f = P.Finestra(titolo, 60, 60, P.VERDE, quale, **ambiente)
        except SystemExit as e:
            P.ver(False, f"{titolo}: si apre", e)
            continue
        for nome in che if not solo_file else ["file"]:
            for cosa in PARTI[nome]:
                print(f"\n  · {titolo}: {cosa.__name__}", flush=True)
                try:
                    cosa(P, f)
                except Exception as e:  # noqa: BLE001 - una parte che si rompe non ferma le altre
                    import traceback
                    P.ver(False, f"{titolo}: {cosa.__name__} arriva in fondo", traceback.format_exc()[-900:] + str(e))
                if f.p.poll() is not None:   # si e' chiuso, o e' caduto: se ne apre un altro
                    P.ver(False, f"{titolo}: dopo {cosa.__name__} e' ancora aperto", f.p.returncode)
                    f = P.Finestra(titolo, 60, 60, P.VERDE, quale, **ambiente)
        f.chiudi()
