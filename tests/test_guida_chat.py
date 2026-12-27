"""La guida in Jack Code (app/guida_chat.py), dal messaggio dell'utente alla risposta: quando parte, quando risponde l'AI a parole, che cosa arriva al PC,
i pulsanti, e quello che si scrive in chat mentre la si segue. PC, sito e AI sono finti: niente browser, niente rete.

    python tests/test_guida_chat.py
"""
from richiesta_intera import R, collegamento_pc, esci, ver  # vuota le chiavi: va per primo

import asyncio
import json
import socket
import sys
import time

from app import crediti, guida as G, guida_chat as C, lingue
from sito_guida import NEGOZIO, Sito, puls

CERCATI = []


def senza_rete(ospite, *a, **k):
    CERCATI.append(ospite)
    raise socket.gaierror(11001, "nelle prove non c'e' rete")


socket.getaddrinfo = senza_rete

DAVANTI = {**NEGOZIO, "vuota": {"titolo": "Nuova scheda", "url": "about:blank", "voci": []}, "ricerca": {"titolo": "Risultati", "url": "https://duckduckgo.com/?q=trattoria+verdolini", "voci": [puls("Cerca")]},
           "mio": {"titolo": "Il mio programma", "url": "http://localhost:3000/", "voci": [puls("Accedi")]},
           "modulo_suo": {"titolo": "Iscrizione al corso", "url": "https://www.comune-bianchini.it/corso", "voci": [puls("Invia")]}}
RISULTATI = "Browser di Jack, mano 1: «Trattoria Verdolini at DuckDuckGo» (https://duckduckgo.com/?q=trattoria+verdolini)\n{}"
PC = {"id": "p", "nome": "PC1", "acceso": True, "versione": str(collegamento_pc.VERSIONE_GUIDA), "sistema": "Windows"}
LUOGO = {"pc": "p", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"}


class Prova:
    """Una richiesta intera. sito = le pagine finte (None = la finestra non e' aperta); detto = le risposte dell'AI, una per chiamata."""

    def __init__(self, testo, inizio="", detto=("Ecco come si fa.",), prima=(), pcs=(PC,), modo="auto", chat="c1", prefs=None, luogo=LUOGO, risultati="", **altro):
        self.sito, self.al_pc, self.eventi, self.volte, self.strumenti, self.risultati = Sito(DAVANTI, inizio, apri="inizio", **altro), [], [], [], [], risultati
        self.sito.righe, self.mani = [], []
        coda = list(detto)

        async def chiedi(utente, pc, azione, a=None, attesa=0, **_k):
            self.mani.append((azione, (a or {}).get("mano")))
            a = {k: v for k, v in (a or {}).items() if k not in ("chat", "titolo", "entro", "attesa_turno", "mano")}
            self.al_pc.append((azione, a))
            if azione == "browser_guida":
                if a["che"] == "passo":
                    self.sito.g = G.in_corso(("prova", chat))
                return await self.sito.usa(a["che"], **{k: v for k, v in a.items() if k != "che"})
            if azione == "browser_apri":
                if " " in a["url"]:
                    self.sito.adesso = "ricerca"
                    return {"ok": True, "testo": RISULTATI.format(self.risultati)}
                await self.sito.apri(a["url"])
                return {"ok": True, "testo": f"Browser di Jack, mano 1: «Verdolini» ({a['url']}). Usa questi numeri"}
            if azione == "browser_clicca":
                no = await self.sito.fallo(G.Passo(numero=a["numero"], nome=a["nome"]))
                return {"ok": False, "errore": no} if no else {"ok": True, "testo": "Cliccato."}
            return {"ok": True, "testo": "fatto"}

        async def modello(messages, model, tools=None, **k):
            self.volte.append([dict(m) for m in messages])
            self.strumenti.append([t["function"]["name"] for t in tools or []])
            ora = coda.pop(0) if coda else "Ecco."
            if isinstance(ora, dict):   # l'AI chiama lo strumento della guida
                return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(self.volte)}", "type": "function", "function": {"name": C.NOME, "arguments": json.dumps(ora)}}]}}]}
            return {"choices": [{"message": {"role": "assistant", "content": ora}}]}

        async def riga(messaggi, *a, **k):
            return await self.sito.ai(messaggi)

        collegamento_pc.chiedi, R._chiama_con_riserve, R._una_riga, R._pc_dell_utente = chiedi, modello, riga, lambda u: [dict(p) for p in pcs]
        R.preferenze.ottieni = lambda u: {**VERE, **(prefs or {})}

        async def tutto():
            R._EVENTI.set(lambda tipo, dato="": self.eventi.append((tipo, dato)))
            crediti.TIPO.set("code")
            return await R.chat_completion([dict(m) for m in prima], testo, username="prova", conv_id_corrente=chat, progetto_codice="pr", modo_code=modo, luogo_pc=luogo)
        t0 = time.perf_counter()
        self.esito = asyncio.run(asyncio.wait_for(tutto(), 40))
        self.tempo = time.perf_counter() - t0
        if "--tempi" in sys.argv:
            print(f"     {self.tempo:5.1f} s  {testo[:70]}")
        self.testo = self.esito["reply"]

    def visti(self):
        return [a.get("testo") for a in self.sito.visti]

    def chiesto_all_ai(self):
        return "\n".join(str(m["content"]) for m in self.volte[-1] if m["role"] == "user") if self.volte else ""

    def all_ai(self):
        """Che cosa ha ricevuto l'AI dopo la guida."""
        return "\n".join(str(m["content"]) for v in self.volte for m in v if m["role"] == "tool")

    def azioni(self):
        return [a if a != "browser_guida" else x["che"] for a, x in self.al_pc]


