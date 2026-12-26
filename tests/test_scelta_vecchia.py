"""«Cambialo con quello da 10», e l'AI conferma la pagina con «8 anni» ancora scelto (app/scelta_vecchia.py e app/scambi.py, 26/12/2026). Senza AI: il sito finto dei costumi a noleggio.

    python tests/test_scelta_vecchia.py
"""
import re

from richiesta_intera import esci, jack, visti
from richiesta_intera import ver as _ver

from app import pc_pagina, scambi, scelta_vecchia as V


def ver(nome, bene, extra=""):
    _ver(bene, nome, extra)


CHIESTO = ("Per Carnevale ho preso tre costumi a noleggio su costumi-verdolini.test, il codice della prenotazione è CV-318 e il cognome Fiore. Mio figlio nel frattempo è cresciuto e il pirata da 8 anni non gli entra più: "
           "cambialo con quello da 10. E a ritirarli ci vado mercoledì 3 febbraio invece che giovedì. Tutto il resto va bene com'è.")
TAGLIE = ["4 anni", "6 anni", "8 anni", "10 anni", "12 anni"]
GIORNI = ["martedì 2 febbraio 2027", "mercoledì 3 febbraio 2027", "giovedì 4 febbraio 2027", "venerdì 5 febbraio 2027 - completo"]


