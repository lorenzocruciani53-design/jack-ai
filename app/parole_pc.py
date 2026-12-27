"""Le parole dei pulsanti, nelle lingue in cui parla Jack (23/12/2026).

Un PC tedesco ha «Kaufen», «Senden» e «Nicht speichern». Prima Jack li riconosceva solo in italiano e in inglese: adesso le stesse regole
(non paga mai, prima di mandare qualcosa chiede, chiude senza salvare solo se glielo dicono) valgono su un PC in qualunque lingua.

Qui ci sono solo parole, una riga per lingua. Contano all'inizio del pulsante: «Paga ora» si', «Metodo di pagamento» no. Le parole che in un'altra
lingua vogliono dire tutt'altro («Posta», «Poster», «Zahlen») restano fuori. Il file serve al server e al PC: niente altro da importare.
"""
from __future__ import annotations

import re
import unicodedata

_FINE = r"(?!\w)"      # finisce la parola (con le scritture indiane «\\b» non funziona)
_E_BASTA = r"\W*(?:[(（][&_]?\w[)）]\W*)?$"     # e dopo non c'e' piu' niente, tranne la lettera della tastiera: «保存しない(D)», «发送(S)»

# ------------------------------------------------------------------ pagare, comprare, ordinare

_PAGA = (
    # inglese
    r"purchase(?: now)?\W*$|place (?:your |my |the |an )?order|order now|submit (?:your |my |the )?order|"
    r"(?:complete|confirm) (?:your |my |the )?(?:order|purchase|payment)|(?:book|confirm|review|agree|subscribe) (?:and|&) pay",
    # tedesco
    r"(?:jetzt |sofort )?(?:kaufen|bezahlen|bestellen)|jetzt zahlen|(?:zahlungs|kosten)pflichtig (?:bestellen|buchen|kaufen)|"
    r"kauf (?:abschlie(?:ß|ss)en|bestätigen)|bestellung (?:abschicken|absenden|aufgeben|abschlie(?:ß|ss)en|bestätigen)|buchen und bezahlen",
    # francese
    r"payer|acheter|commander(?: maintenant)?\W*$|(?:passer|confirmer|valider|finaliser|régler) (?:la |ma |l['’]|mon |votre |le )?(?:commande|achat|paiement)|"
    r"(?:réserver|confirmer) et payer",
    # spagnolo, catalano
    r"pagar|comprar|pedir ahora|(?:realizar|hacer|finalizar|confirmar|completar|tramitar) (?:el |la |mi |tu |su )?(?:pedido|compra|pago)|(?:reservar|confirmar) y pagar|"
    r"(?:fer|finalitzar?|confirmar?) (?:la |el )?(?:comanda|compra|pagament)",
    # portoghese
    r"encomendar|pedir agora|(?:fazer|finalizar|confirmar|concluir|fechar) (?:o |a |meu |minha |seu |sua )?(?:pedido|compra|pagamento|encomenda)|(?:reservar|confirmar) e pagar",
    # rumeno
    r"pl[aă]te[sșş]te|cump[aă]r[aă]|comandă(?: acum)?|comanda acum|(?:trimite|finalizeaz[aă]|plaseaz[aă]|confirm[aă]) comanda",
    # olandese
    r"(?:nu )?(?:betalen|kopen|bestellen|afrekenen)|(?:betaal|koop|bestel)(?: nu)?|bestelling (?:plaatsen|bevestigen|afronden)|reserveren en betalen",
    # svedese, danese, norvegese
    r"(?:betala|köp|beställ)(?: nu)?|(?:slutför|bekräfta) (?:köp|köpet|beställning|beställningen|order|ordern|betalning|betalningen)|lägg (?:order|beställning)",
    r"(?:betal|køb|bestil)(?: nu)?|(?:gennemfør|bekræft) (?:køb|købet|ordre|ordren|bestilling|bestillingen|betaling|betalingen)|(?:afgiv|læg) (?:ordre|bestilling)",
    r"(?:kjøp|bestill)(?: nå)?|betal nå|(?:fullfør|bekreft) (?:kjøp|kjøpet|ordre|ordren|bestilling|bestillingen|betaling|betalingen)|legg inn (?:ordre|bestilling)",
    # finlandese, estone, lettone, lituano
    r"maksa|osta|tilaa (?:nyt|ja maksa)|(?:vahvista|viimeistele|lähetä) (?:tilaus|osto|maksu)",
    r"telli(?: kohe)?|(?:kinnita|esita|vormista) tellimus",
    r"(?:ap)?maks[āa]t|(?:no)?pirkt|pas[ūu]t[īi]t|(?:apstiprin[āa]t|veikt) (?:pas[ūu]t[īi]jumu|pirkumu|maks[āa]jumu)",
    r"(?:ap)?mok[ėe]ti|pirkti|u[žz]sakyti|(?:patvirtinti|pateikti) (?:u[žz]sakym[ąa]|pirkim[ąa]|mok[ėe]jim[ąa])",
    # polacco, ceco, slovacco
    r"zap[łl]a[ćc]|op[łl]a[ćc]|kup(?: teraz| bilet)?|kupuj[ęe]|zamawiam|zam[óo]w(?: teraz)?|z[łl][óo][żz] zam[óo]wienie|potwierd[źz] (?:zam[óo]wienie|zakup|p[łl]atno[śs][ćc])",
    r"zaplati[tť]|koupit|k[úu]pi[ťt]|objedna[tť]|(?:dokon[čc]i[tť]|odeslat|odosla[ťt]|potvrdi[tť]) (?:objedn[áa]vku|n[áa]kup|platbu)",
    # sloveno, croato, serbo, bosniaco
    r"pla[čc]aj|naro[čc]i|(?:oddaj|potrdi|zaklju[čc]i) (?:naro[čc]ilo|nakup|pla[čc]ilo)|plati(?:te)?|kupi(?:te)?|naru[čc]i(?:te)?|"
    r"(?:potvrdi|zavr[šs]i|dovr[šs]i) (?:narud[žz]bu|porud[žz]binu|kupnju|kupovinu|pla[ćc]anje)|плати(?:те)?|купи(?:те)?|наручи(?:те)?|потврди (?:поруџбину|куповину|плаћање)",
    # bulgaro, russo, ucraino
    r"купете|поръчай(?:те)?|(?:потвърди|завърши|изпрати) (?:поръчката|покупката|плащането)",
    r"оплатить|заплатить|купить|заказать|(?:оформить|подтвердить|сделать|разместить) (?:заказ|покупку|оплату|плат[её]ж)",
    r"оплатити|сплатити|заплатити|купити|придбати|замовити|(?:оформити|підтвердити|зробити) (?:замовлення|покупку|оплату|платіж)",
    # greco, ungherese, turco
    r"πληρώστε|πλήρωσε|πληρωμή τώρα|αγορά(?: τώρα)?|αγοράστε|αγόρασε|παραγγείλτε|(?:ολοκλήρωση|επιβεβαίωση|υποβολή) (?:της )?(?:παραγγελίας|αγοράς|πληρωμής)",
    r"fizet[ée]s|fizetek|megveszem|(?:meg)?v[áa]s[áa]rl[áa]s|v[áa]s[áa]rolok|megrendelem|megrendel[ée]s|rendel[ée]s (?:lead[áa]sa|elk[üu]ld[ée]se|v[ée]gleges[íi]t[ée]se)",
    r"(?:şimdi |hemen )?(?:öde|satın al)|hemen al|ödeme yap|ödemeyi (?:tamamla|onayla)|sipariş ver|siparişi (?:tamamla|onayla|ver)",
    # indonesiano, malese, filippino, vietnamita, swahili
    r"bayar|beli(?: sekarang)?|pesan sekarang|buat pesanan|tempah sekarang|(?:konfirmasi|selesaikan|sahkan) (?:pesanan|pembelian|pembayaran)",
    r"magbayad|bayaran|bumili|bilhin|mag-?order|umorder|thanh toán|trả tiền|mua(?: ngay)?|đặt (?:hàng|mua)|xác nhận (?:đơn hàng|thanh toán)|lipa|nunua|agiza sasa|thibitisha (?:agizo|malipo)",
    # arabo, persiano, urdu, ebraico
    r"ادفع|الدفع|دفع|اشتر[يِ]?|شراء|اطلب الآن|(?:تأكيد|إتمام) (?:الطلب|الشراء|الدفع)|پرداخت|خرید|ثبت سفارش|(?:تأیید|تایید) (?:سفارش|خرید|پرداخت)|"
    r"ادائیگی کریں|(?:ابھی )?خریدیں|آرڈر (?:کریں|دیں)",
    r"שלם|שלמו|שלמי|לתשלום|קנה|קנו|קני|לרכישה|רכוש|רכשו|הזמ(?:ן|נה|ינו) עכשיו|(?:בצע|אישור|אשר|השלם|סיום) (?:הזמנה|רכישה|תשלום)",
    # lingue dell'India
    r"भुगतान करें|(?:अभी )?ख़?रीदें|ऑर्डर (?:करें|दें)|पैसे द्या|पेमेंट करा|(?:आता )?खरेदी करा|ऑर्डर करा|পেমেন্ট করুন|পরিশোধ করুন|(?:এখনই )?কিনুন|অর্ডার করুন|"
    r"ચુકવણી કરો|ચૂકવો|(?:હમણાં )?ખરીદો|ઓર્ડર કરો|ਭੁਗਤਾਨ ਕਰੋ|(?:ਹੁਣੇ )?ਖਰੀਦੋ|ਆਰਡਰ ਕਰੋ|பணம் செலுத்து(?:ங்கள்|க)?|(?:இப்போதே |இப்போது )?வாங்கு(?:ங்கள்|க)?|ஆர்டர் செய்(?:யவும்|க)?|"
    r"చెల్లించండి|చెల్లించు|(?:ఇప్పుడే )?కొనండి|కొనుగోలు చేయండి|ఆర్డర్ చేయండి|ಪಾವತಿಸಿ|(?:ಈಗ |ಈಗಲೇ )?ಖರೀದಿಸಿ|ಆರ್ಡರ್ ಮಾಡಿ|പണമടയ്ക്കുക|(?:ഇപ്പോൾ )?വാങ്ങുക|ഓർഡർ ചെയ്യുക",
)
# Dove le parole non si staccano (thailandese, giapponese, cinese, coreano) il pulsante e' tutto li': «支付» si', «支付方式» (il modo di pagare) no.
_PAGA_ATTACCATE = (
    r"(?:ชำระเงิน|จ่ายเงิน|ซื้อ|สั่งซื้อ|ยืนยันการ(?:ชำระเงิน|สั่งซื้อ))(?:เลย|ทันที|สินค้า|ตอนนี้)?|"
    r"(?:今すぐ|確認して|予約して)?(?:お?支払う|お?支払い|購入|買う|注文|決済)(?:する|を(?:確定|完了)(?:する)?|手続きへ)?|"
    r"(?:立即|马上|馬上|现在|現在|去|确认|確認|确认并|確認並)?(?:支付|付款|付费|付費|购买|購買|订购|訂購|下单|下單|结账|結帳|結賬|买单|買單)|(?:提交|确认|確認|送出)(?:订单|訂單)|"
    r"(?:바로 ?|지금 ?)?(?:결제|구매|구입|주문)(?:하기|하세요| 완료)?")

