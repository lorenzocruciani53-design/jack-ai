"""La finestra di prova sul Mac: scrive in un file tutto quello che le succede DAVVERO (non quello che dice Jack).
finestra_mac.py titolo x y colore registro   (x, y dall'alto a sinistra dello schermo principale, come le usa Jack)"""
import json
import os
import sys

import objc
from AppKit import (NSApp, NSApplication, NSBackingStoreBuffered, NSButton, NSColor, NSFont, NSMakeRect, NSMenu, NSMenuItem,
                    NSScreen, NSScrollView, NSTextView, NSView, NSWindow)
from Foundation import NSObject, NSTimer

titolo, x, y, colore, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].lstrip("#"), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


class Tela(NSView):
    def isFlipped(self):
        return True

    def acceptsFirstMouse_(self, _e):
        return True

    def drawRect_(self, r):
        c = [int(colore[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        NSColor.colorWithSRGBRed_green_blue_alpha_(*c, 1).set()
        objc.lookUpClass("NSBezierPath").fillRect_(self.bounds())

    @objc.python_method
    def _segna(self, cosa, e, t="Left"):
        p = self.convertPoint_fromView_(e.locationInWindow(), None)
        segna(cosa, x=round(p.x), y=round(p.y), t=t, n=e.clickCount())

    def mouseDown_(self, e):
        self._segna("giu", e)

    def mouseUp_(self, e):
        self._segna("su", e)

    def rightMouseDown_(self, e):
        self._segna("giu", e, "Right")


class Capo(NSObject):
    def applicationDidFinishLaunching_(self, _n):
        self.clic, self.testo, self.cima = 0, "", 0
        alto = NSScreen.screens()[0].frame().size.height
        w = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0, 0, 620, 440), 15 if os.environ.get("SI_ALLARGA") else 7, NSBackingStoreBuffered, False)
        w.setTitle_(titolo)
        w.setDelegate_(self)
        w.setFrameTopLeftPoint_((x, alto - y))
        dentro = w.contentView()

        def scatola(xx, yy, ww, hh):
            return NSMakeRect(xx, 440 - yy - hh, ww, hh)
        sc = NSScrollView.alloc().initWithFrame_(scatola(20, 20, 380, 60))
        self.campo = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 380, 60))
        self.campo.setAccessibilityLabel_("Nome")
        for spento in ("setAutomaticQuoteSubstitutionEnabled_", "setAutomaticTextReplacementEnabled_",
                       "setAutomaticSpellingCorrectionEnabled_", "setAutomaticDashSubstitutionEnabled_"):
            getattr(self.campo, spento)(False)
        sc.setDocumentView_(self.campo)
        b = NSButton.alloc().initWithFrame_(scatola(430, 20, 140, 50))
        b.setTitle_(os.environ.get("PULSANTE") or "Conta"); b.setBezelStyle_(1); b.setTarget_(self); b.setAction_("conta:")
        self.lista = NSScrollView.alloc().initWithFrame_(scatola(430, 100, 140, 160))
        t = NSTextView.alloc().initWithFrame_(NSMakeRect(0, 0, 140, 160))
        t.setString_("\n".join(f"riga {i}" for i in range(1, 201))); t.setEditable_(False)
        self.lista.setDocumentView_(t)
        for v in (sc, b, Tela.alloc().initWithFrame_(scatola(20, 100, 380, 160)), self.lista):
            dentro.addSubview_(v)
        nota = objc.lookUpClass("NSTextField").labelWithString_("Finestra di prova")
        nota.setFrame_(scatola(20, 300, 200, 20)); dentro.addSubview_(nota)
        self.segreta, self.scritte = None, 0
        if os.environ.get("SEGRETA"):  # un campo password (guardia.py)
            self.segreta = objc.lookUpClass("NSSecureTextField").alloc().initWithFrame_(scatola(20, 330, 380, 30))
            self.segreta.setAccessibilityLabel_("Password"); dentro.addSubview_(self.segreta)
        self.w = w
        w.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(0.1, self, "guarda:", None, True)
        f = w.frame()
        segna("pronta", x=round(f.origin.x), y=round(alto - f.origin.y - f.size.height), dpi=w.backingScaleFactor())

    def windowWillClose_(self, _n):  # chiusa la finestra il programma finisce, come le altre finestre di prova: anche da ridotta a icona, che il Mac non conta
        segna("chiusa")
        NSApp.terminate_(None)

    def conta_(self, _s):
        self.clic += 1
        segna("conta", v=self.clic)

    def guarda_(self, _t):
        t = str(self.campo.string())
        if t != self.testo:
            self.testo = t
            segna("testo", v=t)
        n = len(self.segreta.stringValue()) if self.segreta else 0
        if n != self.scritte:
            self.scritte = n
            segna("segreta", v=n)
        c = round(self.lista.contentView().bounds().origin.y)
        if c != self.cima:
            self.cima = c
            segna("scorso", v=c)


app = NSApplication.sharedApplication()
app.setActivationPolicy_(0)
barra, voce, menu = NSMenu.alloc().init(), NSMenuItem.alloc().init(), NSMenu.alloc().initWithTitle_("Modifica")
for nome, azione, tasto in (("Copia", "copy:", "c"), ("Incolla", "paste:", "v"), ("Taglia", "cut:", "x"), ("Seleziona tutto", "selectAll:", "a")):
    menu.addItemWithTitle_action_keyEquivalent_(nome, azione, tasto)
prima = NSMenuItem.alloc().init(); prima.setSubmenu_(NSMenu.alloc().init()); barra.addItem_(prima)
voce.setSubmenu_(menu); barra.addItem_(voce); app.setMainMenu_(barra)
capo = Capo.alloc().init()
app.setDelegate_(capo)
app.run()
