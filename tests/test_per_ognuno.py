"""La stessa cosa per tante voci, in una chiamata (app/per_ognuno.py, 25/12/2026): leggere tutte le pagine di un elenco, registrare tante righe nello stesso modulo.
Senza AI, con un sito e un programma finti: i gesti passano dalle strade vere, coi permessi e i controlli di sempre."""
import os
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="")
os.environ.setdefault("SECRET_KEY", "prova")

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router as R, collegamento_pc, controllo_finale, fine_lavoro as F, gia_concluso, per_ognuno as O, ragionamento  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:1500]}")


async def si(*a, **k):
    return ""


async def niente(*a, **k):
    return None


R._conferma_messaggio, R._al_via, collegamento_pc.consenti = si, niente, niente


def stato(finto, chiesto, stessa_chat=False):
    collegamento_pc.chiedi = finto.chiedi
    if not stessa_chat:   # ogni prova e' una chat sua, anche se si chiamano tutte «c1»
        gia_concluso._FATTI.clear()
    return {"username": "marta", "conv_id": "c1", "chi": None, "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True,
            "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"},
            "chieste": frozenset(), "chieste_pc": frozenset({"apri"}), "nomi_attivi": "pc_ognuno pc_browser_clicca", "schermo_ok": {"pc1"}}


def usa(s, strumento, **a):
    r = asyncio.run(R._esegui_schermo(s, strumento, a))
    F.gesto(s, strumento, a, r)
    F.letto(s, r)
    return r


# ---------------------------------------------------------------- un sito con un elenco su tre pagine
RIFUGI = {n: (q, p) for n, q, p in (("Bocca di Lupo", 1940, 48), ("Campo dei Gigli", 1310, 44), ("Corno Storto", 2415, 55), ("Dente Largo", 2050, 51), ("Fonte Zoppa", 1720, 46), ("Lago Sghembo", 2230, 58), ("Nido del Gufo", 1985, 49))}


class Sito:
    """Ogni pagina: (titolo, righe del testo, link). I link uguali sono «Scheda (di: …)»."""

    def __init__(self, uguali=False, avanti="Pagina successiva", rotto=""):
        self.url, self.uguali, self.rotto, self.fatti = "https://alta.test/", uguali, rotto, []
        nomi = list(RIFUGI)
        self.pagine = {"https://alta.test/": ("Alta Quota", ["Dormire in alto"], [("Tutti i rifugi", "https://alta.test/r/1", "")])}
        gruppi = [nomi[:3], nomi[3:6], nomi[6:]]
        for i, g in enumerate(gruppi, 1):
            link = [("Scheda" if uguali else f"Rifugio {n}", f"https://alta.test/s/{n.replace(' ', '-')}", n if uguali else "") for n in g]
            altri = [("Home", "https://alta.test/", "")] + link + ([(avanti, f"https://alta.test/r/{i + 1}", "")] if i < len(gruppi) else [])
            self.pagine[f"https://alta.test/r/{i}"] = (f"Tutti i rifugi, pagina {i}", ["Sette rifugi", *(f"Rifugio {n}: da 27 €" for n in g)], altri)
        for n, (q, p) in RIFUGI.items():
            self.pagine[f"https://alta.test/s/{n.replace(' ', '-')}"] = (f"Rifugio {n}", ["Alta Quota Home Rifugi", f"Rifugio {n}", f"Quota: {q} metri", f"Mezza pensione a luglio: {p} €", "Cani ammessi al guinzaglio"], [("Home", "https://alta.test/", ""), ("Torna all'elenco", "https://alta.test/r/1", "")])

    def elenco(self, nota=""):
        titolo, righe, link = self.pagine[self.url]
        return f"Browser di Jack, mano 1: «{titolo}» ({self.url}){nota}:\n" + "\n".join(f"{i}. link: {n}" + (f" (di: {g})" if g else "") for i, (n, _u, g) in enumerate(link, 1)) + "\nNella pagina si legge:\n" + "\n".join(f"· {r}" for r in righe[:3])

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = a or {}
        self.fatti.append((azione, a.get("nome") or a.get("url") or ""))
        if azione == "browser_apri":
            u = str(a.get("url") or "")
            if u not in self.pagine:
                return {"ok": False, "errore": "la pagina non c'e'"}
            self.url = u
        elif azione == "browser_clicca":
            _t, _r, link = self.pagine[self.url]
            voluto = str(a.get("nome") or "")
            trovati = [l for i, l in enumerate(link, 1) if i == a.get("numero") and voluto.startswith(l[0])] or [l for l in link if l[0] == voluto]
            if not trovati or self.rotto and self.rotto in trovati[0][1]:
                return {"ok": False, "errore": f"«{voluto}» in questa pagina non c'e'"}
            self.url = trovati[0][1]
            return {"ok": True, "testo": self.elenco(f" (CONTROLLO: adesso sei su «{self.pagine[self.url][0]}» ({self.url}).)")}
        elif azione == "browser_leggi":
            t, righe, link = self.pagine[self.url]
            return {"ok": True, "testo": f"Mano 1: «{t}» ({self.url})\n" + "\n".join([*righe, *(n for n, _u, _g in link)])}
        return {"ok": True, "testo": self.elenco()}


CONFRONTA = "Sul sito alta.test guarda quale rifugio costa meno a luglio con la mezza pensione, e dimmi la quota."
for come, sito in (("coi nomi diversi", Sito()), ("coi link tutti uguali, «Scheda»", Sito(uguali=True)), ("col pulsante «Avanti»", Sito(avanti="Avanti"))):
    s = stato(sito, CONFRONTA)
    usa(s, "pc_browser_apri", url="https://alta.test/r/1", mano=1)
    r = usa(s, "pc_ognuno", dove="browser", fai="leggi")
    ver(r.startswith("LETTE 7 PAGINE") and "su 3 pagine" in r and all(f"Quota: {q} metri" in r and n in r for n, (q, _p) in RIFUGI.items()), f"tutti e sette, anche nelle altre pagine dell'elenco ({come})", r[:1500])
    ver(r.count("Cani ammessi al guinzaglio") == 1 and "Scritto uguale in tutte" in r, "quello che e' uguale in tutte si dice una volta sola", r[-500:])
    ver(not F._tutte(s, "Costa meno il Rifugio Campo dei Gigli, 44 €."), "dopo averle lette puo' rispondere")
    ver(any("Quota: 2415 metri" in t for t in s["letti_pc"]) and not controllo_finale._ha_cambiato("pc_ognuno", "{}", r), "quello che ha letto se lo ricorda, e non ha cambiato niente")
s = stato(Sito(), CONFRONTA)
usa(s, "pc_browser_apri", url="https://alta.test/r/1", mano=1)
n = F._tutte(s, "Il più economico è il Rifugio Bocca di Lupo, da 27 €.")
ver("pc_ognuno" in n and '"voci": ["Rifugio"]' in n and "Pagina successiva" in n and "0 su 3" in n, "risponde guardando solo l'elenco: gli si dice di aprirle tutte, con la chiamata pronta", n)
pronta = json.loads(n[n.index("{"):n.rindex("}") + 1])
r = usa(s, "pc_ognuno", **pronta)
ver(r.startswith("LETTE 7 PAGINE"), "la chiamata pronta funziona", r[:300])
s = stato(Sito(), CONFRONTA)
usa(s, "pc_browser_apri", url="https://alta.test/r/1", mano=1)
usa(s, "pc_browser_clicca", nome="Rifugio Corno Storto", mano=1)
ver("Torna prima all'elenco" in F._tutte(s, "Il Rifugio Corno Storto: 55 €."), "se intanto e' in un'altra pagina, gli si dice di tornare all'elenco", F._tutte(s, "Il Rifugio Corno Storto: 55 €."))
for chiesto, risposta in (("che quota ha il Rifugio Corno Storto?", "Il Rifugio Corno Storto è a 2415 metri."), (CONFRONTA, "Il sito non si apre.")):
    s = stato(Sito(), chiesto)
    usa(s, "pc_browser_apri", url="https://alta.test/r/1", mano=1)
    ver(not F._tutte(s, risposta), f"non serve: «{chiesto[:40]}» → «{risposta[:30]}»", F._tutte(s, risposta))
s = stato(Sito(), CONFRONTA)
usa(s, "pc_browser_apri", url="https://alta.test/r/1", mano=1)
r = usa(s, "pc_ognuno", dove="browser", fai="leggi", voci=["Rifugio Corno Storto", "Bocca di Lupo", "Rifugio Che Non C'e'"])
ver(r.startswith("LETTE 2 PAGINE") and "Quota: 2415" in r and "Quota: 1940" in r and "non c'e': «Rifugio Che Non C'e'»" in r, "solo quelle dette, e quella che non c'e' si dice", r[:900])
s = stato(Sito(rotto="Dente"), CONFRONTA)
usa(s, "pc_browser_apri", url="https://alta.test/r/1", mano=1)
r = usa(s, "pc_ognuno", dove="browser", fai="leggi")
ver(r.startswith("LETTE 6 PAGINE") and "NON APERTE" in r and "Dente Largo" in r[r.index("NON APERTE"):], "una che non si apre: le altre si leggono, e si dice quale manca", r[-400:])
s = stato(Sito(), CONFRONTA)
usa(s, "pc_browser_apri", url="https://alta.test/", mano=1)
r = usa(s, "pc_ognuno", dove="browser", fai="leggi")
ver(r.startswith("Errore") and "«Tutti i rifugi»" in r and ragionamento.fallito("pc_ognuno", r), "nessun elenco li' davanti: si dice che link ci sono", r)

# L'elenco di certi siti si allunga scorrendo, e non dice di essere tagliato: le voci che mancavano sembravano non esserci (UCI RomaEst, AI vera, 30/12/2026)
class Corto(Sito):
    SI_VEDONO = 3

    def __init__(self):
        super().__init__()
        self.pagine["https://alta.test/tutti"] = ("Tutti i rifugi", ["Sette rifugi"], [(f"Rifugio {n}", f"https://alta.test/s/{n.replace(' ', '-')}", "") for n in RIFUGI])
        self.cercati = []

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        if azione != "browser_elementi" or not self.url.endswith("/tutti"):
            return await super().chiedi(utente, pc, azione, a, attesa, **_)
        titolo, _righe, link = self.pagine[self.url]
        cerca = str((a or {}).get("cerca") or "").lower()
        if cerca:
            self.cercati.append(cerca)
        voci = [(i, n) for i, (n, _u, _g) in enumerate(link, 1) if (cerca in n.lower() if cerca else i <= self.SI_VEDONO)]
        return {"ok": True, "testo": f"Browser di Jack, mano 1: «{titolo}» ({self.url}):\n" + ("\n".join(f"{i}. link: {n}" for i, n in voci) or f"Niente con «{cerca}» in questa pagina.")}


