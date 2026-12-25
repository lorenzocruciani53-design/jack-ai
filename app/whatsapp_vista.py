"""Cosa c'e' ADESSO su WhatsApp, detto in chiaro a Jack.

Dal PC arriva l'elenco di quello che si vede nella finestra (app/elementi.py): una riga per chat, con l'ultimo messaggio.
I dati sono giusti, ma il modello li leggeva male: con «Nonna 01:32 Foto» rispondeva «non ha ancora risposto» (ripeteva
quello che aveva visto prima), con «Da leggere 2» diceva «2 messaggi» (sono 2 chat, e magari non si vedono senza
scorrere). Test notturni, 19-22/12/2026: 7 giusti su 15 nei non letti, 15 su 31 nelle risposte.

Qui l'elenco si legge con delle regole, senza AI, e in fondo si aggiunge quello che ne segue: chi ha scritto per ultimo
nella chat aperta e in quelle nominate dall'utente, quanti messaggi non letti e da chi, e quando l'elenco non basta. Sta
sul server, quindi vale anche per i PC con Jack non ancora aggiornato."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from . import parole_pc

# Una riga per lingua: come si riconosce dai nomi delle caselle, «messaggi non letti», «Tu», e oggi ieri lunedì … domenica (con «/» fra due modi di scriverlo, «_» per lo spazio).
# Italiano, inglese, spagnolo, francese, tedesco e portoghese sono quelle guardate meglio; nelle altre, dove una parola non e' quella giusta, la riga resta com'e' e la legge l'AI.
_LINGUE = {
    "it": (r"messaggio|cerca o", r"messaggi?o? non lett[oi]", "Tu", "oggi ieri lunedì/lunedi martedì/martedi mercoledì/mercoledi giovedì/giovedi venerdì/venerdi sabato domenica"),
    "en": (r"\bmessage\b|\bsearch", r"unread messages?", "You", "today yesterday monday tuesday wednesday thursday friday saturday sunday"),
    "es": (r"mensaje|\bbusca", r"mensajes? (?:no leídos?|sin leer)", "Tú/Vos/Usted", "hoy ayer lunes martes miércoles jueves viernes sábado domingo"),
    "fr": (r"\bmessage\b|recherche|discussion", r"messages? non lus?", "Vous/Toi/Tu", "aujourd'hui hier lundi mardi mercredi jeudi vendredi samedi dimanche"),
    "de": (r"nachricht|suche", r"ungelesene nachricht(?:en)?", "Du/Sie", "heute gestern montag dienstag mittwoch donnerstag freitag samstag/sonnabend sonntag"),
    "pt": (r"mensagem|pesquis|procur", r"mensage(?:m|ns) (?:não lidas?|por ler)", "Você/Tu", "hoje ontem segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo"),
    "ca": (r"missatge|\bxat", r"missatges? (?:no llegits?|sense llegir)", "Tu/Vós/Vostè", "avui ahir dilluns dimarts dimecres dijous divendres dissabte diumenge"),
    "ro": (r"mesaj|c[ăa]ut", r"mesaje? necitite?", "Tu/Dvs./Dumneavoastră", "astăzi/azi ieri luni marți/marţi miercuri joi vineri sâmbătă duminică"),
    "nl": (r"bericht|zoek", r"ongelezen bericht(?:en)?", "Jij/Je/U", "vandaag gisteren maandag dinsdag woensdag donderdag vrijdag zaterdag zondag"),
    "sv": (r"meddeland|\bsök", r"olästa? meddelanden?", "Du", "idag/i_dag igår/i_går måndag tisdag onsdag torsdag fredag lördag söndag"),
    "da": (r"besked|\bsøg", r"ulæste? besked(?:er)?", "Du/Dig", "i_dag i_går mandag tirsdag onsdag torsdag fredag lørdag søndag"),
    "no": (r"melding|\bsøk", r"uleste? melding(?:er)?", "Du/Deg", "i_dag i_går mandag tirsdag onsdag torsdag fredag lørdag søndag"),
    "fi": (r"viesti|\bhae\b|\bhaku|\betsi", r"lukematon(?:ta)? viestiä?", "Sinä", "tänään eilen maanantai/maanantaina tiistai/tiistaina keskiviikko/keskiviikkona torstai/torstaina perjantai/perjantaina "
           "lauantai/lauantaina sunnuntai/sunnuntaina"),
    "et": (r"sõnum|\botsi", r"lugemata sõnum(?:it)?", "Sina/Teie", "täna eile esmaspäev teisipäev kolmapäev neljapäev reede laupäev pühapäev"),
    "lv": (r"\bziņ|meklē", r"nelasīt[asuāi]{1,2} ziņ(?:as?|u|ojum\w{1,2})", "Jūs/Tu", "šodien vakar pirmdiena otrdiena trešdiena ceturtdiena piektdiena sestdiena svētdiena"),
    "lt": (r"žinut|pranešim|ieško", r"ne(?:per)?skaityt\w{1,3} (?:žinu[tč]\w{1,3}|pranešim\w{1,3})", "Jūs/Tu", "šiandien vakar pirmadienis antradienis trečiadienis ketvirtadienis penktadienis šeštadienis "
           "sekmadienis"),
    "pl": (r"wiadomo|szuka", r"nieprzeczytan\w{1,3} wiadomo[śs]ci?", "Ty", "dzisiaj/dziś wczoraj poniedziałek wtorek środa czwartek piątek sobota niedziela"),
    "cs": (r"zpráv|hled", r"nepřečten\w{1,3} zpráv\w?", "Vy/Ty", "dnes včera pondělí úterý středa čtvrtek pátek sobota neděle"),
    "sk": (r"správ|hľada", r"neprečítan\w{1,3} správ\w?", "Vy/Ty", "dnes včera pondelok utorok streda štvrtok piatok sobota nedeľa"),
    "sl": (r"sporočil|\bišči|iskanj", r"neprebran\w{1,3} sporočil\w?", "Vi/Ti", "danes včeraj ponedeljek torek sreda četrtek petek sobota nedelja"),
    "hr": (r"poruk|pretra|\btraži", r"nepročitan\w{1,3} poruk\w", "Vi/Ti", "danas jučer/juče ponedjeljak/ponedeljak utorak srijeda/sreda četvrtak petak subota nedjelja/nedelja"),
    "sr": (r"порук|претра", r"непрочитан\w{1,3} порук\w", "Ви/Ти", "данас јуче понедељак уторак среда четвртак петак субота недеља"),
    "bg": (r"съобщени|\bтърс", r"непрочетен\w{1,2} съобщени\w", "Вие/Ти", "днес вчера понеделник вторник сряда четвъртък петък събота неделя"),
    "ru": (r"сообщени|поиск|\bнайти|\bискать", r"непрочитанн\w{2,3} сообщени\w", "Вы", "сегодня вчера понедельник вторник среда четверг пятница суббота воскресенье"),
    "uk": (r"повідомлен|пошук|\bзнайти|\bшука", r"непрочитан\w{1,3} повідомлен\w{1,3}", "Ви", "сьогодні вчора/учора понеділок вівторок середа четвер п'ятниця субота неділя"),
    "el": (r"μ[ηή]ν[υύ]μα|αναζ[ηή]τ", r"(?:μη αναγνωσμέν[οα]|αδιάβαστ[οα]) μ(?:ήνυμα|ηνύματα)", "Εσείς/Εσύ", "σήμερα χθες/χτες/εχθές δευτέρα τρίτη τετάρτη πέμπτη παρασκευή σάββατο κυριακή"),
    "hu": (r"üzenet|\bkeres", r"olvasatlan üzenet", "Ön/Te", "ma tegnap hétfő kedd szerda csütörtök péntek szombat vasárnap"),
    "tr": (r"mesaj.{0,30}\byaz|\barat|sohbet", r"okunmamış mesaj", "Siz/Sen", "bugün dün pazartesi salı çarşamba perşembe cuma cumartesi pazar"),
    "id": (r"pesan|\bcari\b|obrolan", r"pesan (?:yang )?belum dibaca", "Anda", "hari_ini kemarin senin selasa rabu kamis jumat/jum'at sabtu minggu"),
    "ms": (r"mesej|sembang", r"mesej (?:yang )?(?:belum|tidak) dibaca", "Anda", "hari_ini semalam/kelmarin isnin selasa rabu khamis jumaat sabtu ahad"),
    "vi": (r"tin nhắn|\btìm", r"tin nhắn chưa đọc", "Bạn", "hôm_nay hôm_qua thứ_hai thứ_ba thứ_tư thứ_năm thứ_sáu thứ_bảy chủ_nhật"),
    "fil": (r"mensahe|hanap", r"(?:na )?(?:hindi (?:pa )?nabasang|unread na) (?:mensahe|message)", "Ikaw", "ngayon/ngayong_araw kahapon lunes martes miyerkules huwebes biyernes sabado linggo"),
    "sw": (r"ujumbe|tafuta", r"(?:ujumbe|jumbe) (?:ambao |ambazo )?ha(?:u|zi)jasomwa", "Wewe", "leo jana jumatatu jumanne jumatano alhamisi ijumaa jumamosi jumapili"),
    "ar": (r"رسال|بحث|محادث|دردش", r"(?:رسائل|رسالة) غير مقروءة", "أنت", "اليوم أمس/الأمس الاثنين/الإثنين الثلاثاء الأربعاء الخميس الجمعة السبت الأحد"),
    "fa": (r"پیام|جستجو|گفتگو|گپ", r"پیام خوانده ?نشده", "شما", "امروز دیروز دوشنبه سه‌شنبه/سه_شنبه چهارشنبه پنجشنبه/پنج‌شنبه/پنج_شنبه جمعه شنبه یکشنبه"),
    "ur": (r"پیغام|تلاش|چیٹ", r"(?:غیر پڑھے|بغیر پڑھے|نہ پڑھے گئے|ان پڑھے)(?: ہوئے)? پیغام(?:ات)?", "آپ", "آج کل/گزشتہ_کل پیر/سوموار منگل بدھ جمعرات جمعہ ہفتہ اتوار"),
    "he": (r"הודע|חיפוש|\bחפש|צ['׳]אט|שיחה", r"(?:הודעות|הודעה) (?:שלא|לא|שטרם) נקרא(?:ו|ה)", "את/ה|אתה|את", "היום אתמול יום_שני יום_שלישי יום_רביעי יום_חמישי יום_שישי יום_שבת/שבת יום_ראשון"),
    "hi": (r"मैसेज|संदेश|खोज|चैट", r"(?:अपठित|बिना पढ़े(?: हुए)?|नहीं पढ़े गए) (?:मैसेज|संदेश)", "आप", "आज कल/बीता_कल सोमवार मंगलवार बुधवार गुरुवार/बृहस्पतिवार शुक्रवार शनिवार रविवार"),
    "bn": (r"মেসেজ|বার্তা|খুঁজ|অনুসন্ধান|সার্চ", r"(?:টি )?(?:অপঠিত|না[ -]পড়া) (?:মেসেজ|বার্তা)", "আপনি/তুমি", "আজ গতকাল সোমবার মঙ্গলবার বুধবার বৃহস্পতিবার শুক্রবার শনিবার রবিবার"),
    "mr": (r"मेसेज|शोध", r"न वाचलेले (?:मेसेज|संदेश)", "तुम्ही", "आज काल सोमवार मंगळवार बुधवार गुरुवार शुक्रवार शनिवार रविवार"),
    "gu": (r"મેસેજ|સંદેશ|શોધ", r"(?:ન વાંચેલા|વાંચ્યા વગરના) (?:મેસેજ|સંદેશા?)", "તમે", "આજે ગઈકાલે સોમવાર મંગળવાર બુધવાર ગુરુવાર શુક્રવાર શનિવાર રવિવાર"),
    "pa": (r"ਮੈਸੇਜ|ਸੁਨੇਹ|ਖੋਜ", r"ਨਾ[ -]?ਪੜ੍ਹੇ (?:ਗਏ )?(?:ਮੈਸੇਜ|ਸੁਨੇਹੇ)", "ਤੁਸੀਂ", "ਅੱਜ ਕੱਲ੍ਹ/ਬੀਤਿਆ_ਕੱਲ੍ਹ ਸੋਮਵਾਰ ਮੰਗਲਵਾਰ ਬੁੱਧਵਾਰ ਵੀਰਵਾਰ ਸ਼ੁੱਕਰਵਾਰ ਸ਼ਨੀਵਾਰ/ਸ਼ਨਿੱਚਰਵਾਰ ਐਤਵਾਰ"),
    "ta": (r"மெசேஜ்|செய்தி|தேடு", r"படிக்காத (?:மெசேஜ்(?:கள்)?|செய்தி(?:கள்)?)", "நீங்கள்", "இன்று நேற்று திங்கள்/திங்கட்கிழமை செவ்வாய்/செவ்வாய்க்கிழமை புதன்/புதன்கிழமை வியாழன்/வியாழக்கிழமை "
           "வெள்ளி/வெள்ளிக்கிழமை சனி/சனிக்கிழமை ஞாயிறு/ஞாயிற்றுக்கிழமை"),
    "te": (r"మెసేజ్|సందేశ|వెతక", r"చదవని (?:మెసేజ్‌?(?:లు)?|సందేశాలు)", "మీరు", "ఈరోజు/ఈ_రోజు నిన్న సోమవారం మంగళవారం బుధవారం గురువారం శుక్రవారం శనివారం ఆదివారం"),
    "kn": (r"ಮೆಸೇಜ್|ಸಂದೇಶ|ಹುಡುಕ", r"ಓದದ(?:ಿರುವ)? (?:ಮೆಸೇಜ್‌?(?:ಗಳು)?|ಸಂದೇಶ(?:ಗಳು)?)", "ನೀವು", "ಇಂದು ನಿನ್ನೆ ಸೋಮವಾರ ಮಂಗಳವಾರ ಬುಧವಾರ ಗುರುವಾರ ಶುಕ್ರವಾರ ಶನಿವಾರ ಭಾನುವಾರ"),
    "ml": (r"മെസേജ്|സന്ദേശ|തിരയ", r"വായിക്കാത്ത (?:മെസേജ്|മെസേജുകൾ|സന്ദേശം|സന്ദേശങ്ങൾ)", "നിങ്ങൾ", "ഇന്ന് ഇന്നലെ തിങ്കളാഴ്ച ചൊവ്വാഴ്ച ബുധനാഴ്ച വ്യാഴാഴ്ച വെള്ളിയാഴ്ച ശനിയാഴ്ച ഞായറാഴ്ച"),
    "th": (r"ข้อความ|ค้นหา", r"ข้อความที่ยังไม่(?:ได้)?อ่าน", "คุณ", "วันนี้ เมื่อวาน/เมื่อวานนี้ วันจันทร์ วันอังคาร วันพุธ วันพฤหัสบดี วันศุกร์ วันเสาร์ วันอาทิตย์"),
    "ja": (r"メッセージ|検索|トーク", r"件の未読メッセージ", "あなた/自分", "今日 昨日 月曜日 火曜日 水曜日 木曜日 金曜日 土曜日 日曜日"),
    "zh": (r"消息|訊息|讯息|搜索|搜尋|聊天|对话|對話", r"(?:条|條|則|则) ?未[读讀](?:消息|訊息|讯息|信息)", "你/您", "今天 昨天 星期一/週一/周一 星期二/週二/周二 星期三/週三/周三 星期四/週四/周四 星期五/週五/周五 "
           "星期六/週六/周六 星期日/星期天/週日/周日"),
    "ko": (r"메시지|검색|채팅", r"개의 (?:읽지 않은|안 읽은) 메시지", "나/회원님", "오늘 어제 월요일 화요일 수요일 목요일 금요일 토요일 일요일"),
}
# Questi «Tu» sono anche nomi di persona («Ty», «Vi», «Sina»): in un gruppo valgono solo se WhatsApp e' in quella lingua.
_ANCHE_NOMI = {"ty", "vi", "ti", "te", "sen", "sina", "anda", "je", "u", "dig", "deg", "toi", "vos", "sie"}
_ORA_12 = r"(?:0?\d|1[0-2])[:.]\d{2}\s?(?:AM|PM|am|pm|[AaPp]\.\s?[Mm]\.|ص|م|π\.?μ\.?|μ\.?μ\.?|SA|CH)"
_ORA = re.compile(rf"(?:{_ORA_12}|(?:上午|下午|早上|凌晨|中午|晚上|清晨|오전|오후|午前|午後)\s?\d{{1,2}}[:.]\d{{2}}|\d{{1,2}}[:.]\d{{2}}(?:\sч\.|\sน\.)?|\d{{1,2}}\s?h\s?\d{{2}}|"
                  r"\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{1,2}([.-])\d{1,2}\1\d{2,4}\.?|\d{1,2}\.\s\d{1,2}\.\s(?:\d{4}|\d{2})\.?|\d{4}([./-])\d{1,2}\2\d{1,2}\.?|\d{4}\.\s\d{1,2}\.\s\d{1,2}\.)(?=\s|$)")
_FINESTRA = re.compile(r"[Ff]inestra «([^»]*)»")
_RIGA = re.compile(r"(?m)^[^\S\n]*(\d{1,6})\.\s+riga: ([^\n]*)$")
_VOCE = re.compile(r"(?m)^[^\S\n]*(\d{1,6})\.\s+voce di elenco: ([^\n]*)$")   # sul Mac le righe si chiamano cosi'
_CAMPO = re.compile(r"(?m)^[^\S\n]*(\d{1,6})\.\s+(?:campo|area) di testo: ([^\n]*)$")
# Quello che il PC scrive dopo il nome di un elemento: come sta, che cosa contiene, dov'e' il cursore.
_DEL_PC = re.compile(r" \[=| \(contiene «| \(si sceglie tra: | \[password\]| \[cursore qui\]| \((?:spento|aperto|attivo)(?:, (?:spento|aperto|attivo))*\)(?= [\[(]|$)")
_STATO_RIGA = re.compile(r"(?: \((scelta|spento)(?:, (?:scelta|spento))*\))?(?: \[cursore qui\])?$")
_NON_LETTI = re.compile(rf"(?i)^(?:(\d{{1,6}})\+?\s?(?:{'|'.join(x[1] for x in _LINGUE.values())})|(?:읽지 않은|안 읽은) 메시지 (\d{{1,6}})개)\s+")
# «gruppo» e' una parola di WhatsApp dopo i messaggi non letti, o se e' scritto piccolo: «Gruppo vacanze» e' il nome di una chat.
_GRUPPO = re.compile(rf"(?i)^(?:{parole_pc.WA_GRUPPO})\s+(?=\S)")
_DA_LEGGERE = re.compile(
    r"(?mi)^[^\S\n]*\d+\.\s+[\w ]+: ((?:da leggere|non lett[ei]|unread|no leíd[oa]s|sin leer|non lue?s|ungelesene?|não lid[ao]s|por ler|no llegits|necitite|ongelezen|olästa|ulæste|uleste|lukemattomat|lugemata|"
    r"nelasīt\w{1,3}|ne(?:per)?skaityt\w{1,3}|nieprzeczytane|nepřečtené|neprečítané|neprebran\w{1,3}|nepročitan\w{1,3}|непрочитан\w{1,4}|непрочетен\w{1,3}|μη αναγνωσμέν\w{1,2}|αδιάβαστ\w{1,2}|olvasatlan|"
    r"okunmamış(?:lar)?|belum dibaca|chưa đọc|hindi (?:pa )?nabasa|ha(?:ja|zija|uja)somwa|غير (?:ال)?مقروءة|خوانده ?نشده|(?:غیر|بغیر|نہ) پڑھے(?: ہوئے| گئے)?|(?:ש?לא|שטרם) נקראו|अपठित|(?:नहीं|न) पढ़े गए|অপঠিত|"
    r"न वाचलेले|ન વાંચેલા|ਨਾ ਪੜ੍ਹੇ(?: ਗਏ)?|படிக்காதவை|చదవనివి|ಓದದಿರುವುದು|വായിക്കാത്തവ|ยังไม่(?:ได้)?อ่าน|未読|未[读讀]|읽지 않음|안 읽음)(?: \(?(\d{1,6})\+?\)?)?)(?: \((?:attivo|scelta|aperta)\))?[^\S\n]*$")
# Le scritte che WhatsApp mette in fondo a una riga: «Chat fissata», «Muted chat», «Stummgeschalteter Chat». Cominciano con la maiuscola: «guarda la chat archiviata» e' un messaggio.
_CHAT_E = r"chat|discussion|conversation|conversa|conversación|conversație|xat|gesprek|czat|чат|obrolan|sohbet"
_COM_E = (r"fissata|silenziata|archiviata|pinned|muted|archived|fijad[oa]|silenciad[oa]|archivad[oa]|épinglée?|en sourdine|en mode silencieux|silencieuse|muette|archivée?|angeheftete?r?|angepinnte?r?|fixierte?r?|"
          r"stumm ?geschaltete?r?|stummer?|archivierte?r?|fixada|afixada|silenciada|arquivada|com notificações silenciadas|fixat|silenciat|arxivat|fixată|arhivată|vastgezette?|gedempte?|gearchiveerde?|przypięty|"
          r"wyciszony|zarchiwizowany|закреп\w{4,8}|архив\w{4,8}|без звука|disematkan|dibisukan|diarsipkan|sabitlenmiş|sessiz\w{0,3}(?: alınmış)?|arşivlenmiş")
_CODA = re.compile(rf"(?:\s+(?=[^\Wa-zà-ÿ\d_])(?i:(?:{_CHAT_E}) (?:{_COM_E})|(?:{_COM_E}) (?:{_CHAT_E})))+\s*$")
# L'aiuto per chi usa un lettore di schermo, che in certe versioni sta in fondo al nome della riga: «For more options, press left or right arrow key…».
_AIUTO = re.compile(r"\s(?:For more options|Per (?:più|altre) opzioni|Para (?:más|ver más) opciones|Pour plus d['’]options|Für weitere Optionen|Para (?:mais|ver mais) opções|Voor meer opties|Untuk opsi lainnya),\s.*$")
_CHI = re.compile(r"([^:]{1,40}?)(\s?):(?:\s+|(?=\S)|$)")
_CERCA = re.compile(rf"(?i){parole_pc.CERCA}")
_BOZZA = re.compile(r"(?i)^(?:bozza|draft|borrador|brouillon|entwurf|rascunho|esborrany|ciornă|concept|utkast|kladde|udkast|luonnos|mustand|szkic|wersja robocza|koncept|osnutek|skica|нацрт|чернова|черновик|чернетка|"
                    r"πρόχειρο|piszkozat|taslak|draf|bản nháp|مسودة|پیش‌?نویس|טיוטה|ड्राफ़्ट|ড্রাফ্ট|ฉบับร่าง|下書き|草稿|임시글)$")
# «sta scrivendo…»: l'ultimo messaggio in quel momento non si vede.
_STA_SCRIVENDO = re.compile(r"(?i)^(?:.{1,40}? )?(?:sta (?:scrivendo|registrando.{0,20})|(?:is )?(?:typing|recording.{0,20})|(?:está )?(?:escribiendo|grabando.{0,20})|(?:est )?en train d['’]écrire|écrit|"
                            r"enregistre.{0,20}|schreibt|tippt|nimmt .{1,20} auf|(?:está )?(?:digitando|gravando.{0,20}|a escrever|a gravar.{0,20})|typt|is aan het typen|skriver|kirjoittaa|pisze|píše|печатает|"
                            r"пише|друкує|πληκτρολογεί|yazıyor|mengetik|đang (?:nhập|soạn).{0,10}|يكتب.{0,8}|מקליד.{0,3}|टाइप कर .{1,10}|入力中|正在(?:输入|輸入)|입력 중)\s?(?:…|\.\.\.)$")
_VOCALE = re.compile(r"(?i)^(?:messaggio vocale|nota vocale|voice (?:message|note)|(?:mensaje|nota) de voz|message vocal|note vocale|sprachnachricht|mensagem de voz|(?:áudio|audio) de voz|missatge de veu|mesaj vocal|spraakbericht|"
                     r"röstmeddelande|talebesked|talemelding|ääniviesti|wiadomość głosowa|hlasová zpráva|hlasová správa|glasovn[ao] (?:poruka|sporočilo)|гласовна порука|гласово съобщение|голосовое сообщение|голосове повідомлення|"
                     r"φωνητικό μήνυμα|hangüzenet|sesli mesaj|pesan suara|mesej suara|tin nhắn thoại|رسالة صوتية|پیام صوتی|صوتی پیغام|הודעה קולית|वॉइस मैसेज|ข้อความเสียง|ボイスメッセージ|音声メッセージ|语音消息|語音訊息|음성 메시지)")
_MEDIA = {p: cosa for cosa, parole in {
    "una foto": "foto photo fotografie fotografía fotografia zdjęcie фото снимка слика φωτογραφία fénykép fotó fotoğraf valokuva gambar larawan picha صورة عکس تصویر תמונה फ़ोटो ছবি ફોટો फोटो รูปภาพ 写真 照片 图片 圖片 사진",
    "un video": "video vidéo vídeo videoclip wideo videó видео відео βίντεο فيديو ویدیو ویڈیو סרטון וידאו वीडियो ভিডিও वीडिओ વીડિયો วิดีโอ 動画 ビデオ 视频 視頻 影片 동영상",
    "uno sticker": "sticker autocollant figurinha autocolante pegatina adhesiu naklejka стикер стікер çıkartma stiker ملصق סטיקר מדבקה स्टिकर สติกเกอร์ スタンプ ステッカー 贴图 貼圖 스티커",
    "una GIF": "gif", "un documento": "documento document dokument dokumentum документ έγγραφο belge dokumen مستند سند מסמך दस्तावेज़ เอกสาร ドキュメント 文件 문서",
    "un contatto": "contatto contact contacto kontakt contato контакт επαφή kişi kontak", "una posizione": "posizione location ubicación localisation position standort localização ubicació locatie lokalizacja местоположение "
    "геопозиция місцезнаходження τοποθεσία konum lokasi الموقع מיקום स्थान 位置情報 位置 위치", "un audio": "audio áudio аудио аудіо ήχος صوت שמע ऑडियो 音声 音频 오디오"}.items() for p in parole.split()}
_TAGLI = (80, 200)  # quante lettere di una riga manda il PC (elementi._riga): se sono tutte, il messaggio e' tagliato


def pulito(testo) -> str:
    """Senza i segni che non si vedono: con l'arabo e l'ebraico WhatsApp li mette attorno ai nomi e alle ore."""
    t = str(testo or "")
    return t if t.isascii() else "".join(c for c in t if unicodedata.category(c) != "Cf")


def _parole_di(lingua: str) -> tuple[dict[str, int], frozenset[str]]:
    """I giorni di quella lingua (0 oggi, 1 ieri, 2 lunedì … 8 domenica) e come chiama chi la usa."""
    _spie, _non_letti, tu, giorni = _LINGUE[lingua]
    nomi = {pulito(modo).replace("_", " ").replace("’", "'"): i for i, g in enumerate(giorni.split()) for modo in g.split("/")}
    return nomi, frozenset(x.lower() for x in (tu.split("|") if "|" in tu else tu.split("/")))


_GIORNI = {k: _parole_di(k)[0] for k in _LINGUE}
_TU = {k: _parole_di(k)[1] for k in _LINGUE}
_SPIE = {k: re.compile(rf"(?i){x[0]}") for k, x in _LINGUE.items()}
_TU_DI_TUTTE = frozenset().union(*_TU.values()) - _ANCHE_NOMI


def giorno(parola, lingue=frozenset()) -> int | None:
    """«ieri», «Monday», «i går»: 0 oggi, 1 ieri, 2 lunedì … 8 domenica; None = non e' un giorno. «lingue» vuoto = in una qualunque."""
    p = " ".join(pulito(parola).replace("’", "'").lower().split())
    return next((_GIORNI[k][p] for k in (lingue or _GIORNI) if p in _GIORNI[k]), None)


