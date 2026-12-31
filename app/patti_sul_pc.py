"""I patti, fuori dal browser di Jack: «Accetto i termini», «Attiva la prova gratuita», «Crea account», «Candidati ora», «Firma» (31/12/2026).

Prima di premerli si chiede, come nel browser di Jack, anche nel Chrome dell'utente, nell'installazione di un programma e con Invio da tastiera. Quali sono, e quando li ha ordinati lui, lo dice voci_che_mostrano.py:
la regola e' quella. Qui c'e' quello che sullo schermo cambia:
- che cosa si sta per premere: il nome che sta nell'elenco della finestra, la scritta nel punto cliccato, il pulsante dov'e' il cursore, o quello sotto al campo dove si preme Invio;
- di chi parla quel pulsante: in un programma «Rinnova abbonamento» e' di un cliente, «Candidati» e' un elenco, «Accetta» in Word prende una modifica. Li' non si disturba;
- che cosa si accetta con «Accetto» e basta: lo dice la scritta piu' vicina al pulsante, perche' in cima alla pagina puo' esserci l'avviso dei cookie e in fondo c'e' sempre «Informativa sui cookie»;
- la casella dei termini: nel browser di Jack si rivede nella conferma del modulo, qui si chiede.
Di un punto vale la scritta piu' vicina, come per i pagamenti (permessi_pc.non_paga). Quello che paga resta fuori: lo rifiuta gia' il PC, e una domanda prima di un no sicuro non serve.

Sta sul server: vale per ogni computer, anche con un Jack di prima."""
from __future__ import annotations

import re

from . import chi_paga, elenco_visto, gesti_delicati, parole_pc, voci_che_mostrano as V
from .quale_riga import liscio

_SPUNTE = ("casella", "scelta")
_DI_UN_ELENCO = ("riga", "voce di elenco", "voce")
_MAI = ("campo di testo", "area di testo", "campo file", "menu a tendina", "cursore", "scheda", *_DI_UN_ELENCO)   # si riempiono, si aprono o si scelgono: «Candidati forno.xlsx» e' un file
_UN_FILE = re.compile(r"\.(?:docx?|xlsx?|pptx?|pdf|txt|od[tsp]|csv|jpe?g|png|zip|rtf|eml|msg|html?)$")
_STRADA = re.compile(r"^.*\s[>›→]\s*")   # «Aiuto > Registrati…»
_BARRA = re.compile(r"(?i)barra degli indirizzi|cerca o digita|address and search|address bar|search or enter|adressleiste|barre d.adresse|barra de direcciones|barra de endere")

# ------------------------------------------------------------------ in un programma le stesse parole dicono un'altra cosa
_ABBONAMENTO = re.compile(r"\b(?:abbona|subscri|membership|abonn|suscri|assina)")
_PROVA_VERA = re.compile(r"\b(?:grat(?:is|uit\w*)|free|trial|kostenlos\w*|(?:periodo|versione) di prova|\d+ (?:giorni|mes[ei]|days?|months?|tage|jours|dias))\b|^(?:passa a|upgrade to|go|get)\b|"
                         r"^(?:prova|try|ottieni) (?:\w+ )?(?:premium|pro|plus|gold|prime)\b|^abbona(?:ti|rsi) (?:ora|adesso|subito|qui|a|al|alla|per|con)\b|\b(?:senza costi|a costo zero)\b")   # «Inizia la prova» e' anche quella di stampa, o un esame; «Abbonati» l'elenco di una palestra
_ISCRIVE_LUI = re.compile(r"^(?:registrami|iscrivimi|(?:attiva|activate) (?:(?:il )?(?:tuo|mio)|your|my) account)\b|\b(?:crea(?:re)?|create|creer|crear|criar)\b.{0,25}?\b(?:account|compte|cuenta)\b|\bkonto (?:erstellen|eroffnen)\b|^(?:ora |jetzt |je m')?(?:registrarsi|registrati(?:$| (?:ora|qui|adesso|subito|gratis|per|con|su)\b)|iscriviti|iscriversi|"
                          r"sign up|register (?:now|here|today|free|online|your account|an account)|registrieren|s'inscrire|inscrivez-vous|registrarse|registrate(?:$| (?:ahora|aqui|gratis|con|en)\b)|inscribirse|inscribete|(?:inscr|cadastr)\w{0,8}-se|"
                          r"(?:subscribe|abonnieren|s'abonner)(?: (?:now|today|jetzt))?$)")
