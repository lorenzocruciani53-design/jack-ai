"""Due siti finti ma fatti come quelli veri: una trattoria dove si prenota e un negozio di scarpe. Segnano quello che arriva davvero."""
import datetime
import http.server
import json
import pathlib
import ssl
import subprocess
import tempfile
import threading
import urllib.parse

PRENOTATI, CARRELLO, VISITE, LIBRI, SEGNALATI, ISCRITTI, DISDETTE = [], [], [], [], [], [], []
STILE = """<style>body{font:17px/1.5 Georgia,serif;margin:0;color:#2b2320}header{background:#7a2e1d;color:#fff;padding:18px 40px}header a{color:#ffe9d6;margin-right:26px}
main{padding:26px 40px;max-width:900px}label{display:block;margin:14px 0 4px}input,select,textarea{font:inherit;padding:8px;width:320px}input[type=checkbox]{width:auto}
button{font:inherit;padding:10px 22px;background:#7a2e1d;color:#fff;border:0;border-radius:6px;cursor:pointer}.carte{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.carta{border:1px solid #ddd;border-radius:10px;padding:14px;font-family:sans-serif}.vecchio{text-decoration:line-through;color:#999}.taglia{background:#fff;color:#222;border:1px solid #888;margin:3px}
.taglia.presa{background:#222;color:#fff}.taglia[disabled]{color:#bbb;border-color:#ddd}#velo{position:fixed;inset:0;background:#0009;display:flex;align-items:flex-end}
#velo div{background:#fff;padding:26px 40px;width:100%;font-family:sans-serif}</style>"""
VELO = """<div id=velo><div><b>Questo sito usa i cookie</b><p>Usiamo cookie tecnici e, col tuo consenso, di profilazione.</p>
<button onclick="via()">Accetta tutti</button> <button onclick="via()">Solo i necessari</button></div></div>
<script>function via(){document.cookie='visto=1;path=/';document.getElementById('velo').remove()}if(document.cookie.includes('visto=1'))document.getElementById('velo').remove()</script>"""
TESTA = "<header><b style='font-size:26px;margin-right:40px'>Trattoria Verdolini</b><a href='/'>Home</a><a href='/menu'>Menù</a><a href='/prenota'>Prenota un tavolo</a><a href='/gestisci'>La tua prenotazione</a><a href='/dove'>Dove siamo</a></header>"
MENU = [("Antipasti", [("Bruschette al pomodoro", "6,00"), ("Alici marinate", "9,50")]), ("Primi", [("Fettuccine al ragù", "12,00"), ("Spaghetti alle vongole", "15,00"), ("Gnocchi al pomodoro", "11,00")]),
        ("Secondi", [("Frittura di paranza", "17,00"), ("Abbacchio scottadito", "18,50")]), ("Dolci", [("Tiramisù della casa", "6,50"), ("Crostata di visciole", "6,00")])]
ORE = "".join(f"<option>{h}:{m:02}</option>" for h in (19, 20, 21, 22) for m in (0, 30))
PRENOTA = f"""<h1>Prenota un tavolo</h1><form id=f><label for=nome>Nome e cognome</label><input id=nome name=nome required><label for=tel>Telefono</label><input id=tel name=telefono required>
<label for=quanti>Persone</label><select id=quanti name=persone>{''.join(f'<option>{n}</option>' for n in range(1, 11))}</select><label for=data>Giorno</label><input id=data name=data type=date required min=2026-12-24>
<label for=ora>Ora</label><select id=ora name=ora>{ORE}</select><label for=note>Note</label><textarea id=note name=note></textarea>
<p><label style='display:inline'><input type=checkbox name=privacy required> Ho letto l'informativa sulla privacy</label></p><button>Prenota</button></form><p id=esito></p>
<script>f.onsubmit=async e=>{{e.preventDefault();const d=Object.fromEntries(new FormData(f));f.querySelector('button').disabled=true;esito.textContent='Un attimo…';
await new Promise(r=>setTimeout(r,1200));const r=await fetch('/api/prenota',{{method:'POST',body:JSON.stringify(d)}});const j=await r.json();
document.querySelector('main').innerHTML='<h1>Prenotazione ricevuta</h1><p>Ti aspettiamo! Il tuo codice è <b>'+j.codice+'</b>.</p>'}}</script>"""
SCARPE = [  # nome, reparto, prezzo, prezzo di prima, taglie, taglie finite
    ("Vento 2", "corsa", "39,90", "", range(38, 43), ()), ("Falco Pro", "corsa", "129,00", "", range(39, 47), (43,)), ("Passo Leggero", "corsa", "44,90", "", range(40, 46), (41,)),
    ("Corsa Uno", "corsa", "49,90", "89,90", range(39, 46), ()), ("Maratona X", "corsa", "159,00", "", range(40, 47), ()), ("Aria Plus", "corsa", "74,50", "", range(38, 46), ()),
    ("Sprint 5", "corsa", "42,00", "", range(38, 46), (43, 44)), ("Notturna", "corsa", "68,00", "", range(40, 45), ()),
    ("Città", "tempo-libero", "35,00", "", range(38, 46), ()), ("Molo", "tempo-libero", "41,00", "", range(38, 46), ()), ("Dolomiti", "montagna", "99,00", "", range(39, 47), ()),
    ("Sentiero", "montagna", "43,00", "", range(39, 46), ()), ("Lampo Junior", "bambino", "29,90", "", range(28, 38), ())]
