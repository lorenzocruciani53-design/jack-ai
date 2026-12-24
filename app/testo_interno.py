"""Quello che un'AI scrive per se' e finisce nella risposta (22/12/2026).

Nel primo esame di Jack, al posto della risposta, si leggeva <|tool_call>call:{query: "prezzo biglietto…"}<tool_call|>: ogni tanto
le AI gratuite chiamano uno strumento scrivendolo nel testo, ognuna nel suo formato, e il servizio che le ospita non se ne
accorge. Qui:
- quel testo non si mostra mai, nemmeno mentre arriva a pezzi;
- se si riesce a leggere, la chiamata parte davvero, come se l'AI l'avesse fatta bene; se no «rotta» e' vero, e chi chiama fa
  riprovare. Se manca il nome dello strumento si indovina solo tra quelli che guardano e basta: mai un'azione;
- si toglie anche il ragionamento a voce alta in cima alla risposta («L'utente è vegetariano, proporrei…»);
- e gli appunti in inglese che la riserva piu' piccola ogni tanto lascia davanti alla risposta, in una chat in italiano
  («The son is 22, so… Let's produce final answer. Sì, è ancora…», terzo giro d'esame, 24/12/2026);
- e chi ragiona sulla forma da dare alla risposta con le parole delle istruzioni (formato.comincia_dal_modulo).

Dentro un blocco di codice, o quando chi scrive parla proprio di queste cose, non si tocca niente."""
from __future__ import annotations

import ast
import json
import re
import secrets

from . import formato

# Come comincia una chiamata scritta nel testo, in tutti i formati delle AI che usa Jack (e dei loro parenti).
INIZI = ("<tool_call>", "<|tool_call>", "<|tool_call|>", "<|tool_calls", "<tool_calls>", "<|tool_call_start|>", "<function=", "<function_call>",
         "<|function_call", "<start_function_call>", "<invoke name=", "[TOOL_CALLS]", "<|python_tag|>", "<|channel|>commentary", "to=functions.",
         "<｜tool", "```tool_code", "```tool_call")
_INIZIO = re.compile("|".join(re.escape(i) for i in sorted(INIZI, key=len, reverse=True)))
_PIU_LUNGO = max(map(len, INIZI))
# Con la chiamata senza nome («call:{query: …}»): il primo di questi a cui vanno bene gli argomenti. Guardano soltanto.
_SE_MANCA_IL_NOME = ("ricerca_web", "leggi_pagina_web", "meteo", "calcola", "prezzo_finanziario", "leggi_allegato")
_ALTRI_NOMI = {n: "ricerca_web" for n in ("web_search", "search", "google_search", "search_web", "browser.search", "cerca_web", "cerca_sul_web", "google")}
_MASSIMO = 8   # chiamate in una volta

_INVENTA_IL_RISULTATO = re.compile(r"<\|?tool_response|<｜tool▁output")   # si risponde da sola, invece di aspettare lo strumento

_APRE_CON_L_UTENTE = re.compile(r"\s*(?:L['’]utente|The user)\s")
# Chi ragiona a voce alta parla di se': «dovrei», «propongo». «L'utente chiede un rimborso» da solo e' un riassunto, e resta.
_FA_UN_PIANO = re.compile(r"(?i)\b(?:devo|dovrei|posso|potrei|(?:prop[oe]n|prepar|spieg|rispond|offr|us|cerc|cucin|scriv|chied|proced)(?:o|go|ho)|"
                          r"\w{2,}(?:erò|irò|arò|erei|irei|arei|rrei|rrò)|I (?:should|need|will|can|must)|I['’]ll|let me|we (?:need|should))\b")

