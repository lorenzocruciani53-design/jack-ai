"""«Le scarpe da corsa piu' economiche che hanno il 43» (app/negozio.py): si guardano in fila dal meno caro, e un'altra taglia non si prende. Il browser e' finto.

    python tests/test_negozio.py
"""
import asyncio
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")

from app import negozio as N  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


CHIEDE = "Su scarpe-verdolini.test trova le scarpe da corsa più economiche disponibili nel 43 e mettile nel carrello, senza comprarle."
PRODOTTI = {"Vento 2": ("39,90 €", ["38", "39", "40", "41", "42"]), "Falco Pro": ("129,00 €", ["42", "43"]), "Passo Leggero": ("44,90 €", ["42", "43", "44"]),
            "Corsa Uno": ("49,90 €, prima 89,90 €", ["41", "43"]), "Sprint 5": ("42,00 €", ["41", "42", "43 (spento)"])}
TESTA = "Browser di Jack, mano 1: «Scarpe Verdolini» (https://scarpe-verdolini.test{}). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Corsa\n2. link: Carrello (0)\n"


def elenco():
    return TESTA.format("/corsa") + "3. menu a tendina: Ordina per (contiene «In evidenza») (si sceglie tra: Prezzo: dal più basso, Prezzo: dal più alto)\n" + "".join(
        f"{i}. link: {n} (costa {c})\n" for i, (n, (c, _t)) in enumerate(PRODOTTI.items(), 4))


def scheda(nome):
    return TESTA.format("/p/" + nome.lower().replace(" ", "-")) + "".join(f"{i}. pulsante: {t}\n" for i, t in enumerate(PRODOTTI[nome][1], 3)) + "9. pulsante: Aggiungi al carrello"


class Finto:
    def __init__(self):
        self.dove, self.fatti = "elenco", []

    async def uno(self, nome, a):
        self.fatti.append((nome, a.get("nome") or a.get("tasti") or a.get("url")))
        if nome == "pc_browser_clicca":
            self.dove = N._senza_numero(a["nome"])
            return scheda(self.dove)
        self.dove = "elenco"
        return elenco()


def clicca(chiesto, nome, st=None, prodotti=None):
    f, st = Finto(), st if st is not None else {}
    N.segna(st, "pc_browser_apri", elenco())

    async def fai():
        r = await f.uno("pc_browser_clicca", {"mano": 1, "nome": nome})
        f.fatti.clear()
        return await N.avanti(st, "pc_browser_clicca", {"mano": 1, "nome": nome}, r, chiesto, f.uno)
    return asyncio.run(fai()), f, st


# --- che cosa ha chiesto
for t, voluto in ((CHIEDE, ("43", True)), ("trovami le scarpe da corsa nere taglia 43", ("43", False)), ("Find the cheapest running shoes in size 43", ("43", True)),
                  ("Quali sono le sneaker meno care del sito nel 38?", ("38", True)), ("una felpa taglia M, la più conveniente", ("M", True)), ("apri il sito della trattoria e prenota per 4", ("", False)),
                  ("busca las zapatillas más baratas en la talla 42", ("42", True)), ("la scarpa più economica in assoluto", ("", False))):
    ver(N.chiede(t) == voluto, f"capisce: {t[:60]}", N.chiede(t))

# --- la taglia nella pagina di un prodotto
for testo, voluto in ((scheda("Vento 2"), "manca"), (scheda("Sprint 5"), "esaurita"), (scheda("Passo Leggero"), "c'e'"),
                      ("1. menu a tendina: Taglia (contiene «Scegli») (si sceglie tra: 41, 42, 43, 44)", "c'e'"), ("1. menu a tendina: Taglia (si sceglie tra: 41, 42, 43 - esaurita, 44)", "esaurita"),
                      ("1. scelta: EU 42 (non scelta)\n2. scelta: EU 43 (non scelta)", "c'e'"), ("1. pulsante: 42 1/2\n2. pulsante: 43 1/3\n3. pulsante: 44", "c'e'"),
                      ("1. link: Home\n2. pulsante: Aggiungi al carrello", ""), ("1. link: 1\n2. link: 2\n3. link: 3", ""), ("1. pulsante: 42 (spento)\n2. pulsante: 41 (spento)", "manca")):
    ver(N.come_sta("43", testo) == voluto, f"la 43 qui: {voluto or 'non si capisce'}", (testo[:80], N.come_sta("43", testo)))
ver(N.come_sta("M", "1. pulsante: S\n2. pulsante: M (spento)\n3. pulsante: L") == "esaurita" and N.come_sta("M", "1. pulsante: S\n2. pulsante: L\n3. pulsante: XL") == "manca", "vale per S, M, L")
ver([v[0] for v in N.vetrina(elenco())] == ["Vento 2", "Sprint 5", "Passo Leggero", "Corsa Uno", "Falco Pro"], "i prodotti dal meno caro, col prezzo di adesso", N.vetrina(elenco()))
ver(N.vetrina(scheda("Vento 2")) == [], "la pagina di un prodotto non e' un elenco")

