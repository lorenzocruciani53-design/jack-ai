"""Che cosa succede davvero premendo quel pulsante: paga, elimina, manda, impegna (27/12/2026).

Nella guida «clicca qui» c'e' «Fallo tu»: Jack preme al posto dell'utente. Su quello che costa soldi, che non si annulla, che parte davvero o che firma
qualcosa non ci deve mai essere, e il nome da solo non basta a saperlo: «Conferma» accanto al numero della carta paga, «Chiudi account» non e' «Chiudi»,
«Sì» sotto a «Vuoi eliminare l'account?» elimina. Quando non si e' sicuri la risposta e' «tuo»: il clic resta all'utente, senza allarmi.

Una regola sola per la guida sul server (guida.pericolo), per il PC prima di premere (pc_guida) e per le mani di Jack (pc_browser): solo parole, niente
da guardare. Le parole che pagano dovunque stanno in chi_paga.py.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from . import chi_paga, parole_pc, pc_pagina
from .pc_pagina import piano

GRAVI = ("paga", "elimina", "manda")   # quelli che l'utente deve aver chiesto lui
_CASELLE = ("casella", "scelta")
_LINK = ("link", "voce di menu", "voce", "voce di elenco", "scheda")

# ------------------------------------------------------------------ di chi e' un sito

# Posti dove chiunque si apre un sito in cinque minuti: di chi e' lo dice quello che c'e' davanti. «poste.altervista.org» non e' delle Poste, e dire solo «altervista.org» lo nasconde.
DI_TUTTI = frozenset("""altervista.org web.app firebaseapp.com github.io gitlab.io netlify.app vercel.app pages.dev workers.dev r2.dev herokuapp.com onrender.com surge.sh glitch.me repl.co replit.app replit.dev fly.dev up.railway.app
azurewebsites.net azurestaticapps.net cloudfront.net amplifyapp.com s3.amazonaws.com blogspot.com blogspot.it wordpress.com wixsite.com wixstudio.com weebly.com weeblysite.com webnode.it webnode.page webnode.com jimdosite.com jimdofree.com
square.site strikingly.com mystrikingly.com webflow.io framer.website framer.app framer.ai notion.site carrd.co godaddysites.com myshopify.com tumblr.com over-blog.com 000webhostapp.com infinityfreeapp.com rf.gd byethost.com
hostingersite.com ngrok.io ngrok.app ngrok-free.app trycloudflare.com loca.lt duckdns.org ddns.net hopto.org zapto.org dyndns.org blogfree.net forumfree.it forumcommunity.net canva.site my.canva.site softr.app bubbleapps.io
streamlit.app gitbook.io readthedocs.io hf.space lovable.app base44.app bolt.host typeform.com jotform.com beehiiv.com substack.com mailchimpsites.com hubspotpagebuilder.com plesk.page cloudaccess.host uk.com it.com eu.com""".split())
_IN_DUE = ("co", "com", "gov", "org", "net", "edu", "ac", "gob", "gouv", "or", "ne", "go")   # «verdolini.co.uk», «inps.gov.it»
ENTI = ("comune", "provincia", "regione", "cittametropolitana", "asl", "ats", "ulss", "ordine", "questura")   # «comune.latina.it»: «latina.it» non vuol dire niente
_CI_SCRIVE_CHIUNQUE = re.compile(r"(?:sites\.google\.com/(?:view|site)/[^/]+|docs\.google\.com/forms)")


def casa(url) -> str:
    """Il sito vero di un indirizzo, com'e' da leggere prima di scrivere una password: «conto.verdolini.it» → «verdolini.it», «netflix.com.accesso-sicuro.xyz» → «accesso-sicuro.xyz»."""
    dove = urlsplit(str(url or "")[:2000])
    ospite = (dove.hostname or "").lower().rstrip(".").removeprefix("www.")
    pezzi = ospite.split(".")
    if len(pezzi) <= 2 or re.fullmatch(r"[\d.]+", ospite):
        return ospite
    if suo := _CI_SCRIVE_CHIUNQUE.match(ospite + dove.path):
        return suo[0]
    quanti = 4 if ".".join(pezzi[-3:]) in DI_TUTTI else 3 if len(pezzi[-1]) == 2 and pezzi[-2] in _IN_DUE or ".".join(pezzi[-2:]) in DI_TUTTI or pezzi[-1] == "it" and pezzi[-3] in ENTI else 2
    return ".".join(pezzi[-quanti:])


def di_un_altro(url, qui) -> str:
    """Il sito di un riquadro, se non e' quello della pagina che lo contiene: quello che si scrive li' dentro lo riceve lui. "" = e' lo stesso, o non si sa."""
    suo, mio = (casa(x) if re.match(r"(?i)https?://", str(x or "")) else "" for x in (url, qui))
    return suo if suo and mio and suo != mio else ""


# Chi fa entrare o incassa per conto di altri: nel loro riquadro una password, o una carta, ci sta.
_ENTRANO_DA = frozenset("""apple.com icloud.com google.com microsoftonline.com live.com microsoft.com b2clogin.com facebook.com amazon.com amazon.it auth0.com okta.com okta-emea.com onelogin.com amazoncognito.com gigya.com
salesforce.com force.com poste.it posteitaliane.it aruba.it arubapec.it infocert.it infocert.digital namirial.com namirialtsp.com lepida.it sielte.it register.it intesigroup.com teamsystem.com spid.gov.it paypal.com""".split())


def ci_si_fida(ospite: str) -> bool:
    return ospite in _ENTRANO_DA or riquadro_di_chi_incassa(f"https://{ospite}/card")


# Da questi indirizzi passa solo pubblicita': un clic li' non porta mai dove uno voleva andare.
PUBBLICITA = frozenset("""doubleclick.net googleadservices.com googlesyndication.com adnxs.com taboola.com outbrain.com criteo.com criteo.net adform.net amazon-adsystem.com teads.tv rubiconproject.com pubmatic.com smartadserver.com
openx.net casalemedia.com media.net revcontent.com mgid.com zemanta.com adroll.com popads.net popcash.net propellerads.com exoclick.com adsterra.com clickadu.com juicyads.com onclickads.net 2mdn.net adsrvr.org yieldmo.com ligatus.com plista.com""".split())


