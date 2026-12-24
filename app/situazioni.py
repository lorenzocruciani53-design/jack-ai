"""Le domande in cui conta che cosa e' successo, non l'oggetto: chi ha comprato una cosa e la vuole rendere, far riparare o riavere i soldi, chi e' in affitto e gli si rompe
qualcosa, chi ha un lutto e deve stare a casa dal lavoro.

«Il tapis roulant ordinato sul sito non mi serve più, posso ridarlo?»: le parole piu' rare sono quelle dell'oggetto, e il manuale tirava fuori la scheda per sceglierlo
invece di quella dei suoi diritti. Su 25 domande inventate cosi' la scheda giusta usciva sicura 7 volte (24/12/2026). Qui le schede si prendono per nome. Nel dubbio non si dice niente, e decide la ricerca di sempre.
"""
from __future__ import annotations

import re

PER_LUTTO = "Permesso per lutto o per un familiare grave"
GARANZIA = "Garanzia di legge: due anni, e risponde il negozio"
DOPO_RIPARAZIONE = "Garanzia dopo una riparazione, ed estensione a pagamento"
SENZA_SCONTRINO = "Garanzia senza scontrino"
IN_NEGOZIO = "Reso in negozio: cambiare idea non è un diritto"
RIPENSARCI = "Ripensarci dopo un acquisto online: 14 giorni"
NON_SI_RENDE = "Acquisti online che non si possono rendere"
ARRIVATO_ROTTO = "Pacco arrivato rotto o prodotto sbagliato"
MAI_ARRIVATO = "Acquisto online mai arrivato"
SEGNATO_CONSEGNATO = "Pacco segnato «consegnato» ma mai ricevuto"
USATO = "Comprare usato: da un privato o da un concessionario"
REGALO = "Regalo sbagliato: scontrino di cortesia e cambio"
MOBILI = "Mobili, cucina o auto nuova che non arrivano"
IN_AFFITTO = "Casa in affitto: chi paga le riparazioni"
CON_LA_MUFFA = "Casa in affitto con muffa o guasti: pagare meno?"
NOMI = (GARANZIA, DOPO_RIPARAZIONE, SENZA_SCONTRINO, IN_NEGOZIO, RIPENSARCI, NON_SI_RENDE, ARRIVATO_ROTTO, MAI_ARRIVATO, SEGNATO_CONSEGNATO, USATO, REGALO, MOBILI, IN_AFFITTO, CON_LA_MUFFA)

LUNGA = 500
_ACCENTI = str.maketrans("àèéìòùáíóú’", "aeeiouaiou'")
_DI_FRETTA = ((re.compile(r"\bnn\b"), "non"), (re.compile(r"\bx\b"), "per"), (re.compile(r"\bcmq\b"), "comunque"), (re.compile(r"\bgg\b"), "giorni"), (re.compile(r"\bindetro\b"), "indietro"), (re.compile(r"\bmi da (?=consegnat)"), "mi dice "))

# Queste cose hanno regole loro: viaggi, case, abbonamenti, medicine, posta, cibo a domicilio. E chi vende o presta sta dall'altra parte.
_ALTRO = re.compile(r"\b(?:vol[oi]|aere[oi]|tren[oi]|traghett\w+|bigliett\w+|hotel|albergh?\w*|vacanz\w+|viagg\w+|concert\w+|appartament\w+|affitt\w+|inquilin\w+|caparr\w+|rogito|palestr\w+|abbonament\w+|cors[oi] (?:di|online)|"
                    r"bibliotec\w+|prestit\w+|prestat\w+|mutu\w+|mult[ae]|bollett\w+|raccomandat\w+|cartell[ae] esattorial\w+|verbal[ei]|tass[ae]|medicin\w+|farmac\w+|compress\w+|(?<!per )(?<!da )(?<!per la )(?<!della )pizz\w+|cibo|cen[ae]|ristorant\w+|glovo|just ?eat|deliveroo|"
                    r"vendo|vender[elon]\w*|(?:ho|abbiamo) vendut\w|cliente (?:mi|ci|vuole)|il mio negozio|mio inquilino|cucciol\w+|can[ei]|gatt[oi]|euro fals\w|passaport\w+|patente|carta d'identita|bancomat (?:non|mi)|gestore|operatore|dimission\w+|"
                    r"firmat\w (?:il|un) contratt\w+|contratt\w+|iscri\w+|assicurazion\w+|polizz\w+|fibra|(?:ho|abbiamo) (?:spedit|inviat|mandat)\w|(?:roba|pacco|nome) di un['a]? ?altr\w|bagagli\w*|valigi\w+ (?:pers|smarrit)|dentist\w+|medic[oi]|"
                    r"scriv\w+ (?:un |una )?(?:messaggi\w+|annunci\w+|mail|email|recension\w+))\b")
