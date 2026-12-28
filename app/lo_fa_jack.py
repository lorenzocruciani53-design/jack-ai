"""Quello che puo' fare Jack lo fa Jack, fino al risultato (28/12/2026).

Lorenzo, dopo la prova sul suo PC: «Le cose che può fare lui le fa lui. Punto. E basta», e vale per tutto, non solo per i film. Provando con un'AI vera: «per vedere domani devi solo premere
«Domani»», «ecco cosa fare: vai su wikipedia.org e clicca sulla lingua», «ti consiglio di cercare su trenitalia.com», «puoi provare tu ad aprire il sito», «vuoi che provi ad aprirne uno?».
- manca():     la risposta lascia all'utente un gesto che Jack sa fare, o si offre di fare quello che gli e' gia' stato chiesto: torna indietro, e lo fa. Se il pulsante che ha nominato e' nella
               pagina lo preme l'app, e se ha nominato un sito lo apre (al_posto_suo.chiamata);
- sul_web():   «guidami a trovare un treno», «aiutami a prenotare il passaporto»: con un PC acceso si fa nel browser di Jack;
- muro():      un sito che non lascia entrare Jack: la stessa cosa si cerca altrove, invece di dire all'utente di aprirlo lui.
Restano dell'utente le password, i codici, i pagamenti, «non sono un robot» e le scelte sue; e chi chiede come si fa, o dove cliccare, vuole la spiegazione."""
from __future__ import annotations

import json
import re

from . import al_posto_suo, azioni_pc, chiamate_scritte, estranei, guida, guida_strade, lavoro_pc, pc_pagina

VOLTE = 2          # quante volte, in una richiesta, si rimanda indietro la risposta
_I = re.IGNORECASE
_FRASI = re.compile(r"(?<=[.!?…:;])\s+|\n+")


def _liscio(testo) -> str:
    return " ".join(pc_pagina.senza_accenti(str(testo or "")).replace("’", "'").replace("`", "").replace("*", "").lower().split())


# ------------------------------------------------------------------ che cosa dice la risposta

_GESTO = (r"(?:clicc|prem|tocc|schiacc|spunt|apr(?!il)|cerc|ricerc|vai\b|vada\b|andar|andand|visit|entr(?!o\b|amb)|consult|guard|controll|verific|digit|scriv|inser|compil|selezion|scegl|sceglier|impost|scorr|filtr|navig|usa\b|usare\b|prenot|"
          r"provar|prova\b|ripet|rifa|aspett|ricaric|scaric|collegar|collegat)\w*")
# «Devi solo premere Domani», «puoi provare tu ad aprire il sito», «ti consiglio di cercare su trenitalia.com», «ti basta andare su…».
_TOCCA_A_LUI = re.compile("|".join((
    rf"\b(?:devi|dovrai|dovresti|dovete|ti basta|vi basta|basta|puoi|potresti|potrai|potete|ti conviene|conviene|ti consiglio(?: di)?|ti suggerisco(?: di)?|consiglio di|suggerisco di|prova(?:re)? a|riprova a|ti resta(?: solo)?(?: da)?|non ti resta che|occorre|bisogna)\b[^.!?\n]{{0,40}}?\b{_GESTO}",
    r"^[\W\d_]{0,8}(?:(?:poi|quindi|dopo|infine|ora|adesso|prima|e|oppure|su \S{2,20}|nella pagina|in alto|in basso|a destra|a sinistra)[ ,:]+)?(?:vai (?:su|sul|nel|alla|al|a|in)|clicca|premi|apri|cerca|digita|inserisci|seleziona|scegli|scorri|imposta|visita|controlla|guarda|consulta|entra|scrivi|compila|filtra)\b",
    r"\becco (?:come|cosa|che cosa|i passaggi|i passi)\b[^.!?\n]{0,24}\b(?:fare|puoi|devi|continuare|procedere|seguire)\b|\b(?:segui|seguendo) (?:questi|i seguenti|i) pass\w+",
    r"\b(?:you (?:can|could|should|need to|just need to|have to|just have to|may want to)|i (?:recommend|suggest))\b[^.!?\n]{0,40}?\b(?:click|press|tap|open|search|go(?:ing)? to|visit|check|look|select|choos|type|enter|scroll|brows|try)\w*",
    r"^[\W\d_]{0,8}(?:(?:then|next|now|first|and)[ ,:]+)?(?:go to|click|press|tap|search for|search on|scroll|(?:open|select|choose|type|visit)(?=\s+(?:the|on|your|an?|it|this|that|up|in|https?|www|[a-z0-9-]+\.[a-z]{2,})\b|\s+[«\"“]))\b",
    r"\b(?:puedes|debes|tienes que|solo tienes que|basta con|te recomiendo|te sugiero|podrias)\b[^.!?\n]{0,40}?\b(?:hacer clic|clic|pulsa|abri|busca|ir a|visita|entra|mira|consulta|selecciona|elegi|escribi|revisa)\w*|^[\W\d_]{0,8}(?:luego |despues |ahora )?(?:ve a|haz clic|pulsa|abre|busca|selecciona|elige|entra en|visita)\b",
    r"\b(?:tu peux|vous pouvez|tu dois|vous devez|il (?:te |vous )?suffit de|je (?:te|vous) conseille de|tu pourrais)\b[^.!?\n]{0,40}?\b(?:cliqu|appuy|ouvr|cherch|aller|visit|consult|regard|selectionn|chois|tap|saisi)\w*|^[\W\d_]{0,8}(?:puis |ensuite )?(?:va sur|allez sur|clique[rz]?|appuie|appuyez|ouvre[rz]?|cherche[rz]?|selectionne[rz]?|choisis)\b",
    r"\b(?:du kannst|sie konnen|du musst|sie mussen|du solltest|du brauchst nur|ich empfehle)\b[^.!?\n]{0,60}?\b(?:klick|druck|offn|such|geh|besuch|schau|pruf|wahl|auswahl|eingeb|tipp)\w*|^[\W\d_]{0,8}(?:dann |jetzt )?(?:gehe? (?:auf|zu)|klicke?|drucke?|offne|suche?|wahle?|besuche?)\b",
    r"\b(?:voce pode|podes|deve|basta|precisa|recomendo|sugiro)\b[^.!?\n]{0,40}?\b(?:clicar|abrir|procurar|buscar|ir a|acessar|visitar|consultar|selecionar|escolher|digitar)\w*|^[\W\d_]{0,8}(?:depois |agora )?(?:va (?:a|para|em)|clique|abra|procure|busque|selecione|escolha|acesse|digite)\b")), _I)
# «Devi solo…», «basta…»: resta un gesto, e lo dice lui.
_SOLO_QUELLO = re.compile(r"\b(?:devi solo|dovrai solo|ti basta|vi basta|basta (?:clicc|prem|tocc|scegl|selezion|cerc|scorr)\w*|non ti resta che|ti resta solo|just (?:need|have) to|solo tienes que|il (?:te |vous )?suffit|du musst nur|du brauchst nur|so precisa)\b", _I)
_FARLO = r"(?:continu|prosegu|proced|provi|provo|prova|riprov|ritent|cerc|ricerc|apr|guard|controll|verific|entri|entro|vada|vado|impost|filtr|faccia|faccio|legg|clicc|prem|compil|tent|esplor|complet|finisc|prenot|confront|naviga|porti|accompagn|guid)\w*"
# «Vuoi che provi ad aprirne uno?», «se vuoi posso cercare su Italo», «procedo?»: quello che ha chiesto e' gia' il permesso.
_SI_OFFRE = re.compile("|".join((
    rf"\bvuoi (?:davvero )?che\b[^?\n]{{0,40}}?\b{_FARLO}[^?\n]{{0,240}}\?", rf"\bse (?:vuoi|preferisci|ti va)\b[^.!?\n]{{0,40}}?\b(?:posso|potrei|provo|riprovo|cerco|apro|continuo|vado|ti (?:guido|accompagno|porto|apro|cerco))\b",
    rf"(?<!non )\b(?:posso|potrei) (?:anche |subito )?(?:{_FARLO}|aiutarti a|guidarti|accompagnarti)", rf"\b(?:dimmi|fammi sapere|dammi il via)\b[^.!?\n]{{0,30}}\b(?:se|quando|e)\b[^.!?\n]{{0,60}}\b(?:vuoi|devo|preferisci|posso|apro|cerco|procedo|inizio|comincio|parto)\b",
    r"\b(?:procedo|continuo|riprovo|provo|apro|cerco|vado avanti|lo faccio|inizio|comincio)\b[^?\n]{0,40}\?",
    r"\b(?:do you want me to|would you like me to|shall i|should i|i can|let me know if)\b[^.!\n]{0,80}\b(?:open|search|look|check|continue|try|go|book|find|guide)\w*",
    r"\b(?:quieres que|puedo|avisame si)\b[^.!\n]{0,60}\b(?:abr|busq|busc|mir|revis|contin|intent|prob)\w*|\b(?:veux-tu que|voulez-vous que|je peux)\b[^.!\n]{0,60}\b(?:ouvr|cherch|regard|continu|essa[iy])\w*",
    r"\b(?:soll ich|mochtest du,? dass ich|ich kann)\b[^.!\n]{0,80}\b(?:offn|such|schau|pruf|weiter|versuch)\w*|\b(?:quer que eu|posso)\b[^.!\n]{0,60}\b(?:abr|procur|busc|olh|verifi|contin|tent)\w*")), _I)