for voci, quante, cerca in ((RIFUGI, 7, 4), (["Bocca di Lupo", "Nido del Gufo"], 2, 1), (["Bocca di Lupo", "Campo dei Gigli"], 2, 0), (["Bocca di Lupo", "Rifugio Che Non C'e'"], 1, 1)):
    sito = Corto()
    s = stato(sito, CONFRONTA)
    usa(s, "pc_browser_apri", url="https://alta.test/tutti", mano=1)
    r = usa(s, "pc_ognuno", dove="browser", fai="leggi", voci=list(voci))
    ver(r.startswith(f"LETTE {quante} PAGIN") and len(sito.cercati) == cerca and all(f"Quota: {RIFUGI[v][0]} metri" in r for v in voci if v in RIFUGI), f"{len(voci)} voci dette, nell'elenco se ne vedono 3: le altre si cercano per nome", (r[:700], sito.cercati))
ver("non c'e': «Rifugio Che Non C'e'»" in r, "quella che non c'e' davvero si dice", r[:600])

# ---------------------------------------------------------------- un programma: le letture dei contatori
INTERNI = ["1 - Bassi Carla", "2 - Corda Ivo", "3 - Deiana Lia", "4 - Fois Ugo"]


class Programma:
    def __init__(self, modulo_a_parte=False, sbaglia=""):
        self.righe, self.campi, self.a_parte, self.aperto, self.sbaglia, self.fatti = [], {"Interno": INTERNI[0], "Metri cubi": "", "Note": "", "Stimata": False}, modulo_a_parte, not modulo_a_parte, sbaglia, []

    def elenco(self):
        if self.a_parte and self.aperto:
            titolo, voci = "Nuova lettura", []
        else:
            titolo, voci = "Condominio Le Querce", ["voce di menu: Letture", "pulsante: Nuova lettura...", *(f"riga: {r}" for r in self.righe)]
        if self.aperto:
            c = self.campi
            voci += [f"menu a tendina: Interno (contiene «{c['Interno']}») (si sceglie tra: {', '.join(v for v in INTERNI if v != c['Interno'])})", "campo di testo: Metri cubi" + (f" (contiene «{c['Metri cubi']}»)" if c["Metri cubi"] else ""),
                     "campo di testo: Note" + (f" (contiene «{c['Note']}»)" if c["Note"] else ""), f"casella: Stimata ({'' if c['Stimata'] else 'non '}spuntata)", "pulsante: Registra lettura", "pulsante: Chiudi"]
        return f"inestra «{titolo}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = a or {}
        nome, cosa = str(a.get("nome") or ""), ""
        self.fatti.append((azione, nome, a.get("testo")))
        if azione == "schermo_scrivi_testo":
            if nome == "Interno" and a["testo"] not in INTERNI:
                return {"ok": False, "errore": f"nel menu «Interno» non c'e' «{a['testo']}»"}
            self.campi[nome] = a["testo"]
            cosa = f"Scritto in «{nome}». (CONTROLLO: il campo contiene «{a['testo']}».)"
        elif azione == "schermo_clicca_elemento":
            cosa = f"Cliccato «{nome}»."
            if nome == "Stimata":
                self.campi["Stimata"] = a.get("acceso") is not False
                cosa += " (CONTROLLO: spuntata.)"
            elif nome.startswith("Nuova lettura"):
                self.aperto, self.campi = True, {"Interno": INTERNI[0], "Metri cubi": "", "Note": "", "Stimata": False}
                cosa += " (CONTROLLO: si e' aperta un'altra finestra: «Nuova lettura».)" if self.a_parte else ""
            elif nome == "Registra lettura":
                if not self.campi["Metri cubi"].isdigit():
                    cosa += " (CONTROLLO: il programma ha risposto «I metri cubi si scrivono solo in cifre». Aveva solo «OK», e l'ho gia' chiuso.)"
                else:
                    self.righe.append(f"{self.campi['Interno']} | {self.campi['Metri cubi']} | {self.campi['Note']} | {'stimata' if self.campi['Stimata'] else ''}")
                    cosa += " (CONTROLLO: il programma ha risposto «Lettura registrata». Aveva solo «OK», e l'ho gia' chiuso.)"
                    self.aperto = not self.a_parte
            elif nome == "Chiudi":
                self.aperto = not self.a_parte
        return {"ok": True, "testo": (cosa + "\n\nAdesso, f" if cosa else "F") + self.elenco()}


LETTURE = "Nel programma del condominio metti le letture: interno 1 metri cubi 118, interno 2 metri cubi 96 stimata, interno 3 metri cubi 143 con la nota perde, interno 4 metri cubi 77."
RIGHE = [{"Interno": "1", "Metri cubi": 118}, {"Interno": "2", "Metri cubi": "96", "Stimata": "sì"}, {"Interno": "3", "Metri cubi": "143", "Note": "perde"}, {"Interno": "4", "Metri cubi": "77"}]
VOLUTE = ["1 - Bassi Carla | 118 |  | ", "2 - Corda Ivo | 96 |  | stimata", "3 - Deiana Lia | 143 | perde | ", "4 - Fois Ugo | 77 |  | "]
for come, prog, apri in (("il modulo resta li'", Programma(), {}), ("il modulo si apre ogni volta", Programma(modulo_a_parte=True), {"apri": "Nuova lettura..."})):
    s = stato(prog, LETTURE)
    r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=RIGHE, pulsante="Registra lettura", **apri)
    ver(r.startswith("REGISTRATE 4 RIGHE SU 4") and prog.righe == VOLUTE, f"quattro letture, ognuna coi suoi dati e senza quelli di prima ({come})", (prog.righe, r[:900]))
    ver(controllo_finale._ha_cambiato("pc_ognuno", "{}", r) and not s.get("rifiutato") and not s.get("da_premere"), "e il lavoro risulta fatto", (s.get("rifiutato"), s.get("da_premere")))
    r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=RIGHE, pulsante="Registra lettura", **apri)
    ver(prog.righe == VOLUTE and "tutte e 4 le avevi gia' registrate" in r, "richiamato uguale non le registra due volte", (prog.righe, r[:300]))
    s = stato(prog, LETTURE, stessa_chat=True)   # «Rigenera»: un'altra risposta, la stessa richiesta
    r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=RIGHE, pulsante="Registra lettura", **apri)
    ver(prog.righe == VOLUTE and r.startswith("REGISTRATE 0 RIGHE: tutte e 4 le avevi gia' registrate in una risposta di prima") and s.get("gia_concluso"), "«Rigenera»: nemmeno in un'altra risposta", (prog.righe, r[:900]))

prog = Programma(modulo_a_parte=True); s = stato(prog, LETTURE)   # l'AI non ha detto quale pulsante apre la scheda vuota: ce n'e' uno solo che si chiama «Nuova…» (27/12/2026)
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=RIGHE, pulsante="Registra lettura")
ver(r.startswith("REGISTRATE 4 RIGHE SU 4") and prog.righe == VOLUTE, "la scheda vuota la apre da solo, ogni volta", (prog.righe, r[:900]))
E = lambda *v: {i: x for i, x in enumerate(v, 1)}  # noqa: E731
for voci, atteso in ((E(("pulsante", "Nuovo socio..."), ("pulsante", "Elimina")), "Nuovo socio..."), (E(("pulsante", "Nuovo socio"), ("pulsante", "Nuova rata")), ""), (E(("pulsante", "Nuova cartella")), ""), (E(("pulsante", "Elimina"), ("pulsante", "Rinnova")), ""),
                     (E(("pulsante", "Aggiungi al carrello")), ""), (E(("pulsante", "Aggiungi socio…")), "Aggiungi socio…"), (E(("pulsante", "Nuovo account")), "")):
    ver(O._apre_il_nuovo(voci, ["Nome", "Anno"], "Salva") == atteso, f"scheda vuota: {atteso or 'non si tira a indovinare'}", (voci, O._apre_il_nuovo(voci, ["Nome", "Anno"], "Salva")))

# sopra all'elenco c'e' «Cerca un titolo», e il modulo ha il campo «Titolo»: non sono la stessa cosa (27/12/2026, con un'AI vera: registrato il primo gioco, gli altri quattro no)
GIOCHI = E(("voce di elenco", "1 | Volpe", ""), ("campo di testo", "Cerca un titolo", ""), ("pulsante", "Nuovo gioco...", ""), ("pulsante", "Elimina", ""))
ver(O._campo(GIOCHI, "Titolo") is None and O._apre_il_nuovo(GIOCHI, ["Titolo", "Scaffale"], "Salva") == "Nuovo gioco...", "la casella «Cerca un titolo» non e' il campo «Titolo»", O._campo(GIOCHI, "Titolo"))
ver((O._campo(GIOCHI, "Cerca un titolo") or {}).get("n") == "Cerca un titolo" and (O._campo(E(("campo di testo", "Titolo", "")), "Titolo") or {}).get("n") == "Titolo", "chiesta col suo nome si trova; e il campo vero anche")
s = {**stato(prog, "Metti nel programma tutti i giochi della lettera, uno per uno"), "elenchi_pc": {("schermo", "pc1"): E(("campo di testo", "Titolo", ""), ("campo di testo", "Durata", ""), ("pulsante", "Salva", ""))}, "elenco_davanti": ("schermo", "pc1")}
for giro in (1, 2):
    r = usa(s, "pc_ognuno", dove="schermo", fai="compila", voci=["Volpe", "Gufo"], pulsante="Salva")
    ver("servono «righe»" in r and '"Durata": "…"' in r, f"solo i nomi delle voci: la chiamata pronta coi campi, giro {giro}", r[:700])

prog = Programma(); s = stato(prog, LETTURE)   # la prima volta si era fermato alla terza
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=RIGHE[:2], pulsante="Registra lettura")
s = stato(prog, LETTURE, stessa_chat=True)
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=RIGHE, pulsante="Registra lettura")
ver(prog.righe == VOLUTE and r.startswith("REGISTRATE 2 RIGHE SU 2 (altre 2 le avevi gia' registrate prima") and not s.get("gia_concluso"), "«Rigenera» a meta': registra solo quelle che mancavano", (prog.righe, r[:900]))