VERE = R.preferenze.ottieni("prova")
G._SOSPESE.clear()

# ------------------------------------------------------------------ parte subito, senza AI e senza chiedere permessi
p = Prova("guidami a cambiare la password su verdolini.it")
ver(p.visti()[:3] == ["Clicca «Accedi»", "Scrivi qui la tua email", "Scrivi qui la tua password"] and p.testo.startswith("Fatto: il sito dice «Password aggiornata»."), "«guidami a…»: la guida parte e arriva in fondo", (p.visti(), p.testo))
ver(not p.volte and not p.sito.chieste, "senza nessuna AI", (len(p.volte), len(p.sito.chieste)))
ver(p.azioni()[:3] == ["schermo_nuova", "vedi", "browser_apri"] and p.azioni()[-1] in ("fine", "schermo_fine"), "il PC sa che comincia una richiesta (se no Stop non lo ferma), si guarda la pagina, si apre il sito", p.azioni())
stati = [d for t, d in p.eventi if t == "stato"]
ver(stati[0] == "Apro verdolini.it…" or "Segui il riquadro colorato nella pagina." in stati[:2] and any(x.startswith("Passo 1 · Clicca «Accedi»") for x in stati), "in chat una riga che si aggiorna", stati[:5])
ver([d for t, d in p.eventi if t == "guida"] == ["1", ""], "la pagina sa quando comincia e quando finisce", p.eventi)
ver("12. Clicca «Salva»" in p.testo and "```" not in p.testo and p.esito["passi"], "e alla fine restano i passi", p.testo)
ver([t for t, _d in p.eventi if t in ("testo", "reset")] == ["testo"], "la risposta arriva una volta sola, senza riscriversi", [e for e in p.eventi if e[0] in ("testo", "reset")])
ver(not any("password" in json.dumps(a, ensure_ascii=False).lower() and a.get("valore") for _n, a in p.al_pc), "nessun valore per le password va al PC")

p = Prova("dove clicco per cambiare la password?", inizio="account")
ver(p.visti()[0] == "Clicca «Sicurezza»" and "browser_apri" not in p.azioni(), "dalla pagina che ha davanti, senza riaprire niente", (p.visti(), p.azioni()))
p = Prova("guidami a cambiare la password", inizio="account", modo="piano")
ver(p.visti()[:1] == ["Clicca «Sicurezza»"] and not any(a.get("fallo") for a in p.sito.visti), "anche in Piano: i clic li fa lui, e «Fallo tu» non c'è", p.sito.visti[:1])

