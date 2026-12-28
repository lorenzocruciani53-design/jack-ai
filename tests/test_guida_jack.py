"""«Le cose che può fare Jack le fa Jack» (28/12/2026). «Guidami a vedere che film danno» deve finire coi film: Jack apre, clicca, legge fino in fondo anche le altre sezioni, e risponde.
All'utente resta quello che può fare solo lui. Chi chiede «dove clicco?» i clic li fa ancora lui. PC, sito e AI sono finti: niente browser, niente rete.

    python tests/test_guida_jack.py
"""
from chat_guida import C, G, LUOGO, PC, Prova, R, esci, ver  # vuota le chiavi: va per primo

import json
import re

from app import cerca_bene
from sito_guida import NEGOZIO, Sito, campo, cosa, link, puls, scegli

CASA = "https://www.cinemaverdolini.it"
TITOLI = ["Il mare di Bianca", "Verdolini contro tutti", "La notte dei lampioni"]
ALTRI = ["Il treno delle sette", "Nonna al volante"]
INGLESE = ["The Long Winter (in lingua originale)"]
BARRA = [link("Home", va=f"{CASA}/"), puls("Film"), link("Cinema", va=f"{CASA}/cinema"), link("Lavora con noi", va=f"{CASA}/lavora")]
CINEMA = {
    "casa": {"titolo": "Cinema Verdolini", "url": f"{CASA}/", "voci": [*BARRA, puls("Compra")], "va": {"Film": "tendina"}, "testo": "Benvenuti al cinema Verdolini"},
    # come su ucicinemas.it: «Film» e' un pulsante, e apre soltanto un menu con le sezioni
    "tendina": {"titolo": "Cinema Verdolini", "url": f"{CASA}/", "stessa": True, "voci": [BARRA[0], puls("Film", "aperto"), *BARRA[2:], link("Tutti i film", va=f"{CASA}/film"), link("Film in inglese", va=f"{CASA}/film-in-inglese")],
                "va": {"Tutti i film": "film", "Film in inglese": "inglese"}, "testo": "Benvenuti al cinema Verdolini\nTutti i film\nFilm in inglese"},
    "film": {"titolo": "Tutti i film", "url": f"{CASA}/film", "voci": [*BARRA, puls("Mostra di più")], "va": {"Mostra di più": "film2"}, "testo": "\n".join(["TUTTI I FILM", *TITOLI])},
    "film2": {"titolo": "Tutti i film", "url": f"{CASA}/film", "stessa": True, "voci": BARRA, "testo": "\n".join(["TUTTI I FILM", *TITOLI, *ALTRI])},
    "inglese": {"titolo": "Film in inglese", "url": f"{CASA}/film-in-inglese", "voci": BARRA, "testo": "\n".join(["FILM IN INGLESE", *INGLESE])},
}
FILM = "guidami a vedere che film danno stasera su cinemaverdolini.it"
RISPOSTA = "Stasera danno: " + ", ".join(TITOLI) + "."


def stati(p):
    return [d for t, d in p.eventi if t == "stato"]


def gesti(p):
    return [a for a in p.azioni() if a in ("passo", "browser_clicca", "browser_scrivi")]


