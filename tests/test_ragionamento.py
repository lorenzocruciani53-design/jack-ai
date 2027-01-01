import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="")  # Niente servizi veri nelle prove
import asyncio, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router as r, ragionamento as rg
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))

# --- Smistamento: i conti travestiti da domande facili ora vanno pensati, il resto resta veloce.
for domanda in ("Ho 3 mele, ne mangio 2 e poi ne compro il doppio di quelle che mi sono rimaste. Quante mele ho?",
                "Anna ha 4 fratelli maschi e ognuno di loro ha 2 sorelle. Quante figlie femmine hanno i genitori?",
                "Le ninfee raddoppiano ogni giorno e coprono il lago in 48 giorni. In quanti giorni ne coprono metà?",
                "Un treno parte alle 9 e va a 120 km/h. A che ora arriva a 300 km?"):
    ok(rg.valuta(domanda).profonda, f"va pensata: {domanda[:50]}")
for domanda in ("Quanti giorni ha febbraio nel 2028?", "Qual è la capitale dell'Australia?", "Chi sei e cosa sai fare?",
                "Dammi 5 idee per una festa di 30 persone", "Traduci in inglese: domani vado al mare"):
    ok(not rg.valuta(domanda).profonda, f"resta veloce: {domanda}")
ok(rg.valuta("È un indovinello: chi è più grande?").difficolta >= 1, "«indovinello» conta")

# --- Il segnale
ok(rg.e_segnale("[CI PENSO]") and rg.e_segnale("  **[ci penso]**") and not rg.e_segnale("Ci penso io!"), "segnale riconosciuto")
ok(rg.forse_segnale("") and rg.forse_segnale("[C") and rg.forse_segnale("**[CI P"), "inizio ancora ambiguo: si aspetta")
ok(not rg.forse_segnale("Ciao") and not rg.forse_segnale("[1, 2]"), "risposta vera: si mostra subito")


# --- Streaming: l'utente non vede mai il segnale, e il resto arriva come prima.
class Flusso:
    def __init__(self, pezzi): self.pezzi, self.status_code = pezzi, 200
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def aiter_lines(self):
        for p in self.pezzi:
            yield "data: " + json.dumps({"choices": [{"delta": {"content": p}}]})
        yield "data: [DONE]"


PEZZI: list[str] = []


class Client:
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def stream(self, *a, **k): return Flusso(PEZZI)


r.httpx.AsyncClient = Client


async def flusso(pezzi, attende=True):
    PEZZI[:] = pezzi
    visto: list[str] = []
    r._EVENTI.set(lambda tipo, dato="": visto.append(dato) if tipo == "testo" else (visto.clear() if tipo == "reset" else None))
    r._ATTENDI_SEGNALE.set(attende)
    msg = (await r._chiama_openrouter_stream({}, {}))["choices"][0]["message"]
    return msg.get("content"), "".join(visto)


contenuto, visto = asyncio.run(flusso(["[CI", " PEN", "SO]"]))
ok(rg.e_segnale(contenuto) and visto == "", "segnale a pezzi: riconosciuto e mai mostrato")
contenuto, visto = asyncio.run(flusso(["**[CI PENSO]**"]))
ok(visto == "", "segnale in grassetto: mai mostrato")
contenuto, visto = asyncio.run(flusso(["Ciao", " a te!"]))
ok(visto == "Ciao a te!" and contenuto == "Ciao a te!", "risposta normale: arriva intera")
contenuto, visto = asyncio.run(flusso(["[", "1, 2]"]))
ok(visto == "[1, 2]", "risposta che inizia con [: mostrata appena si capisce")
contenuto, visto = asyncio.run(flusso(["[C"]))
ok(visto == "[C", "risposta cortissima rimasta in sospeso: mostrata alla fine")
contenuto, visto = asyncio.run(flusso(["[CI PENSO]"], attende=False))
ok(visto == "[CI PENSO]", "fuori dal ramo veloce lo streaming resta com'era")
r._EVENTI.set(None)

# --- Il percorso intero: una domanda insidiosa non aspetta piu' che il modello veloce se ne accorga (quasi mai
# succedeva): pensa subito, in una chiamata sola, senza la regola del segnale.
chiamate: list[dict] = []


async def finta(messages, model, tools):
    sistema = messages[0]["content"]
    if sistema.startswith(rg.PROMPT_REVISORE):
        return {"choices": [{"message": {"role": "assistant", "content": "OK"}}]}
    chiamate.append({"model": model, "pensiero": r._PENSIERO.get(), "segnale": rg.ISTRUZIONE_SEGNALE in sistema,
                     "metodo": rg.METODO_PROFONDO in sistema})
    return {"choices": [{"message": {"role": "assistant", "content": "Ci vai in macchina: la macchina deve arrivare all'autolavaggio."}}]}


