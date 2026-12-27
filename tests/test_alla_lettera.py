"""Quello che l'utente ha chiesto, alla lettera (25/12/2026): «tranne nella firma», «e una per Anna Bianchi», «in cima», «non salvarla sul desktop», «cambia» e «aggiungi».
Trovati rileggendo il codice da capo: ogni riga qui sotto e' un caso che andava storto, detto e provato.

    python tests/test_alla_lettera.py
"""
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
import dotenv  # noqa: E402
dotenv.load_dotenv = lambda *a, **k: False
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_lettera_"), SUPABASE_URL="", SUPABASE_KEY="")

from app import (a_vista, azioni_pc, controllo_finale, da_soli, da_un_file, elenco_visto as V, lavoro_pc as L, nella_cartella as N, parole_aperte, parole_pc, pc_pagina,  # noqa: E402
                 pronti_file as P, ragionamento, strumento_giusto as SG, testo_in_chat, testo_interno)

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    if not c or "-v" in sys.argv:
        print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


def tutti(casi, fai, che):
    """Molti casi in una riga sola: «che» dice di che si parla, e stampa solo quelli sbagliati."""
    male = [(c[:-1], r, c[-1]) for c in casi if (r := fai(*c[:-1])) != c[-1]]
    ver(not male, f"{che}: {len(casi) - len(male)} su {len(casi)}", male)


# ------------------------------------------------------------------ un comando che guarda e uno che cambia
GUARDA = ["(Get-Date).AddDays(-7).ToString('dd/MM')", "Get-ChildItem | Select-Object @{n='KB';e={[math]::Round($_.Length/1KB)}}, Name", "reg query HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run",
          "dir C:\\Users", "Get-Process | Where-Object {$_.CPU -gt 10} | Sort-Object CPU -Descending | Select-Object -First 5", "Get-ChildItem | Format-Table Name, Length", "tasklist | findstr /i spotify",
          "powershell -NoProfile -Command \"Get-Volume\"", "Get-Printer | Format-List", "schtasks /query /fo LIST", "ipconfig /all", "ls -la ~/Documents | grep pdf", "cat nota.txt",
          "wmic startup get caption,command", "Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location",
          "Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | Select-Object DisplayName", "systemctl status bluetooth", "Get-Date -Format 'dd/MM/yyyy'",
          "Get-ChildItem -Recurse | Measure-Object -Property Length -Sum", "Get-Content nota.txt | Select-String -Pattern 'ciao'", "find . -name '*.pdf'", "git log --oneline --since=yesterday",
          "ps aux --sort=-%mem | head", "Get-Service | Where-Object Status -eq 'Running'", "Get-ChildItem | Where-Object { $_.Name -like '*.pdf' }", "du -sh * | sort -h", "echo ciao",
          "Get-Process | Format-Table -Property Name, @{n='MB';e={[int]($_.WS/1MB)}}", "sort nota.txt | uniq", "sw_vers", "system_profiler SPHardwareDataType", "mdfind fattura", "lsusb"]
CAMBIA = ["Measure-Command { rm x.txt }", "Get-WindowsUpdate -Install", "Get-ChildItem | Where-Object { [IO.File]::Delete($_) }", "cat <(rm x)",
          "(Get-WmiObject Win32_Printer -Filter \"Name='HP'\").SetDefaultPrinter()", "(Get-Item C:\\vecchio.txt).Delete()", "(Get-Service Spooler).Stop()", "Format-Volume -DriveLetter D",
          "echo $(rm -rf ~/x)", "echo `rm x`", "Get-ChildItem | ForEach-Object { $_.Delete() }", "Get-ChildItem *.txt | Remove-Item", "reg delete HKCU\\x /f", "$p = Get-Printer; $p.Delete()",
          "Get-Process spotify | Stop-Process", "ls | xargs rm", "dir > elenco.txt", "Get-Content a.txt | Set-Content b.txt", "(Get-Item x).IsReadOnly = $true", "find . -name x -delete",
          "Get-ChildItem *.jpg | % { $_.MoveTo('D:\\x') }", "(gwmi win32_process -filter \"name='x.exe'\").Terminate()", "sort -o nota.txt nota.txt", "find . -fprint elenco.txt",
          "sort --output=nota.txt nota.txt"]
