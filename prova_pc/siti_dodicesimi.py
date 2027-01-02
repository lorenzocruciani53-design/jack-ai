"""I due siti della serie «dodicesimi» (26/12/2026).
passolento-verdolini.test: l'iscrizione a una camminata, piu' persone in un modulo solo. La quota dipende dall'eta', lo sconto dei gruppi e' un codice scritto in un'altra pagina, il pranzo
e' gia' spuntato, e se c'e' un minorenne il sito la prima volta dice di no: vuole anche il nome di un genitore (e il telefono senza spazi).
edilcalce-verdolini.test: un ordine di materiali gia' fatto. Si cambia, si rilegge e si conferma: senza la conferma resta quello di prima.
Niente JavaScript: decide tutto il server, cosi' le pagine si provano davvero anche senza un browser."""
import copy
import html
import re
import urllib.parse

import sito


def _e(x):
    return html.escape(str("" if x is None else x), quote=True)


def _euro(q):
    return f"{q:.2f}".replace(".", ",") + " €"


def _parole(x):
    return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*", str(x or ""))


def _uno(dati):
    """Un valore solo per casella, qualunque cosa arrivi: una pagina non deve mai rompersi."""
    return {k: str(v[-1] if isinstance(v, list) and v else "" if v is None or isinstance(v, (list, dict)) else v) for k, v in dati.items()} if isinstance(dati, dict) else {}


def _scelte(nome, voci, presa, vuota="Scegli"):
    """Un menu a tendina. voci = [(valore, testo)]."""
    prima = f"<option value=''>{vuota}</option>" if vuota else ""
    return f"<select id={nome} name={nome} required>{prima}" + "".join(f"<option value='{_e(v)}'{' selected' if v == presa else ''}>{_e(t)}</option>" for v, t in voci) + "</select>"


def _avviso(titolo, righe):
    voci = "".join(f"<li>{_e(x)}</li>" for x in righe)
    return f"<div role=alert style='border:2px solid #b3261e;border-radius:8px;padding:4px 20px;margin-bottom:22px'><p><b>{_e(titolo)}</b></p><ul>{voci}</ul></div>"


# ---------------------------------------------------------------- la camminata di Sant'Antonio
ISCRIZIONI = []
QUOTE = (("bambini", "Fino a 5 anni", 0, 5, 0), ("ragazzi", "Da 6 a 13 anni", 6, 13, 5), ("adulti", "Da 14 a 69 anni", 14, 69, 10), ("senior", "Da 70 anni in su", 70, 110, 6))
GIRI = (("corto", "Giro corto, 4 km"), ("lungo", "Giro lungo, 11 km"))
MAGLIE = ("3-4 anni", "5-6 anni", "7-8 anni", "9-10 anni", "11-12 anni", "S", "M", "L", "XL", "XXL")
RITIRI = ("Venerdì 15 gennaio, dalle 17 alle 19", "Sabato 16 gennaio, dalle 10 alle 12", "Domenica 17 gennaio, prima della partenza")
CODICE, PRANZO = "INSIEME27", 8


