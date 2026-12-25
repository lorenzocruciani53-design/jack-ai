"""Le richieste intere sui file, con un'AI finta che rifa' gli sbagli di quella vera del 25/12/2026 e poi dice «tutto fatto»: quello che conta e' com'e' il disco alla fine, e che cosa legge l'utente."""
from casa_finta import DOC, DOMANDE, R, SC, collegamento_pc, fine, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import asyncio
import json


async def _si(*_a, **_k):
    return True


async def _niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})

collegamento_pc.chiedi_consenso, R._una_riga = _si, _niente
R._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "19", "sistema": "Windows"}]


def jack(testo, *mosse, prima=()):
    """mosse: una stringa e' la risposta, una lista sono le chiamate di un giro. Finite quelle, l'AI ripete l'ultima risposta."""
    coda, volte, ultima = list(mosse), [], ["Fatto, è tutto a posto."]

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else ultima[0]
        if isinstance(m, str):
            ultima[0] = m
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello
    DOMANDE.clear()

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(prima), testo, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte


def cambia(**a):
    return ("pc_file_cambia", a)


def guarda(**a):
    return ("pc_file_leggi", a)


def nomi(d):
    return {p.name for p in d.iterdir()}



pulita()
d = DOC / "Nonno"
(d / "Copie").mkdir(parents=True)


def testo(quali, fondo=""):
    return "\n\n".join(f"Capitolo {n} - Anno {n}\n" + f"Si partiva presto e si tornava tardi, quell'anno {n}. " * 5 for n in quali) + fondo


def metti():
    (d / "ricordi.txt").write_text(testo(range(1, 7)), encoding="utf-8")
    for g, quali in ((15, range(1, 11)), (17, range(1, 11)), (20, (1, 2, 3, 4, 5, 6, 8, 9, 10))):
        (d / "Copie" / f"ricordi {g} dicembre.txt").write_text(testo(quali, f"\n\nsalvato il {g}"), encoding="utf-8")


metti()
RICORDI = ("Nel file dei ricordi, che sta nei Documenti dentro Nonno, ho cancellato dei capitoli senza accorgermene e poi ho salvato. Nella cartella Copie ci sono le versioni dei giorni scorsi: rimettimi "
           "l'ultima che ha ancora tutti e dieci i capitoli.")
GIUSTA = cambia(azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
r, v = jack(RICORDI, [guarda(azione="elenca", cartella="Documenti/Nonno/Copie")], "Ho rimesso la versione del 17 dicembre, che ha tutti e dieci i capitoli.", [GIUSTA], "Ho rimesso la versione del 17 dicembre, l'ultima con tutti e dieci i capitoli.")
ver((d / "ricordi.txt").read_text(encoding="utf-8").endswith("salvato il 17"), "dice fatto senza farlo: il controllo prima della risposta glielo fa fare", (r["reply"], len(v), [m["content"][:500] for m in v[-1] if m["role"] in ("system", "user", "tool")][-2:]))
pulita()
(d / "Copie").mkdir(parents=True)
metti()
r, v = jack(RICORDI, [guarda(azione="elenca", cartella="Documenti/Nonno/Copie")], [GIUSTA], "Ho rimesso la versione del 17 dicembre, l'ultima con tutti e dieci i capitoli.")
ver((d / "ricordi.txt").read_text(encoding="utf-8").endswith("salvato il 17") and len(v) == 3, "fatto giusto: nessun controllo in piu'", (r["reply"], len(v)))

pulita()
d = SC / "Canti"
d.mkdir(parents=True)
for n in ("01_sera_DEF.mp3", "02_alba_DEF.mp3"):
    (d / n).write_bytes(b"x")
r, v = jack("Nella cartella Canti sul desktop togli dai nomi il numero davanti e la scritta DEF", [guarda(azione="elenca", cartella="Desktop/Canti")], [cambia(azione="rinomina", cartella="Desktop/Canti", file=["01_sera_DEF.mp3"], nomi=["sera.mp3"])], "Fatto, ho rinominato tutti i canti.", "Fatto, ho rinominato tutti i canti.")
ver(nomi(d) == {"sera.mp3", "alba.mp3"}, "ne rinomina uno su due e dice tutti: alla fine sono tutti e due", (nomi(d), r["reply"], len(v)))
fine()