tutti([(c, True) for c in GUARDA] + [(c, False) for c in CAMBIA], lambda c: bool(azioni_pc.comando_guarda(c)), "«Ho solo guardato» si dice solo se e' vero")

# ------------------------------------------------------------------ dove finisce una scritta aggiunta
STACCATI = [('- uova', '- pane\n- latte', True, '\n- uova'), ('• uova', '• pane\n• latte', True, '\n• uova'), ('[ ] uova', '[ ] pane\n[ ] latte', True, '\n[ ] uova'),
            ('* uova', '* pane\n* latte', True, '\n* uova'), ('3. uova', '1. pane\n2. latte', True, '\n3. uova'), ('uova', 'pane\nlatte', True, '\nuova'), ('-uova', '-pane\n-latte', True, '\n-uova'),
            ('- uova', '- pane\n- latte\n', True, '- uova'), ('vuole la fattura', 'Cliente dal 2019', False, ' vuole la fattura'), ('porto il vino', 'Ci vediamo alle 8', False, ' porto il vino'),
            ('consegna gratis', 'Bici usata, 120 €', False, ' consegna gratis'), ('pagata', 'Fattura n. 12', False, ' pagata'), ('5550142', '333', False, '5550142'), ('5550142', '333 ', False, '5550142'),
            ('XYZ', 'ABC123', False, 'XYZ'), ('/pagina', 'https://sito.it', False, '/pagina'), ('pagina', 'https://sito.it/', False, 'pagina'), ('+C1', '=A1+B1', False, '+C1'),
            ('+C1', '=A1 + B1', True, '+C1'), (', e il vino', 'porto il pane', False, ', e il vino'), ('Rossi', 'Mario', False, ' Rossi'), ('@gmail.com', 'anna', False, '@gmail.com'),
            ('gmail.com', 'anna@', False, 'gmail.com'), ('vuole la fattura', 'Cliente dal 2019', True, '\nvuole la fattura'),
            ('la disdetta dal 31 gennaio.', 'Con la presente comunico, a tutti gli effetti di legge e di contratto,', True, ' la disdetta dal 31 gennaio.'), ('kg', '12', False, 'kg'),
            (' ciao', 'a tutti', False, ' ciao'), ('12', 'Interno', False, '12'), ('12', 'via Roma interno', False, ' 12'), ('uova', '', True, 'uova'), ('«Ciao»', 'Ha detto', False, ' «Ciao»')]
tutti(STACCATI, pc_pagina.staccato, "aggiunto, non attaccato")

# In una mail il testo va sopra la firma; ma una bozza gia' cominciata, anche con una riga vuota davanti, non e' una firma
tutti([(t, si) for si, testi in ((True, ("\n\n-- \nPiero", "\n\nPiero Serra\nVia Roma 12\nTel. 333", "\n\nCordiali saluti\nPiero", "\n\n\nInviato da iPhone", "\n\nMario Verdolini\nVerdolini Srl\nwww.verdolini.test", "\n\nBest regards,\nAnn")),
                                 (False, ("\n\nCiao Marta, ti scrivo per la cena di sabato", "\nCiao Marta", "\nok", "\n\n- pane\n- latte", "\n\nBuongiorno,\nle confermo l'appuntamento.\n\nPiero", "\n\nTi aspetto alle 8", "\n\nDear Ann,\nsee you")))
       for t in testi], pc_pagina.sotto_c_e_la_firma, "una firma, o una mail cominciata")

