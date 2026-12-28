"""«Manca la conferma finale: clicca il pulsante Conferma»: era li' davanti, e l'utente l'aveva chiesto a Jack.

Provando con un'AI vera (26/12/2026): lo spazzacamino da spostare e' sulla pagina di riepilogo, col giorno e i lavori giusti, e la risposta dice all'utente di premere «Conferma». Nel browser di Jack l'utente
non ci mette le mani, e l'appuntamento restava il 14. Lo stesso se dopo «Avanti» si ferma al riepilogo e dice «fatto».
Si guarda quello che ha davanti: il pulsante che ha lasciato all'utente c'e', e non paga e non butta niente. Prima glielo si dice; se riscrive la stessa cosa lo preme l'app, che passa da tutti i controlli di
chi preme e, dove qualcosa parte, dal «si'» dell'utente.

- quale(stato, risposta, chiesto): il pulsante rimasto li'; nota, verita: che cosa si dice a Jack, e all'utente;
- in_sospeso(stato): lo dice la pagina da se' («l'appuntamento cambia solo quando confermi»); fatto_certo(stato): lo stesso, per l'AI che ricontrolla;
- premilo(stato, …): il clic che fa l'app, e sta_per_premerlo(stato, risposta) se lo fa adesso; col_si(stato, mano, bottone): quello che fa partire qualcosa («Prenota», «Richiedi», «Iscriviti»), con la conferma dell'utente;
- riepilogo(stato, mano, bottone): che cosa si fa vedere in quella conferma, dove il modulo non c'e' piu'."""
from __future__ import annotations

import re

from . import azioni_pc, elenco_visto, estranei, ha_risposto, lo_ammette, mai_salvato, parole_pc, pc_pagina

_PREMI = re.compile(r"(?i)\b(?:clicc(?:a|hi|are|aci)|prem(?:i|a|ere|ilo)|schiaccia(?:re)?|tocca(?:re)?|seleziona(?:re)?|(?<!la )conferm(?:a|i|are)|click|press|hit|tap|confirm|select|klicke?n?|drücke?n?|tippe?n?|bestätigen?|cliqu(?:e|ez|er)|"
                    r"appu(?:ie|yez|yer)|confirm(?:e|ez|er|a|ar)|puls(?:a|e|ar)|ha(?:z|ga|cer) clic|presion(?:a|e|ar)|clicar?|carreg(?:a|ue|ar)|pression(?:e|ar))\b[^.!?\n§]{0,60}§")
_MANCA = re.compile(r"(?i)\b(?:manca|resta|rimane|basta|devi|dovrai|puoi|potrai|non resta che|you (?:need|have|can|only need|just need)|nur noch|(?:il )?reste|falta|queda|s[oó] falta)\b[^.!?\n§]{0,60}§")
# «Per mandarne un'altra premi «Invia»», «la prossima volta clicca…»: parla di un altro giorno, non di questo lavoro.
_UN_ALTRA_VOLTA = re.compile(r"(?i)\b(?:in futuro|(?:la )?prossima volta|un['’ ]altr[oa]|altr[ei]|d['’]ora in poi|per (?:annullar|disdir|cambiar|modificar|rifar|cancellar)\w*|next time|another|in future|später|nächstes mal|une? autre|la prochaine fois|otr[oa]|la pr[oó]xima|outr[oa])\b")
_PASSWORD = re.compile(r"(?i)password|passwort|mot de passe|contraseña|senha|\bpin\b|captcha|\botp\b|codice di (?:verifica|sicurezza)")
# Dove si paga, o si apre un account: li' l'ultimo clic non e' dell'app.
_DATI_PER_PAGARE = re.compile(r"(?i)\b(?:numero (?:della |di )?carta(?! d.identit)|carta di (?:credito|debito)|intestatari\w+ (?:della )?carta|cvv|cvc|iban|(?:metodo|modalit[aà]|tipo) di pagamento|card (?:number|holder)|credit card|payment method|kartennummer|zahlungsart|"
                              r"num[ée]ro de (?:la )?carte|moyen de paiement|n[úu]mero de (?:la )?tarjeta|forma de pago|n[úu]mero do cart[ãa]o|forma de pagamento)\b")
_SI_PAGA_ADESSO = re.compile(r"\b(?:addebit\w+|(?:da|si) paga(?:re)? (?:ora|adesso|subito)|pagamento (?:immediato|anticipato)|(?:will be|be) charged|belastet|debite|se cargara|sera (?:cobrad|debitad)\w*|"
                             r"visa|mastercard|maestro|amex|american express|paypal|satispay|klarna|(?:apple|google|amazon) pay|"
                             r"(?:totale|importo|saldo) da (?:pagare|versare)\b(?! (?:in|al|alla|all'|sul|quando|il giorno)\b)|(?:total|amount) (?:due|to pay) (?:now|today))\b")   # senza accenti e minuscole
_ACCOUNT = re.compile(r"(?i)^(?:(?:registrati|registrarsi|crea(?: un| il tuo)? (?:nuovo )?(?:account|profilo)|create (?:an |your )?account|registrieren|konto (?:erstellen|anlegen)|s['’]inscrire|cr[ée]er un compte|crear (?:una )?cuenta|registrarse|criar conta|cadastr\w+)\b|"
                      r"(?:sign up|register)(?: (?:now|here|today|(?:for )?free))*$)")
_VUOLE_ISCRIVERSI = re.compile(r"(?i)\b(?:iscriv|iscrizion|registra(?:mi|ci|lo|la|rmi|rci|ti|zione)\b|account|sign (?:me|us|him|her|them|my \w+) up|enrol|register|anmeld|inscri|apunta)")
_CLICCANO = ("pc_browser_clicca", "pc_clicca_elemento", "pc_clicca")
_CAMBIATA = re.compile(r"adesso sei su «")
_GESTO = re.compile(r"clicca «([^«»\n]{1,120})»")
_HA_SCRITTO_QUI = re.compile(r"ora (?:contiene|e' (?:non )?(?:spuntata|scelta))|ho (?:scelto «|(?:tolto|messo) la spunta)")


