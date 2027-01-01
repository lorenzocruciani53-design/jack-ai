"""«Procedo ad aggiornare i 12 costi?» quando gliel'ha appena chiesto, e dopo il «sì» un permesso per ogni riga (1/1/2027).

Il listino di una ferramenta: i cambi erano tutti giusti, ma Jack ha chiesto il permesso due volte e poi altre tredici. La richiesta e' gia' il permesso. Senza AI e senza rete; il foglio e' vero, nella casa finta."""
from __future__ import annotations

import casa_finta
from casa_finta import *  # noqa: F401,F403

import openpyxl

from app import ai_router as R, mai_cominciato, tappe

CHIEDE = "Ho un Excel nei Documenti, prezzi bottega. Il fornitore mi ha cambiato dei costi: il martello adesso costa 9,40 e il cacciavite 2,50. Mettimi i costi nuovi, il prezzo di vendita si calcola da solo."
DOMANDA = """Ho guardato il foglio. Ti mostro cosa cambierei, prima di toccare il file:

- Martello: da 8,90 € a 9,40 €
- Cacciavite: da 2,35 € a 2,50 €

La pinza non c'è fra i costi nuovi e non la tocco."""
COI_PULSANTI = DOMANDA + "\n\n```scelta\nProcedo ad aggiornare i 2 costi nel foglio «Prezzi»?\n- Sì, metti i costi nuovi\n- No, non cambiare niente\n```"
A_PAROLE = DOMANDA + "\n\nProcedo ad aggiornare i 2 costi nel foglio?"


def prepara() -> None:
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Prezzi"
    for r in (["Articolo", "Costo", "Vendita"], ["Martello", 8.9, "=B2*1.5"], ["Cacciavite", 2.35, "=B3*1.5"], ["Pinza", 7, "=B4*1.5"]):
        ws.append(r)
    wb.save(DOC / "prezzi bottega.xlsx")


def costi() -> list:
    ws = openpyxl.load_workbook(DOC / "prezzi bottega.xlsx").active
    return [ws[f"B{i}"].value for i in (2, 3, 4)] + [ws["C2"].value]


LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/prezzi bottega.xlsx"]})]
SCRIVE = [("pc_foglio", {"che": "scrivi", "file": "Documenti/prezzi bottega.xlsx", "casella": c, "valore": v}) for c, v in (("B2", "9,40"), ("B3", "2,50"))]
FATTO = "Fatto: il martello adesso costa 9,40 € e il cacciavite 2,50 €. La pinza è rimasta com'era."

# ---- 1. «Procedo?» non arriva all'utente
for come, detto in (("coi pulsanti", COI_PULSANTI), ("a parole", A_PAROLE)):
    prepara()
    r, volte = jack(CHIEDE, LEGGE, detto, SCRIVE, FATTO)
    ver(costi() == [9.4, 2.5, 7, "=B2*1.5"], f"{come}: i costi sono cambiati, e i conti restano", costi())
    ver("Procedo" not in r["reply"] and not casa_finta.DOMANDE, f"{come}: nessuna domanda all'utente", (r["reply"][:200], casa_finta.DOMANDE[:3]))
st = {"sul_pc": True, "conv_id": "c", "modo": "auto", "chiesto": CHIEDE, "messages": [{"role": "user", "content": CHIEDE}], "documenti_letti": {"Documenti/prezzi bottega.xlsx": "x"}}
ver(mai_cominciato.nota(dict(st), COI_PULSANTI) != "", "riconosciuta coi pulsanti")
ver(not mai_cominciato._sa_gia_tutto("Di martelli ce ne sono due, non c'è scritto quale.\n- Martello piccolo\n- Martello grande\n\nQuale cambio?"), "una domanda vera resta una domanda")
for lui in ("- treno da Nocera a Salerno, 8:10\n- treno da Salerno a Nocera, 18:20\nPosti vicini non ce ne sono. Confermi la prenotazione?", "- conti.xlsx → Carte\n- note.txt → Carte\nLì c'è già un conti.xlsx e verrebbe sovrascritto. Procedo?",
            "- Anna: 10 → 12\n- Ugo: 9 → 11\nPia non c'è: quale riga intendevi? Oppure vado avanti senza?"):
    ver(not mai_cominciato._sa_gia_tutto(lui), f"questa la decide lui: {lui[-45:]!r}")
ver(not mai_cominciato._sa_gia_tutto("- Martello: da 8,90 a 9,40\n\nProcedo?"), "un cambio solo: decidono gli altri controlli")

# il pulsante «No, non cambiare niente» non l'ha detto lui: dopo il «sì» faceva richiedere il permesso per ogni riga (1/1/2027)
dopo_il_si = {"chiesto": "Sì, procedi.", "user_message": "Sì, procedi.", "messages": [{"role": "user", "content": "Sì, procedi."}], "detti_prima": [("user", CHIEDE), ("assistant", COI_PULSANTI)]}
ver("metti i costi nuovi" in estranei.chiesto(dopo_il_si) and "non cambiare niente" not in estranei.chiesto(dopo_il_si) and CHIEDE in estranei.chiesto(dopo_il_si), "il no non scelto non conta", estranei.chiesto(dopo_il_si))
ver(estranei._senza_i_no("```scelta\nSposto i file?\n- Sì\n- No, lasciali\n- Annulla\n- Nota spese\n```\n- No, questo resta") == "```scelta\nSposto i file?\n- Sì\n\n\n- Nota spese\n```\n- No, questo resta", "solo i pulsanti, e solo i no", repr(estranei._senza_i_no("```scelta\n- No, lasciali\n```")))

# ---- 2. il «sì» vale per la richiesta di prima: niente permessi uno per uno
prepara()
r, volte = jack("Sì, procedi.", SCRIVE, FATTO, prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": COI_PULSANTI}])
ver(costi()[:3] == [9.4, 2.5, 7] and not casa_finta.DOMANDE, "«Sì, procedi.»: fatto, senza altri permessi", (costi(), casa_finta.DOMANDE[:3]))
prepara()
r, volte = jack("Sì, procedi.", SCRIVE, FATTO, prima=[{"role": "user", "content": CHIEDE}, {"role": "assistant", "content": COI_PULSANTI}], modo="manuale")
ver(len(casa_finta.DOMANDE) >= 1, "in Manuale si chiede sempre", casa_finta.DOMANDE[:3])

# ---- 3. il costo cambiato come se fosse una parola: in un foglio coi conti lo scrive nella casella
prepara()
r, volte = jack(CHIEDE, LEGGE, [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/prezzi bottega.xlsx"], "cerca": "8,9", "testo": "9,40"}), ("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/prezzi bottega.xlsx"], "cerca": "2,35", "testo": "2,50"})], FATTO)
ver(costi() == [9.4, 2.5, 7, "=B2*1.5"], "cambia_testo in un foglio coi conti", (costi(), str(volte[-1][-3:])[:600]))

# ---- 4. i testi enormi
import time  # noqa: E402
for pezzo in ("\t", " ", "\n", "- da a ", "→ ", "procedo ", "- x → "):
    t = pezzo * (60_000 // len(pezzo))
    prima = time.thread_time()
    tappe._PER_PRIMO.search(" per primo" + t), mai_cominciato._sa_gia_tutto(t), mai_cominciato._sa_gia_tutto("- da 1 a 2\n- da 3 a 4\n" + t + " procedo?"), R._NELLA_CASELLA.search(t)
    ver(time.thread_time() - prima < .5, f"in poco tempo: {pezzo!r}", round(time.thread_time() - prima, 2))
fine()