prog = Programma(); s = stato(prog, LETTURE)
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=[RIGHE[0], {"Interno": "2", "Metri cubi": "novantasei"}, RIGHE[2]], pulsante="Registra lettura")
ver(r.startswith("REGISTRATE 1 RIGHE SU 3, POI FERMO") and "solo in cifre" in r and len(prog.righe) == 1 and "Restano 2" in r, "alla prima che il programma non prende ci si ferma, e si dice perche'", r[:700])
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=[RIGHE[0], {"Interno": "2", "Metri cubi": "96"}, RIGHE[2]], pulsante="Registra lettura")
ver(len(prog.righe) == 3 and prog.righe[1].startswith("2 - Corda Ivo | 96") and r.startswith("REGISTRATE 2 RIGHE SU 2"), "corretta e richiamata, fa solo quelle che mancano", (prog.righe, r[:300]))
for a, manca in (({"righe": [{"Interno": "9", "Metri cubi": "1"}]}, "si sceglie tra «2 - Corda Ivo»"), ({"righe": [{"Appartamento": "1"}]}, "I campi sono: «Interno», «Metri cubi»"), ({"righe": RIGHE, "pulsante": "Manda"}, "Non c'e' il pulsante «Manda»"), ({"righe": []}, "servono «righe»")):
    prog = Programma(); s = stato(prog, LETTURE)
    r = usa(s, "pc_ognuno", **{"dove": "schermo", "fai": "compila", "pulsante": "Registra lettura", **a})
    ver(r.startswith("Errore") and manca in r and not prog.righe and not any(f[0] != "schermo_elementi" for f in prog.fatti), f"prima di toccare qualcosa: {manca[:40]}", (r, prog.fatti))
# chi non ha il dato non si registra: con un'AI vera era l'unico registrato (25/12/2026)
prog = Programma(); s = stato(prog, LETTURE)
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=[RIGHE[0], {"Interno": "2", "Metri cubi": "", "Stimata": "no"}, RIGHE[2]], pulsante="Registra lettura")
ver([x[:1] for x in prog.righe] == ["1", "3"] and "senza il dato: 2" in r and r.startswith("REGISTRATE 2 RIGHE SU 2"), "«interno 2: nessuno in casa» si salta, e si dice", (prog.righe, r[:400]))
ver(O._solo_il_nome([{"Nome": "Anna"}, {"Nome": "Ugo"}]) == [] and O._solo_il_nome([{"Nome": "Anna", "Ore": 3}, {"Nome": "Ugo", "Ore": "", "Data": "3/12/2026"}, {"Nome": "Ida", "Ore": "4"}]) == [{"Nome": "Ugo", "Ore": "", "Data": "3/12/2026"}], "un elenco di soli nomi e' un elenco di nomi")
prog = Programma(); s = stato(prog, LETTURE)
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", righe=[{"Interno": "…", "Metri cubi": "…"}], pulsante="Registra lettura")
ver(r.startswith("Errore: al posto dei puntini") and not prog.fatti, "i puntini della chiamata pronta non si registrano", r)

# la chiamata pronta sotto al modulo
TUTTE = "Il portiere ha fatto il giro dei contatori e il foglio con le letture è nei Documenti. Me le metti tutte nel programma del condominio? È già aperto. Chi non era in casa lascialo senza."
prog = Programma(); s = stato(prog, TUTTE)
r = usa(s, "pc_elementi")
nota = r.partition("TANTE VOLTE LO STESSO MODULO")[2]
detta = json.JSONDecoder().raw_decode(nota.split("pc_ognuno con ", 1)[1])[0] if nota else {}
ver(detta.get("pulsante") == "Registra lettura" and list(detta["righe"][0]) == ["Interno", "Metri cubi", "Note", "Stimata"] and detta["dove"] == "schermo" and "non ce l'ha non si registra" in nota, "tante cose da mettere e un modulo davanti: la chiamata che le registra tutte", r[-900:])
ver("TANTE VOLTE" not in usa(s, "pc_elementi"), "una volta sola per modulo")
for frase in ("Metti nel programma la lettura dell'interno 1: 118", "Quante letture ci sono in tutto?"):
    prog = Programma(); s = stato(prog, frase)
    ver("TANTE VOLTE" not in usa(s, "pc_elementi"), f"una sola non e' tante: «{frase[:50]}»")
detta["righe"] = [{"Interno": "1", "Metri cubi": "118", "Note": "", "Stimata": "no"}, {"Interno": "2", "Metri cubi": "96", "Stimata": "sì"}]
prog = Programma(); s = stato(prog, TUTTE)
r = usa(s, "pc_ognuno", **{k: v for k, v in detta.items()})
ver(prog.righe == ["1 - Bassi Carla | 118 |  | ", "2 - Corda Ivo | 96 |  | stimata"], "e riempita coi dati funziona com'e'", (prog.righe, r[:300]))
for lungo in ("tutti metti " * 500, "ogni " * 1200, "a" * 6000):
    t0 = time.perf_counter(); O.pronta(s, lungo, r)
    ver(time.perf_counter() - t0 < 0.5, "i testi enormi non rallentano")

prog = Programma(); s = stato(prog, LETTURE)
r = usa(s, "pc_ognuno", dove="schermo", fai="compila", campi=["Interno", "Metri cubi"], righe=json.dumps([["1", "118"], ["2", "96"]]), pulsante="Registra lettura")
ver(prog.righe[:2] == ["1 - Bassi Carla | 118 |  | ", "2 - Corda Ivo | 96 |  | "], "anche con i nomi dei campi una volta sola, e le righe come testo", (prog.righe, r[:300]))


# ---------------------------------------------------------------- un programma: aprire ogni riga e leggerla
class Schede:
    SOCI = {"Bassi Carla": "0773 555 101", "Corda Ivo": "0773 555 102", "Deiana Lia": "0773 555 103"}

    def __init__(self):
        self.aperta, self.fatti = "", []

    async def chiedi(self, utente, pc, azione, a=None, attesa=0, **_):
        a = a or {}
        nome = str(a.get("nome") or "")
        self.fatti.append((azione, nome, a.get("doppio")))
        if azione == "schermo_clicca_elemento" and nome in self.SOCI and a.get("doppio"):
            self.aperta = nome
        elif azione in ("schermo_premi_tasti",) or nome == "Chiudi":
            self.aperta = ""
        voci = [f"testo: Socio {self.aperta}", f"testo: Telefono {self.SOCI[self.aperta]}", "testo: Tessera valida", "pulsante: Chiudi"] if self.aperta else ["voce di menu: Soci", *(f"riga: {n} | attivo" for n in self.SOCI)]
        titolo = f"Scheda di {self.aperta}" if self.aperta else "Soci"
        return {"ok": True, "testo": ("Fatto.\n\nAdesso, f" if azione != "schermo_elementi" else "F") + f"inestra «{titolo}» (usa questi numeri):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1))}


prog = Schede(); s = stato(prog, "Nel programma dei soci dimmi i telefoni di tutti.")
r = usa(s, "pc_ognuno", dove="schermo", fai="leggi")
ver(r.startswith("LETTE 3 VOCI SU 3") and all(f"Telefono {t}" in r for t in Schede.SOCI.values()) and prog.aperta == "", "ogni riga aperta, letta e richiusa", (r[:900], prog.fatti))

# ---------------------------------------------------------------- i conti a parte
voci = O.dell_elenco("1. link: Home\n2. link: Parcheggio Cometa\n3. link: Parcheggio Girandola (costa 8,50 €)\n4. link: Parcheggio Tramontana\n5. pulsante: Cerca\n6. link: Dettagli (di: Lago 43)")
ver([v["n"] for v in O.gruppo(voci)] == ["Parcheggio Cometa", "Parcheggio Girandola", "Parcheggio Tramontana"] and voci[5]["g"] == "Lago 43", "il gruppo delle voci che si somigliano, senza le note", O.gruppo(voci))
ver(not O.gruppo(O.dell_elenco("1. link: Home\n2. link: Contatti\n3. link: Chi siamo\n4. link: Menu")), "il menu di un sito non e' un elenco")
t0 = time.time()
for lungo in ("1. link: a\n" * 9000, "tutti " * 9000, "«" * 9000, "1. link: " + "a" * 60000, "(di: " * 9000):
    O.gruppo(O.dell_elenco(lungo)), O._righe_utili(lungo), O._TUTTI.search(lungo), O._titolo(lungo)
O._insieme([(f"voce {i}", "", [f"riga {j} di {i}" for j in range(400)]) for i in range(40)], "riga")
ver(time.time() - t0 < 4, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
ver(len(O._insieme([(f"voce {i}", "", [f"riga {j} di {i} " + "x" * 80 for j in range(400)]) for i in range(40)], "")) < O.LETTERE * 1.6, "e non riempie la memoria dell'AI")

# ---------------------------------------------------------------- i nomi stanno nel file, non nella risposta; e quelli di un'altra valle (25/12/2026, con un'AI vera)
CHIESTO = "A inizio luglio vogliamo farci il giro della Val Serena, dormendo nei rifugi. Fammi un file sul desktop con i rifugi di quella valle: per ognuno a che altezza sta e il telefono."
NOMI = ["Rifugio Bocca di Lupo", "Rifugio Campo dei Gigli", "Rifugio Corno Storto", "Rifugio Dente Largo", "Rifugio Fonte Zoppa"]
SCRITTO = "Rifugi di Val Serena:\n- Rifugio Corno Storto, 2.310 m\n- Rifugio Fonte Zoppa, 1.720 m\n- Rifugio Bocca di Lupo, 1.780 m"


def con(testo, **altro):
    messaggi = [{"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": "pc_file_cambia", "arguments": json.dumps({"azione": "scrivi", "file": "Desktop/rifugi.txt", "testo": testo})}}]}] if testo else []
    return {"messages": messaggi, "elenco_di_voci": {"mano": 1, "pagina": "https://alta.test/rifugi", "nomi": NOMI, "avanti": "Pagina successiva"}, "premuti": {O.pc_pagina.corto(n) for n in NOMI[2:]}, "voci_viste": dict.fromkeys(NOMI), "sul_pc": True,
            "chiesto": CHIESTO, "pagine_voci": {"Rifugio Corno Storto": ["Rifugio Corno Storto", "Val Serena. Sotto la cima.", "Quota | 2.310 metri"], "Rifugio Fonte Zoppa": ["Rifugio Fonte Zoppa", "Val Serenella. Piccolo.", "Quota | 1.720 metri"],
                                                "Rifugio Bocca di Lupo": ["Rifugio Bocca di Lupo", "Val Bruna. In mezzo al bosco."]}, **altro}


