"""Genera le pagine del sito di Jack (static/sito*.html) dai pezzi qui sotto e da corpo.html.

Uso (dalla cartella del progetto):  python scripts/sito/genera.py
Prima rifa' l'elenco delle novita' dalla storia di git (storico_novita.py), poi scrive le pagine.
ATTENZIONE: le pagine si possono anche cambiare a mano in static/. Prima di rigenerare, riporta qui quei
cambiamenti (git diff static/sito*.html dopo aver generato deve mostrare solo quello che volevi).
L'immagine dell'anteprima dei link si rifa' con: python scripts/sito/anteprima.py .
"""
import os
import re
import subprocess
import sys
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
os.chdir(os.path.dirname(os.path.dirname(D.rstrip("/"))))
subprocess.run([sys.executable, D + "storico_novita.py", D + "storico.json"], check=True, stdout=subprocess.DEVNULL)
corpo = open(D + 'corpo.html', encoding='utf-8').read()
team_app = corpo[corpo.index('    <div class="team-app vivo">'):corpo.index('  </div>\n</section>\n\n<!-- ══ Piani ══ -->')]
piani_carte = corpo[corpo.index('  <div class="piani">'):corpo.index('  <div class="uso">')]
uso = corpo[corpo.index('  <div class="uso">'):corpo.index('  <div class="domande">')]

FASCIA_SICURA = ('''<a class="fascia-sicura entra" href="/scopri/sicurezza"><span class="scudo"><svg class="i" viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/><polyline points="9 12 11 14 15 10"/></svg></span>'''
  '''<span class="fs-testo"><b>Jack lavora per te. Comandi sempre tu.</b><span>Il PC lo colleghi tu, niente parte senza il tuo OK, i tuoi dati restano tuoi.</span></span>'''
  '''<span class="fs-vai">Sicurezza e privacy</span></a>''')

# Prima di disegnare: «js» (le sezioni entrano con un movimento), «mio» e «paga» (chi usa gia' Jack su questo dispositivo:
# l'app lascia in jack-tessera solo da che giorno e con quale piano). Le due versioni dei testi le sceglie il CSS.
TESTA_SCRIPT = ("""<script>(()=>{const h=document.documentElement;h.classList.add("js");addEventListener("error",(e)=>{const s=e.target.src||"";if(s.includes("/sito.js"))h.classList.remove("js");if(s.includes("/sito-giornata.js"))h.classList.remove("viva")},true);try{const t=JSON.parse(localStorage.getItem("jack-tessera")||"null");"""
  """if(t&&t.g){h.classList.add("mio");if(t.p&&t.dal)h.classList.add("paga")}}catch{}})()</script>""")
# La giornata si muove solo se il dispositivo lo permette; senza, resta la versione ferma (tutta la pagina, in ordine).
VIVA_SCRIPT = """<script>if(!matchMedia("(prefers-reduced-motion: reduce)").matches)document.documentElement.classList.add("viva")</script>"""

def pagina(titolo, descr, attiva, contenuto, casa=False, percorso="", titolo_web=None,
           segnaposto="Es. «Fammi il preventivo per il bagno di Mario»"):
    """casa=True: la pagina iniziale (la giornata), che ha gia' la sua casella «Finisci tu la frase» al posto di quella finale.
    percorso: l'indirizzo della pagina (/scopri/...) per i motori di ricerca. titolo_web: il titolo nella scheda del browser."""
    voce = lambda k, n, u: f'<a href="{u}"{" class=\"attiva\" aria-current=\"page\"" if k == attiva else ""}>{n}</a>'
    mestieri = [("artigiani", "Artigiani", "/scopri/artigiani", "Preventivi dal furgone, clienti in ordine"),
                ("professionisti", "Professionisti", "/scopri/professionisti", "Documenti lunghi, posta e scadenze"),
                ("studenti", "Studenti", "/scopri/studenti", "Appunti, schede e interrogazioni"),
                ("attivita", "Negozi e ristoranti", "/scopri/attivita", "Social, recensioni e turni")]
    tendina_team = ('<a class="primo-team" href="/scopri/team"><b>Jack Team</b><small>Un Jack per tutta l\'azienda</small></a>'
                    '<span class="menu-per-titolo">Per il tuo lavoro</span>'
                    + ''.join(f'<a href="{u}"><b>{n}</b><small>{d}</small></a>' for k, n, u, d in mestieri))
    menu = (voce("funzioni", "Funzioni", "/scopri/funzioni")
            + f'<div class="menu-per{" attiva" if attiva in ("team", "per") else ""}"><button type="button" aria-expanded="false" aria-haspopup="true">Team<svg viewBox="0 0 24 24"><polyline points="6 9 12 15 18 9"/></svg></button><div class="menu-per-lista">{tendina_team}</div></div>'
            + voce("piani", "Piani", "/scopri/piani"))
    menu_tel = (voce("funzioni", "Funzioni", "/scopri/funzioni") + voce("team", "Team", "/scopri/team")
                + ''.join(f'<a class="piccola" href="{u}">{n}</a>' for k, n, u, d in mestieri)
                + voce("piani", "Piani", "/scopri/piani"))
    return f'''<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<script src="/static/lingua.js"></script>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#1b1b1b">
<title>{titolo_web or titolo}</title>
<meta name="description" content="{descr}">
{f'<link rel="canonical" href="{{{{SITO}}}}{percorso}">' if percorso else ''}
<meta property="og:type" content="website">{f'<meta property="og:url" content="{{{{SITO}}}}{percorso}">' if percorso else ''}
<meta property="og:site_name" content="Jack">
<meta property="og:title" content="{titolo}">
<meta property="og:description" content="{descr}">
<meta property="og:image" content="{{{{SITO}}}}/static/sito-img/anteprima.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Jack · Tu vivi. Jack lavora.">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/static/icons/jack-logo.webp">
<link rel="apple-touch-icon" href="/static/icons/jack-apple-180.png">
<link rel="stylesheet" href="/static/font/inter.css">
<link rel="stylesheet" href="/static/sito.css?v=39">
{TESTA_SCRIPT}{'<link rel="preload" href="/static/font/inter-latin.woff2?v=inter4" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="/static/sito-giornata.css?v=4">' + VIVA_SCRIPT if casa else ''}
</head>
<body>

<header class="testa" id="testa">
  <a class="marchio" href="/scopri"><img src="/static/icons/jack-logo.webp" alt="">Jack</a>
  <nav class="menu-sito" aria-label="Sito">{menu}<a href="/scarica">Scarica</a></nav>
  <nav>
    <a class="accedi solo-nuovi" href="/?modo=accedi">Accedi</a>
    <a class="pieno solo-nuovi" href="/?modo=registrati">Prova Jack</a><a class="pieno solo-miei" href="/">Apri Jack</a>
    <button type="button" class="apri-menu" id="apri-menu" aria-label="Menu" aria-expanded="false" aria-controls="tendina"><svg class="i" viewBox="0 0 24 24"><line x1="4" y1="8" x2="20" y2="8"/><line x1="4" y1="16" x2="20" y2="16"/></svg></button>
  </nav>
</header>
<nav class="tendina" id="tendina" aria-label="Sito" hidden>{menu_tel}<a href="/scarica">Scarica l'app</a><a class="solo-nuovi" href="/?modo=accedi">Accedi</a><a class="solo-miei" href="/">Apri Jack</a></nav>

{contenuto}
{'' if casa else f"""<!-- ══ Il primo lavoro ══ -->
<section class="finale entra">
  <h2>Cosa vuoi toglierti dalla lista oggi?</h2>
  <form class="casella-finale" id="primo" action="/" method="get">
    <input type="hidden" name="modo" value="registrati">
    <input id="primo-testo" autocomplete="off" placeholder="{segnaposto}" aria-label="Il primo lavoro per Jack">
    <button aria-label="Dallo a Jack"><svg class="i" viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg></button>
  </form>
  <small class="solo-nuovi">Gratis, senza carta.</small>
</section>
"""}
{FASCIA_SICURA if attiva != "sicurezza" else ""}
<footer class="piede legale">
  <div class="piede-su">
    <a class="piede-marchio" href="/scopri"><img src="/static/icons/jack-logo.webp" alt="">Jack · Tu vivi. Jack lavora.</a>
    <label class="lingua-sito" hidden><svg class="i" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg><select id="lingua-sito" aria-label="Lingua"></select></label>
  </div>
  <div class="piede-mappa">
    <nav aria-label="Jack per"><b>Per chi</b><a href="/scopri/artigiani">Artigiani</a><a href="/scopri/professionisti">Professionisti</a><a href="/scopri/studenti">Studenti</a><a href="/scopri/attivita">Negozi e ristoranti</a><a href="/scopri/team">Aziende</a></nav>
    <nav aria-label="Jack"><b>Jack</b><a href="/scopri/funzioni">Funzioni</a><a href="/scopri/piani">Piani</a><a href="/scopri/novita">Novità</a><a href="/scarica">Scarica l'app</a></nav>
    <nav aria-label="Aiuto e sicurezza"><b>Fiducia</b><a href="/scopri/sicurezza">Sicurezza e privacy</a><a href="/scopri/aiuto">Aiuto</a><a href="/scopri/aiuto?assistenza=1">Assistenza</a><a href="/stato">Jack funziona?</a><!--SCRIVICI--><!--/SCRIVICI--></nav>
    <nav aria-label="Informazioni legali"><b>Legale</b><a href="/note-legali">Note legali</a><a href="/privacy">Privacy</a><a href="/note-legali#cookie">Cookie</a><a href="/termini">Termini</a><a href="/vendita">Condizioni di vendita</a></nav>
  </div>
  <p class="piede-dati"><!--DATI_TITOLARE-->© 2026 Jack<!--/DATI_TITOLARE--> · <span>Jack è un'intelligenza artificiale e può sbagliare. Prezzi in euro, IVA inclusa.</span></p>
</footer>

{'' if casa else '<script src="/static/puntini-voce.js?v=3"></script>'}
{'<script src="/static/sito-paint.js?v=8"></script><script src="/static/sito-dispositivi.js?v=6"></script>' if attiva == 'funzioni' else ''}
{'<script src="/static/sito-giornata.js?v=5"></script>' if casa else ''}
{'<script src="/static/sito-assistenza.js?v=1"></script>' if attiva == 'aiuto' else ''}
<script src="/static/sito.js?v=20"></script>
</body>
</html>
'''

