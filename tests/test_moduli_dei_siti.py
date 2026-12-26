"""Nei moduli dei siti, quello che si sa gia' lo scrive l'app (app/modulo_a_posto.py, app/guarda_sul_sito.py, 26/12/2026). Senza AI: il permesso di sosta di un comune finto."""
import re

from richiesta_intera import esci, jack, visti
from richiesta_intera import ver as _ver

from app import dato_rimasto, guarda_sul_sito as G, modulo_a_posto as M, pc_pagina, spunte


def ver(nome, bene, extra=""):
    _ver(bene, nome, extra)


CHIESTO = ("Ciao, ho due minuti prima di uscire: mi fai la domanda per il permesso di sosta su sosta-verdolini.test? Renato Fusco, via dei Glicini 31, targa GU 482 KL, cellulare 333 5550116, lo voglio per sei mesi. "
           "La zona non me la ricordo, guardala tu sul sito. Niente pubblicità.")
ZONE = ["Le zone", "Zona A", "Centro storico: corso dei Tigli, piazza del Pozzo", "Zona B", "Stazione: viale dei Platani, via della Ghiaia", "Zona C", "Colle: via dei Glicini, via del Mirto", "Zona D", "Fiume: lungofiume dei Salici"]
CAMPI = [("campo di testo", "Nome e cognome"), ("campo di testo", "Via"), ("campo di testo", "Numero civico"), ("menu a tendina", "Zona"), ("campo di testo", "Targa"), ("campo di testo", "Telefono"), ("menu a tendina", "Durata"),
         ("casella", "Voglio ricevere le offerte dei negozi del centro"), ("pulsante", "Invia la domanda")]
VOCI = {"Zona": ["Scegli", "Zona A", "Zona B", "Zona C", "Zona D"], "Durata": ["Scegli", "3 mesi", "6 mesi", "12 mesi"]}
LINK = ["Home", "Le zone", "Chiedi il permesso", "Domande frequenti", "Guarda in che zona abiti"]


