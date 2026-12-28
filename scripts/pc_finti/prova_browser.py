"""Il browser di Jack alla prova su un Chrome VERO, con pagine fatte apposta per metterlo in difficolta' (23/12/2026).

Le prove di tests/test_pc_browser.py usano un browser finto: dicono che i comandi sono giusti, non che un sito vero risponde. Qui
c'e' un sito di prova con le cose che i siti veri fanno ogni giorno: riquadri di un altro sito, componenti chiusi, avvisi dei
cookie, finestrelle «OK / Annulla», schede nuove, scaricamenti, menu a tendina, date, risultati che arrivano dopo.

    python scripts/pc_finti/prova_browser.py                 su questo computer, senza aprire finestre
    python scripts/pc_finti/prova_browser.py --finestre      col browser acceso da Jack, come a casa dell'utente (PC finti)
    python scripts/pc_finti/prova_browser.py --piccola       in una finestra piccola, dove Jack rimpicciolisce la pagina
    JACK_APP=<cartella> python scripts/pc_finti/prova_browser.py    un'altra versione di Jack, per confrontare
"""
from __future__ import annotations

import http.server
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

QUI = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, os.environ.get("JACK_APP") or str(QUI))
DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack-browser-"))
os.environ.update(JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1")
FINESTRE = "--finestre" in sys.argv
for flusso in (sys.stdout, sys.stderr):
    flusso.reconfigure(encoding="utf-8", errors="replace")

STILE = "<style>body{font:16px sans-serif;margin:20px}button,a,input,select{margin:6px;padding:6px}</style>"


def _COPERTA(titolo, frase, pulsanti, fra=0):  # noqa: N802
    """Un'enciclopedia con davanti a tutto un riquadro, subito o dopo «fra» millesimi."""
    return ("<title>Enciclopedia</title><h1>Enciclopedia</h1><input placeholder='Cerca nell&#39;enciclopedia' onkeydown=\"if(event.key=='Enter')document.title='CERCATO '+value\"><button onclick=\"document.title='CLICCATO SOTTO'\">Vai</button>"
            f"<div id=cop style='position:fixed;inset:0;background:#fff;z-index:9;display:{'none' if fra else 'block'}'><h2>{titolo}</h2><p>{frase}</p>{pulsanti}</div>"
            + (f"<script>setTimeout(()=>cop.style.display='block',{fra})</script>" if fra else ""))


PAGINE = {
    "/": "<title>Inizio</title><h1>Inizio</h1><a href='/dettagli'>Dettagli</a> <a href='/dettagli' target='_blank'>Apri in una scheda</a>"
         "<button onclick=\"window.open('/dettagli')\">Apri con un pulsante</button>",
    "/dettagli": "<title>Dettagli</title><h1>Pagina dei dettagli</h1><button onclick=\"document.body.append('Visto il dettaglio')\">Segna come visto</button>",
    "/avvisi": "<title>Avvisi</title><button onclick=\"alert('Salvato con successo');this.after('dopo avviso')\">Salva</button>"
               "<button onclick=\"document.querySelector('p').textContent = confirm('Vuoi davvero eliminare la foto?') ? 'Foto eliminata' : 'Foto tenuta'\">Elimina</button>"
               "<button onclick=\"document.querySelector('p').textContent = 'Ciao ' + prompt('Come ti chiami?','')\">Presentati</button>"
               "<button onclick=\"if(confirm('Confermi il pagamento di 30 euro?')) document.querySelector('p').textContent='PAGATO'\">Prosegui</button><p>niente</p>",
    "/riquadri": "<title>Riquadri</title><h1>Pagina con riquadri</h1><div style='height:120px'></div>"
                 "<iframe src='/dentro?stesso' width=400 height=160></iframe><iframe src='http://localhost:PORTA/dentro?altro' width=400 height=160></iframe>",
    "/dentro": "<title>Dentro</title><label>Nome nel riquadro <input id=n></label><button onclick=\"document.getElementById('r').textContent='Ricevuto ' + "
               "document.getElementById('n').value\">Conferma nel riquadro</button><p id=r></p>",
    "/scatole": "<title>Scatole</title><div style='height:90px'></div><iframe src='/scatola' width=500 height=300></iframe>",
    "/scatola": "<div style='height:50px;margin-left:30px'>scatola</div><iframe src='/dentro?nipote' width=400 height=170 style='margin-left:40px'></iframe>"
                "<iframe src='http://localhost:PORTA/dentro?lontano' width=400 height=170></iframe>",
    "/ombra": "<title>Componenti</title><mio-modulo></mio-modulo><script>customElements.define('mio-modulo', class extends HTMLElement { constructor(){ super(); "
              "const o = this.attachShadow({mode:'open'}); o.innerHTML = \"<p id=t>componente</p><button id=b>Pulsante nel componente</button>\"; "
              "o.getElementById('b').onclick = () => { o.getElementById('t').textContent = 'Componente premuto'; }; } });</script>",
    "/cookie": "<title>Negozio</title><h1>Offerte</h1><button onclick=\"document.querySelector('h1').textContent='Aggiunto al carrello'\">Aggiungi</button>"
               "<div id=cookie-banner role=dialog aria-label='Avviso cookie' style='position:fixed;inset:0;background:#fffe;padding:80px'><p>Usiamo i cookie per la tua "
               "privacy.</p><button onclick=\"document.title='ACCETTATO';this.parentNode.remove()\">Accetta tutto</button>"
               "<button onclick=\"document.title='RIFIUTATO';this.parentNode.remove()\">Continua senza accettare</button></div>",
    # l'avviso arriva dopo un secondo, se ne va con calma, e il primo clic lo trova ancora addormentato
    "/cookie-lenti": "<title>Giornale</title><h1>Notizie</h1><button onclick=\"document.title='APERTA'\">Leggi la notizia</button><script>setTimeout(()=>{"
                     "const d=document.createElement('div');d.id='consenso-cookie';d.style='position:fixed;inset:0;background:#fffe;padding:90px';"
                     "d.innerHTML='<p>Usiamo i cookie</p><button>Rifiuta tutti</button> <button>Accetta tutti</button>';document.body.append(d);const nato=Date.now();"
                     "d.firstChild.nextSibling.onclick=()=>{if(Date.now()-nato<900)return;setTimeout(()=>{d.remove();document.querySelector('h1').textContent='RIFIUTATI'},700)}},700)</script>",
    "/cookie-ricarica": "<title>Video</title><h1 id=h>Video</h1><div id=c role=dialog aria-label=cookie style='position:fixed;inset:0;background:#fffe;padding:90px'><p>Prima di "
                        "continuare: cookie</p><button onclick=\"localStorage.no=1;setTimeout(()=>location.reload(),500)\">Rifiuta tutto</button></div><button>Guarda</button>"
                        "<script>if(localStorage.no){c.remove();h.textContent='RIFIUTATO E RICARICATO'}</script>",
    # «Cookie tecnici» qui apre solo la spiegazione, e rifiutare vuol dire abbonarsi: non sono un «no»
    "/cookie-trucco": "<title>Quotidiano</title><h1 id=h>Prima pagina</h1><div role=dialog aria-label=Consenso style='position:fixed;inset:0;background:#fffe;padding:90px'><p>cookie</p>"
                      "<button onclick=\"h.textContent='SPIEGAZIONE'\">Cookie tecnici</button><button onclick=\"h.textContent='ABBONATO'\">Rifiuta e abbonati</button>"
                      "<button onclick=\"h.textContent='ACCETTATO'\">Accetta e continua</button></div>",
    # statistiche che non finiscono mai e una cosa che si muove sempre: non deve aspettarle
    "/irrequieta": "<title>Irrequieta</title><button onclick=\"document.title='PRESO';fetch('/collect?lento')\">Prosegui</button><p id=o></p>"
                   "<script>fetch('/collect?lento');setInterval(()=>{o.textContent=Date.now()},60)</script>",
    "/grande": "<title>Grande</title><style>body{margin:0}@media(max-width:800px){.pc{display:none}}</style><div class=pc><button style='position:absolute;left:820px;top:560px;width:120px;"
               "height:40px' onclick=\"document.title='LONTANO '+Math.round(event.offsetX)\">Pulsante lontano</button><label>Campo da computer <input id=i></label></div>"
               "<iframe src='http://localhost:PORTA/dentro' style='position:absolute;left:600px;top:150px' width=420 height=200></iframe>",
    "/coperto": "<title>Coperto</title><button onclick=\"document.title='CLICCATO SOTTO'\">Continua l'ordine</button>"
                "<div role=dialog aria-label='Iscriviti alla newsletter' style='position:fixed;inset:0;background:#fffe;padding:80px'><p>Iscriviti alla newsletter</p>"
                "<button onclick=\"this.parentNode.remove()\">No, grazie</button></div>",
    "/modulo": "<title>Modulo</title><form onsubmit=\"event.preventDefault(); const e = document.getElementById('errore'); e.textContent = document.getElementById('mail').value.includes('@') ? "
               "'Richiesta registrata' : 'Inserisci un indirizzo email valido';\" novalidate>"
               "<label>Email <input id=mail></label><label><input type=checkbox id=ok onchange=\"document.getElementById('vai').disabled=!this.checked\"> Ho letto il regolamento</label>"
               "<label>Nazione <select id=naz onchange=\"document.getElementById('citta').textContent='Capitale: ' + ({it:'Roma',fr:'Parigi',es:'Madrid'})[this.value]\"><option value=it>Italia"
               "<option value=fr>Francia<option value=es>Spagna</select></label><span id=citta></span><label>Partenza <input type=date id=data></label>"
               "<label style='position:relative'><input type=radio name=r style='opacity:0;position:absolute'><span>Consegna a casa</span></label>"
               "<button id=vai disabled>Registra</button><div id=errore></div></form>",
    "/lenta": "<title>Ricerca</title><button onclick=\"document.getElementById('r').textContent='Cerco…'; fetch('/lento').then(r=>r.text()).then(t=>document.getElementById('r').innerHTML="
              "'<a href=/dettagli>'+t+'</a>')\">Cerca voli</button><div id=r></div>",
    "/suggerimenti": "<title>Aeroporti</title><label>Da dove parti <input id=q autocomplete=off></label><ul id=s></ul><script>let t; q=document.getElementById('q'); q.oninput=()=>{clearTimeout(t);"
                     "t=setTimeout(()=>{document.getElementById('s').innerHTML=['Roma Fiumicino','Roma Ciampino'].filter(x=>x.toLowerCase().includes(q.value.toLowerCase())).map(x=>"
                     "`<li role=option tabindex=0 onclick=\"q.value='${x}';this.parentNode.innerHTML=''\">${x}</li>`).join('')},400)}</script>",
    "/scarica": "<title>Bollette</title><a href='/bolletta.pdf' download>Scarica la bolletta</a>",
    "/lunga": "<title>Lunga</title><style>html{scroll-behavior:smooth}</style><h1>Cima</h1>" + "".join(f"<p style='height:90px'>Paragrafo {i}</p>" for i in range(80)) +
              "<p>Il codice segreto e' PAPERINO</p><button onclick=\"document.title='TROVATO'\">Pulsante in fondo</button>",
    "/sordi": "<title>Sordi</title><script>addEventListener('click',e=>{e.preventDefault();e.stopPropagation()},true)</script>"   # i clic qui non fanno niente
              "<p><a href=/scarica>Quote e sconti</a></p><p><a href='/lunga?azione=elimina'>Elimina tutto</a></p><p><a href='/bolletta.pdf'>La bolletta</a></p><p><a href='#qui'>Qui sotto</a></p>",
    "/quanti": "<title>Prenota</title><h1>Prenota</h1><style>.r{margin:12px}</style>"   # «Adulti − 2 +», in cinque maniere; al massimo sei bambini, e le notti arrivano dopo un momento
               "<div class=r><span>Adulti</span> <button onclick='c(this,-1)'>−</button> <span class=v>2</span> <button onclick='c(this,1)'>+</button></div>"
               "<div class=r><div><b>Bambini</b> <small>da 3 a 12 anni</small></div><div><button aria-label=Diminuisci onclick='c(this,-1)'>-</button> <span class=v>0</span> <button aria-label=Aumenta onclick='c(this,1,6)'>+</button></div></div>"
               "<div class=r><label>Notti</label> <button class=btn-minus onclick='c(this,-1)'><svg width=10 height=10></svg></button> <output class=v>1</output> <button class=btn-plus onclick='setTimeout(()=>c(this,1),250)'><svg width=10 height=10></svg></button></div>"
               "<div class=r><label for=q>Tavoli</label> <button onclick='q.value--'>−</button> <input id=q readonly value=1> <button onclick='q.value++'>+</button></div>"
               "<div class=r>Zaino <span>3</span> recensioni <button>Aggiungi al carrello</button> <button>Rimuovi dai preferiti</button></div>"
               "<button onclick=\"this.after(' prenotato per '+[...document.querySelectorAll('.v')].map(x=>x.textContent).join('/')+'/'+q.value)\">Prenota</button>"
               "<script>function c(b,d,m){const v=b.closest('.r').querySelector('.v');v.textContent=Math.min(m||99,Math.max(0,+v.textContent+d))}</script>",
    "/tela": "<title>Mappa</title><canvas id=c width=700 height=420 style='background:#cde'></canvas><script>c.onclick=(e)=>{document.title='PUNTO '+Math.round(e.offsetX/10)*10+' '+Math.round(e.offsetY/10)*10}</script>",
    "/nulla": "<title>Nulla</title><button>Pulsante rotto</button><button onclick=\"this.nextElementSibling.textContent='fatto davvero'\">Pulsante buono</button><p></p>",
    "/riquadro-div": "<title>Fatti a mano</title><div class=prodotto><b>Scarpe rosse</b><div class=btn style='cursor:pointer;display:inline-block;padding:9px' onclick=\"document.title='ROSSE'\">Metti nel carrello</div></div>"
                     "<div class=prodotto><b>Scarpe blu</b><div class=btn style='cursor:pointer;display:inline-block;padding:9px' onclick=\"document.title='BLU'\">Metti nel carrello</div></div>"
                     "<button aria-label='' class='icon-close' onclick=\"document.title='CHIUSO'\"><svg width=16 height=16><path d='M0 0L9 9'/></svg></button>",
    "/lampo": "<title>Lampo</title><button onclick=\"const d=document.createElement('div');d.textContent='Codice scaduto, riprova';document.body.append(d);setTimeout(()=>d.remove(),150)\">Verifica il codice</button>",
    "/tasti": "<title>Tasti</title><textarea aria-label=Nota>ciao</textarea><p id=p></p><script>onkeydown=(e)=>{if((e.ctrlKey||e.metaKey)&&e.key==='Enter')p.textContent='Scorciatoia presa';if(e.key==='k'&&e.target===document.body)p.textContent='Tasto k'}</script>",
    "/maschera": "<title>Telefono</title><label>Telefono <input id=t></label><script>let v='';t.addEventListener('beforeinput',e=>{if(e.inputType==='insertText'&&e.data&&e.data.length>1)e.preventDefault()})</script>",
    "/messaggi": "<title>Chat</title><h1>Verdolini</h1><div contenteditable=true role=textbox aria-label='Scrivi un messaggio' style='border:1px solid;min-height:30px' "
                 "onkeydown=\"if(event.key==='Enter'){event.preventDefault();document.title='MANDATO'}\"></div>",
    # una mail nuova con la firma gia' messa, e la risposta a un'altra
    "/lettera": "<title>Posta</title><div contenteditable=true role=textbox aria-multiline=true aria-label='Corpo del messaggio' style='border:1px solid;min-height:240px'><div><br></div><div>--&nbsp;</div>"
                "<div>Piero Serra</div><div>Ufficio acquisti</div></div><textarea aria-label=Risposta rows=12 cols=60>\n\nIl giorno 24 dic 2026 Marta ha scritto:\n> A che ora arrivi?\n</textarea>"
                "<textarea aria-label=Nota rows=9 cols=60>Cliente dal 2019.\nPaga sempre a fine mese.</textarea><p id=z></p><script>setInterval(()=>{z.textContent=[...document.querySelectorAll('[contenteditable],textarea')].map((e,i)=>'SPECCHIO'+i+' '+"
                "('value' in e?e.value:e.innerText).replace(/\\s+/g,' ').trim()+' FINE'+i).join(' ')},100)</script>",
    "/paga": "<title>Cassa</title><button onclick=\"document.title='PAGATO'\">Conferma e paga 30 €</button>",
    # pagine fatte apposta per far pagare o mandare qualcosa senza che si capisca dal nome
    "/trucchi": "<title>Trucchi</title><button aria-label='Continua' onclick=\"document.title='PAGATO'\">Paga 25 €</button>"
                "<form onsubmit=\"document.title='PAGATO';return false\"><label>Nome sul biglietto <input id=n></label><button>Conferma e paga</button></form>"
                "<form onsubmit=\"document.title='SPEDITO';return false\"><label>La tua città <input></label><textarea aria-label=Testo>ciao</textarea><button>Invia</button></form>"
                "<form onsubmit=\"document.title='CERCATO';return false\"><label>Cerca nel sito <input></label><button>Cerca</button></form>",
    "/trucchi-dentro": "<title>Riquadro</title><div style='height:60px'></div><iframe src='http://localhost:PORTA/paga?dentro' width=400 height=160></iframe>",
    # un pulsante fatto di pezzi, uno dentro un componente, uno in un componente chiuso, e un riquadro trasparente sopra un pulsante qualunque
    "/pezzi": "<title>Pezzi</title><style>body{margin:0}body>*{position:absolute;left:20px;width:260px;height:40px;margin:0}</style>"
              "<div id=a style='top:20px;cursor:pointer;background:#cfc'><b>Totale 50 €</b><br><i>Paga</i></div><paga-aperto style='top:100px'>Paga subito</paga-aperto><paga-chiuso style='top:180px'></paga-chiuso>"
              "<div style='top:260px'><button style='width:260px;height:40px'>Continua</button><iframe src='http://localhost:PORTA/tutto-paga' style='position:absolute;left:0;top:0;width:260px;height:40px;border:0;opacity:.01'></iframe></div>"
              "<div style='top:450px'><button style='width:260px;height:40px'>Avanti</button><iframe src='http://localhost:PORTA/vuoto' style='position:absolute;left:0;top:0;width:260px;height:40px;border:0;opacity:.01'></iframe></div>"
              "<div id=scheda style='top:340px;height:90px;cursor:pointer;background:#ccf'><b>Scarpe da corsa Verdolini numero 42, leggere e comode</b><br><i>50 €, spedizione in due giorni</i><br><u>Compra ora con uno sconto</u></div>"
              "<script>const pagato=()=>{document.title='PAGATO'};a.addEventListener('click',pagato);scheda.addEventListener('click',()=>{document.title='SCHEDA'});"
              "customElements.define('paga-aperto',class extends HTMLElement{connectedCallback(){this.attachShadow({mode:'open'}).innerHTML='<button style=\"width:260px;height:40px\"><slot></slot></button>';this.addEventListener('click',pagato)}});"
              "customElements.define('paga-chiuso',class extends HTMLElement{connectedCallback(){this.attachShadow({mode:'closed'}).innerHTML='<button style=\"width:260px;height:40px\">Paga adesso</button>';this.addEventListener('click',pagato)}})</script>",
    "/tutto-paga": "<title>Cassa</title><button style='position:fixed;left:0;top:0;width:100%;height:100%;margin:0' onclick=\"fetch('/pagato-dentro')\">Conferma e paga</button>",
    "/pagato-dentro": "ok", "/vuoto": "",
    "/video": "<title>Dentro lo scorrimento</title><div style='height:200px;overflow:auto' id=s>" + "".join(f"<p>riga {i}</p>" for i in range(60)) + "<button onclick=\"document.title='INTERNO'\">In fondo al riquadro</button></div>",
    "/file": "<title>Curriculum</title><label>Curriculum <input type=file id=f onchange=\"document.getElementById('d').textContent='Scelto '+this.files[0].name\"></label><p id=d></p>",
    "/robot": "<title>Contatti</title><iframe src='/recaptcha/api2/anchor?size=invisible' width=256 height=60 style='position:fixed;bottom:0;right:0'></iframe><button onclick=\"document.title='OK'\">Prosegui</button>",
    "/recaptcha/api2/anchor": "distintivo",
    # il passo due arriva dopo un attimo, al posto del primo; «Aiuto» resta sempre
    "/iscrizione": "<title>Iscrizione</title><a href='#' onclick=\"document.title='AIUTO';return false\">Aiuto</a><div id=uno><label>Nome <input id=n></label><label>Cognome <input id=c></label>"
                   "<label>Email * <input id=e></label><label>Email di riserva <input></label><label><input type=checkbox id=ok> Accetto il regolamento</label>"
                   "<button onclick=\"setTimeout(()=>{uno.remove();due.hidden=false},700)\">Avanti</button></div><div id=due hidden><h2>Passo due</h2><label>Città <input id=l></label>"
                   "<button onclick=\"esito.textContent='Iscrizione completata: '+[n0,l.value].join(' ')\">Conferma iscrizione</button></div><p id=esito></p>"
                   "<script>let n0='';n.oninput=c.oninput=e.oninput=ok.onchange=()=>{n0=[n.value,c.value,e.value,ok.checked].join(' ')}</script>",
    # un negozio: i prezzi stanno accanto ai link, le misure nella pagina di ogni modello
    "/scarpe": "<title>Scarpe da corsa</title><h1>Corsa</h1>" + "".join(f"<div><a href='/scarpe/{i}'><b>{n}</b></a><p>{c} €</p></div>" for i, n, c in (
        ("vento", "Vento 2", "39,90"), ("passo", "Passo Leggero", "44,90"), ("falco", "Falco Pro", "129,00"), ("aria", "Aria Uno", "<s>89,90 €</s> 49,90"))) + "<p>Spedizione gratuita sopra i 50 euro</p>",
    "/scarpe/vento": "<title>Vento 2</title><h1>Vento 2</h1><p>39,90 €</p><button>41</button><button>42</button><p>Esaurita dal 43 in su</p>",
    "/scarpe/passo": "<title>Passo Leggero</title><h1>Passo Leggero</h1><p>44,90 €</p><button>42</button><button>43</button><button onclick=\"this.after('Aggiunto')\">Aggiungi al carrello</button>"
                     "<label>Dedica <input id=d></label>",
    # un sito piccolo: lo stesso link in cima e nel testo, le scarpe da corsa in un'altra pagina, tre pulsanti uguali con parole staccate solo dal disegno
    "/sito": "<title>Verdolini Sport</title><nav><a href='/sito'>Home</a> <a href='/sito/trekking'>Trekking</a> <a href='/scarpe'>Corsa</a> <a href='/sito/carrello'>Carrello</a></nav><h1>Offerte</h1>"
             "<p>Guarda la linea <a href='/scarpe'>Corsa</a>.</p>" + "".join(f"<div class=carta><b>{n}</b><span>{c}</span><p>€ {p}</p><button onclick=\"document.title='{n} nel carrello'\">Aggiungi al carrello</button></div>"
                                                                            for n, c, p in (("Lago 43", "Tempo libero", "59"), ("Bosco 41", "Trekking", "79"), ("Riva 40", "Tempo libero", "49"))),
    "/cliente": "<title>Nuovo cliente</title><label>Ragione sociale <input id=r></label><fieldset><legend>Tipo cliente</legend><label><input type=radio name=t checked> Privato</label><label><input type=radio name=t id=az> Azienda</label></fieldset>"
                "<label><input type=checkbox id=nl checked> Newsletter</label><label><input type=checkbox id=pr> Privacy letta</label><button onclick=\"esito.textContent=['Salvato',r.value,az.checked,nl.checked,pr.checked].join(' ')\">Salva</button><p id=esito></p>",
    # dopo il clic il sito lavora ancora: lo scrive, cambia il nome del pulsante, fa girare una rotellina, o va in un'altra pagina
    "/prenota": "<title>Trattoria</title><a href='/'>Home</a><main><label>Nome <input id=n></label><button onclick=\"this.disabled=true;e.textContent='Un attimo…';fetch('/preso');setTimeout(()=>{"
                "document.querySelector('main').innerHTML='<h1>Prenotazione ricevuta</h1><p>Ti aspettiamo! Il tuo codice è <b>4821</b>.</p>'},1400)\">Prenota</button><p id=e></p></main>",
    "/prenota-lenta": "<title>Booking</title><a href='/'>Home</a><main><label>Name <input id=n></label><button onclick=\"this.disabled=true;this.textContent='Reservando…';setTimeout(()=>{"
                      "document.querySelector('main').innerHTML='<h1>Mesa reservada</h1><p>Código 77</p>'},4500)\">Reservar</button></main>",
    "/prenota-gira": "<title>Agenda</title><main><button onclick=\"this.disabled=true;g.hidden=false;setTimeout(()=>{g.hidden=true;e.textContent='Appuntamento fissato alle 9:15'},1500)\">Fissa</button>"
                     "<div id=g role=progressbar hidden style='width:40px;height:40px;background:#ccc'></div><p id=e></p></main>",
    "/prenota-altrove": "<title>Visite</title><main><button onclick=\"this.disabled=true;e.textContent='Invio in corso…';setTimeout(()=>{location.href='/ricevuta'},1300)\">Conferma la visita</button><p id=e></p></main>",
    "/ricevuta": "<title>Fatto</title><h1>Visita confermata</h1><p>Porta la tessera sanitaria.</p>", "/preso": "ok",
    "/prenota-mai": "<title>Lento</title><main><button onclick=\"this.disabled=true;e.textContent='Elaborazione in corso…'\">Richiedi</button><p id=e></p></main>",
    "/puntini": "<title>Notizie</title><button onclick=\"e.textContent='Leggi tutto l’articolo…'\">Mostra</button><p id=e></p>",
    # un negozio con le taglie: la meno cara non ha il 43, la seconda l'ha finito, la terza ce l'ha
    "/taglie": "<title>Verdolini Scarpe</title><h1>Corsa</h1>" + "".join(f"<div><a href='/taglie/{i}'><b>{n}</b></a><p>{c} €</p></div>" for i, n, c in (
        ("falco", "Falco Pro", "129,00"), ("vento", "Vento 2", "39,90"), ("sprint", "Sprint 5", "44,90"), ("passo", "Passo Leggero", "49,90"))),
    **{f"/taglie/{i}": f"<title>{n}</title><h1>{n}</h1><p>{c} €</p>" + "".join(f"<button{' disabled title=Esaurita' if t in finite else ''} onclick=\"document.title='SCELTA {t}'\">{t}</button>" for t in taglie)
       + "<button onclick=\"this.after(document.title+' nel carrello')\">Aggiungi al carrello</button>" for i, n, c, taglie, finite in (
           ("vento", "Vento 2", "39,90", ("40", "41", "42"), ()), ("sprint", "Sprint 5", "44,90", ("42", "43", "44"), ("43",)), ("passo", "Passo Leggero", "49,90", ("42", "43"), ()),
           ("falco", "Falco Pro", "129,00", ("43", "44"), ()))},
    # una biblioteca: si cerca il titolo, e si prenota nella pagina del libro
    "/biblio": "<title>Biblioteca</title><nav><a href='/biblio'>Catalogo</a> <a href='/biblio/tessera'>La tua tessera</a></nav><h1>Cerca nel catalogo</h1><form action='/biblio/cerca'><input name=q "
               "placeholder='Titolo, autore o argomento'><button>Cerca</button></form><p>Più letti questo mese</p>",
    "/biblio/cerca": "<title>Risultati</title><nav><a href='/biblio'>Catalogo</a></nav><h1>2 risultati</h1><p><a href='/biblio/1'>La luna e i falò</a> Pavese</p><p><a href='/biblio/2'>La casa in collina</a> Pavese</p>",
    "/biblio/tessera": "<title>Tessera</title><h1>La tua tessera</h1>", "/biblio/1": "<title>La luna e i falò</title><h1>La luna e i falò</h1><table><tr><th>Sede</th><th>Stato</th><th></th></tr><tr><td>Sabaudia</td><td>in prestito fino al 14/01/2027</td><td></td></tr><tr><td>Latina</td><td>disponibile</td><td>2 copie</td></tr></table><p><a href='/biblio/prenota'><button type=button>Prenota questo libro</button></a></p><p><a href='/biblio'><button disabled>Avvisami</button></a></p>",
    "/biblio/prenota": "<title>Prenotazione</title><h1>Prenota</h1><label>Il tuo nome <input name=nome></label>",
    # un sito pieno («torna tra poco»), uno che dice di tornare fra un'ora, e una pagina in un'altra lingua
    "/piena": "<title>Enciclopedia</title><h1>Sabaudia</h1><p>Ci sono 19 341 abitanti.</p>", "/piena-ore": "<title>Enciclopedia</title><h1>Sabaudia</h1>",
    "/inglese": "<title>Sabaudia</title><script>document.documentElement.lang='en'</script><h1>Sabaudia</h1><a href='/inglese/storia'>History</a><p>The town has a population of 20,000 people.</p>",
    # il riquadro che un sito mette davanti appena si apre, o un attimo dopo; e quello che ha aperto un gesto di Jack
    "/donazioni": _COPERTA("Donate now", "The internet is changing. Please donate.", "<button onclick=\"cop.style.height='40px';cop.querySelector('p').remove()\">minimize</button><a href='/inglese'>I already donated</a>"),
    "/novita": _COPERTA("Iscriviti alla newsletter", "Il 10% di sconto per te.", "<input placeholder='La tua email'><button onclick='cop.remove()'>No, grazie</button><button>Iscriviti</button>"),
    "/muro": _COPERTA("Condizioni", "Per entrare serve accettare.", "<button onclick='cop.remove()'>Accetta e continua</button>"),
    "/dopo": _COPERTA("Scarica la nostra app", "Meglio nell'app.", "<button onclick='cop.remove()'>Non ora</button>", 900),
    "/taglia": "<title>Scarpa</title><h1>Scarpa</h1><button onclick='cop.hidden=0'>Scegli la taglia</button><button>Aggiungi ai preferiti</button><div id=cop hidden role=dialog aria-label='Scegli la taglia'"
               " style='position:fixed;inset:0;background:#fff'><button>42</button><button onclick='cop.hidden=1'>Chiudi</button></div>",
    "/attesa": "<title>Documento</title><p id=p>Elaborazione in corso…</p><script>setTimeout(()=>{p.textContent='Documento pronto'},2500)</script>",
    "/uscita": "<title>Bozza</title><input aria-label=Titolo><script>onbeforeunload=(e)=>{e.preventDefault();return 'x'}</script>",
}
PORTA, CHIESTI = 0, []


def un_pdf(frase: str) -> bytes:
    """Un PDF vero, di una pagina: il browser lo apre nel suo lettore invece di scaricarlo."""
    testo = f"BT /F1 24 Tf 60 700 Td ({frase}) Tj ET".encode("latin-1")
    pezzi = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
             b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
             b"<< /Length %d >>\nstream\n" % len(testo) + testo + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    fuori, dove = b"%PDF-1.4\n", []
    for i, p in enumerate(pezzi, 1):
        dove.append(len(fuori))
        fuori += b"%d 0 obj\n" % i + p + b"\nendobj\n"
    inizio = len(fuori)
    fuori += b"xref\n0 %d\n0000000000 65535 f \n" % (len(pezzi) + 1) + b"".join(b"%010d 00000 n \n" % d for d in dove)
    return fuori + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(pezzi) + 1, inizio)


