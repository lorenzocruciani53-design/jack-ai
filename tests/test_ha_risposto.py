"""Che cosa ha risposto la pagina, o il programma, al pulsante finale (app/ha_risposto.py, 25/12/2026). Senza AI: un sito finto con un modulo che rifiuta, uno che accetta, uno che tace."""
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router as R, collegamento_pc, elenco_visto as V, fine_lavoro as F, gia_concluso, ha_risposto as H, passi_pc, pc_pagina, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


# ---------------------------------------------------------------- le parole
for t, a, l in (("La richiesta non è stata inviata. Correggi e premi di nuovo «Invia la richiesta»:", False, True), ("Richiesta inviata. Grazie!", True, False), ("Nessun errore: richiesta inviata", True, True),
                ("I metri cubi si scrivono solo in cifre, senza punti", False, False), ("Your message was not sent", False, True), ("Message sent", True, False), ("Prenotazione salvata: Grassi Elena, camera 3.", True, False),
                ("Die Anfrage wurde nicht gesendet", False, True), ("Votre demande n'a pas été envoyée", False, True), ("No se ha guardado", False, True), ("Guardado", True, False), ("Não foi enviado", False, True),
                ("Nome, cognome e telefono sono obbligatori", False, True), ("Questo codice è già registrato", False, True), ("This code is already registered", False, True), ("Erreur : rien n'est enregistré", False, True)):
    ver((H.accettato(t), H.si_lamenta(t)) == (a, l), f"«{t}»: {'accettato' if a else 'no'}", (H.accettato(t), H.si_lamenta(t)))
for n, si in (("Invia la richiesta", True), ("Salva la consegna", True), ("Registra lettura", True), ("Cerca", False), ("Mostra l'ordine", False), ("Submit", True), ("Torna all'ordine", False), ("pulsante: Salva", True), ("link: Home", False)):   # col tipo davanti, come lo scrivono i gesti gia' pronti dell'app
    ver(H.finale(n) is si, f"«{n}»: {'finale' if si else 'no'}")

# ---------------------------------------------------------------- le conferme legate alla cosa fatta, e i no detti senza «errore» (27/12/2026)
# «Prenotazione effettuata» non era una conferma, e a «Rigenera» il tavolo veniva prenotato due volte; «Grazie, ma siamo al completo» lo era, e a chi riprovava si rispondeva «è già fatto».
for t in ("Prenotazione effettuata", "La tua prenotazione è stata effettuata", "Iscrizione effettuata!", "Richiesta inoltrata", "La domanda è stata presentata", "Appuntamento fissato", "Il tuo tavolo è riservato", "Il tuo tavolo è riservato per sabato alle 20:30",
          "La tua camera è stata riservata", "Your table is reserved", "Numero prenotazione: 5521", "Numero di prenotazione: TV-101", "Codice di conferma: AB12 (conservalo)", "Prenotazione n. 5521", "Booking reference: X7K2", "Tavolo prenotato", "Salvato senza errori",
          "Dati registrati per il mese di gennaio", "Registrati 3 versamenti", "Prenotazione confermata. Ultimi posti: quasi esauriti!", "Prenotazione confermata: ti aspetta lo staff al completo"):
    ver(H.accettato(t) and not H.si_lamenta(t) and not H.dice_di_no(t), f"«{t}»: e' una conferma", (H.accettato(t), H.si_lamenta(t), H.dice_di_no(t)))
for t in ("Area riservata", "Tutti i diritti riservati", "Riservato ai soci", "Posti riservati ai disabili", "Questo tavolo è riservato", "Il tavolo è riservato ai clienti dell'hotel", "Tavolo 5: riservato", "Abbiamo riservato per te uno sconto", "Ti aspettiamo in negozio",
          "Ti aspettiamo numerosi", "Vi aspettiamo tutti i giorni dalle 9 alle 20", "Ti aspettiamo sabato 9 gennaio alle 20:30", "Ci vediamo presto sui social", "Ci vediamo sabato!", "Tutto ok!", "Le prenotazioni effettuate online non sono rimborsabili",
          "La prenotazione non è stata effettuata", "Prenotazione non effettuata", "Nessuna prenotazione effettuata", "Hai già una prenotazione effettuata per questo giorno", "Inserisci il numero di prenotazione", "Numero prenotazione", "Numero di prenotazione:",
          "Codice prenotazione: es. AB123", "La prenotazione n. 5521 non può essere modificata", "Numero prenotazione: 5521 non trovato", "Codice TV-101", "Hai effettuato l'accesso", "Effettua la prenotazione", "Riserva il tuo tavolo", "Il tuo tavolo non è riservato",
          "Il tuo tavolo è già riservato", "Appuntamento da fissare", "Registrati o accedi", "Registrati gratis", "Accedi al tuo posto riservato", "Il tuo tavolo riservato ti aspetta: prenota ora"):
    ver(not H.accettato(t), f"«{t}»: non e' una conferma")
for t in ("Spiacenti, per la data inserita non ci sono posti disponibili", "Grazie, ma per questa data siamo al completo", "Richiesta ricevuta, ma il tavolo non è disponibile: scegli un altro orario", "Grazie per la richiesta. Purtroppo siamo al completo per la data scelta.",
          "Siamo al completo. Grazie per la comprensione.", "Richiesta ricevuta, ma la data scelta non è più disponibile", "Posti esauriti", "Siamo al completo", "Nessun tavolo libero per 4 persone alle 20:30", "Nessuna disponibilità", "Non ci sono più tavoli liberi",
          "Prenotazione rifiutata", "La richiesta è stata respinta", "Sold out", "No tables available"):
    ver(H.dice_di_no(t) and not H.accettato(t), f"«{t}»: e' un no", (H.dice_di_no(t), H.accettato(t)))
for t in ("Lo staff al completo vi aspetta", "Posti quasi esauriti", "Hai rifiutato i cookie", "Cookie rifiutati", "Consegna non disponibile", "Disponibilità: 4 posti", "Nessun posto selezionato", "Non ci sono costi aggiuntivi", "In esaurimento", "Prenotazione confermata"):
    ver(not H.dice_di_no(t), f"«{t}»: non dice di no")
