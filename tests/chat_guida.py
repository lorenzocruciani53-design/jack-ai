"""Una richiesta intera in Jack Code per le prove della guida (test_guida_chat.py, test_guida_jack.py): dal messaggio dell'utente alla risposta, con PC, sito e AI finti. Niente browser, niente rete."""
from richiesta_intera import R, _senza_rete, collegamento_pc, esci, ver  # vuota le chiavi: va per primo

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

    def __init__(self, testo, inizio="", detto=("Ecco come si fa.",), prima=(), pcs=(PC,), modo="auto", chat="c1", prefs=None, luogo=LUOGO, risultati="", pagine=None, apri="inizio", permesso=True, come_il_pc=False, **altro):
        self.come_il_pc = come_il_pc
        self.sito, self.al_pc, self.eventi, self.volte, self.strumenti, self.risultati = Sito({**DAVANTI, **(pagine or {})}, inizio, apri=apri, **altro), [], [], [], [], risultati
        self.permesso, self.chiesti = permesso, []   # che cosa risponde alla scheda «Jack usa il PC», e quante volte gliel'hanno chiesto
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
                if come_il_pc:
                    return {"ok": True, "testo": self._intera()}
                return {"ok": True, "testo": f"Browser di Jack, mano 1: «Verdolini» ({a['url'] if '://' in a['url'] else f"https://{a['url']}/"}). Usa questi numeri" + ("\nTOCCA ALL'UTENTE: il sito chiede una verifica «non sono un robot»." if self.sito.pagina()["robot"] else "")}
            if azione in ("browser_clicca", "browser_scrivi"):
                p = G.Passo(fai="scrivi" if azione == "browser_scrivi" else "clicca", numero=a.get("numero") or 0, nome=a.get("nome") or "", valore=a.get("testo") or "", invio=bool(a.get("invio")))
                self.sito.fatti.append(p.nome)
                r = self.sito._fa({"numero": p.numero, "nome": p.nome, "fai": p.fai, "invio": p.invio}, -1)
                if not r.get("ok"):
                    return {"ok": False, "errore": r["errore"]}
                if p.fai == "scrivi":
                    self.sito.scritti[p.nome] = p.valore
                return {"ok": True, "testo": self._intera() if come_il_pc else self._testa() + "Fatto. " + " ".join(f"{c}." for c in r.get("cambi") or ())}
            if azione == "browser_copia":   # la chiave resta sul PC: qui arrivano solo da dove viene e quanto e' lunga
                return {"ok": True, "copiato": {"da": G.rischi.casa(self.sito.pagina()["url"]), "lungo": 40}, "testo": self._testa() + "Copiata: 40 caratteri, li tiene il PC."}
            if azione == "browser_incolla":
                self.sito.scritti[a.get("nome") or ""] = "(la chiave copiata)"
                return {"ok": True, "testo": self._testa() + "incollato: il campo adesso ha 40 caratteri. " + (self._intera() if come_il_pc else "")}
            if azione == "browser_leggi":
                return {"ok": True, "testo": self._testa() + self.sito.pagina().get("testo", "")}
            if azione == "browser_elementi":
                return {"ok": True, "testo": self._intera(str(a.get("cerca") or "")) if come_il_pc else self._testa() + self.sito.elenco(str(a.get("cerca") or ""))}
            return {"ok": True, "testo": "fatto"}

        async def consenso(utente, chiave, avvisa, dettagli, sempre_in=""):
            self.chiesti.append(dettagli.get("tipo"))
            return self.permesso

        async def modello(messages, model, tools=None, **k):
            self.volte.append([dict(m) for m in messages])
            self.strumenti.append([t["function"]["name"] for t in tools or []])
            ora = coda.pop(0) if coda else "Ecco."
            if isinstance(ora, dict):   # l'AI chiama lo strumento della guida
                ora = (C.NOME, ora)
            detto_intanto = ora[0] if isinstance(ora, tuple) and len(ora) == 3 else ""   # (quello che scrive, lo strumento, i dati)
            ora = ora[1:] if detto_intanto else ora
            if isinstance(ora, tuple):   # o un altro
                return {"choices": [{"message": {"role": "assistant", "content": detto_intanto, "tool_calls": [{"id": f"t{len(self.volte)}", "type": "function", "function": {"name": ora[0], "arguments": json.dumps(ora[1])}}]}}]}
            return {"choices": [{"message": {"role": "assistant", "content": ora}}]}

        async def riga(messaggi, *a, **k):
            return await self.sito.ai(messaggi)

        collegamento_pc.chiedi, R._chiama_con_riserve, R._una_riga, R._pc_dell_utente = chiedi, modello, riga, lambda u: [dict(p) for p in pcs]
        collegamento_pc.chiedi_consenso = consenso
        R.preferenze.ottieni = lambda u: {**VERE, **(prefs or {})}

        async def tutto():
            R._EVENTI.set(lambda tipo, dato="": self.eventi.append((tipo, dato)))
            crediti.TIPO.set("code")
            return await R.chat_completion([dict(m) for m in prima], testo, username="prova", conv_id_corrente=chat, progetto_codice="pr", modo_code=modo, luogo_pc=luogo)
        t0, a_posto = time.perf_counter(), _senza_rete()   # nemmeno la ricerca che l'app fa da sola: quella non passa da socket
        try:
            self.esito = asyncio.run(asyncio.wait_for(tutto(), 40))
        finally:
            a_posto()
        self.tempo = time.perf_counter() - t0
        if "--tempi" in sys.argv:
            print(f"     {self.tempo:5.1f} s  {testo[:70]}")
        self.testo = self.esito["reply"]

    def _testa(self):
        """La prima riga, come la scrive il PC."""
        p = self.sito.pagina()
        return f"Browser di Jack, mano {self.sito.mano}: «{p['titolo']}» ({p['url']})\n"

    def _intera(self, cerca=""):
        """La pagina con le sue righe, come la scrive il PC (pc_browser._mostra)."""
        p = self.sito.pagina()
        fine = ("\nATTENZIONE, E' UNA TRUFFA: questa pagina finge un controllo e fa aprire i comandi del computer." if p["trappola"] else
                "\nTOCCA ALL'UTENTE: il sito chiede una verifica «non sono un robot». Non provare a risolverla: chiedi all'utente di farla lui e di dirti quando ha fatto." if p["verifica"] > 1 else
                "\n(C'è una casella «non sono un robot»: se serve per andare avanti, la spunta l'utente.)" if p["verifica"] else "")
        return self._testa().rstrip("\n") + ". Per cliccare usa pc_browser_clicca con mano, numero e nome:\n" + (f"(Davanti c'e' «{p['davanti']}»: qui sotto c'e' quello che si puo' toccare adesso.)\n" if p["davanti"] else "") + (self.sito.elenco(cerca) or "Non trovo niente da cliccare: prova pc_browser_leggi.") + fine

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