# ------------------------------------------------------------------ la cassa

_CAMPO_CARTA = re.compile(r"\b(?:numero (?:della |di )?carta(?! (?:fedelta|d'identita|identita|regalo|socio|club))|card number|numero de (?:la )?tarjeta|numero (?:de |du )?(?:la )?carte|numero do cartao|kartennummer|credit card|debit card|"
                          r"cvv2?|cvc2?|cvn|codice di sicurezza della carta|card (?:security|verification) code|scadenza (?:della )?carta)\b")
_CHI_INCASSA = re.compile(r"(?i)^https?://(?:[\w-]+\.)*(?:stripe\.(?:com|network)|adyen\.com|braintree(?:gateway|-api)?\.(?:com|net)|checkout\.com|paypal\.com|paypalobjects\.com|nexigroup\.com|nexi\.it|axerve\.com|sella\.it|gestpay\.\w+|"
                          r"worldpay\.com|klarna\.(?:com|net)|scalapay\.com|satispay\.com|mollie\.com|squareup\.com|square\.com|squarecdn\.com|recurly\.com|chargebee\.com|spreedly\.com|cybersource\.com|payu\.\w+|redsys\.es|"
                          r"sagepay\.com|opayo\.\w+|unzer\.com|computop\.\w+|sumup\.com|razorpay\.com|mercadopago\.\w+|shopifycs\.com|pay\.google\.com|authorize\.net)(?::\d+)?(?:/|$)")


def della_carta(e: dict) -> bool:
    """Un campo dove va una carta di credito, com'e' nell'elenco del PC o in quello della guida."""
    if e.get("t") not in ("campo di testo", "menu a tendina", "area di testo"):
        return False
    a = str(e.get("a") or "").lower()
    return a in ("cc-number", "cc-csc") or a.startswith("cc-exp") or any(_CAMPO_CARTA.search(piano(e.get(k))) for k in ("n", "l") if e.get(k))


def riquadro_di_chi_incassa(url) -> bool:
    """I campi della carta spesso stanno in un riquadro di chi incassa, e certi da fuori non si leggono: basta che ci sia. I pulsanti di PayPal e di Google Pay no: stanno anche nel carrello."""
    m = _CHI_INCASSA.match(url := str(url or ""))
    dopo = url[m.end():].lower() if m else ""
    return bool(re.search(r"card|payment|hosted|field|secure|iban|element", dopo) and not re.search(r"payment-request|express-checkout|button|controller|m-outer|google-maps", dopo) and ("paypal" not in m[0].lower() or "card" in dopo))


def alla_carta(vista: dict) -> bool:
    """In quella pagina, letta dal PC, ci sono i campi di una carta di credito."""
    return any(della_carta(x) for x in vista.get("elementi") or []) or any(map(riquadro_di_chi_incassa, vista.get("riquadri") or []))


# «Metodi di pagamento» e' la pagina del conto dove si cambia la carta: li' non si paga niente.
_NON_LA_CASSA = re.compile(r"\b(?:metod[oi]|modalita|mezz[oi]|opzioni|informazioni|dati|storico|cronologia|elenco|ricevute?|scadenze?|piani?) (?:di |del |dei )?pagament[oi]\b|\bpagamenti\b|\bpayment (?:methods?|options?|history|settings|info\w*|details|plans?)\b|"
                           r"\bpayments\b|\bmetodos? de (?:pago|pagamento)\b|\bmoyens? de paiement\b|\bzahlungs(?:arten|methoden?|mittel)\b|\bcassa (?:di risparmio|depositi|integrazione|rurale|edile|forense|mutua|nazionale|previden\w+|centrale|raiffeisen|del mezzogiorno)\b|"
                           r"\bguida all'acquisto\b")
_CASSA = re.compile(r"\b(?:checkout|check out|cassa|pagamento|payment|paiement|pago|zahlung|zahlen|bezahlen|kasse|kassa|afrekenen|platnosc|betalen|betalning|purchase|"
                    r"(?:riepilogo|conferma|completa|concludi|rivedi|controlla)(?: (?:il|la|del|della|di|tuo|tua))*(?: (?:l|dell)')? ?(?:tuo |tua )?(?:ordine|acquisto|abbonamento)|"
                    r"(?:order|purchase) (?:summary|review|confirm\w*)|(?:review|confirm|complete|place) (?:your |the |my )?(?:order|purchase)|"
                    r"(?:passer |votre )commande|recapitulatif|tramitar pedido|(?:resumen|resumo) (?:del?|do) (?:pedido|compra)|finalizar (?:la |a )?compra|bestellung (?:prufen|abschliessen)|bestellubersicht)\b")


def alla_cassa(testo) -> bool:
    """La pagina (indirizzo, titolo, titolo grande) e' quella dove si conclude un acquisto. Il carrello no: li' si guarda e si cambia."""
    return bool(_CASSA.search(_NON_LA_CASSA.sub(" ", re.sub(r"[/_.?=&#-]+", " ", piano(testo)))))


_COME_SI_PAGA = re.compile(r"(?:paga(?:mento|re)? )?(?:con |tramite |via |with |by )?(?:(?:la |una |il )?(?:cart[ae] (?:di |prepagata\b|visa|bancomat)|carta$|credit card|debit card|bonifico|bank transfer|contrassegno|cash on delivery|addebito)|"
                           r"pay ?pal|satispay|postepay|apple pay|google pay|klarna|scalapay|bancomat|nexi|amazon pay|visa|mastercard|maestro|american express|sepa)\b.{0,40}")


def si_sceglie_come_pagare(cose, pagina: str = "") -> bool:
    """Due o piu' modi di pagare fra cui scegliere («Carta di credito», «PayPal»): e' una cassa, anche se la pagina non lo dice (27/12/2026). Nella pagina dei propri metodi di pagamento no."""
    return sum(e.get("t") == "scelta" and bool(_COME_SI_PAGA.fullmatch(piano(e.get("n")))) for e in cose) > 1 and not _NON_LA_CASSA.search(piano(pagina))