def _modulo(quanti, d, errori):
    """Il modulo per `quanti` persone. `d` e' quello che era stato scritto (vuoto la prima volta): dopo un rifiuto si ritrova tutto com'era."""
    persone = ""
    for i in range(1, quanti + 1):
        giri = "".join(f"<label style='display:inline;margin-right:24px'><input type=radio name=giro{i} value={k} style='width:auto' required{' checked' if d.get(f'giro{i}') == k else ''}> {t}</label>" for k, t in GIRI)
        quota = _scelte(f"quota{i}", [(q[0], f"{q[1]}: {_euro(q[4]) if q[4] else 'gratis'}") for q in QUOTE], d.get(f"quota{i}"))
        maglia = _scelte(f"maglia{i}", [(m, m) for m in MAGLIE], d.get(f"maglia{i}"))
        nome, eta = _e(d.get(f"nome{i}")), _e(d.get(f"eta{i}"))
        persone += f"""<fieldset style='margin:0 0 22px;padding:2px 22px 20px'><legend>Persona {i}</legend><label for=nome{i}>Nome e cognome</label><input id=nome{i} name=nome{i} value='{nome}' required>
<label for=eta{i}>Età il giorno della camminata</label><input id=eta{i} name=eta{i} type=number min=0 max=110 value='{eta}' required><p>{giri}</p>
<label for=quota{i}>Quota</label>{quota}<label for=maglia{i}>Maglietta</label>{maglia}</fieldset>"""
    minorenni = "genitore" in d or any(re.fullmatch(r"\d{1,2}", str(d.get(f"eta{i}") or "").strip()) and int(d[f"eta{i}"]) < 18 for i in range(1, quanti + 1))
    genitore = f"<label for=genitore>Nome e cognome di un genitore dei minorenni</label><input id=genitore name=genitore value='{_e(d.get('genitore'))}'>" if errori and minorenni else ""
    ritiro = _scelte("ritiro", [(r, r) for r in RITIRI], d.get("ritiro"))
    pranzo, regole = " checked" if not d or d.get("pranzo") else "", " checked" if d.get("regolamento") else ""
    return f"""<h1>Iscrizione</h1>{_avviso("L'iscrizione non è partita. Da sistemare:", errori) if errori else ''}<form method=post action=/iscriviti><input type=hidden name=quanti value={quanti}>{persone}
<label for=telefono>Telefono di chi iscrive</label><input id=telefono name=telefono type=tel value='{_e(d.get("telefono"))}' required>{genitore}
<label for=ritiro>Quando passate a prendere le magliette</label>{ritiro}
<label for=codice>Codice sconto (chi ce l'ha)</label><input id=codice name=codice value='{_e(d.get("codice"))}'>
<p><label style='display:inline'><input type=checkbox name=pranzo value=si{pranzo}> Pranzo all'arrivo per tutti: polenta, salsiccia e dolce, {PRANZO} € a testa</label></p>
<p><label style='display:inline'><input type=checkbox name=regolamento value=si required{regole}> Abbiamo letto il <a href=/regolamento>regolamento</a></label></p><p><button>Invia l'iscrizione</button></p></form>"""


def _leggi(d, quanti):
    """Quello che il sito controlla prima di accettare: (che cosa non va, l'iscrizione)."""
    errori, persone = [], []
    for i in range(1, quanti + 1):
        nome, eta = " ".join(str(d.get(f"nome{i}") or "").split()), str(d.get(f"eta{i}") or "").strip()
        p = {"nome": nome, "eta": int(eta) if re.fullmatch(r"\d{1,3}", eta) else None, "giro": d.get(f"giro{i}"), "quota": d.get(f"quota{i}"), "maglia": d.get(f"maglia{i}")}
        chi, quota = nome or f"Persona {i}", next((q for q in QUOTE if q[0] == p["quota"]), None)
        if len(_parole(nome)) < 2:
            errori.append(f"Persona {i}: scrivi il nome e il cognome.")
        if p["eta"] is None or p["eta"] > 110:
            errori.append(f"{chi}: scrivi l'età.")
        if p["giro"] not in dict(GIRI):
            errori.append(f"{chi}: scegli il giro.")
        if not quota:
            errori.append(f"{chi}: scegli la quota.")
        elif p["eta"] is not None and not quota[2] <= p["eta"] <= quota[3]:
            errori.append(f"{chi}: la quota «{quota[1]}» non va bene per chi ha {p['eta']} anni.")
        if p["maglia"] not in MAGLIE:
            errori.append(f"{chi}: scegli la maglietta.")
        persone.append(p)
    telefono, genitore, codice = str(d.get("telefono") or "").strip(), " ".join(str(d.get("genitore") or "").split()), re.sub(r"\s", "", str(d.get("codice") or "")).upper()
    if not re.fullmatch(r"\d{9,13}", telefono):
        errori.append("Il telefono va scritto tutto attaccato, solo con i numeri.")
    if any(p["eta"] is not None and p["eta"] < 18 for p in persone) and len(_parole(genitore)) < 2:
        errori.append("Ci sono dei minorenni: sotto al telefono scrivi il nome e il cognome di un genitore.")
    if codice and codice != CODICE:
        errori.append("Questo codice sconto non esiste.")
    elif codice and quanti < 3:
        errori.append("Il codice dei gruppi vale da tre persone in su.")
    if d.get("ritiro") not in RITIRI:
        errori.append("Scegli quando passate a prendere le magliette.")
    if not d.get("regolamento"):
        errori.append("Bisogna leggere il regolamento.")
    return errori, {"persone": persone, "telefono": telefono, "genitore": genitore, "codice": codice, "ritiro": d.get("ritiro"), "pranzo": bool(d.get("pranzo"))}


