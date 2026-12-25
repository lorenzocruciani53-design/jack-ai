"""Uno sportello di prova sul Mac: campi data e ora veri (NSDatePicker), «Salva con nome», «Apri» e messaggi con solo OK, quelli del sistema. Nel registro scrive
quello che gli succede DAVVERO.   sportello_mac.py titolo x y colore registro   (LINGUA=it: il programma, le date e le finestre del Mac in italiano)"""
import json
import os
import sys
import time

if os.environ.get("LINGUA") and "-AppleLocale" not in sys.argv:   # la lingua di un programma si decide prima che parta
    os.execv(sys.executable, [sys.executable, *sys.argv, "-AppleLanguages", f"({os.environ['LINGUA']})", "-AppleLocale", {"it": "it_IT", "de": "de_DE"}.get(os.environ["LINGUA"], "en_US")])

import objc
from AppKit import (NSAlert, NSApp, NSApplication, NSBackingStoreBuffered, NSButton, NSDatePicker, NSMakeRect, NSMenu, NSMenuItem, NSOpenPanel, NSPopUpButton, NSSavePanel, NSScreen, NSScrollView,
                    NSTableColumn, NSTableView, NSTextField, NSWindow)
from Foundation import NSDateFormatter, NSIndexSet, NSLocale, NSObject, NSTimer

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]
GIORNI, ORE, INSIEME = 0x00E0, 0x000C, 0x00EC   # anno mese giorno; ore e minuti; tutt'e due
TESSERE = ("Tessera 118", "Tessera 119", "Tessera 120")


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati, "quando": round(time.time(), 2)}, ensure_ascii=False) + "\n")


def qui(xx, yy, ww, hh):
    return NSMakeRect(xx, 520 - yy - hh, ww, hh)


COME = NSDateFormatter.alloc().init()
COME.setLocale_(NSLocale.localeWithLocaleIdentifier_("en_US_POSIX"))
COME.setDateFormat_("yyyy-MM-dd HH:mm")


