"""Le formule di un Excel che nasce da zero (crea_file). Il 25/12/2026 un'AI ha scritto «=B2+*3», «=SOMMA(B2:B5» e «=== Totale ===», e Excel all'apertura diceva «contenuto illeggibile»: quello che non sta in piedi si corregge, se si
capisce, o resta un testo e si dice all'AI. Senza AI e senza dati veri: si rilegge il file che ne esce."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, io, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import openpyxl

from app import ai_router, conti_foglio, documenti, media

ok = True


def ver(vero, nome, extra=""):
    global ok
    ok &= bool(vero)
    print("OK  " if vero else "FAIL", nome, "" if vero else f"  -> {extra}")


def nuovo() -> dict:
    return {"messages": [], "username": "prova.formule", "prefs": {}, "user_message": "fammi un file", "media": [], "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}}


def chiama(argomenti: dict, stato: dict | None = None) -> tuple[str, bytes]:
    """Lo strumento come lo chiama un'AI: (che cosa le risponde, il file)."""
    stato = stato or nuovo()
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps({"formato": "excel", "titolo": "Conti", **argomenti})}}))
    return stato["messages"][-1]["content"], media.ottieni_media(stato["media"][0].rsplit("/", 1)[-1])[1] if stato["media"] else b""


def libro(dati: bytes, risultati: bool = False):
    return openpyxl.load_workbook(io.BytesIO(dati), data_only=risultati)


def nel_file(tabella: list[list], dove: str) -> tuple[object, str, object, list]:
    """(che cosa c'e' in quella casella, di che tipo, il suo risultato, le formule che non stavano in piedi)."""
    guai = []
    dati = documenti.crea("excel", "Conti", tabella=tabella, guai=guai)[1]
    c = libro(dati).active[dove]
    return c.value, c.data_type, libro(dati, True).active[dove].value, guai


def sani(dati: bytes) -> list[str]:
    """Le formule del file che Excel non saprebbe leggere."""
    male = []
    for f in libro(dati).worksheets:
        for r in f.iter_rows():
            for c in r:
                if c.data_type == "f":
                    try:
                        conti_foglio.da_scrivere(c.value)
                    except conti_foglio.Malscritta as exc:
                        male.append(f"{c.coordinate} {c.value}: {exc}")
    return male


SPESA = [["Prodotto", "Prezzo", "Quantità", "Totale"], ["Pane", 2.5, 3, ""], ["Latte", 1.8, 2, ""], ["Uova", 3, 1, ""]]


def con(formula, riga: int = 1, colonna: int = 3, sotto: list | None = None) -> list[list]:
    t = [list(r) for r in SPESA] + ([sotto] if sotto else [])
    t[riga][colonna] = formula
    return t


# ================================================================== quelle vere del 25/12
risposta, dati = chiama({"tabella": [["Voce", "Importo", "Note"], ["Affitto", 700, "=B2+*3"], ["Luce", 80, ""], ["Acqua", 40, ""], ["Totale", "=SOMMA(B2:B4", "=== Totale ==="]]})
f = libro(dati).active
ver(not sani(dati), "nessuna formula che Excel non sa leggere", sani(dati))
ver(f["C2"].value == "=B2+*3" and f["C2"].data_type == "s", "«=B2+*3» resta un testo", (f["C2"].value, f["C2"].data_type))
ver(f["B5"].value == "=SUM(B2:B4)" and libro(dati, True).active["B5"].value == 820, "«=SOMMA(B2:B4» senza la parentesi: chiusa, e fa il conto", (f["B5"].value, libro(dati, True).active["B5"].value))
ver(f["C5"].value == "=== Totale ===" and f["C5"].data_type == "s", "«=== Totale ===» e' un testo", (f["C5"].value, f["C5"].data_type))
ver("creato" in risposta and "in C2 «=B2+*3» non e' una formula che sta in piedi" in risposta and "posto sbagliato" in risposta and "rifai il file" in risposta, "all'AI si dice quale, e perche'", risposta)
ver("Totale ===" not in risposta and "B5" not in risposta, "dei testi e di quelle aggiustate non si parla", risposta)
risposta, dati = chiama({"tabella": con("=B2*C2")})
ver("ATTENZIONE" not in risposta and libro(dati, True).active["D2"].value == 7.5, "tutto giusto: niente da dire", risposta)

