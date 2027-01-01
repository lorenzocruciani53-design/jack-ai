"""«Che cosa c'e' nella chiavetta che nella cartella Lavoro non ho? Copiamelo al suo posto, nella stessa sottocartella» (1/1/2027). Le due cartelle le guarda il PC (due_cartelle.py); qui, sul server:
- pronta(): la richiesta confronta due cartelle, e il primo passo e' gia' scritto;
- aggiungi(): l'utente ha detto «al suo posto» e l'AI manda file di sottocartelle diverse in una cartella sola: «stesse_cartelle» lo aggiunge l'app;
- divise(): il Jack di quel PC e' di prima, e non lo sa fare: una chiamata per sottocartella, senza toccare quello che c'e' gia';
- segna() e manca(): che cosa si e' visto davvero, e la risposta che dice «non ci sono file diversi» quando ce ne sono, o «nelle stesse sottocartelle» quando sono tutti insieme.
Solo regole, niente rete."""
from __future__ import annotations

import json
import re

from . import lavoro_pc

DA_VERSIONE = 28   # pc_strumenti.VERSIONE
_I = re.IGNORECASE
_SI = ("true", "si", "sì", "1", "yes")

# «Nella stessa cartella» no: vuol dire tutti insieme.
_LE_STESSE = re.compile(
    r"\b(?:stess[ae]|rispettiv[ae]|su[ae]|sue|loro|propri[ae]|giust[ae]|corrispondent[ei])\s{1,3}sotto\s?cartell[ae]\b|\bsotto\s?cartell[ae]\s{1,3}(?:giust[ae]|corrispondent[ei]|rispettiv[ae]|ugual[ei])\b"
    r"|\b(?:stesse|medesime)\s{1,3}cartelle\b"
    r"|\b(?:come|cos[iì] come)\s{1,3}(?:sono|erano|stanno)\s{1,3}(?:mess[ie]|divis[ie]|organizzat[ie]|sistemat[ie]|adesso|ora)\b|\bstess[ao]\s{1,3}(?:struttura|ordine delle cartelle|divisione|posizione)\b"
    r"|\b(?:mantien\w{0,4}|mantenendo|conserv\w{1,6}|rispett(?:a|ando|are))\s{1,3}(?:la struttura|le (?:sotto)?cartelle|le stesse|la divisione)\b"
    r"|\b(?:same|respective|matching|corresponding|own)\s{1,3}sub-?\s?folders?\b|\bsame\s{1,3}(?:folder structure|structure|folders)\b|\bkeep\w{0,3} the (?:same )?(?:folder )?structure\b"
    r"|\b(?:mism[ao]s?|respectivas?)\s{1,3}(?:subcarpetas?|carpetas|estructura)\b|\bm[êe]mes?\s{1,3}(?:sous-dossiers?|dossiers|structure)\b|\b(?:gleichen|selben|jeweiligen)\s{1,3}unterordner\w?\b|\bmesmas?\s{1,3}(?:subpastas?|pastas|estrutura)\b", _I)
# Queste da sole possono voler dire altro: «copia al suo posto quello nuovo», «i contratti di Rossi e Verdi nelle rispettive cartelle».
_AL_POSTO = re.compile(
    r"\b(?:al|ai|nel|nei)\s{1,3}(?:suo|loro|propri[oa]?|rispettiv[oi]|su[oi]i?|stess[oi])\s{1,3}post[oi]\b(?!\s{1,3}(?:mett\w*|scriv\w*|ci)\b)|\b(?:rispettive|loro|proprie)\s{1,3}cartelle\b"
    r"|\b(?:ognun|ciascun)[oa]\s{1,3}(?:nella|al)\s{1,3}(?:sua|suo)\b|\bsame\s{1,3}place\b|\bin (?:its|their) (?:right |proper |own )?place\b|\bmismos?\s{1,3}sitio\b", _I)
_SOTTO = re.compile(r"\b(?:sotto\s?cartell[ae]|sub-?\s?folders?|subcarpetas?|sous-dossiers?|unterordner\w?|subpastas?)\b", _I)
# «Le foto che stanno nelle sottocartelle dei Download»: da dove vengono, non dove vanno.
_DA_LI_VENGONO = re.compile(r"(?:\b(?:sta|stanno|sono|[eè]['’]?|erano|stavano|ho|trov\w{1,5}|c['’]\s?[eè]['’]?)\s{1,3}(?:(?:dentro|spars[eio]|divis[eio]|tutt[eio]|anche)\s{1,3}){0,2}(?:nell[ae]|in|fra|tra)\s{1,3}(?:[^\W\d_]{1,12}\s{1,3}){0,2}|\bd[ae]ll[ae]\s{1,3}(?:[^\W\d_]{1,12}\s{1,3}){0,2})\Z", _I)
_LI_CI_SONO = re.compile(r"\A[^.,;:!?\n]{0,40}\b(?:c['’]\s?[eè]|ci\s{1,3}(?:sono|stanno)|ho|there\s{1,3}(?:is|are))(?!\w)", _I)
_INSIEME = re.compile(r"\b(?:tutt[eoi]|mess[ei])\s{1,3}(?:quant[ei]\s{1,3})?(?:insieme|assieme|mescolat[ei]|mischiat[ei])\b|\b(?:in|dentro)\s{1,3}(?:(?:a\s{1,3})?un['’]?(?:a\s{1,3}|\s{0,2})(?:unica|sola)\s{1,3}cartella|una\s{1,3}cartella\s{1,3}(?:sola|unica))\b"
                      r"|\btutt[eoi]\s{1,3}(?:[^\W\d_]{1,12}\s{1,3}){0,2}nella\s{1,3}stessa\s{1,3}cartella\b|\ball\s{1,3}together\b|\b(?:in|into)\s{1,3}(?:one|a\s{1,3}single)\s{1,3}folder\b|\btod[ao]s\s{1,3}junt[ao]s\b|\btou(?:te)?s\s{1,3}ensemble\b|\balle\s{1,3}zusammen\b", _I)
# «Sul desktop sono tutte insieme», «la gita che abbiamo fatto tutti insieme»: e' un racconto, non una richiesta.
_RACCONTA = re.compile(r"\b(?:ho|ha|abbiamo|hanno|siamo|eravamo|sono|erano|stanno|stavano|sta|[eè]['’]?|era|c['’]\s?[eè]['’]?|are|were)\s{1,3}(?:(?!(?:in|ne|de|da|su|a)(?:l|i|ll[ae])?\b)[^\W\d_]{1,14}\s{1,3}){0,2}\Z", _I)
# Quello che puo' stare fra il «non» e la cosa: «non voglio che le metti nelle…». In «non sovrascriverli e mettili nelle…» il «non» e' di un altro verbo.
_FRA = (r"(?:li|le|lo|la|me|mi|ce|ci|gli|il|i|per|forza|pi[uù]|necessariamente|servono?|voglio|vorrei|importa|interessa|dev[eio]|devono|occorre|bisogna|c['’]\s?[eè]['’]?\s{1,3}bisogno|di|che|a|ad|con|in|ne[il]|nell[ae]|a[il]|all[ae]|dentro|conto|dell[ae]|sian?o?|stiano|vadano|vanno|"
        r"finiscano|restino|tutt[eio]|ognun[oa]|ciascun[oa]|files?|foto|video|documenti|cose|mett[aio]|copi|spost[ai]|tien[ei]|the|their|its|into|to|keep\w{0,3}|put(?:ting)?|want|them|it|all|en|sus|dans|(?!sovrascr|tocc|cancell|cambi|modific|elimin|perd)[^\W\d_]{2,12}r(?:e|(?:mel|cel|l|m|c|t)[oiae]))")
_NO_PRIMA = re.compile(rf"(?:\b(?:non|senza|né|nè|ne['’]|mica|anzich[eé]['’]?|(?:invece|al\s{{1,3}}posto)\s{{1,3}}(?:di|che)|piuttosto\s{{1,3}}che|not|don['’]?t|without|instead\s{{1,3}}of|rather\s{{1,3}}than|sin|pas|sans|nicht|ohne)|\bno\s{{1,3}}en)\s{{1,3}}(?:{_FRA}\s{{1,3}}){{0,7}}\Z", _I)
_NO_DOPO = re.compile(r"\A(?:\s{0,3},?\s{0,3}no\b(?!\s{0,2}\?)|\s{1,3}non\s{1,3}(?:(?:mi|ci|le|li|lo|la)\s{1,3}){0,2}(?:serv|import|interess|vogli)\w{0,5}\b(?!\s{1,3}(?:che|altro|[^\W\d_]{2,12}re)\b))", _I)

