"""Il programma finto di una locanda: l'elenco delle prenotazioni, «Nuova prenotazione», «Apri la scheda», «Elimina». Il telefono sta solo dentro la scheda. Niente rete, niente AI, niente PC.
Lo usano test_una_in_piu.py e test_mai_togliere.py."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in riga and not riga.lstrip().startswith("#"):
            os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1", SECRET_KEY="prova")
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, collegamento_pc, gia_concluso  # noqa: E402

GRASSI = "Ho fatto un pasticcio nel programma della locanda: la signora Grassi si ferma tre notti, non due, e le serve la culla. Sistema la sua prenotazione."

COLONNE = "Nome | Camera | Arrivo | Notti | Persone | Colazione | Culla | Note"
PRENOTATI = ["Amato Franca | 2 | 30/12/2026 | 3 | 2 | Sì | No", "Blasi Ettore | 5 | 31/12/2026 | 2 | 2 | Sì | No | arriva dopo le 22", "Grassini Ugo | 1 | 02/01/2027 | 1 | 1 | No | No", "Grassi Elena | 3 | 08/01/2027 | 2 | 2 | Sì | No | preferisce il piano alto",
             "Leone Ivo | 7 | 08/01/2027 | 4 | 5 | Sì | Sì | hanno un cane piccolo", "Marini Olga | 2 | 10/01/2027 | 2 | 2 | No | No"]
TITOLO = "Locanda dei Tre Pini - Prenotazioni"
RICORDO = "\n\nRICORDO: su questo PC, in «locanda», queste strade hanno gia' funzionato. Se una e' quella che ti serve falla tutta insieme con pc_passi, se no ignorale:\n- «Nuova prenotazione» → riempi «Nome», «Telefono» → scegli in «Camera»\n- «Camere» → «Libera»"


class Locanda:
    """L'elenco, «Nuova prenotazione», «Apri la scheda», «Elimina»; la scheda ha Nome, Notti, Culla, Salva."""
    def __init__(self, apre="Apri la scheda"):
        self.righe, self.scelta, self.scheda, self.apre, self.gesti, self.ricordo, self.chiede = list(PRENOTATI), 0, None, apre, [], RICORDO, ""

    def elenco(self):
        if self.chiede:
            return f"Adesso, finestra «Locanda dei Tre Pini» (usa questi numeri con pc_clicca_elemento):\n1. pulsante: Yes [cursore qui]\n2. pulsante: No\n3. testo: Eliminare la prenotazione di {self.chiede}?"
        if self.scheda is not None:
            n, v = self.scheda
            return (f"Adesso, finestra «{'Nuova prenotazione' if not n else 'Prenotazione di ' + v['Nome']}» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Nome (contiene «{v['Nome']}»)\n2. campo di testo: Notti (contiene «{v['Notti']}»)\n"
                    f"3. casella: Culla in camera ({'spuntata' if v['Culla'] else 'non spuntata'})\n4. pulsante: Salva\n5. pulsante: Annulla").replace(" (contiene «»)", "")
        voci = [*(f"voce di elenco: {r}" + (" (scelta)" if i == self.scelta else "") for i, r in enumerate(self.righe, 1)), "pulsante: Nuova prenotazione", *([f"pulsante: {self.apre}"] if self.apre else []), "pulsante: Elimina", "scheda: Prenotazioni (aperta)", "scheda: Camere"]
        t = f"Adesso, finestra «{TITOLO}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: {COLONNE})\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1)) + self.ricordo
        self.ricordo = ""
        return t

    def clicca(self, a):
        nome = str(a.get("nome") or "").split(": ", 1)[-1]
        self.gesti.append(nome)
        if self.chiede:
            if nome == "Yes":
                del self.righe[self.scelta - 1]
                self.scelta = 0
            self.chiede = ""
            return f"Cliccato «{nome}». (CONTROLLO: davanti adesso c'e' un'altra finestra, «{TITOLO}».)"
        if nome == "Elimina" and self.scheda is None and self.scelta:
            self.chiede = self.righe[self.scelta - 1].split(" | ")[0]
            return "Cliccato «Elimina». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Locanda dei Tre Pini».)"
        if self.scheda is None:
            if nome in self.righe or 1 <= int(a.get("numero") or 0) <= len(self.righe) and not nome:
                self.scelta = self.righe.index(nome) + 1 if nome in self.righe else int(a["numero"])
                return f"Cliccato «{nome.split(' | ')[0]}». (CONTROLLO: «{nome.split(' | ')[0]}» adesso e' scelta.)"
            if nome == "Nuova prenotazione":
                self.scheda = (0, {"Nome": "", "Notti": "1", "Culla": False})
                return "Cliccato «Nuova prenotazione». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Nuova prenotazione».)"
            if nome == self.apre and self.scelta:
                c = [x.strip() for x in self.righe[self.scelta - 1].split("|")]
                self.scheda = (self.scelta, {"Nome": c[0], "Notti": c[3], "Culla": c[6] == "Sì"})
                return f"Cliccato «{self.apre}». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Prenotazione di {c[0]}».)"
            if nome not in ("Elimina", "Prenotazioni", "Camere", "Nuova prenotazione", self.apre):
                self.gesti.pop()
                return f"Errore: «{nome}» non c'e' in questa finestra («{TITOLO}»). Numero e nome non corrispondono all'ultimo elenco: chiama di nuovo pc_elementi e usa il numero a sinistra e il nome dopo i due punti."
            return f"Cliccato «{nome}». (CONTROLLO: non e' cambiato niente.)"
        n, v = self.scheda
        if a.get("testo") is not None and nome in v:
            v[nome] = str(a["testo"])
            return f"Scritto. (CONTROLLO: il campo «{nome}» ora contiene «{a['testo']}».)"
        if nome.startswith("Culla"):
            v["Culla"] = not v["Culla"]
            return f"Cliccato «{nome}». (CONTROLLO: «{nome}» adesso e' {'spuntata' if v['Culla'] else 'non spuntata'}.)"
        if nome == "Salva":
            c = [x.strip() for x in (self.righe[n - 1] if n else f"{v['Nome']} | 3 | 08/01/2027 | 1 | 2 | No | No").split("|")]
            c[0], c[3], c[6] = v["Nome"], v["Notti"], "Sì" if v["Culla"] else "No"
            if n:
                self.righe[n - 1] = " | ".join(c)
            else:
                self.righe.insert(5, " | ".join(c))
            self.scheda = None
            return f"Cliccato «Salva». (CONTROLLO: il programma ha risposto «Prenotazione salvata: {v['Nome']}.». Aveva solo «OK», e l'ho gia' chiuso.)"
        if nome == "Annulla":
            self.scheda = None
        return f"Cliccato «{nome}». (CONTROLLO: la finestra si e' chiusa.)"


