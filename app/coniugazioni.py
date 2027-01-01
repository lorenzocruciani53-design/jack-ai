"""«Congiuntivo imperfetto di dire», «coniuga andare al passato remoto», «futuro di venire»: i verbi italiani (1/1/2027).

Le regole fanno i verbi regolari, la tabella gli altri. Si risponde solo per i verbi dell'elenco, controllati forma per forma su una fonte esterna (en.wiktionary.org, l'1/1/2027: tests/test_coniugazioni.py ne
tiene l'impronta); un verbo che non c'e' lo lascia all'AI."""
from __future__ import annotations

import re
from functools import lru_cache

PERSONE = ("io", "tu", "lui/lei", "noi", "voi", "loro")

# p: presente (6 forme), c: congiuntivo presente (io, loro; gli altri vengono dal noi), f: radice del futuro, r: passato remoto (io), s: radice di imperfetto e delle forme deboli, pp: participio, im: imperativo (tu)
_IRREGOLARI: dict[str, dict] = {
    "essere": dict(p="sono sei è siamo siete sono", c="sia siano", f="sar", rt="fui fosti fu fummo foste furono", imp="ero eri era eravamo eravate erano", ci="fossi fossi fosse fossimo foste fossero", g="essendo", pp="stato", im="sii", v="siate"),
    "avere": dict(p="ho hai ha abbiamo avete hanno", c="abbia abbiano", f="avr", r="ebbi", pp="avuto", im="abbi", v="abbiate"),
    "andare": dict(p="vado vai va andiamo andate vanno", c="vada vadano", f="andr", pp="andato", im="vai (o va')"),
    "fare": dict(p="faccio fai fa facciamo fate fanno", c="faccia facciano", f="far", r="feci", s="face", pp="fatto", im="fai (o fa')"),
    "dare": dict(p="do dai dà diamo date danno", c="dia diano", f="dar", rt="diedi desti diede demmo deste diedero", ci="dessi dessi desse dessimo deste dessero", pp="dato", im="dai (o da')"),
    "stare": dict(p="sto stai sta stiamo state stanno", c="stia stiano", f="star", rt="stetti stesti stette stemmo steste stettero", ci="stessi stessi stesse stessimo steste stessero", pp="stato", im="stai (o sta')"),
    "dire": dict(p="dico dici dice diciamo dite dicono", c="dica dicano", f="dir", r="dissi", s="dice", pp="detto", im="di'"),
    "bere": dict(p="bevo bevi beve beviamo bevete bevono", c="beva bevano", f="berr", r="bevvi", s="beve", pp="bevuto"),
    "sapere": dict(p="so sai sa sappiamo sapete sanno", c="sappia sappiano", f="sapr", r="seppi", pp="saputo", im="sappi", v="sappiate"),
    "potere": dict(p="posso puoi può possiamo potete possono", c="possa possano", f="potr", pp="potuto", im=""),
    "volere": dict(p="voglio vuoi vuole vogliamo volete vogliono", c="voglia vogliano", f="vorr", r="volli", pp="voluto", im="vogli", v="vogliate"),
    "dovere": dict(p="devo devi deve dobbiamo dovete devono", c="debba debbano", f="dovr", pp="dovuto", im=""),
    "venire": dict(p="vengo vieni viene veniamo venite vengono", c="venga vengano", f="verr", r="venni", pp="venuto"),
    "tenere": dict(p="tengo tieni tiene teniamo tenete tengono", c="tenga tengano", f="terr", r="tenni", pp="tenuto"),
    "rimanere": dict(p="rimango rimani rimane rimaniamo rimanete rimangono", c="rimanga rimangano", f="rimarr", r="rimasi", pp="rimasto"),
    "porre": dict(p="pongo poni pone poniamo ponete pongono", c="ponga pongano", f="porr", r="posi", s="pone", pp="posto"),
    "trarre": dict(p="traggo trai trae traiamo traete traggono", c="tragga traggano", f="trarr", r="trassi", s="trae", pp="tratto"),
    "condurre": dict(p="conduco conduci conduce conduciamo conducete conducono", c="conduca conducano", f="condurr", r="condussi", s="conduce", pp="condotto"),
    "salire": dict(p="salgo sali sale saliamo salite salgono", c="salga salgano", pp="salito"),
    "uscire": dict(p="esco esci esce usciamo uscite escono", c="esca escano", pp="uscito"),
    "morire": dict(p="muoio muori muore moriamo morite muoiono", c="muoia muoiano", pp="morto"),
    "sedere": dict(p="siedo siedi siede sediamo sedete siedono", c="sieda siedano", pp="seduto"),
    "udire": dict(p="odo odi ode udiamo udite odono", c="oda odano", pp="udito"),
    "togliere": dict(p="tolgo togli toglie togliamo togliete tolgono", c="tolga tolgano", r="tolsi", pp="tolto"),
    "cogliere": dict(p="colgo cogli coglie cogliamo cogliete colgono", c="colga colgano", r="colsi", pp="colto"),
    "scegliere": dict(p="scelgo scegli sceglie scegliamo scegliete scelgono", c="scelga scelgano", r="scelsi", pp="scelto"),
    "sciogliere": dict(p="sciolgo sciogli scioglie sciogliamo sciogliete sciolgono", c="sciolga sciolgano", r="sciolsi", pp="sciolto"),
    "spegnere": dict(p="spengo spegni spegne spegniamo spegnete spengono", c="spenga spengano", r="spensi", pp="spento"),
    "piacere": dict(p="piaccio piaci piace piacciamo piacete piacciono", c="piaccia piacciano", r="piacqui", pp="piaciuto"),
    "tacere": dict(p="taccio taci tace tacciamo tacete tacciono", c="taccia tacciano", r="tacqui", pp="taciuto"),
    "giacere": dict(p="giaccio giaci giace giacciamo giacete giacciono", c="giaccia giacciano", r="giacqui", pp="giaciuto"),
    "parere": dict(p="paio pari pare paiamo parete paiono", c="paia paiano", f="parr", r="parvi", pp="parso", im=""),
    "valere": dict(p="valgo vali vale valiamo valete valgono", c="valga valgano", f="varr", r="valsi", pp="valso"),
    "cuocere": dict(p="cuocio cuoci cuoce cuociamo cuocete cuociono", c="cuocia cuociano", r="cossi", pp="cotto"),
    "nuocere": dict(p="nuoccio nuoci nuoce nuociamo nuocete nuocciono", c="nuoccia nuocciano", r="nocqui", pp="nuociuto"),
    "vedere": dict(f="vedr", r="vidi", pp="visto"), "vivere": dict(f="vivr", r="vissi", pp="vissuto"), "cadere": dict(f="cadr", r="caddi", pp="caduto"),
    "empire": dict(g="empiendo", p="empio empi empie empiamo empite empiono", c="empia empiano", pp="empito"), "riempire": dict(g="riempiendo", p="riempio riempi riempie riempiamo riempite riempiono", c="riempia riempiano", pp="riempito"),
    "apparire": dict(p="appaio appari appare appariamo apparite appaiono", c="appaia appaiano", r="apparvi", pp="apparso"), "scomparire": dict(p="scompaio scompari scompare scompariamo scomparite scompaiono", c="scompaia scompaiano", r="scomparvi", pp="scomparso"),
    "aprire": dict(pp="aperto"), "coprire": dict(pp="coperto"), "offrire": dict(pp="offerto"), "soffrire": dict(pp="sofferto"), "scoprire": dict(pp="scoperto"), "cucire": dict(p="cucio cuci cuce cuciamo cucite cuciono", c="cucia cuciano", pp="cucito"),
}
# Solo passato remoto (io) e participio: nascere nacqui nato
_FORTI = """nascere nacqui nato|crescere crebbi cresciuto|conoscere conobbi conosciuto|leggere lessi letto|scrivere scrissi scritto|prendere presi preso|mettere misi messo|chiudere chiusi chiuso|chiedere chiesi chiesto|rispondere risposi risposto|ridere risi riso|decidere decisi deciso|perdere persi perso|correre corsi corso
rompere ruppi rotto|vincere vinsi vinto|piangere piansi pianto|dipingere dipinsi dipinto|stringere strinsi stretto|spingere spinsi spinto|fingere finsi finto|giungere giunsi giunto|aggiungere aggiunsi aggiunto|raggiungere raggiunsi raggiunto|volgere volsi volto|svolgere svolsi svolto|rivolgere rivolsi rivolto|scendere scesi sceso|spendere spesi speso|accendere accesi acceso|difendere difesi difeso|offendere offesi offeso
tendere tesi teso|nascondere nascosi nascosto|uccidere uccisi ucciso|dividere divisi diviso|uscire -|muovere mossi mosso|discutere discussi discusso|esprimere espressi espresso|dirigere diressi diretto|correggere corressi corretto|proteggere protessi protetto|friggere frissi fritto|distruggere distrussi distrutto|costringere costrinsi costretto|sorridere sorrisi sorriso|concludere conclusi concluso|escludere esclusi escluso|includere inclusi incluso
succedere successi successo|concedere concessi concesso|mordere morsi morso|ardere arsi arso|spargere sparsi sparso|immergere immersi immerso|emergere emersi emerso|assumere assunsi assunto|distinguere distinsi distinto|estinguere estinsi estinto|ungere unsi unto|pungere punsi punto|vivere -|invadere invasi invaso|evadere evasi evaso|persuadere persuasi persuaso|radere rasi raso|rodere rosi roso|esplodere esplosi esploso|fondere fusi fuso|confondere confusi confuso|diffondere diffusi diffuso
appendere appesi appeso|comprendere compresi compreso|sorprendere sorpresi sorpreso|riprendere ripresi ripreso|imprendere -|permettere permisi permesso|promettere promisi promesso|smettere smisi smesso|ammettere ammisi ammesso|trasmettere trasmisi trasmesso|commettere commisi commesso|scommettere scommisi scommesso|descrivere descrissi descritto|iscrivere iscrissi iscritto|eleggere elessi eletto|rileggere rilessi riletto|riconoscere riconobbi riconosciuto
percorrere percorsi percorso|soccorrere soccorsi soccorso|trascorrere trascorsi trascorso|occorrere -|commuovere commossi commosso|promuovere promossi promosso|interrompere interruppi interrotto|corrompere corruppi corrotto|convincere convinsi convinto|richiedere richiesi richiesto|dipendere dipesi dipeso|pretendere pretesi preteso|attendere attesi atteso|intendere intesi inteso|estendere estesi esteso|sospendere sospesi sospeso|arrendere arresi arreso|rendere resi reso|sconfiggere sconfissi sconfitto|affliggere afflissi afflitto|infrangere infransi infranto|cingere cinsi cinto|tingere tinsi tinto"""
# prefisso + verbo della tabella
_COME = {v: b for b, lista in {"porre": "comporre proporre disporre esporre imporre opporre supporre deporre scomporre", "trarre": "attrarre distrarre estrarre sottrarre contrarre", "condurre": "", "venire": "avvenire convenire intervenire prevenire svenire divenire", "tenere": "contenere mantenere ottenere sostenere trattenere appartenere ritenere",
                                       "cogliere": "accogliere raccogliere", "valere": "prevalere", "correre": "", "salire": "risalire", "uscire": "riuscire", "piacere": "dispiacere", "cadere": "accadere ricadere", "vedere": "rivedere"}.items() for v in lista.split()}