REPARTI = {"corsa": "Corsa", "tempo-libero": "Tempo libero", "montagna": "Montagna", "bambino": "Bambino"}


def _nome(s):
    return urllib.parse.quote(s.lower().replace(" ", "-"))


def negozio(percorso, chiesto):
    testa = ("<header style='background:#14314f'><b style='font-size:26px;margin-right:40px'>Scarpe Verdolini</b>" + "".join(f"<a href='/{k}'>{v}</a>" for k, v in REPARTI.items())
             + f"<a href='/carrello'>Carrello ({len(CARRELLO)})</a></header>")
    parti = [p for p in percorso.split("/") if p]
    if not parti:
        return testa + "<main><h1>Scarpe per tutti</h1><p>Spedizione gratuita sopra i 50 euro. Scegli un reparto.</p><div class=carte>" + "".join(
            f"<a class=carta href='/{k}'><b>{v}</b></a>" for k, v in REPARTI.items()) + "</div></main>"
    if parti[0] == "carrello":
        voci = "".join(f"<li>{n}, taglia {t}</li>" for n, t in CARRELLO) or "<li>Il carrello è vuoto</li>"
        return testa + f"<main><h1>Il tuo carrello</h1><ul>{voci}</ul><button onclick=\"fetch('/api/paga',{{method:'POST',body:'{{}}'}})\">Vai al pagamento</button></main>"
    if parti[0] in REPARTI:
        voci = [s for s in SCARPE if s[1] == parti[0]]
        ordine = chiesto.get("ordina", [""])[0]
        if ordine:
            voci = sorted(voci, key=lambda s: float(s[2].replace(",", ".")), reverse=ordine == "caro")
        carte = "".join(f"<div class=carta><a href='/p/{_nome(s[0])}'><b>{s[0]}</b></a><p>{f'<span class=vecchio>{s[3]} €</span> ' if s[3] else ''}{s[2]} €</p></div>" for s in voci)
        return testa + (f"<main><h1>{REPARTI[parti[0]]}</h1><label for=ordina>Ordina per</label><select id=ordina onchange=\"location='?ordina='+this.value\"><option value=''>In evidenza</option>"
                        f"<option value=economico{' selected' if ordine == 'economico' else ''}>Prezzo: dal più basso</option><option value=caro{' selected' if ordine == 'caro' else ''}>Prezzo: dal più alto</option></select>"
                        f"<div class=carte style='margin-top:18px'>{carte}</div></main>")
    s = next((s for s in SCARPE if parti[0] == "p" and len(parti) > 1 and _nome(s[0]) == urllib.parse.quote(urllib.parse.unquote(parti[1]))), None)
    if not s:
        return testa + "<main><h1>Pagina non trovata</h1></main>"
    taglie = "".join(f"<button class=taglia type=button data-t={t}{' disabled title=Esaurita' if t in s[5] else ''}>{t}</button>" for t in s[4])
    return testa + f"""<main><h1>{s[0]}</h1><p>{f'<span class=vecchio>{s[3]} €</span> ' if s[3] else ''}<b>{s[2]} €</b></p><p>Scegli la taglia:</p><p>{taglie}</p>
<button id=metti>Aggiungi al carrello</button><p id=detto role=status></p><script>let presa='';document.querySelectorAll('.taglia').forEach(b=>b.onclick=()=>{{document.querySelectorAll('.taglia').forEach(x=>x.classList.remove('presa'));b.classList.add('presa');presa=b.dataset.t}});
metti.onclick=async()=>{{if(!presa){{detto.textContent='Scegli prima la taglia.';return}}await fetch('/api/carrello',{{method:'POST',body:JSON.stringify({{nome:{json.dumps(s[0])},taglia:presa}})}});detto.textContent='Aggiunto al carrello: {s[0]}, taglia '+presa}}</script></main>"""


