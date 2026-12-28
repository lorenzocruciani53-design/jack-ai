"""Piu' gesti di fila in una chiamata sola (app/passi_pc.py): l'ordine, dove ci si ferma, i permessi, che cosa resta scritto nel
quaderno, e la ricerca per nome nei programmi (elementi.py). Il PC e' finto: qui non si muove e non si batte niente.

    python tests/test_passi_pc.py
"""
import asyncio
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")

from app import ai_router as R, elementi, passi_pc, pc_pagina, ragionamento, verita  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def stato():
    return {"quaderno": ragionamento.Quaderno("compila il modulo"), "messages": []}


def fila(passi, risposte=None, st=None, **altro):
    """Esegue una fila con un PC finto: risposte = {nome dello strumento o (nome, nome elemento): testo}."""
    fatte, dette, st = [], [], st or stato()

    async def uno(_st, nome, a):
        fatte.append((nome, a))
        r = (risposte or {}).get((nome, a.get("nome"))) or (risposte or {}).get(nome) or "Fatto. (CONTROLLO: il campo contiene «x».)\n1. pulsante: Avanti"
        return r(st) if callable(r) else r
    testo = asyncio.run(passi_pc.esegui(st, {"passi": passi, **altro}, uno, lambda n, a: dette.append((n, a))))
    return testo, fatte, st, dette


MODULO = [{"fai": "scrivi", "nome": "Nome", "testo": "Mario"}, {"fai": "scrivi", "nome": "Email", "testo": "mario@esempio.it"},
          {"fai": "clicca", "nome": "Accetto"}, {"fai": "clicca", "nome": "Avanti", "mi_aspetto": "Riepilogo"}]
testo, fatte, st, dette = fila(MODULO, dove="browser", mano=2)
ver([n for n, _a in fatte] == ["pc_browser_scrivi", "pc_browser_scrivi", "pc_browser_clicca", "pc_browser_clicca"], "i gesti partono in ordine, coi loro strumenti", fatte)
ver(all(a["mano"] == 2 for _n, a in fatte) and len({a["serie"] for _n, a in fatte}) == 1 and fatte[0][1]["serie"], "tutti nella stessa mano e nella stessa fila", fatte)
ver(testo.startswith("FATTI 4 GESTI SU 4.") and testo.count("✓") == 4 and testo.count("1. pulsante: Avanti") == 1, "alla fine un elenco solo, quello di adesso", testo)
ver(not ragionamento.fallito("pc_passi", testo) and len(dette) == 4, "riuscita, e l'utente vede ogni passo", dette)
descritti = [d for d, ok, _x in st["quaderno"].passi if ok]
ver(len(descritti) == 4 and descritti[0].startswith("pc_browser_scrivi("), "nel quaderno ogni gesto ha il suo nome", descritti)
ver(st["quaderno"].registra("pc_passi", {"passi": MODULO}, testo) == "" and len(st["quaderno"].passi) == 4, "e la fila non si conta due volte", st["quaderno"].passi)

testo, fatte, st, _d = fila([{"fai": "apri", "testo": "excel"}, {"fai": "tasti", "tasti": "ctrl+n"}, {"fai": "clicca", "x": 10, "y": 20}, {"fai": "scorri"},
                             {"fai": "aspetta", "testo": "Pronto", "secondi": 300}, {"fai": "clicca", "nome": "Home"}], dove="schermo", pc="PC2")
ver([n for n, _a in fatte] == ["pc_apri", "pc_premi_tasti", "pc_clicca", "pc_scorri", "pc_aspetta", "pc_clicca_elemento"], "sullo schermo: gli strumenti dello schermo", fatte)
ver(all(a["pc"] == "PC2" for _n, a in fatte) and fatte[0][1]["cosa"] == "excel" and passi_pc.secondi(fatte[4][1]) == 300, "sul PC giusto", fatte)

# --- dove ci si ferma
testo, fatte, st, _d = fila(MODULO, {("pc_browser_scrivi", "Email"): "Errore: Nella pagina non c'è «Email»: rileggi."}, dove="browser")
ver(len(fatte) == 2 and testo.startswith("FERMO AL GESTO 2 DI 4 (scrivi «mario@esempio.it» in «Email»): i 2 dopo NON li ho fatti"), "un gesto non riesce: ci si ferma li'", testo)
ver("1. ✓ scrivi «Mario» in «Nome»" in testo and "non c'è «Email»" in testo, "dice che cosa ha fatto e perche' si e' fermato", testo)
ver(ragionamento.fallito("pc_passi", testo) and [ok for _d2, ok, _x in st["quaderno"].passi] == [True, False], "e per Jack non e' riuscita", st["quaderno"].passi)
for nome, risposta in (("la scritta attesa non c'e'", "Fatto. (CONTROLLO: «Riepilogo», che ti aspettavi, NON si vede: guarda cosa c'e' adesso prima del prossimo passo.)"),
                       ("il gesto va a vuoto", "SENZA EFFETTO. Cliccato. (SENZA EFFETTO: nella pagina non e' cambiato niente.)"),
                       ("tocca all'utente", "Fatto.\nTOCCA ALL'UTENTE: il sito chiede una verifica «non sono un robot»."),
                       ("il programma risponde con un messaggio", "Cliccato «Rinnova». (CONTROLLO: il programma ha risposto «Seleziona prima un iscritto.». Aveva solo «OK», e l'ho gia' chiuso.)\n\n1. riga: 0021 | Carla Fontana"),
                       ("la pagina chiede OK o Annulla", "Browser di Jack, mano 1: la pagina ha aperto una finestrella e aspetta una risposta. Dice: «Sicuro?»."),
                       ("il campo non ha preso il testo", "Fatto. (CONTROLLO: ATTENZIONE: il campo e' rimasto vuoto.)"),
                       ("il testo non e' finito in un campo", "Scritto (3 caratteri).\n(Attenzione: non vedo il cursore in nessun campo e il testo non compare: forse non e' finito in un campo.)"),
                       ("l'utente ha preso il mouse", "PAUSA: l'utente ha usato il PC mentre scrivevi. Hai scritto solo «Ma»."),
                       ("la cosa da aspettare non arriva", "(NON ANCORA: dopo 60 secondi «Fine» non e' comparso.)"),
                       ("l'utente dice di no", "L'utente NON ha dato il permesso di usare lo schermo: non riprovare.")):
    testo, fatte, _st, _d = fila(MODULO, {("pc_browser_scrivi", "Email"): risposta}, dove="browser")
    ver(len(fatte) == 2 and testo.startswith("FERMO AL GESTO 2 DI 4"), f"{nome}: ci si ferma", (len(fatte), testo[:300]))
testo, fatte, _st, _d = fila(MODULO, {("pc_browser_clicca", "Avanti"): "Fatto. (CONTROLLO: «Riepilogo», che ti aspettavi, NON si vede: guarda.)"}, dove="browser")
ver(len(fatte) == 4 and testo.startswith("FATTI 4 GESTI SU 4, MA DOPO L'ULTIMO QUALCOSA NON TORNA"), "all'ultimo gesto: fatti tutti, ma lo si dice", testo[:200])


def ferma(st):
    st["schermo_fermato"] = True
    return "FERMATO: l'utente ha premuto «Ferma» sul PC."


