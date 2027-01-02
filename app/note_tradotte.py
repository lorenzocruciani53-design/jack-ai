"""Le note che l'app aggiunge in fondo a una risposta («Attenzione: ho solo guardato…»), nella lingua della risposta.

Chi scriveva in inglese riceveva la risposta in inglese e la nota in italiano (26/12/2026). Sei lingue: italiano, inglese, tedesco, francese, spagnolo e portoghese; per le altre l'inglese, che si capisce piu' dell'italiano.
Una nota nuova va aggiunta qui: tests/test_note_tradotte.py legge i moduli e lo ricorda."""
from __future__ import annotations

import re

from . import fatto_lingue, quale_fatto, voce

LINGUE = ("en", "de", "fr", "es", "pt")
# {} = il valore, nello stesso ordine in tutte le lingue. Le virgolette le mette la lingua: «…» “…” „…“.
FRASI = (
    ("Per la prova ho usato i tuoi dati, poi li ho rimessi com'erano: {}.",
     "I used your data for the test, then put it back as it was: {}.", "Für den Test habe ich deine Daten benutzt und danach wieder in den alten Zustand gebracht: {}.",
     "Pour l'essai j'ai utilisé tes données, puis je les ai remises comme avant : {}.", "Para la prueba usé tus datos y luego los dejé como estaban: {}.",
     "Para o teste usei os teus dados e depois repu-los como estavam: {}."),
    ("Attenzione: la prova ha cambiato anche i tuoi dati, e non sono riuscito a rimetterli com'erano: {}.",
     "Careful: the test also changed your data, and I couldn't put it back as it was: {}.", "Achtung: Der Test hat auch deine Daten geändert, und ich konnte sie nicht wiederherstellen: {}.",
     "Attention : l'essai a aussi modifié tes données, et je n'ai pas réussi à les remettre comme avant : {}.", "Atención: la prueba también cambió tus datos y no he podido dejarlos como estaban: {}.",
     "Atenção: o teste também mudou os teus dados e não consegui repô-los como estavam: {}."),
    ("Attenzione: provando il programma ho scritto anche in {}, e dopo l'ho cambiato ancora: controlla che i dati siano giusti.",
     "Careful: while testing the program I also wrote to {}, and then changed it again: please check that the data is right.",
     "Achtung: Beim Testen des Programms habe ich auch in {} geschrieben und es danach noch einmal geändert: Prüf bitte, ob die Daten stimmen.",
     "Attention : en essayant le programme j'ai aussi écrit dans {}, puis je l'ai encore modifié : vérifie que les données sont justes.",
     "Atención: al probar el programa también escribí en {}, y después lo volví a cambiar: comprueba que los datos sean correctos.",
     "Atenção: ao testar o programa também escrevi em {} e depois voltei a alterá-lo: confirma que os dados estão certos."),
    ("Il lavoro sul computer è andato avanti fin qui. Scrivimi «controlla» e guardo che non manchi niente.",
     "That's how far the work on your computer has got. Write «check» and I'll make sure nothing is missing.",
     "So weit ist die Arbeit am Computer gekommen. Schreib mir «prüfen», dann sehe ich nach, ob noch etwas fehlt.",
     "Le travail sur l'ordinateur en est là. Écris-moi « vérifie » et je regarde qu'il ne manque rien.",
     "El trabajo en el ordenador ha llegado hasta aquí. Escríbeme «comprueba» y miro que no falte nada.",
     "O trabalho no computador chegou até aqui. Escreve-me «verifica» e vejo se não falta nada."),
    ("Queste parole le ho scritte io: «{}». Controlla che sia giusto.",
     "I wrote these words myself: “{}”. Please check that it's right.", "Diese Worte habe ich selbst geschrieben: „{}“. Prüf bitte, ob es stimmt.",
     "Ces mots, c'est moi qui les ai écrits : « {} ». Vérifie que c'est juste.", "Estas palabras las he escrito yo: «{}». Comprueba que sea correcto.",
     "Estas palavras fui eu que escrevi: «{}». Confirma que está certo."),
    ("Nel foglio manca «{}» di {}: quella riga non è nel conto.",
     "In the sheet, “{}” is missing for {}: that row isn't included in the total.", "In der Tabelle fehlt „{}“ bei {}: Diese Zeile ist nicht mitgerechnet.",
     "Dans la feuille, « {} » manque pour {} : cette ligne n'est pas comptée.", "En la hoja falta «{}» de {}: esa fila no está en la cuenta.",
     "Na folha falta «{}» de {}: essa linha não está na conta."),
    ("Ogni cinema ha i suoi orari: in quale città vuoi andare?",
     "Each cinema has its own showtimes: which city do you want to go to?", "Jedes Kino hat seine eigenen Uhrzeiten: In welche Stadt möchtest du gehen?",
     "Chaque cinéma a ses horaires : dans quelle ville veux-tu aller ?", "Cada cine tiene sus horarios: ¿a qué ciudad quieres ir?",
     "Cada cinema tem os seus horários: a que cidade queres ir?"),
    ("Per i film al cinema, invece, dimmi in quale città.",
     "For films at the cinema, just tell me which city.", "Für Kinofilme sag mir einfach, in welcher Stadt.",
     "Pour les films au cinéma, dis-moi dans quelle ville.", "Para las películas en el cine, dime en qué ciudad.",
     "Para os filmes no cinema, diz-me em que cidade."),
    ("[Camere libere e prezzi per le tue date, su Booking]({})",
     "[Available rooms and prices for your dates, on Booking]({})", "[Freie Zimmer und Preise für deine Daten, auf Booking]({})",
     "[Chambres libres et prix pour tes dates, sur Booking]({})", "[Habitaciones libres y precios para tus fechas, en Booking]({})",
     "[Quartos livres e preços para as tuas datas, na Booking]({})"),
    ("[Camere libere e prezzi su Booking, con la città già messa]({})",
     "[Available rooms and prices on Booking, with the city already set]({})", "[Freie Zimmer und Preise auf Booking, Stadt schon eingetragen]({})",
     "[Chambres libres et prix sur Booking, avec la ville déjà indiquée]({})", "[Habitaciones libres y precios en Booking, con la ciudad ya puesta]({})",
     "[Quartos livres e preços na Booking, com a cidade já indicada]({})"),
    ("Gli altri che ho trovato:",
     "The others I found:", "Die anderen, die ich gefunden habe:",
     "Les autres que j'ai trouvés :", "Los otros que he encontrado:",
     "Os outros que encontrei:"),
    ("Attenzione: queste schede non le ho registrate: {}.",
     "Note: I didn't register these entries: {}.", "Achtung: Diese Einträge habe ich nicht gespeichert: {}.",
     "Attention : je n'ai pas enregistré ces fiches : {}.", "Atención: estas fichas no las he registrado: {}.",
     "Atenção: não registei estas fichas: {}."),
    ("Attenzione: sul computer non l'ho ancora cambiato, è rimasto com'era.",
     "Note: I haven't changed it on the computer yet, it's still as it was.", "Achtung: Auf dem Computer habe ich es noch nicht geändert, es ist wie vorher.",
     "Attention : je ne l'ai pas encore changé sur l'ordinateur, il est resté comme avant.", "Atención: en el ordenador todavía no lo he cambiado, sigue como estaba.",
     "Atenção: no computador ainda não o mudei, ficou como estava."),
    ("Attenzione: il modulo è ancora vuoto, quindi non è partito niente.",
     "Note: the form is still empty, so nothing was sent.", "Achtung: Das Formular ist noch leer, es wurde also nichts abgeschickt.",
     "Attention : le formulaire est encore vide, donc rien n'a été envoyé.", "Atención: el formulario sigue vacío, así que no se ha enviado nada.",
     "Atenção: o formulário ainda está vazio, por isso nada foi enviado."),
    ("Attenzione: «{}» non l'ho premuto, quindi il lavoro non è completo.",
     "Note: I didn't press “{}”, so the job isn't finished.", "Achtung: „{}“ habe ich nicht gedrückt, die Arbeit ist also nicht fertig.",
     "Attention : je n'ai pas appuyé sur « {} », le travail n'est donc pas terminé.", "Atención: no he pulsado «{}», así que el trabajo no está terminado.",
     "Atenção: não carreguei em «{}», por isso o trabalho não está completo."),
    ("Attenzione: «{}» non l'ho premuto, quindi quello che ho cambiato non è ancora salvato.",
     "Note: I didn't press “{}”, so what I changed isn't saved yet.", "Achtung: „{}“ habe ich nicht gedrückt, meine Änderungen sind also noch nicht gespeichert.",
     "Attention : je n'ai pas appuyé sur « {} », donc ce que j'ai changé n'est pas encore enregistré.", "Atención: no he pulsado «{}», así que lo que he cambiado todavía no está guardado.",
     "Atenção: não carreguei em «{}», por isso o que mudei ainda não está guardado."),
    ("Attenzione: il programma chiede ancora «{}», e non ho risposto. Per ora non è cambiato niente.",
     "Note: the program is still asking “{}”, and I haven't answered. Nothing has changed yet.", "Achtung: Das Programm fragt noch „{}“, und ich habe nicht geantwortet. Bisher hat sich nichts geändert.",
     "Attention : le programme demande encore « {} », et je n'ai pas répondu. Pour l'instant, rien n'a changé.", "Atención: el programa todavía pregunta «{}», y no he respondido. Por ahora no ha cambiado nada.",
     "Atenção: o programa ainda pergunta «{}», e eu não respondi. Por agora não mudou nada."),
    ("Attenzione: nel modulo che ho mandato le persone sono {}, ma da quello che mi hai scritto dovrebbero essere {}. Conviene farlo correggere.",
     "Note: the form I sent has {} as the number of people, but from what you wrote it should be {}. It's best to have it corrected.", "Achtung: Im Formular, das ich abgeschickt habe, steht als Personenzahl {}, nach deiner Nachricht müssten es aber {} sein. Lass das am besten korrigieren.",
     "Attention : dans le formulaire que j'ai envoyé, le nombre de personnes est {}, mais d'après ton message ça devrait être {}. Il vaut mieux le faire corriger.", "Atención: en el formulario que he enviado, el número de personas es {}, pero por lo que me has escrito debería ser {}. Conviene pedir que lo corrijan.",
     "Atenção: no formulário que enviei, o número de pessoas é {}, mas pelo que me escreveste devia ser {}. Convém pedir que o corrijam."),
    ("Attenzione: nel modulo che ho mandato, in «{}» c'è «{}», ma dovrebbe esserci «{}». Conviene farlo correggere.",
     "Note: in the form I sent, “{}” says “{}”, but it should say “{}”. It's best to have it corrected.", "Achtung: In dem Formular, das ich abgeschickt habe, steht bei „{}“ „{}“, es müsste aber „{}“ sein. Lass das am besten korrigieren.",
     "Attention : dans le formulaire que j'ai envoyé, « {} » contient « {} », mais ça devrait être « {} ». Il vaut mieux le faire corriger.", "Atención: en el formulario que he enviado, en «{}» pone «{}», pero debería poner «{}». Conviene pedir que lo corrijan.",
     "Atenção: no formulário que enviei, em «{}» está «{}», mas devia estar «{}». Convém pedir que o corrijam."),
    ("Dove c'è il trattino, la classe energetica nelle pagine che ho letto non c'era: non te la do a caso.",
     "Where there's a dash, the energy class wasn't on the pages I read, so I'd rather not guess it.", "Wo ein Strich steht, war die Energieeffizienzklasse auf den gelesenen Seiten nicht angegeben, deshalb rate ich sie nicht.",
     "Là où il y a un tiret, la classe énergétique n'était pas indiquée sur les pages que j'ai lues, je préfère donc ne pas l'inventer.", "Donde hay un guion, la clase energética no aparecía en las páginas que he leído, así que prefiero no inventarla.",
     "Onde está o traço, a classe energética não estava nas páginas que li, por isso prefiro não a inventar."),
    ("Nella pagina «{}» c'è scritto:",
     "The “{}” page says:", "Auf der Seite „{}“ steht:", "Sur la page « {} », il est écrit :", "En la página «{}» pone:", "Na página «{}» está escrito:"),
    ("Questo vale per {}.",   # in_che_citta.con_la_sede: di quale sede e' il prezzo (30/12/2026)
     "This applies to {}.", "Das gilt für {}.", "Cela vaut pour {}.", "Esto vale para {}.", "Isto vale para {}."),
    ("Questo vale per {}. Per le altre:",
     "This applies to {}. For the others:", "Das gilt für {}. Für die anderen:", "Cela vaut pour {}. Pour les autres :", "Esto vale para {}. Para las demás:", "Isto vale para {}. Para as outras:"),
    ("Per le altre:",
     "For the others:", "Für die anderen:", "Pour les autres :", "Para las demás:", "Para as outras:"),
    ("Questo vale per {}. Se te ne serve un'altra, dimmi quale:",
     "This applies to {}. If you need another one, tell me which:", "Das gilt für {}. Wenn du eine andere brauchst, sag mir welche:", "Cela vaut pour {}. S'il t'en faut une autre, dis-moi laquelle :", "Esto vale para {}. Si necesitas otra, dime cuál:",
     "Isto vale para {}. Se precisares de outra, diz-me qual:"),
    ("Ho guardato nella pagina «{}», ma quello che cerchi lì non c'è scritto.",   # pagina_del_dato._li_non_c_e (30/12/2026)
     "I looked at the “{}” page, but what you're looking for isn't written there.", "Ich habe auf der Seite „{}“ nachgesehen, aber was du suchst, steht dort nicht.", "J'ai regardé la page « {} », mais ce que tu cherches n'y est pas écrit.",
     "He mirado en la página «{}», pero lo que buscas no está escrito allí.", "Vi a página «{}», mas o que procuras não está lá escrito."),
    ("Ho aperto {}, ma mi sono dovuto fermare prima di trovare quello che cercavi. Chiedimelo di nuovo tra poco.",   # ricevute._fin_qui (30/12/2026)
     "I opened {}, but I had to stop before finding what you were looking for. Ask me again in a little while.", "Ich habe {} geöffnet, musste aber aufhören, bevor ich gefunden habe, was du suchst. Frag mich in Kürze noch einmal.",
     "J'ai ouvert {}, mais j'ai dû m'arrêter avant de trouver ce que tu cherchais. Redemande-le-moi dans un moment.", "He abierto {}, pero he tenido que parar antes de encontrar lo que buscabas. Pídemelo otra vez dentro de un rato.",
     "Abri {}, mas tive de parar antes de encontrar o que procuravas. Pede-me outra vez daqui a pouco."),
    ("Ho aperto {}, ma mi sono dovuto fermare lì: non ho ancora mandato né cambiato niente. Chiedimelo di nuovo tra poco.",
     "I opened {}, but I had to stop there: I haven't sent or changed anything yet. Ask me again in a little while.", "Ich habe {} geöffnet, musste dort aber aufhören: Ich habe noch nichts abgeschickt oder geändert. Frag mich in Kürze noch einmal.",
     "J'ai ouvert {}, mais j'ai dû m'arrêter là : je n'ai encore rien envoyé ni changé. Redemande-le-moi dans un moment.", "He abierto {}, pero he tenido que parar ahí: todavía no he enviado ni cambiado nada. Pídemelo otra vez dentro de un rato.",
     "Abri {}, mas tive de parar aí: ainda não enviei nem mudei nada. Pede-me outra vez daqui a pouco."),
    ("Il sito {} non mi lascia entrare, e quello che cercavi non l'ho trovato.",
     "The website {} won't let me in, and I didn't find what you were looking for.", "Die Website {} lässt mich nicht hinein, und was du suchst, habe ich nicht gefunden.", "Le site {} ne me laisse pas entrer, et je n'ai pas trouvé ce que tu cherchais.",
     "El sitio {} no me deja entrar, y no he encontrado lo que buscabas.", "O site {} não me deixa entrar, e não encontrei o que procuravas."),
    ("Mi sono dovuto fermare prima di finire: se non basta, chiedimelo di nuovo tra poco.",
     "I had to stop before finishing: if that isn't enough, ask me again in a little while.", "Ich musste aufhören, bevor ich fertig war: Wenn das nicht reicht, frag mich in Kürze noch einmal.", "J'ai dû m'arrêter avant d'avoir fini : si ça ne suffit pas, redemande-le-moi dans un moment.",
     "He tenido que parar antes de terminar: si no basta, pídemelo otra vez dentro de un rato.", "Tive de parar antes de acabar: se não chegar, pede-me outra vez daqui a pouco."),
    ("Cambia da una sede all'altra: quale ti interessa?",
     "It depends on the location: which one do you need?", "Das hängt vom Standort ab: Welcher interessiert dich?", "Cela dépend de l'établissement : lequel t'intéresse ?", "Cambia según la sede: ¿cuál te interesa?", "Muda de uma sede para outra: qual te interessa?"),
    ("Attenzione: questo l'ho letto nella pagina di «{}», e non in quella di «{}».",
     "Note: I read this on the page for “{}”, not on the one for “{}”.", "Achtung: Das habe ich auf der Seite von „{}“ gelesen, nicht auf der von „{}“.", "Attention : j'ai lu cela sur la page de « {} », et pas sur celle de « {} ».",
     "Atención: esto lo he leído en la página de «{}», y no en la de «{}».", "Atenção: li isto na página de «{}», e não na de «{}»."),
    ("Attenzione: quando arriva non l'ho letto da nessuna parte. Controllalo prima di ordinare.",
     "Note: I didn't find the delivery date written anywhere. Check it before you order.", "Achtung: Wann es ankommt, habe ich nirgends gelesen. Prüf es, bevor du bestellst.",
     "Attention : je n'ai lu nulle part la date de livraison. Vérifie-la avant de commander.", "Atención: no he leído en ningún sitio cuándo llega. Compruébalo antes de pedirlo.",
     "Atenção: não li em lado nenhum quando chega. Verifica antes de encomendar."),
    ("Attenzione: questi recapiti non li ho letti in nessuna pagina: {}. Controllali prima di usarli.",
     "Please note: I didn't read these contact details on any page: {}. Check them before you use them.", "Achtung: Diese Kontaktdaten habe ich auf keiner Seite gelesen: {}. Prüfe sie, bevor du sie benutzt.",
     "Attention : je n'ai lu ces coordonnées sur aucune page : {}. Vérifie-les avant de t'en servir.", "Atención: estos datos de contacto no los he leído en ninguna página: {}. Compruébalos antes de usarlos.",
     "Atenção: estes contactos não os li em nenhuma página: {}. Verifica-os antes de os usar."),
    ("Attenzione: questi prezzi non li ho letti in nessuna pagina: {}. Controllali prima di fidarti.",
     "Note: I didn't read these prices on any page: {}. Check them before relying on them.", "Achtung: Diese Preise habe ich auf keiner Seite gelesen: {}. Prüf sie, bevor du dich darauf verlässt.",
     "Attention : je n'ai lu ces prix sur aucune page : {}. Vérifie-les avant de t'y fier.", "Atención: estos precios no los he leído en ninguna página: {}. Compruébalos antes de fiarte.",
     "Atenção: não li estes preços em nenhuma página: {}. Verifica-os antes de confiar neles."),
    ("Gli altri ci sono solo di pomeriggio.",
     "The others are only on in the afternoon.", "Die anderen laufen nur am Nachmittag.", "Les autres ne passent que l'après-midi.", "Los demás solo están por la tarde.", "Os outros só passam à tarde."),
    ("Attenzione: il {} è già passato. Una data più avanti non l'ho trovata.",
     "Note: {} has already passed. I didn't find a later date.", "Achtung: {} ist schon vorbei. Ein späteres Datum habe ich nicht gefunden.", "Attention : {} est déjà passé. Je n'ai pas trouvé de date plus tard.",
     "Atención: {} ya ha pasado. No he encontrado una fecha posterior.", "Atenção: {} já passou. Não encontrei uma data mais adiante."),
    ("Attenzione: il {} è già passato.",
     "Note: {} has already passed.", "Achtung: {} ist schon vorbei.", "Attention : {} est déjà passé.", "Atención: {} ya ha pasado.", "Atenção: {} já passou."),
    ("«{}» non mi ha fatto entrare, quindi ho guardato su «{}».",
     "“{}” didn't let me in, so I looked on “{}”.", "„{}“ hat mich nicht hineingelassen, deshalb habe ich auf „{}“ nachgesehen.", "« {} » ne m'a pas laissé entrer, j'ai donc regardé sur « {} ».",
     "«{}» no me ha dejado entrar, así que he mirado en «{}».", "«{}» não me deixou entrar, por isso procurei em «{}»."),
    ("Attenzione: il sito non dice in che lingua sono queste proiezioni. Prima di andare chiedilo al cinema.",
     "Note: the website doesn't say which language these screenings are in. Ask the cinema before you go.", "Achtung: Auf der Website steht nicht, in welcher Sprache diese Vorstellungen laufen. Frag vorher im Kino nach.",
     "Attention : le site ne dit pas dans quelle langue sont ces séances. Demande au cinéma avant d'y aller.", "Atención: la web no dice en qué idioma son estas sesiones. Pregunta en el cine antes de ir.",
     "Atenção: o site não diz em que língua são estas sessões. Pergunta no cinema antes de ires."),
    ("Alcuni orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso.",
     "Some of the times weren't written on the pages I read, so I'd rather not guess them.", "Einige Uhrzeiten standen nicht auf den Seiten, die ich gelesen habe, deshalb rate ich sie nicht.",
     "Certains horaires n'étaient pas indiqués sur les pages que j'ai lues, je préfère donc ne pas les inventer.", "Algunos horarios no aparecían en las páginas que he leído, así que prefiero no inventarlos.",
     "Alguns horários não estavam escritos nas páginas que li, por isso prefiro não os inventar."),
    ("Gli orari che ho letto sono questi: {}.",
     "These are the times I read: {}.", "Diese Zeiten habe ich gelesen: {}.", "Voici les horaires que j'ai lus : {}.", "Estos son los horarios que he leído: {}.", "Estes são os horários que li: {}."),
    ("Gli orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso.",
     "The times weren't written on the pages I read, so I'd rather not guess them.", "Die Uhrzeiten standen nicht auf den Seiten, die ich gelesen habe, deshalb rate ich sie nicht.",
     "Les horaires n'étaient pas indiqués sur les pages que j'ai lues, je préfère donc ne pas les inventer.", "Los horarios no aparecían en las páginas que he leído, así que prefiero no inventarlos.",
     "Os horários não estavam escritos nas páginas que li, por isso prefiro não os inventar."),
    ("Attenzione: era già fatto, e non l'ho ripetuto.",
     "Note: this was already done, and I didn't repeat it.", "Achtung: Das war schon erledigt, und ich habe es nicht wiederholt.", "Attention : c'était déjà fait, et je ne l'ai pas refait.",
     "Atención: ya estaba hecho, y no lo he repetido.", "Atenção: já estava feito, e não o repeti."),
    ("Attenzione: il disegno non è venuto, il foglio è rimasto vuoto.",
     "Note: the drawing didn't work, the page is still empty.", "Achtung: Die Zeichnung hat nicht geklappt, das Blatt ist leer geblieben.",
     "Attention : le dessin n'a pas marché, la feuille est restée vide.", "Atención: el dibujo no ha salido, la hoja sigue vacía.", "Atenção: o desenho não resultou, a folha continua vazia."),
    ("Attenzione: i file non li ho toccati, sono rimasti com'erano.",
     "Note: I haven't touched the files, they are still as they were.", "Achtung: Die Dateien habe ich nicht angefasst, sie sind wie vorher.",
     "Attention : je n'ai pas touché aux fichiers, ils sont restés comme avant.", "Atención: no he tocado los archivos, siguen como estaban.", "Atenção: não toquei nos ficheiros, continuam como estavam."),
    ("Attenzione: ho creato le cartelle, ma i file non li ho spostati. Sono ancora in «{}».",
     "Note: I created the folders, but I didn't move the files. They are still in “{}”.", "Achtung: Die Ordner habe ich angelegt, die Dateien aber nicht verschoben. Sie sind noch in „{}“.",
     "Attention : j'ai créé les dossiers, mais je n'ai pas déplacé les fichiers. Ils sont encore dans « {} ».", "Atención: he creado las carpetas, pero no he movido los archivos. Siguen en «{}».",
     "Atenção: criei as pastas, mas não movi os ficheiros. Ainda estão em «{}»."),
    ("Attenzione: i file non li ho spostati. Sono ancora in «{}».",
     "Note: I didn't move the files. They are still in “{}”.", "Achtung: Die Dateien habe ich nicht verschoben. Sie sind noch in „{}“.", "Attention : je n'ai pas déplacé les fichiers. Ils sont encore dans « {} ».",
     "Atención: no he movido los archivos. Siguen en «{}».", "Atenção: não movi os ficheiros. Ainda estão em «{}»."),
    ("Attenzione: ho creato solo la cartella, i file non li ho toccati.",
     "Note: I only created the folder, I haven't touched the files.", "Achtung: Ich habe nur den Ordner angelegt, die Dateien habe ich nicht angefasst.", "Attention : j'ai seulement créé le dossier, je n'ai pas touché aux fichiers.",
     "Atención: solo he creado la carpeta, no he tocado los archivos.", "Atenção: só criei a pasta, não toquei nos ficheiros."),
    ("Attenzione: quello che ho sistemato è in «{}».",
     "Note: what I organized is in “{}”.", "Achtung: Was ich aufgeräumt habe, liegt in „{}“.", "Attention : ce que j'ai rangé se trouve dans « {} ».", "Atención: lo que he ordenado está en «{}».",
     "Atenção: o que arrumei está em «{}»."),
    ("Attenzione: questi documenti non li ho aperti: {}.",
     "Note: I didn't open these documents: {}.", "Achtung: Diese Dokumente habe ich nicht geöffnet: {}.", "Attention : je n'ai pas ouvert ces documents : {}.", "Atención: estos documentos no los he abierto: {}.",
     "Atenção: estes documentos não os abri: {}."),
    ("Attenzione: dentro a questi documenti non sono riuscito a leggere niente: {}.",
     "Note: I couldn't read anything inside these documents: {}.", "Achtung: In diesen Dokumenten konnte ich nichts lesen: {}.", "Attention : je n'ai rien réussi à lire dans ces documents : {}.",
     "Atención: dentro de estos documentos no he podido leer nada: {}.", "Atenção: dentro destes documentos não consegui ler nada: {}."),
    ("Attenzione: non ho fatto il file di «{}».",
     "Note: I didn't make the file for “{}”.", "Achtung: Die Datei für „{}“ habe ich nicht erstellt.", "Attention : je n'ai pas fait le fichier de « {} ».", "Atención: no he hecho el archivo de «{}».",
     "Atenção: não fiz o ficheiro de «{}»."),
    ("Attenzione: questi file non li ho fatti: {}.",
     "Note: I didn't make these files: {}.", "Achtung: Diese Dateien habe ich nicht erstellt: {}.", "Attention : je n'ai pas fait ces fichiers : {}.", "Atención: estos archivos no los he hecho: {}.",
     "Atenção: estes ficheiros não os fiz: {}."),
    ("Attenzione: il documento Word che avevi chiesto non l'ho creato.",
     "Note: I didn't create the Word document you asked for.", "Achtung: Das Word-Dokument, um das du gebeten hast, habe ich nicht erstellt.",
     "Attention : je n'ai pas créé le document Word que tu avais demandé.", "Atención: no he creado el documento Word que habías pedido.", "Atenção: não criei o documento Word que tinhas pedido."),
    ("Attenzione: il foglio Excel che avevi chiesto non l'ho creato.",
     "Note: I didn't create the Excel sheet you asked for.", "Achtung: Die Excel-Tabelle, um die du gebeten hast, habe ich nicht erstellt.",
     "Attention : je n'ai pas créé la feuille Excel que tu avais demandée.", "Atención: no he creado la hoja de Excel que habías pedido.", "Atenção: não criei a folha de Excel que tinhas pedido."),
    ("Attenzione: «{}» non l'ho creato, sul computer non c'è.",
     "Note: I didn't create “{}”, it isn't on the computer.", "Achtung: „{}“ habe ich nicht erstellt, auf dem Computer gibt es das nicht.",
     "Attention : je n'ai pas créé « {} », il n'est pas sur l'ordinateur.", "Atención: no he creado «{}», no está en el ordenador.", "Atenção: não criei «{}», não está no computador."),
    ("Attenzione: nel programma non risultano inserite queste righe: {}.",
     "Note: these rows don't appear to have been entered in the program: {}.", "Achtung: Diese Zeilen wurden im Programm offenbar nicht eingetragen: {}.",
     "Attention : ces lignes ne semblent pas avoir été saisies dans le programme : {}.", "Atención: estas líneas no parecen haberse introducido en el programa: {}.", "Atenção: estas linhas não parecem ter sido inseridas no programa: {}."),
    ("Attenzione: «{}» non risulta scritto da nessuna parte. Controlla quella data.",
     "Note: “{}” doesn't appear anywhere. Check that date.", "Achtung: „{}“ steht nirgends. Überprüfe dieses Datum.",
     "Attention : « {} » n'apparaît nulle part. Vérifie cette date.", "Atención: «{}» no aparece escrito en ningún sitio. Comprueba esa fecha.", "Atenção: «{}» não aparece escrito em lado nenhum. Verifica essa data."),
    ("Attenzione: «{}» non l'ho creato, nella cartella non c'è.",
     "Note: I didn't create “{}”, it isn't in the folder.", "Achtung: „{}“ habe ich nicht erstellt, im Ordner gibt es die Datei nicht.",
     "Attention : je n'ai pas créé « {} », il n'est pas dans le dossier.", "Atención: no he creado «{}», no está en la carpeta.", "Atenção: não criei «{}», não está na pasta."),
    ("Attenzione: quello che avevi chiesto di fare coi file non è ancora fatto, sono rimasti com'erano.",
     "Note: what you asked me to do with the files isn't done yet, they are still as they were.", "Achtung: Was ich mit den Dateien machen sollte, ist noch nicht erledigt, sie sind wie vorher.",
     "Attention : ce que tu m'avais demandé pour les fichiers n'est pas encore fait, ils sont restés comme avant.", "Atención: lo que me pediste hacer con los archivos todavía no está hecho, siguen como estaban.",
     "Atenção: o que pediste para fazer com os ficheiros ainda não está feito, continuam como estavam."),
    ("Attenzione: «{}» non l'ho aperto, quindi quello che ho scritto non viene da lì.",
     "Note: I didn't open “{}”, so what I wrote doesn't come from there.", "Achtung: „{}“ habe ich nicht geöffnet, was ich geschrieben habe, stammt also nicht daraus.",
     "Attention : je n'ai pas ouvert « {} », donc ce que j'ai écrit ne vient pas de là.", "Atención: no he abierto «{}», así que lo que he escrito no viene de ahí.",
     "Atenção: não abri «{}», por isso o que escrevi não vem daí."),
    ("Attenzione: il file nuovo non l'ho ancora salvato.",
     "Note: I haven't saved the new file yet.", "Achtung: Die neue Datei habe ich noch nicht gespeichert.", "Attention : je n'ai pas encore enregistré le nouveau fichier.",
     "Atención: todavía no he guardado el archivo nuevo.", "Atenção: ainda não guardei o ficheiro novo."),
    ("Attenzione: non è stato salvato niente. Il programma ha risposto «{}».",
     "Note: nothing was saved. The program answered “{}”.", "Achtung: Es wurde nichts gespeichert. Das Programm hat „{}“ geantwortet.", "Attention : rien n'a été enregistré. Le programme a répondu « {} ».",
     "Atención: no se ha guardado nada. El programa ha respondido «{}».", "Atenção: não foi guardado nada. O programa respondeu «{}»."),
    ("Attenzione: ho premuto «{}», ma una conferma non l'ho vista. Controlla che sia andato a buon fine.",
     "Note: I pressed “{}”, but I didn't see a confirmation. Check that it went through.", "Achtung: Ich habe „{}“ gedrückt, aber keine Bestätigung gesehen. Schau bitte nach, ob es geklappt hat.",
     "Attention : j'ai appuyé sur « {} », mais je n'ai pas vu de confirmation. Vérifie que ça a bien marché.", "Atención: he pulsado «{}», pero no he visto ninguna confirmación. Comprueba que haya salido bien.",
     "Atenção: carreguei em «{}», mas não vi nenhuma confirmação. Verifica se correu bem."),
    ("Attenzione: «{}» non l'ho visto scritto in quello che ho letto. Controlla che sia giusto.",
     "Note: I didn't see “{}” written in what I read. Check that it's right.", "Achtung: „{}“ habe ich in dem, was ich gelesen habe, nicht gesehen. Prüf bitte, ob es stimmt.",
     "Attention : je n'ai pas vu « {} » dans ce que j'ai lu. Vérifie que c'est juste.", "Atención: no he visto escrito «{}» en lo que he leído. Comprueba que sea correcto.",
     "Atenção: não vi «{}» escrito no que li. Verifica se está certo."),
    ("Attenzione: il numero «{}» non l'ho visto in quello che ho letto. Controlla che sia davvero quello che cercavi.",
     "Note: I didn't see the number “{}” in what I read. Check that it's really the one you were looking for.",
     "Achtung: Die Nummer „{}“ habe ich in dem, was ich gelesen habe, nicht gesehen. Prüf bitte, ob es wirklich die gesuchte ist.",
     "Attention : je n'ai pas vu le numéro « {} » dans ce que j'ai lu. Vérifie que c'est bien celui que tu cherchais.",
     "Atención: no he visto el número «{}» en lo que he leído. Comprueba que sea de verdad el que buscabas.", "Atenção: não vi o número «{}» no que li. Verifica se é mesmo o que procuravas."),
    ("Attenzione: non so se nel conto va anche «{}».",
     "Note: I'm not sure whether “{}” should be included in the total.", "Achtung: Ich weiß nicht, ob „{}“ mitgerechnet werden soll.", "Attention : je ne sais pas si « {} » doit aussi être compté.",
     "Atención: no sé si «{}» también entra en la cuenta.", "Atenção: não sei se «{}» também entra na conta."),
    ("Attenzione: controlla il numero di «{}», perché non mi è chiaro «{}».",
     "Note: please check the number for “{}”, because I'm not sure about “{}”.", "Achtung: Prüf bitte die Zahl bei „{}“, weil mir „{}“ nicht klar ist.",
     "Attention : vérifie le chiffre de « {} », car « {} » n'est pas clair pour moi.", "Atención: comprueba el número de «{}», porque no me queda claro «{}».",
     "Atenção: verifica o número de «{}», porque não percebi bem «{}»."),
    ("Attenzione: non ho calcolato «{}», perché non mi è chiaro «{}».",
     "Note: I didn't work out “{}”, because I'm not sure about “{}”.", "Achtung: „{}“ habe ich nicht berechnet, weil mir „{}“ nicht klar ist.",
     "Attention : je n'ai pas calculé « {} », car « {} » n'est pas clair pour moi.", "Atención: no he calculado «{}», porque no me queda claro «{}».",
     "Atenção: não calculei «{}», porque não percebi bem «{}»."),
    ("Attenzione: questi dati non li ho ancora inseriti, li ho solo letti.",
     "Note: I haven't entered this information yet, I've only read it.", "Achtung: Diese Daten habe ich noch nicht eingetragen, nur gelesen.",
     "Attention : je n'ai pas encore saisi ces données, je les ai seulement lues.", "Atención: estos datos todavía no los he introducido, solo los he leído.",
     "Atenção: estes dados ainda não os inseri, só os li."),
    ("Attenzione: ho solo guardato. Sul computer non ho cambiato niente.",
     "Note: I've only looked. I haven't changed anything on the computer.", "Achtung: Ich habe nur nachgesehen. Auf dem Computer habe ich nichts geändert.",
     "Attention : j'ai seulement regardé. Je n'ai rien changé sur l'ordinateur.", "Atención: solo he mirado. En el ordenador no he cambiado nada.", "Atenção: só olhei. No computador não mudei nada."),
    ("Attenzione: nel foglio, fra «{}» e «{}», non tornano queste righe: {}. Le altre tornano.",
     "Note: in the sheet, comparing “{}” and “{}”, these rows don't match: {}. The others do.", "Achtung: In der Tabelle stimmen „{}“ und „{}“ in diesen Zeilen nicht überein: {}. Die anderen stimmen.",
     "Attention : dans la feuille, entre « {} » et « {} », ces lignes ne correspondent pas : {}. Les autres correspondent.", "Atención: en la hoja, entre «{}» y «{}», no coinciden estas filas: {}. Las demás sí.",
     "Atenção: na folha, entre «{}» e «{}», estas linhas não coincidem: {}. As outras coincidem."),
    ("Attenzione: nel foglio, fra «{}» e «{}», non tornano queste righe: {}.",
     "Note: in the sheet, comparing “{}” and “{}”, these rows don't match: {}.", "Achtung: In der Tabelle stimmen „{}“ und „{}“ in diesen Zeilen nicht überein: {}.",
     "Attention : dans la feuille, entre « {} » et « {} », ces lignes ne correspondent pas : {}.", "Atención: en la hoja, entre «{}» y «{}», no coinciden estas filas: {}.", "Atenção: na folha, entre «{}» e «{}», estas linhas não coincidem: {}."),
    ("Attenzione: nel foglio, fra «{}» e «{}», non tornano tante righe. Le prime sono: {}.",
     "Note: in the sheet, comparing “{}” and “{}”, many rows don't match. The first ones are: {}.", "Achtung: In der Tabelle stimmen „{}“ und „{}“ in vielen Zeilen nicht überein. Die ersten sind: {}.",
     "Attention : dans la feuille, entre « {} » et « {} », beaucoup de lignes ne correspondent pas. Les premières sont : {}.", "Atención: en la hoja, entre «{}» y «{}», no coinciden muchas filas. Las primeras son: {}.",
     "Atenção: na folha, entre «{}» e «{}», muitas linhas não coincidem. As primeiras são: {}."),
    ("Attenzione: nel foglio, fra «{}» e «{}», tornano tutte le righe.",
     "Note: in the sheet, comparing “{}” and “{}”, all the rows match.", "Achtung: In der Tabelle stimmen „{}“ und „{}“ in allen Zeilen überein.", "Attention : dans la feuille, entre « {} » et « {} », toutes les lignes correspondent.",
     "Atención: en la hoja, entre «{}» y «{}», coinciden todas las filas.", "Atenção: na folha, entre «{}» e «{}», todas as linhas coincidem."),
    ("Attenzione: nel foglio, fra «{}» e «{}», tornano tutte le righe che hanno tutti e due i numeri.",
     "Note: in the sheet, comparing “{}” and “{}”, all the rows that have both numbers match.", "Achtung: In der Tabelle stimmen „{}“ und „{}“ in allen Zeilen überein, die beide Zahlen haben.",
     "Attention : dans la feuille, entre « {} » et « {} », toutes les lignes qui ont les deux nombres correspondent.", "Atención: en la hoja, entre «{}» y «{}», coinciden todas las filas que tienen los dos números.",
     "Atenção: na folha, entre «{}» e «{}», coincidem todas as linhas que têm os dois números."),
    ("Questo conto l'ho fatto una volta sola, senza poterlo ricontrollare: prima di usarlo dagli un'occhiata.",
     "I did this count only once and couldn't double-check it: please have a look at it before you use it.", "Diese Rechnung habe ich nur einmal gemacht und konnte sie nicht noch einmal prüfen: Sieh sie dir bitte an, bevor du sie verwendest.",
     "Ce calcul, je ne l'ai fait qu'une fois, sans pouvoir le revérifier : jettes-y un œil avant de t'en servir.", "Esta cuenta la he hecho una sola vez, sin poder volver a comprobarla: échale un vistazo antes de usarla.",
     "Esta conta só a fiz uma vez, sem a poder voltar a verificar: dá-lhe uma vista de olhos antes de a usares."),
    ("Attenzione: in «{}» queste righe non ci sono: {}.",
     "Note: these rows aren't in “{}”: {}.", "Achtung: In „{}“ gibt es diese Zeilen nicht: {}.", "Attention : dans « {} », ces lignes n'y sont pas : {}.", "Atención: en «{}» no están estas filas: {}.",
     "Atenção: em «{}» estas linhas não estão: {}."),
    ("Attenzione: in «{}» queste righe sono di troppo: {}.",
     "Note: in “{}” these rows shouldn't be there: {}.", "Achtung: In „{}“ sind diese Zeilen zu viel: {}.", "Attention : dans « {} », ces lignes sont en trop : {}.", "Atención: en «{}» sobran estas filas: {}.",
     "Atenção: em «{}» estas linhas estão a mais: {}."),
    ("Attenzione: nel foglio «{}» non ci sono ancora questi numeri: {}.",
     "Note: these numbers aren't in the sheet “{}” yet: {}.", "Achtung: In der Tabelle „{}“ fehlen noch diese Nummern: {}.", "Attention : dans la feuille « {} », ces numéros n'y sont pas encore : {}.",
     "Atención: en la hoja «{}» todavía no están estos números: {}.", "Atenção: na folha «{}» ainda não estão estes números: {}."),
    ("Attenzione: nel foglio «{}» queste caselle sono ancora vuote: {}.",
     "Note: in the sheet “{}” these cells are still empty: {}.", "Achtung: In der Tabelle „{}“ sind diese Felder noch leer: {}.", "Attention : dans la feuille « {} », ces cases sont encore vides : {}.",
     "Atención: en la hoja «{}» estas casillas siguen vacías: {}.", "Atenção: na folha «{}» estas células ainda estão vazias: {}."),
    ("Attenzione: «{}» non l'ho ancora scritto.",
     "Note: I haven't written “{}” yet.", "Achtung: „{}“ habe ich noch nicht geschrieben.", "Attention : je n'ai pas encore écrit « {} ».", "Atención: todavía no he escrito «{}».",
     "Atenção: ainda não escrevi «{}»."),
    ("Attenzione: ho cambiato la riga sbagliata, «{}», e prima era «{}». Quella che volevi è ancora «{}».",
     "Note: I changed the wrong row, “{}”, which used to be “{}”. The one you wanted is still “{}”.",
     "Achtung: Ich habe die falsche Zeile geändert: „{}“, vorher stand dort „{}“. Die, die du wolltest, ist noch „{}“.",
     "Attention : j'ai changé la mauvaise ligne, « {} », qui était avant « {} ». Celle que tu voulais est encore « {} ».",
     "Atención: he cambiado la fila equivocada, «{}», que antes era «{}». La que querías sigue siendo «{}».", "Atenção: mudei a linha errada, «{}», que antes era «{}». A que querias ainda é «{}»."),
    ("Attenzione: compie gli anni in quei giorni anche {}.",
     "Note: {} also has a birthday in those days.", "Achtung: In diesen Tagen hat auch {} Geburtstag.",
     "Attention : ces jours-là, c'est aussi l'anniversaire de {}.", "Atención: en esos días también cumple años {}.", "Atenção: nesses dias também faz anos {}."),
    ("Attenzione: «{}» non l'ho trovato scritto da nessuna parte. Controlla prima di usarlo.",
     "Note: I didn't find “{}” written anywhere. Check it before you use it.", "Achtung: „{}“ habe ich nirgends gefunden. Prüf es, bevor du es verwendest.",
     "Attention : je n'ai trouvé « {} » écrit nulle part. Vérifie avant de t'en servir.", "Atención: no he encontrado «{}» escrito en ninguna parte. Compruébalo antes de usarlo.",
     "Atenção: não encontrei «{}» escrito em lado nenhum. Verifica antes de o usar."),
    ("Attenzione: {} non li ho trovati scritti da nessuna parte. Controlla prima di usarli.",
     "Note: I didn't find {} written anywhere. Check them before you use them.", "Achtung: {} habe ich nirgends gefunden. Prüf sie, bevor du sie verwendest.",
     "Attention : je n'ai trouvé {} écrits nulle part. Vérifie avant de t'en servir.", "Atención: no he encontrado {} escritos en ninguna parte. Compruébalos antes de usarlos.",
     "Atenção: não encontrei {} escritos em lado nenhum. Verifica antes de os usar."),
    ("Attenzione: negli appunti c'era anche {}, e nel documento non l'ho messo.",
     "Note: the notes also had {}, and I didn't put it in the document.", "Achtung: In den Notizen stand auch {}, ins Dokument habe ich das nicht übernommen.",
     "Attention : dans les notes il y avait aussi {}, et je ne l'ai pas mis dans le document.", "Atención: en las notas también estaba {}, y no lo he puesto en el documento.",
     "Atenção: nas notas também estava {}, e não o pus no documento."),
    ("_Attenzione: in questa risposta non ho fatto nessuna azione (niente è stato inviato, creato o salvato). Se vuoi che lo faccia, chiedimelo di nuovo._",
     "_Note: I didn't do anything in this answer (nothing was sent, created or saved). If you want me to do it, ask me again._",
     "_Achtung: In dieser Antwort habe ich nichts ausgeführt (nichts wurde gesendet, erstellt oder gespeichert). Wenn ich es tun soll, sag es mir noch einmal._",
     "_Attention : dans cette réponse je n'ai rien fait (rien n'a été envoyé, créé ou enregistré). Si tu veux que je le fasse, redemande-le-moi._",
     "_Atención: en esta respuesta no he hecho nada (no se ha enviado, creado ni guardado nada). Si quieres que lo haga, pídemelo otra vez._",
     "_Atenção: nesta resposta não fiz nada (nada foi enviado, criado ou guardado). Se queres que o faça, pede-me outra vez._"),
    ("_Nota: ho tolto dalla risposta una frase su una cosa che non ho fatto davvero._",
     "_Note: I removed a sentence from the answer about something I didn't actually do._", "_Hinweis: Ich habe einen Satz über etwas entfernt, das ich nicht wirklich getan habe._",
     "_Note : j'ai retiré de la réponse une phrase sur une chose que je n'ai pas vraiment faite._", "_Nota: he quitado de la respuesta una frase sobre algo que en realidad no he hecho._",
     "_Nota: tirei da resposta uma frase sobre uma coisa que não fiz de facto._"),
    ("_Nota: non ho impostato nessun promemoria, quindi più tardi non mi farò vivo da solo: se vuoi, chiedimelo e lo imposto._",
     "_Note: I haven't set any reminder, so I won't get back to you on my own later. If you want one, just ask._",
     "_Hinweis: Ich habe keine Erinnerung eingerichtet, melde mich später also nicht von selbst. Wenn du eine willst, sag Bescheid._",
     "_Note : je n'ai programmé aucun rappel, donc je ne reviendrai pas vers toi tout seul plus tard. Si tu en veux un, demande-le-moi._",
     "_Nota: no he puesto ningún recordatorio, así que más tarde no te avisaré por mi cuenta. Si quieres uno, pídemelo._",
     "_Nota: não criei nenhum lembrete, por isso mais tarde não te aviso sozinho. Se quiseres um, pede-me._"),
    ("Non l'ho fatto: non sono riuscito a farlo partire, quindi non è cambiato niente. Riprova a chiedermelo, oppure dimmi come preferisci procedere.",
     "I didn't do it: I couldn't get it started, so nothing has changed. Ask me again, or tell me how you'd like to proceed.",
     "Ich habe es nicht gemacht: Es ließ sich nicht starten, also hat sich nichts geändert. Frag mich noch einmal oder sag mir, wie du vorgehen möchtest.",
     "Je ne l'ai pas fait : je n'ai pas réussi à le lancer, donc rien n'a changé. Redemande-le-moi, ou dis-moi comment tu préfères procéder.",
     "No lo he hecho: no he conseguido ponerlo en marcha, así que no ha cambiado nada. Pídemelo otra vez o dime cómo prefieres seguir.",
     "Não o fiz: não consegui pô-lo a andar, por isso não mudou nada. Pede-me outra vez ou diz-me como preferes continuar."),
    ("Non sono riuscito a riguardare adesso sul PC, e non voglio dirti una cosa vecchia. Chiedimelo di nuovo tra un momento.",
     "I couldn't check on the PC again just now, and I don't want to tell you something out of date. Ask me again in a moment.",
     "Ich konnte gerade nicht noch einmal am PC nachsehen, und etwas Veraltetes will ich dir nicht sagen. Frag mich gleich noch einmal.",
     "Je n'ai pas réussi à revérifier maintenant sur le PC, et je ne veux pas te dire quelque chose de dépassé. Redemande-le-moi dans un instant.",
     "No he podido volver a mirar ahora en el PC, y no quiero decirte algo antiguo. Pregúntamelo otra vez dentro de un momento.",
     "Não consegui voltar a ver agora no PC, e não quero dizer-te uma coisa antiga. Pergunta-me outra vez daqui a pouco."),
    ("Questa volta non sono riuscito a guardare sul computer, e non voglio risponderti a caso. Chiedimelo di nuovo tra un momento.",
     "I couldn't look on the computer this time, and I don't want to guess. Ask me again in a moment.",
     "Diesmal konnte ich nicht am Computer nachsehen, und raten will ich nicht. Frag mich gleich noch einmal.",
     "Cette fois, je n'ai pas réussi à regarder sur l'ordinateur, et je ne veux pas te répondre au hasard. Redemande-le-moi dans un instant.",
     "Esta vez no he podido mirar en el ordenador, y no quiero responderte al azar. Pregúntamelo otra vez dentro de un momento.",
     "Desta vez não consegui ver no computador, e não quero responder-te ao acaso. Pergunta-me outra vez daqui a pouco."),
    ("Al tuo computer ci arrivo, ma questa volta non sono andato fino in fondo. Scrivimi «riprova» e ricomincio da lì.",
     "I can reach your computer, but this time I didn't see it through. Write “try again” and I'll pick it up from there.",
     "Ich komme an deinen Computer heran, aber diesmal habe ich es nicht zu Ende gebracht. Schreib „noch einmal“, dann mache ich dort weiter.",
     "J'ai bien accès à ton ordinateur, mais cette fois je ne suis pas allé jusqu'au bout. Écris « réessaie » et je reprends de là.",
     "A tu ordenador sí llego, pero esta vez no lo he terminado. Escríbeme «inténtalo otra vez» y sigo desde ahí.",
     "Ao teu computador eu chego, mas desta vez não fui até ao fim. Escreve-me «tenta outra vez» e recomeço daí."),
    ("Ho fatto solo una parte di quello che avevo scritto: il resto non l'ho fatto. Dimmi se vuoi che ci riprovi.",
     "I did only part of what I had written: the rest isn't done. Tell me if you want me to try again.",
     "Ich habe nur einen Teil von dem gemacht, was ich geschrieben hatte: Der Rest ist nicht erledigt. Sag mir, ob ich es noch einmal versuchen soll.",
     "Je n'ai fait qu'une partie de ce que j'avais écrit : le reste n'est pas fait. Dis-moi si tu veux que je réessaie.",
     "Solo he hecho una parte de lo que había escrito: el resto no está hecho. Dime si quieres que lo intente otra vez.",
     "Fiz só uma parte do que tinha escrito: o resto não está feito. Diz-me se queres que tente outra vez."),
    ("Non sono riuscito a metterla online, quindi lì non è cambiato niente. Se vuoi ci riprovo: dimmelo.",
     "I couldn't put it online, so nothing has changed there. If you like I'll try again: just say so.",
     "Ich konnte es nicht online stellen, dort hat sich also nichts geändert. Wenn du willst, versuche ich es noch einmal: Sag einfach Bescheid.",
     "Je n'ai pas réussi à la mettre en ligne, donc rien n'a changé là-bas. Si tu veux je réessaie : dis-le-moi.",
     "No he conseguido ponerla en línea, así que allí no ha cambiado nada. Si quieres lo intento otra vez: dímelo.",
     "Não consegui pô-la online, por isso lá não mudou nada. Se quiseres tento outra vez: diz-me."),
    ("Non l'ho fatto: pagamenti, acquisti e abbonamenti li confermi sempre tu.",
     "I didn't do it: you always confirm payments, purchases and subscriptions yourself.", "Ich habe es nicht gemacht: Zahlungen, Käufe und Abos bestätigst immer du selbst.",
     "Je ne l'ai pas fait : les paiements, les achats et les abonnements, c'est toujours toi qui les confirmes.", "No lo he hecho: los pagos, las compras y las suscripciones los confirmas siempre tú.",
     "Não o fiz: pagamentos, compras e assinaturas és sempre tu que confirmas."),
    ("Non ho visto nessuna conferma, quindi non so dirti se è andato a buon fine: guarda la mail di conferma o l'app della banca.",
     "I haven't seen any confirmation, so I can't tell you whether it went through: check the confirmation email or your bank's app.",
     "Ich habe keine Bestätigung gesehen, deshalb kann ich dir nicht sagen, ob es geklappt hat: Schau in die Bestätigungsmail oder in die App deiner Bank.",
     "Je n'ai vu aucune confirmation, donc je ne peux pas te dire si c'est passé : regarde l'e-mail de confirmation ou l'appli de ta banque.",
     "No he visto ninguna confirmación, así que no puedo decirte si ha salido bien: mira el correo de confirmación o la app de tu banco.",
     "Não vi nenhuma confirmação, por isso não sei dizer-te se correu bem: vê o e-mail de confirmação ou a app do teu banco."),
    ("Non ho prenotato niente.", "I haven't booked anything.", "Ich habe nichts gebucht.", "Je n'ai rien réservé.", "No he reservado nada.", "Não reservei nada."),
    ("In questa chat non mi risulta di aver prenotato niente.",
     "As far as I can see, I haven't booked anything in this chat.", "Soweit ich sehe, habe ich in diesem Chat nichts gebucht.", "Dans cette discussion, je ne vois aucune réservation faite par moi.",
     "En este chat no me consta haber reservado nada.", "Neste chat não me consta ter reservado nada."),
    ("Non ho cambiato né disdetto niente.", "I haven't changed or cancelled anything.", "Ich habe nichts geändert und nichts storniert.", "Je n'ai rien modifié ni annulé.", "No he cambiado ni cancelado nada.", "Não alterei nem cancelei nada."),
    ("Non ho fatto nessuna iscrizione.", "I haven't signed you up for anything.", "Ich habe keine Anmeldung gemacht.", "Je n'ai fait aucune inscription.", "No he hecho ninguna inscripción.", "Não fiz nenhuma inscrição."),
    ("In questa chat non mi risulta di aver mandato niente.",
     "As far as I can see, I haven't sent anything in this chat.", "Soweit ich sehe, habe ich in diesem Chat nichts gesendet.", "Dans cette conversation, je ne vois aucun envoi de ma part.",
     "En este chat no me consta haber enviado nada.", "Neste chat não me consta ter enviado nada."),
    ("Attenzione: ne ho aggiunta una nuova, «{}», ma quella che volevi cambiare è rimasta com'era: «{}».",
     "Careful: I added a new one, “{}”, but the one you wanted to change is still as it was: “{}”.", "Achtung: Ich habe einen neuen Eintrag angelegt, „{}“, aber der, den du ändern wolltest, ist noch wie vorher: „{}“.",
     "Attention : j'en ai ajouté une nouvelle, « {} », mais celle que tu voulais changer est restée comme avant : « {} ».", "Atención: he añadido una nueva, «{}», pero la que querías cambiar sigue como estaba: «{}».",
     "Atenção: adicionei uma nova, «{}», mas a que querias mudar ficou como estava: «{}»."),
    ("L'ho appena cambiato io: prima era «{}», adesso è «{}».", "I've just changed it: it was “{}” before, now it's “{}”.", "Das habe ich gerade geändert: Vorher stand da „{}“, jetzt „{}“.",
     "Je viens de le changer : avant, c'était « {} », maintenant c'est « {} ».", "Lo acabo de cambiar yo: antes era «{}», ahora es «{}».", "Fui eu que o mudei agora: antes era «{}», agora é «{}»."),
    ("Fatto: «{}» adesso è «{}», prima era «{}».", "Done: “{}” is now “{}”, it was “{}” before.", "Erledigt: „{}“ ist jetzt „{}“, vorher war es „{}“.", "C'est fait : « {} » est maintenant « {} », avant c'était « {} ».",
     "Hecho: «{}» ahora es «{}», antes era «{}».", "Feito: «{}» agora é «{}», antes era «{}»."),
    ("I nomi giusti, adesso, sono questi: {}.",
     "The correct file names are now: {}.", "Die richtigen Dateinamen sind jetzt: {}.", "Les bons noms de fichiers sont maintenant : {}.", "Los nombres correctos ahora son estos: {}.", "Os nomes certos, agora, são estes: {}."),
)
# «Attenzione: » e poi una o piu' di queste, con la virgola o il punto e virgola in mezzo.
PEZZI = (
    ("«{}» non è spuntata", "“{}” isn't ticked", "„{}“ ist nicht angehakt", "« {} » n'est pas cochée", "«{}» no está marcada", "«{}» não está assinalada"),
    ("«{}» è ancora spuntata", "“{}” is still ticked", "„{}“ ist noch angehakt", "« {} » est encore cochée", "«{}» sigue marcada", "«{}» ainda está assinalada"),
    ("restano da spostare in «{}»: {}", "still to be moved to “{}”: {}", "noch nach „{}“ zu verschieben: {}", "restent à déplacer dans « {} » : {}", "quedan por mover a «{}»: {}", "faltam mover para «{}»: {}"),
    ("in «{}» non c'è nessun file", "there are no files in “{}”", "in „{}“ ist keine Datei", "il n'y a aucun fichier dans « {} »", "en «{}» no hay ningún archivo", "em «{}» não há nenhum ficheiro"),
    ("sarebbero da mettere in «{}»: {}", "these should go in “{}”: {}", "gehören nach „{}“: {}", "devraient aller dans « {} » : {}", "deberían ir en «{}»: {}", "deviam ir para «{}»: {}"),
    ("ho spostato anche {}, che non volevi toccati", "I also moved {}, which you didn't want touched", "ich habe auch {} verschoben, obwohl du das nicht wolltest",
     "j'ai aussi déplacé {}, que tu ne voulais pas toucher", "también he movido {}, que no querías tocar", "também movi {}, que não querias que mexesse"),
)
_INIZIO = {"en": "Note: ", "de": "Achtung: ", "fr": "Attention : ", "es": "Atención: ", "pt": "Atenção: "}
_VIRGOLETTE = {"en": "“{}”", "de": "„{}“", "fr": "« {} »", "es": "«{}»", "pt": "«{}»"}


