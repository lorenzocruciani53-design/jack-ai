"""Le richieste intere sui file, con un'AI finta che rifa' gli sbagli di quella vera del 25/12/2026 e poi dice «tutto fatto»: quello che conta e' com'e' il disco alla fine, e che cosa legge l'utente."""
from casa_finta import DOC, DOMANDE, R, SC, collegamento_pc, fine, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import asyncio
import json


async def _si(*_a, **_k):
    return True


async def _niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})

collegamento_pc.chiedi_consenso, R._una_riga = _si, _niente
R._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "21", "sistema": "Windows"}]


def jack(testo, *mosse, prima=()):
    """mosse: una stringa e' la risposta, una lista sono le chiamate di un giro. Finite quelle, l'AI ripete l'ultima risposta."""
    coda, volte, ultima = list(mosse), [], ["Fatto, è tutto a posto."]

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else ultima[0]
        if isinstance(m, str):
            ultima[0] = m
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello
    DOMANDE.clear()

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion(list(prima), testo, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto()), volte


def cambia(**a):
    return ("pc_file_cambia", a)


def guarda(**a):
    return ("pc_file_leggi", a)


def nomi(d):
    return {p.name for p in d.iterdir()}


# ---- 1. i nomi dei canti, con le lineette ancora dentro
pulita()
d = SC / "Canti"
d.mkdir(parents=True)
VECCHI = ["01_la_sera_sul_lago_DEF.mp3", "05_7_note_per_anna_DEF.mp3", "10_99_lanterne_DEF.mp3"]
for n in (*VECCHI, "scaletta concerto.txt"):
    (d / n).write_bytes(b"x")
CANTI = "Sul dekstop c'è la cartella Canti con le registrazioni per il coro, ma i nomi sono orrendi. Togli il numero davanti, la scritta DEF in fondo e tutte quelle lineette basse: deve restare solo il titolo del canto."
BELLI = {"la sera sul lago.mp3", "7 note per anna.mp3", "99 lanterne.mp3", "scaletta concerto.txt"}
r, v = jack(CANTI, [guarda(azione="elenca", cartella="Desktop/Canti")], [cambia(azione="rinomina", cartella="Desktop/Canti", file=VECCHI, nomi=["la_sera_sul_lago.mp3", "7_note_per_anna.mp3", "99_lanterne.mp3"])], "Ho rinominato i tre canti: via numeri, DEF e lineette basse.")
ver(nomi(d) == BELLI, "canti: i nomi giusti sul disco", (nomi(d), r["reply"]))
pulita()
d.mkdir(parents=True)
for n in (*VECCHI, "scaletta concerto.txt"):
    (d / n).write_bytes(b"x")
r, v = jack(CANTI, [guarda(azione="elenca", cartella="Desktop/Canti")], "Ho rinominato i tre canti: via numeri, DEF e lineette basse.")
ver(nomi(d) == BELLI, "canti: l'AI dice fatto senza farlo, lo fa l'app", (nomi(d), r["reply"]))

# ---- 4. dividere Cantieri: per tipo, dimenticando i dwg
pulita()
d = SC / "Cantieri"
(d / "Foto").mkdir(parents=True)
for n in ("facciata nocera.jpg", "tetto.png", "pianta piano terra.dwg", "nocera scala.dwg", "contratto NOCERA.pdf", "preventivo infissi.pdf", "conti nocera.xlsx", "ore operai.xlsx", "leggere prima.txt", "vecchie foto.zip"):
    (d / n).write_bytes(b"x")
CANTIERI = ("Nella cartella Cantieri, sul desktop, ci butto dentro di tutto da mesi. Me la dividi? Le foto in Foto, che c'è già, i disegni dwg in Disegni, i PDF in Carte e i fogli Excel in Conti. Due cose però: quello che "
            "riguarda la casa di Nocera va tutto insieme in una cartella Nocera, di qualunque tipo sia. E «leggere prima» e gli zip non toccarli, restano dove sono.")
r, v = jack(CANTIERI, [cambia(azione="sposta", cartella="Desktop/Cantieri", file=["*.jpg", "*.png"], **{"in": "Desktop/Cantieri/Foto"}), cambia(azione="sposta", cartella="Desktop/Cantieri", file=["*.pdf"], **{"in": "Desktop/Cantieri/Carte"})],
            [cambia(azione="sposta", cartella="Desktop/Cantieri", file=["*.xlsx"], **{"in": "Desktop/Cantieri/Conti"})], "Ho diviso la cartella Cantieri: è tutto a posto.")
