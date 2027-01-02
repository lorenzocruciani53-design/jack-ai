"""Il documento fatto con gli appunti dell'utente: c'e' dentro tutto? (26/12/2026)

Provando Jack con un'AI vera: «mi prepari in Word la convocazione dell'assemblea? I dati li ho buttati giù in «appunti assemblea»». La convocazione e' uscita bella, ma senza la via del condominio e senza la firma
dell'amministratore: due righe degli appunti su dieci, e la risposta diceva «è pronta».

Prima che il documento si scriva si confrontano le due cose: di ogni riga degli appunti contano i nomi, le ore, i telefoni, i prezzi e le parole che pesano. Se una riga non c'e' ci si ferma una volta, dicendo quale.
Si sta zitti quando il documento non viene davvero da quegli appunti (poche righe in comune), quando l'utente ne vuole solo una parte (un riassunto, «solo», «senza»), e per le righe che erano solo per lui.
Solo regole, niente AI. Sta sul server.
"""
from __future__ import annotations

import difflib
import re

from . import da_non_scrivere, nessuno_fuori
from .quale_riga import liscio

_I = re.IGNORECASE
_RIGHE, _LETTERE = 45, 3500   # oltre non sono piu' appunti: e' un documento, e in un altro documento non ci va tutto
_APPUNTI = re.compile(r"\b(?:appunt(?!am)\w*|not[ae]\b|bozz[ae]\b|scalett\w*|tracci\w*|brutta\b|buttat\w* gi[uù]|dati\b|punti\b|bella (?:forma|copia)|notes?\b|draft\b|details\b|notiz\w*|stichpunkt\w*|entwurf\b|brouillon\b|apuntes\b|borrador\b|rascunho\b|anota\w*)", _I)
_FORTE = re.compile(r"\b(?:appunt(?!am)\w*|bozz[ae]\b|scalett\w*|brutta\b|buttat\w* gi[uù]|bella (?:forma|copia)|notes\b|draft\b|notizen\b|stichpunkt\w*|entwurf\b|brouillon\b|apuntes\b|borrador\b|rascunho\b)", _I)
_SOLO_PARTE = re.compile(r"\b(?:riassu\w*|sintesi|sintetizz\w*|sintetic\w*|in breve|brevissim\w*|accorci\w*|stringat\w*|sol[oaie]\b|soltanto|solamente|senza\b|tranne|eccetto|esclus\w*|escludi\w*|esclu[ds]\w*|togli\w*|estra(?:i|rre)\b|l'essenzial\w*|il necessario|"
                         r"anonim\w*|una frase|due righe|tre righe|slogan|summar\w*|only\b|just\b|without\b|except\b|short(?:er)?\b|brief\w*|zusammenfass\w*|kurz\w*|nur\b|ohne\b|résum\w*|resum\w*|seulement|sans\b|s[oó]lo\b|sin\b|apenas\b|sem\b)", _I)
_CAMBIA = re.compile(r"\b(?:invece|anzi|cambi\w*|spostat\w*|al posto d\w*|corregg\w*|aggiorn\w*|instead|chang\w*|moved|statt|geändert|au lieu|en vez|em vez)\b", _I)
_UN_DOCUMENTO = re.compile(r"\b(?:word|docx?|pdf|document\w*|letter[ae]\w*|avvis\w*|convocazion\w*|cartell[oi]\b|volantin\w*|verbal\w*|relazion\w*|invit[oi]\b|preventiv\w*|comunicat\w*|comunicazion\w*|circolar\w*|articol[oi]\b|presentazion\w*|locandin\w*|"
                           r"manifest\w*|programma d\w*|men[uù]\b|discors[oi]\b|letter\b|notice\b|flyer\b|poster\b|minutes\b|report\b|invitation\b|brief\b|einladung\w*|aushang\b|protokoll\b|lettre\b|affiche\b|carta\b|cartel\b|convite\b)", _I)
_DA_FARE = re.compile(r"\A[\W_]{0,4}(?:ricord\w*|chiamare|telefonare|chieder[ei]\b|chiedergli|sentire\b|controllare\b|verificare\b|comprare\b|stampare\b|mandare a\b|portare\b|todo\b|to do\b|da fare\b|remember\b|call\b|ask\b|check\b|buy\b|print\b|nicht vergessen|"
                      r"anrufen|penser [aà]|appeler|recordar|llamar|lembrar|ligar)", _I)
