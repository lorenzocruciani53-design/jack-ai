"""Le domande di conoscenti.py nelle altre lingue: «que m'a écrit Paul ?», «was hat mir Anna geschrieben?», «any new messages from Mum?».

Il 25/12/2026 finivano intere in un motore di ricerca, coi nomi dentro. Gli stessi due livelli: parla() ferma le ricerche che partono da
sole, chiede() anche quelle dell'AI, e solo senza dubbi. Qui i nomi non si riconoscono: conta che l'abbiano scritto o detto «a me».
Le frasi arrivano da da_cercare._piatto: minuscole, senza accenti, con gli apostrofi dritti («répondu» e' «repondu», «mandó» e' «mando»).
"""
from __future__ import annotations

import re

_UNA = r"[\w'-]+"            # una parola
_P = rf"(?:{_UNA} )"         # una parola in mezzo
# «On m'a dit que le métro est fermé, c'est vrai ?»: la domanda e' su quello che viene dopo «che».
_NON_CHE = r"\b(?! ?,? ?(?:que|qu'|si|dass|ob|that|if)\b)"
_FINE = r"[^,;:?]{0,40}\?"   # una domanda e nient'altro
_CHI = r"(?:(?!(?:por|porque|que|como|si|pourquoi|comment|warum|wieso|wie|why|how|if)\b)[\w'-]+ )"   # «¿por qué me ha escrito Hacienda?» si puo' cercare

# Quello che hanno mandato o detto «a me»; «a noi» solo coi messaggi: «cosa ci ha detto Darwin?» si cerca.
_FR_MESSO = r"(?:(?:re)?ecrit|repondu|(?:r)?envoye|transfere|(?:r)?appele|telephone|contacte|cherche)(?:e|s|es)?"
_FR = (rf"(?:\b(?:m'|me l'|me les |m'en )(?:a|ont|avait|avaient) (?:deja |encore |bien |pas )?(?:{_FR_MESSO}|(?:dit|demande|propose|promis|raconte|explique|confirme|laisse)(?:e|s|es)?)"
       rf"|\bnous (?:l'|les )?(?:a|ont) (?:deja |encore )?{_FR_MESSO}){_NON_CHE}")
_ES_MESSO = r"(?:escrito|respondido|contestado|mandado|enviado|reenviado|llamado|buscado)"
_ES = (rf"(?:\bme (?:l[oae]s? )?(?:ha|han|habia|habian) (?:ya )?(?:{_ES_MESSO}|dicho|pedido|preguntado|contado|prometido|avisado|explicado|confirmado|dejado)"
       rf"|\bnos (?:l[oae]s? )?(?:ha|han) (?:ya )?{_ES_MESSO}){_NON_CHE}")
_ES_FECE = (r"\b(?:me|nos) (?:l[oae]s? )?(?:escribio|escribieron|respondio|respondieron|contesto|contestaron|mando|mandaron|envio|enviaron|reenvio|llamo|llamaron|dijo|dijeron|pidio|pidieron|"
            rf"pregunto|preguntaron|conto|prometio|aviso|avisaron){_NON_CHE}")
_DE_MESSO = r"(?:(?:zuruck)?geschrieben|geantwortet|geschickt|gesendet|weitergeleitet|angerufen|zuruckgerufen|gesucht)"
_DE_DETTO = rf"(?:{_DE_MESSO}|gesagt|gefragt|gebeten|erzahlt|versprochen|vorgeschlagen|mitgeteilt|erklart|bestatigt)"
_DE = (rf"(?:\b(?:hat|haben|hatte|hatten) {_P}{{0,3}}?(?:(?:mir|mich) {_P}{{0,5}}?{_DE_DETTO}|uns {_P}{{0,5}}?{_DE_MESSO})"
       rf"|\b(?:mir|mich) {_P}{{0,5}}?{_DE_DETTO} (?:hat|haben|hatte)){_NON_CHE}")
_PT_FECE = (r"(?:escreveu|escreveram|respondeu|responderam|mandou|mandaram|enviou|enviaram|encaminhou|ligou|ligaram|telefonou|procurou|disse|disseram|pediu|pediram|perguntou|perguntaram|"
            r"contou|prometeu|avisou|avisaram|confirmou)")
_PT = rf"(?:\b(?:me|nos) (?:ja )?{_PT_FECE}|\b{_PT_FECE}-(?:me|nos|mo|mos|ma|mas)){_NON_CHE}"
_EN_MESSO = r"(?:text(?:ed)?|wr(?:ite|itten)|messaged?|repl(?:y|ied)|answer(?:ed)?|call(?:ed)?|ring|phoned?|forward(?:ed)?)"
_EN = (rf"\b(?:did|has|have|had) {_P}{{1,3}}?(?:(?:{_EN_MESSO}|sen[dt]|tell|told|sa(?:y|id)|ask(?:ed)?|promised?) (?:{_P}{{0,3}}?(?:to|with) )?me"
       rf"|(?:{_EN_MESSO}|sen[dt]) (?:{_P}{{0,3}}?(?:to|with) )?us){_NON_CHE}")

