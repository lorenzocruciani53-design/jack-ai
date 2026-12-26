"""«La signora Grassi si ferma tre notti, non due, e le serve la culla. Sistema la sua prenotazione», e l'AI ha premuto «Nuova prenotazione» (26/12/2026, app/quello_che_ha_gia.py). Programma, PC e AI finti: niente rete.

    python tests/test_una_in_piu.py
"""
import asyncio
import json
import os
import pathlib
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parent.parent
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in riga and not riga.lstrip().startswith("#"):
            os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="1", JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1", SECRET_KEY="prova")
sys.path.insert(0, str(RADICE))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router as R, collegamento_pc, elenco_visto, note_tradotte, quello_che_ha_gia as Q, quello_giusto  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1500]}", flush=True)


# ---- chi vuole cambiare quella che c'e', e chi ne vuole un'altra
GRASSI = "Ho fatto un pasticcio nel programma della locanda: la signora Grassi si ferma tre notti, non due, e le serve la culla. Sistema la sua prenotazione."
for detto in (GRASSI, "Sposta la prenotazione di Grassi al 9 gennaio", "Cambia la camera della signora Grassi: mettila nella 4", "La Grassi disdice, togli la sua prenotazione", "Correggi il telefono di Grassi", "Elimina Grassi dall'elenco", "Update Grassi's booking to three nights",
              "Allunga di una notte il soggiorno della Grassi", "Aggiorna la scheda di Grassi", "Ändere die Buchung von Grassi", "Modifie la réservation de Grassi", "Modifica la reserva de Grassi"):
    ver(Q.cambia_la_sua(detto), f"vuole cambiare la sua: «{detto[:70]}»")
for detto in ("Prenota una camera per Grassi dal 9 gennaio", "Aggiungi una prenotazione per la signora Grassi", "Sistema Grassi in una nuova prenotazione", "Cambia: fai un'altra prenotazione per Grassi", "Quante notti si ferma Grassi?", "Crea la scheda di Grassi", "",
              "Registra la prenotazione di Grassi, tre notti", "Fabbri vuole una camera per due notti", "Metti anche una prenotazione nuova per Grassi, e correggi il telefono"):
    ver(not Q.cambia_la_sua(detto), f"e qui no: «{detto[:70]}»")

COLONNE = "Nome | Camera | Arrivo | Notti | Persone | Colazione | Culla | Note"
PRENOTATI = ["Amato Franca | 2 | 30/12/2026 | 3 | 2 | Sì | No", "Blasi Ettore | 5 | 31/12/2026 | 2 | 2 | Sì | No | arriva dopo le 22", "Grassini Ugo | 1 | 02/01/2027 | 1 | 1 | No | No", "Grassi Elena | 3 | 08/01/2027 | 2 | 2 | Sì | No | preferisce il piano alto",
             "Leone Ivo | 7 | 08/01/2027 | 4 | 5 | Sì | Sì | hanno un cane piccolo", "Marini Olga | 2 | 10/01/2027 | 2 | 2 | No | No"]
TITOLO = "Locanda dei Tre Pini - Prenotazioni"
RICORDO = "\n\nRICORDO: su questo PC, in «locanda», queste strade hanno gia' funzionato. Se una e' quella che ti serve falla tutta insieme con pc_passi, se no ignorale:\n- «Nuova prenotazione» → riempi «Nome», «Telefono» → scegli in «Camera»\n- «Camere» → «Libera»"


class Locanda:
    """L'elenco, «Nuova prenotazione», «Apri la scheda», «Elimina»; la scheda ha Nome, Notti, Culla, Salva."""
    def __init__(self, apre="Apri la scheda"):
        self.righe, self.scelta, self.scheda, self.apre, self.gesti, self.ricordo = list(PRENOTATI), 0, None, apre, [], RICORDO

    def elenco(self):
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
        return {"ok": True, "testo": P[0].elenco()}
    if azione in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
        return {"ok": True, "testo": P[0].clicca(a) + "\n\n" + P[0].elenco()}
    if azione == "schermo_finestra":
        return {"ok": True, "titolo": TITOLO}
    return {"ok": True, "testo": "Fatto."}


async def si(*_a, **_k):
    return True


async def niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})


collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._una_riga = chiedi, si, niente
R._pc_dell_utente = lambda u: [{"id": "p", "nome": "PC1", "acceso": True, "versione": "22", "sistema": "Windows"}]


