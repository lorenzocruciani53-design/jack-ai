"""«Mi sposti Rosa dai Verdi ai Gialli?» e' una richiesta, anche se finisce con un punto di domanda (25/12/2026).

Per il codice chi chiedeva con gentilezza faceva una domanda: «Mi segni che Conti ha pagato?», «Puoi salvarlo in PDF?», «Would you swap Rosa and Viola?» venivano rifiutate («l'utente ha fatto una domanda, e non ha
chiesto di cambiare niente») o saltavano i controlli di una richiesta. Qui si riconoscono, in sei lingue. «Mi dici quanto ho speso?», «Puoi spiegarmi come si fa?» restano domande: vogliono una risposta."""
from __future__ import annotations

import re

_I = re.IGNORECASE
# Chi vuole sapere, non far fare.
_SAPERE = (r"dic[io]|dir\w*|raccont\w*|spieg\w*|ricord\w*|legg[ie]\w*|sa[ip]\w*|mostr\w*|indic\w*|consigli\w*|conferm\w*|suggeri\w*|aiut\w*|serv\w*|sembr\w*|manch\w*|piac\w*|hai|sei|eri|stai|vuoi|puoi|devi|fai\s+(?:vedere|sapere|capire)|"
           r"far(?:mi|ci)\s+(?:vedere|sapere|capire)|cont[ia]\w*|calcol\w*|elenc\w*|riassum\w*|verific\w*|controll\w*|guard\w*|cerc\w*|trov\w*|cap\w*|parl\w*|fid\w*")
_POI = r"(?:\s++(?:per\s+(?:favore|piacere|cortesia)|gentilmente|anche|poi|già|subito|adesso|ora|pure|un\s+attimo))*"
_ITALIANO = re.compile(rf"\b(?:mi|ci|me\s+l[oaie]|me\s+ne|ce\s+l[oaie]|ce\s+ne|gliel[oaie]|glielo|(?:mi|ci)\s+ci)\s+(?!(?:{_SAPERE})\b)(?P<v>\w{{2,}}[^\W\d_i]?i)\b|"
                       rf"\b(?:puoi|potresti|riesci\s+a|riusciresti\s+a|ti\s+(?:va|spiace|dispiace|dispiacerebbe)(?:\s++di\b)?|(?:mi|ci)\s+far(?:esti|este)\s+(?:il\s+(?:favore|piacere)|la\s+cortesia)\s+di|"
                       rf"sar(?:esti|este)\s+cos[iì]['’]?\s+gentil[ei]\s+da|potete|potreste){_POI}\s++(?!(?:{_SAPERE})\b)(?P<inf>\w{{2,}}(?:[aei]re|r(?:l[oaie]|mi|ci|ne|gli|mel[oaie]|cel[oaie]|gliel[oaie]|si)))\b", _I)
_INGLESE = re.compile(r"\b(?:can|could|would|will)\s+you(?:\s+(?:please|kindly|also|then|just|now))*\s+(?!(?:tell|explain|show|remind|read|check|see|find|look|list|count|calculate|summari[sz]e|say|know|confirm|describe|recommend|suggest|"
                      r"help|think|be|have|like|mind|guess|please|also|just|then|now|kindly)\b)[a-z]{2,}", _I)
_SPAGNOLO = re.compile(r"(?<!\w)(?:me|nos)\s+(?:l[oae]s?\s+)?(?!(?:dic\w*|cuent\w*|explic\w*|muestr\w*|recuerd\w*|le[eé]s|ayud\w*|parec\w*|gust\w*|das|recomiend\w*|confirm\w*|llam\w*)\b)\w{2,}(?:as|es)\b|"
                       r"\b(?:puedes|podr[ií]as|puede|podr[ií]a)\s+(?:por\s+favor\s+)?(?!(?:dec\w*|contar\w*|explicar\w*|mostrar\w*|recordar\w*|leer\w*|ayudar\w*|recomendar\w*|confirmar\w*|ver|calcular\w*|buscar\w*)\b)\w{2,}[aeiáéí]r(?:me|nos|l[oae]s?|mel[oae]s?)?\b", _I)
