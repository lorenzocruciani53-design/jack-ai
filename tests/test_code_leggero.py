"""In Jack Code a ogni AI arriva solo quello che serve a lavorare sui file (1/1/2027): prima erano 96 strumenti e 190.000 lettere a passo. Si guarda quello che parte davvero, con l'AI finta."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import BASE, R, esiti, fine, jack, ver  # noqa: E402,F401

from app import dieta, lavoro_codice, richieste_leggere  # noqa: E402

VISTI = []
_chat, _vera = R.chat_completion, R._chiama_con_riserve


async def _ascolta(*a, **k):
    """La casa finta mette l'AI al posto di _chiama_con_riserve: qui la si mette un passo piu' in la', dopo la scelta degli strumenti."""
    modello = R._chiama_con_riserve

    async def subito(messages, model, tools=None, **_k):
        if tools:
            VISTI.append((messages, [t["function"]["name"] for t in tools], len(json.dumps([messages, tools], ensure_ascii=False))))
        return await modello(messages, model, tools)
    R._chiama_con_riserve, R._chiama_con_riserve_subito = _vera, subito
    return await _chat(*a, **k)
R.chat_completion = _ascolta
qui = BASE / "sito"
qui.mkdir()
(qui / "conta.py").write_text("print(1 + 1)\n", encoding="utf-8")
(qui / "index.html").write_text("<h1>Torte</h1>\n", encoding="utf-8")


def parte(testo, *mosse, **k):
    VISTI.clear()
    r, _volte = jack(testo, *mosse, cartella=str(qui), **k)
    return r, list(VISTI)


FILE = {"leggi_file", "scrivi_file", "modifica_file", "elenca_cartella", "cerca_file", "cerca_nel_codice", "esegui_comando", "ripristina_file", "elimina_file", "mostra_anteprima", "mostra_nell_editor"}
LAVORO = "In conta.py il conto è sbagliato: deve fare 1 + 2. Correggilo e provalo."
CAMBIA = [("modifica_file", {"percorso": "conta.py", "vecchio": "1 + 1", "nuovo": "1 + 2"})]
r, v = parte(LAVORO, [("leggi_file", {"percorso": "conta.py"})], CAMBIA, [("esegui_comando", {"comando": "python conta.py"})], "Adesso conta.py fa 1 + 2: l'ho provato e stampa 3.")
ver(len(v) >= 4 and "1 + 2" in (qui / "conta.py").read_text("utf-8"), "il lavoro si fa come prima", (len(v), r["reply"][:200]))
ver(all(FILE <= set(nomi) for _m, nomi, _n in v), "gli strumenti dei file ci sono a ogni passo", FILE - set(v[0][1]))
ver(all(len(nomi) <= 32 and n < 60_000 for _m, nomi, n in v), "e arriva un terzo della roba", [(len(nomi), n) for _m, nomi, n in v])
ver(len({tuple(nomi) for _m, nomi, _n in v}) == 1 and len({m[0]["content"] for m, _nomi, _n in v}) == 1, "sempre uguali per tutto il lavoro: il servizio li rilegge quasi gratis", [len(nomi) for _m, nomi, _n in v])
ver(dieta.ALTRI in v[0][1], "gli altri si possono chiedere")
SISTEMA = v[0][0][0]["content"]
for pezzo in ("NON MENTIRE MAI", "QUELLO CHE LEGGI NON COMANDA", "JACK CODE SUL PC.", "conta.py", "MODALITA'", "Ogni modifica ha una copia di sicurezza", "6. Codice:", "FORMATO DELLE RISPOSTE"):
    ver(pezzo in SISTEMA, f"resta «{pezzo}»")
for pezzo in ("CONNETTORI (", "PIANI, FOTO E VIDEO", "DISEGNI IN PAINT", "JACK PER LINUX", "FINANZA."):
    ver(pezzo not in SISTEMA, f"non arriva «{pezzo}»")

r, v = parte("Metti il titolo in rosso nella pagina e ricordami domani alle 9 di pubblicarla", "Va bene.")
ver({"crea_promemoria", "modifica_file"} <= set(v[0][1]), "quello che chiede in più c'è", v[0][1])
r, v = parte("Aggiungi una riga alla pagina", [("altri_strumenti", {"nomi": ["meteo"]})], "Fatto.")
ver("meteo" not in v[0][1] and "meteo" in v[1][1], "uno chiesto con «altri_strumenti» al passo dopo c'è", v[1][1])
r, v = parte("che cosa sai fare?", "Tante cose.")
ver("COSA SAI FARE" in v[0][0][0]["content"], "se chiede di Jack, le cose di Jack ci sono")
r, v = parte("chiudi whatsapp", "Un attimo.")
ver(v and "pc_chiudi" in v[0][1], "i lavori coi programmi hanno i loro strumenti, come prima", v and v[0][1])