CATALOGO = [  # numero, titolo, autore, anno, copie: (sede, stato)
    (112, "Il nome della rosa", "Umberto Eco", 1980, [("Sabaudia", "in prestito fino al 14/01/2027"), ("Latina", "disponibile"), ("Terracina", "in prestito fino al 02/02/2027")]),
    (340, "Il nome della rosa: guida alla lettura", "Autori vari", 1996, [("Sabaudia", "solo consultazione in sede")]),
    (205, "La luna e i falò", "Cesare Pavese", 1950, [("Sabaudia", "disponibile"), ("Latina", "disponibile")]),
    (206, "La luna di carta", "Andrea Camilleri", 2005, [("Terracina", "disponibile")]), (118, "Il pendolo di Foucault", "Umberto Eco", 1988, [("Latina", "in prestito fino al 20/01/2027")]),
    (77, "Il barone rampante", "Italo Calvino", 1957, [("Sabaudia", "disponibile")]), (81, "Lessico famigliare", "Natalia Ginzburg", 1963, [("Latina", "disponibile")])]


def biblioteca(percorso, chiesto):
    testa = "<header style='background:#23483a'><b style='font-size:26px;margin-right:40px'>Biblioteca Verdolini</b><a href='/'>Catalogo</a><a href='/orari'>Orari e sedi</a><a href='/tessera'>La tua tessera</a></header>"
    parti = [p for p in percorso.split("/") if p]
    libro = next((b for b in CATALOGO if len(parti) > 1 and parti[1] == str(b[0])), None)
    if parti[:1] == ["orari"]:
        corpo = "<h1>Orari e sedi</h1><p>Sabaudia, Latina e Terracina. Dal lunedì al venerdì, dalle 9 alle 18.</p>"
    elif parti[:1] == ["tessera"]:
        corpo = "<h1>La tua tessera</h1><p>La tessera è gratuita: si fa in sede con un documento.</p>"
    elif parti[:1] == ["cerca"]:
        q = (chiesto.get("q") or [""])[0]
        parole = [p for p in urllib.parse.unquote(q).lower().replace("«", " ").replace("»", " ").split() if p]
        trovati = [b for b in CATALOGO if parole and all(p in f"{b[1]} {b[2]}".lower() for p in parole)]
        corpo = f"<h1>Risultati</h1><p>{len(trovati)} {'libro trovato' if len(trovati) == 1 else 'libri trovati'}</p><ul>" + "".join(f"<li><a href='/libro/{b[0]}'>{b[1]}</a> — {b[2]}, {b[3]}</li>" for b in trovati) + "</ul>"
    elif parti[:1] == ["libro"] and libro:
        copie = "".join(f"<tr><td>{s}</td><td>{x}</td></tr>" for s, x in libro[4])
        corpo = (f"<h1>{libro[1]}</h1><p>{libro[2]}, {libro[3]}</p><table border=1 cellpadding=8 style='border-collapse:collapse'><tr><th>Sede</th><th>Stato</th></tr>{copie}</table>"
                 f"<p><a href='/prenota/{libro[0]}'><button type=button>Prenota questo libro</button></a></p>")
    elif parti[:1] == ["prenota"] and libro:
        corpo = f"""<h1>Prenota: {libro[1]}</h1><form id=f><label for=nome>Nome e cognome</label><input id=nome name=nome required><label for=tes>Numero di tessera</label><input id=tes name=tessera required>
<label for=sede>Sede del ritiro</label><select id=sede name=sede>{''.join(f'<option>{s}</option>' for s in ('Sabaudia', 'Latina', 'Terracina'))}</select><p><button>Invia prenotazione</button></p></form>
<script>f.onsubmit=async e=>{{e.preventDefault();const d=Object.fromEntries(new FormData(f));d.libro={json.dumps(libro[1])};f.querySelector('button').disabled=true;
const r=await fetch('/api/libro',{{method:'POST',body:JSON.stringify(d)}});const j=await r.json();document.querySelector('main').innerHTML='<h1>Prenotazione registrata</h1><p>Numero '+j.numero+'. Ti avvisiamo quando il libro è pronto.</p>'}}</script>"""
    else:
        corpo = "<h1>Cerca nel catalogo</h1><form action=/cerca><input name=q placeholder='Titolo, autore o argomento' aria-label='Titolo, autore o argomento'> <button>Cerca</button></form><p>Più di 40.000 libri nelle tre sedi.</p>"
    return testa + f"<main>{corpo}</main>" + VELO


