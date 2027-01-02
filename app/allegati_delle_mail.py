"""Le mail salvate sul PC, lette da Jack: il testo, e quello che c'e' scritto negli allegati (1/1/2027). Come si aprono sta in mail_salvata.py; qui c'e' la parte del server:
- parole():  la mail in chiaro al posto del suo codice, con dentro le parole dei PDF, Word ed Excel allegati;
- nota():    «tirami fuori gli allegati»: la chiamata pronta, con tutte le mail e la cartella detta; se l'AI risponde senza farla, la fa l'app;
- fermo():   copiare le mail, o farne uno zip, non e' tirare fuori gli allegati."""
from __future__ import annotations

import json
import re

from . import mail_salvata
from .quale_riga import liscio

_CHI = r"(?:mi|me|ce|te|li|le|lo|la|meli|mele|celi|teli|mel[oa])?"   # «salvameli», «tirarli»
# Solo quello che si chiede adesso («tirami», «salvare», «mi scaricheresti»): «li ho gia' salvati» e' gia' fatto
_VERBO = (rf"(?:tir(?:a|are?|i|ate|eresti|erai)|estra(?:i|rre?|rresti|ete)|salv(?:a|are?|i|ate|eresti)|scaric(?:a|are?|hi|ate|heresti)|stacc(?:a|are?|hi|ate)|recuper(?:a|are?|i|ate)|separ(?:a|are?|i|ate)|port(?:a|are?|i|ate)|"
          rf"mett(?:i|ere?|ete|eresti)|copi(?:a|are?|ate)?|spost(?:a|are?|i|ate)|prend(?:i|ere?|ete)){_CHI}|extract|save|download|detach|copy|move|put|pull")
_POSTI = {"Desktop": r"desktop|scrivania", "Documenti": r"documenti|documents", "Download": r"downloads?|scaricati", "Immagini": r"immagini|pictures"}
_POSTO = "|".join(_POSTI.values())
_IN_MEZZO = (rf"(?:(?:fuori|via|out|me|all|tutti|tutte|tutto|anche|pure|subito|per favore|please|quindi|poi|sul|sulla|nei|nel|in|on|the|my|una|cartella|folder|da|dalla|dalle|dall'|dal|from|quest[aei]|quell[ae]|these|those|le|la|mia|mie|miei|mail|e-?mails?|email|messaggi?o?|posta|{_POSTO})\s{{1,3}}){{0,8}}")
_GLI = r"(?:(?:tutti\s{1,3})?(?:gli|quegli|questi|quei|i|the|all the|all|any|their|its|le|il)\s{1,3}(?:(?:due|tre|quattro|eventuali|vari|altri|loro|suoi|file|pdf|documenti|fogli)\s{1,3}){0,3}|l'|quell'|tutti\s{1,3})"
# «tirami fuori gli allegati», «salva sul desktop tutti gli allegati». Non «estrai dagli allegati gli importi», «metti in allegato il contratto», «metti in un elenco gli allegati»
_PRIMA = re.compile(rf"(?<![\w'])(?P<v>{_VERBO})\s{{1,3}}{_IN_MEZZO}{_GLI}(?:allegat[oi]|attachments?)\b")
# «gli allegati di quelle mail mettimeli sul desktop», «…hanno degli allegati, me li tiri fuori?»
_DOPO = re.compile(rf"\b(?:allegat[oi]|attachments?)\b(?P<fra>[^\n]{{0,90}}?)(?<![\w'])(?P<v>(?:me|ce|te)?\s?li\s{{1,3}}(?:puoi\s{{1,3}}|potresti\s{{1,3}})?{_VERBO}|(?:tira|estrai|salva|scarica|stacca|recupera|separa|porta|metti|copia|sposta|tirar|estrar|salvar|scaricar|metter|copiar|spostar)(?:me|ce)?li|(?:save|extract|download|put|pull|copy|move)\s{{1,3}}them)\b(?P<poi>[^.?!\n]{{0,90}})")
# «voglio gli allegati sul desktop», «mi servono gli allegati salvati in una cartella»: se dice dove li vuole. «Vorrei sapere che cosa c'e' negli allegati» no
_VOGLIO = re.compile(rf"(?:\b(?:voglio|vorrei|mi serv(?:e|ono)|dammi|i (?:want|need)|give me)\s{{1,3}}(?:avere\s{{1,3}})?{_GLI}(?:allegat[oi]|attachments?)|\b(?:gli|quegli) allegati\s[^.,;?!\n]{{0,50}}?\b(?:li (?:voglio|vorrei)|mi servono))\b[^.?!\n]{{0,60}}\b(?:fuori|a parte|salvati|in una cartella|(?:sul|sulla|nei|on the|on my|in my)\s{{1,3}}(?:miei\s{{1,3}})?(?:{_POSTO}))\b")
_NON_ADESSO = re.compile(r"(?:\b(?:non|no|senza|mai|don't|do not|not|without|never|can't|cannot|couldn't)(?:\s(?:me|mi|te|ti|ce|li|le|lo|gli|tu|mai|piu|ancora|devi|dovevi|dovresti|deve|voglio|vorrei|volevo|serve|servono|occorre|bisogna|importa|riesc\w|riusc\w{1,4}|so|sa|sono|e'?|c'e'?|ho|ha|posso|puo|stare|bisogno|necessario|chiesto|detto|di|a|ad|che|to|you|me|have|need|want)){0,6}|"
                          r"\b(?:evita(?:re)?|smett\w{1,4}|finit\w|prov\w{1,4}|provando) (?:di|a)|\bcome(?: si| faccio(?: a| ad)?| posso| potrei| devo| fai| fa| fare(?: a| per)?| riesco a)?|\bhow (?:do|can|to)(?: i| you)?|\b(?:che|cosa) succede se(?: li| le)?|"
                          r"\b(?:avevo|avevi|aveva|ho|hai|ha|abbiamo|i) (?:\w{1,10} )?(?:chiesto|detto|provato|finito|riuscit\w|fatto|asked|told)(?: you| him| her)?(?: di| a| ad| to)?|\bgia)\s{0,3}(?:me|mi|te|ti|ce)?\s{0,3}$")
