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
La misura (tests/test_scelta_ai.py) usa messaggi scritti da chi non ha visto queste regole, corti e lunghi.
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

from . import da_scrivere
from .conti_detti import cifre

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
    t = testo.lower().replace("’", "'").replace("`", "'").replace("´", "'")
    t = re.sub(r"[^\x00-\x7f]+", lambda m: "".join(c for c in unicodedata.normalize("NFD", m[0]) if not unicodedata.combining(c)), t)   # solo dove un accento puo' esserci: di un testo lungo il server sente la differenza (30/12/2026)
    t = _RE_PAROLA_CORTA.sub(lambda m: _ABBREVIAZIONI[m.group(1)], t)
    return re.sub(r"[ \t]+", " ", t).strip()


# Un testo incollato (una mail, un avviso, un articolo) si riconosce da due cose insieme: un confine (due punti, un punto di
# domanda, un a capo, delle virgolette) e un segno che si parla di un testo. Il confine da solo non basta: «siamo in 3: il
# treno costa 29 euro…» e «mio figlio Marco ha la febbre…» finivano tra i riassunti (22/12/2026), perche' anche un nome
# proprio sembrava l'inizio di un testo.
_RE_CONFINE = re.compile(r"[:?\n«\"“]|,\s|\s(?=[A-ZÀ-Þ][a-zà-ÿ]+[ ,])")
_NOMI_DI_TESTI = (r"(?:test[oi]|e-?mail|mail|pec|messagg\w+|sms|articol\w+|lettera|avvis[oi]|comunicazion\w+|circolar\w+|verbal\w+|post|annunci\w*|"
                  r"clausol\w+|contratt\w+|paragraf\w+|pezz[oi]|brano|notizi\w+|roba|cosa|vocale|recension\w+|ricett\w+|frase|frasi|nota|appunti|"
                  r"bigliett\w+|bollett\w+|risposta|documento|regolament\w+|discors\w+|commento)")
# Chi scrive chiede qualcosa su un testo, o dice che gli e' arrivato.
_RE_SU_UN_TESTO = re.compile(
    r"\b(?:(?:lo|la|melo|mela) (?:fai|fate|puoi fare) piu (?:cort|brev|semplic)\w+|estra(?:i|rre|ggi)\w*|riassum\w+|riassunt\w+|sintetizz\w+|sintesi|"
    r"tl;?dr|traduc(?:i|imi|ilo|ila|ete|iamo)\b|tradurmi|tradurre quest\w+|corregg(?:i|imi|ere|ilo|ila)\b|correzione|"
    r"accorci\w+|allunga(?:l[oa]|mel[oa])?\b|riscriv(?:i|imi|ere|ilo|ila)\b|riformul\w+|parafras\w+|semplifica\w*|condens\w+|"
    r"punti (?:principali|chiave|salienti|importanti)|concetti (?:chiave|principali)|il succo|nocciolo|l'essenziale|"
    r"in (?:breve|sintesi|sostanza|due parole|poche parole|poche righe|parole (?:povere|semplici))|^\W*in (?:due|tre|quattro|cinque|sei|dieci|\d{1,3}) (?:righe|frasi|parole)\W*$|troppo lungo|(?:tempo|voglia) di legger\w+|"
    r"di (?:che|cosa) (?:parla|si tratta|tratta)|(?:che )?(?:cosa|cos'|che) ?(?:mi |ci |gli |le )?(?:sta |stanno )?(?:dic(?:e|ono|endo)|vuole|vogliono|chied\w+|intend\w+|c'?e (?:scritto|dentro))|"
    r"(?:quest[oaie]|sto|sta|ste|sti|il seguente|la seguente|codest[oa]) (?:\w+ )?" + _NOMI_DI_TESTI + r"\b|"
    r"(?:legg|guard|corregg|sistem|miglior|spieg|rispond|controll|dimmi|pubblic)\w* (?:\w+ ){0,3}quest[oaie]\b|letto quest[oa]|quest[oa] qui|qui sotto|"
    r"ti (?:copio|incollo|giro|inoltro|mando|allego)|(?:mi|ci|gli|le) (?:ha|hanno|e|sono) (?:appena |gia )?(?:scritt\w|mandat\w|rispost\w|inviat\w|arrivat\w|girat\w|lasciat\w)|"
    r"(?:ho|abbiamo) (?:appena )?(?:ricevut\w|trovat\w (?:quest\w|scritt\w))|cosa (?:gli|le) rispondo|rispondi(?:gli|le)?\b|"
    r"summar\w+|shorten|proofread|rewrite|translat\w+|what (?:does|is) (?:this|it)|in short|resum\w+|tradui\w+|que dice|que dit|"
    r"zusammenfass\w+|ubersetz\w+|was steht|kurz)\b")
# Come comincia un testo scritto da altri.
_RE_DI_ALTRI = re.compile(
    r"^(?:gentil\w+|egregi\w+|spett\w*|car[oaie]\b|ciao\b|buongiorno|buonasera|buon pomeriggio|salve\b|dear\b|hello\b|hi\b|hola\b|bonjour|chers?\b|"
    r"chere|sehr geehrt\w+|liebe\w?\b|oggetto\b|attenzione\b|avviso\b|comunicat\w+|art\.? ?\d|articolo \d|si (?:avvis|comunic|inform|ricord)\w+|"
    r"(?:vi|la|le|ti) (?:informiamo|comunichiamo|ricordiamo|scriviamo|scrivo|avvisiamo))")
# Chi racconta parla di se' («ho», «mio», «siamo») o si rivolge a Jack («tieni conto che…»). Nelle altre lingue solo il
# singolare («we», «nous» e «wir» stanno in tutte le lettere degli uffici) e senza «ma» e «i», che in italiano sono altro.
_RE_DI_SE = re.compile(r"\b(?:io|noi|mi|mio|mia|miei|mie|nostr\w+|ho|abbiamo|sono|siamo|devo|dobbiamo|voglio|vorrei|vorremmo|posso|possiamo|potrei|vado|"
                       r"faccio|sto|stiamo|avevo|ero|tieni (?:conto|presente)|considera|calcola che|conta che|grazie|"
                       r"my|i'(?:m|ve|d|ll)|i (?:am|have|was|need|want|can|live|work|think)|yo|mis|tengo|estoy|soy|quiero|je|j'\w+|mon|mes|"
                       r"ich|mein\w*|mir|mich|meu|minha|estou|tenho|mea|sunt|я|мне|меня|мои|моя|мы|наш\w*|mam|jestem|moj\w*)\b")
# La prima parte presenta il testo e basta, senza dire cosa farne: «il coinquilino mi ha scritto», «ho ricevuto questa mail».
_RE_PRESENTA = re.compile(r"\b(?:scritt\w|mandat\w|rispost\w|risponde|inviat\w|arrivat\w|ricevut\w|girat\w|lasciat\w|dice|diceva|cosi|"
                          r"quest[oaie]|seguente)(?:\s+\w+){0,4}\s*:?$")

# Le frasi in cui si chiede: una domanda, o un comando all'inizio o dopo una virgola («ho il colloquio alle 15, ricordamelo»).
_COMANDI = (r"(?:(?:mi|ci|me lo|me la|me li|me le) (?:fai|fate|dai|dici|scriv|riscriv|aiut|prepar|propon|suggeris|consigli|controll|guard|spieg|cerc|trov|calcol|traduc|"
            r"serv|sistem|corregg|riassum)\w*|puoi|potresti|riesci a|aiutami|dimmi|dicci|fammi|dammi|scriv(?:i|imi|igli|ile)|riscriv(?:i|imi|ila|ilo)|prepara(?:mi)?|segna(?:mi|ti)?|"
            r"ricorda(?:mi|ti|glielo|melo|mela)?|avvisami|avvertimi|svegliami|crea(?:mi)?|cerca(?:mi)?|trova(?:mi)?|calcola(?:mi)?|traduci(?:mi|lo|la)?|correggi(?:mi|lo|la)?|"
            r"metti(?:mi|lo|la|li|le)?|aggiungi(?:mi|lo|la|li|le)?|apri(?:mi)?|chiudi(?:mi)?|manda(?:mi|gli|le|lo|la)?|invia(?:mi|gli|le|lo|la)?|genera(?:mi)?|disegna(?:mi)?|"
            r"spiega(?:mi|melo|mela)?|consigliami|suggerisci(?:mi)?|proponi(?:mi)?|rispondi(?:gli|le)?|inventa(?:mi)?|organizza(?:mi)?|cancella(?:mi|lo|la)?|elimina(?:lo|la)?)")
_RE_CHIEDE = re.compile(
    rf"\?|^(?:(?:e|ma|quindi|allora|poi|ok|senti|ciao|dai|per favore|jack|adesso|ora|intanto)[ ,]+)*(?:{_COMANDI}|vorrei|voglio|devo|dobbiamo|che|cosa|cos'|come|"
    rf"quando|quant[oaie]|quale|quali|qual|chi|dove|perche|posso|conviene|secondo te|meglio)\b|[,;] (?:e |ma |poi |quindi |per favore )*{_COMANDI}\b")


def _parla_di_un_testo(richiesta: str, resto: str, segno: str) -> bool:
    """Quello che segue il confine e' un testo di altri, non il racconto di chi scrive."""
    if _RE_SU_UN_TESTO.search(_piatto(richiesta)):
        return True
    if segno in (",", ""):
        return False
    r = _piatto(resto[:600])
    return _RE_DI_ALTRI.match(r) is not None or resto[:1].isupper() and "?" not in resto and not _RE_DI_SE.search(r)


# Avvisi e lettere ufficiali: nessuno comincia cosi' un messaggio a Jack (con «ciao» invece si').
_RE_UFFICIALE = re.compile(r"^(?:avviso|spett\w*|egregi\w+|gentil[ei] (?:client|signor|genitor|condomin|utent|dottor)\w*|oggetto\b|verbale|comunicat\w+|circolare|"
                           r"si (?:avvis|comunic|inform)\w+|(?:vi|la) (?:informiamo|comunichiamo|ricordiamo|scriviamo|avvisiamo)|art\.? ?\d|articolo \d)")


def _stacca_la_coda(m: str) -> tuple[str, str]:
    """(testo, ultime frasi) quando chi scrive ha aggiunto qualcosa in fondo al testo incollato, sulla stessa riga: dopo aver
    incollato si ricomincia quasi sempre in minuscolo. La coda e' '' se non c'e'."""
    taglio = len(m)
    for c in reversed(list(re.finditer(r"(?<=[.!?…»”\"])\s+|\n+", m))):
        if len(m) - c.end() > 160 or not m[c.end():c.end() + 1].islower():
            break
        taglio = c.end()
    return m[:taglio].strip(" \n«\"“”»"), m[taglio:]


def _richiesta_in_fondo(m: str) -> tuple[str, str] | None:
    """Prima il testo incollato e poi cosa ne vuole chi scrive: «Gentili genitori, … il 22. che vogliono?»."""
    testo, richiesta = _stacca_la_coda(m)
    if not richiesta or len(testo) < 90:
        return None
    r, t = _piatto(richiesta), _piatto(testo)
    if (_RE_UFFICIALE.match(t) or _RE_SU_UN_TESTO.search(r) and (_RE_DI_ALTRI.match(t) or not _RE_DI_SE.search(t))
            or len(testo) >= 150 and testo[:1].isupper() and "?" in richiesta and not _RE_DI_SE.search(t)):
        return richiesta, testo
    return None