_CART = r"(?:cartell[ae]|sottocartell[ae]|chiavett\w|backup|copia di sicurezza|folders?|usb|carpetas?|ordner|dossiers?|pastas?)"
# «Confronta il preventivo della cartella Uno con quello della cartella Due»: sono due file, non due cartelle. Fra il verbo e «cartella» ci stanno solo queste.
_IN_MEZZO = (r"(?:(?:che|c['’]\s?[eè]['’]?|ci sono|i|gli|le|la|il|lo|l['’]|tutt[eoi]|file|foto|documenti|contenut[oi]|quell[oie]|questa|nella|nelle|della|delle|dalla|due|queste|quelle|mi[ae]|tra|fra|di|un po['’]?|loro|"
             r"the|files?|photos|in|of|my|two|these|contents?|between|everything|los|las|dos|die|der|beiden|zwei|les|deux|entre|zwischen|den)[\s,]{1,3}){0,8}")
_NON_HA = (r"(?:non\s{1,3}(?:ce\s{1,3}l['’]?\s?)?(?:ho|ha|abbiamo|c['’]\s?[eè]['’]?|ci\s{1,3}(?:sono|sta|stanno)|esist\w{1,4}|present[ei])(?!\w)|manc(?:a|ano|he\w{0,5})\b|mi\s{1,3}manc\w{1,3}|(?:is|are)(?:n['’]?t| not)\b|(?:don['’]?t|do not)\s{1,3}have|missing|"
           r"falt\w{1,2}\b|no\s{1,3}(?:tengo|est[áa]n?)\b|fehl(?:t|en)\b|manque\w{0,2}\b)")
_CONFRONTA = re.compile(rf"\b(?:confront\w{{1,6}}|paragon\w{{1,6}}|compar\w{{1,7}}|differenz\w|differences?|vergleich\w{{0,3}}|unterschied\w{{0,2}}|diferenci\w{{1,2}})\s{{1,3}}{_IN_MEZZO}{_CART}\b"
                        rf"|\b{_CART}\b[^.;!?\n]{{0,160}}\b(?:ugual[ei]|identic\w{{1,2}}|divers[ei]|differi\w{{1,5}}|identical|the same|different|iguales|gleich|identiques)\b"
                        rf"|\b(?:ugual[ei]|identic\w{{1,2}}|divers[ei])\s{{1,3}}(?:fra loro\s{{1,3}}|tra loro\s{{1,3}})?(?:la|le|queste|quelle|the)\s{{1,3}}(?:due\s{{1,3}}|two\s{{1,3}})?{_CART}\b", _I)
_TANTI = re.compile(r"\b(?:che cosa|cosa|quali|quell[oie]|quanti|tutt[oie]|(?:i|dei|altri) file|le foto|roba|what|which|files|whatever|everything|ones|qu[ée]|was|welche|quoi|quels)\b", _I)
_MANCA = re.compile(rf"\b{_NON_HA}", _I)
# «Che non ho ancora mandato», «che mancano da firmare»: il file c'e', e' il lavoro che non e' fatto. «Che non ho ancora copiato» invece vuol dire proprio che di la' manca.
_COPIATO = r"(?:ri)?(?:copiat|aggiunt|mess|portat|salvat|trasferit|spostat|trovat|avut)[oaie]\b"
_NON_E_FATTO = re.compile(   # «non ho» e «non c'e'»; dopo «mancano» e «non ci sono» vengono dei nomi («mancano certificati»)
    rf"\A\s{{1,3}}(?:(?:ancora|mai|pi[uù]|gi[aà]|proprio|yet|ever|been|todav[ií]a|a[uú]n)\s{{1,3}}){{0,3}}(?!{_COPIATO}|(?:copied|added|moved|saved)\b)"
    r"(?:[^\W\d_]{2,}(?:at|it|ut)[oaie]|(?:fatt|dett|lett|scritt|corrett|vist|rivist|apert|chius|pres|res|spes|decis|divis|stes|discuss|conclus|risolt|svolt|tradott|prodott|mess|sottoscritt|rispost|tolt|raccolt|scelt|stat)[oaie]|[^\W\d_]{2,}ed|sent|paid|done|read|written|[^\W\d_]{2,}[ai]d[oa]s?)\b", _I)
_ANCORA_DA_FARE = re.compile(r"\A\s{1,3}(?:(?:ancora|solo)\s{1,3}){0,2}(?:da|di|to\s{1,3}be)\s{1,3}(?!(?:ri)?(?:copi|aggiung|mett|port|salv|trasfer|spost))[^\W\d_]{2,}(?:[aei]re|[aei]r(?:mi|ci|l[oiae])|ed)\b", _I)
_SONO_NOMI = re.compile(r"(?:mi\s{1,3})?manc|missing|falt|fehl|non\s{1,3}(?:ci\s|esist|present)", _I)
_DI_LORO = re.compile(r"\b(?:cui|(?:a[il]|alle|de[il]|delle|ne[il]|nelle|per\s{1,3}(?:i|le))\s{1,3}quali)\s{1,3}(?:(?:ancora|mi)\s{1,3}){0,2}\Z", _I)   # «i contratti a cui manca la firma»
_CHE = re.compile(r"\b(?:che|cui|quali|dove|that|which|que|qui|die)\s{1,3}(?:(?:io|noi|ancora|mi|ci)\s{1,3}){0,2}\Z", _I)
_UNA_CARTELLA = re.compile(rf"\b{_CART}\b", _I)
_COPIARE = re.compile(r"\b(?:copi[aeo]\w{0,8}|aggiung\w{1,7}|mett\w{1,8}|port(?:a|ami|ameli|ali)\b|copy|add|put|kopier\w{0,2}|cop[ií]a\w{0,5}|rajoute\w{0,3})\b", _I)
_COME_FANNO = re.compile(r"\b(?:come\s{1,3}(?:si\s{1,3}fa|faccio|posso)|how\s{1,3}(?:do|can)\s{1,3}i)\b", _I)

_VIRG = "«\"“'‘"
_CHIUSE = "»\"”'’"
_NOTA = "|".join(f"(?P<{n.lower()}>{come})" for n, come in lavoro_pc._CARTELLE)
_LI = re.compile(rf"\b(?:{_NOTA})\b", _I)
_NOTE = "|".join(come for _n, come in lavoro_pc._CARTELLE)
_CHIAMA = r"(?:che\s{1,3}(?:si chiama|ho chiamato|abbiamo chiamato)|(?:la cartella\s{1,3})?si chiama|chiamat[ae]|di nome|called|named)"
_NOMINATA = re.compile(
    rf"(?i:\b(?:sotto)?cartell[ae]|\bfolders?|\bcarpetas?|\bordner|\bdossiers?|\bpastas?)\s{{1,3}}(?i:(?:{_CHIAMA}|nuova|vecchia|mia|che uso)\s{{1,3}}){{0,2}}"
    rf"(?:[{_VIRG}](?P<fra>[^{_CHIUSE}\n]{{1,60}})[{_CHIUSE}]|(?P<nome>[A-ZÀ-Ý0-9][\w&'’-]{{0,30}}(?:\s(?:[A-ZÀ-Ý0-9][\w&'’-]{{0,30}}|(?:e|di|del|da|dei|the|of|and)\s(?!(?i:{_NOTE})\b)[A-ZÀ-Ý0-9][\w&'’-]{{0,30}})){{0,4}}))")
_E_L_ALTRA = re.compile(rf"\A\s{{0,3}}(?:,\s{{0,3}}|e\s{{1,3}}|ed\s{{1,3}}|con\s{{1,3}}|and\s{{1,3}}|with\s{{1,3}}){{1,2}}(?:(?:la|quella|the)\s{{1,3}})?(?:[{_VIRG}](?P<fra>[^{_CHIUSE}\n]{{1,60}})[{_CHIUSE}]|(?P<nome>[A-ZÀ-Ý][\w&'’-]{{0,30}}(?:\s[A-ZÀ-Ý0-9][\w&'’-]{{0,30}}){{0,4}}))")
_DI_CHI = re.compile(rf"\A\s{{0,2}}[{_CHIUSE}]?\s{{0,2}},?\s{{0,2}}(?:(?:che\s{{1,3}}(?:sta|ho|[eè]['’]?|si trova)|sta|in|on|inside|from)\s{{1,3}})?(?:(?:de[il]|dell[aeo']|ne[il]|nell[aeo']|sul|sulla|su|of|the|my|mie[ie]?)\s{{0,3}}){{0,3}}(?:cartella\s{{1,3}})?(?:{_NOTA})\b", _I)


