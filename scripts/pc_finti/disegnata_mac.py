"""Come disegnata.ps1, sul Mac: un programma che si disegna tutto da solo e non dice i nomi dei suoi pulsanti.
disegnata_mac.py titolo x y colore registro"""
import json
import sys

from AppKit import (NSApp, NSApplication, NSBackingStoreBuffered, NSColor, NSFont, NSFontAttributeName, NSForegroundColorAttributeName, NSMakeRect,
                    NSRectFill, NSScreen, NSView, NSWindow)
from Foundation import NSObject, NSString

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]
VOCI = {"Nuova partita": 60, "Carica partita": 140, "Opzioni": 220}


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
        for nome, alto in VOCI.items():
            NSColor.colorWithSRGBRed_green_blue_alpha_(0.27, 0.51, 0.71, 1).set()
            NSRectFill(NSMakeRect(120, alto, 300, 56))
            NSString.stringWithString_(nome).drawAtPoint_withAttributes_((150, alto + 12), {
                NSFontAttributeName: NSFont.systemFontOfSize_(24), NSForegroundColorAttributeName: NSColor.whiteColor()})

    def mouseDown_(self, e):
        p = self.convertPoint_fromView_(e.locationInWindow(), None)
        quale = next((n for n, alto in VOCI.items() if 120 <= p.x <= 420 and alto <= p.y <= alto + 56), "")
        segna("premuto", v=quale, x=round(p.x), y=round(p.y))


class Capo(NSObject):
    def applicationDidFinishLaunching_(self, _n):
        alto = NSScreen.screens()[0].frame().size.height
        w = self.w = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0, 0, 560, 350), 7, NSBackingStoreBuffered, False)
        w.setTitle_(titolo)
        w.setFrameTopLeftPoint_((x, alto - y))
        w.setContentView_(Tela.alloc().initWithFrame_(NSMakeRect(0, 0, 560, 350)))
        w.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        segna("pronta", x=x, y=y)


app = NSApplication.sharedApplication()
app.setActivationPolicy_(0)
capo = Capo.alloc().init()
app.setDelegate_(capo)
app.run()
