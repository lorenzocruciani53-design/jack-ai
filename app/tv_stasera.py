"""«Cosa danno stasera in tv?», nella chat normale: la guida la legge il server da una pagina sola, e l'elenco coi canali e le ore lo scrive l'app, senza AI.

Con un'AI vera, dai pezzetti di un motore di ricerca (31/12/2026): da 7 a 28 secondi, canali mischiati e orari diversi ogni volta. La guida intera sta in superguidatv.it, una cosa per riga (il canale, l'ora, il titolo, il tipo), e si legge in un secondo.
Vuole un consiglio («che mi guardo stasera in tv?»), o c'è una parola che qui non si capisce: gli stessi dati vanno davanti all'AI (Voluta.consiglio, per_l_ai). Un altro giorno, il pomeriggio, Sky e le piattaforme a pagamento, una pagina chiusa o di
un altro giorno: None, e si cerca come prima. Fuori non esce niente di quello che ha scritto l'utente. Sta sul server."""
from __future__ import annotations

import asyncio
import datetime
import re
import time
from types import SimpleNamespace
from typing import NamedTuple

from . import cerca_bene, giorno_giusto, lavoro_pc, note_tradotte, pagine_dirette, programma_film, siti_lenti, webpage

_CASA = "https://www.superguidatv.it"
ATTESA, RICORDATI, ADESSO_VALE = 6, 1200, 300   # secondi: per leggere, quanto vale una pagina già letta, e quella di «adesso»
QUANTI, DI_UN_TIPO = 15, 18                     # i canali in un elenco: i principali, o tutti quelli che hanno un film
_LETTE: dict[str, tuple[float, datetime.date, dict]] = {}   # per ogni pagina, l'ultima letta


class Voluta(NamedTuple):
    giorno: datetime.date
    fascia: str = ""                # "" tutta la sera, "seconda", "adesso", "dopo" e "alle" con la loro ora
    ora: int = 0                    # in minuti: 1290 = 21:30, 1470 = mezzanotte e mezza
    canali: tuple[str, ...] = ()    # come si chiamano in _CANALI; () = tutti
    tipo: str = ""                  # "film", "serie", "sport", "bambini"
    consiglio: bool = False         # vuole un parere, o ha detto qualcosa che qui non si capisce: risponde l'AI, con per_l_ai davanti
    lingua: str = ""                # quella della domanda, come in note_tradotte: "" = italiano


class Lette(NamedTuple):
    canali: dict                    # {"Rai 1": [(1260, "L'Anno che Verrà", "Show")]}, in ordine di canale; l'ora in minuti, dopo mezzanotte oltre 1440
    url: str


# Il numero del telecomando e il nome: nella pagina di domani e in quella di adesso c'è solo «Ch. 1». Le televendite e le radio non ci sono apposta.
_CANALI = {n: nome for da, nomi in ((1, "Rai 1|Rai 2|Rai 3|Rete 4|Canale 5|Italia 1|La7|TV8|Nove"), (20, "20 Mediaset|Rai 4|Iris|Rai 5|Rai Movie|Rai Premium|Cielo|Twenty Seven|TV2000|La7 Cinema|La 5|Real Time"), (33, "Food Network|Cine34|Focus"),
                                    (37, "Discovery|Giallo|Top Crime|Boing|K2|Rai Gulp|Rai Yoyo|Frisbee"), (46, "Cartoonito|Super!|Rai News 24|Italia 2|Sky TG24|TGcom24|DMAX"), (54, "Rai Storia|Mediaset Extra|HGTV"), (58, "Rai Sport|Discovery Turbo|Sportitalia"),
                                    (64, "SuperTennis")) for n, nome in enumerate(nomi.split("|"), da)}
_DEI_BAMBINI = ("Boing", "K2", "Rai Gulp", "Rai Yoyo", "Frisbee", "Cartoonito", "Super!")
_stretto = lambda nome: re.sub(r"[^a-z0-9]", "", nome.lower())  # noqa: E731
_NUMERI = {**{str(n): (nome,) for n, nome in _CANALI.items()}, **{p: (_CANALI[n],) for n, p in enumerate("uno due tre quattro cinque sei sette otto".split(), 1)}, "venti": (_CANALI[20],)}   # «sul 5», «sul due»
_DETTI = {**_NUMERI, **{_stretto(nome): (nome,) for nome in _CANALI.values()}, "rai": ("Rai 1", "Rai 2", "Rai 3"), "mediaset": ("Rete 4", "Canale 5", "Italia 1"),
          **{p: (_CANALI[n],) for n, p in ((1, "raiuno"), (2, "raidue"), (3, "raitre"), (4, "retequattro"), (5, "canalecinque"), (6, "italiauno"), (7, "lasette"), (21, "raiquattro"), (23, "raicinque"), (30, "lacinque"), (20, "mediaset20"), (48, "rainews"), (49, "italiadue"), (51, "tgcom"))}}