# ------------------------------------------------------------------ cambiare una parola: dove, quante, e quali
_c = lambda t: (c := P.cambio(t)) and (c["cerca"], c["testo"], c["limite"], c["anche"])  # noqa: E731
tutti([("In lettera.txt cambia Rossi in Russo tranne nella firma", ("Rossi", "Russo", "tranne nella firma", [])), ("In lettera.txt sostituisci Rossi con Russo solo nella prima riga", ("Rossi", "Russo", "solo nella prima riga", [])),
       ("In lettera.txt metti Russo al posto di Rossi tranne che nella firma", ("Rossi", "Russo", "tranne che nella firma", [])), ("In lettera.txt cambia Rossi in Russo ma non nella firma", ("Rossi", "Russo", "ma non nella firma", [])),
       ("In letter.txt change Rossi to Russo except in the signature", ("Rossi", "Russo", "except in the signature", [])), ("Dans lettre.txt remplace Rossi par Russo sauf dans la signature", ("Rossi", "Russo", "sauf dans la signature", [])),
       ("Nel titolo di lettera.txt cambia Rossi in Russo", ("Rossi", "Russo", "Nel titolo", [])), ("In lettera.txt cambia Rossi in Russo, la prima volta soltanto", ("Rossi", "Russo", "la prima volta soltanto", [])),
       ("In lettera.txt cambia Rossi in Russo e Bianchi in Neri", ("Rossi", "Russo", "", [("Bianchi", "Neri")])), ("In lettera.txt cambia Rossi in Russo, Bianchi in Neri e Verdi in Gialli", ("Rossi", "Russo", "", [("Bianchi", "Neri"), ("Verdi", "Gialli")])),
       ("In lettera.txt metti Russo al posto di Rossi e Neri al posto di Bianchi", ("Rossi", "Russo", "", [("Bianchi", "Neri")])), ("In lettera.txt sostituisci 480 con 510 e gennaio con febbraio", ("480", "510", "", [("gennaio", "febbraio")])),
       ("In lettera.txt cambia Rossi in Russo e salvala", ("Rossi", "Russo", "", [])), ("In lettera.txt cambia Rossi in Russo e non toccare altro", ("Rossi", "Russo", "", [])), ("In lettera.txt cambia solo Rossi in Russo", ("Rossi", "Russo", "", [])),
       ("In lettera.txt cambia Salvo in Salvatore", ("Salvo", "Salvatore", "", [])), ("In lettera.txt cambia «da solo» in «insieme»", ("da solo", "insieme", "", []))], _c, "che cosa cambiare, e dove no")
APERTA = ["» *invitati.txt - Notepad"]
for detto, limite in (("Nel blocco note aperto cambia Rossi in Russo tranne nella firma", "tranne nella firma"), ("Nel testo aperto cambia Rossi in Russo, ma lascia stare Anna Rossi", "lascia stare Anna Rossi"),
                      ("Nella lista aperta metti Mario al posto di Luca e viceversa", "viceversa"), ("In the open note change red to blue except in the title", "except in the title")):
    r = P.nel_testo_aperto(detto, APERTA)
    ver(f"«{limite}»" in r and "non dappertutto" in r and "la frase intera" in r, f"nella finestra aperta, con «{limite}», non si cambia dappertutto", r)
r = P.nel_testo_aperto("Nel blocco note ho aperto la lista: cambia Rossi in Russo e Bianchi in Neri e salva", APERTA)
ver('"al_posto_di": "Rossi", "testo": "Russo"}' in r and '"al_posto_di": "Bianchi", "testo": "Neri", "salva": true}' in r, "due cambi, due chiamate, e si salva alla fine", r)
for detto in ("Nel testo aperto ho sbagliato: non devi mettere Russo al posto di Rossi", "Nel testo aperto metti Russo al posto di Rossi: come si fa con la tastiera?"):
    ver(not P.nel_testo_aperto(detto, APERTA), f"nessuna chiamata pronta per «{detto[:60]}»", P.nel_testo_aperto(detto, APERTA))
s = {"user_message": "In lettera.txt cambia Rossi in Russo tranne nella firma"}
r = P.sistema(s, "cambia_testo", {"azione": "cambia_testo", "file": ["lettera.txt"], "cerca": "Rossi", "testo": "Russo"}, s["user_message"])
ver(r, "«tranne nella firma», e l'AI cambia tutti i Rossi: fermata", r)
r = P.sistema(s, "cambia_testo", {"azione": "cambia_testo", "file": ["lettera.txt"], "cerca": "Gentile signor Rossi", "testo": "Gentile signor Russo"}, s["user_message"])
ver(not r, "la frase intera, invece, passa", r)

# la parola nuova non c'e': non si cancella quella di prima
for a, no in (({"al_posto_di": "Rossi", "testo": "Russo"}, False), ({"al_posto_di": "Rossi"}, True), ({"al_posto_di": "Rossi", "nome": "Russo"}, True)):
    try:
        r = SG.parola_nuova(dict(a))
    except Exception as exc:  # noqa: BLE001
        r = f"{type(exc).__name__}: {exc}"
    ver(bool(r) is no or r == a.get("testo"), f"senza la parola nuova si chiede, non si cancella: {a}", r)