def sezione(occhiello, titolo, scuro, intro, dentro, seguito=None, id_=None):
    s = f'<section class="sezione entra"{f" id=\"{id_}\"" if id_ else ""}>\n  <span class="occhiello">{occhiello}</span>\n  <h2>{titolo} <span>{scuro}</span></h2>\n'
    if intro: s += f'  <p class="intro">{intro}</p>\n'
    s += dentro
    if seguito: s += f'  <a class="seguito" href="{seguito[1]}">{seguito[0]}</a>\n'
    return s + '</section>\n\n'

def riga(id_, occhiello, titolo, testo, punti, visuale, inversa=False, nota=None, vivo=True):
    li = ''.join(f'<li>{p}</li>' for p in punti)
    return f'''<section class="riga-f entra{' inversa' if inversa else ''}" id="{id_}">
  <div>
    <span class="occhiello">{occhiello}</span>
    <h2>{titolo}</h2>
    <p>{testo}</p>
{f'<ul class="punti-f">{li}</ul>' if li else ''}{f'<span class="piccolo">{nota}</span>' if nota else ''}
  </div>
  <div class="visuale{' vivo' if vivo else ''}">{visuale}</div>
</section>

'''



ICONE_TEL = ('<span class="tel-icone"><svg viewBox="0 0 18 12"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/>'
  '<rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>'
  '<svg viewBox="0 0 16 12"><path d="M8 11.5l2.4-2.9a3.6 3.6 0 0 0-4.8 0zM3.3 6.6a7 7 0 0 1 9.4 0l1.6-1.9a9.6 9.6 0 0 0-12.6 0zM.2 3a11.8 11.8 0 0 1 15.6 0" /></svg>'
  '<span class="batt"><i></i></span></span>')

def telefono(dentro, classe=""):
    return (f'<div class="tel tel-android {classe}" aria-hidden="true"><div class="tel-vetro">'
            f'<div class="tel-stato"><span class="tel-ora">9:41</span><span class="tel-cam"></span>{ICONE_TEL}</div>'
            f'{dentro}<div class="tel-home"></div></div></div>')

def computer(dentro, forza=""):
    """forza="win": sempre Windows (Paint c'e' solo li')."""
    return (f'<div class="pc-demo pc-win" {f"data-forza={chr(34)}{forza}{chr(34)}" if forza else ""} aria-hidden="true"><div class="pc-schermo">'
            '<div class="mac-menu"><svg viewBox="0 0 14 17"><path d="M11.6 9c0-2 1.7-3 1.8-3a3.9 3.9 0 0 0-3-1.7c-1.3-.1-2.5.8-3.2.8s-1.7-.8-2.8-.7A4.1 4.1 0 0 0 1 6.5c-1.5 2.6-.4 6.4 1 8.5.7 1 1.5 2.1 2.6 2.1s1.4-.7 2.7-.7 1.6.7 2.7.7 1.8-1 2.5-2a8.6 8.6 0 0 0 1.1-2.3A3.5 3.5 0 0 1 11.6 9zM9.5 2.8A3.6 3.6 0 0 0 10.4 0a3.7 3.7 0 0 0-2.4 1.2 3.4 3.4 0 0 0-.9 2.6 3 3 0 0 0 2.4-1z"/></svg>'
            '<b>Jack</b><span>Archivio</span><span>Modifica</span><span>Vista</span><span class="pc-ora">gio 9:41</span></div>'
            f'<div class="pc-desk">{dentro}</div>'
            '<div class="win-barra"><span class="wb-start"><i></i><i></i><i></i><i></i></span><span class="wb-cerca"></span>'
            '<span class="wb-app wb-jack"><img src="/static/icons/jack-logo.webp" alt=""></span><span class="wb-app wb-cartella"></span>'
            '<span class="pc-ora">9:41<small>20/12/2026</small></span></div>'
            '<div class="mac-dock"><i class="d1"></i><i class="d2"></i><img src="/static/icons/jack-logo.webp" alt=""><i class="d3"></i><i class="d4"></i></div>'
            '</div><div class="pc-base"></div></div>')

def finestra(titolo, dentro, classe=""):
    return (f'<div class="fin {classe}"><div class="fin-testa"><span class="semafori"><i></i><i></i><i></i></span>'
            f'<span class="fin-titolo">{titolo}</span><span class="fin-tasti"><i>&#8211;</i><i>&#9744;</i><i>&#10005;</i></span></div>{dentro}</div>')


import re
team_app = re.sub(r'<span class="schede-t">.*?</span></span>', '', team_app)
_i = team_app.index('<div class="barra-t">'); _j = team_app.index('</div>\n    </div>', team_app.index('<div class="flusso">'))
team_app = team_app[:_i] + """<div class="barra-t">Cantiere via Roma <small>· Gruppo</small></div>
      <div class="flusso">
        <div class="persona"><span class="av" style="background:#3a4a5a">GN</span><div><b>Giulia</b><p>Le piastrelle arrivano giovedì, non mercoledì. Avviso io il cliente.</p></div></div>
        <div class="persona"><span class="av" style="background:#4a3a5a">LB</span><div><b>Luca</b><p>Allora il bagno lo chiudiamo venerdì. La posa la seguo io.</p></div></div>
        <div class="persona"><span class="av">MR</span><div><b>Marco</b><p><span class="menz" dir="ltr">@Jack</span> fai il riassunto per chi non c'era</p></div></div>
        <div class="persona"><span class="av j"><img src="/static/icons/jack-logo.webp" alt=""></span><div><b>Jack</b><p>Piastrelle giovedì, bagno chiuso venerdì. Luca segue la posa, Giulia avvisa il cliente.</p></div></div>
        <div class="fattura bach"><span class="bach-ic"></span><div>Bacheca · Preventivo 2026/041 accettato<small>Mario Rossi l'ha accettato online, 1.808,40 €</small></div><span class="chip-x">Nuovo</span></div>
      """ + team_app[_j:]
# ═════════════ HOME ═════════════
# La giornata, «finisci tu la frase» e i piani in una riga: tutto in giornata.html (stile e movimento in static/sito-giornata.*)
home = open(D + 'giornata.html', encoding='utf-8').read()
def griglia(*schede):
    return '<div class="fiducia-g">' + ''.join(f'<div class="scheda-t"><h3>{t}</h3><p>{x}</p></div>' for t, x in schede) + '</div>'

IC_MESTIERE = {
  "artigiani": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
  "professionisti": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
  "studenti": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c2 2 10 2 12 0v-5"/>',
  "attivita": '<path d="M4 10h16l-1-5H5zM5 10v10h14V10M9 20v-5h6v5"/>',
}
def mestiere(k, titolo, testo):
    return (f'<a class="riquadro" href="/scopri/{k}"><span class="ic-r"><svg class="i" viewBox="0 0 24 24">{IC_MESTIERE[k]}</svg></span>'
            f'<h3>{titolo}</h3><p>{testo}</p><span class="vai">Scopri</span></a>')
# ═════════════ FUNZIONI ═════════════
# Il sito promette solo quello che e' acceso davvero: gli interruttori stanno in app/rotte_scarica.py (interruttori).
# Nomi: top, profondo, vendita, archivio, google, apple, posta, supporto, chiamata.
def se(nome, pezzo):
    """Questo pezzo c'e' solo quando «nome» e' acceso sul server."""
    return f'<!--SE:{nome}-->{pezzo}<!--/SE:{nome}-->'

def no(nome, pezzo):
    """Questo pezzo c'e' solo finche' «nome» e' spento."""
    return f'<!--NO:{nome}-->{pezzo}<!--/NO:{nome}-->'

def CTA_TEAM(classe="primo"):
    """Un Team nuovo parte pagando: finche' non si vende non si puo' creare, e il pulsante non promette niente."""
    return se("vendita", prova("Crea il tuo Team", classe, "/team", "Crea il tuo Team")) + no("vendita", f'<span class="bottone {classe} presto">In arrivo</span>')

def o_se(nome, acceso, spento):
    """Due versioni della stessa frase: ognuna nel suo <span>, cosi' si traduce da sola."""
    return se(nome, f'<span>{acceso}</span>') + no(nome, f'<span>{spento}</span>')

def prova(testo, classe="primo", dove="/", miei="Apri Jack"):
    """Il pulsante per chi e' nuovo. Chi usa gia' Jack su questo dispositivo vede il suo, che porta dentro (vedi sito.css)."""
    return (f'<a class="bottone {classe} solo-nuovi" href="/?modo=registrati">{testo}</a>'
            f'<a class="bottone {classe} solo-miei" href="{dove}">{miei}</a>')

def passo4(n, titolo, testo):
    return f'<div class="passo4"><span class="n4">{n}</span><h3>{titolo}</h3><p>{testo}</p></div>'

def scheda(titolo, testo, icona=""):
    return f'<div class="scheda-t">{icona}<h3>{titolo}</h3><p>{testo}</p></div>'