_ANCHE_PAROLE = frozenset("nove cielo focus giallo super frisbee iris".split())   # canali solo dopo «su» o «canale»: «un film giallo» no
_SU = frozenset("su sul sull sulla sui canale canali on auf sur en em".split())

# ------------------------------------------------------------------ che cosa vuole

_OGGI = re.compile(r"\b(?:(?:di |in )?(?:questa|sta) (?:sera|notte)|stasera|stanotte|oggi|tonight|this evening|today|heute|ce soir|cette nuit|aujourd'hui|esta (?:noche|noite)|hoy|hoje)\b")
_DOMANI = re.compile(r"\b(?:domani|tomorrow|morgen|demain|manana|amanha)\b")
_UNA_DATA = re.compile(rf"\b(?:(?:il|di|del) |l')?(?:(?:lune|marte|mercole|giove|vener)di|sabato|domenica|\d{{1,2}}[°º]? (?:{'|'.join(giorno_giusto.MESI)})(?: \d{{4}})?)\b")
_ORE = {"mezzanotte": 24, "midnight": 24, "mitternacht": 24, "minuit": 24, "medianoche": 24, "una": 25, "otto": 20, "nove": 21, "dieci": 22, "undici": 23}
_ALLE = re.compile(rf"\b(?:(?P<dopo>dopo|dalle|dall'|after|from|nach|ab|apres|despues de|depois da)|alle|all'|verso|ore|at|um|as|a(?= mezza| las | \d))(?: le| l'| las| la| ore|s)? ?(?P<h>\d{{1,2}}|{'|'.join(_ORE)})(?:(?:[:.,h]| e )(?P<m>[0-5]\d|mezz[ao]))?(?: ?(?:p\.?m\.?|h|uhr|ore|di sera|in poi|onwards))*(?![\w:])")
_DI_SERA = re.compile(r"ser[ae]|\dp|\d p\.?m|night|evening|abend|soir|noche|noite")
_FASCE = (("", re.compile(r"\b(?:(?:in |di )?prima serata|prime ?time|dopo cena)\b")), ("seconda", re.compile(r"\b(?:(?:in )?(?:seconda|tarda) serata|tarda sera|piu tardi|late (?:night|evening)|later)\b")),
          ("adesso", re.compile(r"\b(?:adesso|sta(?:nno)? (?:anda|da|face|trasmette)ndo|(?:in questo|al) momento|(?<!che )(?<!')ora|right now|now|jetzt|gerade|en ce moment|maintenant|ahora(?: mismo)?|agora)\b")))
# Parla della tv, e la guida di stasera non gli serve: le piattaforme, i guasti, che cosa comprare, chi conduce, quello che ha già visto, un altro lavoro da fare.
_NO = re.compile(r"\b(?:netflix|prime video|amazon|raiplay|disney\w*|dazn|sky|play|plus|now tv|infinity|paramount|pluto|timvision|stream\w*|canon[ei]|abbonament\w+|disdett\w+|frequenz\w+|(?:ri)?sintonizz\w+|telecomand\w+|decoder|antenn\w+|parabol\w|satellit\w+|accend\w+|acces[ao]|spegn\w+|"
                 r"spent[ao]|rott[aoe]|funzion\w+|schermo|pollici|smart|oled|qled|hdmi|compr(?:o|a|are|arla|at[oa]|iamo)|acquist\w+|prezz\w+|cost(?:a|ano|o|i|are)|quant[oiae]|offert[ae]|scont[oi]|che tempo fa|meteo|conduc\w+|condurr\w+|conduttor\w+|presenta\w*|attor[ei]|attric[ei]|cast|trama|vint[oa]|"
                 r"vinc\w+|vist[oaie]|sentit[oa]|dett[oa]|fatt[oa]|era|erano|hanno|faccio|un danno|danni|perche|chi|come|non|registr\w+|ricord\w+|avvis\w+|promemoria|scriv\w+|crea(?:mi|re)?|mand(?:a|ami|ale|alo|are|agli)|invi(?:a|ami|are|alo)|prenot\w+|traduc\w+|calcol\w+|"
                 r"mangi\w*|cen[ao]|cucin(?:o|are|iamo)|cinema|teatro|radio|pomeriggio|mattin\w+|stamattina|pranzo|serie [abc](?! puntate)|morning|afternoon|buy|remote|broken|turn|subscription|licen[sc]e)\b")
