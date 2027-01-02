"""Il cartello degli allergeni dei piatti (app/tabella_allergeni.py), 2/1/2027. Piatti, marche e persone inventati."""
import re
import time

from casa_finta import fine, ver

from app import tabella_allergeni as T

CHIEDE = "Mi fai il cartello degli allergeni dei miei piatti? Il ricettario è nel Word, le schede dei prodotti comprati nei PDF."
RICETTE = """RICETTARIO DELLA ROSTICCERIA VERDOLINI
Con l'asterisco i prodotti comprati già pronti.

Insalata di mare
200 g di gamberetti, 1 costa di sedano, maionese Fior d'Oro*, sale q.b.

Lasagne
pasta all'uovo, ragù, besciamella, parmigiano

Ragù
carne macinata, sedano, carota, vino rosso e passata di pomodoro

Patatine fritte
patatine Croccantella*, olio di semi

Cotoletta: pollo, 2 uova, pane grattugiato e ketchup Rubino*
"""
MAIONESE = """SCHEDA TECNICA
Maionese Fior d'Oro 5 kg
Ingredienti: olio di semi di girasole 70%, acqua, tuorlo d'UOVO 6%, aceto di vino,
zucchero, sale, farina di SENAPE.
Può contenere tracce di SOIA e
LATTE. Senza glutine.
Conservare in luogo fresco e asciutto.
"""
PATATINE = "Patatine Croccantella\nIngredienti: patate, olio di girasole, sale.\n"
TESTI = {"Ricette/ricettario.docx": RICETTE, "Schede/maionese.pdf": MAIONESE, "Schede/patatine.pdf": PATATINE}


def voci(testo):
    return {p["piatto"]: [n + "*" * c for n, c in p["ingredienti"]] for p in T.piatti(testo)}


def di(ingrediente):
    """(quelli certi, quelli in dubbio) di un ingrediente solo, passando dal conto intero."""
    c = T.conta({"r.txt": f"Prova: {ingrediente}, acqua\nAltro: acqua, sale"})
    return {a for a, s in c["piatti"].get("Prova", {}).items() if s == "X"}, {a for d in c["dubbi_dove"].values() for a in d["allergeni"]}


# ---- quando parte
for q in (CHIEDE, "fammi una tabella con gli allergeni dei piatti della rosticceria", "mi serve il cartello degli allergeni da appendere al bar", "prepara l'elenco degli allergeni per ogni piatto", "compila la tabella allergeni", "mi fai il foglio degli allergeni per l'agriturismo",
          "crea un excel con i piatti in riga e i 14 allergeni in colonna", "mi fai una tabella coi piatti e gli allergeni metti una x dove c'è e una t per le tracce", "scrivimi per ogni piatto quali allergeni ci sono", "devo fare il cartello degli allergeni dei miei piatti me lo prepari", "non voglio sbagliare la tabella degli allergeni dei piatti, me la fai?",
          "mi serve la tabella degli allergeni che per legge devo avere in vetrina"):
    ver(T.vuole(q), f"parte: «{q[:70]}»")
for q in ("Ada è allergica alle noci, che le cucino?", "quali sono i 14 allergeni?", "che cos'è la tabella degli allergeni?", "è obbligatorio il cartello degli allergeni al bar?", "traduci il cartello degli allergeni in inglese", "stampa la tabella degli allergeni", "mi fai il menu senza allergeni?",
          "non mi serve la tabella degli allergeni", "elimina il cartello degli allergeni", "fammi una tabella dei turni", "che allergeni ci sono nella carbonara?", "mio figlio è allergico al latte, fammi un elenco di ricette", ""):
    ver(not T.vuole(q), f"non parte: «{q}»")

# ---- il ricettario, nei vari modi di scriverlo
ver(T.piatti(RICETTE)[0] == {"piatto": "Insalata di mare", "ingredienti": [("gamberetti", False), ("sedano", False), ("maionese Fior d'Oro", True), ("sale", False)]}, "quantità e asterisco", T.piatti(RICETTE)[:1])
ver(list(voci(RICETTE)) == ["Insalata di mare", "Lasagne", "Ragù", "Patatine fritte", "Cotoletta"] and voci(RICETTE)["Cotoletta"] == ["pollo", "uova", "pane grattugiato", "ketchup Rubino*"], "titolo sopra e «Piatto: a, b»", voci(RICETTE))
GIUSTO = {"Insalata di mare": ["gamberetti", "sedano", "maionese Fior d'Oro*"], "Toast": ["pane", "formaggio"]}
for nome, testo in {
    "elenco senza pallini, come esce da Word": "ANTIPASTI\nInsalata di mare\ngamberetti\nsedano\nmaionese Fior d'Oro*\nPANINI\nToast\npane\nformaggio\n* prodotti comprati già pronti",
    "pallini": "Insalata di mare\n- gamberetti 200 g\n- sedano q.b.\n- maionese Fior d'Oro (comprata)\nToast\n- 2 fette di pane\n- 50 g di formaggio",
    "asterischi che sono pallini": "Insalata di mare\n* gamberetti\n* sedano\n* maionese Fior d'Oro (confezionata)\nToast\n* pane\n* formaggio",
    "l'asterisco davanti": "Con l'asterisco i prodotti comprati.\nInsalata di mare\ngamberetti\nsedano\n* maionese Fior d'Oro\nToast\npane\nformaggio",
    "tabella": "Piatto | Ingredienti | Prodotti comprati\nInsalata di mare | gamberetti, sedano | maionese Fior d'Oro\nToast | pane; formaggio | (vuota)",
    "tabella con un ingrediente per riga": "Piatto | Ingrediente | Quantità | Comprato\nInsalata di mare | gamberetti | 200 g | no\n(vuota) | sedano | 1 costa | no\n(vuota) | maionese Fior d'Oro | 50 g | sì\nToast | pane | 2 fette | no\n(vuota) | formaggio | 50 g | no",
    "casella con più righe": "Piatto | Ingredienti\nInsalata di mare | gamberetti\nsedano\nmaionese Fior d'Oro*\nToast | pane\nformaggio",
    "ingredienti e procedimento": "Insalata di mare\nPorzioni: 4\nIngredienti:\ngamberetti\nsedano\nmaionese Fior d'Oro*\nProcedimento\nLessare i gamberetti, scolarli e condirli.\nToast\nIngredienti: pane, formaggio\nProcedimento: scaldare tutto.",
    "come nei menu": "- Insalata di mare (gamberetti, sedano, maionese Fior d'Oro*)\n- Toast (pane, formaggio)",
    "tutto su una riga": "Insalata di mare: gamberetti, sedano e maionese Fior d'Oro*. Toast: pane, formaggio. Con l'asterisco i prodotti comprati.",
    "trattino e «Ingredienti»": "Insalata di mare - Ingredienti: gamberetti, sedano, maionese Fior d'Oro*\nToast – pane, formaggio",
    "un altro segno": "I prodotti segnati con (C) sono comprati confezionati.\nInsalata di mare: gamberetti, sedano, maionese Fior d'Oro (C)\nToast: pane, formaggio",
    "asterisco = surgelato, non comprato": "* prodotto surgelato all'origine\nInsalata di mare: gamberetti*, sedano, maionese Fior d'Oro (confezionata)\nToast: pane, formaggio",
}.items():
    ver(voci(testo) == GIUSTO, f"ricettario: {nome}", voci(testo))