# ------------------------------------------------------------------ mandare, pubblicare

_MANDA = (
    r"senden|absenden|abschicken|(?:ver)?schicken|veröffentlichen|envoyer|publier|enviar|publicar|mandar|envia|publica|trimite(?:[țţt]i)?|public[ăa]|posteaz[ăa]",
    r"verzenden|versturen|verstuur|plaatsen|publiceren|skicka|publicera|udgiv|send ut|publiser|publisér|lähetä|julkaise|saada|avalda|(?:no)?s[ūu]t[īi]t|public[ēe]t|(?:i[šs])?si[ųu]sti|(?:pa)?skelbti",
    r"wy[śs]lij|opublikuj|publikuj|odeslat|poslat|odosla[ťt]|posla[ťt]|zve[řr]ej[ňn]i[tť]|publikova[tť]|po[šs]lji|po[šs]alji(?:te)?|objavi(?:te)?|пошаљи|објави",
    r"изпрати|публикувай|отправить|послать|опубликовать|надіслати|відправити|опублікувати|αποστολή|στείλε|στείλτε|δημοσίευση|(?:el)?k[üu]ld[ée]s|elk[üu]ld|k[öo]zz[ée]t[ée]tel",
    r"gönder|yayınla|kirim(?:kan)?|hantar|terbitkan|siarkan|ipadala|magpadala|i-post|gửi|tuma|chapisha|إرسال|أرسل|ارسل|ارسال|نشر|انشر|بفرست|انتشار|بھیجیں|شائع کریں|שלח|שלחו|שלחי|שליחה|פרסם|פרסמו|פרסום",
    r"भेजें|पोस्ट करें|प्रकाशित करें|पाठवा|प्रकाशित करा|পাঠান|পোস্ট করুন|મોકલો|પોસ્ટ કરો|ਭੇਜੋ|ਪੋਸਟ ਕਰੋ|அனுப்பு(?:க|ங்கள்)?|இடுகையிடு|పంపు|పంపండి|పోస్ట్ చేయండి|ಕಳುಹಿಸಿ|ಪೋಸ್ಟ್ ಮಾಡಿ|അയയ്ക്കുക|അയക്കുക|പോസ്റ്റ് ചെയ്യുക",
)
_MANDA_ATTACCATE = (r"đăng(?: bài| tin)?|ส่ง(?:ข้อความ|อีเมล|เลย)?|โพสต์|เผยแพร่|(?:今すぐ)?(?:送信|投稿|公開|ポスト)(?:する)?|(?:立即|确认|確認)?(?:发送|發送|传送|傳送|送出|发布|發布|發佈|发表|發表)|"
                    r"보내기|전송(?:하기)?|게시(?:하기)?|올리기")

