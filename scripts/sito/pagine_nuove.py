# Le pagine nuove del sito (22/12): Sicurezza, Aiuto, Novità e le pagine per mestiere.
# Si esegue dentro pagine2.py (usa pagina, sezione, scheda, passo4).
import json as _json
import html as _html
import os as _os

def testata(occhiello, titolo, scuro, testo, azioni=True, secondo=None):
    a = ''
    if azioni:
        a = '<div class="azioni"><a class="bottone primo" href="/?modo=registrati">Prova Jack gratis</a>'
        if secondo: a += f'<a class="bottone secondo" href="{secondo[1]}">{secondo[0]}</a>'
        a += '</div>\n  <p class="sotto-cta">Gratis, con 7 giorni di Plus in regalo. Senza carta.</p>'
    return f'''<section class="testata-pag">
  <span class="occhiello">{occhiello}</span>
  <h1>{titolo} <span>{scuro}</span></h1>
  <p>{testo}</p>
  {a}
</section>

'''


def domande(*coppie):
    return '<div class="domande">' + ''.join(f'<details><summary>{d}</summary><p>{r}</p></details>' for d, r in coppie) + '</div>'

def chiedi(*frasi):
    return '<div class="chiedi-lista">' + ''.join(f'<span>«{f}»</span>' for f in frasi) + '</div>'

# ═════════════ SCENE: Jack al lavoro (telefono a sinistra, il lavoro finito a destra) ═════════════
_MIC = '<svg class="i" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg>'
def tu(testo, voce=False):
    v = f'<span class="bn-voce">{_MIC}A voce</span><br>' if voce else ''
    return f'<div class="pd-tu"><span>{v}{testo}</span></div>'
def jk(testo): return f'<p>{testo}</p>'
def file_(nome, tipo="PDF"): return f'<span class="chip-j"><span class="pdf{" doc" if tipo == "DOC" else ""}">{tipo}</span>{nome}</span>'

def banco(battute, foglio, tinta, nota="Esempio dimostrativo: nomi e prezzi sono inventati."):
    chat = ''.join(b.replace('>', f' style="--n:{n}">', 1).replace('class="pd-tu"', 'class="pd-tu pz"').replace('<p style', '<p class="pz" style') for n, b in enumerate(battute))
    tel = telefono('<div class="tel-testa"><svg class="i" viewBox="0 0 24 24"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg><b>Jack</b><svg class="i" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg></div>'
                   f'<div class="tel-chat">{chat}</div><div class="tel-casella"><span>Scrivi a Jack…</span>{_MIC}</div>')
    return (f'<section class="banco entra" aria-label="Jack al lavoro"><div class="banco-palco" style="--tinta:{tinta}">{tel}'
            f'<div class="banco-foglio pz" style="--n:3">{foglio}</div></div><p class="banco-nota">{nota}</p></section>\n\n')

SCENA_ART = banco(
  [tu("Preventivo per il bagno di Rossi: 12 metri di piastrelle, sanitari e macerie", voce=True),
   jk("Fatto: <b>1.808,40 €</b> con IVA al 10%.<br>" + file_("Preventivo_47_Rossi.pdf")),
   tu("Mandaglielo"), jk("Mandato. Se non risponde entro venerdì te lo ricordo.")],
  '<div class="doc-f"><div class="df-testa"><b>Preventivo n. 47</b><span class="chip-x">Inviato</span></div><p class="df-cli">Rifacimento bagno · Mario Rossi</p>'
  '<div class="df-righe"><span>Rimozione del vecchio rivestimento</span><b>380,00 €</b><span>Piastrelle gres 60×60 · 12 m²</span><b>384,00 €</b>'
  '<span>Posa piastrelle · 12 m²</span><b>540,00 €</b><span>Smontaggio e rimontaggio sanitari</span><b>220,00 €</b><span>Smaltimento macerie</span><b>120,00 €</b></div>'
  '<div class="df-tot"><span>Imponibile</span><b>1.644,00 €</b><span>IVA 10%</span><b>164,40 €</b><span class="t">Totale</span><b class="t">1.808,40 €</b></div></div>', "#5a3a24")

