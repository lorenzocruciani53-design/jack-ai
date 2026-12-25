"""Il contenuto di un documento, comunque lo scriva un'AI (app/tabelle_scritte.py): una tabella scritta come testo, righe coi nomi delle colonne, dati sotto un altro nome. Il 25/12/2026,
con un'AI vera, «fammi un Excel con le ricevute» e' stato rifiutato quattro volte di fila perche' la tabella era un testo. Senza AI e senza dati veri: si rilegge il file che ne esce."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, io, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import docx
import openpyxl

from app import ai_router, documenti, media, tabelle_scritte as T

ok = True


def chk(nome, vero, extra=""):
    global ok
    ok &= bool(vero)
    print("OK  " if vero else "FAIL", nome, "" if vero else extra)


def chiama(argomenti: dict) -> tuple[str, bytes]:
    """Lo strumento come lo chiama un'AI: (che cosa le risponde, il file)."""
    stato = {"messages": [], "username": "prova.tabelle", "prefs": {}, "user_message": "fammi un file", "media": [], "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"], media.ottieni_media(stato["media"][0].rsplit("/", 1)[-1])[1] if stato["media"] else b""


def celle(dati: bytes, quale: int = 0) -> list[list]:
    if not dati:
        return []
    libro = openpyxl.load_workbook(io.BytesIO(dati))
    return [list(r) for r in libro[libro.sheetnames[quale]].iter_rows(values_only=True)]


GIUSTA = [["Data", "Negozio", "Importo"], ["14/12/2026", "Vivaio Verdi", 132.75], ["21/11/2026", "Libreria Anita", 57], ["03/11/2026", "Ferramenta Bassi", 23.9]]
CSV = "Data,Negozio,Importo\n14/12/2026,Vivaio Verdi,132.75\n21/11/2026,Libreria Anita,57\n03/11/2026,Ferramenta Bassi,23.90"
SCHEDE = [dict(zip(GIUSTA[0], r)) for r in GIUSTA[1:]]

