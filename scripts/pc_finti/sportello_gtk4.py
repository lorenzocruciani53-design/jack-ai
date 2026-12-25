"""Lo stesso sportello di sportello_linux.py con GTK 4, quello dei programmi nuovi di GNOME.   sportello_gtk4.py titolo x y colore registro"""
import json
import sys
import time

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

titolo, registro = sys.argv[1], sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati, "quando": round(time.time(), 2)}, ensure_ascii=False) + "\n")


def costruisci(app):
    w = Gtk.ApplicationWindow(application=app, title=titolo, default_width=680, default_height=560)
    griglia = Gtk.Grid(row_spacing=8, column_spacing=12, margin_top=16, margin_start=16, margin_end=16)
    w.set_child(griglia)
    campi = {}
    for i, n in enumerate(("Nome", "Scadenza", "Ore", "Minuti")):
        griglia.attach(Gtk.Label(label=n, xalign=0), 0, i, 1, 1)
        c = campi[n] = Gtk.Entry() if i < 2 else Gtk.SpinButton.new_with_range(0, 23 if n == "Ore" else 59, 1)
        griglia.attach(c, 1, i, 1, 1)
    campi["Scadenza"].set_text("24/12/2026"); campi["Ore"].set_value(9); campi["Minuti"].set_value(5)
    griglia.attach(Gtk.Label(label="Giorno", xalign=0), 2, 0, 1, 1)
    giorno = Gtk.Calendar()
    giorno.select_day(GLib.DateTime.new_local(2026, 12, 24, 0, 0, 0))
    griglia.attach(giorno, 2, 1, 1, 5)
    newsletter = Gtk.CheckButton(label="Newsletter")
    griglia.attach(newsletter, 0, 6, 2, 1)
    tessere = Gtk.ListBox(selection_mode=Gtk.SelectionMode.MULTIPLE)   # se ne possono scegliere tante insieme; la prima lo e' gia'
    for t in ("Tessera 118", "Tessera 119", "Tessera 120"):
        tessere.append(Gtk.Label(label=t, xalign=0))
    tessere.select_row(tessere.get_row_at_index(0))
    griglia.attach(tessere, 2, 10, 1, 1)
    esito, quanti, visti = Gtk.Label(label="Pronto.", xalign=0), [0], {}
    griglia.attach(esito, 0, 9, 3, 1)

    def file(salva):
        d = Gtk.FileDialog(title="Salva con nome" if salva else "Apri", modal=True)
        segna("salva" if salva else "apri", v="aperta")

        def risposto(chi, r):
            try:
                p = (chi.save_finish(r) if salva else chi.open_finish(r)).get_path()
            except GLib.Error:
                return segna("annullato")
            if salva:
                with open(p, "w", encoding="utf-8") as f:
                    f.write("Verdolini, 118\n")
            segna("salvato" if salva else "aperto", v=p)
        if salva:
            d.set_initial_name("elenco.txt")
            d.save(w, None, risposto)
        else:
            d.open(w, None, risposto)

    def messaggio(testo, sotto, pulsanti, cosa):
        d = Gtk.AlertDialog(message=testo, detail=sotto, buttons=pulsanti, modal=True)
        segna(cosa, v="aperto")

        def risposto(chi, r):
            try:
                segna(cosa, v=pulsanti[chi.choose_finish(r)])
            except GLib.Error:
                segna(cosa, v="chiuso")
        d.choose(w, None, risposto)

    def confermato():
        quanti[0] += 1
        esito.set_text(f"Confermato {quanti[0]}")
        segna("confermato", v=quanti[0])

    for i, (come, che) in enumerate((("Salva con nome", lambda _b: file(True)), ("Apri un elenco", lambda _b: file(False)),
                                     ("Controlla", lambda _b: messaggio("Seleziona prima un iscritto.", "Scegline uno dall'elenco e riprova.", ["OK"], "messaggio")),
                                     ("Elimina", lambda _b: messaggio("Vuoi eliminare l'iscritto Verdolini?", "Non si torna indietro.", ["Annulla", "Elimina"], "domanda")),
                                     ("Conferma", lambda _b: confermato()))):
        b = Gtk.Button(label=come); b.connect("clicked", che); griglia.attach(b, i % 3, 7 + i // 3, 1, 1)

    stampa = Gtk.Button(label="Stampa la tessera")
    tendina = Gtk.Popover(child=stampa)
    stampa.connect("clicked", lambda _b: (segna("voce", v="Stampa la tessera"), tendina.popdown()))
    tendina.connect("map", lambda _p: segna("menu", v="aperto"))
    griglia.attach(Gtk.MenuButton(label="Altro", popover=tendina), 2, 8, 1, 1)

    def guarda():
        for n, v in (("Nome", campi["Nome"].get_text()), ("Scadenza", campi["Scadenza"].get_text()), ("Ora", f"{campi['Ore'].get_value_as_int():02d}:{campi['Minuti'].get_value_as_int():02d}"),
                     ("Giorno", giorno.get_date().format("%Y-%m-%d")), ("Newsletter", newsletter.get_active()), ("Tessere", ", ".join(r.get_child().get_text() for r in tessere.get_selected_rows()))):
            if v != visti.get(n):
                visti[n] = v
                segna(n, v=v)
        return True
    w.present()
    GLib.timeout_add(100, guarda)
    GLib.timeout_add(500, lambda: segna("pronta"))


app = Gtk.Application(application_id="it.verdolini.sportello", flags=Gio.ApplicationFlags.NON_UNIQUE)
app.connect("activate", costruisci)
app.run([])
