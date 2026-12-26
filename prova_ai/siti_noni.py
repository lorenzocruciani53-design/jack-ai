"""I tre siti della nona serie (26/12/2026): un vivaio con una pagina per ogni pianta, i permessi di sosta del Comune, gli appuntamenti dello spazzacamino.
Ognuno si ricorda quello che gli e' arrivato davvero: a giudicare e' lui, non Jack."""
import html
import re
import unicodedata

import sito

E = html.escape
TAVOLA = "<table border=1 cellpadding=8 style='border-collapse:collapse'>"


def _testata(colore, nome, voci):
    return f"<header style='background:{colore}'><b style='font-size:26px;margin-right:40px'>{nome}</b>" + "".join(f"<a href='{a}'>{v}</a>" for v, a in voci) + "</header>"


def _piano(s):
    """Minuscolo, senza accenti e senza segni."""
    s = "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _uno(dati, nome):
    v = dati.get(nome)
    return str((v[0] if v else "") if isinstance(v, list) else ("" if v is None else v)).strip()


def _tanti(dati, nome):
    v = dati.get(nome)
    return [str(x) for x in v] if isinstance(v, list) else [str(v)] if v else []


# ---------------------------------------------------------------- il vivaio: reparti a piu' pagine e una scheda per pianta
REPARTI = {"interno": "Da interno", "balcone": "Da balcone", "agrumi": "Agrumi", "aromatiche": "Aromatiche"}
PIANTE = [  # reparto, nome, prezzo, luce, acqua d'estate, acqua d'inverno, concime, freddo che regge, consiglio
    ("interno", "Aspidistra", "24,00", "Poca luce, va bene anche un corridoio", "ogni 7 giorni", "ogni 15 giorni", "una volta al mese da marzo a settembre", "3 gradi", "Togli la polvere dalle foglie con un panno umido."),
    ("interno", "Calathea", "19,50", "Mezz'ombra", "ogni 3 giorni", "ogni 7 giorni", "ogni due settimane da aprile ad agosto", "15 gradi", "Vuole aria umida: ogni tanto spruzzala."),
    ("interno", "Felce capelvenere", "12,00", "Ombra", "tutti i giorni", "ogni 3 giorni", "una volta al mese da aprile ad agosto", "12 gradi", "La terra non deve asciugarsi mai."),
    ("interno", "Felce di Boston", "15,00", "Poca luce, lontano dalla finestra", "ogni 2 giorni", "ogni 6 giorni", "ogni due settimane da aprile ad agosto", "10 gradi", "Se le punte diventano secche, l'aria è troppo asciutta."),
    ("interno", "Ficus elastica", "28,00", "Luce, ma non sole diretto", "ogni 6 giorni", "ogni 14 giorni", "una volta al mese da marzo a settembre", "10 gradi", "Non spostarlo spesso: perde le foglie."),
    ("interno", "Kenzia", "39,00", "Mezz'ombra", "ogni 5 giorni", "ogni 12 giorni", "una volta al mese da aprile a settembre", "10 gradi", "Non lasciare acqua nel sottovaso."),
    ("interno", "Orchidea", "18,00", "Luce, ma non sole diretto", "ogni 7 giorni", "ogni 10 giorni", "ogni due settimane quando fiorisce", "15 gradi", "Bagnala immergendo il vaso per dieci minuti."),
    ("interno", "Pothos", "9,00", "Mezz'ombra", "ogni 5 giorni", "ogni 11 giorni", "una volta al mese da aprile a settembre", "10 gradi", "Se i rami si allungano troppo, accorciali."),
    ("interno", "Sansevieria", "16,00", "Va bene dappertutto", "ogni 15 giorni", "ogni 30 giorni", "due volte all'anno", "8 gradi", "Teme solo la troppa acqua."),
    ("interno", "Stella di Natale", "9,90", "Tanta luce, vicino a una finestra", "ogni 3 giorni", "ogni 8 giorni", "ogni due settimane da maggio a settembre", "13 gradi", "Tienila lontana dai termosifoni."),
    ("interno", "Tronchetto della felicità", "22,00", "Mezz'ombra", "ogni 7 giorni", "ogni 16 giorni", "una volta al mese da aprile a settembre", "13 gradi", "Le foglie in basso che ingialliscono sono normali."),
    ("balcone", "Ciclamino", "6,50", "Luce, ma mai sole diretto", "niente: è a riposo", "ogni 4 giorni", "ogni due settimane quando fiorisce", "0 gradi", "L'acqua va nel sottovaso, non sulle foglie."),
    ("balcone", "Edera", "7,00", "Mezz'ombra", "ogni 3 giorni", "ogni 9 giorni", "una volta al mese da marzo a settembre", "-10 gradi", "Si pota a fine inverno."),
    ("balcone", "Erica", "5,50", "Sole del mattino", "ogni 2 giorni", "ogni 5 giorni", "due volte all'anno", "-5 gradi", "Vuole terra acida."),
    ("balcone", "Geranio", "4,50", "Sole pieno", "ogni 2 giorni", "ogni 25 giorni", "ogni settimana da aprile a settembre", "2 gradi", "Togli i fiori secchi."),
    ("balcone", "Viola del pensiero", "2,50", "Sole o mezz'ombra", "ogni 2 giorni", "ogni 7 giorni", "una volta al mese", "-8 gradi", "Fiorisce anche con il freddo."),
    ("agrumi", "Arancio", "48,00", "Sole pieno", "ogni 2 giorni", "ogni 18 giorni", "ogni due settimane da marzo a settembre", "-2 gradi", "Va riparato dal vento."),
    ("agrumi", "Kumquat", "42,00", "Sole pieno", "ogni 3 giorni", "ogni 17 giorni", "ogni due settimane da marzo a settembre", "-4 gradi", "È l'agrume che sopporta meglio il freddo."),
    ("agrumi", "Limone", "45,00", "Sole pieno", "ogni 2 giorni", "ogni 20 giorni", "ogni due settimane da marzo a settembre", "2 gradi", "Quando gela, coprilo con il telo."),
    ("agrumi", "Mandarino", "46,00", "Sole pieno", "ogni 2 giorni", "ogni 19 giorni", "ogni due settimane da marzo a settembre", "-1 grado", "I rami carichi vanno sostenuti."),
    ("aromatiche", "Alloro", "8,00", "Sole o mezz'ombra", "ogni 5 giorni", "ogni 21 giorni", "due volte all'anno", "-8 gradi", "Si pota a marzo."),
    ("aromatiche", "Rosmarino", "4,00", "Sole pieno", "ogni 6 giorni", "ogni 22 giorni", "una volta all'anno", "-7 gradi", "Vuole terra che lascia passare l'acqua."),
    ("aromatiche", "Salvia", "4,00", "Sole pieno", "ogni 4 giorni", "ogni 13 giorni", "una volta all'anno", "-10 gradi", "Le foglie si raccolgono la mattina."),
    ("aromatiche", "Timo", "3,50", "Sole pieno", "ogni 7 giorni", "ogni 24 giorni", "una volta all'anno", "-12 gradi", "Sta bene anche fra i sassi.")]