# ------------------------------------------------------------------ la richiesta di Lorenzo, com'era
p = Prova(FILM, pagine=CINEMA, apri="casa", chat="j1", detto=[RISPOSTA])
ver(not p.visti() and p.sito.fatti[:1] == ["Film"], "i film: all'utente non si chiede nemmeno un clic, li fa tutti Jack", (p.visti(), p.sito.fatti))
ver(all(t in p.all_ai() for t in (*TITOLI, *ALTRI, *INGLESE)), "legge fino in fondo: «Mostra di più», e anche i film in inglese", p.all_ai()[:1500])
ver(p.testo.startswith(RISPOSTA) and "riquadro" not in p.testo and "```" not in p.testo and "passi" not in p.testo, "e risponde coi film, senza raccontare i passi", p.testo)
ver("Clicco «Film»" in stati(p) and "Leggo la pagina" in stati(p) and "Guardo anche «Film in inglese»" in stati(p) and not any("riquadro colorato" in x or "Clicca «" in x for x in stati(p)), "intanto dice quello che fa, in prima persona", stati(p))
ver("Non dirgli di cliccare" in p.chiesto_all_ai() and "che film danno stasera" in p.chiesto_all_ai(), "l'AI sa che deve arrivare in fondo lei", p.chiesto_all_ai()[-900:])
ver(p.volte and {"pc_browser_clicca", "pc_browser_scrivi", "pc_browser_apri", "pc_browser_leggi"} <= set(p.strumenti[0]), "e ha tutti gli strumenti per prendere quello che manca", p.strumenti[:1])
ver(p.azioni().count("schermo_nuova") == 1 and not p.chiesti, "in Auto non chiede permessi, e per il PC è una richiesta sola", (p.azioni().count("schermo_nuova"), p.chiesti))
ver([m["role"] for m in p.volte[0][1:4]] == ["user", "assistant", "tool"] and p.volte[0][2]["tool_calls"][0]["function"]["name"] == "pc_browser_leggi" and not any(TITOLI[0] in str(m["content"]) for m in p.volte[0] if m["role"] == "user"),
    "la pagina arriva all'AI come una lettura sua: sono parole del sito, non dell'utente", [m["role"] for m in p.volte[0]])
ver(p.all_ai().index("NELLA PAGINA «Tutti i film»") < p.all_ai().index("NELLA PAGINA «Film in inglese»") < p.all_ai().index("Benvenuti al cinema"), "prima le sezioni, poi la pagina iniziale", p.all_ai()[:900])

p = Prova(FILM, pagine=CINEMA, apri="casa", chat="j2", detto=[("pc_browser_clicca", {"nome": "Cinema"}), RISPOSTA])
ver("browser_clicca" in p.azioni() and p.sito.fatti[-1] == "Cinema" and p.testo.startswith(RISPOSTA), "se all'AI manca un pezzo lo va a prendere lei, nella stessa pagina", (p.sito.fatti, p.testo))
p = Prova("dove clicco per vedere i film su cinemaverdolini.it?", pagine=CINEMA, apri="casa", chat="j3", utente={1: {"esito": "chiudi"}})
ver(p.visti() == ["Clicca «Film»"] and not p.sito.fatti, "«dove clicco?»: il clic lo fa lui", (p.visti(), p.sito.fatti))
for frase, jack in (("guidami a vedere i film su cinemaverdolini.it", True), ("fammi vedere come si cambia la password", True), ("mostrami dove cliccare per vedere i film", False), ("dove devo cliccare per disdire?", False),
                    ("guidami a cambiare la password, ma clicco io", False), ("guidami a cambiare la password che lo voglio fare da solo", False), ("guidami a cambiare la password così imparo", False), ("guide me to change my password", True),
                    ("show me where to click to change my password", False), ("guidami a cambiare la password senza fare niente tu", False), ("guidami, non so dove andare per cambiare la password", True)):
    r = G.chiede(frase)
    ver(r and r.fa_jack is jack, f"«{frase}»: {'lo fa Jack' if jack else 'clicca lui'}", r)

# ------------------------------------------------------------------ quello che può fare solo l'utente
p = Prova("guidami a cambiare la password su verdolini.it", chat="j4")
ver(p.visti() == ["Scrivi qui la tua email", "Scrivi qui la tua password", "Scrivi qui la password che usi adesso", "Scrivi qui la password nuova", "Riscrivi la password nuova"], "cambiare la password: a lui solo i campi, i clic li fa Jack", (p.visti(), p.sito.fatti))
ver(p.sito.fatti == ["Accedi", "Accedi", "Open user menu", "Il mio account", "Sicurezza", "Cambia password", "Salva"], "e Jack preme tutto il resto", p.sito.fatti)
ver(p.testo.startswith("Fatto: il sito dice «Password aggiornata».") and "Per la prossima volta" not in p.testo and not p.volte, "alla fine lo dice, senza la lista dei passi", p.testo)
ver(any(x == "Tocca a te · Scrivi qui la tua password" for x in stati(p)) and not any(a.get("valore") for n, a in p.al_pc if n == "browser_guida"), "in chat si legge che tocca a lui, e una password non passa mai da Jack", stati(p))


def da_solo(pagine, inizio, scopo, **altro):
    s = Sito({**NEGOZIO, **pagine}, inizio, **altro)
    return s, s.guida(G.Richiesta("guida", scopo, se_aperta=True), da_solo=True)