ver(voci("Insalata di mare\nGamberetti\nSedano\n\nToast\nPane\nFormaggio\n\nPatate\nPatate 1 kg\nOlio 1 l") == {"Insalata di mare": ["Gamberetti", "Sedano"], "Toast": ["Pane", "Formaggio"], "Patate": ["Patate", "Olio"]}, "tutto con la maiuscola, a blocchi")
ver(voci("Crocchette: patate, besciamella (latte, burro, farina), 1,5 l di latte\nToast: pane, formaggio")["Crocchette"] == ["patate", "besciamella (latte, burro, farina)", "latte"], "virgole nelle parentesi e nei numeri")
v = voci("Primi\nRiso freddo\nIngredienti:\nriso\ntonno\nSecondi\nCrocchette Dorata*\nIngredienti: crocchette Dorata*\nDolci\nTorta\nIngredienti: farina, uova")
ver(v == {"Riso freddo": ["riso", "tonno"], "Crocchette Dorata": ["crocchette Dorata*"], "Torta": ["farina", "uova"]}, "«Secondi» e «Dolci» non sono ingredienti, e un piatto può avere l'asterisco", v)
ver(T.piatti("Gentile cliente,\nil locale resterà chiuso, causa lavori, dal 3 al 7 gennaio.\nOrari: lunedì, martedì, giovedì") == [] and T.piatti("") == [], "una lettera non è un ricettario")

# ---- le schede
s = T.scheda(MAIONESE)
ver(s == {"nome": "Maionese Fior d'Oro", "contiene": {"Uova", "Senape"}, "tracce": {"Soia", "Latte"}}, "scheda: ingredienti in maiuscolo, tracce a capo, «senza glutine» non conta", s)
s = T.scheda("Ketchup Rubino\nIngredienti: pomodoro, zucchero, sale, SEDANO.\nProdotto in uno stabilimento che lavora anche UOVA, SENAPE e PESCE.\nNon contiene latte né glutine.")
ver(s and s["contiene"] == {"Sedano"} and s["tracce"] == {"Uova", "Senape", "Pesce"}, "scheda: lo stabilimento, e «non contiene»", s)
s = T.scheda("Crocchette Dorella\nContiene: latte, uova, glutine.\nPuò contenere tracce di soia, sedano e frutta a guscio (nocciole).")
ver(s and s["contiene"] == {"Latte", "Uova", "Glutine"} and s["tracce"] == {"Soia", "Sedano", "Frutta a guscio"}, "scheda: «Contiene: …» in minuscolo", s)
s = T.scheda("Torta Bella\nIngredienti: cioccolato (zucchero, può contenere SOIA), farina di FRUMENTO, UOVA, latte di cocco, farina di riso.\nConservare a temperatura ambiente.")
ver(s and s["contiene"] == {"Glutine", "Uova"} and s["tracce"] == {"Soia"}, "scheda: tracce dentro a una parentesi, poi si torna agli ingredienti", s)
s = T.scheda("Scheda prodotto: Pane per hamburger Lillo\nAllergene | Presente | Tracce\nCereali contenenti glutine | SI | NO\nUova | NO | SI\nPesce | NO | NO\nLatte e prodotti a base di latte (incluso lattosio) | SI | NO\nSemi di sesamo | SI | NO")
ver(s and s["nome"] == "Pane per hamburger Lillo" and s["contiene"] == {"Glutine", "Latte", "Sesamo"} and s["tracce"] == {"Uova"}, "scheda: la tabellina sì/no", s)
ver((T.scheda("Scheda prodotto\nNome prodotto\nSavoiardi Biscottella 400 g\nIngredienti\nZucchero, farina di GRANO tenero, UOVA.") or {}).get("nome") == "Savoiardi Biscottella", "scheda: il nome nella riga sotto")
s = T.scheda("Biscotti Lilla\nIngredienti: farina di frumento, burro, emulsionante:\nlecitina di soia, zucchero.\nArachidi e sesamo possono essere presenti in tracce.\nIdeale con pesce e pane.\nPeso netto 300 g")
ver(s and s["contiene"] == {"Glutine", "Latte", "Soia"} and s["tracce"] == {"Arachidi", "Sesamo"}, "scheda: a capo in mezzo all'elenco, «in tracce» in fondo alla frase", s)
ver(all(T.scheda(t) is None for t in (RICETTE, "", "Gentile cliente, il locale resta chiuso. Il menu contiene novità.", "Torta di mele\nIngredienti: 200 g di farina, 2 uova\nProcedimento: mescolare e infornare.")), "un ricettario, una lettera e una ricetta non sono schede")