_PRIVATO = re.compile(r"\b(?:wallapop|marketplace|subito\.it|su subito|mercatino|(?:da|dal|dalla) (?:un |una )?(?:privat[oaie]|tizi[oa]|conoscent\w|vicin[oa])|(?:il|la|un|una) tizi[oa]|da un (?:ragazzo|signore|amico)|da una (?:ragazza|signora|amica))\b")
_USATO = re.compile(r"(?<!mai )(?<!non )(?<!ho )(?<!hanno )(?<!abbiamo )(?<!stato )(?<!stata )\busat[oaie]\b(?! (?:solo |soltanto |appena )?(?:una|due|tre|poco|poche|pochissimo|qualche)\b)|\b(?:seconda mano|ricondizionat\w)\b")
_COMPRATO = re.compile(r"\b(?:comprat\w|acquistat\w|ordinat\w|acquisto|compro|ordine|pagat\w|regalat\w|nuov[oaie] di|pres[oaie] (?:nuov\w|online|stamattina|ieri|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|sul?|in|da|dal\w*|al\w*|ad?|per|l'anno|lo scorso|\w+ (?:mes\w+|ann\w+|settiman\w+|giorn\w+) fa)|"
                       r"(?:l'|lo |la |le |li )?(?:ho|abbiamo) (?:gia |appena |solo )?pres[oaie]|vendut\w|venditore|venditrice|ordin[oai]|accettat\w (?:\S+ ){0,3}?(?:l')?offerta|(?:mi|ci) hanno preso i soldi)\b|^(?:allora |senti |ma |ehi )?pres[oaie]\b")
_ONLINE = re.compile(r"\b(?:on ?-?line|internet|sul (?:loro |vostro |suo )?sito|dal (?:loro )?sito|sito (?:web|internet|dell\w*|di)|(?:un|il|sul) sito|(?:tramite|con|dall|sull|nell)[' ]?(?:l')?app|amazon|zalando|ebay|temu|shein|aliexpress|asos|sul web|dal web|e-?commerce|corriere|"
                     r"spedizion\w+|spedit\w|(?:al|per) telefono|televendit\w+|porta a porta|ordinat\w|ordin[oa])\b")
_NEGOZIO = re.compile(r"\b(?:negozi\w*|centro commerciale|supermercat\w+|commess[oaie]|alla cassa|bottega|outlet|boutique|mediaworld|euronics|unieuro|decathlon|ikea|zara|h&m|leroy merlin|vivaio|mobilificio|(?:profum|gioiell|merc|pellett|libr|cart|oreficer|calzol|maglier|bigiott)eri[ae]|libreria|"
                      r"ferramenta|ottic[oa]|di persona|al mercato|in centro|(?:dal|dalla|dallo) (?!sito|corriere|web)[a-z]{4,12}(?:ai|er|ist|or)[oaei])\b")
_RENDERE = re.compile(r"\b(?:restitu(?:ir\w*|isc\w+|zion\w+)|rende(?:r(?:l[oaie]|e|gliel\w+)|ndol[oaie])|ridar(?:l[oaie]|e|gliel\w+)|riportar(?:l[oaie]|e|gliel\w+)|riport[oi]|rimandar(?:l[oaie]|e|gliel\w+)|mandar(?:l[oaie]|e|gliel\w+) indietro|rispedi\w*|dar(?:l[oaie]|e|gliel\w+) indietro|"
                      r"(?:il|un|fare|fatto|del|per il|costo del|spese del|spedizione del) (?:reso|ritorno)|reso|resi|ripensament\w+|diritto di recesso|cambiato idea|ripensat[oa]|ridanno (?:i|indietro)|ridiano|(?:riavere|avere|indietro) (?:i soldi|indietro)|soldi indietro|"
                      r"rimbors\w+|(?:posso|si puo|vorrei|voglio|devono|possono|fanno|far\w*|obbligat\w a|faccio a) cambiar(?:l[oaie]|mel[oaie]|e)|me l[oaie] (?:devono cambiare|cambian[oe]|cambia)|(?:non )?(?:si|mi|ce l[oaie]) cambian[oe]|cambiar\w* (?:la |il |di )?(?:taglia|misura|numero|colore)|"
                      r"far\w* (?:un )?cambio|l[oaie] riprendono|riprender(?:l[oaie]|sel[oaie])|sostituir(?:l[oaie]|e)|annullar(?:l[oaie]|e)|non l[oaie] voglio|tirar\w+ indietro|(?:mandar|ridar|dar)\w* in dietro|(?:se ne|si|mi sono|me ne sono|ci) pent\w+|glieli ridanno|l[oaie] cambiano|(?:tornare|andare) a cambiar\w+|cambio merce)\b")
