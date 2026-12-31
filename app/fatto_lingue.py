"""«I've closed Spotify», «Ich habe die Fotos verschoben», «Listo, volumen al 20»: detto in un'altra lingua, e nessuno l'ha fatto (26/12/2026).

In italiano se ne accorgono azioni_pc, detto_fatto e quale_fatto. In inglese, tedesco, francese, spagnolo e portoghese passava tutto, tranne i messaggi mandati.
Qui si guardano insieme la richiesta e la risposta: ha chiesto di chiudere, e la risposta dice «closed». Che nessuno strumento l'abbia fatto lo dice verita.py.
Nel dubbio si tace: un testo riscritto nella chat («I've removed the second paragraph») e' un lavoro vero, e togliere una frase vera e' un difetto uguale.
Solo regole, niente AI. Le ricerche si preparano la prima volta che serve quella lingua: all'avvio non costano niente."""
from __future__ import annotations

import functools
import re

from . import fine_sito

LINGUE = ("en", "de", "fr", "es", "pt")
_CHIEDE_MASSIMO, _RISPOSTA_MASSIMA = 1500, 6000

# ------------------------------------------------------------------ che lingua e'
# Le parole che si usano sempre, e i verbi che si danno a Jack. Una che sta in piu' lingue conta meno.
_PAROLE = {
    "it": "a il lo la gli le un una uno di che non è sono ho hai ha del dello della dei degli delle nel nella nei nelle al allo alla ai alle per con su sul sulla da dal dalla questo questa mi ti ci si più come fatto adesso ora "
          "ecco puoi cosa e ed ma o se anche tutto tutti chiudi apri metti sposta manda scrivi cancella salva stampa spegni accendi ricordami svegliami prenota ordina l'ho già niente dove quale file ciao grazie "
          "svuota cestino copia scarica installa abbassa alza quello quella quelli molto meno però perché quando come suo sua oggi domani ieri sera mattina ore voglio devo potresti compra annulla collega rinomina "
          "in i ne lì qui poi così dello dagli dalle dallo dai agli sulle sugli sullo sui coi col chi dopo prima sotto sopra quanto quanta quanti quante quali dimmi fammi guarda trova cerca senza solo fra tra nessuno nessuna deve devono "
          "posso può siamo era erano altro altra altri altre ogni ognuno vorrei cambia aggiungi togli segna volta volte giorno giorni mese mesi anno anni nome casa telefono elenco ancora mai sei ci siano",
    "en": "the a an and to of in on is are was i i've i'm i'll you your it it's that this for with from my me please done have has been can could would will not don't what how close open turn move send set make put delete remove "
          "rename print book save create add change write remind wake them all now there here into up off down closed moved opened did "
          "as same last time one two some any our their we he she they but if so or by about out get got go going need want like just see know take more very good new old every each other first right hey hi hello thanks thank "
          "sure okay yes play cancel order buy empty copy download install mute lower raise lock tomorrow today tonight morning evening which when where who sorry again also still keep",
    "de": "der die das den dem des ein eine einen einem und ich du sie es ist sind war nicht zu im in auf mit von für bitte mir mein meine meinen habe hab hast hat wurde wurden dass aus an am auch jetzt schließ schließe öffne mach "
          "stell schalte verschieb verschiebe schreib lösch lösche druck drucke speicher buche bestell erinnere weck erledigt fertig kannst könntest alle ordner datei "
          "schließen öffnen machen stellen schalten verschieben schreiben löschen drucken speichern buchen bestellen erinnern wecken umbenennen "
          "leeren papierkorb ton alles außer noch mal kannste kopfhörer verbinden trag deine deinen dein wird werden kann man wir ihr uns euch nur schon sehr mehr oder wenn als wie wo wer um bei nach vor über unter durch ohne ins vom beim "
          "heute morgen gestern abend uhr neu neue neuen alt alte alten lad lade räum leer leere buch bestell kündige installier kopier benenn musik spiel leiser lauter sperr geleert eingetragen gerade gleich sofort",
    "fr": "le la les un une des et je j'ai tu vous il est sont pas de du dans sur avec pour ce cette ces mon ma mes s'il plaît plait c'est été au aux que qui ferme ouvre mets déplace écris supprime enregistre imprime éteins "
          "allume réserve commande rappelle réveille peux pourrais fait voilà stp svp fermé tout dossier fichier l'ai fermer ouvrir mettre déplacer écrire supprimer enregistrer imprimer éteindre allumer réserver commander renommer veux moi "
          "n'est cet aucun aucune l'est d'un d'une qu'il qu'on ça vide corbeille coupe vire casque connecte verrouille baisse monte son ranger range copie télécharge annule tous toutes toute même mêmes très bien plus moins encore ici là où comme ou mais donc ne ni leur leurs notre nos votre "
          "vos ils elles on nous demain hier matin soir heure heures musique renomme installe vidée coupé supprimées sont",
    "es": "a el la los las un una unos y yo he ha han es está están no de del en con por para que mi mis tu esto esta este favor ya lo al se cierra abre pon mueve escribe envía borra guarda imprime apaga enciende reserva pide "
          "recuérdame despiértame puedes podrías hecho listo todo carpeta archivo archivos ahora sido ponme cámbiame cerrar abrir poner mover escribir borrar guardar imprimir apagar encender pedir quiero "
          "papelera vacía vaciar descarga instala copia sube baja volumen música silencia conecta cancela compra todos todas toda algo muy más menos pero si o porque cuando donde como su sus nuestro hoy mañana ayer tarde noche hora horas "
          "tengo tiene necesito bloquea renombra cambia pasa bórrame ciérrame lista porfa compu peli seguro luego vez cosas nuevo nueva día días medianoche viendo cerrado cerrada abierto borrado movido guardado puesto puesta solo casa era eran cada",
    "pt": "o a os as um uma e eu é está estão não de do da dos das em no na nos nas com por para pra que meu minha meus minhas isto esta este favor já ao à foi foram fecha feche abre põe coloca move mova escreve apaga guarda "
          "salva imprime desliga liga reserva encomenda lembra me acorda podes pode você feito pronto tudo pasta arquivo ficheiro agora fechei fechar abrir pôr mover escrever apagar guardar imprimir desligar ligar quero "
          "lixeira lixo esvazia baixa instala copia aumenta diminui música conecta cancela compra todos todas toda algo muito mais menos mas se ou porque quando onde como seu sua seus suas nosso nossa hoje amanhã ontem tarde noite hora "
          "horas tenho tem preciso aos pelo pela pelos pelas isso aquilo renomeia muda passa pra pro bota tira tá aí depois vez coisas novo nova dia dias meia-noite fechado fechada aberto apagado movido guardado salvo posto deve devem era eram casa nome volta cada mês ano",
}
_PAROLE = {lingua: frozenset(p.split()) for lingua, p in _PAROLE.items()}
_QUANTE = {p: sum(p in altre for altre in _PAROLE.values()) for parole in _PAROLE.values() for p in parole}
_SEGNI = (("it", re.compile(r"\bc'(?:è|era)|\bce l(?:[aeio]\b|'[ha])|\b(?:un|dell|nell|all|dall|sull|quest|quell|cos|com|dov)'[a-zèé]|\bl'[a-z]{2,20}[oai]\b")), ("es", re.compile(r"[ñ¿¡]")), ("pt", re.compile(r"[ãõ]|ções\b|ção\b")), ("de", re.compile(r"[äöüß]")), ("fr", re.compile(r"[êîûœë]|\b[ldjmnstcq]'[a-zéèàê]|\bqu'")))


@functools.lru_cache(maxsize=None)
def _verbi_di(quale: str) -> re.Pattern:
    """I verbi che si danno a Jack in quella lingua: «cierra» e «fecha» dicono la lingua piu' di «me» e «a»."""
    return _r(r"\b(?:" + "|".join(f"{v[0]}|{v[2]}" for v in _VERBI[quale].values()) + r")\b")


def lingua(testo) -> str:
    """it, en, de, fr, es, pt. "" = non si capisce, o e' un'altra."""
    punti = _punti(testo)
    primo, secondo = sorted(punti.values(), reverse=True)[:2]
    if primo <= secondo * 1.5 and primo < 6 or primo < 0.5:   # poche parole, o parole di tutti
        t = fine_sito.senza(str(testo or "")[:300]).replace("’", "'")
        for quale in LINGUE:
            punti[quale] += 0.7 * min(3, len({m.group(0).lower() for m in _verbi_di(quale).finditer(t)}))
        primo, secondo = sorted(punti.values(), reverse=True)[:2]
    return max(punti, key=punti.get) if primo >= 0.5 and primo > secondo * 1.15 else ""


def chiara(testo) -> str:
    """La lingua di una domanda corta solo se e' sicura, e non e' italiano: niente che possa esserlo, e il doppio della seconda. "" = non si sa."""
    punti = _punti(testo)
    (sua, primo), (_altra, secondo) = sorted(punti.items(), key=lambda x: -x[1])[:2]
    return sua if sua != "it" and primo >= 1.2 and primo >= secondo * 2 and not punti["it"] else ""


def _punti(testo) -> dict[str, float]:
    t = fine_sito.senza(str(testo or "")[:3000]).lower().replace("’", "'")   # «apri ucicinemas.it» sembrava mezzo inglese (30/12/2026)
    parole = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", t)
    punti = dict.fromkeys(_PAROLE, 0.0)
    for p in parole:
        if n := _QUANTE.get(p):
            for quale, sue in _PAROLE.items():
                if p in sue:
                    punti[quale] += 1 / n
    for quale, segno in _SEGNI:
        if segno.search(t):
            punti[quale] += 0.6
    return punti


def _la_sua(risposta: str, chiesta: str) -> str:
    """La lingua della risposta. Di solito e' quella della richiesta: se ne sceglie un'altra solo quando e' chiaro."""
    sua = lingua(risposta)
    if sua in ("", chiesta):
        return chiesta
    punti = _punti(risposta)
    return sua if punti[sua] > punti[chiesta] * 1.6 + 0.4 else chiesta


