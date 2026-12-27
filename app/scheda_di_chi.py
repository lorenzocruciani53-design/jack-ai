"""La scheda aperta e' di un altro (26/12/2026).

«Correggi la scheda del cappotto di Olga Ferrero», nel programma della sartoria, che fa vedere una scheda per volta: davanti c'era quella di Berta Colli. L'AI ci ha scritto le misure di Olga, ha premuto «Registra»
e ha risposto «fatto». Un'altra volta ha cambiato la gonna di Olga, e il cappotto e' rimasto com'era. Negli elenchi la riga giusta la controlla gia' la_sua_riga.py; qui l'elenco non c'e': c'e' una scheda
sola, un campo per cercare, e «Successiva».

quella_giusta(): sta per scrivere, scegliere o registrare in una scheda che e' di un altro. Cercare e girare le schede non cambia niente, e lo fa l'app: scrive il nome nel campo per cercare, preme «Trova», e se
di quella persona ce n'e' piu' d'una va avanti fino a quella di cui parla l'utente («il cappotto»). Poi il gesto va avanti da solo. Se non la trova, o se possono essere due, non si scrive niente.

Solo regole. Sta sul server: vale per ogni computer. Nelle pagine dei siti no: li' un nome in alto e' spesso quello di chi e' entrato."""
from __future__ import annotations

import re
from typing import NamedTuple

from . import conoscenti, elenco_visto, ha_risposto, la_sua_riga, pc_pagina, quale_dei_due
from .quale_riga import liscio

_I = re.IGNORECASE
_NON_ANDATO = ("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")
_CAMPI = ("campo di testo", "area di testo", "menu a tendina")
_CERCA = re.compile(r"\W{0,3}(?:cerca|ricerca|trova|filtra|search|find|filter|such\w{0,3}|recherch\w{0,3}|chercher|busca\w{0,2}|procura\w{0,2}|pesquisa\w{0,2})\b", _I)
_TROVA = re.compile(r"\W{0,3}(?:cerca|trova|avvia ricerca|search|find|go|vai|such\w{0,3}|finden|recherch\w{0,3}|chercher|buscar|procurar|pesquisar)(?: (?:successiv\w|next|weiter|suivant))?\W{0,4}", _I)
_AVANTI = re.compile(r"\W{0,4}(?:(?:scheda |record )?(?:successiv[oa]|seguente|prossim[oa]|avanti)|next(?: record)?|weiter|n[aä]chste\w?|suivante?|siguiente|pr[oó]xim[oa])\W{0,4}|\W{0,2}>\W{0,2}", _I)
_CONTA = re.compile(r"\b(?:sched[ae]|record|client[ei]|pazient[ei]|soci[oa]?|voce|card|entry|item|customer|datensatz|fiche|ficha|registro|n\.)\s{0,2}(?P<n>\d{1,5})\s{0,2}(?:di|/|of|von|de|sur|su)\s{0,2}(?P<tutte>\d{1,5})\b", _I)
_NOME = re.compile(r"\W{0,3}(?:(?:nome|cognome|nominativo|ragione sociale|client[ei]|pazient[ei]|soci[oa]|alunn[oa]|alliev[oa]|student(?:e|essa)|ospite|intestatari[oa]|proprietari[oa]|condomin[oa]|inquilin[oa]|iscritt[oa]|dipendente|"
                   r"assistit[oa]|full name|name|first name|last name|surname|customer|client|patient|member|guest|student|owner|employee|kunde|kundin|mitglied|nachname|vorname|nom|pr[eé]nom|nombre|apellidos?|cliente|sobrenome)"
                   r"(?:\s(?:e|and|et|y|und)\s(?:cognome|nome|surname|name|pr[eé]nom|apellidos?|sobrenome))?)\W{0,3}", _I)
_SOLO_COGNOME = re.compile(r"\W{0,3}(?:cognome|last name|surname|nachname|apellidos?|sobrenome)\W{0,3}", _I)
_SOLO_NOME = re.compile(r"\W{0,3}(?:nome|first name|vorname|pr[eé]nom|nombre)\W{0,3}", _I)
_UNA_PAROLA = r"[A-ZÀ-Ý][^\W\d_]{1,24}(?:['’][A-ZÀ-Ý]?[^\W\d_]{1,20})?"
_TITOLO = re.compile(rf"(?P<nome>{_UNA_PAROLA}(?:\s(?:{_UNA_PAROLA}|de|di|da|la|del|von|van|der)){{1,3}})(?:\s{{0,2}}[-–—|:,(]\s{{0,2}}(?P<resto>[^\n]{{1,120}}))?\Z")
# «Patient Details - General», «Dati Cliente - Generali»: il nome di un riquadro, non di una persona.
_DI_TUTTI = frozenset("dati dettagli scheda cliente clienti paziente socio nome cognome nuovo nuova codice elenco lista pagina totale informazioni generale generali archivio note data details card customer client patient member name code list page "
                      "total info information general notes new record view daten kunde neu fiche nouveau ficha nuevo novo".split())
