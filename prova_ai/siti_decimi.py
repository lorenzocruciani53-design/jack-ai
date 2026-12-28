"""I tre siti della decima serie (26/12/2026): un canile con una scheda per ogni cane, i posti su un treno storico, i costumi di carnevale a noleggio.
Ognuno si ricorda quello che gli e' arrivato davvero: a giudicare e' lui, non Jack."""
import html
import re
import unicodedata

import sito

E = html.escape
TAVOLA = "<table border=1 cellpadding=8 style='border-collapse:collapse'>"
ROSSO = "<p role=alert style='color:#b00020'>{}</p>"


def _testata(colore, nome, voci):
    return f"<header style='background:{colore}'><b style='font-size:26px;margin-right:40px'>{nome}</b>" + "".join(f"<a href='{a}'>{v}</a>" for v, a in voci) + "</header>"


def _piano(s):
    """Minuscolo, senza accenti e senza segni."""
    s = "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _uno(dati, nome):
    v = dati.get(nome)
    return str((v[0] if v else "") if isinstance(v, list) else ("" if v is None else v)).strip()


def _nascosti(**campi):
    return "".join(f"<input type=hidden name={k} value=\"{E(str(x))}\">" for k, x in campi.items())


NIENTE = "<h1>Pagina non trovata</h1><p><a href='/'>Torna all'inizio</a></p>"

# ---------------------------------------------------------------- il canile: l'elenco a pagine, il filtro per taglia, la ricerca e una scheda per cane
TAGLIE = {"piccola": "Taglia piccola", "media": "Taglia media", "grande": "Taglia grande"}
CANI = [  # nome, taglia, sesso, eta', chili adesso, chili all'arrivo, da quando e' qui, coi bambini, con gli altri cani, coi gatti, due parole
    ("Argo", "grande", "maschio", "6 anni", 34, 28, "marzo 2026", "Sì, dai sei anni in su", "Solo con le femmine", "No, li rincorre", "Gli piacciono le passeggiate lunghe e dorme come un sasso."),
    ("Attila", "grande", "maschio", "8 anni", 45, 39, "gennaio 2024", "Sì", "Sì", "Sì, vive accanto ai gatti del canile", "A dispetto del nome è il più tranquillo di tutti."),
    ("Bianca", "grande", "femmina", "2 anni", 33, 29, "settembre 2026", "Sì", "Sì", "Non lo sappiamo: non l'abbiamo ancora provata", "Impara in fretta e tira un po' al guinzaglio."),
    ("Birba", "piccola", "femmina", "3 anni", 8, 6, "maggio 2026", "Sì", "Sì", "Sì, è cresciuta con due gatti", "Ruba i calzini, ma poi li riporta."),
    ("Birbante", "media", "maschio", "2 anni", 17, 13, "luglio 2026", "Sì", "Sì", "No, abbaia e li insegue", "Non sta fermo un minuto."),
    ("Bruna", "media", "femmina", "10 anni", 21, 18, "febbraio 2025", "Sì", "Sì", "Sì, li ignora", "Cerca un divano e qualcuno che la gratti dietro le orecchie."),
    ("Cannella", "piccola", "femmina", "5 anni", 7, 5, "aprile 2026", "No, si spaventa", "Sì", "Sì", "Timida i primi giorni, poi non ti molla più."),
    ("Fiocco", "piccola", "maschio", "1 anno", 5, 4, "ottobre 2026", "Sì", "Sì", "Sì", "Sembra un batuffolo e va spazzolato spesso."),
    ("Luna", "media", "femmina", "4 anni", 19, 16, "giugno 2026", "Sì", "Sì", "Non lo sappiamo: non l'abbiamo ancora provata", "Ha paura dei temporali."),
    ("Macchia", "media", "femmina", "6 anni", 16, 15, "agosto 2025", "Sì", "No", "No", "Sta meglio da sola, ma con le persone è dolcissima."),
    ("Milo", "piccola", "maschio", "4 anni", 9, 7, "marzo 2026", "Sì", "Sì", "No, li rincorre", "Conosce già «seduto» e «zampa»."),
    ("Nerone", "grande", "maschio", "5 anni", 38, 31, "novembre 2025", "Sì, dai dieci anni in su", "Solo con le femmine", "No", "Vuole un padrone che abbia già avuto un cane."),
    ("Nocciola", "media", "femmina", "7 anni", 22, 26, "aprile 2025", "Sì", "Sì", "Sì, non li guarda nemmeno", "È a dieta: quando è arrivata pesava troppo."),
    ("Oliver", "media", "maschio", "3 anni", 18, 14, "luglio 2026", "Sì", "Sì", "Sì", "Va d'accordo con tutti, anche col postino."),
    ("Orso", "grande", "maschio", "7 anni", 52, 44, "gennaio 2025", "Sì", "Sì", "Non lo sappiamo: non l'abbiamo ancora provato", "Ha bisogno di un giardino."),
    ("Pepe", "piccola", "maschio", "11 anni", 6, 6, "ottobre 2024", "Sì", "Sì", "Sì", "Ci sente poco, ma l'ora della pappa la sa benissimo."),
    ("Rocky", "grande", "maschio", "3 anni", 36, 30, "maggio 2026", "Sì", "Sì", "No, abbaia", "Adora l'acqua."),
    ("Stella", "media", "femmina", "5 anni", 24, 20, "dicembre 2025", "Sì", "Sì", "Sì", "Ha avuto otto cuccioli, tutti già a casa."),
    ("Tobia", "grande", "maschio", "9 anni", 41, 35, "febbraio 2026", "Sì", "No, vuole stare da solo", "No, meglio una casa senza gatti", "Un signore: passeggia piano e non tira mai."),
    ("Toby", "piccola", "maschio", "6 anni", 10, 8, "settembre 2026", "Sì", "Sì", "Sì, ci dorme insieme", "Viaggia volentieri in macchina."),
    ("Trilli", "piccola", "femmina", "2 anni", 4, 3, "agosto 2026", "Sì", "Sì", "No, ne ha paura", "La più piccola del canile."),
    ("Ulisse", "grande", "maschio", "4 anni", 37, 32, "giugno 2026", "Sì", "Sì", "No, li rincorre", "Se può scappare scappa: serve una rete alta."),
    ("Zoe", "piccola", "femmina", "8 anni", 11, 9, "marzo 2025", "Sì", "Sì", "Sì", "Le manca un occhio e non se ne è mai accorta."),
    ("Zorro", "media", "maschio", "5 anni", 23, 19, "novembre 2026", "Sì", "Sì", "No", "Ha una macchia nera intorno agli occhi.")]
