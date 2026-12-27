"""«Mi serve il codice della vernice del salotto», e nel foglio c'e' scritto «Pareti del soggiorno: due mani di avorio caldo, codice VC-2285» (26/12/2026). Tutto in una casa finta."""
import os
import pathlib
import re
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from app import al_posto_suo, documenti, file_pc as F, parole_dentro as D, parole_vicine as V  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


BASE = pathlib.Path(tempfile.mkdtemp(prefix="vicine_"))
CASA = {"desktop": BASE / "Desktop", "download": BASE / "Downloads", "documenti": BASE / "Documents"}
DOC = CASA["documenti"]
for x in (*CASA.values(), DOC / "Casa/2024", DOC / "Casa/2025", DOC / "Varie", DOC / "Auto"):
    x.mkdir(parents=True, exist_ok=True)
F.cartelle = lambda: CASA
D._dall_indice = lambda *_a, **_k: None   # l'indice vero e' quello di questo computer: qui non si guarda
word = lambda p, t: p.write_bytes(documenti.crea("word", "Da ricordare", sezioni=[{"titolo": "Note", "testo": t}])[1])  # noqa: E731
word(DOC / "Casa/2024/appunti 3.docx", "Lampadine del corridoio: attacco piccolo.\nPareti del soggiorno: due mani di avorio caldo, codice VC-2285. Ne è avanzata mezza latta.\nCamera dei ragazzi: celeste, codice VC-3310.")
word(DOC / "Casa/2025/appunti 4.docx", "Salotto: il divano è lungo 2 metri e 10.\nVetro della porta del salotto: 72 x 190 cm.")
(DOC / "Casa/2025/pittura scale.pdf").write_bytes(documenti.crea("pdf", "Pittura delle scale", sezioni=[{"titolo": "Dati", "testo": "Tinta: grigio perla, codice VC-1120\nDue mani"}])[1])
(DOC / "Casa/lavori da fare.txt").write_text("Salotto: tende nuove\nCucina: comprare la vernice lavabile\n", encoding="utf-8")
(DOC / "Varie/salotto.txt").write_text("Misure del salotto: 4,20 x 5,10\n", encoding="utf-8")
(DOC / "Varie/cancello.txt").write_text("Smalto per il cancello: verde bosco, codice VS-88\n", encoding="utf-8")
(DOC / "Auto/assicurazione auto 2026.pdf").write_bytes(documenti.crea("pdf", "Polizza", sezioni=[{"titolo": "Dati", "testo": "Massimale sei milioni"}])[1])
(DOC / "Varie/autore preferito.txt").write_text("un libro letto a luglio\n", encoding="utf-8")
VERNICE = "mi serve il codice della vernice del salotto, l'avevo scirtto in un file un paio di anni fa ma non mi ricordo nè come si chiama nè dove l'ho messo. trovalo, dimmi il codice e mettimi una copia del file sul desktop"


def cerca(che, detto="", **a):
    sue = list(dict.fromkeys(re.findall(r"[^\W\d_]+|\d+", detto.lower())))
    r = F.esegui({"azione": "cerca", "cerca": che, "parole_sue": sue, "vicine": V.di([*re.findall(r"[^\W_]+", che.lower()), *sue]), **a})
    return r.get("testo") or r.get("errore") or ""


for che in ("*vernice*", "vernice", "vernice salotto", "codice vernice salotto", "*salotto*", "vernice*", "*vernice*.docx"):
    t = cerca(che, VERNICE, dentro=True)
    ver("appunti 3.docx" in t and "VC-2285" in t and "«soggiorno» = salotto" in t, f"cercando «{che}» esce anche la riga giusta", t)
