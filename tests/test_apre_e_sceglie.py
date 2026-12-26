"""«Clicca il menu Capo», «per scegliere Camicia», e poi non la sceglie (app/apre_e_sceglie.py, 26/12/2026). Senza AI: il programma finto di una lavanderia, con le mosse vere.

    python tests/test_apre_e_sceglie.py
"""
import re

from richiesta_intera import esci, jack, visti
from richiesta_intera import ver as _ver

from app import apre_e_sceglie as G, dato_rimasto, passi_pc, pc_pagina


def ver(nome, bene, extra=""):
    _ver(bene, nome, extra)


CAPI = ["Abito", "Camicia", "Cappotto", "Coperta", "Giacca", "Pantaloni", "Tenda"]
CHIESTO = ("Metti nel programma della lavanderia, che è già aperto, questi capi: Wanda Corsi, 3 camicie, ad acqua, pronte l'8 gennaio 2027. Elio Corso, 1 giacca, a secco, pronta il 7 gennaio 2027. "
           "Quelli urgenti segnali come urgenti: la giacca lo è.")


class Lavanderia:
    """Una finestra «Capo nuovo» coi suoi campi: un menu a tendina, tre scelte senza titolo, una casella."""

    def __init__(self):
        self.nuovo, self.segnati = None, []

    def voci(self):
        if self.nuovo is None:
            return [("voce di elenco", " | ".join(x), "") for x in self.segnati] + [("pulsante", "Capo nuovo...", "")]
        n = self.nuovo
        return [("campo di testo", "Cliente", n["Cliente"]), ("menu a tendina", "Capo", n["Capo"]), ("campo di testo", "Quanti", n["Quanti"]), *(("scelta", t, "scelta" if n["t"] == t else "non scelta") for t in ("Ad acqua", "A secco", "Solo stiro")),
                ("campo di testo", "Pronto per il", n["Pronto per il"]), ("casella", "Urgente", "spuntata" if n["Urgente"] else "non spuntata"), ("pulsante", "Salva e nuovo", ""), ("pulsante", "Salva e chiudi", "")]

    def pagina(self):
        def riga(i, t, n, d):
            if t in ("scelta", "casella"):
                return f"{i}. {t}: {n} ({d})"
            coda = f" (contiene «{d}»)" if d else ""
            return f"{i}. {t}: {n}{coda}" + (f" (si sceglie tra: {', '.join(c for c in CAPI if c != d)})" if t == "menu a tendina" else "")
        return f"Adesso, finestra «{'Capo nuovo' if self.nuovo is not None else 'Lavanderia Verdolini - Banco'}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(riga(i, *v) for i, v in enumerate(self.voci(), 1))

    def fai(self, azione, a):
        voci, chi = self.voci(), re.sub(r"^(?:pulsante|scelta|casella|menu a tendina|campo di testo): ", "", str(a.get("nome") or ""))
        v = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not chi or pc_pagina.corto(chi) == pc_pagina.corto(v[1]))), None) or next((v for v in voci if chi and pc_pagina.corto(v[1]) == pc_pagina.corto(chi)), None)
        if azione not in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
            return self.pagina()
        if not v:
            return f"Errore: «{chi}» non c'e' in questa finestra. Numero e nome non corrispondono all'ultimo elenco."
        t, n, _d = v
        if azione == "schermo_scrivi_testo":
            if t == "menu a tendina" and a["testo"] not in CAPI:
                return f"Errore: Nel menu «{n}» non c'e' «{a['testo']}». Si sceglie tra: {', '.join(f'«{c}»' for c in CAPI)}."
            self.nuovo[n] = a["testo"]
            return f"Messo «{a['testo']}» in «{n}». (CONTROLLO: il campo «{n}» ora contiene «{a['testo']}».)\n\n" + self.pagina()
        if n == "Capo nuovo...":
            self.nuovo = {"Cliente": "", "Capo": "", "Quanti": "1", "t": "Ad acqua", "Pronto per il": "", "Urgente": False}
            return "Cliccato «Capo nuovo...». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Capo nuovo».)\n\n" + self.pagina()
        if t == "menu a tendina":
            return "Cliccato «Capo». (CONTROLLO: comparsi «Abito», «Camicia», «Cappotto».)\n\n" + self.pagina()
        if t == "scelta":
            self.nuovo["t"] = n
        elif t == "casella":
            self.nuovo["Urgente"] = a.get("acceso") if isinstance(a.get("acceso"), bool) else not self.nuovo["Urgente"]
        elif n.startswith("Salva"):
            if not self.nuovo["Cliente"] or not self.nuovo["Capo"]:
                return "Cliccato «" + n + "». (CONTROLLO: il programma ha risposto «Scrivi il cliente e scegli il capo.».)\n\n" + self.pagina()
            x = self.nuovo
            self.segnati.append([x["Cliente"], x["Capo"], x["Quanti"], x["t"], x["Pronto per il"], "Sì" if x["Urgente"] else "No"])
            self.nuovo = None if n == "Salva e chiudi" else {"Cliente": "", "Capo": "", "Quanti": "1", "t": "Ad acqua", "Pronto per il": "", "Urgente": False}
        return f"Cliccato «{n}». (CONTROLLO: fatto.)\n\n" + self.pagina()