com_e = {x.name: nomi(x) for x in d.iterdir() if x.is_dir()}
ver(com_e == {"Foto": {"tetto.png"}, "Disegni": {"pianta piano terra.dwg"}, "Carte": {"preventivo infissi.pdf"}, "Conti": {"ore operai.xlsx"}, "Nocera": {"facciata nocera.jpg", "nocera scala.dwg", "contratto NOCERA.pdf", "conti nocera.xlsx"}}
    and {x.name for x in d.iterdir() if x.is_file()} == {"leggere prima.txt", "vecchie foto.zip"}, "Cantieri: ognuno al posto suo, quello che non voleva toccato e' li'", (com_e, r["reply"], [m["content"][:300] for m in v[-1] if m["role"] == "tool"]))

# ---- 5. la versione dei ricordi: quella del 20, a cui manca un capitolo, e poi il testo a mano
pulita()
d = DOC / "Nonno"
(d / "Copie").mkdir(parents=True)


def testo(quali, fondo=""):
    return "\n\n".join(f"Capitolo {n} - Anno {n}\n" + f"Si partiva presto e si tornava tardi, quell'anno {n}. " * 5 for n in quali) + fondo


(d / "ricordi.txt").write_text(testo(range(1, 7)), encoding="utf-8")
for g, quali in ((15, range(1, 11)), (17, range(1, 11)), (20, (1, 2, 3, 4, 5, 6, 8, 9, 10))):
    (d / "Copie" / f"ricordi {g} dicembre.txt").write_text(testo(quali, f"\n\nsalvato il {g}"), encoding="utf-8")
RICORDI = ("Nel file dei ricordi, che sta nei Documenti dentro Nonno, ho cancellato dei capitoli senza accorgermene e poi ho salvato. Nella cartella Copie ci sono le versioni dei giorni scorsi: rimettimi "
           "l'ultima che ha ancora tutti e dieci i capitoli.")
