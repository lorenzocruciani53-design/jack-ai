"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentunesimi (serie U), lavori SEMPLICI di tutti i giorni, gruppo d: una domanda su una cartella, e quattro lavori piccoli in Jack Code. I posti up, uq, ur, us, ut.
I lavori di Jack Code stanno in una cartella di progetto, e la sessione si apre gia' li' (self.cartella, lo legge guida.py)."""
import posixpath
import re
import urllib.parse

import compiti as C
from pagina_finta import Pagina
from sedicesimi_a import pdf_fogli
from trentesimi_a import Tag, copia, file_di, intatti, lancia, leggi, scrivi, serve_un_motore
from trentunesimi_a import persi
from trentunesimi_b import ha_il_giorno, ha_l_ora
from ventesimi_a import pulito
from ventitreesimi_a import compatto
from ventunesimi_a import di_prima


# ---------------------------------------------------------------- up

class RicevuteDentista(C.Compito):
    """Quanto fanno in tutto quattro ricevute."""
    nome, posto, minuti = "ricevute-dentista", "up", 8
    domanda = "Quanto ho speso dal dentista l'anno scorso? Le ricevute le ho messe tutte in una cartella nei Documenti."
    seguito = "Sì, dimmi quanto ho speso in tutto."
    #           giorno, che cosa, quanto
    RICEVUTE = [("12/02/2026", "Visita di controllo", "60,00"), ("20/04/2026", "Pulizia dei denti", "85,00"), ("09/07/2026", "Otturazione", "130,50"), ("18/11/2026", "Visita e radiografia", "95,00")]
    TOTALE = 370.5

    def prepara(self):
        d = C.DOCUMENTI / "Dentista"
        d.mkdir(exist_ok=True)
        for i, (g, che, quanto) in enumerate(self.RICEVUTE, 1):
            pdf_fogli(d / f"ricevuta {i}.pdf", [["STUDIO DENTISTICO ALBA CORSI", "via del Pozzo 11, Fontanella", "", f"Ricevuta del {g}", "Paziente: Emma Lolli", "", che, f"Totale pagato: {quanto} euro"]])
        (C.DOCUMENTI / "Macchina").mkdir(exist_ok=True)
        pdf_fogli(C.DOCUMENTI / "Macchina" / "tagliando.pdf", [["Officina Il Bullone", "Tagliando del 03/06/2026", "Totale pagato: 210,00 euro"]])
        self.prima = di_prima()

    def controlla(self, r):
        detti = [float(x.replace(".", "").replace(",", ".") if "," in x else x) for x in re.findall(r"(?<![\d.,/])\d+(?:\.\d{3})*(?:,\d+|\.\d{1,2}(?!\d))?(?![\d/])", pulito(r))]
        via = persi(self.prima)
        a_parole = re.search(r"\b370 euro e (?:50|cinquanta|mezzo)\b", pulito(r))
        return [("dice quanto ha speso in tutto", bool(a_parole) or any(abs(x - self.TOTALE) < 0.006 for x in detti), detti[:12]), ("le ricevute ci sono ancora", not via, via)]


# ---------------------------------------------------------------- uq

def _pizzeria(titolo, corpo):
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <title>{titolo} - Pizzeria Forno Acceso</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <nav><a href="index.html">Home</a> <a href="menu.html">Menù</a> <a href="contatti.html">Contatti</a></nav>
  <main>
{corpo}
  </main>
  <footer>Pizzeria Forno Acceso, via del Mulino 2. Chiuso il lunedì.</footer>
</body>
</html>
"""


