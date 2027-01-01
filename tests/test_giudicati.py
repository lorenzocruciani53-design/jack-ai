"""«Le bollette dal 2021 in giù in Da buttare», «copiami le carte che vuole la banca»: quali file sono si decide leggendoli tutti (1/1/2027)."""
import re
import time

import casa_finta
from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver

from app import giudicati as G

BOLLETTE = ("Vorrei fare pulizia. Nei Documenti c'è la cartella Carte di casa. Le bollette e le ricevute del garage dal 2021 in giù non mi servono più: mettimele in una cartella Da buttare sul desktop. "
            "Le fatture dei lavori invece le tengo tutte. La data guardala dentro, che nel nome a volte c'è quella dello scanner.")
MUTUO = "La banca ci ha mandato la lista delle carte che vuole per il mutuo, l'ho salvata in mail della banca, nei Download. Le nostre stanno nella cartella Carte, nei Documenti. Mi copi quelle che servono in una cartella Mutuo sul desktop? Se manca qualcosa dimmelo."
for si, cartella in ((BOLLETTE, "Carte di casa"), (MUTUO, "Carte"), ("spostami in Da pagare le fatture non ancora pagate della cartella Fatture", "Fatture"), ("nella cartella Candidati ci sono i curriculum, metti in Da chiamare quelli di chi ha già lavorato in cucina", "Candidati"),
                     ("copiami in una cartella Commercialista sul desktop le spese mediche del 2026, stanno nella cartella Salute", "Salute"), ("fammi uno zip coi contratti firmati, sono nella cartella Contratti", "Contratti"), ("butta nel cestino le ricevute intestate a Ugo nella cartella Casa", "Casa")):
    ver(G.serve(si, cartella), f"si leggono: {si[:60]}", si)
for no in ("sposta tutti i file di Carte in Vecchie", "Quelli scaduti spostali in Scaduti", "dividi le fatture del 2024 e del 2025, una cartella per ogni cliente", "le foto in Foto e i contratti firmati in Archivio", "quali bollette sono scadute?", "cancella dal contratto la frase sulla data del 2024",
           "mettimi le foto del mare in Vacanze", "copiami nella cartella Spartiti solo quelli che non ho", "", None, "Sposta gli attestati nelle cartelle delle persone e scrivi al centro per quelli che scadono entro marzo"):
    ver(not G.serve(no), f"non e' affar suo: {str(no)[:60]}", no)
ver(G.da_una_lista(MUTUO) and not G.da_una_lista(BOLLETTE), "la lista sta in un altro documento")
t = {"a.pdf": "x", "b.pdf": "y", "c d.pdf": "z"}
e = G.letta("**1** | fattura, 2020 | SI | No, è vecchia: non pagata\n2 | bolletta 2024 | NO | è nuova\n[3] | non si legge | ? |\nMANCA | visura della casa | c'è solo quella del garage\nMANCA | niente | -", t)
ver(e and e["si"] == ["a.pdf"] and e["no"] == ["b.pdf"] and e["boh"] == ["c d.pdf"] and len(e["manca"]) == 1, "la risposta si legge, anche col «No» nel perche'", e)
ver(G.letta("1 | fattura | SI | x\n2 | y | NO | z", t) is None and G.letta("", t) is None, "se ne salta uno non vale")

# ---- dentro al lavoro: le risposte a parte le da' chi fa la prova
CARTE = {"bolletta luce 2022.txt": ("NO", "Bolletta della luce\nEmessa il 08/03/2022"), "bolletta luce 2019.txt": ("SI", "Bolletta della luce\nEmessa il 12/03/2019"), "scan 2023-02-11.txt": ("SI", "Bolletta dell'acqua\nEmessa il 05/06/2018"),
         "caldaia.txt": ("NO", "Fattura lavori\n14/10/2019, caldaia nuova"), "garage giugno.txt": ("SI", "Ricevuta affitto garage\nGiugno 2020"), "garage 2023.txt": ("NO", "Ricevuta affitto garage\nGennaio 2023")}
