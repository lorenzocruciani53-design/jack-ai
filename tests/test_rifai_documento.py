"""«Traducimi il menu.docx in inglese»: dalla richiesta al file nuovo sul PC, con un PC e un'AI finti (25/12/2026).

    python tests/test_rifai_documento.py"""
import asyncio
import base64
import io
import os
import pathlib
import sys
import tempfile
import zipfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in riga and not riga.lstrip().startswith("#"):
            os.environ[riga.split("=", 1)[0].strip()] = ""
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "GEMINI_API_KEY", "DATI_LOCALI"):
    os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
from app import ai_router as R, da_un_file as D, file_pc as F, fine_lavoro  # noqa: E402

errori = 0


def prova(nome, ok, extra=""):
    global errori
    errori += 0 if ok else 1
    print(("  OK   " if ok else "  FAIL ") + nome + ("" if ok else f"   {str(extra)[:500]}"))


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def word(*righe, foto=b"FOTO") -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", f'<w:document {W}><w:body>' + "".join(f"<w:p><w:r><w:t>{r}</w:t></w:r></w:p>" for r in righe) + "</w:body></w:document>")
        z.writestr("word/media/foto.jpg", foto)
    return b.getvalue()


PAROLE = {"Il menu della festa": "The party menu", "Pasta al forno 12 euro": "Baked pasta 12 euro", "Welcome to the house": "Benvenuti in casa", "Contratto di affitto": "Rental agreement", "Il canone e' 480 euro": "The rent is 480 euro"}
MENU = word("Il menu della festa", "Pasta al forno 12 euro")


def stato(chiesto, **altro):
    return {"username": "prova", "conv_id": "c1", "modo": "auto", "messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto, "user_message": chiesto, "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "22"}],
            "luogo_pc": {"pc": "pc1", "tipo": "sessione", "pc_nome": "PC1"}, "progetto_codice": "p", "sul_pc": True, "prefs": {}, "media": [], **altro}


class Giro:
    """Un PC finto coi suoi file, e un'AI che traduce col dizionario."""

    def __init__(self, file: dict, muta=False):
        self.file, self.fatti, self.muta, self.chieste, self.permessi = file, [], muta, [], []

    async def pc(self, _u, _q, azione, a=None, attesa=0):
        self.fatti.append(dict(a or {}))
        if a["azione"] == "leggi":
            detti = [a["file"]] if isinstance(a.get("file"), str) else a.get("file") or []
            pronti = []
            for n in detti:
                pronti += [(k, v) for k, v in self.file.items() if k == n or k.split("/")[-1] == n.lstrip("*") or n == "*.docx" and k.endswith(".docx")]
            pronti = list(dict.fromkeys(pronti))
            if not pronti:
                return {"ok": False, "errore": f"Non trovo {detti}"}
            voci = [{"nome": k.split("/")[-1], "dove": k, "peso": len(v) if len(v) < 6 * 1024 ** 2 else len(v), "dati": base64.b64encode(leggero(v)).decode()} for k, v in pronti]
            return {"ok": True, **voci[0]} if len(voci) == 1 else {"ok": True, "documenti": voci, "non_letti": []}
        nome = a["file"][0]
        if a.get("prova"):
            return {"ok": True, "prova": True, "testo": f"Scrivere «{nome}»"}
        self.file[nome] = base64.b64decode(a["dati"]) if a.get("dati") else a["testo"].encode()
        return {"ok": True, "testo": f"Scritto {nome}, controllato.", "quanti": 1, "in": nome.rpartition("/")[0], "file": [nome.split("/")[-1]]}

    async def ai(self, messaggi, riservati=False, tempo=0, gettoni=80, calore=0, campo=""):
        self.chieste.append((campo, riservati))
        if self.muta:
            return ""
        return "\n".join(f"{k}| {PAROLE.get(t, t + ' (nuovo)')}" for k, _, t in (r.partition("| ") for r in messaggi[-1]["content"].split("\n")))

    async def permesso(self, _s, che, *_a, **_k):
        self.permessi.append(che)
        return ""

    def fai(self, s, **a):
        async def tutto():
            vere = (R.collegamento_pc.chiedi, R._autorizza, R._una_riga)
            R.collegamento_pc.chiedi, R._autorizza, R._una_riga = self.pc, self.permesso, self.ai
            try:
                return await R._esegui_file(s, "pc_file_cambia", a)
            finally:
                R.collegamento_pc.chiedi, R._autorizza, R._una_riga = vere
        return asyncio.run(tutto())


def leggero(v: bytes) -> bytes:
    if len(v) <= 6 * 1024 ** 2:
        return v
    b = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(v)) as da, zipfile.ZipFile(b, "w") as w:
        for n in da.namelist():
            if n.endswith(".xml"):
                w.writestr(n, da.read(n))
    return b.getvalue()