SCENA_PRO = banco(
  [tu("Leggi questo contratto e dimmi cosa rischia il mio cliente<br>" + file_("Contratto.pdf")),
   jk("Ho letto tutte le <b>38 pagine</b>. Due punti da guardare: il rinnovo automatico e la penale."),
   tu("Scrivi una proposta di modifica"), jk("Ecco la bozza, da controllare.<br>" + file_("Proposta_modifiche.docx", "DOC"))],
  '<div class="doc-f"><div class="df-testa"><b>Contratto di fornitura</b></div><p class="df-cli">38 pagine · 2 punti da guardare</p>'
  '<div class="ct-art"><b>Art. 7 · Durata</b><p>Il contratto <mark>si rinnova per 24 mesi</mark> salvo disdetta da inviare almeno <mark>180 giorni prima</mark> della scadenza.</p>'
  '<span class="ct-nota">Preavviso molto lungo. Proposta: rinnovo di 12 mesi, disdetta a 60 giorni.</span></div>'
  '<div class="ct-art"><b>Art. 12 · Penali</b><p>Per ogni giorno di ritardo è dovuta una penale <mark>del 2%, senza limite massimo</mark>.</p>'
  '<span class="ct-nota">Manca un tetto. Proposta: massimo il 10% del valore dell\'ordine.</span></div></div>', "#24345c",
  "Esempio dimostrativo: il contratto è inventato. Jack può sbagliare: controlla sempre.")

SCENA_STU = banco(
  [tu("Interrogami sulla crisi del 1929"),
   jk("Domanda 3 di 10. Cosa successe il 24 ottobre?"),
   tu("Il giovedì nero: crollò la Borsa di Wall Street", voce=True),
   jk("<b>Giusto.</b> Aggiungi perché: speculazione e credito facile. Andiamo avanti?")],
  '<div class="sk-pila"><div class="sk-carta"><small>Storia · Scheda 4 di 10</small><h3>Perché il crollo della Borsa diventò una crisi mondiale?</h3>'
  '<p>Le banche americane richiamarono i prestiti fatti all\'Europa, il commercio si fermò e la crisi passò da un paese all\'altro.</p>'
  '<div class="sk-barra">' + '<i class="si"></i><i class="no"></i><i class="si"></i>' + '<i></i>' * 7 + '</div></div></div>', "#3c2f63", "Esempio dimostrativo. Jack prepara le schede dai tuoi appunti.")

_piatti = [("Margherita", "6,00 €", "Tomato, mozzarella, basil", "Tomaten, Mozzarella, Basilikum"),
           ("Diavola", "7,50 €", "Tomato, mozzarella, spicy salami", "Tomaten, Mozzarella, scharfe Salami"),
           ("Ortolana", "8,00 €", "Tomato, mozzarella, grilled vegetables", "Tomaten, Mozzarella, gegrilltes Gemüse"),
           ("Tiramisù", "5,00 €", "Coffee and mascarpone dessert", "Dessert mit Kaffee und Mascarpone")]
SCENA_ATT = banco(
  [tu("Traduci il menu in inglese e tedesco, pronto da stampare"),
   jk("Pronto, con i nomi dei piatti lasciati in italiano.<br>" + file_("Menu_3_lingue.pdf")),
   tu("E ricordami lunedì di ordinare la farina", voce=True), jk("Va bene: lunedì alle 9 ti avviso.")],
  '<div class="mn-foglio"><h3>Da Gino</h3><div class="mn-lingue">Italiano · English · Deutsch</div>'
  + ''.join(f'<div class="mn-piatto"><b>{a}</b><span>{b}</span><small translate="no">{c}<br>{d}</small></div>' for a, b, c, d in _piatti) + '</div>', "#5c2f22")

SCENA_SIC = banco(
  [tu("Metti in ordine la cartella Fatture sul PC"),
   jk("Ci sono 48 file. Li divido per anno e per cliente. Prima ti chiedo il permesso."),
   tu("Ok, vai"), jk("Fatto. Non ho cancellato niente, e se vuoi torno indietro.")],
  '<div class="sc-permesso"><div class="code-consenso" aria-hidden="true"><div class="cs-testa"><span>Jack vuole usare mouse e tastiera di <b>PC1</b></span></div>'
  '<div class="cs-nota">Sul PC compare una cornice colorata coi passaggi. Lo fermi quando vuoi: «Ferma Jack» o Esc sul PC, oppure lo Stop qui.</div>'
  '<div class="cs-azioni"><span class="cs-si">Consenti</span><span>Sempre in questa chat</span><span>No</span></div></div>'
  '<div class="code-consenso" aria-hidden="true"><div class="cs-testa"><span>Jack vuole mandare un messaggio a <b>Mario Rossi</b></span></div>'
  '<div class="cs-comando">Buongiorno, le mando il preventivo del bagno.</div>'
  '<div class="cs-azioni"><span class="cs-si">Manda</span><span>No</span></div></div></div>', "#1f4a3a", "Esempio dimostrativo. Le richieste di permesso sono quelle vere dell\'app.")

# ═════════════ SICUREZZA ═════════════
sic = testata("Sicurezza e privacy", "Jack lavora per te.", "Comandi sempre tu.",
  "Jack usa il tuo computer, legge la tua posta, prepara le tue fatture. Qui c'è come lo fa, e cosa non fa senza di te.", azioni=False)