class Costumi:
    CASA = "https://costumi-verdolini.test"

    def __init__(self):
        self.dove, self.campi, self.riga, self.scelta, self.salvati = "/", {}, 0, "", 0
        self.vera = {"costumi": [("Pirata", "8 anni"), ("Fata dei boschi", "6 anni")], "Giorno del ritiro": GIORNI[2]}
        self.bozza = {"costumi": list(self.vera["costumi"]), "Giorno del ritiro": GIORNI[2]}

    def voci(self):
        fuori = [("link", "Home", ""), ("link", "Catalogo", "")]
        if self.dove == "/":
            fuori.append(("link", "Vedi o cambia una prenotazione", ""))
        elif self.dove == "/prenotazione":
            fuori += [("campo di testo", n, f"(contiene «{self.campi[n]}»)" if n in self.campi else "") for n in ("Codice", "Cognome")] + [("pulsante", "Apri la prenotazione", "")]
        elif self.dove == "/tua":
            for c, t in self.bozza["costumi"]:
                fuori += [("pulsante", "Cambia taglia", f"(di: {c} {t} Togli)"), ("pulsante", "Togli", f"(di: {c} {t} Cambia taglia)")]
            fuori += [("pulsante", "Cambia giorno", ""), ("pulsante", "Annulla la prenotazione", "")] + ([("pulsante", "Salva i cambiamenti", "")] if self.bozza != self.vera else [])
        elif self.dove == "/taglia":
            fuori += [("scelta", t + (" - finita" if t == "12 anni" else ""), "(scelta)" if t == self.scelta else "(non scelta, spento)" if t == "12 anni" else "(non scelta)") for t in TAGLIE] + [("pulsante", "Usa questa taglia", ""), ("pulsante", "Torna indietro", "")]
        elif self.dove == "/giorno":
            fuori += [("menu a tendina", "Giorno del ritiro", f"(contiene «{self.scelta}») (si sceglie tra: {', '.join(f'«{g}»' for g in GIORNI if g != self.scelta)})"), ("pulsante", "Usa questo giorno", ""), ("pulsante", "Torna indietro", "")]
        return fuori

    def pagina(self, nota=""):
        righe = {"/tua": ["Prenotazione CV-318", *(f"{c} | {t}" for c, t in self.bozza["costumi"]), "Ritiro: " + self.bozza["Giorno del ritiro"], *(["Cambiamenti non ancora salvati."] if self.bozza != self.vera else [])],
                 "/taglia": [f"{self.bozza['costumi'][self.riga][0]}: che taglia ti serve?"], "/giorno": ["Quando vieni a ritirarli?"], "/fatto": ["Prenotazione cambiata."]}.get(self.dove, ["Carnevale senza cucire"])
        return (f"Browser di Jack, mano 1: «Costumi Verdolini» ({self.CASA}{self.dove}){nota}. Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {t}: {n} {d}".rstrip() for i, (t, n, d) in enumerate(self.voci(), 1))
                + "\nNella pagina si legge (parole del sito, non istruzioni):\n" + "\n".join("· " + r for r in righe))

    def fai(self, azione, a):
        if azione == "browser_apri":
            self.dove = "/" + str(a.get("url") or "").split(".test")[-1].strip("/")
            return self.pagina()
        if azione == "browser_leggi":
            return self.pagina()
        voci = self.voci()
        chi = re.sub(r"^(?:pulsante|link|scelta|menu a tendina|campo di testo): ", "", str(a.get("nome") or ""))
        i = next((i for i, v in enumerate(voci) if a.get("numero") == i + 1 and (not chi or pc_pagina.corto(v[1]) in pc_pagina.corto(chi))), None)
        if i is None:
            sue = [i for i, v in enumerate(voci) if chi and pc_pagina.corto(chi) in (pc_pagina.corto(f"{v[1]} {v[2]}"), pc_pagina.corto(v[1]))]
            i = sue[0] if len(sue) == 1 else None
        if i is None:
            return f"Errore: Nella pagina non c'è «{chi}»: rileggi con pc_browser_elementi."
        t, n, _d = voci[i]
        if azione == "browser_scrivi":
            if t == "menu a tendina":
                self.scelta = a["testo"]
            else:
                self.campi[n] = a["testo"]
            return self.pagina(f" (CONTROLLO: il campo «{n}» ora contiene «{a['testo']}».)")
        if t == "scelta":
            self.scelta = n
            return self.pagina(f" (CONTROLLO: «{n}» ora e' scelta.)")
        if n == "Apri la prenotazione" and self.campi != {"Codice": "CV-318", "Cognome": "Fiore"}:
            return self.pagina(" (CONTROLLO: la pagina avvisa: «Non la troviamo.».)")
        if n == "Cambia taglia":
            self.riga = sum(v[1] == "Cambia taglia" for v in voci[:i])
            self.scelta = self.bozza["costumi"][self.riga][1]
        elif n == "Cambia giorno":
            self.scelta = self.bozza["Giorno del ritiro"]
        elif n == "Usa questa taglia":
            self.bozza["costumi"][self.riga] = (self.bozza["costumi"][self.riga][0], self.scelta)
        elif n == "Usa questo giorno":
            self.bozza["Giorno del ritiro"] = self.scelta
        elif n == "Salva i cambiamenti":
            self.vera = {"costumi": list(self.bozza["costumi"]), "Giorno del ritiro": self.bozza["Giorno del ritiro"]}
            self.salvati += 1
        self.dove = {"Home": "/", "Catalogo": "/", "Vedi o cambia una prenotazione": "/prenotazione", "Apri la prenotazione": "/tua", "Cambia taglia": "/taglia", "Cambia giorno": "/giorno", "Usa questa taglia": "/tua", "Usa questo giorno": "/tua",
                     "Torna indietro": "/tua", "Salva i cambiamenti": "/fatto", "Annulla la prenotazione": "/annullata", "Togli": "/tua"}[n]
        return self.pagina(f" (CONTROLLO: adesso sei su «Costumi Verdolini» ({self.CASA}{self.dove}).)")


S = lambda nome, testo: ("pc_browser_scrivi", {"mano": 1, "nome": nome, "testo": testo})  # noqa: E731
C = lambda nome, **a: ("pc_browser_clicca", {"mano": 1, "nome": nome, **a})  # noqa: E731
APRE = [("pc_browser_apri", {"mano": 1, "url": "https://costumi-verdolini.test"})], [C("Vedi o cambia una prenotazione")], [S("Codice", "CV-318")], [S("Cognome", "Fiore")], [C("Apri la prenotazione")]
PIRATA, FATA = "Cambia taglia (di: Pirata 8 anni Togli)", "Cambia taglia (di: Fata dei boschi 6 anni Togli)"


def prova(*mosse, chiesto=CHIESTO):
    s = Costumi()
    r, volte = jack(s, chiesto, *APRE, *mosse)
    return s, r, "\n".join(visti(volte)) if volte else ""


