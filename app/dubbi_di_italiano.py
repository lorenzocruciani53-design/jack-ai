"""«Qual è o qual'è?», «un po o un po'?», «plurale di ciliegia»: i dubbi con una risposta sola, e numeri, giorni e mesi nelle altre lingue (1/1/2027).

Le regole sono quelle dei dizionari (Treccani, Crusca). Dove si puo' scrivere in due modi lo dice. Una parola che non e' in tabella resta all'AI."""
from __future__ import annotations

import re

# giusta | sbagliate | perche'
_DUBBI = """
qual è|qual'è;quale'è;qual e'|È un troncamento, non un'elisione: «qual» esiste anche da solo («qual buon vento»).
un po'|un po;un pò|È «un poco» accorciato: l'apostrofo sta al posto di «co».
d'accordo|daccordo;d accordo|Sono due parole, «di» e «accordo».
a posto|apposto|Sono due parole: «è tutto a posto». «Apposto» esiste, ma è il participio di «apporre» («ha apposto la firma»).
perché|perchè|L'accento è acuto, come in «poiché», «affinché», «benché».
poiché|poichè|L'accento è acuto, come in «perché».
affinché|affinchè|L'accento è acuto, come in «perché».
benché|benchè|L'accento è acuto, come in «perché».
cioè|cioé|L'accento è grave, come in «è» e «caffè».
caffè|caffé|L'accento è grave, come in «è», «tè» e «cioè».
ce n'è|c'è ne;c'e ne;c'è n'è;ce nè;cè ne|«Ce» qui non ha l'accento né l'apostrofo; l'apostrofo è solo in «n'è».
ce ne sono|c'è ne sono;c'e ne sono|Qui «ce» è il pronome: niente apostrofo.
c'è|cè;ce|È «ci è»: l'apostrofo segna la «i» caduta.
c'era|cera|È «ci era». «Cera» è quella delle candele.
c'entra|centra|Da «entrarci»: «non c'entra niente». «Centrare» è colpire il centro.
purtroppo|pultroppo;pur troppo|Viene da «pur» e «troppo», e si scrive unito.
soprattutto|sopratutto;sopra tutto|Con due «t»: «sopra» fa raddoppiare la consonante, come in «soprattassa».
innanzitutto|innanzi tutto;inanzitutto|Oggi si scrive unito, con due «n»; «innanzi tutto» è più antico ma non è un errore.
accelerare|accellerare;acelerare|Una sola «l»: viene dal latino «celer», veloce.
aeroporto|areoporto;aereoporto;aereporto|È «aero», come in «aeroplano» e «aeronautica».
coscienza|cosienza;coscenza|Con la «i», come «scienza».
scienza|scenza|Con la «i», come «coscienza».
conoscenza|conoscienza|Senza la «i»: viene da «conoscere».
sufficiente|sufficente|Con la «i», come «efficiente».
efficiente|efficente|Con la «i», come «sufficiente».
società|societa;socetà;societá|Con la «i» e l'accento grave.
igiene|iggiene;igene|Una «g» sola e la «i».
ingegnere|ingegniere|Senza la «i» dopo «gn».
ingegneria|ingegnieria|Senza la «i» dopo «gn».
disegniamo|disegnamo|Nell'indicativo e nel congiuntivo la desinenza è «-iamo»: disegn-iamo.
sogniamo|sognamo|La desinenza è «-iamo»: sogn-iamo.
accompagniamo|accompagnamo|La desinenza è «-iamo»: accompagn-iamo.
a fianco|affianco|Il luogo è «a fianco». «Affianco» è il verbo affiancare: «ti affianco nel lavoro».
quant'altro|quantaltro|È «quanto altro» con l'elisione.
qualcun altro|qualcun'altro|Al maschile senza apostrofo; al femminile «qualcun'altra».
qualcun'altra|qualcun altra|Al femminile ci vuole l'apostrofo, perché cade la «a» di «qualcuna».
nessun altro|nessun'altro|Al maschile senza apostrofo; al femminile «nessun'altra».
un amico|un'amico|Al maschile «un» non vuole mai l'apostrofo.
un'amica|un amica|Al femminile ci vuole l'apostrofo, perché cade la «a» di «una».
un altro|un'altro|Al maschile «un» non vuole mai l'apostrofo.
un'altra|un altra|Al femminile ci vuole l'apostrofo, perché cade la «a» di «una».
tutt'altro|tuttaltro;tutt altro|È «tutto altro» con l'elisione.
po' po'|po po|Con l'apostrofo, come «un po'».
di' la verità|dì la verità|L'imperativo di «dire» è «di'», con l'apostrofo. «Dì» con l'accento è il giorno.
sì, grazie|si, grazie|Quando vuol dire il contrario di «no», «sì» vuole l'accento.
eccezionale|eccezzionale;ecezionale|La «z» davanti a «-ione» e «-ionale» è una sola.
eccezione|eccezzione;ecezione|La «z» davanti a «-ione» è una sola.
azione|azzione|La «z» davanti a «-ione» è una sola.
colazione|collazione;colazzione|Una «l» e una «z». «Collazione» esiste, ma è il confronto fra testi.
esercizio|eserczio;essercizio|Una «s» e una «c» sole.
proprio|propio|Con la «r» anche nella seconda sillaba.
meteorologo|metereologo;meteologo|Viene da «meteora»: meteo-ro-logo.
meteorologia|metereologia|Viene da «meteora»: meteo-ro-logia.
redigere|reddigere;redarre|L'infinito è «redigere»; «redatto» è il participio.
dopodiché|dopo di che;dopodichè|Unito vuole l'accento acuto; staccato, «dopo di che», è giusto lo stesso.
finora|fin ora;fin'ora|Si scrive unito.
tuttora|tutt'ora;tutt ora|Oggi si scrive unito; «tutt'ora» è una forma antica.
talvolta|tal volta|Si scrive unito.
pressappoco|pressapoco|Con due «p» la seconda volta.
all'incirca|allincirca|Con l'apostrofo.
in fondo|infondo|«In fondo» sono due parole. «Infondo» è il verbo infondere: «ti infondo coraggio».
in realtà|inrealtà|Sono due parole.
per cui|percui|Sono due parole.
a volte|avvolte|«A volte» vuol dire ogni tanto. «Avvolte» viene da avvolgere: «caramelle avvolte nella carta».
l'ho visto|lo visto|Qui c'è il verbo avere: «lo ho» diventa «l'ho».
ha piovuto|a piovuto|Qui c'è il verbo avere, che vuole la «h».
beneficenza|beneficienza|Senza la «i» dopo la «c».
beneficio|benefico|«Beneficio» è il vantaggio; «benefico» vuol dire che fa bene.
ciliegie|ciliege|Davanti alla «g» c'è una vocale, e la «i» resta: ciliegia, ciliegie.
valigie|valige|Davanti alla «g» c'è una vocale, e la «i» resta. «Valige» si trova, ma è meglio evitarlo.
arance|arancie|Davanti alla «c» c'è una consonante, e la «i» cade: arancia, arance.
province|provincie|Davanti alla «c» c'è una consonante, e la «i» cade: provincia, province.
spiagge|spiaggie|Davanti all'ultima «g» c'è una consonante, e la «i» cade: spiaggia, spiagge.
camicie|camice|Il plurale di «camicia» tiene la «i». «Camice» è quello del medico.
piogge|pioggie|Davanti all'ultima «g» c'è una consonante, e la «i» cade.
facce|faccie|Davanti all'ultima «c» c'è una consonante, e la «i» cade.
facessi|fascessi;facesi|Congiuntivo imperfetto di «fare»: che io facessi.
dessi|dassi|Congiuntivo imperfetto di «dare»: che io dessi, che lui desse.
stessi|stassi|Congiuntivo imperfetto di «stare»: che io stessi, che lui stesse.
vada|vadi|Congiuntivo di «andare»: che lui vada. Anche nel Lei: «vada pure».
un po'|po;pò;un pò di;un po di;po'|È «un poco» accorciato: l'apostrofo sta al posto di «co».
efficienza|efficenza|Con la «i», come «efficiente».
sufficienza|sufficenza|Con la «i», come «sufficiente».
deficienza|deficenza|Con la «i», come «deficiente».
fa|fà|Senza accento, sempre: «lui fa», «un anno fa». «Fa'» con l'apostrofo è l'ordine: «fa' presto».
sta|stà|Senza accento: «lui sta bene». «Sta'» con l'apostrofo è l'ordine: «sta' fermo».
va|và|Senza accento: «lui va via». «Va'» con l'apostrofo è l'ordine: «va' a casa».
sto|stò|Senza accento: «io sto bene».
so|sò|Senza accento: «lo so».
su|sù|Senza accento: «vieni su».
qui|quì|Senza accento, come «qua». Lo vogliono «lì» e «là».
qua|quà|Senza accento, come «qui». Lo vogliono «lì» e «là».
fu|fù|Senza accento: «fu lui».
do|dò|«Io do» va senza accento. Con l'accento si trova, per non confonderlo con la nota, ma non serve.
infatti|in fatti;infati|Si scrive unito, con due «t».
almeno|al meno;allmeno|Si scrive unito.
buon pomeriggio|buonpomeriggio|Sono due parole.
d'altronde|daltronde;d altronde|Con l'apostrofo: «di altronde».
d'altra parte|daltra parte;daltraparte|Con l'apostrofo.
senz'altro|senzaltro;senza altro|Con l'apostrofo, quando vuol dire certamente.
quest'anno|questanno;quest anno|Con l'apostrofo: «questo anno».
davvero|d'avvero;davero|Si scrive unito, con due «v».
innocuo|innoquo;inocuo|Con «cu», e due «n».
proficuo|profiquo|Con «cu».
acquisto|aquisto;accuisto|Con «cqu», come «acqua».
acqua|aqua;accua|Con «cqu».
taccuino|tacquino;taquino|Con «ccu».
soqquadro|socquadro;soquadro|È l'unica parola italiana di uso comune con «qq».
riscuotere|risquotere|Con «cu», come «scuotere».
evacuare|evaquare|Con «cu».
esterrefatto|esterefatto;esterrefato|Con due «r» e due «t».
collutorio|colluttorio|Con una «t»: viene dal latino «colluere», sciacquare.
colluttazione|collutazione|Con due «l» e due «t».
ubriaco|ubbriaco|Con una «b» sola.
pubblico|publico|Con due «b».
repubblica|republica|Con due «b».
soprannome|sopranome|Con due «n»: «sopra» fa raddoppiare la consonante.
piuttosto|piutosto;più tosto|Con due «t».
finché|finchè|L'accento è acuto, come in «perché».
purché|purchè|L'accento è acuto, come in «perché».
nonché|nonchè|L'accento è acuto, come in «perché».
giacché|giacchè|L'accento è acuto, come in «perché».
sicché|sicchè|L'accento è acuto, come in «perché».
macché|macchè|L'accento è acuto, come in «perché».
anziché|anzichè;anzi che|L'accento è acuto, come in «perché».
cosicché|cosicchè|L'accento è acuto, come in «perché».
ventitré|ventitrè;ventitre|«Tre» da solo non ha l'accento, i suoi composti sì, e acuto: ventitré, trentatré.
venga|venghi|Congiuntivo di «venire»: che lui venga. Anche nel Lei: «venga pure».
"""
# Si puo' scrivere in due modi
_TUTTE_E_DUE = """
sé stesso|se stesso|Vanno bene tutti e due. A scuola si insegna spesso «se stesso» senza accento; molti linguisti preferiscono «sé stesso». L'importante è scriverlo sempre nello stesso modo.
obiettivo|obbiettivo|Vanno bene tutti e due; «obiettivo» è il più usato.
eppure|e pure|Sono due cose diverse: «eppure» vuol dire tuttavia, «e pure» vuol dire e anche.
ovvero|ossia|Di solito vogliono dire tutti e due «cioè». Nei testi di legge «ovvero» può voler dire «oppure».
familiare|famigliare|Vanno bene tutti e due; «familiare» è il più usato.
lo pneumatico|il pneumatico|La forma consigliata è «lo pneumatico, gli pneumatici»; «il pneumatico» è molto usato nel parlato.
devo|debbo|Vanno bene tutti e due; «devo» è il più usato.
visto|veduto|Vanno bene tutti e due; «visto» è il più usato.
pressappoco|press'a poco|Vanno bene tutti e due; unito è il più usato.
tè|thè|La forma consigliata è «tè». «Thè» si trova, «the» è inglese.
buonasera|buona sera|Vanno bene tutti e due; unito è il più usato. Lo stesso per «buongiorno» e «buonanotte».
buongiorno|buon giorno|Vanno bene tutti e due; unito è il più usato.
buonanotte|buona notte|Vanno bene tutti e due; unito è il più usato.
mezz'ora|mezzora|Vanno bene tutti e due; con l'apostrofo è il più usato.
tutt'al più|tuttalpiù|Vanno bene tutti e due.
sennò|se no|Vanno bene tutti e due, quando vuol dire altrimenti.
oltretutto|oltre tutto|Vanno bene tutti e due; unito è il più usato.
perso|perduto|Vanno bene tutti e due; «perso» è il più usato.
"""
# Giuste tutte e due, ma dicono cose diverse
_DIPENDE = tuple((frozenset(r.split("|")[0].split(";")), r.split("|")[1]) for r in """
lì;li|**Lì** con l'accento è il posto: «è lì». **Li** senza è il pronome: «li ho visti».
là;la|**Là** con l'accento è il posto: «vai là». **La** senza è l'articolo o il pronome: «la casa», «la vedo».
dà;da;da'|**Dà** con l'accento è il verbo dare: «lui dà». **Da** senza è la preposizione: «vengo da Roma». **Da'** è l'ordine: «da' una mano».
sì;si|**Sì** con l'accento è il contrario di no. **Si** senza è il pronome: «si lava», «si dice».
né;ne;nè|**Né** con l'accento acuto nega: «né io né te». **Ne** senza è il pronome: «ne voglio due».
sé;se;sè|**Sé** con l'accento acuto è la persona: «pensa a sé». **Se** senza introduce un'ipotesi: «se piove».
è;e|**È** con l'accento è il verbo essere: «è tardi». **E** senza unisce: «pane e olio».
ho;o|**Ho** con la «h» è il verbo avere: «ho fame». **O** senza vuol dire oppure.
hai;ai|**Hai** con la «h» è il verbo avere: «hai ragione». **Ai** senza è la preposizione: «ai bambini».
ha;a|**Ha** con la «h» è il verbo avere: «ha sonno». **A** senza è la preposizione: «a casa».
hanno;anno|**Hanno** con la «h» è il verbo avere: «hanno fame». **Anno** senza sono i dodici mesi.
dì;di;di'|**Dì** con l'accento è il giorno: «due volte al dì». **Di** senza è la preposizione. **Di'** è l'ordine: «di' la verità».
tè;te|**Tè** con l'accento è la bevanda. **Te** senza è il pronome: «penso a te».
gli ho detto;le ho detto|**Gli** ho detto: a lui. **Le** ho detto: a lei. Per «a loro» oggi si usa «gli».
gli;le|Come pronome, **gli** vuol dire a lui e **le** a lei. Per «a loro» oggi si usa «gli».
avrei;avessi;se avrei;se avessi;io avrei;io avessi|Dopo «se» ci vuole **avessi**; **avrei** va nell'altra metà: «se avessi tempo, avrei già finito».
sarei;fossi;se sarei;se fossi;io sarei;io fossi|Dopo «se» ci vuole **fossi**; **sarei** va nell'altra metà: «se fossi in te, sarei più prudente».
potrei;potessi;se potrei;se potessi|Dopo «se» ci vuole **potessi**; **potrei** va nell'altra metà: «se potessi, verrei».
avallo;avvallo|**Avallo** è la garanzia, l'approvazione. **Avvallo** viene da avvallare, cioè abbassarsi come una valle.
""".strip().split("\n"))
_FEMMINILI = dict(x.split(":") for x in """attore:attrice;dottore:dottoressa;professore:professoressa;studente:studentessa;poeta:poetessa;scrittore:scrittrice;pittore:pittrice;direttore:direttrice;imperatore:imperatrice;lettore:lettrice;autore:autrice;infermiere:infermiera;cameriere:cameriera;parrucchiere:parrucchiera;
cuoco:cuoca;maestro:maestra;sindaco:sindaca;ministro:ministra;architetto:architetta;ingegnere:ingegnera;avvocato:avvocata;medico:medica;chirurgo:chirurga;notaio:notaia;impiegato:impiegata;operaio:operaia;principe:principessa;duca:duchessa;conte:contessa;barone:baronessa;re:regina;eroe:eroina;dio:dea;gallo:gallina;leone:leonessa;
elefante:elefantessa;cane:cagna;bue:mucca;toro:mucca;montone:pecora;marito:moglie;padre:madre;fratello:sorella;genero:nuora;maschio:femmina;uomo:donna;celibe:nubile;mago:maga;strega:strega;ladro:ladra;amico:amica;nonno:nonna;zio:zia;nipote:nipote;cantante:cantante;insegnante:insegnante;presidente:presidente;giudice:giudice;artista:artista;
dentista:dentista;giornalista:giornalista;farmacista:farmacista;regista:regista;atleta:atleta;collega:collega;paziente:paziente;cliente:cliente;vigile:vigile;preside:preside;custode:custode;abate:badessa;stregone:strega;campione:campionessa;vincitore:vincitrice;inventore:inventrice;nuotatore:nuotatrice;lavoratore:lavoratrice;senatore:senatrice""".replace("\n", "").split(";"))
_NOTE_FEMMINILI = {"avvocato": "Si usa anche «avvocatessa», e molte preferiscono «avvocato».", "medico": "Molte preferiscono «medico»: «la dottoressa è un bravo medico».", "ingegnere": "Molte preferiscono «ingegnere».", "architetto": "Molte preferiscono «architetto».", "presidente": "Cambia l'articolo: «la presidente».", "notaio": "Molte preferiscono «notaio».",
                   "sindaco": "Si trova ancora «il sindaco» anche per una donna.", "ministro": "Si trova ancora «il ministro» anche per una donna.", "poeta": "Oggi si usa anche «la poeta».", "chirurgo": "Molte preferiscono «chirurgo».", "toro": "Si dice anche «vacca».", "bue": "Si dice anche «vacca»."}
