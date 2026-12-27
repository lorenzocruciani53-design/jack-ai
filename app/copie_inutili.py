"""Lo stesso file scritto due volte non diventa due file.

Provando con un'AI vera (26/12/2026), i cartellini di una mostra: «qualche cartellino l'ho già scritto io, quelli lasciali come sono». L'AI ha riscritto sei volte «mare d'inverno.txt», e il PC, che sopra
a un file dell'utente non scrive mai, ne ha fatti altri sei: «mare d'inverno (2).txt», «(3)»… tutti uguali. Il lavoro era giusto, e la cartella piena di doppioni.
- da_guardare(): prima di scriverlo serve sapere se c'e' gia'? (l'utente vuole lasciato com'e' quello che c'e', e quel nome non l'ha detto lui)
- fermo():       c'e' gia': resta com'e', e si passa al prossimo;
- di_nuovo():    l'ha gia' scritto Jack in questa richiesta: uguale, e' fatto; una versione nuova prende il posto della sua;
- segna():       che cosa ha scritto, e con che nome;
- quale():       un documento creato (Word, Excel, PDF) e rifatto con un altro titolo e' quello di prima, e tiene il suo nome. rifatto(): e prende il suo posto.
E «lasciali come sono» vale per qualunque strumento, non solo per chi li riscrive. Un'altra volta la stessa AI, fermata su «scrivi», ha cambiato una parola dentro a «mare d'inverno.txt» («50 x 75 cm», che
l'utente aveva misurato lui, con «50 x 70 cm» dell'elenco), prima con cambia_testo, poi con modifica_file, poi dal prompt dei comandi (26/12/2026):
- lasciali():      le frasi dove lo dice, se parla di file: «chi nell'elenco c'è già lascialo com'è» sono righe di un foglio, e «quelli che hanno già la data» solo alcuni;
- dove_guardare(): le cartelle dove vanno i file nuovi: li' dentro stanno quelli da lasciare;
- da_lasciare():   sta cambiando, rinominando, spostando o buttando uno di quelli;
- nel_comando():   e un comando che ci scrive sopra, lo sposta o lo cancella.
Solo regole. Sta sul server: vale anche per i PC non ancora aggiornati."""
from __future__ import annotations

import fnmatch
import json
import re

from . import da_un_file, dove_scriverlo, fatto_lingue, nomi_da_esempio, pronti_fogli
from .quale_riga import liscio

_SI = ("true", "1", "si", "sì")
_STESSA = {"scrivania": "desktop", "documents": "documenti", "downloads": "download", "scaricati": "download"}
_VIETATI = re.compile(r'[<>:"|?*\x00-\x1f]')


def nome_pulito(file) -> str:
    """«Cartellini/E adesso?.txt» → «Cartellini/E adesso.txt»: in Windows «?» in un nome non ci sta, e al suo posto restava uno spazio prima di «.txt»."""
    testa, barra, nome = re.match(r"(?s)\A(.*?)([\\/]?)([^\\/]*)\Z", str(file or "").strip()).groups()
    if not _VIETATI.search(nome) or not re.search(r"\.[A-Za-z0-9]{1,5}\Z", nome):
        return str(file or "")
    base, _, tipo = nome.rpartition(".")
    base = " ".join(_VIETATI.sub(" ", base).split())
    return f"{testa}{barra}{base}.{tipo}" if base else str(file or "")


def _uno(a: dict) -> str:
    f = a.get("file")
    f = f if isinstance(f, str) else f[0] if isinstance(f, (list, tuple)) and len(f) == 1 else ""
    return str(f or "").strip().strip("\"'«»")


def _nuovo(a: dict) -> bool:
    """Scrive un file intero: non aggiunge in fondo, non sostituisce."""
    return a.get("azione") == "scrivi" and bool(_uno(a)) and not str(a.get("cerca") or "").strip() and not any(str(a.get(k)).lower() in _SI for k in ("in_fondo", "in_cima", "sostituisci"))


def _pezzi(a: dict) -> list[str]:
    return [p for p in re.split(r"[\\/]", f"{a.get('cartella') or ''}/{_uno(a)}") if p.strip()]


_INIZI = frozenset("desktop documenti download immagini pictures musica music video videos onedrive".split())


def _chiave(a: dict) -> tuple[str, ...]:
    """Il posto, dal Desktop o dai Documenti in giu', e il nome: lo stesso si scrive in tanti modi, «Documenti/Mostra» e «C:\\Users\\…\\Documents\\Mostra». Con la sola ultima cartella «Clienti/Rossi/Contratti» e
    «Clienti/Bianchi/Contratti» erano la stessa, e il promemoria di Bianchi prendeva il posto di quello di Rossi (26/12/2026)."""
    p = [_STESSA.get(x, x) for x in map(liscio, _pezzi(a))]
    if len(p) < 2:
        return ("desktop", *p)
    da = max((i for i, x in enumerate(p[:-1]) if x in _INIZI), default=-1)
    return tuple(p[da:]) if da >= 0 and (da == 0 or re.fullmatch(r"[a-z]:|~", p[0]) or str(a.get("cartella") or _uno(a)).startswith("/")) else tuple(p)


def _suo_di_prima(stato: dict, a: dict) -> dict:
    """Quello che in questa richiesta ha gia' scritto li': col posto uguale, o detto a meta' («Mostra/mare.txt» per «Documenti/Mostra/mare.txt») se a somigliargli e' uno solo."""
    qui, scritti = _chiave(a), stato.get("scritti_qui") or {}
    if qui in scritti:
        return scritti[qui]
    vicini = {v["file"]: v for k, v in scritti.items() if k[-min(len(k), len(qui)):] == qui[-min(len(k), len(qui)):] and min(len(k), len(qui)) > 1 and min((k, qui), key=len)[0] not in _INIZI}
    return next(iter(vicini.values())) if len(vicini) == 1 else {}