testo, fatte, _st, _d = fila(MODULO, {("pc_browser_scrivi", "Email"): ferma}, dove="browser")
ver(testo.startswith("FERMATO") and len(fatte) == 2, "«Ferma» ferma tutta la fila", testo)

# --- «scegli» e «spunta»: un clic o una tendina, mai un campo saltato in silenzio (24/12/2026)
testo, fatte, _st, _d = fila([{"fai": "scegli", "nome": "Azienda"}, {"fai": "spunta", "nome": "Newsletter"}, {"fai": "togli la spunta", "nome": "Privato"}, {"fai": "scegli", "nome": "Citta'", "testo": "Sabaudia"},
                              {"fai": "seleziona", "testo": "Bonifico"}, {"fai": "spunta", "nome": "Privacy", "testo": "no"}], dove="browser")
ver([(n, a.get("nome"), a.get("testo"), a.get("acceso")) for n, a in fatte] == [("pc_browser_clicca", "Azienda", None, True), ("pc_browser_clicca", "Newsletter", None, True), ("pc_browser_clicca", "Privato", None, False),
    ("pc_browser_scrivi", "Citta'", "Sabaudia", None), ("pc_browser_clicca", "Bonifico", None, True), ("pc_browser_clicca", "Privacy", None, False)], "ognuno il suo gesto, e com'e' che la si vuole", fatte)
ver(testo.startswith("FATTI 6 GESTI SU 6") and "togli la spunta a «Privato»" in testo, "e nell'elenco si legge che cosa ha fatto", testo[:500])
testo, fatte, _st, _d = fila([{"fai": "scrivi", "nome": "Nome", "testo": "Mario"}, {"fai": "scrivi", "nome": "Note", "testo": ""}, {"fai": "clicca", "nome": "Avanti"}], dove="browser")
ver(len(fatte) == 2 and "«Note»" in testo and "non c'era niente da scriverci" in testo, "un campo senza niente da scrivere non si tocca, ma lo si dice", testo)
ver([pc_pagina.si_o_no(t) for t in ("sì", "Yes", "attiva", "no", "non spuntata", "Azienda", "", None)] == [True, True, True, False, False, None, None, None], "«sì» e «no» si riconoscono")

# --- quello che manda qualcosa si fa da solo, e poi si puo' fare
testo, fatte, st, _d = fila([MODULO[0], {"fai": "clicca", "nome": "Invia"}], {("pc_browser_clicca", "Invia"): passi_pc.DA_SOLO}, dove="browser")
ver([a.get("serie") is None for n, a in fatte if a.get("nome") == "Invia"] == [False, True] and testo.startswith("FERMO AL GESTO 2 DI 2"), "un invio in fondo alla fila si rifa' subito come da solo, fuori dalla fila", (fatte, testo))
testo, fatte, st, _d = fila([MODULO[0], {"fai": "clicca", "nome": "Invia"}, MODULO[1]], {("pc_browser_clicca", "Invia"): passi_pc.DA_SOLO}, dove="browser")
ver("NON MANDATO" in testo and testo.startswith("FERMO AL GESTO 2 DI 3") and len(fatte) == 2, "un invio in mezzo alla fila non parte", testo)
ver(not st["quaderno"].gia_fallito("pc_browser_clicca", {"nome": "Invia", "mano": 1}), "da solo, con la conferma, si puo' fare subito dopo")
testo, fatte, st, _d = fila([MODULO[0], {"fai": "clicca", "nome": "Invia"}], {("pc_clicca_elemento", "Invia"): passi_pc.DA_SOLO}, dove="schermo")
ver("NON MANDATO" in testo and len(fatte) == 2, "in un programma, dove potrebbe essere una chat, l'ultimo resta da rifare da solo", testo)

# --- richieste storte
for passi, che in (([], "nessun gesto"), ("ciao", "un testo"), ([{"fai": "vola"}], "un gesto che non esiste"), ([{"fai": "clicca"}], "un clic senza dire dove"),
                   ([{"fai": "scrivi", "nome": "Nome"}], "scrivere niente"), ([{"fai": "tasti", "tasti": "tab"}] * 21, "troppi")):
    testo, fatte, _st, _d = fila(passi, dove="browser")
    ver(testo.startswith("Errore") and not fatte, f"{che}: non parte niente e lo dice", testo)
testo, fatte, _st, _d = fila('[{"fai": "premi", "tasti": "tab"}, {"fai": "digita", "testo": "ciao"}]', dove="browser")
ver([n for n, _a in fatte] == ["pc_browser_tasti", "pc_browser_scrivi"], "l'elenco dentro un testo e le parole vicine si capiscono", testo)
testo, fatte, _st, _d = fila([{"fai": "clicca", "nome": "Avanti"}], dove="browser")
ver(testo.startswith("Fatto."), "un gesto solo: la risposta di sempre", testo)
q = ragionamento.Quaderno("x")
for _ in range(2):
    q.registra("pc_passi", {"passi": MODULO}, "FERMO AL GESTO 2 DI 4 (…)")
ver(q.gia_fallito("pc_passi", {"passi": MODULO}), "la stessa fila ferma due volte non si rifa' da capo")

# --- dal server vero: permessi, invii, il browser, il testo in un viaggio solo
mandate, risposta = [], {"ok": True, "testo": "Fatto. (CONTROLLO: comparsi «Altro».)\n\nAdesso, finestra «Modulo»\n1. pulsante: Avanti"}


async def chiedi(_utente, _pc, azione, a, attesa=0):
    mandate.append((azione, {k: v for k, v in a.items() if k not in ("chat", "titolo", "entro", "attesa_turno")}, attesa))
    return {"ok": True, "titolo": "Posta - Outlook"} if azione == "schermo_finestra" else dict(risposta)
R.collegamento_pc.chiedi = chiedi


async def niente(*_a, **_k):
    return None
R.collegamento_pc.consenti = niente
R._evento = lambda *a, **k: None


def dal_server(passi, versione="15", **altro):
    mandate.clear()
    st = {**stato(), "username": "prova", "conv_id": "c1", "modo": "automatico", "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": versione}],
          "schermo_ok": {"pc1"}, "user_message": "compila il modulo: Mario, mario@esempio.it", "nomi_attivi": R._NOMI_PC_TUTTI}
    return asyncio.run(R._esegui_schermo(st, "pc_passi", {"passi": passi, **altro})), st


testo, st = dal_server(MODULO, dove="browser")
ver([m[0] for m in mandate] == ["browser_scrivi", "browser_scrivi", "browser_clicca", "browser_clicca"] and mandate[1][1]["nome"] == "Email"
    and mandate[0][1]["serie"] and mandate[3][1]["mi_aspetto"] == "Riepilogo", "browser: al PC arrivano nome, fila e quello che ci si aspetta", mandate)
testo, st = dal_server(MODULO, dove="schermo")
ver([m[0] for m in mandate] == ["schermo_scrivi_testo", "schermo_scrivi_testo", "schermo_clicca_elemento", "schermo_clicca_elemento"]
    and mandate[0][1]["nome"] == "Nome" and mandate[0][1]["testo"] == "Mario", "schermo: clic nel campo e testo in un viaggio solo", mandate)