r = O.non_aperte(con(SCRITTO), CHIESTO, "Il file è pronto, non manca nulla.")
ver("l'elenco va avanti («Pagina successiva»)" in r and "pc_ognuno" in r, "i nomi sono solo nel file: l'elenco va avanti, e lo dice lo stesso", r)
ver("va avanti" in O.non_aperte(con(""), CHIESTO, "Ce ne sono due: Corno Storto e Fonte Zoppa."), "e anche se nella risposta «Rifugio» non lo ripete")
ver(O.non_aperte(con(""), CHIESTO, "Ho aperto il sito.") == "", "se di quelle voci non parla non si dice niente")
r = O.di_un_altro_posto(con(SCRITTO), CHIESTO, "Fatto.")
ver("«Rifugio Fonte Zoppa», «Rifugio Bocca di Lupo»" in r.replace("«Rifugio Bocca di Lupo», «Rifugio Fonte Zoppa»", "«Rifugio Fonte Zoppa», «Rifugio Bocca di Lupo»") and "Val Serena" in r and "Corno" not in r and "Val Serenella" in r,
    "nel file ci sono due rifugi di un'altra valle", r)
ver(F._CONTROLLI["altro posto"](con(SCRITTO), "Fatto.") == r, "e' fra i controlli della risposta")
ver(O.di_un_altro_posto(con("Rifugi di Val Serena:\n- Rifugio Corno Storto, 2.310 m\nLasciati fuori: Fonte Zoppa e Bocca di Lupo, che non sono in Val Serena."), CHIESTO, "Fatto.") == "", "quelli lasciati fuori si possono nominare")
ver(O.di_un_altro_posto(con("Rifugio Corno Storto, 2.310 m, telefono 333 5550231, aperto"), CHIESTO, "Fatto.") == "", "solo quello giusto: va bene")
ver(O.di_un_altro_posto(con(SCRITTO), "Fammi un file coi rifugi del sito", "Fatto.") == "" and O.di_un_altro_posto(con(SCRITTO), "I rifugi della Val Gardena", "Fatto.") == "" and O.di_un_altro_posto({}, CHIESTO, "x") == "", "senza un posto, o un posto che non c'e' in nessuna pagina: niente")
s_ = {"voci_viste": dict.fromkeys(NOMI)}
O.pagina(s_, "pc_browser_clicca", {"nome": "Rifugio Fonte Zoppa"}, "Browser di Jack, mano 1: «Alta» (https://alta.test/x).\n1. link: Home\nNella pagina si legge (parole del sito):\n· Rifugio Fonte Zoppa\n· Val Serenella. Piccolo.")
O.pagina(s_, "pc_browser_clicca", {"nome": "Contatti"}, "Nella pagina si legge:\n· Telefono"), O.pagina(s_, "pc_browser_scrivi", {"nome": NOMI[0]}, "Nella pagina si legge:\n· x"), O.pagina(s_, "pc_browser_clicca", None, None)
ver(s_.get("pagine_voci") == {"Rifugio Fonte Zoppa": ["Rifugio Fonte Zoppa", "Val Serenella. Piccolo."]}, "la pagina di una voce si tiene a mente, le altre no", s_)
for a_, vale_ in (({"file": "Desktop/rifugi.txt"}, "leggi"), ({"cartella": "Desktop"}, "elenca"), ({"cerca": "bolletta"}, "cerca"), ({"file": "a.txt", "testo": "x"}, ""), ({"file": "a", "in": "b"}, "")):
    ver(R._azione_dei_file("", a_) == vale_, f"senza dire l'azione, {a_}: {vale_ or 'non si indovina'}", R._azione_dei_file("", a_))
t0 = time.time()
for lungo in ("della Val Serena " * 4000, "a A" * 30000, "di " * 30000, "D'" * 30000, "della " + "Aa " * 30000):
    O.di_un_altro_posto(con(lungo), lungo, lungo), O.non_aperte(con(lungo), lungo, lungo)
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

# ---------------------------------------------------------------- un programma che dopo «Salva» chiude la scheda e torna all'elenco (27/12/2026, con un'AI vera: registrato uno su cinque, e fermo)
class Ludoteca:
    CAMPI = ("Titolo", "Scaffale")

    def __init__(self, aperta):
        self.aperta, self.dentro, self.giochi, self.premuti = aperta, dict.fromkeys(self.CAMPI, ""), ["Volpe | A | 1"], 0

    def elenco(self):
        if self.aperta:
            righe = [f"{n}. campo di testo: {c}" + (f" (contiene «{self.dentro[c]}»)" if self.dentro[c] else "") for n, c in enumerate(self.CAMPI, 1)] + ["3. pulsante: Salva", "4. pulsante: Annulla"]
            return "Adesso, finestra «Nuovo gioco» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(righe)
        return ("Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Titolo | Scaffale | Copie)\n" + "\n".join(f"{n}. voce di elenco: {g}" for n, g in enumerate(self.giochi, 1))
                + f"\n{len(self.giochi) + 1}. campo di testo: Cerca un titolo\n{len(self.giochi) + 2}. pulsante: Nuovo gioco...\n{len(self.giochi) + 3}. pulsante: Elimina")

    async def uno(self, stato, nome, a):
        chi, detto = str(a.get("nome") or ""), "Finestra."
        if nome == "pc_clicca_elemento" and chi == "Nuovo gioco..." and not self.aperta:
            self.aperta, self.dentro, self.premuti, detto = True, dict.fromkeys(self.CAMPI, ""), self.premuti + 1, "Cliccato «Nuovo gioco...». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Nuovo gioco».)"
        elif nome == "pc_clicca_elemento" and chi == "Salva" and self.aperta:
            self.giochi.append(f"{self.dentro['Titolo']} | {self.dentro.get('Scaffale')} | 1")
            self.aperta, detto = False, "Cliccato «Salva». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Ludoteca».)"
        elif nome == "pc_scrivi_testo" and self.aperta and chi in self.CAMPI:
            self.dentro[chi] = a["testo"]
            detto = f"Scritto. (CONTROLLO: il campo «{chi}» ora contiene «{a['testo']}».)"
        elif nome != "pc_elementi":
            return f"Errore: non c'e' «{chi}»."
        O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
        return detto + "\n\n" + self.elenco()


import asyncio  # noqa: E402
for aperta in (True, False):
    L_ = Ludoteca(aperta)
    r = asyncio.run(O.esegui({"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo", "user_message": "Metti i giochi nel catalogo"},
                             {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [{"Titolo": "Nebbia", "Scaffale": "D"}, {"Titolo": "Gufi", "Scaffale": "D"}, {"Titolo": "Mulino", "Scaffale": "D"}]}, L_.uno))
    ver(L_.giochi[1:] == ["Nebbia | D | 1", "Gufi | D | 1", "Mulino | D | 1"] and "REGISTRATE 3 RIGHE SU 3" in r, f"la scheda si riapre da sola per ogni riga ({'era gia aperta' if aperta else 'si parte dall elenco'})", (L_.giochi, r[:700]))

L_ = Ludoteca(False)
r = asyncio.run(O.esegui({"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo", "user_message": "Metti i giochi nel catalogo"}, {"dove": "schermo", "fai": "compila", "righe": [{"Titolo": "Volpe", "Scaffale": "A"}, {"Titolo": "Nebbia", "Scaffale": "D"}, {"Titolo": "Gufi", "Scaffale": "D"}]}, L_.uno))
ver("servono «righe»" in r and L_.premuti == 0, "l'elenco davanti non l'ha ancora visto nessuno: lo chiede", r[:300])
L_, s_ = Ludoteca(False), {"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo, uno ce l'avevamo già", "user_message": "Metti i giochi nel catalogo, uno ce l'avevamo già"}
asyncio.run(L_.uno(s_, "pc_elementi", {}))
r = asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "righe": [{"Titolo": "Volpe", "Scaffale": "A"}, {"Titolo": "Nebbia", "Scaffale": "D"}, {"Titolo": "Gufi", "Scaffale": "D"}]}, L_.uno))
ver(L_.giochi == ["Volpe | A | 1", "Nebbia | D | 1", "Gufi | D | 1"] and "REGISTRATE 2 RIGHE" in r, "non dice il pulsante che salva: lo trova l'app nella scheda nuova, e chi c'era gia' resta uno", (L_.giochi, r[:700]))

# ---------------------------------------------------------------- uno c'era gia', e «manca un pezzo» nelle note ma non nella casella (27/12/2026)
from app import gia_in_elenco as G  # noqa: E402
class Mensa:
    """Due schede: davanti le presenze, i bambini stanno nell'altra."""
    def __init__(self):
        self.aperta, self.fatti = "Presenze", []

    async def uno(self, stato, nome, a):
        self.fatti.append((nome, a.get("nome")))
        if a.get("nome") == "Bambini":
            self.aperta = "Bambini"
        righe = ["1. voce di elenco: 1A | 19 | 17", "2. scheda: Presenze (aperta)", "3. scheda: Bambini"] if self.aperta == "Presenze" else ["1. voce di elenco: Riva Matteo | 2A | Senza uova", "2. scheda: Presenze", "3. scheda: Bambini (aperta)", "4. casella: Senza uova", "5. pulsante: Salva scheda"]
        t = "Adesso, finestra «Mensa scolastica - Cucina» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(righe)
        O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": t})
        return "Fatto.\n\n" + t