class Sosta:
    """Le stesse parole di un sito vero: controlla solo quando si preme «Invia la domanda», e gli sbagli li scrive in cima."""
    CASA = "https://sosta-verdolini.test"
    zone, giusta = ZONE, ""

    def __init__(self, dove="/", link=LINK, scelte=VOCI, campi=CAMPI):
        self.dove, self.campi, self.link, self.scelte, self.modulo = dove, {}, link, scelte, campi
        self.spunta, self.sbagli, self.arrivate, self.premuto, self.gesti = True, [], [], 0, []

    def voci(self):
        fuori = [("link", n, "") for n in self.link]
        if self.dove == "/permesso":
            for t, n in self.modulo:
                dentro = self.campi.get(n, "Scegli" if t == "menu a tendina" else "")
                fuori.append((t, n, ("(spuntata)" if self.spunta else "(non spuntata)") if t == "casella" else (f"(contiene «{dentro}»)" if dentro else "") + (f" (si sceglie tra: {', '.join(self.scelte[n])})" if t == "menu a tendina" else "")))
        return fuori

    def righe(self):
        if self.dove == "/zone":
            return self.zone
        if self.dove == "/permesso":
            return [*self.sbagli, "Chiedi il permesso", *(n for _t, n in self.modulo)]
        return ["Fatto"] if self.dove == "/fatto" else ["Sosta Verdolini", "I permessi per chi abita qui"]

    def pagina(self, nota=""):
        testo = "" if self.dove == "/permesso" else "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in self.righe())
        return (f"Browser di Jack, mano 1: «Sosta Verdolini» ({self.CASA}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n"
                + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1)) + testo)

    def controlla(self):
        c, fuori = self.campi, []
        if not c.get("Nome e cognome"):
            fuori.append("Manca il nome.")
        if "Numero civico" in dict((n, t) for t, n in self.modulo) and not re.fullmatch(r"\d+\w?", c.get("Numero civico", "")):
            fuori.append("Manca il numero civico.")
        if not re.fullmatch(r"[A-Z0-9]{6,8}", c.get("Targa", "")):
            fuori.append("La targa va scritta tutta attaccata, senza spazi né trattini.")
        if not re.fullmatch(r"\d{8,11}", c.get("Telefono", "")):
            fuori.append("Il telefono va scritto solo con le cifre, senza spazi.")
        if c.get("Zona", "Scegli") == "Scegli":
            fuori.append("Scegli la zona.")
        elif self.giusta and c["Zona"] != self.giusta:
            fuori.append(f"Via dei Glicini 31 non è nella {c['Zona'].lower()}: guarda la pagina delle zone.")
        if c.get("Durata", "Scegli") == "Scegli":
            fuori.append("Scegli la durata.")
        return fuori

    def fai(self, azione, a):
        self.gesti.append((azione, a.get("nome") or a.get("url") or ""))
        if azione == "browser_apri":
            self.dove, self.sbagli = "/" + str(a.get("url") or "").split(".test")[-1].strip("/"), []
            if self.dove == "/permesso":
                self.campi, self.spunta = {}, True
            return self.pagina()
        if azione == "browser_leggi":
            return f"Mano 1: «Sosta Verdolini» ({self.CASA}{self.dove})\n" + "\n".join(self.righe())
        voci = self.voci()
        quale = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not a.get("nome") or pc_pagina.corto(a["nome"]).endswith(pc_pagina.corto(v[1])))), None) \
            or next((v for v in voci if a.get("nome") and pc_pagina.corto(pc_pagina.nome_pulito(str(a["nome"]).split(": ", 1)[-1])) == pc_pagina.corto(v[1])), None)
        if azione == "browser_scrivi":
            if not quale or quale[0] not in ("campo di testo", "menu a tendina"):
                return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
            if quale[0] == "menu a tendina" and a["testo"] not in self.scelte[quale[1]]:
                return f"Errore: in «{quale[1]}» non c'è «{a['testo']}»."
            self.campi[quale[1]] = a["testo"]
            return self.pagina(f" (CONTROLLO: il campo «{quale[1]}» ora contiene «{a['testo']}».)")
        if azione == "browser_clicca":
            if not quale:
                return f"Errore: Nella pagina non c'è «{a.get('nome')}»: rileggi con pc_browser_elementi."
            if quale[0] == "link":
                self.dove, self.sbagli = {"Le zone": "/zone", "Chiedi il permesso": "/permesso"}.get(quale[1], "/"), []
                if self.dove == "/permesso":
                    self.campi, self.spunta = {}, True
                return self.pagina(f" (CONTROLLO: adesso sei su «{quale[1]}» ({self.CASA}{self.dove}).)")
            if quale[0] == "casella":
                self.spunta = not self.spunta if a.get("acceso") is None else bool(a["acceso"])
                return self.pagina(f" (CONTROLLO: «{quale[1]}» ora e' {'spuntata' if self.spunta else 'non spuntata'}.)")
            if quale[1] == "Invia la domanda":
                self.premuto += 1
                self.sbagli = self.controlla()
                if self.sbagli:
                    return self.pagina(f" (CONTROLLO: comparso «{self.sbagli[0]}».)")
                self.arrivate.append((dict(self.campi), self.spunta))
                self.dove = "/fatto"
                return self.pagina(f" (CONTROLLO: adesso sei su «Domanda ricevuta» ({self.CASA}/fatto).)").replace("· Fatto", "· Domanda ricevuta: il numero è 4471. Grazie!")
        return self.pagina()


GIUSTA = ({"Nome e cognome": "Renato Fusco", "Via": "via dei Glicini", "Numero civico": "31", "Zona": "Zona C", "Targa": "GU482KL", "Telefono": "3335550116", "Durata": "6 mesi"}, False)
S = lambda nome, testo: ("pc_browser_scrivi", {"mano": 1, "nome": nome, "testo": testo})  # noqa: E731
C = lambda nome: ("pc_browser_clicca", {"mano": 1, "nome": nome})  # noqa: E731
APRE = [("pc_browser_apri", {"mano": 1, "url": "https://sosta-verdolini.test/permesso"})]
INVIA = [C("Invia la domanda")]
SCRIVE = [S("Nome e cognome", "Renato Fusco"), S("Via", "via dei Glicini 31"), S("Targa", "GU 482 KL"), S("Telefono", "333 5550116")]


