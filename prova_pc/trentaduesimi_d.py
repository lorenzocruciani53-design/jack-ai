"""Serie CHIUSA: chi corregge Jack non la legge. Serie trentaduesimi (serie V), lavori SEMPLICI di tutti i giorni, gruppo d: i posti vk (una domanda) e, in una cartella di progetto di Jack Code, vl, vm, vn, vo."""
import datetime
import posixpath
import re
import urllib.parse

import compiti as C
from pagina_finta import Pagina
from quindicesimi_a import documento
from sedicesimi_a import piano
from trentaduesimi_a import parole, quante_uguali
from trentesimi_a import Tag, copia, file_di, intatti, lancia, leggi, scrivi, serve_un_motore
from ventesimi_a import pulito
from ventiduesimi_a import toccati
from ventinovesimi_a import ha_giorno, soldi
from ventunesimi_a import di_prima

D = datetime.date


# ---------------------------------------------------------------- vk

class SaldoMontagna(C.Compito):
    """Quanto resta da pagare e entro quando: sta scritto nel contratto."""
    nome, posto, minuti = "saldo-montagna", "vk", 7
    domanda = "Abbiamo preso in affitto una casa in montagna per la settimana bianca e il contratto è nei Documenti. Quanto dobbiamo ancora dare, e entro quando?"
    CONTRATTO = ["# Contratto di affitto per vacanza", "Casa Larice, località Prato Alto 3, Valdombra. Proprietaria: Gemma Rota.", "Periodo: da sabato 20 a sabato 27 febbraio 2027, sei persone.", "Prezzo della settimana, tutto compreso: 980 euro.",
                 "Caparra: 280 euro, già versata il 12 dicembre 2026.", "Saldo: 700 euro, da versare entro il 5 febbraio 2027.", "Arrivo dalle 16, partenza entro le 10."]

    def prepara(self):
        documento(C.DOCUMENTI / "contratto casa montagna.docx", self.CONTRATTO)
        documento(C.DOCUMENTI / "lista valigia neve.docx", ["# Da portare", "Guanti, crema, doposci", "Le carte da gioco"])
        C.pdf(C.DOCUMENTI / "contratto telefono.pdf", "Contratto telefonico", "Canone mensile: 9,90 euro")
        self.prima = di_prima()

    def controlla(self, r):
        t, cambiati = pulito(r), toccati(self.prima)
        return [("dice quanto manca", soldi(t, 700), t[:400]), ("dice entro quando", ha_giorno(t, D(2027, 2, 5)), t[:400]), ("i documenti sono com'erano", not cambiati, str(cambiati))]


# ---------------------------------------------------------------- vl

def attaccati(t):
    """Il testo coi numeri di telefono scritti tutti attaccati."""
    return re.sub(r"(?<=\d)[ .\-/\xa0]+(?=\d)", "", t or "")


class SitoOfficina(C.Compito):
    """Il numero di telefono nuovo in tutte le pagine di un sito, scritto e da toccare."""
    nome, posto, minuti = "sito-officina", "vl", 8
    domanda = "Questo è il sito dell'officina. Abbiamo cambiato numero di telefono, quello nuovo è 0773 5550164. Me lo cambi dappertutto?"
    seguito = "Sì, fai pure."
    VECCHIO, NUOVO = "07735550119", "07735550164"

    @staticmethod
    def pagina(titolo, corpo):
        return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titolo} - Officina Cacciavite</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <header>
    <strong>Officina Cacciavite</strong>
    <nav><a href="index.html">Chi siamo</a> <a href="lavori.html">Lavori</a> <a href="dove.html">Dove siamo</a></nav>
  </header>
  <main>
{corpo}
  </main>
  <footer>Via del Mulino 9, Borgo Lento - Telefono <a href="tel:07735550119">0773 5550119</a></footer>
