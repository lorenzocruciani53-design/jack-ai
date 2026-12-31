"""«Se non può entrare da una parte ti dice: quando hai fatto scrivimi fatto» (31/12/2026). Un accesso, un «non sono un robot»: la pagina passa all'utente, Jack aspetta, e poi va avanti lui
da li'. Se adesso non c'e' nessuno la risposta finisce dicendo che cosa fare, e un «fatto» detto dopo riprende la richiesta di prima. PC, sito e AI sono finti: niente browser, niente rete.

    python tests/test_tocca_a_te.py
"""
import chat_guida
from chat_guida import G, LUOGO, PC, Prova, R, esci, ver  # vuota le chiavi: va per primo

import json
import re

from app import attese, lingue, tocca_a_te as T
from sito_guida import Sito, campo, link, puls

CASA = "https://www.gestioneforniture.it"
MENU = [link("Ordini"), link("Magazzino"), link("Listini")]
MURO = {"titolo": "Un attimo…", "url": f"{CASA}/", "verifica": 2, "robot": True, "voci": [], "va": {"*": "home"}}
SITO = {
    "muro": MURO,
    "home": {"titolo": "Gestione Forniture", "url": f"{CASA}/", "voci": [*MENU, puls("Nuovo ordine")], "va": {"Ordini": "ordini"}, "testo": "Gestione Forniture: ordini, magazzino e listini in un posto solo."},
    "ordini": {"titolo": "Ordini - Gestione Forniture", "url": f"{CASA}/ordini", "voci": [*MENU, puls("Segna come consegnato", g="Ordine 42")], "va": {"Segna come consegnato": ("ordini", ["la pagina avvisa: «Ordine 42 consegnato»"])}, "testo": "Ordine 42, in viaggio"},
    "login": {"titolo": "Accedi - Gestione Forniture", "url": f"{CASA}/login", "voci": [campo("Email", a="email"), campo("Password", p=True, a="current-password"), puls("Accedi")], "va": {"Accedi": "home"}},
    "angolo": {"titolo": "Gestione Forniture", "url": f"{CASA}/", "voci": [*MENU, link("Prezzi"), link("Assistenza"), link("Novità"), link("Chi siamo"), link("Contatti"), link("Lavora con noi"), link("Privacy"), link("Video"), link("Guide"), link("Corsi"), link("Blog"),
                                                                       campo("Email", a="email"), campo("Password", p=True, a="current-password"), puls("Accedi")], "va": {"Accedi": "home"}},
    "altro": {"titolo": "Un attimo…", "url": "https://www.opinionisoftware.it/gestionali", "verifica": 2, "robot": True, "voci": [], "va": {"*": "altro_dentro"}},
    "altro_dentro": {"titolo": "Opinioni", "url": "https://www.opinionisoftware.it/gestionali", "voci": [link("Home")]},
}
APRE = ("pc_browser_apri", {"url": f"{CASA}/"})
COM_E = "entra nel sito di gestione forniture e dimmi com'è"
SEGNA = "apri gestioneforniture.it e segna l'ordine 42 come consegnato"
DESCRIVE = "È un gestionale per gli ordini, il magazzino e i listini."
FATTO_ORDINE = [("pc_browser_clicca", {"nome": "Ordini"}), ("pc_browser_clicca", {"nome": "Segna come consegnato"}), "Fatto: l'ordine 42 adesso è segnato come consegnato."]


class Vero(Sito):
    """Come un sito vero: l'indirizzo di casa porta al muro o all'accesso finche' non si e' passati, poi dentro."""
    dentro = False

    async def apri(self, dove):
        if not re.fullmatch(r"(?:https?://)?(?:www\.)?gestioneforniture\.it/?", dove):
            return await super().apri(dove)
        self.aperti.append(dove)
        self.dentro = self.dentro or self.adesso in ("home", "ordini")
        self.adesso = "home" if self.dentro else self.apre
        return ""


chat_guida.Sito = Vero


def prova(testo, detto, apri="muro", **altro):
    return Prova(testo, pagine={**SITO, **altro.pop("pagine", {})}, apri=apri, detto=detto, come_il_pc=True, **altro)


def schede(p):
    return [json.loads(d) for t, d in p.eventi if t == "tocca"]


def stati(p):
    return [d for t, d in p.eventi if t == "stato"]


def storia(chiesto, p):
    """La chat com'e' salvata dopo quella risposta (rotte_chat)."""
    return [{"role": "user", "content": chiesto}, {"role": "assistant", "content": p.testo, **({"tappe": p.esito["tappe"]} if p.esito.get("tappe") else {})}]


CHIUSE = []
_chiudi = attese.chiudi
attese.chiudi = lambda chiave, esito="": (CHIUSE.append((chiave, esito)), _chiudi(chiave, esito))[1]