# ------------------------------------------------------------------ nel campo giusto, e senza portar via quello che c'era
def campo(chiesto, tipo, nome, dentro, testo, strumento="pc_scrivi_testo", azione="schermo_elementi", **altro):
    """(che cosa parte, sostituisce?, in cima?) per una scritta in un campo che ha gia' qualcosa dentro."""
    s = {"pc_id": "PC1", "chiesto": chiesto, "user_message": chiesto}
    V.segna(s, "PC1", azione, {}, {"ok": True, "testo": f"Finestra «Prova - Blocco note»:\n1. {tipo}: {nome} (contiene «{dentro}»)\n2. pulsante: Salva"})
    n, a = V.intendi(s, strumento, {"numero": 1, "nome": nome, "testo": testo, **altro})
    a = V.dove_scrivere(s, n, a)
    no = V.si_perde(s, strumento, a)
    return "fermo" if no else "al posto" if a.get("sostituisci") else "in cima" if a.get("in_cima") else "in fondo"


def in_tabella(davanti, **a):
    s = {"pc_id": "PC1", "chiesto": "Aggiungi i giochi", "user_message": "Aggiungi i giochi"}
    V.segna(s, "PC1", "schermo_elementi", {}, {"ok": True, "testo": davanti})
    n, a = V.intendi(s, "pc_scrivi_testo", a)
    return V.su_una_riga(s, n, V.dove_scrivere(s, n, a))


GIOCHI = "Finestra «Ludoteca - Catalogo giochi»:\n(Tabella, colonne: N. | Titolo | Giocatori)\n4. voce di elenco: 4 | Pirati in Cantina | 2 - 4 | 7+\n14. campo di testo: Cerca un titolo\n15. pulsante: Cerca\n16. pulsante: Nuovo gioco..."
no = in_tabella(GIOCHI, nome="4", testo="2")
ver("NON SCRITTO" in no and "«Nuovo gioco...»" in no, "una riga della tabella non e' un campo, e dice quale pulsante apre la scheda (27/12/2026)", no)
ver("NON SCRITTO" in in_tabella(GIOCHI, numero=4, nome="4 | Pirati in Cantina | 2 - 4 | 7+", testo="2"), "anche detta col suo nome")
ver(not in_tabella(GIOCHI, numero=14, nome="Cerca un titolo", testo="La Torre"), "nel campo si scrive")
ver(not in_tabella("Finestra «Forme»:\n4. voce di elenco: Triangolo\n5. campo di testo: Nome", numero=4, nome="Triangolo", testo="x"), "una voce che non e' una riga di tabella resta com'era")


