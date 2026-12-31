"""Voce di Jack: trascrizione di quello che dici e lettura delle risposte ad alta voce.

- Parlare: 8 voci naturali di Google (Gemini TTS, GOOGLE_API_KEY), una frase alla volta; se Google non
  risponde o la quota e' finita, le voci gratuite di Edge (libreria edge-tts, nessuna chiave).
- Ascoltare: Whisper gratuito su Groq (GROQ_API_KEY) o, in alternativa, su Cloudflare
  Workers AI (CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN).
"""
from __future__ import annotations

import asyncio
import base64
import io
import re
import sys
import time
import wave

import httpx

from . import attachments, config, fine_sito, neuroni

# Voci tra cui scegliere (Lorenzo, 19/12): 8 voci naturali di Google (Gemini TTS), 4 donne e 4 uomini con
# toni diversi, con nomi corti come quelle di Grok. Parlano da sole la lingua del testo. Si scelgono nella
# conversazione a voce (carte da scorrere, ognuna si presenta: static/voci/<id>.mp3); "colori" e' la sfera.
# Se Google non risponde (o la quota e' finita) si usa la voce di riserva (edge-tts, gratis) dello stesso genere.
VOCI = [
    {"id": "gemini-Achernar", "nome": "Sofia", "descr": "Dolce e tranquilla", "genere": "f", "colori": ["#f4b6c8", "#b7a6f0"]},
    {"id": "gemini-Sulafat", "nome": "Giulia", "descr": "Calda e accogliente", "genere": "f", "colori": ["#ffb37a", "#f2708a"]},
    {"id": "gemini-Laomedeia", "nome": "Marta", "descr": "Allegra e vivace", "genere": "f", "colori": ["#ffe07a", "#ff9f5a"]},
    {"id": "gemini-Kore", "nome": "Elena", "descr": "Decisa e diretta", "genere": "f", "colori": ["#9ad0ff", "#5a6cf0"]},
    {"id": "gemini-Achird", "nome": "Luca", "descr": "Amichevole, alla mano", "genere": "m", "colori": ["#8fe3b0", "#3fb6a8"]},
    {"id": "gemini-Charon", "nome": "Marco", "descr": "Chiaro e preciso", "genere": "m", "colori": ["#b8f0ff", "#4aa8e8"]},
    {"id": "gemini-Algenib", "nome": "Pietro", "descr": "Profondo e pacato", "genere": "m", "colori": ["#8a7cf0", "#3a2f8f"]},
    {"id": "gemini-Puck", "nome": "Nico", "descr": "Energico e brillante", "genere": "m", "colori": ["#ff8a5c", "#e8458b"]},
]
VOCI_VALIDE = {v["id"] for v in VOCI}
VOCE_PREDEFINITA = "gemini-Sulafat"
# Voci di prima: chi le aveva scelte sente la nuova piu' simile.
VOCI_SOSTITUITE = {
    "it-IT-IsabellaNeural": "gemini-Sulafat",
    "it-IT-ElsaNeural": "gemini-Sulafat",
    "pt-BR-ThalitaMultilingualNeural": "gemini-Sulafat",
    "en-US-AvaMultilingualNeural": "gemini-Sulafat",
    "en-US-EmmaMultilingualNeural": "gemini-Sulafat",
    "it-IT-DiegoNeural": "gemini-Achird",
    "it-IT-GiuseppeMultilingualNeural": "gemini-Achird",
    "en-US-AndrewMultilingualNeural": "gemini-Achird",
    "en-US-BrianMultilingualNeural": "gemini-Achird",
    "en-AU-WilliamMultilingualNeural": "gemini-Achird",
}
# Voci di riserva (gratis, sempre disponibili): italiane, e multilingue per le risposte in altre lingue.
# Quando le voci naturali sono ferme ogni nome resta riconoscibile: due donne e due uomini diversi, e per ognuno un tono e un ritmo suoi. Prima le quattro donne
# parlavano tutte uguali, e cosi' gli uomini: si cambiava voce e non cambiava niente (26/12/2026). (voce italiana, tono, ritmo)
_TIMBRI = {
    "gemini-Achernar": ("it-IT-IsabellaNeural", "+16Hz", "-8%"),
    "gemini-Sulafat": ("it-IT-IsabellaNeural", "+0Hz", "+0%"),
    "gemini-Laomedeia": ("it-IT-ElsaNeural", "+22Hz", "+7%"),
    "gemini-Kore": ("it-IT-ElsaNeural", "-6Hz", "+2%"),
    "gemini-Achird": ("it-IT-DiegoNeural", "+0Hz", "+0%"),
    "gemini-Charon": ("it-IT-GiuseppeMultilingualNeural", "+0Hz", "+0%"),
    "gemini-Algenib": ("it-IT-GiuseppeMultilingualNeural", "-16Hz", "-8%"),
    "gemini-Puck": ("it-IT-DiegoNeural", "+20Hz", "+8%"),
}
_MULTILINGUE = {"f": "en-US-AvaMultilingualNeural", "m": "en-US-BrianMultilingualNeural"}
# Il modello vocale di Google: veloce, fatto per le conversazioni.
MODELLO_GEMINI = "gemini-3.8-flash-lite-tts"


