"""«Quali abbonamenti mi scalano tutti i mesi, e in un anno quanto fa? L'affitto e la luce non contarli»: lo conta un programma (app/che_si_ripete.py)."""
import datetime
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

from app import che_si_ripete as K, fine_lavoro


def conto(come="{g:02d}/{m:02d}/2026 {c} -{q}", mesi=(9, 10, 11, 12), senza=()) -> str:
    righe = ["Banca Esempio - Lista movimenti"]
    for m in mesi:
        for g, c, q, da, a in ((2, "Affitto casa Verdolini", "550,00", 9, 12), (5, "Musicando Premium", "10,99", 9, 12), (7, "Palestra Corpo Libero", "35,00", 9, 12), (11, "Cinecasa TV", "12,99" if m < 11 else "14,99", 9, 12),
                               (14, "Telefono Ondamobile", "9,99", 9, 12), (18, "Energia Chiara luce", f"{40 + m},30", 9, 12), (20, "La Voce della Valle digitale", "7,90", 9, 10), (25, "Supermercato Bosco", f"{60 + 3 * m},12", 9, 12),
                               (28, "Supermercato Bosco", f"{20 + 2 * m},40", 9, 12), (23, "Ferramenta Viti", "18,50", 10, 10)):
            if da <= m <= a and c not in senza:
                righe.append(come.format(g=g, m=m, c=c, q=q))
        righe.append(f"27/{m:02d}/2026 Stipendio +1.450,00")
    return "\n".join(righe)


CHIESTO = "Nell'estratto conto, che è nei Documenti, quali abbonamenti mi stanno ancora scalando tutti i mesi? Dimmi quanto fanno in un anno ai prezzi di adesso. L'affitto, la luce e il telefono non contarli."
MESE = round(10.99 + 35 + 14.99, 2)
for nome, testo in (("testo", conto()), ("colonne con la barra", conto("{g:02d}/{m:02d}/2026 | {c} | -{q}")), ("csv col punto e virgola", conto("{g:02d}/{m:02d}/2026;{c};-{q}")), ("il meno in fondo", conto("{g:02d}.{m:02d}.2026 {c} {q}-")),
                    ("con l'euro", conto("{g:02d}/{m:02d}/26  {c}  − {q} €")), ("data all'americana", conto("2026-{m:02d}-{g:02d} {c} -{q}")), ("due date", conto("{g:02d}/{m:02d}/2026 {g:02d}/{m:02d}/2026 {c} -{q}"))):
    st = {}
    n = K.nota(st, CHIESTO, {"Documenti/estratto conto.pdf": testo})
    c = st.get("si_ripete") or {}
    ver([v["come"].lower().split()[0] for v in c.get("fisse", [])] == ["musicando", "palestra", "cinecasa"] and c["mese"] == MESE and c["anno"] == round(MESE * 12, 2), f"{nome}: i tre giusti e i due totali", (c.get("fisse"), c.get("mese")))
    ver("prima erano 12,99" in n and "Voce della Valle" in n.split("Non ci sono piu'")[-1].split("\n")[0] and "Ondamobile" in n.split("Fuori perche'")[-1], f"{nome}: l'aumento, quello finito e quelli esclusi", n[:900])

# ---- chi non lo chiede, o dove non si capisce: niente
for nome, chiesto, testo in (("non lo chiede", "Quanto ho speso al supermercato?", conto()), ("un mese solo", CHIESTO, conto(mesi=(12,))), ("dare, avere e saldo: non si sa quale sia", CHIESTO, conto("{g:02d}/{m:02d}/2026 {c} {q} 1.204,55")),
                             ("non è un conto", "Quali sono le lezioni di ogni mese?", "Lezione 1\nLezione 2"), ("niente", CHIESTO, ""), ("vuoto", "", conto())):
    st = {}
    ver(K.nota(st, chiesto, {"Documenti/estratto conto.pdf": testo}) == "" and not st.get("si_ripete"), f"{nome}: non dice niente")