# ---- il conto
c = T.conta(TESTI)
ver(c["piatti"]["Insalata di mare"] == {"Crostacei": "X", "Uova": "X", "Soia": "T", "Latte": "T", "Sedano": "X", "Senape": "X"}, "piatto con la scheda: X e T", c["piatti"]["Insalata di mare"])
ver(c["perche"]["Insalata di mare", "Sedano"] == "sedano" and c["perche"]["Insalata di mare", "Uova"] == "maionese Fior d'Oro (scheda)", "e dice perché", c["perche"])
ver(c["piatti"]["Lasagne"].get("Sedano") == "X" and c["perche"]["Lasagne", "Sedano"] == "ragù: sedano", "il sedano del ragù arriva nelle lasagne", c["piatti"]["Lasagne"])
ver(c["piatti"]["Patatine fritte"] == {} and c["schede_mancanti"] == {"ketchup Rubino": ["Cotoletta"]}, "una scheda senza allergeni vale; quella che manca si dice", c["schede_mancanti"])
ver(c["piatti"]["Cotoletta"] == {"Glutine": "X", "Uova": "X"}, "del prodotto senza scheda non si indovina, il resto si conta", c["piatti"]["Cotoletta"])
ver("vino rosso" in c["dubbi"] and "ketchup Rubino" in c["dubbi"] and not c["non_riconosciuti"], "i dubbi", c["dubbi"])
c = T.conta({"r.docx": "Con l'asterisco i comprati.\nToast: pane, latte, dolce Lilla*\nAltro: acqua, sale", "l.pdf": "Dolce Lilla\nContiene: zucchero.\nPuò contenere LATTE."})
ver(c["piatti"]["Toast"]["Latte"] == "X", "X vince su T", c["piatti"])
c = T.conta({"r.docx": "Panino: maionese Bellariva*, lattuga\nToast: maionese*, dado*, pane", "a.pdf": MAIONESE})
ver(c["schede_mancanti"] == {"maionese Bellariva": ["Panino"], "dado": ["Toast"]} and c["piatti"]["Toast"]["Senape"] == "X" and "dado" in c["dubbi"], "la scheda di un'altra marca non vale; senza marca sì", c["schede_mancanti"])
c = T.conta({"r.docx": "Panino: maionese*, lattuga\nToast: pane, acqua", "a.pdf": MAIONESE, "b.pdf": "Maionese Bellariva\nIngredienti: olio, UOVA.\nPeso netto 1 kg"})
ver(c["schede_mancanti"] == {"maionese": ["Panino"]}, "fra due schede che vanno bene uguale non si sceglie", c)
c = T.conta({"r.docx": "Toast: pane*, crocchette*\nPanino: ketchup*, acqua", "tutte.pdf": "SCHEDA TECNICA\nPane Lillo\nIngredienti: farina di FRUMENTO.\nSCHEDA TECNICA\nCrocchette Dorella\nIngredienti: patate, LATTE.\nPuò contenere PESCE.\nSCHEDA TECNICA\nKetchup Rubino\nIngredienti: pomodoro, SEDANO."})
ver(c["piatti"] == {"Toast": {"Glutine": "X", "Pesce": "T", "Latte": "X"}, "Panino": {"Sedano": "X"}}, "tre schede nello stesso PDF", c["piatti"])
c = T.conta({"toast.docx": "Toast\nIngredienti: pane, formaggio", "insalata.docx": "Insalata\nIngredienti: gamberi, patatine Croccantella*", "patatine.pdf": PATATINE})
ver(c["piatti"] == {"Toast": {"Glutine": "X", "Latte": "X"}, "Insalata": {"Crostacei": "X"}} and not c["schede_mancanti"], "una ricetta per file, e una scheda senza niente di speciale", c)
c = T.conta({"r.docx": "Patatine\nIngredienti: patate, sale\nProcedimento\nFriggere in olio di semi di arachidi.\nPollo: pollo, zorfana\nAllergeni: senape"})
ver(c["piatti"]["Patatine"] == {} and any("Arachidi" in d["allergeni"] for d in c["dubbi_dove"].values()) and c["piatti"]["Pollo"] == {"Senape": "X"} and c["non_riconosciuti"] == {"zorfana": ["Pollo"]}, "quello che si legge solo nel procedimento, o già scritto, non si butta; l'ingrediente sconosciuto si dice", c)
c = T.conta({"r.docx": "Il vino che usiamo contiene solfiti.\nScaloppine: vitello, farina, vino bianco\nToast: pane, formaggio"})
ver(c["piatti"]["Scaloppine"] == {"Glutine": "X", "Solfiti": "X"}, "«il vino che usiamo contiene solfiti», detto una volta", c["piatti"])

c = T.conta({"r.docx": "Pizza margherita: pomodoro, mozzarella\nInsalata: lattuga, olio"})
ver(c["piatti"]["Pizza margherita"] == {"Latte": "X"} and any("Pizza margherita" in d and x["allergeni"] == ["Glutine"] for d, x in c["dubbi_dove"].items()), "la pasta della pizza non l'ha scritta: nei dubbi", c)

c = T.conta({"r.docx": "Crema bianca: salsa rossa, latte\nSalsa rossa: crema bianca, uova\nPanino: pane, crema bianca\nBesciamella della casa: latte, farina di riso\nCannelloni: pasta fresca, besciamella della casa"})
ver(c["piatti"]["Panino"] == {"Glutine": "X", "Uova": "X", "Latte": "X"} == {**c["piatti"]["Crema bianca"], "Glutine": "X"} and c["piatti"]["Besciamella della casa"] == {"Latte": "X"}, "ricette dentro ad altre ricette, anche in cerchio", c["piatti"])
ver(voci("Toast: pane, formaggio\nSalsa: olio, uova\nOrata al forno: orata (comprata in pescheria), limone") == {"Toast": ["pane", "formaggio"], "Salsa": ["olio", "uova"], "Orata al forno": ["orata", "limone"]}, "«Salsa: …» fra i piatti è un piatto; il pesce del mercato non ha una scheda")

# ---- le trappole delle parole
for ingredienti, certi in (
    ("pane grattugiato|pane|farina 00|cous cous|birra|avena|calamarata", {"Glutine"}), ("besciamella", {"Glutine", "Latte"}), ("pesto|pesto alla genovese", {"Latte", "Frutta a guscio"}), ("acciughe|colatura di alici|uova di lompo", {"Pesce"}), ("vongole|cozze|calamari|polpo|seppie|capesante", {"Molluschi"}),
    ("gamberi|scampi|mazzancolle|polpa di granchio", {"Crostacei"}), ("latte di mandorla|noci|nocciole", {"Frutta a guscio"}), ("burro di arachidi|olio di semi di arachidi|noccioline", {"Arachidi"}), ("salsa di soia", {"Soia", "Glutine"}), ("una noce di burro|burro nocciola|mozzarella senza lattosio", {"Latte"}),
    ("uovo|maionese", {"Uova"}), ("vino bianco (contiene solfiti)", {"Solfiti"}), ("farina di lupini", {"Lupini"}), ("farina di senape", {"Senape"}), ("sedano rapa", {"Sedano"}), ("tahina", {"Sesamo"}),
    ("latte di cocco|noce moscata|noce di cocco|castagne|pinoli|farina di riso|farina di mais|farina di ceci|uva|olio di semi|lievito di birra|pesche noci|pane senza glutine|lattuga|polpa di pomodoro|salsa di pomodoro|grano saraceno|farina gialla", set())):
    male = {i: x for i in ingredienti.split("|") if (x := di(i))[0] != certi or not certi and x[1]}
    ver(not male, f"{ingredienti[:80]} → {', '.join(sorted(certi)) or 'niente'}", male)