def voce_valida(voce: str | None) -> str:
    voce = VOCI_SOSTITUITE.get(voce or "", voce or "")
    return voce if voce in VOCI_VALIDE else VOCE_PREDEFINITA


def genere_di(voce: str) -> str:
    return next((v["genere"] for v in VOCI if v["id"] == voce_valida(voce)), "f")


_PAROLE = {
    "it": {"il", "che", "di", "non", "sono", "per", "una", "della", "anche", "questo", "come", "però", "ciao", "grazie"},
    "en": {"the", "and", "you", "is", "are", "to", "of", "it", "that", "with", "this", "what", "have", "for", "your"},
    "es": {"el", "los", "las", "que", "es", "por", "pero", "muy", "también", "está", "gracias", "hola", "una", "del"},
    "fr": {"le", "les", "est", "et", "vous", "pour", "pas", "avec", "dans", "une", "des", "merci", "bonjour", "je"},
    "de": {"der", "die", "das", "und", "ist", "nicht", "sie", "ich", "mit", "ein", "eine", "auch", "danke", "hallo"},
    "pt": {"os", "não", "você", "está", "obrigado", "olá", "muito", "também", "uma", "para", "com", "isso"},
}


# Parole che in italiano non esistono (niente «come», «me», «a», «una»: stanno in piu' lingue), per essere sicuri.
_SOLO_LORO = {
    "en": "the and you is are to of it that with this what have for your how when where who why which can could would should say tell my was were be on at we they "
          "he she not does did about please thanks thank hello good an or from by will much many there here today tomorrow need want like get make know play set tell i'm "
          "do call people one two best more most some any if but because just then than into out up it's what's don't",
    "es": "el los las es por pero muy también está gracias hola y en para cómo como cuándo cuando dónde donde cuánto cuanto qué puedes quiero tengo buenos buenas "
          "días hace esto este yo usted hay más hoy mañana cuál soy estoy eres dime pon cuántos cuántas puedo puede tiene hacer año años",
    "fr": "les est et vous pour pas avec dans une des merci bonjour je que quel quelle comment où quand combien peux veux suis sur du au aux ce cette mon nous ils "
          "elle c'est j'ai fait faire demain dis mets sont jours jour faut dois peut avez cet chez sans très après avant année",
    "de": "der die das und ist nicht sie ich mit ein eine auch danke hallo wie was wann wo kann kannst du mir bitte für auf den dem zu von wir es hast haben heute "
          "morgen wird im am wer warum viel gut sind mein meine geht gibt sag viele muss wenn oder nach zum zur jahr",
    "pt": "os não você está obrigado obrigada olá muito também uma para com isso como onde eu meu minha fazer tem são bom boa dia hoje amanhã que um por diz quantos quantas tenho dias anos",
}
_SOLO_LORO = {lingua: frozenset(parole.split()) for lingua, parole in _SOLO_LORO.items()}
_SOLO_ITALIANE = frozenset(
    "gli che di non sono della anche questo questa quello quella però ciao grazie è ho hai nel dei degli delle alla dal dalla sulla quale quali dove chi perché puoi "
    "fai dimmi voglio vorrei più adesso oggi domani ieri fammi mettimi ricordami sai c'è molto bene fare essere metti apri suona chiama scrivi leggi accendi spegni "
    "alza abbassa ferma avvia canzone traduci significa vuol".split())
# Parole che stanno anche in altre lingue, ma messe cosi' sono italiane («Come si dice how are you in tedesco?»).
_GIRO_ITALIANO = re.compile(r"\b(?:come (?:si|sta[i]?|va|mai|mi|posso|faccio|fai|fa)|si dice|in (?:inglese|tedesco|francese|spagnolo|portoghese))\b")
_SALUTI = {"hello": "en", "thanks": "en", "hola": "es", "gracias": "es", "bonjour": "fr", "merci": "fr", "hallo": "de", "danke": "de", "olá": "pt", "obrigado": "pt",
           "obrigada": "pt"}


def lingua_certa(testo: str) -> str:
    """La lingua di chi parla, solo se non c'e' dubbio che non sia italiano: en, es, fr, de, pt, «altra» (cirillico, arabo, cinese…).
    "" se e' italiano, se e' mescolato («metti the final countdown») o se non si capisce."""
    testo = fine_sito.senza((testo or "").lower().replace("’", "'"))
    oltre = sum(map(str.isalpha, "".join(re.findall(r"[^\x00-\u024f]+", testo))))   # prima si contano quelle strane, che di solito non ci sono: su un contratto incollato si perdeva mezzo secondo (30/12/2026)
    if oltre and oltre > sum(map(str.isalpha, testo)) / 2:
        return "altra"
    parole = [p for p in re.findall(r"[a-zà-öø-ÿ]+(?:'[a-z]+)?", testo) if p != "jack"]
    if len(parole) <= 1:
        return _SALUTI.get(parole[0], "") if parole else ""
    punti = {lingua: len({p for p in parole if p in loro}) for lingua, loro in _SOLO_LORO.items()}
    if any(p in _SOLO_ITALIANE for p in parole) or _GIRO_ITALIANO.search(testo) or "il" in parole and punti["fr"] < 2:
        return ""
    if re.search(r"[¿¡]", testo):   # si scrivono cosi' solo in spagnolo
        return "es"
    migliore = max(punti, key=punti.get)
    if list(punti.values()).count(punti[migliore]) != 1:
        return ""
    # «Riproduci with or without you»: un verbo italiano davanti a un titolo straniero. Finiscono in vocale quasi solo le nostre.
    nostre = [p for p in parole if len(p) >= 4 and p[-1] in ("i" if migliore in ("es", "pt") else "aio") and p not in _SOLO_LORO[migliore]]
    if parole[0] in nostre or len(parole[0]) <= 3 and parole[0] not in _SOLO_LORO[migliore] and parole[1] in nostre:
        return ""
    if migliore in ("en", "de"):
        bastano = (1 if len(parole) <= 5 else 2) + len(nostre)
    else:  # somigliano all'italiano: una parola sola non basta, a meno che sia scritta come da noi non si scrive
        bastano = 1 if len(parole) <= 2 or re.search(r"[¿¡ñãõçêâôûœáíóú]", testo) and len(parole) <= 5 else 2
    return migliore if punti[migliore] >= bastano else ""


