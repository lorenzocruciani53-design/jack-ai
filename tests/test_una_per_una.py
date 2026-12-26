"""Le guide di Rita, una per una, nel programma dell'autoscuola (26/12/2026): un lavoro intero, dal foglio Word al programma.

La prima volta non ne ha registrata nemmeno una: «lunedì 18» in un campo data mandava in errore il codice di Jack, «9:00» non era 09:00, un campo gia' giusto contava come gesto a vuoto, e l'avviso
«venerdì il pomeriggio siamo chiusi», preso per una guida, fermava anche le altre cinque."""
import base64
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, visti  # noqa: E402  (per primo: svuota le chiavi)
from richiesta_intera import ver as _ver  # noqa: E402
from strumenti_doc import word  # noqa: E402

from app import date_campo, gia_scritto, pc_pagina  # noqa: E402

RIGHE = [["Giorno", "Ora", "Allievo", "Istruttore", "Percorso", "Cambio"], ["lunedì 18", "9:00", "Silvia Conti", "Rita Monti", "città", "manuale"], ["lunedì 18", "15:30", "Dario Fonti", "Gino Sala", "extraurbana", "manuale"],
         ["mercoledì 20", "11:00", "Sara Conti", "Rita Monti", "autostrada", "manuale"], ["giovedì 21", "18:00", "Omar Testi", "Gino Sala", "notturna", "manuale"], ["sabato 23", "10:00", "Elisa Marra", "Carlo Vinci", "città", "automatico"]]
foglio = pathlib.Path(tempfile.mkdtemp()) / "guide gennaio.docx"
word(foglio, "Guide dal 18 al 23 gennaio 2027", RIGHE, "Venerdì 22 il pomeriggio siamo chiusi.", "Rita")
CHIESTO = ("Rita mi ha lasciato nei Documenti il foglio con le guide dal 18 al 23 gennaio, si chiama guide gennaio.docx. Devi inserirle tutte nel programma dell'autoscuola, che è già aperto, una per una, "
           "così come le ha scritte lei. Quelle che nel programma ci sono già lasciale stare.")
GIUSTE = [("18/01/2027", "09:00", "Conti Silvia", "Monti Rita", "Manuale"), ("18/01/2027", "15:30", "Fonti Dario", "Sala Gino", "Manuale"), ("20/01/2027", "11:00", "Conti Sara", "Monti Rita", "Manuale"),
          ("21/01/2027", "18:00", "Testi Omar", "Sala Gino", "Manuale"), ("23/01/2027", "10:00", "Marra Elisa", "Vinci Carlo", "Automatico")]


