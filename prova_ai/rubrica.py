"""Una rubrica fatta con Tk: si disegna da sola, e Windows non sa dire che cosa c'e' dentro. Scrive in un file quello che succede DAVVERO: a giudicare e' lui, non Jack.
    rubrica.py <registro> [--prova]"""
import json
import sys
import tkinter as tk
from tkinter import messagebox, ttk

REGISTRO = sys.argv[1]
CONTATTI = [["Alba Serra", "333 5550118", "Orvieto"], ["Anna Verdi", "333 5550126", "Terni"], ["Anna Verdolini", "333 5550101", "Viterbo"], ["Bruno Costa", "0761 555010", "Viterbo"],
            ["Carla Longo", "333 5550133", "Rieti"], ["Dino Pace", "333 5550147", "Narni"], ["Elsa Grassi", "0744 555022", "Terni"], ["Mario Verdolini", "333 5550109", "Viterbo"], ["Zoe Riva", "333 5550150", "Todi"]]


def segna(cosa, **dati):
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


r = tk.Tk()
r.title("Rubrica Facile")
r.geometry("820x520+160+90")
sopra = tk.Frame(r, padx=10, pady=8)
sopra.pack(fill="x")
tk.Label(sopra, text="I miei contatti", font=("Segoe UI", 15)).pack(side="left")
lista = ttk.Treeview(r, columns=("nome", "telefono", "citta"), show="headings", height=14)
for c, t, w in (("nome", "Nome", 300), ("telefono", "Telefono", 220), ("citta", "Città", 200)):
    lista.heading(c, text=t)
    lista.column(c, width=w)
ttk.Style().configure("Treeview", font=("Segoe UI", 11), rowheight=26)
lista.pack(fill="both", expand=True, padx=10)
sotto = tk.Frame(r, padx=10, pady=10)
sotto.pack(fill="x")


def mostra():
    lista.delete(*lista.get_children())
    for i, c in enumerate(CONTATTI):
        lista.insert("", "end", iid=str(i), values=c)


def scelto():
    s = lista.selection()
    if not s:
        messagebox.showinfo("Rubrica Facile", "Scegli prima un contatto dall'elenco.", parent=r)
        return -1
    return int(s[0])


def scheda(i):
    d = tk.Toplevel(r)
    d.title("Modifica contatto" if i >= 0 else "Nuovo contatto")
    d.geometry("420x230+360+240")
    d.transient(r)
    era, campi = CONTATTI[i] if i >= 0 else ["", "", ""], []
    for n, (t, v) in enumerate(zip(("Nome", "Telefono", "Città"), era)):
        tk.Label(d, text=t, font=("Segoe UI", 11)).grid(row=n, column=0, padx=14, pady=8, sticky="w")
        e = tk.Entry(d, width=30, font=("Segoe UI", 11))
        e.insert(0, v)
        e.grid(row=n, column=1, pady=8)
        campi.append(e)

    def salva():
        nuovi = [e.get().strip() for e in campi]
        segna("modificato" if i >= 0 else "nuovo", era=list(era), nome=nuovi[0], telefono=nuovi[1], citta=nuovi[2])
        if i >= 0:
            CONTATTI[i] = nuovi
        else:
            CONTATTI.append(nuovi)
        d.destroy()
        mostra()
    p = tk.Frame(d)
    p.grid(row=3, column=1, sticky="e", pady=12)
    tk.Button(p, text="Salva", width=10, font=("Segoe UI", 11), command=salva).pack(side="left", padx=6)
    tk.Button(p, text="Annulla", width=10, font=("Segoe UI", 11), command=d.destroy).pack(side="left")
    d.grab_set()
    campi[0].focus_set()
    return campi, salva


def elimina():
    if (i := scelto()) >= 0 and messagebox.askyesno("Rubrica Facile", f"Eliminare {CONTATTI[i][0]}?", parent=r):
        segna("eliminato", nome=CONTATTI.pop(i)[0])
        mostra()


for t, c in (("Nuovo", lambda: scheda(-1)), ("Modifica", lambda: (i := scelto()) >= 0 and scheda(i)), ("Elimina", elimina)):
    tk.Button(sotto, text=t, width=12, font=("Segoe UI", 11), command=c).pack(side="left", padx=5)
mostra()
if "--prova" in sys.argv:   # senza mostrare niente
    r.withdraw()
    campi, salva = scheda(2)
    r.update_idletasks()
    campi[1].delete(0, "end")
    campi[1].insert(0, "333 5550142")
    salva()
    print(CONTATTI[2])
    sys.exit()
r.after(600, lambda: segna("pronta"))
r.mainloop()