# --- si va avanti da soli
r, f, st = clicca(CHIEDE, "Vento 2")
ver("sono passato a «Passo Leggero», 44,90 €, il 43 ce l'ha" in r and "«Vento 2», 39,90 €, il 43 non ce l'ha" in r and "«Sprint 5», 42,00 €, il 43 l'ha esaurito" in r and f.dove == "Passo Leggero",
    "la prima non ce l'ha, la seconda l'ha esaurito: arriva da solo alla terza, e lo racconta", (r[:500], f.fatti))
ver(f.fatti == [("pc_browser_tasti", "indietro"), ("pc_browser_clicca", "Sprint 5"), ("pc_browser_tasti", "indietro"), ("pc_browser_clicca", "Passo Leggero")], "torna indietro e apre il prossimo", f.fatti)
ver("pulsante: 43" in r and st["prodotto"] == "Passo Leggero", "e l'AI ha davanti la pagina giusta")
r, f, st = clicca(CHIEDE, "7. link: Corsa Uno (costa 49,90 €, prima 89,90 €)")
ver(not f.fatti and "sono passato" not in r, "se ce l'ha subito non si muove", (r[:200], f.fatti))
r, f, st = clicca("trovami delle scarpe da corsa taglia 43", "Vento 2")
ver(not f.fatti and "Non prendere un'altra taglia" in r and "«Sprint 5» 42,00 €" in r, "non ha detto «le piu' economiche»: il modello lo sceglie Jack, ma sa che qui la taglia manca", r[-400:])
r, f, st = clicca("apri le Vento 2 sul sito", "Vento 2")
ver(not f.fatti and r == scheda("Vento 2"), "non ha parlato di taglie: niente", r[-200:])
PRODOTTI_VERI = dict(PRODOTTI)
PRODOTTI.update({n: (c, ["40", "41"]) for n, (c, _t) in PRODOTTI.items()})
r, f, st = clicca(CHIEDE, "Vento 2")
ver("Nessuno di quelli dell'elenco ha il 43" in r and len(st["taglia_manca"]) == 5 and "sono passato" not in r, "non ce l'ha nessuno: li ha guardati tutti, e lo dice", (r[:400], st.get("taglia_manca")))
PRODOTTI.clear(); PRODOTTI.update(PRODOTTI_VERI)


class Rotto(Finto):
    async def uno(self, nome, a):
        if self.fatti:
            return "Errore: La pagina non risponde."
        return await super().uno(nome, a)


f, st = Rotto(), {}
N.segna(st, "pc_browser_apri", elenco())
r = asyncio.run(N.avanti(st, "pc_browser_clicca", {"nome": "Vento 2"}, scheda("Vento 2"), CHIEDE, f.uno))
ver("il 43 non ce l'ha" in r and "Non prendere un'altra taglia" in r, "se il browser si ferma dice quello che ha visto, e non inventa", r[-300:])
ver(asyncio.run(N.avanti(st, "pc_browser_clicca", {"nome": "Vento 2"}, "Errore: la pagina e' cambiata", CHIEDE, f.uno)).startswith("Errore"), "un clic non riuscito resta com'e'")

# --- un'altra taglia non si prende
st = {"prodotto": "Vento 2"}
N.segna(st, "pc_browser_apri", elenco())
r = N.fermo(st, "pc_browser_clicca", {"nome": "42"}, CHIEDE)
ver(r.startswith("NON FATTO") and "taglia 43" in r and "«Sprint 5» 42,00 €" in r, "vuole il 43: il 42 non si clicca, e sa quale guardare dopo", r)
ver(N.fermo(st, "pc_browser_scrivi", {"nome": "Taglia", "testo": "42"}, CHIEDE).startswith("NON FATTO"), "nemmeno dal menu a tendina")
for nome, a, chiesto in (("pc_browser_clicca", {"nome": "43"}, CHIEDE), ("pc_browser_clicca", {"nome": "EU 43"}, CHIEDE), ("pc_browser_clicca", {"nome": "43 1/3"}, CHIEDE), ("pc_browser_clicca", {"nome": "Aggiungi al carrello"}, CHIEDE),
                         ("pc_browser_clicca", {"nome": "42"}, CHIEDE.replace("nel 43", "nel 43 o al massimo 42")), ("pc_browser_clicca", {"nome": "42"}, "apri le Vento 2"), ("pc_browser_clicca", {"nome": "2"}, CHIEDE),
                         ("pc_browser_scrivi", {"nome": "Quantità", "testo": "1"}, CHIEDE), ("pc_browser_clicca", {"nome": "M"}, CHIEDE), ("pc_browser_scrivi", {"nome": "CAP", "testo": "04016"}, CHIEDE)):
    ver(N.fermo(st, nome, a, chiesto) == "", f"si puo': {a}", N.fermo(st, nome, a, chiesto))
ver(N.fermo({}, "pc_clicca_elemento", {"nome": "42"}, "nel gestionale metti la taglia 43") == "", "fuori dal browser un «42» puo' essere altro")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "")
sys.exit(0 if all(esiti) else 1)