class Autoscuola:
    SCELTE = {"Allievo": ["Bassi Lorena", "Conti Sara", "Conti Silvia", "Fontana Daria", "Fonti Dario", "Grassi Ivan", "Marra Elisa", "Testa Mara", "Testi Omar"], "Istruttore": ["Monti Rita", "Sala Gino", "Vinci Carlo"],
              "Ora": [f"{h:02d}:{m}" for h in range(8, 20) for m in ("00", "30")], "Percorso": ["Città", "Extraurbana", "Autostrada", "Notturna"]}

    def __init__(self, giorno="26/12/2026"):
        self.guide = [("18/01/2027", "09:00", "Grassi Ivan", "Sala Gino", "Extraurbana", "Manuale"), ("19/01/2027", "16:00", "Bassi Lorena", "Monti Rita", "Città", "Manuale"), ("22/01/2027", "10:00", "Conti Silvia", "Monti Rita", "Autostrada", "Automatico")]
        self.scheda, self.di_solito = "Allievi", giorno
        self.pulisci()

    def pulisci(self):
        self.v, self.auto = {"Allievo": "", "Istruttore": "", "Giorno": self.di_solito, "Ora": "", "Percorso": ""}, False

    def pagina(self):
        if self.scheda == "Allievi":
            t, v = "(Tabella, colonne: Registro | Cognome e nome | Telefono)", ["voce di elenco: 0412 | Bassi Lorena | 333 5550111", "voce di elenco: 0415 | Conti Sara | 333 5550114", "scheda: Allievi (aperta) [cursore qui]", "scheda: Guide", "testo: Pronto"]
        else:
            t, v = "(Tabella, colonne: Giorno | Ora | Allievo | Istruttore | Percorso | Cambio)", ["voce di elenco: " + " | ".join(g) for g in self.guide]
            for c, x in self.v.items():
                dentro = f" (contiene «{x}»)" if x else ""
                v.append(f"campo di testo: Giorno (una data){dentro}" if c == "Giorno" else f"menu a tendina: {c}{dentro} (si sceglie tra: {', '.join(y for y in self.SCELTE[c] if y != x)})")
            v += [f"casella: Cambio automatico ({'spuntata' if self.auto else 'non spuntata'})", "pulsante: Aggiungi guida", "pulsante: Togli la guida selezionata", "scheda: Allievi", "scheda: Guide (aperta) [cursore qui]", "testo: Pronto"]
        return f"Adesso, finestra «Autoscuola Verdolini - Segreteria» (usa questi numeri con pc_clicca_elemento):\n{t}\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(v, 1))

    def fai(self, azione, a):
        nome = str(a.get("nome") or "").split(": ")[-1].strip()
        if azione == "schermo_scrivi_testo":
            c = next((c for c in self.v if nome.startswith(c)), "")
            if not c:
                return f"Errore: non c'e' «{nome}»"
            nuovo = str(a.get("testo"))
            if c == "Giorno" and not nuovo[:1].isdigit():
                nuovo = f"{int(nuovo.split()[-1]):02d}/01/2027"
            uguale, self.v[c] = self.v[c] == nuovo, nuovo
            if uguale:
                return f"Messo «{nuovo}» in «{c}». (SENZA EFFETTO: sullo schermo non e' cambiato niente: quasi sempre vuol dire che il gesto e' andato a vuoto.)\n\n{self.pagina()}"
            return f"Scritto. (CONTROLLO: il campo «{c}» ora contiene «{nuovo}».)\n\n{self.pagina()}"
        if azione == "schermo_clicca_elemento":
            if nome in ("Allievi", "Guide"):
                self.scheda = nome
                return f"Cliccato «{nome}». (CONTROLLO: «{nome}» adesso e' aperta.)\n\n{self.pagina()}"
            if nome.startswith("Cambio automatico"):
                self.auto = bool(a["acceso"]) if "acceso" in a else not self.auto
                return f"Cliccato «{nome}». (CONTROLLO: «Cambio automatico» adesso e' {'spuntata' if self.auto else 'non spuntata'}.)\n\n{self.pagina()}"
            if nome == "Aggiungi guida":
                g = (self.v["Giorno"], self.v["Ora"], self.v["Allievo"], self.v["Istruttore"], self.v["Percorso"], "Automatico" if self.auto else "Manuale")
                if any(x[:3] == g[:3] for x in self.guide):
                    return f"Cliccato «{nome}». (CONTROLLO: il programma ha risposto «{g[2]} ha gia' una guida il {g[0]} alle {g[1]}.». Aveva solo «OK», e l'ho gia' chiuso.)\n\n{self.pagina()}"
                FATTI.append(g)
                self.guide.append(g)
                self.pulisci()
                return f"Cliccato «{nome}». (CONTROLLO: nell'elenco e' comparsa la riga «{' | '.join(g)}»; il campo «Allievo» ora e' vuoto.)\n\n{self.pagina()}"
        return self.pagina()

    def file(self, a):
        if a.get("azione") == "leggi":
            d = {"ok": True, "nome": "guide gennaio.docx", "dove": "Documenti/guide gennaio.docx", "dati": base64.b64encode(foglio.read_bytes()).decode()}
            return {"ok": True, "documenti": [d]} if isinstance(a.get("file"), list) else d
        return {"ok": False, "errore": "niente"}


def ver(nome, bene, extra=""):
    _ver(bene, nome, extra)