K = lambda nome, perche="", **a: {"fai": "clicca", "nome": nome, "spiegazione": perche, **a}  # noqa: E731
W = lambda nome, testo: {"fai": "scrivi", "nome": nome, "testo": testo}  # noqa: E731
F = lambda *passi: [("pc_passi", {"dove": "schermo", "passi": list(passi)})]  # noqa: E731
GUARDA = [("pc_elementi", {})]
WANDA, ELIO = ["Wanda Corsi", "Camicia", "3", "Ad acqua", "08/01/2027", "No"], ["Elio Corso", "Giacca", "1", "A secco", "07/01/2027", "Sì"]


def prova(*mosse):
    s = Lavanderia()
    r, volte = jack(s, CHIESTO, GUARDA, *mosse, "Fatto: li ho registrati.")
    return s, "\n".join(visti(volte)) if volte else ""


# ---- 1. le mosse vere dell'AI: il menu lo apriva, e la voce restava nella spiegazione
s, detto = prova(F(K("Capo nuovo..."), W("Cliente", "Wanda Corsi"), K("menu a tendina: Capo", "Scegli Camicia dal menu Capo"), W("Quanti", "3"), W("Pronto per il", "08/01/2027")), F(K("Salva e chiudi")),
                 F(K("Capo nuovo..."), W("Cliente", "Elio Corso"), K("menu a tendina: Capo", "Scegli Giacca dal menu Capo per Elio Corso"), W("Trattamento", "a secco"), W("Pronto per il", "07/01/2027"), K("casella: Urgente")), F(K("Salva e chiudi")))
ver("i due capi sono registrati giusti", s.segnati == [WANDA, ELIO], (s.segnati, detto[-1500:]))
ver("le camicie non sono urgenti, e l'app non le fa segnare", "«Urgente»" not in detto.split("Elio Corso")[0].split("NON PREMUTO")[-1] or "NON PREMUTO" not in detto.split("Elio Corso")[0], detto[-1500:])
s, detto = prova(F(K("Capo nuovo..."), W("Cliente", "Wanda Corsi"), W("Capo", "3 camicie"), W("Quanti", "3"), W("Pronto per il", "08/01/2027"), K("Salva e chiudi")))
ver("«3 camicie» nel menu e' «Camicia»", s.segnati[:1] == [WANDA], (s.segnati, detto[-900:]))
s, detto = prova(F(K("Capo nuovo..."), W("Cliente", "Wanda Corsi"), W("Capo", "Camiccia"), W("Quanti", "3"), W("Pronto per il", "08/01/2027"), K("Salva e chiudi")))
ver("«Camiccia» e' «Camicia»", s.segnati[:1] == [WANDA], (s.segnati, detto[-900:]))
for testo, voci, chiesto, atteso in (("Carrone", ["Carone", "Bassi"], "scegli Carrone", "Carrone"), ("Carrone", ["Carone", "Bassi"], "", "Carone"), ("Zona D", ["Zona A", "Zona B"], "", "Zona D"), ("Rossi", ["Rosso", "Verde"], "", "Rossi"), ("Camicie", ["Camicia", "Giacca"], "tre camicie per Wanda", "Camicia"), ("rossi", ["Rosso", "Verde"], "i maglioni rossi", "Rosso"),
                                     ("tenda", ["Tennda", "Tenda da sole"], "", "Tennda"), ("Palla", ["Pala", "Palla da calcio"], "", "Palla")):
    chi = ("schermo", "", "")
    d = {"elenchi_pc": {chi: {1: ("menu a tendina", "Cosa", "")}}, "scelte_pc": {chi: {"cosa": voci}}, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}]}
    ver(f"«{testo}» fra {voci}: {atteso}", G.strada(d, "pc_scrivi_testo", {"nome": "Cosa", "testo": testo})[1]["testo"] == atteso, G.strada(d, "pc_scrivi_testo", {"nome": "Cosa", "testo": testo}))