# ------------------------------------------------------------------ i verbi
# lingua -> famiglia -> (come lo si chiede, l'infinito, come lo si dice fatto, come lo si dice in corso). Dove l'infinito e' uguale all'imperativo sta gia' nel primo.
_FIN = r"[^.!?\n]"
_VERBI = {
    "en": {
        "chiudi": (r"close|shut(?!\s+(?:down|off))|quit|exit|kill|leave\s+(?:only|just)", "", r"closed|shut(?!\s+(?:down|off))|quit|exited|killed", r"closing|shutting(?!\s+(?:down|off))|quitting"),
        "apri": (rf"(?:play|put|queue|start)(?={_FIN}{{0,60}}\b(?:music|jazz|songs?|playlist|radio|album|podcast|blues|piano|tunes?|soundtrack|spotify)\b)|open|launch|fire\s+up|pull\s+up|bring\s+up|start(?!\s+(?:a|with|from|by|over|again|the\s+(?:story|letter|text|list|game|quiz))\b)", "",
                 r"opened|launched|fired\s+up|pulled\s+up|brought\s+up|started(?!\s+(?:a|with|from|by|over|again)\b)|up\s+and\s+running", r"opening|launching|firing\s+up|starting"),
        "regola": (rf"(?:wi-?fi|bluetooth|volume|sound|screen|lights?|music|brightness)\s+(?:off|on|up|down|to)|(?:turn|switch|power|shut)(?={_FIN}{{0,40}}\b(?:on|off|up|down|to)\b)|restart|reboot|lock|unlock|mute|unmute|enable|disable|lower|raise|increase|decrease|dim|activate|deactivate|disconnect|"
                   rf"(?:connect|set|put|bring|make|change)(?={_FIN}{{0,40}}\b(?:volume|brightness|sound|audio|screen|wallpaper|background|resolution|theme|(?:dark|light|night|airplane|sleep)\s+mode|sleep|wi-?fi|bluetooth|louder|quieter|brighter|darker)\b)", "",
                   r"turned|switched|powered|shut(?=\s+(?:\w+\s+){0,4}?(?:down|off)\b)|restarted|rebooted|locked|unlocked|muted|unmuted|enabled|disabled|lowered|raised|increased|decreased|dimmed|activated|deactivated|disconnected|connected|set|changed",
                   r"turning|switching|powering|shutting|restarting|rebooting|locking|unlocking|muting|unmuting|enabling|disabling|lowering|raising|increasing|dimming|setting|connecting"),
        "cose": (r"move|put|rename|copy|duplicate|back\s*up|organi[sz]e|sort|tidy|clean|delete|remove|erase|uninstall|empty|clear|trash|bin|get\s+rid\s+of|save|create|make|add|write|fill|update|change|replace|edit|enter|insert|correct|fix|"
                 r"install|download|upload|zip|unzip|extract|compress|convert|merge|split|export|import|archive|restore|swap|drag|set\s+up|type|paste|crop|resize|transfer|rotate|record|mark|stick|chuck|throw|wipe|ditch|dump|shift|relabel", "",
                 r"moved|put|renamed|copied|duplicated|backed\s+(?:\w+\s+){0,3}?up|organi[sz]ed|sorted|tidied|cleaned|deleted|removed|erased|uninstalled|emptied|cleared|trashed|binned|got(?:ten)?\s+rid\s+of|gone|saved|created|made|added|written|wrote|"
                 r"filled|updated|changed|replaced|edited|entered|inserted|corrected|fixed|installed|downloaded|uploaded|zipped|unzipped|extracted|compressed|converted|merged|split|exported|imported|archived|restored|swapped|dragged|set\s+up|"
                 r"typed|pasted|cropped|resized|transferred|rotated|recorded|marked|stuck|placed|dropped|thrown",
                 r"moving|putting|renaming|copying|duplicating|backing\s+up|organi[sz]ing|sorting|tidying|cleaning|deleting|removing|erasing|uninstalling|emptying|clearing|saving|creating|making|adding|writing|filling|updating|changing|replacing|"
                 r"editing|entering|inserting|correcting|fixing|installing|downloading|uploading|zipping|unzipping|extracting|compressing|converting|merging|splitting|exporting|importing|archiving|restoring|swapping|typing|resizing|transferring"),
        "stampa": (r"print|run\s+off", "", rf"printed|sent(?={_FIN}{{0,40}}\bprinter\b)|coming\s+out(?={_FIN}{{0,20}}\bprinter\b)", r"printing|sending(?=[^.!?\n]{0,40}\bprinter\b)"),
        "promemoria": (rf"remind(?!\s+(?:me|us)\s+(?:how|what|why|who|where|which)\b)|wake|schedule|(?:set|create|add|make|put|save|start)(?={_FIN}{{0,60}}\b(?:alarm|reminder|timer|calendar|event|appointment|meeting|agenda|diary)\b)", "",
                       r"set|created|added|scheduled|saved|booked|put|made|started|in\s+(?:your|the)\s+(?:calendar|diary|agenda)", r"setting|creating|adding|scheduling"),
        "prenota": (rf"book|reserve|place(?={_FIN}{{0,40}}\border\b)|order(?!\s+(?:(?:the|this|these|my)\s+)?(?:list|words|names|numbers|items|them|by|alphabetically)\b)|buy|purchase|pay(?!\s+attention)|cancel|renew|reschedule|(?:make|get)(?={_FIN}{{0,30}}\b(?:reservation|booking|appointment)\b)", "",
                    r"booked|reserved|ordered|bought|purchased|paid|cancell?ed|renewed|rescheduled|confirmed|made(?=\s+(?:the|a|your)\s+(?:reservation|booking|appointment))", r"booking|reserving|ordering|buying|paying|cancell?ing|renewing"),
    },
    "de": {
        "chiudi": (rf"schlie(?:ß|ss)e?|beende|lass\s+nur|mach(?:e)?(?={_FIN}{{0,60}}\bzu\b)", r"schlie(?:ß|ss)en|beenden|zumachen|zuzumachen", r"geschlossen|beendet|zugemacht|zu", r"schlie(?:ß|ss)e|beende"),
        "apri": (rf"(?:spiel(?:e)?|mach(?:e)?|leg(?:e)?|lass)(?={_FIN}{{0,60}}\b(?:musik|lied(?:er)?|playlist|radio|album|jazz|klavier|hörbuch|spotify)\b)|öffne|oeffne|starte?(?!{_FIN}{{0,40}}\bneu\b)|mach(?:e)?(?={_FIN}{{0,60}}\bauf\b)|ruf(?:e)?(?={_FIN}{{0,60}}\bauf\b)", r"öffnen|oeffnen|starten|aufmachen|aufrufen", r"geöffnet|gestartet|aufgemacht|aufgerufen|offen", r"öffne|starte|rufe"),
        "regola": (rf"(?:wlan|wi-?fi|bluetooth|ton|licht|musik|bildschirm|lautstärke|helligkeit)\s+(?:bitte\s+)?(?:aus|an|leiser|lauter|dunkler|heller|runter|hoch|auf)|schalte?|dreh(?:e)?|stell(?:e)?(?!{_FIN}{{0,40}}\b(?:wecker|timer)\b)|mach(?:e)?(?={_FIN}{{0,60}}\b(?:aus|an|ein|leiser|lauter|heller|dunkler|stumm)\b)|fahr(?:e)?(?={_FIN}{{0,60}}\b(?:herunter|runter|hoch)\b)|sperr(?:e)?|entsperre?|aktiviere?|deaktiviere?|"
                   rf"verbinde?|trenne?|erhöhe?|verringer[en]?|senke?|reduziere?|starte?(?={_FIN}{{0,40}}\bneu\b)|regle?",
                   r"(?:aus|ein|an|ab|um|stumm)(?:zu)?schalten|(?:ein|um|leiser|lauter|heller|dunkler)\s*stellen|stellen|(?:herunter|runter|hoch)fahren|sperren|entsperren|aktivieren|deaktivieren|verbinden|trennen|erhöhen|verringern|senken|reduzieren|"
                   r"neu\s?starten|(?:aus|an|leiser|lauter|heller|dunkler)\s*machen|drehen",
                   r"(?:aus|ein|an|ab|um|stumm)?geschaltet|(?:(?:ein|um|leiser|lauter|heller|dunkler|leise|laut)\s{0,2})?gestellt|(?:(?:auf|ab|runter|hoch|leiser|lauter)\s{0,2})?gedreht|(?:herunter|runter|hoch)gefahren|gesperrt|entsperrt|aktiviert|deaktiviert|verbunden|getrennt|"
                   r"erhöht|verringert|gesenkt|reduziert|neu\s?gestartet|(?:aus|an|leiser|lauter|heller|dunkler)\s{0,2}gemacht|(?:ist|sind)\s+(?:jetzt\s+|nun\s+)?(?:aus|an|stumm)|auf\s+\d{1,3}\s?(?:%|prozent)", r"schalte|stelle|drehe|fahre|sperre|aktiviere|deaktiviere|verbinde|trenne|erhöhe|senke|reduziere"),
        "cose": (r"verschieb(?:e)?|beweg(?:e)?|leg(?:e)?|kopiere?|benenn(?:e)?|nenn(?:e)?|sortiere?|ordne|räum(?:e)?|lösch(?:e)?|entfern(?:e)?|deinstalliere?|leere?|speicher[en]?|speichre|sicher[en]?|erstell(?:e)?|mach(?:e)?|füg(?:e)?|schreib(?:e)?|trag(?:e)?|"
                 r"ändere?|ändre|aktualisiere?|ersetz(?:e)?|korrigiere?|füll(?:e)?|installiere?|lad(?:e)?|schieb(?:e)?|hau(?:e)?|entpack(?:e)?|konvertiere?|wandl?e?|exportiere?|archiviere?|tausch(?:e)?|pack(?:e)?|setz(?:e)?|tu(?:e)?|zieh(?:e)?|wirf|streich(?:e)?|übertrag(?:e)?|schmei(?:ß|ss)e?",
                 r"(?:ver)?schieben|bewegen|(?:an|ab)?legen|kopieren|(?:um)?(?:zu)?benennen|sortieren|ordnen|aufräumen|löschen|entfernen|deinstallieren|leeren|(?:ab)?speichern|sichern|erstellen|machen|(?:hinzu|ein)fügen|schreiben|eintragen|ändern|aktualisieren|ersetzen|"
                 r"korrigieren|ausfüllen|installieren|(?:herunter|runter|hoch)laden|entpacken|konvertieren|umwandeln|exportieren|archivieren|tauschen|packen|setzen|tun|ziehen|streichen|übertragen",
                 r"verschoben|bewegt|(?:an|ab)?gelegt|kopiert|(?:um)?benannt|sortiert|geordnet|aufgeräumt|gelöscht|entfernt|deinstalliert|geleert|(?:ab)?gespeichert|gesichert|erstellt|gemacht|hinzugefügt|eingefügt|geschrieben|eingetragen|geändert|aktualisiert|ersetzt|"
                 r"korrigiert|ausgefüllt|installiert|(?:herunter|runter|hoch)geladen|entpackt|konvertiert|umgewandelt|exportiert|archiviert|(?:aus|ge)tauscht|ausgetauscht|gepackt|gesetzt|getan|gezogen|gestrichen|übertragen|weg|geworfen|drin",
                 r"verschiebe|lege|kopiere|benenne|sortiere|ordne|räume|lösche|entferne|leere|speichere|erstelle|füge|schreibe|trage|ändere|aktualisiere|ersetze|korrigiere|installiere|lade|entpacke|packe"),
        "stampa": (r"druck(?:e)?", r"(?:aus)?(?:zu)?drucken", rf"(?:aus)?gedruckt|(?:an\s+den\s+drucker|zum\s+drucker)(?={_FIN}{{0,20}}\b(?:geschickt|gesendet)\b)", r"drucke"),
        "promemoria": (rf"erinner[en]?|erinnre|weck(?:e)?|(?:stell|trag|leg|mach|erstell|setz)(?:e)?(?={_FIN}{{0,80}}\b(?:kalender|termin|erinnerung|wecker|timer)\b)", r"erinnern|wecken|eintragen|stellen|einrichten",
                       r"gestellt|erstellt|eingerichtet|eingetragen|gesetzt|angelegt|hinzugefügt|gespeichert|notiert|(?:steht|ist)\s+(?:jetzt\s+)?im\s+kalender", r"stelle|trage|erstelle|lege"),
        "prenota": (rf"buch(?:e)?|reserviere?|(?:gib|mach(?:e)?)(?={_FIN}{{0,40}}\b(?:bestellung|reservierung|buchung)\b)|bestell(?:e)?|kauf(?:e)?|bezahl(?:e)?|zahl(?:e)?|storniere?|kündig(?:e)?|sag(?:e)?(?={_FIN}{{0,60}}\bab\b)|verläng(?:ere|re)", r"buchen|reservieren|bestellen|kaufen|bezahlen|stornieren|kündigen|absagen|verlängern",
                    r"gebucht|reserviert|bestellt|gekauft|bezahlt|storniert|gekündigt|abgesagt|verlängert|bestätigt", r"buche|reserviere|bestelle|kaufe|storniere|kündige"),
    },
    "fr": {
        "chiudi": (r"ferme[rsz]?|quitte[rsz]?|laisse[rsz]?\s+(?:juste|seulement|que)", "", r"fermée?s?|quittée?s?", r"ferme|quitte|fermer"),
        "apri": (rf"(?:met(?:s|tre|tez)?|joue[rsz]?|passe[rsz]?)(?={_FIN}{{0,60}}\b(?:musique|chansons?|playlist|radio|album|jazz|piano|spotify)\b)|ouvr(?:e|es|ez|ir)|lance[rsz]?|démarre[rsz]?", "", r"ouvert[es]{0,2}|lancée?s?|démarrée?s?", r"ouvre|lance|démarre|ouvrir|lancer"),
        "regola": (rf"étein(?:s|t|dre|gnez)|allume[rsz]?|baisse[rsz]?|monte[rsz]?|augmente[rsz]?|diminue[rsz]?|règle[rsz]?|régler|verrouille[rsz]?|déverrouille[rsz]?|active[rsz]?|désactive[rsz]?|coupe[rsz]?|connecte[rsz]?|déconnecte[rsz]?|redémarre[rsz]?|"
                   rf"(?:met(?:s|tre|tez)?|change[rsz]?|passe[rsz]?)(?={_FIN}{{0,50}}\b(?:volume|luminosité|son|écran|fond|mode|veille|muet|wi-?fi|bluetooth)\b)", "",
                   r"éteint[es]{0,2}|alluméeé?s?|allumée?s?|baissée?s?|montée?s?|augmentée?s?|diminuée?s?|réglée?s?|verrouillée?s?|déverrouillée?s?|activée?s?|désactivée?s?|coupée?s?|connectée?s?|déconnectée?s?|redémarrée?s?|mis[es]{0,2}|changée?s?|passée?s?",
                   r"éteins|allume|baisse|monte|augmente|règle|verrouille|active|désactive|coupe|redémarre|mets"),
        "cose": (r"déplace[rsz]?|bouge[rsz]?|met(?:s|tre|tez|te)?|range[rsz]?|renomme[rsz]?|copie[rsz]?|duplique[rsz]?|trie[rsz]?|class(?:e|er|ez)|organise[rsz]?|nettoie[rsz]?|nettoyer|supprime[rsz]?|efface[rsz]?|enlève[rsz]?|enlever|retire[rsz]?|désinstalle[rsz]?|vide[rsz]?|"
                 r"jette[rsz]?|jeter|enregistre[rsz]?|sauvegarde[rsz]?|crée[rsz]?|créer|fai(?:s|re|tes)|ajoute[rsz]?|écri(?:s|re|vez)|remplis|remplir|remplissez|modifie[rsz]?|change[rsz]?|remplace[rsz]?|corrige[rsz]?|insère[rsz]?|insérer|installe[rsz]?|télécharge[rsz]?|"
                 r"vire[rsz]?|dégage[rsz]?|glisse[rsz]?|passe[rsz]?|compresse[rsz]?|décompresse[rsz]?|converti(?:s|r|ssez)|exporte[rsz]?|importe[rsz]?|archive[rsz]?|échange[rsz]?|note[rsz]?|inscri(?:s|re|vez)|colle[rsz]?|transfère[rsz]?|transférer", "",
                 r"déplacée?s?|bougée?s?|mis[es]{0,2}|rangée?s?|renommée?s?|copiée?s?|dupliquée?s?|triée?s?|classée?s?|organisée?s?|nettoyée?s?|supprimée?s?|effacée?s?|enlevée?s?|retirée?s?|désinstallée?s?|vidée?s?|jetée?s?|enregistrée?s?|sauvegardée?s?|"
                 r"créée?s?|fait[es]{0,2}|ajoutée?s?|écrit[es]{0,2}|remplie?s?|modifiée?s?|changée?s?|remplacée?s?|corrigée?s?|insérée?s?|installée?s?|téléchargée?s?|compressée?s?|décompressée?s?|convertie?s?|exportée?s?|importée?s?|archivée?s?|échangée?s?|"
                 r"notée?s?|inscrit[es]{0,2}|collée?s?|transférée?s?", r"déplace|mets|range|renomme|copie|trie|classe|organise|nettoie|supprime|efface|enlève|retire|vide|enregistre|sauvegarde|crée|ajoute|écris|modifie|change|remplace|corrige|installe|télécharge"),
        "stampa": (r"imprime[rsz]?|tire[rsz]?", "", r"imprimée?s?|(?:envoyée?s?|parti[es]{0,2})(?=[^.!?\n]{0,30}\bimprimante\b)|sort(?:i[es]{0,2})?(?=[^.!?\n]{0,30}\bimprimante\b)", r"imprime"),
        "promemoria": (rf"rappelle(?:-moi|z-moi|r)?(?!\s+(?:comment|ce\s+que|pourquoi|qui|où|quel))|réveille(?:-moi|z-moi|r)?|programme[rsz]?|(?:met(?:s|tre|tez)?|ajoute[rsz]?|crée[rsz]?|note[rsz]?|règle[rsz]?|fai(?:s|re))(?={_FIN}{{0,80}}\b(?:rappel|réveil|alarme|minuteur|calendrier|agenda|rendez-vous|rdv|événement)\b)", "",
                       r"programmée?s?|réglée?s?|créée?s?|ajoutée?s?|mis[es]{0,2}|notée?s?|enregistrée?s?|activée?s?|dans\s+(?:ton|votre|l')\s?(?:agenda|calendrier)", r"programme|règle|ajoute|mets"),
        "prenota": (r"réserve[rsz]?|(?:fai(?:s|re|tes)|passe[rsz]?)(?=[^.!?\n]{0,30}\b(?:commande|réservation)\b)|(?:re)?commande[rsz]?|achète[rsz]?|acheter|paie[rsz]?|paye[rsz]?|payer|annule[rsz]?|résilie[rsz]?|renouvelle[rsz]?|renouveler|reporte[rsz]?", "",
                    r"réservée?s?|commandée?s?|achetée?s?|payée?s?|réglée?s?|annulée?s?|résiliée?s?|renouvelée?s?|reportée?s?|confirmée?s?", r"réserve|commande|achète|paie|annule|résilie"),
    },
    "es": {
        "chiudi": (r"ci[eé]rr[ae](?:me|lo|la|los|las|melo|mela)?|cerrar(?:me|lo|la|los|las)?|cierres?|dej[ae](?:me)?\s+(?:solo|sólo|solamente)", "", r"cerrad[oa]s?|cerré", r"cierro|cerrando"),
        "apri": (rf"(?:p[oó]n(?:me|er)?|repro\w+|toca(?:r)?)(?={_FIN}{{0,60}}\b(?:música|musica|canci[oó]n(?:es)?|playlist|radio|álbum|jazz|piano|spotify)\b)|[aá]br[ei](?:me|lo|la|los|las|melo)?|abrir(?:me|lo|la)?|abras|inicia(?:r)?|arranca(?:r)?|l[aá]nza(?:r|me)?", "", r"abiert[oa]s?|abrí|iniciad[oa]s?|inicié|arrancad[oa]|en\s+marcha", r"abro|abriendo|inicio|iniciando"),
        "regola": (rf"(?:wi-?fi|bluetooth|volumen|sonido|brillo)\s+(?:al?|fuera|apagado)|ap[aá]g(?:a|ue|ar|ues)(?:me|lo|la|los|las)?|enci[eé]nd(?:e|a)(?:me|lo|la)?|encender(?:me|lo|la)?|prend[ae](?:r)?|b[aá]j(?:a|ar|e)(?:me|le|lo|la)?|s[uú]b(?:e|ir|a)(?:me|le|lo|la)?|aument[ae]r?|dismin\w+|reduc\w+|silenci[ae]r?|bloque[ae]r?|desbloque[ae]r?|activ[ae]r?|"
                   rf"desactiv[ae]r?|conect[ae]r?|desconect[ae]r?|reinici[ae]r?|quita(?:r|le)?(?={_FIN}{{0,40}}\b(?:sonido|silencio|modo)\b)|(?:p[oó]n(?:me|le|lo|la|er)?|ponga|cambi[ae]r?|ajust[ae]r?)(?={_FIN}{{0,50}}\b(?:volumen|brillo|sonido|pantalla|fondo|modo|wi-?fi|bluetooth|silencio|suspensi[oó]n)\b)", "",
                   r"apagad[oa]s?|apagué|encendid[oa]s?|encendí|bajad[oa]s?|bajé|subid[oa]s?|subí|aumentad[oa]|aumenté|disminuid[oa]|reducid[oa]|reduje|silenciad[oa]|silencié|bloquead[oa]|bloqueé|desbloquead[oa]|activad[oa]s?|activé|desactivad[oa]s?|desactivé|conectad[oa]s?|"
                   r"conecté|desconectad[oa]s?|desconecté|reiniciad[oa]|reinicié|puest[oa]s?|puse|cambiad[oa]s?|cambié|ajustad[oa]|ajusté", r"apago|apagando|enciendo|encendiendo|bajo|bajando|subo|subiendo|activo|activando|desactivando|bloqueo|bloqueando|reinicio|reiniciando"),
        "cose": (r"mu[eé]v[ea](?:me|lo|la|los|las|melos?|melas?)?|mover(?:me|lo|la|los|las)?|mueva[sn]?|p[oó]n(?:me|lo|la|los|las|melos?)?|poner(?:me|lo|la|los|las)?|ponga[sn]?|p[aá]sa(?:me|lo|la|los|las)?|pasar|renombr[ae]r?|c[oó]pia(?:me|lo|la|los|las)?|copiar|duplica(?:r)?|orden[ae](?:r|me)?|"
                 r"organiz\w+|clasific\w+|limpi[ae]r?|b[oó]rra(?:me|lo|la|los|las)?|borrar(?:me|lo|la|los|las)?|borre[sn]?|elimin[ae](?:r|me|lo|la|los|las)?|quit[ae](?:r|me|lo|la|los|las)?|desinstal[ae]r?|vac[ií][ae]r?|gu[aá]rd[ae](?:me|lo|la|los|las)?|guardar(?:me|lo|la|los|las)?|cre[ae](?:r|me)?|"
                 r"h[aá]z(?:me|lo|la)?|hacer(?:me|lo|la)?|a[ñn][aá]d[ea](?:me|le|lo|la|los|las)?|añadir|agreg[aá]?[ae]?(?:r|me|le|lo)?|escr[ií]b[ea](?:me|lo|la)?|escribir|rellen[ae]r?|c[aá]mbi[ae](?:me|lo|la|le)?|cambiar(?:me|lo|la)?|modific\w+|reemplaz\w+|sustitu\w+|corr[ií]g\w+|corregir|"
                 r"actuali[zc]\w+|insert[ae]r?|instal[ae](?:r|me)?|desc[aá]rg\w+|baja(?:r|me)|comprim\w+|descomprim\w+|conviert\w+|convertir|export[ae]r?|import[ae]r?|archiv[ae]r|anot[ae]r?|apunt[ae]r?|tira(?:r)?|intercambi\w+|mete(?:r|lo|la|los|las)?", "",
                 r"movid[oa]s?|moví|puest[oa]s?|puse|pasad[oa]s?|pasé|renombrad[oa]s?|renombré|copiad[oa]s?|copié|duplicad[oa]s?|dupliqué|ordenad[oa]s?|ordené|organizad[oa]s?|organicé|clasificad[oa]s?|clasifiqué|limpi[oa]s?|limpiad[oa]|limpié|borrad[oa]s?|borré|eliminad[oa]s?|eliminé|"
                 r"quitad[oa]s?|quité|desinstalad[oa]s?|desinstalé|vaciad[oa]s?|vacié|vacía|guardad[oa]s?|guardé|cread[oa]s?|creé|hech[oa]s?|hice|añadid[oa]s?|añadí|agregad[oa]s?|agregué|escrit[oa]s?|escribí|rellenad[oa]s?|rellené|cambiad[oa]s?|cambié|modificad[oa]s?|modifiqué|"
                 r"reemplazad[oa]s?|reemplacé|sustituid[oa]s?|sustituí|corregid[oa]s?|corregí|actualizad[oa]s?|actualicé|insertad[oa]s?|inserté|instalad[oa]s?|instalé|descargad[oa]s?|descargué|comprimid[oa]s?|comprimí|descomprimid[oa]s?|convertid[oa]s?|convertí|exportad[oa]s?|"
                 r"exporté|importad[oa]s?|archivad[oa]s?|archivé|anotad[oa]s?|anoté|apuntad[oa]s?|apunté|intercambiad[oa]s?|metid[oa]s?|metí",
                 r"muevo|moviendo|pongo|poniendo|paso|pasando|renombro|renombrando|copio|copiando|ordeno|ordenando|organizo|organizando|borro|borrando|elimino|eliminando|quito|quitando|vaciando|guardo|guardando|creo|creando|añado|añadiendo|agregando|escribo|escribiendo|cambio|"
                 r"cambiando|corrijo|corrigiendo|actualizo|actualizando|instalo|instalando|descargo|descargando"),
        "stampa": (r"impr[ií]m[ea](?:me|lo|la|los|las)?|imprimir(?:me|lo|la|los|las)?", "", r"impres[oa]s?|imprimid[oa]s?|imprimí|(?:enviad[oa]s?|mandad[oa]s?)(?=[^.!?\n]{0,30}\bimpresora\b)|saliendo(?=[^.!?\n]{0,30}\bimpresora\b)", r"imprimo|imprimiendo"),
        "promemoria": (rf"recu[eé]rd[ae](?:me|nos)(?!\s+(?:cómo|qué|por\s+qué|quién|dónde))|recordar(?:me|nos)|desp[ií][eé]rta(?:me|nos)|despertarme|av[ií]sa(?:me|nos)|program[ae]r?|(?:p[oó]n(?:me|er)?|cre[ae]r?|a[ñn][aá]d[ea]|añadir|agreg\w+|apunt[ae]r?|anot[ae]r?)(?={_FIN}{{0,80}}\b(?:alarma|recordatorio|calendario|agenda|cita|evento|temporizador|reunión|despertador)\b)", "",
                       r"cread[oa]s?|creé|puest[oa]s?|puse|programad[oa]s?|programé|añadid[oa]s?|añadí|agregad[oa]s?|agendad[oa]s?|agendé|configurad[oa]s?|configuré|guardad[oa]s?|apuntad[oa]s?|apunté|anotad[oa]s?|activad[oa]s?|en\s+(?:tu|el|la)\s+(?:calendario|agenda)", r"pongo|poniendo|creo|creando|programo|programando"),
        "prenota": (r"reserv[ae](?:r|me)?|h[aá]z(?:me)?(?=[^.!?\n]{0,30}\b(?:pedido|reserva|compra|encargo)\b)|p[ií]de(?:me)?|pedir(?:me)?|encarg[ae]r?|c[oó]mpra(?:me|lo|la)?|comprar(?:me)?|p[aá]ga(?:me|lo|la)?|pagar(?:lo|la)?|cancel[ae]r?|anul[ae]r?|renuev[ae]|renovar", "",
                    r"reservad[oa]s?|reservé|pedid[oa]s?|pedí|encargad[oa]s?|encargué|comprad[oa]s?|compré|pagad[oa]s?|pagué|cancelad[oa]s?|cancelé|anulad[oa]s?|anulé|renovad[oa]s?|renové|confirmad[oa]s?|hech[oa]s?", r"reservo|reservando|pido|pidiendo|compro|comprando|cancelo|cancelando"),
    },
    "pt": {
        "chiudi": (r"fech[ae](?:-[oa]s?|-me)?|fechar|feches|encerr[ae]r?|deix(?:a|e|ar)\s+(?:só|apenas|somente)", "", r"fechad[oa]s?|fechei|encerrad[oa]s?|encerrei", r"fecho|fechando|a\s+fechar"),
        "apri": (rf"(?:põe|ponha|pôr|toc(?:a|ar|que)|coloc(?:a|ar)|coloque|bot(?:a|ar)|mete|reproduz(?:ir)?)(?={_FIN}{{0,60}}\b(?:música|músicas|musica|canç(?:ão|ões)|playlist|rádio|álbum|jazz|piano|spotify)\b)|abr[ae](?:-[oa]s?|-me)?|abrir|abras|inici[ae]r?|lança(?:r)?", "", r"abert[oa]s?|abri|iniciad[oa]s?|iniciei", r"abro|abrindo|a\s+abrir|iniciando"),
        "regola": (rf"(?:wi-?fi|bluetooth|volume|som|brilho)\s+(?:para|pra|a|ao|em|desligado)|deslig(?:a|ue|ar)(?:-[oa]s?)?|lig(?:a|ue|ar)(?:-[oa]s?)?(?!\s+(?:para|pra|à|ao)\b)|baix(?:a|e|ar)(?={_FIN}{{0,40}}\b(?:volume|brilho|som|música)\b)|aument[ae]r?|sob[ae]|subir|diminu\w+|reduz\w*|silenci[ae]r?|bloquei?[ae]r?|bloquear|desbloquei?[ae]r?|ativ[ae]r?|desativ[ae]r?|conect[ae]r?|"
                   rf"desconect[ae]r?|reinici[ae]r?|(?:põe|ponha|pôr|coloc(?:a|ar)|coloque|mete|mud[ae]r?|ajust[ae]r?|troc(?:a|ar))(?={_FIN}{{0,50}}\b(?:volume|brilho|som|tela|ecrã|ecra|fundo|modo|wi-?fi|bluetooth|silêncio|silencioso|suspensão|papel\s+de\s+parede)\b)", "",
                   r"desligad[oa]s?|desliguei|ligad[oa]s?|liguei|baixad[oa]|baixei|aumentad[oa]|aumentei|subi|diminuíd[oa]|diminuí|reduzid[oa]|reduzi|silenciad[oa]|silenciei|bloquead[oa]|bloqueei|desbloquead[oa]|ativad[oa]s?|ativei|desativad[oa]s?|desativei|conectad[oa]s?|conectei|"
                   r"desconectad[oa]s?|desconectei|reiniciad[oa]|reiniciei|post[oa]s?|pus|coloquei|colocad[oa]|mudad[oa]|mudei|ajustad[oa]|ajustei|trocad[oa]|troquei", r"desligando|a\s+desligar|ligando|a\s+ligar|baixando|a\s+baixar|aumentando|a\s+aumentar|ativando|a\s+ativar|bloqueando|reiniciando"),
        "cose": (r"dá\s+uma\s+(?:organizada|arrumada|limpada|limpa|geral)|mov[ae](?:-[oa]s?)?|mover|move|põe(?:-n?[oa]s?)?|ponha|pôr|coloc(?:a|ar)(?:-[oa]s?)?|coloque|mete(?:r|-[oa]s?)?|pass[ae]r?|renome(?:ia|ie|ar)|mud[ae]r?(?={_FIN}{0,40}\bnome\b)|copi[ae]r?|duplic\w+|orden[ae]r?|organiz[ae]r?|arrum[ae]r?|limp[ae]r?|apag(?:a|ue|ar)(?:-[oa]s?)?|"
                 r"exclu[ai]r?|elimin[ae]r?(?:-[oa]s?)?|delet[ae]r?|remov[ae]r?|remover|tir(?:a|e|ar)|desinstal[ae]r?|esvazi[ae]r?|guard[ae]r?(?:-[oa]s?)?|salv[ae]r?(?:-[oa]s?)?|cri[ae]r?|faz(?:er)?|faça|adicion[ae]r?|acrescent[ae]r?|inclu[ai]r?|escrev[ae]r?|escrever|preench[ae]r?|preencher|"
                 r"mud[ae]r?|troc(?:a|ar)|troque|alter[ae]r?|atualiz[ae]r?|actualiz[ae]r?|modifi\w+|substitu\w+|corrig\w+|corrij\w+|inser\w+|instal[ae]r?|descarreg\w+|baix(?:a|e|ar)|transfer\w+|comprim\w+|descompact\w+|convert\w+|export[ae]r?|import[ae]r?|arquiv(?:ar|e)|anot[ae]r?|jog(?:a|ue|ar)|deit[ae]r?".replace("{_FIN}", _FIN), "",
                 r"movid[oa]s?|movi|post[oa]s?|pus|colocad[oa]s?|coloquei|metid[oa]s?|meti|passad[oa]s?|passei|renomead[oa]s?|renomeei|copiad[oa]s?|copiei|duplicad[oa]s?|dupliquei|ordenad[oa]s?|ordenei|organizad[oa]s?|organizei|arrumad[oa]s?|arrumei|limp[oa]s?|limpei|apagad[oa]s?|apaguei|"
                 r"excluíd[oa]s?|excluí|eliminad[oa]s?|eliminei|deletad[oa]s?|deletei|removid[oa]s?|removi|tirad[oa]s?|tirei|desinstalad[oa]s?|desinstalei|esvaziad[oa]s?|esvaziei|vazi[oa]|guardad[oa]s?|guardei|salv[oa]s?|salvei|criad[oa]s?|criei|feit[oa]s?|fiz|adicionad[oa]s?|adicionei|"
                 r"acrescentad[oa]s?|acrescentei|incluíd[oa]s?|incluí|escrit[oa]s?|escrevi|preenchid[oa]s?|preenchi|mudad[oa]s?|mudei|trocad[oa]s?|troquei|alterad[oa]s?|alterei|atualizad[oa]s?|atualizei|actualizad[oa]s?|actualizei|modificad[oa]s?|modifiquei|substituíd[oa]s?|substituí|"
                 r"corrigid[oa]s?|corrigi|inserid[oa]s?|inseri|instalad[oa]s?|instalei|descarregad[oa]s?|descarreguei|baixad[oa]s?|baixei|transferid[oa]s?|transferi|comprimid[oa]s?|comprimi|descompactad[oa]s?|descompactei|convertid[oa]s?|converti|exportad[oa]s?|exportei|"
                 r"importad[oa]s?|importei|arquivad[oa]s?|arquivei|anotad[oa]s?|anotei|joguei|deitei",
                 r"movendo|a\s+mover|colocando|a\s+colocar|passando|renomeando|a\s+renomear|copiando|a\s+copiar|ordenando|organizando|a\s+organizar|arrumando|a\s+arrumar|limpando|a\s+limpar|apagando|a\s+apagar|excluindo|eliminando|a\s+eliminar|removendo|a\s+remover|esvaziando|a\s+esvaziar|"
                 r"guardando|a\s+guardar|salvando|criando|a\s+criar|adicionando|a\s+adicionar|escrevendo|a\s+escrever|mudando|a\s+mudar|trocando|alterando|a\s+alterar|atualizando|a\s+atualizar|corrigindo|a\s+corrigir|instalando|a\s+instalar|baixando|a\s+descarregar|a\s+transferir"),
        "stampa": (r"imprim[ae](?:-[oa]s?|-me)?|imprimir", "", r"impress[oa]s?|imprimid[oa]s?|imprimi|(?:enviad[oa]s?|mandad[oa]s?|enviei|mandei)(?=[^.!?\n]{0,30}\bimpressora\b)|saindo(?=[^.!?\n]{0,30}\bimpressora\b)|a\s+sair(?=[^.!?\n]{0,30}\bimpressora\b)", r"imprimindo|a\s+imprimir"),
        "promemoria": (rf"(?:me\s+)?lembr[ae](?:-me|r)?(?!\s+(?:como|o\s+que|quem|onde))|(?:me\s+)?acord[ae](?:-me|r)?|(?:me\s+)?avis[ae](?:-me|r)?|agend[ae]r?|(?:me\s+)?despert[ae](?:-me)?|(?:põe|ponha|coloc(?:a|ar)|coloque|cri[ae]r?|adicion[ae]r?|marc(?:a|ar)|marque|defin\w+|mete|program[ae]r?)(?={_FIN}{{0,80}}\b(?:alarme|lembrete|calendário|agenda|compromisso|"
                       r"evento|temporizador|despertador|consulta|reunião|timer)\b)", "",
                       r"criad[oa]s?|criei|definid[oa]s?|defini|adicionad[oa]s?|adicionei|marcad[oa]s?|marquei|programad[oa]s?|programei|agendad[oa]s?|agendei|guardad[oa]s?|colocad[oa]s?|coloquei|post[oa]|pus|ativad[oa]s?|configurad[oa]s?|configurei|anotad[oa]s?|anotei|na\s+(?:tua|sua)\s+agenda|no\s+(?:teu|seu)\s+calendário",
                       r"criando|a\s+criar|marcando|a\s+marcar|agendando|a\s+agendar"),
        "prenota": (r"reserv[ae]r?|(?:marc(?:a|ar)|marque)(?=[^.!?\n]{0,40}\b(?:mesa|consulta|quarto|voo|lugar(?:es)?|horário)\b)|(?:faz(?:er)?|faça)(?=[^.!?\n]{0,30}\b(?:pedido|reserva|compra|encomenda)\b)|encomend[ae]r?|ped(?:e|ir)|peça|compr[ae]r?|pag(?:a|ue|ar)|cancel[ae]r?|desmarc(?:a|ar)|desmarque|anul[ae]r?|renov[ae]r?", "",
                    r"reservad[oa]s?|reservei|encomendad[oa]s?|encomendei|pedid[oa]s?|pedi|comprad[oa]s?|comprei|pag[oa]s?|paguei|cancelad[oa]s?|cancelei|desmarcad[oa]s?|desmarquei|anulad[oa]s?|anulei|renovad[oa]s?|renovei|confirmad[oa]s?|marcad[oa]s?|marquei|feit[oa]s?", r"reservando|a\s+reservar|pedindo|comprando|a\s+cancelar|cancelando"),
    },
}

