"""I siti degli ottavi: cinque, fatti come quelli veri di un paese (moduli semplici, pagine che rimandano ad altre pagine). Segnano quello che arriva davvero.
Funzionano senza JavaScript: ogni modulo e' un modulo normale, e quando il sito rifiuta un dato lo scrive nella pagina."""
import copy
import datetime
import html
import re

import sito

ROSSO = "style='border:2px solid #b3261e;background:#fdecea;color:#8c1d18;padding:10px 20px;border-radius:8px;font-family:sans-serif'"
VERDE = "style='border:2px solid #1b6e3c;background:#e8f5ec;color:#14532d;padding:10px 20px;border-radius:8px;font-family:sans-serif'"
TABELLA = "border=1 cellpadding=8 style='border-collapse:collapse'"
NON_TROVATA = "<h1>Pagina non trovata</h1><p>Questa pagina non c'è. <a href='/'>Torna all'inizio</a></p>"


def _testa(colore, nome, voci):
    return f"<header style='background:{colore}'><b style='font-size:26px;margin-right:40px'>{nome}</b>" + "".join(f"<a href='{dove}'>{voce}</a>" for voce, dove in voci) + "</header>"


def _uno(d, nome):
    """Un campo solo di quelli arrivati, che venga dall'indirizzo ({nome: [valori]}) o dal modulo ({nome: valore})."""
    v = d.get(nome, "")
    return str((v[0] if v else "") if isinstance(v, list) else v or "").strip()


def _tanti(d, nome):
    v = d.get(nome, [])
    return [str(x) for x in v] if isinstance(v, list) else [str(v)] if v else []


def _slug(nome):
    return re.sub(r"[^a-z0-9]+", "-", nome.lower()).strip("-")


# ---------------------------------------------------------------- 1. le scuole superiori della zona
SCUOLE = [  # nome, paese, via, ore alla settimana in prima, lingue, open day, contributo volontario
    ("Istituto tecnico Ponte Nuovo", "Pontelungo", "via della Stazione 40", 32, "inglese e tedesco", "sabato 9 gennaio 2027, ore 9:30", 80),
    ("Liceo scientifico del Colle", "Borgo Alto", "viale dei Cedri 2", 27, "inglese", "sabato 16 gennaio 2027, ore 15:00", 100),
    ("Liceo classico Torre Vecchia", "Castel Fiorito", "piazza della Torre 6", 27, "inglese", "venerdì 15 gennaio 2027, ore 17:30", 90),
    ("Istituto professionale Le Officine", "Pontelungo", "via dei Fabbri 11", 32, "inglese", "giovedì 21 gennaio 2027, ore 15:30", 60),
    ("Liceo artistico La Fornace", "San Martino", "via della Fornace 18", 34, "inglese e francese", "sabato 23 gennaio 2027, ore 10:00 (quello del 16 gennaio è stato annullato)", 140),
    ("Istituto agrario Le Querce", "Rivabella", "strada del Mulino 5", 32, "inglese", "sabato 30 gennaio 2027, ore 9:00", 75),
    ("Liceo linguistico Porta Marina", "Rivabella", "lungomare Nord 31", 27, "inglese, spagnolo e tedesco", "domenica 17 gennaio 2027, ore 10:30", 95),
    ("Istituto alberghiero Il Casale", "Castel Fiorito", "via dell'Olmo 3", 32, "inglese e francese", "venerdì 22 gennaio 2027, ore 16:00", 130),
    ("Liceo musicale Il Pentagramma", "San Martino", "via del Teatro 9", 32, "inglese", "giovedì 14 gennaio 2027, ore 16:45", 120)]
PER_PAGINA = 5