# Nel menu del tasto destro (e in quelli in alto): incolla gli appunti, che in un terminale partono come un comando.
INCOLLA = re.compile(r"(?i)^\W*(?:incolla|paste|einfügen|coller|pegar|colar|enganxa|lipe[șş]te|lipire|inserare|plakken|klistra in|sæt ind|indsæt|lim inn|liitä|kleebi|ielīmēt|įklijuoti|įdėti|wklej|vloži[tť]|"
                     r"prilepi|zalijepi|umetni|nalepi|налепи|постав|вставить|вставити|επικόλληση|beilleszt|yapıştır|tempel|tampal|i-paste|idikit|dán|bandika|لصق|چسباندن|جای.?گذاری|چسپاں|پیسٹ|הדבק|"
                     r"चिपका|पेस्ट|चिकटवा|পেস্ট|আটকান|પેસ્ટ|ਪੇਸਟ|ஒட்டு|అతికించు|ಅಂಟಿಸಿ|ഒട്ടിക്കുക|วาง|貼り付け|ペースト|粘贴|貼上|붙여넣기)")
# «Apri», «Esegui come amministratore», «Installa»: fanno partire il file su cui si e' aperto il menu. Contano solo su un programma: qui meglio una di troppo.
AVVIA = re.compile(r"(?i)^\W*(?:apri|open|esegui|run|avvia|launch|start|installa|install|öffnen|ausführen|als administrator|installieren|starten|ouvrir|exécuter|lancer|abrir|ejecutar|instal|iniciar|"
                   r"executar?|obre|deschide|execut|rulea|rulare|openen|uitvoeren|öppna|kör|åbn|kør|åpne|kjør|avaa|suorita|asenna|ava|käivita|atvērt|palaist|atidaryti|vykdyti|paleisti|įdiegti|otwórz|"
                   r"uruchom|zainstaluj|otev[řr]|spusti|nainštal|nainstal|otvor|odpri|zaženi|namesti|pokreni|отвор|отвар|покрени|инсталир|изпълн|стартир|откр|запус|установ|выполн|відкр|встанов|викон|"
                   r"άνοιγμα|εκτέλεση|εγκατάσταση|megnyit|futtat|telepít|aç|çalıştır|yönetici|yükle|buka|jalankan|pasang|buksan|patakbuhin|i-install|mở|chạy|cài đặt|fungua|endesha|sakinisha|"
                   r"開く|管理者|実行|インストール|打开|以管理员|运行|安装|開啟|以系統管理員|執行|安裝|열기|관리자|실행|설치|فتح|تشغيل|تثبيت|باز کردن|اجرا|نصب|کھولیں|چلائیں|انسٹال|פתח|פתיחה|הפעל|התקן|"
                   r"खोल|चला|इंस्टॉल|उघड|খুলুন|চালান|ইনস্টল|ખોલો|ચલાવો|ਖੋਲ੍ਹੋ|ਚਲਾਓ|திற|இயக்கு|నడుపు|తెరువు|ತೆರೆ|ಚಲಾಯಿಸಿ|തുറക്കുക|เปิด|เรียกใช้|ติดตั้ง)")
# Le voci del menu del tasto destro che, su certi file, li fanno partire: un file di registro, un disco, uno screensaver.
AVVIA_FILE = re.compile(r"(?i)^\W*(?:unisci|monta|configura|prova|test\w*|merge|mount|configure|zusammenführen|bereitstellen|konfigurieren|fusionner|monter|configurer|combinar|montar|configurar|probar|"
                        r"mesclar|samenvoegen|koppelen|configureren|scal|zamontuj|konfiguruj|slå samman|montera|konfigurera|sloučit|připojit|konfigurovat|слияние|подключить|настроить|тест|проверить|"
                        r"об['’]єднати|підключити|συγχώνευση|birleştir|bağla|yapılandır|結合|マウント|構成|合并|装载|配置|合併|掛接|병합|탑재|구성|دمج|تحميل|מיזוג|gabungkan|hợp nhất)" + _FINE)
# «Invia a», nel menu del tasto destro: e' un sottomenu, non manda niente.
INVIA_A = re.compile(r"(?i)^\W*(invia a|send to|senden an|envoyer vers|enviar a|enviar para|kopiëren naar|wyślij do|skicka till|send til|lähetä kohteeseen|送る|发送到|傳送到)\W*$")


# ------------------------------------------------------------------ lo stesso comando in un'altra lingua