s, fine = da_solo({}, "abbonamento", "disdire l'abbonamento")
ver(s.grandi() == ["Clicca «Disdici abbonamento»"] and not s.fatti and s.visti[0]["tinta"] == G.TUA, "disdire: Jack ci arriva, e l'ultimo clic resta suo", (s.grandi(), s.fatti, fine))
CONTO = {"conto": {"titolo": "Il mio account", "voci": [link("Sicurezza"), puls("Elimina account"), link("Esci")], "va": {"Elimina account": ("conto", ["la pagina avvisa: «Account eliminato»"])}}}
s, fine = da_solo(CONTO, "conto", "eliminare l'account")
ver(s.grandi() == ["Clicca «Elimina account»"] and not s.fatti, "eliminare l'account: suo", (s.grandi(), s.fatti))
CASSA = {"cassa": {"titolo": "Cassa", "voci": [campo("Numero della carta", a="cc-number"), puls("Paga ora 20,00 €")], "va": {"Paga ora 20,00 €": ("cassa", ["la pagina avvisa: «Pagamento riuscito»"])}}}
s, fine = da_solo(CASSA, "cassa", "comprare il biglietto")
ver(s.fatti == [] and all(a.get("tinta") for a in s.visti) and any("paghi tu" in x or "aga" in x for x in s.grandi()), "pagare: la carta e il pulsante sono suoi", (s.grandi(), s.fatti))
s, fine = da_solo({}, "iscrizione", "creare un account")
ver(s.fatti == ["Crea account"] and s.grandi()[-1] == "Leggi, e se ti va bene metti la spunta" and len(s.grandi()) == 5, "iscriversi: i dati e le condizioni sono suoi", (s.grandi(), s.fatti))

# ------------------------------------------------------------------ quando la strada non è chiara, o Jack non ci riesce
STRANO = {"strano": {"titolo": "Pannello", "url": "https://pannello.example/", "voci": [puls("Workspace"), puls("Deploy")], "testo": "Pannello\nGruppo Bianchini"}}
p = Prova("guidami a cambiare il nome del gruppo", pagine=STRANO, inizio="strano", chat="j5", ai=["", ""], detto=[("pc_browser_clicca", {"nome": "Workspace"}), "Ecco: il nome adesso è nuovo."])
ver(not p.visti() and "Gruppo Bianchini" in p.all_ai() and "Deploy" in p.all_ai() and "trovala tu" in p.chiesto_all_ai() and "pc_browser_clicca" in p.strumenti[0] and p.sito.fatti == ["Workspace"], "nessuno sa quale pulsante: l'utente non se ne accorge, e va avanti l'AI con gli strumenti",
    (p.visti(), p.all_ai()[:400], p.chiesto_all_ai()[-500:], p.sito.fatti))


class Rotto(Sito):
    async def fallo(self, p):
        self.fatti.append(p.nome)
        return "no"


s = Rotto({"a": {"voci": [link("Fatture"), link("Le mie fatture"), link("Esci")], "va": {}}}, "a")
fine = s.guida(G.Richiesta("guida", "vedere le fatture", se_aperta=True), da_solo=True)
ver(not s.grandi() and len(s.fatti) <= 4 and fine.ai and s.g.va_avanti_l_ai(fine), "un clic che non riesce: prova un'altra strada, poi l'AI; mai «fallo tu» all'utente", (s.fatti, s.grandi(), fine))
MURO = {"muro": {"titolo": "Attention Required! | Cloudflare", "url": f"{CASA}/", "voci": [], "robot_dice": "Sorry, you have been blocked", "testo": "Sorry, you have been blocked"}}
p = Prova(FILM, pagine=MURO, apri="muro", chat="j6", detto=[RISPOSTA])
ver(not p.visti() and p.volte and "non ti ha fatto entrare" in p.chiesto_all_ai() and "altrove" in p.chiesto_all_ai(), "il sito non fa entrare: l'AI lo cerca altrove, e non chiede di farlo a lui", (p.testo[:200], p.chiesto_all_ai()[-600:]))