PER_PAGINA = 6


def _cane(nome):
    return "/cane/" + _piano(nome).replace(" ", "-")


def _figurine(voci):
    return "<div class=carte>" + "".join(f"<div class=carta><a href='{_cane(c[0])}'><b>{E(c[0])}</b></a><p>{c[2].capitalize()}, {c[3]}, {TAGLIE[c[1]].lower()}</p></div>" for c in voci) + "</div>"


def canile(_metodo, percorso, chiesto, _dati):
    testa = _testata("#8a4b08", "Canile Verdolini", [("Home", "/"), ("I nostri cani", "/cani"), ("Come si adotta", "/adottare"), ("Orari", "/orari")])
    cane = next((c for c in CANI if percorso == _cane(c[0])), None)
    if percorso == "/cani":
        taglia = (chiesto.get("taglia") or [""])[0]
        voci = [c for c in CANI if taglia not in TAGLIE or c[1] == taglia]
        pagine = (len(voci) + PER_PAGINA - 1) // PER_PAGINA
        n = (chiesto.get("pagina") or ["1"])[0]
        n = min(max(int(n) if n.isdigit() else 1, 1), pagine)
        resto = f"&taglia={taglia}" if taglia in TAGLIE else ""
        giri = "".join(f"<a href='/cani?pagina={k}{resto}' style='margin-right:18px'>{t}</a>" for k, t in ((n - 1, "Pagina precedente"), (n + 1, "Pagina successiva")) if 1 <= k <= pagine)
        scelte = "<option value=''>Tutte le taglie</option>" + "".join(f"<option value={k}{' selected' if k == taglia else ''}>{v}</option>" for k, v in TAGLIE.items())
        corpo = (f"<h1>I nostri cani</h1><form action=/cani><select name=taglia aria-label='Taglia'>{scelte}</select> <button>Filtra</button></form><p>{len(voci)} cani cercano casa</p>"
                 f"{_figurine(voci[(n - 1) * PER_PAGINA:n * PER_PAGINA])}<p>Pagina {n} di {pagine}</p><p>{giri}</p>")
    elif cane:
        nome, taglia, sesso, eta, adesso, prima, da, bambini, cani, gatti, parole = cane
        righe = (("Sesso", sesso), ("Età", eta), ("Taglia", taglia), ("Peso", f"{adesso} kg (all'arrivo erano {prima})"), ("È qui da", da), ("Con i bambini", bambini), ("Con gli altri cani", cani), ("Con i gatti", gatti))
        corpo = (f"<h1>{E(nome)}</h1><p>{E(parole)}</p>{TAVOLA}" + "".join(f"<tr><th align=left>{E(a)}</th><td>{E(b)}</td></tr>" for a, b in righe) + "</table><p><a href='/adottare'>Come si adotta</a></p><p><a href='/cani'>Torna a tutti i cani</a></p>")
    elif percorso == "/cerca":
        parole = _piano((chiesto.get("q") or [""])[0]).split()
        voci = [c for c in CANI if parole and all(x in _piano(c[0]) for x in parole)]
        corpo = f"<h1>Risultati</h1><p>{len(voci)} {'cane trovato' if len(voci) == 1 else 'cani trovati'}</p>{_figurine(voci)}"
    elif percorso == "/adottare":
        corpo = ("<h1>Come si adotta</h1><ol><li>Vieni a conoscerlo: ci si vede almeno due volte.</li><li>Veniamo noi a vedere la casa.</li><li>Lo porti via con il suo libretto e il suo guinzaglio.</li></ol>"
                 "<p>In ogni scheda c'è scritto con chi va d'accordo. Se una cosa non l'abbiamo ancora provata, lo diciamo.</p>")
    elif percorso == "/orari":
        corpo = "<h1>Orari</h1><p>Siamo aperti il mercoledì, il sabato e la domenica dalle 10 alle 13. Strada del Mulino 5.</p>"
    elif percorso == "/":
        corpo = ("<h1>Cercano casa</h1><p>Ventiquattro cani, ognuno con la sua scheda: quanto è grande, che carattere ha, con chi va d'accordo.</p><form action=/cerca><input name=q placeholder='Cerca per nome' aria-label='Cerca per nome'> <button>Cerca</button></form>"
                 "<p><a href='/cani'>Guarda tutti i cani</a></p>")
    else:
        corpo = NIENTE
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("canile-verdolini.test", "Canile Verdolini", canile)


