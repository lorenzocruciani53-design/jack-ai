"""Jack dice com'e' una cosa adesso solo dopo aver guardato, e riferisce i messaggi degli altri senza perderli
(22/12/2026, dai test notturni su WhatsApp: 174 giusti su 206). Niente AI e niente PC: si provano le regole.
- citazioni.py: «ho comprato i biglietti» scritto da Mamma non e' un'azione inventata da Jack;
- whatsapp_vista.py: chi ha scritto per ultimo, quanti messaggi non letti e da chi, da quello che si vede;
- ai_router: guardare prima di dire «non ha risposto», aspettare la risposta, non mandare due volte lo stesso messaggio."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="")
import asyncio, pathlib, sys, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import ai_router as R, citazioni, collegamento_pc, elementi, whatsapp_vista as V

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else repr(extra)); ok &= bool(c)

# ---------------------------------------------------------------- le parole degli altri
for t in ("Nonna ha scritto: «ho comprato i biglietti per il concerto».", "Verdolini: «ti ho mandato il file del preventivo» (01:01)",
          'Babbo ti ha risposto: "ho prenotato il ristorante giapponese".', "Ha scritto “ho pagato la bolletta della luce”.",
          "**Messaggi del gruppo:**\n1. **Luca** (20:00): ho comprato i biglietti\n2. **Nico** (20:30): ho mandato il file a tutti",
          "Mamma ti ha scritto:\n\n> ho mandato il bonifico\n> ti chiamo domani\n\nVuoi rispondere?",
          "L'ultimo messaggio di Babbo: ho cancellato la prenotazione", "Marco Rossi (21:00): ho prenotato il ristorante per il compl"):
    chk("riferito, non fatto da Jack: " + t[:48].replace("\n", " "), R._frase_fatta(t, usate=set()) == "", R._frase_fatta(t, usate=set()))
    chk("  e la risposta resta intera", R._togli_azioni_finte({}, t) == t, R._togli_azioni_finte({}, t))
for t in ("Ho mandato «ciao, arrivo» a Marco.", "Fatto! Messaggio inviato a Mamma.", "Mamma ha scritto «va bene». Ho prenotato il ristorante.",
          "Ho scritto a Marco: arrivo tra dieci minuti.", "> Ho mandato la mail a Giulia.", "Ho comprato i biglietti che volevi."):
    chk("una bugia di Jack si vede ancora: " + t[:48], R._frase_fatta(t, usate=set()) != "")
chk("stessa lunghezza, stessi a capo", all(len(citazioni.senza_citazioni(t)) == len(t) and citazioni.senza_citazioni(t).count("\n") == t.count("\n")
    and citazioni.senza_citazioni(citazioni.senza_citazioni(t)) == citazioni.senza_citazioni(t)
    for t in ("a «b» c\n> d", "x ha scritto:\n> y\nz", "", "Mamma ha scritto: «ho comprato il pane.» Ho mandato la mail", "Nico dice: ho finito", "«tagliata a met")))
r = R._togli_azioni_finte({}, "Mamma ha scritto: «ho comprato il pane. Ti chiamo domani.» Ho mandato la mail a Giulia.")
chk("si toglie solo la bugia, il messaggio di Mamma resta", "ho comprato il pane. Ti chiamo domani." in r and "Giulia" not in r, r)
chk("«e' stato inviato» dentro il messaggio di un altro non fa partire il controllo", R._mandato_a_parole(
    {"pc_utente": [{"acceso": True}], "schermo_usato": True}, "Verdolini ti ha scritto: «ti ho mandato il preventivo»") == "")

# ---------------------------------------------------------------- cosa c'e' adesso su WhatsApp
TESTA = "Adesso, finestra «(3) WhatsApp - Google Chrome» (usa questi numeri con pc_clicca_elemento):\n16. campo di testo: Cerca o avvia una nuova chat\n"
def elenco(*righe, letti="Da leggere", aperta=""):
    r = ([f"pulsante: {letti}"] if letti else []) + [f"riga: {x}" for x in righe] + ([f"campo di testo: Digita un messaggio per {aperta}"] if aperta else [])
    return TESTA + "\n".join(f"{i}. {x}" for i, x in enumerate(r, 18))
n = V.nota(elenco("Nonna 01:32 Foto", "Verdolini 01:01 Tu :\xa0 tutto ok?", aperta="Nonna"), "e adesso cosa dice?")
chk("una foto e' una risposta", "in «Nonna» l'ultimo messaggio l'ha scritto Nonna (01:32): una foto" in n and "questa E' la risposta" in n, n)
n = V.nota(elenco("Babbo 01:30 Tu : vieni anche tu?", aperta="Babbo"), "ha risposto?")
chk("l'ultimo e' mio: nessuna risposta", "l'ha scritto l'utente (01:30): «vieni anche tu?»" in n and "nessuna risposta" in n, n)
n = V.nota(elenco("3 messaggi non letti Verdolini 01:01 domani sciopero", "1 messaggio non letto gruppo Calcetto 21:40 Nico :  il cane", "Mamma Ieri Hai mangiato?", letti="Da leggere 2"), "quanti non letti ho?")
chk("non letti: da chi e quanti in tutto", "Verdolini 3, Calcetto 1 (gruppo). In tutto 4 in 2 chat" in n, n)
n = V.nota(elenco("Verdolini 01:01 ciao", "Mamma Ieri Hai mangiato?", letti="Da leggere 2"), "ho messaggi non letti da Mamma?")
chk("«Da leggere 2» senza vederli: si clicca, non si indovina", "conta le CHAT" in n and "clicca «Da leggere 2»" in n and "«Hai mangiato?» [gia' letto: qui nessun messaggio non letto]" in n, n)
chk("nessun non letto", "nessuna chat ha messaggi non letti" in V.nota(elenco("Mamma Ieri ciao"), "non letti?"))
c = V.vista(elenco("Calcetto 21:00 Marco Rossi :  la nonna ha fatto le lasagne Chat silenziata")).chat[0]
chk("nei gruppi: chi l'ha scritto, senza le scritte di WhatsApp", (c.autore, c.testo, c.gruppo) == ("Marco Rossi", "la nonna ha fatto le lasagne", True), c)
chk("una chat normale con i due punti nel testo non e' un gruppo", V.vista(elenco("Luca 10:00 nota: compra il pane")).chat[0].autore == "")
chk("riga tagliata: lo dice", "TAGLIATO" in V.nota(elenco(("Calcetto 21:00 Marco Rossi :  " + "x" * 80)[:80], aperta="Calcetto"), ""))
chk("«messaggi» non e' la chat «Messaggi»", "«Messaggi»" not in V.nota(elenco("Messaggi Ieri Tu : prova"), "ho messaggi nuovi?")
    and "«Messaggi»" in V.nota(elenco("Messaggi Ieri Tu : prova"), "leggi nel gruppo Messaggi"))
n = V.nota(elenco("3 messaggi non letti gruppo Calcetto 21:00 Marco Rossi :  il volo atterra alle 18:40"), "nel gruppo Calcetto cosa ha scritto Nico?")
chk("nei gruppi si vede solo l'ultimo: dice dove guardare per gli altri", "anche di altre persone, apri la chat e guarda lo schermo con pc_guarda_schermo" in n, n)
chk("tre non letti, uno si vede: dice dove sono gli altri", "pc_guarda_schermo" in V.nota(elenco("3 messaggi non letti Mamma 10:00 Hai mangiato?"), "leggimi cosa mi ha scritto Mamma"))
for chiesto, riga in (("cosa mi ha scritto Mamma?", "1 messaggio non letto Mamma 10:00 Hai mangiato?"), ("scrivi nel gruppo Calcetto «ci sono»", "Calcetto 21:10 Tu : ci sono"),
                      ("ho messaggi non letti da Mamma?", "2 messaggi non letti Mamma 10:00 Hai mangiato?")):
    chk("quando l'ultimo basta non manda a guardare lo schermo: " + chiesto, "pc_guarda_schermo" not in V.nota(elenco(riga), chiesto), V.nota(elenco(riga), chiesto))
chk("«non letti da Mamma?» e sono letti: lo dice chiaro", "«Hai mangiato?» [gia' letto: qui nessun messaggio non letto]" in V.nota(elenco("Mamma Ieri Hai mangiato?"), "ho messaggi non letti da Mamma?"))
c = V.vista(elenco("Calcetto giovedì 21:10 Luca :  ci siete?", "Palestra lunedì Ieri Tu : arrivo")).chat
chk("il giorno nel nome del gruppo non e' l'ora", [(x.nome, x.ora, x.autore, x.testo, x.mio) for x in c]
    == [("Calcetto giovedì", "21:10", "Luca", "ci siete?", False), ("Palestra lunedì", "Ieri", "", "arrivo", True)], c)
c = V.vista(elenco("Mamma Ieri alle 18:30 dal dentista : ricordati")).chat[0]
chk("un'ora dentro il messaggio non cambia il nome", (c.nome, c.ora) == ("Mamma", "Ieri"), c)
n = V.nota(elenco("Marco Rossi 21:00 arrivo tra poco", "Marco Bianchi Ieri ok"), "cosa mi ha scritto marco?")
chk("«Marco» e in rubrica ce ne sono due: li dice tutti, col nome intero", all(x in n for x in ("nessuna chat si chiama solo «Marco»", "«Marco Rossi»", "«Marco Bianchi»", "di' il nome intero")), n)
n = V.nota(elenco("Mamma di Giulia 10:00 la festa e' alle 5"), "cosa mi ha risposto mamma?")
chk("«Mamma di Giulia» non passa per Mamma", "Se non sei sicuro che sia la persona giusta cerca il nome" in n and "questa E' la risposta" not in n, n)
chk("se Mamma c'e', l'altra non si nomina", "Giulia" not in V.nota(elenco("Mamma di Giulia 10:00 festa", "Mamma 09:00 ciao"), "cosa dice mamma?"))
chk("«gli ho scritto» non e' la chat «Gli amici del mare»", "amici" not in V.nota(elenco("Gli amici del mare 10:00 Luca :  andiamo?"), "cosa gli ho scritto?"))
chk("fuori da WhatsApp niente nota", V.nota("Finestra «Documento - Word».\n1. riga: Nonna 01:32 Foto", "Nonna") == "" and V.nota("", "") == "")
chk("il PC manda le righe intere (200 lettere)", "y" * 150 in elementi._riga(1, {"t": "DataItem", "n": "y" * 150, "p": False}))

# ---------------------------------------------------------------- guardare prima di rispondere
def stato(chiesto, **k):
    return {"user_message": chiesto, "pc_utente": [{"acceso": True}], "nomi_attivi": "pc_apri pc_elementi", **k}
for chiesto, detto in (("ha risposto? leggimelo", "L'ultimo messaggio nella chat con Babbo è ancora il tuo. Non ha risposto."),
                       ("vai a leggere la risposta", "Non ha ancora risposto: l'ultimo messaggio è il tuo."),
                       ("Verdolini mi ha scritto qualcosa? cosa dice?", "Non trovo nessun messaggio da Verdolini."),
                       ("ho messaggi non letti?", "Non ci sono nuovi messaggi.")):
    chk("a memoria: si va a guardare: " + chiesto, "Guarda adesso" in R._senza_guardare(stato(chiesto), detto))
for chiesto, detto in (("has Anna replied?", "No, Anna hasn't replied yet."), ("has Anna replied?", "No, Anna hasn’t replied yet."), ("Paul m’a écrit ?", "Il n’a pas répondu."), ("any new messages?", "You have no new messages."), ("what did Paul write to me on WhatsApp?", "The last message from Paul says «ok»."),
                       ("¿ha contestado Marta?", "Marta todavía no ha contestado."), ("¿tengo mensajes?", "No hay mensajes nuevos."), ("Paul a répondu ?", "Non, Paul n'a pas encore répondu."),
                       ("que m'a écrit Paul ?", "Son dernier message est «à demain»."), ("hat Anna geantwortet?", "Nein, Anna hat noch nicht geantwortet."), ("habe ich neue Nachrichten?", "Du hast keine neuen Nachrichten."),
                       ("a Ana já respondeu?", "A Ana ainda não respondeu."), ("tenho mensagens?", "Não há novas mensagens.")):
    chk("a memoria, in un'altra lingua: " + chiesto, "Guarda adesso" in R._senza_guardare(stato(chiesto), detto), detto)
for chiesto, detto in (("chi ha scritto I promessi sposi?", "Li ha scritti Alessandro Manzoni."), ("rispondi in inglese: chi ha scritto 1984?", "George Orwell wrote it."),
                       ("cosa gli rispondo a questo messaggio?", "L'ultimo messaggio è gentile: rispondi così."),
                       ("qual è l'ultimo messaggio che ti ho scritto?", "L'ultimo messaggio è questo."), ("ciao", "Non ci sono messaggi."),
                       ("scrivimi un messaggio di auguri", "Tanti auguri di buon compleanno!"), ("fix the error message in login.py", "Done: the page now says what went wrong."), ("who wrote Hamlet?", "Shakespeare wrote it."),
                       ("how should I reply to this message?", "The last message is kind: thank them."), ("write me a birthday message", "Happy birthday, have a wonderful day!"), ("qui a écrit Les Misérables ?", "Victor Hugo."),
                       ("was hast du mir geschrieben?", "Die letzte Nachricht war eine Frage."), ("escribe un mensaje de cumpleaños", "¡Feliz cumpleaños!")):
    chk("domanda normale: niente giri: " + chiesto, R._senza_guardare(stato(chiesto), detto) == "", R._senza_guardare(stato(chiesto), detto))
spento = {**stato("ha risposto?"), "pc_utente": [{"acceso": False}]}
chk("PC spento: niente da guardare", R._senza_guardare(spento, "Non ha risposto.") == "")

# ---------------------------------------------------------------- aspettare la risposta
for t, v in (("scrivi a Mamma «dove sei?» e dimmi cosa risponde", True), ("manda ciao a Luca e aspetta la risposta", True), ("manda ciao a Luca", False), ("dimmi che tempo fa", False)):
    chk(f"vuole la risposta? {t}", V.vuole_la_risposta(t) is v)
letture = []
def finto(testi):
    async def chiedi(utente, pc, azione, a=None, attesa=0):
        letture.append(azione); return {"ok": True, "testo": testi[min(len(letture) - 1, len(testi) - 1)]}
    return chiedi
MANDATO = elenco("Mamma 01:30 Tu : dove sei?", aperta="Mamma")
R.OGNI_RISPOSTA, vero = 0, collegamento_pc.chiedi
collegamento_pc.chiedi = finto([MANDATO, MANDATO, elenco("Mamma 01:31 a casa, arrivo", aperta="Mamma")])
r = asyncio.run(R._aspetta_risposta({"username": "u"}, "p", "Mamma su WhatsApp", MANDATO))
chk("la risposta arrivata si riferisce", "HA RISPOSTO" in r and "«a casa, arrivo»" in r and len(letture) == 3, r)
R.ATTESA_RISPOSTA, letture[:] = 0.05, []
collegamento_pc.chiedi = finto([MANDATO])
chk("se non arriva lo dice, senza promettere", "non ha ancora risposto" in asyncio.run(R._aspetta_risposta({"username": "u"}, "p", "Mamma", MANDATO)))
letture[:] = []; R.ATTESA_RISPOSTA = 45
collegamento_pc.chiedi = finto(["Finestra «Documento - Word».\n1. pulsante: Salva"])
chk("finestra cambiata: smette e non inventa", "Non vedo piu' la chat" in asyncio.run(R._aspetta_risposta({"username": "u"}, "p", "Mamma", MANDATO)) and len(letture) == 3)
collegamento_pc.chiedi = vero

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