_DI_ALTRI = re.compile(r"\b(?:accettat|accettazion|approvat|approvazion|accepted|acceptance)|\b(?:client[ei]|soci[oa]?|ospit[ei]|inquilin[oi]|conduttor[ei]|pazient[ei]|alliev[oiae]|genitor[ei]|fornitor[ei]|dipendent[ei]|customers?|patients?|guests?|tenants?|members?|suppliers?)\b")
_POSTA = re.compile(r"(?i)\boutlook\b|\bthunderbird\b|\bmail\b|\bposta\b|\b(?:messaggio|message) \(|\bnuovo messaggio\b|\bnew message\b")   # li' «Firma» e' quella in fondo alle mail
_CHI_FIRMA = re.compile(r"(?i)firm|sign|pdf|acrobat|reader|foxit|dike")   # altrove «Firma contratto» e' la firma di un cliente
_RIUNIONE = re.compile(r"(?i)\b(?:meet|zoom|teams|webex|jitsi|whereby|skype|riunione|meeting)\b")
_UN_DOCUMENTO = re.compile(r"(?i)(?:^|\W)(?:word|writer|excel|calc|powerpoint|impress|pages|onlyoffice|(?:documenti|fogli|presentazioni) google|google (?:docs|sheets|slides))(?: online| per il web)?\W*$")   # li' si accettano le modifiche
_CHIAMATA = re.compile(r"\b(?:attesa|chiamat\w*|rispond\w*|termina|audio|video|riunion\w*|invit[oi]|hold|calls?|answer|meeting|end)\b")
_CI_CHIAMANO = re.compile(r"chiamata\b.{0,20}\bin arrivo|\bti sta (?:video)?chiamando|\bincoming (?:\w+ )?call|\bis calling\b")
# «Accetta e continua», «Continua e accetta», «Ho letto e accetto». Non «Accetta e passa alla successiva», «Accetta e stampa la comanda», «Approva e notifica», «Verifica e approva».
_E = r"(?:e|ed|and|&|und|et|y|\+)"
_VA_AVANTI = (r"continu|contin|prosegu|proced|proceed|install|avanti|vai\b|iniz|cominci|entra\b|entrar|acced|iscriv|registrat?i\b|scaric|firm|abbon|start|begin|enter|join|sign|download|subscrib|next|weiter|fortfahr|poursuiv|telecharg|seguir|avan[cz]|descarg|baix|instal")
_IN_UN_SITO = r"invi|submit|send|apri|open|crea|registr|regist|attiv|activ|prov|try|get\b|ottien|usa\b|use\b|unisci|partecip|aggiorn|update|go\b|play|navig|connett|connect\b|colleg"
_E_AVANTI, _E_AVANTI_IN_RETE = (re.compile(rf"^(?!approv)\S+(?: \S+){{0,2}} {_E} (?:{x})|^(?:{_VA_AVANTI}|legg|read)\w* {_E} (?!approv)|\b(?:ho (?:letto|preso visione)|i have read|i've read|ich habe|j'ai lu|he leido)\b") for x in (_VA_AVANTI, f"{_VA_AVANTI}|{_IN_UN_SITO}"))
_PATTO = re.compile(rf"\b(?:{V._COL_PATTO}|consenso|consent|processing)\b")
_FORTE = re.compile(rf"\b{V._I_TERMINI}\b")
_SI_LEGA = re.compile(rf"^\S+(?: \S+){{0,2}} {_E} (?:iscriv|registrat[ie]\b|(?:crea|apri|create|open)\b.{{0,20}}\b(?:account|profilo|conto)\b|firma\b|abbonat|candidat[ie]\b|sign\b|subscribe|register\b)")   # «Accetta e registrati»: l'avviso dei cookie non lo dice mai
_LICENZA = re.compile(r"\b(?:contratto di licenza|licenza d'uso|condizioni (?:di licenza|d'uso|di utilizzo|generali|di servizio)|termini (?:di servizio|e condizioni|d'uso|di licenza|di utilizzo)|(?:end[- ]user )?(?:software )?licen[cs]e (?:agreement|terms)|eula|terms (?:of (?:service|use)|and conditions)|"
                      r"lizenz(?:vertrag|vereinbarung|bedingungen)|nutzungsbedingungen|contrat de licence|conditions (?:d'utilisation|generales)|contrato de licen[cs]\w*|terminos (?:de|y) \w+|termos de \w+)\b")
