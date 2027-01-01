"""Il secondo parere ha rovinato una risposta giusta (1/1/2027): 320 euro di contributo per i libri, diventati 490 con tre figli dai nomi inventati. Gli arrivava il documento delle iscrizioni tagliato a meta'."""
import asyncio

from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

from app import ai_router as R, prove_lette as P, ragionamento as RA

BANDO = "«Documenti/Libri/bando.pdf»\n" + "Il contributo si chiede in Comune, allo sportello della scuola. " * 40 + "\nISEE da 10.500,01 a 15.500 euro: 110 euro per la media, 170 per la superiore.\n«Documenti/Libri/iscrizioni.docx»\nChi | Dove\nNora Serra | Scuola media\nIvo Serra | Scuola superiore\nMarta Serra | Università"
BOZZA = "L'ISEE che vale è quello del 2026.\n\n- Nora (scuola media): **110 euro**\n- Ivo (scuola superiore): **170 euro**\n- Per due figli: **40 euro**\n\nTotale: **320 euro**\n\nMarta è all'università, quindi non rientra."
INVENTATA = "L'ISEE che vale è quello del 2026.\n\n- Maria (scuola media): **110 euro**\n- Luca (scuola superiore): **170 euro**\n- Giulia (scuola superiore): **170 euro**\n- Per due figli: **40 euro**\n\nTotale: **490 euro**"
GIUSTA = "L'ISEE che vale è quello del 2026.\n\n- Nora (scuola media): **110 euro**\n- Ivo (scuola superiore): **170 euro**\n- Per due figli: **40 euro**\n\nTotale: **320 euro**, entro il 29 gennaio.\n\nMarta Serra è all'università: non rientra."
DOMANDA = "Ho tre figli: in tutto quanto ci danno di contributo per i libri?"

visti: list = []


def revisore(corretta, errore="il totale della bozza non torna con le iscrizioni dei ragazzi"):
    async def chiama(messaggi):
        visti.append(messaggi[1]["content"])
        return f"ERRORE: {errore}\nCORRETTA:\n{corretta}" if corretta else "OK"
    return chiama


def prova(stato, corretta, bozza=BOZZA, **altro):
    visti.clear()
    vera, R._testo_senza_diretta = R._testo_senza_diretta, revisore(corretta, **altro)
    try:
        return asyncio.run(R._secondo_parere({"profonda": True, "user_message": DOMANDA, "chiesto": DOMANDA, "passi": [], "pc_utente": [], "nomi_attivi": "", **stato}, bozza))
    finally:
        R._testo_senza_diretta = vera


LETTO = {"sul_pc": True, "messages": [{"role": "user", "content": DOMANDA}, {"role": "tool", "tool_call_id": "a", "content": BANDO}]}
r = prova(LETTO, "")
ver(r == BOZZA and "Marta Serra | Università" in visti[0] and "Ivo Serra" in visti[0], "chi ricontrolla vede il documento fino in fondo", visti[0][-600:])
ver(prova(LETTO, INVENTATA) == BOZZA, "tre figli dai nomi inventati: resta la risposta di prima")
ver(prova(LETTO, GIUSTA) == GIUSTA, "una correzione coi nomi veri passa")
ver(prova(LETTO, GIUSTA, errore="l'ordine era Maria (media), Luca e poi Giulia (superiore)") == BOZZA, "anche se i nomi inventati stanno solo nel motivo")
ver(prova({"messages": [{"role": "user", "content": DOMANDA}]}, "L'autore è Alessandro Manzoni, e il romanzo esce nel 1827: " + "così si legge nelle storie della letteratura. " * 5, bozza="L'autore è Giovanni Verga, e il romanzo esce nel 1827: " + "così si legge. " * 9).startswith("L'autore è Alessandro"), "senza documenti letti un nome nuovo è una correzione come le altre")
LUNGO = {"sul_pc": True, "messages": [{"role": "tool", "tool_call_id": str(i), "content": f"«Documenti/{i}.txt»\n" + f"riga del documento numero {i}\n" * 900} for i in range(4)]}
t = P.documenti(LUNGO)
ver(len(t) < P.TUTTO + 800 and "NON e' un errore" in t and "numero 3" in t, "troppo lungo: si taglia, e si dice che manca un pezzo", len(t))
ver(P.documenti({"messages": LETTO["messages"]}) == "", "le pagine del web restano com'erano: bastano le righe coi numeri")
for corretta, nomi in (("Il totale è 320 euro, e Nora prende 110.", []), ("Il totale va chiesto a Giulia Serra.", ["Giulia"]), ("Il totale è 320. Poi c'è Marta Serra.", []), ("Quindi:\n- Totale: 320 euro in tutto\n- Scadenza: il 29 gennaio", []), ("- Maria (scuola media): **110 euro**", ["Maria"]), ("Il totale è 320 euro: entro Lunedì, di Gennaio.", [])):
    ver(P.nomi_inventati(corretta, BOZZA, BANDO, DOMANDA) == nomi, f"nomi dal niente: {corretta[:50]!r}", P.nomi_inventati(corretta, BOZZA, BANDO, DOMANDA))
fine()
