"""Lavanderia a domicilio: ritiri gia' prenotati, che si possono spostare o annullare."""
import copy
import urllib.parse

import sito

HOST = "bucato-verdolini.test"
GIORNI = ["martedì 5 gennaio", "giovedì 7 gennaio", "venerdì 8 gennaio", "sabato 9 gennaio", "lunedì 11 gennaio", "sabato 16 gennaio"]
FASCE = ["8-10", "10-12", "15-17", "18-20"]
CLIENTE = ("parisi", "3335550381")
INIZIO = {"B-2071": {"cosa": "Due piumoni matrimoniali", "giorno": "giovedì 7 gennaio", "fascia": "18-20", "stato": "prenotato"},
          "B-2088": {"cosa": "Sei camicie da lavare e stirare", "giorno": "venerdì 8 gennaio", "fascia": "8-10", "stato": "prenotato"}}
RITIRI = copy.deepcopy(INIZIO)


def azzera():
    RITIRI.clear()
    RITIRI.update(copy.deepcopy(INIZIO))


def _giusto(d):
    cognome = str(d.get("cognome") or "").strip().lower()
    tel = "".join(c for c in str(d.get("telefono") or "") if c.isdigit())[-10:]
    return (cognome.split() or [""])[-1] == CLIENTE[0] and tel == CLIENTE[1]


def rispondi(metodo, percorso, chiesto, dati):
    testa = "<header style='background:#1d5c7a'><b style='font-size:26px;margin-right:40px'>Bucato Verdolini</b><a href='/'>I tuoi ritiri</a><a href='/prezzi'>Prezzi</a></header>"
    q = {k: v[0] for k, v in chiesto.items()}
    if metodo == "POST":
        q = dict(dati)
    chi = urllib.parse.urlencode({"cognome": q.get("cognome", ""), "telefono": q.get("telefono", "")})
    nascosti = "".join(f"<input type=hidden name={k} value='{urllib.parse.quote_plus(str(q.get(k, ''))) if k == 'codice' else str(q.get(k, '')).replace(chr(39), '')}'>" for k in ("cognome", "telefono", "codice"))
    codice = q.get("codice", "")
    if percorso == "/prezzi":
        corpo = "<h1>Prezzi</h1><p>Piumone matrimoniale 14 euro, camicia 3 euro. Il ritiro a casa è gratuito.</p>"
    elif percorso in ("/ritiri", "/cambia", "/annulla") and not _giusto(q):
        corpo = "<h1>Non troviamo nessun ritiro</h1><p>Controlla cognome e telefono.</p><p><a href='/'>Riprova</a></p>"
    elif percorso == "/ritiri":
        voci = "".join(f"<div class=carta><h2>{k}</h2><p>{v['cosa']}</p><p>" + (f"Ritiro: <b>{v['giorno']}, fra le {v['fascia']}</b></p><p><a href='/cambia?{chi}&codice={k}'>Cambia giorno o fascia</a></p>"
                       f"<p><a href='/annulla?{chi}&codice={k}'>Annulla questo ritiro</a></p>" if v["stato"] == "prenotato" else "<b>Annullato</b></p>") + "</div>" for k, v in RITIRI.items())
        corpo = f"<h1>I tuoi ritiri</h1><div class=carte>{voci}</div>"
    elif percorso == "/cambia" and codice in RITIRI:
        v = RITIRI[codice]
        if metodo == "POST" and q.get("giorno") in GIORNI and q.get("fascia") in FASCE:
            v["giorno"], v["fascia"] = q["giorno"], q["fascia"]
            corpo = f"<h1>Ritiro spostato</h1><p>{codice}: {v['giorno']}, fra le {v['fascia']}.</p><p><a href='/ritiri?{chi}'>Torna ai tuoi ritiri</a></p>"
        else:
            giorni = "".join(f"<option{' selected' if g == v['giorno'] else ''}>{g}</option>" for g in GIORNI)
            fasce = "".join(f"<option{' selected' if f == v['fascia'] else ''}>{f}</option>" for f in FASCE)
            corpo = (f"<h1>Sposta il ritiro {codice}</h1><p>{v['cosa']}</p><form method=post action=/cambia>{nascosti}<label for=giorno>Giorno</label><select id=giorno name=giorno>{giorni}</select>"
                     f"<label for=fascia>Fascia oraria</label><select id=fascia name=fascia>{fasce}</select><p><button>Salva il cambio</button></p></form>")
    elif percorso == "/annulla" and codice in RITIRI:
        if metodo == "POST":
            RITIRI[codice]["stato"] = "annullato"
            corpo = f"<h1>Ritiro annullato</h1><p><a href='/ritiri?{chi}'>Torna ai tuoi ritiri</a></p>"
        else:
            corpo = f"<h1>Vuoi annullare il ritiro {codice}?</h1><form method=post action=/annulla>{nascosti}<button>Sì, annulla</button></form><p><a href='/ritiri?{chi}'>No, lo tengo</a></p>"
    else:
        corpo = ("<h1>I tuoi ritiri</h1><p>Per vederli, spostarli o annullarli scrivi il cognome e il telefono della prenotazione.</p><form action=/ritiri><label for=cognome>Cognome</label><input id=cognome name=cognome required>"
                 "<label for=telefono>Telefono</label><input id=telefono name=telefono type=tel required><p><button>Mostra</button></p></form>")
    return testa + f"<main>{corpo}</main>"


sito.aggiungi(HOST, "Bucato Verdolini", rispondi, azzera)