_NON_NOMI = frozenset("""lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre monday tuesday wednesday thursday friday saturday
sunday january february march april may june july august september october november december montag dienstag mittwoch donnerstag freitag samstag sonntag januar februar marz juni juli oktober dezember lundi mardi mercredi jeudi
vendredi samedi dimanche janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre lunes martes miercoles jueves viernes enero febrero marzo abril mayo junio julio septiembre octubre noviembre
diciembre""".split())
_DI_TESTA = frozenset("""dove quando orario orari data luogo firma firmato oggetto titolo ordine giorno discutere argomenti punti programma scaletta contatti telefono indirizzo prezzo costo totale ingresso inizio fine
where when time date place signed subject title agenda phone address price total start contact della delle degli dello dalla dalle nella nelle sulla sulle questo questa quello quella sono siamo
essere avere fare anche ancora circa oppure prima seconda terza primo secondo terzo tutti tutte sempre""".split())
_UN_NOME = r"[A-ZÀ-ÖØ-Þ][^\W\d_]{2,24}"
_GRUPPO = re.compile(rf"\b{_UN_NOME}(?:[ '’\-]{{1,2}}(?:(?:di|de|del|della|dei|da|von|van)\s)?{_UN_NOME}){{0,3}}")
_ORA = re.compile(r"(?<![\d/.,:])([01]?\d|2[0-3])[.:,]([0-5]\d)(?![\d/%]|[.,]\d)(?! ?(?:€|euro|eur\b|kg|km|cm|mq|m\b|l\b|g\b))", _I)
_PREZZO = re.compile(r"(?:(?:€|eur|euro|\$|£)\s?(\d[\d.,]{0,11})|(\d[\d.,]{0,11})\s?(?:€|euro\b|eur\b|\$|£))", _I)
_TELEFONO = re.compile(r"(?<![\d/])\+?\d[\d ./\-]{6,18}\d(?![\d/])")
_POSTA = re.compile(r"[\w.+\-]{1,60}@[\w\-]{1,60}\.[\w.]{2,20}")


def _tondo(numero: str) -> str:
    """«1.250,00» e «1250» sono lo stesso numero."""
    n = numero.strip(".,")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", n):
        n = n.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", n):
        n = n.replace(",", "")
    else:
        n = n.replace(",", ".")
    return n.rstrip("0").rstrip(".") if "." in n else n


class _Scritto:
    """Quello che c'e' nel documento, pronto per cercarci dentro."""

    def __init__(self, testo: str):
        self.piano = " ".join(liscio(testo).split())
        self.parole = set(re.findall(r"[^\W\d_]{3,}", self.piano))
        self.radici = {p[:5] for p in self.parole}
        self.numeri = {_tondo(n) for n in re.findall(r"\d[\d.,]{0,14}", testo)}
        self.cifre = re.sub(r"\D", "", testo)
        self.ore = {(int(m[1]), int(m[2])) for m in _ORA.finditer(testo)} | {(int(m[1]), 0) for m in re.finditer(r"\b(?:ore|alle|dalle|all'|at|um|[aà] las|às|à)\s?(\d{1,2})\b(?![.:,]\d)", testo, _I) if int(m[1]) < 24} \
            | {(int(m[1]) % 12 + (12 if m[3].lower().startswith("p") else 0), int(m[2] or 0)) for m in re.finditer(r"\b(\d{1,2})(?:[.:](\d\d))?\s?([ap]\.?m\b)", testo, _I)}

    def nome(self, gruppo: str) -> bool:
        """Basta un pezzo: «Ugo Danieli» e «Danieli». Una lettera sbagliata negli appunti e corretta nel documento e' lo stesso nome."""
        for p in re.findall(r"[^\W\d_]{3,}", liscio(gruppo)):
            if p in self.parole or p in self.piano or any(q[0] == p[0] and abs(len(q) - len(p)) <= 2 and difflib.SequenceMatcher(None, p, q).ratio() >= .8 for q in self.parole):
                return True
        return False

    def ora(self, h: int, m: int) -> bool:
        return (h, m) in self.ore or h > 12 and (h - 12, m) in self.ore or not self.ore and str(h) in self.numeri