# «Gentile signor Rossi» e «Gentile signor Bianchi», «Promemoria per Rossi» e «Promemoria per Bianchi»: due lettere quasi uguali sono di due persone, non una rifatta (26/12/2026)
_A_CHI = re.compile(r"(?:(?<![\w'’])(?:[Gg]entil[ei]|[Ee]gregi[oa]|[Ss]pett\.(?:le)?|[Ss]pettabile|[Cc]ar[oaie]|[Ss]timat[oa]|[Pp]er|[Aa]l?|[Aa]lla|[Ss]ignor[ae]?|[Ss]ig\.?(?:r?a|na)?|[Dd]ott\.?(?:or|oressa|ssa)?|[Aa]vv\.?|[Pp]reside|[Dd]irett(?:ore|rice)|[Pp]rof\.?(?:essor(?:e|essa)?|ssa)?|[Ii]ng\.|[Gg]eom\.|[Aa]mministrat(?:ore|rice)|[Ff]amiglia|[Dd]ear|[Ff]or|[Tt]o|M(?:r|rs|s)\.?|"
                    r"[Aa]n|[Ff]ür|[Hh]errn?|[Ff]rau|[Ss]ehr geehrte[rs]?|[Ll]iebe[r]?|[Pp]our|[Cc]h[eè]re?|[Mm]onsieur|[Mm]adame|[Pp]ara|[Ss]eñora?|[Ee]stimad[oa]|[Qq]uerid[oa]|[Ss]enhora?)[ \t]{1,3})+(?P<chi>[A-ZÀ-Ý][\w'’]{1,30}(?:[ \t][A-ZÀ-Ý][\w'’]{1,30}){0,3})")
_NON_UN_NOME = frozenset("signor signora signore signori sig dott ing avv gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedi martedi mercoledi giovedi venerdi sabato domenica natale pasqua sir madam team clienti cliente".split())


def _destinatari(righe) -> set[str]:
    return {p for r in righe for m in _A_CHI.finditer(str(r)[:600]) for p in [liscio(m["chi"]).split()[-1]] if p not in _NON_UN_NOME}


def di_un_altro(prima, adesso) -> bool:
    """Le righe dei due testi: quello nuovo e' per un'altra persona."""
    a, b = _destinatari(set(prima) - set(adesso)), _destinatari(set(adesso) - set(prima))
    return bool(a and b) and not a & b


def _testo(t) -> str:
    return " ".join(str(t or "").split())


def _righe(t) -> set[str]:
    return {_testo(r) for r in str(t or "").splitlines() if r.strip()}


def cartella(a: dict) -> str:
    return "/".join(_pezzi(a)[:-1]) or "Desktop"


def da_guardare(a: dict, chiesto) -> bool:
    nome = _pezzi(a)[-1].rpartition(".")[0] if _nuovo(a) else ""
    return bool(nome) and pronti_fogli.chi_c_e_gia(chiesto) == "lascia" and liscio(nome) not in liscio(chiesto)   # «mancanti.txt» l'ha detto lui: quello lo vuole


def fermo(a: dict, elenco: str) -> str:
    """elenco: che cosa c'e' nella cartella, detto dal PC. "" = non c'e', si scrive."""
    nome = _pezzi(a)[-1]
    c_e = next((f for f in nomi_da_esempio.nell_elenco(elenco)[1] if liscio(f) == liscio(nome)), "") if elenco else ""
    return f"C'E' GIA', E RESTA COM'E': «{c_e}» l'ha fatto l'utente, che ha chiesto di lasciare stare quelli che ci sono. Va bene cosi': non riscriverlo, nemmeno con un altro nome. Passa al prossimo." if c_e else ""


def di_nuovo(stato: dict, a: dict) -> str:
    """Un file che in questa richiesta ha gia' scritto lui. "" = si puo' scrivere (se e' una versione nuova, al posto della sua)."""
    if not _nuovo(a) or not (prima := _suo_di_prima(stato, a)):
        return ""
    suo, vecchio, nuovo = prima["file"], prima["testo"], str(a.get("testo") or "")
    if _testo(nuovo) == _testo(vecchio) and "dati" not in a:
        return f"E' GIA' SCRITTO: questo testo l'hai salvato un attimo fa in «{suo}», ed e' uguale. Non riscriverlo: passa al prossimo, o rispondi."
    if vecchio and len(_righe(vecchio) & _righe(nuovo)) * 2 >= len(_righe(vecchio)) and not di_un_altro(_righe(vecchio), _righe(nuovo)):   # la stessa cosa corretta: prende il posto della sua, senza una copia in piu'
        a.update(file=[suo], sostituisci=True)
        a.pop("cartella", None)
        stato["suo_di_jack"] = suo
        return ""
    a_mano = {"azione": "scrivi", "file": [suo], "testo": "…"}
    return (f"NON SCRITTO ANCORA: «{suo}» l'hai gia' scritto tu un attimo fa, con dentro altro. Se questo testo va aggiunto, rifai la chiamata cosi': pc_file_cambia con {json.dumps({**a_mano, 'in_fondo': True}, ensure_ascii=False)}. "
            f"Se deve prendere il suo posto: {json.dumps({**a_mano, 'sostituisci': True}, ensure_ascii=False)}. Se e' un'altra cosa, dagli un altro nome.")


def _dentro(argomenti: dict) -> set[str]:
    """Le righe e le frasi di un documento di crea_file."""
    fuori, da_vedere = set(), [argomenti.get(k) for k in ("sezioni", "fogli", "tabella")]
    while da_vedere and len(fuori) < 5000:
        x = da_vedere.pop()
        if isinstance(x, dict):
            da_vedere += x.values()
        elif isinstance(x, (list, tuple)) and x and not any(isinstance(y, (list, tuple, dict)) for y in x):
            fuori.add(" | ".join(_testo(y) for y in x))
        elif isinstance(x, (list, tuple)):
            da_vedere += x
        elif isinstance(x, str):
            fuori |= _righe(x)
    return fuori


