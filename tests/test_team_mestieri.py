"""Ogni mestiere del Team ha quello che gli serve (app/team_mestieri.py): conti, documenti, assunzioni, IVA giusta, mail formali. Senza nessuna AI."""
import os
import pathlib
import sys
import tempfile
from datetime import timedelta

os.environ.update(DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(prefix="team_mestieri"), SECRET_KEY="prova", SUPABASE_URL="", SUPABASE_KEY="", R2_BUCKET="", JACK_PERSONALE="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import (config, connettori, posta_pronta as P, preferenze, push, team, team_accanto as A, team_catalogo as T, team_consigli as C,  # noqa: E402
                 team_fatture as F, team_jack as J, team_mestieri as M, team_schede as S, users)
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

assert not config.SUPABASE_URL
push.manda = lambda *a, **k: 1
conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    if not c:
        print("FAIL", m, str(extra)[:900])


AZIENDA = {"ragione_sociale": "Verdolini Srl", "piva": "12345678903", "indirizzo": "Via Roma 1", "cap": "26900", "comune": "Lodi", "provincia": "LO", "telefono": "0371 000000"}


def crea(settore, regime="ordinario"):
    u = f"capo_{settore}_{regime[:3]}"
    for x in (u, u + "d"):
        users.registra(x, f"{x}@esempio.it", "UnaPasswordLunga5", confermata=True)
    preferenze.imposta(u, {"nome_completo": "Ada Verdolini"})
    t = team.crea(u, "Prova", "azienda", settore, {**AZIENDA, "regime": regime})
    return u, t


# --- il catalogo
ver(T.controlla() == [], "catalogo in ordine", T.controlla())
ver(set(T.SETTORI) == set(M._M), "di ogni mestiere si sa che cosa gli serve", set(T.SETTORI) ^ set(M._M))
app = {a for s in M._M for a in M.scheda(s)["app"]}
ver(app <= set(M.PERCHE) and app <= set(connettori.CATALOGO), "le app consigliate esistono, col loro perche'", app - set(M.PERCHE))
ver(M.SENZA_PREVENTIVI <= set(T.SETTORI) and M.SANITA <= set(T.SETTORI) and set(M._IVA) <= set(T.SETTORI), "i mestieri speciali esistono")
for s in T.SETTORI:
    m = T.moduli_del_settore(s)
    ver(m[:2] == ["fatture", "clienti"] and set(T.BASE) <= set(m) and len(m) == len(set(m)) and len(m) <= 14, f"{s}: fatture, conti, da pagare, documenti e assunzioni", m)
    ver(s == "altro" or (M.scheda(s)["figure"] and len(M.scheda(s)["carte"]) >= 3), f"{s}: chi si assume e quali documenti scadono")