# «Foto vecchie dei Documenti»: la parola minuscola fa parte del nome, se subito dopo si dice dove sta.
_ANCORA_NOME = re.compile(rf"\A\s(?!(?:che|sono|sta|con|per|dei|del|dell[ae]|nei|nel|nell[ae]|sul|and|from|inside|the|qui|adesso)\b)[a-zà-ÿ]{{3,15}}(?=\s(?:de[il]|dell[ae]|ne[il]|nell[ae]|sul|su|in|on|of)\s(?:(?:the|my|miei|mio)\s)?(?i:{_NOTE})\b)")


def _vero_nome(m: re.Match) -> str:
    return next((n for n, _c in lavoro_pc._CARTELLE if m.groupdict().get(n.lower())), "")


def _dette(testo: str) -> list[tuple[int, int, str]]:
    """Le cartelle nominate: (da, a, percorso). «la cartella Lavoro dei Documenti» → «Documenti/Lavoro»; «ho copiato sul desktop la chiavetta…, la cartella si chiama Chiavetta» → «Desktop/Chiavetta»."""
    trovate, prese = [], []

    def segna(da: int, a: int, nome: str) -> int:
        nome = re.sub(r"(?:\s(?:e|di|del|da|dei|the|of|and))+\Z", "", nome.strip(" .,;:"))
        dopo = _DI_CHI.match(testo[a:a + 80])
        if li := dopo and _vero_nome(dopo):
            a += dopo.end()
            return _metti(da, a, f"{li}/{nome}")
        frase = max(testo.rfind(c, 0, da) for c in ".!?\n") + 1
        prima = list(_LI.finditer(testo, max(frase, da - 160), da))
        libere = [m for m in prima if not any(x <= m.start() < y for x, y in prese) and re.search(r"\b(?:sul|nel|nei|in|on|su|ai?|dai|dal)\s{1,3}(?:(?:the|my|miei|mio)\s{1,3})?\Z", testo[max(0, m.start() - 16):m.start()], _I)]
        # «si chiama Chiavetta», o «ho copiato sul desktop la cartella Pennetta», tutto attaccato
        attaccata = libere and re.fullmatch(r"\s{1,3}(?:(?:la|una|the|my|mia)\s{1,3}){0,2}", testo[libere[-1].end():da], _I) and re.search(r"\b(?:ho|abbiamo|avevo|c['’]\s?[eè]|sta|i have|i've)\b", testo[frase:libere[-1].start()], _I)
        if libere and (attaccata or re.search(rf"{_CHIAMA}\s{{1,3}}[{_VIRG}]?\Z", testo[:testo.find(nome, da)][-40:], _I)):
            prese.append(libere[-1].span())
            return _metti(da, a, f"{_vero_nome(libere[-1])}/{nome}")
        return _metti(da, a, nome)

    def _metti(da: int, a: int, percorso: str) -> int:
        trovate.append((da, a, percorso))
        prese.append((da, a))
        return a
    for m in _NOMINATA.finditer(testo):
        if any(x <= m.start() < y for x, y in prese):
            continue
        nome, finisce = m["fra"] or m["nome"], m.end()
        if m["nome"] and " e " in nome and re.match(r"(?i)(?:sotto)?cartelle\b", m[0]):   # «le cartelle Foto e Foto vecchie»: sono due
            nome = nome.split(" e ")[0]
            finisce = m.start("nome") + len(nome)
        if m["nome"] and (ancora := _ANCORA_NOME.match(testo[finisce:finisce + 60])):
            nome, finisce = nome + ancora[0], finisce + ancora.end()
        conosciuta = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, nome.strip(), _I)), "")
        fine = _metti(m.start(), finisce, conosciuta) if conosciuta else segna(m.start(), finisce, nome)
        if altra := _E_L_ALTRA.match(testo[fine:fine + 160]):   # «le cartelle Foto e Foto vecchie»
            chi, fin = (altra["fra"] or altra["nome"]).strip(), fine + altra.end()
            if altra["nome"] and (ancora := _ANCORA_NOME.match(testo[fin:fin + 60])):
                chi, fin = chi + ancora[0], fin + ancora.end()
            nota = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, chi, _I)), "")
            _metti(fine, fin, nota) if nota else segna(fine, fin, chi)
            if re.match(r"(?i)(?:sotto)?cartelle\b|folders\b", m[0]) and len(trovate) > 1 and "/" not in trovate[-2][2] and "/" in trovate[-1][2]:   # stanno tutte e due li'
                da, a, prima = trovate[-2]
                trovate[-2] = (da, a, f"{trovate[-1][2].split('/')[0]}/{prima}")
    for m in _LI.finditer(testo):   # «i Documenti», da soli
        if not any(x <= m.start() < y for x, y in prese) and re.search(r"(?:\b(?:cartella|nei|nel|sul|dei|del|coi|i|ai|con|e|the|my|in|on)\s{1,3}|')(?:(?:miei|mio|mia|the|my)\s{1,3})?\Z", testo[max(0, m.start() - 24):m.start()], _I):
            _metti(m.start(), m.end(), _vero_nome(m))
    return sorted(trovate)


def _mancanze(t: str) -> tuple[list[re.Match], bool]:
    """(dove dice che certi file in un posto non ci sono, se ne vuole solo alcuni per un altro motivo: «che non ho ancora mandato»)."""
    vere, altro = [], False
    for m in _MANCA.finditer(t):
        dopo = t[m.end():m.end() + 60]
        if _ANCORA_DA_FARE.match(dopo) or not _SONO_NOMI.match(m[0]) and _NON_E_FATTO.match(dopo) or _DI_LORO.search(t[max(0, m.start() - 30):m.start()]):
            altro = altro or bool(_CHE.search(t[max(0, m.start() - 30):m.start()]))
        else:
            vere.append(m)
    return vere, altro


# La parolina davanti a una cartella: «nella», «alla» = dove vanno; «dalla», «della» = da dove vengono.
_PAROLINE = (r"(?:(?P<in>ne(?:l|i|gli|ll[ae'’])|a(?:l|i|gli|ll[ae'’])|dentro|verso|su(?:l|i|ll[ae])?|in|a|to|into|onto|inside|on|en|dans|para|nach|na)|(?P<da>da(?:l|i|gli|ll[ae'’])?|from|desde|aus|von|depuis)|(?P<di>de(?:l|i|gli|ll[ae'’])|di|of|de|du))")
_ARTICOLI = r"(?:la|il|le|i|mi[aeo]|miei|nostr[ao]|su[ao]|quell[ao]|quest[ao]|vecchi[ao]|nuov[ao]|altr[ao]|stess[ao]|the|my|other|el|los|las|mi|dem|den|der|die|das)"
_DAVANTI = re.compile(rf"(?<!\w){_PAROLINE}(?:\s{{1,3}}|(?<=['’]))(?:{_ARTICOLI}\s{{1,3}}){{0,3}}\Z", _I)
# «Mancano nella prima», «dalla prima alla seconda». «Nella prima pagina» no.
_LA_PRIMA = re.compile(r"(?<!\w)(?:ne|da|a|de)lla\s{1,3}(?P<una>prima|seconda)(?:\s{1,3}cartella)?(?=\s{0,3}(?:[.,;:!?)]|\Z|(?:e|ed|ma|poi|quell\w|che|tutt\w|i|le|gli|alla|dalla|nella|copi\w{0,8})\b))"
                       r"|\b(?:in|from|to|into|of)\s{1,3}the\s{1,3}(?P<one>first|second)(?:\s{1,3}(?:one|folder))?(?=\s{0,3}(?:[.,;:!?)]|\Z|(?:and|but|then|to|from|into|all|the|what)\b))", _I)