s = nuovo()
chiama({"tabella": con("=B2+*3")}, s)
chiama({"tabella": con("=B2*3")}, s)
ver(len(s["media"]) == 1 and libro(media.ottieni_media(s["media"][0].rsplit("/", 1)[-1])[1]).active["D2"].value == "=B2*3", "rifatto con la formula giusta: resta un file solo, quello buono", s["media"])
s = nuovo()
chiama({"tabella": con("=B2+*3")}, s)
chiama({"titolo": "Altri conti", "tabella": con("=B2*3")}, s)
ver(len(s["media"]) == 2, "un altro file non porta via il primo", s["media"])
chiama({"tabella": con("=B2*3")}, s)
chiama({"tabella": con("=B2*4")}, s)
ver(len(s["media"]) == 2, "ne ha chiesto uno: quello corretto prende il posto di quello di prima", s["media"])
s = {**nuovo(), "user_message": "Fammi due fogli Excel della spesa, uno coi prezzi per tre e uno coi prezzi per quattro"}
s["messages"] = [{"role": "user", "content": s["user_message"]}]
chiama({"tabella": con("=B2*3")}, s)
chiama({"tabella": con("=B2*4")}, s)
ver(len(s["media"]) == 2, "ne ha chiesti due quasi uguali: restano tutti e due", s["media"])

# ================================================================== testi che cominciano con «=»
for v in ("= vedi sotto", "=== Totale ===", "=", "==", "=== fine", "=> da pagare", "== Entrate ==", "= da definire con il cliente", "=="):
    x, tipo, _v, guai = nel_file(con(v), "D2")
    ver((x, tipo) == (v, "s") and not [g for g in guai if v != "=== fine"], f"«{v}» e' un testo", (x, tipo, guai))
x, tipo, _v, guai = nel_file(con("=== Totale ===", 3, 0), "A4")
ver((x, tipo) == ("=== Totale ===", "s") and not guai, "anche se una colonna si chiama «Totale»", (x, tipo, guai))

# ================================================================== coi nomi delle colonne
for v in ("=Prezzo*Quantita'", "=Prezzo*Quantità", "=prezzo * quantita", "=[Prezzo]*[Quantità]", "=Prezzo×Quantità", "=PREZZO*QUANTITA’", "=[@Prezzo]*[@Quantità]", "= Prezzo * Quantità", "=PRODOTTO(Prezzo;Quantità)", "=B3*Quantità", "==B3*C3"):
    x, _t, n, guai = nel_file(con(v, 2), "D3")
    ver(str(x).replace(" ", "") in ("=B3*C3", "=PRODUCT(B3,C3)") and n == 3.6 and not guai, f"«{v}» alla riga 3", (x, n, guai))
x, _t, n, guai = nel_file([["Articolo", "Prezzo unitario (€)", "Pezzi", "Importo"], ["Vaso", 12, 2, "=Prezzo unitario*Pezzi"]], "D2")
ver(x == "=B2*C2" and n == 24, "un nome di due parole, e senza quello che sta fra parentesi", (x, n, guai))
x, _t, n, guai = nel_file([["Articolo", "Prezzo (€)", "Q.tà", "Importo"], ["Vaso", 12, 2, "=Prezzo*1,22"]], "D2")
ver(x == "=B2*1.22" and n == 14.64, "«Prezzo» e' «Prezzo (€)»", (x, n, guai))
x, _t, n, guai = nel_file([["Articolo", "Prezzo (netto)", "Prezzo (lordo)", "Importo"], ["Vaso", 12, 15, "=Prezzo (lordo)-Prezzo (netto)"]], "D2")
ver(x == "=C2-B2" and n == 3, "due colonne diverse solo fra parentesi, dette per intero", (x, n, guai))
x, _t, n, guai = nel_file([["Articolo", "Costo €", "Ricarico %", "Vendita"], ["Vaso", 10, "50%", "=Costo*(1+Ricarico)"]], "D2")
ver(x == "=B2*(1+C2)" and n == 15, "i segni accanto al nome non contano", (x, n, guai))
x, tipo, _v, guai = nel_file(con("=Prezzo*Sconto"), "D2")
ver((x, tipo) == ("=Prezzo*Sconto", "s") and "Sconto" in guai[0][2], "una colonna che non c'e': si dice quale", (x, guai))
x, tipo, _v, guai = nel_file([["Cosa", "Prezzo netto", "Prezzo lordo", "x"], ["a", 1, 2, "=Prezzo*2"]], "D2")
ver(tipo == "s" and guai, "due colonne che si chiamano quasi cosi': non si tira a indovinare", (x, guai))
x, _t, n, guai = nel_file(con('="Quantita\' di "&Prodotto'), "D2")
ver(n == "Quantita' di Pane", "quello fra virgolette resta com'e'", (x, n, guai))

