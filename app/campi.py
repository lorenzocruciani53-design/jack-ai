"""Che cosa vuole chi scrive: il «campo» di un messaggio (22/12/2026, Lorenzo: «fare scegliere a Jack il modello migliore
per la cosa che chiedo, il migliore in quel campo»).

Prima lo smistamento conosceva quattro tipi (codice, scrittura, difficile, il resto) e solo con le parole giuste: su 390
messaggi scritti come li scrive la gente riconosceva 7 richieste di codice su 30, 2 testi da scrivere su 30 e nessuna
domanda di salute o di legge, che finivano tutte alla stessa AI piccola. Qui i campi sono tredici e contano la forma
della frase, le parole di ogni argomento, il testo incollato e il messaggio di prima.

Nessuna AI chiamata e nessuna attesa in piu': regole, esempi e, se c'e' gia', il significato del messaggio. Il campo decide:
- quale AI risponde e quanto ci pensa (scelta_ai.py);
- la forma della risposta, uguale con qualunque AI (formato.py).

campo(messaggio, prima=...) -> (nome, sicurezza): sicurezza 0 = non si e' capito, 1 = probabile, 2 = sicuro. Chi usa il
campo per qualcosa di vincolante (la forma della risposta) guarda la sicurezza.
La misura (tests/test_campi.py) usa messaggi scritti da chi non ha visto queste regole.
"""
from __future__ import annotations

import base64
import json
import math
import re
import sys
import unicodedata
import zlib
from array import array
from functools import lru_cache
from operator import mul
from pathlib import Path

CHIACCHIERA, DOMANDA, ATTUALITA, CONTI, DECISIONE = "chiacchiera", "domanda", "attualita", "conti", "decisione"
TESTO, TRADUZIONE, RIASSUNTO, CODICE = "testo", "traduzione", "riassunto", "codice"
PROCEDURA, IDEE, DELICATO, AZIONE = "procedura", "idee", "delicato", "azione"
CAMPI = (CHIACCHIERA, DOMANDA, ATTUALITA, CONTI, DECISIONE, TESTO, TRADUZIONE, RIASSUNTO, CODICE, PROCEDURA, IDEE,
         DELICATO, AZIONE)

# ------------------------------------------------------------------------------------------------ preparare il testo
# Come si scrive dal telefono: senza accenti, con le abbreviazioni. Le regole qui sotto sono scritte senza accenti.
_ABBREVIAZIONI = {
    "nn": "non", "x": "per", "xke": "perche", "xche": "perche", "xk": "perche", "perke": "perche", "ke": "che",
    "cmq": "comunque", "qst": "questo", "qlc": "qualcosa", "dv": "dove", "tt": "tutto", "msg": "messaggio",
    "mex": "messaggio", "messg": "messaggio", "anke": "anche", "sn": "sono", "gg": "giorni", "xò": "pero", "raga": "ragazzi",
}
_RE_PAROLA_CORTA = re.compile(r"(?<![\w/.])(" + "|".join(sorted(_ABBREVIAZIONI, key=len, reverse=True)) + r")(?![\w/.])")
_MASSIMO = 4000  # caratteri guardati: la richiesta sta all'inizio o alla fine, il resto e' testo incollato


def _piatto(testo: str) -> str:
    """Minuscole, senza accenti ne' apostrofi strani, abbreviazioni sciolte."""
    t = unicodedata.normalize("NFD", testo.lower().replace("’", "'").replace("`", "'").replace("´", "'"))
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = _RE_PAROLA_CORTA.sub(lambda m: _ABBREVIAZIONI[m.group(1)], t)
    return re.sub(r"[ \t]+", " ", t).strip()


# Dove finisce la richiesta e comincia il testo incollato: due punti, un punto di domanda, un a capo o delle virgolette
# nelle prime righe, con dietro un testo lungo.
_RE_CONFINE = re.compile(r"[:?\n«\"“]|,\s|\s(?=[A-ZÀ-Þ][a-zà-ÿ]+[ ,])")


