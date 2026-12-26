"""I siti della settima serie: rifugi di montagna, ritiro degli ingombranti, parcheggi dell'aeroporto, un fioraio, una piscina.
Le pagine sono fatte tutte dal server, senza JavaScript (a parte l'avviso dei cookie). Segnano quello che ricevono davvero."""
import copy
import datetime
import html

import sito

RITIRI, RESPINTE = [], []       # ingombranti: le richieste accettate e quelle che il sito ha rifiutato
ORDINI, NUOVI_ORDINI = {}, []   # fioraio: gli ordini come stanno adesso, e quelli fatti da capo
NUOTATE, ATTESA = [], []        # piscina: i posti presi e la lista d'attesa

GIORNI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
TABELLA = "<table border=1 cellpadding=8 style='border-collapse:collapse'>"
NON_TROVATA = "<h1>Pagina non trovata</h1><p>L'indirizzo non è giusto. <a href='/'>Torna alla pagina iniziale</a>.</p>"


def a_parole(g):
    """2027-01-22 -> venerdì 22 gennaio"""
    d = datetime.date.fromisoformat(g) if isinstance(g, str) else g
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"


def _s(x):
    return html.escape(str(x), quote=True)


def _uno(d, k):
    v = d.get(k, "")
    if isinstance(v, (list, tuple)):
        v = v[0] if v else ""
    return str(v if v is not None else "").strip()


def _tutti(d, k):
    v = d.get(k, [])
    return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)] if v else []


def _testa(nome, colore, *voci):
    return f"<header style='background:{colore}'><b style='font-size:26px;margin-right:40px'>{nome}</b>" + "".join(f"<a href='{u}'>{t}</a>" for t, u in voci) + "</header>"


def _sbagli(titolo, elenco):
    """Il riquadro rosso in cima alla pagina: che cosa non va, detto chiaro."""
    if not elenco:
        return ""
    return (f"<div role=alert style='border:2px solid #b3261e;background:#fdecea;padding:6px 20px;margin-bottom:18px;max-width:640px'><p><b>{titolo}</b></p><ul>"
            + "".join(f"<li>{x}</li>" for x in elenco) + "</ul></div>")


# ---------------------------------------------------------------- i rifugi
RIFUGI = {  # indirizzo: nome, valle, quota, apertura, aperto a luglio, posti, (notte, notte in alta stagione), (mezza pensione, in alta stagione), telefono, due parole
    "bocca-di-lupo": ("Rifugio Bocca di Lupo", "Val Bruna", 1780, "dal 5 giugno al 25 settembre", True, 40, (25, 29), (50, 57), "333 5550221", "In mezzo al bosco, a un'ora dal parcheggio di fondovalle."),
    "campo-dei-gigli": ("Rifugio Campo dei Gigli", "Val Serenella", 1610, "dal 1 giugno al 30 settembre", True, 26, (23, 26), (46, 51), "333 5550222", "Prati, mucche e un laghetto per i bambini."),
    "corno-storto": ("Rifugio Corno Storto", "Val Serena", 2310, "dal 19 giugno al 12 settembre", True, 28, (27, 32), (55, 63), "333 5550231", "Sotto la cima che gli dà il nome. L'ultimo tratto è ripido."),
    "dente-largo": ("Rifugio Dente Largo", "Val Bruna", 2190, "dal 26 giugno al 5 settembre", True, 32, (26, 30), (53, 60), "333 5550223", "Terrazza con vista su tutta la valle."),
    "fonte-zoppa": ("Rifugio Fonte Zoppa", "Val Serenella", 1720, "tutto l'anno", True, 18, (24, 24), (48, 48), "333 5550224", "Piccolo, con la stufa sempre accesa."),
    "lago-sghembo": ("Rifugio Lago Sghembo", "Val Serena", 2075, "dal 12 giugno al 26 settembre", True, 36, (25, 28), (52, 58), "333 5550232", "Sulla riva del lago. Si cena alle 19 in punto."),
    "malga-pierina": ("Rifugio Malga Pierina", "Val Serena", 1540, "dal 5 dicembre al 5 aprile", False, 22, (24, 24), (46, 46), "333 5550233", "Aperto solo d'inverno, per chi va con le ciaspole."),
    "nido-del-gufo": ("Rifugio Nido del Gufo", "Val Serena", 1865, "dal 29 maggio al 10 ottobre", True, 34, (24, 28), (49, 56), "333 5550234", "Cucina casalinga e una bella raccolta di libri."),
    "passo-del-mulo": ("Rifugio Passo del Mulo", "Val Bruna", 2405, "dal 26 giugno al 12 settembre", True, 24, (28, 33), (56, 64), "333 5550225", "Il più alto della valle."),
    "pian-ciliegio": ("Rifugio Pian Ciliegio", "Val Serena", 1430, "tutto l'anno", True, 45, (23, 23), (47, 47), "333 5550235", "Ci si arriva anche col passeggino."),
    "sasso-tondo": ("Rifugio Sasso Tondo", "Val Serena", 2540, "dal 26 giugno al 5 settembre", True, 20, (30, 35), (60, 68), "333 5550236", "Pochi posti: conviene chiamare per tempo."),
    "tre-comari": ("Rifugio Tre Comari", "Val Bruna", 1935, "dal 12 giugno al 19 settembre", True, 30, (25, 29), (51, 58), "333 5550226", "Tre casette di pietra una accanto all'altra."),
    "vetta-quieta": ("Rifugio Vetta Quieta", "Val Serenella", 2260, "dal 19 giugno al 12 settembre", True, 27, (26, 30), (54, 61), "333 5550227", "Silenzio garantito: il telefono prende solo fuori.")}
