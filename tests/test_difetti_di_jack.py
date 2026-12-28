"""I difetti di Jack (non dell'AI) trovati il 27/12/2026 in lavori mai visti: una prova fissa per ognuno, con parole diverse da quelle del lavoro in cui si sono visti."""
import casa_finta
from casa_finta import fine, ver

from app import ai_router as r, cambi_di_parole, nella_cartella, ora_giusta


# ---- il nome del PC scritto male
def scelto(chiesto, voluto, *pc):
    e = r._pc_scelto({"pc_utente": [{"nome": x, "id": x + "-id", "acceso": True} for x in pc], "chiesto": chiesto, "richiesta_intera": chiesto}, voluto)
    return e if isinstance(e, str) else e["nome"]


for chiesto, voluto, pc, atteso in (
        ("cambia l'ordine 1204", "1", ["PC1"], "PC1"), ("cambia l'ordine 1204", "1", ["Portatile di Marta"], "Portatile di Marta"), ("apri Word", "computer", ["Casa"], "Casa"),
        ("apri Word", "PC 2", ["PC1", "PC2"], "PC2"), ("apri Word", "casa", ["Casa", "Ufficio"], "Casa")):
    ver(scelto(chiesto, voluto, *pc) == atteso, f"PC «{voluto}» fra {pc}: {atteso}", scelto(chiesto, voluto, *pc))
for chiesto, voluto, pc in (("apri Word sul PC dell'ufficio", "ufficio", ["Casa"]), ("apri Word sul PC 2", "2", ["Casa"]), ("apri Word", "Ufficio", ["Casa"]), ("apri Word", "3", ["PC1", "PC2"]),
                            ("apri Word", "computer", ["Casa", "Ufficio"]), ("apri Word", "1", [])):
    ver(scelto(chiesto, voluto, *pc).startswith("Non trovo il PC"), f"PC «{voluto}» fra {pc}: non si tira a indovinare", scelto(chiesto, voluto, *pc))
ver("«Casa»" in scelto("apri Word", "Ufficio", "Casa"), "e con un PC solo dice come si chiama")

# ---- l'ora di un'altra cosa, detta per spiegare
for t in ("Niente cena, che alle 20 ci aspettano i miei", "Iscrivimi alla gara di domenica, tanto alle 14 devo andare via", "Prenota il campo, perché alle 6 e mezza lavoro"):
    ver(ora_giusta.ore_dette(t) == {}, f"non e' l'ora della prenotazione: {t}", ora_giusta.ore_dette(t))
for t, k in (("Prenota alle 17, che alle 19 devo uscire", (5, 0)), ("Un tavolo a mezzogiorno per due", (0, 0)), ("Il dentista alle 16:30", (4, 30)), ("Prenota la visita che c'è alle 9", (9, 0)), ("Il treno che parte alle 7:40", (7, 40))):
    ver(list(ora_giusta.ore_dette(t)) == [k], f"e' la sua: {t}", ora_giusta.ore_dette(t))

# ---- un tetto di spesa non e' un prezzo da cambiare
a = {"file": ["lettera.docx"], "cerca": "Cordiali saluti", "testo": "Cordiali saluti, Marta"}
for t in ("Non può spendere più di 700 euro al mese", "Solo quelli che costano meno di 30 euro", "Trovami le case sotto casa, non più di 500 € al mese"):
    ver(not cambi_di_parole.numeri(t, a), f"si puo' scrivere: {t}", cambi_di_parole.numeri(t, a))
for t in ("Aumenta tutti i prezzi di 2 euro", "Metti 2 euro in più a tutti", "Più di 30 euro non deve costare niente: abbassa tutto di 5 euro"):
    ver(cambi_di_parole.numeri(t, a), f"resta fermo: {t}")
ver(not cambi_di_parole.numeri("Aumenta tutti i prezzi di 2 euro", a, ["Documenti/Lettera.docx"]), "un documento appena creato si finisce come si vuole")

# ---- «e mettila sul desktop» in fondo, col lavoro diviso in tappe
TAPPA = "Le case sono in elenco.xlsx, nei Documenti. Scrivi una lettera in Word con quelle adatte."
for coda, posto in ((" Firmala Anna Riva, e mettila sul desktop.", "Desktop"), (" Salvala nei Download.", "Download"), (" Firmala Anna Riva.", "Documenti"), (" Poi mettila via.", "Documenti")):
    d = nella_cartella.dove({"richiesta_intera": TAPPA + coda}, TAPPA)
    ver(d[0] == posto, f"«{coda.strip()}»: {posto}", d)