_PORTA = re.compile(r"\b(?:(?:ri)?copi(?:a(?:m[ie]|mel[oiae]|l[oiae]|ci|cel[oiae]|te|r(?:e|l[oiae]|mi|mel[oiae]|ci))?|)|(?:ri)?mett(?:i(?:m[ie]|mel[oiae]|l[oiae]|ci|cel[oiae])?|er(?:e|l[oiae]|mi|mel[oiae]|ci)|ete)|(?:ri)?(?:port|spost|pass|salv)(?:a(?:m[ie]|mel[oiae]|l[oiae]|ci|r(?:e|l[oiae]|mi|mel[oiae]))?)"
                    r"|(?:aggiung|trasferisc|inserisc)(?:i(?:m[ie]|mel[oiae]|l[oiae])?)|(?:aggiunger|trasferir|inserir)(?:e|l[oiae]|mi|mel[oiae])|copy|add|put|move|transfer|bring|copiar|pon|mete|a[ñn]ade|mueve|copie[rz]?|mets|ajoute\w?|rajoute\w?|d[ée]place\w?|kopier\w{0,2}|f[üu]ge|verschieb\w?|p[õo]e|adiciona|mova)\b", _I)
_NON_LI_PORTA = re.compile(r"\b(?:non|senza|not|without|don['’]?t)\s{1,3}(?:(?:me|mi|ce|li|le|lo|la)\s{1,3}){0,2}\Z", _I)
_UNA_COPIA = re.compile(r"\b(?:la|una|un|di|ogni|quella|questa|stessa|sua|mia|cartella|folder|the|a)\s{1,3}\Z", _I)   # «la copia di sicurezza»
_A_CONFRONTO = re.compile(r"\A[^.;!?\n]{0,80}?\b(?:a\s{1,3}(?:confronto|paragone|posto)|in\s{1,3}ordine|accanto|di\s{1,3}fianco)\b", _I)   # «metti la cartella Uno a confronto con la cartella Due»
_ALTROVE = re.compile(r"\b(?:in|su|dentro|into|to|on)\s{1,3}(?:a\s{1,3})?(?:un[oa]?|an?|another)\s{1,3}(?:(?!(?:in|ne|de|da|su|a)(?:l|i|ll[ae])?\b)[^\W\d_]{1,14}\s{1,3}){0,2}(?:(?:sotto\s?)?cartella|(?:sub-?)?folder|chiavetta|disco|zip|usb)\b", _I)
_FINE_FRASE = re.compile(r"[.!?;](?=\s|\Z)|\n")
_STA_LI = re.compile(r"\b(?:c['’]\s?[eè]['’]?|ci\s{1,3}(?:sono|sta|stanno)|sono|stanno|sta|ho|abbiamo|si\s{1,3}trov\w{1,3}|trov[oi]|is|are|have|hay|tengo|est[áa]n?)\s{1,3}(?:(?:solo|soltanto|only|dentro|tutto)\s{1,3})?\Z", _I)
_NON_E_UN_POSTO = re.compile(r"\b(?:che|cosa|dimmi|qual[ei]|se|guard\w*|ved\w*|controll\w*|cerc\w*|dove|that|which|what|where|tell|if|que|qui|die|tranne|eccetto|salvo|except|unless|come|like|non|not|senza|without|lasci\w*|tocc\w*|rispetto|than|confront\w*|compar\w*|gi[aà]|already|anche|dell['’]altr[ao])\b", _I)
_RELATIVO = re.compile(r"\b(?:che|quanto|that|which|what|whatever|everything|que|qui)\b", _I)
_SOLO_SE = re.compile(r"\b(?:dove|where|se|if|tranne|eccetto|salvo|except|unless|gi[aà]|already|anche|non|not|senza|without|come)\b", _I)
_LASCIALI = re.compile(r"\A\s{0,3},?\s{0,3}(?:lasci\w*|salta\w{0,3}|leave|skip|non\s{1,3}(?:(?:me|mi|li|le|lo|la)\s{1,3}){0,2}(?:tocc|sovrascriv|cambi|cancell|modific|copi|spost|copr|perd)\w*)\b", _I)   # «quelli che ci sono nella cartella Lavoro lasciali stare»
_DIVERSI_DA = re.compile(r"\b(?:mancant[ei]|missing|assent[ei]|divers[ie]|different|differ\w{0,6}|(?:da|di|a|rispetto\s{1,3}a|come|than|from|to)\s{1,3}quell[aieo])\s{1,3}(?:files?\s{1,3})?\Z", _I)   # «diversi da quelli della cartella Lavoro», «i file mancanti della…»
_SOTTO_DI = re.compile(r"(?<!\w)(?:ne[il]|nell[ae]|a[il]|all[ae]|in|into|to)\s{1,3}(?:(?:the|right|same|stess[aeo]|giust[aeo]|rispettiv[aei]|propri[aeo]|su[aeo]|loro)\s{1,3}){0,2}(?:sotto\s?cartell[ae]|cartelle|post[oi]|struttura|sub-?\s?folders?|place)\s{1,3}(?:(?:giust|stess|rispettiv)[aeoi]\s{1,3}|corrispondent[ei]\s{1,3})?\Z", _I)   # «nelle sottocartelle giuste della cartella Lavoro»
_DOPO_MANCA = re.compile(rf"\A\s{{1,3}}(?:(?:ancora|pi[uù]|proprio|gi[aà])\s{{1,3}})?(?:{_COPIATO}\s{{1,3}})?(?:(?:qualcosa|niente|nulla|qualche\s{{1,3}}[^\W\d_]{{2,14}}|(?:dei|delle|degli|i|le|gli|il|la|un|una|some|any|the)\s{{1,3}}[^\W\d_]{{2,14}})\s{{1,3}})?"
                         r"(?P<dove>nel|nell[ae'’]|nei|in|sul|sulla|from|en|dans|im|all[ae]|al|ai|(?P<boh>da|dal|dall[ae'’]))(?:\s{1,3}|(?<=['’]))[^.;:,!?\n]{0,20}\Z", _I)
_RISPETTO = re.compile(r"\A[^.;:!?\n]{0,80}?\b(?:rispetto\s{1,3}a(?:l|i|ll[ae])?|compared\s{1,3}(?:to|with))\s{1,3}(?:(?:miei|mia|mio|the|my)\s{1,3}){0,2}\Z", _I)
_POCHE = r"(?:(?:io|noi|ancora|l[iìà]|qui|qua|di\s{1,3}l[aà]|invece|mi|ci|I|we|is|are|still|here|there|todav[ií]a|encore|noch)\s{1,3}){0,3}"
_CHE_MANCANO = re.compile(rf"\A\s{{1,3}}(?:(?:e|ed|ma|and|but|y|et)\s{{1,3}})?(?:che|that|which|que|qui|die)\s{{1,3}}{_POCHE}\Z", _I)   # «i file della cartella Chiavetta che mancano», «quello che c'e' in Chiavetta e che li' non c'e'»: in Chiavetta ci sono
_E_MANCANO = re.compile(rf"\A\s{{1,3}}(?:e|ed|ma|and|but)\s{{1,3}}{_POCHE}\Z", _I)
_SUBITO = re.compile(rf"\A\s{{1,3}}{_POCHE}\Z", _I)
_COSA = re.compile(rf"\A\s{{1,3}}(?:(?:dimmi|vedi|guarda)\s{{1,3}})?(?:che\s{{1,3}}cosa|cosa|what|(?:quali|quant[ei]|che|which)(?:\s{{1,3}}(?!che\b)[^\W\d_]{{2,14}})?)\s{{1,3}}{_POCHE}\Z", _I)
_UN_RELATIVO = re.compile(rf"\b(?:che|that|which)\s{{1,3}}{_POCHE}\Z", _I)
_DEI_FILE = re.compile(r"\A\s{1,3}(?:(?:ancora|solo)\s{1,3})?(?:dei|delle|degli|i|le|gli|il|la|un|una|alcun[ei]|tant[ei]|divers[ei]|molt[ei]|qualche|qualcosa|some)\b", _I)   # «guarda nella cartella Lavoro che mancano dei file»: questo «che» non parla della cartella
_GUARDA = re.compile(r"\b(?:guard|ved|cerc|controll|verific|dimmi|trov|look|check|see)\w*\s{1,3}\Z", _I)
_CI_SONO = re.compile(r"\b(?:c['’]\s?[eè]|ci\s{1,3}(?:sono|stanno)|ho|there\s{1,3}(?:is|are))(?!\w)", _I)


def _davanti(t: str, da: int) -> tuple[str, int]:
    """("in" | "da" | "di" | "", dove comincia quella parolina)."""
    prima = max(0, da - 50)
    m = _DAVANTI.search(t[prima:da])
    return (next(k for k in ("in", "da", "di") if m[k]), prima + m.start()) if m else ("", da)


