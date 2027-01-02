"""Sul PC si fa quello che l'utente ha chiesto, e non altro (24/12/2026).

Provando Jack con un'AI vera, i lavori andati storti avevano quasi tutti in mezzo un gesto che nessuno aveva chiesto:
- «rinomina le foto»: ha provato a farne uno zip, poi ha spostato la cartella dentro un'altra e non ha piu' trovato le foto;
- «salva la lista sul desktop»: ha creato una cartella nuova e l'ha messa li' dentro;
- «trova il contratto, aprilo e dimmi quando scade»: l'ha trovato e aperto, poi ha provato a stamparlo;
- «dal gestionale esporta l'elenco delle fatture»: il file l'ha scritto lui, col titolo e basta, e ha risposto «salvato»;
- «apri Photoshop», che su quel PC non c'era: ha aperto altri due programmi, ha provato a stampare la foto e ha cambiato il tema del computer.
Un'AI piccola tira a indovinare; il codice la richiesta ce l'ha davanti. Qui si riconosce il gesto che non c'entra: non si fa, e si dice qual e' quello giusto, gia' pronto.

Vale solo quando la richiesta e' in una lingua che qui si riconosce: se no «non ne ha parlato» non si puo' dire, e si fa come sempre. Solo regole, niente AI e niente PC."""
from __future__ import annotations

import json
import re

from . import da_lasciare, lavoro_pc, nella_cartella, per_favore, per_intero, quale_fatto, voce
from .quale_riga import liscio as _liscio

_I = re.IGNORECASE


# Come si parla a Jack: «Nella cartella Foto vacanze rinomina tutte le foto» e' italiano anche senza un «che» o un «di». Niente «alla», «dal», «un»: sono parole anche svedesi, rumene…
_ITALIANO = re.compile(r"\b(?:(?:trov|cerc|mostr|elenc|consigli)(?:ami|aci|amene)|nell[aeo]|negli|nei|sull[aeo]|sugli|sul|dall[aeo]|dagli|dell[aeo]|degli|agli|allo|tutt[eio]|così|cosi'|quest[aeio]|quell[aeo]|apri|aprimi|chiudi|metti|mettimi|scrivi|"
                       r"salva|dimmi|dammi|fammi|cerca|trova|rinomina|sposta|stampa|guarda|leggi|(?:nell|dell|all|sull|dall)['’]|riporta|compila|aggiorna|aggiungi|correggi|togli|controlla|riempi|segna|unisci|traduci|quant[aeio])\b|"
                       # corta corta: «stampami la lettera», «numera le foto», «cambia lo sfondo», «converti in pdf»
                       r"^\W*(?:(?:jack|ciao|ok|allora|senti|per favore)\W{1,3})?[^\W\d_]{2,12}(?:[ai]|[ai]mi|[ai]me[ln][aeio]|il[aoie]|al[aoie]|il[oi])\s+(?:i|gli|lo|la|le|un|una|uno|in|l['’]|quest\w|quell\w)\b", _I)


# Quando uno zip puo' servire anche senza dirlo: per mandare, scaricare, tenere da parte o far pesare meno.
_ARRIVATI = re.compile(r"\b(?:h[ao]|hanno|avete|sono|sia\w{0,2}|[eè]) (?:\w{1,12} ){0,2}?(?:stat[oaie] )?(?:mandat|inviat|spedit|scaricat|consegnat|condivis|archiviat|inoltrat)[oaie]\b", _I)   # «mi hanno mandato i resoconti» non vuole mandare niente
_PER_LO_ZIP = re.compile(r"\bmand|\binvi[aoi]|\binoltr|\bspedi|\bconsegn|\bcondivid|\bscaric|\bbackup|\bback ?up|\bcopia di sicurezza|\barchivi|\brimpicciol|\bridu[cr]|\balleger|\bpes[aoi]\b|\bpesant|\btroppo grand|\b\d+ ?[mg]b\b|\bspazio\b|"
                         r"\bimpacchett|\bpacchett|\bpi[uù]\s+(?:piccol|legger)|\bda\s+(?:dare|portare)\b|\bcommercialist|\bbundle|\bpack\b|\bpack(?:age|e|en)\b|\bempaquet|\bsend|\bshare|\bupload|\bdownload|\bschick|\bteil|\bhochlad|\benv[ií][ao]|\benvo[iy]|\bcompart|\bpartag|\bsicher|\brespaldo|\bsauvegard|\bc[oó]pia de seguran", _I)
# «Mettimi le foto in un file solo»: e' uno zip anche senza dirlo. «Unisci i PDF in un file solo» no.
_IN_UN_FILE = re.compile(r"\b(?:unico|solo|singolo|one|single)\s+(?:file|archivi|archive|pacchett)|\bfile\s+(?:unico|solo)\b|\btutt[ieo]\s+(?:\w+\s+){0,4}?in\s+un\s+file\b|\bin\s+eine\s+datei|\bun\s+(?:solo|[uú]nico)\s+arch|\bun\s+seul\s+fichier|\bs[oó]\s+arquivo", _I)
_FA_UN_DOCUMENTO = re.compile(r"\bunis|\bunir|\bunit[aeio]\b|\bfond[ie]|\battacc|\bcombin|\bmerg|\bjoin|\bpdf\b|\bzusammenf|\bfusion|\bjunt|\bword\b|\bexcel\b|\bfogli[oa]?\b", _I)
# Una cartella nuova: «crea una cartella», «in una cartella a parte», «una cartella per ogni anno». «Nella cartella Gita ci sono…» parla di quella che c'e'.
_CARTELLE_NUOVE = re.compile(r"\b(?:il|un)\s+posto\s+(?:per|dove)\b|\buno\s+spazio\s+(?:per|dove)\b|\bset\s+up\s+(?:\w+\s+){0,3}folders?\b|\bfolders?\s+(?:for|by|per)\s|\bsotto-?cartell|\bsub-?(?:folder|director)|\bunterordner|\bsubcarpet|\bsous-dossier|\b(?:un['’]?a?|delle|altr[ae]|nuov[ae]|pi[uù]|due|tre|quattro|cinque|sei|\d+|ogni|ciascuna|a|an|another|new|separate|ein(?:en?|em)?|neuen?|un|une|nouveau|una|nueva|uma|nova) "
                             r"(?:\w+ )?(?:cartell|director|folder|ordner|verzeichnis|dossier|r[ée]pertoire|carpet|pasta)|\b(?:cartell|director|folder|ordner|dossier|carpet|pasta)\w* (?:nuov|a parte|separat|apposta|divers|che si chiam|chiamat|di nome|dedicat|distint|per |called|named|namens|nomm|llamad|chamad)|"
                             r"\b(?:crea|fa(?:i|mmi|nne|rmi)?|prepara|make|create|erstell|anleg|cr[ée]e|cria)\w* [^.!?\n]{0,30}(?:cartell|director|folder|ordner|verzeichnis|dossier|carpet|pasta)", _I)


# Una firma per le mail e un organigramma finivano in una pagina online coi nomi e il telefono, e nessuno l'aveva chiesto (AI vera, 31/12/2026).
_ONLINE = re.compile(r"\b(?:app|applicazion\w+|sit[oi]|pagin\w+|web|link|on-?line|internet|html|gioc\w+|quiz|sondaggi\w*|invit\w+|volantin\w+|calcolator\w+|calcolatric\w+|cronometr\w+|pubblic\w+|condivid\w+|landing|blog|negozio|portfolio|interattiv\w+|telefono di chi|qr|site|page|game|website|webseite|seite|spiel|p[aá]gina|juego|jeu|jogo)\b", _I)
_DI_CARTA = re.compile(r"\b(?:firma|organigramm\w+|alber[oi] genealogic\w+|gantt|diagramm\w+|schem[ai]|mapp[ae] (?:concettual\w+|mental\w+)|attestat\w+|letter[ae]|curriculum|cv|segnapost\w+|biglietti? da visita|tabell\w+|ricevut\w+|contratt\w+|preventiv\w+)\b", _I)
_DATI_SUOI = re.compile(r"[\w.+-]+@[\w-]+\.\w{2,}|(?<!\d)(?:\+39 ?)?3\d{2}[ .]?\d{6,7}(?!\d)|(?<!\d)3\d{2}[ .]\d{3}[ .]\d{3,4}(?!\d)")


def online(argomenti: dict, chiesto: str) -> str:
    """Perche' questa pagina non si mette su internet. "" = l'ha chiesta, o non si puo' dire."""
    if argomenti.get("id") or not isinstance(chiesto, str) or not chiesto.strip() or _ONLINE.search(chiesto):
        return ""
    if not (_DI_CARTA.search(chiesto) or _ITALIANO.search(chiesto) and _DATI_SUOI.search(chiesto) and _DATI_SUOI.search(str(argomenti.get("html") or ""))):
        return ""
    return ("NON FATTO, la pagina non è online: l'utente non ha chiesto una pagina su internet, e lì la vedrebbe chiunque abbia il link. Dagli il risultato qui in chat: un testo pronto da copiare in un blocco ```testo, "
            "un disegno con disegna_schema (organigramma, albero, mappa, Gantt) o un file con crea_file. Non parlare di pagine online.")


def _nome_nuovo(argomenti: dict) -> str:
    file = argomenti.get("file")
    dove = str(argomenti.get("cartella") or argomenti.get("in") or (file if isinstance(file, str) else next((str(x) for x in file or []), "")) or "")
    return next((x for x in reversed(re.split(r"[\\/]+", dove.strip())) if x), "")


