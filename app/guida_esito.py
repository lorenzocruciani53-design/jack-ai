"""Dopo un passo della guida: che cosa ha risposto il sito? E' fatta, manca ancora qualcosa, o ha detto di no.

«Fatto» si dice solo se la pagina scrive che e' riuscito quello che l'utente voleva: «Abbonamento disdetto» per chi disdice; non «Benvenuta Marta»,
non «Le tue preferenze sui cookie sono state salvate», non «Ti abbiamo mandato un'email per confermare la disdetta». Nel dubbio non si dice.
"""
from __future__ import annotations

import re

from . import guida_strade as strade
from .guida_strade import piano

_I = re.IGNORECASE

ERRORE = re.compile(r"\b(?:errat\w*|sbagliat\w*|non (?:e |sono )?(?:corrett\w*|valid\w*|riconosciut\w*|trovat\w*|riuscit\w*|disponibil\w*)|non (?:troviamo|esiste|riconosciamo|e stato possibile|possiamo)|riprova|obbligatori\w*|scadut\w*|bloccat\w*|troppi tentativi|incorrect|invalid|wrong|not (?:found|match|recogni[sz]ed|valid)|"
                    r"(?:couldn't|could not|can't|cannot|didn't|doesn't)|failed|error|errore|try again|required|expired|too many|incorrect[ao]|no (?:es|coincide)|incorrecte?|falsch|ungultig|fehler|invalid[ao])\b", _I)

# ------------------------------------------------------------------ come si dice che e' fatta
# Chi voleva togliere legge «disdetto», «eliminato»; chi voleva mettere o cambiare legge «salvato», «aggiunto». L'uno non vale per l'altro.
_TOLTO = ("disdett|annullat|cancellat|eliminat|tolt|rimoss|disattivat|disabilitat|scollegat|disconness|disiscritt|chius|interrott|sospes|revocat|spent|bloccat|terminat|cessat|svuotat|nascost|silenziat")
_MESSO = ("aggiornat|modificat|cambiat|salvat|attivat|riattivat|abilitat|completat|confermat|pubblicat|registrat|inviat|mandat|aggiunt|creat|collegat|scaricat|prenotat|iscritt|ricevut|impostat|reimpostat|"
          "spostat|anticipat|posticipat|riprogrammat|caricat|rinnovat|sbloccat|effettuat|eseguit|accettat|archiviat|ripristinat|recuperat|condivis|riuscit|inoltrat|pagat|approvat|autorizzat")
_REMOVED = "deleted|removed|cancell?ed|disabled|deactivated|closed|blocked|unsubscribed|unfollowed|terminated|ended|revoked|disconnected|unlinked"
_SAVED = "saved|updated|changed|created|enabled|completed?|confirmed|subscribed|published|added|sent|submitted|activated|uploaded|booked|rescheduled|renewed|connected|registered|received|placed|paid|approved|accepted"
_ALTRE_TOLTO = (r"eliminad[oa]|cancelad[oa]|desactivad[oa]|anulad[oa]|bloquead[oa]|supprimee?s?|annulee?s?|resiliee?s?|desactivee?s?|bloquee?s?|geloscht|gekundigt|storniert|deaktiviert|gesperrt|entfernt|excluid[oa]|desativad[oa]|removid[oa]")
_ALTRE_MESSO = (r"guardad[oa]|actualizad[oa]|cread[oa]|enregistree?s?|mis a jour|gespeichert|aktualisiert|geandert|erfolgreich|salv[oa]|atualizad[oa]|criad[oa]|enviad[oa]|envoyee?s?|gesendet|activad[oa]|ativad[oa]|aktiviert|realizad[oa]|pagad[oa]|recibid[oa]|recebid[oa]|confirmad[oa]|aceptad[oa]|effectuee?s?|confirmee?s?|recue?s?|validee?s?|acceptee?s?|bestatigt|bezahlt")
PARTICIPIO, DONE = f"{_TOLTO}|{_MESSO}", f"{_REMOVED}|{_SAVED}"
_INTANTO = r"(?:(?:gia|ora|adesso|appena|correttamente|definitivamente|stat[oaie]) ){0,2}"
# La pagina dice che e' fatta: «Password aggiornata», «Modifiche salvate», «Saved!». Non un invito («Registrati»), il titolo di un elenco («Articoli salvati», «Dispositivi collegati»), una data («Aggiornato il 3 marzo»).
RIUSCITO = re.compile(
    rf"\b(?:{PARTICIPIO})[oa]\b(?! (?:il|al|alle|nel|da|dal|oggi|ieri|\d))|\b(?:e|sono|sei|hai|ho|abbiamo|stat[oaie]|correttamente) {_INTANTO}(?:{PARTICIPIO})[oaie]\b|"
    rf"^(?:le |i )?(?:tue |tuoi )?(?:modifiche|impostazioni|preferenze|informazioni|scelte|notifiche|credenziali|dati) (?:\w+ ){{0,3}}(?:{PARTICIPIO})[ei]\b|"
    r"\baggiunt[oaie] (?:al|allo|alla|ai|alle|nel|nella|nei) (?:tu[aoe]i? |mi[aoe]i? )?(?:carrello|cestino|borsa|preferiti|lista|rubrica|playlist|libreria|calendario|wishlist)\b|\bpres[oa] in carico\b|\bandat[oa] a buon fine\b|\bcon successo\b|\boperazione (?:riuscita|completata|conclusa)\b|\bgrazie (?:per|di|mille)\b|\bbenvenut\w\b|\btutto (?:fatto|pronto|a posto)\b|"
    rf"\b(?:has|have|was|were|been|is|are|now|you're|you've|successfully) (?:\w+ ){{0,2}}(?:{DONE})\b|^(?!last |recently |date )(?:[\w']+ ){{0,3}}(?:{DONE})\W*$|\bsuccess(?:fully|ful)?\b|you're all set|\bthank you\b|\ball done\b|"
    rf"\b(?:{_ALTRE_MESSO}|{_ALTRE_TOLTO})\b", _I)