# «L'utente vuole le dosi per quattro pizze.», e poi la risposta: e' la domanda ricopiata per se'. Se pero' gli hanno chiesto un riassunto, resta.
_L_UTENTE_VUOLE = re.compile(r"\s*(?:L['’]utente (?:vuole|vorrebbe|chiede|domanda|cerca|desidera|ha chiesto|ha bisogno|sta (?:chiedendo|cercando))|The user (?:wants|asks|asked|needs|is (?:asking|looking)))\b")
_CHIEDE_UN_RIASSUNTO = re.compile(r"(?i)\b(?:riassu\w+|sintes\w+|sintetizz\w+|di (?:che|cosa) parla|(?:che )?cosa (?:dice|chiede|vuole)|summar\w+)\b")

_INGLESE = re.compile(r"(?i)\b(?:the|is|are|and|need|user|should|of|for|that|this|we|they|he|she|answer|question|not|with|must|but|will|can|let|from|which|have|has|also|manual|says|then|explanation|maybe|provide|include)\b")
_ITALIANO = re.compile(r"(?i)\b(?:il|lo|la|gli|le|di|che|per|con|una|un|non|si|sono|del|della|dei|nel|al|alla|come|se|più|è|e|o|ma|sì|da|ti|tuo|tua|puoi|ho|hai|ha|ecco|certo|ciao|quando|quanto)\b")
# Parla di come rispondere: e' un appunto, non la mail in inglese che qualcuno ha chiesto.
_COME_RISPONDERE = re.compile(r"(?i)\bthe user\b|\b(?:we|I) (?:need|have|should|must|can|will)(?: to)? (?:respond|answer|format|say|state|mention|correct|follow|produce|craft|not mention|provide|give)\b|"
                              r"\b(?:direct|final) answer\b|\bso (?:the )?answer\b|\blet(?:'s|’s| me) (?:produce|write|answer|craft|format|think)\b|\bthe (?:manual|format|instructions?) (?:says?|also|is|are|requires?)\b|\bguidelines\b")
_VUOLE_L_INGLESE = re.compile(r"(?i)\b(?:ingles\w*|english|tradu\w+|translat\w+|american\w*|londra|london)\b")


def _senza_note(testo: str) -> str:
    """Le parole di chi scrive, senza le note dell'app che seguono tra parentesi quadre."""
    return re.split(r"\n\n\[(?=[A-ZÀ-Ý])", testo, maxsplit=1)[0]


def _dopo_gli_appunti(testo: str) -> str:
    """La risposta che viene dopo gli appunti in inglese: quello che c'e' dopo l'ultima frase in inglese. "" se non c'e'."""
    frasi = re.split(r"(?<=[.!?:;])(?=\s|[A-ZÀ-Ý«*#])|(?<=\n)", testo)
    ultima = -1
    for n, f in enumerate(frasi):
        e, i = len(_INGLESE.findall(f)), len(_ITALIANO.findall(f))
        if e >= 2 and e > i or e and not i:
            ultima = n
    coda = "".join(frasi[ultima + 1:]).strip()
    return coda if len(coda) >= 15 and _ITALIANO.search(coda) else ""


def _in_sospeso(testo: str) -> int:
    """Quante lettere in fondo potrebbero essere l'inizio di una chiamata: si mostrano un attimo dopo."""
    for n in range(min(len(testo), _PIU_LUNGO - 1), 0, -1):
        if any(i.startswith(testo[-n:]) for i in INIZI):
            return n
    return 0