M_, sm_ = Mensa(), {"pc_id": "PC1", "chiesto": "Matteo Riva di 2A è allergico al latte, sistema la sua scheda", "finestra_vista": "Mensa scolastica - Cucina"}
asyncio.run(M_.uno(sm_, "pc_elementi", {}))
rm_ = asyncio.run(O.esegui(sm_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [{"Nome": "Matteo Riva", "Allergia": "latte"}]}, M_.uno))
ver("ho aperto io la scheda «Bambini»" in rm_ and "Riva Matteo | 2A" in rm_ and not any(n == "Salva" for _s, n in M_.fatti), "i campi stanno in un'altra scheda: la apre l'app, e non registra niente", rm_)
M_.aperta = "Bambini"
rm_ = asyncio.run(O.esegui(sm_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva scheda", "righe": [{"Cognome e nome": "Riva Matteo", "Classe": "2A", "Dieta": "Senza uova"}]}, M_.uno))
ver(rm_.startswith("NON REGISTRATO NIENTE") and '"fai": "clicca", "numero": 1' in rm_ and '{"fai": "spunta", "nome": "Senza uova"}' in rm_, "un bambino che c'e' gia' non si registra: i gesti per cambiarlo sono pronti", rm_)
async def _un_pulsante(altri=""):
    s = {"pc_id": "PC1", "chiesto": "Registra la lettura", "finestra_vista": "Acqua"}
    t = "Adesso, finestra «Acqua» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Interno\n2. campo di testo: Metri cubi\n3. pulsante: Registra lettura\n4. pulsante: Annulla" + altri
    O.elenco_visto.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": t})
    fatti = []
    async def uno(st, nome, a):
        fatti.append(a.get("nome"))
        return "Fatto.\n\n" + t
    return await O.esegui(s, {"dove": "schermo", "fai": "compila", "righe": [{"Interno": "3", "Metri cubi": "12"}]}, uno), fatti
r_, f_ = asyncio.run(_un_pulsante())
ver("servono «righe»" not in r_ and "Registra lettura" in f_, "un pulsante solo che registra: non lo chiede all'AI", (r_[:300], f_))
r_, f_ = asyncio.run(_un_pulsante("\n5. pulsante: Salva"))
ver("servono «righe»" in r_ and not f_, "due pulsanti che registrano: lo chiede", (r_[:300], f_))
from app import documenti_suoi as DS  # noqa: E402
VA = "Sistema la sua scheda nel programma della mensa"
ver(DS._solo_da_leggere(sm_, "cambia_testo", {"file": ["Mensa scolastica - Cucina"]}, VA) == "" and DS._solo_da_leggere(sm_, "cambia_testo", {"file": ["Documenti/dieta.docx"]}, VA).startswith("NON CAMBIATO"), "il programma aperto non e' un documento; la lettera si'")
def _confronta(chiesto, lettera, righe=("1 | Volpe | A", "2 | Pirati a merenda | B", "3 | Gatti | B")):
    s = {"pc_id": "PC1", "chiesto": chiesto, "documenti_letti": {"Documenti/lettera.docx": lettera}}
    O.elenco_visto.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Titolo | Scaffale)\n"
                                                           + "\n".join(f"{n}. voce di elenco: {r}" for n, r in enumerate(righe, 1)) + "\n8. pulsante: Nuovo gioco...\n9. pulsante: Apri scheda..."})
    return s, G.confronto(s)
LETTERA = "Care ragazze,\nvi porto i giochi.\nIsole di Nebbia. Si gioca da 2 a 5, dagli 8 anni in su.\nPirati a Merenda. Due scatole complete, da 2 a 6 giocatori.\nIl Mulino Matto. Solo per due, dai 7 anni in su.\nUn abbraccio"
s_, d_ = _confronta("Me li metti nel catalogo? Uno ce l'avevamo già", LETTERA)
ver("«Pirati a Merenda» c'e' gia'" in d_ and "Non ci sono: «Isole di Nebbia», «Il Mulino Matto»" in d_ and '"numero": 8' in d_ and "Apri scheda" in d_, "la lettera e l'elenco li confronta l'app", d_)
ver(G.confronto(s_) == "", "una volta sola")
ver(_confronta("Leggimi la lettera", LETTERA)[1] == "" and _confronta("Me li metti nel catalogo?", LETTERA.replace("Pirati", "Topi"))[1] == "" and _confronta("Mettili nel catalogo, uno c'era già", "Una riga. Sola.")[1] == "", "zitto se non serve")
def _scheda(titolo, chiesto="Mettili nel catalogo, uno ce l'avevamo già", finestra="Nuovo gioco", spunta="non spuntata"):
    s, _d = _confronta(chiesto, LETTERA + "\nLa Torre dei Gufi. Da 2 a 4 giocatori. Manca un gufo blu, ma si gioca.")
    O.elenco_visto.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": f"Adesso, finestra «{finestra}» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo\n2. casella: Mancano dei pezzi ({spunta})\n3. pulsante: Salva\n4. pulsante: Annulla"})
    G.fermo(s, "pc_scrivi_testo", {"nome": "Titolo", "testo": titolo})
    return s, G.fermo(s, "pc_clicca_elemento", {"nome": "Salva", "numero": 3})
s_, d_ = _scheda("Pirati a Merenda")
ver(d_.startswith("NON SALVATO:") and "Pirati a merenda" in d_, "a mano: quella che c'e' gia' non si salva doppia", d_)
s_, d_ = _scheda("La Torre dei Gufi")
ver(d_.startswith("NON SALVATO ANCORA") and '"spunta"' in d_ and G.fermo(s_, "pc_clicca_elemento", {"nome": "Salva", "numero": 3}) == "", "a mano: manca un gufo blu, e la spunta e' pronta; una volta sola", d_)
for t_, k_ in (("Isole di Nebbia", {}), ("La Torre dei Gufi", {"spunta": "spuntata"}), ("Pirati a Merenda", {"finestra": "Pirati a merenda"}), ("Pirati a Merenda", {"chiesto": "Mettili nel catalogo"})):
    ver(_scheda(t_, **k_)[1] == "", f"si salva: {t_} {k_}", _scheda(t_, **k_)[1])
PORTA = LETTERA.replace("Due scatole complete", "Di questo vi porto due scatole")
s_ = {"pc_id": "PC1", "chiesto": "Mettili nel catalogo, uno ce l'avevamo già: aggiungi le copie", "documenti_letti": {"Documenti/lettera.docx": PORTA}}
O.elenco_visto.segna(s_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Titolo | Copie)\n1. voce di elenco: 1 | Volpe | 4\n2. voce di elenco: 2 | Pirati a merenda | 1\n3. voce di elenco: 3 | Gatti | 2"})
ver("diventa 3" in G.confronto(s_), "le copie: una che c'era piu' due")
# le copie di quella che c'era gia' le mette l'app: l'AI diceva «portate a 3» senza aver aperto la scheda (AI vera, 27/12/2026)
s2_ = {"pc_id": "PC1", "sul_pc": True, "nomi_attivi": "pc_passi pc_ognuno", "chiesto": "Mettili nel catalogo, uno ce l'avevamo già", "documenti_letti": {"Documenti/lettera.docx": PORTA}}
O.elenco_visto.segna(s2_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Titolo | Copie)\n1. voce di elenco: 1 | Volpe | 4\n2. voce di elenco: 2 | Pirati a merenda | 1\n8. pulsante: Nuovo gioco...\n9. pulsante: Apri scheda..."})
d_ = G.detto([({"Titolo": "Pirati a Merenda", "Copie": "3"}, "2 | Pirati a merenda | 1")], lambda r: r["Titolo"], O.elenco_visto._elenco(s2_, "pc_clicca_elemento", {}), stato=s2_)
fai_ = G.adesso(s2_)
ver("diventa 3" in d_ and fai_ and fai_[0] == "pc_passi" and [(p["fai"], p["nome"], p.get("testo")) for p in fai_[1]["passi"]] == [("clicca", "2 | Pirati a merenda | 1", None), ("clicca", "Apri scheda...", None), ("scrivi", "Copie", "3")]
    and "Finche' non e' salvata" in s2_["nota_dopo"], "la scheda che c'era gia': aperta dall'app, con le copie giuste", fai_)
ver(G.adesso(s2_) is None, "una volta sola")
G.detto([({"Titolo": "Volpe"}, "1 | Volpe | 4")], lambda r: r["Titolo"], O.elenco_visto._elenco(s2_, "pc_clicca_elemento", {}), stato=s2_)
ver(G.adesso(s2_) is None, "se la lettera non dice quante, la apre l'AI e guarda")
O.elenco_visto.segna(s_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Scheda n. 7» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo (contiene «Pirati a merenda»)\n2. campo di testo: Copie (contiene «1»)\n3. pulsante: Salva"})
d_ = G.fermo(s_, "pc_scrivi_testo", {"nome": "Copie", "numero": 2, "testo": "2"})
ver(d_.startswith("NON SCRITTO") and '"testo": "3"' in d_ and G.fermo(s_, "pc_scrivi_testo", {"nome": "Copie", "numero": 2, "testo": "2"}) == "" and G.fermo(s_, "pc_scrivi_testo", {"nome": "Copie", "numero": 2, "testo": "3"}) == "", "scrive solo quelle nuove: glielo dice una volta", d_)
from app import campi_della_scheda as CS  # noqa: E402
# e la apre appena ha confrontato, prima che l'AI risponda «ora ce n'e' 3» (AI vera, 27/12/2026)
def _subito(chiesto):
    s = {"pc_id": "PC1", "sul_pc": True, "nomi_attivi": "pc_passi pc_ognuno", "chiesto": chiesto, "documenti_letti": {"Documenti/lettera.docx": PORTA}}
    O.elenco_visto.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Titolo | Copie)\n1. voce di elenco: 1 | Volpe | 4\n2. voce di elenco: 2 | Pirati a merenda | 1\n3. voce di elenco: 3 | Gatti | 2\n8. pulsante: Nuovo gioco...\n9. pulsante: Apri scheda..."})
    G.confronto(s)
    return s
