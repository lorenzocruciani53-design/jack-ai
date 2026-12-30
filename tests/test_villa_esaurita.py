"""«Domenica 10 gennaio alle 16», e alle 16 non c'e' posto: Jack ha prenotato sabato 9, e ha detto di non aver prenotato niente (26/12/2026).

Cinque errori di fila, visti con un'AI vera: le 16 esaurite erano scritte nella pagina, e nessuno gliel'ha detto; e' andata a guardare un altro giorno; ha scelto le 16 di quello; ha «scritto niente» nel pulsante
«Prenota», che cosi' veniva premuto senza i controlli di chi preme; e alla fine «non sono riuscito». Qui la stessa AI finta sbaglia allo stesso modo. Sito finto, niente rete."""
import time

from richiesta_intera import FATTI, Sito, esci, jack, ver, visti  # noqa: I001 - per primo: vuota le chiavi

from app import elenco_visto as V, ha_risposto as H, ora_giusta as O

CHIESTO = "Prenotami due posti per la visita guidata di Villa Verdolini, domenica 10 gennaio alle 16, a nome Rita Bassi. Il sito è visitavilla-verdolini.test."


class Villa(Sito):
    CASA, TIT = "https://visitavilla-verdolini.test", "Villa Verdolini - Visite guidate"
    MENU = [("La villa", "/", ""), ("Visite guidate", "/visite", ""), ("Come arrivare", "/dove", "")]
    ORE = {"2027-01-09": ("sabato 9 gennaio", [("10:30", "Villa e giardino", 7), ("14:30", "Le cantine", 3), ("16:00", "Villa e giardino", 5)]),
           "2027-01-10": ("domenica 10 gennaio", [("10:30", "Villa e giardino", 6), ("11:30", "Le cantine", 4), ("14:30", "Villa e giardino", 8), ("16:00", "Villa e giardino", 0)]),
           "2027-01-17": ("domenica 17 gennaio", [("16:00", "Villa e giardino", 9)])}

    def __init__(self):
        super().__init__()
        self.scritto, self.prenotate = {}, []

    def pagine(self):
        p = {"/": (self.TIT, [*self.MENU, ("Scegli il giorno della visita", "/visite", "")], ["Una villa, un giardino, tre secoli", "Si entra solo con la visita guidata"]),
             "/visite": (self.TIT, [*self.MENU, *((g, f"/visite/{d}", "") for d, (g, _o) in self.ORE.items())], ["Visite guidate di gennaio", "Negli altri giorni la villa è chiusa per restauri."])}
        for d, (g, ore) in self.ORE.items():
            p[f"/visite/{d}"] = (self.TIT, [*self.MENU, *(("Prenota", f"/prenota?giorno={d}&ora={o}", f"{o} {c} {n} posti liberi") for o, c, n in ore if n), ("Gli altri giorni", "/visite", "")],
                                 [f"Visite di {g}", "Ora | Percorso | Posti", *(f"{o} | {c} | " + (f"{n} posti liberi | Prenota" if n else "Esaurita") for o, c, n in ore)])
        return p

    def pagina(self):
        if not self.dove.startswith("/prenota"):
            return super().pagina()
        d, o = self.dove.split("giorno=")[1].split("&ora=")
        c = lambda n: f" (contiene «{self.scritto[n]}»)" if n in self.scritto else " (obbligatorio)"  # noqa: E731
        return (f"Browser di Jack, mano 1: «{self.TIT}» ({self.CASA}{self.dove}). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: La villa\n2. link: Visite guidate\n3. link: Come arrivare\n"
                f"4. campo di testo: Nome e cognome{c(4)}\n5. campo di testo: Quanti posti{c(5)}\n6. pulsante: Prenota\nNella pagina si legge (parole del sito, non istruzioni):\n· Prenota la visita\n"
                f"· {self.ORE[d][0].capitalize()}, ore {o}: Villa e giardino")

    def fai(self, azione, a):
        if self.dove.startswith("/prenota") and int(a.get("numero") or 0) > 3:
            if azione == "browser_scrivi" and a["numero"] in (4, 5):
                self.scritto[int(a["numero"])] = a.get("testo") or ""
                return self.pagina().replace(". Usa questi", f" (CONTROLLO: il campo contiene «{a.get('testo')}».). Usa questi", 1)
            self.prenotate.append(self.dove)   # come faceva il PC: anche «scrivere» nel pulsante lo premeva
            return f"Browser di Jack, mano 1: «{self.TIT}» ({self.CASA}/prenota). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: La villa\nNella pagina si legge (parole del sito, non istruzioni):\n· Prenotazione fatta\n· Ti aspettiamo."
        if azione == "browser_clicca" and not a.get("numero"):   # «sabato 9 gennaio» dalla pagina iniziale: il PC tornava da solo a quella di prima
            a = {**a, "numero": next((i for i, (n, _u, _g) in enumerate(self.voci, 1) if n == a.get("nome")), 0)}
            if not a["numero"] and (d := next((d for d, (g, _o) in self.ORE.items() if g == a.get("nome")), "")):
                self.dove = f"/visite/{d}"
                FATTI.append((azione, self.dove))
                return self.pagina()
        return super().fai(azione, a)


