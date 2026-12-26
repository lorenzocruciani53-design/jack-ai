"""«Foto spostate in Foto», e i file sono ancora tutti dov'erano: Jack ha fatto solo le cartelle (app/mai_spostati.py, 26/12/2026). Cartelle vere in un posto temporaneo, AI finta, niente rete.

Con un'AI vera la domanda «dove va ognuno» non aveva avuto risposta in tempo, le cartelle erano nate vuote, e la risposta raccontava spostamenti mai fatti."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import casa_finta as H  # noqa: E402
from casa_finta import SC, fine, pulita, ver  # noqa: E402

from app import ai_router as R, mai_spostati as M  # noqa: E402

CH = ("Sono tre anni che butto tutto nella cartella Lana che ho sul desktop. Vorrei che gli schemi, cioè i PDF, andassero in una cartella Schemi, le foto in una cartella Foto e gli appunti, che sono i file di testo e quelli di Word, "
      "in una cartella Appunti. Le cose da neonato però, cioè le scarpine, le voglio in una cartella Neonato, e tutto quello che riguarda i lavori venuti male in una cartella Cose da finire. "
      "La lista dei gomitoli lasciala dov'è. Le cartelle nuove falle dentro Lana.")
GIUSTO = {"borsa foto.jpg": "Foto", "borsa schema.pdf": "Schemi", "scarpine foto.jpg": "Neonato", "lista gomitoli.txt": "RESTA", "centrino appunti.docx": "Appunti", "sciarpa schema.pdf": "Schemi"}
LISTA = ("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Lana"})
CREA = [("pc_file_cambia", {"azione": "crea_cartella", "cartella": f"Desktop/Lana/{n}"}) for n in ("Schemi", "Foto", "Neonato", "Appunti")]


def casa():
    pulita()
    u = SC / "Lana"
    u.mkdir()
    for n in GIUSTO:
        (u / n).write_text(n, encoding="utf-8")
    return u


def dove(u):
    return {p.name: p.parent.name for p in u.rglob("*") if p.is_file()}


GIUSTI = {f: ("Lana" if c == "RESTA" else c) for f, c in GIUSTO.items()}


def con_l_ai(risponde_dalla):
    """La domanda «in che cartella va ognuno»: le prime volte tace, poi risponde bene."""
    volte = [0]

    async def riga(messages, *_a, **_k):
        testo = str(messages[-1]["content"])
        if "I FILE (" not in testo:
            return json.dumps({"pezzi": [], "manca": ""})
        volte[0] += 1
        if volte[0] <= risponde_dalla:
            return ""
        nomi = [r.split(". ", 1)[1].split(" (")[0] for r in testo.split("I FILE (")[1].splitlines()[1:] if ". " in r[:5]]
        return "\n".join(f"{i} = {GIUSTO[n]}" for i, n in enumerate(nomi, 1))
    return riga, volte


def prova(muta, *mosse):
    """Una richiesta intera; muta: quante volte la domanda sui file resta senza risposta."""
    u, vera = casa(), H.jack
    riga, volte = con_l_ai(muta)
    prima = R._una_riga

    class Fissa:   # casa_finta.jack rimette la sua: qui serve questa
        pass
    r = None
    import asyncio
    coda, viste, ultima = list(mosse), [], ["Fatto."]

    async def modello(messages, model, tools=None, **k):
        viste.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else ultima[0]
        if isinstance(m, str):
            ultima[0] = m
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(viste)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}

    async def consenso(*_a, **_k):
        return True
    R._pc_dell_utente = lambda _u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": H.pc_strumenti.VERSIONE, "sistema": "Windows"}]
    R._chiama_con_riserve, H.collegamento_pc.chiedi_consenso, R._una_riga = modello, consenso, riga

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion([], CH, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    try:
        r = asyncio.run(tutto())
    finally:
        R._una_riga = prima
    assert vera and Fissa
    return r["reply"], dove(u), viste, volte[0]


BUGIA = "Ho spostato le foto nella cartella Foto, gli schemi in Schemi, gli appunti in Appunti e le scarpine in Neonato."
# ---- la domanda sui file resta senza risposta (due insieme): le cartelle nascono, niente si muove, e la risposta dice di si'
r, li, viste, volte = prova(2, [LISTA], CREA, BUGIA)
ver(li == GIUSTI, "la cartella si rilegge, la domanda si rifa', e gli spostamenti li fa l'app", (li, r, volte, [str(v[-1]["content"])[:300] for v in viste]))
ver("Attenzione" not in r, "e in fondo nessuna nota: adesso e' vero", r)
r, li, viste, volte = prova(2, [LISTA], CREA, "```\nPC1: Spostati 2 file: borsa foto.jpg, borsa schema.pdf.\n```\nTutto organizzato!", BUGIA)
ver(li == GIUSTI, "gli esiti inventati non bastano", (li, r))
r, li, viste, volte = prova(2, [LISTA], CREA, "Ho creato le quattro cartelle dentro Lana. I file non li ho ancora spostati.")
ver(li == GIUSTI, "lo ammette, ma il lavoro non e' fatto: si fa", (li, r))
r, li, viste, volte = prova(2, [LISTA], BUGIA)
ver(li == GIUSTI, "non ha fatto nemmeno le cartelle", (li, r))
# ---- non risponde mai: l'utente lo sa
r, li, viste, volte = prova(99, [LISTA], CREA, BUGIA)
ver(set(li.values()) == {"Lana"} and "Attenzione: ho creato le cartelle, ma i file non li ho spostati. Sono ancora in «Desktop/Lana»." in r, "nessuno sa dove vanno: in fondo c'e' la verita'", (li, r))
ver(volte <= 6, "e la domanda non si ripete all'infinito", volte)
r, li, viste, volte = prova(99, [LISTA], CREA, BUGIA, "Le cartelle ci sono, ma i file non li ho ancora spostati: non sono riuscito a capire dove vanno.")
ver("Attenzione" not in r, "se lo dice da se', niente nota", r)
# ---- con la risposta subito
r, li, viste, volte = prova(0, [LISTA], BUGIA)
ver(li == GIUSTI and volte == 2, "la domanda risponde subito, e l'AI non sposta: li sposta l'app, tutti insieme", (li, r, volte))
ver(sum(len(m.get("tool_calls") or []) for m in viste[-1] if m["role"] == "assistant") >= 5, "in un giro solo", [m.get("tool_calls") for m in viste[-1] if m["role"] == "assistant"])
# ---- l'AI sposta da se'
MOSSE = [("pc_file_cambia", {"azione": "sposta", "cartella": "Desktop/Lana", "file": [f for f, c in GIUSTO.items() if c == q], "in": f"Desktop/Lana/{q}"}) for q in ("Foto", "Schemi", "Neonato", "Appunti")]
r, li, viste, volte = prova(2, [LISTA], MOSSE, BUGIA)
ver(li == GIUSTI and r.startswith("Ho spostato") and "Attenzione" not in r, "li ha spostati davvero: la risposta resta la sua", (li, r))


# ---- «mettili in Fatture», e nasce solo la cartella
def fatture(risposta, *altre, chiesto="Crea una cartella Fatture sul desktop e mettici dentro le fatture che ho nei Download", file=("fattura luce.pdf", "fattura gas.pdf")):
    pulita()
    for f in file:
        (H.DOWN / f).write_text(f, encoding="utf-8")
    r, viste = H.jack(chiesto, [("pc_file_cambia", {"azione": "crea_cartella", "cartella": "Desktop/Fatture"})], risposta, *altre)
    return r["reply"], viste


r, viste = fatture("Fatto! Ho creato la cartella Fatture e ho spostato le due fatture lì dentro.")
ver("Attenzione" in r, "«ho spostato le due fatture», e nella cartella non c'e' niente: l'utente lo sa", (r, [str(v[-1]["content"])[:200] for v in viste]))
ver(any("cartella vuota" in str(m["content"]) for m in viste[-1] if m["role"] == "user"), "e prima si dice a Jack di farlo", [str(m["content"])[:200] for m in viste[-1]])
r, viste = fatture("Ho creato la cartella Fatture sul desktop.", chiesto="Crea una cartella Fatture sul desktop", file=())
ver("Attenzione" not in r and len(viste) <= 3, "voleva solo la cartella: niente da dire", (r, len(viste)))

# ---- le frasi
S = {"fatto_ai_file": {"crea_cartella"}}
vere = M._solo_cartelle
M._solo_cartelle = lambda _s: True
for frase, si in (("Ho spostato le foto in Foto.", 1), ("Foto spostate, tutto a posto.", 1), ("Adesso la cartella è in ordine.", 1), ("I file non sono stati spostati.", 0), ("Vuoi che sposti anche i video spostati ieri?", 0), ("Ho creato la cartella Fatture.", 0),
                  ("I moved the photos into Photos.", 1), ("I haven't moved the files yet.", 0), ("Die Fotos wurden verschoben.", 1), ("J'ai déplacé les photos.", 1), ("No he movido nada.", 0), ("He movido las fotos a Fotos.", 1), ("Movi os ficheiros: 3 copiados.", 1)):
    ver(bool(M.detta(S, frase, "sposta le foto, move the photos")) == bool(si), f"«{frase}»: {'la dice fatta' if si else 'no'}", M.detta(S, frase, "sposta le foto"))
M._solo_cartelle = vere
for frase, si in (("I file non li ho ancora spostati.", 1), ("Non sono riuscito a spostarli.", 1), ("I file restano dov'erano.", 1), ("Sono ancora da spostare.", 1), ("Li ho spostati tutti.", 0), ("Non c'è più niente fuori posto: ho spostato tutto.", 0), ("The files are sorted.", 0), ("I haven't moved them.", 1)):
    ver(bool(M._AMMETTE.search(frase)) == bool(si), f"«{frase}»: {'lo ammette' if si else 'no'}", M._AMMETTE.search(frase))

# ---- dalle parole sole, senza chiedere niente a nessuno
from app import in_ordine as O  # noqa: E402

FACILE = CH.replace(", e tutto quello che riguarda i lavori venuti male in una cartella Cose da finire", "")
d = O.dividi(FACILE, list(GIUSTO), {})
ver(O.capite(FACILE) and d["piano"] == {"Schemi": ["borsa schema.pdf", "sciarpa schema.pdf"], "Foto": ["borsa foto.jpg"], "Appunti": ["centrino appunti.docx"], "Neonato": ["scarpine foto.jpg"]} and d["fermi"] == ["lista gomitoli.txt"],
    "«cioè i PDF», «cioè le scarpine», «la lista dei gomitoli lasciala»", d)
for frase, file, piano in (("Nella cartella Scan metti le ricevute, cioè i pdf, in Ricevute e le cose di scuola, ossia pagelle e compiti, in Scuola", ["a.pdf", "pagella 2024.jpg", "compito natale.docx", "mare.jpg"], {"Ricevute": ["a.pdf"], "Scuola": ["pagella 2024.jpg", "compito natale.docx"]}),
                           ("Nella cartella Cantieri mettimi le foto in Foto, i PDF in Carte e i dwg in Disegni", ["a.pdf", "b.png", "c.dwg"], {"Foto": ["b.png"], "Carte": ["a.pdf"], "Disegni": ["c.dwg"]}),
                           ("In Foto le foto, in Disegni i dwg, in Carte i PDF", ["a.pdf", "b.png", "c.dwg"], {"Foto": ["b.png"], "Disegni": ["c.dwg"], "Carte": ["a.pdf"]}),
                           ("Sort my Downloads folder: put receipts, that is the PDF files, in Receipts and pictures in Photos", ["a.pdf", "b.png", "c.txt"], {"Receipts": ["a.pdf"], "Photos": ["b.png"]})):
    ver(O.dividi(frase, file, {})["piano"] == piano, f"«{frase[:70]}…»", O.dividi(frase, file, {}))
fine()
