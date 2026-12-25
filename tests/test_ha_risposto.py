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

from app import ai_router as R, collegamento_pc, elenco_visto as V, fine_lavoro as F, ha_risposto as H, passi_pc, ragionamento  # noqa: E402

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
for n, si in (("Invia la richiesta", True), ("Salva la consegna", True), ("Registra lettura", True), ("Cerca", False), ("Mostra l'ordine", False), ("Submit", True), ("Torna all'ordine", False), ("pulsante: Salva", False)):
    ver(H.finale(n) is si, f"«{n}»: {'finale' if si else 'no'}")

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
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True,
            "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"},
            "chieste": frozenset(), "chieste_pc": frozenset({"apri"}), "nomi_attivi": set(), "schermo_ok": {"pc1"}}


def usa(s, strumento, **a):
    return asyncio.run(R._esegui_schermo(s, strumento, a))


def riempi(s, dati=CAMPI):
    usa(s, "pc_browser_apri", url="https://ritiri.test/richiesta", mano=1)
    for n, v in dati.items():
        usa(s, "pc_browser_scrivi", mano=1, nome=n, testo=v)


sito = Sito("rifiuta"); s = stato(sito); riempi(s)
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
t0 = time.time()
for lungo in ("non " * 3000 + "inviata", "salvat" * 3000, "«" * 5000, "a" * 20000 + " non inviata", "la pagina avvisa: " + "«a», " * 3000):
    H.accettato(lungo), H.si_lamenta(lungo), H.della_pagina("Invia", lungo, [], [lungo], {}, {})
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
