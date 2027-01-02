"""Un lavoro lungo sul computer, una tappa alla volta (25/12/2026).

«Metti le fatture in una cartella, rinominale, fanne un foglio, comprimile e preparami la mail»: un'AI piccola ne fa due, si dimentica le altre e dice «fatto». Oppure si ferma a meta' e, a
«continua», ricomincia da capo. Qui la richiesta si divide prima di cominciare, e il conto di che cosa e' fatto e che cosa resta lo tiene il codice:
- pezzi(): la richiesta si taglia dove comincia un'altra cosa da fare, con le parole esatte dell'utente. Niente si puo' perdere e niente si puo' aggiungere: nemmeno un permesso;
- raggruppa(): quali pezzi vanno insieme («apri il file» e quello che ci si fa dentro). Provato anche a chiederlo a un'AI: metteva insieme cose diverse, e con le regole non si aspetta niente;
- una tappa per volta: l'AI ha davanti la richiesta intera, quello che risulta gia' fatto, i dati gia' letti e la tappa di adesso. I messaggi delle tappe chiuse si tolgono;
- durante una tappa «che cosa ha chiesto» (estranei.chiesto) e' la tappa: cosi' ogni aiuto che completa una chiamata guarda la frase giusta, e non la cartella di un'altra tappa;
- in fondo l'elenco lo scrive il codice, con le righe che l'AI ha scritto appena finita ogni tappa. Se il lavoro si ferma, le tappe aperte restano salvate con la risposta: «continua» riparte da li'.

Solo parole e conti: niente da chiamare. Le domande alle AI le fa ai_router.py."""
from __future__ import annotations

import contextlib
import json
import re

from . import chiamate_scritte, controllo_finale, fine_sito, per_intero

_I = re.IGNORECASE
MINIMO, MASSIMO = 3, 16   # tappe in una richiesta: con due si lavora come sempre
GIRI = 26               # passi per ogni tappa; prima erano 50 per tutto il lavoro
GIRI_IN_TUTTO = 220
GIRI_IN_PROVA = 40      # chi prova Plus prima che si venda (crediti «plus_prova»)
_QUANTO_PRIMA = 400     # caratteri da guardare prima di un comando
_LETTI, _VISTA = 12_000, 3_500         # caratteri di testi letti che si portano avanti
APERTA, FATTA, NO = "da fare", "fatta", "non riuscita"

# ------------------------------------------------------------------ tagliare la richiesta, senza cambiare una parola
# Chiesto a un'AI piccola di riscriverla in tappe, spariva «senza comprare niente» e «Copia le fatture» prendeva il posto di «metti le fatture» (25/12/2026). Il taglio lo fa il codice.
_CLITICI = r"(?:mel[oaie]|mene|tel[oaie]|cel[oaie]|cene|gliel[oaie]|gliene|mi|ti|ci|vi|l[oaie]|gli|ne)?"
_FORTI = (r"metti|mett[ie]|rimetti|sposta|rinomina|crea|scrivi|riscrivi|aggiungi|cambia|modifica|correggi|sostituisci|converti|comprimi|estrai|scompatta|unisci|dividi|separa|smista|butta|elimina|cancella|togli|"
          r"svuota|prenota|iscrivi|inserisci|rinnova|annota|manda|rimanda|invia|inoltra|rispondi|disegna|colora|traduci|esporta|importa|attiva|disattiva|accendi|spegni|chiudi|affianca|riempi|apri|riapri|"
          r"trova|leggi|prendi|evidenzia|incolla|ripristina|recupera|disinstalla|avvia|abbassa|clicca|premi|scegli|torna|dimmi|dammi|mostrami|fammi|preparami|calcola|confronta|raggruppa|riassumi|salva|compila|"
          r"applica|rimuovi|nascondi|proteggi|disdici|annulla|completa|trascina|trascrivi|riordina|assegna|abbina|allinea|sottolinea|accorcia|allunga|capovolgi|raddrizza|individua|intitola|spedisci|fissa|verifica|"
          r"riproduci|genera|configura|scambia|inverti|sottrai|moltiplica|arrotonda|fan(?=ne)|falle?|fallo|fagli|usa(?=l[oaie]\b)")
_DEBOLI = (r"copia|stampa|registra|segna|carica|scarica|ritaglia|ridimensiona|imposta|fai|f[aà]['’]?|ordina|organizza|sistema|cerca|guarda|controlla|conta|somma|vai|seleziona|centra|gira|ruota|taglia|aggiorna|installa|"
           r"lancia|ferma|alza|spunta|accedi|entra|esci|blocca|programma|ricorda|avvisa|chiedi|chiama|telefona|condividi|pubblica|allega|duplica|archivia|filtra|elenca|prepara|firma|collega|di['’]|dig[lL]i|dille|numera|riduci|ingrandisci")
_ALTRE = (r"open|close|put|move|copy|rename|create|make|write|add|change|replace|save|print|convert|zip|extract|merge|split|delete|remove|book|register|fill|enter|send|upload|download|draw|export|turn|set|sort|find|look|read|check|"
          r"tell me|count|compare|show me|go to|take|search|sum|calculate|reply|"
          r"abre|cierra|pon|mueve|copia|renombra|crea|escribe|añade|cambia|guarda|imprime|convierte|comprime|une|borra|elimina|reserva|rellena|envía|manda|dibuja|busca|lee|dime|cuenta|calcula|"
          r"ouvre|ferme|mets|déplace|copie|renomme|crée|écris|ajoute|change|enregistre|imprime|convertis|fusionne|supprime|réserve|remplis|envoie|dessine|cherche|lis|dis[- ]moi|compte|calcule|"
          r"öffne|schließe|lege|leg|verschiebe|kopiere|benenne|erstelle|schreibe?|füge|ändere|speichere?|drucke?|lösche|buche|trage?|schicke?|sende|zeichne|suche|lies|sag(?:e)? mir|zähle|berechne|sortiere|"
          r"feche|coloque|mova|copie|renomeie|crie|escreva|adicione|mude|salve|imprima|apague|reserve|envie|desenhe|procure|leia|diga[- ]me|conte|calcule|abra")
_COMANDO = re.compile(rf"(?<![\w'’«-])(?<!\w\.)(?:(?P<forte>{_FORTI}){_CLITICI}|(?P<debole>{_DEBOLI}){_CLITICI}|(?P<altra>{_ALTRE}))(?![\w-]|['’]\w)", _I)
# «…; in Invitati scrivi un file»: dove, quando e a che condizione stanno col comando che viene dopo, non con quello di prima.
_DOVE_QUANDO = re.compile(r"(?:^|(?<=[;:\n!?])|(?<=\.)(?=\s))[ \t]*(?P<frase>[^,;.:!?\n]{1,70}|(?:se|quando|appena|dopo|prima|una\s+volta|if|when|once|after|wenn|falls|quand|si|cuando)\b[^,;.:!?\n]{1,70},)\Z|(?:(?<=,)|(?<![^\W_])(?=(?:e|ed|poi|and|then|und|dann|et|puis|y|luego)\s))[ \t]*(?P<posto>(?:(?:e|ed|poi|and|then|und|dann|et|puis|y|luego)[ \t]+)*"
                          r"(?:in|nel|nell[oae']|negli|nei|nelle|su|sul|sull[oae']|sui|sugli|a|al|all[oae']|ai|agli|per|con|col|da|dal|dall[oae']|dentro|sotto|sopra|accanto|se|quando|appena|prima|dopo|una\s+volta|"
                          r"on|at|for|with|from|if|when|after|before|once|auf|im|nach|wenn|mit|en|dans|sur|si|quand|avec|cuando|com|no|na|quando)(?![\w-])[^,;.:!?\n]{0,70})\Z", _I)
_CON_QUALCOSA = re.compile(r"\s+(?!(?:e|ed|o|poi|che|di|del\w*|and|or|of|then)\b)[^\W_]", _I)   # «nella cartella stampa e…» invece e' un nome
# Quello che ci puo' stare in mezzo fra la fine di una cosa e il comando dopo.
_LEGA = (r"(?:e|ed|poi|quindi|infine|dopo|allora|ora|adesso|intanto|inoltre|anche|per\s+favore|alla\s+fine|dopodich[eé]|subito|prima|ne|mi|me|ci|ti|puoi|devi|"
         r"and|then|finally|also|after\s+that|please|now|y|luego|después|también|por\s+último|et|puis|ensuite|enfin|und|dann|danach|bitte|e\s+depois|depois)")
_DOPO_UN_TAGLIO = re.compile(rf"(?:^|[.,;:!?\n)»”\"]|(?<![^\W_]){_LEGA})\s*(?:{_LEGA}[\s,]+)*$", _I)
_NON_COMANDA = re.compile(r"(?:(?<![^\W_])(?:il|lo|la|i|gli|le|un|uno|una|(?:de|a|da|ne|su)(?:l|llo|lla|i|gli|lle)|col|coi|quest[oaei]|quell[oaei]|quel|quei|ogni|qualche|(?:mi|tu|su)[oae]|nostr[oaie]|di|da|in|per|con|su|si|che|chi|cui|non|se|quando|the|a|an|of|to|not|my|your|this|that|every|el|los|las|der|die|das|les|des|os|as|um|uma|due|tre|\d+)|['’])\s*$", _I)
_VOCE = re.compile(r"(?m)^[ \t]*(?:[-•*–]|\d{1,2}[.)])[ \t]+(?=\S)")
# «Scrivi in lista.txt: compra il latte, chiama Anna»: dopo i due punti c'e' che cosa scrivere, non altre cose da fare.
_DETTA = re.compile(r"(?i)\b(?:scriv\w+|riscriv\w+|annota\w*|segna\w*|mand\w+|invia\w*|rispond\w+|aggiung\w+|dett[ao]|write|send|reply|add|type|escrib\w+|env[ií]\w+|écri\w+|envoi\w+|schreib\w*|schick\w*|escrev\w+)\b[^.;:\n]{0,120}:|\b(?:testo|messaggio|frase|text|message|texto|mensaje|texte|nachricht|mensagem)\s{0,2}:")
# «Crea un file con la lista delle cose da fare: chiama Anna, stampa il contratto e prenota il dentista»: anche quello e' il testo da scriverci (25/12/2026: ne faceva tre lavori). «Fai queste cose: …», «segui
# queste istruzioni: …» e «prepara la lista degli invitati: apri il foglio…» invece sono cose da fare.
_CI_SCRIVE = re.compile(r"(?i)\b(?:cre[aio]\w*|prepar\w+|realizz\w+|gener\w+|stampa\w*|disegna\w*|mett\w+|inseri\w+|impost\w+|compil\w+|appendi\w*|programma\w*|apri\w*|(?P<fai>fa['’]?|fai|fammi|facci|fanne|haz\w*|fais|mach\w*|faça)|"
                        r"create|make|prepare|print|draw|put|set|design|pon\w*|añad\w+|dibuj\w+|imprim\w+|crée\w*|prépar\w+|dessin\w+|mets|ajout\w+|erstell\w*|druck\w*|zeichn\w*|crie|desenh\w+|coloque|adicion\w+)(?![\w'’])")
_COSE_SCRITTE = re.compile(r"(?i)(?P<quale>\b(?:quest[aei]|quell[ae]|these|those|estas?|estos|ces|diese\w*|estes)\s+)?\b(?:promemoria|volantin[oi]|cartell[oi]|avvis[oi]|bigliett\w+|locandin[ae]|manifest[oi]|post[- ]?it|memo|checklist|scaletta|etichett[ae]|cose\s+da\s+fare|to[- ]?do|"
                           r"faccende|commissioni|compiti|impegni|mansioni|(?P<regole>regole|istruzioni|consigli|instructions|rules|instrucciones|reglas|consignes|règles|anleitung|regeln|instruções|regras)|"
                           r"reminders?|flyers?|leaflets?|posters?|signs?|notices?|sticky\s+notes?|errands|chores|recordatorios?|cartel(?:es)?|folletos?|lista\s+de\s+(?:tareas|tarefas)|tareas|recados|rappels?|affiches?|affichettes?|"
                           r"pense-bête|liste\s+de\s+tâches|tâches|erinnerung(?:en)?|aufgaben(?:liste)?|schild|plakat|zettel|aushang|einkaufsliste|lembretes?|tarefas|cartaz|folheto)(?![\w-])")
