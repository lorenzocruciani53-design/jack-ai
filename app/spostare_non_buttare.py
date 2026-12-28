"""«Quelli scaduti spostali in una cartella Scaduti», e l'AI chiama «cestina» dicendo «li sposto» (AI vera, 28/12/2026, due volte su quattro).

L'app chiedeva la conferma del cestino, e un «sì» dato di fretta li buttava. Chi ha detto solo di spostare non ha detto di buttare: la domanda non arriva nemmeno.
Tace se l'utente ha parlato di buttare, togliere, cancellare o di cestino, se nel suo ultimo messaggio non c'e' nessuno spostamento, e per i file che ha fatto Jack. Solo regole, sul server."""
from __future__ import annotations

import re

from . import copie_inutili, pronti_file

_SPOSTA = re.compile(r"\b(?:spost\w{1,8}|trasferi\w{1,6}|archivi(?:a|ali|ale|alo|ala|are|ami)|mett(?:i|ere|ili|ile|ilo|ila|imi|imeli|imele|erli|erle)|riordin\w{1,5}|smist\w{1,5}|raggrupp\w{1,5}|sistem(?:a|ali|ale|are|ami)|"
                     r"move|put|sort|archive|verschieb\w{0,3}|deplace\w{0,3}|d[ée]place\w{0,3}|mueve\w{0,3}|mover|mova)\b", re.I)


def fermo(stato: dict, azione: str, a: dict, chiesto) -> str:
    """Perche' non si butta. "" = si va avanti, con la conferma di sempre."""
    testo, ultimo = str(chiesto or "")[:6000], str(stato.get("user_message") or chiesto or "")[:6000]
    if azione != "cestina" or not _SPOSTA.search(testo) or not _SPOSTA.search(ultimo) or copie_inutili.suo(stato, a):
        return ""
    for t in (testo, ultimo):
        if pronti_file._NEL_CESTINO.search(t) or any(not m["no"] for m in pronti_file._BUTTA.finditer(t)):
            return ""
    return ("NON FATTO: l'utente ha chiesto di spostarli, non di buttarli, e nel cestino non ci vanno. Rifai la chiamata con gli stessi file e azione «sposta», e in «in» la cartella che ha detto lui (se non c'e' la crea "
            "da sola). Se non ha chiesto di toccare questi file, lasciali dove sono e vai avanti.")