_CHIEDE_STRANIERO = re.compile(r"^\W*(?:(?:hi|hello|hey|hola|hallo|salut|bonjour|ol[aá]|guten tag|jack|please|por favor|bitte|s'il (?:te|vous) pla[iî]t)\W+){0,3}(?:what|when|where|how|who|which|why|can|could|do|does|is|are|find|search|show|tell|give|help|i|we|qu[eé]|cu[aá]nt[oa]s?|"
                               r"cu[aá]ndo|d[oó]nde|c[oó]mo|a qu[eé]|busca|dime|quiero|necesito|quels?|quelles?|combien|comment|o[uù]|quand|est-ce|[aà] quelle|trouve|je|was|wie|wann|wo|wer|welche[rsnm]?|kann|k[oö]nnen|finde|suche|ich|quanto|onde|como|quando|a que|qual|procura|eu|preciso)\b", re.I)
_SCRITTA_DA_ALTRI = re.compile(r"^\W*(?:dear|estimad[oa]|cher|ch[eè]re|sehr geehrte|liebe|prezad[oa]|car[oa])\b", re.I)


# Le parole di chi cerca un posto o una cosa da comprare: qui, e non fra quelle della voce, perche' da sole stanno anche nei titoli («Find me»).
_DI_CHI_CERCA = {"en": frozenset("find cheap near open opening hours price prices cost costs ticket tickets flight flights train restaurant restaurants show me".split()),
                 "es": frozenset("busca buscar buscame restaurante restaurantes barato barata baratos baratas cerca abierto abierta abiertos precio precios cuesta cuestan billete billetes vuelo vuelos mejor mejores".split()),
                 "fr": frozenset("trouve trouver cherche restaurant restaurants cher près proche ouvert ouverte ouverts prix coûte billet billets vol vols horaires meilleur meilleurs moi".split()),
                 "de": frozenset("suche finde günstiges günstige günstigen billig billige restaurant restaurants nähe geöffnet preis preise kostet flug flüge öffnungszeiten ein einen".split()),
                 "pt": frozenset("procura procurar restaurante restaurantes barato barata baratos perto aberto aberta preço preços custa custam voo voos bilhete bilhetes melhor melhores um uma em".split())}


def _di_chi_cerca(testo: str) -> str:
    """«Find a cheap hotel in Rome», «busca un restaurante en Sevilla barato»: poche parole, e nessuna italiana."""
    parole = {p for p in re.findall(r"[a-zà-öø-ÿ]+", fine_sito.senza(testo).lower())}
    if parole & (_SOLO_ITALIANE | {"trovami", "cercami", "vicino", "economico", "economici", "ristorante", "ristoranti", "aperto", "aperti", "prezzo", "prezzi"}):
        return ""
    punti = {lingua: len(parole & (loro | _SOLO_LORO[lingua])) for lingua, loro in _DI_CHI_CERCA.items()}
    migliore = max(punti, key=punti.get)
    return migliore if punti[migliore] >= 2 and list(punti.values()).count(punti[migliore]) == 1 else ""