# ------------------------------------------------------------------ dal telefono, a PC spento, coi permessi
p = Prova(FILM, pagine=CINEMA, apri="casa", chat="j7", luogo={**LUOGO, "telefono": True}, detto=[RISPOSTA])
ver(not p.visti() and TITOLI[0] in p.all_ai() and p.testo.startswith(RISPOSTA), "dal telefono: Jack lo fa sul PC, e a lui arrivano i film", (p.visti(), p.testo[:120], p.azioni()[:6]))
p = Prova("guidami a cambiare la password su verdolini.it", chat="j8", luogo={**LUOGO, "telefono": True}, detto=["Per entrare serve la tua password: la scrivi tu al computer."])
ver(not p.visti() and "scrive dal telefono" in p.chiesto_all_ai() and "Accedi" in p.sito.fatti, "dal telefono un passo suo non lo può fare: glielo dice l'AI, e la pagina resta pronta", (p.visti(), p.chiesto_all_ai()[-500:]))
p = Prova(FILM, chat="j9", pcs=({**PC, "acceso": False},), detto=[RISPOSTA])
ver("cercala tu sul web" in p.chiesto_all_ai() and not p.al_pc, "a PC spento: li cerca sul web, non spiega come si fa", (p.chiesto_all_ai()[-500:], p.azioni()))
for modo in ("accetta", "manuale"):
    p = Prova(FILM, pagine=CINEMA, apri="casa", chat=f"j10{modo}", modo=modo, detto=[RISPOSTA])
    ver(p.chiesti == ["schermo"] and not p.visti() and p.testo.startswith(RISPOSTA), f"modalità {modo}: chiede una volta sola se può usare il browser, poi fa tutto lui", (p.chiesti, p.visti(), p.testo[:100]))
p = Prova(FILM, pagine=CINEMA, apri="casa", chat="j11", modo="accetta", permesso=False, utente={1: {"esito": "chiudi"}})
ver(p.chiesti == ["schermo"] and p.visti() == ["Clicca «Film»"] and not p.sito.fatti, "se dice di no, i clic li fa lui e Jack glieli indica", (p.chiesti, p.visti(), p.sito.fatti))
p = Prova(FILM, pagine=CINEMA, apri="casa", chat="j12", modo="piano", utente={1: {"esito": "chiudi"}})
ver(p.visti() == ["Clicca «Film»"] and not p.sito.fatti and not p.chiesti, "in Pianificazione Jack non clicca niente", (p.visti(), p.sito.fatti))

# ------------------------------------------------------------------ passare dall'uno all'altro
p = Prova("come si cambia la password su verdolini.it?", chat="j13", detto=["Vai su «Account» e poi su «Sicurezza»."])
ver(p.testo.endswith("```scelta\nLo faccio io?\n- Fallo tu\n- Mostrami dove cliccare\n- No, va bene così\n```"), "«come si fa»: lo spiega, e si offre di farlo", p.testo)
storia = [{"role": "user", "content": "come si cambia la password su verdolini.it?"}, {"role": "assistant", "content": p.testo}]
p2 = Prova("Fallo tu", chat="j13", prima=storia)
ver("Cambia password" in p2.sito.fatti and all(x.startswith(("Scrivi", "Riscrivi")) for x in p2.visti()) and p2.visti(), "toccato «Fallo tu»: lo fa Jack", (p2.sito.fatti, p2.visti()))
G._SOSPESE.clear()
p2 = Prova("Mostrami dove cliccare", chat="j13", prima=storia, utente={1: {"esito": "chiudi"}})
ver(p2.visti() == ["Clicca «Accedi»"] and not p2.sito.fatti, "toccato l'altro: i clic li fa lui", (p2.visti(), p2.sito.fatti))
p = Prova("guidami a cambiare la password su verdolini.it", chat="j14", scrive={1: ["basta"]})
ver(p.testo.startswith("Va bene, mi fermo qui.") and p.sito.fatti == ["Accedi"], "«basta» lo ferma", (p.testo[:80], p.sito.fatti))
s = Sito(CINEMA, "casa", perse={2: {"ok": False, "fermato": True}})
try:
    fine = s.guida(G.Richiesta("guida", "vedere che film danno", se_aperta=True), da_solo=True)
    ver(False, "«Ferma» sul PC ferma tutto", fine)
except G.Fermata:
    ver(True, "«Ferma» sul PC ferma tutto")