def _quando(parole: list[str], i: int, lingue) -> int:
    """Quante parole, a partire da «i», dicono l'ora o il giorno di una chat: «21:40», «9:40 PM», «i går», «24. 12. 2026». 0 = nessuna."""
    m = _ORA.match(" ".join(parole[i:i + 4]))
    if m and not ("de" in lingue and re.search(r"(?i)[ap]m$", m.group())):   # «21:40 am Montag»: in tedesco «am» comincia il messaggio
        return m.group().count(" ") + 1
    if m:
        return 1
    return next((n for n in (1, 2) if i + n <= len(parole) and giorno(" ".join(parole[i:i + n]), lingue) is not None), 0)


def _di_chi(resto: str, lingue) -> tuple[str, str] | None:
    """«Tu :  tutto ok?», «You: ok», «Nico :  ciao»: (chi l'ha scritto, il messaggio), con "" se e' l'utente. None = la riga non lo dice. Un nome conta solo con lo spazio prima dei due
    punti, come lo scrive WhatsApp nei gruppi: «nota: compra il pane» e' un messaggio."""
    m = _CHI.match(resto)
    if not m:
        return None
    chi = m.group(1).strip()
    tuoi = frozenset().union(*(_TU[k] for k in lingue)) if lingue else _TU_DI_TUTTE
    if chi.lower() in tuoi:
        return "", resto[m.end():]
    return (chi, resto[m.end():]) if m.group(2) and re.match(r"\s", resto[m.end() - 1:]) else None