_E_UN_FOGLIO = ("spreadsheet", "excel")
_NOME_E_COGNOME = re.compile(r"[A-ZÀ-Ý][\w'’]{1,24}(?:[ \t][A-ZÀ-Ý][\w'’]{1,24}){1,3}")
_QUALUNQUE = frozenset("lettera lettere documento file foglio tabella elenco relazione testo word excel letter document sheet table list report della delle dello degli sulla sulle nella dalla alla alle con per the for".split())


def _valori(testo: str) -> set[str]:
    """I numeri che dicono qualcosa: importi, date, numeri di preventivo. «1.551,00» e «1551» sono lo stesso; un anno da solo non dice niente."""
    trovati = (re.sub(r"\D", "", re.sub(r"[.,]\d\d\Z", "", m[0])) for m in re.finditer(r"(?<!\w)\d(?:[\d.,/-]{0,18}\d)?(?!\w)", testo[:120_000]))
    return {v for v in trovati if len(v) > 2 and not re.fullmatch(r"(?:19|20)\d\d", v)}


def _stessa_tabella(prima: set[str], adesso: set[str]) -> bool:
    """Almeno meta' delle righe di prima ci sono ancora, anche con «1551» al posto di «1.551,00 €»."""
    from . import una_riga_ognuno
    voci = lambda r: {v for c in r[:400].split(" | ")[:12] if (v := una_riga_ognuno._casella(c))[0]}  # noqa: E731
    conti = lambda x: {v for v in x if v[0] != "testo"}  # noqa: E731
    a, b = ([v for v in map(voci, sorted(x)[:150]) if len(v) > 1] for x in (prima, adesso))   # il nome del foglio e i titoletti, da soli, non sono righe
    coi_conti = [x for x in a if conti(x)]   # la riga dei nomi delle colonne non dice niente: «Mese, Che cosa, Euro» c'e' in tutti i fogli delle spese
    uguali = lambda x, y: len(x & y) > 1 and (not (n := conti(x)) or len(n & y) * 2 > len(n))  # noqa: E731
    trovate, quante = sum(any(uguali(x, y) for y in b) for x in coi_conti or a), len(coi_conti or a)
    return trovate * 2 >= quante > 0 if coi_conti else trovate > 2 and (trovate - 1) * 2 >= quante - 1


def _parole(righe) -> set[str]:
    return {p for r in righe for p in re.findall(r"\d+|[^\W\d_]{4,}", liscio(str(r)[:2000]))}


def _quasi_uguali(prima, adesso) -> bool:
    """Meta' delle righe uguali, o quasi tutte le parole: rifatto con «Lavori in quota (8 ore)» al posto di «lavori in quota» di righe uguali non ne ha piu' (26/12/2026)."""
    if len(prima & adesso) * 2 >= len(prima):
        return True
    p, a = _parole(prima), _parole(adesso)
    return len(p) > 5 and len(p & a) * 3 >= len(p) * 2


def _lo_stesso(stato: dict, prima: set[str], adesso: set[str], foglio: bool, chiesto, col_titolo: bool) -> bool:
    """Quasi le stesse righe; o, per una lettera, la stessa persona e un numero vero in comune, anche se le parole sono altre. col_titolo: hanno anche lo stesso titolo."""
    if not prima or di_un_altro(prima, adesso):
        return False
    contano = prima if col_titolo else set() if foglio else {r for r in prima if len(r) > 39}   # «Cordiali saluti» e la firma ci sono in tutte le sue lettere
    if contano and _quasi_uguali(contano, adesso):
        return True
    if foglio:
        return _stessa_tabella(prima, adesso)
    a, b = "\n".join(prima)[:60_000], "\n".join(adesso)[:60_000]
    if len(b) * 2 < len(a):   # un appunto al posto della lettera intera
        return False
    firma = lambda righe: {liscio(r) for r in righe if len(r) < 90 and _NOME_E_COGNOME.fullmatch(r)}  # noqa: E731
    if not (_destinatari(prima) & _destinatari(adesso) or firma(prima) & firma(adesso)):
        return False
    comuni = _valori(a) & _valori(b)
    return bool(comuni) and bool(comuni & _valori(" ".join([str(chiesto or "")[:10_000], *(str(t)[:4000] for t in list((stato.get("documenti_letti") or {}).values())[:40])])))


_UN_ALTRO = re.compile(r"\b(?:altr[oaie]|second[oaie]|another|other)\b", re.IGNORECASE)


_MESI_E_GIORNI = frozenset(p[:5] for p in "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedi martedi mercoledi giovedi venerdi sabato domenica primavera estate autunno inverno mattina "
                           "pomeriggio sera january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday enero febrero marzo abril mayo junio julio agosto "
                           "janvier fevrier mars avril mai juin juillet aout januar februar marz juni juli".split())
_NOME_IN_MEZZO = re.compile(r"(?<=[^\W_][ ,(«\"“])[A-ZÀ-Ý][^\W\d_]{2,30}")


_NOME_INTERO = re.compile(r"(?<=[a-zà-ÿ,(] )[A-ZÀ-Ý][a-zà-ÿ]{2,20} [A-ZÀ-Ý][a-zà-ÿ]{2,20}\b")


def _dice_di_chi(parole: set[str], chiesto) -> bool:
    """«gennaio», «Anna»: una parola che dice di quale parla, non come si chiama il foglio."""
    return bool(parole & _MESI_E_GIORNI) or bool(parole & {liscio(n)[:5] for n in _NOME_IN_MEZZO.findall(str(chiesto or "")[:6000])})