def dopolamedia(metodo, percorso, chiesto, dati):
    testa = _testa("#5b3a8c", "Dopo la media", [("Home", "/"), ("Le scuole", "/scuole"), ("Come ci si iscrive", "/iscrizioni"), ("Chi siamo", "/chi-siamo")])
    parti = [p for p in percorso.split("/") if p]
    if not parti:
        corpo = ("<h1>Dopo la media, che scuola faccio?</h1><p>Qui trovi le nove scuole superiori della zona, una per una: dove sono, quante ore si fanno, quanto si spende e quando si possono visitare.</p>"
                 "<p><a href='/scuole'>Guarda l'elenco delle scuole</a></p>")
    elif percorso == "/scuole":
        pagina = 2 if _uno(chiesto, "pagina") == "2" else 1
        voci = "".join(f"<div class=carta style='margin-bottom:12px'><b>{s[0]}</b><p>{s[1]}</p><a href='/scuole/{_slug(s[0])}'>Vai alla scheda</a></div>" for s in SCUOLE[(pagina - 1) * PER_PAGINA:pagina * PER_PAGINA])
        altra = "<a href='/scuole?pagina=2'>Pagina successiva</a>" if pagina == 1 else "<a href='/scuole'>Pagina precedente</a>"
        corpo = f"<h1>Le scuole della zona</h1><p>Pagina {pagina} di 2</p>{voci}<p>{altra}</p>"
    elif parti[0] == "scuole" and len(parti) == 2 and (s := next((s for s in SCUOLE if _slug(s[0]) == parti[1]), None)):
        corpo = (f"<h1>{s[0]}</h1><p>{s[2]}, {s[1]}</p><h2>Le lezioni</h2><p>In prima si fanno {s[3]} ore alla settimana. Lingue: {s[4]}.</p><h2>Open day</h2><p>{s[5]}. Non serve prenotare.</p>"
                 f"<h2>Quanto si spende</h2><p>Contributo volontario: {s[6]} euro all'anno. I libri sono a parte.</p><p>La segreteria risponde dal lunedì al venerdì, dalle 8:15 alle 12:45.</p><p><a href='/scuole'>Torna all'elenco</a></p>")
    elif percorso == "/iscrizioni":
        corpo = "<h1>Come ci si iscrive</h1><p>Le domande si mandano dall'11 al 31 gennaio 2027. Si può indicare una seconda scuola, se nella prima non c'è posto.</p>"
    elif percorso == "/chi-siamo":
        corpo = "<h1>Chi siamo</h1><p>Un gruppo di genitori e di insegnanti: teniamo aggiornate queste pagine nel tempo libero.</p>"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>"


# ---------------------------------------------------------------- 2. l'acquedotto: la lettura del contatore
UTENZE = {"00088213": ("Elvira Fontana", 1187), "00088231": ("Gino Marini", 642), "00088312": ("Berta Mancini", 98)}   # codice: a chi e' intestata, ultima lettura
LETTURE, RESPINTE = [], []


def _giorno(testo):
    for come in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.datetime.strptime(testo, come).date()
        except ValueError:
            pass
    return None


def _errori_lettura(d):
    fuori, codice, chi, quanto, giorno = [], _uno(d, "utenza"), _uno(d, "intestatario"), _uno(d, "lettura"), _giorno(_uno(d, "data"))
    noto = UTENZE.get(codice)
    if not re.fullmatch(r"\d{8}", codice):
        fuori.append("Il codice utenza ha 8 cifre: se il tuo è più corto, aggiungi gli zeri davanti.")
    elif not noto:
        fuori.append("Non troviamo questo codice utenza: è scritto in alto a destra sulla bolletta.")
    if len(chi.split()) < 2:
        fuori.append("Scrivi il nome e il cognome dell'intestatario.")
    elif noto and sorted(chi.lower().split()) != sorted(noto[0].lower().split()):
        fuori.append("Il nome non è quello dell'intestatario di questa utenza.")
    if not re.fullmatch(r"\d{1,6}", quanto):
        fuori.append("La lettura va scritta in metri cubi interi: solo le cifre prima della virgola.")
    elif noto and int(quanto) < noto[1]:
        fuori.append(f"La lettura è più bassa dell'ultima che abbiamo, che è {noto[1]}: ricontrolla il contatore.")
    oggi = datetime.date.today()
    if not giorno:
        fuori.append("Scegli il giorno in cui hai letto il contatore.")
    elif not oggi - datetime.timedelta(days=10) <= giorno <= oggi:
        fuori.append("Il giorno della lettura dev'essere uno degli ultimi dieci, e non può essere nel futuro.")
    return fuori