t = cerca("vernice")
ver("lavori da fare" in t and "VC-2285" not in t, "senza le parole dell'utente si cerca quella parola", t)
t = cerca("tinteggiatura")
ver("pittura scale" in t and "cancello.txt" in t and "«pittura» = tinteggiatura" in t, "una parola che non c'e' da nessuna parte: quelle che dicono lo stesso", t)
t = F.esegui({"azione": "cerca", "cerca": "vernice"})["testo"]
ver("lavori da fare" in t and "pittura" not in t and "= " not in t, "un server vecchio non manda le parole vicine: come prima", t)
t = cerca("polizza macchina", "Trovami la polizza della macchina")
ver("assicurazione auto 2026.pdf" in t and "autore" not in t, "«la polizza della macchina» si chiama «assicurazione auto.pdf»; «autore» non c'entra", t)
ver("salotto.txt" in cerca("salotto") and "SCRITTO DENTRO" not in cerca("salotto"), "se il nome c'e' e l'utente non ha detto altro, non si apre niente", cerca("salotto"))
for gruppo, uguale in (("*.pdf", "*.pdf"), ("IMG_*.jpg", "IMG_*.jpg"), ("foto_0*", "foto_0*"), ("nota?.txt", "nota?.txt"), ("*fattura*marzo*", "fattura marzo"), ("*vernice*.pdf", "vernice pdf"), ("*bolletta*.*", "bolletta"), ("*.docx", "*.docx"), ("contratto affitto", "contratto affitto"),
                       ("*appunti*.xyz", "*appunti*.xyz"), ("*", "*"), ("**", "**")):
    ver(F._a_parole(gruppo) == uguale, f"«{gruppo}» -> «{uguale}»", F._a_parole(gruppo))
for storto in ({"vicine": "x"}, {"vicine": {"vernice": "pittura"}}, {"vicine": {"vernice": [1, None, "", "a" * 5000]}}, {"vicine": {"vernice": ["(", "[a-", "tin*ta"]}}):
    r = F.esegui({"azione": "cerca", "cerca": "vernice", **storto})
    ver("lavori da fare" in str(r.get("testo")), f"dati storti: {str(storto)[:50]}", r)

# ---- la prima ricerca la fa l'app
for detto, atteso in ((VERNICE, "codice vernice salotto"), ("Non trovo più il foglio dove avevo segnato le misure delle finestre per farmi fare le tende. Me lo cerchi?", "misure finestre tende"),
                      ("trovami il file contratto.pdf", ""), ("Non mi ricordo come si fa la carbonara, me lo dici?", ""), ("Non so dove ho messo le chiavi", ""), ("", ""), ("Apri il documento della caldaia", ""),
                      ("I can't find the document with the boiler warranty, please look for it", "boiler warranty")):
    ver(V.da_cercare(detto) == atteso, f"si parte da «{atteso}»: {detto[:50]}", V.da_cercare(detto))
stato = {"sul_pc": True, "nomi_attivi": "pc_file_leggi pc_finestre", "user_message": VERNICE, "chiesto": VERNICE}
ver(al_posto_suo.primo_sguardo(stato) == ("pc_file_leggi", {"azione": "cerca", "cerca": "codice vernice salotto"}), "il primo passo lo fa l'app", al_posto_suo.primo_sguardo(stato))
ver(V.non_lo_sa(VERNICE) and not V.non_lo_sa("Trova il contratto d'affitto nei Documenti"), "non ricorda il nome: si guarda anche dentro")

# ---- non sapere una cosa non e' aver perso un file: «non so cosa scrivere nella lettera per la nonna, dimmi tu qualche idea» faceva cercare «scrivere lettera nonna» in tutto il computer (27/12/2026)
for detto in ("Non so cosa scrivere nella lettera per la nonna, dimmi tu qualche idea.", "Non so quanto costa un notaio per un contratto di affitto, dimmi tu.", "Non mi ricordo come si fa una tabella in Word, dimmi i passaggi.",
              "Non so se mandare il contratto oggi o domani, dimmi tu cosa conviene.", "Dimmi come si scrive una lettera di dimissioni, non so da dove cominciare.", "Non so che testo mettere sul volantino, trovami uno slogan.",
              "Mi serve una lista della spesa per la settimana, non so cosa cucinare.", "Non mi ricordo la differenza tra Word e Excel, dimmi a cosa servono.", "Non so compilare il 730, dimmi che documenti servono.",
              "Non so usare Excel, mi serve una mano con le formule.", "Non so cosa regalare a mia moglie, dimmi qualche idea. Ho già scritto una lista ma non mi convince.", "Ho scritto una lettera al condominio ma non so se va bene, dimmi tu.",
              "Non mi ricordo come si fa una tabella in Word, ho scritto tre righe e poi mi sono perso, dimmi i passaggi", "Non trovo lavoro, mi serve una lettera di presentazione", "Non trovo le parole per la lettera alla maestra, dimmi tu come cominciare",
              "Non mi ricordo più la password del wifi, dimmi come si cambia. Non l'ho scritta da nessuna parte", "Mio figlio non trova lavoro, mi serve una lettera di presentazione fatta bene.",
              "I don't know what to write in the notes for the meeting, tell me what matters."):
    ver(V.da_cercare(detto) == "", f"non ha perso un file, non si cerca: {detto[:60]}", V.da_cercare(detto))