# «Cheap hotels in Rome», «trenes de Lecce a Bari mañana», «hôtel pas cher à Rome»: cercano senza fare una domanda, e cominciano con la cosa che cercano. Un titolo («Train to Busan»), una marca o un modo di dire che usiamo noi
# («flat tax 2027», «best seller», «low cost Bari Londra», «sushi all you can eat») cosi' non cominciano, o non hanno accanto le parole di chi cerca (31/12/2026, con un'AI vera: rispondeva in italiano).
_CERCA_STRANIERO = {
    "en": re.compile(r"^\W*(?:(?:the\s+)?(?:cheap(?:est)?(?!\s+monday)|nearest)\s|[a-z'-]{3,14}\s+(?:movies|films|restaurants|hotels|museums|beaches|flights|apartments)\s+(?:in|near|from|to|tonight|today|tomorrow|this|under|with)\b|(?:the\s+)?best\s+[\w-]{3,20}(?:\s+[\w-]{3,20})?\s+(?:in|near|around)\s|latest news\s|(?:hotels|hostels|rooms?|flats?|apartments?|houses|jobs|doctors?|places|events|concerts)\s+(?:in|near|for|to|on|from|around|under|with|available)\s|"
                     r"(?:trains?|buses|flights?|ferry|ferries|weather(?!\s+report)|pharmac(?:y|ies)|restaurants|movies|plumbers?|electricians?|locksmiths?|dentists?|museums|beaches|supermarkets|things to (?:do|see)|recipes? for|airport (?:shuttle|transfer|taxi|parking))\s|[^\n]{2,60}\b(?:opening (?:hours|times)|ticket prices?|near me)\W*$)", re.I),
    "es": re.compile(r"^\W*(?:(?:los\s+|las\s+)?mejores\s|(?:el\s+)?(?:tiempo|clima)\s+(?:en|hoy|mañana)\s|(?:cines?|cartelera|hoteles|hostales|habitaci(?:ón|ones)|pisos?|apartamentos|trenes|autobuses|vuelos?|restaurantes|billetes?|farmacias|farmacia (?:de guardia|abierta|en)|playas|museos|fontaneros?|películas)\s+\S)", re.I),
    "fr": re.compile(r"^\W*(?:(?:les\s+)?meilleure?s\s|le temps à\s|la météo à\s|météo\s|que faire à\s|films\s+(?:d['’]|pour\s|à\s|ce\s)|(?:cinémas?|hôtels?|hotels|chambres?|appartements?|trains?|vols?|restaurants?|billets?(?!\s+doux)|horaires?|pharmacies?|musées?|plages|plombiers?)\s+\S)", re.I),
    "de": re.compile(r"^\W*(?:(?:die\s+)?besten?\s|(?:günstige[rsn]?|billige[rsn]?|(?:kinder)?filme|kinos?\s+in|kinoprogramm|hotels|zimmer(?!\s+frei)|ferienwohnung(?:en)?|wohnung(?:en)?|züge|zug|flüge?|busse|wetter|restaurants|apotheken?|museen|strände|klempner)\s+\S)", re.I),
    "pt": re.compile(r"^\W*(?:(?:os\s+|as\s+)?melhores\s|(?:filmes|hot[eé]is|quartos|apartamentos|comboios?|trens|voos?|autocarros?|restaurantes|bilhetes?|passagens|farmácias?|previsão|tempo em|praias|museus)\s+\S)", re.I)}
# «Hotel in Rome tomorrow», «bus from Rome to Naples tonight»: queste parole sono anche nostre, e conta quello che c'e' accanto.
_ANCHE_NOSTRE = re.compile(r"^\W*(?:hotel|bus|taxi|b&b|hostel|parking)\s", re.I)
_IN_PIU_LINGUE = re.compile(r"^\W*(?:hotels|restaurants?|restaurantes|apartamentos|trains?|museums|movies|flights?)\s", re.I)   # da sole non dicono di che lingua e': «restaurant week Milano»
_ACCANTO_STRANIERE = {"en": frozenset("tomorrow tonight today cheap near nearby from weekend night nights people price prices available open sale rent under next".split()), "es": frozenset("mañana hoy barato baratos cerca noche noches personas desde precio precios".split()),
                      "fr": frozenset("demain cher près nuit nuits personnes depuis prix".split()), "de": frozenset("morgen heute günstig billig nähe nacht nächte personen nach".split()), "pt": frozenset("amanhã hoje barato perto noite noites pessoas preço preços".split())}


# Come si dice «a Roma»: fra «restaurantes en Roma» e «restaurantes em Roma», fra «restaurants in Rome» e «restaurants in Rom», la lingua la dice questo.
_NEL_POSTO = {"en": re.compile(r"\b(?:in|near|to|from)\s+(?:rome|milan|florence|venice|naples|turin|genoa|padua|mantua|syracuse|italy|tuscany|sicily|sardinia|apulia|london|paris|munich|vienna|barcelona|lisbon)\b", re.I),
              "es": re.compile(r"\sen\s+[^\W\d_]{3,}", re.I), "fr": re.compile(r"\sà\s+[^\W\d_]{3,}", re.I),
              "de": re.compile(r"\s(?:in|nach|bei)\s+(?:rom|mailand|florenz|venedig|neapel|genua|italien|sizilien|sardinien|apulien|münchen|wien|köln|zürich)\b", re.I),
              "pt": re.compile(r"\sem\s+[^\W\d_]{3,}", re.I)}
_CERCA_ITALIANO = frozenset("trovami cercami vicino economico economici economica economiche ristorante ristoranti aperto aperti aperta aperte prezzo prezzi offerte offerta orari orario stasera stanotte stamattina domattina dopodomani uscita stagione trama biglietti biglietto "
                            "migliori migliore per nuovo nuova usato usata affitto vendita camera camere volo voli treno treni settimana mese notte persone gennaio febbraio aprile maggio giugno luglio settembre ottobre novembre dicembre film ita requisiti lavoro libro libri canzone significato traduzione serie puntata attori".split())
_ALLA_NOSTRA = frozenset("roma milano napoli firenze venezia torino genova londra parigi berlino barcellona lisbona atene".split())   # «flights bari londra ryanair»: e' uno di noi