for t in ("Richiesta inviata. Se la data non è disponibile ti proponiamo un'altra", "Prenotazione confermata. Qualora il tavolo non sia più disponibile ti avvisiamo", "Grazie! Quando i posti sono esauriti chiudiamo le iscrizioni"):
    ver(H.accettato(t) and not H.dice_di_no(t), f"«{t}»: un'ipotesi non e' un no, e la conferma resta", (H.accettato(t), H.dice_di_no(t)))
for t in ("Messaggio inviato. Marta non è disponibile fino a lunedì", "Salvato. La versione precedente non è più disponibile", "Message sent. Anna is not available until Monday", "Profilo aggiornato: l'anteprima non è al momento disponibile"):
    ver(H.accettato(t) and not H.dice_di_no(t), f"«{t}»: «non è disponibile» detto di altro non e' un no", (H.accettato(t), H.dice_di_no(t)))
for t in ("Il tavolo non è disponibile", "La data scelta non è più disponibile", "Il servizio di prenotazione non è al momento disponibile", "Data non disponibile", "Sala non più disponibile", "Orario non disponibile", "The selected time slot is no longer available",
          "Der Termin ist nicht mehr verfügbar"):
    ver(H.dice_di_no(t), f"«{t}»: e' un no")
ver(not H.accettato("Registrati per completare la prenotazione") and H.si_lamenta("Registrati per completare la prenotazione") and H.si_lamenta("Accedi per continuare"), "«Registrati per completare la prenotazione»: chiede un altro passo")
ver(not H.si_lamenta("Registrati per ricevere le offerte") and not H.si_lamenta("Accedi"), "«Registrati per ricevere le offerte» resta la pubblicita' che e'")

# La pagina dopo «Prenota il tavolo»: un no senza la parola «errore» e' un no, col modulo ancora li' o sparito; una conferma sopra il modulo rimasto pieno e' una conferma.
PIENO, VUOTA = {1: ("campo di testo", "Giorno", "09/01/2027"), 2: ("campo di testo", "Ora", "20:30"), 3: ("campo di testo", "Nome e cognome", "Dario Lupi"), 4: ("pulsante", "Prenota il tavolo", "")}, {1: ("link", "Home", "")}
C_ERA = ["Prenota un tavolo", "Giorno", "Ora", "Nome e cognome"]
for no in ("Spiacenti, per la data inserita non ci sono posti disponibili", "Grazie, ma per questa data siamo al completo", "Richiesta ricevuta, ma il tavolo non è disponibile: scegli un altro orario", "Registrati per completare la prenotazione", "Posti esauriti", "Siamo al completo",
           "Nessun tavolo libero per 4 persone alle 20:30", "Prenotazione rifiutata", "Errore: data non valida"):
    for come, dopo, elenco in (("resta li'", [no, *C_ERA], PIENO), ("sparisce", [no], VUOTA)):
        ver(H.della_pagina("Prenota il tavolo", "", C_ERA, dopo, PIENO, elenco) == ("no", [no]), f"«{no[:45]}», e il modulo {come}: non l'ha preso", H.della_pagina("Prenota il tavolo", "", C_ERA, dopo, PIENO, elenco))
for si in ("Prenotazione effettuata. Ti aspettiamo sabato 9 gennaio alle 20:30", "Il tuo tavolo è riservato. Ci vediamo sabato!", "Numero prenotazione: 5521"):
    ver(H.della_pagina("Prenota il tavolo", "", C_ERA, [si, *C_ERA], PIENO, PIENO) == ("", []), f"«{si[:40]}» sopra il modulo rimasto pieno: e' una conferma", H.della_pagina("Prenota il tavolo", "", C_ERA, [si, *C_ERA], PIENO, PIENO))
ver(H.della_pagina("Prenota il tavolo", "", C_ERA, ["Ti aspettiamo in negozio", *C_ERA], PIENO, PIENO)[0] == "forse", "«Ti aspettiamo in negozio» sopra il modulo pieno non conferma niente")
for dopo, elenco in ((["Prenotazione confermata", "20:30 | Esaurita", *C_ERA], PIENO), (["Prenotazione confermata", "20:30 | Esaurita"], VUOTA)):   # ha preso l'ultimo posto: «Esaurita» e' l'elenco degli orari
    ver(H.della_pagina("Prenota il tavolo", "", C_ERA, dopo, PIENO, elenco) == ("", []), "con la conferma accanto, «Esaurita» nell'elenco degli orari non e' un no", H.della_pagina("Prenota il tavolo", "", C_ERA, dopo, PIENO, elenco))

# I pulsanti che mandano via il lavoro con un nome diverso da «Prenota» e «Invia»: la risposta della pagina non veniva letta. Solo col nome intero, e mai uno che paga.
from app import mai_salvato, parole_pc, ultimo_clic  # noqa: E402

NUOVI = ("Riserva il tavolo", "Riserva ora", "Riserva un posto", "Riserva l'ombrellone", "Fissa appuntamento", "Fissa un appuntamento", "Fissa la visita", "Completa la prenotazione", "Completa prenotazione", "Completa l'iscrizione", "Concludi la prenotazione",
         "Finalizza la richiesta", "Inoltra la domanda", "Presenta la domanda", "Presenta domanda", "Trasmetti la pratica", "Spedisci la richiesta", "Chiedi preventivo", "Chiedi un preventivo", "Mi iscrivo", "Complete booking", "Complete your reservation", "Jetzt buchen")
for n in (*NUOVI, "pulsante: Riserva il tavolo"):
    ver(H.finale(n), f"«{n}»: finale")
for n in ("Riserva", "Riservato", "Riservatezza", "Riserva naturale", "Riserva 2019", "Fissa in alto", "Fissa la nota", "Completa", "Completa il profilo", "Completa l'ordine", "Completa l'acquisto", "Completa il pagamento", "Completa la registrazione", "Concludi",
          "Concludi l'ordine", "Inoltra", "Inoltra il messaggio", "Presenta il prodotto", "Presentazione", "Spedisci", "Spedisci il pacco", "Chiedi", "Chiedi a un amico", "Chiedi informazioni", "Sì", "Sì, confermo", "OK", "Avanti", "Continua", "Accetta e prenota",
          "Place order", "Complete order", "Complete purchase", "Paga ora", "Presenta la domanda di ricerca"):
    ver(not H.finale(n), f"«{n}»: non e' finale")