def _titoli_diversi(uno: str, altro: str, foglio: bool, chiesto="") -> bool:
    """«Relazione 2025» e «Relazione 2026», «Disdetta palestra» e «Richiesta rimborso palestra»: ognuno dice una cosa che l'altro non dice. «Conti» e «Altri conti»: lo dice il titolo che e' un altro."""
    if bool(_UN_ALTRO.search(uno[:200])) != bool(_UN_ALTRO.search(altro[:200])):
        return True
    parole = [{p[:5] for p in re.findall(r"[^\W\d_]{3,}", liscio(t[:200])) if p not in _QUALUNQUE} for t in (uno, altro)]
    if foglio and not (re.search(r"\d", uno) and re.search(r"\d", altro)):   # «Preventivi» e «Confronto»: lo stesso foglio si chiama in tanti modi, e lo dicono le righe. «Presenze gennaio» e «Presenze febbraio» no
        return _dice_di_chi(parole[0] - parole[1], chiesto) and _dice_di_chi(parole[1] - parole[0], chiesto)
    numeri = [set(re.findall(r"\d+", t[:200])) for t in (uno, altro)]
    return any(bool(a - b) and bool(b - a) for a, b in (numeri, parole))


def _cambia_solo_il_titolo(uno: str, altro: str, prima: set[str], adesso: set[str], chiesto) -> bool:
    """«Candidatura affitto signora Moro», poi «Casa - lettera per signora Moro»: tre Word della stessa lettera (27/12/2026). Ci vuole di piu' di un numero in comune: quasi lo stesso testo, o due cifre e la
    stessa persona. E se le due cose le ha dette tutte e due l'utente («la disdetta e la richiesta di rimborso»), sono due."""
    if bool(_UN_ALTRO.search(uno[:200])) != bool(_UN_ALTRO.search(altro[:200])) or re.findall(r"\d+", uno[:200]) != re.findall(r"\d+", altro[:200]):
        return False
    una, altra = ({p[:5] for p in re.findall(r"[^\W\d_]{3,}", liscio(re.sub(r"_|(?<=[a-zà-ý])(?=[A-ZÀ-Ý])|\.docx?\Z", " ", t[:200]))) if p not in _QUALUNQUE} for t in (uno, altro))   # «lettera_MariaRossi.docx»
    dette = {p[:5] for p in re.findall(r"[^\W\d_]{3,}", liscio(str(chiesto or "")[:6000]))}
    for intero in _NOME_INTERO.findall(str(chiesto or "")[:6000]):   # «signora Ilaria Moro» e «signora Moro» sono la stessa persona: due lettere uguali (27/12/2026)
        pezzi = {p[:5] for p in liscio(intero).split()}
        if pezzi & una & altra:
            una, altra = una - (pezzi - altra), altra - (pezzi - una)
    if not dette or (una - altra) & dette and (altra - una) & dette or di_un_altro(prima, adesso) or _dice_di_chi(una - altra, chiesto) and _dice_di_chi(altra - una, chiesto):
        return False
    lunghe = {r for r in prima if len(r) > 39}
    return bool(lunghe) and _quasi_uguali(lunghe, adesso) or bool(_destinatari(prima) & _destinatari(adesso)) and len(_valori("\n".join(prima)) & _valori("\n".join(adesso))) > 1


# «…e poi fammela anche in inglese», «fammene anche una più breve», «una formale, l'altra alla mano», «e traducila»: ne vuole due, e la seconda non e' la prima rifatta. Stessa ditta e stesso numero di
# preventivo: quella in inglese prendeva il posto di quella in italiano, e all'utente ne restava una (27/12/2026). Prima si guarda che cosa c'e' scritto dentro, poi che cosa ha chiesto lui:
# - in un'altra lingua, e lui ha nominato una lingua o una traduzione: sono due;  - nella stessa lingua: sono due solo se ne ha chiesta piu' d'una. «Scrivimi anche la lettera in inglese», rifatta, e' una sola.
_LINGUA = r"(?:ingles[ei]|frances[ei]|tedesc[oa]|spagnol[oa]|portoghes[ei]|italian[oa]|english|french|german|spanish|portuguese|italian)"
_COME = r"(?:brev[ei]|cort[aeio]|lung[aeio]|ridott[ao]|sintetic[ao]|formal[ei]|informal[ei]|semplic[ei]|seri[ao]|simpatic[ao]|alla\s{1,3}mano|short(?:er)?|long(?:er)?|formal|informal)"
_FINITA = r"(?=\s{0,3}(?:[,.;:!?)]|\Z|(?:e|ed|da|per|too|and|also|che)\b))"   # «una breve nota in fondo» non e' una seconda lettera
_NOMINA_LINGUE = re.compile(rf"\b(?:{_LINGUA}|lingu[ae]|languages?|tradu[czr]\w{{0,9}}|tradott[oaie]|translat\w{{1,4}})\b", re.IGNORECASE)
_ALTRA_VERSIONE = re.compile(rf"\b(?:due|both|two)\s{{1,3}}(?:version[ie]s?|toni|versions|copie)\b|\b(?:tengo|tieni|voglio|vorrei)\s{{1,3}}tutt[ei]\s{{1,3}}(?:e\s{{1,3}})?due\b|"
                             rf"\b(?:fammene|fanne|preparamene|preparane|scrivimene|scrivine)\s{{1,3}}(?:(?:poi|anche|pure|un['’]?\s?altr[oa]|due)\b)|\b(?:fammene|fanne|preparamene|scrivimene)\s{{1,3}}un[ao]\s{{1,3}}(?:pi[uù]|meno)\s{{1,3}}{_COME}{_FINITA}|"
                             rf"\b(?:anche|pure|poi|dopo|e|and|also|plus)\s{{1,3}}(?:(?:fammi|preparami|scrivimi|fai|anche|pure|make|write)\s{{1,3}}){{0,2}}(?:una?|quella|la|l['’]altra|a|an|the)\s{{1,3}}(?:second[ao]\s{{1,3}})?(?:version[ei]\s{{1,3}})?(?:(?:pi[uù]|meno)\s{{1,3}})?{_COME}(?:\s{{1,3}}(?:one|version))?{_FINITA}|"
                             rf"\bun[ao]\s{{1,3}}{_COME}\b[^.;!?\n]{{0,30}}?\b(?:un[ao]|l['’]altr[ao])\s{{1,3}}{_COME}{_FINITA}|\bin\s{{1,3}}versione\s{{1,3}}{_COME}\b[^.;!?\n]{{0,20}}?\bversione\s{{1,3}}{_COME}\b", re.IGNORECASE)