_DI_UN_PROGRAMMA = re.compile(r"\b(?:contratto di licenza|licenza (?:d'uso|software)|condizioni di licenza|eula|licen[cs]e (?:agreement|terms)|lizenz(?:vertrag|vereinbarung|bedingungen)|contrat de licence|contrato de licen[cs]\w*)\b")
_COMINCIA = re.compile(rf"(?:(?:si|ok|okay|yes)\W+)?(?:i |ich |je |j')?{V._DICE_SI}\b|ho (?:letto|preso visione)\b|i(?: have|'ve) read\b|(?:dichiar|conferm|attest|certific)\w+ (?:di aver|che ho)|autorizzo\b|(?:do|presto|esprimo|fornisco) il (?:mio )?consenso\b|i (?:have )?(?:reviewed|confirm|declare|certify|acknowledge|authori[sz]e|give)\b")   # la scritta che si clicca, e non la frase che ne parla
_NE_PARLA = re.compile(r"(?:l')?(?:accettan|accettat|accettaz|approvat|approvaz|accepting|accepted|acceptan)")   # «Accettazione», «Accettato»: e' un nome, o e' gia' successo
_IO = re.compile(r"\b(?:accetto|acconsento|approvo|sottoscrivo|concordo|acepto|aceito)\b|\bi (?:accept|agree|consent|have read)\b|\bich\b|\bje\b|\bj'")
_SI_INSTALLA = re.compile(r"\b(?:install(?!azioni|ations|ator|at[oaie]\b|ed\b)\w*|setup|configurazione guidata)\b")   # li' «Accetto» e' sempre la licenza; «Installazioni» e' l'elenco di un idraulico
_INSTALLAZIONE = re.compile(r"\b(?:install\w*|setup|licen[zcs]\w*|contratto|agreement|eula|wizard|configurazione guidata|termini|terms|welcome|benvenut\w*)\b")
# «Invia candidatura», «Completa la registrazione»: in una chat e in una mail c'e' la conferma di quello che parte, nel browser di Jack quella del modulo, qui questa.
_MANDA, _SUA = r"^(?:invia|inviare|manda|mandare|submit|send|envoyer|enviar", r" (?:(?:la|il|the|my|your|mia|tua|una|un|ma|mi|a) |l')*(?:"
_FINISCE = r"|completa|completare|concludi|finalizza|complete|finish|completer|completar"
_PARTE = {che: re.compile(x) for che, x in (
    ("candidatura", rf"{_MANDA}{_FINISCE}|conferma|confirm){_SUA}candidatur[ae]|curriculum|cv|application|domanda di (?:lavoro|ammissione|partecipazione)|solicitud de empleo)\b"),
    ("iscrizione", rf"{_MANDA}{_FINISCE}){_SUA}(?:domanda di )?(?:iscrizione|registrazione)|registration|sign[- ]?up|inscription|inscripcion)\b|^(?:enviar|completar) (?:el |mi )?registro\b|^(?:conferma|confirm){_SUA}iscrizione|registration|inscripcion)\b|^(?:procedi|prosegui|continua|proceed) (?:con (?:la |l')|alla |all'|to |with )(?:registrazione|iscrizione|registration|sign ?up)\b"),
    ("firma", r"^(?:adotta|adopt|conferma|confirm) (?:e|ed|and|&) (?:firma|sign)\b"))}


def _in_rete(finestra: str, elenco: dict) -> bool:
    """La finestra di un browser, o non si sa che cos'e': valgono le parole dei siti."""
    return not finestra.strip() or bool(chi_paga._TITOLO_DI_BROWSER.search(finestra)) or any(v[0] == "campo di testo" and _BARRA.search(v[1]) for v in elenco.values())


def _del_programma(che: str, v: str, finestra: str) -> bool:
    """In un programma del computer: l'abbonamento di un socio, l'elenco dei candidati, la prova di stampa, la firma delle mail."""
    if _DI_ALTRI.search(v):
        return True
    if _SI_INSTALLA.search(liscio(finestra)):   # chi installa e' l'utente: li' di clienti non ce ne sono
        return False
    if che == "prova":
        return not _PROVA_VERA.search(v) and not (_ABBONAMENTO.search(v) and chi_paga._DOVE_SI_COMPRA.search(finestra))
    if che == "iscrizione":
        return not _ISCRIVE_LUI.search(v)
    if che == "candidatura":
        return v == "candidati" or "domanda" in v
    return che == "firma" and bool(_POSTA.search(finestra) if " " not in v else re.match(r"firma\w* (?:tutt|document|contratt|modul|i |gli |le )", v) and not _CHI_FIRMA.search(finestra))


_LETTE = re.compile(r"SCRITTE SULLO SCHERMO, finestra «([^»\n]{0,300})»")
_SCRITTA = re.compile(r"(?m)^[ \t]*-[ \t]*\[(\d+),(\d+)\][ \t]*(\S[^\n]*)$")


