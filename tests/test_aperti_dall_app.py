"""I documenti che l'app apre per dividere una cartella arrivano anche all'AI (app/aperti_dall_app.py, 26/12/2026): con un'AI vera, sette attestati divisi bene e un foglio Excel con corsi e scadenze inventati.
Tutto in una casa finta, con nomi inventati.

    python tests/test_aperti_dall_app.py
"""
from casa_finta import DOC, R, fine, leggi, pulita, stato, ver  # noqa: I001 - per prima: vuota le chiavi

import re

import carte_finte as CF
from app import aperti_dall_app as A, una_riga_ognuno as U

DI_CHI = {"scan0021": "Marco Bruni", "attestato (2)": "Marco Bruni", "doc-4471": "Michela Bruni", "IMG_0098": "Michela Bruni", "corso": "Denis Galli", "attestato": "Denis Galli", "scan0022": "Teresa Orsini"}
SOLO_DIVIDERE = "Nei Documenti c'è la cartella Attestati, con i corsi sulla sicurezza dei miei operai. I file hanno nomi che non dicono niente, bisogna aprirli. Dentro Attestati fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi."


async def in_che_cartella(messaggi, *a, **k):
    """Un'AI che sa rispondere solo a «in che cartella va?»."""
    if "I FILE (" not in messaggi[1]["content"]:
        return ""
    righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
    return "\n".join(f"{n} = {DI_CHI.get(f.rpartition('.')[0], '?')}" for n, f in righe)


def attestati(lunghi=False):
    pulita()
    d = DOC / "Attestati"
    d.mkdir(parents=True)
    for n, t in CF.ATTESTATI.items():
        (d / n.replace(".pdf", ".txt")).write_text(t + ("\n" + "riga in piu' che non dice niente. " * 90 if lunghi else ""), encoding="utf-8")
    return d


R._una_riga = in_che_cartella

# ---- divide, e poi ci fa un foglio e una lettera: sotto l'elenco c'e' anche quello che c'e' scritto
attestati()
s = stato(CF.ATTESTATI_CHIESTO)
r = leggi(s, azione="elenca", cartella="Documenti/Attestati")
ver("DIVISI DALL'APP" in r, "la divisione c'e'", r[-700:])
ver("ho aperto io questi" in r and "PRIMO SOCCORSO (12 ore)" in r and "Da rinnovare entro il 21 gennaio 2028" in r, "e con lei quello che c'e' scritto negli attestati", r[:2500])
ver(r.index("ho aperto io questi") < r.index("DIVISI DALL'APP"), "prima i testi, poi la divisione: alla tappa dopo arriva l'inizio")
letti = [d for d in s.get("documenti_letti") or {} if "scan" in d or "attestato" in d or "corso" in d or "doc-" in d or "IMG" in d]
ver(len(letti) == 7 and not s.get("aperti_dall_app"), "per l'app adesso sono documenti letti", (sorted(s.get("documenti_letti") or {}), s.get("aperti_dall_app")))
# e le regole dei documenti letti adesso hanno di che lavorare: nel foglio dell'AI vera ne mancavano due, e «Marco Brini» non esiste
_a, _nota, no = U.nel_foglio(s, CF.ATTESTATI_CHIESTO, dict(CF.FOGLIO_ACERO), CF.OGGI)
ver("NON CREATO ANCORA" in no and "lavori in quota" in no.lower() and "carrello elevatore" in no.lower(), "un foglio con due righe in meno non nasce: l'app sa quali sono", no[:900])
# riguardando la cartella i testi non si ripetono
r2 = leggi(s, azione="elenca", cartella="Documenti/Attestati")
ver("ho aperto io questi" not in r2, "una volta sola", r2[:600])

# ---- divide e basta: i testi non servono a nessuno
attestati()
s = stato(SOLO_DIVIDERE)
r = leggi(s, azione="elenca", cartella="Documenti/Attestati")
ver("DIVISI DALL'APP" in r and "ho aperto io" not in r and not s.get("aperti_dall_app"), "solo dividere: niente testi", r[:1200])

# ---- troppo lunghi: come prima, li leggera' lei
attestati(lunghi=True)
s = stato(CF.ATTESTATI_CHIESTO)
r = leggi(s, azione="elenca", cartella="Documenti/Attestati")
ver("ho aperto io" not in r and not s.get("aperti_dall_app") and not [d for d in s.get("documenti_letti") or {} if "scan" in d], "lunghi: niente a meta'", (r[:300], sorted(s.get("documenti_letti") or {})))

# ---- le regole, una per una
D = lambda n, **k: {"nome": n, "dove": f"Documenti/Attestati/{n}", "dati": "eA==", **k}  # noqa: E731
CREA, TESTI = "Dividi la cartella per persona e poi fammi un foglio Excel con le scadenze.", {"a.pdf": "Corso: antincendio", "b.pdf": "Corso: primo soccorso"}
for nome, st, chiesto, crudi, testi, quanti in (
        ("c'e' da fare un foglio", {}, CREA, [D("a.pdf"), D("b.pdf")], TESTI, 2), ("lo stesso file arrivato due volte", {}, CREA, [D("a.pdf"), D("a.pdf"), D("b.pdf")], TESTI, 2),
        ("c'e' un'altra tappa", {"tappe": {"tutte": [1, 2], "ora": 0}}, "Dividi la cartella per persona.", [D("a.pdf")], TESTI, 1), ("e' l'ultima tappa", {"tappe": {"tutte": [1, 2], "ora": 1}}, "Dividi la cartella per persona.", [D("a.pdf")], TESTI, 0),
        ("solo dividere", {}, "Dividi la cartella per persona.", [D("a.pdf")], TESTI, 0), ("gia' mostrati", {"aperti_mostrati": True}, CREA, [D("a.pdf")], TESTI, 0), ("uno letto a meta'", {}, CREA, [D("a.pdf", a_meta=True), D("b.pdf")], TESTI, 0),
        ("uno senza parole", {}, CREA, [D("a.pdf"), D("b.pdf")], {"a.pdf": "", "b.pdf": "x"}, 0), ("uno lunghissimo", {}, CREA, [D("a.pdf"), D("b.pdf")], {"a.pdf": "x" * 1995, "b.pdf": "x"}, 0),
        ("troppi", {}, CREA, [D(f"{i}.pdf") for i in range(13)], {f"{i}.pdf": "x" for i in range(13)}, 0), ("troppe lettere in tutto", {}, CREA, [D(f"{i}.pdf") for i in range(5)], {f"{i}.pdf": "x" * 900 for i in range(5)}, 0),
        ("niente dal PC", {}, CREA, [], {}, 0), ("senza dati", {}, CREA, [{"nome": "a.pdf"}], TESTI, 0), ("richiesta strana", {}, None, [D("a.pdf")], TESTI, 0)):
    ver(len(A.da_mostrare(st, chiesto, crudi, testi)) == quanti, f"da mostrare {quanti}: {nome}", A.da_mostrare(st, chiesto, crudi, testi))
s = {"aperti_dall_app": "\n\n(Per dividerli…)\n«a.pdf»\nCorso: antincendio"}
detto = A.mai_visti(s)
ver("NON CREATO ANCORA" in detto and "Corso: antincendio" in detto and A.mai_visti(s) == "", "mai visti: si dicono prima di creare, una volta sola", detto)
ver(A.sotto({}, "  ", 3) == "" and "questo documento" in A.sotto({}, "«a.pdf»\nx", 1), "sotto: niente se non c'e' niente")
fine()