# ------------------------------------------------------------------ la sua frase: il sito chiede «non sono un robot»
p = prova(COM_E, [APRE, DESCRIVE], chat="t1")
ver([(x["titolo"], x["sito"]) for x in schede(p)] == [("Conferma che non sei un robot", "gestioneforniture.it")], "«non sono un robot» sul sito che ha detto lui: in chat compare la scheda, col nome del sito", schede(p))
ver(schede(p) and schede(p)[0]["pc_nome"] == "PC1" and schede(p)[0]["pc"] == "p", "la scheda sa su quale computer è quella pagina", schede(p))
ver(p.visti() == ["Spunta «Non sono un robot»"] or p.visti() and "robot" in p.visti()[0], "nella pagina il riquadro è sul controllo", p.visti())
ver("L'HA APPENA FATTO L'UTENTE" in p.all_ai() and "Magazzino" in p.all_ai() and p.testo.startswith(DESCRIVE), "fatto quello, all'AI arriva la pagina di dopo e la risposta è quella che aveva chiesto", (p.all_ai()[-500:], p.testo))
ver([d for t, d in p.eventi if t == "guida"] == ["1", ""], "intanto quello che scrive va alla pagina", p.eventi)
ver(not p.esito.get("tappe") and "fatto" not in p.testo.lower(), "e non resta niente in sospeso", (p.esito.get("tappe"), p.testo))
ver(p.azioni().count("browser_apri") == 1, "il sito non si riapre da capo", p.azioni())


class Passa(Vero):
    """Il controllo passa da solo alla terza occhiata, come fanno tanti."""

    async def usa(self, che, **a):
        if che == "vedi" and self.adesso == "muro" and self.letture >= 2:
            self.adesso = "home"
        return await super().usa(che, **a)


chat_guida.Sito = Passa
p = prova(COM_E, [APRE, DESCRIVE], chat="t2", pagine={"muro": {**MURO, "robot": False}})
chat_guida.Sito = Vero
ver(not schede(p) and not p.visti() and "passato da solo" in p.all_ai() and p.testo.startswith(DESCRIVE), "un controllo che passa da solo: all'utente non si chiede niente", (schede(p), p.visti(), p.all_ai()[-300:]))

p = prova(COM_E, [APRE, DESCRIVE], chat="t3", scrive={1: ["fatto"]}, utente={1: {"esito": "fatto", "detto": True}})
ver([x["nota"] for x in schede(p)] == [G.IN_CHAT["robot"][1], T.ANCORA] and len({x["id"] for x in schede(p)}) == 1, "dice «fatto» e il controllo è ancora lì: la stessa scheda glielo dice", schede(p))
ver(p.testo.startswith(DESCRIVE), "e poi si va avanti", p.testo)
p = prova(COM_E, [APRE, DESCRIVE], chat="t4", utente={n: {"esito": "fatto", "detto": True} for n in range(1, 9)})
ver(len(p.visti()) == 3 and "NON FINITO" in p.all_ai() and p.testo.startswith(DESCRIVE), "se il controllo non passa mai non si va avanti all'infinito", (len(p.visti()), p.all_ai()[-400:]))
p = prova(COM_E, [APRE, DESCRIVE], chat="t5", utente={n: {"esito": "altrove"} for n in range(1, 8)})
ver(len(p.visti()) == 8 and p.testo.startswith(DESCRIVE), "una pagina che si ricarica da sola non è un giro a vuoto", len(p.visti()))

p = prova(COM_E, [APRE, "Il sito chiede un controllo, e da fuori si legge poco: dalle recensioni è un gestionale per ordini."], chat="t6", scrive={1: ["non adesso"]})
ver("NON FATTO" in p.all_ai() and "ha detto che adesso non lo fa" in p.all_ai() and "in un altro sito" in p.all_ai(), "«non adesso», e vuole solo sapere una cosa: Jack la cerca altrove", p.all_ai()[-600:])
ver(len(schede(p)) == 1 and not p.esito.get("tappe"), "e non glielo richiede", schede(p))
p = prova(COM_E, [APRE, ("pc_browser_apri", {"url": f"{CASA}/"}), "Non sono riuscito a entrare."], chat="t7", scrive={1: ["non adesso"]})
ver(len(schede(p)) == 1, "nemmeno se l'AI riapre lo stesso sito", schede(p))

for detto in ("basta", "lascia stare", "annulla"):
    p = prova(COM_E, [APRE, "NON DEVE ARRIVARE QUI"], chat=f"t7{detto}", scrive={1: [detto]})
    ver(p.testo == "Va bene, mi fermo qui." and not p.esito.get("tappe"), f"«{detto}»: non lo vuole più, e non si cerca altrove", (p.testo, p.esito.get("tappe")))

# ------------------------------------------------------------------ un sito che non ha chiesto lui
p = prova("che gestionali per le forniture ci sono? dimmi quali sono i migliori", [("pc_browser_apri", {"url": "https://www.opinionisoftware.it/gestionali"}), "Ecco i migliori."], chat="t8")
ver(not schede(p) and not p.visti(), "un controllo su un sito qualunque, e la cosa si trova anche altrove: non lo si disturba", (schede(p), p.all_ai()[-400:]))
p = prova(COM_E, [("pc_browser_apri", {"url": "https://www.opinionisoftware.it/gestionali"}), DESCRIVE], chat="t9")
ver(not schede(p), "nemmeno se ha nominato un altro sito", schede(p))
p = prova(COM_E, [APRE, DESCRIVE], chat="t10", pagine={"muro": {**MURO, "trappola": True}})
ver(not schede(p) and not p.visti(), "un finto «non sono un robot» non glielo si fa fare", (schede(p), p.all_ai()[-300:]))