LUNGA = "Chiama la mattina, preferisce il telefono alla mail, e a Natale"   # nell'elenco se ne vedono solo 60 lettere: il resto nessuno l'ha letto
tutti([("Correggi le note di Anna: va chiamata la mattina, non la sera", "campo di testo", "Note", "chiamare la sera", "chiamare la mattina", "al posto"),
       ("Correggi le note di Anna: ha cambiato mail", "area di testo", "Note", LUNGA, "ha cambiato mail", "in fondo"),
       ("Nella scheda di Anna cambia la descrizione: adesso è «cliente storico»", "area di testo", "Descrizione", "cliente nuovo, da verificare", "cliente storico", "al posto"),
       ("Ha cambiato casa: l'indirizzo di spedizione adesso è via Verdi 3", "area di testo", "Indirizzo di spedizione", "via Roma 12, Sabaudia", "via Verdi 3, Sabaudia", "al posto"),
       ("Il nuovo indirizzo di Anna è via Verdi 3", "area di testo", "Indirizzo", "via Roma 12", "via Verdi 3", "al posto"),
       ("Titolo del post: Vendo moto", "campo di testo", "Titolo del post", "Vendo bici", "Vendo moto", "al posto"),
       ("Trova Bianchi nel documento", "campo di testo", "Testo da cercare", "Rossi", "Bianchi", "al posto"),
       ("Vai su repubblica.it", "campo di testo", "Barra degli indirizzi e di ricerca", "https://www.subito.it/annunci-lazio/vendita/bici/latina/saba", "repubblica.it", "al posto"),
       ("Cerca bici da corsa rossa", "campo di testo", "Cerca", "scarpe da corsa uomo numero 43 nere", "bici da corsa rossa", "al posto"),
       ("Aggiungi uova alla lista della spesa che ho aperto", "area di testo", "Editor di testo", "pane latte", "uova", "in fondo"),
       ("Aggiungi uova in cima alla lista della spesa che ho aperto", "area di testo", "Editor di testo", "pane latte", "uova", "in cima"),
       ("Aggiungi un titolo alla lettera che ho aperto: Reclamo", "area di testo", "Editor di testo", "Gentile signore, le scrivo per", "Reclamo", "in cima"),
       ("Add a heading to the open note: Shopping", "area di testo", "Editor di testo", "bread milk", "Shopping", "in cima"),
       ("Aggiungi il titolo della canzone alla lista aperta", "area di testo", "Editor di testo", "Azzurro, Volare", "Con te partirò", "in fondo"),
       ("Aggiungi burro dopo latte nella lista che ho aperto", "area di testo", "Editor di testo", "pane latte uova", "burro", "fermo"), ("Aggiungi burro alla seconda riga della lista aperta", "area di testo", "Editor di testo", "pane latte uova", "burro", "fermo"),
       ("Metti Marta sotto Anna nella lista aperta", "area di testo", "Editor di testo", "Anna Luca", "Marta", "fermo"), ("Nelle note di Anna scrivi che ha pagato dopo la fattura", "campo di testo", "Note", "fattura n. 12", "ha pagato dopo la fattura", "in fondo"),
       ("Aggiungi alla nota aperta che ci vediamo dopo la scuola", "area di testo", "Editor di testo", "Portare a scuola i libri", "ci vediamo dopo la scuola", "in fondo"), ("Aggiungi uova alla lista e prima di chiudere salva", "area di testo", "Editor di testo", "pane latte", "uova", "in fondo")], campo, "scrivere dove c'e' gia' qualcosa")
_con = lambda *c: campo(*c, sostituisci=True)  # noqa: E731
tutti([("Aggiungi uova in fondo alla lista che ho aperto", "area di testo", "Editor di testo", "pane latte", "uova", "in fondo"), ("Aggiungi uova alla lista che ho aperto", "area di testo", "Editor di testo", "pane latte", "pane latte uova", "al posto"),
       ("Aggiungi un titolo alla lettera aperta: Reclamo", "area di testo", "Editor di testo", "Gentile signore, le scrivo per", "Reclamo", "in cima"), ("Aggiungi burro dopo latte nella lista che ho aperto", "area di testo", "Editor di testo", "pane latte uova", "burro", "fermo"),
       ("Nel blocco note aperto cancella tutto e scrivi solo uova", "area di testo", "Editor di testo", "pane latte", "uova", "al posto"), ("Alle note di Anna aggiungi: ha pagato", "campo di testo", "Note", "Cliente dal 2019", "ha pagato", "in fondo")],
      _con, "«aggiungi», e l'AI scrive con «sostituisci»")
for nome, si in (("Testo da cercare", True), ("Find what:", True), ("Cerca in Documenti", True), ("Suchbegriff", True), ("Note", False), ("Codice cliente", False), ("Titolo", False)):
    ver(parole_pc.di_ricerca(nome) is si, f"«{nome}» {'e' if si else 'non e'} una casella di ricerca")
ver(not parole_pc.BARRA.search("Testo da cercare"), "ma dove c'e' da pagare Invio parte solo dalle caselle di ricerca sicure")
# un nome giusto, di un altro strumento, non si «corregge» in uno che gli somiglia: «testo» diventava «tasto» e non si scriveva niente
ver(SG.chiavi({"numero": 3, "nome": "Note", "testo": "ha pagato"}, {"numero", "nome", "tasto", "doppio"}).get("testo") == "ha pagato", "«testo» in un clic non diventa «tasto»")
ver(SG.chiavi({"nome": "Note", "testro": "ha pagato"}, {"nome", "testo"}) == {"nome": "Note", "testo": "ha pagato"}, "«testro» invece e' «testo»")

