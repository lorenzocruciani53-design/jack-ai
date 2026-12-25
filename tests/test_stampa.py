"""«Stampami queste foto»: il foglio lo compone Jack e lo da' alla stampante, senza finestre (24/12/2026). La stampante qui e' finta: segna che cosa le arriva."""
import asyncio
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
CASA = pathlib.Path(tempfile.mkdtemp()).resolve()
os.environ.update(JACK_PC_DATI=str(CASA / "dati"), SUPABASE_URL="", SUPABASE_KEY="", JACK_LOCALE="1")
from PIL import Image  # noqa: E402

from app import ai_router, collegamento_pc, estranei, file_pc, lavoro_pc, pc_strumenti, stampa, strumenti_ai  # noqa: E402

ok = True


def ver(cond, che, *info):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL"), che, "" if cond else f"  -> {info}")


SCRIVANIA, FOTO = CASA / "Desktop", CASA / "Pictures"
for d in (SCRIVANIA, FOTO):
    d.mkdir()
file_pc.Path.home = pc_strumenti.Path.home = staticmethod(lambda: CASA)
vere_di_sistema, pc_strumenti._di_sistema = pc_strumenti._di_sistema, lambda p: p != CASA and CASA not in p.parents and vere_di_sistema(p)
file_pc._VERE.update(desktop=SCRIVANIA, immagini=FOTO, download=CASA / "Downloads", documenti=CASA / "Documents")
from app import cestino  # noqa: E402
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []   # il Cestino vero di questo computer non si legge
for nome, misure, colore in (("mare.jpg", (1600, 900), "orange"), ("torre.png", (700, 1400), "teal"), ("icona.png", (90, 60), "purple")):
    Image.new("RGB", misure, colore).save(FOTO / nome)
girata = Image.new("RGB", (400, 200), "red")   # il telefono la salva per lungo, e dice che va in piedi
carta = girata.getexif()
carta[0x0112] = 6
girata.save(FOTO / "telefono.jpg", exif=carta)
Image.new("RGBA", (200, 200), (0, 0, 0, 0)).save(FOTO / "trasparente.png")
(SCRIVANIA / "nota.txt").write_text("\n".join(f"Riga {i} " + "parola " * (i % 40) for i in range(120)), "utf-8")
(SCRIVANIA / "lettera.docx").write_bytes(b"PK finto")
(SCRIVANIA / "rotta.jpg").write_bytes(b"non sono una foto")
USCITI, CODA = [], [None]