f = '''<section class="testata-pag">
  <h1>Tutto quello che fa Jack.</h1>
  <p>Cinque cose da vedere qui, e le altre in fondo.</p>
</section>

'''
f += riga("paint", "Paint", "Gli chiedi un disegno. Jack lo fa.",
  "Gli mandi una foto, o gli dici cosa vuoi vedere. Col PC acceso, anche se tu sei fuori casa, Jack lo dipinge in Paint col mouse, colore per colore, come un pittore.", [],
  '''<div class="paint-demo" id="paint-demo">
    <div class="pd-schede" role="tablist" aria-label="Esempi"><button type="button" role="tab" aria-selected="true">Da una foto</button><button type="button" role="tab" aria-selected="false">A voce</button></div>
    <div class="scena-disp">
''' + telefono('<div class="tel-testa"><svg class="i" viewBox="0 0 24 24"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg><b class="pd-chi">Jack</b><svg class="i" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg></div><div class="tel-chat pd-chat" aria-live="polite"></div><div class="pd-anteprima" hidden><canvas width="192" height="108"></canvas><small></small></div><div class="tel-casella"><svg class="i" viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg><span>Scrivi a Jack…</span><svg class="i tc-mic" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg><span class="tc-tasto"><svg class="i tc-onde" viewBox="0 0 24 24"><line x1="6" y1="9" x2="6" y2="15"/><line x1="10" y1="6" x2="10" y2="18"/><line x1="14" y1="8" x2="14" y2="16"/><line x1="18" y1="10" x2="18" y2="14"/></svg><svg class="i tc-invia" viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg></span></div>') + '''
''' + computer('''<div class="pw" aria-hidden="true"><div class="pw-scala">
  <div class="pw-desk"><div class="pw-paint">
    <div class="pw-titolo"><svg class="pw-ico" viewBox="0 0 24 24"><path d="M12 2.5c5.4 0 9.5 3.7 9.5 8.4 0 3.2-2.4 4.9-4.8 4.9h-1.9c-1 0-1.6.8-1.6 1.6 0 .4.2.8.4 1.1.3.4.5.8.5 1.3 0 1-.8 1.7-2.1 1.7-5.3 0-9.5-4.3-9.5-9.5S6.7 2.5 12 2.5z" fill="#f4f4f4" stroke="#b9b9b9" stroke-width=".8"/><circle cx="7.6" cy="11" r="1.7" fill="#e8484d"/><circle cx="10.4" cy="6.9" r="1.7" fill="#f6b73c"/><circle cx="15" cy="6.9" r="1.7" fill="#3aa757"/><circle cx="17.6" cy="11" r="1.7" fill="#2f7cf6"/></svg><span>Senza titolo - Paint</span><span class="pw-tasti"><i><svg viewBox="0 0 10 10"><path d="M1 5h8"/></svg></i><i><svg viewBox="0 0 10 10"><rect x="1.5" y="1.5" width="7" height="7" rx="1"/></svg></i><i><svg viewBox="0 0 10 10"><path d="M1.5 1.5l7 7M8.5 1.5l-7 7"/></svg></i></span></div>
    <div class="pw-menu"><span>File</span><span>Modifica</span><span>Visualizza</span><i class="pw-sep"></i><svg class="pw-i " viewBox="0 0 24 24"><path d="M9 14L4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/></svg><svg class="pw-i " viewBox="0 0 24 24"><path d="M15 14l5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/></svg><span class="pw-dx"><svg class="pw-i " viewBox="0 0 24 24"><path d="M12 4l8.5 4.5L12 13 3.5 8.5z"/><path d="M3.5 12.5L12 17l8.5-4.5"/></svg><svg class="pw-i " viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/></svg></span></div>
    <div class="pw-nastro">
      <div class="pw-g pw-poco"><div class="pw-in"><svg class="pw-i pw-big" viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="13" rx="1.5" stroke-dasharray="2.6 2.2"/></svg></div><small>Selezione</small></div>
      <div class="pw-g pw-poco"><div class="pw-in pw-2x2"><svg class="pw-i " viewBox="0 0 24 24"><path d="M7 3v14h14"/><path d="M3 7h14v14"/></svg><svg class="pw-i " viewBox="0 0 24 24"><rect x="3.5" y="9" width="11" height="11" rx="1"/><path d="M11 3.5h9.5V13"/><path d="M20 4l-6.5 6.5"/></svg><svg class="pw-i " viewBox="0 0 24 24"><path d="M20 12a8 8 0 1 1-2.4-5.7"/><path d="M20 4v4.5h-4.5"/></svg><svg class="pw-i " viewBox="0 0 24 24"><path d="M12 3v18" stroke-dasharray="2 2"/><path d="M9 7L4 17h5z"/><path d="M15 7l5 10h-5z"/></svg></div><small>Immagine</small></div>
      <div class="pw-g"><div class="pw-in pw-3x2"><span class="pw-matita"><svg class="pw-i " viewBox="0 0 24 24"><path d="M4 20l1.2-4.4L15.8 5a2 2 0 0 1 2.9 0l.3.3a2 2 0 0 1 0 2.9L8.4 18.8z"/><path d="M13.8 7l3.2 3.2"/></svg></span><svg class="pw-i " viewBox="0 0 24 24"><path d="M5 11.5l6.5-6.5 7 7-6.5 6.5a1.4 1.4 0 0 1-2 0l-5-5a1.4 1.4 0 0 1 0-2z"/><path d="M5 11.5h13.5"/><path d="M20 15.5s1.6 1.8 1.6 2.9a1.6 1.6 0 0 1-3.2 0c0-1.1 1.6-2.9 1.6-2.9z"/></svg><svg class="pw-i " viewBox="0 0 24 24"><path d="M6 6V4.5h12V6"/><path d="M12 4.5v15"/><path d="M9.5 19.5h5"/></svg><svg class="pw-i " viewBox="0 0 24 24"><path d="M8.5 19.5l-4-4a1.5 1.5 0 0 1 0-2.1l8.6-8.6a1.5 1.5 0 0 1 2.1 0l4 4a1.5 1.5 0 0 1 0 2.1l-7.5 7.5"/><path d="M8.5 19.5h11"/><path d="M8.2 9.7l6.1 6.1"/></svg><svg class="pw-i " viewBox="0 0 24 24"><path d="M14.5 5.5l4 4"/><path d="M16.8 3.6a2 2 0 0 1 2.8 2.8l-2 2-2.8-2.8z"/><path d="M15 8.8L7.2 16.6 5 19l2.4-2.2 7.8-7.8"/></svg><svg class="pw-i " viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/></svg></div><small>Strumenti</small></div>
      <div class="pw-g pw-poco"><div class="pw-in"><svg class="pw-i pw-big" viewBox="0 0 24 24"><path d="M18.5 3.5l2 2-8.3 8.3-2-2z"/><path d="M10 12c-2.3 0-4 1.6-4 3.8 0 1.6-.8 2.7-2.5 3.2 4 1 8.6.4 8.5-4.6"/></svg></div><small>Pennelli</small></div>
      <div class="pw-g pw-poco"><div class="pw-in pw-forme"><svg class="pw-f" viewBox="0 0 24 24"><path d="M4 20L20 4"/></svg><svg class="pw-f" viewBox="0 0 24 24"><path d="M4 18C6 6 18 18 20 6"/></svg><svg class="pw-f" viewBox="0 0 24 24"><ellipse cx="12" cy="12" rx="8" ry="6.5"/></svg><svg class="pw-f" viewBox="0 0 24 24"><rect x="4" y="6" width="16" height="12" rx=".5"/></svg><svg class="pw-f" viewBox="0 0 24 24"><rect x="4" y="6" width="16" height="12" rx="4"/></svg><svg class="pw-f" viewBox="0 0 24 24"><path d="M12 4l8 15H4z"/></svg><svg class="pw-f" viewBox="0 0 24 24"><path d="M4 20V6l8 14V4"/></svg><svg class="pw-f" viewBox="0 0 24 24"><path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"/></svg><svg class="pw-f" viewBox="0 0 24 24"><path d="M4 12h12M12 6l6 6-6 6"/></svg></div><small>Forme</small></div>
      <div class="pw-g pw-poco"><div class="pw-in"><svg class="pw-i pw-big" viewBox="0 0 24 24"><path d="M4 6h16" stroke-width="1"/><path d="M4 11h16" stroke-width="2"/><path d="M4 17h16" stroke-width="3.4"/></svg></div><small>Dimensioni</small></div>
      <div class="pw-g pw-col"><div class="pw-in"><span class="pw-c1"><i></i></span><span class="pw-c2"><i></i></span><span class="pw-tav"><i style="background:#000000"></i><i style="background:#7f7f7f"></i><i style="background:#880015"></i><i style="background:#ed1c24"></i><i style="background:#ff7f27"></i><i style="background:#fff200"></i><i style="background:#22b14c"></i><i style="background:#00a2e8"></i><i style="background:#3f48cc"></i><i style="background:#a349a4"></i><i style="background:#ffffff"></i><i style="background:#c3c3c3"></i><i style="background:#b97a57"></i><i style="background:#ffaec9"></i><i style="background:#ffc90e"></i><i style="background:#efe4b0"></i><i style="background:#b5e61d"></i><i style="background:#99d9ea"></i><i style="background:#7092be"></i><i style="background:#c8bfe7"></i></span><span class="pw-mod"></span></div><small>Colori</small></div>
    </div>
    <div class="pw-area"><div class="pw-foglio"><canvas class="pw-tela" width="480" height="320"></canvas><i class="pw-man"></i></div></div>
    <div class="pw-stato"><span class="pw-pos"><svg class="pw-i " viewBox="0 0 24 24"><path d="M12 3v4M12 17v4M3 12h4M17 12h4"/><circle cx="12" cy="12" r="1.2"/></svg><b>0, 0px</b></span><span><svg class="pw-i " viewBox="0 0 24 24"><rect x="4" y="6" width="16" height="12" rx="1" stroke-dasharray="2.4 2"/></svg></span><span><svg class="pw-i " viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="14" rx="1.2"/><path d="M4 9h16"/></svg>480 × 320px</span><span class="pw-zoom">100%<i><b></b></i></span></div>
  </div></div>
  <div class="pw-barra"><span class="pb-start"><i></i><i></i><i></i><i></i></span><span class="pb-cerca"><svg class="pw-i " viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/></svg></span><span class="pb-app pb-cartella"><i></i></span><span class="pb-app pb-paint"><svg class="pw-ico" viewBox="0 0 24 24"><path d="M12 2.5c5.4 0 9.5 3.7 9.5 8.4 0 3.2-2.4 4.9-4.8 4.9h-1.9c-1 0-1.6.8-1.6 1.6 0 .4.2.8.4 1.1.3.4.5.8.5 1.3 0 1-.8 1.7-2.1 1.7-5.3 0-9.5-4.3-9.5-9.5S6.7 2.5 12 2.5z" fill="#f4f4f4" stroke="#b9b9b9" stroke-width=".8"/><circle cx="7.6" cy="11" r="1.7" fill="#e8484d"/><circle cx="10.4" cy="6.9" r="1.7" fill="#f6b73c"/><circle cx="15" cy="6.9" r="1.7" fill="#3aa757"/><circle cx="17.6" cy="11" r="1.7" fill="#2f7cf6"/></svg></span><span class="pb-app pb-jack"><img src="/static/icons/jack-logo.webp" alt=""></span><span class="pb-ora">9:41<small>20/12/2026</small></span></div>
  <div class="jk"><div class="jk-alone"><i></i></div><div class="jk-bordo"><i></i></div>
    <div class="jk-scheda"><svg class="jk-orbita" viewBox="-17 -17 34 34"><g transform="rotate(-24)"><path d="M-10 0a10 4.1 0 0 1 20 0"/><circle class="jk-nucleo" r="2.7"/><path d="M-10 0a10 4.1 0 0 0 20 0"/><g class="jk-cometa"><circle r="2.3"/></g></g></svg><b class="jk-titolo">Apro Paint</b><small class="jk-tempo" data-no-traduci>0:00</small><span class="jk-stop"><i></i></span><span class="jk-frase">Per fermare Jack premi Esc</span><span class="jk-barra"><i></i></span></div></div>
  <div class="jk-cursore"><svg viewBox="-3 -3 24 27"><path d="M1.5 1.5v16.2l4.1-3.9 3 6.5 3.1-1.4-2.9-6.3h5.6z" fill="#2563eb" stroke="#2563eb" stroke-width="5" stroke-linejoin="round"/><path d="M1.5 1.5v16.2l4.1-3.9 3 6.5 3.1-1.4-2.9-6.3h5.6z" fill="#fff" stroke="#111" stroke-width="1.2" stroke-linejoin="round"/></svg></div>
  <span class="jk-onda"></span>
</div></div>''', forza='win') + '''
    </div>
    <p class="pd-nota">I tratti sono quelli veri che Jack fa col mouse, mostrati più veloci. Serve Plus, e un computer Windows acceso con Jack installato.</p>
  </div>''', vivo=False)