_DOMANDE = {
    r"(?:si (?:può dire|dice)|è giusto|è corretto)(?: dire)? a me mi(?: piace)?": "Nel parlato si usa, e non è un errore grave. In un testo scritto o a scuola è meglio **«a me piace»** oppure **«mi piace»**: «a me» e «mi» dicono la stessa cosa.",
    r"(?:si (?:può dire|dice)|è giusto|è corretto)(?: dire)? ma però": "Sì, si può dire: lo dicono anche i dizionari. In un testo scritto però è più pulito usarne **uno solo**, «ma» oppure «però».",
    r"quando si (?:usa|mette|scrive) (?:la )?d eufonica|ed o e|ad o a": "La «d» si aggiunge **quando la parola dopo comincia con la stessa vocale**: «ed ecco», «ad andare». Negli altri casi si scrive «e», «a». Restano modi fissi come «ad esempio».",
}
_PLURALI = """
ciliegia ciliegie;valigia valigie;camicia camicie;arancia arance;provincia province;spiaggia spiagge;pioggia piogge;faccia facce;goccia gocce;buccia bucce;frangia frange;treccia trecce;farmacia farmacie;bugia bugie;grigia grigie;socia socie;roccia rocce;doccia docce;traccia tracce
uovo uova;dito dita;braccio braccia;ginocchio ginocchia;osso ossa;lenzuolo lenzuola;paio paia;migliaio migliaia;centinaio centinaia;miglio miglia;riso risa;labbro labbra;ciglio ciglia;sopracciglio sopracciglia;membro membri;muro muri;dio dèi;uomo uomini;bue buoi;tempio templi
amico amici;nemico nemici;greco greci;medico medici;sindaco sindaci;tedesco tedeschi;cuoco cuochi;gioco giochi;fuoco fuochi;lago laghi;ago aghi;albergo alberghi;dialogo dialoghi;psicologo psicologi;biologo biologi;asparago asparagi;chirurgo chirurghi;stomaco stomaci;parco parchi;banco banchi;porco porci;manico manici;catalogo cataloghi
virus virus;film film;bar bar;città città;caffè caffè;re re;gru gru;crisi crisi;analisi analisi;euro euro;computer computer;sport sport;autobus autobus;cinema cinema;foto foto;moto moto;auto auto;radio radio;tesi tesi;serie serie;specie specie;goal goal;gas gas
problema problemi;tema temi;poeta poeti;programma programmi;sistema sistemi;pianeta pianeti;mano mani;ala ali;arma armi;eco echi;zio zii;addio addii;principio princìpi;principe prìncipi;studio studi;occhio occhi;figlio figli;orologio orologi;formaggio formaggi
capostazione capistazione;capoluogo capoluoghi;cassaforte casseforti;pomodoro pomodori;francobollo francobolli;arcobaleno arcobaleni;ferrovia ferrovie;altoparlante altoparlanti;portafoglio portafogli;asciugamano asciugamani;passaporto passaporti;pianoforte pianoforti;capolavoro capolavori;terracotta terrecotte;caposquadra capisquadra;palcoscenico palcoscenici;apribottiglie apribottiglie;portachiavi portachiavi
"""
_NOTE_PLURALI = {"braccio": "«I bracci» sono quelli di una gru o di una croce.", "dito": "«I diti» si dice solo col nome del dito: «i diti mignoli».", "osso": "«Gli ossi» sono quelli degli animali, per il brodo o per il cane.", "muro": "«Le mura» sono quelle di una città o di una casa.", "ginocchio": "Si può dire anche «i ginocchi».", "lenzuolo": "«Le lenzuola» sono il paio del letto; presi uno per uno, «i lenzuoli».",
                 "labbro": "«I labbri» sono quelli di una ferita.", "ciglio": "«I cigli» sono quelli della strada.", "sopracciglio": "Si può dire anche «i sopraccigli».", "euro": "Un euro, due euro.", "chirurgo": "Si trova anche «chirurgi», ormai raro.", "stomaco": "Si può dire anche «stomachi».",
                 "provincia": "Si trova anche «provincie», ormai antico.", "membro": "«Le membra» sono le parti del corpo.", "riso": "«Le risa» sono le risate; il riso da mangiare fa «i risi».", "manico": "Si può dire anche «manichi».", "dio": "Con l'articolo si dice «gli dèi».", "pomodoro": "Si trova anche «pomidoro», ormai antico.", "miglio": "«I migli» sono i chicchi del cereale."}
