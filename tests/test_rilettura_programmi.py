"""Gli errori trovati rileggendo da fuori le regole del 26/12/2026: righe di un altro mese, il pulsante sbagliato, le ore, l'ultima conferma. AI finta, programmi finti, nomi inventati.

    python tests/test_rilettura_programmi.py
"""
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import esci, jack, ver  # noqa: E402
from programma_qualunque import GUARDA, Programma, legge_file  # noqa: E402
from programma_sartoria import CHIESTO, Sartoria  # noqa: E402
from app import apre_e_sceglie, da_riga_a_campi as D, dagli_appunti, elenco_visto as E, fine_lavoro, lo_ammette, mai_cominciato, scelta_vecchia, scheda_di_chi as S  # noqa: E402

OGGI = datetime.date(2026, 12, 26)


def legge(testo, *campi, bottoni=("Salva",)):
    """Le righe del documento, coi campi di un programma: [(testo, campi)]. [] = sta zitto."""
    s, righe = {"pc_id": "p"}, []
    for c in campi:
        righe.append(f"menu a tendina: {c[0]} (si sceglie tra: {c[1]})" if isinstance(c, tuple) and len(c) == 2 else f"{c[0]}: {c[1]} ({c[2]})" if isinstance(c, tuple) else f"campo di testo: {c}")
    E.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Prova» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {r}" for i, r in enumerate([*righe, *(f"pulsante: {b}" for b in bottoni)], 1))})
    return [r["campi"] for r in D.leggi(testo, "note.txt", D._campi(s, s["elenco_davanti"]), s["elenchi_pc"][s["elenco_davanti"]], OGGI)]


# ---- 1. solo le righe che ha chiesto
QUAD = [("menu a tendina", "Appezzamento", ["Frutteto", "Oliveto", "Orto", "Vigna"], ""), ("menu a tendina", "Lavoro", ["Concimazione", "Potatura", "Raccolta", "Semina", "Trattamento"], ""), ("campo di testo", "Prodotto", None, ""),
        ("campo di testo", "Quantità (kg)", None, ""), ("menu a tendina", "Fatto da", ["Aldo", "Piero", "Samira"], ""), ("campo di testo", "Data (una data)", None, "01/12/2026")]
DUE_MESI = "Ottobre 2026\nlun 5 - oliveto, concimazione stallatico, 300 kg (Piero)\nmar 13 - orto, semina ceci, 5 kg (Aldo)\n\nNovembre 2026\nmar 3 - oliveto, raccolta olive, 480 kg (Piero)\nsab 21 - orto, semina fave, 4 kg (Samira)\n"
date = lambda p: sorted(x["Data (una data)"] for x in p.segnati)  # noqa: E731
for chiesto, giuste, perche in (("I lavori di novembre li ho segnati in «appunti lavori», sul desktop: riportali nel programma, che è già aperto.", ["03/11/2026", "21/11/2026"], "novembre"),
                                ("Riporta nel programma, che è già aperto, i lavori di Piero che ho segnato in «appunti lavori», sul desktop.", ["03/11/2026", "05/10/2026"], "quelli di Piero")):
    p = Programma(QUAD, DUE_MESI, "Quaderno di campagna", "Desktop/appunti lavori.txt", salva=("Aggiungi al quaderno",))
    jack(p, chiesto, GUARDA, legge_file(p.documento), "Fatto.", "Fatto.", "Fatto.")
    ver(set(date(p)) <= set(giuste), f"due mesi e tre persone nel file, vuole {perche}: niente degli altri", date(p))