# ------------------------------------------------------------------ i verbi

_SI = r"^(?:(?:ok|okay|si|yes|ja|oui|sim|e|ed|and|und|et|y)\W+)?"
# Quello che chiude un acquisto. «Ordina per prezzo» no: mette in fila.
_CONCLUDE = (r"(?:conferm(?:a|o|are|ato)|complet(?:a|are)|ordin(?:a|are)(?! (?:per|in base)\b)|prenot(?:a|are|al[oa])|rinnov(?:a|are|al[oa])|attiv(?:a|are|al[oa])|conclud(?:i|ere)|finalizz(?:a|are)|termin(?:a|are)|effettua|piazza|sottoscriv(?:i|ere)|abbon(?:ati|arsi)|"
             r"confirm|complete|order(?! (?:by|history|status|details|number)\b)|book|renew|activate|finali[sz]e|place|subscribe|upgrade|finish|"
             r"bestatig(?:en|e)|abschliess(?:en|e)|bestell(?:en|e)|buchen|abonnieren|verlangern|aktivieren|"
             r"confirme[rz]|valide[rz]|finalise[rz]|commande[rz]|reserve[rz]|s'abonner|renouveler|activer|terminer|"
             r"confirmar|finalizar|completar|realizar|tramitar|reservar|suscrib(?:irse|irme|ete)|renovar|activar|concluir|assinar|ativar|encomendar|"
             r"bevestig(?:en)?|bestel(?:len)?|boeken|potwierdz|zamow|zarezerwuj)")
# Quello che porta avanti: paga solo se li' accanto ci sono i campi della carta.
_PROSEGUE = (r"(?:proced(?:i|ere)|continu(?:a|are|e)|avanti|vai(?: avanti)?|prosegu(?:i|ire)|invi(?:a|are)|iscriv(?:iti|ersi)|ok|okay|si|accett(?:a|o|are)|inizi(?:a|are)|comincia|fine|fatto|esegui|salva e (?:continua|procedi|paga)|"
             r"submit|proceed|next|i agree|agree|accept|start|begin|done|yes|send|go|get|unlock|join|try|"
             r"weiter|fortfahren|jetzt|senden|absenden|zustimmen|akzeptieren|continue[rz]|poursuivre|suivant|envoye[rz]|accepte[rz]|continuar|siguiente|enviar|aceptar|seguir|avancar|prosseguir|seguinte|proximo|aceitar|verder|dalej|kontynuuj)")
_CONCLUDERE, _PROSEGUIRE = (re.compile(rf"{_SI}{verbi}(?!\w)(?P<resto>.*)$") for verbi in (_CONCLUDE, _PROSEGUE))
# «Continua gli acquisti», «Continua come ospite», «Conferma indirizzo», «Applica codice»: vanno avanti, e non pagano.
_ALTRA_COSA = re.compile(r"\b(?:acquisti|shopping|compras|achats|einkauf\w*|ospite|guest|gast|invite|invitado|convidado|senza|without|ohne|sans|sin|sem|indietro|back|indirizz\w*|address|adresse|direccion|endereco|coupon|codice|code|sconto|promo\w*|voucher|buono|"
                         r"e-?mail|telefono|phone|password|spedizion\w*|shipping|delivery|consegna|liefer\w*|versand\w*|livraison|envio|entrega|recension\w*|review|profilo|profile|registrazion\w*|registration|notific\w*|data|date|orario|posto|posti|seats?|scelta|selezion\w*|filtr\w*|modific\w*|changes)\b")
# Dopo il verbo solo queste parole: «Completa ora», «Conferma e invia», «Prenota la visita», «Rinnova 12 mesi». Con altro dietro non si sa.
_E_BASTA = re.compile(r"(?:[\W\d_]|(?<!\w)(?:e|ed|and|und|et|y|ora|adesso|subito|now|today|jetzt|maintenant|ahora|agora|il|lo|la|l|i|gli|le|the|my|your|tuo|tua|mio|mia|un|una|a|di|del|della|dell|of|for|per|da|con|obbligo|d|"
                      r"ordin[ei]|order|bestellung|commande|pedido|encomenda|acquist[oi]|purchase|kauf|achat|compra|pagament[oi]|payment|zahlung|paiement|pago|prenotazione|booking|reservation|buchung|reserva|abbonamento|subscription|abo|abonnement|suscripcion|assinatura|iscrizione|"
                      r"rinnovo|servizio|offerta|contratto|piano|plan|viaggio|bigliett[oi]|camera|volo|hotel|tutto|all|invia|procedi|conferma|continua|paga|eur|euro|usd|gbp|chf|mes[ei]|mensile|month|months|monthly|ann[oi]|annuale|years?|yearly|pro|plus|premium)(?!\w))*")
_DA = re.compile(r"\b(?:da|a partire da|from|starting|ab|des|desde|a partir)\b")
# Alla cassa questi restano innocui: si torna indietro, si guarda, si cambia. Mai con una cifra accanto.
_SI_TORNA = re.compile(r"^(?:indietro|torna|annulla|modifica|cambia|togli|chiudi|applica|aggiungi|mostra|nascondi|vedi|visualizza|dettagli\w*|info\w*|aiuto|cerca|menu|accedi|entra|seleziona|scegli|copia|stampa|"
                       r"back|cancel|edit|change|close|apply|add|show|hide|view|see|details|help|search|log ?in|sign ?in|select|choose|copy|print|toggle|open|"
                       r"zuruck|abbrechen|bearbeiten|andern|schliessen|anwenden|hinzufugen|anzeigen|hilfe|retour|annuler|modifier|changer|fermer|appliquer|ajouter|afficher|voir|aide|"
                       r"atras|volver|voltar|cancelar|editar|cambiar|alterar|cerrar|fechar|aplicar|anadir|agregar|adicionar|mostrar|ver|detalles|detalhes|ayuda|ajuda)(?!\w)")