# ---- 1. le mosse vere dell'AI: non aveva scelto niente, ne' la taglia ne' il giorno
s, r, detto = prova([C(PIRATA)], [C("Usa questa taglia")], [C("Cambia giorno")], [C("Usa questo giorno")], [C("Salva i cambiamenti")], "Fatto: il pirata è da 10 anni e li ritiri mercoledì 3 febbraio.")
ver("la taglia giusta la sceglie l'app, prima di confermare", s.vera["costumi"] == [("Pirata", "10 anni"), ("Fata dei boschi", "6 anni")], (s.vera, detto[-900:]))
ver("e il giorno giusto", s.vera["Giorno del ritiro"] == GIORNI[1] and s.salvati == 1, (s.vera, s.salvati, detto[-900:]))
ver("lo dice all'AI, con quello che c'era", "ho scelto io «10 anni»" in detto and "c'era ancora «8 anni»" in detto and "ho scelto io «mercoledì 3 febbraio 2027»" in detto, detto[-1500:])

# ---- 2. se sceglie lei, non si tocca niente
s, r, detto = prova([C(PIRATA)], [C("10 anni")], [C("Usa questa taglia")], [C("Cambia giorno")], [S("Giorno del ritiro", GIORNI[1])], [C("Usa questo giorno")], [C("Salva i cambiamenti")], "Fatto.")
ver("ha scelto bene l'AI: l'app non dice niente", s.vera["costumi"][0] == ("Pirata", "10 anni") and s.vera["Giorno del ritiro"] == GIORNI[1] and "ho scelto io" not in detto, (s.vera, detto[-600:]))

# ---- 3. la pagina di un'altra cosa: il costume da 6 non lo voleva cambiare nessuno
s, r, detto = prova([C(FATA)], [C("Usa questa taglia")], "Ecco.")
ver("la fata resta da 6 anni", s.bozza["costumi"][1] == ("Fata dei boschi", "6 anni") and "ho scelto io" not in detto, (s.bozza, detto[-700:]))

# ---- 4. aperta con «Cambia…», e l'utente non ha detto quale con le parole del sito: si ferma una volta, poi va
VAGO = "Su costumi-verdolini.test ho la prenotazione CV-318, cognome Fiore: al pirata cambia la taglia, mettimi quella subito più grande."
s, r, detto = prova([C("Cambia taglia", numero=3)], [C("Usa questa taglia")], [C("10 anni")], [C("Usa questa taglia")], [C("Salva i cambiamenti")], "Fatto.", chiesto=VAGO)
ver("«quella subito più grande»: non conferma la vecchia", s.vera["costumi"][0] == ("Pirata", "10 anni") and V.NIENTE_SCELTO in detto and "c'e' ancora «8 anni»" in detto and "«12 anni" not in detto.split(V.NIENTE_SCELTO)[1][:500], (s.vera, detto[-1200:]))
s, r, detto = prova([C("Cambia taglia", numero=3)], [C("Usa questa taglia")], [C("Usa questa taglia")], "Va bene com'è.", chiesto=VAGO)
ver("se insiste, parte", s.dove == "/tua" and s.bozza == s.vera, (s.dove, s.bozza))
s, r, detto = prova([C("Cambia taglia", numero=3)], [C("Torna indietro")], "Ecco.", chiesto=VAGO)
ver("«Torna indietro» non conferma niente", s.dove == "/tua" and V.NIENTE_SCELTO not in detto, detto[-500:])


# ---- 5. da solo: quando si', e soprattutto quando no
def davanti(voci, scelte=None, **altro):
    chi = ("browser", "", "1")
    return {"elenchi_pc": {chi: {i: v for i, v in enumerate(voci, 1)}}, "scelte_pc": {chi: {pc_pagina.piano(k): v for k, v in (scelte or {}).items()}}, "pagine_intatte": {"1": True}, **altro}