@dataclass
class Chat:
    nome: str
    ora: str
    testo: str
    mio: bool = False       # l'ultimo messaggio l'ha scritto l'utente
    autore: str = ""        # nei gruppi, chi l'ha scritto
    non_letti: int = 0
    gruppo: bool = False
    tagliata: bool = False
    bozza: bool = False     # l'utente ha cominciato a scrivere e non ha mandato: nella riga si vede quello, non l'ultimo messaggio
    scrive: bool = False    # «sta scrivendo…»: anche qui l'ultimo messaggio non si vede

    def cosa(self) -> str:
        """L'ultimo messaggio a parole: il testo tra virgolette, o che cos'e' se non e' testo."""
        primo = self.testo.split(" ", 1)[0].lower() if self.testo else ""
        if _VOCALE.match(self.testo) or re.fullmatch(r"0:\d\d", self.testo):   # del vocale nella riga c'e' solo quanto dura
            return "un messaggio vocale (non si legge: si puo' solo ascoltare)"
        if primo in _MEDIA and (len(self.testo.split()) == 1 or primo in ("foto", "video")):
            resto = self.testo.split(" ", 1)[1] if " " in self.testo else ""
            return _MEDIA[primo] + (f" con scritto «{resto}»" if resto else "")
        if re.fullmatch(r"[1-9]:\d\d", self.testo):
            return f"«{self.testo}» (un'ora scritta cosi', oppure un messaggio vocale che dura {self.testo})"
        if not self.testo:
            return "un messaggio senza testo leggibile"
        return f"«{self.testo}»" + (" (TAGLIATO: il testo intero si legge aprendo la chat e guardando lo schermo)"
                                    if self.tagliata else "")