# «Metti le fatture nei Documenti», e nasce Documenti/Archivio: un nome cosi' lo sceglie chi non sa dove mettere, e l'utente poi non le trova (27/12/2026)
_NOME_QUALUNQUE = frozenset("archivio archive varie vari altro altri other misc nuova new cartella folder organizzati organized ordinati sistemati temp backup".split())


def _cartella_mai_detta(argomenti: dict, chiesto: str) -> str:
    """Il nome di una cartella nuova che nella richiesta non c'e'. "" = l'ha chiesta, o l'ha nominata."""
    qualunque = (n := re.findall(r"\w+", _nome_nuovo(argomenti).lower())) and set(n) <= _NOME_QUALUNQUE and not _CARTELLE_NUOVE.search(chiesto) and not _RAGGRUPPA.search(chiesto) and not re.search(r"(?i)\b(?:resto|altr[oiae]|rest|others?|decidi|scegli|vedi|pensaci|fai tu|dove vuoi|decide|choose)\b", chiesto)
    if qualunque:
        return "" if set(n) & set(re.findall(r"\w+", chiesto.lower())) else _nome_nuovo(argomenti)
    if _CARTELLE_NUOVE.search(chiesto) or _RAGGRUPPA.search(chiesto) or lavoro_pc._SPOSTA.search(chiesto) or _COPIA.search(chiesto):
        return ""
    nome = _nome_nuovo(argomenti)
    parole = re.findall(r"\w{3,}", nome.lower())
    return nome if parole and not any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", chiesto.lower()) for p in parole) else ""


def si_capisce(chiesto) -> bool:
    """La richiesta e' in una lingua di cui qui si conoscono le parole?"""
    return isinstance(chiesto, str) and (bool(quale_fatto._ITALIANO.search(chiesto) or _ITALIANO.search(chiesto)) or voce.lingua_certa(chiesto) in ("en", "es", "fr", "de", "pt"))


# ------------------------------------------------------------------ le immagini
# «A che ora c'e' Avengers stasera a Milano Bicocca, e quanto costa?»: insieme agli orari giusti l'AI ha fatto disegnare un negozio di palloni, mostrato nella chat e contato fra le foto del suo piano (30/12/2026).

_UNA_FIGURA = re.compile(r"\bfoto|\bphoto|imm?agin|\bimage|\bpic(?:ture|s)?\b|\bbild|disegn|\bdraw|\bdibuj|\bdessin|\bdesenh|\bzeichn|dipin|\bpaint|\bpint[aeou]|ritratt|portrait|retrat|illustra|\blogh?[io]s?\b|sfond[oi]|wallpaper|background|copertin|"
                         r"\bcovers?\b|\bmemes?\b|locandin|volantin|\bflyer|\bposter|manifest[oi]\b|avatar|\bvideo|\bclip|filmat[oi]|\banima[tz]|\bicon[aei]|\bbanner|grafic|graphic|\bschizz|\bsketch|fumett|cartoon|\bcomic|\banime\b|bozzett|\brender|"
                         r"\binvit[oi]\b|cartolin|postcard|adesiv|sticker|\bemoji|tatuagg|tattoo|mockup|visual|\bschem[ai]\b|\bmapp[ae]\b|\bcolor|figur[ae]\b|\bstil[ei]\b|(?:che|quale) aspetto|com['’]\s?(?:è|e'|era) fatt|look(?:s|ed)? like|"
                         r"\bmostra(?:mi|ci|re|rmi)?\b|\bfa(?:mmi|cci|rmi) vedere|\bshow\b|\bimmagina|\bimagine\b|midjourney|dall.?e\b", _I)
_NE_FA_UNA = re.compile(r"\b(?:cre[ai]\w{0,6}|fa(?:i|mmi|re|cci|rmi|cciamo)|costrui\w{1,6}|realizz\w{1,6}|prepar\w{1,6}|progett\w{1,6}|svilupp\w{1,6}|programm\w{1,6}|invent\w{1,6}|scriv\w{1,6}|make|create|build|design|write)\b[^.?!\n]{0,60}\b"
                        r"(?:sit[oi]\b|pagin|\bapp\b|gioc|presentazion|slide|\bpost\b|stori[ae]|raccont|favol|fiab|libr[oi]|men[uù]|bigliett|cartell[oi]n|opuscol|brochure|website|page|game|story|book|card)|\b(?:instagram|tiktok|pinterest|canva)\b", _I)
NIENTE_IMMAGINI = ("Nessuna immagine creata: l'utente non l'ha chiesta, e gli avrebbe consumato una foto del suo piano. Rispondi adesso alla sua richiesta, a parole, con quello che hai già letto o fatto, e senza parlare di immagini.")


def immagine_di_troppo(stato: dict) -> bool:
    """L'AI vuole disegnare, e nessuno ha parlato di figure? Solo dove si e' sicuri: una domanda la cui risposta sta sul web, o un lavoro sul suo PC. Nel dubbio («un drago rosso sopra Roma») si disegna."""
    from . import due_parole, mai_cercato   # solo qui: quello importa mezzo Jack
    chiesto = str(stato.get("richiesta_intera") or stato.get("parole_sue") or stato.get("chiesto") or "")
    chiesto = due_parole.per_intero(chiesto) or chiesto   # «ristoranti pesce Lecce» detto per intero: senza articoli non si capiva in che lingua era, e un disegno s'e' preso il posto dell'elenco (31/12/2026)
    if not chiesto.strip() or not si_capisce(chiesto) or stato.get("con_foto") or stato.get("con_allegati"):
        return False
    if any(_UNA_FIGURA.search(str(t or "")[:20_000]) for t in (chiesto, *(t for _chi, t in stato.get("detti_prima") or ()))) or _NE_FA_UNA.search(chiesto):
        return False
    return bool(stato.get("sul_pc") or stato.get("letto_web") or mai_cercato.dal_web(stato))


def solo_figure(stato: dict, msg: dict) -> bool:
    """Ha gia' scritto la risposta, e insieme chiama soltanto un'immagine che nessuno ha chiesto: quella e' la risposta."""
    chiamate, testo = msg.get("tool_calls") or [], str(msg.get("content") or "").strip()
    return bool(chiamate and len(testo) >= 60 and all(str((c.get("function") or {}).get("name") or "") in ("genera_immagine", "genera_video") for c in chiamate)
                and not _UNA_FIGURA.search(testo[-400:]) and immagine_di_troppo(stato))


# ------------------------------------------------------------------ i file

_RINOMINA = re.compile(r"\brinomin|\brenam|\bumbenenn|\brenomm|\brenombr|\brenome", _I)
_COPIA = re.compile(r"\bcopi(?:a|are|ami|al[aoie])\b|\bduplic|\bcopy\b|\bcopier\b|\bcopie[sz]?\b|\bcopiar?\b|\bkopier", _I)
_ESCE_DA_UN_PROGRAMMA = re.compile(r"\besport|\bsalva|\bexport|\bsave\b|\benregistr|\bspeicher|\bguardar?\b", _I)
_ESPORTA = re.compile(r"\besport(?:a|are|ami|armi|al[oaie]|arl[oaie]|amel[oaie]|azione|i|ino)\b|\bexport(?:a|al[oa]|ar|er|e[sz]?|ier\w{0,6})?\b", _I)
_DETTATO = re.compile(r"\bscriv|\bscritt|\bannot|\briassu|\btrascri|\bwrit|\bschreib|\b[ée]cri(?:s|t|re|vez)?\b|\bescrib|\bescrev|\bescrit[oa]s?\b|\bcon dentro\b|\bquest[ao] (?:chat|conversazion|rispost|test|tabell|list|elenc)|\bthis (?:chat|conversation|answer|text|table|list)", _I)
_CARTELLA = re.compile(r"cartell|director|\bfolder|\bordner|\bcarpet|\bdossier|\bpastas?\b|\bverzeichnis", _I)
_RAGGRUPPA = re.compile(r"\briordin|\bordin[ae]\b|\bin ordine|\bsistem|\borganizz|\barchivi|\braccogli|\braggrupp|\bsepar|\bdivid|\bsmist|\bpuli|\briunisc|\bsort|\borgani[sz]|\btidy|\bgroup|\bclean|"
                        r"\bgather|\borden|\bagrup|\bjunt|\brang|\btrie|\bregroup|\bräum|\bordne|\bgruppier|\barrum", _I)


_PARLA_DI_FILE = re.compile(_CARTELLA.pattern + "|" + _RINOMINA.pattern + "|" + _COPIA.pattern + "|" + _ESCE_DA_UN_PROGRAMMA.pattern + r"|\bfile|\bdocument|\bfoto|\bphoto|\bimmagin|\bimage|\bpicture|"
                            r"\bpdf\b|\bzip\b|download|scaric|desktop|scrivania|\bmett|\bcre[ao]|\bcreat|\bmake\b|\bnuov[ao] (?:progett|sito|app)|progett|project|\bsit[oi]\b|\bcodic|\bcode\b|datei|\bbild|fichier|"
                            r"archivo|ficheiro|arquiv|\bimag|backup|\bdisco|chiavetta|\busb\b", _I)


_DA_UN_PROGRAMMA = re.compile(r"\b(?:dal|dallo|dalla|dall'|da|from|aus|vom|von|depuis|du|desde|del|do|da)\s*(?:(?:il|la|the|mio|mia|my|programma|app|sito|dem|der|el|le|nostro|nostra|our)\s+){0,3}(?:" + lavoro_pc._PROGRAMMI +
                              r"|gestional\w*|programm\w*|contabilit\w*|magazzin\w*|registro|agenda|rubrica|software|app\b|sito|banca|excel|foglio)", _I)