# --- un Team vero per ogni mestiere: la pagina, le istruzioni, la fattura, l'annuncio
domani = (S.oggi_in_italia() + timedelta(days=1)).isoformat()
for s in T.SETTORI:
    u, t = crea(s)
    v = team.vista(u)
    nome = next(m["nome"] for m in v["moduli"] if m["id"] == "fatture")
    ver(nome == ("Fatture" if s in M.SENZA_PREVENTIVI else "Preventivi e fatture") and v["senza_preventivi"] == (s in M.SENZA_PREVENTIVI), f"{s}: i preventivi solo a chi servono", nome)
    ver(v["consigliati"] == [] and len(v["app"]) >= 5, f"{s}: niente da aggiungere, e le app utili", v["consigliati"])
    ver(len(J.per_jack(u)) < 9000, f"{s}: le istruzioni non sono troppo lunghe", len(J.per_jack(u)))
    S.aggiungi(u, "clienti", "clienti", {"nome": "Olmi Prova", "tipo": "Privato", "cf": "RSSMRA80A01H501U", "indirizzo": "Via Larga 3", "cap": "20100", "comune": "Milano", "provincia": "MI"})
    J.esegui("team_documenti", {"azione": "crea", "tipo": "fattura", "cliente": "Olmi Prova", "righe": [{"descrizione": "Lavoro di prova", "quantita": 1, "prezzo": 100}]}, u)
    d = F.leggi(u, F.elenco(u, "fattura")["documenti"][0]["id"])
    aliquota, natura = M.iva_di_partenza(s)
    ver(d["righe"][0]["iva"] == aliquota and d["righe"][0]["natura"] == natura, f"{s}: l'IVA di partenza e' quella del mestiere", d["righe"])
    S.aggiungi(u, "documenti_azienda", "documenti", {"cosa": "DURC", "scade": domani})
    ver(any(x["modulo"] == "documenti_azienda" for x in S.scadenze(team.di(u), S.oggi_in_italia(), 7, u)), f"{s}: avvisa che scade il DURC")
    S.aggiungi(u, "personale", "posizioni", {"ruolo": "aiuto per prova", "orario": "mattina", "stato": "Aperta"})
    g = A.guarda("Scrivi l'annuncio per cercare una persona nuova", u)
    ver(g.suo and not g.scrive and "aiuto per prova" in g.testo and "retribuzione iniziale" in g.testo and "Verdolini Srl" in g.testo and (s == "altro" or M.scheda(s)["figure"][0] in g.testo), f"{s}: l'annuncio sa chi si cerca e le regole", g.testo[:300])

# --- la cura di una persona non va in fattura elettronica; una vendita con l'IVA, o un'azienda, si'
u = "capo_studi_medici_ord"
d = F.emetti(u, F.elenco(u, "fattura")["documenti"][0]["id"])
ver(d["solo_carta"], "la visita di una persona: solo carta o PDF")
try:
    F.xml(u, d["id"])
    ver(False, "il file elettronico per un paziente non si fa")
except ValueError as e:
    ver("Tessera Sanitaria" in str(e), "e dice che cosa fare", e)
ver(F.pdf(u, d["id"])[1][:4] == b"%PDF", "il PDF si'")
base = {"tipo": "fattura", "cliente": {}, "righe": [{"iva": 0}]}
ver(not M.solo_carta("studi_medici", {**base, "cliente": {"piva": "12345678903"}}) and not M.solo_carta("studi_medici", {**base, "cliente": {"cf": "80012345676"}}) and M.solo_carta("studi_medici", base) and not M.solo_carta("studi_medici", {**base, "righe": [{"iva": 22}]}) and not M.solo_carta("bar", base), "a un'azienda, o con l'IVA, resta elettronica")
ver(M.iva_di_partenza("bar", "forfettario") == (0, "N2.2"), "chi e' forfettario resta senza IVA")

# --- gli incassi del giorno entrano nei conti, e una volta sola
u = "capo_bar_ord"
oggi = S.oggi_in_italia()
mese = C._mese(oggi, 1)
for g in range(10):
    S.aggiungi(u, "incassi", "giorni", {"data": (mese + timedelta(days=g)).isoformat(), "contanti": 200, "carte": 300})
S.aggiungi(u, "conti", "movimenti", {"data": mese.isoformat(), "descrizione": "merce", "importo": 3000, "verso": "Uscita"})
n = C.numeri(team.di(u), u, oggi)
ver(n["mesi"][1]["cassa"] == 5000 and n["margine"] == 2000, "cassa 5.000 meno 3.000 di spese: restano 2.000", (n["mesi"][1], n["margine"]))
ver("chiusure di cassa 5.000 €" in C.andamento(n, oggi).replace("\u202f", "."), "e Jack lo legge", C.andamento(n, oggi))
S.aggiungi(u, "conti", "movimenti", {"data": mese.isoformat(), "descrizione": "versamenti in banca", "importo": 4800, "verso": "Entrata"})
n = C.numeri(team.di(u), u, oggi)
ver(n["margine"] == 2000, "gli stessi soldi versati in banca non si contano due volte", n["margine"])