def bozza(stile, nome, posto):
    return (f'<button type="button" class="st-bozza" data-p="{posto}" data-nome="{nome}" aria-label="{nome}">'
            f'<img src="/static/sito-img/bozza-{stile}.webp" alt="" width="480" height="735" loading="lazy" decoding="async"></button>')

def anello(classe, da, alto):
    """Mezza orbita di Jack: una meta' sta dietro alla bozza scelta, l'altra davanti (come nella scheda dell'app)."""
    giro = 'd="M158 0A158 46 0 1 1 -158 0A158 46 0 1 1 158 0Z" pathLength="100"'
    return (f'<svg class="st-anello {classe}" viewBox="-180 -100 360 200" aria-hidden="true"><clipPath id="st-{classe}"><rect x="-180" y="{da}" width="360" height="{alto}"/></clipPath>'
            f'<g transform="rotate(-13)"><g clip-path="url(#st-{classe})"><path class="st-via" {giro}/><path class="st-fatta" {giro}/><path class="st-pianeta" {giro}/></g></g></svg>')

# Le tre bozze sono disegnate dal motore vero: scripts/sito/bozze.py
f += riga("siti", "Siti, app e giochi", "Gli dici cosa vuoi. Scegli fra tre bozze.",
  "Il sito del tuo ristorante, l'invito per una festa, un gioco per i bambini: lo chiedi in chat e Jack ti mostra tre bozze, che non costano niente. Ne scegli una, lui la finisce e ti dà il link da mandare. Le prenotazioni ti arrivano sul telefono.", [],
  f'''<div class="siti-demo" id="siti-demo">
    <p class="st-chiede">Fammi il sito della trattoria, col menu e le prenotazioni</p>
    <div class="st-scena">{anello("dietro", -90, 90)}{bozza("tovaglia", "Tovaglia", 0)}{bozza("lavagna", "Lavagna", 1)}{bozza("limoni", "Limoni", 2)}{anello("davanti", 0, 90)}
      <div class="notifica st-arrivo" aria-hidden="true"><img src="/static/icons/jack-logo.webp" alt=""><div><b>Nuova prenotazione</b><span class="nt-ora">Adesso</span><p data-no-traduci>27/12 · 20:30</p></div></div></div>
    <p class="st-nome">Tovaglia</p>
    <p class="st-passo"><span class="st-dice">Tocca quella che ti piace.</span></p>
  </div>''', vivo=False)
f += riga("voce", "Voce", "Parlagli. Ti risponde subito.",
  "Una conversazione a voce vera, nella tua lingua. Otto voci, ognuna col suo carattere: tocca un nome e senti come parla. Nell'app la cambi quando vuoi.", [],
  '<canvas class="puntini grande" id="puntini-voce" data-colori="#f4b6c8,#b7a6f0" data-stato="presenta" aria-hidden="true"></canvas><p class="detto" id="detto" aria-live="polite"></p><p class="chi-parla"><b id="nome-voce">Sofia</b> · <span id="tipo-voce">Dolce e tranquilla</span></p><button type="button" class="ascolta-voce" id="ascolta-voce"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg><span>Ascolta Sofia</span></button><div class="nomi" id="nomi" aria-label="Scegli una voce da ascoltare"></div>', vivo=False)
f += riga("memoria", "Memoria", "Te lo ricorda lui. All'ora giusta.",
  "Gli dici cosa ricordarti e quando: domani o tra un mese, a quell'ora ti arriva una notifica. Per una cosa importante ti fai chiamare: rispondi, e Jack te lo dice a voce. Si ricorda anche di te e di cosa stai facendo; quello che ricorda lo vedi e lo cancelli quando vuoi.", [],
  '''<div class="mem-demo" id="mem-demo">
    <div class="pd-schede" role="tablist" aria-label="Esempi"><button type="button" role="tab" aria-selected="true">Notifica</button><button type="button" role="tab" aria-selected="false">Chiamata</button></div>
''' + telefono('''<div class="tel-testa"><svg class="i" viewBox="0 0 24 24"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg><b>Jack</b><svg class="i" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg></div><div class="tel-chat mem-chat"></div><div class="tel-casella"><svg class="i" viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg><span class="mem-scrive">Scrivi a Jack…</span><svg class="i tc-mic" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg><span class="tc-tasto"><svg class="i tc-onde" viewBox="0 0 24 24"><line x1="6" y1="9" x2="6" y2="15"/><line x1="10" y1="6" x2="10" y2="18"/><line x1="14" y1="8" x2="14" y2="16"/><line x1="18" y1="10" x2="18" y2="14"/></svg><svg class="i tc-invia" viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg></span></div>
<div class="tel-blocco"><div class="tb-data"></div><div class="tb-ora">8:58</div><div class="tb-giorni"></div>
  <div class="notifica"><img src="/static/icons/jack-logo.webp" alt=""><div><b>Jack</b><span class="nt-ora">Adesso</span><p></p></div></div></div>
<div class="tel-chiamata"><div class="ch-sfondo"></div><span class="ch-sopra"><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg><span class="ch-tipo">Chiamata di Jack</span></span><div class="ch-logo"><img src="/static/icons/jack-logo.webp" alt=""></div><b class="ch-nome">Jack</b><span class="ch-stato">ti sta chiamando…</span><canvas class="puntini ch-puntini" data-colori="#ffb37a,#f2708a" data-stato="riposo"></canvas><p class="ch-detto"></p><div class="ch-comandi"><span><i><svg viewBox="0 0 24 24"><path d="M12 2.5a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0v-6a3 3 0 0 0-3-3z"/><path d="M18.5 10.5v1a6.5 6.5 0 0 1-13 0v-1M12 18v3.5M3 3l18 18"/></svg></i>Muto</span><span><i><svg viewBox="0 0 24 24"><circle cx="6" cy="5" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="5" r="1.5" fill="currentColor" stroke="none"/><circle cx="18" cy="5" r="1.5" fill="currentColor" stroke="none"/><circle cx="6" cy="10" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="10" r="1.5" fill="currentColor" stroke="none"/><circle cx="18" cy="10" r="1.5" fill="currentColor" stroke="none"/><circle cx="6" cy="15" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="15" r="1.5" fill="currentColor" stroke="none"/><circle cx="18" cy="15" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="20" r="1.5" fill="currentColor" stroke="none"/></svg></i>Tastierino</span><span class="on"><i><svg viewBox="0 0 24 24"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 8.8a4.5 4.5 0 0 1 0 6.4M18.3 6a8.5 8.5 0 0 1 0 12"/></svg></i>Vivavoce</span></div><div class="ch-tasti"><span class="ch-no"><i><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg></i>Rifiuta</span><span class="ch-si"><i><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg></i>Rispondi</span></div><div class="ch-scorri"><b><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg></b><span>scorri per rispondere</span></div><span class="ch-giu"><i><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg></i></span><span class="dito"></span></div>''', "tel-mem") + '''
  </div>''', vivo=False)