_MODI = re.compile(r"\b(?:fammi vedere|fai vedere|show me|buona sera|per favore|non (?:so|sappiamo)|si ved(?:e|ono)|(?:ci|quali) sono|a che ora|what time|chi(?= (?:la )?trasmette\b)|come si (?:chiama|intitola)|(?:vedere|vedi|guarda|guardare|controlla\w*|cerca\w*|leggi(?:mi)?|trova(?:mi)?|elencami)(?= (?:che|cosa|cos|quali?|la guida|i (?:programmi|film))\b))\b")
_IN_TV = re.compile(r"\b(?P<sua>palinsest[oi]|fernsehprogramm|in (?:chiaro|onda)|(?:sul )?digitale terrestre|sul digitale|tv (?:guide|listings?|schedule))\b|\b(?:(?P<in>in|alla|on|im|a la|en la|na|guida|programm\w+|films?) )?(?:tv|tele|tivu|televisione|television|televisao|fernsehen)\b")
_GUIDA = re.compile(r"\b(?:danno|daranno|dara|fa|fanno|faranno|mettono|mandano|trasmett\w+|dando|facendo|passano|programm[aio]|programmazione|palinsest[oi]|guida|in onda|inizia\w*|cominc\w+|a che ora|c'e|ci sono|what'?s|guide|listings?|schedule|showing|playing|lauft|laufen|kommt|gibt|\w*programm|passe|y a|ponen|hay)\b")
_TIPI = {"film": re.compile(r"\b(?:films?|pellicol[ae]|movies?|filmes?|peliculas?)\b"), "serie": re.compile(r"\b(?:serie(?: tv| televisiv[ae])?|telefilm|fiction|soap(?: opera)?|sit ?com|series|serien)\b"), "sport": re.compile(r"\b(?:sport|partit[ae]|calcio|match|football|fussball|futbol|futebol)\b"),
         "bambini": re.compile(r"\b(?:(?:per|dei) (?:i )?)?(?:bambin[ioe]|bimb[oi]|piccoli|kids|children|kinder|enfants|ninos|criancas)\b|\b(?:cartoni(?: animati)?|cartoons?)\b")}
_CONSIGLIO = re.compile(r"\b(?:guard\w+|ved(?:o|e|ere|iamo|ersi|erci|ermi|rei)|consigl\w+|sugger\w+|propon\w+|bell[oaie]|bel|buon[oaie]?|interessant[ei]|divertent[ei]|carin[oaie]|meglio|miglior\w*|merita\w*|vale la pena|qualcosa|watch\w*|good|best|recom\w+|worth|something|sehen|gut\w*|empf\w+|"
                        r"regarder|voir|conseill\w+|ver|buen\w+|mejor\w*|bom|boa|melhor\w*|assistir)\b")
_CHIEDE = frozenset("che cosa cos quale quali qual c ci danno fanno mettono trasmettono dimmi consigliami consigli suggeriscimi suggerisci what which is are any was welche que qu quel quels quelle quelles o".split())
_SI_CAPISCE = _CHIEDE | frozenset("""a ad ai agli al alla alle allo anche circa con d da dai dal dalla dammi daranno dara de dei degli del dell della delle di dici dire dirmi dove e ed elenco essere fa fai fammi faranno gli grazie guida i il in inizia iniziano comincia cominciano intorno l la le lista lo
mandano me mi mostrami ne nei nel nella hd oh ok onda ora ore orari passa passano per po posso possiamo potrei prego programma programmi programmazione puoi potresti qualche quando quello questo sai sapere sapresti se sera serata si sta su sui sul sull sulla sulle trasmette trasmetteranno ti tutti tutto tutte un una va
vanno vorrei voglio canale canali ciao buonasera buongiorno ehi hey allora scusa jack principali notte s on the there whats some show shows program programs programme programmes guide listing listings schedule channel channels night evening at of for please tell can you to and showing playing do does time
lauft laufen kommt kommen gibt es im auf dem den der die das programm abend nacht welcher uhr um und mir bitte est ce y quoi passe passent t sont les des au sur chaine chaines du et hay ponen echan dan en el los noche por programacion programacao guia cuales son cadena canal dao passam na no as os quais sao ha noite
italian italiana italiano italiani italiane italy italia""".split())
_E_DOPO = frozenset("dopo poi then after that danach dann apres despues luego depois".split())


