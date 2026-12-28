"""Il calendario che resta aperto sopra gli altri campi (28/12/2026): su Google Voli Jack ci ha girato intorno per sei minuti e poi ha detto all'utente di cliccare lui.
Una persona preme «Fine», o Esc, e va avanti: adesso anche Jack. Senza browser: pagina e gesti finti."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")
os.environ.setdefault("JACK_PC_DATI", tempfile.mkdtemp())
from app import pc_browser as b, pc_pagina as p  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


def el(nome, tipo="pulsante", dentro=True, **altro):
    return {"n": nome, "t": tipo, "i": altro.pop("i", 0), "s": altro.pop("s", ""), "vista": True, "y": altro.pop("y", 0), **({"d": 1} if dentro else {"sotto": 1}), **altro}


MESE = [el(str(g), y=100 + g) for g in range(1, 32)]
SOTTO = [el("Da dove vuoi partire?", "campo di testo", False, v="Bologna"), el("Dove vuoi andare?", "campo di testo", False, i=7), el("Cerca", "pulsante", False, i=8)]
GOOGLE = [*SOTTO, el("Partenza", "campo di testo", v="mar 9 feb"), el("Ritorno", "campo di testo"), el("Andata e ritorno", "menu a tendina", v="Andata e ritorno"), el("Reimposta"), *MESE, *MESE,
          el("Indietro", y=900), el("Avanti", y=901), el("Fine. Cerca voli di sola andata, con partenza in data 9 febbraio 2027", y=902, i=99)]


def pag(*voci, davanti="dicembre D L M M G V S 1 2 3"):
    return {"url": "https://voli.verdolini.it/", "titolo": "Voli", "davanti": davanti, "elementi": list(voci)}


def chi(*voci):
    e = p.del_calendario(pag(*voci))
    return e if not e else e["n"]


# ---- che cosa lo chiude
ver(chi(*GOOGLE).startswith("Fine. Cerca voli"), "«Fine. Cerca voli di sola andata…» chiude il calendario di Google", chi(*GOOGLE))
for nome in ("Fine", "Fatto", "Done", "Fertig", "Terminé", "Listo", "OK", "Chiudi", "Chiudi calendario", "Close", "×", "Close dialog"):
    ver(chi(*SOTTO, *MESE, el(nome)) == nome, f"«{nome}» lo chiude", chi(*SOTTO, *MESE, el(nome)))
for nome in ("Fine settimana", "Conferma la prenotazione", "Prenota", "Applica", "Cerca", "Chiudi account", "Okinawa", "Reimposta", "Annulla la prenotazione"):
    ver(chi(*SOTTO, *MESE, el(nome)) == {}, f"«{nome}» non si preme: si prova con Esc", chi(*SOTTO, *MESE, el(nome)))
ver(chi(*SOTTO, *MESE, el("Chiudi"), el("Fine")) == "Fine", "se ci sono tutti e due si preme «Fine», che tiene il giorno scelto")
ver(chi(*SOTTO, *MESE, el("Fine", s="spento"), el("Chiudi")) == "Chiudi", "«Fine» spento non si preme")
ver(chi(*SOTTO, el("Nome", "campo di testo", v="Mario Verdolini"), *MESE, el("Chiudi")) is None, "insieme ai giorni c'e' un modulo cominciato: non si chiude, si perderebbe")
ver(chi(*SOTTO, el("Nome", "campo di testo", v="Mario Verdolini"), *MESE, el("Fine")) == "Fine", "«Fine» invece tiene tutto")
ver(chi(*SOTTO, el("Arrivo", "campo di testo", v="9 febbraio 2027"), *MESE, el("Chiudi")) == "Chiudi", "un campo con la data non e' un modulo cominciato")
for che, voci in (("le pagine di un elenco", [el(str(g)) for g in range(1, 11)]), ("i posti di un cinema", [el(f"A{g}") for g in range(1, 40)]), ("i giorni nella pagina, non davanti", [el(str(g), dentro=False) for g in range(1, 32)]),
                  ("un riquadro qualunque", [el("Iscriviti alla newsletter"), el("Chiudi")])):
    ver(p.del_calendario(pag(*SOTTO, *voci)) is None, f"{che}: non è un calendario", p.del_calendario(pag(*SOTTO, *voci)))
for storto in ({}, {"elementi": None}, {"elementi": [{}]}, {"elementi": [{"d": 1, "n": None}]}):
    ver(p.del_calendario(storto) is None, "una pagina vuota non lo confonde", storto)

# ---- «Fine» si deve vedere nell'elenco, anche se i giorni sono sessanta
for massimo in (p.MASSIMO_ELEMENTI, p.MASSIMO_DOPO):
    scelti, fuori = p.ordina([dict(e) for e in GOOGLE], None, massimo)
    nomi = [e["n"] for e in scelti]
    ver(any(n.startswith("Fine.") for n in nomi) and "Avanti" in nomi and len(scelti) == massimo and "1" in nomi, f"in {massimo} righe ci sono i giorni e anche «Avanti» e «Fine»", nomi)
    ver(fuori == len([e for e in GOOGLE if not e.get("sotto")]) - massimo, "quanti ne restano fuori è giusto", fuori)
scelti, _ = p.ordina([dict(e) for e in [*SOTTO, *MESE, el("Fine", y=999)]], None, 60)
ver(scelti[-1]["n"] == "Fine" and len(scelti) == 32, "se ci stanno tutti l'ordine resta quello della pagina", [e["n"] for e in scelti])

# ---- il gesto: il campo e' coperto dal calendario che ha aperto Jack
import contextlib  # noqa: E402


class Finta:
    """Una pagina col calendario davanti: «Fine» (o Esc) lo toglie, se chiude."""
    def __init__(self, voci, chiude=("clic", "esc")):
        self.voci, self.chiude, self.aperto, self.gesti = voci, chiude, True, []

    def leggi(self, m):
        return pag(*self.voci) if self.aperto else pag(*[{**e, "sotto": 0} for e in self.voci if not e.get("d")], davanti="")

    def js(self, m, codice, *_):
        i = next((int(x) for x in ("99", "7", "8") if f"({x})" in codice or f"({x}," in codice), 0)
        e = next((x for x in self.voci if x.get("i") == i), {})
        return {"n": e.get("n"), "t": e.get("t"), "x": i, "y": 5, "s": e.get("s"), "coperto": "dicembre" if self.aperto and e.get("sotto") else ""}

    def clic(self, m, x, y, *_):
        self.gesti.append(f"clic {x}")
        self.aperto &= "clic" not in self.chiude

    def tasto(self, m, nome, *_):
        self.gesti.append(nome)
        self.aperto &= "esc" not in self.chiude


def raggiungi(finta, e):
    m = {"fermo": contextlib.nullcontext(), "aperto_da_jack": b._riquadro(finta.leggi(None)), "vista": finta.leggi(None), "scala": 1, "sessione": "s"}
    prima = {n: getattr(b, n) for n in ("_js", "_leggi_pagina", "_clic", "_tasto", "_elenco", "_permesso")}
    b._js, b._leggi_pagina, b._clic, b._tasto, b._elenco, b._permesso = finta.js, finta.leggi, finta.clic, finta.tasto, lambda *a, **k: "ELENCO", lambda *a, **k: None
    try:
        info = b._raggiungi(m, e, e["n"], per_scrivere=True)
        return info.get("coperto"), m.get("tolto", "")
    except b.ErroreBrowser as exc:
        return "ERRORE", str(exc)
    finally:
        for n, f in prima.items():
            setattr(b, n, f)


CAMPO = SOTTO[1]
f = Finta(GOOGLE)
esito = raggiungi(f, CAMPO)
ver(esito == ("", "ho chiuso il calendario che copriva la pagina") and f.gesti == ["clic 99"], "«Dove vuoi andare?» coperto dal calendario: preme «Fine» e va avanti", (esito, f.gesti))
f = Finta([*SOTTO, *MESE])
esito = raggiungi(f, CAMPO)
ver(esito[0] == "" and f.gesti == ["esc"], "senza un pulsante che lo chiuda usa Esc", (esito, f.gesti))
f = Finta(GOOGLE, chiude=("esc",))
esito = raggiungi(f, CAMPO)
ver(esito[0] == "" and f.gesti == ["clic 99", "esc"], "se «Fine» non basta prova Esc", (esito, f.gesti))
f = Finta(GOOGLE, chiude=())
esito = raggiungi(f, CAMPO)
ver(esito[0] == "ERRORE" and "NON CLICCATO" in esito[1] and f.gesti == ["clic 99", "esc"], "se non si chiude lo dice, senza provare all'infinito", (esito, f.gesti))
f = Finta([*SOTTO, el("Nome", "campo di testo", v="Mario Verdolini"), *MESE, el("Chiudi", i=99)])
esito = raggiungi(f, CAMPO)
ver(esito[0] == "ERRORE" and not f.gesti, "un modulo gia' cominciato non lo chiude nessuno", (esito, f.gesti))
dentro = el("15", i=8)
f = Finta([el("Cookie", "pulsante", False, i=3), *MESE, {**dentro, "sotto": 1}])
esito = raggiungi(f, dentro)
ver(not f.gesti, "chi vuole un giorno del calendario non se lo vede chiudere", (esito, f.gesti))

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
