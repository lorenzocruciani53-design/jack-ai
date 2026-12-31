"""Aggiornare le schede in un programma del computer senza rovinare quelle di altri (31/12/2026): un controllo del codice ha trovato lo sconto di Rossi Anna finito a Bo Ugo, il cliente nuovo scritto sopra a Rita,
le note di prima cancellate. Un programma finto con l'elenco e la scheda: niente AI, niente rete."""
import asyncio

from casa_finta import fine, ver

from app import per_ognuno as O, schede_che_ci_sono as C


class Prog:
    """elenco clienti con scheda; campi: {nome campo: (tipo, indice colonna o None)}"""
    def __init__(self, titolo, colonne, righe, campi, scelte=None, nascosti=None, apri="Apri scheda...", altri=()):
        self.t, self.col, self.righe, self.campi, self.scelte = titolo, colonne, [list(r) for r in righe], campi, scelte or {}
        self.nascosti = [dict(x) for x in (nascosti or [{} for _ in righe])]
        self.apri, self.altri = apri, altri
        self.sel = None; self.aperta = None; self.log = []
        self.prima = ([list(r) for r in self.righe], [dict(x) for x in self.nascosti])
    def vis(self, r):
        return " | ".join(r).rstrip(" |")
    def valore(self, c):
        i = self.campi[c][1]
        return self.aperta[0][i] if i is not None else self.aperta[1].get(c, "")
    def elenco(self):
        if self.aperta:
            voci = []
            for c, (tipo, i) in self.campi.items():
                v = self.valore(c)
                if tipo == "casella":
                    voci.append(f"casella: {c} ({'spuntata' if v=='si' else 'non spuntata'})")
                elif tipo == "menu a tendina":
                    voci.append(f"menu a tendina: {c} (contiene «{v}») (si sceglie tra: {', '.join(x for x in self.scelte[c] if x != v)})")
                else: voci.append(f"{tipo}: {c}" + (f" (contiene «{v}»)" if v else ""))
            voci += ["pulsante: Salva", "pulsante: Annulla"]
            return f"Adesso, finestra «Scheda» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{n}. {v}" for n, v in enumerate(voci, 1))
        return (f"Adesso, finestra «{self.t}» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: " + " | ".join(self.col) + ")\n"
                + "\n".join(f"{n}. voce di elenco: {self.vis(r)}" for n, r in enumerate(self.righe, 1)) + "".join(f"\n{len(self.righe)+1+j}. pulsante: {b}" for j, b in enumerate([self.apri, *self.altri])))
    async def uno(self, stato, nome, a):
        chi, detto = str(a.get("nome") or ""), "Finestra."
        self.log.append((nome, chi, a.get("testo")))
        if nome == "pc_clicca_elemento" and chi == self.apri and not self.aperta:
            if self.sel is None:
                detto = f"Cliccato «{chi}». (CONTROLLO: il programma ha risposto «Seleziona prima una riga.». Aveva solo «OK», e l'ho gia' chiuso.)"
            else:
                self.aperta = (list(self.righe[self.sel]), dict(self.nascosti[self.sel])); detto = f"Cliccato «{chi}». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Scheda».)"
        elif nome == "pc_clicca_elemento" and chi in ("Salva", "Annulla") and self.aperta:
            if chi == "Salva":
                self.righe[self.sel], self.nascosti[self.sel] = self.aperta
            self.aperta = self.sel = None; detto = f"Cliccato «{chi}». (CONTROLLO: davanti adesso c'e' un'altra finestra, «{self.t}».)"
        elif nome == "pc_clicca_elemento" and not self.aperta and (n := next((i for i, r in enumerate(self.righe) if self.vis(r) == chi), None)) is not None:
            self.sel, detto = n, f"Cliccato «{chi}». (CONTROLLO: «{chi}» adesso e' scelta.)"
        elif nome == "pc_clicca_elemento" and self.aperta and self.campi.get(chi, ("",))[0] == "casella":
            i = self.campi[chi][1]; v = self.valore(chi); nv = ("si" if a["acceso"] else "no") if "acceso" in a else "no" if v == "si" else "si"
            if i is None:
                self.aperta[1][chi] = nv
            else:
                self.aperta[0][i] = nv
            detto = f"Cliccato. (CONTROLLO: «{chi}» adesso e' {'spuntata' if nv == 'si' else 'non spuntata'}.)"
        elif nome in ("pc_scrivi_testo", "pc_scegli", "pc_clicca_elemento") and self.aperta and (chi in self.campi or chi in sum(self.scelte.values(), [])):
            if chi not in self.campi:
                c = next(k for k, v in self.scelte.items() if chi in v); testo = chi; chi = c
            else:
                testo = a.get("testo")
            if testo is not None:
                i = self.campi[chi][1]
                if i is None:
                    self.aperta[1][chi] = testo
                else:
                    self.aperta[0][i] = testo
            detto = f"Scritto. (CONTROLLO: il campo «{chi}» ora contiene «{testo}».)"
        elif nome != "pc_elementi":
            O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
            return f"Errore: non c'e' «{chi}»."
        O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
        return detto + "\n\n" + self.elenco()