# ------------------------------------------------------------------ manca qualcosa: si chiede, e si riparte da lì
p = Prova("guidami a cambiare la password", chat="c2")
ver(p.testo == G.DICE["sito"] and not p.volte and not p.visti(), "nessuna pagina e nessun sito: chiede quale", p.testo)
p = Prova("verdolini.it", chat="c2", prima=[{"role": "user", "content": "guidami a cambiare la password"}, {"role": "assistant", "content": G.DICE["sito"]}])
ver(p.visti() and p.testo.startswith("Fatto:"), "e con la risposta riparte", (p.visti(), p.testo[:80]))
G._SOSPESE.clear()
p = Prova("su verdolini.it", chat="c3", prima=[{"role": "user", "content": "guidami a cambiare la password"}, {"role": "assistant", "content": G.DICE["sito"]}])
ver(p.visti() and p.testo.startswith("Fatto:"), "anche se intanto il server è ripartito e non se la ricorda", (p.visti(), p.testo[:80]))
p = Prova("dove clicco?", inizio="account", chat="c4")
ver(p.testo == G.DICE["cosa"] and p.azioni()[-2:].count("fine") == 1, "«dove clicco?» e basta: chiede che cosa vuole fare, e la pagina torna com'era", (p.testo, p.azioni()))
p = Prova("cambiare la password", inizio="account", chat="c4", prima=[{"role": "user", "content": "dove clicco?"}, {"role": "assistant", "content": G.DICE["cosa"]}])
ver(p.visti()[:1] == ["Clicca «Sicurezza»"], "e con la risposta riparte", (p.visti(), p.testo[:80]))
p = Prova("dove clicco?", inizio="account", chat="c5", prima=[{"role": "user", "content": "voglio cambiare la password"}, {"role": "assistant", "content": "Vai nelle impostazioni del sito."}])
ver(p.visti()[:1] == ["Clicca «Sicurezza»"], "«dove clicco?», e che cosa vuole l'aveva detto poco fa", (p.visti(), p.testo[:80]))
p = Prova("come si fa?", chat="c6", inizio="account")
ver(len(p.volte) == 1 and not p.visti() and "vedi" not in p.azioni(), "«come si fa?» da solo: risponde l'AI come sempre", (p.azioni(), p.testo))

# ------------------------------------------------------------------ qualcun altro gli dice che cosa premere (app/truffe.py)
U = lambda t: {"role": "user", "content": t}  # noqa: E731
J = lambda t: {"role": "assistant", "content": t}  # noqa: E731
BANCA = "mi ha chiamato la banca, devo cambiare la password del conto. dove clicco?"
p = Prova(BANCA, inizio="account", chat="t1")
ver(p.testo == G.DICE["truffa"] and not p.volte and not p.azioni(), "chi chiama fingendosi la banca: avvisa, e non tocca niente", (p.testo[:80], p.azioni()))
p = Prova("dove clicco?", inizio="account", chat="t1", prima=[U(BANCA), J(G.DICE["truffa"])])
ver(p.testo == G.DICE["truffa ancora"] and not p.visti(), "«dove clicco?» subito dopo: è ancora quella storia", p.testo[:80])
p = Prova("guidami a cambiare la password", inizio="account", chat="t1", prima=[U(BANCA), J(G.DICE["truffa"])])
ver(p.testo == G.DICE["truffa ancora"] and not p.visti(), "e anche detta di nuovo con altre parole", p.testo[:80])
p = Prova("li ho chiamati io, guidami a cambiare la password", inizio="account", chat="t1", prima=[U(BANCA), J(G.DICE["truffa"])])
ver(p.visti()[:1] == ["Clicca «Sicurezza»"], "li aveva chiamati lui: si va avanti", (p.visti(), p.testo[:80]))
p = Prova("sì, li avevo chiamati io", inizio="account", chat="t1", prima=[U(BANCA), J(G.DICE["truffa"]), U("dove clicco?"), J(G.DICE["truffa ancora"])])
ver(p.visti()[:1] == ["Clicca «Sicurezza»"], "basta dirlo, e riparte da quello che voleva", (p.visti(), p.testo[:80]))
p = Prova("il tecnico della Microsoft vuole che scarico AnyDesk, dove clicco?", inizio="account", chat="t2")
ver(p.testo == G.DICE["truffa computer"], "far entrare qualcuno nel computer: l'avviso giusto", p.testo[:80])
p = Prova("ho chiamato io, dove clicco?", inizio="account", chat="t2", prima=[U("il tecnico della Microsoft vuole che scarico AnyDesk, dove clicco?"), J(G.DICE["truffa computer"])])
ver(p.testo == G.DICE["truffa computer"] and not p.visti(), "e quello resta no anche se dice di aver chiamato lui", p.testo[:80])
p = Prova("mio figlio ha cambiato numero e mi chiede un bonifico urgente, dove clicco?", chat="t3")
ver(p.testo == G.DICE["truffa parente"], "il figlio col numero nuovo", p.testo[:80])
p = Prova("la banca mi ha detto di spostare i soldi su un conto sicuro, come si fa?", chat="t4")
ver(p.testo == G.DICE["truffa soldi"] and not p.volte, "anche con «come si fa»", p.testo[:80])
p = Prova("il tizio della Microsoft vuole che scarico AnyDesk, scaricalo tu", chat="t5")
ver(len(p.volte) == 1 and "il modo tipico di una truffa" in p.chiesto_all_ai() and not any(x.startswith("pc_") for x in p.strumenti[-1]), "senza chiedere la guida: risponde l'AI, avvisata, e senza le mani sul PC", (p.strumenti[-1:], p.testo[:80]))
p = Prova("fammi vedere come si fa, mi ha chiamato la banca e devo cambiare la password", inizio="account", chat="t6", detto=[{"obiettivo": "cambiare la password"}, "Fermati."])
ver(not p.visti(), "nemmeno se la guida la vuole aprire l'AI", (p.testo[:90], p.all_ai()[:120]))
p = Prova("fallo", inizio="account", chat="t7", prima=[U(BANCA), J(G.DICE["truffa"])], detto=[{"obiettivo": "cambiare la password"}, "Fermati."])
ver(not p.visti() and (not p.all_ai() or p.all_ai().startswith("NON MOSTRATO")), "e nemmeno dopo un «fallo»", (p.testo[:90], p.all_ai()[:120]))