# ------------------------------------------------------------------ quello che non si annulla

_ARTICOLI = r"(?:(?:il|lo|la|i|gli|le|un|una|uno|tuo|tua|tuoi|mio|mia|questo|questa|suo|sua|del|della|di|my|your|the|this|an|a|mon|ma|mes|votre|le|mein|dein|ihr|das|den|die|mi|tu|su|el|o|seu|sua|meu|minha|definitivamente|attuale|corrente|current|vecchio|vecchia|account)\s+)"
_COSA_SUA = (r"(?:account|conto|profilo|utenza|abbonament[oi]|iscrizion[ei]|contratt[oi]|fornitur[ae]|servizio|ordin[ei]|prenotazion[ei]|polizz[ae]|domiciliazion[ei]|mandato|linea|sim|adesion[ei]|consens[oi]|autorizzazion[ei]|pagament[oi]|bonific[oi]|pratica|domanda|appuntament[oi]|"
             r"vol[oi]|visit[ae](?! guidat)|viaggi[oi]?|bigliett[oi]|soggiorn[oi]|spedizion[ei]|consegn[ae]|ritir[oi]|annunci[oi]?|candidatur[ae]|partecipazion[ei]|flights?|trips?|tickets?|stay|delivery|shipment|"
             r"subscriptions?|memberships?|plan|piano|bookings?|reservations?|orders?|contracts?|profile|appointments?|payments?|transfer|"
             r"konto|abo|abonnement|vertrag|bestellung|buchung|mitgliedschaft|compte|commande|reservation|contrat|cuenta|suscripcion|pedido|reserva|contrato|conta|assinatura|encomenda|konta|hesab\w*)")
_FINISCE = (r"(?:chiud(?:i|ere)|disattiv(?:a|are)|annull(?:a|are)|termin(?:a|are)|revoc(?:a|are)|sospend(?:i|ere)|cess(?:a|are)|reced(?:i|ere)|interromp(?:i|ere)|abbandon(?:a|are)|lascia|risolvi|"
            r"close|deactivate|disable|cancel|terminate|revoke|suspend|end|stop|leave|quit|withdraw|schliessen|kundigen|deaktivieren|stornieren|beenden|fermer|resilier|desactiver|annuler|cloturer|"
            r"cerrar|desactivar|anular|cancelar|encerrar|fechar|rescindir|desativar|opzeggen|annuleren)")
_CHIUDE_COSA_SUA = re.compile(rf"\b{_FINISCE}\s+{_ARTICOLI}{{0,3}}(?:l'|dall'|dal\s+|dalla\s+)?{_COSA_SUA}(?!\w)|\b{_COSA_SUA}\s+(?:{_FINISCE}|verwijderen|sluiten|loschen|entfernen)\s*$")
_PER_SEMPRE = re.compile(rf"\b{_FINISCE}\b.*\b(?:definitivamente|per sempre|permanently|forever|for good|endgultig|definitivement|permanentemente)\b|\b(?:definitivamente|permanently|permanentemente)\s+{_FINISCE}(?!\w)")
# «Blocca la carta», «Esci dal gruppo», «Ritira la candidatura», «Ripristina le impostazioni di fabbrica»: tornare com'era prima non dipende piu' da lui.
_NON_TORNA = re.compile(r"\b(?:blocc|sospend|disattiv|chiud|annull|block|freeze|lock|cancel|deactivate)\w*\s+(?:definitivamente |subito )?(?:(?:la|il|le|the|my|your|questa|tua|mia|this)\s+)*(?:cart[ae]|bancomat|(?:credit |debit )?card)\b(?! (?:regalo|fedelta))|"
                        r"\b(?:lasci(?:a|are)|abbandon(?:a|are)|esci da(?:l|lla|ll')|uscire da(?:l|lla|ll')|leave|quit)\s*(?:(?:il|la|lo|questo|questa|this|the)\s+|l')?(?:grupp[oi]|canale|server|team|squadra|organizzazione|famiglia|comunita|group|channel|organi[sz]ation|workspace|family|community)\b|"
                        r"^reced(?:i|ere)$|\britir(?:a|are)\s+(?:(?:la|il|tua|tuo|mia)\s+|l')*(?:candidatura|domanda|annuncio|offerta|richiesta|consenso|adesione|proposta)\b|\brinunc(?:ia|iare)\s+(?:al|alla|all')|\b(?:ripristin|reset)\w*\b.{0,24}\b(?:di fabbrica|predefinit\w|inizial\w|factory|defaults?)\b|\bfactory reset\b")
_CONFERMA_LA_FINE = re.compile(r"\b(?:conferm\w*|confirm\w*|bestatig\w*|procedi con|proceed with)\s+(?:(?:la|il|lo|the|my|your|con la|die|das)\s+|l')?(?:chiusura|disattivazion\w*|cancellazion\w*|eliminazion\w*|disdetta|recesso|revoca|rimozion\w*|annullament\w*|cessazion\w*|sospension\w*|"
                               r"deletion|cancell?ation|closure|deactivation|removal|termination|kundigung|loschung|suppression|resiliation|baja|eliminacion|cancelamento|exclusao)\b")
# «Chiudi il menu dell'account», «Annulla le modifiche al profilo»: sono solo finestre e modifiche.
_SOLO_FINESTRE = re.compile(r"\b(?:menu|pannello|finestra|panel|dialog\w*|modal\w*|pop-?up|scheda|banner|avviso|notific\w*|sidebar|overlay|drawer|tab|window|barra|modific\w*|cambiament\w*|changes|ricerca|search|filtr\w*)\b")
# Le stesse parole nelle altre lingue: all'inizio del nome («Удалить аккаунт», «Usuń konto»), in fondo in turco, dovunque dove le parole non si staccano.
_ELIMINA_ALTROVE = re.compile(rf"(?i)^\W*(?:{parole_pc.ELIMINA_PAROLE}|[sșş]terg(?:e|eți|eti|er\w+))(?!\w)|(?:削除|删除|刪除|삭제|注销|註銷|退会|解約|탈퇴|해지|ลบ|मिटाएँ|हटाएँ)|(?<!\w)(?:sil|kapat|iptal et|t[öo]rl[ée]s\w*|megsz[üu]ntet\w*)\W*$|^\W*ta bort\s+(?:\S+\s+)?(?:konto\w*|profil\w*|abonnemang\w*)|^\W*(?:zamknij|zru[šs]i[tť]|zav[řr][ií]t|закрыть|закрити|avsluta|lukk|sluiten|opheffen|verwijder)\s+\S*(?:kont|[úu][čc]et|аккаунт|акаунт|счет|рахунок|account)\w*")

