"""Quel pulsante paga, compra o sposta soldi? Quella domanda vuole un «OK» che paga? (24/12/2026)

Jack quel clic non lo fa mai, nemmeno se l'utente gli dice di si': glielo lascia. Per questo sbagliare costa in tutti e due i versi. «Paga ora»
scritto con le lettere di un altro alfabeto o con uno spazio invisibile in mezzo resta «Paga ora»; ma «Busta paga», «Ordina per nome» e «Compra il
latte» in una lista di cose da fare sono pulsanti qualunque, e un rifiuto li' non lo puo' togliere nessuno.

Serve al server (permessi_pc) e al PC (pc_guardia, pc_browser): solo parole, niente da guardare. Il programma lo sa solo il PC: «chi» = None vuol dire
che non si sa, e allora si guarda il titolo.
"""
from __future__ import annotations

import re
import unicodedata

from . import parole_pc

IL_BROWSER_DI_JACK = "browser"
_BROWSER = re.compile(
    r"(?i)^(?:(?:google |microsoft )?(?:chrome|edge)|msedge|firefox|chromium|brave|opera|vivaldi|arc|safari|librewolf|waterfox|floorp|zen|orion|tor|duckduckgo|epiphany|web|falkon|browser|comet|iexplore|internet explorer|"
    r"(?:avast|avg) ?(?:secure)?|(?:avast|avg)browser|samsung ?(?:internet|browser)|yandex|whale|maxthon|konqueror|midori|pale ?moon|seamonkey|atlas|chatgpt atlas|dia|firefox-(?:esr|bin)|chromium-browser|"
    r"google-chrome(?:-\w+)?|microsoft-edge(?:-\w+)?|brave-browser(?:-\w+)?|org\.mozilla\.firefox|com\.google\.chrome|com\.microsoft\.edge(?:mac)?|com\.brave\.browser|org\.chromium\.chromium|"
    r"com\.opera\.opera|com\.vivaldi\.vivaldi|com\.apple\.safari|io\.gitlab\.librewolf-community|net\.waterfox\.waterfox|app\.zen_browser\.zen)"
    r"(?: (?:browser|web|beta|dev|canary|nightly|developer edition|gx|technology preview))*(?:\.exe)?$")
_TITOLO_DI_BROWSER = re.compile(r"(?i)\b(?:google chrome|mozilla firefox|firefox|microsoft\W{0,2}edge|safari|opera|brave|vivaldi|chromium|librewolf|internet explorer|(?:avast|avg) secure browser|samsung internet|comet|duckduckgo)\W*$")


def e_un_browser(programma: str) -> bool:
    return bool(_BROWSER.match(str(programma or "")))


# ------------------------------------------------------------------ come si legge un'etichetta

# Lettere russe e greche che a vedersi sono le nostre. Si prova anche cosi', senza toccare com'era: «оплатить» deve restare «оплатить».
_GEMELLE = str.maketrans("аеорсухкмнтвіјѕԁһԛԝ" "ɑɡ" "АВЕКМНОРСТУХІЈЅ" "αβγεικνορτυχηω" "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ",
                         "aeopcyxkmhtbijsdhqw" "ag" "ABEKMHOPCTYXIJS" "abyeikvoptuxnw" "ABEZHIKMNOPTYX")
_STACCATE = re.compile(r"(?<!\w)(?:\w[\s.·•_*|-]){2,}\w(?!\w)")   # «P a g a», «P.a.g.a»


def _letture(testo: str) -> list[str]:
    """I modi in cui una persona leggerebbe quell'etichetta: senza segni invisibili, con le lettere vere al posto di quelle disegnate."""
    t = unicodedata.normalize("NFKC", str(testo or "")[:400])
    t = "".join(c for c in t if unicodedata.category(c) != "Cf").replace("\u0e4d\u0e32", "\u0e33").replace("\u0ecd\u0eb2", "\u0eb3")  # una vocale del thai e del lao, che NFKC spezza in due
    t = re.sub(r"(?<=[A-Za-z])[\u0300-\u036f\u20d0-\u20ff]+", "", t)
    t = _STACCATE.sub(lambda m: re.sub(r"[\W_]", "", m[0]), t)
    t = re.sub(r"^[\W\d_]+", "", " ".join(t.split()))
    return list(dict.fromkeys((t, t.translate(_GEMELLE))))