male = {i: x for i, a in {"vino": "Solfiti", "aceto": "Solfiti", "uva passa": "Solfiti", "brodo": "Sedano", "dado": "Glutine", "salsa": "Uova", "spezie miste": "Senape", "pane di mais": "Glutine", "misto mare": "Crostacei", "olive ascolane": "Glutine", "cioccolato fondente": "Latte", "colla di pesce": "Pesce"}.items() if a not in (x := di(i))[1] or x[0]}
ver(not male, "vino, aceto, uva passa, brodo, dado, salsa, spezie miste: nei dubbi", male)

# ---- la nota
n = T.nota(TESTI, CHIEDE)
ver(n.startswith("\n\nALLERGENI DEI PIATTI, gia' contati da un programma parola per parola (ricette e schede): copia questi nella tabella, non rifarli."), "comincia così", n[:200])
ver("- Insalata di mare: X Crostacei (gamberetti), X Uova (maionese Fior d'Oro, scheda), T Soia (maionese Fior d'Oro, scheda), T Latte" in n and "ketchup Rubino (in Cotoletta)" in n and "non indovinare: lascia la casella da confermare" in n and "vino rosso" in n, "una riga per piatto, i mancanti e i dubbi", n)
ver(T.nota(TESTI, "che ore sono?") == "" and T.nota({"a.txt": "Toast: pane, formaggio"}, CHIEDE) == "" and T.nota({}, CHIEDE) == "", "se non lo chiede, o c'è un piatto solo, tace")
n = T.nota({"r.txt": "\n".join(f"Piatto {chr(65 + i // 26)}{chr(65 + i % 26)}: pane, latte" for i in range(150))}, CHIEDE)
ver(n.count("\n- ") == 120 and "altri 30 piatti" in n, "al massimo 120 piatti, e lo dice", n[-400:])

# ---- la tabella che sta per consegnare
CONTO = T.conta(TESTI)
CAPO = ["Piatto", *T.ALLERGENI]


def tabella(si="X", tr="T", no="", **cambia):
    righe = [[p, *(si if s == "X" else tr if s == "T" else no for a in T.ALLERGENI for s in [aa.get(a)])] for p, aa in CONTO["piatti"].items()]
    for dove, v in cambia.items():
        p, a = dove.split("__")
        next(r for r in righe if r[0].startswith(p))[CAPO.index(a)] = v
    return [CAPO, *righe]


ver(T.sbagliata({"fogli": [{"nome": "Allergeni", "righe": tabella()}]}, CONTO) == "", "giusta", T.sbagliata({"fogli": [{"righe": tabella()}]}, CONTO))
for nome, a in {
    "✓ e «tracce», con i trattini": {"tabella": tabella("✓", "tracce", "-")},
    "righe come dizionari": {"fogli": [{"righe": [dict(zip(CAPO, r)) for r in tabella("sì", "T", "no")[1:]]}]},
    "pallini spiegati nella legenda": {"sezioni": [{"titolo": "Allergeni", "testo": "● contiene, ○ può contenere tracce", "tabella": tabella("●", "○")}]},
    "l'asterisco per le tracce": {"tabella": tabella("x", "*")},
    "P = presente, C = contaminazione": {"sezioni": [{"testo": "P = presente; C = contaminazione possibile; A = assente", "tabella": tabella("P", "C", "A")}]},
    "i nomi lunghi del Regolamento": {"tabella": [["Piatto", "Cereali contenenti glutine", "Crostacei", "Uova e derivati", "Pesce", "Arachidi", "Soia", "Latte (incluso lattosio)", "Frutta a guscio (noci, mandorle…)", "Sedano", "Senape", "Semi di sesamo", "Anidride solforosa e solfiti", "Lupini", "Molluschi"], *tabella()[1:]]},
    "scritta a mano nel testo": {"sezioni": [{"testo": "\n".join("| " + " | ".join(r) + " |" for r in [CAPO, ["---"] * 15, *tabella()[1:]])}]},
    "(X) per le tracce": {"sezioni": [{"testo": "X = contiene, (X) = può contenere tracce", "tabella": tabella("X", "(X)")}]},
    "col motivo dentro alla casella": {"tabella": tabella("X (sì)", "T - solo tracce")},
    "«da confermare» dove manca la scheda": {"tabella": tabella(Cotoletta__Sedano="da confermare", Cotoletta__Solfiti="?")},
}.items():
    ver(T.sbagliata(a, CONTO) == "", f"passa: {nome}", T.sbagliata(a, CONTO))
e = T.sbagliata({"fogli": [{"righe": tabella(Insalata__Sedano="", Patatine__Latte="X", Insalata__Soia="", Insalata__Latte="X", Lasagne__Uova="T")}]}, CONTO)
ver("Insalata di mare / Sedano: manca la X" in e and "Patatine fritte / Latte: c'è una X e non va" in e and "Insalata di mare / Soia: manca la T" in e and "Insalata di mare / Latte: c'è una X e ci vuole la T" in e and "Lasagne / Uova: c'è una T e ci vuole la X" in e and e.count(";") == 4, "sbagliata: le cinque caselle, e solo quelle", e)
e = T.sbagliata({"tabella": tabella(Cotoletta__Sedano="X")}, CONTO)
ver("Cotoletta / Sedano" in e and "manca la scheda di ketchup Rubino" in e, "un allergene inventato per un prodotto senza scheda", e)
PIZZA = {"tabella": [CAPO, ["Pizza margherita", "X", "", "", "", "", "", "X", *[""] * 7], ["Insalata", *[""] * 14]]}
ver(T.sbagliata(PIZZA, c_ := T.conta({"r.docx": "Pizza margherita: pomodoro, mozzarella\nInsalata: lattuga, olio"})) == "", "la X sul glutine della pizza non si fa togliere", T.sbagliata(PIZZA, c_))
ver(T.sbagliata({"tabella": tabella(Lasagne__Solfiti="X")}, CONTO) == "", "su un dubbio vero non si litiga", T.sbagliata({"tabella": tabella(Lasagne__Solfiti="X")}, CONTO))
e = T.sbagliata({"tabella": [r[:9] + r[10:] for r in tabella()]}, CONTO)
ver(e.startswith("manca la colonna Sedano") and ";" not in e, "una colonna che manca", e)
meta = [{"righe": [[r[0], *r[1:8]] for r in tabella()]}, {"righe": [[r[0], *r[8:]] for r in tabella()]}]
ver(T.sbagliata({"fogli": meta}, CONTO) == "", "gli allergeni divisi in due tabelle", T.sbagliata({"fogli": meta}, CONTO))
ver(all(T.sbagliata(a, CONTO) == "" for a in ({}, {"tabella": [["Nome", "Telefono"], ["Ada", "1"]]}, {"testo": "ciao"}, {"fogli": "x", "sezioni": [None, 3]}, {"tabella": [CAPO, ["Zuppa", *["X"] * 14]]})) and T.sbagliata({"tabella": tabella()}, {}) == "", "se non è quella tabella, tace")
e = T.sbagliata({"tabella": [CAPO, *([p, *["X"] * 14] for p in CONTO["piatti"])]}, {"piatti": {p: {} for p in CONTO["piatti"]}})
ver(e.count(" / ") == 30 and re.search(r"; e altre \d\d caselle\Z", e), "al massimo trenta", e[-200:])

