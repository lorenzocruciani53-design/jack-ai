"""Gli avvisi che si mettono davanti a quello che Jack ha appena aperto (24/12/2026).

Un programma o un sito aperto per la prima volta mette davanti il suo benvenuto, una novita', l'avviso dei cookie. Una persona li toglie senza pensarci.
Jack ci spendeva un passo dell'AI ognuno, e a volte non capiva che quello che cercava stava li' sotto: il benvenuto di Edge copriva il sito appena aperto, e
lui scorreva e cercava dentro il benvenuto. Qui si tolgono da soli, e solo dicendo di NO: «Non ora», «Salta», «Continua senza accedere», «Solo i necessari».
«OK», «Continua», «Accetta» mai: li' decide l'AI, o l'utente. Tranne quando non c'e' niente da decidere: il programma risponde a un gesto di Jack con un messaggio
che ha un pulsante solo («Seleziona prima un iscritto.», OK). Lo si legge, lo si racconta e lo si chiude (solo_da_leggere).

Solo parole: niente da importare, niente che tocchi il computer. Le stesse parole per i cookie le usa il browser di Jack (pc_pagina.py).
"""
from __future__ import annotations

import re

# «Non adesso», in tante lingue. Non c'e' «Rifiuta» da solo: e' anche il pulsante di una chiamata in arrivo o di una licenza.
_NO = (
    r"non (?:ora|adesso)|(?:forse |magari )?pi[uù]['’]? tardi|magari dopo|salta(?: questo passaggio| per ora)?|no,? grazie|ricordamelo (?:pi[uù]['’]? tardi|dopo|tra \d+ giorni)|"
    r"(?:continua|inizia|avvia|vai avanti|procedi|naviga|usa \w{2,20}|usa) senza .{2,40}|non accedere|"
    r"not now|not right now|(?:maybe |do it |sign in |set up )?later|skip(?: for now| this step| this| sign[- ]?in| intro| tour| setup)?|no,? thanks?(?: you)?|remind me (?:later|tomorrow|in \d+ days)|"
    r"(?:start|continue|proceed|browse|go on|use \w{2,20}|use) without .{2,40}|don['’]?t sign in|stay signed out|i['’]ll do (?:it|this) later|"
    r"nicht jetzt|jetzt nicht|(?:vielleicht )?später(?: erinnern)?|überspringen|nein,? danke|ohne .{2,40} (?:fortfahren|starten|beginnen|weiter|weitermachen)|(?:weiter|fortfahren|starten) ohne .{2,40}|"
    r"pas maintenant|(?:peut-être )?plus tard|ignorer|passer(?: cette étape)?|non,? merci|(?:continuer|commencer|démarrer|poursuivre|utiliser \w{2,20}) sans .{2,40}|me le rappeler plus tard|"
    r"ahora no|(?:quizás |tal vez )?más tarde|omitir(?: por ahora)?|saltar|no,? gracias|(?:continuar|empezar|iniciar|comenzar|usar \w{2,20}) sin .{2,40}|"
    r"agora não|(?:talvez )?mais tarde|pular|ignorar|não,? obrigad[oa]|(?:continuar|começar|iniciar|usar \w{2,20}) sem .{2,40}|"
    r"ara no|més tard|omet|no,? gràcies|(?:continua|comença) sense .{2,40}|"
    r"niet nu|(?:misschien )?later|overslaan|nee,? bedankt|(?:doorgaan|beginnen|starten) zonder .{2,40}|zonder .{2,40} doorgaan|"
    r"inte nu|(?:kanske )?senare|hoppa över|nej,? tack|(?:fortsätt|börja|starta) utan .{2,40}|"
    r"ikke n[uå]|(?:måske |kanskje )?senere|spring over|hopp over|nej,? tak|nei,? takk|(?:fortsæt|fortsett|start) (?:uden|uten) .{2,40}|"
    r"ei nyt|(?:ehkä )?myöhemmin|ohita|ei,? kiitos|(?:jatka|aloita) ilman .{2,40}|"
    r"nie teraz|(?:może )?później|pomiń|nie,? dziękuję|(?:kontynuuj|rozpocznij|zacznij) bez .{2,40}|"
    r"teď ne|(?:možná )?později|přeskočit|ne,? děkuji|(?:pokračovat|začít) bez .{2,40}|teraz nie|(?:možno )?neskôr|preskočiť|nie,? ďakujem|(?:pokračovať|začať) bez .{2,40}|"
    r"most nem|(?:talán )?később|kihagyás|nem,? köszönöm|(?:folytatás|indítás) .{2,30} nélkül|.{2,30} nélkül (?:folytatom|folytatás)|"
    r"nu acum|(?:poate )?mai târziu|omite(?:ți)?|ignoră|nu,? mulțumesc|(?:continu(?:ă|ați)|începe(?:ți)?) fără .{2,40}|"
    r"не сейчас|(?:может быть,? )?позже|пропустить|нет,? спасибо|(?:продолжить|начать) без .{2,40}|не зараз|пізніше|пропустити|ні,? дякую|(?:продовжити|почати) без .{2,40}|"
    r"не сега|по-късно|пропускане|пропусни|не,? благодаря|(?:продължаване|започване) без .{2,40}|ne sada|kasnije|preskoči|ne,? hvala|nastavi bez .{2,40}|не сада|касније|прескочи|ne zdaj|pozneje|"
    r"όχι τώρα|αργότερα|παράλειψη|όχι,? ευχαριστώ|(?:συνέχεια|έναρξη) χωρίς .{2,40}|şimdi değil|(?:belki )?daha sonra|atla|hayır,? teşekkürler|.{2,40} olmadan (?:devam et|başla|başlat)|"
    r"jangan sekarang|bukan sekarang|nanti(?: saja)?|lewati|langkau|tidak,? terima kasih|(?:lanjutkan|mulai) tanpa .{2,40}|không phải bây giờ|để sau|bỏ qua|không,? cảm ơn|"
    r"後で(?:行う)?|今はしない|今は(?:行わない|しません)|スキップ|いいえ[、,]? ?結構です|.{2,30}(?:せずに|なしで|しないで)(?:続行|続ける|開始|始める)(?:する)?|"
    r"稍[后後](?:再说|再說|提醒我)?|以[后後]再[说說]|[暂暫]不|以[后後]|[现現]在不|跳[过過]|不用了|不[,，]? ?[谢謝]{2}|(?:不|[无無]需).{1,16}(?:[继繼][续續]|[开開]始)|"
    r"나중에(?: 하기| 알림)?|지금은? ?안 ?함|건너뛰기|아니[요오],? ?괜찮습니다|.{1,20} ?없이 (?:계속|시작)(?:하기)?|"
    r"ليس الآن|لاحق[ًا]{1,2}|تخطي|تخطٍ|لا[,،]? شكر[ًا]{1,2}|(?:ال)?(?:متابعة|بدء) (?:بدون|من دون) .{2,40}|לא עכשיו|מאוחר יותר|דלג|דילוג|לא,? תודה|(?:המשך|התחל) (?:ללא|בלי) .{2,40}|"
    r"अभी नहीं|बाद में|छोड़ें|ไม่ใช่ตอนนี้|ข้าม|ไว้ทีหลัง|ไว้คราวหน้า|اکنون نه|بعدا|رد شدن"
)
NO = re.compile(rf"(?i)^\W*(?:{_NO})\W*$")

