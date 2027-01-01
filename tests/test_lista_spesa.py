"""«Aggiungi latte e uova alla lista della spesa»: resta, si legge, si spunta (app/lista_spesa.py, 1/1/2027). Senza AI e senza rete."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="", NVIDIA_API_KEY="", GROQ_API_KEY="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, config, lista_spesa as L, quotidiano, registro  # noqa: E402
assert not config.SUPABASE_URL
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, atteso in (("aggiungi latte e uova alla lista della spesa", ("aggiungi", ["latte", "uova"])), ("metti nella lista della spesa 2 litri di latte, le uova e del pane", ("aggiungi", ["2 litri di latte", "uova", "pane"])),
                  ("mi aggiungi anche il burro alla mia lista della spesa per favore?", ("aggiungi", ["burro"])), ("segna l'olio sulla lista spesa", ("aggiungi", ["olio"])), ("lista della spesa: pane, latte, 1,5 kg di farina", ("aggiungi", ["pane", "latte", "1,5 kg di farina"])),
                  ("togli il latte dalla lista della spesa", ("togli", ["latte"])), ("puoi togliere pane e uova dalla lista della spesa?", ("togli", ["pane", "uova"])), ("svuota la lista della spesa", ("svuota", [])), ("cancella la mia lista della spesa", ("svuota", [])),
                  ("cosa c'è nella lista della spesa?", ("vedi", [])), ("mostrami la lista della spesa", ("vedi", [])), ("leggimi la mia lista della spesa", ("vedi", [])), ("la mia lista della spesa", ("vedi", [])),
                  # Queste no: ci vuole l'AI
                  ("fammi la lista della spesa per una settimana", None), ("fammi una lista della spesa per 4 persone", None), ("aggiungi alla lista della spesa quello che serve per la carbonara", None), ("aggiungi gli ingredienti della pizza alla lista della spesa", None),
                  ("aggiungi latte alla lista", None), ("aggiungi 30 euro alla spesa", None), ("lista della spesa", None), ("come si fa una lista della spesa?", None), ("cosa c'è nella lista?", None), ("aggiungi il latte", None),
                  ("togli quello che ho già comprato dalla lista della spesa", None), ("non aggiungere il latte alla lista della spesa", None), ("quanto costa la mia lista della spesa?", None), ("stampami la lista della spesa", None), ("mandami la lista della spesa su WhatsApp", None)):
    chk(q, L.chiesto(q, []) == atteso, L.chiesto(q, []))
chk("se nella chat c'e' una lista scritta da Jack, tace", L.chiesto("aggiungi il latte alla lista della spesa", [{"role": "assistant", "content": "Ecco la spesa:\n- pane\n- riso\n- mele"}]) is None)

CHI, storia = "ada_spesa", []


def chat(q, **k):
    e = asyncio.run(ai_router.chat_completion(list(storia), q, username=CHI, **k))
    storia.extend(({"role": "user", "content": q}, {"role": "assistant", "content": e["reply"]}))
    return e


def nella():
    return [v["descrizione"] for v in L.di(CHI)]


e = chat("Aggiungi latte, 6 uova e pane alla lista della spesa")
chk("le mette, e c'e' la ricevuta", nella() == ["latte", "6 uova", "pane"] and e["ricevute"][0]["visto"] and e["azioni"] == ["registra_nel_registro"] and "- 6 uova" in e["reply"], e)
e = chat("aggiungi anche il burro")
chk("di seguito, senza ripetere «lista»", nella()[-1] == "burro", e)
e = chat("anche il Latte e il riso")
chk("il latte non va due volte", nella() == ["latte", "6 uova", "pane", "burro", "riso"] and "C'era già: latte." in e["reply"], e)
e = chat("togli le uova e il miele")
chk("toglie «6 uova», e dice che il miele non c'era", "6 uova" not in nella() and "non c'era: miele" in e["reply"] and e["azioni"] == ["elimina_dal_registro"], e)
storia.clear()
e = chat("cosa c'è nella lista della spesa?")
chk("in un'altra chat c'e' ancora", e["reply"].count("\n- ") == 4 and not e["ricevute"], e)
e = chat("leggimi la lista della spesa", vocale=True)
chk("a voce senza asterischi ne' trattini", e["reply"] == "Nella lista della spesa ci sono: latte, pane, burro e riso.", e)
registro.aggiungi(CHI, [{"categoria": "spese", "descrizione": "benzina", "valore": 30, "unita": "€"}])
L.fai(CHI, "aggiungi", ["latte di soia", "burro di arachidi"])
e = L.fai(CHI, "togli", ["latte"])
chk("«latte» toglie il latte, non quello di soia", "latte di soia" in nella() and "latte" not in nella(), e)
L.fai(CHI, "aggiungi", ["latte intero"])
e = L.fai(CHI, "togli", ["latte"])
chk("due che si somigliano: chiede quale, e non tocca niente", "quale tolgo?" in e[0] and not e[1] and len([x for x in nella() if "latte" in x]) == 2, e)
e = chat("svuota la lista della spesa")
chk("la svuota, dice cosa c'era, e le spese restano", not nella() and "burro" in e["reply"] and [v["descrizione"] for v in registro.tutte(CHI)] == ["benzina"], e)
chk("le cose da comprare non sono soldi spesi", not quotidiano._e_spesa({"categoria": L.CATEGORIA, "valore": None}))
chk("vuota: lo dice", "è vuota" in chat("mostrami la lista della spesa")["reply"])
chk("un altro non la vede", not L.di("leo_spesa"))
t0 = time.perf_counter()
for brutto in ("aggiungi " + "a " * 140 + "lista", "aggiungi alla lista della spesa " + "e " * 130, "lista della spesa: " + "," * 250, "ok " * 90 + "lista", "togli " + "dalla lista " * 24, "la mia " * 40 + "lista"):
    L.chiesto(brutto, [])
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
