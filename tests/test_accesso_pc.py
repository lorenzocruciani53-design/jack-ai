"""«Accesso da lontano»: Jack scrive il PIN di Windows alla schermata di accesso (app/pc_accesso.py).
- Il servizio sul PC si collega con un codice suo, che vale solo per quel PC e solo per questo; smette di valere
  con «Scollega per sempre» e non apre altro (file, comandi, schermo).
- Il PIN lo scrive l'utente in una casella della chat: va al PC e basta. Non torna al modello, non finisce negli
  eventi della chat, negli errori o nei registri. Al massimo 3 tentativi ogni 15 minuti (qui e sul PC).
- In chat: pc_accedi chiede com'e' la schermata, mostra la casella, scrive il PIN e aspetta Jack sul PC.
- Sul PC: il servizio fa solo «com'e' la schermata» e «scrivi il PIN»; i tasti sono quelli giusti."""
import os, pathlib, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="",
                  CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", STRIPE_SECRET_KEY="", PIANI_ASSEGNATI="",
                  AMMINISTRATORI="", OPENAI_API_KEY="", XAI_API_KEY="")
import asyncio
import json
import uuid

from app import config
assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
from app import collegamento_pc as cp, pc_accesso, preferenze, users

ok = True
PIN = "Segreto-4821"


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ------------------------------------------------------------------ il codice del servizio
U, ALTRO = "accesso", "estraneo"
users.registra(U, "accesso@esempio.it", "password-123", confermata=True)
users.registra(ALTRO, "estraneo@esempio.it", "password-456", confermata=True)
PC, PC_B = uuid.uuid4().hex, uuid.uuid4().hex
cp.accogli(U, PC, "Windows 11", suo=True, versione="9")
cp.accogli(U, PC_B, "Windows 11", suo=True, versione="9")
codice = cp.codice_accesso(U, PC)
ver(pc_accesso.CODICE.fullmatch(codice) is not None, "il codice ha la forma che il servizio accetta", codice)
ver(cp.riconosci_accesso(codice, PC) == U, "vale per quel PC")
ver(cp.riconosci_accesso(codice, PC_B) is None, "non vale per un altro PC dello stesso account")
ver(cp.riconosci_accesso(codice[:-1] + ("0" if codice[-1] != "0" else "1"), PC) is None, "firma cambiata: non vale")
ver(cp.riconosci(codice, PC)[0] is None, "non vale come codice normale del PC (file, comandi, schermo)")
ver(cp.riconosci_accesso(cp.nuovo_codice(U, pc_id=PC), PC) is None, "il codice normale del PC non vale per l'accesso da lontano")
ver(cp.riconosci_accesso(codice, uuid.uuid4().hex) is None, "PC che l'account non conosce: no")
ver(cp.riconosci_accesso("jackacc.xx.yy", PC) is None and cp.riconosci_accesso("", PC) is None, "codici rotti: no")
cp.accogli(ALTRO, PC, "Windows 11", suo=True, versione="9")
ver(cp.riconosci_accesso(cp.codice_accesso(ALTRO, PC), PC) == ALTRO and cp.codice_accesso(ALTRO, PC) != codice,
    "ogni account ha il suo")

# ------------------------------------------------------------------ servizio finto collegato
class WsFinto:
    def __init__(self, risposte):
        self.ricevute = []
        self.agente = None
        self.risposte = risposte

    async def send_text(self, testo):
        dati = json.loads(testo)
        self.ricevute.append(dati)
        esito = self.risposte(dati)
        if esito is not None:
            asyncio.get_running_loop().call_soon(cp.ricevuto, self.agente, {"id": dati["id"], "esito": esito})


def risposte_pc(dati):
    if dati["azione"] == "accesso_stato":
        return {"ok": True, "stato": "accesso"}
    if dati["azione"] == "accedi":
        return {"ok": True, "entrato": dati["argomenti"]["pin"] == PIN, "stato": "libero"}
    return {"ok": False}