_DURRE = "produrre tradurre ridurre introdurre dedurre sedurre riprodurre".split()
_ISC = """capire finire pulire preferire spedire costruire unire ferire guarire punire tradire ubbidire obbedire impedire fornire colpire favorire fiorire restituire sostituire stabilire suggerire trasferire definire garantire gestire agire reagire chiarire condire digerire distribuire diminuire esaurire fallire guarnire inserire istruire arricchire arrossire dimagrire ingrandire
percepire proibire riferire ruggire smarrire sparire stupire subire appassire approfondire arrostire attribuire contribuire differire esibire inghiottire intuire marcire nutrire partorire scolpire seppellire tossire""".split()
_IRE = "dormire sentire partire servire seguire vestire divertire fuggire bollire avvertire pentire consentire inseguire eseguire mentire investire proseguire convertire".split()
_ERE = "credere temere vendere battere ricevere ripetere cedere godere combattere abbattere esistere assistere resistere insistere consistere splendere premere mietere".split()
_ERE_ALTRI = {"esistere": dict(pp="esistito"), "assistere": dict(pp="assistito"), "resistere": dict(pp="resistito"), "insistere": dict(pp="insistito"), "consistere": dict(pp="consistito"), "godere": dict(f="godr", pp="goduto"), "splendere": dict(pp="")}
_ARE = """amare parlare mangiare giocare studiare lavorare guardare ascoltare cantare ballare camminare saltare nuotare volare viaggiare arrivare entrare tornare ritornare restare diventare comprare pagare cercare trovare portare lasciare cominciare iniziare aspettare chiamare telefonare domandare raccontare spiegare insegnare imparare ricordare dimenticare pensare immaginare sognare sperare
provare usare aiutare salutare abbracciare baciare incontrare invitare visitare abitare cucinare tagliare lavare pettinare alzare svegliare sposare sedurre_ cambiare preparare ordinare desiderare amministrare gridare urlare disegnare colorare fotografare riparare aggiustare guidare parcheggiare sbagliare consigliare somigliare pregare legare toccare attaccare staccare mancare bruciare rovinare
rubare salvare curare controllare firmare mandare girare tirare lanciare buttare raffreddare riscaldare scaldare gelare nevicare_ contare calcolare misurare pesare moltiplicare indicare dedicare pubblicare comunicare criticare praticare educare scaricare caricare navigare negare piegare sprecare litigare obbligare interrogare osservare notare mostrare dimostrare creare curiosare esagerare esercitare evitare
funzionare allenare accettare rifiutare rispettare meritare ringraziare perdonare odiare invidiare copiare cambiare iniziare festeggiare passeggiare assaggiare appoggiare noleggiare lasciare fischiare rischiare macchiare apparecchiare sparecchiare invecchiare pigliare svegliare spogliare fasciare strisciare minacciare rinunciare annunciare pronunciare schiacciare spiare sciare inviare avviare rinviare deviare""".split()
_ARE = list(dict.fromkeys(v for v in _ARE if not v.endswith("_")))
_I_ACCENTATA = {"spiare", "sciare", "inviare", "avviare", "rinviare", "deviare"}   # «io invìo»: due i (tu invii, loro inviino)
_CON_ESSERE = set("""essere stare andare venire uscire partire arrivare entrare tornare ritornare restare rimanere diventare nascere morire cadere ricadere accadere avvenire succedere salire_ scendere_ crescere_ piacere dispiacere parere apparire scomparire sparire riuscire intervenire svenire divenire giungere esistere arrossire dimagrire costare emergere convenire_ prevalere_ appartenere_ dipendere consistere evadere_ valere""".split())
_TUTTI_E_DUE = set("giacere sedere salire risalire scendere correre crescere vivere volare saltare cambiare cominciare iniziare finire guarire migliorare passare bruciare gelare fuggire_ mancare invecchiare girare aumentare diminuire esplodere marcire appassire fiorire esaurire fondere ingrandire convenire prevalere appartenere evadere fallire somigliare bollire ardere splendere proseguire scattare cessare trascorrere".split())