def dentro(dati):
    with zipfile.ZipFile(io.BytesIO(dati)) as z:
        return z.read("word/document.xml").decode()


print("== Dalla richiesta al file")
g = Giro({"Documenti/menu.docx": MENU})
s = stato("Traduci menu.docx in inglese")
r = g.fai(s, azione="traduci", file=["menu.docx"], testo="in inglese")
prova("tradotto, accanto all'originale", "The party menu" in dentro(g.file["Documenti/menu (inglese).docx"]) and dentro(g.file["Documenti/menu.docx"]) == dentro(MENU), (r, list(g.file)))
prova("con la foto di prima", zipfile.ZipFile(io.BytesIO(g.file["Documenti/menu (inglese).docx"])).read("word/media/foto.jpg") == b"FOTO")
prova("senza chiedere niente", not g.permessi, g.permessi)
prova("Jack sa com'e' andata e come si chiama", "2 righe cambiate su 2" in r and "menu (inglese).docx" in r and "originale e' rimasto" in r, r)
prova("l'AI scelta e' quella delle traduzioni", g.chieste and g.chieste[0][0] == R.campi.TRADUZIONE, g.chieste)
prova("dopo, puo' dire «fatto»", fine_lavoro.manca(s, "Fatto: il menu in inglese è «menu (inglese).docx», nei Documenti.") == "", fine_lavoro.manca(s, "Fatto."))
prova("prima no", "traduci" in fine_lavoro.manca(stato("Traduci menu.docx in inglese"), "Fatto: l'ho tradotto."), "")
s = stato("Traduci menu.docx in inglese e salvalo sul desktop col nome party menu")
g = Giro({"Documenti/menu.docx": MENU})
r = g.fai(s, azione="traduci", file=["menu.docx"])
prova("dove e col nome che ha detto l'utente", "Desktop/party menu.docx" in g.file, (r, list(g.file)))
g = Giro({"Documenti/menu.docx": MENU})
r = g.fai(stato("Traduci menu.docx in inglese"), azione="traduci", file=["menu.docx"], testo="The party menu\nBaked pasta twelve euro")
prova("se l'AI la traduzione l'ha fatta lei, si rifa' sul documento vero", "Baked pasta 12 euro" in dentro(g.file["Documenti/menu (inglese).docx"]), (r, list(g.file)))
g = Giro({"Documenti/menu.docx": MENU})
r = g.fai(stato("Correggi gli errori in menu.docx e sovrascrivilo"), azione="correggi", file=["menu.docx"])
prova("al posto dell'originale solo chiedendo", g.permessi == ["cestino"] and "The party" in dentro(g.file["Documenti/menu.docx"]) and len(g.file) == 1, (r, g.permessi, list(g.file)))
g = Giro({"Documenti/menu.docx": MENU})
r = g.fai(stato("Correggi gli errori in menu.docx"), azione="correggi", file=["menu.docx"], sostituisci=True)
prova("se non l'ha detto lui, l'originale resta anche se l'AI vuole sostituirlo", "Documenti/menu (corretto).docx" in g.file and dentro(g.file["Documenti/menu.docx"]) == dentro(MENU), (r, list(g.file)))
# «la consegna non è più il 15 ma il 30, correggilo»: guardava l'ortografia, e l'AI diceva «è già il 30» (26/12/2026)
PAROLE.update({x: x for x in ("Preventivo Verdolini", "Consegna prevista: 15 gennaio 2027.")})
import docx  # noqa: E402

vero, b = docx.Document(), io.BytesIO()   # uno vero: le parole si leggono anche
vero.add_paragraph("Preventivo Verdolini"), vero.add_paragraph("Consegna prevista: 15 gennaio 2027.")
vero.save(b)
g = Giro({"Documenti/preventivo.docx": b.getvalue()})
r = g.fai(s := stato("Nel preventivo.docx la consegna non è più il 15 gennaio ma il 30, correggilo"), azione="correggi", file=["preventivo.docx"])
prova("senza errori di scrittura: dice che non ha cambiato niente, che cosa c'e' scritto e come si cambia un dato", "NON HO CAMBIATO NIENTE" in r and "Consegna prevista: 15 gennaio 2027." in r and "cambia_testo" in r and len(g.file) == 1, r)
g = Giro({"Documenti/menu.docx": MENU})
prova("in Pianificazione non si fa", "The party" not in str(g.fai(stato("Traduci menu.docx in inglese", modo="piano"), azione="traduci", file=["menu.docx"], testo="in inglese")) and not g.fatti, g.fatti)
prova("fermato: non si tocca niente", g.fai(stato("Traduci menu.docx in inglese", schermo_fermato=True), azione="traduci", file=["menu.docx"]).startswith("FERMATO") and not g.fatti)
prova("senza lingua la chiede", "che lingua" in g.fai(stato("Traduci menu.docx"), azione="traduci", file=["menu.docx"]) and not g.fatti)
g = Giro({"Documenti/menu.docx": MENU}, muta=True)
r = g.fai(stato("Traduci menu.docx in inglese"), azione="traduci", file=["menu.docx"])
prova("se l'AI non risponde non c'e' nessun file, e lo si dice", "NON FATTO" in r and len(g.file) == 1, r)
g = Giro({"Documenti/menu.docx": MENU})
prova("un file che non c'e'", g.fai(stato("Traduci carta.docx in inglese"), azione="traduci", file=["carta.docx"]).startswith("Errore"))