def _verso(testo: str) -> tuple[str, str, bool]:
    """(quella da guardare, l'altra: dove certe cose mancano, se e' sicuro). "" = non si capisce, o due pezzi della frase dicono il contrario: una copia al contrario porta fuori i file dell'utente (1/1/2027)."""
    dette = _dette(testo)
    uniche = list(dict.fromkeys(p for _a, _b, p in dette))
    larghe = [p for p in uniche if "/" not in p and any(q.startswith(p + "/") for q in uniche)]   # «sul desktop», e poi «Desktop/Chiavetta»
    uniche = [p for p in uniche if p not in larghe]
    if len(uniche) != 2:
        return (uniche[0], "", False) if len(uniche) == 1 else ("", "", False)
    altra = {uniche[0]: uniche[1], uniche[1]: uniche[0]}
    preso = lambda x: any(da <= x < a for da, a, _p in dette)  # noqa: E731
    verbi = [v for v in _PORTA.finditer(testo) if not preso(v.start()) and not _NON_LI_PORTA.search(testo[max(0, v.start() - 24):v.start()])
             and not (v[0].lower() in ("copia", "copie", "copy", "porta", "salva") and _UNA_COPIA.search(testo[max(0, v.start() - 12):v.start()])) and not ("mett" in v[0].lower() and _A_CONFRONTO.match(testo[v.end():v.end() + 90]))]
    for m in _LA_PRIMA.finditer(testo):
        dette.append((m.start("una") if m["una"] else m.start("one"), m.end(), uniche[0 if (m["una"] or m["one"]).lower() in ("prima", "first") else 1]))
    for p in uniche if len({x.rpartition("/")[2] for x in uniche}) == 2 else ():   # «copia in Lavoro», senza ridire «cartella»
        nome = p.rpartition("/")[2]
        dette += [(m.start(), m.end(), p) for m in re.finditer(rf"(?<!\w){re.escape(nome)}(?!\w)", testo) if nome[:1].isupper() and not preso(m.start()) and _davanti(testo, m.start())[0]]
    dette.sort()
    davanti = {da: _davanti(testo, da) for da, _a, _p in dette}
    nostre, mancano = [d for d in dette if d[2] in altra], _mancanze(testo)[0]
    certe, forse = set(), ""   # dove mancano, secondo ogni pezzo della frase

    for n in mancano:
        if r := next((p for da, _a, p in nostre if da > n.end() and _RISPETTO.match(testo[n.end():da])), ""):   # «che cosa manca rispetto ai Documenti»: manca nell'altra
            certe.add(altra[r])
            continue
        dopo = next(((m, p) for da, _a, p in nostre if 0 < da - n.end() <= 70 and (m := _DOPO_MANCA.match(testo[n.end():da]))), None)
        if dopo and not dopo[0]["boh"]:   # «mancano nella cartella Lavoro»
            certe.add(dopo[1])
            continue
        da, a, p = next((d for d in reversed(nostre) if d[1] <= n.start()), (0, -99, ""))
        fra = testo[a:n.start()] if p else ""
        if not p or len(fra) > 25 or re.search(r"[.;:,!?\n]", fra):
            continue
        come, inizio = davanti[da]
        prima, e_mio, manca_li = testo[max(0, inizio - 40):inizio], bool(re.match(r"non\s.{0,8}(?:ho|abbiamo)\Z|.*have\Z", n[0], _I)), ""   # «la cartella Chiavetta non ho»: io non ce l'ho; «la cartella Lavoro non ha»: lei
        if come == "in" and re.search(r"\brispetto\s{1,3}\Z", prima, _I):
            manca_li = altra[p]
        elif _CHE_MANCANO.match(fra):
            if come and not _DEI_FILE.match(testo[n.end():n.end() + 30]) and not _GUARDA.search(prima):
                manca_li = altra[p]
        elif _E_MANCANO.match(fra):   # «quello che c'e' nella cartella Chiavetta ma non ho», «ho guardato nella cartella Lavoro e mancano dei file»
            manca_li = altra[p] if come in ("da", "di") or _STA_LI.search(prima) else p if come == "in" and not e_mio else ""
        elif _SUBITO.match(fra) or _COSA.match(fra):
            if come == "di" or come == "da" and not n[0].lower().startswith("manc"):   # «quali foto della cartella Telefono non ho». «Dalla cartella Lavoro mancano» invece e' li'
                manca_li = altra[p] if e_mio or _SUBITO.match(fra) else ""
            elif come and (not e_mio or _SUBITO.match(fra)) or re.match(r"non\s{1,3}ha\Z", n[0], _I) and _SUBITO.match(fra):
                manca_li = p
        elif _UN_RELATIVO.search(fra) and (come in ("da", "di") or _CI_SONO.search(fra)):   # «nella cartella Chiavetta ci sono i file che mancano»
            manca_li = altra[p]
        elif _UN_RELATIVO.search(fra) and e_mio and come and not dopo:   # «nella cartella Chiavetta quelli nuovi che non ho»: quasi di certo li' ci sono
            forse = altra[p]
            continue
        if manca_li and not dopo:
            certe.add(manca_li)
        else:   # «guarda Chiavetta e Lavoro e copia i file che mancano», «mancano dalla cartella Chiavetta»: dove, non lo dice
            forse = manca_li or p

    mete = []   # dove dice di portarli, anche quando non e' una delle due: «e copiameli sul desktop», «in una cartella nuova»
    for i, v in enumerate(verbi):
        fine = min([verbi[i + 1].start() if i + 1 < len(verbi) else len(testo), *(m.start() for m in [_FINE_FRASE.search(testo, v.end())] if m)])
        inizio_frase = max((m.end() for m in _FINE_FRASE.finditer(testo, 0, v.start())), default=0)
        da_qui = v.end()
        mete += ["?"] if _ALTROVE.search(testo, v.end(), fine) else []
        for da, a, p in dette:
            come, qui = davanti[da]
            if a <= v.start():   # «dalla cartella Chiavetta copiami…», «nella cartella Lavoro copiami…»
                prima = testo[inizio_frase:qui]
                comincia = re.search(r"(?:\A|[,:(]|\b(?:e|ed|poi|prendi\w{0,4}|and|then))\s{0,3}\Z", prima, _I)
                if da < inizio_frase or p not in altra or not comincia or _LASCIALI.match(testo[a:a + 60]) or _MANCA.match(testo[a:a + 60].lstrip()):
                    continue
                if come == "da":
                    certe.add(altra[p])
                elif come == "in" and re.fullmatch(r"\s{0,3},?\s{1,3}(?:(?:mi|ci|poi)\s{1,3})?", testo[a:v.start()], _I) and not any(0 <= qui - y <= 5 and davanti[x][0] == "in" for x, y, _p in dette if y <= qui):
                    certe.add(p)
                    mete.append(p)
                continue
            if da < v.end() or da >= fine:
                continue
            da_qui, prima = a, testo[max([da_qui, *(n.end() for n in _MANCA.finditer(testo, v.end(), qui))]):qui]
            if _LASCIALI.match(testo[a:a + 60]):
                continue
            if come == "di" and (m := _SOTTO_DI.search(prima)):
                come, prima = "in", prima[:m.start()]
            if come == "in":
                if sta := _STA_LI.search(prima):   # «tutto quello che c'e' nella cartella Chiavetta»
                    certe.update((altra[p],) if p in altra and _RELATIVO.search(prima[:sta.start() + 1]) and not _SOLO_SE.search(prima) else ())
                elif not _NON_E_UN_POSTO.search(prima):
                    mete.append(p)
                    certe.update((p,) if p in altra else ())
            elif p in altra and come and not _DIVERSI_DA.search(testo[max(0, qui - 40):qui]) and not re.search(r"\b(?:non|senza|not|without|lasci\w*|tocc\w*)\b" + (r"|[,;]" if come == "di" else ""), prima, _I):
                certe.add(altra[p])
            elif p in altra and not come and re.fullmatch(r"\s{1,3}(?:(?:tutt[ao]|la|the|my|mia|whole|all)\s{1,3}){0,3}", prima, _I):   # «copia la cartella Chiavetta nella cartella Lavoro»
                certe.add(altra[p])
    if len(certe) > 1:
        return "", "", False
    con = next(iter(certe), "") or forse
    return (altra[con], con, bool(certe) and all(x == con or con in mete and con.startswith(x + "/") for x in mete)) if con else (uniche[0], uniche[1], False)


