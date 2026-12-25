"""Il ricordo dei programmi (app/ricordo.py): che cosa si segna, che cosa mai, quando si racconta e quando si dimentica.

    python tests/test_ricordo.py
"""
import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CASA = pathlib.Path(tempfile.mkdtemp())
os.environ.update(JACK_PC_DATI=str(CASA), JACK_SENZA_CORNICE="1", SUPABASE_URL="", SUPABASE_KEY="")

from app import agente_pc, insieme, passi_pc, pc_strumenti, ricordo, riscontro  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def chat(quale):
    insieme.ADESSO.set(insieme.Chi(quale, ""))


EXCEL = {"app": "excel.exe", "finestra": "Bilancio.xlsx - Excel", "elementi": []}
BENE, VUOTO = {"effetto": "cambiato", "a_vuoto": False, "atteso": None}, {"effetto": "niente", "a_vuoto": True, "atteso": None}


def fai(gesto, nome="", tipo="Button", dati=EXCEL, come=BENE, **a):
    ricordo.segna(gesto, {**a, "_elemento": {"n": nome, "t": tipo}} if nome else a, come, dati)


def file():
    f = CASA / "programmi_ricordati.json"
    return f.read_text(encoding="utf-8") if f.exists() else ""


def esporta():
    ricordo.segna("clicca_elemento", {"_elemento": {"via": ["File", "Esporta…"]}}, BENE, EXCEL)
    fai("scrivi_testo", "Nome file", "Edit", testo="stipendi segreti 2026", invio=False)
    fai("scrivi_testo", "Tipo file", "ComboBox", testo="PDF")
    fai("clicca_elemento", "Salva")


chat("a")
ver(ricordo.racconta(EXCEL) == "", "la prima volta non sa niente")
esporta()
ver(file() == "", "si scrive solo a richiesta finita")
ricordo.finito()
chat("b")
t = ricordo.racconta(EXCEL)
ver("- «File > Esporta…» → riempi «Nome file» → scegli in «Tipo file» → «Salva»" in t and t.startswith("\n\nRICORDO: ") and "«excel»" in t, "la volta dopo racconta la strada", t)
ver("segreti" not in file() and "Bilancio" not in file(), "quello che si scrive e il titolo del file non ci finiscono", file())
ver(ricordo.racconta(EXCEL) == "", "una volta sola per richiesta")
esporta(); ricordo.finito()
ver("(2 volte)" in ricordo.racconta(EXCEL), "la stessa strada si conta", ricordo.racconta(EXCEL)); ricordo.finito()

# --- strade pulite
fai("clicca_elemento", "Home", "TabItem"); fai("clicca_elemento", "Inserisci", "TabItem"); fai("clicca_elemento", "Tabella"); fai("clicca_elemento", "Elimina tutto")
fai("premi_tasti", tasti="esc"); fai("clicca_elemento", "OK"); ricordo.finito()
t = ricordo.racconta(EXCEL); ricordo.finito()
ver("- «Inserisci» → «Tabella» → «OK»" in t, "le schede provate e i passi tornati indietro non restano", t)
fai("clicca_elemento", "Rinomina", come=VUOTO); fai("clicca_elemento", "Rinomina", doppio=True); ricordo.finito()
t = ricordo.racconta(EXCEL); ricordo.finito()
ver("- «Rinomina» qui non fa niente: funziona doppio clic su «Rinomina»" in t, "un gesto che li' non fa niente, e quello che funziona", t)
n = len(json.loads(file())["qui"]["excel.exe"]["strade"])
fai("clicca_elemento", "Uno"); fai("clicca_elemento", "Due", come={**BENE, "atteso": False}); ricordo.finito()
ver(len(json.loads(file())["qui"]["excel.exe"]["strade"]) == n, "un gesto che non ha dato quello che ci si aspettava non fa strada")
fai("clicca_elemento", "Uno"); fai("clicca_elemento", "Due"); ricordo.butta(); ricordo.finito()
ver("«Due»" not in file(), "se l'utente ferma Jack non si segna niente")