def _altra_versione(stato: dict, chiesto, prima: set[str] | None, adesso: set[str]) -> bool:
    """Della stessa cosa ne ha chiesta piu' d'una, e questa e' l'altra. Deve averlo detto lui: dopo un «sì, fallo» nella richiesta c'e' anche la risposta di Jack, con le sue proposte."""
    if not prima or prima == adesso:
        return False
    una, altra = (fatto_lingue.lingua("\n".join(sorted(r for r in x if len(r) > 25))[:6000]) for x in (prima, adesso))
    dice = _NOMINA_LINGUE if una and altra and una != altra else _ALTRA_VERSIONE
    if not dice.search(str(chiesto or "")[:6000]):
        return False
    if not stato.get("detti_prima"):
        return True
    from . import estranei   # solo qui: si appoggia ad altri
    return bool(dice.search(estranei.chiesto_da_lui(stato)[:6000]))


def quale(stato: dict, tipo: str, argomenti: dict, uno: bool, chiesto="") -> str:
    """La chiave di un documento fra quelli creati adesso. Con un'AI vera, «Lettera accettazione preventivo - Pontelungo» in una tappa e «Lettera di accettazione preventivo» in quella dopo: due file nella
    cartella e due pulsanti (26/12/2026). Se e' quello di prima con un altro titolo la chiave e il nome del file restano quelli di prima, che l'AI puo' avere gia' detto; dentro c'e' l'ultimo."""
    titolo, creati = str(argomenti.get("titolo") or ""), stato.get("creati_qui") or {}
    chiave = f"{tipo} {argomenti.get('titolo')}"
    adesso, foglio = _dentro(argomenti), any(x in tipo for x in _E_UN_FOGLIO)
    if uno and titolo.strip() and chiave in creati and chiave not in (stato.get("fogli_da_rifare") or {}) and _altra_versione(stato, chiesto, creati[chiave], adesso):
        n = next((n for n in range(2, 10) if creati.get(f"{chiave} ({n})") in (None, adesso)), 9)   # l'altra versione, con lo stesso titolo della prima: sul PC il suo file prendeva il posto dell'altro. Ha il suo nome: «… (2)»
        argomenti["titolo"] = f"{titolo} ({n})"
        return f"{chiave} ({n})"
    if not uno or chiave in creati:
        return chiave
    for k in reversed(list(creati)):
        vecchio = "" if k == f"{tipo} None" else k[len(tipo) + 1:]
        if k.startswith(f"{tipo} ") and (not _titoli_diversi(vecchio, titolo, foglio, chiesto) or not foglio and _cambia_solo_il_titolo(vecchio, titolo, creati[k], adesso, chiesto)) and _lo_stesso(stato, creati[k], adesso, foglio, chiesto, False) and not _altra_versione(stato, chiesto, creati[k], adesso):
            argomenti["titolo"] = vecchio
            for note in ("righe_senza_posto", "righe_di_troppo"):   # chi manca nel foglio (una_riga_ognuno.py): vale quello di adesso, col nome di prima
                fuori = stato.get(note) or {}
                if chi := fuori.pop(titolo, None):
                    fuori[vecchio] = chi
                else:
                    fuori.pop(vecchio, None)
            return k
    return chiave


def rifatto(stato: dict, quale: str, argomenti: dict, uno: bool = True, chiesto="") -> bool:
    """crea_file con lo stesso titolo, un attimo dopo, e quasi le stesse righe: e' quello di prima corretto, e prende il suo posto. Restavano «Attestati.xlsx», sbagliato, e «Attestati (2).xlsx» (26/12/2026).
    uno: di quel tipo ne ha chiesto uno solo (nella_cartella.uno_di_questi); se ne voleva due quasi uguali restano tutti e due."""
    prima, adesso = stato.setdefault("creati_qui", {}).get(quale), _dentro(argomenti)
    stato["creati_qui"][quale] = adesso
    if uno and prima and quale not in (stato.get("fogli_da_rifare") or {}) and _altra_versione(stato, chiesto, prima, adesso):   # «…e fammela anche in inglese»: restano tutte e due
        return False
    return uno and bool(prima) and _lo_stesso(stato, prima, adesso, any(x in quale[:90] for x in _E_UN_FOGLIO), chiesto, True)


def da_completare(stato: dict, nome: str, a: dict, esito) -> dict | None:
    """Ha creato un Word a meta', e adesso scrive il testo intero con pc_file_cambia senza dire quale file: e' quello. Cinque volte «Di' il nome del file», e poi altri due Word (27/12/2026)."""
    testo, word = str(a.get("testo") or ""), [k for k in stato.get("creati_qui") or {} if "wordprocessing" in k or "msword" in k]
    if nome != "pc_file_cambia" or len(word) != 1 or not str(esito).startswith("Errore") or len(testo) < 200 or any(a.get(k) for k in ("file", "cerca", "nomi", "in", "cartella", "dati")):
        return None
    prima, adesso = stato["creati_qui"][word[0]], _righe(testo)
    titolo = word[0].split(" ", 1)[1] if " " in word[0] else ""
    if not prima or di_un_altro(prima, adesso) or not _quasi_uguali({r for r in prima if r != _testo(titolo)} or prima, adesso):
        return None
    return {"formato": "word", "titolo": "" if titolo == "None" else titolo, "sezioni": [{"titolo": "", "testo": testo}]}


def in_due_versioni(stato: dict, tipo: str, chiesto) -> bool:
    """Di questo tipo ne ha chieste due versioni, e sono state create tutte e due: sul PC, col nome che ha detto lui, la seconda non va sopra alla prima."""
    creati = [x for k, x in (stato.get("creati_qui") or {}).items() if k.startswith(f"{tipo} ")][-2:]
    return len(creati) == 2 and _altra_versione(stato, chiesto, *creati)