def _adesso() -> int:
    ora = cerca_bene.ADESSO.get() or datetime.datetime.now()
    return ora.hour * 60 + ora.minute


def _a_che_ora(m, di_sera: bool) -> int:
    """In minuti. 0 = prima delle 20:30, che nella pagina non c'è."""
    h = _ORE.get(m["h"]) or int(m["h"]) or 24
    h += 24 if h < 5 else 12 if 6 < h < 12 and di_sera else 0
    ora = h * 60 + (30 if (m["m"] or "").startswith("mezz") else int(m["m"] or 0))
    return ora if (1140 if m["dopo"] else 1230) <= ora < 1740 else 0


def _un_canale(altre: list[str], prima: str, sotto: bool, di_sera: bool) -> int:
    """Quante delle prossime parole sono un canale: «rai 1», «raiuno», «sky tg 24». «Cielo» e «5» solo dopo «su»; «la 7» e «rai» anche se parla di stasera («ora la 7» è un esercizio)."""
    for n in (3, 2, 1):
        d = "".join(altre[:n])
        if d in _DETTI and (prima in _SU or d not in _NUMERI and (sotto or d not in _ANCHE_PAROLE and (di_sera or altre[0] != "la" and d not in ("rai", "mediaset")))):
            return n
    return 0


def _pezzi(frase, sotto: bool = False) -> SimpleNamespace | None:
    """La frase, un pezzo alla volta: quello che resta è in «ignote». None = di sicuro non è la guida di oggi o di domani. sotto: sotto a un elenco dei canali, dove «e Cielo?» è il canale."""
    t = " ".join(str(frase or "").split())
    if not 2 < len(t) <= 160 or "+" in t or lavoro_pc._INDIRIZZO.search(t):   # «Disney+», «Discovery+»
        return None
    intera, giorni, oggi = programma_film._liscio(t), programma_film.che_giorni(t), cerca_bene.oggi_da_lui()
    domani, parole = oggi + datetime.timedelta(1), re.findall(r"[a-z0-9]+", intera)
    r, dice_oggi = _OGGI.subn(" ", intera)
    r, dice_domani = _DOMANI.subn(" ", r)
    giorno = giorni[0] if giorni else domani if dice_domani else oggi if dice_oggi else None
    if len(giorni) > 1 or dice_oggi and giorno != oggi or giorno not in (None, oggi, domani):   # «stasera e domani» sono due elenchi
        return None
    r, fascia, ora = _MODI.sub(" ", _UNA_DATA.sub(" ", r) if giorni else r), None, 0
    if m := _ALLE.search(r):
        if not (ora := _a_che_ora(m, sotto or bool(_DI_SERA.search(intera)) or giorno != domani and _adesso() >= 840)):
            return None
        fascia, r = "alle" if not m["dopo"] else "dopo" if ora >= 1245 else "", r[:m.start()] + " " + r[m.end():]
    for quale, forma in _FASCE:
        r, c_e = forma.subn(" ", r)
        fascia = quale if c_e and fascia is None else fascia
    if notte := fascia is None and bool({"stanotte", "notte", "nuit", "nacht"} & set(parole)):
        fascia, ora = "dopo", 1380
    canali, resto, altre = [], [], re.findall(r"[a-z0-9]+", r)
    while altre:
        n = _un_canale(altre, resto[-1] if resto else "", sotto, "sera" in intera)
        canali += [c for c in _DETTI["".join(altre[:n])] if c not in canali] if n else []
        resto += [] if n else altre[:1]
        altre = altre[n or 1:]
    r = " ".join(resto)
    if _NO.search(r) or fascia == "adesso" and giorno == domani:
        return None
    giorno, tipi = oggi if fascia == "adesso" else giorno, [tipo for tipo, forma in _TIPI.items() if forma.search(r)]
    for forma in (_TIPI["serie"], _TIPI["sport"], _TIPI["bambini"]):   # «serie tv» non dice che la vuole in tv
        r = forma.sub(" ", r)
    guida = bool(_GUIDA.search(intera))
    in_tv = max((2 if m["in"] or m["sua"] else 1 for m in _IN_TV.finditer(r)), default=2 if guida and re.search(r"\b(?:prima|seconda|tarda) serata\b", intera) else 0)   # «e in seconda serata?» da sola viene dopo qualcosa
    r, consiglio = _CONSIGLIO.subn(" ", _TIPI["film"].sub(" ", _IN_TV.sub(" ", r)))
    return SimpleNamespace(giorno=giorno, fascia=fascia, ora=ora if fascia in ("dopo", "alle") else 0, canali=tuple(canali), tipi=tipi, in_tv=in_tv, parole=parole, consiglio=bool(consiglio), ignote=[p for p in r.split() if p not in _SI_CAPISCE],
                           guida=guida, notte=notte, chiede="?" in t or bool(_CHIEDE & set(parole[:5])))