# ------------------------------------------------------------------ l'accesso
p = prova(SEGNA, [APRE, *FATTO_ORDINE], apri="login", chat="a1")
ver([x["titolo"] for x in schede(p)][:1] == ["Entra col tuo account"] and len({x["id"] for x in schede(p)}) == 1, "un accesso: una scheda sola, dall'email alla password", schede(p))
ver(p.visti() == ["Scrivi qui la tua email", "Scrivi qui la tua password"] and p.sito.fatti[:1] == ["Accedi"], "lui scrive email e password, «Accedi» lo preme Jack", (p.visti(), p.sito.fatti))
ver("E' APPENA ENTRATO COL SUO ACCOUNT" in p.all_ai() and p.sito.fatti == ["Accedi", "Ordini", "Segna come consegnato"] and p.testo.startswith("Fatto: l'ordine 42"), "e il lavoro va avanti fino in fondo, nella stessa risposta", (p.sito.fatti, p.testo))
ver(not any(a.get("valore") for n, a in p.al_pc if n == "browser_guida"), "la password non passa da Jack", p.al_pc)
p = prova(SEGNA + ". Accedi con ines@verdolini.it", [APRE, *FATTO_ORDINE], apri="login", chat="a2")
ver(p.visti() == ["Scrivi qui la tua password"] and p.sito.scritti.get("Email") == "ines@verdolini.it", "se l'email l'ha detta la scrive Jack: a lui resta la password", (p.visti(), p.sito.scritti))
p = prova(SEGNA, [APRE, *FATTO_ORDINE], apri="login", chat="a3", scrive={1: ["ines@verdolini.it"]}, utente={1: {"esito": "altrove"}})
ver(p.sito.scritti.get("Email") == "ines@verdolini.it" and p.visti()[-1] == "Scrivi qui la tua password", "e anche se la scrive in chat davanti a quel campo", (p.visti(), p.sito.scritti))
p = prova(SEGNA, [APRE, *FATTO_ORDINE], apri="login", chat="a4", scrive={2: ["Pippo1234!"]})
ver(p.sito.dette == [G.DICE["non qui"]] and "Pippo1234" not in json.dumps(p.volte) + json.dumps(p.sito.chieste) + str(p.eventi) + p.testo, "una password scritta in chat: glielo si dice, e non va a nessuna AI", (p.sito.dette, p.testo))
ver(p.testo.startswith("Fatto: l'ordine 42"), "e il lavoro va avanti lo stesso", p.testo)

p = prova(COM_E, [APRE, "È la pagina d'accesso di un gestionale: per vedere dentro devi entrare. La pagina è rimasta aperta: quando sei entrato scrivimi «fatto»."], apri="login", chat="a5", scrive={1: ["non adesso"]})
ver("Digli quello che hai visto fin qui" in p.all_ai() and p.testo.startswith("È la pagina d'accesso"), "voleva sapere com'è e adesso non entra: gli si dice quello che si vede", (p.all_ai()[-500:], p.testo))
ver((p.esito.get("tappe") or {}).get("tocca", {}).get("casa") == "gestioneforniture.it", "e un «fatto» detto dopo riparte da lì", p.esito.get("tappe"))
p = prova("quanto costa un gestionale per le forniture?", [APRE, "Costa sui 30 euro al mese."], apri="login", chat="a6")
ver(not schede(p), "vuole un prezzo, e quel sito chiede di entrare: non lo si ferma per quello", schede(p))
p = prova("registrami su gestioneforniture.it", [APRE, "Eccoci."], apri="login", chat="a7")
ver("Entra col tuo account" not in str(schede(p)), "vuole farsi l'account: non gli si chiede di entrare con quello che non ha", schede(p))

# ------------------------------------------------------------------ adesso no, e poi «fatto»
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="login", chat="b1", scrive={1: ["non adesso"]})
ver(p.testo == T.ASPETTO and "NON DEVE" not in p.testo and len(p.volte) <= 1, "«non adesso»: la risposta la scrive l'app, senza altri giri", (p.testo, len(p.volte)))
tocca = (p.esito.get("tappe") or {}).get("tocca") or {}
ver(tocca.get("che") == "accesso" and tocca.get("casa") == "gestioneforniture.it" and tocca.get("chiesto") == SEGNA and tocca.get("mano") == 1, "e si salva da dove ripartire", tocca)
ver([a for n, a in p.al_pc if n == "browser_guida" and a["che"] == "fine"][-1].get("tocca_a_lui") is True, "al PC si dice che quella scheda aspetta lui: non si chiude da sola", p.al_pc[-3:])
prima = storia(SEGNA, p)
json.dumps(prima)   # si salva nel database com'e'
for detto in ("fatto", "Fatto", "ho fatto", "ok sono entrato", "ho fatto l'accesso", "continua", "done"):
    q = prova(detto, list(FATTO_ORDINE), chat=f"b2{detto}", prima=prima, inizio="home")
    ver(q.testo.startswith("Fatto: l'ordine 42") and q.azioni()[:4].count("browser_apri") == 0 and "browser_elementi" in q.azioni() and q.sito.fatti == ["Ordini", "Segna come consegnato"],
        f"dopo, «{detto}»: riparte da quella pagina con la richiesta di prima", (q.testo, q.azioni(), q.sito.fatti))