def suo(stato: dict, a: dict) -> bool:
    """Sta sostituendo un file che ha scritto lui in questa richiesta: non c'e' niente da chiedere all'utente."""
    return a.get("azione") == "scrivi" and bool(_uno(a)) and bool(_suo_di_prima(stato, a))


def segna(stato: dict, a: dict, esito: dict, voluto: dict) -> None:
    """voluto: la chiamata com'era, prima di finire su «… (2).txt»."""
    if a.get("azione") != "scrivi" or not str(esito.get("testo") or "").startswith("Scritto") or not (nomi := esito.get("file")):
        return
    li = str(esito.get("in") or cartella(a)).rstrip("/\\")
    scritto = {"file": f"{li}/{nomi[0]}", "testo": str(a.get("testo") or "")}
    stato.setdefault("scritti_qui", {}).update({_chiave(voluto): scritto, _chiave({"file": scritto["file"]}): scritto})


# ------------------------------------------------------------------ «quelli che ho già fatto lasciali come sono», con qualunque strumento

_LI_CAMBIANO = ("scrivi", "cambia_testo", "sposta_righe", "rinomina", "sposta", "cestina")
_CON_JACK_CODE = {"scrivi_file": {"azione": "scrivi", "sostituisci": True}, "modifica_file": {"azione": "cambia_testo"}, "elimina_file": {"azione": "cestina"}}   # gli stessi gesti con gli strumenti di Jack Code: «scrivi_file» riscrive sopra
COMANDI = ("esegui_comando", "pc_comando")
_FATTI = r"(?:fatt|scritt|preparat|compilat|creat|salvat|buttat|mess|stampat|pront|fini)"
# Tutti quelli che ci sono gia': «quelli che ci sono già», «qualcuno l'ho già fatto io». «Quelli che hanno già la data» no: gli altri li vuole cambiati.
_GIA_FATTI = re.compile(rf"\bce\s{{1,3}}(?:n'[eè]|ne\s{{1,3}}sono)\s{{1,3}}gi[aà]\b|\b(?:ci\s(?:sono|stanno|fossero|trovi)|c'[eè]|sono|stanno)\s{{1,3}}(?:gi[aà]|di\s{{1,3}}gi[aà])\s{{0,3}}(?=[,.;:)]|\Z|(?:l[iìà]|dentro|nella?|lasci\w{{1,4}}|salt\w{{1,4}}|non|{_FATTI}\w{{0,2}})(?!\w))|\bgi[aà]\s{{1,3}}(?:ci\s{{1,3}}sono|c'[eè]|l[iì]\b|present[ei]\b|esistent[ei]\b|(?:li\s{{1,3}}ho\s{{1,3}})?{_FATTI}[ioae]\b)|\besist(?:ono|e|enti|ente|ano)\b|"
                        rf"\b(?:ho|ha|abbiamo|hanno|avevo|aveva|avevamo)\s{{1,3}}(?:gi[aà]\s{{1,3}})?{_FATTI}\w{{0,2}}\s{{1,3}}(?:gi[aà]|io|da\s{{1,3}}sol[oa]|a\s{{1,3}}mano)\b|\b(?:already|existing)\b(?!\s{{1,3}}(?:ha[sv]e?|with|contain))|"
                        r"\b(?:schon|bereits)\s{1,3}(?:da|dort|gemacht|geschrieben|erstellt|fertig|vorhanden\w{0,2}|gibt)\b|\b(?:vorhandene|bestehende)\w{0,2}\b|\bd[ée]j[aà]\s{1,3}(?:l[aà]|fait\w{0,2}|[ée]crit\w{0,2}|cr[ée][ée]\w{0,2}|pr[êe]t\w{0,2}|dans)|\bya\s{1,3}(?:est[aá]n|existen|hay|(?:he|los\s{1,3}he|las\s{1,3}he)\s{1,3}\w{4,12}|hechos|hechas|escrit[oa]s)\b|"
                        r"\bj[aá]\s{1,3}(?:est[aã]o|existem|fiz|escrevi|feit[oa]s|escrit[oa]s|l[aá])\b", re.I)
_LASCIALI = re.compile(r"\b(?:lasci(?:a|al[oaie]|are|arl[oaie]|ate|atel[oaie])|salt(?:a|al[oaie]|are|arl[oaie])|ignor\w{1,6}|tien(?:i|il[oaie])|rest(?:a|ano|ino|i)|rimang\w{1,4}|(?:non|senza|evit\w{1,5})\s{1,3}(?:l[oaie]\s{1,3}|me\s{1,3}l[oaie]\s{1,3}|di\s{1,3})?(?:tocc|cambi|modific|riscriv|sovrascriv|rif|rovin)\w{0,6}|leave|keep|skip|ignore|"
                       r"(?:don't|do\s{1,3}not|without|never)\s{1,3}(?:touch|chang|overwrit|rewrit|modify|edit)\w{0,3}|unchanged|untouched|lass\w{0,3}|nicht\s{1,3}(?:[äa]nder|anfass|anr[üu]hr|[üu]berschreib)\w{0,3}|laiss\w{1,3}|(?:ne|sans)\s{1,3}(?:l[ea]s?\s{1,3})?(?:touch|chang|modifi)\w{0,3}|touche\s{1,3}pas|d[ée]ja\w{0,3}|"
                       r"no\s{1,3}(?:l[oa]s?\s{1,3})?(?:toques|cambies|modifiques)|deix\w{1,4}|n[ãa]o\s{1,3}(?:mex|toque|mude|alter)\w{0,3})\b", re.I)