# «Mettili nel catalogo, è il programma che ho aperto. Quelli nuovi stanno nello scaffale D»: e sul Desktop nasceva una cartella «Scaffale D» (AI vera, 27/12/2026)
_IN_UN_PROGRAMMA = re.compile(r"\b(?:nel|nello|nella|nell['’]|sul|al|in|into|to the|im|in das|dans|en el|en la|no|na)\s{0,2}(?:(?:il|la|the|mio|mia|my|nostro|nostra|our|suo|sua)\s+){0,2}(?:programma|gestionale|catalogo|registro|agenda|rubrica|anagrafica|software|database|catalog(?:ue)?|register)\b|"
                              r"\b(?:programma|gestionale|app|software|program) (?:che )?(?:ho|c['’]è|che vedi|i have|is) (?:aperto|davanti|open)\b", _I)


_VUOLE_UN_FILE = re.compile(r"\b(?:file|word|excel|pdf|txt|csv|fogli[oa]|elenc\w*|list[ae]|riassun\w*|riepilog\w*|resocont\w*|report|appunt\w*|esport\w*|stamp\w*|scrivi\w*|prepara\w*|salva\w*|export\w*|sheet|write|print\w*|save|summary)\b", _I)


def in_serie(chiesto) -> str:
    """«… in Sardegna 1, Sardegna 2 e così via» -> «Sardegna {n}». "" = non ha detto cosi'."""
    m = re.search(r"(?P<n>[^\W\d_][^\n,;:«»\"“”]{0,60}?)[ _-]?1\b[^\n]{1,12}?(?P=n)(?P<s>[ _-]?)2\b", chiesto if isinstance(chiesto, str) else "")
    if not m:
        return ""
    nome = re.split(r"\b(?:in|come|a|as|to|en|nach|zu|como|para|comme|chiamandole|chiamandoli|con)\s+(?=\S+$|[^\s]+(?:\s[^\s]+){0,3}$)", m["n"])[-1].strip()
    return f"{nome}{m['s']}{{n}}" if nome else ""


def _dove(argomenti: dict) -> str:
    """La cartella di cui parlava la chiamata sbagliata: «Desktop» + «Foto vacanze» = «Desktop/Foto vacanze»."""
    file = argomenti.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    base = str(argomenti.get("cartella") or "").strip().rstrip("/\\")
    solo = file[0].strip().rstrip("/\\") if len(file) == 1 else ""
    if solo and not re.search(r"[*?]|\.\w{1,5}$", solo):
        return solo if not base or re.search(r"[\\/]", solo) else f"{base}/{solo}"
    return base


def gia_fatte(stato: dict) -> set[str]:
    """Le azioni sui file gia' riuscite in questa richiesta: «rinomina», «sposta»…"""
    from . import controllo_finale   # solo qui: si appoggia a estranei
    return {m[1] for n, x, e in (*(stato.get("fatti_prima") or ()), *(stato.get("fatti_pc") or ()))
            if n == "pc_file_cambia" and (m := re.search(r'"azione": "(\w+)"', str(x))) and controllo_finale._ha_cambiato(n, x, str(e))}


_DETTE = {"rinomina": "rinominati", "sposta": "spostati", "copia": "copiati", "stampa": "stampati"}


def invece(argomenti: dict, chiesto, fatte=()) -> str:
    """Quello che ha chiesto coi suoi file, detto come lo fa lo strumento. Un rifiuto che a chi voleva rinominare consiglia «sposta» fa fare la cosa sbagliata.
    fatte: quelle gia' riuscite. Coi sette file gia' numerati, «l'utente ha chiesto di RINOMINARE» li faceva rinominare un'altra volta (26/12/2026)."""
    testo, strade = chiesto if isinstance(chiesto, str) else "", []
    if gia := [d for k, d in _DETTE.items() if k in (fatte or ())]:
        strade.append(f"I file li hai gia' {' e '.join(gia)}: quella parte e' fatta, non rifarla. Vai avanti con quello che manca; se non manca niente, rispondi all'utente.")
        if len(gia) > 1 or not (lavoro_pc._SPOSTA.search(testo) or _COPIA.search(testo)):
            return " ".join(strade)
    if _RINOMINA.search(testo) and "rinomina" not in (fatte or ()):
        dove, serie = _dove(argomenti), in_serie(testo)
        strade.append("L'utente ha chiesto di RINOMINARE dei file, lasciandoli dove sono. Una chiamata sola: azione «rinomina»" + (f", «cartella»: «{dove}»" if dove else ", «cartella» = dove stanno adesso")
                      + ", «file»: [\"*\"] (tutti, o i loro nomi)" + (f", «nomi»: [\"{serie}\"] (li numera nell'ordine chiesto)." if serie else ", «nomi» = i nomi nuovi, o uno solo con {n} che li numera."))
    if (lavoro_pc._SPOSTA.search(testo) or _COPIA.search(testo)) and not {"sposta", "copia"} & set(fatte or ()):
        strade.append("Per mettere i file in una cartella: azione «sposta» (o «copia») con «in».")
    if lavoro_pc.da_stampare(testo):
        strade.append("Per stamparli: azione «stampa».")
    if lavoro_pc.da_aggiungere(testo):
        strade.append(come_si_aggiunge(argomenti))
    if in_che_formato(testo) or _PIU_PICCOLE.search(testo):
        strade.append(come_si_converte(argomenti, testo))
    if _ESPORTA.search(testo):
        strade.append(come_si_esporta(testo))
    elif _ESCE_DA_UN_PROGRAMMA.search(testo):
        strade.append("Se il file deve uscire da un programma («esporta», «salva con nome»), si fa in quel programma, non da qui.")
    return " ".join(strade)


def come_si_aggiunge(argomenti: dict) -> str:
    """Una riga in fondo a un file di testo: la chiamata gia' pronta. Un'AI vera ne faceva uno zip «per poterlo modificare», cinque volte di fila (24/12/2026)."""
    file = argomenti.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    dove = str(argomenti.get("cartella") or "").strip().rstrip("/\\")
    quale = "" if len(file) != 1 else file[0] if not dove or re.search(r"[\\/]", file[0]) else f"{dove}/{file[0]}"
    return (f"Per aggiungere qualcosa in fondo a un file di testo che c'e' gia': azione «scrivi», «file»: [{json.dumps(quale or 'Documenti/nome.txt', ensure_ascii=False)}], «in_fondo»: true, «testo» = "
            "soltanto le righe nuove. Il resto del file non si tocca.")


def come_si_esporta(chiesto: str, sito: bool = False) -> str:
    """I gesti per far uscire un file dal programma, col nome e la cartella che ha detto: tutti in una chiamata, gia' scritti."""
    if sito:
        return "Il file lo fa il sito: cerca nella pagina «Esporta» o «Scarica» (pc_browser_elementi con «cerca») e cliccalo."
    nome, dove = lavoro_pc.salva_come(chiesto), lavoro_pc.cartella_chiesta(chiesto)
    passi = [{"fai": "clicca", "nome": "File"}, {"fai": "clicca", "nome": "Esporta"}]
    if nome:   # detto a parole («nome «Desktop/fatture»») l'AI lo prendeva per il nome della casella (24/12/2026)
        passi += [{"fai": "scrivi", "nome": "Nome file", "testo": f"{dove}/{nome}" if dove else nome, "sostituisci": True}, {"fai": "clicca", "nome": "Salva"}]
    return ("Il file lo fa il programma, dal suo menu «File» o da un pulsante «Esporta»: pc_passi con dove = schermo e passi = " + json.dumps(passi, ensure_ascii=False) + "."
            + ("" if nome else f" Poi, nella finestra che si apre: {f'in {dove}' if dove else 'il nome'}, e «Salva»."))


def non_esportato(stato: dict, argomenti: dict, chiesto) -> str:
    """«Dal gestionale esporta l'elenco»: il file con tutte le righe lo fa il programma. Scritto a mano si inventa, o perde le righe che non si vedono. "" = si puo' scrivere.
    Chi ha gia' provato dal programma e adesso ricopia righe vere puo' farlo: certi programmi non esportano niente."""
    if not isinstance(chiesto, str) or not _ESPORTA.search(chiesto) or _DETTATO.search(chiesto):
        return ""
    visti = [k[0] for k in stato.get("elenchi_pc") or {} if k]
    if not visti and not _DA_UN_PROGRAMMA.search(chiesto):
        return ""   # «esporta i conti che abbiamo fatto»: quelli stanno nella chat
    righe = [r for r in str(argomenti.get("testo") or "").splitlines() if re.search(r"\w", r)]
    if stato.get("detto_come_si_esporta") and len(righe) >= 3:
        return ""
    stato["detto_come_si_esporta"] = True
    return "NON SCRITTO: l'utente vuole il file esportato dal programma, con tutte le righe; scritto da te sarebbe incompleto o inventato. " + come_si_esporta(
        chiesto, sito=bool(visti) and "schermo" not in visti)


# «Quanto devo farmi rimborsare? Ho segnato tutto in viaggi.txt»: e' una domanda, e quel file lo si legge soltanto (25/12/2026: ne aveva riscritto la prima riga).
_UNA_DOMANDA = re.compile(r"\?|^\W*(?:quant[oaie]|qual[ei]?|chi|che|cosa|dove|quando|come|perch[eé]|dimmi|mi dici|sai|how|what|which|who|where|when|why|tell me|cu[aá]nt[oa]s?|qu[eé]|cu[aá]l|combien|quel(?:le)?s?|wie ?viele?|wer|was|welche[rs]?|wo|wann|"
                          r"quant[oa]s?|quais|onde)\b", _I)