# «Non mi sta», «e' troppo grande»: va bene, ma non gli va piu' bene a lui.
_NON_GLI_VA = re.compile(r"\bnon (?:mi|ci|le|gli) (?:serv\w+|piac\w+|convinc\w+|entra\w*|sta(?:nno)?|va(?:nno)?|calza\w*|trov\w+)\b|\bnon (?:ci )?sta\b|\bnon (?:e|sono) (?:comod\w+|come (?:pensavo|credevo|lo volevo|la volevo))|\b(?:e|sono|fa|fanno) (?:troppo|troppa|troppi) \w+|\bme ne sono pentit\w|"
                         r"\btroppo (?:spazio|grand\w|piccol\w|strett\w|larg\w|lung\w|cort\w|rumoros\w|pesant\w)|\bstring\w+\b|\bfa schifo\b|\bva bene,? (?:pero|ma)\b|\bfunziona,? (?:pero|ma)\b|\b(?:ha|aveva|ho|avevo) gia\b|\bne (?:ho|aveva|ha) gia\b|\bne ho trovat\w|\bne tengo\b|\bnon l[oaie] voglio\b|\bancora sigillat\w|"
                         r"\bci (?:voleva|vorrebbe)\b|\bidentic\w|\blo stess\w|\bdoppi\w+|\bdue (?:volte|uguali)")
_VERBI_CHE_FA = r"(?:funzion|accend|spegn|caric|ricaric|part|scald|raffredd|gir|stamp|scaric|chiud|apr|legg|riscald|centrifug|trasmett|frull|aspir|suon|squill|tagli|gonfi|sgonfi|regg|tien|collega|vibr|cuoc|cucin|lav|asciug|gel|illumin|pomp|frigg|macin|registr|proiett|inquadr|riconosc|segn|v)"
_GUASTO = re.compile(r"\bsi (?:e|sono) (?!ripensat|pentit|arrabbiat|accort|sbagliat|trasferit|iscritt|innamorat|lasciat|spos|offes|rifiutat)(?:gia |completamente |improvvisamente |tutt\w )?[a-z]{2,12}(?:at|ut|it|tt|rt|st|ss|rs|lt|ent)[oaie]\b|\b(?:e|sono) (?:gia |tutt\w )?(?:rott\w|guast\w|difettos\w|mort\w|saltat\w|crepat\w)\b|"
                     rf"\bnon (?:si |mi |ci )?{_VERBI_CHE_FA}[a-z]{{0,6}}\b(?! (?:in|al|alla|sotto|sopra|con (?:il|la|i|le) (?:mi|colo)))|\b(?:ha|hanno) smesso di\b|\bsmett\w+ di\b|\bbatteria (?:e )?mort\w|\b(?:batteria )?dura (?:solo )?un'?ora\b|\bsi (?:spegn|blocc|stacc|scoll|scuc|surriscald|sfald|sfilacc|scrost|apr|romp|riavvi)\w+|"
                     r"\bsi (?:sta|stanno) (?:gia )?[a-z]+ndo\b|\bdifett\w+|\bha fatto (?:la fossa|le grinze|la ruggine)|\bperde (?:acqua|olio|aria|colore)\b|\bentra (?:l')?acqua\b|\b(?:fuma|fa fumo|puzza di bruciato|fa scintille)\b|\briga (?:verticale|orizzontale|nera|verde|bianca)|\brumore (?:strano|assurdo|forte)\b|"
                     r"\bavvallament\w+|\b(?:fa|fanno|lascia\w*) (?:entrare|passare) (?:l')?(?:acqua|aria)\b|\bscollat\w\b|\bscucit\w\b|\bsi ferm\w+\b|\bnon si (?:sent|ved|muov|accend|apr|chiud)\w+\b|\bsalta (?:i punti|la corrente)\b|\bfa (?:un )?fumo\b|\bnon \w+ piu (?!grand|piccol|lung|cort)")
_GARANZIA = re.compile(r"\bgaranzi[ae]\b(?! a vita)|\b(?:ancora|e|sono|sia) copert[oaie]\b|\bcopertura\b")
_NUM = r"\d{1,2}|un|uno|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|quattordici|quindici|sedici|diciotto|venti|ventuno|ventidue|ventitre|qualche|pochi|poche"
_QUANTO_FA = re.compile(rf"\b(?:dopo|ha|hanno|da|di|sono passat[ie]) (?:solo |soltanto |appena |neanche |nemmeno |circa |quasi |meno di |neppure )?(?P<n>{_NUM}) (?P<u>giorn[oi]|settiman[ae]|mes[ei]|ann[oi])(?P<e> e mezzo)?\b|\b(?P<n2>{_NUM}) (?P<u2>giorn[oi]|settiman[ae]|mes[ei]|ann[oi]) fa\b")
_NUMERI = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "quattordici": 14, "quindici": 15, "sedici": 16, "diciotto": 18,
           "venti": 20, "ventuno": 21, "ventidue": 22, "ventitre": 23, "qualche": 3, "pochi": 3, "poche": 3}