_NON_CI_E_ARRIVATO = re.compile(
    r"\bnon (?:(?:l[ieoa]|ne|ci|me l[ieoa]) )?(?:sono (?:ancora |mai )?(?:riuscit|arrivat)|riporta|mostra|indica|elenca|specifica|pubblica|riesc|ho (?:ancora )?(?:trovat|vist|potut|completat|inserit|impostat|avuto|ottenut|finit|lett)|posso|possiamo|compa\w+|risult\w+|ci sono (?:risultat|prezz|orari)|si (?:riesce|puo|apre|carica|legge|vede)|funziona|risponde|e (?:stato )?possibile|vedo)\w*"
    r"|\bbloccat[oa]\b|\bimpossibile\b|\bprotett[oa] da\b|\b(?:could|can|did|does|was|were)(?: ?n[o']t|not)\b|\bunable to\b|\bno (?:pude|puedo|he podido|encontre|encuentro|aparece)\w*|\bne (?:peux|parviens|trouve|vois) pas\b|\bn'ai pas (?:pu|trouve|reussi)\b"
    r"|\b(?:konnte|kann|finde|sehe) (?:\w+ ){0,3}nicht\b|\bnao (?:consegui|consigo|posso|encontrei|aparece)\w*", _I)
# Quello che puo' fare solo una persona, o che Jack non fa mai.
_SOLO_SUO = re.compile(
    r"\bpassword\b|\bpasskey\b|\bpin\b|\botp\b|\bcodic[ei]\b|\bsms\b|\bspid\b|\bcie\b|\baccedi\b|\baccedere\b|\baccesso\b|\blog ?in\b|\bcredenzial|\bautentic|\bverifica\b|\brobot\b|\bcaptcha\b|\bpaga(?:re|mento|menti)?\b|\bpaghi\b|\bacquist\w+|\bcompra(?:re)?\b|\bcarta (?:di|bancomat)|"
    r"\biban\b|\bbonific|\bfirm(?:a|are|i)\b|\bidentita\b|\bimpronta\b|\bqr\b|\btelecamera\b|\bfotocamera\b|\bmicrofono\b|\bconferma(?:re)? (?:tu|l'|il|la)|\bsul (?:tuo )?telefono\b|\bdal telefono\b|\btelefona|\bchiama(?:re|li|lo|la)?\b|\bdi persona\b|\bsportello\b|"
    r"\bsign in\b|\bpay\b|\bcard\b|\bpurchase\b|\bcontrasena\b|\biniciar sesion\b|\bpagar\b|\btarjeta\b|\bmot de passe\b|\bpayer\b|\bconnexion\b|\bpasswort\b|\banmeld|\bbezahl|\bsenha\b|\bentrar na (?:sua )?conta\b", _I)
# «Come si fa a mettere Wikipedia in inglese?»: vuole saperlo, e la spiegazione e' la risposta giusta.
_VUOLE_SAPERLO = re.compile(r"^\W*(?:(?:ciao|senti|scusa|jack|ehi|ok|e|ma)\W+){0,3}(?:(?:mi )?(?:sai|puoi) (?:dire|spiegare)(?:mi)? )?(?:come (?:si (?!dice|chiama|trova|sta)\w+|faccio|posso|fare|funziona|devo|cambio|metto|tolgo|attivo|disattivo|elimino|prenoto|disdico|scarico|installo|entro|trovo|compro)|in che modo|spiegami|dimmi come|che cosa devo fare per|cosa devo fare per|"
                            r"how (?:do|can|to|does)|what do i|explain|como (?:se|puedo|hago)|explicame|comment (?:on|je|faire|puis)|explique|wie (?:kann|macht|mache|geht|funktioniert)|erklar|como (?:faco|posso)|explique)\b", _I)


def _scelto_da_lui(stato: dict) -> str:
    return _liscio(estranei.chiesto(stato))[:1500]


_VIA_LIBERA = re.compile(r"\W{0,4}(?:(?:ok(?:ay)?|s[iì]|va bene|certo|perfetto|dai|vai|fai tu|fallo tu|fai pure|falle tu|cercal[oaie] tu|scegli tu|procedi|continua|prosegui|yes|sure|go ahead|you do it)\b\W{0,4}){1,4}", _I)


def le_sue_parole(stato: dict) -> str:
    """Quello che vuole, con le parole sue: da ridire all'AI, o da cercare. In un «fai tu» conta la richiesta di prima (28/12/2026: su Amazon ha cercato «fai tu trovami tre frigoriferi»)."""
    righe = [r for r in estranei.chiesto_da_lui(stato).split("\n") if r.strip()]
    if len(righe) > 1 and _VIA_LIBERA.fullmatch(righe[0][:90]):
        del righe[0]
    return "\n".join(righe)


def _detto(stato: dict) -> str:
    return " ".join(re.sub(r"[«»]", "", le_sue_parole(stato)).split())[:300]


def _vale(stato: dict) -> bool:
    if not stato.get("sul_pc") or stato.get("schermo_fermato") or stato.get("detto_no") or stato.get("modo") == "piano" or "pc_browser_apri" not in str(stato.get("nomi_attivi") or ""):
        return False
    chiesto = estranei.chiesto_da_lui(stato)   # «Aprilo tu nel Browser», nella risposta di prima, l'aveva scritto Jack (28/12/2026)
    return isinstance(chiesto, str) and not guida.fa_da_se(chiesto) and not _VUOLE_SAPERLO.search(_scelto_da_lui(stato))


def _nel_browser(stato: dict) -> bool:
    return bool(stato.get("browser_dove") or stato.get("guidata"))


def _aspetta_lui(stato: dict) -> bool:
    """Nella pagina adesso tocca davvero all'utente: l'accesso, un pagamento, «non sono un robot», o una conferma che non ha dato."""
    if stato.get("tocca_a_lui") or stato.get("paga_lui"):
        return True
    ultimi = [str(e) for n, _a, e in (stato.get("fatti_pc") or ())[-2:] if str(n).startswith("pc_browser")]
    return any("TOCCA ALL'UTENTE" in e or "quel clic lo fa lui" in e or "L'utente NON" in e or "il clic per pagare lo fa lui" in e for e in ultimi) and not _muri(stato)


def _davanti(stato: dict) -> tuple[int, list[tuple[str, str]]]:
    """(la mano, [(che cos'e', come si chiama)]) della pagina che ha davanti."""
    chi = stato.get("elenco_davanti") or ("", "", "")
    if chi[0] != "browser":
        return 0, []
    voci = ((stato.get("elenchi_pc") or {}).get(chi) or {}).values()
    return int(chi[2]) if str(chi[2]).isdigit() else 1, [(str(v[0]), str(v[1])) for v in voci if v[1]]


_I_SEGNI = re.compile(r"^(?:il |lo |la |l |i |gli |le |pulsante |tasto |link |voce |scheda |sezione )+|(?: in alto| in basso| nel menu)+$")


def _pulsante(stato: dict, frase: str) -> tuple[str, dict] | None:
    """Il pulsante che ha nominato, se nella pagina c'e' ed e' uno solo: premerlo fa solo vedere un'altra cosa."""
    mano, voci = _davanti(stato)
    dentro, nominati = f" {re.sub(r'[^a-z0-9]+', ' ', _liscio(frase))} ", [re.sub(r"[^a-z0-9]+", " ", _liscio(x)).strip() for x in re.findall(r"[«“\"*`]{1,2}([^«»“”\"*`\n]{2,60})[»”\"*`]{1,2}", str(frase or ""))]
    buoni: dict[str, str] = {}
    for tipo, nome in voci:
        chiaro = re.sub(r"[^a-z0-9]+", " ", _liscio(nome)).strip()
        if tipo not in ("link", "pulsante", "scheda", "voce di menu", "voce di elenco") or len(chiaro) < 3 or al_posto_suo._FA_QUALCOSA.match(nome.strip()) or _SOLO_SUO.search(_SENZA.sub(" ", _liscio(nome))):
            continue
        if any(chiaro == n or len(chiaro) > 5 and _I_SEGNI.sub("", n).strip() == chiaro for n in nominati) or len(chiaro) > 5 and f" {chiaro} " in dentro and re.search(rf"\b(?:pulsante|tasto|link|voce|scheda|sezione|menu|button|tab)\W{{1,4}}(?:\w+\W{{1,3}}){{0,2}}{re.escape(chiaro)}\b", dentro.strip()):
            buoni.setdefault(chiaro, nome)
    return ("pc_browser_clicca", {"mano": mano, "nome": next(iter(buoni.values()))}) if len(buoni) == 1 else None


def _sito(stato: dict, frase: str) -> tuple[str, dict] | None:
    """Il sito che ha nominato e che non ha ancora aperto."""
    visti = {str(s).lower() for s in (stato.get("browser_dove") or {}).values()} | _muri(stato)
    for m in lavoro_pc._INDIRIZZO.finditer(re.sub(r"[`*]", " ", str(frase or ""))):
        casa = re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", m[0]).split("/")[0].rstrip(".,;:)").lower()
        if casa and not any(casa == v or v.endswith("." + casa) or casa.endswith("." + v) for v in visti):
            return "pc_browser_apri", {"url": m[0].rstrip(".,;:)»”\"'")}
    return None


def _a_memoria(stato: dict, fai: tuple[str, dict]) -> bool:
    """Un indirizzo che l'AI ricorda, o si inventa («bo.comune.it»): l'utente non l'ha detto, e non sta scritto in niente di quello che ha letto."""
    casa = _casa(fai[1].get("url")) if fai[0] == "pc_browser_apri" else ""
    return bool(casa) and not guida_strade.di_chi(f"https://{casa}/") and casa not in " ".join((estranei.intera(stato), *(str(t) for t in stato.get("letti_pc") or ()))).lower()


def _frasi(risposta: str) -> list[str]:
    senza = re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S)
    return [f.strip() for f in _FRASI.split(senza) if len(f.strip()) > 5]


# «Accesso senza SPID», «continua senza registrarti»: niente di suo da scrivere, e lo preme Jack. «Prezzo da verificare»: non l'ha ancora guardato.
_SENZA = re.compile(r"\b(?:accesso |accedi |accedere |entra |entrare )?senza (?:lo |la |le |l'|una? |alcun\w* |nessun\w* )?(?:spid|cie|cns|credenzial\w*|password|account|login|accesso|accedere|registra\w*|iscriver\w*|identita digitale|without)(?:\s*(?:/|,| o | e )\s*(?:spid|cie|cns|tessera sanitaria))*", _I)
_DA_VERIFICARE = re.compile(r"\bda (?:verificare|confermare|controllare|completare)\b", _I)


