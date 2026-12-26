"""«Vita (cm)» sta in «Misure», e davanti adesso c'e' «Lavoro» (app/sotto_quale_scheda.py, 26/12/2026). AI finta, programma finto, nomi inventati.

    python tests/test_sotto_quale_scheda.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from richiesta_intera import FATTI, esci, jack, ver, visti  # noqa: E402
from programma_sartoria import CHIESTO, Sartoria  # noqa: E402

from app import sotto_quale_scheda as S  # noqa: E402

DAVANTI, TITOLO = ("pc_finestre", {"porta_davanti": "Sartoria Verdolini - Schede dei lavori"}), "Sartoria Verdolini - Schede dei lavori"
UNA = "Nel programma della sartoria la vita di Berta Colli è 78, non 80: correggila e registra."
clic = lambda nome, **a: ("pc_clicca_elemento", {"nome": nome, **a})  # noqa: E731
scrivi = lambda nome, testo, **a: ("pc_scrivi_testo", {"nome": nome, "testo": testo, "sostituisci": True, **a})  # noqa: E731


def prova(chiesto, *mosse, **come):
    FATTI.clear()
    p = Sartoria(**come)
    r, v = jack(p, chiesto, *([m] if isinstance(m, tuple) else m for m in (DAVANTI, *mosse)))
    return p, r, visti(v)


# ---- 1. dalle mosse vere dell'AI: ha visto «Misure», poi si e' aperta «Lavoro», e «Vita (cm)» li' non c'e'
p, r, v = prova(UNA, clic("Misure"), clic("Lavoro"), scrivi("Vita (cm)", "78"), clic("Registra"), "Fatto: la vita di Berta Colli adesso è 78.", linguetta="Cliente")
ver(("scrive", "Vita (cm)", "78", "Berta Colli") in FATTI and p.s[0][2] == "78", "riapre «Misure» e scrive dov'è giusto", (FATTI, p.s[0]))
ver(any("Sta sotto la linguetta «Misure»: l'ho riaperta io" in x for x in v) and not any("non c'e' in questa finestra" in x for x in v), "lo dice all'AI, senza errori", v[-3:])
p, r, v = prova(UNA, clic("Misure"), clic("Lavoro"), scrivi("campo di testo: Vita (cm)", "78", numero=2), clic("Registra"), "Fatto: la vita di Berta Colli adesso è 78.", linguetta="Cliente")
ver(p.s[0][2] == "78" and p.s[0][1] == "Tailleur", "col numero dell'altra linguetta: vale il nome", p.s[0])
p, r, v = prova(UNA, clic("Misure"), clic("Lavoro"), clic("Vita"), scrivi("Vita (cm)", "78"), clic("Registra"), "Fatto: la vita di Berta Colli adesso è 78.", linguetta="Cliente")
ver(p.s[0][2] == "78" and p.l == "Misure", "«Vita» è «Vita (cm)»", (p.s[0], p.l))
p, r, v = prova(UNA, clic("Misure"), clic("Lavoro"), ("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Vita (cm)", "testo": "78", "sostituisci": True}, {"fai": "clicca", "nome": "Registra"}]}),
                "Fatto: la vita di Berta Colli adesso è 78.", linguetta="Cliente")
ver(p.s[0][2] == "78", "anche dentro una fila di gesti", (p.s[0], v[-2:]))

# ---- 2. il programma aperto preso per un file
p, r, v = prova(UNA, clic("Misure"), ("pc_file_cambia", {"azione": "cambia_testo", "file": [TITOLO], "cerca": "Vita (cm) contiene 80", "testo": "Vita (cm) 78"}), clic("Registra"), "Fatto: la vita di Berta Colli adesso è 78.", linguetta="Cliente")
ver(p.s[0][2] == "78" and p.l == "Misure", "«cambia_testo» sul programma aperto: scrive nel campo", (p.s[0], v[-3:]))
ver(any("e' un programma aperto, non un file: ho scritto io «78» in «Vita (cm)»" in x for x in v), "e lo dice", v[-3:])
p, r, v = prova(CHIESTO, clic("Misure"), ("pc_file_cambia", {"azione": "cambia_testo", "file": [TITOLO], "cerca": "Vita (cm) contiene 80", "testo": "Vita (cm) 78"}), "Mi fermo.", linguetta="Cliente")
ver(p.s[0][2] == "80" and not any(x[0] == "scrive" and x[1] == "Vita (cm)" and x[3] == "Berta Colli" for x in FATTI), "nella scheda di un'altra persona non scrive nemmeno così", (FATTI, p.s[0]))

# ---- una console che si apre e si richiude da sola: non ha toccato niente, e la finestra giusta e' di nuovo davanti
class Disturbata(Sartoria):
    volte = 0

    def fai(self, azione, a):
        if azione == "schermo_scrivi_testo" and not self.volte:
            self.volte += 1
            return f"Errore: Non ho toccato niente: davanti adesso c'e' «C:\\Windows\\system32\\wsl.exe», non piu' «{TITOLO}» (si e' aperta da sola). Decidi da quello che c'e' adesso:\n\n{self.pagina()}"
        return super().fai(azione, a)


FATTI.clear()
p = Disturbata(linguetta="Misure")
r, v = jack(p, UNA, [DAVANTI], [("pc_passi", {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Vita (cm)", "testo": "78", "sostituisci": True}, {"fai": "clicca", "nome": "Registra"}]})], "Fatto: la vita di Berta Colli adesso è 78.")
ver(p.s[0][2] == "78" and p.volte == 1, "una finestra che si apre e si richiude non ferma la fila", (p.s[0], visti(v)[-1:]))
ALTRA = f"Errore: Non ho toccato niente: davanti adesso c'e' «Vuoi salvare?», non piu' «{TITOLO}» (si e' aperta da sola). Decidi da quello che c'e' adesso:\n\nAdesso, finestra «Vuoi salvare?» (usa questi numeri):\n1. pulsante: Sì"
ver(not S.tornata(ALTRA) and not S.tornata(None) and not S.tornata("x" * 90_000), "se resta davanti l'altra non si rifa' niente")

# ---- 3. quello che non deve succedere
ST = lambda: {"pc_id": "p1", "titoli_pc": [TITOLO], "elenco_davanti": ("schermo", "p1", ""), "sotto_schede": {TITOLO: {"Misure": {"vita (cm)", "registra"}, "Cliente": {"nome", "telefono", "registra"}}},  # noqa: E731
              "elenchi_pc": {("schermo", "p1", ""): {1: ("campo di testo", "Capo", "Tailleur"), 2: ("scheda", "Cliente", ""), 3: ("scheda", "Misure", ""), 4: ("scheda", "Lavoro", "aperta"), 5: ("pulsante", "Registra", "")}}}
ver(S.dove(ST(), "pc_clicca_elemento", {"nome": "Vita (cm)"}) == ("Misure", 3), "sa dove sta", S.dove(ST(), "pc_clicca_elemento", {"nome": "Vita (cm)"}))
for a, perche in (({"nome": "Registra"}, "c'è anche qui"), ({"nome": "Sconto"}, "non l'ha mai visto"), ({"nome": "Capo"}, "è qui davanti"), ({"nome": ""}, "non dice niente"), ({"numero": 3}, "solo il numero"), ({"nome": "Vita (cm)", "x": 3, "y": 4}, "un punto")):
    ver(S.dove(ST(), "pc_clicca_elemento", a) == ("", 0), f"non apre niente: {perche}", S.dove(ST(), "pc_clicca_elemento", a))
altro = ST()
altro["titoli_pc"] = ["Un altro programma"]
ver(S.dove(altro, "pc_clicca_elemento", {"nome": "Vita (cm)"}) == ("", 0), "quello visto in un'altra finestra non conta")
due = ST()
due["sotto_schede"][TITOLO]["Cliente"].add("vita (cm)")
ver(S.dove(due, "pc_clicca_elemento", {"nome": "Vita (cm)"}) == ("", 0), "sta sotto due linguette: non sceglie lui")
for a in (None, {}, {"azione": "cambia_testo"}, {"azione": "cambia_testo", "testo": 5}, {"azione": "cambia_testo", "testo": "x" * 9000}, {"azione": "sposta", "testo": "Capo giacca"}):
    ver(S.da_un_file(ST(), "pc_file_cambia", a) is None, f"non è una scrittura: {str(a)[:60]}", S.da_un_file(ST(), "pc_file_cambia", a))
ver(S.da_un_file(ST(), "pc_file_cambia", {"azione": "cambia_testo", "testo": "Capo: Giacca"}) == ("pc_scrivi_testo", {"nome": "Capo", "testo": "Giacca", "sostituisci": True}), "«Capo: Giacca»")
esci()