class Finta:
    """Come stampa._Windows: un foglio A4 a 300 punti."""

    def __init__(self, nome, titolo, uscita):
        self.fogli, self.nome, self.uscita = [], nome, uscita
        USCITI.append(self)

    def misure(self, per_lungo):
        self.gira = per_lungo
        return (3508, 2480, 300) if per_lungo else (2480, 3508, 300)

    def foglio(self, cose):
        self.fogli.append((self.gira, [(im.size, im.getpixel((im.width // 2, im.height // 2)), posto) for im, posto in cose]))

    def fine(self):
        if self.uscita:
            self.uscita.write_bytes(b"%PDF-1.7 finto")

    def annulla(self):
        self.fogli.append("annullata")

    def coda(self):
        return CODA[0]

    def chiudi(self):
        pass


UFFICIO = {"nome": "HP LaserJet Ufficio", "sua": True, "porta": "USB001", "spenta": False, "guaio": ""}
ETICHETTE = {"nome": "Etichette", "sua": False, "porta": "USB002", "spenta": False, "guaio": ""}
PDF = {"nome": "Microsoft Print to PDF", "sua": False, "porta": "PORTPROMPT:", "spenta": False, "guaio": ""}
stampa._Windows, stampa.stampanti, file_pc.WINDOWS = Finta, lambda: [UFFICIO, ETICHETTE, PDF], True
stampa.time.sleep = lambda s: None


def finto_pdf(p, dove=""):
    for i in range(3 if dove else 0):
        Image.new("RGB", (300, 400), "blue").save(pathlib.Path(dove) / f"{i:05}.png")
    return 3


stampa._pdf = finto_pdf


def fai(**a):
    USCITI.clear()
    r = file_pc.esegui({"azione": "stampa", **a})
    return r, (USCITI[-1].fogli if USCITI else [])


# --- i fogli
r, fogli = fai(file=["mare.jpg", "torre.png"], cartella="Immagini")
ver(r["ok"] and USCITI[0].nome == "HP LaserJet Ufficio" and len(fogli) == 2 and "ha preso tutto" in r["testo"], "due foto, due fogli, alla stampante predefinita", r)
ver([f[0] for f in fogli] == [True, False], "ogni foglio girato come la sua foto", fogli)
(larga,), (alta,) = fogli[0][1], fogli[1][1]
ver(larga[2][2] == 3508 and abs(larga[2][2] / larga[2][3] - 16 / 9) < 0.01 and larga[2][0] == 0 and larga[2][1] > 100, "tutta la larghezza, intera, in mezzo", larga)
ver(alta[2][3] == 3508 and abs(alta[2][3] / alta[2][2] - 2) < 0.01, "in piedi: tutta l'altezza", alta)
r, fogli = fai(file=["icona.png"], cartella="Immagini")
ver(fogli[0][1][0][2][2] == 450, "un'icona non si gonfia fino a vederne i quadratini", fogli)
r, fogli = fai(file=["telefono.jpg", "trasparente.png"], cartella="Immagini")
ver(fogli[0][0] is False and fogli[0][1][0][0] == (200, 400), "la foto del telefono esce dritta", fogli)
ver(fogli[1][1][0][1] == (255, 255, 255), "il trasparente e' bianco, non nero", fogli)
r, fogli = fai(file=["*.jpg", "*.png"], cartella="Immagini", per_foglio=4, bianco_nero=True, copie=2)
ver(len(fogli) == 4 and [len(f[1]) for f in fogli] == [4, 1, 4, 1] and "4 fogli in tutto, 2 copie, 4 per foglio, in bianco e nero" in r["testo"], "quattro per foglio, due copie", r, fogli)
ver(all(len(set(c[1])) == 1 for f in fogli for c in f[1]), "in bianco e nero")
r4 = stampa.posti(2480, 3508, 4)
ver(len(set(r4)) == 4 and all(x + w <= 2480 and y + h <= 3508 for x, y, w, h in r4) and stampa.posti(3508, 2480, 2)[1][0] > 1700, "i riquadri stanno nel foglio, e per lungo diventano colonne", r4)
r, fogli = fai(file=["nota.txt"], cartella="Desktop")
ver(len(fogli) >= 3 and not fogli[0][0] and r["ok"], "un testo: fogli in piedi, quanti ne servono", len(fogli), r)
(SCRIVANIA / "tre.pdf").write_bytes(b"%PDF-1.4 finto")
r, fogli = fai(file=["tre.pdf", "Immagini/mare.jpg"], cartella="Desktop")
ver(len(fogli) == 4 and fogli[0][1][0][1] == (0, 0, 255), "un PDF di tre pagine e una foto: quattro fogli in ordine", r, fogli)

# --- quale stampante
ver(fai(file=["mare.jpg"], cartella="Immagini", stampante="etichette")[0]["in"] == "Etichette", "quella detta dall'utente")
ver(fai(file=["mare.jpg"], cartella="Immagini", stampante="la HP ufficio".replace("la ", ""))[0]["in"] == "HP LaserJet Ufficio", "anche con una parte del nome")
r = fai(file=["mare.jpg"], cartella="Immagini", stampante="Canon")[0]
ver(not r["ok"] and "Etichette" in r["errore"], "se non c'e' dice quali ci sono", r)
stampa.stampanti = lambda: [{**PDF, "sua": True}, {**UFFICIO, "sua": False}, {**PDF, "nome": "Fax"}]
ver(fai(file=["mare.jpg"], cartella="Immagini")[0]["in"] == "HP LaserJet Ufficio", "la predefinita e' «Print to PDF», ma lui vuole la carta: quella vera")
stampa.stampanti = lambda: [{**PDF, "sua": True}, {**UFFICIO, "sua": False}, ETICHETTE]
r = fai(file=["mare.jpg"], cartella="Immagini")[0]
ver(not r["ok"] and "quale" in r["errore"] and "Etichette" in r["errore"], "due vere e nessuna predefinita: si chiede quale", r)
stampa.stampanti = lambda: [{**PDF, "sua": True}, {**PDF, "nome": "OneNote"}]
r = fai(file=["mare.jpg"], cartella="Immagini")[0]
ver(not r["ok"] and "stampante vera" in r["errore"] and not USCITI and not list(SCRIVANIA.glob("mare*.pdf")), "solo stampanti finte: lo dice, e non lascia in giro un PDF che nessuno ha chiesto", r)
stampa.stampanti = lambda: []
r = fai(file=["mare.jpg"], cartella="Immagini")[0]
ver(not r["ok"] and "nessuna stampante" in r["errore"] and "PDF" in r["errore"], "nessuna stampante: lo dice, e propone il PDF", r)
r = fai(file=["mare.jpg", "torre.png"], cartella="Immagini", stampante="pdf", **{"in": "Desktop"}, nomi=["vacanze"])[0]
vacanze = (SCRIVANIA / "vacanze.pdf").read_bytes() if (SCRIVANIA / "vacanze.pdf").exists() else b""
ver(r["ok"] and r["pdf"] and vacanze[:5] == b"%PDF-" and len(vacanze) > 5000 and b"/Count 2" in vacanze, "un PDF vero anche senza stampanti, con le sue due pagine", (r, len(vacanze)))
stampa.stampanti = lambda: [UFFICIO, ETICHETTE, PDF]
r = fai(file=["mare.jpg"], cartella="Immagini", stampante="Microsoft Print to PDF", **{"in": "Desktop/gatto.pdf"})[0]
ver(r["ok"] and USCITI[0].uscita == SCRIVANIA / "gatto.pdf" and "FATTO, controllato sul disco" in r["testo"] and r["file"] == ["gatto.pdf"], "«Microsoft Print to PDF»: il file dove e come vuole lui, senza finestre", r)
r = fai(file=["mare.jpg"], cartella="Immagini", stampante="pdf", **{"in": "Desktop"}, nomi="gatto")[0]
ver(r["file"] == ["gatto (2).pdf"], "non sovrascrive quello che c'e' gia'", r)
file_pc._nel_cestino = lambda p: p.unlink()
ver(file_pc.esegui({"azione": "annulla"})["ok"] and not (SCRIVANIA / "gatto (2).pdf").exists() and (SCRIVANIA / "gatto.pdf").exists(), "e si torna indietro")

# --- quando la stampante ha un guaio
CODA[0] = "e' senza carta"
r = fai(file=["mare.jpg"], cartella="Immagini")[0]
ver("NON ANCORA STAMPATO" in r["testo"] and "senza carta" in r["testo"] and r["no"] == 1, "senza carta: non dice che e' stampato", r)
CODA[0] = ""
r = fai(file=["mare.jpg"], cartella="Immagini")[0]
ver("ci sta lavorando" in r["testo"] and "NON ANCORA" not in r["testo"], "ancora in coda: lo dice", r)
stampa.stampanti = lambda: [{**UFFICIO, "guaio": "risulta spenta o scollegata"}]
r = fai(file=["mare.jpg"], cartella="Immagini")[0]
ver("NON ANCORA STAMPATO" in r["testo"] and "spenta" in r["testo"], "spenta: il lavoro resta in coda, e lo dice", r)
CODA[0] = None
stampa.stampanti = lambda: [UFFICIO, ETICHETTE, PDF]

# --- quello che non si fa
r = fai(file=["rotta.jpg"], cartella="Desktop")[0]
ver(not r["ok"] and "non si apre" in r["errore"] and "annullata" in str(USCITI[-1].fogli if USCITI else "annullata"), "una foto rovinata: niente a meta'", r)
from app import pagine_pdf  # noqa: E402
vero, pagine_pdf._fai_il_pdf = pagine_pdf._fai_il_pdf, lambda p, q: (_ for _ in ()).throw(pagine_pdf.Errore("«lettera.docx»: qui non c'e' un programma che lo mette in PDF da solo"))
r = fai(file=["lettera.docx"], cartella="Desktop", stampante="pdf")[0]
ver(not r["ok"] and "non c'e' un programma" in r["errore"], "un Word in PDF lo fa il suo programma: se manca, lo dice", r)


def lo_fa(p, q):
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(width=200, height=300)
    w.write(q)


pagine_pdf._fai_il_pdf = lo_fa
r = fai(file=["lettera.docx"], cartella="Desktop", stampante="pdf")[0]
ver(r["ok"] and r["pdf"] and r["file"] == ["lettera.pdf"], "e se c'e' lo fa, senza stampanti", r)
file_pc.esegui({"azione": "annulla"})
pagine_pdf._fai_il_pdf = vero
stampa._del_suo_programma = lambda p, s: True
r = fai(file=["lettera.docx"], cartella="Desktop")[0]
ver(not r["ok"] and "quant" in r["errore"].lower(), "quante pagine ha un Word qui non si sa: prima lo si chiede", r)
r = fai(file=["lettera.docx"], cartella="Desktop", tanti=True)[0]
ver(r["ok"] and "suo programma" in r["testo"] and "non lo posso vedere" in r["testo"], "un Word lo stampa Word, senza promettere", r)
stampa._del_suo_programma = lambda p, s: False
ver("Aprilo con pc_apri" in fai(file=["lettera.docx"], cartella="Desktop", tanti=True)[0]["errore"], "se Word non c'e' lo dice")
r = fai(file=["mare.jpg"], cartella="Immagini", copie=50)[0]
ver(not r["ok"] and "50 fogli" in r["errore"], "cinquanta fogli non partono da soli", r)
r = fai(file=["mare.jpg"], cartella="Immagini", copie=50, prova=True)[0]
ver(r["prova"] and r["fogli"] == 50 and "Stampare «mare.jpg» su «HP LaserJet Ufficio»: 50 fogli in tutto, 50 copie." == r["testo"] and not USCITI, "la prova dice quanti, e non stampa", r)
ver(stampa.e_una_stampante("microsoft print to pdf") == PDF["nome"] and stampa.e_una_stampante("blocco note") == "", "«Microsoft Print to PDF» non e' un programma")

# --- il server: quando chiede
PC = {"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows 11"}
MANDATI, CHIESTI, FOGLI, IN_PDF = [], [], [2], [False]


async def chiedi(utente, pc_id, azione, a, attesa=60):
    MANDATI.append(a)
    return {"ok": True, "prova": True, "fogli": FOGLI[0], "pdf": IN_PDF[0], "quanti": 2, "testo": "Stampare «mare.jpg» su «HP»: 2 fogli."} if a.get("prova") else \
        {"ok": True, "testo": "Mandati alla stampante", "quanti": 2, "file": ["mare.jpg", "torre.png"], "in": "HP", "no": 0}


async def consenso(utente, chiave, dillo, dati):
    CHIESTI.append(dati)
    return True
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = chiedi, consenso


async def _niente(*a, **k):
    return None
collegamento_pc.consenti = _niente


def server(frase, modo="auto", **a):
    MANDATI.clear(), CHIESTI.clear()
    stato = {"username": "prova", "pc_utente": [PC], "modo": modo, "conv_id": "c1", "ricevute": [], "prefs": {}, "schermo_chiesto": True}
    vero, sotto = estranei.chiesto, ai_router._schermo_sottinteso
    estranei.chiesto, ai_router._schermo_sottinteso = lambda s: frase, lambda s, m: True
    try:
        return asyncio.run(ai_router._esegui_file(stato, "pc_file_cambia", {"azione": "stampa", "file": ["mare.jpg"], "cartella": "Immagini", **a})), stato
    finally:
        estranei.chiesto, ai_router._schermo_sottinteso = vero, sotto


testo, stato = server("stampami le foto del mare")
ver(not CHIESTI and [bool(m.get("prova")) for m in MANDATI] == [True, False] and MANDATI[1]["tanti"] is True and "Mandati" in testo, "chiesto da lui: guarda prima, poi stampa senza domande", CHIESTI, MANDATI, testo)
testo, stato = server("mettimi in ordine le foto del mare")
ver(not CHIESTI and not MANDATI and testo.startswith("NON FATTO"), "di stampare non ha parlato: non parte niente, e non gli si fa una domanda che non c'entra", CHIESTI, MANDATI, testo)
FOGLI[0] = 120
testo, stato = server("stampa tutte le foto")
ver(len(CHIESTI) == 1, "centoventi fogli: si chiede una volta", CHIESTI)
FOGLI[0], IN_PDF[0] = 120, True
testo, stato = server("fammi un pdf con tutte le foto del mare", stampante="pdf")
ver(not CHIESTI and len(MANDATI) == 2, "un PDF non consuma carta: niente domande", CHIESTI)
FOGLI[0], IN_PDF[0] = 2, False
testo, stato = server("stampa la foto", stampante="HP", copie=3, per_foglio=2, bianco_nero=True)
ver({k: MANDATI[1].get(k) for k in ("stampante", "copie", "per_foglio", "bianco_nero")} == {"stampante": "HP", "copie": 3, "per_foglio": 2, "bianco_nero": True}, "stampante, copie e il resto arrivano al PC", MANDATI)
ver("BLOCCAT" in server("stampa la foto", modo="piano")[0] and not MANDATI, "in Pianificazione non si stampa")
for frase, atteso in {"stampami il contratto": True, "print this photo": True, "imprime la foto": True, "druck das aus": True, "распечатай фото": True, "把照片打印出来": True, "apri la foto": False, "aprimi la stampa del 1800": True,
                      "sposta le foto": False}.items():
    ver(lavoro_pc.da_stampare(frase) is atteso, f"«{frase}»: {'stampare' if atteso else 'no'}")
ver(ai_router._ricevuta_dei_file("stampa", {"quanti": 3, "file": ["a", "b", "c"], "in": "HP"}) == "3 file mandati alla stampante HP" and
    ai_router._ricevuta_dei_file("stampa", {"quanti": 1, "file": ["g.pdf"], "in": "Desktop", "pdf": True}) == "Creato «g.pdf» in Desktop", "la ricevuta dice com'e' andata")
strumento = next(t["function"] for t in strumenti_ai.TOOLS_SISTEMA if t["function"]["name"] == "pc_file_cambia")
ver("stampa" in strumento["parameters"]["properties"]["azione"]["enum"] and {"stampante", "copie", "per_foglio", "bianco_nero"} <= set(strumento["parameters"]["properties"]) <=
    set(ai_router._FILE_DATI) | {"pc", "spiegazione"}, "lo strumento lo sa, e tutto quello che scrive arriva", strumento)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
