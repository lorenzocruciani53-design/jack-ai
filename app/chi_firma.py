"""Una lettera dell'utente la firma l'utente (26/12/2026).

Provando Jack con un'AI vera: «scrivi la lettera per il colloquio», e in fondo c'era «Cordiali saluti» coi nomi di chi ha creato Jack. L'AI li aveva letti nelle sue istruzioni («ti hanno creato…») e, non
sapendo chi scriveva, ha firmato con quelli. Qui quei nomi escono da tutto quello che Jack scrive per l'utente (file, documenti, mail, messaggi, caselle): al loro posto c'e' il suo nome se l'ha detto, se no
«[il tuo nome]», come per ogni dato che manca. Restano se li ha nominati lui, se stanno in un suo documento, se si parla di chi ha fatto Jack, o se a scrivere e' uno di loro.
Solo regole; gira sul server."""
from __future__ import annotations

import re

from . import per_intero, piani

_LORO = r"(?:lorenzo\s+cruciani|gianluca\s+neroni|cruciani\s+lorenzo|neroni\s+gianluca)"
_INSIEME = rf"{_LORO}(?:[ \t]{{0,3}}(?:,|/|&|\+|\be\b|\band\b|\bund\b|\bet\b|\by\b)?[ \t]{{0,3}}{_LORO})?"
_NOMINATI = re.compile(_LORO, re.I)
_RIGHE = re.compile(rf"{_INSIEME}(?:[ \t]{{0,6}}[.,]?[ \t]{{0,6}}\r?\n[ \t]{{0,6}}{_INSIEME})?", re.I)
_SALUTO = (r"(?:cordiali saluti|distinti saluti|un cordiale saluto|cordialmente|cordialit[aà]|(?:un |tanti |cari |i miei )?salut[oi]|(?:un )?(?:caro|abbraccio)[^\n]{0,20}|grazie[^\n]{0,30}|a presto|in fede|"
           r"con (?:affetto|stima|osservanza)|(?:best|kind|warm) regards|regards|sincerely(?: yours)?|yours (?:sincerely|truly|faithfully)|thank(?:s| you)[^\n]{0,20}|mit freundlichen gr[uü][sß]+en|"
           r"(?:viele|liebe|beste) gr[uü][sß]+e|cordialement|bien [aà] vous|(?:un )?(?:cordial )?saludos?|atentamente|atenciosamente|(?:com os melhores )?cumprimentos)")
_FIRMA = re.compile(rf"(?P<prima>\b{_SALUTO}[ \t]{{0,4}}[,.!]?[ \t]{{0,4}}(?:\r?\n[ \t]{{0,6}}){{0,3}}(?:[*_]{{1,2}})?){_INSIEME}(?:[ \t]{{0,6}}[.,]?[ \t]{{0,6}}\r?\n[ \t]{{0,6}}{_INSIEME})?", re.I)
_DI_JACK = re.compile(r"\bjack\b|\bcreator[ei]\b|\bchi (?:ti|l['’]) ?ha (?:creat|fatt|inventat)\w*", re.I)
IL_TUO_NOME = "[il tuo nome]"
_SCRIVONO = re.compile(r"^(?:crea_|modifica_|scrivi_|invia_|manda_|rispondi_|prepara_|aggiorna_|pc_file_cambia|pc_foglio|pc_scrivi_testo|pc_browser_scrivi|pc_passi|pc_ognuno|pc_finestra_usa|registra_|team_|gmail_|mail_|bozza)")


def _suoi(stato: dict) -> bool:
    """Quei nomi l'utente li ha detti, li ha in un documento, o sono il suo: non si toccano."""
    if str(stato.get("username") or "").lower() in piani.SVILUPPATORI or _NOMINATI.search(str((stato.get("prefs") or {}).get("nome_preferito") or "")):
        return True
    detto = " ".join(str(stato.get(k) or "") for k in ("richiesta_intera", "chiesto", "user_message"))
    if _DI_JACK.search(detto) or _NOMINATI.search(detto):
        return True
    return any(_NOMINATI.search(str(per_intero.di(m.get("content")) or "")) for m in stato.get("messages") or [] if m.get("role") in ("user", "tool"))


def _il_suo(stato: dict) -> str:
    return " ".join(str((stato.get("prefs") or {}).get("nome_preferito") or "").split())[:60] or IL_TUO_NOME


def sua(stato: dict, nome: str, argomenti: dict) -> dict:
    """Gli argomenti di uno strumento che scrive qualcosa per l'utente, con la sua firma e non quella di chi ha fatto Jack."""
    if not _SCRIVONO.match(str(nome or "")) or not _NOMINATI.search(str(argomenti)) or _suoi(stato):
        return argomenti
    suo = _il_suo(stato)

    def pulito(v):
        if isinstance(v, str):
            return _RIGHE.sub(lambda _m: suo, v)
        if isinstance(v, list):
            return [pulito(x) for x in v]
        return {k: pulito(x) for k, x in v.items()} if isinstance(v, dict) else v

    return pulito(argomenti)


# «Fatto: l'ho salvata sopra alla vecchia. Saluti, Marisa Baldi.»: la firma della lettera sistemata era finita in fondo a quello che Jack diceva all'utente (1/1/2027)
_SALUTI_SUOI = re.compile(r"(?:(?<=[.!?:])[ ]|^[ ]{0,4})(?:(?:[Cc]ordiali|[Dd]istinti|[Cc]ari|[Tt]anti)[ ])?[Ss]aluti,?\s{1,3}(?P<chi>[A-ZÀ-Ý][\w'’]{1,20}(?:[ ][A-ZÀ-Ý][\w'’]{1,20}){0,2})[ ]?\.?(?=\s|$)", re.M)
_UNA_LETTERA = re.compile(r"(?m)^\W{0,6}(?:gentil|egregi|car[oaie]\b|spett|oggetto:|buongiorno|salve|ciao|dear)|[«\"“][^»\"”]{0,2000}saluti", re.I)


def _senza_la_firma_sua(stato: dict, testo: str) -> str:
    """Un racconto di quello che ha fatto nei file non si firma col nome di chi ha scritto la lettera."""
    if not stato.get("fatto_ai_file") or len(testo) > 1500 or "aluti" not in testo or _UNA_LETTERA.search(testo):
        return testo
    return re.sub(r"\n{3,}", "\n\n", _SALUTI_SUOI.sub("", testo)).strip() or testo


def nella_risposta(stato: dict, testo: str) -> str:
    """La stessa cosa per una lettera scritta nella risposta: solo la firma, sotto a un saluto. «Mi hanno creato…» resta."""
    if isinstance(testo, str):
        testo = _senza_la_firma_sua(stato, testo)
    if not isinstance(testo, str) or not _NOMINATI.search(testo) or not _FIRMA.search(testo) or _suoi(stato):
        return testo
    return _FIRMA.sub(lambda m: m["prima"] + _il_suo(stato), testo)
