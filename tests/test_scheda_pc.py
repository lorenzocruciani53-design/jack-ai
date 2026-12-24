"""La scheda unica in alto a destra mentre Jack usa il computer (app/cornice_scheda.py, 24/12/2026: «si può migliorare?», «sì, rifalla»):
che cosa racconta, che i due modi di disegnarla diano la stessa immagine, che ogni scritta ci stia in ogni lingua, e che Jack segni i suoi
clic e i suoi Esc (se no la cornice li scambia per i tuoi e si ferma da solo). Le finestre vere si provano sui PC finti."""
import os
import pathlib
import sys
import tempfile
import types

RADICE = pathlib.Path(__file__).resolve().parents[1]
_ENV = RADICE / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", SECRET_KEY="t", JACK_PERSONALE="",
                  JACK_PC_DATI=tempfile.mkdtemp(prefix="jack-scheda-"))
os.environ.pop("JACK_SENZA_CORNICE", None)
sys.path[:0] = [str(RADICE), str(RADICE / "scripts")]

import traduci_lingue  # noqa: E402
from app import config, cornice, cornice_domanda as cd, cornice_scheda as cs, lingue, mac, pc_schermo  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
cornice.accendi = lambda: None   # mai una cornice vera da qui
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


def dice(frase, *valori):
    assert frase in cornice.FRASI, f"«{frase}» non e' tra le frasi che si traducono"
    for v in valori:
        frase = frase.replace("{}", str(v), 1)
    return frase


def racconta(passi, ora=100.0, durata=60.0, **altro):
    return cs.racconta(passi, ora, durata, dice, **altro)


# ---------------------------------------------------------------- che cosa dice
FATTO, ADESSO = [90.0, "Apro WhatsApp", 1, ""], [99.0, "Scrivo il messaggio", 0, ""]
c = racconta([FATTO, ADESSO], davanti="WhatsApp")
chk("al lavoro: cosa fa e in quale programma", (c["titolo"], c["sotto"], c["segno"], c["pulsante"]) == ("Scrivo il messaggio", "WhatsApp", "lavora", "ferma"), c)
chk("i passaggi: quelli fatti e quello di adesso, senza inventare quanti ne mancano", c["fatti"] == [1, 0] and c["meta"] is None and c["passi"] == [("Apro WhatsApp", 1)], c)
chk("«Apro Paint» e sotto non di nuovo «Paint»", racconta([[99.0, "Apro Paint", 0, ""]], davanti="Paint")["sotto"] == "Jack sta usando il tuo PC")
chk("su un sito: dice quale", racconta([[99.0, "Leggo la pagina", 0, "esempio.it"]], davanti="Firefox")["sotto"] == "esempio.it")
chk("finito da un po': sta pensando", racconta([FATTO], davanti="WhatsApp")["titolo"] == "Sto pensando")
chk("i primi secondi dice come si ferma", racconta([ADESSO], durata=2.0)["sotto"] == "Per fermare Jack premi Esc")
chk("passando sul pulsante dice che cosa fa", racconta([ADESSO], su_ferma=True)["sotto"] == "Ferma Jack · anche con Esc")
c = racconta([[60.0, "Disegno in Paint", 0, ""], [98.0, "Dipingo i particolari: 40%", 3, ""]])
chk("un disegno: a che punto e' lo sa davvero", c["meta"] == 0.4 and c["titolo"] == "Disegno in Paint" and c["sotto"] == "Dipingo i particolari", c)
c = racconta([ADESSO], pausa=2.2)
chk("il mouse ce l'hai tu: lo dice, e quando riparte", (c["titolo"], c["sotto"], c["segno"]) == ("Il mouse è tuo", "Riparto tra 3 s", "tuo"), c)
c = racconta([], remoto=True)
chk("chi guarda dal telefono: solo lo schermo in diretta", c["titolo"] == "Schermo in diretta" and not c["vivo"], c)
c = racconta([ADESSO], remoto=True)
chk("Jack lavora e intanto dal telefono si vede: chi e' davanti lo sa", (c["titolo"], c["sotto"]) == ("Scrivo il messaggio", "Si vede sul tuo telefono"), c)
chk("una chat lo sta usando e adesso pensa: la scheda parla di Jack, non di chi guarda", (c := racconta([FATTO], remoto=True, lavora=True))["titolo"] == "Sto pensando" and c["sotto"] == "Si vede sul tuo telefono" and c["vivo"], c)
c = racconta([FATTO, ADESSO], durata=42.0, uscita="fatto")
chk("alla fine: fatto, quanti passaggi e quanto ci ha messo", (c["titolo"], c["sotto"], c["segno"], c["pulsante"]) == ("Fatto", "2 passaggi in 0:42", "finita", "fatto") and c["fatti"] == [1, 1], c)
c = racconta([FATTO, ADESSO], uscita="fermato")
chk("fermato: non tocca piu' niente, e l'ultimo passaggio non risulta fatto", (c["titolo"], c["sotto"], c["pulsante"]) == ("Fermato", "Non tocco più niente", "") and c["fatti"] == [1, 2], c)
chk("quando chiede bussa", racconta([ADESSO], chiede=True)["segno"] == "serve")