s, detto = prova(F(K("Capo nuovo...")), [("pc_clicca_elemento", {"nome": "menu a tendina Capo", "spiegazione": "Scelgo Tenda"})], "Ecco.")
ver("il tipo davanti, senza i due punti", s.nuovo and s.nuovo["Capo"] == "Tenda", (s.nuovo, detto[-700:]))

# ---- 2. da sola: che cosa sta per scegliere
TRENI = ["lunedì 29 marzo 2027 (Pasquetta), mattina, ore 9:10", "lunedì 29 marzo 2027 (Pasquetta), pomeriggio, ore 14:40", "domenica 25 aprile 2027, mattina, ore 9:10"]
for perche, menu, adesso, voci, voglio in (
        ("Scegli Camicia dal menu Capo", "Capo", "", CAPI, "Camicia"), ("Riapro menu Capo e seleziono Camicia", "Capo", "", CAPI, "Camicia"), ("Scegliere il treno della matina di pasquetta", "Treno", "Scegli", TRENI, TRENI[0]),
        ("Scelgo il treno di pasquetta", "Treno", "Scegli", TRENI, ""), ("Apro il menu Capo", "Capo", "", CAPI, ""), ("Scelgo fra Camicia e Cappotto", "Capo", "", CAPI, ""), ("Guardo se c'è Camicia", "Capo", "", CAPI, ""),
        ("Scegli Camicia", "Capo", "Camicia", CAPI, ""), ("Select Shirt from the dropdown", "Item", "", ["Shirt", "Skirt"], "Shirt"), ("Seleziono Camicia da notte", "Capo", "", [*CAPI, "Camicia da notte"], "Camicia da notte"),
        ("Scelgo Zona B", "Zona", "Zona A", ["Zona A", "Zona B", "Zona C"], "Zona B"), ("Scelgo le 9", "Ora", "8:00", ["9:00", "9:30"], ""), ("", "Capo", "", CAPI, ""), (None, "Capo", "", CAPI, ""), (["x"], "Capo", "", CAPI, "")):
    ver(f"«{str(perche)[:50]}» -> «{voglio[:30]}»", G.nella_spiegazione(perche, menu, adesso, voci) == voglio, G.nella_spiegazione(perche, menu, adesso, voci))
for a, b in (("camicie", "Camicia"), ("giacche", "Giacca"), ("tende", "Tenda"), ("cappotti", "Cappotto"), ("shirts", "Shirt"), ("tovaglie", "Tovaglia")):
    ver(f"«{a}» e' «{b}»", G._radice(a) == G._radice(b), (G._radice(a), G._radice(b)))

# ---- 3. dove deve restare tutto com'e'
def davanti(*voci, scelte=None):
    chi = ("schermo", "", "")
    return {"elenchi_pc": {chi: {i: v for i, v in enumerate(voci, 1)}}, "scelte_pc": {chi: {pc_pagina.piano(k): v for k, v in (scelte or {}).items()}}}