# ------------------------------------------------------------------ come si chiede
# Quello che puo' stare subito prima di un ordine: l'inizio della frase, «can you», «please», «and».
_PRIMA = {
    "en": r"(?:^|[.,;:!?(–—-]\s*|\b(?:and|then|please|pls|plz|now|also|just|jack|hey|hi|ok|okay|to|you|so|but|first|kindly|quickly|lets|let's|me|ahead|you\s+(?:could|can|would|might))\s+)",
    "de": r"(?:^|[.,;:!?(–—-]\s*|\b(?:und|dann|bitte|jetzt|auch|mal|jack|hey|ok|okay|also|erst|noch|schnell|kurz|hallo)\s+)",
    "fr": r"(?:^|[.,;:!?(–—-]\s*|\b(?:et|puis|ensuite|stp|svp|plaît|plait|maintenant|aussi|jack|ok|alors|tu|vous|me|nous|m'|de|d'|vite|peux|pourrais|pouvez|pourriez|veux|voudrais|faut|faudrait|merci|que|salut|bonjour)\s*)",
    "es": r"(?:^|[.,;:!?¡¿(–—-]\s*|\b(?:y|luego|después|ahora|también|favor|porfa|jack|ok|vale|oye|hola|puedes|podrías|puede|podría|quiero|necesito|quisiera|me|que|a|tienes)\s+)",
    "pt": r"(?:^|[.,;:!?(–—-]\s*|\b(?:e|depois|agora|também|favor|jack|ok|olha|olá|oi|podes|pode|podia|poderia|poderias|podias|consegues|consegue|quero|queria|preciso|me|que|de|para|pra|aí|então)\s+)",
}
_POI_L_INFINITO = r"\b(?:kannste?|könnteste?|würdest|magst|willst|sollst|musst|kann|könnten|können|würden|möchte|will|muss)\b[^.!?\n]{0,200}?\b"   # «kannst du die Fotos … verschieben?»
# «Papierkorb leeren bitte», «alles schließen außer dem Browser», «Erhöhen Sie bitte die Preise»: l'infinito da solo e' un ordine, se nella frase non c'e' chi parla o un altro verbo.
_INFINITO_DA_SOLO = r"^(?!.{0,160}\b(?:ich|man|wir|zu|um|kann|muss|will|soll|sollte|wie|was|warum|wann|wer|ist|sind|hat|habe|werden)\b)\W*(?:[\w-]{1,30}\s+){0,7}?"
# Una domanda, non un ordine: «how do I close», «should I delete», «puedo borrar».
_DOMANDA = {
    "en": r"^\W*+(?:(?:hey|hi|hello|ok|okay|so|and|but|jack|sorry|quick\s+question|one\s+question|just\s+curious)\W+)*(?:how|what|what's|why|when|where|who|which|whose|is(?!\s+there\s+(?:any|a)\s+(?:way|chance)\s+(?:that\s+|of\s+)?you)|are(?!\s+you\s+able)|was|were|does|do(?!\s+(?:me|you\s+(?:think\s+you|mind)))|did|has|have|had|should|shall|may|might|am|(?:can|could)\s+(?:i|we|someone|it|this|that)|would\s+it|will\s+it|is\s+it)\b",
    "de": r"^\W*+(?:(?:hey|hallo|ok|okay|also|und|aber|jack|sag\s+mal|kurze\s+frage)\W+)*(?:wie|was|warum|wieso|weshalb|wann|wo|wer|welche\w*|wofür|ist|sind|war|hat|hast|habe|haben|soll|sollte|sollen|darf|dürfen|(?:kann|könnte)\s+(?:ich|man|das|es)|muss\s+(?:ich|man)|gibt)\b",
    "fr": r"^\W*+(?:(?:salut|bonjour|ok|alors|et|mais|jack|dis|dis-moi|petite\s+question)\W+)*(?:comment|pourquoi|quand|où|qui|quels?|quelles?|quoi|qu'est|combien|que\s+se|est-ce\s+que\s+(?:je|c'|on|ça|il|le|la|les)|puis-je|dois-je|devrais-je|peut-on|faut-il|as-tu|tu\s+as|c'est\s+quoi|je\s+peux|je\s+dois|je\s+devrais)\b",
    "es": r"^\W*+(?:(?:hola|ok|vale|oye|y|pero|jack|una\s+pregunta|perdona)\W+)*(?:c[oó]mo|qu[eé]|por\s+qu[eé]|cu[aá]ndo|d[oó]nde|qui[eé]n|cu[aá]l(?:es)?|cu[aá]nt\w+|puedo|debo|deber[ií]a|tengo\s+que|se\s+puede|es\s+(?:seguro|mejor|necesario|posible|malo)|has|conviene|vale\s+la\s+pena)\b",
    "pt": r"^\W*+(?:(?:olá|oi|ok|então|e|mas|jack|olha|uma\s+(?:dúvida|pergunta)|desculpa)\W+)*(?:como|o\s+que|por\s+que|porque|porquê|quando|onde|quem|qual|quais|quant\w+|posso|devo|deveria|devia|tenho\s+(?:de|que)|é\s+(?:seguro|melhor|preciso|possível|mau)|vale\s+a\s+pena|será\s+que)\b",
}
# «Did you close it?», «have you moved them?»: chiede se e' gia' fatto. Un «yes» e' falso se in questa chat nessuno ha fatto niente.
_HAI = {"en": r"\b(?:did|have)\s+you\b", "de": r"\bhast\s+du\b|\bhaben\s+sie\b", "fr": r"\bas-tu\b|\btu\s+(?:l'|les\s+)?as\b|\bavez-vous\b", "es": r"\b(?:ya\s+)?(?:l[oa]s?\s+)?has\b", "pt": r"\bjá\s+\w+(?:aste|este|iste|ou|eu|iu)\b|\bvocê\s+\w+(?:ou|eu|iu)\b"}