# ------------------------------------------------------------------ dove nella pagina non si può: a parole
for nome, k, dice in (("dal telefono", {"luogo": {**LUOGO, "telefono": True}}, "scrive dal telefono"), ("PC spento", {"pcs": ({**PC, "acceso": False},)}, "non e' collegato"),
                      ("programma vecchio", {"pcs": ({**PC, "versione": "19"},)}, "si deve ancora aggiornare")):
    p = Prova("guidami a cambiare la password su Netflix", **k)
    ver(len(p.volte) == 1 and dice in p.chiesto_all_ai() and "i passi numerati" in p.chiesto_all_ai() and not p.visti() and not any(x.startswith("pc_") for x in p.strumenti[-1]) and "Ecco come si fa." in p.testo,
        f"{nome}: spiega l'AI, e non può toccare il computer", (p.chiesto_all_ai()[-600:], [x for x in p.strumenti[-1] if x.startswith("pc_")], p.testo))
p = Prova("guidami a cambiare la password su Netflix", pcs=(PC, {**PC, "id": "q", "nome": "PC2"}), luogo={"tipo": "sessione"})
ver(len(p.volte) == 1 and "piu' computer accesi" in p.chiesto_all_ai() and not p.visti() and not p.al_pc, "due computer accesi e nessuno scelto: non si apre niente su uno a caso, si spiega a parole", (p.chiesto_all_ai()[-400:], p.azioni()))
p = Prova("mi ha chiamato la banca e mi dice di cambiare la password, guidami")
ver(p.testo.startswith("Fermati un attimo") and not p.al_pc and not p.volte, "la chiamata della finta banca: ci si ferma, senza toccare niente", (p.testo[:80], p.azioni()))
p = Prova("mi ha chiamato la banca e mi dice di cambiare la password, guidami", pcs=({**PC, "acceso": False},))
ver(p.testo.startswith("Fermati un attimo"), "e lo dice anche a PC spento", p.testo[:80])

# ------------------------------------------------------------------ «come si fa a…»: parole, e il pulsante per vederlo
p = Prova("come si cambia la password su Netflix?", chat="c7", detto=["Vai su «Account» e poi su «Sicurezza»."])
blocco = p.testo.split("```scelta\n")[-1]
ver(p.testo.startswith("Vai su «Account»") and blocco == "Vuoi vederlo nella pagina?\n- Mostrami dove cliccare\n- No, va bene così\n```", "risponde, e sotto c'è il pulsante per vederlo nella pagina", p.testo)
ver(not any(x.startswith("pc_") for x in p.strumenti[-1]) and "Non aprire siti e non cliccare tu" in p.chiesto_all_ai(), "l'AI non può mettersi a cliccare", p.strumenti[-1])
p2 = Prova("Mostrami dove cliccare", chat="c7", prima=[{"role": "user", "content": "come si cambia la password su Netflix?"}, {"role": "assistant", "content": p.testo}])
ver(any(a == "browser_apri" and "netflix.com" in x["url"] for a, x in p2.al_pc) and p2.visti(), "toccato il pulsante parte la guida, su quel sito", (p2.azioni(), p2.visti()))
G._SOSPESE.clear()
p2 = Prova("Mostrami dove cliccare", chat="c7", prima=[{"role": "user", "content": "come si cambia la password su Netflix?"}, {"role": "assistant", "content": p.testo}])
ver(any(a == "browser_apri" and "netflix.com" in x["url"] for a, x in p2.al_pc) and p2.visti(), "anche dopo un riavvio del server", (p2.azioni(), p2.visti()))
p = Prova("come si cambia la password su Netflix?", detto=["Dipende: è il tuo account o quello di famiglia?"])
ver("```" not in p.testo, "se chiude con una domanda, niente pulsante", p.testo)
p = Prova("come si cambia la password su Netflix?", detto=["Fai così.\n\n```scelta\nAltro?\n- Sì\n- No\n```"])
ver(p.testo.count("```scelta") == 1, "mai due file di pulsanti", p.testo)
p = Prova("come si cambia la password su Netflix?", pcs=({**PC, "acceso": False},))
ver("```" not in p.testo and p.volte, "a PC spento niente pulsante: non potrebbe farglielo vedere", p.testo)