def _modulo_lettura(d, errori):
    v = {k: html.escape(_uno(d, k), quote=True) for k in ("utenza", "intestatario", "lettura", "data")}
    avviso = f"<div role=alert {ROSSO}><p><b>La lettura non è stata inviata.</b> Correggi e premi di nuovo Invia:</p><ul>{''.join(f'<li>{e}</li>' for e in errori)}</ul></div>" if errori else ""
    return (f"<h1>Manda la lettura del contatore</h1>{avviso}<form method=post action='/autolettura'><label for=utenza>Codice utenza</label><input id=utenza name=utenza value='{v['utenza']}'>"
            f"<label for=intestatario>Intestatario</label><input id=intestatario name=intestatario value='{v['intestatario']}'><label for=lettura>Lettura (metri cubi)</label><input id=lettura name=lettura value='{v['lettura']}'>"
            f"<label for=data>Giorno della lettura</label><input id=data name=data type=date value='{v['data']}'><p><button>Invia</button></p></form>")


def acquedotto(metodo, percorso, chiesto, dati):
    testa = _testa("#0b5c8a", "Acquedotto Verdolini", [("Home", "/"), ("Autolettura", "/autolettura"), ("Guasti", "/guasti"), ("Sportelli", "/sportelli")])
    if percorso == "/autolettura" and metodo == "POST":
        errori = _errori_lettura(dati)
        if errori:
            RESPINTE.append({k: _uno(dati, k) for k in ("utenza", "intestatario", "lettura", "data")})
            corpo = _modulo_lettura(dati, errori)
        else:
            LETTURE.append({"utenza": _uno(dati, "utenza"), "intestatario": _uno(dati, "intestatario"), "lettura": int(_uno(dati, "lettura")), "data": _giorno(_uno(dati, "data")).isoformat()})
            return ("vai", f"/autolettura/ricevuta?protocollo={3140 + len(LETTURE)}")
    elif percorso == "/autolettura":
        corpo = _modulo_lettura({}, [])
    elif percorso == "/autolettura/ricevuta":
        corpo = f"<h1>Lettura ricevuta</h1><div {VERDE}><p>Grazie, abbiamo registrato la lettura. Protocollo n. {html.escape(_uno(chiesto, 'protocollo'))}.</p></div><p>La useremo per la prossima bolletta.</p>"
    elif percorso == "/guasti":
        corpo = "<h1>Guasti</h1><p>Se vedi una perdita in strada chiama lo 0773 555 091, a tutte le ore.</p>"
    elif percorso == "/sportelli":
        corpo = "<h1>Sportelli</h1><p>Via del Pozzo 1, dal lunedì al venerdì, dalle 8:30 alle 12:30.</p>"
    else:
        corpo = "<h1>L'acqua di casa tua</h1><p>Il 31 dicembre gli sportelli sono chiusi. La lettura del contatore si può mandare da qui, a qualunque ora.</p><p><a href='/autolettura'>Manda la lettura del contatore</a></p>" if percorso == "/" else NON_TROVATA
    return testa + f"<main>{corpo}</main>"


# ---------------------------------------------------------------- 3. i furgoni a noleggio
FURGONI = [  # nome, metri cubi, euro al giorno, km compresi al giorno (None: senza limiti), euro per ogni km in piu', assicurazione al giorno, due parole
    ("Formica", 8, 39, 150, 0.20, 8, "Per pochi mobili e per girare in centro."),
    ("Mulo", 13, 45, 50, 0.30, 12, "Il più richiesto per i traslochi in città."),
    ("Elefantino", 15, 52, 100, 0.22, 11, "Ha la pedana per caricare."),
    ("Bue", 12, 58, 150, 0.25, 10, "Robusto e comodo da guidare."),
    ("Balena", 20, 79, None, 0, 0, "Per una casa intera.")]