_PARTICIPI = {"esigere": "esatto", "redigere": "redatto", "dirimere": "non si usa", "cuocere": "cotto", "muovere": "mosso", "scuotere": "scosso", "spegnere": "spento", "cogliere": "colto", "porgere": "porto", "espellere": "espulso", "aprire": "aperto", "offrire": "offerto", "morire": "morto", "nascere": "nato", "vivere": "vissuto", "rimanere": "rimasto", "valere": "valso", "piacere": "piaciuto",
              "cadere": "caduto", "rompere": "rotto", "stringere": "stretto", "dipingere": "dipinto", "correggere": "corretto", "dividere": "diviso", "mettere": "messo", "nascondere": "nascosto", "risolvere": "risolto", "assumere": "assunto", "bere": "bevuto", "succedere": "successo", "concedere": "concesso", "scendere": "sceso", "spendere": "speso", "vincere": "vinto", "togliere": "tolto",
              "scegliere": "scelto", "rispondere": "risposto", "friggere": "fritto", "distinguere": "distinto", "estinguere": "estinto", "dirigere": "diretto", "proteggere": "protetto", "soffrire": "sofferto", "coprire": "coperto", "fare": "fatto", "dire": "detto", "stare": "stato", "essere": "stato", "venire": "venuto", "perdere": "perso (o perduto)", "vedere": "visto (o veduto)",
              "splendere": "non si usa", "competere": "non si usa", "soccombere": "non si usa", "incutere": "incusso", "assolvere": "assolto", "evolvere": "evoluto", "chiedere": "chiesto", "chiudere": "chiuso", "correre": "corso", "crescere": "cresciuto", "leggere": "letto", "scrivere": "scritto", "prendere": "preso", "piangere": "pianto", "ridere": "riso", "uccidere": "ucciso", "tendere": "teso", "fondere": "fuso"}

