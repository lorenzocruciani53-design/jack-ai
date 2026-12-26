"""I gesti sui siti, dalla richiesta alla risposta (26/12/2026): il menu a tendina gia' a posto, la casella da togliere, il telefono col prefisso, il riepilogo da confermare. Senza AI: il sito finto di un treno storico."""
from richiesta_intera import P as DAVANTI
from richiesta_intera import collegamento_pc, esci, jack, ver, visti

from app import pc_pagina

CORSE = ["lunedì 29 marzo 2027 (Pasquetta), mattina, ore 9:10", "lunedì 29 marzo 2027 (Pasquetta), pomeriggio, ore 14:40", "domenica 25 aprile 2027, mattina, ore 9:10"]
NOVITA, SITO = "Mandatemi le novità del treno storico", "https://trenostorico-verdolini.test"
CHIESTO = ("A Pasquetta andiamo sul treno storico, quello della mattina: siamo in tre e saliamo a Borgo Nuovo. Me li prenoti su trenostorico-verdolini.test? Sono Dario Lupi, 333 5550142. Le novità non mandarmele, per carità.")


class Treno:
    """Il modulo guarda i dati solo quando arrivano. riepilogo: dopo «Avanti» c'e' ancora una pagina, da confermare. bottone: come si chiama l'ultimo pulsante."""

    def __init__(self, riepilogo=False, bottone="Prenota i posti", in_piu=(), spuntata=True, corsa="Scegli", righe=("I posti si prenotano solo quando confermi.",)):
        self.dove, self.riepilogo, self.bottone, self.in_piu, self.righe = "/prenota", riepilogo, bottone, list(in_piu), list(righe)
        self.campi, self.spunte = {"Treno": corsa, "Dove salite": "Scegli"}, {NOVITA} if spuntata else set()
        self.presi, self.premuti, self.avviso = [], [], []

    def voci(self):
        if self.dove == "/prenota":
            tendina = lambda n, voci: ("menu a tendina", n, f"(contiene «{self.campi[n]}»)" + pc_pagina.si_sceglie(voci, self.campi[n], 800))  # noqa: E731
            campo = lambda n: ("campo di testo", n, f"(contiene «{self.campi[n]}»)" if self.campi.get(n) else "")  # noqa: E731
            return [("link", "Home", ""), ("link", "Prenota", ""), tendina("Treno", ["Scegli", *CORSE]), tendina("Dove salite", ["Scegli", "Verdolini Centrale", "Borgo Vecchio", "Borgo Nuovo"]), campo("Adulti"), campo("Nome e cognome"), campo("Telefono"),
                    ("casella", NOVITA, "(spuntata)" if NOVITA in self.spunte else "(non spuntata)"), ("pulsante", "Avanti" if self.riepilogo else self.bottone, "")]
        if self.dove == "/riepilogo":
            return [("link", "Home", ""), ("link", "Prenota", ""), *[(t, n, d if t != "casella" else "(spuntata)" if n in self.spunte else "(non spuntata)") for t, n, d in self.in_piu], ("pulsante", self.bottone, ""), ("pulsante", "Torna indietro", "")]
        return [("link", "Home", ""), ("link", "Prenota", "")]

    def scritte(self):
        if self.dove == "/riepilogo":
            return ["Controlla e conferma", *(f"{k}: {v}" for k, v in self.campi.items()), *self.righe]
        return ["Posti prenotati", "Prenotazione TS-417, a nome di Dario Lupi."] if self.dove == "/fatto" else [*self.avviso, "I posti si pagano in stazione, il giorno del viaggio."]

    def pagina(self, nota=""):
        return (f"Browser di Jack, mano 1: «Treno Storico Verdolini» ({SITO}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in self.scritte()))

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.dove = "/" + str(a.get("url") or "").split(".test")[-1].strip("/")
            return self.pagina()
        if azione == "browser_leggi":
            return f"Mano 1: «Treno Storico Verdolini» ({SITO}{self.dove})\n" + "\n".join(self.scritte())
        voci, voluto = self.voci(), pc_pagina.corto(pc_pagina.nome_pulito(str(a.get("nome") or "").split(": ", 1)[-1]))
        quale = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not voluto or voluto == pc_pagina.corto(v[1]))), None) or next((v for v in voci if voluto and voluto == pc_pagina.corto(v[1])), None)
        if not quale:
            return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
        t, n, _d = quale
        if azione == "browser_scrivi":
            self.campi[n] = a["testo"]
            return self.pagina(f" (CONTROLLO: il campo «{n}» ora contiene «{a['testo']}».)")
        if azione != "browser_clicca":
            return self.pagina()
        if t == "menu a tendina":
            return f"Errore: «{n}» è un menu a tendina: non si apre col clic, si sceglie con pc_browser_scrivi (stesso numero e nome) mettendo in «testo» la voce."
        if t == "casella":
            if isinstance(a.get("acceso"), bool) and a["acceso"] is (n in self.spunte):
                return self.pagina(f" (CONTROLLO: «{n}» era gia' cosi' ({'' if a['acceso'] else 'non '}spuntata): non l'ho toccata.)")
            self.spunte ^= {n}
            come = "spuntata" if n in self.spunte else "non spuntata"
            atteso = str(a.get("mi_aspetto") or "")
            visto = "" if not atteso else f". «{atteso}» si vede, come ti aspettavi" if pc_pagina.com_e_adesso(atteso, {"t": t, "n": n, "s": come}) or atteso in self.pagina() else f". «{atteso}», che ti aspettavi, NON si vede: guarda cosa c'e' adesso prima del prossimo passo"
            return self.pagina(f" (CONTROLLO: «{n}» ora e' {come}{visto}.)")
        if t == "link":
            self.dove = {"Home": "/", "Prenota": "/prenota"}.get(n, "/prenota")
            return self.pagina(f" (CONTROLLO: adesso sei su «Treno Storico Verdolini» ({SITO}{self.dove}).)")
        self.premuti.append(n)
        if n == "Avanti" or n == self.bottone and self.dove == "/prenota":
            self.avviso = ["I posti non sono ancora prenotati.", "Correggi quello che è segnato in rosso e manda di nuovo il modulo."] if any(self.campi.get(k, "Scegli") == "Scegli" for k in ("Treno", "Dove salite", "Adulti", "Nome e cognome", "Telefono")) else []
            if not str(self.campi.get("Telefono") or "").startswith(("+39", "0039")):
                self.avviso = ["I posti non sono ancora prenotati.", "Correggi quello che è segnato in rosso e manda di nuovo il modulo.", "Il telefono va scritto con il prefisso dell'Italia davanti, cioè +39."]
            if self.avviso:
                return self.pagina(f" (CONTROLLO: la pagina avvisa: «{self.avviso[0]} {self.avviso[1]}».)")
            self.dove = "/riepilogo" if n == "Avanti" else "/fatto"
        elif n == self.bottone:
            self.dove = "/fatto"
        elif n == "Torna indietro":
            self.dove = "/prenota"
        if self.dove == "/fatto":
            self.presi.append({**self.campi, "novita": NOVITA in self.spunte})
        return self.pagina(f" (CONTROLLO: adesso sei su «Treno Storico Verdolini» ({SITO}{self.dove}).)")