# ------------------------------------------------------------------ il passo che manca lo fa l'app: tutta la pagina, e il file da scaricare
def fatte(p):
    """Le chiamate agli strumenti che l'AI si e' trovata davanti: le sue, e quelle fatte dall'app al posto suo."""
    return [(c["function"]["name"], json.loads(c["function"]["arguments"])) for m in (p.volte[-1] if p.volte else ()) for c in m.get("tool_calls") or ()]


LISTINO = {"listino": {"titolo": "Listino", "url": f"{CASA}/listino", "voci": BARRA, "testo": "Tessera annuale 48 euro\nTessera mensile 6 euro\nRidotto studenti 30 euro"}}
APRE = ("pc_browser_apri", {"url": f"{CASA}/listino", "mano": 1})
COSTA = "trovami quanto costa la tessera di cinemaverdolini.it, c'è una pagina col listino"
p = Prova(COSTA, pagine=LISTINO, apri="listino", chat="j15", detto=[APRE, "La tessera annuale c'è, ma i prezzi non sono indicati nella pagina.", "La tessera annuale costa 48 euro, quella mensile 6."])
ver(("pc_browser_leggi", {"mano": 1}) in fatte(p) and "Tessera annuale 48 euro" in p.all_ai() and p.testo.startswith("La tessera annuale costa 48 euro"), "«non sono indicati», e la pagina non l'aveva letta: la legge l'app", (fatte(p), p.testo[:200], p.azioni()))
MODULO = {"modulo": {"titolo": "Modulo", "url": f"{CASA}/moduli/disdetta.pdf", "voci": [puls("Download"), puls("Zoom in")], "va": {"Download": ("modulo", ["scaricato «disdetta.pdf»: e' nella cartella Download"])}, "testo": "Modulo di disdetta"}}
p = Prova("trovami il modulo per la disdetta della tessera su cinemaverdolini.it e scaricamelo", pagine=MODULO, apri="modulo", chat="j16",
          detto=[("pc_browser_apri", {"url": f"{CASA}/moduli/disdetta.pdf", "mano": 1}), "Ho trovato il modulo, si compila e si spedisce. Vuoi che lo salvi sul computer?", "Ecco il modulo: l'ho messo nella cartella Download."])
ver(("pc_browser_clicca", {"mano": 1, "nome": "Download"}) in fatte(p) and "Download" in p.sito.fatti, "«Vuoi che lo salvi?», e l'aveva già chiesto: lo scarica l'app", (fatte(p), p.sito.fatti, p.testo[:200]))
CHIUSI = {"muro": {"titolo": "Just a moment...", "url": "https://www.thespacecinema.it/", "voci": [link("Cloudflare")], "testo": "Verifica che sei una persona", "robot": True},
          "bologna": {"titolo": "Cinema Bologna", "url": "https://www.mymovies.it/cinema/bologna/", "voci": [link("SALUTE!")], "testo": "\n".join(["GUARDA IL TRAILER", "MYMONETRO - GIUDIZIO MEDIO", " 3.17 - CONSIGLIATO SÌ ", "SALUTE!", "Commedia, Italia 2026. Durata 97 Minuti.", "Un film di Anna Verdolini. " * 40,
                                                                                                                            "OGGI A BOLOGNA", "THE SPACE BOLOGNA", "18:10", "21:00", "Recensione | Cast"])}}
cerca_bene.OGNI = 0
p = Prova("vai su thespacecinema.it e dimmi che film danno stasera a Bologna", pagine=CHIUSI, apri="muro", chat="j18", detto=["A The Space Bologna stasera danno Salute!, alle 18:10 e alle 21:00."])
ver("https://www.mymovies.it/cinema/bologna/" in p.sito.aperti and "THE SPACE BOLOGNA 18:10 21:00" in p.all_ai() and len(p.volte) == 1 and p.testo.startswith("A The Space"), "The Space non lo fa entrare: l'app apre e legge subito gli orari altrove, senza un altro giro dell'AI", (p.sito.aperti, len(p.volte), p.all_ai()[:900]))
p = Prova("trovami il modulo per la disdetta della tessera su cinemaverdolini.it", pagine=MODULO, apri="modulo", chat="j17", detto=[("pc_browser_apri", {"url": f"{CASA}/moduli/disdetta.pdf", "mano": 1}), "Ecco il modulo della disdetta. Vuoi che te lo scarichi?"])
ver("Download" not in p.sito.fatti, "se non ha chiesto di scaricarlo, non lo scarica", (p.sito.fatti, p.testo[:200]))