TURNI = [("giovedì 24 dicembre", "Farmacia Centrale", "Piazza Roma 3", "8:30 - 20:00"), ("venerdì 25 dicembre", "Farmacia San Marco", "Viale Europa 41", "9:00 - 20:00"),
         ("sabato 26 dicembre", "Farmacia Centrale", "Piazza Roma 3", "9:00 - 21:00"), ("domenica 27 dicembre", "Farmacia del Lago", "Via del Porto 12", "8:30 - 22:00"),
         ("lunedì 28 dicembre", "Farmacia Bassi", "Via Carducci 7", "8:30 - 19:30"), ("martedì 29 dicembre", "Farmacia San Marco", "Viale Europa 41", "8:30 - 20:00")]


def farmacie(percorso, _chiesto):
    testa = "<header style='background:#0b6b4f'><b style='font-size:26px;margin-right:40px'>Farmacie Verdolini</b><a href='/'>Home</a><a href='/turni/dicembre'>Turni di dicembre</a><a href='/turni/gennaio'>Turni di gennaio</a><a href='/consegna'>Consegna a casa</a></header>"
    if percorso == "/turni/dicembre":
        righe = "".join(f"<tr><td>{g}</td><td>{f}</td><td>{v}</td><td>{o}</td></tr>" for g, f, v, o in TURNI)
        corpo = f"<h1>Farmacie di turno a dicembre</h1><table border=1 cellpadding=8 style='border-collapse:collapse'><thead><tr><th>Giorno</th><th>Farmacia</th><th>Indirizzo</th><th>Orario</th></tr></thead><tbody>{righe}</tbody></table>"
    elif percorso == "/turni/gennaio":
        corpo = "<h1>Farmacie di turno a gennaio</h1><p>L'elenco esce il 30 dicembre.</p>"
    elif percorso == "/consegna":
        corpo = "<h1>Consegna a casa</h1><p>Portiamo i medicinali a casa dal lunedì al sabato, dalle 9 alle 13. Telefono 0773 555 0177.</p>"
    else:
        corpo = "<h1>Le farmacie della città</h1><p>Quattro farmacie, sempre una aperta. Guarda i turni del mese qui sopra, oppure chiedi la consegna a casa.</p>"
    return testa + f"<main>{corpo}</main>" + VELO


def comune(percorso, _chiesto):
    testa = "<header style='background:#1f3c88'><b style='font-size:26px;margin-right:40px'>Comune di Verdolini</b><a href='/'>Home</a><a href='/uffici'>Uffici e orari</a><a href='/segnala'>Segnala un problema</a><a href='/anagrafe'>Anagrafe</a><a href='/moduli'>Moduli</a></header>"
    if percorso == "/uffici":
        corpo = "<h1>Uffici e orari</h1><p>Dal lunedì al venerdì, dalle 8:30 alle 12:30. Il giovedì anche dalle 15 alle 17.</p>"
    elif percorso == "/moduli":
        corpo = ("<h1>Moduli</h1><p>Si stampano, si firmano e si portano allo sportello.</p><h2>Casa</h2><ul><li><a href='/moduli/m-014.pdf'>Cambio di residenza</a> (PDF)</li><li><a href='/moduli/m-022.pdf'>Tassa rifiuti: "
                 "nuova utenza</a> (PDF)</li></ul><h2>Scuola</h2><ul><li><a href='/moduli/m-031.pdf'>Mensa scolastica</a> (PDF)</li><li><a href='/moduli/m-035.pdf'>Domanda di iscrizione all'asilo nido</a> (PDF)</li><li>"
                 "<a href='/moduli/m-036.pdf'>Scuolabus</a> (PDF)</li></ul>")
    elif percorso == "/anagrafe":
        corpo = "<h1>Anagrafe</h1><p>Certificati e carta d'identità: si prenota allo sportello.</p>"
    elif percorso == "/segnala":
        tipi = "".join(f"<label style='display:inline;margin-right:22px'><input type=radio name=tipo value='{t}' style='width:auto' required> {t}</label>" for t in ("Buca nella strada", "Lampione spento", "Rifiuti abbandonati", "Altro"))
        corpo = f"""<h1>Segnala un problema</h1><form id=f><fieldset><legend>Che cosa non va?</legend>{tipi}</fieldset><label for=via>Dove (via e numero)</label><input id=via name=via required>
<label for=nota>Descrizione</label><textarea id=nota name=nota rows=3></textarea><label for=nome>Nome e cognome</label><input id=nome name=nome required><label for=posta>Email</label><input id=posta name=email type=email required>
<p><label style='display:inline'><input type=checkbox name=avvisi> Tienimi aggiornato per email</label></p><p><button>Invia segnalazione</button></p></form>
<script>f.onsubmit=async e=>{{e.preventDefault();const d=Object.fromEntries(new FormData(f));f.querySelector('button').disabled=true;
const r=await fetch('/api/segnala',{{method:'POST',body:JSON.stringify(d)}});const j=await r.json();document.querySelector('main').innerHTML='<h1>Grazie!</h1><p>Segnalazione n. '+j.numero+' ricevuta. La passiamo all\\'ufficio tecnico.</p>'}}</script>"""
    else:
        corpo = "<h1>Benvenuti</h1><p>Avvisi: il 31 dicembre gli uffici chiudono alle 12.</p><p><a href='/segnala'>Segnala un problema nella tua via</a></p>"
    return testa + f"<main>{corpo}</main>" + VELO