sic += SCENA_SIC
sic += sezione("Sul tuo computer", "Il PC resta tuo.", "", "Jack Code e «Usa il PC» funzionano solo sui computer che colleghi tu, e solo come decidi tu.", griglia(
  ("Lo colleghi tu, lì davanti", "La prima volta che colleghi un computer, Jack te lo chiede su quel computer: rispondi «Sì» lì davanti. Nessuno si collega al tuo PC senza di te."),
  ("Solo la cartella che scegli", "Jack legge e modifica i file solo nella cartella che scegli per ogni sessione. Per i file con password o fuori dalla cartella ti chiede il permesso."),
  ("Decidi tu quanto fa da solo", "Scegli la modalità: da Manuale, dove ti chiede ogni passo, ad Auto. I comandi pericolosi li vedi sempre in rosso."),
  ("Si torna indietro", "Prima di ogni modifica il tuo computer tiene una copia del file, per rimetterlo com'era. E la tua cartella utente non la cancella mai."),
  ("Lo vedi e lo fermi", "Quando Jack usa schermo, mouse e tastiera, sul PC compare una cornice colorata coi passaggi. Lo fermi quando vuoi: «Ferma Jack», Esc, oppure Stop."),
  ("Scolleghi con un tocco", "«Scollega questo PC» toglie il collegamento e l'avvio automatico: il computer non si ricollega finché non lo chiedi tu.")), id_="computer")
sic += sezione("Il tuo account", "Protetto come una banca.", "Senza complicarti la vita.", None, griglia(
  ("Password mai in chiaro", "La tua password non la conosce nessuno: Jack ne tiene solo un'impronta che non si può decifrare. Lo stesso per il PIN."),
  ("Verifica in due passaggi", "Accendila in Impostazioni › Privacy e sicurezza: per entrare serve anche il codice dell'app di autenticazione."),
  ("Un codice per le cose importanti", "Per cambiare password o email, scegliere un PIN nuovo o eliminare l'account ti arriva un codice per email."),
  ("Accessi nuovi? Lo sai subito", "Se qualcuno entra da un dispositivo nuovo ti arriva un'email. Con «Esci da tutti gli altri dispositivi» stacchi anche i PC collegati."),
  ("Chat col PIN", "Le chat e i progetti protetti dal PIN non li vede nessuno, nemmeno Jack quando cerca tra le tue conversazioni."),
  ("Tentativi a vuoto, fermati", "Dopo 5 PIN o codici sbagliati Jack fa aspettare, ogni volta un po' di più. Le comunicazioni sono sempre cifrate.")), id_="account")
sic += sezione("I tuoi dati", "Li vedi, li porti via, li cancelli.", "", None, griglia(
  ("La memoria la decidi tu", "In Impostazioni › Memoria vedi tutto quello che Jack ricorda di te: lo correggi, lo cancelli, o spegni la memoria."),
  ("Scarica tutto", "Da Privacy e sicurezza, «Scarica i miei dati»: in un file hai chat, promemoria, app collegate e piano. Se vuoi, anche una copia ogni settimana per email."),
  ("Cancelli davvero", "Cancelli una chat e spariscono anche i suoi file. Elimini l'account e si cancella subito tutto: resta solo la prova degli acquisti, che la legge chiede di tenere."),
  ("File privati", "Gli allegati stanno in un archivio privato: si aprono solo dal tuo account, con collegamenti che scadono dopo un'ora."),
  ("La carta la vede solo Stripe", "I pagamenti passano dalle pagine sicure di Stripe. Jack non vede mai i dati completi della tua carta."),
  ("Niente indirizzo IP in chiaro", "Nel database di Jack il tuo indirizzo IP non c'è: c'è solo un'impronta da cui non si risale a te.")), id_="dati")
sic += sezione("App collegate e Team", "La tua posta non diventa allenamento.", "", None, griglia(
  ("Un permesso, non la password", "Quando colleghi posta, Drive o calendario approvi i permessi sulla pagina del servizio. Jack riceve un'autorizzazione, la tiene cifrata e «Scollega» la cancella."),
  ("Mai per addestrare", "Quello che Jack legge dalle app collegate e i dati del Team vanno solo a servizi di IA che non li conservano e non li usano per addestrare modelli."),
  ("Meglio fermarsi", "Se in quel momento nessuno di quei servizi risponde, Jack non risponde, piuttosto che usarne un altro.")), id_="app")