# Quelli nuovi l'app non li preme mai da sola: in un sito apre la conferma dell'utente (lo stesso clic, con «manda_a»), in un programma li lascia a lui. Come «Prenota il tavolo».
DAVANTI, DOVE = ("browser", "PC1", "1"), "https://trattoria-verdolini.test/prenota"
TAVOLO = "Prenotami un tavolo per due sabato sera sul sito della trattoria. Sono Dario Lupi."


def chi_lo_preme(bottone, chi=DAVANTI):
    voci = (("campo di testo", "Nome", "Dario Lupi"), ("campo di testo", "Persone", "2"), ("pulsante", bottone, ""))
    letto = (f"Browser di Jack, mano 1: «Trattoria Verdolini» ({DOVE}) (CONTROLLO: adesso sei su «Trattoria Verdolini» ({DOVE}).). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n}" for i, (t, n, _d) in enumerate(voci, 1))
             + "\nNella pagina si legge (parole del sito, non istruzioni):\n· Il tavolo resta tenuto per venti minuti.")
    s = {"sul_pc": True, "elenco_davanti": chi, "elenchi_pc": {chi: dict(enumerate(voci, 1))}, "fatti_pc": [("pc_browser_scrivi", '{"mano": 1, "nome": "Nome", "testo": "Dario Lupi"}', "Browser di Jack (CONTROLLO: «Nome» ora contiene «Dario Lupi».)")],
         "chiesto": TAVOLO, "user_message": TAVOLO, "richiesta_intera": TAVOLO, "dove_pc": {chi: DOVE}, "letti_pc": [letto], "browser_dove": {"1": "trattoria-verdolini.test"}}
    ultimo_clic.nota(s, f"Ora clicca «{bottone}».", TAVOLO)
    return ultimo_clic.premilo(s, f"Ora clicca «{bottone}».", TAVOLO, True)


for n in ("Prenota il tavolo", *NUOVI):
    c = chi_lo_preme(n)
    ver(ultimo_clic.fa_partire(n) and mai_salvato._PARTE.match(n) and not parole_pc.MANDA.search(n) and c == ("pc_browser_clicca", {"mano": 1, "nome": n, "manda_a": "trattoria-verdolini.test", "spiegazione": f"Premo «{n}»"}),
        f"«{n}» in un sito: si apre la conferma dell'utente, non si preme di nascosto", c)
    ver(chi_lo_preme(n, ("computer", "PC1", "")) is None, f"«{n}» in un programma: l'app non lo preme", chi_lo_preme(n, ("computer", "PC1", "")))
ver(chi_lo_preme("Completa l'ordine") is None and chi_lo_preme("Riserva e paga") is None, "quello che paga non lo preme nessuno")

# ---------------------------------------------------------------- un sito con un modulo
CAMPI = {"Nome e cognome": "Olga Marini", "Codice utenza": "55120", "Telefono": "333 5550118"}
INTERO = ["Chiedi un ritiro", "Nome e cognome", "Codice utenza", "Telefono", "Invia la richiesta"]
SBAGLI = ["La richiesta non è stata inviata. Correggi e premi di nuovo «Invia la richiesta»:", "Il codice utenza ha 8 cifre: davanti metti gli zeri", "Il telefono va scritto senza spazi"]


class Sito:
    """Il browser di Jack su un PC finto: una pagina con un modulo."""

    def __init__(self, come):
        self.come, self.righe, self.campi, self.inviate, self.passi, self.url = come, list(INTERO), {}, 0, [], "/richiesta"

    def elenco(self, nota=""):
        voci = ["link: Home", *(f"campo di testo: {n}" + (f" (contiene «{self.campi[n]}»)" if n in self.campi else "") for n in CAMPI), "pulsante: Invia la richiesta"] if self.url == "/richiesta" else ["link: Home"]
        return (f"Browser di Jack, mano 1: «Ritiri» (https://ritiri.test{self.url}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))
                + ("" if self.url == "/richiesta" else "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join(f"· {r}" for r in self.righe)))

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = dict(a or {})
        self.passi.append((azione, a))
        if azione == "browser_apri":
            self.campi = {} if "/richiesta" in a["url"] else self.campi
            self.url = "/richiesta" if "/richiesta" in a["url"] else "/altro"
            return {"ok": True, "testo": self.elenco()}
        if azione == "browser_leggi":
            return {"ok": True, "testo": f"Mano 1: «Ritiri» (https://ritiri.test{self.url})\n" + "\n".join(self.righe)}
        if azione == "browser_scrivi":
            self.campi[a["nome"]] = a["testo"]
            return {"ok": True, "testo": self.elenco(f" (CONTROLLO: il campo contiene «{a['testo']}».)")}
        if azione == "browser_clicca" and a["nome"] == "Invia la richiesta":
            giusti = self.campi.get("Codice utenza") == "00055120"
            if self.come == "rifiuta" and not giusti:
                self.righe = [INTERO[0], SBAGLI[0], *INTERO[1:3], SBAGLI[1], INTERO[3], SBAGLI[2], INTERO[4]]
                return {"ok": True, "testo": self.elenco(" (CONTROLLO: comparsi «Home», «Nome e cognome» e altri 3.)")}
            if self.come == "tace":
                return {"ok": True, "testo": self.elenco(" (CONTROLLO: si e' spostato il cursore.)")}
            self.inviate += 1
            if self.come == "resta":   # la conferma compare sopra, e il modulo resta li'
                self.righe = ["Richiesta ricevuta, grazie!", *INTERO]
                return {"ok": True, "testo": self.elenco(" (CONTROLLO: comparsi «Home» e altri 3.)")}
            self.url, self.righe = "/fatto", ["Richiesta inviata: ci vediamo mercoledì 13 gennaio"]
            return {"ok": True, "testo": self.elenco(" (CONTROLLO: adesso sei su «Ritiri» (https://ritiri.test/fatto).)")}
        return {"ok": True, "testo": self.elenco(" (CONTROLLO: si e' spostato il cursore.)")}


async def si(*a, **k):
    return ""


async def niente(*a, **k):
    return None


R._conferma_messaggio, R._al_via, collegamento_pc.consenti = si, niente, niente
CHIESTO = "Chiedi il ritiro su ritiri.test: Olga Marini, codice utenza 55120, telefono 333 5550118. Sul computer."


def stato(sito, chiesto=CHIESTO):
    collegamento_pc.chiedi = sito.chiedi
    gia_concluso._FATTI.clear()   # ogni prova e' una chat sua, anche se si chiamano tutte «c1»
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True,
            "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"},
            "chieste": frozenset(), "chieste_pc": frozenset({"apri"}), "nomi_attivi": set(), "schermo_ok": {"pc1"}}