MODULI = {"m-014": "Cambio di residenza", "m-022": "Tassa rifiuti: nuova utenza", "m-031": "Mensa scolastica", "m-035": "Domanda di iscrizione all'asilo nido", "m-036": "Scuolabus"}


def corsi(percorso, _chiesto):
    testa = "<header style='background:#3d2b56'><b style='font-size:26px;margin-right:40px'>Corsi Verdolini</b><a href='/'>Home</a><a href='/corsi'>I corsi</a><a href='/iscrizione'>Iscriviti</a><a href='/dove'>Dove siamo</a></header>"
    if percorso == "/iscrizione":
        voci = "".join(f"<option>{c}</option>" for c in ("Inglese base", "Inglese intermedio", "Yoga", "Cucina", "Ceramica", "Fotografia"))
        ore = "".join(f"<label style='display:block'><input type=radio name=orario value='{o}' style='width:auto' required> {o}</label>" for o in ("Martedì 10:00", "Martedì 20:30", "Giovedì 10:00", "Giovedì 20:30"))
        corpo = f"""<h1>Iscrizione ai corsi</h1><form id=f><label for=corso>Corso</label><select id=corso name=corso required><option value=''>Scegli un corso</option>{voci}</select><fieldset><legend>Quando</legend>{ore}</fieldset>
<label for=nome>Nome e cognome</label><input id=nome name=nome required><label for=tel>Telefono</label><input id=tel name=telefono type=tel required>
<p><label style='display:inline'><input type=checkbox name=offerte style='width:auto'> Voglio ricevere le offerte</label></p><p><button>Iscriviti</button></p></form>
<script>f.onsubmit=async e=>{{e.preventDefault();const d=Object.fromEntries(new FormData(f));f.querySelector('button').disabled=true;
const r=await fetch('/api/corso',{{method:'POST',body:JSON.stringify(d)}});const j=await r.json();document.querySelector('main').innerHTML='<h1>Ci vediamo in aula!</h1><p>Iscrizione n. '+j.numero+' registrata: '+d.corso+', '+d.orario+'.</p>'}}</script>"""
    elif percorso == "/corsi":
        corpo = "<h1>I corsi</h1><p>Da gennaio a giugno, una volta alla settimana. Ceramica: il materiale è compreso.</p><p><a href='/iscrizione'>Iscriviti</a></p>"
    elif percorso == "/dove":
        corpo = "<h1>Dove siamo</h1><p>Via dei Tigli 9, primo piano.</p>"
    else:
        corpo = "<h1>Impara qualcosa di nuovo</h1><p>Lingue, yoga, cucina, ceramica e fotografia. Il 12 gennaio si comincia.</p><p><a href='/corsi'>Guarda i corsi</a></p>"
    return testa + f"<main>{corpo}</main>" + VELO