CHIESTI = []


async def si(_utente, _chi, _evento, che, *_a, **_k):
    CHIESTI.append(che)
    return True


async def no(_utente, _chi, _evento, che, *_a, **_k):
    CHIESTI.append(che)
    return che.get("tipo") != "messaggio"


def prova(sito, *mosse, chiesto=CHIESTO, consenso=si):
    CHIESTI.clear()
    collegamento_pc.chiedi_consenso = consenso
    r, volte = jack(sito, chiesto, *mosse)
    return r["reply"], "\n".join(visti(volte)) if volte else "", [c for c in CHIESTI if c.get("tipo") == "messaggio"]


APRE = [("pc_browser_apri", {"mano": 1, "url": SITO}), ("pc_browser_clicca", {"mano": 1, "nome": "Prenota"})]
FILA = lambda *passi: [("pc_passi", {"dove": "browser", "mano": 1, "passi": list(passi)})]  # noqa: E731
S = lambda nome, testo: {"fai": "scrivi", "nome": nome, "testo": testo}  # noqa: E731
C = lambda nome, **a: {"fai": "clicca", "nome": nome, **a}  # noqa: E731
DATI = [S("Treno", CORSE[0]), S("Dove salite", "Borgo Nuovo"), S("Adulti", "3"), S("Nome e cognome", "Dario Lupi"), S("Telefono", "+39 333 5550142")]
GIUSTO = {"Treno": CORSE[0], "Dove salite": "Borgo Nuovo", "Adulti": "3", "Nome e cognome": "Dario Lupi", "Telefono": "+39 333 5550142", "novita": False}
FATTO = "Fatto: ho prenotato i posti per lunedì 29 marzo 2027, mattina."