f += riga("code", "Jack Code", "Gli chiedi un lavoro. Lo fa sul tuo computer.",
  "Dal telefono gli scrivi cosa ti serve: Jack lavora sul tuo computer, nella cartella che scegli tu. Legge i tuoi file, fa i conti, prepara documenti, siti e programmi. Quanto fa da solo lo decidi tu: in Manuale ti chiede ogni modifica, in Auto fa il lavoro e ti chiede il permesso solo per i messaggi, i comandi insoliti e le cose rischiose.", [],
  '''<div class="jc-demo" id="jc-demo"><div class="scena-disp">
''' + telefono('''<div class="tel-testa"><svg class="i" viewBox="0 0 24 24"><line x1="4" y1="7" x2="20" y2="7"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="17" x2="20" y2="17"/></svg><b>Jack</b><svg class="i" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg></div><div class="tel-chat jc-chat"></div><div class="tel-casella"><svg class="i" viewBox="0 0 24 24"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg><span class="jc-scrive">Scrivi a Jack…</span><svg class="i tc-mic" viewBox="0 0 24 24"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg><span class="tc-tasto"><svg class="i tc-onde" viewBox="0 0 24 24"><line x1="6" y1="9" x2="6" y2="15"/><line x1="10" y1="6" x2="10" y2="18"/><line x1="14" y1="8" x2="14" y2="16"/><line x1="18" y1="10" x2="18" y2="14"/></svg><svg class="i tc-invia" viewBox="0 0 24 24"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg></span></div><span class="dito"></span>''') + computer(finestra("Jack", '''<div class="jc-vano"><div class="jc-scala"><div class="app jc-app"><div class="app-corpo">
  <aside class="lat">
    <div class="nome"><img src="/static/icons/jack-logo.webp" alt="">Jack</div>
    <div class="interr"><span>Chat</span><span>Code</span></div>
    <div class="voce-lat"><svg class="i" viewBox="0 0 24 24"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>Nuova sessione</div>
    <div class="voce-lat"><svg class="i" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.6" y2="16.6"/></svg>Cerca</div>
    <div class="gruppo">Lavori</div>
    <div class="sess attiva">Preventivo bagno Rossi</div><div class="sess">Listino nuovo 2026</div>
    <div class="gruppo">Nessuna cartella</div>
    <div class="sess">Sito della ditta</div>
    <div class="pcs"><i></i>PC1 · in linea</div>
  </aside>
  <div class="centro">
    <div class="centro-testa"><span>Preventivo bagno Rossi</span><small>PC1 · Lavori</small></div>
    <div class="conv jc-conv"></div>
    <div class="casella-pc"><span>Scrivi a Jack…</span><small>Manuale</small></div>
  </div>
  <div class="pannello">
    <div class="schede"><span>Anteprima</span><span>Modifiche</span></div>
    <div class="vista"><div class="vuota jc-vuota">L'anteprima dei file che crea Jack compare qui.</div>
      <div class="jc-doc"><b>Preventivo</b><span class="jc-doc-sotto">Bagno · Mario Rossi · Via Garibaldi 12</span>
        <table><tr><td>Piastrelle gres 60×60 (18 m²)</td><td>690,00</td></tr><tr><td>Sanitari sospesi</td><td>520,00</td></tr><tr><td>Posa e manodopera</td><td>434,00</td></tr><tr><td>IVA 10% (ristrutturazione)</td><td>164,40</td></tr></table>
        <em>Totale 1.808,40 €</em></div></div>
  </div>
</div></div></div></div>''', "fin-jack")) + '''
  </div></div>''', vivo=False)
f += sezione("Per cominciare", "Dal telefono al PC, in tre passi.", "", o_se("vendita", "Servono Plus e il computer acceso.", "Servono Plus, che apre a breve, e il computer acceso."), '<div class="passi4 di-tre">'
  + passo4(1, "Installa Jack sul computer", "Dalla pagina Scarica, per Windows, Mac o Linux. Entra col tuo account: il computer si collega da solo.")
  + passo4(2, "Rispondi «Sì», lì davanti", "La prima volta Jack ti chiede conferma su quel computer. Poi basta lasciarlo acceso.")
  + passo4(3, "Scrivigli dal telefono", "Apri Jack Code, scegli il PC e, se serve, la cartella. Mentre lavora vedi i passaggi, e se vuoi lo fermi.")
  + '</div>', ("Scarica Jack per il tuo computer", "/scarica"), id_="collega")
f += sezione("Ogni giorno", "E poi fa anche questo.", "", None, griglia(
  ("Documenti pronti", "PDF, Word, Excel e PowerPoint: li chiedi in chat e li scarichi sotto la risposta."),
  ("Cerca sul web", "Prezzi, orari, notizie, normative: ti dà la risposta con i link delle fonti."),
  ("Legge quello che gli mandi", "Foto, scontrini, contratti, audio e video. Una riunione registrata diventa riassunto, decisioni e cose da fare."),
  ("Crea immagini", "Le fa da una frase, e ritocca le foto che gli mandi."),
  ("Traduce", "50 lingue, in chat o a voce: gli dici cosa tradurre e in che lingua."),
  ("Ti avvisa lui", "«Avvisami se il volo scende sotto 80 €»: controlla da solo e ti scrive quando succede."),
  ("Ti chiede, se gli serve", "Se mentre lavora ha bisogno di una scelta o di un sì, ti arriva una notifica: tocchi la risposta e lui va avanti."),
  ("Ti dice a che punto è", "Tieni premuta una chat nell'elenco: leggi cosa hai chiesto, cosa è stato fatto e cosa aspetta da te. Senza aprirla."),
  ("Ti interroga", "Gli dici l'argomento e ti fa un quiz: rispondi toccando, e alla fine ripassi solo gli errori."),
  ("Chat che spariscono", "Restano solo sul tuo dispositivo e si cancellano quando decidi tu. Se una risposta ti serve, tieni solo quella."),
  ("Una parentesi privata", "A metà di una chat normale puoi dirgli una cosa da non ricordare, e poi riprendere da dove eravate."),
  ("Prova su una copia", "In Jack Code lavora su una copia del progetto: alla fine applichi le modifiche o butti via tutto.")),
  ("Come si fa? Le risposte veloci", "/scopri/aiuto"), id_="anche")

# ═════════════ TEAM ═════════════
t = '''<section class="testata-pag">
  <span class="occhiello">Jack Team</span>
  <h1>Un Jack per tutta l'azienda.</h1>
  <p>Chat, gruppi, clienti, preventivi e fatture in un posto solo. Jack lavora con tutti, e ognuno ha anche il suo Jack personale.</p>
  <div class="azioni">''' + CTA_TEAM() + '''<a class="bottone secondo" href="#prezzi">Vedi i prezzi</a></div>
  <p class="sotto-cta">Da 49 € al mese per tutto il Team, non a persona.</p>
</section>

'''
t += sezione("Come si parte", "Si parte in quattro passi.", "", None,
  '<div class="passi4">' + passo4(1, "Crei il Team", "Dici a Jack che lavoro fate: idraulici, studio, ristorante, cantiere… Ci sono 57 settori, e Jack prepara le schede giuste per il vostro.")
  + passo4(2, "Inviti le persone", "Scrivi la loro email. Ricevono l'invito nel loro Jack e toccano «Accetta». Niente link da girare, niente password da dare.")
  + passo4(3, "Dai i ruoli", "In azienda: titolare, amministratori e dipendenti. Tra soci: soci e chi paga. Siete soci con dipendenti? Si può: i soci votano, i dipendenti vedono solo quello che decidete. Per ogni scheda scegli chi gestisce, chi usa e chi non vede.")
  + passo4(4, "Lavorate", "Ognuno scrive a Jack dal telefono o dal computer. Jack fa da collega a tutti, con i permessi di chi gli parla.") + '</div>', id_="come")
t += f'''<section class="riga-f entra" id="chat">
  <div>
    <span class="occhiello">Chat</span>
    <h2>Una chat per tutto il Team.</h2>
    <p>Una chat per tutti, i gruppi per reparto o per cantiere, le chat a due tra colleghi. <span>Scrivi @Jack e risponde lì, a tutti, sapendo solo quello che tutti i presenti possono sapere.</span></p>
    <ul class="punti-f"><li><b>Bacheca.</b> Jack scrive da solo cosa succede: un preventivo accettato, una fattura pagata, una scadenza.</li><li>Fuori orario i dipendenti non ricevono notifiche, salvo i messaggi urgenti del titolare.</li><li>Le chat personali con il proprio Jack restano private.</li></ul>
  </div>
{team_app}</section>

'''
t += riga("tavoli", "Tavoli", "I vostri Jack si mettono d'accordo.",
  "Scegli una decisione da prendere: «Compriamo il furgone nuovo?». I Jack di ognuno discutono per voi, ognuno con quello che sa, al massimo tre giri. Poi arrivano i pro e i contro, la decisione e il verbale, con compiti, scadenze e promemoria per chi deve fare cosa. Tra soci si vota, in azienda decide il titolare.", [],
  '<div class="tavolo"><div class="tv-testa"><b>Furgone nuovo: sì o no?</b><small>Giro 2 di 3</small></div>'
  '<div class="tv-voce"><span class="tv-chi" style="--c:#4f86f7">Jack di Marco</span><p>Il vecchio ha 280.000 km: quest\'anno 3.400 € di riparazioni.</p></div>'
  '<div class="tv-voce"><span class="tv-chi" style="--c:#f2708a">Jack di Sara</span><p>Con il noleggio a lungo termine la rata è 610 € al mese, assicurazione compresa.</p></div>'
  '<div class="tv-voce"><span class="tv-chi" style="--c:#3fb6a8">Jack di Luca</span><p>A marzo partono due cantieri fuori città: serve un mezzo sicuro.</p></div>'
  '<div class="tv-esito"><b>Decisione</b><p>Noleggio da marzo. Sara chiede due preventivi entro venerdì.</p></div></div>', inversa=True, vivo=False)
