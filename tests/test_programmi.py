"""I programmi che ogni computer ha gia', in qualunque lingua: trovarli, aprirli, aspettarli, chiuderli; il conto nella calcolatrice (24/12/2026)."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
for nome in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN", "ANTHROPIC_API_KEY"):
    os.environ[nome] = ""
os.environ.setdefault("SECRET_KEY", "prova")

from app import dove_app, elementi, gesti_delicati, mano, pc_chiudi, pc_guardia, pc_schermo as ps, posto, programmi, riscontro  # noqa: E402

andati = []


def chk(cosa, ok, extra=""):
    andati.append(bool(ok))
    print(("OK   " if ok else "NO   ") + cosa + ("" if ok else f"  -> {extra}"))


# ------------------------------------------------------------ i nomi
for nome, atteso in (("Calcolatrice", "calcolatrice"), ("la calcolatrice", "calcolatrice"), ("Rechner", "calcolatrice"), ("電卓", "calcolatrice"), ("calc.exe", "calcolatrice"),
                     ("l'app Foto", "foto"), ("Bloc de notas", "blocco note"), ("Gestione attività", "gestione attivita"), ("Диспетчер задач", "gestione attivita"),
                     ("Einstellungen", "impostazioni"), ("gestionale", ""), ("Word", ""), ("", ""), ("relazione.docx", "")):
    chk(f"«{nome}» e' {atteso or 'un programma qualunque'}", programmi.genere(nome) == atteso, programmi.genere(nome))
doppi = {}
for gen, nomi in programmi._NOMI.items():
    for n in nomi.split("|"):
        doppi.setdefault(programmi.piatto(n), set()).add(gen)
chk("nessun nome vale per due programmi diversi", not [n for n, g in doppi.items() if len(g) > 1], [n for n, g in doppi.items() if len(g) > 1])
chk("ogni genere sa come aprirsi su Windows", all(programmi.WINDOWS.get(g) and (programmi.WINDOWS[g][0] or programmi.WINDOWS[g][1]) for g in programmi._NOMI))
chk("nessuno di questi e' un terminale", not [g for g in programmi.WINDOWS if gesti_delicati.apre_terminale(programmi.comando(g))])

# ------------------------------------------------------------ un Windows in un'altra lingua
IDS = {"Rechner": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "Fotos": "Microsoft.Windows.Photos_8wekyb3d8bbwe!App", "Eingabeaufforderung": r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\cmd.exe",
       "Uhr": "Microsoft.WindowsAlarms_8wekyb3d8bbwe!App", "Contabilita Facile": "Contabilita.Facile", "Adobe Acrobat": "AcrobatReader", "Hilfe": "x.chm"}
vero = {"app": dove_app.app_installate, "finestre": dove_app.finestre, "startfile": getattr(os, "startfile", None), "davanti": ps.finestra_davanti, "dopo": elementi.dopo_azione,
        "metti": ps._metti_davanti, "posto": posto._davanti, "start": posto._di_start, "jack": posto._di_jack, "win": ps.WINDOWS, "lento": ps.LENTO, "avvia": dove_app.avvia, "exe": dove_app._exe,
        "mio": mano.mio, "aspetta": mano.aspetta, "altrove": ps.mac.altrove, "percorso": dove_app._percorso, "titolo": posto._titolo}
dove_app.app_installate = lambda forza=False: [{"nome": n, "id": i} for n, i in IDS.items()]
chk("«Calcolatrice» su un Windows tedesco: e' Rechner", dove_app.trova_app("Calcolatrice")["nome"] == "Rechner")
chk("«Foto» su un Windows tedesco: e' Fotos", dove_app.trova_app("Foto")["nome"] == "Fotos")
chk("un nome che c'e' davvero vince sul genere", dove_app.trova_app("Uhr")["id"].startswith("Microsoft.WindowsAlarms_"))
chk("quello che non c'e' non si inventa", dove_app.trova_app("gestionale") is None)
chk("l'elenco dei programmi per Jack", "Contabilita Facile" in dove_app.installati() and "Rechner" in dove_app.installati(), dove_app.installati())
chk("troppo lungo: si taglia e lo dice", dove_app.installati(30).endswith("altri 5") or "e altri" in dove_app.installati(30), dove_app.installati(30))
chk("il prompt dei comandi si riconosce anche col nome tedesco", programmi.terminale(IDS["Eingabeaufforderung"]) and not programmi.terminale(IDS["Rechner"]))


class Schermo:
    """Un Windows finto: quali finestre ci sono, quale e' davanti, e che cosa succede quando si apre un programma."""

    def __init__(self, finestre, davanti=0):
        self.f, self.davanti, self.aperti, self.messe, self.dopo = dict(finestre), davanti, [], [], None

    def startfile(self, cosa):
        self.aperti.append(cosa)
        if cosa not in ("calc", "ms-settings:") and not cosa.startswith("shell:"):
            raise FileNotFoundError(2, "Das System kann die angegebene Datei nicht finden")
        self.partito = time.time()

    def adesso(self):
        if self.dopo and self.aperti and time.time() - self.partito > self.dopo[0]:
            hwnd, titolo, davanti = self.dopo[1:]
            self.dopo = None
            self.f[hwnd] = titolo
            if davanti:
                self.davanti = hwnd
        return self

    def metti(self, hwnd):
        self.messe.append(hwnd)
        self.davanti = hwnd
        return True