_DICE_TOLTO = re.compile(rf"\b(?:{_TOLTO})[oaie]\b|\b(?:{_REMOVED})\b|\b(?:{_ALTRE_TOLTO})\b")
# «Non sei piu' iscritto», «Non riceverai piu' le nostre email», «You won't be charged»: ha un «non», ed e' proprio quello che voleva.
_NON_PIU = re.compile(r"\bnon (?:segui|seguirai|ricevi|vedrai) piu\b|\bnon (?:(?:ti|vi|si) )?(?:sei|siete|e|riceverai|riceverete|verrai|verra|manderemo|invieremo|arriveranno|rinnovera|sara) .{0,20}?\bpiu\b|\bnon (?:sei|e|riceverai|riceverete|verrai|verra|si rinnovera|sara) piu\b|\bnon (?:si rinnovera|(?:sara|verra) (?:piu )?rinnovat\w)\b|\bno longer\b|\bwon't (?:receive|be (?:charged|renewed))\b|\bwill not be (?:charged|renewed)\b")

# ------------------------------------------------------------------ parole che somigliano a «fatto», e non lo dicono
# Parla di forse, di altri o di dopo: «Qualcuno potrebbe avere prenotato i posti a sedere poco prima di te» non e' una conferma (flixbus.it, 27/12/2026).
_FORSE = re.compile(r"\b(?:potrebbe\w*|potrest\w+|potrai|potrete|puoi|puo|possono|qualcuno|altri|altre|prima (?:che|di|della|del)|se|quando|appena|finche|dopo (?:che|aver\w*|il|la)|devi|deve|dovrai|sara(?:nno)?|verra(?:nno)?|viene|vengono|va|vanno|ancora|"
                    r"might|may|could|can|must|should|will|someone|others?|if|when|once|unless|until|before|after)\b")