def _davanti(stato: dict) -> tuple[tuple, dict]:
    chi = stato.get("elenco_davanti") or ()
    return (chi, (stato.get("elenchi_pc") or {}).get(chi) or {}) if len(chi) == 3 else ((), {})


def _pulsanti(stato: dict, chi: tuple, elenco: dict) -> list[str]:
    """Quelli che portano avanti il lavoro, uno solo per nome: niente che paga, che butta, o che e' spento."""
    from . import modulo_a_posto   # solo qui: si appoggia a tante altre
    spenti = (stato.get("spenti_pc") or {}).get(chi) or ()
    nomi = [v[1] for n, v in elenco.items() if v[0] == "pulsante" and v[1] and n not in spenti and not v[1].rstrip().endswith("(spento)")]
    return [n for n in dict.fromkeys(nomi) if nomi.count(n) == 1 and (ha_risposto.finale(n) or modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(n))) and not ha_risposto._BUTTA.match(pc_pagina.nome_pulito(n))
            and not parole_pc.PAGA.search(n) and not ha_risposto.di_contorno(stato, n) and not (chi[0] == "browser" and _ACCOUNT.match(n) and not _VUOLE_ISCRIVERSI.search(str(estranei.intera(stato) or "")[:6000]))]


def _finali(stato: dict, chi: tuple, elenco: dict) -> list[str]:
    from . import modulo_a_posto
    return [n for n in _pulsanti(stato, chi, elenco) if ha_risposto.finale(n) and not modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(n))]


def lasciato(risposta: str, bottone: str) -> bool:
    """La risposta dice all'utente di premere proprio quello."""
    voluto = pc_pagina.nome_pulito(bottone)
    if len(voluto) < 2:
        return False
    testo = re.sub(rf"(?i)(?<!\w){re.escape(voluto)}(?!\w)", "§", re.sub(r"[*_`]{1,3}", "", risposta[:6000]))
    for frase in re.split(r"(?<=[.!?])\s+|\n", testo):
        if "§" in frase and (_PREMI.search(frase) or _MANCA.search(frase)) and not _UN_ALTRA_VOLTA.search(frase):
            return True
    return False


def _ultimo_passo(stato: dict) -> tuple[str, bool]:
    """(il pulsante che l'ha portato alla pagina davanti, se li' ha gia' scritto o spuntato qualcosa). ("", …) = l'ha aperta lui, o non si sa."""
    lavorato = False
    for nome, a, esito in reversed(_fatti(stato)):
        if nome == "pc_browser_apri":
            break
        if nome == "pc_passi":   # nei fatti ne resta solo l'inizio: qui serve la fine
            esito = next((t for t in map(str, reversed(stato.get("letti_pc") or ())) if t[:90] == esito[:90]), esito)
            for passo in reversed(re.findall(r"(?m)^\d{1,2}\. ✓ ([^\n]{1,600})", esito[:60_000])):
                if _CAMBIATA.search(passo):
                    return (_GESTO.findall(passo) or [""])[-1], lavorato
                lavorato = lavorato or bool(_HA_SCRITTO_QUI.search(passo))
        elif nome in _CLICCANO and _CAMBIATA.search(esito[:4000]):
            return (re.findall(r'"nome": "((?:[^"\\]|\\.){1,120})"', a) or [""])[-1], lavorato
        elif nome in (*_CLICCANO, "pc_browser_scrivi", "pc_scrivi_testo"):
            lavorato = lavorato or nome not in _CLICCANO or bool(_HA_SCRITTO_QUI.search(esito[:1500]))
    return "", lavorato


def _col_suo_lavoro(stato: dict) -> bool:
    """Ci e' arrivato con «Avanti», o qui ha scritto e spuntato: quello che la pagina ha in sospeso e' quello che sta facendo lui."""
    from . import modulo_a_posto
    pulsante, lavorato = _ultimo_passo(stato)
    return lavorato or bool(modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(elenco_visto._senza_tipo(pulsante))))


def _al_riepilogo(stato: dict, chi: tuple, elenco: dict) -> str:
    """Il pulsante finale della pagina dove l'ha portato «Avanti», se li' non c'e' piu' niente da riempire, o se la pagina dice da se' che manca quello: il lavoro finisce li'. "" = non e' cosi'."""
    from . import modulo_a_posto
    if voluto := in_sospeso(stato)[0]:
        return voluto
    finali = _finali(stato, chi, elenco)
    if len(finali) != 1 or any(v[0] in ("campo di testo", "area di testo", "menu a tendina", "scelta", "casella") for v in elenco.values()):
        return ""
    return finali[0] if modulo_a_posto._AVANTI.match(pc_pagina.nome_pulito(elenco_visto._senza_tipo(_ultimo_passo(stato)[0]))) else ""


def _fatti(stato: dict) -> list[tuple[str, str, str]]:
    return [(str(f[0]), str(f[1]), str(f[2])) for f in stato.get("fatti_pc") or () if isinstance(f, (list, tuple)) and len(f) == 3 and not re.match(r"\s*(?:Errore|NON |FERMATO|PAUSA)", str(f[2]))]


def _ci_ha_lavorato(stato: dict) -> bool:
    """In questa richiesta ha scritto, spuntato o e' andato avanti: «Salva il foglio…», in una finestra solo rimessa sullo schermo, non c'entra (visto nelle prove del 24/12)."""
    return any(n in ("pc_scrivi_testo", "pc_browser_scrivi", "pc_passi", "pc_ognuno") or n in _CLICCANO and re.search(r"ora e' (?:non )?spuntata|adesso sei su «|ho scelto «|ho (?:tolto|messo) la spunta", e[:1500]) for n, _a, e in _fatti(stato))


def _gia_premuto(stato: dict, bottone: str) -> bool:
    """L'ha gia' premuto, e non si sa com'e' andata: premerlo di nuovo sarebbe un doppione."""
    voluto = pc_pagina.piano(pc_pagina.nome_pulito(bottone))
    nome = lambda n: pc_pagina.piano(pc_pagina.nome_pulito(elenco_visto._senza_tipo(n)))  # noqa: E731
    return any(voluto in (map(nome, _GESTO.findall(e)) if n == "pc_passi" else map(nome, re.findall(r'"nome": "((?:[^"\\]|\\.){1,120})"', a))) for n, a, e in _fatti(stato) if n in (*_CLICCANO, "pc_passi"))