sic += sezione("Domande", "Domande sulla sicurezza", "", None, domande(
  ("Le mie chat servono ad addestrare l'IA?", "Le chat con la posta, i file e il calendario collegati, e tutto il Team, no: mai. Per le altre chat Jack usa diversi servizi di intelligenza artificiale; alcuni, nei loro livelli gratuiti, possono usare le richieste per migliorare i loro modelli. È scritto nella <a href=\"/privacy\">Privacy</a>."),
  ("Dove sono i miei dati?", "Il server di Jack è in Europa, a Francoforte. I fornitori che usa e i paesi dove hanno sede sono tutti elencati nella <a href=\"/privacy\">Privacy</a>, con le garanzie del GDPR."),
  ("Jack può fare cose sul mio PC quando non ci sono?", "Solo se glielo chiedi tu, solo sui PC che hai collegato tu, e solo come permette la modalità che hai scelto. Quando qualcuno guarda lo schermo del PC da un altro dispositivo, l'icona di Jack vicino all'orologio ha un punto rosso."),
  ("Jack può mandare messaggi a nome mio?", "Prepara il messaggio, ma prima di mandarlo ti chiede l'OK. Per le mail a più persone vedi l'elenco e confermi una volta sola."),
  ("Jack può sbagliare?", "Sì: è un'intelligenza artificiale. Sotto ogni risposta vedi cosa ha fatto davvero, e per le cose importanti (soldi, salute, legge) controlla sempre.")))

# ═════════════ AIUTO ═════════════
aiu = testata("Aiuto", "Come si fa?", "Le risposte veloci.", "Le cose che ci chiedono più spesso, passo per passo. Non trovi la tua? Chiedila a Jack: in Impostazioni › Assistenza ti risponde subito.", azioni=False)
aiu += '<nav class="indice-aiuto entra" aria-label="Argomenti"><a href="#inizia">Iniziare</a><a href="#pc">Il tuo computer</a><a href="#ogni-giorno">Ogni giorno</a><a href="#app">App collegate</a><a href="#piano">Piano e pagamenti</a><a href="#account">Account e privacy</a><a href="#team">Jack Team</a></nav>\n'
aiu += sezione("", "Iniziare", "", None, domande(
  ("Come comincio?", "Tocca <a href=\"/?modo=registrati\">Prova Jack</a> ed entra con l'email, con Google o con Apple. È gratis, e per i primi 7 giorni hai Plus in regalo, senza carta."),
  ("Come installo Jack come app?", "Vai su <a href=\"/scarica\">Scarica</a>: la pagina riconosce il tuo dispositivo. Ci sono le app per Windows, Mac e Android. Su iPhone apri Jack in Safari, tocca Condividi e poi «Aggiungi alla schermata Home». Le app si aggiornano da sole."),
  ("Come parlo con Jack a voce?", "Tocca il microfono nella casella per dettare, oppure il tasto della voce per una conversazione vera. Le 8 voci le provi e le scegli in Impostazioni › Voce."),
  ("In che lingua parla?", "In 50 lingue. Cambi la lingua dell'app in Impostazioni › Personalizzazione › «Lingua dell'app»; Jack risponde nella lingua in cui gli scrivi.")), id_="inizia")
aiu += sezione("", "Il tuo computer", "", None, domande(
  ("Come collego il PC?", "Da Plus in su. Installa Jack per Windows o per Mac da <a href=\"/scarica\">Scarica</a> ed entra col tuo account: il computer si collega da solo. La prima volta Jack ti chiede conferma su quel computer: rispondi «Sì»."),
  ("Come fermo Jack mentre usa il PC?", "Sul PC premi Esc o tocca «Ferma Jack» nella cornice colorata. Dal telefono tocca Stop."),
  ("Come scollego un computer?", "Sul computer collegato usa «Scollega questo PC»: toglie il collegamento e l'avvio automatico, e il PC non si ricollega finché non lo chiedi tu."),
  ("Posso accendere il PC da lontano?", "Sì, se è un computer fisso collegato col cavo di rete e in casa c'è un altro tuo PC acceso: scrivi «accendi il PC»."),
  ("Cosa scelgo tra Manuale e Auto?", "In Manuale Jack ti chiede il permesso per ogni passo; in Auto lo chiede solo quando serve. I comandi pericolosi li vedi sempre in rosso. Al computer cambi modalità anche con Maiusc+Tab.")), id_="pc")