_NON_E = re.compile(r"\b(?:non|nessun\w*|senza|mai|not|never|no|without|cannot)\b|n't\b")
_BENE_DAVVERO = re.compile(r"\bcon successo\b|\bcorrettamente\b|\bsuccessfully\b")   # «Carta bloccata con successo»: «bloccata» da sola sembra un errore
_SOLO_POI = re.compile(r"\b(?:solo (?:se|quando|dopo|una volta)|soltanto (?:se|quando|dopo)|quando|only (?:if|when|after)|once)\b")
# «Conferma la disdetta», «Allega la ricevuta»: li' e' il nome di una cosa.
_E_UN_NOME = re.compile(r"(?:^|\b(?:la|una|della|alla|dalla|nella|sulla|per|di|il|un|del|al|sul|tua|tuo|mia|mio|sua|questa|questo|ogni|prima) )(?:disdetta|ricevuta|mandato)$")
_A_PATTO_CHE = re.compile(r"\b(?:se|quando|dopo|prima|appena|if|when|once|after|before)\b|\b\w+(?:ando|endo)(?:lo|la|li|le|ti|si)?\b")
_DI_QUANDO = re.compile(r"^ (?:(?:il|al|nel|dal|dall'|da|fino al?|in data|alle|oggi|ieri|sin da|entro)\b.{0,16}?(?:\d|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|inizio)|oggi\b|ieri\b|(?:on|in|since|until|at) .{0,12}?\d)")
_SOLO_UN_CODICE = re.compile(r"\b(?:codice|codici|code|codigo|link|verific\w*|verif\w*|sms|scaduto)\b", _I)
_PER_LEGGE = re.compile(r"\b(?:informativ\w|privacy|cookies?|termini|condizioni|policy|terms)\b")
DICE_DI_NO = re.compile(r"\b(?:non (?:ci sono|c'e|e (?:stat[oa] )?possibile|siamo riuscit\w|abbiamo (?:trovato|potuto)|(?:e |sono )?(?:piu )?disponibil\w+)|siamo spiacenti|ci (?:dis)?spiace(?! (?:di )?(?:veder|perder|salutar|lasciar|che (?:tu|te)\b))|spiacent\w|purtroppo|ops|oops|sorry(?! to see)|unfortunately|esaurit\w|sold out)\b")
# «Ti abbiamo inviato un avviso»: l'ha mandato il sito a lui, non lui a qualcuno.
_A_LUI = re.compile(r"\b(?:ti|vi) (?:e stat|abbiamo|ha |hanno|sono stat)|\bwe(?:'ve| have|)\b.{0,12}\b(?:sent|emailed)\b|\bsent (?:you|to your)\b")
_UN_AVVISO = re.compile(r"\b(?:e-?mail|mail|sms|avviso|notifica|codice|link)\b.{0,24}\b(?:inviat|mandat|spedit|sent)")
_GRAZIE_PER = re.compile(r"(?:(?:thank you|thanks|grazie)(?: mille)?\W*$|(?:grazie|thank you|thanks) (?:per|for|di) (?:(?:(?:la|il|lo|le|i|your|the|aver(?:ci|lo|la)?|esserti|essersi|esserci|averci) )|l')*(?:tua |tuo |vostra |tue )?"
                         r"(?:iscri|registra|ordin|acquist|richiest|segnal|abbona|prenota|contatt|messagg|feedback|recension|donazion|conferm|scritt|inviat|compilat|candidat|subscri|regist|order|purchas|request|message|review|application|contact|donation|sign))")
_UN_ORDINE = re.compile(r"\b(?:ordine|order|acquisto|purchase|pedido|commande|bestellung)\b")
# Di che cosa parla: «Il tuo ordine e' stato annullato» non e' l'abbonamento, «Numero confermato» non e' la verifica in due passaggi.
_COSE = tuple((nome, re.compile(rf"\b(?:{x})\b")) for nome, x in (
    ("abbonamento", r"abbonament\w*|iscrizion\w*|pian[oi]|rinnovo|membership|subscription|plan|newsletter|disdetta"), ("account", r"account|profilo|cont[oi]"), ("ordine", r"ordin[ei]|acquist[oi]|orders?|purchase"),
    ("prenotazione", r"prenotazion\w*|appuntament\w*|visit[ae]|vol[oi]|bigliett\w+|viaggi\w*|soggiorn\w+|booking|reservation|appointment|flight|ticket"), ("carta", r"cart[ae](?! d'?identita)|bancomat|card|metod[oi] di pagamento|payment method"),
    ("password", r"password|contrasena|passwort|senha"), ("email", r"e-?mail|mail|newsletter"), ("telefono", r"telefon\w*|cellulare|numero|phone|number"), ("indirizzo", r"indirizz\w+|address"), ("foto", r"foto|immagine|avatar|photo|picture"),
    ("annuncio", r"annunc\w+|post|recension\w+|comment\w*|review"), ("notifiche", r"notific\w+|notifications?|newsletter|e-?mail|sms"), ("documento", r"document\w+|file|certificat\w+"), ("verifica", r"verific\w+|autenticazione|2fa|verification|authentication"),
    ("dispositivo", r"dispositiv\w+|devices?"), ("bonifico", r"bonific\w+|pagament[oi]|transfer|payment")))