def prova(p, righe, chiesto, letto=None, **k):
    s = {"pc_id": "PC1", "chiesto": chiesto, "user_message": chiesto, "documenti_letti": dict(letto or {})}
    asyncio.run(p.uno(s, "pc_elementi", {}))
    a = {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "apri": p.apri, "righe": righe, **k}
    r = asyncio.run(O.esegui(s, a, p.uno))
    return p, r


CLIENTI = [["Anna Rossi", "Latina", "333 5550111", "10"], ["Ugo Bo", "Roma", "333 5550222", "20"], ["Rita Bassi", "Terracina", "333 5550333", "15"]]
COLONNE = ("Nome", "Città", "Telefono", "Sconto")
CAMPI = {c: ("campo di testo", i) for i, c in enumerate(COLONNE)}
clienti = lambda **k: Prog("Clienti", COLONNE, CLIENTI, CAMPI, **k)  # noqa: E731
sconti = lambda p: [r[3] for r in p.righe]  # noqa: E731
# ---- i nomi girati: ognuno il suo
p, r = prova(clienti(), [{"Nome": "Rossi Anna", "Sconto": "20"}, {"Nome": "Bo Ugo", "Sconto": "10"}], "Metti lo sconto 20 a Rossi Anna e 10 a Bo Ugo")
ver(sconti(p) == ["20", "10", "15"], "«Rossi Anna» e' Anna Rossi: gli sconti vanno ai loro", (p.righe, r[:300]))
p, r = prova(clienti(), [{"Nome": "Anna Rosi", "Sconto": "15"}], "Ad Anna Rosi metti lo sconto 15")
ver(p.righe == CLIENTI, "un nome che non c'e' non finisce su chi ha gia' quello sconto", (p.righe, r[:300]))
# ---- un cliente nuovo non si scrive sopra a uno che c'e'
for perche, k, altri in (("con «Aggiungi cliente»", {"apri": ""}, ("Aggiungi cliente",)), ("con «Nuovo cliente...»", {"apri": ""}, ("Nuovo cliente...",)), ("con «Apri scheda...»", {}, ("Aggiungi cliente",))):
    p, r = prova(clienti(altri=altri), [{"Nome": "Ivo Conti", "Città": "Roma", "Telefono": "333 5550999", "Sconto": "5"}], "Registra nel programma il cliente nuovo: Ivo Conti di Roma, 333 5550999, sconto 5", **k)
    ver(all(x in p.righe for x in CLIENTI), f"il cliente nuovo non prende il posto di un altro, {perche}", (p.righe, r[:300]))
