"""Lo stesso sportello di sportello_mac.py su Linux con GTK 3: calendario, ore e minuti, una data da scrivere, «Salva con nome», «Apri» e messaggi con solo OK.
sportello_linux.py titolo x y colore registro"""
import json
import os
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati, "quando": round(time.time(), 2)}, ensure_ascii=False) + "\n")


w = Gtk.Window(title=titolo)
w.set_default_size(680, 540)
w.move(x, y)
w.connect("destroy", Gtk.main_quit)
posti = Gtk.Fixed()
w.add(posti)


def scritta(testo, xx, yy):
    e = Gtk.Label(label=testo)
    posti.put(e, xx, yy)
    return e


scritta("Nome", 20, 24)
nome = Gtk.Entry(); nome.set_size_request(220, 28); nome.get_accessible().set_name("Nome"); posti.put(nome, 130, 18)
scritta("Scadenza", 20, 64)
scadenza = Gtk.Entry(); scadenza.set_text("24/12/2026"); posti.put(scadenza, 130, 58)
scritta("Ore", 20, 104)
ore = Gtk.SpinButton.new_with_range(0, 23, 1); ore.set_value(9); posti.put(ore, 130, 98)
scritta("Minuti", 20, 144)
minuti = Gtk.SpinButton.new_with_range(0, 59, 1); minuti.set_value(5); posti.put(minuti, 130, 138)
scritta("Reparto", 20, 184)
reparto = Gtk.ComboBoxText(); reparto.get_accessible().set_name("Reparto"); reparto.set_size_request(180, 28); posti.put(reparto, 130, 178)
for r in ("Sala pesi", "Nuoto", "Danza"):
    reparto.append_text(r)
reparto.set_active(0)
newsletter = Gtk.CheckButton(label="Newsletter"); posti.put(newsletter, 20, 224)
scritta("Giorno", 380, 24)
giorno = Gtk.Calendar(); giorno.select_month(11, 2026); giorno.select_day(24); posti.put(giorno, 380, 48)
TESSERE = ("Tessera 118", "Tessera 119", "Tessera 120")
elenco = Gtk.ListStore(str)
for t in TESSERE:
    elenco.append([t])
tessere = Gtk.TreeView(model=elenco, headers_visible=False); tessere.set_size_request(200, 80); posti.put(tessere, 420, 440)
tessere.append_column(Gtk.TreeViewColumn("Tessera", Gtk.CellRendererText(), text=0))
tessere.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)   # se ne possono scegliere tante insieme; la prima lo e' gia'
tessere.get_selection().select_path(0)
esito = scritta("Pronto.", 20, 480)
quanti, visti = [0], {}


def file(salva):
    """La finestra di GTK per scegliere un file, quella di quasi tutti i programmi."""
    d = Gtk.FileChooserDialog(title="Salva con nome" if salva else "Apri", transient_for=w, modal=True, action=Gtk.FileChooserAction.SAVE if salva else Gtk.FileChooserAction.OPEN)
    d.add_buttons("_Annulla", Gtk.ResponseType.CANCEL, "_Salva" if salva else "_Apri", Gtk.ResponseType.ACCEPT)
    d.set_default_response(Gtk.ResponseType.ACCEPT)
    if salva:
        d.set_do_overwrite_confirmation(True)
        d.set_current_name("elenco.txt")
    finisci(d, salva)


def nativa(salva):
    """Quella che decide la scrivania (il portale): un altro programma."""
    d = Gtk.FileChooserNative.new("Salva con nome" if salva else "Apri", w, Gtk.FileChooserAction.SAVE if salva else Gtk.FileChooserAction.OPEN, None, None)
    if salva:
        d.set_do_overwrite_confirmation(True)
        d.set_current_name("elenco.txt")
    finisci(d, salva)