def vuole(frase) -> Voluta | None:
    """None = non chiede che cosa c'è in tv oggi o domani sera: decide chi viene dopo."""
    if not (p := _pezzi(frase)):
        return None
    sport, quando, parole = p.tipi == ["sport"], p.giorno or p.fascia is not None, set(p.parole)
    dove_si_vede = p.tipi and {"canale", "trasmettono", "trasmette"} & parole or sport and {"dove", "danno", "fanno"} & parole and "ora" not in parole   # «su che canale è la partita?», e la tv non l'ha detta
    if not (p.canali or p.in_tv or dove_si_vede) or "quando" in parole and not p.giorno or "dove" in parole and not sport:
        return None
    if sport:   # «la partita del Lecce»: potrebbe essere a pagamento, e qui ci sono solo i canali in chiaro
        consiglio, buona = False, not p.ignote and (p.chiede or not p.consiglio)
    elif consiglio := bool(p.consiglio or p.ignote or len(p.tipi) > 1):
        buona = (p.canali or p.in_tv == 2) and (quando or not p.ignote) and (p.tipi or p.parole[0] in ("un", "una", "qualcosa", "qualche") or p.chiede and (p.guida or p.consiglio)) and len(p.ignote) < 6 and not any(x.isdigit() for x in p.ignote)
    else:
        buona = quando or (p.guida or p.tipi) and p.in_tv != 1
    if not buona:
        return None
    oggi, fascia, adesso = cerca_bene.oggi_da_lui(), p.fascia, _adesso()
    if (p.giorno or oggi) == oggi and not p.canali and (fascia is None or p.notte) and (adesso >= 1350 or adesso < 300 and (fascia or not p.giorno)):
        fascia = "adesso"   # dalle 22:30 la prima serata è a metà: conta quello che c'è adesso
    return Voluta(p.giorno or oggi, fascia or "", p.ora if fascia != "adesso" else 0, p.canali, "film" if "film" in p.tipi else p.tipi[0] if len(p.tipi) == 1 else "", consiglio, note_tradotte._che_lingua(str(frase)))


# ------------------------------------------------------------------ la pagina

_BLOCCO = re.compile(r"\n(?:Stasera su\n([^\n]{1,40})\n)?(?:Canale|Ch\.) (\d{1,3})(?=\n)")
_PROGRAMMA = re.compile(r"(?:\n(?!\d\d:\d\d\n)[^\n]{0,200}){0,2}\n([012]\d):([0-5]\d)\n([^\n]{1,300})(?:\n(?!\d\d:\d\d\n)([^\n]{1,60}))?")   # fra un programma e l'altro al massimo due righe («Prima TV», «Stagione 5 - Ep. 6»): in fondo alla pagina c'è «23:58, ULTIM'ORA»
_DEL_GIORNO = re.compile(rf"(?m)^Programmi TV[^\n|]{{0,80}}?\b(\d{{1,2}})[°º]? ({'|'.join(giorno_giusto.MESI)}) (\d{{4}})\b[^\n|]*$")   # «Programmi TV aggiornati alle 03:28 del 31 dicembre 2026.», «Programmi TV domani, 1 gennaio 2027 su Rai»