_SEGUENDO = re.compile(r"(?i)\b(?:segu\w+|esegu\w+|second[oi]|come\s+da|in\s+base\s+a\w*|rispettando|follow\w*|according|sigu\w+|suiv\w+|selon|befolg\w*|nach)\s*(?:\w+\s+){0,2}\Z")
_FAI_QUESTO = re.compile(r"(?i)\b(?:fai|fare|fa['’]?|fammi|esegui|svolgi|do|haz|fais|mach|faça)\s+(?:tutt[oe]\s+)?(?:quest[oaei]|quanto\s+segue|le\s+seguenti|cos[iì]|these|the\s+following|this|esto|estas|ceci|das|folgendes|isto|estas)\b[^.;:]{0,60}\Z")
_CON_SCRITTO = re.compile(r"(?i)\b(?:con\s+(?:su\s+|sopra\s+)?(?:la\s+)?scritt[oaie]|con\s+(?:sopra|dentro)|che\s+(?:dic[ae]|recit[ai]|contenga)|con\s+(?:l['’]|il\s+|la\s+|un['’]?\s*|una\s+|quest['’oaie]*\s*|(?:i|le)\s+(?:seguenti\s+)?)(?:lista|elenco|voci|righe|punti|"
                          r"parole|frasi|scritte)|that\s+says|saying|with\s+(?:this|the|these)\s+(?:list|lines|words|points)|que\s+diga|con\s+(?:esta|la)\s+lista|qui\s+dit|avec\s+cette\s+liste|auf\s+dem\s+steht|mit\s+(?:dieser|der)\s+liste|com\s+(?:esta|a)\s+lista)\s*\Z")


def _da_scrivere(prima: str) -> bool:
    """La frase che finisce coi due punti introduce un testo, non altre cose da fare."""
    if _CON_SCRITTO.search(prima):
        return True
    if _FAI_QUESTO.search(prima):
        return False
    for cosa in _COSE_SCRITTE.finditer(prima):
        verbo = next(iter(list(_CI_SCRIVE.finditer(prima, 0, cosa.start()))[-1:]), None)
        if verbo and not _SEGUENDO.search(prima[:cosa.start()]) and not (cosa["quale"] and (verbo["fai"] or cosa["regole"])):
            return True
    return False


_PER_OGNUNO = re.compile(r"(?i)\bper\s+(?:ogni|ognun\w|ciascun\w)\b[^.;:\n]{0,120}:|\bfor\s+each\b[^.;:\n]{0,120}:|\bpara\s+cada\b[^.;:\n]{0,120}:|\bpour\s+chaque\b[^.;:\n]{0,120}:|\bfür\s+jede\w*\b[^.;:\n]{0,120}:")
_MODIFICA = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:usa|lascia|tieni|evita|attent\w|attenzione|ricorda\w*\s+(?:che|di)|fai\s+(?:attenzione|in\s+modo|così|cosi)|use|keep|leave|make\s+sure|be\s+careful)\b")


_IN_RIGA = re.compile(r"(?<![\w.,«“\"'’-])(\d{1,2})[.)][ \t]+(?=\S)")


def _numeri_in_riga(testo: str) -> list[int]:
    """«…: 1. rinomina le foto 2. mettile in un album 3. …», tutto di fila: contano solo se partono da 1 e vanno in ordine. «Nella cartella 2. Poi…» resta com'e'."""
    trovati: list[int] = []
    for m in _IN_RIGA.finditer(testo):
        if int(m[1]) == len(trovati) + 1:
            trovati.append(m.start())
    return trovati if len(trovati) > 1 else []


# «La rata fissa di Rossi», «la lista completa degli imperatori», «per data di ultima modifica», «le nuove leggi sul lavoro»: sono anche nomi e aggettivi. Attaccate alla parola di prima
# comandano solo se dopo c'e' la cosa: «completa il modulo».
_ANCHE_ALTRO = re.compile(r"(?i)(?:fissa|completa|attiva|verifica|modifica|premi|leggi|importa)")
_LA_COSA_DOPO = re.compile(r"(?i)\s{1,3}(?:(?:il|lo|la|i|gli|le|un|uno|una|quest[oaie]|quell[oaie]|quel|quei|quegli|tutt[oaie]|ogni|due|tre|\d+|bluetooth|wi-?fi)\b|(?:l|un|quest|quell)['’]|[«\"“])")
_E_UN_NOME = re.compile(r"(?i)\s{1,3}(?:di|del|dello|della|dei|degli|delle)\s+(?!nuovo\b|(?:non\s+)?\w+(?:[aei]re|r[lcmtv][oaie]|rsi)\b)")
_ABITUDINE = re.compile(r"(?i)\s{1,3}(?:sempre|spesso|mai|di\s+solito)\b")   # «il mio capo manda sempre il materiale il lunedi'»
_PAROLE_ITALIANE = re.compile(r"(?i)(?<![\w'’])(?:il|gli|dello|della|delle|degli|dei|nel|nello|nella|nei|nelle|negli|sul|sullo|sulla|sui|sulle|sugli|di|che|poi|dal|dalla|dai|dalle|è|ed|ogni|quest[oaie]|quell[oaie]|tutt[ie]|alla|alle|agli|ai|sono|ho)(?!\w)")
_PAROLE_DI_ALTRI = re.compile(r"(?i)(?<![\w'’])(?:the|and|of|to|my|it|them|then|with|from|into|this|that|for|all|el|los|las|y|luego|después|esta|este|en|les|des|et|puis|dans|du|une|au|aux|mon|mes|und|der|die|das|den|dem|ein|eine|dann|mit|von|zu|auf|im|meine?|"
                              r"os|as|em|uma|um|não|depois|na|com|meus?|minhas?)(?!\w)")


def _italiano(testo: str) -> bool:
    """In una richiesta italiana «Conte» e «Salve» non sono i comandi portoghesi «conta» e «salva»."""
    testo = fine_sito.senza(testo)
    return len(_PAROLE_ITALIANE.findall(testo)) > len(_PAROLE_DI_ALTRI.findall(testo))


# «I file spostati ieri», «ognuno li ha chiamati come gli pareva»: raccontano. Un ordine con «ti» ha davanti un taglio e dopo la cosa: «annotati il numero», «collegati al sito» (31/12/2026)
_RACCONTATO = re.compile(r"(?i)\w+ati")
_DOVE_VA = re.compile(r"(?i)\s{1,3}(?:(?:a|al|allo|alla|ai|agli|alle|in|nel|nello|nella|nei|nelle|su|sul|sullo|sulla|con)\s|(?:all|nell|sull)['’])")


_TANTO_FA = re.compile(r"(?i)\b(?:ann[oi]|mes[ei]|giorn[oi]|settiman[ae]|or[ae]|minut[oi]|second[oi]|decenni|secoli|tempo|poco)\s{1,3}$")   # «una fattura di due anni fa»


# «Se i mobili li sposta lui o tocca a noi», «quanti giorni ci mette»: racconta che cosa fa un altro. Una tabella sola diventava quattro tappe, e l'ultima rifaceva il PDF in disordine (1/1/2027)
_LO_FA_UN_ALTRO = re.compile(r"(?i)(?:sposta|porta|manda|paga|prepara|compila|stampa|firma|controlla|ordina|cambia|salva|carica|scarica|chiama|mette|prende|chiude)")
_DI_LUI = re.compile(r"(?i)(?<![^\W_])(?:li|(?<!\ba\s)(?<!con\s)(?<!per\s)(?<!da\s)(?<!di\s)(?:lui|lei)|(?:ce|me|te|se|ve)\s(?:l[oaie]|ne))\s+$")
_CI_METTE = re.compile(r"(?i)(?<![^\W_])(?:ci|si|mi)\s+$")


def _comandi(testo: str, italiano: bool | None = None):
    """Dove comincia ogni cosa da fare. «La stampa», «in download», «non cancellare» non lo sono."""
    italiano = _italiano(testo) if italiano is None else italiano
    for m in _COMANDO.finditer(testo):
        if m["altra"] and italiano or _NON_COMANDA.search(testo[max(0, m.start() - 14):m.start()]):
            continue
        dopo = testo[m.end():m.end() + 40]
        if _LO_FA_UN_ALTRO.fullmatch(m[0]) and (_DI_LUI.search(davanti := testo[max(0, m.start() - 14):m.start()]) or m[0].lower() == "mette" and _CI_METTE.search(davanti)):
            continue
        if m[0].lower() == "importa" and re.search(r"(?i)\b(?:mi|ti|ci|vi|gli|le|non|che|poco)\s{1,3}\Z", testo[max(0, m.start() - 14):m.start()]):   # «non mi importa se…» (2/1/2027)
            continue
        if m[0].lower() == "fa" and _TANTO_FA.search(testo[max(0, m.start() - 14):m.start()]):
            continue
        if _RACCONTATO.fullmatch(m[0]) and not ((_LA_COSA_DOPO.match(dopo) or _DOVE_VA.match(dopo)) and _DOPO_UN_TAGLIO.search(testo[max(0, m.start() - 40):m.start()])):
            continue
        if _ABITUDINE.match(dopo) or _ANCHE_ALTRO.fullmatch(m[0]) and (
                _E_UN_NOME.match(dopo) or not _LA_COSA_DOPO.match(dopo) and not _DOPO_UN_TAGLIO.search(testo[max(0, m.start() - 40):m.start()])):
            continue
        yield m


_I_DUE_PUNTI = re.compile(r"(?<![^.;:\n!?])[^.;:\n!?]{8,220}:(?=\s)")
_FINE_DEL_TESTO = re.compile(r"\n\s*\n|[.;](?=\s|$)|\n(?!\s*(?:[-•*–]|\d{1,2}[.)])\s)|$")


def _coperto(testo: str) -> str:
    """Il testo della stessa lunghezza, con al posto di quello che non comanda (le frasi tra virgolette, che cosa c'e' da scrivere, il giro di un «per ognuno: …») dei segni qualunque."""
    def via(m) -> str:
        return m[0][0] + "\x01" * (len(m[0]) - 2) + m[0][-1]
    testo = re.sub(r"«[^«»]{1,2000}»|“[^“”]{1,2000}”|\"[^\"\n]{1,2000}\"|(?<!\w)'[^'\n]{2,300}'(?!\w)", via, testo)
    for come in (_DETTA, _I_DUE_PUNTI, _PER_OGNUNO):
        inizio = 0
        while m := come.search(testo, inizio):
            if come is _I_DUE_PUNTI and not _da_scrivere(m[0][:-1]):
                inizio = m.end()
                continue
            fine = _FINE_DEL_TESTO.search(testo, m.end())
            dentro = testo[m.end():fine.start()]
            testo = testo[:m.end()] + re.sub(r"[^\n]", "\x01", dentro) + testo[fine.start():] if not _VOCE.search(dentro) or come is not _PER_OGNUNO else testo
            inizio = max(fine.start(), m.end())
            if inizio >= len(testo):
                break
    return testo