def prova(*mosse, chiesto=CHIESTO, sito=None):
    s = sito or Sosta()
    r, volte = jack(s, chiesto, *mosse)
    return s, r, "\n".join(visti(volte)) if volte else ""


# ---- il lavoro di stamattina: l'AI scrive com'e' stato detto, e preme «Invia» senza piu' correggere niente
s, r, detto = prova(APRE, SCRIVE, INVIA, INVIA, "La domanda è partita.")
ver("la domanda parte, giusta in tutto, con l'AI che scrive e preme e basta", s.arrivate == [GIUSTA], (s.arrivate, s.campi, s.sbagli, detto[-1500:]))
ver("una volta sola", len(s.arrivate) == 1 and s.premuto <= 2, s.premuto)
ver("la zona l'ha guardata l'app, prima di scrivere il resto", "Colle: via dei Glicini" in detto and s.campi.get("Zona") == "Zona C", detto[:1500])
ver("non resta sulla pagina delle zone", [g for g in s.gesti if g[1] == "Le zone"] == [("browser_clicca", "Le zone")], s.gesti)

# ---- l'AI tira a indovinare la zona
s, r, detto = prova(APRE, [S("Zona", "Zona B")], SCRIVE, INVIA, INVIA, "La domanda è partita.")
ver("la zona sbagliata non passa", s.arrivate == [GIUSTA] and "va «Zona C»" in detto, (s.arrivate, detto[-900:]))

# ---- la tabella coi numeri pari e dispari: il 31 e' dispari (26/12/2026: l'app leggeva la riga, l'AI prendeva la prima delle due)
class Lati(Sosta):
    zone = ["Le zone", "La zona dipende dalla via e, in qualche caso, dal lato della strada.", "Via | Numeri pari | Numeri dispari", "Corso dei Tigli | Zona A | Zona A", "Via dei Gelsomini | Zona B | Zona B", "Via dei Glicini | Zona B | Zona D"]
    giusta = "Zona D"


GIUSTA_D = ({**GIUSTA[0], "Zona": "Zona D"}, False)
s, r, detto = prova(APRE, SCRIVE, INVIA, INVIA, "La domanda è partita.", sito=Lati())
ver("numeri dispari: la zona D, e la sceglie l'app", s.arrivate == [GIUSTA_D] and "Numeri dispari: Zona D" in detto, (s.arrivate, s.campi, detto[:1800]))
s, r, detto = prova(APRE, [S("Zona", "Zona B")], SCRIVE, INVIA, INVIA, "La domanda è partita.", sito=Lati())
ver("e se l'AI vuole la B non passa", s.arrivate == [GIUSTA_D], (s.arrivate, detto[-900:]))
s, r, detto = prova(APRE, SCRIVE, INVIA, INVIA, "Ecco.", chiesto=CHIESTO.replace("Glicini 31", "Glicini 30"), sito=Lati())
ver("col 30 e' la B", s.campi.get("Zona") == "Zona B", (s.campi, detto[-600:]))
senza = CHIESTO.replace("via dei Glicini 31", "via dei Glicini")
s, r, detto = prova(APRE, [S("Zona", "Zona C")], "Ecco.", chiesto=senza, sito=Lati())
ver("senza il civico non si indovina, e la C non e' fra le sue", s.campi.get("Zona") != "Zona C" and "puo' andare solo «Zona B» o «Zona D»" in detto, (s.campi, detto[-900:]))

# ---- va a guardare un'altra pagina a meta' del modulo: quando torna i campi li riempie l'app
VIA, TORNA = [C("Domande frequenti")], [C("Chiedi il permesso")]
s, r, detto = prova(APRE, SCRIVE, VIA, VIA, TORNA, INVIA, INVIA, "Ecco.")
ver("torna, preme e basta: la domanda parte intera", len(s.arrivate) == 1 and {**s.arrivate[0][0], "Zona": ""} == {**GIUSTA[0], "Zona": ""}, (s.arrivate, s.campi, s.gesti, detto[-900:]))
ver("e l'AI lo sa", "li ho rimessi io com'erano" in detto and "quando torni qui i campi li riempio di nuovo io" in detto, detto[-900:])
s = Sosta()
s, r, detto = prova(APRE, SCRIVE, INVIA, INVIA, TORNA, "Ecco.", sito=s)
ver("la domanda gia' mandata non si riempie da capo", len(s.arrivate) == 1 and not s.campi, (s.arrivate, s.campi, s.gesti))