def camminata(metodo, percorso, chiesto, dati):
    testa = ("<header style='background:#4b5d23'><b style='font-size:26px;margin-right:40px'>Passolento Verdolini</b><a href='/'>La camminata</a><a href='/percorsi'>I percorsi</a><a href='/quote'>Quote e sconti</a>"
             "<a href='/regolamento'>Regolamento</a><a href='/iscriviti'>Iscriviti</a></header>")
    dati = _uno(dati)
    if percorso == "/iscriviti" and metodo == "POST":
        quanti = int(dati["quanti"]) if re.fullmatch(r"[1-8]", str(dati.get("quanti") or "")) else 1
        errori, iscrizione = _leggi(dati, quanti)
        if not errori:
            ISCRIZIONI.append(iscrizione)
            return "vai", f"/fatto?n={len(ISCRIZIONI)}"
        corpo = _modulo(quanti, dati, errori)
    elif percorso == "/iscriviti":
        quanti = (chiesto.get("quanti") or [""])[0]
        if re.fullmatch(r"[1-8]", quanti):
            corpo = _modulo(int(quanti), {}, [])
        else:
            voci = "".join(f"<option>{n}</option>" for n in range(1, 9))
            corpo = f"<h1>Iscrizione</h1><p>Un modulo solo per tutti quelli che vengono insieme.</p><form action=/iscriviti><label for=quanti>In quanti siete?</label><select id=quanti name=quanti>{voci}</select><p><button>Avanti</button></p></form>"
    elif percorso == "/fatto":
        n = (chiesto.get("n") or [""])[0]
        i = ISCRIZIONI[int(n) - 1] if re.fullmatch(r"\d{1,3}", n) and 0 < int(n) <= len(ISCRIZIONI) else None
        if not i:
            return "vai", "/iscriviti"
        prezzi = {q[0]: q[4] for q in QUOTE}
        costo = sum(prezzi[p["quota"]] for p in i["persone"]) * (0.9 if i["codice"] else 1) + (PRANZO * len(i["persone"]) if i["pranzo"] else 0)
        righe = "".join(f"<li>{_e(p['nome'])}, {p['eta']} anni: {dict(GIRI)[p['giro']].lower()}, maglietta {p['maglia']}</li>" for p in i["persone"])
        corpo = (f"<h1>Iscrizione ricevuta</h1><p>Numero {140 + int(n)}. Ci vediamo domenica 17 gennaio!</p><ul>{righe}</ul><p>Magliette: {_e(i['ritiro'])}. Pranzo: {'sì' if i['pranzo'] else 'no'}.</p>"
                 f"<p>Da pagare al banco la mattina della camminata: <b>{_euro(costo)}</b>.</p>")
    elif percorso == "/percorsi":
        corpo = ("<h1>I percorsi</h1><h2>Giro corto, 4 km</h2><p>Quasi tutto in piano, lungo il fosso e fino al mulino. Va bene per i bambini e per i passeggini.</p>"
                 "<h2>Giro lungo, 11 km</h2><p>Si sale alla cappella e si torna per il bosco: 300 metri di dislivello, ci vogliono scarpe buone.</p><p>Il ristoro a metà strada c'è per tutti e due.</p>")
    elif percorso == "/quote":
        righe = "".join(f"<tr><td>{q[1]}</td><td>{_euro(q[4]) if q[4] else 'gratis'}</td></tr>" for q in QUOTE)
        corpo = (f"<h1>Quote e sconti</h1><table border=1 cellpadding=8 style='border-collapse:collapse'><tr><th>Età</th><th>Quota</th></tr>{righe}</table><p>Conta l'età che si ha il giorno della camminata. "
                 "Nella quota ci sono la maglietta e il ristoro; il pranzo è a parte e lo prende chi vuole.</p><h2>Gruppi e famiglie</h2><p>Chi si iscrive in tre o più con un modulo solo paga il 10% in meno: "
                 f"basta scrivere <b>{CODICE}</b> nella casella del codice sconto.</p><p>Si paga al banco, la mattina della camminata.</p>")
    elif percorso == "/regolamento":
        corpo = ("<h1>Regolamento</h1><ul><li>La camminata non è una gara: si va al passo del più lento.</li><li>I minorenni vengono con un adulto e con il consenso di un genitore.</li>"
                 "<li>I cani sono i benvenuti, al guinzaglio.</li><li>Si parte anche con la pioggia; con la neve si rimanda di una settimana.</li></ul>")
    else:
        corpo = ("<h1>Camminata di Sant'Antonio</h1><p><b>Domenica 17 gennaio 2027</b>, partenza alle 9:30 da piazza della Fonte. Due percorsi, il ristoro a metà strada, la maglietta per tutti e, "
                 "per chi vuole, il pranzo all'arrivo.</p><p>L'anno scorso eravamo in 212, e pioveva.</p><p><a href='/iscriviti'>Iscriviti</a></p>")
    return testa + f"<main>{corpo}</main>" + sito.VELO