# ------------------------------------------------------------------ che cosa voleva
_LEVA = (r"disdi|disdett|annull|cancell|elimin|togli|toglier|rimuov|disattiv|disabilit|scolleg|disconnett|disiscriv|chiud|interromp|sospend|revoc|spegn|blocc|smett|reced|svuot|nascond|silenzi|cancel|delet|remov|unsubscrib|disabl|deactivat|clos|block|turn off|stop|"
         r"elimina|borr|supprim|resili|annul|losch|kundig|exclu")
_VUOLE_LEVARE = re.compile(rf"^(?:non (?:voglio|vorrei|ricever)\w* ?(?:piu )?|(?:{_LEVA})\w*)|\b(?:disdetta|cancellazione|eliminazione|chiusura|disattivazione|annullamento|blocco|recesso|revoca|disiscrizione|rimozione)\b")
# Queste finiscono bene per tutti: «Richiesta di cancellazione ricevuta», «Operazione completata».
_ANCHE_COSI = re.compile(r"\boperazione\b|\bcon successo\b|\bsuccessfully\b|\berfolgreich\b|\btutto (?:fatto|pronto|a posto)\b|\ball done\b|\byou're all set\b|"
                         r"\b(?:richiest[ae]|domanda|disdetta|recesso|cancellazione|eliminazione|chiusura|rimozione|disattivazione|annullamento|blocco|revoca|disiscrizione|modific(?:a|he)|request|cancellation|changes|solicitud|cambios|demande|modifications|anderungen)\b")
_LE_PREFERENZE = re.compile(r"\b(?:preferenz\w+|scelt\w+|impostazion\w+|settings|preferences)\b")
_DI_PREFERENZE = re.compile(r"\b(?:notific\w*|newsletter|e-?mail|mail|sms|messagg\w+|pubblicit\w+|cookies?|comunicazion\w+|avvis\w+|promozion\w+|tracci\w+|privacy|impostazion\w+|preferenz\w+|notifications?|marketing)\b")
_VUOLE_ENTRARE = re.compile(r"\b(?:acced|entrar|log ?in|sign|registr|iscri|account|profilo|abbon|join|newsletter|colleg|connett|subscri|seguir)\w*")
_VUOLE_MANDARE = re.compile(r"\b(?:invi|mand|sped|send|condivid|inoltr|contatt|scriv|rispond|segnal|candid|richied|chied|recuper|reimpost|dimenticat)\w*|\bpassword dimenticata\b")
_IL_PAGAMENTO = re.compile(r"\b(?:pagament\w+|payments?|pago|paiement|zahlung|transazion\w+|transaction|addebit\w+)\b")   # per chi compra, il pagamento e' la stessa cosa dell'ordine
_COMPRA_O_PAGA = re.compile(r"\b(?:pag(?:are|arl[aoie]|armi|o|a|hi)|sald(?:are|arl[ao]|o)|compr\w*|acquist\w*|ordin(?:are|arl[aoie]|o|a)|prenot\w*|abbon\w*|rinnov\w*|ricaric\w*|bonific\w*|carrell\w*|dona\w*|pay|buy|order|book|checkout)\b")
_FA_IL_PAGAMENTO = re.compile(r"^(?:conferm|complet|conclud|fin|termin|finalizz|effettu|esegu|fare|autorizz)\w* (?:il |un |questo |quel )?pagament\w+|^(?:confirm|complete|finish|make) (?:the |my |a )?payment\b")
_VUOLE_ORDINARE = re.compile(r"\b(?:ordin|compr|acquist|pag|order|buy|carrell|checkout|prenot|book)\w*")


def leva(obiettivo) -> bool:
    """Vuole togliere, disdire, bloccare qualcosa?"""
    return bool(_VUOLE_LEVARE.search(piano(obiettivo)))