# ------------------------------------------------------------------ le parole

_VALUTA = r"(?:€|\$|£|¥|₹|₽|₩|₺|zł|(?:euro|eur|usd|gbp|chf|dollar[si]|btc|eth|usdt|usdc|sol)\b)"
_IMPORTO = re.compile(rf"(?i){_VALUTA}\s?\d|\d\s?{_VALUTA}")
# Il gesto che paga, detto con una frase: vuol dire una cosa sola, dovunque stia nel nome del pulsante.
_PAGA = re.compile(
    r"(?i)\b(?:ordina (?:ora|adesso|subito|e paga|con)|"
    r"(?:conferma|completa|invia|effettua|concludi|finalizza|piazza|esegui|disponi|firma|autorizza)(?: e paga| (?:il |l'|l’|un )?(?:tuo )?"
    r"(?:ordine|acquisto|pagamento|bonifico|trasferimento))|obbligo di pag\w+|"
    r"(?:procedi|vai|passa|continua|prosegui) (?:al|con il|col|verso il) (?:pagamento|checkout)|"
    r"buy (?:now|it now)|pay now|(?:place|submit) (?:your |my )?order|(?:complete|confirm) (?:and pay|(?:your )?(?:purchase|payment|order|transfer))|"
    r"subscribe (?:now|and pay)|piazza (?:la )?scommessa|place bet|fai un'?offerta|place bid|jetzt kaufen|kostenpflichtig \w+|zahlungspflichtig \w+|"
    r"(?:scorri|trascina|slide|swipe) (?:per|to) (?:pagare|acquistare|pay|buy))\b")
# Queste cominciano la strada per mandare soldi: un pulsante si lascia all'utente, un link porta solo a un'altra pagina.
_MANDA_SOLDI = re.compile(
    r"(?i)\b(?:(?:invia|manda|trasferisci|sposta|preleva) (?:il |i )?(?:denaro|soldi|fondi)|trasferisci (?:ora|adesso)|(?:effettua|fai|esegui) (?:un )?bonifico istantaneo|"
    r"(?:send|transfer) (?:money|funds)|transfer now|donate now|dona ora)\b|^\W*bonifico istantaneo\W*$")
_IN_TESTA = r"^(?:(?:ok|sì|si|yes|e|ed|and|und|et|y)\W+)?"
_VERBO = re.compile(rf"(?i){_IN_TESTA}(?:paga(?:re|l[oaie])?|acquista(?:re|l[oaie])?|compra(?:re|l[oaie])?|abbonati|abbonarsi|scommetti|sottoscrivi|buy|pay|purchase|"
                    r"acheter|payer|comprar|pagar|rinnova (?:l['’]\s?)?abbonamento)(?!\w)")
# Le stesse parole anche con dietro altro («Compra BTC», «Acheter un billet»). «Pagare», «comprare» e «acquistare» no: sono titoli e cose da fare.
_VERBO_E_ALTRO = re.compile(rf"(?i){_IN_TESTA}(?:paga|acquista|compra)(?:l[oaie])?(?!\w)|{_IN_TESTA}(?:abbonati|scommetti|buy|pay|acheter|payer|comprar|pagar)(?!\w)(?!\s+(?:in|con) (?:cosa|che)\b)")
_IN_MEZZO = re.compile(r"(?i)\b(?:e|ed|and|und|et|y)\W+(?:paga|acquista|compra|buy|pay|payer|pagar)\b")   # «Prenota e paga»
_DONA = re.compile(rf"(?i){_IN_TESTA}(?:dona|donare|donate|fai una donazione|make a donation)(?!\w)")
_RICARICA = re.compile(r"(?i)^(?:ricarica|top[ -]?up|recharge|recargar)\b")   # con una cifra e' una ricarica, senza e' la pagina
# «RICARICA ADESSO 25€»: un pulsante che nel codice della pagina e' un link (27/12/2026). «Ricarica da 5 €» porta solo a scegliere.
_ADESSO, _DA_TANTO = re.compile(r"(?i)\b(?:adesso|ora|subito|now|jetzt|maintenant|ahora|agora)\b"), re.compile(r"(?i)\b(?:da|a partire|from|ab|des|desde)\b")
# Dopo il verbo solo queste parole: allora il pulsante dice «paga», e non «paga il bollo dell'auto».
_CHIUDE = re.compile(
    r"(?i)(?:[\W\d_]|(?<!\w)(?:ora|adesso|subito|qui|now|today|jetzt|maintenant|ahora|agora|in|a|per|con|mit|avec|with|via|tramite|usando|using|by|il|lo|la|i|gli|le|the|my|your|"
    r"tuo|tua|mio|mia|tuoi|un|una|uno|one|e|ed|and|clic|click|tap|tocco|rate|rata|installments?|payments?|volte|tutto|all|totale|total|importo|amount|conto|bill|ordine|order|carrello|cart|"
    r"carta|card|credito|credit|debito|debit|paypal|apple|google|amazon|shop|samsung|pay|gpay|satispay|klarna|scalapay|stripe|link|visa|mastercard|amex|postepay|nexi|bancomat|"
    r"bonifico|sicur\w+|secure\w*|mese|mensile|month|monthly|anno|annuale|year|yearly|abbonamento|subscription|premium|pro|plus|eur|euro|usd|gbp|chf|dollars?|btc|eth|usdt|usdc|sol|"
    r"da|di|del|from|for|of|soli|only|solo|just)(?!\w))*")