def _dividi(messaggio: str) -> tuple[str, str]:
    """(richiesta, testo incollato). L'incollato e' '' se il messaggio e' solo una richiesta."""
    m = messaggio.strip()
    if len(m) > _MASSIMO:
        m = m[:_MASSIMO * 3 // 4] + "\n" + m[-_MASSIMO // 4:]
    if len(m) < 110:
        return m, ""
    taglio = 0
    for c in _RE_CONFINE.finditer(m[:170]):
        inizio, segno = c.end(), c.group(0).strip()
        # Una virgola o una maiuscola da sole separano solo se la prima parte e' corta («dimmi cosa c'e' dentro, Secondo…»).
        if segno in (",", "") and (c.start() > 60 or not m[inizio:inizio + 1].isupper()):
            continue
        if len(m) - inizio >= 90 and len(m[inizio:].split()) >= 14:
            taglio = c.start() + (1 if segno in (":", "?") else 0)
            if segno in (":", "\n", "«", '"', "“"):
                break
            if segno == "?":
                break
    if not taglio:
        return m, ""
    richiesta, resto = m[:taglio], m[taglio:].strip(" \n:«\"“")
    # Una riga corta in fondo, dopo il testo incollato, e' ancora la richiesta («… / me lo riassumi?»).
    ultima = resto.rsplit("\n", 1)[-1].strip() if "\n" in resto else ""
    if 0 < len(ultima) <= 120 and len(resto) - len(ultima) >= 80:
        richiesta, resto = richiesta + "\n" + ultima, resto[:-len(ultima)].strip()
    return richiesta, resto


# ------------------------------------------------------------------------------------------------ le regole
# (campo, punti, espressione). Si sommano i punti di tutte le regole che scattano sulla RICHIESTA (non sul testo
# incollato); vince il campo con piu' punti e, a parita', quello che viene prima in _PRECEDENZA. I verbi che dicono
# cosa fare («traduci», «riassumi», «ricordami») pesano piu' degli argomenti di cui si parla.
_LINGUE = (r"(?:ingles[ei]|american[aeio]|frances[ei]|spagnol[aeio]|tedesc(?:o|a|hi|he)|italian[aeio]|portoghes[ei]|brasilian[aeio]|"
           r"cines[ei]|giappones[ei]|corean[aeio]|arab[aeio]|russ[aeio]|latin[oi]|grec(?:o|a|i|he)|rumen[aeio]|albanes[ei]|polacc(?:o|a|hi|he)|"
           r"ucrain[aeio]|turc(?:o|a|hi|he)|olandes[ei]|svedes[ei]|dialetto|napoletano|"
           r"siciliano|romanesco|english|italian|french|spanish|german|portuguese|chinese|japanese|korean|russian|arabic|"
           r"ingles|frances|espanol|aleman|italiano|anglais|francais|espagnol|allemand|italien|englisch(?:e)?|"
           r"franzosisch(?:e)?|spanisch(?:e)?|deutsch(?:e)?|italienisch(?:e)?)")
_COSE_DA_SCRIVERE = (
    r"(?:letter[ae]|e-?mail|mail|pec|messagg\w+|sms|bigliett\w+|dedic[ah]\w*|poesi[ae]|filastrocc\w+|tem[ai]|saggi[ao]?\b|"
    r"articol\w+|post|didascali\w+|caption|annunci\w*|recension\w+|discors\w+|curriculum|cv|cover letter|bio|slogan|"
    r"descrizion\w+|favol\w+|raccont[oi]|stori(?:a|ella)|sceneggiatur\w+|copion\w+|canzon\w+|rime|rap|auguri|risposta|lettera|relazion\w+|"
    r"comunicat\w+|invit[oi]|scus[ae]|giustificazion\w+|reclam\w+|disdett\w+|frase|frasi|paragraf\w+|testo|testi|"
    r"presentazione (?:personale|per il)|monolog\w+|barzellett\w+|essay|letter|poem|speech|message|review|story|"
    r"carta|correo|lettre|brief|gedicht|resena|discours)")
_FOTO_E_FILE = (
    r"(?:immagin[ei]|foto(?:grafi[ae])?|disegn[oi]|ritratt[oi]|illustrazion[ei]|logo|loghi|sfond[oi]|wallpaper|avatar|locandin[ae]|"
    r"volantin[oi]|poster|vignett[ae]|meme|sticker|video|gif|picture|image|photo|drawing|imagen|dibujo|bild|"
    r"file|pdf|documento word|word|excel|foglio (?:di calcolo|excel)|powerpoint|ppt|presentazione|slide|diapositive|csv|cartella|qr ?code)")
_PROGRAMMI = (
    r"(?:chrome|whatsapp|telegram|spotify|youtube|netflix|word|excel|paint|blocco note|calcolatrice|browser|firefox|edge|"
    r"outlook|teams|zoom|steam|discord|instagram|gmail|esplora|impostazioni|fotocamera|programma|programmi|app|finestr[ae]|schermo|"
    r"schermata|pc|computer|portatile|volume|luminosita|audio|musica|wifi|bluetooth|desktop|cartella|sito)")

_REGOLE_TESTO: list[tuple[str, int, str]] = [
    # --- traduzione
    (TRADUZIONE, 9, r"\b(?:traduc\w+|traduzion\w+|tradurr\w+|translat\w+|ubersetz\w+|tradui\w+|traduisez)\b"),
    (TRADUZIONE, 8, rf"\bcome (?:si|lo|la|le|gli|li|ti|vi)? ?(?:dic[eo]|dire(?:bbe|sti|i)?|scriv\w+|chiam\w+|pronunci\w+)\b.{{0,60}}\b(?:in|un|una|all'?)\s*(?:{_LINGUE}|american\w+|ingles\w+|madrelingua)\b"),
    (TRADUZIONE, 7, rf"\b(?:in|nell[ao]?|dall[ao']?|dal|en|ins|auf|into|to|vers(?:o|ione)?(?: in)?)\s+{_LINGUE}\b.{{0,40}}(?:come si dic|si dice|si scriv|questo|questa|:|$)"),
    (TRADUZIONE, 6, rf"\b(?:mi serve|metti\w*|mettere|scriv\w+|fammi|fai|mi fai|versione|put|say|dilla|dillo|dimmelo|come dico|come gli dico|come le dico)\b.{{0,70}}\b(?:in|en)\s+{_LINGUE}\b"),
    (TRADUZIONE, 8, r"\b(?:how do (?:you|i) say|how to say|como se dice|comment (?:dit|dire)|on dit|wie sagt man|was heisst)\b"),
    (TRADUZIONE, 6, r"\bcos'?a? (?:significa|vuol dire|dice)\b.{0,30}[«\"'“].*\b(?:the|a|leg|you|is|of|le|la vie|der|das|ich|el|que)\b"),
    (TRADUZIONE, 6, rf"\b(?:e|e' |e'|ragazz\w|client\w|amic\w|collega|cap[oa]|turist\w)\s*{_LINGUE}.{{0,40}}\bcome (?:gli|le|lo|glielo)\b"),
    (TRADUZIONE, 4, rf"^(?:e |ed |ora |adesso |ok |anche )*(?:in|en)\s+{_LINGUE}\s*\??$"),
    (TRADUZIONE, 6, r"\bscritt[ae] (?:cines|giappon|arab|russ|ingles|tedesc|frances|spagnol|corean)\w+"),
    (TRADUZIONE, 5, r"\b(?:cosa|che) (?:significa|vuol dire|c'e scritto)\b.*[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\u0600-\u06ff\u0400-\u04ff]"),
    # --- riassunto
    (RIASSUNTO, 8, r"\b(?:riassum\w+|riassunt\w+|sintetizz\w+|sintesi|tl;?dr|summar\w+|resum\w+|zusammenfass\w+|fasse\b.{0,60}\bzusammen)\b"),
    (RIASSUNTO, 7, r"\b(?:punti (?:principali|chiave|salienti|importanti)|concetti (?:chiave|principali)|il succo|nocciolo|l'essenziale|in sintesi|parole povere cosa dice|main points|key points)\b"),
    (RIASSUNTO, 6, r"\b(?:di (?:che|cosa) (?:parla|si tratta|tratta)|(?:che )?cosa (?:dice|vuole|mi (?:sta )?chied\w+|c'?e (?:scritto|dentro)|vuol dire tutto)|cosa vuole (?:da me|sapere))\b"),
    (RIASSUNTO, 5, r"\b(?:condens\w+|estra(?:i|rre|ggi)\w*|in (?:due|poche|tre|una|2|3) (?:righe|parole|frasi?|riga|frase)|non ho (?:tempo|voglia) di legger\w+|troppo lungo|lunghissim\w)\b"),
    (RIASSUNTO, 3, r"\b(?:quest[oa]|il|la|l'|i|le|gli|dell[ao']?) ?(?:articol\w+|document\w+|pdf|allegat\w+|verbal\w+|contratt\w+|capitol\w+|email|mail|circolare|sentenza|relazione|appunti|paper|libro)\b"),
    # --- codice
    (CODICE, 8, r"(?<![\w+#])(?:python|javascript|typescript|java|c\+\+|c#|html|css|sql|json|xml|regex|github|git|debug|endpoint|php|"
                r"bash|powershell|docker(?:file)?|kubernetes|react|vue|angular|node(?:\.?js)?|django|flask|fastapi|laravel|spring|"
                r"kotlin|swift|rust|golang|ruby|matlab|arduino|raspberry|linux|ubuntu|npm|pip|api rest|rest api|backend|frontend|"
                r"wordpress|functions\.php|htaccess|vba|macro (?:di )?excel|apps? script|selenium|pandas|numpy|tensorflow|"
                r"stack ?trace|traceback|localhost|webhook|cron(?:tab|job)?)(?![\w+#])"),
    (CODICE, 7, r"\b(?:formula|formule|funzione) (?:di |su |in |per )?(?:excel|google sheets|fogli google|sheets)\b|\b(?:excel|sheets)\b.{0,30}\bformul[ae]\b|\bcerca\.?vert\b|#(?:valore|rif|nome|n/d|div/0)\b"),
    (CODICE, 7, r"\b\w*(?:Error|Exception)\b|\b(?:segmentation fault|null ?pointer|undefined|syntax error|errore di sintassi|indentation|"
                r"(?:errore|error) (?:404|500|502|503|403)|loop infinito|ciclo (?:for|while)|for i in|while ?\(|console\.log|print\()"),
    (CODICE, 6, r"\b(?:uno?|lo|il|mio|questo) (?:script|algoritmo|bot|plugin|componente|programma (?:in|che))\b|\b(?:script|codice) (?:che|per|di|in)\b|\bfile \.?\w*\.(?:py|js|ts|php|java|c|cpp|cs|html|css|sh|bat|json|sql)\b|\.(?:py|js|ts|php|java|cpp|cs|sh|bat)\b"),
    (CODICE, 5, r"\b(?:funzione ricorsiva|variabil[ei] (?:globale|locale|d'ambiente)|array|stringa|stringhe|query|database|debugg\w+|"
                r"compila(?:re|tore|zione)|refactor\w*|programmare|programmazione|sviluppator\w+|deploy|repository|repo|commit|merge|"
                r"sito web|pagina web|landing page|app (?:in|con) )\b"),
    (CODICE, 5, r"\b(?:crea\w*|fammi|fai|voglio fare|costrui\w+|svilupp\w+|program\w+|write|build|make)\b.{0,25}\b(?:sito|app|applicazione|gioco|videogioco|bot|website|game|function|script)\b"),
    # --- azione: cose da fare davvero, con gli strumenti di Jack
    (AZIONE, 9, r"\b(?:ricordami|ricordamel\w+|ricordarmi|avvis(?:ami|armi)|avvert(?:imi|irmi)|svegli(?:ami|armi)|promemoria|remind me|reminder|recuerdame|avisame|rappelle[- ]moi|erinner\w+ mich)\b"),
    (AZIONE, 8, r"\b(?:timer|sveglia (?:per|alle|tra|fra)|una sveglia|set (?:an? )?(?:alarm|timer)|alarma|wecker|(?:tra|fra) \d+ (?:minuti|ore|min|h)\b.{0,40}(?:avvis|ricord|svegli))\b"),
    (AZIONE, 8, rf"\b(?:apri|aprimi|aprire|chiudi|chiudimi|avvia|lancia|spegni|spegnimi|riavvia|blocca|sblocca|accendi|alza|abbassa|metti (?:in pausa|play|al massimo|muto)|ferma|installa|disinstalla|scarica(?:mi)?|open|close|launch|abre|cierra|ouvre|offne)\b.{{0,40}}\b{_PROGRAMMI}\b"),
    (AZIONE, 7, r"\b(?:alza|abbassa|metti)\b.{0,20}\b(?:volume|luminosita|audio|schermo)\b|\bvolume (?:al|a) \w+"),
    (AZIONE, 8, r"\b(?:manda|mandagli|mandale|invia|inviagli|inviale|spedisci|inoltra|send|envia|envoie|(?:puoi|potresti|riesci a|devi) (?:mandare|inviare|inoltrare))\b.{0,50}\b(?:a|ad|al|alla|allo|ai|to)\s+\w+|\b(?:manda|invia|inoltra)(?:gli|le|lo|la|glielo|gliela)\b"),
    (AZIONE, 8, r"\b(?:avvisa|avverti|chiama|telefona a|rispondi a|scrivi a|scrivi su whatsapp|di' a|dillo a|di a)\b.{0,60}\b(?:whatsapp|telegram|sms|che (?:arrivo|stasera|domani|non|sono|ci|faccio|ritardo|torno|vengo))\b"),
    (AZIONE, 8, rf"\b(?:crea\w*|genera\w*|fammi|fai|mi fai|disegna\w*|voglio|prepara\w*|make|create|draw|generate|crea|dibuja|dessine|zeichne|fais)\b.{{0,30}}\b{_FOTO_E_FILE}\b"),
    (AZIONE, 9, r"\b(?:disegnami|disegna|draw me|dibujame|dessine[- ]moi)\b"),
    (AZIONE, 8, r"\b(?:cancell\w+|elimin\w+|svuot\w+|archivi\w+|delete|borra|supprime)\b.{0,40}\b(?:chat|conversazion\w+|messagg\w+|promemoria|event[oi]|file|appuntament\w+|note|nota|cronologia|sveglia|timer|foto|mail|email|cartella|tutto)\b"),
    (AZIONE, 8, r"\b(?:metti|aggiungi|segna|salva|inserisci|sposta|annota|prenota|add|schedule|put)\w*\b.{0,45}\b(?:calendario|agenda|lista|promemoria|appuntament\w+|note|memoria|registro|diario|calendar|list|spesa|riunione|evento)\b"),
    (AZIONE, 6, r"^(?:jack[, ]+)?(?:metti|fai partire|riproduci|play|suona|pon)\b.{0,40}\b(?:musica|canzone|playlist|radio|video|music|song|spotify)\b"),
    (AZIONE, 6, r"\b(?:ricordati che|ricorda che|tieni a mente|segnati|memorizza|dimentica(?:ti)? (?:che|di quello)|remember that)\b"),
    # --- testo da scrivere
    (TESTO, 8, rf"\b(?:scriv(?:i|imi|ere|imelo|imela|ete|igli|ile)|riscriv\w+|compon\w+|redig\w+|prepara\w*|butta(?:mi)? giu|write|rewrite|draft|escribe\w*|redacta|ecri[st]|redige|schreib\w*)\b.{{0,60}}\b{_COSE_DA_SCRIVERE}\b"),
    (TESTO, 8, r"\b(?:riscriv\w+|riformul\w+|parafras\w+|correggi\w*|correggere|correzione|rendi(?:la|lo|mela|melo|mi)?\b.{0,25}\b(?:piu|meno)|accorcia\w*|allunga\w*|migliora\w*|sistema(?:mi)? (?:questo|questa|il|la) (?:testo|frase|mail|messaggio)|rephrase|reword|proofread|corrige|corriger?|korrigier\w*)\b"),
    (TESTO, 7, r"\b(?:cosa|che) (?:gli|le|gli|ti|vi)? ?(?:rispond\w+|scriv\w+|posso (?:rispondere|scrivere))\b|\bcome (?:gli |le |lo |la |glielo |gliela )?(?:rispond\w+|scriv(?:o|ere)|dico gentilmente|glielo dico|lo dico|posso (?:dire|dirlo|dirgli|dirle|rispondere|scrivere))\b"),
    (TESTO, 9, r"\bqualcosa da (?:mandare|scrivere|dire|leggere|postare|pubblicare)\b"),
    (TESTO, 7, r"\b(?:aiutami a (?:scriver\w+|risponder\w+|dir\w+)|aiuto a scrivere|parole giuste|due righe|qualche riga|mi serve (?:il|un|una|qualcosa da) (?:messaggio|testo|frase|mandare|scrivere|dire|mail|email|lettera|discorso))\b"),
    (TESTO, 6, rf"^(?:un[ao']? |una |delle |dei |qualche |mi serve (?:un[ao']? )?|vorrei (?:un[ao']? )?|voglio (?:un[ao']? )?|fammi (?:un[ao']? )?|mi fai (?:un[ao']? )?|crea(?:mi)? (?:un[ao']? )?|inventa(?:mi)? (?:un[ao']? )?|a |an )?(?:bell[ao] |breve |piccol[ao] |short |simpatic[ao] )*{_COSE_DA_SCRIVERE}\b"),
    (TESTO, 6, r"\b(?:frase|testo|messaggio|biglietto|parole|discorso|caption|didascalia|dedica|bio) (?:di |per |da |of |for )"),
    # --- conti
    (CONTI, 7, r"\b(?:quanto (?:fa|fanno|viene|vengono|pago|spendo|risparmio|resta|rimane|guadagno|e il \d)|calcol\w+|quanti (?:giorni|minuti|km|euro|litri|anni|mesi|giri|metri) (?:passano|mancano|ci sono|fa\w*|sono|servono|ho|devo)|how much is \d|cuanto es|combien font|wie viel ist)\b"),
    (CONTI, 6, r"\b(?:radice (?:quadrata|cubica|di)|equazion\w+|risolvi|percentual\w+|mcm|mcd|minimo comune|massimo comun|media (?:di|tra|aritmetica|ponderata)|moltiplic\w+|divid[iao]\w*|divis[oi] (?:in|per|tra)|somma(?:mi|re)?|sottra\w+|al (?:quadrato|cubo)|elevato|frazion\w+|derivat[ae]|integral[ei]|logaritm\w+|seno|coseno|teorema di pitagora|perimetro|area (?:di|del)|circonferenza|volume (?:di|del)|probabilita (?:di|che))\b"),
    (CONTI, 6, r"\b(?:a testa|quante rate|quanti a testa|in quanto tempo|a che ora (?:arriv\w+|mi svegl\w+|devo (?:partire|uscire|svegliarmi)|parto|finisc\w+)|quanto ci (?:mett\w+|vuole)|di quanto (?:e|sono|aument\w+|scend\w+|sal\w+)|convert(?:i|imi|ire)|quant[ie] .{2,30} (?:mi )?(?:restano|rimangono|ho in tutto|servono))\b"),
    (CONTI, 5, r"\b(?:indovinell\w+|rompicapo|enigma|logic[ao]\b.{0,20}\b(?:problema|quesito)|problema di (?:matematica|geometria|fisica|logica)|trabocchetto)\b"),
    # --- decisione
    (DECISIONE, 8, r"\b(?:(?:mi|ci|ti|gli|le|vi)? ?convien\w+|conveniente|vale la pena|ne vale|pro e contro|vantaggi e svantaggi|should i|is it (?:better|worth)|worth it|me conviene|vale la pena|vaut[- ]il|lohnt es sich|soll ich|pros and cons)\b"),
    (DECISIONE, 7, r"\b(?:cosa (?:scelgo|scegliere|sceglieresti|faresti|prendo|compro|mi consigli)|quale (?:scelgo|scegliere|mi consigli|compro|prendo|prendere|comprare|e meglio|dei due|delle due)|chi (?:scelgo|dei due)|which (?:one|is better)|non so (?:se|quale|cosa scegliere)|indecis\w+|dubbio tra|sono (?:in dubbio|combattut\w))\b"),
    (DECISIONE, 7, r"\b(?:faccio bene|faccio male|farei bene|dovrei|e giusto (?:che|se)|sto pensando di|pensavo di|vorrei (?:lasciare|mollare|cambiare|licenziarmi)|che (?:dici|ne pensi|ne dici|faresti)|secondo te|tu che faresti|cosa ne pensi)\b"),
    (DECISIONE, 6, r"^(?:e |ma )?(?:meglio|better|mejor|lieber|mieux)\b|\b(?:e|sia|sarebbe) meglio\b|\bmeglio .{2,60} o (?:un[ao']? |il |la |le |i |a |da )?\w+"),
    (DECISIONE, 5, r"^(?:un[ao']? |il |la |l'|i |le |gli )?[\w' ]{2,30}\s(?:o|oppure|vs\.?|or|oder|ou)\s(?:un[ao']? |il |la |l'|i |le |gli )?[\w' ]{2,40}\??$"),
    (DECISIONE, 6, r"^[\w\' ]{2,25} o [\w\' ]{2,25}, |\bdove (?:andrei|andresti|conviene|vado a vivere)\b"),
    (DECISIONE, 4, r"\b(?:vado .{2,40} o (?:resto|vado|sto)|(?:prendo|compro|scelgo|faccio) .{2,40} o )\b"),
    # --- idee
    (IDEE, 7, r"\b(?:idee|ideas?|idees|ideen|ispirazion\w+|spunti|suggerimenti|proposte|brainstorm\w*|consigliami (?:un|una|dei|delle|qualche|un po))\b"),
    (IDEE, 7, r"\b(?:nom[ei] (?:per|da dare|di|originali|carini)|un nome|titol[oi] (?:per|di)|itinerari\w*|itinerary|cosa (?:vedere|visitare|regalo|regalare|regalarle|regalargli|cucino|cucinare|preparo|fare (?:a|nel|questo|stasera|domenica|sabato|con)|faccio (?:nel|questo|stasera|domenica|sabato|domani)|porto (?:a|per)|mi metto|indosso)|what (?:should i|can i|to) (?:do|cook|see|buy|get|wear|visit)|que (?:hacer|regalar|ver)|quoi faire)\b"),
    (IDEE, 7, r"\b(?:regal[oi] (?:per|a|di)|scheda (?:palestra|di allenamento|allenamento)|programma (?:di allenamento|palestra|di studio|settimanale)|piano (?:alimentare|di studio|settimanale|di allenamento)|allenament[oi]|menu (?:di|per|settimanale|natalizio)|tema (?:per (?:il|la|una|un)|della) (?:mio |mia )?(?:festa|compleanno|matrimonio)|serata (?:tra|con|romantica|a casa)|weekend (?:a|in|al|fuori)|viaggio (?:a|in|di|per)|vacanz\w+ (?:a|in|con)|gita)\b"),
    (IDEE, 6, r"\b(?:ho|abbiamo|sono|siamo)\b.{0,12}\b(?:due|tre|quattro|cinque|un|una|\d+)\s*(?:giorn\w+|settiman\w+|weekend|ore)\s+(?:a|in|per)\s+\w+|\bnon (?:so|ho idea di) cosa (?:fare|regalar\w+|cucinare|mettermi|preparare)\b|\bcosa (?:potrei|possiamo|posso|potremmo) (?:fare|cucinare|regalar\w+|organizzare|visitare)\b"),
    (IDEE, 5, r"\bcosa faccio\b.{0,60}\b(?:domenica|sabato|weekend|stasera|pomeriggio|domani|piove|freddo|bambini|sono a)\b"),
    # --- delicato: salute, legge, tasse e soldi
    (DELICATO, 7, r"\b(?:mal di (?:testa|pancia|gola|schiena|denti|stomaco|orecchi\w*)|dolor[ei] (?:al|alla|allo|ai|alle|forte|petto|quando)|mi fa male|mi fanno male|ho la febbre|febbre|vomit\w+|nausea|diarrea|tosse|sintom\w+|pressione (?:alta|bassa)|svenut\w+|tachicardia|palpitazion\w+|allergi\w+|eruzione|sfogo cutaneo|infezion\w+|frattur\w+|ustion\w+|incinta|gravidanza|ciclo in ritardo|mestruazion\w+|diabet\w+|colesterolo|glicemia|esami del sangue|analisi del sangue|tumor\w+|cancro|ictus|infarto|chest pain|headache|fever|fiebre|dolor de|fievre|kopfschmerzen)\b"),
    (DELICATO, 7, r"\b(?:dosagg\w+|dose|posologia|tachipirina|paracetamol\w*|ibuprofene|oki|moment|aspirina|antibiotic\w+ (?:per|dopo|con|e alcol)|augmentin|cortisone|tavor|xanax|lexotan|antidepressiv\w+|psicofarmac\w+|farmac[oi]|medicin\w+|pastigli\w+|pillol\w+|compress\w+|vaccin\w+|effetti collaterali|ricetta medica|integrator\w+)\b"),
    (DELICATO, 6, r"\b(?:depress\w+|attacch\w+ di panico|panico|ansia|insonnia|autolesion\w+|suicid\w+|farla finita|non voglio piu vivere|anoressi\w+|bulimi\w+|dipendenz\w+|sempre triste|triste da|non ho (?:piu )?voglia di (?:fare )?(?:niente|nulla|vivere))\b"),
    (DELICATO, 7, r"\b(?:licenzi\w+|dimission\w+|dimetter\w+|preavviso|malattia (?:inps|lavoro)|mobbing|straordinar\w+|busta paga|tfr|contratto (?:a|di|d')|contributi|disoccupazione|naspi|cassa integrazione|ferie non|legge 104|infortunio|maternita|fired|overtime|despedir\w*|licenciement|kundigung|gekundigt)\b"),
    (DELICATO, 7, r"\b(?:affitt[oi] (?:in nero|non|arretrat)|padrone di casa|proprietari[oa] (?:di casa|dell)|inquilin\w+|caparra|sfratt\w+|locazione|condomin\w+|multa|verbale|autovelox|ricorso|avvocat\w+|denunci\w+|querel\w+|tribunale|giudice|causa (?:civile|legale)|separazione|divorzi\w+|alimenti|affidamento|eredita|testamento|successione|legittima|notai\w+|preliminare|rogito|usucapione|recesso|garanzia legale|truffa\w*|truffat\w+|legale|illegale|e reato|landlord|proprietaire|loyer|vermieter|alquiler|casero)\b"),
    (DELICATO, 7, r"\b(?:tasse|tassa|irpef|iva (?:agevolata|al|per)|imu|tari|730|modello unico|dichiarazione dei redditi|detra\w+|deduc\w+|deduzion\w+|bonus|isee|partita iva|forfettari\w+|agenzia delle entrate|cartella esattoriale|equitalia|inps|pensione|fondo pensione|mutu[oi]|prestit\w+|finanziament\w+|debit[oi]|pignorament\w+|investi\w+|azioni (?:da|su|in)|btp|etf|risparmi|assicurazion\w+|surroga|tasso (?:fisso|variabile)|taxes|impuestos|impots|steuer\w*)\b"),
    # --- attualita: cose di adesso, da cercare
    (ATTUALITA, 7, r"\b(?:notizi\w+|news|noticias|nouvelles|nachrichten|ultim'ora|cosa (?:e successo|succede|si dice)|meteo|che tempo fa|previsioni|piov\w+|nevic\w+|weather|tiempo hace|wetter|meteo|temperatur\w+ (?:di |a )?(?:oggi|domani|adesso)|scioper\w+|traffico|incidente)\b"),
    (ATTUALITA, 7, r"\b(?:chi (?:ha|sta) (?:vint\w+|vincendo)|classifica|campionato|serie a|champions|risultat\w+ (?:di|del|della|partita)|partit[ae] (?:di|del|della|dell'|oggi|stasera|ieri)|(?:quanto|come) (?:ha fatto|e finita|sta)|gran premio|formula 1|sanremo|elezioni|sondagg\w+|governo|decreto|ministr\w+|presidente (?:attuale|del consiglio))\b"),
    (ATTUALITA, 7, r"\b(?:prezz[oi] (?:del|della|dell'|di|attuale|oggi)|quanto (?:costa|costano|vale|valgono|sta)|quotazion\w+|bitcoin|cambio (?:euro|dollaro)|euro dollaro|borsa oggi|benzina oggi|prix d[ue]|precio d\w+|price of)\b"),
    (ATTUALITA, 7, r"\b(?:orar[io]\b|a che ora (?:apr\w+|chiud\w+|tramonta|sorge|gioca|inizia|c'e|e la|parte il|passa)|e apert\w+|aperti (?:oggi|domani|a)|quando (?:esce|escono|gioca\w*|inizia|c'e|e la|sara)|in tv|al cinema|stasera in|programma di stasera|concert\w+ (?:di|a|in)|event[oi] (?:a|di|oggi|questo)|ultim[oa] (?:modello|versione|film|album|stagione|iphone|uscit\w)|nuov[oa] (?:film|album|stagione|iphone|legge|decreto|modello) )"),
    (ATTUALITA, 3, r"\b(?:oggi|stasera|adesso|in questo momento|ieri|ieri sera|domani|questo weekend|questa settimana|quest'anno|di recente|recentement\w|attual\w+|202[5-9]|today|tonight|right now|hoy|aujourd'hui|heute|cercami|cerca (?:su|online|in rete|sul web))\b"),
    # --- procedura
    (PROCEDURA, 6, r"\b(?:ricett[ae]|passo (?:passo|per passo)|istruzioni (?:per|su)|guida (?:per|su|a)|tutorial|procedimento|how (?:do|can|to|should) (?:i|you|we)?|como (?:hago|puedo|se hace|cambio|instalo)|comment (?:faire|puis|je|installer|changer)|wie (?:kann|mache|macht|installiere))\b"),
    (PROCEDURA, 6, r"\bcome (?:si )?(?:fa(?:ccio|re|nno)?|posso|devo|installo|cambi[ao]|cambiare|impost[ao]|attiv[ao]|disattiv[ao]|colleg[ao]|connett[oe]|pulisc[oe]|togl(?:o|ie)|toglier\w+|lav[ao]|cucin[ao]|prepar[ao]|mont[ao]|smont[ao]|ripar[ao]|aggiust[ao]|stamp[ao]|stir[ao]|rinnov[ao]|richied[oe]|cre[ao]|recuper[ao]|elimin[ao]|cancell[ao]|configur[ao]|aggiorn[ao]|scaric[ao]|trasferisc[oe]|spost[ao]|salv[ao]|liber[ao]|pag[ao]|disdic[oe]|piant[ao]|cur[ao] (?:la|il|le|una) piant\w+|pot[ao]|us[ao]|utilizz[ao]|sblocc[ao]|resett[ao]|ripristin[ao]|misur[ao]|append[oe]|verniciar\w+|dipinger\w+)\b"),
    (PROCEDURA, 5, r"\b(?:gocciola|perde acqua|si e (?:rott\w|bloccat\w|staccat\w|spent\w)|non (?:si accende|parte|scarica|funziona|stampa|carica|va)|macchia (?:di|da)|intasat\w|muore sempre|bruciat\w|che faccio|cosa devo fare per|come lo salvo)\b"),
    # --- chiacchiera
    (CHIACCHIERA, 9, r"^(?:ciao|ehi|hey|hei|salve|buongiorno|buonasera|buonanotte|buon pomeriggio|grazie(?: mille| tante| di tutto)?|ok(?:ay)?|va bene|perfetto|ottimo|bene|si|no|capito|chiaro|figurati|prego|scusa|hola|hello|hi|bonjour|salut|hallo|gracias|merci|thanks?(?: you)?|danke|ahah\w*|haha\w*|lol|wow|a (?:dopo|domani|presto)|notte)(?:[ ,!.?]+(?:jack|ciao|grazie|mille|ok|bello|caro|amico|capito|a (?:dopo|domani|presto)|que tal|come (?:va|stai|state|butta)|tutto bene|haha\w*|there|you))*[ !?.]*$"),
    (CHIACCHIERA, 7, r"\b(?:come (?:va|stai|state|butta|te la passi)|tutto bene\?|que tal|how are you|ca va|wie geht|cosa fai (?:di bello)?\??$|che fai\??$|mi annoio|parliamo|chiacchier\w+|fammi compagnia|mi fai compagnia|compagnia mentre|ti racconto|ti devo raccontare|indovina cosa|dormi mai|dormito bene|sei (?:simpatic\w|brav\w|un robot|umano|reale|intelligente|stupid\w|carin\w|il migliore)|ti voglio bene|ti amo|mi manchi|ti piace|qual e il tuo|sei felice|hai (?:sentimenti|amici|sonno|fame)|raccontami (?:qualcosa|una barzelletta)|barzelletta|joke|battuta)\b"),
    (CHIACCHIERA, 6, r"\b(?:che giornata|giornataccia|sono (?:stanc\w+|triste|felice|content\w|arrabbiat\w|giu|a pezzi|esaust\w|nervos\w|sol[oa]\b|distrutt\w|emozionat\w)|mi sento (?:un po |cosi |molto |tanto )?(?:sol\w|giu|triste|strano|strana|meglio|male|vuot\w|inutile)|un po giu|non ne posso piu|uff+|che noia|che palle|ho litigato|mi ha lasciat\w|mi ha fatto (?:arrabbiare|ridere|piangere)|oggi (?:e andata|ho|il mio|mi|non)|evviva|ce l'ho fatta|ho passato l'esame)\b"),
    # --- domanda
    (DOMANDA, 4, r"\b(?:cos'?e|cosa (?:e|sono)|chi (?:e|era|erano|sono|ha (?:inventat\w+|scritt\w+|scopert\w+|fondat\w+|dipint\w+))|perche|come mai|come funzion\w+|spiega\w*|cosa significa|che (?:significa|vuol dire|differenza)|differenz\w+ (?:tra|fra)|capitale (?:di|del|della|dell')|quando (?:e|sono) (?:nat\w|mort\w|stat\w|iniziat\w|finit\w)|dove si trova|quant[oaie] (?:e grande|e alt\w|e lontan\w|dista|pesa|dura|vive|ci sono)|e vero che|esist\w+|storia (?:di|del|della)|what is|who is|why|porque|por que|que es|pourquoi|qu'est|warum|was ist|wer war)\b"),
]
_PRECEDENZA = (TRADUZIONE, CODICE, RIASSUNTO, AZIONE, TESTO, CONTI, DELICATO, DECISIONE, IDEE, ATTUALITA, PROCEDURA,
               CHIACCHIERA, DOMANDA)
_REGOLE = [(c, p, re.compile(r)) for c, p, r in _REGOLE_TESTO]
# Sui testi originali (con maiuscole e segni): il codice incollato e i messaggi di errore.
_RE_CODICE_GREZZO = re.compile(
    r"```|</?[a-z]+[^<>\n]*>|\b(?:def|function|class|public|const|let|var)\s+\w+\s*[(={:]|\bSELECT\b.+\bFROM\b|=>|;\s*$|"
    r"\bfor \w+ in \w+|\bprint\(|\bimport \w+|\b[A-Z]\w+(?:Error|Exception)\b", re.M | re.S)
_RE_CIFRE = re.compile(r"\d")
_RE_SALUTO = next(r for c, p, r in _REGOLE if c == CHIACCHIERA and p == 9)
_RE_CALCOLO = re.compile(r"\d\s*(?:[-+*/^x×÷:%]|per|piu|meno|diviso)\s*\d|\d\s*%|%\s*(?:di|su|de|of)\s*\d|=\s*\d", re.I)

# Un seguito della richiesta di prima («rendila piu' corta», «continua», «e se fossero 7?»): il campo resta quello.
_RE_SEGUITO = re.compile(
    r"^(?:e|ed|ma|pero|anzi|invece|quindi|allora|ok(?:ay)?|si|no|perfetto|bene|grazie|and|but|y|et|und|aber|pero)\b[ ,!.]|"
    r"^(?:continua|vai avanti|avanti|prosegui|ancora|di piu|piu \w+|meno \w+|senza \w+|con \w+|anche|altr[ie]|un altr[oa]|un'altra|"
    r"dammene|dimmene|fammene|aggiung\w+|togli\w*|cambia\w*|sostituisci\w*|riprova|rifa\w*|rifai|fallo|falla|falli|falle|"
    r"rendi(?:l[oaie]|mel[oaie])\b|accorcia\w*|allunga\w*|usa |metti(?:l[oa]|ci)\b|spiega(?:mi)? meglio|spiegami (?:cosa|il|la|perche)|"
    r"non (?:ho|mi piace|va bene|funziona|capisco|ho capito)|siamo in|ho corretto|mi da (?:ancora )?errore|puoi (?:rif|spieg|farl|render|"
    r"aggiung|togli|accorci)\w*|perche|in che senso|cioe|tipo|esempio|un esempio|more|shorter|again|continue)\b|"
    r"\b(?:rifar(?:lo|la)|renderl[oa]|il (?:primo|secondo|terzo|quarto|punto \d)|la (?:prima|seconda|terza|riga \d+)|quell[oa] (?:di prima|"
    r"sopra)|come prima|di prima|quest'ultim[oa]|non funziona (?:ancora|lo stesso)|alternativ\w+)\b")
# Seguiti che riguardano per forza la risposta di prima, anche se dentro c'e' la parola di un altro campo.
_RE_SEGUITO_CERTO = re.compile(
    r"^(?:ok |si |e |ma |perfetto |bene |grazie |no )*(?:continua|prosegui|vai avanti|rendi(?:l[oaie]|mel[oaie])|accorcia(?:l[oa]|mel[oa])?|"
    r"allunga(?:l[oa])?|riscrivi(?:l[oa]|mel[oa])|piu (?:cort[oa]|lung[oa]|semplice|formale|breve|dettagliat[oa]|gentile|romantic[oa]|"
    r"simpatic[oa])|rifall[oa]|spiega(?:mi)? meglio|aggiungi (?:un|una|il|la|i|le|dei|anche)|togli\w* |fall[oa] )\b|"
    r"\b(?:la riga \d+|il (?:primo|secondo|terzo|quarto) (?:punto|passo|passaggio|paragrafo)|non funziona ancora)\b")

_RE_SPIEGA = re.compile(r"\b(?:spiega\w*|perche|in che senso|cioe|approfondi\w*|dimmi di piu|come mai|che (?:vuol dire|significa)|explain|why)\b")


def _punti(messaggio: str) -> tuple[dict[str, int], str, str]:
    richiesta, incollato = _dividi(messaggio)
    r = _piatto(richiesta)
    punti: dict[str, int] = {}
    for c, p, regola in _REGOLE:
        if regola.search(r):
            # Due regole dello stesso campo si rinforzano, ma la seconda conta meta': dieci parole vaghe non battono un verbo.
            punti[c] = max(punti.get(c, 0), p) + (min(punti.get(c, 0), p) + 1) // 2 if c in punti else p
    if _RE_CODICE_GREZZO.search(richiesta) or "```" in incollato:
        punti[CODICE] = punti.get(CODICE, 0) + 6
    elif incollato and len(_RE_CODICE_GREZZO.findall(incollato)) >= 2:
        punti[CODICE] = punti.get(CODICE, 0) + 6
    if _RE_CALCOLO.search(r) and len(r) < 200:
        punti[CONTI] = punti.get(CONTI, 0) + 5
    elif len(re.findall(r"\d+(?:[.,]\d+)?", r)) >= 3 and re.search(r"\bquant|\bquando\b|\bche ora\b", r):
        punti[CONTI] = punti.get(CONTI, 0) + 4
    if incollato:
        # Un testo incollato con una richiesta che non dice altro («cos'e' questa roba?», «leggi») e' da riassumere.
        punti[RIASSUNTO] = punti.get(RIASSUNTO, 0) + 4
        for c in (ATTUALITA, IDEE, PROCEDURA, DOMANDA, CHIACCHIERA):  # parole del testo finite nella richiesta
            if c in punti:
                punti[c] = punti[c] // 2
    return punti, r, incollato


# ------------------------------------------------------------------------------------------------ gli esempi
# Le regole conoscono le parole scritte qui sopra; la gente ne usa altre. Due piccoli modelli imparati dagli esempi
# (scripts/campi/esempi.txt, si rifanno con scripts/campi/allena.py) coprono il resto:
# - «parole»: i pezzi di parola del messaggio, qui sul server, meno di un millesimo di secondo;
# - «significato»: il vettore di significato del messaggio (memoria_semantica: lo stesso che serve a ritrovare le chat
#   passate, quindi di solito c'e' gia'). Capisce anche le altre lingue. Se non arriva in tempo si fa senza.
# Misurato su 195 messaggi scritti da altri e mai usati per insegnare: solo regole 73%, con le parole 91%, col
# significato 96%.
_FILE_PESI = Path(__file__).with_name("campi_pesi.json")
_PESO_REGOLE_PAROLE, _PESO_REGOLE_SIGNIFICATO = 0.6, 0.45  # scelti su esempi tenuti fuori, non sulla prova finale


@lru_cache(maxsize=1)
def _pesi() -> dict:
    """I pesi dei due modelli ({} se il file manca o e' rovinato: restano le regole)."""
    try:
        dati = json.loads(_FILE_PESI.read_text(encoding="utf-8"))
        fuori = {}
        for nome in ("parole", "significato"):
            m, quanti = dati[nome], len(CAMPI)
            numeri = array("b", base64.b64decode(m["pesi"]))
            if dati["campi"] != list(CAMPI) or len(numeri) != quanti * m["dim"] or len(m["scala"]) != quanti:
                raise ValueError(f"pesi di «{nome}» non validi")
            righe = [[x * m["scala"][i] for x in numeri[i * m["dim"]:(i + 1) * m["dim"]]] for i in range(quanti)]
            fuori[nome] = {"dim": m["dim"], "base": m["base"], "righe": [array("f", r) for r in righe]}
        return fuori
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"[campi] pesi non letti, uso solo le regole: {exc!r}", file=sys.stderr)
        return {}