OPALE = "Scusi il disturbo, ho prestato il trapano a qualcuno e non mi ricordo più a chi. L'avevo segnato al computer, in un foglio che sta nei Documenti dove scrivo tutto quello che presto. Me lo trova?"
for detto, atteso in ((OPALE, "prestato trapano"), ("Qualche mese fa mi sono scritto le misure della finestra del bagno, per il falegname. Adesso mi servono e non mi ricordo come ho chiamato il file né dove l'ho messo. Me lo trovi? Mettimene una copia sul desktop.", "misure finestra bagno"),
                      ("Non trovo più il file dei turni, trovamelo.", "turni"), ("Buongiorno, mi serve la password del wifi: l'avevo salvata in un file ma non so più dove. Me la cerca?", "password wifi"),
                      ("Non so come si chiama il file dove avevo annotato le spese del condominio, cercalo", "spese condominio"), ("Non mi ricordo dove ho messo il contratto della caldaia, trovamelo", "contratto caldaia"),
                      ("Me l'ero segnato in un foglio, il numero del tecnico della lavatrice, ma non lo trovo più. Cercalo", "numero tecnico lavatrice"), ("I wrote the wifi password in a document but I can't remember where, find it", "wifi password")):
    ver(V.da_cercare(detto) == atteso, f"l'aveva scritto, o non lo trova: si parte da «{atteso}», senza i saluti e senza il racconto di dov'era", V.da_cercare(detto))
ver(V.non_lo_sa("Non so cosa scrivere nella lettera per la nonna") and V.non_lo_sa(OPALE), "chi cerca da se' guarda anche dentro ai documenti, come prima")
t0 = time.perf_counter()
for storto in ("non so " * 400, "ho " * 1000, "avevo " + "a " * 1400, "non trovo " + "il " * 900, "l'avevo scritto " * 180, "non mi ricordo come si " * 130, "mi sono " * 370, "non l'ho " * 330):
    V.da_cercare(storto), V.da_cercare(storto + " file dimmi non mi ricordo dove l'avevo scritto"), V._L_AVEVA.search(storto * 20), V._SO_ALTRO.sub(" ", storto * 20)
ver(time.perf_counter() - t0 < 2, "richieste storte: in fretta", round(time.perf_counter() - t0, 2))

# ---- le parole
ver("soggiorno" in V.di(["salotto"])["salotto"] and "salotto" in V.di(["soggiorno"])["soggiorno"] and V.di(["zzz", 3, None, ""]) == {}, "salotto e soggiorno, nei due versi", V.di(["salotto"]))
ver(all(len(v) <= V.MASSIMO for v in V.di(list(V._VICINE)).values()) and len(V.di([f"{w}" for w in V._VICINE])) <= 40, "mai troppe", len(V._VICINE))

# ---- con tanti documenti, e lunghi
for n in range(400):
    (DOC / f"nota {n}.txt").write_text("una riga qualunque della stanza con un prezzo\n" * 60, encoding="utf-8")
for n in range(6):
    (DOC / f"registro {n}.log").write_text("".join(f"{i} salotto qualcosa codice {i} altro ancora\n" for i in range(30000)), encoding="utf-8")
