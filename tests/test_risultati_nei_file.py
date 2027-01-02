"""I risultati trovati scritti in una pagina web e in un .csv, e quando si puo' scrivere sopra ai dati dell'utente (2/1/2027).  python tests/test_risultati_nei_file.py"""

from casa_finta import fine, ver

from app import con_un_programma as G
from app import risultati_nei_file as N

V = [{"Nome": "Bea & C.", "Punti": 60}, {"Nome": "Ivo", "Punti": 55}]
C = lambda **r: {"programma": {"risultati": r, "pezzi": {}}}  # noqa: E731


def scritto(testo: str, file: str, **r) -> str:
    return G.metti(C(**r), "pc_file_cambia", {"azione": "scrivi", "file": file, "testo": testo})["testo"]


# ---- il .csv: la testata una volta sola
ver(scritto("Nome;Punti\n{{c}}", "D/a.csv", c=V) == "Nome;Punti\nBea & C.;60\nIvo;55", "la testata scritta dall'AI non si ripete", scritto("Nome;Punti\n{{c}}", "D/a.csv", c=V))
ver(scritto("Chi;Quanto\n{{c}}", "D/a.csv", c=V) == "Chi;Quanto\nBea & C.;60\nIvo;55", "anche se l'ha chiamata in un altro modo")
ver(scritto("Nome,Punti\n{{c}}", "D/a.csv", c=[{"Nome": "Bea, Ivo", "Punti": 1.5}]) == 'Nome,Punti\n"Bea, Ivo","1,5"', "con le virgole si continua con le virgole", scritto("Nome,Punti\n{{c}}", "D/a.csv", c=[{"Nome": "Bea, Ivo", "Punti": 1.5}]))
ver(scritto("{{c}}", "D/a.csv", c=V).startswith("Nome;Punti\nBea") and scritto("Gara di domenica\n{{c}}", "D/a.csv", c=V).startswith("Gara di domenica\nNome;Punti"), "sotto a un titolo la testata ci va")
ver(scritto("| Nome | Punti |\n|---|---|\n{{c}}", "D/a.txt", c=V).count("Nome") == 1 and scritto("| Nome | Punti |\n|---|---|\n{{c}}", "D/a.md", c=V).count("---") == 2, "e cosi' la tabella con le barrette", scritto("| Nome | Punti |\n|---|---|\n{{c}}", "D/a.txt", c=V))

# ---- la pagina web
t = scritto("<h1>Gara</h1>\n<table>\n{{c}}\n</table>", "D/a.html", c=V)
ver("<tr><th>Nome</th><th>Punti</th></tr>\n<tr><td>Bea &amp; C.</td><td>60</td></tr>" in t and "|" not in t, "dentro a <table> sono righe", t)
t = scritto("<table><thead><tr><th>Chi</th><th>Quanto</th></tr></thead><tbody>\n{{c}}\n</tbody></table>", "D/a.html", c=V)
ver(t.count("<th>") == 2 and t.count("<tr>") == 3, "la testata scritta dall'AI resta una", t)
t = scritto("<h1>Gara</h1>\n{{c}}\n<p>Ciao</p>", "D/a.html", c=V)
ver(t.count("<table>") == 1 and t.count("</table>") == 1 and "<p>Ciao</p>" in t, "fuori da una tabella ne fa una intera", t)
ver(scritto("<ul>{{n}}</ul>", "D/a.html", n=["Ada", "Ugo"]) == "<ul><li>Ada</li>\n<li>Ugo</li></ul>", "un elenco")
ver(scritto("<p>Vengono {{n}}.</p>", "D/a.html", n=["Ada", "Ugo"]) == "<p>Vengono Ada, Ugo.</p>" and scritto("<tr><td>{{n}}</td></tr>", "D/a.html", n=["Ada", "Ugo"]) == "<tr><td>Ada, Ugo</td></tr>", "in mezzo a una frase o in una casella resta su una riga")
ver(scritto("<script>const d = {{c}};</script>", "D/a.html", c=V) == '<script>const d = [{"Nome": "Bea & C.", "Punti": 60}, {"Nome": "Ivo", "Punti": 55}];</script>', "dentro a uno script sono dati")
ver(scritto("<p>Totale {{t}} euro, {{chi}}</p>", "D/a.html", t=12.5, chi="<b>") == "<p>Totale 12,50 euro, &lt;b&gt;</p>", "un prezzo, e un nome coi segni", scritto("<p>Totale {{t}} euro, {{chi}}</p>", "D/a.html", t=12.5, chi="<b>"))
ver("nessuno" in scritto("<table>{{c}}</table>", "D/a.html", c=[]) and scritto("<ul>{{n}}</ul>", "D/a.html", n=[]) == "<ul><li>nessuno</li></ul>", "nessuno, e la pagina resta intera")
ver(scritto("<div v-for='x in y'>{{c}}</div>", "D/a.html", c=V) == "<div v-for='x in y'>{{c}}</div>", "in un suo modello le graffe sono sue")