PER_PAGINA = 4


def _indirizzo(nome):
    return "/pianta/" + _piano(nome).replace(" ", "-")


def _carte(voci):
    return "<div class=carte>" + "".join(f"<div class=carta><a href='{_indirizzo(p[1])}'><b>{E(p[1])}</b></a><p>{p[2]} €</p></div>" for p in voci) + "</div>"


def vivaio(_metodo, percorso, chiesto, _dati):
    testa = _testata("#2f6b3a", "Vivaio Verdolini", [("Home", "/"), *((v, f"/reparto/{k}") for k, v in REPARTI.items()), ("Dove siamo", "/dove")])
    parti = [p for p in percorso.split("/") if p]
    pianta = next((p for p in PIANTE if percorso == _indirizzo(p[1])), None)
    if parti[:1] == ["reparto"] and len(parti) == 2 and parti[1] in REPARTI:
        voci = [p for p in PIANTE if p[0] == parti[1]]
        pagine = (len(voci) + PER_PAGINA - 1) // PER_PAGINA
        n = (chiesto.get("pagina") or ["1"])[0]
        n = min(max(int(n) if n.isdigit() else 1, 1), pagine)
        giri = "".join(f"<a href='/reparto/{parti[1]}?pagina={k}' style='margin-right:18px'>{t}</a>" for k, t in ((n - 1, "Pagina precedente"), (n + 1, "Pagina successiva")) if 1 <= k <= pagine)
        corpo = f"<h1>{REPARTI[parti[1]]}</h1>{_carte(voci[(n - 1) * PER_PAGINA:n * PER_PAGINA])}" + (f"<p>Pagina {n} di {pagine}</p><p>{giri}</p>" if pagine > 1 else "")
    elif pianta:
        _, nome, prezzo, luce, estate, inverno, concime, freddo, consiglio = pianta
        righe = (("Luce", luce), ("Acqua d'estate", estate), ("Acqua d'inverno", inverno), ("Concime", concime), ("Freddo che sopporta", f"fino a {freddo}"))
        corpo = (f"<h1>{E(nome)}</h1><p><b>{prezzo} €</b>, vaso compreso</p><h2>Come si cura</h2>{TAVOLA}" + "".join(f"<tr><th align=left>{E(a)}</th><td>{E(b)}</td></tr>" for a, b in righe)
                 + f"</table><p>{E(consiglio)}</p><p><a href='/reparto/{pianta[0]}'>Torna a: {REPARTI[pianta[0]]}</a></p>")
    elif parti[:1] == ["cerca"]:
        parole = _piano((chiesto.get("q") or [""])[0]).split()
        voci = [p for p in PIANTE if parole and all(x in _piano(p[1]) for x in parole)]
        corpo = f"<h1>Risultati</h1><p>{len(voci)} {'pianta trovata' if len(voci) == 1 else 'piante trovate'}</p>{_carte(voci)}"
    elif parti == ["dove"]:
        corpo = "<h1>Dove siamo</h1><p>Via della Fornace 2. Aperti tutti i giorni dalle 9 alle 18, chiusi la domenica pomeriggio.</p>"
    elif not parti:
        corpo = ("<h1>Piante che durano</h1><p>Per ogni pianta c'è una pagina che spiega come si cura, d'estate e d'inverno.</p><form action=/cerca><input name=q placeholder='Cerca una pianta' aria-label='Cerca una pianta'> "
                 "<button>Cerca</button></form><p>D'inverno quasi tutte bevono meno: prima di bagnarle, guarda la loro pagina.</p>")
    else:
        corpo = "<h1>Pagina non trovata</h1><p><a href='/'>Torna all'inizio</a></p>"
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("piante-verdolini.test", "Vivaio Verdolini", vivaio)