DUE = TAPPA + " Poi fammi una relazione in Word e mettila sul desktop."
ver(nella_cartella.dove({"richiesta_intera": DUE}, TAPPA)[0] == "Documenti", "due documenti: il posto dell'altro non e' il suo", nella_cartella.dove({"richiesta_intera": DUE}, TAPPA))

# ---- «quelle del 2024 in Archivio»: l'anno lo guarda il programma (in_quale_cartella.py)
import asyncio  # noqa: E402

from app import in_quale_cartella as Q  # noqa: E402

ORTO = "Nella cartella Orto dividi le ricevute: i semi e le piante in Verde, gli attrezzi in Ferro. Qualcuna è del 2024, che ho già pagato: mettile in Archivio."
ver(Q.anno_di("Ricevuta n. 7 del 03/12/2024, scadenza 5 gennaio 2024") == "2024", "l'anno di un documento", Q.anno_di("Ricevuta n. 7 del 03/12/2024, scadenza 5 gennaio 2024"))
ver(Q.anno_di("Anno scolastico 2024/2025. Ricevuta del 10/02/2025") == "2025" and Q.anno_di("dal 01/02/2024 al 03/04/2025") == "" and Q.anno_di("modello 2024") == "", "un anno scolastico non e' una data, e due anni diversi non dicono niente")
CARTE = {"zappa.txt": "Ricevuta del 04/05/2024. Zappa", "semi.txt": "Ricevuta del 04/05/2025. Semi di zucca", "rosa.txt": "Ricevuta del 01/03/2025. Una rosa", "tubo.txt": "Un tubo"}
v = Q.contro_l_anno(ORTO, {"zappa.txt": "Ferro", "semi.txt": "Archivio", "rosa.txt": "Verde", "tubo.txt": "Archivio"}, CARTE)
ver(v == {"zappa.txt": ["Ferro", "Archivio"], "semi.txt": ["Archivio", "Archivio"]} or set(v) == {"zappa.txt", "semi.txt"}, "si riguardano solo quelle contro l'anno", v)
ver(Q.contro_l_anno("Dividi le ricevute: i semi in Verde, gli attrezzi in Ferro", {"zappa.txt": "Ferro"}, CARTE) == {}, "senza un anno detto da lui non si tocca niente")
# le eccezioni che stanno scritte dentro al documento: l'intestatario e l'anno (27/12/2026, con un'AI vera: 22 ricevute giuste su 24)
MIE = "Le spese mediche in Salute, la scuola dei ragazzi in Ragazzi. Però quelle intestate a mia sorella tienile da parte, in una cartella Marta. E ce n'è qualcuna del 2025: mettile in Vecchie."
SUE = {"gita.pdf": "Istituto comprensivo\nRicevuta del 20/04/2026\nGita di Ugo Neri\nIntestata a: Marta Verdolini", "denti.pdf": "Studio dentistico\nFattura del 03/12/2025\nIntestata a: Ada Neri",
       "tosse.pdf": "Farmacia Via Marta 3\nScontrino del 02/02/2026\nIntestato a: Ada Neri", "vecchia.pdf": "Farmacia\nScontrino del 02/02/2025\nIntestato a: Marta Verdolini"}
ver(Q.intestate(MIE, list(SUE), SUE) == {"gita.pdf": "Marta"}, "l'intestatario lo legge il codice; se vale anche l'anno non decide lui", Q.intestate(MIE, list(SUE), SUE))
ver(Q.l_anno_decide(MIE, {"denti.pdf": ["Salute", "Vecchie"], "tosse.pdf": ["Salute", "Vecchie"], "gita.pdf": ["Ragazzi", "Marta"]}, SUE) == {"denti.pdf": "Vecchie"}, "fra due letture diverse vale l'anno scritto dentro")
ver(Q.intestate("Le bollette in Casa, le fatture in Studio, quelle intestate a Marta in Marta", ["b.pdf"], {"b.pdf": "Bolletta\nIntestata a: Marta Verdolini"}) == {}, "«quelle» sono le fatture: una bolletta no")
ver(Q.intestate("Le spese mediche in Salute, la scuola in Ragazzi", list(SUE), SUE) == {}, "senza quella regola non si tocca niente")
testo = Q.domanda(ORTO, "Documenti/Orto", list(CARTE), "", CARTE)[1]["content"]
ver("zappa.txt — e' del 2024" in testo and "rosa.txt — e' del 2025" in testo and "tubo.txt — e'" not in testo, "nella domanda c'e' scritto di che anno e'", testo[-700:])