@dataclass
class Vista:
    chat: list[Chat] = field(default_factory=list)
    aperta: str = ""
    da_leggere: int | None = None   # quante CHAT hanno messaggi non letti (il pulsante «Da leggere N»); None = non si vede
    filtro: str = "Da leggere"      # come si chiama quel pulsante, nella lingua di WhatsApp
    dedotta: bool = False           # «aperta» l'ha capita Jack dalle righe: la casella e' in una forma che non conosce
    casella: tuple[int, str] | None = None   # dove si scrive il messaggio: (numero, nome) nell'elenco

    def cerca(self, nome: str) -> Chat | None:
        n = _piano(nome)
        return next((c for c in self.chat if n and _piano(c.nome) == n), None)


_NOMI_COMUNI = {"messaggi", "messaggio", "chat", "stato", "gruppo", "chiamate", "canali", "community", "tutti", "messages", "message", "chats", "status", "group", "calls", "channels", "all", "mensajes",
                "mensaje", "estado", "grupo", "llamadas", "canales", "todos", "discussions", "statut", "groupe", "appels", "tous", "nachrichten", "nachricht", "gruppe", "anrufe", "alle", "mensagens", "mensagem",
                "conversas", "chamadas", "canais"}
# Parole che aprono il nome di una chat senza essere il nome di qualcuno: «Gli amici del mare», «Quelli del corso».
_NON_NOMI = _NOMI_COMUNI | set(
    "gli che chi non con per una uno del dei dal dai nel sul mio mia miei mie tuo tua noi voi lui lei loro della delle "
    "degli dello dalla dalle dagli alla alle agli allo nella sulla questo questa quello quella quelli quelle tutto tutta "
    "tutte solo the whatsapp ultimo ultimi ultima ultime nuovo nuova nuovi nuove oggi ieri domani scrivi leggi manda apri "
    "cosa cose come quando dove "
    # le stesse parole nelle altre lingue: «The boys», «Los primos», «Les copains», «Die Nachbarn»
    "and for from with who what when where how did does has have any new last latest today tomorrow yesterday my your our his her their them they she you read write send tell show open text wrote said says "
    "los las del una por para con sin que quien qué quién cuando cuándo donde dónde como cómo hoy ayer mañana mis tus sus nuestro nuestra último última últimos últimas nuevo nueva lee leer dime manda envía escribe "
    "les des une aux est sur dans avec pour qui que quoi quand où hier demain aujourd mon mes ton tes son ses nos vos dernier dernière derniers dernières nouveau nouvelle lis lire dis écris envoie "
    "der die das den dem ein eine einen für mit von wer was wann wie heute gestern morgen mein meine dein deine sein ihre unser letzte letzten neue neuen lies schreib sag hat haben ist "
    "uma dos das com sem quem quando onde hoje ontem amanhã meu minha seu sua nosso nossa último última novas novos lê diz".split())