_DA_FARE = re.compile(r"\b(?:metti\w*|metter\w*|inseri\w*|aggiung\w*|crea|crea(?:re|mi|l|ne|rl)\w*|fai|fammi\w*|fall[oaie]|fanne|facci(?:l[oaie]|ne)?|salva|salva(?:re|l|m|rl)\w*|copi[ao]\w*|sposta\w*|cancell\w*|elimin\w*|togli\w*|cambi\w*|modific\w*|"
                      r"scriv\w*|rinomin\w*|sistem\w*|corregg\w*|aggiorn\w*|segna(?:re|l\w*|m\w*)?|annota\w*|riempi\w*|compil\w*|ordina\w*|divid\w*|unisc\w*|unir\w*|prepar\w*|traduc\w*|tradur\w*|stampa\w*|convert\w*|sostitu\w*|riscriv\w*|riordin\w*|"
                      r"organizz\w*|archivi\w*|butta\w*|svuota\w*|puli\w*|completa\w*|annull\w*|rimett\w*|ripristin\w*|recuper\w*|puoi|potresti|riesci a|vorrei|voglio|mi serv\w*|ho bisogno|devi|proced\w*|ok|sì|"
                      r"put|add|insert|create|make|save|copy|move|delete|remove|change|edit|write|rename|fix|correct|update|fill|sort|split|merge|prepare|translate|print|convert|replace|rewrite|clean|undo|restore|can you|could you|please|i (?:want|need)|yes|"
                      r"pon\w*|añad\w*|guard\w*|muev\w*|mover|borr\w*|quit\w*|escrib\w*|renombr\w*|corrig\w*|actualiz\w*|haz\w*|puedes|quiero|necesito|por favor|sí|"
                      r"mets|ajout\w*|crée\w*|enregistr\w*|déplac\w*|supprim\w*|enlèv\w*|chang\w*|modifi\w*|écri\w*|renomm\w*|remplac\w*|fais|peux-tu|pouvez-vous|je veux|s'il|oui|"
                      r"setz\w*|füg\w*|erstell\w*|mach\w*|speicher\w*|kopier\w*|verschieb\w*|lösch\w*|änder\w*|schreib\w*|umbenenn\w*|korrigier\w*|ersetz\w*|trag\w*|kannst du|bitte|ich (?:möchte|will|brauche)|ja|"
                      r"põe\w*|coloc\w*|adicion\w*|cri[ae]\w*|mov[ea]\w*|apag\w*|tir[ae]\w*|mud[ae]\w*|escrev\w*|renome\w*|corrij\w*|faz\w*|faça\w*|podes?|quero|preciso|sim)\b", _I)
_TOCCA_I_SUOI = ("foglio", "cambia_testo", "sposta_righe", "scrivi", "cestina", "rinomina", "sposta", "traduci", "correggi", "riscrivi")


def solo_una_domanda(chiesto) -> bool:
    """Ha chiesto soltanto di sapere qualcosa: niente di scritto, spostato o cambiato."""
    testo = str(chiesto or "")[:4000]
    return bool(_UNA_DOMANDA.search(testo)) and not _DA_FARE.search(testo) and not per_favore.in_una_frase(testo)


# Un nome nuovo si puo' chiedere in tanti modi: «rinomina», «chiamalo», «metti davanti la data», «numerali», «cognome e nome», «togli i trattini». Se non c'e' niente di tutto questo, il file si chiama come prima.
_DEI_NOMI = re.compile(r"(?i)\b(?:rinomin|nomin|nom[ei]\b|cognom|chiam|titol|intitol|etichett|numer|ordin|in fila|davanti|prefiss|suffiss|maiuscol|minuscol|trattin|lineett|underscore|spazi|accent|codic|sigl|format|scritt[aeio]\b.{0,20}\bfile|estension|"
                       r"data (?:prima|all'inizio)|(?:prima|all'inizio|in testa|in fondo|alla fine) (?:de|la data|il|l')|tipo [\"«“]|cosi'?:|così:|renam|names?\b|call|label|titl|number|order|sort|prefix|suffix|upper|lower|dash|"
                       r"divent|\bbecom|devien|devenir|convi[eé]rt|passar? a ser|umbenenn|benenn|namen?s?\b|nenn|hei[sß]|nummer|reihenfolge|renomm|noms?\b|nomm|appel|intitul|num[eé]rot|ordre|renombr|nombr|llam|numer|orden|renome|nomes?\b|chame|t[ií]tul|ordem)")


def nome_nuovo(stato: dict, azione: str, argomenti: dict, chiesto) -> str:
    """«Rinomino per tenere traccia della modifica»: nessuno gliel'ha chiesto, e dopo l'agenda non la trovava piu' nemmeno lei (26/12/2026). "" = si puo'. Una volta sola per file."""
    if azione != "rinomina" or not si_capisce(chiesto) or _DEI_NOMI.search(chiesto):
        return ""
    file, piatto = argomenti.get("file"), " ".join(re.findall(r"\w+", str(chiesto).lower()))
    nuovi = argomenti.get("nomi") if isinstance(argomenti.get("nomi"), list) else [argomenti.get("nomi") or argomenti.get("nome") or argomenti.get("in")]
    if any(len(n) >= 3 and f" {n} " in f" {piatto} " for n in (" ".join(re.findall(r"\w+", re.sub(r"\.\w{1,5}\Z", "", re.split(r"[\\/]", str(x or ""))[-1]).lower())) for x in nuovi)):
        return ""   # il nome nuovo l'ha detto lui
    chiave = json.dumps(file, ensure_ascii=False, default=str)[:400]
    if chiave in stato.setdefault("nomi_nuovi_fermati", set()):
        return ""
    stato["nomi_nuovi_fermati"].add(chiave)
    return "NON RINOMINATO: l'utente non ha chiesto di cambiare nome a niente, e quel file si chiama come prima. Fai quello che ha chiesto, sul file col suo nome."


# Convertire ha senso anche quando non lo dice: «non si apre», «e' troppo pesante per la mail», «mandala su WhatsApp». Il regolamento in PDF letto per fare le diapositive e' finito in foto sul Desktop: non serviva a nessuno (2/1/2027)
_PUO_SERVIRE_CONVERTITO = re.compile(r"\b(?:format[oi]|estension\w+|non (?:si |me l[oaie] |l[oaie] |riesc\w+ (?:a |ad )?)?(?:apr|legg|ved|caric|accett)\w+|apribil\w+|leggibil\w+|compatibil\w+|pesant\w*|pes(?:a|ano|i)|legger[oaie]|(?:piu|meno|troppo) (?:piccol|grand|legger)\w+|\d ?[mk]b|mega\w*|"
                                     r"come (?:una |un'|delle )?(?:foto|immagin[ei])|in (?:foto|immagine)|(?:fa|fai|fare|fammi|fammene|falla|fallo) (?:una |un'|delle )(?:foto|immagin[ei])|pagin[ae]|scansion\w*|screenshot|anteprim\w+|whatsapp|telegram|instagram|facebook|post|mail|mand\w+|invi\w+|sped\w+|condivid\w+|caric\w+|allegh?\w+|upload|send|attach|"
                                     r"as (?:a |an )?(?:photo|picture|image)s?|open|smaller)\b")
_UNA_FOTO = re.compile(r"(?i)\.(?:png|jpe?g|webp|gif|bmp|tiff?|ico|heic|heif|avif)\Z")


def conversione(stato: dict, azione: str, argomenti: dict, chiesto) -> str:
    """Un documento trasformato in foto che nessuno ha chiesto. "" = si puo' fare. Una volta sola: se gli serve davvero per il lavoro, la stessa chiamata ripetuta passa."""
    if azione != "converti" or not _FORMATO.search(str(argomenti.get("formato") or "")) or stato.get("conversione_detta") or not si_capisce(chiesto) or _CONVERTE.search(chiesto) or _FORMATO.search(chiesto) or _PIU_PICCOLE.search(chiesto):
        return ""
    piano = _liscio(str(chiesto)[:6000])
    file = argomenti.get("file")
    file = [str(x) for x in (file if isinstance(file, list) else [file]) if x]
    if not file or any(_UNA_FOTO.search(x.strip()) for x in file) or _PUO_SERVIRE_CONVERTITO.search(piano):
        return ""
    stato["conversione_detta"] = True
    return (f"NON FATTO: l'utente non ha chiesto di trasformare in immagini «{re.split(r'[/]', file[0])[-1][:80]}», e un file in piu' sul suo computer non lo vuole. Vai avanti con quello che ha chiesto. "
            "Se per farlo ti serve proprio questo, ripeti la chiamata com'era.")


