"""Il programma finto di una lavanderia: una finestra «Capo nuovo» con un menu a tendina, tre scelte tonde e una casella. Lo usano test_apre_e_sceglie.py e test_da_riga_a_campi.py. Dati inventati."""
import base64
import re

from app import pc_pagina

CAPI = ["Abito", "Camicia", "Cappotto", "Coperta", "Giacca", "Pantaloni", "Tenda"]


class Lavanderia:
    """Una finestra «Capo nuovo» coi suoi campi: un menu a tendina, tre scelte senza titolo, una casella."""

    def __init__(self):
        self.nuovo, self.segnati = None, []

    def voci(self):
        if self.nuovo is None:
            return [("voce di elenco", " | ".join(x), "") for x in self.segnati] + [("pulsante", "Capo nuovo...", "")]
        n = self.nuovo
        return [("campo di testo", "Cliente", n["Cliente"]), ("menu a tendina", "Capo", n["Capo"]), ("campo di testo", "Quanti", n["Quanti"]), *(("scelta", t, "scelta" if n["t"] == t else "non scelta") for t in ("Ad acqua", "A secco", "Solo stiro")),
                ("campo di testo", "Pronto per il", n["Pronto per il"]), ("casella", "Urgente", "spuntata" if n["Urgente"] else "non spuntata"), ("pulsante", "Salva e nuovo", ""), ("pulsante", "Salva e chiudi", "")]

    def pagina(self):
        def riga(i, t, n, d):
            if t in ("scelta", "casella"):
                return f"{i}. {t}: {n} ({d})"
            coda = f" (contiene «{d}»)" if d else ""
            return f"{i}. {t}: {n}{coda}" + (f" (si sceglie tra: {', '.join(c for c in CAPI if c != d)})" if t == "menu a tendina" else "")
        return f"Adesso, finestra «{'Capo nuovo' if self.nuovo is not None else 'Lavanderia Verdolini - Banco'}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(riga(i, *v) for i, v in enumerate(self.voci(), 1))

    def fai(self, azione, a):
        voci, chi = self.voci(), re.sub(r"^(?:pulsante|scelta|casella|menu a tendina|campo di testo): ", "", str(a.get("nome") or ""))
        v = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not chi or pc_pagina.corto(chi) == pc_pagina.corto(v[1]))), None) or next((v for v in voci if chi and pc_pagina.corto(v[1]) == pc_pagina.corto(chi)), None)
        if azione not in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
            return self.pagina()
        if not v:
            return f"Errore: «{chi}» non c'e' in questa finestra. Numero e nome non corrispondono all'ultimo elenco."
        t, n, _d = v
        if azione == "schermo_scrivi_testo":
            if t == "menu a tendina" and a["testo"] not in CAPI:
                return f"Errore: Nel menu «{n}» non c'e' «{a['testo']}». Si sceglie tra: {', '.join(f'«{c}»' for c in CAPI)}."
            self.nuovo[n] = a["testo"]
            return f"Messo «{a['testo']}» in «{n}». (CONTROLLO: il campo «{n}» ora contiene «{a['testo']}».)\n\n" + self.pagina()
        if n == "Capo nuovo...":
            self.nuovo = {"Cliente": "", "Capo": "", "Quanti": "1", "t": "Ad acqua", "Pronto per il": "", "Urgente": False}
            return "Cliccato «Capo nuovo...». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Capo nuovo».)\n\n" + self.pagina()
        if t == "menu a tendina":
            return "Cliccato «Capo». (CONTROLLO: comparsi «Abito», «Camicia», «Cappotto».)\n\n" + self.pagina()
        if t == "scelta":
            self.nuovo["t"] = n
        elif t == "casella":
            self.nuovo["Urgente"] = a.get("acceso") if isinstance(a.get("acceso"), bool) else not self.nuovo["Urgente"]
        elif n.startswith("Salva"):
            if not self.nuovo["Cliente"] or not self.nuovo["Capo"]:
                return "Cliccato «" + n + "». (CONTROLLO: il programma ha risposto «Scrivi il cliente e scegli il capo.».)\n\n" + self.pagina()
            x = self.nuovo
            self.segnati.append([x["Cliente"], x["Capo"], x["Quanti"], x["t"], x["Pronto per il"], "Sì" if x["Urgente"] else "No"])
            self.nuovo = None if n == "Salva e chiudi" else {"Cliente": "", "Capo": "", "Quanti": "1", "t": "Ad acqua", "Pronto per il": "", "Urgente": False}
        return f"Cliccato «{n}». (CONTROLLO: fatto.)\n\n" + self.pagina()


class ColFoglio(Lavanderia):
    """Con il foglio dei capi sul desktop, il formato della data scritto accanto al campo, e i capi che c'erano gia' (cognome prima del nome)."""
    documento = "Desktop/capi di stamattina.txt"

    def __init__(self, dati: str, gia=()):
        super().__init__()
        self.dati, self.gia = dati.encode(), [list(x) for x in gia]

    def voci(self):
        fuori = []
        for v in super().voci():
            fuori += [v, ("testo", "(gg/mm/aaaa)", "")] if v[1] == "Pronto per il" else [v]
        return fuori if self.nuovo is not None else [("voce di elenco", " | ".join(x), "") for x in self.gia] + fuori

    def file(self, a):
        if a.get("azione") == "leggi":
            return {"ok": True, "nome": self.documento.split("/")[-1], "dove": self.documento, "dati": base64.b64encode(self.dati).decode()}
        return {"ok": False, "errore": "Non ho trovato niente."}