# ---- che cosa non contare
for t, attese in (("l'affitto la luce e il telefono non contarli", {"affitt", "luce", "telefon"}), ("Lascia fuori l'affitto e la luce", {"affitt", "luce"}), ("quanto spendo per la palestra e la musica? L'affitto non contarlo", {"affitt"}),
                  ("tutti tranne il telefono", {"telefon"}), ("dimmi gli abbonamenti, palestra compresa", set())):
    avute = {next((r for r in attese if e.startswith(r) or r.startswith(e)), e) for e in K._esclusi(t)}
    ver(avute == attese, f"non contare: {t}", avute)

# ---- la risposta
st = {"sul_pc": True}
K.nota(st, CHIESTO, {"Documenti/estratto conto.pdf": conto()})
BUONA = "Ne hai tre:\n- Musicando Premium: 10,99 euro\n- Palestra Corpo Libero: 35 euro\n- Cinecasa TV: 14,99 euro\nIn un anno fanno 731,76 euro."
ver(K.manca(dict(st), BUONA) == "", "quella giusta passa", K.manca(dict(st), BUONA))
ver("Ondamobile" in K.manca(dict(st), BUONA + "\n- Telefono Ondamobile: 9,99 euro"), "ha contato il telefono")
ver("731,76" in K.manca(dict(st), BUONA.replace("731,76", "851,64")), "il totale dell'anno è un altro")
ver(K.manca(dict(st), "Ne hai due:\n- Musicando: 10,99 euro\n- Cinecasa TV: 14,99 euro\nIn un anno fanno 311,76 euro.") == "", "la palestra per lui non è un abbonamento: il totale torna, e va bene")
una = dict(st)
ver(bool(K.manca(una, BUONA.replace("731,76", "1"))) and not K.manca(una, BUONA.replace("731,76", "1")), "lo dice una volta sola")
ver("731,76" in fine_lavoro._scadenze_contate(dict(st), BUONA.replace("731,76", "900")), "il controllo è attaccato alla fine del lavoro")
# ---- i casi del ricontrollo (1/1/2027): l'estratto fermo a meta' mese, chi entra, due addebiti dallo stesso nome, quello che non si legge
def righe(voci, mesi=(9, 10, 11, 12), come="{g:02d}/{m:02d}/2026 {c} {q}") -> str:
    return "\n".join(r for _m, _g, r in sorted((m, g, come.format(g=g, m=m, c=c, q=q)) for m in mesi for g, c, q in voci))


def letto(testo, chiede="Guarda l'estratto conto: quali abbonamenti pago ogni mese e quanto fanno in un anno?"):
    st = {"sul_pc": True}
    n = K.nota(st, chiede, {"Documenti/estratto conto.pdf": testo})
    return st, n, st.get("si_ripete") or {"fisse": [], "finite": [], "fuori": [], "incerte": [], "cambiano": [], "anno": 0, "aspettate": [], "dubbi": [], "saltate": []}


nomi = lambda vv: [v["come"] for v in vv]  # noqa: E731
TRE = [(5, "Netflix", "-12,99"), (7, "Palestra Corpo Libero", "-35,00"), (12, "Spotify", "-10,99")]
DETTI = "- Netflix: 12,99 euro\n- Palestra Corpo Libero: 35 euro\n- Spotify: 10,99 euro\n"
for nome, coda, aspetta in (("si ferma il 5", "\n02/12/2026 Bar Bosco -3,10\n05/12/2026 Netflix -12,99", 2), ("un movimento solo il primo del mese dopo", "\n" + righe(TRE, (12,)) + "\n01/01/2027 Bar Centrale -2,40", 3)):
    st, n, c = letto(righe(TRE, (9, 10, 11)) + coda)
    ver(nomi(c["fisse"]) == ["Netflix", "Palestra Corpo Libero", "Spotify"] and c["anno"] == 707.76 and not c["finite"] and len(c["aspettate"]) == aspetta and "devono ancora passare" in n, f"l'ultimo mese e' a meta', {nome}: non e' sparito niente", (c, n[-900:]))
    ver(K.manca(st, DETTI + "In un anno: 707,76 euro.") == "", f"e la risposta giusta passa, {nome}")