class Filtro:
    """Come provider_ai.FiltroPensieri: metti(pezzo) da' quello che si puo' mostrare subito, fine() il resto. Poi chiamate()
    da' gli strumenti chiamati nel testo, e «rotta» dice che c'era una chiamata ma non si legge."""

    def __init__(self, messages=(), tools=None, risposta: bool = True) -> None:
        """risposta: e' per l'utente. Le chiamate di servizio (il revisore, un riassunto) possono cominciare con «L'utente…»."""
        self.messages, self.tools = messages or (), tools or []
        self.dentro = False          # e' cominciata una chiamata: da qui in poi non si mostra piu' niente
        self.finita = False          # si sta gia' inventando il risultato: il resto non serve
        self.scritta: list[str] = []
        self.attesa = ""
        self.in_testa = risposta     # ancora all'inizio: potrebbe essere il ragionamento a voce alta
        self.in_inglese = self.appunti = False   # comincia in inglese in una chat in italiano; e parla di come rispondere
        self.italiana: bool | None = None
        self.dal_modulo: bool | None = None      # comincia ragionando sulla forma della risposta
        self.mostrato: list[str] = []
        self.coda, self.recinti = "", 0   # per sapere se si e' dentro un blocco di codice

    def metti(self, pezzo: str) -> str:
        if not pezzo:
            return ""
        if self.dentro:
            self.scritta.append(pezzo)
            self.finita = self.finita or bool(_INVENTA_IL_RISULTATO.search("".join(self.scritta[-8:])))
            return ""
        self.attesa += pezzo
        if self.in_testa and self._ragiona():
            return ""
        fuori = ""
        while m := _INIZIO.search(self.attesa):
            prima = self.attesa[:m.start()]
            if self._nel_codice(prima) or self._se_ne_parla():
                fuori += self._dice(self.attesa[:m.end()])
                self.attesa = self.attesa[m.end():]
                continue
            self.dentro, self.scritta, self.attesa = True, [self.attesa[m.start():]], ""
            return fuori + self._dice(prima.rstrip())
        n = len(self.attesa) - _in_sospeso(self.attesa)
        pronto, self.attesa = self.attesa[:n], self.attesa[n:]
        return fuori + self._dice(pronto)

    def fine(self) -> str:
        resto, self.attesa = self.attesa, ""
        if self.dentro or self.in_testa and _APRE_CON_L_UTENTE.match(resto) and _FA_UN_PIANO.search(resto) and not self._parla_di_utenti():
            return ""   # solo ragionamento, senza la risposta: vale come una risposta vuota, tocca a un'altra AI
        if self.in_testa and self.dal_modulo:
            return self._dice(formato.dopo_il_modulo(resto))
        return self._dice(_dopo_gli_appunti(resto) if self.in_testa and self.in_inglese and _COME_RISPONDERE.search(resto) else resto)

    def chiamate(self) -> list[dict]:
        """Le chiamate scritte nel testo, nel formato di sempre. [] se non ce n'e' o non si leggono."""
        if not self.tools:
            return []
        if self.dentro:
            return leggi("".join(self.scritta), self.tools)
        # Tutta la risposta e' un JSON {"name": "ricerca_web", "arguments": {…}}, con il nome di un nostro strumento.
        testo = re.sub(r"^```(?:json|python)?\s*|\s*```$", "", "".join(self.mostrato).strip())
        if (m := _TUTTA_UNA_CHIAMATA.fullmatch(testo)) and m[1] in _schemi(self.tools) and not self._se_ne_parla():
            return leggi(testo, self.tools)   # …o ricerca_web(query="…"), call:ricerca_web{query: "…"}
        if not (testo.startswith("{") and testo.endswith("}")) or self._se_ne_parla():
            return []
        dati = _json(testo)
        return _da_json(dati, _schemi(self.tools)) if isinstance(dati, dict) and _nome_di(dati) in _schemi(self.tools) else []

    def _dice(self, testo: str) -> str:
        if testo:
            self.recinti += (self.coda + testo).count("```")
            self.coda = (self.coda + testo)[-2:]
            self.mostrato.append(testo)
        return testo

    def _nel_codice(self, prima: str) -> bool:
        vicino = self.coda + prima
        return (self.recinti + vicino.count("```")) % 2 == 1 or vicino.endswith("`")

    def _testi(self, ruoli: tuple[str, ...]):
        return (m["content"] for m in self.messages if m.get("role") in ruoli and isinstance(m.get("content"), str))

    def _se_ne_parla(self) -> bool:
        """L'utente, o una pagina letta, scrive di queste cose: allora fanno parte della risposta."""
        return any(_INIZIO.search(t) for t in self._testi(("user", "tool")))

    def _parla_di_utenti(self) -> bool:
        return any(re.search(r"(?i)\b(?:utent[ei]|users?)\b", t.split("(Controllo automatico", 1)[0]) for t in self._testi(("user",)))

    def _chat_italiana(self) -> bool:
        """L'ultimo che ha scritto lo ha fatto in italiano, e non vuole un testo in inglese."""
        ultimo = _senza_note(next((t for t in reversed([*self._testi(("user",))])), ""))
        return bool(ultimo) and len(_ITALIANO.findall(ultimo)) > len(_INGLESE.findall(ultimo)) and not _VUOLE_L_INGLESE.search(ultimo)

    def _comincia_in_inglese(self, testa: str) -> bool:
        """Vero finche' potrebbe essere un appunto in inglese: bastano poche lettere per dire di no, e non si aspetta niente."""
        if self.italiana is None:
            self.italiana = self._chat_italiana()
        if not self.italiana:
            return False
        if self.in_inglese:
            self.appunti = self.appunti or bool(_COME_RISPONDERE.search(testa))
            self.in_inglese = self.appunti or len(testa) < 900
            return self.in_inglese
        intere = re.sub(r"\w+\Z", "", testa[:200])   # l'ultima parola puo' essere ancora a meta': «o» e' l'inizio di «of»
        e, i = len(_INGLESE.findall(intere)), len(_ITALIANO.findall(intere))
        if i and not e or not e and len(testa) >= 25:
            return False
        self.in_inglese = e >= 3 and e > 2 * i and len(testa) >= 60
        return self.in_inglese or len(testa) < 60 or e > i and len(testa) < 160

    def _ragiona(self) -> bool:
        """Vero finche' non si sa se la prima frase e' un ragionamento a voce alta. Se lo e', si butta e si continua dopo."""
        testa = self.attesa.lstrip()
        if len(testa) < 10 and any(x.startswith(testa) for x in ("L'utente ", "L’utente ", "The user ")):
            return True
        if self._comincia_in_inglese(testa):
            return True
        if self.dal_modulo is None:
            self.dal_modulo = formato.comincia_dal_modulo(testa)
        if self.dal_modulo is not False:
            return True   # ragiona sul modulo, o ancora non si sa: la risposta vera arriva dopo
        if not _APRE_CON_L_UTENTE.match(testa) or self._parla_di_utenti():
            self.in_testa = False
            return False
        prima, a_capo, dopo = testa.partition("\n\n")
        if not a_capo and len(testa) < 1500:
            return True
        self.in_testa = False
        if a_capo and (_FA_UN_PIANO.search(prima) or _L_UTENTE_VUOLE.match(prima) and not any(_CHIEDE_UN_RIASSUNTO.search(_senza_note(x)) for x in self._testi(("user",)))):
            self.attesa = dopo.lstrip()
        return False


