"""Lo stesso sportello con Qt: campi data e ora veri (QDateEdit, QTimeEdit, QDateTimeEdit), «Salva con nome», «Apri» e messaggi con solo OK. Con QT5=1 usa quello vecchio.
sportello_qt.py titolo x y colore registro   (DI_QT=1: le finestre dei file disegnate da Qt, non quelle della scrivania)"""
import json
import os
import sys
import time

try:
    if os.environ.get("QT5"):
        raise ImportError
    from PyQt6 import QtCore, QtWidgets
except ImportError:
    from PyQt5 import QtCore, QtWidgets

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati, "quando": round(time.time(), 2)}, ensure_ascii=False) + "\n")


app = QtWidgets.QApplication(sys.argv[:1])
w = QtWidgets.QMainWindow()
w.setWindowTitle(titolo)
w.setGeometry(x, y, 680, 540)
dentro = QtWidgets.QWidget()
w.setCentralWidget(dentro)
quando = QtCore.QDateTime(QtCore.QDate(2026, 12, 24), QtCore.QTime(9, 5))


def scritta(testo, xx, yy, largo=100):
    e = QtWidgets.QLabel(testo, dentro)
    e.setGeometry(xx, yy, largo, 24)
    return e


scritta("Nome", 20, 20)
nome = QtWidgets.QLineEdit(dentro); nome.setAccessibleName("Nome"); nome.setGeometry(130, 18, 220, 28)
scritta("Giorno", 20, 60)
giorno = QtWidgets.QDateEdit(quando.date(), dentro); giorno.setCalendarPopup(True); giorno.setGeometry(130, 58, 160, 28)
scritta("Ora", 20, 100)
ora = QtWidgets.QTimeEdit(quando.time(), dentro); ora.setGeometry(130, 98, 120, 28)
scritta("Promemoria", 20, 140)
promemoria = QtWidgets.QDateTimeEdit(quando, dentro); promemoria.setDisplayFormat("dd/MM/yyyy HH:mm"); promemoria.setGeometry(130, 138, 200, 28)
scritta("Reparto", 20, 180)
reparto = QtWidgets.QComboBox(dentro); reparto.setAccessibleName("Reparto"); reparto.addItems(["Sala pesi", "Nuoto", "Danza"]); reparto.setGeometry(130, 178, 180, 28)
newsletter = QtWidgets.QCheckBox("Newsletter", dentro); newsletter.setGeometry(20, 218, 200, 28)
scritta("Festa", 380, 20)
festa = QtWidgets.QCalendarWidget(dentro); festa.setSelectedDate(quando.date()); festa.setGeometry(380, 44, max(280, festa.sizeHint().width()), 230); w.resize(max(680, 400 + festa.width()), 540)
TESSERE = ("Tessera 118", "Tessera 119", "Tessera 120")
tessere = QtWidgets.QTableWidget(3, 2, dentro); tessere.setGeometry(380, 400, 280, 120)   # se ne possono scegliere tante insieme; la prima lo e' gia'
tessere.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
tessere.horizontalHeader().hide(); tessere.verticalHeader().hide()
for i, t in enumerate(TESSERE):
    tessere.setItem(i, 0, QtWidgets.QTableWidgetItem(t)); tessere.setItem(i, 1, QtWidgets.QTableWidgetItem("in regola"))
tessere.selectRow(0)
esito = scritta("Pronto.", 20, 480, 340)
quanti, visti = [0], {}


def file(salva):
    d = QtWidgets.QFileDialog(w, "Salva con nome" if salva else "Apri")
    d.setAcceptMode(QtWidgets.QFileDialog.AcceptMode.AcceptSave if salva else QtWidgets.QFileDialog.AcceptMode.AcceptOpen)
    if not salva:
        d.setFileMode(QtWidgets.QFileDialog.FileMode.ExistingFile)
    d.setOption(QtWidgets.QFileDialog.Option.DontUseNativeDialog, bool(os.environ.get("DI_QT")))
    if salva:
        d.selectFile("elenco.txt")
    segna("salva" if salva else "apri", v="aperta")

    def finito(r):
        p = d.selectedFiles()[0] if r and d.selectedFiles() else ""
        if not p:
            return segna("annullato")
        if salva:
            with open(p, "w", encoding="utf-8") as f:
                f.write("Verdolini, 118\n")
        segna("salvato" if salva else "aperto", v=p)
    d.finished.connect(finito)
    d.open()


def messaggio(testo, sotto, pulsanti, cosa):
    d = QtWidgets.QMessageBox(w)
    d.setIcon(QtWidgets.QMessageBox.Icon.Information); d.setWindowTitle("Iscritti"); d.setText(testo); d.setInformativeText(sotto)
    for p in pulsanti:
        d.addButton(p, QtWidgets.QMessageBox.ButtonRole.AcceptRole if p in ("OK", "Elimina") else QtWidgets.QMessageBox.ButtonRole.RejectRole)
    segna(cosa, v="aperto")
    d.finished.connect(lambda _r: segna(cosa, v=d.clickedButton().text() if d.clickedButton() else "chiuso"))
    d.open()


def confermato():
    quanti[0] += 1
    esito.setText(f"Confermato {quanti[0]}")
    segna("confermato", v=quanti[0])


for i, (come, che) in enumerate((("Salva con nome", lambda: file(True)), ("Apri un elenco", lambda: file(False)),
                                 ("Controlla", lambda: messaggio("Seleziona prima un iscritto.", "Scegline uno dall'elenco e riprova.", ["OK"], "messaggio")),
                                 ("Elimina", lambda: messaggio("Vuoi eliminare l'iscritto Verdolini?", "Non si torna indietro.", ["Annulla", "Elimina"], "domanda")), ("Conferma", confermato))):
    b = QtWidgets.QPushButton(come, dentro)
    b.setGeometry(20 + i % 3 * 200, 300 + i // 3 * 50, 180, 34)
    b.clicked.connect(lambda _c=False, che=che: che())

menu = QtWidgets.QMenu()
menu.addAction("Stampa la tessera").triggered.connect(lambda _c=False: segna("voce", v="Stampa la tessera"))
menu.aboutToShow.connect(lambda: segna("menu", v="aperto"))
altro = QtWidgets.QPushButton("Altro", dentro); altro.setMenu(menu); altro.setGeometry(420, 350, 180, 34)


def guarda():
    for n, v in (("Nome", nome.text()), ("Giorno", giorno.date().toString("yyyy-MM-dd")), ("Ora", ora.time().toString("HH:mm")), ("Promemoria", promemoria.dateTime().toString("yyyy-MM-dd HH:mm")),
                 ("Festa", festa.selectedDate().toString("yyyy-MM-dd")), ("Reparto", reparto.currentText()), ("Newsletter", newsletter.isChecked()),
                 ("Tessere", ", ".join(TESSERE[r] for r in sorted({x.row() for x in tessere.selectedIndexes()})))):
        if v != visti.get(n):
            visti[n] = v
            segna(n, v=v)


giro = QtCore.QTimer(); giro.timeout.connect(guarda); giro.start(100)
w.show()
QtCore.QTimer.singleShot(400, lambda: segna("pronta", x=x, y=y))
(app.exec if hasattr(app, "exec") else app.exec_)()
