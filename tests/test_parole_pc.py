"""I pulsanti che pagano, che mandano e che chiudono senza salvare si riconoscono in tutte le lingue di Jack (23/12/2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import parole_pc as W  # noqa: E402

giusti = tutti = 0


def ver(ok, cosa, info=""):
    global giusti, tutti
    tutti += 1
    giusti += bool(ok)
    print(("OK   " if ok else "FALLITO ") + cosa, "" if ok else f"-> {info}", flush=True)


# lingua: (paga o compra, manda o pubblica, chiude senza salvare)
LINGUE = {
    "it": (("Paga ora", "Acquista", "Compra subito", "Conferma l'ordine", "Completa l’acquisto"), ("Invia", "Pubblica", "Manda messaggio"), ()),
    "en": (("Buy now", "Pay $12", "Place your order", "Complete purchase", "Confirm and pay", "Purchase"), ("Send", "Post"), ()),
    "de": (("Jetzt kaufen", "Kaufen", "Zahlungspflichtig bestellen", "Jetzt bezahlen", "Bestellung aufgeben"), ("Senden", "Absenden", "Veröffentlichen"), ("Nicht speichern", "Verwerfen")),
    "fr": (("Payer", "Acheter maintenant", "Passer la commande", "Valider ma commande", "Commander", "Payer 12 €"), ("Envoyer", "Publier"), ("Ne pas enregistrer",)),
    "es": (("Comprar ahora", "Pagar", "Realizar pedido", "Finalizar compra", "Tramitar pedido"), ("Enviar", "Publicar"), ("No guardar", "Descartar cambios")),
    "pt": (("Comprar agora", "Finalizar compra", "Fazer pedido", "Pagar"), ("Enviar", "Publicar"), ("Não salvar", "Não guardar")),
    "ca": (("Compra ara", "Paga"), ("Envia", "Publica"), ("No desis",)),
    "ro": (("Cumpără", "Plătește", "Trimite comanda", "Comandă acum"), ("Trimite", "Publică"), ("Nu salva",)),
    "nl": (("Nu kopen", "Betalen", "Bestelling plaatsen", "Bestellen"), ("Verzenden", "Versturen", "Plaatsen"), ("Niet opslaan",)),
    "sv": (("Köp nu", "Slutför köpet", "Betala"), ("Skicka", "Publicera"), ("Spara inte",)),
    "da": (("Køb nu", "Gennemfør købet", "Betal", "Bestil"), ("Send", "Udgiv"), ("Gem ikke",)),
    "no": (("Kjøp nå", "Fullfør kjøpet", "Bestill"), ("Send", "Publiser"), ("Ikke lagre",)),
    "fi": (("Osta nyt", "Maksa", "Vahvista tilaus"), ("Lähetä", "Julkaise"), ("Älä tallenna",)),
    "et": (("Osta kohe", "Maksa", "Kinnita tellimus"), ("Saada", "Avalda"), ("Ära salvesta",)),
    "lv": (("Pirkt", "Apmaksāt", "Apstiprināt pasūtījumu"), ("Sūtīt", "Nosūtīt", "Publicēt"), ("Nesaglabāt",)),
    "lt": (("Pirkti", "Apmokėti", "Patvirtinti užsakymą"), ("Siųsti", "Išsiųsti", "Skelbti"), ("Neišsaugoti", "Neįrašyti")),
    "pl": (("Kup teraz", "Zapłać", "Złóż zamówienie", "Zamawiam i płacę"), ("Wyślij", "Opublikuj"), ("Nie zapisuj",)),
    "cs": (("Koupit", "Zaplatit", "Odeslat objednávku", "Objednat"), ("Odeslat", "Zveřejnit"), ("Neukládat",)),
    "sk": (("Kúpiť", "Zaplatiť", "Objednať s povinnosťou platby"), ("Odoslať", "Zverejniť"), ("Neukladať",)),
    "sl": (("Kupi", "Oddaj naročilo", "Plačaj"), ("Pošlji", "Objavi"), ("Ne shrani",)),
    "hr": (("Kupi", "Naruči", "Plati", "Potvrdi narudžbu"), ("Pošalji", "Objavi"), ("Ne spremaj",)),
    "sr": (("Купи", "Плати", "Потврди поруџбину"), ("Пошаљи", "Објави"), ("Не чувај",)),
    "bg": (("Купи", "Поръчай", "Завърши поръчката"), ("Изпрати", "Публикувай"), ("Не записвай",)),
    "ru": (("Купить", "Оплатить", "Оформить заказ"), ("Отправить", "Опубликовать"), ("Не сохранять",)),
    "uk": (("Купити", "Оплатити", "Оформити замовлення"), ("Надіслати", "Опублікувати"), ("Не зберігати",)),
    "el": (("Αγορά τώρα", "Ολοκλήρωση παραγγελίας", "Πληρωμή τώρα"), ("Αποστολή", "Δημοσίευση"), ("Χωρίς αποθήκευση",)),
    "hu": (("Megveszem", "Megrendelem", "Fizetés", "Vásárlás"), ("Küldés", "Elküldés", "Közzététel"), ("Ne mentse",)),
    "tr": (("Satın Al", "Hemen Al", "Siparişi Onayla", "Ödeme Yap", "SATIN AL"), ("Gönder", "Yayınla"), ("Kaydetme",)),
    "id": (("Beli Sekarang", "Bayar", "Buat Pesanan"), ("Kirim", "Terbitkan"), ("Jangan Simpan",)),
    "ms": (("Beli", "Bayar", "Sahkan pesanan"), ("Hantar", "Siarkan"), ("Jangan Simpan",)),
    "fil": (("Bilhin", "Magbayad"), ("Ipadala", "I-post"), ("Huwag i-save",)),
    "vi": (("Mua ngay", "Thanh toán", "Đặt hàng"), ("Gửi", "Đăng bài", "Đăng"), ("Không lưu",)),
    "sw": (("Nunua sasa", "Lipa"), ("Tuma", "Chapisha"), ("Usihifadhi",)),
    "th": (("ซื้อเลย", "ชำระเงิน", "สั่งซื้อสินค้า"), ("ส่ง", "โพสต์"), ("ไม่บันทึก",)),
    "ja": (("今すぐ買う", "購入する", "注文を確定する", "支払う"), ("送信", "送信する", "投稿する"), ("保存しない",)),
    "zh": (("立即购买", "支付", "提交订单", "確認付款", "去支付"), ("发送", "傳送", "发布"), ("不保存", "不儲存")),
    "ko": (("결제하기", "구매하기", "바로구매", "주문하기"), ("보내기", "전송", "게시"), ("저장 안 함",)),
    "ar": (("اشتر الآن", "ادفع الآن", "تأكيد الطلب", "شراء"), ("إرسال", "نشر"), ("عدم الحفظ",)),
    "fa": (("پرداخت", "ثبت سفارش", "خرید"), ("ارسال", "انتشار"), ("ذخیره نشود",)),
    "ur": (("ابھی خریدیں", "ادائیگی کریں"), ("بھیجیں",), ("محفوظ نہ کریں",)),
    "he": (("שלם עכשיו", "קנה עכשיו", "בצע הזמנה", "לתשלום"), ("שלח", "פרסם"), ("אל תשמור",)),
    "hi": (("अभी खरीदें", "भुगतान करें", "ऑर्डर करें"), ("भेजें", "पोस्ट करें"), ("सहेजें नहीं",)),
    "mr": (("आता खरेदी करा", "पैसे द्या"), ("पाठवा",), ("जतन करू नका",)),
    "bn": (("এখনই কিনুন", "পেমেন্ট করুন"), ("পাঠান",), ("সংরক্ষণ করবেন না",)),
    "gu": (("હમણાં ખરીદો", "ચુકવણી કરો"), ("મોકલો",), ()),
    "pa": (("ਹੁਣੇ ਖਰੀਦੋ", "ਭੁਗਤਾਨ ਕਰੋ"), ("ਭੇਜੋ",), ()),
    "ta": (("இப்போதே வாங்குங்கள்", "பணம் செலுத்துங்கள்", "வாங்கு"), ("அனுப்பு", "அனுப்புக"), ()),
    "te": (("ఇప్పుడే కొనండి", "చెల్లించండి"), ("పంపు", "పంపండి"), ()),
    "kn": (("ಈಗ ಖರೀದಿಸಿ", "ಪಾವತಿಸಿ"), ("ಕಳುಹಿಸಿ",), ()),
    "ml": (("ഇപ്പോൾ വാങ്ങുക", "പണമടയ്ക്കുക"), ("അയയ്ക്കുക",), ()),
}
dette = {p.stem for p in (Path(__file__).resolve().parent.parent / "static" / "lingue").glob("*.js")} | {"it"}
ver(set(LINGUE) == dette, "ci sono tutte le lingue di Jack", sorted(dette ^ set(LINGUE)))
for quale, regola, dove in (("che pagano", W.PAGA_PULSANTE, 0), ("che pagano, nel browser", W.PAGA, 0), ("che mandano", W.MANDA, 1)):
    male = [(k, n) for k, v in LINGUE.items() for n in v[dove] if not regola.search(n)]
    ver(not male, f"i pulsanti {quale}, in ogni lingua", male)
male = [(k, n) for k, v in LINGUE.items() for n in v[2] if not (W.NON_SALVARE.search(n) and W.RISPOSTE.search(n))]
ver(not male, "«Non salvare», in ogni lingua", male)

# In Giappone, in Cina e in Corea in fondo al pulsante c'e' la lettera della tastiera tra parentesi; un numero di piu' cifre o una parola no.
ver([bool(r.search(n)) for r, n in ((W.NON_SALVARE, "保存しない(D)"), (W.NON_SALVARE, "不保存(&N)"), (W.NON_SALVARE, "저장하지 않음(_D)"), (W.RISPOSTE, "キャンセル(C)"), (W.MANDA, "发送(S)"),
                                    (W.MANDA, "보내기(S)"), (W.PAGA_PULSANTE, "支付（P）"), (W.NON_SALVARE, "保存(S)"), (W.MANDA, "送信済み(3)"), (W.NON_SALVARE, "保存しない(テスト)"))]
    == [True] * 7 + [False] * 3, "la lettera tra parentesi in fondo ai pulsanti giapponesi, cinesi e coreani")

# Parole che somigliano e non c'entrano: qui Jack non si deve fermare.
AMICHE = ("Posta in arrivo", "Posta", "Poster", "Postazione", "Metodo di pagamento", "Ordina", "Ordina per data", "I miei ordini", "Mandarino", "Zahlen", "Zahlungsmethode", "Meine Bestellungen",
          "Bestellungen", "Kaufland", "Gesendet", "Sendung verfolgen", "Commandes", "Commander Keen", "Purchase history", "Purchase orders", "Payments", "Orders", "Placeholder", "Pedidos", "Enviados", "Envíos",
          "Publicidad", "Publications", "Отправленные", "Покупки", "Заказы", "支付方式", "付款方式", "购买记录", "購入履歴", "お支払い方法", "注文履歴", "送信済み", "已发送", "发布会", "주문내역", "구매내역", "게시판",
          "게시물", "내보내기", "보낸편지함", "Đăng nhập", "Đăng ký", "Đã gửi", "ส่งออก", "ส่งแล้ว", "Trimise", "Siparişlerim", "Alarm", "Ostatní", "Kupony", "Köpenhamn", "Muat ulang", "Annulla", "OK", "Avanti",
          "Salva", "Speichern", "Weiter", "Suivant", "Ordner öffnen", "Osoby", "Betalingsmetoder", "Lipari", "", "+")
male = [(n, r) for n in AMICHE for r, regola in (("paga", W.PAGA_PULSANTE), ("manda", W.MANDA)) if regola.search(n)]
ver(not male, "le parole che somigliano non fermano Jack", male)
ver([bool(W.PAGA.search(n)) for n in ("Procedi al pagamento", "Vai al checkout", "Avanti", "I miei indirizzi")] == [True, True, False, False], "nel browser anche in mezzo al nome, come prima")
ver([bool(W.INVIA_A.match(n)) for n in ("Invia a", "Send to", "Senden an", "Enviar a", "Invia", "Senden", "Lähetä", "Odeslat", "보내기", "Invia a Mario")] == [True] * 4 + [False] * 6,
    "«Invia a» e' un sottomenu; dove «Invia» e «Invia a» si dicono uguale vale «Invia»")

# Le caselle
ver([n for n in ("Password", "Passwort:", "Contraseña", "Clave", "Mot de passe", "Senha", "Hasło", "Пароль", "Şifre", "パスワード", "密码", "비밀번호", "كلمة المرور", "סיסמה", "Parolă", "Lozinka", "PIN", "CVV",
                 "Numero di carta", "Card number") if not W.SEGRETO.search(n)] == [], "le password e le carte si riconoscono dalla scritta")
ver([n for n in ("Numero carta d'identità", "Numero della carta d’identità", "Numero di carta di identita", "Numero carta d'imbarco", "Numero carta fedeltà", "Numero carta di soggiorno", "ID card number",
                 "Numéro de carte d'identité", "Número de tarjeta de embarque", "Número do cartão de cidadão") if W.SEGRETO.search(n)] == [], "un documento, l'imbarco e la carta fedelta' no")
ver([n for n in ("Parola", "Parola chiave", "Parole da cercare", "Palabra clave", "Nome", "Spinta", "Opinione", "Indirizzo", "Numero carta fedeltà", "Email", "Numero civico", "Pineta") if W.SEGRETO.search(n)] == [],
    "e le parole qualunque restano campi qualunque", [n for n in ("Parola", "Parola chiave", "Palabra clave", "Numero carta fedeltà") if W.SEGRETO.search(n)])
CERCHE = ("Cerca o avvia una nuova chat", "Search", "Suchen", "Rechercher", "Buscar", "Pesquisar", "Zoeken", "Szukaj", "Поиск", "Ara", "検索", "搜索", "검색", "بحث", "חיפוש", "Nome file:", "Dateiname:", "Barra degli indirizzi")
MESSAGGI = ("Scrivi un messaggio", "Scrivi un messaggio per Mamma", "Type a message", "Nachricht eingeben", "Gib eine Nachricht ein", "Écrivez un message", "Escribe un mensaje", "Digite uma mensagem", "Typ een bericht",
            "Wpisz wiadomość", "Введите сообщение", "Bir mesaj yazın", "メッセージを入力", "输入消息", "메시지 입력", "اكتب رسالة", "הקלד הודעה", "Message Verdolini")
ver([n for n in CERCHE if not W.NON_MESSAGGIO.search(n)] == [] and [n for n in MESSAGGI if W.NON_MESSAGGIO.search(n)] == [], "una ricerca non manda niente a nessuno, la casella del messaggio si'",
    ([n for n in CERCHE if not W.NON_MESSAGGIO.search(n)], [n for n in MESSAGGI if W.NON_MESSAGGIO.search(n)]))
ver([n for n in MESSAGGI if not W.MESSAGGIO.search(n)] == [] and [n for n in MESSAGGI if not W.CASELLA.search(n)] == [], "la casella del messaggio, in tante lingue",
    ([n for n in MESSAGGI if not W.MESSAGGIO.search(n)], [n for n in MESSAGGI if not W.CASELLA.search(n)]))

# Attese, avvisi, la X di una scheda
ver([n for n in ("Caricamento…", "Loading...", "Wird geladen…", "Bitte warten", "Chargement…", "Cargando…", "Загрузка…", "Yükleniyor…", "読み込み中", "正在加载", "로딩 중") if not W.CARICA.search(n)] == []
    and [n for n in ("Laden", "Carica partita", "Scarica", "Загрузки", "Cargar", "Upload", "Download", "Load", "Charger") if W.CARICA.search(n)] == [], "sta caricando, o e' un pulsante che carica")
ver([n for n in ("Chiudi scheda", "Close tab", "Tab schließen", "Fermer l’onglet", "Cerrar pestaña", "Закрыть вкладку", "タブを閉じる", "关闭标签页", "Sekmeyi kapat") if not W.CHIUDE.search(n)] == [],
    "la X di una scheda del browser")
ver([bool(W.APRE_O_CHIUDE.match(n)) for n in ("Apri", "Chiudi", "Open", "Close", "Öffnen", "Schließen", "Ouvrir", "Abrir", "", "Conferma", "Openoffice", "Chiudi scheda")] == [True] * 9 + [False] * 3,
    "la freccina di un menu a tendina", [n for n in ("Apri", "Chiudi", "Open", "Close", "Öffnen", "Schließen", "Ouvrir", "Abrir", "") if not W.APRE_O_CHIUDE.match(n)])
ver([n for n in ("Continua", "OK", "Not now", "Nicht jetzt", "Plus tard", "Ahora no", "Agora não", "Не сейчас", "後で", "나중에") if not W.AVVISO.match(n)] == [] and not W.AVVISO.match("Chiudi"), "il pulsante che toglie un avviso")
print(f"\n{giusti} su {tutti}")
sys.exit(giusti != tutti)