def pezzi(messaggio: str) -> dict[str, float]:
    """Le tracce lasciate dal messaggio: parole, coppie di parole, pezzi di 3-5 lettere, come comincia."""
    richiesta, incollato = _dividi(messaggio)
    r = re.sub(r"\d", "0", _piatto(richiesta)[:300])
    parole = re.findall(r"[^\W_]+|[?!%€$:]", r)
    fuori: dict[str, float] = {}

    def segna(chiave: str, peso: float) -> None:
        fuori[chiave] = fuori.get(chiave, 0.0) + peso
    for a in parole:
        segna("w " + a, 1.5)
    for a, b in zip(parole, parole[1:]):
        segna(f"b {a} {b}", 1.0)
    fila = " " + " ".join(parole) + " "
    for n in (3, 4, 5):
        for i in range(len(fila) - n + 1):
            segna("c " + fila[i:i + n], 0.35)
    if parole:
        segna("i " + parole[0], 1.5)
        segna("i2 " + " ".join(parole[:2]), 1.5)
    if incollato:
        segna("incollato", 3.0)
    return fuori


def posti(messaggio: str, dim: int) -> dict[int, float]:
    """Le tracce messe in `dim` caselle (vettore lungo 1), come le hanno viste i pesi quando hanno imparato."""
    v: dict[int, float] = {}
    for chiave, peso in pezzi(messaggio).items():
        h = zlib.crc32(chiave.encode())
        v[h % dim] = v.get(h % dim, 0.0) + (peso if h & 0x80000000 else -peso)
    lungo = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {i: x / lungo for i, x in v.items()}