_VUOLE_LEGGERE = re.compile(r"(?i)\blegg|\bscritt|\bscriv(?:e|ono)\b|\bdic(?:e|ono)\b|\bdett[oi]\b|\brispos|\bconversazion|"
                            r"\briassu|\briepilog|\bparla|\bnovit|\bultim[ie]\b|"
                            r"\bread\b|\bwr(?:ote|ites?|itten)\b|\bsa(?:id|ys?)\b|\brepl(?:y|ied|ies)\b|\banswer|\bconversation|\bsummar|\brecap|\blast\b|\blatest\b|\btext(?:ed|s)?\b|\btold\b|"
                            r"\ble(?:e|er|é)\b|\bescri(?:to|bi|be)|\bdi(?:ce|jo|cho)\b|\brespond|\bcontest|\bconversaci|\bresum|\bnovedad|\búltim|"
                            r"\bli(?:s|re|sez)\b|\bécri(?:t|s|re)\b|\bdi(?:t|re)\b|\brépon|\bdiscussion|\brésum|\bderni[eè]r|"
                            r"\bl(?:ies|esen)\b|\bgeschrieb|\bschreibt\b|\bgesagt\b|\bsagt\b|\bantwort|\bgeantwort|\bzusammenfass|\bfass\b|\bletzte|\bneues\b|"
                            r"\bl(?:ê|er|eia)\b|\bescrev|\bescrit|\bdi(?:z|sse)\b|\bconversa|\bnovidad")