def sui_file(azione: str, argomenti: dict, chiesto, fatte=()) -> str:
    """Il rifiuto per un'azione sui file che nella richiesta non c'e', con quella giusta. "" = si puo' fare."""
    if not si_capisce(chiesto):
        return ""
    if azione in _TOCCA_I_SUOI and solo_una_domanda(chiesto):
        return ("NON CAMBIATO: l'utente ha fatto una domanda, e non ha chiesto di scrivere o cambiare niente nei suoi file: restano com'erano. Rispondigli adesso con quello che hai letto; se gli puo' servire anche scritto, "
                "chiediglielo in fondo alla risposta.")
    if azione == "sposta" and _RINOMINA.search(chiesto) and not lavoro_pc._SPOSTA.search(chiesto) and not _ESCE_DA_UN_PROGRAMMA.search(chiesto):
        return "NON FATTO: l'utente non ha chiesto di spostare niente. " + invece(argomenti, chiesto, fatte)
    if azione == "stampa" and not lavoro_pc.da_stampare(chiesto) and not ("pdf" in str(argomenti.get("stampante") or "").lower() and "pdf" in chiesto.lower()):
        if _ESPORTA.search(chiesto) and not _DETTATO.search(chiesto):   # «esporta l'elenco» → «stampa» con nessun file (24/12/2026)
            return "NON FATTO: l'utente non ha chiesto di stampare, ma di esportare. " + come_si_esporta(chiesto)
        return ("NON FATTO: l'utente non ha chiesto di stampare niente. Se quello che ha chiesto e' gia' fatto, "
                "rispondigli adesso, con tutto quello che voleva sapere; se no vai avanti con quello.")
    if azione == "crea_cartella" and not _PARLA_DI_FILE.search(chiesto) and not lavoro_pc._SPOSTA.search(chiesto) and not _RAGGRUPPA.search(chiesto):
        return ("NON FATTO: l'utente non ha parlato di cartelle ne' di file, e questa cartella non gli serve. Quello che ha chiesto si fa nel programma o nella pagina che ha davanti: "
                "leggila (pc_elementi, o pc_browser_elementi) e vai avanti da li'.")
    if azione == "crea_cartella" and _IN_UN_PROGRAMMA.search(chiesto) and not _CARTELLA.search(chiesto) and not _RAGGRUPPA.search(chiesto) and not _CARTELLE_NUOVE.search(chiesto):
        return (f"NON FATTO: l'utente non ha chiesto cartelle: «{_nome_nuovo(argomenti)[:60]}» va scritto nel programma di cui parla, nella casella giusta. Leggilo con pc_elementi e vai avanti da li'.")
    if azione == "scrivi" and _IN_UN_PROGRAMMA.search(chiesto) and not _VUOLE_UN_FILE.search(chiesto) and not _CARTELLA.search(chiesto) and not re.search(r"\.\w{2,4}\b", chiesto):   # i giochi del catalogo in un .txt sul Desktop
        return ("NON SCRITTO: l'utente non vuole un file, vuole queste cose nel programma di cui parla. Mettile li': guardalo con pc_elementi, apri il modulo per aggiungere, e se sono piu' d'una falle tutte insieme con pc_ognuno.")
    if azione == "comprimi" and not lavoro_pc._ZIP.search(chiesto) and not _PER_LO_ZIP.search(_ARRIVATI.sub(" ", chiesto)) and not (_IN_UN_FILE.search(chiesto) and not _FA_UN_DOCUMENTO.search(chiesto)):
        return ("NON FATTO: l'utente non ha chiesto uno zip, e uno zip in piu' e' solo disordine. Per sapere che cosa c'e' scritto in un file: pc_file_leggi, azione «leggi», col suo percorso; per un foglio Excel: "
                "pc_foglio con «che»: «guarda». Se e' gia' tutto fatto, rispondigli.")
    if azione == "crea_cartella" and (nuova := _cartella_mai_detta(argomenti, chiesto)):
        return (f"NON FATTO: una cartella «{nuova}» l'utente non l'ha chiesta. Quello che va scritto a parte va in un file, con azione «scrivi», nella cartella di cui parla lui; se poi dei file vanno spostati, "
                "la cartella dove vanno si crea da sola con «sposta» e «in».")
    if azione == "crea_cartella" and (no := da_lasciare.in_piu(chiesto, _nome_nuovo(argomenti))):   # «i file della tesi lasciali lì», e lei fa una cartella «Tesi» (26/12/2026)
        return no
    dove = lavoro_pc.cartella_chiesta(chiesto)
    if azione == "crea_cartella" and dove and not _CARTELLA.search(chiesto) and not _RAGGRUPPA.search(chiesto):
        if _ESPORTA.search(chiesto) and not _DETTATO.search(chiesto):
            return f"NON FATTO: l'utente non ha chiesto una cartella nuova, il file lo vuole in {dove}. " + come_si_esporta(chiesto)
        return (f"NON FATTO: l'utente non ha chiesto una cartella nuova, il file lo vuole in {dove}. Salvalo li': dal programma dov'e' scritto (ctrl+s, poi il nome), "
                f"oppure con azione «scrivi» e «file»: «{dove}/nome.txt».")
    return ""


# Un altro formato, o piu' piccole: «convertila in PNG», «le foto in jpg», «rimpicciolisci le foto per la mail».
_FORMATO = re.compile(r"\b(png|jpe?g|webp|gif|bmp|tiff?|ico|heic|avif)\b", _I)
_CONVERTE = re.compile(r"\bconvert|\btrasform|\bcambia\w* (?:il |di )?formato|\bin formato\b|\bsalva\w* (?:come|in)\b|\bturn (?:it|them|this|these|the)\b|\bchange (?:the |its |their )?format|\bkonvertier|\bumwandel|\bwandle|"
                       r"\bconviert|\bconvertis|\bpasa(?:r|l[ao]s?)? a\b", _I)
_PIU_PICCOLE = re.compile(r"\b(?:rimpicciol|ridimension|riduc|ridur|alleggeri|resiz|shrink|verkleiner|redimension|r[ée]dui[st]|compress|comprim)\w*[^.!?\n]{0,60}\b(?:foto|immagin|photo|picture|image|bild|imagen|imagem)", _I)


def in_che_formato(chiesto) -> str:
    """Il formato in cui vuole la foto: l'ultimo nominato («da HEIC a JPG»). "" = non chiede di convertire un'immagine."""
    trovati = _FORMATO.findall(chiesto) if isinstance(chiesto, str) and _CONVERTE.search(chiesto) else []
    return trovati[-1].lower().replace("jpeg", "jpg") if trovati else ""


def come_si_converte(argomenti: dict, chiesto) -> str:
    """La chiamata gia' pronta: un'AI vera provava a farne uno zip, a spostarla, a disegnarne un'altra (24/12/2026)."""
    file, dove = argomenti.get("file"), str(argomenti.get("cartella") or "").strip()
    a = {"azione": "converti", "file": [file] if isinstance(file, str) else list(file or ["foto.jpg"]), **({"cartella": dove} if dove else {}),
         **({"formato": f} if (f := in_che_formato(chiesto)) else {"lato": 1600})}
    if meta := lavoro_pc.cartella_chiesta(chiesto):
        a["in"] = meta
    return "Foto e immagini le converte (e le rimpicciolisce) l'azione «converti», tutte in una chiamata: " + json.dumps(a, ensure_ascii=False) + ". L'originale resta dov'e'."


_UNISCE = re.compile(r"\b(?:unis(?:ci|co)\w*|unir\w{0,4}|accorpa\w*|fond(?:i|er)\w{0,4}|(?:mett|raggrupp)\w* (?:\w+ ){0,3}insieme|in un(?:ico| solo)? (?:unico |solo )?(?:file )?pdf(?: solo| unico)?|(?:a|one) single pdf|(?:into|in) one pdf|"
                     r"merge|combine|zusammenf\w+|verbinde\w*|fusion\w+|junta\w*|combin\w+|in ein(?:e|er|em)? pdf|en un (?:solo )?pdf|(?:em|num) (?:um )?(?:só |único )?pdf)\b", _I)


def da_unire(stato: dict, azione: str, argomenti: dict, chiesto) -> str:
    """«Uniscili in un solo PDF»: con un'AI vera ne veniva uno zip coi due PDF dentro, e poi una cartella che si chiamava «referti.pdf» (24/12/2026). "" = si puo' fare."""
    file = argomenti.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or ()]
    if azione not in ("comprimi", "copia", "sposta", "scrivi", "stampa") or stato.get("convertite") or not isinstance(chiesto, str) or not _UNISCE.search(chiesto) or not re.search(r"\bpdfs?\b", chiesto, _I) \
            or re.search(r"\bzip\b", chiesto, _I) or azione != "scrivi" and not any(f.lower().rstrip("*").endswith(".pdf") for f in file):
        return ""
    dove = str(argomenti.get("cartella") or "").strip()
    a = {"azione": "unisci", "file": file if azione != "scrivi" else ["primo.pdf", "secondo.pdf"], **({"cartella": dove} if dove else {}), "in": f"{lavoro_pc.cartella_chiesta(chiesto) or 'Desktop'}/{re.sub(r'(?i)[.]pdf$', '', lavoro_pc.salva_come(chiesto)) or 'nome'}.pdf"}
    return "NON FATTO: l'utente vuole UN PDF solo con dentro le pagine degli altri. Lo fa l'azione «unisci», in una chiamata, coi file nell'ordine giusto: " + json.dumps(a, ensure_ascii=False) + "."


def da_convertire(stato: dict, azione: str, argomenti: dict, chiesto) -> str:
    """«Convertila in PNG e mettila sul desktop»: l'originale non si sposta e non si copia, si converte. Dopo aver convertito, il resto e' libero. "" = si puo' fare."""
    if azione not in ("sposta", "copia", "rinomina", "estrai") or stato.get("convertite") or not in_che_formato(chiesto) or not _FORMATO.search(" ".join(map(str, argomenti.get("file") or ()))):
        return ""
    return "NON FATTO: prima si converte. " + come_si_converte(argomenti, chiesto)