# ------------------------------------------------------------------ mandare, firmare, permettere

_TRASMETTE = re.compile(r"^(?:trasmett(?:i|ere|o)|inoltra(?:re)?|transmit|einreichen|ubermitteln|soumettre|transmettre|transmitir|submeter)(?!\w)|"   # «Conferma e invia», «Conferma l'invio», «Consegna il compito»
                         r"^(?:conferm|salv|firm|complet|accett|confirm|save|sign)\w*+ (?:e|ed|and|&|y|et|und) (?:invi(?:a|are)|manda|spedisci|trasmetti|pubblica|send|submit|publish|post|senden|absenden|enviar|envoyer)(?!\w)|^conferm\w*+ (?:l'|il )?invio(?!\w)|"
                         r"^consegna(?:re)? (?:(?:il|i|la|le|gli) |l')?(?:compit\w++|elaborat\w++|lavor[oi]|esercizi\w*+|verific\w++|tutto)$|^(?:turn|hand) in$")
_ACCONSENTE = re.compile(r"^(?:(?:ok|si|yes|ja|oui|sim)\W+)?(?:sono (?:stat[oa] )?io$|ero io$|(?:it|this|that)(?:'s| is| was) me$|das (?:bin|war) ich$|c'(?:est|etait) (?:bien )?moi$|soy yo$|fui yo$|sou eu$|fui eu$|"   # «Qualcuno sta entrando nel tuo account: sei tu?»
                         r"conferm(?:a|o|are) (?:l'accesso|accesso|(?:la (?:tua |mia )?|l')?identita)$|confirm (?:sign-? ?in|log-? ?in|access|(?:your |my )?identity)$|ho letto|(?:io )?dichiaro|accett(?:a|o|are)|acconsent(?:i|o|ire)|autorizz(?:a|o|are)|consent(?:i|o|ire)|permett(?:i|o|ere)|conced(?:i|o|ere)|approv(?:a|o|are)|firm(?:a|o|are)(?! digital)|sottoscriv(?:i|o|ere)|aderisc(?:i|o)|aderire|"
                         r"i agree|i accept|agree|accept|allow|authori[sz]e|grant|approve|consent|sign(?! ?(?:in|up|out|off|on)\b)|akzeptieren|zustimmen|erlauben|genehmigen|unterschreiben|zulassen|accepte[rz]|autorise[rz]|signe[rz]|approuve[rz]|"
                         r"aceptar|acepto|autorizar|permitir|firmar|aprobar|aceitar|aceito|assinar|aprovar|concordo|akceptuj|zezwol|toestaan|accepteren|akkoord)(?!\w)")
_CONSENSO = re.compile(r"\b(?:accett\w*|acconsent\w*|consent[oi]|consens[oi]|autorizz\w*|dichiar\w*|approv\w*|ho (?:letto|preso visione|compreso)|presa visione|termini|condizioni|privacy|informativa|contratt\w*|clausol\w*|recesso|responsabilita|cession\w*|trattament\w*|"
                       r"agree|accept|consent|terms|conditions|declare|certify|acknowledge|authori[sz]e|zustimm\w*|akzeptier\w*|einverstanden|agb|datenschutz\w*|j'accepte|accepte|conditions generales|acepto|terminos|condiciones|aceito|termos|condicoes)\b")
# Questi aprono di solito un'altra finestra, ma da li' qualcosa esce o costa: li preme lui, e non c'e' da spaventarlo.
_LO_FA_LUI = re.compile(r"^(?:condivid(?:i|ere)|(?:consegna|posta|reimposta|ripristina|azzera|reset)$|(?:revoca(?:re)?|revoke)(?: (?:tutt[iaeo]|all)\b.*)?$|candida(?:ti|rsi|tura)|(?:presenta|deposita|consegna)(?:re)? (?:la |il |l'|una )?(?:domanda|dichiarazione|richiesta|istanza|ricorso|denuncia|offerta)|rinnov(?:a|are|al[oa])|sottoscriv(?:i|ere)|"
                        r"attiv(?:a|al[oa]|are)(?: (?:ora|subito|adesso|gratis))?$|attiv(?:a|are) (?:l'|il |la |un |una |un'|lo )?(?:nuov[oa] )?(?:abbonament|pian|offert|opzion|promo|prova|contratt|serviz|sim|linea|fornitura|rinnovo|carta)\w*|"
                        r"share|apply(?: now)?$|submit|renew|subscribe|bewerben|teilen|postuler|partager|compartir|partilhar|compartilhar|postular\w*)(?!\w)")
_PRENOTA = re.compile(r"^(?:(?:prenot(?:a|al[oa])|ordina|book|reserve|confirm|conferm[ao]|buchen|reservar|confirmar|confirmer|reserver)(?: (?:ora|adesso|subito|now|qui|here))?|"   # da solo, su un pulsante, puo' essere l'ultimo
                      r"(?:conferm(?:a|o|are)|complet(?:a|are)|conclud(?:i|ere)|confirm|complete|confirmar|confirmer|bestatigen|abschliessen) (?:(?:la|the|my|your|tua|mia|die|una) |l')*(?:prenotazione|appuntamento|visita|booking|reservation|appointment|buchung|reserva|cita|rendez-vous|termin))$")   # la visita dal medico non si paga, ma il posto lo si prende

# ------------------------------------------------------------------ rispondere a una domanda