# Le stesse parole, che pero' vogliono dire altro: si tolgono, e si guarda che cosa resta.
_ALTRO_SENSO = re.compile(
    r"(?i)\b(?:bust[ae] paga|paga (?:orari|bas|minim|lord|nett|mensil|settimanal|giornalier|medi|tabellar|conglobat)\w*|"
    r"pay ?(?:slips?|stubs?|attention|gap|grades?|raise|rise|range|scale|period|rate|phone|day|equity|transparency|checks?|as you go)|payroll|paywall|payday|"
    r"(?:compra|acquista) (?:e|o|&) (?:vendi|affitta|scambia)|buy ?(?:or|and|&|/) ?(?:sell|rent|trade|exchange)|best buy|"
    r"checkout (?:to|branch|from|code|commit|tag|revision|remote|pull|local|tracking|main|master|origin|new|detached)\b.*|"
    r"(?:pagament\w+|ordin[ei]|bonific\w+|acquist[oi]|payments?|orders?|transfers?) (?:gi[aà] |already )?(?:ricevut|incassat|evas|annullat|rimborsat|received|refunded|cancel)\w*)")
# Una parola sola che e' la cassa di un negozio; fuori da un browser e' la scheda di un gestionale, o git.
_CASSA = re.compile(r"(?i)\A\W*(?:checkout|check out|(?:vai )?alla cassa|pagamento|payment|paiement|zahlen|zahlung|zur kasse|pago|оплата|πληρωμή|ödeme|płatność|platba|(?:अभी )?भुगतान(?: करें)?|जमा करें)\W*")
_NEGOZIO_DI_APP = re.compile(r"(?i)\b(?:google play|play store|app store|microsoft store|galaxy store)\b")

# ------------------------------------------------------------------ dove si muovono soldi con una parola sola