# «Gli ultimi tre messaggi», «cosa si sono detti», «riassumi la chat»: l'ultimo messaggio da solo non basta.
_PIU_DI_UNO = re.compile(r"(?i)\bultim[ie]\b|\bmessaggi\b|\bconversazion|\briassu|\briepilog|\bparla(?:no|to|te|vano)\b|"
                         r"\b(?:ci siamo|si sono|si stanno)\b|\btutto (?:quello|quanto)\b|"
                         r"\bmessages\b|\btexts\b|\bconversation|\bsummar|\brecap|\btalk(?:ed|ing)\b|\beverything\b|\bmensajes\b|\búltimos\b|\bresum|\bhabla(?:ron|do|ndo)\b|\btodo lo que\b|"
                         r"\bderniers\b|\bdiscussion|\brésum|\bparl(?:é|ent)\b|\btout ce que\b|\bnachrichten\b|\bletzten\b|\bunterhaltung|\bgespräch|\bzusammenfass|\bfass\b|\bgeredet\b|\balles,? was\b|"
                         r"\bmensagens\b|\búltimas\b|\bconversa|\bfala(?:ram|ndo)\b|\btudo o que\b")
_CHIEDE_I_NON_LETTI = re.compile(r"(?i)\bnon (?:ancora )?(?:ho (?:ancora )?)?lett[oi]\b|\bda leggere\b|\bmessaggi nuovi\b|\bnuovi messaggi\b|"
                                r"\bunread\b|\bnew messages?\b|\bhaven['’]?t (?:\w+ )?read\b|\bno (?:\w+ )?le[ií]d|\bsin leer\b|\bmensajes? nuevos?\b|\bnuevos mensajes\b|\bnon lue?s?\b|\bnouveaux? messages?\b|"
                                r"\bpas (?:encore )?lue?s?\b|\bungelesen|\bneuen? nachricht(?:en)?\b|\bnicht gelesen|\bn[ãa]o lid|\bpor ler\b|\bmensage(?:m|ns) novas?\b|\bnovas? mensage(?:m|ns)\b")
_PARLA_DI_RISPOSTE = re.compile(r"(?i)\brispos|\brispond|\bdice\b|\bscritt|\bscrive\b|\badesso\b|\bora\b|\brepl(?:y|ied|ies)\b|\banswer|\bsa(?:id|ys?)\b|\bwr(?:ote|ites?|itten)\b|\bnow\b|\btext(?:ed)? (?:me|back)\b|"
                                r"\brespond|\brespuesta|\bcontest|\bescrit|\bescribi|\bdi(?:jo|cho)\b|\bahora\b|\brépon|\bécrit\b|\bdit\b|\bmaintenant\b|\bantwort|\bgeantwort|\bgeschrieb|\bschreibt\b|"
                                r"\bgesagt\b|\bsagt\b|\bjetzt\b|\brespost|\bescrev|\bdi(?:z|sse)\b|\bagora\b")


_ATTACCATE = re.compile(r"[\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af ]{2,}")


def _piano(t: str) -> str:
    """Le parole e basta, in minuscolo. Le vocali dell'hindi, del bengalese, del thailandese sono segni attaccati alla lettera: senza, «राम» e «रीम» diventerebbero la stessa persona."""
    t = str(t or "").lower()
    segno = lambda m: m.group() if unicodedata.category(m.group())[0] == "M" and not "\ufe00" <= m.group() <= "\ufe0f" else " "  # noqa: E731
    return " ".join(re.sub(r"[^\w\s]", " " if t.isascii() else segno, t if t.isascii() else unicodedata.normalize("NFC", t)).split())


def spezza(riga: str, lingue=frozenset(), nomi=()) -> tuple | None:
    """La riga di una chat: (messaggi non letti, «gruppo», nome, ora, ultimo messaggio); None se non e' una chat. «lingue»: quelle in cui e' scritto WhatsApp, se si sa. «nomi»: chat di cui si
    conosce il nome: «Calcetto giovedì 21:10 ci siete?» e' la chat «Calcetto giovedì», se si chiama cosi'."""
    testo = " ".join(pulito(riga).split())
    m = _NON_LETTI.match(testo)
    n, resto = (m.group(1) or m.group(2), testo[m.end():]) if m else (None, testo)
    g = _GRUPPO.match(resto)
    marca = g.group().strip() if g else ""
    if marca and not (marca[0].islower() or n and (marca == "Gruppe" or not marca[0].isupper())):
        marca = ""
    parole = resto[g.end():].split() if marca else resto.split()
    k = 0
    for tutte, nome in ((x, " ".join(pulito(y).lower().split())) for x in (parole, resto.split()) for y in nomi):   # il nome si sa gia': dopo deve venire l'ora
        q = len(nome.split())
        if q and " ".join(tutte[:q]).lower() == nome and _quando(tutte, q, lingue):
            k, parole = q, tutte
            break
    k = k or next((i for i in range(1, len(parole)) if _quando(parole, i, lingue)), 0)
    if not k:
        return None
    q = _quando(parole, k, lingue)
    nome, ora, dopo = parole[:k], parole[k:k + q], parole[k + q:]
    # «Calcetto giovedì 21:10 Luca : ci siete?»: il giorno e' nel nome del gruppo, l'ora vera e' quella dopo. Se la lingua non si sa, anche «Black Friday 21:10 ci siete?».
    if dopo and (q := _quando(dopo, 0, lingue)) and (_di_chi(" ".join(dopo[q:]), lingue) is not None or not lingue and len(dopo) > q and giorno(" ".join(ora), frozenset({"it"})) is None
                                                      and giorno(" ".join(ora)) is not None):
        nome, ora, dopo = nome + ora, dopo[:q], dopo[q:]
    return n, (marca or None), " ".join(nome), " ".join(ora), " ".join(dopo) or None


def righe(testo) -> list[tuple[int, str, bool]]:
    """Le righe dell'elenco del PC: (numero, nome come sta nell'elenco, se e' quella scelta). Sul Mac si chiamano «voce di elenco»."""
    testo, trovate = str(testo or ""), []
    for numero, riga in _RIGA.findall(testo) or _VOCE.findall(testo):
        stato = _STATO_RIGA.search(riga)
        trovate.append((int(numero), riga[:stato.start()], stato.group(1) == "scelta"))
    return trovate


def campi(testo) -> list[tuple[int, str]]:
    """I campi dove si scrive, com'e' il loro nome nell'elenco del PC: (numero, nome)."""
    return [(int(n), _DEL_PC.split(nome, maxsplit=1)[0].strip()) for n, nome in _CAMPO.findall(str(testo or ""))]


def senza_non_letti(riga) -> str:
    """La riga di una chat senza «3 messaggi non letti» e «gruppo» davanti."""
    testo = " ".join(pulito(riga).split())
    m = _NON_LETTI.match(testo)
    resto = testo[m.end():] if m else testo
    g = _GRUPPO.match(resto)
    return resto[g.end():] if g and g.group()[0].islower() else resto


def scritto_da_me(testo) -> str | None:
    """«Tu: ciao», «You: hello»: quello che ha scritto l'utente; None = non e' suo."""
    chi = _di_chi(" ".join(pulito(testo).split()), frozenset())
    return chi[1] if chi and not chi[0] else None