def _dividi(messaggio: str) -> tuple[str, str]:
    """(richiesta, testo incollato). L'incollato e' '' se il messaggio e' solo una richiesta."""
    m = messaggio.strip()
    if len(m) > _MASSIMO:
        m = m[:_MASSIMO * 3 // 4] + "\n" + m[-_MASSIMO // 4:]
    if len(m) < 110:
        return m, ""
    taglio, segno = 0, ""
    for c in _RE_CONFINE.finditer(m[:170]):
        inizio, s = c.end(), c.group(0).strip()
        # Una virgola o una maiuscola da sole separano solo se la prima parte e' corta («dimmi cosa c'e' dentro, Secondo…»).
        if s in (",", "") and (c.start() > 60 or not m[inizio:inizio + 1].isupper()):
            continue
        if len(m) - inizio >= 90 and len(m[inizio:].split()) >= 14:
            taglio, segno = c.start() + (1 if s in (":", "?") else 0), s or ("\n" if c.group(0) == "\n" else "")
            if segno not in (",", ""):
                break
    if taglio:
        richiesta, resto = m[:taglio], m[taglio:].strip(" \n:«\"“")
        # Una riga corta in fondo, dopo il testo incollato, e' ancora la richiesta («… / me lo riassumi?»).
        ultima = resto.rsplit("\n", 1)[-1].strip() if "\n" in resto else ""
        if 0 < len(ultima) <= 120 and len(resto) - len(ultima) >= 80:
            richiesta, resto = richiesta + "\n" + ultima, resto[:-len(ultima)].strip()
        if _parla_di_un_testo(richiesta, resto, segno):
            if not ultima and _RE_PRESENTA.search(_piatto(richiesta)):  # «mi ha scritto: … come gli rispondo?»
                testo, coda = _stacca_la_coda(resto)
                if len(testo) >= 40 and _RE_CHIEDE.search(_piatto(coda)):
                    return richiesta + "\n" + coda, testo
            return richiesta, resto
    return _richiesta_in_fondo(m) or (m, "")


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

_MEZZI = r"(?:traghett[oi]|tren[oi]|aere[oi]|vol[oi]|autobus|pullman|corrier[ae]|navett[ae]|aliscaf[oi])"
_IO_SCELGO = (r"(?:aspett|vad|prend|compr|dic|facci|lasci|rest|port|mett|scelg|teng|cambi|accett|rifiut|pag|chiam|scriv|part|rimand|vend|affitt|prov|moll|"
              r"insist|invent|rinunci|torn|st|firm|regal|butt|cerc|chied)o")

_GIA_MANDATA = r"(?!(?: (?!(?:per|perche|che|non|dove|se)\b)\w+){0,4} (?:mandat|inviat|spedit|ricevut|arrivat|scritt)[aoei]\b)"   # «mail al comune mandata ieri»: non e' da scrivere
# «Che gli scrivo?» vuole un testo. «Chi può leggere quello che ti scrivo?», «il messaggio che scrivo non parte» e «il commerciale che risponde al telefono»
# no: li' «che» parla della parola di prima, e Jack rispondeva con una lettera da copiare (24/12/2026).
_CHE_SCRIVO = (r"\bcosa (?:gli|le|ti|vi)? ?(?:rispond\w+|scriv\w+|posso (?:rispondere|scrivere))\b|"
               + "".join(rf"(?<!\b{p} )" for p in ("quello", "quella", "quelli", "quelle", "quel", "cio", "cosa", "cose", "tutto", "tutti", "roba", "messaggio", "messaggi", "parola", "parole",
                                                   "testo", "testi", "frase", "frasi", "mail", "email", "lettera", "lettere", "chat", "nota", "note", "numero", "numeri", "nome", "nomi", "riga", "righe", "codice"))
               + r"\bche (?:gli|le|ti|vi)? ?(?:rispond(?:o|ere|iamo|erl\w+|ergl\w+)|scriv(?:o|ere|iamo|erl\w+|ergl\w+)|posso (?:rispondere|scrivere))\b")
# «Scrivi al corriere: il pacco è arrivato rotto»: senza la parola «messaggio» tornava indietro la sua frase in due punti (24/12/2026).
_SCRIVI_A = (r"^(?:(?:ciao|ehi|jack|ok|dai|per favore|per cortesia|puoi|potresti|riesci a|mi|allora|adesso|ora)[ ,]+){0,4}scriv(?:i|ere|iamo) (?:una cosa |subito |tu |anche |pure )?"
             r"(?:al|allo|alla|all'|ai|agli|alle|a (?:mi|tu|su|nostr|vostr)[a-z]{1,3}|a una?) ?(?!computer|pc\b|lavagna|posto|contrario|fine\b|inizio|stess|massimo|minimo|passato|presente|futuro|femminile|"
             r"maschile|plurale|singolare|meglio|volo\b|centro|margine|interno|infinito|indicativo|congiuntivo|condizionale|imperfetto|domand|quesit|quiz|test\b|esercizi|riga|pagina|punto|buio)[a-z]{3,}")
_RE_SCRIVI_A = re.compile(_SCRIVI_A)


def scrivi_a(domanda: str) -> bool:
    """«Scrivi al corriere: …»: vuole il messaggio, anche se non dice «messaggio»."""
    return isinstance(domanda, str) and bool(_RE_SCRIVI_A.search(_piatto(domanda[:200])))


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
    (RIASSUNTO, 8, r"\b(?:riassum\w+|riassunt\w+|sintetizz\w+|sintesi|tl;?dr|summar\w+|resum\w+|zusammenfass\w+|fass(?:e|t)?\b.{0,60}\bzusammen)\b"),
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
    (CODICE, 7, r"\bcolonn[ae] [a-z]\b|\bcell[ae] [a-z]{1,2}\d+\b|\b\w*(?:Error|Exception)\b|\b(?:segmentation fault|null ?pointer|undefined|syntax error|errore di sintassi|indentation|"
                r"(?:errore|error) (?:404|500|502|503|403)|loop infinito|ciclo (?:for|while)|for i in|while ?\(|console\.log|print\()"),
    (CODICE, 6, r"\b(?:uno?|lo|il|mio|questo) (?:script|algoritmo|bot|plugin|componente|programma (?:in|che))\b|\bscript (?:che|per|di|in)\b|\bfile \.?\w*\.(?:py|js|ts|php|java|c|cpp|cs|html|css|sh|bat|json|sql)\b|\.(?:py|js|ts|php|java|cpp|cs|sh|bat)\b"),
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
    # «Migliora questa foto» e' un lavoro con gli strumenti; «migliora la didascalia della foto» no, quello e' un testo.
    (AZIONE, 14, r"(?:(?<!si )\b(?:correggi|migliora|sistema|aggiusta|ritocca|modifica|schiarisci|scurisci|raddrizza|ritaglia|restaura)(?:mi)?|\b(?:mi (?:correggi|migliori|sistemi|aggiusti|ritocchi|"
                 r"modifichi|schiarisci|raddrizzi|ritagli)|(?:puoi|potresti|riesci a) (?:corregg|miglior|sistem|aggiust|ritocc|modific|schiar|raddrizz|ritagli|restaur)\w+)|^(?:enhance|retouch|edit|crop|fix))\b"
                 r"(?!.{0,30}\b(?:didascali\w+|test[oi]|descrizion\w+|fras[ei]|caption|bio|titol[oi]|nom[ei]|scritt[ae]|commento|messaggio)\b).{0,25}\b(?:foto(?:grafi[ae])?|immagin[ei]|selfie|photos?|pictures?)\b"),
    (AZIONE, 8, r"\b(?:cancell\w+|elimin\w+|svuot\w+|archivi\w+|delete|borra|supprime)\b.{0,40}\b(?:chat|conversazion\w+|messagg\w+|promemoria|event[oi]|file|appuntament\w+|note|nota|cronologia|sveglia|timer|foto|mail|email|cartella|tutto)\b"),
    (AZIONE, 8, r"\b(?:metti|aggiungi|segna|salva|inserisci|sposta|annota|prenota|add|schedule|put)\w*\b.{0,45}\b(?:calendario|agenda|lista|promemoria|appuntament\w+|note|memoria|registro|diario|calendar|list|spes[ae]|riunione|evento)\b|^segna(?:mi|ti)? (?:che|un[ao']?|\d)"),
    (AZIONE, 6, r"^(?:jack[, ]+)?(?:metti|fai partire|riproduci|play|suona|pon)\b.{0,40}\b(?:musica|canzone|playlist|radio|video|music|song|spotify)\b"),
    (AZIONE, 6, r"\b(?:ricordati che|ricorda che|tieni a mente|segnati|memorizza|dimentica(?:ti)? (?:che|di quello)|remember that)\b"),
    # --- testo da scrivere
    (TESTO, 8, rf"\b(?:scriv(?:i|imi|ere|imelo|imela|ete|igli|ile)|riscriv\w+|compon\w+|redig\w+|prepara\w*|butta(?:mi)? giu|write|rewrite|draft|escribe\w*|redacta|ecri[st]|redige|schreib\w*)\b.{{0,60}}\b{_COSE_DA_SCRIVERE}\b"),
    (TESTO, 8, r"\b(?:riscriv\w+|riformul\w+|parafras\w+|correggi\w*|correggere|correzione|rendi(?:la|lo|mela|melo|mi)\b.{0,25}\b(?:piu|meno)|rendi (?=piu|meno|quest|(?:il|la|l') ?(?:testo|frase|messaggio|mail|email|lettera|annuncio|risposta|post|bio)).{0,40}\b(?:piu|meno)|accorcia\w*|allunga\w*|migliora\w*|sistema(?:mi)? (?:questo|questa|il|la) (?:testo|frase|mail|messaggio)|rephrase|reword|proofread|corrige|corriger?|korrigier\w*)\b"),
    (TESTO, 8, r"\b(?:rendi(?:mi|l[oa]|mel[oa])?|(?:puoi|potresti|riesci a|vorrei) render(?:e|l[oa]|mel[oa]))\b.{0,30}\b(?:(?:in)?formal\w+|professional\w+|gentil\w+|cortes\w+|educat\w+|simpatic\w+|"
               r"elegant\w+|scorrevol\w+|convincent\w+|semplice|brev\w+)\b"),
    (TESTO, 7, rf"{_CHE_SCRIVO}|\bcome (?:gli |le |lo |la |glielo |gliela )?(?:rispond\w+|scriv(?:o|ere)|dico gentilmente|glielo dico|lo dico|posso (?:dire|dirlo|dirgli|dirle|rispondere|scrivere))\b"),
    (TESTO, 9, r"\bqualcosa da (?:mandare|scrivere|dire|leggere|postare|pubblicare)\b"),
    (TESTO, 9, _SCRIVI_A),
    (TESTO, 9, r"^(?:un[ao']? ?)?(?:e-?mail|mail|messaggio|messaggino|sms|whatsapp|lettera|letterina|pec|biglietto|bigliettino) (?:a|al|allo|alla|all'|ai|agli|alle|per) ?[^:\n?]{2,50}:"),   # «mail all'hotel: arriviamo tardi, ci tengono la stanza?»
    (TESTO, 7, r"\b(?:aiutami a (?:scriver\w+|risponder\w+|dir\w+)|aiuto a scrivere|parole giuste|due righe|qualche riga|mi serve (?:il|un|una|qualcosa da) (?:messaggio|testo|frase|mandare|scrivere|dire|mail|email|lettera|discorso))\b"),
    (TESTO, 6, rf"^(?!annuncio\b.{{0,60}}\b(?:fals\w|truff\w+|sospett\w+|trovat\w|vist\w|lett\w)\b)(?:un[ao']? |una |delle |dei |qualche |mi serve (?:un[ao']? )?|vorrei (?:un[ao']? )?|voglio (?:un[ao']? )?|fammi (?:un[ao']? )?|mi fai (?:un[ao']? )?|crea(?:mi)? (?:un[ao']? )?|inventa(?:mi)? (?:un[ao']? )?|a |an )?(?:bell[ao] |breve |piccol[ao] |short |simpatic[ao] )*{_COSE_DA_SCRIVERE}\b"
             rf"{_GIA_MANDATA}(?! a (?:tutti|piu|numeri|un numero|mano)\b)(?! (?:che (?:non|mi|dice|chiede|sembra|arriva)|non|dal|dalla|dallo|dai|dalle|della|dell|stran[oa]|sospett[oa]|arrivat[oa]|ricevut[oa]|da (?!mandare|inviare|scrivere|leggere|mettere|attaccare|appendere|dare|consegnare|spedire|postare))\b)"),
    (TESTO, 6, r"\b(?:frase|testo|messaggio|biglietto|parole|discorso|caption|didascalia|dedica|bio) (?:di |per |da |of |for )"),
    (TESTO, 8, r"\brispondi(?:gli|le)\b|\brispondi\b.{0,20}\b(?:quest\w(?! (?:domand\w|quesit\w|quiz|test|esercizi\w*|indovinell\w))|sto|sta|messaggio|mail)\b|"
               r"\brispondi a(?:l|lla|i|lle| un[ao']?| dei| delle| quell?[aoei]?)? ?(?:client\w|recension\w|comment[oi]|annunci\w*|candidat\w|fornitor\w|inquilin\w|ospit[ei]|reclam\w*)\b|\b(?:mi|ci) aiut(?:i|eresti|ate) a (?:scriver|risponder|dir)\w*|"
               r"\bsistemal[ao]\b|\bscritt[ao] (?:meglio|male|da un bambino)\b|\bbella copia\b|\b(?:controll|guard|ved|legg|rilegg)\w* .{0,25}\berrori\b|"
               r"\berror[ei] (?:di )?(?:grammatic\w+|ortografic\w+|ortografia|battitura|italiano)\b"),
    # --- conti
    (CONTI, 7, r"\b(?:quanto (?:fa|fanno|vengono|viene(?!(?: adesso| oggi| ora| in media)? un[ao']?\b)|pago|spendo|risparmio|resta|rimane|guadagno|e il \d)|calcol\w+|quanti (?:giorni|minuti|km|euro|litri|anni|mesi|giri|metri) (?:passano|mancano|ci sono|fa\w*|sono|servono|ho|devo)|how much is \d|cuanto es|combien font|wie viel ist)\b"),
    (CONTI, 6, r"\b(?:radice (?:quadrata|cubica|di)|equazion\w+|risolvi|percentual\w+|mcm|mcd|minimo comune|massimo comun|media (?:di|tra|aritmetica|ponderata)|moltiplic\w+|divid[iao]\w*|divis[oi] (?:in|per|tra)|somma(?:mi|re)?|sottra\w+|al (?:quadrato|cubo)|elevato|frazion\w+|derivat[ae]|integral[ei]|logaritm\w+|seno|coseno|teorema di pitagora|perimetro|area (?:di|del)|circonferenza|volume (?:di|del)|probabilita (?:di|che))\b"),
    (CONTI, 6, r"\b(?:a testa|quante rate|quanti a testa|in quanto tempo|a che ora (?:arriv\w+|mi svegl\w+|devo (?:partire|uscire|svegliarmi)|parto|finisc\w+)|quanto ci (?:mett\w+|vuole)|di quanto (?:e|sono|aument\w+|scend\w+|sal\w+)|convert(?:i|imi|ire)|quant[ie] .{2,30} (?:mi )?(?:restano|rimangono|ho in tutto|servono))\b"),
    (CONTI, 5, r"\b(?:indovinell\w+|rompicapo|enigma|logic[ao]\b.{0,20}\b(?:problema|quesito)|problema di (?:matematica|geometria|fisica|logica)|trabocchetto)\b"),
    (CONTI, 7, r"\b(?:cuanto (?:gano|pago|me queda|me cuesta en total)|how much (?:do|will|would|can) i (?:pay|earn|save|get|have left)|combien (?:je (?:paie|gagne|vais)|il me reste)|"
               r"wie ?viel (?:bleibt|verdiene|zahle|muss ich))\b"),
    # --- decisione
    (DECISIONE, 8, r"\b(?:(?:mi|ci|ti|gli|le|vi)? ?convien\w+|conveniente|vale la pena|ne vale|pro e contro|vantaggi e svantaggi|should i|is it (?:better|worth)|worth it|me conviene|vale la pena|vaut[- ]il|lohnt es sich|soll ich|pros and cons)\b"),
    (DECISIONE, 7, r"\b(?:(?:cosa|che cosa|quale|quali|dove|chi) (?:mi )?(?:scegli|prend|compr|prefer|consigli|far|terr|andr|vivr)(?:er)?(?:est[ie]|iresti)|cosa (?:scelgo|scegliere|prendo|compro|mi consigli)|"
                   r"quale (?:scelgo|scegliere|mi consigli|compro|prendo|prendere|comprare|e meglio|dei due|delle due)|chi (?:scelgo|dei due)|which (?:one|is better)|non so (?:se|quale|cosa scegliere)|indecis\w+|dubbio tra|sono (?:in dubbio|combattut\w))\b"),
    (DECISIONE, 7, r"\b(?:faccio bene|faccio male|farei bene|dovrei|e giusto (?:che|se)|sto pensando di|pensavo di|(?<!non )vorrei (?:lasciare|mollare|cambiare|licenziarmi)|che (?:dici|ne pensi|ne dici|faresti)|secondo te|tu che faresti|cosa ne pensi)\b"),
    (DECISIONE, 6, r"^(?:e |ma )?(?:meglio|better|mejor|lieber|mieux)\b|\b(?:e|sia|sarebbe) meglio\b|\bmeglio .{2,60} o (?:un[ao']? |il |la |le |i |a |da )?\w+"),
    (DECISIONE, 5, r"^(?:un[ao']? |il |la |l'|i |le |gli )?[\w' ]{2,30}\s(?:o|oppure|vs\.?|or|oder|ou)\s(?:un[ao']? |il |la |l'|i |le |gli )?[\w' ]{2,40}\??$"),
    (DECISIONE, 6, r"^[\w\' ]{2,25} o [\w\' ]{2,25}, |\bdove (?:andrei|andresti|conviene|vado a vivere)\b"),
    (DECISIONE, 4, r"\b(?:vado .{2,40} o (?:resto|vado|sto)|(?:prendo|compro|scelgo|faccio) .{2,40} o )\b"),
    (DECISIONE, 6, rf"\b{_IO_SCELGO}\b[^.?!]{{0,80}}\bo (?:\w+ ){{0,3}}(?:{_IO_SCELGO}|no|meglio)\b"),
    # --- idee
    (IDEE, 7, r"\b(?:idee|ideas?|idees|ideen|ispirazion\w+|spunti|suggerimenti|proposte|brainstorm\w*|consigliami (?:un|una|dei|delle|qualche|un po))\b"),
    (IDEE, 7, r"\b(?:nom[ei] (?:per|da dare|di|originali|carini)|un nome|titol[oi] (?:per|di)|itinerari\w*|itinerary|cosa (?:vedere|visitare|regalo|regalare|regalarle|regalargli|cucino|cucinare|preparo|fare (?:a|nel|questo|stasera|domenica|sabato|con)|faccio (?:nel|questo|stasera|domenica|sabato|domani)|porto (?:a|per)|mi metto|indosso)|what (?:should i|can i|to) (?:do|cook|see|buy|get|wear|visit)|que (?:hacer|regalar|ver)|quoi faire)\b"),
    (IDEE, 7, r"\b(?:regal[oi] (?:per|a|di)|scheda (?:palestra|di allenamento|allenamento)|programma (?:di allenamento|palestra|di studio|settimanale)|piano (?:alimentare|di studio|settimanale|di allenamento)|allenament[oi]|menu (?:di|per|settimanale|natalizio)|tema (?:per (?:il|la|una|un)|della) (?:mio |mia )?(?:festa|compleanno|matrimonio)|serata (?:tra|con|romantica|a casa)|weekend (?:a|in|al|fuori)|viaggio (?:a|in|di|per)|vacanz\w+ (?:a|in|con)|gita)\b"),
    (IDEE, 6, r"\b(?:ho|abbiamo|sono|siamo)\b.{0,12}\b(?:due|tre|quattro|cinque|un|una|\d+)\s*(?:giorn\w+|settiman\w+|weekend|ore)\s+(?:a|in|per)\s+\w+|\bnon (?:so|ho idea di) cosa (?:fare|regalar\w+|cucinare|mettermi|preparare)\b|\bcosa (?:potrei|possiamo|posso|potremmo) (?:fare|cucinare|regalar\w+|organizzare|visitare)\b"),
    (IDEE, 5, r"\bcosa faccio\b.{0,60}\b(?:domenica|sabato|weekend|stasera|pomeriggio|domani|piove|freddo|bambini|sono a)\b"),
    (IDEE, 8, r"\b(?:(?:mi|ci) (?:propon|suggeris|consigli)\w+ (?:un|una|dei|delle|qualche|qualcosa)|proponimi|suggeriscimi|suggerisci|spunto|(?:cosa|che) (?:gli|le) (?:prend|compr|regal|port|prepar)(?:o|iamo))\b"),
    (IDEE, 7, r"\b(?:che|cosa) (?:facciamo|possiamo fare|si (?:fa|puo fare)|ci facciamo)\b|\bmenu (?:che|da)\b|"
              r"\b(?:programma|piano|scheda)\b.{0,25}\b(?:di un mese|al giorno|a settimana|settimane|principianti|leggero)\b"),
    # --- delicato: salute, legge, tasse e soldi
    (DELICATO, 7, r"\b(?:mal di (?:testa|pancia|gola|schiena|denti|stomaco|orecchi\w*)|dolor[ei] (?:al|alla|allo|ai|alle|forte|petto|quando)|mi fa male|mi fanno male|ho la febbre|febbre|vomit\w+|nausea|diarrea|tosse|sintom\w+|pressione (?:alta|bassa)|svenut\w+|tachicardia|palpitazion\w+|allergi\w+|eruzione|sfogo cutaneo|infezion\w+|frattur\w+|ustion\w+|incinta|gravidanza|ciclo in ritardo|mestruazion\w+|diabet\w+|colesterolo|glicemia|esami del sangue|analisi del sangue|tumor\w+|cancro|ictus|infarto|chest pain|headache|fever|fiebre|dolor de|fievre|kopfschmerzen)\b"),
    (DELICATO, 7, r"\b(?:dosagg\w+|dose|posologia|tachipirina|paracetamol\w*|ibuprofene|oki|moment|aspirina|antibiotic\w+ (?:per|dopo|con|e alcol)|augmentin|cortisone|tavor|xanax|lexotan|antidepressiv\w+|psicofarmac\w+|farmac[oi]|medicin\w+|pastigli\w+|pillol\w+|compress\w+|vaccin\w+|effetti collaterali|ricetta medica|integrator\w+)\b"),
    (DELICATO, 6, r"\b(?:depress\w+|attacch\w+ di panico|panico|ansia|insonnia|autolesion\w+|suicid\w+|farla finita|non voglio piu vivere|anoressi\w+|bulimi\w+|dipendenz\w+|sempre triste|triste da|non ho (?:piu )?voglia di (?:fare )?(?:niente|nulla|vivere))\b"),
    (DELICATO, 7, r"\b(?:licenzi\w+|dimission\w+|dimetter\w+|preavviso|malattia (?:inps|lavoro)|mobbing|straordinar\w+|busta paga|tfr|contratto (?:a|di|d')|contributi|disoccupazione|naspi|cassa integrazione|ferie non|legge 104|infortunio|maternita|fired|overtime|despedir\w*|licenciement|kundigung|gekundigt)\b"),
    (DELICATO, 7, r"\b(?:affitt[oi] (?:in nero|non|arretrat)|padrone di casa|proprietari[oa] (?:di casa|dell)|inquilin\w+|caparra|sfratt\w+|locazione|condomin\w+|multa|verbale|autovelox|ricorso|avvocat\w+|denunci\w+|querel\w+|tribunale|giudice|causa (?:civile|legale)|separazione|divorzi\w+|alimenti|affidamento|eredita|testamento|successione|legittima|notai\w+|preliminare|rogito|usucapione|recesso|garanzia legale|truffa\w*|truffat\w+|legale|illegale|e reato|landlord|proprietaire|loyer|vermieter|alquiler|casero)\b"),
    (DELICATO, 7, r"\b(?:tasse|tassa|irpef|iva (?:agevolata|al|per)|imu|tari|730|modello unico|dichiarazione dei redditi|detra\w+|deduc\w+|deduzion\w+|bonus|isee|partita iva|forfettari\w+|agenzia delle entrate|cartella esattoriale|equitalia|inps|pensione|fondo pensione|mutu[oi]|prestit\w+|finanziament\w+|debit[oi]|pignorament\w+|investi\w+|azioni (?:da|su|in)|btp|etf|risparmi|assicurazion\w+|surroga|tasso (?:fisso|variabile)|taxes|impuestos|impots|steuer\w*)\b"),
    (DELICATO, 7, r"\b(?:formicol\w+|intorpid\w+|cramp[oi]|prurito|gonfiore|cistite|(?:e|sara) (?:una cosa )?(?:grave|seri[ao])|devo preoccuparmi|pronto soccorso|guardia medica|sanguin\w+|anticoagulant\w+|coumadin|antidolorific\w+|capogir\w+|giramenti di testa|pediatra|cardiolog\w+|"
                  r"ginecolog\w+|psicolog\w+|psichiatr\w+|terapia)\b"),
    (DELICATO, 7, r"\b(?:(?:in|di|d'|l') ?affitto|padrone (?:vuole|mi|dice|non)|affittuari\w+|dichiarar\w+|(?:soldi|lavor\w+|pagat\w) in nero|in contanti|fisco|"
                  r"cedolare|f24|commercialista|aliquot\w+|polizz[ae]|conto deposito|(?:buoni|libretto) postal\w|rend(?:e|ono|imento) .{0,8}\d ?%)"),
    (DELICATO, 5, r"\b(?:c'e da fidarsi|(?:mi|ci) (?:posso|possiamo) fidare|(?:e|solita|sara) (?:una )?(?:truffa|fregatura))\b"),
    # --- attualita: cose di adesso, da cercare
    (ATTUALITA, 7, r"\b(?:notizi\w+|news|noticias|nouvelles|nachrichten|ultim'ora|cosa (?:e successo|succede|si dice)|meteo|che tempo fa|previsioni|piov\w+|nevic\w+|weather|tiempo hace|wetter|meteo|temperatur\w+ (?:di |a )?(?:oggi|domani|adesso)|scioper\w+|traffico|incidente)\b"),
    (ATTUALITA, 7, r"\b(?:chi (?:ha|sta) (?:vint\w+|vincendo)|classifica|campionato|serie a|champions|risultat\w+ (?:di|del|della|partita)|partit[ae] (?:di|del|della|dell'|oggi|stasera|ieri)|(?:quanto|come) (?:ha fatto|e finita|sta)|gran premio|formula 1|sanremo|elezioni|sondagg\w+|governo|decreto|ministr\w+|presidente (?:attuale|del consiglio))\b"),
    (ATTUALITA, 7, r"\b(?:prezz[oi] (?:del|della|dell'|di|attuale|oggi)|quanto (?:costa|costano|vale|valgono|sta)|quotazion\w+|bitcoin|cambio (?:euro|dollaro)|euro dollaro|borsa oggi|benzina oggi|prix d[ue]|precio d\w+|price of)\b"),
    (ATTUALITA, 7, r"\b(?:orar[io]\b|a che ora (?:apr\w+|chiud\w+|tramonta|sorge|gioca|inizia|c'e|e la|parte il|passa)|e apert\w+|aperti (?:oggi|domani|a)|quando (?:esce|escono|gioca\w*|inizia|c'e|e la|sara)|in tv|al cinema|stasera in|programma di stasera|concert\w+ (?:di|a|in)|event[oi] (?:a|di|oggi|questo)|ultim[oa] (?:modello|versione|film|album|stagione|iphone|uscit\w)|nuov[oa] (?:film|album|stagione|iphone|legge|decreto|modello) )"),
    (ATTUALITA, 3, r"\b(?:oggi|stasera|adesso|in questo momento|ieri|ieri sera|domani|questo weekend|questa settimana|quest'anno|di recente|recentement\w|attual\w+|202[5-9]|today|tonight|right now|hoy|aujourd'hui|heute|cercami|cerca (?:su|online|in rete|sul web))\b"),
    (ATTUALITA, 8, r"\b(?:entro quando|quando|che giorno|fino a quando) (?:scad\w+|si pag\w+|va(?:nno)? pagat\w|apr\w+|chiud\w+|inizi\w+|cominci\w+|finisc\w+|arriv\w+)\b"),
    (ATTUALITA, 7, rf"\b{_MEZZI}\b.{{0,60}}\b(?:part\w+|arriva\w*|passa\w*|c'e|ci sono|dura|cost\w+|orar\w+|ritard\w+|cancellat\w+|sospes\w+|viaggi\w+)\b|"
                   rf"\b(?:part\w+|dura|costa|c'e|ci sono|orar\w+)\b.{{0,40}}\b{_MEZZI}\b"),
    (ATTUALITA, 9, r"\bfarmaci\w+ di turno\b"),
    (ATTUALITA, 7, r"\b(?:di turno|apert\w|chius\w) (?:adesso|ora|stanotte|stasera|oggi|domani|(?:la|di) domenica|a natale|a capodanno|il \d)"),
    (ATTUALITA, 6, r"\b(?:cambia(?:no|to|te|ti)?|nuov[aei]|tolgono|tolto|tolti) (?:le |la |gli |l')?(?:regol[ae]|legg[ei]|norm[ae]|incentiv[oi])\b|\bincentiv[oi]\b|"
                   r"\bho (?:sentito|letto) (?:al|alla|in|su|sul|che|dire|da)\b"),
    (ATTUALITA, 5, r"\b(?:mi (?:controlli|guardi|cerchi|verifichi)|controlla(?:mi)? se|puoi (?:vedere|guardare|cercare|controllare)|guarda se|sai se|si sa (?:se|quando|gia))\b"),
    (ATTUALITA, 8, r"\bquanto (?:viene|vengono|sta|stanno)(?: adesso| oggi| ora| in media| di solito)? un[ao']? ?\w+"),
    # --- procedura
    (PROCEDURA, 6, r"\b(?:ricett[ae]|passo (?:passo|per passo)|istruzioni (?:per|su)|guida (?:per|su|a)|tutorial|procedimento|how (?:do|can|to|should) (?:i|you|we)?|como (?:hago|puedo|se hace|cambio|instalo)|comment (?:faire|puis|je|installer|changer)|wie (?:kann|mache|macht|installiere))\b"),
    (PROCEDURA, 6, r"\bcome (?:si )?(?:fa(?:ccio|re|nno)?|posso|devo|installo|cambi[ao]|cambiare|impost[ao]|attiv[ao]|disattiv[ao]|colleg[ao]|connett[oe]|pulisc[oe]|togl(?:o|ie)|toglier\w+|lav[ao]|cucin[ao]|prepar[ao]|mont[ao]|smont[ao]|ripar[ao]|aggiust[ao]|stamp[ao]|stir[ao]|rinnov[ao]|richied[oe]|cre[ao]|recuper[ao]|elimin[ao]|cancell[ao]|configur[ao]|aggiorn[ao]|scaric[ao]|trasferisc[oe]|spost[ao]|salv[ao]|liber[ao]|pag[ao]|disdic[oe]|piant[ao]|cur[ao] (?:la|il|le|una) piant\w+|pot[ao]|us[ao]|utilizz[ao]|sblocc[ao]|resett[ao]|ripristin[ao]|misur[ao]|append[oe]|verniciar\w+|dipinger\w+)\b"),
    (PROCEDURA, 5, r"\b(?:gocciola|perde acqua|si e (?:rott\w|bloccat\w|staccat\w|spent\w)|non (?:si accende|parte|scarica|funziona|stampa|carica|va)|macchia (?:di|da)|intasat\w|muore sempre|bruciat\w|che faccio|cosa devo fare per|come lo salvo)\b"),
    (PROCEDURA, 5, r"\bcome (?:lo|la|li|le|ci) \w{3,}o\b|\b(?:che|cosa) (?:devo (?:toccare|premere|usare|metterci)|ci metto|controllo|uso)\b|\bdove (?:taglio|premo|clicco|tocco)\b|\b(?:dove|cosa|che) sbaglio\b"),
    (PROCEDURA, 5, r"\b(?:devo|vorrei|voglio|dobbiamo|cerco di|provo a) (?:pulire|lavare|togliere|levare|smacchiare|potare|piantare|travasare|montare|smontare|cambiare|"
                   r"sostituire|riparare|aggiustare|installare|collegare|configurare|trasferire|passare|spostare|copiare|verniciare|imbiancare|tinteggiare|stuccare|"
                   r"sbloccare|svuotare|sturare|congelare|cuocere|recuperare)\b"),
    (PROCEDURA, 6, r"\b(?:rovesciat|macchiat|otturat|incastrat|scollat|graffiat|ammuffit|infeltrit|allagat|scheggiat)\w\b|\b(?:muffa|alone|aloni)\b"),
    # --- chiacchiera
    (CHIACCHIERA, 9, r"^(?:ciao|ehi|hey|hei|salve|buongiorno|buonasera|buonanotte|buon pomeriggio|grazie(?: mille| tante| di tutto)?|ok(?:ay)?|va bene|perfetto|ottimo|bene|si|no|capito|chiaro|figurati|prego|scusa|hola|hello|hi|bonjour|salut|hallo|gracias|merci|thanks?(?: you)?|danke|ahah\w*|haha\w*|lol|wow|a (?:dopo|domani|presto)|notte)(?:[ ,!.?]+(?:jack|ciao|grazie|mille|ok|bello|caro|amico|capito|a (?:dopo|domani|presto)|que tal|come (?:va|stai|state|butta)|tutto bene|haha\w*|there|you))*[ !?.]*$"),
    (CHIACCHIERA, 7, r"\b(?:come (?:va|stai|state|butta|te la passi)|tutto bene\?|que tal|how are you|ca va|wie geht|cosa fai (?:di bello)?\??$|che fai\??$|mi annoio|parliamo|chiacchier\w+|fammi compagnia|mi fai compagnia|compagnia mentre|ti racconto|ti devo raccontare|indovina cosa|dormi mai|dormito bene|sei (?:simpatic\w|brav\w|un robot|umano|reale|intelligente|stupid\w|carin\w|il migliore)|ti voglio bene|ti amo|mi manchi|ti piace|qual e il tuo|sei felice|hai (?:sentimenti|amici|sonno|fame)|raccontami (?:qualcosa|una barzelletta)|barzelletta|joke|battuta)\b"),
    (CHIACCHIERA, 6, r"\b(?:che giornata|giornataccia|sono (?:stanc\w+|triste|felice|content\w|arrabbiat\w|giu|a pezzi|esaust\w|nervos\w|sol[oa]\b|distrutt\w|emozionat\w)|mi sento (?:un po |cosi |molto |tanto )?(?:sol\w|giu|triste|strano|strana|meglio|male|vuot\w|inutile)|un po giu|non ne posso piu|uff+|che noia|che palle|ho litigato|mi ha lasciat\w|mi ha fatto (?:arrabbiare|ridere|piangere)|oggi (?:e andata|ho|il mio|mi|non)|evviva|ce l'ho fatta|ho passato l'esame)\b"),
    (CHIACCHIERA, 7, r"\b(?:giornata (?:infinita|pesante|assurda|storta|lunghissima|bellissima|stupenda)|avevo (?:solo )?(?:voglia|bisogno) di (?:dirlo|parlar\w+|sfogar\w+|raccontar\w+)|"
                     r"volevo (?:solo )?(?:dirtelo|dirlo|raccontar\w+|sfogar\w+|condivider\w+)|sfogarmi|mi sfogo|dirlo a qualcuno)\b"),
    # --- domanda
    (DOMANDA, 4, r"\b(?:cos'?e|cosa (?:e|sono)|chi (?:e|era|erano|sono|ha (?:inventat\w+|scritt\w+|scopert\w+|fondat\w+|dipint\w+))|perche|come mai|come funzion\w+|spieg(?:a\w*|hi)|cosa significa|che (?:significa|vuol dire|differenza)|differenz\w+ (?:tra|fra)|capitale (?:di|del|della|dell')|quando (?:e|sono) (?:nat\w|mort\w|stat\w|iniziat\w|finit\w)|dove si trova|quant[oaie] (?:e grande|e alt\w|e lontan\w|dista|pesa|dura|vive|ci sono)|e vero che|esist\w+|storia (?:di|del|della)|what is|who is|why|porque|por que|que es|pourquoi|qu'est|warum|was ist|wer war)\b"),
    (DOMANDA, 5, r"\b(?:da dove (?:viene|vengono|nasce|deriva|arriva)|era (?:davvero|veramente)|e davvero|mi (?:e venut\w|viene) un dubbio|mi sono sempre chiest\w|per curiosita|chissa (?:perche|come))\b"),
    (DOMANDA, 9, r"\bquant[ie] (?:giorni|ore|mesi|settimane|ferie)\b(?: \S+){0,4}? (?:spett\w+|tocc(?:a|ano)|diritto)\b"),   # «lunedì dovrei lavorare, quanti giorni mi spettano?»: un fatto, non una scelta
]
# «Il codice mi è scaduto mentre lo scrivevo, che faccio?» riceveva un programma, e «quanto ci vuole per rientrare?» un conto con numeri inventati (24/12/2026).
# «Codice» da solo quasi sempre serve a entrare, a pagare o a farsi riconoscere: e' un programma se lo dice il resto della frase.
_RE_PAROLA_CODICE = re.compile(r"\bcodic[ei]\b")
_CHE_CODICE = (
    r"(?:fiscal|postal|avviament|civil|penal|strad|consum|navigazion|lavor\w+|procedur|appalt|cris[ei]|privacy|rosa\b|ner[oi]\b|blu\b|etic|deontolog|comportament|condott|disciplin|moral|onor|genetic|morse|binari|color|ross|giall|verd|bianc|arancion|azzurr|"
    r"hammurabi|napoleon|cavaller|class[ei] energetic|dress|abbigliament|error|sconto|promo|coupon|regal|invit|amic|sblocc|migrazion|iban|bic\b|client|utent|univoc|destinatar|ateco|tribut|barr[ae]\b|qr\b|serial|articol|prodott|prenotazion|pnr\b|"
    r"tracciament|tracking|spedizion|otp\b|pin\b|puk\b|cv[vc]\b|segret|sicurezz|verific|conferm|access|attivazion|recuper|riserv|backup|abbinament|cancell|port[ao]|citofon|cassafort|cart[ae]\b|bancar|esenzion|cin\b|cir\b|"
    r"identificativ|aziend|temporane|casual|ricett|fattur|bigliett|abbonament|garanzi|assegn|causal|catastal|comun)\w*")
