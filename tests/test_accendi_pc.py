"""«Jack, accendi il PC» (Wake-on-LAN, app/pc_rete.py).
- Il PC acceso dice le sue schede di rete: della scheda col cavo si tiene l'indirizzo fisico, di quelle senza cavo
  solo la rete (niente indirizzo fisico). Una scheda col cavo staccato per un po' non si dimentica.
- Per accenderlo, un altro PC acceso nella stessa casa manda il pacchetto magico; poi si aspetta che si colleghi.
- Senza cavo, senza un altro PC acceso, o con un programma vecchio: si dice chiaro perche' non si puo'.
- In chat: lo strumento pc_accendi sceglie il PC, chiede il permesso come le impostazioni e, a PC acceso, Jack
  continua il lavoro (l'elenco dei PC si aggiorna)."""
import os, pathlib, sys, time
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
from app import collegamento_pc as cp, pc_rete, pc_strumenti, preferenze, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ------------------------------------------------------------------ il pacchetto magico
ver(pc_rete.mac_pulito("AA-BB-CC-DD-EE-F0") == "aa:bb:cc:dd:ee:f0" and pc_rete.mac_pulito("aabbccddeef0") == "aa:bb:cc:dd:ee:f0",
    "indirizzo della scheda: scritto in tutti i modi, viene uguale")
ver(all(pc_rete.mac_pulito(x) is None for x in ("", None, "00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff", "01:00:5e:00:00:01",
                                               "aa:bb:cc", "zz:bb:cc:dd:ee:ff")),
    "indirizzi vuoti, broadcast, multicast o scritti male: rifiutati")
pk = pc_rete.pacchetto("aa:bb:cc:dd:ee:f0")
ver(len(pk) == 102 and pk[:6] == b"\xff" * 6 and pk[6:12] == bytes.fromhex("aabbccddeef0") and pk[96:] == pk[6:12],
    "pacchetto magico: 6 byte 0xFF e 16 volte l'indirizzo")
ver(pc_rete.broadcast("192.168.1.47", 24) == "192.168.1.255" and pc_rete.broadcast("10.0.5.9", 16) == "10.0.255.255",
    "l'indirizzo che raggiunge tutta la rete di casa")
ver(pc_rete.broadcast("8.8.8.8", 24) is None and pc_rete.broadcast("10.0.0.1", 8) is None and pc_rete.broadcast("x", 24) is None,
    "reti pubbliche, enormi o scritte male: niente (resta solo 255.255.255.255)")
ver(pc_rete.stessa_rete({"ip": "192.168.1.47", "prefisso": 24}, {"ip": "192.168.1.20", "prefisso": 24})
    and not pc_rete.stessa_rete({"ip": "192.168.1.47", "prefisso": 24}, {"ip": "192.168.2.20", "prefisso": 24})
    and not pc_rete.stessa_rete({}, {"ip": "192.168.1.1", "prefisso": 24}), "stessa casa: stessa rete")


class SocketFinto:
    mandati: list = []

    def __init__(self, *a):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def setsockopt(self, *a):
        pass

    def sendto(self, dati, dove):
        SocketFinto.mandati.append((dati, dove))


vero_socket, vero_sleep = pc_rete.socket.socket, pc_rete.time.sleep
pc_rete.socket.socket, pc_rete.time.sleep = SocketFinto, lambda s: None
try:
    esito = pc_strumenti.esegui("sveglia", {"mac": ["AA:BB:CC:DD:EE:F0", "rotto"], "reti": ["192.168.1.255", "8.8.8.8", "x"]})
finally:
    pc_rete.socket.socket, pc_rete.time.sleep = vero_socket, vero_sleep
dove = {d for _, d in SocketFinto.mandati}
ver(esito.get("ok") and esito["mandati"] == len(SocketFinto.mandati) == 3 * 2 * 2,
    "azione «sveglia» sul PC: 3 volte, a 2 indirizzi, sulle porte 9 e 7", esito, len(SocketFinto.mandati))
ver(dove == {("255.255.255.255", 9), ("255.255.255.255", 7), ("192.168.1.255", 9), ("192.168.1.255", 7)}
    and all(d == pk for d, _ in SocketFinto.mandati), "mai verso indirizzi pubblici; sempre il pacchetto giusto", dove)
ver(pc_strumenti.esegui("sveglia", {"mac": ["rotto"]}).get("ok") is False, "senza un indirizzo valido non parte niente")
ver(int(pc_strumenti.VERSIONE) >= cp.VERSIONE_SVEGLIA, "il programma sul PC dichiara la versione che sa accendere")

# ------------------------------------------------------------------ cosa il server tiene delle schede
grezzo = {"schede": [
    {"nome": "Ethernet", "mac": "AA-BB-CC-DD-EE-F0", "ip": "192.168.1.20", "prefisso": 24, "cavo": True, "sveglia": False},
    {"nome": "Wi-Fi", "mac": "7C-50-79-00-00-01", "ip": "192.168.1.47", "prefisso": 24, "cavo": False},
    {"nome": "Strana", "mac": "11-22-33-44-55-66", "ip": "8.8.8.8", "prefisso": 24, "cavo": False},
    "rotta"], "avvio_rapido": True}