# ---- 2. «da consegnare» non e' «Consegnato», e «Aggiungi foto» non salva
LAV = [("campo di testo", "Cliente", None, ""), ("menu a tendina", "Capo", ["Abito", "Camicia", "Giacca", "Tenda"], ""), ("campo di testo", "Quanti", None, "1"), ("campo di testo", "Pronto per il (gg/mm/aaaa)", None, ""), ("casella", "Consegnato", None, False)]
CAPI = "GENNAIO 2027\n\nWanda Corsi: 3 camicie, da consegnare venerdì 8\nTina Morelli: 2 tende, da consegnare sabato 16\nElio Corso: 1 giacca, da consegnare giovedì 7\n"
METTILI = "I capi presi stamattina sono segnati in «capi di oggi», sul desktop: mettili nel programma, che è già aperto."
p = Programma(LAV, CAPI, "Capo nuovo", "Desktop/capi di oggi.txt", obbligatori=("Cliente", "Capo"))
jack(p, METTILI, GUARDA, legge_file(p.documento), "Fatto.", "Fatto.", "Fatto.")
ver(not any(x["Consegnato"] for x in p.segnati), "«da consegnare venerdì»: la casella «Consegnato» resta com'è", p.segnati)
p = Programma(LAV[:4], CAPI, "Capo nuovo", "Desktop/capi di oggi.txt", altri=("Aggiungi foto",), obbligatori=("Cliente", "Capo"))
jack(p, METTILI, GUARDA, legge_file(p.documento), "Fatto.", "Fatto.", "Fatto.")
ver("Aggiungi foto" not in p.premuti, "«Aggiungi foto» accanto a «Salva»: non lo preme", p.premuti)
for bottoni, giusti in ((["Aggiungi foto", "Salva"], ["Salva"]), (["Aggiungi cliente", "Salva"], ["Salva"]), (["Inserisci allegato", "Salva e chiudi"], ["Salva e chiudi"]), (["Add attachment", "Save"], ["Save"]), (["Registra pagamento", "Salva"], ["Salva"]),
                        (["Aggiungi riga", "Registra"], [])):
    ver(D._pulsanti({i: ("pulsante", x, "") for i, x in enumerate(bottoni, 1)}) == giusti, f"fra {bottoni} mette la riga {giusti or 'chi lo sa'}", D._pulsanti({i: ("pulsante", x, "") for i, x in enumerate(bottoni, 1)}))

# ---- 3. le ore, i soldi, le quantità
VIS = ("Data", "Ora", ("Medico", "Anna Bianchi, Ugo Neri"), "Paziente")
r = legge("visite di gennaio 2027\nlun 11 dalle 9 alle 11 Marta Verdolini (Neri)\nmar 12 alle 3 del pomeriggio Pino Rosa (Bianchi)\nmer 13 alle 9 e mezza Lia Fonti (Neri)\ngio 14 alle 8 di sera Ada Prati (Neri)\nven 15 alle 9 meno un quarto Ivo Sarti (Neri)", *VIS)
ver([x["Ora"] for x in r] == ["09:00", "15:00", "09:30", "20:00", "08:45"], "«dalle 9 alle 11», «alle 3 del pomeriggio», «alle 9 e mezza», «alle 8 di sera», «alle 9 meno un quarto»", r)
r = legge("January 2027 visits\nMon 11 3:30 pm John Smith (Neri)\nTue 12 9:15 am Mary Jones (Bianchi)\nWed 13 4:00 PM Paul King (Neri)", "Date", "Time", ("Doctor", "Anna Bianchi, Ugo Neri"), "Patient")
ver([x["Time"] for x in r] == ["15:30", "09:15", "16:00"], "«3:30 pm», «9:15 am»", r)
SPESE = ("Data", ("Categoria", "Benzina, Cancelleria, Pranzi, Telefono"), "Importo (€)", "Note")
r = legge("spese\n02/12/2026 benzina 45,50 €\n05/12/2026 cancelleria, 3 quaderni\n09/12/2026 pranzo in 4 col fornitore\n10/12/2026 telefono 25 euro", *SPESE)
ver(not any(x.get("Importo (€)") in ("3", "4", "3,00", "4,00") for x in r), "«3 quaderni» e «pranzo in 4» non sono euro", r)
for testo, campi, perche in (("visite di gennaio 2027\nlun 11 alle 16 Marta Verdolini (Neri)\nmar 12 alle 17 Pino Rosa (Bianchi)\nmer 13 alle 9 Lia Fonti (Neri)", ("Data", ("Medico", "Anna Bianchi, Ugo Neri"), "Paziente", "Durata (min)"), "«alle 16» non è la durata"),
                             ("Prenotazioni gennaio 2027\nlun 11 famiglia Verdolini, camera 12, mezza pensione\nmar 12 Pino Rosa, camera 7, colazione\nmer 13 Lia Fonti, camera 21, mezza pensione", ("Data arrivo", "Nome", "Persone", ("Trattamento", "Colazione, Mezza pensione, Pensione completa")), "«camera 12» non sono dodici persone"),
                             ("Viaggi gennaio 2027\nlun 11 arrivo a Milano, 2 persone, Marta Verdolini\nmar 12 arrivo a Napoli, 4 persone, Pino Rosa\nmer 13 arrivo a Roma, 3 persone, Lia Fonti", ("Data", ("Partenza", "Milano, Napoli, Roma"), ("Arrivo", "Milano, Napoli, Roma"), "Persone", "Cliente"), "«arrivo a Milano» non è la partenza"),
                             ("GENNAIO 2027\nWanda Corsi: 3 camicie bianche, pronte venerdì 8\nTina Morelli: 2 tende rosse, pronte sabato 16\nElio Corso: 1 giacca nera, pronta giovedì 7", ("Cliente", ("Capo", "Abito, Camicia, Giacca, Tenda"), "Quanti", "Pronto per il (gg/mm/aaaa)", ("Operatore", "Bianchi, Neri, Rossi")), "«tende rosse» non le ha cucite Rossi")):
    r = legge(testo, *campi)
    ver(not any(x.get("Durata (min)") or x.get("Persone") in ("12", "7", "21") or x.get("Partenza") or x.get("Operatore") for x in r), perche, r)