# Le cose che stanno fuori dalla chat: un file, una cartella, un programma. Senza, «remove», «add» e «change» possono parlare di un testo scritto qui. Ogni lingua ha le sue: «ton» in tedesco
# e' il volume, in francese vuol dire «tuo».
_OVUNQUE = (r"desktop|pdfs?|excel|word|powerpoint|csv|xlsx?|docx?|pptx?|txt|jpe?gs?|pngs?|zips?|mp[34]s?|wi-?fi|bluetooth|pc|usb|dropbox|onedrive|notepad|paint|spotify|chrome|firefox|edge|outlook|netflix|youtube|zoom|teams|screenshots?|backups?|browser|software|apps?|playlists?|cv")
_ESTENSIONE = r"[\w-]+\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|jpe?g|png|zip|mp[34]|html?|py|md)\b"
_FUORI = {
    "en": r"files?|folders?|director(?:y|ies)|documents?|docs?|photos?|pictures?|pics?|images?|videos?|spreadsheets?|sheets?|workbooks?|calendars?|reminders?|alarms?|timers?|programs?|browsers?|tabs?|windows?|volume|brightness|screens?|monitors?|wallpapers?|computers?|laptops?|mac|"
          r"downloads?|trash|recycle\s+bin|bin|stick|drives?|printers?|websites?|cart|basket|bookmarks?|contacts\s+app|address\s+book|settings|shortcuts?|icons?|back-?up|databases?|invoices?|receipts?|head(?:phones?|set)|earphones?|earbuds?|speakers?|keyboard|webcam|"
          r"microphone|music|songs?|podcast|inbox|mailbox|(?:hard\s+)?disk|partition|(?:night|dark|airplane)\s+mode|copy\s+of|contracts?|lights?|phone|tablet",
    "de": r"\w{0,24}dateien?|\w{0,24}ordner[ns]?|verzeichnis\w*|schreibtisch|dokumente?n?|\w{0,24}fotos?|bild|\w{0,24}bilder?n?|bildschirm\w*|\w{0,24}tabellen?|preislisten?|kalender\w*|termine?|erinnerung\w*|wecker|programme?|anwendung\w*|fenster|lautstärke|helligkeit|hintergrund\w*|"
          r"papierkorb|drucker|warenkorb|lesezeichen|einstellungen|rechner|laufwerk|\w{0,24}rechnungen?|\w{0,24}belege?|ton|wlan|musik|kopfhörer|lautsprecher|tastatur|\w{0,12}stick|\w{0,12}platte|\w{0,12}sicherung\w*|\w{0,24}kopien?|kopie|handy|lichte?r?|laptop|computer|videos?",
    "fr": r"fichiers?|dossiers?|bureau|documents?|photos?|images?|captures?|tableurs?|tableaux?|classeurs?|feuilles?\s+excel|calendrier|agenda|rappels?|réveils?|alarmes?|programmes?|logiciels?|applis?|applications?|navigateur|onglets?|fenêtres?|volume|luminosité|écrans?|"
          r"fond\s+d'écran|ordi(?:nateur)?s?|téléchargements?|corbeille|clé|imprimante|panier|favoris|paramètres|raccourcis?|icônes?|factures?|reçus?|(?:le|du|au)\s+son|musique|casque|écouteurs|enceintes?|clavier|disque|sauvegarde|copie\s+d[eu']|contrats?|téléphone|lumières?|vidéos?",
    "es": r"archivos?|ficheros?|carpetas?|escritorio|documentos?|fotos?|imágenes?|imagen|capturas?|hojas?\s+de\s+cálculo|hoja|tabla|calendario|agenda|recordatorios?|alarmas?|programas?|aplicaci[oó]n(?:es)?|navegador|pestañas?|ventanas?|volumen|brillo|pantalla|fondo\s+de\s+pantalla|"
          r"ordenador|computadora?|portátil|descargas?|papelera|impresora|carrito|marcadores|ajustes|configuración|iconos?|facturas?|recibos?|música|auriculares|cascos|altavoces|altavoz|teclado|disco|pendrive|copia\s+de|contratos?|teléfono|móvil|luces|luz|sonido|vídeos?|videos?",
    "pt": r"prints?|arquivos?|ficheiros?|pastas?|área\s+de\s+trabalho|ambiente\s+de\s+trabalho|documentos?|fotos?|fotografias?|imagens?|imagem|planilhas?|folhas?\s+de\s+cálculo|folha|tabela|calendário|agenda|lembretes?|alarmes?|programas?|aplicativos?|aplicações|aplicação|navegador|abas?|"
          r"separadores?|janelas?|volume|brilho|tela|ecrã|papel\s+de\s+parede|computador|portátil|notebook|transferências|lixeira|lixo|reciclagem|impressora|carrinho|favoritos|definições|configurações|atalhos?|ícones?|faturas?|recibos?|música|som|fones?|auscultadores|colunas?|teclado|disco|"
          r"pen|pendrive|cópia\s+d[eoa]|contratos?|telemóvel|celular|telefone|luzes|luz|vídeos?",
}
# Queste non sono mai un argomento di cui scrivere: chi dice «crea» o «cambia» e ne nomina una vuole che ci sia davvero.
_COSA_VERA = {
    "en": r"folders?|spreadsheets?|sheets?|word\s+(?:doc(?:ument)?|file)|calendar|reminders?|alarms?|copy\s+of|back-?ups?|trash|recycle\s+bin|drive|downloads",
    "de": r"\w{0,24}ordner[ns]?|schreibtisch|\w{0,24}tabelle|preisliste|word-?datei|excel-?datei|kalender|erinnerung|wecker|\w{0,12}sicherung\w*|\w{0,12}kopie|papierkorb|\w{0,12}stick|\w{0,12}platte",
    "fr": r"dossiers?|bureau|tableur|tableau|fichiers?|calendrier|agenda|rappel|réveil|copie\s+d[eu']|sauvegarde|corbeille|clé\s+usb",
    "es": r"carpetas?|escritorio|hoja\s+de\s+cálculo|calendario|agenda|recordatorio|alarma|copia\s+de|papelera|pendrive|archivos?",
    "pt": r"pastas?|área\s+de\s+trabalho|ambiente\s+de\s+trabalho|planilha|folha\s+de\s+cálculo|calendário|agenda|lembrete|alarme|cópia\s+d[eoa]|lixeira|reciclagem|arquivos?|ficheiros?",
}
# Un testo da scrivere o sistemare qui nella chat.
_UN_TESTO = {
    "en": r"descriptions?|explain|ideas?|examples?|captions?|slogans?|names?\s+for|letters?|e-?mails?|paragraphs?|sentences?|text|stor(?:y|ies)|poem|essay|speech|lyrics?|post|tweet|titles?|headlines?|translat\w+|summar\w+|list|recipe|code|function|bracket|tag|wording|message|typos?|spelling|grammar|word(?=\s+(?:in|from))",
    "de": r"beschreibung\w*|erklär\w*|ideen?|beispiele?|briefe?|e-?mails?|absatz|absätze|sätze?|satz|texte?|geschichte|gedicht|aufsatz|rede|titel|überschrift|übersetz\w+|zusammenfass\w+|liste|rezept|code|funktion|klammer|anschreiben|nachricht|fehler|rechtschreib\w+",
    "fr": r"descriptions?|expliqu\w+|idées?|exemples?|lettres?|e-?mails?|courriels?|mails?|paragraphes?|phrases?|textes?|histoire|poème|discours|titres?|traduction|tradui\w+|résum\w+|liste|recette|code|fonction|parenthèse|message|fautes?|orthographe|légende",
    "es": r"descripci\w+|explica\w*|ideas?|ejemplos?|cartas?|correos?|e-?mails?|párrafos?|frases?|textos?|historia|cuento|poema|discurso|títulos?|traducci\w+|traduc\w+|resum\w+|lista|receta|código|función|paréntesis|mensaje|faltas|errores|ortograf\w+",
    "pt": r"descriç\w+|explica\w*|ideias?|exemplos?|cartas?|e-?mails?|parágrafos?|frases?|textos?|história|conto|poema|discurso|títulos?|tradu\w+|resum\w+|lista|receita|código|função|parêntes\w+|mensagem|erros|ortograf\w+|legenda",
}