ver(scritto("<p>Totale: {{t}} punti</p>", "D/a.html", t=241) == "<p>Totale: 241 punti</p>" and scritto("<p>{{t}}</p>", "D/a.html", t=12.5) == "<p>12,5</p>", "un numero in una pagina: cadeva tutto", scritto("<p>{{t}}</p>", "D/a.html", t=12.5))
ver(scritto('<script>const v = "{{chi}}"; const w = {{chi}};</script>', "D/a.html", chi='Ada "la rossa"') == '<script>const v = "Ada \\"la rossa\\""; const w = "Ada \\"la rossa\\"";</script>', "fra le virgolette di uno script non se ne aggiungono altre", scritto('<script>const v = "{{chi}}"; const w = {{chi}};</script>', "D/a.html", chi='Ada "la rossa"'))
ver(scritto("<script>let a = 'Vince {{chi}}', b = {{t}};</script>", "D/a.html", chi="D'Amico", t=3) == "<script>let a = 'Vince D\\'Amico', b = 3;</script>", "e con gli apostrofi", scritto("<script>let a = 'Vince {{chi}}', b = {{t}};</script>", "D/a.html", chi="D'Amico", t=3))
ver(scritto('<input value="{{chi}}">', "D/a.html", chi='Ada "la rossa"') == '<input value="Ada &quot;la rossa&quot;">', "dentro a un tag le virgolette si scrivono in un altro modo", scritto('<input value="{{chi}}">', "D/a.html", chi='Ada "la rossa"'))
ver(scritto("<title>{{n}}</title>", "D/a.html", n=["Ada", "Ugo"]) == "<title>Ada, Ugo</title>", "nel titolo della pagina niente elenchi")
t = scritto("<table>\n<tr>{{c}}</tr>\n</table>", "D/a.html", c=V)
ver(t == "<table>\n<tr><th>Nome</th><th>Punti</th></tr>\n<tr><td>Bea &amp; C.</td><td>60</td></tr>\n<tr><td>Ivo</td><td>55</td></tr>\n</table>", "dentro a <tr>: una riga per ognuno, non tutti in una", t)
t = scritto("<table><thead></thead><tbody>{{c}}</tbody></table>", "D/a.html", c=V)
ver(t.count("<th>") == 2, "<thead> vuoto non e' una testata", t)
t = scritto("<table><tr><th>Posto</th><th>Nome</th><th>Punti</th></tr>{{c}}</table>", "D/a.html", c=V)
ver("<th>Nome</th><th>Punti</th></tr>\n<tr><td>Bea" in t, "la testata dell'AI ha una colonna in piu': ci va anche la nostra, se no Bea finisce sotto a «Posto»", t)
t = scritto("<table><tr><th>Punti</th><th>Nome</th></tr>{{c}}</table>", "D/a.html", c=V)
ver("<tr><td>60</td><td>Bea &amp; C.</td></tr>" in t and t.count("<th>") == 2, "le stesse colonne in un altro ordine: si seguono", t)
ver(scritto("Punti;Nome\n{{c}}", "D/a.csv", c=V) == "Punti;Nome\n60;Bea & C.\n55;Ivo", "anche nel .csv", scritto("Punti;Nome\n{{c}}", "D/a.csv", c=V))
ver(scritto("| Punti | Nome |\n|---|---|\n{{c}}", "D/a.md", c=V).endswith("|---|---|\n| 60 | Bea & C. |\n| 55 | Ivo |"), "e con le barrette", scritto("| Punti | Nome |\n|---|---|\n{{c}}", "D/a.md", c=V))
for sopra_c in ("Gara;dei sacchi\n", "Ada;promossa\n"):
    ver("\nNome;Punti\nBea" in scritto(sopra_c + "{{c}}", "D/a.csv", c=V), f"«{sopra_c.strip()}» non e' la testata", scritto(sopra_c + "{{c}}", "D/a.csv", c=V))