# ---- testi enormi
t0 = time.process_time()
tempi = {}
for pezzo in ("a", "a ", "1 ", "a, ", "(", "* ", "*", "A: b, ", "latte ", "senza ", "pane, ", "può contenere ", "Ingredienti: ", "contiene latte ", "- ", " | ", "x\n", "Pane\n", "pane, latte\n", "Ab: pane, latte\n", "ingredienti\n", "scheda \n", "vino ", "1,5 ", "sì ", "é\n\n", "'d ", "e e ", "allergeni "):
    t1 = time.process_time()
    lungo = (pezzo * 200_000)[:200_000]
    T.vuole(lungo), T.piatti(lungo), T.scheda(lungo), T.nota({"a": lungo, "b": "Toast: pane, " + lungo}, CHIEDE), T.sbagliata({"testo": lungo, "tabella": [[lungo] * 9, CAPO, ["Toast", lungo]]}, CONTO)
    tempi[pezzo] = round(time.process_time() - t1, 2)
t1 = time.process_time()
T.sbagliata({"tabella": [CAPO + ["Altro"] * 60, *([f"Piatto {i}"] * 75 for i in range(3000))]}, {"piatti": {f"Piatto{i} x": {"Latte": "X"} for i in range(400)}})
tempi["tabella enorme"] = round(time.process_time() - t1, 2)
ver(time.process_time() - t0 < 40 and max(tempi.values()) < 6, "testi enormi", sorted(tempi.items(), key=lambda x: -x[1])[:8])

# ---- le schede col nome del fornitore in cima, e sotto il prodotto (2/1/2027: prendeva «Grossalimenti Verdolini» per il prodotto, e cinque schede su sette risultavano mancanti)
def del_fornitore(che, formato, dentro, tracce=""):
    return f"GROSSALIMENTI VERDOLINI\nScheda del prodotto\n{che}\n{formato}\nIngredienti:\n{dentro}\n{tracce}\nGli allergeni sono scritti in maiuscolo.\nConservare in luogo fresco e asciutto.\n"


BANCO = {"Documenti/ricette.docx": "Che cosa c'è nei piatti del banco\nDove c'è l'asterisco è un prodotto che compro già fatto: quello che c'è dentro sta nella sua scheda.\nCannelloni\npasta fatta da noi (farina, uova), ricotta, besciamella pronta*\nInsalata di polpo\npolpo, patate, sedano, olio d'oliva\nGnocchi al pesto\ngnocchi (patate, farina), pesto pronto*\nVitello tonnato\nvitello, maionese*, tonno\nRiso speziato\nriso, zenzero, miscela di spezie*\n",
         "Documenti/schede/scheda_B1.pdf": del_fornitore("BESCIAMELLA PRONTA", "brick da 1 litro", "LATTE scremato, farina di FRUMENTO, burro (LATTE), sale.", "Può contenere tracce di SOIA."),
         "Documenti/schede/scheda_M5.pdf": del_fornitore("MAIONESE", "secchiello da 5 kg", "olio di semi di girasole, tuorlo d'UOVO, aceto di mele, SENAPE."),
         "Documenti/schede/scheda_P1.pdf": del_fornitore("PESTO PRONTO", "vaso da 1 kg", "basilico, ANACARDI, formaggio (LATTE, sale, lisozima da UOVO), aglio.", "Può contenere tracce di ARACHIDI."),
         "Documenti/schede/scheda_S1.pdf": del_fornitore("BASTONCINI DI SURIMI", "busta da 1 kg", "polpa di PESCE, amido di FRUMENTO, albume d'UOVO.", "Può contenere tracce di MOLLUSCHI.")}
VOGLIO = {"Cannelloni": {"Glutine": "X", "Uova": "X", "Latte": "X", "Soia": "T"}, "Insalata di polpo": {"Sedano": "X", "Molluschi": "X"}, "Gnocchi al pesto": {"Glutine": "X", "Uova": "X", "Latte": "X", "Frutta a guscio": "X", "Arachidi": "T"}, "Vitello tonnato": {"Uova": "X", "Senape": "X", "Pesce": "X"}, "Riso speziato": {}}
c_ = T.conta(BANCO)
ver(c_["piatti"] == VOGLIO and list(c_["schede_mancanti"]) == ["miscela di spezie"], "il fornitore in cima non è il prodotto", (c_["piatti"], c_["schede_mancanti"]))
una = {k: v for k, v in BANCO.items() if "B1" in k or "ricette" in k}
ver(T.conta(una)["piatti"]["Cannelloni"] == VOGLIO["Cannelloni"], "anche con una scheda sola", T.conta(una)["piatti"]["Cannelloni"])
due = {**BANCO, "Documenti/schede/a.pdf": "MAIONESE\nFior d'Oro\nIngredienti: UOVA, olio.\nSenza glutine.", "Documenti/schede/b.pdf": "MAIONESE\nCampoverde\nIngredienti: UOVA, olio, SENAPE.\nPuò contenere tracce di PESCE."}
ver("maionese" in T.conta({k: v for k, v in due.items() if "M5" not in k})["schede_mancanti"], "due maionesi diverse: non sceglie")