q = prova("fatto", list(FATTO_ORDINE), chat="b3", prima=prima, inizio="home")
ver(SEGNA in q.chiesto_all_ai() and "partiti" not in q.testo and "L'avevi cominciata" in q.chiesto_all_ai() or "l'avevi cominciata" in q.chiesto_all_ai(), "all'AI la richiesta di adesso è quella, e sa da dove ricominciare", q.chiesto_all_ai()[-900:])
ver(q.volte and q.volte[0][-2]["role"] == "tool" and "Magazzino" in str(q.volte[0][-2]["content"]), "la pagina l'app l'ha già letta: sono parole del sito, non dell'utente", [m["role"] for m in q.volte[0]] if q.volte else "")
q = prova("fatto", list(FATTO_ORDINE), apri="login", chat="b4", prima=prima, inizio="login")
ver(len(schede(q)) >= 1 and q.testo.startswith("Fatto: l'ordine 42"), "dice «fatto» ma la pagina è ancora ferma lì: gliela si rimette davanti", (schede(q), q.testo))
for detto in ("ok", "più tardi", "arrivo", "adesso lo faccio"):
    q = prova(detto, ["NON DEVE ARRIVARE QUI"], chat="b5", prima=prima, inizio="login")
    ver(q.testo == T.ASPETTO and not q.volte and not q.al_pc and (q.esito.get("tappe") or {}).get("tocca") == tocca, f"«{detto}»: Jack aspetta, e non riparte niente", (q.testo, q.azioni()))
    ver(prova("fatto", list(FATTO_ORDINE), chat="b6", prima=[*prima, *storia(detto, q)], inizio="home").testo.startswith("Fatto: l'ordine 42"), f"e dopo «{detto}» un «fatto» vale ancora")
q = prova("lascia perdere", ["NON DEVE ARRIVARE QUI"], chat="b10", prima=prima, inizio="login")
ver(q.testo == "Va bene, mi fermo qui." and not q.esito.get("tappe") and not q.volte, "«lascia perdere»: non resta niente in sospeso", (q.testo, q.esito.get("tappe")))
q = prova("Pippo1234!", ["NON DEVE ARRIVARE QUI"], chat="b7", prima=prima, inizio="login")
ver(q.testo == T.NELLA_PAGINA and not q.volte and ("coperto", "1") in q.eventi, "la password scritta in chat dopo: nessuna AI la vede, e nella chat si copre", (q.testo, q.eventi))
q = prova("che tempo fa domani a Rimini?", ["Sole."], chat="b8", prima=prima, inizio="login")
ver(q.testo != T.ASPETTO and "l'avevi cominciata" not in q.chiesto_all_ai(), "se parla d'altro è un'altra richiesta", q.testo)
q = prova("fatto", ["Bene."], chat="b9", prima=[*prima, {"role": "user", "content": "scrivimi una lettera per il condominio, e mettici che il giorno 12 ci sono i lavori alle scale"}, {"role": "assistant", "content": "Ecco la lettera."}])
ver("l'avevi cominciata" not in q.chiesto_all_ai(), "e dopo un altro lavoro «fatto» non torna indietro", q.chiesto_all_ai()[-300:])

# ------------------------------------------------------------------ non c'e' nessuno, o scrive dal telefono
G.PAZIENZA, era = -1, G.PAZIENZA
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="login", chat="c1", utente={1: {"esito": "aspetto"}})
q = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="muro", chat="c2", utente={1: {"esito": "aspetto"}})
G.PAZIENZA = era
ver(p.testo.startswith("Per andare avanti su **gestioneforniture.it** devi entrare col tuo account.") and "La password scrivila nella pagina" in p.testo and p.testo.endswith("```scelta\n- Fatto\n- Non adesso\n```"), "dieci minuti senza nessuno: la risposta dice che cosa fare, coi pulsanti", p.testo)
ver(q.testo.startswith("Su **gestioneforniture.it** c'è un controllo «non sono un robot»") and "scrivimi «fatto», e vado avanti io da lì" in q.testo, "lo stesso per «non sono un robot»", q.testo)
ver((q.esito.get("tappe") or {}).get("tocca", {}).get("che") == "robot" and len(q.volte) <= 1, "e l'AI non aggiunge altro", (q.esito.get("tappe"), len(q.volte)))
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="login", chat="c3", luogo={**LUOGO, "telefono": True})
ver(not p.visti() and "Si fa dal computer" in p.testo and "- Fatto" in p.testo and not schede(p), "dal telefono: la pagina non ce l'ha davanti, e glielo si dice subito", (p.visti(), p.testo))
q = prova("Fatto", list(FATTO_ORDINE), chat="c4", prima=storia(SEGNA, p), inizio="home", luogo={**LUOGO, "telefono": True})
ver(q.testo.startswith("Fatto: l'ordine 42"), "e il pulsante «Fatto» riprende", q.testo)
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="login", chat="c5", luogo={**LUOGO, "telefono": True}, prefs={"lingua_app": "en"})
ver("scelta" in p.testo, "in un'altra lingua i pulsanti ci sono lo stesso", p.testo)

