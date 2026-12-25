"""Il lavoro era fatto bene e il racconto lo rovinava (25/12/2026): «Note Verdolini non parte piu' da solo» preso per «ho scritto una nota», un lavoro fatto e poi negato, una cortesia
(«vuoi che faccia altro?») presa per una richiesta di permesso. E il contrario: quello che non e' stato fatto resta smascherato.

    python tests/test_racconto_giusto.py
"""
import json
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "NVIDIA_API_KEY", "CLOUDFLARE_API_TOKEN", "DATI_LOCALI")})
os.environ.setdefault("SECRET_KEY", "t")

from app import azioni_pc, controllo_finale as C, fine_lavoro as F, lavoro_pc, prima_di_scrivere, strumenti_ai, verita as V  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    if not c:
        print(f"FAIL {nome}   -> {str(extra)[:900]}")


def stato(chiesto, *fatti, davanti=False):
    """Una sessione con questi lavori appena fatti: (strumento, argomenti, quello che ha risposto il PC)."""
    messaggi = [{"role": "user", "content": chiesto}]
    s = {"user_message": chiesto, "chiesto": chiesto, "sul_pc": True, "chieste_pc": azioni_pc.chiede(chiesto), "chieste": (), "fatte_qui": {f[0] for f in fatti}, "usate": {f[0] for f in fatti},
         "messages": messaggi, "elenco_davanti": ("Blocco note", "PC1", "pc_clicca_elemento") if davanti else None}
    for i, (nome, args, testo) in enumerate(fatti):
        messaggi += [{"role": "assistant", "content": "", "tool_calls": [{"id": f"a{i}", "type": "function", "function": {"name": nome, "arguments": json.dumps(args)}}]},
                     {"role": "tool", "tool_call_id": f"a{i}", "content": testo}]
        C.segna(s, nome, args, testo)
    return s


AVVIO = "Quando accendo il computer si apre sempre da solo Note Verdolini. Non voglio più che lo faccia."
NOTE = ("pc_impostazioni", {"cosa": "avvio", "valore": "togli Note Verdolini"}, "PC1: Fatto, riletto: quando si accende il computer «Note Verdolini» da adesso non parte da solo.")
MAIL = ("pc_apri", {"cosa": "Mail"}, "PC1: Aperto Mail.")

# ---- il nome della cosa su cui si e' lavorato non e' un oggetto a parte
for s, t in ((stato(AVVIO, NOTE), "Fatto. Da adesso quando accendi il computer Note Verdolini non si apre più da solo."),
             (stato(AVVIO, NOTE), "Fatto: Note Verdolini non parte più da solo."),
             (stato("aggiungi pane in note.txt", ("pc_file_cambia", {"azione": "aggiungi", "file": "note.txt", "testo": "pane"}, "PC1: Aggiunto in fondo a «note.txt».")), "Fatto. Ho aggiunto «pane» in fondo a note.txt."),
             (stato("sposta promemoria.txt sul desktop", ("pc_file_cambia", {"azione": "sposta", "file": "Documenti/promemoria.txt", "in": "Desktop"}, "PC1: Spostato «promemoria.txt» in Desktop.")),
              "Fatto: promemoria.txt adesso è sul desktop.")):
    ver(not V._frase_a_vuoto(s, t), f"e' vero: {t}", V._frase_a_vuoto(s, t))
for s, t in ((stato(AVVIO, NOTE), "Fatto. Ho aggiunto la spesa alle note."), (stato(AVVIO, NOTE), "Fatto, ti ho messo il promemoria per domani alle 9."), (stato(AVVIO, NOTE), "Ho mandato la mail a Marco."),
             (stato(AVVIO, NOTE), "Fatto: ho pagato la bolletta."), (stato("apri le note", ("pc_apri", {"cosa": "note"}, "PC1: Aperto Note.")), "Fatto. Ho aggiunto la spesa alle note."),
             (stato("apri Mail", MAIL), "Fatto. Ho mandato la mail a Marco.")):
    ver(V._frase_a_vuoto(s, t), f"e' falso: {t}")

# ---- un lavoro fatto e riletto non si nega
for t, si in (("E me ne scuso. Non ho eseguito nessuna azione sul PC: ho solo scritto la risposta.", True), ("Non ho fatto niente sul computer.", True), ("I haven't done anything on your PC.", True),
              ("No he hecho nada en el ordenador.", True), ("Je n'ai rien fait sur l'ordinateur.", True), ("Ich habe nichts gemacht.", True), ("Não fiz nada.", True),
              ("Fatto. Non ho toccato nient'altro.", False), ("Note Verdolini non parte più da solo; non ho cambiato niente altro.", False), ("Non ho fatto niente di più.", False),
              ("Fatto: gli altri programmi non li ho toccati.", False), ("Je n'ai rien fait d'autre.", False)):
    ver(bool(C.rinnega(stato(AVVIO, NOTE), t)) is si, f"{'nega' if si else 'non nega'}: {t}", C.rinnega(stato(AVVIO, NOTE), t))