# ---- sopra a quello che c'e' gia' scritto
COL = ("Nome", "Quota", "Versato")
for q in ("aggiorna il foglio con quello che resta", "aggiorna la quota di ciascuno in soci.xlsx", "guarda soci.xlsx: quanto resta? Poi correggi la colonna Quota", "mi aggiorni soci.xlsx con quello che resta?", "puoi aggiornare la quota col resto?", "ricalcola le quote nel foglio", "apri soci.xlsx e aggiornalo",
          "correggimela, la tabella", "sistemami la colonna versato", "la colonna Quota va aggiornata", "metti a posto il foglio soci", "apri soci.xlsx e riscrivi tutto"):
    ver(N.sopra(q, COL, "Documenti/soci.xlsx"), f"ci si scrive: {q}")
for q in ("quanto deve ancora ciascuno dopo la modifica di ieri?", "ho cambiato lavoro e ho poco tempo: quanto deve ancora ciascuno?", "il sistema dice che non torna, quanto deve ancora ciascuno?", "fammi vedere quanto deve ancora ciascuno", "non modificare il foglio, dimmi solo quanto resta", "il foglio si aggiorna da solo?",
          "cambia qualcosa se paga a marzo?", "quanto deve ancora ciascuno? senza cambiare i dati", "se aggiorno la quota quanto viene?", "chi ha sistemato la quota?", "sostituisci mio fratello alla riunione, e dimmi quanto deve ciascuno", "ho compilato il foglio: quanto manca?", "la tabella si ricalcola da sola?",
          "la quota non va aggiornata", "", None, 5):
    ver(not N.sopra(q, COL, "Documenti/soci.xlsx"), f"non ci si scrive: {q}")
# 2/1/2027, terza revisione: la regola rifatta da capo. Le prime le ha trovate chi cercava di farla sbagliare
for q in [
    'aggiorna il foglio soci',
    'aggiorna soci.xlsx con le quote nuove',
    'aggiornami la quota di ognuno in soci.xlsx',
    'mi aggiorni le quote in soci.xlsx?',
    'puoi correggere le quote sbagliate?',
    'correggi le quote nel file',
    'sistemami le quote',
    'ricalcola le quote e scrivile nel foglio',
    'ricalcola la quota di tutti e salva',
    'metti a posto la colonna Quota',
    'rifai la colonna quota',
    'la colonna Quota è sbagliata: correggila',
    'le quote sono sbagliate, me le correggi?',
    'le quote sono sbagliate, puoi sistemarle?',
    'le quote vanno aggiornate',
    'vorrei che aggiornassi le quote',
    'cambia la quota a tutti: 5 euro in più',
    'alza le quote del 10%',
    'abbassa di 2 euro la quota di tutti',
    'porta tutte le quote a 30',
    'aumenta la quota di 5 euro a tutti in soci.xlsx',
    'nella colonna Quota scrivi quanto deve ancora ciascuno',
    "scrivi nella colonna Quota il resto da pagare, al posto di quello che c'è",
    'riscrivi il foglio con le quote giuste',
    'modifica soci.xlsx: le quote salgono di 5 euro',
    'voglio aggiornare soci.xlsx con i versamenti di gennaio',
    'bisogna aggiornare le quote',
    'devi aggiornare le quote in soci.xlsx',
    "c'è da aggiornare il foglio dei soci",
    'compila la colonna quota',
    'riempimi il foglio',
    'Aggiorna, per favore, le quote in soci.xlsx',
    'aggiorna le quote, dimmi poi chi manca',
    "aggiorna un po' le quote",
    "Nel foglio soci c'è la quota di ognuno. Aggiorna la quota togliendo quello che hanno versato.",
    'apri soci.xlsx, calcola quanto resta e aggiorna la colonna Quota',
    'Ho soci.xlsx nei Documenti: mi correggi la colonna Quota con quello che resta da pagare?',
    'in soci.xlsx la quota va aggiornata con quello che manca',
    'sistema la colonna Quota e dimmi quanto viene in tutto',
    'calcola il resto e mettilo nella colonna Quota',
    "calcola quanto deve ancora ciascuno e scrivilo nella colonna quota al posto di quello che c'è",
    'vorrei che aggiornassi il foglio soci coi resti',
    'potresti aggiornarmi il file soci?',
    'poi aggiorna anche il foglio',
    'Jack, aggiorna le quote',
    'ok aggiorna pure il foglio',
    'correggi i numeri sbagliati nel foglio soci',
    'riempi la colonna Quota',
    'compilami la tabella',
    'i dati in soci.xlsx sono vecchi: aggiornali',
    'dobbiamo correggere la colonna Versato',
    'azzera la colonna versato',
    'arrotonda le quote ai 5 euro',
    "c'è da sistemare la quota di tutti",
    'la quota è da rifare',
    'aggiorna soci.xlsx ma non toccare la colonna Versato',
    'ecco, adesso aggiorna il foglio soci con quello che resta. Poi dimmi chi deve ancora pagare?',
]:
    ver(N.sopra(q, COL, "Documenti/soci.xlsx"), f"ci si scrive: {q}")