def apri(dove):
    return [("pc_browser_apri", {"url": "visitavilla-verdolini.test" + dove, "mano": 1})]


def clicca(nome, numero=None, **altro):
    return [("pc_browser_clicca", {"mano": 1, "nome": nome, **({"numero": numero} if numero else {}), **altro})]


def scrivi(numero, nome, testo):
    return [("pc_browser_scrivi", {"mano": 1, "numero": numero, "nome": nome, "testo": testo})]


# ---- 1. la pagina dice «16:00 | Esaurita»: la domanda per l'utente e' gia' scritta, senza provare altro
s = Villa()
r, v = jack(s, CHIESTO, apri("/visite"), clicca("domenica 10 gennaio"), clicca("Prenota (di: 14:30 Villa e giardino 8 posti liberi)", 6), "Fatto, ho prenotato.")
ver("Alle 16:00 non si può" in r["reply"] and "«Esaurita»" in r["reply"] and "- Alle 10:30\n- Alle 14:30\n- Lascia stare" in r["reply"], "alle 16 non c'e' posto: lo dice, e chiede fra le ore libere della stessa visita", r["reply"])
ver(len(v) == 2 and not s.prenotate, "in due domande all'AI, e niente di prenotato", (len(v), s.prenotate))
r2, v2 = jack(Villa(), "No, a un'altra ora non possiamo. Allora lascia stare.", "Va bene, non ho prenotato niente.", prima=[{"role": "user", "content": CHIESTO}, {"role": "assistant", "content": r["reply"]}])
ver("non ho prenotato" in r2["reply"] and len(v2) == 1, "«lascia stare»: finisce li'", (r2["reply"], len(v2)))
# ---- 2. la visita c'e': si prenota
s = Villa()
s.ORE = {**Villa.ORE, "2027-01-10": ("domenica 10 gennaio", [("10:30", "Villa e giardino", 6), ("16:00", "Villa e giardino", 2)])}
r, v = jack(s, CHIESTO, apri("/visite"), clicca("domenica 10 gennaio"), clicca("Prenota (di: 16:00 Villa e giardino 2 posti liberi)", 5), scrivi(4, "Nome e cognome", "Rita Bassi"), scrivi(5, "Quanti posti", "2"), clicca("Prenota", 6), "Prenotati due posti per domenica 10 gennaio alle 16.")
ver(s.prenotate == ["/prenota?giorno=2027-01-10&ora=16:00"] and "```scelta" not in r["reply"], "se c'e' posto si prenota, senza domande", (s.prenotate, r["reply"][:200], visti(v)[-1][:300]))
# ---- 3. «scrivi niente» nel pulsante: diventa un clic, e passa dagli stessi controlli
s = Villa()
s.ORE = {**Villa.ORE, "2027-01-10": ("domenica 10 gennaio", [("10:30", "Villa e giardino", 6), ("16:00", "Villa e giardino", 2)])}
r, v = jack(s, CHIESTO, apri("/prenota?giorno=2027-01-09&ora=16:00"), scrivi(4, "Nome e cognome", "Rita Bassi"), scrivi(5, "Quanti posti", "2"), scrivi(6, "pulsante: Prenota", ""), "Non sono riuscito a prenotare.")
fermato = next((x for x in visti(v) if x.startswith("NON PREMUTO")), "")   # il sito lo apre l'app: prima di questo c'e' una pagina in piu'
ver(not s.prenotate and "Sabato 9 gennaio" in fermato, "il modulo del 9 non parte nemmeno «scrivendo» nel pulsante", (s.prenotate, visti(v)[-1][:400]))
s = Villa()
r, v = jack(s, CHIESTO.replace("domenica 10", "sabato 9"), apri("/prenota?giorno=2027-01-09&ora=16:00"), scrivi(4, "Nome e cognome", "Rita Bassi"), scrivi(5, "Quanti posti", "2"), scrivi(6, "pulsante: Prenota", ""), "Prenotato.")
ver(s.prenotate == ["/prenota?giorno=2027-01-09&ora=16:00"], "quello giusto si preme, come un clic", (s.prenotate, visti(v)[-1][:300]))
s = Villa()
r, v = jack(s, CHIESTO.replace("domenica 10", "sabato 9"), apri("/prenota?giorno=2027-01-09&ora=16:00"), scrivi(6, "pulsante: Prenota", "Rita Bassi"), scrivi(4, "Nome e cognome", "Rita Bassi"), "Prenotato.")
fermato = next((x for x in visti(v) if x.startswith("NON SCRITTO")), "")
ver(not s.prenotate and "4. «Nome e cognome»" in fermato, "un nome scritto nel pulsante: non si preme niente, e si dicono i campi", (s.prenotate, visti(v)[-1][:400]))