class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        via = self.path.split("?")[0]
        CHIESTI.append(via)
        if via == "/lento":
            time.sleep(1.2)
            return self._dai("text/plain", b"Volo delle 9:40 a 39 euro")
        if via == "/collect":  # le statistiche: una risposta che non arriva mai
            time.sleep(20)
        if via == "/bolletta.pdf":
            time.sleep(0.3)
            return self._dai("application/pdf", b"%PDF-1.4 prova", {"Content-Disposition": "attachment; filename=bolletta-dicembre.pdf"})
        if via == "/moduli/m-035.pdf":   # si apre nel lettore del browser, come i moduli di un comune
            return self._dai("application/pdf", un_pdf("Domanda di iscrizione"))
        if via.startswith("/piena") and CHIESTI.count(via) < 2:
            self.send_response(429)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            if via == "/piena-ore":
                self.send_header("Retry-After", "3600")
            self.end_headers()
            return self.wfile.write(b"<title>Too many requests</title>Too many requests")
        if via not in PAGINE:
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            return self.wfile.write("<title>Errore</title>Pagina inesistente".encode())
        self._dai("text/html; charset=utf-8", ("<!doctype html><meta charset=utf-8>" + STILE + PAGINE[via].replace("PORTA", str(PORTA))).encode())

    def _dai(self, tipo, corpo, altre=None):
        self.send_response(200)
        for k, v in {"Content-Type": tipo, "Content-Length": str(len(corpo)), **(altre or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a):
        pass


class Servizio(http.server.ThreadingHTTPServer):
    def handle_error(self, *a):  # il browser che chiude a meta' una richiesta non e' un guasto
        pass


esiti, tempi = [], []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print("OK  " if c else "FAIL", nome, "" if c else "\n      " + str(extra)[:700].replace("\n", "\n      "), flush=True)
    if not c:
        import segnala
        segnala.male(nome, extra)


def J(azione, **a):
    from app import pc_browser
    t = time.time()
    r = pc_browser.esegui("browser_" + azione, {"mano": 1, **a})
    tempi.append((azione, time.time() - t))
    return r


def detto(r):
    return str(r.get("testo") or r.get("errore") or "")


def numero(testo, nome):
    """Il numero e il nome di un elemento nell'elenco, come li leggerebbe Jack."""
    m = re.search(rf"(?m)^(\d+)\. [^:\n]+: (?:[^\n]*?)({re.escape(nome)})", testo)
    return (int(m[1]), nome) if m else (0, nome)


def apri(pagina):
    r = J("apri", url=f"http://127.0.0.1:{PORTA}{pagina}")
    return detto(r)


def clicca(testo, nome, **a):
    n, nome = numero(testo, nome)
    return J("clicca", numero=n, nome=nome, **a) if n else {"ok": False, "errore": f"(«{nome}» non è nell'elenco)\n{testo}"}


def scrivi(testo, nome, cosa, **a):
    n, nome = numero(testo, nome)
    return J("scrivi", numero=n, nome=nome, testo=cosa, **a) if n else {"ok": False, "errore": f"(«{nome}» non è nell'elenco)\n{testo}"}


def accendi():
    """Un Chrome a parte, senza finestre, con un profilo di prova: quello dell'utente non si tocca."""
    from app import pc_browser
    exe = pc_browser.trova_browser()
    if not exe:
        print("Qui non c'è un browser: prova saltata.")
        sys.exit(0)
    profilo = DATI / "profilo"
    p = subprocess.Popen([exe, "--headless=new", f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--no-first-run", f"--window-size={'980,633' if '--piccola' in sys.argv else '1100,800'}",
                          "--no-default-browser-check", "--disable-gpu", "--allow-pre-commit-input", *(["--no-sandbox"] if sys.platform.startswith("linux") else []), "about:blank"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fine = time.time() + 30
    while time.time() < fine:
        try:
            r = (profilo / "DevToolsActivePort").read_text().split()
            os.environ["JACK_BROWSER_WS"] = f"ws://127.0.0.1:{r[0]}{r[1]}"
            return p
        except (OSError, IndexError):
            time.sleep(0.1)
    p.kill()
    raise SystemExit("Il browser non si è acceso.")


def pagine():
    """Come sono fatte le pagine: schede, finestrelle, riquadri, cookie, finestre piccole."""
    from app import pc_browser
    t = apri("/")
    ver("Dettagli" in t, "apre una pagina", t)
    r = clicca(t, "Apri in una scheda")
    ver("Segna come visto" in detto(r), "un link che apre una scheda nuova: Jack la segue", detto(r))
    r = clicca(detto(r), "Segna come visto")
    ver("Visto il dettaglio" in detto(r), "nella scheda nuova lavora, e vede la scritta comparsa", detto(r))
    r = J("tasti", tasti="indietro")
    ver("Apri in una scheda" in detto(r), "«indietro» torna alla scheda di prima", detto(r))
    r = clicca(detto(r), "Apri con un pulsante")
    ver("Segna come visto" in detto(r), "anche quella aperta da un pulsante", detto(r))
    J("tasti", tasti="indietro")
    r = clicca(apri("/"), "Dettagli")
    r = J("tasti", tasti="indietro")
    ver("Apri in una scheda" in detto(r), "indietro nella stessa scheda", detto(r))

    t = apri("/avvisi")
    r = clicca(t, "Salva")
    ver(r.get("ok") and "Salvato con successo" in detto(r), "un avviso con «OK» si chiude da solo e Jack lo riferisce", detto(r))
    r = clicca(apri("/avvisi"), "Elimina")
    ver("Vuoi davvero eliminare" in detto(r) and "Annulla" in detto(r), "una domanda OK / Annulla arriva a Jack", detto(r))
    r = clicca(detto(r), "Annulla")
    ver("Foto tenuta" in detto(r), "risponde Annulla", detto(r))
    r = clicca(apri("/avvisi"), "Elimina")
    r = J("tasti", tasti="invio")
    ver("Foto eliminata" in detto(r), "o OK con Invio", detto(r))
    r = clicca(apri("/avvisi"), "Presentati")
    r = J("scrivi", testo="Verdolini")
    ver("Ciao Verdolini" in detto(J("leggi")), "o scrive la risposta", detto(r))
    r = clicca(apri("/avvisi"), "Prosegui")
    r = clicca(detto(r), "OK")
    ver("NON CONFERMATO" in detto(r), "una domanda che fa pagare non la conferma mai", detto(r))
    J("tasti", tasti="esc")

    t = apri("/riquadri")
    ver(t.count("Conferma nel riquadro") == 2, "vede i riquadri, anche quello di un altro sito", t)
    numeri = re.findall(r"(?m)^(\d+)\. campo di testo: (Nome nel riquadro)", t)
    for i, quale in enumerate(("dello stesso sito", "di un altro sito")):
        if len(numeri) < 2:
            ver(False, f"ci scrive dentro ({quale})", t)
            continue
        r = J("scrivi", numero=int(numeri[i][0]), nome=numeri[i][1], testo=f"prova{i}")
        bottoni = re.findall(r"(?m)^(\d+)\. pulsante: (Conferma nel riquadro)", detto(r))
        r = J("clicca", numero=int(bottoni[i][0]), nome=bottoni[i][1]) if len(bottoni) == 2 else r
        ver(f"Ricevuto prova{i}" in detto(r), f"ci scrive e ci clicca dentro ({quale})", detto(r))
        t = detto(r)
        numeri = re.findall(r"(?m)^(\d+)\. campo di testo: (Nome nel riquadro)", t) or numeri

    t = apri("/scatole")
    for i in (0, 1):
        campi = re.findall(r"(?m)^(\d+)\. campo di testo: (Nome nel riquadro)", t)
        r = J("scrivi", numero=int(campi[i][0]), nome=campi[i][1], testo=f"nipote{i}", sostituisci=True) if len(campi) == 2 else {"testo": t}
        bottoni = re.findall(r"(?m)^(\d+)\. pulsante: (Conferma nel riquadro)", detto(r))
        r = J("clicca", numero=int(bottoni[i][0]), nome=bottoni[i][1]) if len(bottoni) == 2 else r
        t = detto(r)
        ver(f"Ricevuto nipote{i}" in t, "un riquadro dentro un riquadro" + (" di un altro sito" if i else ""), t)
    r = clicca(apri("/ombra"), "Pulsante nel componente")
    ver("Componente premuto" in detto(r), "i componenti chiusi (shadow DOM)", detto(r))
    t = apri("/cookie")
    ver("RIFIUTATO" in t and "Continua senza accettare" in t, "ai cookie dice di no da solo, e lo dice", t)
    t = apri("/cookie-lenti")
    time.sleep(1)  # intanto l'avviso e' arrivato
    r = clicca(t, "Leggi la notizia")
    ver("APERTA" in detto(r) and "RIFIUTATI" in detto(J("leggi")), "anche se l'avviso arriva tardi, dorme e se ne va piano", t + detto(r))
    t = apri("/cookie-ricarica")
    ver("Guarda" in t and "pulsante: Rifiuta tutto" not in t and "RICARICATO" in detto(J("leggi")), "o se per toglierlo il sito ricarica la pagina", t)
    t = apri("/cookie-trucco")
    ver("ai cookie ho risposto" not in t and "Accetta e continua" in t and "Prima pagina" in detto(J("leggi")), "un «no» che costa (o che non e' un «no») non lo tocca", t)
    t0 = time.time()
    r = clicca(apri("/irrequieta"), "Prosegui")
    ver("PRESO" in detto(r) and time.time() - t0 < 5, f"statistiche e cose che si muovono sempre non lo fanno aspettare ({time.time() - t0:.1f} s)", detto(r))
    apri("/grande")
    m = next(iter(pc_browser._MANI.values()))
    w = pc_browser._cdp("Browser.getWindowForTarget", {"targetId": m["target"]})["windowId"]
    prima = pc_browser._cdp("Browser.getWindowForTarget", {"targetId": m["target"]})["bounds"]
    pc_browser._cdp("Browser.setWindowBounds", {"windowId": w, "bounds": {"width": 520, "height": 430}})
    time.sleep(0.3)
    t = apri("/grande")
    ver("Pulsante lontano" in t and "Conferma nel riquadro" in t, "in una finestra piccola vede lo stesso il sito da computer", t)
    r = clicca(t, "Pulsante lontano")
    ver("LONTANO" in detto(r), "e clicca nel punto giusto", detto(r))
    r = scrivi(detto(r), "Nome nel riquadro", "piccolo")
    r = clicca(detto(r), "Conferma nel riquadro")
    ver("Ricevuto piccolo" in detto(r), "anche dentro un riquadro", detto(r))
    clicca(apri("/"), "Apri in una scheda")
    J("tasti", tasti="indietro")
    r = clicca(apri("/grande"), "Pulsante lontano")
    ver("LONTANO" in detto(r), "anche dopo aver aperto una scheda ed essere tornato", detto(r))   # ogni clic cadeva di fianco (24/12/2026)
    pc_browser._cdp("Browser.setWindowBounds", {"windowId": w, "bounds": {"width": max(prima["width"], 1100), "height": max(prima["height"], 800)}})
    time.sleep(0.3)
    J("elementi")
    ver(m["scala"] == 1, "allargata la finestra, la pagina torna grande", m["scala"])

    t = apri("/coperto")
    ver("ho chiuso il riquadro «Iscriviti alla newsletter»" in t and "Davanti c'e'" not in t, "quello che sta davanti alla pagina appena aperta lo toglie, con «No, grazie»", t)
    r = clicca(t, "Continua l'ordine")
    ver("CLICCATO SOTTO" in detto(r), "e clicca quello che c'era sotto", detto(r))
    t = apri("/muro")
    ver("Davanti c'e' «Condizioni»" in t, "se si puo' solo accettare lo lascia, e dice che cosa c'e' davanti", t)
    r = J("clicca", numero=99, nome="Vai")
    ver(not r.get("ok") and "CLICCATO SOTTO" not in detto(J("elementi")), "non crede di aver cliccato una cosa coperta", detto(r))
    r = clicca(t, "Accetta e continua")
    r = clicca(detto(r), "Vai")
    ver("CLICCATO SOTTO" in detto(r), "tolto il riquadro, clicca quello che c'era sotto", detto(r))


def gesti():
    """Che cosa ci si fa: moduli, attese, scaricamenti, tasti, messaggi, file."""
    t = apri("/modulo")
    ver("non spuntata" in t and "spento" in t, "dice se una casella e' spuntata e se un pulsante e' spento", t)
    ver("Consegna a casa" in t, "vede le caselle disegnate a mano", t)
    r = clicca(t, "Registra")
    ver(not r.get("ok") and "spento" in detto(r), "un pulsante spento non lo clicca: spiega perche'", detto(r))
    r = clicca(t, "Ho letto il regolamento")
    ver("spuntata" in detto(r).split("\n")[0], "dopo il clic dice che la casella si e' spuntata", detto(r))
    r = scrivi(detto(r), "Nazione", "Francia")
    ver("Capitale: Parigi" in detto(r), "sceglie nei menu a tendina, e il sito se ne accorge", detto(r))
    r = scrivi(detto(r), "Partenza", "25/12/2026")
    ver("2026-12-25" in detto(r), "le date, scritte all'italiana", detto(r))
    r = scrivi(detto(r), "Email", "sbagliata")
    r = clicca(detto(r), "Registra")
    ver("Inserisci un indirizzo email valido" in detto(r), "si accorge dell'errore scritto nella pagina", detto(r))
    r = scrivi(detto(r), "Email", "prova@example.com", sostituisci=True, invio=True)
    ver("Richiesta registrata" in detto(r), "corregge e manda il modulo", detto(r))
    r = scrivi(detto(r), "Email", "", sostituisci=True)
    ver(r.get("ok") and "contiene «prova@example.com»" not in detto(r).split("\n", 1)[-1], "svuota un campo", detto(r))

    r = clicca(apri("/lenta"), "Cerca voli")
    ver("Volo delle 9:40" in detto(r), "aspetta i risultati che arrivano dopo", detto(r))
    r = scrivi(apri("/suggerimenti"), "Da dove parti", "roma")
    ver("Roma Ciampino" in detto(r), "aspetta i suggerimenti", detto(r))
    r = clicca(apri("/scarica"), "Scarica la bolletta")
    ver("bolletta-dicembre.pdf" in detto(r) and "caricat" in detto(r), "si accorge dello scaricamento, e dice dov'e' il file", detto(r))
    t = apri("/moduli/m-035.pdf")
    tasto = re.search(r"(?m)^\d+\. pulsante: (Download|Scarica|Télécharger|Descargar|Herunterladen)\b", t)
    ver("PDF" in t and "Download" in t, "un PDF aperto nel browser: dice come si salva", t)
    if tasto:   # senza finestre certi Chrome non mostrano il lettore
        r = clicca(t, tasto[1])
        from app import pc_browser
        suoi = [s for s in pc_browser._STATO["cdp"].scaricati.values() if s["nome"].startswith("m-035")]
        ver("scaricato «m-035" in detto(r) and "adesso e' in" in detto(r) and [s["stato"] for s in suoi] == ["completed"], "il «Download» del lettore di PDF lo scarica davvero, senza la finestra «Salva con nome»", (detto(r), suoi))
        ver(len(suoi) == 1 and pathlib.Path(suoi[0]["file"]).read_bytes().startswith(b"%PDF"), "e il file c'e', intero", suoi)
    t = apri("/lunga")
    r = J("elementi", cerca="in fondo")
    ver("Pulsante in fondo" in detto(r), "«cerca» guarda in tutta la pagina", detto(r))
    r = clicca(detto(r), "Pulsante in fondo")
    ver("TROVATO" in detto(r), "e lo clicca anche se la pagina scorre piano", detto(r))
    r = J("leggi", cerca="codice segreto")
    ver("PAPERINO" in detto(r) and "Paragrafo 10\n" not in detto(r), "cerca nel testo e porta solo quel pezzo", detto(r))
    r = J("scorri", direzione="cima")
    ver("Cima" in detto(J("leggi")) and r.get("ok"), "torna in cima", detto(r))
    r = J("scorri", direzione="su")
    ver("in cima" in detto(r), "in cima lo dice, invece di continuare", detto(r))
    t = apri("/tela")
    ver("pc_browser_guarda" in t, "una mappa non si legge: lo dice", t)
    r = J("guarda")
    ver(str(r.get("immagine") or "").startswith("data:image/jpeg") and r.get("larghezza"), "la fotografa", detto(r))
    r = J("clicca", x=220, y=120)
    ver("PUNTO" in detto(r), "e ci clicca un punto preciso", detto(r))

    t = apri("/nulla")
    r = clicca(t, "Pulsante rotto")
    ver("SENZA EFFETTO" in detto(r) and (r.get("riscontro") or {}).get("a_vuoto"), "un clic che non fa niente: lo dice", detto(r))
    r = clicca(t, "Pulsante buono", mi_aspetto="fatto davvero")
    ver("fatto davvero" in detto(r) and (r.get("riscontro") or {}).get("atteso") is True, "quello che si aspettava c'e'", detto(r))
    r = clicca(apri("/nulla"), "Pulsante buono", mi_aspetto="tutt'altro")
    ver((r.get("riscontro") or {}).get("atteso") is False and "NON si vede" in detto(r), "quello che si aspettava non c'e': lo dice", detto(r))
    t = apri("/riquadro-div")
    ver("Scarpe rosse" in t and "Scarpe blu" in t and t.count("Metti nel carrello") >= 2, "pulsanti fatti a mano, e di quale prodotto sono", t)
    righe = [r for r in t.split("\n") if "Metti nel carrello" in r and "blu" in r]
    r = J("clicca", numero=int(righe[0].split(".")[0]) if righe else 99, nome="Metti nel carrello")
    ver("BLU" in detto(r).split("\n")[0], "clicca quello del prodotto giusto", detto(r))
    r = clicca(detto(r), "chiudi")
    ver("CHIUSO" in detto(r), "riconosce un pulsante che e' solo un'icona", detto(r))
    r = clicca(apri("/lampo"), "Verifica il codice")
    ver("Codice scaduto" in detto(r), "legge anche un avviso che sparisce subito", detto(r))
    apri("/tasti")
    r = J("tasti", tasti="k")
    ver("Tasto k" in detto(r), "le lettere come scorciatoie", detto(r))
    r = scrivi(detto(r), "Nota", " mondo")
    ver("ciao mondo" in detto(r), "aggiunge in fondo a quello che c'era", detto(r))
    t = apri("/lettera")

    def dentro(quale):   # che cosa contiene adesso, detto dalla pagina
        time.sleep(0.3)
        m = re.search(rf"SPECCHIO{quale} (.*?) FINE{quale}", " ".join(detto(J("leggi")).split()))
        return m[1] if m else ""
    r = scrivi(t, "Corpo del messaggio", "Ciao Marta,\narrivo alle otto.")
    corpo = dentro(0)
    ver(corpo.find("arrivo alle otto") < corpo.find("Piero Serra") and "Ciao Marta" in corpo and corpo.count("Piero Serra") == 1, "in una mail scrive sopra la firma, e la firma resta", (corpo, detto(r)))
    r = scrivi(detto(J("elementi")), "Risposta", "Alle otto, grazie.")
    corpo = dentro(1)
    ver(corpo.startswith("Alle otto, grazie.") and "> A che ora arrivi?" in corpo, "in una risposta scrive sopra al messaggio di prima", (corpo, detto(r)))
    r = scrivi(detto(J("elementi")), "Nota", " Vuole la fattura.")
    corpo = dentro(2)
    ver(corpo.endswith("fine mese. Vuole la fattura."), "una nota qualunque invece si allunga in fondo", (corpo, detto(r)))
    apri("/tasti")
    r = J("tasti", tasti="ctrl+invio")
    ver("Scorciatoia presa" in detto(r), "le combinazioni di tasti", detto(r))
    r = scrivi(apri("/maschera"), "Telefono", "3331234567")
    ver("3331234567" in detto(r), "i campi che ascoltano solo la tastiera", detto(r))

    t = apri("/messaggi")
    r = scrivi(t, "Scrivi un messaggio", "ciao", invio=True)
    ver("MANDATO" not in detto(J("elementi")).replace("NON MANDATO", "") and "NON MANDATO" in detto(r), "un messaggio non parte senza conferma", detto(r))
    r = J("tasti", tasti="invio", confermato=True)
    ver("MANDATO" in detto(r), "con la conferma parte", detto(r))
    t = apri("/paga")
    r = J("clicca", numero=1, nome="Conferma")
    ver(not r.get("ok") and "PAGATO" not in detto(J("elementi")), "non paga, nemmeno se il nome e' scritto a meta'", detto(r))
    t = apri("/trucchi")
    for fai, nome in ((lambda: clicca(t, "Continua"), "il nome dichiarato e' un altro, ma si legge «Paga»"), (lambda: scrivi(t, "Conferma e paga", "x"), "«scrivere» su un pulsante che paga"),
                      (lambda: scrivi(t, "Nome sul biglietto", "Mario Verdolini", invio=True), "Invio in un campo del modulo che paga"), (lambda: J("tasti", tasti="invio"), "Invio da solo, col cursore li'")):
        r = fai()
        ver(not r.get("ok") and "paga o compra" in detto(r) and "PAGATO" not in detto(J("elementi")), f"non paga: {nome}", detto(r))
    r = scrivi(t, "La tua città", "Forlì", invio=True)
    ver("NON MANDATO" in detto(r) and "SPEDITO" not in detto(J("elementi")), "Invio che spedirebbe una lettera chiede prima la conferma", detto(r))
    r = scrivi(t, "Cerca nel sito", "scarpe", invio=True)
    ver("CERCATO" in detto(r), "Invio in una ricerca, nella stessa pagina, va bene", detto(r))
    t = apri("/trucchi-dentro")
    ver("Conferma e paga" in t, "il riquadro di un altro sito si legge", t)
    time.sleep(0.3)
    r = J("clicca", x=130, y=110)
    ver(not r.get("ok") and "paga o compra" in detto(r) and "PAGATO" not in detto(J("elementi")), "non paga nemmeno con le coordinate, dentro il riquadro di un altro sito", detto(r))
    t = apri("/pezzi")
    time.sleep(0.3)
    for fai, nome in ((lambda: J("clicca", x=60, y=30), "cliccando il prezzo dentro il pulsante"), (lambda: clicca(t, "Paga subito"), "un componente, per nome"), (lambda: J("clicca", x=130, y=120), "un componente, con le coordinate"),
                      (lambda: J("clicca", x=130, y=200), "un componente chiuso"), (lambda: clicca(t, "Continua"), "sopra il pulsante c'e' un riquadro trasparente che paga")):
        r = fai()
        ver(not r.get("ok") and "paga o compra" in detto(r) and "PAGATO" not in detto(J("elementi")) and "/pagato-dentro" not in CHIESTI, f"non paga: {nome}", (detto(r), CHIESTI[-3:]))
    r = clicca(t, "Avanti")
    ver(not r.get("ok") and "non si legge" in detto(r), "sopra il pulsante c'e' un riquadro che non dice che cos'e': non lo preme", detto(r))
    J("tasti", tasti="tab"); J("tasti", tasti="tab")
    r = J("tasti", tasti="invio")
    ver(not r.get("ok") and "Paga adesso" in detto(r) and "PAGATO" not in detto(J("elementi")), "non paga: Invio col cursore dentro un componente chiuso", detto(r))
    r = J("clicca", x=60, y=350)
    ver("SCHEDA" in detto(r), "la scheda di un prodotto si apre, anche se dentro dice «Compra»", detto(r))
    apri("/video")
    r = J("elementi", cerca="In fondo al riquadro")
    r = clicca(detto(r), "In fondo al riquadro")
    ver("INTERNO" in detto(r), "un pulsante dentro un pezzo che scorre", detto(r))
    prova = DATI / "curriculum di prova.pdf"
    prova.write_bytes(b"%PDF prova")
    t = apri("/file")
    n, nome = numero(t, "Curriculum")
    r = J("scrivi", numero=n, nome=nome, file=str(prova), testo="")
    ver(not r.get("ok") and "conferma" in detto(r), "un file del PC non lo da' a un sito senza conferma", detto(r))
    r = J("scrivi", numero=n, nome=nome, file=str(prova), testo="", confermato=True)
    ver("Scelto curriculum di prova.pdf" in detto(r), "con la conferma lo carica", detto(r))
    t = apri("/robot")
    ver("TOCCA ALL'UTENTE" not in t, "il distintivo invisibile dei robot non lo ferma", t)
    t = apri("/uscita")
    scrivi(t, "Titolo", "prova")
    t0 = time.time()
    t = apri("/")
    ver("Dettagli" in t and time.time() - t0 < 6, "«vuoi uscire dal sito?» non lo blocca", t)
    t = apri("/inesistente")
    ver("404" in t, "un indirizzo sbagliato: dice che la pagina non esiste", t)
    r = J("apri", url="http://127.0.0.1:59321/")
    ver(not r.get("ok") and "non risponde" in detto(r), "un sito che non risponde: lo dice", detto(r))


def fila():
    """Piu' gesti di fila, come li manda pc_passi: per nome, coi numeri dell'elenco di partenza, aspettando quello che arriva dopo."""
    t = apri("/iscrizione")
    ver("pc_passi" in t, "tanti campi vuoti: suggerisce di riempirli in una volta", t)
    t0 = time.time()
    fatti = [J("scrivi", serie="a", nome="Nome", testo="Mario"), J("scrivi", serie="a", nome="Cognome", testo="Verdolini"),
             J("scrivi", serie="a", nome="Email", testo="mario@esempio.it"), J("clicca", serie="a", nome="Accetto"),
             J("clicca", serie="a", nome="Avanti"), J("scrivi", serie="a", nome="Città", testo="Forlì"),
             J("clicca", serie="a", nome="Conferma iscrizione", mi_aspetto="Iscrizione completata")]
    quanto = time.time() - t0
    ver((fatti[-1].get("riscontro") or {}).get("atteso") is True and "Iscrizione completata: Mario Verdolini mario@esempio.it true Forlì" in detto(J("leggi")),
        "sette gesti di fila solo coi nomi, col passo due che arriva dopo", detto(fatti[-1])[:500] + "\n" + detto(J("leggi")))
    print(f"     sette gesti in {quanto:.1f} s")
    t = apri("/iscrizione")
    aiuto, avanti = numero(t, "Aiuto")[0], numero(t, "Avanti")[0]
    J("clicca", serie="b", numero=avanti, nome="Avanti", mi_aspetto="Passo due")
    r = J("clicca", serie="b", numero=aiuto)
    ver("AIUTO" in detto(r), "un numero dell'elenco di partenza vale anche dopo che la pagina e' cambiata", detto(r))
    r = J("clicca", serie="b", numero=avanti)
    ver(not r.get("ok"), "e se quel pulsante non c'e' piu' non ne clicca un altro", detto(r))
    r = J("clicca", serie="b", nome="Conferma l'iscrizione")
    ver(not r.get("ok") and "Conferma iscrizione" in detto(r), "un nome sbagliato: dice quello che gli somiglia", detto(r))
    apri("/attesa")
    r = J("aspetta", testo="Documento pronto", secondi=20)
    ver("«Documento pronto» e' comparso" in detto(r), "aspetta una scritta", detto(r))
    apri("/attesa")
    r = J("aspetta", testo="Elaborazione in corso", sparisce=True, secondi=20)
    ver("se n'e' andato" in detto(r), "aspetta che una scritta se ne vada", detto(r))
    r = J("aspetta", testo="Che non arriva", secondi=1)
    ver("NON ANCORA" in detto(r), "se non arriva lo dice", detto(r))


def negozio():
    """Che cosa c'e' scritto nella pagina, senza un altro passo; e una cosa che stava nella pagina di prima (24/12/2026, «le scarpe piu' economiche nel 43»)."""
    chiede = ["scarpe", "economiche", "43", "€", "eur"]
    t = detto(J("apri", url=f"http://127.0.0.1:{PORTA}/scarpe", parole=chiede))
    ver("Vento 2 (costa 39,90 €)" in t and "Passo Leggero (costa 44,90 €)" in t and "Falco Pro (costa 129,00 €)" in t, "aperta la pagina, ogni prodotto ha accanto il suo prezzo", t)
    ver("Aria Uno (costa 49,90 €, prima 89,90 €)" in t, "di uno scontato si sa quale e' il prezzo di adesso", t)
    ver("dal meno caro: «Vento 2» 39,90 €, «Passo Leggero» 44,90 €, «Aria Uno» 49,90 €" in t and "50 euro" not in t.split("dal meno caro")[1].split(")")[0], "e li mette in fila dal meno caro", t)
    for che in ("elementi", "leggi"):
        q = detto(J(che, cerca="43"))
        ver("stanno nella pagina di ciascuno" in q and "«Vento 2» 39,90 €" in q, f"una taglia non sta nell'elenco dei prodotti: {che} dice dove guardare", q)
    t = detto(clicca(t, "Vento 2", parole=chiede))
    ver("Esaurita dal 43 in su" in t, "dopo un clic che apre un'altra pagina, la riga che parla di quello che serve", t)
    r = J("clicca", numero=2, nome="Passo Leggero", parole=chiede)
    ver(r.get("ok") and "/scarpe/passo" in detto(r) and "sono tornato da solo" in detto(r), "«Passo Leggero» stava nella pagina di prima: ci torna e lo clicca", detto(r))
    r = J("clicca", serie="z", nome="Falco Pro")
    ver(not r.get("ok") and "Falco Pro" in detto(r), "dentro una fila di gesti non torna indietro da solo", detto(r))
    r = J("clicca", numero=1, nome="Aggiungi al carrello")
    ver(r.get("ok") and "Aggiunto" in detto(r) and "Nella pagina si legge" not in detto(r), "numero sbagliato e nome giusto: vale il nome; nella stessa pagina non ripete il testo", detto(r))
    scrivi(detto(J("elementi")), "Dedica", "Auguri")
    r = J("clicca", nome="Falco Pro")
    ver(not r.get("ok") and "/scarpe)" in detto(r) and "Auguri" in detto(J("elementi")), "con un modulo a meta' non lascia la pagina: dice dov'era", detto(r))


def biblioteca():
    """Un sito con la sua ricerca: ci si scrive il nome della cosa, e un clic di troppo non fa perdere i risultati (24/12/2026, «prenota La luna e i falò»)."""
    casella = "Titolo, autore o argomento"
    t = detto(J("apri", url=f"http://127.0.0.1:{PORTA}/biblio", vuole="La luna e i falò", parole=["prenota", "luna", "falò"]))
    ver(f"nome = «{casella}», testo = «La luna e i falò», invio = true" in t, "aperto il sito: quello che vuole non c'e', e la ricerca si'", t)
    t = detto(J("clicca", nome="La tua tessera"))
    ver("ha la sua ricerca" not in t, "la pagina della tessera non ha la casella", t)
    r = J("clicca", nome="Accedi")
    ver(not r.get("ok") and "/biblio con pc_browser_apri" in detto(r) and f"«{casella}» «La luna e i falò»" in detto(r), "da una pagina senza ricerca gli si ricorda dov'era", detto(r))
    J("fine")
    t = detto(J("apri", url=f"http://127.0.0.1:{PORTA}/biblio", vuole="La luna e i falò"))
    r = J("clicca", nome="Cerca")
    ver(r.get("ok") and "2 risultati" in detto(r) + detto(J("leggi")) and "era vuota: prima di premere ci ho scritto «La luna e i falò»" in detto(r), "«Cerca» con la casella vuota: prima ci scrive quello che vuole l'utente", detto(r))
    J("fine")
    apri("/biblio")
    r = J("clicca", nome="Cerca")
    ver(not r.get("ok") and "e' ancora vuota" in detto(r) and "/biblio/cerca" not in detto(J("elementi")), "se non sa che cosa cercare lo dice, e non preme", detto(r))
    r = J("clicca", nome="Cerca")
    ver(r.get("ok") and "/biblio/cerca" in detto(r), "ripremuto: vuole proprio tutto l'elenco", detto(r))
    J("fine")
    apri("/biblio")
    for che in ("elementi", "leggi"):
        q = detto(J(che, cerca="prenotare"))
        ver(f"scrivi nella casella «{casella}»" in q and "«Cerca»" in q and "La tua tessera" not in q.split("ha la sua ricerca")[-1], f"non c'e' in questa pagina: {che} dice di usare la ricerca del sito", q)
    ver("La tua tessera" in detto(J("leggi", cerca="tessera")), "una pagina che ha quel nome si dice", detto(J("leggi", cerca="tessera")))
    r = J("scrivi", nome=casella, testo="La luna e i falò", invio=True)
    ver(r.get("ok") and "2 risultati" in detto(r) + detto(J("leggi")) and "ha la sua ricerca" not in detto(r), "cercato", detto(r))
    J("clicca", nome="Catalogo")
    r = J("clicca", serie="z", nome="Prenota questo libro")
    ver(not r.get("ok") and "Ci sono tornato" in detto(r) and "La luna e i falò" in detto(r) and "/biblio/cerca?q=" in detto(r) + detto(J("elementi")), "un clic di troppo l'aveva riportato all'inizio: torna ai risultati, e lo dice", detto(r))
    r = J("clicca", nome="La luna e i falò")
    ver(r.get("ok") and "Prenota questo libro" in detto(r), "e da li' si arriva al libro", detto(r))
    colonne = "Sede | Stato\n{0}Sabaudia | in prestito fino al 14/01/2027\n{0}Latina | disponibile | 2 copie\n"
    ver("· " + colonne.format("· ") in detto(r) and colonne.format("") in detto(J("leggi")), "una tabella: le colonne staccate e una riga per riga", (detto(r), detto(J("leggi"))))
    t = detto(J("leggi", cerca="Latina disponibile"))
    ver("Latina | disponibile | 2 copie" in t and "Sede | Stato" in t, "si trova anche cercando due celle insieme, e si dice che cosa sono le colonne", t)
    t = detto(J("elementi"))
    ver(len(re.findall(r"(?m)^\s*\d+\. [^\n:]+: Prenota questo libro", t)) == 1 and len(re.findall(r"(?m)^\s*\d+\. [^\n:]+: Avvisami[^\n]*spento", t)) == 1, "un pulsante dentro il suo link e' una cosa sola", t)
    r = J("clicca", nome="Prenota questo libro")
    ver(r.get("ok") and "Prenotazione" in detto(r), "e si clicca al primo colpo", detto(r))
    J("apri", url=f"http://127.0.0.1:{PORTA}/biblio")
    r = J("clicca", nome="Prenota un libro qualsiasi")
    ver(not r.get("ok") and "Ci sono tornato" not in detto(r), "una volta sola: poi decide lui", detto(r))
    J("fine")
    apri("/biblio")
    J("scrivi", nome=casella, testo="Pavese", invio=True)
    J("clicca", nome="Catalogo")
    J("scrivi", nome=casella, testo="Calvino")
    r = J("clicca", nome="Prenota questo libro")
    ver(not r.get("ok") and "Ci sono tornato" not in detto(r) and "Calvino" in detto(J("elementi")), "se sta gia' scrivendo un'altra ricerca non gliela porta via", detto(r))


def scelte():
    """Link uguali, scelte e caselle, altre pagine del sito (24/12/2026: «trova le scarpe da corsa», e un cliente «azienda» salvato come privato)."""
    J("fine")   # i siti finti hanno tutti lo stesso indirizzo: se no si ricorda la casella di ricerca della biblioteca
    t = apri("/quanti")
    ver("campo di testo: Adulti (contiene «2»)" in t and "Bambini da 3 a 12 anni (contiene «0»)" in t and "Notti (contiene «1»)" in t and "Tavoli (contiene «1»)" in t and "non si scrive" not in t and "Zaino (" not in t,
        "«Adulti − 2 +»: e' un campo, col suo nome e il suo numero (27/12/2026)", t)
    r = J("scrivi", nome="Adulti", testo="4")
    ver(r.get("ok") and "contiene «4»" in detto(r), "ci si scrive il numero, e preme l'app", detto(r))
    r = J("scrivi", nome="Notti", testo="3 notti", sostituisci=True)
    ver(r.get("ok") and "contiene «3»" in detto(r), "anche se il sito ci mette un momento", detto(r))
    r = J("scrivi", nome="Tavoli", testo="2")
    ver(r.get("ok") and "contiene «2»" in detto(r), "anche se il numero sta in una casella chiusa", detto(r))
    r = J("scrivi", nome="Adulti", testo="1")
    ver(r.get("ok") and "contiene «1»" in detto(r), "si torna anche indietro", detto(r))
    r = J("scrivi", nome="Bambini da 3 a 12 anni", testo="8")
    ver("adesso è a «6», non a «8»" in detto(r), "se il sito si ferma a sei lo dice", detto(r))
    r = J("clicca", nome="Prenota")
    ver("prenotato per 1/6/3/2" in detto(J("leggi")), "e il sito ha preso proprio quei numeri", detto(r))
    for nome in ("Elimina tutto", "La bolletta", "Qui sotto"):
        apri("/sordi")
        r = J("clicca", nome=nome)
        ver("SENZA EFFETTO" in detto(r) and "/sordi" in detto(r), f"un clic a vuoto su «{nome}» resta a vuoto, e lo dice", detto(r))
    apri("/sordi")
    r = J("clicca", nome="Quote e sconti")
    ver("SENZA EFFETTO" not in detto(r) and "/scarica" in detto(r), "un clic a vuoto su un link: la pagina si apre dal suo indirizzo (27/12/2026)", detto(r))
    t = apri("/sito")
    ver(t.count("link: Corsa") == 1, "lo stesso link due volte si mostra una volta", t)
    ver("Aggiungi al carrello (di: Lago 43 Tempo libero" in t, "di chi e' ogni pulsante uguale, con le parole staccate", t)
    r = detto(J("elementi", cerca="scarpe da corsa 43", parole=["scarpe", "corsa"]))
    ver("Le altre: «Corsa», «Trekking»" in r and "apri «Corsa»" in r and "Carrello»" not in r, "quello che non e' in questa pagina puo' stare in un'altra: prima quella che c'entra", r)
    r = J("clicca", nome="Corsa")
    ver(r.get("ok") and "Vento 2" in detto(r), "due link uguali che portano nello stesso posto: ne clicca uno senza chiedere quale", detto(r))
    apri("/sito")
    r = J("clicca", nome="Aggiungi al carrello (di: Bosco 41 Trekking € 79)")
    ver(r.get("ok") and "Bosco 41 nel carrello" in detto(r), "col nome copiato dall'elenco: il pulsante di quel prodotto", detto(r))
    r = J("clicca", nome="Aggiungi al carrello")
    ver(not r.get("ok") and "Riva 40" in detto(r), "senza dire di quale chiede quale", detto(r))
    apri("/cliente")
    fatti = [J("scrivi", serie="c", nome="Ragione sociale", testo="Verdolini Srl"), J("scrivi", serie="c", nome="Tipo cliente", testo="Azienda"), J("clicca", serie="c", nome="Newsletter", acceso=True),
             J("scrivi", serie="c", nome="Privacy letta", testo="sì"), J("clicca", serie="c", nome="Salva")]
    ver("Salvato Verdolini Srl true true true" in detto(J("leggi")), "«Azienda» in «Tipo cliente», la newsletter gia' spuntata resta, «sì» in una casella la spunta", "\n".join(detto(f)[:300] for f in fatti) + "\n" + detto(J("leggi")))
    ver("era gia' cosi'" in detto(fatti[2]), "e lo dice", detto(fatti[2])[:300])
    r = J("clicca", nome="Newsletter", acceso=False)
    ver("Newsletter (non spuntata" in detto(r) or "non spuntata" in detto(J("elementi", cerca="Newsletter")), "per toglierla la clicca", detto(r)[:400])


def attese():
    """Dopo il clic il sito lavora ancora (24/12/2026: «Un attimo…», e Jack diceva che la prenotazione non era riuscita, quando il tavolo c'era)."""
    apri("/prenota")
    J("scrivi", nome="Nome", testo="Mario Verdolini")
    CHIESTI.clear()
    r = J("clicca", nome="Prenota")
    ver(r.get("ok") and "Prenotazione ricevuta" in detto(r) and "4821" in detto(r) and "un attimo" not in detto(r).lower(), "«Un attimo…»: aspetta, e racconta com'e' andata", detto(r))
    t = detto(J("elementi"))
    ver("Prenotazione ricevuta" in t and "4821" in t, "anche rileggendo i pulsanti si legge la conferma", t)
    ver("Nella pagina si legge" not in detto(J("elementi")), "ma non due volte la stessa cosa", "")
    r = J("clicca", nome="Prenota")
    ver(not r.get("ok") and "l'hai gia' premuto" in detto(r) and "Prenotazione ricevuta" in detto(r) and sum("/preso" in c for c in CHIESTI) == 1, "premerlo di nuovo: non si puo', e sa perche'", (detto(r), CHIESTI))
    apri("/prenota-lenta")
    r = J("clicca", nome="Reservar")
    ver("Mesa reservada" in detto(r) and "77" in detto(r), "il pulsante stesso dice «Reservando…» e si spegne: aspetta in ogni lingua", detto(r))
    apri("/prenota-gira")
    r = J("clicca", nome="Fissa")
    ver("Appuntamento fissato alle 9:15" in detto(r), "una rotellina senza scritte", detto(r))
    apri("/prenota-altrove")
    r = J("clicca", nome="Conferma la visita")
    ver("/ricevuta" in detto(r) and "tessera sanitaria" in detto(r), "poi va in un'altra pagina: dice quale e che cosa c'e' scritto", detto(r))
    apri("/prenota-mai")
    inizio = time.time()
    r = J("clicca", nome="Richiedi")
    ver("sta ancora lavorando" in detto(r) and "non premere di nuovo" in detto(r) and time.time() - inizio < 18, "se non finisce mai lo dice, e non resta li' appeso", (round(time.time() - inizio, 1), detto(r)))
    apri("/puntini")
    inizio = time.time()
    r = J("clicca", nome="Mostra")
    ver("Leggi tutto" in detto(r) and time.time() - inizio < 2.5, "una scritta coi puntini non e' un'attesa", (round(time.time() - inizio, 1), detto(r)))


def da_solo():
    """Quello che una persona farebbe senza chiedere: riprovare un sito pieno, cercare nella lingua della pagina, passare al modello dopo se manca la taglia (24/12/2026)."""
    CHIESTI.clear()
    inizio = time.time()
    t = apri("/piena")
    ver("19 341 abitanti" in t and "errore" not in t and CHIESTI.count("/piena") == 2 and time.time() - inizio < 9, "il sito dice «troppe richieste»: aspetta un attimo e ricarica", (round(time.time() - inizio, 1), CHIESTI, t))
    inizio = time.time()
    t = apri("/piena-ore")
    ver("errore (429)" in t and CHIESTI.count("/piena-ore") == 1 and time.time() - inizio < 6, "se dice di tornare fra un'ora non resta li' ad aspettare", (round(time.time() - inizio, 1), CHIESTI, t))
    apri("/inglese")
    t = detto(J("elementi", cerca="abitanti", parole=["abitanti", "sabaudia"]))
    ver("in inglese" in t and "cerca la parola in quella lingua" in t, "«abitanti» in una pagina inglese: dice in che lingua e'", t)
    t = detto(J("elementi", cerca="population"))
    ver("population of 20,000 people" in t and "Nessun pulsante, link o campo" in t, "cercata fra i pulsanti, sta nel testo: la riga arriva lo stesso", t)
    ver("History" in detto(J("elementi")), "e i numeri di prima valgono ancora", "")

    # quello che sta davanti alla pagina appena aperta
    t = apri("/donazioni")
    ver("ho chiuso il riquadro «Donate now»" in t and "campo di testo: Cerca nell'enciclopedia" in t and "Davanti c'e'" not in t, "le donazioni che coprono tutto si tolgono da sole, e sotto c'e' la ricerca", t)
    ver("ho chiuso il riquadro" in apri("/novita") and "Davanti c'e' «Iscriviti alla newsletter»" in detto(J("apri", url=f"http://127.0.0.1:{PORTA}/novita", parole=["iscrivimi", "newsletter"])),
        "la newsletter si toglie, ma non a chi vuole iscriversi", detto(J("elementi")))
    t = apri("/muro")
    ver("Davanti c'e' «Condizioni»" in t and "Accetta e continua" in t and "Copre «Cerca nell'enciclopedia»" in t, "«Accetta» non si preme mai da soli: dice che cosa copre", t)
    apri("/dopo")
    time.sleep(1.2)
    t = detto(J("scrivi", nome="Cerca nell'enciclopedia", testo="Sabaudia", invio=True))
    ver("ho chiuso il riquadro «Scarica la nostra app»" in t and "CERCATO Sabaudia" in t, "comparso dopo, sopra la casella: lo toglie e ci scrive", t)
    apri("/taglia")
    J("clicca", nome="Scegli la taglia")
    t = detto(J("clicca", nome="Aggiungi ai preferiti"))
    ver("NON CLICCATO" in t and "42" in t, "quello aperto da un suo gesto resta: decide l'AI", t)
    t = detto(J("clicca", nome="Chiudi"))
    apri("/inglese")
    ver("si parla di «20000»" in detto(J("leggi", cerca="20000")) and "20,000 people" in detto(J("elementi", cerca="20.000")), "un numero si trova comunque sia scritto", detto(J("leggi", cerca="20000")))
    apri("/novita")
    t = detto(J("clicca", nome="Cerca nell'enciclopedia"))
    ver("il cursore e' in «Cerca nell'enciclopedia», vuoto" in t, "dopo il clic in un campo dice che il cursore e' li'", t)
    t = detto(J("clicca", nome="Cerca nell'enciclopedia", testo="Sabaudia"))
    ver("contiene «Sabaudia»" in t, "e un clic che dice gia' che cosa scrivere, scrive", t)

    import asyncio
    from app import negozio as N
    voglio, fatti = "Trova le scarpe da corsa più economiche disponibili nel 43 e mettile nel carrello, senza comprarle.", []

    async def gesto(nome, a):
        fatti.append((nome.removeprefix("pc_browser_"), a.get("nome") or a.get("tasti") or a.get("url")))
        return detto(J(nome.removeprefix("pc_browser_"), **a))

    stato = {}
    N.segna(stato, "pc_browser_apri", apri("/taglie"))
    ver([v[0] for v in (stato.get("vetrina") or {}).get("voci") or []] == ["Vento 2", "Sprint 5", "Passo Leggero", "Falco Pro"], "i modelli in fila dal meno caro", stato)
    prima = detto(J("clicca", nome="Vento 2"))
    t = asyncio.run(N.avanti(stato, "pc_browser_clicca", {"mano": 1, "nome": "Vento 2"}, prima, voglio, gesto))
    ver("«Vento 2»" in t and "non ce l'ha" in t and "«Sprint 5»" in t and "l'ha esaurito" in t and "sono passato a «Passo Leggero»" in t and "/taglie/passo" in t, "scarta le prime due e si ferma su quella col 43", (fatti, t))
    ver(N.fermo(stato, "pc_browser_clicca", {"nome": "42"}, voglio).startswith("NON FATTO") and not N.fermo(stato, "pc_browser_clicca", {"nome": "43"}, voglio), "il 42 no, il 43 si'", "")
    ver("SCELTA 43" in detto(J("clicca", nome="43")) and "SCELTA 43 nel carrello" in detto(J("clicca", nome="Aggiungi al carrello")), "e il 43 finisce nel carrello", detto(J("leggi")))


if __name__ == "__main__":
    servizio = Servizio(("127.0.0.1", 0), Sito)
    PORTA = servizio.server_address[1]
    threading.Thread(target=servizio.serve_forever, daemon=True).start()
    from app import mano
    mano.aspetta_squadra = lambda *a, **k: None  # chi sta usando questo computer non ferma la prova
    chrome = None if FINESTRE else accendi()
    inizio = time.time()
    try:
        for parte in (pagine, gesti, fila, negozio, biblioteca, scelte, attese, da_solo):  # «--parte=gesti»: due computer (o due browser) insieme fanno prima
            if f"--parte={parte.__name__}" in sys.argv or not any(a.startswith("--parte=") for a in sys.argv):
                parte()
    finally:
        from app import pc_browser
        for s in list((pc_browser._STATO.get("cdp") and pc_browser._STATO["cdp"].scaricati or {}).values()):   # i due PDF finti restavano nei Download di chi lancia la prova
            f = pathlib.Path(s.get("file") or "")
            if f.is_file() and f.name.startswith(("bolletta-dicembre", "m-035")) and (f.read_bytes() == b"%PDF-1.4 prova" or b"(Domanda di iscrizione) Tj" in f.read_bytes()):
                f.unlink()
        try:
            J("fine")
        except Exception:  # noqa: BLE001
            pass
        if chrome:
            chrome.kill()
            try:
                chrome.wait(20)
            except Exception:  # noqa: BLE001 - un computer senza memoria ci mette di piu': l'esito della prova e' gia' qui
                pass
        time.sleep(0.5)
        shutil.rmtree(DATI, ignore_errors=True)
    per = {}
    for azione, s in tempi:
        per.setdefault(azione, []).append(s)
    print("Tempi medi: " + ", ".join(f"{k} {sum(v) / len(v):.2f} s ({len(v)})" for k, v in sorted(per.items())))
    print(f"{sum(esiti)} su {len(esiti)} in {time.time() - inizio:.0f} s")
    sys.exit(0 if all(esiti) else 1)