async def prova_entra():
    ws = WsFinto(risposte_pc)
    ws.agente = cp.registra_accesso(U, PC, ws, "1")
    voce = {v["id"]: v for v in cp.elenco(U)}[PC]
    sbagliato = await cp.entra(U, PC, "0000")

    async def jack_si_collega():
        await asyncio.sleep(0.5)
        cp.registra(U, PC, cp.nome_di(U, PC), "Windows 11", WsFinto(lambda d: None), versione="9")
    asyncio.create_task(jack_si_collega())
    giusto = await cp.entra(U, PC, PIN)
    return ws, voce, sbagliato, giusto

ws, voce, sbagliato, giusto = asyncio.run(prova_entra())
ver(voce.get("accesso") is True and voce.get("acceso") is False, "nell'elenco: alla schermata di accesso, non ancora acceso", voce)
ver(sbagliato == {"ok": True, "entrato": False, "rimasti": 2}, "PIN sbagliato: non entra, restano 2 tentativi", sbagliato)
ver(giusto.get("entrato") and giusto.get("collegato"), "PIN giusto: entra e Jack sul PC si collega", giusto)
ver(all(r["azione"] == "accedi" for r in ws.ricevute) and ws.ricevute[-1]["argomenti"] == {"pin": PIN},
    "al servizio arriva solo «accedi» col PIN")
ver(PIN not in json.dumps([sbagliato, giusto]), "il PIN non torna indietro negli esiti")
ver(cp.tentativi_rimasti(U, PC) == 3, "entrato: i tentativi ripartono da capo")
for pid in list(cp._AGENTI.get(U, {})):
    cp.togli(cp._AGENTI[U][pid])
for pid in list(cp._ACCESSI.get(U, {})):
    cp.togli_accesso(cp._ACCESSI[U][pid])


async def prova_tentativi():
    ws = WsFinto(risposte_pc)
    ws.agente = cp.registra_accesso(U, PC_B, ws, "1")
    esiti = [await cp.entra(U, PC_B, f"{i}{i}{i}{i}") for i in range(4)]
    return ws, esiti

ws, esiti = asyncio.run(prova_tentativi())
ver([e.get("rimasti") for e in esiti[:3]] == [2, 1, 0] and not esiti[3]["ok"] and "Troppi tentativi" in esiti[3]["errore"],
    "dopo 3 PIN sbagliati si aspetta 15 minuti", esiti)
ver(len(ws.ricevute) == 3, "il quarto PIN non arriva nemmeno al PC", len(ws.ricevute))
ver(cp.tentativi_rimasti(U, PC_B, adesso=__import__("time").time() + cp.FINESTRA_PIN + 1) == 3, "dopo 15 minuti si riprova")
for pid in list(cp._ACCESSI.get(U, {})):
    cp.togli_accesso(cp._ACCESSI[U][pid])

esito = asyncio.run(cp.chiedi_accesso(U, PC, "accesso_stato"))
ver(not esito["ok"] and esito.get("spento"), "servizio non collegato: lo si dice", esito)


async def prova_casella():
    eventi = []
    compito = asyncio.create_task(cp.chiedi_pin(U, PC, eventi.append, {"pc": "PC1", "stato": "accesso"}))
    await asyncio.sleep(0.05)
    d = json.loads(eventi[0])
    estraneo = cp.consegna_pin(ALTRO, d["id"], "1111")
    giusto = cp.consegna_pin(U, d["id"], PIN)
    doppio = cp.consegna_pin(U, d["id"], "2222")
    return eventi, estraneo, giusto, doppio, await compito

eventi, estraneo, consegnato, doppio, ricevuto = asyncio.run(prova_casella())
ver(not estraneo, "un altro account non puo' riempire la casella")
ver(consegnato and not doppio and ricevuto == PIN, "il PIN scritto nella casella arriva una volta sola")
ver(PIN not in json.dumps(eventi) and set(json.loads(eventi[0])) == {"id", "pc", "stato"},
    "l'evento della casella ha solo id, PC e stato: niente PIN", eventi)