_RE_ALTRO_CODICE = re.compile(rf"\bcodic[ei] (?:(?:di|del|della|dello|dei|delle|per la|per il|a|da) |dell'|d'|(?:segret|numeric)\w+ (?:del(?:la|lo)? |di )?)?{_CHE_CODICE}")
_RE_COL_SUO_NOME = re.compile(rf"\bcodic[ei] (?:(?:di|a) |d'|(?:segret|numeric)\w+ )?{_CHE_CODICE}")    # «codice di sconto» e' un nome; «il codice del cancello automatico» puo' essere un programma
# Le parole di quando un codice serve a entrare, a pagare, a ritirare o a farsi riconoscere.
_RE_CODICE_DA_USARE = re.compile(
    r"\bcodici\b|\bcodice (?:sul|sulla|sull'|sullo|sui|sulle|stampat\w|riportat\w|in basso|dietro|sotto|che (?:mi|ti|ci|vi|gli|le|ho|hai|ha|abbiamo|avete|hanno))\b|"
    r"\b(?:scad(?:e|uto|uti|ono)|arriv\w+|ricev\w+|mandat\w+|inviat\w+|sms|messaggino|whatsapp|telegram|digit\w+|(?:inser\w+|mett\w+|messo|scritto|scrivo|scriver(?:e|lo)|dett\w+|dat[oa]|dare|dai|chied\w+|chiest\w+|vuole|"
    r"vogliono|serve|servono|pers[oi]|perdut\w+|smarrit\w+|richiest\w+)(?: \S+){0,3}? codic[ei]|dimentic\w+|scordat\w+|ricord\w+|screenshot|scansion\w+|inquadr\w+|riaccend\w+|entrar\w+|acced\w+|access\w+|login|(?:\d|due|tre|quattro|cinque|sei|sette|otto|dieci|undici|sedici) (?:cifre|numeri|lettere)|"
    r"sblocc\w+|cancello|portone|porta|garage|citofono|cassaforte|lucchetto|valigia|carta|cartell\w+|etichett\w+|adesiv\w+|banc\w+|bonific\w+|pacc[oh]\w*|spedizion\w+|corriere|postino|scont\w+|offerta|"
    r"cassa|negozio|lavatrice|caldaia|lavastoviglie|forno|condizionatore|frigorifero|garanzia|tessera|farmacia|ticket|ricetta|esenzione|medico|albergo|hotel|stanza|sim|gestore|operatore|assicurazione|targa|multa|"
    r"parcheggio|treno|volo|biglietto|prenotazion\w+|abbonamento|spid|cie|inps|agenzia|comune|valido|truff\w+|sconosciut\w+|allarme|antifurto|autoradio|profilo|account|password|registr\w+|iscriv\w+|da \d+ a \d+)\b")