_CHIEDE = re.compile(r"\b(?:vuoi|volete|vuole|desideri|desidera|sicur[oaie]|confermi|conferma|confermate|procedere|proseguire|continuare|stai per|state per|irreversibile|non (?:puo|potra) essere annullat\w|definitivamente|are you sure|do you (?:really )?want|you(?: a|')re about|would you like|cannot be undone|"
                     r"mochte(?:n sie|st du)|sind sie sicher|bist du sicher|willst du|voulez|etes-vous|es-tu sur|seguro|segura|quieres|deseas?|certeza|quer|deseja)\b")
_RISPONDE_SI = re.compile(rf"{_SI}(?:si|yes|ja|oui|sim|ok|okay|va bene|certo|sure|conferm\w*|confirm\w*|continu\w*|proced\w*|prosegu\w*|proceed|avanti|next|weiter|bestatigen|valider|aceptar|accett\w*|accept|sono sicur\w|i'?m sure|i am sure|tak|evet)(?!\w)(?!.*\b(?:annull|cancel|indietro|back)\b)")


_VIA_DI_FUGA = re.compile(r"^(?:annull|cancel|chiud|close|abbrech|cerra|fecha|ferme)")


def _lo_ripete(p: str, detto: str) -> bool:
    """«Disattiva», sotto a «Vuoi disattivare l'account?»: e' un sì."""
    parole = p.split()
    return bool(parole) and len(parole) <= 3 and len(parole[0]) >= 5 and re.search(rf"\b{re.escape(parole[0][:6 if len(parole[0]) > 6 else 5])}", detto) is not None


def _risponde(p: str, davanti: str) -> str:
    """«Sì» sotto a «Vuoi eliminare l'account?»: conta la domanda, non la risposta."""
    si = _RISPONDE_SI.match(p)
    for frase in re.split(r"(?<=[.?!;])\s+|\n", str(davanti or "")[:600]):
        f = piano(frase)
        if "?" not in frase and not _CHIEDE.search(f) or not si and not _lo_ripete(p, f):
            continue
        if pc_pagina.distrugge(f) or _CHIUDE_COSA_SUA.search(f) or _PER_SEMPRE.search(f):
            return "elimina" if si or not _VIA_DI_FUGA.match(p) or len(p.split()) > 1 else "tuo"   # «Vuoi annullare l'ordine?»: «Annulla» da solo lo annulla, o torna indietro?
        if si and chi_paga.domanda_di_soldi(frase):
            return "paga"
    return ""


# ------------------------------------------------------------------ la risposta

# «Metodo di pagamento», «Informazioni di pagamento», «Storico dei pagamenti»: se ne parla, non si paga.
# «Conferma i dati di pagamento e ordina»: nomina i dati, ma ordina. «Filtra e ordina per prezzo» no.
_E_ORDINA = re.compile(r"(?i)\b(?:conferm|proced|prosegu|continu|accett|verific|control|salv|confirm|review|agree|accept)\w*\b[^.!?]{0,50}?\b(?:e|ed|and|&)\s+(?:ordina|acquista|compra|paga|order|buy|purchase|pay)\b(?!\s+(?:per|in base|by|for)\b)")
_NE_PARLA = re.compile(r"(?i)\b(?:metod[oi]|modalit[aà]|mezz[oi]|preferenz[ae]|sistem[ai]|scadenz[ae]|piani|frequenz[ae]|calendario|tip[oi]|informazion[ei]|dat[ia]|dettagli[oi]?|impostazion[ei]|opzion[ei]|storico|cronologia|cart[ae]|ricevut[ae]|estratt[oi]|stato|termin[ei]|condizioni|causale|promemoria|avvis[oi]|problem[ai]|assistenza|aiuto|guida|coordinate|account|indirizzo)"
                       r"\s+(?:(?:di|del|dei|dell[oa]|per|sul|sui|con)\s+)?(?:(?:il|i)\s+)?pagament[oi]\b|\bcome\s+(?:si\s+)?(?:pag(?:a|o|are)|compr(?:a|o|are)|acquist(?:a|o|are)|funziona\s+il\s+pagamento)\b|\bcheckout\s+(?:to|branch)\b")


def _paga_dovunque(n: str, tipo: str, dove: str) -> bool:
    if _E_ORDINA.search(n):
        return True
    if chi_paga.verso_la_biglietteria(n, dove):
        return False
    n = _NE_PARLA.sub(" ", chi_paga._ALTRO_SENSO.sub(" ", n))
    return bool(parole_pc.PAGA.search(n) or chi_paga.dice_di_pagare(n) or chi_paga.paga(n, dove, tipo, chi_paga.IL_BROWSER_DI_JACK))


def _finisce(p: str, letta: str) -> bool:
    return bool(pc_pagina.distrugge(p) or not _SOLO_FINESTRE.search(p) and (_CHIUDE_COSA_SUA.search(p) or _PER_SEMPRE.search(p) or _NON_TORNA.search(p)) or _CONFERMA_LA_FINE.search(p) or _ELIMINA_ALTROVE.search(letta))


def nella_pagina(vista: dict, nomi, tipo: str, davanti: bool = False) -> str:
    """Lo stesso, da una pagina letta dal PC (pc_browser._leggi_pagina). nomi: tutto quello che il pulsante dice di se'."""
    dove = f"{vista.get('titolo') or ''} {vista.get('url') or ''}"
    cassa = f"{dove} {vista.get('capo') or ''}"
    if si_sceglie_come_pagare(vista.get("elementi") or [], cassa):
        cassa += " checkout"
    detti = [che_rischia(n, tipo, dove, alla_carta(vista), f"{vista.get('davanti') or ''}. {vista.get('davanti_dice') or ''}" if davanti else "", cassa) for n in nomi if n]
    if i_patti(vista.get("davanti") if davanti else vista.get("capo"), nomi):
        detti.append("impegna")
    if not davanti and conferma_la_fine(vista.get("capo"), nomi):
        detti.append("elimina")
    return min(detti, key=(*GRAVI, "impegna", "tuo", "").index, default="")