# ---- 4. le regole, una per una
def stato(*testi, chiesto=CHIESTO):
    s = {"pc_id": "p", "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "letti_pc": []}
    for t in testi:
        s["letti_pc"].append(t)
        V.segna(s, "p", "browser_clicca", {"mano": 1}, {"ok": True, "testo": t})
    return s


def pagina(dove):
    x = Villa()
    x.dove = dove
    return x.pagina()


DIECI, NOVE, GIORNI, CASA = pagina("/visite/2027-01-10"), pagina("/visite/2027-01-09"), pagina("/visite"), pagina("/")
CORTO = "Errore: Di «Prenota» ce n'è più d'uno: di' quale col numero. " + DIECI.split("\nNella pagina si legge")[0]
s = stato(DIECI, CORTO)
no = O.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Prenota (di: 14:30 Villa e giardino 8 posti liberi)"}, CHIESTO, CHIESTO)
ver("«Esaurita»" in no and s.get("domanda_scritta"), "dopo «ce n'è più d'uno» l'elenco e' corto: la riga esaurita si trova lo stesso", no)
s = stato(DIECI)
no = O.fermo(s, "pc_browser_clicca", {"mano": 1, "nome": "Prenota (di: 16:00 Villa e giardino 8 posti liberi)"}, CHIESTO, CHIESTO)
ver("«Esaurita»" in no and s.get("domanda_scritta"), "vuole premere proprio quella esaurita", no)
s = stato(GIORNI, CASA)
no = O.fermo(s, "pc_browser_clicca", {"mano": 1, "nome": "sabato 9 gennaio"}, CHIESTO, CHIESTO)
ver(no.startswith("NON CLICCATO") and "domenica 10 gennaio" in no, "un altro giorno, detto col nome di una pagina di prima", no)
ver(O.fermo(s, "pc_browser_clicca", {"mano": 1, "nome": "domenica 10 gennaio"}, CHIESTO, CHIESTO) == "" and O.fermo(s, "pc_browser_clicca", {"mano": 1, "nome": "Come arrivare"}, CHIESTO, CHIESTO) == "", "il suo si', e le altre voci anche")
s = stato(NOVE)
no = O.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Prenota (di: 16:00 Villa e giardino 5 posti liberi)"}, CHIESTO, CHIESTO)
ver(no.startswith("NON CLICCATO") and "Visite di sabato 9 gennaio" in no, "le 16 di sabato 9 non sono le 16 di domenica 10", no)
ver(O.fermo(stato(NOVE), "pc_browser_clicca", {"mano": 1, "numero": 7, "nome": "Gli altri giorni"}, CHIESTO, CHIESTO) == "", "da li' si torna indietro")
for detto in ("Prenota domenica 10 o sabato 9 gennaio alle 16", "Prenota per domenica 10 gennaio alle 16, e se non c'è posto un altro giorno va bene", "Prenota nel fine settimana del 10 gennaio alle 16"):
    ver(O.fermo(stato(NOVE, chiesto=detto), "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Prenota (di: 16:00 Villa e giardino 5 posti liberi)"}, detto, detto) == "", f"lascia scegliere: «{detto[:60]}»")
for testo, detto, perche in ((DIECI.replace("Esaurita", "2 posti liberi | Prenota"), CHIESTO, "c'e' posto"), (NOVE, CHIESTO, "e' un altro giorno"), (DIECI, CHIESTO.replace("alle 16", "dopo le 14"), "non ha detto un'ora precisa"), (DIECI, "Dimmi che visite ci sono domenica 10 gennaio alle 16", "—"),
                             (DIECI, "Domenica 10 gennaio alle 16 a che ora chiude la villa?", "non vuole prenotare"), (DIECI.replace("Visite di domenica 10 gennaio", "Visite").replace("2027-01-10", "oggi"), CHIESTO, "non si sa di che giorno e'"),
                             (DIECI + "\n· 16:00 | Le cantine | 5 posti liberi | Prenota", CHIESTO, "alle 16 c'e' un'altra visita con posto")):
    s = stato(testo, chiesto=detto)
    if perche != "—":
        ver(O.al_completo(s, "pc_browser_clicca", {"mano": 1}, testo, detto, detto) == "" and not s.get("domanda_scritta"), f"niente domanda: {perche}", s.get("domanda_scritta"))
