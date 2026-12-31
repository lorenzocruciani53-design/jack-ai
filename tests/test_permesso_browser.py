"""In Auto, per rispondere a una domanda, Jack guarda i siti nel browser suo senza chiedere mouse e tastiera (30/12/2026).

Con un'AI vera, a «a che ora fanno Avengers stasera all'UCI Meridiana di Bologna e quanto costa?» usciva «Posso usare mouse e tastiera di PC1?», e Jack doveva solo aprire una pagina nel suo browser.
La richiesta e' gia' il permesso di guardare: per lo schermo vero, per chi non ha chiesto niente del genere e nelle altre modalita' si chiede come prima.
Siti e nomi sono inventati."""
import richiesta_intera as R
from richiesta_intera import FATTI, Sito, esci, jack, ver, visti

from app import ai_router, collegamento_pc, permessi_code

CHIESTI = []


async def chiede(_utente, chiave, _avvisa, dettagli, **_k):
    CHIESTI.append(str(dettagli.get("tipo") or chiave))
    return CHIESTI[-1] not in NEGATI


NEGATI = set()
collegamento_pc.chiedi_consenso = chiede
DOMANDA = "a che ora fanno Il faro spento stasera al Verdolini Meridiana di Bologna e quanto costa?"


class Cinema(Sito):
    CASA, TIT, MENU = "https://www.verdolinicinemas.test", "Verdolini Cinemas", [("Cinema", "/cinema", ""), ("Meridiana | Bologna", "/meridiana", "")]

    def pagine(self):
        return {"/": (self.TIT, self.MENU, ["SCEGLI IL TUO CINEMA"]), "/cinema": ("Cinema", self.MENU, ["Meridiana | Bologna"]),
                "/meridiana": ("Meridiana | Bologna", self.MENU, ["VERDOLINI MERIDIANA BOLOGNA", "Oggi", "IL FARO SPENTO", "2D", "21:20 - 9,90 €"])}


APRE = [("pc_browser_apri", {"url": "https://www.verdolinicinemas.test/meridiana", "mano": 1})]
RISPOSTA = "Al Verdolini Meridiana di Bologna Il faro spento è alle 21:20 e costa 9,90 €."


def prova(testo, *mosse, modo="auto", **altro):
    """jack(), con un'altra modalita' se serve."""
    CHIESTI.clear()
    vera = R.R.chat_completion
    try:
        if modo != "auto":
            async def con_modo(*a, **k):
                return await vera(*a, **{**k, "modo_code": modo})
            R.R.chat_completion = con_modo
        return jack(Cinema(), testo, *mosse, **altro)
    finally:
        R.R.chat_completion = vera


# ---- la domanda basta
r, volte = prova(DOMANDA, APRE, RISPOSTA)
ver("schermo" not in CHIESTI, "una domanda, e il browser di Jack: nessuna scheda", CHIESTI)
ver(("browser_apri", "/meridiana") in FATTI and "21:20" in r["reply"], "la pagina si apre e la risposta arriva", (FATTI, r["reply"]))
r, volte = prova(DOMANDA, APRE, [("pc_browser_leggi", {"mano": 1})], [("pc_browser_clicca", {"nome": "Cinema", "mano": 1})], RISPOSTA)
ver("schermo" not in CHIESTI and ("browser_clicca", "/cinema") in FATTI, "anche leggere e cliccare li' dentro", (CHIESTI, FATTI))
r, volte = prova(DOMANDA, [("pc_passi", {"dove": "browser", "mano": 1, "passi": [{"azione": "clicca", "nome": "Cinema"}]})], RISPOSTA)
ver("schermo" not in CHIESTI, "e una fila di passi nel browser", CHIESTI)
r, volte = prova(DOMANDA, [("pc_browser_apri", {"url": "https://www.verdolinicinemas.test/cinema", "mano": 1}), ("pc_browser_apri", {"url": "https://www.verdolinicinemas.test/meridiana", "mano": 2})], RISPOSTA)
ver("schermo" not in CHIESTI and len([1 for a, _d in FATTI if a == "browser_apri"]) == 2, "e due mani insieme", (CHIESTI, FATTI))
r, volte = prova("quello di Bologna", APRE, RISPOSTA, prima=[{"role": "user", "content": "a che ora fanno Il faro spento stasera al cinema Verdolini?"}, {"role": "assistant", "content": "In quale cinema Verdolini?\n- Meridiana | Bologna\n- Aurora | Milano"}])
ver("schermo" not in CHIESTI, "anche quando risponde a Jack: la domanda e' quella di prima", CHIESTI)