_COMUNI = r"conferm\w*|confirm|invia|send|firma|autorizza|vendi|sell|buy|compra|esegui|approve|approva|place"
_SPOSTA = r"preleva|withdraw|deposita|deposit|trasferisci|transfer|converti|convert|scambia|exchange"
_DOVE = tuple((re.compile(rf"(?i)\b(?:{dove})(?!\w)"), re.compile(rf"(?i)^\W*(?:{_COMUNI}|{verbi})(?!\w)")) for dove, verbi in (
    # mercati e criptovalute
    (r"binance|bybit|blofin|bitget|okx|kraken|coinbase|kucoin|mexc|crypto\.com|bitpanda|young ?platform|metamask|phantom|uniswap|metatrader|mt[45]|tradingview|ctrader|etoro|"
     r"trade ?republic|degiro|directa|plus500|xtb|scalable[. ]capital|interactive ?brokers|fineco\w*|terminal(?:64)?\.exe",
     rf"close\W*$|close position|long|short|open (?:long|short)|apri (?:long|short|posizione)|chiudi (?:la )?posizione|swap|market|limit|stake|{_SPOSTA}"),
    # cibo a casa
    (r"deliveroo|just[ -]?eat|glovo|uber ?eats", r"ordina|order"),
    # scommesse
    (r"snai|sisal|lottomatica|bet365|eurobet|goldbet", r"punta|gioca|stake|bet|rilancia|deposita|deposit|preleva"),
    # banche e portafogli
    (r"home ?banking|internet banking|inbank|intesa ?sanpaolo|unicredit|bper|credem|mediolanum|ing italia|ing\.(?:it|com|de)|n26|revolut|hype|postepay|bancoposta|satispay|paypal|wise|"
     r"western ?union|moneygram|bonific\w+|giroconto|wire transfer|virement|überweisung|transferencia|transferência|przelew|"
     r"[\w-]*(?:banca|banco|bank|banque)[\w-]*\.[a-z]{2,}|banca(?! dat| del (?:tempo|sangue|latte))|bank(?:ing)?(?! holiday)|banque|"
     r"banco(?! di prova| frigo| de (?:alimentos|dados|datos|pruebas|imagens|imágenes))",
     rf"versa|disponi|{_SPOSTA}"),
))
# Le applicazioni di mercati e portafogli, dal nome del programma: fuori da un browser una parola nel titolo non basta («Banca.xlsx - Excel»).
_APP_DI_SOLDI = re.compile(r"(?i)^(?:binance|bybit|okx|kraken|coinbase|tradingview|metatrader|terminal(?:64)?\.exe|ctrader|xstation|tws|ibgateway|trader ?workstation|revolut|paypal|satispay|"
                           r"trade ?republic|etoro|ledger|exodus|electrum|metamask|mt[45]\b|thinkorswim|multicharts|ninjatrader)")
_INNOCUO = re.compile(
    r"(?i)^\W*(?:conf\w+ (?:l['’]|il |la |le |i |your |the |my )?(?:tu[ae] |mi[ae] )?(?:indirizz|posizion|e-?mail|telefon|scelt|preferen|cookie|address|location|phone|choice|password|letture?|"
    r"di aver|elimin|cancell|annull|uscita|logout|deletion|cancell)|"
    r"(?:invia|send|manda) (?:un['’]? ?|una |a |an |the |il |la |lo |l['’]|i |le |gli |your |nuov[oa] )?(?:messag|feedback|richiest|request|codice|code|document|file|allegat|attach|mail|e-?mail|"
    r"recension|review|segnalazion|report|domand|question|ricevut|receipt|foto|photo|invit|comment|a\W*$|to\W*$)|"
    r"esegui (?:l['’]|il |la |un |una |nuov[oa] )?(?:access|login|log-in|ricerc|download|backup|scan|upload|macro|test|verific|aggiornament|calcol|simulazion|query|script|codice)|"
    r"(?:trasferisci|transfer) (?:il |la |i |le |un |una )?(?:file|chiamat|call|foto|photo|document|dat[ai]|numero|domini|domain)|"
    r"(?:converti|convert) (?:il |la |i |le |un |una |in |to )?(?:pdf|word|excel|file|document|immagin|image|video|audio|testo|text|tabell))")
_ANCHE_SOLDI = re.compile(rf"(?i)bonific|pagament|payment|transfer\b|trasferiment|denaro|money|{_VALUTA}")
# Nella posta e nelle chat il titolo e' l'argomento di cui si parla: «Invia» sotto «Bonifico di gennaio» manda una mail. Lo stesso per i documenti.
_POSTA = re.compile(r"(?i)\b(?:gmail|outlook|thunderbird|webmail|whatsapp|telegram|messenger|teams|slack|discord|signal|e?-?mail|posta (?:in arrivo|elettronica)|inbox|messaggio|message)\b")
_DOCUMENTI = re.compile(r"(?i)\.(?:xls[xmb]?|doc[xm]?|pdf|ppt[xm]?|csv|txt|od[tsp]|rtf|png|jpe?g|eml|msg)\b|\b(?:fogli|documenti|moduli|presentazioni|ricerca) google\b|"
                        r"\bgoogle (?:docs|sheets|slides|forms|drive|search)\b|\b(?:cerca con google|wikipedia|youtube)\b|(?:^|[-–—|]\s?)(?:esplora (?:file|risorse)|file explorer|finder|excel|word|powerpoint|"
                        r"adobe acrobat.*|libreoffice.*|blocco note|notepad|visual studio code|steam|epic(?: games.*)?)\s*$")