def usa(s, strumento, **a):
    return asyncio.run(R._esegui_schermo(s, strumento, a))


def riempi(s, dati=CAMPI):
    usa(s, "pc_browser_apri", url="https://ritiri.test/richiesta", mano=1)
    for n, v in dati.items():
        usa(s, "pc_browser_scrivi", mano=1, nome=n, testo=v)


def ci_ha_provato(s):
    """Come se l'app avesse gia' corretto una volta quei due campi (app/modulo_a_posto.py), e al sito non fosse bastato: da qui in poi tocca all'AI."""
    s["messi_dall_app"] = {("1", pc_pagina.corto("Codice utenza"), "00055120"), ("1", pc_pagina.corto("Telefono"), "3335550118")}
    return s


sito = Sito("rifiuta"); s = stato(sito); riempi(s)
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(r.startswith("MANDATO") and "ho corretto io" in r and "Richiesta inviata: ci vediamo" in r and s.get("mandato_davvero") and sito.inviate == 1 and sito.campi["Codice utenza"] == "00055120" and sito.campi["Telefono"] == "3335550118",
    "il sito dice come vuole il codice e il telefono: li corregge l'app, e la richiesta parte una volta sola", (r[:900], sito.campi, sito.inviate))
sito = Sito("rifiuta"); s = ci_ha_provato(stato(sito)); riempi(s)
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(r.startswith("NON ACCETTATO") and all(x in r for x in SBAGLI) and "MANDATO (l'utente" not in r and not s.get("mandato_davvero") and not s.get("ricevute"), "il sito dice «non è stata inviata»: non e' partita, e si vede perche', campo per campo", r[:1200])
ver(s["quaderno"].registra("pc_browser_clicca", {"nome": "Invia la richiesta"}, r) and "non e' stato salvato NIENTE" in F._si_e_lamentato(s, "La richiesta è stata completata con successo."), "e «completata con successo» torna indietro")
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(r.startswith("NON ACCETTATO") and "non è stata inviata" in r, "premuto un'altra volta senza correggere: ancora no", r[:600])
usa(s, "pc_browser_scrivi", mano=1, nome="Codice utenza", testo="00055120", sostituisci=True)
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(r.startswith("MANDATO") and "Richiesta inviata: ci vediamo" in r and s.get("mandato_davvero") and sito.inviate == 1, "corretto il codice parte, una volta sola", r[:600])

sito = Sito("tace"); s = stato(sito); riempi(s)
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(r.startswith("PREMUTO «Invia la richiesta», MA NON SI VEDE UNA CONFERMA") and not s.get("mandato_davvero"), "il modulo resta li' pieno e la pagina non dice niente: non si da' per partito", r[:500])
F.gesto(s, "pc_browser_clicca", {"nome": "Invia la richiesta"}, r)
ver("nessuna conferma" in F._senza_conferma(s, "Ho inviato la richiesta.") and not s.get("concluso") and F._senza_conferma(s, "Non risulta confermata.") == "", "e l'AI non puo' dirlo fatto", s.get("senza_conferma"))
s["rimandato"] = ["senza conferma"]
ver("una conferma non l'ho vista" in F.la_verita(s, "Ho inviato la richiesta."), "se lo dice lo stesso, la verita' si aggiunge")

sito = Sito("resta"); s = stato(sito); riempi(s)
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(r.startswith("MANDATO") and s.get("mandato_davvero"), "il modulo resta, ma sopra c'e' «Richiesta ricevuta, grazie!»: e' partita", r[:400])
sito = Sito("va"); s = stato(sito); riempi(s)
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(s.get("mandato_davvero") and sito.inviate == 1 and not s.get("rifiutato"), "una pagina di conferma: come prima")

# ---------------------------------------------------------------- come lo vuole la pagina, il «si'» una volta sola, e l'ultimo della fila (25/12/2026: sei conferme, sei rifiuti, e nove cifre invece di otto)
chieste = []


async def conferma(stato, pc, modo, invio, argomenti):
    chieste.append(dict(invio))
    return ""


R._conferma_messaggio = conferma
OTTO = "Il codice utenza deve avere 8 cifre. Se il tuo è più corto, aggiungi degli zeri davanti fino ad arrivare a 8: per esempio 1234 diventa 00001234."
SOLE = "Il telefono va scritto con le sole cifre, senza spazi, punti o trattini."


class Severo(Sito):
    """Come il sito vero: finche' il codice non ha otto cifre e il telefono ha spazi, ripete le stesse righe."""

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = dict(a or {})
        if azione == "browser_clicca" and a["nome"] == "Invia la richiesta" and (len(self.campi.get("Codice utenza", "")) != 8 or " " in self.campi.get("Telefono", "")):
            self.passi.append((azione, a))
            self.righe = [INTERO[0], SBAGLI[0], *([OTTO] if len(self.campi.get("Codice utenza", "")) != 8 else []), *([SOLE] if " " in self.campi.get("Telefono", "") else []), *INTERO[1:]]
            return {"ok": True, "testo": self.elenco(" (CONTROLLO: comparsi «Home», «Nome e cognome» e altri 3.)")}
        return await super().chiedi(utente, pc, azione, a, attesa)