s3_ = _subito("Mettili nel catalogo, uno ce l'avevamo già: aggiungi le copie")
fai_ = G.adesso(s3_)
ver(fai_ and [p.get("testo") for p in fai_[1]["passi"]] == [None, None, "3"] and G.adesso(s3_) is None, "dopo il confronto la scheda la apre l'app, una volta", fai_)
O.elenco_visto.segna(s3_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: N. | Titolo | Copie)\n1. voce di elenco: 1 | Volpe | 4\n2. voce di elenco: 2 | Pirati a merenda | 3\n3. voce di elenco: 3 | Gatti | 2\n8. pulsante: Nuovo gioco...\n9. pulsante: Apri scheda..."})
d_ = G.detto([({"Titolo": "Pirati a Merenda", "Copie": "2"}, "2 | Pirati a merenda | 3")], lambda r: r["Titolo"], O.elenco_visto._elenco(s3_, "pc_clicca_elemento", {}), stato=s3_)
ver("diventa" not in d_ and "e' a posto" in d_ and G.adesso(s3_) is None, "gia' portate a 3: non diventano 5", d_)
O.elenco_visto.segna(s3_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Scheda n. 2» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo (contiene «Pirati a merenda»)\n2. campo di testo: Copie (contiene «3»)\n3. pulsante: Salva"})
ver(G.fermo(s3_, "pc_scrivi_testo", {"nome": "Copie", "numero": 2, "testo": "2"}).startswith("NON SCRITTO: in «Copie» c'e' gia' 3") and G.fermo(s3_, "pc_scrivi_testo", {"nome": "Copie", "numero": 2, "testo": "3"}) == "", "ne' riscritte sbagliate")
ver(G.adesso(_subito("Mettili nel catalogo")) is None, "se non ha detto che uno c'era gia', no")
s3_ = _subito("Mettili nel catalogo")
s3_["chiesto"] = "Mettili nel catalogo, uno ce l'avevamo già"
O.elenco_visto.segna(s3_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Scheda n. 2» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo (contiene «Pirati a merenda»)\n2. campo di testo: Copie (contiene «1»)\n3. pulsante: Salva"})
G.detto([({"Titolo": "Pirati a Merenda", "Copie": "3"}, "2 | Pirati a merenda | 1")], lambda r: r["Titolo"], O.elenco_visto._elenco(s3_, "pc_clicca_elemento", {}), stato=s3_)
fai_ = G.adesso(s3_)
ver(fai_ and fai_[1]["passi"] == [{"fai": "scrivi", "nome": "Copie", "testo": "3", "sostituisci": True}], "la sua scheda e' gia' davanti: ci scrive solo il numero", fai_)
s3_ = _subito("Mettili nel catalogo, uno ce l'avevamo già")
async def _niente(*_x):
    return "Finestra «Ludoteca». Per cliccare usa pc_clicca_elemento con numero e nome.\n(Tabella, colonne: N. | Titolo | Copie)\n1. voce di elenco: 1 | Volpe | 4\n2. voce di elenco: 2 | Pirati a merenda | 1\n3. voce di elenco: 3 | Gatti | 2\n8. pulsante: Nuovo gioco..."
r_ = asyncio.run(O.esegui(s3_, {"dove": "schermo", "fai": "leggi", "voci": ["Isole di Nebbia", "Il Mulino Matto"]}, _niente))
ver(r_.startswith("GIA' CONTROLLATO") and '"numero": 8' in r_ and "compila" in r_, "cerca quelli che l'app ha gia' cercato: li registra e basta", r_)
r_ = asyncio.run(O.esegui(s3_, {"dove": "schermo", "fai": "leggi", "voci": ["Un altro gioco"]}, _niente))
ver(not r_.startswith("GIA' CONTROLLATO"), "un altro titolo si cerca", r_)
from app import rimaste_fuori as RF_  # noqa: E402
# un «sì sì» dell'utente, e le copie appena aggiunte non si aggiungono di nuovo (AI vera, 27/12/2026: da 3 a 5)
p_ = _subito("Mettili nel catalogo, uno ce l'avevamo già")
p_["detti_prima"] = [("user", "Mettili nel catalogo"), ("assistant", "Pirati a Merenda c'era già: copie da 1 a 3.")]
p_["confronti_detti"], p_["da_ritoccare"], p_["ritoccati_qui"] = set(), [], {}
d_ = G.confronto(p_)
ver(G.adesso(p_) is None and "diventa" not in d_ and "non si aggiunge altro" in d_, "ne aveva gia' parlato: le copie non si contano due volte", d_)
p_["detti_prima"] = [("assistant", "Ho letto la lettera: procedo?")]
p_["confronti_detti"] = set()
ver("diventa 3" in G.confronto(p_) and G.adesso(p_), "se prima non ne aveva parlato, si fanno")
# scritto solo il titolo, e salva (AI vera, 27/12/2026)
NUOVA_ = "Adesso, finestra «Nuovo gioco» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Titolo (contiene «Isole di Nebbia»)\n2. campo di testo: Giocatori, minimo (contiene «1»)\n3. campo di testo: Giocatori, massimo (contiene «1»)\n4. campo di testo: Durata (minuti) (contiene «0»)\n5. campo di testo: Note\n6. pulsante: Salva"
v_ = {"pc_id": "PC1", "chiesto": "Mettili nel catalogo", "titoli_pc": ["Ludoteca", "Nuovo gioco"], "documenti_letti": {"Documenti/lettera.docx": "Isole di Nebbia. Si gioca da 2 a 5, dagli 8 anni in su. Una partita dura 45 minuti. C'è tutto."}}
O.elenco_visto.segna(v_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": NUOVA_})
v_["titoli_pc"] = ["Ludoteca", "Nuovo gioco"]
G.fermo(v_, "pc_scrivi_testo", {"numero": 1, "nome": "Titolo", "testo": "Isole di Nebbia"})
SA_ = {"numero": 6, "nome": "Salva"}
d_ = G.fermo(v_, "pc_clicca_elemento", SA_)
ver(d_.startswith("NON SALVATO ANCORA") and "da 2 a 5" in d_ and "«Durata (minuti)»" in d_ and "«Note»" not in d_, "mezza vuota: dice che cosa manca, con le parole del documento", d_)
ver(G.fermo(v_, "pc_clicca_elemento", SA_) == "", "una volta sola")
v_["mezze_vuote_dette"] = set()
for c_ in ("Titolo", "Giocatori, minimo", "Giocatori, massimo"):
    G.fermo(v_, "pc_scrivi_testo", {"nome": c_, "testo": "2" if c_ != "Titolo" else "Isole di Nebbia"})
ver(G.fermo(v_, "pc_clicca_elemento", SA_) == "", "quasi piena: si salva")
tit_ = s3_["da_registrare"][0]
ver(len(tit_) >= 2 and RF_.nota(s3_, "Fatto, ci sono tutti.") == "", "non ne ha scritto nessuno: ci pensano gli altri controlli", tit_)
s3_["scritti_pc"] = list(tit_[:-1])
ver(tit_[-1] in RF_.nota(s3_, "Fatto, ci sono tutti.") and "non le ho registrate: " + tit_[-1] in RF_.verita(s3_, "Fatto, ci sono tutti."), "l'ultimo non l'ha mai scritto: lo dice", RF_.nota(s3_, "Fatto, ci sono tutti."))
ver(RF_.nota(s3_, f"Non ho registrato «{tit_[-1]}».") == "", "se lo ammette, basta")
s3_["scritti_pc"] = list(tit_)
ver(RF_.nota(s3_, "Fatto, ci sono tutti.") == "" and RF_.verita(s3_, "Fatto.") == "", "scritti tutti: zitto")
r_ = [{"Titolo": "Il Mulino Matto", "Giocatori, minimo": "1", "Giocatori, massimo": "2"}]
CS.solo_per({1: ("campo di testo", "Giocatori, minimo", ""), 2: ("campo di testo", "Giocatori, massimo", "")}, r_, {"a": LETTERA})
ver(r_[0]["Giocatori, minimo"] == "2", "«solo per due»: anche il minimo e' due", r_)
# ---------------------------------------------------------------- la ludoteca del 27/12/2026: un «no» dell'app contato per un sì, i numeri di un altro gioco, la scheda doppia
from app import numeri_del_documento as ND, ragionamento as RA, tabelle as TB  # noqa: E402
ver(RA.fallito("pc_clicca_elemento", "NON SALVATO ANCORA: di «Gufi» il documento dice che manca qualcosa") and RA.fallito("pc_clicca_elemento", "NON SALVATO: «Gufi» c'e' gia'"), "«NON SALVATO» e' un no")
q_ = RA.Quaderno("x")
q_.registra("pc_clicca_elemento", {"nome": "Salva"}, "NON SALVATO ANCORA: manca la spunta")
ver(not q_.gia_fallito("pc_clicca_elemento", {"nome": "Salva"}), "messa la spunta, «Salva» si ripreme")
class ConUnNo(Ludoteca):
    async def uno(self, stato, nome, a):
        if nome == "pc_clicca_elemento" and a.get("nome") == "Salva" and self.dentro["Titolo"] == "Gufi" and self.aperta:
            return "NON SALVATO ANCORA: di «Gufi» il documento dice che manca qualcosa, e la casella non e' spuntata."
        return await super().uno(stato, nome, a)
L_, s_ = ConUnNo(False), {"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo"}
r_ = asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [{"Titolo": "Nebbia", "Scaffale": "D"}, {"Titolo": "Gufi", "Scaffale": "D"}, {"Titolo": "Mulino", "Scaffale": "D"}]}, L_.uno))
ver(L_.giochi[1:] == ["Nebbia | D | 1"] and "REGISTRATE 1 RIGHE SU 3, POI FERMO («Gufi" in r_, "una riga che l'app non ha salvato non e' registrata", (L_.giochi, r_[:300]))
DOC_ = {"l": "La Volpe Smemorata. Da 3 a 8 giocatori, dai 10 anni. Un'ora e mezza.\nLa Torre dei Gufi. Da 2 a 4 giocatori, dai 6 anni. Manca un gufo blu, ma si gioca lo stesso.\nIsole di Nebbia. Si gioca da 2 a 5, dagli 8 anni in su."}
def _numeri(detto="", **altro):
    r = {"Titolo": "La Volpe Smemorata", "Giocatori, minimo": "2", "Giocatori, massimo": "4", "Età minima (anni)": "8", "Copie": "1", **altro}
    ND.correggi(r, DOC_, detto)
    return [r[k] for k in ("Giocatori, minimo", "Giocatori, massimo", "Età minima (anni)", "Copie")]
ver(_numeri() == ["3", "8", "10", "1"], "giocatori ed eta' sono quelli della sua riga", _numeri())
ver(_numeri(Titolo="Isole di Nebbia") == ["2", "5", "8", "1"], "«si gioca da 2 a 5, dagli 8 anni in su»", _numeri(Titolo="Isole di Nebbia"))
ver(_numeri(Titolo="Un gioco mai visto") == ["2", "4", "8", "1"] and _numeri("mettilo per 4 al massimo")[1] == "4", "di una voce che non c'e', o di un numero detto dall'utente, non si tocca niente")
ver(ND.correggi({"Nome": "Corso Nuoto", "Partecipanti, minimo": "4"}, {"a": "Corso Nuoto. Da 6 a 10 anni, da 5 a 12 partecipanti, da 3 a 4 volte"}) == [], "due forchette: zitto")
MA_ = {1: ("campo di testo", "Titolo", ""), 2: ("casella", "Mancano dei pezzi", "non spuntata")}
r_ = [{"Titolo": "La Torre dei Gufi", "Copie": "1"}, {"Titolo": "Isole di Nebbia", "Copie": "1"}, {"Titolo": "Altro", "Note": "Manca un dado"}]
G.con_la_casella(MA_, r_, DOC_)
ver([x.get("Mancano dei pezzi") for x in r_] == ["sì", None, "sì"], "la casella che l'AI non ha nominato la mette l'app, solo dove manca qualcosa", r_)
NO_ = "Mettili nel catalogo. Uno mi sa che ce l'avevamo già: se è così non fargli un'altra scheda, aggiungi solo le copie"
for chi_, quante_ in ((NO_, [1, 1, 1]), ("Mettili nel catalogo, uno ce l'avevamo già", [1, 0, 0])):
    s_, _d = _confronta(chi_, "Una riga.")
    e_ = O.elenco_visto._elenco(s_, "pc_clicca_elemento", {})
    ver([len(G.c_e_gia(s_, e_, [{"Titolo": "Pirati a Merenda"}])) for _ in range(3)] == quante_, f"rimandata uguale: {chi_[-40:]}")