# «Mi serve il codice del cancello, sta in una fattura di due anni fa. Trovalo e dimmi…»: chiedere una cosa e dire di trovarla e' un lavoro solo (26/12/2026)
_TROVALO = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:(?:trov|cerc|recuper|prend|apr|guard|legg)[aei](?:me)?l[oaie]\b|(?:find|look\s+for|get|open)\s+(?:it|them)\b|b[uú]scal[oa]s?\b|encu[eé]ntral[oa]s?\b|(?:cherche|trouve|prends)[- ]l(?:e|a|es)\b|(?:such|find)\w*\s+(?:ihn|sie|es)\b|(?:procure|encontre)[- ][oa]s?\b)")


def pezzi(chiesto: str) -> list[str]:
    """La richiesta tagliata dove comincia un'altra cosa da fare. Rimessi in fila danno la richiesta com'era: niente si perde e niente si aggiunge."""
    testo, it = _coperto(chiesto), _italiano(chiesto)
    tagli = {m.start() for m in _VOCE.finditer(testo)} | set(_numeri_in_riga(testo))
    for m in _comandi(testo, it):
        da = max(0, m.start() - _QUANTO_PRIMA)   # quello che conta sta li' vicino: guardare ogni volta dall'inizio, in un testo lungo, costava quasi un secondo
        prima = testo[da:m.start()]
        if m["forte"] or _DOPO_UN_TAGLIO.search(prima) or _CON_QUALCOSA.match(testo, m.end()) and (dove := _DOVE_QUANDO.search(prima.rstrip(" \t"))) and dove["posto"]:   # «…, nel gestionale segna pagata la 118»
            dove = _INIZIO_LEGA.search(prima)
            inizio = dove.start() if dove else m.start() - da
            davanti = _DOVE_QUANDO.search(prima.rstrip(" \t")) if inizio and not dove else None
            if davanti and davanti[0].strip() and not any(_comandi(davanti[0], it)) and "\x01" not in davanti[0]:
                inizio = davanti.start()
            elif _COL_PRONOME.search(m[0]) and not re.search(r"[.,;:!?\n]\s*$", prima):
                inizio = _dalla_cosa(prima, inizio, it)
            tagli.add(da + _dalla_frase(prima, inizio, bool(da), testo[m.start():m.start() + 60], it))
    punti = sorted(t for t in tagli if chiesto[:t].strip())
    fette = [chiesto[a:b] for a, b in zip([0, *punti], [*punti, len(chiesto)])]
    uniti: list[str] = []
    for fetta in fette:   # un pezzo senza niente da fare sta con quello di prima (o con quello dopo, se e' l'inizio)
        if uniti and (_MODIFICA.match(fetta) or not _parla(uniti[-1], it) or _TROVALO.match(fetta) and not _VOCE.match(uniti[-1].lstrip("\n")) and not any(_comandi(_coperto(uniti[-1]), it))):
            uniti[-1] += fetta
        else:
            uniti.append(fetta)
    return uniti


# «Poi, sempre dentro Attestati, fammi un foglio Excel»: tagliata a «fammi», la cartella restava alla tappa di prima, e il foglio finiva nei Documenti (26/12/2026)
_FINE_FRASE = re.compile(r"[;:!?\n]|(?P<prima>(?<![^\W_])[^\W\d_]{1,6})?\.(?=\s)")
_ABBREVIATA = re.compile(r"(?i)(?:\w|sigg?|sigra|ssa|dott|dr|avv|ing|geom|rag|arch|prof|spett|egr|gent|art|pag|tel|cell|cod|int|num|nr|rif|es|mrs?|ms|vs)")
_POI = re.compile(r"(?i)(?<=,)\s*(?:e\s+|and\s+)?(?:poi|infine|quindi|dopodich[eé]|alla\s+fine|then|finally|after\s+that|luego|después|puis|ensuite|enfin|dann|danach|depois)(?=[\s,])")


_COMINCIA_DA_POI = re.compile(r"(?i)[\s,;]{0,40}+(?:(?:e|ed|and)\s{1,40}+)?(?:poi|infine|quindi|dopodich[eé]|alla\s+fine|then|finally|after\s+that|luego|después|puis|ensuite|enfin|dann|danach|depois)(?=[\s,])")


def _dalla_frase(prima: str, inizio: int, non_dall_inizio: bool, comando: str, italiano: bool | None = None) -> int:
    """Se nella frase, davanti a questo comando, non ce n'e' un altro, quello che c'e' scritto prima (dove, di che cosa si parla) sta con lui. «Poi, se ti va, dimmi…» no: dimmi sta con quello che ha fatto."""
    da = next((f.end() for f in reversed(list(_FINE_FRASE.finditer(prima))) if f.end() <= inizio and not (f["prima"] and _ABBREVIATA.fullmatch(f["prima"]))), None)
    if da is None and non_dall_inizio:
        return inizio
    davanti = prima[da or 0:inizio]
    if not davanti.strip() or _MODIFICA.match(davanti) or _CON_PRIMA.match(comando) or "\x01" in _TRA_VIRGOLETTE.sub("", davanti):
        return inizio
    if ultimo := next(iter(list(_comandi(davanti, italiano))[-1:]), None):   # «prepara la fattura, poi, sempre nella cartella Fatture, fanne una copia»: la cosa dopo comincia da «poi»
        poi = next(iter(list(_POI.finditer(davanti, ultimo.end()))[-1:]), None)
        return (da or 0) + poi.start() if poi else inizio
    return inizio if _COMINCIA_DA_POI.match(prima[inizio:]) else da or 0


_TRA_VIRGOLETTE = re.compile(r"[«“\"'][\x01]{1,80}[»”\"']")


# Dettata a voce, senza virgole: «i pdf in download spostali in documenti quelli doppi buttali poi le foto dividile per mese». La cosa sta davanti al suo comando.
_COL_PRONOME = re.compile(r"(?i)(?:(?<!g)l[oaie]|glieli|gliele|glielo|gliela)$")
_LA_COSA = re.compile(r"(?i)(?<![\w'’])(?:tutt[ei]\s+)?(?:i|gli|le|il|lo|la|quell[oaie]|quest[oaie])\s+(?=\w)|(?<![\w'’])l['’](?=\w)")
_CON_PREPOSIZIONE = re.compile(r"(?i)(?<![^\W_])(?:di|a|da|in|con|su|per|tra|fra|sopra|sotto|dentro|dopo|prima|verso|senza|e|ed|o|che|come)\s+$")


def _dalla_cosa(prima: str, inizio: int, italiano: bool | None = None) -> int:
    ultimo = next(iter(list(_comandi(prima[:inizio], italiano))[-1:]), None)
    da = ultimo.end() if ultimo else 0
    cose = [c for c in _LA_COSA.finditer(prima, da, inizio) if not _CON_PREPOSIZIONE.search(prima[da:c.start()])]
    if not cose or ultimo and not _COL_PRONOME.search(ultimo[0]) and not prima[da:cose[-1].start()].strip():
        return inizio   # «prendi le foto mettile…»: le foto sono quelle da prendere
    qui = cose[-1].start()
    lega = _INIZIO_LEGA.search(prima[:qui])
    return lega.start() if lega else qui


_INIZIO_LEGA = re.compile(rf"(?:(?<![^\W_]){_LEGA}[\s,]+)+$", _I)


# «Devo averlo cancellato senza accorgermene» racconta che cos'e' successo, non che cosa fare: diventava una tappa, e le altre due rifacevano la stessa cosa (26/12/2026).
_VUOLE = re.compile(r"(?i)\b(?:ho\s+bisogno|mi\s+serv\w+|vorrei|voglio|dev[eio]\w*(?!\s+(?:aver\w*|essers[ei])\s+(?!pront)\w+(?:[aiu]t|[rnlts]t|s)[oaie]\b)|dovresti|bisogna|va(?:nno)?\s+(?:in|nell?\w*|mess\w+|su\w*)|i\s+need|i\s+want|should|must|quiero|necesito|je\s+veux|j['’]ai\s+besoin|ich\s+(?:brauche|möchte|will)|soll\w*|preciso|quero)\b")


# «I file hanno nomi che non dicono niente, bisogna aprirli»: dice com'e' fatto il lavoro, non e' un lavoro. Da sola costava undici domande a vuoto, e la tappa dopo si trovava i file gia' spostati (AI vera, 27/12/2026)
_COME_SI_GUARDA = re.compile(r"(?i)\b(?:bisogna|bisogner[aà]|(?:li|le|lo|la)?\s?dev[ei]|devono|va(?:nno)?|tocca|serve)\s+(?:proprio\s+|per\s+forza\s+)?(?:aprir|legger|guardar|controllar|sfogliar)(?:l[oaie]|e|ci\s+dentro)\b")


def _parla(fetta: str, italiano: bool | None = None) -> bool:
    """Dentro c'e' almeno una cosa da fare, o una voce di un elenco."""
    return bool(_VOCE.match(fetta.lstrip("\n")) or _PER_OGNUNO.search(fetta) or any(_comandi(_coperto(fetta), italiano)) or len(fetta) > 60 and _VUOLE.search(_COME_SI_GUARDA.sub(" ", fetta)))


# Quello che non e' una tappa da solo. Aprire e prendere stanno con quello che si fa dopo; salvare, chiudere, dare il nome e dire com'e' andata stanno con quello che si e' fatto prima.
_CON_DOPO = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:(?:ri)?apri|vai|entra|prendi|cerca|trova|accedi|avvia|lancia|leggi|guarda|open|go\s+to|take|find|look|read|abre|busca|lee|öffne|suche|lies|ouvre|cherche|lis|abra|procure|leia){_CLITICI}(?![\w-])")
_CON_PRIMA = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:salva|chiudi|dimmi|dammi|mostrami|fammi\s+(?:sapere|vedere)|avvisa|notifica(?=mi)|conferma|premi|clicca|chiama|dille|digli|di['’]|(?:guarda|controlla|verifica)\s+(?:se|che)|save|close|tell\s+me|show\s+me|press|dime|cierra|speicher\w*|schließe|sag\w*\s+mir|enregistre|ferme|dis[- ]moi|salve|feche|diga[- ]me){_CLITICI}(?![\w-])")
_RISPOSTA = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:dimmi|dammi|mostrami|fammi\s+(?:sapere|vedere)|tell\s+me|show\s+me|dime|sag\w*\s+mir|dis[- ]moi|diga[- ]me)(?![\w-])")
_IN_FONDO = re.compile(r"(?i)\b(?:chiudi|close|ferme|schließe|cierra|feche)\s+(?:tutt|everything|all\b|tout|alles|todo|tudo)")


# Ritoccare un documento appena aperto o appena scritto e' ancora lo stesso lavoro: «apri verbale.docx, cambia la data, togli il punto 4, salva come…».
_UN_DOCUMENTO = re.compile(r"(?i)\.(?:docx?|xlsx?|pptx?|odt|ods|csv|txt|rtf)\b|\b(?:document|fogli[oa]\b|letter[ae]\b|contratt|modell[oi]\b|verbal|presentazion|tabell|preventiv|disegn|\bpaint\b|dipin|spreadsheet|\bsheet|\btable|drawing|dokument|tabelle|tableau|hoja|planilha)")
_RITOCCA = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:cambia|modifica|correggi|sostituisci|togli|metti|mett[ie]|aggiungi|evidenzia|sottolinea|centra|colora|riempi|inserisci|cancella|allinea|riordina|ordina|numera|scrivi|"
                      rf"fa(?:i|cci)?\s+(?:il|la|i|le|un)\s+(?:total|somm|cont|medi)\w*|change|replace|add|remove|fix|highlight|color|sort|ändere|ersetze|füge|ajoute|change|remplace|cambia|añade|quita|mude|adicione){_CLITICI}(?![\w-])")