# --- assumere: solo chi gestisce; non si confonde con gli annunci di vendita
S.aggiungi(u, "personale", "candidati", {"nome": "Bea Prova", "esperienza": "tre anni al banco", "stato": "Da sentire"})
g = A.guarda("Chi scelgo tra i candidati?", u)
ver("Bea Prova" in g.testo and "solo su esperienza" in g.testo, "i candidati, confrontati sul lavoro", g.testo)
g = A.guarda("Quanto mi costa assumere un barista?", u)
ver("quello che resta all'azienda" in g.testo and "consulente del lavoro" in g.testo, "assumere si pesa sui conti", g.testo)
g = A.guarda("Aggiungi il candidato Leo Prova, telefono 333 0000000", u)
ver(g.scrive and "personale.candidati" in g.testo, "un candidato da segnare si segna", g.testo[:300])
for frase, si in (("scrivi un annuncio per vendere la mia auto", False), ("scrivi l'annuncio di lavoro per un cameriere", True), ("che domande faccio al colloquio?", True),
                  ("cerchiamo personale per l'estate", True), ("cosa serve per assumere un apprendista?", True), ("quanto ho incassato ieri?", False), ("quanto mi costa all'azienda un istruttore a 1.400 euro lordi al mese?", True), ("quanto costa al mese l'affitto?", False), ("annuncio della casa in via roma", False)):
    ver(M.parla_di_assumere(frase) == si, f"«{frase}»: {'assumere' if si else 'altro'}")

# --- le mail
riga = "Verdolini Srl, Via Roma 1, 26900 Lodi (LO), P.IVA 12345678903, tel. 0371 000000"
formale = "Gentile sig. Olmi,\nle confermo l'appuntamento.\n\nCordiali saluti"
fatta = P.fedele({"testo": formale}, "scrivi a olmi", "Ada Verdolini", riga)["testo"]
ver(fatta.endswith("Cordiali saluti\nAda Verdolini\n" + riga), "una mail di lavoro finisce col nome e l'azienda", fatta)
ver(P.fedele({"testo": fatta}, "x", "Ada Verdolini", riga)["testo"] == fatta, "e una volta sola")
ver(P.fedele({"testo": formale + "\nVerdolini Srl"}, "x", "Ada", riga)["testo"].count("Verdolini Srl") == 1, "se e' gia' firmata dall'azienda si completa")
ver(P.fedele({"testo": "Ciao Leo, ci vediamo stasera?\nAda"}, "x", "Ada", riga)["testo"] == "Ciao Leo, ci vediamo stasera?\nAda", "a un amico niente partita IVA")
ver(P.fedele({"testo": formale}, "x", "Ada", "")["testo"] == formale, "fuori da un Team resta com'e'")
det = "manda una mail a olmi@esempio.it con oggetto «Prova» e testo «Gentile sig. Olmi, a domani. Cordiali saluti»"
ver(P.fedele({"testo": "altro"}, det, "Ada", riga)["testo"] == "Gentile sig. Olmi, a domani. Cordiali saluti", "dettata: identica")
ver("Lei" in P.forma() and "[il tuo nome]" in P.forma() and riga in P.forma("Ada", riga), "le regole della mail formale")
storta = "```testo\nSpett.le Verdolini Ricambi,\nOggetto: Sollecito\n\nGentile Fornitore,\n\nvi segnalo un ritardo.\n```\n\nFine."
ver(P.in_ordine(storta) == "```testo\nOggetto: Sollecito\n\nSpett.le Verdolini Ricambi,\n\nvi segnalo un ritardo.\n```\n\nFine.", "l'oggetto prima del saluto, e un saluto solo", P.in_ordine(storta))
giusta = "```testo\nA: a@esempio.it\nOggetto: Prova\n\nGentile Ada,\nciao.\n```"
ver(P.in_ordine(giusta) == giusta and P.in_ordine("```python\nOggetto: x\n```") == "```python\nOggetto: x\n```", "una mail giusta non si tocca")