aiu += sezione("", "Ogni giorno", "", None, domande(
  ("Come mi faccio chiamare da Jack?", "Scrivi o di' «chiamami domani alle 7». All'ora giusta il telefono squilla come una chiamata: rispondi e Jack te lo dice a voce. Servono le notifiche accese; con l'app Android squilla anche a telefono bloccato."),
  ("Come faccio un PDF, un Word o un Excel?", "Chiedilo: «fammi un PDF con la lettera per il condominio» o «un Excel delle spese del mese». Sotto la risposta trovi il pulsante per scaricarlo."),
  ("Come registro una riunione o una lezione?", "Nel «+» tocca «Registra una riunione»: Jack ascolta e poi ti dà riassunto, decisioni e cose da fare."),
  ("Come cancello quello che Jack ricorda?", "In Impostazioni › Memoria vedi i ricordi divisi per argomento: li correggi, li cancelli uno a uno, o spegni la memoria."),
  ("Come faccio le foto?", "Scrivi «fammi una foto di…»: Jack la crea, gratis, fino al numero al giorno del tuo piano.<!--TOP--><span> Da Plus in su, le foto top col modello migliore usano l'uso del piano.</span><!--/TOP-->")), id_="ogni-giorno")
aiu += sezione("", "App collegate", "", None, domande(
  ("Come collego posta, Drive o calendario?", "In Impostazioni › Connettori scegli l'app e approvi i permessi sulla sua pagina. Puoi collegare anche più account."),
  ("Jack cambia cose nelle mie app da solo?", "No: prima di cambiare, mandare o cancellare qualcosa ti chiede sempre l'OK."),
  ("Come scollego un'app?", "In Impostazioni › Connettori tocca «Scollega»: l'autorizzazione si cancella. Puoi ritirarla anche dalle impostazioni del servizio.")), id_="app")
aiu += sezione("", "Piano e pagamenti", "", None, domande(
  ("Come cambio o disdico il piano?", "In Impostazioni › Piano. Se sali, il nuovo piano parte subito e paghi solo la differenza; se scendi, cambia dal rinnovo. Se disdici, il piano resta fino alla fine del periodo pagato."),
  ("Cos'è l'uso extra?", "Quando finisci l'uso del piano puoi prenderne dell'altro, da 5 €. Non scade e si usa solo quando il piano è finito. In Impostazioni › Piano puoi anche accendere la ricarica automatica."),
  ("Posso avere un rimborso?", "Entro 14 giorni dall'acquisto puoi recedere e avere indietro la parte non usata. Tutti i dettagli sono nelle <a href=\"/vendita\">Condizioni di vendita</a>."),
  ("Dove vedo quanto uso mi resta?", "In Impostazioni › Piano: c'è il limite di poche ore, che si ricarica in 6 ore, e quello della settimana, che riparte lunedì.")), id_="piano")
aiu += sezione("", "Account e privacy", "", None, domande(
  ("Come accendo la verifica in due passaggi?", "In Impostazioni › Privacy e sicurezza. Ti serve un'app di autenticazione sul telefono."),
  ("Come proteggo una chat col PIN?", "In Impostazioni › Privacy e sicurezza scegli il PIN per chat e progetti. Le chat protette non le vede nessuno."),
  ("Come scarico i miei dati?", "In Impostazioni › Privacy e sicurezza tocca «Scarica i miei dati»: chat, promemoria, app collegate e piano in un file."),
  ("Come elimino l'account?", "In Impostazioni › Account, «Elimina l'account». Ti arriva un codice per email per conferma, e poi si cancella subito tutto.")), id_="account")
aiu += sezione("", "Jack Team", "", None, domande(
  ("Come creo un Team?", "Da Impostazioni › Team tocca «Crea un Team» e di' a Jack che lavoro fate: prepara le schede giuste per il vostro settore. Ci sono 14 giorni di prova gratis, senza carta."),
  ("Come invito le persone?", "Da Team › Persone scrivi la loro email. L'invito lo vede solo chi entra con quell'indirizzo, e lo accetta con un tocco. Niente link da girare."),
  ("Chi entra nel Team deve pagare?", "No. Si fa un account Jack gratis e accetta l'invito: finché è nel Team ha Jack con le funzioni di Plus."),
  ("Cosa succede se disdico il Team?", "Funziona fino alla fine del periodo pagato. Poi avete 30 giorni per esportare tutto; dopo resta solo in lettura. Vedi anche <a href=\"/scopri/team\">la pagina del Team</a>.")), id_="team")