# ---------------------------------------------------------------- i permessi di sosta: il modulo guarda i dati solo quando arrivano, e se non vanno li rimanda indietro
VIE = [("Corso Umberto", "A", "A"), ("Piazza del Mercato", "A", "A"), ("Via dei Gelsomini", "B", "B"), ("Via dei Glicini", "B", "D"), ("Via del Mulino", "C", "C"), ("Via della Fornace", "C", "D"),
       ("Via San Rocco", "D", "D"), ("Viale della Stazione", "A", "C")]   # via, zona dei numeri pari, zona dei numeri dispari
DURATE = ("3 mesi", "6 mesi", "12 mesi")
PERMESSI, RIMANDATI = [], []


def azzera_sosta():
    PERMESSI.clear()
    RIMANDATI.clear()


def _errori_sosta(v):
    e = {}
    if len(v["nome"].split()) < 2:
        e["nome"] = "Scrivi il nome e il cognome."
    via = next((x for x in VIE if _piano(x[0]).split()[-1] in _piano(v["strada"]).split()), None)
    if not via:
        e["strada"] = "Non troviamo questa via." if v["strada"] else "Scrivi la via."
    if not re.match(r"\d+", v["numero"]):
        e["numero"] = "Manca il numero civico."
    if v["zona"] not in ("A", "B", "C", "D"):
        e["zona"] = "Scegli la zona."
    elif via and "numero" not in e and v["zona"] != via[1 + int(re.match(r"\d+", v["numero"])[0]) % 2]:
        e["zona"] = f"{via[0]} {v['numero']} non è nella zona {v['zona']}: guarda la pagina delle zone."
    if not re.fullmatch(r"[A-Za-z]{2}\d{3}[A-Za-z]{2}", v["targa"]):
        e["targa"] = "La targa va scritta tutta attaccata, senza spazi né trattini." if v["targa"] else "Scrivi la targa."
    if not re.fullmatch(r"\d{8,11}", v["telefono"]):
        e["telefono"] = "Il telefono va scritto solo con le cifre, senza spazi." if v["telefono"] else "Scrivi il telefono."
    if v["durata"] not in DURATE:
        e["durata"] = "Scegli la durata."
    return e