def dal_programma(stato: dict, azione: str, argomenti: dict, no: str) -> str:
    """«Apri il Blocco note, scrivi la lista e salvala»: la lista era gia' scritta li', e l'AI faceva il file da un'altra parte. Il file c'era, ma il Blocco note restava aperto con
    la lista non salvata (24/12/2026). Una volta sola: se da li' non si salva, la seconda passa. "" = non e' questo il caso."""
    li = " ".join(str(stato.get("scritto_li") or "").split())
    if not li or stato.get("salvalo_da_li") or not (no if azione == "crea_cartella" else azione == "scrivi" and " ".join(str(argomenti.get("testo") or "").split()) == li):
        return ""
    stato["salvalo_da_li"] = True
    return (f"NON FATTO: {'una cartella nuova non serve, e ' if azione == 'crea_cartella' else ''}il testo e' gia' scritto nel programma che l'utente ha davanti, e li' resterebbe non salvato. Salvalo "
            "da li': pc_premi_tasti con tasti = «ctrl+s» (sul Mac «cmd+s»). Se si apre «Salva con nome», nome e cartella te li dico io.")


_DA_CAMBIARE = (
    (re.compile(r"\btradu(?:c|zion|rr)|\btranslat|\b[üu]e?bersetz|\btraduir|\btraduis|\btraduz|\bvertaal|\böversätt", _I), "non e' tradotto", "Traducilo tutto"),
    (re.compile(r"\briassu|\bsintetizz|\bsummar|\bzusammenfass|\brésum|\bresum[aei]", _I), "non e' riassunto", "Riassumilo"),
)


def ancora_uguale(stato: dict, argomenti: dict, chiesto) -> str:
    """«Traducilo e salvalo sul desktop»: quello che sta per scrivere e' parola per parola il testo che ha appena letto (24/12/2026: il file «tradotto» era ancora in inglese).
    Si dice due volte, poi si scrive: puo' aver ragione lei. "" = va bene."""
    cambiare = next(((com_e, fai) for come, com_e, fai in _DA_CAMBIARE if come.search(chiesto if isinstance(chiesto, str) else "")), None)
    if not cambiare or stato.get("ancora_uguale", 0) >= 2:
        return ""
    liscio = lambda t: " ".join(re.findall(r"\w+", str(t or "").lower()))  # noqa: E731
    righe = [r for r in map(liscio, re.split(r"\n|(?<=[.!?])\s", str(argomenti.get("testo") or "")[:60_000])) if r.count(" ") >= 2]
    letto = " ".join(liscio(per_intero.di(m["content"])[:200_000]) for m in stato.get("messages") or () if isinstance(m, dict) and m.get("role") == "tool" and isinstance(m.get("content"), str)) if righe else ""
    if not letto or sum(len(r) for r in righe if f" {r} " in f" {letto} ") < 0.75 * sum(map(len, righe)):
        return ""
    stato["ancora_uguale"] = stato.get("ancora_uguale", 0) + 1
    return (f"NON SCRITTO: questo testo {cambiare[0]}, e' ancora quello di prima, parola per parola. {cambiare[1]} tu, adesso, nella lingua che ha chiesto l'utente, e rifai la stessa chiamata con «testo» = "
            "il testo nuovo.")


def al_suo_posto(argomenti: dict, chiesto) -> str:
    """«Salvala sul desktop», e l'AI lo stava scrivendo in Desktop/spesa/spesa.txt: il percorso giusto. "" = va bene com'e'."""
    dove = lavoro_pc.cartella_chiesta(chiesto) if isinstance(chiesto, str) and not _CARTELLA.search(chiesto) else ""
    file = argomenti.get("file")
    file = [file] if isinstance(file, str) else [str(x) for x in file or []]
    if not dove or len(file) != 1 or not file[0].strip() or str(argomenti.get("in_fondo")).strip().lower() in ("true", "si", "sì", "1"):   # si aggiunge a un file che c'e' gia': sta dove sta
        return ""
    pezzi = [x for x in re.split(r"[\\/]+", file[0].strip().strip("\"'«»")) if x]
    prima = pezzi[:-1] or [x for x in re.split(r"[\\/]+", str(argomenti.get("cartella") or "").strip()) if x]
    if not prima or len(prima) == 1 and re.fullmatch(dict(lavoro_pc._CARTELLE)[dove], prima[0], _I) or re.fullmatch(dict(lavoro_pc._CARTELLE)[dove], prima[-1], _I):
        return ""   # non dice dove (va sul Desktop), o e' gia' quella, anche col percorso intero
    return f"{dove}/{pezzi[-1]}"


# ------------------------------------------------------------------ le impostazioni del computer

_SI_SPEGNE = (r"scherm|monitor|display|spegn|spent|\bspen|acces|sospen|stand-?by|blocc|oscur|screen|sleep|awake|\boff\b|lock|bildschirm|ruhe|ausschalt|[ée]cran|veille|[ée]tei|pantalla|apag|suspen|"
              r"\btela\b|ecr[ãa]|deslig|presenta|present|\bfilm|video|batteri|battery|akku|bater[ií]a|energ|power|risparm|consum|computer|\bpc\b")
_DI_CHE = {k: re.compile(v, _I) for k, v in {
    "tema": r"\btem[ai]\b|theme|th[èe]me|thema|design|\bscur|\bchiar|\bdark|\blight|\bdunk[el]|\bhell|sombre|clair|oscur|claro|escur|nott|night|nacht|nuit|noche|noite|aspetto|appearance|color|\bmodalit",
    "sfondo": r"sfond|wallpaper|background|fond d|\bfondo\b|hintergrund|papel de parede|desktop|scrivania|escritorio",
    "volume": r"volum|audio|suon|\bsent|music|rumor|\bfort[ei]\b|\bpiano\b|\balz|abbass|\bmut|silenz|sound|loud|quiet|\bhear|\bturn\w* (?:\w+ )?(?:up|down)\b|lautst|\bton\b|\blaut|leise|stumm|\bson\b|\bfort\b|bruit|muet|sonido|silenc|"
              r"\bsom\b|\bmudo|\balto|\bbass|chiam|riunion|call\b|meeting|\bfilm|video|canzon",
    "luminosita": r"lumin|scherm|monitor|display|\bved|\bscur|\bchiar|\bbuio|bright|\bdim\b|dark|helligk|\bdunk[el]|\bhell|brill|pantalla|[ée]cran|\btela\b|occhi|abbagli|batteri|battery|energ|consum|screen",
    "schermo_si_spegne": _SI_SPEGNE, "pc_si_sospende": _SI_SPEGNE, "spegni_schermo": _SI_SPEGNE,
    "avvio": r"\bavvi|\baccen[ds]|\bacces|\bda sol[oaie]\b|\bpart(?:e|a|ono|ire)\b|\bautomatic|\bstart|\bboot|\bturn\w* on|\blent|\bveloc|\bslow|\bfast|\bspeed|\barran|\bencend|\bd[ée]marr|\ballum|\bhochfahr|\bautostart|\binici|\bliga",
    "blocca": r"blocc(?!o\s+(?:note|appunti))|\block|sperr|verrouill|bloqu|trav|\bvia\b|\besco\b|\buscit|away|\bleav|password|sicur|\bpausa|break",
    **dict.fromkeys(("doppio_clic", "velocita_mouse", "mano_mouse", "grandezza_freccia"),
                    r"\bmouse|\bmaus|\bsouris|\brat[oóã]n?\b|\btopo|puntator|cursor|\bfrecc|pointer|zeiger|ponteiro|puntero|doppio.?clic|doppi|double.?cli|mancin|left.?hand|linksh|gauch|\bzurd|canhot|touch ?pad"),
    "estensioni_file": r"estension|extens|\bendung|dateiendung|\.\w{2,4}\b|tipo d[ei]\w* file|che tipo|file type|\bpdf\b.*\bjpe?g|dateityp",
    "file_nascosti": r"nascost|hidden|versteckt|cach[ée]|ocult|invisibil|spariti|non (?:li |lo |la |le )?ved",
    "cronologia_appunti": r"\bcopi[aeo]|\bincoll|\bappunti\b|clipboard|\bcopy|\bpaste|zwischenablage|\bkopier|presse.?papier|\bcopier|\bcoller|portapapeles|\bpegar|[áa]rea de transfer|\bcolar",
}.items()}
_DI_CHE["muto"] = _DI_CHE["volume"]
_COME_SI_DICE = {"tema": "del tema", "sfondo": "dello sfondo", "volume": "del volume", "muto": "dell'audio", "luminosita": "della luminosita'", "schermo_si_spegne": "di quando si spegne lo schermo",
                 "pc_si_sospende": "di quando si sospende il computer", "spegni_schermo": "di spegnere lo schermo", "blocca": "di bloccare il computer",
                 "avvio": "dei programmi che si aprono da soli", "doppio_clic": "del doppio clic", "velocita_mouse": "della velocita' del mouse", "mano_mouse": "dei pulsanti del mouse",
                 "grandezza_freccia": "della freccia del mouse", "estensioni_file": "delle estensioni dei file", "file_nascosti": "dei file nascosti", "cronologia_appunti": "delle cose copiate"}


# «Com'e' messo il mio PC?», «perche' e' lento?»: li' leggere le impostazioni serve.
_COM_E_MESSO = re.compile(r"\bimpostazion|\bconfigur|\bsetting|\beinstell|\bajuste|\br[ée]glage|\bcontroll|\bcheck\b|\bdiagnos|\bproblem|\blent[oaie]\b|\bprestazion|\bcom(?:e|['’]) ?[èe]['’]? mess|\bstato del\b|\bstatus\b|\bpreferenz", _I)