for q in [
    'quanto deve ancora ciascuno dopo la modifica di ieri?',
    "il sistema dice che la quota e' sbagliata, quanto deve ancora ciascuno?",
    'ho cambiato lavoro: quanto deve ancora ciascuno?',
    "ricalcolami quanto deve ancora ciascuno, cosi' lo so",
    'ricalcola le quote e dimmele',
    'ricalcola la quota di ognuno, voglio solo vederla',
    'come cambia la quota se togliamo Ada?',
    'cambia qualcosa nella quota se Ada paga?',
    'se aggiorni la quota quanto viene?',
    'fammi vedere come si modifica il foglio',
    'chi aggiorna il foglio dei soci?',
    'Lia aggiorna il foglio ogni mese: quanto deve ancora ciascuno?',
    'mia moglie sistema il foglio la sera. quanto deve ciascuno?',
    "la segretaria compila la colonna quota: e' giusta?",
    'correggi il tema, e dimmi quanto fa la quota di ognuno',
    'correggi la lettera ai soci e dimmi le quote',
    'modifica la lettera: mettici la quota di ognuno',
    'cambia discorso: nel file soci quanto deve ciascuno?',
    'sistema la frase «la quota va pagata» e dimmi quanto deve ciascuno',
    'vanno aggiornate le quote?',
    'la quota va aggiornata? dimmi quanto deve ciascuno',
    "la quota va cambiata o e' giusta?",
    'prepara una lettera coi numeri corretti di soci.xlsx',
    'fammi un foglio nuovo con le quote ricalcolate',
    'aggiorna il riassunto che mi hai fatto coi numeri di soci.xlsx',
    'aggiorna la presentazione con i dati di soci.xlsx',
    'compila il modulo con i dati di soci.xlsx',
    'riempi il modulo di iscrizione coi dati di soci.xlsx',
    'correggi la lettera usando i valori di soci.xlsx',
    'riscrivi la mail con la quota di ognuno',
    'cambia il titolo del documento e dimmi le quote',
    'mi aggiorni sulla quota di ognuno?',
    'aggiornami sulle quote: chi non ha pagato?',
    'aggiornami: a che punto sono le quote?',
    'Ada cambia la quota ogni mese, quanto deve?',
    'rifai il conto delle quote',
    'rifammi la tabella delle quote qui in chat',
    'sistemami i dati in una tabella qui',
    'ricalcola tutto e dimmi il totale',
    "correggimelo se sbaglio: la quota di Ada e' 20?",
    'crea un nuovo foglio, compilalo con le quote',
    'Quanto deve ancora ciascuno? il foglio lo aggiorna Lia',
    'il foglio va aggiornato ogni mese, quanto deve ancora ciascuno?',
    'chi aggiorna la quota?',
    'quando si aggiorna il foglio?',
    'quanto deve ancora ciascuno? poi il foglio lo aggiorno io',
    'non serve che aggiorni il foglio, dimmi quanto resta',
    'non aggiornare il foglio, ma dimmi quanto resta',
    'voglio aggiornare la quota: quanto deve ancora ciascuno?',
    'devo aggiornare il foglio, quanto deve ancora ciascuno?',
    'prima di aggiornare il foglio dimmi quanto deve ciascuno',
    'cambia la data della riunione e dimmi quanto deve ciascuno',
    'correggi gli errori della mail e dimmi le quote',
    'aggiorna la lista della spesa',
    'compila il bollettino con la quota di Ada',
    'fammi un elenco con la quota che resta',
    'scrivimi la quota di ognuno',
    'scrivi una mail a tutti con la quota che resta',
    'metti le quote in ordine, dalla più alta',
    'mettimi in un nuovo foglio quanto deve ciascuno',
    'crea un foglio nuovo con i resti e sistemalo bene',
    'prepara la lettera per i soci e correggila',
    'guarda soci.xlsx e prepara una mail, poi correggila',
    'apri soci.xlsx e dimmi quanto resta',
    'controlla se la quota è da cambiare',
    'il file soci è aggiornato? quanto deve ciascuno?',
    'riscrivi la lettera dei soci con le quote',
    'Ugo dice: «aggiorna il foglio». Quanto deve ancora ciascuno?',
    'la quota cambia ogni mese. quanto deve ciascuno?',
    'aggiorna la tabella della presentazione con le quote',
    'modifica il volantino con la quota nuova',
    'sostituisci la foto nel documento e dimmi quanto deve ciascuno',
    'mi serve sapere quanto deve ciascuno per aggiornare il foglio',
    'rifai il conto: quanto deve ancora ciascuno?',
    'riempi il modulo con la quota di Ada',
    'correggi: la quota di Ada è 25, non 20. Quanto deve?',
    'a quanto porta la quota di Ada?',
    'Versato, quota e nomi sono nel foglio. quanto manca?',
]:
    ver(not N.sopra(q, COL, "Documenti/soci.xlsx"), f"non ci si scrive: {q}")
