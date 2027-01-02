"""Un controllo nuovo non deve rovinare quello che è giusto: i casi trovati dal revisore il 2/1/2027, tutti insieme. Nomi inventati."""
import asyncio


import docx
from casa_finta import DOC, DOWN, SC, fine, jack, ver

from app import appunti_interi, con_un_programma, diapositive_contate, documenti_nominati, fatti_in_tabella, formato, foto_di_chi, mai_aperti, mail_da_pesare, note_interne, programmino, somme, testo_interno

st = lambda c, **k: {"chiesto": c, "user_message": c, "richiesta_intera": c, **k}  # noqa: E731

# 1. la somma: pane 10, verdura 20 e carne 30 fanno 60
for righe, atteso in (("pane 10 €\ncarne 30 €\nverdura 20 €", "60"), ("luce 50 €\ngas 50 €\nacqua 100 €", "200"), ("andata 120 km\nritorno 60 km\ngiro 60 km", "240"), ("prezzo 6400 €\nacconto 1920 €\nsaldo 4480 €", "in tutto fanno 6400")):
    t = somme.riga_per_riga(righe)
    ver(f"{atteso} " in t.split("Se all'utente")[0].split("\n")[-1], f"la somma: {atteso}", t)

# 3. la tabella dei fatti
E = "- 14/09/2026: Firma.\n- 16/11/2026: Saldo.\n- 29/10/2026: Consegna."
doc = lambda **k: {"formato": "word", "titolo": "Storia", "sezioni": [{"titolo": "I fatti", "testo": E}], **k}  # noqa: E731
for chiesto, a in (("la storia in ordine. Niente tabelle: solo un elenco", doc()), ("la storia, e una tabella dei pagamenti", doc(tabella="Voce | Importo\nAcconto | 1920")), ("la storia, e una tabella dei pagamenti", doc(tabella=["Voce | Importo", "Acconto | 1920"])),
                   ("guarda la tabella in consegne.xlsx e scrivimi una relazione", doc()), ("fammi una tabella dei periodi", doc(sezioni=[{"titolo": "", "testo": "- 14/09/2026 - 16/09/2026: fiera\n- 20/09/2026 - 22/09/2026: mercato\n- 1/10/2026 - 3/10/2026: sagra"}]))):
    ver(fatti_in_tabella.a_posto(a, chiesto)[0] == a, f"resta com'è: {chiesto[:50]}", fatti_in_tabella.a_posto(a, chiesto)[0])
tab = doc(tabella=[["Giorno", "Che cosa"], ["14/09/2026", "b"], ["16/11/2026", "c"], ["29/10/2026", "a"]], sezioni=[])
for chiesto in ("in una tabella, dalla più cara, dal primo all'ultimo", "in una tabella in fila in ordine alfabetico", "una tabella in ordine cronologico, prima le più recenti"):
    ver(fatti_in_tabella.a_posto(tab, chiesto)[0] == tab, f"l'ordine l'ha scelto lui: {chiesto[17:60]}")
ver(fatti_in_tabella.a_posto(doc(), "fammi una tabella con le gite, dalla prima all'ultima")[0]["tabella"][0] == ["Giorno", "Che cosa"], "il titolo della colonna non inventa")

# 4. le mail
IO = "Ada Conti <ada@x.it>"
mail = lambda da, a, data, ogg, corpo: f"MAIL SALVATA\nDa: {da}\nA: {a}\nData: {data}\nOggetto: {ogg}\n\n{corpo}\n"  # noqa: E731
for ogg, corpo in (("Consegna della cucina", "Gentile cliente,\nla consegna della cucina slitta al 20 dicembre. Per scusarci le offriamo uno sconto del 5 per cento."), ("Volo cancellato", "Gentile cliente, il volo del 3 dicembre è cancellato. Le offriamo un buono sconto oppure il rimborso."),
                   ("Fine della promozione", "Gentile cliente, dal 1 gennaio la promozione non vale più e l'abbonamento passa a 45 euro."), ("Modifica del contratto", "Gentile cliente, lo sconto attivo sulla sua linea termina il 31/12.")):
    ver(mail_da_pesare.pubblicita({"a.eml": mail("Ditta <i@m.it>", IO, "01/12/2026, 10:00", ogg, corpo)}) == [], f"è un fatto: {ogg}")