def con(s):
    dove_app.finestre = lambda: [{"hwnd": h, "titolo": t, "exe": "prova.exe"} for h, t in s.adesso().f.items() if t]
    os.startfile = s.startfile
    ps.finestra_davanti = lambda: s.adesso().f.get(s.davanti, "")
    posto._davanti = lambda: s.adesso().davanti
    ps._metti_davanti = s.metti
    dove_app.avvia = lambda cosa, argomenti=None: s.startfile(cosa)
    elementi.dopo_azione = lambda pronto=4.0, scritto="": f"\n\nAdesso, finestra «{s.adesso().f.get(s.davanti, '')}»"


try:
    ps.WINDOWS, ps.mac.altrove = True, lambda: False
    posto._di_start = posto._di_jack = lambda h: False
    dove_app._exe = lambda h: "prova.exe"
    mano.mio = mano.aspetta = lambda *a, **k: None
    s = Schermo({1: "Documento - Word"}, 1)
    s.dopo = (0.3, 7, "Rechner", True)
    con(s)
    t = time.time()
    testo = ps.apri({"cosa": "Calcolatrice"})
    chk("«Calcolatrice» si apre col comando di Windows, senza cercare tra le app", s.aperti == ["calc"] and "«Rechner»" in testo, (s.aperti, testo))
    chk("e appena la finestra c'e' si va avanti", time.time() - t < 1.5, time.time() - t)
    s = Schermo({1: "Documento - Word"}, 1)
    s.dopo = (0.3, 7, "Rechner", False)
    con(s)
    testo = ps.apri({"cosa": "calcolatrice"})
    chk("Windows la lascia dietro: la porta davanti Jack", s.messe == [7] and "«Rechner»" in testo, (s.messe, testo))
    s = Schermo({1: "Documento - Word"}, 1)
    s.dopo = (0.2, 8, "Uhr", True)
    con(s)
    testo = ps.apri({"cosa": "orologio"})
    chk("un'app dello Store si apre dalla sua identita'", s.aperti == ["shell:AppsFolder\\Microsoft.WindowsAlarms_8wekyb3d8bbwe!App"] and "«Uhr»" in testo, (s.aperti, testo))
    s = Schermo({1: "Documento - Word", 5: "Gestionale Verdolini - Clienti"}, 1)
    con(s)
    testo = ps.apri({"cosa": "gestionale"})
    chk("il gestionale gia' aperto si mette davanti", s.messe == [5] and "era gia' aperta" in testo and "Gestionale Verdolini" in testo, (s.messe, testo))
    try:
        ps.apri({"cosa": "fotosciop"})
        detto = ""
    except ps.ErroreSchermo as exc:
        detto = str(exc)
    chk("un nome che non c'e': dice finestre aperte e programmi installati", detto.startswith("Non riesco ad aprire «fotosciop»") and "Gestionale Verdolini" in detto and "Contabilita Facile" in detto, detto)
    dove_app.trova_app, vera = (lambda n, esatta=False: {"nome": "Eingabeaufforderung", "id": IDS["Eingabeaufforderung"]}), dove_app.trova_app
    try:
        ps.apri({"cosa": "eingabe"})
        fermato = False
    except pc_guardia.Permesso:
        fermato = True
    finally:
        dove_app.trova_app = vera
    chk("un terminale, con qualunque nome, chiede prima il permesso", fermato and not [x for x in s.aperti if "cmd.exe" in x], s.aperti)
    ps.LENTO = 1.6
    s = Schermo({1: "Rechner"}, 1)
    con(s)
    t = time.time()
    ps.apri({"cosa": "calcolatrice"})
    chk("era gia' aperta e davanti: non si aspetta per niente", 0.9 < time.time() - t < 1.5, time.time() - t)

    # -------------------------------------------------------- chiudere
    chk("«chiudi la calcolatrice» su un Windows tedesco", pc_chiudi._somiglia(pc_chiudi.pulisci("la calcolatrice"), "Rechner") == 2)
    chk("«chiudi il blocco note» su un Windows francese", pc_chiudi._somiglia(pc_chiudi.pulisci("il blocco note"), "appunti.txt – Bloc-notes") == 2)
    chk("un documento che ne parla non e' la calcolatrice", pc_chiudi._somiglia("calcolatrice", "Come usare la calcolatrice - Word") == 1)
    chk("i nomi di prima valgono ancora", [pc_chiudi.pulisci(x) for x in ("Blocco appunti", "esplora risorse", "Paint", "appunti.txt")] == ["blocco note", "esplora file", "paint", "appunti.txt"])

    # -------------------------------------------------------- la calcolatrice e l'«=»
    dove_app._percorso = lambda h: r"C:\Program Files\WindowsApps\Microsoft.WindowsCalculator\CalculatorApp.exe" if h == 7 else r"C:\x\excel.exe"
    posto._titolo = lambda h: {7: "Taschenrechner", 9: "Cartel1 - Excel", 10: "Rechner"}.get(h, "")
    chk("la calcolatrice si riconosce dal programma o dal titolo, Excel no", ps._calcolatrice(7) and ps._calcolatrice(10) and not ps._calcolatrice(9))