# ---- tanti file: meno per volta, se le cartelle le ha gia' dette lui
def gruppi(chiesto, n):
    quanti = []

    async def chiedi(m, _g, _a):
        righe = [r for r in m[1]["content"].split("\n") if r[:1].isdigit()]
        quanti.append(len(righe))
        return "\n".join(f"{i} = {'Verde' if i % 2 else 'Ferro'}" for i in range(1, len(righe) + 1))

    async def leggi(_q):
        return {}
    elenco = f"Documenti/Orto (C:/Users/x/Documents/Orto): 0 cartelle, {n} file.\n" + "\n".join(f"- cosa{i:02}.txt — 100 byte, 01/02/2025 10:00" for i in range(n))
    asyncio.run(Q.dividi({}, chiesto, elenco, {}, leggi, chiedi))
    return quanti
ver(gruppi(ORTO, 24)[:4] == [12, 12, 12, 12], "ventiquattro file: due gruppi da dodici, due volte", gruppi(ORTO, 24))
ver(gruppi("Nella cartella Orto fai una cartella per ogni cliente e dividi i file", 24)[0] == 24, "una cartella per ogni cliente: tutti insieme, se no i nomi vengono diversi", gruppi("Nella cartella Orto fai una cartella per ogni cliente e dividi i file", 24))

# ---- ritoccare la lettera appena scritta: le righe accanto non si rimettono (da_non_scrivere.senza_vicine)
from app import da_non_scrivere as N  # noqa: E402

LETTERA = "Gentile signora Riva,\n\nle propongo due giorni.\n\nPer confermare basta telefonare in negozio.\n\nCordiali saluti,\nPiero Conti"
s = {"letti_pc": ["«Documenti/Lettera.docx»\n" + LETTERA]}
A = {"file": ["Documenti/Lettera.docx"], "cerca": "le propongo due giorni."}
v = N.senza_vicine(s, {**A, "testo": "Le propongo lunedì o martedì.\n\nPer confermare basta telefonare in negozio.\n\nCordiali saluti,\nPiero Conti"})
ver(v["testo"] == "Le propongo lunedì o martedì." and not N.ripete(s, v), "il seguito ripetuto si toglie, e il cambio si fa", v)
v = N.senza_vicine(s, {**A, "testo": "Gentile signora Riva,\n\nLe propongo lunedì."})
ver(v["testo"] == "Le propongo lunedì.", "anche quello che sta prima", v)
for x in ({**A, "testo": "Le propongo lunedì."}, {**A, "testo": "le propongo due giorni.\n\nPer confermare basta telefonare in negozio."}, {**A, "cerca": "non c'e'", "testo": "Cordiali saluti,\nPiero Conti"}):
    ver(N.senza_vicine(s, x) == x, "qui non c'e' niente da togliere", N.senza_vicine(s, x))

# ---- un menu con le taglie: «3-4 anni» non e' una voce numerata, e «XL» resta «XL» (27/12/2026, con un'AI vera)
from app import pc_pagina as _P  # noqa: E402

_TAGLIE = "3-4 anni, 5-6 anni, 7-8 anni, 9-10 anni, 11-12 anni, S, M, L, XL, XXL".split(", ")
ver(_P.voci_dette(_P.si_sceglie(_TAGLIE)[len(" (si sceglie tra: "):-1]) == _TAGLIE, "le taglie sono dieci voci", _P.voci_dette(", ".join(_TAGLIE)))
ver(_P.voci_dette("1 - City uomo, grigia, 2 - City uomo, blu") == ["1 - City uomo, grigia", "2 - City uomo, blu"], "quelle numerate con la virgola restano intere")

# ---- il conto vendita dei negozi (27/12/2026, con un'AI vera)
from app import conti_detti as _CD, in_quale_cartella as _Q, non_chiesto as _NC  # noqa: E402