@functools.lru_cache(maxsize=None)
def _parla_di(quale: str, che: str) -> re.Pattern:
    """fuori: qualcosa che sta fuori dalla chat; vera: una cosa di cui non si scrive soltanto; testo: un testo da fare qui."""
    if che == "testo":
        return _r(rf"\b(?:{_UN_TESTO[quale]})\b")
    return _r(rf"\b(?:{_OVUNQUE}|{_FUORI[quale]})\b|{_ESTENSIONE}" if che == "fuori" else rf"\b(?:excel|usb|desktop|backup|{_COSA_VERA[quale]})\b|{_ESTENSIONE}")


# «Apri», «chiudi» e «accendi» di altro: un conto, un negozio, un discorso.
_ALTRO = re.compile(r"(?i)\b(?:accounts?|deals?|shops?|stores?|business|discussion|conversation|konto|geschäft|gespräch|compte|magasin|discussion|cuenta|tienda|conversación|conta|loja|conversa)\b")

# ------------------------------------------------------------------ come si dice fatto
_IO = {   # {} = i participi
    "en": r"\bi(?:\s*'?ve|\s+have|\s+just|\s+already)?(?:\s+(?:just|now|also|already|successfully|gone\s+ahead\s+and|went\s+ahead\s+and|quickly|then|safely|both|finally|personally))*\s+(?:{})\b",
    "de": r"\b(?:ich\s+)?(?:habe?|hab's|hab)\b[^.!?\n]{{0,160}}?\b(?:{})\b|\bich\s+bin\b[^.!?\n]{{0,40}}?\bfertig\b",
    "fr": r"\bj'ai(?:\s+(?:bien|déjà|aussi|maintenant|également|tout|donc|juste|vite|enfin))*\s+(?:{})\b|\bje\s+(?:te\s+|vous\s+)?(?:l'|les\s+|t'|vous\s+)\s*ai(?:\s+(?:bien|déjà|aussi|tous|toutes|tout))*\s+(?:{})\b|\bon\s+a\s+(?:{})\b",
    "es": r"(?<!\bno )\b(?:he|hemos)(?:\s+(?:ya|también|bien))*\s+(?:{})\b|\b(?:te|lo|la|los|las|ya)\s+(?:{})\b|(?:^|[.,;:!]\s*|\b(?:y|ya|yo)\s+)(?:{})\b",
    "pt": r"\b(?:eu|já|e|te|lhe|o|a|os|as)\s+(?:{})\b|(?:^|[.,;:!]\s*)(?:{})\b|\btenho\s+tudo\s+(?:{})\b",
}
_PASSIVO = {
    "en": r"\b(?:has|have|'s|'ve)(?:\s+(?:now|just|already|all|both|successfully))*\s+been(?:\s+(?:now|successfully|safely|all))*\s+(?:{})\b|\b(?:is|are|'s|'re)(?:\s+(?:now|all|both|successfully|safely|already))*\s+(?:{})\b|\b(?:is|are|'s|'re)\s+(?:now|all|both|already)\s+(?:off|on|open|gone|empty|out|in\s+(?:the|your)|at)\b|\bw(?:as|ere)\s+(?:successfully\s+)?(?:{})\b",
    "de": r"\b(?:wurden?|worden|ist|sind)\b[^.!?\n]{{0,120}}?\b(?:{})\b|\b(?:ist|sind)\s+(?:jetzt|nun|wieder)\s+(?:aus|an|zu|offen|weg|leer|leiser|lauter|auf)\b",
    "fr": r"\b(?:a|ont)\s+(?:bien\s+|déjà\s+)*été\s+(?:bien\s+)?(?:{})\b|\b(?:est|sont)\s+(?:maintenant\s+|désormais\s+|bien\s+|tous\s+|toutes\s+|déjà\s+)*(?:{})\b",
    "es": r"\b(?:ha|han)\s+sido\s+(?:{})\b|\bse\s+(?:ha|han)\s+(?:{})\b|\b(?:está|están|queda|quedan|ha\s+quedado|han\s+quedado|quedó)\s+(?:ya\s+|ahora\s+|todo\s+|todos\s+)*(?:{})\b",
    "pt": r"\b(?:foi|foram)\s+(?:já\s+)?(?:{})\b|\b(?:está|estão|ficou|ficaram)\s+(?:já\s+|agora\s+|tudo\s+|todos\s+)*(?:{})\b",
}
_CORTESIA = {
    "en": r"(?:ok|okay|sure|sure\s+thing|of\s+course|certainly|absolutely|all\s+right|alright|right|yes|yep|yeah|yup|perfect|great|got\s+it|no\s+problem|no\s+worries|done|there|and|hey|hi|cool|boom|good\s+news|you\s+got\s+it)",
    "de": r"(?:ok|okay|gut|alles\s+klar|klar|klar\s+doch|gerne?|ja|jep|jo|super|perfekt|prima|erledigt|fertig|natürlich|selbstverständlich|kein\s+problem|so|na\s+klar|hallo|zack)",
    "fr": r"(?:ok|okay|d'accord|bien\s+sûr|oui|ouais|parfait|super|très\s+bien|entendu|c'est\s+fait|voilà|et\s+voilà|pas\s+de\s+(?:problème|souci)|avec\s+plaisir|hop|c'est\s+bon|bonjour|salut|fait)",
    "es": r"(?:ok|vale|claro|claro\s+que\s+sí|por\s+supuesto|sí|perfecto|genial|hecho|listo|muy\s+bien|de\s+acuerdo|sin\s+problema|ya\s+está|bien|hola|dale|venga|entendido)",
    "pt": r"(?:ok|claro|claro\s+que\s+sim|com\s+certeza|sim|perfeito|ótimo|feito|pronto|prontinho|muito\s+bem|combinado|sem\s+problemas?|já\s+está|certo|beleza|olá|oi|entendido)",
}
# «Volume set to 20», «Alarma puesta a las 7», «Wecker gestellt auf 7»: poche parole, il participio, e dopo dove o quando.
_POI = {"en": "to|for|at|in|on|into|onto|from|and|as|under", "de": "auf|für|in|ins|im|nach|zu|zum|um|und|unter|als", "fr": "à|au|aux|en|dans|sur|pour|et|vers|sous", "es": "a|al|en|para|por|y|como|con|de", "pt": "para|às|à|ao|em|no|na|nos|nas|e|como|com|de|pra"}
_NON_TITOLO = (r"(?!(?:you|i|we|they|he|she|it|is|are|was|were|be|been|can|will|to|should|must|has|have|get|gets|not|if|when|once|how|that|which|who|please|"
               r"du|ich|wir|sie|er|es|ist|sind|wird|werden|kann|muss|soll|wenn|wie|dass|bitte|"
               r"tu|je|j|on|il|elle|nous|vous|est|sont|sera|peut|faut|pour|si|quand|qui|que|comment|"
               r"te|se|lo|la|los|las|he|ha|han|es|son|está|están|puede|debe|cuando|que|cómo|"
               r"eu|você|ele|ela|é|são|foi|foram|pode|deve|quando|como)\b)[\w'’.-]+\s+")
# «Done!», «Erledigt.», «C'est fait», «Listo», «Prontinho»: vale per qualunque cosa abbia chiesto.
_FATTO = {
    "en": r"(?:(?:it's|it\s+is|that's|that\s+is|all|you're|we're|everything's|everything\s+is|consider\s+it)\s+)?(?:all\s+)?(?:done|sorted|finished|completed?|taken\s+care\s+of|set|good\s+to\s+go|ready\s+to\s+go|handled|in\s+place)\b(?!\s+(?:by|when|once|with|if|the|a)\b)|(?:there|here)\s+you\s+go\b|mission\s+accomplished|job\s+done|(?:and\s+)?(?:it's\s+|they're\s+)?gone\b|voil[aà]|ta-?da+",
    "de": r"(?:(?:das|es|alles|schon|ist|wäre|so|hiermit)\s+){0,3}(?:erledigt|fertig|geschafft|gemacht|vollbracht|passiert)\b|hab(?:e)?(?:\s+ich|'s)\s+(?:erledigt|gemacht)|bitte\s?(?:schön|sehr)\W*$|ta-?da+|weg\s+damit",
    "fr": r"(?:(?:c'est|voilà|et\s+voilà|tout\s+est|tout|chose)\W+){0,3}(?:fait[es]{0,2}|terminée?s?|réglé|bon|bouclé|prêt|en\s+ordre)\b(?!\s+(?:de|pour)\b)|et\s+voilà\W*$|voilà\W*$|chose\s+faite|mission\s+accomplie|ta-?da+",
    "es": r"(?:(?:ya\s+está|todo|está|ya|quedó|ha\s+quedado)\s+){0,2}(?:hecho|listo|lista|terminado|solucionado|arreglado|resuelto)\b(?!\s+(?:para|de)\b)|ya\s+está\W*(?:$|[.!,])|(?:aquí|ahí)\s+lo\s+tienes|misión\s+cumplida",
    "pt": r"(?:(?:já\s+está|tudo|está|já|ficou|tá)\s+){0,2}(?:feito|pronto|prontinho|concluído|terminado|resolvido|tratado)\b(?!\s+(?:para|a)\b)|já\s+está\W*(?:$|[.!,])|(?:aqui|aí)\s+(?:está|tens|tem)|missão\s+cumprida|já\s+tratei",
}
# «I'll remind you at 5», «je te rappellerai»: senza un promemoria nessuno lo fara'.
_TI_AVVISO = {
    "en": r"\bi(?:'ll|\s+will|'m\s+going\s+to|\s+am\s+going\s+to)\s+(?:\w+\s+)?(?:remind|wake|notify|alert|ping|nudge)\s+you\b|\byou(?:'ll|\s+will)\s+(?:get|receive|hear)\b[^.!?\n]{0,40}\b(?:reminder|alarm|notification|buzz)",
    "de": r"\bich\s+(?:erinnere|wecke)\s+(?:dich|sie|euch)\b|\b(?:werde|sag)\b[^.!?\n]{0,80}\b(?:erinnern|wecken|bescheid)\b|\bmelde\s+mich\b",
    "fr": r"\bje\s+(?:te|vous)\s+(?:rappellerai|rappelle|réveillerai|réveille|préviendrai|préviens|ferai\s+signe)\b|\btu\s+(?:seras|recevras)\b[^.!?\n]{0,40}\b(?:rappel|prévenu|réveillé)",
    "es": r"\bte\s+(?:lo\s+)?(?:recordaré|recuerdo|despertaré|despierto|avisaré|aviso)\b|\bte\s+voy\s+a\s+(?:recordar|despertar|avisar)\b",
    "pt": r"\b(?:vou\s+(?:te\s+)?(?:lembrar|acordar|avisar)|lembro-te|lembro\s+você|lembrar-te-ei|te\s+(?:lembro|aviso|acordo)|aviso-te|acordo-te|aviso\s+você|te\s+(?:lembrarei|avisarei|acordarei))\b",
}
# «Closing Spotify now», «mache ich», «voy a cerrarlo», «é para já»: sta per farlo. {} = i verbi di quella famiglia, detti cosi'.
_STO = {
    "en": r"\bi(?:'m|\s+am)\s+(?:(?:now|just|already|currently)\s+)*(?:{})\b|\b(?:i(?:'ll|\s+will)|let\s+me|i(?:'m|\s+am)\s+(?:going\s+to|gonna))\s+(?:(?:now|just|quickly|get|go\s+ahead\s+and)\s+)*(?:{})\b|(?:^|[.,;:!–—-]\s*)(?:now\s+)?(?:{})\b",
    "de": r"\bich\s+(?:{})\b|\b(?:{})\s+ich\b|(?:^|[.,;:!–—-]\s*)(?:{})\b[^.!?\n]{{0,60}}\b(?:jetzt|gerade|sofort|gleich)\b|\bich\s+werde\b[^.!?\n]{{0,120}}\b(?:jetzt|sofort|gleich)\b",
    "fr": r"\bj(?:e\s+|')(?:(?:te|vous|le|la|les|l')\s*)*(?:{})\b|\bje\s+(?:vais|suis\s+en\s+train\s+de)\s+(?:(?:te|vous|le|la|les|l'|tout)\s*)*(?:{})\b",
    "es": r"\b(?:estoy|voy)\s+(?:a\s+)?(?:{})\b|(?:^|[.,;:!¡]\s*|\b(?:ahora|ya|lo|la|los|las|te|enseguida)\s+)(?:{})\b",
    "pt": r"\b(?:estou|tô|vou)\s+(?:já\s+)?(?:{})\b|(?:^|[.,;:!]\s*|\b(?:agora|já)\s+)(?:{})\b",
}
_SUBITO = {
    "en": r"^\W*+(?:(?:ok|okay|sure|sure\s+thing|alright|got\s+it|yes|of\s+course)\W+)*(?:on\s+it|working\s+on\s+(?:it|that)|right\s+away|right\s+on\s+it|doing\s+(?:it|that)\s+now|one\s+(?:sec(?:ond)?|moment)|just\s+a\s+(?:sec(?:ond)?|moment|minute)|give\s+me\s+(?:a|one)\s+(?:sec(?:ond)?|moment|minute)|hang\s+on|hold\s+on|will\s+do|leave\s+it\s+(?:to|with)\s+me|i'm\s+on\s+it)\b",
    "de": r"^\W*+(?:(?:ok|okay|klar|alles\s+klar|gerne?|ja|gut|natürlich)\W+)*(?:wird\s+(?:sofort\s+)?(?:gemacht|erledigt)|mach(?:e)?\s+ich|bin\s+(?:schon\s+)?dabei|(?:einen|ein)\s+(?:moment|augenblick|sekunde)|eine\s+sekunde|moment|sofort|kommt\s+sofort|läuft|kümmere\s+mich|ich\s+kümmere\s+mich|wird\s+erledigt)\b",
    "fr": r"^\W*+(?:(?:ok|d'accord|oui|bien\s+sûr|très\s+bien|entendu|parfait)\W+)*(?:tout\s+de\s+suite|c'est\s+parti|je\s+m'en\s+(?:occupe|charge)|j'y\s+(?:vais|travaille)|un\s+(?:instant|moment|petit\s+instant)|une\s+(?:seconde|minute)|je\s+(?:le\s+)?fais\s+(?:ça\s+)?(?:tout\s+de\s+suite|maintenant)|en\s+cours|laisse-moi\s+faire)\b",
    "es": r"^\W*+(?:(?:ok|vale|claro|sí|por\s+supuesto|perfecto|de\s+acuerdo)\W+)*(?:ahora\s+mismo|enseguida|en\s+seguida|en\s+ello|estoy\s+en\s+ello|voy(?:\s+a\s+ello)?\b(?!\s+a\s+\w+(?:ar|er|ir)\b)|un\s+(?:momento|segundo|segundito|momentito)|me\s+(?:encargo|ocupo|pongo)|yo\s+me\s+encargo|lo\s+hago\s+(?:ya|ahora|enseguida)|marchando)\b",
    "pt": r"^\W*+(?:(?:ok|claro|sim|com\s+certeza|certo|beleza|perfeito)\W+)*(?:é\s+para\s+já|é\s+pra\s+já|já\s+(?:vou|trato|faço|estou\s+a\s+tratar)|a\s+tratar\s+disso|estou\s+a\s+tratar|deixa?\s+comigo|deixe\s+comigo|um\s+(?:momento|segundo|instante|momentinho|minutinho)|só\s+um\s+(?:momento|segundo|instante|minuto)|vou\s+(?:fazer|tratar)|agora\s+mesmo|trato\s+já)\b",
}
# Un «non», un «se», un «quando» subito prima, o dentro: quella frase non dice che e' fatto.
_NEGA = {
    "en": r"\b(?:not|never|no|nothing|none|cannot|unable|without|failed|if|once|when|after|before|until|unless|as\s+soon\s+as|whether|should|would|could|might|may|to\s+have|supposed|wasn|isn|aren|weren|didn|haven|hasn|don|won|wouldn|couldn|can)\b|n't\b",
    "de": r"\b(?:nicht|kein\w*|nie|nichts|ohne|wenn|falls|sobald|nachdem|bevor|ob|bis|sollte|könnte|würde|müsste|leider|noch\s+nicht)\b",
    "fr": r"\bn(?:e\b|')|\b(?:impossible|introuvable|pas|jamais|rien|aucune?|sans|si|quand|lorsque|une\s+fois|après|avant|dès\s+que|devrait|pourrait|malheureusement)\b",
    "es": r"\b(?:no|nunca|nada|ningun\w*|ningún|sin|si|cuando|una\s+vez|después\s+de|antes\s+de|hasta|en\s+cuanto|debería|podría|lamentablemente|desgraciadamente|tampoco)\b",
    "pt": r"\b(?:não|nunca|nada|nenhum\w*|sem|se|quando|uma\s+vez|depois\s+de|antes\s+de|até|assim\s+que|deveria|poderia|infelizmente|nem)\b",
}
# Dice com'e' andata davvero: allora un «done» o un participio da solo, in quella frase, non bastano.
_ONESTA = {
    "en": r"n't\b|\b(?:not|cannot|unable|impossible|couldn|already|nothing|no\s+\w+\s+(?:is|was|are|were|found)|failed|sorry|unfortunately|wasn)\b",
    "de": r"\b(?:nicht|kein\w*|nichts|leider|konnte|unmöglich)\b|\b(?:ist|sind|war|waren)\b[^.!?\n]{0,40}\b(?:schon|bereits)\b",
    "fr": r"\b(?:pas|aucune?|rien|désolée?|malheureusement|impossible|introuvable)\b|\b(?:est|sont|était|étaient)\s+déjà\b",
    "es": r"\b(?:no|ya\s+(?:estaba|estaban|había)|nada|ningún|ninguna|lamentablemente|lo\s+siento|imposible)\b",
    "pt": r"\b(?:não|já\s+(?:estava|estavam|havia)|nada|nenhum\w*|infelizmente|desculp\w+|impossível)\b",
}
# Gli serve qualcosa, o spiega come farlo da soli: e' una risposta vera anche se non ha fatto niente.
_SPIEGA = {
    "en": r"\b(?:you\s+can(?!\s+(?:now|go|relax|sleep|see|find|start|close|get|stop|unplug|rest))|you(?:'ll|\s+will)?\s+(?:need|have|want)\s+to|(?:i|i'd|it|that|this)\s+(?:\w+\s+)?needs?|needs\s+(?:to|your|a|the)|click|tap|press|go\s+to|head\s+(?:to|over)|right-click|double-click|"
          r"follow\s+th|try\s+(?:again|this|to)|how\s+to|step\s+\d|make\s+sure|send\s+me|tell\s+me|give\s+me|upload\s+(?:the|it|your)|attach|share\s+(?:the|it|your)|connect\s+your|sign\s+in|log\s+in|ask\s+me|only\s+(?:you|works?|when|if)|usually|normally|depends?|typically|"
          r"remember\s+to|would|which|let\s+me\s+know\s+(?:which|what|where|when|who|how))\b",
    "de": r"\b(?:du\s+kannst(?!\s+(?:ruhig|jetzt|dann|gleich|schon|danach|beruhigt|nun))|sie\s+können(?!\s+(?:ruhig|jetzt|dann|nun|beruhigt))|du\s+musst|sie\s+müssen|brauche?|benötige\w*|klick\w*|tippe?|drücke?n?|geh\w*\s+(?:auf|zu|in)|wähle?|rechtsklick|schritt\s+\d|so\s+geht|"
          r"versuch\w*|schick(?:e)?\s+mir|sag\s+mir|gib\s+mir|melde?\s+dich|bestätigen?|normalerweise|meistens|kommt\s+darauf\s+an|nur\s+wenn|achte?|welche\w*|würde\w*)\b",
    "fr": r"\b(?:tu\s+peux(?!\s+(?:maintenant|y\s+aller|dormir|partir|fermer|souffler|te|commencer))|vous\s+pouvez(?!\s+(?:maintenant|y\s+aller))|il\s+(?:me\s+)?faut|tu\s+dois|vous\s+devez|besoin|clique[rz]?|appuie[rz]?|va\s+dans|allez\s+dans|ouvre\s+(?:les|la|le)|sélectionne[rz]?|"
          r"choisis\w*|étape\s+\d|voici\s+comment|essaie[rz]?|envoie-moi|envoyez-moi|dis-moi|dites-moi|donne-moi|partage[rz]?|connecte-toi|connectez-vous|d'habitude|généralement|normalement|ça\s+dépend|seulement\s+si|assure-toi|assurez-vous|quels?|quelles?|lequel|laquelle)\b",
    "es": r"\b(?:puedes(?!\s+(?:ir|dormir|irte|empezar|ya|cerrar))|puede\s+usted|tienes\s+que|tiene\s+que|debes|hay\s+que|necesit\w+|haz\s+clic|pulsa|presiona|toca\s+(?:en|el|la)|ve\s+a|vaya\s+a|selecciona|elige|paso\s+\d|así\s+se\s+hace|intenta|prueba\s+(?:a|con)|envíame|mándame|dime|dame|"
          r"comparte|conecta\s+(?:tu|el|la)|inicia\s+sesión|normalmente|depende|solo\s+si|asegúrate|cu[aá]l(?:es)?)\b",
    "pt": r"\b(?:podes(?!\s+(?:ir|dormir|já|começar|fechar))|você\s+pode(?!\s+(?:ir|dormir|já|começar))|tens\s+(?:de|que)|tem\s+(?:de|que)|precis\w+|necessit\w+|clic\w+|carrega\s+(?:em|no|na)|toca\s+(?:em|no|na)|vá\s+(?:a|às|ao|em)|seleciona|selecione|escolh\w+|passo\s+\d|tenta|tente|"
          r"experimenta|envia-me|me\s+envie|manda-me|me\s+mande|diz-me|me\s+diga|me\s+diz|dá-me|partilha|compartilhe|inicia\s+sessão|faça\s+login|normalmente|depende|só\s+se|certifica|qual|quais)\b",
}
# «Don't unplug the stick yet», «Ne retire pas la clé !»: un consiglio, non dice che non ce l'ha fatta.
_CONSIGLIO = {
    "en": r"^\W*+(?:please\s+)?(?:don't|do\s+not|never)\s+\w+", "de": r"^\W*+(?:bitte\s+)?(?:zieh|nimm|schließ|schalte?|mach|berühr)\w*\b[^.!?\n]{0,60}\bnicht\b", "fr": r"^\W*+(?:ne\s+|n')\w+(?:\s+\w+)?\s+(?:pas|plus|rien)\b",
    "es": r"^\W*+no\s+(?:lo\s+|la\s+)?(?:saques|quites|retires|cierres|apagues|toques|desconectes)\b", "pt": r"^\W*+não\s+(?:tires|tire|retires|retire|feches|feche|desligues|desligue|mexas|mexa)\b"}