r._chiama_con_riserve = finta
esito = asyncio.run(r.chat_completion([], "Devo lavare la macchina e l'autolavaggio è a 50 metri. Ci vado a piedi o in macchina?",
                                      username="prova_ragionamento"))
ok(len(chiamate) == 1 and chiamate[0]["model"] == r.MODELLO_GENERICO and chiamate[0]["pensiero"] == "medio"
   and not chiamate[0]["segnale"], "domanda insidiosa: modello veloce che pensa subito, una chiamata")
ok("macchina" in esito["reply"], "la risposta arriva")
ok(rg.e_segnale("**CI PENSO**.") and rg.e_segnale("[CI PENSO]") and not rg.e_segnale("Ci penso io!"),
   "il segnale senza quadre e' sempre il segnale, mai una risposta")
ok(rg.forse_segnale("**CI P") and not rg.forse_segnale("Ciao"), "segnale senza quadre in arrivo: non si mostra")

# Una domanda facile che il modello non segnala: una sola chiamata, nessun passo in piu'.
chiamate.clear()


async def finta_facile(messages, model, tools):
    chiamate.append(model)
    return {"choices": [{"message": {"role": "assistant", "content": "Leonardo."}}]}


r._chiama_con_riserve = finta_facile
esito = asyncio.run(r.chat_completion([], "Perché gli uccelli cantano al mattino?", username="prova_ragionamento"))
ok(chiamate == [r.MODELLO_GENERICO] and esito["reply"] == "Leonardo." and not esito["passi"], "domanda facile: una chiamata sola")

# Livelli: 3 pensa piu' a fondo di 2.
pensieri: list[str] = []


async def finta_livello(messages, model, tools):
    if not messages[0]["content"].startswith(rg.PROMPT_REVISORE):
        pensieri.append(r._PENSIERO.get())
    return {"choices": [{"message": {"role": "assistant", "content": "OK" if pensieri else "Risposta."}}]}


r._chiama_con_riserve = finta_livello
difficile = ("Guadagno 1800 euro al mese: mi conviene un mutuo da 150.000 euro a 25 anni al 3% o restare in affitto a 700 "
             "euro? Analizza pro e contro e calcola la rata. Cosa mi consigli?")
ok(rg.valuta(difficile).difficolta == 3, "decisione con conti e piu' richieste: livello 3")
asyncio.run(r.chat_completion([], difficile, username="prova_ragionamento"))
ok(pensieri[:1] == ["alto"], "livello 3: pensiero alto")
pensieri.clear()
media = "Mi conviene comprare casa o restare in affitto? Ragiona sui pro e contro"
ok(rg.valuta(media).difficolta == 2, "decisione senza conti: livello 2")
asyncio.run(r.chat_completion([], media, username="prova_ragionamento"))
ok(pensieri[:1] == ["medio"], "livello 2: pensiero medio")

# --- Il revisore cambia la risposta solo se sa dire qual e' l'errore.
BOZZA = "In macchina: la macchina da lavare deve arrivare all'autolavaggio, a piedi resterebbe a casa sporca."


def revisore(testo):
    async def chiama(messages):
        chiama.visto = messages[1]["content"]
        return testo
    return chiama


async def parere(testo, insidiosa=False):
    c = revisore(testo)
    esito = await rg.secondo_parere("Devo lavare la macchina, l'autolavaggio e' a 50 metri: vado a piedi o in macchina?",
                                    BOZZA, "", c, insidiosa=insidiosa)
    return esito, c.visto


# --- E legge la domanda insieme ai messaggi di prima, se no «quindi per 3 uova?» vuol dire un'altra cosa (23/12/2026).
storia = [{"role": "user", "content": "faccio la crostata ma ho lo stampo più grande"}, {"role": "tool", "content": "roba interna"},
          {"role": "assistant", "content": "Moltiplica tutte le dosi per 1,4."}]
prima = rg.messaggi_di_prima(storia)
ok("UTENTE: faccio la crostata" in prima and "JACK: Moltiplica" in prima and "roba interna" not in prima, "i messaggi di prima, senza quelli interni")
c = revisore("OK")
asyncio.run(rg.secondo_parere("quindi quanto burro metto se ne vuole 100 grammi?", "Metti 140 grammi di burro: 100 per 1,4 fa 140.", "", c, prima=prima))
ok(c.visto.index("Moltiplica") < c.visto.index("quanto burro") < c.visto.index("140 grammi"), "revisore: vede prima la chat, poi la domanda e la bozza")
ok(rg.con_i_messaggi_di_prima("ciao", "") == "ciao" and "Moltiplica" in rg.con_i_messaggi_di_prima("quanto burro?", prima),
   "anche chi risolve per conto suo")