# ═════════════ NOVITÀ ═════════════
_storico = _json.load(open(D + 'storico.json', encoding='utf-8'))
_VIA = ("Gestione", "più solid", "Più solid", "Piccole cose", "Più fluido", "Più veloce", "più pulit", "Più pulit", "rifinit", "Rifinit",
        "Torna", "(in arrivo)", "si prepara", "Interfaccia", "Menu", "Icone", "icone", "logo", "Logo", "faccia nuova", "grafica nuova",
        "Novità una volta", "più precis", "più ordinat", "Più comodo", "più comoda", "più chiaro", "Messaggi", "più leggibile", "Più pulita",
        "rifatt", "Rifatt", "Il cielo", "Un cielo", "tutto nuovo", "pagina pulita", "Impostazioni", "in ordine", "a schede", "si muove",
        "senza intoppi", "e finisce", "Ricerche più", "Il «+»", "sigla", "Progetti", "Controlla il suo lavoro", "Editor", "editor", "pannello",
        "Chat più", "Risposte più", "senza giri", "Account più", "più affidabile", "Jack, più", "Jack sul PC: più", "anche nelle ore",
        "Abbonati senza", "Fatture del Team più", "Il Piano", "piano con le spunte", "Cosa c'è in più", "Foto per ogni piano", "Foto e video per ogni piano",
        "Il tuo uso", "I crediti", "Crediti extra", "Jack Team tra gli", "Prezzi nella", "Jack Code è un'app", "Jack Code, dal", "Il pagamento del Team")
_visti = set()
_nov = []
for v in _storico:
    if any(p in v["titolo"] for p in _VIA) or v["titolo"] in _visti or len(v["testo"]) > 260: continue
    if any(n in v["testo"] for n in ("Claude", "Gemini", "GPT", "Grok", "Mistral", "OpenRouter")): continue
    _visti.add(v["titolo"]); _nov.append(v)
_MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
def _giorno(d):
    a, m, g = d.split("-"); return f"{int(g)} {_MESI[int(m) - 1]} {a}"
_per_giorno = {}
for v in _nov: _per_giorno.setdefault(v["data"], []).append(v)
nov = testata("Novità", "Jack cresce ogni giorno.", "Ecco cosa c'è di nuovo.",
  "Le cose nuove che puoi usare, dalla più recente. Nell'app te le mostra Jack stesso, una volta sola, con un piccolo giro.", azioni=False)
_lista = ''
for data, voci in _per_giorno.items():
    _lista += f'<div class="nov-giorno entra"><time datetime="{data}">{_giorno(data)}</time><div class="nov-voci">'
    _lista += ''.join(f'<article class="nov-voce"><h3>{_html.escape(v["titolo"])}</h3><p>{_html.escape(v["testo"])}</p></article>' for v in voci)
    _lista += '</div></div>'
nov += f'<section class="sezione novita-lista">{_lista}</section>\n\n'

# ═════════════ PER MESTIERE ═════════════
def per(occhiello, titolo, scuro, testo, esempi, schede, team, domande_=(), scena=""):
    s = testata(occhiello, titolo, scuro, testo, secondo=("Vedi i piani", "/scopri/piani"))
    s += scena
    s += sezione("Prova a chiedergli", "Glielo dici come lo diresti a un collega.", "", None, chiedi(*esempi))
    s += sezione("Cosa fa per te", "Il lavoro noioso lo fa Jack.", "", None, griglia(*schede))
    if team:
        s += sezione("Con Jack Team", team[0], "", team[1], '<div class="chip-griglia">' + ''.join(f'<span>{c}</span>' for c in team[2]) + '</div>',
                     seguito=("Scopri Jack Team", "/scopri/team"))
    if domande_: s += sezione("Domande", "Domande frequenti", "", None, domande(*domande_))
    return s

art = per("Per artigiani", "Tu in cantiere.", "Jack in ufficio.",
  "Idraulici, elettricisti, muratori, imbianchini: preventivi dal furgone, clienti e scadenze in ordine, e le carte della sera le fa Jack. Gli parli anche mentre guidi.",
  ["Fammi il preventivo per il bagno di Rossi: demolizione, impianto e sanitari", "Scrivi al signor Bianchi che arrivo alle 15", "Ricordami venerdì alle 8 di passare dal fornitore",
   "Leggi questa foto della targhetta della caldaia e dimmi il modello", "Trova il prezzo più basso di questo miscelatore", "Chiamami domani alle 6:30"],
  [("Preventivi a voce", "Glielo detti in macchina e Jack lo prepara in PDF o Word, pronto da mandare. Con il tuo PC collegato usa anche i tuoi modelli."),
   ("Legge le foto", "Targhette, contatori, schemi elettrici, scontrini: fai una foto e Jack la legge per te."),
   ("Messaggi ai clienti", "Scrive per email o su WhatsApp, e manda solo dopo il tuo OK."),
   ("Promemoria che squillano", "«Chiamami alle 6:30»: all'ora giusta il telefono squilla e Jack ti dice cosa c'è da fare."),
   ("In macchina, solo voce", "Con la modalità guida parli e basta, e «portami a…» apre il navigatore."),
   ("Cerca per te", "Prezzi, schede tecniche, normative: Jack cerca sul web e ti dà la risposta con le fonti.")],
  ("Per la tua ditta, tutto in un posto.", "Con Jack Team preventivi e fatture escono dai tuoi listini, e i tuoi ragazzi scrivono a Jack dal cantiere.",
   ["Fattura elettronica", "Preventivi accettati online", "Rapportini con firma", "Cantieri", "SAL e computo", "Magazzino", "Listino", "Agenda", "Solleciti"]),
  [("Funziona anche senza computer?", "Sì: preventivi, PDF, promemoria e messaggi li fa tutto dal telefono. Il computer serve solo se vuoi che Jack lavori sui tuoi file o nei tuoi programmi."),
   ("Mi fa anche la fattura elettronica?", "Con Jack Team sì: prepara il file XML pronto da caricare nel tuo programma o da girare al commercialista. Controlla sempre prima di mandare.")], scena=SCENA_ART)