pulita = pc_rete.pulisci(grezzo)
ver(pulita == {"schede": [{"cavo": True, "ip": "192.168.1.20", "prefisso": 24, "mac": "aa:bb:cc:dd:ee:f0", "sveglia": False},
                          {"cavo": False, "ip": "192.168.1.47", "prefisso": 24}], "avvio_rapido": True},
    "del cavo l'indirizzo fisico; del Wi-Fi solo la rete; indirizzi pubblici e voci rotte via", pulita)
ver("7c:50:79" not in json.dumps(pulita).lower(), "l'indirizzo fisico del Wi-Fi non lascia mai il PC")
ver(pc_rete.pulisci("x") is None and pc_rete.pulisci({"schede": "x"}) == {"schede": []}, "dati rotti: niente")

U = "fisso"
users.registra(U, "fisso@esempio.it", "password-123", confermata=True)
FISSO, PORTATILE, VECCHIO = (uuid.uuid4().hex for _ in range(3))
for pid in (FISSO, PORTATILE, VECCHIO):
    cp.accogli(U, pid, "Windows 11", suo=True, versione="9")
ver(cp.salva_rete(U, FISSO, grezzo) is True, "schede del PC fisso salvate")
ver(cp.salva_rete(U, FISSO, grezzo) is False, "le stesse schede un'altra volta: nessuna scrittura")
solo_wifi = {"schede": [{"mac": "7C-50-79-00-00-01", "ip": "192.168.1.47", "prefisso": 24, "cavo": False}]}
cp.salva_rete(U, FISSO, solo_wifi)
rete = preferenze.interni(U)["_pc_code"][FISSO]["rete"]
ver(pc_rete.con_cavo(rete) and pc_rete.con_cavo(rete)[0]["mac"] == "aa:bb:cc:dd:ee:f0",
    "cavo staccato per un po': l'indirizzo della scheda col cavo resta", rete)
cp.salva_rete(U, FISSO, grezzo)
cp.salva_rete(U, PORTATILE, {"schede": [{"mac": "7C-50-79-00-00-02", "ip": "192.168.1.48", "prefisso": 24, "cavo": False}]})
ver(cp.salva_rete(U, uuid.uuid4().hex, grezzo) is False, "un PC che l'account non conosce: niente")
voci = {v["id"]: v for v in cp.elenco(U)}
ver(voci[FISSO]["accendibile"] and not voci[PORTATILE]["accendibile"], "nell'elenco: il fisso si puo' accendere, il portatile no")


# ------------------------------------------------------------------ accendere: un altro PC manda il segnale
class WsFinto:
    def __init__(self):
        self.ricevute = []
        self.agente = None
        self.risposta = {"ok": True, "mandati": 12}

    async def send_text(self, testo):
        dati = json.loads(testo)
        self.ricevute.append(dati)
        asyncio.get_running_loop().call_soon(cp.ricevuto, self.agente, {"id": dati["id"], "esito": self.risposta})


def collega(pid, versione="9"):
    ws = WsFinto()
    ws.agente = cp.registra(U, pid, cp.nome_di(U, pid), "Windows 11", ws, versione=versione)
    return ws


async def prova_accesa():
    ws = collega(PORTATILE)
    passi = []

    async def si_accende():
        await asyncio.sleep(1.5)
        collega(FISSO)
    asyncio.create_task(si_accende())
    esito = await cp.sveglia(U, FISSO, attesa=6, avanza=passi.append)
    return ws, passi, esito

ws, passi, esito = asyncio.run(prova_accesa())
richiesta = ws.ricevute[0] if ws.ricevute else {}
ver(richiesta.get("azione") == "sveglia" and richiesta["argomenti"] == {"mac": ["aa:bb:cc:dd:ee:f0"], "reti": ["192.168.1.255"]},
    "il portatile acceso riceve l'ordine di mandare il segnale, con l'indirizzo del fisso", richiesta)
ver(esito.get("ok") and esito.get("acceso") and "si è acceso" in esito.get("testo", "") and esito["da"] == ["PC2"],
    "il fisso si accende e si collega: accensione riuscita", esito)
ver(passi and "aspetto" in passi[0], "in chat si vede a che punto e'", passi)
ver(asyncio.run(cp.sveglia(U, FISSO))["gia"] is True, "gia' acceso: lo si dice e basta")
for pid in list(cp._AGENTI.get(U, {})):
    cp.togli(cp._AGENTI[U][pid])


async def prova_spento():
    collega(PORTATILE)
    return await cp.sveglia(U, FISSO, attesa=1.2)

esito = asyncio.run(prova_spento())
ver(esito.get("ok") and esito.get("acceso") is False and "Avvio rapido" in esito["testo"] and "Magic Packet" in esito["testo"]
    and "BIOS" in esito["testo"] and "schermata di accesso" in esito["testo"],
    "segnale partito ma il PC non si collega: le cause probabili, prese dalle sue impostazioni", esito)
for pid in list(cp._AGENTI.get(U, {})):
    cp.togli(cp._AGENTI[U][pid])