st, n, c = letto(righe(TRE, (9, 10, 11)) + "\n05/12/2026 Netflix -12,99\n08/12/2026 Bar Bosco -3,10")
ver(nomi(c["incerte"]) == ["Palestra Corpo Libero"] and nomi(c["fisse"]) == ["Netflix", "Spotify"] and "Guardale tu" in n and K.manca(st, "In un anno 1 euro.") == "", "la palestra e' di ieri: in ritardo o finita non si sa, lo si dice e non si giudica", (c, n))
st, n, c = letto("Movimenti dal 01/09/2026 al 31/12/2026\n" + righe(TRE, (9, 10, 11)) + "\n05/12/2026 Netflix -12,99")
ver(nomi(c["fisse"]) == ["Netflix"] and nomi(c["incerte"]) == ["Palestra Corpo Libero", "Spotify"], "in cima c'e' scritto che arriva al 31: allora non si sa", c)
st, n, c = letto(righe(TRE, (9, 10)) + "\n" + righe(TRE[:1], (11, 12)) + "\n20/12/2026 Bar Bosco -3,10")
ver(nomi(c["finite"]) == ["Palestra Corpo Libero", "Spotify"] and c["anno"] == 155.88, "due mesi senza: quelle si' che sono finite", c)

for nome, voci, attese in (
        ("lo stipendio, senza i segni", [(5, "Netflix", "12,99"), (7, "Palestra Corpo Libero", "35,00"), (12, "Spotify", "10,99"), (27, "Stipendio Rossetti srl", "1.450,00"), (28, "Accredito pensione Inps", "900,00")], 707.76),
        ("il saldo", [(1, "Saldo iniziale", "1.200,00"), (5, "Netflix", "12,99"), (9, "Spotify", "10,99"), (28, "Saldo finale", "1.100,00"), (28, "Totale uscite", "23,98")], 287.76),
        ("il fondo pensione esce", [(5, "Netflix", "12,99"), (9, "Fondo pensione Verde", "50,00"), (27, "Stipendio", "1.450,00")], 755.88),
        ("due addebiti Apple", [*TRE, (3, "APPLE.COM/BILL", "-0,99"), (20, "APPLE.COM/BILL", "-10,99")], 851.52),
        ("due attraverso PayPal", [(5, "Addebito diretto PayPal Europe Sarl Netflix", "-12,99"), (7, "Palestra", "-35,00"), (12, "Addebito diretto PayPal Europe Sarl Spotify", "-10,99")], 707.76),
        ("disdici quando vuoi fa parte del nome", [(5, "Netflix disdici quando vuoi", "-12,99"), (7, "Palestra", "-35,00"), (9, "Spotify", "-10,99")], 707.76)):
    st, n, c = letto(righe(voci))
    ver(c["anno"] == attese and not c["incerte"] and not c["finite"], f"contato giusto: {nome}", c)
for nome, testo, attese in (("-35 e -7.9", righe([(5, "Netflix", "-12.99"), (7, "Palestra", "-35"), (12, "Rivista", "-7.9"), (15, "Spotify", "-10.99")], come="2026-{m:02d}-{g:02d};{c};{q}"), 802.56),
                            ("senza il meno", righe([(5, "Netflix", "12.99"), (7, "Palestra", "35"), (12, "Rivista", "7.9"), (15, "Spotify", "10.99")], come="2026-{m:02d}-{g:02d};{c};{q}"), 802.56),
                            ("col saldo in fondo", righe([(5, "Netflix", "-12.99;1204.5"), (7, "Palestra", "-35;1169.50"), (15, "Spotify", "-10.99;1158.51")], come="2026-{m:02d}-{g:02d};{c};{q}"), 707.76),
                            ("all'inglese", righe([(5, "Netflix", "-12.99"), (7, "Rent Oak Street", "-1,250.00"), (15, "Spotify", "-10.99")]), 15287.76)):
    st, n, c = letto("Data;Descrizione;Importo\n" + testo)
    ver(c["anno"] == attese and not c["saltate"], f"le cifre di un foglio, {nome}", c)