pro_ = per("Per professionisti", "Meno carte.", "Più tempo per i clienti.",
  "Avvocati, commercialisti, geometri, consulenti: Jack legge i documenti lunghi, prepara le bozze, tiene d'occhio le scadenze. Tu controlli e decidi.",
  ["Riassumi questo contratto e dimmi le clausole a rischio", "Confronta queste due versioni e dimmi cosa è cambiato", "Prepara la lettera di sollecito per il cliente Verdi",
   "Ogni lunedì alle 8 mandami le scadenze della settimana", "Cerca nella posta l'ultima mail del notaio", "Fammi un Excel con le ore lavorate per cliente"],
  [("Documenti lunghi, in un colpo", "PDF di decine di pagine, contratti, perizie: Jack li legge tutti e ti dice cosa conta. Con Pro e Max ancora più lunghi."),
   ("Ragionamento profondo", "Per le domande difficili Jack pensa a fondo prima di rispondere, col modello più potente."),
   ("Posta e calendario", "Collega la posta e il calendario: Jack cerca, riassume e prepara le risposte. Manda solo dopo il tuo OK."),
   ("Riunioni senza appunti", "Registra la riunione: Jack ti dà riassunto, decisioni e cose da fare."),
   ("Lavori a orario", "«Ogni mattina alle 8 preparami…»: lo trovi pronto, senza chiederlo ogni volta."),
   ("Sul tuo PC", "Con Jack Code lavora nei tuoi file: rinomina, ordina, compila, confronta. Solo nella cartella che scegli tu.")],
  ("Per lo studio, tutto in un posto.", "Con Jack Team fatture con le casse previdenziali, clienti, scadenze e una chat per tutto lo studio.",
   ["Inarcassa", "Cassa forense", "Cassa geometri", "Ritenuta d'acconto", "Regime forfettario", "Clienti", "Scadenze", "Agenda", "Resoconto del mese"]),
  [("I dati dei miei clienti sono al sicuro?", "Quello che Jack legge da posta e file collegati, e i dati del Team, vanno solo a servizi che non li conservano e non li usano per addestrare. Leggi la pagina <a href=\"/scopri/sicurezza\">Sicurezza</a>."),
   ("Jack sostituisce il mio lavoro?", "No. Prepara bozze e conti, ma può sbagliare: controlla sempre, e le scelte restano tue.")], scena=SCENA_PRO)

stu = per("Per studenti", "Ti spiega finché non capisci.", "Poi ti interroga.",
  "Appunti dalla lezione, schede per ripassare, interrogazioni prima dell'esame. Jack ti aiuta a capire, non a copiare.",
  ["Fammi le schede di questi appunti e poi interrogami", "Spiegami gli integrali come se avessi 12 anni", "Registra la lezione e fammi il riassunto",
   "Fammi 10 domande sul capitolo 3", "Correggi il mio tema e spiegami gli errori", "Traduci questo articolo e fammene un riassunto"],
  [("Appunti dalla lezione", "Registra la lezione o fai una foto alla lavagna: Jack ti dà appunti in ordine e un riassunto."),
   ("Schede e interrogazioni", "«Fammi le schede di questi appunti», poi «interrogami»: ti fa le domande e ti dice dove sbagli."),
   ("Spiega come vuoi tu", "Più semplice, con un esempio, passo per passo: chiedi finché non è chiaro."),
   ("Lingue", "Jack parla 50 lingue: traduce, corregge, e ti fa fare conversazione a voce."),
   ("Presentazioni", "«Fammi un PowerPoint su…»: te lo prepara e lo scarichi."),
   ("Gratis per iniziare", "Gratis basta per studiare tutti i giorni. E i primi 7 giorni hai Plus in regalo.")],
  None,
  [("Da che età si può usare?", "Da 14 anni. Per comprare un piano servono 18 anni, oppure il permesso di un genitore."),
   ("Jack fa i compiti al posto mio?", "Può, ma non ti conviene: all'esame ci sei tu. Usalo per capire, ripassare e farti interrogare.")], scena=SCENA_STU)