finally:
    dove_app.app_installate, dove_app.finestre, ps.finestra_davanti, elementi.dopo_azione = vero["app"], vero["finestre"], vero["davanti"], vero["dopo"]
    ps._metti_davanti, posto._davanti, posto._di_start, posto._di_jack, ps.WINDOWS, ps.LENTO = vero["metti"], vero["posto"], vero["start"], vero["jack"], vero["win"], vero["lento"]
    dove_app.avvia, dove_app._exe, mano.mio, mano.aspetta, ps.mac.altrove = vero["avvia"], vero["exe"], vero["mio"], vero["aspetta"], vero["altrove"]
    dove_app._percorso, posto._titolo = vero["percorso"], vero["titolo"]
    if vero["startfile"]:
        os.startfile = vero["startfile"]

# ------------------------------------------------------------ un numero atteso e' il risultato, non un pezzo del conto
for cercato, testo, c_e in (("9716", "Expression is 9716 × 28=", False), ("9716", "Display is 9,716", True), ("9716", "Il display e' 9.716", True), ("9716", "272,048", False), ("28", "2800", False),
                            ("9716", "347 × 28 = 9716", True), ("28", "347 × 28 = 9716", False), ("2027", "09/01/2027", True), ("42", "Taglia 42/43", True), ("12,50", "€ 112,50", False),
                            ("20:30", "alle 20:30", True), ("Salvato", "File salvato", True), ("70", "100x70 cm", True), ("3", "", False)):
    chk(f"«{cercato}» in «{testo}»: {'si' if c_e else 'no'}", riscontro._presente(riscontro._piano(cercato), testo) == c_e)

print("\nTUTTO OK" if all(andati) else "\nQUALCOSA NON VA")
sys.exit(0 if all(andati) else 1)
