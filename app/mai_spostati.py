"""«Foto spostate in Foto, appunti in Appunti», e i file sono ancora tutti dov'erano: Jack ha fatto solo le cartelle.

Provando con un'AI vera (26/12/2026), una cartella con dentro di tutto da dividere in cinque. La domanda «dove va ognuno» era rimasta senza risposta, l'AI ha creato le cinque cartelle, non ha spostato
niente, e nella risposta ha inventato pure gli esiti («PC1: Spostati 3 file…»). Aver creato una cartella bastava perche' passasse per vero.
- manca():  i file da dividere ci sono e non se n'e' mosso nessuno: la cartella si rilegge (lo fa l'app, e la domanda si rifa'). Vale anche per «li ho messi in Fatture» quando e' nata solo la cartella;
- verita(): se restano dov'erano, l'utente lo sa.
Solo regole. Le frasi si guardano in sei lingue."""
from __future__ import annotations

import re

from . import al_posto_suo, entro_quando, in_quale_cartella, la_vuole_adesso, lavoro_pc

_I = re.IGNORECASE
_MUOVONO = frozenset(("sposta", "copia", "rinomina", "estrai", "cestina", "comprimi", "annulla", "ripristina", "scrivi", "converti", "unisci", "dividi", "sposta_righe", "cambia_testo", "foglio", "stampa"))
_DICE = re.compile(r"\b(?:spostat|trasferit|smistat|suddivis|divis|raggruppat|archiviat|copiat|rinominat|eliminat|cancellat|cestinat|compress|estratt|riordinat|organizzat|sistemat)[oaie]\b|\bmess[oaie]\s+(?:in|nell|dentro|a posto|al loro)|\bin ordine\b|"
                   r"\b(?:moved|copied|renamed|sorted|organi[sz]ed|deleted|tidied|put into)\b|\b(?:verschoben|kopiert|sortiert|umbenannt|gel[öo]scht|aufger[äa]umt)\b|\b(?:d[ée]plac|copi|rang|tri|renomm|supprim)[ée]{1,2}s?\b|"
                   r"\b(?:movid|copiad|organizad|ordenad|renombrad|renomead|borrad|apagad|arrumad)[oa]s?\b", _I)
_NON = re.compile(r"\b(?:non|nessun\w{0,2}|niente|nulla|senza|ancora da|da spostare|vuoi|posso|puoi|se|not|\w{2,8}n['’]t|nothing|none|no|nicht|kein\w{0,2}|pas|aucun\w{0,2}|rien|n[ãa]o|nenhum\w{0,2}|ning[uú]n\w{0,2}|nada)\b", _I)
_CHIEDE = re.compile(r"\b(?:spost|mett|copi|rinomin|divid|smist|sistem|organizz|riordin|ordin|separ|archivi|raccogl|raggrupp|elimin|cancell|butt|cestin|comprim|move|put|copy|rename|sort|organi[sz]|tidy|group|delete|verschieb|sortier|ordn|leg|kopier|umbenenn|l[öo]sch|"
                     r"d[ée]plac|met|rang|tri|copi|renomm|supprim|muev|mov|pon|orden|organiz|coloc|arrum|renomb|renome|borra|apag)", _I)
# «I file non li ho ancora spostati», «sono rimasti dov'erano»: lo dice gia' da se'.
_AMMETTE = re.compile(r"\bnon\s{1,3}(?:(?:l|li|le|lo|la|ne|sono|ho|ancora|potuto|riuscit\w|a|stat\w|è|e')['’]?\s{0,3}){0,6}(?:spostat|spostar|mess|metter|mosso|mossi|copiat|divis|sistemat|fatt)|\b(?:rest|riman|rimast)\w{0,5}\s{1,3}(?:tutt\w\s{1,3})?(?:dov['’]|l[iì]\b|nella cartella)|"
                      r"\bancora\s{1,3}(?:tutt\w\s{1,3})?(?:da\s{1,3}(?:spostare|dividere|sistemare)|dov['’]|l[iì]\b)|\b(?:have not|haven['’]t|did not|didn['’]t|could not|couldn['’]t)\s{1,3}(?:yet\s{1,3})?(?:mov|sort|cop)|\bnicht\s{1,3}(?:verschoben|sortiert)|"
                      r"\bn['’]ai\s{1,3}pas\s{1,3}(?:encore\s{1,3})?(?:d[ée]plac|rang|tri)|\bno\s{1,3}(?:he|se han)\s{1,3}(?:movid|ordenad)|\bn[ãa]o\s{1,3}(?:movi|foram)", _I)


def segna(stato: dict, azione: str, esito: dict) -> None:
    """Dei file si sono mossi davvero: da qui in poi quello che dice lo guardano gli altri controlli."""
    if azione in ("sposta", "copia", "estrai", "annulla") and int(esito.get("quanti") or 0):
        stato["mosso_dei_file"] = True


def _solo_cartelle(stato: dict) -> bool:
    """Ai file dell'utente non e' successo niente: al massimo e' nata una cartella. Un comando, un clic o un'app collegata possono averli mossi senza che si sappia."""
    from . import fine_lavoro, verita   # solo qui: si appoggiano a tante altre
    return not (stato.get("mosso_dei_file") or stato.get("media") or stato.get("mandato_davvero") or _MUOVONO & set(stato.get("fatto_ai_file") or ()) or fine_lavoro._a_mano(stato)) and verita._cambiano(stato) <= {"pc_file_cambia"}