def _tedesco(testo: str) -> bool:
    """Dove ogni cosa ha la maiuscola, la maiuscola non dice che e' un nome."""
    dentro = re.findall(r"(?<=[a-zà-ÿ,] )[^\W\d_]{4,}", testo)
    return len(dentro) >= 6 and sum(p[0].isupper() for p in dentro) > len(dentro) * .45


def _manca(riga: str, scritto: _Scritto, tedesco: bool) -> tuple[bool, list[str]]:
    """(di questa riga si puo' sapere qualcosa?, che cosa nel documento non c'e')."""
    pulita = re.sub(r"\A[\s\-*•>·–—#]{1,6}|\A\d{1,2}[.)]\s", "", riga).strip()
    punto = pulita != riga.strip()
    piana, fuori, visti = " ".join(liscio(pulita).split()), [], 0
    for m in _POSTA.finditer(pulita):
        visti += 1
        if m[0].lower() not in scritto.piano:
            fuori.append(m[0])
    resto = _POSTA.sub(" ", pulita)
    for m in _TELEFONO.finditer(resto):
        cifre = re.sub(r"\D", "", m[0])
        if 8 <= len(cifre) <= 14 and not re.search(r"\b\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}\b|\b(?:19|20)\d\d\b", m[0]):
            visti += 1
            if cifre[-8:] not in scritto.cifre:
                fuori.append(m[0].strip())
    for m in _ORA.finditer(resto):
        visti += 1
        if not scritto.ora(int(m[1]), int(m[2])):
            fuori.append(m[0])
    for m in _PREZZO.finditer(resto):
        visti += 1
        if _tondo(m[1] or m[2]) not in scritto.numeri:
            fuori.append(m[0].strip())
    if not tedesco:
        for m in _GRUPPO.finditer(resto):
            pezzi = re.findall(r"[^\W\d_]{3,}", m[0])
            pezzi = pezzi[1:] if m.start() == 0 and len(pezzi) == 1 or liscio(pezzi[0]) in _NON_NOMI | _DI_TESTA else pezzi   # la prima parola della riga ha la maiuscola comunque
            if pezzi and not all(liscio(p) in _NON_NOMI | _DI_TESTA or p.isupper() for p in pezzi):
                visti += 1
                if not scritto.nome(" ".join(pezzi)):
                    fuori.append(" ".join(pezzi))
    if not visti or not fuori:   # le parole che pesano: «chi non può venire può fare la delega», «- infiltrazioni nei box»
        cose = [p for p in re.findall(r"[^\W\d_]{5,}", piana) if p not in _DI_TESTA and p not in _NON_NOMI]
        if len(cose) >= 2 or punto and cose and len(cose[0]) >= 6:
            visti += 1
            if not any(p[:5] in scritto.radici for p in cose):
                fuori.append("")
    return visti > 0, list(dict.fromkeys(fuori))


_E_LA_REGOLA = re.compile(r"(?!appunt|bozz|scalett|note?\b|brutta|scarabocch)(?:\w+ )?(?:accord|contratt|regol|listin|tariff|convenzion|istruzion|condizion|capitolat|statut|norm[ae])\w*")
_BOZZE_NO = re.compile(r"\b(?:ma |tranne |senza |escluse? |non )?(?:le |la )?bozz[ae],? (?:no\b|non\b|lasciale|lasciala|saltal|escludil|escluse?\b)|\b(?:tranne|senza|escluse?|non (?:contare|guardare|considerare)) (?:le |la )?bozz[ae]\b", re.IGNORECASE)


def _fonti(stato: dict, chiesto: str) -> list[tuple[str, str]]:
    """I documenti letti in questa richiesta che l'utente ha nominato; se ha detto «gli appunti» e basta, l'unico letto."""
    letti = [(re.split(r"[\\/]", str(d))[-1], str(t)) for d, t in (stato.get("documenti_letti") or {}).items() if t]
    detto = f" {' '.join(re.findall(r'[a-z0-9]+', liscio(chiesto)))} "
    tutti = letti
    letti = [(n, t) for n, t in letti if not _E_LA_REGOLA.match(liscio(n)) or re.search(r"\b(?:appunt|bozz[ae] (?:dell[ao']|del|di)\b|scalett)", detto)]   # «come si contano e' scritto nell'accordo»: e' la regola, non gli appunti (2/1/2027: la fattura doveva avere dentro anche il prezzo dal francese)
    suoi = [(n, t) for n, t in letti if len(solo := " ".join(re.findall(r"[a-z0-9]+", liscio(re.sub(r"\.\w{1,5}$", "", n))))) >= 4 and f" {solo} " in detto]
    if not letti and len({n for n, _ in tutti}) == 1:   # «metti in bella il regolamento che ho buttato giu'»: e' l'unico
        letti = tutti
    return suoi or (letti if len({n for n, _ in letti}) == 1 else [])


