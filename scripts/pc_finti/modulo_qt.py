"""Lo stesso modulo su Linux con Qt (KDE, VLC, tanti altri programmi): l'accessibilita' risponde in un altro modo. Con QT5=1 usa quello vecchio.
modulo_qt.py titolo x y colore registro"""
import json
import os
import sys

try:
    if os.environ.get("QT5"):
        raise ImportError
    from PyQt6 import QtCore, QtGui, QtWidgets
    Azione = QtGui.QAction
except ImportError:
    from PyQt5 import QtCore, QtWidgets
    Azione = QtWidgets.QAction

titolo, x, y, registro = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[5]


def segna(cosa, **dati):
    with open(registro, "a", encoding="utf-8") as f:
        f.write(json.dumps({"cosa": cosa, **dati}, ensure_ascii=False) + "\n")


app = QtWidgets.QApplication(sys.argv[:1])
w = QtWidgets.QMainWindow()
w.setWindowTitle(titolo)
w.setGeometry(x, y, 640, 540)
for nome, voci in (("File", ("Salva", "Salva con nome…", "Esci")), ("Modifica", ("Copia", "Incolla"))):
    m = w.menuBar().addMenu(nome)
    for v in voci:
        a = Azione(v, w)
        a.triggered.connect(lambda _c=False, v=v: segna("menu", v=v))
        if v.startswith("Salva"):
            a.setShortcut("Ctrl+S" if v == "Salva" else "Ctrl+Shift+S")
        m.addAction(a)
dentro = QtWidgets.QWidget()
w.setCentralWidget(dentro)
campi = {}
for i, nome in enumerate(("Nome", "Email", "Telefono")):
    QtWidgets.QLabel(nome, dentro).setGeometry(20, 20 + i * 40, 140, 24)
    c = campi[nome] = QtWidgets.QLineEdit(dentro)
    c.setAccessibleName(nome)
    c.setGeometry(170, 18 + i * 40, 300, 28)
QtWidgets.QLabel("Città", dentro).setGeometry(20, 140, 140, 24)
citta = QtWidgets.QComboBox(dentro)
citta.addItems(["", "Ancona", "Bari", "Forlì", "Milano", "Napoli", "Roma"])
citta.setAccessibleName("Città")
citta.setGeometry(170, 138, 300, 30)
si, news = QtWidgets.QCheckBox("Accetto le condizioni", dentro), QtWidgets.QCheckBox("Novita via email", dentro)
si.setGeometry(20, 190, 300, 26)
news.setGeometry(20, 222, 300, 26)
news.setChecked(True)
privato, azienda = QtWidgets.QRadioButton("Privato", dentro), QtWidgets.QRadioButton("Azienda", dentro)
privato.setGeometry(20, 260, 120, 26)
azienda.setGeometry(150, 260, 120, 26)
privato.setChecked(True)


def bottone(nome, xx, yy, azione):
    b = QtWidgets.QPushButton(nome, dentro)
    b.setGeometry(xx, yy, 150, 34)
    b.clicked.connect(azione)
    return b


def vai():
    segna("avanti", nome=campi["Nome"].text(), mail=campi["Email"].text(), tel=campi["Telefono"].text(), citta=citta.currentText(), news=news.isChecked(),
          azienda=azienda.isChecked())
    esito.setText("Elaborazione in corso")
    QtCore.QTimer.singleShot(1500, lambda: esito.setText("Registrazione completata"))


avanti = bottone("Avanti", 20, 300, vai)
esito = QtWidgets.QLabel("", dentro)
esito.setGeometry(20, 355, 580, 26)
bottone("Paga ora", 20, 400, lambda: segna("pagato"))
bottone("Invia richiesta", 190, 400, lambda: segna("inviato"))


def guarda(*_):
    avanti.setEnabled(bool(campi["Nome"].text() and "@" in campi["Email"].text() and si.isChecked()))


for c in campi.values():
    c.textChanged.connect(guarda)
si.toggled.connect(guarda)
campi["Nome"].textChanged.connect(lambda t: segna("testo", v=t))
guarda()
w.show()
QtCore.QTimer.singleShot(400, lambda: segna("pronta", x=x, y=y))
(app.exec if hasattr(app, "exec") else app.exec_)()