P = [None]


async def chiedi(utente, pc, azione, a=None, attesa=0, **_k):
    a = dict(a or {})
    if azione == "schermo_nuova":
        return {"ok": True, "finestre": [TITOLO]}
    if azione == "schermo_finestre":
        return {"ok": True, "testo": f"Ora e' davanti «{TITOLO}».\n\n{P[0].elenco()}" if a.get("porta_davanti") else f"Finestre aperte (» = quella davanti):\n- {TITOLO}"}
    if azione == "schermo_elementi":
        if a.get("cerca"):
            sue = [r for r in P[0].elenco().split("\n") if a["cerca"].lower() in r.lower() and r[:1].isdigit()]
            return {"ok": True, "testo": f"Finestra «{TITOLO}», solo le voci con «{a['cerca']}»:\n" + "\n".join(sue) if sue else f"Nella finestra «{TITOLO}» non c'e' niente con «{a['cerca']}»."}
        return {"ok": True, "testo": P[0].elenco()}
    if azione in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
        detto = P[0].clicca(a)
        return {"ok": False, "errore": detto[8:]} if detto.startswith("Errore: ") else {"ok": True, "testo": detto + "\n\n" + P[0].elenco()}
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": TITOLO}
    return {"ok": True, "testo": "Fatto."}


async def si(*_a, **_k):
    return True


async def niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})


collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._una_riga = chiedi, si, niente
R._pc_dell_utente = lambda u: [{"id": "p", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}]


def jack(testo, *mosse, apre="Apri la scheda", prima=()):
    """mosse: una lista di chiamate, o il testo finale. Torna (risposta, quello che ha letto l'AI, la locanda)."""
    collegamento_pc._SEMPRE.clear(), gia_concluso._FATTI.clear()   # ogni prova e' una chat sua, anche se si chiamano tutte «c1»
    P[0], coda, volte = Locanda(apre), list(mosse), []

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else "Ecco."
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(prima), testo, username="prova_una", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte, P[0]


def letto(volte):
    return "\n".join(str(m.get("content") or "") for m in volte[-1] if m.get("role") == "tool") + "\n".join(str(m.get("content") or "") for m in volte[0])