def _coppia(testo: str) -> tuple[str, str]:
    """(quella da guardare, l'altra: dove certe cose mancano). "" = non si capisce qual e'."""
    return _verso(testo)[:2]


def confronta(chiesto) -> bool:
    """Vuole sapere che cosa cambia fra due cartelle, o che cosa in una delle due non c'e'?"""
    t = str(chiesto or "")[:3000]
    if _COME_FANNO.search(t) or not _UNA_CARTELLA.search(t):
        return False
    return bool(_TANTI.search(t) and _mancanze(t)[0] or _CONFRONTA.search(t)) and len({p for _a, _b, p in _dette(t)}) >= 1


def chiamata(chiesto) -> dict | None:
    """Il primo passo, quando si capisce quali sono le due cartelle: le confronta il PC (1/1/2027: detto soltanto, l'AI ne elencava una e si inventava i nomi)."""
    t = str(chiesto or "")[:3000]
    una, altra, _sicuro = _verso(t) if confronta(t) else ("", "", False)
    return {"azione": "confronta", "cartella": una, "con": altra} if una and altra else None


def pronta(chiesto) -> str:
    """La chiamata gia' scritta, per pronti_file.pronte. "" = non confronta due cartelle."""
    t = str(chiesto or "")[:3000]
    if not confronta(t):
        return ""
    una, altra, sicuro = _verso(t)
    if not una or not altra:   # una sola nominata, piu' di due, o il verso non si capisce: qui non si indovina
        return ""
    chiama = json.dumps({"azione": "confronta", "cartella": una, "con": altra}, ensure_ascii=False)
    poi = (" Poi, per copiare quelli che mancano, la chiamata e' gia' scritta nell'esito: ognuno va nella sua sottocartella, e quello che c'e' gia' non si tocca." if sicuro and _COPIARE.search(t) and not insieme(t) else
           " In quale delle due vanno copiati l'utente non l'ha detto chiaro: prima di copiare digli che cosa manca e chiedi dove." if not sicuro and _COPIALI.search(t) else "")
    return (f"si comincia con una chiamata: pc_file_leggi con {chiama}. Guarda da solo tutte e due, sottocartelle comprese e dentro ai file, e dice che cosa manca, che cosa e' diverso e che cosa e' uguale: "
            f"non elencarle una per volta e non confrontare a memoria.{poi}")


# ------------------------------------------------------------------ «al suo posto»

def _negato(t: str, m: re.Match) -> bool:
    """«Non nelle loro sottocartelle», «senza tenere la stessa struttura», «le loro sottocartelle non mi servono»."""
    return bool(_NO_PRIMA.search(t[max(0, m.start() - 90):m.start()]) or _NO_DOPO.match(t[m.end():m.end() + 50]))


def insieme(intera) -> bool:
    """«Tutte insieme», «in una cartella sola»: le sottocartelle non le vuole. Se ha detto anche il contrario conta l'ultima cosa: «anzi no, ognuno nella sua sottocartella»."""
    for t in str(intera or "")[:6000].split("\n"):   # il messaggio di adesso sta nella prima riga, e quelli di prima sotto (estranei.chiesto)
        una = max((m.start() for m in _INSIEME.finditer(t) if not _negato(t, m) and not _RACCONTA.search(t[max(0, m.start() - 50):m.start()])), default=-1)
        ognuno = max((m.start() for m in _LE_STESSE.finditer(t) if not _negato(t, m)), default=-1)
        if una != ognuno:
            return una > ognuno
    return False


def serve(intera, le_due: bool = False) -> bool:
    """Ognuno nella sua sottocartella? le_due: si va dall'una all'altra delle due cartelle confrontate, e allora basta «al suo posto»."""
    t = str(intera or "")[:6000]
    if insieme(t):
        return False
    if any(not _negato(t, m) for m in _LE_STESSE.finditer(t)):
        return True
    return any(not _negato(t, m) for m in _AL_POSTO.finditer(t)) and (le_due or any(
        not _negato(t, m) and not _DA_LI_VENGONO.search(t[max(0, m.start() - 60):m.start()]) and not (re.search(r"\bnell[ae]\s{1,3}\Z", t[:m.start()][-12:], _I) and _LI_CI_SONO.match(t[m.end():m.end() + 60])) for m in _SOTTO.finditer(t)))


def _liscio(p) -> str:
    """«scrivania\\Chiavetta\\» e «Desktop/Chiavetta» sono la stessa. Un percorso intero resta intero: «/home/io/Foto» col suo «/» davanti (su Mac e Linux), «\\\\nas\\foto» coi suoi due."""
    detto = str(p or "").strip().strip("\"'«»")
    pezzi = [x for x in re.split(r"[\\/]+", detto) if x and x != "."]
    if not pezzi:
        return ""
    conosciuta = next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, pezzi[0], _I)), "")
    davanti = "" if conosciuta or detto[0] not in "\\/" else "//" if detto[:2] in ("//", "\\\\") else "/"
    return davanti + "/".join([conosciuta or pezzi[0], *pezzi[1:]])


def _sotto(p: str, base: str) -> str | None:
    """Il percorso da «base» in giu'. None = non sta li' dentro."""
    p, base = _liscio(p), _liscio(base)
    return p[len(base) + 1:] if base and p.lower().startswith(base.lower() + "/") else None


def _in_o_sotto(p: str, base: str) -> bool:
    """Anche col percorso intero: «C:\\Users\\io\\Documents\\Lavoro» e «Documenti/Lavoro»."""
    vero = lambda x: "/" + "/".join(next((n for n, come in lavoro_pc._CARTELLE if re.fullmatch(come, y, _I)), y) for y in _liscio(x).split("/")).lower() + "/"  # noqa: E731
    return bool(_liscio(base)) and vero(base) in vero(p)


def _fra_le_due(stato: dict, a: dict) -> bool:
    """Da una all'altra delle due cartelle confrontate."""
    da = [str(a["cartella"])] if a.get("cartella") else _quali(a)
    return bool(da) and any(all(_in_o_sotto(x, una) for x in da) and _in_o_sotto(a["in"], altra) for c in stato.get("confrontate") or () for una, altra in ((c["da"], c["di"]), (c["di"], c["da"])))


def _quali(a: dict) -> list[str]:
    f = a.get("file")
    return [str(x) for x in (f if isinstance(f, list) else [f] if f else []) if str(x or "").strip()]


def da_li(a: dict) -> dict[str, str]:
    """{come l'ha scritto: il percorso da «cartella» in giu'}."""
    base = str(a.get("cartella") or "")
    return {f: (s if (s := _sotto(f, base)) is not None else _liscio(f)) for f in _quali(a)}


def _da_dove(a: dict) -> str:
    """La cartella che contiene tutti i file, quando l'AI non l'ha detta: stanno in almeno due diverse. "" = non si sa."""
    su = {tuple(_liscio(f).split("/")[:-1]) for f in _quali(a)}
    if len(su) < 2 or () in su:
        return ""
    comune = []
    for pezzi in zip(*su):
        if len({x.lower() for x in pezzi}) > 1:
            break
        comune.append(pezzi[0])
    return "/".join(comune)


def aggiungi(stato: dict, a: dict, intera) -> dict:
    """La chiamata con «stesse_cartelle», se l'utente ha chiesto di tenerle e l'AI li manda tutti in una. Se no quella di prima."""
    vuole, dice_no = str(a.get("stesse_cartelle")).lower() in _SI, "stesse_cartelle" in a
    a = {k: v for k, v in a.items() if k != "stesse_cartelle"}
    if insieme(intera):
        stato["li_vuole_insieme"] = True
    if a.get("azione") not in ("copia", "sposta") or a.get("per") or not a.get("in"):
        return a
    if vuole:
        return {**a, **({} if a.get("cartella") or not (li := _da_dove(a)) else {"cartella": li}), "stesse_cartelle": True}
    if not serve(intera, _fra_le_due(stato, a)):
        return a
    nuova, chi = _con_le_stesse(stato, a), f"{_liscio(a['in'])}|{'|'.join(_quali(a))}".lower()
    if "stesse_cartelle" in nuova:
        if dice_no and chi in stato.get("gia_aggiunte", ()):   # l'aveva gia' aggiunto l'app, e l'AI rifa' la stessa chiamata dicendo di no: ha visto com'e' venuta, e ha ragione lei
            return a
        stato.setdefault("gia_aggiunte", []).append(chi)
    return nuova


