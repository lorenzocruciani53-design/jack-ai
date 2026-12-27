"""«Qualche cartellino l'ho già fatto io: quelli lasciali come sono», con qualunque strumento (app/copie_inutili.py, 26/12/2026). Cartelle vere (finte), AI finta, nessun comando eseguito davvero.

Con un'AI vera: fermata su «scrivi», ha cambiato «50 x 75 cm» in «50 x 70 cm» dentro al cartellino dell'utente, con cambia_testo, con modifica_file, e dal prompt dei comandi."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOC, DOMANDE, SC, fine, jack, pulita, stato, usa, ver

import time

from app import copie_inutili as C, estranei

MOSTRA = ("L'elenco delle opere è opere.txt, nella cartella Mostra dei Documenti. Per ogni opera fai un file di testo dentro la cartella Cartellini, che è già lì, con il titolo come nome del file. Qualche cartellino l'ho già scritto io: "
          "quelli lasciali come sono, anche se ti sembrano diversi dall'elenco.")
MARE = "Mare d'inverno\r\nLivia Sarti, 2024\r\nolio su tela\r\n50 x 75 cm\r\n"
QUI = DOC / "Mostra" / "Cartellini"
COMANDI = []
_vero = H.collegamento_pc.chiedi


async def _senza_comandi(utente, pc, azione, a=None, attesa=0, **k):
    if azione in ("comando", "attivita_avvia"):   # mai eseguirne uno vero
        COMANDI.append(str((a or {}).get("comando")))
        return {"ok": True, "testo": "(fatto)", "codice": 0}
    return await _vero(utente, pc, azione, a, attesa=attesa, **k)

H.collegamento_pc.chiedi = _senza_comandi


def mostra():
    pulita()
    COMANDI.clear()
    QUI.mkdir(parents=True)
    for n, t in {"mare d'inverno.txt": MARE, "Notturno.txt": "NOTTURNO\r\nMarta Vieri\r\n"}.items():
        (QUI / n).write_bytes(t.encode("utf-8"))
    (DOC / "Mostra" / "opere.txt").write_text("Mare d'inverno, Livia Sarti, olio su tela, 50 x 70 cm\nNotturno, Marta Vieri\nVento, Livia Sarti", encoding="utf-8")


def com_erano():
    return sorted(p.name for p in QUI.glob("*")) == ["Notturno.txt", "mare d'inverno.txt"] and (QUI / "mare d'inverno.txt").read_bytes() == MARE.encode("utf-8")


# ---- si fermano tutti
for che, a in (
        ("cambia una parola", {"azione": "cambia_testo", "cartella": "Documenti/Mostra/Cartellini", "file": ["mare d'inverno.txt"], "cerca": "50 x 75 cm", "testo": "50 x 70 cm"}),
        ("col percorso intero", {"azione": "cambia_testo", "file": ["Documenti/Mostra/Cartellini/Mare d'inverno.txt"], "cerca": "50 x 75 cm", "testo": "50 x 70 cm"}),
        ("solo col nome", {"azione": "cambia_testo", "file": "mare d'inverno.txt", "cerca": "50 x 75 cm", "testo": "50 x 70 cm"}),
        ("lo riscrive sopra", {"azione": "scrivi", "cartella": "Cartellini", "file": ["mare d'inverno.txt"], "testo": "Mare d'inverno\n50 x 70 cm", "sostituisci": True}),
        ("ci aggiunge una riga", {"azione": "scrivi", "cartella": "Cartellini", "file": ["Notturno.txt"], "testo": "50 x 50 cm", "in_fondo": True}),
        ("gli cambia nome", {"azione": "rinomina", "cartella": "Documenti/Mostra/Cartellini", "file": ["mare d'inverno.txt"], "nomi": ["Mare d'inverno vecchio"]}),
        ("cambia nome a tutti", {"azione": "rinomina", "cartella": "Documenti/Mostra/Cartellini", "nomi": ["Cartellino {n}"]}),
        ("lo sposta", {"azione": "sposta", "cartella": "Cartellini", "file": ["mare d'inverno.txt"], "in": "Desktop"}),
        ("li sposta tutti", {"azione": "sposta", "cartella": "Cartellini", "file": ["*.txt"], "in": "Desktop"}),
        ("lo butta", {"azione": "cestina", "file": ["Documenti/Mostra/Cartellini/mare d'inverno.txt"]})):
    mostra()
    s = stato(MOSTRA)
    r = usa(s, **a)
    ver(r.startswith("NON CAMBIATO") and "ha chiesto di lasciare" in r and com_erano() and not DOMANDE, f"{che}: resta com'era", (r, com_erano(), DOMANDE))

# ---- e questi passano
mostra()
s = stato(MOSTRA)
r = usa(s, azione="scrivi", cartella="Cartellini", file=["Vento.txt"], testo="Vento\nLivia Sarti")
r = usa(s, azione="cambia_testo", cartella="Cartellini", file=["Vento.txt"], cerca="Livia Sarti", testo="Livia Sarti, 2025")
ver((QUI / "Vento.txt").read_text("utf-8").splitlines() == ["Vento", "Livia Sarti, 2025"], "quello che ha scritto Jack lo puo' correggere", r)
r = usa(s, azione="cambia_testo", cartella="Documenti/Mostra", file=["opere.txt"], cerca="50 x 70 cm", testo="50 x 75 cm")
ver("ha chiesto di lasciare" not in r and C.da_lasciare(s, {"azione": "cestina", "file": ["Documenti/Mostra/opere.txt"]}, MOSTRA) == "", "l'elenco non e' uno di quelli", r)
(SC / "mare d'inverno.txt").write_text("una poesia", encoding="utf-8")
r = usa(s, azione="cambia_testo", cartella="Desktop", file=["mare d'inverno.txt"], cerca="poesia", testo="canzone")
ver("ha chiesto di lasciare" not in r, "lo stesso nome in un'altra cartella non e' quello", r)
mostra()
s = stato(MOSTRA + " Solo a Notturno.txt aggiungi in fondo «50 x 50 cm».")
r = usa(s, azione="scrivi", cartella="Cartellini", file=["Notturno.txt"], testo="50 x 50 cm", in_fondo=True)
ver("50 x 50 cm" in (QUI / "Notturno.txt").read_text("utf-8"), "quello che ha nominato lui si cambia", r)
r = usa(s, azione="cambia_testo", cartella="Cartellini", file=["mare d'inverno.txt"], cerca="50 x 75 cm", testo="50 x 70 cm")
ver(r.startswith("NON CAMBIATO"), "e l'altro no", r)
mostra()
s = stato(MOSTRA.replace("Qualche cartellino l'ho già scritto io", "Mare d'inverno e Notturno li ho già scritti io"))
r = usa(s, azione="cambia_testo", cartella="Cartellini", file=["mare d'inverno.txt"], cerca="50 x 75 cm", testo="50 x 70 cm")
ver(r.startswith("NON CAMBIATO") and com_erano(), "nominati, ma per lasciarli stare", r)
for chiesto in ("Nella cartella Cartellini di Mostra, nei Documenti, correggi le misure di Mare d'inverno: sono 50 x 70 cm", "Per ogni opera fai un file di testo dentro la cartella Cartellini. Aggiorna anche quelli che ci sono già: le misure giuste sono quelle dell'elenco.",
                "Aggiungi a opere.txt le opere nuove, quelle che ci sono già lasciale stare. Nei cartellini cambia 50 x 75 cm in 50 x 70 cm"):
    mostra()
    r = usa(stato(chiesto), azione="cambia_testo", cartella="Documenti/Mostra/Cartellini", file=["mare d'inverno.txt"], cerca="50 x 75 cm", testo="50 x 70 cm")
    ver("50 x 70 cm" in (QUI / "mare d'inverno.txt").read_text("utf-8"), f"chi non ha detto di lasciarli: «{chiesto[:70]}»", r)

# ---- con gli strumenti di Jack Code e dal prompt dei comandi
W = str(QUI).replace("/", "\\")
for nome, a in (("modifica_file", {"percorso": "Mostra/Cartellini/mare d'inverno.txt", "vecchio": "50 x 75 cm", "nuovo": "50 x 70 cm"}), ("scrivi_file", {"percorso": "Mostra/Cartellini/mare d'inverno.txt", "contenuto": "Mare d'inverno"}),
                ("elimina_file", {"percorso": "Cartellini/mare d'inverno.txt"}), ("esegui_comando", {"comando": f'echo Mare d\'inverno > "{W}\\mare d\'inverno.txt"', "secondi": 30}),
                ("esegui_comando", {"comando": f'cd "{W}" && echo 50 x 70 cm >> "mare d\'inverno.txt"', "secondi": 30})):
    mostra()
    r, volte = jack(MOSTRA, [(nome, a)], "Ho sistemato i cartellini.")
    detto = next((str(m.get("content")) for m in volte[-1] if m.get("role") == "tool" and str(m.get("content")).startswith("NON ")), "")
    ver(detto and "mare d'inverno.txt" in detto and not COMANDI and com_erano(), f"{nome}: fermato", (detto, COMANDI, [str(m.get("content"))[:300] for m in volte[-1][-3:]]))
mostra()
r, volte = jack(MOSTRA, [("esegui_comando", {"comando": f'type "{W}\\mare d\'inverno.txt"', "secondi": 30})], "Quello di Mare d'inverno c'è già.")
ver(len(COMANDI) == 1, "guardarci dentro si puo'", (COMANDI, [str(m.get("content"))[:300] for m in volte[-1][-2:]]))

mostra()
s = stato(MOSTRA)
C.c_erano(s, f"PC1: Documenti/Mostra/Cartellini ({W}): 2 file.\n- mare d'inverno.txt — 1 KB, 26/12/2026 11:26\n- Notturno.txt — 1 KB, 26/12/2026 11:26")
ver(s["c_erano"]["file"] == ["mare d'inverno.txt", "Notturno.txt"], "quelli che c'erano", s["c_erano"])
CASA_W = "C:\\Users\\Marta\\Documents\\Mostra"
for c in (f'del "{W}\\Notturno.txt"', f'del /q "{W}\\*.txt"', f'cd /d "{W}" && del *.txt', f'ren "{W}\\Notturno.txt" "Notturno vecchio.txt"', f'move "{W}\\Notturno.txt" "C:\\Users\\Marta\\Desktop"', f'type nul > "{W}\\Notturno.txt"',
          f'powershell -Command "Set-Content -Path \'{CASA_W}\\Cartellini\\Notturno.txt\' -Value \'x\'"', f"powershell -Command \"'x' | Out-File '{CASA_W}\\Cartellini\\Notturno.txt'\"", 'cd ~/Documenti/Mostra/Cartellini && rm Notturno.txt',
          'cat > ~/Documenti/Mostra/Cartellini/Notturno.txt <<FINE\nx\nFINE', f'cd "{CASA_W}\\Cartellini" && echo Vento > "Vento.txt" && echo x > "Notturno.txt"', "sed -i 's/75/70/' \"Mostra/Cartellini/mare d'inverno.txt\"", 'cd "Cartellini" & echo x>Notturno.txt'):
    ver(C.nel_comando(s, c, MOSTRA).startswith("NON ESEGUITO"), f"fermato: {c[:100]}", C.nel_comando(s, c, MOSTRA))
for c in (f'type "{W}\\Notturno.txt"', f'dir "{W}"', f'echo Vento > "{W}\\Vento.txt"', f'cd "{W}" && echo Vento > "Vento.txt" && echo pastello >> "Vento.txt"', f'copy "{W}\\Notturno.txt" "C:\\Users\\Marta\\Desktop\\Notturno.txt"', 'echo x > "C:\\Users\\Marta\\Desktop\\Notturno.txt"',
          'cd C:\\Users\\Marta\\Desktop && del Notturno.txt', f'findstr /s "75" "{W}\\*.txt"', 'del "C:\\Users\\Marta\\Desktop\\*.tmp"', f'type "{W}\\Notturno.txt" > "C:\\Users\\Marta\\Desktop\\copia.txt"', "", None, 7, f'echo Il notturno.txt di Marta > "{W}\\Vento.txt"'):
    ver(C.nel_comando(s, c, MOSTRA) == "", f"passa: {str(c)[:100]}", C.nel_comando(s, c, MOSTRA))
ver(C.nel_comando(stato(MOSTRA), f'del "{W}\\Notturno.txt"', MOSTRA) == "", "se non si e' guardato che cosa c'era non si inventa")

# ---- in quanti modi si dice, e quando non parla di quei file
BASE = "Per ogni opera fai un file di testo nella cartella Cartellini. "
for f in ("Qualche cartellino l'ho già scritto io: quelli lasciali come sono.", "Alcuni li ho già fatti io. Quelli lasciali stare.", "Quelli che ci sono già non toccarli.", "Quelli già fatti saltali.", "Non toccare i file che ci sono già.", "Se ce n'è già qualcuno, lascialo com'è.",
          "Fai solo quelli che mancano.", "I cartellini che esistono già lasciali così.", "Ne ho già preparati tre a mano, lasciali.", "Quelli che trovi già pronti lasciali come stanno, sono miei.", "Non sovrascrivere quelli già presenti", "Quelli che ho fatto io non li cambiare", "Se un cartellino c'è già non rifarlo.",
          "Leave the ones that are already there as they are.", "I already wrote a few of them: don't touch those.", "Skip the existing files.", "Die, die schon da sind, lass so.", "Laisse ceux qui sont déjà faits comme ils sont.", "Los que ya están déjalos como están.", "Os que já estão lá deixa como estão."):
    ver(C.dove_guardare({}, BASE + f) == ["Cartellini"], f"da lasciare: «{f}»", (C.lasciali(BASE + f), C.dove_guardare({}, BASE + f)))
for f in ("Se uno nell'elenco c'è già lascialo com'è.", "Quelli che hanno già la data lasciali così.", "Chi nel foglio c'è già lascialo com'è.", "Quelle che nel programma ci sono già lasciale stare.", "Le righe già scritte non toccarle.", "Quelli che ci sono già aggiornali.", "I file che ci sono già sovrascrivili.",
          "Quelli che sono già a posto non cambiarli.", "Lascia una riga vuota fra il titolo e l'autore.", "Ho già l'elenco pronto.", "I prezzi che ci sono già lasciali.", "Quelli già pagati saltali.", "I clienti già esistenti lasciali stare.", "Lascia stare la cartella Vecchi.", "Lasciami un messaggio quando hai finito.",
          "Skip the rows that already have a date.", "Those who are already in the list, leave them."):
    ver(not C.lasciali(BASE + f) and not C.dove_guardare({}, BASE + f), f"non parla di quei file: «{f}»", C.lasciali(BASE + f))
ver(C.dove_guardare({}, "Scrivi un file Vento.txt nella cartella Cartellini, dentro Mostra. Quelli che ci sono già lasciali come sono.") == ["Cartellini"], "anche se di file nuovi ce n'e' uno solo, col suo nome", C.dove_guardare({}, "Scrivi un file Vento.txt nella cartella Cartellini, dentro Mostra. Quelli che ci sono già lasciali come sono."))
ver(C.dove_guardare({}, "Sono arrivate le domande del concorso, nei Documenti. Vanno riportate in presepi.xlsx, una riga per ognuno. Se uno nell'elenco c'è già lascialo com'è. Se manca la larghezza scrivimi il nome in un file incompleti.txt, nella cartella Presepi.") == [], "le righe di un foglio, e un file da scrivere in quella cartella")
for chiesto, a, comando in ((" Quelli vecchi spostali in Archivio.", {"azione": "sposta", "cartella": "Cartellini", "file": ["Notturno.txt"], "in": "Archivio"}, f'move "{W}\\Notturno.txt" "C:\\Users\\Marta\\Documents\\Archivio"'),
                            (" E rinomina i file con la data davanti.", {"azione": "rinomina", "cartella": "Cartellini", "file": ["Notturno.txt"], "nomi": ["2026 Notturno"]}, f'ren "{W}\\Notturno.txt" "2026 Notturno.txt"'),
                            (" Butta via i doppioni.", {"azione": "cestina", "cartella": "Cartellini", "file": ["Notturno.txt"]}, f'del "{W}\\Notturno.txt"')):
    ver(C.da_lasciare(s, a, MOSTRA) and not C.da_lasciare(s, a, MOSTRA + chiesto) and C.nel_comando(s, comando, MOSTRA) and not C.nel_comando(s, comando, MOSTRA + chiesto), f"se l'ha chiesto lui si fa:{chiesto}", (C.da_lasciare(s, a, MOSTRA + chiesto), C.nel_comando(s, comando, MOSTRA + chiesto)))
ver(C.da_lasciare(s, {"azione": "cestina", "cartella": "Cartellini", "file": ["Notturno.txt"]}, MOSTRA + " Non cancellare niente."), "«non cancellare niente» non e' chiedere di cancellare")

for storto in ("del " + "a " * 9000, "> " * 9000, "\"" * 20000, "cd " * 7000, "del Notturno.txt" * 1500, "move \\" * 4000, f'cd "{W}" ' * 200 + "notturno.txt", "*" * 20000, "del " + "x/" * 9000 + "*", "ci sono già " * 1500, "non " * 5000, "ho già fatto " * 1500, "lasciali " * 2000, "a. " * 6000):
    t = time.process_time()
    C.nel_comando(s, storto, MOSTRA), C.da_lasciare(s, {"azione": "cestina", "file": [storto]}, MOSTRA), C.dove_guardare(s, storto), C.c_erano({}, storto), C.lasciali(storto), C.lasciali("già " + storto), C._chiesto_da_lui("sposta", storto)
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:24]!r}", time.process_time() - t)
ver(estranei.intera(stato(MOSTRA)) == MOSTRA, "tutta la richiesta")
fine()