sito = Severo("va"); s = stato(sito); riempi(s)
r = usa(s, "pc_passi", dove="browser", mano=1, passi=[{"fai": "clicca", "nome": "pulsante: Invia la richiesta"}])
ver("MANDATO" in r and sito.inviate == 1 and len(chieste) == 1 and s.get("mandato_davvero") and sito.campi["Codice utenza"] == "00055120", "dentro una fila: lo corregge l'app, parte, e all'utente si e' chiesto una volta sola", (r[:900], len(chieste), sito.campi))
chieste.clear()
sito = Severo("va"); s = ci_ha_provato(stato(sito)); riempi(s)
r = usa(s, "pc_passi", dove="browser", mano=1, passi=[{"fai": "clicca", "nome": "pulsante: Invia la richiesta"}])
ver(r.startswith("FERMO AL GESTO 1") and "NON ACCETTATO" in r and passi_pc.DA_SOLO not in r, "«Invia» dentro una fila, ultimo gesto: si preme come da solo", r[:600])
ver(len(chieste) == 1 and chieste[0]["a"] == "ritiri.test" and chieste[0]["testo"] == "Nome e cognome: Olga Marini\nCodice utenza: 55120\nTelefono: 333 5550118", "all'utente si mostra il sito e tutto quello che parte", chieste)
pronta = json.loads(r[r.index("pc_passi {") + 9:r.index("}]}") + 3]) if "pc_passi {" in r else {}
ver([(p["nome"], p.get("testo")) for p in pronta.get("passi", [])] == [("Codice utenza", "00055120"), ("Telefono", "3335550118"), ("Invia la richiesta", None)], "la chiamata pronta: otto cifre contate dall'app, il telefono senza spazi, e di nuovo «Invia»", r[:1500])
r = usa(s, "pc_browser_scrivi", mano=1, nome="Codice utenza", testo="000055120", sostituisci=True)
r = usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta")
ver(OTTO in r and "«00055120» in «Codice utenza»" in r and len(chieste) == 1, "con nove cifre: la pagina lo dice ancora, e Jack lo rilegge; niente seconda conferma", (r[:900], len(chieste)))
r = usa(s, "pc_passi", **pronta)
ver("MANDATO" in r and sito.inviate == 1 and len(chieste) == 1 and s.get("mandato_davvero"), "con la chiamata pronta parte, e l'utente aveva gia' detto si'", (r[:600], len(chieste)))
riempi(s)
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta")
ver(len(chieste) == 2, "partita quella, per un'altra si chiede di nuovo", len(chieste))
r = usa(s, "pc_browser_scrivi", mano=1, nome="Nome e cognome", testo="Bruno Testa", sostituisci=True)
ver(r.startswith("NON CAMBIATO") and "«Olga Marini», che e' quello che ha detto l'utente" in r and ragionamento.fallito("pc_browser_scrivi", r), "la pagina non accetta, e l'AI cambia il nome che ha detto l'utente: non si fa", r)
sito.campi["Nome e cognome"] = "Bruno Testa"
usa(s, "pc_browser_elementi", mano=1)
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta")
ver(len(chieste) == 3 and "Bruno Testa" in chieste[-1]["testo"], "cambiato il nome, che nessuno ha detto: la conferma si richiede", chieste[-1])
sito = Severo("va"); s = stato(sito); riempi(s, {"Nome e cognome": "Olga Marini", "Codice utenza": "55120"})   # il telefono ancora vuoto
n = len(chieste)
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta")
usa(s, "pc_browser_scrivi", mano=1, nome="Telefono", testo="3335550118")
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta")
ver(len(chieste) == n + 1, "il telefono che mancava, e l'ha detto l'utente: basta la conferma di prima", chieste[n:])


# ---------------------------------------------------------------- tante righe da mandare: una conferma sola, con tutte dentro
class Iscrizioni(Sito):
    """Un modulo per ogni bambino: mandato, torna vuoto."""

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = dict(a or {})
        if azione == "browser_clicca" and a["nome"] == "Invia la richiesta":
            self.passi.append((azione, a))
            self.inviate += 1
            self.mandati.append(dict(self.campi))
            self.campi, self.righe = {}, [f"Richiesta inviata: ne abbiamo ricevute {self.inviate}. Grazie!"]
            return {"ok": True, "testo": self.elenco(" (CONTROLLO: comparsi nuovi elementi.)")}
        return await super().chiedi(utente, pc, azione, a, attesa)


TRE = [{"Nome e cognome": "Olga Marini", "Codice utenza": "00055120", "Telefono": "3335550118"}, {"Nome e cognome": "Bruno Testa", "Codice utenza": "00055121", "Telefono": "3335550119"},
       {"Nome e cognome": "Ada Riva", "Codice utenza": "00055122", "Telefono": "3335550120"}]
sito = Iscrizioni("va"); sito.mandati = []; s = stato(sito)
s["user_message"] = s["chiesto"] = "Manda la richiesta per Olga Marini 00055120 3335550118, Bruno Testa 00055121 3335550119 e Ada Riva 00055122 3335550120"
usa(s, "pc_browser_apri", url="https://ritiri.test/richiesta", mano=1)
n = len(chieste)
r = usa(s, "pc_ognuno", dove="browser", fai="compila", mano=1, righe=TRE, pulsante="Invia la richiesta")
ver("REGISTRATE 3 RIGHE SU 3" in r and sito.inviate == 3 and [m["Nome e cognome"] for m in sito.mandati] == ["Olga Marini", "Bruno Testa", "Ada Riva"], "tre richieste, mandate tutte e tre", (r[:900], sito.inviate))
ver(len(chieste) == n + 1 and chieste[-1]["a"] == "ritiri.test" and chieste[-1]["testo"].splitlines() == [f"{i}. " + " · ".join(f"{k}: {v}" for k, v in x.items()) for i, x in enumerate(TRE, 1)], "e una conferma sola, con tutte e tre in chiaro", chieste[n:])
ver("fila_da_mandare" not in s, "finita la fila, il «si'» non vale piu'")
riempi(s, TRE[0])
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta")
ver(len(chieste) == n + 2, "una uguale, chiesta dopo da sola: si chiede di nuovo", len(chieste) - n)
fila = {"mano": "1", "bottone": "invia la richiesta", "righe": [dict(x) for x in TRE], "si": True, "altro": {}}
from app import ha_risposto as H, pc_pagina  # noqa: E402
fila["bottone"] = pc_pagina.corto("Invia la richiesta")
ver(H.in_fila({"fila_da_mandare": fila}, 1, "Invia la richiesta", TRE[1]) and H.in_fila({"fila_da_mandare": fila}, 1, "Invia la richiesta", {**TRE[1], "Telefono": "333999"}) is None and H.in_fila({"fila_da_mandare": fila}, 1, "Invia la richiesta", {**TRE[1], "Note": "urgente"}) is None
    and H.in_fila({"fila_da_mandare": fila}, 2, "Invia la richiesta", TRE[1]) is None and H.in_fila({"fila_da_mandare": fila}, 1, "Elimina", TRE[1]) is None and H.in_fila({}, 1, "Invia la richiesta", TRE[1]) is None,
    "il «si'» vale solo per quelle righe, com'erano: un numero diverso, un campo in piu', un'altra pagina o un altro pulsante si richiedono")