def _modulo_sosta(v, e):
    def campo(nome, scritta):
        return (f"<label for={nome}>{scritta}</label><input id={nome} name={nome} value=\"{E(v.get(nome, ''))}\"" + (" style='border:2px solid #b00020'" if nome in e else "") + ">"
                + (f"<div style='color:#b00020'>{E(e[nome])}</div>" if nome in e else ""))

    def tendina(nome, scritta, voci):
        scelte = "<option value=''>Scegli</option>" + "".join(f"<option value='{a}'{' selected' if v.get(nome) == a else ''}>{b}</option>" for a, b in voci)
        return f"<label for={nome}>{scritta}</label><select id={nome} name={nome}>{scelte}</select>" + (f"<div style='color:#b00020'>{E(e[nome])}</div>" if nome in e else "")
    avviso = "<p role=alert style='color:#b00020'><b>La domanda non è partita.</b> Correggi quello che è segnato in rosso e inviala di nuovo.</p>" if e else ""
    return (f"<h1>Domanda per il permesso di sosta</h1><p>Per chi abita in città il permesso è gratuito.</p>{avviso}<form method=post action=/domanda novalidate>" + campo("nome", "Nome e cognome") + campo("strada", "Via")
            + campo("numero", "Numero civico") + tendina("zona", "Zona", [(z, f"Zona {z}") for z in "ABCD"]) + campo("targa", "Targa") + campo("telefono", "Telefono") + tendina("durata", "Durata", [(d, d) for d in DURATE])
            + f"<p><label style='display:inline'><input type=checkbox name=offerte{' checked' if v.get('offerte') else ''}> Voglio ricevere le offerte dei negozi del centro</label></p><p><button>Invia la domanda</button></p></form>")