# Chi chiede di scriverlo o di crearlo («scrivimi il codice per controllare se una password e' sicura») vuole un programma, qualunque parola ci sia intorno.
_DA_USARE = (r"(?:wi-?fi|cancell\w+|porton\w+|port[ae]\b|citofon\w+|cassafort\w+|lucchett\w+|valigi\w+|lavatric\w+|caldai\w+|forno|pacc\w+|corrier\w+|ospit\w+|client\w+|scont\w+|ingress\w+|access\w+|parchegg\w+|bagagli\w*|"
             r"armadiett\w+|camer\w+|stanz\w+|cas[ae]\b|cart[ae]\b|buon[oi]\b|coupon|prodott\w+|bigliett\w+|vol[oi]\b|tren[oi]\b|hotel|alberg\w+|account|sim\b|telefon\w+|spid|regal\w+|farmac\w+|visit\w+|ricett\w+|\d+ )")
_ENTRARE = (r"(?:entrar\w*|acceder\w*|aprir\w*|sblocc\w+|ritirar\w*|attivar\w*|pagar\w*|prenotar\w*|registrar(?:mi|ti|si|ci|vi)|iscriver(?:mi|ti|si|ci|vi)|invitar\w*|aver\w*|ricever\w*|recuperar\w*|spedir\w*|collegar(?:mi|ti|si|ci)|"
            r"usare|usarlo|confermare|completare|rinnovare|disdire|cambiare|installare|scaricare l)")
_NON_VERBO = (r"(?:il|lo|la|i|gli|le|un|una|uno|mi|ti|ci|vi|si|me|te|ho|hai|ha|abbiamo|avete|hanno|e|era|sia|c'e|ce|arriv\w+|serve|sta|vale|devo|devi|dice|dicono|vedi|leggi|trovi|vedo|leggo|trovo|usa|usano|vuole|vogliono|chied\w+|"
              r"compare|appare|non)\b")
_PROGRAMMINI = (r"(?:gioc\w+|sit[oi]|sitarello|negozi\w* online|e-?commerce|app|applicazion\w+|programm\w+|pagin\w+|calcolator\w+|calcolatric\w+|bot|blog|chat|cronometr\w+|timer|orologi\w*|calendari\w*|agend\w+|modul\w+|form|menu|carrell\w+|"
                r"galleri\w+|tabell\w+|botton\w+|pulsant\w+|animazion\w+|quiz|tris|snake|tetris|impiccato|funzion\w+|class[ei]|script|macro|plugin|component\w+|algoritm\w+|gestional\w+|login|area riservata|slider|robot|sensor\w+|led|"
                r"list[ae]|elenc\w+|contator\w+|convertitor\w+|generator\w+|rubric\w+|archivi\w*|turni|sondaggi\w*|classific\w+|tabellon\w+|grafic\w+|magazzin\w+|traduttor\w+|filtr\w+|notific\w+)")
_FRA = r"(?: (?!e?-?mail\b|messagg|letter|cartell|bigliett|fogli|sms\b|testo\b|post\b)[^\s.?!]+){0,4}?"      # non «scrivimi una mail con il codice che…»
_RE_DA_PROGRAMMARE = re.compile(
    rf"\b(?:ri)?scriv(?:i|imi|ici|e|er(?:e|mi|ci|lo|esti|ebbe)|iamo)\b{_FRA} codice (?:per (?!(?:il |la |lo |l'|i |gli |le )?{_DA_USARE})|che (?!{_NON_VERBO})|in \w|di un(?:a|o)? (?!{_DA_USARE})|di un'|per un)|"
    rf"\b(?:fammi|fai|faresti|fare|farmi|si fa|crea(?:mi|re|rmi)?|genera(?:mi|re|rmi)?|prepar\w+|svilupp\w+|costrui\w+|realizz\w+|voglio|vorrei|vorremmo|serve|servirebbe|bisogno|dammi|dai|cerco|manda(?:mi|rmi)?|continu\w+|complet\w+)\b"
    rf"{_FRA} codice (?:che (?!{_NON_VERBO})|che (?:mi|ci) (?:avvis\w+|mandi|dica|ricordi|calcoli|faccia|mostri|permetta|aiuti|scarichi|ordini|conti)\b|per (?!{_ENTRARE})\w+(?:[aei]re|rre)\b|(?:di|per) (?:un[ao]? |un'|il mio |la mia |il |la |l'|quest[ao] )?(?:\w+ )?{_PROGRAMMINI}\b)|"
    r"\b(?:ho|abbiamo|mi (?:hanno|ha)) (?:scritto|fatto|creato|preparato) (?:un|questo|del) codice (?:per|che|in|di)\b|\bcodice (?:per|che) [^?!]{0,80}\bme l[oa] (?:sistem|corregg|aggiust|rived|controll|miglior|complet|riscriv)")
# Quello che si fa solo a un programma: migliorarlo, commentarlo, cercarci un errore, raccontare che cosa combina.
_RE_CI_LAVORA = re.compile(
    r"\b(?:corregg\w+|miglior\w+|complet\w+|ottimizz\w+|commenta(?:re|mi|rmi)?|riscriv\w+|continu\w+|accorci\w+|velocizz\w+|semplific\w+|ripul\w+|pulisc\w+|pulire|riordin\w+|convert\w+|finisc\w+|finire|testa(?:re|mi)|rived\w+)"
    r"(?: (?:pure|bene|un po'|tu|meglio|per favore|anche|tutto|mi|solo|please)){0,2}(?: (?:il|questo|sto|quel))?(?: (?:mio|tuo|suo))? codice\b|"
    rf"\bmio codice (?:per (?!{_ENTRARE})\w+(?:[aei]re|rre)\b|che (?!{_NON_VERBO}))|\bcodice (?:[^\s.?!]+ ){{0,6}}?che (?:sto|stiamo|stavo) (?:scriv|facendo|prepar|svilupp)|"
    r"\b(?:grafica|aspetto|stile|struttura|logica|leggibilita|velocita) (?:di|del) (?:questo |mio )?codice\b|\bnel (?:mio )?codice (?:a|devo|posso|voglio|vorrei|c'e|manca|ho (?:messo|scritto|aggiunto))\b|"
    r"\b(?:controll\w+|guard\w+|veder\w+) il mio codice\b|\bti (?:incoll|copi|alleg)\w* (?:qui |sotto )?(?:tutto )?(?:il|un pezzo di|parte del) codice\b|\baiut\w+ (?:col|con il|nel) codice\b|"
    r"\bcodice che (?:(?:mi|ci) hai (?:dato|scritto|fatto|preparato|passato)|gestisc\w+|controlla|calcola|ordina|legge|salva|conta|genera|aggiorna|scarica|converte|filtra|somma|confronta|disegna)\b|"
    r"\b(?:aggiung\w+|togli\w*|rimuov\w+)\b(?: [^\s.?!]+){0,9}? (?:al|nel|dal) (?:mio |tuo |suo |questo )?codice\b|"
    r"\b(?:cambia\w*|modific\w+|sistem\w+|aggiust\w+|adatt\w+)\b(?: [^\s.?!]+){0,4}? codice\b[^?!]{0,80}\b(?:cosi|in modo)\b")