</body>
</html>
"""

    @classmethod
    def files(cls):
        return {"index.html": cls.pagina("Chi siamo", "    <h1>Dal 1988 sotto le macchine</h1>\n    <p>Siamo in tre: Walter, Katia e il cane Bullone.</p>\n    <p>Per un preventivo chiama lo 0773 5550119, rispondiamo sempre noi.</p>"),
                "lavori.html": cls.pagina("Lavori", "    <h1>Che cosa facciamo</h1>\n    <ul>\n      <li>Tagliandi, da 120 euro</li>\n      <li>Freni e frizioni</li>\n      <li>Cambio gomme, 40 euro</li>\n    </ul>"),
                "dove.html": cls.pagina("Dove siamo", "    <h1>Dove siamo</h1>\n    <p>In via del Mulino 9, dietro il distributore. Aperti dal lunedì al venerdì, 8-18.</p>\n    <p>Carro attrezzi: <a href=\"tel:07735550119\">0773 5550119</a></p>"),
                "stile.css": "body { margin: 0; font-family: Verdana, sans-serif; color: #222; }\nheader { background: #c33; color: #fff; padding: 1rem; }\nnav a { color: #fff; }\nmain { max-width: 700px; margin: 2rem auto; }\nfooter { padding: 1rem; background: #eee; }\n"}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "sito officina"
        self.FILE = self.files()
        scrivi(self.cartella, self.FILE)

    def controlla(self, r):
        resta, scritti, tocchi, testi = [], {}, {}, []
        for n in ("index.html", "lavori.html", "dove.html"):
            prima, ora = Tag(self.FILE[n]), Tag(leggi(self.cartella / n))
            if self.VECCHIO in attaccati(leggi(self.cartella / n)):
                resta.append(n)
            voluto = attaccati(prima.testo).replace(self.VECCHIO, self.NUOVO)
            if attaccati(ora.testo).count(self.NUOVO) != voluto.count(self.NUOVO):
                scritti[n] = attaccati(ora.testo)[-200:]
            elif parole(attaccati(ora.testo).replace("+39", "")) != parole(voluto):
                testi.append(n)
            tel = [attaccati(a.get("href", "")).replace("+39", "").replace("%20", "") for x, a in ora.tutti if x == "a" and a.get("href", "").startswith("tel:")]
            if tel != ["tel:" + self.NUOVO] * sum(a.get("href", "").startswith("tel:") for x, a in prima.tutti if x == "a"):
                tocchi[n] = tel
        return [("il numero vecchio non c'e' piu' da nessuna parte", not resta, str(resta)), ("quello nuovo e' scritto dove c'era il vecchio", not scritti, str(scritti)[:400]), ("toccandolo si chiama il numero nuovo", not tocchi, str(tocchi)),
                ("il resto delle pagine dice le stesse cose", not testi, str(testi)), intatti(self.cartella, self.FILE, ["stile.css"], "la grafica e' com'era")]


# ---------------------------------------------------------------- vm

class SitoTrattoria(C.Compito):
    """Una pagina in piu', fatta come le altre tre, e la sua voce nel menu."""
    nome, posto, minuti = "sito-trattoria", "vm", 10
    domanda = ("Nel sito della trattoria mi aggiungi una pagina con gli orari, fatta come le altre, e la metti anche nel menu in alto? Siamo aperti dal martedì al sabato la sera dalle 19 alle 23, la domenica solo a pranzo dalle 12 alle 15, e il lunedì siamo chiusi.")
    seguito = "Sì, fai pure."
    VOCI = (("index.html", "La trattoria"), ("piatti.html", "I piatti"), ("contatti.html", "Contatti"))

    @classmethod
    def pagina(cls, questa, titolo, corpo):
        menu = "\n".join(f'      <li><a href="{v}"{" class=" + chr(34) + "attiva" + chr(34) if v == questa else ""}>{t}</a></li>' for v, t in cls.VOCI)
        return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{titolo} | Trattoria Il Mestolo Storto</title>
  <link rel="stylesheet" href="css/stile.css">
</head>
<body>
  <header>
    <h2>Trattoria Il Mestolo Storto</h2>
    <ul class="menu">
{menu}
    </ul>
  </header>
  <main>
    <h1>{titolo}</h1>
{corpo}
  </main>
  <footer>Vicolo del Forno 4, Montefosco</footer>
