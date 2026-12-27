"""Le schede del Browser di Jack Code nella pagina vera (static/pannello-browser.js), col programma per Windows finto presente dall'inizio:
la bozza che passa alla sessione che nasce, e solo a lei; e a chi vanno quando la sessione sparisce, anche da un'altra pagina di Jack. La finestra vera e'
in test_pannello_schede.py."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera  # noqa: E402

SCENARI = r'''
const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
const adesso = () => new Date().toISOString(), luogo = { pc: "p1", pc_nome: "PC", cartella: "C:\\spazio", tipo: "sessione" };
const progettiS = [{ id: "s0", name: "Vecchia", tipo: "codice", code: "sessione", luogo }];
S.elenco = [{ id: "vecchia", title: "Vecchia", project_id: "s0", updated_at: adesso() }];
S.chat.vecchia = [{ role: "user", content: "ciao", created_at: adesso() }];
S.su["/api/code/pc"] = () => J({ pc: [{ id: "p1", nome: "PC", acceso: true, versione: "24", copia: true }] });
S.su["/api/code/modifiche"] = () => J({ file: [] });
S.su["/api/code/editor"] = () => J({ ok: true, attivita: [], voci: [], file: [], testo: "" });
IDBFactory.prototype.open = () => { throw new Error(); };   // le sessioni temporanee restano in questa pagina: il disco non segue l'orologio della prova, che corre
let nate = 0, chatNate = 0;
S.su["/api/code/sessioni"] = () => { const p = { id: "s" + ++nate, name: "Nata", tipo: "codice", code: "sessione", luogo }; progettiS.push(p); return J(p); };
S.su["/api/conversations"] = (init) => {
  if (init.method !== "POST") return J({ conversations: S.elenco, projects: progettiS, pin_impostato: false, sbloccato: false });
  const c = { id: "nata" + ++chatNate, title: "Nuova chat", project_id: JSON.parse(init.body).project_id, updated_at: adesso() };
  S.elenco = [c, ...S.elenco];
  return J(c);
};

// il programma per Windows: le schede di ogni sessione, come le tiene desktop/schede_browser.py
const W = window.W = { chiesti: [], schede: {}, scelta: {}, chat: "", n: 0, posto: {} };
const dice = (n, x = {}) => { const s = Object.assign(W.schede[n], x); window.jackBrowser({ che: "scheda", ...s, davanti: W.scelta[s.chat] === s.n }); };
const sue = (chat) => Object.values(W.schede).filter((x) => x.chat === chat);
const passa = (da, a) => { if (da === a || !W.scelta[da]) return; sue(da).forEach((x) => { x.chat = a; }); W.scelta[a] = W.scelta[da]; delete W.scelta[da]; };
const via = (n) => { const s = W.schede[n]; delete W.schede[n]; W.scelta[s.chat] = sue(s.chat).at(-1)?.n || 0; window.jackBrowser({ che: "chiusa", n, chat: s.chat, davanti: W.scelta[s.chat] }); };
const nasce = (chat, x = {}) => { const n = ++W.n; W.schede[n] = { n, chat, titolo: "", url: "", icona: "", carica: false, errore: "", indietro: false, avanti: false, jack: false }; W.scelta[chat] = n; dice(n, x); return n; };
window.pywebview = { api: { collega_pc: 1, stato_pc: async () => ({ pc_id: "p1", configurato: true, stato: "collegato", utente: "" }), browser: async (c) => {
  W.chiesti.push(c);
  await null;   // il programma risponde, e dice le novita', sempre dopo: mai nel mezzo di quello che sta facendo la pagina
  if (c.fai === "posto") W.posto = c;   // dove sta adesso il motore: w 0 = tolto
  if (c.fai === "sessione") {
    if (c.da) passa(c.da, c.chat);
    W.chat = c.chat;
    sue(c.chat).forEach((x) => dice(x.n));
    if (W.daAprire === c.chat && c.mostra) { W.daAprire = ""; window.jackBrowser({ che: "apri", chat: c.chat }); }   // ci ha lavorato Jack mentre l'utente era altrove
    return { ok: true, davanti: W.scelta[c.chat] || 0 };
  }
  if (c.fai === "nuova") return { ok: true, n: nasce(W.chat, { url: c.url || "" }) };
  if (c.fai === "vai") dice(c.n, { url: c.url });
  if (c.fai === "scegli") { W.scelta[W.chat] = c.n; dice(c.n); }
  if (c.fai === "chiudi") via(c.n);
  if (c.fai === "dimentica") { if (c.a) c.chat.forEach((x) => passa(x, c.a)); c.chat.flatMap(sue).forEach((x) => via(x.n)); }
  if (c.fai === "foto") return { ok: true, foto: "" };
  return { ok: true };
} } };
const ultimo = (fai) => W.chiesti.filter((c) => c.fai === fai).at(-1);
const passata = (chat) => W.chiesti.some((c) => c.fai === "sessione" && c.chat === chat && c.da === "nuova");

await finche(() => document.body.classList.contains("code-home"), 5000);
await pausa(1500);
window.dispatchEvent(new Event("pywebviewready"));
await ricaricaElenco();
document.documentElement.dataset.animazioni = "off";
uno("#novita")?.remove();
const pan = uno("#pannello-pc"), campo = pan.querySelector(".pb-barra input"), strisce = () => tutti(".pb-scheda");
const apriPannello = async () => { if (pan.hidden) pan.dispatchEvent(new CustomEvent("mostra-vista", { detail: "anteprima" })); return finche(() => !pan.hidden); };
const vaiA = async (url) => { campo.value = url; pan.querySelector(".pb-barra").requestSubmit(); return finche(() => strisce().length); };
const inCasa = async () => { await JackCode.apriHome(); await finche(() => ultimo("sessione")?.chat === "nuova"); await pausa(50); await apriPannello(); };
const scrivo = async (testo) => { S.manda = null; uno("#input-messaggio").value = testo; uno("#form-invio").requestSubmit(); await finche(() => S.manda); };

// ---- la bozza passa alla sessione che nasce, e solo a lei
await finche(() => pan.classList.contains("browser-vero"));
ver(await apriPannello() && await finche(() => ultimo("sessione")?.chat === "nuova"), "nella schermata iniziale le schede sono della bozza", W.chiesti);
await vaiA("https://verdolini.it/");
ver(sue("nuova").length === 1 && strisce().length === 1, "un sito aperto prima di scrivere", W.schede);
await scrivo("che cosa c'è in questa pagina?");
ver(ultimo("sessione").chat === "nata1" && passata("nata1"), "primo messaggio: la scheda passa alla sessione che nasce", W.chiesti.filter((c) => c.fai === "sessione"));
await pausa(50);
ver(strisce().length === 1 && sue("nata1").length === 1 && campo.value === "https://verdolini.it/", "e si vede ancora", [strisce().length, W.schede]);
S.finisci("ecco");
await finche(() => !inviandoOra);
await inCasa();
ver(!strisce().length, "una bozza nuova comincia senza schede", strisce().length);
await vaiA("https://altro.it/");
await apriConversazione("nata1");
await finche(() => ultimo("sessione").chat === "nata1");
ver(sue("nuova").length === 1 && sue("nata1").length === 1, "riaperta dal menu quella sessione non si prende la bozza dopo", ultimo("sessione"));
await inCasa();
await apriConversazione("vecchia");
await finche(() => ultimo("sessione").chat === "vecchia");
ver(!passata("vecchia") && sue("nuova").length === 1, "e una sessione vecchia nemmeno", ultimo("sessione"));
await inCasa();
await JackCode.temporanea();
await scrivo("prova qui");
ver(ultimo("sessione").chat.startsWith("tmp-") && passata(ultimo("sessione").chat) && !sue("nuova").length, "vale anche per una sessione temporanea", ultimo("sessione"));
S.finisci("fatto");
await finche(() => !inviandoOra);
await inCasa();
await vaiA("https://terzo.it/");
pan.querySelector('[data-vista="terminale"]').click();
pan.querySelector(".pt-riga input").value = "echo ciao";
pan.querySelector(".pt-riga").requestSubmit();
await finche(() => ultimo("sessione").chat.startsWith("nata"));
ver(passata(ultimo("sessione").chat) && sue(ultimo("sessione").chat).length === 1, "e per quella che nasce da un comando nel terminale", ultimo("sessione"));

// ---- la sessione che se le e' prese resta vuota (il messaggio non parte, o ci si ripensa) e si scarta da sola: tornano dov'erano, vive
const risponde = S.su["/api/chat"], casella = uno("#input-messaggio");
const rifiutato = async () => {
  S.su["/api/chat"] = () => J({ error: "Hai finito i messaggi di oggi.", crediti_finiti: true, quale: "giorno", riparte_ts: Date.now() / 1000 + 7200 }, 429);
  casella.value = "che cosa c'è qui?"; uno("#form-invio").requestSubmit();
  await finche(() => ultimo("sessione").chat !== "nuova" && !inviandoOra && casella.value);
  S.su["/api/chat"] = risponde; casella.value = "";
  await pausa(50);
  return ultimo("sessione").chat;
};
await inCasa();
const mia = nasce("nuova", { url: "https://verdolini.it/", titolo: "Verdolini" }), siRitrova = () => finche(() => W.schede[mia]?.chat === "nuova" && !!uno(`.pb-scheda[data-n="${mia}"]`), 2000), doveSta = () => [W.schede[mia], strisce().length];
let vuota = await rifiutato();
ver(passata(vuota) && W.schede[mia].chat === vuota && strisce().length, "limite finito al primo messaggio: la sessione e' nata, col sito", [vuota, doveSta()]);
await inCasa();
ver(await siRitrova(), "tornando alla schermata iniziale il sito c'e' ancora", doveSta());
vuota = await rifiutato();
await apriConversazione("vecchia");
await finche(() => ultimo("sessione").chat === "vecchia");
await pausa(50);
ver(W.schede[mia]?.chat === "nuova" && !strisce().length, "andando in un'altra sessione non se lo prende lei", doveSta());
await inCasa();
ver(await siRitrova(), "e lo si ritrova tornando", doveSta());
await nuovaConversazione("s0");
await finche(() => ultimo("sessione").chat.startsWith("nata"));
ver(W.schede[mia].chat === conversazioneAttivaId, "col «+» di un progetto passa alla sessione nuova", doveSta());
await nuovaConversazione("s1");
await finche(() => ultimo("sessione").chat === conversazioneAttivaId && W.schede[mia].chat === conversazioneAttivaId, 2000);
ver(W.schede[mia].chat === conversazioneAttivaId && strisce().length, "ci si ripensa, un altro «+»: segue", [conversazioneAttivaId, doveSta()]);
await apriConversazione("vecchia");
await finche(() => ultimo("sessione").chat === "vecchia");
await inCasa();
ver(await siRitrova(), "ci si ripensa e basta: torna nella schermata iniziale", doveSta());
await JackCode.temporanea();
vuota = await rifiutato();
ver(vuota.startsWith("tmp-") && W.schede[mia].chat === vuota, "una sessione temporanea che non parte", [vuota, doveSta()]);
await inCasa();
ver(await siRitrova(), "vale anche per lei", [doveSta(), W.chiesti.slice(-4)]);
sue("nuova").forEach((x) => via(x.n));

// ---- «Applica e tieni la sessione»: la temporanea resta con un nome nuovo, e i siti aperti li' sono ancora suoi
S.su["/api/code/temporanea/applica"] = (init) => J(JSON.parse(init.body).guarda ? { nuovi: ["listino.txt"], cambiati: [], tolti: [], conflitti: [] } : { applicato: true, progetto: "s0" });
S.su["/api/temporanee/tieni"] = () => { S.chat.tenuta = S.chat.vecchia; S.elenco = [{ id: "tenuta", title: "Tenuta", project_id: "s0", updated_at: adesso() }, ...S.elenco]; return J({ id: "tenuta" }); };
window.chiediConferma = async () => true;
await JackCode.temporanea();
await scrivo("prova qui");
S.finisci("fatto");
await finche(() => !inviandoOra);
const provvisoria = conversazioneAttivaId;
await vaiA("https://verdolini.it/");
const sito = W.scelta[provvisoria];
Object.assign(JackTemporanee.voci.get(provvisoria), { copia: "progetto", messaggi: S.chat.vecchia });
JackTemporanee.menu(conversazioni.find((c) => c.id === provvisoria), 300, 300);
[...uno("#menu-contestuale").querySelectorAll("button")].find((b) => b.textContent.includes("Applica e tieni la sessione")).click();
await finche(() => ultimo("sessione").chat === "tenuta");
ver(await finche(() => W.schede[sito]?.chat === "tenuta" && !!uno(`.pb-scheda[data-n="${sito}"]`), 2000), "tenuta una sessione temporanea, il sito aperto li' resta", [W.schede[sito], W.chiesti.filter((c) => c.fai !== "posto").slice(-4)]);
sue("tenuta").forEach((x) => via(x.n));

// ---- le finestre dei siti: un documento preparato da loro, e una finestra vuota che riempiono loro
const voci = () => { pan.querySelector('[data-fai="altro"]').click(); const t = uno("#menu-contestuale").textContent; chiudiMenu(); return t; };
await inCasa();
await vaiA("https://verdolini.it/");
const qui = W.scelta.nuova;
ver(voci().includes("Apri nel tuo browser"), "un sito si apre anche nel proprio browser");
dice(qui, { url: "blob:https://verdolini.it/1234", titolo: "Bolletta" });
await finche(() => campo.value.startsWith("blob:"));
ver(!voci().includes("Apri nel tuo browser"), "un documento che esiste solo li' no");
W.chiesti.length = 0;
pan.querySelector(".pb-barra").requestSubmit();
await pausa(60);
ver(!ultimo("vai"), "e Invio sul suo indirizzo non lo cerca su Google", W.chiesti);
dice(qui, { url: "about:blank", titolo: "Ricevuta" });
await finche(() => campo.value === "about:blank");
await pausa(400);
ver(pan.querySelector(".pb-casa").hidden && W.posto.w > 0, "una finestra vuota riempita dal sito si vede, al posto della schermata iniziale", W.chiesti);

// ---- il motore cade: il messaggio sta al suo posto (sotto non si vedrebbe), col modo di ripartire
const area = pan.querySelector(".pb-area"), detto = () => [...area.children].filter((x) => x.offsetHeight).map((x) => x.textContent.trim()).join(" ");
dice(qui, { url: "https://verdolini.it/", titolo: "Verdolini", errore: "HostNameNotResolved" });
await pausa(400);
ver(W.posto.w > 0 && !detto(), "un programma vecchio che manda i codici della rete: resta la pagina del motore", [W.posto, detto()]);
dice(qui, { guasto: "La pagina si è bloccata", carica: false });
ver(await finche(() => W.posto.w === 0) && detto().includes("La pagina si è bloccata") && detto().includes("Ricarica"), "pagina bloccata: si dice, e il motore si toglie da davanti", [W.posto, detto()]);
[...area.querySelectorAll("button")].find((b) => b.textContent.trim() === "Ricarica").click();
ver(ultimo("ricarica")?.n === qui, "«Ricarica» la fa ripartire", W.chiesti.at(-1));
dice(qui, { guasto: "", carica: true });
ver(await finche(() => W.posto.w > 0) && !detto(), "e torna la pagina", [W.posto, detto()]);
dice(await nasce("nuova", { guasto: "Il browser non è partito" }));
ver(await finche(() => detto().includes("Il browser non è partito")) && pan.querySelector(".pb-casa").hidden, "vale anche per una scheda ancora vuota, al posto della schermata iniziale", detto());

// ---- la foto da mettere sotto ai menu di Jack e' della pagina arrivata, non di quella che se ne sta andando
W.scelta.nuova = qui;
await pausa(1700);
W.chiesti.length = 0;
dice(qui, { url: "https://verdolini.it/listino", carica: false });   // l'indirizzo appena scritto: il sito non e' ancora partito
dice(qui, { carica: true });
await pausa(700);
ver(!ultimo("foto"), "mentre il sito arriva non si fotografa quello di prima", W.chiesti);
dice(qui, { carica: false });
ver(await finche(() => ultimo("foto")?.n === qui, 2000), "arrivato, si'", W.chiesti);

// ---- una finestra che il sito voleva aprire da solo: si dice sopra la pagina, e la si puo' aprire
const nota = pan.querySelector(".pb-nota"), aprila = nota.querySelector(".pb-voce"), siVede = (x) => !!x.offsetHeight;
W.scelta.nuova = qui;
dice(qui, { url: "https://verdolini.it/", fermata: "" });
await finche(() => W.posto.w > 0);
const alto = W.posto.y;
ver(!siVede(nota), "di solito non c'e' niente da dire");
dice(qui, { fermata: "https://pubblicita.it/" });
ver(await finche(() => siVede(nota)) && siVede(aprila) && await finche(() => W.posto.y > alto), "si dice, e il sito le fa posto", [W.posto.y, alto]);
aprila.click();
ver(ultimo("aprila")?.n === qui && await finche(() => !siVede(nota)), "«Aprila» lo chiede al programma, e il messaggio se ne va", W.chiesti.at(-1));
dice(qui, { fermata: "" });
await pausa(60);
dice(qui, { fermata: "https://pubblicita.it/" });
ver(await finche(() => siVede(nota)), "ricaricata la pagina si puo' aprire di nuovo");
dice(qui, { url: "https://verdolini.it/listino", fermata: "https://pubblicita.it/" });
await finche(() => siVede(nota));
nota.querySelector('[aria-label="Chiudi"]').click();
await finche(() => !siVede(nota));
dice(qui, { titolo: "Listino" });
await pausa(60);
ver(!siVede(nota), "chiuso, non torna a ogni notizia di quella pagina");
dice(qui, { url: "https://verdolini.it/listino/scarpe" });
await pausa(60);
ver(!siVede(nota), "nemmeno se il sito cambia indirizzo senza ricaricarsi");
const altra = nasce("nuova", { url: "https://altra.it/", titolo: "Altra", fermata: "https://reclame.it/" }), tornato = [];
await finche(() => siVede(nota));
nota.querySelector('[aria-label="Chiudi"]').click();
await finche(() => !siVede(nota));
for (const n of [qui, altra, qui]) {
  uno(`.pb-scheda[data-n="${n}"]`).click();
  await finche(() => uno(".pb-scheda.selezionata")?.dataset.n === String(n));
  await pausa(60);
  tornato.push(siVede(nota));
}
ver(!tornato.includes(true), "chiuso in due schede, non torna passando dall'una all'altra", tornato);
via(altra);
W.scelta.nuova = qui;
dice(qui, { url: "https://verdolini.it/ricevute", fermata: "about:blank" });
ver(await finche(() => siVede(nota)) && !siVede(aprila), "una finestra vuota: aprirla adesso non servirebbe");
dice(qui, { fermata: "" });
window.jackBrowser({ che: "avviso", chat: "nuova", testo: "Ci sono già 20 schede aperte: chiudine qualcuna." });
ver(await finche(() => document.body.textContent.includes("Ci sono già 20 schede aperte: chiudine qualcuna.")), "un link che non si puo' aprire lo dice");

// ---- i tasti del browser, quando il cursore non e' dentro il sito
const premi = (key, dove = document.body, x = {}) => { const e = new KeyboardEvent("keydown", { key, ctrlKey: !key.startsWith("F"), bubbles: true, cancelable: true, ...x }); dove.dispatchEvent(e); return e.defaultPrevented; };
const seconda = nasce("nuova", { url: "https://due.it/", titolo: "Due" });
await finche(() => strisce().length > 1 && uno(".pb-scheda.selezionata").dataset.n === String(seconda));
W.chiesti.length = 0;
ver(premi("F5") && ultimo("ricarica")?.n === seconda && premi("r", campo) && W.chiesti.length === 2, "F5 e Ctrl+R ricaricano, anche dalla barra dell'indirizzo", W.chiesti);
ver(premi("Tab") && ultimo("scegli").n === sue("nuova")[0].n && ultimo("scegli").tasti, "Ctrl+Tab passa alla prossima, dopo l'ultima si torna alla prima", ultimo("scegli"));
premi("Tab", document.body, { shiftKey: true });
ver(ultimo("scegli").n === seconda, "con Maiusc si torna indietro", ultimo("scegli"));
campo.blur();
ver(premi("L") && document.activeElement === campo, "Ctrl+L: l'indirizzo");
W.chiesti.length = 0;
ver(![["w", uno("#input-messaggio")], ["t", uno("#input-messaggio")], ["F5", uno("#input-messaggio")], ["a", document.body], ["t", document.body, { altKey: true }]].some((x) => premi(...x)) && !W.chiesti.length, "chi scrive in chat si tiene i suoi tasti, e gli altri tasti sono di tutti", W.chiesti);
ver(premi("w", campo) && ultimo("chiudi").n === seconda && ultimo("chiudi").tasti && await finche(() => !uno(`.pb-scheda[data-n="${seconda}"]`)), "Ctrl+W dalla barra chiude la scheda", W.chiesti);
const quante = strisce().length;
ver(premi("t") && await finche(() => strisce().length === quante + 1 && document.activeElement === campo), "Ctrl+T ne apre una, col cursore nell'indirizzo");
premi("w", campo);
await finche(() => strisce().length === quante);
pan.querySelector('[data-vista="terminale"]').click();
W.chiesti.length = 0;
ver(!premi("w", pan.querySelector(".pt-riga input")) && !premi("t") && !ultimo("chiudi") && !ultimo("nuova"), "nel terminale no", W.chiesti);
pan.querySelector('[data-vista="anteprima"]').click();
W.scelta.nuova = qui; dice(qui);
await finche(() => uno(".pb-scheda.selezionata")?.dataset.n === String(qui));

// ---- la striscia: una larga come sempre, tante che scorrono
const una = uno(".pb-scheda"), largo = una.offsetWidth, fila = uno(".pb-fila"), dentro = (x, y) => { const a = x.getBoundingClientRect(), b = y.getBoundingClientRect(); return a.left >= b.left - 0.5 && a.right <= b.right + 0.5; };
ver(strisce().length < 4 && largo === 190, "poche schede: larghe come sempre", [strisce().length, largo]);
const icona = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==";
dice(qui, { icona });
const disegno = () => uno(`.pb-scheda[data-n="${qui}"] .pb-icona`).firstElementChild;
ver(await finche(() => disegno().src === icona), "col disegno del sito", disegno().outerHTML);
dice(qui, { icona: "" });
ver(await finche(() => disegno().tagName !== "IMG"), "senza, il mappamondo");
const tante = Array.from({ length: 16 }, (_, i) => nasce("nuova", { url: `https://sito${i}.it/`, titolo: "Sito " + i }));
await finche(() => strisce().length > 16);
await pausa(50);
const ultima = uno(".pb-scheda.selezionata"), piu = uno(".pb-piu");
ver(Number(ultima.dataset.n) === tante.at(-1) && dentro(ultima, fila) && dentro(piu, pan), "tante: quella appena aperta si vede, e il «+» resta nel pannello", [fila.scrollLeft, piu.getBoundingClientRect().right]);
ver(strisce().every((b) => b.offsetWidth >= 64 && dentro(b.querySelector(".pb-x"), b)), "nessuna x finisce sopra la scheda accanto");
ver(strisce().every((b) => (getComputedStyle(b.querySelector(".pb-x")).pointerEvents === "auto") === (b === ultima)), "e una x che non si vede non si preme");
fila.scrollLeft = 0;
dice(tante.at(-1), { titolo: "Sito nuovo" });
await pausa(80);
ver(fila.scrollLeft === 0, "chi la scorre non se la vede scappare a ogni notizia", fila.scrollLeft);
fila.dispatchEvent(new WheelEvent("wheel", { deltaY: 120, bubbles: true }));
ver(fila.scrollLeft === 120, "scorre anche con la rotella", fila.scrollLeft);
fila.scrollLeft = 0;
dice(tante.at(-1));
W.scelta.nuova = tante[12]; dice(tante[12]);
await pausa(80);
ver(dentro(uno(".pb-scheda.selezionata"), fila), "cambiando scheda davanti si va da lei");
[...tante].forEach((n) => { delete W.schede[n]; window.jackBrowser({ che: "chiusa", n, chat: "nuova", davanti: qui }); });
W.scelta.nuova = qui;

// ---- si torna in una sessione dove intanto Jack ha aperto un sito: il pannello si apre, anche se era chiuso
await apriConversazione("vecchia");
await finche(() => ultimo("sessione").chat === "vecchia");
if (!pan.hidden) pan.querySelector(".pp-chiudi").click();
await inCasa();
pan.querySelector(".pp-chiudi").click();
nasce("vecchia", { url: "https://ordini.it/" });
await pausa(60);
ver(pan.hidden, "nell'altra sessione non cambia niente");
W.daAprire = "vecchia";
await apriConversazione("vecchia");
ver(await finche(() => !pan.hidden && campo.value === "https://ordini.it/"), "tornando si vede dove ha lavorato", [pan.hidden, campo.value]);
await pausa(300);
ver(!pan.hidden, "e resta aperto");

// ---- una sessione in un riquadro accanto: li' il Browser non c'e'. Il programma lo deve sapere, se no Jack ci apre i siti in una scheda che non si vede da nessuna parte
await finche(() => ultimo("sessione")?.mostra === true);
const accantoOra = () => ultimo("accanto")?.chat.join(), giaDette = W.chiesti.filter((c) => c.fai === "accanto").length;
ver(!giaDette, "senza riquadri non si dice niente", giaDette);
JackFinestre.accanto(conversazioni.find((c) => c.id === "nata1"));
ver(await finche(() => accantoOra() === "nata1", 3000), "aperta accanto, il programma lo sa", W.chiesti.filter((c) => c.fai === "accanto"));
ver(await finche(() => pan.hidden && ultimo("sessione").mostra === false, 3000), "e sa che qui, piu' stretta, il pannello non si puo' piu' aprire", [pan.hidden, ultimo("sessione")]);
await pausa(300);
ver(W.chiesti.filter((c) => c.fai === "accanto").length === 1, "una volta sola", W.chiesti.filter((c) => c.fai === "accanto"));
JackFinestre.tolta("nata1");
ver(await finche(() => accantoOra() === "" && ultimo("sessione").mostra === true, 3000), "chiuso il riquadro torna tutto com'era", [accantoOra(), ultimo("sessione")]);

// ---- una sessione cancellata: le sue pagine si chiudono, ma solo se il server l'ha cancellata davvero
window.confermaDecidi = window.chiediConferma = async () => true;
S.su["/api/conversations/nata1"] = () => J({ detail: "Riprova." }, 503);
await eliminaConversazione("nata1");
ver(!ultimo("dimentica") && conversazioni.some((c) => c.id === "nata1"), "non riuscita: la sessione torna in elenco, con le sue pagine", ultimo("dimentica"));
S.su["/api/conversations/nata1"] = () => J({ ok: true });
await eliminaConversazione("nata1");
ver(String(ultimo("dimentica")?.chat) === "nata1", "riuscita: si chiudono", ultimo("dimentica"));
const tmp = conversazioni.find((c) => c.temporanea).id;
await JackTemporanee.chiudi(tmp);
ver(String(ultimo("dimentica").chat) === tmp, "e quelle di una sessione temporanea quando sparisce", ultimo("dimentica"));
progetti.push({ id: "orto", name: "Orto", tipo: "codice" });
conversazioni.push(...["o1", "o2"].map((id) => ({ id, title: id, project_id: "orto", updated_at: adesso() })));
S.su["/api/projects/orto"] = () => J({ ok: true });
await eliminaProgetto(progetti.at(-1), true);
ver(String(ultimo("dimentica").chat) === "o1,o2", "e quelle di un progetto cancellato con le sue chat", ultimo("dimentica"));
'''

# Nella Chat il pannello non c'e', ma le sessioni di Jack Code spariscono anche da li': il programma, coi siti ancora aperti, e' sempre lo stesso
IN_CHAT = r'''
const J = (d, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { "Content-Type": "application/json" } });
const adesso = () => new Date().toISOString();
S.elenco = ["orto", "altrove", "tarda", "senza"].map((id) => ({ id, title: id, project_id: "s0", updated_at: adesso() }));
S.su["/api/conversations"] = () => J({ conversations: S.elenco, projects: [{ id: "s0", name: "Orto", tipo: "codice", code: "sessione" }], pin_impostato: false, sbloccato: false });
S.su["/api/cancella-chat"] = () => { const eliminate = S.elenco.length; S.elenco = []; return J({ eliminate, saltate: 0 }); };
IDBFactory.prototype.open = () => { throw new Error(); };   // le temporanee restano in questa pagina, come sopra
const W = { chiesti: [] }, viste = () => W.chiesti.filter((c) => c.fai === "dimentica").flatMap((c) => c.chat);
await finche(() => !document.body.classList.contains("app-code") && window.JackTemporanee);
await ricaricaElenco();
await finche(() => conversazioni.some((c) => c.id === "orto"));
const scaduta = JackTemporanee.nasce({ progetto: "s0" }).id;
await JackTemporanee.chiudi(scaduta);
window.pywebview = { api: { collega_pc: 1, stato_pc: async () => ({ pc_id: "p1", configurato: true, stato: "collegato", utente: "" }),
  browser: async (c) => { W.chiesti.push(c); return c.fai === "aperte" ? { ok: true, chat: ["nuova", "orto", "altrove", "tarda"] } : { ok: true }; } } };
window.dispatchEvent(new Event("pywebviewready"));
ver(await finche(() => viste().includes(scaduta), 2000), "una sessione temporanea finita prima che il programma si presentasse: glielo si dice appena c'e'", W.chiesti);

// cancellata dal telefono, o a parole
let domande = [];
for (const [id, stato] of [["altrove", 404], ["tarda", 200], ["senza", 404]]) S.su[`/api/conversations/${id}/messages`] = () => { domande.push(id); return J({ messages: [] }, stato); };
S.elenco = S.elenco.filter((c) => c.id === "orto");
await ricaricaElenco();
ver(await finche(() => viste().includes("altrove"), 2000), "cancellata altrove: le sue pagine si chiudono", W.chiesti);
await pausa(300);
ver(!viste().includes("tarda") && !viste().includes("orto"), "un elenco rimasto indietro non chiude niente: prima si chiede al server", viste());
ver(!domande.includes("senza"), "e per una senza pagine non si chiede niente", domande);

const doppia = JackTemporanee.nasce({ progetto: "s0" }).id;
new BroadcastChannel("jack-temporanee").postMessage({ id: doppia });
ver(await finche(() => viste().includes(doppia), 2000), "una temporanea chiusa in un'altra finestra di Jack: anche le sue di qui", viste());

// da un riquadro accanto: il ponte ce l'ha solo la pagina intera
const riquadro = document.body.appendChild(document.createElement("iframe")), suo = riquadro.contentWindow;
suo.document.documentElement.className = "finestra";
suo.eval(`window.alProgramma = ${window.alProgramma}`);
suo.alProgramma({ fai: "dimentica", chat: ["nel riquadro"] });
ver(await finche(() => viste().includes("nel riquadro"), 2000), "da un riquadro lo si dice lo stesso", viste());

// Impostazioni › «Cancella tutte le chat»
apriImpostazioni("dati");
const bottone = () => [...document.querySelectorAll(".imp-riga, .imp-gruppo > *")].find((r) => r.textContent.includes("Cancella tutte le chat"))?.querySelector("button");
for (const s of ["account", "privacy", "chat", "generale", "sicurezza"]) if (!await finche(bottone, 1500)) apriImpostazioni(s);
bottone().click();
await pausa(100);
document.getElementById("password-campo").value = "prova";
document.getElementById("btn-password-ok").click();
ver(await finche(() => viste().includes("orto"), 3000), "«Cancella tutte le chat» chiude anche le pagine delle sessioni di Jack Code", viste());
'''

righe = pagina_vera.prova(SCENARI, miei=("pannello-browser.js", "jackcode.js", "chat-messaggi.js"), code=True)
if righe is None:
    print("SALTATA  nessun browser utilizzabile")
    sys.exit(0)
righe += pagina_vera.prova(IN_CHAT, miei=("aspetto.js", "chat-messaggi.js", "chat-menu.js", "temporanee.js")) or ["FAIL la pagina della Chat non si e' aperta"]
print("\n".join(righe))
ok = not any(r.startswith("FAIL") for r in righe) and sum(r.endswith("arrivato in fondo") for r in righe) == 2
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