def _forma(frase: str) -> re.Pattern:
    """La frase com'e', coi valori al posto di {}: uno fra virgolette non ne contiene altre, uno senza e' un elenco di nomi fra virgolette, o un numero. ]({}) e' un indirizzo."""
    pezzi = re.split(r"(«\{\}»|\]\(\{\}\)|\{\})", frase)
    return re.compile("".join("«([^\\n]{1,400}?)»" if p == "«{}»" else r"\]\((https://[^\s()]{1,900})\)" if p == "]({})" else "(«[^\\n]{1,900}»|\\d{1,4})" if p == "{}" else re.escape(p) for p in pezzi) + r"\Z")


_FORME = tuple((_forma(f[0]), dict(zip(LINGUE, f[1:]))) for f in FRASI)
_FORME_PEZZI = tuple((_forma(f[0]), dict(zip(LINGUE, f[1:]))) for f in PEZZI)


def _riempi(frase: str, valori, lingua: str) -> str:
    for v in valori:
        if v.startswith("«"):   # un elenco: «a» e «b», «c»
            v = ", ".join(_VIRGOLETTE[lingua].format(x) for x in re.findall(r"«([^«»]*)»", v))
        frase = frase.replace("{}", v, 1)
    return frase


def tradotta(nota: str, lingua: str) -> str:
    """Una nota sola. "" = non e' una di queste."""
    if lingua not in LINGUE or not 10 < len(nota) < 1500:
        return ""
    for forma, dette in _FORME:
        if m := forma.match(nota):
            return _riempi(dette[lingua], m.groups(), lingua)
    if nota.startswith("Attenzione: ") and nota.endswith("."):
        fuori, corpo = [], nota[12:-1]
        for pezzo in corpo.split("; ") if "; " in corpo or ":" in corpo or corpo.startswith("ho spostato") else re.split(r"(?<=spuntata), (?=«)", corpo):
            detto = next((_riempi(d[lingua], m.groups(), lingua) for f, d in _FORME_PEZZI if (m := f.match(pezzo))), "")
            if not detto:
                return ""
            fuori.append(detto)
        return _INIZIO[lingua] + (" ; " if lingua == "fr" else "; ").join(fuori) + "."
    return ""