# --- quello che non si segna mai
prima = file()
for dati, che in (({"app": "WhatsApp.exe"}, "WhatsApp"), ({"app": "chrome.exe", "finestra": "Nuova scheda - Google Chrome (Incognito)", "url": "https://esempio.it"}, "in incognito"),
                  ({"url": "https://mail.google.com/mail"}, "la posta"), ({"url": "https://www.intesasanpaolo.com"}, "la banca"), ({"app": "1Password.exe"}, "le password"),
                  ({"app": "chrome.exe", "elementi": []}, "un browser di cui non si legge l'indirizzo"), (None, "una finestra che non si legge")):
    ver(ricordo.dove(dati) == "", f"mai: {che}", ricordo.dove(dati))
    fai("clicca_elemento", "Alfa", dati=dati); fai("clicca_elemento", "Beta", dati=dati); ricordo.finito()
for tipo, nome in (("DataItem", "Mario Verdolini"), ("Hyperlink", "Referto di Mario"), ("ListItem", "contratto.pdf"), ("Text", "ciao"), ("Button", "mario@esempio.it"), ("Button", "Bolletta 20261223")):
    fai("clicca_elemento", nome, tipo); fai("clicca_elemento", nome + " bis", tipo)
fai("clicca_elemento", "Invia", manda_a="Verdolini"); fai("clicca_elemento", "Invia tutto", confermato=True); ricordo.finito()
ver(file() == prima, "righe, link, file, numeri lunghi e invii non si segnano", file())
ver(ricordo.dove({"app": "chrome.exe", "elementi": [{"t": "Edit", "n": "Barra degli indirizzi e di ricerca", "v": "www.trenitalia.com/orari?da=Forli"}]}) == "sito trenitalia.com",
    "nel browser dell'utente conta il sito, senza il resto dell'indirizzo")

# --- quando non torna piu'
ricordo.non_c_e("Salva", EXCEL)
ver("Esporta" in file(), "un pulsante che manca una volta sola: la strada resta")
ricordo.non_c_e("Salva", EXCEL)
ver("Esporta" not in file(), "la seconda si dimentica", file())
for i in range(12):
    fai("clicca_elemento", f"Passo {i}"); fai("clicca_elemento", f"Fine {i}"); ricordo.finito()
ver(len(json.loads(file())["qui"]["excel.exe"]["strade"]) == ricordo.MASSIMO_STRADE and "«Passo 11»" in file(), "poche strade per programma, e l'ultima c'e' sempre")
for i in range(ricordo.MASSIMO_PROGRAMMI + 5):
    d = {"app": f"prog{i}.exe"}
    fai("clicca_elemento", "Uno", dati=d); fai("clicca_elemento", "Due", dati=d); ricordo.finito()
ver(len(json.loads(file())["qui"]) == ricordo.MASSIMO_PROGRAMMI and len(file()) < 60_000, "il file resta piccolo", len(file()))
(CASA / "programmi_ricordati.json").write_text("rovinato{", encoding="utf-8")
esporta(); ricordo.finito()
ver("Esporta" in file(), "un file rovinato si rifa'")

# --- account diversi
agente_pc.leggi_config = lambda: {"codice": "x"}
agente_pc.utente_del_codice = lambda c: "altro"
chat("c")
ver(ricordo.racconta(EXCEL) == "", "un altro account non vede le strade del primo")
esporta(); ricordo.finito()
ricordo.cancella("altro")
ver(ricordo.racconta(EXCEL) == "" and "qui" in json.loads(file()), "«Scollega per sempre» cancella le sue, non quelle degli altri", file())
agente_pc.leggi_config = lambda: {}
agente_pc.utente_del_codice = lambda c: ""

