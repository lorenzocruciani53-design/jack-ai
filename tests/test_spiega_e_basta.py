"""«Pensaci tu», e la risposta spiegava in sette passi come si fa (mai_cominciato.spiega, 27/12/2026)."""
import time

import casa_finta as H  # noqa: F401, I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import al_posto_suo as A, guida as D, mai_cominciato as M


def stato(chiesto: str, **altro) -> dict:
    return {"sul_pc": True, "chiesto": chiesto, "messages": [{"role": "user", "content": chiesto}], "nomi_attivi": {"pc_browser_apri", "pc_browser_leggi"}, **altro}


PASSI = ("Ecco come fare per iscrivervi:\n\n1. Apri il browser e scrivi `camminata-verdolini.test`.\n2. Cerca il pulsante **«Iscriviti»** e cliccaci.\n3. Nella pagina di registrazione troverai i campi: compilali.\n"
         "4. Clicca su «Avanti».\n5. Verifica i dati e conferma.\n")
PENSACI = "Domenica c'è la camminata. Bisogna iscriversi su camminata-verdolini.test, ma io con quei moduli mi ci perdo, pensaci tu. Si paga meno in tre, ma come si fa non lo so, guarda un po' tu sul sito."
s = stato(PENSACI)
n = M.spiega(s, PASSI)
ver("ti ha chiesto di farlo tu" in n and "pc_browser_apri con" in n, "gli ha spiegato come si fa: lo rimanda a farlo, col sito gia' pronto", n)
ver(A.chiamata(s, n, PASSI) == ("pc_browser_apri", {"mano": 1, "url": "camminata-verdolini.test"}), "e il sito lo apre l'app", A.chiamata(stato(PENSACI, da_guardare=s["da_guardare"]), n, PASSI))
ver(M.spiega(s, PASSI) and not M.spiega(s, PASSI), "due volte e basta")
ver("ti ha chiesto" in M.spiega(stato("Rinomina le foto della cartella Gita con la data davanti."), "1. Apri la cartella Gita.\n2. Seleziona tutte le foto.\n3. Premi F2 e scrivi la data."), "anche senza un sito")
for chiesto in ("Spiegami come ci si iscrive su camminata-verdolini.test", "Come faccio a rinominare tante foto insieme?", "Dimmi passo passo come si sposta una cartella, lo faccio io.", "Quanti abitanti ha Lisbona?", "Show me how to rename the files."):
    ver(M.spiega(stato(chiesto), PASSI) == "", f"la spiegazione l'ha voluta lui: {chiesto}", M.spiega(stato(chiesto), PASSI))
ver(M.spiega(stato(PENSACI, sul_pc=False), PASSI) == "", "col PC spento spiegare e' l'aiuto giusto")
ver(M.spiega(stato(PENSACI, fatti_pc=[("pc_browser_apri", "{}", "Aperto")]), PASSI) == "", "ha gia' lavorato sul computer: parlano gli altri controlli")
ver(M.spiega(stato(PENSACI), "Vi ho cercato le quote: 12 € a testa.\n1. Renzo\n2. Nina\n3. Elio") == "", "un elenco qualsiasi non e' una spiegazione")
ver(M.spiega(stato(PENSACI, pagamento="paga"), PASSI) != "", "«si paga meno in tre» non e' un pagamento da fare")
ver(M.spiega(stato("Pagami la bolletta su camminata-verdolini.test", pagamento="paga"), PASSI) == "", "i pagamenti li fa l'utente: i passi sono l'aiuto giusto")

# --- e la guida «clicca qui» non parte, se lo deve fare Jack
for chiesto in (PENSACI, "Devo prenotare su camminata-verdolini.test, come si fa? Fallo tu.", "Come mi iscrivo su camminata-verdolini.test? Pensaci tu."):
    ver(D.chiede(chiesto) is None, f"lo deve fare Jack: {chiesto[:60]}", D.chiede(chiesto))
for chiesto in ("Come si fa a disdire Netflix?", "Come mi iscrivo su camminata-verdolini.test?", "Guidami su Netflix per cambiare la password", "Non farlo tu, fammi vedere dove clicco per disdire Netflix", "Come si fa a disdire Netflix? Voglio farlo io, non pensarci tu"):
    ver(D.chiede(chiesto) is not None, f"qui la guida serve: {chiesto}")
t0 = time.time()
for lungo in ("1. apri " * 9000, "1. \n" * 20000, "- poi " * 9000, " " * 60000, "1. a b c d " * 8000):
    M.spiega(stato(PENSACI), lungo), M.spiega(stato(lungo), PASSI)
ver(time.time() - t0 < 4, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
fine()
