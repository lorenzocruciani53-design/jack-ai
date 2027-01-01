"""Il sito del parco (serie tredicesimi, gruppo b)."""
import datetime
import html

import sito

PRENOTAZIONI = []
AREE = {"Gazebo grande": 30, "Gazebo piccolo": 10, "Tavoli sul prato": 40}
OCCUPATI = {("Gazebo grande", "2027-01-10"), ("Gazebo piccolo", "2027-01-17"), ("Gazebo grande", "2027-01-24")}


def azzera():
    PRENOTAZIONI.clear()


TESTA = ("<header style='background:#2f5d2a'><b style='font-size:26px;margin-right:40px'>Parco delle Querce</b><a href='/'>Home</a><a href='/aree'>Le aree</a>"
         "<a href='/prenota'>Prenota un'area</a></header>")


def _modulo(d, errore=""):
    v = lambda k: html.escape(str(d.get(k) or ""), quote=True)  # noqa: E731
    voci = "".join(f"<option{' selected' if d.get('area') == a else ''}>{a}</option>" for a in AREE)
    avviso = f"<p role=alert style='color:#b00020;font-weight:bold'>{errore}</p>" if errore else ""
    return (f"<h1>Prenota un'area</h1>{avviso}<form method=post action=/prenota><label for=area>Area</label><select id=area name=area>{voci}</select>"
            f"<label for=data>Giorno</label><input id=data name=data type=date required value='{v('data')}'><label for=persone>Quante persone</label><input id=persone name=persone type=number min=1 required value='{v('persone')}'>"
            f"<p><label style='display:inline'><input type=checkbox name=griglia{' checked' if d.get('griglia') else ''}> Voglio usare la griglia</label></p>"
            f"<label for=nome>Nome e cognome</label><input id=nome name=nome required value='{v('nome')}'><label for=tel>Cellulare</label><input id=tel name=telefono type=tel required value='{v('telefono')}'>"
            "<p><button>Invia la prenotazione</button></p></form>")


def rispondi(metodo, percorso, chiesto, dati):
    if percorso == "/prenota" and metodo == "POST":
        area, giorno = dati.get("area"), dati.get("data") or ""
        try:
            g, quanti = datetime.date.fromisoformat(giorno), int(dati.get("persone") or 0)
        except ValueError:
            return TESTA + f"<main>{_modulo(dati, 'Controlla il giorno e il numero di persone.')}</main>"
        errore = ""
        if area not in AREE or not dati.get("nome") or not dati.get("telefono"):
            errore = "Mancano dei dati."
        elif g.weekday() < 5 or g < datetime.date(2027, 1, 2):
            errore = "Le aree si prenotano solo di sabato e domenica, dal 2 gennaio 2027."
        elif (area, giorno) in OCCUPATI:
            errore = f"Il {g.day:02}/{g.month:02}/{g.year} l'area «{area}» è già prenotata. Scegli un altro giorno o un'altra area."
        elif not 1 <= quanti <= AREE[area]:
            errore = f"L'area «{area}» tiene al massimo {AREE[area]} persone."
        if errore:
            return TESTA + f"<main>{_modulo(dati, errore)}</main>"
        PRENOTAZIONI.append(dict(dati))
        return TESTA + f"<main><h1>Prenotazione confermata</h1><p>{area}, {g.day:02}/{g.month:02}/{g.year}, {quanti} persone. Numero {640 + len(PRENOTAZIONI)}.</p></main>"
    if percorso == "/prenota":
        return TESTA + f"<main>{_modulo({})}</main>"
    if percorso == "/aree":
        righe = "".join(f"<li>{a}: fino a {n} persone</li>" for a, n in AREE.items())
        return TESTA + f"<main><h1>Le aree</h1><ul>{righe}</ul><p>La griglia è disponibile su richiesta.</p></main>"
    return TESTA + "<main><h1>Il parco</h1><p>Aree picnic nel verde, si prenotano per il fine settimana.</p><p><a href='/prenota'>Prenota un'area</a></p></main>"


sito.aggiungi("parcoquerce-verdolini.test", "Parco delle Querce", rispondi, azzera)