D = davanti(("menu a tendina", "Capo", ""), ("campo di testo", "Trattamento", ""), ("scelta", "A secco", "non scelta"), ("pulsante", "Camicia", ""), scelte={"Capo": CAPI})
for nome, a, perche in (("pc_clicca_elemento", {"nome": "Camicia", "spiegazione": "Scegli Camicia"}, "c'e' un pulsante che si chiama cosi'"), ("pc_scrivi_testo", {"nome": "Trattamento", "testo": "a secco"}, "«Trattamento» qui e' un campo vero"),
                        ("pc_scrivi_testo", {"nome": "Capo", "testo": "Camicia"}, "la voce c'e' scritta uguale"), ("pc_scrivi_testo", {"nome": "Capo", "testo": "3 calzini"}, "nessuna voce si chiama cosi'"), ("pc_premi_tasti", {"tasti": "invio"}, "un altro gesto"),
                        ("pc_clicca_elemento", {"nome": "Capo", "spiegazione": "Scegli Camicia", "x": 5, "y": 5}, "un punto dello schermo")):
    ver(f"resta com'e': {perche}", G.strada(D, nome, a) == (nome, a), G.strada(D, nome, a))
for strano in (None, 5, "x", {"nome": None}, {"nome": 5, "testo": 7}, {"nome": ["x"], "spiegazione": {"a": 1}}):
    G.strada(D, "pc_clicca_elemento", strano), G.strada(D, "pc_scrivi_testo", strano)

# ---- la voce scelta dall'AI non e' quella detta dall'utente
PASQUETTA = "mi prenoti il treno storico di pasquetta? quello del pomerigio, saliamo a Borgo Nuovo"
T = lambda: davanti(("menu a tendina", "Treno", "Scegli"), scelte={"Treno": TRENI})  # noqa: E731
A = lambda k: {"nome": "Treno", "testo": TRENI[k]}  # noqa: E731
s = T()
no = G.altra(s, "pc_scrivi_testo", A(0), PASQUETTA)
ver("vuole il pomeriggio, e sceglieva la mattina: glielo si dice", no.startswith("NON SCRITTO") and TRENI[1] in no.split("Rifai con")[1], no)
ver("se insiste passa", G.altra(s, "pc_scrivi_testo", A(0), PASQUETTA) == "")
for k, chiesto, perche in ((1, PASQUETTA, "e' quella giusta"), (0, "mi prenoti il treno di pasquetta, per tre", "mattina o pomeriggio non l'ha detto: lo chiede un'altra regola"), (0, "prenota il treno della mattina di pasquetta", "ha detto la mattina"), (2, "prenotami un treno", "non ha detto niente"),
                           (0, None, "nessuna richiesta")):
    ver(f"non si ferma: {perche}", G.altra(T(), "pc_scrivi_testo", A(k), chiesto) == "", G.altra(T(), "pc_scrivi_testo", A(k), chiesto))

# ---- il file gia' letto, aperto in cima alla fila: il Blocco note finiva davanti a «Capo nuovo», e «Cliente» non c'era piu' (26/12/2026)
class ConLaNota(Lavanderia):
    """Con la nota della sorella nei Documenti: aprirla mette davanti il Blocco note."""
    nota, aperta = False, 0

    def pagina(self):
        return "Adesso, finestra «capi di stamattina.txt - Blocco note» (usa questi numeri con pc_clicca_elemento):\n1. area di testo: Editor di testo (contiene «Wanda Corsi: 3 camicie»)\n2. pulsante: Chiudi scheda" if self.nota else super().pagina()

    def fai(self, azione, a):
        if azione == "file_pc":
            return "«Desktop/capi di stamattina.txt»\nWanda Corsi: 3 camicie, ad acqua, pronte venerdì 8\n"
        if azione == "schermo_apri":
            self.nota, self.aperta = True, self.aperta + 1
            return f"Aperto capi di stamattina.\n\n{self.pagina()}"
        if azione == "schermo_finestre" and a.get("porta_davanti"):
            self.nota = "blocco" in a["porta_davanti"].lower()
            return f"Ora e' davanti «{a['porta_davanti']}».\n\n{self.pagina()}"
        return f"Errore: «{a.get('nome')}» non c'e' in questa finestra («capi di stamattina.txt - Blocco note»)." if self.nota and azione in ("schermo_clicca_elemento", "schermo_scrivi_testo") else super().fai(azione, a)