_RE_NE_PARLA = re.compile(
    r"\b(?:error[ei]|bug|baco|problem[ai]|difett[oi]|righe?|pezz[oi]|blocc(?:o|hi)|parte|esempi[oo]?|linguaggi[oo]?) (?:nel|nei|del|di|sul) (?:mio |tuo |suo |questo |sto )?codice\b|"
    r"\bcodice (?:sorgente|semplic\w+|funzionant\w+|pulit\w+|commentat\w+|di esempio|d'esempio|(?:del|della) (?:mi[ao] )?(?:sito|pagina|blog|gestionale))\b|\bversion[ei] del(?: mio)? codice\b|"
    r"\bcodice (?:(?!che\b)[^\s.?!]+ ){0,6}?(?:mi |gli |ci |lo |la |li )?(?:calcola|manda|ordina|mostra|salva|conta|stampa|invia|aggiorna|scarica|genera|restituisc\w+|crash\w*|gira|compila|legge|somma|ripete|duplica|va in \w+|si (?:chiude|ferma|impalla|pianta|incanta)|"
    r"non (?:compila|gira|si avvia|stampa|restituisce)|e (?:troppo )?(?:lento|lungo|brutto|disordinato|ripetitivo|illeggibile|rotto|incasinato))\b|"
    rf"\b(?:spieg\w+|comment\w*|trasform\w+|sistem\w+|aggiust\w+|modific\w+|cambia\w*|complet\w+|analizz\w+|aggiung\w+|cap(?:ire|isco)|controll\w+|guard\w+)\b(?: [^\s.?!]+){{0,4}}? codice (?:di|del|dell'|della|dello) ?(?:quest[ao] |un[ao]? |un'|mi[ao] )?{_PROGRAMMINI}\b|"
    r"\b(?:cosa|che) (?:cosa )?fa(?:ccia)? (?:di preciso )?(?:quest[oi]|sto|il|quel) (?:pezzo di )?codice\b|\b(?:browser|server|database|funzion[ei]|variabil[ei]|riga \d+|loop|macro|automatizz\w+|programmazione|programmator\w+|sviluppator\w+|informatica|senza (?:\w+ )?comment[oi])\b")
# Segni piu' deboli: valgono se niente fa pensare a un codice da usare.
_RE_SUL_PROGRAMMA = re.compile(
    r"\b(?:(?:ri)?scriv(?:i|imi|er(?:e|mi|lo|esti|ebbe)|iamo)|fammi|mi fai|genera(?:mi|re)?|crea(?:mi|re)?|mostrami|spieg\w+|comment\w*|sistem\w+|aggiust\w+|trasform\w+|traduc\w+|tradur\w+|modific\w+|complet\w+|rend(?:i|ere|imi)|"
    r"analizz\w+|test(?:are|a|ami)|esegu\w+|lanci\w+|compil\w+|aggiung\w+|cambia(?:re|mi|ndo)?|cap(?:ire|isco)|riduc\w+|ridurre|divid\w+|separ\w+|provo|provato|copiato|incoll\w+)\b(?: [^\s.?!]+){0,6}? codice\b|"
    r"\b(?:nel|al|del|sul|sto) (?:mio |tuo |suo )?codice\b(?! (?:che|di|per)\b)")
_RE_FA_IL_CODICE = re.compile(r"\b(?:fammi|fai|fare|farmi|crea\w*|genera\w*|scriv\w+|prepar\w+|sistem\w+|aggiust\w+|cambi\w+|modific\w+|aggiung\w+|complet\w+|controll\w+)\b" + _FRA + r" codice\b")
_RE_INTORNO_SITO = re.compile(r"\b(?:sit[oi]|app|pagin[ae]|gestionale|blog|botton[ei]|pulsant[ei]|form|menu|schermat[ae]|excel)\b")
_RE_SOLDI_ALLA_BANCA = re.compile(r"\b(?:banc\w+|bonific\w+|iban|bic|soldi|conto|pagament\w+|estero|svizzera)\b")   # con queste parole «swift» e' il codice della banca…
_RE_SWIFT_LINGUAGGIO = re.compile(r"\b(?:in swift|app|programm\w+|funzion\w+|kotlin|xcode|iphone|ios)\b")            # …e con queste il linguaggio per le app
_RE_INDOVINELLO = re.compile(r"\b(?:indovinell\w+|rompicap\w+|enigm\w+|trabocchett\w+|quesit\w+|logic[ao]|problema di)\b")
_RE_NUMERO = re.compile(r"\d+(?:[.,]\d+)*|\bmezz[oa]\b|\b(?:doppio|triplo|meta)\b")
_RE_QUANTO_TEMPO = re.compile(
    r"\bquant[oiea] (?:\w+ )?(?:ci (?:si )?(?:vuol\w*|vogliono|vorr\w+|mett\w+|impieg\w+|sta\b|stanno)|tempo|dur\w+)\b|\bin quanto\b|\bquant[ie] (?:giorni|mesi|ore|minuti|settimane|anni) (?:ci|di|servono|bisogna|devo\w*|prima|dopo)\b")
_RE_COL_CALENDARIO = re.compile(r"\bquant[ie] (?:giorni|settimane|mesi|anni|ore) (?:mancan\w+|mancher\w+|passan\w+|sono passat\w+|ci sono)\b")   # «quanti giorni mancano a Pasqua»: li conta il calendario
_RE_ETA_E_DATE = re.compile(
    r"\b(?:ho|ha|hanno|avevo|aveva|di|da|compi\w+) \d{1,3} (?:anni|mesi)\b|\b\d{1,2}(?:enne| (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))\b|\b(?:19|20)\d\d\b")


_VUOTO = " " * 30   # al posto del nome tolto: «crea un codice sconto per il mio sito» non deve diventare «crea un … sito»


def _che_codice(r: str) -> int:
    """2: il codice di un programma; 1: forse. -1: un codice per entrare, pagare o farsi riconoscere. 0: non si capisce, o non se ne parla."""
    if not _RE_PAROLA_CODICE.search(r):
        return 0
    senza_nome, senza = _RE_COL_SUO_NOME.sub(_VUOTO, r), _RE_ALTRO_CODICE.sub(_VUOTO, r)
    if _RE_PAROLA_CODICE.search(senza_nome) and (_RE_DA_PROGRAMMARE.search(senza_nome) or _RE_CI_LAVORA.search(senza_nome)
                                                 or "scont" not in r and _RE_FA_IL_CODICE.search(senza_nome) and _RE_INTORNO_SITO.search(r)):
        return 2
    if _RE_PAROLA_CODICE.search(senza) and _RE_NE_PARLA.search(senza):
        return 2
    if senza != r or _RE_CODICE_DA_USARE.search(r):
        return -1
    return 1 if _RE_SUL_PROGRAMMA.search(senza) else 0


# «Agriturismo con piscina vicino Siena per due notti quanto viene»: e' un prezzo da trovare. Per un conto usciva «54 × 2 = 108 €», senza il nome di un posto (30/12/2026).
_RE_PREZZO_DI_UN_POSTO = re.compile(
    r"^(?!.*\d ?(?:€|euro\b))(?!.*\b(?:a testa|divid\w*|divis[oi]|moltiplic\w*|\d+ (?:per|x) \d+)\b)(?=.*\b(?:agriturism\w|hotel|alberg\w{1,3}|b&b|ostell\w|campegg\w{1,2}|villagg\w{1,2}|resort|ristorant\w|trattori\w|pizzeri\w|osteri\w|terme|spa|stabiliment\w|piscin\w|palestr\w|"
    r"dentist\w|notai\w|avvocat\w|commercialist\w|idraulic\w|elettricist\w|meccanic\w|gommist\w|parrucchier\w|barbier\w|estetist\w|fabbr\w|caldai\w|tagliando|revisione|trasloc\w{1,4}|imbianchin\w)\b)(?=.*\b(?:a|ad|in|vicino|zona|da) \w{3,}).*\bquanto (?:mi |ci |si )?(?:vien\w|vengono|verrebbe|prend\w{1,3}|vogliono|chied\w{1,3})\b")


# «Biglietti acquario di Genova famiglia due adulti e due bambini» → una lettera da spedire. Quelli d'ingresso si comprano, quelli d'auguri si scrivono (30/12/2026).
_RE_BIGLIETTI_DA_COMPRARE = re.compile(
    r"^(?!.*\b(?:scriv|prepar|compon|crea|invent|fammi)\w*).*\bbigliett[oi] (?!(?:d'|di |per )(?:auguri|invito|natale|ringraziament\w+|compleanno|ricordo|scuse|condoglianz\w+|nozze)|da (?:mettere|attaccare|lasciare|scrivere|dare))(?:(?!(?:mamma|papa|nonn\w|zi[oa]|maestr\w|amic\w|colleg\w|client\w|sposi|marito|moglie|figli\w|bambin\w)\b)[\w']{1,16} ){0,4}?"
    r"(?:[a-z]{1,5}')?(?:acquari|zoo|muse|parc|gardaland|mirabilandia|colosse|uffizi|vatican|teatr|cinema|stadi|concert|partit|mostr|terme|funivi|traghett|tren|aere|autobus|pullman|bus\b|metro|castell|galleri|duomo|scavi|pompei|bioparco|planetari|circo|musical|lotteria|fiera|salone)")


def _non_puo_essere(r: str, grezzo: bool, numeri_prima: bool) -> set[str]:
    """I campi che una parola sola farebbe scegliere per sbaglio: il codice che non e' un programma, il conto senza numeri."""
    fuori = set()
    if not grezzo and _che_codice(r) < 0:
        senza = _RE_ALTRO_CODICE.sub(_VUOTO, r)
        if not any(regola.search(senza) for c, _, regola in _REGOLE if c == CODICE):
            fuori.add(CODICE)
    if "swift" in r and _RE_SOLDI_ALLA_BANCA.search(r) and not _RE_SWIFT_LINGUAGGIO.search(r):
        fuori.add(CODICE)
    if _RE_PREZZO_DI_UN_POSTO.search(r):
        fuori.add(CONTI)
    if _RE_BIGLIETTI_DA_COMPRARE.search(r):
        fuori.add(TESTO)
    if not numeri_prima and not _RE_INDOVINELLO.search(r) and not _RE_COL_CALENDARIO.search(r):
        numeri = cifre(r)
        if not _RE_NUMERO.search(numeri) or _RE_QUANTO_TEMPO.search(r) and len(_RE_NUMERO.findall(_RE_ETA_E_DATE.sub(" ", numeri))) < 2:
            fuori.add(CONTI)
    return fuori


_PRECEDENZA = (TRADUZIONE, CODICE, RIASSUNTO, AZIONE, TESTO, CONTI, DELICATO, DECISIONE, IDEE, ATTUALITA, PROCEDURA,
               CHIACCHIERA, DOMANDA)
_REGOLE = [(c, p, re.compile(r)) for c, p, r in _REGOLE_TESTO]
_REGOLE_SALUTE = [r for c, _, r in _REGOLE if c == DELICATO and any(s in r.pattern for s in ("febbre", "tachipirina", "suicid", "pronto soccorso"))]
# Sui testi originali (con maiuscole e segni): il codice incollato e i messaggi di errore.
_RE_CODICE_GREZZO = re.compile(
    r"```|</?[a-z]+[^<>\n]*>|\b(?:def|function|class|public|const|let|var)\s+\w+\s*[(={:]|\bSELECT\b.+\bFROM\b|=>|;\s*$|"
    r"\bfor \w+ in \w+|\bprint\(|\bimport \w+|\b[A-Z]\w+(?:Error|Exception)\b", re.M | re.S)
_RE_CIFRE = re.compile(r"\d")
# Domande che, con un testo incollato, chiedono di spiegarlo in poche parole.
_RE_CHE_DICE = re.compile(r"\b(?:(?:che|cosa) (?:vogliono|vuole|(?:hanno|ha) deciso|(?:mi |ci )?(?:stanno |sta )?(?:chied|dic)(?:e|ono|endo)|vuol dire|significa|devo (?:fare|portare|pagare))|"
                          r"riguarda anche|non (?:ci )?(?:capisco|ho capito))\b")
# Un'ora, una data e un contratto d'affitto non sono conti: «alle 15:30», «entro il 28/12», «ho un 4+4».
_RE_NON_CONTI = re.compile(r"\b[0-2]?\d:[0-5]\d\b|\b(?:il|dal|al|del|entro|fino al|on|el|le|am) \d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b|\b(?:un|contratto) (?:4 ?\+ ?4|3 ?\+ ?2)\b")
_RE_QUANTO = re.compile(r"\b(?:quant|cuant|combien|wie ?viel|how (?:much|many|long))|\bquando\b|\bche (?:ora|giorno)\b")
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


# Le parole che stanno in ogni testo di una lingua: bastano per capire se un testo incollato e' in un'altra lingua.
_LINGUA = [frozenset(x.split()) for x in (
    "il gli che di per non sono ho della nel alla un anche con si le dal mi cosa come",
    "the and you is are of for with your we have this that will to please my it was what how can do not if but",
    "el los las que y para por hay usted pero muy es mi una como esto este",
    "les des est vous nous pour avec dans votre une pas je et du mon que ce qui ca",
    "der die das und ist nicht sie ich mit ein eine wir zu den mein was wie bitte")]


def _lingue(testo: str) -> list[int]:
    """Quante parole tipiche di ogni lingua di _LINGUA ci sono (la prima e' l'italiano)."""
    parole = re.findall(r"[^\W\d_]+", _piatto(testo[:600]))
    return [sum(p in lingua for p in parole) for lingua in _LINGUA]


def _straniero(richiesta: str, testo: str) -> bool:
    """Il testo incollato e' in una lingua diversa da quella di chi scrive."""
    quante, sua = _lingue(testo), _lingue(richiesta)
    i = max(range(1, len(quante)), key=quante.__getitem__)
    return quante[i] >= 4 and quante[i] > quante[0] and sua[i] <= sua[0]


# Nei messaggi lunghi conta la frase in cui si chiede: il resto e' il racconto di come stanno le cose («la farmacia di turno
# qual e'? il bambino ha la febbre…» chiede un orario, non una cura).
_RE_FRASI = re.compile(r"(?<=[.!?…])\s+|\n+|(?<=:)\s+")
_LUNGO = 110


def _cosa_chiede(r: str) -> tuple[str, str]:
    """(le frasi in cui si chiede qualcosa, il resto del racconto) di un messaggio scritto di suo pugno."""
    if len(r) < _LUNGO:
        return r, ""
    frasi = [f.strip() for f in _RE_FRASI.split(r) if f.strip()]
    chiede = [bool(_RE_CHIEDE.search(f)) for f in frasi]
    if not any(chiede):
        quante = _lingue(r)
        if quante[0] < 3 or quante[0] < max(quante[1:]):  # i comandi delle altre lingue qui non si conoscono
            return r, ""
    return "\n".join(f for f, si in zip(frasi, chiede) if si), "\n".join(f for f, si in zip(frasi, chiede) if not si)