# Un listino, degli orari, dei nomi di posti: di parole di tutti i giorni (fatto_lingue.py) non ne hanno, e «- **Hotel Verdolini**: 95 € a notte» sembrava inglese: la nota sotto arrivava in inglese a chi scrive in italiano (30/12/2026).
_DI_LISTINO = {
    "it": "prezzo prezzi orario orari stasera stamattina stanotte lunedì martedì mercoledì giovedì venerdì sabato domenica notte notti colazione inclusa incluso inclusi intero ridotto ingresso biglietto biglietti binario partenza arrivo ritorno andata camera doppia "
          "singola taglio piega colore aperto aperta aperti chiuso chiusa chiusi chiude apre costa costano spendi totale mensile annuale trimestrale settimanale gratis gratuito gratuita bambini spettacolo spettacoli sala fila posti posto treno treni ultimo ultima primo "
          "prima prossimo prossima utile fermata linea gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre telefono via piazza corso viale spedizione consegna pioggia sereno vento umidità massima minima parcheggio abbonamento "
          "scadenza rata importo litri pranzo cena coperto visita lezioni uomo donna stelle meteo risultato classifica farmacia ristorante negozio volo voli circa minuti letto locali interno esterno comune mette carta pasta parla dice",
    "en": "price prices opening hours showtimes showtime ticket tickets train trains flight flights times cheap closes opens closed costs cost night breakfast included haircut weather rain monday tuesday wednesday thursday friday saturday sunday january february march "
          "april june july august september october november december students shipping leaves arrives leave arrive parking room row seats dinner lunch starts ends pharmacy museum shop store monthly yearly weekly until found find next match showing available page says",
    "de": "preis preise öffnungszeiten eintritt ermäßigt zug züge nächste nächster letzte letzter fährt montag dienstag mittwoch donnerstag freitag samstag sonntag januar februar märz mai juni juli august september oktober november dezember geschlossen geöffnet öffnet "
          "schließt kostet kosten pro nacht stunde frühstück inklusive haarschnitt waschen wetter regen läuft spiel lager apotheke insgesamt kostenlos kostenloser versand monatlich jährlich parken zimmer kino gefunden finden finde suche bis einlass gratis museum",
    "fr": "prix horaires horaire ouvre ferme ouvert ouverte fermé fermée entrée train trains prochain dernier dernière part arrive lundi mardi mercredi jeudi vendredi samedi dimanche janvier février mars avril mai juin juillet août septembre octobre novembre décembre nuit "
          "déjeuner compris coûte coûtent combien météo pluie passe passent match séance séances livraison gratuite gratuit mensuel annuel chambre musée pharmacie magasin trouvé hôtel hôtels étudiants jusqu'à dès aujourd'hui",
    "es": "precio precios horario horarios abre cierra abierto abierta cerrado entrada próximo próxima última último sale llega lunes martes miércoles jueves viernes sábado domingo enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre noche "
          "desayuno incluido cuesta cuestan cuánto corte tiempo lluvia partido sesión sesiones envío gratis mensual anual habitación museo farmacia tienda encontrado hoteles estudiantes hasta trenes tren hay pasa cena visita",
    "pt": "preço preços horário horários abre fecha aberto aberta fechado fechada entrada próximo próxima última último sai chega segunda segundas terça quarta quinta sexta sábado domingo janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro "
          "noite custa custam quanto corte tempo chuva jogo sessão sessões envio grátis mensal anual quarto museu farmácia loja encontrei hotéis estudantes até comboio comboios trem passa estacionamento autocarro máquina vento",
}
_DI_LISTINO = {lingua: frozenset(p.split()) for lingua, p in _DI_LISTINO.items()}
# «iPhone 17 Pro», «Jumanji Open World», «The Space»: parole straniere che stanno nei nomi. Da sole non dicono in che lingua uno scrive.
_NEI_NOMI = frozenset("open pro one play all new world up the star first last day night time times big la le les los el las max plus air free go get now see run home house live on off in of and me you us it is be a i o e y do no so to for by my we he she they how what who san santa mai mars "
                      "ton stelle total match train trains car room store shop street park tickets ticket show movie das der die une des sur".split())
