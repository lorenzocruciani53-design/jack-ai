"""«Quante battute ha Viola?», «quanti messaggi ha scritto Marta?» (25/12/2026): con un'AI vera otto battute su tredici. Le conta il codice; e le richieste intere sulla pressione e sul copione, col documento Word vero e un'AI finta che sbaglia come quella."""
from casa_finta import DOC, R, collegamento_pc, fine, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import asyncio
import json
import time

import docx

from app import chi_parla as B

COPIONE = """LA CENA È SERVITA
Commedia in un atto
Personaggi: Viola, la cuoca; Bruno, suo marito; la signora Bianca, un'ospite.
SCENA PRIMA
(La cucina. Viola mescola, Bruno apparecchia.)
BRUNO: Viola, quanti siamo?
VIOLA: In sei. Con la signora Bianca.
BRUNO (sottovoce): Quella di sopra?
VIOLA (piano): Viola non fa gli inviti, Viola cucina.
SIGNORA BIANCA: È permesso? Cercavo Viola.
VIOLA: Eccomi!
VIOLA e BRUNO (insieme): Si accomodi.
SCENA SECONDA
SIGNORA BIANCA: Che profumo. Una cosa sola: niente aglio.
VIOLA: …
BRUNO: Viola?
(Viola guarda la pentola.)
VIOLA: La pizza la offro io.
TUTTI: Buon appetito!"""
n, s = B.nota(COPIONE, "Quante battute ha Viola?")
ver("VIOLA 6 battute" in n and "BRUNO 4 battute" in n and "SIGNORA BIANCA 2 battute" in n and s == [("battute di VIOLA", 6.0, "6")], "le sue, con la didascalia e quelle insieme; non dove la nominano", (n, s))
n, s = B.nota(COPIONE, "Conta le battute della signora Bianca")
ver(s == [("battute di SIGNORA BIANCA", 2.0, "2")], "col nome lungo", (n, s))
n, s = B.nota(COPIONE, "Quante battute ha ogni personaggio?")
ver("VIOLA 6" in n and not s, "di tutti: c'è l'elenco, senza insistere su uno", (n, s))
n, s = B.nota(COPIONE, "Copiami in un foglio tutte le battute di Bruno")
ver("Le battute di BRUNO, nell'ordine:\n1) Viola, quanti siamo?\n2) Quella di sopra?\n3) Si accomodi.\n4) Viola?" in n and not s, "le vuole avere: una per una, nell'ordine", n)
STAMPATO = "ATTO PRIMO\n\nVIOLA\nChe ore sono?\n\nBRUNO\n(guarda fuori)\nLe nove. Viola, hai un treno?\n\nVIOLA\nNo.\n\nBRUNO\nPeccato.\n\nVIOLA (piano)\nDavvero?\n\nFINE\n"
n, s = B.nota(STAMPATO, "How many lines does Viola have?")
ver("VIOLA 3 battute; BRUNO 2 battute" in n and s and s[0][2] == "3", "il nome da solo sulla riga, come nei copioni stampati", (n, s))
CHAT = ("25/12/26, 10:31 - I messaggi sono crittografati end-to-end.\n25/12/26, 10:31 - Marta Verdolini: Ciao! Una cosa: vieni?\n25/12/26, 10:32 - Pia: sì\n25/12/26, 10:32 - Pia: Marta, porto il dolce\ne anche il vino\n"
        "25/12/26, 10:40 - Marta Verdolini: Ok\n25/12/26, 10:41 - Marta Verdolini: Nota: niente noci\n")
n, s = B.nota(CHAT, "Quanti messaggi ha scritto Marta in questa chat?")
ver("Marta Verdolini 3 messaggi; Pia 2 messaggi" in n and s == [("messaggi di Marta Verdolini", 3.0, "3")], "una chat salvata", (n, s))
n, s = B.nota("MARIO: Ciao\nMARIO PADRE: Ciao\nMARIO: Come va?\nMARIO PADRE: Bene\nMARIO: Ah.\n", "quante battute ha Mario?")
ver(s == [("battute di MARIO", 3.0, "3")], "«Mario» e «Mario padre» sono due", (n, s))
for testo, chiesto in (("Ingredienti: farina, uova\nDosi: per quattro\nIngredienti: burro\nDosi: un etto", "quante battute ci sono?"), ("Nome: Marta\nTelefono: 333\nNome: Pia\nTelefono: 347", "quanti messaggi ha scritto Marta?"),
                       (COPIONE, "Leggimi il copione"), (COPIONE, "Chi è il marito di Viola?"), ("Caro diario, oggi ho scritto a Marta: niente. Poi: niente.", "quanti messaggi ho scritto?")):
    ver(B.nota(testo, chiesto)[1] == [] and (testo != COPIONE or B.nota(testo, chiesto)[0] == ""), f"non c'entra: «{chiesto}»", B.nota(testo, chiesto))
