"""«Ha funzionato?» dopo ogni gesto, per qualunque programma (app/riscontro.py): niente, cambiato o non si sa; cio' che Jack si
aspettava; e nel quaderno un clic a vuoto non passa per fatto. Niente schermo vero, niente AI."""
import asyncio, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", SECRET_KEY="t",
                  JACK_PERSONALE="")
from PIL import Image, ImageDraw
from app import ai_router as R, collegamento_pc, elementi, pc_schermo as S, ragionamento, riscontro as C

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


def el(n, t="Button", v="", c=False, p=False, x=10): return {"n": n, "t": t, "v": v, "c": c, "p": p, "x": x, "y": 10}
def fin(*e, titolo="Disegni", hwnd=7): return {"finestra": titolo, "hwnd": hwnd, "elementi": list(e)}


bianca = Image.new("L", (640, 400), 255)
spuntata = bianca.copy(); ImageDraw.Draw(spuntata).rectangle((100, 100, 103, 103), fill=0)
schermo, scritte, riletto = {}, [], {}
C._scatta = lambda: (schermo["h"], schermo["t"], schermo["img"]) if schermo.get("img") else None
C._scritte = lambda cerca: cerca.lower() in " ".join(scritte).lower()
C.ATTESA_ATTESO = 0.5
elementi._interroga = lambda *_a, **_k: riletto.get("dati") or fin()


def gesto(nome, a, prima, dopo, img=(bianca, bianca), h=(7, 7)):
    C.visto(prima); schermo.update(h=h[0], t="Disegni", img=img[0]); C.prima()
    C.visto(dopo); schermo.update(h=h[1], img=img[1]); riletto["dati"] = dopo
    return C.aggiungi(nome, a, "Fatto.\n\nelenco")


base = [el("Salva"), el("Apri"), el("Nome", "Edit", "ciao"), el("Pagina", "TabItem")]
t, g = gesto("clicca_elemento", {"nome": "Salva"}, fin(*base), fin(*base))
ver(g["a_vuoto"] and "SENZA EFFETTO" in t and "doppio" in t and t.endswith("elenco"), "clic su un pulsante, niente cambia: a vuoto, con la strada dopo", t)
t, g = gesto("clicca", {}, fin(*base), fin(*base), (bianca, spuntata))
ver(g["effetto"] == "cambiato" and "SENZA EFFETTO" not in t, "cambia solo una casellina nell'immagine: ha funzionato", t)
lampeggia = bianca.copy(); ImageDraw.Draw(lampeggia).rectangle((200, 50, 200, 62), fill=0)
ver(gesto("clicca", {}, fin(*base), fin(*base), (bianca, lampeggia))[1]["a_vuoto"], "il cursore che lampeggia non e' un effetto")
t, g = gesto("clicca_elemento", {"nome": "Salva"}, fin(*base), fin(*base, el("Salva con nome", "Text"), el("Annulla")))
ver(g["effetto"] == "cambiato" and "comparsi «Salva con nome», «Annulla»" in t, "dice cosa e' comparso", t)
# la barra di «Salva con nome» si ridisegna, e la stessa cartella passa da pulsante a pulsante con la freccina: un «Salva» andato perso sembrava riuscito (24/12/2026)
t, g = gesto("clicca_elemento", {"nome": "Salva"}, fin(*base, el("\u200eDocumenti")), fin(*base, el("Documenti", "SplitButton")))
ver(g["a_vuoto"] and "comparsi" not in t and "spariti" not in t, "la stessa cosa detta di un altro tipo non e' un cambiamento", t)
t, g = gesto("clicca_elemento", {"nome": "Salva"}, fin(*base, el("Verdolini", "Text")), fin(*base, el("Verdolini", "Edit", "Verdolini")))
ver(g["effetto"] == "cambiato" and "comparsi «Verdolini»" in t, "una scritta che diventa un campo si'", t)
t, g = gesto("clicca", {}, fin(*base), fin(el("OK"), titolo="Errore", hwnd=9), h=(7, 9))
ver(g["effetto"] == "cambiato" and "un'altra finestra, «Errore»" in t, "si e' aperta un'altra finestra", t)
t, g = gesto("scrivi_testo", {"testo": "bello"}, fin(*base), fin(base[0], base[1], el("Nome", "Edit", "ciao bello"), base[3]), (bianca, spuntata))
ver("«Nome» ora contiene «ciao bello»" in t, "dice cosa c'e' adesso nel campo", t)
for nome, a in (("clicca_elemento", {"nome": "Nome"}), ("clicca_elemento", {"nome": "Pagina"}), ("scrivi_testo", {"testo": "ciao"})):
    t, g = gesto(nome, a, fin(*base), fin(*base))
    ver(not g["a_vuoto"] and "gia' cosi'" in t, f"gia' cosi' non e' un errore: {a}", t)