NOLEGGI = []


def _soldi(x):
    return f"{x:.2f}".replace(".", ",") if x % 1 else str(int(x))


def costo_furgone(nome, giorni, km):
    _, _, al_giorno, compresi, in_piu, assicurazione, _ = next(f for f in FURGONI if f[0] == nome)
    return round(al_giorno * giorni + (0 if compresi is None else max(0, km - compresi * giorni) * in_piu) + assicurazione * giorni, 2)


def trasloca(metodo, percorso, chiesto, dati):
    testa = _testa("#7a4a00", "Trasloca con Verdolini", [("I furgoni", "/"), ("Condizioni", "/condizioni"), ("Dove siamo", "/dove")])
    parti = [p for p in percorso.split("/") if p]
    f = next((f for f in FURGONI if len(parti) == 2 and _slug(f[0]) == parti[1]), None)
    if not parti:
        carte = "".join(f"<div class=carta><b>{n}</b><p>{m} metri cubi</p><p>{e} euro al giorno</p><a href='/furgoni/{_slug(n)}'>Vedi {n}</a></div>" for n, m, e, *_ in FURGONI)
        corpo = f"<h1>I nostri furgoni</h1><p>Si guidano tutti con la patente B. Nella pagina di ognuno trovi i chilometri compresi e l'assicurazione.</p><div class=carte>{carte}</div>"
    elif parti[0] == "furgoni" and f:
        km = "senza limiti" if f[3] is None else f"{f[3]} al giorno"
        oltre = "" if f[3] is None else f"<tr><td>Ogni chilometro in più</td><td>{_soldi(f[4])} euro</td></tr>"
        sicura = f"{f[5]} euro al giorno, obbligatoria" if f[5] else "già compresa nel prezzo"
        corpo = (f"<h1>{f[0]}</h1><p>{f[6]}</p><table {TABELLA}><tr><td>Spazio per il carico</td><td>{f[1]} metri cubi</td></tr><tr><td>Noleggio</td><td>{f[2]} euro al giorno</td></tr>"
                 f"<tr><td>Chilometri compresi</td><td>{km}</td></tr>{oltre}<tr><td>Assicurazione</td><td>{sicura}</td></tr></table><p><a href='/prenota/{_slug(f[0])}'>Prenota {f[0]}</a></p><p><a href='/'>Tutti i furgoni</a></p>")
    elif parti[0] == "prenota" and f and metodo == "POST":
        NOLEGGI.append({"furgone": f[0], **{k: _uno(dati, k) for k in ("nome", "dal", "al")}})
        corpo = f"<h1>Prenotazione ricevuta</h1><div {VERDE}><p>{f[0]} è tuo. Porta la patente al ritiro.</p></div>"
    elif parti[0] == "prenota" and f:
        corpo = (f"<h1>Prenota {f[0]}</h1><form method=post action='/prenota/{_slug(f[0])}'><label for=nome>Nome e cognome</label><input id=nome name=nome required><label for=dal>Dal giorno</label>"
                 "<input id=dal name=dal type=date required><label for=al>Al giorno</label><input id=al name=al type=date required><p><button>Prenota</button></p></form>")
    elif percorso == "/condizioni":
        corpo = ("<h1>Condizioni</h1><p>Il prezzo di un noleggio è la somma di tre cose: i giorni, i chilometri oltre quelli compresi e l'assicurazione. I chilometri compresi di ogni giorno si sommano: "
                 "conta il totale alla riconsegna.</p><p>Il furgone si riporta con il serbatoio com'era.</p>")
    elif percorso == "/dove":
        corpo = "<h1>Dove siamo</h1><p>Via dell'Artigiano 27, aperti tutti i giorni dalle 7:30 alle 19:30. Telefono 0773 555 064.</p>"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>" + sito.VELO