def _lette(stato: dict, nome: str, chi: tuple, elenco: dict, dove: str, n: int | None, vero: str, a: dict) -> list[tuple[list[tuple[str, str]], int | None]]:
    """Quello che si legge in quella finestra, in fila: [([(tipo, scritta)], dov'e' il pulsante)]. Le righe del suo elenco (non quelle di una tabella: una chat dice di tutto), e quelle della foto se la foto e' la sua."""
    foto, v, fuori = str(stato.get("ultimo_schermo") or ""), V._nome(vero), []
    sua, in_foto = str((stato.get("finestre_pc") or {}).get(chi) or ""), (m[1] if (m := _LETTE.search(foto[:500])) else str(stato.get("finestra_in_foto") or ""))
    if nome != "pc_clicca" or sua[:60] == dove[:60]:
        numeri = [k for k, r in elenco.items() if r[0] not in _DI_UN_ELENCO][:500]
        qui = numeri.index(n) if n in numeri else next((i for i, k in enumerate(numeri) if elenco[k][0] != "testo" and V._nome(elenco[k][1]) == v), None)
        fuori.append(([(elenco[k][0], liscio(f"{elenco[k][1]} {elenco[k][2] if elenco[k][0] not in _SPUNTE else ''}"[:400]).strip()) for k in numeri], qui))
    if nome == "pc_clicca" or in_foto and in_foto[:60] == dove[:60]:
        punti = [(int(m[1]), int(m[2]), *_letta(m[3].strip()[:400])) for m in _SCRITTA.finditer(foto[:60_000])][:500]
        sue = [i for i, p in enumerate(punti) if V._nome(p[3]) == v]
        if len(sue) > 1 and nome == "pc_clicca":
            sue.sort(key=lambda i: abs(punti[i][0] - _numero(a.get("x"))) + abs(punti[i][1] - _numero(a.get("y"))))
        fuori.insert(0 if nome == "pc_clicca" else 1, ([(p[2], liscio(p[3])) for p in punti], sue[0] if sue else None))
    return fuori


_SI_RIEMPIE = ("campo di testo", "area di testo", "campo file", "menu a tendina")
_SCEGLIE = re.compile(r"(?:(?:si|ok|no|yes)\W+)?(?:i |non )?(?:accett|accept|acconsent|consent|agree|rifiut|reject|refus|declin|deny|ablehn|akzept|continua senza|salva (?:le )?preferenze)")
# Quello che c'e' accanto ad «Accetta» quando sono i cookie, anche se la scritta sopra e' tagliata prima di dirlo
_SCELTE_DEI_COOKIE = re.compile(r"\b(?:rifiuta(?:re)? (?:tutt|e (?:prosegui|continua|chiudi))|(?:reject|refuse|decline) all|senza accettare|without accepting|solo (?:i |quelli )?(?:necessari|tecnici|essenziali)|only (?:necessary|essential)|(?:necessary|essential) only|"
                                r"gestisci (?:le |i )?(?:opzioni|preferenze|scelte|consensi|cookie)|manage (?:my )?(?:options|choices|preferences|cookies|settings)|personalizza(?: (?:le )?(?:scelte|preferenze))?$|customi[sz]e$|scopri di piu e personalizza|"
                                r"alle ablehnen|(?:tout|tous) refuser|refuser tout|sans accepter|rechazar todo|(?:annunci|pubblicita|contenuti) personalizzat|personali[sz]ed (?:ads|advertising|content))")
_A_MEZZO = re.compile(rf"\W(?:i|il|le|la|lo|gli|l|the|to|di|del|delle|dei|with|den|die|der|les|los|las|os|as|nostr[aeio]|our|your|{V._DICE_SI})\W*$")
_SI_DICE = re.compile(rf"\b{V._DICE_SI}\b")
_TITOLO_DEI_TERMINI = re.compile(rf"^(?:(?:i|le|the|our|nostr[ie]|nuov[ie]|new|updated|leggi|rivedi|read|review)\s){{0,4}}(?:{_LICENZA.pattern})|"
                                 r"\b(?:aggiorn(?:a|iam)\w*|cambi(?:a|er)\w*|modific\w*|nuov[ie]|updat\w+|chang\w+|new|revised)\s{1,3}(?:\S{1,25}\s{1,3}){0,4}?(?:termini|condizioni|terms|conditions|agreement)\b|"
                                 r"\b(?:termini|condizioni|terms|conditions|agreement)\b.{0,40}?\b(?:aggiornat|cambiat|modificat|cambi(?:ano|eranno)|updated|changed|changing)")


def _unite(righe: list) -> list[str]:
    """Le scritte, ognuna intera: in una pagina una frase con dentro un link arriva a pezzi, «Per continuare accetta i» e poi «Termini di servizio»."""
    fuori = []
    for i, (tipo, detto) in enumerate(righe):
        if tipo in ("testo", "") and _SI_DICE.search(detto) and _A_MEZZO.search(detto):
            for t, d in righe[i + 1:i + 5]:
                if t not in ("link", "testo", ""):
                    break
                detto += f" {d}"
        fuori.append(detto[:400])
    return fuori


def _da_quella_parte(righe: list, qui: int, passo: int) -> list[int]:
    """Le righe da quella parte del pulsante, dalla piu' vicina: fino al primo campo, o ai pulsanti di un altro riquadro."""
    fuori, scritto, k = [], False, qui + passo
    while 0 <= k < len(righe) and len(fuori) < 40:
        tipo, detto = righe[k]
        if tipo in _SI_RIEMPIE or scritto and tipo in ("pulsante", "") and len(detto) < 40 and _SCEGLIE.match(detto):
            break
        scritto = scritto or tipo == "testo" or not tipo and len(detto.split()) > 4
        fuori.append(k)
        k += passo
    return fuori