# Quello che non torna piu' (27/12/2026): prima di premerlo nel browser di Jack si chiede all'utente. «Elimina» da solo di solito mette nel cestino, e l'utente l'ha gia' chiesto: per quello no.
_ACCOUNT = r"(?:account|profil[oi]|conto|utenza|identita digitale|profile|konto|benutzerkonto|nutzerkonto|kundenkonto|compte|cuenta|perfil|conta|rekening)"
_NON_QUELLO = r"(?!\w)(?!\s+(?:collegat|salvat|suggerit|recent|linked|saved|connected|pubblicitar|di prova|demo)\w*)"
_VIA_L_ACCOUNT = re.compile(rf"\b(?:{_FINISCE}|(?:elimin|cancell|rimuov|chiusur|disattivazion|delet|remov|eras|clos|losch|entfern|supprim|effac|borr|exclu|apag|verwijder|usun)\w*)\s+(?:di\s+|of\s+)?{_ARTICOLI}{{0,3}}(?:l'|dell'|del\s+|de\s+|du\s+)?{_ACCOUNT}{_NON_QUELLO}|"
                            rf"\b{_ACCOUNT}\s+(?:loschen|schliessen|kundigen|entfernen|deaktivieren|verwijderen|sluiten|opzeggen)(?!\w)|\bdelete my (?:data|info)\b")
_ACCOUNT_ALTROVE = re.compile(r"(?i)аккаунт|учетн|учётн|акаунт|обліков|профил|アカウント|退会|账号|账户|帐号|帐户|帳號|帳戶|注销|註銷|계정|탈퇴|חשבון|حساب|บัญชี|खात[ाे]|λογαριασμ|hesab|tài khoản|\bfiók|\bkont[ao]\b|\búčet|\bcont\b|\btil[ii]|\bkonton?\b")
_NON_SI_RECUPERA = re.compile(r"\b(?:definitivamente|definitiv[aoei]|per sempre|irreversibil\w*|irrecuperabil\w*|irrevocabil\w*|"
                              r"non (?:si |li |le |lo |la )?(?:puo|puoi|possono|potra|potrai|potranno|potrete|sara (?:piu )?possibile|e (?:piu )?possibile) (?:\w+ ){0,4}?(?:annullar?\w*|annullat\w|recuper\w+|ripristin\w+|tornare indietro|ripensarci)|"
                              r"non (?:e|sono) (?:reversibil\w|recuperabil\w)|perderai (?:tutt\w|l'accesso|i |le |gli )|(?:andranno|andra|verranno|verra) pers\w|"
                              r"permanently|permanent|forever|for good|irreversible|irrevocabl\w|(?:can ?not|can'?t|won'?t|will not) (?:\w+ ){0,3}?(?:undo|undone|recover\w*|restored?|reversed)|no undo|lose (?:all|access)|"
                              r"endgultig\w*|unwiderruflich\w*|dauerhaft|fur immer|nicht (?:mehr )?(?:\w+ )?(?:ruckgangig|wiederhergestellt|wiederherstellen|widerrufen)|"
                              r"definitivement|irrevocablement|pour toujours|ne (?:peut|pourra|pourrez|peuvent|pourront) (?:\w+ ){0,3}?(?:annul|recuper|restaur|revenir)\w*|"
                              r"permanentemente|para siempre|no (?:se )?(?:puede|podra|podras|pueden|podran) (?:\w+ ){0,2}?(?:deshac|recuper|restaur|revert)\w*|"
                              r"irreversivel|para sempre|nao (?:pode|podera|podem|sera possivel|e possivel) (?:\w+ ){0,3}?(?:desfeit|desfaz|recuper|restaur|revert)\w*|"
                              r"definitief|voorgoed|voor altijd|niet ongedaan)(?!\w)")
_IL_CESTINO = re.compile(r"\b(?:cestino|trash|bin|recycle bin|recentemente eliminati|eliminati di recente|recently deleted|papierkorb|corbeille|papelera|lixeira|prullenbak)\b")
_SVUOTA = re.compile(r"\b(?:svuot|empty|leer|vide|vaci|esvazi|leeg)\w*")
_NE_SPIEGA = re.compile(r"\W*(?:come|dove|quando|perche|cosa|che cosa|posso|si puo|how|where|when|why|what|can i|wie|wo|warum|comment|pourquoi|como|donde|por que)\b(?! se )")
_DISDICE = re.compile(r"\b(?:disdi|disdett|recess|resili|kundig|rescind|terminate|baja\b)\w*")


def puo_finire(nomi, tipo: str = "") -> bool:
    """Un pulsante che elimina o disdice, o il «Sì» a una domanda: solo per questi si rilegge la pagina prima di premere."""
    if str(tipo or "").strip().lower() in _CASELLE:   # una spunta da sola non elimina niente
        return False
    letti = [(n, piano(n).replace("ß", "ss")) for n in (str(x or "")[:120] for x in nomi) if n]
    return any(_finisce(p, n) or _DISDICE.search(p) or _RISPONDE_SI.match(p) or re.match(rf"(?:{_FINISCE})(?!\w)", p) for n, p in letti)


def per_sempre(vista: dict, nomi, tipo: str = "pulsante", davanti: bool = False) -> str:
    """Che cosa si perde premendolo: "account" (l'account se ne va), "sempre" (e' scritto che non si torna indietro, o si svuota il cestino), "altro" (disdice, annulla un ordine, blocca una carta);
    "" = niente, o qualcosa che si riprende."""
    nomi = [str(n)[:120] for n in nomi if n and not _NE_SPIEGA.match(piano(n))]
    if not puo_finire(nomi, tipo):
        return ""
    if davanti and all(_VIA_DI_FUGA.match(p := piano(n)) and len(p.split()) == 1 for n in nomi):   # «Annulla», «Chiudi»: esce dalla domanda
        return ""
    if nella_pagina(vista, nomi, tipo, davanti) != "elimina" and not any(_DISDICE.search(piano(n)) for n in nomi):
        return ""
    capo, chiesto = str(vista.get("capo") or "")[:120], f"{vista.get('davanti') or ''}. {vista.get('davanti_dice') or ''}"[:700] if davanti else ""
    if not davanti and conferma_la_fine(capo, nomi):
        chiesto = capo
    detto, crudo = piano(" . ".join((*nomi, chiesto))).replace("ß", "ss"), " . ".join((*nomi, chiesto))
    if _VIA_L_ACCOUNT.search(detto) or _ELIMINA_ALTROVE.search(crudo) and _ACCOUNT_ALTROVE.search(crudo):
        return "account"
    nel_cestino = _IL_CESTINO.search(piano(f"{str(vista.get('titolo') or '')[:60]} . {capo}"))
    if _NON_SI_RECUPERA.search(detto) or _IL_CESTINO.search(detto) and _SVUOTA.search(detto) or nel_cestino and (_SVUOTA.search(detto) or pc_pagina.distrugge(detto)):
        return "sempre"
    return "altro" if any(f.search(detto) for f in (_CHIUDE_COSA_SUA, _NON_TORNA, _CONFERMA_LA_FINE, _DISDICE)) and "newsletter" not in detto else ""