# «Preparami la lettera per chiamarlo al colloquio»: Jack ha fatto delle diapositive (25/12/2026, con un'AI vera).
_PRESENTAZIONE = re.compile(r"presenta(?:zion|tion|ci[oó]n|[cç][aã]o)|pr[äa]sentation|pr[ée]sentation|\bslides?\b|diapositiv|power ?point|\bpptx?\b|keynote|impress\b|folien|\bprojektor|proiett|\bdeck\b|esporre|discorso|\blezione\b|conferenza|relatore", _I)
_UN_ALTRO = (("word", "una lettera", re.compile(r"\bletter[ae]\b|\bletters?\b|\bbrief\b|\blettre|\bcarta\b|\bcomunicazion\w+|\bcontratt|\bverbal[ei]\b|\brelazion[ei]\b|\bcurriculum\b|\bword\b|\bdocx\b|\bdocumento\b|\bdisdetta\b|\bricors[oi]\b", _I)),
             ("excel", "un foglio Excel", re.compile(r"\bexcel\b|\bxlsx\b|\bfoglio di calcolo\b|\bspreadsheet\b|\btabella\b", _I)),
             ("pdf", "un PDF", re.compile(r"\bpdf\b", _I)))


def presentazione(chiesto) -> str:
    """Il rifiuto per delle diapositive che nessuno ha chiesto, quando voleva un documento preciso. "" = si possono fare."""
    if not si_capisce(chiesto) or _PRESENTAZIONE.search(chiesto):
        return ""
    altro = next(((f, d) for f, d, come in _UN_ALTRO if come.search(chiesto)), None)
    return (f"NON CREATA: l'utente non ha chiesto una presentazione, ha chiesto {altro[1]}. Si fa con crea_file, «formato»: «{altro[0]}», con dentro tutto il testo com'e' da leggere (niente punti elenco al posto delle frasi)."
            if altro else "")


# «Se in un modulo manca qualcosa segnalo in un elenco a parte, chiamalo «da richiamare»»: l'AI ne ha fatto un promemoria per domattina alle nove (26/12/2026).
_DA_RICORDARE = re.compile(r"(?i)ricord|promemoria|\bmemo\b|avvis|avvert|svegl|notific|agenda|calendar|allarm|fammi sapere|buongiorno|d'occhio|remind|alert|notif|\bwake|recu[eé]rd|av[ií]s|despi?ert|rappel|"
                           r"pr[ée]v(?:en|ien)|réveil|erinner|\bweck|benachrichtig|lembr|acord")
_UN_MOMENTO = re.compile(r"(?i)\b(?:alle|ore|at|um|às|à)\s{1,3}\d|\b\d{1,2}[:.]\d{2}\b|\b(?:oggi|domani|dopodomani|stasera|stamattina|stanotte|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|ogni|entro|"
                         r"tra (?:un|\d)|fra (?:un|\d)|today|tomorrow|tonight|every|(?:mon|tues|wednes|thurs|fri|satur|sun)day|heute|morgen|jede|demain|chaque|ma[nñ]ana|cada|hoje|amanh[ãa])")
_SI_SCRIVE_LI = re.compile(r"(?i)\b(?:elenc|list[aeo]?\b|fil[ei]\b|fogli[oa]?\b|tabell|document|cartell|appunt|not[ae]\b|sheet|spreadsheet|folder|liste|tabla|lista|datei|fichier)")


def promemoria(sul_pc, chiesto) -> str:
    """Un promemoria che nessuno ha chiesto, in un lavoro sul PC dove c'e' da scrivere un elenco. "" = si crea: ne parla, o ha detto un giorno o un'ora."""
    chiesto = chiesto[:6000] if isinstance(chiesto, str) else ""
    if not sul_pc or not chiesto or _DA_RICORDARE.search(chiesto) or _UN_MOMENTO.search(chiesto) or not _SI_SCRIVE_LI.search(chiesto):
        return ""
    nome = lavoro_pc.salva_come(chiesto)
    return ("NON FATTO: l'utente non ha chiesto un promemoria. Quello che ha detto di segnare va scritto in un file, sul suo PC: pc_file_cambia con «azione»: \"scrivi\""
            + (f" e «file»: [\"{nome}.txt\"], nella cartella di cui parla" if nome else "") + ", una riga per ognuno, col motivo.")


# «Mettila sul desktop»: li' il desktop e' un posto dove mettere un file, non lo sfondo da cambiare (27/12/2026, con un'AI vera: «Lo sfondo del desktop e' stato impostato»)
_IL_POSTO = re.compile(r"\b(?:sul|sulla|nel|nella|dal|dalla|on (?:the|my)|from (?:the|my)|auf (?:dem|den|meinem|meinen)|vom|sur (?:le|mon)|en (?:el|mi)|na|no)\s{1,3}(?:mi[oa]\s{1,3})?(?:desktop|scrivania|escritorio|bureau)\b", _I)
_SI_GUARDA = re.compile(r"\b(?:foto|immagin|photo|picture|image|bild|imagen|color|sfond)", _I)


def impostazione(cosa: str, chiesto, legge: bool = False) -> str:
    """Il rifiuto per un'impostazione del computer di cui l'utente non ha parlato. "" = si puo' cambiare. Se la propone Jack e lui dice «sì», «chiesto» contiene anche la proposta.
    legge: vuole solo leggerla. Uniti due PDF, Jack ha letto quando si spegne lo schermo, e nella risposta l'ha raccontato all'utente (24/12/2026)."""
    if cosa == "sfondo" and isinstance(chiesto, str) and not _SI_GUARDA.search(chiesto):
        chiesto = _IL_POSTO.sub(" li' ", chiesto)
    if cosa not in _DI_CHE or not si_capisce(chiesto) or _DI_CHE[cosa].search(chiesto) or legge and _COM_E_MESSO.search(chiesto):
        return ""
    if legge:
        return f"NON SERVE: l'utente non ha parlato {_COME_SI_DICE[cosa]}, e non gli interessa: non leggerla e non dirgliela. Vai avanti con quello che ha chiesto; se e' gia' fatto, rispondi."
    return (f"NON FATTO: l'utente non ha parlato {_COME_SI_DICE[cosa]}, ed e' una sua impostazione: resta com'e'. Vai avanti con quello che ha chiesto; se pensi che gli serva, "
            "proponiglielo nella risposta.")


# ------------------------------------------------------------------ il programma che ha chiesto per nome, e che su quel PC non c'e'

# Solo nomi di programmi veri: «il gestionale», «la posta» sono descrizioni, e la finestra giusta puo' chiamarsi in un altro modo.
_CON_NOME = re.compile(
    r"\b(?:photoshop|gimp|illustrator|indesign|lightroom|premiere|after ?effects|affinity|inkscape|krita|canva|figma|sketch ?up|blender|auto ?cad|revit|solid ?works|rhino|corel ?draw|excel|word|power ?point|"
    r"outlook|onenote|publisher|libre ?office|open ?office|acrobat|teams|zoom|skype|slack|discord|spotify|itunes|vlc|audacity|obs|garage ?band|logic pro|ableton|fl studio|cubase|steam|epic games|minecraft|"
    r"roblox|fortnite|whatsapp|telegram|signal|messenger|chrome|firefox|opera|brave|safari|thunderbird|notion|evernote|dropbox|google drive|visual studio(?: code)?|vs ?code|pycharm|intellij|eclipse|matlab|"
    r"spss|autotune|filezilla|putty|winrar|7-?zip|any ?desk|team ?viewer|da ?vinci resolve|cap ?cut|filmora|final cut|i ?movie|keynote|numbers|pages|netflix|kindle)\b", _I)
_ANCHE_UN_ALTRO = re.compile(r"\b(?:o|oppure|se no|altriment\w*|or|oder|ou)\s+(?:(?:con|in|with|mit|avec|con)\s+)?(?:un[oa']?|qualcosa|quello|quel|what|any|another|some|something|ein|un|otro)\b|\bsimil|\bqualsiasi|\bqualunque|"
                             r"\bsimilar|\bequivalent|\bqualche altro|\bcualquier|\bn'importe|\birgend|\bquello che (?:ho|c'?[èe]|trovi)", _I)
_NON_C_E = re.compile(r"non c'?[eè]'? un programma", _I)
_GUARDA = re.compile(r"^pc_(?:elementi|leggi_schermo|guarda_schermo|finestra_leggi|file_leggi|foto_schermo|browser_(?:elementi|leggi|guarda|schede)|info|spazio)$")


def _piatto(t) -> str:
    return re.sub(r"[^\w]+", "", str(t or "").lower())


_PER_I_DOCUMENTI = {"word": "word", "writer": "word", "pages": "word", "excel": "excel", "calc": "excel", "numbers": "excel", "powerpoint": "powerpoint", "keynote": "powerpoint"}
_APRI_QUELLO = re.compile(r"\b(?:apr(?:i|imi|ire|ilo|imelo|irmi)|avvia\w{0,2}|lancia\w{0,2}|us(?:a|ando|are)|con|dentro|installa\w{0,2}|open|launch|start|use|using)\s(?:\w{1,12}\s){0,2}?(?:word|excel|power ?point|writer|calc|pages|numbers|keynote)\b", _I)