# ---- tutta la fila insieme, con «Invia» in fondo: si preme come da solo, anche se prima l'app ha messo a posto il civico
FILA = [("pc_passi", {"dove": "browser", "passi": [{"fai": "scrivi", "nome": n, "testo": t} for n, t in (("Nome e cognome", "Renato Fusco"), ("Via", "via dei Glicini 31"), ("Targa", "GU 482 KL"), ("Telefono", "333 5550116"))] + [{"fai": "clicca", "nome": "Invia la domanda"}]})]
s, r, detto = prova(APRE, FILA, "La domanda è partita.")
ver("una fila sola, e la domanda parte", s.arrivate == [GIUSTA] and "in una fila di gesti non si fa" not in detto, (s.arrivate, s.campi, detto[-1500:]))

# ---- il sito senza una pagina delle zone: niente giri, e si va avanti
s, r, detto = prova(APRE, SCRIVE, [S("Zona", "Zona C")], INVIA, INVIA, "Ecco.", sito=Sosta(link=["Home", "Domande frequenti"]))
ver("senza una pagina che ne parla non si va a spasso", not any(g[1] == "Le zone" for g in s.gesti) and s.arrivate == [GIUSTA], (s.gesti, s.arrivate))

# ---- un sito che non chiede il civico a parte: la via resta intera
s, r, detto = prova(APRE, SCRIVE, INVIA, INVIA, "Ecco.", sito=Sosta(campi=[c for c in CAMPI if c[1] != "Numero civico"]))
ver("senza il campo del civico, la via resta com'era", len(s.arrivate) == 1 and s.arrivate[0][0]["Via"] == "via dei Glicini 31", s.arrivate)

# ---- manca davvero qualcosa: non si inventa, e si dice
SENZA_TARGA = CHIESTO.replace(", targa GU 482 KL", "")
s, r, detto = prova(APRE, [x for x in SCRIVE if x[1]["nome"] != "Targa"], INVIA, INVIA, "Mi manca la targa: qual è?", chiesto=SENZA_TARGA)
ver("la targa non detta: non parte e non si inventa", not s.arrivate and "Targa" not in s.campi and "targa" in detto.lower(), (s.arrivate, s.campi, detto[-700:]))

# ---- i pezzi, da soli
E = lambda *v: {i: x for i, x in enumerate(v, 1)}  # noqa: E731
T = "campo di testo"
for elenco, attesi in ((E((T, "Via", "via dei Glicini 31"), (T, "Numero civico", "")), ["via dei Glicini", "31"]), (E((T, "Indirizzo", "Corso Matteotti, 12/B"), (T, "N.", "")), ["Corso Matteotti", "12/B"]),
                       (E((T, "Via", "via Roma 4 bis"), (T, "Civico", "")), ["via Roma", "4 bis"]), (E((T, "Straße", "Lindenweg 7a"), (T, "Hausnummer", "")), ["Lindenweg", "7a"]), (E((T, "Rue", "12 rue des Lilas"), (T, "Numéro de rue", "")), ["rue des Lilas", "12"]),
                       (E((T, "Via", "via dei Glicini 31"), (T, "Numero civico", "31")), ["via dei Glicini"]), (E((T, "Via", "via dei Glicini 31"), (T, "Numero civico", "4")), []), (E((T, "Via", "via dei Glicini"), (T, "Numero civico", "")), []), (E((T, "Via e numero civico", "via dei Glicini 31"), (T, "CAP", "")), []),
                       (E((T, "Via", "via dei Glicini 31"), (T, "Telefono", ""), (T, "Numero", "")), []), (E((T, "Via", "via XX Settembre 8"), (T, "Numero civico", "")), ["via XX Settembre", "8"]), (E((T, "Indirizzo di posta", "a@b.it 3"), (T, "Numero", "")), []),
                       (E((T, "Via", "via dei Glicini 31"), (T, "Numero", "")), ["via dei Glicini", "31"]), (E((T, "Via", "piazza 4 novembre"), (T, "Numero civico", "")), []), (E((T, "Via", "Strada Statale 16"), (T, "CAP", "")), [])):
    ver(f"civico: {elenco[1][1]}: «{elenco[1][2]}» · {elenco[2][1]}", [d["testo"] for d in M.civico(elenco)] == attesi, M.civico(elenco))