# «No» all'avviso dei cookie. Senza segni strani: la stessa scritta va anche nella pagina (JavaScript), dentro pc_pagina.py.
COOKIE_NO = (
    r"rifiut[ao](?: tutt[oi])?(?: i)?(?: cookies?)?(?: (?:non (?:necessari|tecnici|essenziali|indispensabili|obbligatori)|facoltativi|opzionali|di profilazione|di terze parti))?(?: e (?:chiudi|continua))?|non accett(?:o|are)|"
    r"continua senza accettare|chiudi e (?:rifiuta|continua senza accettare)|(?:usa |accetta |consenti )?(?:solo|soltanto) (?:i |gli |quelli )?(?:cookie )?(?:strettamente )?(?:essenziali|necessari|tecnici|indispensabili)(?: cookie)?|"
    r"(?:usa|accetta|consenti) (?:solo )?(?:i )?(?:cookie )?(?:strettamente )?(?:essenziali|necessari|tecnici|indispensabili)|(?:no|no,) grazie|no thanks|no, thanks|"
    r"(?:reject|decline|deny|refuse)(?: all)?(?: optional| non-essential| additional)?(?: cookies)?|(?:accept |allow |use )?only (?:strictly )?(?:necessary|essential|required)(?: cookies)?|"
    r"(?:accept|allow|use) (?:strictly )?(?:necessary|essential|required)(?: cookies)?(?: only)?|(?:strictly )?(?:necessary|essential|required)(?: cookies)? only|continue without accepting|(?:i )?do(?: not|n['’]t) (?:accept|consent|agree|allow)(?: all)?|"
    r"(?:alle |alles |alle cookies |cookies )?ablehnen(?: und schließen)?|(?:nur|ausschließlich) (?:technisch )?(?:notwendige|erforderliche|essenzielle|essentielle)(?: cookies)?(?: akzeptieren| zulassen| erlauben| verwenden)?|"
    r"(?:weiter |fortfahren )?ohne (?:einwilligung|zustimmung)(?: fortfahren| weiter)?|"
    r"(?:tout |tous |je )?(?:refuser?|rejeter)(?: tout| tous| tous les cookies| les cookies| et fermer| et continuer)?|continuer sans accepter|(?:uniquement|seulement) (?:les )?(?:cookies )?(?:nécessaires|essentiels)|"
    r"(?:cookies )?(?:nécessaires|essentiels) (?:uniquement|seulement)|rechazar(?: todo| todos| todas| todas las cookies| las cookies| cookies)?|(?:usar |aceptar |permitir )?s[oó]lo (?:las )?(?:cookies )?(?:necesarias|esenciales|técnicas)|"
    r"continuar sin aceptar|(?:rejeitar|recusar)(?: tudo| todos| todos os cookies| cookies)?|(?:apenas|somente|só) (?:os )?(?:cookies )?(?:necessários|essenciais)|continuar sem aceitar|"
    r"rebutja(?: totes| tot| les galetes)?|només les necessàries|(?:alles |alle |alle cookies |cookies )?(?:weigeren|afwijzen)|alleen (?:de )?(?:noodzakelijke|essentiële|functionele)(?: cookies)?(?: accepteren| toestaan)?|"
    r"(?:avvisa|neka)(?: alla| alla cookies| alla kakor)?|(?:endast|bara) nödvändiga(?: cookies| kakor)?|(?:afvis|avvis)(?: alle| alle cookies)?|(?:kun|bare) nødvendige(?: cookies| informasjonskapsler)?|"
    r"hylkää(?: kaikki)?|vain välttämättömät(?: evästeet)?|odrzuć(?: wszystkie| wszystko| opcjonalne)?|tylko niezbędne(?: pliki cookie)?|odmítnout(?: vše| všechny| vše kromě nezbytných)?|(?:pouze|jen) nezbytné(?: cookies)?|"
    r"odmietnuť(?: všetko| všetky)?|(?:iba|len) nevyhnutné(?: cookies)?|(?:az összes |összes |mindet |mindent )?elutasít(?:ás|ása|om)?|csak a szükséges(?:ek| sütik| cookie-k)?|"
    r"(?:respinge|refuz[aă]?)(?:ți)?(?: toate| tot)?|(?:doar|numai) (?:cele )?(?:strict )?necesare|отклонить(?: все| всё)?|только необходимые(?: файлы cookie)?|відхилити(?: все| всі)?|(?:лише|тільки) необхідні|"
    r"отхвърл(?:яне|и)(?: на всички| всички)?|само необходимите|απόρριψη(?: όλων)?|μόνο (?:τα )?απαραίτητα|(?:tümünü |hepsini )?reddet|(?:yalnızca|sadece) gerekli(?: çerezler)?(?: kabul et)?|"
    r"odbij(?: sve)?|samo (?:neophodni|nužni|nužne|nužno)(?: kolačići)?|zavrni(?: vse)?|samo nujni(?: piškotki)?|tolak(?: semua)?|hanya yang diperlukan|từ chối(?: tất cả)?|"
    r"(?:すべて|全て|すべてを)?拒否(?:する)?|(?:必須|必要な)(?:の)?(?:cookie|クッキー|もの)?のみ(?:を?許可|を?受け入れる)?|(?:全部|一律)?拒[绝絕](?:全部|所有)?|[仅僅只](?:使用|接受|允许|允許)?必要(?:的)?(?: ?cookie)?|"
    r"(?:모두 )?거부(?:하기)?|필수(?: 쿠키)?만(?: 허용| 동의)?|رفض(?: الكل| الجميع)?|الضرورية فقط|דחה(?: הכל| הכול)?|דחיית הכול|רק הכרחיות|ปฏิเสธ(?:ทั้งหมด)?"
)
_COOKIE_NO = re.compile(rf"(?i)^\W*(?:x\s+)?(?:{COOKIE_NO})\W*$")   # «X Continua senza accettare»
_SOLO_NECESSARI = re.compile(r"(?i)necess|essen[tz]i|esencial|indispens|tecnic|técnic|notwendig|erforderlich|nécessaire|noodzakelijk|nödvändig|nødvendig|välttämätt|niezbędn|nezbytn|nevyhnutn|szükséges|"
                             r"необходим|необхідн|απαραίτητ|gerekli|neophod|nužn|nujn|required|必[要須须]|필수|ضروري|הכרחי")