def _punti(messaggio: str) -> tuple[dict[str, int], str, str]:
    richiesta, incollato = _dividi(messaggio)
    r = _piatto(richiesta)
    chiesto, racconto = (r, "") if incollato else _cosa_chiede(r)
    punti: dict[str, int] = {}
    for c, p, regola in _REGOLE:
        if not regola.search(chiesto):
            if not racconto or not regola.search(racconto):
                continue
            p //= 2
        if p:
            # Due regole dello stesso campo si rinforzano, ma la seconda conta meta': dieci parole vaghe non battono un verbo.
            punti[c] = max(punti.get(c, 0), p) + (min(punti.get(c, 0), p) + 1) // 2 if c in punti else p
    if _RE_CODICE_GREZZO.search(richiesta) or "```" in incollato:
        punti[CODICE] = punti.get(CODICE, 0) + 6
    elif incollato and len(_RE_CODICE_GREZZO.findall(incollato)) >= 2:
        punti[CODICE] = punti.get(CODICE, 0) + 6
    if (che := _che_codice(r)) == 1:
        punti[CODICE] = max(punti.get(CODICE, 0), 7)
    elif che == 2:
        punti = {c: min(p, 4) for c, p in punti.items() if c != CODICE} | {CODICE: max(punti.get(CODICE, 0), 11)}   # «scrivi il codice per mandare le mail»: ne' una mail ne' un'azione
    in_cifre = cifre(r) if len(r) < 600 else r   # «ottanta euro, il venti per cento in meno»
    if _RE_CALCOLO.search(_RE_NON_CONTI.sub("", in_cifre)) and len(r) < 200:
        punti[CONTI] = punti.get(CONTI, 0) + 5
    elif len(re.findall(r"\d+(?:[.,]\d+)?", in_cifre)) >= 3 and _RE_QUANTO.search(chiesto):
        punti[CONTI] = punti.get(CONTI, 0) + 4
    if not incollato and racconto and not chiesto:
        punti[CHIACCHIERA] = punti.get(CHIACCHIERA, 0) + 4  # racconta e basta
    if incollato:
        if punti.get(RIASSUNTO, 0) < 8 and _straniero(richiesta, incollato):
            punti[TRADUZIONE] = punti.get(TRADUZIONE, 0) + 8
        # Un testo incollato con una richiesta che non dice altro («cos'e' questa roba?», «leggi») e' da riassumere.
        if max(punti.get(TESTO, 0), punti.get(TRADUZIONE, 0), punti.get(CODICE, 0)) < 7:
            punti[RIASSUNTO] = punti.get(RIASSUNTO, 0) + (8 if _RE_CHE_DICE.search(r) else 4)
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
# significato 96%. Erano quasi tutti corti: sui messaggi lunghi (110 lettere e piu') lo stesso giorno l'esame di Jack ha fatto
# vedere che si sbagliava piu' della meta' delle volte. Coi 78 lunghi mai visti (campione.json, «lunghi») si e' passati
# da 32 a 59 giusti senza il significato, e da 21 a 4 quelli dati per sicuri e sbagliati.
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
    r = _piatto(richiesta)[:300]
    if not _RE_QUANTO.search(r):
        r = _RE_NON_CONTI.sub(" ", r)  # «ci vediamo alle 21:00» non e' un conto, «se parto alle 8:15 a che ora arrivo?» si'
    r = re.sub(r"\d", "0", r)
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


def _giudizio(messaggio: str, vettore=None, numeri_altrove: bool = False, di_programmi: bool = False) -> tuple[str, float, int]:
    """(campo, quanto e' probabile da 0 a 1, punti delle regole per quel campo) guardando solo questo messaggio. numeri_altrove: i numeri
    del conto possono essere in un allegato o in quello che ha scritto prima; di_programmi: si stava gia' parlando di un programma."""
    punti, r, incollato = _punti(messaggio)
    fuori = _non_puo_essere(_piatto(messaggio[:_MASSIMO]) if incollato else r, di_programmi or bool(_RE_CODICE_GREZZO.search(messaggio)), numeri_altrove)
    punti = {c: p for c, p in punti.items() if c not in fuori}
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
    insieme = _logprob([v + peso * punti.get(c, 0) if c not in fuori else -1e3 for c, v in zip(CAMPI, _logprob(voti))])
    i = max(range(len(CAMPI)), key=insieme.__getitem__)
    return CAMPI[i], math.exp(insieme[i]), punti.get(CAMPI[i], 0)


# «Sì», «ok», «no» dopo «Vuoi procedere?» rispondono a Jack: non sono chiacchiere (22/12/2026: al «si» Jack ha salutato).
_RE_DICE_SI = re.compile(r"^(?:si+|yes|yep|yeah|sure|oui|ja|claro|sim|certo|certamente|esatto|confermo|procedi|vai|fallo|falla|falli|fai pure|"
                         r"d'accordo|ok(?:ay)?|va bene|perfetto)(?:[ ,.!]+(?:si+|certo|ok|va bene|vai|avanti|procedi|confermo|fallo|falla|falli|"
                         r"fai|pure|grazie|jack|per favore|please|subito|adesso|ora|tutt[eio]|esatto|perfetto|voglio|procedere))*[ .!]*$")
_RE_SI_CHIARO = re.compile(r"^(?:si+|yes|yep|yeah|sure|oui|ja|claro|sim|certo|certamente|confermo|procedi|fall[oaie]|fai pure|vai)\b")
_RE_DICE_NO = re.compile(r"^(?:no|nope|non|nein|nao)(?:[ ,.!]+(?:no|grazie|jack|lascia (?:stare|perdere)|non (?:farlo|importa|serve)))*[ .!]*$")
_RE_SI_OFFRE = re.compile(r"\bse (?:vuoi|preferisci|ti va|ti serve)\b|\bconferm\w+|\bdimmi (?:di )?si\b|\bprocedo\b")
_RE_BLOCCO_IN_FONDO = re.compile(r"(?<!\s)\s*+```[^`]*```\s*$")


def risponde_a_jack(messaggio, risposta) -> str:
    """«si» o «no» se il messaggio risponde alla domanda con cui Jack ha chiuso (`risposta`, l'ultima di Jack); se no «»."""
    if not isinstance(messaggio, str) or not isinstance(risposta, str) or len(messaggio) > 60:
        return ""
    fine = _RE_BLOCCO_IN_FONDO.sub("", risposta).strip()  # i pulsanti sotto la risposta non contano
    domanda = fine.rstrip("»”\")*_ ").endswith("?")
    if not domanda and not _RE_SI_OFFRE.search(_piatto(fine[-200:])):
        return ""
    r = _piatto(messaggio)
    if _RE_DICE_NO.match(r):
        return "no"
    # «Ok» e «perfetto» da soli dicono di si' solo a una domanda; dopo «se vuoi…» possono essere un semplice «ho capito».
    return "si" if _RE_DICE_SI.match(r) and (_RE_SI_CHIARO.match(r) or domanda and "grazie" not in r) else ""


_RE_VUOLE_I_DATI = re.compile(r"\b(?:mi (?:dici|dai|dica|servono|serve|servirebb\w+|racconti|scrivi)|dimmi|dammi|raccontami|scrivimi|ho bisogno di|quali? sono|qual e'?|(?:che )?cosa (?:hai|vuoi|vorresti|offri|chiedi|ci metto|vuoi dire|devo scriverci)|quanto (?:costa|chiedi)|come si chiama|per chi|a chi)\b")
_RE_VUOLE_ALTRO = re.compile(r"\?|\b(?:invece|lascia (?:stare|perdere)|non (?:mi )?serve piu|cambi(?:o|amo) (?:argomento|discorso)|un'altra cosa|altra domanda)\b")


def da_i_dati(messaggio, risposta) -> bool:
    """«Mi dici eta', studi, esperienze?» -> «ho 22 anni, diploma…»: sono i dati per il testo che aveva chiesto, che non c'e' ancora."""
    if not isinstance(messaggio, str) or not isinstance(risposta, str) or not 8 <= len(messaggio) <= 900 or "```testo" in risposta or len(risposta) > 1200:
        return False
    fine = _piatto(_RE_BLOCCO_IN_FONDO.sub("", risposta)[-400:])
    return "?" in fine and bool(_RE_VUOLE_I_DATI.search(fine)) and not _RE_VUOLE_ALTRO.search(_piatto(messaggio))


def nota_risposta(esito: str, risposta: str) -> str:
    """Da mettere accanto a un «sì» o a un «no»: a quale domanda risponde. Senza, un modello piccolo salutava."""
    if not esito:
        return ""
    fine = " ".join(_RE_BLOCCO_IN_FONDO.sub("", risposta).split())[-300:]
    cosa = ("ha risposto di si'. Se chiedevi il permesso di fare una cosa, falla adesso con lo strumento giusto, senza richiederlo; se era "
            "un'altra domanda, vai avanti da li'" if esito == "si" else "ha risposto di no: non fare quello che proponevi, e dillo in una frase")
    return f"\n\n[Nota automatica, non dell'utente: non e' un saluto. Avevi chiuso con «{fine}» e l'utente {cosa}.]"


def di_salute(messaggio: str) -> bool:
    """Il corpo, le medicine, l'umore: tra le cose delicate quelle dove Jack non propone mai niente a pagamento (a_fondo.py)."""
    piatto = _piatto(messaggio)
    return any(r.search(piatto) for r in _REGOLE_SALUTE)


# «Sei un robot?» lo chiede a Jack: nel manuale trovava il robot aspirapolvere (24/12/2026).
_RE_CHI_SEI = re.compile(r"^(?:ma |e |scusa,? ?|jack,? ?|tu |per caso )*(?:sei|saresti) (?:un |una |un' ?|davvero |proprio |veramente |per caso |solo |soltanto )*"
                         r"(?:robot|(?:chat ?)?bot|uman[oa]|persona|essere umano|macchina|intelligenza artificiale|computer|programma|a\.?i\.?|i\.?a\.?|reale|ver[oa])(?: ver[oa]| in carne e ossa| o (?:un[ao]? )?[\w ]{2,24})? ?[?!.]*$")


# «Bravo» a voce trovava don Abbondio e i bravi, «parli inglese?» i verbi modali (24/12/2026).
_RE_COMPLIMENTO = re.compile(r"^(?:ma |ok,? ?|jack,? ?|che |sei |sei stato |sei proprio |molto |davvero )*(?:brav[oaie]|bravissim[oa]|ottimo|perfetto|grande|grandioso|forte|fortissimo|gentile|gentilissimo|un mito|un genio|un grande)"
                             r"(?: davvero| lavoro| jack| come sempre)*[ !.,]*$")
_RE_DI_LUI = re.compile(r"^(?:ma |e |jack,? ?|tu |ciao,? ?|scusa,? ?)*(?:(?:parli|capisci|sai|conosci) (?:anche |bene |l'|il |lo )*(?:italiano|inglese|francese|spagnolo|tedesco|portoghese|arabo|cinese|russo|rumeno|napoletano|siciliano|dialetto|altre lingue)"
                        r"|come (?:va|stai|ti chiami|ti senti)(?: oggi)?|chi sei|quanti anni hai|dove (?:vivi|sei)|how are you(?: today| doing)?|who are you)[ ?!.]*(?:jack)?[ ?!.]*$")


def e_un_saluto(messaggio: str) -> bool:
    """Un saluto, un grazie, un complimento, «sei un robot?» o «parli inglese?» e basta: non serve altro per capirlo."""
    testo = _piatto((messaggio or "")[:80]).strip()
    return any(r.search(testo) for r in (_RE_SALUTO, _RE_CHI_SEI, _RE_COMPLIMENTO, _RE_DI_LUI))


def testo_per_il_significato(messaggio: str) -> str:
    """Il testo di cui calcolare il vettore: la richiesta con l'inizio del testo incollato (come negli esempi)."""
    richiesta, incollato = _dividi((messaggio or "").strip())
    return " ".join(f"{richiesta} {incollato[:260]}".split())[:800]


def _sicurezza(p: float) -> int:
    return 2 if p >= 0.8 else 1 if p >= 0.5 else 0


# Il suo testo in un altro tono, coi due punti prima: «scrivilo in modo piu' educato: …», «fallo suonare meno arrabbiato: …», «togli le ripetizioni: …». Quello che
# c'e' dopo i due punti (vigili, rimborsi, riunioni) portava altrove (24/12/2026).
_RE_RIFARE = re.compile(r"^(?:.{0,30}\b)?(?:(?:(?:ri)?scriv\w*|riformul\w*|dill[oa]|fall[oa]|rend(?:il[oa]|imel[oa]|erl[oa])|rendi(?= piu| meno| quest| (?:il|la|l') ?(?:testo|frase|messaggio|mail|email|lettera|annuncio|risposta|post|bio))|cambial[oa]|mettil[oa])\b.{0,40}\b(?:piu|meno|in modo|in tono|con un tono|dando del|dal tu)\b[^:?!.]{0,60}:"
                        r"|togl\w+ (?:tutte )?(?:le|queste) ripetizion\w+[^:]{0,40}:)")
# «Più deciso. mi scuso sempre e non mi pagano», e sotto il messaggio: sembrava una chiacchiera, e Jack parlava della fattura invece di riscriverlo (24/12/2026).
_RE_ALTRO_TONO = re.compile(
    r"^\W*(?:(?:ciao|jack|ok|no|ma|pero|e|puoi|potresti|mi|me|l[oa]|farl[oa]|fall[oa]|rendil[oa]|renderl[oa]|rendere|vorrei|vorrei che fosse|voglio|fammel[oa]|scrivil[oa]|riscrivil[oa]|scrivimel[oa]|dimmel[oa]|un po'?|un pochino|molto|ancora|"
    r"questo|questa|messaggio|testo|mail|email|va|reso|resa|e'?|sia|cosi)[ ,.:;]+){0,6}"
    r"(?:(?:piu|meno|troppo) (?:formal|gentil|elegant|professional|semplic|educat|cortes|calm|pacat|arrabbiat|aggressiv|decis|ferm[aoie]\b|dirett|serio|seri[ae]\b|amichevol|affettuos|simpatic|scorrevol|umil|sdolcinat|melens|convincent|incisiv)\w*\b(?! (?:di me|in me)\b)|"
    # «Troppo freddo in camera» e «piu' lungo il Po» parlano d'altro: qui dopo l'aggettivo la richiesta e' finita
    r"(?:piu|meno|troppo) (?:cort|brev|lung|chiar|dur|fredd|cald|sicur|secc)\w*(?=\W*$|\s*[.,;!?(]| (?:e|ma|per favore|possibile|grazie|se puoi|che puoi)\b)|"
    r"(?:accorcia|allunga|riscrivi|riformula|migliora)(?:mi|me)?(?:l[oaie])?\b(?! (?:il|la|i|le|un|una) (?!testo|messaggio|mail|email|frase|frasi|lettera|annuncio|risposta|post|bio|discorso))|"
    r"sistema(?:(?:mi|me)?l[oaie]\b|(?:mi)? (?:quest[oa]|il|la|l[ae] mi[ao]|il mio) (?:testo|messaggio|mail|email|frase|lettera|annuncio|risposta|post|bio|discorso)\b))")


def in_altro_tono(messaggio: str | None) -> bool:
    """Comincia da come lo vuole («più gentile», «troppo lungo, accorcialo»), e sotto o dopo c'e' il testo da rifare."""
    testo = (messaggio or "").strip()
    m = re.search(r"[\n:«\"“]", testo[:172])
    corpo = testo[m.end():].strip() if m else ""
    if not m or m.start() < 3 or len(corpo) < 25 or not _RE_ALTRO_TONO.search(comando := _piatto(testo[:m.start()])):
        return False
    if _nudo_e_forse_altro(comando, corpo, bool(_RE_DI_ALTRI.match(piano := _piatto(corpo[:400] + "\n" + corpo[-200:])) or _RE_CHIUDE_UN_TESTO.search(piano))):
        return False
    return m[0] != ":" or not (corpo.endswith("?") and len(corpo) < 110 and "," not in corpo[:40])   # «piu' semplice: come si calcola la media?» chiede altro


