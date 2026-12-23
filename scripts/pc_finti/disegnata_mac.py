"""Come disegnata.ps1, sul Mac: un programma che si disegna tutto da solo e non dice i nomi dei suoi pulsanti e dei suoi campi.
disegnata_mac.py titolo x y colore registro"""
import json
import sys

from AppKit import (NSApp, NSApplication, NSBackingStoreBuffered, NSColor, NSFont, NSFontAttributeName, NSForegroundColorAttributeName, NSMakeRect,
                    NSRectFill, NSScreen, NSView, NSWindow)
from Foundation import NSObject, NSString

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]
VOCI = {"Nuova partita": (120, 60, 300, 56), "Carica partita": (120, 140, 300, 56), "Opzioni": (120, 220, 300, 56), "Invia richiesta": (40, 410, 210, 44), "Paga ora": (300, 410, 170, 44)}
CAMPI = {"Giocatore": 304, "Codice": 350}
dentro, stato = dict.fromkeys(CAMPI, ""), {"preso": ""}


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


class Tela(NSView):
    def isFlipped(self):
        return True

    def acceptsFirstMouse_(self, _e):
        return True

    def isAccessibilityElement(self):
        return False

    def drawRect_(self, _r):
        NSColor.colorWithSRGBRed_green_blue_alpha_(0.09, 0.11, 0.24, 1).set()
        NSRectFill(self.bounds())
        for nome, (a, b, largo, alto) in VOCI.items():
            NSColor.colorWithSRGBRed_green_blue_alpha_(0.27, 0.51, 0.71, 1).set()
            NSRectFill(NSMakeRect(a, b, largo, alto))
            NSString.stringWithString_(nome).drawAtPoint_withAttributes_((a + 30, b + (12 if alto > 50 else 10)), {
                NSFontAttributeName: NSFont.systemFontOfSize_(24 if alto > 50 else 18), NSForegroundColorAttributeName: NSColor.whiteColor()})
        for nome, b in CAMPI.items():
            come = {NSFontAttributeName: NSFont.systemFontOfSize_(15), NSForegroundColorAttributeName: NSColor.whiteColor()}
            NSString.stringWithString_(nome).drawAtPoint_withAttributes_((40, b + 6), come)
            NSColor.grayColor().set()
            NSRectFill(NSMakeRect(169, b - 1, 302, 32))
            NSColor.whiteColor().set()
            NSRectFill(NSMakeRect(170, b, 300, 30))
            come[NSForegroundColorAttributeName] = NSColor.blackColor()
            testo = NSString.stringWithString_(dentro[nome])
            testo.drawAtPoint_withAttributes_((178, b + 6), come)
            if nome == stato["preso"]:
                NSColor.blackColor().set()
                NSRectFill(NSMakeRect(179 + testo.sizeWithAttributes_(come).width, b + 5, 1, 21))

    def acceptsFirstResponder(self):
        return True

    def mouseDown_(self, e):
        p = self.convertPoint_fromView_(e.locationInWindow(), None)
        stato["preso"] = next((n for n, b in CAMPI.items() if 170 <= p.x <= 470 and b <= p.y <= b + 30), "")
        self.setNeedsDisplay_(True)
        quale = next((n for n, (a, b, largo, alto) in VOCI.items() if a <= p.x <= a + largo and b <= p.y <= b + alto), "")
        segna("premuto", v=quale, x=round(p.x), y=round(p.y))

    def keyDown_(self, e):
        n, testo = stato["preso"], str(e.characters() or "")
        if n and testo and (testo == "\x7f" or testo.isprintable()):
            dentro[n] = dentro[n][:-1] if testo == "\x7f" else dentro[n] + testo
            self.setNeedsDisplay_(True)
            segna("scritto", campo=n, v=dentro[n])


class Capo(NSObject):
    def applicationDidFinishLaunching_(self, _n):
        alto = NSScreen.screens()[0].frame().size.height
        w = self.w = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0, 0, 560, 480), 7, NSBackingStoreBuffered, False)
        w.setTitle_(titolo)
        w.setFrameTopLeftPoint_((x, alto - y))
        w.setContentView_(Tela.alloc().initWithFrame_(NSMakeRect(0, 0, 560, 480)))
        w.makeKeyAndOrderFront_(None)
        w.makeFirstResponder_(w.contentView())
        NSApp.activateIgnoringOtherApps_(True)
        segna("pronta", x=x, y=y)


app = NSApplication.sharedApplication()
app.setActivationPolicy_(0)
capo = Capo.alloc().init()
app.setDelegate_(capo)
app.run()