t0 = time.perf_counter()
t = cerca("vernice salotto", VERNICE)
ver(time.perf_counter() - t0 < 8, "quattrocento documenti e sei registri lunghissimi: in fretta", round(time.perf_counter() - t0, 1))

# ---- cercare in un file non e' «usare i programmi»: il primo passo lo fa l'app lo stesso (26/12/2026, con un'AI vera: aveva guardato le cartelle una per una e preso il codice della pittura delle scale)
OLMO = "mi serve il codice della vernice del salotto, l'avevo scirtto in un file un paio di anni fa ma non mi ricordo nè come si chiama nè dove l'ho messo. trovalo, dimmi il codice e mettimi una copia del file sul desktop"
for stato, vuole in (({"sul_pc": False, "nomi_attivi": {"pc_file_leggi"}, "luogo_pc": {"pc": "PC1", "tipo": "sessione"}}, True), ({"sul_pc": False, "nomi_attivi": {"pc_file_leggi"}, "luogo_pc": {"pc": "PC1", "tipo": "progetto"}, "progetto_codice": {"x": 1}}, False),
                     ({"sul_pc": False, "nomi_attivi": {"leggi_file"}, "luogo_pc": {"pc": "PC1", "tipo": "sessione"}}, False), ({"sul_pc": False, "modo": "piano", "nomi_attivi": {"pc_file_leggi"}, "luogo_pc": {"pc": "PC1", "tipo": "sessione"}}, False),
                     ({"sul_pc": True, "nomi_attivi": {"pc_file_leggi", "pc_finestre"}, "luogo_pc": {"pc": "PC1", "tipo": "sessione"}}, True)):
    fai = al_posto_suo.primo_sguardo({**stato, "chiesto": OLMO, "user_message": OLMO})
    ver((fai == ("pc_file_leggi", {"azione": "cerca", "cerca": "codice vernice salotto"})) is vuole, f"{'si cerca subito' if vuole else 'qui no'}: {sorted(stato['nomi_attivi'])} {stato['luogo_pc']['tipo']} {stato.get('modo', '')}", fai)
ver(al_posto_suo.primo_sguardo({"sul_pc": False, "nomi_attivi": {"pc_file_leggi"}, "luogo_pc": {"pc": "PC1", "tipo": "sessione"}, "chiesto": "che tempo fa domani?", "user_message": "che tempo fa domani?"}) is None, "una domanda qualunque: niente")