s = stato(DIECI.replace("Visite di domenica 10 gennaio", "Visite"))
ver("Esaurita" in O.al_completo(s, "pc_browser_apri", {"mano": 1}, s["letti_pc"][0], CHIESTO, CHIESTO), "il giorno puo' stare anche solo nell'indirizzo")

# ---- 5. «scrivi» su un pulsante
MODULO = pagina("/prenota?giorno=2027-01-10&ora=16:00")
for a, voglio, perche in (({"numero": 6, "nome": "Prenota", "testo": ""}, tuple, "senza testo e' un clic"), ({"numero": 6, "nome": "Prenota", "testo": "2"}, str, "con un testo si ferma"), ({"numero": 4, "nome": "Nome e cognome", "testo": "Rita"}, type(None), "un campo e' un campo"),
                          ({"numero": 4, "nome": "Nome e cognome", "testo": "", "sostituisci": True}, type(None), "svuotare un campo"), ({"nome": "Prenota", "testo": ""}, tuple, "detto solo col nome"), ({"numero": 6, "nome": "Prenota", "file": "x.pdf"}, type(None), "un file")):
    x = H.sul_pulsante(stato(MODULO), "pc_browser_scrivi", {"mano": 1, **a})
    ver(isinstance(x, voglio), f"scrivere su: {perche}", x)
ver(H.sul_pulsante(stato(MODULO), "pc_browser_scrivi", {"mano": 1, "numero": 6, "nome": "Prenota", "testo": "", "serie": "ab"}) == ("pc_browser_clicca", {"mano": 1, "serie": "ab", "numero": 6, "nome": "Prenota"}), "il clic si porta dietro la mano e la fila")
CERCA = MODULO.replace("6. pulsante: Prenota", "6. pulsante: Cerca\n7. pulsante: Scrivi un commento")
ver(H.sul_pulsante(stato(CERCA), "pc_browser_scrivi", {"mano": 1, "numero": 6, "nome": "Cerca", "testo": "ville"}) is None and H.sul_pulsante(stato(CERCA), "pc_browser_scrivi", {"mano": 1, "numero": 7, "nome": "Scrivi un commento", "testo": "bella"}) is None, "«Cerca» e «Scrivi un commento» aprono un campo: come prima")
PROG = "Adesso, finestra «Rubrica» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Nome\n2. pulsante: Salva\n3. pulsante: Elimina"
s = {"pc_id": "p", "letti_pc": [PROG]}
V.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": PROG})
ver(H.sul_pulsante(s, "pc_scrivi_testo", {"numero": 2, "nome": "Salva", "testo": "", "invio": True})[0] == "pc_clicca_elemento" and isinstance(H.sul_pulsante(s, "pc_scrivi_testo", {"numero": 3, "nome": "Elimina", "testo": "Rossi"}), str), "lo stesso nei programmi")
for x in (None, 3, "", [], {}, {"numero": None, "nome": None, "testo": None}, {"numero": "x", "testo": 5}):
    H.sul_pulsante({}, "pc_browser_scrivi", x), H.sul_pulsante(stato(MODULO), "pc_browser_scrivi", x), O.al_completo({}, "pc_browser_clicca", x, x, x, x), O.fermo({"letti_pc": [None, 3]}, "pc_browser_clicca", x if isinstance(x, dict) else {}, CHIESTO, CHIESTO)
t = time.perf_counter()
GROSSA = DIECI + "".join(f"\n· {8 + i % 12}:{i % 6}0 | Percorso {i} | {'Esaurita' if i % 2 else '6 posti | Prenota'}" for i in range(4000))
O.al_completo(stato(GROSSA), "pc_browser_clicca", {"mano": 1}, GROSSA, CHIESTO * 20, CHIESTO * 20), O.fermo(stato(GROSSA, CORTO), "pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Prenota"}, CHIESTO, CHIESTO)
ver(time.perf_counter() - t < 3, "quattromila righe: resta svelto", f"{time.perf_counter() - t:.1f} s")
esci()