# «nello studio citato dal manuale», «secondo il manuale di Jack»: il manuale lo vede solo Jack.
_COME_DICE_IL_MANUALE = re.compile(r"(?i)(?P<prima>, )?\b(?:secondo|stando al?|come (?:dice|riporta|indica|spiega)) (?:il |al )?manuale(?: di jack)?\b(?! d[ei'])(?P<dopo>[,:]?) ?(?P<poi>\w?)")
_DAL_MANUALE = re.compile(r"(?i)[ ,]{1,2}(?:citat|riportat|indicat|scritt|contenut|spiegat)[oaie] (?:dal|nel|sul) manuale(?: di jack)?\b(?! d[ei'])")


# «Jack analizza: bagno che perde, idraulico chiede saldo. Prima di pagare…»: parla di se' a voce alta (24/12/2026).
_JACK_RAGIONA = re.compile(r"\A\s{0,20}Jack (?:analizza|ragiona|riflette|valuta|pensa|controlla|risponde|legge)\b[^\n.!?]{0,200}[.!?\n]\s{0,20}(?=[A-ZÀ-Ý*#«\d])")


# «Qui sono elencate solo le regole per il campeggio, quindi non si applicano al tuo viaggio. Le ignoro e preparo la lista»: parla di una scheda che chi legge non vede.
_LE_IGNORO = re.compile(r"(?i)\b(?:le|li|la|lo) ignoro\b|\bqui (?:sono|ci sono) (?:elencat\w+ |riportat\w+ )?solo\b")