# ---- «L'appuntamento cambia solo quando confermi.»: lo dice la pagina

# (senza accenti e minuscole) Che cosa deve ancora fare chi legge: l'operazione che ha davanti…
_FARE = r"(?:conferm|invi[aioe]|mand[aio]|salv|prem[aieu]|clicc)"
_COSE = r"(?:prenotazion|richiest|iscrizion|domand|modific|appuntament|spostament|cambi|ordin|segnalazion|adesion|nient|null)"
_SOSPESA = re.compile("|".join((
    rf"\b(?:solo|soltanto|solamente)\s(?:quando|dopo|se|una volta|con|alla|al)\b[^.!?;]{{0,40}}?\b{_FARE}",   # «cambia solo quando confermi», «vale solo dopo la conferma», «valgono solo quando le salvi»
    rf"\b(?:finche|fino a quando|fino a che)\s(?:tu\s)?non\s(?:[^\W\d_]{{1,12}}\s){{0,2}}?{_FARE}",
    r"\bprima di (?:confermar|inviar|salvar|mandar|premer|cliccar)",
    r"\bmodific\w*\s(?:[^\W\d_]{1,12}\s){0,2}?(?:non (?:ancora )?salvat|da salvare)",
    r"\b(?:manca|resta|rimane|serve)\s(?:solo|soltanto|ancora)\s(?:la (?:tua )?conferma|l'invio|un (?:solo |ultimo )?(?:passo|passaggio|clic))\b",
    r"\bper (?:conferm|complet|conclud|termin|finir|render|inviar|prenotar|salvar)\w*\s[^.!?;]{0,50}?\b(?:prem|clicc|tocc|schiacc|conferm)",   # «Per completare la prenotazione premi Conferma»
    r"\bultimo (?:passo|passaggio|step)\b|\bquasi (?:fatto|finito)\b|\bci siamo quasi\b",
    r"\b(?:ri)?(?:controlla|controllate|controlli|verifica|verificate|verifichi|rivedi|rivedete|rileggi|rileggete|leggi|guarda)\b[^.!?;]{0,60}?(?:,| e| ed| poi)\s(?:poi\s)?(?:conferm|invi[aio]|mand[aio]|salv|prem[ai]|clicc)",   # «Controlla e conferma»
    r"\briepilogo\b[^.!?;]{0,40}?\bconferm|\bconfermi\b[^.!?;]{0,80}?\?|\b(?:vuoi )?confermare\b[^.!?;]{0,60}?\?",
    r"\b(?:review|check|verify)\b[^.!?;]{0,60}?(?:,| and| then| &)\s(?:then\s)?(?:confirm|submit|send|save|complete)\b",
    r"\b(?:only|nothing|not|won't)\b[^.!?;]{0,50}?\b(?:when|once|after|until|unless)\s(?:you(?:'ve| have)?\s)(?:confirm|submit|press|click|save|hit)",
    r"\bunsaved changes\b|\bto (?:complete|confirm|finish|finali[sz]e|submit)\b[^.!?;]{0,50}?\b(?:click|press|tap|hit|confirm)\b|\b(?:one|a) (?:last|final|more) step\b|\balmost (?:done|there)\b",
    r"\b(?:uber)?pruf\w*\b[^.!?;]{0,50}?\bund\s(?:bestatig|absend|abschick|speicher|send)|\berst\b[^.!?;]{0,40}?\b(?:wenn|nach|mit)\b[^.!?;]{0,30}?bestatig|\bnicht gespeicherte anderungen\b",
    r"\bverifi\w*\b[^.!?;]{0,50}?\bet\s(?:confirm|valid|envoy|enregistr)|\bmodifications non enregistr|\b(?:qu'apres|seulement (?:apres|lorsque|quand))\b[^.!?;]{0,30}?\b(?:confirm|valid)",
    r"\brevis\w*\b[^.!?;]{0,50}?\by\s(?:confirm|envi|guard)|\bcambios sin guardar\b|\bsolo (?:cuando|despues de)\b[^.!?;]{0,30}?\b(?:confirm|guard|env)",
    r"\b(?:revej|revis|verifi|confir)\w*\b[^.!?;]{0,50}?\be\s(?:confirm|envi|guard|salv)|\balteracoes (?:nao (?:guardad|salv)|por guardar)|\bso (?:quando|depois de|apos)\b[^.!?;]{0,30}?\b(?:confirm|guard|salv)")))
# …e «non e' ancora confermata», che puo' anche essere un'altra cosa rimasta li' («Non hai ancora confermato la riunione del 12»): vale se a quella pagina ci e' arrivato lavorando.
_AL_PARTICIPIO = r"(?:confermat|inviat|mandat|spedit|prenotat|registrat|salvat|complet|conclus)"
_NON_ANCORA = re.compile("|".join((
    rf"\bnon\s(?:[^\W\d_]{{1,12}}[\s']){{0,3}}?ancora\s(?:[^\W\d_]{{1,12}}\s){{0,2}}?{_AL_PARTICIPIO}\w*+(?!\s(?:nessun|nient|null|alcun))",   # «non e' ancora stata inviata»
    rf"\bancora\snon\s(?:[^\W\d_]{{1,12}}\s){{0,2}}?{_AL_PARTICIPIO}",
    rf"\b{_COSE}\w*\s(?:[^\W\d_]{{1,12}}\s){{0,3}}?(?:non\s(?:e|sono|sara)\s(?:ancora\s)?|ancora non\s(?:e|sono)\s)(?:definitiv|effettiv|valid|attiv|finit)",
    r"(?:\bnot|n't)\s(?:yet\s)?(?:been\s)?(?:confirmed|submitted|booked|saved|sent|completed?|final|registered)\s(?:yet|until)\b|\bnot\syet\s(?:been\s)?(?:confirmed|submitted|booked|saved|sent|completed?|final|registered)\b",
    r"\bnoch nicht\s(?:[^\W\d_]{1,12}\s)?(?:bestatigt|gebucht|gesendet|abgeschickt|gespeichert|abgeschlossen|verbindlich|gultig)|\bpas encore\s(?:ete\s)?(?:confirm|reserv|envoy|enregistr|valid|termin)",
    r"\b(?:todavia|aun)\sno\s(?:[^\W\d_]{1,8}\s){0,2}?(?:confirm|reserv|envi|guard|complet)|\bainda nao\s(?:[^\W\d_]{1,8}\s){0,2}?(?:confirm|reserv|envi|guard|salv|conclu)")))