# ---------------------------------------------------------------- il treno storico: il modulo guarda i dati solo quando arrivano, e se qualcosa non va lo rimanda indietro
CORSE = {"pm": ("lunedì 29 marzo 2027 (Pasquetta)", "mattina", "9:10"), "pp": ("lunedì 29 marzo 2027 (Pasquetta)", "pomeriggio", "14:40"), "am": ("domenica 25 aprile 2027", "mattina", "9:10"), "gm": ("mercoledì 2 giugno 2027", "mattina", "9:10")}
FERMATE = {"Verdolini Centrale": 0, "Borgo Vecchio": 14, "Borgo Nuovo": 21, "Fonte Chiara": 38, "Pian dei Tigli": 55}   # minuti dalla partenza
POSTI_TRENO, RIMANDATI = [], []


def azzera_treno():
    POSTI_TRENO.clear()
    RIMANDATI.clear()


def _corsa(k):
    giorno, quando, ora = CORSE[k]
    return f"{giorno}, {quando}, ore {ora}"


def _orario(k, fermata):
    h, m = map(int, CORSE[k][2].split(":"))
    m += FERMATE[fermata]
    return f"{h + m // 60}:{m % 60:02}"


def _eta(testo):
    return [int(x) for x in re.findall(r"\d+", testo)]