# Quello che cambia, butta o manda la scheda che ha davanti. Girare le schede, cercare, chiudere non fa danni.
_AGISCE = re.compile(r"\W{0,3}(?:registra|salva|conferma|ok\b|applica|aggiorna|modifica|elimina|cancella|rimuovi|togli|archivia|stampa|manda|invia|save|update|apply|delete|remove|print|archive|submit|send|speicher|l[oö]sch|druck|[aä]nder|enregistr|supprim|imprim|"
                     r"modifi|guarda\b|elimin|borr|grava|exclu)", _I)
_NUOVA = re.compile(r"\b(?:aggiung\w{0,6}|inserisci\w{0,3}|inserire|crea(?:re|mi)?|apri (?:una|la) (?:nuova )?scheda (?:nuova )?(?:a|per)|nuov[oa] (?:sched|client|pazient|soci|iscritt)\w{0,3}|sched[ae] nuov[ae]|registra (?:un|una|il nuovo|la nuova)|"
                    r"add|create|new (?:record|card|customer|client|patient|member)|hinzuf\w{0,5}|neue[nrs]?|ajout\w{0,3}|nouve\w{0,4}|a[nñ]ad\w{0,3}|agreg\w{0,3}|nuev[oa]|adicion\w{0,3}|nov[oa])\b", _I)
_QUESTA = re.compile(r"\b(?:quest[ao]|quell[ao] (?:aperta|che (?:ho|vedi|c['’]?[eè]))|(?:la )?scheda (?:aperta|che (?:ho|vedi|c['’]?[eè])|davanti|qui)|this|the open|diese[rsnm]?|cette|est[ae])\b", _I)
_SONO_IO = re.compile(r"\b(?:sono(?: l[ao])?|mi chiamo|qui|parla|i['’]?m|i am|my name is|this is|ich bin|ich hei(?:ß|ss)e|je suis|je m['’]appelle|soy|me llamo|sou|me chamo)\s{1,2}$", _I)
_DI_CHI = re.compile(r"(?:\b(?:di|del(?:la)?|per|a|al(?:la)?|da|dal(?:la)?|signor[aei]?|sig\.?(?:ra|na|ri)?|dott\.?(?:or|oressa|ssa)?|avv\.?|prof\.?|mr\.?|mrs\.?|ms\.?|of|for|herrn?|frau|von|f[uü]r|madame|monsieur|de|pour|se[nñ]ora?|senhora?|do|da)|\bdell['’]|\bd['’])\s{0,2}$", _I)
MASSIMO, INSISTE = 12, 2   # quante volte si preme «Trova»; quante volte si ferma la stessa scheda


class Scheda(NamedTuple):
    nome: str     # «Berta Colli»
    riga: str     # «Berta Colli - Tailleur», "" = c'e' solo il campo col nome
    resto: str    # «Tailleur»
    quale: str    # «1 di 8», "" = non lo dice
    cerca: int    # il numero del campo per cercare, 0 = non c'e'
    trova: int    # il suo pulsante
    avanti: int   # «Successiva >»


def _parole(t) -> set[str]:
    return {p for p in re.findall(r"[^\W\d_]{2,}", liscio(str(t or ""))[:400])}