def _titolo(t: str) -> str:
    """«Ok il prezzo e' giusto!» -> «Ok il prezzo è giusto!»; niente indirizzi, e niente segni che nella chat diventano altro."""
    t = programma_film._bello(" ".join(re.sub(r"\(?https?://\S+|</?\w+>|[*_`\[\]<>|#]", " ", t).split()))
    if not re.search(r"(?<!\w)'(?=[^\W\d])", t):   # «Speciale 'Verissimo'»: quelle sono virgolette
        t = re.sub(r"(?:(?<=\w\w)[aeiou]|\b[eE])'(?!\w)", lambda m: m[0][0].translate(str.maketrans("aeiouE", "àèìòùÈ")), t)
    return t if len(t) <= 100 else t[:100].rpartition(" ")[0] + "…"


def _programmi(testo: str) -> dict[str, list[tuple[int, str, str]]]:
    canali, pezzi = {}, _BLOCCO.split("\n" + "\n".join(x for r in testo.split("\n") if (x := " ".join(r.split()))))
    for numero, loro, corpo in sorted(zip(map(int, pezzi[2::3]), pezzi[1::3], pezzi[3::3]), key=lambda x: x[0]):
        nome, da, suoi = _CANALI.get(numero), 0, []
        if nome and loro and not (_stretto(loro).startswith(_stretto(nome)) or _stretto(nome).startswith(_stretto(loro))):
            nome = _titolo(loro)   # su quel numero adesso c'è un altro canale
        while nome and (m := _PROGRAMMA.match(corpo, da)):
            da, ora, tipo = m.end(), int(m[1]) * 60 + int(m[2]), re.sub(r" \(da \d+'\)$", "", m[4] or "")
            suoi.append((ora + 1440 * (ora < (suoi[-1][0] if suoi else 300)), _titolo(m[3]), "" if re.match(r"Prima TV|Stagione ", tipo) else tipo))
        if suoi:
            canali.setdefault(nome, suoi)
    return canali


async def leggi(voluta: Voluta | None, consentiti: list[str] | None = None) -> Lette | None:
    """La guida di quella sera. None = non si può, non si apre, o è di un altro giorno."""
    if not voluta or not pagine_dirette._si_puo(_CASA, consentiti) or not siti_lenti.si_aspetta(_CASA):
        return None
    try:
        oggi, adesso = cerca_bene.oggi_da_lui(), voluta.fascia == "adesso"
        if not (dove := {oggi: "/ora-in-onda/" if adesso else "/serata/", oggi + datetime.timedelta(1): "/serata/domani/"}.get(voluta.giorno)):
            return None
        quando, giorno, canali = _LETTE.get(dove) or (0, None, {})
        if giorno != voluta.giorno or time.monotonic() - quando > (ADESSO_VALE if adesso else RICORDATI):
            testo = await siti_lenti.in_tempo(_CASA, webpage.leggi_pagina(_CASA + dove, 60_000), ATTESA)
            # La pagina di adesso il giorno non lo dice, e nelle altre la riga potrebbe cambiare: se non si trova, ci si fida dell'indirizzo.
            if (d := _DEL_GIORNO.search(testo)) and datetime.date(int(d[3]), giorno_giusto.MESI.index(d[2]) + 1, int(d[1])) != voluta.giorno or len(canali := _programmi(testo)) < 5:
                return None
            _LETTE[dove] = (time.monotonic(), voluta.giorno, canali)
        return Lette(canali, _CASA + dove)
    except Exception as exc:  # noqa: BLE001 - quello che si aggiunge non deve mai togliere la risposta
        print(f"[tv] guida non letta: {type(exc).__name__}", flush=True)
        return None


# ------------------------------------------------------------------ la risposta