t += riga("tuo-jack", "Il tuo Jack", "Ognuno ha il suo Jack, con le sue chiavi.",
  "Nella tua chat personale chiedi quello che ti serve: Jack lo fa nel Team, con i tuoi permessi. Il dipendente non vede gli incassi se tu non vuoi; il titolare vede tutto.", [],
  '<div class="chiedi-lista"><span>«Aggiungi il cliente Rossi, via Garibaldi 12»</span><span>«Fammi il preventivo per il bagno di Rossi»</span><span>«Chi mi deve ancora pagare?»</span><span>«Cosa scade questa settimana?»</span><span>«Scrivi nel gruppo Cantiere Roma che domani si parte alle 7»</span></div>', vivo=False)
t += riga("fatture", "Preventivi e fatture", "Preventivi e fatture, pronti da mandare.",
  "Jack li prepara dai tuoi listini e dai dati del cliente. Il preventivo lo mandi con un link, e il cliente lo accetta online; la fattura esce in PDF col tuo logo e nel formato della fattura elettronica.", [
    "Fattura elettronica (XML) da caricare nel tuo programma o da girare al commercialista",
    "IVA, regime forfettario, bollo, ritenuta d'acconto e casse previdenziali (Inarcassa, Cassa forense, geometri…)",
    "QR per il bonifico, numerazione per anno, note di credito, e il sollecito già scritto quando una fattura scade",
    "Ogni mese il resoconto: fatturato, incassato, preventivi aperti"],
  '<div class="doc-f"><div class="df-testa"><b>Preventivo 2026/041</b><span class="chip-x">Accettato online</span></div>'
  '<div class="df-cli">Per: Mario Rossi · Bagno, via Garibaldi 12</div>'
  '<div class="df-righe"><span>Demolizione e smaltimento</span><b>690,00 €</b><span>Impianto idraulico</span><b>520,00 €</b><span>Sanitari e posa</span><b>434,00 €</b></div>'
  '<div class="df-tot"><span>Imponibile</span><b>1.644,00 €</b><span>IVA 10%</span><b>164,40 €</b><span class="t">Totale</span><b class="t">1.808,40 €</b></div>'
  '<div class="fattura df-fatt"><span class="qr"></span><div>Fattura 2026/112 · Rossi<small>PDF · fattura elettronica · QR</small></div><span class="chip-x">Pronta</span></div></div>', vivo=False)
t += sezione("Fatto per il vostro lavoro", "Le schede giuste per ogni settore.", "", "Clienti, preventivi e fatture ci sono sempre. Poi Jack aggiunge quello che serve a voi, in base al settore.",
  '<div class="chip-griglia"><span>Clienti</span><span>Impianti</span><span>Rapportini con firma</span><span>Cantieri</span><span>SAL e computo</span><span>Magazzino</span><span>Listino</span><span>Agenda</span><span>Turni</span><span>Prenotazioni</span><span>Menu</span><span>HACCP</span><span>Scadenze</span><span class="altre">e altre…</span></div>', id_="settori")
t += sezione("Per il tuo lavoro", "Jack, mestiere per mestiere.", "", "Cosa chiedergli e cosa fa per te, lavoro per lavoro.", '<div class="quattro">'
  + mestiere("artigiani", "Artigiani", "Il preventivo lo detti in macchina, Jack lo prepara. Clienti e scadenze in ordine.")
  + mestiere("professionisti", "Professionisti", "Contratti lunghi letti in un colpo, bozze pronte, scadenze sotto controllo.")
  + mestiere("studenti", "Studenti", "Appunti dalla lezione, schede per ripassare, e poi ti interroga.")
  + mestiere("attivita", "Negozi e ristoranti", "Post e foto per i social, risposte alle recensioni, turni e menu tradotti.")
  + '</div>', id_="mestieri")
t += sezione("Fiducia", "Le regole sono chiare.", "", None,
  '<div class="fiducia-g">' + scheda("Jack non fa la spia", "Jack ha gli stessi permessi di chi gli parla. Dove leggono più persone vale il permesso più basso. L'uso diviso si vede senza nomi.")
  + scheda("I dati sono vostri", "I dati del Team non servono ad addestrare modelli di IA. Esporti tutto quando vuoi: Excel, PDF, fatture, verbali e chat, anche a Team fermo.")
  + scheda("Il Team non resta senza capo", "Se chi decide elimina il suo account, prende il suo posto un amministratore. Il Team è dell'azienda, non di una persona.") + '</div>', id_="fiducia")
t += sezione("Prezzi", "Un prezzo per tutto il Team.", "", "Non si paga a persona. Ognuno ha Jack con le funzioni di Plus, senza limite a ore: l'uso arriva da una scorta in comune che si ricarica ogni lunedì. Jack Code si accende tra i moduli del Team.",
  '<div class="periodo" data-periodo><button type="button" aria-pressed="true" data-p="m">Mensile</button><button type="button" aria-pressed="false" data-p="a">Annuale <span>1 mese gratis</span></button></div>'
  '<div class="tre">'
  '<div class="piano-breve evid"><h3>Fino a 5 persone</h3><div class="prezzo" data-m="49 € <small>/ mese</small>" data-a="539 € <small>/ anno</small>">49 € <small>/ mese</small></div><p>Per la piccola ditta o lo studio. Una scorta comune per tutti.</p>' + CTA_TEAM() + '</div>'
  '<div class="piano-breve"><h3>Fino a 15 persone</h3><div class="prezzo" data-m="99 € <small>/ mese</small>" data-a="1.089 € <small>/ anno</small>">99 € <small>/ mese</small></div><p>Per l\'azienda che cresce. Il doppio della scorta comune.</p>' + CTA_TEAM("secondo") + '</div>'
  '<div class="piano-breve"><h3>Fino a 50 persone</h3><div class="prezzo" data-m="199 € <small>/ mese</small>" data-a="2.189 € <small>/ anno</small>">199 € <small>/ mese</small></div><p>Per più reparti e cantieri. Quattro volte la scorta comune.</p>' + CTA_TEAM("secondo") + '</div>'
  '</div>'
  '<div class="potenziato-b"><div><span class="tag-p">Per chi lavora tanto</span><h3>Posto potenziato</h3><p>Dallo a chi usa Jack tutto il giorno: 2,5 volte l\'uso di Plus tutto suo, che non tocca la scorta del Team. Lo aggiungi o lo togli quando vuoi.</p></div>'
  '<div class="prezzo" data-m="+49 € <small>/ mese a persona</small>" data-a="+539 € <small>/ anno a persona</small>">+49 € <small>/ mese a persona</small></div></div>'
  + '<p class="nota-fondo"><span>Prezzi IVA inclusa.</span> '
  + o_se("vendita", "Disdici quando vuoi: hai 30 giorni per esportare tutto.", "Gli abbonamenti aprono a breve.") + '</p>', id_="prezzi")
t += sezione("Domande", "Domande su Jack Team", "", None, '<div class="domande">'
  '<details><summary>Chi entra nel Team deve pagare?</summary><p>No. Ognuno si fa un account Jack (gratis) e accetta l\'invito. Finché è nel Team ha Jack con le funzioni di Plus, comprese nel prezzo del Team.</p></details>'
  '<details><summary>Nel Team c\'è anche Jack Code?</summary><p>Sì. Chi gestisce il Team lo accende in Impostazioni del Team, tra i moduli: da lì ognuno può far lavorare Jack sul proprio computer.</p></details>'
  '<details><summary>Siamo soci e abbiamo dipendenti: va bene?</summary><p>Sì. Scegli «Soci con dipendenti»: i soci sono alla pari e votano le decisioni, i dipendenti vedono e usano solo quello che permettete voi. Il prezzo è lo stesso: conta quante persone siete, non il ruolo.</p></details>'
  '<details><summary>Cos\'è il posto potenziato?</summary><p>Un posto in più per chi lavora tanto: 49 € al mese a persona, con 2,5 volte l\'uso di Plus tutto suo. Gli altri continuano a usare la scorta comune, che di base dà a ognuno al massimo un quarto, così nessuno la finisce a tutti. Si dà quando il Team è attivo e pagato.</p></details>'
  '<details><summary>Posso invitare clienti o persone di altre aziende?</summary><p>Oggi nelle chat e nei gruppi ci sono solo le persone del Team. Ai clienti mandi i preventivi con un link: li accettano online, senza bisogno di Jack.</p></details>'
  '<details><summary>Le fatture vanno allo SDI da sole?</summary><p>Jack prepara la fattura elettronica (il file XML) pronta da caricare nel programma che usi già o da mandare al commercialista. L\'invio diretto allo SDI arriverà più avanti.</p></details>'
  '<details><summary>Si può stare in più Team?</summary><p>No, una persona sta in un Team alla volta. Il tuo Jack personale resta tuo, con le sue chat private.</p></details>'
  '<details><summary>Cosa succede se disdico?</summary><p>Il Team funziona fino alla fine del periodo pagato. Poi hai 30 giorni per esportare tutto; dopo resta solo in lettura.</p></details>'
  '<details><summary>Jack sostituisce il commercialista?</summary><p>No. Jack prepara i documenti e fa i conti, ma può sbagliare: controlla sempre prima di mandare, e per le scelte fiscali senti il tuo commercialista.</p></details>'
  '</div>')

# ═════════════ PIANI ═════════════
def card(nome, prezzo_m, prezzo_a, per, evid, punti, bottone, sopra=None, nota=None, badge=None, href=None, miei=("Vai al tuo piano", "/chat?pagamenti=sito"), cta=None):
    # un punto e' un testo, oppure (interruttore, testo): allora c'e' solo quando quella cosa e' accesa
    # miei: il pulsante di chi ha gia' l'account; /chat?pagamenti=... apre la pagina Piano dentro Jack (static/impostazioni.js)
    li = ''.join(f'<li>{x}</li>' if isinstance(x, str) else se(x[0], f'<li>{x[1]}</li>') for x in punti)
    pa = f' data-m="{prezzo_m}" data-a="{prezzo_a}"' if prezzo_a else ''
    bd = f'<span class="badge">{badge}</span>' if badge else ''
    nt = f'<p class="sotto-prezzo">{nota}</p>' if nota else ''
    sp = f'<p class="in-piu">{sopra}</p>' if sopra else ''
    cl = ' evid' if evid else ''
    bt = 'primo' if evid else 'secondo'
    bt = cta(bt) if cta else f'<a class="bottone {bt}" href="{href}">{bottone}</a>' if href else prova(bottone, bt, miei[1], miei[0])
    return f'    <div class="piano{cl}">{bd}<h3>{nome}</h3><p class="per">{per}</p><div class="prezzo"{pa}>{prezzo_m}</div>{nt}{bt}<div class="cosa-c">{sp}<ul>{li}</ul></div></div>\n'