def _di_un_altra_cosa(p: str, o: str) -> bool:
    """La pagina parla di una cosa, lui ne voleva un'altra."""
    if re.match(r"(?:scolleg|disconnett)", o):   # «scollegare il vecchio telefono»: e' un dispositivo, non un numero
        o = re.sub(r"\b(?:telefon\w+|cellular\w+|smartphone|computer|pc|tablet|televisor\w|tv|console)\b", "dispositivo", o)
    if (_IL_PAGAMENTO.search(p) and _COMPRA_O_PAGA.search(o) or _UN_ORDINE.search(p) and _FA_IL_PAGAMENTO.search(o)) and not leva(o):
        return False
    sue = {nome for nome, r in _COSE if r.search(o)}
    dette = {nome for nome, r in _COSE if r.search(p)} - (set() if leva(o) else {"account"})   # «Profilo aggiornato» va bene per chi ha cambiato il nome
    return bool(sue and dette and not sue & dette)


def _c_entra(p: str, m: re.Match, o: str) -> bool:
    """Quello che la pagina dice riuscito e' quello che voleva lui? «Il tuo ordine e' stato confermato» no, se lo voleva annullare."""
    parola = m[0]
    if _PER_LEGGE.search(p) and not _PER_LEGGE.search(o):   # «Abbiamo aggiornato l'informativa»
        return False
    if _LE_PREFERENZE.search(p) and leva(o) and not _DI_PREFERENZE.search(o):   # disdice, e il sito ha salvato le scelte dei cookie
        return False
    if "benvenut" in parola:
        return bool(_VUOLE_ENTRARE.search(o)) and not leva(o)
    if re.match(r"grazie|thank", parola):
        return bool(_GRAZIE_PER.match(p[m.start():])) and not leva(o)
    if re.search(r"(?:inviat|mandat)[oaie]$|\bsent$", parola) and not re.search(r"\bpassword dimenticata\b|\b(?:recuper|reimpost|ricever|avere)\w*", o) and (_A_LUI.search(p) or _UN_AVVISO.search(p) and not _VUOLE_MANDARE.search(o)):
        return False
    if _SOLO_UN_CODICE.search(p) and not _SOLO_UN_CODICE.search(o) and not re.search(r"\bpassword dimenticata\b", o):   # «Codice inviato»: manca ancora di scriverlo
        return False
    if _di_un_altra_cosa(p, o):
        return False
    if leva(o):
        return bool(_DICE_TOLTO.search(parola)) or bool(_ANCHE_COSI.search(p)) or bool(_LE_PREFERENZE.search(p))
    if _DICE_TOLTO.search(parola):   # voleva attivare, e la pagina dice «disattivate»
        return False
    if re.search(r"\b(?:sei|hai|you're|you are) .*(?:iscritt|registrat|collegat|subscribed|registered|connected)", parola) and not _VUOLE_ENTRARE.search(o):
        return False
    if re.search(r"\b(?:accesso|login|autenticazione|log ?in|sign ?in)\b", p) and not _VUOLE_ENTRARE.search(o):
        return False
    return not ((_UN_ORDINE.search(p) or _IL_PAGAMENTO.search(p) or re.search(r"pagat|paid|bezahlt", parola)) and re.search(r"confermat|completat|ricevut|effettuat|riuscit|pagat|inoltrat|approvat|confirmed|completed|received|placed|paid|approved|bezahlt|erfolgreich", parola) and not _VUOLE_ORDINARE.search(o))


def dice_fatto(riga, obiettivo="") -> bool:
    """Quella riga dice che e' andata? Un pezzo alla volta: «Richiesta inviata. Ti risponderemo appena possibile» si'; «qualcuno potrebbe avere prenotato», «sara' confermata», «non e' stata salvata» no.

    obiettivo: che cosa voleva fare; se si sa, la conferma dev'essere di quello."""
    o = piano(obiettivo)
    return any(_lo_dice(frase, o) for frase in re.split(r"[.!;:\n]+\s+|(?<=\?)\s+", str(riga or "")))


_DA_TUTTI = re.compile(r"\b(?:tutt[ie]|all)\b")