_FRASI = {   # stasera, domani, adesso, in tv, su un canale, i quattro tipi, le tre fasce, un film, la proposta
    "": ("Stasera", "Domani sera", "Adesso", " in tv", " su {}", ", i film", ", le serie", ", lo sport sui canali in chiaro", ", per i bambini", ", in seconda serata", ", dalle {} in poi", ", alle {}", "film", "Dimmi un canale o un'ora e ti dico il resto."),
    "en": ("Tonight", "Tomorrow night", "Right now", " on TV", " on {}", ", films", ", series", ", sport on the free channels", ", for children", ", late evening", ", from {} onwards", ", at {}", "film", "Tell me a channel or a time and I'll give you the rest."),
    "de": ("Heute Abend", "Morgen Abend", "Jetzt", " im TV", " auf {}", ", Filme", ", Serien", ", Sport auf den frei empfangbaren Sendern", ", für Kinder", ", am späten Abend", ", ab {} Uhr", ", um {} Uhr", "Film", "Nenn mir einen Sender oder eine Uhrzeit, dann sage ich dir den Rest."),
    "fr": ("Ce soir", "Demain soir", "En ce moment", " à la télé", " sur {}", ", les films", ", les séries", ", le sport sur les chaînes gratuites", ", pour les enfants", ", en deuxième partie de soirée", ", à partir de {}", ", à {}", "film", "Dis-moi une chaîne ou une heure et je te donne le reste."),
    "es": ("Esta noche", "Mañana por la noche", "Ahora", " en la tele", " en {}", ", las películas", ", las series", ", el deporte en los canales gratuitos", ", para niños", ", a última hora", ", a partir de las {}", ", a las {}", "película", "Dime un canal o una hora y te digo el resto."),
    "pt": ("Esta noite", "Amanhã à noite", "Agora", " na TV", " em {}", ", os filmes", ", as séries", ", o desporto nos canais gratuitos", ", para crianças", ", ao fim da noite", ", a partir das {}", ", às {}", "filme", "Diz-me um canal ou uma hora e digo-te o resto."),
}
_NON_DICE = ("", "altro", "mondo e tendenze", "lifestyle", "rubrica")
_UN_ELENCO = re.compile(rf"\A\s*(?:{'|'.join(re.escape(x) for f in _FRASI.values() for x in f[:3])})\b[^\n]{{2,120}}:\n+- (?:\*\*[^*\n]{{2,40}}\*\* – )?\d\d:\d\d |{'|'.join(re.escape(f[-1]) for f in _FRASI.values())}")


def _riga(p: tuple[int, str, str], lingua: str = "") -> str:
    """«21:00 L'Anno che Verrà (show)». Nelle altre lingue si dice solo che è un film."""
    che = p[2].lower() if p[2].lower() not in _NON_DICE else ""
    che = che if not lingua else _FRASI[lingua][-2] if che == "film" else ""
    return f"{p[0] // 60 % 24:02d}:{p[0] % 60:02d} {p[1]}" + (f" ({che})" if che else "")


def _del_tipo(nome: str, programmi: list, tipo: str) -> list:
    che = {"film": ("film",), "serie": ("serie tv", "sit com", "soap opera"), "sport": ("sport",), "bambini": ("ragazzi",)}.get(tipo)
    return programmi if not tipo or tipo == "bambini" and nome in _DEI_BAMBINI else [p for p in programmi if p[2].lower() in che]


def _scelti(v: Voluta, nome: str, programmi: list) -> list:
    """Di un canale, quello che gli interessa. La prima serata è il programma più lungo fra quelli che cominciano dalle 20:45 alle 22; se non ne comincia nessuno, quello che a quell'ora dura ancora."""
    if v.fascia in ("adesso", "alle"):   # quello che c'è, e quello dopo
        qui = 0 if v.fascia == "adesso" else max((i for i, p in enumerate(programmi) if p[0] <= v.ora), default=0)
        finito = v.fascia == "alle" and qui == len(programmi) - 1 and v.ora - programmi[qui][0] > 120   # l'ultimo della pagina, cominciato da più di due ore
        return [] if finito else _del_tipo(nome, programmi[qui:qui + 2], v.tipo)
    suoi = _del_tipo(nome, programmi, v.tipo)
    if v.fascia:
        da, a = (1321, 1485) if v.fascia == "seconda" else (v.ora, 1800)
        return [p for p in suoi if da <= p[0] <= a][:None if v.canali else 2]
    if v.canali:
        return suoi
    fine = {p: next((q[0] for q in programmi[i:] if q[1] != p[1]), p[0] + 45) for i, p in enumerate(programmi)}   # due puntate di fila sono una cosa sola; quanto dura l'ultimo non c'è scritto
    return sorted((p for p in suoi if 1245 <= p[0] <= 1320), key=lambda p: p[0] - fine[p])[:1] or [p for p in suoi if p[0] < 1245 and fine[p] > 1320][-1:]


