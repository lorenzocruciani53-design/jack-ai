"""«Anno e mese della busta, e poi «busta paga»»: dieci file rinominati senza averne aperto uno, coi mesi a caso (app/nomi_inventati.py, 26/12/2026)."""
from casa_finta import CHIESTE, DOC, F, SC, fine, jack, leggi, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import datetime

from app import documenti, nomi_inventati as N

# detta cosi' i nomi non li compone l'app (nomi_da_dentro.forma non la capisce), e restano queste guardie. Con le parole di quella volta, «anno e mese della busta e poi «busta paga»», vedi test_nomi_da_dentro.py
BUSTE = ("Dai un nome che si capisca alle buste paga che stanno nei Documenti, nella cartella Buste paga: il mese di ognuna e la scritta busta paga, per esempio 2026-03 busta paga. La tredicesima chiamala 2025-13 busta paga. "
         "Lì in mezzo c'è un file che non è una busta: quello lascialo col suo nome.")
DENTRO = {"cedolino.pdf": ("ottobre 2025", "10/11/2025"), "cedolino (1).pdf": ("dicembre 2025", "12/01/2026"), "LUL_000402.pdf": ("tredicesima 2025", "19/12/2025"), "scansione0007.pdf": ("aprile 2026", "11/05/2026")}
GIUSTI = {"cedolino.pdf": "2025-10 busta paga", "cedolino (1).pdf": "2025-12 busta paga", "LUL_000402.pdf": "2025-13 busta paga", "scansione0007.pdf": "2026-04 busta paga"}


def cartella():
    pulita()
    d = DOC / "Buste paga"
    d.mkdir(parents=True)
    for nome, (periodo, pagata) in DENTRO.items():
        (d / nome).write_bytes(documenti.crea("pdf", "Busta paga", sezioni=[{"titolo": "Dati", "testo": f"Periodo di paga: {periodo}\nNetto: 1390,00 euro\nPagata il {pagata}"}])[1])
    (d / "documento 12.pdf").write_bytes(documenti.crea("pdf", "Contratto", sezioni=[{"titolo": "Dati", "testo": "Assunto dal 01/09/2024, livello C2"}])[1])
    return d


nomi = lambda d: sorted(p.name for p in d.iterdir())  # noqa: E731

# ---- mai aperti: li apre l'app
d = cartella()
s = stato(BUSTE)
leggi(s, azione="elenca", cartella="Documenti/Buste paga")
a = {"azione": "rinomina", "cartella": "Documenti/Buste paga", "file": list(DENTRO), "nomi": ["2026-02 busta paga", "2026-01 busta paga", "2025-13 busta paga", "2026-07 busta paga"]}
r = usa(s, **a)
ver(r.startswith("NON RINOMINATO ANCORA") and "ottobre 2025" in r and "Li ho aperti io" in r and "cedolino.pdf" in nomi(d), "i file mai aperti li legge l'app, e niente cambia nome", r)
# ---- letti, ma i nomi sono ancora quelli inventati
r = usa(s, **a)
ver(r.startswith("NON RINOMINATO:") and "«cedolino.pdf» → «2026-02 busta paga»" in r and "Periodo di paga: ottobre 2025" in r and "2025-13" not in r, "poi si dice quale non torna, con quello che c'e' scritto", r)
r = usa(s, **{**a, "nomi": [GIUSTI["cedolino.pdf"], "2026-01 busta paga", GIUSTI["LUL_000402.pdf"], GIUSTI["scansione0007.pdf"]]})
ver("Per gli altri hai preso «periodo di paga»" in r and "2025-12" in r and "«cedolino.pdf»" not in r, "uno col mese in cui e' stata pagata, e gli altri col periodo: si vede", r)
r = usa(s, **{**a, "nomi": list(GIUSTI.values())})
ver(nomi(d) == sorted([*(f"{n}.pdf" for n in GIUSTI.values()), "documento 12.pdf"]), "coi nomi giusti si rinominano, e quello che non e' una busta resta", (r, nomi(d)))

# ---- insiste: si fanno gli altri, e quello sbagliato resta col suo nome
d = cartella()
s = stato(BUSTE)
leggi(s, azione="leggi", file=[f"Documenti/Buste paga/{f}" for f in DENTRO])
sbagliati = {**a, "nomi": ["2026-02 busta paga", *list(GIUSTI.values())[1:]]}
r1, r2, r3 = usa(s, **sbagliati), usa(s, **{**sbagliati, "nomi": ["2026-03 busta paga", *list(GIUSTI.values())[1:]]}), usa(s, **sbagliati)
ver(r1.startswith("NON RINOMINATO:") and "cedolino.pdf" in nomi(d) and "2025-12 busta paga.pdf" in nomi(d) and "NON rinominati" in r3 and "«cedolino.pdf»" in r3, "la terza volta si fanno gli altri, e si dice quale no", (r1[:80], r2[:80], r3, nomi(d)))