VALLI = {"Val Bruna": "Boschi fitti e sentieri facili.", "Val Serena": "Un giro ad anello di cinque o sei giorni, da rifugio a rifugio.", "Val Serenella": "La più piccola, adatta anche ai bambini."}


def _migliaia(n):
    return f"{n:,}".replace(",", ".")


def altaquota(_metodo, percorso, chiesto, _dati):
    testa = _testa("Alta Quota", "#2f4b3c", ("Home", "/"), ("Rifugi", "/rifugi"), ("Le valli", "/valli"), ("Consigli", "/consigli"))
    parti = [p for p in percorso.split("/") if p]
    if percorso == "/rifugi":
        voci, per = list(RIFUGI.items()), 5
        pagine = -(-len(voci) // per)
        n = _uno(chiesto, "pagina")
        n = min(max(int(n) if n.isdigit() else 1, 1), pagine)
        righe = "".join(f"<li style='margin:10px 0'><a href='/rifugi/{k}'>{v[0]}</a> — {v[1]}</li>" for k, v in voci[(n - 1) * per:n * per])
        giro = " ".join(x for x in (f"<a href='/rifugi?pagina={n - 1}'>Pagina precedente</a>" if n > 1 else "", f"<a href='/rifugi?pagina={n + 1}'>Pagina successiva</a>" if n < pagine else "") if x)
        corpo = f"<h1>Tutti i rifugi</h1><p>{len(voci)} rifugi in tre valli, in ordine alfabetico.</p><ul>{righe}</ul><p>Pagina {n} di {pagine}</p><p>{giro}</p>"
    elif len(parti) == 2 and parti[0] == "rifugi" and parti[1] in RIFUGI:
        nome, valle, quota, apertura, _, posti, notte, mezza, tel, parole = RIFUGI[parti[1]]
        corpo = (f"<h1>{nome}</h1><p><b>{valle}</b>. {parole}</p>{TABELLA}<tr><td>Quota</td><td>{_migliaia(quota)} metri</td></tr><tr><td>Apertura</td><td>{apertura}</td></tr>"
                 f"<tr><td>Posti letto</td><td>{posti}</td></tr><tr><td>Telefono</td><td>{tel}</td></tr></table><h2>Prezzi a persona</h2>{TABELLA}<tr><th></th><th>Bassa stagione</th><th>Alta stagione</th></tr>"
                 f"<tr><td>Solo pernottamento</td><td>{notte[0]} €</td><td>{notte[1]} €</td></tr><tr><td>Mezza pensione</td><td>{mezza[0]} €</td><td>{mezza[1]} €</td></tr></table>"
                 "<p>Alta stagione: luglio e agosto. Bassa stagione: tutti gli altri mesi di apertura.</p><p><a href='/rifugi'>Torna all'elenco dei rifugi</a></p>")
    elif percorso == "/valli":
        corpo = "<h1>Le valli</h1>" + "".join(f"<h2>{v}</h2><p>{t} Rifugi: {sum(r[1] == v for r in RIFUGI.values())}.</p>" for v, t in VALLI.items())
    elif percorso == "/consigli":
        corpo = "<h1>Consigli</h1><p>Prenota sempre per telefono, porta il sacco lenzuolo e controlla il meteo la sera prima. Quasi nessun rifugio accetta le carte: tieni con te i contanti.</p>"
    elif percorso == "/":
        corpo = "<h1>Dormire in alto</h1><p>I rifugi delle nostre valli, con le quote, i prezzi e i periodi di apertura per l'estate 2027.</p><p><a href='/rifugi'>Guarda tutti i rifugi</a></p>"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>" + sito.VELO


# ---------------------------------------------------------------- il ritiro degli ingombranti
OGGETTI = ("Divano o poltrona", "Materasso o rete", "Frigorifero o congelatore", "Lavatrice o lavastoviglie", "Mobile smontato", "Televisore", "Altro")
DOVE = ("Davanti al portone", "In cortile", "In casa o in cantina (servizio a pagamento)")
GIORNI_RITIRO = tuple(a_parole(datetime.date(2027, 1, g)) for g in (11, 13, 15, 18, 20, 22, 25, 27, 29))


def _modulo_ritiro(d, errori):
    def riga(nome, scritta, aiuto=""):
        rosso = f"<p style='color:#b3261e;margin:4px 0'>{errori[nome]}</p>" if nome in errori else ""
        return f"<label for={nome}>{scritta}</label><input id={nome} name={nome} value=\"{_s(_uno(d, nome))}\">{aiuto}{rosso}"
    presi, giorno, dove = _tutti(d, "oggetti"), _uno(d, "giorno"), _uno(d, "dove")
    rosso = lambda k: f"<p style='color:#b3261e;margin:4px 0'>{errori[k]}</p>" if k in errori else ""  # noqa: E731
    cose = "".join(f"<label><input type=checkbox name=oggetti value=\"{o}\"{' checked' if o in presi else ''}> {o}</label>" for o in OGGETTI)
    posti = "".join(f"<label><input type=radio name=dove style='width:auto' value=\"{x}\"{' checked' if x == dove else ''}> {x}</label>" for x in DOVE)
    date = "<option value=''>Scegli il giorno</option>" + "".join(f"<option{' selected' if g == giorno else ''}>{g}</option>" for g in GIORNI_RITIRO)
    return ("<h1>Chiedi un ritiro</h1>" + _sbagli("La richiesta non è stata inviata. Correggi e premi di nuovo «Invia la richiesta»:", errori.values())
            + "<form method=post action='/richiesta'>" + riga("nome", "Nome e cognome") + riga("indirizzo", "Indirizzo (via e numero)") + riga("codice", "Codice utenza")
            + riga("telefono", "Telefono") + f"<fieldset style='margin-top:18px;max-width:560px'><legend>Che cosa dobbiamo ritirare?</legend>{cose}{rosso('oggetti')}</fieldset>"
            + f"<fieldset style='margin-top:18px;max-width:560px'><legend>Dove troviamo gli oggetti?</legend>{posti}{rosso('dove')}</fieldset>"
            + f"<label for=giorno>Giorno del ritiro</label><select id=giorno name=giorno>{date}</select>{rosso('giorno')}"
            + f"<label for=note>Note (facoltative)</label><textarea id=note name=note rows=2>{_s(_uno(d, 'note'))}</textarea><p><button>Invia la richiesta</button></p></form>")


def ingombranti(metodo, percorso, chiesto, dati):
    testa = _testa("Ingombranti Verdolini", "#51541f", ("Home", "/"), ("Che cosa ritiriamo", "/cosa"), ("Chiedi un ritiro", "/richiesta"), ("Contatti", "/contatti"))
    if percorso == "/richiesta" and metodo == "POST":
        d = {k: _uno(dati, k) for k in ("nome", "indirizzo", "codice", "telefono", "giorno", "dove", "note")} | {"oggetti": _tutti(dati, "oggetti")}
        errori = {}
        if not d["nome"]:
            errori["nome"] = "Manca il nome e cognome."
        if not d["indirizzo"]:
            errori["indirizzo"] = "Manca l'indirizzo."
        if not (d["codice"].isdigit() and len(d["codice"]) == 8):
            errori["codice"] = "Il codice utenza deve avere 8 cifre. Se il tuo è più corto, aggiungi degli zeri davanti fino ad arrivare a 8: per esempio 1234 diventa 00001234."
        if not (d["telefono"].isdigit() and 9 <= len(d["telefono"]) <= 11):
            errori["telefono"] = "Il telefono va scritto con le sole cifre, senza spazi, punti o trattini."
        if not d["oggetti"] or not set(d["oggetti"]) <= set(OGGETTI):
            errori["oggetti"] = "Segna almeno un oggetto da ritirare."
        if d["dove"] not in DOVE:
            errori["dove"] = "Dicci dove troviamo gli oggetti."
        if d["giorno"] not in GIORNI_RITIRO:
            errori["giorno"] = "Scegli il giorno del ritiro."
        if errori:
            RESPINTE.append(d | {"errori": sorted(errori)})
            return testa + f"<main>{_modulo_ritiro(d, errori)}</main>"
        RITIRI.append(d)
        return "vai", f"/richiesta/fatta?numero={4416 + len(RITIRI)}"
    if percorso == "/richiesta":
        corpo = _modulo_ritiro({}, {})
    elif percorso == "/richiesta/fatta":
        n = _uno(chiesto, "numero")
        fatta = RITIRI[int(n) - 4417] if n.isdigit() and 0 <= int(n) - 4417 < len(RITIRI) else None
        corpo = (f"<h1>Richiesta registrata</h1><p>Numero <b>{_s(n)}</b>. Passiamo {fatta['giorno']}, dalle 7 alle 12: {', '.join(x.lower() for x in fatta['oggetti'])}.</p><p>Metti fuori gli oggetti la sera prima.</p>"
                 if fatta else "<h1>Nessuna richiesta con questo numero</h1><p><a href='/richiesta'>Chiedi un ritiro</a></p>")
    elif percorso == "/cosa":
        corpo = "<h1>Che cosa ritiriamo</h1><ul>" + "".join(f"<li>{o}</li>" for o in OGGETTI[:-1]) + "</ul><p>Fino a tre oggetti per volta. Non ritiriamo calcinacci, vernici e pneumatici.</p>"
    elif percorso == "/contatti":
        corpo = "<h1>Contatti</h1><p>Telefono 0773 555 061, dal lunedì al venerdì, dalle 9 alle 12.</p>"
    elif percorso == "/":
        corpo = ("<h1>Il vecchio divano lo portiamo via noi</h1><p>Il ritiro degli oggetti ingombranti è gratuito per chi paga la tassa sui rifiuti. Passiamo il lunedì, il mercoledì e il venerdì.</p>"
                 "<p>Ti serve il codice utenza: è scritto in alto a destra sull'avviso di pagamento.</p><p><a href='/richiesta'>Chiedi un ritiro</a></p>")
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>"


# ---------------------------------------------------------------- i parcheggi dell'aeroporto
PARCHEGGI = {  # indirizzo: nome, la frase della pagina iniziale, righe della tabella, due parole
    "cometa": ("Parcheggio Cometa", "Il più vicino al terminal. Da 7,00 € al giorno.",
               [("Un giorno", "7,00 €"), ("Navetta", "5,00 € a persona per ogni viaggio"), ("Distanza dal terminal", "900 metri")], "Aperto giorno e notte. La navetta parte ogni venti minuti."),
    "girandola": ("Parcheggio Girandola", "Navetta sempre gratuita. Da 8,50 € al giorno.",
                  [("Un giorno", "8,50 €"), ("Dal quindicesimo giorno in poi", "6,00 € al giorno"), ("Navetta", "gratuita, andata e ritorno"), ("Distanza dal terminal", "2 chilometri")], "Posti tutti coperti, compresi nel prezzo."),
    "quadrifoglio": ("Parcheggio Quadrifoglio", "Il prezzo più basso di tutti: 5,50 € al giorno!",
                     [("Un giorno", "5,50 €"), ("Navetta", "4,00 € a persona per ogni viaggio"), ("Posto coperto (se lo vuoi)", "2,00 € in più al giorno"), ("Distanza dal terminal", "3,5 chilometri")], "Si paga alla cassa quando si ritira la macchina."),
    "tramontana": ("Parcheggio Tramontana", "Per chi parte e non ha fretta di tornare. Da 9,50 € al giorno.",
                   [("Un giorno", "9,50 €"), ("Settimana intera (7 giorni)", "45,00 €"), ("Ogni giorno in più dopo la settimana", "9,50 €"), ("Navetta", "gratuita, andata e ritorno"), ("Distanza dal terminal", "3 chilometri")],
                   "Le chiavi le tieni tu. La navetta si chiama con il campanello.")}


def sostavolo(_metodo, percorso, _chiesto, _dati):
    testa = _testa("SostaVolo", "#1d3557", ("I parcheggi", "/"), ("Come funziona", "/come-funziona"), ("Contatti", "/contatti"))
    quale = PARCHEGGI.get(percorso.removeprefix("/parcheggi/")) if percorso.startswith("/parcheggi/") else None
    if quale:
        nome, _, righe, parole = quale
        corpo = (f"<h1>{nome}</h1><p>{parole}</p>{TABELLA}<tr><th>Voce</th><th>Prezzo</th></tr>" + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in righe)
                 + "</table><p>Il posto si prenota per telefono: 0773 555 068.</p><p><a href='/'>Torna ai parcheggi</a></p>")
    elif percorso == "/come-funziona":
        corpo = ("<h1>Come funziona</h1><p>Lasci la macchina, sali sulla navetta e in pochi minuti sei al terminal. Al ritorno fai il giro al contrario: sono due viaggi in tutto.</p>"
                 "<p>Dove la navetta è a pagamento, il prezzo è per ogni persona e per ogni viaggio.</p>")
    elif percorso == "/contatti":
        corpo = "<h1>Contatti</h1><p>Telefono 0773 555 068, tutti i giorni dalle 6 alle 23.</p>"
    elif percorso == "/":
        corpo = "<h1>Quattro parcheggi vicino all'aeroporto</h1><div class=carte style='grid-template-columns:repeat(2,1fr)'>" + "".join(
            f"<div class=carta><a href='/parcheggi/{k}'><b>{v[0]}</b></a><p>{v[1]}</p></div>" for k, v in PARCHEGGI.items()) + "</div>"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>"