# «Per gli orari devi scegliere un cinema (Aosta, Como, Milano…): dimmi quale», sotto all'elenco dei film: e' la domanda giusta, e rimandato indietro ne ha scelto uno a caso (Cinelandia, 28/12/2026).
_LO_SA_LUI = re.compile(r"\b(?:cinema|citta|zona|sede|paese|comune|provincia|regione|filiale|negozio|data|giorn[oi]|persone|eta|taglia|misura|city|town|date|branch|store|ciudad|fecha|ville|stadt|datum|cidade)\b", _I)
_CHIEDE_QUALE = re.compile(r"\b(?:dimmi|fammi sapere|scrivimi|qual[ei]?|in che|(?:mi )?serve sapere|scegli(?:ere)?|which|what|tell me|let me know|cual|dime|quel(?:le)?s?|dis-moi|welche\w*|sag mir|qual)\b", _I)


# «Vai sul sito del Comune e cerca «carta d'identità»»: e' la cosa che ha chiesto, non un documento da tirare fuori (28/12/2026).
_COSA_CERCARE = re.compile(r"\b((?:cerc|ricerc|digit)\w{0,8})\s{1,3}[«\"“][^«»\"”\n]{1,80}[»\"”]", _I)
_LA_CARTA = re.compile(r"(?<!numero della )(?<!foto della )(?<!con la )(?<!la tua )(?<!sulla )\b(?:carta|documento) d'identita(?: elettronica)?\b", _I)


# La risposta c'e' gia', coi suoi orari o i suoi prezzi, e propone una cosa in piu': «gli orari di un altro cinema, o i dettagli di uno di questi film?». Va bene cosi': rifarla da capo era tempo perso (28/12/2026).
_QUALCOSA_IN_PIU = re.compile(r"\b(?:dettagl\w+|scheda|trama|trailer|recension\w+|foto|mappa) (?:di|del|dello|della|su|per) (?:uno|una|un|qualcun\w|quest[ioae]|quel\w*)\b|\bun ?'? ?altr[oa] (?:cinema|giorno|giornata|data|orario|citta|serata|sera|settimana|zona|treno|volo|hotel|film|ricetta)\b|"
                              r"\b(?:details|trailer) (?:of|for|about) (?:one|any|a)\b|\banother (?:cinema|day|date|time|city|movie|film)\b", _I)
_UN_DATO = re.compile(r"\b\d{1,2}[:.]\d{2}\b|€|\beuro\b", _I)


# Voleva sapere una cosa, ne riceve un pezzo, e il resto e' ancora da guardare: «Clicca su «Prenota» per vedere l'elenco completo dei film», «gli orari li trovi sulla pagina del sito», «posso provare ad andare più a fondo.
# Vuoi che continui?» (Cinelandia, 28/12/2026, con un'AI vera).
_PER_VEDERE = re.compile(r"\b(?:per|cosi) (?:veder|vedi\b|legger|leggi\b|saper|trovar|conoscer|consultar|controllar|scoprir|visualizzar|avere (?:gli|i|le|la|il|l'|tutt)|vederl|leggerl)\w*|\b(?:to|so you can) (?:see|read|find|check|view|get)\b|\bpara (?:ver|leer|saber|encontrar|consultar)\b|"
                         r"\bpour (?:voir|lire|savoir|trouver|consulter)\b|\bum\b[^.!?\n]{0,40}\bzu (?:sehen|finden|lesen|erfahren)\b", _I)
_LI_TROVI = re.compile(r"\b(?:orari|orario|prezz[oi]|tariff[ae]|cost[oi]|elenco|lista|programm\w+|date|disponibilita|indirizz[oi]|film|spettacoli|treni|voli|risultati|tutt[ie]|restant[ei]|altr[ie]|complet[oaie])\b[^.!?\n]{0,80}?\b(?:l[oaie]|li) "
                       r"(?:trovi|trovate|vedi|leggi|puoi (?:trovare|vedere|leggere|consultare|controllare|verificare))\b[^.!?\n]{0,40}?\b(?:su|sul|nel|nella|sulla|nelle|sulle|nei|sui)\b[^.!?\n]{0,30}", _I)
_NON_HA_FINITO = re.compile(r"\bvuoi (?:davvero )?che (?:io )?(?:continui|prosegua|vada (?:avanti|piu a fondo|oltre)|approfondisca|(?:ci )?riprovi|insista)\b(?: (?:io|ancora|adesso|ora|a \w+|con la ricerca|la ricerca)){0,3}\s*\?|(?<!non )\b(?:posso|potrei) (?:anche |ancora |provare ad? ){0,2}"
                            r"(?:andare (?:piu )?(?:a fondo|avanti|oltre)|continuare|proseguire|approfondire)\b|\b(?:continuo|proseguo|riprovo|vado avanti|vado piu a fondo)(?: io)?\s*\?|\b(?:shall i|do you want me to|should i) (?:continue|keep going|go on|dig deeper|try again)\b", _I)


# «Vuoi che apro uno di questi annunci per vedere le foto?»: quale, lo sceglie lui. E' un'offerta in piu', dopo una risposta intera.
_QUALE_LO_SCEGLIE = re.compile(r"\b(?:uno|una|qualcun[oa]|qual(?:e|cuno)|il primo|la prima) (?:di|dei|degli|delle|fra|tra) (?:quest|quell|ess|lor)\w*\b|\b(?:che|se) (?:ti|vi) (?:interess|piac|serv|va)\w*\b|\bche (?:preferisci|vuoi|scegli)\b|\b(?:one|any|either) of (?:these|them|those)\b|\byou(?:'d)? (?:like|prefer|want)\b", _I)


def _da_guardare_ancora(stato: dict, f: str) -> bool:
    return not _QUALE_LO_SCEGLIE.search(f) and bool(_PER_VEDERE.search(f) and (_TOCCA_A_LUI.search(f) or _SI_OFFRE.search(f)) or _LI_TROVI.search(f) or _NON_HA_FINITO.search(f)) and _nel_browser(stato) and _cerca_e_basta(stato)


def lasciate(stato: dict, risposta: str) -> list[str]:
    """Le frasi in cui lascia all'utente quello che puo' fare lui. [] = la risposta va bene."""
    piatta = _liscio(risposta[:12_000])
    a_meta = not _nel_browser(stato) or bool(_NON_CI_E_ARRIVATO.search(piatta) or _DA_VERIFICARE.search(piatta) or azioni_pc.dice_di_non_poter(risposta))
    fuori, c_e_gia, la_carta = [], len(voci := _voci(risposta)) >= 3, "d'identita" in _scelto_da_lui(stato)
    coi_dati = sum(bool(_UN_DATO.search(v)) for v in voci) >= 3
    for frase in _frasi(risposta):
        f = _SENZA.sub(" ", _liscio(_COSA_CERCARE.sub(r"\1 ", frase)))
        f = _LA_CARTA.sub(" ", f) if la_carta else f
        if _SOLO_SUO.search(f) or c_e_gia and _LO_SA_LUI.search(f) and _CHIEDE_QUALE.search(f) or coi_dati and _SI_OFFRE.search(f) and _QUALCOSA_IN_PIU.search(f) and not _TOCCA_A_LUI.search(f):
            continue
        if _TOCCA_A_LUI.search(f) and (a_meta or _SOLO_QUELLO.search(f) or _pulsante(stato, frase)) or a_meta and _SI_OFFRE.search(f) or _da_guardare_ancora(stato, f):
            fuori.append(frase)
    return fuori


_NOTA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Quello che puoi fare tu non si lascia all'utente e non si propone: si fa. {come} Vai avanti da solo fino in fondo: l'utente ha chiesto «{chiesto}». "
         "Quello che non ti ha detto (quante persone, a che ora) lascialo come lo mette il sito, e dillo nella risposta. A lui chiedi solo quello che puo' fare solo lui: una password, un codice, un pagamento, una scelta "
         "che cambia il risultato. Poi rispondi col risultato, per intero: l'utente vede solo l'ultima risposta, e ci va rimesso anche quello che avevi gia' trovato. Se invece qui c'era gia' tutto, ridagli la risposta senza quella frase.")


# Racconta una pagina che non ha letto tutta: «…e altri 25 film», «orari da confermare», «i prezzi di Duo e Family non sono visibili» (28/12/2026).
_A_META = re.compile(r"\b(?:e (?:molti |tanti |vari )?altr[ie]\b|altr[ie] \d+|tra cui|fra cui|da (?:confermare|completare|verificare)|non (?:(?:lo|la|li|le|ne|ci) )?(?:e|sono|ho|ha|hanno) (?:ancora )?(?:visibil|indicat|riportat|specificat|mostrat|elencat|scritt|apert)\w*|(?:posso|vuoi che) (?:legg|apr|guard|control)\w+|"
                     r"(?:pagina|sito|elenco) non (?:riporta|mostra|indica|specifica|dice|elenca)|non (?:ho trovato|trovo|vedo|ho visto|compa\w+|ci sono)|and \d+ more|among others|not (?:shown|listed|visible))\b", _I)
_LEGGILA = ("(Controllo automatico di Jack, non dell'utente) Hai risposto senza aver letto tutta la pagina: di quella hai visto solo un pezzo. Leggila tutta adesso: {fai}. Poi ridai la risposta da capo, completa e coi dati "
            "precisi che ci sono scritti: l'utente ha chiesto «{chiesto}». Se la pagina intera non aggiunge niente, ridai la risposta di prima, senza parlare di questo controllo.")