def aperta(stato: dict, nome: str, a: dict) -> Scheda | None:
    """Di chi e' la scheda davanti, in un programma che ne fa vedere una per volta. None = non e' una scheda, o non si legge di chi e'."""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    if not elenco or len(elenco) > 200 or any(v[0] in ("riga", "voce di elenco") and "|" in v[1] for v in elenco.values()):   # con l'elenco davanti si guarda la riga (la_sua_riga.py)
        return None
    in_fila = sorted(elenco.items())
    cerca = next((n for n, v in in_fila if v[0] in ("campo di testo", "area di testo") and _CERCA.match(v[1])), 0)
    trova = next((n for n, v in in_fila if n > cerca and v[0] == "pulsante" and _TROVA.fullmatch(v[1])), 0) if cerca else 0
    avanti = next((n for n, v in in_fila if v[0] == "pulsante" and _AVANTI.fullmatch(v[1])), 0)
    conta = next((m for _n, v in in_fila if v[0] == "testo" and (m := _CONTA.search(v[1][:120]))), None)
    if not (cerca or avanti and conta):
        return None
    campi = {v[1]: v[2] for _n, v in in_fila if v[0] in _CAMPI and v[2] and _NOME.fullmatch(v[1])}
    uno, due = next((x for c, x in campi.items() if _SOLO_NOME.fullmatch(c)), ""), next((x for c, x in campi.items() if _SOLO_COGNOME.fullmatch(c)), "")
    chi = f"{uno} {due}" if uno and due else next(iter(campi.values()), "")
    righe = [m for _n, v in in_fila if v[0] == "testo" and (m := _TITOLO.match(" ".join(v[1].split())[:200]))]
    sicure = [m for m in righe if chi and _parole(m["nome"]) == _parole(chi)] or [m for m in righe if not _parole(m["nome"]) & _DI_TUTTI and (
        stato.get("titolo_della_scheda") or conta and m["resto"] or next(iter(re.findall(r"[^\W\d_]{2,}", liscio(m["nome"]))), "") in conoscenti.NOMI)]
    if chi and sicure:   # col campo del nome davanti si vede che quella riga dice di chi e' la scheda: nelle altre linguette resta solo lei
        stato["titolo_della_scheda"] = True
    riga = sicure[0] if len({m["nome"] for m in sicure}) == 1 else None
    chi = chi or (riga["nome"] if riga else "")
    if len(_parole(chi)) < 1 or len(chi) > 80:
        return None
    return Scheda(chi, riga[0] if riga else "", (riga["resto"] or "").strip(" )") if riga else "", f"{conta['n']} di {conta['tutte']}" if conta else "", cerca, trova, avanti)


# «In Via Giuseppe Verdi», «alla Banca Popolare di Sondrio», «consegna a Santa Maria Capua Vetere»: posti, non persone (26/12/2026)
_UN_POSTO = re.compile(r"(?i)(?:via|viale|piazza|piazzale|piazzetta|largo|vicolo|strada|contrada|borgo|localit[àa]'?|frazione|banca|cassa|credito|posta|poste|studio|hotel|albergo|ristorante|trattoria|pizzeria|bar|farmacia|scuola|liceo|istituto|ospedale|clinica|comune|palazzo|"
                       r"street|road|avenue|square|bank|school|hospital|church|rue|place|avenue|calle|plaza|rua|pra[çc]a|stra(?:ß|ss)e|platz)\b")
_UN_SANTO = re.compile(r"(?:San|Santa|Santo|Sant['’]|Saint|Sankt)\b")
_IN_UN_LUOGO = re.compile(r"(?i)\b(?:a|in|da|di|to|in|nach|à|en)\s{1,2}$")


def persone(chiesto, titolo: str = "") -> list[str]:
    """Di chi parla l'utente: «Olga Ferrero», «Conti» in «la signora Conti». Non chi scrive («sono Adele»), e non il nome del programma."""
    testo, fuori, dopo_un_posto = str(chiesto or "")[:4000], [], -9
    for m in (*la_sua_riga._UN_NOME.finditer(testo), *la_sua_riga._APRE.finditer(testo)):
        inizio = m.start(1) if m.re is la_sua_riga._APRE else m.start()
        if _UN_POSTO.match(testo[inizio:]) or re.search(r"(?i)\b(?:via|viale|piazza|corso|largo|vicolo|borgo|banca)\s{1,2}$", testo[max(0, inizio - 12):inizio]) or _UN_SANTO.match(testo[inizio:]) and re.search(r"(?i)\b(?:a|in|to|nach|à|en)\s{1,2}$", testo[max(0, inizio - 8):inizio]) or (
                0 <= inizio - dopo_un_posto <= 5 and _IN_UN_LUOGO.search(testo[dopo_un_posto:inizio])):
            dopo_un_posto = m.end(1) if m.re is la_sua_riga._APRE else m.end()
            continue
        nome, prima = " ".join((m[1] if m.re is la_sua_riga._APRE else m[0]).split()), testo[max(0, inizio - 24):inizio]
        sue = {p for p in _parole(nome) if p not in quale_dei_due._COMUNI}
        if not sue or _SONO_IO.search(prima) or sue <= _parole(titolo) or len(sue) == 1 and (not _DI_CHI.search(prima) or len(next(iter(sue))) < 4):
            continue
        fuori.append(nome)
    return [n for n in dict.fromkeys(fuori) if not any(n != x and _parole(n) < _parole(x) for x in fuori)]