# ---- quando il foglio dell'utente si puo' cambiare: «devo aggiornare le quote io stasera», «la tabella che mi hai fatto prima», «arrotonda le quote e dimmele» no (il revisore, 2/1/2027)
for q in (
    'aggiorna il foglio soci',
    'aggiorna soci.xlsx con le quote nuove',
    'mi aggiorni le quote in soci.xlsx?',
    "Ciao! Mi sistemi il foglio dei soci? La quota dev'essere quello che manca",
    'correggi le quote nel file',
    'la colonna Quota è sbagliata: correggila',
    'le quote sono sbagliate, me le correggi?',
    'apri soci.xlsx, calcola quanto manca a ognuno e aggiorna la colonna Quota',
    'Buongiorno Jack, aggiorna per favore la colonna quota',
    'togli dalla quota quello che hanno versato e salva nel foglio',
    'in soci.xlsx togli a ognuno dalla quota quello che ha già versato',
    'aumenta tutte le quote di 5 euro',
    'aumenta di 5 euro la quota di ciascuno nel file soci',
    'porta la quota a 30 euro per tutti',
    'scrivi le nuove quote nel foglio al posto delle vecchie',
    'metti nella colonna Quota quanto manca a ognuno',
    'sostituisci la colonna Quota con quello che manca',
    'ricalcola la colonna Quota e salvala nel foglio',
    'Calcola quanto deve ancora ciascuno e sostituisci le quote nel foglio',
    'la quota la voglio aggiornata nel foglio: togli i versamenti',
    'aggiusta le quote nel foglio',
    'sovrascrivi la colonna quota con il resto da pagare',
    'compila la colonna Quota',
    'azzera la quota a chi ha già pagato tutto',
    'Ho sbagliato le quote. Correggile nel file',
    'aggiornami il file con i versamenti di gennaio',
):
    ver(N.sopra(q, ("Nome", "Quota", "Versato"), 'Documenti/soci.xlsx') is True, f"ci si scrive: {q}")