def _lo_dice(frase: str, o: str) -> bool:
    for i, pezzo in enumerate(pezzi := re.split(r",\s+", frase)):
        p = piano(pezzo)
        if "?" in pezzo or i and _A_PATTO_CHE.search(piano(pezzi[i - 1])):   # «Confermando, non riceverai piu' le nostre email»
            continue
        if o and leva(o) and (piu := _NON_PIU.search(p)) and not _FORSE.search(re.sub(r"\bsara\b|\bverra\w*|\bwill\b", " ", p[:piu.end()])) and not _A_PATTO_CHE.search(p[:piu.start()]) and not re.search(r"\bnon e (?:ancora|piu possibile|piu disponibile)\b", p):
            return True
        if _IN_UNA_PAROLA.fullmatch(p) and not _E_UN_NOME.search(p):   # il pulsante «Segui» che diventa «Seguito»
            return not o or bool(_DICE_TOLTO.search(p)) == leva(o)
        if ERRORE.search(re.sub(r"\bbloccat\w*", " ", p) if re.search(r"\bblocc", o) else p) and not _BENE_DAVVERO.search(p):
            continue
        if _DA_TUTTI.search(o) and (tolti := re.fullmatch(rf"(?:\w+ ){{1,3}}(?:{_TOLTO})[ie]", p)) and any(w[:5] in o for w in tolti[0].split()[:-1] if len(w) > 4):   # «Dispositivi scollegati», per chi esce da tutti
            return True
        for m in RIUSCITO.finditer(p):
            prima, dopo = p[:m.end()], p[m.end():]
            if _FORSE.search(prima) or _NON_E.search(prima) or _SOLO_POI.search(dopo) or _E_UN_NOME.search(prima) or o and not leva(o) and re.search(r"\bgia\b", prima):   # «Email gia' registrata»: da un altro
                continue
            if _DI_QUANDO.match(dopo) and not (o and leva(o) and _DICE_TOLTO.search(m[0])) and not re.search(r"(?:spostat|anticipat|posticipat|riprogrammat|prenotat|rinnovat)[oaie]$", m[0]):   # «Sei iscritto dal 2019», «creato nel 2019»: e' successo prima
                continue
            if not o or _c_entra(p, m, o):
                return True
    return False


# ------------------------------------------------------------------ quello che la pagina ha scritto di nuovo
_IN_UNA_PAROLA = re.compile(rf"(?:{PARTICIPIO}|seguit)[oa]|{DONE}|following", _I)   # il pulsante «Iscriviti» che diventa «Iscritto»
_CI_SI_LEGGE = re.compile(r"(?:la pagina avvisa|si legge in piu'|e' comparso per un attimo|si e' aperto un riquadro davanti|adesso sei su|il titolo ora e'|il sito sta ancora)")


def righe_lette(cambi: list[str], avvisi: list[str]) -> list[str]:
    """Quello che la pagina ha scritto di nuovo. I nomi dei pulsanti comparsi e spariti no: «Articoli salvati» e' un link del menu."""
    fra = lambda c: re.findall(r"«([^«»]{4,200})»", c)  # noqa: E731
    return [*avvisi, *(r for c in cambi if _CI_SI_LEGGE.match(c) for r in fra(c) if not (c.startswith(("adesso sei su", "il titolo")) and strade.E_ACCESSO.search(piano(r)))), *(r for c in cambi if c.startswith("comparsi ") for r in fra(c) if _IN_UNA_PAROLA.fullmatch(piano(r)))]


_POSTA = re.compile(r"\b(?:e-?mail|mail|posta elettronica|casella di posta|inbox|correo|courriel)\b")
_ARRIVATA = re.compile(r"\b(?:inviat\w*|mandat\w*|spedit\w*|invieremo|manderemo|riceverai|arrivera|sent|emailed|enviad\w|envoye\w*|gesendet)\b|\b(?:apri|controlla|guarda|verifica|vai (?:nella|alla)|check|open|revisa|verifiez|prufe)\b")
_PER_AVVISO = re.compile(r"\b(?:per la tua sicurezza|avviso|riepilogo|ricevuta|benvenuto|newsletter|receipt|summary|welcome)\b")


def nella_posta(righe: list[str]) -> str:
    """La riga che dice che c'e' un'email da aprire: «Ti abbiamo inviato un'email per confermare la disdetta». "" = nessuna."""
    return next((r for r in righe if _POSTA.search(p := piano(r)) and _ARRIVATA.search(p) and not _PER_AVVISO.search(p) and not _NON_E.search(p)), "")


def una_frase(righe: list[str], avvisi: list[str], obiettivo) -> str:
    """Quello che la pagina ha scritto di nuovo, da ripetere all'utente quando non e' chiaro se e' fatta: prima quello che parla della sua cosa, poi gli avvisi. Non due parole di titolo, non i cookie, non una pubblicita' uscita per caso."""
    sue = {w[:5] for w in re.findall(r"[a-z]{5,}", piano(obiettivo))}
    frasi = [r for r in righe if any(w[:5] in sue for w in re.findall(r"[a-z]{5,}", piano(r)))] + avvisi
    return next((" ".join(r.split()) for r in frasi if len(r.split()) >= 3 and len(r) <= 170 and not (_PER_LEGGE.search(piano(r)) and not _PER_LEGGE.search(piano(obiettivo)))), "")