_NEGOZI = "Le mie cose le tengono 4 negozi, e per fine anno mi hanno mandato i resoconti. Vorrei una cartella per ogni negozio, coi suoi resoconti. E un foglio Excel con quanto mi deve dare ciascuno: loro si tengono il 30 per cento e il resto è mio. L'Emporio no, si tiene il 40."
ver(_CD._pareggio(_NEGOZI.lower()) == [], "«si tengono il 30 per cento» non sono spese da pareggiare", _CD._pareggio(_NEGOZI.lower()))
ver(_CD._pareggio("marta ha pagato 90, luca 30, io niente: come pareggiamo?") != [], "le spese fra amici si pareggiano ancora")
ver(not _NC._PER_LO_ZIP.search(_NC._ARRIVATI.sub(" ", _NEGOZI)) and bool(_NC._PER_LO_ZIP.search(_NC._ARRIVATI.sub(" ", "Me le hanno mandate ieri: devo mandarle al commercialista"))), "«mi hanno mandato» non chiede uno zip, «devo mandarle» forse si'")
_T = {"a.xlsx": "La Credenza di Ada\nConto vendita", "b.docx": "Cara Livia, abbiamo venduto nove piastrelle. " + "In negozio restano i vasi grandi. " * 12 + "Un caro saluto, Emporio Tufo"}
ver(_Q.col_nome_scritto(_NEGOZI, {"a.xlsx": ["La Credenza di Ada", "Galleria Levante"], "b.docx": ["RESTA", "Casa Verdolini"]}, _T) == {"a.xlsx": "La Credenza di Ada"}, "vale il nome che sta scritto nel documento")
ver(_Q.col_nome_scritto("Dividi le foto in Mare e Monti", {"a.xlsx": ["La Credenza di Ada", "Mare"]}, _T) == {}, "se le cartelle le ha dette lui no")
ver("Emporio Tufo" in str(_Q.domanda(_NEGOZI, "Conto vendita", ["b.docx"], "", _T)), "la firma in fondo alla lettera si legge")

# ---- «mettila sul desktop» non e' lo sfondo
for _t, _si in (("Preparale una lettera in Word con le case che fanno al caso suo, e mettila sul desktop.", False), ("Cambia lo sfondo del desktop", True), ("Metti questa foto sul desktop", True),
                ("Che bello il desktop di Anna, ne voglio uno cosi'", True), ("Put the letter on my desktop, please", False)):
    ver((_NC.impostazione("sfondo", _t) == "") == _si and (_NC.impostazione("sfondo", _t, legge=True) == "") == _si, f"lo sfondo {'c entra' if _si else 'non c entra'}: {_t}", _NC.impostazione("sfondo", _t))
# il revisore non puo' aver spostato niente (27/12/2026, con un'AI vera)
import asyncio  # noqa: E402
from app import ai_router as R, ragionamento as RA  # noqa: E402
BOZZA = "Mi scuso per l'errore. Ci riprovo adesso con tutti e 6 i file, e poi ti dico com'è andata."
FINTA = "1. **Creazione cartelle**\n - Cartella: `Casa_Verdolini`\n - File spostati: `a.pdf`, `b.pdf`"
ver(RA.aggiunge_gesti(BOZZA, FINTA) and not RA.aggiunge_gesti("I file sono stati spostati: 5.", "I file sono stati spostati: 6.") and not RA.aggiunge_gesti("Fa 60 euro", "Fa 66 euro"), "il revisore corregge un conto, e non racconta gesti nuovi")
async def _finto(*a, **k):
    return FINTA
_vero, RA.secondo_parere = RA.secondo_parere, _finto
try:
    _s = {"profonda": True, "user_message": "Fammi una cartella per negozio", "messages": [], "passi": [], "pc_utente": [{"acceso": True}], "nomi_attivi": "pc_apri"}
    ver(asyncio.run(R._secondo_parere(_s, BOZZA)) == BOZZA, "sul PC resta la bozza")
    ver(asyncio.run(R._secondo_parere({**_s, "pc_utente": []}, BOZZA)) == FINTA, "senza un PC di mezzo il revisore fa come prima")
finally:
    RA.secondo_parere = _vero
fine()
