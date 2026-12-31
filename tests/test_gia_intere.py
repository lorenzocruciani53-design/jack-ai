"""Risposte gia' intere che venivano rimandate indietro (AI vere, 30/12/2026): ogni giro in piu' sono dieci secondi di attesa, e a forza di rifarla la risposta peggiora.
«Visita medica: prezzo non indicato sul sito» non dice «visita quel sito»; e coi risultati della ricerca davanti non si dice di aprire «Images» e «Videos». Senza AI e senza browser."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import richiesta_intera as I  # noqa: E402
from app import azioni_pc as A, fine_lavoro as F, lo_fa_jack as L, non_trovato as NT, verita as V  # noqa: E402

fatte = giuste = 0
CHI = ("browser", "p", "1")


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:1200])


def stato(chiesto, letto="", **altro):
    return {"messages": [{"role": "user", "content": chiesto}], "user_message": chiesto, "chiesto": chiesto, "sul_pc": True, "luogo_pc": {"pc": "p"}, "modo": "auto", "browser_dove": {"1": "patentiverdolini.test"}, "letti_pc": [letto], "elenco_davanti": CHI, **altro}


# ---- «visita» il nome, «visita» il verbo
PATENTE = "mi scade la patente a febbraio, quanto costa rinnovarla e che documenti servono?"
for riga, si in (("- **Visita medica: prezzo non indicato sul sito del Ministero**; dipende dalla struttura", False), ("- Visita medica: 45 €, il resto è scritto nella pagina", False), ("Visita guidata: 8 € in più, si prenota sul sito", False), ("Visita oculistica (sul sito non c'è il prezzo)", False),
                 ("Visite guidate nel museo: sabato alle 11", False), ("Visita di controllo: 60 €, come scritto nella pagina", False), ("Visita gratuita la prima domenica, come dice il sito", False),
                 ("Visita il sito del Ministero per i prezzi", True), ("Visita www.verdolini.test", True), ("Poi visita la pagina dei prezzi", True), ("Clicca su «Prezzi» nel sito", True), ("Vai sul sito del Ministero", True), ("Puoi visitare il sito per i dettagli", True)):
    s = stato(PATENTE, browser_dove={})
    ver(bool(L._le_lascia(s, riga)) == si, f"«{riga}»: {'lo lascia a lui' if si else 'e un dato'}", L._le_lascia(s, riga))


# ---- davanti ha i risultati di un motore di ricerca
def davanti(url, voci):
    return stato(PATENTE, elenchi_pc={CHI: {i: ("link", n, "") for i, n in enumerate(voci, 1)}}, dove_pc={CHI: url}, pagine_viste={url})


NON_C_E = "Il costo della visita medica non è indicato."
VOCI = ["DuckDuckGo home", "All", "Images", "Videos", "News", "Search Assist", "Ask Duck.ai", "Search domain patentiverdolini.test", "Rinnovo patente: scadenza, documenti e costi nel 2027", "Quanto costa la visita per la patente"]
nota = F._non_cercato(davanti("https://duckduckgo.com/?q=rinnovo+patente", VOCI), NON_C_E)
ver("Rinnovo patente: scadenza" in nota and "Quanto costa la visita" in nota, "gli si dicono i risultati", nota)
ver(not any(f"«{x}»" in nota for x in VOCI[:8]) and "prima pagina del sito" not in nota, "e non i comandi del motore", nota)
ver(F._non_cercato(davanti("https://duckduckgo.com/?q=rinnovo+patente", VOCI[:8]), NON_C_E) == "", "senza risultati non c'e' niente da aprire", F._non_cercato(davanti("https://duckduckgo.com/?q=x", VOCI[:8]), NON_C_E))
FILM = {**davanti("https://filmverdolini.test/cinema/ferrarola/", ["la Repubblica", "GEDI Gruppo Editoriale S.p.A.", "Lingua originale"]), "chiesto": "che film danno stasera a Ferrarola", "user_message": "che film danno stasera a Ferrarola"}
NIENTE_FILM = "Non ci sono film in programmazione stasera a Ferrarola: il sito segnala che non sono presenti film in programmazione."
ver("«la Repubblica»" in F._non_cercato(FILM, NIENTE_FILM), "la pagina non dice niente: si guarda dietro ai link", F._non_cercato(FILM, NIENTE_FILM))
ver(F._non_cercato({**FILM, "letti_pc": ["Mano 1: «Cinema Ferrarola» (x)\nCinema\nNon sono presenti film in programmazione.\nUtilizza la colonna qui a destra."]}, NIENTE_FILM) == "", "l'ha scritto la pagina: la risposta non torna indietro")
ver(F._non_cercato({**FILM, "letti_pc": ["Mano 1: «Cinema Ferrarola» (x)\nCinema\nNon ci sono offerte per i soci."]}, NIENTE_FILM) != "", "se la pagina dice che non c'è un'altra cosa, si guarda ancora")
ver("prima pagina del sito" in F._non_cercato(davanti("https://patentiverdolini.test/", ["News", "Tariffe", "Contatti"]), NON_C_E) and "«News»" in F._non_cercato(davanti("https://patentiverdolini.test/", ["News", "Tariffe", "Contatti"]), NON_C_E), "in un sito vero «News» e' una pagina come le altre")
for url, si in (("https://www.google.it/search?q=x", True), ("https://www.google.com", True), ("https://search.brave.com/search?q=x", True), ("https://it.search.yahoo.com/search", True), ("https://googlestoreverdolini.test/", False), ("https://verdolini.test/google.com", False), ("", False)):
    ver(F._da_un_motore(davanti(url, VOCI)) == si, f"{url or 'niente'}: {'e un motore' if si else 'non lo e'}")


# ---- «guardala bene», su una riga che la risposta aveva gia' detto
INGLESE = "**Avengers: Doomsday** – in inglese, coi sottotitoli: 12:10, 15:10, 17:40 (7,90 €)"
CINEMA = "guidami a vedere i film in inglese e dimmi quali danno a Milano"
for chiesto, letto, risposta, si in (
        (CINEMA, INGLESE, "**Bicocca**\n- Avengers: Doomsday, in inglese: 12:10, 15:10, 17:40 (7,90 €)\n\n**Pioltello**: non ci sono proiezioni in inglese (solo in italiano).", False),
        ("trovami un corso di nuoto a Lecce e dimmi quanto costa", "Centro Nuoto Verdolini", "- **Centro Nuoto Verdolini** – via dei Tigli 5, apre alle 13:00\n\nPrezzi del corso di nuoto: non ho trovato niente.", False),
        (CINEMA, INGLESE, "Purtroppo non ci sono film in inglese.", True),
        ("la bici 12 è libera?", "12 | Bici da corsa | libera", "La bici 12 non compare nell'elenco.", True),
        ("a che ora è l'appuntamento di Verdolini?", "Verdolini Ines | giovedì 9:30 | visita", "Verdolini non è presente nell'agenda.", True),
        ("a che ora è l'appuntamento di Verdolini?", "Verdolini Ines | giovedì 9:30 | visita", "Nell'agenda di giovedì c'è solo Carta alle 11:00. Verdolini non è presente.", True)):
    s = stato(chiesto, letto, elenco_davanti=("browser", "p", "1"))
    ver(bool(NT.era_li(s, chiesto, risposta)) == si, f"«{risposta[:70]}»: {'c era, e non l ha detto' if si else 'l aveva gia detto'}", NT.era_li(s, chiesto, risposta))


# ---- la pagina del cinema l'ha gia' letta tutta l'app, per mettere insieme il programma
PROGRAMMA = "Browser di Jack, mano 1: «Cinema Verdolini» (https://cinemaverdolini.test/oggi). Usa questi numeri con pc_browser_clicca (mano 1):\nIL PROGRAMMA DI QUESTA PAGINA, gia' messo insieme dall'app (30 dicembre): ogni film coi suoi orari.\n- **Avengers** – 21:10 (7,90 €)\n\n1. link: Home\n2. link: Avengers"
RISP = "**Avengers** – 21:10 (7,90 €)\n\nVuoi che apro il film per vedere i posti disponibili?"
for esito, si in ((PROGRAMMA, False), (PROGRAMMA.replace("IL PROGRAMMA DI QUESTA PAGINA, gia' messo insieme dall'app (30 dicembre): ogni film coi suoi orari.\n- **Avengers** – 21:10 (7,90 €)\n", ""), True)):
    s = stato("guarda su cinemaverdolini.test che film ci sono stasera", esito, fatti_pc=[("pc_browser_apri", '{"url": "https://cinemaverdolini.test/oggi", "mano": 1}', esito)], nomi_attivi=["pc_browser_apri", "pc_browser_leggi", "pc_browser_clicca"], browser_ok=True, schermo_ok=True)
    detta = "Stasera ci sono Avengers, Dune e altri 5 film." if si else RISP
    ver(bool(L._non_letta(s)) == si and ("senza aver letto tutta la pagina" in L.da_leggere(s, detta)) == si, "la pagina " + ("vista solo a pezzi si rilegge" if si else "col programma gia' messo insieme non si rilegge"), (L._non_letta(s), L.da_leggere(s, detta)[:200]))


# ---- l'ultimo pulsante non e' una richiesta di permesso
for testo, si in (("Per quale film?\n\n```scelta\nQuale film e orario preferisci?\n- Un altro film o orario\n- No, va bene così```", False), ("Per quale film? ```scelta: Quale film?\n- Avengers alle 22:20\n- No, va bene così```", False),
                  ("Per quale film?\n\n```scelta\nQuale film?\n- Avengers\n- No, va bene così\n```", False), ("Lo chiudo, va bene così?", True), ("Vuoi che lo chiuda?", True), ("Ho trovato la finestra. Procedo?", True), ("1. Il primo\n2. Lo invio, va bene così?", True)):
    ver(A.chiede_permesso(testo) == si, f"«{testo[-60:]!r}»: {'chiede il permesso' if si else 'sono i pulsanti'}")


# ---- la richiesta intera: risposta completa, nessun giro in piu'
class Patenti(I.Sito):
    CASA, TIT, MENU = "https://patentiverdolini.test", "Patenti Verdolini", [("Home", "/", ""), ("Rinnovo", "/rinnovo", "")]

    def pagine(self):
        return {"/": (self.TIT, self.MENU, ["Pratiche auto"]), "/rinnovo": ("Rinnovo della patente - Patenti Verdolini", self.MENU, ["Diritti: 10,20 €", "Bolli: 16,00 €", "Spedizione a casa: 7,32 €", "Visita medica: dipende dal medico", "Documenti: documento d'identità, tessera sanitaria, foto recente"])}


RISPOSTA = ("Per rinnovarla si pagano:\n- Diritti: 10,20 €\n- Bolli: 16,00 €\n- Spedizione a casa: 7,32 €\n- **Visita medica: prezzo non indicato sul sito**, dipende dal medico\n\n"
            "Documenti da portare alla visita medica:\n- documento d'identità\n- tessera sanitaria\n- foto recente")
r, volte = I.jack(Patenti(), "mi scade la patente a febbraio, guarda su patentiverdolini.test quanto costa rinnovarla e che documenti servono", [("pc_browser_apri", {"url": "https://patentiverdolini.test/rinnovo", "mano": 1})], RISPOSTA, RISPOSTA, RISPOSTA)
ver(not any("non si lascia all'utente" in str(m["content"]) for v in volte for m in v) and "7,32" in r["reply"] and "foto recente" in r["reply"], "la risposta sulla patente non si rifa' per «Visita medica»", (len(volte), r["reply"][:300]))


# ---- sei lavatrici col prezzo, e in fondo l'offerta di confrontare: ha gia' quello che voleva (30/12/2026)
LAVATRICI = "Ecco le lavatrici sotto i 400 € trovate su MediaWorld:\n\n- **OK OWM 6114** — 199,99 € — 6 kg\n- **DAYA DSW61026** — 249,00 € — 6 kg\n- **INDESIT IMA 762** — 249,99 € — 7 kg\n- **CANDY EY 28S8** — 279,00 € — 8 kg\n\n{fine}"
VUOLE = "la lavatrice non va più, trovamene una sotto i 400 euro"
for chiesto, fine, si in ((VUOLE, "Vuoi che ne apro una scheda per vederla meglio, o cerco su un altro sito per confrontare i prezzi?", False), (VUOLE, "Vuoi che cerchi anche su altri negozi?", False), (VUOLE, "Se vuoi posso confrontare i prezzi con altri siti.", False),
                          ("confrontami i prezzi delle lavatrici su due siti", "Vuoi che cerchi su un altro sito per confrontare i prezzi?", True), (VUOLE, "Apri la scheda sul sito per vedere il prezzo.", True)):
    s = stato(chiesto, browser_dove={}, letti_pc=[LAVATRICI])
    trovate = L._le_lascia(s, LAVATRICI.format(fine=fine))
    ver(bool(trovate) == si, f"«{fine[:60]}» a chi ha chiesto «{chiesto[:40]}»: {'lo fa Jack' if si else 'e solo in piu'}", trovate)


# ---- «quanto costa rinnovarla?»: un verbo non e' il nome di quello che costa
for chiesto, parole in ((PATENTE, []), ("quanto costa rinnovare la patente", ["patente"]), ("quanto costa spedire da Lecce a Milano", []), ("quanto costa rifarselo?", []), ("quanto costa fare la revisione", ["revisione"]), ("quanto viene cambiare le gomme", ["gomme"]),
                        ("quanto costa il cellulare Verdolini", ["cellulare", "verdolini"]), ("quanto costa il tiramisù alla trattoria", ["tiramisù"]), ("quanto costano le scarpe rosse", ["scarpe", "rosse"]), ("il prezzo del mare in burrasca", ["mare"])):
    ver(F.prezzo_di(chiesto) == parole, f"il prezzo di che cosa: {chiesto}", F.prezzo_di(chiesto))


# ---- Jack telefona all'utente, e a nessun altro: non si offre
for frase, si in (("Vuoi che chiami io la segreteria di Athena per farti dire il prezzo mensile esatto, o preferisci cercare altre palestre con piscina?", True), ("Vuoi che telefoni al Comune?", True), ("Posso telefonare io alla farmacia?", True),
                  ("Vuoi che ti chiami alle 9 per ricordartelo?", False), ("Vuoi che lo chiami «Spese 2027»?", False), ("Vuoi che chiami il file «Spese»?", False), ("Puoi chiamare il numero 0832 000000.", False), ("Posso chiamarti Fulvio?", False),
                  ("Vuoi che chiami così la cartella?", False)):
    s = {"chiesto": "trovami una palestra con piscina a Verona", "user_message": "trovami una palestra con piscina a Verona", "messages": []}
    detto = V._promette_e_basta(s, "La palestra Verdolini ha la piscina: da 45 € al mese.\n\n" + frase)
    ver(("telefonare a nessuno" in detto) == si, f"«{frase[:50]}»: {'non lo puo fare' if si else 'va bene'}", detto[:200])
    ver(not si or "telefonare a nessuno" not in V._promette_e_basta(s, frase), "e si dice una volta sola")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