_NON_ANDATA = re.compile(rf"\bnon (?:e|sono|sei|siamo|abbiamo|hai) (?:ancora )?(?:stat[oaie] )?(?:possibile|riuscit[oaie]|(?:{PARTICIPIO})[oaie])\b|\b(?:operazione|richiesta|procedura) (?:non riuscita|fallita|rifiutata|respinta|negata)\b|\bimpossibile \w+|\b(?:has|have|was|were|could|can|is)(?: not|n't) (?:been |be )?(?:{DONE}|completed|processed)\b|"
                         r"\bcannot be \w+ed\b|\b(?:qualcosa e andato storto|something went wrong|an error occurred|si e verificato un (?:errore|problema)|errore (?:del server|imprevisto|generico|interno))\b|\b(?:operation|request|payment|transaction|order) failed\b|"
                         rf"\bnon (?:{PARTICIPIO})[oaie]\b|\bnot (?:{DONE}|completed|processed)\b|\bnon (?:e |sono |siamo )?andat[oaie] a buon fine\b|\bsessione scaduta\b|\bsession (?:has )?expired\b|\b(?:fondi|credito|saldo|disponibilita|plafond) (?:e |sono )?insufficient[ei]\b|\binsufficient (?:funds|balance|credit)\b")
# Un pagamento, una carta, una richiesta respinti. «Cookie rifiutati» invece e' quello che voleva.
_RESPINTA = re.compile(r"\b(?:pagament\w+|cart[ae]|transazion\w+|operazion\w+|autorizzazion\w+|ordin[ei]|richiest[ae]|bonific\w+|domanda|addebit\w+|prenotazion\w+|payments?|cards?|transactions?|orders?|requests?|pago|tarjeta|paiement|carte|zahlung|karte|booking)\b.{0,24}?\b(?:rifiutat\w|respint\w|negat\w|fallit\w|declined|refused|rejected|denied|rechazad\w|refusee?|echouee?|abgelehnt|fehlgeschlagen|recusad\w)\b")
# «Pagamento annullato», per chi pagava: non e' andata. Per chi annullava, si'.
_ANNULLATO = re.compile(r"\b(?:pagament\w+|transazion\w+|operazion\w+|ordin[ei]|acquist[oi]|bonific\w+|prenotazion\w+|payments?|transactions?|orders?|purchase|booking|pedido|commande|bestellung)\b.{0,24}?\b(?:annullat\w|cancellat\w|interrott\w|cancell?ed|aborted|cancelad\w|annulee?|storniert|scadut\w)\b")


def dice_no(riga, obiettivo="") -> bool:
    """Quella riga dice che non e' andata? «La carta non e' stata bloccata», «Operazione non riuscita»."""
    return any((_NON_ANDATA.search(p := piano(pezzo)) or _RESPINTA.search(p) and "rifiut" not in piano(obiettivo) or _ANNULLATO.search(p) and _COMPRA_O_PAGA.search(piano(obiettivo)) and not leva(obiettivo)) and "?" not in pezzo and not re.search(r"\b(?:se|if|quando|when)\b", p) and not (leva(obiettivo) and _NON_PIU.search(p)) for pezzo in re.split(r"[.!;\n]+\s+|(?<=\?)\s+", str(riga or "")))