_SOLO_ALCUNI = re.compile(r"\b(?:solo|soltanto|solamente|tranne|eccetto|escluso|esclusi|a parte (?:il|la|i|le|l'|quell\w)|only|except|ma non|but not|non quell\w|meno|primo|prima|second[oa]|terz[oa]|ultim[oa])\b")
_DEBOLE = re.compile(r"(?:(?:me|ce|te)?\s?li\s{1,3}(?:(?:puoi|potresti)\s{1,3})?)?(?:mett|port|prend|copi|spost|put|pull|copy|move)")   # «metti gli allegati»: nella risposta? Ci vuole anche dove
_UN_POSTO = re.compile(rf"(?:(?!\b(?:fogli\w|excel|tabell\w|word|file|elenc\w|lista|calendario|sito|risposta|sheet|table|(?:nella|alla|nell'|una) (?:e-?mail|mail))\b)[^.?!\n]){{0,70}}?\b(?:fuori|cartell\w+|folder|chiavetta|{_POSTO})\b")
_PER_ALTRO = re.compile(r"\s{1,3}(?:in (?:ordine|fila|un (?:elenco|excel|word|foglio|pdf|testo|unico)|una (?:tabella|lista|mail|riga))|insieme|a confronto|into (?:a|one) (?:list|table|pdf))\b")
_NUOVA = re.compile(rf"(?i)\b(?:in|nella|nell'|dentro(?: a| alla| ad)?|into|in the)\s{{1,3}}(?:(?:una|un'altra|la|mia|a|the)\s{{1,3}}){{0,2}}(?:(?:cartella|cartellina|folder)\s{{1,3}})(?:(?:nuova|che si chiama|chiamata|di nome|called|named)\s{{1,3}}){{0,2}}"
                    rf"[«\"“']?([^\W_][^\n«»\"“”.,;:?!/\\]{{0,50}}?)[»\"”']?\s{{1,3}}(?:(?:che ho|che c'è|che sta|che si trova|che è)\s{{1,3}})?(?:sul|sulla|nei|nel|dei|del|on the|in the|in my|in|on my)\s{{1,3}}(?:miei\s{{1,3}}|mio\s{{1,3}})?({_POSTO})\b")
_LI_CHIAMATA = re.compile(rf"(?i)\b(?:sul|sulla|nei|nel|in|on the|on my|in my)\s{{1,3}}(?:miei\s{{1,3}}|mio\s{{1,3}})?({_POSTO})\s{{1,3}}(?:(?:in|nella|dentro)\s{{1,3}}(?:(?:una|la|a)\s{{1,3}})?(?:cartella|cartellina|folder)\s{{1,3}})?(?:nuova\s{{1,3}})?(?:che si chiama|chiamata|di nome|e chiamala|called|named)\s{{1,3}}[«\"“']?([^\W_][^\n«»\"“”.,;:?!/\\]{{0,50}})")
_PERCORSO = re.compile(rf"(?i)(?<![\w/\\])({_POSTO})[/\\]([^\n«»\"“”.,;:?!]{{1,60}})")
_NUDO = re.compile(rf"(?i)\b(?:sul|sulla|nei|nel|in|on the|to the|in the|in my|on my|to my)\s{{1,3}}(?:miei\s{{1,3}}|mio\s{{1,3}})?({_POSTO})\b")
_DI_UNA = re.compile(r"\b(?:allegat[oi]|attachments?) (?:\w{1,8} ){0,2}?(?:della|dalla|nella|alla|quella|questa|una|dell'|dall'|nell'|this|that|the)\s?(?:ultima |prima |seconda |terza |sola )?(?:e-?mail|mail|pec|email)\b")   # «gli allegati della mail dell'IVA», e ne ha lette tre
_LI_STANNO = re.compile(r"(?i)\b(?:mail|messagg\w+|che (?:sono|ho|stanno)|salvat[aeo])\b(?:(?!\b\w{3,8}li\b|\bli\b|\bthem\b)[^.?!\n]){0,30}$")   # «dalle mail che ho sul desktop»: li' ci sono le mail, non gli allegati
_ALTRO_DOPO = re.compile(r"(?i)\s+(?:e|ed|and|poi|then|così|grazie|dimmi|che)\s")
MASSIMO_TESTO = 30_000