esito = asyncio.run(cp.sveglia(U, FISSO, attesa=1))
ver(not esito["ok"] and "nessuno" in esito["errore"] and "stessa casa" in esito["errore"],
    "nessun altro PC acceso in casa: si dice cosa serve", esito)


async def prova_vecchio():
    collega(VECCHIO, versione="8")
    return await cp.sveglia(U, FISSO, attesa=1)

esito = asyncio.run(prova_vecchio())
ver(not esito["ok"] and "aggiorna" in esito["errore"] and "PC3" in esito["errore"],
    "solo un PC con il programma vecchio: va aggiornato", esito)
for pid in list(cp._AGENTI.get(U, {})):
    cp.togli(cp._AGENTI[U][pid])


async def prova_portatile():
    collega(FISSO)
    return await cp.sveglia(U, PORTATILE, attesa=1)

esito = asyncio.run(prova_portatile())
ver(not esito["ok"] and "cavo" in esito["errore"] and "Wi-Fi" in esito["errore"],
    "un portatile solo Wi-Fi: non si accende da lontano, e si dice perche'", esito)
for pid in list(cp._AGENTI.get(U, {})):
    cp.togli(cp._AGENTI[U][pid])

# ------------------------------------------------------------------ in chat
from app import ai_router as ar

nomi = {t["function"]["name"] for t in ar.TOOLS_SISTEMA}
ver("pc_accendi" in nomi and "pc_accendi" in ar._NOMI_PC_TUTTI, "lo strumento pc_accendi c'e' con gli altri del PC")
pcs = [{"id": FISSO, "nome": "PC1", "acceso": False, "accendibile": True},
       {"id": PORTATILE, "nome": "PC2", "acceso": True, "accendibile": False}]
testo = ar._prompt_pc_utente(pcs, "manuale")
ver("PC1" in testo and "accendere da lontano (pc_accendi)" in testo, "Jack sa quale PC spento si puo' accendere", testo[:400])
ver("pc_accendi" in ar._pc_scelto({"pc_utente": pcs}, "PC1"), "usare un PC spento che si puo' accendere: Jack lo sa")

chiamate = []


async def sveglia_finta(utente, pc_id, attesa=0, avanza=None):
    chiamate.append(pc_id)
    if avanza:
        avanza("aspetto")
    return {"ok": True, "acceso": True, "testo": "PC1 si è acceso ed è collegato."}

ar.collegamento_pc.sveglia, vera_sveglia = sveglia_finta, ar.collegamento_pc.sveglia
ar._pc_dell_utente, vero_elenco = (lambda u: [{**pcs[0], "acceso": True}, pcs[1]]), ar._pc_dell_utente
try:
    stato = {"username": U, "pc_utente": pcs, "modo": "ignora", "conv_id": "c1"}
    detto = asyncio.run(ar._esegui_pc(stato, "pc_accendi", {}))
    ver(chiamate == [FISSO] and "continua il lavoro" in detto, "«accendi il PC» senza nome: l'unico spento, poi avanti", detto)
    ver(stato["pc_utente"][0]["acceso"], "dopo l'accensione l'elenco dei PC e' aggiornato (si puo' usare subito)")
    detto = asyncio.run(ar._esegui_pc({"username": U, "pc_utente": pcs, "modo": "ignora"}, "pc_accendi", {"pc": "PC2"}))
    ver("gia' acceso" in detto, "PC gia' acceso: niente segnale", detto)
    detto = asyncio.run(ar._esegui_pc({"username": U, "pc_utente": pcs, "modo": "ignora"}, "pc_accendi", {"pc": "PC9"}))
    ver("Non trovo" in detto, "PC che non c'e': lo si dice", detto)
    detto = asyncio.run(ar._esegui_pc({"username": U, "pc_utente": pcs, "modo": "piano"}, "pc_accendi", {"pc": "PC1"}))
    ver(len(chiamate) == 1, "in modalita' Piano non si accende niente", detto)
finally:
    ar.collegamento_pc.sveglia, ar._pc_dell_utente = vera_sveglia, vero_elenco
ver(ar._etichetta_passo("pc_accendi", {"pc": "PC1"}) == "Accendo PC1", "in chat: «Accendo PC1»")

# ------------------------------------------------------------------ il PC dice le sue schede, il server le salva
agente = (RADICE / "app" / "agente_pc.py").read_text(encoding="utf-8")
rotte = (RADICE / "app" / "rotte_code.py").read_text(encoding="utf-8")
ver('"tipo": "rete"' in agente and "pc_rete.per_server" in agente and "asyncio.to_thread(pc_rete.per_server)" in agente,
    "il PC manda le sue schede appena collegato, senza fermare il collegamento")
ver('dati.get("tipo") == "rete"' in rotte and "collegamento_pc.salva_rete" in rotte, "il server le salva")
for f in (".github/workflows/build-windows.yml", ".github/workflows/build-mac.yml"):
    ver("app.pc_rete" in (RADICE / f).read_text(encoding="utf-8"), f"{f}: pc_rete dentro il programma")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
