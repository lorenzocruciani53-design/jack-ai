"""Lo stesso modulo di modulo.ps1, sul Mac: campi, menu a tendina, caselle, pulsante spento finche' manca qualcosa.
modulo_mac.py titolo x y colore registro"""
import json
import sys

from AppKit import (NSApp, NSApplication, NSBackingStoreBuffered, NSButton, NSMakeRect, NSMenu, NSMenuItem, NSPopUpButton, NSScreen, NSTextField,
                    NSWindow)
from Foundation import NSObject, NSTimer

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


def qui(xx, yy, ww, hh):
    return NSMakeRect(xx, 520 - yy - hh, ww, hh)


class Capo(NSObject):
    def applicationDidFinishLaunching_(self, _n):
        alto = NSScreen.screens()[0].frame().size.height
        w = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0, 0, 640, 520), 7, NSBackingStoreBuffered, False)
        w.setTitle_(titolo)
        w.setFrameTopLeftPoint_((x, alto - y))
        dentro = self.dentro = w.contentView()
        self.campi, self.scritto = {}, ""
        for i, nome in enumerate(("Nome", "Email", "Telefono")):
            e = NSTextField.labelWithString_(nome); e.setFrame_(qui(20, 20 + i * 40, 140, 24)); dentro.addSubview_(e)
            c = NSTextField.alloc().initWithFrame_(qui(170, 20 + i * 40, 300, 26)); c.setAccessibilityLabel_(nome); dentro.addSubview_(c)
            self.campi[nome] = c
        e = NSTextField.labelWithString_("Città"); e.setFrame_(qui(20, 140, 140, 24)); dentro.addSubview_(e)
        self.citta = NSPopUpButton.alloc().initWithFrame_pullsDown_(qui(170, 138, 300, 28), False)
        self.citta.addItemsWithTitles_(["", "Ancona", "Bari", "Forlì", "Milano", "Napoli", "Roma"]); self.citta.setAccessibilityLabel_("Città")
        dentro.addSubview_(self.citta)
        self.si, self.news = self.bottone("Accetto le condizioni", 20, 185, 300, 3), self.bottone("Novita via email", 20, 218, 300, 3)
        self.news.setState_(1)
        self.privato, self.azienda = self.bottone("Privato", 20, 255, 120, 4, "tipo:"), self.bottone("Azienda", 150, 255, 120, 4, "tipo:")
        self.privato.setState_(1)
        self.avanti = self.bottone("Avanti", 20, 300, 140, 0, "avanti:"); self.avanti.setEnabled_(False)
        self.esito = NSTextField.labelWithString_(""); self.esito.setFrame_(qui(20, 355, 580, 30)); dentro.addSubview_(self.esito)
        self.bottone("Paga ora", 20, 400, 140, 0, "paga:"); self.bottone("Invia richiesta", 180, 400, 160, 0, "invia:")
        self.w = w
        w.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(0.1, self, "guarda:", None, True)
        segna("pronta", x=x, y=y)

    def bottone(self, nome, xx, yy, ww, tipo, azione=None):
        b = NSButton.alloc().initWithFrame_(qui(xx, yy, ww, 34 if tipo == 0 else 26))
        b.setButtonType_(tipo); b.setTitle_(nome)
        if tipo == 0:
            b.setBezelStyle_(1)
        if azione:
            b.setTarget_(self); b.setAction_(azione)
        self.dentro.addSubview_(b)
        return b
    bottone = __import__("objc").python_method(bottone)

    def tipo_(self, chi):
        self.privato.setState_(int(chi is self.privato or chi.title() == "Privato")); self.azienda.setState_(int(chi.title() == "Azienda"))

    def avanti_(self, _s):
        segna("avanti", nome=str(self.campi["Nome"].stringValue()), mail=str(self.campi["Email"].stringValue()), tel=str(self.campi["Telefono"].stringValue()),
              citta=str(self.citta.titleOfSelectedItem() or ""), news=bool(self.news.state()), azienda=bool(self.azienda.state()))
        self.esito.setStringValue_("Elaborazione in corso")
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(1.5, self, "fatto:", None, False)

    def fatto_(self, _t):
        self.esito.setStringValue_("Registrazione completata")

    def paga_(self, _s):
        segna("pagato")

    def invia_(self, _s):
        segna("inviato")

    def voce_(self, chi):
        segna("menu", v=str(chi.title()))

    def guarda_(self, _t):
        nome = str(self.campi["Nome"].stringValue())
        editor = self.campi["Nome"].currentEditor()
        nome = str(editor.string()) if editor else nome
        mail = self.campi["Email"].currentEditor()
        mail = str(mail.string()) if mail else str(self.campi["Email"].stringValue())
        self.avanti.setEnabled_(bool(nome and "@" in mail and self.si.state()))
        if nome != self.scritto:
            self.scritto = nome
            segna("testo", v=nome)


app = NSApplication.sharedApplication()
app.setActivationPolicy_(0)
capo = Capo.alloc().init()
barra = NSMenu.alloc().init()
for titolo_menu, voci in (("", ()), ("File", ("Salva", "Salva con nome…", "Esci")), ("Modifica", (("Copia", "copy:", "c"), ("Incolla", "paste:", "v"), ("Seleziona tutto", "selectAll:", "a")))):
    m = NSMenu.alloc().initWithTitle_(titolo_menu)
    for v in voci:
        if isinstance(v, tuple):
            m.addItemWithTitle_action_keyEquivalent_(*v)
        else:
            i = m.addItemWithTitle_action_keyEquivalent_(v, "voce:", ""); i.setTarget_(capo)
    posto = NSMenuItem.alloc().init(); posto.setSubmenu_(m); barra.addItem_(posto)
app.setMainMenu_(barra)
app.setDelegate_(capo)
app.run()