def _con_le_stesse(stato: dict, a: dict) -> dict:
    """La stessa chiamata con «stesse_cartelle», se l'AI li sta mettendo tutti in una."""
    for c in stato.get("confrontate") or ():   # «cartella»: la sottocartella, «in»: la principale. O «cartella» non detta
        if _liscio(a["in"]).lower() != _liscio(c["di"]).lower():
            continue
        sua, file = str(a.get("cartella") or ""), _quali(a)
        giu = _sotto(sua, c["da"]) if sua else None
        if giu and not any(re.search(r"[\\/]", f) for f in file):
            return {**a, "cartella": c["da"], "file": [f"{giu}/{f}" for f in file or ["*"]], "stesse_cartelle": True}
        if (not sua or giu) and file and all(_sotto(f, c["da"]) for f in file):
            return {**a, "cartella": c["da"], "stesse_cartelle": True}
    if a.get("cartella"):
        file = da_li(a)
        if not file or any("/" in p or p == "*" or "." not in p for p in file.values()):   # «*», o una cartella intera: se di la' c'e' gia' diventerebbe «Clienti (2)»
            return {**a, "stesse_cartelle": True}
        return a
    return {**a, "cartella": li, "stesse_cartelle": True} if (li := _da_dove(a)) else a


# ------------------------------------------------------------------ un Jack di prima

_VOCE = re.compile(r"(?m)^- ([^\n]{1,250}?) — ([\d.,]+ ?[a-zA-Z]+)")
_TESTA = re.compile(r": (?:\d{1,5} cartell[ae], )?(\d{1,5}) file")


def divise(a: dict) -> list[tuple[str, dict]] | None:
    """[(sottocartella, la chiamata)]. None = quali sono non si sa da qui (una cartella intera, «*»)."""
    gruppi: dict[str, list[str]] = {}
    for detto, p in da_li(a).items():
        su, _barra, nome = p.rpartition("/")
        if "." not in nome.strip(".") or "*" in nome or "?" in nome:
            return None
        gruppi.setdefault(su, []).append(nome)
    base, dove = str(a.get("cartella") or "").rstrip("\\/"), str(a["in"]).rstrip("\\/")
    resto = {k: v for k, v in a.items() if k not in ("stesse_cartelle", "file", "cartella", "in", "prova", "come_prova")}
    strade, fine = [s.lower().split("/") if s else [] for s in gruppi], _liscio(dove).lower().split("/")
    comune = next((strade[0][:n] for n in range(min(map(len, strade), default=0), 0, -1) if all(x[:n] == strade[0][:n] for x in strade)), [])
    via = next((n for n in range(len(comune), 0, -1) if fine[-n:] == comune[:n]), 0)   # «in» ce l'ha gia' (come due_cartelle._verso)
    return [(s, {**resto, "cartella": f"{base}/{s}" if s else base, "file": nomi, "in": "/".join([dove, *s.split("/")[via:]]) if s else dove}) for s, nomi in gruppi.items()] or None


def _voci(esito: dict) -> dict[str, str] | None:
    """{nome: quanto pesa}. None = l'elenco non c'e', o non e' intero."""
    testo = str(esito.get("testo") or "") if esito.get("ok") else ""
    voci = {n.lower(): p for n, p in _VOCE.findall(testo)}
    return voci if (m := _TESTA.search(testo[:1200])) and len(voci) >= int(m[1]) else None


async def col_vecchio(a: dict, chiedi) -> dict:
    """«stesse_cartelle» su un Jack che non lo sa: una chiamata per sottocartella. Quello che li' c'e' gia' non si copia, e si dice. chiedi(argomenti): il PC."""
    if not a.get("cartella"):
        return {"ok": False, "errore": "Con «stesse_cartelle» di' anche da quale cartella partono, in «cartella»: la sottocartella si conta da li'."}
    chiamate = divise(a)
    if not chiamate:
        return {"ok": False, "errore": "Jack su quel PC e' una versione vecchia e una cartella intera al suo posto non la sa mettere. Elencala (pc_file_leggi, azione «elenca», anche le sottocartelle) e ripeti la stessa chiamata con in «file» i nomi dei file, ognuno con "
                                       "la sua sottocartella davanti («Sottocartella/nome.pdf»)."}
    fatti, righe, diversi, gia, no = [], [], [], [], []
    for sotto, chiama in chiamate:
        la = await chiedi({"azione": "elenca", "cartella": chiama["in"]})
        ci_sono = _voci(la)
        if ci_sono is None and la.get("ok"):
            no.append(f"{chiama['in']}: ha troppi file per vedere quali ci sono gia', e non ho copiato niente li'.")
            continue
        if ci_sono and (doppi := [f for f in chiama["file"] if f.lower() in ci_sono]):
            qui = _voci(await chiedi({"azione": "elenca", "cartella": chiama["cartella"]})) or {}
            for f in doppi:
                rel = f"{sotto}/{f}" if sotto else f
                (gia if qui.get(f.lower()) == ci_sono[f.lower()] else diversi).append(rel)
            chiama = {**chiama, "file": [f for f in chiama["file"] if f not in doppi]}
        if not chiama["file"]:
            continue
        esito = await chiedi(chiama)
        if not esito.get("ok"):
            no.append(f"{sotto or 'quelli fuori dalle sottocartelle'}: {str(esito.get('errore') or 'non riuscito')[:200]}")
            continue
        nomi = [str(x) for x in esito.get("file") or []]
        fatti += [f"{sotto}/{n}" if sotto else n for n in nomi]
        righe.append(f"- in {esito.get('in') or chiama['in']}: {', '.join(nomi)}")
    verbo = "copiati" if a.get("azione") == "copia" else "spostati"
    if not fatti and no and not gia and not diversi:
        return {"ok": False, "errore": " ".join(no)[:900]}
    testo = [f"{verbo.capitalize()} ognuno nella sua sottocartella: {len(fatti)}. Adesso stanno:\n" + "\n".join(righe) if fatti else f"Niente di {verbo[:-1]}o."]
    if diversi:
        testo.append(f"NON {verbo} {len(diversi)}, perche' li' c'e' gia' un file con lo stesso nome e NON e' uguale. Non ho toccato niente; all'utente dilli uno per uno:\n" + "\n".join(f"- {d}" for d in diversi))
    if gia:
        testo.append(f"C'erano gia', con lo stesso nome e la stessa grandezza ({len(gia)}), lasciati stare: {', '.join(gia[:20])}.")
    if no:
        testo.append("NON riusciti: " + " ".join(no)[:900])
    if fatti:
        testo.append("Per tornare com'era: azione «annulla»" + (f", {len(righe)} volte (una per cartella)." if len(righe) > 1 else "."))
    return {"ok": True, "testo": "\n".join(testo), "quanti": len(fatti), "in": str(a["in"]), "file": fatti, "erano": [f.rpartition("/")[2] for f in fatti], "no": len(no), "diversi": diversi, "gia": bool(gia) and not fatti and not diversi, "stesse_cartelle": True}


# ------------------------------------------------------------------ che cosa si e' visto, e che cosa dice la risposta

_RIGA = re.compile(r"(?m)^- ([^\n]{1,300}?)(?: — [^\n]*)?$")


# «E copiamelo al suo posto»: un ordine, non «ho copiato sul desktop», «la copia di sicurezza», «senza copiare niente», «poi ti dico io quali copiare»
_COPIALI = re.compile(r"(?<!non )(?<!senza )(?<!la )(?<!una )(?<!di )(?<!ho )\b(?:copia(?:mel[oiae]|l[oiae]|mi|(?=\s{1,3}(?:quell|ci[oò]|solo|tutt|i\s|le\s|gli\s|nell|l[iì]\b)))|(?:me\s{1,3})?l[ie]\s{1,3}copi\b|aggiung(?:i(?:mel[oiae]|l[oiae])?)\b|mett(?:imel[oiae]|il[oiae])\b|porta(?:mel[oiae]|l[oiae])\b|copy\s{1,3}(?:it|them|the)\b|c[oó]pia(?:mel[oa]s?|l[oa]s?)\b|kopier\w{0,2}\s{1,3}(?:sie|es|mir|die)\b|copie[- ](?:les?|moi))", _I)
_PRIMA_CHIEDI = re.compile(r"\b(?:chiedi(?:mi|melo)?|dimmel[oi]|fammel[oi]\s{1,3}(?:sapere|vedere)|avvisa(?:mi)?|aspetta|ask\s{1,3}me|prima\s{1,3}(?:di\s{1,3})?(?:copiar|dimmi|chiedi|fammi)|ti\s{1,3}dico\s{1,3}io|decid\w{1,4}\s{1,3}io|(?:non|senza)\s{1,3}(?:ancora\s{1,3})?copi\w{1,6})", _I)
_CHIAMATA = re.compile(r"basta UNA chiamata: pc_file_cambia con (\{[^\n]{1,30000}?\})(?: \(quelli|\.(?:\n|\Z))")