async def prova_annulla():
    eventi = []
    compito = asyncio.create_task(cp.chiedi_pin(U, PC, eventi.append, {"pc": "PC1"}))
    await asyncio.sleep(0.05)
    cp.consegna_pin(U, json.loads(eventi[0])["id"], "")
    return await compito
ver(asyncio.run(prova_annulla()) is None, "«Annulla» (casella vuota): niente PIN")

# ------------------------------------------------------------------ accendere: si ferma alla schermata di accesso
cp.salva_rete(U, PC, {"schede": [{"mac": "AA-BB-CC-DD-EE-F1", "ip": "192.168.1.20", "prefisso": 24, "cavo": True}]})


async def prova_sveglia_alla_porta():
    aiuto = WsFinto(lambda d: {"ok": True, "mandati": 12})
    aiuto.agente = cp.registra(U, PC_B, cp.nome_di(U, PC_B), "Windows 11", aiuto, versione="9")
    vecchia = cp.ATTESA_DOPO_ACCESSO
    cp.ATTESA_DOPO_ACCESSO = 1

    async def si_accende():
        await asyncio.sleep(0.5)
        porta = WsFinto(risposte_pc)
        porta.agente = cp.registra_accesso(U, PC, porta, "1")
    asyncio.create_task(si_accende())
    try:
        return await cp.sveglia(U, PC, attesa=8)
    finally:
        cp.ATTESA_DOPO_ACCESSO = vecchia

esito = asyncio.run(prova_sveglia_alla_porta())
ver(esito.get("acceso") and esito.get("schermata_accesso") and "schermata di accesso" in esito["testo"],
    "acceso ma fermo alla schermata di accesso: lo si dice (poi pc_accedi)", esito)
for pid in list(cp._AGENTI.get(U, {})):
    cp.togli(cp._AGENTI[U][pid])
for pid in list(cp._ACCESSI.get(U, {})):
    cp.togli_accesso(cp._ACCESSI[U][pid])

# ------------------------------------------------------------------ «Scollega per sempre» chiude anche l'accesso
PC_C = uuid.uuid4().hex
cp.accogli(U, PC_C, "Windows 11", suo=True, versione="9")
codice_c = cp.codice_accesso(U, PC_C)


class WsChiudibile(WsFinto):
    chiuso = False

    async def close(self):
        self.chiuso = True


async def prova_per_sempre():
    ws = WsChiudibile(risposte_pc)
    ws.agente = cp.registra_accesso(U, PC_C, ws, "1")
    await cp.dimentica(U, PC_C)
    return ws

ws = asyncio.run(prova_per_sempre())
ver(ws.chiuso and PC_C not in cp._ACCESSI.get(U, {}), "scollegato per sempre: il servizio viene staccato")
ver(cp.riconosci_accesso(codice_c, PC_C) is None, "e il suo codice non vale piu'")

# ------------------------------------------------------------------ in chat: pc_accedi
from app import ai_router as ar

nomi = {t["function"]["name"]: t for t in ar.TOOLS_SISTEMA}
ver("pc_accedi" in nomi and "pc_accedi" in ar._NOMI_PC_TUTTI, "lo strumento pc_accedi c'e' con gli altri del PC")
ver("pin" not in json.dumps(nomi["pc_accedi"]["function"]["parameters"]).lower(),
    "lo strumento non ha un campo per il PIN: il modello non lo scrive mai")
pcs = [{"id": PC, "nome": "PC1", "acceso": False, "accesso": True},
       {"id": PC_B, "nome": "PC2", "acceso": True, "accesso": False}]
testo = ar._prompt_pc_utente(pcs, "manuale")
ver("schermata di accesso di Windows (per entrare: pc_accedi)" in testo, "Jack sa che PC1 e' alla schermata di accesso", testo[:400])
ver("pc_accedi" in ar._pc_scelto({"pc_utente": pcs}, "PC1"), "usare un PC alla schermata di accesso: prima pc_accedi")

eventi_chat, chiesti, entrati = [], [], []