ALLO_STESSO_MODO = "Mi serve la tabella degli allergeni da tenere sul banco. È allergeni, un Excel nei Documenti: ho fatto solo la riga dell'insalata, mi fai tutte le altre allo stesso modo? Gli ingredienti sono in ricette, sempre lì, e le schede in PDF nella cartella schede. Una X dove l'allergene c'è e una T dove ci sono solo tracce. Se di un prodotto manca la scheda dimmelo."
righe_ = [["Piatto", *T.ALLERGENI], ["Insalata di polpo", *(VOGLIO["Insalata di polpo"].get(a_, "") for a_ in T.ALLERGENI)], *([p_, *[""] * 14] for p_ in VOGLIO if p_ != "Insalata di polpo"), ["X = c'è   T = tracce   vuota = non c'è", *[""] * 14]]
foglio_ = "[Foglio: Banco]\n" + "\n".join(" | ".join(c or "(vuota)" for c in r) for r in righe_)
pronte = T.chiamate({**BANCO, "Documenti/allergeni.xlsx": foglio_}, c_, ALLO_STESSO_MODO)
ver(len(pronte) == 1 and pronte[0][1]["foglio"] == "Banco" and [r["Piatto"] for r in pronte[0][1]["righe"]] == ["Cannelloni", "Gnocchi al pesto", "Vitello tonnato", "Riso speziato"], "le righe vuote, e non quella già fatta", pronte)
ver({k: v for k, v in pronte[0][1]["righe"][0].items() if k != "Piatto"} == VOGLIO["Cannelloni"] and set(list(pronte[0][1]["righe"][3].values())[1:]) == {"?"} and len(pronte[0][1]["righe"][3]) == 15, "le X e le T; e un «?» dove la scheda manca", pronte[0][1]["righe"])
ver(T.sbagliata(pronte[0][1], c_) == "", "la chiamata pronta è giusta", T.sbagliata(pronte[0][1], c_))
ver(T.chiamate({**BANCO, "Documenti/allergeni.xlsx": foglio_.replace("X", "sì")}, c_, ALLO_STESSO_MODO)[0][1]["righe"][0]["Latte"] == "sì", "coi segni che usa già l'utente")
ver(T.chiamate({**BANCO, "Documenti/allergeni.xlsx": foglio_, "Documenti/copia.xlsx": foglio_}, c_, ALLO_STESSO_MODO) == [] and T.chiamate(BANCO, c_, ALLO_STESSO_MODO) == [] and T.chiamate({**BANCO, "a.xlsx": foglio_}, c_, "che cosa sono gli allergeni?") == [], "due tabelle, nessuna, o una domanda: niente di pronto")
stato_ = {"allergeni_contati": c_}
storta = {"che": "compila", "righe": [{"Piatto": "Gnocchi al pesto", "Glutine": "X", "Latte": "X", "Uova": "", "Frutta a guscio": "", "Senape": "", "Soia": ""}]}
ver("NON SCRITTO ANCORA" in T.fermo(stato_, storta) and T.fermo(stato_, storta) == "" and T.fermo({}, storta) == "" and T.fermo({"allergeni_contati": c_}, pronte[0][1]) == "", "la X che manca: fermata una volta, e quella giusta mai")

# ---- la richiesta intera: l'AI lascia fuori l'uovo del pesto, poi dice di aver finito
import docx  # noqa: E402
import openpyxl  # noqa: E402
from casa_finta import DOC, jack, pulita  # noqa: E402

pulita()
(DOC / "schede").mkdir(parents=True, exist_ok=True)
w_ = openpyxl.Workbook()
w_.active.title = "Banco"
for r_ in righe_:
    w_.active.append([c or None for c in r_])
w_.save(DOC / "allergeni.xlsx")
d_ = docx.Document()
for r_ in BANCO["Documenti/ricette.docx"].strip().split("\n"):
    d_.add_paragraph(r_)
d_.save(DOC / "ricette.docx")
for k_, v_ in BANCO.items():
    if k_.endswith(".pdf"):
        (DOC / "schede" / (k_.rsplit("/", 1)[1][:-4] + ".txt")).write_text(v_, encoding="utf-8")
r, volte = jack(ALLO_STESSO_MODO.replace("in PDF ", ""), [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["allergeni.xlsx", "ricette.docx"]})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/schede", "file": "*"})],
                *["Ho riempito la tabella degli allergeni: manca la scheda della miscela di spezie, chiedila al fornitore."] * 4)
g_ = openpyxl.load_workbook(DOC / "allergeni.xlsx").active
fatte = {x[0]: {a_: v for a_, v in zip(T.ALLERGENI, x[1:]) if v} for x in g_.iter_rows(min_row=2, max_row=6, values_only=True)}
ver({k: v for k, v in fatte.items() if k != "Riso speziato"} == {k: v for k, v in VOGLIO.items() if k != "Riso speziato"} and set(fatte["Riso speziato"].values()) == {"?"}, "la tabella l'ha riempita l'app, giusta", fatte)
ver("miscela di spezie" in r["reply"], "e la risposta dice che cosa manca", r["reply"])
# ---- il revisore, 2/1/2027: allergeni dati per assenti senza un dubbio. Per ognuno: quelli di sicuro, e quelli da guardare (fra parentesi: almeno questi)
IN_BREVE = {"G": "Glutine", "C": "Crostacei", "U": "Uova", "P": "Pesce", "A": "Arachidi", "S": "Soia", "L": "Latte", "F": "Frutta a guscio", "Sd": "Sedano", "Sn": "Senape", "Ss": "Sesamo", "So": "Solfiti", "M": "Molluschi"}
for cose, sicuri, dubbi in (
        ("Nutella|pane e Nutella", "S L F", ""), ("gallinella|filetti di gallinella|gallinella di mare|razza|ali di razza|spatola|san pietro|scorfano|palombo|coda di rospo|baccalà|carpa|muggine|sugarello|pagello|mormora|tinca|bianchetti|stocco", "P", ""), ("salsa olandese", "U L", ""), ("patate al gratin|patate gratinate", "", "L G"),
        ("farina di riso e 00|farina di mais e 00|farina di riso o normale|farina tipo 1|farina di mais e di frumento", "G", ""), ("caffelatte|caffè latte|cappuccino|crema di whisky|Baileys|polenta concia|quartirolo|edamer|Piave", "L", ""), ("quiche|quiche lorraine|tiramisù|zuppa inglese|canederli", "G U L", ""),
        ("soufflé", "U", "L"), ("crema inglese|crème brûlée|crème caramel|crema catalana", "U L", ""), ("waffle|pancake|crêpes|crepes|crespelle", "", "G U L"), ("granola|muesli|müsli", "G", "F L"), ("vitello tonnato", "P", "U"), ("croccante", "", "F"), ("croccante di mandorle", "F", ""), ("würstel|wurstel|würstel di pollo", "", "L S G"),
        ("Philadelphia|filadelfia|panna|fiocchi di latte", "L", ""), ("Kinder Bueno", "G L S F", ""), ("Kinder cioccolato", "L S", "F"), ("Ovomaltina", "G L", "S"), ("Oreo", "G S", "L"), ("kamut|farro|couscous|cous cous|bulgur|freekeh|tigelle|wrap|gnocco fritto|focaccine", "G", ""), ("seitan", "G", "S"), ("surimi", "P C", "U G"), ("salsa Worcester|worcester", "", "P G"),
        ("spätzle", "G U", "L"), ("granciporro", "C", ""), ("spagnolette", "A", ""), ("passito|vino cotto", "", "So"), ("cordon bleu", "G L", "U"), ("fritto misto|frittura mista", "", "G P C M"), ("minestrone|battuto|caponata", "", "Sd"), ("crema|crema al limone", "", "U L"), ("crema di nocciole", "F", "L"), ("gelato alla nocciola", "L F", ""), ("panna vegetale o fresca", "L", "S"),
        ("affettato vegetale|burger vegetale", "", "S G"), ("grana padano", "L", "U"), ("gamberi", "C", "So")):
    for cosa in cose.split("|"):
        x, _t, f = T._di(cosa)
        ver(set(x) >= {IN_BREVE[k] for k in sicuri.split()} and set(x) | set(f) >= {IN_BREVE[k] for k in dubbi.split()}, f"{cosa}: {sicuri or 'nessuno di sicuro'}, da guardare {dubbi or '-'}", (x, list(f)))