# --- quello che si segna a parole va nella sua scheda
for u2, frase, dove in (("capo_bar_ord", "Oggi abbiamo incassato 480 euro in contanti e 1250 con le carte", "modulo incassi"), ("capo_ristoranti_ord", "Chiusura cassa di ieri: 900 contanti, 1.400 carte", "modulo incassi"),
                        ("capo_edilizia_ord", "Il DURC scade il 15 marzo 2027, ricordamelo", "modulo documenti_azienda"), ("capo_trasporti_ord", "L'assicurazione del Daily AB123CD scade il 10 maggio", "mezzi.mezzi"),
                        ("capo_bar_ord", "L'attestato HACCP di Luca scade il 3 aprile 2027", "modulo documenti_azienda")):
    g = A.guarda(frase, u2)
    ver(g.scrive and dove in g.testo, f"«{frase}» va in {dove}", g.testo[:300])
for u2, frase in (("capo_bar_ord", "Quanto abbiamo incassato questa settimana?"), ("capo_edilizia_ord", "Quando scade il DURC?"), ("capo_edilizia_ord", "Abbiamo incassato la fattura 12 di Olmi, 300 euro")):
    ver("SUBITO, una volta sola" not in A.guarda(frase, u2).testo and "modulo documenti_azienda" not in A.guarda(frase, u2).testo, f"«{frase}» non scrive una cassa o un documento")
g = A.guarda("Quali documenti dobbiamo tenere d'occhio?", "capo_studi_medici_ord")
ver("DURC" in g.testo and "Rifiuti sanitari" in g.testo and not g.scrive, "i documenti segnati e quelli del mestiere", g.testo)
ver("nessuna cifra" in M._costo("quanto costa assumere un barista") and "2.190-2.480" in M._costo("quanto mi costa con 1.500 euro lordi al mese"), "il costo solo da un lordo vero", M._costo("quanto mi costa con 1.500 euro lordi al mese"))

# --- i concorrenti: anche se dice «cerca online», col mestiere e il comune e niente di suo
for frase, si in (("Cerca online cosa offrono gli altri della zona e dimmi cosa potrei fare io", True), ("Cosa manca ai concorrenti della mia zona?", True), ("Cerca online il meteo di domani", False), ("Cerca online gli orari dei treni per Lodi", False)):
    ver(A.sugli_altri(frase) == si, f"«{frase}»: {'concorrenti' if si else 'una ricerca qualsiasi'}")
g = A.guarda("Cerca online cosa offrono gli altri della zona", "capo_officine_ord")
ver(g.cerca and all("Lodi" in q and "Verdolini" not in q for q in g.cerca) and "Il comune non" not in g.testo, "le ricerche: mestiere e comune", (g.cerca, g.testo[:300]))

# --- la foto non letta: «scrivilo» non inventa
from app import ai_router as R, team_conti as K  # noqa: E402
dopo = [{"role": "user", "content": "leggi"}, {"role": "assistant", "content": K.FOTO_PIU_TARDI}]
ver(K.foto_mai_letta("Scrivilo nei Conti", dopo) and not K.foto_mai_letta("Scrivi ricavi 120.000", dopo) and not K.foto_mai_letta("Scrivilo nei Conti", dopo[:1]) and not K.foto_mai_letta("Va bene, grazie", dopo), "la foto non letta")

# --- le frasi trovate dal banco del 25/12
from app import team_accanto as AN, team_schede as TS  # noqa: E402
off = "capo_officina_banco"
users.registra(off, f"{off}@esempio.it", "UnaPasswordLunga5", confermata=True)
team.crea(off, "Prova", "azienda", "officine", dict(AZIENDA)); team.cambia_moduli(off, ["rifiuti", "incassi", "documenti_azienda", "canoni"])
ieri = (TS.oggi_in_italia() - AN.timedelta(days=1)).isoformat()
TS.aggiungi(off, "incassi", "giorni", {"data": ieri, "contanti": 210, "carte": 430.5})
g = AN.guarda("Quanto abbiamo incassato ieri?", off)
ver(g.suo and not g.scrive and "ieri: 640,5" in g.testo and "oggi: nessuna chiusura" in g.testo, "l'incasso di ieri, gia' sommato", g)
g = AN.guarda("Ritirati oggi 80 chili di olio esausto", off)
ver(g.scrive and "rifiuti" in g.testo and "Scarico" in g.testo, "il ritiro dell'olio si scrive", g)
ver(AN.guarda("Che contratti scadono nel prossimo mese?", off).suo and not AN.guarda("Che cos'è un contratto a tempo determinato?", off).suo, "i contratti che scadono sono i suoi")