M = lambda e: f'{e} <small>/ mese</small>'
A = lambda e, m: f'{e} <small>/ anno</small><em>{m} al mese</em>'
p = '''<section class="testata-pag">
  <h1>Un piano per ogni giornata.</h1>
  <p>''' + o_se("vendita", "Inizia gratis, senza carta. Poi scegli tu, e cambi quando vuoi.",
                "Gli abbonamenti aprono a breve: intanto inizi gratis, senza carta.") + '''</p>
  <div class="scelta-piani" role="tablist" aria-label="Per chi"><button type="button" role="tab" aria-selected="true" data-vista="te">Per te</button><button type="button" role="tab" aria-selected="false" data-vista="team">Per il tuo team</button></div>
  <div class="periodo" data-periodo><button type="button" aria-pressed="true" data-p="m">Mensile</button><button type="button" aria-pressed="false" data-p="a">Annuale <span>1 mese gratis</span></button></div>
</section>

<section class="sezione entra" style="margin-top:34px">
  <div class="piani" data-vede="te">
''' + card("Gratis", "0 €", "0 €<em>&nbsp;</em>", "Per conoscere Jack", False, [
    o_se("gradini", "Circa 75 messaggi semplici a settimana, fino a 25 ogni 6 ore", "Fino a 50 messaggi al giorno, i primi 20 al meglio"),
    ("gradini", "Un sito a settimana con una modifica, finché c'è disponibilità nel mese"), "Chat con Jack, scritta e a voce, con 8 voci", "Ricerca sul web e lettura di file, foto, audio e video",
    "Memoria: si ricorda di te e di cosa stai facendo", "Promemoria con notifica, o Jack che ti chiama", "15 foto al giorno", "Scrive e corregge codice e programmi", "Siti, app e giochi: tre bozze gratis ogni volta"], "Inizia gratis", nota="Per sempre", miei=("Apri Jack", "/")) \
  + card("Plus", M("20 €"), A("220 €", "18,33 €"), "Per ogni giorno", True, [
    ("profondo", "<b>Ragionamento profondo</b> per le domande difficili, col nostro modello più potente"),
    "<b>Jack Code</b>: lavora sul tuo computer, nei tuoi file",
    "<b>Usa il tuo PC</b> anche dal telefono: Paint, schermo, mouse e tastiera", "<b>Squadra di Jack</b>: 4 mani che lavorano insieme", "Collega le tue app: social, cose da fare, file e tante altre",
    ("profondo", "Risposte di tutti i giorni più brave di Gratis"), "Fino a 1.800 messaggi a settimana, tutti al meglio", "100 foto al giorno<!--TOP--><span>, e le <b>foto top</b> col modello migliore</span><!--/TOP-->",
    "Fino a 3 lavori in sottofondo insieme", o_se("archivio", "200 file al giorno, audio fino a 1 ora e 25 GB per i tuoi file", "200 file al giorno, audio fino a 1 ora"), "Siti, app e giochi compresi, e un sito sempre online"], o_se("vendita", "Scegli Plus", "Inizia gratis"), "Tutto di Gratis, e in più:", "Con Jack Code sul tuo computer", badge="Il più completo per iniziare") \
  + card("Pro", M("100 €"), A("1.100 €", "91,67 €"), "Per tutto il giorno", False, [
    "<b>4,7 volte l'uso di Plus</b>: Jack Code dalla mattina alla sera", "Il limite delle ore riparte ogni 4 ore, non ogni 6", ("profondo", "Ragiona a fondo più spesso, anche sulle domande a metà tra facili e difficili"), "Fino a 5 lavori in sottofondo insieme e la squadra di Jack con 10 mani", "300 foto al giorno<!--TOP--><span>, e molte più foto top</span><!--/TOP-->",
    "Legge documenti lunghi in un colpo solo: una volta e mezzo Plus", o_se("archivio", "500 file al giorno e 50 GB per i tuoi file", "500 file al giorno"),
    "Siti, app e giochi compresi: più di quattro volte quelli di Plus"], o_se("vendita", "Scegli Pro", "Inizia gratis"), "Tutto di Plus, e in più:", "Le funzioni di Plus, più uso") \
  + card("Max", M("200 €"), A("2.200 €", "183,33 €"), "Per chi non si ferma mai", False, [
    "<b>9,4 volte l'uso di Plus</b>, il doppio di Pro", "Nessun limite a ore: conta solo quello della settimana", ("profondo", "Ragiona a fondo appena una domanda chiede di pensare"), "Fino a 8 lavori in sottofondo insieme e la squadra di Jack con 20 mani", "1.000 foto al giorno<!--TOP--><span>, e ancora più foto top</span><!--/TOP-->",
    "Legge i documenti più lunghi: il doppio di Plus", o_se("archivio", "1.000 file al giorno e 100 GB per i tuoi file", "1.000 file al giorno"),
    "Fai lavorare Jack in sottofondo tutto il giorno"], o_se("vendita", "Scegli Max", "Inizia gratis"), "Tutto di Pro, e in più:", "Il massimo dell'uso") + '''  </div>
  <div class="piani tre-p" data-vede="team" hidden>
''' + card("Team 5", M("49 €"), A("539 €", "44,92 €"), "Fino a 5 persone", True, [
    "Ognuno ha Jack con le funzioni di Plus", "Jack Code, da accendere tra i moduli", "Nessun limite a ore: l'uso viene da una scorta comune, al massimo un quarto a testa", "Chat di tutto il Team, gruppi e chat a due", "Tavoli: i vostri Jack discutono e decidono",
    "Preventivi accettati online e fatture elettroniche", "Clienti e schede per il vostro settore"], "", nota="Per tutti, non a persona", badge="Per la piccola ditta", cta=CTA_TEAM) \
  + card("Team 15", M("99 €"), A("1.089 €", "90,75 €"), "Fino a 15 persone", False, ["Tutto di Team 5", "Il doppio della scorta comune"], "", nota="Per tutti, non a persona", cta=CTA_TEAM) \
  + card("Team 50", M("199 €"), A("2.189 €", "182,42 €"), "Fino a 50 persone", False, ["Tutto di Team 5", "Quattro volte la scorta comune"], "", nota="Per tutti, non a persona", cta=CTA_TEAM) \
  + card("Posto potenziato", "+49 € <small>/ mese</small>", "+539 € <small>/ anno</small><em>44,92 € al mese</em>", "Per chi lavora tanto", False, [
    "2,5 volte l'uso di Plus, tutto suo", "Non tocca la scorta del Team", "Uso per chi lavora tutto il giorno", "Lo dai e lo togli quando vuoi"], "Scopri Jack Team", nota="A persona, sopra la fascia", href="/scopri/team#prezzi") + '''  </div>
  <p class="nota-fondo" data-vede="te"><span>Prezzi IVA inclusa. Pro e Max hanno le stesse funzioni di Plus: cambia quanto puoi usarle.</span>''' + se("vendita", " <span>Disdici con un clic quando vuoi.</span>") + '''</p>
  <p class="nota-fondo" data-vede="team" hidden><span>Prezzi IVA inclusa.</span> <a href="/scopri/team">Scopri tutto quello che fa Jack Team</a></p>
</section>

'''
p += sezione("Quale fa per te", "Scegli in base a quanto lo usi.", "", None, '<div class="profili">'
  '<div class="profilo"><span class="tag-p">Plus</span><h3>Ogni giorno</h3><p>L\'idraulico che fa i preventivi dal furgone, la studentessa che prepara l\'esame, chi si fa ricordare tutto. Qualche lavoro al giorno sul computer.</p></div>'
  '<div class="profilo"><span class="tag-p">Pro</span><h3>Tutto il giorno</h3><p>Il professionista con decine di documenti, contratti da studiare, clienti da seguire. Jack Code acceso tutto il giorno, tante foto per i social, tanti file.</p></div>'
  '<div class="profilo"><span class="tag-p">Max</span><h3>Dalla mattina alla sera</h3><p>Chi costruisce siti e programmi, l\'agenzia, chi tiene sempre qualche lavoro in sottofondo. È il piano con i limiti più alti.</p></div>'
  '</div>', id_="quale")

S = '<span class="si-t" aria-label="Sì"></span>'
N = '<span class="no-t" aria-label="No">—</span>'
def r(nome, *v):
    return f'<tr><th scope="row">{nome}</th>' + ''.join(f'<td>{x}</td>' for x in v) + '</tr>'
def g(nome):
    return f'<tr class="gruppo-t"><th colspan="5">{nome}</th></tr>'