# Chi parla italiano su un computer in inglese dice «Salva», e il pulsante e' «Save». Solo i comandi che hanno tutti i programmi; mandare e pagare restano fuori.
_STESSE = tuple(frozenset(g.split("|")) for g in (
    "file|datei|fichier|archivo|ficheiro|arquivo|archivio", "modifica|edit|bearbeiten|edition|modifier|editar|edicion", "visualizza|vista|view|ansicht|affichage|ver|visualizar|exibir",
    "inserisci|insert|einfugen|insertion|inserer|insertar|inserir", "strumenti|tools|extras|outils|herramientas|ferramentas", "aiuto|help|hilfe|aide|ayuda|ajuda",
    "nuovo|new|neu|nouveau|nuevo|novo", "apri|open|offnen|ouvrir|abrir", "salva|save|speichern|enregistrer|guardar|salvar",
    "salva con nome|save as|speichern unter|enregistrer sous|guardar como|salvar como", "stampa|print|drucken|imprimer|imprimir",
    "esporta|export|exportieren|exporter|exportar", "importa|import|importieren|importer|importar", "annulla|cancel|abbrechen|annuler|cancelar",
    "si|yes|ja|oui|sim", "no|nein|non|nao", "chiudi|close|schliessen|fermer|cerrar|fechar", "esci|exit|quit|beenden|quitter|salir|sair",
    "avanti|next|weiter|suivant|siguiente|seguinte|avancar", "indietro|back|previous|zuruck|retour|precedent|atras|anterior|voltar",
    "fine|finish|fertig stellen|terminer|finalizar|concluir", "applica|apply|ubernehmen|appliquer|aplicar", "elimina|delete|loschen|supprimer|eliminar|excluir|apagar",
    "rinomina|rename|umbenennen|renommer|cambiar nombre|renomear|mudar o nome", "copia|copy|kopieren|copier|copiar", "incolla|paste|einfugen|coller|pegar|colar",
    "taglia|cut|ausschneiden|couper|cortar|recortar", "cerca|trova|search|find|suchen|rechercher|buscar|procurar|pesquisar", "sostituisci|replace|ersetzen|remplacer|reemplazar|substituir",
    "impostazioni|opzioni|preferenze|settings|options|preferences|einstellungen|optionen|parametres|configuracion|ajustes|opciones|configuracoes|definicoes|opcoes",
    "proprieta|properties|eigenschaften|proprietes|propiedades|propriedades", "aggiungi|add|hinzufugen|ajouter|anadir|agregar|adicionar",
    "rimuovi|remove|entfernen|retirer|quitar|remover", "nuova cartella|new folder|neuer ordner|nouveau dossier|nueva carpeta|nova pasta",
    "stampante|printer|drucker|imprimante|impresora|impressora", "copie|copies|number of copies|numero di copie|kopien|exemplare|copias",
    "seleziona tutto|select all|alles auswahlen|tout selectionner|seleccionar todo|selecionar tudo", "condividi|share|teilen|partager|compartir|partilhar|compartilhar",
    "aggiorna|refresh|update|aktualisieren|actualiser|actualizar|atualizar", "scarica|download|herunterladen|telecharger|descargar|baixar|transferir",
    "nome|name|nom|nombre", "nome file|file name|dateiname|nom du fichier|nombre|nombre de archivo|nome do arquivo|nome do ficheiro",
    "continua|continue|fortfahren|continuer|continuar", "riprova|retry|try again|wiederholen|reessayer|reintentar|tentar novamente",
    "ignora|salta|ignore|skip|ignorieren|ignorer|omitir|ignorar", "attiva|enable|turn on|aktivieren|activer|activar|ativar",
    "disattiva|disable|turn off|deaktivieren|desactiver|desactivar|desativar"))


def netto(nome) -> str:
    """«&Salva con nome...» -> «salva con nome»: senza accenti, puntini e la lettera della tastiera."""
    t = unicodedata.normalize("NFKD", str(nome or "").replace("&", "").replace("ß", "ss").lower())
    return " ".join(re.sub(r"[^\w\s]", " ", "".join(c for c in t if not unicodedata.combining(c))).split())


def altre_lingue(nome) -> frozenset[str]:
    """Come si chiama lo stesso comando nelle altre lingue. Vuoto = non e' uno di quelli che hanno tutti i programmi."""
    n = netto(nome)
    return frozenset().union(*(g for g in _STESSE if n in g)) - {n}


def pulsante(prima: str, tutte: tuple, attaccate: str) -> re.Pattern:
    """Un pulsante che comincia cosi': «prima» sono le parole italiane e inglesi di sempre, poi quelle delle altre lingue."""
    return re.compile(rf"(?i)^\W*(?:(?:{prima})\b|(?:{'|'.join(tutte)}){_FINE}|(?:{attaccate}){_E_BASTA})")


PAGA_PULSANTE = pulsante(r"paga|acquista|compra|ordina ora|conferma (?:l'|l’)?(?:ordine|acquisto)|completa (?:l'|l’)?(?:ordine|acquisto)|buy|pay|place order|abbonati|"
                         r"prenota e paga|conferma e paga", _PAGA, _PAGA_ATTACCATE)
MANDA = pulsante(r"invia|inviare|manda|send|pubblica|post|tweet|posta il tweet", _MANDA, _MANDA_ATTACCATE)
# Nel browser di Jack anche in mezzo al nome («Procedi al pagamento»), in italiano e in inglese; nelle altre lingue quando comincia cosi'.
PAGA = re.compile(r"(?i)\b(?:paga|pagare|pagamento|acquista|compra|ordina ora|conferma (?:l'|l’)?ordine|completa (?:l'|l’)?ordine|procedi (?:al|con il) pagamento|buy|pay|"
                  r"place order|checkout|abbonati|prenota e paga|conferma e paga)\b|" + PAGA_PULSANTE.pattern.removeprefix("(?i)"))

# ------------------------------------------------------------------ «vuoi salvare?»: chi chiude senza salvare, e tutti i pulsanti che rispondono

# Il Mac ha parole sue: in tedesco «Sichern», in olandese «Bewaar», in cinese «存储».
_NON_SALVARE = (r"nicht sichern|bewaar niet|arkiver ikke|ikke arkiver|nie zachowuj|不存储|να μη γίνει αποθήκευση|(?:schließen|beenden) ohne (?:zu )?(?:speichern|sichern)|alle verwerfen|abandonner(?: les modifications)?|"
                r"nicht speichern|(?:änderungen )?verwerfen|ne pas (?:enregistrer|sauvegarder)|fermer sans enregistrer|quitter sans enregistrer|no guardar|cerrar sin guardar|salir sin guardar|"
                r"descartar(?: cambios| alterações)?|não (?:salvar|guardar)|(?:fechar|sair) sem (?:salvar|guardar)|no desis|tanca sense desar|nu (?:salva|se salvează|salvați)|"
                r"niet opslaan|sluiten zonder opslaan|spara inte|(?:stäng|avsluta) utan att spara|gem ikke|luk uden at gemme|ikke lagre|lukk uten å lagre|älä tallenna|sulje tallentamatta|"
                r"ära salvesta|nesaglabāt|neišsaugoti|neįrašyti|nie zapisuj|zamknij bez zapisywania|neukládat|zavřít bez uložení|neuložit|neukladať|zavrieť bez uloženia|ne shrani|zapri brez shranjevanja|"
                r"ne spremaj|nemoj spremiti|zatvori bez spremanja|ne čuvaj|не чувај|не записвай|без записване|не сохранять|закрыть без сохранения|не зберігати|закрити без збереження|"
                r"χωρίς αποθήκευση|να μην αποθηκευτεί|κλείσιμο χωρίς αποθήκευση|ne mentse|nincs mentés|bezárás mentés nélkül|kaydetme|kaydetmeden (?:kapat|çık)|jangan simpan|tutup tanpa menyimpan|"
                r"huwag i-save|không lưu|đóng mà không lưu|usihifadhi|عدم الحفظ|لا تحفظ|إغلاق دون حفظ|ذخیره نشود|محفوظ نہ کریں|אל תשמור|ללא שמירה|सहेजें नहीं|न सहेजें|जतन करू नका|সংরক্ষণ করবেন না|"
                r"ไม่บันทึก|ปิดโดยไม่บันทึก|保存しない|保存せずに(?:閉じる|終了)|不保存|不保存并关闭|不儲存|저장 안 함|저장하지 않음|저장하지 않고 닫기")