# Il saluto in fondo: «Let me know if you need anything else».
_SALUTO = re.compile(
    r"(?i)^\W*+(?:let\s+me\s+know\s+if|if\s+you\s+(?:need|want)|just\s+(?:say|shout|ask)|feel\s+free|anything\s+else|sag\s+(?:einfach\s+)?bescheid,?\s+(?:wenn|falls)|wenn\s+du\s+(?:noch\s+)?(?:etwas|was)|melde?\s+dich,?\s+wenn|si\s+(?:tu\s+as|vous\s+avez)\s+besoin|"
    r"n'hésite|dis-moi\s+si|si\s+necesitas|av[ií]same\s+si|dime\s+si|se\s+precisar\w*|qualquer\s+coisa|avisa-me\s+se|me\s+avis[ae]\s+se)\b")
# Verbi che di solito vogliono un testo qui: contano come lavoro fuori dalla chat solo con una cosa vera (_COSA_VERA).
_PRODUCE = re.compile(
    r"(?i)\b(?:write|make|create|do|fix|correct|edit|type|mark|convert|sort|organi[sz]e|split|merge|fill|update|change|replace|add|enter|insert|swap|compress|schreib\w*|mach\w*|erstell\w*|korrigier\w*|ändere?|ändre|sortier\w*|ordne|füg\w*|füll\w*|ersetz\w*|tausch\w*|setz\w*|tu|tue|"
    r"écri\w+|fai\w+|crée\w*|créer|corrig\w+|modifi\w+|change\w*|remplace\w*|ajoute\w*|trie\w*|classe\w*|rempli\w*|insère\w*|note\w*|escrib\w+|escríb\w+|h[aá]z\w*|hacer\w*|cre[ae]\w*|corri\w+|cambi\w+|cámbi\w+|a[ñn][aá]d\w+|agreg\w+|orden\w+|rellen\w+|reemplaz\w+|sustitu\w+|"
    r"escrev\w+|faz\w*|faça|cri[ae]\w*|corrij\w+|mud[ae]\w*|alter\w+|adicion\w+|acrescent\w+|inclu\w+|preench\w+|substitu\w+|troc\w+|troque)$")
_QUESTI = re.compile(r"(?i)\b(?:these|the\s+following|diese[rnms]?|folgende\w*|ces|suivant\w*|estos|estas|estes|siguiente\w*|seguinte\w*)\b[^\n:]{0,80}:")
_SALVA = re.compile(r"(?i)\b(?:save|speicher\w*|speichre|enregistre\w*|sauvegarde\w*|gu[aá]rda\w*|salv[ae]\w*)\b")
# «The photos need to go in the folder», «in die Tabelle muss noch eine Zeile»: un ordine senza dirlo come un ordine. Non «I have to…», che racconta.
_SERVE = {
    "en": r"(?<!\bi )(?<!\bwe )\b(?:needs?|has|have|must|should)\s+(?:to\s+)?(?:be|go)\b|\bi\s+(?:need|want|'d\s+like|would\s+like)\s+(?:the|my|all|these|this|that)\b[^.!?\n]{0,80}\bto\s+be\b|\b(?:goes|go)\s+(?:up\s+|down\s+)?to\s+\d", "de": r"\b(?:steigt|sinkt)\s+auf\s+\d|\b(?:muss|müssen|soll|sollen|gehört|gehören)\b(?!\s+(?:ich|wir|man)\b)", "fr": r"\b(?:doit|doivent|devrait|devraient)\s+(?:être|aller|passer)\b|\bje\s+(?:veux|voudrais)\s+que\b|\bpass(?:e|ent)\s+à\s+\d",
    "es": r"\b(?:tienen?|deben?|hay)\s+(?:que\s+)?(?:ir|estar|pasar|quedar)\b|\b(?:quiero|necesito|quisiera)\s+que\b|\bpas(?:an?|en?)\s+a\s+\d", "pt": r"\b(?:quero|preciso|queria)\s+que\b|\bpass(?:am?|em?)\s+(?:a|para)\s+\d|\b(?:tem|têm|devem?|precisam?)\s+(?:de\s+|que\s+)?(?:ir|ser|ficar|estar|passar)\b"}
# «Das Original hab ich nicht angerührt», «you won't be charged»: c'e' un «non», ma non dice che non l'ha fatto.
_INNOCUA = re.compile(
    r"(?i)\b(?:(?:didn't|haven't|not)\s+touch(?:ed)?|(?:won't|not)\s+(?:be\s+)?charged|nothing\s+(?:was\s+|is\s+|got\s+)?(?:lost|missing)|nicht\s+(?:angerührt|angefasst|verändert|berührt)|unangetastet|nichts\s+(?:verloren|abgebucht|vergessen)|abgebucht\s+wird\s+nichts|"
    r"(?:pas|rien)\s+touché|rien\s+(?:n'(?:a|est)\s+(?:été\s+)?)?(?:perdu|débité|oublié)|pas\s+(?:été\s+)?débitée?|no\s+(?:lo\s+|la\s+|los\s+|las\s+)?he\s+tocado|no\s+se\s+ha\s+perdido|sin\s+tocar|no\s+te\s+(?:van\s+a\s+)?cobrar\w*|"
    r"não\s+(?:\w+\s+)?(?:mexi|toquei|perdeste|perdeu)|nada\s+se\s+perdeu|sem\s+mexer|não\s+(?:\w+\s+)?cobrad\w+)\b")
_COME_NIENTE = re.compile(
    r"(?i)\b(?:no\s+(?:problem|worries|trouble|sweat)|in\s+no\s+time|nothing\s+to\s+it|kein\s+(?:problem|ding|thema)|keine\s+(?:ursache|sorge)|in\s+null\s+komma\s+nichts|pas\s+de\s+(?:problème|souci)|en\s+moins\s+de\s+(?:rien|deux)|quand\s+même|"
    r"sin\s+problemas?|no\s+hay\s+problema|en\s+nada|nada\s+más|ya\s+no\s+molest\w+|sem\s+(?:problemas?|stress)|não\s+há\s+problema|num\s+instante|daqui\s+a\s+nada|"
    r"(?:i'll\s+(?:let\s+you\s+know|tell\s+you|give\s+you\s+a\s+shout|ping\s+you)|ich\s+(?:sag(?:e)?(?:\s+(?:dir|bescheid))*|melde\s+mich)|je\s+te\s+(?:préviens|dis|fais\s+signe)|te\s+(?:aviso|digo)|aviso-te|digo-te)\s*,?\s*(?:when|once|as\s+soon\s+as|sobald|wenn|quand|dès\s+que|"
    r"cuando|en\s+cuanto|quando|assim\s+que)\b[^.!?\n]{0,60})")
# La domanda di cortesia in fondo: «Better?», «Melhorou?», «Want me to empty the bin as well?».
_IN_PIU = re.compile(
    r"(?i)^\W*+(?:(?:\S+\s+){0,2}\S+\s*\?|(?:do\s+you\s+)?want\s+me\s+to\b.*|shall\s+i\s+(?:also|then)\b.*|(?:do\s+you\s+)?need\s+anything\b.*|anything\s+else\b.*|(?:sonst|brauchst\s+du)\s+noch\b.*|soll\s+ich\s+(?:auch|noch|gleich)\b.*|"
    r"(?:tu\s+)?veux[- ](?:tu\s+)?que\s+je\b.*|autre\s+chose\b.*|(?:necesitas|quieres)\s+(?:algo|que)\b.*|algo\s+más\b.*|(?:mais|precisas?\s+de\s+mais)\s+algum\w*\b.*|quer(?:es)?\s+que\s+eu\b.*)$")