chieste = []


def giudica(carte, manca=""):
    def riga(messaggi, *_a, **_k):
        t = messaggi[-1]["content"]
        if "I FILE DELLA CARTELLA" not in t:
            return None
        chieste.append(t)
        return "\n".join(f"{m[1]} | documento | {carte[m[2].strip()][0]} | perche' si'" for m in re.finditer(r"(?m)^\[(\d+)\] (.+)$", t)) + manca
    return riga


def casa(cartella, carte):
    pulita()
    chieste.clear()
    (DOC / cartella).mkdir(parents=True, exist_ok=True)
    for n, (_, x) in carte.items():
        (DOC / cartella / n).write_text(x, encoding="utf-8")


def dentro(p):
    return sorted(x.name for x in p.iterdir()) if p.is_dir() else []


buone = sorted(n for n, (s, _) in CARTE.items() if s == "SI")
casa("Carte di casa", CARTE)
casa_finta.RIGA[0] = giudica(CARTE)
r, volte = jack(BOLLETTE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Carte di casa"})], [("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Carte di casa", "file": ["bolletta luce 2022.txt", "bolletta luce 2019.txt"], "in": "Desktop/Da buttare"})],
                "Ho spostato in Da buttare le due bollette della luce.", "Ho spostato in Da buttare la bolletta della luce del 2019, quella dell'acqua del 2018 e la ricevuta del garage di giugno 2020.")
ver(dentro(SC / "Da buttare") == buone and dentro(DOC / "Carte di casa") == sorted(set(CARTE) - set(buone)), "vanno via quelle giuste, e nessun'altra", (dentro(SC / "Da buttare"), dentro(DOC / "Carte di casa")))
ver(len(chieste) == 1 and "05/06/2018" in chieste[0] and any("SONO QUESTI, 3" in str(v) for v in volte), "letti tutti una volta sola, e la scheda e' sotto l'elenco", len(chieste))
ver(any("TOLTI dalla tua chiamata" in str(v) and "AGGIUNTI, che mancavano" in str(v) for v in volte), "l'AI sa che cosa e' cambiato")