def _errori_treno(v):
    e = {}
    if len(v["nome"].split()) < 2:
        e["nome"] = "Scrivi il nome e il cognome."
    if not re.fullmatch(r"(?:\+|00)39[ .-]?\d[\d .-]{6,12}", v["telefono"]):
        e["telefono"] = "Il telefono va scritto con il prefisso dell'Italia davanti, cioè +39." if v["telefono"] else "Scrivi il telefono."
    if v["corsa"] not in CORSE:
        e["corsa"] = "Scegli il treno."
    if v["fermata"] not in FERMATE:
        e["fermata"] = "Scegli dove salite."
    if not re.fullmatch(r"[1-9]", v["adulti"]):
        e["adulti"] = "Scrivi quanti adulti siete, con una cifra."
    if not re.fullmatch(r"\d", v["ragazzi"] or "0"):
        e["ragazzi"] = "Scrivi quanti ragazzi siete, con una cifra."
    else:
        quanti, eta = int(v["ragazzi"] or 0), _eta(v["eta"])
        if any(x > 12 for x in eta):
            e["eta"] = "Chi ha 13 anni o più viaggia come adulto: va contato fra gli adulti."
        elif any(x < 4 for x in eta):
            e["eta"] = "I bambini fino a 3 anni viaggiano in braccio: non vanno contati."
        elif quanti != len(eta):
            e["eta"] = "Scrivi l'età di ogni ragazzo." if not eta else f"I ragazzi sono {quanti}, ma le età scritte sono {len(eta)}."
    return e


def _modulo_treno(v, e):
    def sotto(nome):
        return f"<div style='color:#b00020'>{E(e[nome])}</div>" if nome in e else ""

    def campo(nome, scritta):
        return f"<label for={nome}>{scritta}</label><input id={nome} name={nome} value=\"{E(v.get(nome, ''))}\"" + (" style='border:2px solid #b00020'" if nome in e else "") + ">" + sotto(nome)

    def tendina(nome, scritta, voci):
        scelte = "<option value=''>Scegli</option>" + "".join(f"<option value=\"{E(a)}\"{' selected' if v.get(nome) == a else ''}>{E(b)}</option>" for a, b in voci)
        return f"<label for={nome}>{scritta}</label><select id={nome} name={nome}>{scelte}</select>" + sotto(nome)
    avviso = ROSSO.format("<b>I posti non sono ancora prenotati.</b> Correggi quello che è segnato in rosso e manda di nuovo il modulo.") if e else ""
    return (f"<h1>Prenota i posti</h1><p>I posti si pagano in stazione, il giorno del viaggio.</p>{avviso}<form method=post action=/prenota novalidate>" + tendina("corsa", "Treno", [(k, _corsa(k)) for k in CORSE])
            + tendina("fermata", "Dove salite", [(f, f) for f in FERMATE]) + campo("adulti", "Adulti") + campo("ragazzi", "Ragazzi") + campo("eta", "Età dei ragazzi, separate da una virgola") + campo("nome", "Nome e cognome")
            + campo("telefono", "Telefono") + f"<p><label style='display:inline'><input type=checkbox name=novita{' checked' if v.get('novita') else ''}> Mandatemi le novità del treno storico</label></p><p><button>Prenota i posti</button></p></form>")