def _dice(righe: list, qui: int | None, in_rete: bool, solo: bool) -> str:
    """Di che cosa parla la finestra a chi sta per premere quel pulsante: «patto», «cookie», "" = non si capisce. Vale la scritta piu' vicina: in cima alla pagina puo' esserci l'avviso dei cookie, coi suoi pulsanti, e in fondo c'e'
    sempre «Informativa sui cookie». solo: il pulsante dice «Accetto» e basta."""
    unite = _unite(righe)
    patto = {i for i, r in enumerate(righe) if r[0] not in ("pulsante", "scheda", "voce di menu") and V._LI_ACCETTA.search(unite[i])}
    cookie = {i for i, r in enumerate(righe) if r[0] not in ("link", "scheda") and V.avviso_dei_cookie(r[1])}
    scelte = {i for i, r in enumerate(righe) if in_rete and _SCELTE_DEI_COOKIE.search(r[1])}
    ne_parla = {i for i, r in enumerate(righe) if r[0] not in ("pulsante", "scheda", "voce di menu") and V._IMPEGNA["patto"].search(unite[i])}
    prima, dopo = ([], []) if qui is None else (_da_quella_parte(righe, qui, -1), _da_quella_parte(righe, qui, 1))
    for lato in (prima, dopo):
        if (vicina := next((i for i in lato if i in patto or i in cookie), None)) is not None:
            return "patto" if vicina in patto else "cookie"
    if scelte & {*prima, *dopo} if qui is not None else (cookie or scelte) and (solo or not patto):
        return "cookie"
    if ne_parla & {*prima, *dopo} or any(righe[i][0] in ("testo", "") and len(righe[i][1]) < 90 and _TITOLO_DEI_TERMINI.search(righe[i][1]) for i in prima):
        return "patto"
    if any(righe[i][0] == "link" and "cookie" in righe[i][1] for i in prima) and not any(_FORTE.search(righe[i][1]) for i in prima):
        return "cookie"
    lontano = lambda quali: min((abs(i - (qui or 0)) for i in quali), default=999)  # noqa: E731
    if patto and (qui is None or lontano(patto) < lontano(cookie)) or ne_parla and not cookie:
        return "patto"
    return "patto" if not in_rete and any(r[0] not in ("pulsante", "scheda") and len(r[1]) < 90 and _LICENZA.match(r[1]) for r in righe) else ""


def _e_un_patto(v: str, in_rete: bool, finestra: str, lette) -> bool:
    if _PATTO.search(v):
        return in_rete or not _DI_ALTRI.search(v)
    if _CHIAMATA.search(v):
        return False
    titolo, solo = liscio(finestra), bool(V._ACCETTA_E_BASTA.match(v))   # «Accetto», e sopra «se accetti i termini fai clic su Accetto»
    if not (del_titolo := _LICENZA.search(titolo)) and _UN_DOCUMENTO.search(chi_paga._TITOLO_DI_BROWSER.sub("", finestra)):
        return False
    if _SI_LEGA.search(v):
        return True
    fonti = lette()
    if solo and any(_CI_CHIAMANO.search(r[1]) for righe, _qui in fonti for r in righe):
        return False
    dice = next((d for righe, qui in fonti if (d := _dice(righe, qui, in_rete, solo))), "") or ("patto" if del_titolo or not in_rete and _SI_INSTALLA.search(titolo) else "")
    return dice == "patto" or not solo and not dice and bool((_E_AVANTI_IN_RETE if in_rete else _E_AVANTI).search(v))


def _impegno(tipo: str, vero: str, adesso: str, acceso, finestra: str, in_rete: bool, lette) -> str:
    """Come voci_che_mostrano.impegno, per una riga dell'elenco di una finestra. adesso: «spuntata», «non spuntata»; acceso: come deve restare."""
    v = V._nome(vero)
    if tipo in _MAI or "cookie" in v and not V._LI_ACCETTA.search(v) or _NE_PARLA.match(v) or not tipo and _UN_FILE.search(v) or tipo in _SPUNTE and (acceso is False or adesso in ("spuntata", "scelta")):
        return ""
    che = V.impegno(v) or next((k for k, r in _PARTE.items() if r.search(v)), "") or ("patto" if V._ACCETTA_E_BASTA.match(v) else "")
    if che == "patto":
        if tipo == "testo" and not _COMINCIA.match(v):
            return ""
        if tipo in _SPUNTE and not in_rete and not _INSTALLAZIONE.search(liscio(finestra)) and not (   # «Acconsente al trattamento dei dati»: e' il cliente
                _IO.search(v) and (_FORTE.search(v) or any(len(r[1]) < 90 and _DI_UN_PROGRAMMA.search(r[1]) for righe, _qui in lette() for r in righe))):
            return ""
        return che if _e_un_patto(v, in_rete, finestra, lette) else ""
    if not che or tipo in (*_SPUNTE, "link") or tipo == "testo" and che == "firma" and " " not in v:   # un link apre la pagina: non e' ancora iscriversi; «Firma», scritto li', e' il posto dove si firma
        return ""
    return "" if in_rete and v.startswith(("join", "unisciti")) and _RIUNIONE.search(finestra) or not in_rete and _del_programma(che, v, finestra) else che