async def chiedi_accesso_finto(utente, pc_id, azione, argomenti=None, attesa=0):
    chiesti.append(azione)
    return {"ok": True, "stato": "bloccato"}


async def chiedi_pin_finto(utente, pc_id, avvisa, dettagli):
    avvisa(json.dumps({"id": "x", **dettagli}))
    return PIN


async def entra_finto(utente, pc_id, pin):
    entrati.append(pin == PIN)
    return {"ok": True, "entrato": True, "collegato": True}

veri = (ar.collegamento_pc.chiedi_accesso, ar.collegamento_pc.chiedi_pin, ar.collegamento_pc.entra, ar._pc_dell_utente,
        ar._evento)
ar.collegamento_pc.chiedi_accesso, ar.collegamento_pc.chiedi_pin, ar.collegamento_pc.entra = \
    chiedi_accesso_finto, chiedi_pin_finto, entra_finto
ar._pc_dell_utente = lambda u: [{**pcs[0], "acceso": True}, pcs[1]]
ar._evento = lambda tipo, dato="": eventi_chat.append((tipo, dato))
try:
    stato = {"username": U, "pc_utente": pcs, "modo": "manuale", "conv_id": "c1"}
    detto = asyncio.run(ar._esegui_pc(stato, "pc_accedi", {}))
    ver(chiesti == ["accesso_stato"] and entrati == [True] and "Sono entrato" in detto,
        "«entra nel PC» senza nome: l'unico alla schermata di accesso, PIN dalla casella, poi avanti", detto)
    ver(PIN not in detto and PIN not in json.dumps(eventi_chat), "il PIN non e' nella risposta al modello ne' negli eventi")
    ver(any(t == "accesso-pc" and json.loads(d)["stato"] == "bloccato" for t, d in eventi_chat),
        "in chat compare la casella (schermo bloccato: «Sblocca»)", eventi_chat)
    ver(stato["pc_utente"][0]["acceso"], "dopo l'accesso l'elenco dei PC e' aggiornato")
    detto = asyncio.run(ar._esegui_pc({"username": U, "pc_utente": pcs, "modo": "piano"}, "pc_accedi", {"pc": "PC1"}))
    ver(entrati == [True], "in modalita' Piano non si entra", detto)
    detto = asyncio.run(ar._esegui_pc({"username": U, "pc_utente": pcs, "modo": "manuale"}, "pc_accedi", {"pc": "PC2"}))
    ver("non e' collegato" in detto and "Accesso da lontano" in detto, "PC senza accesso da lontano: si dice come accenderlo", detto)
    detto = asyncio.run(ar._esegui_pc({"username": U, "pc_utente": [pcs[1]], "modo": "manuale"}, "pc_accedi", {}))
    ver("Nessun PC" in detto, "nessun PC con l'accesso da lontano: si dice come fare", detto)
finally:
    (ar.collegamento_pc.chiedi_accesso, ar.collegamento_pc.chiedi_pin, ar.collegamento_pc.entra, ar._pc_dell_utente,
     ar._evento) = veri
ver(ar._etichetta_passo("pc_accedi", {"pc": "PC1"}) == "Entro in PC1", "in chat: «Entro in PC1»")
sorgente = (RADICE / "app" / "ai_router.py").read_text(encoding="utf-8")
ver("collegamento_pc.ha_accessi(username) and _vuole_il_pc(chiesto)" in sorgente
    and 'x["function"]["name"] == "pc_accedi"' in sorgente,
    "chat normale con un PC alla schermata di accesso: c'e' pc_accedi (e solo quello), senza letture in piu' per gli altri")
ver(not cp.ha_accessi("nessuno"), "senza accesso da lontano collegato: niente")

# ------------------------------------------------------------------ sul PC: il servizio
ver(pc_accesso.esegui("comando", {"comando": "dir"})["ok"] is False and pc_accesso.esegui("leggi", {})["ok"] is False,
    "il servizio fa solo le sue due cose: niente comandi, niente file")