def _radici(t) -> set[str]:
    return {p[:max(4, len(p) - 1)] for p in _parole(t) if len(p) >= 4 and p not in quale_dei_due._COMUNI}


def _e_lei(persona: str, nome: str) -> bool:
    return bool(sue := {p for p in _parole(persona) if p not in quale_dei_due._COMUNI}) and sue <= _parole(nome)


def _quella(persona: str, s: Scheda, chiesto: str) -> bool:
    """La scheda e' della persona, e del resto del titolo («Cappotto») l'utente ha parlato, o non c'e' altro che la distingua."""
    return _e_lei(persona, s.nome) and (not _radici(s.resto) or bool(_radici(s.resto) & _radici(chiesto)))


def _tocca(stato: dict, nome: str, a: dict) -> str:
    """«scrive» o «preme» quando il gesto cambia la scheda; "" = la guarda, cerca o gira."""
    if nome not in ("pc_scrivi_testo", "pc_clicca_elemento") or not isinstance(a, dict) or a.get("al_posto_di") or a.get("file"):
        return ""
    elenco = elenco_visto._elenco(stato, nome, a) or {}
    _n, tipo, suo, _dentro = elenco_visto._di_chi(elenco, a, bool(a.get("testo")))
    suo = suo or pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome")))
    if nome == "pc_scrivi_testo" or a.get("testo"):
        return "" if _CERCA.match(suo) else "scrive"
    if tipo in ("casella", "scelta"):
        return "scrive"
    return "preme" if tipo in ("pulsante", "voce di menu", "link") and (_AGISCE.match(suo) or ha_risposto.finale(suo)) and not _TROVA.fullmatch(suo) else ""


def _bella(s: Scheda) -> str:
    return (s.riga or s.nome)[:90]


def _chiave(s: Scheda) -> tuple:
    return s.riga or s.nome, s.quale


async def _vai(stato: dict, nome: str, a: dict, persona: str, s: Scheda, chiesto: str, gesto) -> tuple[list[Scheda], str, str]:
    """(le schede di quella persona che ha trovato, che cosa e' andato storto, l'ultima cosa vista). Se ce n'e' una sola, o una e' quella che dice l'utente, alla fine e' quella che resta davanti."""
    di_chi = {k: a[k] for k in ("pc", "serie") if a.get(k)}
    perche = {"spiegazione": f"Cerco la scheda di «{persona}»"}
    viste: list[Scheda] = []
    esito = ""

    def guarda() -> Scheda | None:
        ora = aperta(stato, nome, a)
        return ora if ora and _e_lei(persona, ora.nome) else None

    if s.cerca:
        elenco = elenco_visto._elenco(stato, nome, a)
        esito = await gesto("pc_scrivi_testo", {"numero": s.cerca, "nome": elenco[s.cerca][1], "testo": persona, "sostituisci": True, **perche, **di_chi})
        if esito.startswith(_NON_ANDATO):
            return [], esito, esito
        premi = ("pc_clicca_elemento", {"nome": elenco[s.trova][1], **perche, **di_chi}) if s.trova else ("pc_premi_tasti", {"tasti": "invio", **perche, **di_chi})
        quante = MASSIMO
    else:
        premi = ("pc_clicca_elemento", {"nome": elenco_visto._elenco(stato, nome, a)[s.avanti][1], **perche, **di_chi})
        quante = min(int(s.quale.split(" di ")[1]) if s.quale else MASSIMO, 60)
    girate = set()
    for _ in range(quante):
        esito = await gesto(*premi)
        if esito.startswith(_NON_ANDATO):
            return viste, esito, esito
        ora = aperta(stato, nome, a)
        if ora is None:   # s'e' aperta un'altra finestra: un avviso, un elenco dei trovati
            return viste, esito, esito
        if _chiave(ora) in girate:
            break
        girate.add(_chiave(ora))
        if ora := guarda():
            viste.append(ora)
            if _quella(persona, ora, chiesto) and _radici(ora.resto):
                return [ora], "", esito
        elif s.cerca:   # «Trova» ha portato da un altro: di quella persona non ce ne sono (piu')
            break
    for _ in range(quante if len(viste) == 1 else 0):   # ce n'e' una sola, e adesso davanti ce n'e' un'altra: si torna li'
        if (ora := guarda()) and _chiave(ora) == _chiave(viste[0]) or (esito := await gesto(*premi)).startswith(_NON_ANDATO):
            break
    return viste, "", esito