def _di_chi_cerca_una_cosa(testo: str) -> str:
    """La lingua di una ricerca senza domanda. "" = non comincia come una ricerca, c'e' una parola nostra, o non si capisce di che lingua e'."""
    from . import in_che_citta, note_tradotte   # qui: si appoggiano a mezzo programma
    parole = {p for p in re.findall(r"[a-zà-öø-ÿ]+", fine_sito.senza(testo).lower())}
    if parole & (_SOLO_ITALIANE | _CERCA_ITALIANO):
        return ""
    certa, cosi = lingua_certa(testo), [lingua for lingua, regola in _CERCA_STRANIERO.items() if regola.match(testo)]
    if not cosi:
        vicine = {x: len(parole & sue) for x, sue in _ACCANTO_STRANIERE.items()} if _ANCHE_NOSTRE.match(testo) else {}
        return certa if vicine.get(certa) else next((x for x, quante in vicine.items() if quante > 1 and not certa), "")
    nel_posto = [x for x in cosi if _NEL_POSTO[x].search(testo)]
    trovata = next((x for x in (certa, nel_posto[0] if len(nel_posto) == 1 else "", _di_chi_cerca(testo), note_tradotte._che_lingua(testo)) if x in cosi), "")
    if trovata == "en" and not certa and parole & _ALLA_NOSTRA:
        return ""
    return trovata or (cosi[0] if len(cosi) == 1 and not certa and not _IN_PIU_LINGUE.match(testo) and in_che_citta._posti(testo) else "")


def lingua_della_domanda(testo) -> str:
    """La lingua in cui ha scritto la domanda, se e' sua e non e' italiano: en, es, fr, de, pt. "" per un titolo («the final countdown»), una lettera incollata, o se non si capisce."""
    if not isinstance(testo, str) or len(testo) > 400 or "\n" in testo.strip() or len(testo.split()) < 3 or _SCRITTA_DA_ALTRI.match(testo):
        return ""
    if len(testo.split()) == 3:   # «restaurantes em Roma», «météo Rome demain»: bastano se la lingua la dicono in due
        lingua = "" if _CHIEDE_STRANIERO.match(testo.replace("’", "'")) else _di_chi_cerca_una_cosa(testo)
        return lingua if lingua and (_NEL_POSTO[lingua].search(testo) or _ACCANTO_STRANIERE[lingua] & set(testo.lower().strip(" ?!.").split())) else ""
    if not _CHIEDE_STRANIERO.match(testo.replace("’", "'")):
        return _di_chi_cerca_una_cosa(testo) if len(testo) <= 120 else ""
    return certa if (certa := lingua_certa(testo) or _di_chi_cerca(testo)) in ("en", "es", "fr", "de", "pt") else ""


def lingua_del_testo(testo: str) -> str:
    """Indovina la lingua di una frase contando le parole piu' comuni (basta per scegliere la voce)."""
    parole = re.findall(r"[a-zà-öø-ÿ]+", fine_sito.senza(testo).lower())
    certa = lingua_certa(testo)
    if certa == "altra" or certa and len(parole) >= 4:  # piu' corta puo' essere un titolo: la voce non cambia a meta' risposta
        return certa
    if len(parole) < 3:
        return "it"
    punti = {l: sum(p in insieme for p in parole) for l, insieme in _PAROLE.items()}
    migliore = max(punti, key=punti.get)
    return migliore if punti[migliore] > punti["it"] and punti[migliore] >= 2 else "it"


def voce_per(testo: str, voce: str) -> str:
    """La voce di riserva (edge-tts) per questo testo: italiana, o multilingue se il testo e' in un'altra lingua."""
    genere = genere_di(voce)
    return _TIMBRI[voce_valida(voce)][0] if lingua_del_testo(testo) == "it" else _MULTILINGUE[genere]


class VoceError(Exception):
    pass


# Un riquadro della risposta (```tipo … ```), anche rimasto aperto: la voce puo' ricevere il testo a pezzi.
_RIQUADRO = re.compile(r"^[ \t]*```[ \t]*([\w+#.-]*)[^\n`]*\n(.*?)(^[ \t]*```[ \t]*$|\Z)", re.S | re.M)


def _leggi_riquadro(m: re.Match) -> str:
    """Una mail o una traduzione pronta si legge, una scelta con le sue opzioni, le proposte sotto la risposta no; un quiz e il
    codice si nominano soltanto. I tipi sono quelli di static/interattivi.js."""
    tipo, dentro, chiuso = m[1].lower(), m[2], m[3]
    if tipo == "testo" or (not tipo and not chiuso):  # senza tipo e aperto: la fine di un riquadro cominciato nel pezzo prima
        return dentro
    if tipo in ("suggerimento", "suggerimenti", "seguito"):
        return " "
    if tipo in ("quiz", "questionario"):
        return " (il quiz è in chat) "
    if tipo == "opera":  # la scheda di un sito o di un'app
        return " "
    if tipo in ("scelta", "scelte", "opzioni"):
        righe = [r.strip() for r in dentro.splitlines() if r.strip()]
        opzioni = ", ".join(r.lstrip("-• ") for r in righe if r[0] in "-•")
        return " " + " ".join([*(r for r in righe if r[0] not in "-•"), opzioni + "."]) + " "
    return " (ti ho scritto del codice in chat) "