_ALTRE_RISPOSTE = (r"(?:sichern|bewaar|annuleer|arkiver|kumoa|zachowaj|存储|ακύρωση|mégsem|anulează|speichern|abbrechen|ja|nein|bleiben|verlassen|enregistrer|annuler|oui|non|rester|quitter|guardar|cancelar|sí|salir|quedarse|salvar|sim|não|sair|ficar|desar|cancel·lar|"
                   r"salvează|salvare|anulare|da|nu|opslaan|annuleren|nee|blijven|verlaten|spara|avbryt|nej|stanna|lämna|gem|annuller|bliv|forlad|lagre|nei|tallenna|peruuta|kyllä|ei|"
                   r"salvesta|loobu|jah|saglabāt|atcelt|jā|nē|išsaugoti|įrašyti|atšaukti|taip|ne|zapisz|anuluj|tak|nie|uložit|zrušit|ano|uložiť|zrušiť|áno|shrani|prekliči|spremi|odustani|"
                   r"sačuvaj|otkaži|сачувај|откажи|запази|запис|отказ|не|сохранить|отмена|отменить|да|нет|зберегти|скасувати|так|ні|αποθήκευση|άκυρο|ακύρωση|ναι|όχι|mentés|mégse|igen|nem|"
                   r"kaydet|iptal|vazgeç|evet|hayır|simpan|batal|ya|tidak|i-save|kanselahin|oo|hindi|lưu|hủy|huỷ|có|không|hifadhi|ghairi|ndiyo|hapana|حفظ|إلغاء|نعم|لا|ذخیره|لغو|بله|خیر|"
                   r"محفوظ کریں|منسوخ کریں|שמור|שמירה|ביטול|כן|לא|सहेजें|रद्द करें|हाँ|नहीं|जतन करा|সংরক্ষণ করুন|বাতিল|บันทึก|ยกเลิก|ใช่|ไม่ใช่|保存|保存する|キャンセル|はい|いいえ|取消|是|否|儲存|저장|취소|예|아니요)")
# A un documento mai salvato il Mac fa rispondere «Elimina»: vale solo li', dove e' una delle risposte a «vuoi conservarlo?».
ELIMINA_PAROLE = (r"löschen|supprimer|eliminar|apagar|suprimeix|elimină|șterge|verwijder(?:en)?|radera|slet|slett|poista|kustuta|dzēst|ištrinti|usuń|smazat|zmazať|izbriši|obriši|избриши|изтриване|"
                  r"удалить|видалити|διαγραφή|törlés|sil|hapus|padam|tanggalin|xóa|futa|حذف|מחק|मिटाएँ|हटाएँ|ลบ|削除|删除|刪除|삭제")
ELIMINA = re.compile(rf"(?i)^\W*(?:{ELIMINA_PAROLE})\W*$")
NON_SALVARE = re.compile(rf"(?i)^\W*(?:{_NON_SALVARE}){_E_BASTA}")
RISPOSTE = re.compile(rf"(?i)^\W*(?:{_NON_SALVARE}|{_ALTRE_RISPOSTE}){_E_BASTA}")
# La X di una scheda del browser: «Chiudi scheda», «Tab schließen».
CHIUDE = re.compile(r"(?i)\b(?:chiudi|close|schlie(?:ß|ss)en|fermer|cerrar|fechar|tanca|închide|sluiten|stäng|luk|lukk|sulje|sulge|aizvērt|uždaryti|zamknij|zavřít|zavrieť|zapri|zatvori|затвори|"
                    r"закрыть|закрити|κλείσιμο|bezárás|kapat|tutup|isara|đóng|funga)\b|إغلاق|بستن|بند کریں|סגור|סגירה|बंद|বন্ধ|ปิด|閉じる|关闭|關閉|닫기")
APRE_O_CHIUDE = re.compile(rf"(?i)^(?:\W*|open|apri|drop down button|öffnen|ouvrir|abrir|obre|deschide(?:ți)?|openen|öppna|åbn|åpne|avaa|otwórz|otevřít|otvoriť|odpri|otvori|открыть|відкрити|"
                           rf"άνοιγμα|megnyitás|aç|buka|開く|打开|開啟|열기|{CHIUDE.pattern.removeprefix('(?i)')})$")

# ------------------------------------------------------------------ caselle e attese

# In italiano «Parola» e «Parola chiave» sono parole qualunque, e cosi' «palabra clave» in spagnolo. Una carta e' quella della banca: non la fedelta', il documento o l'imbarco.
_NON_DI_BANCA = r"(?! (?:d\w{0,3}['’ ]? ?)?(?:fedelt|identi|imbarco|soggiorno|circolazione|fid[eé]li|embar[qc]|s[ée]jour|cidad))"
SEGRETO = re.compile(r"(?i)password|passwort|kennwort|parola d['’ ]?ordine|contrase[nñ]a|contrasenya|(?<!palabra )(?<!palabras )\bclave\b|mot de passe|\bsenha\b|palavra.passe|wachtwoord|has[lł]o\b|"
                     r"\bparolă\b|\bparool\b|парол|пароль|şifre|sifre|lösenord|adgangskode|passord|salasana|\bheslo\b|jelszó|slaptažod|\bgeslo\b|lozink|zaporka|лозинк|κωδικ|密码|密碼|パスワード|비밀번호|"
                     r"كلمة (?:المرور|السر)|رمز عبور|گذرواژه|پاس ورڈ|סיסמ|mật khẩu|kata (?:sandi|laluan)|nenosiri|รหัสผ่าน|पासवर्ड|পাসওয়ার্ড|\b(?:pin|puk|otp|cvv2?|cvc2?)\b|"
                     r"codice (?:di sicurezza|segreto|dispositivo)|numero (?:della |di )?carta" + _NON_DI_BANCA + r"|(?<!\bid )(?<!identity )(?<!loyalty )card number|kartennummer|numéro de carte" + _NON_DI_BANCA +
                     r"|número de (?:la )?tarjeta" + _NON_DI_BANCA + "|número do cartão" + _NON_DI_BANCA)
