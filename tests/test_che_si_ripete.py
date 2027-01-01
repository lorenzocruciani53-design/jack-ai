"""«Quali abbonamenti mi scalano tutti i mesi, e in un anno quanto fa? L'affitto e la luce non contarli»: lo conta un programma (app/che_si_ripete.py)."""
import pathlib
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
for storto in ("1/1/2026 " * 40_000, "-" * 300_000, ("01/01/2026 " + "1.234 " * 60 + "\n") * 3000, "€ 1.000.000,00" * 20_000):
    t0 = time.thread_time()
    K.nota({}, CHIESTO, {"estratto conto.txt": storto})
    ver(time.thread_time() - t0 < 3, "un testo storto non lo rallenta", round(time.thread_time() - t0, 2))
t0 = time.thread_time()
K._esclusi("non contare la luce " * 300 + "e " * 3000)
ver(time.thread_time() - t0 < 1, "una richiesta storta non lo rallenta")
fine()