_DI_QUELLI = re.compile(r"\W{0,4}(?:(?:e|and|und|et|y)\s{1,3})?(?:quell[ie]|quest[ie]|l[ie]\b|lasci|non\b|those|them|leave|don't|do\s{1,3}not|die\b|diese|lass|ceux|celles|laisse|esos|esas|d[ée]jal|esses|essas|deixa)", re.I)
# «Chi nell'elenco c'è già lascialo com'è», «quelle che nel programma ci sono già»: sono righe, e il foglio dove stanno si deve poter cambiare.
_NON_FILE = re.compile(r"\b(?:nel|nello|nella|nell'|sul|sullo|sulla|sull'|in|on|im|dans|en|no|na)\s{0,3}(?:the\s{1,3}|der\s{1,3}|l'|la\s{1,3}|le\s{1,3}|el\s{1,3})?(?:elenco|foglio|tabella|programma|gestionale|registro|agenda|calendario|rubrica|lista|list|sheet|spreadsheet|table|program|app|liste|tabelle|programm|feuille|tableau|programme|hoja|tabla|lista|planilha|tabela)\b|"
                       r"\b(?:chi|person[ae]|client[ie]|soc[ie]|rig(?:a|he)|voc[ei]|casell[ae]|colonn[ae]|cell[ae]|prezz[io]|row|cell|column|who)\b", re.I)
_NEGATO = re.compile(r"(?i)\b(?:non|senza|evita di|don't|do not|without|never|nicht|ne|sans|sin|n[ãa]o|sem)\s{1,3}(?:\w{1,12}\s{1,3})?\w{1,20}")
# Se l'ha chiesto lui: «i cartellini vecchi spostali in Archivio», «rinomina quelli che ci sono»
_LO_CHIEDE = {
    "sposta": re.compile(r"\b(?:spost|trasfer|archivi|raggrupp|riordin|mov(?:e|ing)\b|verschieb|d[ée]plac|muev|mover)", re.I), "rinomina": re.compile(r"\b(?:rinomin|renam|cambi\w{1,4}\s{1,3}(?:il\s{1,3})?nome|umbenenn|renomm|renombr|renome)", re.I),
    "cestina": re.compile(r"\b(?:cestin|butt\w|cancell|elimin|delet|remov|trash|l[öo]sch|supprim|effac|borra|apag)", re.I),
    "cambia_testo": re.compile(r"\b(?:corregg|modific|sostitu|cambi|aggiorn|aggiung|correct|replac|chang|updat|fix|korrigier|ersetz|corrig|remplac|reemplaz|substitu|actualiz|atualiz)", re.I)}
_LO_CHIEDE["sposta_righe"] = _LO_CHIEDE["cambia_testo"]


def lasciali(chiesto) -> list[str]:
    """Le frasi dove chiede di lasciare stare i file che ci sono gia'. [] = non l'ha detto, o non parla di tutti quei file."""
    pezzi, fuori = pronti_fogli._pezzi(chiesto), []
    for i, f in enumerate(pezzi):
        if _NON_FILE.search(f):
            continue
        if pronti_fogli._SOLO_NUOVI.search(f):
            fuori.append(f)
        elif _GIA_FATTI.search(f):
            poi = [f] if _LASCIALI.search(f) else [f, pezzi[i + 1]] if i + 1 < len(pezzi) and _DI_QUELLI.match(pezzi[i + 1]) and _LASCIALI.search(pezzi[i + 1]) else []   # «Qualcuno l'ho già fatto io. Quelli lasciali come sono.»
            fuori += poi if poi and not any(pronti_fogli._aggiorna(_NEGATO.sub(" ", x)) for x in poi) else []
    return fuori


def _il_resto(chiesto) -> str:
    """Quello che chiede di fare, senza le frasi dove dice che cosa lasciare stare."""
    da_parte = lasciali(chiesto)
    return " ".join(f for f in pronti_fogli._pezzi(chiesto) if f not in da_parte)


def _chiesto_da_lui(azione: str, chiesto) -> bool:
    return azione in _LO_CHIEDE and bool(_LO_CHIEDE[azione].search(_NEGATO.sub(" ", _il_resto(chiesto))))


def con_jack_code(nome: str, a: dict) -> dict | None:
    """Lo stesso gesto fatto con gli strumenti di Jack Code, detto come quelli dei file. None = non cambia un file."""
    return {**_CON_JACK_CODE[nome], "file": [str(a.get("percorso") or "")]} if nome in _CON_JACK_CODE and isinstance(a, dict) else None


def dove_guardare(stato: dict, chiesto) -> list[str]:
    """Le cartelle dove vanno i file nuovi, quando l'utente ha detto di lasciare stare quelli che ci sono gia': li' dentro ci sono i suoi. [] = non l'ha detto, o non si sa dove: il foglio dell'elenco resta libero."""
    if not lasciali(chiesto):
        return []
    sua, dette = str((stato.get("file_per_riga") or {}).get("cartella") or ""), []
    for nome in ["zzzz.txt", *(f for f, *_ in da_un_file.nomi(str(chiesto)[:6000])[:12])]:   # se no, quella di un file col suo nome: «scrivi Vento.txt nella cartella Cartellini. Quelli che ci sono già lasciali»
        dette = dette or dove_scriverlo.cartelle({"azione": "scrivi", "file": [nome]}, chiesto)
    return [*([sua] if sua else []), *dette]


def c_erano(stato: dict, elenco) -> None:
    """Che cosa c'era in quella cartella prima di cominciare a scriverci, detto dal PC: si guarda una volta sola."""
    cartella, file = nomi_da_esempio.nell_elenco(str(elenco or ""))
    stato["c_erano"] = {"cartella": cartella, "file": file} if cartella else {}


def _posto(percorso) -> list[str]:
    return [_STESSA.get(x, x) for x in (liscio(y).strip() for y in re.split(r"[\\/]", str(percorso or ""))) if x and x != "."]


def _e_li(cartella_detta, stato: dict) -> bool:
    """La cartella della chiamata e' quella: scritta intera, o solo «Cartellini». Senza cartella il PC cerca quel nome, e trova quello."""
    detta, sua = _posto(cartella_detta), _posto(stato["c_erano"]["cartella"])
    n = min(len(detta), len(sua), 2)
    return not n or detta[-n:] == sua[-n:]