# «…, usando le informazioni che trovi nel manuale (ma senza citarlo).»: un'istruzione per lui finita nella risposta (24/12/2026).
_USANDO_IL_MANUALE = re.compile(r"(?i)[ ,]{1,2}(?:usando|utilizzando|seguendo|in base a|basandomi su|sulla base di|partendo da)(?: \w+){1,4}? (?:che (?:trovi|trovo|ho|hai|ci sono|sono) )?(?:nel|dal|del|sul) manuale(?: di jack)?\b(?! d[ei'])(?: ?\([^()\n]{0,60}\))?")
_IL_MANUALE_DICE = re.compile(r"(?im)(?P<prima>^[-*•> \t]*|[.!?] )il manuale(?: di jack)? (?:dice|spiega|riporta|indica|ricorda) che (?P<segni>[*_«\"]{0,3})(?P<poi>\w)")
_HO_VERIFICATO_SUL_MANUALE = re.compile(r"(?im)(?:^|(?<=[.!?]) )(?:ho|abbiamo) (?:verificat|controllat|ricavat|pres)[oaie] [^.!?\n]{0,60}(?:nel|dal|del|sul|col|con il) manuale(?: di jack)?\b(?! d[ei'])[^.!?\n]{0,160}[.!?]?")


def _senza_manuale(testo: str, chiesto: str) -> str:
    inizio, _, resto = testo.partition("\n\n")
    if len(inizio) <= 500 and re.search(r"(?i)\bignoro\b", inizio) and len(resto) >= 80 and _LE_IGNORO.search(inizio):
        tenute = [f for f in re.split(r"(?<=[.!?…])\s+", inizio) if not _LE_IGNORO.search(f)]
        testo = "\n\n".join(x for x in (" ".join(tenute), resto) if x)
    if testo.lstrip().startswith("Jack ") and "jack" not in chiesto.lower():
        resto = _JACK_RAGIONA.sub("", testo)
        testo = resto if len(resto) >= 40 else testo
    if "manuale" not in testo.lower() or re.search(r"(?i)manual|istruzion|libretto", chiesto):
        return testo
    testo = re.sub(r"(?i)\b(segui) i passi del manuale\b(?! d[ei'])", r"\1 questi passi", _DAL_MANUALE.sub("", _USANDO_IL_MANUALE.sub("", testo)))
    testo = _IL_MANUALE_DICE.sub(lambda m: m["prima"] + m["segni"] + m["poi"].upper(), testo)
    testo = _HO_VERIFICATO_SUL_MANUALE.sub("", testo).strip() or testo
    return _COME_DICE_IL_MANUALE.sub(lambda m: (" " if m["dopo"] else ", ") + m["poi"] if m["prima"] else m["poi"].upper() if m[0][:1].isupper() else m["poi"], testo)


def pulita(testo: str, chiesto: str) -> str:
    """Una risposta arrivata intera, senza il ragionamento in cima. Se resterebbe vuota, com'era."""
    f = Filtro(({"role": "user", "content": chiesto or ""},))
    if not isinstance(testo, str) or _INIZIO.search(testo):
        return testo
    return _senza_manuale((f.metti(testo) + f.fine()).strip() or testo, chiesto or "")


def sistema(messaggio: dict, messages=(), tools=None, tagliata: bool = False) -> None:
    """La stessa cosa su un messaggio arrivato intero (formato OpenAI): toglie dal testo le chiamate e le mette al loro posto;
    «chiamata_rotta» se ce n'era una che non si legge."""
    testo = messaggio.get("content")
    if not isinstance(testo, str) or not testo:
        return
    f = Filtro(messages, tools, risposta=False)
    messaggio["content"] = f.metti(testo) + f.fine()
    aggiungi(messaggio, f, tagliata)


