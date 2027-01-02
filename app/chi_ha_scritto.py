"""Un testo fatto di messaggi: chi ha scritto cosa (2/1/2027).

«bea moro, 29 dicembre» con la minuscola non era riconosciuta, e il suo «ci ritiriamo» finiva in bocca ad Ada: dal torneo usciva la coppia sbagliata, e nessuno se ne accorgeva. Qui si riconoscono tutti i modi comuni:
- sopra il messaggio: «Ada Neri, 28 dicembre», «Ada Neri - 28/12/2026 - 18:40», «+39 333…, 29 dicembre», «Bea ❤️, ieri 18:40», «Da: Ada Neri» con la data e l'oggetto, «Il giorno … Ada Neri ha scritto:»;
- sotto, come una firma;
- le chat salvate da WhatsApp, anche coi numeri senza nome e coi nomi con le faccine.
Se una riga sembra il nome di qualcuno e non si capisce, il testo non e' «fatto di messaggi» (sono() dice di no): meglio leggerlo a mano che attaccare una frase a un altro. Solo regole. Sta sul server."""
from __future__ import annotations

import re

_MESI = r"(?:gen(?:naio)?|feb(?:braio)?|mar(?:zo)?|apr(?:ile)?|mag(?:gio)?|giu(?:gno)?|lug(?:lio)?|ago(?:sto)?|sett?(?:embre)?|ott(?:obre)?|nov(?:embre)?|dic(?:embre)?)\b\.?"   # «Maria» e «Giovanni» non sono marzo e giovedi'
_ORA = r"(?:(?:alle )?(?:ore )?|h ?)\d{1,2}[:.]\d\d(?:[:.]\d\d)?"
_G = r"(?:lun(?:ed[iì]'?)?|mar(?:ted[iì]'?)?|mer(?:coled[iì]'?)?|gio(?:ved[iì]'?)?|ven(?:erd[iì]'?)?|sab(?:ato)?|dom(?:enica)?)(?!\w)\.?"
_DATA = rf"(?:(?:{_G},? )?(?:il )?\d{{1,2}}°?(?:[/.-]\d{{1,2}}(?:[/.-]\d{{2,4}})?| {_MESI}(?: \d{{4}})?)|ieri(?: sera| mattina| pomeriggio)?|oggi|stamattina|stasera|{_G}(?: scorso| sera| mattina)?)"
_QUANDO = rf"{_DATA}(?:(?:,| -| –)? ?{_ORA})?|{_ORA}"
_NUMERO = r"\+?\d[\d ./-]{7,18}\d"
# «Ada Neri (squadra Briscola), 28 dicembre:», col nome e la data gia' ripuliti dalle faccine
_SOPRA = re.compile(rf"(?:da: ?|from: ?|messaggio di |mail di )?\*{{0,2}}(?P<chi>{_NUMERO}|[^\W\d_](?:[^\W\d]|['’.&]){{0,24}}(?: (?:[^\W\d]|['’.&]){{1,24}}){{0,6}})\*{{0,2}}(?: ?\((?P<fra>[^()\n]{{1,40}})\))?(?P<sep>,| ?[-–:]| ?\(| ha scritto|)\s?(?<!\w)(?P<quando>{_QUANDO})\)?\*{{0,2}}(?: ?: ?(?P<testo>\S.*)?)?", re.I)
_MAIL = re.compile(r"(?:da|from|mittente): ?(?P<chi>[^<\n\[(]{1,60}?)\s*(?:[<\[(][^>\n]{0,80}[>\])])?", re.I)
_TESTA_MAIL = re.compile(r"(?:inviato|data|date|sent|a|to|cc|ccn|oggetto|subject)(?: il)?: ?(?P<v>.{0,200})", re.I)
_HA_SCRITTO = re.compile(r"(?:il giorno |il |on )?(?P<quando>.{4,50}?),? (?P<chi>[^\W\d_][\w'’. -]{1,50}?)\s*(?:<[^>\n]{0,80}>)? (?:ha scritto|wrote) ?:", re.I)
_WHATSAPP = re.compile(r"\[?(?P<quando>\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4},? {1,2}\d{1,2}[:.]\d\d(?:[:.]\d\d)?(?: ?[ap]m)?)\]?\s?[-–]?\s?(?P<resto>.*)", re.I | re.S)
_NON_NOMI = re.compile(rf"(?:{_G}|{_MESI}|ore|dal|dalle|dall'|il|la|le|lo|i|gli|un|una|per|alle|entro|prima|dopo|da|fino|scadenza|totale|data|ritrovo|appuntamento|partenza|arrivo|nato|nata|inizio|fine|aggiornato|ultimo|ultima|oggetto|verbale|riunione|turno|seconda|prossim[oa]|ciao|grazie)\b", re.I)
_PARTICELLE = frozenset("di de del della dello da la e dal dalla degli dei lo van von".split())
_PAROLE_DI_FRASE = frozenset("il lo la i gli le un una ci non noi io per alle alla al che si è e' sono siamo in con ma se anche tutti fino entro dal dalle ti mi vi ho hai ha abbiamo contro dopo solo sempre fatto fatta gioco giochiamo vengo veniamo torno torniamo parto partiamo confermo confermiamo".split())
_NOTA = re.compile(r"(?:note?|appunti|promemoria|n\.? ?b\.?|riassunto|riepilogo|in sintesi|regole)(?: [\w']{1,12}){0,3} ?:?", re.I)
_FACCINE = re.compile(r"[\u200b-\u200f\u202a-\u202f\u2060-\u2069\ufe0f\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\U0001f000-\U0001faff\U000e0020-\U000e007f]")