# Una voce di elenco: «- latte», «• uova», «* pane», «1. Mescola», «2) Inforna».
_VOCE_ELENCO = re.compile(r"^[ \t]*(?:[-•*+]|\d{1,3}[.)])[ \t]+(?=\S)")


def _pause_negli_elenchi(t: str) -> str:
    """Lette una dopo l'altra, le voci di un elenco finivano attaccate («latte uova pane»): ognuna chiude con una virgola
    (un punto se e' una frase lunga o l'ultima dell'elenco), cosi' la voce fa una pausa tra l'una e l'altra."""
    righe = t.split("\n")
    piene = [i for i, riga in enumerate(righe) if riga.strip()]
    for n, i in enumerate(piene):
        voce = _VOCE_ELENCO.match(righe[i])
        if not voce:
            continue
        corpo = righe[i].rstrip("*_`~ \t")  # «- **Latte**» -> la virgola va prima degli asterischi
        if len(corpo) <= voce.end() or corpo[-1] in ".,;:!?…":  # «* * *» (una riga di separazione) o gia' chiusa
            continue
        ancora = n + 1 < len(piene) and _VOCE_ELENCO.match(righe[piene[n + 1]])
        segno = "," if ancora and len(corpo) - voce.end() <= 40 else "."
        righe[i] = corpo + segno + righe[i][len(corpo):]
    return "\n".join(righe)