_FRANCESE = re.compile(r"\b(?:tu\s+(?:me\s+|nous\s+)?(?:l[ae]s?\s+)?(?!(?:dis|sais|as|es|connais|lis|expliques|montres|rappelles|crois|penses|vois|veux|peux|vas|résumes|comptes|calcules|cherches|trouves|me|nous|te|le|la|les)\b)\w{3,}s|"
                       r"(?:peux|pourrais)[- ]tu|(?:pouvez|pourriez)[- ]vous|tu\s+(?:peux|pourrais))\b(?!\s+(?:me\s+|nous\s+)?(?:dire|expliquer|montrer|rappeler|lire|résumer|aider|conseiller|confirmer|compter|calculer|chercher|trouver|voir)\b)", _I)
_TEDESCO = re.compile(r"\b(?:kannst|k[öo]nntest|w[üu]rdest|magst)\s+du\b(?![^.!?\n]{0,120}\b(?:sagen|erkl[äa]ren|zeigen|nennen|vorlesen|erinnern|helfen|empfehlen|ausrechnen|z[äa]hlen|nachsehen|finden)\b)|"
                      r"\b(?!(?:bist|hast|wei(?:ß|ss)t|kennst|sagst|findest|meinst|siehst|glaubst|kannst|k[öo]nntest|w[üu]rdest|magst|willst|musst|denkst|erkl[äa]rst|zeigst|liest|nennst|warst|gehst|kommst)\b)\w{3,}st\s+du\b", _I)
_PORTOGHESE = re.compile(r"\b(?:(?:voc[êe]\s+)?(?:pode|podes|poderia|podias|consegue))\s+(?:por\s+favor\s+)?(?!(?:dizer|contar|explicar|mostrar|lembrar|ler|ajudar|recomendar|confirmar|ver|calcular|procurar|encontrar)\w*\b)\w{2,}[aeio]r(?:-\w+)?\b|"
                         r"\bvoc[êe]\s+(?!(?:diz|conta|explica|mostra|lembra|sabe|acha|pode|poderia|tem|est[áa]|vai|quer|me|consegue)\b)\w{3,}[ae]\b|(?<!\w)me\s+(?!(?:di[cz]\w*|cuent\w*|muestr\w*|recuerd\w*|cont\w*|explic\w*|mostr\w*|lembr\w*|ajud\w*|parec\w*|recomend\w*)\b)\w{2,}(?:as|es)\b", _I)
# «Quanto mi costi?», «Come mai ci metti tanto?»: comincia chiedendo una cosa.
_CHIEDE_COSA = re.compile(r"^\W*(?:(?:e|ed|ma|jack|ciao|scusa|senti|and|but|y|et|und)\W+)*(?:quant[oaie]|qual[ei]?|chi|che|cosa|dove|quando|come|perch[eé]|how|what|which|who|where|when|why|cu[aá]nt[oa]s?|qu[eé]|qui[eé]n|d[oó]nde|cu[aá]ndo|c[oó]mo|"
                          r"combien|quel(?:le)?s?|qui|o[ùu]|quand|comment|pourquoi|wie|was|wer|wo|wann|warum|welche\w*|quant[oa]s?|quais?|onde)\b", _I)


def chiede_di_fare(frase) -> bool:
    """Una domanda gentile che vuole una cosa fatta. Se non finisce con «?» non e' affar suo: False."""
    frase = str(frase or "").strip()[:1500]
    if not frase.rstrip("»”\")' ").endswith("?") or _CHIEDE_COSA.match(frase):
        return False
    return any(r.search(frase) for r in (_ITALIANO, _INGLESE, _SPAGNOLO, _FRANCESE, _TEDESCO, _PORTOGHESE))


def in_una_frase(testo) -> bool:
    """Almeno una frase della richiesta e' cosi'."""
    return any(chiede_di_fare(f) for f in re.split(r"(?<=[.!?;])\s+|\n", str(testo or "")[:4000]))
