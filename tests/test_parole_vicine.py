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

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
