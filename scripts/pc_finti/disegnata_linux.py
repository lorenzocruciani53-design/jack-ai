"""Come disegnata.ps1, su Linux: un programma che si disegna tutto da solo e non dice i nomi dei suoi pulsanti (tkinter: non ha l'accessibilita').
disegnata_linux.py titolo x y colore registro"""
import json
import sys
import tkinter as tk

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]
VOCI = {"Nuova partita": 60, "Carica partita": 140, "Opzioni": 220}


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


w = tk.Tk(className="Giochino")
w.title(titolo)
w.geometry(f"560x350+{x}+{y}")
tela = tk.Canvas(w, bg="#171C3D", highlightthickness=0)
tela.pack(fill="both", expand=True)
for nome, alto in VOCI.items():
    tela.create_rectangle(120, alto, 420, alto + 56, fill="#4682B5", outline="")
    tela.create_text(150, alto + 28, text=nome, anchor="w", fill="white", font=("DejaVu Sans", 18))


def giu(e):
    segna("premuto", v=next((n for n, alto in VOCI.items() if 120 <= e.x <= 420 and alto <= e.y <= alto + 56), ""), x=e.x, y=e.y)


tela.bind("<Button-1>", giu)
w.after(400, lambda: segna("pronta", x=x, y=y))
w.mainloop()