ver(not C.rinnega(stato(AVVIO, ("pc_impostazioni", {"cosa": "avvio"}, "PC1: Quando si accende il computer partono da soli: «OneDrive».")), "Non ho cambiato niente."), "dopo aver solo guardato e' vero")

# ---- la cortesia e il permesso
LISTA = "Nel blocco note ho aperto la lista degli invitati: metti Russo al posto di Rossi dappertutto e salva."
SALVATO = ("pc_scrivi_testo", {"al_posto_di": "Rossi", "testo": "Russo"}, "CAMBIATO e riletto in «invitati.txt - Notepad»: «Rossi» adesso e' «Russo», 3 volte. SALVATO: accanto al nome non c'e' piu' il segno di modificato.")
CAMBIATO = (*SALVATO[:2], SALVATO[2].split(" SALVATO")[0])
SPOSTATO = ("pc_file_cambia", {"azione": "sposta"}, "PC1: Spostato «contratto.pdf» in Desktop.")
SCARPE = ("pc_browser_clicca", {"nome": "Scarpe"}, "Cliccato.")
for chiesto, fatti, risposta, manca in (
        (LISTA, [SALVATO], "Completato: ho sostituito Rossi con Russo e salvato il file. Vuoi che faccia altro con questo documento o con altri file?", False),
        (LISTA, [SALVATO], "Ho cambiato i nomi e salvato. Vuoi che chiuda la finestra?", False),
        (LISTA, [CAMBIATO], "Ho cambiato i nomi. Vuoi che salvi il file?", True),
        (LISTA, [], "Ho trovato la lista. Procedo con la sostituzione?", True),
        ("Trova le scarpe da ginnastica numero 42 e mettile nel carrello", [SCARPE], "Le ho trovate a 49 euro. Vuoi che le aggiunga al carrello?", True),
        ("Trova il contratto e spostalo sul desktop", [SPOSTATO], "Fatto: è sul desktop. Vuoi che lo apra?", False),
        ("Trova il contratto e spostalo sul desktop", [SPOSTATO], "Fatto: è sul desktop. Ti serve altro?", False)):
    ver(bool(F._a_meta(stato(chiesto, *fatti, davanti=True), risposta)) is manca, f"{'manca' if manca else 'finito'}: {risposta}")
for t, si in (("Vuoi che faccia altro con questo documento?", True), ("Ti serve altro?", True), ("Posso aiutarti con qualcos'altro?", True), ("Would you like me to do anything else?", True), ("¿Quieres algo más?", True),
              ("Quale altro nome devo usare?", False), ("Vuoi un altro giorno?", False), ("A chi altro la mando?", False), ("Vuoi che lo chiuda?", False)):
    ver(azioni_pc.offre_altro(t) is si, f"offre altro: {t}")
for t, si in (("Procedo?", True), ("Vuoi che lo mandi?", True), ("A chi la mando?", False), ("A chi altro la mando?", False), ("Quale delle tre chat apro?", False)):
    ver(bool(azioni_pc.chiede_permesso(t)) is si, f"chiede il permesso: {t}")

# ---- «conto.txt»: chi parla di un file per nome ha gli strumenti dei file, se la cartella e' la sua
TUTTI = next(v for v in strumenti_ai.__dict__.values() if isinstance(v, list) and any(isinstance(x, dict) and (x.get("function") or {}).get("name") == "scrivi_file" for x in v))
for t, si in (("Aggiungi il totale a conto.txt", True), ("riassumimi relazione.docx", True), ("alza il volume", False), ("vai su verdolini.it", False)):
    ver(bool(lavoro_pc._FILE.search(t)) is si, f"parla di un file: {t}")
ver(TUTTI, "gli strumenti dei file ci sono")

# ---- una condizione prima di mandare
for t, si in (("se Marta non mi ha risposto scrivile che la aspetto", True), ("scrivi a Marta che se piove non vengo", False), ("manda a Marta: «se vuoi ci vediamo»", False)):
    ver(bool(prima_di_scrivere.condizione(t)) is si, f"condizione: {t}", prima_di_scrivere.condizione(t))

print(f"TUTTO OK ({sum(esiti)}/{len(esiti)})" if all(esiti) else f"CI SONO ERRORI ({sum(esiti)}/{len(esiti)})")
sys.exit(0 if all(esiti) else 1)