for cosa in ("gallina|gallinella ruspante|carne di razza piemontese|tartufo bianchetto|pollo alla cacciatora|olio per frittura|patate fritte|patatine fritte|stelline di zucchero|tubetto di concentrato di pomodoro|muscolo di manzo|crema di riso|gallette di riso|tisana|farina di riso|farina di mais|pane senza glutine|latte di riso|prosciutto crudo|lievito di birra|pasta di zucchero|salsa di pomodoro|"
             "pasta reale di manzo|filetto di manzo|caffè|verdure grigliate").split("|"):
    x, t, f = T._di(cosa)
    ver(not x and not t and not f, f"{cosa}: niente, e nessun dubbio", (x, t, f))
ver(set(T._di("quiche senza glutine")[0]) == {"Uova", "Latte"} and "Glutine" not in T._di("pancake senza glutine")[2] and not {"Latte", "Uova"} & {*T._di("tiramisù vegano")[0], *T._di("tiramisù vegano")[2]} and not {"Latte", "Uova"} & {*T._di("pancake vegani")[2]}, "«senza glutine» e «vegano» valgono anche per i piatti composti")
ver(T._di("crème brûlée")[0]["Latte"] == "crème brûlée", "il perché resta scritto come nel ricettario", T._di("crème brûlée"))
c = T.conta({"r.docx": "RICETTARIO\n\nPane e Nutella\nIngredienti: pane, Nutella\n\nGallinella al forno\nIngredienti: gallinella, patate, olio\n\nAsparagi olandesi\nIngredienti: asparagi, salsa olandese\n\nFrittelle\nIngredienti: farina di riso e 00, zucchero\n\nPatatine\nIngredienti: patate, olio di girasole\n"})
ver({k: set(v) for k, v in c["piatti"].items()} == {"Pane e Nutella": {"Glutine", "Soia", "Latte", "Frutta a guscio"}, "Gallinella al forno": {"Pesce"}, "Asparagi olandesi": {"Uova", "Latte"}, "Frittelle": {"Glutine"}, "Patatine": {}.keys() | set()}, "cinque piatti del revisore", c["piatti"])

# ---- fermo: fa aggiungere quelle che mancano, non fa MAI togliere una X
RIGA = lambda p, **s: [p, *(s.get(a.split()[0], "") for a in T.ALLERGENI)]  # noqa: E731
CINQUE = {"Pane e Nutella": "Glutine Soia Latte Frutta", "Gallinella al forno": "Pesce", "Asparagi olandesi": "Uova Latte", "Frittelle": "Glutine", "Patatine": ""}
foglio = lambda **piu: {"tabella": [["Piatto", *T.ALLERGENI], *(RIGA(p, **{a: "X" for a in aa.split()}, **piu.get(p.split()[0], {})) for p, aa in CINQUE.items())]}  # noqa: E731
ver(T.fermo({"allergeni_contati": c}, foglio()) == "", "la tabella giusta passa", T.fermo({"allergeni_contati": c}, foglio()))
ver(T.fermo({"allergeni_contati": c}, foglio(Patatine={"Latte": "X", "Sedano": "T"}, Frittelle={"Uova": "X"})) == "", "una X o una T in più, messe dall'AI, non le fa togliere", T.fermo({"allergeni_contati": c}, foglio(Patatine={"Latte": "X"})))
storta = {"tabella": [["Piatto", *T.ALLERGENI], *(RIGA(p, **{a: "X" for a in aa.split() if (p, a) != ("Gallinella al forno", "Pesce")}, **({"Senape": "X"} if p == "Patatine" else {})) for p, aa in CINQUE.items())]}
e = T.fermo({"allergeni_contati": c}, storta)
ver("Gallinella al forno / Pesce: manca la X" in e and "Senape" not in e and "non va" not in e and "togli" not in e, "chiede solo quella che manca", e)
ver("Patatine / Senape: c'è una X e non va" in T.sbagliata(storta, c), "il confronto intero la vede lo stesso")