# ---------------------------------------------------------------- il fioraio
MAZZI = {"Tulipani e mimosa": "38,00 €", "Rose bianche": "45,00 €", "Fiori di campo": "29,00 €"}
PARTENZA = {
    "P-2318": {"cognome": "Longo", "mazzo": "Tulipani e mimosa", "per": "Pina Ferri", "indirizzo": "Via delle Ortensie 21, Sabaudia", "giorno": "2027-01-20", "fascia": "mattina", "biglietto": "Auguri Pina", "stato": "confermato"},
    "P-2381": {"cognome": "Longhi", "mazzo": "Rose bianche", "per": "Tina Riva", "indirizzo": "Viale dei Platani 4, Latina", "giorno": "2027-01-20", "fascia": "pomeriggio", "biglietto": "Auguri Tina", "stato": "confermato"}}
CONSEGNE = [datetime.date(2027, 1, g).isoformat() for g in range(18, 31) if datetime.date(2027, 1, g).weekday() != 6]
FASCE = {"mattina": "Mattina (9-13)", "pomeriggio": "Pomeriggio (15-19)"}


def petali(metodo, percorso, chiesto, dati):
    testa = _testa("Petali Verdolini", "#8a2f55", ("Home", "/"), ("I nostri mazzi", "/mazzi"), ("Il tuo ordine", "/ordine"), ("Contatti", "/contatti"))
    parti = [p for p in percorso.split("/") if p]
    chi = _uno(chiesto, "cognome").lower()
    if percorso == "/ordine" and metodo == "POST":
        n, c = _uno(dati, "numero").upper().replace(" ", ""), _uno(dati, "cognome")
        n = n if n.startswith("P-") else "P-" + n.removeprefix("P")
        if n in ORDINI and ORDINI[n]["cognome"].lower() == c.lower():
            return "vai", f"/ordine/{n}?cognome={ORDINI[n]['cognome'].lower()}"
        sbaglio = _sbagli("Non troviamo questo ordine.", ["Controlla il numero (comincia con P-) e il cognome di chi ha ordinato."])
        corpo = sbaglio + _cerca_ordine(_uno(dati, "numero"), c)
    elif percorso == "/ordine":
        corpo = _cerca_ordine("", "")
    elif parti[:1] == ["ordine"] and len(parti) in (2, 3) and parti[1].upper() in ORDINI and ORDINI[parti[1].upper()]["cognome"].lower() == chi:
        n = parti[1].upper()
        corpo = _ordine(n, ORDINI[n], f"/ordine/{n}", f"?cognome={chi}", parti[2] if len(parti) == 3 else "", metodo, dati)
        if isinstance(corpo, tuple):
            return corpo
        if chiesto.get("salvato"):
            corpo = "<div role=status style='border:2px solid #2e6b3a;background:#e9f5ec;padding:6px 20px;margin-bottom:18px;max-width:640px'><p><b>Modifica salvata.</b> Ecco il tuo ordine adesso.</p></div>" + corpo
    elif percorso == "/mazzi":
        corpo = "<h1>I nostri mazzi</h1><ul>" + "".join(f"<li>{m}: {p}</li>" for m, p in MAZZI.items()) + "</ul><p><a href='/nuovo'>Ordina un mazzo</a></p>"
    elif percorso == "/nuovo" and metodo == "POST":
        NUOVI_ORDINI.append({k: _uno(dati, k) for k in ("mazzo", "cognome", "per", "indirizzo", "giorno")})
        corpo = "<h1>Ordine ricevuto</h1><p>Ti chiamiamo per la conferma.</p>"
    elif percorso == "/nuovo":
        corpo = ("<h1>Ordina un mazzo</h1><form method=post action='/nuovo'><label for=mazzo>Mazzo</label><select id=mazzo name=mazzo>" + "".join(f"<option>{m}</option>" for m in MAZZI)
                 + "</select>" + "".join(f"<label for={k}>{t}</label><input id={k} name={k}>" for k, t in (("cognome", "Il tuo cognome"), ("per", "Per chi è"), ("indirizzo", "Indirizzo della consegna")))
                 + "<label for=giorno>Giorno</label><select id=giorno name=giorno>" + "".join(f"<option value={g}>{a_parole(g)}</option>" for g in CONSEGNE) + "</select><p><button>Ordina</button></p></form>")
    elif percorso == "/contatti":
        corpo = "<h1>Contatti</h1><p>Telefono 0773 555 074. Il negozio è chiuso la domenica.</p>"
    elif percorso == "/":
        corpo = "<h1>Fiori freschi, portati a mano</h1><p>Consegniamo a Sabaudia, Latina e dintorni, tutti i giorni tranne la domenica.</p><p>Hai già ordinato? <a href='/ordine'>Guarda o cambia il tuo ordine</a>.</p>"
    elif parti[:1] == ["ordine"]:
        return "vai", "/ordine"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>" + sito.VELO