def _pulita(r: str) -> str:
    return re.sub(r" ([,:)])", r"\1", " ".join(_FACCINE.sub(" ", r).split()))


def _nome_proprio(chi: str) -> bool:
    return bool(re.match(r"\+?\d", chi)) or all(p[0].isupper() or p.lower() in _PARTICELLE for p in chi.split())


def whatsapp(testo: str) -> list[dict]:
    """La chat salvata da WhatsApp: una riga con la data per ogni messaggio. [] = non lo e'."""
    righe, fuori = testo[:400_000].split("\n"), []
    if sum(bool(_WHATSAPP.match(_FACCINE.sub("", r[:60]).strip())) for r in righe[:4000]) < 2:
        return []
    for r in righe:
        r = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2069]", "", r).replace("\u202f", " ").strip()
        if m := _WHATSAPP.match(r[:20_000]):
            chi, due, detto = m["resto"].partition(":")
            if due and len(chi) <= 60:
                fuori.append({"chi": _pulita(chi).lstrip("~ ").strip() or chi.strip(), "quando": m["quando"], "testo": detto.strip()})
            else:   # «I messaggi sono crittografati…», «Ada ha aggiunto Bea»: non l'ha scritto nessuno
                fuori.append({"chi": "", "quando": m["quando"], "testo": m["resto"].strip()})
        elif r and fuori:
            fuori[-1]["testo"] = f"{fuori[-1]['testo']}\n{r}".strip()
    return fuori