PARLA_DI_COOKIE = (r"cookie|kakor|informasjonskapsler|evästei?|sütik|çerez|kolačić|piškotk|galetes|biscoitos|クッキー|쿠키|עוגיות|คุกกี้|ملفات تعريف الارتباط|consens[ou]|consent|einwilligung|consentement|"
                   r"consentimiento|consentimento|tracciament|tracking|privacy")
_COOKIE = re.compile(rf"(?i){PARLA_DI_COOKIE}")
_ACCETTA = re.compile(r"(?i)accett|accept|agree|allow|consent|akzept|zustimm|einverstanden|erlauben|zulassen|autoris|acept|aceit|permit|toestaan|akkoord|godkänn|tillåt|godta|godkend|tillad|tillat|hyväksy|salli|"
                      r"akcept|zgadzam|zezw|přij|souhlas|povol|prija|súhlas|elfogad|engedély|принять|соглас|разреш|прийня|погодж|дозвол|приема|съгласен|αποδοχ|αποδέχ|συμφων|kabul|izin ver|prihva|slaž|sprejm|strinjam|"
                      r"terima|setuju|izinkan|chấp nhận|đồng ý|cho phép|許可|同意|受け入れ|接受|允许|允許|동의|수락|허용|قبول|موافق|السماح|אישור|אשר|קבל|ยอมรับ|อนุญาต")