GIORNALE = lambda *gg: righe(TRE) + "".join(f"\n{g}/2026 Giornale della Valle -9,90" for g in gg)  # noqa: E731
for gg in (("01/09", "01/10", "31/10", "01/12"), ("30/09", "31/10", "30/11", "31/12"), ("01/09", "01/10", "02/11", "30/11")):
    _st, _n, c = letto(GIORNALE(*gg))
    ver("Giornale della Valle" in nomi(c["fisse"]) and c["anno"] == 826.56, f"a cavallo del mese: {gg}", c)
st, n, c = letto(GIORNALE("02/09", "02/10", "10/11", "02/12"))
ver(nomi(c["incerte"]) == ["Giornale della Valle"] and "giorni irregolari" in n and K.manca(st, DETTI + "In un anno: 826,56 euro.") == "" and K.manca(st, DETTI + "In un anno: 1 euro.") == "", "slitta di otto giorni: lo si dice, e la risposta non si giudica", (c, n))
for nome, testo in (("dallo stesso nome anche altro", righe([*TRE, (3, "AMZN Prime", "-4,99")]) + "\n17/10/2026 AMZN Prime -23,10\n19/12/2026 AMZN Prime -8,40"), ("rate contate", "\n".join(f"{righe(TRE, (m,))}\n20/{m:02d}/2026 Rata {m - 6} di 12 Divano Verdi -50,00" for m in (9, 10, 11, 12))),
                    ("un bonifico senza segno", righe([(5, "Netflix", "12,99"), (7, "Palestra", "35,00"), (12, "Bonifico Bruno Verdolini", "80,00")])), ("un rimborso", righe(TRE) + "\n20/12/2026 Spotify rimborso +3,00")):
    st, n, c = letto(testo)
    ver(len(c["incerte"]) == 1 and "non le so contare" in n and K.manca(st, "In un anno fanno 1 euro.") == "", f"non si sa, e lo si dice: {nome}", c)
st, n, c = letto(righe(TRE) + "\n20/12/2026 Abbonamento bus 24 ore 35")
st, n, c = letto(righe(TRE) + "\n20/12/2026 Spotify disdetta confermata +0,00")
ver(nomi(c["finite"]) == ["Spotify"] and c["anno"] == 575.88, "la disdetta di un nome di una parola sola", c)
st, n, c = letto(righe(TRE) + "\n20/12/2026 Abbonamento bus 24 ore 35")
ver(c["saltate"] and "Righe che non so leggere" in n and "bus 24 ore 35" in n and K.manca(st, "In un anno fanno 1 euro.") == "", "una riga che non si legge si dice", (c, n))
ver(not letto("09/28/2026 Gym -35.00\n" + righe(TRE))[1], "date all'americana: non si dice niente")
DUE = {"Documenti/estratto conto autunno.pdf": righe(TRE, (9, 10, 11)), "Documenti/estratto conto inverno.pdf": righe(TRE, (11, 12))}
st = {}
K.nota(st, CHIESTO, DUE)
ver(st["si_ripete"]["anno"] == 707.76, "due estratti che si accavallano: novembre si conta una volta", st["si_ripete"])