# ------------------------------------------------------------------ che cosa si sta per premere
_CHE_E = re.compile(r"(?i)^\W*(casella di testo|campo|scheda|pulsante|bottone|tasto|button|link|collegamento|voce di elenco|voce di menu|voce|casella|checkbox|scelta|opzione|testo|scritta|cartella|file|documento|riga|messaggio|titolo)\b")
_COME_SI_CHIAMA = {"casella di testo": "campo di testo", "campo": "campo di testo", "scheda": "scheda", "link": "link", "collegamento": "link", "casella": "casella", "checkbox": "casella", "scelta": "scelta", "opzione": "scelta", "testo": "testo", "scritta": "testo",
                   **dict.fromkeys(("voce di elenco", "cartella", "file", "documento", "riga", "messaggio", "titolo"), "voce di elenco")}
_FRA_VIRGOLETTE = re.compile(r"[«\"“]([^«»\"“”\n]{2,200})[»\"”]")
_SPUNTA_SENZA_NOME = re.compile(r"(?i)^\W*(?:(?:casella|checkbox|check box|quadratino|riquadro|spunta|pallino|radio)\b[^«\"“]{0,40})?$")


def _nella_sua_riga(stato: dict, x, y) -> str:
    """La scritta a destra di una casella: il punto da cliccare e' la casella, e il centro di una scritta lunga e' lontano."""
    try:
        x, y = int(x), int(y)
    except (TypeError, ValueError):
        return ""
    vicine = []
    for m in _SCRITTA.finditer(str(stato.get("ultimo_schermo") or "")[:60_000]):
        cx, cy, detto = int(m[1]), int(m[2]), m[3].strip()
        da_sinistra = cx - len(detto) * 3.5 - x   # dove comincia la scritta, a circa sette punti per lettera; con le lettere grandi comincia piu' in la'
        if abs(cy - y) <= 14 and x < cx and da_sinistra <= 40 + 2 * len(detto) and not _SPUNTA_SENZA_NOME.match(detto):
            vicine.append((cx, detto))
    return min(vicine)[1] if vicine else ""


def _numero(n) -> int:
    try:
        return int(n)
    except (TypeError, ValueError):
        return 0


def _letta(riga: str) -> tuple[str, str]:
    """Una scritta della foto: («pulsante», «Accetto») se chi l'ha letta dice che cos'e', se no ("", la scritta)."""
    m, fra = _CHE_E.match(riga), _FRA_VIRGOLETTE.search(riga)
    return (_COME_SI_CHIAMA.get(m[1].lower(), "pulsante"), fra[1]) if m and fra else ("", riga)


def _nel_punto(stato: dict, a: dict, etichetta: str) -> tuple[str, str, str, None]:
    if _SPUNTA_SENZA_NOME.match(etichetta):
        etichetta = _nella_sua_riga(stato, a.get("x"), a.get("y"))
    m, fra = _CHE_E.match(etichetta), _FRA_VIRGOLETTE.search(etichetta)
    tipo = _COME_SI_CHIAMA.get(m[1].lower(), "pulsante") if m else ""
    nome = fra[1] if fra else (etichetta[m.end():] if m else etichetta).strip(" :.-")
    if not tipo and len(nome.split()) > 6 and not _COMINCIA.match(V._nome(nome)):   # la riga di una chat, non un pulsante
        return "", "", "", None
    return tipo, nome, "", None


_A_META = re.compile(rf"(?:^|\W){V._DICE_SI}(?P<resto>(?:\W+\w+){{0,3}})$")
_UN_ARTICOLO = re.compile(r"\W(?:i|il|le|la|lo|gli|l|the|to|di|del|delle|dei|with|den|die|der|les|los|las|os|as)$")


def _intera(elenco: dict, n: int, in_rete: bool) -> tuple[str, str, str, int]:
    """La riga n, col resto della scritta: una casella senza nome prende le parole che ha accanto, «Accetto i», e la riga dopo e' il link «Termini di servizio»."""
    tipo, vero, adesso = elenco[n]
    v = V._nome(vero)
    if tipo not in _SPUNTE and not (tipo == "testo" and _COMINCIA.match(v)) or V.impegno(v) or not _A_META.search(v):   # anche sulla scritta: cliccarla mette la spunta
        return tipo, vero, adesso, n
    dopo = []
    for k in list(elenco)[list(elenco).index(n) + 1:][:4]:
        che, nome = elenco[k][:2]
        if che not in ("link", "testo") or len(nome) > 80 or "cookie" in V._nome(nome) or not dopo and not in_rete and che != "link" and not _UN_ARTICOLO.search(v):   # in un programma, dopo «Accetto», «Contratto» e' il titolo di un riquadro
            break
        if V._nome(nome) != v:
            dopo.append(nome.strip())
    return tipo, " ".join((vero.strip(), *dopo[:3])), adesso, n