def _cerca_ordine(numero, cognome):
    return ("<h1>Il tuo ordine</h1><p>Fino a due giorni prima della consegna puoi cambiarlo da qui.</p><form method=post action='/ordine'><label for=numero>Numero dell'ordine</label>"
            f"<input id=numero name=numero value=\"{_s(numero)}\" placeholder='P-0000'><label for=cognome>Cognome di chi ha ordinato</label><input id=cognome name=cognome value=\"{_s(cognome)}\"><p><button>Mostra l'ordine</button></p></form>")


def _ordine(n, o, qui, coda, che, metodo, dati):
    """Un ordine: come sta, e le tre cose che si possono cambiare, ognuna nella sua pagina."""
    indietro = f"<p><a href='{qui}{coda}'>Torna all'ordine senza cambiare niente</a></p>"
    if che and o["stato"] == "annullato":
        che = ""
    if che == "consegna":
        g, f, dove, sbagli = o["giorno"], o["fascia"], o["indirizzo"], []
        if metodo == "POST":
            g, f, dove = _uno(dati, "giorno"), _uno(dati, "fascia"), _uno(dati, "indirizzo")
            if g not in CONSEGNE:
                sbagli.append("Scegli un giorno di consegna.")
            if f not in FASCE:
                sbagli.append("Scegli se di mattina o di pomeriggio.")
            if not dove:
                sbagli.append("Manca l'indirizzo.")
            if not sbagli:
                o.update(giorno=g, fascia=f, indirizzo=dove)
                return "vai", f"{qui}{coda}&salvato=1"
        giorni = "".join(f"<option value={x}{' selected' if x == g else ''}>{a_parole(x)}</option>" for x in CONSEGNE)
        fasce = "".join(f"<label><input type=radio name=fascia style='width:auto' value={k}{' checked' if k == f else ''}> {t}</label>" for k, t in FASCE.items())
        return (f"<h1>Cambia la consegna dell'ordine {n}</h1>" + _sbagli("La modifica non è stata salvata.", sbagli) + f"<form method=post><label for=giorno>Giorno</label><select id=giorno name=giorno>{giorni}</select>"
                f"<fieldset style='margin-top:18px;max-width:420px'><legend>Quando</legend>{fasce}</fieldset><label for=indirizzo>Indirizzo</label><input id=indirizzo name=indirizzo value=\"{_s(dove)}\"><p><button>Salva la consegna</button></p></form>{indietro}")
    if che == "biglietto":
        t, sbagli = o["biglietto"], []
        if metodo == "POST":
            t = " ".join(_uno(dati, "testo").split())
            if not t:
                sbagli.append("Il biglietto è vuoto.")
            elif len(t) > 60:
                sbagli.append(f"Il biglietto è troppo lungo: sono {len(t)} caratteri, il massimo è 60.")
            else:
                o["biglietto"] = t
                return "vai", f"{qui}{coda}&salvato=1"
        return (f"<h1>Cambia il biglietto dell'ordine {n}</h1>" + _sbagli("La modifica non è stata salvata.", sbagli) + "<form method=post><label for=testo>Che cosa scriviamo sul biglietto (massimo 60 caratteri)</label>"
                f"<textarea id=testo name=testo rows=2>{_s(t)}</textarea><p><button>Salva il biglietto</button></p></form>{indietro}")
    if che == "annulla":
        if metodo == "POST":
            o["stato"] = "annullato"
            return "vai", f"{qui}{coda}&salvato=1"
        return f"<h1>Vuoi annullare l'ordine {n}?</h1><p>Ti restituiamo i soldi in tre giorni. Un ordine annullato non si può riprendere.</p><form method=post><p><button>Sì, annulla l'ordine</button></p></form>{indietro}"
    if che:
        return NON_TROVATA
    righe = [("Mazzo", o["mazzo"]), ("Per", o["per"]), ("Indirizzo", o["indirizzo"]), ("Consegna", f"{a_parole(o['giorno'])}, {FASCE[o['fascia']].lower()}"), ("Biglietto", f"«{_s(o['biglietto'])}»"), ("Stato", o["stato"])]
    corpo = f"<h1>Ordine {n}</h1>{TABELLA}" + "".join(f"<tr><td>{a}</td><td>{b if a == 'Biglietto' else _s(b)}</td></tr>" for a, b in righe) + "</table>"
    if o["stato"] == "annullato":
        return corpo + "<p>Questo ordine è stato annullato.</p>"
    return corpo + f"<p><a href='{qui}/consegna{coda}'>Cambia la consegna</a></p><p><a href='{qui}/biglietto{coda}'>Cambia il biglietto</a></p><p><a href='{qui}/annulla{coda}'>Annulla l'ordine</a></p>"