# Caselle dove Invio manda qualcosa a qualcuno.
MESSAGGIO = re.compile(r"(?i)messagg|message|rispond|reply|commento|comment|scrivi (?:a|qualcosa)|a cosa stai pensando|what'?s on your mind|chat|nachricht|antwort|kommentar|mensaje|respond|"
                       r"mensagem|comentário|répond|bericht|reactie|wiadomo[śs]|odpowied|komentarz|сообщени|ответ|коммент|повідомлен|відпов|mesaj|yanıt|yorum|meddelande|\bsvara?\b|besked|"
                       r"melding|viesti|vastaa|zpráv|správ[ua]|odpov|üzenet|válasz|răspun|μήνυμα|απάντησ|σχόλι|poruk|sporočil|съобщени|порук|メッセージ|返信|コメント|消息|訊息|回复|回覆|评论|評論|留言|"
                       r"메시지|답장|댓글|رسالة|\bرد\b|تعليق|پیام|پیغام|הודעה|תגובה|संदेश|मैसेज|বার্তা|ข้อความ|tin nhắn|trả lời|bình luận|pesan|balas|mesej|mensahe|ujumbe")
# Caselle dove Invio non manda niente a nessuno: una ricerca, l'indirizzo, il nome di un file.
CERCA = (r"cerca|search|suche|rechercher?|buscar|cercar|pesquis|procurar|c[ăa]uta|zoek|sök|søg|søk|hae\b|haku|etsi\b|otsi|meklēt|ieškoti|szukaj|wyszuk|hled[ae]|h[ľl]ada|išči|pretra[žz]|traži|"
         r"претра|търс|поиск|найти|искать|пошук|знайти|αναζήτηση|keres|\bara(?:ma)?\b|cari\b|hanapin|tìm|tafuta|بحث|ابحث|جستجو|تلاش|חיפוש|חפש|खोज|शोध|অনুসন্ধান|ค้นหา|検索|搜索|搜尋|검색")
INDIRIZZO = (r"barra degli indirizzi|indirizzo|nome file|adressleiste|dateiname|barre d['’]adresse|nom (?:du|de) fichier|barra de direcciones|nombre de archivo|barra de endereço|nome do (?:arquivo|ficheiro)|"
             r"adresbalk|bestandsnaam|file name|address bar")
NON_MESSAGGIO = re.compile(rf"(?i)^\W*(?:{CERCA}|{INDIRIZZO})")
# La barra degli indirizzi di un browser, o una casella di ricerca: Invio porta altrove. «Indirizzo di spedizione» no: e' un campo del modulo.
BARRA = re.compile(rf"(?i)^\W*(?:{CERCA})|barra degli indirizzi|barra di ricerca|address and search|address bar|adress-? ?(?:und|leiste|och)|barre d['’]adresse|barra de (?:direcciones|endereço)|"
                   r"barra d['’]adreces|pasek adresu|adres(?:balk|- en)|адресная строка|рядок адреси|адресна (?:лента|трака)|adres ve arama|bar[ăa] de adres|adresse- og|osoite- ja|adresní|panel s adresou|"
                   r"cím- és|γραμμή διευθύνσεων|adresna traka|naslovna vrstica|アドレス|地址和|網址|주소창|شريط العن|نوار نشانی|שורת|पता और|แถบที่อยู่|thanh địa chỉ|bilah (?:alamat|penelusuran)|bar alamat")
_ALTRE_RICERCHE = re.compile(r"(?i)\bda (?:cercare|trovare)\b|\bcosa (?:cerchi|vuoi cercare|stai cercando)\b|\b(?:find what|search (?:text|terms?|for|box|field|string)|looking for)\b|"
                             r"\bsuch(?:begriff|text|feld|wort)|\bà (?:rechercher|chercher)\b|\b(?:a|para) (?:buscar|localizar|procurar|pesquisar)\b")


def di_ricerca(nome) -> bool:
    """La barra degli indirizzi o una casella di ricerca, anche «Testo da cercare»: quello che si scrive prende il posto di quello di prima. (Dove si paga vale solo BARRA: li' il dubbio e' un no.)"""
    return bool(BARRA.search(str(nome or "")) or _ALTRE_RICERCHE.search(str(nome or "")))


# La casella dove si scrive il messaggio: cliccarla non manda niente.
CASELLA = re.compile(rf"(?i)^\W*(?:scrivi un messaggio|digita un messaggio|type a message|write a message|messag|nachricht|(?:gib|schreib|verfass)\w* |écri|entrez|saisi|escrib|escrev|digite|mensa|"
                     rf"typ(?:e|en)? een|bericht|skriv|napisz|wpisz|wiadomo|введите|напиши|сообщен|напишіть|введіть|повідомл|mesaj|bir mesaj|kirjoita|napište|napíšte|zpráv|írj|üzenet|scrie|"
                     rf"γράψτε|πληκτρολογήστε|μήνυμα|ketik|tulis|nhập|メッセージ|输入|輸入|消息|訊息|메시지|اكتب|رسالة|הקלד|כתוב|הודעה|संदेश|พิมพ์|{CERCA})")
# Un avviso che copre il resto, e il pulsante che lo toglie. Non «Chiudi»: e' anche la X di ogni finestra.
AVVISO = re.compile(r"(?i)^\W*(?:continua|ok|ho capito|non ora|pi(?:u'|ù) tardi|salta|no,? grazie|got it|not now|continue|skip|dismiss|weiter|verstanden|nicht jetzt|später|überspringen|nein,? danke|"
                    r"continuer|compris|j['’]ai compris|pas maintenant|plus tard|ignorer|non,? merci|continuar|entendido|ahora no|más tarde|omitir|no,? gracias|entendi|agora não|mais tarde|pular|"
                    r"não,? obrigado|doorgaan|begrepen|niet nu|overslaan|nee,? bedankt|fortsätt|inte nu|hoppa över|fortsæt|ikke nu|spring over|fortsett|hopp over|jatka|ei nyt|ohita|kontynuuj|"
                    r"rozumiem|nie teraz|pomiń|pokračovat|teď ne|přeskočit|pokračovať|teraz nie|preskočiť|folytatás|most nem|kihagyás|continuă|nu acum|omite|продолжить|понятно|не сейчас|"
                    r"пропустить|продовжити|зрозуміло|не зараз|пропустити|συνέχεια|όχι τώρα|devam|şimdi değil|atla|続行|スキップ|後で|继续|繼續|知道了|稍后|稍後|跳过|跳過|계속|확인|나중에|건너뛰기|"
                    r"متابعة|ليس الآن|تخطي|המשך|לא עכשיו|דלג)\W*$")
