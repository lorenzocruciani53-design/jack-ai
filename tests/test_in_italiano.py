"""«Papierkorb leeren», «vide la corbeille», «lock my screen»: gli stessi strumenti che riceve chi scrive in italiano (26/12/2026).

Gli strumenti per il computer li sceglievano parole italiane: con un'AI piccola una richiesta in un'altra lingua ne trovava uno 6-11 volte su 30, in italiano 21 su 29. Qui niente AI e niente computer:
si guarda quali richieste diventano un lavoro sul PC, e quali strumenti restano nella richiesta corta."""
import os
import sys
import time

for nome in ("SUPABASE_URL", "SUPABASE_KEY", "NVIDIA_API_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY"):
    os.environ[nome] = ""
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from app import dieta, fatto_lingue, in_italiano, lavoro_pc, richieste_leggere  # noqa: E402

FALLITE = []
FATTE = 0


def ver(ok, detto):
    global FATTE
    FATTE += 1
    if not ok:
        FALLITE.append(detto)
        print("FAIL", detto)


# ---- le parole, al loro posto nella frase
for scritto, voluto in (
    ("close spotify pls", "chiudi spotify pls"), ("Papierkorb leeren bitte", "cestino svuota bitte"), ("vide la corbeille", "svuota la cestino"), ("Bloquea la pantalla, que viene mi jefe", "blocca la schermo, que viene mi jefe"),
    ("Esvazia-me a reciclagem", "svuota a cestino"), ("Lock my screen, I'm off to lunch", "blocca my schermo, I'm off to lunch"), ("Copy the Wedding folder onto the USB stick please", "copia the Wedding cartella onto the USB stick please"),
    ("Kopier den Ordner Hochzeit auf den USB-Stick", "copia den cartella Hochzeit auf den USB-Stick"), ("Copia la carpeta Boda al disco duro externo", "copia la cartella Boda al disco duro externo"),
):
    ver(in_italiano.traduci(scritto) == voluto, f"«{scritto}» → «{in_italiano.traduci(scritto)}»")
for italiano in ("svuota il cestino", "Sposta le foto da Download a Immagini", "che tempo fa domani?", "stampa le pagine da 3 a 7", "ok", "", "scrivi un file note.txt", "metti il volume a 20", "La mamma di Matteo non è allergica",
                 "apri il blocco note", "cancella le due versioni vecchie del mio curriculum"):
    ver(in_italiano.traduci(italiano) == "" and in_italiano.anche(italiano) == italiano, f"in italiano non cambia niente: «{italiano}» → «{in_italiano.traduci(italiano)}»")
for strano in (None, 12, ["x"], {"a": 1}, "\n", "   ", "👍", "日本語のファイルを開いて"):
    ver(in_italiano.traduci(strano) == "" and in_italiano.anche(strano) == strano, f"non si rompe con {strano!r}")

# ---- un lavoro sul computer, in tutte e sei le lingue
LAVORI = ("lock my screen", "wifi off please, I need to concentrate", "Could you move all the photos from Downloads into Pictures > Crete?", "is there any way you could dim the screen? my eyes are killing me",
          "Papierkorb leeren bitte", "Sperr den PC, ich geh kurz rüber zur Nachbarin", "Räum mal meinen Desktop auf, da blickt ja keiner mehr durch", "Fahr den Rechner in einer halben Stunde runter",
          "vide la corbeille", "Baisse le son, le petit vient de s'endormir", "Renomme le dossier « Nouveau dossier » en « Impôts 2025 », s'il te plaît.", "Tu pourrais ranger mon bureau ? Il y a des fichiers partout, je m'y retrouve plus",
          "Borra los duplicados de la carpeta Música", "sube el volumen que no oigo nada", "Apaga la compu a medianoche, que seguro me quedo dormido viendo la peli", "Ordena un poco el escritorio, que da pena verlo",
          "Esvazia-me a reciclagem", "desliga o computador daqui a uma hora, por favor", "Podia passar os recibos do ambiente de trabalho para a pasta Contabilidade, por favor?",
          "svuota il cestino", "blocca il PC, esco un attimo")
for t in LAVORI:
    ver(lavoro_pc.e_uso(t), f"un lavoro sul computer: «{t}»")
SUE = ("cancella le due versioni vecchie del mio curriculum, quella del 2019 e quella del 2021", "Fai una copia del contratto prima che ci metta le mani.", "togli le righe vuote dal file clienti", "Make a copy of the contract before I start messing with it.",
       "Tu peux classer mes photos par année ?", "Por favor, organiza las facturas por trimestre", "Faz-me uma cópia da tese para a pen", "Lösch bitte die doppelten Urlaubsfotos, also die mit (1) hinten dran.", "Apaga os ficheiros temporários, isto está lentíssimo")
for t in SUE:
    ver(lavoro_pc.e_uso(t, sue_cose=True), f"in una sessione senza una cartella scelta, le sue cose stanno su quel computer: «{t}»")
for t in ("togli la foto dalla pagina index.html", "aggiungi una riga di log alla funzione python", "remove the photo from index.html", "ajoute une ligne dans le script python"):
    ver(not lavoro_pc.e_uso(t, sue_cose=True), f"questo e' codice: «{t}»")