# Il comando sta da solo, sopra o sotto il testo: «dimezzalo», «mettilo in bella», «lo mando così?», «cosa rispondo?». Le parole che non conosceva facevano un
# riassunto, e il messaggio di chi scrive diventava un elenco di punti; «correggi» e basta restava senza la forma delle correzioni (24/12/2026).
_COMANDO_CORTO, _TESTO_VERO = 90, 60   # lettere
_PRIMA_DEL_COMANDO = (r"^\W*(?:(?:ciao|jack|ok|ecco|senti|scusa|per (?:favore|piacere)|e|ma|no|allora|adesso|ora|poi|puoi|potresti|riesci a|riusciresti a|mi|me|ce|l[oa]|mel[oa]|vorrei|voglio|mi serve|dovresti|devi|"
                      r"un po'?|solo|anche|quest[oa]|il|la|mio|mia|messaggio|testo|mail|email|lettera|post|annuncio|tutto|secondo te|dici che)[ ,.:;!]+){0,7}")
_SUL_TESTO = r"(?:test|messaggi|mail|email|letter|post\b|annunci|discors|rispost|bio\b|fras|tem[ai]\b|bozz)"
_RE_RIFALLO = re.compile(
    _PRIMA_DEL_COMANDO + r"(?:"
    r"(?:accorc|dimezz|asciug|snell|sfolt|string|ritocc|aggiust|abbell|ammorbid|addolc|alleggeri|smorz|riscriv|riformul|rielabor|semplific|allung|ampli|arricch|miglior|sistem|rid(?:uc|ur)|tagli|rif[ae]|modific|sforbici)"
    r"(?:\w{0,9}?(?:l[oa]|mel[oa])\b|(?:i|ia|a|isci|la)?\b(?=\W*$|, | (?:un (?:po|pochino|poco)\b|di (?:molto|un|qualche|almeno)\b|meglio|bene|tutto|parecchio|molto|qualcosa|qualche (?:parola|frase|riga)|(?:a|della) meta|(?:il|la|sto|sta|quest[oa]) (?:mi[oa] )?" + _SUL_TESTO + r")))|"
    r"scritt[oa] meglio|(?:mett|scriv|dill|butt)\w* (?:\w+ ){0,2}?(?:in bella|meglio|bene\b|giu bene|in (?:un )?(?:italiano|modo|tono|forma|maniera)|con (?:un )?tono|piu |meno |come se)|"
    r"(?:fa(?:i|llo|lla|mmel[oa]|rl[oa]|nne|mmene)|fammi|rend\w+|crea(?:mi|ne)?|dammi|dammene|preparami|scrivi(?:mi|ne)?) (?:\w+ ){0,3}?(?:versione|piu |meno |un (?:sms|messaggio|whatsapp|post)\b|una (?:mail|email|frase sola|riga sola))|"
    r"(?:una? |la )?versione (?:piu |meno |molto )?(?:cort|brev|lung|formal|semplic|gentil|sintetic|professional|informal|elegant|simpatic|alleggerit|ridott)\w*|"
    r"(?!.*\b(?:lista|promemoria|calendario|agenda|spesa|sveglia|suoneria|rubrica|carrello|volume|luce|foto|macchi\w+)\b)(?:(?:togli|leva|elimina|cancella|rimuovi)(?:mi|ci|gli)? (?:tutt[ei] )?(?:le|i|gli|la|il|lo|l'|quell\w+|un|una|qualche)\b|(?:aggiung(?:i|ici|imi|icela|erci)|inserisci(?:ci)?|mettici|mettigli)\b(?=.{3}))|"
    r"(?:al|in) (?:femminile|maschile|plurale|singolare|passato|presente|futuro|prima persona|terza persona|seconda persona)\b|(?:dagli|dalle|dando|dai|usa|usando|passa\w* a) (?:il |del |al )?(?:lei|tu|voi)\b|"
    r"(?:(?:con|in|a) )?(?:la )?meta(?: (?:lunghezza|parole|spazio|righe))?\W*$|(?:cambia\w* (?:il |di )?|(?:un )?altro )tono\b)")
_RE_IN_ALTRA_FORMA = re.compile(r"\b(?:traduc\w+|tradur\w+|riassu\w+|sintesi|sintetizz\w+|elenco|tabella|schema\w*|punti|parafras\w+|coniug\w+|analisi|in (?:inglese|francese|tedesco|spagnolo|portoghese|rumeno|romeno|arabo|cinese|russo|ucraino|albanese|latino|dialetto|\w{3,9}ese))\b")
_RE_LO_CORREGGI = re.compile(
    _PRIMA_DEL_COMANDO + r"(?:corregg(?:i|ilo|ila|imi|imel[oa]|ere|erl[oa]|ermel[oa])\b(?=\W*$|[,.;!?]| (?:e|per favore|tutt\w+|solo|anche|se|eventuali|gli|l'|la (?:gramm|punt|mia)|le virgole|quest[oa]|sto|sta|(?:il|la) (?:mi[oa] )?" + _SUL_TESTO + r"))|(?:controlla|verifica|rileggi|controlli|verifichi|ricontrolla)(?:mi|l[oa]|mel[oa])?(?=\W*$| (?:gli errori|l'italiano|la grammatica|l'ortografia|se (?:ci sono|e giust|e corrett|e scritt)|per favore|grazie|quest[oa]|il testo|la mail|il messaggio))|"
    r"(?:dai|dacci|daresti|dare) un'occhiata|ci sono (?:\w+ )?errori|(?:togli|leva|trova)\w* (?:gli|tutti gli|eventuali) errori|errori\?|senza errori\W*$|(?:e )?scritt[oa] (?:giust[oa]|corrett\w+|in italiano))")
_RE_VA_BENE_COSI = re.compile(
    _PRIMA_DEL_COMANDO + r"(?:(?:e )?(?:un po'? )?(?:troppo|poco|abbastanza) (?:formal|informal|elegant|professional|semplic|educat|cortes|scortes|aggressiv|decis|dirett|seri[oaie]\b|amichevol|affettuos|sdolcinat|melens|convincent|incisiv|sfacciat|insistent|arrogant|brusc|polemic|cattiv)\w*\?|"
    r"(?P<forse>(?:va|andrebbe|vada|andra) bene\b(?! (?:se|che|quando|per il \d|domani|oggi|alle)\b)|l[oa] posso (?:mandare|inviare|spedire|pubblicare)\b(?! (?:indietro|in|per)\b)|(?:puo|potrebbe) andare\b|ci sta\?|e (?:ok\b|chiar[oa]\b|adatt[oa]\b|giust[oa]\b|corrett[oa]\b|(?:troppo|abbastanza|poco) \w+|esagerat)|(?:troppo|poco) \w+\?|(?:sembro|risulto|suono|sono(?: stat[oa])?) (?:troppo|un po'?|abbastanza) \w+\?)|"
    r"(?:come|ti) suona\b|suona (?:bene|male|strano|meglio)|si capisce\b|e (?:scritt[oa] bene|comprensibil|educat|maleducat|offensiv|aggressiv)|(?:mando|invio|spedisco|pubblico) cosi\b|(?:mando|invio|spedisco|pubblico)\?|"
    r"posso (?:mandar|inviar|spedir|pubblicar)l[oa]\b(?! (?:indietro|in|per)\b)|(?:che |cosa |che cosa )?(?:cambieresti|miglioreresti|toglieresti|aggiungeresti|correggeresti|modificheresti)\b)")
_RE_MIO_TESTO = re.compile(r"\b(?:quest[oa]|sto|sta|il mio|la mia) " + _SUL_TESTO)
_RE_COSA_RISPONDO = re.compile(
    _PRIMA_DEL_COMANDO + r"(?:(?:che|cosa|che cosa|come|e) ?(?:gli |le |ci |vi |li )?(?:rispondo|rispondiamo|(?:posso|potrei|dovrei|devo|conviene|mi conviene) rispond\w+|scrivo|riscrivo)\b|rispondi(?:gli|le|amogli)?\b(?! (?:solo|si o no|in (?:una|due|poche|tre)|alle?|con)\b)|"
    r"(?:aiutami a|mi aiuti a|aiuto a) risponder\w*|(?:fammi|scrivi(?:mi|gli|le)?|prepara(?:mi)?|dammi|suggerisci(?:mi)?|mi (?:scrivi|prepari|fai|suggerisci|dai|serve)|serve|butta(?:mi)? giu) (?:una|la|qualche|due) (?:bella |breve )?risposta\b(?! (?:giust|corrett|esatt|a quest)))")
_RE_CHIUDE_UN_TESTO = re.compile(r"\b(?:saluti|distinti|cordiali|cordialmente|grazie(?: mille| tante| in anticipo| ancora)?|a presto|a dopo|un abbraccio|un saluto|buona (?:giornata|serata|domenica)|baci|la saluto|ti saluto|attendo|resto in attesa)\b[^\n]{0,40}$")
_RE_NUDO = re.compile(r"^\W*(?:(?:un po'?|un pochino|molto|ancora|e|ma|lo vorrei|la vorrei)[ ,]+){0,2}(?:piu|meno|troppo) (?P<come>\w+)\W*$")   # «più corto» e basta: puo' essere la tenda, o il caffe'
_RE_E_MIO = re.compile(r"\b(?:serv\w+|vorrei|voglio|cerco|ho bisogno|consigli\w*|come (?:faccio|si fa)|cosa (?:faccio|posso|devo))\b")
_RE_LO_PUOI = re.compile(r"^\W*(?:(?:ciao|jack|me|e|ma|scusa|senti)[ ,]+){0,3}(?:me )?l[oa] (?:puoi|potresti|riesci a|riusciresti a|sapresti) (?:accorc|dimezz|asciug|snell|sfolt|string|ritocc|aggiust|abbell|ammorbid|addolc|alleggeri|riscriv|riformul|rielabor|semplific|allung|ampli|arricch|miglior|sistem|ridur|tagli|rifar|modific)\w*(?: (?:un (?:po|pochino)|meglio|bene|per favore|tutto)\W{0,3})*\W*$")


def _nudo_e_forse_altro(comando: str, corpo: str, a_qualcuno: bool, staccato: bool = True) -> bool:
    """«Troppo freddo», «più corta» da soli: col messaggio a qualcuno e' il tono, se no puo' essere la camera o la tenda."""
    if a_qualcuno or not (m := _RE_NUDO.search(comando)):
        return False
    return not staccato or m["come"].startswith(("cald", "fredd", "dur", "secc", "sicur")) or corpo.endswith("?") or bool(_RE_E_MIO.search(_piatto(corpo[:600])))


def _comando_e_testo(testo: str) -> list[tuple[str, str, bool]]:
    """(comando, testo, staccato) come possono stare nel messaggio: la prima riga, l'ultima, prima dei due punti, o in fondo sulla stessa riga."""
    righe = [r for r in testo.split("\n") if r.strip()]
    coppie = [(righe[0], "\n".join(righe[1:]), True), (righe[-1], "\n".join(righe[:-1]), True)] if len(righe) > 1 else []
    if m := re.match(r"[^:\n«\"“]{3,90}(?::|(?=[«\"“]))", testo[:120]):
        coppie.append((m[0], testo[m.end():], True))
    corpo, coda = _stacca_la_coda(testo)
    if coda:
        coppie.append((coda, corpo, False))
    return [(c.strip(" \n:\"«»“”"), t.strip(" \n\"«»“”"), staccato) for c, t, staccato in coppie if 1 < len(c.strip()) <= _COMANDO_CORTO and len(t.strip()) >= _TESTO_VERO]


def comando_sopra(messaggio: str | None) -> str:
    """Lo stesso messaggio col comando in testa, quando sta da solo nell'ultima riga: «…testo… / traducilo in tedesco». "" se non e' cosi'."""
    testo, _, sotto = (messaggio or "").strip().rpartition("\n")
    return f"{sotto.strip()}:\n{testo.strip()}" if len(testo.strip()) >= _TESTO_VERO and 1 < len(sotto.strip()) <= _COMANDO_CORTO else ""


# «Senti, sono tre settimane che non rispondi. […] Marco», e sotto «è troppo duro?» (24/12/2026): senza «ciao» ne' «saluti» Jack l'ha preso per se'. La firma in fondo, o una
# parola per chiamare qualcuno e poi il «tu», dicono che e' un messaggio.
_RE_FIRMA = re.compile(r"(?:[.!?…]\s{1,3}|\n\s{0,3})[A-ZÀ-Ý][a-zà-ÿ]{2,14}(?: (?:e )?[A-ZÀ-Ý][a-zà-ÿ]{2,14})?\s*$")
_RE_CHIAMA = re.compile(r"^(?:senti|ascolta|guarda|scusa\w*|ehi|ei|oi|amore|tesoro|mamma|papa|allora|raga\w*)\b(?! jack)")
_RE_COL_TU = re.compile(r"\b(?:ti|te|tu|tuo|tua|tuoi|tue|hai|sei|fai|vai|stai|devi|vieni|rispondi|vuoi|vi|voi|vostr\w+)\b")   # «puoi», «dimmi» e «fammi» si dicono anche a Jack


def _e_un_messaggio(corpo: str, piatto: str) -> bool:
    """Il testo e' scritto per qualcuno: comincia col saluto, finisce coi saluti o con la firma, o chiama una persona e le da' del tu."""
    firma, col_tu = _RE_FIRMA.search(corpo[-60:]), _RE_COL_TU.findall(piatto)
    return bool(_RE_DI_ALTRI.match(piatto) or _RE_CHIUDE_UN_TESTO.search(piatto) or firma and not _NON_E_UNA_FIRMA.match(firma[0].strip(" .!?…\r\n"))
                or _RE_CHIAMA.match(piatto) and len(col_tu) >= 2 and any(p not in ("ti", "te", "tu") for p in col_tu))


def sul_suo_testo(messaggio: str | None) -> str:
    """Che cosa vuole fare col testo che ha messo, se lo dice in poche parole sopra o sotto: "rifare", "correggere", "parere", "rispondere". "" se non e' cosi'."""
    testo = (messaggio or "").strip()
    if not _TESTO_VERO + 3 < len(testo) <= 20_000 or "```" in testo:
        return ""
    for comando, corpo, staccato in _comando_e_testo(testo):
        r, t = _piatto(comando), _piatto(corpo[:400] + "\n" + corpo[-200:])
        if _RE_IN_ALTRA_FORMA.search(r) or len(re.findall(r"[a-z]{3,}", t)) < 8 or len(_RE_CODICE_GREZZO.findall(corpo[:2000])) >= 2:
            continue
        a_qualcuno = _e_un_messaggio(corpo, t)
        if _RE_COSA_RISPONDO.match(r):
            return "rispondere"
        if (m := _RE_VA_BENE_COSI.match(r)) and (a_qualcuno or _RE_MIO_TESTO.search(r) or not m["forse"] and not corpo.endswith("?") and not _RE_E_MIO.search(t)):
            return "parere"
        if _RE_LO_CORREGGI.match(r):
            return "correggere"
        if (_RE_RIFALLO.match(r) or _RE_LO_PUOI.match(r)) and (a_qualcuno or not corpo[:1].islower()) or _RE_ALTRO_TONO.search(r) and not re.search(r"\btroppo \w+\?$", r) and not _nudo_e_forse_altro(r, corpo, a_qualcuno, staccato):
            return "rifare"
    return ""


