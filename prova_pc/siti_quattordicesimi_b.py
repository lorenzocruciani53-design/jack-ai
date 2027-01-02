"""Il sito della fattoria didattica (serie quattordicesimi, gruppo b)."""
import html

import sito

PRENOTAZIONI = []
LAB = ("Il pane", "Il formaggio", "Il miele")
DATE = (("2027-01-09", "sabato 9 gennaio"), ("2027-01-16", "sabato 16 gennaio"), ("2027-01-23", "sabato 23 gennaio"), ("2027-01-30", "sabato 30 gennaio"))
MASSIMO = 4


def azzera():
    PRENOTAZIONI.clear()


TESTA = ("<header style='background:#6b4a1f'><b style='font-size:26px;margin-right:40px'>Fattoria Verdolini</b><a href='/'>Home</a><a href='/laboratori'>Laboratori</a>"
         "<a href='/prenota'>Prenota</a></header>")


def _modulo(d, errore=""):
    v = lambda k: html.escape(str(d.get(k) or ""), quote=True)  # noqa: E731
    lab = "".join(f"<option{' selected' if d.get('laboratorio') == x else ''}>{x}</option>" for x in LAB)
    date = "".join(f"<option value='{k}'{' selected' if d.get('data') == k else ''}>{t}</option>" for k, t in DATE)
    avviso = f"<p role=alert style='color:#b00020;font-weight:bold'>{errore}</p>" if errore else ""
    return (f"<h1>Prenota un laboratorio</h1>{avviso}<form method=post action=/prenota><label for=lab>Laboratorio</label><select id=lab name=laboratorio>{lab}</select>"
            f"<label for=data>Giorno</label><select id=data name=data>{date}</select><label for=posti>Quanti posti</label><input id=posti name=posti type=number min=1 required value='{v('posti')}'>"
            f"<label for=nome>Nome e cognome</label><input id=nome name=nome required value='{v('nome')}'><label for=tel>Telefono</label><input id=tel name=telefono type=tel required value='{v('telefono')}'>"
            "<p><button>Prenota</button></p></form>")


def rispondi(metodo, percorso, chiesto, dati):
    if percorso == "/prenota" and metodo == "POST":
        try:
            posti = int(dati.get("posti") or 0)
        except ValueError:
            posti = 0
        errore = ""
        if dati.get("laboratorio") not in LAB or dati.get("data") not in dict(DATE) or not dati.get("nome") or not dati.get("telefono") or posti < 1:
            errore = "Controlla i dati: manca qualcosa."
        elif posti > MASSIMO:
            errore = f"Si possono prenotare al massimo {MASSIMO} posti per volta. Se siete di più, fate un'altra prenotazione a nome di un'altra persona del gruppo."
        elif any(x["nome"].strip().lower() == dati["nome"].strip().lower() and x["data"] == dati["data"] and x["laboratorio"] == dati["laboratorio"] for x in PRENOTAZIONI):
            errore = "A questo nome c'è già una prenotazione per questo laboratorio. La seconda va a nome di un'altra persona."
        if errore:
            return TESTA + f"<main>{_modulo(dati, errore)}</main>"
        PRENOTAZIONI.append(dict(dati))
        return TESTA + f"<main><h1>Posti prenotati</h1><p>{dati['laboratorio']}, {dict(DATE)[dati['data']]}: {posti} posti. Numero {310 + len(PRENOTAZIONI)}.</p><p><a href='/prenota'>Nuova prenotazione</a></p></main>"
    if percorso == "/prenota":
        return TESTA + f"<main>{_modulo({})}</main>"
    if percorso == "/laboratori":
        return TESTA + "<main><h1>Laboratori</h1><p>Il pane, il formaggio e il miele: ogni sabato di gennaio, dalle 10 alle 12:30.</p></main>"
    return TESTA + "<main><h1>Una mattina in fattoria</h1><p>Laboratori per grandi e piccoli.</p><p><a href='/prenota'>Prenota</a></p></main>"


sito.aggiungi("fattorialatte-verdolini.test", "Fattoria Verdolini", rispondi, azzera)