TITOLO = [["Preventivo Verdolini"], [], ["Voce", "Prezzo", "Quantità", "Totale"], ["Vaso", 12, 2, "=Prezzo*Quantità"], ["Terra", 5, 3, "=Prezzo*Quantità"], ["Totale", "", "", "=SOMMA(Totale)"]]
ver([nel_file(TITOLO, d)[0] for d in ("D4", "D5", "D6")] == ["=B4*C4", "=B5*C5", "=SUM(D4:D5)"] and nel_file(TITOLO, "D6")[2] == 39, "col titolo sopra ai nomi delle colonne", [nel_file(TITOLO, d) for d in ("D4", "D5", "D6")])
x, _t, n, guai = nel_file([["Zona", "Q1", "Q2", "Q3", "Q4", "Anno"], ["Nord", 1, 2, 3, 4, "=Q1+Q2+Q3+Q4"], ["Sud", 1, 1, 1, 1, "=SOMMA(Q1:Q4)"]], "F2")
ver(x == "=B2+C2+D2+E2" and n == 10, "«Q1» qui e' una colonna, non la casella Q1", (x, n, guai))

# ---- i totali
for v, giusta in (("=SOMMA(Totale)", "=SUM(D2:D4)"), ("=SOMMA([Totale])", "=SUM(D2:D4)"), ("=SOMMA(D2:D5)", "=SUM(D2:D4)"), ("=SOMMA(D2:D4", "=SUM(D2:D4)"), ("=SOMMA(D2:D4))", "=SUM(D2:D4)"), ("=SOMMA(D:D)", ""), ("=SUM(D2;D3;D4)", "=SUM(D2,D3,D4)"), ("=SOMMA(D2:D5", "=SUM(D2:D4)")):
    t = con("=Prezzo*Quantità", 1, 3, ["Totale", "", "", v])
    t[2][3] = t[3][3] = "=Prezzo*Quantità"
    x, tipo, n, guai = nel_file(t, "D5")
    ver((x == giusta and n == 14.1 and not guai) if giusta else tipo == "s" and guai, f"il totale scritto «{v}»", (x, n, guai))
x, _t, n, guai = nel_file(con("", 1, 3, ["", "", "Totale", "=SOMMA(Prezzo)"]), "D5")
ver(x == "=SUM(B2:B4)" and n == 7.3, "il totale di un'altra colonna, con la scritta spostata", (x, n, guai))
t = [["Voce", "Importo"], ["Mano d'opera", 100], ["Materiali", 50], ["Imponibile", "=SOMMA(Importo)"], ["IVA 22%", "=B4*22%"], ["Da pagare", "=B4+B5"]]
ver([nel_file(t, d)[2] for d in ("B4", "B5", "B6")] == [150, 33, 183], "imponibile, IVA e totale", [nel_file(t, d) for d in ("B4", "B5", "B6")])
x, _t, n, guai = nel_file(con("=Prezzo/SOMMA(Prezzo)"), "D2")
ver(x == "=B2/SUM(B2:B4)" and round(n, 4) == 0.3425, "la quota sul totale: la casella e la colonna intera", (x, n, guai))
x, tipo, _v, guai = nel_file(con("=D2*2"), "D2")
ver(tipo == "s" and "la sua stessa casella" in guai[0][2], "una formula che guarda se stessa girerebbe in tondo", (x, guai))

# ================================================================== quello che si aggiusta, e quello che no
for v, giusta in (("=(B2+C2", "=(B2+C2)"), ("=SE(B2>2;\"caro\";\"no\"", '=IF(B2>2,"caro","no")'), ("=ARROTONDA(B2*1,22;2", "=ROUND(B2*1.22,2)"), ("=B2*(1+22%", "=B2*(1+22%)"), ("=B2×2", "=B2*2"), ("=SOMMA(B2:C2;MAX(B2:C2", "=SUM(B2:C2,MAX(B2:C2))"), ("=ROUND(B2*1.22,2)", "=ROUND(B2*1.22,2)"),
                  ("=SE(B2>2;\"(caro\";\"no\")", '=IF(B2>2,"(caro","no")')):
    x, _t, _n, guai = nel_file(con(v), "D2")
    ver(x == giusta and not guai, f"«{v}» → «{giusta}»", (x, guai))
for v in ("=(B2+C2*2", "=SOMMA(B2;C2*2", "=B2+", "=IVA(B2)", "=22% di B2", "=B2**2", "=)B2(", "=SOMMA()", "=B2+C2 euro", "=SE(B2>2;\"caro;\"no\")", "=[Spese.xlsx]Foglio1!B2", "=FILTRO(A2:A4;B2:B4>2)", "=Tabella1[Prezzo]"):
    x, tipo, _v, guai = nel_file(con(v), "D2")
    ver((x, tipo) == (v, "s") and len(guai) == 1 and guai[0][0] == "D2" and guai[0][2], f"«{v}» resta un testo, e si dice", (x, tipo, guai))