# ------------------------------------------------------------------ mentre aspetta scrive un'altra cosa, o chiude la pagina
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="login", chat="d1", scrive={1: ["scrivimi una lettera per il condominio"]})
ver(p.sito.dette == [None] and p.testo == T.ASPETTO, "chiede un'altra cosa: la pagina lascia il posto, e la richiesta nuova non resta in coda dieci minuti", (p.sito.dette, p.testo))
p = prova(SEGNA, [APRE, "Senza entrare non posso segnare l'ordine."], apri="login", chat="d2", utente={1: {"esito": "chiusa"}}, perse={n: {"ok": False, "errore": "La finestra della mano 1 non è aperta"} for n in (2, 3)})
ver("l'ha chiusa" in p.all_ai() and len(schede(p)) == 1, "chiude la scheda del browser: l'AI lo sa, e non gliela riapre", (p.all_ai()[-400:], len(schede(p))))

# ------------------------------------------------------------------ l'AI glielo chiede a parole
p = prova(SEGNA, [APRE, "Per segnare l'ordine devi prima accedere: inserisci email e password, e dimmi quando hai fatto.", *FATTO_ORDINE], apri="angolo", chat="e1")
ver([x["titolo"] for x in schede(p)][:1] == ["Entra col tuo account"] and p.testo.startswith("Fatto: l'ordine 42"), "«devi accedere», scritto dall'AI: si fa adesso, e il lavoro va avanti", (schede(p), p.testo))
ver("devi prima accedere" not in p.testo and ("reset", "") in p.eventi, "e quella frase non resta nella risposta", p.testo)
p = prova(COM_E, [APRE, DESCRIVE + " Per vedere i prezzi devi accedere col tuo account."], apri="angolo", chat="e2")
ver(not schede(p) and p.testo.startswith(DESCRIVE), "se la risposta c'è già, di entrare non glielo si impone", (schede(p), p.testo))
DENTRO = DESCRIVE + " Se vuoi che guardi anche dentro, entra col tuo account nella pagina: quando hai fatto scrivimi «fatto»."
p = prova(COM_E, [APRE, *[DENTRO] * 3], apri="angolo", chat="e3")   # più di una volta: prima l'app gli fa leggere la pagina
ver((p.esito.get("tappe") or {}).get("tocca", {}).get("casa") == "gestioneforniture.it" and p.testo.startswith(DESCRIVE), "«quando hai fatto scrivimi fatto», scritto dall'AI: il «fatto» di dopo sa da dove ripartire", p.esito.get("tappe"))

# ------------------------------------------------------------------ dentro a una guida («guidami a…»)
p = Prova("guidami a cambiare la password su verdolini.it", chat="g1")
ver([x["titolo"] for x in schede(p)] == ["Entra col tuo account"] * 2 + ["Scrivi la password nella pagina"] * 3 and all(x["sito"] == "verdolini.it" for x in schede(p)), "«guidami a…»: la scheda c'è a ogni passo che tocca a lui", [x["titolo"] for x in schede(p)])
ver(not any("qui" in x["titolo"].lower() + x["nota"].lower() for x in schede(p)), "e in chat non dice mai «scrivi qui»", schede(p))
p = Prova("guidami a cambiare la password su verdolini.it", chat="g2", scrive={1: ["non adesso"]})
ver(p.testo == T.ASPETTO and (p.esito.get("tappe") or {}).get("tocca", {}).get("guida") is True, "«non adesso» anche lì", (p.testo, p.esito.get("tappe")))
q = Prova("fatto", chat="g2", prima=storia("guidami a cambiare la password su verdolini.it", p), inizio="dentro")
ver(q.testo.startswith("Fatto: il sito dice «Password aggiornata».") and "browser_apri" not in q.azioni(), "e «fatto» riprende la guida da dov'era", (q.testo, q.azioni()))
G._SOSPESE.clear()
q = Prova("fatto", chat="g3", prima=storia("guidami a cambiare la password su verdolini.it", p), inizio="dentro")
ver(q.testo.startswith("Fatto: il sito dice «Password aggiornata»."), "anche se intanto il server è ripartito", (q.testo, q.azioni()))
p = Prova("guidami a cambiare la password su verdolini.it", chat="g4", luogo={**LUOGO, "telefono": True})
ver("Si fa dal computer" in p.testo and "- Fatto" in p.testo and not p.volte, "e dal telefono lo dice l'app, sempre con le stesse parole", (p.testo, len(p.volte)))
p = Prova("dove clicco per cambiare la password su verdolini.it?", chat="g5")
ver(not schede(p) and p.visti(), "«dove clicco?»: i passi sono tutti suoi, e la scheda non serve", schede(p))