# Finestre che Windows dichiara aperte e nessuno vede: la tastiera che aspetta, i Widget, il fondo dello schermo (26/12/2026: Jack le diceva aperte, e provava a usarle).
FINESTRA_FINTA = re.compile(r"(?i)^(?:» )?(?:program manager|popuphost|microsoft text input application|windows[ -]widgets|widgets? (?:di|de|do) windows|windows input experience|windows-eingabeerfahrung|"
                            r"(?:esperienza (?:di )?input di|expérience d['’]entrée(?: de)?|experiencia de entrada de|experiência de entrada do) windows)$")
# Sta ancora caricando. Solo frasi che non possono essere un pulsante: «Laden» in tedesco e' anche «Apri».
CARICA = re.compile(r"(?i)\b(?:caricamento|loading|attendere|attendi|un momento|sto caricando|connessione in corso|connecting|please wait|wird geladen|lädt|bitte warten|einen moment|chargement|"
                    r"veuillez patienter|cargando|espere un momento|por favor,? espere|carregando|a carregar|aguarde|carregant|se încarcă|așteptați|bezig met laden|even geduld|laddar|vänta|indlæser|"
                    r"vent venligst|laster inn|vennligst vent|ladataan|odota|laadimine|ielāde|įkeliama|ładowanie|proszę czekać|načítání|čekejte|načítava|nalaganje|učitavanje|учитавање|зареждане|"
                    r"загрузка|подождите|завантаження|зачекайте|φόρτωση|betöltés|yükleniyor|lütfen bekleyin|memuat|memuatkan|đang tải|inapakia)\b|"
                    r"جار[ٍي]? التحميل|در حال بارگیری|טוען|लोड हो रहा|লোড হচ্ছে|กำลังโหลด|読み込み中|お待ちください|加载中|正在加载|載入中|请稍候|請稍候|로드 중|로딩 중|잠시만 기다")
# Un sito (o un programma) che ha preso il comando e ci sta lavorando. Si guarda solo fra le scritte comparse dopo il gesto.
LAVORA = re.compile(CARICA.pattern + r"|\b(?:(?:invio|elaborazione|verifica|salvataggio|operazione|prenotazione|richiesta|registrazione|pagamento|conferma|aggiornamento|controllo|ricerca|creazione|accesso|"
                    r"ordine) in corso|(?:traitement|envoi|enregistrement|vérification) en cours|wird (?:verarbeitet|gesendet|gespeichert|geprüft|übermittelt)|wordt (?:verwerkt|verzonden))\W*$")
# Queste dicono anche altro («Hold on» e' una canzone): valgono coi puntini in fondo, o se il pulsante premuto si e' spento.
FORSE_LAVORA = re.compile(r"(?i)\b(?:un (?:attimo|istante|instant|moment)|st(?:o|iamo) \w+ndo|just a (?:moment|second|sec|minute)|one (?:moment|second)|hold on|hang on|processing|submitting|sending|saving|verifying|"
                          r"confirming|booking|checking|procesando|enviando|guardando|patientez|einen (?:moment|augenblick)|só um momento|processando|salvando|moment geduld|przetwarzanie|wysyłanie|ett ögonblick|"
                          r"et øjeblik|et øyeblikk)\b")

# ------------------------------------------------------------------ WhatsApp

# WhatsApp parla la lingua di chi lo usa, e i nomi delle sue caselle cambiano anche da una versione all'altra: qui si riconoscono dalla forma, «[scrivi] [un] messaggio [per] NOME» e «cerca … nuova chat».
_WA_SCRIVI = (r"digita|scrivi|type|write|enter|escrib[eaí]|escribir|redacta|introduce|ingresa|écri(?:vez|re|s)|entre[zr]|saisi(?:ssez|r|s)|tape[zr]?|rédige[zr]|gib|geben sie|schreibe?|schreiben sie|"
              r"verfassen? sie|verfasse|tippe|digit[ea]r?|escrev[ae]r?|insira|introduza|escriu(?:re|viu)?|scri(?:e|ere|eți|eţi)|taste(?:az[ăa]|ați)|introdu(?:ceți)?|typ|schrijf|voer|skriv|ange|indtast|"
              r"kirjoita|kirjuta|sisesta|(?:ie)?rakstiet|raksti|ievadiet|(?:pa)?rašykite|įveskite|napisz|wpisz|napi[šs]te|napi[šs]|naps[aá][tť]|zadejte|zadajte|napíšte|napíš|vnesite|vtipkajte|upi[šs]ite|"
              r"unesite|unesi|напишите|напиши|унесите|упишите|напишете|въведете|введите|написать|введіть|напишіть|γράψ(?:τε|ε)|πληκτρολογήστε|εισαγάγετε|írj(?:on|a be)?|ketik(?:kan)?|tulis|taip|nhập|soạn|"
              r"mag-type ng|i-type(?: ang)?|andika|اكتب|أكتب|كتابة|أدخل|הקלד|הקלידו|כתוב|כתבו")
_WA_UN = r"un|uno|una|a|an|the|your|new|votre|ton|tu|su|eine|deine|ihre|neue|uma|sua|een|je|ett|en|et|egy|ένα|το|satu|sebuah|một|ng|ya"
_WA_MESSAGGIO = (r"messaggio|message|mensaje|nachricht|mensagem|missatge|mesaj(?:ul)?|bericht(?:je)?|meddelande|besked|melding|viesti|sõnumi?|ziņ(?:u|ojumu)|žinut[eę]|pranešim[aą]|wiadomość|zprávu|správu|"
                 r"sporočilo|poruku|поруку|съобщение|сообщение|повідомлення|μήνυμα|üzenetet|pesan|mesej|tin nhắn|mensahe|ujumbe|رسالة|پیام|پیغام|הודעה")
_WA_A = (r"per|ad?|al|alla|allo|agli|alle|to|for|in|para|pra|ao|às?|pour|aux?|dans|an|für|per a|către|pentru|lui|la|aan|naar|voor|till?|i|do|dla|pro|pre|za|за|до|для|в|у|προς|για|σε|στον?|στην?|"
         r"ke|kepada|untuk|cho|đến|tới|kay|para kay|sa|kwa|إلى|אל")
_WA_IN_FONDO = r"eingeben|schreiben|verfassen|tippen|senden|ein|typen|schrijven|sturen|invoeren"   # il verbo in fondo: «Nachricht an Anna schreiben»
WA_GRUPPO = r"gruppo|group|grupo|groupe|gruppe|grup(?:ul)?|groep|grupp(?:en)?|gruppen|grupy|grupę|skupin[auy]|grup[ai]|grupu|групп[аеуы]|груп[аиіу]|ομάδας?|csoport|ryhmä|grupi|grupė|nhóm|kikundi|مجموعة|گروه|קבוצ[הת]"
_WA_CASELLA = re.compile(rf"(?i)^(?:(?:{_WA_SCRIVI})\s)?(?:(?:qui|here|aquí|aqui|ici|hier)\s)?(?:(?:{_WA_UN})\s){{0,2}}(?:{_WA_MESSAGGIO})(?:\s(?:qui|here|aquí|aqui|ici|hier))?(?:\s(?:{_WA_A})\s(?P<chi>.+?))?"
                         rf"(?:\s(?:{_WA_IN_FONDO}))?\s?(?:…|\.\.\.|:)?$")
