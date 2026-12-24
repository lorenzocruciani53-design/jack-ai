"""La finestra di prova su Linux (GTK 3): scrive in un file tutto quello che le succede DAVVERO (non quello che dice Jack).
finestra_linux.py titolo x y colore registro"""
import json
import os
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")  # dove c'e' anche GTK 4 prenderebbe quello
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

titolo, x, y, colore, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].lstrip("#"), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


w = Gtk.Window(title=titolo)
w.set_default_size(620, 440)
w.move(x, y)
w.connect("destroy", Gtk.main_quit)
posti = Gtk.Fixed()
w.add(posti)

campo = Gtk.TextView()
campo.get_accessible().set_name("Nome")
testi = campo.get_buffer()
testi.connect("changed", lambda b: segna("testo", v=b.get_text(b.get_start_iter(), b.get_end_iter(), True)))
riquadro = Gtk.ScrolledWindow()
riquadro.set_size_request(380, 60)
riquadro.add(campo)
posti.put(riquadro, 20, 20)

clic = [0]


def conta(_b):
    clic[0] += 1
    segna("conta", v=clic[0])


b = Gtk.Button(label=os.environ.get("PULSANTE") or "Conta")
b.set_size_request(140, 50)
b.connect("clicked", conta)
posti.put(b, 430, 20)

tela = Gtk.DrawingArea()
tela.set_size_request(380, 160)
tela.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
NOMI = {1: "Left", 2: "Middle", 3: "Right"}
ultimo = [0, 0]


def giu(_t, e):
    if e.type != Gdk.EventType.BUTTON_PRESS:
        return True
    ultimo[1] = ultimo[1] + 1 if e.time - ultimo[0] < 400 else 1
    ultimo[0] = e.time
    segna("giu", x=round(e.x), y=round(e.y), t=NOMI.get(e.button), n=ultimo[1])
    return True


def dipingi(_t, c):
    c.set_source_rgb(*(int(colore[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    c.paint()


tela.connect("button-press-event", giu)
tela.connect("button-release-event", lambda _t, e: segna("su", x=round(e.x), y=round(e.y)))
tela.connect("draw", dipingi)
posti.put(tela, 20, 100)

elenco = Gtk.TextView(editable=False)
elenco.get_buffer().set_text("\n".join(f"riga {i}" for i in range(1, 201)))
lista = Gtk.ScrolledWindow()
lista.set_size_request(140, 160)
lista.add(elenco)
lista.get_vadjustment().connect("value-changed", lambda a: segna("scorso", v=round(a.get_value())))
posti.put(lista, 430, 100)
posti.put(Gtk.Label(label="Finestra di prova"), 20, 300)
if os.environ.get("SEGRETA"):  # un campo password (guardia.py)
    segreta = Gtk.Entry(visibility=False)
    segreta.get_accessible().set_name("Password")
    segreta.set_size_request(380, 30)
    segreta.connect("changed", lambda e: segna("segreta", v=len(e.get_text())))
    posti.put(segreta, 20, 330)
w.show_all()
w.present()
GLib.timeout_add(300, lambda: segna("pronta", x=w.get_position()[0], y=w.get_position()[1], dpi=w.get_scale_factor()))
Gtk.main()