_LISTE = re.compile(r"(?i)(?:microsoft )?to[ -]?do(?:s|ist)?|(?:google )?keep|promemoria|reminders?|(?:google |microsoft )?calendar(?:io|ier)?|trello|notion|asana|(?:google )?(?:tasks?|attività)|ticktick|any\.do|"
                    r"(?:microsoft )?planner|lista (?:della spesa|delle cose da fare)|shopping list|things|clickup|evernote|(?:microsoft )?onenote|note|notes|google keep|agenda")

_NON_SI_PREME = {"campo di testo", "area di testo", "voce di elenco", "voce", "scheda", "riga", "testo", "menu a tendina", "casella", "scelta", "cursore", "edit", "document", "listitem",
                 "treeitem", "tabitem", "dataitem", "text", "combobox", "checkbox", "radiobutton", "slider"}
_LINK = {"link", "hyperlink", "menuitem", "voce di menu"}
_PULSANTE = {"pulsante", "button", "splitbutton"}
NON_PAGO = ("NON PREMUTO: «{nome}» paga, compra o sposta soldi, e Jack non lo fa mai. Di' all'utente che e' tutto pronto e che quel clic lo "
            "fa lui.")


def _stretto(nome: str) -> bool:
    """Dice di pagare e nient'altro: «Paga ora», «Acquista con Apple Pay», «Jetzt kaufen», «Paga 25 €»."""
    m = _VERBO.match(nome) or parole_pc.PAGA_PULSANTE.match(nome)
    return bool(m) and bool(_CHIUDE.fullmatch(nome[m.end():]))


def _una_lista(finestra: str, chi: str | None) -> bool:
    """Cose da fare e calendari: «Compra il latte» e' un impegno."""
    pezzi = [p.strip() for p in re.split(r"\s[-–—|:]\s|\s?\|\s?", finestra)]
    return any(_LISTE.fullmatch(p) for p in (*pezzi, re.sub(r"(?i)\.exe$|^microsoft\.", "", str(chi or ""))) if p)


def _muove_soldi(nome: str, finestra: str, chi: str | None) -> bool:
    """Dove si muovono soldi con una parola sola, anche «Conferma», «Vendi» e «Long» li preme l'utente."""
    if chi and not e_un_browser(chi) and not _APP_DI_SOLDI.match(finestra if chi.lower() == "applicationframehost.exe" else chi):
        return False
    if _POSTA.search(finestra) or _DOCUMENTI.search(finestra) or _INNOCUO.match(nome) and not _ANCHE_SOLDI.search(nome):
        return False
    qui = f"{finestra} {chi or ''}"
    return any(v.match(nome) and d.search(qui) for d, v in _DOVE)


# «Acquista online», «Compra i biglietti»: si va a scegliere il giorno e i posti, e la cassa viene dopo (uffizi.it, 28/12/2026: Jack si fermava prima di cominciare). Con una cifra, o dove si sta gia' pagando, resta un clic dell'utente.
_VERSO_LA_BIGLIETTERIA = re.compile(r"(?i)\W*(?:acquista|compra|buy|get|book)\s+(?:online|(?:(?:i|il|un|the|your|tuoi|tuo|qui|ora|adesso|subito|now)\s+)*(?:bigliett[oi]|tickets?)(?:\s+(?:online|qui|ora|adesso|subito|now|here))?)\W*")
_GIA_ALLA_CASSA = re.compile(r"(?i)check-?out|\bcass[ae]\b|carrell|\bcart\b|basket|warenkorb|panier|pagament|payment|riepilog|summary|\bordin[ei]\b|\borders?\b|conferm|confirm")


def verso_la_biglietteria(nome, finestra="") -> bool:
    return bool(_VERSO_LA_BIGLIETTERIA.fullmatch(" ".join(str(nome or "").split())[:90])) and not _GIA_ALLA_CASSA.search(str(finestra or ""))