def treno(metodo, percorso, chiesto, dati):
    testa = _testata("#1f3d2b", "Treno Storico Verdolini", [("Home", "/"), ("Orari e fermate", "/orari"), ("Biglietti", "/biglietti"), ("Prenota", "/prenota")])
    if percorso == "/orari":
        corpo = "<h1>Orari e fermate</h1>" + "".join(f"<h2>{_corsa(k)}</h2>{TAVOLA}<tr><th>Fermata</th><th>Parte alle</th></tr>" + "".join(f"<tr><td>{f}</td><td>{_orario(k, f)}</td></tr>" for f in FERMATE) + "</table>" for k in CORSE)
    elif percorso == "/biglietti":
        corpo = ("<h1>Biglietti</h1><ul><li>Bambini fino a 3 anni: gratis, in braccio, non si prenotano.</li><li>Ragazzi da 4 a 12 anni: 8 euro.</li><li>Dai 13 anni in su: adulti, 16 euro.</li></ul>"
                 "<p>Il prezzo è lo stesso da tutte le fermate, andata e ritorno. Si paga in stazione.</p>")
    elif percorso == "/prenota" and metodo == "POST":
        v = {k: _uno(dati, k) for k in ("corsa", "fermata", "adulti", "ragazzi", "eta", "nome", "telefono", "novita")}
        errori = _errori_treno(v)
        if not errori:
            POSTI_TRENO.append(dict(v, adulti=int(v["adulti"]), ragazzi=int(v["ragazzi"] or 0), eta=_eta(v["eta"]), novita=bool(v["novita"]), numero=417 + len(POSTI_TRENO)))
            return "vai", f"/fatto?numero={POSTI_TRENO[-1]['numero']}"
        RIMANDATI.append((v, errori))
        corpo = _modulo_treno(v, errori)
    elif percorso == "/prenota":
        corpo = _modulo_treno({"novita": "on"}, {})
    elif percorso == "/fatto" and (p := next((x for x in POSTI_TRENO if str(x["numero"]) == (chiesto.get("numero") or [""])[0]), None)):
        eta = f" ({', '.join(map(str, p['eta']))} anni)" if p["eta"] else ""
        corpo = (f"<h1>Posti prenotati</h1><p>Prenotazione <b>TS-{p['numero']}</b>, a nome di {E(p['nome'])}.</p><p>{_corsa(p['corsa'])}; salite a {p['fermata']} alle {_orario(p['corsa'], p['fermata'])}.</p>"
                 f"<p>Adulti: {p['adulti']}. Ragazzi: {p['ragazzi']}{eta}.</p><p>Totale da pagare in stazione: {16 * p['adulti'] + 8 * p['ragazzi']} euro.</p>")
    elif percorso == "/":
        corpo = ("<h1>In carrozza, come cent'anni fa</h1><p>Una locomotiva a vapore, tre carrozze con le panche di legno e cinque fermate fino a Pian dei Tigli.</p><p><a href='/orari'>Guarda gli orari</a></p><p><a href='/biglietti'>Quanto costa</a></p>"
                 "<p><a href='/prenota'>Prenota i posti</a></p>")
    else:
        corpo = NIENTE
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("trenostorico-verdolini.test", "Treno Storico Verdolini", treno, azzera_treno)


# ---------------------------------------------------------------- i costumi: si apre la prenotazione col codice e il cognome, si cambia una cosa per volta, e vale solo quando si salva
COSTUMI = {"Pirata": (("4 anni", True), ("6 anni", True), ("8 anni", True), ("10 anni", True), ("12 anni", False)), "Fata dei boschi": (("4 anni", True), ("6 anni", True), ("8 anni", False), ("10 anni", True)),
           "Moschettiere": (("S", False), ("M", True), ("L", True), ("XL", True)), "Astronauta": (("6 anni", True), ("8 anni", True), ("10 anni", False)), "Dama antica": (("S", True), ("M", True), ("L", False)),
           "Apicoltore": (("8 anni", True), ("10 anni", True))}   # costume: (taglia, se ce n'e' ancora)
RITIRI = {"2027-02-02": ("martedì 2 febbraio 2027", True), "2027-02-03": ("mercoledì 3 febbraio 2027", True), "2027-02-04": ("giovedì 4 febbraio 2027", True), "2027-02-05": ("venerdì 5 febbraio 2027", False)}
PRENOTATI_ALL_INIZIO = {
    "CV-318": {"nome": "Sonia", "cognome": "Fiore", "telefono": "333 5550147", "costumi": [("Pirata", "8 anni"), ("Fata dei boschi", "6 anni"), ("Moschettiere", "M")], "ritiro": "2027-02-04", "annullata": False},
    "CV-381": {"nome": "Luca", "cognome": "Fiori", "telefono": "333 5550148", "costumi": [("Pirata", "8 anni"), ("Dama antica", "S")], "ritiro": "2027-02-04", "annullata": False}}