# «Matita» era gia' in mano: in Paint la fila si fermava li' come per un clic a vuoto, e l'AI ha girato in tondo per dieci minuti (24/12/2026)
paint = [{**el("Matita"), "s": "attivo"}, {**el("Gomma"), "s": ""}, el("Matita", "Text")]
t, g = gesto("clicca_elemento", {"nome": "Matita"}, fin(*paint), fin(*paint))
ver(not g["a_vuoto"] and "«Matita» era gia' attivo: va bene cosi', vai avanti" in t, "lo strumento gia' in mano non e' un clic a vuoto", t)
ver(gesto("clicca_elemento", {"nome": "Gomma"}, fin(*paint), fin(*paint))[1]["a_vuoto"], "un altro pulsante che non fa niente si'")
ver(gesto("clicca_elemento", {"nome": "Matita", "doppio": True}, fin(*paint), fin(*paint))[1]["a_vuoto"], "un doppio clic voleva aprire qualcosa")
t, g = gesto("scrivi_testo", {"testo": "bello"}, fin(*base), fin(*base))
ver(g["a_vuoto"] and "numero" in t, "scritto nel vuoto", t)
t, g = gesto("scorri", {}, fin(*base), fin(*base))
ver(not g["a_vuoto"] and "in fondo" in t, "in fondo alla pagina: lo dice", t)
t, g = gesto("premi_tasti", {"tasti": "ctrl+c"}, fin(*base), fin(*base))
ver(g["effetto"] == "ignoto" and "CONTROLLO" not in t, "copia non cambia niente: nessun allarme", t)
schermo["img"] = None
t, g = gesto("clicca", {}, fin(*base), fin(*base), (None, None))
ver(g["effetto"] == "ignoto" and not g["a_vuoto"], "senza immagine non si dice «niente»", t)
t, g = gesto("clicca", {}, None, None, (bianca, bianca))
ver(g["a_vuoto"], "un gioco senza pulsanti leggibili: basta l'immagine", t)
t, g = gesto("clicca", {}, fin(el("Codice", "Edit", "", p=True)), fin(el("Codice", "Edit", "segreto", p=True)), (bianca, spuntata))
ver("segreto" not in t, "una password non si ripete mai", t)

# --- quello che Jack si aspetta
nuovo = fin(*base, el("Perché così", "Text"))
ver(gesto("clicca", {"mi_aspetto": "perche cosi"}, fin(*base), nuovo, (bianca, spuntata))[1]["atteso"] is True, "atteso: c'e' (accenti indifferenti)")
scritte[:] = ["Livello 2"]
ver(gesto("clicca", {"mi_aspetto": "livello 2"}, None, None, (bianca, spuntata))[1]["atteso"] is True, "atteso: letto nell'immagine")
t, g = gesto("clicca", {"mi_aspetto": "Stampa completata"}, fin(*base), nuovo, (bianca, spuntata))
ver(g["atteso"] is False and "NON si vede" in t and not g["a_vuoto"], "atteso: non c'e', e lo dice", t)
righe118 = [el("2026/118 | Rossetti Srl | Da pagare", "DataItem"), el("2026/119 | Bar Centrale | Pagata", "DataItem")]
t, g = gesto("clicca_elemento", {"nome": "2026/118", "mi_aspetto": "2026/118"}, fin(*base, *righe118), fin(*base, {**righe118[0], "s": "scelta"}, righe118[1]), (bianca, spuntata))
ver(g["atteso"] is None and "si vedeva anche prima" in t and not g["a_vuoto"], "atteso: c'era gia' prima del clic, e non prova niente", t)
t, g = gesto("scrivi_testo", {"testo": "Rossetti", "mi_aspetto": "Rossetti"}, fin(*base, *righe118), fin(*base, *righe118, el("Cliente", "Edit", "Rossetti")), (bianca, spuntata))
ver(g["atteso"] is True and "come ti aspettavi" in t, "atteso: quello appena scritto vale", t)
C._PRIMA.clear()
ver(C.aggiungi("clicca", {}, "Fatto.") == ("Fatto.", {}), "senza il «prima» non dice niente")
buona, C.dopo = C.dopo, lambda *_: 1 / 0
ver(C.aggiungi("clicca", {}, "Fatto.") == ("Fatto.", {}), "se il controllo si rompe il gesto resta riuscito")
C.dopo = buona