async def subito(stato: dict, nome: str, a: dict, esito: str, chiesto, gesto) -> str:
    """Appena vede il programma, davanti c'e' la scheda di Berta e l'utente parla di Olga: la cerca subito l'app, prima che l'AI legga i numeri di un'altra. Con un'AI vera (26/12/2026) sulla gonna di Olga c'era gia'
    «78», la misura giusta per il cappotto: «era gia' corretta», e non ha scritto niente. Una volta per persona; cercare e girare non cambia nulla. "" = va bene com'e'; se no l'esito nuovo."""
    if nome not in ("pc_finestre", "pc_elementi", "pc_clicca_elemento", "pc_apri") or stato.get("nel_giro") or stato.get("wa_da_solo") or a.get("serie") or not isinstance(chiesto, str) or stato.get("toccati_pc"):
        return ""
    guarda = {"pc": a["pc"]} if a.get("pc") else {}
    if "Adesso, finestra «" not in str(esito) or str(esito).startswith(_NON_ANDATO) or not (s := aperta(stato, "pc_elementi", guarda)):
        return ""
    loro = persone(chiesto, (stato.get("titoli_pc") or [""])[-1])
    if len(loro) != 1 or loro[0] in stato.setdefault("schede_subito", set()) or _quella(loro[0], s, chiesto) or _QUESTA.search(chiesto[:4000]) or _NUOVA.search(chiesto[:4000]):
        return ""
    if not s.cerca and int((s.quale or "1 di 99").split(" di ")[1]) > 15 or _chiave(s) in stato.get("schede_buone", ()):
        return ""
    stato["schede_subito"].add(loro[0])
    viste, _storto, ultimo = await _vai(stato, "pc_elementi", guarda, loro[0], s, chiesto, gesto)
    davanti = aperta(stato, "pc_elementi", guarda)
    if len(viste) != 1 or not davanti or _chiave(davanti)[0] != _chiave(viste[0])[0] or not (vista := _davanti(ultimo)) or "Adesso, finestra «" not in vista:
        return ""
    if _quella(loro[0], davanti, chiesto):
        stato["schede_buone"] = {*stato.get("schede_buone", ()), _chiave(davanti)}
    if _chiave(davanti) == _chiave(s):
        return ""
    k = str(esito).rfind("Adesso, finestra «")
    return (f"{str(esito)[:k].rstrip()}\n(Davanti c'era la scheda di «{_bella(s)}», e l'utente parla di «{loro[0]}»: ho cercato io, e adesso e' aperta «{_bella(davanti)}»{f', scheda {davanti.quale}' if davanti.quale else ''}. "
            f"I numeri di prima erano di un'altra scheda.)\n\n{vista}")