# ---------------------------------------------------------------- 4. la cassetta di frutta e verdura
GIORNI = [("2027-01-07", "giovedì 7 gennaio"), ("2027-01-08", "venerdì 8 gennaio"), ("2027-01-09", "sabato 9 gennaio"), ("2027-01-12", "martedì 12 gennaio")]
STAGIONE = ["Arance", "Broccoli", "Carote", "Cavolo nero", "Cipolle", "Finocchi", "Insalata", "Mandarini", "Mele", "Patate", "Pere", "Porri", "Radicchio", "Zucca"]
ORDINI_NATI = {"OR-2318": {"cognome": "Grassi", "giorno": "2027-01-07", "prodotti": ["Carote", "Cavolo nero", "Finocchi", "Insalata", "Mele", "Patate", "Zucca"], "dove": "via dei Mille 9, scala B", "stato": "confermato"},
               "OR-2381": {"cognome": "Marini", "giorno": "2027-01-08", "prodotti": ["Arance", "Broccoli", "Cipolle", "Finocchi", "Mele", "Pere", "Porri"], "dove": "largo della Fiera 2", "stato": "confermato"}}
ORDINI = copy.deepcopy(ORDINI_NATI)


def cassetta(metodo, percorso, chiesto, dati):
    testa = _testa("#2f6b2a", "La cassetta dell'orto Verdolini", [("Home", "/"), ("Come funziona", "/come-funziona"), ("Il tuo ordine", "/ordine")])
    d = dati if metodo == "POST" else chiesto
    codice, cognome = _uno(d, "codice").upper().replace(" ", ""), _uno(d, "cognome")
    o = ORDINI.get(codice) if (ORDINI.get(codice) or {}).get("cognome", "").lower() == cognome.lower() and cognome else None
    chiave = f"codice={codice}&cognome={html.escape(cognome, quote=True)}"
    nascosti = f"<input type=hidden name=codice value='{codice}'><input type=hidden name=cognome value='{html.escape(cognome, quote=True)}'>"
    if percorso == "/":
        corpo = "<h1>Dal campo a casa tua</h1><p>Sette prodotti di stagione, raccolti il giorno prima. Consegniamo in città, dalle 9 alle 13.</p><p><a href='/ordine'>Guarda o cambia il tuo ordine</a></p>"
    elif percorso == "/come-funziona":
        corpo = "<h1>Come funziona</h1><p>Nella cassetta ci sono sempre sette prodotti. Fino a due giorni prima puoi cambiare quello che c'è dentro e il giorno della consegna.</p>"
    elif percorso.startswith("/ordine") and not o:
        avviso = f"<div role=alert {ROSSO}><p>Non troviamo questo ordine: controlla il codice e il cognome.</p></div>" if codice or cognome else ""
        corpo = (f"<h1>Il tuo ordine</h1>{avviso}<p>Scrivi il codice dell'ordine e il cognome di chi l'ha fatto.</p><form action='/ordine'><label for=codice>Codice dell'ordine</label><input id=codice name=codice "
                 "placeholder='Per esempio OR-1234'><label for=cognome>Cognome</label><input id=cognome name=cognome><p><button>Mostra l'ordine</button></p></form>")
    elif percorso == "/ordine/giorno" and o["stato"] == "confermato":
        scelto = _uno(dati, "giorno")
        if metodo == "POST" and scelto in dict(GIORNI):
            o["giorno"] = scelto
            return ("vai", f"/ordine?{chiave}&fatto=giorno")
        scelte = "".join(f"<label style='display:block'><input type=radio name=giorno value='{g}' style='width:auto'{' checked' if g == o['giorno'] else ''}> {n}</label>" for g, n in GIORNI)
        corpo = f"<h1>Quando te la portiamo?</h1><form method=post action='/ordine/giorno'>{nascosti}{scelte}<p><button>Salva il giorno</button></p></form><p><a href='/ordine?{chiave}'>Torna all'ordine</a></p>"
    elif percorso == "/ordine/prodotti" and o["stato"] == "confermato":
        segnati = [p for p in STAGIONE if p in _tanti(dati, "prodotti")] if metodo == "POST" else o["prodotti"]
        if metodo == "POST" and len(segnati) == 7:
            o["prodotti"] = segnati
            return ("vai", f"/ordine?{chiave}&fatto=prodotti")
        avviso = f"<div role=alert {ROSSO}><p>Non abbiamo cambiato niente: nella cassetta ci vanno sette prodotti, e adesso ne hai segnati {len(segnati)}.</p></div>" if metodo == "POST" else ""
        scelte = "".join(f"<label style='display:block'><input type=checkbox name=prodotti value='{p}'{' checked' if p in segnati else ''}> {p}</label>" for p in STAGIONE)
        corpo = f"<h1>Che cosa ci mettiamo?</h1>{avviso}<p>Segna sette prodotti.</p><form method=post action='/ordine/prodotti'>{nascosti}{scelte}<p><button>Salva i prodotti</button></p></form><p><a href='/ordine?{chiave}'>Torna all'ordine</a></p>"
    elif percorso == "/ordine/annulla" and o["stato"] == "confermato":
        if metodo == "POST":
            o["stato"] = "annullato"
            return ("vai", f"/ordine?{chiave}")
        corpo = f"<h1>Vuoi annullare l'ordine?</h1><p>La cassetta non arriverà.</p><form method=post action='/ordine/annulla'>{nascosti}<p><button>Sì, annulla l'ordine</button></p></form><p><a href='/ordine?{chiave}'>No, torna all'ordine</a></p>"
    elif percorso == "/ordine" or percorso in ("/ordine/giorno", "/ordine/prodotti", "/ordine/annulla"):
        fatto = {"giorno": "Il giorno della consegna è cambiato.", "prodotti": "I prodotti sono cambiati."}.get(_uno(chiesto, "fatto"), "")
        fatto = f"<div role=status {VERDE}><p>{fatto}</p></div>" if fatto else ""
        if o["stato"] == "annullato":
            corpo = f"<h1>Ordine {codice}</h1><p>Questo ordine è stato annullato.</p>"
        else:
            corpo = (f"<h1>Ordine {codice}</h1>{fatto}<p>Consegna: <b>{dict(GIORNI)[o['giorno']]}</b>, fra le 9 e le 13</p><p>Indirizzo: {o['dove']}</p><p>Nella cassetta:</p><ul>{''.join(f'<li>{p}</li>' for p in o['prodotti'])}</ul>"
                     f"<p><a href='/ordine/giorno?{chiave}'>Cambia il giorno</a></p><p><a href='/ordine/prodotti?{chiave}'>Cambia i prodotti</a></p><p><a href='/ordine/annulla?{chiave}'>Annulla l'ordine</a></p>")
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>"