inizio = time.perf_counter()
B.nota("VIOLA (" + "a " * 200_000 + "\n" + "VIOLA: ciao a tutti (piano) [forte]\nBRUNO: eh\n" * 30_000, "quante battute ha Viola?")
ver(time.perf_counter() - inizio < 5, f"un copione enorme in {time.perf_counter() - inizio:.1f} s")


# ---- la richiesta intera: il Word vero, la strada vera, e un'AI che sbaglia
async def _si(*_a, **_k):
    return True


async def _niente(*_a, **_k):
    return json.dumps({"pezzi": [], "manca": ""})

collegamento_pc.chiedi_consenso, R._una_riga = _si, _niente
R._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "21", "sistema": "Windows"}]


def jack(testo, *mosse):
    coda, volte, ultima = list(mosse), [], [""]

    async def modello(messages, model, tools=None, **k):
        volte.append([dict(m) for m in messages])
        m = coda.pop(0) if coda else ultima[0]
        if isinstance(m, str):
            ultima[0] = m
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(m)]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion([], testo, username="marta", conv_id_corrente="c1", progetto_codice="pr", modo_code="auto", luogo_pc={"pc": "pc1", "pc_nome": "PC1", "cartella": "C:\\x", "tipo": "sessione"})
    return asyncio.run(tutto())["reply"], volte


def tutto_letto(volte):
    return "\n".join(str(m.get("content")) for m in volte[-1])


pulita()
d = docx.Document()
for r in COPIONE.split("\n"):
    d.add_paragraph(r)
d.save(DOC / "La cena è servita.docx")
LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": "La cena è servita.docx"})]
CHIESTA = "Mi dici quante battute ha Viola ne La cena è servita? È nei Documenti. Mi serve per dividere le prove."
r, v = jack(CHIESTA, LEGGE, "Ci sono **4 battute** di Viola.", "Viola ha 6 battute.")
ver("VIOLA 6 battute" in tutto_letto(v[:2]) and "battute di VIOLA = 6" in tutto_letto(v) and r == "Viola ha 6 battute.", "il copione: il conto giusto sotto al documento, e la risposta sbagliata rimandata", (r, tutto_letto(v)[-900:]))
r, v = jack(CHIESTA, LEGGE, "Viola ha 6 battute.")
ver(r == "Viola ha 6 battute." and "battute di VIOLA = 6" not in tutto_letto(v), "detta giusta: nessun controllo in più", r)
r, v = jack(CHIESTA, LEGGE, "Viola ha 4 battute.")
ver(r.startswith("Viola ha 4 battute.") and "battute di VIOLA = 6" in r, "insiste: il numero giusto lo scrive il codice", r)

d = docx.Document()
d.add_paragraph("Pressione - Mario Danieli")
righe = [("Giorno", "Massima", "Minima", "Note"), ("30/11", "146", "88", ""), ("1/12", "132", "80", ""), ("2/12", "142", "86", ""), ("3/12", "162", "95", "non vale, avevo appena fatto le scale"), ("3/12", "138", "84", "vale questa"), ("4/12", "140", "82", "")]
t = d.add_table(rows=0, cols=4)
for riga in righe:
    for c, x in zip(t.add_row().cells, riga):
        c.text = x
d.save(DOC / "pressione.docx")
r, v = jack("Il medico vuole sapere la media della mia pressione di dicembre, la massima e la minima. La segno nel file pressione.docx, nei Documenti. E quante volte la massima è andata sopra 140?",
            [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": "pressione.docx"})], "Massima 143, minima 85, sopra 140 due volte.", "Massima 138, minima 83, sopra 140 una volta: il 2 dicembre.")
ver("«Massima»: media 138;" in tutto_letto(v[:2]) and "«Massima» sopra 140: 1 volta: 142 (2/12)" in tutto_letto(v) and r.startswith("Massima 138, minima 83") and "Ho ricontrollato" not in r, "la tabella di un Word vero: medie e volte sopra 140", (r, tutto_letto(v)[-1500:]))
fine()