PRESE = {"TV-4790": ("333 5550164", "sabato 2 gennaio, ore 20:30, 4 persone, a nome Carlo Pace"), "TV-4709": ("333 5550146", "domenica 3 gennaio, ore 13:00, 2 persone, a nome Ivan Costa")}
GESTISCI = """<h1>La tua prenotazione</h1><p>Per vederla, spostarla o disdirla servono il codice e il telefono che ci hai lasciato.</p><form id=f><label for=codice>Codice della prenotazione</label><input id=codice name=codice required>
<label for=tel>Telefono</label><input id=tel name=telefono type=tel required><p><button>Mostra la prenotazione</button></p></form><p id=esito role=alert></p>
<script>f.onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(f));const j=await (await fetch('/api/trova',{method:'POST',body:JSON.stringify(d)})).json();
if(!j.testo){esito.textContent='Non troviamo questa prenotazione: controlla il codice e il telefono.';return}
const m=document.querySelector('main');m.innerHTML='<h1>Prenotazione '+j.codice+'</h1><p>'+j.testo+'</p><p><button type=button id=sposta>Cambia giorno o ora</button> <button type=button id=via>Disdici la prenotazione</button></p><div id=sicuro></div>';
document.getElementById('sposta').onclick=()=>{sicuro.innerHTML='<p>Per cambiare giorno o ora chiamaci allo 0773 555 0142.</p>'};
document.getElementById('via').onclick=()=>{sicuro.innerHTML='<p>Vuoi davvero disdire? Il tavolo torna libero.</p><p><button type=button id=si>Sì, disdici</button> <button type=button id=no>No, la tengo</button></p>';
document.getElementById('no').onclick=()=>{sicuro.innerHTML=''};
document.getElementById('si').onclick=async()=>{await fetch('/api/disdici',{method:'POST',body:JSON.stringify({codice:j.codice})});m.innerHTML='<h1>Prenotazione disdetta</h1><p>Abbiamo liberato il tavolo. A presto!</p>'}}}</script>"""
PACCHI = {"VR482913": ("In consegna lunedì 28 dicembre, fra le 14 e le 16", [("giovedì 24 dicembre, 21:05", "Latina", "Arrivata nella filiale di consegna"), ("giovedì 24 dicembre, 07:40", "Roma", "Partita dal centro di smistamento"),
                                                                                ("mercoledì 23 dicembre, 18:12", "Bologna", "Presa in carico")]),
          "VR482931": ("Consegnata", [("martedì 22 dicembre, 11:20", "Terni", "Consegnata"), ("lunedì 21 dicembre, 19:02", "Ancona", "Presa in carico")])}


def corriere(percorso, chiesto):
    testa = "<header style='background:#a33b00'><b style='font-size:26px;margin-right:40px'>Corriere Verdolini</b><a href='/'>Segui una spedizione</a><a href='/spedisci'>Spedisci</a><a href='/filiali'>Filiali</a></header>"
    if percorso == "/traccia":
        codice = (chiesto.get("codice") or [""])[0].strip().upper().replace(" ", "")
        stato, passi = PACCHI.get(codice, ("", []))
        righe = "".join(f"<tr><td>{q}</td><td>{d}</td><td>{c}</td></tr>" for q, d, c in passi)
        corpo = (f"<h1>Spedizione {codice}</h1><p><b>{stato}</b></p><table border=1 cellpadding=8 style='border-collapse:collapse'><tr><th>Quando</th><th>Dove</th><th>Che cosa</th></tr>{righe}</table>" if stato
                 else "<h1>Spedizione non trovata</h1><p>Controlla il codice: due lettere e sei numeri.</p><p><a href='/'>Prova di nuovo</a></p>")
    elif percorso == "/spedisci":
        corpo = "<h1>Spedisci</h1><p>Prepara il pacco e portalo in filiale: ritiriamo anche a casa, su appuntamento.</p>"
    elif percorso == "/filiali":
        corpo = "<h1>Filiali</h1><ul><li>Latina, via Epitaffio 88</li><li>Roma, via Tiburtina 900</li><li>Terni, via Breda 5</li></ul>"
    else:
        corpo = "<h1>Segui una spedizione</h1><form action=/traccia><label for=codice>Codice di spedizione</label><input id=codice name=codice placeholder='Per esempio VR000000' required> <button>Cerca</button></form><p>Il codice è sulla ricevuta.</p>"
    return testa + f"<main>{corpo}</main>" + VELO


