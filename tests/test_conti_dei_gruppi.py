"""I conti che l'AI faceva a mente li fa il programma (1/1/2027): gruppo per gruppo in un foglio, messaggio per messaggio in una chat. E chi l'utente ha detto di lasciare fuori non entra nel documento."""
from casa_finta import DOC, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import chi_non_ci_va as F, conta_messaggi as M, per_gruppo as G

INVITATI = """[Foglio: Invitati]
Cresima di Leo
Invitati | Adulti | Bambini | Viene? | Tavolo | Note
Nonni Bassi | 2 | (vuota) | sì | 1 | la nonna è celiaca
Zia Ines | 1 | (vuota) | sì | 1 | (vuota)
Famiglia Moro | 2 | 1 | sì | 1 | serve il seggiolone
Famiglia Conti (Ugo) | 2 | 2 | sì | 2 | (vuota)
Famiglia Conti (Lea) | 2 | 1 | no | 2 | (vuota)
Famiglia Tozzi | 2 | 2 | sì | 2 | (vuota)
Rita Riva | 1 | (vuota) | (vuota) | 3 | (vuota)
Vicini Longo | 2 | (vuota) | sì | 3 | (vuota)
"""
CHIEDE = "Per ogni tavolo ci vuole quanti adulti e quanti bambini, e in fondo quanti siamo in tutto. Metti solo chi ha detto di sì. Noi nel foglio non ci siamo: siamo due adulti e due bambini, al tavolo 1. E dimmi chi non mi ha ancora risposto."
n = G.nota({}, CHIEDE, {"invitati.xlsx": INVITATI})
ver("- Tavolo 1: Adulti 7, Bambini 3 (" in n and "- Tavolo 2: Adulti 4, Bambini 4 (" in n and "- Tavolo 3: Adulti 2, Bambini 0 (" in n, "tavolo per tavolo, con chi l'ha chiesto nel messaggio", n)
ver("In tutto: Adulti 13, Bambini 7, cioè 20" in n and "non hanno ancora risposto: Rita Riva" in n and "Hanno detto no: Famiglia Conti (Lea)" in n, "in tutto, chi non ha risposto, chi ha detto no", n)
ver("due" not in n and "detti dall'utente nel messaggio: Adulti 2, Bambini 2" in n, "i suoi si vedono")
for t in ("Fammi un riassunto del foglio", "Per ogni tavolo fammi un cartellino col nome", "Quanti adulti e bambini per ogni tavolo?", "Quanti sono in tutto?", "Per ogni famiglia quanti adulti ci sono, solo chi ha detto di sì?"):
    ver(G.conto(t, INVITATI) == {} or t.startswith("Per ogni famiglia"), f"non si capisce, e sta zitto: {t}", G.conto(t, INVITATI))
ORE = "Operaio | Cantiere | Ore\nUgo Riva | via Verdi | 8\nIvo Longo | via Verdi | 7,5\nUgo Riva | scuola | 4\nIvo Longo | scuola | 6\n"
n = G.nota({}, "quante ore per ogni cantiere?", {"ore.xlsx": ORE})
ver("Cantiere scuola: Ore 10 " in n and "Cantiere via Verdi: Ore 15,5 " in n and "In tutto: Ore 25,5." in n, "senza sì e no: le ore per cantiere", n)