ver(pc_accesso.accedi("")["ok"] is False and pc_accesso.accedi("a\nb")["ok"] is False and pc_accesso.accedi("x" * 200)["ok"] is False,
    "PIN vuoto, con a capo o lunghissimo: rifiutato")
ev = pc_accesso.eventi_testo("1a€")
ver(ev == [(0, 0x31, 4), (0, 0x31, 6), (0, 0x61, 4), (0, 0x61, 6), (0, 0x20AC, 4), (0, 0x20AC, 6)],
    "i tasti del PIN: ogni carattere giu' e su, come Unicode", ev)
ver(len(pc_accesso.eventi_testo("😀")) == 4, "i caratteri speciali (coppie) passano interi")
if os.name == "nt":
    ver(pc_accesso.stato_console() in ("libero", "bloccato", "accesso", "sconosciuto"), "com'e' la schermata: risponde")
    INPUT, _ = pc_accesso._strutture()
    import ctypes
    ver(ctypes.sizeof(INPUT) == (40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28), "la struttura dei tasti ha la misura di Windows")
    ver(pc_accesso.avvia_in_console(["cmd", "/c", "exit"], b"") == -1,
        "fuori dall'account di sistema non si scrive nella schermata di accesso")
    with tempfile.TemporaryDirectory() as cartella:
        dove = pathlib.Path(cartella)
        ver(pc_accesso.salva_codice(dove, codice, PC) is True and pc_accesso.leggi_codice(dove) == (codice, PC),
            "il codice si salva cifrato col PC e si rilegge")
        ver(codice not in (dove / pc_accesso.FILE_CONFIG).read_text(encoding="utf-8"), "nel file non si legge il codice")
        ver(pc_accesso.salva_codice(dove, codice, PC) is False, "stesso codice: niente da riscrivere")
        ver(pc_accesso.salva_codice(dove, "jackpc.x.y", PC) is False, "un codice che non e' dell'accesso: non si salva")
        (dove / pc_accesso.FILE_VOLUTO).write_text("1")
        pc_accesso.dimentica(dove)
        ver(not any(dove.iterdir()), "spegnere l'accesso da lontano toglie codice e segno")
ver(pc_accesso._indirizzo_ws("https://jack.example/") == "wss://jack.example/ws/pc", "il servizio parla col server giusto")

# ------------------------------------------------------------------ i pezzi attaccati
agente = (RADICE / "app" / "agente_pc.py").read_text(encoding="utf-8")
rotte = (RADICE / "app" / "rotte_code.py").read_text(encoding="utf-8")
finestra = (RADICE / "desktop" / "jack_windows.py").read_text(encoding="utf-8")
js = (RADICE / "static" / "jackcode.js").read_text(encoding="utf-8")
ver('"vuole_accesso"' in agente and "pc_accesso.salva_codice" in agente, "il programma del PC chiede e salva il codice")
ver('ciao.get("ruolo") == "accesso"' in rotte and "_filo_accesso" in rotte and "/api/code/accesso-pc" in rotte,
    "il server: filo del servizio e casella del PIN")
blocco = rotte[rotte.index("async def api_code_accesso_pc"):rotte.index("async def api_code_accesso_pc") + 900]
ver("print(" not in blocco and "log" not in blocco.lower().replace("non finisce nei registri", ""), "il PIN non si scrive nei registri")
ver('"--digita"' in finestra and '"--accesso"' in finestra and "Accesso da lontano" in finestra and "'SYSTEM'" in finestra,
    "Jack per Windows: servizio, pezzo che scrive e voce nel menu")
ver("$env:ProgramFiles" in finestra and "Invoke-WebRequest" in finestra, "la copia per il servizio va scaricata dritta in «Programmi»")
ver('type="password"' in js and 'autocomplete="off"' in js and 'campo.value = ""' in js, "la casella del PIN: nascosta e svuotata")
ver("app.pc_accesso" in (RADICE / ".github/workflows/build-windows.yml").read_text(encoding="utf-8"),
    "build-windows: pc_accesso dentro Jack.exe")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