att = per("Per negozi e ristoranti", "Il locale gira.", "Tu respiri.",
  "Pizzerie, bar, ristoranti, negozi: post per i social con le foto, risposte alle recensioni, turni, menu in tutte le lingue. Mentre tu stai coi clienti.",
  ["Scrivi il post per la pizza del giorno e fammi la foto", "Rispondi gentilmente a questa recensione", "Fai i turni della settimana per 5 persone",
   "Traduci il menu in inglese e tedesco", "Fammi il sito della pizzeria col menu", "Ricordami lunedì di ordinare la farina"],
  [("Social senza fatica", "Testi per i post, e le foto per accompagnarli.<!--TOP--><span> Da Plus in su, le foto top col modello migliore.</span><!--/TOP-->"),
   ("Recensioni e clienti", "Jack prepara risposte gentili alle recensioni e ai messaggi, tu le controlli e le mandi."),
   ("Un sito in un minuto", "«Fammi il sito col menu e gli orari»: Jack lo crea e ti dà un link che apre chiunque. Lo cambi quando vuoi, a parole."),
   ("Turisti? Nessun problema", "Menu tradotti, e con l'Interprete parli con chiunque: metti il telefono sul tavolo e Jack traduce a voce."),
   ("Conti e ordini", "Un Excel delle spese del mese, la lista degli ordini, il confronto tra fornitori."),
   ("Ti avvisa lui", "Promemoria e chiamate all'ora giusta: ordini, scadenze, pagamenti.")],
  ("Per tutto lo staff.", "Con Jack Team turni, prenotazioni, menu e HACCP stanno in un posto, e ognuno scrive a Jack dal suo telefono.",
   ["Turni", "Prenotazioni", "Menu", "HACCP", "Magazzino", "Fornitori", "Scadenze", "Fatture", "Resoconto del mese"]),
  [("Le foto per i social sono vere foto del mio locale?", "No: sono immagini create dall'IA, belle per i post. Per mostrare il tuo locale usa le tue foto: Jack le può anche ritoccare.")], scena=SCENA_ATT)

# Il video vero: compare sulla pagina iniziale, sotto le scene ricostruite, solo quando c'e' il file
# static/sito-img/jack-dal-vero.mp4 (con la copertina jack-dal-vero.webp). Poi si rigenera il sito.
if _os.path.exists('static/sito-img/jack-dal-vero.mp4'):
    _copertina = ' poster="/static/sito-img/jack-dal-vero.webp"' if _os.path.exists('static/sito-img/jack-dal-vero.webp') else ''
    _video = sezione("Dal vero", "Niente scene ricostruite.", "Jack, al lavoro davvero.", "Registrato così com'è: una richiesta dal telefono, e il computer che la fa.",
      f'<div class="video-vero"><video src="/static/sito-img/jack-dal-vero.mp4" controls playsinline preload="none"{_copertina}></video></div>', id_="dal-vero")
    _i = home.rfind('<section', 0, home.index('Cosa sa fare'))  # subito prima di «Cosa sa fare»
    home = home[:_i] + _video + home[_i:]

NUOVE = {
  'sito-sicurezza.html': pagina("Sicurezza e privacy · Jack", "Come Jack protegge il tuo computer, il tuo account e i tuoi dati. E cosa non fa mai senza di te.", "sicurezza", sic),
  'sito-aiuto.html': pagina("Aiuto · Jack", "Le risposte veloci su Jack: iniziare, collegare il PC, promemoria, piani, privacy e Jack Team.", "aiuto", aiu),
  'sito-novita.html': pagina("Novità · Jack", "Tutte le cose nuove di Jack, dalla più recente.", "novita", nov),
  'sito-artigiani.html': pagina("Jack per artigiani", "Preventivi dal furgone, clienti e scadenze in ordine, fatture elettroniche col Team. Jack per idraulici, elettricisti e artigiani.", "per", art),
  'sito-professionisti.html': pagina("Jack per professionisti", "Documenti lunghi, bozze, posta e scadenze. Jack per avvocati, commercialisti, geometri e consulenti.", "per", pro_),
  'sito-studenti.html': pagina("Jack per studenti", "Appunti dalla lezione, schede, interrogazioni e lingue. Jack ti spiega finché non capisci.", "per", stu),
  'sito-attivita.html': pagina("Jack per negozi e ristoranti", "Post e foto per i social, recensioni, turni, menu tradotti e un sito in un minuto. Jack per negozi e ristoranti.", "per", att),
}
