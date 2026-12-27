"""Un comando che scrive solo delle parole in un file passa da pc_file_cambia, con tutte le sue guardie (app/scritto_dal_prompt.py, 26/12/2026). Nessun comando eseguito, niente rete."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
from casa_finta import DOC, DOMANDE, fine, jack, pulita, ver

import time

from app import scritto_dal_prompt as S

QUI = "C:\\Users\\Marta\\Documents\\Mostra\\Cartellini"
LI = "C:/Users/Marta/Documents/Mostra/Cartellini"
for comando, file, testo, altro in (
        (f'cd "{QUI}" && type nul > "Il cortile.txt" && echo Il cortile > "Il cortile.txt" && echo Aldo Renzi >> "Il cortile.txt" && echo acquerello >> "Il cortile.txt" && echo 30 x 40 cm >> "Il cortile.txt"',
         f"{LI}/Il cortile.txt", "Il cortile\nAldo Renzi\nacquerello\n30 x 40 cm", {}),
        (f'cd "{QUI[:-11]}" && type nul > "mancanti.txt" && echo Ritratto di Nora: manca la tecnica >> "mancanti.txt" && echo Ultimo treno: mancano le misure >> "mancanti.txt"',
         f"{LI[:-11]}/mancanti.txt", "Ritratto di Nora: manca la tecnica\nUltimo treno: mancano le misure", {}),
        (f'echo Vento > "{QUI}\\Vento.txt"', f"{LI}/Vento.txt", "Vento", {}), (f'echo Vento>{QUI}\\Vento.txt', f"{LI}/Vento.txt", "Vento", {}), (f'cd /d "{QUI}" & echo Vento> Vento.txt& echo pastello>> Vento.txt', f"{LI}/Vento.txt", "Vento\npastello", {}),
        (f'(echo Vento& echo Livia Sarti& echo.& echo pastello) > "{QUI}\\Vento.txt"', f"{LI}/Vento.txt", "Vento\nLivia Sarti\n\npastello", {}), (f'echo collezione privata >> "{QUI}\\Vento.txt"', f"{LI}/Vento.txt", "collezione privata", {"in_fondo": True}),
        (f'> "{QUI}\\Vento.txt" echo Vento', f"{LI}/Vento.txt", "Vento", {}), (f'chcp 65001 > nul && echo Perché no? > "{QUI}\\Vento.txt"', f"{LI}/Vento.txt", "Perché no?", {}), (f'echo "Vento" > "{QUI}\\Vento.txt"', f"{LI}/Vento.txt", "Vento", {}),
        ('echo latte > "%USERPROFILE%\\Desktop\\spesa.txt"', "~/Desktop/spesa.txt", "latte", {}), (f"powershell -Command \"Set-Content -Path '{QUI}\\Vento.txt' -Value 'L''onda' -Encoding UTF8\"", f"{LI}/Vento.txt", "L'onda", {}),
        (f"powershell -NoProfile -Command \"'Vento' | Out-File -FilePath '{QUI}\\Vento.txt' -Encoding utf8 -Append\"", f"{LI}/Vento.txt", "Vento", {"in_fondo": True}), (f"Add-Content -Path '{QUI}\\Vento.txt' -Value 'pastello'", f"{LI}/Vento.txt", "pastello", {"in_fondo": True}),
        ('cd "C:\\Users\\Marta\\Documents" && cd Mostra && echo # Opere > "note.md"', "C:/Users/Marta/Documents/Mostra/note.md", "# Opere", {})):
    atteso = {"azione": "scrivi", "file": [file], "testo": testo, **altro}
    ver(S.file_da_scrivere(comando) == atteso, f"si scrive: {comando[:110]}", S.file_da_scrivere(comando))
ver(S.file_da_scrivere("cd ~/Documents/Mostra && echo 'Vento' > Vento.txt && echo \"Livia Sarti\" >> Vento.txt", windows=False) == {"azione": "scrivi", "file": ["~/Documents/Mostra/Vento.txt"], "testo": "Vento\nLivia Sarti"}, "e su un Mac")
for comando in (f'echo %DATE% > "{QUI}\\a.txt"', f'echo $nome > "{QUI}\\a.txt"', f'echo a^&b > "{QUI}\\a.txt"', 'echo ciao | clip', f'dir > "{QUI}\\elenco.txt"', f'echo a > "{QUI}\\a.txt" && echo b > "{QUI}\\b.txt"', 'echo Vento > "Vento.txt"', 'echo Vento > "Mostra\\Vento.txt"',
                f'echo a > "{QUI}\\a.csv"', f'echo a > "{QUI}\\a.bat"', f'echo a > "{QUI}\\a.py"', f'cd "{QUI}" && python fai.py && echo fatto > "log.txt"', f'for %f in (*.txt) do echo x >> "{QUI}\\a.txt"', f'mkdir "{QUI}\\Scaduti"', f'type "{QUI}\\a.txt"', f'type nul > "{QUI}\\a.txt"',
                f'echo a > "{QUI}\\a.txt" && del "{QUI}\\b.txt"', f'echo a 2> "{QUI}\\a.txt"', f'echo a > "{QUI}\\a.txt" 2>&1', 'echo flask > "C:\\Users\\Marta\\Documents\\sito\\requirements.txt"', 'echo x > "C:\\Windows\\Temp\\a.txt"', 'echo x > "C:\\Users\\Marta\\AppData\\Local\\a.txt"',
                'echo x > "C:\\Users\\Marta\\Documents\\Jack Code\\prova\\a.txt"', 'echo x > "C:\\Users\\Marta\\Documents\\..\\a.txt"', f'echo "a > "{QUI}\\a.txt"', f'(echo a > "{QUI}\\a.txt"', f'echo a > "{QUI}\\*.txt"', "echo off", "@echo off", "echo", "", None, 7, "git commit -m \"echo a > b.txt\"",
                f"powershell -Command \"Set-Content -Path '{QUI}\\a.txt' -Value (Get-Date)\"", f"powershell -Command \"$x='a'; Set-Content -Path '{QUI}\\a.txt' -Value 'b'\"", f'cd "{QUI}"\necho a > a.txt'):
    ver(S.file_da_scrivere(comando) is None, f"resta un comando: {str(comando)[:110]}", S.file_da_scrivere(comando))
ver(S.file_da_scrivere(f'echo a > "{QUI}\\a.txt"', "C:\\Users\\Marta\\Documents\\Mostra") is None, "nella cartella aperta in Jack Code i file sono del programma")
ver(S.file_da_scrivere("echo $HOME > ~/Documents/a.txt", windows=False) is None and S.file_da_scrivere("echo a; rm x > ~/Documents/a.txt", windows=False) is None and S.file_da_scrivere("echo * > ~/Documents/a.txt", windows=False) is None, "sul Mac le stelle e le variabili si aprono")

# ---- la richiesta intera: il comando non parte, il file lo scrive pc_file_cambia, e quello dell'utente resta com'e'
COMANDI, _vero = [], H.collegamento_pc.chiedi


async def _senza_comandi(utente, pc, azione, a=None, attesa=0, **k):
    if azione in ("comando", "comando_pc", "attivita_avvia"):   # mai eseguirne uno vero
        COMANDI.append(str((a or {}).get("comando")))
        return {"ok": True, "testo": "(fatto)", "codice": 0}
    return await _vero(utente, pc, azione, a, attesa=attesa, **k)

H.collegamento_pc.chiedi = _senza_comandi
S._DELL_UTENTE = S.re.compile(r"(?i).*/(?:Marta)/(?:Documenti|Desktop)/")   # la casa finta non sta sotto C:/Users
CARTELLINI = DOC / "Mostra" / "Cartellini"
LI = str(CARTELLINI)
CHIESTO = "Scrivi un file di testo Vento.txt nella cartella Cartellini, dentro Mostra nei Documenti, con il titolo e l'autore: Vento, Livia Sarti."


def mostra():
    pulita()
    COMANDI.clear()
    CARTELLINI.mkdir(parents=True)
    (CARTELLINI / "Notturno.txt").write_text("il mio", encoding="utf-8")


detti = lambda volte: [str(m.get("content"))[:400] for m in volte[-1] if m.get("role") == "tool"]  # noqa: E731
mostra()
r, volte = jack(CHIESTO, [("esegui_comando", {"comando": f'cd "{LI}" && type nul > "Vento.txt" && echo Vento > "Vento.txt" && echo Livia Sarti >> "Vento.txt"', "secondi": 30})], "Ho scritto Vento.txt.")
ver(not COMANDI and (CARTELLINI / "Vento.txt").read_text("utf-8").splitlines() == ["Vento", "Livia Sarti"] and "Scritto Documenti/Mostra/Cartellini/Vento.txt" in " ".join(detti(volte)), "nessun comando: il file lo scrive pc_file_cambia", (COMANDI, detti(volte), list(CARTELLINI.glob("*"))))
mostra()
r, volte = jack(CHIESTO + " Quelli che ci sono già lasciali come sono.", [("esegui_comando", {"comando": f'echo Notturno, 50 x 50 cm > "{LI}\\Notturno.txt"', "secondi": 30})], "Fatto.")
ver(not COMANDI and (CARTELLINI / "Notturno.txt").read_text("utf-8") == "il mio" and any(x.startswith("NON CAMBIATO") for x in detti(volte)), "e quello da lasciare com'e' resta com'e'", (COMANDI, detti(volte)))
mostra()
H.RISPOSTA[0] = "L'utente NON ha dato il permesso."
r, volte = jack("Riscrivi Notturno.txt, che sta in Documenti, Mostra, Cartellini: dentro ci deve essere solo la parola Sera", [("esegui_comando", {"comando": f'echo Sera > "{LI}\\Notturno.txt"', "secondi": 30})], "Non l'ho cambiato.")
ver(not COMANDI and DOMANDE and "al posto di quello che c'e'" in str(DOMANDE) and (CARTELLINI / "Notturno.txt").read_text("utf-8") == "il mio", "«>» sopra a un file dell'utente: si chiede, come sempre", (COMANDI, DOMANDE, detti(volte)))
H.RISPOSTA[0] = ""
mostra()
r, volte = jack("Quanti file ci sono in Cartellini, nei Documenti?", [("esegui_comando", {"comando": f'dir "{LI}"', "secondi": 30})], "Ce n'è uno.")
ver(len(COMANDI) == 1, "un comando che guarda resta un comando", (COMANDI, detti(volte)))
for storto in ("echo " * 1600, "echo a > " * 900, "(" * 7000, "\"" * 7000, "echo a & " * 800, "cd " * 2500, "&" * 7999, "powershell " * 700, "echo " + "a " * 3900 + "> \"C:\\Users\\M\\Documents\\a.txt\"", "'" * 7000 + "| Out-File 'a'", "echo a" + " " * 7000 + "> b"):
    t = time.process_time()
    S.file_da_scrivere(storto), S.file_da_scrivere(storto, windows=False)
    ver(time.process_time() - t < 1.5, f"testi enormi: {storto[:24]!r}", time.process_time() - t)
fine()
