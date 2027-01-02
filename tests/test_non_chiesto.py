"""Sul PC si fa quello che l'utente ha chiesto, e non altro (app/non_chiesto.py, 24/12/2026).

    python tests/test_non_chiesto.py
"""
import json
import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
os.environ.update({k: "" for k in ("SUPABASE_URL", "SUPABASE_KEY", "DATI_LOCALI", "JACK_PERSONALE", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY",
                                   "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "BRAVE_API_KEY")})
os.environ["SECRET_KEY"] = "t"
sys.path.insert(0, str(RADICE))

from app import non_chiesto as N  # noqa: E402

tutto = True


def ver(c, nome, extra=""):
    global tutto
    tutto &= bool(c)
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:600]}"), flush=True)


FOTO = "Nella cartella «Foto vacanze» sul desktop rinomina tutte le foto in Sardegna 1, Sardegna 2 e così via, dalla più vecchia alla più recente."
SPESA = "Apri il blocco note, scrivi la lista della spesa: latte, pane, uova e caffè, una cosa per riga, e salvala sul desktop col nome spesa."
GATTO = "Apri Photoshop e schiarisci la foto del gatto che sta nei Download."

# ------------------------------------------------------------------ i nomi in serie
for t, v in ((FOTO, "Sardegna {n}"), ("rinomina le foto della cartella Mare come Mare 1, Mare 2, Mare 3...", "Mare {n}"), ("Rename the photos to Trip 1, Trip 2 and so on", "Trip {n}"),
             ("rinominale Gita_1, Gita_2 eccetera", "Gita_{n}"), ("rinomina le foto in Festa di Anna 1, Festa di Anna 2, …", "Festa di Anna {n}"),
             ("Benenne die Fotos um: nenne sie Urlaub 1, Urlaub 2 usw.", "Urlaub {n}"),
             ("rinomina il file relazione in relazione finale", ""), ("sposta fattura 1 e fattura 7", ""), ("ho 1 cane e 2 gatti", ""), (None, "")):
    r = N.in_serie(t)
    ver(r == v if v != "Urlaub {n}" else r.endswith("Urlaub {n}"), f"nomi in serie: {str(t)[:60]}", r)

# ------------------------------------------------------------------ la strada giusta dentro il rifiuto
r = N.invece({"cartella": "Desktop", "file": ["Foto vacanze"]}, FOTO)
ver("azione «rinomina»" in r and "«Desktop/Foto vacanze»" in r and '["Sardegna {n}"]' in r and "«sposta»" not in r, "chi voleva rinominare si sente dire «rinomina», con la chiamata pronta", r)
r = N.invece({"cartella": "Desktop/Sardegna", "file": ["*"]}, FOTO)
ver("«Desktop/Sardegna»" in r, "la cartella e' quella della chiamata", r)
r = N.invece({"file": ["Desktop/Foto vacanze"]}, FOTO)
ver("«Desktop/Foto vacanze»" in r, "anche col percorso intero", r)
r = N.invece({"cartella": "Download", "file": ["*.pdf"]}, "Metti tutte le fatture che stanno nei Download in una cartella Fatture sul desktop")
ver("«sposta»" in r and "«rinomina»" not in r, "chi voleva spostare: «sposta»", r)
ver("Il file lo fa il programma" in N.invece({}, "Esporta l'elenco dei clienti dal gestionale"), "chi voleva esportare: nel programma")
ver("si fa in quel programma" in N.invece({}, "salva il documento di Word col nome lettera"), "e chi voleva salvare")
# Coi file gia' numerati, il no allo zip diceva ancora «ha chiesto di RINOMINARE»: un'AI li avrebbe rinominati un'altra volta (26/12/2026)
FATTO = {"fatti_pc": [("pc_file_cambia", '{"azione": "rinomina", "file": ["*"], "cartella": "Desktop/Lisbona"}', "PC1: Rinominati in Desktop/Lisbona: 7, controllato.")]}
ver(N.gia_fatte(FATTO) == {"rinomina"} and N.gia_fatte({"fatti_pc": [("pc_file_cambia", '{"azione": "rinomina"}', "Errore: non c'e'")]}) == set() == N.gia_fatte({}), "quello che e' gia' riuscito", N.gia_fatte(FATTO))
r = N.invece({"cartella": "Desktop/Lisbona", "file": ["*"]}, "Me le rinomini mettendo davanti un numero? Poi mi servono due documenti", N.gia_fatte(FATTO))
ver("gia' rinominati" in r and "Vai avanti con quello che manca" in r and "RINOMINARE" not in r, "gia' rinominati: si va avanti col resto", r)
r = N.invece({"cartella": "Desktop/Lisbona", "file": ["*"]}, "Rinominale con un numero davanti e poi spostale in una cartella Viaggio", N.gia_fatte(FATTO))
ver("gia' rinominati" in r and "«sposta»" in r and "RINOMINARE" not in r, "rinominati si', spostati no: resta quello", r)
for corta in ("Rinominami le foto", "stampami la lettera", "elenca i file", "numera le foto", "converti in pdf", "cambia lo sfondo", "cancella la riga 3", "Jack, svuota il cestino", "copia i file sulla chiavetta", "apri Word"):
    ver(N.si_capisce(corta), f"corta, ma e' italiano: «{corta}»")
for altra in ("ok", "", "Обнови таблицу", "写一封信", "Kopyala", None, 7):
    ver(not N.si_capisce(altra), f"questa no: {altra!r}")
r = N.sui_file("sposta", {"file": ["*"], "cartella": "Desktop/Lisbona"}, "Rinominami le foto", {"rinomina"})
ver(r.startswith("NON FATTO") and "gia' rinominati" in r, "anche al posto di «sposta»", (r, N.si_capisce("Rinominami le foto"), bool(N._RINOMINA.search("Rinominami le foto"))))

# ------------------------------------------------------------------ esportare: il file lo fa il programma, non lo scrive l'AI
FATTURE = "Dal gestionale esporta l'elenco delle fatture e salvalo sul desktop col nome «fatture dicembre». Se c'è già, sostituiscilo."
r = N.sui_file("stampa", {"file": []}, FATTURE)
ver("ma di esportare" in r and '"nome": "Esporta"' in r, "«esporta l'elenco» non e' una stampa: gli si danno i gesti pronti", r)
r = N.sui_file("crea_cartella", {"nome_cartella": "Desktop/fatture dicembre"}, FATTURE)
ver(r.startswith("NON FATTO") and '"nome": "Esporta"' in r and '"nome": "Nome file", "testo": "Desktop/fatture dicembre"' in r and "azione «scrivi»" not in r, "esporta: niente cartella, e la strada e' quella del programma", r)
visto = {"elenchi_pc": {("schermo", "PC1", ""): {30: ("voce di menu", "File", "")}}}
stato = dict(visto)
r = N.non_esportato(stato, {"file": ["Desktop/fatture dicembre.txt"], "testo": "Elenco fatture dicembre 2026"}, FATTURE)
ver(r.startswith("NON SCRITTO") and '{"fai": "clicca", "nome": "Esporta"}' in r and '"testo": "Desktop/fatture dicembre"' in r, "esporta: un file col solo titolo non si scrive", r)
r = N.come_si_esporta(FATTURE)
gesti = json.loads(r[r.index("["):r.rindex("]") + 1])
ver([g["fai"] for g in gesti] == ["clicca", "clicca", "scrivi", "clicca"] and gesti[2] == {"fai": "scrivi", "nome": "Nome file", "testo": "Desktop/fatture dicembre", "sostituisci": True} and "Poi," not in r,
    "col nome detto: tutti i gesti pronti in una chiamata, e la casella chiamata col suo nome", r)
ver("il nome, e «Salva»" in N.come_si_esporta("esporta l'elenco dei clienti") and "in Desktop, e «Salva»" in N.come_si_esporta("esporta l'elenco dei clienti sul desktop"), "senza nome: si dice che cosa manca",
    N.come_si_esporta("esporta l'elenco dei clienti sul desktop"))
ver(N.non_esportato(stato, {"testo": "Elenco fatture dicembre 2026"}, FATTURE).startswith("NON SCRITTO"), "nemmeno se ci riprova")
ver(not N.non_esportato(stato, {"testo": "Numero;Cliente\n118;Rossetti\n119;Marini"}, FATTURE), "se il programma non esporta, le righe vere si ricopiano")
ver(N.non_esportato(dict(visto), {"testo": "Numero;Cliente\n118;Rossetti\n119;Marini"}, FATTURE).startswith("NON SCRITTO"), "ma prima si prova dal programma")
ver(N.non_esportato({}, {"testo": "x"}, FATTURE).startswith("NON SCRITTO"), "anche senza averlo ancora guardato: ha detto lui «dal gestionale»")
r = N.non_esportato({"elenchi_pc": {("browser", "PC1", "1"): {}}}, {"testo": "x"}, "Esporta i movimenti del conto e salvali nei Documenti")
ver("Il file lo fa il sito" in r, "da un sito: il pulsante e' nella pagina", r)
for t in ("Esporta questa conversazione in un file sul desktop", "Esporta in un file di testo i conti che abbiamo fatto", "Scrivi la lista della spesa e salvala sul desktop", SPESA, None,
          "esporta in un file sul desktop, con dentro il nome e il telefono del cliente", "Export this table to a csv file on my desktop"):
    ver(not N.non_esportato({}, {"testo": "ciao"}, t), f"questo lo scrive Jack: {str(t)[:60]}", N.non_esportato({}, {"testo": "ciao"}, t))
for t, v in (("Export the invoice list from the program and save it to my desktop as \"december\"", True), ("Exporta la lista de clientes desde el programa al escritorio", True), ("Exportiere die Rechnungen aus dem Programm", True),
             ("Exporte la liste depuis le logiciel", False), ("Il file esportato dov'è?", False)):
    ver(bool(N.non_esportato(dict(visto), {"testo": "x"}, t)) == v or not v, f"esportare in altre lingue: {t[:50]}")

# ------------------------------------------------------------------ azioni sui file che nessuno ha chiesto
ver(N.sui_file("sposta", {"cartella": "Desktop", "file": ["Foto vacanze"], "in": "Desktop/Sardegna"}, FOTO).startswith("NON FATTO"), "rinomina le foto: la cartella non si sposta")
ver(not N.sui_file("rinomina", {}, FOTO), "e rinominarle si puo'")
for t in ("Rinomina le foto e mettile in una cartella Sardegna", "sposta le fatture nei Documenti", "Rename the photos and move them to a new folder", "metti in ordine il desktop",
          "przenieś zdjęcia i zmień nazwy", "Esporta l'elenco e rinominalo elenco clienti"):
    ver(not N.sui_file("sposta", {}, t), f"si puo' spostare: {t}", N.sui_file("sposta", {}, t))
r = N.sui_file("crea_cartella", {"in": "Desktop/spesa"}, SPESA)
ver(r.startswith("NON FATTO") and "«Desktop/nome.txt»" in r, "salvala sul desktop: niente cartella nuova", r)
for t in ("salva le fatture sul desktop in una cartella Fatture", "crea una cartella Lavoro sul desktop", "metti in ordine per mese le fatture sul desktop", "save the photos to the desktop in a new folder",
          "Riordina i Download", "fammi un sito per la pizzeria", "organizza le foto e salvale sul desktop"):
    ver(not N.sui_file("crea_cartella", {"in": "Desktop/x"}, t), f"la cartella si puo' fare: {t}", N.sui_file("crea_cartella", {"in": "Desktop/x"}, t))
for a, t, v in (({"file": "Desktop/spesa/spesa.txt"}, SPESA, "Desktop/spesa.txt"), ({"file": ["spesa.txt"], "cartella": "Documenti"}, SPESA, "Desktop/spesa.txt"), ({"file": ["Desktop/spesa.txt"]}, SPESA, ""),
                ({"file": ["spesa.txt"]}, SPESA, ""), ({"file": ["spesa.txt"], "cartella": "Scrivania"}, SPESA, ""), ({"file": [r"C:\Users\Mario\Desktop\spesa.txt"]}, SPESA, ""),
                ({"file": ["Documenti/note.txt"]}, "scrivimi due righe di appunti", ""), ({"file": ["Desktop/Liste/spesa.txt"]}, "salva la spesa sul desktop nella cartella Liste", ""),
                ({"file": ["Desktop/a.txt"]}, "salva la lista sul desktop e la ricetta nei documenti", ""), ({"file": ["Download/list.txt"]}, "write the list and save it to my documents", "Documenti/list.txt")):
    r = N.al_suo_posto(a, t)
    ver(r == v, f"dove va il file: {a} — {t[:50]}", r)

# ------------------------------------------------------------------ le impostazioni di cui non ha parlato
for cosa, t in (("tema", GATTO), ("sfondo", GATTO), ("volume", FOTO), ("luminosita", "Dimmi quanto deve pagare Rossi"), ("blocca", SPESA), ("spegni_schermo", "Apri il gestionale e dimmi la fattura 118"),
                ("tema", "Open the calculator and tell me what 12 times 8 is"), ("schermo_si_spegne", "Compila il modulo della pizzeria con i miei dati")):
    ver(N.impostazione(cosa, t).startswith("NON FATTO"), f"{cosa}: nessuno l'ha chiesto — {t[:50]}")
for cosa, t in (("tema", "Metti Windows in modalità scura"), ("tema", "tema scuro"), ("sfondo", "metti la foto del mare come sfondo del desktop"), ("volume", "non si sente niente"), ("volume", "alza un po'"),
                ("muto", "zittisci il computer, sono in riunione"), ("luminosita", "non vedo niente, è tutto buio"), ("schermo_si_spegne", "fai che lo schermo non si spenga mai"),
                ("pc_si_sospende", "non far andare in sospensione il computer"), ("blocca", "blocca il pc, esco un attimo"), ("spegni_schermo", "spegni il monitor"), ("tema", "switch to dark mode please"),
                ("volume", "turn it down a bit"), ("sfondo", "cambia el fondo de pantalla"), ("tema", "stell den dunklen Modus ein"), ("tema", "ustaw ciemny motyw"), ("volume", "ses çok yüksek"),
                ("luminosita", "la batteria dura poco, fai qualcosa"), ("schermo_si_spegne", "preparami il computer per la presentazione"), ("tema", "Sì\nVuoi che metta il tema scuro?"), ("tema", None)):
    ver(not N.impostazione(cosa, t), f"{cosa}: si puo' — {t}", N.impostazione(cosa, t))

# ---- dopo una risposta di una parola contano le sue parole e la domanda di Jack, non quello che aveva scritto lui (31/12/2026, con un'AI vera)
from app import estranei  # noqa: E402

FILM = "Ecco i film in programma:\n\n- Avengers: Doomsday\n- Cambiare l'acqua ai fiori\n- La notte delle fragole\n\nOgni cinema ha i suoi orari: in quale città vuoi andare?"
IERI = [("user", "guidami a vedere che film danno stasera su verdolinicinema.it"), ("assistant", FILM)]
OCCHI = "mi fanno male gli occhi"


def cambia_o_no(detto, prima, cosa, legge=False):
    s = {"user_message": detto, "chiesto": detto, "detti_prima": prima, "messages": []}
    return estranei.mai_chiesto(s, lambda sue: N.impostazione(cosa, sue, legge), solo_sue=True)


for cosa, legge in (("tema", False), ("tema", True), ("sfondo", False), ("avvio", False), ("file_nascosti", False)):
    ver(cambia_o_no("Milano", IERI, cosa, legge).startswith("NON SERVE" if legge else "NON FATTO"), f"«Milano», dopo un elenco di film: del {cosa} non ha parlato{' (e non si legge)' if legge else ''}", cambia_o_no("Milano", IERI, cosa, legge))
for detto, prima, cosa in (("sì", [("user", OCCHI), ("assistant", "Vuoi che metta il tema scuro?")], "tema"), ("mettilo", [("user", OCCHI), ("assistant", "Posso mettere il tema scuro. Se vuoi lo metto subito.")], "tema"),
                           ("scuro", [("user", "cambia l'aspetto del computer"), ("assistant", "Lo vuoi chiaro o scuro?")], "tema"), ("50", [("user", "non sento niente"), ("assistant", "A quanto lo metto?")], "volume"),
                           ("a metà", [("user", "si sente troppo piano"), ("assistant", "A quanto alzo il volume, da 0 a 100?")], "volume"), ("quella del mare", [("user", "cambia lo sfondo"), ("assistant", "Quale foto uso?")], "sfondo"),
                           ("dieci minuti", [("user", "lo schermo si spegne troppo presto"), ("assistant", "Dopo quanto tempo vuoi che si spenga?")], "schermo_si_spegne"),
                           ("la prima", [("user", OCCHI), ("assistant", "Due strade:\n1. metto il tema scuro\n2. abbasso la luminosità\nQuale preferisci?")], "tema"),
                           ("2", [("user", OCCHI), ("assistant", "Due strade:\n1. abbasso la luminosità\n2. metto il tema scuro\nQuale preferisci?")], "tema"), ("metti il tema scuro", IERI, "tema")):
    ver(not cambia_o_no(detto, prima, cosa), f"«{detto}», dopo «{prima[-1][1][-40:]}»: il {cosa} si cambia", cambia_o_no(detto, prima, cosa))

# ------------------------------------------------------------------ il programma che non c'e'
NON_C_E = "Errore: Non riesco ad aprire «Photoshop»: su questo PC non c'e' un programma, un file o una finestra aperta che si chiama cosi'."
s = {}
N.manca(s, "Photoshop", NON_C_E, GATTO)
ver(s.get("programma_che_manca") == "Photoshop", "si ricorda che manca", s)
for nome, a in (("pc_elementi", {}), ("pc_file_leggi", {"azione": "elenca", "cartella": "Download"}), ("pc_apri", {"cosa": "Adobe Photoshop 2024"}), ("pc_apri", {"cosa": "https://photoshop.adobe.com"}),
                ("pc_leggi_schermo", {})):
    ver(not N.fermo(s, nome, a, GATTO), f"si puo' ancora: {nome} {a}")
r = N.fermo(s, "pc_apri", {"cosa": "Paint"}, GATTO)
ver(r.startswith("NON FATTO") and "«Photoshop»" in r and not s.get("rispondi_ora"), "un altro programma no, e gli si dice di rispondere", r)
ver(N.fermo(s, "pc_impostazioni", {"cosa": "tema"}, GATTO).startswith("NON FATTO") and s.get("rispondi_ora"), "alla seconda si chiude con la risposta", s)
nota = N.per_chiudere(s)
ver("«Photoshop»" in nota and "due frasi" in nota and "non dell'utente" in nota, "finiti i passi, la nota chiede due frasi e non il racconto dei tentativi", nota)
ver(N.per_chiudere({}) == "" and N.per_chiudere({"programma_che_manca": ""}) == "", "se non manca nessun programma vale la nota di sempre")
s = {"programma_che_manca": "Photoshop"}
N.aperto(s, "pc_apri", {"cosa": "photoshop.adobe.com"}, "Aperto https://photoshop.adobe.com.")
ver("programma_che_manca" not in s and not N.fermo(s, "pc_clicca", {"x": 1, "y": 2}, GATTO), "trovato sul web: si lavora")
s = {"programma_che_manca": "Photoshop"}
N.aperto(s, "pc_apri", {"cosa": "Photoshop"}, NON_C_E)
ver(s.get("programma_che_manca"), "se non si e' aperto, manca ancora")
DUE = "Apri Photoshop e schiarisci la foto, poi guarda nel gestionale quanto è la fattura 118"
s = {"programma_che_manca": "Photoshop"}
ver(not N.fermo(s, "pc_apri", {"cosa": "gestionale"}, DUE) and "programma_che_manca" not in s, "la seconda cosa che ha chiesto si fa lo stesso", s)
for cosa, t in (("Gestionale", "Apri il gestionale e cerca Rossi"), ("Photoshop", "Apri Photoshop o un programma simile e schiarisci la foto"), ("Photoshop", "schiarisci la foto con Photoshop o quello che trovi"),
                ("GIMP", GATTO), ("Photoshop", "schiarisci la foto del gatto")):
    s = {}
    N.manca(s, cosa, NON_C_E, t)
    ver("programma_che_manca" not in s, f"non ferma: «{cosa}» — {t}", s)
s = {}
N.manca(s, "Photoshop", "Errore: Ci sono più app con «Photoshop»: Photoshop 2023, Photoshop 2024.", GATTO)
ver("programma_che_manca" not in s, "due versioni: si sceglie, non manca")

# ---- «Mi prepari la fattura? In Word»: Word li' non c'e', e il documento si fa lo stesso (2/1/2027: «Word sul tuo computer non c'è, vuoi che la faccia col Blocco note?»)
SENZA_WORD = NON_C_E.replace("Photoshop", "Microsoft Word")
for cosa, t, che in (("Microsoft Word", "Mi prepari la fattura di dicembre? In Word, uguale a quelle di prima", "crea_file (formato «word»)"), ("Excel", "mi fai una tabella in Excel con le spese", "crea_file (formato «excel»)"), ("PowerPoint", "fammi una presentazione PowerPoint sui vulcani", "crea_presentazione")):
    r = N.non_serve(cosa, SENZA_WORD, t)
    s = {}
    N.manca(s, cosa, r or SENZA_WORD, t)
    ver(che in r and "non dirgli che il programma manca" in r and not s, f"si fa senza: {t}", (r, s))
for cosa, t in (("Microsoft Word", "Apri Word e scrivi una lettera"), ("Word", "usa Word per scrivere la lettera"), ("Photoshop", GATTO), ("Blocco note", "scrivi la lettera in Word")):
    ver(N.non_serve(cosa, SENZA_WORD, t) == "", f"qui vuole il programma: {t}", N.non_serve(cosa, SENZA_WORD, t))
ver(N.non_serve("Word", "Aperto Microsoft Word.", "mi prepari la fattura in Word?") == "", "se c'è, è aperto")

# --- la lista scritta nel Blocco note si salva dal Blocco note
from app import fine_lavoro as FL  # noqa: E402
SPESA = "Apri il blocco note, scrivi la lista della spesa: latte, pane, uova e caffè, una cosa per riga, e salvala sul desktop col nome spesa."
LISTA = "latte\npane\nuova\ncaffè"
FILE = {"azione": "scrivi", "file": ["Desktop/spesa.txt"], "testo": LISTA}


def scritta(*gesti):
    s = {}
    for g in (("pc_scrivi_testo", {"testo": LISTA}, "Scritto (21 caratteri)."), *gesti):
        FL.gesto(s, *g)
    return s


s = scritta()
no = N.dal_programma(s, "scrivi", FILE, "")
ver("ctrl+s" in no and "non salvato" in no and N.dal_programma(s, "scrivi", FILE, "") == "", "la lista e' gia' nel Blocco note: si salva da li', e se insiste la seconda volta passa", no)
no = N.dal_programma(scritta(), "crea_cartella", {"azione": "crea_cartella"}, N.sui_file("crea_cartella", {"azione": "crea_cartella"}, SPESA))
ver("cartella nuova non serve" in no and "ctrl+s" in no, "al posto della cartella: lo stesso consiglio", no)
for s, a, che in ((scritta(("pc_premi_tasti", {"tasti": "ctrl+s"}, "Premuto.")), FILE, "l'ha gia' salvata coi tasti"), (scritta(("pc_clicca_elemento", {"nome": "File > Salva"}, "Cliccato.")), FILE, "l'ha gia' salvata dal menu"),
                  (scritta(), {**FILE, "testo": "Rossetti Srl, fattura 118"}, "e' un altro testo"), ({}, FILE, "non aveva scritto niente in un programma")):
    ver(N.dal_programma(s, "scrivi", a, "") == "", f"qui no: {che}", N.dal_programma(s, "scrivi", a, ""))
ver(N.dal_programma(scritta(), "crea_cartella", {"azione": "crea_cartella"}, "") == "", "una cartella chiesta si crea")
s = {}
FL.gesto(s, "pc_scrivi_testo", {"testo": LISTA}, "Errore: non c'e' un campo.")
ver(not s.get("scritto_li"), "se non e' riuscito a scriverla non c'e' niente da salvare")

# ---- le diapositive che nessuno ha chiesto (25/12/2026)
for f_, no_ in (("Prepara la lettera per chiamare Verdolini al colloquio di martedì 12", "word"), ("Fammi un foglio Excel coi telefoni", "excel"), ("mettimi tutto in un PDF", "pdf"), ("Write a letter to my landlord", "word")):
    ver(f"«{no_}»" in N.presentazione(f_), f"«{f_[:50]}»: non sono diapositive", N.presentazione(f_))
for f_ in ("Fammi una presentazione sulla lettera di Dante", "prepara le slide per la riunione", "Aiutami con la gita", "fammi vedere il documento in PowerPoint", "", None):
    ver(N.presentazione(f_) == "", f"«{str(f_)[:50]}»: si puo'", N.presentazione(f_))

# lo zip e la cartella che nessuno ha chiesto, e quelli che invece servono (25/12/2026)
for azione, a, detto, no in (("comprimi", {"file": ["a.xlsx"]}, "Leggi il contratto e dimmi quando scade", True), ("comprimi", {"file": ["a.xlsx"]}, "Riporta i telefoni nell'elenco", True), ("comprimi", {"file": ["*"]}, "Mandami le foto della gita", False),
                             ("comprimi", {"file": ["*"]}, "Fammi un backup dei Documenti", False), ("comprimi", {"file": ["*"]}, "Fai uno zip dei moduli", False), ("comprimi", {"file": ["*"]}, "Questi video pesano troppo, falli stare in 25 MB", False),
                             ("crea_cartella", {"cartella": "Desktop/Pippo"}, "Nella cartella Lavoro correggi il verbale", True), ("crea_cartella", {"cartella": "Desktop/Viaggio"}, "Metti le foto nella cartella Viaggio", False),
                             ("crea_cartella", {"cartella": "Desktop/Archivio"}, "Nella cartella Lavoro crea una cartella per i file chiusi", False), ("crea_cartella", {"cartella": "Desktop/2025"}, "Dividi le bollette per anno nella cartella Casa", False),
                             ("crea_cartella", {"cartella": "Desktop/Old"}, "Put the old files of the Work folder in a separate folder", False)):
    ver(bool(N.sui_file(azione, a, detto)) is no, f"«{detto}»: {azione} {'no' if no else 'si'}", N.sui_file(azione, a, detto))

# ---- il promemoria al posto dell'elenco (26/12/2026)
SOCI = "Aggiungi quelle persone al foglio soci.xlsx. Se in un modulo manca il telefono non aggiungerla: segnala in un elenco a parte, chiamalo da richiamare."
no = N.promemoria(True, SOCI)
ver(no.startswith("NON FATTO") and '"da richiamare.txt"' in no, "l'elenco l'ha chiesto in un file", no)
for detto in ("Metti i nomi che mancano in una lista", "Write the missing ones in a separate list"):
    ver(N.promemoria(True, detto).startswith("NON FATTO"), f"nessuno ha chiesto un promemoria: {detto}")
for sul_pc, detto in ((True, "Ricordami di richiamare chi manca nell'elenco"), (True, "Segna nella lista che domani devo chiamare Verdolini"), (True, "Leggi il file e avvisami quando scade"), (True, "Segna il dentista alle 9"),
                      (False, SOCI), (True, "Apri Spotify"), (True, ""), (True, None), (True, "Put the file away and remind me to print it")):
    ver(N.promemoria(sul_pc, detto) == "", f"si crea: {sul_pc}, {detto}", N.promemoria(sul_pc, detto))

for dove, detto, no in (("Documenti/Archivio", "Metti le fatture nei Documenti", True), ("Documenti/Archivio", "Metti in ordine i Documenti", False), ("Documenti/Archivio", "Sposta le fatture in archivio", False),
                        ("Desktop/Varie", "Metti le foto in Foto, il resto decidi tu", False), ("Documenti/Fatture", "Sposta le bollette nei Documenti", False)):
    ver(bool(N._cartella_mai_detta({"azione": "crea_cartella", "in": dove}, detto)) is no, f"cartella «{dove}» per «{detto}»: {'mai detta' if no else 'si fa'}")
for cosa, t in (("Word", "Su questo PC c'è Word?"), ("Word", "Mi riapri Word?"), ("Word", "Perché Word non si apre?"), ("Excel", "Ho Excel su questo computer?"), ("Word", "Word mi funziona su questo PC?")):
    ver(N.non_serve(cosa, f"ERRORE: Non riesco ad aprire «{cosa}»: su questo PC non c'e' un programma che si chiama cosi'.", t) == "", f"parla del programma: {t}")
ver(N.non_serve("Excel", "ERRORE: Non riesco ad aprire «Excel»: su questo PC non c'e' un programma che si chiama cosi'.", "Ho l'elenco dei soci in Excel: mi aggiungi Ugo Verdolini?") != "", "ha un foglio: il programma non serve")

# ---- il secondo che ha riletto, 2/1/2027: chi vuole il programma non si sente dire che non serve
for cosa_, t_, si in (("Word", "Mi serve Word, me lo metti sul computer?", False), ("Word", "come mai non trovo più Word?", False), ("Word", "mi fai partire Word?", False), ("Excel", "Excel è sparito, dov'è finito?", False), ("Word", "fammi vedere come si mette una tabella su Word", False),
                      ("Excel", "Aprimi un foglio nuovo di Excel", False), ("Word", "mettimi Word in italiano", False), ("Excel", "Excel mi dà errore quando lo apro", False), ("Word", "Scrivimi la lettera per l'amministratore in Word, mettila sul desktop", True), ("Excel", "Le spese di dicembre in un Excel, per categoria", True),
                      ("PowerPoint", "Fammi una presentazione PowerPoint sui vulcani", True), ("Word", "correggi il contratto, è un Word nei Documenti", True)):
    ver(bool(N.non_serve(cosa_, f"ERRORE: Non riesco ad aprire «{cosa_}»: su questo PC non c'e' un programma che si chiama cosi'.", t_)) == si, f"{'il documento' if si else 'il programma'}: {t_}", N.non_serve(cosa_, f"ERRORE: Non riesco ad aprire «{cosa_}»: su questo PC non c'e' un programma che si chiama cosi'.", t_))

# ---- il regolamento in PDF, letto per fare le diapositive, e poi trasformato in una foto sul Desktop: non l'aveva chiesto nessuno (2/1/2027)
ROCCA = ("Lunedì presento la tesina di storia e mi servono le diapositive, da far vedere con PowerPoint. La tesina è la rocca di Fontanella, un Word nei Documenti, e la prof ha messo le sue regole in regole diapositive, un PDF nei Download. "
         "Le foto sono in Immagini, nella cartella foto rocca: mettine almeno tre, dove c'entrano.")
in_foto = {"azione": "converti", "file": ["Download/regole diapositive.pdf"], "formato": "jpg", "in": "Desktop"}
st = {}
no = N.conversione(st, "converti", in_foto, ROCCA)
ver(no.startswith("NON FATTO") and "regole diapositive.pdf" in no and "ripeti la chiamata" in no, "il PDF delle regole non diventa una foto", no)
ver(N.conversione(st, "converti", in_foto, ROCCA) == "", "ripetuta passa: serviva davvero")
for frase, a_ in (("Trasforma locandina.pdf in immagini", {}), ("Mi fai una foto per ogni pagina di locandina.pdf?", {}), ("Mandami la locandina su WhatsApp, è un PDF nei Download", {}), ("Il PDF della locandina sul telefono non si apre, sistemalo", {}), ("Mettimi la locandina come immagine nel Word della festa", {}),
                  ("La locandina la voglio in jpg sul desktop", {}), ("Devo caricarla sul sito della scuola e il PDF non lo accetta", {}), ("Mettimi lettera.docx in PDF", {"formato": "pdf", "file": ["lettera.docx"]}), ("Preparami l'attestato da stampare", {"formato": "pdf", "file": ["attestato.docx"]}),
                  ("Le foto della rocca mettile nel Word", {"file": ["Immagini/torre.heic"]}), ("Fammi un post per Instagram con la locandina", {}), ("Turn the flyer pdf into pictures please", {})):
    ver(N.conversione({}, "converti", {**in_foto, "file": ["Download/locandina.pdf"], **a_}, frase) == "", f"si converte: {frase}", N.conversione({}, "converti", {**in_foto, **a_}, frase))
ver(N.conversione({}, "copia", in_foto, ROCCA) == "", "solo quando converte")

# ---- «le diapositive, da far vedere con PowerPoint»: PowerPoint lo usa lui lunedi', il file lo fa Jack (AI vera, 2/1/2027: «PowerPoint non c'è, quindi non posso prepararle»)
TESINA = "Lunedì presento la ricerca di scienze e mi servono le diapositive, da far vedere con PowerPoint. La ricerca è vulcani, un Word nei Documenti. Me le prepari tu? Mettile sul desktop."
for cosa_, t_, si in (("PowerPoint", TESINA, True), ("Word", "Mi prepari una lettera in Word per l'amministratore, che poi la modifico con Word?", True), ("Excel", "Fammi un foglio Excel con le spese, che si apra con Excel anche dal telefono", True),
                      ("PowerPoint", "Fammi le diapositive sui vulcani, poi aprile con PowerPoint", False), ("PowerPoint", "Fammi le diapositive sui vulcani usando PowerPoint", False), ("Word", "Ho il contratto nei Documenti, lo voglio modificare con Word", False), ("PowerPoint", "Apri la presentazione per farla vedere con PowerPoint", False)):
    no = N.non_serve(cosa_, f"Errore: Non riesco ad aprire «{cosa_}»: su questo PC non c'e' un programma, un file o una finestra aperta che si chiama cosi'.", t_)
    ver(bool(no) is si and ("crea_presentazione" in no) is (si and cosa_ == "PowerPoint"), f"{'il file lo fa Jack' if si else 'vuole il programma'}: {t_[:70]}", no)

print("TUTTO OK" if tutto else "QUALCOSA NON VA")
sys.exit(0 if tutto else 1)