CHAT = """27/12/26, 18:02 - Paola Bassi: Ciao a tutti! Scrivetemi taglia e se da uomo o da donna
27/12/26, 18:05 - Marco Riva: L uomo
27/12/26, 18:07 - Dina Moro: Io una S da donna
27/12/26, 18:11 - Ugo Ferri: M uomo e una M donna per mia moglie
27/12/26, 18:30 - Marco Tozzi: XL uomo grazie
27/12/26, 19:02 - Lea Conti: M donna
27/12/26, 19:03 - Lea Conti: anzi no, fammi la L
27/12/26, 20:15 - Elio Pace: Anch'io, come Marco Tozzi
28/12/26, 08:40 - Ivo Longo: Una anche per me! La taglia ve la dico dopo
28/12/26, 09:12 - Sara Greco: S donna per me, e due M da uomo per i miei figli
28/12/26, 09:13 - Paola Bassi: <Media omessi>
28/12/26, 12:20 - Marco Riva: non posso più venire, toglietemi pure
29/12/26, 21:20 - Paola Bassi: No, solo blu. Per me una M donna
29/12/26, 21:31 - Dina Moro: Va bene blu
"""
MODULO = "Mi compili il modulo d'ordine con quante ne servono per ogni taglia da uomo e da donna? Mettici una L da uomo in più."
AI = "1 | .\n2 | + 1 x L uomo\n3 | + 1 x S donna\n4 | + 1 x M uomo; 1 x M donna\n5 | + 1 x XL uomo\n6 | + 1 x M donna\n7 | = 1 x L donna\n8 | + 1 x XL uomo\n9 | ? manca la taglia\n10 | + 1 x S donna; 2 x M uomo\n11 | .\n12 | -\n13 | + 1 x M donna\n14 | ."
mm = M.messaggi(CHAT)
ver(len(mm) == 14 and mm[7] == ("Elio Pace", "Anch'io, come Marco Tozzi"), "i messaggi, uno per uno", mm)
ver(M.serve({}, MODULO, CHAT) and not M.serve({}, "a che ora è la corsa?", CHAT) and not M.serve({}, MODULO, "Ciao\nCome va"), "solo se vuole dei conti")
c = M.conto(AI, mm)
ver({k: sum(v.values()) for k, v in c["cose"].items()} == {"S donna": 2, "M uomo": 3, "M donna": 2, "XL uomo": 2, "L donna": 1}, "ognuno coi suoi ripensamenti", c)
ver(list(c["aperti"]) == ["Ivo Longo"] and list(c["tolti"]) == ["Marco Riva"] and list(c["cambiati"]) == ["Lea Conti"] and not c["saltati"] and not c["strani"], "chi manca, chi si è tolto, chi ci ha ripensato", c)
ver("In tutto: 10." in M.nota(c, mm) and "M uomo: 3 (Ugo Ferri 1, Sara Greco 2)" in M.nota(c, mm), "le somme", M.nota(c, mm))
ver(M.conto("Ecco i conti: S donna 2, M uomo 3", mm) == {} and M.conto("1 | .\n2 | + 1 x L uomo", mm) == {} and M.nota({}, mm) == "", "una risposta che salta i messaggi non vale")
ver(M.conto(AI.replace("13 | + 1 x M donna\n", ""), mm)["saltati"] == [13] and "Paola Bassi: «No, solo blu" in M.nota(M.conto(AI.replace("13 | + 1 x M donna\n", ""), mm), mm), "un messaggio saltato si dice")
c = M.conto("1 | Paola Bassi | .\n2 | Marco Riva | + L uomo\n3 | Dina Moro | + una S da donna\n4 | Ugo Ferri | + uno M uomo; 1 x taglia M da donna\n5 | .\n6 | .\n7 | .\n8 | .\n9 | .\n10 | .\n11 | .\n12 | .\n13 | + 1x M donna\n14 | .", mm)
ver({k: sum(v.values()) for k, v in c["cose"].items()} == {"L uomo": 1, "S da donna": 1, "M uomo": 1, "taglia M da donna": 2}, "scritto in un altro modo è lo stesso", c)
CENA = "[03/01/27, 10:00:12] Ines: chi viene sabato?\n[03/01/27, 10:02:10] Ugo: io e Lea\n[03/01/27, 10:03:10] Rita: noi 4, due adulti e due bambini\n[03/01/27, 10:05:00] Ivo: forse\n[03/01/27, 10:09:00] Ines: ok"
ver([x[0] for x in M.messaggi(CENA)] == ["Ines", "Ugo", "Rita", "Ivo", "Ines"] and M.serve({}, "quanti siamo sabato?", CENA), "la chat di un iPhone", M.messaggi(CENA))

for t, chi in (("Quello di Elio Ferri non metterlo che passa lui", ["Elio Ferri"]), ("fammi il file, tranne Rita Villa e Ugo Moro", ["Rita Villa", "Ugo Moro"]), ("Tutti gli ordini. L'ordine della Dina Moro lascialo fuori", ["Dina Moro"]), ("tutti escluso Bassi", ["Bassi"]), ("metti tutti. Ivo Longo non metterlo", ["Ivo Longo"]), ("quello di elio ferri non metterlo", ["elio ferri"]),
               ("Il PDF non metterlo nella cartella", []), ("Scrivi a Rita Villa che non metterò il cappotto", []), ("tutti tranne gennaio", []), ("fai tutto tranne Natale", []), ("Elio Ferri passa lui", []), ("metti anche Elio Ferri", []), ("quello di marzo non metterlo", [])):
    ver(F.detti(t) == chi, f"fuori {chi}: {t[:50]}", F.detti(t))