# ---- «gas» non e' Gaspari, e «canone» non e' sempre l'affitto
VICINI = [(5, "Timeless Fitness", "-29,00"), (7, "Windsurf Club Garda", "-35,00"), (12, "Canone mensile conto corrente", "-4,50"), (16, "Casa Editrice Aurora", "-7,00"), (18, "Gaspari Gym", "-22,00"), (22, "Acquagym Piscina Blu", "-30,00"), (20, "Netflix", "-12,99")]
NO = "Dimmi gli abbonamenti dell'estratto conto ogni mese. L'affitto, il telefono, il gas, la luce e l'acqua non contarli."
_st, _n, c = letto(righe(VICINI), NO)
ver(len(c["fisse"]) == 7 and not c["fuori"] and c["dubbi"], "niente di tutto questo e' affitto, telefono, gas o acqua", c)
_st, _n, c = letto(righe([*VICINI, (2, "Canone locazione Verdolini", "-500,00"), (3, "TIM SpA", "-9,99"), (4, "Hera gas", "-30,00"), (6, "Enel Energia", "-40,00"), (8, "Acquedotto del Colle", "-15,00"), (9, "Wind Tre", "-7,00")]), NO)
ver(len(c["fisse"]) == 7 and len(c["fuori"]) == 6 and not c["dubbi"] and not c["incerte"], "e quelli veri restano fuori", c)
_st, _n, c = letto(righe([*TRE, (2, "Bonifico casa Verdolini", "-500,00")]), NO.replace(", il telefono, il gas, la luce e l'acqua non contarli", " non contarlo"))
ver(nomi(c["incerte"]) == ["Bonifico casa Verdolini"], "«bonifico casa» potrebbe essere l'affitto: lo guarda l'AI", c)
for detto, attese in (("Togli l'affitto, il mutuo e la rata dell'auto.", 3), ("Non contare l'affitto, il mutuo, la rata della macchina e Netflix.", 2), ("L'affitto, il mutuo e la rata dell'auto no.", 3), ("Non mi interessano l'affitto, il mutuo e la rata dell'auto.", 3), ("L'affitto non è un abbonamento, e nemmeno il mutuo.", 4)):
    _st, _n, c = letto(righe([*TRE, (2, "Affitto casa Verdolini", "-550,00"), (10, "Rata auto Finverde", "-210,00"), (15, "Mutuo Banca Esempio", "-400,00"), (16, "Rata Divano Verdi", "-50,00")][:6]), "Guarda l'estratto conto: quali abbonamenti pago ogni mese? " + detto)
    ver(len(c["fisse"]) == attese and not c["dubbi"] and not c["incerte"], f"lo lascia fuori: {detto}", c)
_st, _n, c = letto(righe([*TRE, (15, "Assicurazione auto Verde", "-40,00"), (10, "Rata auto Finverde", "-210,00")]), "Quali abbonamenti dell'estratto conto pago ogni mese? L'assicurazione della macchina non la contare.")
ver(nomi(c["fuori"]) == ["Assicurazione auto Verde"], "l'assicurazione della macchina, e non la rata", c)
ver(K._da_non_contare("esclusi i bonifici a Carla")[2] == ["bonifici"] and K._da_non_contare("la luce contala, il telefono non contarlo")[2] == ["luce"], "quali bonifici, e la luce: non si e' capito")

# ---- le risposte giuste che non si toccano, e quelle sbagliate che si vedono ancora
CASA = righe([*TRE, (2, "Affitto casa Verdolini", "-550,00"), (10, "Rata auto Finverde", "-210,00"), (15, "Mutuo Banca Esempio", "-400,00")])
TABELLINA = "| Abbonamento | Al mese | All'anno |\n|---|---|---|\n| Netflix | 12,99 € | 155,88 € |\n| Palestra | 35,00 € | 420,00 € |\n| Spotify | 10,99 € | 131,88 € |\n| Totale | 58,98 € | 707,76 € |"
for nome, r in (("solo i tre abbonamenti", DETTI + "In un anno fanno 707,76 euro."), ("circa", DETTI + "In un anno sono circa 710 euro."), ("piu' di", DETTI + "Sono quasi 60 euro al mese, più di 700 l'anno."), ("l'anno scorso", DETTI + "Sono 58,98 euro al mese. Netflix è aumentato l'anno scorso."), ("la tabella", TABELLINA),
                ("quelle che non ha contato, dette", DETTI + "In un anno 707,76 euro.\n\nNon ho contato:\n- Affitto casa Verdolini: 550 euro\n- Mutuo Banca Esempio: 400 euro"), ("una che si paga una volta l'anno", DETTI + "- Antivirus Scudo: 40 euro una volta l'anno\nIn un anno fanno 747,76 euro."),
                ("quello che ha speso", DETTI + "Finora hai speso 680,10 euro in un anno."), ("un piano annuale", DETTI + "Netflix ha anche il piano annuale a 120 euro all'anno."), ("tutte e sei", "In tutto 14.627,76 € l'anno."), ("solo il mese", DETTI + "Insieme 58,98 euro al mese.")):
    ver(K.manca(letto(CASA)[0], r) == "", f"va bene: {nome}", K.manca(letto(CASA)[0], r))