def una(r, ore=lambda o: o):
    return dict(zip(["Giorno", "Ora", "Allievo", "Istruttore", "Percorso"], [r[0], ore(r[1]), *r[2:5]])) | {"Cambio automatico": "si" if r[5] == "automatico" else "no"}


def prova(cosa, righe, programma=None, dopo=()):
    r, volte = jack(programma or Autoscuola(), CHIESTO, [("pc_finestre", {"porta_davanti": "Guide"})], [("pc_clicca_elemento", {"nome": "Guide"})],
                    [("pc_ognuno", {"dove": "schermo", "fai": "compila", "righe": righe, "pulsante": "Aggiungi guida"})], *dopo, "Ho inserito le cinque guide nel programma.")
    avute = [(g[0], g[1], g[2], g[3], g[5]) for g in FATTI]
    ver(f"{cosa}: le cinque guide, giuste, e nient'altro", avute == GIUSTE, avute)
    ver(f"{cosa}: nessuno strumento va in errore", not any("lo strumento non e' riuscito" in v for v in visti(volte)), [v[:200] for v in visti(volte)])
    return r, visti(volte)


prova("ore come 09:00", [una(r, lambda o: o.zfill(5)) for r in RIGHE[1:]])
prova("ore come nel foglio, 9:00", [una(r) for r in RIGHE[1:]])
_r, viste = prova("con l'avviso preso per una guida", [*[una(r) for r in RIGHE[1:5]], {"Giorno": "venerdì 22", "Ora": "pomeriggio chiuso", "Allievo": "", "Istruttore": "", "Percorso": "", "Cambio automatico": "no"}, una(RIGHE[5])])
ver("la riga lasciata fuori la dice, e dice perche'", any("NON registrata: «venerdì 22 · pomeriggio chiuso" in v and "non c'e' «pomeriggio chiuso»" in v for v in viste), [v[:900] for v in viste])
prova("il giorno c'era gia' scritto", [una(r) for r in RIGHE[1:]], Autoscuola("18/01/2027"))
_r, viste = prova("ripreme «Aggiungi» col modulo vuoto", [una(r) for r in RIGHE[1:]], dopo=([("pc_clicca_elemento", {"nome": "Aggiungi guida"})],))
ver("la riga vuota non parte", any(v.startswith("NON PREMUTO: le righe sono gia' registrate") for v in viste), viste[-1][:300])
# l'AI scrive «no» in tutte e cinque, e il foglio dell'ultima dice «automatico» (26/12/2026, con un'AI vera)
NO = [{**una(r), "Cambio automatico": "no"} for r in RIGHE[1:]]
_r, viste = prova("cambio automatico dimenticato", NO)
ver("lo dice: «Cambio automatico» spuntata, perche' nel documento c'e' scritto", any("«Cambio automatico» spuntata, perche' nel documento c'e' scritto «automatico»" in v for v in viste), [v[:900] for v in viste][-2:])
_r, viste = prova("istruttore della riga sopra", [*NO[:2], {**NO[2], "Istruttore": "Gino Sala"}, *NO[3:]])
ver("lo dice: l'istruttore e' quello della riga", any("in «Istruttore» ci va «Rita Monti»" in v for v in viste), [v[:900] for v in viste][-2:])
ancora = ("pc_ognuno", {"dove": "schermo", "fai": "compila", "righe": [{**x, "Ora": x["Ora"].zfill(5), "Allievo": " ".join(reversed(x["Allievo"].split()))} for x in NO], "pulsante": "Aggiungi guida"})
_r, viste = prova("le rimanda tutte scritte in un altro modo", NO, dopo=([ancora],))
ver("e non ne preme nemmeno una", any(v.startswith("REGISTRATE 0 RIGHE") for v in viste), viste[-1][:400])
# una c'era gia': le altre quattro si registrano lo stesso, e lo si dice
c_era = Autoscuola()
c_era.guide.append(("20/01/2027", "11:00", "Conti Sara", "Monti Rita", "Autostrada", "Manuale"))
r, volte = jack(c_era, CHIESTO, [("pc_finestre", {"porta_davanti": "Guide"})], [("pc_clicca_elemento", {"nome": "Guide"})], [("pc_ognuno", {"dove": "schermo", "fai": "compila", "righe": NO, "pulsante": "Aggiungi guida"})], "Ne ho inserite quattro; quella di Sara Conti c'era già.")
ver("una c'era gia': le altre quattro ci sono", [(g[0], g[1], g[2], g[3], g[5]) for g in FATTI] == [g for g in GIUSTE if g[2] != "Conti Sara"], FATTI)
ver("e dice quale non ha registrato, e perche'", any("REGISTRATE 4 RIGHE SU 5" in v and "NON registrata: «mercoledì 20 · 11:00 · Conti Sara" in v and "ha gia' una guida il 20/01/2027" in v for v in visti(volte)), [v[:900] for v in visti(volte)][-2:])
# una riga alla volta, con la fila di gesti: la casella dell'ultima
passi = [{"fai": "scegli", "nome": "Allievo", "testo": "Marra Elisa"}, {"fai": "scegli", "nome": "Istruttore", "testo": "Vinci Carlo"}, {"fai": "scrivi", "nome": "Giorno", "testo": "sabato 23", "sostituisci": True}, {"fai": "scegli", "nome": "Ora", "testo": "10:00"},
         {"fai": "scegli", "nome": "Percorso", "testo": "Città"}, {"fai": "clicca", "nome": "Aggiungi guida"}]