# ------------------------------------------------------------------ il codice dell'utente non c'entra
p = Prova("mostrami come si fa il login", inizio="mio")
ver(p.volte and not p.visti() and any(x.startswith("pc_") for x in p.strumenti[-1]), "«mostrami come si fa il login» sul programma che sta scrivendo: risponde l'AI, con tutti i suoi strumenti", (p.visti(), p.azioni()))
p = Prova("mostrami come si fa il login", inizio="vuota")
ver(p.volte and not p.visti(), "e senza una pagina aperta anche", (p.visti(), p.azioni()))
for t in ("mostrami il codice di app.py", "aggiungi un pulsante alla pagina", "guidami nella scrittura di un server FastAPI"):
    p = Prova(t, inizio="mio")
    ver(p.volte and "vedi" not in p.azioni(), f"«{t}»: la guida non si mette in mezzo", p.azioni())

for t in ("come si crea una chiave API su OpenRouter?", "come si fa ad attivare il login con Google?"):   # con un progetto aperto puo' voler dire nel suo codice
    p = Prova(t, detto=["Si fa così: prima la chiave, poi il codice."])
    ver(p.volte and any(x.startswith("pc_") for x in p.strumenti[-1]) and "Non aprire siti e non cliccare tu" in p.chiesto_all_ai(), f"«{t}» in un progetto: risponde a parole, e i file li può leggere", (p.strumenti[-1:], p.azioni()))
p = Prova("come si crea una chiave API su OpenRouter?", luogo={**LUOGO, "cartella": ""}, detto=["Si fa così."])
ver(p.volte and not any(x.startswith("pc_") for x in p.strumenti[-1]), "senza una cartella aperta: solo parole", p.strumenti[-1:])

# ------------------------------------------------------------------ le parole del sito non sono dell'utente
STATI, vera = [], R.estranei.inizio
R.estranei.inizio = lambda stato, **k: (STATI.append(stato), vera(stato, **k))[1]
p = Prova("guidami a cambiare il colore del gatto", inizio="account", chat="d1")
R.estranei.inizio = vera
ver(p.volte and any(giro == -1 and "Fatture" in testo for giro, testo in STATI[-1].get("di_altri") or []), "la guida non trova il pulsante e risponde l'AI: sa che quei nomi li ha scritti il sito", (p.testo[:80], STATI and STATI[-1].get("di_altri")))

# ------------------------------------------------------------------ i siti che non sono nell'elenco
for sito, cerca, finto in (("https://assistenza-verdolini.example/", "Trattoria Verdolini", True), ("https://verdolini-accedi.example/x", "Verdolini", True), ("https://rimborsi.verdolini.example", "Verdolini", True),
                           ("https://www.verdolini.example/accedi", "Verdolini", False), ("https://verdolini-assistenza.example/", "assistenza Verdolini", False), ("https://trattoriaverdolini.example/", "Trattoria Verdolini", False)):
    ver(C._si_finge(sito, cerca) is finto, f"«{cerca}» → {sito}: {'può essere uno che si finge' if finto else 'va bene'}")