_SCEGLIE = re.compile(r"(?i)preferen|personalizz|customi[sz]e|anpassen|personnalis|personaliz")  # «Gestisci preferenze»: vuole scegliere lui quali
_DOVE_SI_PREME = ("Button", "Hyperlink", "SplitButton")
_ELENCHI = ("ListItem", "DataItem", "TreeItem")


def benvenuto(elementi: list[dict]) -> dict | None:
    """Una finestrella davanti a tutto (benvenuto, novita', pubblicita', «Accedi»): poche cose, niente elenchi, e un pulsante che dice «non adesso»."""
    propri = [e for e in elementi if e.get("t") != "TabItem" and not e.get("b")]
    if len(propri) > 14 or any(e.get("t") in _ELENCHI for e in propri):
        return None
    return next((e for e in propri if e.get("t") in _DOVE_SI_PREME and NO.match(str(e.get("n") or "").strip())), None) or _non_consentire(propri)


# Il secondo benvenuto di Edge (25/12/2026): due pallini, «Consenti» e «Non consentire», e «Conferma e continua» spento finche' non se ne sceglie uno.
_NON_PERMETTO = re.compile(
    r"(?i)^\W*(?:non (?:consent|permett|autorizz|condivid|invia)\w*|(?:don['’]t|do not) (?:allow|share|send|permit)|nicht (?:zulassen|erlauben|teilen|senden)|ne pas (?:autoriser|partager|envoyer|permettre)|"
    r"no (?:permitir|compartir|enviar|autorizar)|n[ãa]o (?:permitir|partilhar|compartilhar|enviar|autorizar)|niet (?:toestaan|delen)|tillåt inte|tillad ikke|ikke till?at|älä salli|nie zezwalaj|nepovolit|nepovoliť|"
    r"nem engedélyez\w*|ne engedélyez\w*|nu permite\w*|не разрешать|не дозволяти|не позволявай|να μην επιτρέπεται|izin verme|ne dopusti|ne dozvoli|ne dovoli|jangan izinkan|không cho phép|許可しない|不允许|不允許|"
    r"허용 ?안 ?함|عدم السماح|אל תאפשר|ไม่อนุญาต)(?!\w).{0,60}$")