# ------------------------------------------------------------------ un documento nuovo: quanti, dove, con che nome
tutti([("Scrivimi in Word una lettera di sollecito per Mario Rossi e una per Anna Bianchi, mettile nei Documenti", True), ("fammi in Word un riassunto e una traduzione in inglese, salvali nei Documenti", True), ("Preparami due lettere di sollecito in Word", True),
       ("Write a letter for Bob and another one for Ann in Word", True), ("Fammi un documento Word per ogni cliente", True),
       ("Nella cartella Scontrini, nei Documenti, ci sono cinque ricevute in PDF: fammi un foglio Excel con la data, il negozio e l'importo di ognuna.", False), ("Fammi un foglio Excel con le entrate e le uscite di dicembre", False),
       ("Scrivimi in Word una lettera al condominio e salvala nei Documenti", False)], lambda t: bool(N.piu_d_uno(t)), "quanti documenti vuole")
SUL_PC = {"pc_utente": True, "luogo_pc": {"pc": "p", "pc_nome": "PC1", "cartella": "C:/x", "tipo": "sessione"}}
_dove = lambda t: (N.dove(SUL_PC, t) or [""])[0] if N.serve(SUL_PC, t) else "chat"  # noqa: E731
tutti([("Scrivi una lettera al comune e salvala sul desktop col nome lettera comune", "Desktop"), ("Crea una presentazione sul desktop publishing", "Documenti"), ("Fammi una presentazione sui documenti medievali", "Documenti"),
       ("Scrivi in Word una ricerca sulla musica barocca", "Documenti"), ("Crea un foglio Excel delle spese nella cartella Casa dei Documenti", "Documenti/Casa"), ("Crea un foglio Excel delle spese nella cartella Casa", "Casa"),
       ("Fammi un preventivo in Word: il cliente vuole la scrivania in ufficio", "Documenti"), ("Fammi una lettera di disdetta, non salvarla sul computer", "chat"), ("Fammi un Word ma non metterlo sul desktop, dammelo qui", "chat"),
       ("Scrivi una lettera in Word, la stampo io: non serve che la salvi nei documenti", "chat"), ("Scrivi una lettera al padrone di casa e mandamela per email", "chat"), ("Create a Word letter and put it on my desktop", "Desktop"),
       ("Erstelle ein Word-Dokument und speichere es auf dem Desktop", "Desktop"), ("Crea un documento Word y guárdalo en el escritorio", "Desktop")], _dove, "dove va un documento nuovo")
_nome = lambda t: N.nome(t, "TITOLO", ".docx")  # noqa: E731
tutti([("Scrivi una lettera al comune e salvala sul desktop col nome lettera comune", "lettera comune.docx"), ("Crea una lettera col nome del cliente in alto e mettila nei Documenti", "TITOLO.docx"),
       ("Scrivi in Word una lettera col nome Mario Rossi in fondo e mettila nei Documenti", "TITOLO.docx"), ("Fammi in Excel una tabella col nome, il cognome e l'età, e mettila nei Documenti", "TITOLO.docx"),
       ("Fammi un Word nei Documenti con titolo Bilancio 2026", "Bilancio 2026.docx"), ("Crea un Word con il testo che hai scritto prima e chiamalo prova", "prova.docx"),
       ("Scrivi una disdetta della palestra e salvala sul desktop come «Disdetta palestra»", "Disdetta palestra.docx"), ('Scrivi una lettera e salvamela nei Documenti come "lettera zia"', "lettera zia.docx"),
       ("Write a letter and save it on my desktop as «Gym letter»", "Gym letter.docx"), ("Fammi il riassunto e salvalo come riassunto storia.docx sul desktop", "riassunto storia.docx"),
       ("Speichere es auf dem Desktop als „Kündigung“", "Kündigung.docx"), ("Fammi una lettera e salvala sul desktop come pdf", "TITOLO.docx"), ("Fammi una lettera e salvala sul desktop come l'altra volta", "TITOLO.docx"),
       ("Fammi una lettera e salvala nei documenti come bozza", "TITOLO.docx"), ("Salvala sul desktop. Come «bozza» va bene?", "TITOLO.docx")], _nome, "come si chiama")