# ------------------------------------------------------------------ il pulsante che dice di si'
_SI = re.compile(r"^(?:si|yes|certo|sure|conferma|confermo|confirm|procedi|proceed|ok|okay|va bene)\b[ ,!:]*(?P<resto>.*)$")
_AVANTI = re.compile(r"^(?:continua|prosegui|continue|avanti|vai avanti|inizia|comincia|iniziamo|start|get started|begin|next|richiedi|request|voglio|invia|submit)\b[ ,!:]*(?P<resto>.*)$")
_MA_RESTA = re.compile(r"\b(?:mantien\w*|mantener\w*|rest[aoi]\w*|riman\w*|tien\w*|conserv\w*|keep|stay|remain|sconto|offerta|discount|offer|non|no|not|don't|google|facebook|apple|microsoft|senza|indietro|back|dopo|later|altr[aoei]|scopri|guard\w+|ascolt\w+|acquist\w+|shopping|leggere)\b")
_LASCIA_STARE = re.compile(r"^(?:no\b.*|annulla|cancel|indietro|torna .*|chiudi|close|mantieni.*|resta.*|rimani.*|keep.*|stay.*|go back|back|non ora|not now|lascia.*|esci)$")
QUEL_GESTO = re.compile(r"\b(?:disdi\w*|disdett\w*|cancella .{3,}|cancellare|elimin\w*|rimuov\w*|disattiv\w*|disabilit\w*|annulla .{3,}|annullament\w*|annullare|chiud\w+ .{3,}|chiusura|blocc\w*|interromp\w*|termina\w*|revoc\w*|scolleg\w*|disconnett\w*|disiscriv\w*|delete|remove|cancel .{3,}|deactivate|disable|close .{3,}|block|unsubscribe|end .{3,})")
_COMUNQUE = re.compile(r"^(?:e |and )?(?:comunque|lo stesso|definitivamente|ora|adesso|subito|davvero|avanti|e continua|e procedi|anyway|now|continue|(?:lo |la )?(?:voglio|confermo)|sono sicur[oa]|i'm sure|i am sure|sure|la (?:mia |tua )?(?:scelta|richiesta|operazione)|(?:la )?procedura|my choice|request)?\W*$")


_E_UN_AVVISO = re.compile(r"^(?:ok|okay|va bene)$")   # da solo, senza un «Annulla» accanto, non e' una domanda


def lascia_stare(nomi: list[str]) -> bool:
    """Il pulsante che lascia tutto com'e': «Annulla», «Mantieni l'abbonamento», «Non ora»."""
    return any(_LASCIA_STARE.match(n) and not re.match(r"no,? (?:grazie|thanks)\b[ ,!:]+\w", n) for n in nomi)


FACOLTATIVO = re.compile(r"\b(?:facoltativ\w|optional|opzionale|se vuoi)\b")
CONSAPEVOLE = re.compile(r"\b(?:ho (?:letto|capito|compreso)|confermo|sono (?:consapevole|sicur[oa])|capisco|accetto|i (?:understand|confirm|agree|have read)|voglio (?:eliminare|cancellare|chiudere|disdire))\b")


def dice_si(nomi: list[str], obiettivo, altri_no: bool = True) -> int | None:
    """Quel pulsante conferma quello che voleva? 0 = lo dice con le sue parole («Si', disdici», «Conferma la disdetta»), 1 = «Si'», «Conferma», 2 = «Continua», «Inizia», 3 = «Richiedi il file» accanto ad «Annulla». None = no.

    altri_no: accanto c'e' anche il pulsante per lasciar stare; senza, «Cancella» da solo potrebbe essere «annulla»."""
    o, meglio = piano(obiettivo), None
    if any(strade.ESCI.match(n) for n in nomi) and (una := strade.strada(o)) and una.nome == "uscire":   # «Vuoi uscire?»: «Esci»
        return 0
    toglie, gesto = leva(o), (o.split() or [""])[0][:5]
    for n in nomi:
        n = re.sub(r"^(?:no,? (?:grazie|thanks)|no thank you)\b[ ,!:]+(?=\w)", "", n)   # «No grazie, disdici»: il no e' allo sconto
        if len(n.split()) > 8 or _LASCIA_STARE.match(n):
            continue
        si, avanti = _SI.match(n), _AVANTI.match(n)
        resto = (si or avanti)["resto"] if si or avanti else n
        if _MA_RESTA.search(resto):
            continue
        suo = bool(QUEL_GESTO.search(n) or altri_no and n == "cancella" or (si or avanti) and re.match(r"(?:annulla|cancella|cancel)\b", resto)) if toglie else len(gesto) == 5 and any(x.startswith(gesto) for x in re.findall(r"\w+", resto))
        quanto = 0 if suo and (si or avanti or toglie) else 1 if si and _COMUNQUE.match(resto) and (altri_no or not _E_UN_AVVISO.match(n)) else 2 if avanti and _COMUNQUE.match(resto) else 3 if avanti and altri_no else None
        if quanto is not None:
            meglio = quanto if meglio is None else min(meglio, quanto)
    return meglio