sito.aggiungi("passolento-verdolini.test", "Passolento Verdolini - Camminata di Sant'Antonio", camminata, ISCRIZIONI.clear)


# ---------------------------------------------------------------- la rivendita di materiali per l'edilizia
GIORNI = ("lunedì 18 gennaio 2027", "martedì 19 gennaio 2027", "mercoledì 20 gennaio 2027", "giovedì 21 gennaio 2027", "venerdì 22 gennaio 2027")
FASCE = ("7:30 - 9:00", "9:00 - 11:00", "11:00 - 13:00", "14:00 - 16:00")
PREZZI = {"Cemento grigio, sacco da 25 kg": 5.20, "Cemento bianco, sacco da 25 kg": 9.80, "Sabbia lavata, sacco da 25 kg": 3.40, "Mattoni forati 8x25x25": 0.85, "Colla per piastrelle, sacco da 25 kg": 11.50,
          "Rete elettrosaldata 2x1 m": 6.90, "Guaina liquida, secchio da 20 kg": 48.00}
PRIMA = {
    "4417": {"cognome": "Tozzi", "chi": "Loris Tozzi", "stato": "confermato", "giorno": "martedì 19 gennaio 2027", "fascia": "9:00 - 11:00", "indirizzo": "Via della Fonte 21, Norma", "telefono": "333 5550152",
             "note": "Il camion grande non passa sotto l'arco.",
             "voci": {"Cemento grigio, sacco da 25 kg": 10, "Cemento bianco, sacco da 25 kg": 3, "Sabbia lavata, sacco da 25 kg": 20, "Mattoni forati 8x25x25": 120, "Colla per piastrelle, sacco da 25 kg": 6}},
    "4471": {"cognome": "Rocchi", "chi": "Mirella Rocchi", "stato": "confermato", "giorno": "giovedì 21 gennaio 2027", "fascia": "11:00 - 13:00", "indirizzo": "Contrada Pozzo Nuovo 3, Cori", "telefono": "333 5550157",
             "note": "", "voci": {"Guaina liquida, secchio da 20 kg": 2, "Rete elettrosaldata 2x1 m": 8, "Cemento grigio, sacco da 25 kg": 15}}}
ORDINI, BOZZE, CONFERME = {}, {}, []


def rimetti_ordini():
    ORDINI.clear()
    ORDINI.update(copy.deepcopy(PRIMA))
    BOZZE.clear()
    CONFERME.clear()


def _mostra(o):
    righe = "".join(f"<tr><td>{_e(a)}</td><td>{q}</td><td>{_euro(PREZZI[a])}</td><td>{_euro(PREZZI[a] * q)}</td></tr>" for a, q in o["voci"].items() if q)
    totale = sum(PREZZI[a] * q for a, q in o["voci"].items())
    return (f"<table border=1 cellpadding=8 style='border-collapse:collapse'><tr><th>Articolo</th><th>Quantità</th><th>Prezzo</th><th>Totale</th></tr>{righe}<tr><td colspan=3><b>In tutto</b></td><td><b>{_euro(totale)}</b></td></tr></table>"
            f"<h2>Consegna</h2><p>{_e(o['giorno'])}, ore {_e(o['fascia'])}<br>{_e(o['indirizzo'])}<br>Telefono {_e(o['telefono'])}</p>" + (f"<p>Note per l'autista: {_e(o['note'])}</p>" if o["note"] else ""))