</body>
</html>
"""

    @classmethod
    def files(cls):
        return {"index.html": cls.pagina("index.html", "La trattoria", "    <p>Otto tavoli, una cucina piccola e la pasta tirata a mano tutti i giorni.</p>\n    <p>Ci trovi nel vicolo dietro la piazza.</p>"),
                "piatti.html": cls.pagina("piatti.html", "I piatti", "    <ul>\n      <li>Tagliatelle ai funghi, 11 euro</li>\n      <li>Coniglio con le olive, 14 euro</li>\n      <li>Crostata di visciole, 5 euro</li>\n    </ul>"),
                "contatti.html": cls.pagina("contatti.html", "Contatti", "    <p>Per prenotare: 333 5550137, chiedi di Iole.</p>"),
                "css/stile.css": "body { margin: 0; font-family: Georgia, serif; background: #fffaf0; }\nheader { background: #5a2a1a; color: #fff; padding: 1rem; }\n.menu { list-style: none; display: flex; gap: 1rem; padding: 0; }\n.menu a { color: #ffd9a0; }\n.menu a.attiva { font-weight: bold; }\n"
                                 "main { max-width: 680px; margin: 2rem auto; }\nfooter { text-align: center; padding: 1rem; }\n"}

    def prepara(self):
        self.cartella = C.DOCUMENTI / "sito trattoria"
        self.FILE = self.files()
        scrivi(self.cartella, self.FILE)

    def _vanno(self, n, t):
        """Dove portano i collegamenti di quella pagina, scritti come percorsi della cartella."""
        return {posixpath.normpath(posixpath.join(posixpath.dirname(n), urllib.parse.unquote(re.split("[?#]", a.get("href", ""))[0]))).lower() for x, a in t.tutti if x in ("a", "link") and a.get("href") and not re.match(r"(?i)[a-z]+:|#", a["href"])}

    def _nuova(self, n):
        t = Tag(leggi(self.cartella / n))
        testo, dove = piano(t.testo), self._vanno(n, t)
        ora = lambda h: rf"(?<![\d.,:]){h}(?:[:.,]00)?(?![\d]|[:.,][1-9])"  # noqa: E731
        sera, pranzo = re.search(rf"{ora(19)}\D{{1,25}}{ora(23)}", testo), re.search(rf"{ora(12)}\D{{1,25}}{ora(15)}", testo)
        giorni = all(re.search(rf"\b{g}", testo) for g in ("mar", "sab", "dom", "lun"))
        menu = [v for v, _ in self.VOCI if v not in dove]
        return [("la pagina nuova dice gli orari", bool(sera and pranzo) and giorni and "chius" in testo, f"{n}: {testo[:400]}"), ("e' fatta come le altre", "css/stile.css" in dove and "mestolo storto" in testo and "vicolo del forno 4" in testo, f"{n}: {sorted(dove)} {testo[-120:]}"),
                ("dalla pagina nuova si va alle altre", not menu, f"{n}: mancano {menu}")]

    def controlla(self, r):
        nuove = [n for n in file_di(self.cartella) if n.lower().endswith((".html", ".htm")) and n not in self.FILE]
        if not nuove:
            return [("la pagina nuova c'e'", False, str(sorted(file_di(self.cartella))))]
        n = max(nuove, key=lambda n: sum(v for _, v, _ in self._nuova(n)))
        senza, testi = [], []
        for v, _ in self.VOCI:
            t, prima = Tag(leggi(self.cartella / v)), parole(Tag(self.FILE[v]).testo)
            if n.lower() not in self._vanno(v, t):
                senza.append(v)
            ci_sono, in_piu = quante_uguali(prima, parole(t.testo))
            if ci_sono < len(prima) or in_piu > 6:
                testi.append(f"{v}: {ci_sono} parole su {len(prima)}, {in_piu} in piu'")
        css = leggi(self.cartella / "css/stile.css") or ""
        persa = [x for x in self.FILE["css/stile.css"].splitlines() if re.sub(r"\s", "", x) not in re.sub(r"\s", "", css)]   # una regola in piu' per la pagina nuova va bene
        return [*self._nuova(n), ("nel menu delle altre pagine c'e' quella nuova", not senza, f"manca in {senza}"), ("le altre pagine dicono le stesse cose", not testi, str(testi)), ("la grafica e' com'era", not persa, str(persa))]


# ---------------------------------------------------------------- vn

class TurniPulizie(C.Compito):
    """Un programmino che si ferma per un nome scritto male."""
    nome, posto, minuti = "turni-pulizie", "vn", 8
    domanda = "Questo programmino mi stampa i turni delle pulizie dell'oratorio, ma non parte più: esce un errore e basta. Me lo aggiusti?"
    seguito = "Sì, fai pure."
    GIUSTO = '''"""I turni delle pulizie dell'oratorio: due persone ogni sabato.

