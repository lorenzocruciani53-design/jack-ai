"""Un modulo per piu' persone: che cosa manca a ognuna, e la quota della sua eta' (piu_persone.py)."""
import json
import re

import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import dato_rimasto, elenco_visto as E, piu_persone as P

QUOTE = "«Fino a 5 anni: gratis», «Da 6 a 13 anni: 5,00 €», «Da 14 a 69 anni: 10,00 €», «Da 70 anni in su: 6,00 €»"


def persona(n, i, nome="", eta="", corto=False, quota="Scegli", taglia="Scegli"):
    di = lambda x: f"(di: Persona {i} {x})"  # noqa: E731
    pieno = lambda v: f" (contiene «{v}»)" if v else " (obbligatorio)"  # noqa: E731
    menu = lambda v: ("(obbligatorio) " if v == "Scegli" else "") + f"(contiene «{v}»)"  # noqa: E731
    return [f"{n}. campo di testo: Nome e cognome {di('Età il giorno della camminata Giro corto, 4 km Giro lungo, 1')}{pieno(nome)}", f"{n + 1}. campo di testo: Età il giorno della camminata {di('Nome e cognome Giro corto, 4 km Giro lungo')}{pieno(eta)}",
            f"{n + 2}. scelta: Giro corto, 4 km {di('Nome e cognome Età il giorno della camminata Giro lungo, 11 ')} ({'scelta' if corto else 'non scelta'})", f"{n + 3}. scelta: Giro lungo, 11 km {di('Nome e cognome Età il giorno della camminata')} (non scelta)",
            f"{n + 4}. menu a tendina: Quota {di('Nome e cognome Età il giorno della camminata Giro corto, 4 k')} {menu(quota)} (si sceglie tra: {QUOTE})",
            f"{n + 5}. menu a tendina: Maglietta {di('Nome e cognome Età il giorno della camminata Giro corto, 4 k')} {menu(taglia)} (si sceglie tra: 5-6 anni, 9-10 anni, L, XL, XXL)"]


def pagina(*gente):
    righe = [r for i, g in enumerate(gente) for r in persona(6 + 6 * i, i + 1, **g)]
    s = {"pc_id": "PC1"}
    E.segna(s, "PC1", "browser_elementi", {"mano": 1}, {"ok": True, "testo": "Browser di Jack, mano 1: «Camminata» (https://c.test/iscriviti). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Iscriviti\n" + "\n".join(righe) + "\n29. pulsante: Invia l'iscrizione"})
    return s