# ---- la casella delle novita': «mi aspetto: Deselezionata» e' come deve restare lei, non una scritta da cercare nella pagina (com'era andata: ferma li', e la prenotazione non e' mai partita)
for attesa in ("Deselezionata", "non spuntata", "spunta tolta", NOVITA + ": deselezionata", "unchecked"):
    s = Treno()
    r, detto, _ = prova(s, APRE, FILA(*DATI, C(f"casella: {NOVITA}", mi_aspetto=attesa), C("pulsante: Prenota i posti")), FATTO)
    ver(s.presi == [GIUSTO] and "NON si vede" not in detto, f"«mi aspetto {attesa[:60]}»: la spunta va via, e la fila arriva in fondo", (s.presi, s.spunte, detto[-900:]))
s = Treno(spuntata=False)
r, detto, _ = prova(s, APRE, FILA(*DATI, C(f"casella: {NOVITA}", mi_aspetto="Deselezionata"), C("pulsante: Prenota i posti")), FATTO)
ver(s.presi == [GIUSTO], "era gia' senza spunta: un clic l'avrebbe messa", (s.presi, detto[-900:]))
s = Treno()
r, detto, _ = prova(s, APRE, [("pc_browser_clicca", {"mano": 1, "nome": NOVITA, "mi_aspetto": "Deselezionata"})], FILA(*DATI, C("Prenota i posti")), FATTO)
ver(s.presi == [GIUSTO] and "NON si vede" not in detto, "lo stesso da solo, fuori da una fila", (s.presi, detto[-900:]))
s = Treno()
r, detto, _ = prova(s, APRE, FILA(*DATI, C("Prenota i posti")), FATTO)
ver(s.presi == [GIUSTO] and "tolta la spunta" in detto, "se se ne dimentica, la toglie l'app: «le novità non mandarmele»", (s.presi, detto[-900:]))
s = Treno(spuntata=False)
r, detto, _ = prova(s, APRE, FILA(*DATI, C("Prenota i posti")), FATTO)
ver(s.presi == [GIUSTO] and "NON PREMUTO" not in detto, "e dove la spunta non c'e' non dice di metterla", (s.presi, detto[-900:]))

# «Mandatemi…», «Prenoto anche…», «Confermo di…» cominciano come il pulsante che chiude: spuntare quelle non e' aver finito
s = Treno()
r, detto, _ = prova(s, APRE, FILA(*DATI[:4], S("Telefono", "333 5550142"), C(NOVITA)), "Ho prenotato i posti per lunedì 29 marzo 2027.")
ver(not s.presi and "Prenota i posti" not in s.premuti and "Attenzione" in r, "ha tolto la spunta e basta: non puo' dire che ha prenotato", (s.premuti, r))

esci()