testo, st = dal_server([MODULO[0], {**MODULO[1], "testo": "mario.rossi@esempio.it"}, *MODULO[2:]], dove="browser")
ver([m[0] for m in mandate] == ["browser_scrivi"] and "mario.rossi@esempio.it" in testo, "un'email che l'utente non ha detto non parte, e la fila si ferma li'", (mandate, testo[:300]))
testo, st = dal_server(MODULO[:1], versione="14", dove="schermo")
ver([m[0] for m in mandate] == ["schermo_clicca_elemento", "schermo_scrivi_testo"] and "nome" not in mandate[1][1], "un Jack di prima sul PC: due viaggi, come sempre", mandate)
testo, st = dal_server([{"fai": "aspetta", "testo": "Installazione completata", "secondi": 300}], dove="schermo")
ver(mandate[0][0] == "schermo_aspetta" and mandate[0][1]["secondi"] == 300 and mandate[0][2] >= 340, "aspettare puo' durare minuti", mandate)
testo, st = dal_server([{"fai": "aspetta", "testo": "Pagamento ricevuto", "secondi": 120, "sparisce": True}], dove="browser")
ver(mandate[0][0] == "browser_aspetta" and mandate[0][1]["sparisce"] and mandate[0][2] >= 160, "anche nel browser", mandate)
chieste, SI = [], [""]


async def conferma(_stato, _pc, _modo, invio, _a):
    chieste.append(invio)
    return SI[0]
R._conferma_messaggio = conferma
testo, st = dal_server([MODULO[0], {"fai": "clicca", "nome": "Invia"}], dove="browser")
ver([m[0] for m in mandate if m[0] in ("browser_scrivi", "browser_clicca")] == ["browser_scrivi", "browser_clicca"] and len(chieste) == 1 and not [m for m in mandate if m[0] == "browser_clicca"][0][1].get("serie"), "browser: «Invia» in fondo alla fila chiede all'utente, una volta, e parte", (testo[:300], mandate, chieste))
SI[0] = "L'utente NON vuole che tu mandi questo messaggio: non mandarlo e non riprovare."
testo, st = dal_server([MODULO[0], {"fai": "clicca", "nome": "Invia"}], dove="browser")
ver(not any(m[0] == "browser_clicca" for m in mandate) and "NON vuole" in testo and len(chieste) == 2, "e se dice di no non parte", (testo[:300], mandate))
testo, st = dal_server([{"fai": "clicca", "nome": "Invia"}, MODULO[0]], dove="browser")
ver("NON MANDATO" in testo and not mandate and len(chieste) == 2, "in mezzo alla fila non parte, e non si chiede niente", (testo, mandate))
for dove, passo in (("browser", {"fai": "scrivi", "nome": "Messaggio", "testo": "ciao", "invio": True, "manda_a": "Verdolini"}),
                    ("schermo", {"fai": "clicca", "nome": "Invia"}), ("schermo", {"fai": "clicca", "nome": "OK", "manda_a": "Verdolini"})):
    testo, st = dal_server([passo], dove=dove)
    ver("NON MANDATO" in testo and not any(m[0] in ("browser_clicca", "browser_scrivi", "schermo_clicca_elemento") for m in mandate) and not st.get("mandato_davvero"),
        f"{dove}: «{passo['nome']}» che manda qualcosa non parte dentro una fila", (testo, mandate))