A = {"mano": 1, "nome": "Invia l'iscrizione", "numero": 29}
CHI = "Iscrivici alla camminata: io Renzo Baldi, 71 anni, Nina 9 e Elio 5, tutti al giro corto"
s = pagina(dict(nome="Renzo Baldi"), dict(nome="Nina Baldi", eta="9", corto=True, taglia="9-10 anni"), dict(nome="Elio Baldi", eta="5", corto=True, quota="Da 6 a 13 anni: 5,00 €", taglia="5-6 anni"))
elenco = E._elenco(s, "pc_browser_clicca", A)
ver([t for t, _n in P.gruppi(elenco, E.crude(s, "pc_browser_clicca", A))] == ["Persona 1", "Persona 2", "Persona 3"], "le tre persone", P.gruppi(elenco, E.crude(s, "pc_browser_clicca", A)))
d = dato_rimasto.fermo(s, "pc_browser_clicca", A, CHI)
ver(d.startswith("NON PREMUTO") and "Persona 1: «Età il giorno della camminata» (7), uno fra «Giro corto, 4 km» (8), «Giro lungo, 11 km» (9), «Quota» (10), «Maglietta» (11)" in d, "di ognuna che cosa manca, coi numeri", d[:900])
ver("Persona 2: «Quota» (16): ha 9 anni, quindi «Da 6 a 13 anni: 5,00 €»" in d and "Persona 3: in «Quota» (22) c'e' «Da 6 a 13 anni: 5,00 €», ma ha 5 anni: ci va «Fino a 5 anni: gratis»" in d, "la quota va con l'eta'", d[:1500])
passi = json.loads(re.search(r"pc_passi con (\{.*\})\n", d)[1])["passi"]
ver([(x["numero"], x.get("testo")) for x in passi] == [(7, "…"), (8, None), (10, "…"), (11, "…"), (16, "Da 6 a 13 anni: 5,00 €"), (22, "Fino a 5 anni: gratis")], "la fila gia' pronta", passi)
ver(not dato_rimasto.fermo(s, "pc_browser_clicca", A, CHI).count("piu' persone"), "la stessa cosa non la dice due volte")
s = pagina(*[dict(nome=x, eta=e, corto=True, quota=q, taglia="L") for x, e, q in (("Renzo", "71", "Da 70 anni in su: 6,00 €"), ("Nina", "9", "Da 6 a 13 anni: 5,00 €"))])
ver(P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia") == "", "tutto pieno e giusto: non dice niente", P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia"))
s = pagina(dict(nome="Renzo"))
ver(P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia") == "", "una persona sola: ci pensano gli altri controlli")
for voce, f in (("Fino a 5 anni: gratis", (0, 5)), ("Da 14 a 69 anni: 10,00 €", (14, 69)), ("Da 70 anni in su", (70, 199)), ("Over 65", (66, 199)), ("Under 14", (0, 13)), ("6-13 anni", (6, 13)), ("65+", (65, 199)), ("Intero", None), ("Adulti: 10 €", None)):
    ver(P._fascia(voce) == f, f"«{voce}» = {f}", P._fascia(voce))
ver(not P._tariffe(["5-6 anni", "9-10 anni", "L"]), "le taglie non sono tariffe")
# --- appena compare il modulo, prima ancora che provi a mandarlo (27/12/2026)
testo = lambda s: "\n".join(f"(di: {i} x)" for i in range(6))  # noqa: E731
s = pagina({}, {}, {})
d = P.appena_aperto(s, "pc_browser_clicca", A, testo(s))
passi = json.loads(re.search(r"pc_passi con (\{.*\})\n", d)[1])
ver("per 3 persone" in d and passi["dove"] == "browser" and [x["numero"] for x in passi["passi"]] == [6, 7, 8, 10, 11, 12, 13, 14, 16, 17, 18, 19, 20, 22, 23] and "In «Maglietta» si sceglie tra: 5-6 anni" in d, "tutta la fila, subito", d[:900])
ver(P.appena_aperto(s, "pc_browser_clicca", A, testo(s)) == "", "una volta sola")
for perche, gente in (("gia' cominciato", [dict(nome="Renzo"), {}, {}]), ("una persona sola", [{}])):
    ver(P.appena_aperto(pagina(*gente), "pc_browser_clicca", A, testo(s)) == "", perche)
ver(P.appena_aperto(pagina({}, {}), "pc_browser_leggi", A, testo(s)) == "" and P.appena_aperto({"pc_id": "PC1"}, "pc_browser_clicca", A, testo(s)) == "", "leggere non conta, e senza elenco sta zitto")
# --- «Nina» in «Nome e cognome», e l'eta' di quel giorno (27/12/2026)
TUTTI = "Siamo in tre, tutti Baldi: io, che sono Renzo e ho 71 anni, Nina, che ne ha 9, ed Elio, che ne ha 5 ma ne compie 6 proprio il giorno prima. Mi hanno detto che se si è in tre si paga meno, guarda tu sul sito."
s = pagina(dict(nome="Renzo Baldi", eta="71", corto=True, quota="Da 70 anni in su: 6,00 €", taglia="XL"), dict(nome="Nina", eta="9", corto=True, quota="Da 6 a 13 anni: 5,00 €", taglia="9-10 anni"), dict(nome="Elio Baldi", eta="5", corto=True, quota="Fino a 5 anni: gratis", taglia="5-6 anni"))
s["richiesta_intera"] = TUTTI
d = P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia")
passi = json.loads(re.search(r"pc_passi con (\{.*\})\n", d)[1])["passi"] if d else []
ver([(x["numero"], x["testo"]) for x in passi] == [(12, "Nina Baldi"), (19, "6"), (22, "Da 6 a 13 anni: 5,00 €")], "il cognome che manca, gli anni di quel giorno e la quota che va con quelli", d[:900])
for nome, dentro, chiesto, giusto in (("Nome e cognome", "Nina", "Iscrivi Nina e Elio", ""), ("Nome", "Nina", TUTTI, ""), ("Età", "5", TUTTI, ""), ("Età il giorno della gara", "9", TUTTI, ""), ("Età il giorno della gara", "5", "Elio ne ha 5 ma ne compie 6 il giorno dopo", ""),
                                       ("Age on the day", "5", "he is 5 but turns 6 the day before", "6")):
    ver(P._come_ha_detto(nome, dentro, chiesto) == giusto, f"«{dentro}» in «{nome}» -> «{giusto}»", P._come_ha_detto(nome, dentro, chiesto))
# ---- riempito, della pagina si vede una persona sola, e «Persona 3» accanto ai campi non c'e' piu' (AI vera, 27/12/2026: il controllo restava zitto, e il sito rifiutava)
def sola(eta, quota):
    s = {"pc_id": "PC1"}
    E.segna(s, "PC1", "browser_elementi", {"mano": 1}, {"ok": True, "testo": "Browser di Jack, mano 1: «Camminata» (https://c.test/iscriviti). Usa questi numeri con pc_browser_clicca (mano 1):\n18. campo di testo: Nome e cognome (contiene «Elio Baldi»)\n"
            f"19. campo di testo: Età il giorno della camminata (contiene «{eta}»)\n20. scelta: Giro corto, 4 km (scelta)\n21. scelta: Giro lungo, 11 km (non scelta)\n22. menu a tendina: Quota (contiene «{quota}») (si sceglie tra: «Scegli», {QUOTE})\n"
            "23. casella: Pranzo all'arrivo per tutti: polenta e dolce, 8 € a testa (spuntata)\n29. pulsante: Invia l'iscrizione"})
    return s


PICCOLI, RAGAZZI = "Fino a 5 anni: gratis", "Da 6 a 13 anni: 5,00 €"
s = sola(6, PICCOLI)
d = P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia")
ver(d.startswith("NON PREMUTO") and "Elio Baldi" in d and f"ma ha 6 anni: ci va «{RAGAZZI}»" in d, "la fascia sbagliata si vede anche con una persona sola", d[:600])
ver(P.fermo(sola(6, RAGAZZI), "pc_browser_clicca", A, E._elenco(sola(6, RAGAZZI), "pc_browser_clicca", A), "Invia") == "", "la fascia giusta: zitto")
passi = [{"numero": 19, "testo": "6"}, {"numero": 22, "testo": PICCOLI}]
ver(len(P.fasce_giuste(sola("", "Scegli"), "pc_browser_scrivi", A, passi)) == 1 and passi[1]["testo"] == RAGAZZI, "la mette giusta gia' mentre la scrive, con gli anni della stessa fila", passi)
for eta, scelta, perche in (("6", RAGAZZI, "gia' giusta"), ("", PICCOLI, "gli anni non si sanno"), ("6", "Socio onorario", "non e' una fascia")):
    passi = [{"numero": 22, "testo": scelta}]
    ver(P.fasce_giuste(sola(eta, "Scegli"), "pc_browser_scrivi", A, passi) == [] and passi[0]["testo"] == scelta, f"non la tocca: {perche}", passi)
SUOI = "Siamo in tre, tutti Baldi: io, che sono Renzo, e i bambini di mio figlio Marco."
CAMPO = "Nome e cognome di un genitore dei minorenni"
ver(P.genitore_giusto(CAMPO, "Renzo Baldi", SUOI) == "Marco Baldi", "il genitore e' il figlio, non il nonno che scrive")
for campo, testo, chiesto, perche in ((CAMPO, "Marco Baldi", SUOI, "gia' giusto"), ("Nome e cognome", "Renzo Baldi", SUOI, "un altro campo"), (CAMPO, "Renzo Baldi", "I bambini di mio figlio Marco vengono con me", "il cognome non l'ha detto"), (CAMPO, "Renzo Baldi", "Siamo tutti Baldi, io e i miei figli", "il genitore e' lui")):
    ver(P.genitore_giusto(campo, testo, chiesto) == "", f"non lo tocca: {perche}")
from app import spunte as SP  # noqa: E402
PRANZO = "Pranzo all'arrivo per tutti: polenta, salsiccia e dolce, 8 € a testa"
for detto, no in (("Il giro corto. Il pranzo invece no, che a casa ci aspetta mia moglie.", True), ("il pranzo no", True), ("Il pranzo no grazie", True), ("Il pranzo sì", False), ("Il pranzo non so se c'è", False), ("Il pranzo nostro lo paghiamo noi", False), ("Maglietta no, pranzo sì", False)):
    ver(SP.non_la_vuole(PRANZO, detto) is no, f"«{detto}»: {'si toglie' if no else 'resta'}")
# ---- «in tre si paga meno, guarda tu sul sito», e la pagina degli sconti e' nel menu
from app import sconto_chiesto as SC  # noqa: E402
CASA = "Browser di Jack, mano 1: «Camminata» (https://c.test/). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: La camminata\n3. link: Quote e sconti\n4. campo di testo: In quanti siete?{0}\n5. pulsante: Avanti"


# «ne ha 5 ma ne compie 6 proprio il giorno prima»: quel giorno sono 6, e la quota e' quella dei 6 (AI vera, 27/12/2026)
COMPIE = "Ci porto Elio, che ne ha 5 ma ne compie 6 proprio il giorno prima. Giro corto."
for eta, quota, perche in (("5", RAGAZZI, "la quota giusta resta, e gli anni diventano 6"), ("5", PICCOLI, "si correggono tutti e due"), ("6", RAGAZZI, "gia' giusti")):
    s = {**sola("", "Scegli"), "chiesto": COMPIE, "messages": [{"role": "user", "content": COMPIE}]}
    passi = [{"fai": "scrivi", "numero": 19, "testo": eta}, {"fai": "scrivi", "numero": 22, "testo": quota}]
    P.fasce_giuste(s, "pc_browser_scrivi", A, passi)
    ver([p["testo"] for p in passi] == ["6", RAGAZZI], f"compie gli anni il giorno prima: {perche}", passi)
s = {**sola("5", "Scegli"), "chiesto": COMPIE, "messages": [{"role": "user", "content": COMPIE}]}
passi = [{"fai": "scrivi", "numero": 22, "testo": RAGAZZI}]
ver(P.fasce_giuste(s, "pc_browser_scrivi", A, passi) == [] and passi[0]["testo"] == RAGAZZI, "nel campo c'e' ancora 5: la quota dei 6 non si tocca", passi)


def davanti(chiesto, dentro="", testo=CASA):
    s = {"pc_id": "PC1", "messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto}
    E.segna(s, "PC1", "browser_elementi", {"mano": 1}, {"ok": True, "testo": testo.format(dentro)})
    return s


import app.estranei as ES  # noqa: E402
MENO = "Iscrivici. Mi hanno detto che in tre si paga meno, ma come si fa non lo so, guarda tu sul sito."
vera = ES.intera
for chiesto, dentro, testo, si in ((MENO, "", CASA, True), (MENO, " (contiene «Renzo»)", CASA, False), ("Iscrivici alla camminata", "", CASA, False), (MENO, "", CASA.replace("Quote e sconti", "Regolamento"), False)):
    ES.intera = lambda _s, c=chiesto: c
    s = davanti(chiesto, dentro, testo)
    d = SC.nota(s, "pc_browser_apri", {}, testo.format(dentro))
    ver(("«Quote e sconti»" in d and "numero 3" in d) is si and (si or d == ""), f"sconto: {'lo manda alla pagina giusta' if si else 'zitto'}", d[:300])
    ver(SC.nota(s, "pc_browser_apri", {}, testo.format(dentro)) == "", "una volta sola")
ES.intera = vera
# ---- scorsa la pagina, delle prime due persone non si vedeva piu' niente: prima di mandare si rilegge tutta (AI vera, 27/12/2026)
import asyncio  # noqa: E402
from app import spunte  # noqa: E402
VUOLE = "Iscrivi me, Renzo Baldi, 71 anni, Nina Baldi, 9, e Elio Baldi, 5. Facciamo il giro lungo, tutti e tre."
GENTE = (dict(nome="Renzo Baldi", eta="71", corto=True, quota="Da 70 anni in su: 6,00 €", taglia="XL"), dict(nome="Nina Baldi", eta="9", taglia="9-10 anni"), dict(nome="Elio Baldi", eta="5", taglia="5-6 anni"))
s = pagina({}, {}, {})
P.appena_aperto(s, "pc_browser_clicca", A, "(di: x)" * 6)
s["elenchi_pc"], s["righe_pc"] = sola("5", "Scegli")["elenchi_pc"], sola("5", "Scegli")["righe_pc"]
s["richiesta_intera"], chieste = VUOLE, []


async def rilegge(n, a):
    chieste.append((n, a.get("tutta")))
    intera = pagina(*GENTE)
    s["elenchi_pc"], s["righe_pc"], s["scelte_pc"] = intera["elenchi_pc"], intera["righe_pc"], intera["scelte_pc"]
    return "ok"
asyncio.run(P.tutta_la_pagina(s, "pc_browser_clicca", {**A, "nome": "Abbiamo letto il regolamento"}, rilegge))
ver(chieste == [], "una casella non e' l'invio: non rilegge")
asyncio.run(P.tutta_la_pagina(s, "pc_browser_clicca", A, rilegge))
ver(chieste == [("pc_browser_elementi", True)], "prima di «Invia» rilegge il modulo intero", chieste)
d = P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia")
passi = json.loads(re.search(r"pc_passi con (\{.*\})\n", d)[1])["passi"] if d else []
ver([(x["numero"], x.get("testo") or x["nome"]) for x in passi] == [(15, "Giro lungo, 11 km"), (16, "Da 6 a 13 anni: 5,00 €"), (21, "Giro lungo, 11 km"), (22, "Fino a 5 anni: gratis")], "giro e quota della seconda e della terza persona, col giro che ha detto", passi)
altra, chieste[:] = pagina({}), []
asyncio.run(P.tutta_la_pagina(altra, "pc_browser_clicca", A, rilegge))
ver(chieste == [], "un modulo di una persona sola non si rilegge")
pr = spunte.pronta(("browser", "PC1", "1"), E._elenco(s, "pc_browser_clicca", A), "Invia", ["Giro corto, 4 km"], [])
ver([x.get("numero") for x in json.loads(pr.partition(" con ")[2])["passi"]] == [14, 20, None], "tre scelte con lo stesso nome: i gesti pronti dicono il numero, e quella gia' scelta non si tocca", pr)
# ---- il modulo appena aperto, vuoto: chi viene l'utente l'ha detto, e lo scrive tutto l'app (AI vera, 27/12/2026: «iscrizione confermata», col modulo vuoto)
DETTO = ("Siamo in tre, tutti Baldi: io, che sono Renzo e ho 71 anni, e i bambini di mio figlio Marco, cioè Nina, che ne ha 9, ed Elio, che ne ha 5 ma ne compie 6 proprio il giorno prima. Facciamo il giro corto, tutti e tre. "
         "La maglietta a me XL, a Nina quella da 9-10 anni e a Elio quella da 5-6. Il telefono è 333 5550134.")
def _aperto(chiesto, *gente):
    st = pagina(*gente)
    st |= {"richiesta_intera": chiesto, "chiesto": chiesto, "sul_pc": True, "nomi_attivi": "pc_passi pc_browser_clicca"}
    nota = P.appena_aperto(st, "pc_browser_clicca", A, "\n".join(f"(di: {i} x)" for i in range(6)))
    return P.adesso(st), nota, st
fai_, nota_, st_ = _aperto(DETTO, {}, {}, {})
fatti_ = [(x["numero"], x.get("testo") or x["nome"]) for x in (fai_ or ("", {"passi": []}))[1]["passi"]]
ver(fatti_ == [(6, "Renzo Baldi"), (7, "71"), (8, "Giro corto, 4 km"), (10, "Da 70 anni in su: 6,00 €"), (11, "XL"), (12, "Nina Baldi"), (13, "9"), (14, "Giro corto, 4 km"), (16, "Da 6 a 13 anni: 5,00 €"), (17, "9-10 anni"),
               (18, "Elio Baldi"), (19, "6"), (20, "Giro corto, 4 km"), (22, "Da 6 a 13 anni: 5,00 €"), (23, "5-6 anni")], "tutto di tutti, con gli anni di quel giorno", fatti_)
ver(P.adesso(st_) is None and "Restano" not in st_["nota_dopo"] and "li scrive adesso l'app" in nota_, "una volta sola, e non resta niente", st_.get("nota_dopo"))
for perche, chiesto in (("il cognome non l'ha detto", DETTO.replace("tutti Baldi: ", "")), ("ne ha detti due", DETTO.replace("ed Elio, che ne ha 5 ma ne compie 6 proprio il giorno prima", "ed Elio")), ("non ha detto chi viene", "Iscrivici alla camminata")):
    fai_, nota_, _s = _aperto(chiesto, {}, {}, {})
    ver(fai_ is None and "pc_passi con" in nota_, f"{perche}: la fila coi puntini, all'AI", nota_[:200])
fai_, nota_, st_ = _aperto(DETTO.replace("Facciamo il giro corto, tutti e tre.", ""), {}, {}, {})
ver(fai_ and not [x for x in fai_[1]["passi"] if x["fai"] == "spunta"] and "uno fra «Giro corto, 4 km» (8)" in st_["nota_dopo"], "il giro non l'ha detto: resta da scegliere", st_.get("nota_dopo"))
for detto, quanti, atteso in (("Marta Riva 34 anni, Luca Riva (12) e Sara Riva, 8", 3, [("Marta Riva", "34"), ("Luca Riva", "12"), ("Sara Riva", "8")]), ("Via Garibaldi 71, Nina 9 anni", 1, [("Nina", "9")]), ("Sabato, 9 gennaio, vengono Nina, 9 anni, e Elio, 5", 2, [("Nina", "9"), ("Elio", "5")])):
    ver(P.le_persone(detto, quanti) == atteso, f"chi viene: {detto}", P.le_persone(detto, quanti))
# ---- quello che si sa per certo lo mette l'app: glielo si diceva, e l'AI ha premuto di nuovo «Invia» senza il giro di Elio (27/12/2026)
def _da_mandare(chiesto, *gente):
    st, messi = pagina(*gente), []
    st["richiesta_intera"] = st["chiesto"] = chiesto
    st["moduli_di_piu"] = dict(st.get("dove_pc") or {})

    async def fa(n, a):
        messi.append((n.rsplit("_", 1)[1], a.get("numero"), a.get("testo") or a.get("nome")))
        return "ok"
    nota = asyncio.run(P.mette_lui(st, "pc_browser_clicca", A, fa))
    return [m for m in messi if m[0] != "elementi"], nota, st
CORTO = "Siamo in tre, tutti Baldi: io, che sono Renzo e ho 71 anni, Nina, che ne ha 9, ed Elio, che ne ha 5 ma ne compie 6 proprio il giorno prima. Facciamo il giro corto, tutti e tre."
TRE_ = (dict(nome="Renzo Baldi", eta="71", corto=True, quota="Da 70 anni in su: 6,00 €", taglia="XL"), dict(nome="Nina", eta="9", corto=True, quota="Da 6 a 13 anni: 5,00 €", taglia="9-10 anni"), dict(nome="Elio Baldi", eta="6", taglia="5-6 anni"))
m_, nota_, _s = _da_mandare(CORTO, *TRE_)
ver(m_ == [("scrivi", 12, "Nina Baldi"), ("clicca", 20, "scelta: Giro corto, 4 km"), ("scrivi", 22, "Da 6 a 13 anni: 5,00 €")] and "Persona 3, «Giro corto, 4 km»" in nota_, "cognome di Nina, giro e quota di Elio", (m_, nota_))
ver(not [x for x in _da_mandare(CORTO.replace("Facciamo il giro corto, tutti e tre.", ""), *TRE_)[0] if x[0] == "clicca"] and not [x for x in _da_mandare(CORTO.replace("Facciamo il", "Non facciamo il"), *TRE_)[0] if x[0] == "clicca"], "il giro non detto, o detto per dire di no, non si sceglie")
ver(_da_mandare(CORTO, *(dict(nome=f"{n} Baldi", eta=e, corto=True, quota=q, taglia="L") for n, e, q in (("Renzo", "71", "Da 70 anni in su: 6,00 €"), ("Nina", "9", "Da 6 a 13 anni: 5,00 €"))))[:2] == ([], ""), "tutto a posto: non tocca niente")
s_ = _da_mandare(CORTO, *TRE_)[2]
k_ = next(iter(s_["dove_pc"]))
ver(P._di_piu({"dove_pc": {k_: "https://c.test/iscriviti"}, "moduli_di_piu": {k_: "https://c.test/iscriviti?quanti=3"}}, k_) and not P._di_piu({"dove_pc": {k_: "https://c.test/quote"}, "moduli_di_piu": {k_: "https://c.test/iscriviti?quanti=3"}}, k_)
    and not P._di_piu({}, k_), "rifiutato, l'indirizzo perde la domanda in fondo: e' lo stesso modulo")
st_ = pagina(*TRE_)
st_["chiesto"] = CORTO
ver(asyncio.run(P.mette_lui(st_, "pc_browser_clicca", {**A, "nome": "Abbiamo letto il regolamento"}, rilegge)) == "", "una casella non e' l'invio")
# ---- la maglietta di ognuno, e il pulsante col tipo davanti (AI vera, 27/12/2026)
from app import fine_lavoro as F  # noqa: E402
MAGLIE = "Siamo Renzo, Nina ed Elio Baldi. La maglietta a me XL, a Nina quella da 9-10 anni e a Elio quella da 5-6, e passo a prenderle io il venerdì."
TAGLIE = ["Scegli", "3-4 anni", "5-6 anni", "9-10 anni", "L", "XL"]
for chi, giusta in (("Elio Baldi", "5-6 anni"), ("Nina Baldi", "9-10 anni"), ("Renzo Baldi", ""), ("", "")):
    ver(P.voce_per_lui(chi, TAGLIE, MAGLIE) == giusta, f"la maglietta di «{chi}» = «{giusta}»", P.voce_per_lui(chi, TAGLIE, MAGLIE))
s = pagina(dict(nome="Nina Baldi", eta="9", corto=True, quota="Da 6 a 13 anni: 5,00 €", taglia="9-10 anni"), dict(nome="Elio Baldi", eta="5", corto=True, quota="Fino a 5 anni: gratis", taglia="L"))
s["richiesta_intera"] = MAGLIE
passi = [{"fai": "scrivi", "numero": 17, "nome": "Maglietta", "testo": "9-10"}, {"fai": "scrivi", "numero": 11, "nome": "Maglietta", "testo": "9-10"}]
note = P.fasce_giuste(s, "pc_browser_scrivi", A, passi)
ver([x["testo"] for x in passi] == ["5-6 anni", "9-10"] and len(note) == 1, "la taglia sbagliata la corregge mentre riempie, quella giusta non la tocca", (passi, note))
d = P.fermo(s, "pc_browser_clicca", A, E._elenco(s, "pc_browser_clicca", A), "Invia")
ver("«Maglietta» (17) c'e' «L», e l'utente ha detto «5-6 anni»" in d and "(11)" not in d, "e se e' rimasta sbagliata, prima di mandare lo dice", d[:500])
for come in ("pulsante: Invia l'iscrizione", "29. pulsante: Invia l'iscrizione", "Invia l'iscrizione"):
    s = {"rifiutato": ("Invia l'iscrizione", "manca la quota")}
    F.gesto(s, "pc_browser_clicca", {"nome": come}, "MANDATO (l'utente l'aveva confermato).\nBrowser di Jack, mano 1: «Camminata» (https://c.test/fatto)\nNella pagina si legge:\n· Iscrizione ricevuta")
    ver("rifiutato" not in s and s.get("concluso"), f"«{come}»: mandato davvero, il no di prima non vale piu'", s)
# ---- «siamo in tre», e il modulo per una persona sola (AI vera, 27/12/2026)
from app import modulo_a_posto as M, somme  # noqa: E402
NOI = "Siamo in tre, tutti Baldi: io, che sono Renzo e ho 71 anni, Nina, che ne ha 9, ed Elio, che ne ha 5. La maglietta a me XL, a Nina quella da 9-10 anni e a Elio quella da 5-6."


def pag(righe):
    s = {"pc_id": "PC1"}
    E.segna(s, "PC1", "browser_elementi", {"mano": 1}, {"ok": True, "testo": "Browser di Jack, mano 1: «C» (https://c.test/i). Usa questi numeri con pc_browser_clicca (mano 1):\n" + righe})
    return s, E._elenco(s, "pc_browser_clicca", {"mano": 1})
QUANTI = "5. link: Iscriviti\n6. menu a tendina: In quanti siete? (contiene «1») (si sceglie tra: 2, 3, 4, 5)\n7. pulsante: Avanti"
for chiesto, giusto in ((NOI, ["3"]), ("Iscrivi me e basta", []), ("Siamo in uno", []), ("Siamo in venti", [])):
    s, e = pag(QUANTI)
    ver([d["testo"] for d in M.in_quanti(s, "pc_browser_clicca", {"mano": 1}, e, chiesto)] == giusto, f"in quanti siete, «{chiesto[:20]}» = {giusto}", M.in_quanti(s, "pc_browser_clicca", {"mano": 1}, e, chiesto))
s, e = pag("11. menu a tendina: Maglietta (obbligatorio) (contiene «Scegli») (si sceglie tra: 3-4 anni, 5-6 anni, 9-10 anni, XL)")
ver(M.voci_dette(s, "pc_browser_clicca", {"mano": 1}, e, NOI) == [], "tre magliette dette: di chi e' questa non si indovina")
ver([d["testo"] for d in M.voci_dette(s, "pc_browser_clicca", {"mano": 1}, e, "la maglietta da 9-10 anni")] == ["9-10 anni"], "una sola: e' quella")
messi = []


async def mette(n, a):
    messi.append(a.get("nome"))
    return "ok"
s, e = pag("5. link: Iscriviti\n11. menu a tendina: Maglietta (contiene «Scegli») (si sceglie tra: 3-4 anni, 9-10 anni)\n29. pulsante: Invia l'iscrizione")
asyncio.run(M.prima(s, "pc_browser_clicca", {"mano": 1, "nome": "Iscriviti"}, "la maglietta da 9-10 anni", mette))
ver(messi == [], "«Iscriviti» del menu in alto apre una pagina: prima non si riempie niente", messi)
asyncio.run(M.prima(s, "pc_browser_clicca", {"mano": 1, "nome": "Invia l'iscrizione"}, "la maglietta da 9-10 anni", mette))
ver(messi == ["Maglietta"], "con «Invia» si'", messi)
RIGA = "| Casa Verdolini | 509,50 € | 152,85 € | 356,65 € |"
m = re.search(r"152,85", RIGA)
ver(somme._torna_a_parole(RIGA, m, "152,85", ["totale 509,50 euro, dovuto 356,65 euro"]), "la differenza fra due cifre della stessa riga torna")
ver(not somme._torna_a_parole(RIGA.replace("152,85", "153,85"), m, "153,85", ["totale 509,50 euro, dovuto 356,65 euro"]), "se non torna si rifa'")
fine()
