"""Il libretto trovato si apre subito (1/1/2027): «AL 07 che vuol dire?», il PDF giusto trovato e mai aperto, e una risposta a memoria."""
import casa_finta
from casa_finta import DOC, DOWN, fine, jack, pulita, ver

from app import documenti, trovato_e_letto

LIBRETTO = ("STUFA FIAMMELLA 9\nLibretto d'uso\n\nAL 05 - PELLET FINITO\nRiempire il serbatoio e tenere premuto il tasto 3.\n\nAL 07 - SCARICO DEI FUMI OSTRUITO\nI fumi non escono dalla stufa.\n"
            "Staccare la spina e aspettare 45 minuti. Svuotare il cassetto della cenere e pulire il braciere.\nPoi tenere premuto il tasto 3 per cinque secondi.\nSe torna, chiamare il tecnico.\n")
CHIEDE = "Stamattina la stufa non parte più e sul display lampeggia AL 07. Il libretto l'ho scaricato, è un PDF e sta nei Download. Mi dici che vuol dire e che cosa posso fare io prima di chiamare il tecnico?"
CERCA = lambda dove, cosa: [("pc_file_leggi", {"azione": "cerca", "cartella": dove, "cerca": cosa})]  # noqa: E731
GIUSTA = "AL 07 vuol dire che lo scarico dei fumi è ostruito. Stacca la spina, aspetta 45 minuti, svuota la cenere e tieni premuto il tasto 3 per cinque secondi. Se torna, chiama il tecnico."


def casa(**file):
    pulita()
    DOWN.mkdir(exist_ok=True)
    for nome, t in file.items():
        nome = nome.replace("__", ".")
        dove = DOWN if nome.startswith("dl_") else DOC
        nome = nome.removeprefix("dl_")
        if nome.endswith(".txt"):
            (dove / nome).write_text(t, encoding="utf-8")
        else:
            (dove / nome).write_bytes(documenti.crea(nome.rsplit(".", 1)[1], "", [{"paragrafi": [r]} for r in t.split("\n") if r.strip()])[1])


def strumento(volte):
    return [str(m["content"]) for v in volte for m in v if m.get("role") == "tool"]


for tipo in ("pdf", "docx", "txt"):
    casa(**{f"dl_libretto_fiammella9__{tipo}": LIBRETTO, "dl_bolletta__txt": "Bolletta di dicembre\nTotale 84,20 euro"})
    r, volte = jack(CHIEDE, CERCA("Download", "AL 07"), *[GIUSTA] * 3)
    t = strumento(volte)
    ver(len(t) >= 1 and "aspettare 45 minuti" in t[0] and "tasto 3" in t[0] and "l'ho gia' aperto" in t[0], f"il libretto {tipo} trovato è già letto", t[:1])
    ver("45 minuti" in r["reply"], f"e la risposta resta ({tipo})", r["reply"][:200])

lungo = "\n".join(f"Capitolo {i}\nLa parte {i} spiega come si monta il pezzo numero {i} della stufa, con le sue viti e le sue guarnizioni." for i in range(200))
casa(**{"dl_manuale__txt": lungo + "\n\n" + LIBRETTO})
_r, volte = jack(CHIEDE, CERCA("Download", "AL 07"), *[GIUSTA] * 3)
ver("45 minuti" in (t := strumento(volte))[0] and "Capitolo 3\n" not in t[0], "di un manuale lungo, il punto che ne parla", t[0][:300])

# il nome trovato, e uno solo
casa(contratto_palestra__txt="Contratto palestra\nDisdetta entro il 15 marzo con lettera raccomandata.")
_r, volte = jack("Entro quando devo disdire la palestra? Il contratto ce l'ho nei Documenti", CERCA("Documenti", "palestra"), *["Entro il 15 marzo, con una raccomandata."] * 3)
ver("15 marzo" in strumento(volte)[0], "anche trovato dal nome", strumento(volte)[:1])