# «Fammi un foglio Excel coi preventivi validi. Poi scrivimi la lettera in Word per la ditta che costa meno»: non e' un ritocco al foglio, e' un altro documento (31/12/2026)
_UN_ALTRO_FOGLIO = re.compile(rf"(?i)^[\s,.;:]{{0,9}}+(?:{_LEGA}[\s,]{{1,5}}+){{0,4}}(?:scrivi|write){_CLITICI}\s{{1,3}}(?:anche\s{{1,3}}|pure\s{{1,3}}|me\s{{1,3}})?(?:la|un[ao]?|il|le|due|an?|the)\s{{0,2}}['’]?\s{{0,2}}(?:\w{{1,30}}\s{{1,3}})?(?P<d>letter|e?-?mail\b|messaggio|relazion|riassunt|avvis|bigliett|presentazion|verbal|disdett|circolar|invit|comunicat|report|summary|message)")
_DA_UN_ALTRA_PARTE = re.compile(r"(?i)\b(?:cartell|desktop|scrivania|calendari|carrell|sfond|gestional|programma\b|sito\b|promemori|posta\b|mail\b|whatsapp|messaggi|volume|luminosit|un(?:o|a)?\s+(?:altr[oa]|nuov[oa])|folder|calendar|cart\b|wallpaper|settings)")
# «Crea una lista con: - latte - pane»: le righe sono un documento solo. «Nel gestionale inserisci questi clienti: - Anna - Ugo»: una per una.
_IN_UNO = re.compile(r"(?i)\b(?:scriv|document|list[ae]\b|elenc|fogli|file\b|tabell|messaggi|e?-?mail\b|not[ae]\b|appunt|presentazion|letter|cartell|write|list\b|sheet|table|folder|message|schreib|liste\b|écri|escrib|escrev)")
_VALE_SEMPRE = re.compile(r"(?i)^\W*(?:non|senza|niente|mi\s+raccomando|attent[oa]|attenzione|ricorda(?:ti)?\s+(?:che|di)|importante|(?:gli\s+)?originali|do\s+not|don['’]t|never|without|make\s+sure|no\s+|sin\s+|ne\s+|sans\s+|nicht|kein\w*|ohne|não|sem)\b")


# «Scarica il modulo e mettilo nei Documenti», «convertila e metti il risultato sul desktop», «se c'è già, sostituiscilo»: dove va quello che ha appena fatto, e a che condizione.
_FA_USCIRE = re.compile(r"(?i)^(?:crea|convert|scaric|unisc|estra|scompatta|esport|scrivi(?:mi|gli|le)\b|fan?(?:i|ne|mmi|lo|la)\b|prepara|disegn|traduc|riassum|copi|stamp|download|make|create|export|merge|extract|descarg|convier|erstell|télécharg|baix|cr[ée])")
_DOVE_LO_METTE = re.compile(r"(?i)^(?:(?:mett|salv|port|lasci|spost|copi)[ai]?(?:l[oaie]|mel[oaie])\b|(?:mett|spost|copi|salv|aggiung|inserisc)[ai]ci\b|(?:metti|salva|sposta|lascia)\s+(?:tutto|(?:il|la|i|le)\s+(?:risultat|file|foto|cop|pdf|zip|documento)\w*)\b|(?:put|save)\s+(?:it|them|the\s+result)\b|gu[aá]rdal[oa]|ponl[oa])")
_A_CONDIZIONE = re.compile(r"(?i)^(?:se|ma\s+se)\s+(?:(?:non\s+)?(?:c['’]|ce\s+n['’])[eè]['’]?|(?:non\s+)?(?:ci\s+sono|ce\s+ne\s+sono|esist\w+|serve|bast\w+|riesc\w+|trov\w+)|gi[aà]|no\b|manca)|^(?:altrimenti|se\s+no|sennò|otherwise|if\s+(?:it|there|they|not|you\s+can['’]t)|falls|sonst|sinon|s['’]il|si\s+(?:ya|no)\b|se\s+(?:já|não))")


# «Se di qualcuno non si trova, scrivi che non si sa»: dice come fare la cosa di prima, non e' un altro lavoro. «Se piove scrivi a Marta che non andiamo» invece si'.
_SE_MANCA = re.compile(r"(?i)^(?:ma\s+)?(?:se|dove|quando|if|where|si|wenn|falls)\s[^,;:.\n]{1,90}(?:,\s*|\s)(?:(?:scriv|mett|segn)[aei](?:ci|l[oaie])?\s+(?:che|solo|soltanto|un\s+(?:trattin|punto)\w*|zero|0\b|«|\"|“|come)|lascia(?:l[oaie]|ci)?\b|salta(?:l[oaie])?\b|"
                       r"write\s+(?:that|only|\"|“)|leave\s+(?:it|them|the)\b|skip\b|escribe\s+que\b|d[eé]jal[oa]s?\b|écris\s+(?:que|qu['’])|laisse\b|schreib\w*,?\s+dass\b|lass\b|escreva\s+que\b|deixe\b)")


# «Firma Tiziana Leoni, agenzia…» dice come finisce la lettera appena chiesta; «firma il contratto» e' un'altra cosa.
_LA_FIRMA = re.compile(r"^(?:[Ff]irma(?:l[oaei]|ti)?|[Ff]irmato)(?:\s*:)?\s+(?:(?:come|con|a\s+nome(?:\s+di)?|per|da\s+parte\s+di)\s+(?!il\s|la\s|lo\s|i\s|le\s|gli\s)|(?=[A-ZÀ-Ý][a-zà-ÿ])|"
                       r"(?:il|la|lo|l['’])\s*(?=(?!contratt|document|modul|pdf|file|fogli|letter|ricevut|preventiv|verbal|fattur|deleg|copi|cart|ordin|bozz|liberatori|iscrizion|domand|petizion|registr|consens|richiest|autorizz|dichiaraz|informativ|adesion|polizz|mandat|procur|accord|convenz|rinnov|disdett|quietanz|bolla|sched|certificat|proposta|offerta)[a-zà-ÿ]{3,20}\s+[A-ZÀ-Ý][a-zà-ÿ]))(?![^\n.!?]{0,40}:\s)")   # «firma la maestra Ines»

_NON_IMPORTA = re.compile(r"(?i)non\s(?:mi|ci)\s(?:importa|interessa|dispiace|preoccupa|cambia)\b")
# «Mi dici da chi compro che cosa? Scrivimelo nel foglio, pezzo per pezzo», «i commenti però scrivimeli qui»: e' la stessa cosa, detta dove va (2/1/2027: in tre tappe, e l'ultima non trovava piu' il conto). «Scrivilo a Marta» e' un messaggio.
_SCRIVIMELO_ = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,]){{0,12}}(?P<che>(?:(?:il|lo|la|i|gli|le)\s|l['’])[^,.;:!?\n]{{1,50}}?\s(?P<pero>(?:per[oò]|invece)\s)?)?(?P<v>(?:scriv|segn|riport|elenc|mett)[ia]mel[oaie]|(?:scriv|segn|riport)[ia]l[oaie])\b(?!\s+(?:a|ad)\s+(?!mano|parte|fianco|lato|destra|sinistra|penna)|\s+(?:al|alla|allo|all['’]|ai|agli|alle)\s?(?!posto|fianco|lato|inizio|fine|destra|interno))")
_NEL_CANALE = re.compile(r"(?i)\b(?:whats\s?app|telegram|messenger|instagram|(?:per|via|in(?:\sun[ao']?)?|con|su|tramite)\s?(?:e-?)?mail|sms|per\sposta|messaggi[oa]?)\b")
_E_ADESSO_COSA = re.compile(r"(?i)\s(?P<prima>[a-zà-ÿ]+)\s(?:(?:la|il|lo|le|gli|i)\s|l['’])[a-zà-ÿ]{4,}")   # «scrivila in un Word nuovo la lettera di disdetta»: e' un'altra cosa
_CON_L_ARTICOLO = frozenset("con sotto sopra per tra fra dopo prima entro verso presso secondo senza durante contro e o che dove davanti dietro accanto come quando mentre tutto tutta tutti tutte anche solo".split())


def _scrivimelo(detta: str) -> bool:
    """La fine della domanda di prima, e non un lavoro suo: «scrivimelo su WhatsApp», «segnala le righe doppie» e «la lettera di disdetta scrivila in un Word nuovo» stanno per conto loro (2/1/2027)."""
    m = _SCRIVIMELO_.match(detta)
    if not m or not m["che"] and m["v"].lower() == "segnala":   # segnalare
        return False
    resto = detta[m.end():][:200]
    if _NEL_CANALE.search(resto) or m["che"] and not m["pero"] and not re.match(r"(?i)\s+(?:qui|in\s+chat|nella\s+risposta|li|lì|accanto|a\s+(?:parte|fianco|lato)|sotto|in\s+(?:fondo|cima))\b", resto):
        return False
    return not any(x["prima"].lower() not in _CON_L_ARTICOLO for x in _E_ADESSO_COSA.finditer(resto.split(",")[0].split(".")[0].split(":")[0]))


_DA_FIRMARE = re.compile(r"(?i)\b(?:scriv|prepar|fammi|fai|crea|butta)\w*\b[^.!?\n]{0,60}?\b(?:avvis|cartell[oi]\b|letter|comunica|invit|messaggi|mail\b|circolar|volantin|bigliett|annunc|richiest|disdett|discors|rispost)")


_IL_PRONOME = re.compile(r"(?i)(?!salva|chiudi)\w{3,}(?<!g)l[oaie]\b")


