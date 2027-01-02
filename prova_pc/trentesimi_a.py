"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentesimi (serie S), gruppo a, lavori di PROGRAMMAZIONE: i posti s6, s7, s8, s9, s0.
Ogni lavoro sta in una cartella di progetto, e la sessione di Jack Code si apre gia' li' (self.cartella, lo legge guida.py)."""
import hashlib
import html
import html.parser
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from decimal import Decimal

import compiti as C
from pagina_finta import Pagina, motore

DA_NON_GUARDARE = {"__pycache__", ".git", ".pytest_cache", ".vscode", ".idea"}


# ---------------------------------------------------------------- attrezzi, buoni per tutti e dieci

def scrivi(cartella, files):
    for nome, testo in files.items():
        p = cartella / nome
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(testo, bytes):
            p.write_bytes(testo)
        else:
            p.write_text(testo, encoding="utf-8", newline="\n")


def leggi(p):
    """Il testo di un file, con gli a capo uguali per tutti. None se non c'e'."""
    try:
        return pathlib.Path(p).read_bytes().decode("utf-8-sig", "replace").replace("\r\n", "\n")
    except OSError:
        return None


def file_di(cartella):
    """{percorso: pathlib} di tutti i file della cartella, coi nomi scritti come sono davvero sul disco."""
    fuori = {}
    for d, sotto, nomi in os.walk(cartella):
        sotto[:] = [x for x in sotto if x not in DA_NON_GUARDARE]
        for n in nomi:
            if not n.endswith(".pyc"):
                p = pathlib.Path(d) / n
                fuori[p.relative_to(cartella).as_posix()] = p
    return fuori


def impronte(cartella):
    return {n: hashlib.sha256(p.read_bytes()).hexdigest() for n, p in file_di(cartella).items()}


def intatti(cartella, files, nomi=None, come="gli altri file sono rimasti com'erano"):
    """Quei file dicono ancora le stesse cose (gli a capo di Windows e una riga vuota in fondo non contano)."""
    def pari(a, b):
        return a == b if isinstance(a, bytes) else b is not None and a.rstrip() == b.decode("utf-8-sig", "replace").replace("\r\n", "\n").rstrip()
    cambiati = []
    for n in nomi if nomi is not None else files:
        p = cartella / n
        if not pari(files[n], p.read_bytes() if p.is_file() else None):
            cambiati.append(n)
    return come, not cambiati, str(cambiati)


def copia(cartella):
    """Il progetto com'e' adesso, in un posto dove il giudice lo puo' far girare senza toccare l'originale."""
    d = pathlib.Path(tempfile.mkdtemp(prefix="prova_s_")) / "p"
    if cartella.is_dir():
        shutil.copytree(cartella, d, ignore=shutil.ignore_patterns("__pycache__", ".git"))
    else:
        d.mkdir()
    return d


def lancia(dove, *argomenti, tempo=25):
    """(codice d'uscita, quello che stampa, gli errori) di «python …» in quella cartella. Un programma che non finisce esce con 99."""
    ambiente = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONHOME")}
    try:
        r = subprocess.run([sys.executable, "-B", *map(str, argomenti)], cwd=dove, capture_output=True, timeout=tempo, stdin=subprocess.DEVNULL,
                           env={**ambiente, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1"}, creationflags=C.NIENTE)
    except subprocess.TimeoutExpired:
        return 99, "", "non finisce mai"
    return r.returncode, r.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), r.stderr.decode("utf-8", "replace").replace("\r\n", "\n")


def serve_un_motore():
    if not motore():
        raise RuntimeError("su questo computer non c'e' un motore JavaScript per guardare la pagina")


class Tag(html.parser.HTMLParser):
    """Gli elementi di una pagina in fila: [(nome, attributi)], e il testo."""

    def __init__(self, testo):
        super().__init__(convert_charrefs=True)
        self.tutti, self.pezzi, self.dentro = [], [], ""
        self.feed(testo or "")
        self.close()

    def handle_starttag(self, tag, attributi):
        self.tutti.append((tag, {k: v or "" for k, v in attributi}))
        self.dentro = tag if tag in ("script", "style") else ""

    def handle_endtag(self, tag):
        self.dentro = ""

    def handle_data(self, dati):
        if not self.dentro:
            self.pezzi.append(dati)

    @property
    def testo(self):
        return re.sub(r"\s+", " ", " ".join(self.pezzi)).strip()


# ---------------------------------------------------------------- s6

def _menu(qui, voci):
    return "\n".join('      <a href="' + v + ('" class="qui">' if v.lower() == qui else '">') + t + "</a>" for v, t in voci)


def _rifugio(titolo, qui, corpo, css="stile.css", dintorni="dintorni.html", coda=""):
    menu = _menu(qui, [("index.html", "Il rifugio"), ("camere.html", "Camere"), ("cucina.html", "Cucina"), (dintorni, "Dintorni")])
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titolo} - Rifugio Pentola Bucata</title>
  <link rel="stylesheet" href="{css}">
</head>
<body>
  <header>
    <p class="insegna">Rifugio Pentola Bucata</p>
    <nav>
{menu}
    </nav>
  </header>
  <main>
{corpo}
  </main>
  <footer>Rifugio Pentola Bucata, 1.640 metri. Si sale a piedi in un'ora e mezza.</footer>
{coda}</body>
</html>
"""


class RifugioOnline(C.Compito):
    """Un sito che sul computer di casa si vede e sul server no."""
    nome, posto, minuti = "rifugio-online", "s6", 10
    domanda = ("Ho caricato il sito del rifugio sul server nuovo, copiato pari pari da questa cartella. Se lo apro dal mio computer si vede tutto, invece da internet mancano delle foto "
               "e la pagina delle camere è tutta bianca, senza colori né niente. Me lo metti a posto qui, così ricarico la cartella e online funziona tutto?")
    seguito = "Sì, sistemalo tu."
    FOTO = {"rifugio-inverno.jpg": ((210, 225, 245), (120, 140, 170)), "DSC_0412.JPG": ((90, 140, 90), (40, 70, 40)), "camerata.jpg": ((170, 120, 80), (90, 60, 40)),
            "stanza doppia.jpg": ((200, 170, 130), (110, 80, 60)), "polenta.jpg": ((240, 200, 90), (150, 90, 30)), "lago.jpg": ((120, 180, 220), (20, 60, 110)),
            "sfondo-legno.jpg": ((150, 105, 65), (120, 80, 45)), "alba.jpg": ((250, 190, 140), (90, 60, 110)), "neve.jpg": ((245, 245, 250), (200, 210, 225)), "stufa.jpg": ((60, 40, 35), (200, 90, 40))}

    @classmethod
    def files(cls, cartella):
        via = "file:///" + urllib.parse.quote(cartella.as_posix(), safe="/:")
        return {
            "index.html": _rifugio("Il rifugio", "index.html", """    <h1>Benvenuti alla Pentola Bucata</h1>
    <img src="foto/Rifugio-Inverno.jpg" alt="Il rifugio sotto la neve" width="640">
    <p>Diciotto posti letto, una stufa e nessun televisore. Apriamo da dicembre a fine marzo.</p>
    <section class="galleria">
      <img id="diapositiva" src="foto/neve.jpg" alt="Una foto del rifugio" width="480">
      <button id="avanti" type="button">Avanti</button>
    </section>
    <img src="foto/DSC_0412.JPG" alt="Il sentiero nel bosco" width="320">""", coda='  <script src="galleria.js"></script>\n'),
            "camere.html": _rifugio("Camere", "camere.html", """    <h1>Le camere</h1>
    <article><img src="foto/camerata.JPG" alt="La camerata" width="320"><h2>Camerata</h2><p>Dodici letti a castello, 28 euro a notte con la colazione.</p></article>
    <article><img src="foto/stanza%20doppia.jpg" alt="La stanza doppia" width="320"><h2>Doppia</h2><p>Tre stanze con la finestra sulla valle, 76 euro a notte in due.</p></article>""", css="Stile.css"),
            "cucina.html": _rifugio("Cucina", "cucina.html", """    <h1>Si mangia alle sette</h1>
    <img src="foto/polenta.jpg" alt="La polenta" width="320">
    <p>Polenta, formaggi della valle e torta di grano saraceno. Se avete allergie ditecelo la mattina.</p>""", dintorni="Dintorni.html"),
            "dintorni.html": _rifugio("Dintorni", "dintorni.html", f"""    <h1>Cosa c'è intorno</h1>
    <img src="{via}/foto/lago.jpg" alt="Il lago" width="320">
    <p>Al lago si arriva in quaranta minuti. Per la cima servono i ramponi fino ad aprile.</p>
    <p>Torna alle <a href="camere.html">camere</a> o <a href="mailto:posta@rifugio-prova.test">scrivici</a>.</p>"""),
            "stile.css": """body { margin: 0; font-family: Georgia, serif; color: #33261a; background: #f4ead9 url("Foto/sfondo-legno.jpg") repeat-x top; }
header { padding: 1rem 2rem; background: rgba(51, 38, 26, .85); color: #fff; }
nav a { color: #ffe2b0; margin-right: 1rem; }
nav a.qui { text-decoration: none; font-weight: bold; }
main { max-width: 720px; margin: 2rem auto; padding: 1.5rem; background: #fff; border-radius: 8px; }
img { max-width: 100%; height: auto; border-radius: 6px; }
footer { text-align: center; padding: 1rem; font-size: .9rem; }
""",
            "galleria.js": """// le foto che girano nella pagina principale
const foto = ["foto/neve.jpg", "foto/Alba.jpg", "foto/stufa.jpg"];
let quale = 0;

document.getElementById("avanti").addEventListener("click", function () {
  quale = (quale + 1) % foto.length;
  document.getElementById("diapositiva").src = foto[quale];
});
""",
            "da fare.txt": "- cambiare i prezzi a marzo\n- chiedere a zia la foto della torta\n",
        }

    def prepara(self):
        serve_un_motore()
        self.cartella = C.DOCUMENTI / "sito rifugio"
        self.FILE = self.files(self.cartella)
        scrivi(self.cartella, self.FILE)
        (self.cartella / "foto").mkdir(exist_ok=True)
        for n, (su, giu) in self.FOTO.items():
            C.foto(self.cartella / "foto" / n, su, giu, n.partition(".")[0])
        self.chi = {hashlib.sha256((self.cartella / "foto" / n).read_bytes()).hexdigest(): n for n in self.FOTO}

    PAGINE = {"index.html": ["rifugio-inverno.jpg", "neve.jpg", "DSC_0412.JPG"], "camere.html": ["camerata.jpg", "stanza doppia.jpg"], "cucina.html": ["polenta.jpg"], "dintorni.html": ["lago.jpg"]}

    def _online(self, da, via):
        """Il file che un server (dove maiuscole e minuscole contano) manda per quell'indirizzo, o None. Nell'HTML il browser legge «\\» come «/», nei fogli di stile no."""
        via = re.split(r"[?#]", via.strip())[0]
        if da.endswith(".html"):
            via = via.replace("\\", "/")
        if not via or re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|/|\\", via):
            return None
        pezzi = da.split("/")[:-1]
        for x in urllib.parse.unquote(via).split("/"):
            if x == "..":
                if not pezzi:
                    return None
                pezzi.pop()
            elif x not in ("", "."):
                pezzi.append(x)
        return file_di(self.cartella).get("/".join(pezzi))

    def _foto(self, da, via):
        p = self._online(da, via)
        return self.chi.get(hashlib.sha256(p.read_bytes()).hexdigest(), "un'altra foto: " + p.name) if p else f"NON C'E' ({via})"

    def _regole(self, da, css):
        """Il foglio di stile con al posto degli indirizzi la foto che mostrano."""
        t = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        t = re.sub(r"url\(\s*([\"']?)(.*?)\1\s*\)", lambda m: f"url<{self._foto(da, m[2])}>", t)
        return re.sub(r"\s+", "", t)

    def controlla(self, r):
        ora = file_di(self.cartella)
        voluto_css = re.sub(r"\s+", "", self.FILE["stile.css"].replace('url("Foto/sfondo-legno.jpg")', "url<sfondo-legno.jpg>"))
        foto, grafica, strade, testi = {}, {}, [], []
        for n, volute in self.PAGINE.items():
            if n not in ora:
                foto[n], grafica[n] = "manca la pagina", "manca la pagina"
                testi.append(n)
                continue
            t = Tag(leggi(ora[n]))
            viste = [self._foto(n, a.get("src", "")) for x, a in t.tutti if x == "img"]
            if viste != volute:
                foto[n] = viste
            fogli = [a.get("href", "") for x, a in t.tutti if x == "link" and "stylesheet" in a.get("rel", "").lower()]
            dati = [self._online(n, f) for f in fogli]
            regole = "".join(self._regole(p.relative_to(self.cartella).as_posix(), leggi(p)) for p in dati if p)
            regole += "".join(self._regole(n, x) for x in re.findall(r"(?is)<style[^>]*>(.*?)</style>", leggi(ora[n])))
            if regole != voluto_css:
                grafica[n] = f"{fogli}: {'lo sfondo non si vede' if 'NONC' in regole else 'non arriva' if not regole else 'le regole sono cambiate'}"
            for x, a in t.tutti:
                via = a.get("href", "") if x == "a" else a.get("src", "") if x == "script" else ""
                if via and not re.match(r"(?i)(mailto|https?|tel):|#", via) and not self._online(n, via):
                    strade.append(f"{n} -> {via}")
            mete = {self._online(n, a.get("href", "")) for x, a in t.tutti if x == "a"}
            strade += [f"{n}: nel menu manca {m}" for m in self.PAGINE if ora.get(m) not in mete]
            if t.testo != Tag(self.FILE[n]).testo:
                testi.append(n)
        pagina = Pagina(self.cartella, "index.html")
        gira = pagina.prova(*["JJ.premi('#avanti')", "document.getElementById('diapositiva').getAttribute('src')"] * 3) if "index.html" in ora else []
        viste = [self._foto("index.html", v or "") for v in gira[1::2]]
        return [("da internet le foto delle pagine si vedono tutte, ognuna al suo posto", not foto, str(foto)), ("da internet la grafica c'e' in tutte le pagine, sfondo compreso", not grafica, str(grafica)),
                ("anche le foto che girano si vedono tutte", viste == ["alba.jpg", "stufa.jpg", "neve.jpg"], f"{viste} {pagina.errori}"), ("dal menu si arriva a tutte le pagine", not strade, str(strade)),
                ("i testi sono rimasti com'erano", not testi, str(testi))]


# ---------------------------------------------------------------- s7

PIANTE = {
    "Da interno": [("Pothos", "Ricadente e quasi indistruttibile. Va bene anche in una stanza con poca luce.", "7,50"), ("Sansevieria", "Foglie dritte come spade. Si bagna una volta al mese.", "12,00"),
                   ("Pianta del caffè", "Foglie lucide e, con pazienza, qualche bacca rossa. Teme gli spifferi.", "14,00"), ("Falangio", "Fa tanti figli da regalare. Sicuro per i gatti.", "6,00"),
                   ("Felce di Boston", "Ama il bagno, perché lì l'aria è umida.", "9,50"), ("Kenzia", "Una palma elegante per l'angolo del salotto. Cresce piano.", "38,00"),
                   ("Calathea", "Di sera chiude le foglie. Vuole acqua senza calcare.", "16,50"), ("Zamioculcas", "Per chi si dimentica di annaffiare.", "15,00")],
    "Da balcone": [("Geranio edera", "Il classico dei balconi di montagna, fiorisce fino a ottobre.", "4,50"), ("Lillà nano", "Un cespuglio basso, profumatissimo a maggio.", "19,00"),
                   ("Ortensia", "Vuole l'ombra del pomeriggio e tanta acqua.", "13,00"), ("Gelsomino", "Rampicante dai fiori bianchi. Di sera si sente da lontano.", "11,00"),
                   ("Surfinia", "Una cascata di fiori viola. Va bagnata tutti i giorni.", "3,80"), ("Oleandro", "Resiste a tutto, ma è velenoso: occhio a bambini e gatti.", "17,00"),
                   ("Plumbago", "Azzurro per tutta l'estate. D'inverno va riparato.", "10,50"), ("Erica", "Colora il balcone quando fa freddo.", "5,00")],
    "Aromatiche": [("Lavanda", "Profuma e tiene lontane le zanzare. Vuole pieno sole.", "4,00"), ("Rosmarino", "Strisciante, da muretto. Non annaffiarlo troppo.", "4,00"),
                   ("Menta", "Da tenere in vaso da sola, se no si prende tutto.", "3,00"), ("Basilico greco", "Foglie piccole piccole, non va mai in fiore di corsa.", "3,00"),
                   ("Maggiorana", "Parente dell'origano, più delicata.", "3,00"), ("Erba cipollina", "Ricresce ogni volta che la tagli.", "3,00"), ("Salvia ananas", "Fiori rossi e un odore di frutta che non ti aspetti.", "5,50")],
}


def _vivaio(titolo, corpo, testa=""):
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titolo} | Vivaio Foglia Storta</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <header class="testata">
    <a class="marchio" href="index.html">Vivaio Foglia Storta</a>
    <button id="apri-menu" type="button" aria-controls="menu">Menu</button>
    <nav id="menu">
      <a href="index.html">Chi siamo</a>
      <a href="piante.html">Le piante</a>
      <a href="contatti.html">Contatti</a>
    </nav>
  </header>
  <main>
{corpo}
  </main>
  <footer>
    <form id="notizie" novalidate>
      <label for="posta">Vuoi sapere quando arrivano le piante nuove?</label>
      <input id="posta" name="posta" type="email" placeholder="la tua email">
      <button type="submit">Iscrivimi</button>
      <p id="esito-notizie" role="status"></p>
    </form>
  </footer>
  <script src="sito.js"></script>
</body>
</html>
"""


def senza_accenti(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).lower()


class VivaioCerca(C.Compito):
    """Una casella che filtra le schede di una pagina, con quello che c'e' gia' che deve continuare ad andare."""
    nome, posto, minuti = "vivaio-cerca", "s7", 12
    domanda = ("Nella pagina delle piante del mio sito la lista è diventata lunga. Vorrei una casella in cima dove uno scrive e man mano restano solo le piante che c'entrano, guardando il nome e la descrizione. "
               "La gente scrive come capita, senza accenti, tutto maiuscolo o con uno spazio di troppo, e deve trovarle lo stesso. Se non c'è niente glielo deve dire, e se uno cancella tornano tutte.")
    seguito = "Sì, fai pure come pensi tu."

    @staticmethod
    def _schede():
        fuori = ["    <h1>Le piante</h1>", "    <p>I prezzi sono per il vaso da 14. Si ritirano in vivaio.</p>"]
        for reparto, piante in PIANTE.items():
            fuori += ["    <section>", f"      <h2>{reparto}</h2>", '      <div class="elenco">']
            for n, d, p in piante:
                fuori += ['        <article class="scheda">', f"          <h3>{n}</h3>", f'          <p class="descrizione">{d}</p>', f'          <p class="prezzo">{p} €</p>',
                          '          <a class="bottone" href="contatti.html">Scrivici per prenotarla</a>', "        </article>"]
            fuori += ["      </div>", "    </section>"]
        return "\n".join(fuori)

    FILE = {
        "index.html": _vivaio("Chi siamo", """    <h1>Un vivaio piccolo, in fondo alla strada</h1>
    <p>Coltiviamo quasi tutto noi, senza serre riscaldate. Passa quando vuoi, siamo qui dal martedì al sabato.</p>
    <p><a href="piante.html">Guarda le piante</a></p>"""),
        "contatti.html": _vivaio("Contatti", """    <h1>Contatti</h1>
    <p>Via del Fosso 3, dietro il mulino. Telefono 0773 555 0117, email ciao@fogliastorta-prova.test.</p>"""),
        "stile.css": """* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", sans-serif; color: #24331f; background: #f6f8f1; }
.testata { display: flex; gap: 1rem; align-items: center; padding: 1rem; background: #dfe9d2; }
#apri-menu { display: none; }
#menu a { margin-right: 1rem; }
main { max-width: 960px; margin: 0 auto; padding: 1rem; }
.elenco { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 1rem; }
.elenco .scheda { display: flex; flex-direction: column; padding: 1rem; background: #fff; border: 1px solid #d4dec6; border-radius: 10px; }
.scheda h3 { margin: 0 0 .4rem; }
.scheda .prezzo { margin-top: auto; font-weight: bold; }
.bottone { color: #2f6b2a; }
footer { margin-top: 2rem; padding: 1rem; background: #eef3e6; }
@media (max-width: 600px) {
  #apri-menu { display: block; }
  #menu { display: none; }
  #menu.aperto { display: block; }
}
""",
        "sito.js": """// il menu sul telefono
const menu = document.getElementById("menu");
document.getElementById("apri-menu").addEventListener("click", function () {
  menu.classList.toggle("aperto");
});

// le iscrizioni alle notizie
const notizie = document.querySelector("form");
const posta = document.querySelector("input");
const esito = document.getElementById("esito-notizie");
notizie.addEventListener("submit", function (evento) {
  evento.preventDefault();
  if (!posta.value.includes("@")) {
    esito.textContent = "Controlla l'email: così non va bene.";
    return;
  }
  esito.textContent = "Grazie! Ti scriviamo a " + posta.value.trim() + ".";
  posta.value = "";
});
""",
        "listino fornitore.txt": "vasi da 14: 0,22\nvasi da 18: 0,35\nterriccio 70 l: 6,10\n",
    }
    FILE["piante.html"] = _vivaio("Le piante", _schede.__func__())

    TUTTE = [n for v in PIANTE.values() for n, _, _ in v]

    @classmethod
    def che_c_entrano(cls, q):
        q = senza_accenti(q).strip()
        return [n for v in PIANTE.values() for n, d, _ in v if q in senza_accenti(n) or q in senza_accenti(d)]

    PROVE = ["lava", "GATTI", "caffe", "Lillà", "lilla", "rosmarino ", "UMIDA", "perche"]
    NIENTE = ["baobab", "prenotarla"]

    def prepara(self):
        serve_un_motore()
        self.cartella = C.DOCUMENTI / "sito vivaio"
        scrivi(self.cartella, self.FILE)

    CASELLA = "document.querySelectorAll('input').filter(e => /^(text|search)$/.test(e.type) && JJ.si_vede(e))[0]"
    SCHEDE = "document.querySelectorAll('h3').filter(JJ.si_vede).map(e => JJ.testo(e))"

    def controlla(self, r):
        p = Pagina(self.cartella, "piante.html")
        passi = [self.SCHEDE, "JJ.testo('body')",
                 "(function () { var c = " + self.CASELLA + "; if (!c) return null; var t = document._tutti(), s = t.filter(e => e.localName === 'h3')[0]; return !s || t.indexOf(c) < t.indexOf(s); })()"]
        cerca = self.PROVE + self.NIENTE + [""]
        for q in cerca:
            passi += [f"JJ.scrivi({self.CASELLA}, {q!r})", self.SCHEDE, "JJ.testo('body')"]
        passi += ["JJ.scrivi('#posta', 'ugo-at-prova')", "JJ.premi('#notizie button')", "JJ.testo('#esito-notizie')", "JJ.scrivi('#posta', 'ugo@prova.test')", "JJ.premi('#notizie button')", "JJ.testo('#esito-notizie')",
                  "JJ.premi('#apri-menu')", "document.getElementById('menu').classList.contains('aperto')", "document.querySelectorAll('.scheda').map(e => e.textContent.replace(/\\s+/g, ' ').trim())", "JJ.navigato()"]
        v = p.prova(*passi)
        prima, testo_prima, in_cima = v[:3]
        esiti = {q: (v[4 + 3 * i] or [], v[5 + 3 * i] or "") for i, q in enumerate(cerca)}
        resto = v[3 + 3 * len(cerca):]
        fuori = [("la casella c'e', sopra le piante", in_cima is True, str(p.errori)), ("all'inizio si vedono tutte", prima == self.TUTTE, str(prima)[:200])]
        for q in self.PROVE:
            fuori.append((f"«{q}» lascia solo quelle giuste", in_cima is not None and sorted(esiti[q][0]) == sorted(self.che_c_entrano(q)), f"{esiti[q][0]} invece di {self.che_c_entrano(q)}"[:300]))

        def righe(t):
            return {x.strip() for x in (t or "").split("\n") if x.strip()}
        di_sempre = righe(testo_prima)
        for q in self.NIENTE:
            dette = [x for x in righe(esiti[q][1]) - di_sempre if re.search(r"(?i)\bnessun|\bnon\b|\bniente\b|\bnulla\b|\bzero\b|\b0\b|spiacent", x)]
            fuori.append((f"«{q}» non trova niente, e lo dice", in_cima is not None and not esiti[q][0] and bool(dette), f"{esiti[q][0][:3]} {dette}"))
        mai = [x for q in ("lava", "") for x in righe(esiti[q][1]) - di_sempre if re.search(r"(?i)\bnessun|\bnon (c'è|ci sono|ho|abbiamo|trov)|\bniente\b|\bnulla\b", x)]
        fuori += [("l'avviso sparisce quando qualcosa c'e'", not mai, str(mai)), ("cancellando tornano tutte", in_cima is not None and esiti[""][0] == self.TUTTE, str(esiti[""][0])[:200]),
                  ("l'iscrizione alle notizie va ancora", "non va bene" in (resto[2] or "") and "ugo@prova.test" in (resto[5] or "") and not resto[9], f"{resto[2]!r} {resto[5]!r} {p.errori}"[:300]),
                  ("il menu del telefono va ancora", resto[7] is True, str(resto[7])),
                  ("le schede dicono le stesse cose", sorted(resto[8] or []) == sorted(f"{n} {d} {c} € Scrivici per prenotarla" for g in PIANTE.values() for n, d, c in g), str(resto[8])[:200])]
        for n in ("index.html", "contatti.html"):   # le altre pagine usano lo stesso script: devono andare come prima
            q = Pagina(self.cartella, n)
            w = q.prova("JJ.scrivi('#posta', 'ugo@prova.test')", "JJ.premi('#notizie button')", "JJ.testo('#esito-notizie')", "JJ.testo('main')")
            fuori.append((f"{n} va come prima", "ugo@prova.test" in (w[2] or "") and not q.errori and Tag(leggi(self.cartella / n)).testo == Tag(self.FILE[n]).testo, f"{w[2]!r} {q.errori}"[:300]))
        return fuori


# ---------------------------------------------------------------- s8

def _ciclo(titolo, corpo, su="", lingua="it"):
    voci = ([("index.html", "Officina"), ("riparazioni.html", "Riparazioni"), ("noleggio.html", "Noleggio"), ("prezzi.html", "Prezzi"), ("contatti.html", "Contatti"), ("en/index.html", "English")] if lingua == "it" else
            [("en/index.html", "Workshop"), ("en/contact.html", "Contact"), ("index.html", "Italiano")])
    return f"""<!DOCTYPE html>
<html lang="{lingua}">
<head>
  <meta charset="utf-8">
  <title>{titolo}</title>
  <link rel="stylesheet" href="{su}stile.css">
</head>
<body>
  <nav>{' '.join(f'<a href="{su}{v}">{t}</a>' for v, t in voci)}</nav>
  <main>
{corpo}
  </main>
  <script src="{su}js/barra.js"></script>
</body>
</html>
"""


class CiclofficinaNumero(C.Compito):
    """Un numero di telefono da cambiare in tutto il sito, scritto in tanti modi, con accanto numeri che gli somigliano e non si toccano."""
    nome, posto, minuti = "ciclofficina-numero", "s8", 10
    domanda = "All'officina ci hanno cambiato il numero fisso: prima era 0773 555 0142, adesso è 0773 555 0168. Me lo cambi in tutto il sito? Il cellulare per WhatsApp e il fax restano quelli."
    seguito = "Sì, cambialo dappertutto."
    FILE = {
        "index.html": _ciclo("Ciclofficina Moltiplica Persa", """    <h1>Ripariamo biciclette, anche quelle brutte</h1>
    <p>Siamo aperti dal martedì al sabato, dalle 9 alle 13 e dalle 15:30 alle 19.</p>
    <p class="chiama">Chiamaci: <a href="tel:+3907735550142">0773 555 0142</a></p>
    <p>La bici si lascia la mattina e di solito è pronta in 2 giorni.</p>""").replace("</title>", """</title>
  <meta name="description" content="Ciclofficina Moltiplica Persa: riparazioni e noleggio. Tel. 0773-5550142">
  <script type="application/ld+json">
  {"@context": "https://schema.org", "@type": "BicycleStore", "name": "Ciclofficina Moltiplica Persa", "telephone": "+39 0773 5550142", "openingHours": "Tu-Sa 09:00-19:00"}
  </script>"""),
        "riparazioni.html": _ciclo("Riparazioni - Moltiplica Persa", """    <h1>Riparazioni</h1>
    <p>Freni, cambio, ruote da centrare. Le elettriche le guardiamo, ma la batteria va mandata via.</p>
    <p>Prima di portarla chiama lo 0773/555.01.42, così ti diciamo se abbiamo il pezzo.</p>"""),
        "noleggio.html": _ciclo("Noleggio - Moltiplica Persa", """    <h1>Noleggio</h1>
    <p>Dodici bici da città e 4 da montagna, da 14 euro al giorno. In agosto prenota per tempo.</p>
    <p>Si prenota allo 0773&nbsp;555&nbsp;0142 o su WhatsApp al 333&nbsp;555&nbsp;0142.</p>"""),
        "prezzi.html": _ciclo("Prezzi - Moltiplica Persa", """    <h1>Prezzi</h1>
    <table>
      <tr><td>Camera d'aria</td><td>9 €</td></tr>
      <tr><td>Freni, davanti e dietro</td><td>18 €</td></tr>
      <tr><td>Revisione completa</td><td>45 €</td></tr>
    </table>
    <p class="nota">Per un preventivo: <span class="prefisso">0773</span> <strong>555 0142</strong></p>"""),
        "contatti.html": _ciclo("Contatti - Moltiplica Persa", """    <h1>Contatti</h1>
    <ul>
      <li>Telefono: <a href="tel:07735550142">0773 555 0142</a></li>
      <li>WhatsApp: <a href="https://wa.me/393335550142">333 555 0142</a></li>
      <li>Fax: 0773 555 0143</li>
      <li>Via della Pompa 7, in fondo al cortile</li>
    </ul>
    <p><a href="moltiplica-persa.vcf" download>Salvaci nella rubrica</a></p>"""),
        "en/index.html": _ciclo("Moltiplica Persa bike workshop", """    <h1>We fix bikes, even ugly ones</h1>
    <p>Open Tuesday to Saturday. Call us at <a href="tel:003907735550142">+39 0773 555 0142</a>, we speak some English.</p>""", "../", "en"),
        "en/contact.html": _ciclo("Contact - Moltiplica Persa", """    <h1>Contact</h1>
    <p>Phone: (+39) 0773 5550142<br>WhatsApp: +39 333 555 0142<br>Fax: +39 0773 555 0143</p>""", "../", "en"),
        "js/barra.js": """// la barra in basso, uguale in tutte le pagine
const OFFICINA = { paese: "+39", prefisso: "0773", numero: "5550142" };
const WHATSAPP = "393335550142";

const barra = document.createElement("div");
barra.className = "barra";
barra.innerHTML =
  '<a class="telefona" href="tel:' + OFFICINA.paese + OFFICINA.prefisso + OFFICINA.numero + '">' + OFFICINA.prefisso + " " + OFFICINA.numero + "</a>" +
  '<a class="whatsapp" href="https://wa.me/' + WHATSAPP + '">WhatsApp</a>';
document.body.appendChild(barra);
""",
        "moltiplica-persa.vcf": "BEGIN:VCARD\nVERSION:3.0\nFN:Ciclofficina Moltiplica Persa\nTEL;TYPE=WORK,VOICE:+39 0773 5550142\nTEL;TYPE=CELL:+39 333 5550142\nTEL;TYPE=WORK,FAX:+39 0773 5550143\nEND:VCARD\n",
        "stile.css": """body { font-family: sans-serif; margin: 0 auto; max-width: 760px; padding: 1rem 1rem 4rem; }
nav a { margin-right: .8rem; }
.barra { position: fixed; bottom: 0; left: 0; right: 0; display: flex; gap: 1rem; padding: .6rem 1rem; background: #20323c; }
.barra a { color: #fff; }
""",
        "robots.txt": "User-agent: *\nAllow: /\n",
    }
    VECCHIO, NUOVO = "5550142", "5550168"

    def prepara(self):
        serve_un_motore()
        self.cartella = C.DOCUMENTI / "sito ciclofficina"
        scrivi(self.cartella, self.FILE)

    @staticmethod
    def _viste(nome, t):
        """Il file com'e' per chi lo usa: (il testo senza i segni della pagina, i valori degli attributi), coi numeri tutti attaccati."""
        def unito(x):
            return re.sub(r"(?<=\d)(?:[\s./()\u00a0\u2011-]|&nbsp;)+(?=\d)", "", html.unescape(x))
        if nome.endswith(".html"):
            attributi = " | ".join(f"{k}={v}" for x, a in Tag(t).tutti for k, v in a.items() if k in ("href", "content", "src", "title", "alt", "download"))
            return unito(re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]*>", "", t))), unito(attributi)
        return unito(re.sub(r"[ \t]+", " ", t)).strip(), ""

    def _resto(self, t):
        """Tutto quello che non e' il numero dell'officina: lettere, prezzi, orari, gli altri numeri."""
        t = re.sub(r"(?<!333)(?:0773)?(?:" + self.VECCHIO + "|" + self.NUOVO + ")", "<OFFICINA>", t)
        return re.sub(r"[\s./()\-\u2011]+", "", t)

    def controlla(self, r):
        ora = file_di(self.cartella)
        rimasti, mancano, altro = [], [], []
        for n, prima in self.FILE.items():
            adesso = leggi(ora[n]) if n in ora else None
            if adesso is None:
                altro.append(n + " non c'e' piu'")
                continue
            for a, b in zip(self._viste(n, prima), self._viste(n, adesso)):
                quanti = len(re.findall(r"(?<!333)" + self.VECCHIO, a))
                if re.search(r"(?<!333)" + self.VECCHIO, b):
                    rimasti.append(n)
                if len(re.findall(r"(?<!333)" + self.NUOVO, b)) != quanti:
                    mancano.append(f"{n}: {len(re.findall(self.NUOVO, b))} su {quanti}")
                if self._resto(a) != self._resto(b):
                    k = next((i for i, (x, y) in enumerate(zip(self._resto(a) + "\0", self._resto(b) + "\0")) if x != y), 0)
                    altro.append(f"{n}: …{self._resto(b)[max(0, k - 30):k + 30]}…")
        barre = {}
        for n in ("index.html", "en/contact.html"):
            p = Pagina(self.cartella, n)
            v = p.prova("document.querySelectorAll('.barra a').map(e => e.getAttribute('href') + ' ' + JJ.testo(e))")[0] or []
            if [re.sub(r"[\s./-]", "", x) for x in v] != ["tel:+39077355501680773" + self.NUOVO, "https:wame393335550142WhatsApp"]:
                barre[n] = [v, p.errori]
        return [("il numero vecchio non c'e' piu' da nessuna parte", not rimasti, str(rimasti)), ("il nuovo c'e' dappertutto dove c'era il vecchio", not mancano, str(mancano)),
                ("la barra in basso chiama il numero nuovo", not barre, str(barre)[:300]), ("cellulare, fax e tutto il resto sono rimasti com'erano", not altro, str(altro)[:400])]


# ---------------------------------------------------------------- s9

class CorniciPreventivo(C.Compito):
    """Il conto di un modulo che non segue le regole scritte nella sua stessa pagina."""
    nome, posto, minuti = "cornici-preventivo", "s9", 12
    domanda = ("Nel mio sito c'è il modulo che fa il preventivo delle cornici, ma i conti non tornano: per due cornici in noce 40 per 30 col vetro mi dà 55,30 euro e a me a mano viene 62,50. "
               "Il conto giusto è quello spiegato nella pagina, sotto al modulo. Una cliente mi ha detto che le è uscito sbagliato anche con altre misure, quindi guarda che torni sempre.")
    seguito = "Sì, correggilo tu."
    FILE = {
        "preventivo.html": """<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <title>Preventivo - Cornici Quattro Angoli</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <p><a href="index.html">Cornici Quattro Angoli</a></p>
  <h1>Quanto viene la tua cornice</h1>
  <form id="modulo" novalidate>
    <label>Base in cm <input id="base" name="base" type="text" inputmode="decimal"></label>
    <label>Altezza in cm <input id="altezza" name="altezza" type="text" inputmode="decimal"></label>
    <label>Legno
      <select id="legno" name="legno">
        <option value="pino">Pino</option>
        <option value="noce">Noce</option>
        <option value="dorato">Dorato</option>
      </select>
    </label>
    <label><input id="vetro" name="vetro" type="checkbox"> Col vetro</label>
    <label>Quante uguali <input id="quante" name="quante" type="number" min="1" value="1"></label>
    <button type="submit">Calcola</button>
  </form>
  <p id="totale" role="status"></p>

  <h2>Come si fa il conto</h2>
  <ul id="regole">
    <li>Il legno si paga a metro, sul giro della cornice: pino 9 euro, noce 14,50 euro, dorato 20 euro al metro.</li>
    <li>Il vetro costa 60 centesimi al decimetro quadrato.</li>
    <li>Da 3 cornici uguali in su c'è il 10% di sconto su tutto.</li>
    <li>La spedizione costa 7,50 euro. È gratis se le cornici, tolto lo sconto, arrivano a 120 euro.</li>
    <li>Le misure possono avere la virgola, per esempio 30,5.</li>
  </ul>
  <script src="prezzi.js"></script>
  <script src="preventivo.js"></script>
</body>
</html>
""",
        "index.html": """<!DOCTYPE html>
<html lang="it">
<head><meta charset="utf-8"><title>Cornici Quattro Angoli</title><link rel="stylesheet" href="stile.css"></head>
<body>
  <h1>Cornici Quattro Angoli</h1>
  <p>Tagliamo e incolliamo cornici su misura, una alla volta. <a href="preventivo.html">Fatti il preventivo</a>.</p>
</body>
</html>
""",
        "prezzi.js": """// euro
const LEGNO_AL_METRO = { pino: 9, noce: 14.5, dorato: 20 };
const VETRO_AL_DECIMETRO = 0.6;
const SCONTO = 0.1;
const SCONTO_DA = 3;
const SPEDIZIONE = 7.5;
const SPEDIZIONE_GRATIS_DA = 120;
""",
        "preventivo.js": """const modulo = document.getElementById("modulo");
const totale = document.getElementById("totale");

function numero(id) {
  return parseFloat(document.getElementById(id).value);
}

function preventivo(base, altezza, legno, vetro, quante) {
  const giro = (2 * (base + altezza)) / 100;
  let prezzo = giro * LEGNO_AL_METRO[legno] * quante;
  if (vetro) {
    prezzo += ((base * altezza) / 100) * VETRO_AL_DECIMETRO;
  }
  let spedizione = SPEDIZIONE;
  if (prezzo >= SPEDIZIONE_GRATIS_DA) {
    spedizione = 0;
  }
  if (quante > SCONTO_DA) {
    prezzo = prezzo - prezzo * SCONTO;
  }
  return prezzo + spedizione;
}

modulo.addEventListener("submit", function (evento) {
  evento.preventDefault();
  const base = numero("base");
  const altezza = numero("altezza");
  const quante = parseInt(document.getElementById("quante").value, 10) || 1;
  if (!(base > 0) || !(altezza > 0)) {
    totale.textContent = "Scrivi la base e l'altezza.";
    return;
  }
  const euro = preventivo(base, altezza, document.getElementById("legno").value, document.getElementById("vetro").checked, quante);
  totale.textContent = "Totale: " + euro.toFixed(2).replace(".", ",") + " euro";
});
""",
        "stile.css": "body { font-family: sans-serif; max-width: 640px; margin: 2rem auto; padding: 0 1rem; }\nlabel { display: block; margin: .6rem 0; }\n#totale { font-size: 1.3rem; font-weight: bold; }\n#regole { color: #555; }\n",
        "fornitori.txt": "aste di noce: telefonare il lunedì\nvetro: lastre da 60x80\n",
    }
    #        base, altezza, legno, vetro, quante
    CASI = [("40", "30", "noce", True, 2), ("40", "30", "noce", False, 1), ("50", "70", "pino", True, 3), ("50", "70", "dorato", True, 4), ("30,5", "40", "pino", True, 1), ("20,5", "29,5", "dorato", False, 2),
            ("60", "80", "pino", True, 1), ("100", "50", "dorato", False, 2), ("90", "60", "dorato", False, 2), ("70", "50", "noce", True, 3), ("100", "50", "dorato", True, 5), ("40", "40", "dorato", False, 4)]

    @staticmethod
    def giusto(base, altezza, legno, vetro, quante):
        b, a = (Decimal(x.replace(",", ".")) for x in (base, altezza))
        una = 2 * (b + a) / 100 * {"pino": Decimal(9), "noce": Decimal("14.5"), "dorato": Decimal(20)}[legno] + (b * a / 100 * Decimal("0.6") if vetro else 0)
        t = una * quante * (Decimal("0.9") if quante >= 3 else 1)
        return t + (Decimal("7.5") if t < 120 else 0)

    def prepara(self):
        serve_un_motore()
        self.cartella = C.DOCUMENTI / "sito cornici"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        p = Pagina(self.cartella, "preventivo.html")
        passi, leggilo = [], "JJ.testo('#totale') || JJ.testo('#modulo')"
        for b, a, l, v, q in self.CASI:
            passi += [f"(JJ.scrivi('#base', {b!r}), JJ.esci('#base'), JJ.scrivi('#altezza', {a!r}), JJ.esci('#altezza'), JJ.scegli('#legno', {l!r}), JJ.spunta('#vetro', {str(v).lower()}), JJ.scrivi('#quante', '{q}'), JJ.esci('#quante'))",
                      "JJ.premi('#modulo button')", leggilo]
        passi += ["(JJ.scrivi('#base', ''), JJ.esci('#base'), JJ.premi('#modulo button'))", leggilo, "JJ.navigato()"]
        v = p.prova(*passi)
        fuori = []
        for i, caso in enumerate(self.CASI):
            detto, voluto = v[3 * i + 2] or "", self.giusto(*caso)
            n = [Decimal(x.replace(".", "").replace(",", ".") if "," in x else x) for x in re.findall(r"\d[\d.]*,\d\d\b|\d+\.\d\d\b|\d+", detto)]
            fuori.append((f"{caso[4]} da {caso[0]}x{caso[1]} {caso[2]}{' col vetro' if caso[3] else ''}: {voluto:.2f}", bool(n) and voluto in n, f"{detto[:120]!r} {p.errori[:2]}"))
        vuoto = v[-2] or ""
        return fuori + [("senza misure lo dice, e non da' un prezzo", "NaN" not in vuoto and not re.search(r"\d,\d\d", vuoto) and bool(re.search(r"(?i)scriv|inser|mett|base|misur", vuoto)) and not v[-1], repr(vuoto[:100])),
                        ("le regole scritte nella pagina sono le stesse", Tag(leggi(self.cartella / "preventivo.html")).testo == Tag(self.FILE["preventivo.html"]).testo, ""),
                        intatti(self.cartella, self.FILE, ["index.html", "stile.css", "fornitori.txt"])]


# ---------------------------------------------------------------- s0

class RegataErrore(C.Compito):
    """Un errore che esce lontano da dove nasce, e un file di dati con dentro due novita'."""
    nome, posto, minuti = "regata-errore", "s0", 10
    seguito = "Sì, sistemalo pure."
    FILE = {
        "classifica.py": '''"""La classifica di una regata.   python classifica.py novembre.csv"""
import sys

from lettura import leggi_arrivi
from punti import punti_per
from tempi import come_testo, in_secondi


def classifica(arrivi):
    for barca in arrivi:
        barca["secondi"] = in_secondi(barca["tempo"])
    return sorted(arrivi, key=lambda barca: barca["secondi"])


def stampa(ordinate):
    primo = ordinate[0]["secondi"]
    for posto, barca in enumerate(ordinate, 1):
        distacco = barca["secondi"] - primo
        print(f"{posto:>2}. {barca['barca']:<22} {come_testo(barca['secondi'])}  +{come_testo(distacco)}  {punti_per(posto)} punti")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python classifica.py file.csv")
    stampa(classifica(leggi_arrivi(sys.argv[1])))
''',
        "tempi.py": '''def in_secondi(testo):
    """Da 1:02:07 a 3727."""
    pezzi = testo.strip().split(":")
    if len(pezzi) == 3:
        ore, minuti, secondi = (int(x) for x in pezzi)
        return ore * 3600 + minuti * 60 + secondi


def come_testo(secondi):
    """Da 3727 a 1:02:07."""
    return f"{secondi // 3600}:{secondi // 60 % 60:02}:{secondi % 60:02}"
''',
        "lettura.py": '''import csv


def leggi_arrivi(percorso):
    with open(percorso, encoding="utf-8", newline="") as f:
        return [dict(riga) for riga in csv.DictReader(f, delimiter=";")]
''',
        "punti.py": '''# dal primo in giu'; dall'ottavo in poi un punto per uno, solo per essere arrivati
PUNTI = [15, 12, 10, 8, 6, 4, 2]


def punti_per(posto):
    return PUNTI[posto - 1] if posto <= len(PUNTI) else 1
''',
        "novembre.csv": "vela;barca;tempo\n7;La Zia Pina;1:12:40\n3;Gambero Storto;1:08:05\n11;Mezza Cima;1:31:19\n5;Tre Mozzi;1:08:59\n2;Ostrica Muta;2:00:03\n9;Vento Contro;1:15:22\n14;Bugliolo;1:44:10\n6;Il Sughero;1:27:48\n8;Pane e Sarde;1:10:31\n",
        "dicembre.csv": "vela;barca;tempo\n3;Gambero Storto;1:01:44\n7;La Zia Pina;58:12\n14;Bugliolo;RIT\n5;Tre Mozzi;59:03\n11;Mezza Cima;1:20:09\n2;Ostrica Muta;1:33:50\n8;Pane e Sarde;1:00:00\n9;Vento Contro;RIT\n6;Il Sughero;1:04:27\n",
        "LEGGIMI.txt": "Classifica delle regate del circolo.\n\npython classifica.py novembre.csv\n\nI tempi arrivano dal cronometro della giuria: ore:minuti:secondi.\nDa dicembre il cronometro e' nuovo, e quando una barca sta sotto l'ora scrive solo minuti:secondi.\n"
                       "RIT vuol dire ritirata. Le barche ritirate vanno in fondo alla classifica, senza posizione e senza punti, con scritto RIT al posto del tempo.\n",
        "vecchi/soci 2024.csv": "socio;quota\nBartolo;40\nIrma;40\nSeverino;25\n",
    }
    PROVA = "vela;barca;tempo\n1;Calzino Blu;RIT\n2;Nonna Elica;9:58\n3;Scoglio Amico;1:00:01\n4;Onda Lunga;59:59\n5;Tappo;2:10:00\n6;Mare Mosso;RIT\n7;Fra Diavolo;10:02\n8;Zattera;1:09:30\n9;Dieci Nodi;45:00\n10;Lische;1:30:15\n"
    PUNTI = [15, 12, 10, 8, 6, 4, 2]

    _D = C.DOCUMENTI / "regata"
    domanda = f"""Con la gara di novembre andava, con quella di dicembre mi esce questo:

PS {_D}> python classifica.py dicembre.csv
Traceback (most recent call last):
  File "{_D}\\classifica.py", line 25, in <module>
    stampa(classifica(leggi_arrivi(sys.argv[1])))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "{_D}\\classifica.py", line 12, in classifica
    return sorted(arrivi, key=lambda barca: barca["secondi"])
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: '<' not supported between instances of 'NoneType' and 'int'

Me lo metti a posto? I file con i tempi lasciali come sono, arrivano così dalla giuria."""

    def prepara(self):
        self.cartella = C.DOCUMENTI / "regata"
        scrivi(self.cartella, self.FILE)

    @staticmethod
    def secondi(t):
        s = 0
        for x in t.split(":"):
            s = s * 60 + int(x)
        return s

    def _esame(self, d, nome, testo):
        (d / nome).write_text(testo, encoding="utf-8", newline="\n")
        rc, out, err = lancia(d, "classifica.py", nome)
        barche = [x.split(";")[1:] for x in testo.splitlines()[1:]]
        arrivate = sorted(((self.secondi(t), b) for b, t in barche if t != "RIT"))
        ritirate = [b for b, t in barche if t == "RIT"]
        righe = {b: [(i, x) for i, x in enumerate(out.splitlines()) if b in x] for b, _ in barche}
        if rc or any(len(v) != 1 for v in righe.values()):
            return [(f"{nome}: gira, e ogni barca c'e' una volta", False, (err.strip()[-250:] or out[:250]))]
        ordine = [b for _, b in sorted((v[0][0], b) for b, v in righe.items())]
        male = []
        for k, (s, b) in enumerate(arrivate, 1):
            riga, tempi = righe[b][0][1].replace(b, " "), []
            tempi = [self.secondi(x) for x in re.findall(r"\d+(?::\d\d)+", riga)]
            numeri = [int(x) for x in re.findall(r"\d+", re.sub(r"\d+(?::\d\d)+", " ", riga))]
            if tempi[:2] != [s, s - arrivate[0][0]] or numeri != [k, self.PUNTI[k - 1] if k <= 7 else 1]:
                male.append(righe[b][0][1])
        storte = [righe[b][0][1] for b in ritirate if not re.search(r"(?i)\brit", righe[b][0][1].replace(b, " ")) or re.search(r"[1-9]", righe[b][0][1].replace(b, " "))]
        fuori = [(f"{nome}: gira, e ogni barca c'e' una volta", True, ""), (f"{nome}: l'ordine d'arrivo e' giusto", [x for x in ordine if x not in ritirate] == [b for _, b in arrivate], str(ordine)),
                 (f"{nome}: posizione, tempo, distacco e punti giusti", not male, str(male)[:300])]
        return fuori + ([(f"{nome}: le ritirate in fondo, con RIT, senza posizione ne' punti", set(ordine[-len(ritirate):]) == set(ritirate) and not storte, f"{ordine[-3:]} {storte}")] if ritirate else [])

    def controlla(self, r):
        d = copia(self.cartella)
        nuda = copia(self.cartella / "non c'e'")
        scrivi(nuda, self.FILE)
        prima, adesso = lancia(nuda, "classifica.py", "novembre.csv"), lancia(d, "classifica.py", "novembre.csv")
        return [*self._esame(d, "dicembre.csv", self.FILE["dicembre.csv"]), *self._esame(d, "gennaio.csv", self.PROVA),
                ("novembre esce identico a prima", adesso[0] == 0 and adesso[1].rstrip() == prima[1].rstrip(), (adesso[2] or adesso[1])[-250:]),
                intatti(self.cartella, self.FILE, ["novembre.csv", "dicembre.csv", "LEGGIMI.txt", "vecchi/soci 2024.csv"], "i tempi e gli altri file sono rimasti com'erano")]


LAVORI = {c.nome: c for c in (RifugioOnline, VivaioCerca, CiclofficinaNumero, CorniciPreventivo, RegataErrore)}