# I messaggi di qualcuno: «what's Paul's last message?», «¿algún mensaje nuevo de Marta?», «neue Nachrichten von Anna?»
_I_MESSAGGI = (r"\b(?:new|unread|last|latest|recent) (?:whatsapp )?(?:messages?|texts?|whatsapps?|voice notes?) from\b|\w's (?:last|latest|new|unread) (?:messages?|texts?|repl(?:y|ies)|answers?)\b|"
               r"\b(?:derniers?|nouveaux?) messages? (?:de |d'|avec )|\bmessages? non lus?\b|\b(?:ultim|nuev)[oa]s? (?:mensajes?|whatsapps?) (?:de|con)\b|\bmensajes? (?:nuevos? de|sin leer)\b|"
               r"\b(?:letzte|neue|neueste|ungelesene)[nrs]? nachricht(?:en)? (?:von|mit)\b|\bungelesene nachricht|"
               r"\b(?:ultim|nov)[oa]s? mensage(?:m|ns) (?:d[eoa]s?|com)\b|\bmensage(?:m|ns) (?:nao lidas?|novas? d[eoa]s?)\b")
# Se si e' fatto vivo, e nient'altro: «Paul a répondu ?», «hat Anna geantwortet?», «¿ha contestado Marta?»
_SI_E_FATTO_VIVO = (rf"^(?:et |y |und |e |and )?¿?(?:(?:est-ce que |est-ce qu'){_P}{{1,3}}?a (?:deja )?(?:repondu|ecrit|appele|rappele)|{_P}{{0,2}}?a-t-(?:il|elle) (?:deja )?(?:repondu|ecrit|appele|rappele)|"
                    rf"(?:ya )?(?:ha|han) (?:ya )?(?:respondido|contestado|escrito|llamado)(?: {_UNA}){{0,3}}|{_P}{{1,2}}?(?:ya )?(?:ha|han) (?:ya )?(?:respondido|contestado|llamado)|"
                    rf"(?:hat|haben) {_P}{{1,4}}?(?:geantwortet|(?:zuruck)?geschrieben|angerufen|zuruckgerufen)|(?:[oa] )?{_P}{{1,2}}?ja (?:respondeu|escreveu|ligou))\W*$")

_PARLA = [re.compile(r) for r in (_FR, _ES, _DE, _PT, _EN, rf"\b(?:quien|que|cuando|cuantos|donde|a que hora|cual) {_P}{{0,4}}?{_ES_FECE}", _I_MESSAGGI, _SI_E_FATTO_VIVO)]
# Con una di queste parole la risposta puo' stare sul web, come in conoscenti._SERVE_ALTRO: «m'a écrit l'Urssaf, qu'est-ce que ça veut dire ?»
_SERVE_ALTRO = re.compile(
    r"\b(?:mean\w*|scams?|fraud\w*|legal\w*|illegal|virus\w*|should i|can i|do i (?:have|need)|must i|refund\w*|risk\w*|"
    r"veut(?:-il)? dire|signifi\w+|arnaque\w*|escroquerie|dois-je|je dois|puis-je|je peux|que faire|risque\w*|amende|plainte|rembours\w+|"
    r"quieren? decir|estafas?|timo|fraude|debo|tengo que|puedo|que hago|riesgos?|multa|denunci\w+|reclam\w+|reembols\w+|"
    r"bedeutet|hei(?:ß|ss)t das|betrug|abzocke|muss ich|soll ich|darf ich|kann ich|was tun|strafbar|bu(?:ß|ss)geld|mahnung|risiko|erstattung|"
    r"querem? dizer|golpe|burla|devo|posso|tenho (?:de|que)|o que faco|crime|risco)\b")
_CHIEDE = [re.compile(r) for r in (
    # che cosa, chi, quando… «a me»
    rf"\b(?:que|qu'est-ce que|qui|quand|ou|quel(?:le)?s?|combien(?: de)?|a quelle heure|quoi) {_P}{{0,5}}?{_FR}",
    rf"(?<!por )(?<!para )\b(?:que|quien|quienes|cuando|cuant[oa]s?|donde|cual(?:es)?|a que hora) {_P}{{0,4}}?(?:{_ES}|{_ES_FECE})",
    rf"\b(?:was|wer|wann|wo|welche[nrs]?|wie viele|wie oft|um wie ?viel uhr) {_P}{{0,3}}?{_DE}",
    rf"(?<!por )(?<!para )\b(?:que|quem|quando|quant[oa]s|onde|qual|quais|a que horas) {_P}{{0,5}}?{_PT}",
    rf"\b(?:what|when|where|who|which|how many|what time) {_P}{{0,3}}?{_EN}",
    # se l'ha cercato qualcuno, e nient'altro: «Paul m'a répondu ?», «did anyone text me?»
    rf"^(?:jack,? )?(?:est-ce que {_P}{{1,3}}?|est-ce qu'{_P}{{1,3}}?|{_CHI}{{1,2}}?){_FR}{_FINE}", rf"^(?:jack,? )?¿?{_CHI}{{0,2}}?{_ES}{_FINE}", rf"^(?:jack,? )?{_DE}{_FINE}",
    rf"^(?:jack,? )?{_CHI}{{0,3}}?{_PT}{_FINE}", rf"^(?:jack,? )?(?:did|has|have) {_P}{{1,2}}?(?:just |already |ever )?{_EN_MESSO} (?:to )?(?:me|us)\b{_FINE}")]


def parla(piatto: str) -> bool:
    """Riguarda persone che conosce lui: l'app non la cerca da sola."""
    return any(r.search(piatto) for r in _PARLA)


def chiede(piatto: str) -> bool:
    """Chiede proprio chi l'ha cercato, o cosa gli hanno scritto o detto: sul web non si cerca, nemmeno se lo chiede l'AI."""
    return not _SERVE_ALTRO.search(piatto) and any(r.search(piatto) for r in _CHIEDE)
