"""La cosa che vuole l'utente non e' nella pagina, e il sito ha una casella per cercare: la cerca l'app (app/cerca_nel_sito.py, 26/12/2026)."""
from richiesta_intera import ARRIVATI, FATTI, Sito, esci, jack, ver, visti  # noqa: I001 - per prima: vuota le chiavi

from app import cerca_nel_sito as C, pc_browser, pc_pagina

CHIESTO = ("Sul sito piante-verdolini.test guarda ogni quanti giorni si bagnano d'inverno la kenzia, il ciclamino e la stella di Natale, e dimmelo. Per il ciclamino guarda anche la luce. "
           "Il mio ordine e' OR-2318 e la mail ada@verdolini.test.")
PIANTE = {"ciclamino": "acqua ogni 4 giorni d'inverno, luce viva", "kenzia": "acqua ogni 12 giorni d'inverno, mezz'ombra", "stella di natale": "acqua ogni 7 giorni d'inverno, luce viva"}
MENU = ("Home", "Da interno", "Agrumi", "Accedi")


class Vivaio(Sito):
    """La casella «Cerca una pianta» sta solo nella pagina iniziale; ogni pianta ha la sua pagina."""
    CASA = "https://piante-verdolini.test"

    def __init__(self, dove="/", modulo=False):
        super().__init__()
        self.dove, self.modulo, self.cercate = dove, modulo, []

    def dati(self):
        voci = [("link", n) for n in MENU] + ([("campo di testo", "Cerca una pianta"), ("pulsante", "Cerca")] if self.dove == "/" else [])
        righe = ["Vivaio Verdolini", "Piante che durano"]
        if self.dove.startswith("/cerca?q="):
            q = self.dove[9:].replace("+", " ").lower()
            trovate = [p for p in PIANTE if q in p]
            voci += [("link", p.capitalize()) for p in trovate]
            righe = [f"Risultati per «{q}»: {len(trovate)}"]
        elif self.dove.startswith("/pianta/"):
            p = self.dove[8:].replace("-", " ")
            righe = [p.capitalize(), PIANTE[p]]
        return {"url": self.CASA + self.dove, "titolo": "Vivaio Verdolini", "elementi": [{"t": t, "n": n} for t, n in voci]}, righe

    def pagina(self, nota=""):
        d, righe = self.dati()
        return (f"Browser di Jack, mano 1: «Vivaio Verdolini» ({d['url']}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n"
                + "\n".join(f"{i}. {e['t']}: {e['n']}" for i, e in enumerate(d["elementi"], 1)) + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe))

    def dove_puo_stare(self):
        """Lo stesso suggerimento che scrive il PC vero, con le sue funzioni."""
        qui = self.dati()[0]
        return pc_browser._cercalo({"ricerche": {"piante-verdolini.test": ("Cerca una pianta", self.CASA + "/")}}, qui)

    def fai(self, azione, a):
        FATTI.append((azione, a.get("cerca") or a.get("nome") or a.get("url")))
        d, righe = self.dati()
        if azione == "browser_apri":
            self.dove = "/" + str(a.get("url") or "").split(".test")[-1].strip("/")
            d, righe = self.dati()
            return self.pagina() + pc_pagina.cerca_quello(d, "\n".join(righe), a.get("vuole"))
        if azione == "browser_scrivi":
            if not a.get("nome") and not a.get("numero"):
                return "Errore: Il cursore non è in nessun campo: indica dove scrivere con «numero» e «nome»."
            if a.get("nome") != "Cerca una pianta" or self.dove != "/":
                return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
            self.cercate.append(a["testo"])
            self.dove = "/cerca?q=" + a["testo"].replace(" ", "+")
            return self.pagina(" (CONTROLLO: adesso sei sui risultati.)")
        voluta = str(a.get("cerca") or a.get("nome") or "")
        if voluta and not any(pc_pagina.piano(voluta) in pc_pagina.piano(e["n"]) for e in d["elementi"]) and pc_pagina.piano(voluta) not in pc_pagina.piano(" ".join(righe)):
            if azione == "browser_clicca":
                return f"Errore: Nella pagina non c'è «{voluta}»: rileggi con pc_browser_elementi." + self.dove_puo_stare()
            return (f"Browser di Jack, mano 1: «Vivaio Verdolini» ({d['url']})\nNon c'è niente con «{voluta}» in tutta la pagina, né fra i pulsanti né nel testo (i numeri dell'ultimo elenco valgono ancora): prova "
                    "un'altra parola." + self.dove_puo_stare())
        if azione == "browser_clicca" and voluta:
            p = pc_pagina.piano(voluta)
            self.dove = "/pianta/" + p.replace(" ", "-") if p in PIANTE else "/" if p == "home" else "/reparto"
        return self.pagina()