ver(mail_da_pesare.pubblicita({"a.eml": mail("Mobili <i@m.it>", IO, "01/12/2026, 10:00", "Offerte di Natale", "Divani al 30 per cento in meno, per tutti i nostri clienti!")}) == ["a.eml"], "la pubblicità vera si riconosce")
due = lambda a, b: mail_da_pesare.ci_ripensa({f"m{i}.eml": mail("Greta <g@x.it>", "P <p@p.it>", f"0{i + 1}/12/2026, 10:00", ("Re: " if i else "") + "Chiavi", c) for i, c in enumerate((a, b))})  # noqa: E731
for b in ("Scusate il disturbo, avete poi trovato le chiavi?", "La cuffia l'ho trovata a casa, ma le chiavi no.", "Ho trovato io la perdita: è il tubo. Quando venite?", "Non ho cambiato idea: disdico.", "Non è tutto risolto: si spegne ancora."):
    ver(due("Ho perso le chiavi", b) == [], f"vale ancora: {b[:45]}", due("Ho perso le chiavi", b))
ver(len(due("Ho perso le chiavi", "Scusate il disturbo, le ho ritrovate io!")) == 1, "le ha ritrovate davvero")

# 5. le parti di un avviso per chi legge
for chiesto, titolo in (("un avviso per il condominio sui rifiuti", "Indicazioni per la gestione dei rifiuti"), ("un volantino col pesto", "Indicazioni per la preparazione"), ("un cartello per l'armadio in regalo", "Indicazioni per il montaggio"), ("una locandina della lotteria", "Informazioni per la segreteria"),
                        ("un invito alla cena", "Promemoria per chi prepara i dolci"), ("un cartello del campo", "Note per chi organizza partite"), ("un avviso della gita", "Cose da ricordare per te")):
    a = {"sezioni": [{"titolo": "Quando", "testo": "Sabato"}, {"titolo": titolo, "testo": "Serve a chi legge."}]}
    ver(note_interne.pulito(st(chiesto), a)[0] == a, f"resta: {titolo}")
a = {"testo": "# Festa\n\nNota per noi genitori: portate le sedie\nSabato alle 18 in palestra\nVi aspettiamo tutti"}
ver(note_interne.pulito(st("un avviso per la festa"), a)[0] == a, "la riga per i genitori resta, e il resto pure")
a = {"testo": "# Tombola\n\nNote per l'allestimento: la palestra è occupata fino alle 17\nSabato alle 18 in palestra"}
ver(note_interne.pulito(st("un avviso per la tombola"), a)[0]["testo"] == "# Tombola\n\nSabato alle 18 in palestra", "di un testo solo va via solo quella riga", note_interne.pulito(st("un avviso per la tombola"), a)[0])

# 6. i pulsanti
for voci in (("C", "C++", "C#"), ("5", "-5", "11"), ("x>3", "x<3", "x=3"), ("👍", "👎"), ("⭐", "⭐⭐", "⭐⭐⭐")):
    t = "Quale?\n```scelta\n" + "".join(f"- {v}\n" for v in voci) + "```"
    ver(formato.scelta_nuda(t)[0].count("\n- ") == len(voci) if isinstance(formato.scelta_nuda(t), tuple) else all(f"- {v}\n" in formato._RE_BLOCCO_SCELTA.sub(formato._senza_doppioni, t) for v in voci), f"tutte: {' / '.join(voci)}")
ver(formato._RE_BLOCCO_SCELTA.sub(formato._senza_doppioni, "```scelta\n- Sì\n- No, va bene così\n- no, va bene così.\n```").count("\n- ") == 2, "quello doppio davvero va via")

# 7. la prima frase vera
DOPO = [{"role": "user", "content": "ricopiami diario.txt"}, {"role": "tool", "content": "Devo fare il pane per domenica.\nDevo controllare tutti i conti."}, {"role": "user", "content": "(Controllo automatico di Jack, non l'utente) Ricontrolla."}]
for t in ("Devo fare il pane per domenica.\n\nPoi chiamo zia Ines e le chiedo se viene anche lei a pranzo da noi.", "Devo controllare tutti i conti.\n\nPoi chiamo zia Ines e le chiedo se viene anche lei a pranzo da noi.",
          "Devo controllare tutto il contratto: quello nei Documenti è di un'altra palestra, e non c'entra.\n\nMe lo mandi qui, per favore, così lo guardo bene?"):
    ver(testo_interno._senza_ripensamenti(DOPO, t, "ricopiami diario.txt") == t, f"resta: {t[:40]}", testo_interno._senza_ripensamenti(DOPO, t, "ricopiami diario.txt"))