# quando non si apre
DUE = "C'E' SCRITTO DENTRO questi documenti:\n- Documenti/a.txt, 01/01/2027 13:13 — «AL 07»\n- Documenti/b.txt, 01/01/2027 13:13 — «AL 07»"
UNO = "Nel nome di nessun file c'e' «AL 07».\nC'E' SCRITTO DENTRO questo documento:\n- Download/libretto.pdf, 01/01/2027 13:13 — «AL 07 - SCARICO»\nSe la risposta e' gia' in quelle righe, dalla"
quale = lambda chiesto, testo, **s: trovato_e_letto.quale({"chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}], **s}, "cerca", testo)  # noqa: E731
ver(quale(CHIEDE, UNO) == "Download/libretto.pdf", "uno solo", quale(CHIEDE, UNO))
ver(not quale(CHIEDE, DUE), "due: sceglie chi legge le righe")
NON_TUTTE = "PC1: Nel nome di nessun file c'e' «visita occhi nonna».\nC'E' SCRITTO DENTRO questo documento (non tutte le parole di «visita occhi nonna»):\n- Download/prenotazione_88213.pdf, 02/01/2027 14:49 — «- gli occhiali che usa adesso»\nSe la risposta e' gia' in quelle righe, dalla; per leggerne uno per intero: azione «leggi»."
ver(quale("Nei Download c'è la lettera dell'ospedale per la visita agli occhi della nonna. Quando deve andare, e che cosa si deve portare?", NON_TUTTE) == "Download/prenotazione_88213.pdf", "trovato con parole in meno: si apre lo stesso, e l'elenco è intero")
ver(not quale(CHIEDE, UNO, documenti_letti={"Download/libretto.pdf": "x"}), "gia' letto: non si rilegge")
ver(not quale(CHIEDE, UNO.replace("libretto.pdf", "foto.jpg")), "una foto no")
for chiede in ("Dove sta il libretto della stufa?", "In quale documento c'è scritto AL 07?", "Trovami il libretto della stufa", "Sposta il libretto della stufa nella cartella Casa", "Apri il libretto della stufa", "Mi stampi il libretto della stufa?", "Mi mandi il libretto della stufa per email?"):
    ver(not quale(chiede, UNO), f"non serve: {chiede}", quale(chiede, UNO))
for chiede in ("Che vuol dire AL 07 sulla stufa? Il libretto è nei Download", "Trovami il libretto della stufa e dimmi che vuol dire AL 07", "Ogni quanto va pulita la stufa? Guarda nel libretto, sta nei Download"):
    ver(quale(chiede, UNO) == "Download/libretto.pdf", f"serve: {chiede}", quale(chiede, UNO))

# la parola cercata sta in un documento che parla d'altro (ricontrollo dell'1/1/2027)
PENALE = "Se disdico la palestra prima della fine, quanto pago di penale? Il contratto è nei Documenti"
for tipo in ("txt", "docx", "pdf"):
    casa(**{f"palestra__{tipo}": "PALESTRA FIT\nAbbonamento annuale 480 euro.\nRecesso anticipato: si paga il 30% delle rate che restano.", f"affitto__{tipo}": "CONTRATTO DI AFFITTO\nPenale per disdetta anticipata: 1.500 euro."})
    _r, volte = jack(PENALE, CERCA("Documenti", "penale"), *["Il 30% delle rate che restano."] * 4)
    ver("30% delle rate" in strumento(volte)[0] and "1.500" not in strumento(volte)[0], f"apre quello della palestra ({tipo})", strumento(volte)[:1])
casa(affitto__txt="CONTRATTO DI AFFITTO\nPenale per disdetta anticipata: 1.500 euro.")
_r, volte = jack(PENALE, CERCA("Documenti", "penale"), *["Non trovo il contratto della palestra."] * 4)
ver("non si parla mai di «palestra»" in strumento(volte)[0], "se non c'e', lo dice a chi risponde", strumento(volte)[:1])
for chiede, cerca, testo in ((CHIEDE, "AL 07", LIBRETTO), ("Quanto pago di penale se lascio la casa prima?", "penale", "CONTRATTO DI LOCAZIONE\nPenale: due mensilità. La casa si riconsegna imbiancata."), ("Ogni quanto cambio il filtro? Il libretto è nei Download", "filtro", "Sostituire i filtri ogni 6 mesi"), ("Che penale c'è?", "penale", "Penale 300 euro")):
    ver(not trovato_e_letto.di_altro(chiede, cerca, testo), "ne parla", (chiede, trovato_e_letto.di_altro(chiede, cerca, testo)))
ver(casa_finta.BASE.exists(), "la casa finta")
fine()
