"""Il contratto dice «valgono le quote dell'Allegato B», e l'Allegato B nella cartella non c'e' (1/1/2027).

«Se disdico adesso quanto ci rimetto? Dimmelo preciso»: un'AI vera scriveva «600 €, tutta la caparra», e solo in fondo che il foglio con le quote mancava. Chi legge si ferma alla prima riga.
- manca_all_appello(): gli allegati nominati nelle carte e che non ci sono, solo se c'entrano con quello che l'utente chiede;
- nota():   lo dice all'AI, con quello che non si puo' sapere (prima l'app lo cerca per nome sul PC);
- manca():  la risposta non lo dice, o da' per certa una cifra che sta scritta solo li'. Una volta sola per cosa."""
from __future__ import annotations

import re

from .quale_riga import liscio

_NOME = r"(?:allegat[oi]|annex(?:es)?|appendic[ei]|schedules?|exhibits?)"
_QUALE = r"(?:[A-HL-Z]|[IVX]{1,4}|\d{1,2})"
_CITA = re.compile(rf"(?i:(?<!\bin )\b({_NOME})\s{{1,3}}(?:n\.?\s{{0,2}}|nr\.?\s{{0,2}}|lettera\s{{1,2}})?)[«\"“]?({_QUALE})(?![\w’'])(?:[»\"”]?\s{{0,2}}(?:,|\be\b|\bed\b|\band\b)\s{{0,2}}[«\"“]?({_QUALE})(?![\w’'.)]))?")
_VUOTE = set("quanto quanti quando adesso questo questa quello quella sono dimmi dimmelo preciso documenti cartella contratto carte altre della delle degli dello nella nelle negli prima dopo ancora sempre anche perche proprio giorni giorno mese anno festa sapere vorrei voglio devono devo posso fare fatto "
             "allegato allegati allegata scritto trovi trovo nostro nostra presente parte parti articolo punto pagina euro oggi domani pomeriggio mattina essere stato stata avevo prenotato prenota signora signor".split())
_NON_C_E = re.compile(r"\bmanc(?:a|ano|ante|ava|hi|herebbe)\b|\bnon (?:c'?\s?e'?|ce|e'?|l'ho|ho|lo vedo|lo trovo|si trova|compare|risulta|figura|era|trovo|vedo|sta|l'hai|hai)(?!\w)|\bassent\w|\bsenza\b|\bmissing\b|\bnot (?:there|included|in)\b|\bisn'?t\b")
_CERTO = re.compile(r"\b(?:perd(?:i|ete|erai|erete|eresti)|rimett(?:i|ete|erai|eresti)|penale|tratt(?:iene|engono|errann?[oa]?)|tengono|si tiene|ti costa|ti costera|devi pagare|dovrai pagare|pagherai|ti spetta(?:no)?|ti rimborsa(?:no)?|ti restituisc(?:e|ono)|you (?:will )?(?:lose|owe|pay)|cost you)\b")
_CIFRA = re.compile(r"(?:€|\beuro\b|\beur\b)\s{0,2}\d|\d[\d.,]{0,12}\s{0,2}(?:€|euro\b|eur\b|%|per cento)|\btutta la caparra\b|\b(?:niente|nulla)\b")
_FORSE = re.compile(r"\bpotr(?:est|ebb|a)\w*|\bforse\b|\brischi\w*|\bdi solito\b|\bin genere\b|\bdipend\w+|\bal massimo\b|\bfino a\b|\balmeno\b|\bnon (?:si|so|posso|lo|ti|e'?|c'?|vuol|signific|da|dice)(?!\w)|\bchied\w+|\bconferm\w+|\bipotesi\b|\bse (?:invece |il ristorante|sono loro|disdic\w+ loro|l'?allegato|nell'?allegato|trov\w+)|\bse lo trov|\?|\bmight\b|\bcould\b|\bup to\b|\bunless\b")


def _radici(t) -> set[str]:
    return {p[:4] for p in re.findall(r"[a-z]{5,}", liscio(t)) if p not in _VUOTE}


def _frase(t: str, i: int) -> str:
    """La frase che lo nomina, con quella prima e il titoletto del punto."""
    sopra = max(t.rfind("\n\n", 0, i), i - 500, 0)
    sotto = min((x for x in (t.find("\n\n", i), t.find(". ", i), t.find(".\n", i)) if x > 0), default=len(t))
    return " ".join(t[sopra:min(sotto + 1, i + 300)].split())