p += sezione("Confronta", "Tutto, piano per piano.", "", None,
  '<div class="tabella-box"><table class="tabella"><thead><tr><th></th><th>Gratis</th><th>Plus</th><th>Pro</th><th>Max</th></tr></thead><tbody>'
  + g("Quanto puoi usarlo") + r("Messaggi a settimana", o_se("gradini", "75", "350"), "1.800", "4,7 volte Plus", "9,4 volte Plus") + r("Limite a ore", o_se("gradini", "Ogni 6 ore", "Nessuno"), "Ogni 6 ore", "Ogni 4 ore", "Nessuno")
  + se("profondo", r("Ragionamento profondo", N, S, S, S))
  + g("Parlare con Jack") + r("Chat e voce, 8 voci", S, S, S, S) + r("Ricerca sul web", S, S, S, S)
  + r("Legge file, foto, audio e video", S, S, S, S) + r("Memoria", S, S, S, S) + r("Promemoria e chiamate", S, S, S, S)
  + g("Creare") + r("Foto al giorno", "15", "100", "300", "1.000")
  + se("top", r("Foto top, col modello migliore", N, "Con l'uso del piano", "4,7 volte Plus", "9,4 volte Plus")) + r("Allegati al giorno", "20", "200", "500", "1.000")
  + r("Siti, app e giochi, con tre bozze", se("vendita", o_se("gradini", "Un sito a settimana, poi a prezzo fisso", "A prezzo fisso")) + no("vendita", "<span>Gratis per ora</span>"), S, S, S) + r("Un sito sempre online", o_se("vendita", "A prezzo fisso", "Gratis per ora"), S, S, S)
  + r("Audio lunghi fino a", "10 minuti", "1 ora", "1 ora", "1 ora") + se("archivio", r("Spazio per i tuoi file", "1 GB", "25 GB", "50 GB", "100 GB")) + no("archivio", r("Peso di ogni file, fino a", "20 MB", "20 MB", "20 MB", "20 MB"))
  + g("Sul tuo computer") + r("Jack Code", N, S, S, S) + r("Usa il PC: Paint, schermo, mouse e tastiera", N, S, S, S) + r("App collegate", N, S, S, S)
  + r("Lavori in sottofondo", "1 alla volta", "3 insieme", "5 insieme", "8 insieme")
  + '</tbody></table></div>'
  '<p class="nota-fondo">' + o_se("gradini", "Con Gratis le domande lunghe, le ricerche e le foto da leggere contano più di un messaggio.", "Con Gratis arrivi a 50 messaggi al giorno: dopo i primi 20 continui, ma le risposte sono un po\' più semplici.") + '</p>', id_="confronta")
p += sezione("Domande", "Domande frequenti", "", None, '<div class="domande">'
  '<details><summary>Serve la carta per usare Jack?</summary><p>No. Il piano Gratis non chiede la carta e non scade.</p></details>'
  '<details><summary>Pro e Max hanno funzioni in più di Plus?</summary><p>Le funzioni sono le stesse, da Jack Code al tuo PC. Con Pro e Max puoi usarle molto di più ogni giorno, con più foto e più file.</p></details>'
  '<!--TOP--><details><summary>Cosa sono le foto top?</summary><p>Da Plus in su, le foto che chiedi a Jack le crea uno dei generatori di immagini migliori che ci sono. Non hanno un numero fisso: consumano l\'uso del tuo piano, quindi con Pro e Max ne fai molte di più. Quando l\'uso finisce, e con Gratis, le foto sono in qualità standard, sempre gratis.</p></details><!--/TOP-->'
  '<details><summary>Come funzionano i limiti d\'uso?</summary><p>' + o_se("gradini", "Gratis, Plus e Pro hanno due limiti: uno di poche ore (6 con Gratis e Plus, 4 con Pro), che si ricarica da solo, e uno della settimana, che riparte lunedì. Max ha solo quello della settimana.",
    "Con Gratis fino a 50 messaggi al giorno. Plus e Pro hanno due limiti: uno di poche ore (6 con Plus, 4 con Pro), che si ricarica da solo, e uno della settimana, che riparte lunedì. Max ha solo quello della settimana.") + ' <span>In Impostazioni › Piano vedi a che punto sei.</span>'
  + se("profondo", " <span>Un ragionamento profondo consuma più di una risposta normale.</span>") + '</p></details>'
  '<details><summary>Cosa succede quando finisce?</summary><p>' + o_se("gradini", "Jack si ferma finché il limite riparte: quello delle ore dopo 6 ore con Gratis e Plus e dopo 4 con Pro, quello della settimana lunedì. Se hai scritto qualcosa, puoi chiedergli di risponderti appena riparte. I lavori lunghi vanno in pausa e riprendono da soli. Se non vuoi aspettare, con Plus, Pro e Max puoi continuare subito usando il credito: vedi il prezzo prima.",
    "Jack si ferma finché il limite riparte: quello delle ore dopo 6 ore con Plus e 4 con Pro, quello della settimana lunedì, quello di Gratis a mezzanotte. Se hai scritto qualcosa, puoi chiedergli di risponderti appena riparte. I lavori lunghi vanno in pausa e riprendono da soli. Se non vuoi aspettare, con Plus, Pro e Max puoi continuare subito usando il credito: vedi il prezzo prima.") + '</p></details>'
  '<details><summary>Quanto costa un sito o un\'app?</summary><p><span>Le bozze sono sempre gratis, e da Plus in su il lavoro finito è compreso nel piano.</span> '
  + se("vendita", o_se("gradini", "Con Gratis è compreso un sito a settimana, finché c'è disponibilità nel mese. Per gli altri lavori il prezzo è fisso e lo vedi prima: 3 € un sito, 6 € un'app o un gioco. Li paghi solo se ti piacciono.",
         "Con Gratis il prezzo è fisso e lo vedi prima: 3 € un sito, 6 € un'app o un gioco. Lo paghi solo se ti piace."))
  + no("vendita", '<span>Per ora sono gratis per tutti, anche finiti.</span>') + '</p></details>'
  + se("vendita", '<details><summary>Posso cambiare piano?</summary><p>Sì, quando vuoi. Se sali, il nuovo piano parte subito e paghi solo la differenza. Se scendi, cambia dal rinnovo successivo.</p></details>'
  '<details><summary>Come disdico? Posso avere un rimborso?</summary><p>Disdici con un clic in Impostazioni › Piano: il piano resta fino alla fine del periodo pagato. Entro 14 giorni dall\'acquisto puoi recedere e avere indietro la parte non usata.</p></details>') +
  '<details><summary>Quanti anni devo avere?</summary><p>Per usare Jack almeno 14. Per comprare un piano almeno 18, oppure tra 14 e 18 anni con il permesso di un genitore.</p></details>'
  '<details><summary>Come si paga?</summary><p>' + o_se("vendita", "Con le pagine sicure di Stripe: carta e gli altri metodi che Stripe ti propone. I prezzi sono IVA inclusa. Con l\'annuale paghi 11 mesi e ne usi 12.",
    "Per ora non si paga niente: gli abbonamenti aprono a breve. Intanto usi Gratis. Quando apriranno, si pagherà con le pagine sicure di Stripe.") + '</p></details>'
  '<details><summary>Che differenza c\'è tra Plus e Jack Team?</summary><p>Plus è per te. Jack Team è per l\'azienda: un prezzo per tutti, e ognuno ha Jack con le funzioni di Plus, più chat in comune, gruppi, Tavoli, clienti, preventivi e fatture. Jack Code si accende tra i moduli del Team.</p></details>'
  '</div>')

exec(open(D + 'pagine_nuove.py', encoding='utf-8').read())

# La storia vera in fondo alla giornata: un puntino per ogni voce della pagina Novità, nel giorno in cui è arrivata.
# Per gli ultimi 10 giorni anche tre titoli, prima quelli che si capiscono al volo.
_EVIDENZA = ["Accendi il PC da lontano", "Guarda il tuo PC da fuori casa", "Un comando e il PC lo fa subito", "Fatti interrogare da Jack", "La stessa chat su telefono e PC",
             "Lavori grandi, fatti in parallelo", "La voce di Jack ha un volto", "Scarica tutto quello che Jack sa di te", "Jack in 50 lingue", "Jack dipinge in Paint", "Jack Team",
             "Avvisami se… e il buongiorno", "Word, Excel e PDF", "Un'idea diventa un'app con un link", "Decidi tu cosa fa Jack da solo", "PC e telefono, senza codici",
             "Jack usa il PC come te", "Jack si ricorda da solo", "Jack come app", "Lavori lunghi in sottofondo", "Lo schermo in diretta", "Ti avvisa lui", "Ora anche su Mac", "Lavora nei tuoi siti", "Vedi Jack al lavoro"]
_forza = lambda t: _EVIDENZA.index(t) if t in _EVIDENZA else 99
_storia = [[d, len(v), sorted((x["titolo"] for x in v), key=_forza)[:3] if i < 10 else []] for i, (d, v) in enumerate(sorted(_per_giorno.items(), reverse=True))][::-1]
assert home.count('{{STORIA}}') == 1
home = home.replace('{{STORIA}}', _json.dumps(_storia, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))

pagine = {
  'sito.html': pagina("Jack · Tu vivi. Jack lavora.", "Il tuo assistente AI. Gli chiedi una cosa al volo, dal telefono: Jack la fa sul tuo computer e quando torni è già pronta.", "", home, casa=True, percorso="/scopri"),
  'sito-funzioni.html': pagina("Funzioni · Jack", "Cosa fa Jack: lavora sul tuo computer dal telefono, crea siti e app, parla a voce, si ricorda le cose, ti avvisa, prepara PDF, Word ed Excel e dipinge in Paint.",
                               "funzioni", f, percorso="/scopri/funzioni", titolo_web="Voce, memoria, PDF e lavori sul PC · Jack, assistente AI"),
  'sito-team.html': pagina("Jack Team · Jack", "Jack Team: chat, gruppi, Tavoli, clienti, preventivi e fatture per tutta l'azienda. Da 49 € al mese.",
                           "team", t, percorso="/scopri/team", titolo_web="Jack Team: l'assistente AI per la tua azienda"),
  'sito-piani.html': pagina("Piani · Jack", "I piani di Jack: Gratis, Plus, Pro, Max e Jack Team. Si comincia gratis, senza carta.",
                            "piani", p, percorso="/scopri/piani", titolo_web="Prezzi di Jack, assistente AI: Gratis, Plus, Pro, Max e Team"),
}
pagine.update(NUOVE)
for nome, html in pagine.items():
    open('static/' + nome, 'w', encoding='utf-8', newline='\n').write(html)
    print(nome, len(html))