def jack(testo, *mosse, apre="Apri la scheda"):
    """mosse: una lista di chiamate, o il testo finale. Torna (risposta, quello che ha letto l'AI, la locanda)."""
    collegamento_pc._SEMPRE.clear()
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
        return await R.chat_completion([], testo, username="prova_una", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte, P[0]


def letto(volte):
    return "\n".join(str(m.get("content") or "") for m in volte[-1] if m.get("role") == "tool") + "\n".join(str(m.get("content") or "") for m in volte[0])


FILA = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Nuova prenotazione"}, {"fai": "scrivi", "nome": "Nome", "testo": "Grassi signora"}, {"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
GIUSTI = [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Notti", "testo": "3"}, {"fai": "clicca", "nome": "Culla in camera"}, {"fai": "clicca", "nome": "Salva"}]})]
r, v, p = jack(GRASSI, FILA, GIUSTI, "Fatto: Grassi Elena si ferma 3 notti, con la culla.")
ver(p.righe[3].startswith("Grassi Elena | 3 | 08/01/2027 | 3 | 2 | Sì | Sì") and len(p.righe) == 6, "cambiata la sua, e nessuna prenotazione in piu'", (p.righe, p.gesti, r["reply"]))
ver("Nuova prenotazione" not in p.gesti and p.gesti[:2] == [PRENOTATI[3], "Apri la scheda"], "«Nuova prenotazione» non l'ha premuto nessuno: l'app ha aperto la sua", p.gesti)
ver("Ho aperto io la sua, «Grassi Elena" in letto(v) and "2. campo di testo: Notti (contiene «2»)" in letto(v), "all'AI: di chi e', e la scheda davanti", letto(v)[:1500])
ver("«Nuova prenotazione» → riempi" not in letto(v) and "«Camere» → «Libera»" in letto(v), "e fra le strade che conosce quella non gliela ricorda", [x for x in letto(v).splitlines() if "→" in x])
ver("Attenzione" not in r["reply"], "la risposta resta la sua", r["reply"])

r, v, p = jack(GRASSI, [("pc_clicca_elemento", {"numero": 7, "nome": "Nuova prenotazione"})], GIUSTI, "Fatto.", apre="")
ver("Nuova prenotazione" not in p.gesti and "aprila (di solito con un doppio clic sulla riga)" in letto(v), "senza un pulsante che apre: sceglie la riga, e dice come si apre", (p.gesti, letto(v)[-900:]))
r, v, p = jack("Nel programma della locanda la signora Grassi ha disdetto, togli la sua prenotazione", [("pc_clicca_elemento", {"numero": 7, "nome": "Nuova prenotazione"})], "Non sono riuscito a toglierla.")
ver(p.gesti == [PRENOTATI[3]] and "adesso togli quella" in letto(v), "per toglierla non serve aprirla", (p.gesti, letto(v)[-600:]))
r, v, p = jack("Nel programma della locanda aggiungi una prenotazione per la signora Grassi, tre notti", FILA, "Fatto: aggiunta.")
ver(len(p.righe) == 7 and p.gesti[0] == "Nuova prenotazione" and "«Nuova prenotazione» → riempi" in letto(v), "se ne vuole una nuova, si fa la nuova", (p.righe, p.gesti))
r, v, p = jack("Nel programma della locanda sistema la prenotazione della signora Zanetti: tre notti", FILA, "Fatto.")
ver(p.gesti[:1] == ["Nuova prenotazione"], "la Zanetti nell'elenco non c'e': qui non si sa, e decide l'AI", p.gesti)

# ---- se ci arriva per un'altra strada, prima di rispondere
VIA = [("pc_clicca_elemento", {"nome": "Prenotazioni > Nuova prenotazione"})]


def passata(*righe_dopo, chiesto=GRASSI, prima=PRENOTATI):
    s = {"sul_pc": True, "user_message": chiesto, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}]}
    for righe in (prima, *righe_dopo):
        quello_giusto.segna(s, f"Adesso, finestra «{TITOLO}» (usa questi numeri):\n(Tabella, colonne: {COLONNE})\n" + "\n".join(f"{i}. voce di elenco: {r}" for i, r in enumerate(righe, 1)), chiesto, chiesto)
    return s