def aggiungi(messaggio: dict, f: Filtro, tagliata: bool = False) -> None:
    """Le chiamate trovate dal filtro dentro il messaggio, se il servizio non le ha gia' lette lui. tagliata: la risposta e' finita
    per lunghezza, quindi forse a meta' della chiamata: non parte."""
    if messaggio.get("tool_calls"):
        return
    if chiamate := [] if tagliata else f.chiamate():
        messaggio["tool_calls"] = chiamate
        if not f.dentro:
            messaggio["content"] = None
    elif f.dentro:
        messaggio["chiamata_rotta"] = True


# ------------------------------------------------------------------------------------------------ leggere una chiamata
def _schemi(tools) -> dict[str, dict]:
    return {t["function"]["name"]: t["function"].get("parameters") or {} for t in tools or [] if t.get("function", {}).get("name")}


def _json(testo: str):
    """Il primo oggetto o elenco JSON del testo, anche scritto alla maniera di Gemma ({query: <|"|>…<|"|>}). None se non c'e'."""
    inizio = min((i for i in (testo.find("{"), testo.find("[")) if i >= 0), default=-1)
    if inizio < 0:
        return None
    testo = testo[inizio:]
    for prova in (testo, _alla_gemma(testo)):
        try:
            return json.JSONDecoder(strict=False).raw_decode(prova)[0]
        except ValueError:
            continue
    return None


def _alla_gemma(testo: str) -> str:
    testo = re.sub(r'<\|"\|>(.*?)<\|"\|>', lambda m: json.dumps(m[1], ensure_ascii=False), testo, flags=re.S)
    return re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', testo)


def _valore(testo: str, tipo: str):
    """Nei formati a etichette tutto e' testo: numeri, si'/no ed elenchi tornano quello che lo strumento si aspetta."""
    testo = testo.strip()
    if tipo in ("integer", "number", "boolean", "array", "object"):
        try:
            return json.loads(testo.lower() if tipo == "boolean" else testo)
        except ValueError:
            return testo
    return testo


def _nome_di(dati: dict) -> str:
    funzione = dati.get("function")
    return str(dati.get("name") or dati.get("tool") or (funzione.get("name") if isinstance(funzione, dict) else funzione) or "")


def _chiamata(nome: str, argomenti, schemi: dict[str, dict]) -> dict | None:
    if isinstance(argomenti, str):
        argomenti = _json(argomenti)
    if not isinstance(argomenti, dict):
        return None
    if nome not in schemi and _ALTRI_NOMI.get(nome) in schemi:
        nome = _ALTRI_NOMI[nome]
        if "query" not in argomenti:
            argomenti = {"query": next((v for v in argomenti.values() if isinstance(v, str)), "")}
    if not nome and argomenti:
        chiavi = set(argomenti)
        nome = next((n for n in _SE_MANCA_IL_NOME if n in schemi and set(schemi[n].get("required") or ["?"]) <= chiavi <= set(schemi[n].get("properties") or ())), "")
    if nome not in schemi:
        return None
    return {"id": f"call_{secrets.token_hex(4)}", "type": "function", "function": {"name": nome, "arguments": json.dumps(argomenti, ensure_ascii=False)}}


def _da_json(dati, schemi: dict[str, dict]) -> list[dict]:
    fuori = []
    for d in dati if isinstance(dati, list) else [dati]:
        if not isinstance(d, dict):
            continue
        funzione = d["function"] if isinstance(d.get("function"), dict) else d
        argomenti = next((funzione[k] for k in ("arguments", "parameters", "args", "input") if k in funzione), None)
        nome = _nome_di(d)
        fuori.append(_chiamata(nome, argomenti if argomenti is not None else {} if nome else d, schemi))
    return [c for c in fuori if c]