_POI_AVANTI = re.compile(
    r"(?i)^\W*(?:conferm|continu|avanti|prosegui|confirm|next|done|best[äa]tig|weiter|fortfahren|suivant|siguiente|seguinte|avançar|bevestig|doorgaan|volgende|bekräfta|fortsätt|nästa|bekræft|fortsæt|bekreft|fortsett|"
    r"vahvista|jatka|potwierdź|kontynuuj|dalej|potvrdit|pokračovat|potvrdiť|pokračovať|megerősít|folytat|tovább|confirmă|подтвер|продолж|далее|підтверд|продовж|далі|потвър|επιβεβαί|συνέχ|onayla|devam|potvrdi|nastavi|"
    r"potrdi|konfirmasi|lanjut|xác nhận|tiếp tục|確認|続行|次へ|确认|確認|继续|繼續|확인|계속|تأكيد|متابعة|אישור|המשך|ยืนยัน|ดำเนินการต่อ).{0,40}$")


def _non_consentire(propri: list[dict]) -> dict | None:
    """Il pallino del «no» e, quando e' scelto, il pulsante per andare avanti."""
    detto = lambda e: str(e.get("n") or "").strip()  # noqa: E731
    pallini = [e for e in propri if e.get("t") == "RadioButton"]
    no = next((e for e in pallini if _NON_PERMETTO.match(detto(e))), None)
    avanti = next((e for e in propri if e.get("t") in _DOVE_SI_PREME and _POI_AVANTI.match(detto(e))), None)
    if len(pallini) != 2 or no is None or avanti is None or not all(_ACCETTA.search(detto(e)) or e is no for e in pallini):
        return None
    if not scelto(no):
        return no
    return None if "spent" in str(avanti.get("s") or "") else avanti


def scelto(e: dict) -> bool:
    return "scelta" in str(e.get("s") or "").split(", ")


def parla_di_cookie(testo: str) -> bool:
    return bool(_COOKIE.search(testo))


def cookie(elementi: list[dict]) -> dict | None:
    """Il «no» dell'avviso dei cookie. Una frase che ne parla, il pulsante per rifiutare li' vicino e, se quello dice solo «Rifiuta», accanto anche quello per
    accettare: un «Rifiuta» da solo in un programma d'ufficio e' un'altra cosa."""
    frasi = [e for e in elementi if len(str(e.get("n") or "")) > 18 and _COOKIE.search(e["n"]) and e.get("t") not in ("Hyperlink", "Edit", "TabItem", "Document")]
    if not frasi:
        return None
    vicino = lambda a, b, x, y: abs(a["x"] - b["x"]) <= x and abs(a["y"] - b["y"]) <= y
    for e in elementi:
        n = str(e.get("n") or "").strip()
        if e.get("t") not in _DOVE_SI_PREME or not _COOKIE_NO.match(n) or not any(vicino(e, f, 1100, 420) for f in frasi):
            continue
        if _SOLO_NECESSARI.search(n) or any(o is not e and o.get("t") in _DOVE_SI_PREME and _ACCETTA.search(str(o.get("n") or "")) and vicino(e, o, 760, 170) for o in elementi):
            return e
    return None


# Il pulsante che vuol dire «ho letto», come si chiama nelle finestre del sistema in ogni lingua. Non «Continua» o «Accetta»: quelli mandano avanti qualcosa.
_HO_LETTO = re.compile(r"(?i)^\W*(?:ok(?:ay|ej|é)?|va bene|d['’]accordo|(?:ho )?capito|chiudi|got it|dismiss|close|verstanden|schließen|compris|d['’]accord|fermer|aceptar|entendido|cerrar|entendi|aceitar|fechar|"
                       r"d['’]acord|ados|begrepen|sluiten|uppfattat|stäng|luk|lukk|selvä|sulje|rozumiem|zamknij|zavřít|zavrieť|u redu|v redu|zatvori|zapri|értem|bezárás|închide|am înțeles|tamam|kapat|labi|gerai|sulge|"
                       r"ок|понятно|закрыть|зрозуміло|закрити|добре|затваряне|у реду|затвори|κλείσιμο|tutup|đóng|閉じる|了解|确定|確定|知道了|关闭|關閉|확인|닫기|موافق|حسن[ًا]{1,2}|إغلاق|אישור|סגור|הבנתי|ตกลง|ปิด|ठीक(?: है)?|تأیید)\W*$")