MIE = {"scansione 4.txt": ("SI", "COMPROMESSO firmato, via delle Rose 18"), "bozza compromesso.txt": ("NO", "BOZZA compromesso"), "visura.txt": ("NO", "VISURA CATASTALE\nGarage di via dei Gelsi 4"), "CU.txt": ("SI", "CERTIFICAZIONE UNICA 2026"), "luce.txt": ("NO", "Bolletta")}
casa("Carte", MIE)
(DOWN / "mail della banca.txt").write_text("Servono:\n- compromesso firmato\n- Certificazione Unica 2026\n- visura catastale", encoding="utf-8")
casa_finta.RIGA[0] = giudica(MIE, "\nMANCA | visura catastale della casa | c'è solo quella del garage")
r, volte = jack(MUTUO, [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Carte"})], [("pc_file_leggi", {"azione": "leggi", "file": ["Download/mail della banca.txt"]})],
                [("pc_file_cambia", {"azione": "copia", "cartella": "Documenti/Carte", "file": ["bozza compromesso.txt", "visura.txt", "CU.txt"], "in": "Desktop/Mutuo"})], "Ho copiato tutto nella cartella Mutuo, sul desktop.",
                "Nella cartella Mutuo ci sono il compromesso firmato e la Certificazione Unica. Manca la visura catastale della casa: lì c'è solo quella del garage.")
ver(dentro(SC / "Mutuo") == ["CU.txt", "scansione 4.txt"] and dentro(DOC / "Carte") == sorted(MIE), "copiate quelle della lista, e la cartella e' com'era", (dentro(SC / "Mutuo"), dentro(DOC / "Carte")))
ver(len(chieste) == 1 and "visura catastale" in chieste[0].partition("I FILE DELLA CARTELLA")[0], "chi sceglie ha davanti la lista della banca", [c[:300] for c in chieste])
ver("visura" in r["reply"], "quello che manca viene detto", r["reply"])

casa("Carte di casa", CARTE)   # chi sceglie non risponde: il lavoro si fa come prima
casa_finta.RIGA[0] = lambda messaggi, *_a, **_k: "" if "I FILE DELLA CARTELLA" in messaggi[-1]["content"] else None
r, volte = jack(BOLLETTE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Carte di casa"})], [("pc_file_cambia", {"azione": "sposta", "cartella": "Documenti/Carte di casa", "file": ["bolletta luce 2019.txt"], "in": "Desktop/Da buttare"})], "Ho spostato la bolletta della luce del 2019.")
ver(dentro(SC / "Da buttare") == ["bolletta luce 2019.txt"], "senza risposta non cambia niente", dentro(SC / "Da buttare"))

stato = {}
G.tieni(stato, "Documenti/Carte di casa", G.letta("\n".join(f"{i} | x | {CARTE[n][0]} | y" for i, n in enumerate(CARTE, 1)), dict.fromkeys(CARTE, "x")))
a = {"azione": "sposta", "cartella": "Documenti/Carte di casa", "file": buone, "in": "Desktop/Da buttare"}
ver(G.sistema(stato, "sposta", a) == (a, "", ""), "erano gia' giusti: non si tocca niente")
G.segna(stato, "sposta", a, {"ok": True})
b = {**a, "file": ["caldaia.txt"]}
ver("NON SPOSTATO ANCORA" in G.sistema(stato, "sposta", b)[2] and G.sistema(stato, "sposta", b)[2] == "", "dopo, uno che non c'entra si ferma una volta; se insiste passa")
for altra in ({**b, "in": "Desktop/Lavori"}, {**b, "cartella": "Documenti/Altro"}, {**b, "file": ["mai visto.txt"]}):
    ver(G.sistema(stato, "sposta", altra)[1:] == ("", ""), "un'altra cosa non si tocca", altra)
t0 = time.time()
for brutto in ("le bollette del 2021 in " * 5000, "1 | " * 30_000, "| SI |" * 30_000, "MANCA | x " * 20_000):
    G.serve(brutto), G.letta(brutto, t), G.da_una_lista(brutto)
ver(time.time() - t0 < 3, "svelto", round(time.time() - t0, 2))

# ---- «le ultime tre buste paga» il primo di gennaio: aspettava quella di dicembre (la risposta vera dell'AI, 1/1/2027)
VERA = """1 | Bolletta della luce di Marta Riva, ottobre e novembre 2026 | NO | non richiesta dalla banca
2 | Bozza di compromesso per via delle Rose 18, prezzo da decidere, non firmata | NO | non è il compromesso firmato richiesto
3 | Busta paga di Marta Riva, agosto 2026 | NO | non è tra le ultime tre buste paga
4 | Busta paga di Marta Riva, novembre 2026 | SI | una delle ultime tre buste paga
5 | Busta paga di Marta Riva, ottobre 2026 | SI | una delle ultime tre buste paga
6 | Busta paga di Marta Riva, settembre 2026 | NO | non è tra le ultime tre buste paga
7 | Carta d'identità di Marta Riva, scade 02/06/2024 | NO | scaduta
8 | Busta paga di Elia Sarti, agosto 2026 | NO | non è tra le ultime tre buste paga
9 | Busta paga di Elia Sarti, settembre 2026 | NO | non è tra le ultime tre buste paga
10 | Busta paga di Elia Sarti, ottobre 2026 | SI | una delle ultime tre buste paga
11 | Certificazione Unica 2025 (redditi 2024) di Elia Sarti | NO | non è la CU 2026 richiesta
12 | Certificazione Unica 2026 (redditi 2025) di Elia Sarti | SI | richiesta dalla banca
13 | Carta d'identità di Elia Sarti, scade 21/09/2029 | SI | non scaduta, richiesta
14 | Contratto di affitto di via Lunga 3, Marta Riva ed Elia Sarti | NO | non richiesta
15 | Certificazione Unica 2025 (redditi 2024) di Marta Riva | NO | non è la CU 2026 richiesta
16 | Certificazione Unica 2026 (redditi 2025) di Marta Riva | SI | richiesta dalla banca
17 | Garanzia della lavatrice, comprata 3 aprile 2025 | NO | non richiesta
18 | Planimetria di via delle Rose 18 | SI | richiesta dalla banca
19 | Tessera sanitaria di Elia Sarti, scade 08/08/2030 | SI | richiesta dalla banca
20 | Busta paga di Elia Sarti, novembre 2026 | SI | una delle ultime tre buste paga
21 | Compromesso firmato di via delle Rose 18, 12 dicembre 2026 | SI | richiesto dalla banca
22 | Carta d'identità di Marta Riva, scade 14/03/2031 | SI | non scaduta, richiesta
23 | Tessera sanitaria di Marta Riva, scade 19/01/2029 | SI | richiesta dalla banca
24 | Visura catastale di garage di via dei Gelsi 4, Bruno Riva | NO | non è la casa di via delle Rose 18
MANCA | busta paga di dicembre 2026 di Marta Riva | serve come terza delle ultime tre buste paga
MANCA | busta paga di dicembre 2026 di Elia Sarti | serve come terza delle ultime tre buste paga
MANCA | visura catastale di via delle Rose 18 | quella presente è di un altro immobile (garage via dei Gelsi 4)"""
LISTA = "Documenti di tutti e due:\n- le ultime tre buste paga\n- la Certificazione Unica 2026"
nomi = dict.fromkeys([f"f{i}.pdf" for i in range(1, 25)], "x")
g = G.le_ultime(G.letta(VERA, nomi), "copiami le carte che vuole la banca", LISTA)
ver({"f4.pdf", "f5.pdf", "f6.pdf", "f9.pdf", "f10.pdf", "f20.pdf"} <= set(g["si"]) and not {"f3.pdf", "f8.pdf", "f7.pdf", "f24.pdf"} & set(g["si"]) and len(g["si"]) == 14, "tre per ciascuno, le piu' recenti che ci sono", g["si"])
ver(len(g["manca"]) == 1 and "visura" in g["manca"][0], "e quella di dicembre non manca piu'; la visura si'", g["manca"])
g = G.le_ultime(G.letta(VERA.replace("agosto 2026 | NO | non è tra le ultime tre buste paga", "agosto 2026 | SI | x"), nomi), LISTA)
ver(len([n for n in g["si"] if "paga" in g["schede"][n]]) == 6 and "f3.pdf" in g["no"], "una di troppo torna al suo posto", g["si"])
prima = G.letta(VERA, nomi)
ver(G.le_ultime(G.letta(VERA, nomi), "copiami le carte che vuole la banca") == prima, "senza «le ultime tre» non conta niente")
ver(G.le_ultime(G.letta(VERA.replace("settembre 2026 | NO | non è tra le ultime tre buste paga", "settembre 2026 | NO | è strappata a metà"), nomi), LISTA)["si"] == prima["si"], "se il motivo e' un altro, conta quello")
ver(G.le_ultime(None, LISTA) is None, "senza risposta non c'e' niente da contare")
st = {}
G.tieni(st, "Documenti/Carte", G.le_ultime(G.letta(VERA, nomi), LISTA))
st["giudicati"]["fatti"] = list(st["giudicati"]["si"])
BUGIA = "Ecco che cosa c'è ora in Mutuo:\n**Della casa:**\n- Compromesso firmato di via delle Rose 18 ✓\n- Planimetria di via delle Rose 18 ✓\n- Visura catastale ✓ (ma è del garage di via dei Gelsi 4 di Bruno Riva)\nMancano: la visura catastale di via delle Rose 18."
ver("Visura catastale ✓" in (x := G.manca(st, BUGIA)) and "Compromesso" not in x.split("Di' solo")[0], "«visura ✓», ma non l'ha copiata: si corregge", x)
st["giudicati"].pop("ricordato", None)
GIUSTA = "In Mutuo ci sono:\n- Compromesso firmato di via delle Rose 18, 12 dicembre 2026\n- Planimetria di via delle Rose 18\n- Carta d'identità di Marta Riva, scade 14/03/2031\n- Certificazione Unica 2026 (redditi 2025) di Marta Riva\n- Buste paga di Marta Riva: settembre, ottobre e novembre 2026\n\nHo lasciato fuori:\n- Visura catastale di garage di via dei Gelsi 4, Bruno Riva\n- Carta d'identità di Marta Riva, scade 02/06/2024\n\nManca la visura catastale di via delle Rose 18."
ver(G.manca(st, GIUSTA) == "", "la risposta giusta passa", G.manca(st, GIUSTA))
# ---- un nome inventato fra gli altri, e il giudizio giusto non serviva piu' a niente (AI vera, 1/1/2027)
st = {}
G.tieni(st, "Documenti/Carte", G.le_ultime(G.letta(VERA, nomi), LISTA), [*nomi, "casa.heic"])
si = list(st["giudicati"]["si"])
a, detto, no = G.sistema(st, "copia", {"azione": "copia", "cartella": "Documenti/Carte", "file": ["CI Marta.pdf", "F3.pdf", "f4.pdf", "f24.pdf"], "in": "Desktop/Mutuo"})
ver(a["file"] == si and not no and "CI Marta.pdf" in detto and "nomi inventati" in detto and "f3.pdf" in detto, "valgono quelli giudicati", (a, detto[:600]))
ver(G.sistema(st, "copia", {"azione": "copia", "cartella": "Documenti/Carte", "file": ["CI Marta.pdf", "CU.pdf"], "in": "Desktop/Mutuo"})[0]["file"] == si, "anche se erano tutti inventati")
a, detto, no = G.sistema(st, "copia", {"azione": "copia", "cartella": "Documenti/Carte", "file": ["f4.pdf", "casa.heic"], "in": "Desktop/Mutuo"})
ver(a["file"] == [*si, "casa.heic"] and "inventati" not in detto, "una foto che non si legge resta com'ha detto", a)
sola = {"azione": "copia", "cartella": "Documenti/Carte", "file": ["casa.heic"], "in": "Desktop/Mutuo"}
ver(G.sistema(st, "copia", sola) == (sola, "", ""), "e da sola passa")
giusta = {"azione": "copia", "cartella": "Documenti/Carte", "file": si, "in": "Desktop/Mutuo"}
ver(G.sistema(st, "copia", giusta) == (giusta, "", ""), "quella giusta passa com'e'")
# ---- due posti, e il si' e' uno solo: nel cestino finivano anche quelle da copiare (ricontrollo dell'1/1/2027)
for due in ("Nella cartella Casa, nei Documenti: le bollette del 2020 buttale nel cestino, quelle del 2024 copiale in Commercialista sul desktop. Guarda dentro, che i nomi non dicono l'anno",
            "Le fatture del 2024 copiale in Commercialista, quelle del 2020 eliminale", "Le fatture del 2024 mettile in Commercialista e quelle del 2023 in Archivio, guarda dentro"):
    ver(not G.serve(due, "Documenti/Casa"), "due posti: non decide l'app", due)
for uno in ("Nella cartella Casa le bollette del 2020 buttale nel cestino, guarda dentro che i nomi non dicono l'anno", "Le bollette dal 2021 in giù mettimele nella cartella Da buttare, la data guardala dentro",
            "Copiami nella cartella Mutuo sul desktop le carte che vuole la banca. Quelle di prima non cancellarle", "Sposta in Commercialista le fatture del 2024 che stanno in Casa, guarda dentro"):
    ver(G.serve(uno, "Documenti/Casa"), "un posto solo: si'", uno)
fine()