_PER_ESTESO = re.compile(r"\b(?:solo|soltanto|solamente|finche|ancora|non|only|not|nothing|until|unsaved|erst|nicht|pas|todavia|aun|ainda)\b")   # «cambia solo quando confermi», piu' chiaro del titolo «Controlla e conferma»
# …e quando a confermare e' un altro, o si fa altrove: «ti abbiamo mandato una mail: apri il link», «in attesa di conferma da parte del medico», «dopo la conferma del pagamento».
_TOCCA_AD_ALTRI = re.compile(r"\b(?:e-?mail|sms|posta|inbox|spam|link|telefon\w*|whatsapp|codice|account|profilo|identita)\b|\b(?:pagament|bonific|versament|caparr|accont|payment)|\bda parte (?:nostra|del|di)|\bdi aver|\bci stiamo lavorando|"
                             r"\b(?:medic|dottor|struttur|gestor|uffici|segreteri|operator|negozi|ristorator|staff|titolar|proprietar|venditor)\w*|"
                             r"\b(?:ti|vi)\s(?:conferm|ricontatt|contatt|chiam|scriv|avvis)\w*(?!\?)|\bl[ae]\s(?:confermer|ricontatt|contatt|chiam|scriver|avvis)|\bin attesa d|\bwe(?:'ll| will)\b|\bpending\b|\bapprov")
_DA_CORREGGERE = re.compile(r"\bcorregg|\b(?:in|di) rosso\b|\berrori?\b|\bplease (?:correct|fix)|\bkorrigier|\bcorrig")   # la pagina l'ha appena rifiutato: prima si sistema
_LO_STATO = re.compile(r"\W*(?:lo )?(?:stato|status|etat|estado)\b")
_SPOSTATO = re.compile(r"\bstat[oa] (?:spostat|cambiat|aggiornat|rinviat|anticipat)[oa]\b|^\W*(?:l'|il |la )?(?:appuntament|prenotazion|visit|cors|ordin|richiest)\w* (?:spostat|cambiat|rinviat|anticipat)[oa]\b|\bhas been (?:moved|rescheduled|changed|updated)\b")   # le conferme che ha_risposto.accettato non conosce
_DISDICE = re.compile(r"\b(?:annull|disd|cancell|elimin|revoc|rinunc|cancel|delet|storn|supprim|anul|loschen)")
_SI_DISDICE_QUI = re.compile(r"\?|\b(?:stai per|sicur|conferm|definitiv|vuoi|confirm|sure|about to)")
_PIU_AVANTI = re.compile(r"\b(?:verra|verranno|sara|saranno|sarai|quando|dopo|appena|una volta|will|once|after|when|until|wird|werden|sera|seront|cuando|despues|depois)\b")
_ANCORA_QUI = re.compile(r"(?i)\b(?:conferm|aggiung|prenot|appuntament|invi|mand[ai]|salv|spunt|compil|modul|pagina|sito|book|submit|confirm|add\b)")
_IL_SUO_TITOLO = re.compile(r"(?:Browser di Jack, mano|Mano) (\d{1,3}): «[^»\n]{0,300}» \((https?://[^\s)]{1,600})\)")


def _testi(stato: dict, chi: tuple):
    """Quello che si e' letto della pagina davanti, dal piu' recente: dopo il suo titolo e il suo indirizzo."""
    url = str((stato.get("dove_pc") or {}).get(chi) or "") if chi and chi[0] == "browser" else ""
    for t in reversed((stato.get("letti_pc") or [])[-12:]) if url else ():
        t = str(t)[-60_000:]
        qui = [m for m in _IL_SUO_TITOLO.finditer(t)][-1:]
        if qui and qui[0][1] == str(chi[2] or 1) and qui[0][2] == url:
            yield qui[0][0].startswith("Mano"), t[qui[0].end():]


def _scritte(stato: dict, chi: tuple) -> list[str]:
    """Le righe della pagina davanti, senza i pulsanti e i campi. [] = non si sa."""
    from . import ora_giusta   # solo qui: si appoggia a tante altre
    for letta, t in _testi(stato, chi):
        if righe := [" ".join(m[1].split()) for m in ora_giusta._RIGA_DI_PAGINA.finditer(t)] or [" ".join(r.split()) for r in t.split("\n")[1:] if r.strip()] * letta:
            return righe[:200]
    return []


_LO_VUOLE = re.compile(r"\b(?:scriv[aei]|inseri(?:sc|re)|indic(?:a|are|hi)\b|compil|complet|scegli|manca|serv(?:e|ono)\b|obbligator|necessari|requir|missing|enter\b|fill\b|provide|bitte|fehl|pflicht|obligat|manque|saisi|rempli|falta|introduz|introduc|preench)")
_OBBLIGA = re.compile(r"\b(?:obbligator|required|mandatory|pflicht|obligat|devi (?:scrivere|inserire|indicare|scegliere)|manca(?:no)?\b)")


def _da_riempire(stato: dict, chi: tuple) -> str:
    """Una cosa obbligatoria che nella pagina manca ancora («Ho letto il regolamento»): il computer lo scrive accanto solo finche' e' vuota. Oppure lo dice la pagina: «Scrivi il nome, l'indirizzo e il telefono.»,
    e «Telefono» e' ancora vuoto. Li' ripremere portava un altro no (via4, 26/12/2026). "" = nessuna."""
    testi = list(_testi(stato, chi))
    for _letta, t in testi:
        if voci := list(elenco_visto._RIGA.finditer(t)):
            if scritto := next((elenco_visto._nome(m[3]) for m in voci if re.search(r"\([^()«»]{0,60}\b(?:obbligatorio|da correggere: manca)\b[^()«»]{0,40}\)", m[3])), ""):
                return scritto
            break
    vuoti = [v[1] for v in ((stato.get("elenchi_pc") or {}).get(chi) or {}).values() if v[0] in ("campo di testo", "area di testo", "menu a tendina") and v[1] and not v[2] and not _FACOLTATIVO.search(v[1]) and not ha_risposto._e_un_filtro(v[1])][:60]
    if not vuoti:
        return ""
    avvisi = re.findall(r"«([^«»]{3,400})»", next((m[-1] for _l, t in testi if (m := ha_risposto._AVVISA.findall(t))), ""))
    detto = " \n ".join(p for r, vuole in [*((a, _LO_VUOLE) for a in avvisi[:20]), *((r, _OBBLIGA) for r in _scritte(stato, chi))] if vuole.search(p := pc_pagina.piano(r[:400])) and not _FACOLTATIVO.search(p))
    return next((n for n in vuoti if (pp := re.findall(r"\w{3,}", pc_pagina.piano(n[:120]))) and all(re.search(rf"\b{re.escape(p[:max(3, len(p) - 1)])}", detto) for p in pp)), "") if detto else ""