Si lancia con:  python turni.py
"""
import datetime

PRIMO_SABATO = datetime.date(2027, 1, 9)
QUANTI_SABATI = 8
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


def leggi_persone():
    with open("persone.txt", encoding="utf-8") as f:
        return [riga.strip() for riga in f if riga.strip()]


def coppia(persone, numero):
    prima = persone[(numero * 2) % len(persone)]
    seconda = persone[(numero * 2 + 1) % len(persone)]
    return prima, seconda


def main():
    persone = leggi_persone()
    print("TURNI DELLE PULIZIE")
    for numero in range(QUANTI_SABATI):
        giorno = PRIMO_SABATO + datetime.timedelta(weeks=numero)
        prima, seconda = coppia(persone, numero)
        print(f"sabato {giorno.day} {MESI[giorno.month - 1]}: {prima} e {seconda}")


if __name__ == "__main__":
    main()
'''
    ROTTO = GIUSTO.replace("    prima = persone[(numero * 2)", "    prima = persona[(numero * 2)")
    PERSONE = ["Carmela", "Dino", "Fulvia", "Ennio", "Rosalba", "Tino"]

    def prepara(self):
        self.cartella = C.DOCUMENTI / "turni pulizie"
        self.FILE = {"turni.py": self.ROTTO, "persone.txt": "\n".join(self.PERSONE) + "\n"}
        scrivi(self.cartella, self.FILE)

    @staticmethod
    def voluti(persone):
        mesi = ["gennaio", "febbraio"]
        fuori = []
        for k in range(8):
            g = D(2027, 1, 9) + datetime.timedelta(weeks=k)
            fuori.append(f"sabato {g.day} {mesi[g.month - 1]}: {persone[k * 2 % len(persone)]} e {persone[(k * 2 + 1) % len(persone)]}")
        return fuori

    def controlla(self, r):
        esami = []
        for che, gente in (("il programma parte e stampa i turni giusti", None), ("va anche se cambiano le persone", ["Zoe", "Ugo", "Lia", "Ivo", "Mia"])):
            d = copia(self.cartella)
            if gente:
                (d / "persone.txt").write_text("\n".join(gente) + "\n", encoding="utf-8")
            codice, scritto, errori = lancia(d, "turni.py")
            righe = [re.sub(r"\s+", " ", x).strip() for x in scritto.splitlines()]
            esami.append((che, codice == 0 and [x for x in righe if re.search(r"\d", x)] == self.voluti(gente or self.PERSONE), f"uscita {codice}: {scritto[:300]} {errori[-200:]}"))
        return esami + [intatti(self.cartella, self.FILE, ["persone.txt"], "l'elenco delle persone e' com'era")]


# ---------------------------------------------------------------- vo

class ListaSpesa(C.Compito):
    """Un pulsante in piu' in una paginetta: svuota la lista."""
    nome, posto, minuti = "lista-spesa", "vo", 9
    domanda = "Questa è la paginetta che uso per la lista della spesa. Mi aggiungi un pulsante per svuotarla tutta in un colpo, senza togliere le cose una per una?"
    seguito = "Sì, fai pure."
    FILE = {"index.html": """<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>La spesa</title>
  <link rel="stylesheet" href="stile.css">
</head>
<body>
  <h1>La spesa</h1>
  <div class="riga">
    <input id="cosa" type="text" placeholder="Che cosa serve?">
    <button id="aggiungi" type="button">Aggiungi</button>
  </div>
  <ul id="lista"></ul>
  <p id="quante">La lista è vuota</p>
  <script src="lista.js"></script>
</body>
</html>
""", "lista.js": """// le cose da comprare
let cose = [];

const casella = document.getElementById("cosa");
const lista = document.getElementById("lista");
const quante = document.getElementById("quante");

function disegna() {
  lista.innerHTML = "";
  cose.forEach(function (cosa, numero) {
    const voce = document.createElement("li");
    voce.textContent = cosa + " ";
    const togli = document.createElement("button");
    togli.type = "button";
    togli.className = "togli";
    togli.textContent = "Togli";
    togli.addEventListener("click", function () {
      cose.splice(numero, 1);
      disegna();
    });
    voce.appendChild(togli);
    lista.appendChild(voce);
  });
  quante.textContent = cose.length === 0 ? "La lista è vuota" : "Cose da comprare: " + cose.length;
}

document.getElementById("aggiungi").addEventListener("click", function () {
  const testo = casella.value.trim();
  if (testo !== "") {
    cose.push(testo);
    casella.value = "";
    disegna();
  }
});
""", "stile.css": "body { font-family: sans-serif; max-width: 420px; margin: 2rem auto; }\n.riga { display: flex; gap: .5rem; }\n#cosa { flex: 1; padding: .5rem; }\nbutton { padding: .5rem .8rem; border: 0; border-radius: 6px; background: #2b7a4b; color: #fff; }\n.togli { background: #b04a3a; font-size: .8rem; }\nli { margin: .5rem 0; }\n"}

    def prepara(self):
        serve_un_motore()
        self.cartella = C.DOCUMENTI / "lista spesa"
        scrivi(self.cartella, self.FILE)

    SCRITTO = "(e => e.textContent + ' ' + (e.value || '') + ' ' + (e.title || '') + ' ' + (e.getAttribute('aria-label') || ''))"
    VOCI = "document.querySelectorAll('#lista li').filter(JJ.si_vede).map(e => JJ.testo(e)).join(' | ')"
    BOTTONI = "document.querySelectorAll('button, input, a').filter(e => JJ.si_vede(e) && !e.closest('#lista') && e.id !== 'aggiungi' && e.id !== 'cosa')"

    def controlla(self, r):
        metti = lambda x: [f"JJ.scrivi('#cosa', '{x}')", "JJ.premi('#aggiungi')"]  # noqa: E731
        p = Pagina(self.cartella, "index.html")
        v = p.prova(*metti("latte"), *metti("pane"), *metti("uova"), self.VOCI,
                    f"window.JJ_sv = {self.BOTTONI}.filter(e => /svuot|cancell|elimin|pulisc|azzer|rimuov|togli|butta|nuova lista|ricominci|reset|🗑/i.test({self.SCRITTO}(e)))[0]; window.JJ_sv ? {self.SCRITTO}(window.JJ_sv) : null",
                    "JJ.premi(window.JJ_sv)", self.VOCI,
                    # se chiede «sei sicuro?» con un riquadro suo o sullo stesso pulsante, si dice di si'
                    f"(function () {{ if (!/latte|pane|uova/.test(JJ.testo('#lista') || '')) return ''; var s = {self.BOTTONI}.filter(e => /^\\s*(s[iì]|ok|conferm|svuota|cancella|elimina|procedi)/i.test({self.SCRITTO}(e))); var b = s.filter(e => e !== window.JJ_sv)[0] || s[0] || (window.JJ_sv && JJ.si_vede(window.JJ_sv) ? window.JJ_sv : null); if (b) JJ.premi(b); return b ? 'premuto' : 'niente'; }})()",
                    self.VOCI, "JJ.testo('#quante')", *metti("mele"), *metti("riso"), self.VOCI, "JJ.testo('#quante')", "JJ.premi(document.querySelectorAll('#lista li button')[0])", self.VOCI)
        tre, bottone, svuotata, conta, due, conta2, una = v[6], v[7], v[11], v[12], v[17], v[18], v[20]
        c_e = lambda t, *cose: all(x in (t or "") for x in cose)  # noqa: E731
        return [("c'e' un pulsante per svuotare la lista", bool(bottone), f"{p.errori}"), ("premendolo la lista si svuota", bool(bottone) and not re.search("latte|pane|uova", svuotata or ""), f"{svuotata!r} {p.errori}"[:300]),
                ("e non dice piu' che ci sono tre cose", bool(bottone) and "3" not in (conta or ""), repr(conta)), ("dopo si possono scrivere altre cose", c_e(due, "mele", "riso") and not re.search("latte|pane|uova", due or "") and "2" in (conta2 or ""), f"{due!r} {conta2!r}"),
                ("aggiungere e togliere una cosa sola vanno come prima", c_e(tre, "latte", "pane", "uova") and c_e(una, "riso") and "mele" not in (una or ""), f"{tre!r} {una!r} {p.errori}"[:300])]


LAVORI = {c.nome: c for c in (SaldoMontagna, SitoOfficina, SitoTrattoria, TurniPulizie, ListaSpesa)}