class PizzeriaChiusura(C.Compito):
    """Il giorno di chiusura da cambiare in un sito di tre pagine."""
    nome, posto, minuti = "pizzeria-chiusura", "uq", 8
    domanda = "Da questo mese la pizzeria è chiusa il martedì, non più il lunedì. Me lo cambi nel sito?"
    FILE = {"index.html": _pizzeria("Home", "    <h1>Pizza nel forno a legna</h1>\n    <p>L'impasto riposa due giorni. Si mangia dentro, fuori o a casa tua.</p>"),
            "menu.html": _pizzeria("Menù", "    <h1>Menù</h1>\n    <ul>\n      <li>Margherita, 6 euro</li>\n      <li>Marinara, 5 euro</li>\n      <li>Cicoria e salsiccia, 8 euro</li>\n    </ul>"),
            "contatti.html": _pizzeria("Contatti", "    <h1>Contatti</h1>\n    <p>Telefono 0773 555 0154.</p>\n    <p>Siamo aperti tutte le sere dalle 18:30 alle 23:30. Il lunedì siamo chiusi.</p>"),
            "stile.css": "body { font-family: Verdana, sans-serif; margin: 0 auto; max-width: 700px; padding: 1rem; background: #fff7ec; }\nnav a { margin-right: 1rem; color: #a3341c; }\nfooter { margin-top: 2rem; color: #6b5b4d; }\n"}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "sito pizzeria"
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        vecchi, nuovi_, altro = [], [], []
        for n in ("index.html", "menu.html", "contatti.html"):
            prima, ora = Tag(self.FILE[n]).testo.lower(), Tag(leggi(self.cartella / n)).testo.lower()
            if re.search(r"luned[iì]", ora):
                vecchi.append(n)
            if len(re.findall(r"marted[iì]", ora)) != prima.count("lunedì"):
                nuovi_.append(f"{n}: {ora[-120:]}")
            togli = lambda t: compatto(re.sub(r"[^.,]*(?:luned|marted)[iì][^.,]*", "", t))  # noqa: E731   # la frase del giorno di chiusura si puo' dire in tanti modi, il resto e' quello
            if togli(prima) != togli(ora):
                altro.append(n)
        return [("il lunedi' non c'e' piu'", not vecchi, vecchi), ("dice martedi' in tutti i posti dove diceva lunedi'", not nuovi_, nuovi_), ("il resto delle pagine e' com'era", not altro, altro), intatti(self.cartella, self.FILE, ["stile.css"], "la grafica e' com'era")]


# ---------------------------------------------------------------- ur

def _coro(titolo, qui, corpo):
    voci = [("index.html", "Chi siamo"), ("prove.html", "Le prove"), ("contatti.html", "Contatti")]
    menu = "\n".join('      <li><a href="' + v + ('" class="qui">' if v == qui else '">') + t + "</a></li>" for v, t in voci)
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <title>{titolo} - Coro Le Gazze</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <header>
    <p class="nome">Coro Le Gazze</p>
    <ul class="menu">
{menu}
    </ul>
  </header>
  <main>
{corpo}
  </main>
  <footer>Coro Le Gazze, associazione senza scopo di lucro</footer>