def _non_ancora(righe: list[str], chiesto: str, suo: bool = True) -> str:
    """La riga dove la pagina dice che non e' ancora fatto. "" = non lo dice, un'altra riga dice che lo e' gia', c'e' da correggere, o qui si sta per disdire e l'utente non l'ha chiesto. suo: vedi _col_suo_lavoro."""
    trovate, disdire = [], bool(_DISDICE.search(pc_pagina.piano(chiesto[:6000])))
    for r in righe:
        p = pc_pagina.piano(r[:400]).replace("’", "'")
        if "|" in r or len(r) > 260 or _LO_STATO.match(p):   # «Prenotazione 318 | non ancora confermata»: com'e' messa una riga, non che cosa manca qui
            continue
        if _DA_CORREGGERE.search(p):
            return ""
        if not disdire and _DISDICE.search(p) and _SI_DISDICE_QUI.search(p):
            return ""
        if _SOSPESA.search(p) or _NON_ANCORA.search(p):
            if not _TOCCA_AD_ALTRI.search(p) and (suo or _SOSPESA.search(p)):
                trovate.append(r)
        elif _SPOSTATO.search(p) or ha_risposto.accettato(re.sub(r"(?i)\b(?:inserit|aggiunt|modificat|ricevut|added)\w*", " ", r[:400])) and not _PIU_AVANTI.search(p):   # «Modifica salvata. Ecco il tuo ordine adesso.»
            return ""
    return next((r for r in trovate if _PER_ESTESO.search(pc_pagina.piano(r[:400]))), (trovate or [""])[0])