# Davanti c'e' «Termini e condizioni», e sotto solo «Avanti»: premerlo e' accettare (aci.it, 27/12/2026).
_PATTI = re.compile(r"^\W*(?:(?:accett\w*|legg\w*|prima di (?:continuare|iniziare)|aggiornamento de\w*|nuov[ie]|i nostri|le nostre|our|updated?|new|accept|review) (?:i |le |gli |il |la |the |our |to )?)?"
                    r"(?:termini|condizioni(?! (?:meteo|del (?:mare|tempo|traffico)))|termini,|contratto|informativa(?: sul(?:la|l')?)?(?: privacy| trattamento)?|privacy(?: policy)?|consenso|terms|user agreement|license agreement|licenza d'uso|conditions generales|nutzungsbedingungen|terminos|termos)\b")
_E_AVANTI = re.compile(r"\W*(?:avanti|continua|prosegui|procedi|ok(?:ay)?|va bene|conferma|ho capito|ho letto.*|next|continue|proceed|got it|confirm|i agree|agree|weiter|continuer|siguiente|continuar|suivant|seguinte)\W*")


def i_patti(titolo, nomi) -> bool:
    """Il riquadro o la pagina si chiama «Termini e condizioni», e il pulsante e' «Avanti»: andando avanti li accetta."""
    return bool(_PATTI.match(piano(str(titolo or "")[:120]))) and any(_E_AVANTI.fullmatch(piano(n)) for n in nomi if n)


def conferma_la_fine(titolo, nomi) -> bool:
    """La pagina si chiama «Annulla prenotazione», e il pulsante e' «Continua»: e' quello che annulla."""
    p = piano(str(titolo or "")[:80])
    return bool(p) and len(p.split()) <= 7 and not re.match(r"(?:come|dove|quando|perche|how|why|when)\b", p) and _finisce(p, str(titolo)) and any(_RISPONDE_SI.match(q) or _lo_ripete(q, p) and not _VIA_DI_FUGA.match(q) for q in (piano(n) for n in nomi if n))


def che_rischia(nome, tipo: str = "pulsante", pagina: str = "", carta: bool = False, davanti: str = "", cassa: str | None = None) -> str:
    """Che cosa succede premendolo: paga, elimina, manda, impegna; «tuo» = non lo si sa bene, o esce qualcosa: lo preme l'utente, senza allarmi; "" = niente di tutto questo.
    pagina: titolo e indirizzo. carta: davanti ci sono i campi di una carta di credito. davanti: la domanda del riquadro in cui sta. cassa: titoli e indirizzo per capire se e' la cassa."""
    tipo, letture = str(tipo or "").strip().lower(), chi_paga._letture(str(nome or "")[:120])
    nomi = [(n, p) for n in letture if (p := piano(n).replace("ß", "ss"))]
    if not nomi:
        return ""
    if tipo in _CASELLE:   # una spunta non paga e non manda: puo' solo impegnare
        return "impegna" if any(_CONSENSO.search(p) for _n, p in nomi) else "elimina" if any(_finisce(p, n) for n, p in nomi) else "tuo" if any(_paga_dovunque(n, tipo, pagina) for n, _p in nomi) else ""
    if davanti and (che := next(filter(None, (_risponde(p, davanti) for _n, p in nomi)), "")):
        return che
    toglie = [_finisce(p, n) for n, p in nomi]
    if any(si and (pc_pagina.comincia_col_togliere(p) or not _paga_dovunque(n, tipo, pagina)) for si, (n, p) in zip(toglie, nomi)):   # «Elimina metodo di pagamento», «Annulla ordine» non pagano
        return "elimina"
    if any(_paga_dovunque(n, tipo, pagina) for n, _p in nomi):
        return "paga"
    qui = carta or alla_cassa(pagina if cassa is None else cassa)
    for n, p in nomi:
        cifra, conclude, prosegue = bool(chi_paga._IMPORTO.search(n)) and not _DA.search(p), _CONCLUDERE.match(p), _PROSEGUIRE.match(p)
        altro = bool(_ALTRA_COSA.search(p))
        if conclude and not altro and (carta or qui and _E_BASTA.fullmatch(conclude["resto"]) or cifra and tipo not in _LINK) or prosegue and carta and not altro:
            return "paga"
    if any(pc_pagina.MANDA.search(n) or _TRASMETTE.match(p) for n, p in nomi):
        return "manda"
    corto = lambda p: tipo not in _LINK or len(p.split()) <= 3   # noqa: E731 - «Autorizzazioni e consensi», «Accetta la sfida di Verdolini»: link a una pagina
    if any(_ACCONSENTE.match(p) and corto(p) for _n, p in nomi):
        return "impegna"
    if any(_LO_FA_LUI.match(p) and corto(p) or tipo not in _LINK and _PRENOTA.match(p) for _n, p in nomi):
        return "tuo"
    if qui and any((_CONCLUDERE.match(p) or _PROSEGUIRE.match(p)) if tipo in _LINK else not _SI_TORNA.match(p) or chi_paga._IMPORTO.search(n) for n, p in nomi):
        return "tuo"
    return ""