APRE = [("pc_browser_apri", {"cosa": "piante-verdolini.test"})]
s = Vivaio()
r, volte = jack(s, CHIESTO, APRE, [("pc_browser_elementi", {"cerca": "Ciclàmino"})], [("pc_browser_clicca", {"nome": "Ciclamino"})], "Il ciclamino ogni 4 giorni.")
detto = "\n".join(visti(volte))
ver(s.cercate == ["ciclamino"] and "l'ho cercato io nella casella «Cerca una pianta»" in detto and "link: Ciclamino" in detto, "«Ciclàmino» non e' in quella pagina: lo cerca l'app, scritto come l'ha scritto l'utente", (s.cercate, detto[-900:]))
ver("acqua ogni 4 giorni" in detto, "e con un clic l'AI arriva alla sua pagina", detto[-500:])

s = Vivaio()
r, volte = jack(s, CHIESTO, APRE, [("pc_browser_clicca", {"nome": "Agrumi"})], [("pc_browser_clicca", {"nome": "Kenzia"})], [("pc_browser_clicca", {"nome": "Kenzia"})], "Ogni 12 giorni.")
detto = "\n".join(visti(volte))
ver(s.cercate == ["kenzia"] and "acqua ogni 12 giorni" in detto and "Errore" not in detto, "la casella sta in un'altra pagina del sito: ci torna l'app, e cerca", (s.cercate, detto[-900:]))

s = Vivaio()
r, volte = jack(s, CHIESTO, APRE, [("pc_browser_scrivi", {"testo": "stella di Natale", "invio": True})], "Fatto.")
ver(s.cercate == ["stella di Natale"], "«scrivi stella di Natale e premi Invio», senza dire dove: qui si scrive in un posto solo", (s.cercate, visti(volte)[-1][:400]))

s = Vivaio()
r, volte = jack(s, "Sul sito piante-verdolini.test cerca «ciclamino» e dimmi quanta acqua vuole", APRE, "Ecco.")
ver(s.cercate == ["ciclamino"] and "link: Ciclamino" in visti(volte)[0], "l'ha chiesto fra virgolette: appena aperto il sito l'app lo cerca", (s.cercate, visti(volte)[0][-500:]))

s = Vivaio()
r, volte = jack(s, CHIESTO, APRE, [("pc_browser_elementi", {"cerca": "Ciclamino"})], [("pc_browser_clicca", {"nome": "Home"})], [("pc_browser_elementi", {"cerca": "ciclamino"})], "Boh.")
ver(s.cercate == ["ciclamino"] and "ha la sua ricerca" in visti(volte)[-1], "una volta per cosa: la seconda resta il suggerimento", (s.cercate, visti(volte)[-1][-300:]))

for parola, perche in (("Orchidea", "l'utente non ne ha parlato"), ("prenota", "non e' una cosa"), ("OR-2318", "un numero d'ordine"), ("ada@verdolini.test", "un recapito"), ("luce", "")):
    s = Vivaio()
    r, volte = jack(s, CHIESTO + " Poi prenota.", APRE, [("pc_browser_elementi", {"cerca": parola})], "Boh.")
    ver(bool(s.cercate) == (not perche), f"«{parola}»: " + (f"non si cerca nel sito, {perche}" if perche else "si cerca"), s.cercate)

stato = {"username": "u", "chiesto": CHIESTO, "user_message": CHIESTO, "moduli_a_meta": {"1": {"bottone": "Invia", "messi": {"Nome": "Ada"}}}}
NIENTE = "Browser di Jack, mano 1: «V» (https://piante-verdolini.test/)\nNon c'è niente con «kenzia» in tutta la pagina, né fra i pulsanti né nel testo." + Vivaio().dove_puo_stare()
ver(C.che_cosa(stato, "pc_browser_elementi", {"mano": 1, "cerca": "kenzia"}, NIENTE) is None, "un modulo riempito a meta' davanti: non si va via")
stato["moduli_a_meta"] = {}
ver(C.che_cosa(stato, "pc_browser_elementi", {"mano": 1, "cerca": "kenzia"}, NIENTE) == ("kenzia", "Cerca una pianta", ""), "senza modulo invece si'", C.che_cosa(stato, "pc_browser_elementi", {"mano": 1, "cerca": "kenzia"}, NIENTE))
ver(C.che_cosa(stato, "pc_browser_elementi", {"mano": 1, "cerca": "kenzia", "serie": True}, NIENTE) is None, "in mezzo a una fila di gesti non si cambia strada")
for chiesto, cosa, atteso in (("Cerca la Stella di Natale", "link: Stella", "Stella"), ("prenotami «La luna e i falò» di Pavese", "La luna e i falo", "La luna e i falò"), ("il libro di Pavese", "Pavese", "Pavese"), ("dimmi gli orari di apertura", "orari di apertura", ""),
                              ("prenota per martedì", "martedì", ""), ("cerca le scarpe rosse", "Scarpe rosse (costa 49,00 €)", "scarpe rosse"), ("cerca le scarpe rosse", "scarpe blu", ""), ("find the oak table", "Oak table", "oak table"), ("add it to my cart", "Cart", "")):
    from app import elenco_visto
    ver(C._sue(elenco_visto._senza_tipo(cosa), chiesto) == atteso, f"«{cosa}» in «{chiesto[:40]}»: {atteso or 'niente'}", C._sue(elenco_visto._senza_tipo(cosa), chiesto))
esci()