def _letti(testo: str) -> tuple[list[dict], bool]:
    """(i messaggi, se c'e' un dubbio su chi ha scritto qualcosa)."""
    if chat := whatsapp(testo):
        return [m for m in chat if m["chi"]], False
    righe = [_pulita(r[:2000]) for r in testo[:400_000].split("\n")]
    vere = [i for i, r in enumerate(righe) if r]
    if not vere:
        return [], False
    teste: dict[int, dict] = {}
    dubbio, i = False, 0
    while i < len(righe):   # le mail copiate, con «Da:», «Inviato:», «Oggetto:»
        r, prima = righe[i], i == 0 or not righe[i - 1] or i - 1 in teste
        if (m := _MAIL.fullmatch(r[:200])) and i + 1 < len(righe) and _TESTA_MAIL.fullmatch(righe[i + 1]):
            j, quando = i + 1, ""
            while j < len(righe) and (t := _TESTA_MAIL.fullmatch(righe[j])):
                quando = quando or (t["v"] if re.match(r"(?:inviato|data|date|sent)", righe[j], re.I) else "")
                righe[j] = ""
                j += 1
            teste[i] = {"chi": m["chi"].strip(" \"'"), "quando": quando, "testo": "", "forte": True, "stacco": True}
            i = j
            continue
        if len(r) <= 160 and (m := _HA_SCRITTO.fullmatch(r)) and re.search(r"\d", m["quando"]):
            teste[i] = {"chi": m["chi"].strip(), "quando": m["quando"], "testo": "", "forte": True, "stacco": True}
        elif r and (m := _SOPRA.fullmatch(r)) and not _NON_NOMI.match(m["chi"]) and not re.search(r"\d", "" if re.match(r"\+?\d", m["chi"]) else m["chi"]):
            dopo = next((x for x in righe[i + 1:i + 2]), "")
            data_intera = bool(re.search(r"\d", m["quando"])) and not re.fullmatch(_ORA, m["quando"], re.I)
            frase = _PAROLE_DI_FRASE & {p.lower() for p in m["chi"].split()} - _PARTICELLE
            proprio, parole, ha_cifre = _nome_proprio(m["chi"]), m["chi"].split(), bool(re.search(r"\d", m["quando"]))
            senza = not m["sep"]   # «Ho pagato ieri», «Libera martedì», «Confermo 15 gennaio»: e' quello che ha scritto, non chi (un revisore, 2/1/2027)
            if frase and (senza or not proprio) or senza and not (proprio and ha_cifre and len(parole) > 1) or i - 1 in teste and not (m["sep"].strip() and data_intera and proprio) or not proprio and parole[0][0].isupper() and len(parole) >= 3:
                dubbio = dubbio or bool(i and not righe[i - 1] and dopo and ha_cifre and proprio and not frase)   # «Ivo 30 dicembre»: puo' essere il nome, o un «Confermo»
                i += 1
                continue
            teste[i] = {"chi": " ".join(m["chi"].split()), "quando": m["quando"], "testo": m["testo"] or "", "stacco": prima, "dopo": bool(dopo or m["testo"]), "corta": len(m["chi"].split()) == 1, "anno": bool(re.search(r"\d{4}|/\d\d\b.*/|[/.-]\d\d?[/.-]\d\d", m["quando"])),
                        "forte": bool(m["sep"].strip()) and data_intera and _nome_proprio(m["chi"])}
        elif r and prima and i + 1 < len(righe) and righe[i + 1] and len(r) <= 70 and (r[0].isupper() or r[0] in "+0123456789") and re.search(rf"(?:{_QUANDO}|{_NUMERO})\)?:?\Z", r, re.I) and len(r.split()) <= 8 and not _PAROLE_DI_FRASE & set(r.lower().split()) and not _NON_NOMI.match(r):
            dubbio = True   # sembra proprio il nome di chi scrive, e non si capisce
        i += 1
    forti = [t for t in teste.values() if t["forte"]]
    if not forti:
        return [], dubbio
    if sum(t["stacco"] for t in list(teste.values())[1:]) * 2 >= max(1, len(teste) - 1):   # fra un messaggio e l'altro c'e' una riga vuota: «Latina, 15 dicembre 2026» in mezzo a un messaggio e' la lettera che ha incollato
        teste = {i: t for i, t in teste.items() if t["stacco"] or i == vere[0]}
    else:
        teste = {i: t for i, t in teste.items() if t["forte"]}
    strane = [t for t in teste.values() if t.get("corta") and "anno" in t and t["anno"] and sum(x.get("anno", t["anno"]) != t["anno"] for x in teste.values()) * 2 > len(teste)]
    dubbio = dubbio or bool(strane)   # «Latina, 15 dicembre 2026», e gli altri sono tutti senza l'anno
    sotto = vere[0] not in teste and all(i + 1 >= len(righe) or not righe[i + 1] for i in teste) and not any(t["testo"] for t in teste.values())
    fuori, adesso, vuota = [], None, True
    if sotto:   # «Noi ci ritiriamo.» e sotto «Bea Moro, 29 dicembre»: una firma
        pezzi: list[str] = []
        for i, r in enumerate(righe):
            if i in teste:
                fuori.append({"chi": teste[i]["chi"], "quando": teste[i]["quando"], "testo": "\n".join(pezzi)})
                pezzi = []
            elif r:
                pezzi.append(r)
        return fuori + ([{"chi": "", "quando": "", "testo": "\n".join(pezzi)}] if pezzi else []), dubbio
    for i, r in enumerate(righe):
        if i in teste:
            adesso = {"chi": teste[i]["chi"], "quando": teste[i]["quando"], "testo": teste[i]["testo"]}
            fuori.append(adesso)
        elif r:
            if adesso is None or vuota and len(r) <= 60 and (_NOTA.fullmatch(r) or r.isupper() and len(r) >= 4 and len(r.split()) <= 5 and r[-1] not in "!?."):   # «NOTE MIE»: non l'ha scritto chi sta sopra
                adesso = {"chi": "", "quando": "", "testo": ""}
                fuori.append(adesso)
            adesso["testo"] = f"{adesso['testo']}\n{r}".strip()
        vuota = not r
    if len(fuori) > 1 and not fuori[0]["chi"] and len(fuori[0]["testo"]) <= 60 and "\n" not in fuori[0]["testo"] and fuori[0]["testo"][-1:] not in tuple("!?.;,"):   # «Messaggi per il torneo»: il titolo del file
        fuori = fuori[1:]
    return fuori, dubbio


def messaggi(testo) -> list[dict]:
    """[{"chi", "quando", "testo"}]: ogni messaggio intero, con chi l'ha scritto. Chi = "": non si sa (una nota in fondo al file)."""
    return _letti(testo)[0] if isinstance(testo, str) else []


def sono(testo) -> bool:
    """Almeno due, scritti da qualcuno, e nessun dubbio su chi."""
    if not isinstance(testo, str):
        return False
    mm, dubbio = _letti(testo)
    mm = [m for m in mm if m["chi"]]
    return not dubbio and len(mm) >= 2 and sum(bool(m["testo"]) for m in mm) >= len(mm) * .6 and sum(len(m["testo"]) for m in mm) >= 16
