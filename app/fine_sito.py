"""«ucicinemas.it» non finisce con l'inglese «it», «verdolini.com» non e' il portoghese «com», «cinema.tv» non e' un televisore.

Le regole di Jack cercano parole, e la fine di un sito sembrava una parola: «guidami a vedere che film danno stasera su ucicinemas.it» per Jack rimandava a una cosa detta prima,
e dopo «Milano» tornava l'elenco di prima con la stessa domanda in fondo (AI vera, 30/12/2026). Chi decide dalle parole guarda la frase senza la fine dei siti: il nome resta."""
from __future__ import annotations

import re

FINI = "it|com|org|net|eu|info|tv|io|app|dev|co|me|ai|biz|gov|edu|shop|store|online|site|uk|de|fr|es|pt|ch|at|be|nl|us"
_UN_SITO = re.compile(rf"((?<![\w@])(?:https?://)?(?:[\w+-]{{1,63}}[.@]){{0,5}}[\w-]{{2,63}})\.(?:{FINI})(?![\w-]|\.\w)(?:(?:[/#:]|\?(?=[\w%-]{{1,40}}=))[^\s»\"”)\]]{{0,300}}(?<![?.,;:!]))?", re.I)


def senza(testo) -> str:
    """«su verdolini.it/orari quanto costa?» → «su verdolini quanto costa?». Anche gli indirizzi email. Il punto di domanda dopo un sito resta."""
    testo = testo if isinstance(testo, str) else str(testo or "")
    return _UN_SITO.sub(r"\1", testo) if "." in testo else testo