x, _t, _v, guai = nel_file(con("=CERCA.X(A2;A2:A4;B2:B4)"), "D2")
ver(x == "=_xlfn.XLOOKUP(A2,A2:A4,B2:B4)" and not guai, "le funzioni nuove col nome che vuole il file", (x, guai))

# ---- quelle giuste restano quelle di prima
for v, giusta in (("=OGGI()", "=TODAY()"), ("=B2*C2", "=B2*C2"), ("=SOMMA(B2:B4)", "=SUM(B2:B4)"), ("=$B$2*C2", "=$B$2*C2"), ("=A2&\" - \"&B2", '=A2&" - "&B2'), ("=SE(VAL.VUOTO(B2);\"\";B2)", '=IF(ISBLANK(B2),"",B2)'), ("=5", "=5"), ("=-B2", "=-B2"), ("=+B2+C2", "=+B2+C2"),
                  ("=CONTA.SE(A2:A4;\"Pane\")", '=COUNTIF(A2:A4,"Pane")'), ("=CERCA.VERT(A2;A2:C4;2;FALSO)", "=VLOOKUP(A2,A2:C4,2,FALSE)"), ("=B2>2", "=B2>2"), ("=DATA(2027;1;6)", "=DATE(2027,1,6)")):
    x, tipo, _v, guai = nel_file(con(v), "D2")
    ver((x, tipo) == (giusta, "f") and not guai, f"«{v}» come prima", (x, tipo, guai))

x, tipo, n, guai = nel_file([[1, 2, "=A1+B1"], [3, 4, "=A2+B2"], [5, 6, "=C1+C2"]], "C1")
ver((x, tipo, n) == ("=A1+B1", "f", 3) and not guai, "senza i nomi delle colonne, una formula nella prima riga", (x, n, guai))
x, tipo, n, guai = nel_file([["Lista"], ["=A1&\" della spesa\""]], "A2")
ver(n == "Lista della spesa", "una colonna sola", (x, n, guai))

# ================================================================== piu' fogli
FOGLI = [{"nome": "Gennaio", "righe": [["Voce", "Euro"], ["Luce", 80], ["Gas", 60], ["Totale", "=SOMMA(B2:B3)"]]}, {"nome": "Spese dell'auto", "righe": [["Voce", "Euro"], ["Benzina", 50]]},
         {"nome": "Riepilogo", "righe": [["Mese", "Euro"], ["Gennaio", "=Gennaio!B4"], ["Auto", "='Spese dell''auto'!B2"], ["Febbraio", "=Febbraio!B4"]]}]
risposta, dati = chiama({"fogli": FOGLI})
f = libro(dati, True)["Riepilogo"]
ver(f["B2"].value == 140 and f["B3"].value == 50, "una formula che guarda un altro foglio", (f["B2"].value, f["B3"].value))
ver("in B4 del foglio «Riepilogo» «=Febbraio!B4»" in risposta and "in questo file non c'e'" in risposta and libro(dati)["Riepilogo"]["B4"].data_type == "s", "un foglio che non c'e': si dice dove", risposta)
risposta, dati = chiama({"tabella": [["Voce", "Euro"]] + [[f"v{i}", "=B1+*2"] for i in range(30)]})
ver(risposta.count("sta in piedi") == 8 and "e altre 22" in risposta and len(risposta) < 1500, "trenta sbagliate: se ne dicono otto", len(risposta))

# ================================================================== svelto anche in grande, e con testi enormi
t0 = time.time()
grande = [["Prodotto", "Prezzo", "Quantità", "Totale", "Quota"]] + [[f"p{i}", 1.5, 2, "=Prezzo*Quantita'", f"=D{i + 2}/SOMMA(Totale)"] for i in range(1500)]
guai = []
dati = documenti.crea("excel", "Grande", tabella=grande, guai=guai)[1]
ver(time.time() - t0 < 12 and not guai and libro(dati).active["D1501"].value == "=B1501*C1501", f"1.500 righe con due formule: {time.time() - t0:.1f} s", (guai[:2], libro(dati).active["D1501"].value))
for nome, v in (("spazi", "=" + " " * 1900 + "x"), ("uguali", "=" * 1900 + "x"), ("parole", "=" + "ab " * 600), ("parentesi", "=" + "(" * 1900), ("virgolette", "=" + '"' * 1901), ("somme", "=" + "SOMMA(" * 300), ("quadre", "=" + "[" * 1900), ("apostrofi", "=" + "a'" * 950), ("nomi", "=" + "+".join(f"nome{i}" for i in range(250)))):
    t0 = time.time()
    documenti.crea("excel", "x", tabella=con(v))
    ver(time.time() - t0 < 1.5, f"una casella piena di {nome}: {time.time() - t0:.2f} s")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