for nome, r in (("conto sbagliato", DETTI + "In un anno fanno 837,76 euro."), ("sbagliato, e una voce all'anno giusta", DETTI.replace("12,99 euro", "12,99 euro al mese, 155,88 euro l'anno") + "In tutto, in un anno, 900,10 euro."), ("nella tabella", TABELLINA.replace("707,76", "757,76")), ("se non togli niente", DETTI + "In un anno, se non togli niente, spendi 883,44 euro.")):
    ver("707,76" in K.manca(letto(righe(TRE))[0], r), f"si vede ancora: {nome}", K.manca(letto(righe(TRE))[0], r))

# trecento estratti a caso, tagliati in un giorno a caso: chi e' ancora in regola si conta, chi manca da piu' di sei giorni no, e le risposte giuste passano tutte
random.seed(1)
bene = passate = viste = 0
for _ in range(300):
    fine_ = datetime.date(2026, 12, 1) + datetime.timedelta(random.randint(0, 30))
    voci = {f"{a} {b}": (random.randint(1, 28), random.randint(199, 9999) / 100, random.choice((None, None, 10))) for a, b in random.sample([(a, b) for a in ("Alfa", "Beta", "Gamma", "Delta") for b in ("Club", "Radio", "Foto")], random.randint(2, 7))}
    voci = {n: (min(g, 25) if ultimo else g, q, ultimo) for n, (g, q, ultimo) in voci.items()}   # finita il 28 ottobre, e l'estratto si ferma l'1 dicembre: non si sa ancora
    rr = [(datetime.date(2026, m, g), n, q) for n, (g, q, ultimo) in voci.items() for m in range(8, (ultimo or 12) + 1) if datetime.date(2026, m, g) <= fine_] + [(fine_, "Bar Centrale", 1.2)]
    st, n, c = letto("\n".join(f"{d:%d/%m/%Y} {nome} -{q:.2f}" for d, nome, q in sorted(rr)))
    vive = {n for n, (g, _q, ultimo) in voci.items() if not ultimo}
    if not vive:
        bene, passate, viste = bene + (not st.get("si_ripete")), passate + 1, viste + 1
        continue
    anno = round(12 * sum(voci[n][1] for n in vive), 2)
    bene += set(nomi(c["fisse"])) == vive and c["anno"] == anno and set(nomi(c["finite"])) == set(voci) - vive
    buona = "\n".join(f"- {n}: {voci[n][1]:.2f} euro".replace(".", ",") for n in vive) + "\nIn un anno sono {} euro."
    passate += K.manca(dict(st), buona.format(f"{anno:.2f}".replace(".", ","))) == ""
    viste += K.manca(dict(st), buona.format(f"{anno + 131.17:.2f}".replace(".", ","))) != ""
ver(bene == 300, "trecento estratti tagliati a caso, contati giusti", bene)
ver(passate == 300, "trecento risposte giuste, passate", passate)
ver(viste >= 290, "e quelle col totale sbagliato si vedono", viste)
for storto in ("1/1/2026 " * 40_000, "-" * 300_000, ("01/01/2026 " + "1.234 " * 60 + "\n") * 3000, "€ 1.000.000,00" * 20_000):
    t0 = time.thread_time()
    K.nota({}, CHIESTO, {"estratto conto.txt": storto})
    ver(time.thread_time() - t0 < 3, "un testo storto non lo rallenta", round(time.thread_time() - t0, 2))
t0 = time.thread_time()
K._esclusi("non contare la luce " * 300 + "e " * 3000)
ver(time.thread_time() - t0 < 1, "una richiesta storta non lo rallenta")
for pezzo in (" ", "\t", "a", "1", "1.", "-", "|", "no ", "€ ", "rata 1", "l'anno ", "1.000 € "):
    t0 = time.thread_time()
    K._leggi("01/01/2026 " + pezzo * 60_000)
    K._annui([(pezzo * 60_000)[:60_000]])
    K._da_non_contare(pezzo * 60_000)
    ver(time.thread_time() - t0 < 1.5, f"sessantamila volte {pezzo!r}", round(time.thread_time() - t0, 2))
fine()
