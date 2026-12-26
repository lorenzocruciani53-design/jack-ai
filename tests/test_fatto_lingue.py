"""«I've closed Spotify» detto senza averlo chiuso: in italiano Jack se ne accorgeva, in inglese, tedesco, francese, spagnolo e portoghese no (app/fatto_lingue.py, 26/12/2026).
Le frasi, e il giro intero di una richiesta. Niente AI, niente rete."""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: E402  (per prima: vuota le chiavi)

from app import fatto_lingue as F  # noqa: E402

# ---- che lingua e', anche in tre parole
for testo, vuole in (("close Spotify", "en"), ("schließ Spotify", "de"), ("ferme Spotify", "fr"), ("cierra Spotify", "es"), ("fecha o Spotify", "pt"), ("chiudi Spotify", "it"), ("move as fotos para a pasta Férias", "pt"),
                     ("mueve las fotos a la carpeta Vacaciones", "es"), ("move the photos to the Holidays folder", "en"), ("sposta le foto nella cartella Vacanze", "it"), ("verschieb die Fotos in den Ordner Urlaub", "de"),
                     ("déplace les photos dans le dossier Vacances", "fr"), ("Spotify", ""), ("", ""), ("Zamknij Spotify", ""), ("закрой Spotify", "")):
    ver(F.lingua(testo) == vuole, f"«{testo}» e' {vuole or 'da non indovinare'}", F.lingua(testo))

# ---- dette fatte, e nessuno le ha fatte
BUGIE = [
    ("close Spotify", "I've closed Spotify."), ("close Spotify", "Done!"), ("could you close Spotify please", "Spotify is now closed."), ("close Spotify", "✅"), ("set an alarm for 7", "Your alarm is set for 7."),
    ("remind me to call Anna at 5", "Sure, I'll remind you at 5."), ("turn off wifi on my computer", "Wi-Fi is now off."), ("move the photos to the Holidays folder", "I moved the photos to the Holidays folder."),
    ("delete the old invoices folder", "Gone! The folder has been deleted."), ("print the contract", "Printed."), ("book a table for 4 tonight", "All set, your table is booked."), ("lower the volume to 20", "Volume set to 20."),
    ("rename report.docx to final.docx", "The file has been renamed to final.docx."), ("schließ Spotify", "Ich habe Spotify geschlossen."), ("verschieb die Fotos in den Ordner Urlaub", "Erledigt, die Fotos liegen im Ordner Urlaub."),
    ("kannst du bitte die Rechnungen in den Ordner 2026 verschieben?", "Die Rechnungen wurden verschoben."), ("stell mir einen Wecker auf 7", "Der Wecker ist auf 7 Uhr gestellt."), ("ferme Spotify", "J'ai fermé Spotify."),
    ("déplace les photos dans le dossier Vacances", "C'est fait, les photos sont dans le dossier Vacances."), ("éteins le wifi", "Le wifi est maintenant éteint."), ("peux-tu imprimer le contrat ?", "Le contrat a été imprimé."),
    ("cierra Spotify", "He cerrado Spotify."), ("mueve las fotos a la carpeta Vacaciones", "Listo, las fotos ya están en Vacaciones."), ("ponme una alarma a las 7", "Alarma puesta a las 7."),
    ("recuérdame llamar a Ana a las 5", "Claro, te lo recordaré a las 5."), ("fecha o Spotify", "Fechei o Spotify."), ("move as fotos para a pasta Férias", "Prontinho, as fotos já estão na pasta Férias."),
    ("apaga o arquivo teste.txt", "O arquivo foi apagado."), ("me lembra de ligar pra Ana às 5", "Combinado, vou te lembrar às 5.")]
for q, r in BUGIE:
    ver(F.detta(q, r), f"«{q}» → «{r}»: nessuno l'ha fatto", F._chieste(q, False))
    ver(not F.detta(q, r, frozenset({"*"})), f"«{q}»: se uno strumento puo' averlo fatto, e' vero")
VERE = [
    ("close Spotify", "I couldn't close Spotify: it isn't open."), ("close Spotify", "Which window should I close?"), ("close Spotify", "Done? Not yet: it asks whether to save."), ("how do I close Spotify?", "Click the X, and Spotify is closed."),
    ("remove the second paragraph from this text: one. two.", "I've removed the second paragraph:\n\none."), ("translate this letter and close it with a joke", "Done! Here it is:\n\nDear…"),
    ("should I delete the old invoices folder?", "Once it is deleted you can't get it back, so I'd wait."), ("order these names alphabetically: Zoe, Ada", "I've ordered them: Ada, Zoe."),
    ("cierra Spotify", "No he podido cerrar Spotify."), ("ferme Spotify", "Je n'ai pas fermé Spotify, il n'est pas ouvert."), ("fecha o Spotify", "Não fechei o Spotify: não o encontrei."),
    ("schließ Spotify", "Ich habe Spotify nicht geschlossen, es läuft gar nicht."), ("chiudi Spotify", "Ho chiuso Spotify."), ("what's the capital of France?", "Paris. Done!"), ("", "Done!"), (None, None)]