_MESE = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|natale|black friday)"
_RECENTE = re.compile(rf"\bnuov[oaie]\b|\b(?:a|ad|in|di|lo scorso|questo) {_MESE}\b|\b{_MESE} scorso\b|\b(?:il mese|l'anno|la settimana|l'inverno|l'estate) scors[oa]\b|\blo scorso (?:inverno|anno|mese|autunno)\b|\bla scorsa (?:estate|settimana|primavera)\b|\bda poco\b|\bquest'anno\b|\bappena (?:comprat|pres|acquistat)\w")
# Vuole sapere chi paga, o ne parla gia' con chi l'ha venduto.
_CHE_VUOLE = re.compile(r"\b(?:gratis|chi (?:l[oaie] |me l[oaie] )?(?:ripar\w+|pag\w+|aggiust\w+|deve|risponde|ci pensa)|ci pensa chi|a chi (?:mi rivolgo|devo|tocca|lo porto)|farmel[oaie]|far(?:l[oaie]) (?:ripar|cambi|aggiust|sostitu)\w+|diritto|dirit\w+|mi spett\w+|ci spett\w+|"
                        r"negozi\w*|commess[oa]|venditore|venditrice|mobilificio|la ditta|assistenza|chi me l[' ]?(?:o |a )?(?:ha )?vendut\w|dove l[' ]?(?:o |a )?ho (?:pres|comprat)\w|rimbors\w+|sostitu\w+|cambiarl\w|cambiarmel\w|soldi indietro|(?:ridar\w*|rida(?:nno|te)|riaver\w*|restituir\w*) i (?:miei )?soldi|tocca (?:a me|pagare)|mi tocca|"
                        r"(?:devo|dovrei|vogliono|vuole|far\w*|lo devo) (?:farmi )?pagar\w+|(?:vuole|vogliono|chied\w+) \w+ euro|che (?:posso|devo) fare|che faccio|cosa (?:posso|devo) fare|e tardi|casa madre|produttore|la marca|e normale|lo riporto|la riporto|un[oa]? nuov[oa]\?|pag\w+ io|pretend\w+|colpa mia|arrangiar\w+|rifiut\w+|(?:chiedere|avere|riavere) i soldi)")
_CHI_VENDE = re.compile(r"\b(?:negozi\w*|venditore|venditrice|commess[oa]|mobilificio|assistenza|produttore|casa madre)\b")
_NON_NE_VUOLE_SAPERE = re.compile(r"\b(?:rifiut\w+|non vuole|non vogliono|arrangiar\w+|colpa mia|produttore|casa madre|pag\w+ io|a pagamento|se ne lava|tocca a me|pretend\w+|ripar\w+)\b")
_ARRIVATO = r"(?:arrivat\w|consegnat\w|ricevut\w|mandat\w|spedit\w|inviat\w|recapitat\w)"
_ROTTO = (r"(?:rott\w|in frantumi|crepat\w|ammaccat\w|danneggiat\w|graffiat\w|difettos\w|sbagliat\w|divers\w|incomplet\w|scheggiat\w|spaccat\w|spezzat\w|schiacciat\w|stort\w|in mille pezzi|a pezzi|macchiat\w|vuot\w|manca(?:no|va|vano)?|solo (?:la|il|uno?|una|met[aà]|due)|"
          r"senza (?:un|una|il|la|le|i|gli) \w+)")
_ARRIVATO_MALE = re.compile(rf"\b{_ARRIVATO}\b(?: \S+){{0,14}}? {_ROTTO}\b|\b{_ROTTO} (?:mi )?(?:e|sono) {_ARRIVATO}\b|\b(?:apert[oa]|apro|aprendo|scartat\w) (?:il |la )?(?:pacc\w+|scatol\w+)\b(?: \S+){{0,16}}? {_ROTTO}\b|\bnel (?:pacco|pacchetto)\b(?: \S+){{0,4}}? (?:ho trovato|c'era|c'e) (?:un|uno|una|solo|soltanto)\b|\bnel(?:la)? (?:pacc\w+|scatola|busta)\b(?: \S+){{0,12}}? {_ROTTO}\b|"
                            rf"\b(?:e|sono) {_ARRIVATO} solo\b")
# «Il divano è arrivato con una gamba rotta»: prendeva la scheda di chi non puo' piu' partire. La cosa va detta, se no «mio zio è arrivato con una gamba rotta» (24/12/2026).
_COSA = (r"(?:divan[oi]|poltron[ae]|tavol\w{1,5}|sedi[ae]|lett[oi]|lettin[oi]|armadi\w?|mobil[ei]|mobilett[oi]|comodin[oi]|como|cassettier[ae]|scrivani[ae]|libreri[ae]|scaffal[ei]|panc[ah]e?|sgabell[oi]|materass[oi]|lampad\w+|specchi[o]?|tappet[oi]|cucin[ae]|"
         r"frigo\w*|lavatric[ei]|lavastovigli[ae]|asciugatric[ei]|forn[oi]|cappa|televisor[ei]|tv|stampant[ei]|computer|pc|portatile|tablet|telefon[oi]|cellular[ei]|bici\w*|monopattin[oi]|passeggin[oi]|pentol[ae]|vas[oi]|quadr[oi]|valigi[ae]|occhial[ei]|orologi[o]?|giocattol[oi])")