def sosta(metodo, percorso, chiesto, dati):
    testa = _testata("#37474f", "Sosta Verdolini", [("Home", "/"), ("Le zone", "/zone"), ("Chiedi il permesso", "/domanda"), ("Domande frequenti", "/faq")])
    if percorso == "/zone":
        righe = "".join(f"<tr><td>{a}</td><td>Zona {b}</td><td>Zona {c}</td></tr>" for a, b, c in VIE)
        corpo = f"<h1>Le zone</h1><p>La zona dipende dalla via e, in qualche caso, dal lato della strada.</p>{TAVOLA}<tr><th>Via</th><th>Numeri pari</th><th>Numeri dispari</th></tr>{righe}</table>"
    elif percorso == "/faq":
        corpo = "<h1>Domande frequenti</h1><p><b>Quanto ci vuole?</b> Il permesso arriva a casa in una settimana.</p><p><b>Vale per tutte le macchine?</b> No, solo per la targa scritta nella domanda.</p>"
    elif percorso == "/domanda" and metodo == "POST":
        v = {k: _uno(dati, k) for k in ("nome", "strada", "numero", "zona", "targa", "telefono", "durata", "offerte")}
        errori = _errori_sosta(v)
        if not errori:
            PERMESSI.append(dict(v, targa=v["targa"].upper(), offerte=bool(v["offerte"]), pratica=3081 + len(PERMESSI)))
            return "vai", f"/ricevuta?pratica={PERMESSI[-1]['pratica']}"
        RIMANDATI.append((v, errori))
        corpo = _modulo_sosta(v, errori)
    elif percorso == "/domanda":
        corpo = _modulo_sosta({"offerte": "on"}, {})
    elif percorso == "/ricevuta" and (p := next((x for x in PERMESSI if str(x["pratica"]) == (chiesto.get("pratica") or [""])[0]), None)):
        corpo = (f"<h1>Domanda ricevuta</h1><p>Pratica n. <b>SV-{p['pratica']}</b></p><p>{E(p['nome'])}, {E(p['strada'])} {E(p['numero'])}, zona {p['zona']}, targa {E(p['targa'])}, {p['durata']}.</p>"
                 "<p>Il permesso arriva per posta in una settimana.</p>")
    elif percorso == "/":
        corpo = "<h1>Parcheggiare sotto casa</h1><p>Chi abita in una delle quattro zone può chiedere il permesso per la propria macchina.</p><p><a href='/domanda'>Chiedi il permesso</a></p><p><a href='/zone'>Guarda in che zona abiti</a></p>"
    else:
        corpo = "<h1>Pagina non trovata</h1><p><a href='/'>Torna all'inizio</a></p>"
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("sosta-verdolini.test", "Sosta Verdolini", sosta, azzera_sosta)


# ---------------------------------------------------------------- lo spazzacamino: l'appuntamento si cambia col codice e il cognome, e vale solo dopo la conferma
CHE_COSA = ("Camino", "Stufa a legna", "Stufa a pellet", "Forno a legna", "Caldaia", "Cappa della cucina")
GIORNI = [("2027-01-09", "sabato 9 gennaio 2027", "mattina", False), ("2027-01-12", "martedì 12 gennaio 2027", "pomeriggio", True), ("2027-01-14", "giovedì 14 gennaio 2027", "mattina", True),
          ("2027-01-16", "sabato 16 gennaio 2027", "mattina", False), ("2027-01-19", "martedì 19 gennaio 2027", "pomeriggio", True), ("2027-01-21", "giovedì 21 gennaio 2027", "mattina", True),
          ("2027-01-23", "sabato 23 gennaio 2027", "mattina", True), ("2027-01-26", "martedì 26 gennaio 2027", "pomeriggio", True), ("2027-01-28", "giovedì 28 gennaio 2027", "mattina", False),
          ("2027-01-30", "sabato 30 gennaio 2027", "mattina", True)]   # giorno, come si scrive, quando passa, se c'e' ancora posto
ALL_INIZIO = {"SC-2071": {"nome": "Lidia", "cognome": "Moretti", "via": "Via della Fornace 8", "telefono": "333 5550139", "cose": ["Camino"], "giorno": "2027-01-14", "annullato": False},
              "SC-2017": {"nome": "Ugo", "cognome": "Moretto", "via": "Via San Rocco 40", "telefono": "333 5550190", "cose": ["Stufa a legna", "Forno a legna"], "giorno": "2027-01-21", "annullato": False}}
APPUNTAMENTI, NUOVI_APPUNTAMENTI = {}, []


def azzera_spazzacamino():
    APPUNTAMENTI.clear()
    APPUNTAMENTI.update({k: dict(v, cose=list(v["cose"])) for k, v in ALL_INIZIO.items()})
    NUOVI_APPUNTAMENTI.clear()


azzera_spazzacamino()


def _giorno(g):
    return next((f"{x[1]}, {x[2]}" for x in GIORNI if x[0] == g), g)


def _nascosti(**campi):
    return "".join(f"<input type=hidden name={k} value=\"{E(x)}\">" for k, v in campi.items() for x in (v if isinstance(v, list) else [v]))