for q in (
    'il foglio lo aggiorna Lia, tu dimmi quanto deve ancora ciascuno',
    'aggiornami la situazione: quanto deve ancora ciascuno?',
    'aggiorna i conti che mi hai fatto ieri e dimmi quanto deve ciascuno',
    'sistema i numeri in ordine e dimmeli',
    'cambia i nomi con le iniziali e dimmi quanto deve ciascuno, non mi serve il foglio',
    'mi cambi la quota in dollari?',
    'mi correggi se sbaglio? la quota di Ada è 20',
    'correggi i dati della mia lettera ai soci',
    'mi riscrivi i numeri in lettere?',
    'cambia la quota in dollari e dimmi quanto viene',
    'compila la ricevuta con la quota di Ada',
    'compila i dati della ricevuta con la quota di Ada',
    'compilami un elenco di chi deve ancora pagare',
    "sistemami l'elenco di chi deve ancora pagare, me lo mandi qui",
    "rifammi l'elenco dei soci con quanto manca",
    "riscrivimi l'elenco dei soci in ordine di quota",
    "cambia l'ordine: prima chi deve di più",
    'aggiorna il file della cassa con le quote di soci.xlsx',
    'aggiorna il foglio cassa.xlsx con quanto manca da soci.xlsx',
    'aggiorna la tabella della presentazione con le quote',
    "aggiorna l'elenco sul sito con i soci",
    'aggiorna il calendario, e dimmi quanto deve ciascuno',
    'correggi i valori se vedi errori e dimmi la quota totale',
    'se la quota è sbagliata correggila, altrimenti dimmi solo quanto manca',
    'modifica la tabella che mi hai fatto prima aggiungendo la quota',
    'modifica la tabella qui sopra: aggiungi quanto manca',
    'rifammi la tabella con anche quanto manca',
    'fai una copia del foglio e aggiorna quella',
    'fai una copia di soci.xlsx e aggiorna la copia',
    'copia soci.xlsx in prova.xlsx e aggiorna le quote lì',
    'non aggiornare il foglio: dimmi solo quanto deve ciascuno',
    'vorrei aggiornare il foglio, ma prima dimmi quanto deve ciascuno',
    'devo aggiornare il foglio a mano: quanto deve ciascuno?',
    'devo aggiornare le quote io, dimmi quanto deve ciascuno',
    'devo correggere le quote, mi dici quali sono sbagliate?',
    "voglio cambiare la quota dell'anno prossimo: di quanto la alzo?",
    'dovrei aggiornare il foglio? quanto deve ciascuno?',
    'vorrei sistemare i dati ma non so come: quanto deve ciascuno?',
    'bisogna aggiornare le quote? dimmi chi non ha pagato',
    'dobbiamo cambiare le quote il mese prossimo, intanto dimmi quanto deve ciascuno',
    'Riempi la lista della spesa con le cose che mancano',
    'porta il totale delle quote in euro',
    'riduci i decimali a due e dimmi quanto deve ciascuno',
    'arrotonda le quote e dimmele',
    "arrotonda i valori all'euro: quanto deve ciascuno?",
    'raddoppia la quota di Ada: quanto viene?',
    'azzera tutto e ricominciamo: quanto deve ciascuno?',
    'aumenta la quota del 10%: quanto incasso in tutto?',
    'se aumento la quota di 5 euro quanto incasso?',
    'riscrivi i dati di Ada in maiuscolo nella risposta',
    'aggiorna soci.xlsx solo nella tua testa, senza salvare',
    'sistema le righe della tua risposta per cognome',
    'correggi: la quota di Ada era 25, quanto deve?',
    'cambia: dimmi prima chi ha pagato',
    'aggiorna la lista dei debitori, scrivila qui sotto',
):
    ver(N.sopra(q, ("Nome", "Quota", "Versato"), 'Documenti/soci.xlsx') is False, f"non ci si scrive: {q}")
for q in (
    "aggiorna la paga nel foglio: 9 euro all'ora",
    'in turni bar.xlsx cambia le paghe con quelle nuove',
    'correggi le ore sbagliate in turni bar.xlsx',
    "mi sistemi la colonna Paga? è da rifare a 9 euro all'ora",
    'sostituisci le paghe vecchie con quelle a 9 euro, direttamente nel file',
    "la colonna Paga va rifatta: 9 euro all'ora",
    "riscrivi la colonna Paga con 9 euro all'ora",
    'alza la paga di tutti del 5% nel foglio',
    'aggiorna turni bar.xlsx con le ore di gennaio e dimmi chi ha lavorato di più',
    'puoi correggere la paga di Ada nel foglio?',
    'sovrascrivi le paghe nel foglio turni bar',
    'aumenta la paga di Ada di 20 euro in turni bar.xlsx e poi dimmi il totale',
    'aggiorna le paghe, poi dimmi quanto spendo in tutto',
):
    ver(N.sopra(q, ("Nome", "Ore", "Paga"), 'Documenti/turni bar.xlsx') is True, f"ci si scrive: {q}")