# «Scaricami il modulo»: il PDF era aperto davanti, e Jack ha chiesto «vuoi che lo salvi?» (Vodafone, 28/12/2026).
_DA_SCARICARE = re.compile(r"\b(?:scaric(?:a|ami|armi|are|alo|amelo|armelo|ala|amela|armela|arlo|arla|ali|ameli)|salva(?:mi|melo|mela|rmi|rmelo)|download|descarga\w*|telecharg\w+|herunterlad\w*|baix(?:a|ar|e)\b)", _I)
_UN_PDF = re.compile(r"\(E' un PDF:|\(https?://[^\s)]+\.pdf(?:[?#][^\s)]*)?\)", _I)
_ARRIVATO = re.compile(r"\bscaricat[oa] «|\bscaricando «|«[^»\n]{1,120}» NON e' ancora salvato", _I)
_SCARICALO = ("(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto di scaricarlo: «{chiesto}». Il PDF e' aperto e basta. Scaricalo adesso: {fai}. Non chiedere dove metterlo ne' con che nome: va nella "
              "cartella Download, a meno che l'utente ne abbia detta un'altra. Poi ridai la risposta intera, con dentro anche quello che avevi gia' trovato, e di' come si chiama il file.")


# «Trova il modulo e scaricamelo»: l'ha trovato con le ricerche sul web, e all'utente ha dato il link (28/12/2026).
_UN_DOCUMENTO = re.compile(r"https?://[^\s<>()\[\]\"'«»*`]+\.(?:pdf|docx?|xlsx?|od[ts]|rtf|pptx?|epub|csv)(?:\?[^\s<>()\[\]\"'«»*`]*)?(?![\w/])", _I)
_SCARICATELO = ("(Controllo automatico di Jack, non dell'utente) L'utente ha chiesto di scaricarlo: «{chiesto}». Tu gli hai dato solo il link. Scaricalo adesso: {fai}. Poi ridai la risposta, corta: come si chiama il file, che e' nella cartella "
                "Download, e quello che serve per usarlo. Non dirgli di scaricarlo lui.")


def _col_pc(stato: dict) -> bool:
    """C'e' un PC acceso dove lavorare, anche se la richiesta l'ha fatta solo con le ricerche sul web."""
    nomi = str(stato.get("nomi_attivi") or "")
    return bool(stato.get("luogo_pc") or stato.get("sul_pc")) and "pc_browser_apri" in nomi and "pc_browser_clicca" in nomi and stato.get("modo") != "piano" and not stato.get("schermo_fermato") and not stato.get("detto_no")


def _documento_trovato(stato: dict, risposta: str) -> str:
    """L'indirizzo del documento che gli ha dato, se l'ha visto davvero in un risultato. "" = non c'e', o l'ha gia' scaricato."""
    if not _DA_SCARICARE.search(_scelto_da_lui(stato)) or _VUOLE_SAPERLO.search(_scelto_da_lui(stato)) or stato.get("scaricati") or not _col_pc(stato) or any(_ARRIVATO.search(str(e)) for _n, _a, e in stato.get("fatti_pc") or ()):
        return ""
    letti = "\n".join(str(t) for t in stato.get("letti_pc") or ())
    return next((u for m in _UN_DOCUMENTO.finditer(risposta[:12_000]) if (u := m[0]) in letti), "")


async def scarica(stato: dict, a: dict, usa) -> str:
    """Il documento che ha appena trovato: si apre nel browser di Jack e si scarica subito. "" = non era quello, si apre e basta. «usa(nome, argomenti)»: il browser di Jack."""
    if not stato.get("scarica_subito") or str(a.get("url") or "") != stato["scarica_subito"]:
        return ""
    stato.pop("scarica_subito")
    aperto = str(await usa("pc_browser_apri", a) or "")
    if _ARRIVATO.search(aperto) or aperto.startswith(("Errore", "NON ", "FERMATO", "L'utente")) or not _UN_PDF.search(aperto):   # un foglio o un testo il browser lo scarica da solo
        return aperto
    preso = str(await usa("pc_browser_clicca", {**{k: x for k, x in a.items() if k in ("pc", "mano")}, "nome": "Download", "spiegazione": "Lo scarico"}) or "")
    return preso if _ARRIVATO.search(preso) or preso.startswith("FERMATO") else aperto


def _pdf_da_scaricare(stato: dict) -> int:
    """La mano col PDF che l'utente voleva sul computer, e che e' solo aperto. 0 = niente da scaricare, o l'ha gia' fatto."""
    if not _DA_SCARICARE.search(_scelto_da_lui(stato)) or stato.get("scaricati"):
        return 0
    trovato = 0
    for nome, a, esito in stato.get("fatti_pc") or ():
        if _ARRIVATO.search(str(esito)):
            return 0
        if str(nome) in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_elementi") and not str(esito).startswith(("Errore", "NON ", "FERMATO", "L'utente")):
            trovato = _mano_di(a, esito) if _UN_PDF.search(str(esito)) or str(nome) == "pc_browser_apri" and re.search(r"(?i)\.pdf(?:[?#][^\"]*)?\"", str(a)) else 0
    return trovato


def _mano_di(a, esito) -> int:
    """La mano di un passo gia' fatto: il quaderno dei passi non la tiene (controllo_finale.segna), la risposta del browser la dice («Leggila tutta: mano 1», e la pagina era nella 4: 28/12/2026)."""
    m = re.search(r"\bmano (\d{1,2})\b", str(esito)[:300], _I) or re.search(r'"mano": ?"?(\d{1,2})', str(a))
    return int(m[1]) if m else 1


def _da_fare(stato: dict, nome: str, a: dict) -> str:
    """Il passo che manca, scritto per intero: cosi' lo fa l'app al posto suo (al_posto_suo.chiamata), e se non puo' lo legge l'AI."""
    stato["da_guardare"] = (nome, a)
    return f"{nome} {json.dumps(a, ensure_ascii=False)}"


def _non_letta(stato: dict) -> int:
    """La mano con l'ultima pagina, se l'ha aperta e non l'ha mai letta per intero. 0 = l'ha letta, o non ce n'e' (una pagina che non esiste non si legge)."""
    from . import elenco_di_prima
    for nome, a, esito in reversed(stato.get("fatti_pc") or ()):
        nome, a, esito = str(nome), str(a), str(esito)
        if nome == "pc_ognuno" or nome == "pc_browser_leggi" and '"cerca"' not in a or "CHE COSA C'E' SCRITTO" in esito:
            return 0
        if nome in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi") and not esito.startswith(("Errore", "NON ", "FERMATO", "L'utente")):
            return 0 if _NON_ENTRA.search(esito) or elenco_di_prima._NON_C_E.search(esito[:3000]) or "risultati della ricerca" in esito[:400] else _mano_di(a, esito)
    return 0


def da_leggere(stato: dict, risposta) -> str:
    """Il PDF aperto e mai scaricato, la pagina vista solo a pezzi: la nota per farlo adesso, "" se non serve. Viene prima degli altri controlli: chi non ha letto la pagina davanti non va mandato su un'altra."""
    if isinstance(risposta, str) and not stato.get("scaricato_da_me") and (url := _documento_trovato(stato, risposta)):
        stato["scaricato_da_me"], stato["sul_pc"], stato["scarica_subito"] = True, True, url   # da qui e' un lavoro sul PC
        return _SCARICATELO.format(fai=_da_fare(stato, "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Lo scarico"}), chiesto=_detto(stato))
    if isinstance(risposta, str) and not stato.get("scaricato_da_me") and _vale(stato) and (mano := _pdf_da_scaricare(stato)):
        stato["scaricato_da_me"] = True
        return _SCARICALO.format(fai=_da_fare(stato, "pc_browser_clicca", {"mano": mano, "nome": "Download"}), chiesto=_detto(stato))
    if isinstance(risposta, str) and not stato.get("riletta") and _vale(stato) and _cerca_e_basta(stato) and not _aspetta_lui(stato) and _A_META.search(_liscio(re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S))) and (mano := _non_letta(stato)):
        stato["riletta"] = True
        tieni(stato, risposta)
        return _LEGGILA.format(fai=_da_fare(stato, "pc_browser_leggi", {"mano": mano}), chiesto=_detto(stato))
    return ""


# Il cambio di residenza al Comune di Bologna: Jack ha trovato il modulo che non chiede lo SPID, e ha detto «puoi compilarlo direttamente da qui» (28/12/2026). Coi dati lo compila lui.
_LO_COMPILA_LUI = re.compile(r"\b(?:puoi|devi|dovrai|potrai|potresti|ti basta|basta|quando (?:sei pronto|vuoi),?|ora|adesso|poi)\s+(?:\w+\s+){0,3}?compil(?:a|i|ar)\w*|^\W*compila(?:lo|la|li)?\b|\bcompila(?:lo|la)?\s+(?:il|i|la|le|tu|direttamente|ogni|tutt[ie])\b|"
                             r"\b(?:you can|you need to|just)\s+fill (?:it |this |the form )?(?:in|out)\b|\bpuedes rellenar\w*|\btu peux (?:le )?remplir\b|\bdu kannst (?:es |das formular )?ausfullen\b", _I)
_SU_CARTA = re.compile(r"\b(?:pdf|stamp\w+|raccomandat\w+|pec|a mano|cartace\w+|word|excel|scaricat\w+|print\w*)\b", _I)
_COMPILALO = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Il modulo che hai davanti lo compili tu, non l'utente. Guarda che dati chiede: quelli che sai gia' scrivili adesso, gli altri chiediglieli tutti in un "
              "messaggio solo, uno per riga, e digli che lo compili tu e glielo fai rileggere prima dell'invio. A lui resta solo quello che puo' fare lui: password e codici, i documenti da allegare, accettare le condizioni, la firma, l'invio. "
              "L'utente ha chiesto «{chiesto}» e vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.")


def _era_su(stato: dict) -> str:
    """La pagina dov'era nella richiesta di prima, se questa la continua: «non ho lo SPID», e il modulo senza SPID era li'."""
    from . import dove_eravamo   # qui: anche lui guarda le richieste
    r = dove_eravamo._prima(stato) if dove_eravamo.nel_browser(stato) else None
    return str((r["pagina"] or ("", ""))[1]) if r else ""