def ricerca(testo) -> tuple[int, str] | None:
    """La casella dove si cerca una chat: (numero, nome)."""
    return next((c for c in campi(testo) if parole_pc.cerca_una_chat(pulito(c[1]))), None)


def casella(testo) -> tuple[int, str] | None:
    """La casella dove si scrive il messaggio, nella chat aperta: (numero, nome)."""
    return next((c for c in campi(testo) if parole_pc.a_chi_scrive(pulito(c[1])) is not None), None)


def lingue(testo) -> frozenset[str]:
    """In che lingua e' WhatsApp, da come si chiamano le sue caselle («Search or start a new chat»). Possono essere due, se le parole sono le stesse; vuoto = non si capisce."""
    nomi = [pulito(nome) for _n, nome in campi(testo)[:12]]
    nomi = [n for n in nomi if parole_pc.cerca_una_chat(n) or parole_pc.a_chi_scrive(n) is not None] or nomi   # la barra degli indirizzi parla la lingua del browser
    quante = {k: sum(bool(spia.search(n)) for n in nomi) for k, spia in _SPIE.items()}
    return frozenset(k for k, n in quante.items() if n and n == max(quante.values()))


def _nome_nella_casella(nome: str, chat: list[Chat]) -> str:
    """In una forma che non si conosce («Írj üzenetet Anna részére») la casella dice comunque un nome: quello di una chat dell'elenco. Il piu' lungo: «Anna Rossi», non «Anna»."""
    n, trovati = _piano(nome), []
    for c in chat:
        k = _piano(c.nome)
        i = n.find(k) if len(k) > 1 else -1
        lettera = lambda x: x.isdigit() or x.lower() != x.upper()   # in giapponese il nome sta attaccato al resto: li' non c'e' un confine da guardare
        if i >= 0 and not (i and lettera(n[i - 1])) and not (i + len(k) < len(n) and lettera(n[i + len(k)])):
            trovati.append(c.nome)
    return max(trovati, key=len, default="")


def vista(testo) -> Vista | None:
    """WhatsApp com'e' nell'elenco arrivato dal PC; None se la finestra davanti non e' WhatsApp o non mostra le chat."""
    testo = str(testo or "")
    f = _FINESTRA.search(testo)
    if not f or "whatsapp" not in f.group(1).lower():
        return None
    v, che = Vista(), lingue(testo)
    v.casella = casella(testo)
    aperte = parole_pc.a_chi_scrive(pulito(v.casella[1])) if v.casella else ()
    letto = _DA_LEGGERE.search(pulito(testo))
    if letto:
        v.filtro, v.da_leggere = " ".join(letto.group(1).split()), int(letto.group(2) or 0)
    scelte = []
    for _numero, grezza, scelta in righe(testo):
        pezzi = spezza(grezza, che, aperte)
        if not pezzi:
            continue
        n, gruppo, nome, ora, resto = pezzi
        intero = f" {resto or ''}"
        resto = _CODA.sub("", _AIUTO.sub("", intero)).strip()
        c = Chat(nome=nome, ora=ora, testo=resto, non_letti=int(n or 0), gruppo=bool(gruppo),
                 tagliata=len(grezza) in _TAGLI and resto == intero.strip())
        if (chi := _di_chi(resto, che)) is not None:
            if not chi[0]:
                c.mio, c.testo = True, chi[1]
            elif _BOZZA.match(chi[0]):
                c.bozza, c.testo = True, chi[1]
            elif "fr" not in che or re.search(rf"{re.escape(chi[0].split()[-1])}\s?:(?:\xa0|\s\s)", pulito(grezza)):   # in francese lo spazio prima dei due punti lo mettono tutti: «Rappel : demain à 9h»
                c.autore, c.testo, c.gruppo = chi[0], chi[1], True
        c.scrive = not c.mio and not c.bozza and bool(_STA_SCRIVENDO.match(c.testo))
        if not v.cerca(c.nome):  # la stessa chat puo' comparire piu' volte (la riga intera, di nuovo, solo nome e ora)
            v.chat.append(c)
        if scelta:
            scelte.append(c.nome)
    # «gruppo Calcetto»: e' il nome di una chat dell'elenco? Se no la parola piccola e' di WhatsApp («il gruppo Calcetto»), quella grande e' del nome («Gruppo vacanze»).
    v.aperta = next((n for n in aperte if v.cerca(n)), "") or (aperte[-1 if aperte[0][:1].islower() else 0] if aperte else "")
    if not v.aperta and not v.casella:
        for numero, nome in campi(testo):
            if parole_pc.MESSAGGIO.search(nome) and not _CERCA.search(nome) and (dedotta := _nome_nella_casella(nome, v.chat)):   # «Cerca nei messaggi di Anna» non e' dove si scrive
                v.aperta, v.dedotta, v.casella = dedotta, True, (numero, nome)
                break
    if not v.aperta and len(scelte) == 1:
        v.aperta, v.dedotta = scelte[0], True
    return v if v.chat or v.aperta else None


def ultimo_messaggio(c: Chat, si_sa_se_letto: bool = False, risposta: bool = True, chiede_letti: bool = False) -> str:
    if c.bozza:
        return (f"in «{c.nome}» c'e' una BOZZA che l'utente non ha mandato: «{c.testo}». L'ultimo messaggio qui non si vede: per saperlo apri la chat")
    if c.scrive:
        return f"in «{c.nome}» stanno scrivendo proprio adesso, e l'ultimo messaggio qui non si vede: rileggi fra qualche secondo"
    if c.mio:
        return (f"in «{c.nome}» l'ultimo messaggio l'ha scritto l'utente ({c.ora}): {c.cosa()}. Fino a questo momento "
                "nessuna risposta dopo")
    chi = c.autore or c.nome
    gia = " [gia' letto: qui nessun messaggio non letto]" if chiede_letti else " [gia' letto]"
    letto = f" [NON ancora letto: {c.non_letti}]" if c.non_letti else gia if si_sa_se_letto else ""
    return (f"in «{c.nome}» l'ultimo messaggio l'ha scritto {chi} ({c.ora}): {c.cosa()}{letto}"
            + (". Se l'utente gli aveva scritto prima di quell'ora, questa E' la risposta" if risposta and not c.gruppo else ""))


def _solo_l_ultimo(c: Chat, richiesta: str, aperta: bool) -> str:
    """Nell'elenco c'e' solo l'ultimo messaggio di ogni chat. Quando puo' servire altro Jack deve sapere dove guardare: a
    «cosa ha scritto Nico nel gruppo?» vedeva solo quello di Marco, e di tre messaggi non letti ne riferiva uno."""
    if vecchi := _piu_vecchi(c, richiesta):
        return (f" (l'utente chiede messaggi piu' vecchi, che qui non si vedono: {'' if aperta else 'apri la chat cliccando la sua riga, e poi '}pc_leggi_schermo con indietro = «{vecchi}» "
                "li legge tutti in una volta)")
    if not _VUOLE_LEGGERE.search(richiesta) or not (c.gruppo or c.non_letti > 1 or _PIU_DI_UNO.search(richiesta)):
        return ""
    return (f" (qui si vede solo l'ultimo: se all'utente servono quelli prima{', anche di altre persone,' if c.gruppo else ''} "
            f"{'' if aperta else 'apri la chat e '}guarda lo schermo con pc_guarda_schermo, o leggine di piu' con pc_leggi_schermo e indietro = «{c.non_letti if c.non_letti > 1 else 30}»)")


