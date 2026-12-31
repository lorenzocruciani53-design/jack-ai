"""Un sito finto per le prove della guida (test_guida.py, test_guida_chat.py): pagine fatte di cose da toccare, e un utente che fa quello che gli si indica.
Chi lo importa vuota prima le chiavi."""
import asyncio
import json
import re
from dataclasses import replace

from app import guida as G, lingue, pc_pagina, rischi

G.RIGUARDA = .05   # meno di 16 millesimi per Windows e' subito


def cosa(t, n, s="", **altro):
    return {"t": t, "n": n, "s": s, **altro}


def link(n, s="", **k):
    return cosa("link", n, s, **k)


def puls(n, s="", **k):
    return cosa("pulsante", n, s, **k)


def campo(n, s="", **k):
    return cosa("campo di testo", n, s, **k)


class Sito:
    """Pagine fatte di cose da toccare, e un utente che fa quello che gli si indica (o altro: «utente» dice che cosa, passo per passo).
    scrive: {passo: [quello che scrive in chat mentre quel passo aspetta]}; le risposte finiscono in «dette».
    mano: di quale mano di Jack e' la pagina che ha davanti. sua: a riprendere una guida, la scheda dov'era c'e' ancora."""

    def __init__(self, pagine, inizio, ai=(), utente=None, apri="", scrive=None, mentre=None, mentre_apre="", perse=None, mano=1, sua=True):
        self.mano, self.sua = mano, sua
        self.scrive, self.dette, self.parola, self.aspetta = dict(scrive or {}), [], None, False
        self.mentre, self.mentre_apre = dict(mentre or {}), mentre_apre   # quello che scrive mentre l'AI pensa alla scelta n (da 1), o mentre si apre il sito: nella pagina non c'e' un passo che aspetta
        self.pagine, self.adesso, self.risposte, self.utente, self.apre = pagine, inizio, list(ai), dict(utente or {}), apri
        self.visti, self.usati, self.chieste, self.aperti, self.fatti, self.riempiti, self.righe = [], [], [], [], [], set(), []
        self.ora, self.poi, self.spuntate, self.dopo, self.lette = None, [], {}, {}, {}
        self.scritti = {}   # quello che ha scritto Jack, campo per campo
        self.letture, self.perse = 0, dict(perse or {})   # {n: quello che risponde alla lettura n, invece della pagina}

    # la pagina com'e' adesso
    def pagina(self):
        p = self.pagine[self.adesso]
        voci = {}
        self.indirizzi = {}
        for i, v in enumerate([*p["voci"], *(p.get("dopo", ()) if self.lette.get(self.adesso) else ()), *(p.get("tardi", ()) if self.lette.get(self.adesso, 0) > 1 else ())], 1):   # le voci che arrivano dopo: «dopo» quando la pagina si riguarda, «tardi» la seconda volta
            v = dict(v)
            if (self.adesso, v["n"], i) in self.riempiti:
                v["s"] = ", ".join(x for x in (v["s"].replace("obbligatorio", "").strip(", "), "gia' riempito") if x)
            v["s"] = self.spuntate.get((self.adesso, v["n"]), v["s"])
            self.indirizzi[str(i)] = v.pop("va", None)   # dove porta un link il PC a una guida non lo dice (pc_guida.pagina): con gli indirizzi qui dentro, le prove erano verdi e dal vero le sezioni non si aprivano mai (30/12/2026)
            voci[str(i)] = v
        return {"titolo": p.get("titolo", self.adesso), "url": p.get("url", f"https://www.verdolini.it/{self.adesso}"), "davanti": p.get("davanti", ""), "avvisi": p.get("avvisi", []), "verifica": p.get("verifica", 0),
                "capo": p.get("capo", ""), "lingua": p.get("lingua", ""), "titoli": p.get("titoli", []), "robot": p.get("robot", False), "cookie": p.get("cookie", False), "robot_dice": p.get("robot_dice", ""), "trappola": p.get("trappola", False), "carta": p.get("carta", False), "davanti_dice": p.get("davanti_dice", ""), "coperte": p.get("coperte", 0),
                "chiuse": [[*(n if isinstance(n, tuple) else [n])][:1] + [next(int(i) for i, v in voci.items() if v["n"] == da)] + [*(n[1:] if isinstance(n, tuple) else [])] for da, dentro in p.get("chiuse", {}).items() for n in dentro],   # {pulsante: [le voci del suo menu chiuso, o (voce, pagina dove porta)]}
                "lontane": {str(1000 + i): dict(v) for i, v in enumerate(p.get("lontane", []), 1)}, "elenco": "", "altri": 0, "pc": p.get("pc", []), "voci": voci, "testo": p.get("testo", ""), "tela": p.get("tela", False), "pdf": False}

    def elenco(self, cerca=""):
        """Le righe di pc_browser_elementi, scritte come le scrive il PC: dove porta un link si legge solo cercando una parola."""
        return "\n".join(pc_pagina.riga(int(n), {**v, **({"u": u} if cerca and (u := self.indirizzi.get(n)) else {})}) for n, v in self.pagina()["voci"].items() if G.piano(cerca) in G.piano(v["n"]))

    def svuota(self, pagina, nome):
        """Il sito ha cancellato quello che c'era scritto."""
        self.riempiti = {x for x in self.riempiti if x[:2] != (pagina, nome)}

    def _nome(self, a):
        voci = {**(p := self.pagina())["voci"], **p["lontane"]}
        if a.get("numero") and (v := voci.get(str(a["numero"]))) and (not a.get("nome") or v["n"] == a["nome"]):
            return v["n"]
        return next((v["n"] for v in voci.values() if v["n"] == a.get("nome")), None)

    async def usa(self, che, **a):
        await asyncio.sleep(0)
        self.usati.append((che, a))
        if che == "vedi":
            self.letture += 1
            if self.letture in self.perse:   # il collegamento col PC e' caduto un momento
                return dict(self.perse[self.letture])
            if a.get("siti") and self.adesso and not (a.get("torna") and self.sua) and rischi.casa(self.pagina()["url"]) not in a["siti"]:   # come sul PC: e' per un altro sito, e qui non si tocca niente
                return {"ok": True, "esito": "altrove", "mano": self.mano}
            self.lette[self.adesso] = self.lette.get(self.adesso, 0) + 1
            return {"ok": True, "esito": "vista", "pagina": self.pagina(), "mano": self.mano} if self.adesso else {"ok": False, "errore": "La finestra della mano 1 non è aperta"}
        if che == "detto":
            if not self.aspetta:
                return {"ok": True, "esito": "niente"}
            self.parola = a["parola"]
        if che != "passo":
            return {"ok": True, "esito": che}
        if a.get("ancora"):
            a, self.ora = self.ora or a, None
        self.visti.append(a)
        self.aspetta = True
        for frase in self.scrive.pop(len(self.visti), ()):   # il passo aspetta, e intanto lui scrive in chat
            self.dette.append(await self.g.detto(frase))
        self.aspetta = False
        if self.parola and (parola := self.parola) and not (setattr(self, "parola", None)) and parola != "fatto":
            return {"ok": True, "esito": parola, "altra": False, "cambi": [], "pagina": self.pagina()}
        return self._fa(a, len(self.visti))

    def _fa(self, a, quale):
        fa = self.utente.pop(quale, None)
        if callable(fa):
            fa = fa(a)
        if isinstance(fa, dict):
            if fa.get("va"):
                self.adesso = fa.pop("va")
            return {"ok": True, "altra": False, "cambi": [], "pagina": self.pagina(), **fa}
        if a.get("numeri") or a["fai"] == "tu":
            va = self.pagine[self.adesso]["va"].get("*", self.adesso)
            self.adesso, cambi = va if isinstance(va, tuple) else (va, [])
            return {"ok": True, "esito": "fatto", "altra": True, "cambi": cambi, "pagina": self.pagina()}
        nome = self._nome(a)
        if nome is None and a["fai"] != "guarda":
            return {"ok": False, "errore": "La pagina è cambiata e quella cosa non c'è più."}
        prima, cambi = self.adesso, []
        if a["fai"] in ("scrivi", "scegli"):
            stessi = [int(i) for i, v in self.pagina()["voci"].items() if v["n"] == nome]   # due campi «Password»: si riempie quello indicato, non tutti e due
            self.riempiti.add((self.adesso, nome, a["numero"] if a.get("numero") in stessi else stessi[0] if stessi else 0))
        if a["fai"] == "spunta":
            self.spuntate[self.adesso, nome] = "non spuntata" if a.get("valore") == "no" else "spuntata"
        porte = self.pagine[self.adesso].get("va", {})   # {nome: la pagina dove porta}; «*» = tutte le altre cose da premere
        va = porte.get(nome, porte.get("*")) if a["fai"] not in ("scrivi",) or a.get("invio") else None
        if callable(va):
            va = va(self)
        if isinstance(va, tuple):
            va, cambi = va
        self.adesso = va or self.adesso
        altra, pagina = self.adesso != prima and not self.pagine[self.adesso].get("stessa"), self.pagina()
        r = {"ok": True, "esito": "fatto", "altra": altra, "cambi": cambi, "pagina": pagina, **({"scaricato": self.pagine[prima]["scarica"][nome]} if nome in self.pagine[prima].get("scarica", {}) else {})}
        if a["fai"] == "clicca" and self.adesso == prima and not cambi and not r.get("scaricato"):
            return {**r, "vuoto": True}
        poi = a.get("poi") or []
        for i, p in enumerate(poi, 1):   # come sul PC: il primo dei passi gia' scritti, se in questa pagina ce n'e' uno solo che si chiama cosi'
            stessi = [v for v in pagina["voci"].values() if v["n"].lower() == p["nome"].lower() and "spento" not in v["s"]]
            if len(stessi) != 1:
                break
            if p["fai"] == "scrivi" and "gia' riempito" in stessi[0]["s"]:
                continue
            self.ora = {**p, "poi": poi[i:]}
            return {**r, "avanti": i}
        return r

    async def apri(self, dove):
        self.aperti.append(dove)
        if self.mentre_apre:
            frase, self.mentre_apre = self.mentre_apre, ""
            self.dette.append(await self.g.detto(frase))
            await asyncio.sleep(.05)
        trovata = next((k for k, p in self.pagine.items() if p.get("url", f"https://www.verdolini.it/{k}") == dove), "")
        self.adesso = trovata or (self.apre if self.apre and dove not in self.pagine else self.adesso)
        return ""

    async def fallo(self, p):
        self.fatti.append(p.nome)
        if p.fai in ("scrivi", "scegli"):
            self.scritti[p.nome] = p.valore
        r = self._fa({"numero": p.numero, "nome": p.nome, "fai": p.fai, "invio": p.invio, "valore": p.valore}, -1)
        self.g.mani.visto.update(cambi=r.get("cambi") or [], **({"scaricato": r["scaricato"]} if r.get("scaricato") else {}))
        return "" if r.get("ok") else r["errore"]

    async def ai(self, messaggi):
        self.chieste.append(messaggi)
        if frase := self.mentre.pop(len(self.chieste), None):
            self.dette.append(await self.g.detto(frase))
            await asyncio.sleep(.05)
        r = self.risposte.pop(0) if self.risposte else ""
        r = r(messaggi[1]["content"]) if callable(r) else r
        return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)

    def guida(self, testo, lingua="it", da_solo=False, **altro):
        """da_solo: i passi che puo' fare li fa Jack («guidami a…»). Se no la guida di sempre: li fa l'utente («dove clicco per…»)."""
        r = replace(testo if isinstance(testo, G.Richiesta) else G.chiede(testo), fa_jack=da_solo)
        mani = G.Mani(self.usa, self.apri, self.fallo, self.ai, self.righe.append, lambda frase, *v: lingue.tr(lingua, frase, *v))
        self.g = G.Guida(mani, r, lingua, ("prova", "c"), **altro)
        self.fine = asyncio.run(asyncio.wait_for(self.g.fai(), 20))
        return self.fine

    def grandi(self):
        return [a.get("testo") for a in self.visti]