def _da_compilare(stato: dict, risposta) -> str:
    """Dice all'utente di compilare un modulo aperto nel browser di Jack."""
    dove = [str(x) for x in (stato.get("browser_dove") or {}).values()]
    if not isinstance(risposta, str) or stato.get("compilalo") or not dove or dove[-1].lower().endswith(".pdf") or not _vale(stato) or _aspetta_lui(stato):
        return ""
    frase = next((f for f in _frasi(risposta) if _LO_COMPILA_LUI.search(x := _liscio(f)) and not _SOLO_SUO.search(x) and not _SU_CARTA.search(x)), "")
    if not frase:
        return ""
    stato["compilalo"] = True
    return _COMPILALO.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], chiesto=_detto(stato))


# «A che ora gioca il Bologna, e dove la fanno vedere?», con le ricerche sul web e basta: «il canale non lo trovo, ti consiglio di controllare su DAZN. Vuoi che lo cerchi?» (28/12/2026). Vale in ogni chat, anche senza un PC.
_SUL_WEB = re.compile(r"(?:ricerca_web|ricerca_approfondita|leggi_pagina_web)\(")
_CERCA_TU = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Quello che si puo' cercare lo cerchi tu, e adesso: {fai} Poi rispondi da capo con la risposta intera, con dentro anche quello che avevi gia' trovato. "
             "L'utente ha chiesto «{chiesto}», e vede solo l'ultima risposta. Se non si trova nemmeno cosi' dillo in una riga: niente cose a memoria date per sicure, e non proporre di cercarlo dopo.")


# «Trovami un regalo per un bambino di 5 anni, massimo 30 euro»: un'idea scritta a memoria e «cerca su Amazon», senza aver cercato niente (28/12/2026).
_LO_VUOLE_TROVATO = re.compile(r"^\W*(?:(?:ciao|senti|scusa|jack|ehi|ok|e|per favore|puoi|potresti|mi|vorrei che|please|can you|could you)\W+){0,4}(?:trov(?:a|ami|aci|are|armi)|cerc(?:a|ami|aci|are|armi)|find|search|look for|busca(?:me)?|encuentra(?:me)?|trouve|cherche|such|finde|procura|encontra)\b", _I)


# «Trovami un concerto a Milano a febbraio» → «quale febbraio intendi? hai un genere in mente?», senza aver cercato niente (28/12/2026, con un'AI vera). Quello che sa basta per cominciare: i gusti si chiedono sotto i risultati.
# Vale solo se ha gia' detto dove, quando o quanto vuole spendere: «trovami un film», «un regalo», «un ricambio per la mia auto» non bastano, e chiedere e' giusto. La citta', il giorno, quanti sono, la taglia: senza quelli non si comincia.
_HA_DETTO = re.compile(r"\b(?:[Aa]d?|[Ii]n|[Vv]icino (?:a|alla|al)|[Nn]ear|[Aa]t|[Ee]n|à) [A-ZÀ-ÖØ-Þ][\w'’]{2,}|\d[\d.,]* ?(?:€|euro\b|\$|dollari\b)|[€$] ?\d|(?i:\b(?:stasera|stanotte|oggi|domani|dopodomani|week-?end|fine settimana|questa settimana|tonight|today|tomorrow|esta noche|hoy|"
                       r"(?:lune|marte|mercole|giove|vener)d[iì]|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|june|july|august|september|october|november|december)\b)|\b(?:il|dal|al) \d{1,2}\b")
_ROBA_SUA = re.compile(r"\b(?:file|cartell|document|foto|immagin|mail|email|messagg|chat|contatt|appunt|fattur|bollett|ricevut|pdf|excel|word|client|not[ae]\b|promemoria|calendario|rubrica|password|folder|picture|invoice|receipt)\w*", _I)
_SERVE_DAVVERO = re.compile(r"\b(?:dove|(?<!da )citta|zona|quartiere|comune|paese|provincia|regione|indirizzo|posizione|partenza|partire|parti|arrivo|destinazione|giorn[oi]|dat[ae]|quando|che ora|quant[ei]|taglia|misur\w+|eta|anni|modello|targa|nome|"
                            r"where|city|area|address|day|dates?|when|how many|size|age|donde|ciudad|fecha|cuando|cuant\w+|ou|ville|quand|combien|wo|stadt|wann|wie viele|onde|cidade|quando)\b", _I)
_PRIMA_CERCA = ("(Controllo automatico di Jack, non dell'utente) Non hai ancora cercato niente, e gli hai fatto solo una domanda. Quello che ti ha detto basta per cominciare: «{chiesto}». Cerca adesso, ricerca_web {cosa}, e leggi con leggi_pagina_web le "
                "pagine buone. Un mese o un giorno senza l'anno è il primo che viene dopo oggi, {oggi}. Se non ti ha detto i suoi gusti prendi un po' di tutto. Nella risposta metti quello che hai trovato davvero, coi nomi, i prezzi e i "
                "link; una domanda, se serve, solo in fondo.")


def _prima_cerca(stato: dict, risposta) -> str:
    """Una domanda sui gusti, o su una cosa che si capisce da sola, al posto della ricerca."""
    if not isinstance(risposta, str) or stato.get("prima_cerca") or "?" not in risposta or "ricerca_web" not in str(stato.get("nomi_attivi") or "") or getattr(stato.get("quaderno"), "passi", None) or stato.get("fatti_pc"):
        return ""
    chiesto, detta = _liscio(le_sue_parole(stato))[:600], risposta.split("```scelta")[0]
    domande = [f for f in _frasi(risposta[:3000]) if "?" in f]
    if not _LO_VUOLE_TROVATO.search(chiesto) or not _HA_DETTO.search(le_sue_parole(stato)[:600]) or _ROBA_SUA.search(chiesto) or _VUOLE_SAPERLO.search(chiesto) or len(detta) > 600 or len(_voci(detta)) > 2 or 2 * sum(map(len, domande)) < len(detta.strip()) or _SERVE_DAVVERO.search(_liscio(" ".join(domande))):
        return ""
    from . import cerca_bene, giorno_giusto   # qui: usano gia' questo file
    stato["prima_cerca"] = True
    return _PRIMA_CERCA.format(chiesto=_detto(stato), cosa=json.dumps({"query": parole_da_cercare(le_sue_parole(stato))}, ensure_ascii=False), oggi=giorno_giusto.dice(cerca_bene.oggi_da_lui()))


# «La prima ricerca trova solo pagine generiche. Vuoi che provi una ricerca più mirata?»: la fa e basta (28/12/2026, con un'AI vera).
_CERCA_MEGLIO = re.compile(r"\b(?:ricerc|cerc|guard|controll|verific|approfond)\w*\s(?:(?:un po'? |ancora )?(?:piu (?:mirat|precis|approfondit|specific|dettagliat|a fondo|ampi)\w*|meglio|altrove|di nuovo|direttamente su)\b)|"
                           r"\b(?:prov|fac)\w{1,6} (?:con |ancora )?(?:una|un'altra|un'ulteriore) (?:\w+ )?ricerca\b|\b(?:more specific|another|better|deeper) search\b|\bsearch (?:again|further|more)\b", _I)
_A_MANI_VUOTE = re.compile(r"\bnon ho (?:ancora )?(?:date|dati|informazioni|notizie|risultati|un elenco|un prezzo|prezzi|orari|nomi)\b|\b(?:trov[ao]|trovat[oaie]|escono|esce|appaiono|compaiono) (?:solo|soltanto|solamente) (?:\w+ )?(?:pagin|risultat|sit[oi]|articol|link|calendar|elench)\w*", _I)


def _cerca_lui(stato: dict, risposta) -> str:
    """Ha cercato sul web, un pezzo di quello che gli e' stato chiesto non l'ha trovato, e lo lascia all'utente o si offre di cercarlo."""
    if not isinstance(risposta, str) or stato.get("cercato_ancora") or _vale(stato) or "ricerca_web" not in str(stato.get("nomi_attivi") or "") or _VUOLE_SAPERLO.search(_scelto_da_lui(stato)):
        return ""
    passi = [str(p[0]) for p in getattr(stato.get("quaderno"), "passi", None) or ()]
    piatta = _liscio(risposta[:12_000])
    mai_cercato = not any(_SUL_WEB.match(p) for p in passi)
    if not (_LO_VUOLE_TROVATO.search(_scelto_da_lui(stato)) if mai_cercato else _NON_CI_E_ARRIVATO.search(piatta) or _A_META.search(piatta) or _A_MANI_VUOTE.search(piatta) or _CERCA_MEGLIO.search(piatta) and len(_voci(risposta)) < 2):
        return ""
    frase = next((f for f in _frasi(risposta) if not _SOLO_SUO.search(x := _SENZA.sub(" ", _liscio(f))) and (_TOCCA_A_LUI.search(x) or _SI_OFFRE.search(x))), "")
    if not frase:
        return ""
    stato["cercato_ancora"] = True
    tieni(stato, risposta)
    letti = " ".join(passi)
    nuovo = next((u for u in (m[0].rstrip(".,;:") for m in re.finditer(r"https?://[^\s<>()\[\]\"'«»*`]+", risposta[:12_000])) if u[:30] not in letti), "")
    fai = f"cerca adesso, ricerca_web {json.dumps({'query': parole_da_cercare(le_sue_parole(stato))}, ensure_ascii=False)}, e leggi con leggi_pagina_web le pagine buone. Nella risposta metti quello che hai trovato davvero, con il nome, il prezzo se serve e il link." if mai_cercato else \
        f"leggi quella pagina, leggi_pagina_web {json.dumps({'url': nuovo}, ensure_ascii=False)}." if nuovo else "fai un'altra ricerca_web, precisa, solo su quello che manca, e leggi con leggi_pagina_web la pagina che lo dice."
    if _col_pc(stato):
        fai += " Se le ricerche non rispondono apri il sito giusto nel tuo browser, con pc_browser_apri."
    return _CERCA_TU.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], fai=fai, chiesto=_detto(stato))