APRE = [("pc_apri", {"cosa": "capi di stamattina"})]
s = ConLaNota()
r, volte = jack(s, CHIESTO, GUARDA, F(K("Capo nuovo...")), APRE, F(W("Cliente", "Wanda Corsi"), K("menu a tendina: Capo", "Scegli Camicia dal menu Capo"), W("Quanti", "3"), W("Pronto per il", "08/01/2027")), F(K("Salva e chiudi", "Salvo nella finestra Lavanderia")), "Fatto.")
detto = "\n".join(visti(volte))
ver("davanti c'e' la nota che ha aperto: rimette davanti la finestra dei campi", s.segnati[:1] == [WANDA], (s.segnati, detto[-1500:]))
s = ConLaNota()
r, volte = jack(s, CHIESTO, GUARDA, F(K("Capo nuovo...")), APRE, [("pc_scrivi_testo", {"nome": "Cliente", "testo": "Wanda Corsi"})], [("pc_clicca_elemento", {"nome": "Chiudi scheda"})], "Ecco.")
detto = "\n".join(visti(volte))
ver("un gesto solo: la rimette davanti e lo dice", s.nuovo and s.nuovo["Cliente"] == "Wanda Corsi" and "Sta nella finestra" in detto and "l'ho rimessa davanti io" in detto, (s.nuovo, detto[-900:]))
s = ConLaNota()
r, volte = jack(s, CHIESTO, GUARDA, F(K("Capo nuovo...")), F(W("Cliente", "Wanda Corsi"), W("Capo", "Camicia")), APRE, [("pc_clicca_elemento", {"nome": "Salva e chiudi", "spiegazione": "Salvo"})], "Ecco.")
ver("un pulsante di un'altra finestra, senza nominarla: non lo preme", s.segnati == [], s.segnati)
G2 = {"documenti_letti": {"Desktop/capi di stamattina.txt": "Wanda Corsi: 3 camicie"}, **davanti(("campo di testo", "Cliente", ""), ("pulsante", "Salva", "")), "messages": []}
for cosa, dopo, chiesto, si, perche in (("capi di stamattina", "Cliente", "", True, "gia' letto, e i gesti sono per la finestra davanti"), ("capi di ieri", "Cliente", "", False, "mai letto"), ("capi di stamattina", "Sconto", "", False, "il gesto dopo non e' per questa finestra"),
                                        ("capi di stamattina.txt", "campo di testo: Cliente", "", True, "col suo tipo"), ("capi di stamattina", "Cliente", "aprimi la nota di stamattina", False, "vuole vederla aperta")):
    ver(f"la nota nella fila, {perche}", passi_pc._gia_letto({**G2, "user_message": chiesto}, ("pc_apri", {"cosa": cosa}), ("pc_scrivi_testo", {"nome": dopo, "testo": "x"})) is si)

# ---- 4. «quelli urgenti segnali come urgenti»: vale per qualcuno
P = dato_rimasto._piano
for frase, si in (("quelli urgenti segnali come urgenti", False), ("mark the urgent ones as urgent", False), ("se è urgente metti la spunta", False), ("tick the urgent box", True), ("mark the urgent box and save", True), ("è urgente, segnalo", True), ("la giacca è urgente", True), ("segna anche urgente", True), ("non è urgente", False)):
    ver(f"«{frase}»: {'la vuole' if si else 'non si sa, o no'}", dato_rimasto._la_vuole("Urgente", P(frase)) is si, dato_rimasto._la_vuole("Urgente", P(frase)))
esci()