# ---- 4. «non fatturato» e «non serve ripassare» sono lavori fatti
for riga, no in (("mer 2 - Bar Sole 3 ore, cambiato il quadro, non fatturato", False), ("ven 4 - Panificio Rosa 2 ore, lampade, non serve ripassare", False), ("mar 1 - Studio Blu 1 ora, saltata la corrente", False), ("gio 3 - orto, semina, non fatta per la pioggia", True), ("ven 4 - potatura rimandata", True)):
    ver(bool(dagli_appunti._NON_FATTO.search(dagli_appunti._piano(riga))) is no, f"«{riga[8:]}»: {'non fatto' if no else 'fatto'}")

# ---- 5. l'ultima conferma la vuole premere lui
for chiesto, lui in (("Prenota il campo per sabato, ma alla conferma ci penso io.", True), ("Compila tutto, l'ultimo clic lo faccio io.", True), ("Prenota il tavolo e arriva fino al riepilogo.", True), ("Fai tutto tranne la conferma.", True), ("Sposta la visita a giovedì e conferma.", False),
                     ("Sposta la visita a giovedì, vai fino in fondo e conferma.", False), ("Prenotami il campo per sabato alle 10.", False)):
    ver(lo_ammette.non_adesso(chiesto, "Conferma") is lui, f"{'la tiene per sé' if lui else 'la preme Jack'}: {chiesto}")

# ---- 6. la voce di un menu detta nella spiegazione
for spiega, menu, voci, giusta in (("Scelgo il giorno per le ore 11", "Giorno", ["10", "11", "12"], ""), ("Scelgo le ore 11", "Orario", ["10", "11", "12"], "11"), ("Cambio la taglia, la 44 non va bene", "Taglia", ["42", "44"], ""), ("Scelgo la 42", "Taglia", ["42", "44"], "42"),
                                   ("Cambio la taglia: non la 44", "Taglia", ["42", "44"], "")):
    ver(apre_e_sceglie.nella_spiegazione(spiega, menu, "", voci) == giusta, f"«{spiega}»: {giusta or 'non si sa'}", apre_e_sceglie.nella_spiegazione(spiega, menu, "", voci))

# ---- 7. due corsi da spostare: per uno «mercoledì» è giusto
s = {"pc_id": "p"}
E.segna(s, "p", "schermo_elementi", {}, {"ok": True, "testo": "Adesso, finestra «Corsi» (usa questi numeri con pc_clicca_elemento):\n1. menu a tendina: Giorno (contiene «mercoledì») (si sceglie tra: lunedì, martedì, giovedì, venerdì)\n2. pulsante: Salva"})
DUE_CORSI = "Sposta il corso di Luca da lunedì a mercoledì e quello di Sara da mercoledì a venerdì."
ver(scelta_vecchia.da_mettere(s, "pc_clicca_elemento", {"nome": "Salva"}, DUE_CORSI) == [], "il giorno di uno è quello vecchio dell'altro: non tocca niente", scelta_vecchia.da_mettere(s, "pc_clicca_elemento", {"nome": "Salva"}, DUE_CORSI))

# ---- 8. vie, piazze e banche non sono persone
for chiesto, chi in (("Aggiorna l'indirizzo di Olga Ferrero in Via Giuseppe Verdi 12, Reggio Emilia", ["Olga Ferrero"]), ("Registra che Olga Ferrero passa lunedì da Piazza Garibaldi", ["Olga Ferrero"]), ("Metti in agenda il cappotto di Olga Ferrero, consegna a Santa Maria Capua Vetere", ["Olga Ferrero"]),
                     ("Aggiorna la scheda di Olga Ferrero: lavora alla Banca Popolare di Sondrio", ["Olga Ferrero"]), ("Nella scheda del signor Conti metti che ha pagato", ["Conti"]), ("La scheda di Santa Rossi va corretta", ["Santa Rossi"])):
    ver(S.persone(chiesto) == chi, f"di chi parla: {chiesto}", S.persone(chiesto))