# ------------------------------------------------------------------ cercato sul web: il file lo scarica Jack, e quello che manca lo cerca ancora lui
SUL_WEB = []


def _cerca(testo, *a, **k):
    SUL_WEB.append(testo)
    return f"- Modulo di disdetta della tessera: il fac simile da scaricare ({CASA}/moduli/disdetta.pdf)\n- La partita: domenica alle 20:45 (https://www.verdolini.it/partita)"
R.search.web_search = _cerca
p = Prova("trova il modulo per la disdetta della tessera del cinema e scaricamelo", pagine=MODULO, apri="modulo", chat="j20",
          detto=[("ricerca_web", {"query": "modulo disdetta tessera cinema"}), f"Ecco il modulo: {CASA}/moduli/disdetta.pdf", "Ti ho scaricato il modulo nella cartella Download."])
ver(SUL_WEB and "Download" in p.sito.fatti and f"{CASA}/moduli/disdetta.pdf" in p.sito.aperti and p.testo.startswith("Ti ho scaricato"), "gli dava solo il link: adesso il file lo scarica l'app", (SUL_WEB, p.sito.fatti, p.sito.aperti, p.testo[:300], fatte(p)))
ver(len(p.volte) == 3, "in un giro solo dell'AI", len(p.volte))
p = Prova("trova il modulo per la disdetta della tessera del cinema", pagine=MODULO, apri="modulo", chat="j21", detto=[("ricerca_web", {"query": "modulo disdetta tessera cinema"}), f"Ecco il modulo: {CASA}/moduli/disdetta.pdf"])
ver("Download" not in p.sito.fatti and not p.sito.aperti, "se non ha chiesto di scaricarlo gli basta il link", (p.sito.fatti, p.sito.aperti, p.testo[:200]))
SUL_WEB.clear()
p = Prova("a che ora gioca il Verdolini la prossima partita e dove la fanno vedere?", chat="j22", luogo=None, pcs=(),
          detto=[("ricerca_web", {"query": "Verdolini prossima partita"}), "Si gioca domenica alle 20:45. Non trovo indicato il canale TV: ti consiglio di controllare sul sito della squadra. Vuoi che lo cerchi?",
                 ("ricerca_web", {"query": "Verdolini partita domenica canale TV"}), "Si gioca domenica alle 20:45, in diretta su TeleVerdolini."])
ver(len(SUL_WEB) == 2 and p.testo.startswith("Si gioca domenica alle 20:45, in diretta su TeleVerdolini"), "il canale lo cerca lui, anche nella chat normale", (SUL_WEB, p.testo[:300]))

# ------------------------------------------------------------------ quello che aveva già trovato non si perde
LISTA = f"Al cinema Verdolini ci sono questi film:\n\n- {TITOLI[0]}\n- {TITOLI[1]}\n- {TITOLI[2]}\n\nAdesso guardo gli orari."
p = Prova(FILM, pagine=CINEMA, apri="casa", chat="j23", detto=[(LISTA, "pc_browser_clicca", {"nome": "Cinema"}), "Per gli orari ho bisogno di sapere in quale città vuoi andare."])
ver(all(x in p.testo for x in TITOLI) and "in quale città" in p.testo and "Adesso guardo" not in p.testo, "l'elenco scritto mentre lavorava: resta la domanda, coi film davanti", p.testo[:500])

# ------------------------------------------------------------------ «non ho lo SPID»: risponde a lui, e il lavoro continua da dov'era
RESIDENZA = {"modulo2": {"titolo": "Cambio di residenza", "url": "https://servizi.comune.verdolini.it/residenza", "voci": [puls("Entra con SPID"), puls("Accesso senza SPID")], "va": {"Accesso senza SPID": "campi"}, "testo": "Cambio di residenza. " * 12},
             "campi": {"titolo": "I tuoi dati", "url": "https://servizi.comune.verdolini.it/residenza/dati", "voci": [campo("Nome"), campo("Indirizzo nuovo")], "testo": "Scrivi i tuoi dati. " * 12}}