s_, e_ = _confronta(NO_, "x")[0], {**e_, 40: ("campo di testo", "Titolo", "Pirati a merenda")}
ver([len(G.c_e_gia(s_, e_, [{"Titolo": "Pirati a Merenda"}])) for _ in range(2)] == [1, 0], "la sua scheda e' aperta: si cambia")
def _riga(celle, larga=True):
    x, fuori_ = 0, [{"n": celle[0], "t": "ListItem", "z": (0, 0, 800, 20)}]
    for n_, c_ in enumerate(celle):
        fuori_.append({"n": c_, "t": "Text", "z": (0, 0, 800, 20) if larga and not n_ else (x, 0, x + 90, 20)})
        x += 100
    return [t for t, _z in TB._senza_doppi(fuori_[1:])]
for c_ in (["11", "Isole di Fuoco", "2 - 5", "1", "Completo"], ["1", "Il Gatto", "A", "1", "Completo"], ["12", "Domino", "2", "1"]):
    ver(_riga(c_) == c_ and _riga(c_, False) == c_, f"nessuna casella si perde: {c_[0]}", _riga(c_))
ver(TB._senza_doppi([{"n": "Mario Rossi", "t": "DataItem", "z": (0, 0, 100, 20)}, {"n": "Mario Rossi", "t": "Text", "z": (5, 2, 90, 18)}, {"n": "Rossi", "t": "Text", "z": (50, 2, 90, 18)}, {"n": "Roma", "t": "DataItem", "z": (100, 0, 200, 20)}])
    == [("Mario Rossi", (0, 0, 100, 20)), ("Roma", (100, 0, 200, 20))], "la casella di una pagina e la scritta che ha dentro: una volta sola")
# ogni «NON …» che l'app puo' rispondere o e' riconosciuto come un no, o sta qui sotto perche' vuol dire un'altra cosa
import pathlib  # noqa: E402
ALTRO_ = ("NON ANCORA MANDATO", "NON ANCORA STAMPATO", "NON C'E'", "NON CAMBIATA", "NON E' FINITA", "NON E' VERO", "NON ERA APERTO", "NON GUARDATO", "NON HO FATTO UN FILE NUOVO", "NON MENTIRE", "NON MOSTRATO", "NON RIAPERTA", "NON SERVE", "NON TROVATO")
nuovi_ = set()
for f_ in pathlib.Path(O.__file__).parent.glob("*.py"):
    for m_ in re.finditer(r"""(?:return \(?|= \(?|else )f?["'](NON [A-Z' ]{3,40}[^"'\n]{0,60})""", f_.read_text(encoding="utf-8")):
        if not m_[1].startswith(ALTRO_) and not RA.fallito("pc_clicca_elemento", m_[1] + " parole" * 60):
            nuovi_.add((f_.name, m_[1][:60]))
ver(not nuovi_, "ogni «NON …» dell'app e' riconosciuto come un no", sorted(nuovi_))
class Giocatori_(Ludoteca):
    CAMPI = ("Titolo", "Giocatori, minimo", "Giocatori, massimo")

    def __init__(self):
        super().__init__(False)
        self.scritte_ = []

    def elenco(self):
        if not self.aperta:
            return super().elenco()
        return ("Adesso, finestra «Nuovo gioco» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{n}. campo di testo: {c}" + (f" (contiene «{self.dentro[c]}»)" if self.dentro[c] else "") for n, c in enumerate(self.CAMPI, 1)) + "\n4. pulsante: Salva\n5. pulsante: Annulla")

    async def uno(self, stato, nome, a):
        if nome == "pc_scrivi_testo":
            self.scritte_.append((a.get("nome"), a.get("testo")))
        era, detto = self.aperta, await super().uno(stato, nome, a)
        if self.aperta and not era:   # la scheda nuova parte da «1»
            self.dentro.update(dict.fromkeys(self.CAMPI[1:], "1"))
            O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
            return "Cliccato.\n\n" + self.elenco()
        return detto
L_, s_ = Giocatori_(), {"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo"}
R_ = [{"Titolo": "Nebbia", "Giocatori": "2 a 5"}, {"Titolo": "Gufi", "Giocatori": "2 a 4"}, {"Titolo": "Mulino", "Giocatori": "2 a 6"}]
asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [dict(x) for x in R_[:1]]}, L_.uno))
asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [dict(x) for x in R_]}, L_.uno))
ver(len(L_.giochi) == 4 and all(v for _c, v in L_.scritte_) and [v for c, v in L_.scritte_ if c.endswith("massimo")] == ["5", "4", "6"], "le righe gia' registrate non svuotano i campi delle altre", (L_.giochi, L_.scritte_))
# i giochi appena registrati, rimandati dall'AI: non e' «c'era gia', aggiungi le copie» (AI vera, 27/12/2026: tre copie anche a loro)
from app import gia_in_elenco as GQ  # noqa: E402
s_ = {}
GQ.registrata(s_, {"Titolo": "Isole di Nebbia", "Copie": "1"})
d_ = GQ.detto([({"Titolo": "Isole di Nebbia", "Copie": "1"}, "13 | Isole di Nebbia | 1"), ({"Titolo": "Pirati a merenda", "Copie": "2"}, "7 | Pirati a merenda | 1")], lambda r: r["Titolo"], {}, "schermo", s_)
ver("GIA' REGISTRATE DA TE" in d_ and "«Isole di Nebbia»" in d_ and "NON registrata: «Isole" not in d_ and "NON registrata: «Pirati a merenda»" in d_, "appena registrati: non dice di aprirli e di aggiungere copie; quello che c'era davvero sì", d_)
# ---- i giocatori non li ha nominati, e nella scheda nuova restavano «1» e «1», com'era il modulo (AI vera, 27/12/2026)
from app import durate as DU  # noqa: E402
MOD_ = {1: ("campo di testo", "Titolo", ""), 2: ("campo di testo", "Giocatori, minimo", "1"), 3: ("campo di testo", "Giocatori, massimo", "1"), 4: ("campo di testo", "Età minima (anni)", "0"), 5: ("campo di testo", "Copie", "1"), 6: ("pulsante", "Salva", "")}
LET_ = {"l": DOC_["l"] + "\nIl Mulino Matto. È solo per due, dai 7 anni, un quarto d'ora. Completo.\nCorso Nuoto. Solo per tre giorni."}
r_ = [{"Titolo": "Isole di Nebbia", "Età minima (anni)": "8", "Copie": "1"}, {"Titolo": "Il Mulino Matto"}, {"Titolo": "Corso Nuoto"}, {"Titolo": "Mai visto"}]
f_ = ND.riempi(MOD_, r_, LET_)
ver([(x.get("Giocatori, minimo"), x.get("Giocatori, massimo"), x.get("Età minima (anni)")) for x in r_] == [("2", "5", "8"), ("2", "2", "7"), (None, None, None), (None, None, None)] and len(f_) == 5, "i campi non nominati li riempie il documento; dove non si sa, niente", (r_, f_))
r_ = [{"Titolo": "Isole di Nebbia", "Giocatori, minimo": "3"}]
ND.riempi({**MOD_, 3: ("campo di testo", "Giocatori, massimo", "4")}, r_, LET_)
ver(r_[0] == {"Titolo": "Isole di Nebbia", "Giocatori, minimo": "3", "Età minima (anni)": "8"}, "quello che ha scritto l'AI, o che c'era gia', qui non si tocca", r_)
p_ = [{"fai": "scrivi", "nome": "Titolo", "testo": "Isole di Nebbia"}, {"fai": "scrivi", "nome": "Copie", "testo": "1"}, {"fai": "clicca", "nome": "Salva"}]
DU.mancanti(MOD_, p_, LET_)
ver([(x["nome"], x.get("testo")) for x in p_] == [("Titolo", "Isole di Nebbia"), ("Copie", "1"), ("Giocatori, minimo", "2"), ("Giocatori, massimo", "5"), ("Età minima (anni)", "8"), ("Salva", None)], "anche a gesti, prima di «Salva»", p_)
p_ = [{"fai": "scrivi", "nome": "Titolo", "testo": "Isole di Nebbia"}, {"fai": "scrivi", "nome": "Copie", "testo": "3"}, {"fai": "clicca", "nome": "Salva"}]
ver(DU.mancanti({**MOD_, 1: ("campo di testo", "Titolo", "Isole di Nebbia")}, p_, LET_) == [] and len(p_) == 3 and DU.mancanti(MOD_, p_[:2], LET_) == [] and DU.mancanti({}, p_, LET_) == [], "una scheda che c'era gia', o senza «Salva»: niente")

TRE = [{"Titolo": "Nebbia", "Scaffale": "D"}, {"Titolo": "VOLPE", "Scaffale": "D"}, {"Titolo": "Gufi", "Scaffale": "D"}]
for detto_, giusti in (("Metti i giochi nel catalogo, uno mi sa che ce l'avevamo già", ["Nebbia | D | 1", "Gufi | D | 1"]), ("Metti i giochi nel catalogo", ["Nebbia | D | 1", "VOLPE | D | 1", "Gufi | D | 1"])):
    L_, s_ = Ludoteca(False), {"pc_id": "PC1", "chiesto": detto_, "user_message": detto_}
    r = asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [dict(x) for x in TRE]}, L_.uno))
    ver(L_.giochi[1:] == giusti and ("c'e' gia': «Volpe | A | 1»" in r) == (len(giusti) == 2), f"«{detto_[27:]}»: registrati {len(giusti)}", (L_.giochi, r[:800]))
s_ = {"chiesto": "Aggiungi la volpe, se non c'è già"}
E_ = E(("voce di elenco", "7 | Volpe | A | 1", ""), ("voce di elenco", "8 | Gufi | A", ""), ("voce di elenco", "9 | Gufi | B", ""))
ver([x for _r, x in G.c_e_gia(s_, E_, [{"Titolo": "Volpe"}, {"Titolo": "Gufi"}, {"Titolo": "7"}])] == ["7 | Volpe | A | 1"] and not G.c_e_gia(s_, E_, [{"Titolo": "Volpe"}]), "una sola riga con quel nome, e lo si dice una volta")
for nota, no, vale in (("Dono, manca un gufo blu ma si gioca lo stesso", "no", "sì"), ("Non manca niente", "no", "no"), ("Completo, nessun pezzo mancante", False, False), ("Manca una pedina", False, "sì"), ("Manca una pedina", "", ""), ("Ci manca tanto la nonna? no", "sì", "sì")):
    r_ = [{"Titolo": "x y", "Mancano dei pezzi": no, "Note": nota}]
    G.manca(r_)
    ver(r_[0]["Mancano dei pezzi"] == vale, f"«{nota}» → {vale!r}", r_)