_LA_COSA_E_ARRIVATA = re.compile(rf"\b{_COSA}\b(?: (?!(?:ma|quando|e)\b)\S+){{0,4}}? (?:e|sono) (?:gia |appena |stat\w )?{_ARRIVATO}\b")
_UN_PEZZO_ROTTO = re.compile(rf"\b{_COSA}\b(?: \S+){{0,4}}? (?:ha|hanno|aveva|avevano|con) (?:un[ao']?|la|il|le|i|due|tre) ?(?:\S+ ){{1,2}}(?:rott|crepat|spaccat|spezzat|scheggiat|difettos|stort)\w\b")
_UN_ALTRO = re.compile(rf"\bordinat\w\b.{{3,80}}?\b(?:me ne|me l[oaie]|mi|ce ne|ci|ne) (?:e|sono|hanno|ha) {_ARRIVATO} (?:un[oa]?|quell[oaie]|il|la|i|le|altr\w+) |\bpres[oaie] (?:su internet|online|sul sito)\b.{{3,80}}?\b(?:me ne|me l[oaie]|mi|ce ne|ci|ne) (?:e|sono|hanno|ha) {_ARRIVATO} un[oa]? |\b{_ARRIVATO} (?:\S+ ){{0,3}}?(?:divers\w|al posto|invece)\b")
_NON_ARRIVA = re.compile(r"\bnon (?:(?:mi|ci|e|sono|si|l'ho) )*(?:ancora |mai |piu )?(?:arrivat\w|arriva\w*|vist\w|consegnat\w|spedit\w|ricevut\w)\b|\bmai (?:arrivat|spedit|consegnat|partit|ricevut)\w\b|\bnon l[' ]?(?:ho|abbiamo) (?:ancora |mai )?ricevut\w|\bnon (?:ho|abbiamo) (?:ancora |mai )?(?:ricevut|vist)\w|"
                         r"\b(?:e )?ancora (?:nulla|niente)\b|\bnessuna (?:spedizione|notizia|traccia)\b|\b(?:tracking|tracciamento) (?:e )?fermo\b|\baspett(?:o|iamo) da\b|\bsto aspettando\b|\bdoveva(?:no)? arrivare\b|\bsito (?:\S+ ){0,3}sparit\w\b|\bnon si (?:e|sono) (?:ancora )?vist\w\b|\bmai arrivat\w\b|\b(?:continuano|continua) a rimandare\b|\bin ritardo\b")
_DICE_CONSEGNATO = re.compile(r"\b(?:risulta\w*|segna\w*|dic\w+ che|tracking|tracciamento)\b(?: (?!non\b)\S+){0,9}? arrivat\w\b|\b(?:risulta\w*|tracciamento|segnat\w|segna\w*|dic\w+|insist\w+|dat[oa] per|c'e scritto|scritto|figura|tracking|app|messaggio|stato|sms)\b(?: \S+){0,9}? (?:consegnat|recapitat|ritirat)\w\b")
_MA_NO = re.compile(r"\bnon (?:l'|ho|abbiamo|c'e|e|mi|ci|ne)\b|\bniente\b|\bnulla\b|\bnessun\w*\b|\bmai\b|\bin casa non\b|\bnon e la mia\b|\bnon (?:esist\w+|ha suonato|era\w*|ero)\b")
_COSE_GROSSE = re.compile(r"\b(?:mobil[ei]|cucin[ae]|divan[oi]|armadi\w*|camerett\w+|(?<!seggiolino )auto|macchina|moto|scooter)\b(?! (?:da|per) )")   # «Mobili, cucina o auto nuova che non arrivano» ha i termini suoi
_SCONTRINO = re.compile(r"\bscontrin\w+|\bricevut[ae]\b|\bfattura\b")
_SENZA = re.compile(r"\b(?:pers\w|persi|buttat\w|smarrit\w|non (?:trovo|ho|abbiamo|ce l'ho)|senza|sbiadit\w|illeggibil\w|sparit\w|chissa dove|non so (?:piu )?dove|scolorit\w)\b")
_PACCO = re.compile(r"\b(?:pacc\w+|scatol\w+|spedizion\w+|ordine|merce|tracking|tracciament\w+)\b")
_REGALO = re.compile(r"\b(?:regal\w+|in dono|sotto l'albero|natale ho ricevut\w)\b")
_CAMBIA = re.compile(r"\bcambi\w+|\brend\w+|\briport\w+|\bsostitu\w+|\bprendere un altr\w|\bscambi\w+|\bres[oi]\b")
_BUONO = re.compile(r"\b(?:solo|soltanto) (?:un )?buono\b|\bbuono (?:e non|invece|al posto|anziche|da spendere)\b")
_NON_TUTTO = re.compile(r"\b(?:personalizzat\w|su misura|incis\w|ricamat\w|intim[oi]|mutand\w+|costum[ei] da bagno|orecchin[oi]|crem[ae]|cosmetic\w+|profum[oi]|trucch\w+|rossett\w+|videogioc\w+|sigillat\w)\b")
_FATTO_PER_LUI = re.compile(r"\b(?:su misura|personalizzat\w|incis\w|ricamat\w)\b")
_RIPARATO = re.compile(r"\b(?:gia|stat\w) (?:stat\w )?(?:riparat\w|aggiustat\w)|\bestension\w+|\bgaranzia (?:a pagamento|in piu|aggiuntiva|estesa)\b")