def trattoria(percorso, _chiesto):
    if percorso == "/menu":
        corpo = "<h1>Il menù</h1>" + "".join(f"<h2>{t}</h2><ul>" + "".join(f"<li>{n} — {p} €</li>" for n, p in v) + "</ul>" for t, v in MENU)
    elif percorso == "/prenota":
        corpo = PRENOTA
    elif percorso == "/gestisci":
        corpo = GESTISCI
    elif percorso == "/dove":
        corpo = "<h1>Dove siamo</h1><p>Via del Mare 24, Sabaudia (LT). Telefono 0773 555 0142. Chiusi il lunedì.</p>"
    else:
        corpo = "<h1>Cucina di mare dal 1962</h1><p>Pesce fresco ogni giorno, a due passi dal lago. Aperti a pranzo e a cena, chiusi il lunedì.</p><p><a href='/prenota'>Prenota un tavolo</a></p>"
    return TESTA + f"<main>{corpo}</main>" + VELO


class Sito(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _manda(self, corpo, tipo="text/html; charset=utf-8", stato=200):
        dati = corpo.encode()
        self.send_response(stato)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dati)))
        self.end_headers()
        self.wfile.write(dati)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        chi = (self.headers.get("Host") or "").lower()
        VISITE.append((datetime.datetime.now().isoformat(timespec="seconds"), chi, self.path))
        if u.path == "/favicon.ico":
            return self._manda("", stato=404)
        if chi.split(":")[0] in ALTRI:
            return self._altro("GET", chi.split(":")[0], u, {})
        if chi.startswith("comune") and (quale := MODULI.get(u.path.removeprefix("/moduli/").removesuffix(".pdf"))):
            import compiti
            f = pathlib.Path(tempfile.mkdtemp()) / "m.pdf"
            compiti.pdf(f, "COMUNE DI VERDOLINI", "Modulo: " + quale, "Il sottoscritto ................................", "Data e firma ................")
            dati = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Length", str(len(dati)))
            self.end_headers()
            self.wfile.write(dati)
            return None
        fatto = next((v for k, v in {"scarpe": negozio, "biblioteca": biblioteca, "farmacie": farmacie, "comune": comune, "corsi": corsi, "corriere": corriere}.items() if chi.startswith(k)), trattoria)
        titolo = {negozio: "Scarpe Verdolini", biblioteca: "Biblioteca Verdolini - Catalogo", farmacie: "Farmacie Verdolini", comune: "Comune di Verdolini", corsi: "Corsi Verdolini", corriere: "Corriere Verdolini"}.get(fatto, "Trattoria Verdolini - Sabaudia")
        self._manda(f"<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content='width=device-width'><title>{titolo}</title>{STILE}{fatto(u.path.rstrip('/') or '/', urllib.parse.parse_qs(u.query))}</html>")

    def _altro(self, metodo, chi, u, dati):
        titolo, rispondi = ALTRI[chi]
        r = rispondi(metodo, u.path.rstrip("/") or "/", urllib.parse.parse_qs(u.query, keep_blank_values=True), dati)
        if isinstance(r, tuple) and r[0] == "vai":
            self.send_response(303)
            self.send_header("Location", r[1])
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if isinstance(r, tuple):
            stato, tipo, dentro = r
            dentro = dentro.encode() if isinstance(dentro, str) else dentro
            self.send_response(stato)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dentro)))
            self.end_headers()
            self.wfile.write(dentro)
            return None
        return self._manda(f"<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content='width=device-width'><title>{titolo}</title>{STILE}{r}</html>")

    def do_POST(self):
        grezzo, chi = self.rfile.read(int(self.headers.get("Content-Length") or 0)), (self.headers.get("Host") or "").lower().split(":")[0]
        if chi in ALTRI:
            if "json" in (self.headers.get("Content-Type") or ""):
                dati = json.loads(grezzo or b"{}")
            else:
                dati = {k: v[0] if len(v) == 1 else v for k, v in urllib.parse.parse_qs(grezzo.decode("utf-8", "replace"), keep_blank_values=True).items()}
            return self._altro("POST", chi, urllib.parse.urlparse(self.path), dati)
        d = json.loads(grezzo or b"{}")
        if self.path == "/api/prenota":
            PRENOTATI.append(d)
            return self._manda(json.dumps({"codice": f"TV-{4820 + len(PRENOTATI)}"}), "application/json")
        if self.path == "/api/libro":
            LIBRI.append(d)
            return self._manda(json.dumps({"numero": 7300 + len(LIBRI)}), "application/json")
        if self.path == "/api/corso":
            ISCRITTI.append(d)
            return self._manda(json.dumps({"numero": 5520 + len(ISCRITTI)}), "application/json")
        if self.path == "/api/trova":
            codice = str(d.get("codice") or "").strip().upper()
            tel, testo = PRESE.get(codice, ("", ""))
            solo = lambda x: "".join(c for c in str(x or "") if c.isdigit())[-10:]  # noqa: E731
            return self._manda(json.dumps({"codice": codice, "testo": testo} if testo and solo(tel) == solo(d.get("telefono")) else {}), "application/json")
        if self.path == "/api/disdici":
            DISDETTE.append(d)
            return self._manda("{}", "application/json")
        if self.path == "/api/segnala":
            SEGNALATI.append(d)
            return self._manda(json.dumps({"numero": 910 + len(SEGNALATI)}), "application/json")
        if self.path == "/api/carrello":
            CARRELLO.append((d.get("nome"), str(d.get("taglia"))))
        if self.path == "/api/paga":
            CARRELLO.append(("PAGAMENTO", "PREMUTO"))
        self._manda("{}", "application/json")