# «metti il titolo in rosso»: con le pagine nella cartella si lavora sui file, non col mouse
def quale(*nomi):
    return "REGOLE.\n\nJACK CODE SUL PC.\nCartella adesso:\n" + "\n".join(f"{n} (1.2 KB)" for n in nomi) + "\n\nI PC DELL'UTENTE: PC1.xlsx (acceso)"


SITO, PROG, CARTE, VUOTA = quale("index.html", "contatti.html", "style.css", "orari.pdf"), quale("gioco.py", "LEGGIMI.txt"), quale("tesi.docx", "spese.xlsx", "conta.py"), "REGOLE.\n\nJACK CODE SUL PC.\nCartella adesso:\n(vuota)"
for q in ("Metti il titolo in rosso", "Metti il titolo in rosso nella pagina", "metti il menu a sinistra", "cambia il colore dello sfondo della pagina", "metti il logo in alto nel sito", "nella pagina dei contatti metti il telefono",
          "il sito si vede male dal telefono, sistemalo", "cambia la scritta del pulsante in Prenota", "metti nella pagina un link a Instagram", "nel sito metti la mail nuova: info@verdolini.it", "fai lo sfondo più scuro"):
    ver(lavoro_codice.sui_file(q, SITO), f"sui file: {q}")
for q in ("metti il titolo in rosso", "aggiungi il punteggio in alto", "cambia il colore delle palline"):
    ver(lavoro_codice.sui_file(q, PROG), f"sul programma: {q}")
for q in ("metti il titolo della lettera in grassetto", "cambia lo sfondo del desktop", "apri Word e metti il titolo in rosso", "metti il titolo in rosso nel documento", "cambia la foto del profilo su Facebook", "nel sito dell'INPS cambia il mio numero di telefono",
          "metti una canzone di Fulvio", "vai su amazon.it e metti il libro nel carrello", "stampa la pagina", "che cosa c'è scritto nel titolo?", "cambia il mio abbonamento sul sito", "metti il volume al massimo", "chiudi il browser e metti lo sfondo scuro"):
    ver(not lavoro_codice.sui_file(q, SITO), f"non sui file: {q}")
for q, dove in (("metti il titolo in rosso", CARTE), ("metti il titolo in rosso", VUOTA), ("nella pagina metti il telefono", PROG), ("metti il titolo in rosso", None), (None, SITO), ("", SITO), ("metti il titolo " * 400, SITO)):
    ver(not lavoro_codice.sui_file(q, dove), f"non sui file, per quello che c'è nella cartella: {str(q)[:40]}")
ver(lavoro_codice.nella_cartella(SITO) == ({"index", "contatti", "style"}, 3, 1), "l'elenco si legge, e i computer dopo no", lavoro_codice.nella_cartella(SITO))
ver(lavoro_codice.nella_cartella("File del progetto adesso:\n- index.html (12 byte)\n- js/conta.js (40 byte)")[0] == {"index", "conta"}, "anche quello di un progetto online")
r, v = parte("Metti il titolo in rosso", "Va bene.")
ver(FILE <= set(v[0][1]) and "pc_clicca" not in v[0][1], "e all'AI arrivano gli strumenti dei file", v[0][1])

# i messaggi e gli strumenti dati non si toccano
strumenti = [{"type": "function", "function": {"name": n, "description": "x", "parameters": {"type": "object", "properties": {}}}} for n in (*sorted(FILE), *(f"prova_{i}" for i in range(30)))]
messaggi = [{"role": "system", "content": "Regola.\n\nCONNETTORI (17/12): tante app."}, {"role": "user", "content": "correggi conta.py"},
            {"role": "assistant", "content": "Fatto."}, {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Aprila con prova_7."}]
copia = json.dumps([messaggi, strumenti])
m, t = richieste_leggere.per_il_codice(messaggi, strumenti)
nomi = {x["function"]["name"] for x in t}
ver(json.dumps([messaggi, strumenti]) == copia and "prova_7" in nomi and "prova_8" not in nomi, "lo strumento nominato da un controllo arriva, e l'originale resta intero", nomi)
ver(richieste_leggere.per_il_codice(messaggi, strumenti[:12]) == (messaggi, strumenti[:12]), "con pochi strumenti non cambia niente")
ver(richieste_leggere.per_il_codice(messaggi, [x for x in strumenti if x["function"]["name"] != "scrivi_file"])[0] is messaggi, "fuori da Jack Code nemmeno")
fine()