def risposta(voluta: Voluta | None, lette: Lette | None, lingua: str = "") -> str:
    """L'elenco già scritto. "" = resta all'AI: vuole un consiglio, o quello che chiede qui non c'è."""
    if not voluta or not lette or voluta.consiglio:
        return ""
    lingua, v = lingua or voluta.lingua, voluta
    lingua = lingua if lingua in _FRASI else "en"
    f, trovati = _FRASI[lingua], {n: s for n, p in lette.canali.items() if (not v.canali or n in v.canali) and (s := _scelti(v, n, p))}
    if not trovati or len(trovati) < len(v.canali):
        return ""
    uno, ora = len(v.canali) == 1, f"{v.ora // 60 % 24:02d}:{v.ora % 60:02d}"
    testa = f[2 if v.fascia == "adesso" else int(v.giorno != cerca_bene.oggi_da_lui())] + (f[4].format(v.canali[0]) if uno else f[3]) + (f" ({programma_film._data((v.giorno.day, v.giorno.month))})" if not lingua and v.fascia != "adesso" else "")
    testa += "".join(f[n].format(ora) for n, quale in enumerate(("film", "serie", "sport", "bambini", "seconda", "dopo", "alle"), 5) if quale in (v.tipo, v.fascia)) + (" :" if lingua == "fr" else ":")
    dette = {n: [_riga(p if not v.tipo else (*p[:2], ""), lingua) for p in s] for n, s in list(trovati.items())[:None if v.canali else DI_UN_TIPO if v.tipo else QUANTI]}
    return "\n".join([testa, *(f"- {x}" for x in dette[v.canali[0]])] if uno else [testa, *(f"- **{n}** – {'; '.join(s)}" for n, s in dette.items())]) + ("" if v.canali else f"\n\n{f[-1]}")


def per_l_ai(voluta: Voluta | None, lette: Lette | None) -> str:
    """Gli stessi dati come il risultato di una ricerca, per quando la risposta la scrive l'AI: di ogni canale tutta la sera, o tutti i film."""
    if not voluta or not lette:
        return ""
    quando = "di adesso" if voluta.fascia == "adesso" else "di stasera" if voluta.giorno == cerca_bene.oggi_da_lui() else "di domani sera"
    canali = {n: p for n, p in lette.canali.items() if n in voluta.canali} or {n: s for n, p in lette.canali.items() if (s := _del_tipo(n, p, voluta.tipo))} or lette.canali
    righe = [f"- Guida tv {quando}, {programma_film._data((voluta.giorno.day, voluta.giorno.month))}: i programmi dei canali in chiaro ({lette.url})", *(f"**{n}**: {'; '.join(_riga(p) for p in s)}" for n, s in canali.items())]
    return "\n".join(righe)[:7000] + "\n(Il canale, l'ora, il titolo e il tipo sono quelli veri. Di che cosa parlano qui non c'e' scritto: una trama non si inventa.)"


def segue(frase, history) -> Voluta | None:
    """«E su Rai 1?», «e dopo?», «i film?», «e domani?», sotto a un elenco scritto qui: quello che chiedeva prima, col pezzo nuovo."""
    storia = [m for m in list(history or ())[-12:] if isinstance(m, dict) and isinstance(m.get("content"), str)]
    jack = max((i for i, m in enumerate(storia) if m.get("role") == "assistant"), default=0)
    sua = max((i for i, m in enumerate(storia[:jack]) if m.get("role") == "user"), default=-1)
    if sua < 0 or not _UN_ELENCO.search(storia[jack]["content"][:400] + "\n" + storia[jack]["content"][-1500:]):
        return None
    p, prima = _pezzi(frase, sotto=True), vuole(storia[sua]["content"]) or segue(storia[sua]["content"], storia[:sua])
    if not p or not prima or prima.consiglio or p.consiglio or len(p.tipi) > 1 or (dopo := bool(p.ignote)) and (not set(p.ignote) <= _E_DOPO or prima.fascia == "adesso"):   # sotto a «adesso», quello che viene dopo c'è già
        return None
    giorno, fascia, ora = p.giorno or prima.giorno, p.fascia, p.ora
    if dopo:
        fascia, ora = ("seconda", 0) if prima.fascia in ("", "alle") and prima.ora <= 1320 else ("dopo", max(prima.ora + 60, 1440))
    elif fascia is None:   # «e su Rai 1?» è tutta la sera di Rai 1, «e domani?» è come prima
        fascia, ora = (prima.fascia, prima.ora) if prima.fascia == "adesso" and giorno == prima.giorno or prima.fascia != "adesso" and not p.canali else ("", 0)
    nuova = prima._replace(giorno=giorno, fascia=fascia, ora=ora, canali=p.canali or (() if p.tipi else prima.canali), tipo=p.tipi[0] if p.tipi else "" if p.canali else prima.tipo)
    return nuova if nuova != prima else None