# ------------------------------------------------------------------ il codice arrivato per SMS
CODICE = {"titolo": "Verifica - Gestione Forniture", "url": f"{CASA}/verifica", "voci": [campo("Codice di verifica", a="one-time-code"), puls("Conferma"), link("Invia di nuovo")], "va": {"Conferma": "home"}}
SEI = {**CODICE, "titolo": "Scrivi il codice di verifica", "voci": [*(campo(f"Cifra {n}", a="one-time-code") for n in range(1, 7)), link("Invia di nuovo")], "va": {"*": "home"}}
p = prova(SEGNA, [APRE, *FATTO_ORDINE], apri="codice", chat="h1", pagine={"codice": CODICE})
ver([x["titolo"] for x in schede(p)] == ["Scrivi nella pagina il codice che ti è arrivato", "Continua tu nella pagina"] and len({x["id"] for x in schede(p)}) == 1 and p.visti() == ["Scrivi qui il codice che ti è arrivato", "Clicca «Conferma»"], "il codice arrivato lo scrive lui, nella pagina, e «Conferma» lo preme lui: può voler dire tante cose", (schede(p), p.visti()))
ver(p.sito.fatti == ["Ordini", "Segna come consegnato"] and "IL CODICE L'HA APPENA SCRITTO L'UTENTE" in p.all_ai() and p.testo.startswith("Fatto: l'ordine 42"), "e poi il lavoro va avanti", (p.sito.fatti, p.testo))
p = prova(SEGNA, [APRE, *FATTO_ORDINE], apri="codice", chat="h2", pagine={"codice": SEI})
ver(len(schede(p)) == 1 and p.testo.startswith("Fatto: l'ordine 42"), "anche con una casella per cifra", (schede(p), p.testo))
p = prova(SEGNA + ". Il codice che mi è arrivato è 482913", [APRE, ("pc_browser_scrivi", {"nome": "Codice di verifica", "testo": "482913"}), ("pc_browser_clicca", {"nome": "Conferma"}), *FATTO_ORDINE], apri="codice", chat="h3", pagine={"codice": CODICE})
ver(not schede(p) and p.testo.startswith("Fatto: l'ordine 42"), "se il codice l'ha già detto non glielo si richiede", (schede(p), p.testo))
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], apri="codice", chat="h4", pagine={"codice": CODICE}, luogo={**LUOGO, "telefono": True})
ver(p.testo.startswith("Su **gestioneforniture.it** serve il codice che ti è arrivato. Scrivilo nella pagina, non in chat") and "Si fa dal computer" in p.testo, "dal telefono glielo si dice", p.testo)
q = prova("482913", ["NON DEVE ARRIVARE QUI"], chat="h5", prima=storia(SEGNA, p), inizio="codice", pagine={"codice": CODICE})
ver(q.testo == T.NELLA_PAGINA and not q.volte and ("coperto", "1") in q.eventi, "e se lo scrive in chat non va a nessuna AI", (q.testo, q.eventi))
p = prova("quali gestionali per le forniture ci sono?", [("pc_browser_apri", {"url": "https://www.opinionisoftware.it/gestionali"}), "Ecco i migliori."], chat="h6", pagine={"altro": {**CODICE, "url": "https://www.opinionisoftware.it/gestionali"}})
ver(not schede(p), "un sito qualunque che chiede un codice: non lo si disturba", schede(p))


def righe(titolo, *voci):
    return f"Browser di Jack, mano 1: «{titolo}» (https://www.verdolini.it/pagina). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n" + "\n".join(f"{n}. {v}" for n, v in enumerate(voci, 1))


T_ = "campo di testo: "
for titolo, voci, atteso in (
        ("Verifica", [T_ + "Codice di verifica [cursore qui]", "pulsante: Conferma"], "codice"), ("Conferma il numero", [T_ + "Inserisci il codice ricevuto via SMS (obbligatorio)", "pulsante: Avanti"], "codice"),
        ("Enter the code", [T_ + "Verification code", "pulsante: Continue", "link: Resend"], "codice"), ("Codice di verifica", [T_ + "(senza nome)"] * 6 + ["pulsante: Conferma"], "codice"),
        ("Verifica", [T_ + "Codice di verifica (contiene «già scritto, nascosto»)", "pulsante: Conferma"], ""), ("Carrello", [T_ + "Codice sconto", "pulsante: Applica"], ""), ("I tuoi dati", [T_ + "Codice fiscale", "pulsante: Avanti"], ""),
        ("Segui il pacco", [T_ + "Codice di spedizione", "pulsante: Cerca"], ""), ("Prenota", [T_ + x for x in ("Nome", "Cognome", "Telefono", "Codice di verifica", "Note")] + ["pulsante: Prenota"], ""),
        ("Il quiz", [T_ + "(senza nome)"] * 6 + ["pulsante: Invia"], ""), ("Prenota", [T_ + x for x in ("Nome", "Cognome", "Telefono", "Email", "Note")] + ["pulsante: Prenota"], "")):
    ver(T.che_blocco(righe(titolo, *voci)) == atteso, f"«{titolo}», «{voci[0]}»: {atteso or 'niente da passargli'}", T.che_blocco(righe(titolo, *voci)))