_TUTTI = re.compile(r"(?:files?|document[io]|documents|cose|roba|element[io]|contenut[oi]|contents?|dati|quell\w|sotto\w*|cartell[ae]|folders?|things?|ones|missing|rest\w*|divers[ie]|sono|erano|hanno|non|che|ci|manc\w*|st[ai]\w{0,4})", _I)
_LE_COSE = re.compile(rf"\A\s{{1,3}}(?:(?:in|nel|nei|sul|a|to|into|on)\s{{1,3}}[^\W\d_]{{2,20}}\s{{1,3}})?(?:(?:solo|soltanto|only|all|tutt[ei])\s{{1,3}}){{0,2}}(?:i|gli|le|il|la|the)\s{{1,3}}(?:(?:nuov|vecchi|ultim|altr|stess)\w{{1,2}}\s{{1,3}}|(?:new|missing|other)\s{{1,3}})?([^\W\d_]{{3,20}})\b", _I)


def _non_tutti(t: str, file: list[str]) -> bool:
    """«Porta in Lavoro le foto che non ho»: fra quelli che mancano ce ne sono altri, e quali siano le foto (o i contratti) questo confronto non lo sa."""
    from . import file_pc   # qui: serve solo adesso
    dette, cose = _dette(t), [m[1] for m in re.finditer(r"\b(?:quali|quant[ei]|which)\s{1,3}([^\W\d_]{3,20})\b", t, _I)]
    for v in _PORTA.finditer(t):
        qui = v.end()
        while salto := next((a for da, a, _p in dette if da >= qui and (not t[qui:da].strip() or not t[qui:_davanti(t, da)[1]].strip())), 0):
            qui = salto
        cose += [m[1]] if (m := _LE_COSE.match(t[qui:qui + 80])) else []
    for cosa in cose:
        tipo = file_pc._TIPI.get(file_pc._TIPO_DETTO.get(cosa.lower(), ""))
        if not _TUTTI.fullmatch(cosa) and not (tipo and all(f.rpartition(".")[2].lower() in tipo for f in file)):
            return True
    return False


def _da_copiare(a: dict, esito: dict, intera) -> tuple[str, dict] | None:
    """«Guarda che cosa c'e' li' che in Lavoro non ho, e copiamelo al suo posto»: confrontate le due cartelle, l'AI chiedeva «vuoi che li copi?» (1/1/2027). Quella chiamata l'ha gia' scritta il PC."""
    t = str(intera or "")[:3000]
    if not _COPIALI.search(t) or _PRIMA_CHIEDI.search(t) or not (m := _CHIAMATA.search(str(esito.get("testo") or ""))):
        return None
    una, altra, sicuro = _verso(t)
    if not sicuro or _liscio(una).lower() != _liscio(a.get("cartella")).lower() or _liscio(altra).lower() != _liscio(a.get("con")).lower():
        return None
    if insieme(t) or _mancanze(t)[1]:   # li vuole tutti insieme, o solo quelli «che non ho ancora mandato»: quella chiamata farebbe un'altra cosa
        return None
    try:
        chiama = json.loads(m[1])
    except ValueError:
        return None
    return None if _non_tutti(t, [str(x) for x in chiama.get("file") or ()]) else ("pc_file_cambia", chiama)


def segna(stato: dict, azione: str, a: dict, esito: dict, intera="") -> None:
    if azione == "confronta" and esito.get("da") and esito.get("di"):
        if c := _da_copiare(a, esito, intera):
            from . import al_posto_suo   # qui: si appoggia a mezzo programma
            al_posto_suo.promessa(stato, [c], vista=True)
        stato.setdefault("confrontate", []).append({"da": str(esito["da"]), "di": str(esito["di"]), "diversi": [str(x) for x in esito.get("diversi") or []][:200]})
    elif azione in ("copia", "sposta"):
        if str(a.get("stesse_cartelle")).lower() in _SI:
            stato.setdefault("al_suo_posto", []).append([str(x) for x in esito.get("diversi") or []][:200])
        elif int(esito.get("quanti") or 0) and not a.get("per") and (a.get("cartella") and any("/" in p for p in da_li(a).values()) or len({_liscio(f).rpartition("/")[0].lower() for f in _quali(a)}) > 1):
            stato["tutti_insieme_in"] = str(esito.get("in") or a.get("in") or "")
    elif azione == "annulla":
        stato.pop("tutti_insieme_in", None)


_DICE_SOTTO = re.compile(r"\b(?:stess[ae]|rispettiv[ae]|su[ae]|loro|propri[ae]|corrispondent[ei])\s{1,3}sotto\s?cartell[ae]\b|\b(?:same|respective|corresponding)\s{1,3}sub-?\s?folders?\b", _I)
_DICE_AL_POSTO = re.compile(r"\b(?:al|nel)\s{1,3}(?:suo|loro|stesso)\s{1,3}posto\b", _I)   # «al suo posto c'e' quello nuovo»: conta solo se ha confrontato due cartelle
_ERANO = re.compile(r"(?:\bd[ae]ll[ae]|\b(?:erano|stavano|prima)\s{1,3}(?:[^\W\d_]{1,12}\s{1,3}){0,2}(?:nell[ae]|in))\s{1,3}\Z", _I)


def _dice_al_suo_posto(stato: dict, r: str) -> bool:
    return any(not _negato(r, m) and not _ERANO.search(r[max(0, m.start() - 50):m.start()]) for come in ((_DICE_SOTTO, _DICE_AL_POSTO) if stato.get("confrontate") else (_DICE_SOTTO,)) for m in come.finditer(r))


def _nominato(rel: str, risposta: str) -> bool:
    nome = rel.rsplit("/", 1)[-1]
    return any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", risposta) for n in {nome.lower(), nome.rsplit(".", 1)[0].lower()} if n)


def manca(stato: dict, risposta) -> str:
    """Che cosa non torna nella risposta finale, da dire all'AI. "" = va bene. I file diversi vanno detti per nome, e «nelle stesse sottocartelle» solo se e' vero."""
    if not isinstance(risposta, str) or not (stato.get("confrontate") or stato.get("al_suo_posto") or stato.get("tutti_insieme_in")):
        return ""
    basso = risposta.lower()
    diversi = list(dict.fromkeys([d for c in stato.get("confrontate") or () for d in c["diversi"]] + [d for g in stato.get("al_suo_posto") or () for d in g]))
    muti = [d for d in diversi if not _nominato(d, basso)]
    if muti and not (len(diversi) > 15 and len(diversi) - len(muti) >= 5):   # di cento se ne dicono alcuni, e quanti sono
        return (f"Nella risposta manca questo, e l'utente lo deve sapere: {'questo file c' + chr(39) + 'e' + chr(39) if len(muti) == 1 else 'questi file ci sono'} in tutte e due le cartelle ma dentro {'e' + chr(39) if len(muti) == 1 else 'sono'} DIVERS{'O' if len(muti) == 1 else 'I'}: "
                + ", ".join(muti[:15]) + (f" e altri {len(muti) - 15}" if len(muti) > 15 else "") + ". Scrivi di nuovo la risposta, con i loro nomi e quale dei due e' piu' recente. Non copiarli e non sovrascriverli.")
    if (in_una := stato.get("tutti_insieme_in")) and _dice_al_suo_posto(stato, risposta):
        if stato.get("li_vuole_insieme"):
            return f"Non e' vero che stanno nelle loro sottocartelle: sono tutti insieme in {in_una}, come ha chiesto l'utente. I file vanno bene cosi': scrivi di nuovo la risposta e di' dove sono."
        return (f"Non e' vero che stanno nelle loro sottocartelle: sono finiti tutti insieme in {in_una}. Rimettili com'erano (pc_file_cambia, azione «annulla») e rifai la chiamata con «stesse_cartelle»: true e «cartella» = quella principale da cui partono.")
    return ""