# «… Così non va. Elena», «Grazie, Marta», o l'ultima riga «Aldo del secondo piano».
_RE_LA_FIRMA = re.compile(r"(?:\n\s{0,3}(?P<riga>[A-ZÀ-Ý][a-zà-ÿ']{2,14}(?: (?:[A-ZÀ-Ý][\wà-ÿ'.]{0,14}|e|del|della|dell'\w+|dal|di|al|il|la|\d{1,3}|(?:prim|second|terz|quart|quint|ultim)o|piano|scala|interno|condominio)\b){0,4})|"
                          r"[.!?…,]\s{1,3}(?P<fine>[A-ZÀ-Ý][a-zà-ÿ']{2,14}(?: (?:e )?[A-ZÀ-Ý][a-zà-ÿ']{2,14})?))\W*$")
_NON_E_UNA_FIRMA = re.compile(r"(?i)(?:grazie|salut|ciao|buon|cordial|distint|attend|resto|fammi|fatemi|dimmi|rispond|bac[io]|auguri|cosi\b|così|basta|scus|addio|amen|aiut|help|ok|boh|mah|uffa|niente|peccato|ecco|fine\b|cioè|insomma|natale|pasqua|ferragosto|(?:lune|marte|mercole|giove|vener)d|sabato|domenica)")


def chi_firma(messaggio: str | None) -> str:
    """Il nome con cui finisce il messaggio di cui chiede un parere. "" se non c'e'."""
    for comando, corpo, _staccato in _comando_e_testo((messaggio or "").strip()):
        if _RE_VA_BENE_COSI.match(_piatto(comando)):
            m = _RE_LA_FIRMA.search(corpo[-90:])
            nome = (m["riga"] or m["fine"]).strip() if m else ""
            return "" if _NON_E_UNA_FIRMA.match(nome) else nome
    return ""


def il_comando(messaggio: str | None) -> str:
    """Le parole con cui chiede un parere sul suo testo («è troppo duro?»), senza il testo. "" se non ce ne sono."""
    for comando, _corpo, _staccato in _comando_e_testo((messaggio or "").strip()):
        if _RE_VA_BENE_COSI.match(_piatto(comando)):
            return " ".join(comando.split()).strip(" :«»\"")[:_COMANDO_CORTO]
    return ""


# «Un sms ai clienti: chiudiamo dal 5 al 12», «descrizione per vendere un tavolo: 160x90»: i numeri lo facevano sembrare un conto, «il regalo di compleanno» un'idea
# da trovare. Chi comincia dal genere di testo vuole il testo, se dice «scrivi», o se dopo c'e' cosa scriverci o quanto lungo (24/12/2026). «WhatsApp su un
# tablet», «avviso bonario a rate» e «biglietto per Milano» no: quelli si cercano.
_GENERE_DI_TESTO = (r"(?:bell\w+ |brev\w+ |piccol\w+ |cort\w+ )?(?:sms|messaggio|messaggino|whatsapp|mail|email|e-mail|pec|lettera|post|didascalia|caption|annuncio|descrizione|recensione|bio|"
                    r"cartello|avviso|circolare|volantino|slogan|discorso|ringraziamento|auguri|invito|dedica|presentazione)\b(?: (?!che\b|dell\w\b|del\b|dal\w*\b|dai\b)\w+){0,3}? (?:a|ai|al|alla|allo|agli|alle|per)\b")
_PRIMA_DI_CHIEDERE = r"^(?:(?:ciao|jack|scusa|senti|ok|allora|per favore|mi|puoi|potresti|riesci a)[ ,]+){0,3}"
_RE_UN_TESTO_PER = re.compile(
    rf"{_PRIMA_DI_CHIEDERE}(?:scriv(?:i|imi|ere|ici)|fammi|prepara(?:mi)?|crea(?:mi)?|mi serve|mi servirebbe|butta(?:mi)? giu|inventa(?:mi)?) (?:un[ao']? ?|il |la |gli |due |qualche )?{_GENERE_DI_TESTO}|"
    rf"{_PRIMA_DI_CHIEDERE}(?:un[ao']? ?|due |qualche )?{_GENERE_DI_TESTO}[^:]{{1,90}}(?::|\b\d+ (?:parole|caratteri|battute|righe)\b)|"
    rf"{_PRIMA_DI_CHIEDERE}un[ao']? ?{_GENERE_DI_TESTO}[^,]{{1,60}},|"
    # «Mail alla professoressa di matematica per chiedere un colloquio»: a qualcuno, e non una gia' mandata o che non parte.
    rf"{_PRIMA_DI_CHIEDERE}(?:un[ao']? ?|due |qualche )?(?:mail|email|e-mail|lettera|messaggio|messaggino|sms) (?:\w+ )?(?:a|ai|al|alla|allo|agli|alle|all')\b(?! (?:tutti|piu|numeri|un numero|chi non|mano|pagamento|tempo|comando)\b){_GIA_MANDATA}|"
    # «Annuncio affitto bilocale, 520 euro», «candidatura per fare la commessa: …», «trasforma questi appunti in una mail: …» (24/12/2026)
    rf"{_PRIMA_DI_CHIEDERE}(?:un[ao']? ?|mi serve un |scrivi(?:mi)? un |fammi un |prepara(?:mi)? un )?annuncio(?= )(?!.{{0,60}}\b(?:fals\w|truff\w+|sospett\w+|trovat\w|vist\w|lett[oa] (?:su|in|sul|online|ieri|oggi|da)|rispost\w|scadut\w)\b)(?=[^?]{{14,}}(?:,|:|\d))|"
    rf"{_PRIMA_DI_CHIEDERE}(?:mi serve |scrivi(?:mi)? |fammi |prepara(?:mi)? )?(?:una? |la |il )?(?:lettera di |mail di |email di )?(?:candidatura|autocandidatura)(?: spontanea)? (?:per|come|da|a|al|alla)\b(?!.{{0,60}}\b(?:scad\w+|entro|concors\w+|rifiutat\w|risposta)\b)|"
    rf"{_PRIMA_DI_CHIEDERE}(?:trasform\w+|convert\w+|metti(?:li|la|lo|mi)?|riscriv\w+|sistema(?:li|la|lo|mi)?|fai(?:ne|mi)?|ricavane|da)\b.{{0,70}}\b(?:in|come|diventare) (?:un[ao']? ?|forma di )(?:bell[ao] |brev[ea] )?(?:mail|email|e-mail|messaggi\w+|lettera|post|testo|comunicat\w|annuncio|avviso|invito|discorso)\b|"
    rf"{_PRIMA_DI_CHIEDERE}(?:.{{0,60}}[,;:.] )?fan+e (?:un[ao']? ?)(?:bell[ao] |brev[ea] )?(?:mail|email|e-mail|messaggi\w+|lettera|post|testo|comunicat\w|annuncio|avviso|invito|discorso)\b")


# «Come lo dico ai miei che lascio l'università?»: vuole un consiglio e le parole, non una lettera da copiare. «C'è qualcosa che non torna in questo
# programma?»: vuole gli sbagli, non un riassunto (voti del 24/12/2026). La forma la da' formato.speciale.
_RE_COME_DIRLO = re.compile(
    r"\b(?:come (?:(?:gli|gl|te|ce|ve)(?:e|ie)?l[oaie] (?:dico|spiego|comunico|confesso|annuncio|racconto|faccio (?:capire|sapere))|l[oa] (?:dico|spiego|comunico|confesso|annuncio) (?:a|ai|al|alla|agli|alle|all'|a mi\w+)\b|"
    r"(?:faccio|posso|potrei|dovrei|devo|conviene) (?:a |ad )?(?:dir(?:e|gli|le|glielo)|spieg\w+|comunic\w+|confess\w+|annunci\w+|far(?:e|gli|le) capire|chied(?:ere|ergli|erle) scusa)\b|"
    r"(?:gli |le )?(?:dico|spiego|comunico|confesso|annuncio) (?:di no )?(?:a|ai|al|alla|agli|alle|all'|che)\b|(?:gli |le )?dico di no\b|chiedo (?:scusa|un aumento|di uscire)\b)|"
    r"non so (?:proprio )?come (?:dir|spieg|comunic|confess|chied)\w+|(?:con (?:che|quali) parole|in che modo) (?:gli|le|lo|la|glielo|gliela|dico|spiego|chiedo|posso)\b|che (?:gli|le) dico\b|cosa (?:gli|le) dico\b)")
_RE_NON_DIRLO = re.compile(r"\b(?:in (?:inglese|francese|tedesco|spagnolo|portoghese|cinese|giapponese|arabo|russo|latino|dialetto|\w+ese)|(?:un|il|una|la) (?:messaggi\w+|mail|email|lettera|sms|whatsapp|bigliett\w+|discorso)|scriv\w+|traduc\w+|jack|a te|ti (?:dico|spiego|chiedo))\b")
_RE_CHE_NON_TORNA = re.compile(
    r"\b(?:c'?e'? (?:qualcosa|qualche cosa|niente|nulla) (?:che )?(?:non (?:torna|va|quadra)|di (?:strano|sbagliato))|(?:cos|cosa |che )(?:'e'?|e'?|c'e'?) (?:di sbagliato|che non (?:va|torna|quadra)) (?:in|nel|nell[ao']|con)\b|"
    r"(?:cosa|che cosa) non (?:torna|quadra)\b|(?:trov\w+|cerc\w+|vedi|ci sono|segnal\w+) (?:\w+ ){0,3}(?:contraddizion\w|incongruenz\w|cose che non (?:tornano|quadrano|vanno))|"
    r"(?:torna|quadra)(?:no)? (?:tutto|tutti i conti|i conti)\b)")


def come_dirlo(messaggio: str | None) -> bool:
    """Chiede come dire una cosa a qualcuno: serve un consiglio, e poi le parole."""
    piana = _piatto((messaggio or "").strip()[:500])
    return bool(_RE_COME_DIRLO.search(piana)) and not _RE_NON_DIRLO.search(piana)


def che_non_torna(messaggio: str | None) -> bool:
    """Ha messo un testo e chiede che cosa non torna: gli sbagli, non il riassunto."""
    testo = (messaggio or "").strip()
    return len(testo) > 70 and any(_RE_CHE_NON_TORNA.search(_piatto(x)) for x in (testo[:220], testo[-140:]))


# «Mi è arrivata la raccomandata il 10, quanti giorni ho per ritirarla?» non e' un conto e basta: servono la data, che cosa fare e che cosa succede dopo (24/12/2026).
_RE_ENTRO_QUANDO = re.compile(r"\bquant[oi] (?:tempo|giorni|settimane|mesi|anni|ore) (?:ho|abbiamo|ha|hanno|si ha|mi rest\w+|mi riman\w+|c'e|ci sono) (?:ancora |ancora di tempo |di tempo |a disposizione )?(?:per|prima)\b(?! (?:studia|legge|fini|arriva)\w+)|"
                              r"\bentro (?:quant[oi] (?:tempo|giorni|settimane|mesi|anni|ore)|quando|che (?:giorno|data))\b")

_RE_FAI = re.compile(r"\b(?:scriv|traduc|corregg|riassum|mand|rispond|riscriv|prepar|ricord|avvis|segna|mett|chied)(?:i|a|imi|ami|melo|mela|er\w*|ar\w*|ere|ila|ilo|igli|iamo)\b")


# «Cosa scrivo nel curriculum se non ho esperienza?» chiede un consiglio: riceveva un modulo di 330 parole pieno di parentesi (31/12/2026).
_RE_COSA_NEL_CV = re.compile(r"\W*(?:ma |e |ok )?(?:che )?cosa (?:ci )?(?:scrivo|metto|si (?:scrive|mette)|devo (?:scrivere|mettere)|posso (?:scrivere|mettere)) (?:nel|sul|in un) (?:mio )?(?:curriculum|cv)\b")


_RE_COLLOQUIO = re.compile(r"\b(?:colloqui\w*|intervista|esame orale|interrogazion\w+)\b.{0,160}\bdomand[ae]\b|\bdomand[ae]\b.{0,160}\b(?:colloqui\w*|esame orale|intervista)\b")


def campo(messaggio: str | None, prima: list[str] | tuple[str, ...] | str = (), allegato: bool = False,
          vettore=None) -> tuple[str, int]:
    """Il campo del messaggio e quanto e' sicuro (0, 1, 2). `prima`: i messaggi dell'utente nella stessa chat, dal piu'
    vecchio al piu' recente (bastano gli ultimi): un seguito tiene il campo di quello che continua. `allegato`: c'e' un
    file o un testo allegato (la richiesta corta «di che parla?» e' un riassunto anche senza testo incollato).
    `vettore`: il significato del messaggio, se c'e' (di testo_per_il_significato, vedi memoria_semantica.vettori)."""
    testo = (messaggio or "").strip()
    if not testo:
        return (RIASSUNTO, 1) if allegato else (CHIACCHIERA, 0)
    comincia = _piatto(testo[:200])
    if che := sul_suo_testo(testo):
        return DOMANDA if che == "parere" else TESTO, 2
    if len(testo) > 40 and (_RE_RIFARE.match(comincia) or in_altro_tono(testo)) or "?" not in testo[:160] and _RE_UN_TESTO_PER.match(comincia):
        return TESTO, 2
    if come_dirlo(testo) or che_non_torna(testo) or _RE_COSA_NEL_CV.match(comincia):
        return DOMANDA, 2
    if len(testo) <= 400 and _RE_COLLOQUIO.search(_piatto(testo)) and not re.search(r"\b(?:mail|e-mail|email|lettera|messaggio|scriv\w+)\b", comincia):   # «quali domande mi faranno al colloquio e come rispondo?»: consigli, non un testo da copiare
        return DOMANDA, 2
    if len(testo) <= 400 and not allegato and _RE_ENTRO_QUANDO.search(piatto := _piatto(testo)) and not _RE_FAI.search(piatto):
        return DELICATO, 2
    if not allegato and da_scrivere.vuole_un_testo(_piatto(testo[:2600])):   # il nome del testo e i suoi dati, senza «scrivi»
        return TESTO, 2
    precedenti = [prima] if isinstance(prima, str) and prima else [x for x in prima if x]
    nome, p, punti = _giudizio(testo, vettore, allegato or any(_RE_CIFRE.search(x) for x in precedenti[-6:]),
                               bool(precedenti) and bool(_RE_PAROLA_CODICE.search(comincia)) and _del_filo(precedenti) == CODICE)
    if nome == RIASSUNTO and punti < 7 and not allegato:   # c'e' un testo, e una richiesta che non conosce: la forma del riassunto sarebbe tirata a indovinare
        p = min(p, 0.7)
    if allegato and nome in (DOMANDA, CHIACCHIERA) and punti < 6:
        nome, p, punti = RIASSUNTO, 0.6, 6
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
