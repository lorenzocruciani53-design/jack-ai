"""Tante richieste normali una dopo l'altra nella stessa chat (1/1/2027): ognuna con la mossa giusta e la risposta giusta. Nessun controllo deve fermarla, rimandarla o aggiungerci una nota per colpa di quello che si era
detto prima. Alla prima prova ne rovinava una su dodici: «dimmi una barzelletta», dopo «aggiungi il sale alla lista», usciva con «Ho solo guardato, sul computer non ho cambiato niente».

python test_chat_lunghe.py [quante chat] [seme]"""
import io
import contextlib
import pathlib
import random
import sys

QUI = pathlib.Path(__file__).resolve().parent
QUANTE, SEME = int(sys.argv[1]) if len(sys.argv) > 1 else 5, int(sys.argv[2]) if len(sys.argv) > 2 else 7
sys.argv[1:] = ["nessuna"]   # di test_domande_normali servono solo gli elenchi
testo = (QUI / "test_domande_normali.py").read_text(encoding="utf-8")
inizio, chiacchiere = testo.index('\nif PARTE in ("", "3"):'), testo.index("# ---- chiacchiere a piu' battute")
spazio = {"__file__": str(QUI / "test_domande_normali.py"), "__name__": "elenchi"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(testo[:inizio] + "\n" + testo[chiacchiere:testo.index("\nif PARTE in", chiacchiere)], "test_domande_normali.py", "exec"), spazio)
jack, ver, fine, da_leggere, da_cambiare = (spazio[n] for n in ("jack", "ver", "fine", "da_leggere", "da_cambiare"))
import casa_finta  # noqa: E402

for nome in ("ESITI", "esiti", "_ESITI"):   # le prove di prima non si ricontano
    if isinstance(getattr(casa_finta, nome, None), list):
        getattr(casa_finta, nome).clear()
A_PAROLE = [("parole", che, [], risposta) for che, risposta in spazio["A_VOCE"]]
COI_FILE = [("leggere", x[0], [x[1]], x[2]) for x in spazio["SUI_FILE"]] + [("cambiare", x[0], x[1], x[2]) for x in spazio["LAVORI"]]
altri = (QUI / "test_lavori_normali.py").read_text(encoding="utf-8")
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(altri[:altri.index("\nfrom app import documento_detto")], "test_lavori_normali.py", "exec"), curricula := {"__name__": "elenchi"})
COI_FILE += [("curriculum", x[0], x[1], x[2]) for x in curricula["LAVORI"]]
LE_CASE = {"leggere": da_leggere, "cambiare": da_cambiare, "curriculum": curricula["casa"]}
caso = random.Random(SEME)
for chat in range(QUANTE):
    storia, richieste = [], caso.sample(COI_FILE, 9) + caso.sample(A_PAROLE, 6)
    caso.shuffle(richieste)
    for tipo, che, mosse, risposta in richieste:
        LE_CASE.get(tipo, da_cambiare)()
        r, volte = jack(che, *mosse, *[risposta] * 4, prima=storia[-20:])
        storti = [str(m.get("content"))[:160] for m in volte[-1] if m.get("role") == "tool" and (str(m.get("content")).startswith(("Errore", "NON ")) or "caduto" in str(m.get("content")))]
        note = [str(m["content"])[50:230] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]
        ver(len(volte) == len(mosse) + 1 and r["reply"].strip() == risposta.strip() and not storti, f"chat {chat + 1}: «{che[:60]}» dopo «{storia[-2]['content'][:40] if storia else ''}»", (len(volte), note[:1], storti, r["reply"][-120:]))
        storia += [{"role": "user", "content": che}, {"role": "assistant", "content": risposta, "azioni": r.get("azioni") or []}]   # come si salva la chat vera
# «Anche l'olio», «no niente febbre», «anzi chiamala Vacanze»: a che cosa rispondono non cambia, qualunque cosa ci fosse prima nella chat.
DETTE = [(x[1], x[3], [] if x[0] == "parole" else ["pc_file_leggi"] if x[0] == "leggere" else ["pc_file_cambia"]) for x in COI_FILE + A_PAROLE]
for prima, che, mosse, risposta in spazio["SEGUITI"]:
    da_cambiare()
    (casa_finta.SC / "Viaggio").mkdir(exist_ok=True)
    storia = [m for q, r, a in caso.sample(DETTE, caso.randint(1, 5)) for m in ({"role": "user", "content": q}, {"role": "assistant", "content": r, "azioni": a})] + list(prima)
    r, volte = jack(che, *mosse, *[risposta] * 4, prima=storia[-20:])
    note = [str(m["content"])[50:230] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]
    ver(len(volte) == len(mosse) + 1 and r["reply"].strip() == risposta.strip(), f"un seguito, in una chat lunga: «{che[:60]}»", ([m["content"][:60] for m in storia if m["role"] == "user"][-3:], note[:1], r["reply"][-120:]))
fine()