def _piu_vecchi(c: Chat, richiesta: str) -> str:
    """«Cosa mi ha scritto Marta la settimana scorsa?»: fin dove deve andare indietro Jack in quella chat. "" se l'ultimo messaggio basta."""
    from . import chat_indietro
    return chat_indietro.da_chiedere(richiesta, c.nome) if _VUOLE_LEGGERE.search(richiesta) or chat_indietro.CERCA_QUANDO.search(richiesta) else ""


def _non_letti(v: Vista) -> str:
    con = [c for c in v.chat if c.non_letti]
    elenco = ", ".join(f"{c.nome} {c.non_letti}" + (" (gruppo)" if c.gruppo else "") for c in con)
    somma = sum(c.non_letti for c in con)
    if v.da_leggere is None:
        return f"messaggi non letti nelle chat che si vedono qui: {elenco}" if con else ""
    if not v.da_leggere and not con:
        return "nessuna chat ha messaggi non letti"
    if len(con) >= v.da_leggere:
        return (f"messaggi non letti: {elenco}. In tutto {somma} in {len(con)} chat; tutte le altre chat sono gia' lette, "
                "anche se l'ultimo messaggio non e' dell'utente")
    qui = f"qui se ne vede solo {len(con)} ({elenco})" if con else "qui non se ne vede nessuna"
    return (f"«{v.filtro}» conta le CHAT con messaggi non letti, non i messaggi, e {qui}: il resto e' piu' in "
            f"basso. Per sapere quali sono e quanti messaggi hanno clicca «{v.filtro}». Le righe senza "
            "scritto davanti quanti messaggi non letti hanno sono gia' lette")


def nominate(v: Vista, richiesta) -> list[Chat]:
    """Le chat dell'elenco che l'utente nomina nella richiesta."""
    richiesta = richiesta if isinstance(richiesta, str) else ""
    r = f" {_piano(richiesta)} "
    # Una chat che si chiama come una parola di tutti i giorni («Messaggi», «Stato») conta solo se scritta uguale.
    # In cinese, giapponese, coreano e thailandese le parole non si staccano: il nome puo' stare attaccato al resto.
    return [c for c in v.chat if (len(_piano(c.nome)) >= 3 and f" {_piano(c.nome)} " in r or _ATTACCATE.fullmatch(_piano(c.nome)) and _piano(c.nome) in r)
            and (_piano(c.nome) not in _NOMI_COMUNI or re.search(rf"\b{re.escape(c.nome)}\b", richiesta))]


def quasi_nominate(v: Vista, richiesta) -> dict[str, list[Chat]]:
    """«Cosa mi ha scritto Marco?», e in rubrica e' «Marco Rossi»: il nome detto dall'utente -> le chat che cominciano
    cosi'. Non e' detto che sia la persona giusta («Mamma di Giulia» non e' Mamma): chi lo usa deve dirlo."""
    r = f" {_piano(richiesta if isinstance(richiesta, str) else '')} "
    giuste, quasi = nominate(v, richiesta), {}
    for c in v.chat:
        p = _piano(c.nome).split()
        if (len(p) > 1 and len(p[0]) >= 3 and p[0] not in _NON_NOMI and f" {p[0]} " in r and c not in giuste
                and not any(_piano(g.nome).split()[0] == p[0] for g in giuste)):
            quasi.setdefault(p[0].capitalize(), []).append(c)
    return quasi


def nota(testo, richiesta="") -> str:
    """Da aggiungere in fondo all'elenco del PC: cosa c'e' adesso su WhatsApp. "" se non c'e' niente da dire."""
    v = vista(testo)
    if not v:
        return ""
    righe = []
    aperta = v.cerca(v.aperta)
    richiesta = richiesta if isinstance(richiesta, str) else ""
    risposte, chiede_letti = bool(_PARLA_DI_RISPOSTE.search(richiesta)), bool(_CHIEDE_I_NON_LETTI.search(richiesta))

    def riga(c: Chat, sicura: bool = True) -> str:
        return (ultimo_messaggio(c, v.da_leggere is not None, sicura and (risposte or c is aperta) and not _piu_vecchi(c, richiesta), chiede_letti)
                + _solo_l_ultimo(c, richiesta, c is aperta))

    for c in ([aperta] if aperta else []) + [c for c in nominate(v, richiesta) if c is not aperta][:4]:
        righe.append(riga(c))
    for detto, chat in quasi_nominate(v, richiesta).items():
        chat = [c for c in chat if c is not aperta][:3]
        if chat:
            righe.append(f"qui nessuna chat si chiama solo «{detto}»; comincia cosi': " + "; ".join(riga(c, False) for c in chat)
                         + ". Se non sei sicuro che sia la persona giusta cerca il nome, e all'utente di' il nome intero")
    if v.aperta and not aperta:
        righe.append(f"la chat aperta e' «{v.aperta}», ma la sua riga (con l'ultimo messaggio) non e' in questo elenco: "
                     "cercala con pc_elementi o scorri")
    letti = _non_letti(v)
    if letti:
        righe.append(letti)
    if not righe:
        return ""
    return ("\n\nADESSO SU WHATSAPP (letto in questo istante: vale piu' di quello che avevi visto o detto prima):\n- "
            + ".\n- ".join(righe) + ".")


# «Scrivi a Mamma e dimmi cosa risponde», «manda ciao a Luca e aspetta la risposta».
_VUOLE_LA_RISPOSTA = re.compile(
    r"(?i)\b(?:dimmi|fammi sapere|leggimi|riferiscimi|riportami|scrivimi|mi dici|voglio sapere|aspetta|attendi)\b"
    r"[^.!?\n]{0,60}\b(?:rispond\w*|rispost\w*|dice|scrive)\b|"
    r"\b(?:tell me|let me know|read me|wait for|wait until)\b[^.!?\n]{0,60}\b(?:repl(?:y|ies|ied)|answers?|says?|writes?|response)\b|"
    r"\b(?:dime|avísame|léeme|espera)\b[^.!?\n]{0,60}\b(?:respond\w*|respuesta|contest\w*|dice|diga|escrib\w*)\b|"
    r"\b(?:dis[- ]moi|préviens[- ]moi|lis[- ]moi|attends)\b[^.!?\n]{0,60}\b(?:répon\w*|dit|écrit)\b|"
    r"\b(?:sag mir|lies mir|gib mir bescheid|warte)\b[^.!?\n]{0,60}\b(?:antwort\w*|sagt|schreibt)\b|"
    r"\b(?:me (?:diz|diga|avisa|avise)|diz[- ]me|avisa[- ]me|lê[- ]me|espera|espere)\b[^.!?\n]{0,60}\b(?:respo\w*|diz|disser|escrev\w*)\b")


def vuole_la_risposta(richiesta) -> bool:
    return isinstance(richiesta, str) and bool(_VUOLE_LA_RISPOSTA.search(richiesta))