# ---- racconti, domande e testi da sistemare: come prima
ALTRO = ("my son deleted every single photo from our trip to Norway", "Finally deleted those 4,000 screenshots, took me all afternoon", "Does Windows 11 empty the recycle bin on its own?", "what does the Empty Recycle Bin button actually do",
         "Kann ich einen Termin verschieben, ohne dass die anderen das mitkriegen?", "Was macht der Knopf „Alle schließen“?", "mon chat a marché sur le clavier et a supprimé deux pages de mon mémoire", "Est-ce que je dois supprimer les anciens pilotes de l'imprimante ?",
         "¿Se puede cancelar un pedido que ya ha salido del almacén?", "por fin he ordenado el trastero, he llenado seis bolsas de basura", "O que acontece se eu desligar o computador a meio de uma cópia?", "a minha impressora só encrava quando estou com pressa",
         "ma femme a renommé tous mes dossiers avec des emojis, je ne retrouve plus rien")
for t in ALTRO:
    ver(not fatto_lingue.chiede_qualcosa(t) and not lavoro_pc.e_uso(t, sue_cose=True), f"non e' un ordine: «{t}»")
for t in ("Can you tidy up my desktop?", "kannst du bitte den Ordner umbenennen?", "Tu peux ouvrir le dossier ?", "¿Me instalas Zoom? Tengo una entrevista a las once", "Podes abrir a pasta?", "mia figlia ha cancellato le foto", "wifi off please"):
    ver(fatto_lingue.chiede_qualcosa(t), f"questa chiede: «{t}»")

# ---- gli strumenti dell'AI piccola
NOMI = ("ricerca_web", "leggi_pagina_web", "calcola", "crea_promemoria", "leggi_file", "scrivi_file", "modifica_file", "esegui_comando", "pc_file_leggi", "pc_file_cambia", "pc_foglio", "pc_impostazioni", "pc_apri", "pc_chiudi", "pc_elementi", "pc_clicca_elemento", "pc_comando",
        "pc_finestre", "pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi", "pc_messaggio", "musica", "calendario_crea", dieta.ALTRI)
STRUMENTI = [{"type": "function", "function": {"name": n, "description": n, "parameters": {"type": "object", "properties": {}}}} for n in NOMI]


def dati(chiesto, sul_pc=True):
    sistema = "JACK CODE. Questa chat e' una sessione.\n" + (f"{lavoro_pc.INIZIO} sul computer «PC1» (Windows)…" if sul_pc else "")
    return {s["function"]["name"] for s in richieste_leggere._strumenti_per_riserve([{"role": "system", "content": sistema}, {"role": "user", "content": chiesto}], STRUMENTI) or []}


for chiesto, serve in (("Papierkorb leeren bitte", "pc_file_cambia"), ("vide la corbeille", "pc_file_cambia"), ("baja el brillo de la pantalla", "pc_impostazioni"), ("mute the volume", "pc_impostazioni"), ("imprime as páginas 2 a 5", "pc_file_cambia"),
                       ("Add a row to the expenses sheet: 12 May, petrol, 54.30", "pc_foglio"), ("close photoshop", "pc_chiudi"), ("togli le righe vuote dal file clienti", "pc_foglio"), ("collega le cuffie bluetooth", "pc_comando"),
                       ("disinstalla quell'antivirus che rompe sempre", "pc_comando"), ("Installe-moi GIMP, j'ai des photos à retoucher", "pc_comando"), ("Remind me to water the plants every Sunday morning", "crea_promemoria"), ("sistemami quel coso", "pc_elementi")):
    ver(serve in dati(chiesto), f"«{chiesto}»: ci vuole {serve}, ha {sorted(dati(chiesto))}")
for chiesto in ("collega il database alla pagina di accesso", "connect the database to the login page", "svuota la memoria quando l'utente esce"):
    ver(not any(n.startswith("pc_") for n in dati(chiesto, sul_pc=False)), f"in un progetto di codice non arrivano gli strumenti del computer: «{chiesto}» {sorted(dati(chiesto, sul_pc=False))}")

# ---- mai lento, qualunque cosa ci sia scritta
inizio = time.perf_counter()
for quale in in_italiano._COLONNA:
    for pezzo in ("turn a b c d ", "x.", "a-", "starte ", "envoi", "1 ", "manda "):
        in_italiano._cerca(quale).sub(in_italiano._in_italiano, (pezzo * 6000)[:6000])
durata = time.perf_counter() - inizio
ver(durata < 8, f"35 testi scritti apposta per rallentarlo: {durata:.2f} s")
ver(len({r[0] for r in in_italiano._GLOSSARIO}) >= 50 and all(len(r) == 6 and all(r) for r in in_italiano._GLOSSARIO), "ogni parola c'e' in tutte e cinque le lingue")

print(f"{FATTE - len(FALLITE)}/{FATTE} prove passate" + ("" if FALLITE else " - TUTTO OK"))
sys.exit(bool(FALLITE))