testo, st = dal_server([{"fai": "clicca", "nome": "Paga ora"}], dove="browser")
ver("NON CLICCATO" in testo and not mandate, "pagare mai", testo)
piano = asyncio.run(R._esegui_schermo({**stato(), "username": "prova", "conv_id": "c1", "modo": "piano", "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True}]},
                                      "pc_passi", {"passi": MODULO, "dove": "schermo"}))
ver("piano" in piano.lower(), "in modalita' piano non si tocca niente", piano)
call = lambda mano, **a: {"id": f"c{mano}", "function": {"name": "pc_passi", "arguments": {"dove": "browser", "mano": mano, "passi": MODULO, **a}}}
ver(R._mano_libera(call(1)) and R._mano_libera(call(1)) != R._mano_libera(call(2)) and not R._mano_libera(call(1, dove="schermo")),
    "piu' mani del browser fanno ognuna la sua fila, insieme")
ver("pc_passi" in R._NOMI_SCHERMO and "pc_aspetta" not in R._NOMI_SCHERMO and all(n in R._AZIONI_SCHERMO for v in passi_pc._GESTI.values() for n in v if n),
    "«aspetta» si chiede solo dentro una fila, e ogni gesto ha la sua azione sul PC")
ver(R._SOLO_GUARDA.match("pc_aspetta") and R._SOLO_GUARDA.match("pc_browser_aspetta") and not verita._FA_DI_TUTTO.match("pc_aspetta"), "aspettare non vale come aver fatto")

# --- nei programmi: per nome, coi doppioni, con quello che compare dopo
def el(n, t="Button", x=10, y=10, v="", p=False, s=""):
    return {"n": n, "t": t, "x": x, "y": y, "v": v, "p": p, "c": False, "s": s}


class Tempo:
    ora = 0.0

    def time(self): return self.ora
    def sleep(self, s): self.ora += s
    perf_counter = time


elementi.time = Tempo()
letture = []
elementi._interroga = lambda *a, **k: letture.pop(0) if len(letture) > 1 else letture[0]
fin = lambda *e: {"finestra": "Prova", "hwnd": 1, "elementi": list(e)}


def cerca(nome, *finestre, numero=None, serie="", scrivere=False, elenco=()):
    letture[:] = finestre
    elementi._elenco()[:] = list(elenco)
    elementi._FILE.clear()
    if serie:
        elementi.in_fila(serie)
        elementi._elenco()[:] = []  # dopo il primo gesto l'elenco e' un altro
    try:
        return elementi.elemento(numero, nome, serie=serie, scrivere=scrivere)
    except elementi.Errore as exc:
        return str(exc)


file_, salva, salva_come = el("File", "MenuItem"), el("Salva\tCtrl+S", "MenuItem", y=40), el("Salva con nome…", "MenuItem", y=60)
ver(cerca("Salva", fin(file_), fin(file_), fin(file_, salva, salva_come), serie="s1") == salva, "la voce che compare dopo si aspetta, e «Salva» non e' «Salva con nome»")
ver("ce n'e' piu' d'uno" in str(cerca("Salva", fin(el("Salva", x=10), el("Salva", x=300)), serie="s2")), "due uguali: non si sceglie a caso")
ver(cerca("Nome", fin(el("Nome", "Text"), el("Nome", "Edit", x=90)), serie="s3", scrivere=True)["t"] == "Edit", "per scrivere vale il campo, non la sua etichetta")
ver(cerca("OK", fin(el("OK", "Text"), el("OK", x=90)), serie="s4")["t"] == "Button", "per cliccare vale il pulsante, non la scritta")
r = cerca("Avanti", fin(el("Nome", "Edit"), el("Email", "Edit", v="a@b"), el("Avanti", s="spento")), serie="s5")
ver("spento" in r and "«Nome»" in r and "«Email»" not in r, "un pulsante spento lo dice subito, coi campi che mancano", r)
ver(cerca("Indietro", fin(el("Indietro", x=5)), numero=2, serie="s6", elenco=[el("Avanti"), el("Indietro", x=5)])["x"] == 5, "dentro una fila il numero e' quello dell'elenco di prima")
r = cerca("Annula", fin(el("Annulla"), el("OK")), serie="s7")
ver("non corrispondono" in r and "«Annulla»" in r, "se non c'e' dice a che cosa somiglia", r)
ver(cerca("salva", fin(salva, salva_come), numero=9) == salva, "numero sbagliato ma nome chiaro: va bene anche fuori da una fila")
ver("non corrispondono" in str(cerca("Inv", fin(el("Invia")), numero=9)), "fuori da una fila un pezzo di nome non basta")
ver(elementi._nome_pulito("3. casella: Accetto le condizioni (non spuntata)") == "Accetto le condizioni", "lo stato copiato nel nome si toglie", elementi._nome_pulito("3. casella: Accetto le condizioni (non spuntata)"))
from app import pc_schermo, riscontro  # noqa: E402
for nome, tipo, detto, bloccato in (("Invia", "Button", "Inv", True), ("Invia", "Button", "Invia", False), ("Paga ora", "Button", "Paga ora", True),
                                    ("Metodo di pagamento", "Button", "Metodo di pagamento", False), ("Mamma: compra il pane", "DataItem", "Mamma", False)):
    try:
        pc_schermo._si_puo(el(nome, tipo), detto); no = False
    except pc_schermo.ErroreSchermo:
        no = True
    ver(no == bloccato, f"«{nome}» chiamato «{detto}»: {'si ferma' if bloccato else 'si clicca'}")
d = riscontro.differenze(fin(el("Accetto", "CheckBox", s="non spuntata")), fin(el("Accetto", "CheckBox", s="spuntata")))
ver(d == ["«Accetto» adesso e' spuntata"], "una casella spuntata si vede", d)
ver(pc_schermo._nel_campo(el("Telefono", "Edit"), "333 1234567") == "", "senza niente da leggere non si accusa nessuno")
riscontro.visto(fin(el("Data", "Edit", v="01/01/2001")))
ver("ATTENZIONE: il campo «Data»" in pc_schermo._nel_campo(el("Data", "Edit"), "25/12/2026"), "se il campo contiene altro lo dice")
riscontro.visto(fin(el("Telefono", "Edit", v="+39 333-1234567")))
ver(pc_schermo._nel_campo(el("Telefono", "Edit"), "333 1234567") == "", "un numero riscritto col suo formato va bene")

# ---- «cambia_testo» nel campo Note, col testo nuovo intero: e' scrivere al posto di quello che c'e' (25/12/2026, con un'AI vera)
from app import ai_router as _R, passi_pc as _P  # noqa: E402

for fai_ in ("cambia_testo", "modifica", "sostituisci", "replace"):
    chi_, con_ = _P.chiamata({"fai": fai_, "testo": "piano alto; culla", "nome": "Note"}, "schermo", None)
    ver(chi_ == "pc_scrivi_testo" and con_.get("sostituisci") is True and con_.get("testo") == "piano alto; culla", f"«{fai_}» con un testo: scrive al posto di quello che c'e'", (chi_, con_))
for detta_, con_, vale_ in (("modifica_testo", {"cerca": "a", "testo": "b"}, "cambia_testo"), ("modifica", {"testo": "b"}, "scrivi"), ("cambia_testo", {}, "cambia_testo"), ("aggiorna_file", {"cerca": "a"}, "cambia_testo"), ("sposta", {}, "sposta")):
    ver(_R._azione_dei_file(detta_, con_) == vale_, f"nei file «{detta_}» vuol dire «{vale_}»", _R._azione_dei_file(detta_, con_))

# Al posto del gesto ha scritto che cos'e' («menu a tendina», «pulsante»): si capisce lo stesso. Prima si buttava via tutta la fila (25/12/2026, con un'AI vera)
from app import passi_pc as _P  # noqa: E402

for passo_, vale_ in (({"fai": "menu a tendina", "nome": "Camera", "testo": "6 - Tripla"}, ("pc_scrivi_testo", {"nome": "Camera", "testo": "6 - Tripla"})), ({"fai": "campo di testo", "nome": "Nome", "testo": "Verdolini"}, ("pc_scrivi_testo", {"nome": "Nome"})),
                      ({"fai": "pulsante", "nome": "Salva"}, ("pc_clicca_elemento", {"nome": "Salva"})), ({"fai": "casella", "nome": "Colazione", "testo": "sì"}, ("pc_clicca_elemento", {"nome": "Colazione", "acceso": True})),
                      ({"fai": "checkbox", "nome": "Culla", "testo": "no"}, ("pc_clicca_elemento", {"nome": "Culla", "acceso": False})), ({"fai": "tendina", "numero": 3, "testo": "Doppia"}, ("pc_scrivi_testo", {"numero": 3, "testo": "Doppia"}))):
    nome_, con_ = _P.chiamata(passo_, "schermo", None)
    ver(nome_ == vale_[0] and all(con_.get(k) == v for k, v in vale_[1].items()), f"«{passo_['fai']}» si capisce", (nome_, con_))
for passo_ in ({"fai": "vola", "nome": "Salva"}, {"fai": "menu a tendina"}, {"fai": ""}, {"nome": "Salva"}, {"fai": "campo di testo", "nome": "Nome"}):
    try:
        ver(False, f"{passo_}: che cosa fare non si sa", _P.chiamata(passo_, "schermo", None))
    except ValueError as exc:
        ver("non capisco" in str(exc) or "manca" in str(exc).lower(), f"{passo_}: che cosa fare non si sa, e si dice", exc)

# ---- una scelta fermata dall'app ferma anche i gesti dopo (26/12/2026: «NON SCELTO» contava come riuscito, e il gesto dopo premeva «Prenota»)
import asyncio as _io  # noqa: E402
from app import ragionamento as _G  # noqa: E402

for no_ in ("NON SCELTO: «10:30» non e' l'ora che ha detto l'utente, che e' alle 16. Scegli «16:00».", "NON CLICCATO: e' un altro giorno", "NON CAMBIATO: quella casella era giusta"):
    fatti_ = []

    async def uno_(stato, nome, a, _no=no_, _f=fatti_):
        _f.append(a.get("nome"))
        return _no if a.get("nome") == "Orario" else "Cliccato «Prenota»."
    detto_ = _io.run(_P.esegui({"quaderno": _G.Quaderno("x")}, {"dove": "browser", "mano": 1, "passi": [{"fai": "scegli", "nome": "Orario", "testo": "10:30"}, {"fai": "clicca", "nome": "Avanti"}, {"fai": "clicca", "nome": "Conferma"}]}, uno_))
    ver(fatti_ == ["Orario"] and detto_.startswith("FERMO AL GESTO 1 DI 3") and no_ in detto_, f"si ferma la fila: {no_[:30]}", (fatti_, detto_[:300]))

# ---- un clic che non serviva non ferma la fila (26/12/2026, con un'AI vera): «clicca Zona» e poi «scegli Zona B»; «Prenota» messo prima dei campi
_TENDINA = "Errore: «Zona» è un menu a tendina: non si apre col clic, si sceglie con pc_browser_scrivi (stesso numero e nome) mettendo in «testo» una delle voci che vedi nell'elenco: «Zona A», «Zona B»."
_PRIMA = ("NON PREMUTO: prima controlla. «Prenota» non e' ancora partito, perche' quello che ha detto l'utente non e' finito tutto al suo posto. Campi ancora vuoti: «Nome e cognome», «Telefono». "
          "Detto dall'utente e non scritto da nessuna parte: «Lidia».")


def due_(passi, risposte):
    fatti_ = []

    async def uno_(stato, nome, a):
        fatti_.append((nome, a.get("nome"), a.get("testo")))
        r = risposte.get(a.get("nome"), "Fatto.")
        return (r.pop(0) if len(r) > 1 else r[0]) if isinstance(r, list) else r
    return fatti_, _io.run(_P.esegui({"quaderno": _G.Quaderno("x")}, {"dove": "browser", "mano": 1, "passi": passi}, uno_))


f_, d_ = due_([{"fai": "clicca", "nome": "Zona"}, {"fai": "scegli", "nome": "Zona", "testo": "Zona B"}, {"fai": "scrivi", "nome": "Targa", "testo": "GU 482 KL"}], {"Zona": [_TENDINA, "Scelto «Zona B» in «Zona»."]})
ver([x[1] for x in f_] == ["Zona", "Zona", "Targa"] and d_.startswith("FATTI 3 GESTI SU 3") and "non serviva" in d_, "«clicca Zona» e poi «scegli Zona B»: si va avanti", (f_, d_))
f_, d_ = due_([{"fai": "clicca", "nome": "Avanti"}, {"fai": "compila", "voci": [{"Nome": "Lidia"}]}], {"Avanti": "Aperta la pagina dopo."})
ver([x[1] for x in f_] == ["Avanti"] and "Ho premuto solo «Avanti»" in d_ and "compila" in d_, "«Avanti» giusto e il resto no: va avanti, e fa vedere i campi veri (27/12/2026)", (f_, d_))
f_, d_ = due_([{"fai": "clicca", "nome": "Prenota"}, {"fai": "compila", "voci": []}], {})
ver(not f_ and d_.startswith("Errore: non capisco"), "un altro pulsante no: non fa niente", (f_, d_))
f_, d_ = due_([{"fai": "clicca", "nome": "3. menu a tendina: Zona"}, {"fai": "scegli", "nome": "Zona", "testo": "Zona B"}], {"3. menu a tendina: Zona": _TENDINA})
ver(len(f_) == 2 and d_.startswith("FATTI 2"), "anche se il nome e' la riga dell'elenco", (f_, d_))
f_, d_ = due_([{"fai": "clicca", "nome": "Zona"}, {"fai": "scrivi", "nome": "Targa", "testo": "GU 482 KL"}], {"Zona": _TENDINA})
ver(len(f_) == 1 and d_.startswith("FERMO AL GESTO 1 DI 2"), "se dopo non sceglie niente li', si ferma e lo dice", (f_, d_))
f_, d_ = due_([{"fai": "clicca", "nome": "Prenota"}, {"fai": "scrivi", "nome": "Nome e cognome", "testo": "Lidia Moretti"}, {"fai": "scrivi", "nome": "Telefono", "testo": "333 5550116"}], {"Prenota": [_PRIMA, "Cliccato «Prenota»."]})
ver([x[1] for x in f_] == ["Prenota", "Nome e cognome", "Telefono", "Prenota"] and d_.startswith("FATTI 4 GESTI SU 4") and "prima vanno riempiti i campi" in d_, "«Prenota» prima dei campi: si riempiono, e si preme in fondo", (f_, d_))
f_, d_ = due_([{"fai": "clicca", "nome": "Prenota"}, {"fai": "scrivi", "nome": "Nome e cognome", "testo": "Lidia Moretti"}, {"fai": "scrivi", "nome": "Telefono", "testo": "333 5550116"}, {"fai": "clicca", "nome": "Prenota"}], {"Prenota": [_PRIMA, "Cliccato «Prenota»."]})
ver([x[1] for x in f_] == ["Prenota", "Nome e cognome", "Telefono", "Prenota"], "se in fondo c'e' gia', non si preme due volte", f_)
f_, d_ = due_([{"fai": "clicca", "nome": "Prenota"}, {"fai": "scrivi", "nome": "Nome e cognome", "testo": "Lidia Moretti"}], {"Prenota": _PRIMA})
ver(len(f_) == 1 and "NON PREMUTO" in d_, "se un campo resta vuoto lo stesso, si ferma", (f_, d_))

# ---- un clic su una tendina gia' a posto (26/12/2026, con un'AI vera, sul sito del treno storico): la fila si fermava al primo gesto di otto, e dalla seconda volta era «hai gia' provato»: sei file di seguito, e il
#      modulo e' rimasto li'
from app import elenco_visto as _E, modulo_a_posto as _M  # noqa: E402

PASQUETTA = "lunedì 29 marzo 2027 (Pasquetta), mattina, ore 9:10"
_VOCI = ["Scegli", PASQUETTA, "lunedì 29 marzo 2027 (Pasquetta), pomeriggio, ore 14:40", "domenica 4 aprile 2027, mattina, ore 9:10"]
_CHIESTO = "Prenotami il treno storico di Pasquetta, quello della mattina: siamo tre adulti e due ragazzi."


def pagina_(treno="Scegli", sale="Borgo Nuovo", altre=()):
    """L'elenco come lo scrive il PC."""
    dentro = lambda v: f" (contiene «{v}»)" if v else ""  # noqa: E731
    righe = ["link: Home", f"menu a tendina: Treno{dentro(treno)}{pc_pagina.si_sceglie(_VOCI, treno, 800)}",
             f"menu a tendina: Dove salite{dentro(sale)} (si sceglie tra: {', '.join(v for v in ('Scegli', 'Ponte Alto', 'Borgo Nuovo') if v != sale)})", "campo di testo: Adulti (contiene «4»)", "campo di testo: Ragazzi", *altre, "pulsante: Prenota i posti"]
    return "Browser di Jack, mano 1: «Treno Storico Verdolini» (https://trenostorico-verdolini.test/prenota). Usa questi numeri con pc_browser_clicca (mano 1):\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(righe, 1))


def davanti_(testo, chiesto=_CHIESTO, **altro):
    st = {"quaderno": _G.Quaderno("x"), "messages": [], "user_message": chiesto, "chiesto": chiesto, "sul_pc": True, **altro}
    _E.segna(st, "", "browser_elementi", {"mano": 1}, {"ok": True, "testo": testo})
    return st


def sul_treno(passi, st, risposte=None):
    """Il PC finto: il clic su una tendina vera non la apre, come nel Jack vero."""
    fatti_ = []

    async def uno_(stato, nome, a):
        fatti_.append((nome, _E._senza_tipo(a.get("nome")), a.get("testo")))
        voce = _E._elenco(stato, nome, a)
        chi = _E._di_chi(voce, {k: v for k, v in a.items() if k != "numero"}, False)
        if (r := (risposte or {}).get(_E._senza_tipo(a.get("nome")))) is not None:
            return r
        if nome == "pc_browser_clicca" and chi[1] == "menu a tendina":
            return f"Errore: «{chi[2]}» è un menu a tendina: non si apre col clic, si sceglie con pc_browser_scrivi (stesso numero e nome) mettendo in «testo» una delle sue voci{pc_pagina.si_sceglie(_E.scelte(stato, nome, a).get(pc_pagina.piano(chi[2])))}."
        return f"Browser di Jack, mano 1: «Treno». (CONTROLLO: il campo contiene «{a.get('testo')}».)"
    return fatti_, _io.run(_P.esegui(st, {"dove": "browser", "mano": 1, "passi": passi}, uno_))


OTTO = [{"fai": "clicca", "nome": "menu a tendina: Treno", "numero": 2}, {"fai": "scrivi", "nome": "campo di testo: Adulti", "numero": 4, "testo": "3", "sostituisci": True},
        {"fai": "scrivi", "nome": "campo di testo: Ragazzi", "numero": 5, "testo": "2"}, {"fai": "clicca", "nome": "pulsante: Prenota i posti", "numero": 6}]
st = davanti_(pagina_(PASQUETTA), toccati_pc={"treno"})
f_, d_ = sul_treno(OTTO, st)
ver([x[1] for x in f_] == ["Adulti", "Ragazzi", "Prenota i posti"] and d_.startswith("FATTI 4 GESTI SU 4") and f"c'e' gia' «{PASQUETTA}»" in d_, "«clicca Treno», ed e' gia' sul treno giusto: gli altri gesti si fanno", (f_, d_))
f_, d_ = sul_treno(OTTO, st)
ver(len(f_) == 3 and "NON ESEGUITO" not in d_, "e la seconda volta pure: niente «hai gia' provato»", (f_, d_))
st = davanti_(pagina_(PASQUETTA), toccati_pc={"treno"})
for _ in range(3):   # il clic da solo, andato male prima: nel quaderno e' un gesto fallito
    st["quaderno"].registra("pc_browser_clicca", _P.chiamata(OTTO[0], "browser", 1)[1], _TENDINA)
f_, d_ = sul_treno(OTTO, st)
ver(len(f_) == 3 and d_.startswith("FATTI 4"), "anche se quel clic, da solo, era gia' fallito tre volte", (f_, d_))
f_, d_ = sul_treno(OTTO, davanti_(pagina_(PASQUETTA)))
ver(len(f_) == 3 and "c'e' gia'" in d_, "la voce l'ha detta l'utente: a posto anche se nessuno l'ha toccata", (f_, d_))

for come in ("Treno", "2", "menu a tendina: Treno", "menu a tendina: Treno (contiene «" + PASQUETTA + "»)", "2. menu a tendina: Treno"):
    f_, d_ = sul_treno([{"fai": "clicca", "nome": come}, OTTO[1]], davanti_(pagina_(PASQUETTA)))
    ver([x[1] for x in f_] == ["Adulti"] and d_.startswith("FATTI 2"), f"detta «{come[:40]}»", (f_, d_))
for fai_ in ("scegli", "seleziona", "select", "click", "apri il menu", "menu a tendina"):
    f_, d_ = sul_treno([{"fai": fai_, "nome": "menu a tendina: Treno", "numero": 2}, OTTO[1]], davanti_(pagina_(PASQUETTA)))
    ver([x[1] for x in f_] == ["Adulti"] or d_.startswith("Errore: non capisco"), f"e con «{fai_}»", (f_, d_))
f_, d_ = sul_treno([OTTO[1], OTTO[0], {"fai": "clicca", "nome": "menu a tendina: Dove salite", "numero": 3}, OTTO[2]], davanti_(pagina_(PASQUETTA), toccati_pc={"dove salite"}))
ver([x[1] for x in f_] == ["Adulti", "Ragazzi"] and d_.startswith("FATTI 4") and d_.count("c'e' gia'") == 2, "in mezzo alla fila, e due tendine di seguito", (f_, d_))

# la voce si sceglie: il clic su quella che c'e' gia', o su un'altra, resta una scelta
f_, d_ = sul_treno([OTTO[0], {"fai": "clicca", "nome": PASQUETTA, "numero": 2}, OTTO[1]], davanti_(pagina_(PASQUETTA)))
ver(f_[0][:2] in (("pc_browser_scrivi", "Treno"), ("pc_browser_scrivi", "Adulti")) and d_.startswith("FATTI 3") and "Errore" not in d_, "«clicca Treno» e «clicca Pasquetta, mattina», che c'e' gia'", (f_, d_))
ALTRO = "domenica 4 aprile 2027, mattina, ore 9:10"
f_, d_ = sul_treno([OTTO[0], {"fai": "clicca", "nome": ALTRO, "numero": 2}, OTTO[1]], davanti_(pagina_(PASQUETTA)))
ver(("pc_browser_scrivi", "Treno", ALTRO) in f_ and len(f_) == 2, "un'altra voce, col clic dopo: si sceglie quella", (f_, d_))
f_, d_ = sul_treno([OTTO[0], {"fai": "scegli", "nome": "Treno", "testo": ALTRO}, OTTO[1]], davanti_(pagina_(PASQUETTA)))
ver(("pc_browser_scrivi", "Treno", ALTRO) in f_ and len(f_) == 2 and d_.startswith("FATTI 3"), "o con «scegli»", (f_, d_))
f_, d_ = sul_treno([{**OTTO[0], "spiegazione": "Scegliere il treno del pomeriggio di Pasquetta"}, OTTO[1]], davanti_(pagina_(PASQUETTA)))
ver([x[1] for x in f_] == ["Treno", "Adulti"] or [x[1] for x in f_] == ["Treno"], "se la voce che vuole e' nella spiegazione, il gesto si fa (apre_e_sceglie)", (f_, d_))

# ancora su «Scegli»
f_, d_ = sul_treno([{"fai": "clicca", "nome": "menu a tendina: Dove salite", "numero": 3}, OTTO[1]], davanti_(pagina_(PASQUETTA, "Scegli"), _CHIESTO + " Saliamo a Ponte Alto."))
ver(f_[:1] == [("pc_browser_scrivi", "Dove salite", "Ponte Alto")] and len(f_) == 2, "su «Scegli», e l'utente l'ha detta: la sceglie l'app", (f_, d_))
st = davanti_(pagina_(PASQUETTA, "Scegli"))
for volta in (1, 2, 3):
    f_, d_ = sul_treno([{"fai": "clicca", "nome": "menu a tendina: Dove salite", "numero": 3}, OTTO[1]], st)
    ver([x[1] for x in f_] == ["Dove salite"] and d_.startswith("FERMO AL GESTO 1 DI 2") and "si sceglie tra" in d_ and "NON ESEGUITO" not in d_, f"su «Scegli», e non si sa quale: ci si ferma con le voci (volta {volta})", (f_, d_))

# una voce di partenza che nessuno ha scelto: i campi si riempiono, il pulsante in fondo una volta aspetta
TAGLIA = ("menu a tendina: Taglia (contiene «8 anni») (si sceglie tra: 10 anni, 12 anni)",)
PASSI_ = [{"fai": "clicca", "nome": "menu a tendina: Taglia"}, OTTO[1], {"fai": "clicca", "nome": "Prenota i posti"}]
st = davanti_(pagina_(PASQUETTA, altre=TAGLIA), "Il costume per Leo, una taglia piu' grande.")
f_, d_ = sul_treno(PASSI_, st)
ver([x[1] for x in f_] == ["Adulti"] and d_.startswith("FERMO AL GESTO 3 DI 3") and "«8 anni»" in d_ and "10 anni" in d_ and "NON PREMUTO" in d_, "«clicca Taglia» su quella di partenza, e poi «Prenota»: prima di premere lo si dice", (f_, d_))
f_, d_ = sul_treno(PASSI_, st)
ver([x[1] for x in f_] == ["Adulti", "Prenota i posti"] and d_.startswith("FATTI 3"), "una volta sola", (f_, d_))
f_, d_ = sul_treno(PASSI_[:2], davanti_(pagina_(PASQUETTA, altre=TAGLIA), "Il costume per Leo, una taglia piu' grande."))
ver([x[1] for x in f_] == ["Adulti"] and d_.startswith("FATTI 2") and '{"fai": "scrivi", "nome": "Taglia", "testo": "…"}' in d_, "senza pulsante in fondo: la fila si fa, e si dice come si cambia", (f_, d_))
f_, d_ = sul_treno([*PASSI_[:2], {"fai": "scrivi", "nome": "Taglia", "testo": "10 anni"}, PASSI_[2]], davanti_(pagina_(PASQUETTA, altre=TAGLIA), "Il costume per Leo, una taglia piu' grande."))
ver([x[1] for x in f_] == ["Adulti", "Taglia", "Prenota i posti"], "la sceglie un gesto dopo: si preme", (f_, d_))

# quelle vere (prove con un'AI, dicembre 2026): il tavolo per quattro alle 20:30, e la fila cliccava «Persone», «Ora» e «Prenota»
TAVOLO = ("Browser di Jack, mano 1: «Trattoria Verdolini» (https://trattoria-verdolini.test/prenota). Usa questi numeri con pc_browser_clicca (mano 1):\n1. campo di testo: Nome e cognome\n2. menu a tendina: Persone (contiene «1») "
          "(si sceglie tra: 2, 3, 4, 5, 6)\n3. campo di testo: Giorno\n4. menu a tendina: Ora (contiene «19:00») (si sceglie tra: 19:30, 20:00, 20:30, 21:00)\n5. pulsante: Prenota")
TAVOLO_ = [{"fai": "scrivi", "nome": "Nome e cognome", "testo": "Mario Verdolini"}, {"fai": "clicca", "nome": "Persone"}, {"fai": "scrivi", "nome": "Giorno", "testo": "09/01/2027"}, {"fai": "clicca", "nome": "Ora"}, {"fai": "clicca", "nome": "Prenota"}]
f_, d_ = sul_treno(TAVOLO_, davanti_(TAVOLO, "Prenota un tavolo per 4 persone il 9 gennaio 2027 alle 20:30, a nome Mario Verdolini."))
ver([x[1:] for x in f_] == [("Nome e cognome", "Mario Verdolini"), ("Persone", "4"), ("Giorno", "09/01/2027"), ("Ora", "20:30"), ("Prenota", None)] and d_.startswith("FATTI 5"), "«clicca Persone» e «clicca Ora»: l'utente l'ha detto, le sceglie l'app", (f_, d_))
st = davanti_(TAVOLO, "Prenota un tavolo per il 9 gennaio 2027, a nome Mario Verdolini: siamo la solita compagnia, al solito orario.")
f_, d_ = sul_treno(TAVOLO_, st)
ver([x[1] for x in f_] == ["Nome e cognome", "Giorno"] and d_.startswith("FERMO AL GESTO 5 DI 5") and "«1» in «Persone», «19:00» in «Ora»" in d_ and '"nome": "Ora"' in d_ and "20:30" in d_, "se non l'ha detto: tutte e due insieme, prima di «Prenota»", (f_, d_))
f_, d_ = sul_treno(TAVOLO_, st)
ver([x[1] for x in f_] == ["Nome e cognome", "Giorno", "Prenota"], "e la seconda volta si preme", (f_, d_))
f_, d_ = sul_treno(TAVOLO_[:4], davanti_(TAVOLO, "Prenota un tavolo per 2 o 3 persone, alle 19:00 o alle 20:30."))
ver([x[1] for x in f_] == ["Nome e cognome", "Giorno"] and d_.count("col clic non cambia") == 2, "due voci dette: non si indovina", (f_, d_))
SOSTA = ("Browser di Jack, mano 1: «Permessi» (https://comune-verdolini.test/sosta). Usa questi numeri con pc_browser_clicca (mano 1):\n1. menu a tendina: Zona (contiene «Zona D») (si sceglie tra: Scegli, Zona A, Zona B, Zona C)\n"
         "2. campo di testo: Targa\n3. menu a tendina: Durata (contiene «Scegli») (si sceglie tra: 3 mesi, 6 mesi, 12 mesi)\n4. pulsante: Invia la domanda")
SOSTA_ = [{"fai": "clicca", "nome": "Zona (contiene 'Zona D')"}, {"fai": "scrivi", "nome": "Targa", "testo": "GU482KL"}, {"fai": "clicca", "nome": "Durata (contiene '6 mesi')"}]
f_, d_ = sul_treno(SOSTA_, davanti_(SOSTA, "Rinnovami il permesso di sosta."))
ver([x[1:] for x in f_] == [("Targa", "GU482KL"), ("Durata", "6 mesi")] and "c'e' gia' «Zona D»" in d_, "«Durata (contiene '6 mesi')», ed e' su «Scegli»: e' quella che vuole", (f_, d_))
f_, d_ = sul_treno(SOSTA_[:2], davanti_(SOSTA, "Cambia il permesso di sosta: adesso sto in zona B."))
ver(f_[0] == ("pc_browser_scrivi", "Zona", "Zona B"), "la pagina arriva con «Zona D», e l'utente ha detto la B: la sceglie l'app", (f_, d_))
f_, d_ = sul_treno(SOSTA_[:2], davanti_(SOSTA, "Il permesso di sosta: di solito sto in zona B.", toccati_pc={"zona"}))
ver([x[1] for x in f_] == ["Targa"], "se in questa richiesta l'ha gia' scelta lui, non si torna indietro", (f_, d_))

# dove il clic serve davvero, e dove non e' una tendina: si fa
f_, d_ = sul_treno([{"fai": "clicca", "nome": "menu a tendina: Ordina per"}, OTTO[1]], davanti_(pagina_(PASQUETTA, altre=("menu a tendina: Ordina per (contiene «Prezzo»)",))), {"Ordina per": "Cliccato."})
ver([x[1] for x in f_] == ["Ordina per", "Adulti"], "un menu fatto coi pulsanti (senza voci nell'elenco): il clic lo apre, e si fa", (f_, d_))
f_, d_ = sul_treno([{"fai": "clicca", "nome": "menu a tendina: Ordina per"}, OTTO[1]], davanti_(pagina_(PASQUETTA, altre=("menu a tendina: Ordina per (contiene «Prezzo»)",))))
ver([x[1] for x in f_] == ["Ordina per", "Adulti"] and d_.startswith("FATTI 2"), "se invece il PC dice che e' una tendina vera, con una voce sola, si va avanti", (f_, d_))
for passo_ in ({"fai": "clicca", "nome": "Home"}, {"fai": "clicca", "nome": "Prenota i posti"}, {"fai": "clicca", "nome": "Che non c'e'"}, {"fai": "clicca", "numero": 1}, {"fai": "clicca", "x": 10, "y": 20}):
    f_, d_ = sul_treno([passo_, OTTO[1]], davanti_(pagina_(PASQUETTA)))
    ver(len(f_) == 2, f"un clic come gli altri si fa: {passo_}", (f_, d_))
st = davanti_("Adesso, finestra «Gestionale»\n1. menu a tendina: Treno (contiene «Pasquetta») (si sceglie tra: Natale, Capodanno)\n2. campo di testo: Adulti")
st["elenchi_pc"][("schermo", "", "")] = st["elenchi_pc"].pop(("browser", "", "1"))
f_ = []


async def uno_s(stato, nome, a):
    f_.append((nome, a.get("nome")))
    return "Cliccato."
d_ = _io.run(_P.esegui(st, {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Treno"}, {"fai": "scrivi", "nome": "Adulti", "testo": "3"}]}, uno_s))
ver([x[1] for x in f_] == ["Treno", "Adulti"], "in un programma con le finestre il clic apre la tendina: si fa", (f_, d_))

import time as _t  # noqa: E402

piu_lento = 0.0
for lungo in ("Pasquetta, mattina (contiene '" * 1500, "4 persone alle 20:30 " * 2000, "(" * 40000, "a" * 40000, "contiene «x» " * 3000, "Scegli " * 6000):
    st = davanti_(TAVOLO.replace("4, 5, 6", ", ".join(f"voce {i}" for i in range(300))), lungo)
    for detto_ in (lungo, "Persone " + lungo, "Persone (contiene '" + lungo, "Persone"):
        t0 = _t.time()
        _P._su_una_tendina(st, "pc_browser_clicca", {"mano": 1, "nome": detto_, "serie": "s"}, [("pc_browser_scrivi", {"nome": lungo})] * 19, {})
        _P._ancora_di_partenza(st, "pc_browser_clicca", {"nome": lungo}, {"Persone": "1"})
        _E.gia_li(st, "pc_browser_clicca", {"mano": 1, "nome": detto_})
        piu_lento = max(piu_lento, _t.time() - t0)
ver(piu_lento < 1.5, "con testi enormi resta svelto", f"{piu_lento:.1f} s")

# da solo, in una fila di uno
f_, d_ = sul_treno([OTTO[0]], davanti_(pagina_(PASQUETTA)))
ver(not f_ and PASQUETTA in d_ and not _G.fallito("pc_passi", d_), "una fila di un gesto solo: si dice che cosa c'e' gia'", (f_, d_))
f_, d_ = sul_treno([OTTO[0], {"fai": "clicca", "nome": "Dove salite"}], davanti_(pagina_(PASQUETTA), toccati_pc={"dove salite"}))
ver(not f_ and d_.startswith("FATTI 2") and "non e' cambiato niente" in d_, "due tendine gia' a posto e basta: niente da fare, e si dice", (f_, d_))

# ---------------------------------------------------------------- «scegli 3» nella voce 6, che e' una tendina (27/12/2026, con un'AI vera: venti domande per «In quanti siete?»)
MENU_ = "1. link: La camminata\n2. link: I percorsi\n3. link: Quote e sconti\n4. link: Regolamento\n5. link: Iscriviti"
CASA_ = "Browser di Jack, mano 1: «Camminata» (https://camminata.test/). Usa questi numeri con pc_browser_clicca (mano 1):\n" + MENU_
MODULO_ = "Browser di Jack, mano 1: «Camminata» (https://camminata.test/iscriviti). Usa questi numeri con pc_browser_clicca (mano 1):\n" + MENU_ + "\n6. menu a tendina: In quanti siete? (contiene «1») (si sceglie tra: 2, 3, 4, 5, 6, 7, 8)\n7. pulsante: Avanti"
st, f_ = davanti_(CASA_), []


async def uno_c(stato, nome, a):
    f_.append((nome, a.get("nome"), a.get("testo")))
    if a.get("nome") == "Iscriviti":
        nuovo = davanti_(MODULO_)
        stato["elenchi_pc"], stato["scelte_pc"] = nuovo["elenchi_pc"], nuovo["scelte_pc"]
    return MODULO_
d_ = _io.run(_P.esegui(st, {"dove": "browser", "passi": [{"fai": "clicca", "nome": "Iscriviti", "numero": 5}, {"fai": "scegli", "nome": "3", "numero": 6}, {"fai": "clicca", "nome": "Avanti", "numero": 7}]}, uno_c))
ver([x[1:] for x in f_] == [("Iscriviti", None), ("In quanti siete?", "3"), ("Avanti", None)], "la voce si sceglie nel menu della pagina appena aperta", (f_, d_))
st = davanti_(MODULO_)
ver(_E.intendi(st, "pc_browser_clicca", {"mano": 1, "nome": "3", "numero": 6}) == ("pc_browser_scrivi", {"mano": 1, "nome": "In quanti siete?", "numero": 6, "testo": "3"}), "anche da solo", _E.intendi(st, "pc_browser_clicca", {"mano": 1, "nome": "3", "numero": 6}))
ver(_E.intendi(st, "pc_browser_clicca", {"mano": 1, "nome": "3"})[1].get("nome") == "Quote e sconti", "«3» senza la voce resta la voce 3 dell'elenco", _E.intendi(st, "pc_browser_clicca", {"mano": 1, "nome": "3"}))
ver(_E.intendi(st, "pc_browser_clicca", {"mano": 1, "nome": "9", "numero": 6})[0] == "pc_browser_clicca", "una voce che non c'e' non si sceglie")

ver(_E.intendi(davanti_(MODULO_), "pc_browser_clicca", {"mano": 1, "nome": "In quanti siete?", "numero": 6, "spiegazione": "Sceglie 3 dalla tendina"})[1].get("testo") == "3", "«sceglie 3 dalla tendina»: la sceglie", _E.intendi(davanti_(MODULO_), "pc_browser_clicca", {"mano": 1, "nome": "In quanti siete?", "numero": 6, "spiegazione": "Sceglie 3 dalla tendina"}))
ver(_E.intendi(davanti_(MODULO_), "pc_browser_clicca", {"mano": 1, "nome": "In quanti siete?", "numero": 6, "spiegazione": "Scelgo fra 2 e 3"})[0] == "pc_browser_clicca", "due voci nominate: non si indovina")

# «clicca 13, Cerca un titolo», «scrivi 13», senza il nome: e' lo stesso campo, anche se i numeri intanto sono cambiati (27/12/2026)
import asyncio as _aio  # noqa: E402
from app import passi_pc as _P  # noqa: E402
_visti = []
async def _uno_(_stato, nome_, a_):
    _visti.append((nome_, a_.get("nome")))
    return "Fatto. (CONTROLLO: il campo «Cerca un titolo» ora contiene «Gufi».)"
_aio.run(_P.esegui({"pc_id": "PC1", "chiesto": "cerca i gufi"}, {"dove": "schermo", "passi": [{"fai": "clicca", "nome": "Cerca un titolo", "numero": 13}, {"fai": "scrivi", "testo": "Gufi", "numero": 13, "invio": True}]}, _uno_))
ver(("pc_scrivi_testo", "Cerca un titolo") in _visti, "chi scrive col solo numero, dopo averci cliccato, scrive in quel campo", _visti)

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