class Capo(NSObject):
    def applicationDidFinishLaunching_(self, _n):
        alto = NSScreen.screens()[0].frame().size.height
        w = self.w = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0, 0, 640, 520), 7, NSBackingStoreBuffered, False)
        w.setTitle_(titolo)
        w.setFrameTopLeftPoint_((x, alto - y))
        self.dentro = w.contentView()
        self.scritta("Nome", 20, 20)
        self.nome = NSTextField.alloc().initWithFrame_(qui(170, 18, 220, 26)); self.nome.setAccessibilityLabel_("Nome"); self.dentro.addSubview_(self.nome)
        self.date = {}
        for i, (nome, stile, parti, largo) in enumerate((("Giorno", 0, GIORNI, 150), ("Ora", 2, ORE, 90), ("Promemoria", 0, INSIEME, 220))):
            self.scritta(nome, 20, 60 + i * 40)
            self.date[nome] = self.data(170, 58 + i * 40, largo, 27, stile, parti)
        self.scritta("Festa", 430, 20)
        self.date["Festa"] = self.data(430, 44, 170, 160, 1, GIORNI)
        self.scritta("Reparto", 20, 390)
        self.reparto = NSPopUpButton.alloc().initWithFrame_pullsDown_(qui(170, 386, 180, 27), False)
        self.reparto.addItemsWithTitles_(["Sala pesi", "Nuoto", "Danza"]); self.reparto.setAccessibilityLabel_("Reparto"); self.dentro.addSubview_(self.reparto)
        self.newsletter = NSButton.alloc().initWithFrame_(qui(20, 428, 200, 22))
        self.newsletter.setButtonType_(3); self.newsletter.setTitle_("Newsletter"); self.dentro.addSubview_(self.newsletter)
        self.elenco(400, 380)
        self.esito = self.scritta("Pronto.", 20, 470, 580)
        for i, (nome, che) in enumerate((("Salva con nome", "salvaFoglio:"), ("Salva una copia", "salvaSolo:"), ("Apri un elenco", "apriSolo:"), ("Allega un file", "apriFoglio:"),
                                         ("Controlla", "messaggioSolo:"), ("Verifica", "messaggioFoglio:"), ("Elimina", "domanda:"), ("Conferma", "conferma:"))):
            self.bottone(nome, 20 + i % 3 * 200, 230 + i // 3 * 50, che)
        self.altro = NSPopUpButton.alloc().initWithFrame_pullsDown_(qui(420, 330, 180, 34), True)
        self.altro.addItemsWithTitles_(["Altro", "Stampa la tessera"]); self.altro.menu().setDelegate_(self)
        self.altro.setTarget_(self); self.altro.setAction_("unaVoce:"); self.dentro.addSubview_(self.altro)
        self.quanti, self.visti = 0, {}
        w.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(0.1, self, "guarda:", None, True)
        if os.environ.get("SCALDA"):
            self.quante = 0
            NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(0.5, self, "scalda:", None, False)
        else:
            segna("pronta", x=x, y=y)

    def scalda_(self, _t):
        """Le finestre dei file le fa un servizio del Mac: su un Mac appena nato la prima ci mette anche un minuto, e intanto il programma sta fermo. Se ne apre una e la si richiude."""
        self.quante += 1
        try:
            p = NSOpenPanel.openPanel()
            p.beginWithCompletionHandler_(lambda _r: segna("pronta", x=x, y=y, prove=self.quante))
            NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(2.0, self, "raffredda:", p, False)
        except Exception as e:  # noqa: BLE001
            segna("guasto", v=repr(e)[:300])
            if self.quante < 20:
                NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(3.0, self, "scalda:", None, False)

    def raffredda_(self, t):
        t.userInfo().cancel_(None)

    @objc.python_method
    def scritta(self, testo, xx, yy, largo=140):
        e = NSTextField.labelWithString_(testo); e.setFrame_(qui(xx, yy, largo, 22)); self.dentro.addSubview_(e)
        return e

    @objc.python_method
    def data(self, xx, yy, ww, hh, stile, parti):
        d = NSDatePicker.alloc().initWithFrame_(qui(xx, yy, ww, hh))
        d.setDatePickerStyle_(stile); d.setDatePickerElements_(parti); d.setDateValue_(COME.dateFromString_("2026-12-24 09:05"))
        d.setTarget_(self); d.setAction_("cambiata:")
        self.dentro.addSubview_(d)
        return d

    @objc.python_method
    def elenco(self, xx, yy):
        """Un elenco dove se ne possono scegliere tante insieme; la prima lo e' gia'."""
        t = self.tessere = NSTableView.alloc().initWithFrame_(NSMakeRect(0, 0, 200, 80))
        colonna = NSTableColumn.alloc().initWithIdentifier_("tessera"); colonna.setWidth_(190); t.addTableColumn_(colonna)
        t.setHeaderView_(None); t.setAllowsMultipleSelection_(True); t.setDataSource_(self); t.setDelegate_(self)
        s = NSScrollView.alloc().initWithFrame_(qui(xx, yy, 200, 80)); s.setDocumentView_(t); self.dentro.addSubview_(s)
        t.reloadData()
        t.selectRowIndexes_byExtendingSelection_(NSIndexSet.indexSetWithIndex_(0), False)

    def numberOfRowsInTableView_(self, _t):
        return len(TESSERE)

    def tableView_viewForTableColumn_row_(self, _t, _c, r):
        return NSTextField.labelWithString_(TESSERE[r])

    @objc.python_method
    def bottone(self, nome, xx, yy, che):
        b = NSButton.alloc().initWithFrame_(qui(xx, yy, 180, 34))
        b.setTitle_(nome); b.setBezelStyle_(1); b.setTarget_(self); b.setAction_(che); self.dentro.addSubview_(b)

    def menuWillOpen_(self, _m):
        segna("menu", v="aperto")

    def unaVoce_(self, _s):
        segna("voce", v=str(self.altro.titleOfSelectedItem()))

    def cambiata_(self, chi):
        segna("azione", v=next((n for n, d in self.date.items() if d == chi), "?"))

    # ---- «Salva con nome» e «Apri», attaccate alla finestra o da sole
    @objc.python_method
    def prova(self, che, *cose):
        try:
            che(*cose)
        except Exception as e:  # noqa: BLE001 - se no il Mac se lo tiene per se', e il pulsante sembra rotto
            segna("guasto", v=repr(e)[:300])

    @objc.python_method
    def salva(self, foglio):
        p = NSSavePanel.savePanel(); p.setNameFieldStringValue_("elenco.txt")
        segna("salva", v="aperta")
        if foglio:
            p.beginSheetModalForWindow_completionHandler_(self.w, lambda r: self.salvato(p, r))
        else:
            self.salvato(p, p.runModal())

    @objc.python_method
    def salvato(self, p, r):
        if r != 1:
            segna("annullato"); return
        with open(str(p.URL().path()), "w", encoding="utf-8") as f:
            f.write("Verdolini, 118\n")
        segna("salvato", v=str(p.URL().path()))

    @objc.python_method
    def apri(self, foglio):
        p = NSOpenPanel.openPanel()
        segna("apri", v="aperta")
        if foglio:
            p.beginSheetModalForWindow_completionHandler_(self.w, lambda r: self.aperto(p, r))
        else:
            self.aperto(p, p.runModal())

    @objc.python_method
    def aperto(self, p, r):
        segna("aperto", v=str(p.URL().path())) if r == 1 else segna("annullato")

    def salvaFoglio_(self, _s): self.prova(self.salva, True)
    def salvaSolo_(self, _s): self.prova(self.salva, False)
    def apriFoglio_(self, _s): self.prova(self.apri, True)
    def apriSolo_(self, _s): self.prova(self.apri, False)

    # ---- i messaggi
    @objc.python_method
    def messaggio(self, foglio, testo, pulsanti, cosa):
        a = NSAlert.alloc().init(); a.setMessageText_(testo[0]); a.setInformativeText_(testo[1])
        for p in pulsanti:
            a.addButtonWithTitle_(p)
        segna(cosa, v="aperto")
        fine = lambda r: segna(cosa, v=pulsanti[r - 1000] if 0 <= r - 1000 < len(pulsanti) else str(r))  # noqa: E731
        if foglio:
            a.beginSheetModalForWindow_completionHandler_(self.w, fine)
        else:
            fine(a.runModal())

    def messaggioSolo_(self, _s): self.messaggio(False, ("Seleziona prima un iscritto.", "Scegline uno dall'elenco e riprova."), ["OK"], "messaggio")
    def messaggioFoglio_(self, _s): self.messaggio(True, ("Il codice non va bene.", "Deve avere sei cifre."), ["OK"], "messaggio")
    def domanda_(self, _s): self.messaggio(False, ("Vuoi eliminare l'iscritto Verdolini?", "Non si torna indietro."), ["Elimina", "Annulla"], "domanda")

    def conferma_(self, _s):
        self.quanti += 1
        self.esito.setStringValue_(f"Confermato {self.quanti}")
        segna("confermato", v=self.quanti)

    def guarda_(self, _t):
        ora = {"Nome": str(self.nome.currentEditor().string()) if self.nome.currentEditor() else str(self.nome.stringValue()),
               **{n: str(COME.stringFromDate_(d.dateValue())) for n, d in self.date.items()}, "Reparto": str(self.reparto.titleOfSelectedItem()), "Newsletter": bool(self.newsletter.state()),
               "Tessere": ", ".join(n for i, n in enumerate(TESSERE) if self.tessere.isRowSelected_(i))}
        for n, v in ora.items():
            if v != self.visti.get(n):
                self.visti[n] = v
                segna(n, v=v)


app = NSApplication.sharedApplication()
app.setActivationPolicy_(0)
barra, prima, voce, menu = NSMenu.alloc().init(), NSMenuItem.alloc().init(), NSMenuItem.alloc().init(), NSMenu.alloc().initWithTitle_("Modifica")
for nome, azione, tasto in (("Copia", "copy:", "c"), ("Incolla", "paste:", "v"), ("Taglia", "cut:", "x"), ("Seleziona tutto", "selectAll:", "a")):
    menu.addItemWithTitle_action_keyEquivalent_(nome, azione, tasto)
prima.setSubmenu_(NSMenu.alloc().init()); barra.addItem_(prima)
voce.setSubmenu_(menu); barra.addItem_(voce); app.setMainMenu_(barra)
capo = Capo.alloc().init()
app.setDelegate_(capo)
app.run()