# ------------------------------------------------------------------ un Excel, in tutti i modi in cui un'AI lo chiede
MODI = {
    "la chiamata rifiutata quattro volte: il testo dentro a «sezioni»": {"sezioni": [{"titolo": "Scontrini", "testo": CSV}]},
    "come si deve": {"fogli": [{"nome": "Scontrini", "righe": GIUSTA}]},
    "«tabella» scritta come testo": {"tabella": CSV},
    "«fogli» scritto come testo": {"fogli": CSV},
    "le righe di un foglio come testo": {"fogli": [{"nome": "Scontrini", "righe": CSV}]},
    "ogni riga una stringa": {"fogli": [{"nome": "Scontrini", "righe": CSV.split("\n")}]},
    "righe coi nomi delle colonne": {"fogli": [{"nome": "Scontrini", "righe": SCHEDE}]},
    "righe coi nomi delle colonne, in «tabella»": {"tabella": SCHEDE},
    "le righe al posto dei fogli": {"fogli": GIUSTA},
    "le schede al posto dei fogli": {"fogli": SCHEDE},
    "un foglio solo, non in un elenco": {"fogli": {"nome": "Scontrini", "righe": GIUSTA}},
    "un foglio per nome": {"fogli": {"Scontrini": GIUSTA}},
    "intestazioni a parte": {"fogli": [{"nome": "Scontrini", "intestazioni": GIUSTA[0], "righe": GIUSTA[1:]}]},
    "intestazioni a parte e ripetute": {"fogli": [{"nome": "Scontrini", "colonne": GIUSTA[0], "righe": GIUSTA}]},
    "in inglese": {"fogli": [{"name": "Scontrini", "headers": GIUSTA[0], "rows": GIUSTA[1:]}]},
    "una lista per colonna": {"fogli": [{"nome": "Scontrini", "righe": {n: [r[i] for r in GIUSTA[1:]] for i, n in enumerate(GIUSTA[0])}}]},
    "col segno |": {"sezioni": "| Data | Negozio | Importo |\n|---|---:|:---|\n| 14/12/2026 | Vivaio Verdi | 132,75 |\n| 21/11/2026 | Libreria Anita | 57 |\n| 03/11/2026 | Ferramenta Bassi | 23,90 |"},
    "col punto e virgola e i centesimi con la virgola": {"sezioni": [{"titolo": "", "testo": CSV.replace(",", ";").replace(".75", ",75").replace(".90", ",90")}]},
    "con la virgola anche per i centesimi": {"sezioni": [{"titolo": "", "testo": CSV.replace("132.75", "132,75").replace("23.90", "23,90")}]},
    "col titolo sopra, e chiusa in un riquadro": {"sezioni": [{"testo": "Scontrini di Natale\n```csv\n" + CSV + "\n```"}]},
    "coi tabulatori": {"contenuto": CSV.replace(",", "\t")},
    "sotto un altro nome": {"dati": GIUSTA},
    "colonne e righe fuori da tutto": {"colonne": GIUSTA[0], "righe": GIUSTA[1:]},
    "colonne fuori e righe in «tabella»": {"colonne": GIUSTA[0], "tabella": GIUSTA[1:]},
    "una scheda per ogni ricevuta": {"sezioni": [{"titolo": f"Ricevuta {i}", "testo": "\n".join(f"{k}: {v}" for k, v in s.items())} for i, s in enumerate(SCHEDE)]},
    "le schede con le righe vuote in mezzo": {"sezioni": [{"testo": "\n\n".join("\n".join(f"- **{k}**: {v}" for k, v in s.items()) for s in SCHEDE)}]},
}
for nome, argomenti in MODI.items():
    detto, dati = chiama({"formato": "excel", "titolo": "Scontrini", **argomenti})
    chk(f"Excel, {nome}", celle(dati) == GIUSTA, (detto[:160], celle(dati)))