def _tocca_adesso(stato: dict, chiesto: str) -> bool:
    """In un lavoro a tappe spostare puo' essere quella dopo: «guarda che cosa c'e' in Scansioni», e poi «dividile»."""
    t = stato.get("tappe")
    return not t or t["ora"] >= len(t["tutte"]) - 1 or lavoro_pc.l_ha_chiesto("sposta", chiesto)


def da_dividere(stato: dict, intera: str, chiesto: str) -> dict:
    """{"cartella", "file"}: quella che l'app aveva cominciato a dividere, e dove non si e' mosso niente. {} = nessuna."""
    d = stato.get("da_dividere") or {}
    return d if d and len(d["file"]) >= 3 and _solo_cartelle(stato) and in_quale_cartella.vuole(intera) and _tocca_adesso(stato, chiesto) and not la_vuole_adesso.aspetta(stato) else {}


def per_scadenza(stato: dict, intera: str, chiesto: str) -> list[str]:
    """«Quelli scaduti spostali in Scaduti»: i file che dovevano muoversi, quando non se n'e' mosso nessuno. «Ho spostato li' i due file scaduti», e la chiamata non c'era (AI vera, 28/12/2026); intanto era nato il foglio,
    e _solo_cartelle taceva. [] = si sono mossi, o non si sa."""
    from . import fine_lavoro
    if stato.get("mosso_dei_file") or stato.get("mandato_davvero") or {"rinomina", "cestina", "comprimi"} & set(stato.get("fatto_ai_file") or ()) or fine_lavoro._a_mano(stato) or not _tocca_adesso(stato, chiesto):
        return []
    return entro_quando.da_spostare(stato, intera)


def detta(stato: dict, risposta: str, chiesto: str) -> str:
    """La frase che racconta un lavoro sui file, quando e' nata solo una cartella. "" = non la dice, o non gliel'ha chiesto."""
    if "crea_cartella" not in (stato.get("fatto_ai_file") or ()) or not _CHIEDE.search(chiesto[:6000]) or not _solo_cartelle(stato):
        return ""
    for frase in re.split(r"(?<=[.!?])\s+|\n", risposta[:20000]):
        if _DICE.search(frase[:1000]) and not _NON.search(frase[:1000]) and not frase.rstrip().endswith("?"):
            return " ".join(frase.split())[:150]
    return ""


def manca(stato: dict, risposta, intera: str, chiesto: str) -> str:
    """Sta per chiudere: che cosa resta da fare, con la lettura gia' scritta (la fa l'app: al_posto_suo.py). "" = niente."""
    if not isinstance(risposta, str) or any(al_posto_suo._sposta(c) for c in stato.get("da_fare_lei") or ()):   # dove vanno si sa gia': li sposta l'app fra un attimo
        return ""
    if d := da_dividere(stato, intera, chiesto):
        cartella, file = d["cartella"], d["file"]
        guarda = ("pc_file_leggi", {"azione": "elenca", "cartella": cartella})
        stato["manca_di_sicuro"] = [guarda]   # l'ha gia' guardata, ma adesso serve di nuovo
        if cartella in (stato.get("in_quale") or ()):
            stato["in_quale"].remove(cartella)
        return (f"In «{cartella}» ci sono ancora {len(file)} file da dividere, e non ne hai spostato nessuno" + (": hai fatto solo le cartelle" if "crea_cartella" in (stato.get("fatto_ai_file") or ()) else "")
                + f". Rileggi la cartella: {al_posto_suo.detta(guarda)}. Poi spostali con pc_file_cambia «sposta», una chiamata per ogni cartella. Se invece non c'e' niente da spostare, di' perche'.")
    if (fermi := per_scadenza(stato, intera, chiesto)) and not _AMMETTE.search(risposta[:20000]):
        return (f"L'utente ha chiesto di spostare {', '.join(f'«{f}»' for f in fermi[:20])}, e in questo lavoro non si e' spostato niente: sono ancora dov'erano. Te l'ha gia' chiesto, non serve il suo permesso: "
                "fallo adesso con pc_file_cambia, azione «sposta», nella cartella che ha detto lui, e poi rispondi.")
    if frase := detta(stato, risposta, intera):
        return f"Hai scritto «{frase}», ma e' nata solo una cartella vuota: ai file non e' successo niente. Quello che l'utente ha chiesto fallo adesso con pc_file_cambia; se non si puo', digli che cosa non hai fatto e perche'."
    return ""


def verita(stato: dict, risposta: str, intera: str, chiesto: str) -> str:
    """Gliel'ha detto il controllo, e risponde come se niente fosse."""
    if _AMMETTE.search(risposta[:20000]):
        return ""
    if d := da_dividere(stato, intera, chiesto):
        return f"Attenzione: ho creato le cartelle, ma i file non li ho spostati. Sono ancora in «{d['cartella']}»." if "crea_cartella" in (stato.get("fatto_ai_file") or ()) else f"Attenzione: i file non li ho spostati. Sono ancora in «{d['cartella']}»."
    if fermi := per_scadenza(stato, intera, chiesto):
        return f"Attenzione: non ho spostato {', '.join(f'«{f}»' for f in fermi[:20])}: {'è' if len(fermi) == 1 else 'sono'} ancora dov'{'era' if len(fermi) == 1 else 'erano'}."
    return "Attenzione: ho creato solo la cartella, i file non li ho toccati." if detta(stato, risposta, intera) else ""