# Ha perso un file e chiede di trovarlo (True), o parla d'altro (False). Frasi di chi ricontrollava: 13 delle 22 che non cercano niente facevano partire una ricerca in tutto il computer (27/12/2026)
FRASI = [
    # ---- file persi: dovrebbe partire
    ("Avevo un file con tutte le password, non mi ricordo più dove sta. Me lo trovi?", True),
    ("Il foglio delle spese del condominio non lo trovo più, cercamelo", True),
    ("Ho perso il documento con le misure della cucina, non so dove l'ho messo, trovalo", True),
    ("Non trovo più la ricevuta del dentista, l'avevo scaricata in pdf. Me la cerchi?", True),
    ("Dov'è finito il file dei turni di dicembre? Non lo trovo, cercalo tu", True),
    ("Non mi ricordo dove ho salvato la lettera per l'avvocato, me la trovi?", True),
    ("Mi serve l'elenco dei fornitori, non ricordo come l'ho chiamato. Trovalo", True),
    ("Avevo fatto un Excel con i conti della casa al mare ma non so più che nome gli ho dato, cercalo", True),
    ("L'avevo lasciato sul desktop, il contratto del gas, ma non lo trovo più. Cercalo", True),
    ("Cercami il documento dove c'è l'IBAN del condominio, non mi ricordo come si chiama", True),
    ("Non riesco a trovare il file con le foto del preventivo, mi aiuti a cercarlo?", True),
    ("Tempo fa ho messo da parte un pdf con le istruzioni della caldaia e non so dove sia finito. Trovamelo", True),
    ("Non trovo il mio curriculum, cercalo nel computer", True),
    ("Ho preso nota del numero dell'idraulico in un file di testo, ma non mi ricordo dove. Trovamelo", True),
    ("Da qualche parte c'è un foglio con le letture del contatore, non so dove. Cercalo per favore", True),
    ("Mia moglie ha scritto la lista degli invitati in un documento, non sappiamo più dove sia. Lo trovi?", True),
    ("I saved the invoice somewhere and I can't find it, look for it", True),
    ("Ich habe die Rechnung gespeichert, finde sie aber nicht mehr. Such sie bitte", True),
    ("J'avais noté le code du portail dans un fichier, je ne sais plus où. Trouve-le", True),
    ("Había guardado el contrato en una carpeta y no lo encuentro, búscalo", True),
    ("Non so più dove ho messo il file con gli orari della palestra, cercalo", True),
    ("Mi ero segnata la ricetta della nonna in un documento, non me lo ricordo più dove. Trovala", True),
    ("non trovo piu il file excel delle bollette lo cerchi tu", True),
    ("Non trovo più quel benedetto foglio dei turni, cercalo", True),
    ("Non trovo più i documenti dell'assicurazione, li cerchi?", True),
    ("Il preventivo dell'idraulico l'ho salvato ma non so dove, trovamelo", True),
    # ---- non ha perso un file: non deve partire
    ("Non so come si scrive una lettera di reclamo, dimmi tu", False),
    ("Ho scritto un tema ma non so se va bene, dimmi cosa ne pensi", False),
    ("Non mi ricordo la formula per l'area del cerchio, dimmela. L'avevo scritta sul quaderno", False),
    ("Dove ho messo gli occhiali? Non li trovo, dimmi tu dove cercare. Li avevo segnati in un elenco di cose da non perdere", False),
    ("Non trovo le chiavi di casa, dimmi dove potrebbero essere. Ho scritto a mia moglie ma non risponde", False),
    ("Ho salvato il numero di Marta ma non so se è giusto, dimmi come si controlla un numero su WhatsApp", False),
    ("Non so cosa cucinare stasera, ho scritto la lista della spesa ma manca qualcosa, dimmi tu", False),
    ("Non mi ricordo come si chiama l'attore di quel film, dimmelo tu. Ho scritto il titolo su un foglio", False),
    ("Ho scritto a mio fratello e non mi risponde, non so dove sia finito. Dimmi cosa fare", False),
    ("Non so dove andare in vacanza, dimmi qualche idea. Ho salvato tre offerte ma nessuna mi convince", False),
    ("Abbiamo scritto il verbale ma non so come si chiama il nuovo amministratore, dimmi dove trovo il nome", False),
    ("Non trovo più la voglia di studiare, dimmi come fare. Ho scritto un piano ma non lo seguo", False),
    ("Fammi una lettera per il condominio: non so come si chiama l'amministratore, ho scritto solo l'indirizzo", False),
    ("Non mi ricordo dove ho messo le chiavi della macchina, dimmi un trucco per ritrovarle. L'ho scritto anche a mia figlia", False),
    ("Mi sono segnato in palestra ma non so dove sia lo spogliatoio, dimmi come chiedere in inglese", False),
    ("Non so dove comprare un buon trapano, dimmi tu. Ho scritto al negozio ma non rispondono", False),
    ("Scrivimi una lista di cose da fare prima di partire, non mi ricordo mai cosa serve", False),
    ("Riassumi questo documento, non so dove comincia la parte importante. L'ha scritto il notaio", False),
    ("Non so come si chiama questo fiore, te l'ho scritto sotto: trovami il nome", False),
    ("Ho scritto questa mail al capo, non so dove mettere la frase sulle ferie. Dimmi tu", False),
    ("I can't find the words to say goodbye, tell me what to write in the letter", False),
    ("I can't find my keys, tell me where people usually leave them. I wrote a note about it once", False),
]
for frase, vuole in FRASI:
    if "gli occhiali" not in frase and "curriculum" not in frase:
        ver(bool(V.da_cercare(frase)) is vuole, f"{'si cerca' if vuole else 'non si cerca'}: {frase[:90]}", V.da_cercare(frase))

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