def parole(dati: bytes, nome: str) -> tuple[str, str]:
    """(la mail in chiaro, nota), coi testi dei suoi allegati."""
    from . import attachments   # solo qui: e' lui che chiama questa
    try:
        m = mail_salvata.apri(dati, nome)
    except ValueError:
        return attachments.estrai_testo(dati, "text/plain")
    suoi = [x for x in m["allegati"] if not x["disegnino"]]
    fuori = ["MAIL SALVATA" + (" (una PEC)" if m["pec"] else ""), *(f"{che}: {m[k]}" for che, k in (("Da", "da"), ("A", "a"), ("Anche a", "cc"), ("Data", "data"), ("Oggetto", "oggetto")) if m[k]), "", m["testo"][:200_000] or "(Nel testo non c'e' scritto niente.)", "",
             f"ALLEGATI ({len(suoi)}): " + ", ".join(f"«{x['nome']}»" for x in suoi[:60]) if suoi else "Non ha allegati" + (f", solo {n} immagini piccole dentro al testo (di solito la firma)." if (n := len(m["allegati"])) else "."),
             *(["Il file della mail finisce a meta': l'ultimo allegato puo' essere incompleto."] if m.get("tagliata") and suoi else [])]
    for x in suoi[:20]:
        try:
            testo = _nella_mail(x) if mail_salvata.e_una_mail(x["nome"]) else attachments.parole_del_file(x["dati"], x["nome"])[0].strip()
        except attachments.AttachmentError as exc:
            fuori += ["", f"Allegato «{x['nome']}»: non letto, {exc}."]
            continue
        if testo:
            fuori += ["", f"ALLEGATO «{x['nome']}», c'e' scritto:", testo[:MASSIMO_TESTO] + ("\n(continua: questo e' solo l'inizio)" if len(testo) > MASSIMO_TESTO else "")]
    if len(suoi) > 20:
        fuori += ["", f"Gli altri {len(suoi) - 20} allegati qui non sono stati aperti."]
    return "\n".join(fuori)[:400_000], ""


def _nella_mail(x: dict) -> str:
    """Una mail attaccata alla mail: chi, quando e che cosa dice. I suoi allegati sono gia' nell'elenco."""
    try:
        m = mail_salvata.apri(x["dati"], x["nome"])
    except ValueError:
        return ""
    return "\n".join([*(f"{che}: {m[k]}" for che, k in (("Da", "da"), ("A", "a"), ("Data", "data"), ("Oggetto", "oggetto")) if m[k]), "", m["testo"]]).strip()


def _li_vuole(chiesto) -> int:
    """Dove, nella richiesta, dice di tirarli fuori. -1 = non lo chiede: «che cosa dicono gli allegati», «gli allegati li ho gia' salvati», «non tirarli fuori»."""
    t = re.sub(r"\battaccat([oi])(?= (?:a|ad|alla|alle|all'|in|nella|nelle|dentro)\b)", r"allegat\1 ", liscio(str(chiesto or "")[:6000]))   # «tira fuori i pdf attaccati a queste mail»: lunga uguale, perche' il punto trovato qui si cerca anche nella frase vera
    for come in (_PRIMA, _DOPO, _VOGLIO):
        for m in come.finditer(t):
            i = m.start("v") if "v" in come.groupindex else m.start()
            poi = "" if come is _VOGLIO else m["poi"] if come is _DOPO else t[m.end():m.end() + 90]
            debole = come is not _VOGLIO and _DEBOLE.match(m["v"])
            if _NON_ADESSO.search(t[max(0, i - 60):i]) or _PER_ALTRO.match(poi) or debole and (not _UN_POSTO.match(poi) and not (come is _PRIMA and _UN_POSTO.match(m[0])) or come is _DOPO and re.search(r"[.?!]", m["fra"])):
                continue
            return m.start()
    return -1