NATA = "Grassi signora | 3 | 08/01/2027 | 3 | 2 | No | Sì"
DOPO = [*PRENOTATI[:5], NATA, PRENOTATI[5]]
ver(Q.una_in_piu(passata(DOPO), GRASSI) == (NATA, PRENOTATI[3]), "ne ha fatta una nuova, e la sua e' com'era", Q.una_in_piu(passata(DOPO), GRASSI))
ver("Cambia quella; poi togli la riga in piu'" in Q.rimasta(passata(DOPO), GRASSI) and Q.verita(passata(DOPO), GRASSI).startswith("Attenzione: ne ho aggiunta una nuova, «Grassi signora"), "all'AI, e poi all'utente")
cambiata = [PRENOTATI[3].replace("| 2 | 2 | Sì | No", "| 3 | 2 | Sì | Sì") if r == PRENOTATI[3] else r for r in PRENOTATI]
for s, chiesto, nome in ((passata(cambiata), GRASSI, "cambiata la sua"), (passata([*cambiata[:5], NATA, cambiata[5]]), GRASSI, "cambiate tutte e due: la sua e' a posto"), (passata(PRENOTATI[2:]), GRASSI, "ha scorso l'elenco"),
                         (passata(PRENOTATI, prima=PRENOTATI[:4]), GRASSI, "ne sono comparse due: un filtro tolto"), (passata(DOPO, PRENOTATI), GRASSI, "quella in piu' l'ha gia' tolta"),
                         (passata(DOPO, chiesto="Aggiungi una prenotazione per la signora Grassi"), "Aggiungi una prenotazione per la signora Grassi", "voleva proprio una nuova"), (passata(), GRASSI, "non e' successo niente"), ({}, GRASSI, "niente tabelle"), ({"tabelle_viste": {"x": None}}, GRASSI, "stato storto")):
    ver(Q.una_in_piu(s, chiesto) == ("", ""), f"niente da dire: {nome}", Q.una_in_piu(s, chiesto))
eng = "The booking has been fixed: three nights with a cot for Mrs Grassi."
ver("I added a new one, “Grassi signora" in note_tradotte.nella_sua(eng + "\n\n" + Q.verita(passata(DOPO), GRASSI), "fix the booking"), "in inglese la nota e' in inglese", note_tradotte.nella_sua(eng + "\n\n" + Q.verita(passata(DOPO), GRASSI), ""))

# ---- nelle pagine si dice soltanto; dati storti; testi enormi
PAGINA = ("Browser di Jack, mano 1: «Soci» (https://soci.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n(Tabella, colonne: Nome | Tessera | Scade)\n1. riga: Grassi Elena | 204 | 31/01/2027\n2. riga: Grassini Ugo | 208 | 31/03/2027\n3. riga: Marini Olga | 211 | 30/06/2027\n"
          "4. pulsante: Nuovo socio\n5. link: Modifica")
s = {"pc_id": "p", "user_message": "Cambia la scadenza della tessera di Grassi: 31/12/2027", "messages": []}
elenco_visto.segna(s, "p", "browser_elementi", {"mano": 1}, {"ok": True, "testo": PAGINA})
fatti = []


async def gesto(n, a):
    fatti.append((n, a))
    return "Errore"
no = asyncio.run(Q.la_sua(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Nuovo socio"}, s["user_message"], gesto))
ver(no.startswith("NON PREMUTO") and "e' la 1, «Grassi Elena | 204" in no and not fatti, "in una pagina non si clicca da soli", (no, fatti))
ver(asyncio.run(Q.la_sua(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Nuovo socio"}, s["user_message"], gesto)) == "", "la seconda volta decide l'AI")
for a in (None, {}, {"nome": None}, {"numero": "x"}, {"nome": ["Nuovo"]}):
    ver(asyncio.run(Q.la_sua({"pc_id": "p"}, "pc_clicca_elemento", a, GRASSI, gesto)) == "", f"dati storti: {a}")
ver(Q.senza_le_nuove(None, GRASSI) is None and Q.senza_le_nuove("ciao", GRASSI) == "ciao" and Q.senza_le_nuove("Ok." + RICORDO, "Prenota per Grassi") == "Ok." + RICORDO, "il ricordo resta quando serve")
ver("RICORDO" not in Q.senza_le_nuove("Ok.\n\nRICORDO: queste strade:\n- «Nuovo cliente» → riempi «Nome»\n\nQUESTO COMPUTER: Windows 11", GRASSI) and "QUESTO COMPUTER" in Q.senza_le_nuove("Ok.\n\nRICORDO: queste strade:\n- «Nuovo cliente» → riempi «Nome»\n\nQUESTO COMPUTER: Windows 11", GRASSI),
    "se le strade erano tutte di quelle, il ricordo non si racconta affatto")
t0 = time.time()
for lungo in ("cambia " * 4000, "sistema la " * 3000, "a" * 40000, "- «" * 9000, "\n\nRICORDO: " * 3000, "+ " * 9000):
    Q.cambia_la_sua(lungo), Q.senza_le_nuove(lungo + RICORDO + lungo, GRASSI), Q._NE_FA_UNA.match(lungo), Q._LA_APRE.match(lungo)
ver(time.time() - t0 < 2, "svelta coi testi enormi", f"{time.time() - t0:.2f} s")

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
