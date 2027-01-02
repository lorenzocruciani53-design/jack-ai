"""«Ho sovrascritto Pasini… Devo sistemare subito»: e la risposta era finita li' (2/1/2027, con un'AI vera).

Se l'ultima risposta dice che c'e' ancora una cosa da fare o da rimettere a posto, e la deve fare Jack, torna indietro una volta: prima la fa, poi risponde.
- nota(stato, risposta):  la frase, e che cosa fare. "" = non lo dice.
Non valgono le domande, quello che dice di dover sapere o chiedere, i passi che toccano all'utente, e le parole di una lettera o di un testo scritto per lui. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_FARE = (r"(?:sistem|rimett|riscriv|ripristin|corregg|annull|rifar|rif[ao]|tolg|toglier|complet|finir|aggiung|scriver|inserir|spostar|rinominar|cancellar|eliminar|cambiar|modificar|aggiornar|registrar|mettere|metterl|compilar|riempir|salvar|crear|ordinar|copiar|"
         r"fix|restore|undo|finish|complete|add|write|move|rename|remove|put back)\w*")
_POI = r"(?:\s(?:quindi|solo|soltanto|ancora|subito|adesso|ora|poi|anche|prima|now|still|just)){0,3}"
_DEVO = re.compile(rf"(?:^|[,;:]\s|\b(?:e|ma|quindi|poi|adesso|ora|percio'|pero')\s)(?:devo|mi resta da|mi manca da|resta da|restano da|rimane da|rimangono da|i (?:still )?(?:need|have) to){_POI}\s(?:{_FARE})")
_ROVINATO = re.compile(r"\bho\s(?:\w{1,12}\s){0,3}?(?:sovrascritt|cancellat|sostituit|scritto sopra|eliminat|rovinat|pers)\w*\b.{0,160}?\b(?:era|erano|c'era|c'erano|gia'|per errore|sbagli\w+|non doveva\w*)\b|\bper (?:errore|sbaglio) ho (?:sovrascritt|cancellat|sostituit|scritto sopra|eliminat|rovinat|tolt|spostat)\w*")
_RIMESSO = re.compile(r"\bho\s(?:\w{1,12}\s){0,3}?(?:rimess|ripristinat|corrett|annullat|sistemat|riparat|riscritt)\w*|\b(?:tutto|adesso|ora) (?:e' )?(?:a posto|com'era|sistemato)\b|\bl'hai chiesto\b|\bcome (?:mi )?(?:hai )?chiesto\b")
_TOCCA_A_LUI = re.compile(r"\b(?:devi|dovresti|puoi|potresti|tocca a te|a mano|serve (?:un|il|la) tu[oa]|se vuoi|dimmi|fammi sapere)\b")


def _sue(risposta) -> str:
    """Le parole di Jack: senza citazioni, tabelle, riquadri e quello che ha scritto per l'utente."""
    t = re.sub(r"```.{0,8000}?(?:```|\Z)", " ", str(risposta or "")[:30_000], flags=re.S)
    t = "\n".join(r for r in t.split("\n") if not r.lstrip().startswith((">", "|")))
    return re.sub(r"«[^«»]{0,2000}»|“[^“”]{0,2000}”|\"[^\"\n]{0,600}\"", "«…»", t)


def nota(stato: dict, risposta) -> str:
    sue = _sue(risposta)
    if re.search(r"(?im)^\s*(?:oggetto|subject)\s*:|^\s*(?:gentil\w+|egregi\w*|spett\w*|car[oaie]|dear)\b[^.\n]{0,60},\s*$", sue):   # una lettera: «devo ancora completare la pratica» lo dice chi la firma
        return ""
    frasi = [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n", sue) if f.strip()][:200]
    trovata = ""
    for i, f in enumerate(frasi):
        p = liscio(re.sub(r"[*_`#]", "", f)).strip(" -•")
        if p.endswith("?") or _TOCCA_A_LUI.search(p):
            continue
        if _DEVO.search(p) or _ROVINATO.search(p) and not any(_RIMESSO.search(liscio(x)) for x in frasi[max(0, i - 1):]):
            trovata = f
            break
    if not trovata:
        return ""
    return (f"Hai scritto «{trovata[:200]}»: l'utente non deve leggere quello che ti resta da fare, lo devi fare tu, adesso, con gli strumenti. Se hai scritto sopra a qualcosa che c'era, rimetti com'era (pc_file_cambia con azione «annulla», o la casella col valore di prima), "
            "guarda che sia giusto, e fai la cosa nel modo corretto. Solo dopo rispondi, dicendo com'e' andata. Se davvero non si puo', di' che cosa non va e perche'.")