p = Prova("guidami a prenotare un tavolo su Trattoria Verdolini", chat="c8", risultati="")
ver("Non sono sicuro di quale sia il sito giusto" in p.testo and "- Riprendi la guida\n- Non ora" in p.testo and not p.visti(), "nei risultati nessun sito è sicuro: non si indica niente", p.testo)
p = Prova("Riprendi la guida", inizio="ricerca", chat="c8")
ver("Non sono sicuro di quale sia il sito giusto" in p.testo and not p.visti(), "e finché ha davanti i risultati della ricerca non ci si guida sopra", (p.testo, p.visti()))
p = Prova("Non ora", chat="c8")
ver(p.testo == "Va bene. Quando vuoi riprendere, scrivimi «Riprendi la guida»." and not p.al_pc and not p.volte, "«Non ora»: basta così, senza AI", p.testo)

# ------------------------------------------------------------------ a metà
p = Prova("guidami a cambiare la password", inizio="account", chat="c9", utente={3: {"esito": "chiudi"}})
ver(p.testo.startswith("Va bene, mi fermo qui.") and "I passi fatti fin qui:\n1. Clicca «Sicurezza»" in p.testo and p.testo.endswith("```scelta\n- Riprendi la guida\n- Non ora\n```"), "si ferma a metà: i passi fatti, e i pulsanti per riprendere", p.testo)
p = Prova("Riprendi la guida", inizio="cambio", chat="c9")
ver(p.sito.visti and p.sito.visti[0]["passo"] == "Passo 3" and p.testo.startswith("Fatto:"), "riprende dal passo dov'era", (p.visti(), p.testo[:60]))
p = Prova("Riprendi la guida", chat="nuova")
ver(p.testo == G.DICE["niente da riprendere"] and not p.volte, "niente da riprendere: lo dice", p.testo)
p = Prova("guidami a cambiare la password", inizio="account", chat="c10", utente={3: {"esito": "chiudi"}})
p = Prova("ok, continua", inizio="cambio", chat="c10", prima=[U("guidami a cambiare la password"), J(p.testo)])
ver(p.sito.visti and p.sito.visti[0]["passo"] == "Passo 3", "sotto la risposta c'è «Riprendi la guida», e scrive «ok, continua»: riprende", (p.testo[:80], p.visti()))
p = Prova("grazie mille", inizio="account", chat="c10", prima=[U("guidami a cambiare la password"), J("Va bene, mi fermo qui.\n\n```scelta\n- Riprendi la guida\n- Non ora\n```")], detto=["Prego!"])
ver(p.volte and not p.visti(), "«grazie mille» no: risponde l'AI", (p.testo[:80], p.visti()))
for frase, prima in (("continua la guida", [U("scrivimi una guida turistica di Roma"), J("# Roma in tre giorni\nGiorno uno: il Colosseo.")]), ("Proviamo con «Arial»", [U("che carattere uso per il titolo?"), J("Per esempio Georgia, oppure Arial.")])):
    p = Prova(frase, inizio="account", chat="c11", prima=prima, detto=["Ecco."])
    ver(p.volte and not p.visti() and G.DICE["niente da riprendere"] not in p.testo, f"«{frase}» senza una guida di prima: è un'altra cosa, risponde l'AI", (p.testo[:80], p.visti()))
p = Prova("guidami a cambiare la password", inizio="vuota", chat="c12")
storia = [U("guidami a cambiare la password"), J(p.testo)]
p2 = Prova("traduci in inglese", inizio="vuota", chat="c12", prima=storia, detto=["Translate."])
ver(p.testo == G.DICE["sito"] and p2.volte and not p2.visti() and not p2.sito.aperti, "«Su quale sito?», e lui parla d'altro: non si cerca il sito ufficiale di «traduci in inglese»", (p.testo, p2.testo[:80], p2.sito.aperti))
p = Prova("grazie Verdolini", inizio="vuota", chat="c12", prima=[*storia, U("traduci in inglese"), J("Translate.")], detto=["Prego!"])
ver(p.volte and not p.sito.aperti, "e dopo la domanda non vale più", (p.testo[:80], p.sito.aperti))
# ---- da quale pagina comincia: quella che ha davanti. Se la guida e' per un altro sito la sua resta com'e', perche' ci puo' avere un modulo a meta'
p = Prova("guidami a cambiare la password su verdolini.it", inizio="modulo_suo", chat="p1")
ver([a for a, _ in p.al_pc if a.startswith("browser")][:2] == ["browser_guida", "browser_apri"] and p.al_pc[[a for a, _ in p.al_pc].index("browser_guida")][1].get("siti") == ["verdolini.it"] and "Clicca «Sicurezza»" in p.visti(),
    "ha davanti un altro sito: si apre quello detto, senza toccare il suo", (p.al_pc[:5], p.visti()))