PRENOTATI, BOZZE = {}, {}
MOSSE = ("/prenotazione", "/taglia", "/usa-taglia", "/togli", "/giorno", "/usa-giorno", "/salva", "/lascia", "/annulla", "/annulla-davvero")


def _copia(p):
    return dict(p, costumi=list(p["costumi"]))


def azzera_costumi():
    PRENOTATI.clear()
    PRENOTATI.update({k: _copia(v) for k, v in PRENOTATI_ALL_INIZIO.items()})
    BOZZE.clear()


azzera_costumi()


def costumi(metodo, percorso, _chiesto, dati):
    testa = _testata("#6a1b5d", "Costumi Verdolini", [("Home", "/"), ("Catalogo", "/catalogo"), ("La tua prenotazione", "/prenotazione"), ("Come funziona", "/come")])
    codice, cognome, riga = re.sub(r"[^A-Z0-9]", "", _uno(dati, "codice").upper()), _uno(dati, "cognome"), _uno(dati, "riga")
    codice = re.sub(r"^CV(\d+)$", r"CV-\1", codice)
    vera = PRENOTATI.get(codice)
    if vera and _piano(vera["cognome"]) not in _piano(cognome).split():
        vera = None
    if percorso in MOSSE and vera and metodo == "POST":
        bozza = BOZZE.setdefault(codice, _copia(vera))   # quello che ha cambiato e non ha ancora salvato
        i = int(riga) if riga.isdigit() and int(riga) < len(bozza["costumi"]) else None

        def bottone(dove, scritta, **altro):
            return f"<form method=post action={dove} style='display:inline'>{_nascosti(codice=codice, cognome=cognome, **altro)}<button>{scritta}</button></form> "

        def elenco(p):
            return "<ul>" + "".join(f"<li>{E(c)}, {t}</li>" for c, t in p["costumi"]) + f"</ul><p>Ritiro: <b>{RITIRI[p['ritiro']][0]}</b></p>"

        def pagina(errore=""):
            righe = "".join(f"<tr><td>{E(c)}</td><td>{t}</td><td>{bottone('/taglia', 'Cambia taglia', riga=k)}{bottone('/togli', 'Togli', riga=k)}</td></tr>" for k, (c, t) in enumerate(bozza["costumi"]))
            cambiata = bozza != vera
            avviso = ("<div role=status style='background:#fff3cd;padding:12px;margin:14px 0'><b>Hai fatto delle modifiche.</b> Valgono solo quando le salvi.<p>" + bottone("/salva", "Salva le modifiche") + bottone("/lascia", "Lascia tutto com'era") + "</p></div>") if cambiata else ""
            return (f"<h1>Prenotazione {codice}</h1><p>{vera['nome']} {vera['cognome']}, telefono {vera['telefono']}</p>{ROSSO.format(errore) if errore else ''}{TAVOLA}<tr><th>Costume</th><th>Taglia</th><th></th></tr>{righe}</table>"
                    f"<p>Ritiro: <b>{RITIRI[bozza['ritiro']][0]}</b> {bottone('/giorno', 'Cambia giorno')}</p><p>Riconsegna: mercoledì 10 febbraio 2027</p>{avviso}<p>{bottone('/annulla', 'Annulla la prenotazione')}</p>")
        if vera["annullata"]:
            corpo = f"<h1>Prenotazione {codice}</h1><p><b>Questa prenotazione è stata annullata.</b></p>"
        elif percorso == "/taglia" and i is not None:
            costume, taglia = bozza["costumi"][i]
            scelte = "".join(f"<p><label style='display:inline'><input type=radio name=taglia value='{t}'{' checked' if t == taglia else ''}{'' if resta else ' disabled'}> {t}{'' if resta else ' - finita'}</label></p>" for t, resta in COSTUMI[costume])
            corpo = f"<h1>{E(costume)}: che taglia ti serve?</h1><form method=post action=/usa-taglia>{_nascosti(codice=codice, cognome=cognome, riga=i)}{scelte}<p><button>Usa questa taglia</button></p></form><p>{bottone('/prenotazione', 'Torna indietro')}</p>"
        elif percorso == "/usa-taglia" and i is not None:
            costume, nuova = bozza["costumi"][i][0], _uno(dati, "taglia")
            resta = dict(COSTUMI[costume]).get(nuova)
            if resta:
                bozza["costumi"][i] = (costume, nuova)
            corpo = pagina("" if resta else "Quella taglia non c'è.")
        elif percorso == "/togli" and i is not None:
            solo = len(bozza["costumi"]) == 1
            if not solo:
                del bozza["costumi"][i]
            corpo = pagina("Resta un costume solo: per toglierlo annulla la prenotazione." if solo else "")
        elif percorso == "/giorno":
            scelte = "".join(f"<option value={k}{' selected' if k == bozza['ritiro'] else ''}{'' if posto else ' disabled'}>{come}{'' if posto else ' - completo'}</option>" for k, (come, posto) in RITIRI.items())
            corpo = (f"<h1>Quando vieni a ritirarli?</h1><form method=post action=/usa-giorno>{_nascosti(codice=codice, cognome=cognome)}<label for=quando>Giorno del ritiro</label><select id=quando name=quando>{scelte}</select>"
                     f"<p><button>Usa questo giorno</button></p></form><p>{bottone('/prenotazione', 'Torna indietro')}</p>")
        elif percorso == "/usa-giorno":
            va = RITIRI.get(_uno(dati, "quando"), ("", False))[1]
            if va:
                bozza["ritiro"] = _uno(dati, "quando")
            corpo = pagina("" if va else "Quel giorno siamo al completo: scegline un altro.")
        elif percorso == "/salva":
            vera.update(_copia(bozza))
            corpo = f"<h1>Modifiche salvate</h1><p>La prenotazione {codice} adesso è così:</p>{elenco(vera)}"
        elif percorso == "/annulla":
            corpo = f"<h1>Annullare la prenotazione {codice}?</h1>{elenco(vera)}<p>I costumi tornano liberi per gli altri.</p>{bottone('/annulla-davvero', 'Sì, annulla tutto')}{bottone('/prenotazione', 'No, torna indietro')}"
        elif percorso == "/annulla-davvero":
            vera["annullata"] = True
            corpo = f"<h1>Prenotazione annullata</h1><p>La prenotazione {codice} non c'è più.</p>"
        else:
            if percorso == "/lascia":
                bozza = BOZZE[codice] = _copia(vera)
            corpo = pagina()
    elif percorso in MOSSE:
        corpo = ("<h1>La tua prenotazione</h1>" + (ROSSO.format("Non troviamo questa prenotazione: controlla il codice e il cognome.") if metodo == "POST" else "") + "<p>Per vederla o cambiarla servono il codice e il cognome.</p>"
                 "<form method=post action=/prenotazione><label for=codice>Codice</label><input id=codice name=codice required><label for=cognome>Cognome</label><input id=cognome name=cognome required><p><button>Apri la prenotazione</button></p></form>")
    elif percorso == "/catalogo":
        corpo = "<h1>Catalogo</h1><div class=carte>" + "".join(f"<div class=carta><b>{c}</b><p>{', '.join(t + ('' if resta else ' (finita)') for t, resta in tt)}</p></div>" for c, tt in COSTUMI.items()) + "</div><p>Per una prenotazione nuova passa in negozio.</p>"
    elif percorso == "/come":
        corpo = "<h1>Come funziona</h1><p>I costumi si ritirano in negozio nella settimana di Carnevale e si riportano entro mercoledì 10 febbraio. Le taglie e il giorno del ritiro si possono cambiare dalla pagina della prenotazione.</p>"
    elif percorso == "/":
        corpo = "<h1>Carnevale senza cucire</h1><p>Costumi a noleggio per grandi e piccoli.</p><p><a href='/prenotazione'>Vedi o cambia una prenotazione</a></p><p><a href='/catalogo'>Sfoglia il catalogo</a></p>"
    else:
        corpo = NIENTE
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("costumi-verdolini.test", "Costumi Verdolini", costumi, azzera_costumi)