def scegli(nome, **altro):
    """L'AI che sceglie quella cosa, col numero che ha nell'elenco."""
    def r(domanda):
        n = next((x.split(".")[0] for x in re.split(r"ELENCO[^\n]*:\n", domanda)[-1].splitlines() if x.split(". ", 1)[-1].startswith(nome)), "0")
        return {"numero": int(n), "nome": nome, "perche": "", "poi": [], "sicuro": True, **altro}
    return r


MENU = [link("Home"), link("Assistenza"), link("Chi siamo")]
NEGOZIO = {
    "inizio": {"titolo": "Verdolini", "voci": [*MENU, link("Prezzi"), puls("Accedi", dove="in alto a destra")], "va": {"Accedi": "accesso", "Prezzi": "prezzi"}},
    "prezzi": {"titolo": "Prezzi - Verdolini", "voci": [link("Home"), puls("Abbonati ora")]},
    "accesso": {"titolo": "Accedi", "url": "https://www.verdolini.it/login", "voci": [campo("Email", a="email"), campo("Password", p=True, a="current-password"), puls("Accedi"), link("Password dimenticata?"), link("Registrati")],
                "va": {"Accedi": "dentro", "Password dimenticata?": "recupero", "Registrati": "iscrizione"}},
    "recupero": {"titolo": "Recupera la password", "url": "https://www.verdolini.it/recupera", "voci": [campo("Email", a="email"), puls("Invia")], "va": {"Invia": ("recupero", ["si legge in piu': «Ti abbiamo inviato un link per reimpostare la password»"])}},
    "iscrizione": {"titolo": "Registrati", "url": "https://www.verdolini.it/registrati", "va": {"Crea account": ("dentro", ["la pagina avvisa: «Account creato con successo»"])},
                   "voci": [campo("Nome", "obbligatorio", a="given-name"), campo("Email", "obbligatorio", a="email"), campo("Password", p=True, a="new-password"), campo("Conferma password", p=True, a="new-password"),
                            cosa("casella", "Accetto i termini e le condizioni", "non spuntata, obbligatorio"), puls("Continua con Google"), puls("Crea account")]},
    "dentro": {"titolo": "Verdolini", "voci": [*MENU, puls("Open user menu", icona=True, dove="in alto a destra")], "va": {"Open user menu": "menu"}},
    "menu": {"titolo": "Verdolini", "stessa": True, "url": "https://www.verdolini.it/dentro", "voci": [*MENU, puls("Open user menu", "aperto", icona=True), cosa("voce di menu", "Il mio account"), cosa("voce di menu", "Esci")], "va": {"Il mio account": "account"}},
    "account": {"titolo": "Il mio account", "voci": [link("Sicurezza"), link("Fatture"), link("Il mio abbonamento"), link("Esci")], "va": {"Sicurezza": "sicurezza", "Fatture": "fatture", "Il mio abbonamento": "abbonamento"}},
    "fatture": {"titolo": "Le tue fatture | Verdolini", "voci": [link("Scarica", g="Fattura di marzo"), link("Scarica", g="Fattura di aprile"), link("Esci")]},
    "sicurezza": {"titolo": "Sicurezza", "voci": [puls("Cambia password"), link("Esci")], "va": {"Cambia password": "cambio"}},
    "cambio": {"titolo": "Cambia password", "voci": [campo("Password attuale", "obbligatorio", p=True), campo("Nuova password", "obbligatorio", p=True), campo("Conferma nuova password", "obbligatorio", p=True), puls("Salva"), link("Esci")],
               "va": {"Salva": ("cambio", ["la pagina avvisa: «Password aggiornata»"])}},
    "abbonamento": {"titolo": "Il mio abbonamento", "voci": [puls("Disdici abbonamento"), puls("Passa a Pro"), link("Esci")], "va": {"Disdici abbonamento": ("abbonamento", ["si legge in piu': «Il tuo abbonamento è stato disdetto»"])}},
}