def _spezza(dati: dict, pre: str) -> dict:
    return {k: " ".join(pre + x for x in v.split()) if k in ("p", "c", "rt", "imp", "ci") else pre + v if v and isinstance(v, str) else v for k, v in dati.items()}


_SOLO_TERZA = ("accadere", "avvenire")


@lru_cache(maxsize=1)
def _tabella() -> dict[str, dict]:
    t = {k: dict(v) for k, v in _IRREGOLARI.items()}
    for riga in _FORTI.replace("\n", "|").split("|"):
        if not riga.endswith(" -"):
            inf, r, pp = riga.split()
            t[inf] = dict(r=r, pp=pp)
    for v, base in _COME.items():
        t[v] = _spezza(t[base], v[:-len(base)])
    for v in _DURRE:
        pre = v[:-5]
        t[v] = {k: x.replace("condu", pre + "du").replace("condo", pre + "do") if isinstance(x, str) else x for k, x in t["condurre"].items()}
    for v in _SOLO_TERZA:
        t[v] = t.get(v, {}) | dict(solo3=True)
    for v in _ISC:
        t.setdefault(v, {})["isc"] = True
    for v in (*_IRE, *_ARE):
        t.setdefault(v, {})
    for v in _ERE:
        t.setdefault(v, {}).update(_ERE_ALTRI.get(v, {}))
    return t