# ---- un pezzo che non ha detto nessuno
pulita()
(DOC / "Scuola/Ricerca dinosauri").mkdir(parents=True)
s = stato("Sposta la ricerca dei dinosauri in Scuola e poi la chiami scienze terza media")
r = usa(s, azione="rinomina", file=["Documenti/Scuola/Ricerca dinosauri"], nomi=["2026-12 scienze terza media"])
ver("«2026-12» non l'ha detto l'utente" in r and "Il nome che ha detto e' «scienze terza media»" in r and (DOC / "Scuola/Ricerca dinosauri").is_dir(), "una data messa davanti da sola si toglie", r)
r = usa(s, azione="rinomina", file=["Documenti/Scuola/Ricerca dinosauri"], nomi=["scienze terza media"])
ver((DOC / "Scuola/scienze terza media").is_dir(), "e col nome detto si rinomina", r)

# ---- qui non si ferma niente
oggi = datetime.date.today()
VANNO = [("Rinomina le foto del mare in Sardegna 1, Sardegna 2 e così via", ["a.jpg", "b.jpg", "c.jpg"], ["Sardegna 1.jpg", "Sardegna 2.jpg", "Sardegna 3.jpg"]),
         ("Metti un numero davanti ai biglietti, in ordine di data", ["volo.pdf", "casa.pdf"], ["1 volo.pdf", "2 casa.pdf"]),
         ("Chiama il verbale con la data di oggi", ["verbale.docx"], [f"{oggi:%Y-%m-%d} verbale.docx"]),
         ("Metti la data davanti al nome dei verbali", ["verbale 7 marzo 2024.docx", "verbale 12 aprile 2024.docx"], ["2024-03-07 verbale.docx", "2024-04-12 verbale.docx"]),
         ("Dai un nome sensato a questi file", ["IMG-20240203-WA0007.jpg"], ["2024-02-03 foto.jpg"]), ("Rinomina bozza.docx in Relazione 2027", ["bozza.docx"], ["Relazione 2027.docx"]),
         ("Rinomina le foto con la data in cui le ho scattate", ["DSC_0001.jpg"], ["2023-08-14 foto.jpg"]), ("Togli il numero davanti alle canzoni", ["01 mare.mp3", "02 sole.mp3"], ["mare.mp3", "sole.mp3"]),
         ("numera le cartelle dei mesi cosi stanno in ordine, 01 gennaio 02 febbraio ecc", ["gennaio", "febbraio", "marzo", "aprile"], ["01 gennaio", "02 febbraio", "03 marzo", "04 aprile"]),
         ("Gli episodi del podcast si chiamano ep1, ep2... numerali a due cifre", ["ep1.mp3", "ep2.mp3", "ep10.mp3"], ["ep01.mp3", "ep02.mp3", "ep10.mp3"]),
         ("le vorrei battesimo_nina_001 battesimo_nina_002 e cosi via", ["IMG_4410.jpg", "IMG_4412.jpg"], ["battesimo_nina_001.jpg", "battesimo_nina_002.jpg"])]
for detto, file, nuovi in VANNO:
    dati, elenco = {"azione": "rinomina", "file": file, "nomi": nuovi}, {"letti_pc": ["Desktop (C:\\x\\Desktop): 0 cartelle, 1 file.\n- DSC_0001.jpg — 2 MB, 14/08/2023 10:00"]}
    ver(not N.da_aprire(elenco, "rinomina", dati, detto) and not N.fermo(elenco, "rinomina", dati, detto), f"va bene: {detto[:70]}", N.fermo({}, "rinomina", dati, detto))
ver(N.fermo({}, "sposta", {"file": ["a"], "in": "2026-12"}, "sposta a") == "" and N.fermo({}, "rinomina", {"file": ["a"], "nomi": ["{n} a"]}, "x") == "" and N.fermo({}, "rinomina", {"file": None, "nomi": 3}, None) == "", "e i dati storti non rompono niente")

# ---- una richiesta intera
d = cartella()
r, volte = jack(BUSTE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/Buste paga"})], [("pc_file_cambia", a)], [("pc_file_cambia", {**a, "nomi": list(GIUSTI.values())})], "Ho rinominato le quattro buste.")
ver(nomi(d) == sorted([*(f"{n}.pdf" for n in GIUSTI.values()), "documento 12.pdf"]) and any("ottobre 2025" in str(m.get("content")) for m in volte[2]), "in una richiesta intera le buste prendono il mese giusto", (nomi(d), str(volte[2][-1])[:900]))
fine()
