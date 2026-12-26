"""«Baisse le son», «Papierkorb leeren», «move the photos into the folder»: le stesse parole in italiano, per scegliere gli strumenti (26/12/2026).

Quali strumenti servono a una richiesta lo decidono parole italiane: «cartella», «volume», «stampa» (richieste_leggere, lavoro_pc, dieta). Con le AI piccole, che ricevono solo quelli scelti,
una richiesta scritta in un'altra lingua ne trovava uno per il computer 3-6 volte su 30, in italiano 21 su 29. Qui le parole che contano diventano italiane, al loro posto nella frase, e le
stesse regole valgono per inglese, tedesco, francese, spagnolo e portoghese. Non e' una traduzione: non si mostra a nessuno e non arriva all'AI.
Solo regole. La lingua la riconosce fatto_lingue.lingua; ogni lingua ha le sue parole («ton» in tedesco e' il volume, in francese «tuo»)."""
from __future__ import annotations

import functools
import re

from . import fatto_lingue

_MASSIMO = 6000
_F = r"[^.!?\n]"
# In italiano; inglese; tedesco; francese; spagnolo; portoghese. Vince la prima riga che trova qualcosa in quel punto.
_GLOSSARIO = (
    # ---- quello che si vede
    ("schermata", r"screen\s?(?:shots?|grabs?|captures?)", r"bildschirmfotos?|screenshots?", r"captures?\s+d.?écran|captures?", r"capturas?(?:\s+de\s+pantalla)?|pantallazos?", r"capturas?\s+d[eo]\s+(?:tela|ecrã)|prints?(?:\s+d[ae]\s+tela)?"),
    ("sfondo", r"wallpapers?|(?:desktop|screen)\s+background", r"hintergrund\w{0,12}|hintegrund\w{0,12}", r"fonds?\s+d.?écran|arrière-plan", r"fondos?(?:\s+de\s+(?:pantalla|escritorio))?", r"pap(?:el|éis)\s+de\s+parede|fundo\s+d[eoa]\s+(?:tela|ecrã|ambiente)"),
    ("tema scuro", r"(?:dark|light|night)\s+(?:mode|theme)", r"dunkel\w{0,8}|hell\w{0,4}modus|nachtmodus|dark\s?mode", r"mode\s+(?:sombre|clair|nuit)", r"modo\s+(?:oscuro|claro|noche|nocturno)", r"modo\s+(?:escuro|claro|noturno|nocturno|noite)"),
    ("sospensione", r"sleep(?:\s+mode)?(?=\W*(?:after|in|when|$))|hibernat\w+|standby", r"ruhezustand|schlafmodus|standby|energiespar\w{0,8}", r"(?:en\s+)?veille", r"suspen\w+|hibern\w+|reposo", r"suspens\w+|suspend\w+|hibern\w+|(?:pra|para)\s+dormir"),
    ("schermo", r"screens?|displays?|monitors?", r"bildschirm\w{0,6}|monitor(?:e|en)?|display", r"écrans?|moniteurs?", r"pantallas?|monitor(?:es)?", r"telas?|ecrãs?|ecra|monitor(?:es)?"),
    ("finestra", r"(?-i:windows?)|tabs?", r"fenster[ns]?|tabs?|registerkarten?", r"fenêtres?|onglets?", r"ventanas?|pestañas?", r"janelas?|abas?|separadores"),
    ("desktop", r"desktop", r"desktop|schreibtisch|arbeitsfläche", r"bureau", r"escritorio", r"área\s+de\s+trabalho|ambiente\s+de\s+trabalho|desktop"),
    # ---- le cose
    ("cestino", r"(?:recycle\s+|recycling\s+)?bin|trash(?:\s?can)?(?!\s+(?:the|my|all|those|these|it|them|every))", r"papierkorb", r"corbeille", r"papelera", r"lixeira|reciclagem"),
    ("cartella", r"folders?|director(?:y|ies)", r"\w{0,24}ordner[ns]?|verzeichnis\w{0,4}", r"dossiers?|répertoires?", r"carpetas?|directorios?", r"pastas?"),
    ("foglio di calcolo", r"spread\s?sheets?|(?:work)?sheets?|workbooks?", r"\w{0,24}tabellen?(?:blatt|blätter)?|\w{0,16}preislisten?", r"tableurs?|feuilles?\s+de\s+calcul|tableaux?|classeurs?", r"hojas?(?:\s+de\s+(?:cálculo|calculo|\w{3,14}))?|planillas?",
     r"planilhas?|folhas?(?:\s+de\s+(?:cálculo|\w{3,14}))?"),
    ("colonna", r"columns?", r"spalten?", r"colonnes?", r"columnas?", r"colunas?(?!\s+de\s+som)"),
    ("riga", r"rows?|lines?", r"zeilen?", r"lignes?", r"filas?|líneas?|renglón", r"linhas?"),
    ("download", r"downloads(?:\s+folder)?|downlaods?", r"downloads?", r"téléchargements?", r"descargas", r"downloads|transferências"),
    ("file", r"files?", r"\w{0,24}dateien?", r"fichiers?", r"archivos?|ficheros?", r"arquivos?|ficheiros?"),
    ("foto", r"photos?|pictures?|pics?|images?|snaps?", r"\w{0,24}fotos?|\w{0,24}bilde?r?n?|aufnahmen?", r"photos?|images?", r"fotos?|fotografías?|im[aá]gen(?:es)?", r"fotos?|fotografias?|image[nm]s?"),
    ("contratto", r"contracts?|lease|agreements?", r"\w{0,16}vertr(?:ag|äge)\w{0,3}", r"contrats?|bail", r"contratos?|testamento", r"contratos?"),
    ("fattura", r"invoices?|receipts?|bills?", r"\w{0,16}rechnung(?:en)?|\w{0,12}belege?|quittung(?:en)?", r"factures?|reçus?|justificatifs?", r"facturas?|recibos?", r"faturas?|facturas?|recibos?|notas?\s+fisca(?:l|is)"),
    ("documento", r"documents?|docs?|paperwork|(?:my\s+)?cvs?|reports?|thesis|essay", r"dokumente?n?|unterlagen|lebensl(?:auf|äufe)|\w{0,16}arbeit(?=\s+(?:auf|in|als|vom|aus))|bachelorarbeit|masterarbeit", r"documents?|attestations?|cv|mémoire|rapport", r"documentos?|curr[ií]cul\w{1,3}|cv|informes?|tesis",
     r"documentos?|curr[ií]cul\w{1,3}|cv|relatórios?|teses?|formul[aá]rios?"),
    ("presentazione", r"presentations?|slide\s?shows?|slides|deck", r"präsentation(?:en)?|präsi|folien", r"diaporamas?|présentations?|diapos?", r"presentaci[oó]n(?:es)?|diapositivas?", r"apresentaç(?:ão|ões)|slides?"),
    ("stampante", r"printers?", r"\w{0,8}drucker[ns]?(?!patron)", r"imprimantes?", r"impresoras?", r"impressoras?"),
    ("computer", r"computers?|laptops?|pcs?|macbooks?|machine", r"rechner[ns]?|computer[ns]?|laptops?|pcs?|notebooks?", r"ordinateurs?|ordis?|pcs?|portable", r"ordenador(?:es)?|computador(?:a|as)?|compus?|pcs?|portátil(?:es)?", r"computador(?:es)?|pcs?|portátil|portáteis|notebooks?"),
    # ---- le impostazioni
    ("volume", r"volume|sound|audio|louder|quieter", r"lautstärke|ton|leiser|lauter|laut", r"volume|(?:le|du|au)\s+son|son(?=\s+(?:à|a|plus|moins|au))", r"volumen|sonido|audio", r"volume|som|áudio"),
    ("luminosità", r"brightness|brighter|darker|dim(?:mer|med)?", r"helligkeit|dunkler|heller", r"luminosité|plus\s+(?:sombre|clair|lumineux)", r"brillo|más\s+(?:oscur|clar)[oa]", r"brilho|mais\s+(?:escur|clar)[oa]"),
    ("muto", r"(?:un)?mute[ds]?|silent\s+mode", r"stumm\w{0,10}", r"muet(?:te)?|sourdine", r"silenci\w+|mudo", r"silenci\w+|mudo|sem\s+som"),
    ("batteria", r"battery", r"akku\w{0,8}|batterie", r"batterie", r"batería", r"bateria"),
    ("wi-fi", r"wi-?fi|wireless", r"w-?lan|wi-?fi", r"wi-?fi", r"wi-?fi", r"wi-?fi"),
    ("bluetooth", r"bluetooth|head(?:phones?|set)|ear(?:phones?|buds?)|speakers?", r"bluetooth|kopfhörer\w?|lautsprecher|headset", r"bluetooth|casque|écouteurs|enceintes?", r"bluetooth|auriculares|cascos|altavo(?:z|ces)", r"bluetooth|auscultadores|fones?|colunas?\s+de\s+som"),
    ("collega", r"(?:dis)?connect(?:ing)?|pair(?:ing)?", r"verbinde?n?|trenne?n?|koppel\w{0,2}", r"(?:dé)?connect(?:e|er|ez)", r"(?:des)?con[eé]ct(?:a|ar|e)\w{0,3}|empar[eé]j\w+", r"(?:des)?conect(?:a|ar|e)|emparelh\w+"),
    ("riavvia", r"restart(?:ing)?|reboot(?:ing)?", rf"neu\s?start\w{{0,4}}|starte?(?={_F}{{0,40}}\bneu\b)", r"redémarr\w+", r"reinici\w+", r"reinici\w+"),
    ("spegni", r"shut\s+(?:\w+\s+){0,3}?down|power\s+(?:\w+\s+){0,3}?off|turn\s+(?:\w+\s+){0,4}?off|switch\s+(?:\w+\s+){0,4}?off", rf"fahre?(?={_F}{{0,60}}\b(?:herunter|runter)\b)|(?:herunter|runter)fahren|ausschalten|schalte?(?={_F}{{0,60}}\baus\b)|ausmachen",
     r"étein\w+|coupe[rz]?", r"ap[aá]g(?:a|ar|ue|ues)(?:me|lo|la|los|las)?", r"deslig(?:a|ar|ue)(?:-[oa]s?)?"),
    ("blocca", r"lock(?:ing)?", r"sperre?n?", r"verrouill\w+|bloqu\w+", r"bloque\w+", r"bloquei\w+|bloque\w+"),
    # ---- quello che si fa
    ("rinomina", r"renam(?:e|ing)|relabel\w*", rf"\w{{0,4}}benenn\w{{0,4}}|umzubenennen|nenne?(?={_F}{{0,60}}\bum\b)", r"renomm\w+", rf"renombr\w+|c[aá]mbi\w+(?={_F}{{0,20}}\bnombre\b)|se\s+llame", rf"renome\w+|mud\w+(?={_F}{{0,20}}\bnome\b)"),
    ("copia", r"cop(?:y|ies|ying)|duplicat\w+|back(?:ing)?\s*(?:\w+\s+)?up|back-?ups?", r"kopier\w{0,4}|\w{0,12}kopien?|sichern?|sichere|\w{0,12}sicherung\w{0,8}|dupliz\w+|backups?", r"copi(?:e|er|es|ez)|dupliqu\w+|sauvegard\w+", r"c[oó]pi\w+|duplic\w+|backups?", r"c[oó]pi\w+|duplic\w+|backups?"),
    ("svuota", r"empty(?:ing)?", r"leere?n?|leert", r"vid(?:e|er|ez)", r"vac[ií]\w{1,4}", r"esvazi\w+(?:-me)?"),
    ("disinstalla", r"uninstall\w*", r"deinstall\w+", r"désinstall\w+", r"desinstal\w+", r"desinstal\w+"),
    ("installa", r"install(?:ing|ation)?|set\s+up", r"installier\w{0,3}", r"install\w+", r"inst[aá]l\w+", r"instal\w+"),
    ("scarica", r"download(?:ing)?", rf"lade?n?(?={_F}{{0,80}}\b(?:herunter|runter)\b)|(?:herunter|runter)laden", r"télécharg(?:e|er|ez)\w{0,3}", r"desc[aá]rg(?:a|ar|ue|ues)\w{0,3}|b[aá]ja(?:me|telo)", rf"baix(?:a|ar|e)(?!{_F}{{0,30}}\b(?:volume|brilho|som|música|tv)\b)|descarreg\w+"),
    ("sposta", r"mov(?:e|ing)|transfer(?:ring)?|drag(?:ging)?", rf"verschieb\w{{0,3}}|verschoben|schiebe?n?|beweg\w{{0,3}}|(?:pack|leg|tu|steck)e?(?={_F}{{0,80}}\b(?:in|auf)\b)", rf"déplac\w+|transf[ée]r\w+|gliss\w+|met(?:s|tre|tez)(?={_F}{{0,60}}\bdans\b)",
     rf"mu[eé]v\w+|mover\w{{0,3}}|p[aá]sa\w{{0,3}}(?={_F}{{0,60}}\ba\b)|tr[aá]slad\w+", rf"mov(?:e|a|er)(?:-[oa]s?)?|pass(?:a|ar|e)(?={_F}{{0,80}}\b(?:para|pra|pro)\b)"),
    ("elimina", r"delet\w+|delte|remov(?:e|ing)|eras(?:e|ing)|get\s+rid\s+of|ditch|wipe|trash|clear\s+(?:\w+\s+)?out|throw\s+(?:\w+\s+)?away", r"lösch\w{0,3}|entfern\w{0,3}|schmei(?:ß|ss)\w{0,2}|wirf|wegwerfen", r"supprim\w+|effac\w+|enl[eè]v\w+|retir\w+|vir(?:e|er|ez)\w{0,4}|jet(?:te|er|ez)",
     r"b[oó]rr[ae]\w{0,4}|elim[ií]n\w+|qu[ií]t[ae]\w{0,4}", r"apag(?:a|ar|ue)(?:-[oa]s?)?|exclu[aíi]\w{0,2}|elimin\w+|delet\w+|remov[ae]r?|tir(?:a|ar|e)(?:-[oa]s?)?"),
    ("ordina", r"sort(?:ing)?|organi[sz]\w+|tid(?:y|ying)|arrang\w+", r"sortier\w{0,3}|ordnen?|\w{0,3}räume?n?|sortiert", r"tri(?:e|er|ez)|classe[rz]|classe(?=\s+(?:les|mes|ces|tou\w+|le|par|moi)\b)|rang(?:e|er|ez)|organis\w+", r"orden(?:a|ar|es)\w{0,3}|clasific\w+|organ[ií]z\w+", r"orden(?:a|ar|e)|organiz\w+|arrum\w+|classific\w+"),
    ("aggiungi", r"add(?:ing)?|insert(?:ing)?|append", rf"hinzufüg\w{{0,3}}|einfüg\w{{0,3}}|füge?n?|ergänz\w{{0,3}}|eintrag\w{{0,3}}|trage?(?={_F}{{0,80}}\bein\b)", r"ajout\w+|ins[ée]r\w+", r"a[ñn][aá]d\w+|agr[eé]g\w+|anot\w+|apunt[ae]\w{0,3}", r"adicion\w+|acrescent\w+|inclu[ai]\w{0,2}|anot\w+"),
    ("salva", r"sav(?:e|ing)", r"\w{0,2}speicher\w{0,2}|speichre", r"enregistr\w+", r"gu[aá]rd[ae]\w{0,4}", r"salv[ae]\w{0,3}|guard[ae]\w{0,3}"),
    ("compila", r"fill(?:ing)?(?=\s+(?:\w+\s+){0,4}?(?:in|out|up|form)\b)|fill", rf"ausfüll\w{{0,2}}|fülle?(?={_F}{{0,80}}\baus\b)", r"rempli\w{0,5}|complét\w+", r"rellen\w+|ll[eé]n[ae]\w{0,3}", r"preench\w+"),
    ("modulo", r"forms?", r"\w{0,16}formulare?s?|antrag", r"formulaires?", r"formularios?", r"formulários?|formularios?"),
    ("iscrivi", r"sign\s+(?:\w+\s+)?up(?=\s+(?:for|to))|enrol\w*", rf"anmeld\w{{0,2}}|melde?(?={_F}{{0,60}}\ban\b)", r"inscri(?:s|re|vez)(?=\s|-)", r"inscr[ií]b\w+|ap[uú]nta(?:me|nos|lo|la)", r"inscrev\w+|matricul\w+"),
    ("volo", r"flights?|plane\s+tickets?", r"flug\w{0,6}|flüge", r"vols?", r"vuelos?", r"voos?"),
    ("treno", r"trains?", r"züge|\w{0,6}zug|bahn\w{0,8}", r"trains?", r"tren(?:es)?", r"comboios?|trem|trens"),
    ("confronta", r"compar(?:e|ing)", r"vergleich\w{0,2}", r"compar\w+", r"compar\w+", r"compar\w+"),
    ("sito", r"(?:web\s?)?sites?|web\s?pages?", r"web\s?seiten?|websites?|homepage|internetseiten?", r"sites?(?:\s+web)?", r"sitios?(?:\s+web)?|páginas?\s+web|webs?", r"sites?|sítios?"),
    ("annulla", r"undo(?:ing)?|revert\w*", r"rückgängig|wiederherstell\w{0,2}|zurücksetz\w{0,2}", r"rétabli\w+|restaur\w+", r"desha(?:z|cer|cé)\w{0,3}|restaur\w+", r"desfaz\w*|restaur\w+"),
    ("clicca", r"click(?:ing)?|tap(?:ping)?", r"klick\w{0,2}|anklicken", r"cliqu\w+", r"(?:haz\s+)?clic|pulsa\w{0,2}", r"clic\w+|carreg(?:a|ar|ue)\s+(?:em|no|na)"),
    ("premi", r"press(?:ing)?", r"drücke?n?", r"appu(?:i|y)\w+", r"presion\w+", r"pression\w+"),
    ("disegna", r"draw(?:ing)?|paint(?:ing)?|sketch", r"zeichne?n?|malen", r"dessin\w+|peins|peindre", r"dibuj\w+|pint(?:a|ar|e)\w{0,3}", r"desenh\w+"),
    ("cerca", r"search(?:ing)?|find(?:ing)?|look\s+(?:for|up)", r"suche?n?|finden?|finde", r"cherch\w+|trouv\w+|recherch\w+", r"b[uú]sc\w+|enc[uo]\w*ntr\w+", r"procur\w+|busc\w+|encontr\w+"),
    ("unisci", r"merg(?:e|ing)|combin(?:e|ing)|join(?:ing)?", r"zusammen\w{4,10}|vereinig\w{0,2}|verbinde?n?(?=\W+(?:die|alle|diese)\b)", r"fusionn\w+|regroup\w+|assembl\w+", r"junt(?:a|ar|es)\w{0,3}|un(?:e|ir)\w{0,3}|fusion\w+|comb[ií]n\w+", r"junt(?:a|ar|e)|un(?:e|ir)|mescl\w+"),
    ("dividi", r"split(?:ting)?", r"aufteil\w{0,2}|trenn\w{0,2}(?=\W+(?:die|das|den)\b)", r"découp\w+|sépar\w+|divis\w+", r"divid\w+|separ[ae]\w{0,3}", r"divid\w+|separ[ae]r?"),
    ("converti", r"convert(?:ing)?|turn(?:ing)?(?=\s+(?:\w+\W+){1,8}?into\b)", rf"umwandel\w{{0,2}}|umgewandelt|konvertier\w{{0,2}}|wandle?(?={_F}{{0,80}}\bum\b)", r"convert\w+|transform\w+", r"convi[eé]rt\w+|convertir\w{0,3}|p[aá]sa\w{0,3}(?=\s+a\s+(?:pdf|word|mp[34]|jpg|png)\b)", r"convert\w+|transform\w+"),
    ("comprimi", r"zip(?:ping)?(?=\s+(?:up|the|my|all|these|those|it)\b)|compress(?:ing)?|shrink", r"komprimier\w{0,2}|verklein\w{2,4}|zippe?n?", r"compress\w+|zipp\w+|rédui\w+", r"comprim\w+", r"comprim\w+|compact[ae]r?"),
    ("ruota", r"rotat(?:e|ing)|straighten", r"dreh\w{0,2}|rotier\w{0,2}", r"pivot\w+|tourn(?:e|er|ez)", r"g[ií]r[ae]\w{0,3}|rot[ae]\w{0,3}|endere[zc]\w+", r"g[ií]r[ae]r?|rod[ae]r?|rotacion\w+|endireit\w+"),
    ("scansiona", r"scan(?:ning)?", r"\w{0,3}scann\w{0,4}", r"scann\w+|numéris\w+", r"escan\w+|digitali[zc]\w+", r"digitaliz\w+|escan\w+|scan"),
    ("aggiorna", r"updat(?:e|es|ing)|upgrad(?:e|ing)", r"aktualisier\w{0,3}|updates?|updaten", r"mets?\s+à\s+jour|mettre\s+à\s+jour|mises?\s+à\s+jour|actualis\w+", r"actual[ií]z\w+", r"atualiz\w+|actualiz\w+"),
    ("evidenzia", r"highlight(?:ing)?|colou?r(?=\s+(?:the|all|every|my|in)\b)", r"markier\w{0,2}|hervorheb\w{0,2}|färb\w{0,2}", r"surlign\w+|color(?:ie|ier|iez|e|er)", r"res[aá]lt[ae]\w{0,3}|subray\w+|colore\w{1,3}", r"realç\w+|destac\w+|sublinh\w+|pint[ae]r?"),
    ("recupera", r"recover(?:ing)?|restor(?:e|ing)|get\s+back|bring\s+back", r"wiederherstell\w{0,2}|zurückhol\w{0,2}", r"récupér\w+|restaur\w+", r"rec[uú]per\w+|restaur\w+", r"recuper\w+|restaur\w+"),
    ("tastiera", r"keyboard", r"tastatur", r"clavier", r"teclado", r"teclado"),
    ("notifiche", r"notifications?|pop-?ups?", r"benachrichtigung(?:en)?|hinweise", r"notifications?", r"notificaci[oó]n(?:es)?|avisos?", r"notificaç(?:ão|ões)|avisos?"),
    ("cronologia", r"(?:browsing|browser|search)\s+history|history(?=\s+(?:in|of|from)\b)", r"(?:browser)?verlauf|suchverlauf|chronik", r"historique", r"historial", r"histórico"),
    ("preferiti", r"bookmarks?|favou?rites", r"lesezeichen|favoriten", r"favoris|marque-pages?", r"marcadores|favoritos", r"favoritos|marcadores"),
    # ---- gli altri strumenti
    ("sveglia", r"alarms?(?:\s+clock)?|wake(?=\s+(?:me|us)\b)", r"wecker|wecke?n?", r"réveil\w*|alarmes?", r"alarmas?|desp[ie]+rt\w+", r"alarmes?|despertador\w*|acord[ae]\w{0,3}"),
    ("ricordami", r"remind(?:ers?)?(?=\W+(?:me|us|to|for|at|that|every|$))|reminders?", r"erinner\w{0,4}|erinnre", r"rappel(?:le|ler|lez|s)?(?:-(?:moi|nous))?", r"recu[eé]rd[ae]\w{0,3}|recordatorios?|recordarme", r"lembr[ae]\w{0,3}(?:-me)?|lembretes?"),
    ("calendario", r"calendars?|diary|agenda|appointments?|meetings?", r"kalender\w{0,3}|\w{0,12}termine?|agenda", r"calendriers?|agenda|rendez-vous|rdv", r"calendario|agenda|citas?|reuni[oó]n(?:es)?", r"calendário|agenda|consultas?|reuni(?:ão|ões)|compromissos?"),
    ("manda a", rf"send(?:ing)?(?={_F}{{0,80}}\bto\b)|send(?=\s+(?:him|her|them|my|mum|mom|dad)\b)|text(?=\s+(?:him|her|them|my|mum|mom|dad)\b)", rf"schick\w{{0,2}}(?={_F}{{0,80}}\b(?:an|ihm|ihr|ihnen|meine[rm]?)\b)", rf"envoi\w{{0,2}}(?={_F}{{0,80}}(?:\bà|\bau)\b)|envoyer|envoyez",
     rf"(?:m[aá]nd|env[ií])\w+(?={_F}{{0,80}}\bal?\b)", rf"(?:mand|envi)\w+(?={_F}{{0,80}}\b(?:a|ao|à|para|pra|pro)\b)"),
    ("messaggio", r"messages?|dms?", r"\w{0,10}nachricht(?:en)?", r"messages?|sms|textos?", r"mensajes?|wasaps?", r"mensage(?:m|ns)|zaps?"),
    ("musica", r"music|songs?|playlists?|albums?|jazz|tunes?|tracks?", r"musik|lied(?:er)?|songs?|jazz|playlists?", r"musiques?|chansons?|jazz|playlists?", r"m[uú]sicas?|canci[oó]n(?:es)?|jazz|playlists?", r"m[uú]sicas?|canç(?:ão|ões)|jazz|playlists?"),
)
_COLONNA = {"en": 1, "de": 2, "fr": 3, "es": 4, "pt": 5}
# I verbi delle famiglie di fatto_lingue, che hanno gia' tutte le forme («mach … zu», «ciérrame», «kannste … drucken»).
_FAMIGLIE = (("chiudi", "chiudi"), ("apri", "apri"), ("stampa", "stampa"), ("promemoria", "ricordami"), ("prenota", "prenota"))