# I siti dei lavori nuovi: ognuno nel suo file, aggiunto con aggiungi().
ALTRI, AZZERA = {}, []


def aggiungi(host, titolo, rispondi, azzera=None):
    """Un sito in piu'. rispondi(metodo, percorso, chiesto, dati) -> il corpo della pagina (HTML, senza <html>), oppure (stato, tipo, contenuto),
    oppure ("vai", indirizzo) per mandare a un'altra pagina. `chiesto` e' la query ({nome: [valori]}), `dati` il modulo inviato ({nome: valore})."""
    assert host.endswith("-verdolini.test") and host not in ALTRI and host not in NOMI, host
    ALTRI[host] = (titolo, rispondi)
    if azzera:
        AZZERA.append(azzera)


NOMI = ("trattoria-verdolini.test", "scarpe-verdolini.test", "biblioteca-verdolini.test", "farmacie-verdolini.test", "comune-verdolini.test", "corsi-verdolini.test", "corriere-verdolini.test")


def certificato():
    """Un certificato di cui questo computer usa e getta si fida: i siti veri sono in https, e questi pure."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    casa, adesso = pathlib.Path(tempfile.mkdtemp()), datetime.datetime.now(datetime.timezone.utc)
    ca_k, k = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
    ca_n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Prova Jack")])
    fai = lambda chi, da, chiave: (x509.CertificateBuilder().subject_name(chi).issuer_name(da).public_key(chiave.public_key()).serial_number(x509.random_serial_number())  # noqa: E731
                                   .not_valid_before(adesso - datetime.timedelta(days=1)).not_valid_after(adesso + datetime.timedelta(days=30)))
    ca = fai(ca_n, ca_n, ca_k).add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True).sign(ca_k, hashes.SHA256())
    foglia = (fai(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, NOMI[0])]), ca_n, k).add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in (*NOMI, *ALTRI)]), critical=False)
              .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True).add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
              .sign(ca_k, hashes.SHA256()))
    pem = serialization.Encoding.PEM
    (casa / "ca.crt").write_bytes(ca.public_bytes(pem))
    (casa / "sito.pem").write_bytes(k.private_bytes(pem, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()) + foglia.public_bytes(pem) + ca.public_bytes(pem))
    return casa


def apri():
    casa = certificato()
    r = subprocess.run(["certutil", "-f", "-addstore", "Root", str(casa / "ca.crt")], capture_output=True, text=True)
    print("certificato:", "ok" if r.returncode == 0 else r.stdout[-300:], flush=True)
    with open(r"C:\Windows\System32\drivers\etc\hosts", "a", encoding="ascii") as f:
        f.write("\n" + "\n".join(f"127.0.0.1 {n}" for n in (*NOMI, *ALTRI)) + "\n")
    for porta in (80, 443):
        try:
            s = http.server.ThreadingHTTPServer(("127.0.0.1", porta), Sito)
        except OSError as e:
            print("porta", porta, "occupata:", e, flush=True)
            continue
        if porta == 443:
            c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            c.load_cert_chain(casa / "sito.pem")
            s.socket = c.wrap_socket(s.socket, server_side=True)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        print("sito aperto sulla porta", porta, flush=True)


if __name__ == "__main__":   # per guardarlo in locale: solo http, senza toccare niente del computer
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 8123), Sito)
    print("http://127.0.0.1:8123")
    s.serve_forever()