def testo_parlabile(testo: str) -> str:
    """Toglie dal testo quello che non ha senso leggere: codice, link, markdown, media."""
    t = _RIQUADRO.sub(_leggi_riquadro, testo or "")
    t = re.sub(r"```[^\n]*?```", " (ti ho scritto del codice in chat) ", t)
    t = _pause_negli_elenchi(t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r" ?\[[\w-]+(?:\.[\w-]+)+\]\([^)]*\)", "", t)  # la fonte accanto a un dato (a_fondo.py) si vede, non si legge
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[*_#>`|~]+", " ", t)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)
    return re.sub(r"\s+", " ", t).strip()[:4000]


# Quando Google dice che la quota e' finita (o non risponde) non lo si richiama fino a quest'ora:
# intanto parla subito la voce di riserva, senza far aspettare l'utente.
_gemini_fermo_fino = 0.0
# Una pausa piu' lunga di cosi' non e' un intoppo di un momento: le voci naturali sono ferme (quota finita, chiave
# o nome del modello sbagliati) e l'app lo deve poter dire (naturali_disponibili, /api/voce/voci).
_PAUSA_BREVE = 120


def naturali_disponibili() -> bool:
    """Le 8 voci naturali possono parlare adesso? False senza chiave o quando il servizio e' fermo per un bel po':
    in quel caso si sente la voce di riserva (una donna e un uomo), e l'app lo dice invece di tacerlo."""
    return bool(config.GOOGLE_API_KEY) and _gemini_fermo_fino - time.time() <= _PAUSA_BREVE


def di_riserva(audio: bytes) -> bool:
    """Questo audio l'ha detto la voce di riserva (mp3) e non quella scelta (wav)?"""
    return bool(audio) and audio[:4] != b"RIFF"


def _wav(pcm: bytes, frequenza: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(frequenza)
        w.writeframes(pcm)
    return buf.getvalue()


# Una sola connessione con le voci di Google, riusata frase dopo frase (come per le trascrizioni, attachments.py):
# aprirne una nuova per ogni frase costava ogni volta la stretta di mano col server, cioe' attesa in piu' prima di
# sentire Jack. Resta aperta un minuto e mezzo, piu' di quanto passa tra due risposte di una conversazione a voce.
_SERVER_GOOGLE = "https://generativelanguage.googleapis.com"
_CLIENT_VOCE: tuple[asyncio.AbstractEventLoop, httpx.AsyncClient] | None = None


def _client_voce() -> httpx.AsyncClient:
    global _CLIENT_VOCE
    ciclo = asyncio.get_running_loop()
    attuale = _CLIENT_VOCE
    if attuale is None or attuale[0] is not ciclo or attuale[1].is_closed:
        attuale = (ciclo, httpx.AsyncClient(timeout=httpx.Timeout(12, connect=4),
                                            limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=90)))
        _CLIENT_VOCE = attuale
    return attuale[1]


async def _chiedi_a_google(url: str, corpo: dict, attesa: float = 12.0) -> httpx.Response:
    """Se Google aveva appena chiuso la connessione tenuta aperta (dopo una pausa lunga) si riprova una volta con una
    nuova, invece di far parlare la voce di riserva per mezzo minuto."""
    intestazioni = {"x-goog-api-key": config.GOOGLE_API_KEY}
    tempo = httpx.Timeout(attesa, connect=4)
    try:
        return await _client_voce().post(url, json=corpo, headers=intestazioni, timeout=tempo)
    except (httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError):
        return await _client_voce().post(url, json=corpo, headers=intestazioni, timeout=tempo)


async def scalda() -> None:
    """Apre in anticipo la connessione con le voci di Google mentre si trascrive quello che hai detto: cosi' la prima
    frase della risposta non aspetta la stretta di mano. Non chiede niente al servizio (non tocca la quota)."""
    if not config.GOOGLE_API_KEY or time.time() < _gemini_fermo_fino:
        return
    try:
        await _client_voce().get(_SERVER_GOOGLE + "/", timeout=httpx.Timeout(4))
    except httpx.HTTPError:
        pass  # la frase vera aprira' la sua


async def _parla_gemini(testo: str, voce: str) -> bytes | None:
    """Wav con la voce di Google, o None (niente chiave, quota finita, errore: si usa la riserva).
    Si manda solo il testo da dire: un'istruzione davanti verrebbe letta ad alta voce."""
    global _gemini_fermo_fino
    if not config.GOOGLE_API_KEY or time.time() < _gemini_fermo_fino:
        return None
    nome = voce.removeprefix("gemini-")
    url = f"{_SERVER_GOOGLE}/v1beta/models/{MODELLO_GEMINI}:generateContent"
    corpo = {"contents": [{"parts": [{"text": testo}]}],
             "generationConfig": {"responseModalities": ["AUDIO"],
                                  "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": nome}}}}}
    # Un testo lungo (tutto un messaggio da leggere ad alta voce) si prepara in piu' tempo: l'attesa massima cresce con
    # la lunghezza. Prima erano 12 secondi per tutti: un messaggio lungo non arrivava mai in tempo e, peggio, faceva
    # parlare la voce di riserva per mezzo minuto a TUTTI. Se un testo lungo non ce la fa, la riserva vale solo per lui.
    attesa = min(90.0, 12.0 + len(testo) * 0.02)
    try:
        r = await _chiedi_a_google(url, corpo, attesa)
    except httpx.HTTPError as exc:
        if isinstance(exc, (httpx.ReadTimeout, httpx.WriteTimeout)) and len(testo) > 400:
            print(f"[voce] un testo di {len(testo)} caratteri non e' arrivato in {int(attesa)} secondi: lo dice la riserva")
            return None
        _gemini_fermo_fino = time.time() + 30
        print(f"[voce] voci naturali non raggiungibili ({type(exc).__name__}): per 30 secondi parla la voce di riserva")
        return None
    # Ogni passaggio alla riserva resta scritto nei log: prima succedeva in silenzio, e un nome di modello sbagliato
    # o una chiave scaduta non si notavano mai (si sentiva solo una voce diversa).
    if r.status_code == 429:
        # Quota finita: Google dice quando riprovare (per quella del giorno, molte ore).
        attesa = 60.0
        try:
            for d in r.json().get("error", {}).get("details", []):
                if "retryDelay" in d:
                    attesa = float(str(d["retryDelay"]).rstrip("s"))
        except (ValueError, TypeError, AttributeError):
            pass
        attesa = min(max(attesa, 20.0), 6 * 3600)
        _gemini_fermo_fino = time.time() + attesa
        print(f"[voce] voci naturali: quota finita, per {int(attesa)} secondi parla la voce di riserva")
        return None
    if r.status_code >= 400:
        # 401, 403 e 404 (chiave o nome del modello sbagliati) non passano da soli: inutile riprovare ogni minuto.
        attesa = 600 if r.status_code in (401, 403, 404) else 60
        _gemini_fermo_fino = time.time() + attesa
        print(f"[voce] voci naturali: il servizio ha risposto {r.status_code}, per {attesa} secondi parla la voce di riserva")
        return None
    try:
        parte = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
        dati = base64.b64decode(parte["data"])
    except (KeyError, IndexError, ValueError, TypeError):
        return None
    if not dati:
        return None
    if dati[:4] == b"RIFF":
        return dati
    frequenza = int((re.search(r"rate=(\d+)", parte.get("mimeType", "")) or [None, 24000])[1])
    return _wav(dati, frequenza)


async def _parla_riserva(pulito: str, voce: str) -> bytes:
    import edge_tts

    dati = bytearray()
    _, tono, ritmo = _TIMBRI[voce_valida(voce)]
    try:
        async for pezzo in edge_tts.Communicate(pulito, voce_per(pulito, voce), rate=ritmo, pitch=tono).stream():
            if pezzo["type"] == "audio":
                dati.extend(pezzo["data"])
    except Exception as exc:  # rete o servizio non raggiungibile
        raise VoceError("La voce non è disponibile in questo momento: riprova tra poco.") from exc
    if not dati:
        raise VoceError("La voce non ha prodotto audio: riprova.")
    return bytes(dati)


async def parla(testo: str, voce: str = VOCE_PREDEFINITA, velocita: str = "normale") -> bytes:
    """Audio della frase: wav con la voce scelta (Google) o, se non si puo', mp3 con la voce di riserva.
    velocita' e' ignorata (resta per chi la manda ancora): il ritmo e' sempre quello naturale."""
    pulito = testo_parlabile(testo)
    if not pulito:
        raise VoceError("Niente da leggere.")
    voce = voce_valida(voce)
    audio = await _parla_gemini(pulito, voce)
    return audio if audio else await _parla_riserva(pulito, voce)


def tipo_audio(audio: bytes) -> str:
    return "audio/wav" if audio[:4] == b"RIFF" else "audio/mpeg"