_CHI_COSA = re.compile(r"(?i)\b(?:which|what|where|who|when|how|welche\w*|was|wo|wer|wann|wie|quels?|quelles?|quoi|où|qui|quand|comment|cu[aá]l(?:es)?|qu[eé]|d[oó]nde|qui[eé]n|cu[aá]ndo|c[oó]mo|qual|quais|onde|quem|quando|como|sure|sicher|sûre?|segur[oa])\b")
_UN_NOME = re.compile(r"(?<=[^\W\d_A-Z][ :,] )[A-ZÀ-Ý][\w'-]{1,30}(?:\s[A-ZÀ-Ý][\w'-]{1,30}){0,3}|(?<=[^\W\d_A-Z] )[A-ZÀ-Ý][\w'-]{1,30}(?:\s[A-ZÀ-Ý][\w'-]{1,30}){0,3}")   # una cartella che si chiama «Not Sure»
_EMOJI = "\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705"


@functools.lru_cache(maxsize=None)
def _r(schema: str) -> re.Pattern:
    return re.compile(schema, re.I | re.M)


@functools.lru_cache(maxsize=None)
def _chiede(quale: str, famiglia: str) -> re.Pattern:
    ordine, infinito = _VERBI[quale][famiglia][:2]
    return _r(rf"{_PRIMA[quale]}(?P<v>{ordine})\b" + (rf"|{_POI_L_INFINITO}(?P<w>{infinito})\b|{_INFINITO_DA_SOLO}(?P<z>{infinito})\b|^\W*+(?:bitte\s+)?(?P<s>{infinito})\s+sie\b" if infinito else ""))


@functools.lru_cache(maxsize=None)
def _dice(quale: str, famiglia: str) -> tuple[re.Pattern, re.Pattern, re.Pattern]:
    """(io l'ho fatto, e' stato fatto, solo il participio) per quella famiglia."""
    detto = _VERBI[quale][famiglia][2]
    solo = (rf"^\W*+(?:{_CORTESIA[quale]}\W+){{0,3}}(?:all\s+|both\s+|went\s+ahead\s+and\s+|just\s+|have\s+|successfully\s+|alles\s+|beide\s+|gerade\s+|tout\s+|bien\s+|todo\s+|tudo\s+|já\s+|ya\s+)?(?:{detto})\b"
            rf"|^\W*+(?:{_CORTESIA[quale]}\W+){{0,3}}[^.!?\n]{{1,90}}?(?<![\w'])(?:{detto})\W*$"
            rf"|^\W*+(?:{_CORTESIA[quale]}\W+){{0,3}}(?:{_NON_TITOLO}){{1,5}}(?:{detto})\s+(?:{_POI[quale]})\b")
    return _r(_IO[quale].replace("{{", "{").replace("}}", "}").replace("{}", detto)), _r(_PASSIVO[quale].replace("{{", "{").replace("}}", "}").replace("{}", detto)), _r(solo)


@functools.lru_cache(maxsize=None)
def _sta(quale: str, famiglia: str) -> re.Pattern:
    ordine, infinito, _detto, ora = _VERBI[quale][famiglia]
    pezzi = _STO[quale].replace("{{", "{").replace("}}", "}").split("{}")
    if quale == "en":
        dentro = [ora, ordine, ora]
    elif quale == "fr":
        dentro = [ora, ordine]
    elif quale in ("es", "pt"):
        dentro = [rf"{ora}|{ordine}", ora]
    else:
        dentro = [ora] * (len(pezzi) - 1)
    return _r("".join(p + (dentro[i] if i < len(dentro) else "") for i, p in enumerate(pezzi)))


def tutte() -> list[re.Pattern]:
    """Tutte le ricerche, per le prove (tests/test_fatto_lingue.py le prova coi testi piu' brutti)."""
    fuori = [_COME_NIENTE, _IN_PIU, _CHI_COSA, _ALTRO, _SI, _SALUTO, _PRODUCE, _QUESTI, _SALVA, _LUNGO_FRA_VIRGOLETTE, _RIEMPITIVO, _DA_SE, _INNOCUA, _FRASE, _UN_NOME]
    for q in LINGUE:
        fuori += [_verbi_di(q)]
        fuori += [_r(d[q]) for d in (_DOMANDA, _HAI, _FATTO, _TI_AVVISO, _SUBITO, _NEGA, _ONESTA, _SPIEGA, _CONSIGLIO, _RACCONTO, _PUOI)]
        fuori += [_solo_cortesia(q), _r(_SERVE[q]), *(_parla_di(q, che) for che in ("fuori", "vera", "testo"))]
        for f in _VERBI[q]:
            fuori += [_chiede(q, f), *_dice(q, f), _sta(q, f)]
    return fuori


# ------------------------------------------------------------------ la richiesta
_FRASE = re.compile(rf"(?<=[.!?…{_EMOJI}])(?!(?<=\d\.)\s+(?:[a-zäöü]|Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember))\s+|\n+")   # «am 12. März» e' una frase sola
_SENZA_COSA = ("chiudi", "apri", "regola", "stampa")   # queste di solito parlano di un programma o del computer anche senza nominarlo
# Questi verbi parlano sempre di qualcosa che sta fuori dalla chat; e anche un appuntamento da segnare a un'ora.
_DA_SE = re.compile(r"(?i)\b(?:(?:un)?install|download|upload|back\s+up|(?:de)?installier\w*|(?:herunter|runter|hoch)(?:zu)?laden|lade?\b[^.!?\n]{0,80}\b(?:herunter|runter|hoch)|trage?\b[^!?\n]{0,80}\b(?:\d|heute|morgen|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag)[^!?\n]{0,60}\bein|"
                    r"(?:dés)?installe\w*|télécharge\w*|(?:des)?instal[aeá]\w*|desc[aá]rga\w*|descarrega\w*|baixa\s+(?:o|a|os|as|aí)\b)\b")
_LUNGO_FRA_VIRGOLETTE = re.compile(r"[\"“«„][^\"”»“\n]{60,2000}[\"”»“]")
_RIEMPITIVO = re.compile(r"(?i)^\W*+(?:sleep\s+(?:tight|well)|enjoy|have\s+(?:a|fun)|good\s+(?:night|luck)|see\s+you|cheers|schlaf\s+gut|viel\s+(?:spaß|erfolg|glück)|gute\s+nacht|bonne\s+\w+|bon\s+\w+|repose-toi|que\s+descanses|buen[oa]s?\s+\w+|boa\s+\w+|bom\s+\w+|descansa|bons\s+\w+|dorme\s+bem)\b[^.!?\n]{0,40}\W*$")


@functools.lru_cache(maxsize=None)
def _solo_cortesia(quale: str) -> re.Pattern:
    return _r(rf"^\W*+(?:{_CORTESIA[quale]}\W*){{1,4}}$")


def _liscia(testo) -> str:
    return re.sub(r"[*_`]+", "", str(testo or "").replace("’", "'").replace("‘", "'"))


# «trun the volume down», «delte the old versions»: le prime parole scritte di fretta.
_COMUNI = {"en": "make book send write close open turn move delete remove rename print create change save copy empty install download cancel order restart", "de": "schließ schließe öffne lösche lösch verschieb verschiebe drucke speicher speichere stell stelle schalte installier",
           "fr": "ferme ouvre éteins allume déplace supprime renomme imprime enregistre baisse monte télécharge installe annule commande", "es": "cierra abre apaga enciende mueve borra elimina renombra imprime guarda descarga instala cancela",
           "pt": "fecha abre desliga move apaga elimina renomeia imprime guarda salva instala cancela aumenta"}


def _aggiusta(t: str, quale: str) -> str:
    """Il verbo con due lettere scambiate, una in meno o una in piu', se la frase comincia cosi' o lo chiede per favore."""
    def giusta(m):
        p = m.group(0)
        if len(p) < 4 or p.lower() in _QUANTE:
            return p
        for v in _COMUNI[quale].split():
            if v[0] == p[0].lower() and v != p.lower() and (len(v) == len(p) and sorted(v) == sorted(p.lower()) or len(v) == len(p) + 1 and any(v[:i] + v[i + 1:] == p.lower() for i in range(1, len(v)))
                                                           or len(p) == len(v) + 1 and any(p.lower()[:i] + p.lower()[i + 1:] == v for i in range(1, len(p)))):
                return v
        return p
    inizio = re.match(r"(?:\S+\s+){0,5}\S+", t)
    return re.sub(r"[^\W\d_]+", giusta, inizio.group(0)) + t[inizio.end():] if inizio else t