async def quella_giusta(stato: dict, nome: str, a: dict, chiesto, gesto) -> tuple[str, str]:
    """(che cosa ha fatto l'app, da aggiungere all'esito; il rifiuto). Col rifiuto il gesto non si fa."""
    if stato.get("nel_giro") or stato.get("wa_da_solo") or not isinstance(chiesto, str) or not (fa := _tocca(stato, nome, a)) or not (s := aperta(stato, nome, a)):
        return "", ""
    loro = persone(chiesto, (stato.get("titoli_pc") or [""])[-1])
    if not loro or _QUESTA.search(chiesto[:4000]) or _NUOVA.search(chiesto[:4000]):
        return "", ""
    if fa == "scrive" and any(_e_lei(p, str(a.get("testo") or "")) for p in loro):
        campo = elenco_visto._di_chi(elenco_visto._elenco(stato, nome, a) or {}, a, True)
        if not _NOME.fullmatch(campo[2] or ""):   # «Tecnico: Olga Ferrero»: e' quello che ci va scritto, non di chi e' la scheda
            stato.setdefault("nomi_da_scrivere", set()).update(p for p in loro if _e_lei(p, str(a.get("testo") or "")))
            return "", ""
    loro = [p for p in loro if p not in (stato.get("nomi_da_scrivere") or ())]
    sue = [p for p in loro if _e_lei(p, s.nome)]
    if not loro or any(_quella(p, s, chiesto) for p in sue) or _chiave(s) in stato.setdefault("schede_buone", set()):
        return "", ""
    # Di piu' persone non si sceglie: se non e' di nessuna, si dice; se e' di una, va bene cosi'.
    persona = sue[0] if len(sue) == 1 else loro[0] if len(loro) == 1 else ""
    if not persona:
        gia = stato.setdefault("schede_rifiutate", {})
        prima = _chiave(s)
        gia[prima] = gia.get(prima, 0) + 1
        return "", "" if sue or gia[prima] > INSISTE else _no(stato, fa, s, f"L'utente parla di {', '.join(f'«{p}»' for p in loro[:5])}: prima apri la scheda giusta" + (f", scrivendo il nome in «{_nome_di(stato, nome, a, s.cerca)}»." if s.cerca else "."))
    if sue and not s.cerca and int((s.quale or "1 di 99").split(" di ")[1]) > 15:   # e' gia' una delle sue: per sapere se ne ha un'altra non si girano cento schede
        return "", ""
    prima = _chiave(s)
    if stato.setdefault("schede_cercate", {}).get(persona, 0) >= INSISTE:
        return "", ""
    stato["schede_cercate"][persona] = stato["schede_cercate"].get(persona, 0) + 1
    viste, storto, ultimo = await _vai(stato, nome, a, persona, s, chiesto, gesto)
    davanti = aperta(stato, nome, a)
    if sue and davanti and _chiave(davanti) == prima and len(viste) <= 1:   # era gia' una delle sue, e non ne ha altre
        stato["schede_buone"].add(prima)
        return "", ""
    if storto and not viste:
        return "", _no(stato, fa, s, f"L'utente parla di «{persona}». L'ho cercata io, ed e' successo questo:") + "\n" + storto
    if len(viste) == 1 and davanti and _chiave(davanti)[0] == _chiave(viste[0])[0]:
        stato["schede_buone"].add(_chiave(davanti))
        qui = elenco_visto._di_chi(elenco_visto._elenco(stato, nome, a) or {}, a, True)   # «da giovedì 28 a giovedì 21»: il 28 era la prova di un altro cliente (26/12/2026)
        c_era = f" Quello che avevi letto prima era dell'altra scheda: qui in «{qui[1]}» c'era «{str(qui[2])[:60]}»." if fa == "scrive" and qui[1] and qui[2] else ""
        fatto = f"\n(Davanti c'era la scheda di «{_bella(s)}», e l'utente parla di «{persona}»: ho cercato io, e adesso e' aperta «{_bella(davanti)}»{f', scheda {davanti.quale}' if davanti.quale else ''}.{c_era})"
        if fa == "preme" or _NOME.fullmatch(qui[2] or "") and _e_lei(persona, str(a.get("testo") or "")):
            return "", (f"{'NON PREMUTO' if fa == 'preme' else 'NON SCRITTO'}: davanti c'era la scheda di «{_bella(s)}», e l'utente parla di «{persona}». Ho cercato io: adesso e' aperta «{_bella(davanti)}». "
                        f"Qui metti quello che ha chiesto, poi salva.\n\n{_davanti(ultimo)}")
        return fatto, ""
    if len(viste) > 1:
        belle = [_bella(v) + (f" (scheda {v.quale})" if v.quale and len({_bella(x) for x in viste}) < len(viste) else "") for v in viste[:6]]
        return "", quale_dei_due._chiedi(stato, chiesto, _parole(persona), belle, frozenset(belle)) or _no(stato, fa, s, f"Di «{persona}» ce ne sono {len(viste)}: {'; '.join(f'«{b}»' for b in belle)}. Apri quella di cui parla l'utente.")
    return "", _no(stato, fa, s, f"Ho cercato io «{persona}», e fra le schede non l'ho trovata. Prova con una parte del nome; se non c'e', dillo all'utente e non cambiare quella di un altro.")


def _nome_di(stato: dict, nome: str, a: dict, numero: int) -> str:
    return ((elenco_visto._elenco(stato, nome, a) or {}).get(numero) or ("", "", ""))[1]


def _no(stato: dict, fa: str, s: Scheda, perche: str) -> str:
    return f"{'NON PREMUTO' if fa == 'preme' else 'NON SCRITTO'}: la scheda aperta e' di «{_bella(s)}». {perche}"


def _davanti(esito: str) -> str:
    """L'elenco di quello che ha davanti, senza il racconto del gesto."""
    k = esito.rfind("Adesso, finestra «")
    return esito[k:] if k >= 0 else esito