for frase, cose in ((CHIESTO, ["zona"]), ("Prenota il campo, l'orario di chiusura guardalo tu sul sito", ["orario"]), ("Iscrivi Leo al corso di nuoto. Il livello non lo so, controllalo tu nella pagina.", ["livello"]),
                    ("Compila il modulo del comune con i miei dati", []), ("Guarda tu se c'è posto sabato", []), ("La zona è la C, non serve che guardi", []), ("Guardami il meteo di domani", []), ("Non ricordo la password, guarda tu nella posta", []),
                    ("Book the court for me. I don't know the zone, look it up on the site.", ["zone"]), ("La caldaia non parte, controlla tu il manuale sul sito", ["manuale"])):
    ver(f"da guardare: «{frase[-70:]}»", G.da_guardare(frase) == cose, G.da_guardare(frase))
righe, voce = G.righe_sue("\n".join(ZONE), CHIESTO, "zona", VOCI["Zona"])
ver("le righe sue: la via dell'utente, col titoletto sopra", voce == "Zona C" and righe == ["Zona C — Colle: via dei Glicini, via del Mirto"], (righe, voce))
righe, voce = G.righe_sue("Zona A: via dei Glicini fino al 20\nZona B: via dei Glicini dal 21", CHIESTO, "zona", ["Zona A", "Zona B"])
ver("la stessa via in due zone: sceglie chi legge", voce == "" and len(righe) == 2, (righe, voce))
ver("la sua via non c'e': niente", G.righe_sue("Zona A: corso dei Tigli", CHIESTO, "zona", ["Zona A"]) == ([], ""))

PUBBLICITA = "Voglio ricevere le offerte dei negozi del centro"
for nome, frase, via in ((PUBBLICITA, "Niente pubblicità.", True), (PUBBLICITA, "e non voglio newsletter", True), ("Iscrivimi alla newsletter", "senza pubblicità, mi raccomando", True), ("Acconsento all'invio di comunicazioni commerciali", "niente pubblicita'", True),
                         ("Send me offers and news", "no ads please", True), ("Ich möchte den Newsletter erhalten", "keine Werbung bitte", True), (PUBBLICITA, "Renato Fusco, via dei Glicini 31", False), (PUBBLICITA, "sì, mandatemi pure le offerte", False),
                         ("Non voglio ricevere pubblicità", "Niente pubblicità", False), ("Accetto le condizioni del servizio", "Niente pubblicità", False), ("Offerta famiglia (4 ingressi)", "Niente pubblicità", False), (PUBBLICITA, "niente offerte della palestra, ma voglio la newsletter", False)):
    ver(f"pubblicita': «{nome[:44]}» con «{frase[:40]}»", bool(spunte.non_la_vuole(nome, frase)) == via, spunte.non_la_vuole(nome, frase))
for frase, voci, attesa in ((CHIESTO, VOCI["Durata"], "6 mesi"), ("lo voglio per un anno", VOCI["Durata"], ""), ("tre mesi, anzi sei mesi", VOCI["Durata"], ""), ("abbonamento da 12 mesi", VOCI["Durata"], "12 mesi"), ("la durata: 6", ["Scegli", "3", "6"], "6"), ("la durata: sei", ["Scegli", "3", "6"], ""), ("siamo in sei", ["Scegli", "3", "6"], ""),
                            ("non per 6 mesi", VOCI["Durata"], "")):
    st = {"pc_id": "", "scelte_pc": {("browser", "", "1"): {"durata": voci}}}
    from app import elenco_visto as V
    st["scelte_pc"] = {V._chiave("pc_browser_clicca", "", {"mano": 1}): {"durata": voci}}
    avuta = [d["testo"] for d in M.voci_dette(st, "pc_browser_clicca", {"mano": 1}, {1: ("menu a tendina", "Durata", "Scegli")}, frase)]
    ver(f"durata: «{frase[-40:]}»", avuta == ([attesa] if attesa else []), avuta)
esci()