def _mesi(t: str) -> float | None:
    """Da quanto ce l'ha, in mesi. None se non lo dice."""
    if not (m := _QUANTO_FA.search(t)):
        return None
    n, u = m["n"] or m["n2"], (m["u"] or m["u2"])[:3]
    quanti = _NUMERI.get(n) or int(n)
    return (quanti + (0.5 if m["e"] else 0)) * {"gio": 1 / 30, "set": 0.25, "mes": 1, "ann": 12}[u]


_AFFITTO = re.compile(r"\b(?:affitt\w+|inquilin\w+|locatari\w+|locator\w+|(?:padron|proprietari)\w+ (?:di|della) casa|(?:il|la|al|alla) (?:proprietari|padron)\w+|(?:il|la) (?:mio |mia )?locatrice)\b")
_ROVINATO = re.compile(r"\b(?:bruciat|fulminat|intasat|allagat|marci|scoppiat|consumat|arrugginit|bucat|incrinat)\w+\b|\bperd\w+ (?:acqua|gas|pressione)\b|\b(?:guasto|guasti|riparazion\w+|perdita|infiltrazion\w+|da cambiare|da sostituire|da riparare)\b")
_CHI_PAGA = re.compile(r"\bchi (?:l[oaie] |deve )?(?:pag|ripar|aggiust|cambi|sostitu|ci pens|tocca)\w*|\btocca\w*\b|\bspett\w+\b|\b(?:a|per) (?:carico|spese) (?:mi[oae]|su[oae]|del|dell)|\b(?:devo|deve|dovrei|dovrebbe|devono) (?:\w+ ){0,3}?(?:pag|ripar|aggiust|cambi|sostitu|ripag|comprar|chiamar)\w*|"
                       r"\b(?:non (?:vuole|fa|risponde|interviene|ripara)|dice che (?:devo|tocca|e colpa)|se ne lava)\b|\b(?:pago io|a me|la paga|lo paga|le paga|li paga)\b")


def _chi_e_in_affitto(t: str) -> list[str]:
    """«Nella casa in affitto si è bruciato il forno, tocca a me?»: conta l'affitto, non il forno."""
    if not _AFFITTO.search(t) or re.search(r"\b(?:disdett\w+|sfratt\w+|cauzion\w+|caparr\w+|imbianc\w+|tinteggi\w+|agenzia|registra\w+|cedolare|airbnb|vacanz\w+|scriv\w+)\b", t):
        return []
    if re.search(r"\bmuff\w+\b|\bumidita\b", t):
        return [CON_LA_MUFFA, IN_AFFITTO]
    return [IN_AFFITTO] if (_GUASTO.search(t) or _ROVINATO.search(t)) and _CHI_PAGA.search(t) else []


_PARENTE = (r"(?:padre|madre|papa|babbo|mamma|nonn[oaie]|bisnonn[oa]|fratell\w+|sorell\w+|marito|moglie|compagn[oa]|convivente|suocer[oaie]|zi[oa]|cugin[oa]|cognat[oa]|figli[oa]|nipot\w+|genero|nuora|genitor[ei]|parente|"
            r"familiare)")
# «Mia madre è andata in ferie», «mio padre ci ha lasciato la casa» e «è morto il telefono di mia nonna» non sono un lutto.
_MANCATO = (r"(?:(?:e|sono)(?: appena| purtroppo)? (?:mort\w|mancat\w|decedut\w|scompars\w|venut\w a mancare)\b(?! (?:la luce|l'acqua|il gas|la corrente|la linea))|se (?:n'e|ne e) andat\w\b(?! (?:a|al|alla|in|via|di|da|dal|con|verso)\b)|"
            r"ci ha(?: appena)? lasciat\w\b(?! (?:la|il|lo|i|le|gli|un|una|dei|delle|solo|soldi)\b))")
_E_MORTO = re.compile(rf"\b{_MANCATO}(?: (?:il|la|lo|mi[oa]|nostr[oa]|un|una|uno|anche|ieri|oggi|stanotte|stamattina|sera|notte|purtroppo|improvvisamente|l'altro)){{0,5}} {_PARENTE}\b|\b{_PARENTE}(?: \S+){{0,3}}? {_MANCATO}|"
                      rf"\bho perso (?:mi[oa]|il mio|la mia|un|una) {_PARENTE}\b|\bfuneral\w*\b|\blutto\b")