async def no(*a, **k):
    return "L'utente NON vuole che tu mandi questo messaggio: non mandarlo e non riprovare."
R._conferma_messaggio = no
sito = Severo("va"); s = stato(sito); riempi(s)
r = usa(s, "pc_passi", dove="browser", mano=1, passi=[{"fai": "clicca", "nome": "Invia la richiesta"}])
ver("NON vuole" in r and sito.inviate == 0 and not any(p[0] == "browser_clicca" for p in sito.passi), "se dice di no non si preme niente", r[:300])
R._conferma_messaggio = si
s = {"pc_id": "p1"}
s["scritto_nei_campi"] = {"1": {"Messaggio": "Buongiorno, " + "vorrei un preventivo per il tetto. " * 5}}
m = H.da_mandare(s, {1: ("campo di testo", "Nome", "Olga"), 2: ("area di testo", "Messaggio", ("Buongiorno, " + "vorrei un preventivo per il tetto. " * 5)[:58] + "…"), 3: ("casella", "Privacy", "spuntata"), 4: ("casella", "Offerte", "non spuntata"),
                     5: ("menu a tendina", "Giorno", "Scegli il giorno"), 6: ("campo di testo", "Cerca nel sito", "tetti"), 7: ("menu a tendina", "Provincia", "Latina")}, 1)
ver(m == {"Nome": "Olga", "Messaggio": s["scritto_nei_campi"]["1"]["Messaggio"], "Privacy": "✓", "Provincia": "Latina"}, "che cosa parte: il messaggio intero, le voci scelte, le caselle con la spunta; la ricerca e «Scegli il giorno» no", m)

# ---------------------------------------------------------------- «Salva», e non e' cambiato niente
ORDINE = ("Browser di Jack, mano 1: «Ordine P-2318» (https://petali.test/ordine){}. Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n2. area di testo: Testo del biglietto (contiene «{}»)\n3. pulsante: Salva il biglietto\n"
          "4. pulsante: Invia un messaggio al fiorista\n5. campo di testo: Cerca nel sito")
METTI = "nel bigliettino metti Buon compleanno Pina invece di Auguri Pina. il resto lascialo così"


class Petali:
    def __init__(self):
        self.testo, self.salvati = "Auguri Pina", []

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = dict(a or {})
        if azione == "browser_scrivi":
            self.testo = a["testo"] if a.get("sostituisci") else self.testo + a["testo"]
        if azione == "browser_clicca" and a["nome"] == "Salva il biglietto":
            self.salvati.append(self.testo)
        if azione == "browser_leggi":
            return {"ok": True, "testo": "Mano 1: «Ordine»\nOrdine P-2318"}
        return {"ok": True, "testo": ORDINE.format(" (CONTROLLO: adesso sei su «Ordine P-2318» (https://petali.test/ordine).)" if azione in ("browser_apri",) else "", self.testo)}


sito = Petali(); s = stato(sito, METTI)
r = usa(s, "pc_browser_apri", url="https://petali.test/ordine", mano=1)
ver('pc_browser_scrivi {"mano": 1, "numero": 2, "nome": "Testo del biglietto", "testo": "Buon compleanno Pina", "sostituisci": true}' in r, "davanti c'e' il testo da cambiare: la chiamata pronta", r[-500:])
r = usa(s, "pc_browser_clicca", mano=1, nome="Salva il biglietto")
ver(r.startswith(H.SENZA_CAMBIARE) and "contiene ancora «Auguri Pina»" in r and not sito.salvati and ragionamento.fallito("pc_browser_clicca", r), "«Salva» col testo vecchio dentro: non si preme", r)
usa(s, "pc_browser_scrivi", mano=1, numero=2, nome="Testo del biglietto", testo="Buon compleanno Pina", sostituisci=True)
usa(s, "pc_browser_clicca", mano=1, nome="Salva il biglietto")
ver(sito.salvati == ["Buon compleanno Pina"], "scritto quello nuovo, si salva", sito.salvati)
sito = Petali(); s = stato(sito, METTI)
usa(s, "pc_browser_apri", url="https://petali.test/ordine", mano=1)
usa(s, "pc_browser_clicca", mano=1, nome="Salva il biglietto"), usa(s, "pc_browser_clicca", mano=1, nome="Salva il biglietto")
ver(sito.salvati == ["Auguri Pina"], "la seconda volta parte: forse non c'era niente da cambiare", sito.salvati)
s = stato(Petali(), METTI)
usa(s, "pc_browser_apri", url="https://petali.test/ordine", mano=1)
ver(not usa(s, "pc_browser_clicca", mano=1, nome="Invia un messaggio al fiorista").startswith(H.SENZA_CAMBIARE), "un pulsante che non salva si preme subito")
s = stato(Petali(), METTI)
usa(s, "pc_browser_apri", url="https://petali.test/ordine", mano=1), usa(s, "pc_browser_scrivi", mano=1, numero=2, nome="Testo del biglietto", testo="x", sostituisci=True)
ver(not usa(s, "pc_browser_clicca", mano=1, nome="area di testo: biglietto").startswith(H.NON_VIA), "«area di testo: biglietto», che li' si chiama «Testo del biglietto»: non e' un link che porta via")