def _suoi(stato: dict, chiesto) -> list[str]:
    """I file che c'erano gia', senza quelli che l'utente nomina perche' li vuole cambiati («aggiorna Notturno.txt») e senza quelli di Jack."""
    per_farlo = liscio(_il_resto(chiesto))
    detto = lambda f: re.search(rf"(?<!\w){re.escape(liscio(f.rpartition('.')[0] or f))}(?!\w)", per_farlo)  # noqa: E731
    return [f for f in stato["c_erano"]["file"] if not detto(f) and not _suo_di_prima(stato, {"file": f, "cartella": stato["c_erano"]["cartella"]})]


def da_lasciare(stato: dict, a: dict, chiesto) -> str:
    """Sta cambiando, rinominando, spostando o buttando un file che c'era gia', e l'utente ha chiesto di lasciarlo com'e'. "" = va bene."""
    if not (stato.get("c_erano") or {}).get("file") or a.get("azione") not in _LI_CAMBIANO or _nuovo(a) or _chiesto_da_lui(a["azione"], chiesto):   # uno nuovo con lo stesso nome lo guarda fermo()
        return ""
    file = [str(x).strip().strip("\"'«»") for x in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") if isinstance(a.get("file"), (list, tuple)) else []) if str(x).strip()]
    if not file and a["azione"] in ("rinomina", "sposta", "cestina") and a.get("cartella") and _e_li(a["cartella"], stato):   # senza nomi vuol dire tutti
        file = ["*"]
    toccati = []
    for f in file[:300]:
        dove, _, nome = re.match(r"(?s)\A(.*?)([\\/]?)([^\\/]*)\Z", f).groups()
        if _e_li(f"{a.get('cartella') or ''}/{dove}", stato):
            toccati += [s for s in _suoi(stato, chiesto) if liscio(s) == liscio(nome) or re.search(r"[*?]", nome) and fnmatch.fnmatch(s.lower(), nome.lower())]
    toccati = list(dict.fromkeys(toccati))
    if not toccati:
        return ""
    return (f"NON CAMBIATO: {_detti(toccati)} c'er{'a' if len(toccati) == 1 else 'ano'} gia', e l'utente ha chiesto di lasciare com'e' quello che ha gia' fatto. Va bene anche se e' diverso dall'elenco. "
            + ("Rifai la chiamata senza, e passa ai prossimi." if len(file) > 1 or file == ["*"] else "Passa al prossimo."))


def _detti(nomi: list[str]) -> str:
    return ", ".join(f"«{x}»" for x in nomi[:6]) + (f" e altri {len(nomi) - 6}" if len(nomi) > 6 else "")


_GESTI = {"cestina": ("del", "erase", "rm", "remove-item", "ri"), "rinomina": ("ren", "rename", "rename-item", "rni"), "sposta": ("move", "mv", "move-item", "mi")}   # gli altri scrivono: «>», tee, Set-Content
_TOGLIE = "|".join(x for y in _GESTI.values() for x in y)
_CAMBIA = rf"(?:{_TOGLIE}|sc|ac|clc|set-content|add-content|clear-content|out-file|tee|sed)"
_DOVE_VA = re.compile(r"\b(?:cd|chdir|pushd|set-location|sl)\s{1,3}(?:/d\s{1,3})?(?:\"(?P<a>[^\"\n]{1,300})\"|'(?P<b>[^'\n]{1,300})'|(?P<c>[^\s&|;<>\"']{1,300}))", re.I)


def nel_comando(stato: dict, comando, chiesto) -> str:
    """Un comando che riscrive, sposta o cancella un file che c'era gia', e che l'utente ha chiesto di lasciare. "" = va bene."""
    if not (stato.get("c_erano") or {}).get("file") or not isinstance(comando, str) or not re.search(rf"(?i)>|\b{_CAMBIA}\b", comando[:20000]):
        return ""
    testo, toccati = liscio(comando[:20000].replace("’", "'")), []

    def li(m) -> bool:   # la cartella scritta davanti al nome, o quella dove il comando e' andato prima
        if (gesto := next((k for k, v in _GESTI.items() if m["gesto"] in v), "")) and _chiesto_da_lui(gesto, chiesto):
            return False
        if m["dove"]:
            return _e_li(m["dove"], stato)
        andato = [x for x in _DOVE_VA.finditer(testo) if x.start() < m.start()]
        return _e_li(next(v for v in andato[-1].groups() if v), stato) if andato else _posto((stato.get("luogo_pc") or {}).get("cartella"))[-1:] == _posto(stato["c_erano"]["cartella"])[-1:]
    for s in _suoi(stato, chiesto)[:300]:
        if (nome := liscio(s)) in testo:
            modo = rf"(?:>\s{{0,3}}|\b(?P<gesto>{_CAMBIA})\b[^&|;\n<>]{{0,300}}?[\s\"'\\/])[\"']?(?P<dove>(?:[^\"&|;<>\n]{{0,300}}[\\/])?){re.escape(nome)}(?!\w)"
            toccati += [s] if any(li(m) for m in re.finditer(modo, testo)) else []
    if not toccati and "*" in testo:   # «del *.txt», li' dentro
        for m in re.finditer(rf"\b(?P<gesto>{_TOGLIE})\b\s{{1,3}}(?:[-/]\w{{1,10}}\s{{1,3}}){{0,4}}[\"']?(?P<dove>(?:[^\"&|;<>\n*]{{0,300}}[\\/])?)(?P<quali>[\w.-]{{0,40}}\*[\w.*-]{{0,40}})", testo):
            toccati += [s for s in _suoi(stato, chiesto) if fnmatch.fnmatch(liscio(s), m["quali"])] if li(m) else []
    if not toccati:
        return ""
    toccati = list(dict.fromkeys(toccati))
    return (f"NON ESEGUITO: questo comando cambia {_detti(toccati)}, che c'er{'a' if len(toccati) == 1 else 'ano'} gia': l'utente ha chiesto di lasciare com'e' quello che ha gia' fatto, anche se e' diverso dall'elenco. "
            "Passa ai prossimi, uno per volta, con pc_file_cambia «scrivi».")