r, volte = jack(Autoscuola(), CHIESTO, [("pc_finestre", {"porta_davanti": "Guide"})], [("pc_clicca_elemento", {"nome": "Guide"})], [("pc_passi", {"dove": "schermo", "passi": passi})], "Ecco.")
ver("a mano: non si aggiunge Elisa col cambio manuale", not any(g[2] == "Marra Elisa" and g[5] == "Manuale" for g in FATTI), (FATTI, [v[:500] for v in visti(volte)][-2:]))
# quasi tutte sbagliate: non e' una riga strana, e' la chiamata che non va. Non si registra niente
r, volte = jack(Autoscuola(), CHIESTO, [("pc_finestre", {"porta_davanti": "Guide"})], [("pc_clicca_elemento", {"nome": "Guide"})],
                [("pc_ognuno", {"dove": "schermo", "fai": "compila", "righe": [{**una(x), "Ora": "mattina"} for x in RIGHE[1:]], "pulsante": "Aggiungi guida"})], "Non ci sono riuscito.")
ver("se sono sbagliate quasi tutte non registra niente", not FATTI and any("non ho registrato niente" in v for v in visti(volte)), FATTI)

# ---- a mano, un campo per volta: la data c'e' gia'
r, volte = jack(Autoscuola("18/01/2027"), CHIESTO, [("pc_finestre", {"porta_davanti": "Guide"})], [("pc_clicca_elemento", {"nome": "Guide"})],
                [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scegli", "nome": "Allievo", "testo": "Conti Silvia"}, {"fai": "scegli", "nome": "Istruttore", "testo": "Monti Rita"}, {"fai": "scrivi", "nome": "Giorno", "testo": "lunedì 18", "sostituisci": True},
                                                            {"fai": "scegli", "nome": "Ora", "testo": "09:00"}, {"fai": "scegli", "nome": "Percorso", "testo": "Città"}]})], "Ecco.")
ver("un campo gia' giusto non ferma la fila", any("FATTI 5 GESTI SU 5" in v for v in visti(volte)), [v[:300] for v in visti(volte)][-1:])