def finisci(d, salva):
    segna("salva" if salva else "apri", v="aperta")

    def risposto(_d, r):
        p = d.get_filename() if r == Gtk.ResponseType.ACCEPT else None
        d.destroy()
        if not p:
            return segna("annullato")
        if salva:
            with open(p, "w", encoding="utf-8") as f:
                f.write("Verdolini, 118\n")
        segna("salvato" if salva else "aperto", v=p)
    d.connect("response", risposto)
    d.show()


def messaggio(testo, sotto, pulsanti, cosa, ferma=False):
    d = Gtk.MessageDialog(transient_for=w, modal=True, message_type=Gtk.MessageType.INFO, text=testo)
    d.format_secondary_text(sotto)
    for i, p in enumerate(pulsanti):
        d.add_button(p, i)
    segna(cosa, v="aperto")

    def risposto(_d, r):
        d.destroy()
        segna(cosa, v=pulsanti[r] if 0 <= r < len(pulsanti) else str(int(r)))
    if ferma:   # come fanno quasi tutti i programmi con GTK 3: finche' la finestrella e' aperta, chi l'ha aperta aspetta
        return risposto(d, d.run())
    d.connect("response", risposto)
    d.show()


def confermato():
    quanti[0] += 1
    esito.set_text(f"Confermato {quanti[0]}")
    segna("confermato", v=quanti[0])


for i, (come, che) in enumerate((("Salva con nome", lambda _b: file(True)), ("Salva una copia", lambda _b: nativa(True)), ("Apri un elenco", lambda _b: file(False)),
                                 ("Allega un file", lambda _b: nativa(False)), ("Controlla", lambda _b: messaggio("Seleziona prima un iscritto.", "Scegline uno dall'elenco e riprova.", ["OK"], "messaggio")),
                                 ("Elimina", lambda _b: messaggio("Vuoi eliminare l'iscritto Verdolini?", "Non si torna indietro.", ["Annulla", "Elimina"], "domanda")),
                                 ("Conferma", lambda _b: confermato()),
                                 ("Verifica", lambda _b: messaggio("Il codice non va bene.", "Deve avere sei cifre.", ["OK"], "messaggio", ferma=True)))):
    b = Gtk.Button(label=come); b.set_size_request(180, 34); b.connect("clicked", che); posti.put(b, 20 + i % 3 * 200, 300 + i // 3 * 50)

menu = Gtk.Menu()
stampa = Gtk.MenuItem(label="Stampa la tessera"); stampa.connect("activate", lambda _v: segna("voce", v="Stampa la tessera")); menu.append(stampa); menu.show_all()
menu.connect("map", lambda _m: segna("menu", v="aperto"))
altro = Gtk.MenuButton(label="Altro", popup=menu)
if os.environ.get("FUMETTO"):   # l'altro modo di fare un menu con GTK 3
    fumetto, stampa = Gtk.Popover(), Gtk.Button(label="Stampa la tessera", visible=True)
    stampa.connect("clicked", lambda _b: segna("voce", v="Stampa la tessera")); fumetto.add(stampa); fumetto.connect("map", lambda _f: segna("menu", v="aperto"))
    altro = Gtk.MenuButton(label="Altro", popover=fumetto)
altro.set_size_request(180, 34); posti.put(altro, 420, 400)


def guarda():
    a, m, g = giorno.get_date()
    for n, v in (("Nome", nome.get_text()), ("Scadenza", scadenza.get_text()), ("Ora", f"{ore.get_value_as_int():02d}:{minuti.get_value_as_int():02d}"), ("Giorno", f"{a:04d}-{m + 1:02d}-{g:02d}"),
                 ("Reparto", reparto.get_active_text()), ("Newsletter", newsletter.get_active()), ("Tessere", ", ".join(TESSERE[p.get_indices()[0]] for p in tessere.get_selection().get_selected_rows()[1]))):
        if v != visti.get(n):
            visti[n] = v
            segna(n, v=v)
    return True


w.show_all()
w.present()
GLib.timeout_add(100, guarda)
GLib.timeout_add(300, lambda: segna("pronta", x=w.get_position()[0], y=w.get_position()[1]))
Gtk.main()