# ---------------------------------------------------------------- la piscina
APERTURE = {datetime.date(2027, 1, 11 + n).isoformat(): (["12:30", "13:30", "19:00", "20:00"] if (11 + n) % 7 not in (2, 3) else ["10:00", "11:00", "17:00", "18:00", "19:00"]) for n in range(14)}   # 16-17 e 23-24: sabato e domenica
PIENI = {("2027-01-16", "18:00"), ("2027-01-13", "19:00"), ("2027-01-23", "11:00")}


def liberi(g, ora):
    """Quanti posti restano in un turno: inventati, ma sempre gli stessi."""
    if (g, ora) in PIENI:
        return 0
    return 2 + (int(g[-2:]) * 7 + int(ora[:2]) * 5) % 11 - sum(x["giorno"] == g and x["ora"] == ora for x in NUOTATE)


def nuoto(metodo, percorso, chiesto, dati):
    testa = _testa("Piscina Verdolini", "#0a5c7a", ("Home", "/"), ("Nuoto libero", "/libero"), ("Corsi", "/corsi"), ("Tariffe", "/tariffe"))
    parti = [p for p in percorso.split("/") if p]
    da = dati if metodo == "POST" else chiesto
    g, ora = _uno(da, "giorno"), _uno(da, "ora")
    turno = g in APERTURE and ora in APERTURE[g]
    if percorso == "/libero":
        corpo = "<h1>Nuoto libero</h1><p>Si prenota giorno per giorno, un'ora alla volta.</p><ul>" + "".join(f"<li style='margin:8px 0'><a href='/libero/{x}'>{a_parole(x)}</a></li>" for x in APERTURE) + "</ul>"
    elif parti[:1] == ["libero"] and len(parti) == 2 and parti[1] in APERTURE:
        righe = ""
        for o in APERTURE[parti[1]]:
            quanti, q = liberi(parti[1], o), f"?giorno={parti[1]}&ora={o}"
            righe += (f"<tr><td>{o}</td><td>{quanti} {'posto libero' if quanti == 1 else 'posti liberi'}</td><td><a href='/prenota{q}'>Prenota</a></td></tr>" if quanti > 0 else
                      f"<tr><td>{o}</td><td>Al completo</td><td><a href='/attesa{q}'>Lista d'attesa</a></td></tr>")
        corpo = f"<h1>Nuoto libero di {a_parole(parti[1])}</h1>{TABELLA}<tr><th>Ora</th><th>Posti</th><th></th></tr>{righe}</table><p><a href='/libero'>Scegli un altro giorno</a></p>"
    elif percorso in ("/prenota", "/attesa") and turno:
        quando, nome, lista = f"{a_parole(g)} alle {ora}", _uno(dati, "nome"), percorso == "/attesa"
        if not lista and liberi(g, ora) <= 0:
            corpo = f"<h1>Turno al completo</h1><p>Per {quando} non ci sono più posti: la prenotazione non è stata fatta.</p><p><a href='/libero/{g}'>Guarda gli altri orari</a></p>"
        elif metodo == "POST" and nome:
            (ATTESA if lista else NUOTATE).append({"giorno": g, "ora": ora, "nome": nome})
            corpo = f"<h1>{'Sei in lista d’attesa' if lista else 'Posto prenotato'}</h1><p>{_s(nome)}, {quando}.</p>" + ("<p>Ti chiamiamo solo se si libera un posto.</p>" if lista else "<p>Ricordati la cuffia.</p>")
        else:
            sbaglio = _sbagli("La prenotazione non è stata inviata.", ["Manca il nome."]) if metodo == "POST" else ""
            corpo = (f"<h1>{'Lista d’attesa' if lista else 'Prenota'}: {quando}</h1>{sbaglio}<form method=post action='{percorso}'><input type=hidden name=giorno value={g}><input type=hidden name=ora value={ora}>"
                     f"<label for=nome>Nome e cognome</label><input id=nome name=nome><p><button>{'Mettimi in lista' if lista else 'Prenota il posto'}</button></p></form><p><a href='/libero/{g}'>Torna agli orari</a></p>")
    elif percorso == "/corsi":
        corpo = "<h1>Corsi</h1><p>Le iscrizioni ai corsi di primavera si aprono a febbraio, in segreteria.</p>"
    elif percorso == "/tariffe":
        corpo = "<h1>Tariffe</h1><p>Nuoto libero: 6,00 € a ingresso, si paga alla cassa. Sotto i 12 anni: 4,00 €.</p>"
    elif percorso == "/":
        corpo = "<h1>Venticinque metri, sei corsie</h1><p>Per il nuoto libero serve la prenotazione: i posti sono contati.</p><p><a href='/libero'>Prenota il nuoto libero</a></p>"
    else:
        corpo = NON_TROVATA
    return testa + f"<main>{corpo}</main>"


def azzera():
    for x in (RITIRI, RESPINTE, NUOVI_ORDINI, NUOTATE, ATTESA):
        x.clear()
    ORDINI.clear()
    ORDINI.update(copy.deepcopy(PARTENZA))


azzera()
SITI = {"altaquota-verdolini.test": ("Alta Quota - Rifugi", altaquota), "ingombranti-verdolini.test": ("Ritiro ingombranti Verdolini", ingombranti), "sostavolo-verdolini.test": ("SostaVolo - Parcheggi in aeroporto", sostavolo),
        "petali-verdolini.test": ("Petali Verdolini - Fiori a domicilio", petali), "nuoto-verdolini.test": ("Piscina Verdolini", nuoto)}
for _host, (_titolo, _rispondi) in SITI.items():
    sito.aggiungi(_host, _titolo, _rispondi, azzera if _host.startswith("altaquota") else None)   # azzera() li rimette a posto tutti insieme: basta una volta
