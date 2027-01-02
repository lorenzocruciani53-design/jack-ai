"""Nel foglio di chi recita ci sono tutte le sue battute (app/battute_mancanti.py): 2/1/2027. Copione inventato."""
import time

from casa_finta import fine, ver

from app import battute_mancanti as B

COPIONE = """La volpe che vendeva la luna
SCENA PRIMA - La piazza del bosco
NARRATORE: C'era una volta un bosco.
(Entra la Volpe con un secchio.)
VOLPE: Signore e signori, oggi vendo la luna!
ORSO: Nel secchio? Ma ci sta tutta?
VOLPE: Ci sta, ci sta. È una luna pieghevole.
GALLINA: E quanto costa questa meraviglia?
VOLPE: Dieci ghiande, e ve la porto fino a casa.
TUTTI: La luna! Anche noi vogliamo la luna!
SCENA SECONDA - La casa dell'Orso
ORSO: L'ho messa sul comodino, ma sparisce.
GALLINA: Anche la mia! Nel pollaio è buio come prima.
VOLPE: Sono io, passavo di qui.
GALLINA: Serve che ci ridai quello che abbiamo pagato!
TUTTI: Le ghiande! Ridacci le ghiande!
SCENA TERZA - Il ramo
NARRATORE: La mattina dopo erano in fila.
CIVETTA: La luna non si compra.
VOLPE: Allora la regalo."""
CHIEDE = "mi prepari un foglio per ogni bambino, con le sue battute e quella che viene prima?"
GRETA = """Personaggio: GALLINA (scena prima e seconda), CIVETTA (terza)
SCENA PRIMA
VOLPE: Ci sta, ci sta. È una luna pieghevole.
GALLINA: E quanto costa questa meraviglia?
TUTTI: La luna! Anche noi vogliamo la luna!
SCENA SECONDA
ORSO: L'ho messa sul comodino, ma sparisce.
VOLPE: Sono io, passavo di qui.
GALLINA: Serve che ci ridai quello che abbiamo pagato!
TUTTI: Le ghiande! Ridacci le ghiande!
SCENA TERZA
NARRATORE: La mattina dopo erano in fila.
CIVETTA: La luna non si compra."""
AMINA = """COPIONE DI: Amina
--- SCENA PRIMA ---
CUE (NARRATORE): C'era una volta un bosco.
VOLPE: Signore e signori, oggi vendo la luna!
CUE (ORSO): Nel secchio? Ma ci sta tutta?
VOLPE: Ci sta, ci sta. È una luna pieghevole.
CUE (GALLINA): E quanto costa questa meraviglia?
VOLPE: Dieci ghiande, e ve la porto fino a casa.
TUTTI: La luna! Anche noi vogliamo la luna!
--- SCENA SECONDA ---
VOLPE: Sono io, passavo di qui.
--- SCENA TERZA ---
VOLPE: Allora la regalo."""
st = lambda t=COPIONE: {"documenti_letti": {"Documenti/la volpe.docx": t}}  # noqa: E731
f = lambda t, titolo="": {"formato": "word", "titolo": titolo, "sezioni": [{"titolo": "", "testo": t}]}  # noqa: E731
tutto = B.copione(COPIONE)
ver(len(tutto) == 15 and tutto[-1][0] == 3, "legge il copione", len(tutto))
s = st()
m = B.fermo(s, f(GRETA, "Greta"), CHIEDE)
ver("NON CREATO" in m and "GALLINA: \"Anche la mia!" in m and "subito dopo ORSO" in m and m.count("\n- ") == 1, "manca la battuta di Greta, e solo quella", m)
ver(B.fermo(s, f(GRETA, "Greta"), CHIEDE) == "", "la stessa ripetuta passa")
m = B.fermo(st(), f(AMINA), CHIEDE)
ver("TUTTI: \"Le ghiande!" in m and m.count("\n- ") == 1, "quella che dicono tutti insieme", m)
pieno = GRETA.replace("VOLPE: Sono io", "GALLINA: Anche la mia! Nel pollaio è buio come prima.\nVOLPE: Sono io")
ver(B.fermo(st(), f(pieno, "Greta"), CHIEDE) == "", "se ci sono tutte, zitto", B.fermo(st(), f(pieno, "Greta"), CHIEDE))
for che, testo, chiesto in (("il copione intero", COPIONE, CHIEDE), ("non chiede le battute", GRETA, "fammi il volantino della festa"), ("un riassunto", "La volpe vende la luna a tutti.\nPoi la regala.", "riassumi il copione"), ("solo chi fa chi", "VOLPE: Amina\nORSO: Tobia\nGALLINA: Greta", "fammi il foglio con le parti")):
    ver(B.fermo(st(), f(testo), chiesto) == "", f"zitto: {che}", B.fermo(st(), f(testo), chiesto))
ver(B.copione("NOME: Ugo\nDATA: 3 maggio\nCITTÀ: Latina\nNOTE: niente") == [], "un modulo non è un copione")
t0 = time.time()
for storto in (None, 3, [], {"sezioni": None}, {"sezioni": [None, 4, "VOLPE: a b c\n" * 30000]}, {"testo": "A" * 300000}, {"testo": "A: b\n" * 60000}):
    B.fermo(st("ABC DEF: ciao a tutti\nGHI: va bene\nLMN: ecco qui\n" * 2600), storto, CHIEDE)
ver(time.time() - t0 < 6, "svelto", round(time.time() - t0, 2))
fine()