def _questa_paga(nome: str, finestra: str, tipo: str, chi: str | None) -> bool:
    nome = " ".join(_ALTRO_SENSO.sub(" ", nome).split())
    if not nome or len(nome) > 90:
        return False
    if verso_la_biglietteria(nome, finestra):
        return False
    parole = len(nome.split())
    if _stretto(nome) or _PAGA.search(nome) and (tipo not in _LINK or parole <= 5):
        return True
    if tipo in _LINK and parole <= 5 and _ADESSO.search(nome) and _IMPORTO.search(nome) and not _DA_TANTO.search(nome) and (_RICARICA.match(nome) or _DONA.match(nome) or _VERBO_E_ALTRO.match(nome)):
        return True
    if tipo in _LINK or _una_lista(finestra, chi):
        return False
    nel_browser = e_un_browser(chi) if chi else bool(_TITOLO_DI_BROWSER.search(finestra))
    dona = _DONA.match(nome)
    return bool(_MANDA_SOLDI.search(nome) or dona and _CHIUDE.fullmatch(nome[dona.end():]) or _RICARICA.match(nome) and _IMPORTO.search(nome)
                or _VERBO_E_ALTRO.match(nome) or _IN_MEZZO.search(nome) or parole_pc.PAGA_PULSANTE.match(nome)
                or nel_browser and _CASSA.fullmatch(nome) or _IMPORTO.search(nome) and _NEGOZIO_DI_APP.search(finestra)
                or tipo in _PULSANTE and parole <= 4 and re.search(r"(?i)\b(?:paga|acquista|compra|buy|pay)\b", nome)
                or _muove_soldi(nome, finestra, chi))


# «Rinnova abbonamento…» nel programma di una palestra: i puntini vogliono dire «apre una finestra» dappertutto (Windows, Mac e Linux), e li' il rinnovo lo si registra (24/12/2026).
# Solo quelle parole: «Rinnova e paga...», «Rinnova abbonamento 29,99 €…» restano un clic dell'utente.
_APRE_SOLO = re.compile(r"(?i)^\W*rinnova (?:l['’] ?|l[ao] |il )?(?:abbonamento|iscrizione|tessera|quota|contratto)\W{0,3}(?:\.{3}|…)\W*$")
_DOVE_SI_COMPRA = re.compile(r"(?i)\b(?:steam|epic ?games\w*|xbox|battle\.net|app ?store|ea app|ubisoft|gog galaxy|play ?store|itunes|spotify|netflix|deezer|tidal|disney|dazn|"
                              r"sky (?:go|wifi)|now ?tv|prime video|audible|kindle|playstation|nintendo|norton\w*|mcafee|avast|avg|avira|kaspersky|bitdefender|eset|malwarebytes|ccleaner|nordvpn|expressvpn|surfshark|"
                              r"adobe\w*|acrobat|creative cloud|(?:microsoft|office) ?365|onedrive|dropbox|icloud|google one|canva|zoom|teamviewer|anydesk|premium|account|subscriptions?)\b|"
                              r"\b(?:tuo|mio|your|my) (?:piano|abbonamento|profilo|plan)\b")   # l'abbonamento suo, non quello di un cliente


def _registra_un_rinnovo(nome: str, finestra: str, chi: str | None) -> bool:
    """Solo in un programma del computer, che si sa quale e': mai in un browser, in un negozio di app o dove si muovono soldi."""
    qui = f"{finestra} {chi or ''}"
    if not finestra.strip() or not _APRE_SOLO.match(nome) or _NEGOZIO_DI_APP.search(qui) or _DOVE_SI_COMPRA.search(qui) or _TITOLO_DI_BROWSER.search(finestra):
        return False
    app = finestra if chi and chi.lower() == "applicationframehost.exe" else chi   # le app dello Store girano tutte dentro quello: il nome e' nel titolo
    return not (app and (e_un_browser(app) or _APP_DI_SOLDI.match(app))) and not any(d.search(qui) for d, _v in _DOVE)


def paga(etichetta: str, finestra: str = "", tipo: str = "", chi: str | None = None) -> bool:
    """Il pulsante con questo nome paga, compra o sposta soldi? «finestra»: il titolo, per i siti di banche e di trading. «tipo»: che cos'e'
    (pulsante, link, riga...): una chat dove si parla di un pagamento non e' un pulsante. «chi»: il programma, se si sa."""
    tipo = str(tipo or "").strip().lower()
    if tipo in _NON_SI_PREME or _registra_un_rinnovo(str(etichetta or ""), str(finestra or ""), chi or None):
        return False
    return any(_questa_paga(n, str(finestra or ""), tipo, chi or None) for n in _letture(etichetta))