def edilizia(metodo, percorso, chiesto, dati):
    testa = ("<header style='background:#8a4b14'><b style='font-size:26px;margin-right:40px'>Edilcalce Verdolini</b><a href='/'>Home</a><a href='/listino'>Listino</a><a href='/consegne'>Consegne</a>"
             "<a href='/ordine'>Il tuo ordine</a></header>")
    dati = _uno(dati)
    parti = [urllib.parse.unquote(p) for p in percorso.split("/") if p]
    corpo = ""
    if parti == ["ordine"]:
        sbagliato = ""
        if metodo == "POST":
            numero, cognome = re.sub(r"\D", "", str(dati.get("numero") or "")), str(dati.get("cognome") or "").strip().lower()
            if numero in ORDINI and ORDINI[numero]["cognome"].lower() == cognome:
                return "vai", f"/ordine/{numero}/{urllib.parse.quote(cognome)}"
            sbagliato = _avviso("Non troviamo questo ordine.", ["Controlla il numero e il cognome: sono sul messaggio che ti è arrivato."])
        corpo = f"""<h1>Il tuo ordine</h1>{sbagliato}<p>Per vederlo, cambiarlo o annullarlo.</p><form method=post action=/ordine><label for=numero>Numero dell'ordine</label><input id=numero name=numero value='{_e(dati.get("numero"))}' required>
<label for=cognome>Cognome</label><input id=cognome name=cognome value='{_e(dati.get("cognome"))}' required><p><button>Mostra l'ordine</button></p></form>"""
    elif parti[:1] == ["ordine"]:
        numero, chi, passo = parti[1], parti[2] if len(parti) > 2 else "", parti[3] if len(parti) > 3 else ""
        o, qui = ORDINI.get(numero), f"/ordine/{numero}/{urllib.parse.quote(chi)}"
        if not o or o["cognome"].lower() != chi.lower():
            return "vai", "/ordine"
        if passo and o["stato"] != "confermato":
            return "vai", qui
        if passo == "modifica":
            errori, d = [], {**{f"q{i}": q for i, q in enumerate(o["voci"].values(), 1)}, **{k: o[k] for k in ("giorno", "fascia", "indirizzo", "telefono", "note")}}
            if numero in BOZZE and metodo == "GET":   # «Torna a cambiare»: si ritrova quello che si era scritto
                d.update({f"q{i}": q for i, q in enumerate(BOZZE[numero]["voci"].values(), 1)}, **{k: BOZZE[numero][k] for k in ("giorno", "fascia", "indirizzo", "telefono", "note")})
            if metodo == "POST":
                d.update({k: str(v).strip() for k, v in dati.items()})
                voci = {}
                for i, a in enumerate(o["voci"], 1):
                    if not re.fullmatch(r"\d{1,3}", str(d[f"q{i}"])):
                        errori.append(f"{a}: scrivi quanti ne vuoi, oppure 0.")
                    else:
                        voci[a] = int(d[f"q{i}"])
                if not errori and not any(voci.values()):
                    errori.append("Non resta niente nell'ordine: se non lo vuoi più, annullalo.")
                if d["giorno"] not in GIORNI or d["fascia"] not in FASCE:
                    errori.append("Scegli il giorno e l'ora della consegna.")
                if not d["indirizzo"] or not d["telefono"]:
                    errori.append("Servono l'indirizzo e il telefono.")
                if not errori:
                    BOZZE[numero] = {"voci": voci, **{k: d[k] for k in ("giorno", "fascia", "indirizzo", "telefono", "note")}}
                    return "vai", qui + "/riepilogo"
            righe = "".join(f"<tr><td><label for=q{i} style='margin:0'>{_e(a)}</label></td><td><input id=q{i} name=q{i} type=number min=0 max=999 value='{_e(d[f'q{i}'])}' style='width:110px' required></td></tr>" for i, a in enumerate(o["voci"], 1))
            corpo = f"""<h1>Cambia l'ordine {numero}</h1>{_avviso("Non ci siamo ancora:", errori) if errori else ''}<form method=post action='{qui}/modifica'><p>Scrivi le quantità che vuoi. Quello che non ti serve più mettilo a 0.</p>
<table cellpadding=6>{righe}</table><h2>Consegna</h2><label for=giorno>Giorno</label>{_scelte("giorno", [(g, g) for g in GIORNI], d["giorno"], "")}<label for=fascia>Ora</label>{_scelte("fascia", [(f, f) for f in FASCE], d["fascia"], "")}
<label for=indirizzo>Indirizzo</label><input id=indirizzo name=indirizzo value='{_e(d["indirizzo"])}' required><label for=telefono>Telefono</label><input id=telefono name=telefono type=tel value='{_e(d["telefono"])}' required>
<label for=note>Note per l'autista</label><textarea id=note name=note rows=3>{_e(d["note"])}</textarea><p><button>Avanti</button> <a href='{qui}'>Lascia tutto com'è</a></p></form>"""
        elif passo == "riepilogo" and numero in BOZZE:
            corpo = (f"<h1>Va bene così?</h1><p><b>Le modifiche non sono ancora partite.</b> Rileggi e conferma: fino ad allora vale l'ordine di prima.</p>{_mostra(BOZZE[numero])}"
                     f"<form method=post action='{qui}/conferma'><p><button>Conferma le modifiche</button> <a href='{qui}/modifica'>Torna a cambiare</a></p></form>")
        elif passo == "conferma" and metodo == "POST" and numero in BOZZE:
            nuovo = BOZZE.pop(numero)
            nuovo["voci"] = {a: q for a, q in nuovo["voci"].items() if q}
            o.update(nuovo)
            CONFERME.append(numero)
            return "vai", qui + "/fatto"
        elif passo == "annulla" and metodo == "POST":
            o["stato"] = "annullato"
            BOZZE.pop(numero, None)
            return "vai", qui
        elif passo == "annulla":
            corpo = f"<h1>Annulli l'ordine {numero}?</h1><p>La merce torna in magazzino e la consegna salta.</p><form method=post action='{qui}/annulla'><p><button>Sì, annulla l'ordine</button> <a href='{qui}'>No, lo tengo</a></p></form>"
        elif passo in ("", "fatto"):
            detto = "<p role=status><b>Ordine aggiornato.</b> Le modifiche sono confermate.</p>" if passo else ""
            bottone = "display:inline-block;padding:10px 22px;margin-right:26px;background:#7a2e1d;color:#fff;border-radius:6px;text-decoration:none"
            comandi = f"<p><a href='{qui}/modifica' style='{bottone}'>Cambia l'ordine</a><a href='{qui}/annulla'>Annulla l'ordine</a></p>" if o["stato"] == "confermato" else ""
            corpo = f"<h1>Ordine {numero}</h1>{detto}<p>A nome {_e(o['chi'])}. Stato: <b>{o['stato']}</b>. Si paga alla consegna.</p>{_mostra(o)}{comandi}"
        else:
            return "vai", qui
    elif parti == ["listino"]:
        corpo = "<h1>Listino</h1><table border=1 cellpadding=8 style='border-collapse:collapse'><tr><th>Articolo</th><th>Prezzo</th></tr>" + "".join(f"<tr><td>{_e(a)}</td><td>{_euro(p)}</td></tr>" for a, p in PREZZI.items()) + "</table>"
    elif parti == ["consegne"]:
        corpo = "<h1>Consegne</h1><p>Dal lunedì al venerdì, col camion piccolo dove quello grande non passa. L'ordine si può cambiare o annullare fino al giorno prima.</p>"
    else:
        corpo = ("<h1>Tutto per il cantiere</h1><p>Cemento, sabbia, mattoni, colle e guaine: ordini dal telefono e te li portiamo sul posto.</p><p>Il magazzino è aperto dal lunedì al sabato, dalle 7 alle 12.</p>"
                 "<p><a href='/ordine'>Hai già ordinato? Guarda o cambia il tuo ordine</a></p>")
    return testa + f"<main>{corpo}</main>" + sito.VELO


rimetti_ordini()
sito.aggiungi("edilcalce-verdolini.test", "Edilcalce Verdolini - Materiali per l'edilizia", edilizia, rimetti_ordini)