def _logprob(voti: list[float]) -> list[float]:
    massimo = max(voti)
    totale = math.log(sum(math.exp(v - massimo) for v in voti))
    return [v - massimo - totale for v in voti]


def _giudizio(messaggio: str, vettore=None) -> tuple[str, float, int]:
    """(campo, quanto e' probabile da 0 a 1, punti delle regole per quel campo) guardando solo questo messaggio."""
    punti, r, _ = _punti(messaggio)
    pesi = _pesi()
    if not pesi:  # solo regole
        if not punti:
            corto = len(r.split()) <= 3 and "?" not in r and not _RE_CIFRE.search(r)
            return (CHIACCHIERA if corto else DOMANDA), 0.3, 0
        migliore = max(punti.values())
        nome = next(c for c in _PRECEDENZA if punti.get(c, 0) == migliore)
        secondo = max((p for c, p in punti.items() if c != nome), default=0)
        return nome, 0.9 if migliore >= 6 and migliore - secondo >= 2 else 0.6 if migliore >= 4 else 0.4, migliore
    m = pesi.get("significato") if vettore is not None else None
    if m and len(vettore) == m["dim"]:
        voti = [b + sum(map(mul, riga, vettore)) for b, riga in zip(m["base"], m["righe"])]
        peso = _PESO_REGOLE_SIGNIFICATO
    else:
        m, peso = pesi["parole"], _PESO_REGOLE_PAROLE
        v = posti(messaggio, m["dim"])
        voti = [b + sum(riga[i] * x for i, x in v.items()) for b, riga in zip(m["base"], m["righe"])]
    insieme = _logprob([v + peso * punti.get(c, 0) for c, v in zip(CAMPI, _logprob(voti))])
    i = max(range(len(CAMPI)), key=insieme.__getitem__)
    return CAMPI[i], math.exp(insieme[i]), punti.get(CAMPI[i], 0)