# L'elenco dei film l'aveva scritto mentre lavorava («Ecco i film: …», e intanto apriva un'altra pagina), e quello che si scrive li' nella risposta non resta: all'utente e' arrivata solo la domanda, «di che città sei?» (Cinelandia,
# 28/12/2026). Lo stesso quando la risposta torna indietro perche' le mancava un pezzo, e l'AI riscrive solo quello.
_VOCE = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+\S|^\s*\|.*\|\s*$")
_CHIEDE_LUI = re.compile(r"\?|\b(?:ho bisogno di (?:sapere|conoscere)|mi serve|dimmi|fammi sapere|scrivimi|tell me|let me know|i need|dime|dis-moi|sag mir)\b", _I)


def _voci(testo: str) -> list[str]:
    return [r for r in str(testo or "").split("\n") if _VOCE.match(r) and not re.fullmatch(r"[\s|:\-]+", r)]


# «```pc_browser_apri / - url: … / - mano: 1 / - spiegazione: …», un comando in una forma mai vista: non e' un elenco di cose trovate, e all'utente era tornato davanti alla risposta (28/12/2026, con un'AI vera).
_DATI_DI_UN_COMANDO = re.compile(r"(?im)^\s*(?:[-*•]|\d{1,2}[.)])\s+[*_`\"']{0,3}(?:url|mano|browser|spiegazione|etichetta|parametri|parameters|arguments|argomenti|query|azione|funzione|strumento|tool|function|invio|pc)[*_`\"']{0,3}\s*[:=]")


def _e_un_comando(testo: str) -> bool:
    from . import chiamate_scritte   # qui: lui usa gia' questo file
    return bool(_DATI_DI_UN_COMANDO.search(testo) or chiamate_scritte.trova(testo) or any(n in testo for n in chiamate_scritte.NOMI if "_" in n))


def tieni(stato: dict, risposta, intanto: bool = False) -> None:
    """Quello che aveva gia' trovato, prima di rimandarlo indietro, o scritto «intanto» che lavora. Un elenco di cose da fare per l'utente no, e nemmeno un comando."""
    if not isinstance(risposta, str) or intanto and not (_nel_browser(stato) and _vale(stato) and _cerca_e_basta(stato)) or len(_voci(risposta)) < 3 or _e_un_comando(risposta[:20_000]):
        return
    voci = _voci(risposta)
    if len(voci) >= 3 and len(voci) >= len(_voci(stato.get("bozza"))) and not any(_TOCCA_A_LUI.search(_liscio(v)) or _SI_OFFRE.search(_liscio(v)) for v in voci):
        stato["bozza"] = risposta