for frase, scrive in (("Hanno portato via 60 kg di batterie", True), ("Quanto abbiamo fatto di cassa ieri?", False), ("Cosa c'è da rinnovare?", False), ("Mi serve un meccanico, scrivi l'annuncio", False), ("Quanto mi costa un meccanico a 1400 lordi?", False)):
    g = AN.guarda(frase, off)
    ver(bool(g.testo) and g.scrive is scrive, f"riconosciuta: «{frase}»", g)
for frase in ("Quanto olio va in una Panda?", "Che documenti servono per aprire un'officina?", "Come si smaltisce l'olio esausto?"):
    ver(not AN.guarda(frase, off).suo, f"non e' dei suoi dati: «{frase}»")

# --- «Scrivilo nei Conti» dopo un bilancio letto da una foto
letto = [{"role": "user", "content": "Leggi questo bilancio"}, {"role": "assistant", "content": "Il bilancio torna. Ricavi 183.450, merci 71.320, personale 52.600, imposte 8.900, utile 17.560"}]
for frase, si in (("Scrivilo nei Conti", True), ("salvalo", True), ("aggiungi il bilancio, è del 2025", True), ("Scrivi una mail al cliente", False), ("Segna 50 euro di carburante", False), ("grazie", False)):
    ver(K.bilancio_di_prima(frase.lower(), letto) is si, f"il bilancio di prima: «{frase}»")
letto_2025 = [letto[0], {"role": "assistant", "content": "Bilancio al 31/12/2025. " + letto[1]["content"]}]
from app import team_accanto as AC  # noqa: E402
capo_b = "capo_del_bilancio"
for x in (capo_b, capo_b + "d"):
    users.registra(x, f"{x}@esempio.it", "UnaPasswordLunga5", confermata=True)
team.crea(capo_b, "Prova", "azienda", "bar", dict(AZIENDA))
nota = AC.scrivi_il_bilancio(capo_b, "Scrivilo nei Conti", letto_2025)
ver(nota and nota.scrive and "L'anno è il 2025" in nota.testo and "conti.bilanci" in nota.testo, "il bilancio va nella sua scheda", nota)
ver(AC.scrivi_il_bilancio(capo_b + "d", "Scrivilo nei Conti", letto_2025) is None and AC.scrivi_il_bilancio("", "Scrivilo nei Conti", letto_2025) is None, "chi non e' il padrone non scrive il bilancio")
ver(K.anno_del_bilancio("scrivilo", letto_2025) == "2025" and K.anno_del_bilancio("scrivilo, e' del 2024", letto) == "2024" and K.anno_del_bilancio("scrivilo", letto) == "", "l'anno del bilancio")
ver(not K.bilancio_di_prima("scrivilo nei conti", dopo), "senza un bilancio letto non si scrive")

# --- le AI cadono dopo una ricerca nelle schede: niente «ho gia' fatto una parte»
from app import ricevute, verita  # noqa: E402
verita_vera = verita._cambiano
verita._cambiano = lambda stato: {"team_schede"}
ver(ricevute._fatto_ma_interrotto({}) == "" and verita._ha_fatto_azioni({"scritto_team": True}), "una ricerca non e' un'azione; una riga scritta si'")
verita._cambiano = verita_vera
print(conti)
sys.exit(1 if conti["fail"] else 0)