def e_un_saluto(messaggio: str) -> bool:
    """Un saluto o un grazie e basta: non serve altro per capirlo."""
    return _RE_SALUTO.search(_piatto((messaggio or "")[:80])) is not None


def testo_per_il_significato(messaggio: str) -> str:
    """Il testo di cui calcolare il vettore: la richiesta con l'inizio del testo incollato (come negli esempi)."""
    richiesta, incollato = _dividi((messaggio or "").strip())
    return " ".join(f"{richiesta} {incollato[:260]}".split())[:800]


def _sicurezza(p: float) -> int:
    return 2 if p >= 0.8 else 1 if p >= 0.5 else 0


def campo(messaggio: str | None, prima: list[str] | tuple[str, ...] | str = (), allegato: bool = False,
          vettore=None) -> tuple[str, int]:
    """Il campo del messaggio e quanto e' sicuro (0, 1, 2). `prima`: i messaggi dell'utente nella stessa chat, dal piu'
    vecchio al piu' recente (bastano gli ultimi): un seguito tiene il campo di quello che continua. `allegato`: c'e' un
    file o un testo allegato (la richiesta corta «di che parla?» e' un riassunto anche senza testo incollato).
    `vettore`: il significato del messaggio, se c'e' (di testo_per_il_significato, vedi memoria_semantica.vettori)."""
    testo = (messaggio or "").strip()
    if not testo:
        return (RIASSUNTO, 1) if allegato else (CHIACCHIERA, 0)
    nome, p, punti = _giudizio(testo, vettore)
    if allegato and nome in (DOMANDA, CHIACCHIERA) and punti < 6:
        nome, p, punti = RIASSUNTO, 0.6, 6
    precedenti = [prima] if isinstance(prima, str) and prima else [x for x in prima if x]
    if not precedenti or len(testo) > 160 or nome == CHIACCHIERA and punti >= 7:
        return nome, _sicurezza(p)
    r = _piatto(testo)
    certo = bool(_RE_SEGUITO_CERTO.search(r))
    if punti >= (9 if certo else 7):
        return nome, _sicurezza(p)  # dice da se' cosa vuole: «traduci», «ricordami», «scrivimi una funzione»
    if certo or _RE_SEGUITO.search(r) or p < 0.8 and len(testo) <= 60 or punti == 0 and len(testo) <= 40:
        di_prima = _del_filo(precedenti)
        if di_prima != CHIACCHIERA or nome == DOMANDA and punti == 0:
            # «Spiegami meglio la seconda» resta nel campo (e alla stessa AI), ma e' una spiegazione: niente modulo del campo.
            return di_prima, 2 if certo and not _RE_SPIEGA.search(r) else 1
    return nome, _sicurezza(p)


def _del_filo(precedenti: list[str]) -> str:
    """Il campo di cui si sta parlando: l'ultimo messaggio dell'utente che lo dice da se' (al massimo 6 indietro)."""
    for testo in reversed(precedenti[-6:]):
        testo = testo.strip()
        nome, p, punti = _giudizio(testo)
        if nome != CHIACCHIERA and (punti >= 4 or p >= 0.6) and not (
                len(testo) <= 160 and punti < 7 and _RE_SEGUITO.search(_piatto(testo[:200]))):
            return nome
    return _giudizio(precedenti[-1].strip())[0]