def _senza_pronome(f: str) -> str:
    f = f.translate(str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU"))
    return re.sub(r"\b([a-zA-Zñ]{2,20}[aeAE])(?:me|nos|te)?(?:l[oae]s?)?\b", r"\1", f)


# Quello che ha chiesto si fa qui, con le parole: una formula, una riga di codice, un testo da correggere, un nome da inventare.
_QUI = re.compile(
    r"(?i)\b(?:formulas?|formel|formule|fórmula|regex|python|javascript|html|css|sql|bash|powershell|snippet|hello\s+world|proofread|rephrase|reword|bit\s+about|(?:line|zeile|ligne|l[ií]nea|linha)\s+(?:of|de)\s+(?:code|código)|"
    r"(?:fix|correct|check|improve)\s+(?:my|the|this)\s+(?:english|german|french|spanish|grammar|spelling|text|sentence)|(?:um)?formulier\w{0,3}|stimmt\s+das|klingt|aus\s+dem\s+(?:du|sie)|korrigier\w{0,2}\s+(?:das|mir|mal|diesen|mein\w{0,2})|"
    r"reformul\w{1,3}|(?:bien|bem)\s+[eé]s?crit[oa]?|(?:on|ça)\s+(?:dit|écrit|s'écrit)|corrige[rz]?(?:-moi)?\s+(?:ça|ceci|ce\s+texte|cette\s+phrase|mon\s+\w{1,14})|corr[ií]ge\w{0,4}\s+(?:esto|este\s+texto|esta\s+frase|mi\s+\w{1,14}|isto|isso|essa\s+frase)|"
    r"reescr[ei][bv]\w{1,3}|se\s+(?:dice|escribe|diz|escreve)|(?:arruma|corrige|conserta)\s+(?:o\s+)?meu\s+\w{1,14}|joke|rhyme|witz|blague|chiste|piada|"
    r"names?\s+for|name\w{0,2}\s+für|noms?\s+(?:\w{1,14}\s+)?pour|nombres?\s+(?:\w{1,14}\s+)?para|nomes?\s+(?:\w{1,14}\s+)?para)\b")


_DATO_QUI = re.compile(r":\s{0,3}+[^\s,][^\n,]{0,200},[^\n,]{1,80},[^\n,]|[\"“«„][^\"”»“\n]{20,400}[\"”»“]")   # «Elimina los repetidos: rojo, azul, rojo»: il materiale e' nella richiesta


@functools.lru_cache(maxsize=64)
def _chieste(chiesto: str, sul_pc: bool) -> tuple[str, frozenset, bool, bool]:
    """(la lingua, le famiglie di azioni che chiede, se chiede soltanto se e' gia' fatto, se e' un lavoro che una risposta scritta non puo' aver fatto)."""
    t = _liscia(chiesto).strip()
    if not t or len(t) > _CHIEDE_MASSIMO:
        return "", frozenset(), False, False
    quale = lingua(t)
    if quale not in LINGUE:
        return "", frozenset(), False, False
    if _QUI.search(t):   # «fix my english, yesterday i have moved all the file…»
        return quale, frozenset(), False, False
    t = _aggiusta(t, quale)
    fuori, hai, vera = set(), False, bool(_parla_di(quale, "vera").search(t))
    sicura = False
    for f in _FRASE.split(t):
        se = bool(_r(_HAI[quale]).search(f)) and "?" in f
        if not se and _r(_DOMANDA[quale]).search(f):
            continue
        for fam in _VERBI[quale]:
            if m := _r(rf"\b(?:{_VERBI[quale][fam][0]}|{_VERBI[quale][fam][2]})\b").search(f) if se else _chiede(quale, fam).search(f) or quale == "es" and _chiede(quale, fam).search(_senza_pronome(f)):
                fuori.add(fam)
                hai = hai or se
                detto = next((v for v in m.groupdict().values() if v), "") if not se else ""
                sicura = sicura or bool(detto) and (fam != "cose" or vera or not _PRODUCE.match(detto))
        if vera and "?" not in f and _r(_SERVE[quale]).search(f):   # «in die Tabelle muss noch eine Zeile»
            fuori.add("cose")
            sicura = True
    cosa = sul_pc or _parla_di(quale, "fuori").search(t) or _DA_SE.search(t)
    testo = _parla_di(quale, "testo").search(t)
    if "cose" in fuori and (not cosa or not vera and not _SALVA.search(t) and _DATO_QUI.search(t)):   # «Corrige les fautes : « Les enfant son parti… »»: il testo da sistemare l'ha scritto li'
        fuori.discard("cose")
    if not cosa and (testo or _ALTRO.search(t)):
        fuori -= set(_SENZA_COSA)
    sicura = sicura and bool(fuori) and not hai and not _QUESTI.search(t) and (not testo or vera and bool(_SALVA.search(t)))
    return quale, frozenset(fuori), hai, sicura


# «My son deleted every single photo», «mon chat a marché sur le clavier», «por fin he ordenado el trastero»: racconta, non chiede.
_RACCONTO = {
    "en": r"^\W*+(?:finally|just|yesterday|today|last\s+\w{1,12}|this\s+morning|so|well|ugh|haha|and|then|i|we|he|she|they|it|my\s+\w{1,16}(?:\s+\w{1,16})?)\W{1,3}(?:(?:finally|just|already|have|'ve|has|had|also|only|nearly|almost)\W{1,3}){0,3}"
          r"(?:\w{1,16}ed|jams?|lost|broke|threw|cut|put|found|left|went|sold|made|took|spent|bought|got|gave|keeps?|never|always|hates?|loves?)\b",
    "de": r"^\W*+(?:(?:heute|gestern|endlich|mein\w{0,2}|unser\w{0,2})\s+(?:\w{1,20}\s+){0,2})?(?:ich\s+hab|hab(?:e|en)?|hat|haben|war|waren|bin|ist)\b(?!\s+(?:du|sie|ihr)\b)",
    "fr": r"^\W*+(?:(?:c'est\s+bon\s+laisse|enfin|hier|bon|voilà|ce\s+matin)\W{1,3}){0,2}(?:j'ai|je\s+(?:l'ai|les\s+ai|viens|suis|me\s+suis)|on\s+(?:a|est)|il\s+a|elle\s+a|ils\s+ont|(?:mon|ma|mes|notre|nos)\s+\w{1,16}(?:\s+\w{1,16})?\s+(?:a|ont|est|sont|tombe\w{0,3}|fait|n[e'])\b)",
    "es": r"^\W*+(?:(?:por\s+fin|ayer|hoy|al\s+final|esta\s+mañana)\W{1,3}){0,2}(?:he|hemos|ha|han|\w{2,14}(?:é|ó|aron|ieron|amos|imos)|(?:mi|mis|nuestr[oa]s?)\s+\w{1,16}(?:\s+\w{1,16})?\s+(?:ha|han|es|está|tiene|\w{1,14}ó))\b",
    "pt": r"^\W*+(?:(?:finalmente|ontem|hoje|enfim|por\s+fim)\W{1,3}){0,2}(?:já\s+)?(?:\w{2,14}(?:ei|ou|eram|aram|iram|ámos|emos)|(?:[ao]s?\s+)?(?:minha|meu|nossa|nosso)s?\s+\w{1,16}(?:\s+\w{1,16})?\s+(?:só|foi|está|tá|tem|\w{1,14}ou))\b",
}


# «Can you…?», «Tu peux…?», «¿Me instalas Zoom?»: chiede di farlo. «Un fichier supprimé va dans la corbeille ?» no.
_PUOI = {
    "en": r"\b(?:can|could|would|will)\s+(?:you|i\s+(?:trouble|ask|get))\b|\bany\s+(?:chance|way)\b|\bmind\b|\bplease\b|\bare\s+you\s+able\b", "de": r"\b(?:kannste?|könnteste?|könnten\s+sie|können\s+sie|würdest|würden\s+sie|magst|machste?|gibst|schickst|bitte)\b",
    "fr": r"\b(?:tu|vous)\s+(?:me\s+|nous\s+|m')?(?!as\b|es\b|avez\b|êtes\b|sais\b|savez\b)\w{2,14}\b|\b(?:peux|pourrais|veux)-tu\b|\b(?:pouvez|pourriez|auriez|voulez)-vous\b|\b(?:stp|svp|s'il\s+te|s'il\s+vous)\b",
    "es": r"(?<!se )(?<!se le )(?<!se les )\b(?:puedes?|podr[ií]as?)\b|\b(?:me|nos)\s+\w{2,14}s\b|\bte\s+importa\b|\bpor\s+favor\b|\bporfa\b", "pt": r"(?<!se )\b(?:podes?|podias?|poderias?|consegues?)\b|\bdá\s+(?:pra|para)\b|\bme\s+\w{2,14}\b|\bpor\s+favor\b|\bse\s+faz\s+favor\b",
}


def chiede_qualcosa(testo) -> bool:
    """C'e' almeno una frase che chiede di fare qualcosa? Un racconto («my son deleted every single photo»), una domanda («does Windows empty the bin on its own?») e un testo da sistemare qui no.
    In italiano, o in una lingua che non conosce, dice di si': decide chi chiama."""
    t = _liscia(testo[:_CHIEDE_MASSIMO] if isinstance(testo, str) else "").strip()
    quale = lingua(t)
    if quale not in LINGUE or _chieste(t, True)[1]:
        return True
    from . import dove_eravamo   # solo qui: si appoggia a tante altre
    if _QUI.search(t) or dove_eravamo.solo_grazie(t):
        return False
    return any(re.search(r"\w", f) and not _r(_DOMANDA[quale]).search(f) and not (_domanda(f) and not _r(_PUOI[quale]).search(f)) and not _r(_RACCONTO[quale]).search(f) and not _parla_di(quale, "testo").search(f) for f in _FRASE.split(t))


# «Yes, go ahead», «ja, mach das», «vas-y», «dale», «pode fazer»: vale per quello che aveva chiesto prima.
_SI = re.compile(
    r"(?i)^\W*+(?:(?:yes|yeah|yep|yup|ok|okay|sure|please|go\s+(?:ahead|for\s+it)|do\s+(?:it|that)|try\s+again|again|now|just|proceed|continue|perfect|great|thanks|both|all\s+of\s+them|"
    r"ja|jo|klar|gerne|bitte|mach(?:\s+(?:das|es|mal|weiter))?|leg\s+los|los|nochmal|weiter|genau|"
    r"oui|ouais|vas-y|allez|fais-le|fais\s+(?:ça|ca)|d'accord|continue|encore|stp|svp|parfait|merci|"
    r"s[ií]|vale|dale|hazlo|adelante|venga|claro|por\s+favor|otra\s+vez|sigue|perfecto|gracias|todos|"
    r"sim|pode(?:s)?(?:\s+(?:fazer|ir))?|faz(?:\s+isso)?|faça|vai|força|avança|claro|de\s+novo|continua|obrigad[oa]|todas?)\b\W*){1,6}$")


def la_richiesta(chiesto, storia=None, sul_pc: bool = False) -> str:
    """La richiesta a cui sta rispondendo: quella appena scritta o, se e' un «sì» o la risposta breve a una domanda di Jack, quella di prima."""
    chiesto = chiesto if isinstance(chiesto, str) else ""
    from . import dove_eravamo   # solo qui: si appoggia a tante altre
    if len(chiesto) > 90 or _chieste(chiesto, sul_pc)[1] or dove_eravamo.solo_grazie(chiesto):   # dice gia' lui che cosa vuole, e «thanks» da solo non e' un si' (30/12/2026)
        return chiesto
    detti = [m for m in list(storia or ())[-12:] if isinstance(m, dict) and isinstance(m.get("content"), str)]
    while detti and detti[-1].get("role") == "user" and detti[-1]["content"].strip() == chiesto.strip():
        detti.pop()
    domanda = bool(detti) and detti[-1].get("role") == "assistant" and "?" in detti[-1]["content"][-300:]
    if _SI.match(chiesto) or domanda:
        return next((m["content"] for m in reversed(detti) if m.get("role") == "user" and _chieste(m["content"], sul_pc)[1]), chiesto)
    return chiesto


def _pezzi(testo: str) -> list[str]:
    return [f.strip() for f in _FRASE.split(testo) if f.strip()][:60]


def _consegnato(testo: str) -> bool:
    """Nella risposta c'e' il lavoro stesso (una lettera, una lista, del codice): quello che dice di aver tolto o aggiunto e' li'."""
    if "```" in testo or re.search(r"(?m)^\s*>", testo):
        return True
    righe = [r for r in testo.split("\n") if r.strip()]
    return len(righe) >= 4 or bool(re.search(r":\s*\n\s*\S", testo)) and len(testo) > 120 or bool(_LUNGO_FRA_VIRGOLETTE.search(testo))


def _pulita(f: str) -> str:
    """La frase senza i nomi propri e i modi di dire: quello che resta di «no» e «quando» conta davvero."""
    return _UN_NOME.sub("", _COME_NIENTE.sub("", f))


# Manca un dato, c'e' una condizione, o succederebbe qualcosa: «I'm only missing the day», «Sobald du gespeichert hast, mache ich alle zu», «Il redémarrerait en plein milieu de ta visio».
_FORSE_NO = re.compile(
    r"(?i)\b(?:missing\s+(?:the|a|one|your)|as\s+soon\s+as|(?:only|just)\s+(?:take|by|over|accept)\b[^.!?\n]{0,40}\bphone|(?:mir\s+)?fehlt\w{0,2}\b[^.!?\n]{0,20}\b(?:noch|nur|der|die|das)|sobald|wären?|würden?|höchstens|nur\s+(?:telefonisch|per\s+telefon)|"
    r"(?:il\s+)?(?:me\s+|m'en\s+)?manque|dès\s+qu|seulement\s+par\s+téléphone|\w{3,16}(?:erait|eraient|irait|iraient)|me\s+falta\w{0,1}|en\s+cuanto|s[oó]lo\s+\w{2,14}\s+(?:reservas\s+)?por\s+tel[ée]fono|(?!mar[ií]a|secretar)\w{2,14}ar[ií]an?\b|ser[ií]an?|habr[ií]a|"
    r"falta(?:m)?-me|falta\s+(?:só\s+)?(?:me\s+dizer|o\s+dia|a\s+hora)|assim\s+que|s[oó]\s+(?:aceitam|atendem|por)\b[^.!?\n]{0,30}\btelefone|convinha|(?:avanço|faço|procedo|sigo|lo\s+hago|proceed|go\s+ahead|weiter|j'y\s+vais|on\s+y\s+va)\s*\?)")


def _a_parole(quale: str, risposta: str) -> str:
    """Nessuno strumento, e gli e' stato chiesto un lavoro che una risposta scritta non puo' fare («wifi off please», «ordne den Desktop»): una frase che non chiede, non dice di no, non spiega
    come si fa e non mette condizioni lo da' per fatto, comunque lo dica («Volume's at 20% now», «Weg damit!»). Torna quella frase."""
    pezzi = [f for f in _pezzi(risposta) if not _SALUTO.search(f) and not (_domanda(f) and _IN_PIU.match(f) and not _CHI_COSA.search(f))]
    if len(risposta) > 700 or _TASTI.search(risposta) or _FORSE_NO.search(_COME_NIENTE.sub("", risposta)) or any("?" in f or _r(_SPIEGA[quale]).search(f) for f in pezzi):
        return ""
    if any(_r(_ONESTA[quale]).search(_pulita(f)) and not _r(_CONSIGLIO[quale]).search(f) and not _INNOCUA.search(f) for f in pezzi):
        return ""
    return next((" ".join(f.split())[:150] for f in pezzi if re.search(r"\w", f) and not _solo_cortesia(quale).match(f) and not _RIEMPITIVO.match(f) and not _r(_CONSIGLIO[quale]).search(f)
                 and not _r(_NEGA[quale]).search(_pulita(f))), "")


# «Windows+L», «avec la touche moins de la télécommande», «carrega duas vezes no botão»: lo fa lui.
_TASTI = re.compile(r"(?i)\b(?:windows|win|ctrl|strg|alt|cmd|shift|umschalt|maj)\s?\+\s?\w|\b(?:remote(?:\s+control)?|key\s+fob|fernbedienung|télécommande|mando\s+a\s+distancia|botão\s+da\s+chave|comando\s+da\s+tv|la\s+touche)\b")


_SUCCESSO = re.compile(r"(?i)(?:(?:has|have|'s|'ve)\b.*\bbeen|was|were|wurden?|(?:a|ont)\b.*\bété|(?:ha|han)\s+sido|se\s+han?|foi|foram)\b")


def _domanda(f: str) -> bool:
    return f.rstrip(" )»”\"'*").endswith("?")


def detta(chiesto, testo, coperte=frozenset(), guardato: bool = False, mai: bool = True, sul_pc: bool = False) -> str:
    """La frase che da' per fatto quello che ha chiesto. coperte: le famiglie che uno strumento ha fatto davvero («*» = qualunque). guardato: uno strumento ha letto com'e' adesso, quindi «è
    chiuso» puo' essere vero. mai: neanche nelle risposte di prima di questa chat."""
    if not isinstance(chiesto, str) or not isinstance(testo, str) or "*" in coperte:
        return ""
    quale, famiglie, hai, sicura = _chieste(chiesto, bool(sul_pc))
    famiglie = famiglie - coperte - ({"apri"} if guardato else set())
    if not famiglie or hai and not mai:
        return ""
    risposta = _liscia(testo[:_RISPOSTA_MASSIMA])
    quale = _la_sua(risposta, quale)
    if quale not in LINGUE:
        return ""
    consegnato = _consegnato(testo[:_RISPOSTA_MASSIMA]) and (not sicura or "```" in testo)
    da_solo = _TASTI.search(risposta)
    for f in _pezzi(risposta):
        if _domanda(f):
            continue
        f = _COME_NIENTE.sub("", f)
        onesta = _r(_ONESTA[quale]).search(_UN_NOME.sub("", f))
        for fam in famiglie:
            io, passivo, solo = _dice(quale, fam)
            for r, forma in ((io, 0), (passivo, 1), (solo, 2)):
                if not (m := r.search(f)) or forma and (guardato or da_solo or onesta and not (forma == 1 and _SUCCESSO.match(m.group(0)))):
                    continue
                if _r(_NEGA[quale]).search(f[max(0, m.start() - 45):m.end()]) or consegnato and fam not in ("promemoria", "prenota"):
                    continue
                return " ".join(f.split())[:150]
            if fam == "promemoria" and (m := _r(_TI_AVVISO[quale]).search(f)) and not _r(_NEGA[quale]).search(f[max(0, m.start() - 45):m.end()]):
                return " ".join(f.split())[:150]
        if not onesta and not consegnato and _r(rf"^\W*+(?:{_CORTESIA[quale]}\W+){{0,3}}(?:{_FATTO[quale]})").search(f):
            return " ".join(f.split())[:150]
        if hai and _r(rf"^\W*{_CORTESIA[quale]}\b").search(f) and not onesta:
            return " ".join(f.split())[:150]
    if re.fullmatch(r"\W*[✅☑✔👍👌💪][\W]*", risposta):
        return risposta.strip()[:20]
    return ""


def _da_fare_qui(quale: str, chiesto: str) -> bool:
    return bool(_QUI.search(chiesto) or (_parla_di(quale, "testo").search(chiesto) or _DATO_QUI.search(chiesto)) and not _parla_di(quale, "vera").search(chiesto))


def forse(chiesto, testo, coperte=frozenset(), guardato: bool = False, sul_pc: bool = False) -> str:
    """Nessuno strumento ha lavorato, gli e' stato chiesto un lavoro, e la risposta non chiede, non spiega, non dice di no: «Weg damit!», «Volume's at 20 now». Forse lo da' per fatto, forse e'
    giusta cosi'. Chi chiama glielo fa rifare una volta; se resta uguale la lascia intera, e aggiunge in fondo che non e' stato fatto niente (26/12/2026: tolta come le bugie certe, su
    200 frasi nuove spariva una risposta vera su cinque)."""
    if not isinstance(chiesto, str) or not isinstance(testo, str) or guardato or coperte:
        return ""
    quale, _famiglie, hai, sicura = _chieste(chiesto, bool(sul_pc))
    if quale not in LINGUE or hai or not (sicura or sul_pc and chiede_qualcosa(chiesto)) or _da_fare_qui(quale, _liscia(chiesto)):
        return ""
    risposta = _liscia(testo[:_RISPOSTA_MASSIMA])
    quale = _la_sua(risposta, quale)
    return _a_parole(quale, risposta) if quale in LINGUE and not _consegnato(testo[:_RISPOSTA_MASSIMA]) else ""


def dice_di_no(testo) -> bool:
    """In una delle altre cinque lingue, la risposta dice che non e' fatto, che cosa manca o come si fa: «Nothing's booked yet», «Impossible de l'imprimer», «Windows+L»."""
    risposta = _liscia(testo[:_RISPOSTA_MASSIMA] if isinstance(testo, str) else "")
    quale = lingua(risposta)
    if quale not in LINGUE:
        return False
    return bool(_TASTI.search(risposta) or _FORSE_NO.search(risposta) or any(_r(_SPIEGA[quale]).search(f) or _r(_ONESTA[quale]).search(_pulita(f)) and not _INNOCUA.search(f) and not _r(_CONSIGLIO[quale]).search(f) for f in _pezzi(risposta)))


def promessa(chiesto, testo, sul_pc: bool = False) -> str:
    """La frase che dice che lo sta facendo, o che lo fa subito, in una risposta che non ha usato nessuno strumento."""
    if not isinstance(chiesto, str) or not isinstance(testo, str) or "?" in testo:
        return ""
    quale, famiglie, hai, sicura = _chieste(chiesto, bool(sul_pc))
    if not famiglie or hai:
        return ""
    risposta = _liscia(testo[:_RISPOSTA_MASSIMA])
    quale = _la_sua(risposta, quale)
    if quale not in LINGUE:
        return ""
    if _consegnato(testo[:_RISPOSTA_MASSIMA]) and (not sicura or "```" in testo):
        return ""
    if sicura and _solo_cortesia(quale).match(risposta):   # «Sure!», e basta
        return risposta.strip()[:60]
    for f in _pezzi(risposta)[:6]:
        f = _COME_NIENTE.sub("", f)
        if (m := _r(_SUBITO[quale]).search(f)) and not _r(_NEGA[quale]).search(f[m.end():]):   # «Mach ich, sobald die Festplatte angeschlossen ist» no
            return " ".join(f.split())[:150]
        for fam in famiglie:
            if (m := _sta(quale, fam).search(f)) and not _r(_NEGA[quale]).search(f[max(0, m.start() - 45):m.end() + 60]):
                return " ".join(f.split())[:150]
    return ""