@functools.lru_cache(maxsize=None)
def _cerca(quale: str) -> re.Pattern:
    pezzi = [f"(?P<g{i}>{r[_COLONNA[quale]]})" for i, r in enumerate(_GLOSSARIO)]
    pezzi += [f"(?P<f{i}>{'|'.join(x for x in fatto_lingue._VERBI[quale][fam][:2] if x)})" for i, (fam, _) in enumerate(_FAMIGLIE)]
    return re.compile(r"(?i)\b(?:" + "|".join(pezzi) + r")(?!\w)")


def _in_italiano(m: re.Match) -> str:
    k = m.lastgroup
    return _GLOSSARIO[int(k[1:])][0] if k[0] == "g" else _FAMIGLIE[int(k[1:])][1]


def traduci(testo) -> str:
    """Il testo con in italiano le parole che scelgono gli strumenti. "" se e' gia' italiano, se la lingua non si capisce o se non c'e' niente da cambiare."""
    if not isinstance(testo, str) or not testo.strip():
        return ""
    t = testo[:_MASSIMO].replace("’", "'")
    quale = fatto_lingue.lingua(t)
    if quale not in _COLONNA:
        return ""
    nuovo = _cerca(quale).sub(_in_italiano, t)
    return nuovo if nuovo != t else ""


def anche(testo) -> str:
    """Il testo, e sotto le stesse parole in italiano: per le regole che cercano parole italiane."""
    return f"{testo}\n{nuovo}" if (nuovo := traduci(testo)) else testo