apre = ("pc_browser_apri", {"url": "https://servizi.comune.verdolini.it/residenza", "mano": 1})
p = Prova("apri nel tuo browser servizi.comune.verdolini.it e preparami il cambio di residenza", pagine=RESIDENZA, apri="modulo2", chat="j24", detto=[apre, "Il modulo si apre con lo SPID. Ce l'hai qui con te?"])
prima = [{"role": "user", "content": "apri nel tuo browser servizi.comune.verdolini.it e preparami il cambio di residenza"}, {"role": "assistant", "content": "Il modulo si apre con lo SPID. Ce l'hai qui con te?"}]
p = Prova("non ho lo SPID qui", pagine=RESIDENZA, inizio="modulo2", apri="modulo2", chat="j24", prima=prima,
          detto=["Puoi usare l'accesso senza SPID. Seleziona «Accesso senza SPID» nella pagina.", ("pc_browser_clicca", {"mano": 1, "nome": "Accesso senza SPID"}), "Il modulo è aperto. Per compilarlo mi servono il nome e l'indirizzo nuovo: scrivimeli e lo compilo io."])
ver("Accesso senza SPID" in p.sito.fatti and p.testo.startswith("Il modulo è aperto"), "senza SPID si entra dall'altra parte, e il clic lo fa lui", (p.sito.fatti, p.sito.aperti, p.testo[:300], [str(m.get("content"))[:200] for m in (p.volte[1] if len(p.volte) > 1 else [])][-2:]))

# ------------------------------------------------------------------ le altre sezioni, e «mostra altri»
v = G.Vista({"url": f"{CASA}/film", "voci": {str(i): x for i, x in enumerate([*CINEMA["tendina"]["voci"], link("Film", va=f"{CASA}/film#in-sala"), link("Privacy film", va=f"{CASA}/privacy"), link("Film su Facebook", va="https://facebook.com/x"),
                                                                                 link("Bentornati al paese dei film perduti e mai visti", va=f"{CASA}/film/uno")], 1)}})
ver(C.altre_sezioni(v, "vedere che film danno stasera") == [("Film in inglese", f"{CASA}/film-in-inglese")], "le altre sezioni: dello stesso sito, che parlano di film; non la pagina dov'è già, né privacy e social", C.altre_sezioni(v, "vedere che film danno stasera"))
for si in ("Mostra di più", "Carica altri risultati", "Vedi altro", "Show more", "Load more results", "Voir plus", "Mehr anzeigen", "Ver más", "Carregar mais"):
    ver(C._ANCORA.match(G.piano(si)), f"«{si}» fa vedere il resto")
for no in ("Mostra", "Altro", "Scopri", "Mostra la mappa", "Più venduti", "Altri servizi", "Moreno"):
    ver(not C._ANCORA.match(G.piano(no)), f"«{no}» no")

# ---- i giri a vuoto visti con un'AI vera (28/12/2026)
WEB = "https://biglietti.verdolini.it/app"
FERMA = {"casa": {"titolo": "Biglietti", "url": WEB, "voci": [puls("inizio (icona)"), link("Contatti", va=f"{WEB}/contatti")], "testo": "Biglietti Verdolini\nDune – Parte Tre ore 21:15\nSalute! ore 20:30\n" + "Sala grande, posti liberi\n" * 14}}
UGUALE = ("pc_browser_clicca", {"mano": 1, "nome": "Orari di stasera"})
p = Prova("che spettacoli danno su biglietti.verdolini.it", None, [("pc_browser_apri", {"url": WEB, "mano": 1}), UGUALE, UGUALE, UGUALE, "Stasera danno Dune – Parte Tre alle 21:15 e Salute! alle 20:30."], pagine=FERMA, apri="casa")
tutto = json.dumps(p.volte, ensure_ascii=False)
ver("La pagina che hai davanti l'ha appena letta l'app" in tutto and "Dune – Parte Tre ore 21:15" in tutto, "rifa' uguale un gesto a vuoto: la pagina gliela legge l'app", (fatte(p), tutto[-900:]))
ver(tutto.count("La pagina che hai davanti l'ha appena letta l'app") >= 1 and "21:15" in p.testo, "e la risposta arriva", p.testo)

esci()