# 8. il divieto resta un divieto
for c in ("Usa solo foto nostre; se non bastano lascia vuoto, non prenderne da internet", "Solo foto nostre; se ne mancano, chiedimele, non prenderle da internet", "Solo foto nostre, altrimenti niente: da internet non le voglio", "Metti solo foto fatte da noi, ok?",
          "Il sito vecchio ha solo foto nostre, e anche qui voglio solo foto nostre"):
    ver(foto_di_chi._vietate(c, {}), f"vietate: {c[:60]}")
ver(not foto_di_chi._vietate("solo foto nostre; se non bastano usa quelle prese da internet", {}), "se mancano, da internet vanno bene")

# 9. il foglio che serve
def _lascia(c, nome):
    return documenti_nominati._da_lasciare(c, c.index(nome), c.index(nome) + len(nome))
c = "In spese.xlsx ci sono le spese 2026: non contare le multe. In entrate.xlsx ci sono le entrate. Quanto resta?"
ver(not _lascia(c, "spese.xlsx") and not _lascia(c, "entrate.xlsx"), "si aprono tutti e due")
for c in ("Le ore sono in ore.xlsx. In vecchie.xlsx ci sono quelle dell'anno scorso: non contarle. Quante ore ho fatto?", "In vecchie.xlsx ci sono quelle del 2024, lascia perdere."):
    ver(_lascia(c, "vecchie.xlsx"), f"quelle dell'anno scorso no: {c[:40]}")

# 11. la foto che non c'è
s = {"diapositive_foto": {"": ["mura.jpg"], "le mura": ["mura.jpg"]}}
ver(diapositive_contate._foto_perse(s, [{"titolo": "", "punti": "x"}])[1] == 0, "senza titolo non si sa di chi è")
ver(diapositive_contate._foto_perse(s, [{"titolo": "Le mura", "punti": 5}])[1] == 1, "punti storti: non cade")

# 12. il totale non è una colonna
f = {"nomi": "testo: i nomi di tutti i soci che devono pagare", "totale": "numero: quanto manca in tutto per tutti i soci"}
ver(con_un_programma._sciolte(f) == f, "il totale resta un numero", con_un_programma._sciolte(f))

# 14-15
ver(not mai_aperti.contano_tutti("Le mie carte sono in Casa: apri la bolletta di marzo"), "una carta sola")
ver(len(appunti_interi._fonti({"documenti_letti": {"Documenti/regolamento.txt": "niente cani"}}, "metti in bella il regolamento che ho buttato giù in regolamento.txt")) == 1, "il regolamento da mettere in bella è la sua fonte")

# 16. una lista al posto di un numero, e poi si rompe: non torna la lista
risposte = iter(["```python\nrisultati['quanti'] = [1, 2, 3]\nnote = []\n```", "```python\nrisultati['quanti'] = 1 / 0\nnote = []\n```", "```python\nrisultati['quanti'] = 2 / 0\nnote = []\n```"])


async def finta(_m, _c=0):
    return next(risposte)
v = asyncio.run(con_un_programma._uno("quanti sono?", {"documenti": {"Documenti/a.txt": "uno\ndue\ntre"}, "fogli": {}}, "oggi", {"quanti": "numero: quanti sono"}, finta, 0))
ver(v is None, "la forma sbagliata non passa", v)

# in Jack intero
(DOC / "Ricevute").mkdir()
(DOC / "Ricevute" / "marzo.txt").write_text("Ricevuta 12 euro", "utf-8")
r, _v = jack("Leggi le ricevute nella cartella Ricevute, nei Documenti, fammi il riepilogo in Word e mettilo lì sul Desktop", [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/Ricevute/marzo.txt"})], [("crea_file", {"formato": "word", "titolo": "Riepilogo", "sezioni": [{"titolo": "", "testo": "Marzo: 12 euro"}]})], "Fatto.")
ver((SC / "Riepilogo.docx").exists() and not (DOC / "Ricevute" / "Riepilogo.docx").exists(), "«mettilo lì sul Desktop»: sul Desktop", [str(x) for x in DOC.parent.rglob("*.docx")])
r, _v = jack("Fammi un volantino in Word con la ricetta del pesto per la sagra", [("crea_file", {"formato": "word", "titolo": "Il pesto", "sezioni": [{"titolo": "Ingredienti", "testo": "Basilico"}, {"titolo": "Indicazioni per la preparazione", "testo": "Pestate il basilico."}]})], "Fatto.")
ver(any("Pestate" in "\n".join(p.text for p in docx.Document(x).paragraphs) for x in DOC.parent.rglob("*pesto*.docx")), "la ricetta resta intera")
fine()