_DAL_LAVORO = re.compile(r"\b(?:permess\w+|ferie|assent\w+|assenz\w+|giorni (?:liberi|pagati|retribuiti|di lutto))\b|\bquanti giorni (?:ho|abbiamo|posso|mi|ci)\b|\b(?:a casa|assente|via|mancare) dal lavoro\b|\b(?:non andare|andare|tornare) (?:al|a) lavor\w+\b[^.?!]{0,40}\?|"
                         r"\b(?:dovrei|devo|dovevo) lavorare\b|\bmi pagano\b")
# Di chi parla, o che cosa vuole, e' un altro discorso: un messaggio da scrivere, l'eredita', la pensione, un animale, un incidente sul lavoro.
_NON_IL_PERMESSO = re.compile(r"\b(?:scriv\w+|messaggi\w*|condoglianz\w+|eredit\w+|succession\w+|pension\w+|reversibilita|conto|testament\w+|tredicesima|tfr|liquidazione|cane|gatt\w+|assegno|mort\w+ (?:sul|al) lavoro|colf|badante|colleg\w+|dipendent[ei]|"
                              r"bigliett\w+|volo|esame|scuola|fiori|matrimonio)\b")


def _un_lutto(t: str) -> list[str]:
    """«È morto mio nonno e lunedì dovrei lavorare, quanti giorni mi spettano?»: tre, e lo dice la scheda del permesso."""
    return [PER_LUTTO] if _E_MORTO.search(t) and _DAL_LAVORO.search(t) and not _NON_IL_PERMESSO.search(t) else []


def _piana(domanda: str) -> str:
    """Minuscola, senza accenti, uno spazio solo, con le abbreviazioni di chi scrive di fretta per intero. "" se non e' una domanda che si possa guardare."""
    if not isinstance(domanda, str) or not 12 <= len(domanda) <= LUNGA:
        return ""
    t = " ".join(domanda.lower().translate(_ACCENTI).split())
    for cerca, metti in _DI_FRETTA:
        t = cerca.sub(metti, t)
    return t


def schede(domanda: str) -> list[str]:
    """I nomi delle schede sui suoi diritti, la prima e' quella che conta. [] se non e' questo il discorso."""
    if not (t := _piana(domanda)):
        return []
    if (sue := _un_lutto(t) or _chi_e_in_affitto(t)) or _ALTRO.search(t):
        return sue
    comprato, online, negozio = bool(_COMPRATO.search(t)), bool(_ONLINE.search(t)), bool(_NEGOZIO.search(t))
    da_quanto, guasto, garanzia = _mesi(t), bool(_GUASTO.search(t) or _UN_PEZZO_ROTTO.search(t)), bool(_GARANZIA.search(t))
    pacco, rende, non_gli_va = bool(_PACCO.search(t)), bool(_RENDERE.search(t)), bool(_NON_GLI_VA.search(t))
    # Un regalo che non va: se e' rotto, invece, vale la garanzia.
    if _REGALO.search(t) and not (guasto or garanzia) and (_CAMBIA.search(t) or rende) and "buono regalo" not in t:
        return [REGALO]
    if _DICE_CONSEGNATO.search(t) and _MA_NO.search(t) and (comprato or pacco or online):
        return [SEGNATO_CONSEGNATO]
    male = bool(_ARRIVATO_MALE.search(t) or _UN_ALTRO.search(t))
    if garanzia and re.search(r"\be un privato\b", t):
        return [USATO]
    if negozio and "mercatino di natale" in t:
        t = t.replace("mercatino di natale", "")
    if _USATO.search(t) or _PRIVATO.search(t):
        return [USATO] if comprato and "vinted" not in t and (guasto or garanzia or male or rende or re.search(r"\brumore\b|\bnascost\w|\bproblem\w+|\bcrepat\w|\bperfett\w", t)) else []
    if online and comprato and re.search(r"\bne manca\w*\b", t):
        return [ARRIVATO_ROTTO]
    if male and (comprato or online or pacco or "corriere" in t or _LA_COSA_E_ARRIVATA.search(t) or re.search(r"\b(?:mi|ci) hanno (?:consegnat|mandat|portat|spedit)\w|\bho ricevut\w (?:il|la|i|le|un|una|lo|gli)\b|\b(?:mi e|e stat\w|appena) (?:arrivat|consegnat)\w|^arrivat\w (?:il|la|i|le|un|una|lo|gli)\b", t)):
        return [ARRIVATO_ROTTO]
    if _NON_ARRIVA.search(t) and (comprato or pacco or online) and (not guasto or online and not negozio and not garanzia):
        return [MOBILI, MAI_ARRIVATO] if _COSE_GROSSE.search(t) else [MAI_ARRIVATO]
    if _SCONTRINO.search(t) and _SENZA.search(t) and (garanzia or guasto):
        return [SENZA_SCONTRINO, GARANZIA]
    if garanzia and _RIPARATO.search(t):
        return [DOPO_RIPARAZIONE, GARANZIA]
    vecchio = da_quanto is not None and da_quanto > 25
    recente = da_quanto is not None and not vecchio or bool(_RECENTE.search(t))
    if not vecchio and (guasto and (garanzia or (comprato or recente) and _CHE_VUOLE.search(t) or comprato and recente) or garanzia and (_CHE_VUOLE.search(t) or negozio or recente or re.search(r"\b(?:copre|vale|dura|scad\w+)\b", t) and not re.search(r"\b(?:auto|macchina|elettrica|pannell\w+|caldaia|gomme)\b", t))):
        return [GARANZIA]
    if comprato and recente and not vecchio and not (rende or non_gli_va) and _CHI_VENDE.search(t) and _NON_NE_VUOLE_SAPERE.search(t):   # qualunque cosa faccia l'oggetto
        return [GARANZIA]
    if negozio and _BUONO.search(t):
        return [IN_NEGOZIO]
    if not (rende or comprato and non_gli_va and "come faccio" in t):
        return []
    if _FATTO_PER_LUI.search(t) and not negozio:
        return [NON_SI_RENDE, RIPENSARCI]
    if negozio and not re.search(r"\bon ?-?line\b|\binternet\b|\bsito\b|\bspedi\w+", t):
        return [IN_NEGOZIO]
    if online and (comprato or non_gli_va):
        return [RIPENSARCI, NON_SI_RENDE] if _NON_TUTTO.search(t) else [RIPENSARCI]
    return [IN_NEGOZIO, RIPENSARCI] if comprato and (non_gli_va or "ripens" in t or "cambiato idea" in t) else []