# «Per primo metti quello che costa meno», «in cima metti il titolo»: dice com'e' fatta la tabella appena chiesta. «In cima, al posto di Caro Pietro, mettici Gentile dottor Salani»: la lettera (1/1/2027: in tre tappe, e la prima aggiungeva in fondo proprio questa frase)
_PER_PRIMO = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,]){{0,12}}(?:(?:per\s+(?:prim|ultim)[oaie]|in\s+(?:cima|alto|testa|fondo|prima\s+riga)|all['’]inizio|alla\s+fine)\s{{0,20}}+(?:,\s{{0,20}}+)?(?:(?:al\s+posto|invece)\s+d[^,.;:\n]{{1,80}},?\s{{0,20}}+)?|(?:al\s+posto|invece)\s+d[^,.;:\n]{{1,80}},?\s{{0,20}}+)"
                        r"(?:(?:ci|mi)\s+)?(?:mett|scriv)(?:i|ici|imi)\b")


def _dal_comando(fetta: str, italiano: bool | None = None) -> str:
    """«Su scarpe.test trova le più economiche»: il pezzo letto dal suo comando. Davanti c'e' solo dove."""
    primo = next(iter(_comandi(_coperto(fetta), italiano)), None)
    return fetta[primo.start():] if primo and primo.start() <= 120 else fetta


def raggruppa(fette: list[str]) -> list[list[int]]:
    """Quali pezzi fanno una tappa sola."""
    gruppi: list[list[int]] = []
    it = _italiano("".join(fette))
    aperto = documento = in_uno = False   # aperto: l'ultimo gruppo aspetta quello che si fa dopo («apri il file…»); documento: ci si puo' ancora ritoccare; in_uno: le righe dell'elenco vanno insieme
    for k, fetta in enumerate(fette):
        voce = bool(_VOCE.match(fetta.lstrip("\n")))
        comando, detta = _dal_comando(fetta, it), _a_posto(fetta)
        con_prima = bool(_CON_PRIMA.match(fetta)) and not _IN_FONDO.search(fetta) or bool(k and not voce and (
            _A_CONDIZIONE.match(detta) or _SE_MANCA.match(detta) or _scrivimelo(detta) or _NON_IMPORTA.match(detta) or (documento or gruppi and _DA_FIRMARE.search(fette[gruppi[-1][0]])) and not fetta.rstrip().endswith(":") and _LA_FIRMA.match(detta)
            or _DOVE_LO_METTE.match(detta) and (any(_FA_USCIRE.match(_dal_comando(fette[j], it)) for j in (gruppi[-1] if _IL_PRONOME.match(detta) else [k - 1])) or _VUOLE.search(fette[k - 1]))))
        ritocco = documento and bool(_RITOCCA.match(fetta) or _PER_PRIMO.match(fetta)) and not _DA_UN_ALTRA_PARTE.search(fetta) and not ((altro := _UN_ALTRO_FOGLIO.match(fetta)) and altro["d"].lower()[:5] not in "".join(fette[j] for j in gruppi[-1]).lower())
        if len(gruppi) > 1 and _SALVA.match(fetta) and _IL_PRONOME.match(_dal_comando(fette[gruppi[-1][0]], it)) and not any(_SALVA.match(fette[j]) for j in gruppi[-2]):
            gruppi[-2:] = [[*gruppi[-2], *gruppi[-1]]]   # «inserisci il cliente…, iscrivilo alla newsletter, e salva»: e' lo stesso modulo
        if gruppi and (in_uno if voce else aperto or con_prima or ritocco):
            gruppi[-1].append(k)
        else:
            gruppi.append([k])
            documento = False
        prossima_voce = k + 1 < len(fette) and bool(_VOCE.match(fette[k + 1].lstrip("\n")))
        if prossima_voce and not voce:
            in_uno = bool(_IN_UNO.search(fetta))
        aperto = not voce and (bool(_CON_DOPO.match(fetta) or _CON_DOPO.match(comando)) and not con_prima or aperto and con_prima and not _RISPOSTA.match(fetta) and not _scrivimelo(detta) or fetta.rstrip().endswith(":") and not prossima_voce)
        documento = (documento or bool(_UN_DOCUMENTO.search(fetta))) and not _SALVA.match(fetta)
    return gruppi


_SALVA = re.compile(rf"(?i)^(?:[\s,.;:]|{_LEGA}[\s,])*(?:salva|chiudi|save|close|speicher\w*|schließe|enregistre|ferme|guarda|cierra|salve|feche){_CLITICI}(?![\w-])")


def dividi(chiesto) -> list[str]:
    """Le tappe, con le parole dell'utente. [] = e' una richiesta corta, e si lavora come sempre. Una riga di un elenco da sola si porta davanti la frase che la introduce («Nel gestionale
    inserisci questi clienti:»)."""
    chiesto = re.split(r"\n\n\[(?=[A-ZÀ-Ý])", chiesto)[0] if isinstance(chiesto, str) else ""   # sotto ci sono le note dell'app: la foto descritta, il manuale
    if not 40 <= len(chiesto.strip()) <= 6000:
        return []
    fette = pezzi(chiesto)
    gruppi = raggruppa(fette)
    if len(gruppi) < MINIMO:
        return []
    voci = [bool(_VOCE.match(fette[g[0]].lstrip("\n"))) for g in gruppi]
    insieme = 1
    while sum(voci) and len(gruppi) - sum(voci) + -(-sum(voci) // insieme) > MASSIMO:   # quaranta clienti: qualche riga per tappa
        insieme += 1
    if insieme > 1:
        stretti: list[list[int]] = []
        for g, voce, prima in zip(gruppi, voci, [False, *voci]):
            if voce and prima and quante < insieme:
                stretti[-1] = [*stretti[-1], *g]
                quante += 1
            else:
                stretti.append(list(g))
                quante = 1
        gruppi = stretti
    if len(gruppi) > MASSIMO:
        return []
    fatte, testa = [], ""
    for n, g in enumerate(gruppi):
        testo = "".join(fette[k] for k in g)
        if not _VOCE.match(fette[g[0]].lstrip("\n")):
            testa = testo if n + 1 < len(gruppi) and _VOCE.match(fette[gruppi[n + 1][0]].lstrip("\n")) else ""
            if testa and testa.rstrip().endswith(":"):
                continue   # «Nel gestionale inserisci questi clienti:» da sola non e' una cosa da fare: va davanti a ogni riga
        elif testa and not _COMANDO.match(_VOCE.sub("", fette[g[0]].lstrip("\n"), count=1).lstrip()):
            testo = testa.rstrip() + "\n" + testo.strip("\n")
        fatte.append(_a_posto(testo))
    return fatte if len(fatte) >= MINIMO else []


def vale_sempre(chiesto: str) -> str:
    """«Non toccare gli originali», «senza comprare niente»: detto in fondo, vale per tutte le tappe."""
    frasi = [f.strip() for f in re.split(r"(?<=[.;!])\s+|\n", _senza_voci(chiesto)) if f.strip()]
    return " ".join(f for f in frasi if len(f) <= 200 and _VALE_SEMPRE.match(f))[:400]


def _senza_voci(testo: str) -> str:
    return "\n".join(r for r in testo.split("\n") if not _VOCE.match(r))


def _a_posto(testo: str) -> str:
    """Senza la congiunzione davanti e la virgola in fondo: si legge come una richiesta."""
    testo = re.sub(r"[ \t]+", " ", testo).strip().rstrip(",;: ").strip()
    if (inizio := re.match(r"([^:\n]{1,80}):\s*(?=(?:[-•*–]|\d{1,2}[.)])[ \t]+\S)", testo)) and not any(_comandi(inizio[1])):   # «Ho tre cose da fare: 1. …»
        testo = testo[inizio.end():]
    testo = _VOCE.sub("", testo, count=1).strip() if len(_VOCE.findall(testo)) == 1 and _VOCE.match(testo) else testo
    testo = re.sub(r"(?i)^(?:[\s,.;:]|(?:e|ed|poi|quindi|infine|dopo|allora|dopodich[eé]|alla\s+fine|and|then|finally|y|luego|et|puis|ensuite|und|dann|depois)(?=[\s,]))+", "", testo).strip()
    return testo[:1].upper() + testo[1:] if testo else testo


# ------------------------------------------------------------------ una tappa per volta
# In una tappa stato["chiesto"] sono le parole di quella tappa: tutti i controlli guardano quello che c'e' da fare adesso. La richiesta com'era sta in stato["richiesta_intera"], e la legge
# chi deve sapere se una cosa l'ha voluta l'utente (estranei.intera).
def comincia(stato: dict, chiesto: str, quali: list[str]) -> None:
    stato["tappe"] = {"chiesto": chiesto, "tutte": [{"fai": t, "stato": APERTA, "riga": ""} for t in quali], "ora": 0, "letti": [], "base": len(stato["messages"])}
    stato["richiesta_intera"] = chiesto


def attive(stato: dict) -> bool:
    """C'e' una tappa in corso?"""
    t = stato.get("tappe")
    return bool(t) and t["ora"] < len(t["tutte"])


def adesso(stato: dict) -> str:
    """La tappa di adesso, con le parole dell'utente. "" = non si lavora a tappe."""
    return stato["tappe"]["tutte"][stato["tappe"]["ora"]]["fai"] if attive(stato) else ""


@contextlib.contextmanager
def come_da_sola(stato: dict):
    """La tappa di adesso guardata come se avesse chiesto solo quella: con le parole di tutte e tre, nel menu' della trattoria si cercavano anche un orario e uno stipendio (30/12/2026). Fuori da una tappa non cambia niente."""
    tolte = {k: stato.pop(k) for k in ("richiesta_intera", "parole_sue") if k in stato} if attive(stato) else {}
    try:
        yield
    finally:
        stato.update(tolte)


def letti_prima(stato: dict) -> set[int]:
    """I testi letti nelle tappe di prima (il loro id): «Frittura 16 €», chiesta nella prima, non risponde alla terza."""
    return {id(t) for t in stato.get("letti_prima") or ()} if attive(stato) else set()


def etichetta(stato: dict) -> str:
    """Quello che vede l'utente mentre Jack lavora: «2/5 · metti le fatture nella cartella…»."""
    t, fai = stato["tappe"], " ".join(adesso(stato).split())
    return f"{t['ora'] + 1}/{len(t['tutte'])} · {fai if len(fai) <= 90 else fai[:90].rstrip() + '…'}"


# Quello che in una tappa si e' visto, provato e rimandato indietro vale per quella: alla prossima si ricomincia. Restano i testi letti, la finestra davanti, le cose private, i permessi e quello che l'utente vede.
_DELLA_TAPPA = ("rimandato", "di_fila", "lo_fa_jack", "mandato_nel_sito", "della_citta", "prima_cerca", "cerca_adesso", "cerca_altrove", "cercato_sul_web", "domanda_e_basta", "rifiutate", "usciti_dal_vicolo", "gesto_fermato", "citta_dagli", "citta_fermata", "a_mente", "date_rimandate", "programmi", "orari_sparsi", "film_non_capito", "recapiti_rimandati", "prezzi_rimandati", "orari_rimandati", "mai_cercato", "vuota_rimandata", "lo_lascia_a_lui", "spinta_annuncio", "spinta_mandato", "spinta_meta", "spinta_fatto", "spinta_guarda", "controllo_finale", "rinnegato", "da_premere", "mosso_dopo", "numeri_chiesti", "taglie_chieste", "prezzo_di",
                "premuto_e_non_letto", "rifiutato", "da_rispondere", "moduli_spediti", "prima_la_riga", "menu_aperto", "senza_conferma", "premuti", "elenco_di_voci", "ognuno_letti", "concluso", "tratti", "file_provati", "messi_in", "scritto_li", "pronti_file", "pronti_partiti", "fatto_ai_file", "sempre_uguale", "uguali_di_fila", "gia_visti", "riposa", "stessi_errori",
                "righe_chieste", "quando_letti", "ricontrollati", "toccati_pc", "prima_questo", "ancora_uguale", "domanda_lecita", "programma_che_manca", "programma_che_manca_detto", "non_c_era", "salvalo_da_li", "nota_giri_finiti", "bastano", "parole_cambiate",
                "taglia_manca", "manca", "cosa_manca", "ricerche_fatte", "rispondi_ora", "detto_no", "gia_cosi", "letture", "risulta_pagato", "tappa_a_vuoto", "tappa_lunga", "tabelle_viste", "quello_giusto",
                "dall_app", "da_guardare", "ultimo_controllo", "contati", "conti_detti", "fila_da_mandare",
                "cercato_da_capo", "cercato_due_volte", "cercato_ancora", "cercato_a_vuoto", "righe_cercate", "cerca_lei", "detto_a_mente", "pagine_del_dato", "pagina_del_dato", "detto_solo_dove", "citta_saputa", "sedi_viste", "sedi_aperte",
                "e_la_prossima", "se_non_c_e_piu", "resta_ancora", "riletta", "compilalo", "solo_codice", "incantata", "bozza", "scaricato_da_me", "scarica_subito", "chiuso_adesso", "dritto_pronto", "diretti", "ricerca_intera", "cambiato_sito",
                "giorno_giusto", "come_lo_voleva", "classi_rimandate", "spiega_e_basta", "chiamate_rotte", "passi_ripetuti", "gia_fatto",
                "voleva_una_riga", "nomi_fermati", "nomi_detto", "caselle_ridette", "caselle_com_erano", "ordine_detto", "motivo_detto", "per_se_detto", "segnaposto_detto", "recapiti_detti")   # un comando rimasto in sospeso non riparte da solo in un'altra tappa
_LEGGE_BENE = re.compile(r"^(?:pc_file_leggi|pc_leggi_schermo|pc_browser_leggi|pc_finestra_leggi|leggi_file|leggi_pagina_web|pc_comando|esegui_comando)$")   # questi danno il testo; un elenco di pulsanti invecchia subito
_NON_RIUSCITO = re.compile(r"\s*+(?:(?!FERMO|\d)[^:\n]{1,40}+: )?(?:Errore|NON (?!ancora )|Niente di fatto|FERMATO|PAUSA|SENZA EFFETTO|BLOCCAT|L'utente NON)")
_ELENCO = re.compile(r"(?:(?<=\n)|\A)(?:Adesso[,.] )?(?P<qui>(?:[Ff]inestra «|SCRITTE SULLO SCHERMO, finestra «).*)|(?P<sito>Browser di Jack, mano (?P<mano>\d+): «.*)", re.S)
_CHIUDE_LA_VISTA = re.compile(r"^pc_(?:browser_)?(?:chiudi|apri|impostazioni)$")


def letto(stato: dict, call: dict, argomenti: dict, esito: str) -> bool:
    """Quello che serve alle prossime tappe: i testi letti in questa («leggi i clienti dal foglio», e poi «inseriscili nel programma») e l'ultima finestra vista. Restano risposte di
    strumenti: le parole di altri non diventano mai parole dell'utente. True = sul computer e' cambiato qualcosa."""
    nome = str((call.get("function") or {}).get("name") or "")
    if not attive(stato) or not isinstance(esito, str):
        return False
    if nome == "pc_file_cambia" and argomenti.get("azione") == "leggi":   # letti con lo strumento sbagliato: il contenuto si perdeva, e nella tappa del foglio le scadenze se le e' inventate (27/12/2026)
        nome, argomenti = "pc_file_leggi", {k: v for k, v in argomenti.items() if k in ("azione", "file", "cartella", "pc")}
    t, ultimo = stato["tappe"], next(iter((stato.get("fatti_pc") or [])[-1:]), None)
    cambiato = bool(ultimo and ultimo[0] == nome and controllo_finale._ha_cambiato(*ultimo))
    if cambiato and nome == "pc_file_cambia":   # l'elenco di prima dello spostamento, portato nella tappa dopo, dice che i file sono ancora li' (27/12/2026)
        t["letti"] = [v for v in t["letti"] if not (v["nome"] == "pc_file_leggi" and v["argomenti"].get("azione") in ("elenca", "cerca"))]
    if nome.startswith("pc_") and (viste := list(_ELENCO.finditer(esito))):
        t["vista"] = (viste[-1]["mano"], (viste[-1]["qui"] or viste[-1]["sito"]).strip())
    elif _CHIUDE_LA_VISTA.match(nome):
        t.pop("vista", None)
    if not _LEGGE_BENE.match(nome) or len(esito) < 40 or _NON_RIUSCITO.match(esito):
        return cambiato
    firma = nome + json.dumps(argomenti, sort_keys=True, ensure_ascii=False, default=str)
    testo = esito.strip()[:_LETTI // 2]
    testo = next((v["testo"] for v in t["letti"] if len(testo) > 200 and v["testo"].startswith(testo) and (v["testo"] == testo or _I_CONTI.match(v["testo"][len(testo):]))), testo)   # riletto uguale: i conti fatti la prima volta restano sotto (2/1/2027)
    prima = [v for v in t["letti"] if v["firma"] != firma and v["testo"] != testo]   # riletto: vale l'ultimo, anche se l'ha chiamato in un altro modo («Documenti/clienti.txt»)
    t["letti"] = [*prima, {"firma": firma, "nome": nome, "argomenti": argomenti, "testo": testo}][-8:]
    return cambiato


_I_CONTI = re.compile(r"\A(?=[^\S\n]{0,200}+\n)\s{1,400}+(?:\(Dall'app|\(?[A-ZÀ-Ý'’ ]{8,400}+[,:])")   # quello che sta in piu' sotto alla prima lettura lo ha scritto l'app, e non sono righe del foglio tolte nel frattempo


def _come_messaggi(nome: str, argomenti: dict, testo: str, n: int) -> list[dict]:
    chi = f"tappa_{n}"
    return [{"role": "assistant", "content": "", "tool_calls": [{"id": chi, "type": "function", "function": {"name": nome, "arguments": json.dumps(argomenti, ensure_ascii=False, default=str)}}]},
            {"role": "tool", "tool_call_id": chi, "content": testo}]


def _da_portare(stato: dict) -> list[dict]:
    """Le letture delle tappe chiuse, come messaggi: la chiamata e la sua risposta. Le ultime, finche' ci stanno. In fondo la finestra che ha davanti: non la deve riguardare."""
    t, tenute, spazio = stato["tappe"], [], _LETTI
    for v in reversed(t["letti"]):
        if len(v["testo"]) > spazio:
            break
        spazio -= len(v["testo"])
        tenute.append(v)
    # Tre elenchi di file bastavano a far uscire gli otto documenti letti all'inizio: se ci stanno si rimettono, una volta sola
    gia = "\n".join(v["testo"] for v in tenute)
    letti = {d: str(x).strip() for d, x in (stato.get("documenti_letti") or {}).items() if str(x or "").strip()}
    mancano = {d: x for d, x in letti.items() if x[:300] not in gia}
    if mancano and sum(len(d) + len(x) + 6 for d, x in mancano.items()) <= spazio:
        tenute.append({"nome": "pc_file_leggi", "argomenti": {"azione": "leggi", "file": list(mancano)[:60]}, "testo": "\n\n".join(f"«{d}»\n{x}" for d, x in mancano.items())})
    messaggi = [m for n, v in enumerate(reversed(tenute)) for m in _come_messaggi(v["nome"], v["argomenti"], v["testo"], n)]
    if vista := t.get("vista"):
        mano, testo = vista
        testo = testo if len(testo) <= _VISTA else testo[:_VISTA].rsplit("\n", 1)[0] + "\n[… l'elenco continua: il resto con «cerca»]"
        messaggi += _come_messaggi("pc_browser_elementi" if mano else "pc_elementi", {"mano": int(mano)} if mano else {}, testo, len(tenute))
    return messaggi


_NON_DICE_NIENTE = re.compile(r"(?i)(?<!\W)\W*(?:ecco(?:\s+(?:qua|fatto))?|(?:tutto\s+)?(?:fatt|completat|finit)[oaie]|tutto\s+(?:a\s+posto|ok)|ok(?:ay)?|certo|perfetto|va\s+bene|(?:all\s+)?done|hecho|listo|fait|erledigt|feito|pronto)\W*")


def senza_permesso(testo, chiede) -> str:
    """«Ho compresso la cartella. Vuoi che continui?»: in un lavoro a tappe si continua da soli. chiede: riconosce una richiesta di permesso."""
    testo = str(testo or "")
    frasi = re.split(r"(?<=[.!?…])\s+(?=\S)", testo.strip())
    while len(frasi) > 1 and frasi[-1].rstrip("»”\")*_ ").endswith("?") and chiede(frasi[-1]):
        frasi.pop()
        testo = testo.strip()[:testo.strip().rindex(frasi[-1]) + len(frasi[-1])]
    return testo


# Un segno davanti si toglie solo se non dice niente: «-120,50 €», «+39 333…» e ««Fatture 2026» creata» lo perdevano, e «Fattoria Verdolini» diventava «Ria Verdolini» (25/12/2026).
_DAVANTI = re.compile(r"^(?:[\s✓✔✅☑\ufe0f•]|\.{2,}|…|[-–—*>](?=\s)|#{1,6}(?=\s))+")
_DAVANTI_ANCHE = re.compile(r"(?i)^(?:\**(?:tappa|step|etapa|étape|schritt)\s*\d+(?:\s*(?:di|of|de|von|/)\s*\d+)?(?!\w)\s*(?:(?:completat[ao]|finit[ao]|fatt[ao]|done|terminad[ao])(?!\w))?\**\s*[:.–-]*\**\s*)?"
                            r"(?:\**(?:fatto|done|hecho|fait|erledigt|feito)(?![\w-])\**[ \t]*(?:[✓✔✅!:.,–-]\ufe0f?\**\s*|\n\s*)+)?")


def _riga(testo) -> str:
    """La frase con cui l'AI ha chiuso la tappa, senza «Fatto ✓» davanti e senza la domanda in fondo («Vuoi che continui?»). "" = non dice niente: «Ecco.», «Fatto.»."""
    testo = chiamate_scritte.togli(re.sub(r"(?s)```.*?```", "", str(testo or "")).strip())   # «Uso pc_browser_clicca con nome «Menù».» non dice com'e' andata: usciva «✓ Uso con nome «Menù»» (30/12/2026)
    testo = _DAVANTI.sub("", _DAVANTI_ANCHE.sub("", _DAVANTI.sub("", testo)))
    frasi = re.split(r"(?<=[.!?])\s+(?=\S)", testo)
    while len(frasi) > 1 and frasi[-1].rstrip().endswith("?"):
        frasi.pop()
    testo = testo[:testo.rindex(frasi[-1]) + len(frasi[-1])].strip() if frasi[-1] else testo.strip()
    testo = "" if _NON_DICE_NIENTE.fullmatch(testo) or any(chiamate_scritte.alla_meglio(testo, dict.fromkeys(chiamate_scritte.NOMI, {}))) else testo   # «Prossima azione > pc_browser_leggi»
    return testo[:1].upper() + testo[1:] if testo else ""


_VOCE_NUMERATA = re.compile(r"\d{1,2}[.)]\s+\S|[-•*]\s+\*\*")
_UN_FILE = re.compile(r"(?i)[\w()\[\]&+'’., -]{1,80}?\.(?:docx?|xlsx?|xlsm|csv|pdf|pptx?|odt|ods|txt|rtf|jpe?g|png|zip|html?)\b")


def _i_pezzi(testo: str) -> list[str]:
    """I pezzi di una risposta: i paragrafi, e ogni voce numerata coi suoi sottopunti. Un elenco semplice sta col titolo che ha sopra."""
    pezzi, vuota = [], True
    for riga in testo.split("\n"):
        if not riga.strip():
            vuota = True
            continue
        nuovo = _VOCE_NUMERATA.match(riga) or vuota and not riga[:1].isspace() and not (re.match(r"[-•*]\s", riga) and pezzi and not pezzi[-1].rstrip().endswith((".", "!")))
        if nuovo or not pezzi:
            pezzi.append(riga.rstrip())
        else:
            pezzi[-1] += ("\n\n" if vuota else "\n") + riga.rstrip()
        vuota = False
    return pezzi


def _parole_di(testo: str) -> set[str]:
    return set(re.findall(r"\d[\d/.:,]*\d|\d+|[^\W\d_]{4,}", testo.lower()))


def _file_di(testo: str) -> set[str]:
    return {re.split(r"[«»\"“”*]", m[0])[-1].strip().split("/")[-1].lower() for m in _UN_FILE.finditer(testo)}


def di_questa(stato: dict, testo: str) -> str:
    """Alla fine di ogni tappa l'AI ricomincia da capo: «Operazione completata. Ho: 1. rinominato i sei file… 2. creato il foglio…». L'utente leggeva tre volte le stesse cose, e la terza era sbagliata
    (25/12/2026: la lettera era per Sonia, e l'ultima riga diceva per Ines). Qui restano solo i pezzi che parlano di questa tappa; se non ne resta nessuno, resta tutto."""
    t = stato.get("tappe") or {}
    prima = "\n".join(f"{x['fai']}\n{x['riga']}" for x in (t.get("tutte") or [])[:t.get("ora", 0)] if x["stato"] == FATTA)
    pezzi = _i_pezzi(testo) if prima else []
    if len(pezzi) < 2:
        return testo
    gia, file_di_prima = _parole_di(prima), _file_di(prima)
    toccati = " ".join(f"{a} {e}" for _n, a, e in stato.get("fatti_pc") or []).lower()
    lavoro = controllo_finale.da_fare(t["tutte"][t["ora"]]["fai"])

    def ripetuto(p: str) -> bool:
        parole, suoi = _parole_di(p), _file_di(p)
        if suoi and any(f in toccati for f in suoi - file_di_prima):
            return False
        if lavoro and suoi and suoi <= file_di_prima and not any(f in toccati for f in suoi):
            return True   # racconta un file fatto in un'altra tappa, e in questa nessuno l'ha toccato
        return len(parole) >= 5 and len(parole & gia) >= len(parole) * 0.8 and not (suoi and any(f in toccati for f in suoi))

    restano = [p for p in pezzi if not ripetuto(p)]
    # un titolo («Operazione completata. Ho:») rimasto senza le sue voci non dice piu' niente
    restano = [p for k, p in enumerate(restano) if not (p.rstrip().endswith(":") and "\n" not in p and (k + 1 == len(restano) or not _VOCE_NUMERATA.match(restano[k + 1])))]
    if len(restano) == len(pezzi) or not restano or not any(len(_parole_di(p)) > 2 for p in restano):
        return testo
    voci = [k for k, p in enumerate(restano) if re.match(r"\d{1,2}[.)]\s", p)]
    if len(voci) == 1:   # di due voci ne resta una: non e' piu' un elenco
        k = voci[0]
        sola = re.sub(r"^\d{1,2}[.)]\s+", "", restano[k]).replace("**", "")
        restano[k] = "\n".join(r.strip() if i == 0 else re.sub(r"^\s{2,}", "", r) for i, r in enumerate(sola.split("\n")))
        restano[k] = restano[k][:1].upper() + restano[k][1:]
        if k and restano[k - 1].rstrip().endswith(":") and "\n" not in restano[k - 1]:
            del restano[k - 1]
    else:
        for n, k in enumerate(voci, 1):
            restano[k] = re.sub(r"^\d{1,2}", str(n), restano[k])
    return "\n\n".join(restano)


_SMENTITA = re.compile(r"\n\nAttenzione: (?![^\n]*\b(?:Controlla che|Conviene farlo correggere)\b)|\AHo guardato nella pagina «[^«»\n]{1,80}», ma quello che cerchi lì non c'è scritto")   # l'ha aggiunta fine_lavoro.la_verita: non e' fatto. «Controlla che sia giusto» e' solo un dubbio; e un modulo gia' partito non si rimanda: prenoterebbe due volte


def chiudi(stato: dict, risposta, da_finire: bool = False) -> None:
    """La tappa di adesso e' finita. da_finire: si e' fermato prima di lei, e «continua» la riprende. «risposta»: la riga dell'AI, gia' passata dai controlli."""
    t = stato["tappe"]
    questa = t["tutte"][t["ora"]]
    questa["riga"] = _riga(di_questa(stato, str(risposta or ""))) or questa["fai"]
    questa["stato"] = NO if da_finire or _SMENTITA.search(str(risposta or "")) or controllo_finale.da_fare(questa["fai"]) and controllo_finale.ammette(questa["riga"]) else FATTA
    if da_finire:
        questa["da_finire"] = True
    stato.setdefault("fatti_prima", []).extend(f for f in stato.pop("fatti_pc", None) or [] if controllo_finale._ha_cambiato(*f))
    for k in _DELLA_TAPPA:
        stato.pop(k, None)
    t["ora"] += 1


def cambiati(stato: dict) -> list[tuple]:
    """Tutto quello che e' cambiato sul computer dall'inizio, con le parole del computer."""
    return [*(stato.get("fatti_prima") or []), *(f for f in stato.get("fatti_pc") or [] if controllo_finale._ha_cambiato(*f))]


def nota(stato: dict) -> dict:
    """Il messaggio che apre la tappa: davanti le parole dell'utente (gli aiuti pronti le leggono da li'), dietro quello che serve sapere."""
    t = stato["tappe"]
    qui, quante = t["ora"], len(t["tutte"])
    piano = []
    for k, x in enumerate(t["tutte"]):
        segno = "✓ fatta" if x["stato"] == FATTA else "✗ non riuscita" if x["stato"] == NO else "ADESSO" if k == qui else "dopo"
        piano.append(f"{k + 1}. ({segno}) {x['fai'][:240]}" + (f" → {x['riga'][:400]}" if x["riga"] and x["stato"] != APERTA else ""))
    righe = [f"[Nota dell'app: tappe. Questa e' la tappa {qui + 1} di {quante} della richiesta qui sopra. Fai SOLO questa, adesso, davvero sul computer: le altre te le do io, una alla volta.",
             "Quando e' finita rispondi con una frase sola per l'utente: che cosa hai fatto, coi nomi e i numeri veri; se la tappa e' una domanda, la risposta completa. Niente saluti, niente sulle altre tappe.",
             "Se risulta gia' fatta non rifarla. Se non si puo' fare, o dipende da una tappa non riuscita, di' in una frase perche'. Una domanda all'utente solo se ti manca una cosa che sa soltanto lui.", *piano]
    if sempre := vale_sempre(t["chiesto"]):
        righe.append(f"Vale per ogni tappa, l'ha detto l'utente: «{sempre}».")
    if t.get("ripreso"):
        righe.append(f"Il lavoro si era fermato qui, e adesso l'utente ha scritto: «{t['ripreso']}».")
    if fatti := cambiati(stato):
        righe += ["Gia' fatto sul computer, non si rifa':"] + [f"- {n} {a[:220]} → {' '.join(e.split())[:260]}" for n, a, e in fatti[-14:]]
    if t.get("vista"):
        righe.append("L'ultimo elenco qui sopra e' la finestra che hai davanti adesso: se la tappa si fa altrove, lasciala stare.")
    return {"role": "user", "content": t["tutte"][qui]["fai"] + "\n\n" + re.sub(r"\n\s*\n", "\n", "\n".join(righe)) + "]"}


def apri(stato: dict) -> None:
    """I messaggi della tappa nuova: la richiesta, quello che si e' letto, e la tappa. Quelli della tappa di prima non servono piu'."""
    messages = stato["messages"]
    del messages[stato["tappe"]["base"]:]
    portati = _da_portare(stato)
    stato["letti_prima"] = [*(stato.get("letti_pc") or ()), *(per_intero.di(m["content"]) for m in portati if m["role"] == "tool")]
    messages += [*portati, nota(stato)]
    stato["chiesto"] = adesso(stato)


def giri(stato: dict) -> int:
    """Fin dove puo' arrivare questa tappa."""
    return min(stato.get("giri", 0) + GIRI, in_tutto())


def in_tutto() -> int:
    from . import crediti
    return min(GIRI_IN_PROVA, GIRI_IN_TUTTO) if crediti.in_prova_stretta() else GIRI_IN_TUTTO


# Quello che l'app dice all'AI alla fine di una tappa. Cominciano come ogni suo controllo: non sono parole dell'utente.
BASTA = ("(Controllo automatico di Jack, non dell'utente) Per questa tappa i passaggi sono finiti: rispondi adesso, senza strumenti, in una o due frasi: che cosa hai fatto davvero (solo quello che si legge nei "
         "risultati qui sopra) e che cosa manca. Niente domande e niente promesse: le altre tappe vanno avanti lo stesso. Parole semplici: niente strumenti, errori interni o tentativi andati a vuoto.")
COM_E_ANDATA = ("(Controllo automatico di Jack, non dell'utente) Non hai scritto niente. Rispondi adesso, senza strumenti, con una frase sola per l'utente: che cosa hai fatto davvero in questa tappa, coi nomi e i numeri "
                "veri, oppure perche' non si puo' fare.")


# ------------------------------------------------------------------ in fondo
def chiuse(stato: dict) -> int:
    """Quante ne ha chiuse in questa risposta."""
    t = stato.get("tappe") or {}
    return t["ora"] - t.get("gia", 0) if t else 0


def chiusa(stato: dict) -> str:
    """L'ultima chiusa, per chi guarda mentre lavora: «✓ Ho spostato 14 fatture in «Fatture 2026»»."""
    x = stato["tappe"]["tutte"][stato["tappe"]["ora"] - 1]
    riga = " ".join(x["riga"].split())
    return f"{'✓' if x['stato'] == FATTA else '✗'} {riga if len(riga) <= 160 else riga[:160].rstrip() + '…'}"


def fin_qui(stato: dict) -> str:
    """Le righe delle tappe chiuse in questa risposta: quello che resta scritto se l'utente preme Stop."""
    t = stato["tappe"]
    return racconto(t["tutte"][t.get("gia", 0):])


_PAROLE = re.compile(r"[^\W\d_]{4,}|\d+(?:[.,]\d+)*")
_ASPETTA_LUI = re.compile(r"(?i)\b(?:devi dirmi|dimmi tu|mi serve sapere|come (?:lo|la) chiamo|con (?:che|quale) nome|dove (?:lo|la) (?:salvo|metto))\b")


def _parole(t: str) -> set[str]:
    return {p.lower() if p[0].isdigit() else p.lower()[:5] for p in _PAROLE.findall(t[:20_000])}


_NON_NOMI = frozenset("excel word pdf powerpoint desktop documenti download scrivania immagini whatsapp gmail jack euro foglio cartella file non".split())
_TEMPO = frozenset("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedì martedì mercoledì giovedì venerdì sabato domenica mattina pomeriggio sera".split())


def _di_chi(t: str) -> set[str]:
    """I nomi, i mesi e i giorni di un pezzo: «la mail a Marta» e «la mail a Luca» hanno le stesse parole, e sono due cose (2/1/2027)."""
    fuori = set()
    for m in re.finditer(r"[^\W\d_]{3,}", t[:20_000]):
        prima = t[max(0, m.start() - 3):m.start()].rstrip(" «\"'(*")
        if m[0].lower() in _TEMPO or m[0][0].isupper() and m.start() and not prima.endswith((".", "!", "?", ":", "\n")) and prima != "" and m[0].lower() not in _NON_NOMI:
            fuori.add(m[0].lower())
    return fuori


_CHE_FA = {"crea": r"creat|fatt[oaie]\b|preparat|scritt|salvat|compilat|riempit|aggiunt|messo|messa|messi|messe", "stampa": r"stampat", "manda": r"mandat|inviat|spedit|inoltrat", "cancella": r"cancellat|eliminat|tolt|svuotat", "sposta": r"spostat|messo|messa|messi|messe",
           "rinomina": r"rinominat", "copia": r"copiat|duplicat", "traduce": r"tradott", "converte": r"convertit|trasformat", "prenota": r"prenotat|segnat"}
_FORMATI = {"word": r"word|docx", "excel": r"excel|xlsx|foglio", "pdf": r"pdf", "powerpoint": r"power ?point|pptx|presentazion\w+"}
_AVVISA = re.compile(r"(?i)\W{0,4}(?:attenzione|nota|n\.?\s?b|ricord|manca|mancano|non|per[oò]|occhio|ti segnalo|resta|restano)\b")


def _un_altro_lavoro(p: str, d: str) -> bool:
    """Le stesse parole, e non lo stesso lavoro: «il riepilogo in Excel» e «il riepilogo in PDF», «ho creato» e «ho stampato», «le foto di ada» e «le foto di ugo» (2/1/2027). d: quello che ha detto la tappa dopo."""
    p, d = p.lower()[:20_000], d.lower()[:20_000]
    fa = lambda t: {k for k, v in _CHE_FA.items() if re.search(rf"\b(?:{v})", t)}  # noqa: E731
    in_ = lambda t: {k for k, v in _FORMATI.items() if re.search(rf"\b(?:{v})\b", t)}  # noqa: E731
    prima, poi = fa(p), fa(d)
    if prima and not prima & poi or in_(p) - in_(d):
        return True
    parole = {x[:5] for x in re.findall(r"[^\W\d_]{3,}", d)}
    if any(x[:5] not in parole for x in re.findall(r"\b(?:d[ai]|ad?|per|con|e)\s([^\W\d_]{3,12})\b(?!['’])", p)):
        return True
    return any(_AVVISA.match(f) and len([x for x in _parole(f) if x in _parole(d)]) < 0.72 * len(_parole(f)) for f in re.split(r"(?<=[.!?])\s+|\n+", p) if f)


def senza_ripetere(righe: list[tuple[bool, str]]) -> list[tuple[bool, str]]:
    """Lo stesso lavoro raccontato da due tappe: resta l'ultima volta (2/1/2027). «✗ Ho creato il foglio, in tutto 263,14», «✓ … dimmi tu il nome del file», «✓ Ho scritto il foglio, in tutto 247,90»: chi legge non sa a chi credere.
    righe: (riuscita, testo). Si toglie un pezzo solo se una tappa riuscita dopo dice le stesse cose; i pezzi coi file da scaricare restano."""
    fuori, dopo = [], [(_parole(t), {p.lower() for p in re.findall(r"[^\W\d_]{3,}", t[:20_000])}) if ok else (set(), set()) for ok, t in righe]
    for i, (ok, testo) in enumerate(righe):
        insieme, tutte, testi = [p for p, _t in dopo[i + 1:] if p], [t for p, t in dopo[i + 1:] if p], [righe[k][1] for k in range(i + 1, len(righe)) if dopo[k][0]]
        pezzi = re.split(r"\n{2,}", testo.strip())
        restano = []
        for p in pezzi:
            sue = _parole(p)
            numeri, aspetta = {x for x in sue if x[0].isdigit()}, bool(_ASPETTA_LUI.search(p))
            quanto, suo = max(((len(sue & d) / len(sue), k) for k, d in enumerate(insieme)), default=(0, 0)) if len(sue) >= 6 else (0, 0)
            storti = numeri - insieme[suo] if quanto else set()   # «la riga di gennaio, 45,20» e «la riga di febbraio, 33,10» sono due cose: coi numeri diversi resta, a meno che tutti gli altri siano gli stessi
            uguale = not storti or len(storti) == 1 and len(numeri) >= 4
            if "](" in p or not ok and re.match(r"(?i)\W*non\s", p) or quanto < (0.4 if aspetta else 0.5 if not ok else 0.72) or ok and not aspetta and (not uguale or _un_altro_lavoro(p, testi[suo])) or _di_chi(p) - tutte[suo]:
                restano.append(p)
        if restano and restano != pezzi and all(re.match(r"(?:Attenzione|Nota|N\.B\.)\b", p) for p in restano):   # l'avviso di un pezzo che non c'e' piu'
            restano = []
        if restano:
            fuori.append((ok, "\n\n".join(restano)))
    return fuori or righe


def racconto(tutte: list[dict]) -> str:
    """Una riga per ogni tappa chiusa, con le parole scritte appena finita. Una che risponde a una domanda puo' avere piu' righe: quella sta per conto suo."""
    chiuse_ = [(x["stato"] == FATTA, x["riga"].strip()) for x in tutte if x["stato"] != APERTA and not (x.get("da_finire") and x["riga"] == x["fai"])]   # senza un perche' basta «Da fare»
    righe = [f"{'✓' if ok else '✗'} {riga}" for ok, riga in senza_ripetere(chiuse_)]
    return ("\n\n" if any("\n" in r for r in righe) else "\n").join(righe)


def restano(stato: dict) -> list[str]:
    """Le tappe ancora da fare, o rimaste a meta'."""
    return [x["fai"] for x in (stato.get("tappe") or {}).get("tutte") or [] if x["stato"] == APERTA or x.get("da_finire")]


def risposta(stato: dict, tr) -> str:
    """Tutto il lavoro, raccontato: le righe di ogni tappa, quello che Jack ha da chiedere e, se resta qualcosa, che cosa e il pulsante per continuare. tr: la frase nella lingua dell'app."""
    t = stato["tappe"]
    if attive(stato) and stato.get("fatti_pc") and not t.get("chiede") and not t.get("intanto"):   # le AI sono finite a meta' di questa, e quello che voleva sapere era gia' nella pagina (30/12/2026)
        from . import pagina_del_dato   # qui: si appoggia a questo
        if dato := pagina_del_dato.dillo(stato, ""):
            chiudi(stato, dato)
    pezzi = [racconto(t["tutte"][t.get("gia", 0):]), t.get("intanto") or ""]
    if (resta := restano(stato)) and not t.get("chiede"):   # se ha fatto una domanda si va avanti con la risposta: il pulsante confonde
        voci = [" ".join(x.split()) for x in resta]
        pezzi.append(f"**{tr('Da fare')}**\n" + "\n".join(f"- {x if len(x) <= 160 else x[:160].rstrip() + '…'}" for x in voci))
        pezzi.append(f"```scelta\n- {tr('Continua')}\n- {tr('Non ora')}\n```")
    return "\n\n".join(p for p in pezzi if p)


def da_salvare(stato: dict) -> dict | None:
    """Con la risposta si salva dove si e' arrivati, solo se non e' andato tutto. Di una tappa rimasta a meta' si salva anche che cosa ha gia' cambiato: riprendendo non si rifa'."""
    t = stato.get("tappe")
    if not t or all(x["stato"] == FATTA for x in t["tutte"]):
        return None
    fatti = [[n, a[:220], " ".join(e.split())[:260]] for n, a, e in cambiati(stato)[-8:]]
    return {"chiesto": t["chiesto"][:6000], **({"chiede": True} if t.get("chiede") else {}), **({"fatti": fatti} if fatti else {}),
            "tutte": [{"fai": x["fai"][:1500], "stato": APERTA if x.get("da_finire") else x["stato"], "riga": "" if x.get("da_finire") else x["riga"][:1500]} for x in t["tutte"]]}


_CONTINUA = re.compile(
    r"(?i)^\W*(?:(?:s[iì]+|ok(?:ay)?|va bene|certo|perfetto|dai|jack|per favore|adesso|ora|please|yes|sure|sí|oui|ja|sim)\W+)*(?:(?:puoi|potresti|can you|could you)\s+)?"
    r"(?:continu\w*|vai(?: pure)?(?: avanti)?|va['’]? avanti|prosegu\w*|riprend\w*|riprov\w*|ritent\w*|try again|retry|finisci\w*|complet\w*|fai (?:il resto|le altre|quello che manca|anche)|procedi|fallo|falle|il resto|go on|keep going|carry on|resume|proceed|"
    r"weiter\w*|mach weiter|sigue|sigu[ae]\w*|contin[uú]\w*|poursui\w*|reprend\w*|termin\w*|prossegu\w*)"
    # e poi niente di nuovo: «vai su trattoria.it» e «completa il modulo» sono altre richieste
    r"(?:\W+(?:con|da|dal|dalla|di|dove|il|lo|la|le|i|gli|quell[oaie]|ciò|che|resto|manca\w*|eri|ti|sei|eravamo|rimast\w+|fermat\w+|interrott\w+|lavor[oi]|tutt[oaie]|altr[oaie]|tapp[ae]|cose|pass[oi]|pure|avanti|fare|fatto|iniziato|"
    r"cominciato|e|poi|fino|alla|fine|grazie|per|favore|piacere|jack|adesso|ora|subito|così|allora|the|rest|remaining|with|from|where|you|left|off|it|please|what|is|missing|work|job|next|steps?|and|el|los|las|que|falta|donde|"
    r"quedaste|por|favor|reste|ce|qui|où|tu|mit|dem|den|wo|du|aufgehört|hast|bitte|o|os|as|onde|parou))*\W*$")
_BASTA = re.compile(r"(?i)\b(?:no\b|non|basta|lascia (?:stare|perdere)|annulla|ferm[ao]|smetti|stop|cancel|never ?mind|forget it|don['’]?t|nein|nicht|abbrechen|cancela|déjalo|non merci|arrête|laisse tomber|não|nao|deixa)\b")
_SOLO_SI = re.compile(r"(?i)^\W*(?:s[iì]+|ok(?:ay)?|va bene|certo|perfetto|yes|sure|sí|oui|ja|sim)\W*(?:continua)?\W*$")
_RIPROVA = re.compile(r"(?i)\b(?:riprov|ritent|(?:try|tr[yi]) again|retry|reinténtal|intenta|réessa|tente|versuch|noch ?mal|ancora una volta|di nuovo)")
# I pulsanti dell'app: «Continua» sotto la risposta e «Riprendi» dopo uno Stop mandano queste, nella lingua dell'app.
PULSANTI = ("Continua", "Continua la tua risposta precedente esattamente da dove ti sei interrotto, senza ripetere quello che hai già scritto.")


def rimaste(history: list[dict]) -> dict | None:
    """Le tappe salvate con l'ultima risposta di Jack, se si era fermata a meta'. In mezzo ci possono stare un «Non ora» e una risposta andata male."""
    viste = 0
    for i in range(len(history or []) - 1, -1, -1):
        m = history[i]
        if m.get("role") != "assistant":
            continue
        t, viste = m.get("tappe"), viste + 1
        if isinstance(t, dict) and isinstance(t.get("tutte"), list) and isinstance(t.get("chiesto"), str):
            return t
        sua = next((x.get("content") for x in reversed(history[:i]) if x.get("role") == "user"), "")
        if viste == 3 or not isinstance(sua, str) or len(sua) > 30 and sua.strip() not in PULSANTI:
            return None
    return None


def riprende(t: dict | None, chiesto, pulsanti=PULSANTI) -> dict | None:
    """L'utente dice di andare avanti, o risponde alla domanda che aveva fermato il lavoro: le tappe da cui ripartire."""
    if not t or not isinstance(chiesto, str) or not chiesto.strip() or len(chiesto) > 400:
        return None
    risponde = bool(t.get("chiede")) and len(chiesto) <= 200 and not _BASTA.search(chiesto) and not chiesto.rstrip().endswith("?") and not any(_comandi(chiesto))   # «Quale Mario Rossi?» «quello di Terni»
    if not (chiesto.strip() in pulsanti or not _BASTA.search(chiesto) and len(chiesto) <= 200 and (_CONTINUA.match(chiesto) or _SOLO_SI.match(chiesto)) or risponde):
        return None
    tutte = [{"fai": x["fai"], "stato": x["stato"] if x.get("stato") in (FATTA, NO) else APERTA, "riga": str(x.get("riga") or "")} for x in t["tutte"] if isinstance(x, dict) and isinstance(x.get("fai"), str) and x["fai"]]
    if _RIPROVA.search(chiesto):   # solo quelle non riuscite: le altre sono gia' fatte
        tutte = [{**x, "stato": APERTA, "riga": ""} if x["stato"] == NO else x for x in tutte]
    fatti = [(str(f[0]), str(f[1]), str(f[2])) for f in t.get("fatti") or [] if isinstance(f, list) and len(f) == 3]
    return {"chiesto": t["chiesto"], "tutte": tutte[:MASSIMO + 4], "fatti": fatti[:8]} if any(x["stato"] == APERTA for x in tutte) else None


def riparti(stato: dict, t: dict, adesso_dice: str) -> None:
    """Le tappe di prima, dalla prima ancora aperta. Quelle gia' chiuse l'utente le ha gia' lette: contano solo per sapere a che punto si e'."""
    chiuse, aperte = [x for x in t["tutte"] if x["stato"] != APERTA], [x for x in t["tutte"] if x["stato"] == APERTA]
    stato["messages"][-1] = {"role": "user", "content": t["chiesto"]}   # nella chat la richiesta puo' essere lontana: si rimette davanti al posto di «continua», che sta nella nota
    stato["tappe"] = {"chiesto": t["chiesto"], "tutte": [*chiuse, *aperte], "ora": len(chiuse), "letti": [], "base": len(stato["messages"]), "ripreso": " ".join(adesso_dice.split())[:300], "gia": len(chiuse)}
    stato["richiesta_intera"] = f"{t['chiesto']}\n{adesso_dice}"
    stato["fatti_prima"] = list(t["fatti"])