for q in (
    "quanto viene la paga di ognuno a 9 euro all'ora?",
    'fammi vedere le paghe aggiornate a 9 euro',
    'calcola le paghe a 9 euro e mandamele qui',
    'cambia la paga in dollari',
    'se alzo la paga di un euro quanto spendo?',
    'alza la paga di un euro: quanto spendo in tutto?',
    'vorrei aggiornare le paghe ma prima dimmi quanto spendo',
    'dobbiamo aggiornare le paghe da febbraio, intanto quanto spendo adesso?',
    'aggiorna le paghe in un file nuovo',
    'copia turni bar.xlsx in turni bar 2.xlsx e correggi le ore lì',
    'sistemami i dati in una tabella qui in chat',
    'riempi il modulo con la paga di Ada',
    'compila la busta paga di Ada con le ore del foglio',
    'aggiorna stipendi.xlsx con le paghe di turni bar.xlsx',
    'correggimi se sbaglio: la paga di Ada è 120?',
    'riscrivimi le ore in ordine alfabetico',
    'mia sorella aggiorna le paghe nel foglio ogni venerdì, quanto viene Ada?',
    'devo correggere io le ore di Ada, dimmi solo quali giorni mancano',
    'non cambiare le paghe nel foglio, dimmi solo il totale',
    'arrotonda le paghe e mandamele',
    'scrivi un messaggio ad Ada con la paga aggiornata',
    'raddoppia la paga: cosa succede al totale?',
    'aggiorna la lista dei debiti qui sopra',
):
    ver(N.sopra(q, ("Nome", "Ore", "Paga"), 'Documenti/turni bar.xlsx') is False, f"non ci si scrive: {q}")

# ---- la testata con altri nomi, e girata: ogni valore sotto il nome giusto, o ci va anche la nostra testata (il revisore, 2/1/2027)
DUE_ = [["Nome", "Punti"], ["Ada", "30"], ["Ugo", "20"]]
TRE_ = [["Nome", "Ore", "Totale"], ["Ada", "10", "100"], ["Ugo", "5", "50"]]
PARI_ = [["Alunno", "Compagno"], ["Ada", "Bea"], ["Ugo", "Ivo"]]
for scritte_, righe_, giusto_ in ((["Quanti", "Chi"], DUE_, [1, 0]), (["Chi", "Quanti"], DUE_, [0, 1]), (["Totale", "Chi"], DUE_, [1, 0]), (["Euro", "Ore", "Chi"], TRE_, [2, 1, 0]), (["Persona", "Euro", "Ore"], TRE_, [0, 2, 1]), (["Punti", "Nome"], DUE_, [1, 0]),
                                  (["Chi", "Cosa"], DUE_, None), (["Quanti", "Totale"], DUE_, None), (["Chi", "Persona"], PARI_, [0, 1]), (["Gara", "dei sacchi"], DUE_, None)):
    ver(N._ordine(scritte_, righe_) == giusto_, f"la testata {scritte_} sopra a {righe_[0]}", N._ordine(scritte_, righe_))
import json as _json  # noqa: E402
for virgolette_ in ("'", '"'):
    pagina_ = f"<html><body><script>const v = JSON.parse({virgolette_}"
    messo_ = N.pagina([{"Nome": "Ada l'alta"}, {"Nome": 'Ugo "il rosso"'}], pagina_, [["Nome"], ["Ada l'alta"], ['Ugo "il rosso"']], True, "x")
    ver(virgolette_ not in messo_.replace("\\" + virgolette_, "") and _json.loads(_json.loads('"' + messo_.replace("\\'", "'") + '"'))[0]["Nome"] == "Ada l'alta", f"un elenco fra {virgolette_} in uno script non rompe la riga", messo_)

import time  # noqa: E402