def verbi() -> list[str]:
    return sorted(_tabella())


@lru_cache(maxsize=256)
def forme(inf: str) -> dict[str, list[str]] | None:
    """Tutti i tempi semplici di un verbo dell'elenco: {"presente": [6], …, "gerundio": [1], "participio": [1]}."""
    d = _tabella().get(inf)
    if d is None:
        return None
    are, ire = inf.endswith("are") and inf not in ("fare",), inf.endswith("ire") and inf != "dire"
    rad = inf[:-3]
    voc = "a" if are else "i" if ire else "e"
    duro = are and rad[-1:] in "cg"                                # cerco, cerchi
    molle = are and rad.endswith("i") and inf not in _I_ACCENTATA   # mangio, mangi
    accento = inf in _I_ACCENTATA
    r0 = rad[:-1] if molle else rad
    noi = (rad[:-1] if molle or accento else rad + "h" if duro else rad) + "iamo"
    if d.get("p"):
        pres = d["p"].split()
    elif are:
        i = r0 + "i" if molle else rad + ("hi" if duro else "i")
        pres = [rad + "o", i, rad + "a", noi, rad + "ate", rad + "ano"]
    elif d.get("isc"):
        pres = [rad + "isco", rad + "isci", rad + "isce", noi, rad + "ite", rad + "iscono"]
    else:
        pres = [rad + "o", rad + "i", rad + "e", noi, rad + ("ite" if ire else "ete"), rad + "ono"]
    if d.get("c"):
        c1, c6 = d["c"].split()
    elif are:
        c1 = pres[1]
        c6 = c1 + "no"
    else:
        c1 = pres[0][:-1] + "a"
        c6 = c1 + "no"
    cong = [c1, c1, c1, pres[3], pres[3][:-2] + "te", c6]
    debole = d["s"] if d.get("s") else rad + voc   # parla-, crede-, dormi-, face-
    imp = d["imp"].split() if d.get("imp") else [debole + x for x in ("vo", "vi", "va", "vamo", "vate", "vano")]
    ci = d["ci"].split() if d.get("ci") else [debole + x for x in ("ssi", "ssi", "sse", "ssimo", "ste", "ssero")]
    if d.get("rt"):
        rem = d["rt"].split()
    elif d.get("r"):
        x = d["r"][:-1]
        rem = [x + "i", debole + "sti", x + "e", debole + "mmo", debole + "ste", x + "ero"]
    else:
        rem = [debole + "i", debole + "sti", rad + {"a": "ò", "e": "é", "i": "ì"}[voc], debole + "mmo", debole + "ste", debole + "rono"]
    f = d.get("f") or ((r0 if rad.endswith(("ci", "gi")) and molle else rad + "h" if duro else rad) + ("er" if voc in "ae" else "ir"))
    fut = [f + x for x in ("ò", "ai", "à", "emo", "ete", "anno")]
    cond = [f + x for x in ("ei", "esti", "ebbe", "emmo", "este", "ebbero")]
    tu = d["im"] if "im" in d else pres[2] if are else pres[1]
    imper = ["", tu, cong[2], pres[3], d.get("v") or pres[4], cong[5]] if tu else []
    ger = d.get("g") or (rad + "endo" if ire else debole + "ndo")
    pp = d["pp"] if "pp" in d else rad + {"a": "ato", "e": "uto", "i": "ito"}[voc]
    if d.get("solo3"):   # accadere, avvenire, piovere: esistono solo «accade» e «accadono»
        pres, imp, rem, fut, cong, ci, cond = ([x if i in (2, 5) else "" for i, x in enumerate(y)] for y in (pres, imp, rem, fut, cong, ci, cond))
        imper = []
    return {"presente": pres, "imperfetto": imp, "passato remoto": rem, "futuro": fut, "congiuntivo presente": cong, "congiuntivo imperfetto": ci, "condizionale": cond, "imperativo": imper, "gerundio": [ger], "participio": [pp] if pp else []}