detto, dati = chiama({"formato": "excel", "titolo": "Due mesi", "sezioni": [{"titolo": "Novembre", "testo": CSV}, {"titolo": "Dicembre", "testo": CSV.replace("Verdi", "Neri")}]})
chk("Excel: due tabelle, due fogli coi loro nomi", openpyxl.load_workbook(io.BytesIO(dati)).sheetnames == ["Novembre", "Dicembre"] and celle(dati, 1)[1][1] == "Vivaio Neri", (detto, celle(dati, 1)))
detto, dati = chiama({"formato": "excel", "titolo": "Conto", "tabella": CSV + "\nTotale,,213.65"})
chk("Excel: il totale in fondo resta", celle(dati)[-1] == ["Totale", None, 213.65] or celle(dati)[-1] == ["Totale", "", 213.65], celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Spesa", "sezioni": [{"titolo": "Spesa", "testo": "- latte\n- uova\n- pane"}]})
chk("Excel: un elenco e' una colonna", celle(dati) == [["Spesa"], ["latte"], ["uova"], ["pane"]], celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Scheda", "sezioni": [{"titolo": "", "testo": "Nome: Anna Verdi\nCittà: Terni\nEtà: 34"}]})
chk("Excel: una scheda sola, voce e valore", celle(dati) == [["Voce", "Valore"], ["Nome", "Anna Verdi"], ["Città", "Terni"], ["Età", 34]], celle(dati))

# ------------------------------------------------------------------ quello che una tabella non e'
for nome, argomenti in {"senza niente": {}, "un discorso": {"sezioni": [{"titolo": "Natale", "testo": "Quest'anno, come sempre, siamo stati bene, e anche la nonna, che aveva la febbre, e' venuta a pranzo con noi e ha portato i suoi biscotti.\n"
                                                                                             "Il pranzo e' durato fino alle cinque."}]}, "righe vuote": {"fogli": [{"nome": "A", "righe": []}]}}.items():
    detto, dati = chiama({"formato": "excel", "titolo": "X", **argomenti})
    chk(f"Excel, {nome}: dice come si fa, con la chiamata pronta", not dati and "«fogli»" in detto and "righe" in detto and '[["Data"' in detto, detto)
chk("una frase con le virgole non e' una tabella", not T.dal_testo("Ciao, come stai?\nBene, grazie, e tu, dimmi, che fai?"), T.dal_testo("Ciao, come stai?\nBene, grazie, e tu, dimmi, che fai?"))
chk("una riga sola nemmeno", not T.dal_testo("Data,Negozio,Importo"))
chk("un indirizzo resta intero", T.dal_testo('Nome,Indirizzo\nAnna,"Via Roma 3, Terni"') == [["Nome", "Indirizzo"], ["Anna", "Via Roma 3, Terni"]], T.dal_testo('Nome,Indirizzo\nAnna,"Via Roma 3, Terni"'))

# ------------------------------------------------------------------ un Word, coi nomi giusti o no
TESTO = "Gentile direttore, comunico la disdetta."


def parole(dati: bytes) -> list[str]:
    return [p.text for p in docx.Document(io.BytesIO(dati)).paragraphs if p.text.strip()] if dati else []


for nome, argomenti in {"come si deve": {"sezioni": [{"titolo": "", "testo": TESTO}]}, "un testo solo": {"sezioni": TESTO}, "un elenco di testi": {"sezioni": [TESTO]}, "«contenuto» dentro": {"sezioni": [{"titolo": "", "contenuto": TESTO}]},
                        "in inglese": {"sezioni": [{"heading": "", "content": TESTO}]}, "«paragrafi»": {"sezioni": [{"paragrafi": [TESTO]}]}, "fuori da tutto": {"testo": TESTO}, "«contenuto» fuori": {"contenuto": [{"testo": TESTO}]}}.items():
    detto, dati = chiama({"formato": "word", "titolo": "Disdetta", **argomenti})
    chk(f"Word, {nome}", TESTO in parole(dati), (detto[:200], parole(dati)))
detto, dati = chiama({"formato": "word", "titolo": "Lista", "sezioni": [{"title": "Da fare", "items": ["chiamare Anna", "pagare la luce"]}]})
chk("Word: titolo ed elenco coi nomi inglesi", {"Da fare", "chiamare Anna", "pagare la luce"} <= set(parole(dati)), parole(dati))
detto, dati = chiama({"formato": "word", "titolo": "Conto", "sezioni": [{"titolo": "", "testo": "Ecco."}], "tabella": CSV})
chk("Word: la tabella scritta come testo e' una tabella vera", [[c.text for c in r.cells] for r in docx.Document(io.BytesIO(dati)).tables[0].rows][1] == ["14/12/2026", "Vivaio Verdi", "132.75"],
    [[[c.text for c in r.cells] for r in t.rows] for t in docx.Document(io.BytesIO(dati)).tables])

# ------------------------------------------------------------------ niente si rompe, qualunque cosa arrivi
for strano in (None, "", 0, 7, True, [], [[]], [None], [1, 2], {}, {"a": None}, [{}], [{"righe": None}], [{"righe": [None, [], ["a"]]}], {"righe": {"a": [1], "b": 2}}, "a" * 50_000, ",\n" * 3000, "|" * 4000, {"x": {"y": [{"z": [1]}]}}):
    try:
        T.fogli(strano), T.parti(strano), T.righe(strano), T.dalle_parti(strano), T.sistemati({"formato": "excel", "dati": strano, "boh": strano}, True), T.sistemati({"contenuto": strano}, False)
        documenti._fogli(strano), documenti._sezioni(strano)
    except Exception as exc:  # noqa: BLE001
        chk(f"regge {str(strano)[:40]!r}", False, repr(exc))
print("TUTTO OK" if ok else "CI SONO FALLIMENTI")
sys.exit(0 if ok else 1)