# --- il quaderno: non passa per fatto, si riprova una volta, e vale solo finche' lo schermo resta quello
q, a = ragionamento.Quaderno("prova"), {"numero": 1, "nome": "Salva"}
motivo = q.registra("pc_clicca_elemento", a, "SENZA EFFETTO. Cliccato «Salva».")
ver(motivo and not q.passi[-1][1] and not q.gia_fallito("pc_clicca_elemento", a), "a vuoto: non riuscito, ma si puo' riprovare")
q.registra("pc_clicca_elemento", a, "SENZA EFFETTO. Cliccato «Salva».")
ver(q.gia_fallito("pc_clicca_elemento", a), "la terza volta uguale no")
q.registra("pc_elementi", {}, "Finestra «Disegni».")
ver(q.gia_fallito("pc_clicca_elemento", a), "guardare non basta a riprovarlo")
q.registra("pc_apri", {"cosa": "x"}, "Aperto x.")
ver(not q.gia_fallito("pc_clicca_elemento", a), "cambiato lo schermo, lo stesso clic e' di nuovo giusto")

# --- dal server: l'attesa arriva al PC, e l'esito torna a Jack
mandate, risposta = [], {}


async def chiedi(u, pc, azione, a=None, attesa=60):
    mandate.append((azione, a)); return dict(risposta)
collegamento_pc.chiedi = chiedi


def server(nome, arg):
    st = {"username": "u", "conv_id": "c", "modo": "auto", "schermo_ok": {"pc1"}, "luogo_pc": {"pc": "pc1", "pc_nome": "PC1", "cartella": ""}}
    return asyncio.run(R._esegui_schermo(st, nome, arg))


risposta.update(ok=True, testo="Clic fatto. (SENZA EFFETTO: ...)", riscontro={"effetto": "niente", "a_vuoto": True})
r = server("pc_clicca", {"x": 5, "y": 5, "mi_aspetto": "Livelli"})
ver(mandate[-1][1]["mi_aspetto"] == "Livelli" and ragionamento.fallito("pc_clicca", r), "a vuoto: per il server non e' riuscito", r)
risposta.update(testo="Clic fatto. (CONTROLLO: comparsi «Livelli».)", riscontro={"effetto": "cambiato", "a_vuoto": False})
ver(not ragionamento.fallito("pc_clicca", server("pc_clicca", {"x": 5, "y": 5})), "cambiato: riuscito")
risposta.pop("riscontro"); risposta["testo"] = "Clic fatto."
ver(server("pc_clicca", {"x": 5, "y": 5}).startswith("Clic fatto."), "un Jack di prima sul PC: come sempre")
con = {t["function"]["name"] for t in R.TOOLS_SCHERMO if "mi_aspetto" in t["function"]["parameters"]["properties"]}
ver(con == {"pc_clicca_elemento", "pc_clicca", "pc_scrivi_testo", "pc_premi_tasti", "pc_trascina", "pc_browser_apri", "pc_browser_clicca",
            "pc_browser_scrivi", "pc_browser_tasti"}, "«mi_aspetto» in ogni gesto, sullo schermo e nel browser di Jack", con)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