# «corridoio 4,30 x 1,20 no, rimisurato, è 4,50 x 1,20», «posa 20, prima era 18»: nel documento ci va solo la misura giusta (1/1/2027: l'app pretendeva anche quella sbagliata, e nel preventivo c'erano due corridoi)
_MISURA = r"\d[\d.,]{0,9}(?:\s?[x×*]\s?\d[\d.,]{0,9}){0,2}(?:\s?(?:€|euro|m|mq|cm|metri|kg|pezzi)\b)?"
_NO_E_POI = re.compile(rf"(?<![\w.,]){_MISURA}\s?[,;(–-]{{0,2}}\s?\b(?:no|anzi|macch[eé]|sbagliat[oaie]|rimisurat[oaie]|corrett[oaie]|scusa)\b[^\d\n]{{0,60}}(?=\d)", re.IGNORECASE)
_PRIMA_ERA = re.compile(rf"[,;(\s]{{1,3}}(?:prima\s)?(?:era|erano|non(?:\s(?:più|piu))?|invece di|al posto di)\s{_MISURA}\)?(?=\s|[,.;)]|\Z)", re.IGNORECASE)


_SEGNO = re.compile(r"\s{0,3}\[(?:Pagina|Foglio|Diapositiva|Scheda|Tabella)\b[^\]\n]{0,80}\]\s{0,3}\Z")   # lo mette l'app quando legge, non sta nel documento (1/1/2027: «[Pagina 2]» mancava, e il file per il calendario non si faceva)


def _con_la_giusta(riga: str) -> str:
    return _PRIMA_ERA.sub(" ", _NO_E_POI.sub(" ", riga)) if len(riga) < 400 else riga


def righe_fuori(testo: str, documento: str, forte: bool = True, chiesto: str = "") -> list[tuple[str, list[str]]]:
    """[(la riga degli appunti, che cosa manca)]. [] = c'e' tutto, o il documento non viene da li'."""
    testo = testo.replace("\r", "")
    if len(testo) > _LETTERE or sum(1 for r in testo.split("\n") if " | " in r) * 2 > testo.count("\n") + 1:
        return []
    sue = {" ".join(r.split()) for r in da_non_scrivere._righe_per_se(testo)}
    incisi = da_non_scrivere._incisi(testo)
    # «Dopo la tombola regalo a sorpresa per Piero, che non sa niente!», in un avviso da appendere: l'app diceva all'AI di rimettercelo (1/1/2027)
    sue |= {" ".join(r.split()) for r in testo.split("\n") for p in da_non_scrivere._righe_per_se(testo, chiesto) if p and len(p) * 2 > len(" ".join(r.split())) and p in " ".join(r.split())} if chiesto else set()
    righe = []
    for r in testo.split("\n"):
        if not r.strip() or _SEGNO.match(r) or " ".join(r.split()) in sue or _DA_FARE.match(r) or r.rstrip().endswith("?"):
            continue
        for i in incisi:
            r = r.replace(f"({i})", " ")
        righe.append(_con_la_giusta(r).strip())
    if not 2 <= len(righe) <= _RIGHE:
        return []
    scritto, tedesco = _Scritto(documento), _tedesco(testo)
    viste = [(r, manca) for r in righe for sa, manca in [_manca(r, scritto, tedesco)] if sa]
    fuori = [(r, m) for r, m in viste if m]
    dentro = len(viste) - len(fuori)
    if not fuori or dentro < 2 or dentro < len(viste) * (.3 if forte else .6):
        return []
    # Le sole parole (senza nomi ne' numeri) contano se il documento e' nella stessa lingua: se ne mancano tante, e' una traduzione.
    parole = [r for r, m in fuori if m == [""]]
    if len(parole) > 2 and len(parole) * 2 > dentro:
        fuori = [(r, m) for r, m in fuori if m != [""]]
    return fuori