_WA_DEL_GRUPPO = re.compile(rf"(?i)^(?:(?:il|the|el|le|la|o|a|die|der|den|het|de)\s)?(?:{WA_GRUPPO})\s(?P<solo>.+)$")


def a_chi_scrive(nome) -> tuple[str, ...] | None:
    """La casella dei messaggi di WhatsApp dice a chi si scrive: «Digita un messaggio per Anna», «Nachricht an Anna schreiben» -> ("Anna",). Con «gruppo» davanti anche il nome senza, perche'
    «gruppo» puo' essere una parola di WhatsApp o del nome. () = la casella non lo dice; None = non e' quella casella."""
    m = _WA_CASELLA.match(" ".join(str(nome or "")[:300].split()))
    if not m:
        return None
    chi = m["chi"] or ""
    del_gruppo = _WA_DEL_GRUPPO.match(chi)
    return (chi, del_gruppo["solo"]) if del_gruppo else (chi,) if chi else ()


_WA_CHAT = (r"\bchats?\b|discussion|conversa|\bxats?\b|gesprek|\bchatt|keskustelu|vestlus|tērzē|\bpokalb|\bčat|\bczat|\bchat|\bklepet|razgovor|\bчат|\bћаск|\bразговор|συνομιλ|csevegés|sohbet|obrolan|\bsembang|"
            r"trò chuyện|\bgumzo|\bsoga|محادث|دردش|گفتگو|چت|چیٹ|צ['׳]אט|שיחה|चैट|चॅट|চ্যাট|ચ[ેૅ]ટ|ਚੈਟ|சாட்|அரட்டை|చాట్|ಚಾಟ್|ചാറ്റ്|แช[ทต]|チャット|トーク|对话|聊天|對話|채팅|대화")
# «Cerca o avvia una nuova chat»: chi cerca dentro a una chat sola («Cerca nella chat») non ha ne' «nuova» ne' «avvia».
_WA_NUOVA = (r"nuov|avvi|inizi|\bnew\b|start|begin|nuev|inici|empe[zc]|comen[zcç]|come[cç]|nouve|démarr|commen|neue|nov[aáéoěý]|nou[ăa]?\b|încep|incepe|porn|nieuw|ny(?:tt)?\b|börja|begynd|uu[sd]|aloita|alusta|jaun|sākt|"
             r"nauj|pradė|now[yaą]|rozpocz|za[čh]|započ|нов|запо|нач|поч|νέα|ξεκιν|έναρξη|új\b|kezd|indít|yeni|başla|bar[u]|mula|mới|bắt đầu|bago|simul|mpya|anz|جديد|ابدأ|بدء|جدید|شروع|نئ|חדש|התחל|नई|नया|शुरू|"
             r"নতুন|শুরু|नवीन|सुरू|નવ|શરૂ|ਨਵ|ਸ਼ੁਰੂ|புதிய|தொடங்|కొత్త|ప్రారంభ|ಹೊಸ|ಪ್ರಾರಂಭ|പുതിയ|ആരംഭ|ใหม่|เริ่ม|新|開始|开始|새|시작")
_WA_CERCA = re.compile(rf"(?i)^(?=.{{4,90}}$)(?=.*(?:{CERCA}|ricerca|busca|búsqueda|procure|\barat))(?:(?=.*(?:{_WA_CHAT}))(?=.*(?:{_WA_NUOVA}))|(?=.*\bmeta ai\b)|search input textbox$)")
_WA_NON_CERCA = re.compile(rf"(?i)\b(?:{_WA_MESSAGGIO}|messaggi|messages|mensajes|nachrichten|mensagens|missatges|mesaje|berichten|meddelanden|beskeder|meldinger|viestejä|wiadomości|zprávy|správy|poruke|"
                           r"сообщения|повідомлення|emojis?|gifs?|stickers?|stiker|figurinhas?|autocollants?|pegatinas?)\b")


def cerca_una_chat(nome) -> bool:
    """E' la casella di WhatsApp dove si cerca una chat o una persona: «Cerca o avvia una nuova chat», «Search or start a new chat», «Suchen oder neuen Chat beginnen»."""
    n = " ".join(str(nome or "")[:300].split())
    return bool(_WA_CERCA.match(n)) and not _WA_NON_CERCA.search(n)


# La barra a sinistra: il pulsante che riporta alle chat, le altre sezioni, e «Tu», che e' il profilo.
WA_LE_CHAT = frozenset("""Chat|Chats|Discussions|Conversas|Conversaciones|Xats|Conversații|Conversaţii|Chatter|Chattar|Chatit|Keskustelut|Vestlused|Tērzēšanas|Pokalbiai|Czaty|Chaty|Četi|Klepeti|Razgovori|
    Ћаскања|Četovi|Чатове|Чаты|Чати|Συνομιλίες|Csevegések|Sohbetler|Obrolan|Sembang|Đoạn chat|Mga Chat|Gumzo|Soga|الدردشات|المحادثات|گفتگوها|چیٹس|צ'אטים|שיחות|चैट|चैट्स|চ্যাট|चॅट|ચૅટ|ਚੈਟ|சாட்கள்|அரட்டைகள்|
    แชท|แชต|チャット|トーク|对话|聊天|對話|채팅|대화""".replace("\n    ", "").split("|"))
WA_SEZIONI = WA_LE_CHAT | frozenset("""Chiamate|Stato|Aggiornamenti|Canali|Community|Meta AI|File multimediali|Impostazioni|Profilo|Archiviate|Calls|Status|Updates|Channels|Communities|Media|Settings|Profile|Archived|
    Llamadas|Estado|Estados|Novedades|Canales|Comunidades|Multimedia|Ajustes|Configuración|Perfil|Archivados|Appels|Statut|Statuts|Actus|Mises à jour|Chaînes|Communautés|Médias|Paramètres|Réglages|Profil|
    Archivées|Anrufe|Aktuelles|Kanäle|Communitys|Medien|Einstellungen|Archiviert|Ligações|Chamadas|Atualizações|Novidades|Canais|Mídia|Configurações|Definições|Arquivadas""".replace("\n    ", "").split("|"))
WA_TU = frozenset({"Tu", "You", "Tú", "Vous", "Du", "Você"})
