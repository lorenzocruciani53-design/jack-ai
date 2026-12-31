"""La divisione sicura la fa l'app, subito: «una cartella per ogni materia», sotto l'elenco c'erano le chiamate giuste, e l'AI vera ne ha fatte altre, coi nomi sbagliati (app/divisa_dall_app.py, 26/12/2026).
E quando uno vuole vederla prima non si sposta niente."""
from casa_finta import CHIESTE, DOC, DOMANDE as PERMESSI, R, RISPOSTA, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import re
import time

from app import divisa_dall_app as D
from app import in_ordine as O
from app import la_vuole_adesso as L

FALEGNAMERIA = "Sul desktop c'è la cartella Falegnameria, ci butto di tutto. Metti le foto in Foto, i PDF in Carte e i fogli Excel in Conti, sempre dentro Falegnameria."
ROBA = {"armadio verdolini.jpg": "Foto", "libreria.png": "Foto", "listino legno.pdf": "Carte", "affitto capannone.pdf": "Carte", "ore ottobre.xlsx": "Conti", "materiali.xlsx": "Conti", "note mie.txt": "RESTA"}
GUARDA = [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Falegnameria"})]


def cartella(nome, file, dove=SC):
    pulita()
    d = dove / nome
    d.mkdir(parents=True)
    for n in file:
        (d / n).parent.mkdir(parents=True, exist_ok=True)
        (d / n).write_text(file[n] if isinstance(file, dict) and " = " in str(file[n]) else "x", encoding="utf-8")
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


def spostate():
    return [a for a in CHIESTE if a.get("azione") == "sposta"]


# (e' proprio la cartella di cui parla?, la richiesta, quella che si e' guardata, le cartelle nuove, quella aperta in Jack Code)
CARTELLE = [
    (True, "Sul desktop c'è la cartella Falegnameria, ci butto di tutto. Metti le foto in Foto e i PDF in Carte.", 'Desktop/Falegnameria', ['Foto', 'Carte']),
    (False, "Sul desktop c'è la cartella Falegnameria, ci butto di tutto. Metti le foto in Foto e i PDF in Carte.", 'Desktop', ['Foto', 'Carte']),
    (False, "Sul desktop c'è la cartella Falegnameria, ci butto di tutto. Metti le foto in Foto e i PDF in Carte.", 'Documenti', ['Foto', 'Carte']),
    (False, "Sul desktop c'è la cartella Falegnameria, ci butto di tutto. Metti le foto in Foto e i PDF in Carte.", 'Desktop/Varie', ['Foto', 'Carte']),
    (True, 'Il desktop è un macello. Metti le foto in Foto e i PDF in Carte.', 'Desktop', ['Foto', 'Carte']),
    (True, 'Sul desktop non si trova più niente. Metti le foto in Foto e i PDF in Carte.', 'C:/Users/Marta/Desktop', ['Foto', 'Carte']),
    (True, 'Sistemami i download: le fatture in Fatture, i volantini in Volantini.', 'Download', ['Fatture', 'Volantini']),
    (False, 'Sistemami i download: le fatture in Fatture, i volantini in Volantini.', 'Desktop', ['Fatture', 'Volantini']),
    (False, "Nei Download c'è di tutto. Metti le foto in Foto e i PDF in Carte. Le cartelle nuove falle sul desktop.", 'Download', ['Foto', 'Carte']),
    (False, "Nei Download c'è di tutto. Metti le foto in Foto e i PDF in Carte. Le cartelle nuove falle sul desktop.", 'Desktop', ['Foto', 'Carte']),
    (False, 'Dei download metti le foto in una cartella Foto sul desktop e i PDF in Carte.', 'Download', ['Foto', 'Carte']),
    (True, 'Dei download metti le foto in una cartella Foto sul desktop e i PDF in una cartella Carte sul desktop.', 'Download', ['Foto', 'Carte']),
    (False, 'Dei download metti le foto in una cartella Foto sul desktop e i PDF in una cartella Carte sul desktop.', 'Desktop', ['Foto', 'Carte']),
    (False, 'Nella cartella delle bollette, sul desktop, metti quelle della luce in Luce e quelle del gas in Gas.', 'Desktop', ['Luce', 'Gas']),
    (True, 'Nella cartella delle bollette, sul desktop, metti quelle della luce in Luce e quelle del gas in Gas.', 'Desktop/Bollette', ['Luce', 'Gas']),
    (True, 'Metti le foto in Foto e i PDF in Carte.', 'Desktop/Lana', ['Foto', 'Carte'], 'C:\\Users\\Marta\\Desktop\\Lana'),
    (False, 'Metti le foto in Foto e i PDF in Carte.', 'Desktop', ['Foto', 'Carte'], 'C:\\Users\\Marta\\Desktop\\Lana'),
    (False, 'Metti le foto in Foto e i PDF in Carte.', 'Desktop/Lana', ['Foto', 'Carte']),
    (True, 'ho la cartella Università sul desktop che è un macello. mi fai una cartella per ogni materia? storia economica e inglese in una cartella Esami dati. la cartella Erasmus non la toccare. le cartelle nuove falle dentro Università', 'Desktop/Università', ['Statistica', 'Esami dati']),
    (False, 'ho la cartella Università sul desktop che è un macello. mi fai una cartella per ogni materia? la cartella Erasmus non la toccare. le cartelle nuove falle dentro Università', 'Desktop', ['Statistica', 'Esami dati']),
    (False, 'ho la cartella Università sul desktop che è un macello. mi fai una cartella per ogni materia? la cartella Erasmus non la toccare.', 'Desktop/Università/Erasmus', ['Statistica', 'Esami dati']),
    (True, "Nei Documenti, dentro la cartella Lavoro, c'è la cartella Fatture: dividile per cliente, una cartella per ognuno.", 'Documenti/Lavoro/Fatture', ['Verdolini', 'Orsini']),
    (False, "Nei Documenti, dentro la cartella Lavoro, c'è la cartella Fatture: dividile per cliente, una cartella per ognuno.", 'Documenti/Lavoro', ['Verdolini', 'Orsini']),
    (False, 'Le foto della cartella Telefono e della cartella Viaggi dividile per anno, una cartella per ogni anno.', 'Immagini/Telefono', ['2024', '2025']),
    (True, 'Nella cartella Da ordinare delle Immagini ci sono foto di anni diversi: mettile in una cartella per ogni anno.', 'Immagini/Da ordinare', ['2024', '2025']),
    (True, 'Sort my Downloads folder: photos in Photos and invoices in Invoices.', 'Download', ['Photos', 'Invoices']),
    (True, 'Move the drawings to Drawings and the photos to Photos inside the Site folder.', 'Desktop/Site', ['Drawings', 'Photos']),
    (False, 'Move the drawings to Drawings and the photos to Photos inside the Site folder.', 'Desktop', ['Drawings', 'Photos']),
    (False, 'Nella cartella Cantiere metti le ricevute in Ricevute dentro Archivio e le foto in Foto.', 'Desktop/Cantiere', ['Ricevute', 'Foto']),
    (False, 'Metti le foto in Foto e i PDF in Carte. Mettile sulla chiavetta.', 'Desktop/Lana', ['Foto', 'Carte'], 'C:\\Users\\Marta\\Desktop\\Lana'),
    (True, 'La cartella Segreteria che ho sul desktop è un macello, me la metti in ordine? Le ricevute in Ricevute, le foto in Foto.', 'Desktop/Segreteria', ['Ricevute', 'Foto']),
    (True, 'Le immagini in Immagini e i documenti in Documenti scaricati, nella cartella Scan.', 'Desktop/Scan', ['Immagini', 'Documenti scaricati']),
]
NON_ADESSO = """Nella cartella Cantiere le foto stanno in Foto e i PDF in Carte. Trovami il preventivo di Verdolini.
Di solito metto le foto in Foto e i PDF in Carte: dimmi quanti file ci sono nella cartella Cantiere.
Ho messo le foto in Foto e i PDF in Carte, controlla se ne ho dimenticato qualcuno nella cartella Cantiere.
Ho già diviso le foto in Foto e i PDF in Carte. Rinominami quelle del 2024.
Come faccio a mettere le foto in Foto e i PDF in Carte in automatico?
Perché quando metto le foto in Foto e i PDF in Carte si perdono le date?
Scrivimi una guida per la segretaria: le foto in Foto, i PDF in Carte, i fogli Excel in Conti.
Fammi un elenco dei file in Foto e di quelli in Carte.
Le foto in Foto e i PDF in Carte li ha messi mia figlia: puoi dirmi se manca qualcosa?
Copia le foto in Foto e i PDF in Carte, gli originali lasciali dove sono.
Se mettessi le foto in Foto e i PDF in Carte, quanto spazio occuperebbe ogni cartella?
Domani metterò le foto in Foto e i PDF in Carte, tu intanto dimmi quali sono doppi.
I put the photos in Photos and the PDFs in Papers last week. Which file is the biggest?
Crea le cartelle Foto, Carte e Conti dentro Cantiere, i file li sposto io.
Fai una cartella per ogni cliente, i file poi li metto dentro io.
Preparami un promemoria per mia moglie: foto in Foto, PDF in Carte, scontrini in Spese.
Mia sorella divide sempre le ricette in Dolci e Salati. Trova quella della torta di mele.
Mi spieghi come si dividono i file in cartelle per cliente?
Conviene dividere le foto in cartelle per anno?
Il collega mi ha chiesto di mettere i contratti in Contratti e le fatture in Fatture: rispondigli che lo faccio lunedì.
Le ricevute erano in Ricevute e i verbali in Verbali, adesso non le trovo più: dove sono finite?
Quanti PDF ci sono in Carte e quante foto in Foto?
In Foto ci sono le foto del cantiere e in Carte i PDF: aprimi il preventivo.
Cancella le foto doppie in Foto e i PDF vecchi in Carte.
Elenca le cartelle Foto, Carte e Conti con quanti file hanno dentro.
Rinomina le foto in Foto con la data e i PDF in Carte col nome del cliente.""".splitlines()
ADESSO = """Metti le foto in Foto, i PDF in Carte e i fogli Excel in Conti.
Mi metteresti le foto in Foto e i PDF in Carte?
Puoi spostarmi le ricevute in Ricevute e i verbali in Verbali? La cartella è Condominio, sul desktop.
Nella cartella Spartiti dividi quelli per piano in Piano e quelli per violino in Violino.
Vorrei che gli schemi andassero in Schemi e le foto in Foto.
Le foto vanno in Foto, i PDF in Carte. La cartella è Cantiere.
Mi fai una cartella per ogni cliente, coi suoi file dentro?
Fammi ordine nella cartella Bandi: i vinti in Vinti, i persi in Persi.
Nella cartella Lana metti gli schemi, cioè i PDF, in Schemi e le foto in Foto.
Sistemami i download: le fatture in Fatture, i volantini in Volantini, gli installatori in Programmi.
Mi servirebbe che le bolle finissero in Bolle e i listini in Listini, nella cartella Magazzino.
Dovresti separare i compiti di 3A in 3A e quelli di 3B in 3B.
Butto tutto nella cartella Lavoro: dividi i contratti in Contratti e le fatture in Fatture.
Di solito ci butto di tutto. Metti le foto in Foto e i PDF in Carte.
Put the photos in Photos and the PDFs in Papers, please.
Could you sort my Downloads: invoices in Invoices, installers in Programs?
Move the drawings to Drawings and the photos to Photos inside the Site folder.
foto in Foto, pdf in Carte, excel in Conti. cartella Officina sul desktop
Tutte le foto in una cartella Foto e tutti i PDF in una cartella Carte per favore.
Gli attestati dividili per persona, una cartella per ognuno.
Metti le foto in Foto e i PDF in Carte, il resto lo sistemo dopo io.
Metti le foto in Foto e i PDF in Carte, gli altri li sposto io dopo.
Metti le foto in Foto e i PDF in Carte, le note lasciale stare.
Dividile come ti sembra giusto: le foto in Foto e i PDF in Carte.
Metti le foto in Foto e i PDF in Carte. Non c'è bisogno che mi chiedi conferma.""".splitlines()


# ---- la domanda chiusa dentro a una richiesta intera: jack() mette la sua _una_riga, e qui la si copre un attimo prima
LETTURE, _intera = [], R.chat_completion


def risponde(dove, storto=None):
    """Un'AI che sa rispondere solo a «in che cartella va?». storto: {giro: {file: cartella}}, oppure {giro: None} quando non risponde."""
    LETTURE.clear()

    async def con_la_sua(*a, **k):
        finta = R._una_riga

        async def riga(messaggi, *x, **y):
            if "in che cartella va" not in messaggi[0]["content"]:
                return await finta(messaggi, *x, **y)
            LETTURE.append((messaggi[1]["content"], y.get("campo")))
            storte = (storto or {}).get(len(LETTURE), {})
            righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
            return "" if storte is None else "\n".join(f"{n} = {storte.get(f, dove.get(f, '?'))}" for n, f in righe)
        R._una_riga = riga
        return await _intera(*a, **k)
    R.chat_completion = con_la_sua


risponde({})

# ---- le regole le ha dette lui: appena vista la cartella e' fatta, prima che l'AI apra bocca
d = cartella("Falegnameria", ROBA)
r, volte = jack(FALEGNAMERIA, GUARDA, "Ho diviso tutto: 2 file in Foto, 2 in Carte e 2 in Conti. note mie.txt è rimasto lì, perché non me ne hai parlato.")
ver(com_e(d) == ROBA, "ognuno al posto suo", com_e(d))
ver(len(volte) == 2, "l'AI ha guardato la cartella e ha risposto: spostare non e' toccato a lei", len(volte))
dopo = next((x for m in volte[1] if m["role"] != "system" and ("gia' divisi l'app" in (x := str(m["content"])) or "gia' spostati l'app" in x or "non si capisce dove vanno" in x)), "")
ver("li ha gia' spostati l'app" in dopo and "2 in «Foto»" in dopo and "note mie.txt" in dopo and "pc_file_cambia" not in dopo, "e sa che cosa e' gia' fatto e che cosa resta", dopo)
ver(not PERMESSI and "Attenzione" not in r["reply"], "niente domande e niente avvisi in fondo", (PERMESSI, r["reply"]))

# ---- l'AI si mette a farle altre mosse: quelle sbagliate non passano, e in fondo e' tutto com'era
for mosse in ([("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Falegnameria", "file": ["*.pdf", "*.xlsx"], "in": "Desktop/Falegnameria/Carte"})],
              [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Falegnameria", "file": ["ore ottobre.xlsx", "materiali.xlsx"], "in": "Desktop/Falegnameria/Ore"})],
              [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Falegnameria", "file": ["armadio verdolini.jpg", "libreria.png"], "in": "Desktop/Falegnameria/Foto"})],
              [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Falegnameria", "per": "tipo"})]):
    d = cartella("Falegnameria", ROBA)
    r, volte = jack(FALEGNAMERIA, GUARDA, mosse, "Fatto, ho diviso tutto.")
    ver(com_e(d) == ROBA, f"le mosse dopo non rovinano niente: {str(mosse[0][1])[:90]}", (com_e(d), volte[-1][-3:]))

# ---- «una cartella per ogni cliente»: due letture d'accordo, da due AI diverse, e l'app le esegue
STUDIO = "Nei Documenti ho la cartella Geometra, tutta mischiata: mi fai una cartella per ogni cliente, coi suoi file dentro? Le cartelle nuove falle dentro Geometra, e le tariffe lasciale lì fuori."
SUOI = {"planimetria Verdolini.pdf": "Verdolini", "foto casa Verdolini.jpg": "Verdolini", "catasto Orsini.pdf": "Orsini", "orsini fattura.pdf": "Orsini", "Bassetti rilievo.dwg": "Bassetti", "bassetti preventivo.docx": "Bassetti", "tariffe 2026.pdf": "RESTA"}
GUARDA_G = [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Geometra"})]
d = cartella("Geometra", SUOI, DOC)
risponde(SUOI)
r, volte = jack(STUDIO, GUARDA_G, "Fatto: 2 file per ogni cliente, tariffe 2026.pdf l'ho lasciato fuori.")
ver(com_e(d) == SUOI and len(volte) == 2 and len(LETTURE) == 2, "una cartella per cliente, senza che l'AI sposti niente", (com_e(d), len(volte), len(LETTURE)))
ver(len({c for _t, c in LETTURE}) == 2, "le due letture cominciano da due AI diverse", [c for _t, c in LETTURE])

# ---- in un dubbio: si spostano i sicuri, e l'altro si dice
risponde(SUOI, {1: {"catasto Orsini.pdf": "Verdolini"}, 2: {"catasto Orsini.pdf": "Bassetti"}, 3: {"catasto Orsini.pdf": "?"}})
d = cartella("Geometra", SUOI, DOC)
r, volte = jack(STUDIO, GUARDA_G, "Fatto. Di catasto Orsini.pdf non ho capito dove va, e l'ho lasciato lì.")
dopo = next((x for m in volte[1] if m["role"] != "system" and ("gia' divisi l'app" in (x := str(m["content"])) or "gia' spostati l'app" in x or "non si capisce dove vanno" in x)), "")
ver(com_e(d) == {**SUOI, "catasto Orsini.pdf": "RESTA"} and "non si capisce dove vanno: «catasto Orsini.pdf»" in dopo, "quello in dubbio resta li', e l'AI lo sa", (com_e(d), dopo))
# ha risposto una sola delle due AI, e anche a richiederlo: un parere solo non basta, e decide l'AI come prima
risponde(SUOI, {2: None, 3: None})
d = cartella("Geometra", SUOI, DOC)
s = None
r, volte = jack(STUDIO, GUARDA_G, "Vuoi che proceda?")
ver(set(com_e(d).values()) == {"RESTA"} or "li ha gia' spostati l'app" not in str(volte[1]), "un parere solo: l'app non parte da sola", str(volte[1][-1])[-400:])
ver("DIVISI DALL\\'APP" in str(volte[1]) or "DIVISI DALL'APP" in str(volte[1]), "ma si consiglia come prima", str(volte[1][-1])[-900:])
# una delle due dice di no, e a richiederla risponde
risponde(SUOI, {2: None})
d = cartella("Geometra", SUOI, DOC)
r, volte = jack(STUDIO, GUARDA_G, "Fatto: 2 file per ogni cliente.")
ver(com_e(d) == SUOI and len(LETTURE) == 3 and len(volte) == 2, "se una dice di no si richiede, e poi si fa", (len(LETTURE), len(volte), com_e(d)))
# non e' d'accordo quasi su niente: nemmeno il resto e' sicuro
storte = {f: "Verdolini" for f in SUOI}
risponde(SUOI, {2: storte, 3: {f: "?" for f in SUOI}})
d = cartella("Geometra", SUOI, DOC)
r, volte = jack(STUDIO, GUARDA_G, "Vuoi che proceda?")
ver("li ha gia' spostati l'app" not in str(volte[1]), "d'accordo su meno della meta': non parte da sola", str(volte[1][-1])[-500:])

# ---- l'eccezione che non si e' capita: due letture uguali possono sbagliare insieme, e l'app non parte
LANA = ("Nella cartella Lana, sul desktop, metti gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cose del corredino però le voglio per conto loro in Corredino, che siano schemi o foto non importa.")
risponde({"berretto.pdf": "Schemi", "berretto.jpg": "Foto", "coperta.pdf": "Schemi", "coperta.jpg": "Foto"})
d = cartella("Lana", ["berretto.pdf", "berretto.jpg", "coperta.pdf", "coperta.jpg"])
r, volte = jack(LANA, [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Lana"})], "Quali sono le cose del corredino?")
ver("li ha gia' spostati l'app" not in str(volte), "un'eccezione oscura: decide chi legge", str(volte[-1][-1])[-300:])

# ---- «fammi vedere prima»: niente si muove, nemmeno se l'AI ci prova; e quando dice di si' si fa
for frase in (" Prima però fammi vedere come li divideresti.", " Non spostare ancora niente, dimmi solo come verrebbe.", " Aspetta il mio ok prima di farlo."):
    risponde({})
    d = cartella("Falegnameria", ROBA)
    detto = "Ecco come li dividerei: in Foto armadio verdolini.jpg e libreria.png, in Carte i due PDF, in Conti i due fogli Excel. Va bene così?"
    r, volte = jack(FALEGNAMERIA + frase, GUARDA, detto)
    ver(set(com_e(d).values()) == {"RESTA"} and not spostate(), f"non si sposta niente:{frase}", (com_e(d), r["reply"]))
    ver("COME VERREBBE" in str(volte[1]) and "- Conti: «materiali.xlsx», «ore ottobre.xlsx»" in str(volte[1]) and "Falle tutte insieme" not in str(volte[1]) and '"azione": "sposta"' not in str(volte[1][-1]["content"]), "l'AI ha la divisione da mostrare, senza chiamate", str(volte[1][-1])[-900:])
    ver(len(volte) == 2 and r["reply"].startswith("Ecco come"), "e la sua proposta e' la risposta", (len(volte), r["reply"]))
    prima = [{"role": "user", "content": FALEGNAMERIA + frase}, {"role": "assistant", "content": detto}]
    for si in ("sì, procedi", "ok", "va bene, spostali"):
        d = cartella("Falegnameria", ROBA)
        r, volte = jack(si, GUARDA, "Fatto: 2 in Foto, 2 in Carte, 2 in Conti.", prima=prima)
        ver(com_e(d) == ROBA, f"dopo «{si}» si fa", com_e(d))
    d = cartella("Falegnameria", ROBA)
    r, volte = jack("e le note dove vanno?", GUARDA, "Le note le lascerei fuori. Procedo?", prima=prima)
    ver(set(com_e(d).values()) == {"RESTA"}, "un'altra domanda non e' un si'", com_e(d))
d = cartella("Falegnameria", ROBA)
r, volte = jack(FALEGNAMERIA + " Fammi vedere prima dove metti ogni file.", GUARDA, [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Falegnameria", "file": ["*.pdf"], "in": "Desktop/Falegnameria/Carte"})], "Ecco come verrebbe: … Va bene?")
ver(set(com_e(d).values()) == {"RESTA"} and any("NON SPOSTATO: l'utente ha detto che vuole vedere prima" in str(m.get("content")) for m in volte[-1]), "l'AI ci prova lo stesso: si ferma", str(volte[-1][-2:])[:500])

# ---- quando non e' il caso
CASI = {
    "in modo piano": {"modo": "piano"}, "fermato con Esc": {"schermo_fermato": True}, "ha detto di no": {"detto_no": True}, "senza lo strumento": {"nomi_attivi": "pc_file_leggi"},
}
for perche, altro in {**CASI, "si puo'": {}}.items():
    cartella("Falegnameria", ROBA)
    s = stato(FALEGNAMERIA)
    leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
    s.update(altro)
    fai = R.al_posto_suo.subito(s)
    ver(bool(fai and fai[1].get("azione") == "sposta") == (perche == "si puo'"), f"parte da sola? {perche}", fai)
for frase in ("Rinomina le foto con la data davanti, e poi ", "Fammi una copia di tutto sulla chiavetta. Poi "):
    cartella("Falegnameria", ROBA)
    s = stato(frase + FALEGNAMERIA)
    leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
    ver(R.al_posto_suo.subito(s) is None, f"prima c'e' altro da fare: «{frase}…»")

# ---- il permesso e' quello di sempre: se dice di no non si sposta niente, e non si riprova
d = cartella("Falegnameria", ROBA)
RISPOSTA[0] = "L'utente NON ha dato il permesso."
s = stato(FALEGNAMERIA, modo="chiedi")
leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
messaggio = R.al_posto_suo.messaggio(s, R.al_posto_suo.subito(s))
import json  # noqa: E402
for c in messaggio["tool_calls"]:
    usa(s, c["function"]["name"], **json.loads(c["function"]["arguments"]))
ver(len(messaggio["tool_calls"]) == 3 and set(com_e(d).values()) == {"RESTA"} and len(PERMESSI) >= 1, "il permesso si chiede come sempre", (len(PERMESSI), com_e(d)))
ver(D.nota(s) == "" and D.adesso(s) == [], "e non si dice che e' fatto, ne' si riprova", D.nota(s))
RISPOSTA[0] = ""

# ---- «annulla» rimette tutto
d = cartella("Falegnameria", ROBA)
risponde({})
jack(FALEGNAMERIA, GUARDA, "Fatto.")
ver(com_e(d) == ROBA, "prima li ha divisi", com_e(d))
for _ in range(3):
    jack("annulla", [("pc_file_cambia", {"azione": "annulla"})], "Rimesso com'era.", prima=[{"role": "user", "content": FALEGNAMERIA}, {"role": "assistant", "content": "Fatto."}])
ver(set(com_e(d).values()) == {"RESTA"}, "«annulla» rimette i file com'erano", com_e(d))

# ---- riguardare la cartella dopo non rifa' i conti da capo
risponde(SUOI)
cartella("Geometra", SUOI, DOC)
_vera = R._una_riga


async def sua(messaggi, *a, **k):
    righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
    return "\n".join(f"{n} = {SUOI[f]}" for n, f in righe)
R._una_riga = sua
s = stato(STUDIO)
leggi(s, azione="elenca", cartella="Documenti/Geometra")
R._una_riga = _vera
prima = dict(s["in_ordine"])
r = leggi(s, azione="elenca", cartella="Documenti/Geometra")
ver(s["in_ordine"]["fermi"] == ["tariffe 2026.pdf"] and s["in_ordine"]["va_in"] == prima["va_in"] and s["in_ordine"]["con_regole"] and "Restano da spostare" in r, "riguardandola la decisione resta", (r[-400:], s["in_ordine"]))
for c in json.loads(json.dumps(R.al_posto_suo.messaggio(s, R.al_posto_suo.subito(s))["tool_calls"])):
    usa(s, c["function"]["name"], **json.loads(c["function"]["arguments"]))
r = leggi(s, azione="elenca", cartella="Documenti/Geometra")
ver("Restano da spostare" not in r and O.manca(s, "Fatto.") == "" and R.al_posto_suo.subito(s) is None, "e alla fine non c'e' piu' niente da fare", r[-300:])

# ---- in un lavoro a tappe, solo nella tappa che lo chiede
TAPPE = {"tutte": [{"fai": "Guarda che cosa c'è nella cartella Falegnameria", "stato": "da fare", "riga": ""}, {"fai": "Metti le foto in Foto, i PDF in Carte e i fogli Excel in Conti", "stato": "da fare", "riga": ""}, {"fai": "Scrivi in un file quante foto ci sono", "stato": "da fare", "riga": ""}]}
for ora, parte in ((0, False), (1, True)):
    cartella("Falegnameria", ROBA)
    s = stato(FALEGNAMERIA, tappe={**TAPPE, "ora": ora, "chiesto": FALEGNAMERIA, "letti": []}, richiesta_intera=FALEGNAMERIA, tappa_guardata=ora)
    s["chiesto"] = TAPPE["tutte"][ora]["fai"]
    leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
    ver(bool(R.al_posto_suo.subito(s)) is parte, f"tappa {ora + 1}: {'adesso' if parte else 'non ancora'}")

# ---- dodici cartelle: tutte insieme, in un giro solo; e un file che aveva gia' toccato lei non ferma gli altri
MESTIERI = {f"{m} {n}.pdf": m.capitalize() for m in "tetti infissi pavimenti bagni impianti facciate scale cancelli ringhiere cucine soffitti cantine".split() for n in ("uno", "due")}
d = cartella("Preventivi", MESTIERI)
detto = "Nella cartella Preventivi metti " + ", ".join(f"i preventivi {m} in {m.capitalize()}" for m in dict.fromkeys(f.split()[0] for f in MESTIERI)) + "."
risponde(MESTIERI)
r, volte = jack(detto, [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Preventivi", "file": ["tetti uno.pdf"], "in": "Desktop/Preventivi/Tetti"}), ("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Preventivi"})], "Fatto: 2 per ognuna.")
ver(com_e(d) == MESTIERI and len(volte) == 2, "dodici cartelle in un giro", (com_e(d), len(volte)))

# ---- guarda la cartella sbagliata: quello che c'e' li' non si tocca
for frase, dove_guarda, giusta in ((FALEGNAMERIA, "Desktop", False), (FALEGNAMERIA, "Desktop/Falegnameria", True), (FALEGNAMERIA.replace("Falegnameria", "Officina"), "Desktop/Falegnameria", False),
                                   ("Sul desktop non si trova più niente. Metti le foto in Foto e i PDF in Carte, sempre lì.", "Desktop", True)):
    d = cartella("Falegnameria", ROBA)
    for n in ("tramonto.jpg", "bolletta.pdf", "listino vecchio.pdf"):
        (SC / n).write_text("x", encoding="utf-8")
    s = stato(frase)
    leggi(s, azione="elenca", cartella=dove_guarda)
    fai = R.al_posto_suo.subito(s)
    ver(bool(fai and fai[1].get("azione") == "sposta") == giusta, f"davanti c'e' {dove_guarda}: {'si divide' if giusta else 'non e quella'}", (frase[:80], fai))
for giusto, detto, li, arrivi, *aperta in CARTELLE:
    ver(D.quella_chiesta(detto, li, arrivi, *aperta) == giusto, f"{'e quella' if giusto else 'non e quella'}: {li} | {detto[:90]}")

# ---- racconta come fa di solito, o le ha gia' divise, o i file li sposta lui: guardando la cartella non parte niente
for frase in NON_ADESSO:
    d = cartella("Cantiere", ROBA)
    s = stato(frase)
    leggi(s, azione="elenca", cartella="Desktop/Cantiere")
    fai = R.al_posto_suo.subito(s)
    ver(not (fai and fai[1].get("azione") == "sposta"), f"non l'ha chiesto: «{frase[:90]}»", fai)
for frase in ADESSO:
    ver(L.la_ordina(frase), f"l'ha chiesto: «{frase[:90]}»")

# ---- «annulla», «e quanti sono?»: dopo averli divisi non si ricomincia da capo
for frase, ricomincia in (("annulla", False), ("no, rimettili com'erano", False), ("quanti sono in tutto?", False), ("sì ma le foto no", False), ("sì, procedi", True), ("ok", True)):
    d = cartella("Falegnameria", ROBA)
    s = stato(frase, prima=[{"role": "user", "content": FALEGNAMERIA}, {"role": "assistant", "content": "Procedo?"}])
    leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
    fai = R.al_posto_suo.subito(s)
    ver(bool(fai and fai[1].get("azione") == "sposta") == ricomincia, f"dopo «{frase}» {'si fa' if ricomincia else 'no'}", fai)

# ---- la parola giusta, e non l'inizio di un'altra; e chi va bene per due non e' sicuro
detto = "Nella cartella Ufficio metti i conti in Conti, i certificati in Certificati e i PDF in Carte."
r = O.dividi(detto, ["conto gas.txt", "contratto Verdolini.docx", "certificato.pdf", "listino.pdf"])
ver(set(r["sicuri"]) == {"conto gas.txt"} and "listino.pdf" in r["deboli"], "«contratto» non e' «conti», un certificato in PDF va bene per due, e un PDF qualunque potrebbe essere un certificato", r)
for detto, file, sicuri in (
        ("Metti i contratti firmati in Archivio e le bolle in Bolle.", ["contratto Verdolini.pdf", "contratto firmato Orsini.pdf", "bolla 12.pdf"], {"contratto firmato Orsini.pdf", "bolla 12.pdf"}),   # «firmati» dal nome non si vede
        ("Metti le foto del matrimonio di Elena in Matrimonio e i video in Video.", ["matrimonio 3.jpg", "matrimonio elena 1.jpg", "torta.mp4"], {"matrimonio elena 1.jpg", "torta.mp4"}),
        ("Mi servirebbe che le bolle finissero in Bolle e i listini in Listini.", ["bolla 3.pdf", "listino.pdf"], {"bolla 3.pdf", "listino.pdf"}),   # quello che sta prima non stringe
        ("Le foto del cantiere in Foto e i PDF in Carte.", ["scavo.jpg", "piano.pdf"], {"scavo.jpg", "piano.pdf"}),
        ("Gli attestati in Attestati, i PDF in Carte e le foto in Foto.", ["corso.pdf", "listino.pdf", "gruppo.jpg"], set()),   # nessuno si chiama attestato: potrebbe esserlo uno di questi
        ("Metti gli spartiti in Spartiti e i testi in Testi. La lista dei concerti mi serve a portata di mano.", ["spartito ave.pdf", "testo inno.docx", "lista concerti testi.docx"], {"spartito ave.pdf", "testo inno.docx"}),
        ("Le ricevute in Ricevute, il resto in Varie.", ["ricevuta gas.pdf", "gita.jpg", "scan0021.pdf"], {"ricevuta gas.pdf"}),   # «scan0021.pdf» puo' essere una ricevuta: il resto si vede da fuori solo se il criterio e' il tipo
        ("Le foto in Foto, il resto in Varie.", ["ricevuta gas.pdf", "gita.jpg", "scan0021.pdf"], {"ricevuta gas.pdf", "gita.jpg", "scan0021.pdf"}),
        ("Tutto quello che riguarda Orsini in Orsini, le foto in Foto.", ["orsini tetto.jpg", "gatto.jpg"], {"orsini tetto.jpg", "gatto.jpg"}),
        ("Put the signed contracts in Archive and the photos in Photos.", ["contract Bassetti.pdf", "signed contract Orsini.pdf", "roof.jpg"], {"signed contract Orsini.pdf"})):
    r = O.dividi(detto, file, cartella="Desktop/Cantiere")
    ver(set(r["sicuri"]) == sicuri, f"sicuri: {detto[:90]}", r)
r = O.dividi("Gli schemi, cioè i PDF, in Schemi e le foto in Foto. Le cartelle nuove falle dentro Lana.", ["schema nuovo.pdf", "foto nuova.jpg"], cartella="Desktop/Lana")
ver(r["piano"] == {"Schemi": ["schema nuovo.pdf"], "Foto": ["foto nuova.jpg"]}, "«le cartelle nuove falle dentro Lana» non dice niente di «schema nuovo.pdf»", r)

# ---- «fammi vedere prima», detto in tanti modi; e quando invece va fatto subito
PRIMA = """Nella cartella Lana dividi gli schemi e le foto, ma fammi vedere prima come li divideresti.
Metti in ordine la cartella Cantiere. Prima di spostare qualcosa dimmi che cartelle vuoi fare.
Mostrami prima l'elenco di dove metteresti ogni file, poi decido io.
Vorrei dividere le foto per anno: non spostare ancora niente, dimmi solo come verrebbero.
Proponimi una divisione in cartelle per la roba che c'è in Download.
Come li divideresti i file della cartella Scuola?
Che cartelle faresti per mettere in ordine i documenti?
Dammi un'idea di come organizzare la cartella Ricette, in cartelle per tipo.
Dividili per cliente, però aspetta il mio ok prima di farlo.
Le ricevute in Ricevute e i contratti in Contratti. Chiedimi prima di muovere qualcosa.
Per ora dimmi solo dove andrebbero, poi vediamo.
Suggeriscimi una suddivisione per le foto del catalogo.
Fammi una proposta di divisione per la cartella Condominio.
Prima vorrei vedere la lista, e se mi va bene li sposti.
Dividi gli spartiti per strumento, ma prima fammi vedere cosa metti in ogni cartella
non toccarli ancora: fammi solo vedere come verrebbe
Prima che li sposti fammi vedere l'elenco
Vorrei controllare prima io dove li metti
Smista le bolle per fornitore. Non spostare niente finché non te lo dico io.
Mandami prima lo schema delle cartelle
Se mi piace poi li sposti: fammi vedere le cartelle che faresti
Sort my Downloads folder into subfolders, but show me the plan first.
How would you organise the photos in this folder?
Don't move anything yet, just tell me which folders you'd make
Split the invoices by client. Ask me before moving them.
Propose a folder structure for my recipes
Zeig mir zuerst, wie du die Dateien sortieren würdest.
Montre-moi d'abord comment tu rangerais les fichiers.
¿Cómo organizarías las fotos? No muevas nada todavía
Mostra-me primeiro como ficaria
Metti le foto in Foto e i PDF in Carte. Ancora non toccare niente.
Metti le foto in Foto e i PDF in Carte. Me lo fai vedere prima?
Metti le foto in Foto e i PDF in Carte. Fammi prima un riepilogo, poi vediamo.
Non voglio che sposti niente adesso, voglio solo capire come verrebbe.
Metti le foto in Foto e i PDF in Carte. Per adesso guardaci e basta.
Metti le foto in Foto e i PDF in Carte. Poi decido io se farlo.
Dividi le foto per anno, ma fai una prova senza spostare davvero.
Per ora niente spostamenti, solo l'elenco.
Fammi capire prima come verrebbe.
Simulamelo prima.
Solo dimmi, non fare.
Niente spostamenti finché non ho visto.
Guarda e dimmi, poi ci penso.
Dividili per cliente. Non farlo senza chiedermi conferma.
Non spostare niente senza chiedermi conferma.""".splitlines()
SUBITO = """Nella cartella Cantiere metti prima le foto in Foto, poi i PDF in Carte.
Dividi le foto per anno e alla fine fammi vedere com'è venuta la cartella.
Dividile per cliente e dimmi quanti file hai messo in ognuna.
Metti in ordine la cartella Scuola prima di Natale, le verifiche in Verifiche e le circolari in Circolari.
Le foto di prima del 2020 in Vecchie, le altre in Nuove.
Se non sai dove va qualcosa chiedimi, il resto dividilo tu: foto in Foto, video in Video.
Le proposte in Proposte e i preventivi in Preventivi.
Quando hai finito mostrami la cartella.
Non spostare la cartella Mercatino, gli schemi invece in Schemi e le foto in Foto.
Senza toccare la cartella Verdolini, dividi gli altri per mese.
Dividi i file per cliente come faresti tu, basta che si capisca.
Mettili in ordine per anno, e se hai dubbi chiedimi prima di spostare quelli.
Prima dimmi quanti sono, poi dividili per tipo.
Prima fammi vedere cosa c'è dentro, poi dividi tutto per anno.
Dividi le bollette per anno e preparami una bozza di lettera per l'amministratore.
Gli spartiti per piano in Piano, quelli per violino in Violino.
Sposta le foto in Foto prima che arrivi mio marito.
Fai due cartelle, Prima e Dopo, e dividi le foto del cantiere.
Le prenotazioni con conferma in Confermate, quelle senza in Da confermare.
Dividili in cartelle per materia, poi dimmi solo quanti ne hai spostati.
Mettimi le ricevute in Ricevute, le foto in Foto, e poi decido io se buttare i video.
Dividi le foto in Belle e Da buttare, senza spostare niente fuori da Vacanze.
Sort the photos by year and tell me how many there are in each folder.
Put the invoices in Invoices and the contracts in Contracts. First come the photos, then the rest.
Move the PDFs to Papers, and show me the folder when you're done.
If you're not sure ask me first, the rest just move it.
Sortiere die Fotos nach Jahr und sag mir, wie viele es sind.
Range les photos par année et dis-moi combien il y en a.
Ordena las fotos por año y dime cuántas hay.
Mi fai una cartella per ogni materia, coi suoi file dentro? Le cartelle nuove falle dentro Università.
sì sì, sposta tutto come ho detto
Metti le foto in Foto e i PDF in Carte. Non c'è bisogno che mi chiedi conferma.
Dividili per cliente. Non serve che mi chiedi prima.
Dividili per cliente e non chiedermi conferma.
Dividili per cliente, senza chiedermi conferma.
Dividili per cliente, non serve che aspetti il mio ok.
Per ora non toccare la cartella Mercatino, gli schemi invece in Schemi e le foto in Foto.
Metti le foto in Foto e i PDF in Carte, alle note poi ci penso.
Dividi le foto in Belle e Brutte, niente spostamenti fuori da Vacanze.
Non voglio che sposti la cartella Verdolini, gli altri dividili per mese.""".splitlines()
for frase in PRIMA:
    ver(L.vuole_vederla_prima(frase), f"la vuole vedere prima: «{frase[:80]}»")
for frase in (*SUBITO, "", None, 7, [], "«fammi vedere prima»"):
    ver(not L.vuole_vederla_prima(frase), f"si fa subito: «{str(frase)[:80]}»")

# ---- non l'ha chiesto adesso: l'app non sposta niente e non prepara chiamate, che poi farebbe lei quando l'AI risponde senza averle fatte (27/12/2026)
PROPOSTA = "Ecco come li dividerei: in Foto armadio verdolini.jpg e libreria.png, in Carte i due PDF, in Conti i due fogli Excel. Va bene così?"
PDF_IN_CARTE = {"azione": "sposta", "cartella": "Desktop/Falegnameria", "file": ["*.pdf"], "in": "Desktop/Falegnameria/Carte"}
NON_ORA = """Nella cartella Cantiere, sul desktop, devo mettere le foto in Foto e i PDF in Carte, lo faccio domani con calma. Tu intanto dimmi quanti file ci sono.
Nella cartella Cantiere, sul desktop, come faccio a mettere le foto in Foto e i PDF in Carte? Spiegamelo, che lo voglio fare io.
Nella cartella Cantiere, sul desktop, secondo te ha senso mettere le foto in Foto e i PDF in Carte?
Nella cartella Cantiere, sul desktop, la segretaria lunedì deve mettere le foto in Foto e i PDF in Carte. Scrivimi due righe da lasciarle.
Nella cartella Cantiere, sul desktop, metti le foto in Foto e i PDF in Carte... anzi no, lascia stare.
Nella cartella Cantiere, sul desktop, metti le foto in Foto e i PDF in Carte. Anzi no aspetta, lascia perdere.
Nella cartella Cantiere, sul desktop, metti le foto in Foto e i PDF in Carte, anzi niente, come non detto.
Nella cartella Cantiere, sul desktop, metti le foto in Foto e i PDF in Carte. Ripensandoci no, lascia tutto com'è.
Nella cartella Cantiere, sul desktop, metti le foto in Foto, anzi in Immagini, e i PDF in Carte.""".splitlines()


def promesse(s):
    """Gli spostamenti che l'app farebbe da sola, quando l'AI chiude senza averli fatti."""
    return [c for c in s.get("da_fare_lei") or [] if c[1].get("azione") == "sposta"]


def sposta(fai):
    return bool(fai and fai[1].get("azione") == "sposta")


risponde({})
for coda in (" Ancora non toccare niente.", " Me lo fai vedere prima?"):
    d = cartella("Falegnameria", ROBA)
    r, volte = jack(FALEGNAMERIA + coda, GUARDA, PROPOSTA)
    ver(set(com_e(d).values()) == {"RESTA"} and not spostate() and "COME VERREBBE" in str(volte[1]), f"non si sposta niente, e la divisione e' da mostrare:{coda}", (com_e(d), r["reply"]))
prima = [{"role": "user", "content": FALEGNAMERIA + " Prima però fammi vedere come li divideresti."}, {"role": "assistant", "content": PROPOSTA}]
for detto in ("ok grazie, ci penso", "ok, ti faccio sapere", "va bene, lo facciamo un'altra volta", "perfetto, per ora lascia stare"):
    d = cartella("Falegnameria", ROBA)
    r, volte = jack(detto, GUARDA, "Va bene, fammi sapere.", prima=prima)
    ver(set(com_e(d).values()) == {"RESTA"} and not spostate(), f"dopo la proposta «{detto}» non e' un si'", (com_e(d), r["reply"]))
d = cartella("Falegnameria", ROBA)
jack("ok grazie", GUARDA, "Fatto: 2 in Foto, 2 in Carte, 2 in Conti.", prima=prima)
ver(com_e(d) == ROBA, "dopo «ok grazie» si fa", com_e(d))
for detto, prima_ in (("ok grazie, ci penso", prima), (FALEGNAMERIA + " Anzi no, lascia stare.", ())):
    d = cartella("Falegnameria", ROBA)
    r, volte = jack(detto, GUARDA, [("pc_file_cambia", PDF_IN_CARTE)], "Va bene, è rimasto tutto com'era.", prima=list(prima_))
    ver(set(com_e(d).values()) == {"RESTA"} and any("NON SPOSTATO: l'utente ha detto di lasciar stare" in str(m.get("content")) for m in volte[-1]), f"ha detto di no, e l'AI ci prova lo stesso: si ferma: «{detto[-30:]}»", str(volte[-1][-2:])[:500])
for detto in (FALEGNAMERIA[:-1] + "... anzi no, lascia stare.", "Sul desktop c'è la cartella Falegnameria: devo mettere le foto in Foto, i PDF in Carte e i fogli Excel in Conti, lo faccio domani con calma. Tu intanto dimmi quanti file ci sono."):
    d = cartella("Falegnameria", ROBA)
    r, volte = jack(detto, GUARDA, "Va bene.")
    ver(set(com_e(d).values()) == {"RESTA"} and not spostate(), f"non l'ha chiesto adesso: niente si muove, nemmeno in fondo: «{detto[-45:]}»", (com_e(d), r["reply"]))
d = cartella("Falegnameria", ROBA)
r, volte = jack(FALEGNAMERIA + " Non c'è bisogno che mi chiedi conferma.", GUARDA, "Fatto.")
ver(com_e(d) == ROBA and len(volte) == 2 and "li ha gia' spostati l'app" in str(volte[1][-1]["content"]), "«non c'è bisogno che mi chiedi conferma»: si fa subito", (com_e(d), len(volte)))

for frase in NON_ORA:
    cartella("Cantiere", ROBA)
    s = stato(frase)
    r = leggi(s, azione="elenca", cartella="Desktop/Cantiere")
    ver(not promesse(s) and '"azione": "sposta"' not in r and "COME VERREBBE" not in r and not s.get("da_dividere") and not sposta(R.al_posto_suo.subito(s)) and not sposta(R.al_posto_suo.chiamata(s, "", "Va bene.")),
        f"niente chiamate pronte: «{frase[35:125]}»", (promesse(s), r[-300:]))
cartella("Cantiere", ROBA)
s = stato("Nella cartella Cantiere, sul desktop, metti le foto in Foto e i PDF in Carte.")
r = leggi(s, azione="elenca", cartella="Desktop/Cantiere")
ver(bool(promesse(s)) and '"azione": "sposta"' in r and sposta(R.al_posto_suo.subito(s)), "detto chiaro, nella stessa cartella, le chiamate ci sono e l'app parte", (promesse(s), r[-300:]))
prima = [{"role": "user", "content": FALEGNAMERIA}, {"role": "assistant", "content": "Procedo?"}]
for frase, si_fa in (("ok grazie, ci penso", False), ("ok, ti faccio sapere", False), ("va bene, lo facciamo un'altra volta", False), ("perfetto, per ora lascia stare", False), ("ok, forse", False), ("e le note dove vanno?", False), ("sì ma le foto no", False),
                     ("ok grazie", True), ("ok procedi", True), ("sì, fallo", True)):
    cartella("Falegnameria", ROBA)
    s = stato(frase, prima=prima)
    leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
    ver(bool(promesse(s)) == si_fa and sposta(R.al_posto_suo.subito(s)) == si_fa, f"dopo «Procedo?», «{frase}»: {'si fa' if si_fa else 'niente chiamate pronte'}", promesse(s))
cartella("Falegnameria", ROBA)
s = stato("Falegnameria, sul desktop", prima=[{"role": "user", "content": "Metti le foto in Foto, i PDF in Carte e i fogli Excel in Conti."}, {"role": "assistant", "content": "In quale cartella li trovo?"}])
leggi(s, azione="elenca", cartella="Desktop/Falegnameria")
ver(bool(promesse(s)), "la risposta a una domanda di Jack lascia le chiamate pronte, come prima", s.get("da_fare_lei"))

s = {"chiesto": FALEGNAMERIA + " Anzi no, lascia stare."}
no = D.ferma(s, PDF_IN_CARTE)
ver(no.startswith("NON SPOSTATO: l'utente ha detto di lasciar stare") and "ripeti la stessa chiamata: questa volta passa" in no and D.ferma(s, PDF_IN_CARTE) == "", "«lascia stare» ferma l'AI una volta sola: rifatta uguale passa", no)
for coda in (" Le note lasciale stare.", " Ma lascia stare le note.", " Anzi no, le note lasciale lì.", " Per i video lascia stare.", " Non toccare niente altro.", " Non c'è bisogno che mi chiedi conferma.", " Il resto lo sistemo dopo io.",
             " Anzi no, lascia stare. Sposta invece solo i PDF in Carte."):
    ver(D.ferma({"chiesto": FALEGNAMERIA + coda}, PDF_IN_CARTE) == "" and not L.lascia_stare({"chiesto": FALEGNAMERIA + coda}), f"parla di una cosa sola, o da' il via: l'AI non si ferma:{coda}")
ver(not L.la_ordina(FALEGNAMERIA + " Anzi no, lascia stare. Sposta invece solo i PDF in Carte.") and L.lascia_stare({"chiesto": FALEGNAMERIA + " Anzi no, lascia stare, ci penso io."}), "si corregge: l'app non fa niente da sola, e lo fa l'AI")
s = {"chiesto": FALEGNAMERIA + " Anzi no, lascia stare.", "da_dividere": {"cartella": "Desktop/Falegnameria"}}
ver(D.o_la_fa_vedere(s, "x") == "" and "da_dividere" not in s, "ci ha ripensato: sotto l'elenco non si scrive niente, e la cartella non resta «da dividere»", s)
ver(D.o_la_fa_vedere({"chiesto": "Devo mettere le foto in Foto e i PDF in Carte, lo faccio domani con calma. Tu intanto dimmi quanti sono."}, "x") == "", "lo fa lui domani: niente chiamate pronte")
s = {"chiesto": "Secondo te ha senso fare una cartella per ogni cliente?", "da_dividere": {"cartella": "Desktop/Falegnameria"}}
ver(D.o_la_fa_vedere(s, "") == "" and "da_dividere" not in s, "chiede un parere: la cartella non resta «da dividere» nemmeno se sotto l'elenco non c'era niente", s)
s = {"chiesto": FALEGNAMERIA, "da_dividere": {"cartella": "Desktop/Falegnameria"}}
ver(D.o_la_fa_vedere(s, "") == "" and D.o_la_fa_vedere(s, "x") == "x" and "da_dividere" in s, "detto chiaro resta «da dividere», come prima", s)
for storto in ("anzi no " * 2500, "ci penso " * 2200, "non voglio che li " * 1100, "ancora non toccare " * 1000, "lascia stare, " * 1400, "no, " * 5000, "poi decido io se " * 1100, "non c'è bisogno che mi " * 800, "la segretaria deve " * 1000, "domani " * 2800, "secondo te " * 1800):
    t = time.process_time()
    L.vuole_vederla_prima(storto), L.la_ordina(storto), L.aspetta({"chiesto": storto}), L.non_adesso({"chiesto": storto}), L.lascia_stare({"chiesto": storto})
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:20]!r}", round(time.process_time() - t, 2))

# ---- testi enormi, e dati storti
for storto in ("la cartella Lana " * 400, "Foto " * 1200, "in Foto, " * 700, "sul desktop " * 500, "cartella " * 700, "nella cartella delle " * 300, "«" * 6000, "metti i " * 800, "a, " * 2000, "le foto e i PDF e " * 330, "che le " * 900, "Il Lo La " * 700):
    t = time.process_time()
    D.quella_chiesta(storto, "Desktop/Lana", ["Foto", "Carte"]), L.la_ordina(storto), O.dividi(storto, ["foto lana.jpg", "carta.pdf"], cartella="Desktop/Lana"), L.subito({"chiesto": storto, "user_message": storto}, ["Foto"])
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:24]!r}", round(time.process_time() - t, 2))
for storto in ("prima " * 3000, "fammi vedere " * 1500, "come li divideresti " * 900, "dimmi dove " * 2000, "a " * 9000, "non spostare " * 1500, "«" * 9000, "show me the " * 1800, "se non " * 3000, "x" * 20000, "prima di spostare i file di " * 700):
    t = time.process_time()
    L.vuole_vederla_prima(storto), L._PRIMA_ALTRO.search(storto[:6000]), L._VIA_LIBERA.match(storto)
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:20]!r}", round(time.process_time() - t, 2))
for storto in ({}, {"in_ordine": {}}, {"in_ordine": None}, {"in_ordine": {"sicuri": ["a"], "con_regole": True}, "nomi_attivi": None}):
    ver(D.adesso(storto) == [] and D.nota(storto) == "", f"dati storti: {storto}")
ver(D.o_la_fa_vedere({"chiesto": FALEGNAMERIA}, "x") == "x" and D.o_la_fa_vedere({}, "") == "" and D.ferma({"chiesto": FALEGNAMERIA}, {}) == "", "senza «prima» il testo resta quello")
# ---- chiesto con gentilezza (27/12/2026, con un'AI vera: «vorrei lì dentro una cartella per ogni negozio», e l'app, che sapeva gia' dove andavano, non li ha spostati)
SI = """Vorrei lì dentro una cartella per ogni negozio, coi suoi resoconti
Mi servirebbe, sempre lì, una cartella per ogni cliente
Mi servirebbe nella cartella Bolle una cartella per ogni fornitore, con dentro le sue
Avrei bisogno che ogni cliente avesse la sua cartella
Vorrei che ogni negozio avesse la sua cartella, con dentro i suoi resoconti
Mi farebbe una cartella per ogni inquilino?
Potrebbe farmi una cartella per ogni inquilino, coi suoi contratti
Mi faccia una cartella per ogni inquilino
Può dividermeli per cliente?
Me li può mettere in una cartella per cliente?
Li vorrei divisi per anno
Li vorrei in cartelle separate, una per cliente
Mi piacerebbe avere tutto diviso per anno
Ci vorrebbe una cartella per ogni cantiere, coi suoi documenti
Mi serve che ogni operaio abbia la sua cartella con i suoi attestati
Ogni negozio deve avere la sua cartella, coi suoi resoconti
Le chiederei di farmi una cartella per ogni negozio
Vorrei, se possibile, una cartella per ogni negozio
Dovresti farmi una cartella per ogni negozio
Voglio ogni ricevuta nella cartella del suo negozio""".split("\n")
NO = """Vorrei sapere se ha senso una cartella per ogni negozio
Vorrei capire come fare una cartella per ogni negozio
Vorrei una cartella per ogni negozio, ma la faccio io
Ho una cartella per ogni negozio, trovami i resoconti di Tufo
C'è una cartella per ogni negozio e vorrei sapere quanti file ci sono
Vorrei aprire la cartella dei negozi
Vorrei l'elenco dei file della cartella Negozi
Vorrei stampare la cartella per ogni negozio
Vorrei una cartella di lavoro Excel per ogni negozio
Ogni negozio ha la sua cartella, dimmi quale pesa di più
Mi farebbe un elenco delle cartelle?
Un giorno vorrei una cartella per ogni negozio, per adesso dimmi quanti sono""".split("\n")
for frase in SI:
    ver(L.la_ordina(frase), f"e' un ordine: {frase}")
for frase in NO:
    ver(not L.la_ordina(frase), f"non e' un ordine: {frase}")
fine()