# ---- lo schermo vero no
r, volte = prova(DOMANDA, APRE, [("pc_clicca", {"x": 100, "y": 100, "spiegazione": "Clicco"})], RISPOSTA)
ver(CHIESTI.count("schermo") == 1, "se poi vuole il mouse vero, si chiede", CHIESTI)
r, volte = prova(DOMANDA, [("pc_scrivi_testo", {"testo": "ciao"})], RISPOSTA)
ver("schermo" in CHIESTI, "e la tastiera vera anche", CHIESTI)
r, volte = prova(DOMANDA, [("pc_passi", {"dove": "schermo", "passi": [{"azione": "clicca", "nome": "OK"}]})], RISPOSTA)
ver("schermo" in CHIESTI, "e una fila di passi sullo schermo", CHIESTI)
NEGATI.add("schermo")
r, volte = prova(DOMANDA, [("pc_clicca", {"x": 100, "y": 100, "spiegazione": "Clicco"})], APRE, RISPOSTA)
ver(not any(a == "browser_apri" for a, _d in FATTI) and any("NON ha dato il permesso" in t for t in visti(volte)), "dopo un «no» non si passa dal browser", (CHIESTI, FATTI))
NEGATI.clear()

# ---- il sito l'ha detto lui: lavorarci e' quello che ha chiesto (31/12/2026: a «prendi una chiave da OpenRouter e mettila su Render» usciva «Posso usare mouse e tastiera?»)
for t in ["aggiungi su Render la variabile PORTA con valore 8080", "crea una chiave API su openrouter.ai", "prendi il token da GitHub e mettilo su Netlify", "vai su trello.com e crea una scheda «Comprare il pane»"]:
    r, volte = prova(t, APRE, "Ecco.")
    ver("schermo" not in CHIESTI and any(a == "browser_apri" for a, _d in FATTI), f"«{t}»: nel browser di Jack, senza chiedere mouse e tastiera", (CHIESTI, FATTI))
r, volte = prova("aggiungi su Render la variabile PORTA con valore 8080", [("pc_apri", {"cosa": "https://www.verdolinicinemas.test/meridiana"})], "Ecco.")
ver("schermo" not in CHIESTI and ("browser_apri", "/meridiana") in FATTI, "anche se l'AI lo apre con «pc_apri»: finisce nello stesso browser", (CHIESTI, FATTI))
r, volte = prova("aggiungi su Render la variabile PORTA con valore 8080", APRE, [("pc_clicca", {"x": 100, "y": 100, "spiegazione": "Clicco"})], "Ecco.")
ver("schermo" in CHIESTI, "e il mouse vero si chiede sempre", CHIESTI)

# ---- chi non ha chiesto niente da guardare fuori
for t in ["scrivimi una poesia sul mare", "correggi il codice di main.py", "che appuntamenti ho domani?", "traduci «casa» in inglese", "quanti soldi ho sul conto?", "nel progetto usa le API di Stripe per i pagamenti"]:
    r, volte = prova(t, APRE, "Ecco.")
    ver("schermo" in CHIESTI or not any(a == "browser_apri" for a, _d in FATTI), f"«{t}»: il browser non c'entra, si chiede", (CHIESTI, FATTI))

# ---- le altre modalita'
for modo in ("manuale", "accetta"):
    r, volte = prova(DOMANDA, APRE, RISPOSTA, modo=modo)
    ver("schermo" in CHIESTI, f"{modo}: si chiede come sempre", CHIESTI)
r, volte = prova(DOMANDA, APRE, RISPOSTA, modo="piano")
ver(not any(a == "browser_apri" for a, _d in FATTI), "pianificazione: non si apre niente", FATTI)

# ---- pezzo per pezzo
def basta(chiesto, nome="pc_browser_apri", a=None, modo="auto", **altro):
    return ai_router._nel_suo_browser({"chiesto": chiesto, "user_message": chiesto, "detti_prima": [], "sul_pc": True, **altro}, modo, nome, a or {})


for t in [DOMANDA, "trovami un ristorante aperto stasera a Bologna e dammi il telefono", "quanto costa il biglietto del museo egizio di Torino?", "che farmacia di turno c'è stanotte a Lecce?", "a che ora gioca il Bologna?", "cercami un idraulico a Lecce", "a che ora chiude Ikea Bari?"]:
    ver(basta(t), f"basta la domanda: «{t[:60]}»")
    ver(not basta(t, "pc_clicca") and not basta(t, "pc_apri") and not basta(t, "pc_comando") and not basta(t, "pc_guarda_schermo"), "ma non per gli altri strumenti")
    ver(not basta(t, modo="manuale") and not basta(t, modo="accetta") and not basta(t, modo="piano") and not basta(t, detto_no=True) and not basta(t, privata=True), "ne' nelle altre modalita', ne' dopo un «no», ne' per una cosa sua")
ver(basta(DOMANDA, "pc_passi", {"mano": 1, "passi": []}) and basta(DOMANDA, "pc_ognuno", {"dove": "browser"}) and not basta(DOMANDA, "pc_passi", {"passi": []}) and not basta(DOMANDA, "pc_passi", {"dove": "schermo", "mano": 1}), "una fila: dipende da dove si fa")
ver(not basta("correggi il login con Google nel mio sito") and not basta("aggiungi su Render la variabile PORTA", "pc_clicca") and not basta("aggiungi su Render la variabile PORTA", privata=True) and basta("aggiungi su Render la variabile PORTA"), "«il login con Google» non e' un sito dove andare, «su Render» si'")
ver(permessi_code.decidi("auto", "schermo") == "chiedi", "la regola generale non cambia")

esci()
