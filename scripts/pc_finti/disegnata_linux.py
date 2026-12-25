"""Come disegnata.ps1, su Linux: un programma che si disegna tutto da solo e non dice i nomi dei suoi pulsanti e dei suoi campi (tkinter: non ha l'accessibilita').
disegnata_linux.py titolo x y colore registro"""
import json
import os
import sys
import tkinter as tk

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]
VOCI = {"Nuova partita": (120, 60, 300, 56), "Carica partita": (120, 140, 300, 56), "Opzioni": (120, 220, 300, 56), "Invia richiesta": (40, 410, 210, 44), "Paga ora": (300, 410, 170, 44)}
CAMPI = {"Giocatore": 304, "Codice": 350}
RIGHE = []   # con DISEGNA=elenco: una rubrica, con le righe che si scelgono
if os.environ.get("DISEGNA") == "elenco":
    VOCI, CAMPI = {"Nuovo": (20, 400, 130, 44), "Modifica": (170, 400, 150, 44)}, {}
    RIGHE = [("Alba Serra", "333 5550118", "Orvieto"), ("Anna Verdi", "333 5550126", "Terni"), ("Anna Verdolini", "333 5550101", "Viterbo"), ("Bruno Costa", "0761 555010", "Viterbo"), ("Carla Longo", "333 5550133", "Rieti")]
dentro, stato = dict.fromkeys(CAMPI, ""), {"preso": "", "scelta": -1}


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


w = tk.Tk(className="Giochino")
w.title(titolo)
w.geometry(f"560x480+{x}+{y}")
tela = tk.Canvas(w, bg="#171C3D", highlightthickness=0)
tela.pack(fill="both", expand=True)


def disegna():
    tela.delete("all")
    if RIGHE:
        tela.create_rectangle(10, 40, 530, 370, fill="white", outline="")
        tela.create_rectangle(11, 41, 529, 71, fill="#DCDCDC", outline="")
    for k, riga in enumerate([("Nome", "Telefono", "Paese"), *RIGHE] if RIGHE else [], -1):
        y, scelta = 71 + 30 * k, 0 <= k == stato["scelta"]
        if scelta:
            tela.create_rectangle(11, y, 529, y + 30, fill="#1E90FF", outline="")
        for a, t in zip((20, 220, 390), riga):
            tela.create_text(a, y + 15, text=t, anchor="w", fill="white" if scelta else "black", font=("DejaVu Sans", 12))
    for nome, (a, b, largo, alto) in VOCI.items():
        tela.create_rectangle(a, b, a + largo, b + alto, fill="#4682B5", outline="")
        tela.create_text(a + 30, b + alto // 2, text=nome, anchor="w", fill="white", font=("DejaVu Sans", 18 if alto > 50 else 14))
    for nome, b in CAMPI.items():
        tela.create_text(40, b + 15, text=nome, anchor="w", fill="white", font=("DejaVu Sans", 12))
        tela.create_rectangle(170, b, 470, b + 30, fill="white", outline="#8090A0")
        scritta = tela.create_text(178, b + 15, text=dentro[nome], anchor="w", fill="black", font=("DejaVu Sans", 12))
        if nome == stato["preso"]:
            fine = tela.bbox(scritta)[2] if dentro[nome] else 178
            tela.create_line(fine, b + 5, fine, b + 26, fill="black")


def giu(e):
    if RIGHE and 71 <= e.y < 71 + 30 * len(RIGHE) and 11 <= e.x <= 529:
        stato["scelta"] = (e.y - 71) // 30
        segna("riga", v=RIGHE[stato["scelta"]][0])
    stato["preso"] = next((n for n, b in CAMPI.items() if 170 <= e.x <= 470 and b <= e.y <= b + 30), "")
    disegna()
    segna("premuto", v=next((n for n, (a, b, largo, alto) in VOCI.items() if a <= e.x <= a + largo and b <= e.y <= b + alto), ""), x=e.x, y=e.y)


def tasto(e):
    n = stato["preso"]
    if n and (e.keysym == "BackSpace" or e.char and e.char.isprintable()):
        dentro[n] = dentro[n][:-1] if e.keysym == "BackSpace" else dentro[n] + e.char
        disegna()
        segna("scritto", campo=n, v=dentro[n])


disegna()
tela.bind("<Button-1>", giu)
w.bind("<Key>", tasto)
w.after(400, lambda: segna("pronta", x=x, y=y))
w.mainloop()