# ------------------------------------------------------------------ i programmi che si aprono da soli: proprio quello
tutti([("Teams", "Microsoft Teams", 2), ("Teams", "MSTeams", 2), ("Teams", "Steam", 0), ("Word", "1Password", 0), ("Drive", "OneDrive", 1), ("One Drive", "OneDrive", 3), ("Google Drive", "OneDrive", 0), ("Password", "1Password", 1), ("Steam Link", "Steam", 1),
       ("Discord Canary", "Discord", 1), ("Edge", "MicrosoftEdgeAutoLaunch_5F2A", 2), ("Chrome", "GoogleChromeAutoLaunch_AB12", 2), ("Spotify", "Spotify", 3), ("note", "Send to OneNote", 1), ("Note", "Note Verdolini", 2), ("Телеграм", "Телеграм", 3)],
      da_soli._somiglia, "Teams non e' Steam")
r = da_soli.pronta("Quando accendo il computer si apre sempre da solo Note Verdolini. Non voglio più che lo faccia.")
ver('"valore": "togli Note Verdolini"' in r, "«non voglio piu' che si apra»: la chiamata, col nome intero", r)
r = da_soli.pronta("Fai partire Spotify all'avvio del computer")
ver('"valore": "metti Spotify"' in r, "e il contrario", r)
for detto in ("All'avvio della riunione apri la presentazione", "Che tempo fa domani?", "Il computer non smette di aprire finestre"):
    ver('"valore": "togli' not in da_soli.pronta(detto) and '"valore": "metti' not in da_soli.pronta(detto), f"nessun programma da togliere in «{detto}»", da_soli.pronta(detto))

# ------------------------------------------------------------------ una cosa rifiutata non e' riuscita, e un appunto dell'app non e' una richiesta
for detto, fallito in (("PC1: NON FATTO: «Steam» non e' quello.", True), ("NON CAMBIATO: nel testo non c'e' «Rossi».", True), ("PC1: Fatto e controllato: «Spotify» non si apre piu' da solo.", False), ("Cambiato 3 volte, controllato.", False)):
    ver(bool(ragionamento._RE_FALLITO.search(detto)) is fallito, f"{'non e riuscito' if fallito else 'e riuscito'}: «{detto[:50]}»")
for detto, si in (("PROBLEMA (nota automatica dell'app, non dell'utente): hai aperto due volte la stessa pagina.", True), ("QUADERNO DI LAVORO (nota automatica dell'app): si apre da solo Spotify", True), ("Ho un problema: si apre da solo Spotify", False)):
    ver(bool(testo_interno.e_una_nota(detto)) is si, f"{'appunto dell app' if si else 'parole dell utente'}: «{detto[:50]}»")

# ------------------------------------------------------------------ la cartella che si chiama davvero «bin»
r = da_un_file.al_posto_giusto({"azione": "sposta", "file": ["tool.txt"], "cartella": "Desktop", "in": "bin"}, "Sposta tool.txt nella cartella bin sul desktop")
ver(r["azione"] == "sposta" and r["in"] == "Desktop/bin", "«nella cartella bin»: e' una cartella, non il Cestino", r)
r = da_un_file.al_posto_giusto({"azione": "sposta", "file": ["tool.txt"], "cartella": "Desktop", "in": "bin"}, "Move tool.txt to the bin")
ver(r["azione"] == "cestina", "«to the bin»: il Cestino", r)

# ------------------------------------------------------------------ due cose in una frase
for q in ("Scrivimi un messaggio per Marta e poi crea una cartella Fatture sul desktop",):
    ver(not testo_in_chat.solo_testo(q), f"vuole anche altro: «{q}»")

# ------------------------------------------------------------------ accanto al titolo, i pulsanti veri restano
righe = [("n | Rubrica", 10, 4, 120, 16), ("x", 300, 5, 10, 14), ("Salva", 200, 5, 50, 15), ("Nome", 10, 60, 60, 16), ("Anna", 10, 90, 60, 16), ("Marta", 10, 120, 60, 16)]
r = [x[0] for x in a_vista._senza_titolo(righe, "Rubrica")]
ver("Salva" in r and "x" not in r and "n | Rubrica" not in r and "Nome" in r, "letta dall'immagine: via il titolo e la X, non «Salva»", r)

print(f"{'TUTTO OK' if all(esiti) else 'CI SONO ERRORI'} ({sum(esiti)}/{len(esiti)})")
sys.exit(0 if all(esiti) else 1)