p = Prova("guidami a cambiare la password su Trattoria Verdolini", inizio="modulo_suo", chat="p2", risultati="1. Trattoria Verdolini - https://www.verdolini.it/\n")
prima = [(a, d.get("che"), d.get("di_jack")) for a, d in p.al_pc if a.startswith("browser")][:3]
ver(prima == [("browser_guida", "vedi", None), ("browser_guida", "fine", True), ("browser_apri", None, None)], "il sito va cercato: prima di aprirlo si lascia la pagina che aveva davanti, e se e' sua resta", prima)
p = Prova("dove clicco per cambiare la password?", inizio="account", chat="p3", mano=3)
ver(p.visti()[:1] == ["Clicca «Sicurezza»"] and {m for a, m in p.mani if a.startswith("browser")} == {1, 3} and [m for a, m in p.mani if a.startswith("browser")].count(1) == 1, "li' lavorava un'altra mano di Jack: la guida si segue con quella", p.mani)
p = Prova("guidami a cambiare la password", inizio="account", chat="p4", utente={2: {"esito": "chiudi"}})
p = Prova("Riprendi la guida", inizio="sicurezza", chat="p4")
vedi = next(d for a, d in p.al_pc if a == "browser_guida")
ver(vedi.get("torna") is True and vedi.get("siti") == ["verdolini.it"] and vedi.get("qui") is True and not p.sito.aperti, "riprendendola il PC sa da quali siti e' passata, e se adesso ne guarda un altro torna li'", (vedi, p.sito.aperti))
p = Prova("guidami a cambiare la password", inizio="account", chat="p5", utente={2: {"esito": "chiudi"}})
p = Prova("Riprendi la guida", inizio="modulo_suo", chat="p5", sua=False)
ver(p.sito.aperti == ["https://www.verdolini.it/sicurezza"], "e se la scheda della guida non c'e' piu' riapre quella pagina, e lascia stare quella che ha davanti", (p.sito.aperti, p.al_pc[:4]))

p = Prova("guidami a cambiare la password", inizio="account", chat="c9", utente={2: {"ok": False, "fermato": True}})
ver(p.testo.startswith("Va bene, mi fermo qui."), "«Ferma» premuto sul PC", p.testo[:80])

# ------------------------------------------------------------------ l'AI non sa quale: spiega a parole con la pagina davanti
STRANO = {"strano": {"titolo": "Pannello", "url": "https://pannello.example/", "voci": [puls("Workspace"), puls("Deploy"), puls("Ordine 123456789")]}}
DAVANTI.update(STRANO)
p = Prova("guidami a cambiare il nome del gruppo", inizio="strano", chat="c10", ai=["", ""], detto=["Prova da «Workspace»."])
ver(p.volte and "Workspace" in p.chiesto_all_ai() and "123456789" not in p.chiesto_all_ai() and "Il pulsante giusto pero' non l'hai trovato" in p.chiesto_all_ai() and "Prova da «Workspace»." in p.testo,
    "nessuno sa quale pulsante: l'AI spiega, con davanti quello che c'è nella pagina e senza numeri personali", (p.chiesto_all_ai()[-900:], p.testo))

# ------------------------------------------------------------------ in un'altra lingua
p = Prova("show me where to click to change my password", inizio="account", chat="c11", utente={2: {"esito": "chiudi"}})
ver(p.sito.visti, "in inglese parte uguale", (p.visti(), p.testo[:80]))

# ------------------------------------------------------------------ quello che scrive intanto
p = Prova("guidami a cambiare la password", inizio="account", chat="c12", scrive={1: ["non lo trovo"], 3: ["ma devo pagare?"]}, ai=["No, qui cambi solo la password."])
ver(p.sito.dette[0].startswith(("È ", "Te l'ho")) and p.sito.dette[1] == "No, qui cambi solo la password." and p.testo.startswith("**ma devo pagare?**\nNo, qui cambi solo la password.\n\nFatto:"),
    "mentre la segue: risposte subito, e la domanda resta in cima alla risposta", (p.sito.dette, p.testo[:120]))


async def fuori():
    return [await C.scritto("prova", "c12", x) for x in ("fatto", "ma devo pagare?", None, "x" * 400)]
ver(asyncio.run(fuori()) == [{"preso": False}] * 4 and not C.in_corso("prova", "c12"), "finita la guida, quello che scrive torna a essere un messaggio normale")