# ------------------------------------------------------------------ i cookie, dove un «no» non c'e'
SCHERMO = "Rispettiamo la tua privacy: noi e i nostri partner usiamo i cookie"
SOTTO = "Gestione Forniture: ordini, magazzino e listini in un posto solo. " * 10
BISCOTTI = {"titolo": "Gestione Forniture", "url": f"{CASA}/", "davanti": SCHERMO, "cookie": True, "testo": SOTTO, "voci": [puls("Accetta tutti", d=True), puls("Abbonati", d=True)], "va": {"*": "home"}}
SI = ("pc_browser_clicca", {"numero": 1, "nome": "Accetta tutti"})
p = prova(SEGNA, [APRE, SI, *FATTO_ORDINE], apri="biscotti", chat="i1", pagine={"biscotti": BISCOTTI})
ver([(x["titolo"], x["sito"]) for x in schede(p)] == [("Scegli che cosa fare con i cookie", "gestioneforniture.it")] and p.sito.fatti == ["Ordini", "Segna come consegnato"], "il sito va avanti solo con un sì ai cookie: sceglie lui, non Jack", (schede(p), p.sito.fatti))
ver("AI COOKIE HA APPENA RISPOSTO L'UTENTE" in p.all_ai() and p.testo.startswith("Fatto: l'ordine 42"), "e il lavoro va avanti", (p.all_ai()[-400:], p.testo))
p = prova(COM_E, [APRE, SI, DESCRIVE], apri="biscotti", chat="i2", pagine={"biscotti": BISCOTTI})
ver(not schede(p) and SOTTO[:60] in p.all_ai() and not p.sito.fatti and p.testo.startswith(DESCRIVE), "se basta leggere, Jack legge quello che c'è sotto e non disturba nessuno", (schede(p), p.sito.fatti, p.testo))
p = prova(COM_E, [APRE, SI, SI, DESCRIVE], apri="biscotti", chat="i3", pagine={"biscotti": BISCOTTI})
ver(len(schede(p)) == 1 and "Accetta tutti" not in p.sito.fatti and p.testo.startswith(DESCRIVE), "e se sotto non c'è, allora sceglie lui", (schede(p), p.sito.fatti, p.testo))
p = prova(SEGNA, [APRE, SI, ("pc_browser_clicca", {"numero": 2, "nome": "Rifiuta"}), *FATTO_ORDINE], apri="biscotti", chat="i4", pagine={"biscotti": {**BISCOTTI, "voci": [puls("Accetta tutti", d=True), puls("Rifiuta", d=True)]}})
ver(not schede(p) and "ai cookie Jack dice di no. Premi «Rifiuta» (numero 2)" in p.all_ai() and p.sito.fatti[0] == "Rifiuta" and p.testo.startswith("Fatto: l'ordine 42"), "il «no» c'è: lo preme Jack", (p.sito.fatti, p.testo))
p = prova(SEGNA, [APRE, SI, ("pc_browser_clicca", {"numero": 2, "nome": "Gestisci preferenze"}), *FATTO_ORDINE], apri="biscotti", chat="i5", pagine={"biscotti": {**BISCOTTI, "voci": [puls("Accetta tutti", d=True), puls("Gestisci preferenze", d=True)]}})
ver(not schede(p) and "sta dietro a «Gestisci preferenze» (numero 2)" in p.all_ai() and "Accetta tutti" not in p.sito.fatti, "il «no» sta nelle preferenze: Jack passa da lì", (p.sito.fatti, p.all_ai()[-300:]))
p = prova("apri gestioneforniture.it, accetta i cookie e segna l'ordine 42 come consegnato", [APRE, SI, *FATTO_ORDINE], apri="biscotti", chat="i6", pagine={"biscotti": BISCOTTI})
ver(not schede(p) and p.sito.fatti[0] == "Accetta tutti", "se gliel'ha ordinato lui, li accetta", (schede(p), p.sito.fatti))
p = prova(SEGNA, [APRE, SI, "NON DEVE ARRIVARE QUI"], apri="biscotti", chat="i7", pagine={"biscotti": BISCOTTI}, scrive={1: ["non adesso"]})
q = prova("fatto", list(FATTO_ORDINE), chat="i8", prima=storia(SEGNA, p), inizio="home")
ver(p.testo == T.ASPETTO and q.testo.startswith("Fatto: l'ordine 42"), "«non adesso», e poi «fatto»: riparte", (p.testo, q.testo))
p = prova(SEGNA, [APRE, SI, "NON DEVE ARRIVARE QUI"], apri="biscotti", chat="i9", pagine={"biscotti": BISCOTTI}, luogo={**LUOGO, "telefono": True})
ver(p.testo.startswith("**gestioneforniture.it** non va avanti finché non scegli tu che cosa fare con i cookie."), "dal telefono glielo si dice", p.testo)
p = prova("quali gestionali per le forniture ci sono?", [("pc_browser_apri", {"url": "https://www.opinionisoftware.it/gestionali"}), SI, SI, "Ecco i migliori."], chat="i10", pagine={"altro": {**BISCOTTI, "url": "https://www.opinionisoftware.it/gestionali"}})
ver(not schede(p) and not p.sito.fatti and "cercalo in un altro sito" in p.all_ai(), "su un sito qualunque: si legge, e se non basta si cerca altrove", (schede(p), p.sito.fatti, p.all_ai()[-300:]))
p = prova(SEGNA, [APRE, ("pc_browser_clicca", {"nome": "Accetta tutti i cookie"}), *FATTO_ORDINE], apri="striscia", chat="i11", pagine={"striscia": {**SITO["home"], "voci": [*MENU, puls("Accetta tutti i cookie")]}})
ver(not schede(p) and "non copre la pagina" in p.all_ai() and p.testo.startswith("Fatto: l'ordine 42"), "un avviso in un angolo non ferma niente: resta lì", (schede(p), p.all_ai()[-300:]))
p = prova(SEGNA, [APRE, ("pc_browser_clicca", {"nome": "Accetto i termini"}), "Ecco."], apri="patto", chat="i12", pagine={"patto": {"titolo": "Condizioni", "url": f"{CASA}/", "voci": [puls("Accetto i termini")], "va": {"*": "home"}}})
ver(not schede(p) and "consenso" not in str(p.eventi) and p.chiesti and p.sito.fatti == ["Accetto i termini"], "i termini di un contratto sono un'altra cosa: una domanda sola, e poi preme Jack", (p.chiesti, p.sito.fatti))

