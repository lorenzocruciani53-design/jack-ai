"""Un programma finto qualunque: campi, menu, caselle e pulsanti si dicono da fuori (test_rilettura_programmi.py). Nomi e dati inventati."""
import base64, re
from app import pc_pagina

class Programma:
    def __init__(self, campi, testo, titolo="Agenda - Studio Verdolini", documento="Desktop/appunti.txt", salva=("Salva",), altri=(), obbligatori=(), righe=()):
        # campi: [(tipo, nome, voci o None, valore iniziale)]
        self.campi, self.dati, self.titolo, self.documento = campi, testo if isinstance(testo, bytes) else testo.encode(), titolo, documento
        self.salva, self.altri, self.obbligatori, self.righe, self.premuti = salva, altri, obbligatori, [tuple(r) for r in righe], []
        self.segnati = []
        self.vuota()
    def vuota(self):
        self.v = {n: i for _t, n, _vv, i in self.campi}
    def voci(self):
        f = [("voce di elenco", " | ".join(r), "") for r in self.righe]
        for t, n, vv, _i in self.campi:
            x = self.v[n]
            if t == "menu a tendina":
                d = (f" (contiene «{x}»)" if x else "") + f" (si sceglie tra: {', '.join(c for c in vv if c != x)})"
            elif t == "casella":
                d = " (spuntata)" if x else " (non spuntata)"
            else:
                d = f" (contiene «{x}»)" if x else ""
            f.append((t, n, d))
        return f + [("pulsante", b, "") for b in (*self.altri, *self.salva)]
    def pagina(self):
        return f"Adesso, finestra «{self.titolo}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {t}: {n}{d}" for i, (t, n, d) in enumerate(self.voci(), 1))
    def fai(self, azione, a):
        if azione not in ("schermo_clicca_elemento", "schermo_scrivi_testo"):
            return self.pagina()
        voci, chi = self.voci(), re.sub(r"^(?:pulsante|scelta|casella|menu a tendina|campo di testo): ", "", str(a.get("nome") or ""))
        v = next((v for i, v in enumerate(voci, 1) if a.get("numero") == i and (not chi or pc_pagina.corto(chi) == pc_pagina.corto(v[1]))), None) or next((v for v in voci if chi and pc_pagina.corto(v[1]) == pc_pagina.corto(chi)), None)
        if not v:
            return f"Errore: «{chi}» non c'e' in questa finestra. Numero e nome non corrispondono all'ultimo elenco."
        t, n, _d = v
        if azione == "schermo_scrivi_testo":
            vv = next((c[2] for c in self.campi if c[1] == n), None)
            if t == "menu a tendina" and a["testo"] not in vv:
                return f"Errore: Nel menu «{n}» non c'e' «{a['testo']}». Si sceglie tra: {', '.join(f'«{c}»' for c in vv)}."
            self.v[n] = a["testo"]
            return f"Messo «{a['testo']}» in «{n}». (CONTROLLO: il campo «{n}» ora contiene «{a['testo']}».)\n\n" + self.pagina()
        if t == "casella":
            self.v[n] = a.get("acceso") if isinstance(a.get("acceso"), bool) else not self.v[n]
        elif t == "pulsante":
            self.premuti.append(n)
            if n in self.salva:
                if manca := [c for c in self.obbligatori if not self.v[c]]:
                    return f"Cliccato «{n}». (CONTROLLO: il programma ha risposto «Manca: {', '.join(manca)}.».)\n\n" + self.pagina()
                self.segnati.append(dict(self.v))
                self.righe.append(tuple(("Sì" if x else "No") if isinstance(x, bool) else x for x in self.v.values()))
                self.vuota()
            else:
                return f"Cliccato «{n}». (CONTROLLO: non e' cambiato niente nella finestra.)\n\n" + self.pagina()
        return f"Cliccato «{n}». (CONTROLLO: fatto.)\n\n" + self.pagina()
    def file(self, a):
        if a.get("azione") == "leggi":
            return {"ok": True, "nome": self.documento.split("/")[-1], "dove": self.documento, "dati": base64.b64encode(self.dati).decode()}
        return {"ok": False, "errore": "Non ho trovato niente."}

GUARDA = [("pc_elementi", {})]
def legge_file(doc):
    return [("pc_file_leggi", {"azione": "leggi", "file": doc})]