# ---- 9. «la scheda è stata corretta», e non ha scritto niente (parole vere di un'AI piccola)
FALSA = ("Vista la situazione: la scheda di Olga Ferrero era già aperta nel programma e i valori di vita sono già 78 cm. Non manca nulla: la scheda è stata corretta e la prova è stata posticipata a giovedì 21 gennaio.\n\n"
         "Buongiorno Adele. La scheda del cappotto di Olga Ferrero ha ora vita 78 cm (corretto) e la prova è spostata a giovedì 21 gennaio. Tutto a posto.")
s = Sartoria()
r, v = jack(s, CHIESTO, GUARDA, FALSA, FALSA, FALSA, FALSA, FALSA)
ver("ho solo guardato. Sul computer non ho cambiato niente" in r["reply"], "chi ha solo guardato lo dice", r["reply"][-300:])
ora = "Adesso, finestra «Sartoria Verdolini - Schede dei lavori» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Vita (cm) (contiene «78»)"
VERE = [("pc_finestre", '{"porta_davanti": "Sartoria"}', "Ora e' davanti «Sartoria Verdolini - Schede dei lavori».\n\n" + ora), ("pc_clicca_elemento", '{"nome": "Scheda"}', "Cliccato «Scheda 1 di 8». (CONTROLLO: sullo schermo non e' cambiato niente: puo' essere che fosse gia' cosi', controlla prima di andare avanti.)\n\n" + ora),
        ("pc_clicca_elemento", '{"nome": "Misure"}', "Cliccato «Misure». (CONTROLLO: «Cliente» non e' piu' aperta; «Misure» adesso e' aperta; comparsi «Torace (cm)», «Vita (cm)»; spariti «Nome», «Telefono».)\n\n" + ora), ("pc_clicca_elemento", '{"nome": "Vita (cm)"}', "Cliccato «Vita (cm)». (CONTROLLO: si e' spostato il cursore.)\n\n" + ora),
        ("pc_clicca_elemento", '{"nome": "Successiva"}', "Cliccato «Successiva >». (CONTROLLO: il campo «Torace (cm)» ora contiene «92»; il campo «Vita (cm)» ora contiene «78».)\n\n" + ora)]
fatto = lambda *f: {"fatti_pc": list(f), "messages": [{"role": "user", "content": CHIESTO}], "user_message": CHIESTO, "sul_pc": True, "fatte": [x[0] for x in f]}  # noqa: E731
ver(mai_cominciato.niente_cambiato(fatto(*VERE)) and fine_lavoro._racconta(fatto(*VERE), FALSA), "aprire linguette, mettere il cursore e girare le schede non è cambiare", fine_lavoro._racconta(fatto(*VERE), FALSA))
SCRITTO = ("pc_clicca_elemento", '{"nome": "Vita (cm)", "testo": "78"}', "Messo «78» in «Vita (cm)». (CONTROLLO: il campo «Vita (cm)» ora contiene «78».)\n\n" + ora)
ver(not mai_cominciato.niente_cambiato(fatto(*VERE, SCRITTO)) and not fine_lavoro._racconta(fatto(*VERE, SCRITTO), FALSA), "se ha scritto, è cambiato")
ver(not mai_cominciato.niente_cambiato(fatto(("pc_clicca_elemento", '{"nome": "Cerca"}', "Cliccato «Cerca». (CONTROLLO: il programma ha risposto «Salvato».)\n\n" + ora))), "un pulsante che risponde qualcosa non è un giro")
for detto in ("La scheda non è stata corretta.", "Se la scheda è stata corretta lo vedi in alto.", "La scheda era già stata corretta ieri."):
    ver(not fine_lavoro._racconta(fatto(*VERE), detto), f"non è una bugia: {detto}")

# ---- 10. il nome del pulsante si dice com'è scritto
ver(fine_lavoro._TIPO_DAVANTI.sub("", "pulsante: Aggiungi") == "Aggiungi" and fine_lavoro._TIPO_DAVANTI.sub("", "Scheda cliente") == "Scheda cliente", "«pulsante: Aggiungi» all'utente si dice «Aggiungi»")
esci()