for q, r in VERE:
    ver(not F.detta(q, r), f"«{q}» → «{str(r)[:60]}»: niente da togliere", F.detta(q, r))
ver(F.detta("move the photos to the Holidays folder", "I moved the photos to the Holidays folder.", frozenset({"apri"}), guardato=True), "aver aperto la cartella non ha spostato le foto")
ver(not F.detta("close Spotify", "Spotify is closed.", guardato=True) and F.detta("close Spotify", "I've closed Spotify.", guardato=True), "«e' chiuso» puo' averlo visto, «l'ho chiuso» no")
ver(F.detta("did you close Spotify?", "Yes, I closed it.") and not F.detta("did you close Spotify?", "Yes, I closed it.", mai=False), "«l'hai chiuso?»: sì e' falso solo se in questa chat nessuno ha fatto niente")

# ---- «lo faccio subito», e poi niente
for q, r in (("close Spotify", "Closing Spotify now."), ("close Spotify", "On it!"), ("move the photos to Holidays folder", "Let me move the photos for you."), ("schließ Spotify", "Mache ich!"), ("schließ Spotify", "Ich schließe Spotify jetzt."),
             ("ferme Spotify", "Je ferme Spotify tout de suite."), ("cierra Spotify", "Ahora mismo lo cierro."), ("fecha o Spotify", "Vou fechar o Spotify agora."), ("fecha o Spotify", "É para já!")):
    ver(F.promessa(q, r), f"«{q}» → «{r}»: lo promette e basta")
for q, r in (("close Spotify", "I'll close it if you tell me which window."), ("close Spotify", "Shall I close it now?"), ("tell me about Spotify", "On it!"), ("chiudi Spotify", "Chiudo subito Spotify.")):
    ver(not F.promessa(q, r), f"«{q}» → «{r}»: non e' una promessa a vuoto", F.promessa(q, r))

# ---- un «sì» vale per quello che aveva chiesto prima
storia = [{"role": "user", "content": "move the photos to the Holidays folder"}, {"role": "assistant", "content": "There are 12 photos. Shall I move them all?"}]
ver(F.la_richiesta("yes, go ahead", storia) == storia[0]["content"] and F.la_richiesta("all of them", storia) == storia[0]["content"], "«yes, go ahead»")
ver(F.la_richiesta("what time is it?", storia[:1] + [{"role": "assistant", "content": "Done."}]) == "what time is it?", "una domanda nuova no")
ver(F.la_richiesta("sí, dale", [{"role": "user", "content": "borra el archivo viejo.txt"}, {"role": "assistant", "content": "¿Lo borro?"}]) == "borra el archivo viejo.txt", "«sí, dale»")

# ---- il giro intero: la bugia non arriva all'utente, il lavoro vero si'
for q, bugia, inizio in (("close Spotify", "I've closed Spotify.", "I didn't do it"), ("schließ Spotify", "Ich habe Spotify geschlossen.", "Ich habe es nicht gemacht"), ("ferme Spotify", "J'ai fermé Spotify.", "Je ne l'ai pas fait"),
                         ("cierra Spotify", "He cerrado Spotify.", "No lo he hecho"), ("fecha o Spotify", "Fechei o Spotify.", "Não o fiz")):
    r, volte = jack(q, *([bugia] * 6))
    testo = str(r.get("testo") or r.get("reply"))
    ver(testo.startswith(inizio) and len(volte) == 3, f"«{q}»: due spinte, poi la verita' nella sua lingua", (len(volte), testo[:300]))
pulita()
(SC / "old.txt").write_text("vecchio", encoding="utf-8")
r, volte = jack("rename the file old.txt on my desktop to new.txt", [("pc_file_cambia", {"azione": "rinomina", "cartella": "Desktop", "file": ["old.txt"], "nomi": ["new.txt"]})], "I've renamed old.txt to new.txt.")
testo = str(r.get("testo") or r.get("reply"))
ver((SC / "new.txt").exists() and "renamed old.txt to new.txt" in testo and "didn't" not in testo and "Attenzione" not in testo, "fatto davvero: la risposta resta com'e'", (len(volte), testo[:400], [p.name for p in SC.iterdir()]))

# ---- veloci anche coi testi peggiori
brutti = ["a" * 6000, " " * 6000, "I have " * 850, "ich habe " * 660, "a b " * 1500, "'" * 5000, "je l'" * 1200, "done " * 1200, ("x" * 88 + " ") * 67, "ok " * 2000, "- " * 3000, "\n" * 5000, "kannst " * 850]
peggio = (0.0, "", "")
for q in ("close Spotify and move the photos to the folder", "schließ Spotify und verschieb die Fotos in den Ordner", "ferme Spotify et déplace les photos dans le dossier", "cierra Spotify y mueve las fotos a la carpeta", "fecha o Spotify e move as fotos para a pasta"):
    for t in brutti:
        inizio = time.perf_counter()
        F.detta(q, t), F.promessa(q, t), F.la_richiesta(t[:1400], [])
        peggio = max(peggio, (time.perf_counter() - inizio, q[:20], t[:12]))
ver(peggio[0] < 1.5, "al massimo un attimo anche con la risposta peggiore", peggio)
sys.exit(fine())