def e_qui(quale: str, testi: dict[str, str], nomi: str) -> bool:
    """C'e' il foglio: un file che si chiama cosi', o una pagina che comincia cosi' e poi continua."""
    if re.search(rf"(?i:{_NOME})[\s_.-]{{0,3}}(?i:n\.?\s{{0,2}})?(?i:{quale})(?![\w’'])", nomi):
        return True
    for t in testi.values():
        for m in re.finditer(rf"(?m)^[\W_]{{0,6}}(?i:{_NOME})\s{{1,3}}(?i:n\.?\s{{0,2}})?{quale}\b[^\n]{{0,100}}$", str(t)[:400_000]):
            dopo = [r for r in str(t)[m.end():m.end() + 1500].split("\n") if r.strip()][:3]
            if len(dopo) >= 2 and not any(re.match(rf"(?i)[\W_]{{0,6}}{_NOME}\b", r) for r in dopo[:2]):
                return True
    return False


def manca_all_appello(chiesto, testi: dict[str, str], nomi: str = "") -> list[dict]:
    """[{"quale": "B", "chi": il documento che lo nomina, "dice": la frase}] che non ci sono e che c'entrano con la domanda."""
    sue, trovati = _radici(str(chiesto or "")[:6000]), {}
    if not sue:
        return []
    nomi = "\n".join([nomi, *testi])
    for doc, t in testi.items():
        t = str(t)[:400_000]
        for m in list(_CITA.finditer(t))[:200]:
            inizio = t.rfind("\n", 0, m.start()) + 1
            if not re.sub(r"[\W_]", "", t[inizio:m.start()]):   # una riga che comincia cosi' e' il titolo, o la riga di un elenco
                continue
            for q in (m[2], m[3]):
                if q:
                    trovati.setdefault(q, []).append((doc, _frase(t, m.start())))
    fuori = []
    for q, dove in trovati.items():
        giusti = [(len(_radici(f) & sue), d, f) for d, f in dove]
        peso, doc, frase = max(giusti, key=lambda x: x[0])
        if peso and not e_qui(q, testi, nomi):
            fuori.append({"quale": q, "chi": doc, "dice": frase[:400], "nome": next(m[1] for m in _CITA.finditer(str(testi[doc])) if q in (m[2], m[3])).capitalize()})
    return fuori[:4]


def _detto(x: dict) -> str:
    n = {"allegati": "Allegato", "appendici": "Appendice"}.get(x["nome"].lower(), x["nome"])
    return f"{n} {x['quale']}"


def nota(stato: dict, chi: list[dict], cercato: bool = False) -> str:
    stato["allegato_che_manca"] = chi
    return "".join(f"\n\n(Dall'app, non dall'utente) MANCA UN FOGLIO: «{re.split(r'[\\/]', x['chi'])[-1]}» rimanda all'{_detto(x)} («{x['dice']}»), e l'{_detto(x)} qui non c'e'" + (": l'app l'ha cercato per nome anche nelle altre cartelle del PC" if cercato else "")
                   + ". Quello che sta scritto li' NON SI PUO' SAPERE: se la risposta dipende da quello, la prima riga dice proprio questo, e nessuna cifra presa da altri punti va data per sicura al suo posto. Poi che cosa e' certo dalle altre carte, a chi chiedere quel foglio e che cosa chiedere. "
                     "Non aprire programmi per cercarlo." for x in chi)


def _frasi(t: str) -> list[str]:
    return [f for r in re.sub(r"[*_`#]", "", t).split("\n") for f in re.split(r"(?<=[.!?;])\s+(?=[A-ZÈ«])", r) if f.strip()]


def manca(stato: dict, risposta) -> str:
    chi = stato.get("allegato_che_manca")
    if not chi or not isinstance(risposta, str) or not risposta.strip():
        return ""
    t = liscio(risposta[:20_000]).replace("’", "'")
    x = chi[0]
    if not stato.get("allegato_detto") and not any(_NON_C_E.search(t[max(0, m.start() - 170):m.end() + 170]) for m in re.finditer(rf"\b(?:{_NOME})\W{{0,4}}{x['quale'].lower()}\b", t)):
        stato["allegato_detto"] = True
        return f"l'{_detto(x)}, a cui il documento rimanda proprio per questo («{x['dice'][:240]}»), non c'e' fra le carte, e non gliel'hai detto. Ridai la risposta cominciando da li': che cosa non si puo' sapere senza quel foglio, che cosa e' certo, a chi chiederlo e che cosa chiedere"
    certa = next((f for f in _frasi(risposta[:20_000]) if _CERTO.search(l := liscio(f).replace("’", "'")) and _CIFRA.search(l) and not _FORSE.search(l)), "")
    if certa and not stato.get("allegato_cifra"):
        stato["allegato_cifra"] = True
        return f"hai scritto «{' '.join(certa.split())[:200]}» come cosa sicura, ma quella cifra sta nell'{_detto(x)}, che non c'e': cosi' l'utente si ferma a quella. Ridai la risposta per intero: nella prima riga che quanto e' non si puo' sapere, perche' manca l'{_detto(x)}; le altre cifre solo per quello che sono"
    return ""