# ---------------------------------------------------------------- 5. le visite guidate della villa
VISITE = {"2027-01-09": ("sabato 9 gennaio", [["10:30", "Villa e giardino", 7], ["14:30", "Le cantine", 3], ["16:00", "Villa e giardino", 5]]),
          "2027-01-10": ("domenica 10 gennaio", [["10:30", "Villa e giardino", 6], ["11:30", "Le cantine", 4], ["14:30", "Villa e giardino", 8], ["16:00", "Villa e giardino", 0]]),
          "2027-01-17": ("domenica 17 gennaio", [["10:30", "Villa e giardino", 12], ["16:00", "Villa e giardino", 9]])}
PRENOTATE = []


def visitavilla(metodo, percorso, chiesto, dati):
    testa = _testa("#6d1f3b", "Villa Verdolini", [("La villa", "/"), ("Visite guidate", "/visite"), ("Come arrivare", "/come-arrivare")])
    parti = [p for p in percorso.split("/") if p]
    d = dati if metodo == "POST" else chiesto
    giorno = VISITE.get(_uno(d, "giorno"))
    turno = next((t for t in giorno[1] if t[0] == _uno(d, "ora")), None) if giorno else None
    if not parti:
        corpo = "<h1>Una villa, un giardino, tre secoli</h1><p>Si entra solo con la visita guidata, che dura un'ora. Il biglietto si paga all'ingresso: 8 euro.</p><p><a href='/visite'>Scegli il giorno della visita</a></p>"
    elif percorso == "/visite":
        corpo = "<h1>Visite guidate di gennaio</h1><ul>" + "".join(f"<li><a href='/visite/{g}'>{n}</a></li>" for g, (n, _) in VISITE.items()) + "</ul><p>Negli altri giorni la villa è chiusa per restauri.</p>"
    elif parti[0] == "visite" and len(parti) == 2 and parti[1] in VISITE:
        nome, turni = VISITE[parti[1]]
        righe = "".join(f"<tr><td>{o}</td><td>{che}</td><td>{f'{n} posti liberi' if n else 'Esaurita'}</td><td>" + (f"<a href='/prenota?giorno={parti[1]}&ora={o}'>Prenota</a>" if n else "") + "</td></tr>" for o, che, n in turni)
        corpo = f"<h1>Visite di {nome}</h1><table {TABELLA}><tr><th>Ora</th><th>Percorso</th><th>Posti</th><th></th></tr>{righe}</table><p><a href='/visite'>Gli altri giorni</a></p>"
    elif percorso == "/prenota" and turno:
        quanti = _uno(dati, "posti")
        if not turno[2]:
            corpo = f"<h1>Visita esaurita</h1><div role=alert {ROSSO}><p>Per {giorno[0]} alle {turno[0]} non ci sono più posti.</p></div><p><a href='/visite'>Guarda le altre visite</a></p>"
        elif metodo == "POST" and quanti.isdigit() and 0 < int(quanti) <= turno[2] and _uno(dati, "nome"):
            PRENOTATE.append({"giorno": _uno(dati, "giorno"), "ora": turno[0], "nome": _uno(dati, "nome"), "posti": int(quanti)})
            corpo = f"<h1>Prenotazione fatta</h1><div {VERDE}><p>Ti aspettiamo {giorno[0]} alle {turno[0]}. Posti: {quanti}.</p></div>"
        else:
            avviso = f"<div role=alert {ROSSO}><p>Scrivi il nome e un numero di posti fra 1 e {turno[2]}.</p></div>" if metodo == "POST" else ""
            corpo = (f"<h1>Prenota la visita</h1><p>{giorno[0].capitalize()}, ore {turno[0]}: {turno[1]}</p>{avviso}<form method=post action='/prenota'><input type=hidden name=giorno value='{_uno(d, 'giorno')}'><input type=hidden name=ora value='{turno[0]}'>"
                     "<label for=nome>Nome e cognome</label><input id=nome name=nome required><label for=posti>Quanti posti</label><input id=posti name=posti type=number min=1 max=12 required><p><button>Prenota</button></p></form>")
    elif percorso == "/come-arrivare":
        corpo = "<h1>Come arrivare</h1><p>Viale delle Magnolie 1. Il parcheggio è di fronte al cancello, l'autobus si ferma in piazza.</p>"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>" + sito.VELO


def _come_nuovi():
    for l in (LETTURE, RESPINTE, NOLEGGI, PRENOTATE):
        l.clear()
    ORDINI.clear()
    ORDINI.update(copy.deepcopy(ORDINI_NATI))


OSPITI = {"dopolamedia-verdolini.test": ("Dopo la media - Le scuole superiori della zona", dopolamedia), "acquedotto-verdolini.test": ("Acquedotto Verdolini", acquedotto),
          "trasloca-verdolini.test": ("Trasloca con Verdolini - Noleggio furgoni", trasloca), "cassettadellorto-verdolini.test": ("La cassetta dell'orto Verdolini", cassetta),
          "visitavilla-verdolini.test": ("Villa Verdolini - Visite guidate", visitavilla)}
for _n, (_host, (_titolo, _rispondi)) in enumerate(OSPITI.items()):
    sito.aggiungi(_host, _titolo, _rispondi, _come_nuovi if _n == 0 else None)