def ridai(stato: dict, risposta):
    """La risposta che arriva all'utente, con davanti l'elenco gia' trovato se dopo il controllo e' rimasta solo una domanda."""
    voci = _voci(stato.get("bozza"))
    if not voci or not isinstance(risposta, str) or len(risposta) > 900 or len(_voci(risposta.split("```scelta")[0])) > 1 or not (_CHIEDE_LUI.search(risposta) or _NON_CI_E_ARRIVATO.search(_liscio(risposta))):
        return risposta
    solo = lambda t: re.sub(r"[^a-z0-9]+", " ", _liscio(t)).strip()  # noqa: E731
    dentro, nomi = f" {solo(risposta)} ", [n for v in voci if len(n := solo(re.split(r"\s[–—-]\s|:|\||\(", re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+|^\s*\|", "", v), maxsplit=1)[0])) > 3]
    letti = solo(" ".join(str(x) for x in (stato.get("letti_pc") or ())[-20:]))
    if not nomi or any(f" {n} " in dentro for n in nomi) or letti and sum(n in letti for n in nomi) * 2 < len(nomi):   # solo quello che c'era davvero scritto da qualche parte
        return risposta
    righe = str(stato["bozza"]).split("\n")
    prima, ultima = next(i for i, r in enumerate(righe) if r in voci), max(i for i, r in enumerate(righe) if r in voci)
    testa = next((r for r in reversed(righe[:prima]) if r.strip()), "")
    if "```" in testa:
        testa = ""
    if _TOCCA_A_LUI.search(_liscio(testa)) or _NON_CI_E_ARRIVATO.search(_liscio(testa)):
        testa = ""
    return "\n".join([*([testa, ""] if testa else []), *righe[prima:ultima + 1]]).strip() + "\n\n" + risposta.lstrip()


def senza_ripetizioni(testo):
    """La stessa riga scritta due volte di seguito, o venti: ne resta una. Nel codice, nelle tabelle e nelle poesie corte no."""
    if not isinstance(testo, str) or len(testo) < 60:
        return testo
    righe, ultima, dentro = [], "", False
    for riga in testo.split("\n"):
        dentro ^= riga.lstrip().startswith("```")
        nuda = " ".join(riga.split())
        if not dentro and nuda and nuda == ultima and len(nuda) >= 30 and not nuda.startswith(("|", "```")):
            while righe and not righe[-1].strip():
                righe.pop()
            continue
        righe.append(riga)
        ultima = nuda or ultima
    return "\n".join(righe)


# «Provo a cercare su un altro sito. ``` Non sono riuscito a trovare… Le opzioni sono: - **…** ```»: la risposta vera era chiusa in un riquadro da copiare, sotto un passo mai fatto (28/12/2026).
_UN_RIQUADRO = re.compile(r"(?s)\A(?P<prima>[^`]{0,900}?)\n?[ \t]*```(?:testo|text|markdown|md)?[ \t]*\n(?P<dentro>[^`]{80,12000}?)\n[ \t]*```(?P<dopo>\s*(?:\n[ \t]*```(?:scelta|suggerimenti)\b.{0,2000})?)\Z")
_PASSO_ANNUNCIATO = re.compile(r"(?im)(?:^|(?<=[.!?:…]\s))(?:(?:ora|adesso|intanto|nel frattempo|ok|bene)[ ,]{1,2})?(?![^.!?…\n]{0,200}\b(?:se|quando|appena|solo|soltanto|dopo|finch[eé]|una volta|dimmi|dici|dai|ogni)\b)(?:provo|riprovo|cerco|cerchiamo|apro|apriamo|controllo|verifico|guardo|leggo|passo a|vado a|procedo|torno (?:su|a|al|alla)|"
                               r"(?:sto|stiamo) (?:gia |già |ancora )?(?:cercando|controllando|verificando|guardando|aprendo|leggendo|provando))\b[^.!?…\n]{0,200}[.!…]+[ \t]*")


def in_chiaro(stato: dict, risposta):
    """La risposta finale di un lavoro nel browser: fuori dal riquadro se ci si e' chiusa dentro da sola, e senza «sto cercando su altri siti» quando non sta piu' cercando niente."""
    if not isinstance(risposta, str) or not _nel_browser(stato) or not _vale(stato) or _SI_SCRIVE.search(_liscio(_detto(stato))):
        return risposta
    if (m := _UN_RIQUADRO.match(risposta)) and len(_voci(m["dentro"])) >= 2 and (not m["prima"].strip() or _PASSO_ANNUNCIATO.search(m["prima"])):
        risposta = m["dentro"].strip() + ("\n\n" + m["dopo"].strip() if m["dopo"].strip() else "")
    if "```" in risposta.replace("```scelta", "").replace("```suggerimenti", "") and risposta.count("```") % 2:
        return risposta
    corta = risposta if _aspetta_lui(stato) else _PASSO_ANNUNCIATO.sub("", risposta)   # «Accedi tu, intanto apro gli ordini»: li' va avanti davvero
    return re.sub(r"\n{3,}", "\n\n", corta).strip() if corta != risposta and len(re.sub(r"(?s)```.*", "", corta).strip()) >= 60 else risposta


# «Il sito ha bloccato l'operazione», e invece aveva detto di no l'utente, nella scheda di conferma (27/12/2026).
_COLPA_DI_ALTRI = re.compile(r"(?i)\b(?:bloccat[oa]|impedit[oa]|rifiutat[oa]|negat[oa]|respint[oa]|non\s(?:(?:ha|è stat[oa]|mi ha|me l'ha|mi è stat[oa])\s)?(?:consentit|permess|autorizzat)[oa]|non\s(?:me\slo\s|mi\s)?(?:consente|permette|autorizza))\b")
_L_HA_DETTO_LUI = re.compile(r"(?i)\b(?:hai|avevi|avete|tuo no|tuo rifiuto|su tua|da te)\b")
_HAI_DETTO_DI_NO = "Mi sono fermato perché hai detto di no."


def ha_detto_no(stato: dict, risposta):
    """Dopo un «No» sulla scheda del permesso: la colpa non e' del sito."""
    if not stato.get("detto_no") or not isinstance(risposta, str) or len(risposta) > 6000 or not _COLPA_DI_ALTRI.search(risposta):
        return risposta
    righe, detto, dentro = [], bool(re.search(r"(?i)\bhai detto (?:di )?no\b|\bnon hai dato il permesso\b", risposta)), False
    for riga in risposta.split("\n"):
        dentro ^= riga.lstrip().startswith("```")
        if dentro or not _COLPA_DI_ALTRI.search(riga):
            righe.append(riga)
            continue
        frasi = []
        for f in re.split(r"(?<=[.!?])\s+", riga):
            if _COLPA_DI_ALTRI.search(f) and not _L_HA_DETTO_LUI.search(f):
                if detto:
                    continue
                f, detto = _HAI_DETTO_DI_NO, True
            frasi.append(f)
        righe.append(" ".join(frasi))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip() or _HAI_DETTO_DI_NO


def _incantata(stato: dict, risposta) -> str:
    """Un'AI piccola s'e' incantata sulla stessa riga («…quindi ho guardato su idealo.it», venti volte: 28/12/2026), e la risposta non c'e'."""
    if not isinstance(risposta, str) or stato.get("incantata") or len(risposta) - len(corta := senza_ripetizioni(risposta)) < 200 or len(_voci(corta)) > 1 or len(corta) > 600:
        return ""
    stato["incantata"] = True
    return ("(Controllo automatico di Jack, non dell'utente) Hai ripetuto tante volte la stessa riga, e la risposta non c'e'. L'utente ha chiesto "
            f"«{_detto(stato)}»: rispondi adesso con quello che hai letto qui sopra, una volta sola. Se ti manca un pezzo, leggi prima la pagina che lo dice.")


# «Che film danno stasera?», e come risposta un pezzo di programma che apre il sito: per chi legge non e' successo niente (28/12/2026).
_RIQUADRO = re.compile(r"```(?!\s*(?:scelta|suggerimenti|mermaid)\b).*?(?:```|\Z)", re.S)
_CODICE = ("(Controllo automatico di Jack, non dell'utente) Hai scritto del codice, e l'utente voleva il risultato: «{chiesto}». Nel browser ci lavori tu, con gli strumenti: pc_browser_apri, pc_browser_clicca, pc_browser_scrivi, "
           "pc_browser_leggi. Vai avanti adesso da dove sei, e poi rispondi col risultato, senza codice.")


def _solo_codice(stato: dict, risposta) -> str:
    """In un lavoro nel browser la risposta e' un riquadro di codice e poco altro."""
    if not isinstance(risposta, str) or "```" not in risposta or stato.get("solo_codice") or not _vale(stato) or _aspetta_lui(stato):
        return ""
    chiesto, fuori = estranei.chiesto(stato), _RIQUADRO.sub(" ", risposta)
    if fuori == risposta or len(" ".join(fuori.split())) > 220 or _UN_DATO.search(fuori) or "?" in fuori or chiamate_scritte.VUOLE_CODICE.search(_scelto_da_lui(stato)) or lavoro_pc._CODICE.search(chiesto) or not (_nel_browser(stato) or sul_web(chiesto)):
        return ""
    stato["solo_codice"] = True
    return _CODICE.format(chiesto=_detto(stato))


# ucicinemas.it non l'ha fatto entrare, ha cercato una volta altrove, e all'utente e' arrivato solo «a che città ti riferisci?»: ne' una parola sul sito, ne' un film (28/12/2026, con un'AI vera).
_DEL_MURO = re.compile(r"\bnon (?:mi |ci )?(?:(?:fa|lascia|ha fatto|ha lasciato|permette|consente) (?:di )?(?:entrare|leggere|aprire|vedere)|si apre|risponde|funziona|(?:e|era) (?:raggiungibil|accessibil|disponibil)\w+)|\b(?:blocc|rifiut|imped|negat)\w*|\b(?:blocked|denied|refus\w+|unreachable|not (?:letting|reachable|accessible|available))\b", _I)
_SOLO_LA_DOMANDA = ("(Controllo automatico di Jack, non dell'utente) L'utente vede solo questa risposta, e qui c'e' soltanto una domanda: non sa che {sito} non ti ha fatto entrare, e di quello che voleva («{chiesto}») non ha visto niente. "
                    "Prima di chiedergli qualcosa cerca ancora, adesso, quello che si puo' sapere senza di lui: ricerca_web {cosa} (con parole diverse da quelle gia' usate, anche senza il nome del sito), e leggi con leggi_pagina_web la pagina buona. Poi rispondi con tre cose: in una riga che {sito} non ti ha "
                    "fatto entrare, quello che hai trovato, coi nomi e da dove viene, e per ultima la domanda.")


def _domanda_e_basta(stato: dict, risposta) -> str:
    """Il sito che voleva l'utente non fa entrare Jack, e la risposta e' solo una domanda: una volta, si cerca quello che si puo' sapere senza chiederlo a lui."""
    if not isinstance(risposta, str) or stato.get("domanda_e_basta") or not _muri(stato) or not _vale(stato) or not _cerca_e_basta(stato) or _voci(stato.get("bozza")) or "ricerca_web" not in str(stato.get("nomi_attivi") or ""):
        return ""
    detta = risposta.split("```scelta")[0]
    if len(detta) > 450 or len(_voci(detta)) > 1 or not _CHIEDE_LUI.search(risposta) or _DEL_MURO.search(_liscio(detta)):
        return ""
    stato["domanda_e_basta"], sito = True, sorted(_muri(stato))[0]
    return _SOLO_LA_DOMANDA.format(sito=sito, chiesto=_detto(stato), cosa=json.dumps({"query": parole_da_cercare(le_sue_parole(stato), sito)}, ensure_ascii=False))


def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per farlo adesso, "" se va bene cosi'."""
    if nota := _incantata(stato, risposta) or _solo_codice(stato, risposta) or da_leggere(stato, risposta) or _da_compilare(stato, risposta) or _cerca_lui(stato, risposta) or _domanda_e_basta(stato, risposta) or _prima_cerca(stato, risposta):
        return nota
    if not isinstance(risposta, str) or stato.get("lo_fa_jack", 0) >= VOLTE or not _vale(stato) or _aspetta_lui(stato) or not (frasi := lasciate(stato, risposta)):
        return ""
    stato["lo_fa_jack"] = stato.get("lo_fa_jack", 0) + 1
    tieni(stato, risposta)
    frase, fai = next(((f, x) for f in frasi if (x := _pulsante(stato, f) or _sito(stato, f))), (frasi[0], None))   # quella che dice gia' dove andare
    if (not fai or _a_memoria(stato, fai)) and _cerca_e_basta(stato) and not _nel_browser(stato) and not stato.get("cercato_sul_web") and (cosa := parole_da_cercare(le_sue_parole(stato))):   # vuole sapere una cosa, e nessuno ha detto dove sta
        stato["cercato_sul_web"], fai = True, ("pc_browser_apri", {"url": cosa, "mano": 1, "spiegazione": "Cerco sul web…"})
    if fai:
        come = f"Fallo adesso: {_da_fare(stato, *fai)}."
    elif _muri(stato):
        come = f"{' e '.join(sorted(_muri(stato)))} non ti fa entrare: cerca la stessa cosa altrove adesso, con ricerca_web o aprendo un altro sito con pc_browser_apri."
    elif mano := _davanti(stato)[0]:
        come = f"Fallo adesso nella pagina aperta, mano {mano}: pc_browser_clicca, pc_browser_scrivi, pc_browser_leggi."
    elif url := _era_su(stato):
        come = f"Fallo adesso: {_da_fare(stato, 'pc_browser_apri', {'url': url, 'mano': 1, 'spiegazione': 'Riapro la pagina'})}."
    else:
        come = "Comincia adesso: apri il sito con pc_browser_apri e lavora li' dentro con pc_browser_clicca, pc_browser_scrivi e pc_browser_leggi."
    return _NOTA.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], come=come, chiesto=_detto(stato))


# ------------------------------------------------------------------ «guidami a…»: con un PC si fa nel browser di Jack

_GUIDAMI = re.compile(r"\b(?:guid(?:ami|aci|armi)|accompagn(?:ami|aci|armi)|aiut(?:ami|aci|armi) a|fammi vedere come|mostrami come|dammi una mano a|portami (?:a|alla|al|sul)|guide me|walk me through|help me|show me how to|guiame|ayudame a|guide-moi|aide-moi a|hilf mir|fuhre? mich|"
                      r"me guie|me ajud[ae] a)\b", _I)
_COSE_DEL_WEB = re.compile(
    r"\btren[oi]\b|\bvol[oi]\b|\baere[oi]\b|\btraghett[oi]\b|\bpullman\b|\bautobus\b|\bhotel\b|\balbergh?[oi]\b|\bb ?& ?b\b|\b(?:in affitto|affittare|noleggi\w+)\b|\bbigliett[oi]\b|\bconcert[oi]\b|\bcinema\b|\bfilm\b|\bmuseo?\b|\bpassaporto\b|\bpatente\b|\bcarta d'identita\b|\bspid\b|"
    r"\bisee\b|\bbollo\b|\bmult[ae]\b|\bbollett[ae]\b|\babbonament\w+|\baccount\b|\biscri(?:ver|zion)\w+|\bregistrar\w+|\bdisdi\w+|\bdisdett\w+|\bdisiscri\w+|\brimbors\w+|\breso\b|\bspedizion\w+|\bpacco\b|\bprenota\w*|\bcomprar\w*|\bacquistar\w*|\bordinar\w* (?:un|una|il|la|le|i|da|su|dei|delle)\b|\boffert[ae]\b|"
    r"\bprezz[oi]\b|\bquanto costa\w*|\borari[o]?\b|\bmeteo\b|\bprevisioni\b|\bannunci[o]?\b|\busat[oaie]\b|\bconcors[oi]\b|\bbando\b|\bnumero di telefono\b|\brecension\w+|\bsul sito\b|\bnel sito\b|\bonline\b|\bflight\w*|\btrain\w*|\bticket\w*|\bbook a\b|\bsubscription\b|\bvuelo\w*|\bbillet\w*|\bentradas\b|\bflug\w*|\bzug\b|\bpassagem\b", _I)


_SI_SCRIVE = re.compile(r"\b(?:scriver\w*|scrivi|preparar\w*|buttar\w* giu|write|draft|redact\w*|redig\w*)\s+(?:\w+\s+){0,2}(?:disdett\w+|letter\w+|mail|email|e-mail|reclam\w+|ricors\w+|raccomandat\w+|pec|curriculum|cv|tesin\w+|tem[ai]|discors\w+|messaggi\w*|testo|relazion\w+)\b", _I)
_FAMMI_VEDERE = re.compile(r"\b(?:fammi vedere|mostrami|voglio vedere|vorrei vedere|show me|let me see)\b", _I)


def sul_web(testo) -> bool:
    """«Guidami a trovare un treno per domani», «fammi vedere quanto costa Spotify»: un lavoro da fare nel browser. «Guidami a fare il pane» no, e nemmeno chi vuole sapere dove cliccare."""
    if not isinstance(testo, str) or not testo.strip() or len(testo) > 1500 or guida.fa_da_se(testo) or lavoro_pc._CODICE.search(testo):
        return False
    from . import cerca_bene   # qui, perche' anche lui usa questo
    if cerca_bene._SI_COSTRUISCE.search(testo) or _SI_SCRIVE.search(t := _liscio(testo)):   # «guidami a scrivere una funzione che trova un treno», «…a scrivere la disdetta»: si scrive, non si naviga
        return False
    if _FAMMI_VEDERE.search(t) and da_guardare(testo):
        return True
    return bool(_GUIDAMI.search(t)) and bool(_COSE_DEL_WEB.search(t) or lavoro_pc._INDIRIZZO.search(testo) or re.search(lavoro_pc._SITI, t, _I) or guida_strade.sito(testo))


def da_guardare(testo) -> str:
    """«Fammi vedere quanto costa un abbonamento a Spotify»: una cosa che vedono tutti, nel sito di chi la vende. L'indirizzo da aprire; "" = non si sa, o e' una cosa sua («il mio abbonamento»)."""
    if not isinstance(testo, str) or not 5 < len(testo) <= 400 or lavoro_pc._BROWSER_SUO.search(testo) or lavoro_pc._CODICE.search(testo) or not (s := guida_strade.sito(testo)):
        return ""
    resto = f"{testo[:s[2][0]]} {testo[s[2][1]:]}"
    if not lavoro_pc._LO_VEDE_CHIUNQUE.search(resto) or lavoro_pc._E_ROBA_SUA.search(resto) or lavoro_pc._ANCHE_SUL_PC.search(resto) or s[0] in guida_strade._ANCHE_COSE and not re.match(r"(?i)\s*(?:su|sul|da)\b", testo[s[2][0]:]):
        return ""   # «quanto costa la PlayStation 5»: e' la marca di una cosa, non il sito dove andare
    from . import cerca_bene   # qui, perche' anche lui usa questo
    return cerca_bene.diretto(testo, s[1]) or guida_strade.casa_giusta(s[1], "vedere i prezzi")


_VAI_SUL_SITO = re.compile(r"\b(?:vai|andare|entra|entrare|guarda|guardare|cerca|cercare|controlla|leggi|trova|go|look|check|find)\b[^.!?\n]{0,20}?\b(?:sul|nel|al|dal|il|on the|the|to the)\s+(?:sito|website|site)\b", _I)


def in_rete(testo) -> bool:
    """Il lavoro si fa tutto nel browser: lo schermo e i programmi dell'utente non c'entrano."""
    from . import cerca_bene
    return bool(isinstance(testo, str) and testo.strip() and not lavoro_pc._ANCHE_SUL_PC.search(testo) and (sul_web(testo) or _VAI_SUL_SITO.search(testo[:600]) or cerca_bene.da_dove(testo) or da_guardare(testo)))


# ------------------------------------------------------------------ un sito che non lascia entrare Jack

_NON_ENTRA = re.compile(r"(?i)attention required! \| cloudflare|sorry, you have been blocked|you have been blocked|just a moment\.\.\.|access denied|accesso negato|pardon our interruption|request unsuccessful|TOCCA ALL'UTENTE: il sito chiede una verifica|"
                        r"\(il sito risponde con un errore \((?:401|403|429)\b")
_CERCA_ALTROVE = ("\n(QUESTO SITO NON TI FA ENTRARE, e con un altro suo indirizzo non cambia. {altrove} All'utente non dire di aprirlo lui o di riprovare piu' tardi finche' non hai cercato altrove: se trovi la risposta in un altro sito "
                  "va bene lo stesso, e di' da dove viene.)")


_NON_SI_APRE = ("\n(Questa pagina non si apre, o non e' sicura: Jack l'avviso non lo salta, e ricliccare lo stesso link non cambia niente. Vai da un'altra parte adesso: un altro risultato della ricerca, o la pagina iniziale dello "
                "stesso sito con pc_browser_apri.)")


def _casa(url) -> str:
    return re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", str(url or "")).split("/")[0].split(":")[0].lower()


def _muri(stato: dict) -> set[str]:
    return set(stato.get("muri") or ())


def muro(stato: dict, nome: str, esito) -> str:
    """Quello che ha risposto il browser: se il sito non lo fa entrare se lo segna, e all'AI si dice di cercare altrove. Le altre risposte restano com'erano."""
    if nome in ("pc_browser_apri", "pc_browser_clicca") and isinstance(esito, str) and "(chrome-error://" in esito[:400]:   # «La connessione non e' privata»: l'AI ha cliccato lo stesso link otto volte (28/12/2026)
        return esito[:900] + _NON_SI_APRE
    if nome not in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_elementi", "pc_browser_leggi") or not isinstance(esito, str) or not (m := _NON_ENTRA.search(esito[:3000])):
        return esito
    dove = re.search(r"\(https?://([^/\s)]+)", esito)
    if not dove or not (casa := _casa(dove[1])):
        return esito
    if "TOCCA ALL'UTENTE" in m[0] and not _cerca_e_basta(stato):   # qui serve proprio questo sito: la verifica la fa l'utente
        return esito
    nuovo = casa not in _muri(stato)
    stato.setdefault("muri", []).append(casa) if nuovo else None
    cosa = parole_da_cercare(le_sue_parole(stato), casa)
    from . import cerca_bene   # qui: lui usa gia' questo file
    if _cerca_e_basta(stato) and (altro := cerca_bene.altrove(stato.get("ricerca_intera") or le_sue_parole(stato), [*_muri(stato), *(stato.get("diretti") or ())])):
        stato["dritto_pronto"], stato["chiuso_adesso"] = altro, casa   # la apre l'app adesso (cerca_bene.altrove_subito); se non puo', quando la apre l'AI si legge tutta
        return esito[:900 if nuovo else 400] + _CERCA_ALTROVE.format(altrove=f"La stessa ricerca, gia' coi filtri, e' in un altro sito. Aprila adesso: pc_browser_apri {json.dumps({'url': altro}, ensure_ascii=False)}.")
    return esito[:900 if nuovo else 400] + _CERCA_ALTROVE.format(altrove=f"Cerca la stessa cosa altrove adesso: ricerca_web {json.dumps({'query': cosa}, ensure_ascii=False)}, o pc_browser_apri con quelle parole al posto dell'indirizzo, e poi il primo sito che lo dice.")


_VUOLE_UNA_RISPOSTA = re.compile(r"\b(?:dimmi|dirmi|dimmelo|vedere|vedi|guarda\w*|sapere|scopri\w*|trova\w*|cerca\w*|legg\w+|quant[oaie]|qual[ei]|che|quando|a che ora|dove|orari[o]?|prezz[oi]|cost[aoi]\w*|tell me|find|see|check|how much|what|when|show|dime|busca|dis-moi|cherche|sag mir|finde|diga|procure)\b", _I)
_DEVE_ESSERE_LI = re.compile(r"\b(?:prenot|compr|acquist|disdi|cancell|elimin|iscriv|registr|cambi|modific|paga|ordin|accedi|entra|attiv|disattiv|impost|pubblic|mand|invi|book|buy|cancel|delete|change|sign|order)\w*", _I)


def _cerca_e_basta(stato: dict) -> bool:
    """Vuole sapere una cosa (che film danno, quanto costa), e un altro sito va bene lo stesso. Prenotare o disdire si fa solo li'."""
    chiesto = _scelto_da_lui(stato)
    return bool(_VUOLE_UNA_RISPOSTA.search(chiesto)) and not _DEVE_ESSERE_LI.search(chiesto)


_DI_CONTORNO = re.compile(r"^\W*(?:(?:ciao|jack|ehi|per favore|ok|senti|e|ora|adesso)\W+){0,3}(?:(?:guidami|accompagnami|aiutami|portami|vai|apri|entra|cerca|trova|trovami|cercami|guarda|fammi vedere|dimmi|mi dici|puoi|vorrei|voglio|sapere|vedere|trovare|cercare|guardare|un attimo|su|sul|a|di|il|la|sito|e)\b[\s,:]*){0,8}", _I)


_SOLO_NOMI = re.compile(r"[\W_]*(?:(?:ricerca_web|ricerca_approfondita|leggi_pagina_web|altri_strumenti|query|url|pc_[a-z_]+)[\W_]*)*", _I)


def non_sono_parole(cercato) -> bool:
    """«["ricerca_web"]», o niente: l'AI ha sbagliato a scrivere che cosa cercare, e Jack cercava quello (28/12/2026)."""
    return bool(_SOLO_NOMI.fullmatch(str(cercato or "")[:300]))


def parole_da_cercare(chiesto, casa: str = "") -> str:
    """«Guidami a vedere che film danno stasera su ucicinemas.it» -> «che film danno stasera ucicinemas»."""
    t = " ".join(str(chiesto or "").split())[:300]
    t = re.sub(r"(?i)\b(?:su|sul|dal|nel|on|en|sur|auf)\s+(?=" + lavoro_pc._INDIRIZZO.pattern.replace("(?i)", "") + ")", " ", t)
    nome = casa.split(".")[-2] if casa.count(".") else casa
    t = re.sub(r"(?i)\b(?:e\s+|poi\s+)?(?:dimmi|fammi sapere|mi dici|tell me|dime|dis-moi|sag mir)\b", " ", lavoro_pc._INDIRIZZO.sub(f" {nome} " if nome else " ", t))
    senza = _DI_CONTORNO.sub("", t, count=1).strip(" ,.;:?!") or t
    return " ".join(senza.split())[:120]


def gia_murato(stato: dict, nome: str, argomenti: dict) -> str:
    """Il terzo indirizzo di un sito che non l'ha fatto entrare due volte: non si apre. "" = si va."""
    casa = _casa(argomenti.get("url") or argomenti.get("cosa")) if nome in ("pc_browser_apri", "pc_apri") else ""
    if not casa or casa not in _muri(stato):
        return ""
    stato.setdefault("muri_volte", {})[casa] = volte = stato.get("muri_volte", {}).get(casa, 0) + 1
    if volte < 2:
        return ""
    return f"NON APERTO: {casa} non ti fa entrare, e non cambia con un altro indirizzo." + _CERCA_ALTROVE.format(altrove=f"Cerca adesso altrove: ricerca_web {json.dumps({'query': parole_da_cercare(le_sue_parole(stato), casa)}, ensure_ascii=False)}.")
