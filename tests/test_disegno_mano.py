"""La mano di Jack in Paint (app/disegno.py), con un Paint finto (paint_finto.py): niente mouse vero. Il piano lo prova test_pittore.py.
- abbozzo, particolari, tratti persi ripassati, qualita' cambiata a meta', mouse preso dall'utente;
- la tavolozza accanto al foglio: mille colori col contagocce, che cosa succede se non prende, e alla fine si toglie (24/12/2026);
- il bordo del foglio: l'ultima riga di pixel sta sotto l'ombra di Paint, e si dipinge anche quella;
- l'utente risponde in chat dallo stesso PC: Paint finisce dietro, Jack aspetta e poi riprende;
- i disegni salvati: nomi puliti, mai sopra un file che c'e' gia'."""
import pathlib, tempfile, time
from types import SimpleNamespace

from PIL import Image, ImageChops, ImageDraw

from paint_finto import (OcchioFinto, PaintFinto, aspettato, cielo, cornice, dipingi, disegno, fine, im, imposta_finto, mano, mano_finta, pittore,
                         scarto, ver)

with mano_finta():
    p, q, piano, sbagliati, frasi = dipingi("alto")
    ver(sbagliati == 0 and pittore.diversi(p.tela, piano["voluto"])[1] == 0, "la mano fa esattamente il piano", sbagliati)
    ver(scarto(im, p.tela) < 1.5, "e il foglio e' quasi la foto", scarto(im, p.tela))
    ver(frasi[0] == "Faccio l'abbozzo" and any("manca" in f for f in frasi), "dice a che punto e'", frasi[:4])
    ver(not p.giu, "alla fine la matita e' alzata")

    # Sull'orlo il colore non si legge: con una foto scura il disegno arrivava al 98% e poi si fermava con un errore (prova vera).
    L, A = im.size
    ORLO = [(L - 1, 0, L, A), (0, A - 1, L, A)]
    for quale, foto in (("chiara", im), ("quasi nera", im.point(lambda v: v // 7 + 8))):
        p, q, piano, sbagliati, _ = dipingi("medio", orlo=ORLO, im=foto)
        sul_bordo = [p.tela.getpixel((x, A - 1)) for x in range(L)] + [p.tela.getpixel((L - 1, y)) for y in range(A)]
        della_foto = [foto.getpixel((x, A - 1)) for x in range(L)] + [foto.getpixel((L - 1, y)) for y in range(A)]
        lontani = sum(max(abs(a - b) for a, b in zip(m, n)) > 40 for m, n in zip(sul_bordo, della_foto))
        ver(sbagliati == 0 and q.ripassati < 40 and lontani < len(sul_bordo) * 0.05,
            f"foto {quale}, bordo di Paint sfumato sul foglio: si dipinge anche l'orlo, una volta sola", (sbagliati, q.ripassati, lontani))
        ver(disegno.NON_SI_VEDE not in sul_bordo and q.foglio(foto).getpixel((L - 1, 5)) == foto.getpixel((L - 1, 5)),
            "e nella copia da mandare in chat l'orlo ha il colore della foto")
    ver(disegno._Quadro(p, {}, im, 0, 0, "alto", None, 0, [(-5, 0, -4, A), (L - 1, -3, L, A + 3)]).orlo == [(L - 1, 0, L, A)],
        "un orlo che cade nel margine bianco non conta")

    # Con lo schermo ingrandito (150%, 175%) Paint dipinge un pixel piu' in la' del cursore, dappertutto o in una parte del foglio.
    p, q, piano, sbagliati, _ = dipingi("basso")
    ver(q.matita.mira is None and sbagliati == 0, "schermo normale: la mira e' gia' giusta e non si tocca", sbagliati)
    p = PaintFinto(*im.size)
    p.anteprima, OcchioFinto.paint = True, p
    q = disegno._Quadro(p, {}, im, p.ox, p.oy, "alto", None, 0)
    q.prendi_la_mira()
    ver(q.matita.mira is None and not q.orlo and ImageChops.difference(q.im, im).getbbox() is None,
        "l'anteprima della punta sotto il cursore non inganna la mira", (q.matita.mira, q.orlo))
    dritto = {li: scarto(dipingi(li)[0].tela, im) for li in ("basso", "alto")}
    for nome, storto in (("dappertutto", ((0.4, 0), (0.2, 0))), ("a zone, e una colonna del foglio non si vede", ((0.3, 0.004), (0.45, 0.001))),
                         ("a zone, e una colonna si vede due volte", ((-0.1, -0.003), (0.1, -0.004)))):
        for livello in ("basso", "alto"):
            p, q, piano, sbagliati, _ = dipingi(livello, storto=storto, intero=(L, A, (0, 0, L, A), (L, A)))
            come = scarto(OcchioFinto().zona(p.ox, p.oy, L, A), im)
            ver(q.matita.mira and sbagliati < 25 and come < dritto[livello] + 0.35,
                f"{livello}: il pixel cade di fianco {nome}: Jack corregge la mira", (bool(q.matita.mira), sbagliati, come, dritto[livello], q.orlo))
    for storto, giusta in ((None, 0), (((0.4, 0), (0.2, 0)), 1)):
        p, q, piano, sbagliati, _ = dipingi("basso", storto=storto, ruba=40, intero=(L, A, (0, 0, L, A), (L, A)))
        ver(sbagliati < 25 and bool(q.matita.mira) == bool(giusta) and (not giusta or q.matita.mira[0][100] == 101),
            f"l'utente muove il mouse proprio mentre Jack prende la mira (scarto {giusta}): la mira e' giusta lo stesso", sbagliati)
    mira, disegno._Quadro.prendi_la_mira = disegno._Quadro.prendi_la_mira, lambda q: None
    try:
        dipingi("alto", storto=((0.4, 0), (0.2, 0)))
        ver(False, "senza la mira il guaio c'e' davvero")
    except disegno.ErroreDisegno:
        ver(True, "senza la mira il guaio c'e' davvero")
    finally:
        disegno._Quadro.prendi_la_mira = mira

    # Sul bordo Paint afferra il foglio e lo ridimensiona (prova vera: partendo dall'angolo e' diventato 1x733).
    INTERO = (L, A, (0, 0, L, A), (L, A))
    for livello in ("basso", "alto"):
        p, q, piano, sbagliati, _ = dipingi(livello, intero=INTERO, afferra=disegno.BORDO)
        ver(p.prese == 0 and sbagliati == 0, f"{livello}: la matita non parte mai sul bordo", (p.prese, sbagliati))
        if livello == "alto":
            ver(scarto(im, p.tela) < 1.5 and (255, 255, 255) not in p.tela.crop((0, 0, L, 3)).getdata(),
                "e il bordo si dipinge lo stesso", scarto(im, p.tela))
    try:
        dipingi("basso", afferra=1)
        ver(False, "(senza il rimedio il foglio si rovinava)")
    except disegno.ErroreDisegno:
        ver(True, "(senza il rimedio il foglio si rovinava)")
    p, q, piano, sbagliati, _ = dipingi("basso", intero=INTERO, afferra=disegno.BORDO + 3)
    ver(p.prese > 0 and not p.prima and sbagliati < 25, "se il foglio si afferra lo stesso: annulla, lo rimette com'era e finisce",
        (p.prese, sbagliati))
    ver(disegno._dentro(L, A, (40, 0, L - 80, A), 3) == (0, 3, L - 80, A - 3), "foto piu' stretta del foglio: ai lati si parte dove si vuole",
        disegno._dentro(L, A, (40, 0, L - 80, A), 3))
    larga_ = pittore.allarga_bordo(im, (3, 3, L - 3, A - 3))
    ver(larga_.getpixel((0, 0)) == im.getpixel((3, 3)) and larga_.getpixel((L - 1, 70)) == im.getpixel((L - 4, 70)) and
        larga_.crop((3, 3, L - 3, A - 3)).tobytes() == im.crop((3, 3, L - 3, A - 3)).tobytes(), "il bordo prende il colore dei pixel accanto")

    # A disegno finito un ritocco che non riesce non butta via tutto; se il foglio non si vede piu' si'.
    p, q, piano, sbagliati, _ = dipingi("basso")
    ImageDraw.Draw(p.tela).rectangle((40, 40, 60, 60), fill="#00FF00")

    def non_prende(*a):
        raise disegno.ErroreDisegno("Paint non prende il colore")
    disegno._imposta_colore = non_prende
    try:
        ver(300 < q.ritocca(piano) < 500, "un ritocco non riesce: il disegno resta finito, coi puntini contati", q.ritocca(piano))
        p.tela.paste((90, 90, 90), (0, 0, L, A))
        try:
            q.ritocca(piano)
            ver(False, "il foglio non si vede piu': lo dice")
        except disegno.ErroreDisegno:
            ver(True, "il foglio non si vede piu': lo dice")
    finally:
        disegno._imposta_colore = imposta_finto

    p, q, piano, sbagliati, _ = dipingi("medio", perde=60)
    ver(q.ripassati > 0 and sbagliati < 25, "Paint perde sei tratti su cento: Jack se ne accorge e li ripassa",
        (q.ripassati, sbagliati))

    p, q, piano, sbagliati, _ = dipingi("basso", ruba=900)
    ver(aspettato and sbagliati < 25, "l'utente muove il mouse a meta' tratto: Jack aspetta, riprende e toglie lo sbaffo",
        (len(aspettato), sbagliati))
    normale, ora, avanti = len(dipingi("alto")[2]["strati"]), time.time, [0.0]
    def primo_lento(u, *resto):
        avanti[0] += 0 if u.colori else 14
        imposta_finto(u, *resto)
    time.time, mano.aspetta = lambda: ora() + avanti[0], lambda preso=False, riposo=0.0: avanti.append(avanti.pop() + 120)
    disegno._imposta_colore = primo_lento
    try:
        p, q, piano, sbagliati, _ = dipingi("alto", ruba=60)
    finally:
        time.time, mano.aspetta = ora, lambda preso=False, riposo=0.0: aspettato.append(1)
        disegno._imposta_colore = imposta_finto
    ver(avanti[0] == 134 and abs(len(piano["strati"]) - normale) < 6 and q.velocita < 1 and sbagliati < 25,
        "il primo colore lento e due minuti d'attesa durante l'abbozzo non tolgono colori al disegno",
        (avanti, len(piano["strati"]), normale, q.velocita, sbagliati))

    # Un PC piu' lento (o piu' svelto) di come sembrava dall'abbozzo: dopo i primi colori si rifanno i conti, una volta, e i minuti tornano.
    piena = ImageChops.add(im, Image.merge("RGB", (Image.effect_noise(im.size, 60).convert("L"),) * 3), 1, -128)
    veri_ = PaintFinto.SendInput, PaintFinto.mouse_event, time.time
    for passo, abbozzo, giusti in ((2.2, 1.0, (3.4, 7.6)), (0.65, 2.2, (2.4, 7.6))):
        avanti = [0.0]

        def muovi(self, *resto, passo=passo, abbozzo=abbozzo):
            avanti[0] += pittore.PUNTO * (passo if self.spessore == 1 else abbozzo)
            return veri_[0](self, *resto)

        def alza(self, *resto, passo=passo, abbozzo=abbozzo):
            avanti[0] += pittore.ALZA * (passo if self.spessore == 1 else abbozzo)
            return veri_[1](self, *resto)
        PaintFinto.SendInput, PaintFinto.mouse_event, time.time = muovi, alza, lambda: veri_[2]() + avanti[0]
        try:
            p, q, piano, sbagliati, frasi = dipingi("medio", im=piena)
        finally:
            PaintFinto.SendInput, PaintFinto.mouse_event, time.time = veri_
        ver(frasi.count("Guardo i particolari della foto") == 2 and giusti[0] < avanti[0] / 60 < giusti[1] and sbagliati < 25,
            f"l'abbozzo dice {abbozzo} e il passo vero e' {passo}: si rifanno i conti e si finisce in tempo",
            (frasi.count("Guardo i particolari della foto"), avanti[0] / 60, sbagliati, q.velocita))

    scelte = []

    def cambia(p_, f):
        if f.startswith("Dipingo") and not scelte:
            scelte.append(p_.colori)
            cornice.qualita("basso")
    p, q, piano, sbagliati, frasi = dipingi("alto", durante=cambia)
    ver(q.livello == "basso" and scelte and "Cambio la qualità" in frasi and sbagliati < 25,
        "qualita' scelta mentre disegna: il piano si rifa' da li'", (q.livello, sbagliati, frasi[-4:]))
    ver(scarto(im, p.tela, 1) < 3, "e il risultato resta nitido", scarto(im, p.tela, 1))
    time_ora = time.time()
    cornice.veloce()
    ver(cornice.qualita_chiesta(time_ora - 1) == "basso" and cornice.qualita_chiesta(time_ora + 5) == "",
        "«fai veloce» vale come qualita' veloce, solo per il lavoro di adesso")

    # La tavolozza accanto al foglio: i colori si pescano col contagocce, e «Modifica colori» non si apre mai.
    tav = pittore.tavole(cielo)
    (p, q, piano, sbagliati, _), (prima_, *_) = dipingi("alto", im=cielo, tavole=tav), dipingi("alto", im=cielo)
    fatto_ = p.tela.crop((0, 0, *cielo.size))
    ver(sbagliati == 0 and pittore.diversi(fatto_, piano["voluto"], None, 0)[1] == 0 and p.colori == 0 and p.pescati >= len(piano["strati"]) > 400,
        "la mano pesca tutti i colori dalla tavolozza, e il foglio viene esattamente come nel piano",
        (sbagliati, pittore.diversi(fatto_, piano["voluto"], None, 0)[1], p.colori, p.pescati, len(piano["strati"]), q.ripassati))
    ver(scarto(cielo, fatto_, 1) < scarto(cielo, prima_.tela, 1), "e somiglia alla foto piu' di prima", (scarto(cielo, fatto_, 1), scarto(cielo, prima_.tela, 1)))
    ver(all(p.tela.getpixel(d_) == tuple(int(c_[i:i + 2], 16) for i in (1, 3, 5)) for c_, d_ in p.dove.items()), "disegnando non si sporca la tavolozza")
    p, q, piano, sbagliati, _ = dipingi("medio", im=cielo, tavole=tav, sordo=25)
    ver(p.vuoti > 3 and p.colori == 0 and sbagliati < 25 and q.tavolozza.attesa > disegno.PESCA,
        "il contagocce arriva tardi due volte su cento: Jack se ne accorge, riprende il colore e va piu' calmo", (p.vuoti, p.colori, sbagliati, q.tavolozza.attesa))
    p, q, piano, sbagliati, _ = dipingi("medio", im=cielo, tavole=tav, rotto=60)
    ver(q.tavolozza is None and 3 <= p.colori < 260 and sbagliati < 25 and p.in_mano == "matita",
        "il contagocce smette di andare: si finisce con «Modifica colori»", (p.colori, sbagliati, p.in_mano))
    p, q, piano, sbagliati, _ = dipingi("medio", im=cielo, tavole=tav, ruba=2500, perde=20)
    ver(p.colori == 0 and sbagliati < 25, "tratti persi e utente che tocca il mouse, con la tavolozza: si ripassa", (p.colori, sbagliati, q.ripassati))
    scelte.clear()
    p, q, piano, sbagliati, frasi = dipingi("alto", durante=cambia, im=cielo, tavole=tav)
    ver(q.livello == "basso" and p.colori == 0 and len(piano["strati"]) <= pittore.LIVELLI["basso"].foglio and sbagliati < 25,
        "qualita' cambiata a meta': gli stessi colori accanto al foglio vanno bene", (q.livello, p.colori, len(piano["strati"]), sbagliati))

    # A disegno finito la tavolozza si toglie trascinando l'angolo del foglio.
    class AngoloFinto(PaintFinto):
        """Un foglio che si ridimensiona: lasciando l'angolo in un punto finisce li', «storto» pixel piu' in la'."""
        def __init__(self, larga, alta, storto=0, fermo=False):
            super().__init__(larga, alta)
            self.misure, self.storto_, self.fermo, self.preso, self.annullati = [(larga, alta)], storto, fermo, None, 0

        def SendInput(self, _n, dove, _s):
            m = dove._obj.mouse
            self.pos = (m.dx * 1920) >> 16, (m.dy * 1080) >> 16
            if m.cosa & 2:
                w_, h_ = self.misure[-1]
                self.preso = not self.fermo and all(0 < v - o - g < 9 for v, o, g in zip(self.pos, (self.ox, self.oy), (w_ - 1, h_ - 1)))
            return 1

        def mouse_event(self, *_):
            if self.preso:
                self.misure.append((self.pos[0] - self.ox + self.storto_, self.pos[1] - self.oy + self.storto_))
            self.preso = None

        def annulla(self, _tasto=None):
            self.misure.pop()
            self.annullati += 1
    veri_angolo = disegno._schermo, disegno._maniglia
    disegno._schermo, disegno._maniglia = lambda: (None, 0, 0), lambda *_a: 3
    try:
        for storto_, fermo in ((0, False), (2, False), (-3, False), (0, True)):
            a_ = AngoloFinto(620, 380, storto_, fermo)
            disegno._tasto, disegno._misura_scritta, OcchioFinto.paint = a_.annulla, lambda: a_.misure[-1], a_
            q = disegno._Quadro(a_, {}, Image.new("RGB", (570, 380)), a_.ox, a_.oy, "alto", None, 0, (), (620, 380, (0, 0, 570, 380), (620, 380)))
            tolta = q.togli_tavolozza(570, 380)
            ver(tolta == (not fermo) and a_.misure[-1] == ((620, 380) if fermo else (570, 380)) and a_.annullati == bool(storto_),
                f"via la tavolozza, col foglio che viene {storto_} pixel piu' in la'{', o che non si lascia prendere' if fermo else ''}", (tolta, a_.misure, a_.annullati))
    finally:
        disegno._schermo, disegno._maniglia = veri_angolo

    # La scheda in alto, col pulsante che ferma Jack, senza azioni nuove se ne va da sola: per tutto il disegno le si dice che si va avanti.
    vera_azione, vera_ora, ora, detto = cornice.azione, time.time, [1000.0], []
    cornice.azione, time.time = lambda cosa="": detto.append((cosa, ora[0])), lambda: ora[0]
    try:
        q = disegno._Quadro(PaintFinto(*im.size), {}, im, 0, 0, "alto", lambda frase: None, 0)
        for _ in range(270):   # nove minuti
            q.dillo("Dipingo i particolari", False)
            ora[0] += 2
    finally:
        cornice.azione, time.time = vera_azione, vera_ora
    quando = [t for cosa, t in detto if cosa == "disegna"] + [ora[0]]
    ver(quando[0] == 1000 and max(b - a for a, b in zip(quando, quando[1:])) < cornice.SENZA_AZIONI / 2 and len(quando) < 25,
        "la scheda, col pulsante che ferma Jack, resta accesa per tutto il disegno", quando)

    # Ferma: a meta' linea la matita si alza e non tocca piu' niente
    vero_fermato, cornice.fermato = cornice.fermato, lambda: True
    p = PaintFinto(*im.size)
    try:
        disegno._Matita(p, 0, 0).linea([(x, x % 50) for x in range(200)])
        ver(False, "Ferma: si ferma")
    except disegno._Fermato:
        ver(p.mosse < 80 and not p.giu, "Ferma: si ferma subito e alza la matita", p.mosse)
    finally:
        cornice.fermato = vero_fermato

# --- il bordo del foglio, com'e' sullo schermo (misurato sul Paint vero il 23/12)
def foglio_finto(ombre, misura=None, grigio=227, fondo=(40, 44, 52), linea=(63, 66, 77)):
    s = Image.new("RGB", (500, 400), fondo)
    l, t, r, b = 50, 40, 349, 289
    s.paste((255, 255, 255), (l, t, r + 1, b + 1))
    d = ImageDraw.Draw(s)
    for c_e, riga in zip(ombre, ((l - 1, t, l - 1, b), (l, t - 1, r, t - 1), (r + 1, t, r + 1, b), (l, b + 1, r, b + 1))):
        d.line(riga, fill=(grigio,) * 3 if c_e else linea)
    d.rectangle(((l + r) // 2 - 4, b + 1, (l + r) // 2 + 4, b + 9), fill="white")   # la maniglia
    return disegno._orlo(s, l, t, r, b, misura)


for ombre in ((0, 0, 1, 1), (0, 1, 0, 0), (0, 0, 0, 0), (1, 1, 1, 1)):
    ver(foglio_finto(ombre) == ombre, f"i lati del foglio sotto l'ombra: {ombre}", foglio_finto(ombre))
    vera = (300 + ombre[0] + ombre[2], 250 + ombre[1] + ombre[3])
    for grigio, fondo, linea in ((241, (40, 44, 52), (63, 66, 77)), (185, (40, 44, 52), (63, 66, 77)), (236, (243, 246, 251), (208, 211, 216))):
        ver(foglio_finto(ombre, vera, grigio, fondo, linea) == ombre, f"con la misura vera del foglio vale con ogni tema e ingrandimento: {ombre}, {grigio}",
            foglio_finto(ombre, vera, grigio, fondo, linea))
ver(foglio_finto((0, 0, 1, 0), (640, 480)) == (0, 0, 1, 0), "una misura che non torna (zoom diverso): si guarda il grigio")
veri_el = disegno._elementi_paint
for nomi, giusta in (([None, "Matita", "567 × 356pixel"], (567, 356)), (["1046 x 655px"], (1046, 655)), (["Zoom 100%", "394, 355pixel"], None)):
    disegno._elementi_paint = lambda: [{"n": n} for n in nomi]
    ver(disegno._misura_scritta() == giusta, f"la misura nella barra di Paint: {giusta}", disegno._misura_scritta())
disegno._elementi_paint = veri_el
grigino = Image.new("RGB", (300, 200), (227, 227, 227))   # tutto grigio chiaro attorno: non e' l'ombra del foglio
grigino.paste((255, 255, 255), (50, 40, 200, 150))
ver(disegno._orlo(grigino, 50, 40, 199, 149) == (0, 0, 0, 0), "uno sfondo chiaro non e' l'ombra del bordo")


# --- l'utente risponde in chat dal PC che sta disegnando: Paint finisce dietro
class PcFinto:
    davanti = 99   # il browser

    def GetForegroundWindow(self):
        return self.davanti


pc = PcFinto()
from app import elementi, pc_schermo
veri = (disegno._processo, disegno._radice, pc_schermo._metti_davanti, mano.toccato, mano.aspetta, time.sleep, cornice.fermato)
disegno._processo = lambda u, h: {11: 22, 99: 1}.get(h, 0)
disegno._radice = lambda u, x, y: u.davanti
pc_schermo._metti_davanti = lambda h: setattr(pc, "davanti", h) or True
occupato, riposi = [True], []
mano.toccato = lambda: occupato[0]


def lascia(preso=False, riposo=0.0):
    riposi.append(riposo)
    occupato[0] = False


mano.aspetta, time.sleep = lascia, lambda s: None
cornice.fermato = lambda: False
try:
    disegno._PAINT.update(hwnd=11, processo=22, disegna=False)
    try:
        disegno._guardia(pc, 5, 5)
        ver(False, "prima di cominciare: ci si ferma")
    except disegno.ErroreDisegno:
        ver(pc.davanti == 99 and not riposi, "prima di cominciare: ci si ferma, e Paint non salta davanti")
    disegno._PAINT["disegna"] = True
    disegno._guardia(pc, 5, 5)
    ver(pc.davanti == 11 and riposi == [disegno.RIPOSO_FUORI], "a disegno cominciato: aspetta che finisca, poi rimette davanti Paint",
        (pc.davanti, riposi))
    pc.davanti, occupato[0] = 99, True
    disegno._Matita._aspetta(type("M", (), {"u": pc, "pulsante": None})())
    ver(riposi[-1] == disegno.RIPOSO_FUORI, "col mouse in un'altra finestra aspetta un po' di piu'", riposi)
    pc.davanti, occupato[0] = 11, True
    disegno._Matita._aspetta(type("M", (), {"u": pc, "pulsante": None})())
    ver(riposi[-1] == 0.0, "se tocca solo il mouse, riparte dopo il solito riposo", riposi)
    # Windows non lascia mettere davanti Paint (l'ultimo clic era su un suo avviso): un clic vero sulla barra del titolo, se li' c'e' Paint.
    class PcTestardo(PcFinto):
        """Davanti ci va solo chi viene cliccato."""
        def __init__(self, sul_titolo):
            self.sul_titolo, self.clic, self.qui = sul_titolo, [], None

        def GetClassNameW(self, *_):
            """Non e' un avviso."""

        def GetWindowRect(self, _h, dove):
            dove._obj.left, dove._obj.top, dove._obj.right, dove._obj.bottom = -9, -9, 1929, 1029

        def SetCursorPos(self, x, y):
            self.qui = x, y

        def mouse_event(self, cosa, *_):
            self.clic.append(self.qui)
            self.davanti = self.sul_titolo

    vera_ora, vero_davanti, ora = time.time, pc_schermo._metti_davanti, [1000.0]
    time.time, time.sleep, pc_schermo._metti_davanti = lambda: ora[0], lambda s: ora.append(ora.pop() + s), lambda h: False
    occupato[0] = False
    try:
        testardo = PcTestardo(11)
        disegno._radice = lambda u, x, y: 11
        disegno._guardia(testardo, 5, 5)
        ver(testardo.davanti == 11 and set(testardo.clic) == {(960, 12)}, "se Windows non mette davanti Paint, si clicca il suo titolo", testardo.clic)
        testardo = PcTestardo(11)
        disegno._radice = lambda u, x, y: 99
        try:
            disegno._guardia(testardo, 5, 5)
            ver(False, "sul titolo c'e' un'altra finestra: non si clicca")
        except disegno.ErroreDisegno:
            ver(not testardo.clic, "sul titolo c'e' un'altra finestra: non si clicca", testardo.clic)
    finally:
        time.time, time.sleep, pc_schermo._metti_davanti = vera_ora, lambda s: None, vero_davanti
        disegno._radice = lambda u, x, y: u.davanti

    # Un avviso di Windows sopra il punto da cliccare: se ne va da solo e non si tocca; se resta va nel centro notifiche, e si continua.
    vero_sposta, vera_ora = disegno._sposta_avviso, time.time
    ora, spostati, da_solo = [1000.0], [], [1005.0]
    disegno._radice = lambda u, x, y: 77 if not spostati and ora[0] < da_solo[0] else u.davanti
    disegno._sposta_avviso = lambda u, h, x, y: spostati.append((h, ora[0] - 1000)) or True
    time.time, time.sleep = lambda: ora[0], lambda s: ora.append(ora.pop() + s)
    pc.davanti, occupato[0] = 11, False
    try:
        disegno._guardia(pc, 5, 5)
        ver(not spostati and ora[0] < 1006, "un avviso che se ne va da solo non si tocca", (spostati, ora))
        ora[0], da_solo[0] = 1000.0, 1e9
        disegno._guardia(pc, 5, 5)
        ver(len(spostati) == 1 and spostati[0][0] == 77 and disegno.AVVISO <= spostati[0][1] < 9, "uno che resta va nel centro notifiche, e si riparte", spostati)
    finally:
        disegno._sposta_avviso, time.time, time.sleep = vero_sposta, vera_ora, lambda s: None
        disegno._radice = lambda u, x, y: u.davanti

    class Avviso:
        """Un avviso di Windows e la sua X, come li danno gli strumenti di Windows. In Windows 10 la X risponde solo al mouse."""
        def __init__(self, pila, nome, sopra, sotto):
            self.pila, self.CurrentName = pila, nome
            self.CurrentBoundingRectangle = SimpleNamespace(left=1445, top=sopra, right=1904, bottom=sotto)
            self.x = SimpleNamespace(CurrentBoundingRectangle=SimpleNamespace(left=1857, top=sopra + 10, right=1897, bottom=sopra + 50),
                                     GetCurrentPattern=lambda _: SimpleNamespace(QueryInterface=lambda _: self))

        def FindFirst(self, _dove, cosa):
            return self.x if cosa == "DismissButton" else None

        def Invoke(self):
            self.pila.fatti.append("comando su " + self.CurrentName)
            if not self.pila.solo_mouse:
                self.pila.avvisi.remove(self)

    class Pila:
        """La finestra degli avvisi (la 77), e il mouse."""
        def __init__(self, solo_mouse=False, poi=None):
            self.solo_mouse, self.fatti, self.qui, self.poi = solo_mouse, [], None, poi
            self.avvisi = [Avviso(self, "della posta", 760, 850), Avviso(self, "di una chat", 860, 1003)]

        Length = property(lambda self: len(self.avvisi))

        def GetElement(self, i):
            return self.avvisi[i]

        def GetClassNameW(self, h, dove, n):
            dove.value = "Chrome_WidgetWin_1" if getattr(h, "value", h) == 79 else "Windows.UI.Core.CoreWindow"

        def SetCursorPos(self, x, y):
            self.qui = x, y
            if self.poi:   # proprio adesso se ne va, e al suo posto scende l'altro
                self.avvisi[:], self.poi = [Avviso(self, "della posta", 860, 1003)], None

        def mouse_event(self, cosa, *_):
            for a in list(self.avvisi):
                q = a.x.CurrentBoundingRectangle
                if cosa == 4 and q.left <= self.qui[0] < q.right and q.top <= self.qui[1] < q.bottom:
                    self.fatti.append("mouse su " + a.CurrentName)
                    self.avvisi.remove(a)

    nomi_u = SimpleNamespace(TreeScope_Descendants=4, UIA_AutomationIdPropertyId=30011, UIA_InvokePatternId=10000, IUIAutomationInvokePattern=None)
    vera_uia, ora = elementi._uia, [1000.0]
    time.time, time.sleep = lambda: ora[0], lambda s: ora.append(ora.pop() + s)
    try:
        for nome, pila, y, giusti in (("quello che copre il punto, non l'altro", Pila(), 950, ["comando su di una chat"]), ("quello sopra", Pila(), 805, ["comando su della posta"]),
                                      ("Windows 10, col mouse", Pila(True), 950, ["comando su di una chat", "mouse su di una chat"]),
                                      ("se intanto cambia, il mouse non tocca l'altro", Pila(True, True), 950, ["comando su di una chat"])):
            strumenti = SimpleNamespace(CreatePropertyCondition=lambda _p, v: v, CreateOrCondition=lambda a, b: (a, b),
                                        ElementFromHandle=lambda h, pila=pila: SimpleNamespace(FindAll=lambda _d, _c: pila if h == 77 else SimpleNamespace(Length=0)))
            elementi._uia, disegno._radice, disegno._PAINT["avvisi"] = lambda strumenti=strumenti: (nomi_u, strumenti, None), lambda u, x, y: 77, 0
            fatti = [disegno._sposta_avviso(pila, h, 1465, y) for h in (77, 78, 79)]
            ver(fatti == [True, False, False] and pila.fatti == giusti and pila.Length == 1 and disegno._PAINT["avvisi"] == 1, f"un avviso va nel centro notifiche: {nome}",
                (fatti, pila.fatti, pila.Length))
    finally:
        elementi._uia, time.time, time.sleep = vera_uia, vera_ora, lambda s: None
        disegno._radice = lambda u, x, y: u.davanti

    # Prima di fotografare il foglio: niente deve coprirlo. Se dopo un minuto c'e' ancora qualcosa si guarda lo stesso, un disegno finito non si butta.
    quadro = disegno._Quadro.__new__(disegno._Quadro)
    cosa = []
    quadro.u, quadro.ox, quadro.oy, quadro.im, quadro.orlo = pc, 100, 50, Image.new("RGB", (40, 30)), []
    quadro.occhio = SimpleNamespace(zona=lambda *z: cosa.append("foto") or Image.new("RGB", z[2:]))
    vera_guardia = disegno._guardia
    try:
        disegno._guardia = lambda u, x, y: cosa.append((x, y))
        quadro.foglio()
        ver(cosa[-1] == "foto" and {(102, 52), (137, 52), (102, 77), (137, 77)} <= set(cosa[:-1]), "prima della foto del foglio si guarda che niente lo copra", cosa)

        def coperto(u, x, y):
            raise disegno.ErroreDisegno("coperto")
        cosa.clear()
        disegno._guardia = coperto
        ver(quadro.foglio().size == (40, 30) and cosa == ["foto"], "se resta coperto si guarda lo stesso", cosa)
    finally:
        disegno._guardia = vera_guardia
    cornice.fermato, occupato[0], pc.davanti = lambda: True, True, 99
    try:
        disegno._guardia(pc, 5, 5)
        ver(False, "Ferma vale anche mentre aspetta")
    except disegno._Fermato:
        ver(True, "Ferma vale anche mentre aspetta")
finally:
    (disegno._processo, disegno._radice, pc_schermo._metti_davanti, mano.toccato, mano.aspetta, time.sleep, cornice.fermato) = veri
    disegno._PAINT.update(hwnd=0, processo=0, disegna=False)

# --- la foto sulla tela
pronta, dove = disegno.adatta(Image.new("RGB", (1600, 1000)), 1046, 655)
ver(pronta.size == (1046, 655) and dove == [0, 0, 1046, 655], "stesse proporzioni: riempie il foglio", dove)
pronta, dove = disegno.adatta(Image.new("RGB", (600, 1000)), 1046, 655)
ver(pronta.size == (393, 655) and dove[0] == (1046 - 393) // 2, "foglio con altre proporzioni: al centro, non deformata", dove)

# --- a turno, per le frecce
linee = [[(0, y), (10, y)] for y in range(0, 400, 2)]
giro = disegno.a_turno(linee, 4, 400)
ver(sorted(map(id, (li for _, li in giro))) == sorted(map(id, linee)) and [z for z, _ in giro[:4]] == [0, 1, 2, 3],
    "ogni freccia la sua fascia, nessuna linea persa", [z for z, _ in giro[:8]])

# --- «Modifica colori»: dentro la finestra in Windows 11, una finestra a parte nel Paint classico (prova vera del 23/12)
class FinestraColori:
    """La finestra dei colori come la leggono e la scrivono gli strumenti di Windows; e' anche l'orologio, cosi' non si aspetta."""

    def __init__(self, classico):
        self.classico, self.adesso, self.guardate = classico, 0.0, 0
        self.colore, self.aperta, self.scritto, self.mouse = "#000000", None, {}, (0, 0)
        x, y = 940, 470   # il centro della finestra coi colori
        self.caselle = ({"706": (x + 150, y + 60), "707": (x + 150, y + 84), "708": (x + 150, y + 108), "1": (x - 180, y + 150)} if classico
                        else {"HexTextBox": (960 + 118, 540 - 234), "PrimaryButton": (960 - 157, 540 + 290)})

    def time(self):
        self.adesso += 0.0005
        return self.adesso

    def sleep(self, quanto):
        self.adesso += quanto

    # Windows
    def _c_e(self):
        return self.aperta is not None and self.adesso >= self.aperta

    def GetForegroundWindow(self):
        return 2 if self.classico and self._c_e() else 1

    def GetWindowRect(self, quale, r):
        r._obj.left, r._obj.top, r._obj.right, r._obj.bottom = (700, 300, 1180, 640) if quale == 2 else (0, 0, 1920, 1080)

    def SetCursorPos(self, x, y):
        self.mouse = (x, y)

    def mouse_event(self, cosa, *_):
        if cosa == 0x0004 and self.mouse == (993, 84):
            self.aperta, self.scritto = self.adesso + 0.12, {}

    # l'accessibilita'
    def ElementFromPoint(self, p):
        self.guardate += 1
        self.adesso += 0.0005
        for nome, (x, y) in self.caselle.items():
            if self._c_e() and abs(p.x - x) <= 20 and abs(p.y - y) <= 9:
                return Casella(self, nome, x, y)
        return Casella(self, "", p.x, p.y)

    def punto(self, x, y):
        """Il campione «Colore 1»: nel Paint classico occupa la meta' alta del pulsante, sotto c'e' la scritta."""
        if self.classico and y >= 84:
            return (201, 224, 247)
        return tuple(int(self.colore[i:i + 2], 16) for i in (1, 3, 5))


class Casella:
    def __init__(self, paint, chi, x, y):
        self.paint, self.CurrentAutomationId, self.CurrentName = paint, chi, "Czerwony:" if chi == "706" else ""
        self.CurrentControlType = 50000 if chi in ("1", "PrimaryButton") else 50004 if chi else 50033
        self.CurrentBoundingRectangle = SimpleNamespace(left=x - 20, right=x + 20, top=y - 9, bottom=y + 9)

    def GetCurrentPattern(self, _):
        return self

    def QueryInterface(self, _):
        return self

    def SetValue(self, valore):
        self.paint.scritto[self.CurrentAutomationId] = valore

    def Invoke(self):
        s, p = self.paint.scritto, self.paint
        p.colore = ("#%02X%02X%02X" % tuple(int(s[k]) for k in ("706", "707", "708"))) if p.classico else s["HexTextBox"]
        p.aperta = None


orologio, disegno._PAINT["hwnd"] = disegno.time, 0
U_finta = SimpleNamespace(UIA_ValuePatternId=1, IUIAutomationValuePattern=1, UIA_InvokePatternId=2, IUIAutomationInvokePattern=2)
for classico, quale in ((False, "Paint di Windows 11"), (True, "Paint classico")):
    p = FinestraColori(classico)
    disegno._DIALOGO.clear()
    posti = {"colori": {"x": 993, "y": 84}, "colore1": {"x": 690, "y": 84}, "uia": (U_finta, p, p), "scala": 1.0}
    disegno.time = p
    try:
        disegno._imposta_colore(p, "#E69E68", posti, p)
        primo, quando, viste = p.colore, p.adesso, p.guardate
        disegno._imposta_colore(p, "#231C24", posti, p)
    finally:
        disegno.time = orologio
    ver(primo == "#E69E68" and p.colore == "#231C24", f"{quale}: il colore giusto", (primo, p.colore))
    ver(p.adesso - quando < 0.6 and p.guardate - viste < 300, f"{quale}: dal secondo colore in poi e' svelto", (p.adesso - quando, p.guardate - viste))
disegno._DIALOGO.clear()

# --- il foglio pronto nel Paint appena aperto
class SchermoFinto:
    """Quello che si vede dopo aver aperto un foglio: tutto il bianco, o solo un pezzo se la finestra e' piccola."""

    def __init__(self, spazio, vede=(9999, 9999), apre=True):
        self.spazio, self.vede, self.apre, self.aperti = spazio, vede, apre, []

    def apri(self, _u, foglio):
        self.aperti.append(foglio)
        return self.apre

    def bordi(self, *_):
        w_, h_ = self.bianco
        return 100, 50, 100 + min(w_, self.vede[0]) - 1, 50 + min(h_, self.vede[1]) - 1


veri = disegno._spazio_tela, disegno._apri_immagine, disegno._schermo, disegno._trova_tela, disegno._bordi_tela, pittore.foglio_pronto, time.sleep
TUTTI = {"contagocce": {"x": 1, "y": 1}, "colore1": {"x": 2, "y": 2}}
due_tavole = [[(i, 9, 9) for i in range(200)], [(9, i, 90) for i in range(200)]]
time.sleep = lambda s: None
try:
    for nome, sc, giusto in (("uno schermo normale", SchermoFinto((1600, 720)), 1), ("una finestra dove non ci sta tutto", SchermoFinto((1600, 720), (1000, 500)), 2),
                             ("un Paint che non apre il file", SchermoFinto((1600, 720), apre=False), 0)):
        def pronto_(w_, h_, tinte_, sotto_, sc=sc):
            sc.bianco = (w_, h_)
            return veri[5](w_, h_, tinte_, sotto_)
        disegno._spazio_tela, disegno._apri_immagine = lambda _u, accanto=(0, 0), sc=sc: (*sc.spazio, 1.0), sc.apri
        disegno._schermo, disegno._trova_tela, disegno._bordi_tela, pittore.foglio_pronto = lambda: (None, 0, 0), lambda *_: None, sc.bordi, pronto_
        posti = dict(TUTTI)
        fatto = disegno._foglio_pronto(None, Image.new("RGB", (1500, 940)), posti, due_tavole, 900_000)
        if giusto:
            w_, h_ = fatto["bianco"]
            ver(len(sc.aperti) == giusto and w_ <= sc.vede[0] and h_ <= sc.vede[1] and (w_ + fatto["accanto"][0], h_ + fatto["accanto"][1]) == sc.aperti[-1].size and
                len(fatto["dove"]) == 400, f"il foglio pronto: {nome}", (len(sc.aperti), fatto["bianco"], fatto["accanto"], sc.aperti[-1].size))
        else:
            ver(fatto is None and posti.get("aperto"), f"il foglio pronto: {nome}, si fa come prima", fatto)
    ver(disegno._foglio_pronto(None, im, {"colore1": {}}, due_tavole, 0) is None and disegno._foglio_pronto(None, im, dict(TUTTI), None, 0) is None,
        "senza contagocce o senza i colori pronti: si fa come prima, e Paint non si tocca")
finally:
    disegno._spazio_tela, disegno._apri_immagine, disegno._schermo, disegno._trova_tela, disegno._bordi_tela, pittore.foglio_pronto, time.sleep = veri

# Il foglio provvisorio sta un attimo nella cartella Immagini, che puo' essere su OneDrive: se qualcuno lo tiene fermo si riprova.
provvisorio = pathlib.Path(tempfile.mkdtemp()) / "Jack.png"
provvisorio.write_bytes(b"x")
with provvisorio.open("rb"):
    disegno._togli_file(provvisorio)
fino = time.time() + 8
while provvisorio.exists() and time.time() < fino:
    time.sleep(0.1)
ver(not provvisorio.exists(), "il foglio provvisorio se ne va anche se per un attimo e' tenuto fermo")

# --- salvare
ver(disegno._nome_pulito('Vespa: 50/Special?.png', "x") == "Vespa 50 Special", "nome pulito", disegno._nome_pulito('Vespa: 50/Special?.png', "x"))
ver(disegno._nome_pulito("  ..  ", "Disegno") == "Disegno" and disegno._nome_pulito("con", "x") != "con", "nomi impossibili")
cart = pathlib.Path(tempfile.mkdtemp()) / "I miei disegni"
finestre, disegno._finestre_paint = disegno._finestre_paint, lambda u: set()   # Paint chiuso: si usa la copia
vero_windows, disegno.WINDOWS = disegno.WINDOWS, False
try:
    try:
        disegno.salva({})
        ver(False, "senza disegni: errore chiaro")
    except disegno.ErroreDisegno as exc:
        ver("nessun disegno" in str(exc), "senza disegni: errore chiaro", exc)
    disegno._PAINT.update(hwnd=11, processo=22)
    disegno._ricorda_disegno(Image.new("RGB", (30, 20), "white"), pulito=False)
    con_tavolozza = disegno._elenco_disegni()[-1]
    disegno._finestre_paint = lambda u: {11}
    ver(con_tavolozza["pulito"] is False and disegno._salva_da_paint(None, con_tavolozza, cart / "x.png") is False,
        "se nel foglio di Paint e' rimasta la tavolozza si salva la copia, dove non c'e'")
    disegno._finestre_paint = lambda u: set()
    (disegno._cartella_disegni() / f"{con_tavolozza['id']}.png").unlink()
    disegno._scrivi_elenco([])
    time.sleep(0.12)
    uno = disegno._ricorda_disegno(Image.new("RGB", (30, 20), "white"))
    time.sleep(0.12)
    due = disegno._ricorda_disegno(Image.new("RGB", (40, 20), "orange"))
    r = disegno.salva({"disegni": [{"id": uno, "nome": "Vespa bianca"}, {"id": due, "nome": "Macchina arancione.png"}],
                       "cartella": str(cart)})
    ver([pathlib.Path(f).name for f in r["file"]] == ["Vespa bianca.png", "Macchina arancione.png"], "due disegni, due nomi", r)
    ver(Image.open(r["file"][0]).size == (30, 20) and Image.open(r["file"][1]).size == (40, 20), "ognuno col suo")
    ver(disegno.salva({"disegni": [{"id": uno}]})["file"] == [r["file"][0]] and len(list(cart.glob("*.png"))) == 2,
        "gia' salvato: non se ne fa un altro")
    nuovo = disegno.salva({"disegni": [{"id": uno, "nome": "Vespa di prova"}]})["file"]
    ver([pathlib.Path(f).name for f in nuovo] == ["Vespa di prova.png"] and sorted(p.name for p in cart.glob("*.png")) ==
        ["Macchina arancione.png", "Vespa di prova.png"], "un altro nome: cambia nome al file, non ne fa un secondo", nuovo)
    tieni = disegno.salva({"disegni": [{"id": uno, "nome": "Macchina arancione"}]})["file"]
    ver(pathlib.Path(tieni[0]).name == "Macchina arancione (2).png" and Image.open(cart / "Macchina arancione.png").size == (40, 20),
        "il nome di un altro disegno: mai sopra quello che c'e'", tieni)
    disegno.salva({"disegni": [{"id": uno, "nome": "Vespa bianca"}]})
    tre = disegno._ricorda_disegno(Image.new("RGB", (50, 20), "blue"))
    r = disegno.salva({"disegni": [{"nome": "Vespa bianca"}], "cartella": str(cart)})
    ver(pathlib.Path(r["file"][0]).name == "Vespa bianca (2).png" and Image.open(r["file"][0]).size == (50, 20),
        "senza nome interno: l'ultimo non salvato, e mai sopra un file che c'e'", r)
    for i in range(14):
        disegno._ricorda_disegno(Image.new("RGB", (5, 5)))
        time.sleep(0.11)
    ver(len(disegno._elenco_disegni()) == 12 and len(list(disegno._cartella_disegni().glob("*.png"))) == 12,
        "di copie ne restano dodici", len(list(disegno._cartella_disegni().glob("*.png"))))
finally:
    disegno._finestre_paint, disegno.WINDOWS = finestre, vero_windows
    disegno._PAINT.update(hwnd=0, processo=0)

fine()