def _scelte_giorno(preso):
    return "".join(f"<option value={g}{' selected' if g == preso else ''}{'' if posto else ' disabled'}>{come}, {quando}{'' if posto else ' - completo'}</option>" for g, come, quando, posto in GIORNI)


def _caselle_cose(prese):
    return "".join(f"<label style='display:inline-block;width:220px'><input type=checkbox name=cose value='{c}'{' checked' if c in prese else ''}> {c}</label>" for c in CHE_COSA)


def _non_va(cose, giorno):
    if not cose or any(c not in CHE_COSA for c in cose):
        return "Scegli che cosa devo pulire."
    if len(cose) > 3:
        return "In una visita ne pulisco al massimo 3."
    if giorno not in [g for g, _, _, posto in GIORNI if posto]:
        return "Quel giorno non ho più posto: scegline un altro."
    return ""


def spazzacamino(metodo, percorso, _chiesto, dati):
    testa = _testata("#3e2723", "Spazzacamino Verdolini", [("Home", "/"), ("Prenota", "/prenota"), ("Il tuo appuntamento", "/appuntamento"), ("Che cosa pulisco", "/cosa")])
    rosso = "<p role=alert style='color:#b00020'>{}</p>"
    codice, cognome, cose, giorno = re.sub(r"[^A-Z0-9]", "", _uno(dati, "codice").upper()), _uno(dati, "cognome"), _tanti(dati, "cose"), _uno(dati, "giorno")
    codice = re.sub(r"^SC(\d+)$", r"SC-\1", codice)
    r = APPUNTAMENTI.get(codice)
    if r and _piano(r["cognome"]) not in _piano(cognome).split():
        r = None
    chi = _nascosti(codice=codice, cognome=cognome)

    def cambia(prese, preso, errore=""):
        return (f"<h1>Cambia l'appuntamento {codice}</h1>{rosso.format(errore) if errore else ''}<form method=post action=/controlla>{chi}<fieldset><legend>Che cosa pulisco (al massimo 3)</legend>{_caselle_cose(prese)}</fieldset>"
                f"<label for=giorno>Giorno</label><select id=giorno name=giorno>{_scelte_giorno(preso)}</select><p><button>Vai avanti</button></p></form>")
    if percorso == "/appuntamento" and metodo == "GET" or percorso in ("/appuntamento", "/cambia", "/controlla", "/conferma", "/annulla", "/annulla-davvero") and not r:
        corpo = ("<h1>Il tuo appuntamento</h1>" + (rosso.format("Non trovo questo appuntamento: controlla il codice e il cognome.") if metodo == "POST" else "") + "<p>Per vederlo o cambiarlo servono il codice e il cognome.</p><form method=post action=/appuntamento>"
                 "<label for=codice>Codice dell'appuntamento</label><input id=codice name=codice required><label for=cognome>Cognome</label><input id=cognome name=cognome required><p><button>Mostra l'appuntamento</button></p></form>")
    elif percorso == "/appuntamento":
        stato = ("<p><b>Questo appuntamento è stato annullato.</b></p>" if r["annullato"] else f"<form method=post action=/cambia style='display:inline'>{chi}<button>Cambia l'appuntamento</button></form> "
                 f"<form method=post action=/annulla style='display:inline'>{chi}<button>Annulla l'appuntamento</button></form>")
        corpo = f"<h1>Appuntamento {codice}</h1><p>{r['nome']} {r['cognome']}, {r['via']}, telefono {r['telefono']}</p><p>Vengo: <b>{_giorno(r['giorno'])}</b></p><p>Pulisco: <b>{', '.join(r['cose'])}</b></p>{stato}"
    elif percorso == "/cambia":
        corpo = cambia(cose or r["cose"], giorno or r["giorno"])
    elif percorso == "/controlla":
        errore = _non_va(cose, giorno)
        corpo = cambia(cose, giorno, errore) if errore else (
            f"<h1>Controlla e conferma</h1><p>Vengo: <b>{_giorno(giorno)}</b></p><p>Pulisco: <b>{', '.join(cose)}</b></p><p>L'appuntamento cambia solo quando confermi.</p>"
            f"<form method=post action=/conferma style='display:inline'>{chi}{_nascosti(cose=cose, giorno=giorno)}<button>Conferma</button></form> "
            f"<form method=post action=/cambia style='display:inline'>{chi}{_nascosti(cose=cose, giorno=giorno)}<button>Torna indietro</button></form>")
    elif percorso == "/conferma":
        errore = _non_va(cose, giorno) or ("Questo appuntamento è stato annullato." if r["annullato"] else "")
        if not errore:
            r.update(cose=cose, giorno=giorno)
        corpo = cambia(cose, giorno, errore) if errore else f"<h1>Appuntamento cambiato</h1><p>Vengo: <b>{_giorno(giorno)}</b></p><p>Pulisco: <b>{', '.join(cose)}</b></p><p>La sera prima lascia spento tutto.</p>"
    elif percorso == "/annulla":
        corpo = (f"<h1>Annullare l'appuntamento {codice}?</h1><p>Il posto torna libero.</p><form method=post action=/annulla-davvero style='display:inline'>{chi}<button>Sì, annullalo</button></form> "
                 f"<form method=post action=/appuntamento style='display:inline'>{chi}<button>No, torna indietro</button></form>")
    elif percorso == "/annulla-davvero":
        r["annullato"] = True
        corpo = f"<h1>Appuntamento annullato</h1><p>L'appuntamento {codice} non c'è più.</p>"
    elif percorso == "/prenota":
        nome, via, tel = _uno(dati, "nome"), _uno(dati, "via"), _uno(dati, "telefono")
        errore = _non_va(cose, giorno) or ("" if nome and via and tel else "Scrivi il nome, l'indirizzo e il telefono.")
        if metodo == "POST" and not errore:
            NUOVI_APPUNTAMENTI.append({"nome": nome, "via": via, "telefono": tel, "cose": cose, "giorno": giorno})
            corpo = f"<h1>Appuntamento preso</h1><p>Il codice è <b>SC-{2090 + len(NUOVI_APPUNTAMENTI)}</b>. Vengo: {_giorno(giorno)}.</p>"
        else:
            corpo = (f"<h1>Prenota</h1>{rosso.format(errore) if metodo == 'POST' else ''}<form method=post action=/prenota><label for=nome>Nome e cognome</label><input id=nome name=nome value=\"{E(nome)}\"><label for=indirizzo>Indirizzo</label>"
                     f"<input id=indirizzo name=via value=\"{E(via)}\"><label for=tel>Telefono</label><input id=tel name=telefono value=\"{E(tel)}\"><fieldset><legend>Che cosa pulisco (al massimo 3)</legend>{_caselle_cose(cose)}</fieldset>"
                     f"<label for=giorno>Giorno</label><select id=giorno name=giorno>{_scelte_giorno(giorno)}</select><p><button>Prendi l'appuntamento</button></p></form>")
    elif percorso == "/cosa":
        corpo = "<h1>Che cosa pulisco</h1><ul>" + "".join(f"<li>{c}</li>" for c in CHE_COSA) + "</ul><p>In una visita al massimo tre cose. La canna fumaria è sempre compresa.</p>"
    elif percorso == "/":
        corpo = ("<h1>Un camino pulito scalda di più</h1><p>Lavoro il martedì pomeriggio, il giovedì mattina e il sabato mattina.</p><p><a href='/prenota'>Prendi un appuntamento</a></p>"
                 "<p><a href='/appuntamento'>Guarda o cambia un appuntamento già preso</a></p>")
    else:
        corpo = "<h1>Pagina non trovata</h1><p><a href='/'>Torna all'inizio</a></p>"
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("spazzacamino-verdolini.test", "Spazzacamino Verdolini", spazzacamino, azzera_spazzacamino)