print("== Altri tipi")
g = Giro({"Download/welcome.txt": b"Welcome to the house\n"})
r = g.fai(stato("Nei Download c'è un file in inglese, welcome.txt: salvami la traduzione in italiano sul desktop col nome benvenuto."), azione="traduci", file=["Download/welcome.txt"], testo="in italiano")
prova("un testo", g.file.get("Desktop/benvenuto.txt") == b"Benvenuti in casa\n", (r, list(g.file)))
s = stato("Traduci in inglese contratto.pdf e salvalo sul desktop")
g = Giro({"Documenti/contratto.pdf": b"%PDF-finto"})
vera = R.attachments.parole_del_file
R.attachments.parole_del_file = lambda dati, nome: ("Contratto di affitto\n\nIl canone e' 480 euro", "")
try:
    r = g.fai(s, azione="traduci", file=["contratto.pdf"], testo="in inglese")
finally:
    R.attachments.parole_del_file = vera
nuovo = g.file.get("Desktop/contratto (inglese).docx") or b""
prova("un PDF diventa un Word con le parole tradotte", nuovo[:2] == b"PK" and "Rental agreement" in dentro(nuovo) and "480 euro" in dentro(nuovo), (r, list(g.file)))
g = Giro({f"Menu/{n}.docx": MENU for n in "abcde"})
r = g.fai(stato("Traduci in inglese tutti i Word della cartella Menu"), azione="traduci", file=["*.docx"], cartella="Menu", testo="in inglese")
prova("piu' d'uno: quattro alla volta, e dice quali mancano", sum("(inglese)" in n for n in g.file) == 4 and "NE MANCANO 1" in r and "e.docx" in r, (r, list(g.file)))

print("== Troppo pesante per il filo: le foto restano sul PC")
grosso = word("Il menu della festa", foto=os.urandom(7 * 1024 ** 2))
g = Giro({"Documenti/menu.docx": grosso})
s = stato("Traduci menu.docx in inglese")
r = g.fai(s, azione="traduci", file=["menu.docx"], testo="in inglese")
prova("al PC si dice da dove riprenderle", g.fatti[-1].get("completa_da") == "Documenti/menu.docx" and len(g.fatti[-1]["dati"]) < 100_000, {k: str(v)[:80] for k, v in g.fatti[-1].items()})
s["pc_utente"][0]["versione"] = "18"
g = Giro({"Documenti/menu.docx": grosso})
r = g.fai(s, azione="traduci", file=["menu.docx"], testo="in inglese")
prova("un Jack di prima non le perde: si dice di aggiornarlo", "versione vecchia" in r and len(g.file) == 1, r)
casa = pathlib.Path(tempfile.mkdtemp())
(casa / "menu.docx").write_bytes(grosso)
tradotto = leggero(grosso).replace(b"x", b"x")
vero = F._uno
F._uno = lambda a: casa / "menu.docx"
try:
    intero = F._documento_fatto({"dati": base64.b64encode(tradotto).decode(), "completa_da": "Documenti/menu.docx"})
finally:
    F._uno = vero
with zipfile.ZipFile(io.BytesIO(intero)) as z, zipfile.ZipFile(io.BytesIO(grosso)) as z0:
    prova("sul PC il documento torna intero", z.namelist() == z0.namelist() and z.read("word/media/foto.jpg") == z0.read("word/media/foto.jpg") and z.testzip() is None)
prova("«translate», «proofread», «riformula»: si capisce", [R._azione_dei_file(x, {}) for x in ("translate", "proofread", "riformula", "traduzione", "copia", "converti", "scrivi")] == ["traduci", "correggi", "riscrivi", "traduci", "copia", "converti", "scrivi"])
print(f"\n{errori} errori" if errori else "\nTUTTO OK")
sys.exit(1 if errori else 0)