_PRESO_DA_QUALCUNO = re.compile(r"\b(?:consegnat\w|spedit\w|recapitat\w|ricevut\w|corriere|spedizione|scontrino|etichett\w|cartellino)\b")
_QUALCOSA_NON_VA = re.compile(r"\b(?:rott\w|romp\w+|guast\w+|difett\w+|problem\w+|danneggiat\w|rovinat\w|soldi|rimbors\w+|cambi\w+|ripar\w+|aggiust\w+|sostitu\w+|restitu\w+|reclam\w+|dirit\w+|sbagliat\w|manca\w*|indietro|truff\w+|sparit\w|pentit\w|ripensa\w+|"
                              r"non (?:e|sono) (?:quell\w|come|il|la)|non (?:\w+ )?(?:funzion|arriv|va|vanno|serv|piac)\w*|divers\w)\b")


def possibili(domanda: str) -> list[str]:
    """Le schede che possono c'entrare quando qualcosa di comprato non va, ma schede() non ha capito che cosa: le frasi sono troppe per metterle tutte in una regola, e fra poche
    schede sceglie l'AI svelta. Al massimo quattro, prima le piu' probabili."""
    if not (t := _piana(domanda)) or _ALTRO.search(t):
        return []
    online, negozio, pacco, regalo = bool(_ONLINE.search(t)), bool(_NEGOZIO.search(t)), bool(_PACCO.search(t)), bool(_REGALO.search(t))
    guasto, rende = bool(_GUASTO.search(t) or _GARANZIA.search(t) or re.search(r"\b(?:ripar|aggiust|rott|guast|difett)\w*", t)), bool(_RENDERE.search(t) or _NON_GLI_VA.search(t))
    if not (_COMPRATO.search(t) or online or pacco or regalo or _GARANZIA.search(t) or _CHI_VENDE.search(t) or _PRESO_DA_QUALCUNO.search(t)) or not (
            guasto or rende or _QUALCOSA_NON_VA.search(t) or _NON_ARRIVA.search(t) or _ARRIVATO_MALE.search(t) or _UN_ALTRO.search(t) or _DICE_CONSEGNATO.search(t)):
        return []
    in_viaggio = pacco or bool(_PRESO_DA_QUALCUNO.search(t)) or online
    nomi = [n for n, vale in ((REGALO, regalo), (USATO, _USATO.search(t) or _PRIVATO.search(t)), (SENZA_SCONTRINO, _SCONTRINO.search(t) and _SENZA.search(t)), (SEGNATO_CONSEGNATO, in_viaggio and _DICE_CONSEGNATO.search(t)),
                              (GARANZIA, guasto), (MAI_ARRIVATO, in_viaggio and _NON_ARRIVA.search(t)), (ARRIVATO_ROTTO, in_viaggio), (RIPENSARCI, online and (rende or not guasto)), (IN_NEGOZIO, negozio and (rende or not guasto)),
                              (GARANZIA, not guasto), (IN_NEGOZIO, rende)) if vale]
    return list(dict.fromkeys(nomi))[:4]