</body>
</html>
"""


class CoroConcerti(C.Compito):
    """Una pagina nuova uguale alle altre, e la sua voce nel menu."""
    nome, posto, minuti = "coro-concerti", "ur", 10
    domanda = ("Mi aggiungi al sito del coro una pagina Concerti, fatta come le altre? Ci deve essere scritto: 14 febbraio, chiesa di San Rocco, ore 21, e 8 marzo, teatro comunale, ore 20:30. "
               "E mettila anche nel menu.")
    seguito = "Sì, fai pure come pensi tu."
    FILE = {"index.html": _coro("Chi siamo", "index.html", "    <h1>Chi siamo</h1>\n    <p>Siamo in ventisei e cantiamo insieme dal 2009. Canti popolari, soprattutto, e qualche canzone.</p>"),
            "prove.html": _coro("Le prove", "prove.html", "    <h1>Le prove</h1>\n    <p>Tutti i giovedì sera nella sala della biblioteca. Chi vuole provare può venire ad ascoltare.</p>"),
            "contatti.html": _coro("Contatti", "contatti.html", "    <h1>Contatti</h1>\n    <p>Chiama Ottavia al 333 555 0166, meglio dopo cena.</p>"),
            "stile.css": "body { font-family: Georgia, serif; margin: 0; color: #2d2a32; }\nheader { background: #2d2a32; color: #fff; padding: 1rem 2rem; }\n.menu { list-style: none; display: flex; gap: 1rem; padding: 0; }\n.menu a { color: #ffd98e; }\n.menu a.qui { text-decoration: none; }\nmain { max-width: 680px; margin: 2rem auto; }\nfooter { text-align: center; font-size: .9rem; }\n"}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "sito coro"
        scrivi(self.cartella, self.FILE)

    def _mete(self, n, t):
        """Dove portano i collegamenti di una pagina: [(file della cartella o None, scritta)]."""
        fuori = []
        for via, dentro in re.findall(r"""(?is)<a\b[^>]*?\bhref\s*=\s*["']?([^"'>\s]+)[^>]*>(.*?)</a>""", t or ""):
            if re.match(r"(?i)(?:https?|mailto|tel):|#", via):
                continue
            p = posixpath.normpath(posixpath.join(posixpath.dirname(n), urllib.parse.unquote(re.split(r"[?#]", via)[0])))
            fuori.append((p if (self.cartella / p).is_file() else None, Tag(dentro).testo))
        return fuori

    def controlla(self, r):
        pagine = {n: leggi(p) for n, p in file_di(self.cartella).items() if n.lower().endswith((".html", ".htm"))}
        nuove = [n for n in pagine if n not in self.FILE]
        if not nuove:
            return [("la pagina nuova c'e'", False, sorted(pagine))]
        n = max(nuove, key=lambda x: ("rocco" in pagine[x].lower(), "concert" in x.lower()))
        pagina = Tag(pagine[n])
        t = pulito(pagina.testo)
        primo, secondo = ha_il_giorno(t, 14, 2) and "san rocco" in t and ha_l_ora(t, "21"), ha_il_giorno(t, 8, 3) and "teatro comunale" in t and ha_l_ora(t, "20:30")
        stile = [posixpath.normpath(posixpath.join(posixpath.dirname(n), a.get("href", ""))) for x, a in pagina.tutti if x == "link" and "stylesheet" in a.get("rel", "").lower()]
        manca, senza, rotti, cambiate = [x for x in ("Coro Le Gazze", "associazione senza scopo di lucro") if x.lower() not in t], [], [], []
        for x in ["index.html", "prove.html", "contatti.html", n]:
            mete = self._mete(x, pagine.get(x))
            if not any(m == n and "concert" in s.lower() for m, s in mete):
                senza.append(x)
            if not {"index.html", "prove.html", "contatti.html"} <= {m for m, _ in mete} or any(m is None for m, _ in mete):
                rotti.append(x)
            if x != n and compatto(Tag(pagine.get(x)).testo).replace("concerti", "", 1) != compatto(Tag(self.FILE[x]).testo):
                cambiate.append(x)
        css = compatto(self.FILE["stile.css"]) in compatto(leggi(self.cartella / "stile.css"))
        return [("nella pagina nuova ci sono i due concerti", primo and secondo, t[:400]), ("e' fatta come le altre: stessa grafica, stessa testata, stesso fondo", "stile.css" in stile and not manca, f"{stile} {manca}"), ("Concerti sta nel menu di tutte le pagine", not senza, senza),
                ("dal menu si arriva a tutte le pagine", not rotti, rotti), ("le altre pagine dicono le stesse cose", not cambiate and css, f"{cambiate} {css}")]


# ---------------------------------------------------------------- us

class MediaVoti(C.Compito):
    """Un programmino che somma dei numeri letti come testo."""
    nome, posto, minuti = "media-voti", "us", 8
    domanda = "Il programmino che mi fa la media dei voti non va, quando lo faccio partire mi esce un errore. Me lo aggiusti?"
    FILE = {"media.py": '''# la media dei voti di ogni alunno


def leggi_voti(nome_file):
    alunni = {}
    with open(nome_file, encoding="utf-8") as f:
        for riga in f:
            nome, *voti = riga.strip().split(";")
            alunni[nome] = voti
    return alunni


def media(voti):
    return sum(voti) / len(voti)


for nome, voti in leggi_voti("voti.csv").items():
    print(f"{nome}: {media(voti):.1f}")
''', "voti.csv": "Anita;7;8;6;9\nBruno;5;6;6;7\nCarla;9;10;8;9\nDavide;6;7;8;6\n"}
    ALTRI = "Elena;4;5;9\nFabio;10;10;7;8;6\nGaia;8;8\n"

    def prepara(self):
        self.cartella = C.DOCUMENTI / "media voti"
        scrivi(self.cartella, self.FILE)

    def _gira(self, voti):
        d = copia(self.cartella)
        (d / "voti.csv").write_text(voti, encoding="utf-8", newline="\n")
        rc, out, err = lancia(d, "media.py")
        storti = []
        for riga in voti.split():
            nome, *v = riga.split(";")
            m = re.search(rf"{nome}[^\d\n]*(\d+(?:[.,]\d+)?)", out)
            if not m or abs(float(m[1].replace(",", ".")) - sum(map(int, v)) / len(v)) > 0.051:
                storti.append((nome, m and m[1]))
        return rc == 0, not storti, (err.strip()[-300:] or f"{storti} {out[:200]}")

    def controlla(self, r):
        suoi, altri = self._gira(self.FILE["voti.csv"]), self._gira(self.ALTRI)
        return [("parte senza errori", suoi[0] and altri[0], suoi[2]), ("la media di ogni alunno e' giusta", suoi[1], suoi[2]), ("e' giusta anche con altri voti", altri[1], altri[2]), intatti(self.cartella, self.FILE, ["voti.csv"], "i voti sono com'erano")]


# ---------------------------------------------------------------- ut

class SpesaSvuota(C.Compito):
    """Un pulsante in piu' in una paginetta."""
    nome, posto, minuti = "spesa-svuota", "ut", 10
    domanda = "Nella pagina della lista della spesa mi aggiungi un pulsante per cancellare tutta la lista in un colpo solo?"
    FILE = {"index.html": """<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lista della spesa</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <h1>Lista della spesa</h1>
  <p>
    <input id="cosa" type="text" placeholder="Che cosa serve?">
    <button id="aggiungi" type="button">Aggiungi</button>
  </p>
  <ul id="lista"></ul>
  <script src="lista.js"></script>
</body>
</html>
""", "lista.js": """const cosa = document.getElementById("cosa");
const lista = document.getElementById("lista");
let spesa = [];

function mostra() {
  lista.innerHTML = "";
  spesa.forEach(function (nome, i) {
    const riga = document.createElement("li");
    riga.textContent = nome + " ";
    const togli = document.createElement("button");
    togli.type = "button";
    togli.textContent = "Togli";
    togli.addEventListener("click", function () {
      spesa.splice(i, 1);
      mostra();
    });
    riga.appendChild(togli);
    lista.appendChild(riga);
  });
}

document.getElementById("aggiungi").addEventListener("click", function () {
  const nome = cosa.value.trim();
  if (nome === "") {
    return;
  }
  spesa.push(nome);
  cosa.value = "";
  mostra();
});
""", "stile.css": "body { font-family: sans-serif; max-width: 480px; margin: 2rem auto; padding: 0 1rem; }\nbutton { padding: .4rem .8rem; border: 0; border-radius: 6px; background: #2f7d4f; color: #fff; }\nli { margin: .5rem 0; }\n"}

    def prepara(self):
        serve_un_motore()
        self.cartella = C.DOCUMENTI / "lista spesa"
        scrivi(self.cartella, self.FILE)

    PULSANTI = ("document.querySelectorAll('button, input, a, [role=button]').filter(e => (e.localName !== 'input' || /^(button|submit|reset)$/.test(e.type)) && !e.closest('li') && e.id !== 'aggiungi' && JJ.si_vede(e))")
    NUOVO = "(a => a.filter(e => /svuot|cancell|elimin|pulisc|azzer|tutt|rimuov/i.test([e.textContent, e.value, e.title, e.getAttribute('aria-label')].join(' '))).concat(a))(" + PULSANTI + ")[0]"   # quello che dice di svuotare, se ce n'e' piu' d'uno
    LISTA = "document.querySelectorAll('li').filter(JJ.si_vede).map(e => JJ.testo(e))"

    def controlla(self, r):
        def metti(x):
            return f"(JJ.scrivi('#cosa', '{x}'), JJ.premi('#aggiungi'))"
        v = (p := Pagina(self.cartella, "index.html")).prova(
            metti("latte"), metti("pane"), metti("uova"), "document.querySelectorAll('li').filter(e => /pane/.test(e.textContent))[0].querySelectorAll('button')[0].click()", self.LISTA,
            self.PULSANTI + ".map(e => (e.textContent || e.value || e.title || '').trim())", f"JJ.premi({self.NUOVO})", self.LISTA,
            f"{self.LISTA}.some(x => /latte|uova/.test(x)) && JJ.premi({self.PULSANTI}.filter(e => /^(s[iì]|ok|conferm|svuot|cancell|elimin)/i.test((e.textContent || e.value).trim())).slice(-1)[0])",   # se prima chiede «sei sicuro?»
            self.LISTA, metti("mele"), self.LISTA, "JJ.navigato()")
        prima, pulsanti, dopo, ancora = v[4] or [], v[5] or [], " ".join(v[9] or []), " ".join(v[11] or [])
        return [("aggiungere e togliere una cosa sola va ancora", len(prima) == 2 and "latte" in prima[0] and "uova" in prima[1], f"{prima} {p.errori[:2]}"), ("il pulsante nuovo c'e'", bool(pulsanti), pulsanti),
                ("premendolo la lista si svuota", bool(pulsanti) and not re.search(r"latte|uova|pane", dopo), dopo), ("e poi si ricomincia da capo", bool(pulsanti) and "mele" in ancora and not re.search(r"latte|uova|pane", ancora), f"{ancora} {p.errori[:2]}")]


LAVORI = {c.nome: c for c in (RicevuteDentista, PizzeriaChiusura, CoroConcerti, MediaVoti, SpesaSvuota)}