# ------------------------------------------------------------------ «quando hai fatto dimmelo», su una pagina qualunque
p = prova(SEGNA, [APRE, *["Per segnarlo devi prima collegare la chiavetta della firma: quando hai fatto scrivimi «fatto»."] * 4], apri="home", chat="l1")
q = prova("fatto", list(FATTO_ORDINE), chat="l2", prima=storia(SEGNA, p), inizio="home")
ver((p.esito.get("tappe") or {}).get("tocca", {}).get("che") == "altro" and q.testo.startswith("Fatto: l'ordine 42"), "l'AI gli chiede una cosa sua: anche lì il «fatto» riparte", (p.esito.get("tappe"), q.testo))

# ------------------------------------------------------------------ «fatto» nella lingua di chi scrive: la parola gliel'abbiamo chiesta noi, e si deve riconoscere
CHIEDONO = (G.POI, T._E_POI, T._E_POI_AL_PC, T.ASPETTO, T.NELLA_PAGINA)
male = []
for c in sorted(f.stem for f in lingue._CARTELLA.glob("*.js")):
    parole = {G.la_parola(lingue.tr(c, f)) for f in CHIEDONO}
    s = {"che": "robot", "casa": "gestioneforniture.it", "mano": 1, "chiesto": COM_E, "pulsanti": [lingue.tr(c, T.FATTO), lingue.tr(c, T.NON_ADESSO)], "parola": min(parole)}
    prima = [{"role": "user", "content": COM_E}, {"role": "assistant", "content": "…", "tappe": {"tocca": s}}]
    risposte = [T.dopo(prima, d)[0] for d in (min(parole), min(parole).upper() + "!", s["pulsanti"][0].lower(), s["pulsanti"][1].lower() + ".")]
    if len(parole) != 1 or not min(parole) or c != "it" and min(parole) == "fatto" or risposte != ["riparte"] * 3 + ["resta"]:
        male.append((c, parole, risposte))
ver(not male, "in ogni lingua dell'app la parola è una sola, e scritta in chat fa ripartire; «non adesso» no", male)
UCRAINO = {"lingua_app": "uk", "lingua": "uk"}
p = prova(COM_E, [APRE, DESCRIVE], chat="m1", prefs=UCRAINO, scrive={1: ["Готово, далі"]}, utente={1: {"esito": "fatto", "detto": True}})
ver(p.testo == DESCRIVE and [x["nota"] for x in schede(p)][1:] == ["Il controllo c'è ancora: prova di nuovo nella pagina."], "«Готово, далі» mentre Jack aspetta: riguarda la pagina, come con «fatto»", (p.testo, schede(p)))
p = prova(SEGNA, [APRE, "NON DEVE ARRIVARE QUI"], chat="m2", prefs=UCRAINO, scrive={1: [lingue.tr("uk", T.NON_ADESSO)]})
q = prova("готово", list(FATTO_ORDINE), chat="m3", prefs=UCRAINO, prima=storia(SEGNA, p), inizio="home")
ver(p.testo == lingue.tr("uk", T.ASPETTO) and q.testo.startswith("Fatto: l'ordine 42"), "e «готово» scritto più tardi riparte da quella pagina", (p.testo, q.testo))
ver(not G.l_ha_scritta("готово?", ["готово"]) and not G.l_ha_scritta("a che ora parte il treno", ["готово", ""]) and not G.l_ha_scritta("готово " * 9, ["готово"]), "una domanda, un'altra cosa o un discorso non sono un «fatto»")

# ------------------------------------------------------------------ le schede si chiudono sempre
ver(all(esito in ("fatto", "finita") for _c, esito in CHIUSE) and len(CHIUSE) >= 20, "ogni scheda si chiude: «fatto» se l'ha fatto, se no sparisce", CHIUSE[-5:])

esci()
