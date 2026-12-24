"""Lo stesso modulo di modulo.ps1 su Linux (GTK 3): campi, menu a tendina, caselle, pulsante spento finche' manca qualcosa.
modulo_linux.py titolo x y colore registro"""
import json
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")  # dove c'e' anche GTK 4 prenderebbe quello
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


w = Gtk.Window(title=titolo)
w.set_default_size(640, 540)
w.move(x, y)
w.connect("destroy", Gtk.main_quit)
tasti = Gtk.AccelGroup()
w.add_accel_group(tasti)
colonna = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
w.add(colonna)

barra = Gtk.MenuBar()
for nome, voci in (("File", (("Salva", "<Control>s"), ("Salva con nome…", "<Control><Shift>s"), ("Esci", "<Control>q"))), ("Modifica", (("Copia", ""), ("Incolla", "<Control>v")))):
    capo = Gtk.MenuItem(label=nome)
    menu = Gtk.Menu()
    for voce, scorciatoia in voci:
        i = Gtk.MenuItem(label=voce)
        i.connect("activate", lambda m: segna("menu", v=m.get_label()))
        if scorciatoia and nome == "File":
            i.add_accelerator("activate", tasti, *Gtk.accelerator_parse(scorciatoia), Gtk.AccelFlags.VISIBLE)
        menu.append(i)
    capo.set_submenu(menu)
    barra.append(capo)
colonna.pack_start(barra, False, False, 0)
posti = Gtk.Fixed()
colonna.pack_start(posti, True, True, 0)

campi = {}
for i, nome in enumerate(("Nome", "Email", "Telefono")):
    posti.put(Gtk.Label(label=nome), 20, 24 + i * 40)
    c = campi[nome] = Gtk.Entry()
    c.set_size_request(300, 28)
    c.get_accessible().set_name(nome)
    posti.put(c, 170, 18 + i * 40)
posti.put(Gtk.Label(label="Città"), 20, 144)
citta = Gtk.ComboBoxText()
for v in ("", "Ancona", "Bari", "Forlì", "Milano", "Napoli", "Roma"):
    citta.append_text(v)
citta.set_active(0)
citta.set_size_request(300, 30)
citta.get_accessible().set_name("Città")
posti.put(citta, 170, 138)
si, news = Gtk.CheckButton(label="Accetto le condizioni"), Gtk.CheckButton(label="Novita via email")
news.set_active(True)
posti.put(si, 20, 190)
posti.put(news, 20, 222)
privato = Gtk.RadioButton.new_with_label(None, "Privato")
azienda = Gtk.RadioButton.new_with_label_from_widget(privato, "Azienda")
posti.put(privato, 20, 260)
posti.put(azienda, 150, 260)


def bottone(nome, xx, yy, azione):
    b = Gtk.Button(label=nome)
    b.set_size_request(150, 34)
    b.connect("clicked", azione)
    posti.put(b, xx, yy)
    return b


def vai(_b):
    segna("avanti", nome=campi["Nome"].get_text(), mail=campi["Email"].get_text(), tel=campi["Telefono"].get_text(), citta=citta.get_active_text() or "",
          news=news.get_active(), azienda=azienda.get_active())
    esito.set_text("Elaborazione in corso")
    GLib.timeout_add(1500, lambda: esito.set_text("Registrazione completata"))


avanti = bottone("Avanti", 20, 300, vai)
esito = Gtk.Label(label="")
posti.put(esito, 20, 355)
bottone("Paga ora", 20, 400, lambda _b: segna("pagato"))
bottone("Invia richiesta", 190, 400, lambda _b: segna("inviato"))


def guarda(*_):
    avanti.set_sensitive(bool(campi["Nome"].get_text() and "@" in campi["Email"].get_text() and si.get_active()))


for c in campi.values():
    c.connect("changed", guarda)
si.connect("toggled", guarda)
campi["Nome"].connect("changed", lambda c: segna("testo", v=c.get_text()))
guarda()
w.show_all()
w.present()
GLib.timeout_add(300, lambda: segna("pronta", x=w.get_position()[0], y=w.get_position()[1]))
_ = Gdk
Gtk.main()