# ---- pezzo per pezzo
prima = {1: ("campo di testo", "Giorno", "18/01/2027"), 2: ("menu a tendina", "Ora", "09:00"), 3: ("campo di testo", "Note", ""), 4: ("campo di testo", "Quanti", "12")}
vuoto = "SENZA EFFETTO. Messo «18/01/2027» in «Giorno». (SENZA EFFETTO: sullo schermo non e' cambiato niente: quasi sempre vuol dire che il gesto e' andato a vuoto.)\n\nAdesso, finestra «X»:\n1. campo"
for testo, campo, bene in (("lunedì 18", "Giorno", True), ("18 gennaio 2027", "Giorno", True), ("18/1/2027", "Giorno", True), ("18/01/2027", "Giorno", True), ("9:00", "Ora", True), ("09:00", "Ora", True), ("12", "Quanti", True), ("13", "Quanti", False), ("ciao", "Note", False)):
    esito = vuoto if campo == "Giorno" else vuoto.replace("Messo «18/01/2027» in «Giorno»", "Scritto (5 caratteri)")
    avuto = gia_scritto.sistema("pc_scrivi_testo", {"nome": campo, "testo": testo}, prima, prima, esito)
    ver(f"«{testo}» in «{campo}»: {'c è gia' if bene else 'non e lo stesso'}", avuto.startswith("C'era gia'") == bene and "Adesso, finestra" in avuto and ("SENZA EFFETTO" in avuto) != bene, avuto[:200])
cambiato = {**prima, 1: ("campo di testo", "Giorno", "19/01/2027")}
ver("se nel campo prima c'era altro, resta un gesto a vuoto", gia_scritto.sistema("pc_scrivi_testo", {"nome": "Giorno", "testo": "lunedì 18"}, cambiato, prima, vuoto) == vuoto)
ver("un clic a vuoto resta a vuoto", gia_scritto.sistema("pc_clicca_elemento", {"nome": "Giorno"}, prima, prima, vuoto) == vuoto)
ver("con Invio resta a vuoto", gia_scritto.sistema("pc_scrivi_testo", {"nome": "Giorno", "testo": "18/01/2027", "invio": True}, prima, prima, vuoto) == vuoto)

ORE = Autoscuola.SCELTE["Ora"]
for detto, voluto in (("9:00", "09:00"), ("9", "09:00"), ("alle 9", "09:00"), ("9.30", "09:30"), ("ore 15:30", "15:30"), ("18", "18:00"), ("9:15", ""), ("pomeriggio", ""), ("25:00", "")):
    ver(f"in un menu di orari «{detto}» e' «{voluto or 'niente'}»", pc_pagina.voce_detta(ORE, detto, "Ora") == voluto, pc_pagina.voce_detta(ORE, detto, "Ora"))
ver("un menu che non e' di orari resta com'era", pc_pagina.voce_detta(["6 - Testa Bruno", "7 - Conti Ada"], "6", "Interno") == "6 - Testa Bruno" and pc_pagina.voce_detta(["9:00 mattina", "9:00 sera", "altro"], "9:00", "Ora") == "")

for t in ("lunedì 18", "domani", "oggi", "lunedì", "giovedì prossimo", "fra tre giorni", "morgen", "tomorrow", "18/01/2027", "18 gennaio", ""):
    try:
        date_campo._giorni(t, None)
        bene = True
    except Exception as e:  # noqa: BLE001
        bene = repr(e)
    ver(f"«{t}» letto senza sapere che giorno e' oggi non va in errore", bene is True, bene)

# ---- «le guide dal 18 al 23 gennaio» dice di che foglio parla: in un modulo con un giorno solo quel 23 non ci va
from app import dato_rimasto as D  # noqa: E402
UNO, DUE = {1: ("campo di testo", "Giorno", ""), 2: ("campo di testo", "Ora", "")}, {1: ("campo di testo", "Arrivo", ""), 2: ("campo di testo", "Partenza", "")}
for frase, elenco, attese in (("il foglio con le guide dal 18 al 23 gennaio", UNO, []), ("il foglio con le guide dal 18 al 23 gennaio", DUE, ["23 gennaio"]), ("prenota per il 23 gennaio", UNO, ["23 gennaio"]), ("le lezioni dal 18 gennaio al 23 gennaio 2027", UNO, []),
                              ("the lessons from 18 to 23 January", UNO, [])):
    ver(f"periodo: «{frase}», {len([v for v in elenco.values() if v[1] != 'Ora'])} giorni", D._date(D._senza_periodi(frase, elenco)) == attese, D._date(D._senza_periodi(frase, elenco)))
esci()
