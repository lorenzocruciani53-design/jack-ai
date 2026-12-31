"""Tante righe che nel programma ci sono gia', da aggiornare aprendo la scheda di ognuna (app/schede_che_ci_sono.py, 31/12/2026). Il caso vero: il quaderno delle arnie. Un programma finto, niente AI, niente rete."""
import asyncio

from casa_finta import fine, ver

from app import per_ognuno as O, schede_che_ci_sono as C

LETTO = {"Documenti/giro arnie.txt": "Sono passato all'apiario il 29 dicembre.\n\nLa 2: cinque telaini di covata, la regina l'ho vista.\nLa 5: tre telaini, la regina stavolta non l'ho vista.\nLa 6: sei. Regina vista."}
CHI = "Mio cugino ha fatto il giro delle arnie e mi ha lasciato scritto tutto in «giro arnie.txt», nei Documenti. Il programma dell'apiario è aperto: riportami lì quello che ha visto, arnia per arnia, con la data."
COLONNE = ("Arnia", "Posto", "Ultima visita", "Telaini di covata", "Regina vista", "Note")


class Apiario:
    """L'elenco, e «Apri scheda...» che vuole prima una riga. Nella scheda la data si chiama in un altro modo, e l'arnia sta solo nel titolo."""
    CAMPI = {"Data visita": 2, "Telaini di covata": 3, "Regina vista": 4, "Note": 5}

    def __init__(self, scelta=None, numero_dentro=False):
        self.righe = [["1", "Fila del noce", "10/11/2026", "4", "si", ""], ["2", "Fila del noce", "10/11/2026", "6", "si", ""], ["5", "Muretto", "22/11/2026", "4", "si", ""], ["6", "Muretto", "22/11/2026", "8", "si", "famiglia forte"]]
        self.com_era, self.scelta, self.aperta, self.premuti, self.numero_dentro = [list(r) for r in self.righe], scelta, None, [], numero_dentro

    def elenco(self):
        if self.aperta:
            r = self.aperta
            voci = ([f"campo di testo: Arnia (contiene «{r[0]}»)"] if self.numero_dentro else []) + [f"casella: {c} ({'spuntata' if r[i] == 'si' else 'non spuntata'})" if i == 4 else f"campo di testo: {c}" + (f" (contiene «{r[i]}»)" if r[i] else "") for c, i in self.CAMPI.items()] + ["pulsante: Salva", "pulsante: Annulla"]
            return f"Adesso, finestra «Scheda arnia {r[0]}» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{n}. {v}" for n, v in enumerate(voci, 1))
        return ("Adesso, finestra «Apiario - Quaderno delle arnie» (usa questi numeri con pc_clicca_elemento):\n(Tabella, colonne: " + " | ".join(COLONNE) + ")\n"
                + "\n".join(f"{n}. voce di elenco: {' | '.join(r).rstrip(' |')}" for n, r in enumerate(self.righe, 1)) + f"\n{len(self.righe) + 1}. pulsante: Apri scheda...")

    async def uno(self, stato, nome, a):
        chi, detto = str(a.get("nome") or ""), "Finestra."
        self.premuti.append(chi)
        if nome == "pc_clicca_elemento" and chi == "Apri scheda..." and not self.aperta:
            detto = "Cliccato «Apri scheda...». (CONTROLLO: il programma ha risposto «Seleziona prima un'arnia.». Aveva solo «OK», e l'ho gia' chiuso.)"
            if self.scelta is not None:
                self.aperta, detto = list(self.righe[self.scelta]), "Cliccato «Apri scheda...». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Scheda».)"
        elif nome == "pc_clicca_elemento" and chi in ("Salva", "Annulla") and self.aperta:
            if chi == "Salva":
                self.righe[self.scelta] = self.aperta
            self.aperta, self.scelta, detto = None, None, f"Cliccato «{chi}». (CONTROLLO: davanti adesso c'e' un'altra finestra, «Apiario - Quaderno delle arnie».)"
        elif nome == "pc_clicca_elemento" and not self.aperta and (n := next((i for i, r in enumerate(self.righe) if " | ".join(r).rstrip(" |") == chi), None)) is not None:
            self.scelta, detto = n, f"Cliccato «{chi}». (CONTROLLO: «{chi}» adesso e' scelta.)"
        elif nome == "pc_clicca_elemento" and self.aperta and chi == "Regina vista":
            self.aperta[4] = ("si" if a["acceso"] else "no") if "acceso" in a else "no" if self.aperta[4] == "si" else "si"   # il programma vero la mette com'e' chiesta (pc_elementi, «acceso»)
            detto = f"Cliccato. (CONTROLLO: «Regina vista» adesso e' {'spuntata' if self.aperta[4] == 'si' else 'non spuntata'}.)"
        elif nome == "pc_scrivi_testo" and self.aperta and chi in self.CAMPI:
            self.aperta[self.CAMPI[chi]] = a["testo"]
            detto = f"Scritto. (CONTROLLO: il campo «{chi}» ora contiene «{a['testo']}».)"
        elif nome != "pc_elementi":
            return f"Errore: non c'e' «{chi}»."
        O.elenco_visto.segna(stato, "PC1", "schermo_elementi", {}, {"ok": True, "testo": self.elenco()})
        return detto + "\n\n" + self.elenco()