# ---- le schede: «non si può escludere», «possibile presenza», lo stato scritto voce per voce. (la frase, «contiene | tracce»)
BASE = "Scheda tecnica\nProdotto: Dado vegetale\nIngredienti: sale, estratto di lievito, carota, cipolla.\n"
for f, vuole in (('Non si può escludere la presenza di sedano.', '|Sedano'),
            ('Non si possono escludere tracce di sedano e latte.', '|Sedano,Latte'),
            ("Non si puo' escludere la presenza accidentale di sedano.", '|Sedano'),
            ('Non si esclude la presenza di sedano e latte.', '|Sedano,Latte'),
            ('Non è esclusa la presenza di latte.', '|Latte'),
            ('Non è possibile escludere la presenza di soia.', '|Soia'),
            ('Non possiamo escludere tracce di uova.', '|Uova'),
            ("Non si garantisce l'assenza di glutine.", '|Glutine'),
            ('Non è possibile garantire la totale assenza di arachidi.', '|Arachidi'),
            ("Non possiamo garantire l'assenza di latte.", '|Latte'),
            ('Possibile presenza di sedano.', '|Sedano'),
            ('Possibile presenza accidentale di sedano, soia.', '|Sedano,Soia'),
            ('Eventuale presenza di tracce di sedano.', '|Sedano'),
            ('Eventuali residui di latte.', '|Latte'),
            ('Potrebbe contenere sedano.', '|Sedano'),
            ('Prodotto in uno stabilimento dove si lavorano sedano e latte.', '|Sedano,Latte'),
            ('Prodotto in uno stabilimento che lavora anche uova, latte e soia.', '|Uova,Latte,Soia'),
            ('Prodotto in un laboratorio che utilizza anche latte e uova.', '|Latte,Uova'),
            ('Rischio di contaminazione crociata: sedano, latte.', '|Sedano,Latte'),
            ('Nello stesso stabilimento si utilizzano sedano e senape.', '|Sedano,Senape'),
            ('Può contenere tracce di sedano, latte e uova.', '|Sedano,Latte,Uova'),
            ('Contaminazioni possibili: sedano.', '|Sedano'),
            ('Cross contamination: sedano', '|Sedano'),
            ('Cross-contamination: sedano, latte', '|Sedano,Latte'),
            ('Tracce: sedano', '|Sedano'),
            ('Può contenere SEDANO. Non contiene LATTE.', '|Sedano'),
            ('Non contiene glutine, può contenere sedano.', '|Sedano'),
            ('Senza glutine e senza latte; tracce di sedano possibili.', '|Sedano'),
            ('Senza glutine e senza latte, possibili tracce di sedano.', '|Sedano'),
            ('Senza glutine, prodotto in uno stabilimento che lavora sedano.', '|Sedano'),
            ('Senza glutine ma con tracce di sedano.', '|Sedano'),
            ('Non contiene tracce di sedano.', '|'),
            ('Non contiene glutine né tracce di latte.', '|'),
            ('Senza tracce di glutine.', '|'),
            ('Assenza di contaminazione da glutine.', '|'),
            ('Assenza di arachidi nello stabilimento.', '|'),
            ('Non contiene latte, uova e soia.', '|'),
            ('Senza glutine. Senza lattosio.', '|'),
            ('Nello stabilimento non si utilizzano arachidi.', '|'),
            ('Allergeni: sedano (tracce).', '|Sedano'),
            ('Allergeni: sedano (in tracce), latte.', 'Latte|Sedano'),
            ('Allergeni: sedano (possibili tracce), latte (presente).', 'Latte|Sedano'),
            ('Allergeni: sedano, latte in tracce.', 'Sedano|Latte'),
            ('Allergeni: sedano, soia e latte in tracce.', 'Sedano|Soia,Latte'),
            ('Allergeni: sedano; latte in tracce.', 'Sedano|Latte'),
            ('Allergeni: nessuno. Può contenere sedano.', '|Sedano'),
            ('Allergeni: glutine (assente), sedano (presente), latte (assente).', 'Sedano|'),
            ('Allergeni: glutine (no), sedano (sì), latte (no).', 'Sedano|'),
            ('Allergeni: glutine (-), sedano (+), latte (-).', 'Sedano|'),
            ('glutine (assente), sedano (presente)', 'Sedano|'),
            ('Allergeni: glutine no, sedano sì, latte no.', 'Sedano|'),
            ('Allergeni: Glutine: no, Sedano: sì, Latte: tracce', 'Sedano|Latte'),
            ('Allergeni: glutine assente, sedano presente, latte assente', 'Sedano|'),
            ('Glutine: assente; Sedano: presente; Latte: in tracce', 'Sedano|Latte'),
            ('Glutine -, sedano +, latte -', 'Sedano|'),
            ('Glutine: no\nSedano: sì\nLatte: in tracce\nUova: non presenti\nSenape: può contenere', 'Sedano|Latte,Senape'),
            ('Glutine: -\nSedano: +\nLatte: +', 'Sedano,Latte|'),
            ('Allergeni:\n- Glutine: assente\n- Senape: può essere presente\n- Sedano: presente', 'Sedano|Senape'),
            ('Allergeni:\nSenape: può essere presente', '|Senape'),
            ('Può contenere: latte (sì), soia (no)', '|Latte'),
            ('Può contenere: latte, soia, sedano', '|Latte,Soia,Sedano'),
            ('Può contenere:\n- latte\n- soia', '|Latte,Soia'),
            ('Contiene: sedano. Assenti: glutine, latte, uova.', 'Sedano|'),
            ('Allergeni presenti nello stabilimento: latte, soia, sesamo', '|Latte,Soia,Sesamo'),
            ('Allergeni presenti: latte, soia', 'Latte,Soia|'),
            ('Allergeni (Reg. UE 1169/2011): latte, soia', 'Latte,Soia|'),
            ('Allergeni in tracce: latte, soia', '|Latte,Soia'),
            ('Allergeni assenti: latte, soia', '|'),
            ('Allergeni: ☐ glutine ☒ sedano ☐ latte', 'Sedano|'),
            ('Presenza di latte e soia.', 'Latte,Soia|'),
            ('Prodotto idoneo a chi è allergico al latte.', '|'),
            ('Prodotto idoneo ai celiaci. Contiene sedano.', 'Sedano|'),
            ('Non adatto a chi è allergico al sedano.', '|Sedano'),
            ('Non idoneo a soggetti allergici al latte.', '|Latte'),
            ('Soia e latte possono essere presenti in tracce.', '|Soia,Latte'),
            ('Possono essere presenti tracce di soia e latte.', '|Soia,Latte'),
            ('Contiene latte; la senape può essere presente.', 'Latte|Senape'),
            ('Contiene latte e può contenere soia.', 'Latte|Soia'),
            ('Contiene latte. Può contenere altri cereali contenenti glutine.', 'Latte|Glutine'),
            ('Contiene tracce di latte.', '|Latte'),
            ('Contiene: latte (pastorizzato), uova (fresche)', 'Latte,Uova|'),
            ('Contiene: latte (non pastorizzato), uova', 'Latte,Uova|'),
            ('Glutine | presente\nLatte | in tracce\nUova | non presente\nSedano | può contenere', 'Glutine|Latte,Sedano'),
            ('Allergene | Contiene | Può contenere\nGlutine | + | -\nLatte | - | +', 'Glutine|Latte'),
            ('May contain milk and soy.', '|Latte,Soia'),
            ('Conservare in luogo fresco. In presenza di muffa non consumare.', '|')):
    s = T.scheda(BASE + f)
    x, t = ({a.strip() for a in p.split(",") if a.strip()} for p in vuole.split("|"))
    ver(s and (s["contiene"], s["tracce"]) == (x, t), f"scheda: {' / '.join(f.split(chr(10)))[:90]}", s)
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('quali piatti hanno glutine, latte o uova? fammi una tabella', 1), ('fammi una lista della spesa per ricette con latte e uova', 0), ('che ricette ci sono con pesce e patate?', 0)):
    ver(bool(T.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