# ---- La domanda
_TEMPI = {
    "presente": r"(?:indicativo )?presente(?: indicativo| dell'indicativo)?|indicativo", "imperfetto": r"(?:indicativo )?imperfetto(?: indicativo| dell'indicativo)?", "passato remoto": r"passato remoto", "futuro": r"futuro(?: semplice)?",
    "congiuntivo presente": r"congiuntivo(?: presente)?|presente (?:del )?congiuntivo", "congiuntivo imperfetto": r"congiuntivo imperfetto|imperfetto (?:del )?congiuntivo", "condizionale": r"condizionale(?: presente)?", "imperativo": r"imperativo(?: presente)?",
    "gerundio": r"gerundio(?: presente)?", "participio": r"participio(?: passato)?", "passato prossimo": r"passato prossimo", "trapassato prossimo": r"trapassato prossimo|piuccheperfetto", "futuro anteriore": r"futuro anteriore",
    "congiuntivo passato": r"congiuntivo passato", "congiuntivo trapassato": r"congiuntivo trapassato|trapassato (?:del )?congiuntivo", "condizionale passato": r"condizionale passato",
}
_COMPOSTI = {"passato prossimo": "presente", "trapassato prossimo": "imperfetto", "futuro anteriore": "futuro", "congiuntivo passato": "congiuntivo presente", "congiuntivo trapassato": "congiuntivo imperfetto", "condizionale passato": "condizionale"}
_TEMPO = "|".join(f"(?P<t{i}>{x})" for i, x in sorted(enumerate(_TEMPI.values()), key=lambda c: -len(c[1])))
_PERSONA = r"(?:(?:alla |la |in )?(?P<quale>prima|seconda|terza) persona(?: (?P<num>singolare|plurale))? (?:del |al |dell'|all')?)?"
_VERBO = r"(?:di |del verbo |il verbo |verbo |per |d')?(?P<v>[a-z]{4,14})"
_INIZIO = r"(?i)\A(?:(?:qual è|qual'è|quale è|dimmi|scrivimi|come si (?:coniuga|fa)|fammi|mi (?:dici|coniughi|scrivi)|coniuga(?:mi|re|zione)?|coniugami) )?(?:il |lo |l'|la )?"
_CERCA = (re.compile(_INIZIO + _PERSONA + rf"(?:{_TEMPO}) {_VERBO}\Z"),
          re.compile(_INIZIO + rf"(?:coniugazione )?{_VERBO} (?:al |all'|nel |nell')?" + _PERSONA + rf"(?:{_TEMPO})\Z"))