ok(rg.messaggi_di_prima([]) == "" and rg.messaggi_di_prima(None) == "", "chat nuova: niente")

LUNGA = "A piedi: sono solo 50 metri, e' piu' comodo e non consumi benzina per un tragitto cosi' breve."
ok(asyncio.run(parere("OK"))[0] is None, "revisore: OK lascia la bozza")
ok(asyncio.run(parere("CORRETTA:\n" + LUNGA))[0] is None, "revisore: senza dire l'errore non cambia niente")
ok(asyncio.run(parere("ERRORE: boh\nCORRETTA:\n" + LUNGA))[0] is None, "revisore: errore troppo vago, niente cambio")
esito = asyncio.run(parere("ERRORE: la bozza sbaglia il conto, 3 x 4 fa 12 e non 14 come scritto.\nCORRETTA:\n" + LUNGA))[0]
ok(esito == LUNGA, "revisore: errore dimostrato, risposta corretta")
ok(rg.AVVISO_TRABOCCHETTO in asyncio.run(parere("OK", insidiosa=True))[1], "revisore: avvisato che la domanda e' insidiosa")
ok(rg.AVVISO_TRABOCCHETTO not in asyncio.run(parere("OK"))[1], "revisore: niente avviso sulle domande normali")

# --- Conti sulle lettere: li fa l'app, esatti.
ok("compare 3 volte" in rg.fatti_certi("Quante r ci sono in Ferrari?"), "lettere: r in ferrari = 3")
ok("compare 3 volte" in rg.fatti_certi("Nella parola strawberry, quante r?"), "lettere: parola prima, lettera dopo")
ok("ha 4 lettere" in rg.fatti_certi("Quante lettere ha la parola ciao?"), "lettere: lunghezza della parola")
ok(rg.fatti_certi("Quante mele ci sono nel cesto?") == "" and rg.fatti_certi("Quante persone ci sono in Italia?") == "",
   "lettere: le altre domande con «quante» non c'entrano")

# --- Le fermate dell'app sono «non fatto» (26/12/2026: «NON SCELTO» dentro una fila contava come riuscito).
for fermata in ("NON RINOMINATO: in un nome nuovo ci va solo quello che ha detto l'utente", "NON RINOMINATO ANCORA: il nome sta scritto dentro", "NON SPOSTATO: «*» vuol dire proprio tutto", "NON CREATO: le ore non sono quelle dei documenti",
                "NON CREATA: l'utente non ha chiesto una presentazione", "NON AGGIUNTO: nel foglio c'e' gia'", "NON SCELTO: «10:30» non e' l'ora che ha detto l'utente", "NON SOSTITUITO: sono di due tipi diversi", "PC1: NON SPOSTATO: il file e' aperto"):
    ok(bool(rg.fallito("pc_file_cambia", fermata)), f"fermata dell'app: {fermata[:40]}")
for a_posto in ("NON ERA APERTO: non c'era niente da chiudere", "NON CAMBIATA: «Privacy» era gia' spuntata: vai avanti", "PC1: Spostati in Carte: 4, controllato.", "Cliccato «Prenota».", "NON TROVATO: «verbale» non c'e' nei messaggi"):
    ok(not rg.fallito("pc_clicca_elemento", a_posto), f"non e' una fermata: {a_posto[:40]}")
q, stessa = rg.Quaderno("x"), {"azione": "rinomina", "file": "a.pdf"}
q.registra("pc_file_cambia", stessa, "NON RINOMINATO ANCORA: li ho aperti io")
ok(not q.gia_fallito("pc_file_cambia", stessa), "la stessa chiamata, dopo averli letti, puo' essere quella giusta")
q.registra("pc_file_cambia", stessa, "NON RINOMINATO: quel mese nel documento non c'e'")
ok(q.gia_fallito("pc_file_cambia", stessa), "alla terza uguale basta")

# --- Il gemello su NVIDIA: stesso modello, pensiero spento sul ramo veloce.
ok(r._GEMELLI_NVIDIA.get(r.MODELLO_GENERICO, "").startswith("nvidia/nemotron-3.5-lightning"), "gemello del modello veloce")
ok(r._GEMELLI_NVIDIA.get(r.MODELLO_FORTE, "").startswith("nvidia/nemotron-3-ultra"), "gemello del modello forte")
print("tutto ok")