_SCRITTO_DA_NOI = re.compile(r"(?i)\b[^\W\d_]{2,20}(?:zz[aeio]|zion[ei]|aggi[o]?|cchi[oa]?|gli[aeo]?|[^\W\d_][ìò]|tà)\b")   # «terrazza», «colazione», «parcheggio», «città»
_D_UN_ALTRA = re.compile(r"[^\W\d_a-zA-ZàèéìòùáíóúâêîôûäëïöüãõñçßœæÀÈÉÌÒÙÁÍÓÚÂÊÎÔÛÄËÏÖÜÃÕÑÇŒÆªº]")   # polacco, turco, russo
_UN_NOME = re.compile(r"\*\*[^*\n]{1,120}\*\*|«[^»\n]{1,120}»|“[^”\n]{1,120}”|```.{0,3000}?```|https?://\S+|\b[\w.-]{2,60}\.[a-z]{2,6}\b(?:/\S*)?", re.S)


def _capita(testo: str, col_listino: bool = True) -> tuple[str, float, float]:
    """(la lingua che gli somiglia di piu', quanto, quanto la seconda). ("", 0, 0) = non c'e' niente che la dica. col_listino=False: contano solo le parole di tutti i giorni."""
    punti, parole = fatto_lingue._punti(testo), set(re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*", testo.lower().replace("’", "'")))
    for p in parole if col_listino else ():
        if (sue := [q for q, loro in _DI_LISTINO.items() if p in loro]) and not any(p in loro for loro in fatto_lingue._PAROLE.values()):
            for q in sue:
                punti[q] += 1 / len(sue)
    punti["fr"] += "à" in parole   # «trains de Bari à Lecce»: di la' sta solo fra le portoghesi
    punti["it"] += col_listino and min(3, len({m[0].lower() for m in _SCRITTO_DA_NOI.finditer(testo)}))
    (lingua, primo), (_altra, secondo) = sorted(punti.items(), key=lambda x: -x[1])[:2]
    if lingua != "it" and not {p for p in parole if p not in _NEI_NOMI and p not in fatto_lingue._PAROLE["it"] and (p in fatto_lingue._PAROLE[lingua] or p in _DI_LISTINO[lingua])} and not any(q == lingua and segno.search(testo.lower().replace("’", "'")) for q, segno in fatto_lingue._SEGNI):
        return "", 0.0, 0.0
    return (lingua, primo, secondo) if primo > 0 else ("", 0.0, 0.0)


def _che_lingua(testo: str) -> str:
    """"" = italiano, o non si capisce."""
    testo = " ".join(testo.split())[:2000]
    lingua, primo, secondo = _capita(testo)
    if lingua and primo > secondo * 1.15:
        return "" if lingua == "it" else lingua
    if any(_D_UN_ALTRA.search(p) and not p[0].isupper() for p in re.findall(r"[^\W\d_]+", testo)) or not lingua and (lingua := voce.lingua_certa(testo)):   # «Merci !». «Škoda» e' un nome
        return lingua if lingua in LINGUE else "en"
    minuscole = [p for p in re.findall(r"\b[^\W\d_]{3,}\b", testo) if p.islower()]
    return "en" if len(minuscole) >= 4 and not quale_fatto._ITALIANO.search(testo) and sum(p[-1] in "aeiouàèéìòù" for p in minuscole) * 2 < len(minuscole) else ""


def di_chi_legge(risposta: str, chiesto: str = "") -> str:
    """In che lingua scrivergli: quella della risposta, se la dicono le sue frasi. «Taglio donna: 27 €» viene dal sito, e non la dice: decide quello che ha chiesto lui. Se nemmeno li' si capisce («Dune UCI Bicocca 21:00?») e' un italiano."""
    pulito = lambda t: " ".join(_UN_NOME.sub(" ", t).split())[:2000]  # noqa: E731
    lingua, primo, secondo = _capita(pulito(risposta), False)
    if not lingua or primo < 2 or primo < secondo * 1.5:
        lingua, primo, secondo = _capita(pulito((chiesto.strip().rsplit("\n", 1) or [""])[-1]))   # l'ultima riga e' sua: sopra ci puo' essere quello che ha scritto l'AI (ai_router.py)
        if not lingua or primo <= secondo * 1.15:
            return _che_lingua(pulito(chiesto))
    return "" if lingua == "it" else lingua


_FORSE = re.compile(r"Attenzione: |Questo conto l'ho fatto una volta sola|Queste parole le ho scritte io: |Il lavoro sul computer è andato avanti fin qui|Nel foglio manca «|Per la prova ho usato i tuoi dati|Questa volta non sono riuscito a guardare sul|Al tuo computer ci arrivo|\[Camere libere e prezzi |Per i film al cinema, invece|Gli altri che ho trovato:|Gli altri ci sono solo di pomeriggio|Nella pagina «|Questo vale per «|Per le altre:|Cambia da una sede |Ho guardato nella pagina «|mi sono dovuto fermare |Mi sono dovuto fermare |Il sito [^\n]{1,120} non mi lascia entrare|Dove c'è il trattino, la classe |non mi ha fatto entrare, quindi |(?:Alcuni|Gli) orari non li ho trovati |Gli orari che ho letto sono questi: |Ogni cinema ha i suoi orari: |L'ho appena cambiato io: |Fatto: «|_Nota: |Non l'ho fatto: |Non ho (?:visto nessuna conferma|prenotato niente|cambiato né disdetto|fatto nessuna iscrizione)|Non sono riuscito a |Ho fatto solo una parte|In questa chat non mi|I nomi giusti, adesso, ")


def nella_sua(risposta, chiesto="") -> str:
    """La risposta, con le note dell'app nella lingua in cui e' scritta. In italiano resta identica. chiesto: quello che ha chiesto l'utente e quello che aveva scritto l'AI, per
    quando della sua risposta e' rimasta solo la nota."""
    if not isinstance(risposta, str) or not _FORSE.search(risposta):
        return risposta
    pezzi = risposta.split("\n\n")
    note = [i for i, p in enumerate(pezzi) if tradotta(p.strip(), "en")]
    if not note:
        return risposta
    del_sito = {i + 1 for i in note if re.match(r"\s{0,9}Nella pagina «[^\n]{0,200}:\s{0,9}\Z", pezzi[i])}   # le righe copiate da un sito inglese, o «Ridotto under 18»: a chi ha chiesto in italiano la nota arrivava in inglese (30/12/2026)
    resto = "\n".join(p for i, p in enumerate(pezzi) if i not in note and i not in del_sito)
    # E' rimasta solo la nota, un elenco di prezzi, due parole che non dicono che lingua e' («Ficou um brinquinho.»): vale la lingua di quello che l'utente ha chiesto, e di quello che l'AI aveva scritto.
    sue = "\n".join(r for r in str(chiesto or "").split("\n") if not tradotta(r.strip(), "en"))
    lingua = di_chi_legge(resto, sue) if sue.strip() else _che_lingua(resto)
    if not lingua or lingua == "en" and not (fatto_lingue.lingua(resto) or voce.lingua_certa(resto)) and fatto_lingue.lingua(chiesto) == "it":   # «Abbonamento mensile 39 €» non dice che lingua e', e lui ha scritto in italiano (30/12/2026)
        return risposta
    for i in note:
        pezzi[i] = tradotta(pezzi[i].strip(), lingua)
    return "\n\n".join(pezzi)