# ---- una riga sbagliata: la sua scheda si chiude, e i dati della seconda non ci finiscono dentro
SOCI = lambda: Prog("Soci", ("Tessera", "Nome", "Livello", "Quota"), [["1", "Anna Rossi", "Base", "10"], ["2", "Ugo Bo", "Base", "10"], ["3", "Ivo Conti", "Base", "10"]],  # noqa: E731
                    {"Nome": ("campo di testo", 1), "Livello": ("menu a tendina", 2), "Quota": ("campo di testo", 3)}, scelte={"Livello": ["Base", "Medio", "Alto"]})
p, r = prova(SOCI(), [{"Tessera": "1", "Livello": "Oro", "Quota": "30"}, {"Tessera": "2", "Livello": "Medio", "Quota": "20"}, {"Tessera": "3", "Livello": "Alto", "Quota": "25"}], "Aggiorna le quote dei soci nel programma")
ver(p.righe[0][3] not in ("20", "25") and all(x[3] in (giusta, "10") for x, giusta in zip(p.righe, ("30", "20", "25"))) and p.aperta is None, "«Oro» non c'e': nessuno prende la quota di un altro, e la scheda si chiude", (p.righe, r[:400]))
# ---- le note di prima restano
VET = {"Nome": ("campo di testo", 0), "Peso": ("campo di testo", 1), "Note": ("area di testo", None)}
p, r = prova(Prog("Pazienti", ("Nome", "Peso"), [["Birba", "4"], ["Luna", "6"], ["Rocky", "20"]], VET, nascosti=[{"Note": "allergica alla penicillina"}, {"Note": "morde"}, {}]),
             [{"Nome": "Birba", "Peso": "5", "Note": "vaccinata il 30 dicembre"}, {"Nome": "Luna", "Peso": "7", "Note": "da rivedere a marzo"}], "Aggiorna nel programma del veterinario quello che c'è scritto in visite.txt")
ver([x[1] for x in p.righe] == ["5", "7", "20"] and "penicillina" in p.nascosti[0]["Note"] and "vaccinata" in p.nascosti[0]["Note"] and "morde" in p.nascosti[1]["Note"], "la nota nuova si aggiunge, quella di prima resta anche se nell'elenco non si vede", (p.righe, p.nascosti, r[:300]))
p, r = prova(Prog("Pazienti", ("Nome", "Peso", "Osservazioni"), [["Birba", "4", "allergica alla penicillina"], ["Luna", "6", ""], ["Rocky", "20", ""]], {"Nome": ("campo di testo", 0), "Peso": ("campo di testo", 1), "Note": ("area di testo", 2)}),
             [{"Nome": "Birba", "Peso": "5", "Osservazioni": "vaccinata il 30 dicembre"}], "Aggiorna nel programma del veterinario quello che c'è scritto in visite.txt")
ver("penicillina" in p.righe[0][2], "anche se nella scheda si chiama in un altro modo", (p.righe, r[:300]))
# ---- le note vere non si buttano
for t, letto, altri in (("allergie: noci", "allergie.txt", {"Nome": "Luca Bo", "Classe": "2B"}), ("consegna urgente", "consegna.txt", {"Cliente": "Bo", "Pezzi": "3"}), ("cugino di Rossi", "rossi.docx", {"Nome": "Ugo Bo"}),
                        ("Inserita la regina nuova con gabbietta", "giro.txt", {"Arnia": "2", "Telaini": "5"}), ("Importata dalla Germania", "auto.txt", {"Modello": "Golf", "Anno": "2019"}), ("Registrato un reclamo da Anna", "a.txt", {"Camera": "3"}),
                        ("vista covata su 2 telaini", "giro.txt", {"Arnia": "2", "Telaini di covata": "5", "Regina vista": "si"})):
    x = {**altri, "Note": t}
    C.note([x], {f"Documenti/{letto}": "x"}, "Riporta i dati nel programma")
    ver(x.get("Note") == t, f"e' una nota vera: «{t}»", x)
fine()