# --- dal gesto vero al ricordo, passando dal controllo
from PIL import Image  # noqa: E402
schermo = {"img": Image.new("L", (640, 400), 255)}
riscontro._scatta = lambda: (7, "Prova", schermo["img"])
chat("d")
word = lambda *n: {"app": "winword.exe", "finestra": "Prova", "hwnd": 7, "elementi": [{"n": x, "t": "Button", "x": 1, "y": 1, "v": "", "p": False, "c": False, "s": ""} for x in n]}
for nome, prima_, dopo in (("Layout", ("Layout",), ("Layout", "Margini")), ("Margini", ("Layout", "Margini"), ("Stretti",))):
    riscontro.visto(word(*prima_)); riscontro.prima(); riscontro.visto(word(*dopo))
    testo, giudizio = riscontro.aggiungi("clicca_elemento", {"nome": nome, "_elemento": {"n": nome, "t": "Button"}}, "Fatto.")
ver("era" not in giudizio, "al server non arriva l'elenco di prima", giudizio)
ricordo.finito()
ver("- «Layout» → «Margini»" in ricordo.racconta(word("Layout")), "dal gesto controllato al ricordo")

# --- una strada finita con un errore non e' una strada che funziona (24/12/2026: una prenotazione mai partita)
SITO = {"finestra": "Trattoria", "url": "https://trattoria.example/prenota", "elementi": []}
RIFIUTO = {**BENE, "detto": "si e' aperto qualcosa: «Please fill out this field.»"}
chat("e1"); fai("scrivi", "Nome", "campo di testo", SITO); fai("scrivi", "Telefono", "campo di testo", SITO); fai("clicca", "Prenota", "pulsante", SITO, RIFIUTO); ricordo.finito()
chat("e2"); ver(ricordo.racconta(SITO) == "", "il modulo rifiutato non si segna fra quelli riusciti", ricordo.racconta(SITO))
chat("e3"); fai("scrivi", "Nome", "campo di testo", SITO); fai("clicca", "Prenota", "pulsante", SITO, RIFIUTO); fai("scrivi", "Telefono", "campo di testo", SITO)
fai("clicca", "Prenota", "pulsante", SITO, {**BENE, "detto": "adesso sei su «Grazie»"}); ricordo.finito()
chat("e4"); t = ricordo.racconta(SITO)
ver("- riempi «Nome», «Telefono» → «Prenota»" in t and t.count("Prenota") == 1, "corretto e mandato: si segna la strada buona, senza il tentativo andato male", t)
for detto in ("compila questo campo", "Il telefono è obbligatorio", "la pagina avvisa: «Veuillez remplir ce champ»", "«Errore: data non valida»", "Bitte füllen Sie dieses Feld aus", "Select an item: required"):
    ver(ricordo._RIFIUTATO.search(detto), f"«{detto}» e' un rifiuto")
for detto in ("adesso sei su «Riepilogo»", "comparsi «Compilazione automatica»", "«Nome» ora contiene «Mario»", "si legge in piu': «Prenotazione confermata»", "comparsi «Terrore a Roma», «Esci»"):
    ver(not ricordo._RIFIUTATO.search(detto), f"«{detto}» no")

# --- dentro una fila di gesti il ricordo non si perde
import asyncio  # noqa: E402


async def uno(_st, nome, _a):
    return "Aperto.\n1. pulsante: A" + ("\n\nRICORDO: su questo PC…\n- «A» → «B»" if nome == "pc_apri" else "")
t = asyncio.run(passi_pc.esegui({}, {"dove": "schermo", "passi": [{"fai": "apri", "testo": "excel"}, {"fai": "clicca", "nome": "A"}]}, uno))
ver(t.count("RICORDO") == 1 and t.endswith("- «A» → «B»"), "il ricordo arrivato al primo gesto resta nella risposta", t)
ver(str(pc_strumenti.cartella_dati()) == str(CASA), "le prove scrivono solo nella loro cartella")

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