# ---------------------------------------------------------------- il disegno
d = cornice.Disegni(1920, 1080, 1.25)
FIREFOX = {"id": "abcd1234", "titolo": "Aggiorno Firefox sul Portatile?", "testo": "winget upgrade --id Mozilla.Firefox", "mono": True,
           "pulsanti": [{"v": "si", "t": "Aggiorna", "stile": "primario"}, {"v": "no", "t": "No"}]}


def come_windows(quadro):
    """L'immagine e la sagoma nei punti che vuole Windows: blu, verde, rosso (gia' moltiplicati) e trasparenza."""
    im, sagoma = quadro
    im = im.convert("RGBA")
    im.putalpha(sagoma)
    return d.pronta(im).tobytes()


diversi = []
for nome, cosa, carta in (("al lavoro", racconta([FATTO, ADESSO], davanti="WhatsApp"), None), ("ferma", racconta([ADESSO], su_ferma=True), None),
                          ("un disegno", racconta([[60.0, "Disegno in Paint", 0, ""], [98.0, "Dipingo i particolari: 40%", 3, ""]]), None),
                          ("coi passaggi aperti", racconta([FATTO, ADESSO], elenco=True), None), ("fatto", racconta([FATTO], uscita="fatto"), None),
                          ("una domanda", racconta([ADESSO], chiede=True), FIREFOX)):
    a, b = cs.Scheda(d), cs.Scheda(d)
    ca, cb = (cd.Carta(d, cd.pulita(carta), 900) if carta else None for _ in range(2))
    for n in range(40):
        t = n * 0.05
        if come_windows(a.quadro(t, cosa, ca)) != b.dati(t, cosa, cb):
            diversi.append(f"{nome} a {t:.2f}")
            break
chk("quello che si mostra e' proprio quello che si disegna, mentre si muove e da fermo", not diversi, diversi)

def di_chi(carta, t):
    """Di chi sono le scritte che si vedono in quel momento: della scheda, della domanda, o di tutte e due una sull'altra."""
    s, cosa, viste = cs.Scheda(d), racconta([ADESSO], davanti="WhatsApp"), set()

    def scrivi(im, testo, x, y, misura, quale, tinta, vede=1.0, **_):
        if vede > 0.02:
            viste.add("scheda" if testo in (cosa["titolo"], cosa["sotto"], cosa["tempo"]) else "domanda")
        return 0
    s.scrivi = scrivi
    s.titolo.dice((cosa["titolo"],), t - 9)
    s._fermo(t, cosa, carta)
    return viste


si_apre, si_chiude = cd.Carta(d, cd.pulita(FIREFOX), 900), cd.Carta(d, cd.pulita(FIREFOX), 900)
si_chiude.chiude = 5.0
momenti = [di_chi(si_apre, n / 100) for n in range(60)] + [di_chi(si_chiude, 5 + n / 100) for n in range(34)]
chk("mentre la domanda si apre e si richiude, mai due scritte una sull'altra", {"scheda"} in momenti and {"domanda"} in momenti and all(len(m) < 2 for m in momenti),
    [n for n, m in enumerate(momenti) if len(m) > 1])