def _fermo(stato: dict) -> bool:
    return bool(stato.get("rifiutato") or stato.get("senza_conferma") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano")


def in_sospeso(stato: dict) -> tuple[str, str]:
    """(pulsante, parole della pagina): quella davanti dice da se' che non e' ancora confermato, e il suo unico pulsante finale non l'ha premuto nessuno. ("", "") = non e' cosi', o non si sa.
    Vale anche se li' c'e' un campo «Note» o una casella. Solo nel browser: in un programma «non ancora confermato» puo' essere lo stato di una riga."""
    from . import tappe   # solo qui: si appoggia a tante altre
    (chi, elenco), chiesto = _davanti(stato), estranei.intera(stato)
    if not elenco or chi[0] != "browser" or _fermo(stato) or not isinstance(chiesto, str) or not chiesto.strip():
        return "", ""
    if tappe.attive(stato) and any(_ANCORA_QUI.search(str(t.get("fai") or "")) for t in stato["tappe"]["tutte"][stato["tappe"]["ora"] + 1:]):   # «spostalo», e poi «aggiungi la stufa e conferma»: si conferma dopo
        return "", ""
    finali = _finali(stato, chi, elenco)
    if len(finali) != 1 or not _ci_ha_lavorato(stato) or not (parole := _non_ancora(_scritte(stato, chi), chiesto, _col_suo_lavoro(stato))):
        return "", ""
    return ("", "") if lo_ammette.non_adesso(chiesto, finali[0]) or mai_salvato._fermato(stato, finali[0]) or _gia_premuto(stato, finali[0]) else (finali[0], parole)


def fatto_certo(stato: dict) -> str:
    """Per l'AI che ricontrolla (26/12/2026: con «L'appuntamento cambia solo quando confermi» davanti ha detto che andava bene, e sul sito e' rimasto il 14). "" = la pagina non lo dice."""
    bottone, parole = in_sospeso(stato)
    if not bottone:
        return ""
    prima = f" Prima vuole «{manca[:80]}», che e' obbligatorio: se l'utente non l'ha detto va chiesto a lui." if (manca := _da_riempire(stato, _davanti(stato)[0])) else ""
    return f"nella pagina davanti c'e' scritto «{parole[:160]}», e «{bottone[:60]}» non e' stato premuto: non e' ancora confermato, quindi non e' finito.{prima}"


_E_DA_PAGARE = ("«{corto}» e' qui davanti a te e non l'ha premuto nessuno: il lavoro non e' fatto. Premerlo fa pagare: tu non lo premi, lo preme l'utente. "
                "Rispondi dicendo che cosa hai preparato, quanto costa se la pagina lo dice, e che per finire deve premere lui «{corto}».")


_CHIEDE_IL_PERMESSO = re.compile(r"(?i)\b(?:vuoi\s{1,3}che|procedo|posso\s{1,3}(?:proced|inser|mett|mand|invi)\w*|va\s{1,3}bene\s{1,3}(?:se|così|cosi)|confermi|shall\s{1,3}i|do\s{1,3}you\s{1,3}want\s{1,3}me|soll\s{1,3}ich|quieres\s{1,3}que|veux-tu\s{1,3}que)\b[^?\n]{0,200}\?\W*\Z")


def dato_gia_detto(risposta, chiesto) -> bool:
    """«Hai fornito il tuo numero, 333 5550134: vuoi che lo inserisca e mandi il modulo?»: l'ha gia' chiesto lui, e il dato l'ha gia' dato. Non e' una domanda, e' un passo saltato (AI vera, 27/12/2026)."""
    if not isinstance(risposta, str) or not isinstance(chiesto, str) or not _CHIEDE_IL_PERMESSO.search(risposta.strip()[-500:]):
        return False
    sue = re.sub(r"[ .\-/]", "", chiesto[:6000])
    return any(len(n) >= 6 and n in sue for n in (re.sub(r"\D", "", x) for x in re.findall(r"\d[\d .\-/]{4,20}\d", risposta[-1500:])))


def _domanda(risposta, chiesto) -> bool:
    return bool(azioni_pc.domanda_vera(risposta)) and not dato_gia_detto(risposta, chiesto)


def quale(stato: dict, risposta, chiesto) -> str:
    """Il pulsante che sta lasciando all'utente, o che si e' dimenticato in fondo. "" = va bene cosi'."""
    if not stato.get("sul_pc") or _fermo(stato):
        return ""
    if not isinstance(risposta, str) or not isinstance(chiesto, str) or not mai_salvato._da_salvare(chiesto) or _domanda(risposta, chiesto):
        return ""
    chi, elenco = _davanti(stato)
    if not elenco or not _ci_ha_lavorato(stato) or any(v[0] in ("campo di testo", "area di testo") and _PASSWORD.search(v[1]) for v in elenco.values()):
        return ""
    pulsanti = _pulsanti(stato, chi, elenco)
    voluto = next((n for n in sorted(pulsanti, key=len, reverse=True) if lasciato(risposta, n)), "")
    if not voluto and (voluto := _al_riepilogo(stato, chi, elenco)) and lo_ammette.ammette(risposta, voluto):
        return ""
    return "" if not voluto or lo_ammette.non_adesso(chiesto, voluto) or mai_salvato._fermato(stato, voluto) or _gia_premuto(stato, voluto) else voluto


def nota(stato: dict, risposta, chiesto) -> str:
    """Prima di rispondere, detto a Jack. "" = va bene."""
    if isinstance(risposta, str) and stato.get("sul_pc") and (suo := _lasciato_a_lui(stato)):   # l'ha provato a premere, e li' si paga: non l'ha premuto nessuno, e «Fatto» non si dice
        return "" if lasciato(risposta, suo) or azioni_pc.domanda_vera(risposta) else _E_DA_PAGARE.format(corto=suo[:60])
    if not (voluto := quale(stato, risposta, chiesto)):
        return ""
    stato["ultimo_clic"] = voluto
    (dove, _pc, mano), corto = _davanti(stato)[0], voluto[:60]
    if dove == "browser" and _addebita(stato, *_davanti(stato), voluto):   # «Conferma» sotto «Totale da pagare… addebitato sulla carta»: non gli si dice «premilo adesso» (27/12/2026)
        return "" if lasciato(risposta, voluto) else _E_DA_PAGARE.format(corto=corto)
    come = f"pc_browser_clicca con mano = {mano or 1} e nome = «{corto}»" if dove == "browser" else f"pc_clicca_elemento con nome = «{corto}»"
    detto = f" La pagina lo dice: «{parole[:120]}»." if (parole := in_sospeso(stato)[1]) else ""
    if manca := _da_riempire(stato, _davanti(stato)[0]):   # accettare un regolamento non lo decide Jack
        return (f"«{corto}» e' qui davanti a te e non l'ha premuto nessuno: il lavoro non e' fatto.{detto} Prima la pagina vuole «{manca[:80]}», che e' obbligatorio: se l'utente l'ha gia' detto mettilo e poi premi «{corto}» "
                f"({come}); se no chiediglielo, e non dire che e' fatto.")
    return (f"«{corto}» e' qui davanti a te e non l'ha premuto nessuno: finche' non lo premi il lavoro non e' fatto, e l'utente non lo puo' premere, perche' l'ha chiesto a te.{detto} Premilo adesso ({come}) e rispondi "
            f"con quello che compare. Se manca un dato che sa solo l'utente, chiedigli quello.")


# «Non posso inventare il numero di telefono», «mi serve il tuo indirizzo»: manca un dato, e lo sta dicendo lui. «Manca solo da premere «Prenota»» no.
_UN_DATO = (r"\b(?:telefon|cellular|numer|indirizz|e-?mail\b|mail\b|cognom|nom[ei]\b|dat[oaei]\b|nascita|codic|document|cap\b|citt[aà]|phone|number|address|surname|name\b|birth|code\b|anschrift|nummer|num[ée]ro|nom\b|n[úu]mero|tel[ée]fono|"
            r"direcci[óo]n|endere[çc]o|nombre|apellido|informazion|information)")
_NON_IL_CLIC = r"(?:(?!\b(?:prem|clicc|conferm|prenot|salv|invi|press|click|confirm|book|submit))[^.!?\n§«»])"
_CHIEDE_UN_DATO = re.compile(r"(?i)\b(?:(?:mi|ci)\s{1,3}(?:serv|occorr|manc)\w{1,6}|ho\s{1,3}bisogno|(?:posso|so|voglio|devo)\s{1,3}inventar\w{0,4}|dammi|scrivimi|mandami|fammi\s{1,3}sapere|qual\s{1,3}(?:è|e['’])|quali\s{1,3}sono|what(?:['’]s|\s{1,3}(?:is|are))|dimmi(?!\s{1,3}(?:se|quando|pure)\b)|"
                             r"i(?:['’]m|\s{1,3}am)?\s{1,3}(?:still\s{1,3}|also\s{1,3}|just\s{1,3}|only\s{1,3})?(?:need|missing)|(?:give|tell|send)\s{1,3}me|provide|ich\s{1,3}(?:brauche|benötige)|il\s{1,3}me\s{1,3}(?:faut|manque)|besoin|necesito|me\s{1,3}faltan?|preciso)\b"
                             + _NON_IL_CLIC + r"{0,60}?" + _UN_DATO + r"|\b(?:serv(?:e|ono)|manca(?:no)?|missing|fehl(?:t|en)|manque(?:nt)?|falta[mn]?)\b" + _NON_IL_CLIC.replace(".!?", ".!?:;") + r"{0,40}?" + _UN_DATO)


def chiede_un_dato(risposta) -> bool:
    """La risposta dice che manca un dato dell'utente, o glielo chiede: far confermare un modulo a cui manca qualcosa non serve a nessuno."""
    return isinstance(risposta, str) and (azioni_pc.domanda_vera(risposta) or bool(_CHIEDE_UN_DATO.search(risposta[:6000])))


_FILTRA = re.compile(r"(?i)\b(?:price|range|filt(?:er|r)\w{0,6}|search|results|sort|ricerca|risultati)\b")   # «Submit price range» in un negozio (idealo, 26/12/2026)
_PRENDE_LUI = re.compile(r"(?i)^(?:ordin|order|bestell|encomend|command|pedir)|\b(?:ordine|order|bestellung|commande|pedido|encomenda)\b")   # «Ordina» compra: quello lo preme lui
_FACOLTATIVO = re.compile(r"(?i)facoltativ|opzional|optional|opcional|facultati|se vuoi|if any|wunsch")
# Le stesse parole di mai_salvato._PARTE, e «Prendi appuntamento», «Conferma la prenotazione», «Conferma e invia», «Sign up for the race». Solo pulsanti che ha_risposto.finale conosce.
_PARTE_ANCHE = re.compile(r"(?i)^(?:r[ée]serv|solicit|prend(?:i|ere|iamo) |(?:sign up|register) (?:for|to)\b|conferm\w{0,5} (?:e (?:invi|prenot|mand)|(?:la |l['’]\s?|il |le )?(?:tua |mia )?(?:prenotaz|iscriz|richiest|invio|domand|partecipaz|adesion|candidat|presenz))|"
                          r"confirm (?:and (?:send|book|submit)|(?:the |your |my )?(?:book|reserv|request|registr)))")


def fa_partire(bottone: str) -> bool:
    """Premendolo parte qualcosa verso altri: una prenotazione, una richiesta, un'iscrizione."""
    n = pc_pagina.nome_pulito(bottone)
    return not _FILTRA.search(n) and bool(mai_salvato._PARTE.match(n) or _PARTE_ANCHE.match(n) or _ACCOUNT.match(n))


def _addebita(stato: dict, chi: tuple, elenco: dict, bottone: str) -> bool:
    """Premere quel pulsante fa pagare: porta un importo, e' «Ordina», la pagina chiede la carta o una password, o dice che addebita. Quello lo preme l'utente, sempre: ne' l'app da sola ne' con un «si'»."""
    from . import chi_paga, permessi_pc   # solo qui: servono solo a questo
    dove = f"{(stato.get('titoli_pc') or [''])[-1]} {(stato.get('dove_pc') or {}).get(chi) or ''}"
    return bool(_PRENDE_LUI.match(bottone) or chi_paga._IMPORTO.search(bottone) or permessi_pc.non_paga(bottone, dove, chi_paga.IL_BROWSER_DI_JACK)
                or any(_DATI_PER_PAGARE.search(v[1]) or _PASSWORD.search(v[1]) for v in elenco.values() if v[0] != "link")
                or any(_SI_PAGA_ADESSO.search(pc_pagina.piano(r[:300])) for r in _scritte(stato, chi)))


# Qui il clic non parte nemmeno se lo fa l'AI: solo i segni certi. «Accettiamo Visa» in fondo a una pagina, o «Totale da pagare» di un ordine che si paga alla consegna, non dicono che si paga adesso
_ADDEBITA_ORA = re.compile(r"\b(?:addebit\w{1,8}|(?:da|si) paga(?:re)? (?:ora|adesso|subito)|pagamento (?:immediato|anticipato)|(?:will be|be) charged|belastet|debite|se cargara|sera (?:cobrad|debitad)\w{0,3}|(?:total|amount) (?:due|to pay) (?:now|today))\b")
_CHIUDE_IL_CONTO = re.compile(r"(?i)^\W{0,3}(?:conferm|procedi|complet|conclud|invia|prenot|iscriv|acquist|ordin|compr|pag[ah]|ok\b|s[iì]\b|confirm|complete|place|submit|book|buy|pay|order|check ?out|bestell|kauf|bezahl|finaliz)")


def paga_davvero(stato: dict, mano, bottone) -> str:
    """Perche' quel clic nel browser di Jack non si fa. "" = si puo'. Il nome «Conferma» non dice che paga, ma sopra c'e' scritto «L'importo verra' addebitato sulla carta Visa che termina con…»:
    l'AI lo premeva, e il pagamento partiva (27/12/2026). Vale anche per un pulsante che porta l'importo («Conferma 45 €»). «Torna indietro», «Togli», un link del menu: quelli si premono."""
    from . import chi_paga   # solo qui
    chi, elenco = _davanti(stato)
    nome = " ".join(str(bottone or "").split())[:200]
    if chi[:1] != ("browser",) or str(chi[2] or 1) != str(mano or 1) or not _CHIUDE_IL_CONTO.match(nome):
        return ""
    if chi_paga._IMPORTO.search(nome):
        return "porta l'importo da pagare"
    riga = next((r for r in _scritte(stato, chi) if _ADDEBITA_ORA.search(pc_pagina.piano(r[:300]))), "")
    return f"la pagina dice «{' '.join(riga.split())[:140]}»" if riga else ""


def _lasciato_a_lui(stato: dict) -> str:
    """Il pulsante che l'app non ha fatto premere perche' li' si paga, se e' ancora davanti: a chi risponde «Fatto» va detto che non e' stato premuto."""
    voluto, (chi, elenco) = str(stato.get("paga_lui") or ""), _davanti(stato)
    return voluto if voluto and chi[:1] == ("browser",) and any(v[0] != "link" and pc_pagina.corto(voluto) == pc_pagina.corto(v[1]) for v in elenco.values()) else ""   # anche «Completa», che fra i pulsanti finali non c'e'


def col_si(stato: dict, mano, bottone: str, risposta="") -> tuple[str, dict] | None:
    """«Prenota», «Richiedi», «Iscriviti»: non si preme di nascosto e non si lascia li'. Lo stesso clic, con a chi va: cosi' si apre la conferma di sempre, con tutto il modulo, e il «si'» lo da' l'utente.
    None = non si sa di che sito e', paga, il modulo e' ancora da finire, o la risposta chiede un dato all'utente: resta tutto com'era."""
    from . import modulo_a_posto   # solo qui: serve solo a questo
    chi, elenco = _davanti(stato)
    sito = str((stato.get("browser_dove") or {}).get(str(mano or 1)) or "")
    if not sito or chi[:1] != ("browser",) or str(chi[2] or 1) != str(mano or 1) or chiede_un_dato(risposta) or _da_riempire(stato, chi):
        return None
    if _addebita(stato, chi, elenco, bottone):
        return None
    campi = [v for v in elenco.values() if v[0] in ("campo di testo", "area di testo") and not ha_risposto._e_un_filtro(v[1])]
    if any(v[0] == "menu a tendina" and modulo_a_posto._SEGNAPOSTO.fullmatch(v[2] or "") and not _FACOLTATIVO.search(v[1]) for v in elenco.values()):   # «Dove salite: Scegli»: un modulo a meta' non si fa confermare
        return None
    if (not ha_risposto.da_mandare(stato, elenco, mano) or campi and not any(v[2] for v in campi)) and not riepilogo(stato, mano, bottone):
        return None
    return "pc_browser_clicca", {"mano": int(mano) if str(mano).isdigit() else 1, "nome": bottone, "manda_a": sito, "spiegazione": f"Premo «{bottone[:60]}»"}


def riepilogo(stato: dict, mano, bottone: str) -> dict:
    """{riga: valore} della pagina dove resta solo da confermare, da far vedere nella conferma: «Vengo: sabato 23 gennaio», «Pulisco: camino, stufa a pellet». Li' i campi non ci sono piu', e si vedeva solo
    l'ultima cosa scritta due pagine prima. {} = qui c'e' un modulo, o non si sa."""
    chi, elenco = _davanti(stato)
    if chi[:1] != ("browser",) or str(chi[2] or 1) != str(mano or 1) or pc_pagina.corto(_al_riepilogo(stato, chi, elenco)) != pc_pagina.corto(bottone):
        return {}
    link, fuori, dopo = [v[1] for v in elenco.values() if v[0] == "link" and len(v[1]) > 2], {}, {}
    for r in _scritte(stato, chi):
        if sum(n in r for n in link) > 1:   # il menu del sito, tutto attaccato
            continue
        m = re.match(r"([^:|]{2,60})(?::| \|)\s{1,3}(\S.*)", r)
        (dopo if _SOSPESA.search(pc_pagina.piano(r[:400])) else fuori).setdefault(m[1].strip() if m else r[:160], m[2][:200] if m else "")
    return dict(list((fuori if len(fuori) > 1 else {**fuori, **dopo}).items())[:14])


_VA_AVANTI = re.compile(r"(?i)(?:avanti|next|weiter|siguiente|suivant|seguinte)\W{0,3}")


def premilo(stato: dict, risposta, chiesto, gia_detto: bool) -> tuple[str, dict] | None:
    """Gliel'hanno detto e ha risposto lo stesso senza premerlo: lo preme l'app. Quello che prenota o manda solo dove poi il «si'» lo da' l'utente."""
    if not (voluto := quale(stato, risposta, chiesto) or _ancora_li(stato, chiesto)) or not gia_detto and not _VA_AVANTI.fullmatch(voluto.strip()):
        return None   # «Avanti» non manda via niente: lo preme subito, senza chiederlo prima a lei (27/12/2026)
    (dove, _pc, mano), elenco = _davanti(stato)
    if dove != "browser":   # i pulsanti di un programma non sono quelli di un sito: li' «Conferma prenotazione» la registra e basta
        return None if mai_salvato._PARTE.match(voluto) and not parole_pc.MANDA.search(voluto) else ("pc_clicca_elemento", {"nome": voluto, "spiegazione": "Premo l'ultimo pulsante"})
    if _da_riempire(stato, _davanti(stato)[0]) or _addebita(stato, _davanti(stato)[0], elenco, voluto):   # il «Conferma» di un riepilogo che addebita la carta lo premeva l'app, senza chiedere (27/12/2026)
        return None
    pieno = any(v[0] in ("campo di testo", "area di testo") and v[2] and not ha_risposto._e_un_filtro(v[1]) for v in elenco.values()) and not ha_risposto._SALVA.match(voluto) and in_sospeso(stato)[0] == voluto and not lasciato(risposta, voluto)
    if (fa_partire(voluto) or pieno) and not parole_pc.MANDA.search(voluto):   # quelli di MANDA la conferma la chiedono gia' da soli. pieno: «Conferma» sotto un modulo riempito, e non in fondo a un riepilogo
        return col_si(stato, mano, voluto, risposta)
    return "pc_browser_clicca", {"mano": int(mano) if str(mano).isdigit() else 1, "nome": voluto, "spiegazione": "Premo l'ultimo pulsante"}


def _ancora_li(stato: dict, chiesto) -> str:
    """Quello di cui si e' gia' parlato, se e' ancora davanti e la risposta adesso non lo nomina piu'."""
    voluto, (chi, elenco) = stato.get("ultimo_clic") or "", _davanti(stato)
    return voluto if voluto and not _fermo(stato) and voluto in _pulsanti(stato, chi, elenco) and not mai_salvato._fermato(stato, voluto) and not _gia_premuto(stato, voluto) and not lo_ammette.non_adesso(str(chiesto or ""), voluto) else ""


def sta_per_premerlo(stato: dict, risposta) -> bool:
    """A questa risposta l'app lo preme al posto suo: chi ricontrolla guarda dopo, quando si sa com'e' andata."""
    from . import al_posto_suo   # solo qui: si appoggia a tante altre
    if "ultimo clic" not in (stato.get("rimandato") or ()) or not al_posto_suo._si_puo(stato) or stato.get("salvati_dall_app", 0) >= 4:
        return False
    c = premilo(stato, risposta, estranei.intera(stato), True)
    return bool(c) and c[0] in str(stato.get("nomi_attivi") or "") and c not in (stato.get("fatte_dall_app") or ())


def verita(stato: dict, risposta, chiesto) -> str:
    """Gliel'hanno detto, e la risposta non dice che manca."""
    voluto = quale(stato, risposta, chiesto) or isinstance(risposta, str) and _lasciato_a_lui(stato)
    return f"Attenzione: «{voluto[:60]}» non l'ho premuto, quindi quello che ho cambiato non è ancora salvato." if voluto and not lasciato(risposta, voluto) else ""