def prova(righe, chiesto=CHI, letto=LETTO, **k):
    p, s = Apiario(numero_dentro=k.pop("numero_dentro", False)), {"pc_id": "PC1", "chiesto": chiesto, "user_message": chiesto, "documenti_letti": dict(letto)}
    asyncio.run(p.uno(s, "pc_elementi", {}))
    r = asyncio.run(O.esegui(s, {"dove": "schermo", "fai": "compila", "pulsante": "Salva", "apri": "Apri scheda...", "righe": righe, **k}, p.uno))
    return p, r


def nota(n, regina):
    return f"Aggiornato da giro arnie.txt: 29/12/2026, {n} telaini, regina {regina}"


# ---- le tre righe come le ha date l'AI vera, coi nomi della tabella e in ordine sparso
VERE = [{"Arnia": "2", "Regina vista": "si", "Telaini di covata": "5", "Ultima visita": "29/12/2026", "Note": nota(5, "vista")}, {"Arnia": "5", "Telaini di covata": "3", "Ultima visita": "29/12/2026", "Note": nota(3, "non vista"), "Regina vista": "no"},
        {"Ultima visita": "29/12/2026", "Regina vista": "si", "Note": nota(6, "vista"), "Arnia": "6", "Telaini di covata": "6"}]
GIUSTE = [["1", "Fila del noce", "10/11/2026", "4", "si", ""], ["2", "Fila del noce", "29/12/2026", "5", "si", ""], ["5", "Muretto", "29/12/2026", "3", "no", ""], ["6", "Muretto", "29/12/2026", "6", "si", "famiglia forte"]]
p, r = prova([dict(x) for x in VERE])
ver(p.righe == GIUSTE and "REGISTRATE 3 RIGHE SU 3" in r and "1. ✓ 2 | Fila del noce: si · 5 · 29/12/2026\n" in r, "le tre arnie aggiornate, ognuna nella sua scheda; le altre com'erano, e le note anche", (p.righe, r[:1500]))
ver("non ho scritto «Aggiornato da giro arnie" in r, "e le note inventate si dicono", r[:900])
p, r = prova([dict(x) for x in VERE], apri="")
ver(p.righe == GIUSTE, "«apri» non l'ha detto: di pulsanti che aprono la scheda ce n'e' uno", (p.righe, r[:900]))
p, r = prova([dict(x) for x in VERE], numero_dentro=True)
ver(p.righe == GIUSTE, "l'arnia si legge anche nella scheda", (p.righe, r[:900]))
p, r = prova([{"Arnia": "2", "Telaini di covata": "5"}, {"Arnia": "6", "Regina vista": "no", "Ultima visita": "29/12/2026", "Note": ""}])
ver(p.righe == [GIUSTE[0], ["2", "Fila del noce", "10/11/2026", "5", "si", ""], p.com_era[2], ["6", "Muretto", "29/12/2026", "8", "no", "famiglia forte"]], "quello che il record non dice resta com'era", (p.righe, r[:900]))
p, r = prova([{"Arnia": "6", "Note": "coda di api davanti al portichino", "Telaini di covata": "6"}])
ver(p.righe[3][5] == "famiglia forte; coda di api davanti al portichino" and "c'era gia'" in r, "una nota vera si aggiunge a quella che c'era", (p.righe[3], r[:900]))
p, r = prova([{"Arnia": "2", "Telaini di covata": "5", "Peso": "31"}])
ver(p.righe == p.com_era and p.aperta is None and "«Peso»" in r and "Data visita" in r, "un campo che non c'e': niente di fatto, si dicono i campi veri, e la scheda si richiude", (p.righe, p.premuti, r[:700]))
for righe, nome in (([{"Arnia": "9", "Telaini di covata": "5"}], "un'arnia che non c'e'"), ([{"Posto": "Muretto", "Telaini di covata": "5"}], "una colonna che non dice di chi e'"), ([{"Arnia": "2", "Telaini di covata": "5"}, {"Arnia": "2", "Telaini di covata": "6"}], "due volte la stessa")):
    p, r = prova(righe)
    ver(p.righe == p.com_era and "REGISTRATE" not in r.replace("NON REGISTRATE", ""), f"{nome}: non si tira a indovinare", (p.righe, r[:400]))

# ---- le note
N = lambda t, chiesto="Riporta i dati", **altri: ([x := {"Data": "29/12/2026", "Telaini": "5", "Regina vista": "si", **altri, "Note": t}], C.note([x], LETTO, chiesto), x)[-1].get("Note")  # noqa: E731
for t in (nota(5, "vista"), "29/12/2026, 5 telaini, regina vista", "Aggiornato da Jack", "Dati riportati dal giro arnie", "Inserito dal file giro arnie.txt"):
    ver(N(t) is None, f"non l'ha detto nessuno: {t}", N(t))
for t in ("covata a mosaico, da ricontrollare", "favo rotto", "regina marcata in giallo", "vista", "da nutrire entro sabato con lo sciroppo"):
    ver(N(t) == t, f"resta: {t}", N(t))
ver(N("Aggiornato da giro arnie.txt", "Riporta i dati, e nelle note scrivi da dove vengono") is not None, "le note le ha chieste lui")
fine()