# ---------------------------------------------------------------- le scritte ci stanno, in ogni lingua che il PC disegna
d = cornice.Disegni(1920, 1080, 1.0)
p, tagliate, lingue_viste = d.penna, [], 0
SOTTO = cs.LARGA - cs._SCRITTE - 16
TITOLO = cs.FERMA[0] - cs.FERMA[2] - 10 - cs._SCRITTE
TEMPO = 8 + p.scritta("12:34", 11.2, "testo", cs.TENUE, True).width
for lin in ["it", *(x for x in traduci_lingue.LINGUE if x != "it")]:
    if lingue.sullo_schermo(lin) != lin:
        continue
    lingue_viste += 1
    q = {} if lin == "it" else lingue.per_la_cornice(lin, cornice.FRASI)

    def di(frase, *valori):
        testo = q.get(frase, dice(frase))
        for v in valori:
            testo = testo.replace("{}", str(v), 1)
        return testo

    ci_sta = {SOTTO: [di(f) for f in ("Per fermare Jack premi Esc", "Ferma Jack · anche con Esc", "Non tocco più niente", "Si vede sul tuo telefono", "Lo schermo non si vede più",
                                      "Jack sta usando il tuo PC")] + [di("{} passaggi in {}", 48, "12:34"), di("Riparto tra {} s", 3)]
              + [f"{di('Dipingo i particolari')}, {m}" for m in (di("manca circa {} minuti", 12), di("manca circa un minuto"), di("manca meno di un minuto"))]}
    tagliate += [f"{lin}: {t}" for largo, testi in ci_sta.items() for t in testi if p.lungo(t, 11.6, "testo") > largo]
    tagliate += [f"{lin}: {di(f)}" for f, largo in (("Il mouse è tuo", TITOLO - TEMPO), ("Schermo in diretta", TITOLO - TEMPO), ("Diretta finita", TITOLO), ("Fermato", TITOLO), ("Fatto", TITOLO))
                 if p.lungo(di(f), 13.6, "titolo") > largo]
    # Le frasi di quello che sta facendo hanno due righe.
    tagliate += [f"{lin}: {t}" for t in (di(f, *["WhatsApp"] * f.count("{}")) for f in cornice.FRASI) if p.due_righe(t, 13.6, "titolo", TITOLO - TEMPO, TITOLO + 4)[-1].endswith("…")
                 and not t.endswith("…")]
chk(f"nessuna scritta tagliata coi puntini ({lingue_viste} lingue)", lingue_viste > 25 and not tagliate, tagliate[:12])

# In francese prima di «?» c'e' uno spazio: il punto di domanda non deve finire da solo sotto la frase.
titoli = [traduci_lingue._leggi("fr")["Aggiorno {} su {}?"].replace("{0}", "Firefox").replace("{1}", pc) for pc in ("Portatile", "Portatile di casa", "PC", "Ufficio", "Portatile nuovo", "Fisso")]
righe = [cd.Carta(d, cd.pulita({**FIREFOX, "titolo": t}), 900).pezzi[0][3] for t in titoli]
chk("in francese «?» resta attaccato alla parola", all(not r.lstrip().startswith(("?", "!", ":")) for x in righe for r in x) and any(len(x) > 1 for x in righe), righe)

# ---------------------------------------------------------------- i clic e gli Esc di Jack
fatti = []
finto = types.ModuleType("pyautogui")
for nome in ("click", "mouseDown", "press", "hotkey", "moveTo"):
    setattr(finto, nome, lambda *a, _n=nome, **k: fatti.append((_n, a, cornice._CLIC.exists(), cornice._ESC.exists())))
sys.modules["pyautogui"] = finto
mac.altrove = lambda: False
cornice.WINDOWS = True


def prova(che, *a, **k):
    for f in (cornice._CLIC, cornice._ESC):
        f.unlink(missing_ok=True)
    getattr(pc_schermo._pg(), che)(*a, **k)
    return fatti[-1][2:], fatti[-1][:2]


chk("un clic di Jack si segna prima di farlo", prova("click", 10, 20, clicks=1) == ((True, False), ("click", (10, 20))) and prova("mouseDown", 1, 2)[0] == (True, False), fatti)
chk("un Esc di Jack anche, da solo o in una scorciatoia", prova("press", "esc")[0] == (False, True) and prova("hotkey", "ctrl", "shift", "esc")[0] == (False, True), fatti)
chk("gli altri tasti no", prova("press", "enter")[0] == (False, False) and prova("hotkey", "ctrl", "c")[0] == (False, False) and prova("moveTo", 5, 5)[0] == (False, False), fatti)
chk("si segna una volta sola, anche se lo si chiede cento volte", [pc_schermo._pg() for _ in range(100)] and len(fatti) == 7 and prova("click", 1, 1) and len(fatti) == 8, len(fatti))

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