# ---------------------------------------------------------------- il modulo riempito e lasciato li'
sito = Sito("va"); s = stato(sito); riempi(s, {"Telefono": "333 5550118"})
r = usa(s, "pc_browser_apri", url="https://ritiri.test/altro", mano=1)
ver(r.startswith(H.NON_VIA) and "«333 5550118» in «Telefono»" in r and "«Invia la richiesta»" in r and sito.url == "/richiesta", "un'altra pagina con il modulo a meta': prima si salva", r)
r = usa(s, "pc_browser_apri", url="https://ritiri.test/altro", mano=1)
ver(sito.url == "/altro" and not r.startswith(H.NON_VIA), "la seconda volta va: l'ha voluto lei", r[:200])
s = stato(Sito("va")); riempi(s, {"Telefono": "333 5550118"})
ver(usa(s, "pc_browser_clicca", mano=1, nome="Home").startswith(H.NON_VIA), "lo stesso con un link")
s = stato(Sito("va")); riempi(s, {"Telefono": "333 5550118"})
ver(not usa(s, "pc_browser_apri", url="https://ritiri.test/altro", mano=2).startswith(H.NON_VIA), "in un'altra finestra invece si va")
s = stato(Sito("va")); riempi(s)
usa(s, "pc_browser_clicca", mano=1, nome="Invia la richiesta", manda_a="Ritiri")
ver(not usa(s, "pc_browser_apri", url="https://ritiri.test/altro", mano=1).startswith(H.NON_VIA), "mandato, si puo' andare via")
s = {}
V.segna(s, "", "browser_apri", {"mano": 1}, {"ok": True, "testo": "Browser di Jack, mano 1: «Scarpe» (https://a.test/):\n1. menu a tendina: Ordina per (contiene «Prezzo»)\n2. menu a tendina: Taglia\n3. campo di testo: Cerca\n4. pulsante: Aggiungi al carrello\n5. link: Stivali"})
for a in ({"nome": "Ordina per", "testo": "Prezzo"}, {"nome": "Cerca", "testo": "stivali"}, {"nome": "Taglia", "testo": "43"}):
    H.segna_modulo(s, "pc_browser_scrivi", {"mano": 1, **a}, "Browser di Jack")
ver(H.lascia_il_modulo(s, "pc_browser_clicca", {"mano": 1, "nome": "Stivali"}) == "", "l'ordine, la ricerca e la taglia in un negozio non sono un modulo a meta'", s.get("moduli_a_meta"))

# ---------------------------------------------------------------- un programma del computer
PRIMA = ("Finestra «Condominio». Per cliccare usa pc_clicca_elemento:\n1. voce di elenco: 2 | Bassi Carla | 1231\n2. menu a tendina: Interno (contiene «2 - Bassi Carla»)\n3. campo di testo: Metri cubi{}\n4. pulsante: Registra lettura")


def programma(risposta, dopo=PRIMA.format("")):
    s = {"pc_id": "PC1", "sul_pc": True, "chiesto": "metti la lettura", "user_message": "metti la lettura"}
    V.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": PRIMA.format("")})
    esito = f"Cliccato «Registra lettura». (CONTROLLO: il programma ha risposto «{risposta}». Aveva solo «OK», e l'ho gia' chiuso.)\n\nAdesso, f" + dopo[1:]
    V.segna(s, "PC1", "schermo_clicca_elemento", {"nome": "Registra lettura"}, {"ok": True, "testo": esito})
    r = H.del_programma(s, "pc_clicca_elemento", {"nome": "Registra lettura"}, esito)
    F.gesto(s, "pc_clicca_elemento", {"nome": "Registra lettura"}, r)
    return s, r


s, r = programma("I metri cubi si scrivono solo in cifre, senza punti, virgole o lettere. Per esempio: 1284")
ver(r.startswith("NON ACCETTATO") and "solo in cifre" in r and s.get("rifiutato") and not s.get("concluso"), "«si scrivono solo in cifre», e nella finestra non e' cambiato niente: non l'ha registrata", r[:400])
ver("non e' stato salvato NIENTE" in F._si_e_lamentato(s, "Letture inserite e salvate per tutti gli inquilini"), "«letture inserite e salvate» torna indietro")
# «Scegli prima l'interno.»: la tendina e' vuota, e un'AI selezionava la riga della tabella e ripremeva (25/12/2026)
VUOTA = PRIMA.format("").replace("Interno (contiene «2 - Bassi Carla»)", "Interno (si sceglie tra: 2 - Bassi Carla, 6 - Testa Bruno)")
_prima, PRIMA = PRIMA, VUOTA.replace("{", "{{").replace("}", "}}").replace("Metri cubi", "Metri cubi{}")
s, r = programma("Scegli prima l'interno.", VUOTA)
ver(r.startswith("NON ACCETTATO") and "E' ancora vuoto «Interno»" in r and '"nome": "Interno"' in r and "6 - Testa Bruno" in r.split("\n")[0], "«Scegli prima l'interno»: quale campo e' vuoto, e come si riempie", r[:700])
s, r = programma("Qualcosa non va.", VUOTA)
ver("ancora vuoto" not in r, "se non si capisce di quale campo parla, non si indovina", r[:400])
PRIMA = _prima
s, r = programma("Lettura registrata: interno 2, 1284 metri cubi", PRIMA.format("").replace("1231", "1231 | 1284"))
ver(not r.startswith("NON ") and s.get("concluso") and not s.get("rifiutato"), "«Lettura registrata»: va bene", r[:200])
s, r = programma("Zapisano", PRIMA.format("").replace("1231", "1231 | 1284"))
ver(not r.startswith("NON ") and s.get("concluso"), "in una lingua che non conosco, ma la tabella e' cambiata: va bene", r[:200])
ver(passi_pc._HA_RISPOSTO.search(r) is not None, "la fila di gesti si ferma lo stesso a leggere")
# ---- «Iscrivimi alla gara»: li' «Iscriviti» e' proprio il pulsante che ha chiesto; accanto a una casella di posta e' la pubblicita' (26/12/2026)
for chiesto, bottone, contorno in (("Iscrivimi alla gara di domenica, mi chiamo Dario Lupi.", "Iscriviti", False), ("Fai l'iscrizione al corso di ceramica", "Iscriviti al corso", False), ("Sign me up for the pottery class", "Subscribe", False),
                                   ("Segnami alla camminata di sabato", "Iscriviti", False), ("Segnalo al corso di ceramica", "Iscriviti", False), ("Segnala un lampione spento in via dei Pini 8", "Iscriviti", True), ("Segnala al Comune una buca", "Iscriviti", True), ("Iscrivimi alla newsletter del museo", "Iscriviti alla newsletter", False), ("Melde mich an: ich möchte mich anmelden", "Subscribe", False),
                                   ("Prenota la visita di sabato", "Iscriviti", True), ("Iscrivimi alla gara di domenica", "Iscriviti alla newsletter", True), ("Quanto costa il biglietto?", "Iscriviti alla newsletter", True), ("Iscrivimi alla gara di domenica", "Aggiungi al carrello", True),
                                   ("Cambia il mio indirizzo", "Subscribe", True), ("", "Iscriviti", True), ("Prenota la visita di sabato", "Prenota", False), ("Prenota la visita di sabato", "Conferma", False)):
    ver(H.di_contorno({"user_message": chiesto}, bottone) is contorno, f"«{chiesto[:40]}», «{bottone}»: {'di contorno' if contorno else 'e' + chr(39) + ' il suo'}")