def _per_nome(elenco: dict, a: dict, in_rete: bool) -> list[tuple[str, str, str, int | None]]:
    """Quello che il PC puo' premere con quel numero e quel nome: la riga dell'elenco; se non torna, tutte quelle che gli somigliano, e il nome com'e' scritto."""
    numero, tipo = elenco_visto._di_chi(elenco, a, False)[:2]
    detto = elenco_visto._senza_tipo(a.get("nome")).strip()
    if numero:
        return [_intera(elenco, numero, in_rete), *([(tipo, detto, "", numero)] if tipo == "pulsante" else [])]
    v = V._nome(detto)
    suoi = [_intera(elenco, k, in_rete) for k, r in elenco.items() if len(v) > 2 and (v in (n := V._nome(r[1])) or len(n) > 2 and n in v)]
    return [*suoi, ("voce di menu", _STRADA.sub("", detto), "", None) if _STRADA.match(detto) else ("", detto, "", None)]


def _coi_tasti(stato: dict, chi: tuple, elenco: dict, nome: str, a: dict) -> int:
    """La riga che si preme con Invio o con lo spazio: quella dov'e' il cursore, o il pulsante sotto al campo. 0 = niente, o non si sa."""
    tasti = set(gesti_delicati.tasti_di(a.get("tasti"))) if nome == "pc_premi_tasti" else {"invio"} if a.get("invio") else set()
    invio = gesti_delicati.e_invio("+".join(tasti)) and not tasti & {"maiusc", "shift"}
    if not invio and tasti not in ({"spazio"}, {"space"}):
        return 0
    n = nome == "pc_scrivi_testo" and elenco_visto._di_chi(elenco, a, True)[0] or next((k for k, r in ((stato.get("righe_pc") or {}).get(chi) or {}).items() if "[cursore qui]" in r), 0)
    tipo, vero = elenco[n][:2] if n in elenco else ("", "")
    if tipo not in elenco_visto.SI_SCRIVE and not (invio and tipo in _SPUNTE):   # Invio non mette la spunta: vale per il pulsante della finestra
        return n if tipo else 0
    if not invio or tipo not in ("campo di testo", *_SPUNTE) or parole_pc.di_ricerca(vero) or parole_pc.NON_MESSAGGIO.search(vero):
        return 0
    return V.sotto_al_campo(elenco, n)


def finestra(stato: dict, nome: str, a: dict) -> str:
    """Il titolo della finestra dove si sta per premere, per quello che se ne sa."""
    letta = str((stato.get("finestre_pc") or {}).get(elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)) or "")
    detta = str(a.get("finestra") or "").strip()[:200] if nome == "pc_finestra_usa" else ""
    if detta:
        return letta if detta.lower() in letta.lower() else detta
    return str(stato.get("finestra_vista") or letta)[:200] if nome == "pc_clicca" else letta or str(stato.get("finestra_vista") or "")[:200]


def quale(stato: dict, nome: str, a: dict, dove: str = "", etichetta: str = "") -> tuple[str, str]:
    """(il nome vero di quello che si sta per premere, che impegno e'). ("", "") = non impegna, o non si sa. dove: il titolo della finestra. etichetta: per pc_clicca, la scritta piu' vicina a quel punto."""
    if re.match(r"(?i)\W*(?:destr|right|central|middle)", str(a.get("tasto") or "")) or nome == "pc_finestra_usa" and a.get("testo") is not None:   # apre un menu, o scrive in un campo
        return "", ""
    elenco, chi, voluti = elenco_visto._elenco(stato, nome, a), elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a), []
    in_rete = _in_rete(dove, elenco)
    if nome == "pc_clicca":
        voluti = [_nel_punto(stato, a, etichetta)]
    elif nome in ("pc_clicca_elemento", "pc_finestra_usa"):
        voluti = _per_nome(elenco, a, in_rete)
    elif nome in ("pc_premi_tasti", "pc_scrivi_testo"):
        n = _coi_tasti(stato, chi, elenco, nome, a)
        voluti = [_intera(elenco, n, in_rete)] if n in elenco else []
    for tipo, vero, adesso, n in voluti:
        if (che := _impegno(tipo, vero, adesso, a.get("acceso"), dove, in_rete, lambda n=n, vero=vero: _lette(stato, nome, chi, elenco, dove, n, vero, a))) and not chi_paga.paga(vero, dove, tipo) and not (a.get("doppio") and che != "patto"):   # il doppio clic apre: la cartella «Candidati»
            return vero, che
    return "", ""