def interi(stato: dict, a: dict) -> tuple[dict, str, str]:
    """Sta per scrivere il documento: (gli argomenti, la nota per Jack, il rifiuto). Il rifiuto e' uno solo: se lo rifa' uguale passa, e alla fine l'utente sa che cosa non c'e'."""
    from . import estranei   # solo qui: si appoggia a tante altre
    chiesto = estranei.intera(stato)
    chiesto = _BOZZE_NO.sub(" ", chiesto) if isinstance(chiesto, str) else chiesto   # «ma le bozze non contarle»: non sono gli appunti da mettere in bella
    if str(a.get("formato") or "") in ("calendario", "contatti") or a.get("azione") == "cambia_testo" or any(nessuno_fuori._si(a.get(k)) for k in ("in_fondo", "in_cima")) or not isinstance(chiesto, str) or not _APPUNTI.search(chiesto) or _SOLO_PARTE.search(chiesto):
        return a, "", ""
    documento = nessuno_fuori._tutto(a)
    fuori = [(n, r, m) for n, t in _fonti(stato, chiesto) for r, m in righe_fuori(t, documento, bool(_FORTE.search(chiesto)), chiesto)]
    if _CAMBIA.search(chiesto):   # «l'ora però è cambiata, alle 19»: negli appunti c'e' quella vecchia
        fuori = [(n, r, tenuti) for n, r, m in fuori if (tenuti := [x for x in m if not re.search(r"\d", x)])]
    stato["appunti_fuori"] = [r for _n, r, _m in fuori]
    if not fuori:
        return a, "", ""
    dette = ", ".join(f"«{r[:140]}»" for _n, r, _m in fuori[:6])
    if stato.get("appunti_detti"):
        return a, f" (Negli appunti c'e' anche {dette}, e nel documento non c'e': dillo all'utente.)", ""
    stato["appunti_detti"] = True
    elenco = "\n".join(f"- «{r[:200]}»" + (f" (nel tuo testo manca {', '.join(f'«{x}»' for x in m[:3] if x)})" if any(m) else "") for _n, r, m in fuori[:8])
    return a, "", (f"NON SCRITTO: l'utente vuole il documento con quello che c'e' in «{fuori[0][0]}», e nel tuo testo queste cose non ci sono:\n{elenco}\n"
                   "Rimanda la chiamata col testo completo: tutto quello che c'era gia', piu' queste al loro posto. Se una di queste non ci deve andare, ripeti questa stessa chiamata: la prossima volta passa.")


def manca(stato: dict, risposta, chiesto) -> str:
    """Prima di rispondere: il documento scritto dentro a un programma (Word aperto davanti), che da «interi» non e' passato. "" = c'e' tutto, o non si puo' sapere."""
    if stato.get("appunti_detti") or not isinstance(chiesto, str) or not _FORTE.search(chiesto) or not _UN_DOCUMENTO.search(chiesto) or _SOLO_PARTE.search(chiesto) or _CAMBIA.search(chiesto):
        return ""
    documento = "\n".join(f["testo"] for f in stato.get("scritti_davvero") or ())
    if len(documento) < 80:
        return ""
    fuori = [(n, r) for n, t in _fonti(stato, chiesto) for r, _m in righe_fuori(t, documento)]
    if not fuori:
        return ""
    stato["appunti_detti"], stato["appunti_fuori"] = True, [r for _n, r in fuori]
    return (f"In «{fuori[0][0]}» c'e' anche {', '.join(f'«{r[:140]}»' for _n, r in fuori[:6])}, e in quello che hai scritto non c'e'. Se ci va mettilo adesso, al suo posto; se no dillo nella risposta.")


def verita(stato: dict, risposta) -> str:
    """Il documento e' uscito senza, e la risposta non lo dice."""
    fuori = [r for r in stato.get("appunti_fuori") or () if stato.get("appunti_detti")]
    detto = liscio(str(risposta or ""))
    fuori = [r for r in fuori if not any(p in detto for p in re.findall(r"[^\W\d_]{6,}", liscio(r)))]
    return "Attenzione: negli appunti c'era anche " + ", ".join(f"«{r[:100]}»" for r in fuori[:3]) + ", e nel documento non l'ho messo." if fuori else ""