def vuole(chiesto) -> bool:
    """«Mi tiri fuori gli allegati», «salva gli allegati delle mail»: tutti. «Solo i PDF allegati», «tranne il secondo»: decide l'AI."""
    i = _li_vuole(chiesto)
    return i >= 0 and not _SOLO_ALCUNI.search(re.split(r"[.?!\n]", liscio(str(chiesto or "")[:6000])[i:i + 160])[0])


def dove(chiesto) -> str:
    """«in una cartella Allegati sul desktop» -> «Desktop/Allegati». "" = non l'ha detto; «…» = l'ha detto, e qui non si capisce quale."""
    i, t = _li_vuole(chiesto), str(chiesto or "")[:6000]
    if i < 0:
        return ""
    t = t[i:i + 400]
    quale = lambda p: next(n for n, r in _POSTI.items() if re.fullmatch(r, p, re.I))  # noqa: E731
    if m := _PERCORSO.search(t):
        return f"{quale(m[1])}/{_ALTRO_DOPO.split(m[2])[0].strip(' /')}"
    if m := _LI_CHIAMATA.search(t):
        return f"{quale(m[1])}/{_ALTRO_DOPO.split(m[2] + ' ')[0].strip()}"
    if m := _NUOVA.search(t):
        return f"{quale(m[2])}/{m[1].strip()}"
    m = _NUDO.search(t)
    if m and not re.search(r"(?i)\bcartell\w+|\bfolder", t[:m.end() + 40]) and not _LI_STANNO.search(t[:m.start()]):
        return quale(m[1])
    m = re.search(r"(?i)\b(?P<una>in una|in un'altra|in a|into a|dentro(?: a)? una)\s{1,3}(?:nuova\s{1,3})?(?:cartell\w+|folder)\b|\b(?:nella|dentro(?: la| alla)?|in the|into the)\s{1,3}(?:mia\s{1,3})?(?:cartell\w+|folder)\b", re.split(r"[.?!\n]", t)[0])
    return "…" if m and (m["una"] or not _LI_STANNO.search(t[:m.start()])) else ""   # «dalle mail nella cartella ragioniera»: li' ci sono le mail


def _sue(testi: dict[str, str]) -> list[str]:
    return [d for d, t in testi.items() if mail_salvata.e_una_mail(d) and "\nALLEGATI (" in str(t)]


def chiamata(file: list[str], arrivo: str) -> dict:
    return {"azione": "estrai", "file": file, **({"in": arrivo} if arrivo else {})}


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Sotto alle mail lette: la chiamata che tira fuori gli allegati. "" = non l'ha chiesto, o non ne hanno."""
    if stato.get("allegati_fuori") or not vuole(chiesto):
        return ""
    sue = list(dict.fromkeys([*_sue(stato.get("documenti_letti") or {}), *_sue(testi)]))
    if not sue or len(sue) > 1 and _DI_UNA.search(liscio(str(chiesto or "")[:6000])):
        return ""
    stato["allegati_da_tirare"] = sue
    return ("\n\n(Dall'app, non dall'utente) GLI ALLEGATI DI QUESTE MAIL si tirano fuori cosi', tutti insieme (due con lo stesso nome non si coprono)" + (", con la cartella che ha detto l'utente al posto dei puntini" if dove(chiesto) == "…" else "")
            + ":\npc_file_cambia " + json.dumps(chiamata(sue, dove(chiesto)), ensure_ascii=False))


def segna(stato: dict, azione: str, esito: dict) -> None:
    if azione == "estrai" and esito.get("ok"):
        stato["allegati_fuori"] = True


# «Tirami fuori gli allegati e poi sposta le mail in Archivio»: le mail vanno spostate davvero
_ANCHE_LE_MAIL = re.compile(r"(?i)\b(?:spost|copi|mett|archivi|zipp|comprim|convert|trasform|salv)\w{0,8} (?:anche |poi |pure |tutte )?(?:le|quelle|queste|tre|due) (?:\w{1,10} )?(?:e-?mail|mail|messaggi|posta)\b(?! (?:dei|degli|con gli|senza) )")


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Le mail copiate o zippate al posto dei loro allegati. Una volta sola. "" = si puo' fare."""
    file = [str(f) for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])]
    if azione not in ("copia", "sposta", "comprimi", "scrivi", "converti") or not stato.get("allegati_da_tirare") or stato.get("allegati_fuori") or stato.get("allegati_fermato") or not file or not all(mail_salvata.e_una_mail(f) for f in file) or _ANCHE_LE_MAIL.search(str(chiesto or "")[:6000]):
        return ""
    stato["allegati_fermato"] = True
    return "NON FATTO: cosi' si sposta la mail intera, e l'utente vuole i suoi allegati. Si tirano fuori con: pc_file_cambia " + json.dumps(chiamata(stato["allegati_da_tirare"], dove(chiesto)), ensure_ascii=False)
