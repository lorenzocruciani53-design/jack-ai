# Il messaggio WhatsApp in un passo: capire la frase, mandarlo solo alla chat giusta, senza «Consenti».
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", JACK_SENZA_CORNICE="1")  # Niente servizi veri nelle prove
import asyncio, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router, memoria, pc, whatsapp as w


def ok(c, m):
    print("OK  " if c else "FAIL", m, flush=True)
    if not c:
        sys.exit(1)


for frase, atteso in (
    ("inivia alla mia ragazza ciao sono jack", ("mia ragazza", "ciao sono jack")),
    ("manda a mamma: arrivo tra poco", ("mamma", "arrivo tra poco")),
    ("Jack, scrivi a Sara Neri che domani non ci sono", ("Sara Neri", "domani non ci sono")),
    ("puoi mandare un messaggio su whatsapp a Sara ciao come va", ("Sara", "ciao come va")),
    ("invia a mio padre sto messaggio: sono a casa", ("mio padre", "sono a casa")),
):
    ok(w.riconosci(frase) == atteso, f"capisce: {frase} -> {w.riconosci(frase)}")
for frase in ("manda una mail a Sara: ciao", "manda a mamma la foto di ieri", "scrivi un programma in Python",
              "apri whatsapp", "scrivi a Sara Neri qualcosa di carino", "cosa mando a mamma?", "scrivi a schermo che ore sono"):
    ok(w.riconosci(frase) is None, f"lascia al modello: {frase} -> {w.riconosci(frase)}")

# un WhatsApp finto: la chat che si apre dipende da cosa si cerca
def finto(in_cima):
    azioni, scritto = [], []
    cerca = {"t": "Edit", "n": "Cerca o inizia una nuova chat", "x": 200, "y": 100}
    voci = lambda: [cerca, {"t": "Edit", "n": "Scrivi un messaggio", "x": 900, "y": 750}, {"t": "Text", "n": in_cima, "x": 700, "y": 60}]
    w._apri = lambda: None
    w._vedi = lambda: ((0, 0, 1200, 800), voci())
    w._clic = lambda x, y: azioni.append("clic")
    w._tasti = lambda *t: azioni.append("+".join(t))
    w._scrivi = scritto.append
    w.time.sleep = lambda s: None
    return azioni, scritto


azioni, scritto = finto("Sara ❤️")
ok("inviato a Sara" in w.manda("Sara", "ciao") and scritto == ["Sara", "ciao"] and azioni[-1] == "enter", "chat giusta: scrive e invia")
azioni, scritto = finto("Sara Neri")
try:
    w.manda("Sara", "ciao"); ok(False, "nome diverso")
except w.Errore as e:
    ok("Non ho inviato" in str(e) and scritto == ["Sara"], "nome diverso: non scrive e non invia")


async def rapido(frase):
    return await ai_router._whatsapp_rapido(frase, "prova", {"pc_conferma": "rischiose"}, False)


spediti = []
pc.esegui = lambda nome, a, cartelle: (spediti.append((nome, a["contatto"], a["testo"])) or ("Messaggio inviato", "Inviato"))
for f in memoria.elenca_fatti("prova"):
    memoria.elimina_fatto("prova", f["id"])
r = asyncio.run(rapido("inivia alla mia ragazza ciao sono jack"))
ok("tua ragazza" in r["reply"] and not spediti, "la prima volta chiede il nome: " + r["reply"])
r = asyncio.run(rapido("Sara"))
ok(spediti == [("pc_whatsapp", "Sara", "ciao sono jack")], "col nome manda subito")
asyncio.run(rapido("manda alla mia ragazza: buonanotte"))
ok(spediti[-1] == ("pc_whatsapp", "Sara", "buonanotte"), "la seconda volta lo ricorda")
for f in memoria.elenca_fatti("prova"):
    memoria.elimina_fatto("prova", f["id"])
ok(pc.richiede_conferma("pc_whatsapp", "rischiose", {}, True), "se non l'ha chiesto l'utente, chiede il permesso")