r_ = [{"Titolo": "Manca la luna", "Scaffale": "no"}]
ver(not G.manca(r_), "se non c'e' una casella per quello non si tocca niente", r_)

# ---------------------------------------------------------------- davanti c'e' la cartella dei Documenti, e le righe hanno i nomi delle colonne dell'elenco, non dei campi (27/12/2026, con un'AI vera)
class Catalogo(Ludoteca):
    CAMPI = ("Titolo", "Giocatori, minimo", "Giocatori, massimo", "Età minima (anni)", "Durata (minuti)", "Scaffale", "Mancano dei pezzi")
    CARTELLA = ("Adesso, finestra «Documents - File Explorer» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: Name | Date modified | Type | Size)\n1. voce di elenco: lettera giochi.docx | 27/12/2026 17:27 | DOCX File | 2 KB\n"
                "2. campo di testo: Address Bar\n3. pulsante: New\n4. pulsante: Copy")

    def __init__(self, dietro=True):
        super().__init__(False)
        self.dietro, self.giochi = dietro, ["1 | Volpe | 2 - 4 | 5+ | 15 min | A | Completo"]

    def elenco(self):
        if self.dietro:
            return self.CARTELLA
        if self.aperta:
            n = len(self.CAMPI)
            return ("Adesso, finestra «Nuovo gioco» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. campo di testo: {c}" + (f" (contiene «{self.dentro[c]}»)" if self.dentro[c] else "") for i, c in enumerate(self.CAMPI, 1))
                    + f"\n{n + 1}. pulsante: Salva\n{n + 2}. pulsante: Annulla")
        return super().elenco()

    async def uno(self, stato, nome, a):
        if nome == "pc_finestre" and a.get("porta_davanti") == "Ludoteca":
            self.dietro = False
            O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
            return "Ora e' davanti «Ludoteca».\n\n" + self.elenco()
        if nome == "pc_clicca_elemento" and a.get("nome") == "Salva" and self.aperta:
            self.giochi.append(" | ".join(self.dentro.values()))
            self.aperta = False
            O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
            return "Cliccato «Salva». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Ludoteca».)\n\n" + self.elenco()
        return await super().uno(stato, nome, a)


COLONNE = [{"Titolo": "Nebbia", "Giocatori": "2 - 5", "Età": "8+", "Durata": "15 min", "Scaffale": "D", "Stato": "Completo"}, {"Titolo": "Mulino Matto", "Giocatori": "2", "Età": "7+", "Durata": "15 min", "Scaffale": "D", "Stato": "Completo"},
           {"Titolo": "Torre dei Gufi", "Giocatori": "2 - 4", "Età": "6+", "Durata": "20 min", "Scaffale": "D", "Stato": "Completo"}]
LETTERA = {"Documenti/lettera giochi.docx": "Care ragazze,\nNebbia. Si gioca da 2 a 5, dagli 8 anni in su. Una partita dura tre quarti d'ora. C'è tutto.\nMulino Matto. Solo per due, dai 7 anni, un quarto d'ora. Completo.\n"
           "Torre dei Gufi. Da 2 a 4 giocatori, dai 6 anni, venti minuti a partita. Manca un gufo blu, ma si gioca lo stesso."}
C_ = Catalogo()
s_ = {"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo", "user_message": "Metti i giochi nel catalogo", "documenti_letti": LETTERA}
C_.dietro = False
O.elenco_visto.segna(s_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": C_.elenco()})
C_.dietro = True
O.elenco_visto.segna(s_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": C_.elenco()})
r = asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [dict(x) for x in COLONNE]}, C_.uno))
ver([[x.strip() for x in g.split("|")] for g in C_.giochi[1:]] == [["Nebbia", "2", "5", "8", "45", "D", "no"], ["Mulino Matto", "2", "2", "7", "15", "D", "no"], ["Torre dei Gufi", "2", "4", "6", "20", "D", "sì"]],
    "torna al catalogo, e ogni colonna va nei suoi campi: tre quarti d'ora sono 45, e manca un gufo", (C_.giochi, r[:900]))
from app import campi_della_scheda as CS  # noqa: E402
F_ = E(("campo di testo", "Titolo", ""), ("campo di testo", "Giocatori, minimo", ""), ("campo di testo", "Giocatori, massimo", ""))
for testo_, minimo, massimo, vale in (("Mulino Matto. È solo per due, dai 7 anni.", "2", "", "2"), ("Mulino Matto. Dai 2 in su.", "2", "", ""), ("Mulino Matto. È solo per due.", "2", "4", "4"), ("Mulino Matto. È solo per tre.", "2", "", "")):
    r_ = [{"Titolo": "Mulino Matto", "Giocatori, minimo": minimo, "Giocatori, massimo": massimo}]
    CS.solo_per(F_, r_, {"x": testo_})
    ver(r_[0]["Giocatori, massimo"] == vale, f"«{testo_}»: massimo {vale or 'vuoto'}", r_)
# la prima chiamata torna indietro per un campo sbagliato: che uno c'era gia' lo si dice alla seconda
L_, s_ = Ludoteca(False), {"pc_id": "PC1", "chiesto": "Metti i giochi nel catalogo, uno mi sa che ce l'avevamo già", "user_message": "x"}
r1 = asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [{**x, "Peso netto": "3"} for x in TRE]}, L_.uno))
r = asyncio.run(O.esegui(s_, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [dict(x) for x in TRE]}, L_.uno))
ver(r1.startswith("Errore") and L_.giochi[1:] == ["Nebbia | D | 1", "Gufi | D | 1"] and "c'e' gia'" in r, "dopo una chiamata sbagliata il doppione si ferma ancora", (r1[:200], L_.giochi, r[:400]))
F_ = E(("campo di testo", "Titolo", ""), ("campo di testo", "Giocatori", ""), ("campo di testo", "Stato", ""), ("campo di testo", "Note", ""))
r_ = [{"Titolo": "Nebbia", "Giocatori": "2 - 5", "Stato": "Completo", "Note": "8+"}]
CS.adatta(F_, r_, lambda k: O._campo(F_, k))
ver(r_ == [{"Titolo": "Nebbia", "Giocatori": "2 - 5", "Stato": "Completo", "Note": "8+"}], "se i campi si chiamano cosi' non cambia niente", r_)
F_, r_ = E(("campo di testo", "Titolo", ""), ("campo di testo", "Giocatori, minimo", ""), ("campo di testo", "Giocatori, massimo", "")), [{"Titolo": "Nebbia", "Giocatori minimo": "2", "Giocatori massimo": "5"}]
CS.adatta(F_, r_, lambda k: O._campo(F_, k))
ver(r_ == [{"Titolo": "Nebbia", "Giocatori, minimo": "2", "Giocatori, massimo": "5"}], "la virgola che manca non conta", r_)
ver(CS.torna({"titoli_pc": ["B"], "righe_delle_finestre": {(("schermo", ""), "A"): ["x | y"], (("schermo", ""), "C"): ["z | y"]}}) == "", "due finestre possibili: non indovina")

# ---------------------------------------------------------------- tre registrate su cinque, e «Fatto, sono tutte inserite» (27/12/2026, con un'AI vera)
from app import rimaste_fuori as RF  # noqa: E402


class Schizzinosa(Ludoteca):
    no = "Gufi"

    async def uno(self, stato, nome, a):
        if nome == "pc_clicca_elemento" and a.get("nome") == "Salva" and self.aperta and self.dentro["Titolo"] == self.no:
            O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
            return "NON ACCETTATO: hai premuto «Salva», ma il programma ha risposto «Lo scaffale non torna.», e nella finestra non e' stato registrato niente.\n\n" + self.elenco()
        return await super().uno(stato, nome, a)


def tre():
    L, s = Schizzinosa(False), {"pc_id": "PC1", "sul_pc": True, "chiesto": "Metti i giochi nel catalogo", "user_message": "Metti i giochi nel catalogo"}
    a = {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "righe": [{"Titolo": "Nebbia", "Scaffale": "D"}, {"Titolo": "Gufi", "Scaffale": "D"}, {"Titolo": "Mulino", "Scaffale": "D"}]}
    return L, s, a, asyncio.run(O.esegui(s, a, L.uno))


L_, s_, a_, r = tre()
BUGIA = "Fatto: Nebbia, Gufi e Mulino sono nel catalogo, tutte inserite."
ver("REGISTRATE 1 RIGHE SU 3" in r and RF.restano(s_) == ["Gufi", "Mulino"], "quali restano lo sa l'app", (r[:200], RF.restano(s_)))
d = RF.nota(s_, BUGIA)
ver("«Gufi», «Mulino» non sono registrate" in d and '"Mulino"' in d and "Nebbia" not in d, "si rimanda indietro, con la chiamata pronta e solo quelle due", d)
ver("Gufi" in F.manca(s_, BUGIA), "e' il primo dei controlli prima di rispondere", F.manca(s_, BUGIA)[:300])
ver(F.la_verita(s_, BUGIA).endswith("Attenzione: queste schede non le ho registrate: Gufi, Mulino."), "se insiste, la verita' sta in fondo", F.la_verita(s_, BUGIA))
for onesta in ("Ne ho messa una. Gufi e Mulino non le ho registrate: il programma non accetta lo scaffale.", "Ho messo Nebbia. Ne restano due, il programma non le prende."):
    ver(RF.nota(s_, onesta) == "" and RF.verita(s_, onesta) == "", f"se lo dice lui va bene: {onesta[:50]}")
L_.no = ""
r = asyncio.run(O.esegui(s_, a_, L_.uno))
ver(RF.restano(s_) == [] and RF.nota(s_, BUGIA) == "" and RF.CHIAVE not in s_, "richiamata e andata: non resta niente", (r[:300], s_.get(RF.CHIAVE)))
L_, s_, a_, r = tre()
RF.premuto(s_, "pc_clicca_elemento", {"nome": "Salva"}, "NON ACCETTATO: …")
ver(RF.restano(s_) == ["Gufi", "Mulino"], "un «Salva» rifiutato non conta")
RF.premuto(s_, "pc_clicca_elemento", {"nome": "pulsante: Salva"}, "Cliccato «Salva».")
ver(RF.restano(s_) == ["Mulino"], "corretta a mano e salvata: ne resta una", RF.restano(s_))
O.elenco_visto.segna(s_, "PC1", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Ludoteca» (usa questi numeri con pc_clicca_elemento):\n1. voce di elenco: Mulino | D | 1\n2. voce di elenco: Gufi | D | 1"})
ver(RF.restano(s_) == [], "se nell'elenco si vedono, ci sono", RF.restano(s_))

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
