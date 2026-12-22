"""WhatsApp sul PC: le due trappole vere trovate il 19/12/2026 sul WhatsApp Web di Lorenzo.
- «Tu» in basso a sinistra e' il PROFILO (Jack ci cliccava per entrare nel gruppo dove ci si scrive da soli);
- dentro una chat aperta il testo dei messaggi non si legge con l'accessibilita' (Jack inventava la risposta).
E le righe delle chat ripetute 3 volte. Niente Windows vero: i dati sono copiati da una lettura reale (nome e parole del contatto cambiati)."""
import pathlib as _pl
import sys

RADICE = _pl.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import elementi as E  # noqa: E402

ok = True


def prova(cond, nome):
    global ok
    print(("OK  " if cond else "NO  ") + nome)
    ok = ok and bool(cond)


def el(t, n, x=300, v="", c=False):
    return {"t": t, "n": n, "x": x, "y": 0, "p": False, "v": v, "c": c}


VERO = [el("Button", "Chat", 41), el("Button", "Stato", 41), el("Button", "Tu", 41),
        el("Edit", "Cerca o avvia una nuova chat", 329),
        el("DataItem", "Verdolini 01:01 grazie mille davvero"), el("DataItem", "Verdolini 01:01 grazie mille davvero"),
        el("DataItem", "Verdolini 01:01"), el("DataItem", "amore 01:01 1:04 Chat fissata"), el("DataItem", "Chat fissata"),
        el("DataItem", "Mamma Ieri 0:08"), el("DataItem", "Mamma Ieri 0:08"), el("DataItem", "Mamma Ieri")]

testo = E.formatta({"finestra": "WhatsApp - Google Chrome", "elementi": [dict(x) for x in VERO]})
prova("pulsante: Tu [= il TUO profilo" in testo, "«Tu» e' segnato come profilo, non come chat")
prova("pulsante: Stato [= sezione dell'app" in testo, "le sezioni della barra non sono chat")
prova(testo.count("Verdolini 01:01") == 1 and testo.count("Mamma Ieri") == 1, "ogni chat compare una volta sola")
prova("Chat fissata" in testo and "riga: Chat fissata" not in testo, "«Chat fissata» da sola sparisce")
prova("Cerca o avvia una nuova chat» e clicca la sua riga" in testo, "dice come aprire una chat (con la ricerca)")
prova("Chat aperta" not in testo, "nessuna chat aperta: niente nota sulla chat")

aperta = [dict(x) for x in VERO] + [el("Button", "Informazioni di contatto Verdolini", 700),
                                    el("Edit", "Digita un messaggio per Verdolini", 700, c=True)]
testo2 = E.formatta({"finestra": "WhatsApp - Google Chrome", "elementi": aperta})
prova("Chat aperta: «Verdolini»" in testo2 and "mai a memoria" in testo2, "chat aperta: dice che i messaggi non si leggono da qui")
prova("pc_leggi_schermo" in testo2, "chat aperta: indica come leggere i messaggi di prima")

altro = E.formatta({"finestra": "Esplora file", "elementi": [el("Button", "Tu", 41), el("Edit", "Cerca", 300)]})
prova("[=" not in altro and "WhatsApp" not in altro, "fuori da WhatsApp nessuna nota")

prova(E._nome_pulito("13. pulsante: Tu [= il TUO profilo e le impostazioni, NON una chat]") == "Tu",
      "il nome con la nota si clicca lo stesso")
E._ultimi[:] = [el("Button", "Tu", 41)]
E._interroga = lambda *a, **k: {"finestra": "WhatsApp", "elementi": [el("Button", "Tu", 41)]}
prova(E.elemento(1, "Tu [= il TUO profilo e le impostazioni, NON una chat]")["n"] == "Tu", "elemento() trova il pulsante giusto")

riga = "Stato di famiglia domenica Babbo :\xa0 Foto"
E._ultimi[:] = [el("DataItem", riga, 292)]
E._interroga = lambda *a, **k: {"finestra": "WhatsApp", "elementi": [el("DataItem", riga, 292)]}
prova(E.elemento(24, "Stato di famiglia domenica Babbo :  Foto")["n"] == riga,
      "una riga con lo spazio speciale di WhatsApp si clicca anche se Jack lo ricopia come spazio normale")

import os  # noqa: E402
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="")
from app import ai_router  # noqa: E402
ricerca = ("Finestra «WhatsApp». Per cliccare usa pc_clicca_elemento con numero e nome.\n"
           "17. riga: Marco Rossi lunedì ho comprato i biglietti\n18. riga: Marco Verdi lunedì ci sei sabato?")
aperta = "Adesso, finestra «WhatsApp»:\n39. campo di testo: Digita un messaggio per Marco Rossi [cursore qui]"
stato = {"user_message": "scrivi a Marco su WhatsApp «ciao»", "messages": [{"role": "tool", "content": ricerca},
                                                                          {"role": "tool", "content": aperta}]}
dubbio = ai_router._omonimi(stato, aperta, {"a": "Marco"})
prova("Marco Rossi" in dubbio and "Marco Verdi" in dubbio, "«scrivi a Marco» con due Marco: si chiede quale")
stato["user_message"] = "scrivi a Marco Rossi «ciao»"
prova(ai_router._omonimi(stato, aperta, {"a": "Marco Rossi"}) == "", "col nome intero nessun dubbio")
stato["user_message"] = "scrivi a Marco «ciao»"
stato["messages"] = [{"role": "tool", "content": "17. riga: Marco Rossi lunedì ciao"}, {"role": "tool", "content": aperta}]
prova(ai_router._omonimi(stato, aperta, {"a": "Marco"}) == "", "un solo Marco: nessun dubbio")

barra = "Finestra «WhatsApp - Google Chrome».\n8. pulsante: Stato [= sezione dell'app, non una chat]\n13. pulsante: Tu [= il TUO profilo e le impostazioni, NON una chat]"
st = lambda u: {"user_message": u, "messages": [{"role": "tool", "content": barra}]}  # noqa: E731
prova(ai_router._sezione_per_chat(st("su WhatsApp entra in Stato di famiglia e scrivi ciao"), "Stato").startswith("NON CLICCATO"),
      "«entra in Stato di famiglia»: il clic sulla sezione Stato non parte")
prova(ai_router._sezione_per_chat(st("entra nel gruppo messaggi dove ci sono solo io"), "Tu").startswith("NON CLICCATO"),
      "«il gruppo dove ci sono solo io»: il clic su Tu (profilo) non parte")
prova(ai_router._sezione_per_chat(st("vai nella sezione Stato di whatsapp"), "Stato") == "", "chi vuole la sezione Stato ci va")
prova(ai_router._sezione_per_chat(st("cosa ha messo Mario nello stato di whatsapp?"), "Stato") == "", "«nello stato» resta la sezione")
prova(ai_router._sezione_per_chat(st("apri il mio profilo su whatsapp"), "Tu") == "", "chi vuole il profilo ci va")

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