# ------------------------------------------------------------------ l'ha ordinato lui
_INSTALLA = re.compile(r"\b(?:(?:re|ri)?install(?!at|az)\w*|aggiorn(?!at|am)\w*|upgrade|update|instal(?:a|ar|eer)\w*)\b")
_AGGIORNA = re.compile(r"aggiorn|up(?:grad|dat)")   # «aggiorna i prezzi su Convertilo»: non installa niente
_DOVE = re.compile(r"\b(?:su|sul|sull|sulla|sui|sugli|sulle|in|nel|nell|nella|nei|nelle|dal|dall|dalla|con|per|on|from|with|for|auf|von|mit|fur|sur|dans|en|del|dell|della|dei|delle)\b")
_IN_UN_POSTO = re.compile(r"\b(?:su|sul|sull|sulla|sui|sugli|sulle|in|nel|nell|nella|nei|nelle|on|auf|sur|dans|en)\b")
_LA_COSA_FINISCE = re.compile(r"[.;:!?\n]|\b(?:poi|dopo|quindi|then|dann|puis|luego)\b")
_LO_INSTALLA = re.compile(r"(?:(?:re|ri)?install|aggiorn)(?:a|ar|i|er)(?:me|ce|te)?l[oaie]")   # «Verdolini Foto: installalo»
_CHIEDE_COME = re.compile(r"\b(?:come|how|wie|comment|como)(?:\s[\w']+){0,3}\s{0,2}$")
_COMUNI = frozenset("installa installami installalo installala installare installazione installer installation install aggiorna aggiornami aggiornare aggiornamento update upgrade setup programma programmi app applicazione software wizard guidata "
                    "procedura configurazione assistente versione contratto licenza license agreement windows microsoft italiano gratis gratuito gratuita free pro plus premium computer portatile desktop scarica scaricami scaricato scaricare download "
                    "file nuovo nuova ultima ultimo questo questa quello quella che per con del dello della dei degli delle sul sulla nel nella dal una uno mio mia suo sua poi ora adesso subito jack favore the and for with your this that please "
                    "driver drivers firmware bios di da in su la il lo le un al ai se ma si no mi ti ci vi ne ed io tu me te to of on my is it or be do go we us as at by an pc ok".split())
_UN_REGALO = re.compile(r"\b(?:toolbar|barra (?:degli strumenti|di ricerca)|offert[ae]|offers?|sponsor\w*|pagina iniziale|home ?page|motore di ricerca|search engine|browser predefinito|default browser|mcafee|avast|avg|avira|norton)\b")   # quello che certe installazioni ci infilano in mezzo


def _la_sua_licenza(stato: dict, titolo: str) -> bool:
    """«Installa Verdolini Foto», e la finestra e' la sua: chi lo chiede sa che c'e' una licenza. Il nome deve tornare: la barra che ci si e' infilata in mezzo e' un'altra cosa."""
    detto, qui = liscio(V.parole_sue(stato)[:6000]), elenco_visto._elenco(stato, "pc_clicca_elemento", {})
    nel_titolo = re.findall(r"[a-z0-9]{2,40}", liscio(chi_paga._TITOLO_DI_BROWSER.sub("", titolo[:300])))
    parole = lambda t: set(re.findall(r"[a-z0-9]{2,40}", t)) - _COMUNI  # noqa: E731
    for m in _INSTALLA.finditer(detto):
        prima, nuovo = detto[max(0, m.start() - 60):m.start()], _AGGIORNA.match(m[0])
        if V._NON_LO_ORDINA.search(prima) or _CHIEDE_COME.search(prima) or nuovo and _in_rete(titolo, qui):
            continue
        cosa = "" if _LO_INSTALLA.fullmatch(m[0]) else _LA_COSA_FINISCE.split(detto[m.end():m.end() + 300])[0]
        if any(p in nel_titolo or len(p) > 4 and p in "".join(nel_titolo) for p in parole((_DOVE if nuovo else _IN_UN_POSTO).split(cosa)[0]) or parole(detto)):
            break
    else:
        return False
    return not any(m[0] not in detto for v in qui.values() if v[0] in ("testo", "pulsante", *_SPUNTE) and len(v[1]) < 200 for m in _UN_REGALO.finditer(liscio(v[1])))


def l_ha_ordinato(stato: dict, che: str, vero: str, dove: str) -> bool | None:
    """Come voci_che_mostrano.l_ha_ordinato, e in piu' la licenza del programma che ha chiesto di installare. Una prova che poi si paga no: quella la deve dire."""
    ordinato = V.l_ha_ordinato(stato, che, vero)
    return True if ordinato is None and che == "patto" and _la_sua_licenza(stato, dove) else ordinato