async def _trascrivi_cloudflare(dati: bytes, lingua: str, aiuto: attachments.Aiuto = attachments.SENZA_AIUTO) -> tuple[str, str]:
    """(testo, lingua riconosciuta), come la trascrizione principale."""
    url = (f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}"
           "/ai/run/@cf/openai/whisper-large-v3-turbo")
    corpo = {"audio": base64.b64encode(dati).decode()}
    if lingua != "auto":
        corpo["language"] = lingua
    if suggerito := attachments.suggerimento(lingua, aiuto):
        corpo["initial_prompt"] = suggerito  # «Ciao Jack» e non «cia»
    async with httpx.AsyncClient(timeout=attachments.attesa_trascrizione(len(dati) * 4 // 3)) as client:
        r = await client.post(url, json=corpo, headers={"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"})
    if r.status_code >= 400:
        raise VoceError(f"Cloudflare {r.status_code}: {r.text[:150]}")
    d = r.json()
    risultato = d.get("result") if isinstance(d, dict) else None
    if not isinstance(risultato, dict):
        return "", lingua
    info = risultato.get("transcription_info") if isinstance(risultato.get("transcription_info"), dict) else {}
    durata = info.get("duration")
    neuroni.segna_voce(durata if isinstance(durata, (int, float)) else 10)
    return attachments._testo_parlato(risultato), str(info.get("language") or lingua).lower()


async def _trascrivi_mistral(dati: bytes, nome_file: str, lingua: str) -> tuple[str, str]:
    """Ultima riserva (Voxtral di Mistral): sul piano gratuito Mistral puo' usare le richieste per addestrarsi, per
    questo arriva solo dopo le altre due, quando la voce altrimenti non funzionerebbe affatto."""
    dati_form = {"model": "voxtral-mini-latest"}
    if lingua != "auto":
        dati_form["language"] = lingua
    async with httpx.AsyncClient(timeout=attachments.attesa_trascrizione(len(dati))) as client:
        r = await client.post("https://api.mistral.ai/v1/audio/transcriptions", data=dati_form,
                              files={"file": (nome_file or "voce.webm", dati)},
                              headers={"Authorization": f"Bearer {config.MISTRAL_API_KEY}"})
    if r.status_code >= 400:
        raise VoceError(f"Mistral {r.status_code}: {r.text[:150]}")
    d = r.json()
    if not isinstance(d, dict):
        return "", lingua
    return str(d.get("text") or "").strip(), str(d.get("language") or lingua).lower()


def trascrizione_attiva() -> bool:
    return bool(config.GROQ_API_KEY or (config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN)
                or config.MISTRAL_API_KEY)


async def _con_correzioni(servizio, lingua: str, aiuto: attachments.Aiuto = attachments.SENZA_AIUTO) -> str:
    """Le stesse correzioni per le riserve: la frase corta capita in spagnolo si rifa' in italiano, e le frasi
    inventate sul silenzio si buttano. Prima valevano solo per il primo servizio."""
    testo, riconosciuta = await servizio(lingua)
    if attachments.da_rifare_in_italiano(lingua, riconosciuta, testo, aiuto.attesa):
        try:
            testo, _ = await servizio("it")
        except (VoceError, httpx.HTTPError, ValueError):
            pass  # resta la prima: meglio quella che niente
    return attachments.pulisci_trascrizione(testo, aiuto)


async def trascrivi(dati: bytes, nome_file: str = "voce.webm", lingua: str = "auto", aiuto: attachments.Aiuto = attachments.SENZA_AIUTO) -> str:
    """lingua "auto": la capisce da sola (con l'italiano favorito sulle frasi corte). Tre servizi uno dopo l'altro:
    il 22/12 Groq e Cloudflare erano finiti insieme e la voce non capiva piu' niente (errore 503). Qualunque
    problema di uno (anche la rete o un servizio bloccato) fa passare subito al successivo."""
    errori: list[str] = []
    if config.GROQ_API_KEY:
        try:
            return await attachments.transcribe_audio(dati, nome_file, lingua, aiuto)
        except (attachments.AttachmentError, httpx.HTTPError, ValueError) as exc:
            errori.append(f"Groq: {exc}")
    if config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN:
        try:
            return await _con_correzioni(lambda l: _trascrivi_cloudflare(dati, l, aiuto), lingua, aiuto)
        except (VoceError, httpx.HTTPError, ValueError) as exc:
            errori.append(str(exc) or repr(exc))
    if config.MISTRAL_API_KEY:
        try:
            return await _con_correzioni(lambda l: _trascrivi_mistral(dati, nome_file, l), lingua, aiuto)  # a lui i nomi non si mandano
        except (VoceError, httpx.HTTPError, ValueError) as exc:
            errori.append(str(exc) or repr(exc))
    if errori:
        print("[voce] trascrizione non riuscita: " + " | ".join(e[:220] for e in errori), file=sys.stderr)
        raise VoceError("Non sono riuscito a capire: riprova tra un attimo.")
    print("[voce] per trascrivere serve GROQ_API_KEY (gratis su console.groq.com) o Cloudflare nelle impostazioni del server")
    raise VoceError("Capire la voce non è ancora attivo su questo Jack.")