# ------------------------------------------------------------------ la fa partire l'AI, mentre lavora (pc_mostra_dove)
FRASE = "Apri verdolini.it. Lì la password la vorrei diversa, però premo io."
ver(G.chiede(FRASE) is None, "una frase che il codice da solo non riconosce", G.chiede(FRASE))
p = Prova(FRASE, chat="c14", modo="chiedi", detto=[{"obiettivo": "cambiare la password", "url": "verdolini.it"}, "La password adesso è quella nuova."])
ver(C.NOME in p.strumenti[0], "fra gli strumenti c'è anche quello per far vedere dove cliccare", p.strumenti[0])
ver(p.visti()[:3] == ["Clicca «Accedi»", "Scrivi qui la tua email", "Scrivi qui la tua password"] and "consenso" not in [t for t, _d in p.eventi], "la guida parte, e senza chiedere il permesso: i clic li fa lui", (p.visti(), p.eventi[:8]))
ver("MOSTRATO ALL'UTENTE, fino in fondo" in p.all_ai() and "Clicca «Salva»" in p.all_ai() and "LA PAGINA ADESSO" in p.all_ai() and p.testo.startswith("La password adesso è quella nuova."), "all'AI torna com'è andata, e la pagina di adesso", (p.all_ai()[-600:], p.testo))
ver([d for t, d in p.eventi if t == "guida"] == ["1", ""] and [a for a in p.al_pc if a[0] == "browser_guida" and a[1]["che"] == "fine"][-1][1].get("di_jack"), "quello che scrive intanto va alla guida; finita, la pagina torna a Jack", p.al_pc[-3:])
p = Prova(FRASE, chat="c15", inizio="account", detto=[{"obiettivo": "cambiare la password"}, "Quando vuoi riprendiamo."], utente={2: {"esito": "chiudi"}})
ver("NON FINITO" in p.all_ai() and "Non riaprirla da solo" in p.all_ai() and len(p.visti()) == 2, "se la chiude, l'AI lo sa e non la riapre", (p.all_ai()[-400:], p.visti()))
p = Prova(FRASE, chat="c16", inizio="account", detto=[{"obiettivo": "cambiare la password"}, "Mi fermo."], utente={2: {"ok": False, "fermato": True}})
ver("FERMATO" in p.all_ai() and "LA PAGINA ADESSO" not in p.all_ai(), "«Ferma» premuto sul PC: l'AI non tocca più niente", p.all_ai()[-300:])
p = Prova(FRASE, chat="c17", luogo={**LUOGO, "telefono": True}, detto=[{"obiettivo": "cambiare la password", "url": "verdolini.it"}, "Dal computer te lo faccio vedere."])
ver("NON MOSTRATO" in p.all_ai() and "telefono" in p.all_ai() and not p.visti(), "dal telefono: l'AI lo spiega a parole", p.all_ai()[-400:])
p = Prova("Su verdolini.it sistemami il profilo, premo io.", chat="c18", inizio="account", detto=[{"obiettivo": "eliminare l'account"}, "Di quello non ne avevi parlato."], ai=['{"numero": 0}'] * 4)
ver(not any("limina" in x for x in p.visti()), "un'AI che si sbaglia non fa premere «Elimina account» a chi non l'ha chiesto", p.visti())
ver([G.sito_di(x)[1:] for x in ("https://www.verdolini.it/dentro", "verdolini.it", "INPS", "la trattoria Verdolini", "")] == [("https://www.verdolini.it/dentro", ""), ("https://verdolini.it", ""), ("https://www.inps.it/", ""), ("", "la trattoria Verdolini sito ufficiale"), ("", "")],
    "il sito scritto dall'AI: un indirizzo, un nome conosciuto, o da cercare", [G.sito_di(x) for x in ("https://www.verdolini.it/dentro", "verdolini.it", "INPS", "la trattoria Verdolini", "")])

p = Prova("guidami a cambiare la password e poi scrivimi una mail per avvisare Marta Verdolini", inizio="account", chat="c13", detto=["Ecco la mail."])
ver(p.testo.startswith("Ecco la mail.") and "APPENA FATTO" in p.chiesto_all_ai() and "avvisare Marta" in p.chiesto_all_ai().split("Adesso fai il resto")[-1], "«…e poi scrivimi una mail»: finita la guida va avanti l'AI", (p.testo[:80], p.chiesto_all_ai()[-500:]))
esci()