_LINGUE = {
    "inglese": {"numeri": "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty", "giorni": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday", "mesi": "January February March April May June July August September October November December", "stagioni": "spring summer autumn winter", "colori": "red yellow blue green orange purple pink brown black white grey"},
    "spagnolo": {"numeri": "uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte", "giorni": "lunes martes miércoles jueves viernes sábado domingo", "mesi": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "stagioni": "primavera verano otoño invierno", "colori": "rojo amarillo azul verde naranja morado rosa marrón negro blanco gris"},
    "francese": {"numeri": "un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf vingt", "giorni": "lundi mardi mercredi jeudi vendredi samedi dimanche", "mesi": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre", "stagioni": "printemps été automne hiver", "colori": "rouge jaune bleu vert orange violet rose marron noir blanc gris"},
    "tedesco": {"numeri": "eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig", "giorni": "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag", "mesi": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember", "stagioni": "Frühling Sommer Herbst Winter", "colori": "rot gelb blau grün orange lila rosa braun schwarz weiß grau"},
    "portoghese": {"numeri": "um dois três quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezasseis dezassete dezoito dezanove vinte", "giorni": "segunda-feira terça-feira quarta-feira quinta-feira sexta-feira sábado domingo", "mesi": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro", "stagioni": "primavera verão outono inverno", "colori": "vermelho amarelo azul verde laranja roxo rosa castanho preto branco cinzento"},
}
_ITALIANE = {"giorni": "lunedì martedì mercoledì giovedì venerdì sabato domenica".split(), "mesi": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), "stagioni": "primavera estate autunno inverno".split(), "colori": "rosso giallo blu verde arancione viola rosa marrone nero bianco grigio".split()}
_DECINE_EN = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_GRECO = "Α α alfa;Β β beta;Γ γ gamma;Δ δ delta;Ε ε epsilon;Ζ ζ zeta;Η η eta;Θ θ theta;Ι ι iota;Κ κ kappa;Λ λ lambda;Μ μ mi;Ν ν ni;Ξ ξ xi;Ο ο omicron;Π π pi;Ρ ρ rho;Σ σ sigma;Τ τ tau;Υ υ ypsilon;Φ φ phi;Χ χ chi;Ψ ψ psi;Ω ω omega"


def _piatto(x: str) -> str:
    return re.sub(r"\s+", " ", x.lower().replace("’", "'").replace("`", "'")).strip(" «»\"“”?!.,;:")


def _leggi(testo: str) -> dict[str, tuple[str, str, frozenset]]:
    fuori = {}
    for riga in testo.strip().split("\n"):
        giusta, altre, perche = riga.split("|")
        forme = frozenset([giusta, *altre.split(";")])
        if len(forme) < 2 or not perche:
            continue
        for f in forme:
            fuori.setdefault(f, (giusta, perche, forme))
    return fuori


# Scritte cosi' sono giuste anche loro, ma vogliono dire un'altra cosa: da sole non sono un errore da correggere
_ALTRE_PAROLE = frozenset(("ce", "cera", "centra", "apposto", "affianco", "infondo", "avvolte", "camice", "benefico", "collazione", "visto", "dopo di che"))
_UNA, _DUE = _leggi(_DUBBI), _leggi(_TUTTE_E_DUE)
_PLUR = dict(p.split(" ", 1) for r in _PLURALI.strip().split("\n") for p in r.split(";"))
_SCRIVE = re.compile(r"(?i)\A(?:(?:ma|e|scusa|ehi|ciao|jack|dimmi|secondo te),? )*(?:(?:come )?si (?:scrive|dice)|(?:è )?(?:più )?(?:giusto|corretto|meglio)(?: dire| scrivere)?|(?:come )?devo scrivere|(?:come )?è corretto|qual è la forma (?:giusta|corretta),?|come si scrive)?:? ?")
_CODA = re.compile(r"(?i),? (?:quale (?:è|e'|sarebbe) (?:giusto|corretto|quello giusto|la forma (?:giusta|corretta))|come si scrive|si scrive|qual è (?:giusto|corretto|quello giusto)|con (?:o senza )?(?:l'?)?(?:apostrofo|accento)(?: o senza)?)\Z")


def _dubbio(t: str) -> str:
    chiede = _SCRIVE.match(t)
    corpo = _CODA.sub("", t[chiede.end():] if chiede else t).strip()
    chiesto = bool(chiede and chiede[0].strip()) or corpo != t
    pezzi = [_piatto(x) for x in re.split(r"(?i) (?:o|oppure|o invece) |, ?", corpo) if x.strip()]
    if not 1 <= len(pezzi) <= 3 or len(pezzi) == 1 and not chiesto:
        return ""
    for tavola in (_DUE, _UNA):
        v = tavola.get(pezzi[0])
        if not v or len(pezzi) == 1 and pezzi[0] in _ALTRE_PAROLE or not all(p in v[2] for p in pezzi) or len(pezzi) > 1 and len(set(pezzi)) < 2:
            continue
        giusta, perche, forme = v
        if tavola is _DUE:
            return f"**{giusta[:1].upper() + giusta[1:]}** o **{next(f for f in forme if f != giusta)}**? {perche}" if len(pezzi) > 1 else ""
        return f"Si scrive **{giusta}**. {perche}"
    return ""


def _diversi(t: str) -> str:
    """«Lì o li», «differenza tra e ed è», «sì con l'accento quando»."""
    if m := re.fullmatch(r"(?i)(?:(?:che|qual è la) )?differenza (?:c'è )?(?:tra|fra) [«\"“]?(.{1,20}?)[»\"”]? (?:e|ed) [«\"“]?(.{1,20})", t):
        pezzi = [_piatto(m[1]), _piatto(m[2])]
    elif m := re.fullmatch(r"(?i)(?:quando (?:si (?:scrive|usa|mette) )?)?[«\"“]?(\S{1,6}?)[»\"”]? (?:con|vuole) (?:o senza )?(?:l'|la )?(?:accento|h|acca|apostrofo)(?: quando(?: si (?:usa|scrive|mette))?)?", t):
        pezzi = [_piatto(m[1])]
    else:
        chiede = _SCRIVE.match(t)
        pezzi = [_piatto(x) for x in re.split(r"(?i) (?:o|oppure) ", _CODA.sub("", t[chiede.end():] if chiede else t).strip()) if x.strip()]
        if len(pezzi) == 3 and "o" in t.lower().split() and re.fullmatch(r"(?i)ho o o", t):
            pezzi = ["ho", "o"]
        if re.fullmatch(r"(?i)ho o o", t):
            pezzi = ["ho", "o"]
        pezzi = [re.sub(r" a (?:lui|lei|maria|luca|mia madre|mio padre)\Z", "", p) for p in pezzi]
        if len(pezzi) != 2:
            return ""
    if len(set(pezzi)) != len(pezzi):
        return ""
    for forme, detto in _DIPENDE:
        if all(p in forme for p in pezzi):
            return detto if len(pezzi) > 1 or len(pezzi[0]) <= 5 else ""
    return ""


def _femminile(t: str) -> str:
    m = re.fullmatch(r"(?i)(?:(?:qual è|quale è|come si (?:fa|dice|scrive)|dimmi) )?(?:il )?femminile (?:di|della parola|del nome) [«\"“]?([a-zà-ÿ]{2,15})[»\"”]?", t)
    if not m or (p := m[1].lower()) not in _FEMMINILI or _FEMMINILI[p] == p == "strega":
        return ""
    f = _FEMMINILI[p]
    return (f"**{f.capitalize()}**." if f != p else f"Non cambia: **la {p}**." if p not in ("artista", "atleta", "insegnante") else f"Non cambia: **un'{p}**.") + (f" {_NOTE_FEMMINILI[p]}" if p in _NOTE_FEMMINILI and p != "presidente" else "")


def _plurale(t: str) -> str:
    m = re.fullmatch(r"(?i)(?:(?:qual è|quale è|come si (?:fa|dice|scrive)|dimmi) )?(?:il )?plurale (?:di|della parola|del nome|di una) [«\"“]?([a-zà-ÿ]{2,20})[»\"”]?", t)
    if not m or (p := m[1].lower()) not in _PLUR:
        return ""
    return (f"**{_PLUR[p]}**." if _PLUR[p] != p else f"Non cambia: **{p}**.") + (f" {_NOTE_PLURALI[p]}" if p in _NOTE_PLURALI else "")


def _participio(t: str) -> str:
    m = re.fullmatch(r"(?i)(?:(?:qual è|quale è|come si (?:fa|dice)|dimmi) )?(?:il )?participio passato (?:di|del verbo) [«\"“]?([a-zà-ÿ]{3,15})[»\"”]?", t)
    if not m or (p := m[1].lower()) not in _PARTICIPI:
        return ""
    if _PARTICIPI[p] == "non si usa":
        return f"«{p[:1].upper() + p[1:]}» **non ha un participio passato** in uso: si gira la frase con un altro verbo."
    return f"**{_PARTICIPI[p][:1].upper() + _PARTICIPI[p][1:]}**." + (" «Esatto» qui vuol dire riscosso: «le tasse esatte»." if p == "esigere" else "")


def _in_inglese(n: int) -> str:
    uni = _LINGUE["inglese"]["numeri"].split()
    return uni[n - 1] if n <= 20 else "one hundred" if n == 100 else _DECINE_EN[n // 10 - 2] + (f"-{uni[n % 10 - 1]}" if n % 10 else "")


def _lingue(t: str) -> str:
    if re.fullmatch(r"(?i)(?:(?:dimmi|scrivi(?:mi)?|qual è|fammi vedere|elenca(?:mi)?) )?(?:l')?alfabeto greco(?: completo)?", t):
        return "\n".join(["| Maiuscola | Minuscola | Nome |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in (x.split(" ") for x in _GRECO.split(";"))]) + "\n\nA fine parola la sigma minuscola si scrive ς."
    m = re.fullmatch(r"(?i)(?:(?:dimmi|scrivi(?:mi)?|elenca(?:mi)?|fammi|dammi|come si dicono|quali sono|conta) )?(?:i |gli |le )?(?:(numeri)|(giorni)(?: della settimana)?|(mesi)(?: dell'anno)?|(stagioni)|(colori))?(?: ?(?:da 1 a|fino a) ?(\d{1,3}))? in (inglese|spagnolo|francese|tedesco|portoghese)(?: (?:da 1 a|fino a) ?(\d{1,3}))?", t)
    if not m or not any(m.groups()[:5]) and not ("conta" in t.lower() and (m[6] or m[8])):
        return ""
    che = next((x.lower() for x in m.groups()[:5] if x), "numeri")
    lingua, fine = m[7].lower(), m[6] or m[8]
    if che == "numeri":
        n = int(fine or 20)
        if not 2 <= n <= (100 if lingua == "inglese" else 20):
            return ""
        parole = [_in_inglese(x) for x in range(1, n + 1)] if lingua == "inglese" else _LINGUE[lingua]["numeri"].split()[:n]
        if n > 20:
            return ", ".join(f"{i} {p}" for i, p in enumerate(parole, 1)) + "."
        return "\n".join(f"{i}. {p}" for i, p in enumerate(parole, 1)) + ("\n\nIn Brasile 16, 17 e 19 si dicono «dezesseis», «dezessete», «dezenove»." if lingua == "portoghese" and n > 15 else "")
    if fine:
        return ""
    return "\n".join(f"- {a}: **{b}**" for a, b in zip(_ITALIANE[che], _LINGUE[lingua][che].split())) + ("\n\nIn inglese giorni e mesi vogliono la maiuscola." if lingua == "inglese" and che in ("giorni", "mesi") else "")


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 3 <= len(testo) <= 130 or "\n" in testo.strip():
        return ""
    t = re.sub(r"\s+", " ", testo.replace("’", "'")).strip().rstrip(" ?!.").strip()
    for cerca, detto in _DOMANDE.items():
        if re.fullmatch(f"(?i)(?:{cerca})", t):
            return detto
    return _plurale(t) or _femminile(t) or _participio(t) or _lingue(t) or _dubbio(t) or _diversi(t)