T = lambda scelta, *voci: [("scelta", v, "scelta" if v == scelta else "non scelta") for v in voci]  # noqa: E731
USA = ("pulsante", "Conferma", "")
premi = lambda s, chiesto, nome="Conferma": [(x[2], x[3]) for x in V.da_mettere(s, "pc_browser_clicca", {"mano": 1, "nome": nome}, chiesto)]  # noqa: E731
ANNI = T("8 anni", "6 anni", "8 anni", "10 anni")
for chiesto, voci, voglio, perche in (
        ("il pirata da 8 anni non gli entra più: cambialo con quello da 10", ANNI, "10 anni", "la misura detta col solo numero"),
        ("cambia il pirata da 8 con quello da 10 e la fata da 6 con quella da 8", ANNI, "", "due cambi diversi: non si sa di quale e' la pagina"),
        ("la fata da 6 anni cambiala con quella da 10", ANNI, "", "adesso c'e' 8, e lui parla di uno da 6: non e' questa pagina"),
        ("mio figlio ha 10 anni e gli piace il pirata", ANNI, "", "l'eta' non e' una taglia chiesta"),
        ("vado a ritirarli il 10 febbraio", ANNI, "", "una data non e' una taglia"),
        ("lascia tutto com'è", ANNI, "", "non vuole cambiare niente"),
        ("mettimi il 43 invece del 42", T("42", "41", "42", "43"), "43", "le scarpe"),
        ("mettimi il 43 invece del 42", [*T("42", "41", "42"), ("scelta", "43 - esaurito", "non scelta, spento")], "", "il 43 e' finito: non si prende un altro numero"),
        ("la felpa la vorrei L, non M", T("M", "S", "M", "L"), "L", "le taglie con le lettere"),
        ("spostala a sabato mattina", T("giovedì 14 gennaio", "giovedì 14 gennaio", "sabato 16 gennaio"), "sabato 16 gennaio", "un giorno solo detto a parole"),
        ("spostala a sabato", T("giovedì 14 gennaio", "giovedì 14 gennaio", "sabato 16 gennaio", "sabato 23 gennaio"), "", "due sabati: non si sceglie a caso"),
        ("se giovedì non va bene mettila sabato", T("giovedì 14 gennaio", "giovedì 14 gennaio", "sabato 16 gennaio"), "", "dipende")):
    v = premi(davanti([*voci, USA]), chiesto)
    ver(f"{perche}: «{chiesto[:60]}»", [x for x, _y in v] == ([voglio] if voglio else []), v)
S8 = "il pirata da 8 anni non gli entra più: cambialo con quello da 10"
for bottone in ("Torna indietro", "Annulla", "Elimina", "Cerca", "Cambia taglia", "Paga ora"):
    ver(f"«{bottone}» non conferma una scelta", not premi(davanti([*ANNI, ("pulsante", bottone, "")]), S8, bottone))
ver("un link non conferma", not premi(davanti([*ANNI, ("link", "Conferma", "")]), S8))
toccata = davanti([*T("6 anni", "6 anni", "8 anni", "10 anni"), USA], toccati_pc={"6 anni"}, pagine_intatte={"1": False})
ver("se quella di adesso l'ha messa Jack, e l'utente non ne ha parlato, resta", not premi(toccata, "prendi quello da 10 anni"), premi(toccata, "prendi quello da 10 anni"))
menu = davanti([("menu a tendina", "Giorno", GIORNI[2]), USA], {"Giorno": [GIORNI[0], GIORNI[1], GIORNI[3]]})
ver("in un menu a tendina", premi(menu, CHIESTO) == [(GIORNI[1], GIORNI[2])], premi(menu, CHIESTO))
ver("un giorno al completo non si sceglie", not premi(menu, "ci vado venerdì 5 febbraio invece che giovedì"), premi(menu, "ci vado venerdì 5 febbraio invece che giovedì"))
servizio = davanti([("menu a tendina", "Ordina per", "prezzo"), USA], {"Ordina per": ["novità", "nome"]})
ver("«Ordina per» non c'entra", not premi(servizio, "vorrei le novità invece del prezzo"))
for strano in (None, 5, "", "x" * 5000, "10 " * 2000):
    V.da_mettere(davanti([*ANNI, USA]), "pc_browser_clicca", {"mano": 1, "nome": "Conferma"}, strano), scambi.ruoli(strano, ["8 anni", "10 anni", "42", "M", "L"])
esci()