_TUTTO = re.compile(r"(?i)\A(?:mi )?(?:coniuga(?:mi|re)?|coniugazione|coniughi)(?: (?:completa|tutto|intera))? (?:di |del verbo |il verbo |verbo )?(?P<v>[a-z]{4,14})\Z")


def _composto(inf: str, tempo: str) -> list[str]:
    if inf in _TUTTI_E_DUE or not forme(inf)["participio"]:
        return []
    con_essere, pp = inf in _CON_ESSERE, forme(inf)["participio"][0]
    aus = forme("essere" if con_essere else "avere")[_COMPOSTI[tempo]]
    return [f"{a} {pp[:-1] + ('o/a' if i < 3 else 'i/e') if con_essere else pp}" if inf not in _SOLO_TERZA or i in (2, 5) else "" for i, a in enumerate(aus)]


def risposta(testo) -> str:
    """La coniugazione chiesta, o "" se il verbo non e' dell'elenco o la frase dice altro."""
    if not isinstance(testo, str) or not 10 <= len(testo) <= 110 or "\n" in testo:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.").lower()
    if (m := _TUTTO.match(t)) and (dati := forme(m["v"])) and m["v"] not in _SOLO_TERZA:
        tempi = [x for x in ("presente", "imperfetto", "passato remoto", "futuro", "congiuntivo presente", "congiuntivo imperfetto", "condizionale")]
        gruppi = "\n\n".join("| | " + " | ".join(x.capitalize() for x in g) + " |\n|" + "---|" * (len(g) + 1) + "\n" + "\n".join(f"| {p} | " + " | ".join(dati[x][i] for x in g) + " |" for i, p in enumerate(PERSONE)) for g in (tempi[:4], tempi[4:]))
        return f"**{m['v'].capitalize()}**, gerundio {dati['gerundio'][0]}" + (f", participio {dati['participio'][0]}" if dati["participio"] else "") + f".\n\n{gruppi}"
    for r in _CERCA:
        m = r.match(t)
        if not m or (dati := forme(m["v"])) is None:
            continue
        inf, tempo = m["v"], list(_TEMPI)[next(i for i in range(len(_TEMPI)) if m[f"t{i}"])]
        if tempo == "imperativo" and not dati["imperativo"]:
            return ""
        sue = _composto(inf, tempo) if tempo in _COMPOSTI else dati[tempo]
        if not sue:
            return ""
        nome = f"{tempo[0].upper() + tempo[1:]} di **{inf}**"
        if len(sue) == 1:
            return f"{nome}: **{sue[0]}**."
        if m["quale"]:
            i = ("prima", "seconda", "terza").index(m["quale"]) + 3 * (m["num"] == "plurale")
            if not m["num"] or not sue[i]:
                return ""
            return f"**{PERSONE[i]} {sue[i]}**."
        che = "che " if tempo.startswith("congiuntivo") else ""
        return f"{nome}:\n\n" + "\n".join(f"- {che}{p} **{f}**" if tempo != "imperativo" else f"- **{f}** ({ {'lui/lei': 'lei, dando del lei'}.get(p, p)})" for p, f in zip(PERSONE, sue) if f)
    return ""