ver(all(H.di_contorno(s, "Iscriviti") for s in ({}, {"user_message": None}, {"user_message": 5}, {"user_message": [{"type": "text", "text": "x"}]})), "qualunque cosa arrivi, non si rompe")

# ---- quello che l'utente vede prima di dire di si'
ver(H.in_chiaro({"Nome": "Olga", "Posti": "2"}) == "Nome: Olga\nPosti: 2", "il modulo, una riga per dato", H.in_chiaro({"Nome": "Olga", "Posti": "2"}))
ver(H.in_chiaro({"Nome": "Olga"}) == "" and H.in_chiaro({}) == "", "un campo solo: come prima")
ver(H.in_chiaro({"Ho letto il regolamento": "✓"}) == "✓ Ho letto il regolamento", "una casella sola si fa vedere", H.in_chiaro({"Ho letto il regolamento": "✓"}))
ver(H.in_chiaro({"Sabato 23 gennaio, mattina": ""}) == "Sabato 23 gennaio, mattina", "una riga sola del riepilogo si fa vedere, senza i due punti in fondo", H.in_chiaro({"Sabato 23 gennaio, mattina": ""}))
for a, b, uguali in (("333 5550118", "+39 333 5550118", True), ("3335550118", "0039 333 555 0118", True), ("0761 555 0118", "+39 0761 5550118", True), ("333 5550118", "+39 333 5550119", False), ("333 5550118", "+44 333 5550118", False), ("39", "+39", True), ("393 555", "3", False)):
    ver((H._nudo(a) == H._nudo(b)) is uguali, f"«{a}» e «{b}»: {'lo stesso' if uguali else 'diversi'}", (H._nudo(a), H._nudo(b)))

t0 = time.time()
for lungo in ("non " * 3000 + "inviata", "salvat" * 3000, "«" * 5000, "a" * 20000 + " non inviata", "la pagina avvisa: " + "«a», " * 3000):
    H.accettato(lungo), H.si_lamenta(lungo), H.della_pagina("Invia", lungo, [], [lungo], {}, {}), H._nudo("+39 " + lungo), H.di_contorno({"user_message": lungo * 5}, "Iscriviti " + lungo)
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

# Quello che un sito scrive dopo il pulsante (27/12/2026)
for frase in (
        'Prenotazione effettuata',
        'Appuntamento fissato per lunedì',
        'Il tuo tavolo è riservato',
        'Numero prenotazione: 5521',
        'La tua richiesta è stata inoltrata',
        'Ordine n. 4471 ricevuto',
        'Abbiamo ricevuto la tua domanda',
        'Prenotazione confermata. Se la data non è più disponibile ti avvisiamo',
        'Sei iscritto al corso',
        'Ti sei iscritto',
        'Iscrizione avvenuta con successo',
        'Il tuo posto è assicurato',
        'Hai prenotato il campo per sabato',
        'Your booking is confirmed',
        'Booking reference: AB12',
        'Merci, votre réservation est enregistrée',
        'Codice prenotazione TV-101',
        'Pratica n. 2026/118 presentata',
        'La prenotazione è andata a buon fine',
):
    ver(H.accettato(frase), f"e' una conferma: «{frase}»")
for frase in (
        'Spiacenti, per la data inserita non ci sono posti disponibili',
        'Grazie, ma siamo al completo',
        'Posti esauriti',
        'Prenotazione rifiutata',
        'Registrati per completare la prenotazione',
        'Prenotazione non effettuata',
        'Inserisci il numero di prenotazione',
        'La prenotazione non è andata a buon fine',
        'Area riservata',
        'Questo tavolo è riservato',
        'Nessun tavolo libero',
        'La richiesta non può essere inviata',
        "Grazie per l'interesse: le iscrizioni sono chiuse",
        'Le prenotazioni sono chiuse',
        'Il campo è già occupato',
        'Data non prenotabile',
        'Sessione scaduta, accedi di nuovo',
        'Conferma la prenotazione cliccando il link nella email',
        'Richiesta in attesa: manca il pagamento',
        'Per confermare la prenotazione versa la caparra',
        'La prenotazione verrà confermata solo dopo il pagamento',
        'Orario non più disponibile',
        'Prenotazione annullata',
        'Prenotazione scaduta',
        'Prenotazione da confermare',
        'Impossibile completare la prenotazione',
):
    ver(not H.accettato(frase), f"non e' una conferma: «{frase}»")
for bottone, si in {'Riserva il tavolo': True, 'Completa la prenotazione': True, 'Fissa appuntamento': True, 'Inoltra la domanda': True, 'Chiedi preventivo': True, 'Prenota': True, 'Prenota ora': True, 'Completa il profilo': False, 'Fissa in alto': False, 'Riserva naturale': False, 'Area riservata': False, 'Cerca': False, "Completa l'ordine": False, 'Fissa un incontro': True, 'Candidati ora': True, 'Partecipa': True, 'Iscrivimi': True, 'Book now': True, 'Reserve a table': True, 'Avanti': False, 'Annulla prenotazione': False, 'Vedi prenotazioni': False, 'Le mie prenotazioni': False, 'Prenotazioni': False, 'Ordina per prezzo': False, 'Registri': False, 'Mandati': False}.items():
    ver(bool(H.finale(bottone)) is si, f"«{bottone}» {'manda via il lavoro' if si else 'non manda via niente'}")

for frase, si in (("Codice prenotazione: QX4TRM", True), ("Inserisci i dati\nPrenotazione effettuata\nCodice prenotazione: AB12", True),
                  ("Prenotazione n. 104 registrata\nPrenotazione n. 110 registrata", True), ("Inserisci il codice prenotazione QX4TRM", False), ("Modifica prenotazione n. 104", False), ("Le mie prenotazioni\nPrenotazione n. 104\nPrenotazione n. 110", False)):
    ver(H.accettato(frase) is si, f"un codice {'e una conferma' if si else 'da solo non conferma'}: «{frase}»")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