# Un messaggio che dice che cosa succedera' («Il computer verra' riavviato», «Premi OK per pagare»): li' il pulsante fa qualcosa.
_SUCCEDE = re.compile(r"(?i)[?？؟;]\s*$|[?？؟]|\b(?:verr|sar)(?:à\b|a['’]|anno\b)|\b(?:sta(?:i|nno)? per|will|(?:is|are) (?:about|going) to|would|wird|werden|sera|seront|serán?|será|se va a|vai ser)\b|"
                      r"\b(?:premi|premere|clicca\w*|fai clic|fare clic|press|click|tap|drück\w*|klick\w*|appuyez|cliquez|pulse|pulsa|haga clic|clique)\b|riavvi|restart|reboot|neu ?start|redémarr|reinici|"
                      r"\b(?:accett|licenz|licen[sc]e|terms\b|condizioni)")


# Un lavoro che va avanti («Invio in corso: 3 di 20»): chiudere quella finestra lo ferma.
_VA_AVANTI = re.compile(r"(?i)\bin (?:corso|progress)\b|\battend|\bwait\b|\b(?:up|down)?loading\b|\bwarten\b|\bläuft\b|\bpatient|\ben (?:cours|curso)\b|\bem (?:curso|andamento)\b|\besper[ea]\b|\baguarde\b|"
                        r"\d\s?%|(?<![\d/.-])\d+\s?(?:di|of|von|sur|de|/(?!0\d))\s?\d+\b(?![/.-]\d)|(?:\.{3}|…)\W*$")


# «Appoggia la carta sul lettore», «annota questo codice», «salva prima di continuare»: prima di premere «OK» c'e' da fare qualcosa.
_PRIMA_C_E_DA_FARE = re.compile(
    r"(?i)\bprima di (?:continu|prosegu|prem|chiud)\w*|\bbefore (?:you )?(?:continu|proceed|click|clos)\w*|\bannot\w+|\bwrite (?:it |this |them )?down\b|\bcodice di (?:recupero|sicurezza|attivazione)\b|"
    r"\brecovery (?:code|key)\b|\bpassword\b|\b(?:inseri\w+|appoggi\w+|colleg\w+|attacc\w+|insert|connect|plug)\b[^.!]{0,40}\b(?:chiavetta|carta|smart ?card|scheda|usb|disco|cd|dvd|cavo|token|lettore|card|stick|"
    r"disk|cable|reader)\b|\bal mese\b|\bper month\b|\bperiodo di prova\b|\bfree trial\b")


def solo_da_leggere(elementi: list[dict]) -> tuple[dict, str] | None:
    """Un messaggio che non chiede niente: qualche scritta e un pulsante solo che dice «ho letto». (il pulsante, che cosa dice). Con due pulsanti, un campo, un prezzo o una domanda decide l'AI."""
    from . import parole_pc
    propri = [e for e in elementi if not e.get("cornice") and not e.get("b") and e.get("t") not in ("Image", "Separator", "TitleBar")]
    tasti = [e for e in propri if e.get("t") != "Text"]
    detto = " ".join(" ".join(str(e.get("n") or "") for e in propri if e.get("t") == "Text").split())
    if len(tasti) != 1 or tasti[0].get("t") != "Button" or not _HO_LETTO.match(str(tasti[0].get("n") or "")) or len(propri) > 7 or not 1 < len(detto) <= 500:
        return None
    return None if _SUCCEDE.search(detto) or _VA_AVANTI.search(detto) or _PRIMA_C_E_DA_FARE.search(detto) or parole_pc.PAGA.search(detto) else (tasti[0], detto)


def risponde_ai_cookie(nome) -> bool:
    """Jack (o l'utente, tramite lui) sta gia' rispondendo all'avviso: non si risponde due volte."""
    n = str(nome or "")
    return bool(_COOKIE.search(n) or _COOKIE_NO.match(n.strip()) or _ACCETTA.search(n) or _SCEGLIE.search(n))