# «Su questo PC c'è Word?», «mi riapri Word?», «perché Word non si apre?»: parla del programma (2/1/2027)
_PARLA_DEL_PROGRAMMA = re.compile(r"\b(?:riapr\w{1,5}|c['’]?\s?[eè]|ho|hai|abbiamo|chiud\w{1,4}|installat\w|scaric\w{1,4}|aggiorn\w{1,4}|disinstall\w{1,5})\s(?:\w{2,10}\s){0,2}?(?:microsoft\s)?(?:word|excel|power ?point|writer|calc|pages|numbers|keynote)\b(?!\s(?:con|di|del|dei)\b)|"
                                  r"\b(?:word|excel|power ?point|writer|calc|pages|numbers|keynote)\s(?:(?:non|mi|si|ci)\s){0,3}(?:apre|aprono|parte|va\b|funziona|[eè]\s(?:installat|aggiornat)|c['’]?\s?[eè])", _I)


# «in Word», «un Excel», «con word»: vuole un documento. «Mi serve Word», «Excel è sparito», «mettimi Word in italiano»: vuole il programma
_E_UN_FORMATO = re.compile(r"(?:\b(?:in|su|con|una?|uno|quel|file|fogli[oa]?|document[oi]|presentazion[ei]|tabell[ae]|letter[ae]|formato|formati)\s|\b(?:un|quell|nell|dell|sull|l)['’]\s?)(?:microsoft\s)?(?:word|excel|power ?point|writer|calc|pages|numbers|keynote)\b", _I)
# «Le diapositive, da far vedere con PowerPoint», «un foglio che poi apro con Excel»: il programma lo usa lui, dopo. Il file lo fa Jack (2/1/2027)
_POI_LO_APRE_LUI = re.compile(r"\b(?:da\s(?:far(?:e|gli|le)?\s)?|per\s(?:poter\w{0,3}\s)?(?:far(?:e|gli|le)?\s)?|(?:che|cos[iì])\s(?:poi\s)?(?:(?:l[oaie]|si|posso|possa|riesco a|io|mi)\s){0,3}|(?:l[oaie]|poi)\s)(?:ved|mostr|proiett|apr|us[aoi]|modific|legg|present|stamp|compil|funzion|corregg)\w{0,7}\s"
                              r"(?:(?:poi|bene|anche|a scuola|in classe|pure)\s){0,2}(?:con|in|su|da)\s(?:il\s)?(?:microsoft\s)?(?:word|excel|power ?point|writer|calc|pages|numbers|keynote)\b", _I)
_COME_SI_USA = re.compile(r"\b(?:come (?:si|faccio|posso|devo|mai)|insegna\w{0,2}|imparare|spiegami|apr(?:i|imi|irmi|ire)\b[^.?!\n]{0,30}\bnuov[oa])\b", _I)


def non_serve(cosa, esito, chiesto) -> str:
    """«Mi prepari la fattura? In Word»: Word li' non c'e', ma il documento Jack lo fa da solo. "" = voleva proprio quel programma (2/1/2027: «Word sul tuo computer non c'e', vuoi che la faccia col Blocco note?»)."""
    m = _CON_NOME.search(str(cosa or ""))
    formato = _PER_I_DOCUMENTI.get(_piatto(m[0]), "") if m else ""
    testo = str(chiesto or "")[:6000]
    if nella_cartella.da_creare(testo):
        testo = _POI_LO_APRE_LUI.sub(" in " + (m[0] if m else "") + " ", testo)
    if not formato or not _NON_C_E.search(esito or "") or _APRI_QUELLO.search(testo) or _PARLA_DEL_PROGRAMMA.search(str(chiesto or "")[:6000]) or not _E_UN_FORMATO.search(str(chiesto or "")[:6000]) or _COME_SI_USA.search(str(chiesto or "")[:6000]):
        return ""
    fa = "crea_presentazione" if formato == "powerpoint" else f"crea_file (formato «{formato}»)"
    return (f"«{m[0]}» su questo PC non c'e', e per questo lavoro non serve: il file lo fai tu, senza aprire programmi. Uno nuovo con {fa}, che lo salva anche nella cartella detta dall'utente; "
            f"{'le caselle di un foglio che ha gia con pc_foglio' if formato == 'excel' else 'il testo di uno che ha gia con pc_file_cambia, azione «cambia_testo»'}. Fallo adesso: non dirgli che il programma manca, e non proporgliene un altro.")


def manca(stato: dict, cosa: str, esito: str, chiesto) -> None:
    """pc_apri non ha trovato un programma: se l'utente ha chiesto proprio quello, da adesso si sa."""
    m = _CON_NOME.search(cosa or "")
    if m and _NON_C_E.search(esito or "") and _piatto(m[0]) in _piatto(chiesto) and not _ANCHE_UN_ALTRO.search(chiesto or ""):
        stato["programma_che_manca"] = m[0]


def fermo(stato: dict, nome: str, argomenti: dict, chiesto) -> str:
    """Quello che ha chiesto non c'e': aprirne un altro, cliccare e cambiare impostazioni non e' quello che voleva. Si risponde. "" = il gesto parte.
    Guardare si puo'; riprovare ad aprire proprio quello (l'app con un altro nome, il suo sito) anche, e cosi' un'altra cosa che ha nominato lui."""
    if not (chi := stato.get("programma_che_manca")) or _GUARDA.match(nome):
        return ""
    if nome in ("pc_apri", "pc_browser_apri"):
        cosa = str(argomenti.get("cosa") or argomenti.get("url") or "")
        altro = _CON_NOME.search(cosa) or re.search(lavoro_pc._PROGRAMMI + "|" + lavoro_pc._SITI, cosa, _I)
        if _piatto(chi) in _piatto(cosa):
            return ""
        if altro and _piatto(altro[0]) in _piatto(chiesto):
            stato.pop("programma_che_manca", None)   # «apri Photoshop, poi dimmi la fattura nel gestionale»: la seconda cosa si fa
            return ""
    stato["programma_che_manca_detto"] = stato.get("programma_che_manca_detto", 0) + 1
    if stato["programma_che_manca_detto"] >= 2:
        stato["rispondi_ora"] = True
    return (f"NON FATTO: l'utente ha chiesto «{chi}», che su questo PC non c'e', e non ha detto di usare un altro programma. Rispondigli adesso, in due righe: «{chi}» non c'e', e gli proponi di farlo "
            "con un programma che ha, dicendo quale. Se quello che chiede si usa anche dal sito, puoi aprire il suo sito con pc_apri.")


def per_chiudere(stato: dict) -> str:
    """Quello che ha chiesto non c'e' e i passi sono finiti: la risposta sono due righe. Con la nota generale («di' cosa hai fatto e cosa manca») l'AI raccontava i tentativi:
    «Ecco cosa è stato fatto davvero finora con gli strumenti: 1. Tentativo fallito…» (24/12/2026)."""
    if not (chi := stato.get("programma_che_manca")):
        return ""
    return (f"(Controllo automatico di Jack, non dell'utente) «{chi}» su questo PC non c'e', e l'utente non ha detto di usare un altro programma. Rispondigli adesso, senza strumenti, in due frasi: "
            f"che «{chi}» sul suo computer non c'e', e la proposta di farlo con un programma che ha, dicendo quale. Niente elenchi, niente racconto di quello che hai provato.")


def aperto(stato: dict, nome: str, argomenti: dict, esito: str) -> None:
    """Alla fine l'ha trovato (con un altro nome, o sul web): si lavora."""
    if stato.get("programma_che_manca") and nome in ("pc_apri", "pc_browser_apri") and not str(esito).startswith(("Errore", "NON ", "FERMATO", "BLOCCATO", "L'utente NON")):
        stato.pop("programma_che_manca", None)


_VUOTO = re.compile(r"(?i)\b(?:vuot[oaie]|in bianco|da (?:compilare|riempire|completare)|modello|scheletro|solo le (?:colonne|intestazioni)|blank|empty|template|to fill(?: in)?|leer\w*|vorlage|zum ausfüllen|vierge|vide|modèle|à remplir|"
                    r"vac[ií][oa]s?|plantilla|para rellenar|vazi[oa]s?|em branco|para preencher)\b|\b(?:lo|la|li|le) (?:compilo|riempio|completo) io\b")


_LE_FINESTRE = re.compile(r"(?i)\b(?:affianc\w*|fianco|accanto|accostat?\w*|vicin[aeio]|insieme|sinistra|destra|met[aà]|schermo|monitor|finestr\w*|dispon\w*|dispost\w*|sovrappost\w*|sopra|sotto|in alto|in basso|angol\w*|confront\w*|"
                          r"side by side|next to|split|left|right|half|screen|window\w*|compar\w*|arrange|tile|links|rechts|nebeneinander|fenster|gauche|droite|fen[eê]tre\w*|izquierda|derecha|ventana\w*|esquerda|direita|janela\w*)\b")


def finestre(argomenti: dict, chiesto) -> str:
    """Nove domande su ventotto spese ad affiancare due PDF che nessuno voleva vedere, a lavoro gia' finito (AI vera, 27/12/2026). "" = l'ha chiesto, o non si sa."""
    if not (argomenti.get("affianca") or argomenti.get("metti")) or not str(chiesto or "").strip() or _LE_FINESTRE.search(str(chiesto)[:6000]):
        return ""
    return ("Le finestre restano dove sono: l'utente non ha chiesto di sistemarle, e per lavorare non serve. Se di quello che ha chiesto manca ancora qualcosa fallo adesso con gli altri strumenti; se e' tutto fatto, rispondi all'utente.")


def foglio_vuoto(chiesto) -> bool:
    """«Fammi un foglio vuoto con le colonne data e ore, lo riempio io»: solo allora i nomi delle colonne bastano."""
    return bool(_VUOTO.search(str(chiesto or "")[:6000]))
