"""Cooperativa della legna: ordini gia' fatti, che si possono modificare o disdire."""
import copy
import urllib.parse

import sito

HOST = "cooplegna-verdolini.test"
GIORNI = ["mercoledì 13 gennaio", "sabato 16 gennaio", "mercoledì 20 gennaio", "sabato 23 gennaio"]
QUANTITA = ["5", "10", "15", "20", "25"]
CLIENTE = ("fiore", "3335550742")
INIZIO = {"L-614": {"legna": "Faggio", "dove": "Via delle Querce 4, casa", "quintali": "10", "giorno": "sabato 16 gennaio", "stato": "confermato"},
          "L-627": {"legna": "Quercia", "dove": "Strada del Monte 31, baita", "quintali": "5", "giorno": "mercoledì 20 gennaio", "stato": "confermato"}}
ORDINI = copy.deepcopy(INIZIO)


def azzera():
    ORDINI.clear()
    ORDINI.update(copy.deepcopy(INIZIO))


def _giusto(d):
    cognome = str(d.get("cognome") or "").strip().lower()
    tel = "".join(c for c in str(d.get("telefono") or "") if c.isdigit())[-10:]
    return (cognome.split() or [""])[-1] == CLIENTE[0] and tel == CLIENTE[1]


def rispondi(metodo, percorso, chiesto, dati):
    testa = "<header style='background:#5a3a1a'><b style='font-size:26px;margin-right:40px'>Cooperativa Legna Verdolini</b><a href='/'>I miei ordini</a><a href='/listino'>Listino</a></header>"
    q = {k: v[0] for k, v in chiesto.items()}
    if metodo == "POST":
        q = dict(dati)
    chi = urllib.parse.urlencode({"cognome": q.get("cognome", ""), "telefono": q.get("telefono", "")})
    nascosti = "".join(f"<input type=hidden name={k} value='{str(q.get(k, '')).replace(chr(39), '')}'>" for k in ("cognome", "telefono", "codice"))
    codice = q.get("codice", "")
    if percorso == "/listino":
        corpo = "<h1>Listino</h1><p>Faggio 17 euro al quintale, quercia 16. Si ordina a multipli di 5 quintali.</p>"
    elif percorso in ("/ordini", "/modifica", "/disdici") and not _giusto(q):
        corpo = "<h1>Nessun ordine trovato</h1><p>Controlla cognome e telefono.</p><p><a href='/'>Riprova</a></p>"
    elif percorso == "/ordini":
        voci = "".join(f"<div class=carta><h2>Ordine {k}</h2><p>{v['legna']}, <b>{v['quintali']} quintali</b><br>{v['dove']}</p><p>" + (f"Consegna: {v['giorno']}</p><p><a href='/modifica?{chi}&codice={k}'>Modifica l'ordine</a></p>"
                       f"<p><a href='/disdici?{chi}&codice={k}'>Disdici</a></p>" if v["stato"] == "confermato" else "<b>Disdetto</b></p>") + "</div>" for k, v in ORDINI.items())
        corpo = f"<h1>I miei ordini</h1><div class=carte>{voci}</div>"
    elif percorso == "/modifica" and codice in ORDINI:
        v = ORDINI[codice]
        if metodo == "POST" and q.get("quintali") in QUANTITA and q.get("giorno") in GIORNI:
            v["quintali"], v["giorno"] = q["quintali"], q["giorno"]
            corpo = f"<h1>Ordine aggiornato</h1><p>{codice}: {v['quintali']} quintali, consegna {v['giorno']}.</p><p><a href='/ordini?{chi}'>Torna agli ordini</a></p>"
        else:
            quanti = "".join(f"<option{' selected' if x == v['quintali'] else ''}>{x}</option>" for x in QUANTITA)
            giorni = "".join(f"<option{' selected' if g == v['giorno'] else ''}>{g}</option>" for g in GIORNI)
            corpo = (f"<h1>Modifica l'ordine {codice}</h1><p>{v['legna']}, {v['dove']}</p><form method=post action=/modifica>{nascosti}<label for=quintali>Quintali</label><select id=quintali name=quintali>{quanti}</select>"
                     f"<label for=giorno>Giorno di consegna</label><select id=giorno name=giorno>{giorni}</select><p><button>Conferma le modifiche</button></p></form>")
    elif percorso == "/disdici" and codice in ORDINI:
        if metodo == "POST":
            ORDINI[codice]["stato"] = "disdetto"
            corpo = f"<h1>Ordine disdetto</h1><p><a href='/ordini?{chi}'>Torna agli ordini</a></p>"
        else:
            corpo = f"<h1>Disdire l'ordine {codice}?</h1><form method=post action=/disdici>{nascosti}<button>Sì, disdici</button></form><p><a href='/ordini?{chi}'>No, lo tengo</a></p>"
    else:
        corpo = ("<h1>I miei ordini</h1><p>Per vederli o cambiarli servono il cognome e il telefono lasciati con l'ordine.</p><form action=/ordini><label for=cognome>Cognome</label><input id=cognome name=cognome required>"
                 "<label for=telefono>Telefono</label><input id=telefono name=telefono type=tel required><p><button>Entra</button></p></form>")
    return testa + f"<main>{corpo}</main>"


sito.aggiungi(HOST, "Cooperativa Legna Verdolini", rispondi, azzera)