def _come_python(testo: str, schemi: dict[str, dict]) -> dict | None:
    """ricerca_web(query="orari museo"), anche dentro print(…) o con .call(…)."""
    if not (m := re.search(r"\b([A-Za-z_]\w*)(?:\.call)?\(", re.sub(r"\bprint\(", " ", testo))) or m[1] not in schemi and m[1] not in _ALTRI_NOMI:
        return None
    resto = testo[testo.index(m[1]):]
    for fine in sorted((i + 1 for i, c in enumerate(resto) if c == ")")):
        try:
            nodo = ast.parse(resto[:fine].replace(".call(", "(", 1), mode="eval").body
            nomi = list(schemi.get(_ALTRI_NOMI.get(m[1], m[1]), {}).get("properties") or ())
            argomenti = {**dict(zip(nomi, (ast.literal_eval(a) for a in nodo.args))), **{k.arg: ast.literal_eval(k.value) for k in nodo.keywords if k.arg}}
        except (SyntaxError, ValueError, AttributeError):
            continue
        return _chiamata(m[1], argomenti, schemi)
    return None


_TUTTA_UNA_CHIAMATA = re.compile(r"(?s)(?:call:\s*|functions\.)?([A-Za-z_]\w*)\s*(?:\(.*\)|\{.*\})")
_CHIAMA = re.compile(r"<\|?tool_calls?\|?>|<\|tool_call_start\|>|<function_call>|<\|function_call\|?>|<start_function_call>|\[TOOL_CALLS\]|<\|python_tag\|>|"
                     r"<\|channel\|>commentary|```tool_\w+|(?=<function=)|(?=<invoke name=)|(?=\bto=functions\.)|<｜tool▁calls?▁begin｜>")
_NOME = re.compile(r"<function=\s*\"?([\w.-]+)|<invoke name=\"([\w.-]+)\"|\bfunctions\.([\w-]+)|<｜tool▁sep｜>([\w.-]+)|\bcall:\s*([\w.-]+)\s*\{|^\s*([A-Za-z_][\w.-]*)\s*(?:\[ARGS\]|\n?\s*<arg_key>|\n?\s*<parameter|\s*\{)")
_PARAMETRO = re.compile(r"<parameter(?:=\s*\"?([\w.-]+)\"?|\s+name=\"([\w.-]+)\")\s*>(.*?)(?=</parameter>|<parameter[ =]|</function>|</invoke>|</tool_call>|\Z)|"
                        r"<arg_key>(.*?)</arg_key>\s*<arg_value>(.*?)(?=</arg_value>|\Z)", re.S)


def leggi(scritta: str, tools) -> list[dict]:
    """Le chiamate scritte nel testo → [{"id", "type", "function": {"name", "arguments"}}]. Quelle che non si leggono non ci sono."""
    schemi = _schemi(tools)
    fuori: list[dict] = []
    for pezzo in _CHIAMA.split(_INVENTA_IL_RISULTATO.split(scritta, maxsplit=1)[0]):
        if not pezzo or not pezzo.strip(" \n>|"):
            continue
        m = _NOME.search(pezzo)
        nome = next((g for g in m.groups() if g), "") if m else ""
        parametri = _PARAMETRO.findall(pezzo)
        if parametri:
            tipi = {k: str(v.get("type") or "") for k, v in (schemi.get(nome, {}).get("properties") or {}).items() if isinstance(v, dict)}
            coppie = {(a or b or c).strip(): (d if (a or b) else e) for a, b, d, c, e in parametri}
            trovate = [_chiamata(nome, {k: _valore(v, tipi.get(k, "")) for k, v in coppie.items()}, schemi)]
        else:
            dati = _json(pezzo[m.end() - (pezzo[m.end() - 1] == "{"):] if m else pezzo)
            if nome and isinstance(dati, dict) and not (_nome_di(dati) in schemi and ("arguments" in dati or "parameters" in dati)):
                trovate = [_chiamata(nome, dati, schemi)]
            elif dati is not None:
                trovate = _da_json(dati, schemi)
            else:
                trovate = [_come_python(pezzo, schemi)]
        fuori += [c for c in trovate if c]
    return fuori[:_MASSIMO]