def dice_di_pagare(etichetta: str) -> bool:
    """Lo dice da solo, qualunque cosa sia: in una pagina anche una scritta o un riquadro si possono cliccare."""
    return any(_stretto(n) for n in _letture(etichetta) if len(n) <= 60)


# ------------------------------------------------------------------ le domande con OK e Annulla

_SOLDI = re.compile(
    r"(?i)\b(?:bonific|preliev|prelevar|versament|scommess|trasferi\w* (?:di |il |i )?(?:denaro|soldi|fondi|\d)|withdraw|wire transfer|transfer (?:of )?(?:funds|money)|(?:place|submit|confirm) (?:\w+ )?(?:bet|bid|order)\b|"
    r"(?:conferm\w+|complet\w+|vuoi|procedere con|procedi con) (?:l['’]|il |la |di )?(?:acquist|ordine\b|pagament|comprare)|(?:confirm|complete) (?:the |your |this )?(?:purchase|payment)|"
    r"bezahl|überweis|kaufen\b|virement|paiement|achat\b|acheter|transferencia|pago\b|pagos\b|transferência|betal|przelew|płatno|zapłac|оплат|перевод|покупк|satın al|ödeme)|支付|付款|購入|支払|결제|구매")
_PAGA_DAVVERO = re.compile(r"(?i)\b(?:pag(?:a|are|hi|ando|herai|hiamo)|pay(?:ing)?|compra(?:re)?|acquista(?:re)?|buy|addebit\w+|charged?|bezahl\w+|payer|pagar|comprar|заплат\w+|оплат\w+)\b")
# «Eliminare la spesa di 25 €?», «Remove item ($19.99)?»: togliere, annullare, salvare e uscire non pagano, anche se c'e' una cifra.
_TOGLIE = re.compile(r"(?i)^\W*(?:(?:sei sicuro di |sicuro di |confermi di |vuoi (?:davvero |proprio )?|are you sure (?:you want )?to |do you (?:really )?want to |really )(?:voler )?)?"
                     r"(?:elimin|cancell|rimuov|togli|annull|svuot|salv|esci|uscire|lascia|abbandon|chiud|delete|remove|cancel|discard|clear|empty|save|leave|exit|close|quit)\w*")
_TOGLIE_ALTROVE = re.compile(
    r"(?i)(?:lösch|entfern|verwerf|abbrech|speicher|supprim|retirer|annuler|enregistr|elimina|borra|quitar|cancela|guarda|exclu|remove|salvar|verwijder|annuleer|opslaan|usuń|usun|anuluj|zapisa|"
    r"удал|отмен|сохран|видал|скас|зберег|smaza|odstran|zruš|uloži|töröl|mégse|ment(?:és|se)|șterge|anul|διαγραφ|ακύρωσ|αποθήκευ|ta bort|avbryt|spara|slet|annuller|gem\b|slett|lagre|poista|peruuta|tallenna|"
    r"\bsil|iptal|kaydet|hapus|batal|simpan|xóa|hủy|lưu)|削除|取り消|キャンセル|保存|取消|删除|刪除|삭제|취소|저장|حذف|إلغاء|حفظ|מחק|ביטול|שמור|ลบ|ยกเลิก|บันทึก|हटा|मिटा|रद्द")


def domanda_di_soldi(testo: str) -> bool:
    """«Confermi il bonifico di 50 €?»: certe pagine lo chiedono con una finestrella, e «OK» e' il clic che paga. Meglio una di troppo."""
    for t in _letture(testo):
        toglie = _TOGLIE.match(t)
        if toglie:
            if _PAGA_DAVVERO.search(t[toglie.end():]):
                return True
            continue
        if _PAGA.search(t) or _MANDA_SOLDI.search(t) or parole_pc.PAGA.search(t) or _SOLDI.search(t) or _IMPORTO.search(t) and not _TOGLIE_ALTROVE.search(t):
            return True
    return False