DI = "Fammi il file per il corriere con gli ordini da spedire. Quello di Elio Ferri non metterlo che passa lui."
st = {"documenti_letti": {"ordini.csv": "1;Rita Villa;Roma\n2;Elio Ferri;Latina"}}
ver(F.fermo(st, {"testo": "Nome;Città\nRita Villa;Roma\nFerri Elio;Latina"}, DI).startswith("NON FATTO") and F.fermo(st, {"testo": "Elio Ferri;Latina"}, DI) == "", "si ferma una volta sola")
ver(F.fermo({"documenti_letti": {"o": "Elio Ferri"}}, {"testo": "Rita Villa;Roma"}, DI) == "" and F.fermo({}, {"testo": "Elio Ferri;Latina"}, DI) == "", "se non c'è, o non l'ha letto da nessuna parte, va bene")

pulita()
DOC.mkdir(parents=True, exist_ok=True)
lib = openpyxl.Workbook()
for r in INVITATI.split("\n")[1:-1]:
    lib.active.append([None if c == "(vuota)" else int(c) if c.isdigit() else c for c in r.split(" | ")])
lib.save(DOC / "invitati.xlsx")
(DOC / "ordini.csv").write_text("Numero;Cliente;Città\n1;Rita Villa;Roma\n2;Elio Ferri;Latina\n3;Ugo Moro;Gaeta\n", encoding="utf-8")
LEGGI = lambda f: [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": [f]})]  # noqa: E731
r, volte = jack("Gli invitati sono in invitati.xlsx, nei Documenti. " + CHIEDE, LEGGI("invitati.xlsx"), "Al tavolo 1 ci sono 7 adulti e 3 bambini.")
ver(any("Tavolo 1: Adulti 7, Bambini 3" in str(m.get("content")) for v in volte for m in v), "sotto al foglio letto davvero")
crea = lambda b: [("crea_file", {"formato": "word", "titolo": "Tavoli", "sezioni": [{"titolo": "Tavolo 1", "testo": f"Nonni Bassi: 2 adulti\nZia Ines: 1 adulta\nFamiglia Moro: 2 adulti, 1 bambino\nNoi: 2 adulti, 2 bambini\nTotale: 7 adulti, {b} bambini"}]})]  # noqa: E731
r, volte = jack("Gli invitati sono in invitati.xlsx, nei Documenti. Mi fai un foglio Word coi tavoli? " + CHIEDE, LEGGI("invitati.xlsx"), crea(4), crea(3), "Ho fatto il foglio Word coi tavoli. Rita Riva non ha ancora risposto.")
detti = [str(m.get("content")) for v in volte for m in v]
ver(any("NON FATTO: i totali non tornano" in d and "3, non 4" in d for d in detti) and len(r["files"] if "files" in r else r.get("file") or [1]) == 1, "il documento col totale sbagliato non nasce", [d[:200] for d in detti if "NON FATTO" in d])
riga = lambda *q: [("crea_file", {"formato": "csv", "titolo": "corriere", "tabella": {"intestazioni": ["Numero", "Cliente", "Città"], "righe": [x for x in (["1", "Rita Villa", "Roma"], ["2", "Elio Ferri", "Latina"], ["3", "Ugo Moro", "Gaeta"]) if x[1] in q]}})]  # noqa: E731
r, volte = jack("Con ordini.csv nei Documenti fammi il file csv per il corriere. Quello di Elio Ferri non metterlo che passa lui.", LEGGI("ordini.csv"), riga("Rita Villa", "Elio Ferri", "Ugo Moro"), riga("Rita Villa", "Ugo Moro"), "Ho fatto il file con i due ordini da spedire.")
ver(any("«Elio Ferri» non ci va" in str(m.get("content")) for v in volte for m in v), "nel file del corriere quello escluso non entra")
(DOC / "chat podisti.txt").write_text(CHAT, encoding="utf-8")
RIGA[0] = lambda m, *_a, **_k: AI if "I MESSAGGI (scritti da altri" in str(m[-1].get("content")) else None
r, volte = jack("La chat è in chat podisti.txt, nei Documenti. " + MODULO, LEGGI("chat podisti.txt"), "In tutto 11 magliette.")
RIGA[0] = None
ver(any("M uomo: 3 (Ugo Ferri 1, Sara Greco 2)" in str(m.get("content")) for v in volte for m in v), "sotto alla chat letta davvero ci sono i conti")
fine()