t0 = time.thread_time()
for x in ("aggiorna ", "<table><tr><td>", "<", "</tr>", "; ", "il sistema va aggiornato ", "a" * 200 + " "):
    N.sopra(x * (60_000 // len(x)), COL, "a.xlsx")
    N.pagina(V, x * (200_000 // len(x)), [["Nome"], ["a"]], True, "a")
    N.sotto_la_testata(x * (200_000 // len(x)) + "\n", [["Nome", "Punti"], ["a", "b"]])
    N.sotto_la_testata(x * (200_000 // len(x)) + "\n", [["Nome", "Punti"], ["a", "b"]], "|")
ver(time.thread_time() - t0 < 3, "testi enormi", time.thread_time() - t0)
# ---- «scrivi nel foglio quanto deve ognuno»: le caselle vuote di quel foglio (2/1/2027)
for q, si in (("scrivi nel foglio quanto deve ognuno", 1), ("segna nel file chi ha pagato", 1), ("quanto deve ognuno? scrivilo nel foglio", 1), ("calcola quanto deve ognuno e mettilo in soci.xlsx", 1), ("calcola quanto deve ognuno e mettilo nel file soci.xlsx", 1), ("riportami nella tabella quello che manca", 1), ("scriviamo nel foglio il totale", 1),
              ("quanto è scritto nel foglio?", 0), ("c'è scritto nel foglio quanto deve ognuno?", 0), ("ho messo nel foglio le quote, quanto deve ognuno?", 0), ("scrivilo in un foglio nuovo", 0), ("mettilo nel foglio nuovo", 0), ("non scrivere niente nel foglio", 0), ("scrivi qui quanto deve ognuno", 0), ("le quote scritte nel foglio sono giuste?", 0),
              ("metti nel foglio presenze.xlsx le ore", 0), ("mettilo in presenze.xlsx", 0), (None, 0)):
    ver(N.scrivilo_li(q, "Documenti/soci.xlsx") is bool(si), f"{'si scrive li' if si else 'non lo ha chiesto'}: {q}")
SOCI_ = (("Nome", "Quota", "Versato"), "Documenti/soci.xlsx")
for q, si in (("In soci.xlsx somma le quote e dimmi il totale", 0), ("In soci.xlsx moltiplica la quota per 12 e dimmi quanto viene per ciascuno", 0), ("sistema le quote dalla più alta alla più bassa e dimmi le prime tre", 0), ("correggi la quota di Ada se è sbagliata, poi dimmi il totale", 0), ("correggi la quota di Ada se è sbagliata, altrimenti lasciala", 0),
              ("modifica le quote togliendo i versamenti, per vedere quanto deve ancora ciascuno", 0), ("aggiorna le quote solo a mente", 0), ("alza la quota e vediamo quanto viene", 0), ("in soci.xlsx togli dalle quote quello che hanno versato", 1), ("in soci.xlsx aumenta le quote di 5 euro", 1), ("aggiorna la colonna Quota, poi dimmi il totale", 1), ("aggiorna soci.xlsx e dimmi quanto deve ancora ciascuno", 1)):
    ver(N.sopra(q, *SOCI_) is bool(si), f"{'si riscrive' if si else 'il suo foglio resta com è'}: {q}")
DATI_ = [{"Nome": "Ada", "Punti": 30}]
for prima_, dentro in (("<html><body><h1>L'elenco</h1><script>const dati = ", ""), ("<script>const t = 'L\\'elenco'; const dati = ", ""), ("<script>const v = /* l'elenco */ ", ""), ("<script>// l'elenco\nconst v = ", ""), ('<script>const v = "', '"'), ("<script>el.innerHTML = 'Hanno vinto: ", "'"), ("<script>const v = `Ada: ", "`"), ("<script>const v = `Ada: ${", ""),
                       ("<script>const re = /['\"]/g, v = ", ""), ("<script>const a = \"L'elenco\", dati = ", "")):
    ver(N._virgolette(prima_) == dentro, f"fra virgolette? {prima_[-40:]!r}", N._virgolette(prima_))
ver(N.pagina(DATI_, "<h1>L'elenco</h1><script>const dati = ", [["Nome", "Punti"], ["Ada", "30"]], True, "Ada 30") == '[{"Nome": "Ada", "Punti": 30}]', "l'apostrofo del titolo non rompe la pagina")
for brutto_ in ("'" * 60_000, "/*" * 40_000, "'\\" * 40_000, "`${" * 30_000, "= /[" * 30_000, '"a' * 50_000, "//" * 50_000):
    da_ = time.thread_time()
    N._virgolette("<script>" + brutto_)
    ver(time.thread_time() - da_ < 1, "uno script enorme", (brutto_[:6], round(time.thread_time() - da_, 2)))
fine()
