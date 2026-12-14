# «Manda un messaggio a...» si esegue senza un altro «Consenti»; il resto lo chiede come prima.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", JACK_SENZA_CORNICE="1")  # Niente servizi veri nelle prove
import asyncio, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router, pc


def ok(c, m):
    print("OK  " if c else "FAIL", m, flush=True)
    if not c:
        sys.exit(1)


for frase in ("inivia alla mia ragazza ciao sono jack", "manda un messaggio a mamma: arrivo", "scrivi a papà che torno tardi",
              "mandale un whatsapp", "rispondigli di sì", "puoi inviare a lui la foto su WhatsApp?"):
    ok(pc.invio_richiesto(frase), "chiede di spedire: " + frase)
for frase in ("scrivi un programma in Python", "apri whatsapp", "prepara il messaggio ma non inviarlo",
              "fammi una bozza della mail a Rossi", "cancella i file vecchi", "scrivi una poesia a tema mare"):
    ok(not pc.invio_richiesto(frase), "non chiede di spedire: " + frase)
ok(pc.e_un_invio("pc_scrivi_testo", {"testo": "ciao", "invio": True}) and pc.e_un_invio("pc_premi_tasti", {"tasti": "enter"})
   and pc.e_un_invio("pc_clicca_elemento", {"nome": "Invia"}), "Invio e il pulsante Invia sono invii")
ok(not any(pc.e_un_invio(*x) for x in (
    ("pc_premi_tasti", {"tasti": "shift+delete"}), ("pc_clicca_elemento", {"nome": "Elimina chat"}),
    ("pc_clicca_elemento", {"nome": "Paga ora"}), ("pc_esegui_comando", {"comando": "del x"}),
    ("pc_scrivi_testo", {"testo": "remove-item C:\\x", "invio": True}))), "cancellare, pagare e i comandi non lo sono")


async def prova(invii, **altro):
    fatti = []
    pc.esegui = lambda nome, a, cartelle: (fatti.append(nome) or ("fatto", "Fatto"))
    stato = {"messages": [], "username": "prova", "prefs": {}, "user_message": "x", "nomi_attivi": {"pc_scrivi_testo"},
             "pc_conferma": "rischiose", "cartelle": [], "azioni_pc": [], "passi": [], "chieste": {"invio"} if invii else set(), "gia_coperte": invii, **altro}
    pausa = await ai_router._esegui_chiamata(stato, {"id": "1", "function": {
        "name": "pc_scrivi_testo", "arguments": '{"testo": "ciao sono jack", "invio": true}'}})
    return bool(pausa), bool(fatti)


ok(asyncio.run(prova(3)) == (False, True), "richiesta chiara: invia senza chiedere")
ok(asyncio.run(prova(0)) == (True, False), "senza richiesta: chiede")
ok(asyncio.run(prova(3, letto_web=True)) == (True, False), "dopo pagine web: chiede")
ok(asyncio.run(prova(3, pc_conferma="sempre")) == (True, False), "«chiedi sempre» resta")
