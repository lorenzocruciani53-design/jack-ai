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
fine()