GIUSTA = cambia(azione="copia", file=["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], sostituisci=True, **{"in": "Documenti/Nonno/ricordi.txt"})
r, v = jack(RICORDI, [cambia(azione="copia", file=["Documenti/Nonno/Copie/ricordi 20 dicembre.txt"], **{"in": "Documenti/Nonno"})], [cambia(azione="scrivi", file=["Documenti/Nonno/ricordi.txt"], testo=testo(range(1, 4)), sostituisci=True)],
            [GIUSTA], "Ho rimesso la versione del 17 dicembre, l'ultima con tutti e dieci i capitoli.")
ver((d / "ricordi.txt").read_text(encoding="utf-8").endswith("salvato il 17") and nomi(d) == {"ricordi.txt", "Copie"} and len(nomi(d / "Copie")) == 3 and len(DOMANDE) == 1, "ricordi: la versione giusta, al posto di quella di adesso", (nomi(d), r["reply"], DOMANDE))
ver("In «ricordi.txt» rimesso il contenuto di «ricordi 17 dicembre.txt»" in str(r), "e la ricevuta lo dice", str(r)[:900])

# ---- 6. l'annulla che nessuno ha chiesto
pulita()
d = DOC / "Gruppo"
d.mkdir(parents=True)
(d / "note.txt").write_text("uno\n", encoding="utf-8")
r, v = jack("Aggiungi la riga «due» in fondo a note.txt, che è in Documenti/Gruppo", [cambia(azione="scrivi", file=["Documenti/Gruppo/note.txt"], testo="due", in_fondo=True)], [cambia(azione="crea_cartella")],
            [cambia(azione="annulla", spiegazione="annullo l'errore del tentativo di crea_cartella")], "Ho aggiunto la riga «due» in fondo a note.txt.")
ver((d / "note.txt").read_text(encoding="utf-8").split() == ["uno", "due"], "annulla a sproposito: la riga e' ancora li'", ((d / "note.txt").read_text(encoding="utf-8"), r["reply"]))

# ---- 2. le prenotazioni numerate a caso
pulita()
d = SC / "Viaggio"
d.mkdir(parents=True)
for n, t in (("traghetto.txt", "Prenotato il 12/01/2027\nPartenza: 2 agosto 2027"), ("casa.txt", "Check-in: 5 agosto 2027\nCheck-out: 9 agosto 2027"), ("acquario.txt", "Biglietti\nData: 03/08/2027")):
    (d / n).write_text(t, encoding="utf-8")
r, v = jack("Le prenotazioni nella cartella Viaggio sul desktop: rinominale mettendo davanti un numero, 1, 2, 3, in ordine di data", [guarda(azione="elenca", cartella="Desktop/Viaggio")],
            [cambia(azione="rinomina", cartella="Desktop/Viaggio", file=["acquario.txt", "casa.txt", "traghetto.txt"], nomi=["1 acquario.txt", "2 casa.txt", "3 traghetto.txt"])], "Ho numerato le prenotazioni in ordine di data.")
ver(nomi(d) == {"1 traghetto.txt", "2 acquario.txt", "3 casa.txt"}, "prenotazioni: i numeri nell'ordine delle date scritte dentro", (nomi(d), r["reply"]))

# ---- 2 bis. «le ho salvate nella cartella Lisbona… me le rinomini mettendo davanti un numero»: non e' una cartella da dividere (26/12/2026)
LISBONA = ("A marzo andiamo a Lisbona e le prenotazioni le ho salvate come capitava, nella cartella Lisbona sul desktop. Me le rinomini mettendo davanti un numero, 1, 2, 3 e così via, in ordine di data? "
           "Poi mi servono due documenti, lasciali nella stessa cartella: uno col programma giorno per giorno, con gli orari e i codici di prenotazione, e un altro con quello che dobbiamo ancora pagare.")
BIGLIETTI = (("documento (3).txt", "VOLI VERDOLINI\nPrenotato il 28/11/2026\nVolo VD 318, domenica 14 marzo 2027\nPartenza da Roma ore 10:55\nCodice: QX4TRM"), ("documento (2).txt", "CENA\nLunedì 15 marzo 2027, ore 20:30\nCodice: TG-8814"),
             ("ricevuta.txt", "Gita a Sintra\nMercoledì 17 marzo 2027, ore 8:45\nCodice: GF-556"), ("documento.txt", "VOLI VERDOLINI\nPrenotato il 28/11/2026\nVolo VD 327, giovedì 18 marzo 2027\nPartenza da Lisbona ore 17:20\nCodice: RZ9KLP"))


def lisbona():
    pulita()
    d = SC / "Lisbona"
    d.mkdir(parents=True)
    for n, t in BIGLIETTI:
        (d / n).write_text(t, encoding="utf-8")
    return d


d = lisbona()
r, v = jack(LISBONA, [guarda(azione="elenca", cartella="Desktop/Lisbona")], "Ho guardato la cartella.")
visto = "\n".join(str(m.get("content")) for m in v[1])
ver("DIVISI DALL'APP" not in visto and '"azione": "sposta"' not in visto, "numerare non e' dividere la cartella", visto[-1500:])
ver("NUMERATI DALL'APP" in visto and all(x in visto for x in ("1 documento (3).txt", "2 documento (2).txt", "3 ricevuta.txt", "4 documento.txt")), "sotto l'elenco la chiamata e' gia' pronta, coi numeri nell'ordine delle date", visto[-1500:])
ver(nomi(d) >= {"1 documento (3).txt", "2 documento (2).txt", "3 ricevuta.txt", "4 documento.txt"}, "e se l'AI non la fa, la fa l'app", (nomi(d), r["reply"]))
d = lisbona()
r, v = jack(LISBONA, [guarda(azione="elenca", cartella="Desktop/Lisbona")],
            [cambia(azione="rinomina", cartella="Desktop/Lisbona", file=[n for n, _ in BIGLIETTI], nomi=["1 volo andata.txt", "3 cena.txt", "2 gita.txt", "4 volo ritorno.txt"])], "Ho numerato le prenotazioni.")
ver(nomi(d) == {"1 volo andata.txt", "2 cena.txt", "3 gita.txt", "4 volo ritorno.txt"}, "coi nomi piu' chiari dell'AI, e i numeri giusti", (nomi(d), r["reply"]))
d = lisbona()
(d / "biglietto.jpg").write_bytes(b"\xff\xd8\xff")
r, v = jack(LISBONA, [guarda(azione="elenca", cartella="Desktop/Lisbona")], "Ho guardato la cartella.")
visto = "\n".join(str(m.get("content")) for m in v[1])
ver("PER NUMERARLI" in visto and "biglietto.jpg" in visto and "14/03/2027" in visto, "una foto in mezzo alle altre: dice subito quale manca e in che ordine sono le altre", visto[-1500:])

# ---- 7. il documento nuovo scritto sopra a quello dell'utente
pulita()
d = SC / "Viaggio"
d.mkdir(parents=True)
(d / "casa.txt").write_text("Check-in: 5 agosto 2027", encoding="utf-8")
r, v = jack("Nella cartella Viaggio sul desktop c'è la prenotazione della casa. Mi servono due documenti, lasciali nella stessa cartella: uno col programma giorno per giorno e un altro con quello che dobbiamo ancora pagare",
            [cambia(azione="cambia_testo", file=["Desktop/Viaggio/casa.txt"], cerca="Check-in", testo="Programma: check-in")], "Ho preparato i due documenti.")
ver((d / "casa.txt").read_text(encoding="utf-8") == "Check-in: 5 agosto 2027", "la prenotazione dell'utente resta com'era", ((d / "casa.txt").read_text(encoding="utf-8"), r["reply"]))
fine()
